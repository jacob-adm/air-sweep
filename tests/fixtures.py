# SPDX-License-Identifier: Apache-2.0
"""A real HTTP server on the loopback interface that plays the two sources.

Nothing is mocked: every test reads its answers over HTTP through air_sweep.source.Source,
the way a sweep reads the public sources. The answers under tests/data are made up; no
aircraft, airline or airport in them exists.
"""

import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from air_sweep.source import Source

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tests", "data")

LAT, LON, RADIUS = 51.47, -0.45, 15.0
POINT = "/v2/point/51.4700/-0.4500/9"
ROUTE = "/v0/callsign/"


def data(name):
    with open(os.path.join(DATA, name), "rb") as handle:
        return handle.read()


class Server(object):
    """Serves PAGES, a dict of path to (status, body), (status, body, seconds to wait) or
    (status, body, seconds to wait, extra response headers).

    A path that is not in PAGES answers 404. Every path asked for is kept in `asked`, and the
    headers of every request in `headers`.
    """

    def __init__(self, test, pages=None):
        self.asked, self.headers = [], []
        self.pages = {POINT: (200, data("positions.json")),
                      ROUTE + "TST101": (200, data("route-TST101.json"))}
        self.pages.update(pages or {})
        server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                server.asked.append(self.path)
                server.headers.append(dict((k.lower(), v) for k, v in self.headers.items()))
                page = server.pages.get(self.path, (404, b"{}"))
                if len(page) > 2:
                    time.sleep(page[2])
                self.send_response(page[0])
                for key, value in (page[3] if len(page) > 3 else {}).items():
                    self.send_header(key, value)
                if page[0] in (301, 302, 307):
                    self.send_header("Location", page[1].decode("ascii"))
                    body = b""
                else:
                    body = page[1]
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except OSError:
                    pass  # the reader gave up, as the timeout test makes it

            def log_message(self, *args):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.url = "http://127.0.0.1:%d" % self.httpd.server_address[1]
        thread = threading.Thread(target=self.httpd.serve_forever, args=(0.01,))
        thread.daemon = True
        thread.start()
        test.addCleanup(self.close)

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def source(self, timeout=5.0):
        return Source(self.url, self.url, timeout)
