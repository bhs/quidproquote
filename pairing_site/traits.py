"""The one place that decides which option of a switchable choice the site runs.

A choice is asked for by name, with the environment variable that sets it, its options and its default. The
first of these that names one of its options wins:

    1. the request's mark, for a choice that is made per request, when TRAIT_OPTIONS_HEADER names a header the
       request carries ("name=option, name=option");
    2. the order file FLAGD_OFFLINE_FLAG_SOURCE_PATH names, a JSON file of flag definitions
       ({"flags": {name: {"state": "ENABLED", "variants": {...}, "defaultVariant": option}}});
    3. the choice's own environment variable;
    4. the default written in the code.

The order file is looked at again when its modification time changed, at most once a second, so a new file
reaches running code without a restart. A file that is missing or malformed never fails a request: the last
values read are kept and the problem is logged once.
"""

import json
import os
import threading
import time

from . import logs

ORDER_FILE_ENV = "FLAGD_OFFLINE_FLAG_SOURCE_PATH"
HEADER_ENV = "TRAIT_OPTIONS_HEADER"
RECHECK_S = 1.0

_lock = threading.Lock()
_file = {"path": None, "checked": 0.0, "mtime": None, "flags": {}, "complained": False}


def _read_order_file(path):
    """The flags of the order file, re-read when it changed; the last good read when it cannot be read."""
    now = time.monotonic()
    with _lock:
        if _file["path"] != path:
            _file.update(path=path, checked=0.0, mtime=None, flags={}, complained=False)
        if now - _file["checked"] < RECHECK_S and _file["checked"]:
            return _file["flags"]
        _file["checked"] = now
        try:
            mtime = os.stat(path).st_mtime
            if mtime != _file["mtime"]:
                with open(path, encoding="utf-8") as fh:
                    flags = json.load(fh)["flags"]
                if not isinstance(flags, dict):
                    raise ValueError("flags is not an object")
                _file.update(mtime=mtime, flags=flags, complained=False)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            if not _file["complained"]:
                _file["complained"] = True
                logs.emit("warning", "the order file could not be read", error=str(exc))
        return _file["flags"]


def _from_file(name, options):
    path = os.environ.get(ORDER_FILE_ENV, "").strip()
    if not path:
        return None
    flag = _read_order_file(path).get(name)
    if isinstance(flag, dict) and flag.get("state") == "ENABLED" and flag.get("defaultVariant") in options:
        return flag["defaultVariant"]
    return None


def _from_mark(name, options, request):
    header = os.environ.get(HEADER_ENV, "").strip()
    if not header or request is None:
        return None
    try:
        mark = request.headers.get(header) or ""
    except AttributeError:
        return None
    for part in mark.split(","):
        key, sep, option = part.partition("=")
        if sep and key.strip() == name and option.strip() in options:
            return option.strip()
    return None


def choose(name, env, options, default, request=None, per_request=False):
    """The option of the choice `name` that is in force. `per_request` allows the request's mark to decide."""
    if default not in options:
        raise ValueError("the default %r is not one of the options of %s" % (default, name))
    for found in (_from_mark(name, options, request) if per_request else None, _from_file(name, options),
                  os.environ.get(env, "").strip()):
        if found in options:
            return found
    return default
