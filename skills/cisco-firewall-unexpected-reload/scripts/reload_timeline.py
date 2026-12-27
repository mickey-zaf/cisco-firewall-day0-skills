"""Build a reboot timeline from extracted Cisco Secure Firewall / Firepower troubleshoot bundles.

Scans the files that 'Troubleshoot Unexpected Secure Firewall and Firepower Reboot'
(https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/217663-troubleshoot-asa-or-ftd-unexpected-reloa.html)
uses, and lists boots, graceful shutdowns with their trigger, reset reasons, tracebacks,
core files, hardware errors and power events in time order.

Input: one or more folders - FTD/FMC bundles, FXOS chassis (FPRM/BC1) or module bundles
extracted with the Cisco Firewall Troubleshoot Bundle Extractor, or its 'important files'
folder. Files are only read.

Timestamps are shown as written in each log (some logs are UTC, others local time, and
platform logs are UTC during boot). Times converted from epoch values are UTC. When a log
line has no year, the year is taken from the file modification time.

Requires Python 3.9 or later and only the standard library.

Examples:
  python reload_timeline.py "device-troubleshoot_extracted"
  python reload_timeline.py "ftd_extracted" "chassis_BC1_all_extracted" --since "2025-07-22 00:00"
  python reload_timeline.py "ftd_important files" --format csv > timeline.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable, Iterator, Optional, Sequence

# Copyright 2026 Cisco Systems, Inc. and its affiliates
#
# SPDX-License-Identifier: Apache-2.0
__version__ = "1.0"

MONTHS = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
MAX_DETAIL = 220


@dataclass
class Event:
    time: Optional[datetime]
    tz: str
    category: str
    event: str
    source: str
    detail: str
    count: int = 1
    utc: Optional[datetime] = None


def parse_offset(text: str) -> Optional[timedelta]:
    """Return the UTC offset of a time zone label: UTC, GMT, Z, +02:00 or -0500; None if unknown."""
    text = text.strip().rstrip("~")
    if text in ("UTC", "GMT", "Z"):
        return timedelta(0)
    match = re.fullmatch(r"([+-])(\d{2}):?(\d{2})", text)
    if not match:
        return None
    offset = timedelta(hours=int(match.group(2)), minutes=int(match.group(3)))
    return -offset if match.group(1) == "-" else offset


# --------------------------------------------------------------------------- timestamps

ISO = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?")
# Fri Jul 25 10:28:51 UTC 2025 / [Sun Apr 27 05:17:10 2025] / #### Wed Jul 23 12:56:42 UTC 2025:
CTIME = re.compile(r"^[\s#\[]*(?:[A-Z][a-z]{2}\s+)?([A-Z][a-z]{2})\s+(\d{1,2})\s+(\d{2}):(\d{2}):(\d{2})(?:\s+([A-Z]{2,5}))?\s+(\d{4})\b")
# 2025 Oct 03 14:29:16 / 2025 Jul 30 23:31:02 UTC:4.1(30b) / 2023 Sep 21 13:53:13:4.1(30b)
YMD = re.compile(r"^\s*(\d{4})\s+([A-Z][a-z]{2})\s+(\d{1,2})\s+(\d{2}):(\d{2}):(\d{2})(?:\s+([A-Z]{2,5}))?")
# Jul 22 21:07:10 host ...   /   [Jul 23 13:15:22]
SYSLOG = re.compile(r"^[\s\[]*([A-Z][a-z]{2})\s+(\d{1,2})\s+(\d{2}):(\d{2}):(\d{2})\b")
# Tue Jul 22 23:50:33 2025 anywhere in a line
ANYCTIME = re.compile(r"([A-Z][a-z]{2})\s+([A-Z][a-z]{2})\s+(\d{1,2})\s+(\d{2}):(\d{2}):(\d{2})(?:\s+([A-Z]{2,5}))?\s+(\d{4})")


def make(year: str, month: str, day: str, h: str, m: str, s: str) -> Optional[datetime]:
    try:
        month_number = int(month) if month.isdigit() else MONTHS[month]
        return datetime(int(year), month_number, int(day), int(h), int(m), int(s))
    except (KeyError, ValueError):
        return None


def parse_time(line: str, default_year: int, file_month: int) -> tuple[Optional[datetime], str]:
    """Return (naive time as written in the log, time zone label)."""
    match = ISO.match(line)
    if match:
        tz = match.group(7) or ""
        return make(*match.group(1, 2, 3, 4, 5, 6)), "UTC" if tz in ("Z", "+00:00", "+0000") else tz
    match = CTIME.match(line)
    if match:
        return make(match.group(7), *match.group(1, 2, 3, 4, 5)), match.group(6) or ""
    match = YMD.match(line)
    if match:
        return make(*match.group(1, 2, 3, 4, 5, 6)), match.group(7) or ""
    match = SYSLOG.match(line)
    if match:
        month = MONTHS.get(match.group(1))
        if month is None:
            return None, ""
        # A month after the file's last change belongs to the previous year.
        year = default_year - 1 if month > file_month else default_year
        return make(str(year), *match.group(1, 2, 3, 4, 5)), ""
    return None, ""


def from_epoch(value: str) -> datetime:
    return datetime.fromtimestamp(int(value), tz=timezone.utc).replace(tzinfo=None)


def find_ctime(text: str) -> tuple[Optional[datetime], str]:
    match = ANYCTIME.search(text)
    if not match:
        return None, ""
    return make(match.group(8), *match.group(2, 3, 4, 5, 6)), match.group(7) or ""


# --------------------------------------------------------------------------- scanning helpers

class FileContext:
    def __init__(self, path: Path, root: Path) -> None:
        self.path = path
        self.name = f"{root.name}/{path.relative_to(root).as_posix()}"
        try:
            changed = datetime.fromtimestamp(path.stat().st_mtime)
        except OSError:
            changed = datetime.now()
        self.year, self.month = changed.year, changed.month

    def lines(self) -> Iterator[tuple[int, str]]:
        try:
            with self.path.open(encoding="utf-8", errors="replace") as handle:
                for number, line in enumerate(handle, 1):
                    yield number, line.rstrip("\r\n")
        except OSError as error:
            print(f"Warning: cannot read {self.name}: {error}", file=sys.stderr)

    def time(self, line: str) -> tuple[Optional[datetime], str]:
        return parse_time(line, self.year, self.month)

    def event(self, number: int, line: str, category: str, label: str, when=None, tz=None) -> Event:
        if when is None:
            when, tz = self.time(line)
        return Event(when, tz or "", category, label, f"{self.name}:{number}", clip(line))


def clip(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= MAX_DETAIL else text[: MAX_DETAIL - 3] + "..."


def scan_patterns(ctx: FileContext, rules: Sequence[tuple[re.Pattern, str, str]]) -> Iterator[Event]:
    for number, line in ctx.lines():
        for pattern, category, label in rules:
            if pattern.search(line):
                yield ctx.event(number, line, category, label)
                break


def rule(pattern: str, category: str, label: str) -> tuple[re.Pattern, str, str]:
    return re.compile(pattern), category, label


MESSAGES_RULES = (
    rule(r"Threat Defense is shutting down", "Shutdown", "FTD graceful shutdown"),
    rule(r"Stopping Cisco (Secure Firewall|Firepower)", "Shutdown", "Cisco software stopping (graceful)"),
    rule(r"(Threat Defense|Management Center) has started", "Boot", "Cisco software started"),
    rule(r"FXOS shutdown log started", "Shutdown", "FXOS shutdown logging started (graceful)"),
    rule(r"syslog-ng shutting down", "Shutdown", "OS graceful shutdown (syslog-ng stopping)"),
    rule(r"syslog-ng starting up", "Boot", "OS boot (syslog-ng starting)"),
    rule(r"kernel: .*Linux version", "Boot", "Kernel boot"),
    rule(r"Kernel panic", "Traceback", "Kernel panic"),
    rule(r"Out of memory: Kill|invoked oom-killer", "Process", "Out-of-memory killer"),
    rule(r"\[Hardware Error\]", "Hardware", "Hardware error (kernel)"),
)
ASACONSOLE_RULES = (
    rule(r"First Crash in tid", "Traceback", "LINA traceback (crash)"),
    rule(r"Writing live core file|Coredump starting", "Traceback", "LINA core dump started"),
    rule(r"Corehelper: ", "Traceback", "LINA core file being written"),
    rule(r"POST started", "Boot", "LINA boot (POST started)"),
)
SSP_PM_RULES = (
    rule(r"Beginning System Shutdown request", "Shutdown", "Application shutdown requested (ssp-pm)"),
    rule(r"Upgrade process ready for reboot", "Upgrade", "Upgrade process ready for reboot"),
)
DMESG_RULES = (
    rule(r"Kernel panic", "Traceback", "Kernel panic"),
    rule(r"\[Hardware Error\]|mce: ", "Hardware", "Hardware error (kernel)"),
)
NPU_RULES = (rule(r"REBOOTING the device", "Hardware", "NPU accelerator failure - device reboot"),)
DME_RULES = (
    rule(r"(?i)CATERR", "Hardware", "CATERR (processor catastrophic error)"),
    rule(r"(?i)power.?cycl\w*.*blade|blade.*power.?cycl", "Power", "Blade power cycle"),
)
SEL_RULES = (
    rule(r"(?i)CATERR", "Hardware", "CATERR (processor catastrophic error)"),
    rule(r"OS stop/shutdown", "Shutdown", "OS stop/shutdown (SEL)"),
    rule(r'New state is "Power', "Power", "Host power transition (SEL)"),
    rule(r"Platform Reset ISR", "Reset reason", "Platform reset (SEL)"),
    rule(r"(?i)watchdog reset", "Reset reason", "Watchdog reset (SEL)"),
)


# --------------------------------------------------------------------------- specific files

PS_TIME = re.compile(r"\s\d{1,2}:\d{2}:\d{2}\s(.*)$")
SHUTDOWN_CMD = re.compile(r"/sbin/shutdown|/reboot\.sh|kp_reboot\.sh")
TRIGGERS = (
    (re.compile(r"Software Upgrade"), "Software upgrade"),
    (re.compile(r"RebootSystem"), "Reboot requested by the manager (FMC)"),
    (re.compile(r"sfcli\.pl reboot"), "reboot command in CLISH"),
    (re.compile(r"PBTN"), "Physical power button pressed"),
    (re.compile(r"npu_accel_mgr"), "Requested by npu_accel_mgr (NPU accelerator)"),
    (re.compile(r"poshd"), "Requested by poshd (power issue or power button)"),
    (re.compile(r"lina_monitor"), "LINA state change (reload command, LINA traceback, or HA synchronization)"),
    (re.compile(r"reboot\.sh"), "reboot.sh - check the parent processes"),
)


def command(line: str) -> tuple[int, str]:
    """Return (tree depth, command) of a 'ps -ef --forest' line."""
    match = PS_TIME.search(line)
    text = match.group(1) if match else line
    depth = text.find("\\_")
    return depth, text[depth + 2:].strip() if depth >= 0 else text.strip()


def shutdown_trigger(block: list[str]) -> tuple[str, str]:
    """Classify the parents of the shutdown command in a process tree."""
    index = next((i for i, line in enumerate(block) if "/sbin/shutdown" in line), None)
    if index is None:
        index = next((i for i, line in enumerate(block) if SHUTDOWN_CMD.search(line)), None)
    if index is None:
        return "Trigger not identified - read the process tree", ""
    depth, cmd = command(block[index])
    chain = [cmd]
    for line in reversed(block[:index]):
        parent_depth, parent_cmd = command(line)
        if parent_depth < depth:
            chain.insert(0, parent_cmd)
            depth = parent_depth
            if depth < 0:
                break
    text = " > ".join(chain)
    shown = " > ".join(chain[-4:])
    for pattern, label in TRIGGERS:
        if pattern.search(text):
            if label.startswith("Reboot requested by the manager"):
                peer = re.search(r"exec_perl\.pl\s+(\S+)\s+(\S+)", text)
                if peer:
                    label += f" {peer.group(2)} (UUID {peer.group(1)})"
            elif label.startswith("reboot command"):
                user = re.search(r"sshd: (\S+?)@", text) or re.search(r"sshd: (\S+) \[priv\]", text)
                if user:
                    label += f" by user {user.group(1)}"
            return label, shown
    return "Trigger not identified - read the process tree", shown


def scan_ssp_shutdown(ctx: FileContext) -> Iterator[Event]:
    lines = list(ctx.lines())
    starts = [i for i, (_, line) in enumerate(lines) if "FXOS shutdown started" in line]
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else min(len(lines), start + 3000)
        number, line = lines[start]
        label, chain = shutdown_trigger([text for _, text in lines[start + 1:end]])
        event = ctx.event(number, line, "Shutdown", f"Graceful shutdown/reboot - {label}")
        if chain:
            event.detail = clip(chain)
        yield event


def scan_portmgr(ctx: FileContext) -> Iterator[Event]:
    last: tuple[Optional[datetime], str] = (None, "")
    for number, line in ctx.lines():
        when, tz = ctx.time(line)
        if when:
            last = (when, tz)
        match = re.search(r"(?i)last reset cause\W*(.*)", line)
        if match:
            when, tz = (when, tz) if when else (last[0], f"{last[1]}~".strip())
            yield ctx.event(number, line, "Reset reason", f"Last reset cause: {clip(match.group(1))[:80]}", when, tz)


def scan_mce(ctx: FileContext) -> Iterator[Event]:
    lines = list(ctx.lines())
    for index, (number, line) in enumerate(lines):
        match = re.match(r"\s*TIME (\d{9,10})\b", line)
        if not match:
            continue
        record = [text for _, text in lines[index + 1:index + 12]]
        kind = next((t.strip() for t in record if re.search(r"(?i)corrected error|uncorrected", t)), "")
        source = next((t.strip() for t in record if t.startswith("MCA:")), "")
        label = "Machine Check Exception" + (f" - {kind}" if kind else "")
        event = ctx.event(number, line, "Hardware", label, from_epoch(match.group(1)), "UTC")
        event.detail = clip(" | ".join(x for x in (line.strip(), kind, source) if x))
        yield event


UPTIME = re.compile(r"\bup\s+(?:(\d+)\s+days?,\s*)?(?:(\d+):(\d{2})|(\d+)\s+min)")


def scan_top(ctx: FileContext) -> Iterator[Event]:
    """Estimate boot times as sample time minus uptime; a new boot time means a reboot."""
    sample: tuple[Optional[datetime], str] = (None, "")
    boots: list[tuple[datetime, str, int, str]] = []
    for number, line in ctx.lines():
        if not line.startswith("top - "):
            when, tz = ctx.time(line)
            if when:
                sample = (when, tz)
            continue
        match = UPTIME.search(line)
        clock = re.match(r"top - (\d{2}):(\d{2}):(\d{2})", line)
        if not (match and clock and sample[0]):
            continue
        when = sample[0].replace(hour=int(clock.group(1)), minute=int(clock.group(2)), second=int(clock.group(3)))
        days = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0) * 60 + int(match.group(3) or 0) if match.group(2) else int(match.group(4))
        boot = when - timedelta(days=days, minutes=minutes)
        if not boots or abs((boot - boots[-1][0]).total_seconds()) > 600:
            boots.append((boot, sample[1], number, line))
    for boot, tz, number, line in boots:
        yield ctx.event(number, line, "Boot", "Boot time estimated from uptime (+/- 2 min)", boot, tz)


def scan_sw_techsupport(ctx: FileContext) -> Iterator[Event]:
    """FXOS show system reset-reason, show system uptime and show cores outputs."""
    lines = list(ctx.lines())
    block_end = -1
    for index, (number, line) in enumerate(lines):
        for name, when, tz, label in crash_files(line):
            yield Event(when, tz, "Core file", label, f"{ctx.name}:{number}", name)
        if "reset reason for" in line.lower():
            block_end = index + 400
        start = re.search(r"System start time:\s*(.*)", line)
        if start:
            when, tz = find_ctime(start.group(1))
            if when:
                yield ctx.event(number, line, "Boot", "Chassis start (show system uptime)", when, tz)
        if index > block_end:
            continue
        at = re.search(r"At \d+ usecs after (.*)", line)
        if not (at or line.strip() == "No time" or re.match(r"\s*\d+\)\s+No time", line)):
            continue
        reason = next((t for _, t in lines[index + 1:index + 4] if "Reason:" in t), "")
        label = "FXOS reset reason: " + (reason.split("Reason:", 1)[1].strip() if reason else "?")
        when, tz = find_ctime(at.group(1)) if at else (None, "")
        event = ctx.event(number, line, "Reset reason", label, when, tz)
        event.detail = clip(f"{line.strip()} {reason.strip()}")
        yield event


def scan_kernel_trace(ctx: FileContext) -> Iterator[Event]:
    """FXOS show logging onboard internal reset-reason output."""
    lines = list(ctx.lines())
    for index, (number, line) in enumerate(lines):
        match = re.search(r"Reset Reason \((SW|HW)\):\s*(.*)", line)
        if not match:
            continue
        text = line + " " + (lines[index + 1][1] if index + 1 < len(lines) else "")
        reason = re.sub(r"\s+at time .*", "", match.group(2)).strip()
        when, tz = find_ctime(text.split("at time", 1)[1]) if "at time" in text else (None, "")
        event = ctx.event(number, line, "Reset reason", f"OBFL reset reason ({match.group(1)}): {reason}", when, tz)
        event.detail = clip(text)
        yield event


# --------------------------------------------------------------------------- core and crash files

CORE_NAMES = (
    (re.compile(r"\bcore\.([A-Za-z0-9_\-]+)\.\d+\.\d+\.(\d{10})(?:\.gz)?\b"), "core file ({0})"),
    (re.compile(r"\bminidump_(\d{10})_\S*?\.dmp\b"), "minidump file"),
    (re.compile(r"\bsnort3-crashinfo\.(\d{10})(?:\.\d+)?\b"), "Snort 3 crashinfo"),
)
CRASHINFO = re.compile(r"\bcrashinfo_([A-Za-z0-9]+)\.\d+\.(\d{8})\.(\d{6})\b")


def crash_files(text: str) -> Iterator[tuple[str, Optional[datetime], str, str]]:
    """Yield (name, time, time zone, label) for crash file names found in text."""
    for pattern, label in CORE_NAMES:
        for match in pattern.finditer(text):
            epoch = match.group(2) if pattern.groups == 2 else match.group(1)
            yield match.group(0), from_epoch(epoch), "UTC", label.format(match.group(1))
    for match in CRASHINFO.finditer(text):
        day, clock = match.group(2), match.group(3)
        when = make(day[:4], day[4:6], day[6:], clock[:2], clock[2:4], clock[4:])
        yield match.group(0), when, "", f"crashinfo file ({match.group(1)})"


def scan_core_listing(ctx: FileContext) -> Iterator[Event]:
    for number, line in ctx.lines():
        for name, when, tz, label in crash_files(line):
            yield Event(when, tz, "Core file", label, f"{ctx.name}:{number}", name)


# --------------------------------------------------------------------------- dispatch

ROTATED = r"(?:\.\d+)?$"
HANDLERS: tuple[tuple[re.Pattern, Callable[[FileContext], Iterable[Event]]], ...] = (
    (re.compile(r"^messages" + ROTATED), lambda c: scan_patterns(c, MESSAGES_RULES)),
    (re.compile(r"^ssp-pm\.log" + ROTATED), lambda c: scan_patterns(c, SSP_PM_RULES)),
    (re.compile(r"^ssp-shutdown\.log" + ROTATED), scan_ssp_shutdown),
    (re.compile(r"^portmgr\.out" + ROTATED), scan_portmgr),
    (re.compile(r"^(?i:asaconsole)\.log" + ROTATED), lambda c: scan_patterns(c, ASACONSOLE_RULES)),
    (re.compile(r"^mce\.log" + ROTATED), scan_mce),
    (re.compile(r"^dmesg\.log" + ROTATED), lambda c: scan_patterns(c, DMESG_RULES)),
    (re.compile(r"^npu_accel_mgr\.log" + ROTATED), lambda c: scan_patterns(c, NPU_RULES)),
    (re.compile(r"^top(out)?\.log" + ROTATED), scan_top),
    (re.compile(r"^sw_techsupportinfo$"), scan_sw_techsupport),
    (re.compile(r"^sw_kernel_trace_log$"), scan_kernel_trace),
    (re.compile(r"^svc_sam_dme\.log" + ROTATED), lambda c: scan_patterns(c, DME_RULES)),
    (re.compile(r"^for CORE in"), scan_core_listing),
    (re.compile(r"^(list_of_device_cores|prune_cores\.log)" + ROTATED), scan_core_listing),
)
SEL_FILE = re.compile(r"^(obfl-log|sel)")


def scan(roots: Sequence[Path]) -> tuple[list[Event], Counter]:
    events: list[Event] = []
    scanned: Counter = Counter()
    for root in roots:
        for folder, _, files in os.walk(root):
            for name in files:
                path = Path(folder, name)
                ctx = FileContext(path, root)
                # Crash files present in the bundle itself, for example crashinfo in mnt-disk0.
                for found, when, tz, label in crash_files(name):
                    if found == name or name.startswith(found):
                        events.append(Event(when, tz, "Core file", label, ctx.name, found))
                handler = next((h for pattern, h in HANDLERS if pattern.search(name)), None)
                if handler is None and SEL_FILE.match(name) and "CIMC" in str(path):
                    handler = lambda c: scan_patterns(c, SEL_RULES)  # noqa: E731
                if handler is None:
                    continue
                scanned[re.sub(r"\.\d+$", "", name)] += 1
                events.extend(handler(ctx))
    return events, scanned


def deduplicate(events: list[Event], assume: timedelta = timedelta(0)) -> list[Event]:
    """Sort by UTC, keep one entry per crash file, and merge repeats of the same event within 60 seconds.

    Logs without a known time zone are assumed to be at the 'assume' offset from UTC.
    """
    seen_files: set[str] = set()
    unique = []
    for event in events:
        if event.category == "Core file":
            if event.detail in seen_files:
                continue
            seen_files.add(event.detail)
        if event.time is not None:
            offset = parse_offset(event.tz)
            event.utc = event.time - (assume if offset is None else offset)
        unique.append(event)
    unique.sort(key=lambda e: (e.utc is None, e.utc or datetime.min, e.source))
    merged: list[Event] = []
    for event in unique:
        previous = merged[-1] if merged else None
        if (
            previous
            and event.category != "Core file"
            and previous.utc and event.utc
            and previous.event == event.event
            and previous.source.rsplit(":", 1)[0] == event.source.rsplit(":", 1)[0]
            and (event.utc - previous.utc).total_seconds() <= 60
        ):
            # Keep the first detail and the full line range so that no evidence location is lost.
            previous.count += 1
            first = previous.source.rsplit(":", 1)[1].split("-")[0]
            previous.source = f"{event.source.rsplit(':', 1)[0]}:{first}-{event.source.rsplit(':', 1)[1]}"
            continue
        merged.append(event)
    return merged


def parse_bound(value: str) -> datetime:
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(f"use YYYY-MM-DD [HH:MM[:SS]], not {value!r}")


def offset_argument(value: str) -> timedelta:
    offset = parse_offset(value)
    if offset is None:
        raise argparse.ArgumentTypeError(f"use UTC or an offset such as +01:00 or -05:00, not {value!r}")
    return offset


def stamp(value: Optional[datetime]) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else ""


def write(events: Sequence[Event], output_format: str) -> None:
    columns = ["utc", "logged_time", "logged_tz", "category", "event", "count", "source", "detail"]
    rows = [[stamp(e.utc), stamp(e.time), e.tz, e.category, e.event, e.count, e.source, e.detail] for e in events]
    if output_format == "json":
        json.dump([dict(zip(columns, row)) for row in rows], sys.stdout, indent=2)
        print()
        return
    if output_format == "csv":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)
        return
    print(f"{'UTC (sort order)':20} {'Category':12} Event")
    for e in events:
        repeat = f" (x{e.count})" if e.count > 1 else ""
        print(f"{stamp(e.utc) or '(no time)':20} {e.category:12} {e.event}{repeat}")
        logged = f"logged as {stamp(e.time)} {e.tz or '(no time zone)'}" if e.time else "no timestamp"
        print(f"{'':33}{e.source}  [{logged}]")
        print(f"{'':33}{e.detail}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a reboot timeline from extracted Cisco Secure Firewall / Firepower troubleshoot bundles.",
        epilog="Events are sorted and filtered in UTC. Logs without a time zone are converted with --assume-offset; "
        "check the device time zone (platform logs are UTC during boot).",
    )
    parser.add_argument("folders", nargs="+", type=Path, help="extracted bundle folders (preferred) or 'important files' folders")
    parser.add_argument("--assume-offset", type=offset_argument, default=timedelta(0), metavar="OFFSET",
                        help="UTC offset of logs without a time zone, for example +01:00 (default: UTC)")
    parser.add_argument("--since", type=parse_bound, help="only events at or after this UTC time (YYYY-MM-DD [HH:MM])")
    parser.add_argument("--until", type=parse_bound, help="only events at or before this UTC time (YYYY-MM-DD [HH:MM])")
    parser.add_argument("--format", choices=("table", "csv", "json"), default="table", help="output format")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    missing = [str(folder) for folder in args.folders if not folder.is_dir()]
    if missing:
        parser.error(f"not a folder: {', '.join(missing)}")
    events, scanned = scan(args.folders)
    events = deduplicate(events, args.assume_offset)
    if args.since or args.until:
        events = [
            e for e in events
            if e.utc is None
            or ((args.since is None or e.utc >= args.since) and (args.until is None or e.utc <= args.until))
        ]
    write(events, args.format)

    summary = ", ".join(f"{name} ({count})" for name, count in sorted(scanned.items())) or "none"
    print(f"\n{len(events)} events. Files scanned: {summary}", file=sys.stderr)
    if not scanned:
        print("No known log files found. Point the script to an extracted bundle (see the extractor).", file=sys.stderr)
    elif not any(name.startswith(("messages", "ssp-shutdown.log", "portmgr.out")) for name in scanned):
        print("Note: no messages, ssp-shutdown.log or portmgr.out found; the input can be partial. "
              "Prefer the full extracted bundle folder.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())