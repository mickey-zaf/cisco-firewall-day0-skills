import importlib.util
import re
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "cisco-firewall-day0" / "scripts" / "fixed_bugs_from_release_notes.py"
spec = importlib.util.spec_from_file_location("fixed_bugs", SCRIPT)
fixed_bugs = importlib.util.module_from_spec(spec)
sys.modules["fixed_bugs"] = fixed_bugs
spec.loader.exec_module(fixed_bugs)

PAGE = """
<h2>Bugs</h2>
<h3>Open Bugs in Version 9.22(x)</h3>
<table><tr><th>Bug ID</th><th>Headline</th></tr>
<tr><td><a>CSCaa00001</a></td><td>Open bug</td></tr></table>
<h3>Resolved Bugs in Version 9.22(2)</h3>
<table><caption>Resolved Security Bugs in Version 9.22(2)</caption>
<tr><th>Identifier</th><th>Headline</th></tr>
<tr><td><p><a>CSCaa00002</a></p></td><td><p>ASA traceback and reload</p></td></tr></table>
<h3>Resolved Bugs in Version 9.22(1.1)</h3>
<table><tr><td>CSCaa00003</td><td>Deployment &amp; failover issue</td></tr></table>
<h3>Related Documentation</h3>
<table><tr><td>CSCaa00004</td><td>Not a bug table row</td></tr></table>
"""


def args(**values):
    defaults = dict(after=None, up_to=None, keyword=None, bug=None, include_open=False)
    defaults.update(values)
    return Namespace(**defaults)


class ParserTests(unittest.TestCase):
    def test_collects_rows_only_below_bug_headings(self):
        bugs = fixed_bugs.parse(PAGE)
        self.assertEqual(
            [(b.status, b.version, b.bug_id) for b in bugs],
            [("Open", "9.22(x)", "CSCaa00001"), ("Resolved", "9.22(2)", "CSCaa00002"), ("Resolved", "9.22(1.1)", "CSCaa00003")],
        )
        self.assertEqual(bugs[1].table, "Resolved Security Bugs in Version 9.22(2)")
        self.assertEqual(bugs[2].headline, "Deployment & failover issue")

    def test_ftd_10x_issue_headings_and_build_scope(self):
        page = (
            "<h2>Resolved issues in Version 10.1.5</h2>"
            "<table><caption>Table 3. Resolved security issues in Version 10.1.5</caption>"
            "<tr><td>CSCaa00005</td><td>x</td></tr></table>"
            "<table><caption>Table 5. Resolved functional issues in Version 10.1.5-47 and 10.1.5-531</caption>"
            "<tr><td>CSCaa00006</td><td>y</td></tr></table>"
        )
        bugs = fixed_bugs.parse(page)
        self.assertEqual([(b.version, b.scope) for b in bugs], [
            ("10.1.5", ""),
            ("10.1.5", "Resolved functional issues in Version 10.1.5-47 and 10.1.5-531"),
        ])


class FilterTests(unittest.TestCase):
    def test_version_key_formats(self):
        key = fixed_bugs.version_key
        self.assertLess(key("9.22(1)"), key("9.22(1.1)"))
        self.assertLess(key("9.22(1.1)"), key("9.22(2)"))
        self.assertLess(key("7.6.2"), key("7.6.2.1"))
        self.assertLess(key("7.6.9"), key("7.6.10"))
        self.assertEqual(key("7.6.0"), key("7.6"))
        self.assertIsNone(key("9.22(x)"))

    def test_after_keyword_and_open(self):
        bugs = fixed_bugs.parse(PAGE)
        self.assertEqual([b.bug_id for b in fixed_bugs.select(bugs, args(after="9.22(1.1)"))], ["CSCaa00002"])
        self.assertEqual([b.bug_id for b in fixed_bugs.select(bugs, args(keyword="FAILOVER"))], ["CSCaa00003"])
        self.assertEqual(len(fixed_bugs.select(bugs, args(include_open=True))), 3)
        self.assertEqual([b.bug_id for b in fixed_bugs.select(bugs, args(bug=["cscaa00002"]))], ["CSCaa00002"])

    def test_candidate_urls(self):
        self.assertTrue(fixed_bugs.candidate_urls("asa", "9.22")[0].endswith("/asa922/release/notes/asarn922.html"))
        self.assertTrue(fixed_bugs.candidate_urls("fmc", "7.6")[0].endswith("/760/threat-defense-release-notes-76.html"))
        self.assertTrue(fixed_bugs.candidate_urls("fdm", "10.1")[0].endswith("/100/device-manager-release-notes-10-0.html"))
        with self.assertRaises(ValueError):
            fixed_bugs.candidate_urls("ftd", "7")


INDEX = """
<a href="/c/en/us/td/docs/x/100/management-center-release-notes-10-0.html">Release Notes for Cisco Secure Firewall Threat Defense with Firewall Management Center, Version 10</a>
<a href="/c/en/us/td/docs/x/100/device-manager-release-notes-10-0.html">Release Notes for Cisco Secure Firewall Threat Defense with Firewall Device Manager, Version 10</a>
<a href="/c/en/us/td/docs/x/760/threat-defense-release-notes-76.html">Cisco Secure Firewall Threat Defense Release Notes, Version 7.6.x</a>
<a href="/c/en/us/td/docs/x/70/relnotes/firepower-release-notes-700.html">Cisco Firepower Release Notes, Version 7.0.x</a>
<a href="/c/en/us/td/docs/x/610/relnotes/hotfix.html">Firepower System Release Notes for Version 6.1.0, Hotfix CF</a>
<a href="/c/en/us/td/docs/asa/asa922/release/notes/asarn922.html">Release Notes for the Cisco Secure Firewall ASA, 9.22(x)</a>
<a href="/c/en/us/td/docs/asdm/7_22/release/notes/rn722.html">Release Notes for Cisco Secure Firewall ASDM, 7.22(x)</a>
"""


class IndexTests(unittest.TestCase):
    def test_find_release_notes_on_list_page(self):
        find = fixed_bugs.find_release_notes
        self.assertEqual(find("fmc", "10.1", INDEX), ["https://www.cisco.com/c/en/us/td/docs/x/100/management-center-release-notes-10-0.html"])
        self.assertTrue(find("fdm", "10.0", INDEX)[0].endswith("device-manager-release-notes-10-0.html"))
        self.assertTrue(find("ftd", "7.0", INDEX)[0].endswith("firepower-release-notes-700.html"))
        self.assertEqual(find("ftd", "6.1", INDEX), [])
        self.assertTrue(find("asa", "9.22", INDEX)[0].endswith("asarn922.html"))
        self.assertEqual(find("asa", "7.22", INDEX), [])

    def test_book_chapters_and_version_first_headings(self):
        book = "https://www.cisco.com/c/en/us/td/docs/x/670/relnotes/firepower-release-notes-670.html"
        chapter = book[:-5] + "/resolved_issues.html"
        pages = {
            book: '<a href="firepower-release-notes-670/welcome.html">Welcome</a>'
                  '<a href="firepower-release-notes-670/resolved_issues.html">Resolved Issues</a>',
            chapter: "<h2>Version 6.7.0.3 Resolved Issues</h2><table><tr><td>CSCaa00007</td><td>z</td></tr></table>",
        }
        with tempfile.TemporaryDirectory() as cache:
            for url, text in pages.items():
                name = re.sub(r"[^A-Za-z0-9._-]", "_", url.split("://", 1)[-1])
                Path(cache, name).write_text(text, encoding="utf-8")
            bugs = fixed_bugs.bugs_from(book, cache)
        self.assertEqual([(b.status, b.version, b.bug_id) for b in bugs], [("Resolved", "6.7.0.3", "CSCaa00007")])


if __name__ == "__main__":
    unittest.main()
