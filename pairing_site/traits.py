"""Choosing one of several built-in options for a switch of the product, when the code runs.

Each switch is a Trait: a name, the environment variable that chooses its option, and the option written in the code
as the default. A dispatch asks `dispatch(trait, request, cases)`, which takes the first of:

  1. the request's mark, for a Trait that takes effect at each request, when TRAIT_OPTIONS_HEADER names a header and
     the request carries it: a list like "name=option, name=option" (an unknown name or option says nothing);
  2. the order file named by FLAGD_OFFLINE_FLAG_SOURCE_PATH, a JSON file in flagd's flag-definition format, whose
     flag of the Trait's name chooses when it is ENABLED and its defaultVariant is an option;
  3. the Trait's own environment variable, when it holds an option;
  4. the default.

A Trait that takes effect at each request or each use reads the order file again when it changed (looked at once a
second at most); one that takes effect at process start reads it once. A missing or malformed file never fails a
request: the last values read are kept and the problem is logged once.
"""

import collections
import contextvars
import json
import os
import sys
import time

from . import logs

ORDER_FILE_ENV = "FLAGD_OFFLINE_FLAG_SOURCE_PATH"
HEADER_ENV = "TRAIT_OPTIONS_HEADER"
EACH_REQUEST, EACH_USE, PROCESS_START = "each_request", "each_use", "process_start"
RECHECK_S = 1.0

Trait = collections.namedtuple("Trait", "name env default takes_effect")

_open = contextvars.ContextVar("open_dispatches", default=())
_order = {"path": None, "mtime": None, "checked": None, "flags": {}, "logged": False}


class NestedDispatch(RuntimeError):
    """A dispatch was entered inside another one without naming it as its parent."""


def _under_tests():
    return "unittest" in sys.argv[0] or "pytest" in sys.modules


def _from_mark(trait, request):
    header = os.environ.get(HEADER_ENV, "").strip()
    if trait.takes_effect != EACH_REQUEST or not header or request is None:
        return None
    try:
        raw = request.headers.get(header, "")
    except Exception:
        return None
    for part in raw.split(","):
        name, _, option = part.partition("=")
        if name.strip() == trait.name:
            return option.strip()
    return None


def _read_order_file(path):
    with open(path, encoding="utf-8") as f:
        flags = json.load(f)["flags"]
    chosen = {}
    for name, flag in flags.items():
        if flag.get("state") == "ENABLED" and flag.get("defaultVariant") in (flag.get("variants") or {}):
            chosen[name] = flag["defaultVariant"]
    return chosen


def _from_order_file(trait):
    path = os.environ.get(ORDER_FILE_ENV, "").strip()
    if not path:
        return None
    state = _order
    if state["path"] != path:
        state.update(path=path, mtime=None, checked=None, flags={}, logged=False)
    now = time.monotonic()
    if state["checked"] is None or (trait.takes_effect != PROCESS_START and now - state["checked"] >= RECHECK_S):
        state["checked"] = now
        try:
            mtime = os.stat(path).st_mtime
            if mtime != state["mtime"]:
                state["flags"] = _read_order_file(path)
                state["mtime"] = mtime
                state["logged"] = False
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            if not state["logged"]:
                state["logged"] = True
                logs.emit("warning", "order file unreadable; keeping the last values", error=str(exc) or type(exc).__name__)
    return state["flags"].get(trait.name)


def choose(trait, options, request=None):
    """The option of the trait in force now, one of `options`."""
    for found in (_from_mark(trait, request), _from_order_file(trait), os.environ.get(trait.env, "").strip()):
        if found in options:
            return found
    return trait.default


def dispatch(trait, request, cases, *args, parent=None):
    """Runs the code of the chosen option: cases maps each option to a function, called with args. While it runs the
    dispatch counts as open; opening another inside it is an error under the tests and a log line otherwise,
    unless the inner one names the open one as its parent."""
    stack = _open.get()
    if stack and stack[-1] != parent:
        message = "dispatch %s entered inside %s without naming it as its parent" % (trait.name, stack[-1])
        if _under_tests():
            raise NestedDispatch(message)
        logs.emit("error", message)
    token = _open.set(stack + (trait.name,))
    try:
        return cases[choose(trait, cases, request)](*args)
    finally:
        _open.reset(token)
