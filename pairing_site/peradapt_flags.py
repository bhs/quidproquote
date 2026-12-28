"""Sets up the flag client, so that the application reads which Variation of
each Trait to give through OpenFeature.

This one file is copied into an application as it is. It is open source and
needs no other code of Peradapt's. It asks an address for flag definitions
every few seconds and evaluates them inside the application with flagd's own
evaluator: no rule is decided here.

set_up reads three environment variables:

- FLAGD_OFFLINE_FLAG_SOURCE_PATH: a flag definition file. It comes first.
  Tests and probes use it.
- PERADAPT_FLAGS_URL and PERADAPT_FLAGS_KEY: the full address of the flag
  definitions, and the key to send there. Set both or neither.

With none set, every evaluation gives the default written in the code. It
does too until definitions first come. After that the last good ones are kept
through any failure, and the address is asked for as long as the process
lives. The asking is done by a daemon thread, which keeps no process alive. A
process forked from this one, as a web server's workers are, starts its own.

A file is read here too, with the same evaluator, and not by the stock flagd
provider: on 2026-12-22 openfeature-provider-flagd 0.6.1 did not install on
Python 3.15, because its cachebox has no build for it.

Written against openfeature-sdk 0.11.0 and openfeature-flagd-core 2.0.0, read
on 2026-12-22, for Python 3.12 and later.
"""

import json
import logging
import os
import random
import re
import threading
import time
import urllib.error
import urllib.request
import weakref
from collections.abc import Callable
from urllib.parse import urlsplit

from openfeature import api
from openfeature.contrib.tools.flagd.core import FlagdCore
from openfeature.provider import AbstractProvider, Metadata

__all__ = ["set_up"]

_FILE = "FLAGD_OFFLINE_FLAG_SOURCE_PATH"
_URL = "PERADAPT_FLAGS_URL"
_KEY = "PERADAPT_FLAGS_KEY"

_IN_CODE = "the defaults written in the code"
_REQUEST_LIMIT = 10.0
_LONGEST_DELAY = 30.0

_log = logging.getLogger("peradapt_flags")


def set_up(*, interval: float = 5.0, first_wait: float = 3.0) -> tuple[str, Callable[[], None]]:
    """Set OpenFeature's provider from the environment.

    Returns where Variations come from, in words, and a function that ends
    the asking and leaves evaluations on the definitions last held. An
    address that does not answer is not an error: the words say so, and the
    asking goes on. A ValueError or an OSError says what is wrong with the
    environment. The arguments, in seconds, are for tests.
    """
    path = os.environ.get(_FILE)
    if path:
        provider = _Provider(_File(path), interval)
        try:
            provider.take_in()
        except OSError:
            raise  # names the file and what is wrong
        except Exception as err:
            raise ValueError(f"the flag definition file {path} was not taken: {_reason(err)}") from None
        api.set_provider_and_wait(provider)
        provider.start()
        return f"the flag definition file {path}", provider.shutdown

    address = os.environ.get(_URL, "").strip()
    key = os.environ.get(_KEY, "").strip()
    if not address and not key:
        return _IN_CODE, lambda: None
    if not address:
        raise ValueError(f"{_KEY} is set and {_URL} is not; set both or neither")
    if not key:
        raise ValueError(f"{_URL} is set and {_KEY} is not; set both or neither")

    source = _Address(address, key)
    provider = _Provider(source, interval)
    api.set_provider_and_wait(provider)
    provider.start()
    if provider.arrived.wait(first_wait):
        return f"the flag definitions at {source.shown}", provider.shutdown
    return f"{_IN_CODE}, until flag definitions come from {source.shown}", provider.shutdown


class _Refused(Exception):
    """Says in words why no definitions were taken in."""


def _reason(err: Exception) -> str:
    return getattr(err, "error_message", None) or str(err) or type(err).__name__


class _File:
    """Definitions from a file. Its version is its content."""

    def __init__(self, path: str) -> None:
        self.shown = path

    def ask(self, held: str | None) -> tuple[str | None, str | None]:
        with open(self.shown, encoding="utf-8") as file:
            text = file.read()
        return (None if text == held else text), text

    def clean(self, message: str) -> str:
        return message


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Leaves a redirect as a failure: the key goes to no other address."""

    def redirect_request(self, *_):
        return None


class _Address:
    """Definitions from an address. Their version is the answer's ETag."""

    def __init__(self, address: str, key: str) -> None:
        try:
            parts = urlsplit(address)
            host, _ = parts.hostname, parts.port
        except ValueError:
            parts, host = None, None
        if (
            not parts
            or not host
            or parts.scheme not in ("https", "http")
            or "@" in parts.netloc
            or not re.fullmatch("[!-~]+", address)
        ):
            raise ValueError(f"{_URL} is not an https:// address, without a name or password in it")
        this_machine = host in ("localhost", "127.0.0.1", "::1", "host.docker.internal") or host.endswith(".localhost")
        if parts.scheme == "http" and not this_machine:
            raise ValueError(f"{_URL} begins http://, which would send the key unprotected to {host}; use https://")
        if not re.fullmatch("[!-~]+", key):
            raise ValueError(f"{_KEY} holds a character that no key has, such as a space or a line break")
        self._address, self._key = address, key
        self.shown = f"{parts.scheme}://{parts.netloc}{parts.path}"  # as messages give it
        # The proxy, if any, is read from the environment alone. macOS's own
        # settings cannot be read in a forked process.
        proxies = urllib.request.getproxies_environment() if parts.scheme == "https" else {}
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler(proxies), _NoRedirect)

    def ask(self, held: str | None) -> tuple[str | None, str | None]:
        """Make one request. No text means that nothing has changed."""
        headers = {"Authorization": f"Bearer {self._key}", "Accept": "application/json"}
        if held:
            headers["If-None-Match"] = held
        # The limit is on each wait for the network, and the loop below holds
        # an answer that trickles in to about the same.
        end = time.monotonic() + _REQUEST_LIMIT
        try:
            with self._opener.open(urllib.request.Request(self._address, headers=headers), timeout=_REQUEST_LIMIT) as answer:
                body = b""
                while part := answer.read1(65536):
                    body += part
                    if time.monotonic() > end:
                        raise TimeoutError
                if answer.length:
                    raise _Refused("its answer broke off")
                return body.decode("utf-8"), answer.headers.get("ETag")
        except urllib.error.HTTPError as err:
            with err:
                if err.code == 304 and held:
                    return None, held
                if err.code == 401:
                    raise _Refused(f"it answered 401, so it does not accept the key in {_KEY}") from None
                raise _Refused(f"it answered {err.code}") from None
        except (urllib.error.URLError, TimeoutError) as err:
            why = getattr(err, "reason", err)
            if isinstance(why, TimeoutError):
                why = f"it did not answer within {_REQUEST_LIMIT:.0f} seconds"
            raise _Refused(str(why)) from None

    def clean(self, message: str) -> str:
        """Take the key out of a message.

        None holds it. This guards against an answer that repeats it.
        """
        return message.replace(self._key, "(the key)")


class _Provider(AbstractProvider):
    """Evaluates with flagd's evaluator, on definitions it asks a source for."""

    def __init__(self, source: _File | _Address, interval: float) -> None:
        super().__init__()
        self.arrived = threading.Event()
        self._source = source
        self._interval = interval
        self._core = FlagdCore()
        self._held: str | None = None  # the version last accepted
        self._failures = 0
        self._ended = threading.Event()

    def start(self) -> None:
        self._run()
        this = weakref.ref(self)

        def in_child() -> None:
            provider = this()
            if provider and not provider._ended.is_set():
                provider._ended = threading.Event()
                provider._run()

        # Threads do not follow a process into its fork.
        os.register_at_fork(after_in_child=in_child)

    def _run(self) -> None:
        threading.Thread(target=self._poll, args=(self._ended,), name="peradapt-flags", daemon=True).start()

    def shutdown(self) -> None:
        self._ended.set()

    def _poll(self, ended: threading.Event) -> None:
        while not ended.is_set():
            try:
                self.take_in()
                if self._failures:
                    _log.warning("Flag definitions come from %s again.", self._source.shown)
                self._failures = 0
            except Exception as err:  # whatever it is, the asking goes on
                self._failures += 1
                if self._failures == 1 and not ended.is_set():
                    kept = "the last good definitions" if self.arrived.is_set() else _IN_CODE
                    _log.warning(
                        "No flag definitions came from %s: %s. Variations come from %s, and it will keep asking.",
                        self._source.shown,
                        self._source.clean(_reason(err)),
                        kept,
                    )
            ended.wait(_delay(self._interval, self._failures))

    def take_in(self) -> None:
        """Ask once, and evaluate with what comes, if it is good."""
        text, version = self._source.ask(self._held)
        if text is not None:
            # A new evaluator each time: one that refuses its document is
            # dropped, and a fork cannot catch the one in use half changed.
            self._core = _evaluator(text)
            self._held = version
        self.arrived.set()

    def get_metadata(self) -> Metadata:
        return Metadata(name="peradapt-flags")

    def resolve_boolean_details(self, flag_key, default_value, evaluation_context=None):
        return self._core.resolve_boolean_value(flag_key, default_value, evaluation_context)

    def resolve_string_details(self, flag_key, default_value, evaluation_context=None):
        return self._core.resolve_string_value(flag_key, default_value, evaluation_context)

    def resolve_integer_details(self, flag_key, default_value, evaluation_context=None):
        return self._core.resolve_integer_value(flag_key, default_value, evaluation_context)

    def resolve_float_details(self, flag_key, default_value, evaluation_context=None):
        return self._core.resolve_float_value(flag_key, default_value, evaluation_context)

    def resolve_object_details(self, flag_key, default_value, evaluation_context=None):
        return self._core.resolve_object_value(flag_key, default_value, evaluation_context)


def _evaluator(text: str) -> FlagdCore:
    """Give flagd's evaluator holding a document, or say why it is refused.

    flagd's evaluator for Python takes two documents that would drop the good
    definitions: one with no flags in it, and one whose default is no variant
    of its flag. Its evaluators for Go and Node refuse the second.
    """
    try:
        document = json.loads(text)
    except ValueError:
        document = None
    flags = document.get("flags") if isinstance(document, dict) else None
    if not isinstance(flags, dict):
        raise _Refused("that is not a flag definition document")
    core = FlagdCore()
    try:
        core.set_flags(text)
    except Exception as err:
        raise _Refused(f"flagd refused its document: {_reason(err)}") from None
    for name, flag in flags.items():
        default = flag.get("defaultVariant")
        if isinstance(default, str) and default and default not in flag["variants"]:
            raise _Refused(f"the default {default} is no variant of the flag {name}")
    return core


def _delay(interval: float, failures: int) -> float:
    """Give the time to the next request.

    It is the interval, doubled for each failure after the first up to 30
    seconds, and up to a fifth less, so that many processes do not ask
    together.
    """
    longest = max(interval, _LONGEST_DELAY)
    return min(interval * 2 ** min(max(failures - 1, 0), 30), longest) * random.uniform(0.8, 1)
