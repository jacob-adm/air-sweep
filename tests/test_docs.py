# SPDX-License-Identifier: Apache-2.0
"""The examples and lists in the documentation are what the command prints and accepts."""

import html
import io
import os
import re
import unittest

import air_sweep
from air_sweep import mcp
from air_sweep.cli import USAGE, main, parser
from air_sweep.scan import EMERGENCIES
from fixtures import ROOT, Server


OWN = "https://github.com/jacob-adm/air-sweep/blob/main/"


def page(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as handle:
        return handle.read()


def blocks(text, language):
    return re.findall(r"```%s\n(.*?)```" % language, text, re.S)


class DocsTest(unittest.TestCase):

    def printed(self, *argv):
        out = io.StringIO()
        main(list(argv), Server(self).source(), out, io.StringIO())
        return out.getvalue()

    def test_readme_example_is_the_text_output(self):
        self.assertIn(self.printed("--routes", "2", "51.47", "-0.45"),
                      blocks(page("README.md"), "text"))

    def test_screenshots_show_the_readme_example(self):
        # The renderer writes each space as a no-break space, so the columns keep their width.
        text = page("docs", "screenshots", "air-sweep.svg").replace("\u00a0", " ")
        for line in self.printed("--routes", "2", "51.47", "-0.45").splitlines():
            for field in line.split("\t"):
                self.assertIn(field, text)
        shown = page("docs", "screenshots", "air-sweep-json.svg").replace("\u00a0", " ")
        for needle in ("air-scan/1", '"version": "%s"' % air_sweep.__version__):
            self.assertIn(needle, html.unescape(shown))

    def test_commands_example_is_the_json_output(self):
        printed = self.printed("--json", "--limit", "2", "--routes", "1", "51.47", "-0.45")
        self.assertIn(printed, blocks(page("docs", "commands.md"), "json"))

    def test_readme_shows_the_current_version(self):
        self.assertIn("air-sweep %s\n" % air_sweep.__version__,
                      blocks(page("README.md"), "text"))

    def test_usage_is_the_synopsis_in_commands(self):
        synopsis = "\n".join(line.strip() for line in USAGE.splitlines()) + "\n"
        self.assertEqual(blocks(page("docs", "commands.md"), "")[0], synopsis)

    def test_every_option_and_its_default_is_in_commands(self):
        text = page("docs", "commands.md")
        for action in parser()._actions:
            for option in action.option_strings:
                if option.startswith("--"):
                    self.assertTrue("`%s" % option in text, option)
        for name, default in (("radius", "15"), ("limit", "20"), ("routes", "0"),
                              ("timeout", "15")):
            self.assertEqual("%g" % parser().get_default(name), default)
            self.assertRegex(text, r"\| `--%s \w+` \| %s \|" % (name, default))

    def test_every_tool_argument_is_in_commands(self):
        text = page("docs", "commands.md")
        for name, (kind, low, high, default) in mcp.ARGUMENTS.items():
            self.assertIn(name, mcp.TOOL["inputSchema"]["properties"])
            if kind is bool:
                self.assertIn("| `%s` | no | true or false | false |" % name, text)
                continue
            self.assertRegex(text, r"\| `%s` \| (yes|no) \| (whole )?number, %s to %s \| %s\|" % (
                name, low, high, "" if default is None else "%g " % default))

    def test_every_emergency_state_is_in_commands(self):
        for state in EMERGENCIES:
            self.assertIn("`%s`" % state, page("docs", "commands.md"))

    def test_documentation_links_point_at_files_that_exist(self):
        for parts in (("README.md",), ("docs", "AGENTS.md"), ("docs", "commands.md"),
                      ("docs", "limitations-and-security.md"), ("docs", "other-tools.md"),
                      ("CONTRIBUTING.md",), ("SECURITY.md",)):
            folder = os.path.join(ROOT, *parts[:-1])
            for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", page(*parts)):
                if target.startswith(OWN):
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, target[len(OWN):])),
                                    "%s links to %s" % (parts[-1], target))
                elif not target.startswith("https://"):
                    self.assertTrue(os.path.isfile(os.path.join(folder, target)),
                                    "%s links to %s" % (parts[-1], target))


if __name__ == "__main__":
    unittest.main()
