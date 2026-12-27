"""List resolved (and optionally open) bugs from Cisco ASA, FTD, FMC and FDM release notes.

Finds the release notes of a release train on the Cisco release notes list page of the
product (falls back to the known URL patterns if that page cannot be used), downloads them
(or reads a saved copy), finds the "Resolved Bugs in Version X" / "Resolved issues in
Version X" sections - following the bug chapters of older, multi-page release notes - and
prints the bug IDs and headlines. Filters: versions newer than the installed one, a keyword
regular expression on the headline, or specific bug IDs.

Release notes list a selection of bugs. The Cisco Bug Search Tool is the authoritative
source: https://bst.cloudapps.cisco.com/bugsearch

Requires Python 3.9 or later and only the standard library.

Examples:
  python fixed_bugs_from_release_notes.py --product ftd --list
  python fixed_bugs_from_release_notes.py --product ftd --train 7.6 --after 7.6.2 --cache rn_cache
  python fixed_bugs_from_release_notes.py --product asa --train 9.22 --keyword "traceback|reload"
  python fixed_bugs_from_release_notes.py --product fmc --train 10.1 --bug CSCwo44267 --format json
  python fixed_bugs_from_release_notes.py --html saved_page.html --format csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from typing import Iterable, Optional, Sequence
from urllib.parse import urljoin

# Copyright 2026 Cisco Systems, Inc. and its affiliates
#
# SPDX-License-Identifier: Apache-2.0
__version__ = "1.0"

DOCS = "https://www.cisco.com/c/en/us/td/docs/security"
BUG_ID = re.compile(r"\bCSC[a-z]{2}\d{5}\b")
SECTION = re.compile(r"^(Resolved|Open)\s+(?:Security\s+)?(?:Bugs|Issues)\s+in\s+Version\s+(\S+)", re.IGNORECASE)
# Older release notes (for example 6.7): "Version 6.7.0.3 Resolved Issues" / "Version 6.7.0 Known Issues".
SECTION_VERSION_FIRST = re.compile(r"^Version\s+(\S+)\s+(Resolved|Open|Known)\s+(?:Bugs|Issues)\b", re.IGNORECASE)
# Table captions such as "Resolved functional issues in Version 10.1.5-47 and 10.1.5-531" limit a table to builds.
BUILD_SCOPE = re.compile(r"\b\d+(?:\.\d+){2,3}-\d+\b|\bonly\b", re.IGNORECASE)
HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


@dataclass
class Bug:
    status: str
    version: str
    bug_id: str
    headline: str
    table: str
    scope: str = ""


# Cisco support pages that list all release notes of a product.
INDEX_PAGES = {
    "asa": "https://www.cisco.com/c/en/us/support/security/adaptive-security-appliance-asa-software/products-release-notes-list.html",
    "ftd": "https://www.cisco.com/c/en/us/support/security/firepower-ngfw/products-release-notes-list.html",
    "fdm": "https://www.cisco.com/c/en/us/support/security/firepower-ngfw/products-release-notes-list.html",
    "fmc": "https://www.cisco.com/c/en/us/support/security/defense-center/products-release-notes-list.html",
}
ASA_TITLE = re.compile(r"^Release Notes for (?:the )?Cisco (?:Secure Firewall )?ASA(?: Series)?,\s*(\d+)\.(\d+)\(x\)", re.IGNORECASE)
# Up to 7.x one document covers FTD, FMC and FDM.
UNIFIED_TITLES = (
    re.compile(r"Threat Defense Release Notes, Version (\d+)\.(\d+)"),
    re.compile(r"^Cisco Firepower Release Notes, Version (\d+)\.(\d+)"),
    re.compile(r"^Firepower (?:System )?Release Notes,? (?:for )?Version (\d+)\.(\d+)"),
)
# From 10.x: one document per manager, covering all trains of the major version ("Version 10").
MANAGER_TITLE = re.compile(r"Threat Defense with Firewall (Management Center|Device Manager), Version (\d+)(?:\.(\d+))?")


def check_train(train: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)\.(\d+)", train.strip())
    if not match:
        raise ValueError(f"Train must look like 9.22, 7.6 or 10.0, not {train!r}")
    return int(match.group(1)), int(match.group(2))


def candidate_urls(product: str, train: str) -> list[str]:
    """Fallback when the release notes list page cannot be used: build the URL from the known patterns."""
    major, minor = check_train(train)
    if product == "asa":
        return [f"{DOCS}/asa/asa{major}{minor}/release/notes/asarn{major}{minor}.html"]
    base = f"{DOCS}/secure-firewall/release-notes/threat-defense"
    if major < 10:
        return [f"{base}/{major}{minor}0/threat-defense-release-notes-{major}{minor}.html"]
    name = "device-manager" if product == "fdm" else "management-center"
    return [f"{base}/{major}0/{name}-release-notes-{major}-0.html"]


def title_train(product: str, title: str) -> Optional[tuple[int, Optional[int]]]:
    """Return the (major, minor) train of a release notes link title; minor None covers all trains of a major."""
    if "hotfix" in title.lower():
        return None
    if product == "asa":
        match = ASA_TITLE.search(title)
        return (int(match.group(1)), int(match.group(2))) if match else None
    match = MANAGER_TITLE.search(title)
    if match:
        wanted = "Device Manager" if product == "fdm" else "Management Center"
        if match.group(1) != wanted:
            return None
        return int(match.group(2)), int(match.group(3)) if match.group(3) else None
    for pattern in UNIFIED_TITLES:
        match = pattern.search(title)
        if match:
            return int(match.group(1)), int(match.group(2))
    return None


def index_entries(product: str, page: str) -> list[tuple[tuple[int, Optional[int]], str, str]]:
    """Return (train, title, URL) for each release notes document on a list page."""
    entries, seen = [], set()
    for href, title in links(page, INDEX_PAGES[product]):
        train = title_train(product, title)
        if train and href not in seen:
            seen.add(href)
            entries.append((train, title, href))
    return entries


def find_release_notes(product: str, train: str, page: str) -> list[str]:
    major, minor = check_train(train)
    return [
        href for (doc_major, doc_minor), _, href in index_entries(product, page)
        if doc_major == major and doc_minor in (minor, None)
    ]


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href: Optional[str] = None
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "a":
            self.href, self.text = dict(attrs).get("href"), []

    def handle_data(self, data: str) -> None:
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href is not None:
            self.links.append((self.href, " ".join("".join(self.text).split())))
            self.href = None


def links(page: str, base: str) -> list[tuple[str, str]]:
    parser = LinkParser()
    parser.feed(page)
    parser.close()
    return [(urljoin(base, href), text) for href, text in parser.links if href and not href.startswith(("#", "mailto:"))]


def fetch(url: str, cache: Optional[str] = None, timeout: int = 60) -> str:
    """Download a page; with a cache folder, reuse a saved copy and save new downloads."""
    path = None
    if cache:
        os.makedirs(cache, exist_ok=True)
        path = os.path.join(cache, re.sub(r"[^A-Za-z0-9._-]", "_", url.split("://", 1)[-1]))
        if os.path.isfile(path):
            with open(path, encoding="utf-8", errors="replace") as handle:
                return handle.read()
    request = urllib.request.Request(url, headers={"User-Agent": f"fixed-bugs-from-release-notes/{__version__}"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        text = response.read().decode(charset, "replace")
    if path:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
    return text


def bugs_from(url: str, cache: Optional[str]) -> list[Bug]:
    """Parse a release notes page; for books split in chapters (7.1 and older), follow the bug chapters."""
    page = fetch(url, cache)
    bugs = parse(page)
    if bugs:
        return bugs
    book = url.rsplit(".html", 1)[0] + "/"
    chapters = [href for href, text in links(page, url) if href.startswith(book) and re.search(r"(?i)\bbugs?\b|\bissues\b", text)]
    for chapter in dict.fromkeys(chapters):
        bugs.extend(parse(fetch(chapter, cache)))
    return bugs

class ReleaseNotesParser(HTMLParser):
    """Collect bug table rows below the resolved/open bug headings."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.bugs: list[Bug] = []
        self.section: Optional[tuple[str, str, int]] = None
        self.heading: Optional[int] = None
        self.heading_text: list[str] = []
        self.caption: Optional[list[str]] = None
        self.table = ""
        self.row: Optional[list[str]] = None
        self.cell: Optional[list[str]] = None

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in HEADINGS:
            self.heading, self.heading_text = HEADINGS[tag], []
        elif tag == "caption":
            self.caption = []
        elif tag == "table":
            self.table = ""
        elif tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif tag in ("br", "p") and self.cell is not None:
            self.cell.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in HEADINGS and self.heading is not None:
            self.close_heading(self.heading, " ".join("".join(self.heading_text).split()))
            self.heading = None
        elif tag == "caption" and self.caption is not None:
            self.table = re.sub(r"^Table\s+\d+\.\s*", "", " ".join("".join(self.caption).split()))
            self.caption = None
        elif tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.close_row(self.row)
            self.row = None

    def handle_data(self, data: str) -> None:
        if self.heading is not None:
            self.heading_text.append(data)
        if self.caption is not None:
            self.caption.append(data)
        if self.cell is not None:
            self.cell.append(data)

    def close_heading(self, level: int, text: str) -> None:
        match = SECTION.match(text)
        reverse = None if match else SECTION_VERSION_FIRST.match(text)
        if match:
            self.section = (match.group(1).capitalize(), match.group(2), level)
        elif reverse:
            status = "Resolved" if reverse.group(2).lower() == "resolved" else "Open"
            self.section = (status, reverse.group(1), level)
        elif self.section is not None and level <= self.section[2]:
            # A heading at the same or a higher level ends the bug section.
            self.section = None

    def close_row(self, cells: list[str]) -> None:
        if self.section is None or len(cells) < 2:
            return
        match = BUG_ID.search(cells[0])
        if match:
            status, version, _ = self.section
            scope = self.table if BUILD_SCOPE.search(self.table) else ""
            self.bugs.append(Bug(status, version, match.group(0), cells[-1], self.table, scope))


def parse(html_text: str) -> list[Bug]:
    parser = ReleaseNotesParser()
    parser.feed(html_text)
    parser.close()
    return parser.bugs


def version_key(version: str) -> Optional[tuple[int, ...]]:
    """Turn 9.22(1.1), 7.6.2.1 or 10.0.0 into a comparable tuple; None for 9.22(x)."""
    parts = re.split(r"[.()]", version.strip().rstrip(")"))
    if not parts or not all(part.isdigit() for part in parts if part):
        return None
    numbers = [int(part) for part in parts if part]
    while len(numbers) > 2 and numbers[-1] == 0:
        numbers.pop()
    return tuple(numbers)


def select(bugs: Iterable[Bug], args: argparse.Namespace) -> list[Bug]:
    after = version_key(args.after) if args.after else None
    up_to = version_key(args.up_to) if args.up_to else None
    keyword = re.compile(args.keyword, re.IGNORECASE) if args.keyword else None
    wanted = {bug.upper() for bug in args.bug or []}
    selected = []
    for bug in bugs:
        if bug.status == "Open" and not args.include_open:
            continue
        key = version_key(bug.version)
        if after is not None and (key is None or key <= after):
            continue
        if up_to is not None and (key is None or key > up_to):
            continue
        if keyword and not keyword.search(bug.headline):
            continue
        if wanted and bug.bug_id.upper() not in wanted:
            continue
        selected.append(bug)
    return selected


def write(bugs: Sequence[Bug], output_format: str) -> None:
    if output_format == "json":
        json.dump([asdict(bug) for bug in bugs], sys.stdout, indent=2)
        print()
    elif output_format == "csv":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["status", "version", "bug_id", "headline", "table", "scope"])
        for bug in bugs:
            writer.writerow([bug.status, bug.version, bug.bug_id, bug.headline, bug.table, bug.scope])
    else:
        width = max([len(bug.version) + 1 for bug in bugs] + [8])
        print(f"{'Status':8} {'Version':{width}} {'Bug ID':10}  Headline")
        for bug in bugs:
            version = bug.version + ("*" if bug.scope else "")
            print(f"{bug.status:8} {version:{width}} {bug.bug_id:10}  {bug.headline}")
        scopes = sorted({(bug.version, bug.scope) for bug in bugs if bug.scope})
        if scopes:
            print("\n* Limited to specific builds or products:")
            for version, scope in scopes:
                print(f"  {version}: {scope}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="List resolved bugs from Cisco ASA, FTD, FMC and FDM release notes.",
        epilog="Release notes list a selection of bugs; the Bug Search Tool is the authoritative source. "
        "Filters compare versions, not builds: entries marked * apply only to the builds or products in their note.",
    )
    source = parser.add_argument_group("source (use --product and --train, or --url, or --html)")
    source.add_argument("--product", choices=("asa", "ftd", "fmc", "fdm"), help="product")
    source.add_argument("--train", help="release train, for example 9.22, 7.6 or 10.0")
    source.add_argument("--url", help="release notes URL (for pages the script does not know)")
    source.add_argument("--html", help="saved copy of a release notes page (offline use)")
    source.add_argument("--list", action="store_true", help="with --product: list the release notes found on the Cisco list page")
    parser.add_argument("--cache", metavar="DIR", help="folder to save downloaded pages and reuse them in later runs")
    filters = parser.add_argument_group("filters")
    filters.add_argument("--after", help="only versions newer than this one (for example the installed version)")
    filters.add_argument("--up-to", help="only versions up to and including this one (for example the upgrade target)")
    filters.add_argument("--keyword", help="regular expression on the headline, case-insensitive")
    filters.add_argument("--bug", action="append", help="bug ID to look up; repeat for more bugs")
    filters.add_argument("--include-open", action="store_true", help="also list the open bugs")
    parser.add_argument("--format", choices=("table", "csv", "json"), default="table", help="output format")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def load(args: argparse.Namespace, parser: argparse.ArgumentParser) -> tuple[str, list[Bug]]:
    if args.html:
        with open(args.html, encoding="utf-8", errors="replace") as handle:
            return args.html, parse(handle.read())
    if args.url:
        urls = [args.url]
    elif args.product and args.train:
        try:
            check_train(args.train)
            urls = find_release_notes(args.product, args.train, fetch(INDEX_PAGES[args.product], args.cache))
        except ValueError as error:
            parser.error(str(error))
        except (urllib.error.URLError, OSError) as error:
            print(f"Note: cannot read the release notes list ({error}); trying the known URL pattern.", file=sys.stderr)
            urls = []
        if not urls:
            print(f"Note: train {args.train} not found in the release notes list; trying the known URL pattern.", file=sys.stderr)
            urls = candidate_urls(args.product, args.train)
    else:
        parser.error("use --product and --train, or --url, or --html, or --product with --list")
    bugs, sources, errors = [], [], []
    for url in urls:
        try:
            found = bugs_from(url, args.cache)
        except (urllib.error.URLError, OSError) as error:
            errors.append(f"{url}: {error}")
            continue
        if found:
            bugs.extend(found)
            sources.append(url)
        else:
            errors.append(f"{url}: no bug tables found")
    if not bugs:
        raise RuntimeError("; ".join(errors) + ". Use --url with the release notes page from cisco.com.")
    return ", ".join(sources), bugs


def list_trains(product: str, cache: Optional[str]) -> None:
    for (major, minor), title, href in index_entries(product, fetch(INDEX_PAGES[product], cache)):
        train = f"{major}.{minor}" if minor is not None else f"{major}.x"
        print(f"{train:7} {title}\n        {href}")

def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.keyword:
        try:
            re.compile(args.keyword)
        except re.error as error:
            parser.error(f"invalid --keyword regular expression: {error}")
    for name in ("after", "up_to"):
        value = getattr(args, name)
        if value and version_key(value) is None:
            parser.error(f"invalid version for --{name.replace('_', '-')}: {value}")
    if args.list:
        if not args.product:
            parser.error("--list needs --product")
        try:
            list_trains(args.product, args.cache)
        except (urllib.error.URLError, OSError) as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        return 0
    try:
        source, bugs = load(args, parser)
    except (RuntimeError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    selected = select(bugs, args)
    write(selected, args.format)
    versions = sorted({bug.version for bug in selected}, key=lambda v: version_key(v) or ())
    print(f"\n{len(selected)} of {len(bugs)} bug entries from {source}", file=sys.stderr)
    if versions:
        print(f"Versions: {', '.join(versions)}", file=sys.stderr)
    for bug_id in sorted({bug.upper() for bug in args.bug or []} - {bug.bug_id.upper() for bug in selected}):
        print(f"{bug_id}: not found in these release notes with these filters; check the Bug Search Tool.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
