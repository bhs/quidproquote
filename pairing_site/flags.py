"""Starts the flag client in a process that answers requests (the site and the worker), and logs where
Variations come from."""

from . import logs, peradapt_flags


def start():
    """Sets up the flag client and returns the function that ends it. Whatever goes wrong is logged and the
    defaults written in the code are served: the process starts either way."""
    try:
        source, end = peradapt_flags.set_up()
    except Exception as exc:
        logs.emit("error", "flag client not set up; serving the defaults", error=str(exc) or type(exc).__name__)
        return lambda: None
    logs.emit("info", "flag client set up", variations_from=source)
    return end
