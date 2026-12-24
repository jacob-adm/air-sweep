# SPDX-License-Identifier: Apache-2.0
"""The MCP server: one session over stdio lines, read the way a client reads it."""

import io
import json
import os
import subprocess
import sys
import unittest

import air_sweep
from air_sweep import mcp
from air_sweep.scan import sweep
from fixtures import LAT, LON, POINT, RADIUS, ROOT, ROUTE, Server


class McpTest(unittest.TestCase):

    def session(self, *messages, **pages):
        self.server = Server(self, pages.get("pages"))
        lines = "".join((m if isinstance(m, str) else json.dumps(m)) + "\n" for m in messages)
        out = io.StringIO()
        self.assertEqual(mcp.serve(io.BytesIO(lines.encode()), out, self.server.source()), 0)
        return [json.loads(line) for line in out.getvalue().splitlines()]

    def call(self, arguments, **pages):
        (answer,) = self.session({"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                                  "params": {"name": "air_sweep", "arguments": arguments}},
                                 **pages)
        self.assertEqual(answer["id"], 7)
        return answer["result"]

    def test_initialize_then_list_names_one_tool(self):
        first, second = self.session(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-03-26", "capabilities": {}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(first["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(first["result"]["serverInfo"],
                         {"name": "air-sweep", "version": air_sweep.__version__})
        self.assertEqual([t["name"] for t in second["result"]["tools"]], ["air_sweep"])
        self.assertEqual(self.server.asked, [])

    def test_an_unknown_protocol_version_gets_the_newest_supported(self):
        (answer,) = self.session({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                  "params": {"protocolVersion": "1999-01-01"}})
        self.assertEqual(answer["result"]["protocolVersion"], mcp.PROTOCOL_VERSIONS[0])

    def test_a_call_returns_the_object_the_command_prints(self):
        result = self.call({"lat": LAT, "lon": LON})
        expected = sweep(Server(self).source(), LAT, LON, RADIUS)
        self.assertEqual(result["structuredContent"], expected)
        self.assertEqual(json.loads(result["content"][0]["text"]), expected)
        self.assertIs(result["isError"], False)

    def test_options_reach_the_sweep(self):
        result = self.call({"lat": LAT, "lon": LON, "radius_km": 15, "limit": 2, "routes": 1})
        self.assertEqual(len(result["structuredContent"]["aircraft"]), 2)
        self.assertEqual(self.server.asked, [POINT, ROUTE + "TST101"])

    def test_a_call_without_routes_asks_the_position_source_only(self):
        self.call({"lat": LAT, "lon": LON})
        self.assertEqual(self.server.asked, [POINT])

    def test_airborne_reaches_the_sweep(self):
        result = self.call({"lat": LAT, "lon": LON, "airborne": True})["structuredContent"]
        self.assertEqual([a["on_ground"] for a in result["aircraft"]], [False] * 3)
        self.assertIs(result["target"]["airborne_only"], True)

    def test_no_aircraft_is_a_result_not_a_tool_error(self):
        result = self.call({"lat": LAT, "lon": LON}, pages={POINT: (200, b'{"ac": []}')})
        self.assertEqual((result["structuredContent"]["exit"], result["isError"]), (1, False))

    def test_a_failing_source_is_a_tool_error_that_still_carries_the_object(self):
        result = self.call({"lat": LAT, "lon": LON}, pages={POINT: (503, b"")})
        self.assertIs(result["isError"], True)
        self.assertEqual(result["structuredContent"]["exit"], 2)
        self.assertEqual(result["structuredContent"]["errors"],
                         [{"message": "127.0.0.1 answered HTTP 503"}])

    def test_arguments_that_cannot_be_used_ask_no_source(self):
        for arguments, message in (
                ({"lon": 0}, "argument lat: required"),
                ({"lat": "51.47", "lon": 0}, "argument lat: a number from -90 to 90 is required"),
                ({"lat": 91, "lon": 0}, "argument lat: a number from -90 to 90 is required"),
                ({"lat": True, "lon": 0}, "argument lat: a number from -90 to 90 is required"),
                ({"lat": 0, "lon": 0, "limit": 1.5},
                 "argument limit: a whole number from 1 to 500 is required"),
                ({"lat": 0, "lon": 0, "airborne": 1},
                 "argument airborne: true or false is required"),
                ({"lat": 0, "lon": 0, "url": "http://example.invalid"},
                 "argument url: unknown")):
            with self.subTest(arguments=arguments):
                result = self.call(arguments)
                self.assertEqual(result, {"content": [{"type": "text", "text": message}],
                                          "isError": True})
                self.assertEqual(self.server.asked, [])

    def test_numbers_that_are_not_finite_are_turned_away(self):
        call = ('{"jsonrpc": "2.0", "id": %d, "method": "tools/call", "params": {"name": '
                '"air_sweep", "arguments": {"lat": %s, "lon": 0, "limit": %s}}}')
        answers = self.session(call % (1, "NaN", "5"), call % (2, "0", "Infinity"),
                               call % (3, "0", "NaN"), call % (4, "-Infinity", "5"))
        self.assertEqual([a["result"]["content"][0]["text"] for a in answers], [
            "argument lat: a number from -90 to 90 is required",
            "argument limit: a whole number from 1 to 500 is required",
            "argument limit: a whole number from 1 to 500 is required",
            "argument lat: a number from -90 to 90 is required"])
        self.assertEqual(self.server.asked, [])

    def test_bad_lines_are_answered_and_the_next_request_still_is(self):
        """Not UTF-8, nested too deeply, a method nested too deeply to quote, not an object."""
        nested = b"[" * 100000 + b"]" * 100000
        lines = [b'{"id": "\xff"}', b"[" * 100000,
                 b'{"jsonrpc":"2.0","id":1,"method":' + nested + b"}", b"[1]",
                 b'{"jsonrpc":"2.0","id":2,"method":"ping"}']
        done = subprocess.run([sys.executable, "-m", "air_sweep", "mcp"],
                              input=b"\n".join(lines) + b"\n",
                              env=dict(os.environ, PYTHONPATH=ROOT), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=60)
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        *bad, last = [json.loads(line) for line in done.stdout.splitlines()]
        codes = [answer["error"]["code"] for answer in bad]
        self.assertEqual(codes[:2] + codes[3:], [-32700, -32700, -32600])
        # A Python that can read and quote the nested method says it does not know it.
        self.assertIn(codes[2], (-32700, -32601))
        self.assertEqual(last, {"jsonrpc": "2.0", "id": 2, "result": {}})

    def test_an_id_that_json_cannot_write_is_an_invalid_request(self):
        """Every reply is strict JSON, and an id that is allowed comes back unchanged."""
        def refuse(token):
            self.fail("%s in a reply" % token)
        ids = ("NaN", "Infinity", "-Infinity", "1e999", "[NaN]", "true", '"a"', "1.5", "null", "2")
        lines = "".join('{"jsonrpc":"2.0","id":%s,"method":"ping"}\n' % i for i in ids)
        out = io.StringIO()
        mcp.serve(io.BytesIO(lines.encode()), out, None)
        answers = [json.loads(line, parse_constant=refuse) for line in out.getvalue().splitlines()]
        self.assertEqual([(a["id"], a.get("error", {}).get("code")) for a in answers],
                         [(None, -32600)] * 6 + [("a", None), (1.5, None), (None, None), (2, None)])

    def test_protocol_errors(self):
        answers = self.session(
            "{not json",
            {"jsonrpc": "2.0", "id": 1, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "other"}},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"},
            [1, 2])
        self.assertEqual([a.get("error", {}).get("code") for a in answers],
                         [-32700, -32601, -32602, None, -32600])
        self.assertEqual(answers[3], {"jsonrpc": "2.0", "id": 3, "result": {}})


if __name__ == "__main__":
    unittest.main()
