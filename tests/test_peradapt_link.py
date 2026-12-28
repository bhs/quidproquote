"""The flag client and Peradapt's link: what reaches the evaluation context, the cookie and the headers."""

import asyncio
import json
import os
import tempfile
import threading
import unittest
import urllib.request
from unittest import mock

from fastapi.responses import PlainTextResponse
from fastapi.testclient import TestClient
from openfeature import api
from openfeature.provider.no_op_provider import NoOpProvider

from pairing_site import app as app_module
from pairing_site import flags, link, worker

SECURE = "SameSite=None; Secure; Partitioned; HttpOnly; Path=/"
PLAIN = "HttpOnly; SameSite=Lax; Path=/"


def context():
    return dict(api.get_transaction_context().attributes)


class Link(unittest.TestCase):
    def setUp(self):
        self.app = app_module.create_app()

        @self.app.get("/context")
        def read_context():
            return context()

        @self.app.get("/cached")
        def cached():
            return PlainTextResponse("ok", headers={"Cache-Control": "public, max-age=60", "Vary": "Accept-Encoding"})

        self.client = TestClient(self.app)

    def test_the_parameter_reaches_the_context_and_is_kept(self):
        self.assertEqual(self.client.get("/context?peradapt_link=abc").json(), {"peradapt_link": "abc"})
        self.assertEqual(self.client.get("/context").json(), {"peradapt_link": "abc"})  # from the cookie
        self.assertEqual(self.client.get("/context?peradapt_link=def").json(), {"peradapt_link": "def"})

    def test_a_request_without_a_link_has_none(self):
        self.assertEqual(self.client.get("/context").json(), {})

    def test_nothing_is_left_for_the_next_request_in_the_same_thread(self):
        seen = []

        async def inner(scope, receive, send):
            seen.append(context())

        async def two_requests():
            middleware = link.LinkMiddleware(inner)
            for query in (b"peradapt_link=abc", b""):
                await middleware({"type": "http", "query_string": query, "headers": []}, None, None)

        asyncio.run(two_requests())
        self.assertEqual(seen, [{"peradapt_link": "abc"}, {}])

    def test_cookie_over_https_and_plain_http(self):
        url = "/context?peradapt_link=abc"
        self.assertEqual(self.client.get(url).headers["set-cookie"], "peradapt_link=abc; " + PLAIN)
        forwarded = self.client.get(url, headers={"X-Forwarded-Proto": "https"})
        self.assertEqual(forwarded.headers["set-cookie"], "peradapt_link=abc; " + SECURE)
        direct = TestClient(self.app, base_url="https://testserver").get(url)
        self.assertEqual(direct.headers["set-cookie"], "peradapt_link=abc; " + SECURE)

    def test_an_empty_parameter_clears_the_cookie(self):
        self.client.get("/context?peradapt_link=abc")
        res = self.client.get("/context?peradapt_link=")
        self.assertEqual(res.json(), {})
        self.assertEqual(res.headers["set-cookie"], "peradapt_link=; Max-Age=0; " + PLAIN)
        self.assertEqual(self.client.get("/context").json(), {})
        secure = self.client.get("/context?peradapt_link=", headers={"X-Forwarded-Proto": "https"})
        self.assertEqual(secure.headers["set-cookie"], "peradapt_link=; Max-Age=0; " + SECURE)

    def test_a_value_cannot_write_cookie_attributes(self):
        res = self.client.get("/context?peradapt_link=a%3B%20Domain%3Dx")
        self.assertEqual(res.headers["set-cookie"], "peradapt_link=a%3B%20Domain%3Dx; " + PLAIN)
        self.assertEqual(self.client.get("/context").json(), {"peradapt_link": "a; Domain=x"})

    def test_cache_control_and_vary(self):
        plain = self.client.get("/cached")
        self.assertEqual(plain.headers["cache-control"], "public, max-age=60")
        self.assertEqual(plain.headers["vary"], "Accept-Encoding, Cookie")
        linked = self.client.get("/cached?peradapt_link=abc")
        self.assertEqual(linked.headers.get_list("cache-control"), ["private, no-store"])
        self.assertEqual(linked.headers["vary"], "Accept-Encoding, Cookie")
        self.assertEqual(self.client.get("/static/style.css").headers["vary"], "Cookie")

    def test_the_workers_summary_takes_the_link_too(self):
        link.set_propagator()
        with mock.patch.object(worker.status, "current", side_effect=lambda: context()), \
                mock.patch.object(worker.logs, "emit"):
            server = worker.serve_summary(0)
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            url = "http://127.0.0.1:%d/" % server.server_address[1]
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(url + "?peradapt_link=abc", timeout=5) as res:
                self.assertEqual(json.load(res), {"peradapt_link": "abc"})
                self.assertEqual(res.headers["Cache-Control"], "private, no-store")
                self.assertEqual(res.headers["Set-Cookie"], "peradapt_link=abc; " + PLAIN)
            with opener.open(url, timeout=5) as res:
                self.assertEqual(json.load(res), {})
                self.assertEqual(res.headers["Vary"], "Cookie")


class FlagClient(unittest.TestCase):
    def setUp(self):
        self.addCleanup(api.set_provider, NoOpProvider())
        quiet = mock.patch.object(flags.logs, "emit")
        self.emit = quiet.start()
        self.addCleanup(quiet.stop)

    def test_a_definition_file_is_read_and_sees_the_link(self):
        definitions = {"flags": {"probe": {
            "state": "ENABLED", "variants": {"on": True, "off": False}, "defaultVariant": "off",
            "targeting": {"if": [{"==": [{"var": "peradapt_link"}, "abc"]}, "on", "off"]}}}}
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "flags.json")
            with open(path, "w", encoding="utf-8") as file:
                json.dump(definitions, file)
            with mock.patch.dict(os.environ, {"FLAGD_OFFLINE_FLAG_SOURCE_PATH": path}):
                end = flags.start()
            self.addCleanup(end)
            link.set_propagator()
            results = []

            def two_requests():
                for query in ("peradapt_link=abc", ""):
                    link.apply(query, "", False)
                    results.append(api.get_client().get_boolean_value("probe", False))

            thread = threading.Thread(target=two_requests)
            thread.start()
            thread.join()
            end()
        self.assertEqual(results, [True, False])

    def test_a_broken_set_up_is_logged_and_does_not_stop_the_start(self):
        env = {"FLAGD_OFFLINE_FLAG_SOURCE_PATH": "", "PERADAPT_FLAGS_URL": "https://example.invalid/flags",
               "PERADAPT_FLAGS_KEY": ""}
        with mock.patch.dict(os.environ, env):
            flags.start()()
        self.assertEqual(self.emit.call_args.args[0], "error")


if __name__ == "__main__":
    unittest.main()
