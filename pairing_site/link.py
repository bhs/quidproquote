"""Peradapt's link: the query parameter peradapt_link, kept in a cookie of the same name for the browser session,
is put into the flag client's evaluation context for the one request that carries it.

The site says nothing about who may show it in a frame, so nothing about frames is changed here."""

import urllib.parse

from openfeature import api
from openfeature.evaluation_context import EvaluationContext
from openfeature.transaction_context import ContextVarsTransactionContextPropagator
from starlette.datastructures import MutableHeaders, QueryParams
from starlette.requests import cookie_parser

NAME = "peradapt_link"


def set_propagator():
    """Called once where a process starts, before it answers requests."""
    api.set_transaction_context_propagator(ContextVarsTransactionContextPropagator())


def apply(query_string, cookie_header, https):
    """Puts the request's link into the transaction context, or nothing when it has none: this is done on every
    request, so that a thread never keeps the last one's. Returns the link in force ("" for none) and the
    Set-Cookie value the response needs (None for none)."""
    params = QueryParams(query_string)
    set_cookie = None
    if NAME in params:  # the parameter comes before the cookie
        value = params[NAME]
        set_cookie = _set_cookie(value, https)
    else:
        value = urllib.parse.unquote(cookie_parser(cookie_header).get(NAME, ""))
    api.set_transaction_context(EvaluationContext(attributes={NAME: value} if value else {}))
    return value, set_cookie


def is_https(forwarded_proto, scheme):
    """Whether the browser used HTTPS: what X-Forwarded-Proto says, when something in front sends it."""
    return (forwarded_proto.split(",")[0].strip().lower() or scheme) == "https"


def _set_cookie(value, https):
    """An empty value clears the cookie. Written by hand, because Python 3.12 cannot write Partitioned."""
    cookie = "%s=%s" % (NAME, urllib.parse.quote(value, safe=""))
    if not value:
        cookie += "; Max-Age=0"
    if https:
        return cookie + "; SameSite=None; Secure; Partitioned; HttpOnly; Path=/"
    return cookie + "; HttpOnly; SameSite=Lax; Path=/"


def response_headers(value, set_cookie, vary):
    """The headers to set on a response, given the values of the Vary headers it already has. Cache-Control
    replaces the application's own; Set-Cookie is to be added beside any others."""
    names = [n.strip() for line in vary for n in line.split(",") if n.strip()]
    if "cookie" not in (n.lower() for n in names):
        names.append("Cookie")
    headers = [("Vary", ", ".join(names))]
    if value:
        headers.append(("Cache-Control", "private, no-store"))
    if set_cookie:
        headers.append(("Set-Cookie", set_cookie))
    return headers


class LinkMiddleware:
    """The link on every request of the site."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        request = MutableHeaders(scope=scope)
        https = is_https(request.get("x-forwarded-proto", ""), scope.get("scheme", "http"))
        value, set_cookie = apply(scope.get("query_string", b""), request.get("cookie", ""), https)

        async def send_marked(message):
            if message["type"] == "http.response.start":
                message.setdefault("headers", [])
                headers = MutableHeaders(scope=message)
                for name, text in response_headers(value, set_cookie, headers.getlist("vary")):
                    if name == "Set-Cookie":
                        headers.append(name, text)
                    else:
                        headers[name] = text
            await send(message)

        await self.app(scope, receive, send_marked)
