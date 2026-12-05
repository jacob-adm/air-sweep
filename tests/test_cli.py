# SPDX-License-Identifier: Apache-2.0
"""The command: its two outputs, its exit status and its usage errors."""

import contextlib
import io
import json
import os
import subprocess
import sys
import unittest

import air_sweep
from air_sweep.cli import main
from fixtures import POINT, ROOT, Server


class CommandTest(unittest.TestCase):

    def run_main(self, *argv, **pages):
        server = Server(self, pages.get("pages"))
        out, err = io.StringIO(), io.StringIO()
        code = main(list(argv), server.source(), out, err)
        return code, out.getvalue(), err.getvalue()

    def test_text_is_one_tab_separated_line_per_aircraft(self):
        code, out, err = self.run_main("--routes", "2", "51.47", "-0.45")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(), [
            "4ca002\t0.2\tNW 309\tground\t3\tA21N\t-",
            "TST101\t4.8\tNW 314\t5200\t240\tA320\tAAA-BBB",
            "4ca005\t5.6\tS 180\t12000\t-\t-\t-",
            "TST707\t7.5\tNE 27\t30000\t452\tB738\t-",
        ])

    def test_routes_are_not_looked_up_by_default(self):
        code, out, _ = self.run_main("51.47", "-0.45")
        self.assertEqual(code, 0)
        self.assertEqual([line.split("\t")[6] for line in out.splitlines()], ["-"] * 4)

    def test_airborne_lists_no_aircraft_on_the_ground(self):
        code, out, _ = self.run_main("--airborne", "51.47", "-0.45")
        self.assertEqual(code, 0)
        self.assertEqual([line.split("\t")[0] for line in out.splitlines()],
                         ["TST101", "4ca005", "TST707"])

    def test_json_is_one_object_with_the_same_exit(self):
        code, out, _ = self.run_main("--json", "--limit", "1", "51.47", "-0.45")
        result = json.loads(out)
        self.assertEqual((code, result["exit"]), (0, 0))
        self.assertEqual(list(result), ["format", "tool", "target", "source", "observed_at",
                                        "exit", "in_range", "aircraft", "errors"])
        self.assertEqual(result["tool"], {"name": "air-sweep",
                                          "version": air_sweep.__version__})
        self.assertEqual(len(result["aircraft"]), 1)

    def test_an_error_goes_to_stderr_in_text_and_into_the_object_in_json(self):
        pages = {POINT: (503, b"")}
        code, out, err = self.run_main("51.47", "-0.45", pages=pages)
        self.assertEqual((code, out, err), (2, "", "air-sweep: 127.0.0.1 answered HTTP 503\n"))
        code, out, err = self.run_main("--json", "51.47", "-0.45", pages=pages)
        self.assertEqual((code, err), (2, ""))
        self.assertEqual(json.loads(out)["errors"],
                         [{"message": "127.0.0.1 answered HTTP 503"}])

    def test_no_aircraft_prints_nothing_and_exits_1(self):
        code, out, err = self.run_main("51.47", "-0.45", pages={POINT: (200, b'{"ac": []}')})
        self.assertEqual((code, out, err), (1, "", ""))

    def test_usage_errors_exit_2(self):
        for argv in (["91", "0"], ["0", "181"], ["0"], ["north", "0"],
                     ["--radius", "0", "0", "0"], ["--radius", "251", "0", "0"],
                     ["--limit", "0", "0", "0"], ["--routes", "21", "0", "0"],
                     ["--timeout", "0", "0", "0"], ["mcp", "extra"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    main(argv, None, io.StringIO(), io.StringIO())
                self.assertEqual(raised.exception.code, 2)


class ModuleTest(unittest.TestCase):

    def test_python_m_prints_the_version(self):
        env = dict(os.environ, PYTHONPATH=ROOT)
        proc = subprocess.run([sys.executable, "-m", "air_sweep", "--version"], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        # Lines, not bytes: on Windows the line ends with a carriage return too.
        self.assertEqual((proc.returncode, proc.stdout.decode().splitlines()),
                         (0, ["air-sweep %s" % air_sweep.__version__]))


if __name__ == "__main__":
    unittest.main()
