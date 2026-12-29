"""Settings read from the environment, each where it is used. A setting the code cannot run without raises
ConfigError naming it; nothing here has a stand-in value for a secret or for a project setting."""

import os


class ConfigError(RuntimeError):
    """A required setting is missing."""


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError("%s is not set" % name)
    return value


def database_path():
    return required("DATABASE_PATH")


def admin_token():
    return required("ADMIN_TOKEN")


def fetch_contact_email():
    return required("FETCH_CONTACT_EMAIL")


def optional(name, default=""):
    return os.environ.get(name, default).strip()


def number(name, default):
    raw = os.environ.get(name, "").strip()
    return float(raw) if raw else float(default)


def choice(name, allowed):
    """One of a fixed set of words; the first is what an unset variable means. Any other word is an error."""
    value = optional(name) or allowed[0]
    if value not in allowed:
        raise ConfigError("%s must be one of: %s" % (name, ", ".join(allowed)))
    return value


def publish_pairs():
    """hold: every new pair waits in the review queue for a person. auto: the worker publishes the pairs it is
    confident of by itself, labelled as not reviewed by a person (pipeline.auto_publish)."""
    return choice("PUBLISH_PAIRS", ("hold", "auto"))


def meeting_captions():
    """granicus: read the caption files on the city's video host (captions.py says why this is a decision).
    off: fetch no meeting."""
    return choice("MEETING_CAPTIONS", ("off", "granicus"))


def port(name="PORT", default=8080):
    return int(number(name, default))
