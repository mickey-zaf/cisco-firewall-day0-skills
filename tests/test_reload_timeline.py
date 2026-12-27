import importlib.util
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "cisco-firewall-unexpected-reload" / "scripts" / "reload_timeline.py"
spec = importlib.util.spec_from_file_location("reload_timeline", SCRIPT)
reload_timeline = importlib.util.module_from_spec(spec)
sys.modules["reload_timeline"] = reload_timeline
spec.loader.exec_module(reload_timeline)

# Log excerpts from the public document "Troubleshoot Unexpected Secure Firewall and Firepower Reboot".
FILES = {
    "results/dir-archives/var-log/messages": """\
Jul 23 12:56:43 CSF1220-2 SF-IMS[61878]: [61878] K01sensor:CLI Stop [INFO] Stopping Cisco Secure Firewall 1220CX Threat Defense
Jul 23 12:57:03 CSF1220-2 SF-IMS[62749]: [62749] K69audit-startup-shutdown:stop [INFO] Cisco Secure Firewall 1220CX Threat Defense is shutting down
Jul 23 13:00:21 CSF1220-2 SF-IMS[10866]: [10866] S11audit-startup-shutdown:start [INFO] Cisco Secure Firewall 1220CX Threat Defense has started
""",
    "results/dir-archives/opt-cisco-platform-logs/ssp-shutdown.log": """\
#### Wed Jul 23 12:56:42 UTC 2025: FXOS shutdown started: pid = 61677 cmdline = /bin/sh/sbin/fxos_log_shutdown
root      1310     1  0 00:14 ?        00:00:00 /usr/sbin/acpid -c /etc/acpi/events
root      4593     1  0 00:14 ?        00:00:00 /usr/bin/python3 /ngfw/usr/local/sf/bin/sfipproxy
root     61074  4593  2 12:56 ?        00:00:00  \\_ /usr/bin/perl /ngfw/usr/local/sf/bin/exec_perl.pl 068f09e6-3825-11ee-a72c-e78d34d303cc 192.0.2.100 068f09e6-3825-11ee-a72c-e78d34d303cc SF::System::Privileged::RebootSystem
root     61097 61074  0 12:56 ?        00:00:00  |   \\_ /bin/sh /ngfw/usr/local/sf/bin/reboot.sh
root     61670 61097  0 12:56 ?        00:00:00  |       \\_ /bin/sh /sbin/shutdown -r now
root     61671 61670  0 12:56 ?        00:00:00  |           \\_ /bin/sh /sbin/exec_fxos_log_shutdown.sh
root     12649  5280  0 13:59 ?        00:01:06 npu_accel_mgr
#### Thu Jul 24 07:23:10 UTC 2025: FXOS shutdown started: pid = 36440 cmdline = /bin/sh/sbin/fxos_log_shutdown
root     12649  5280  0 13:59 ?        00:01:06 npu_accel_mgr
root     22189     1  0 Jul23 ?        00:00:01 sshd: /usr/sbin/sshd [listener] 0 of 10-100 startups
root     20963 22189  0 06:55 ?        00:00:00  \\_ sshd: admin [priv]
admin    20970 20963  0 06:55 ?        00:00:00  |   \\_ sshd: admin@pts/0
admin    21077 20970  0 06:55 pts/0    00:00:00  |       \\_ /ngfw/usr/bin/clish
admin    36024 21077  8 07:23 pts/0    00:00:01  |           \\_ /usr/bin/perl /usr/local/sf/bin/sfcli.pl reboot system
root     36088 36024  0 07:23 pts/0    00:00:00  |               \\_ /bin/sh /usr/local/sf/bin/reboot.sh
root     36433 36088  0 07:23 pts/0    00:00:00  |                   \\_ /bin/sh /sbin/shutdown -r now
""",
    "results/dir-archives/var-log/ASAconsole.log": """\
2025-08-09 01:06:35 !! !! First Crash in tid: 14834 signo: 11
2025-08-09 01:06:35 Corehelper: /opt/cisco/csp/cores/core.lina.11.14550.1754701595
2025-08-09 01:20:00 POST started...
""",
    "results/dir-archives/var-log/top.log": """\
Tue Jul 22 04:02:11 UTC 2025
top - 04:02:11 up 6 days, 13:57,  4 users,  load average: 2.23, 2.42, 2.59
Tue Jul 22 05:02:11 UTC 2025
top - 05:02:11 up 6 days, 14:57,  4 users,  load average: 2.23, 2.42, 2.59
Wed Jul 23 14:00:00 UTC 2025
top - 14:00:00 up 37 min,  1 user,  load average: 1.00, 1.00, 1.00
""",
    "results/dir-archives/var-common-platform_ts/opt/cisco/platform/logs/mce.log": """\
Hardware event. This is not a software error.
MCE 0
TIME 1745747035 Sun Apr 27 09:43:55 2025
MCG status:
Corrected error
MCA: MEMORY CONTROLLER RD_CHANNEL0_ERR
""",
    "results/command-outputs/for CORE in `ls var-data-cores _ grep core`; do file -var-data-cores-${CORE}; done.output":
        "/var/data/cores/core.lina.11.38967.1732272744.gz: gzip compressed data\n"
        "/var/data/cores/core.lina.11.100.1754701595.gz: gzip compressed data\n"
        "/var/data/cores/core.lina.11.200.1754701595.gz: gzip compressed data\n",
    "results/dir-archives/opt-cisco-platform-logs/messages": """\
2025-08-18T14:54:17+02:00 Firepower-module1/2 syslog-ng[1230]: syslog-ng shutting down; version='3.36.1'
2025-08-18T12:57:11+00:00 intel-x86-64/1 syslog-ng[1237]: syslog-ng starting up; version='3.36.1'
""",
    "results/dir-archives/mnt-disk0/crashinfo_lina.13949.20250808.235100": "crashinfo\n",
    "BC1/FPRM_A_TechSupport/sw_techsupportinfo": """\
System start time:          Tue Jul 22 21:57:44 2025
----- reset reason for Supervisor-module 1 (from Supervisor in slot 1) ---
1) At 612806449 usecs after Tue Jul 22 23:50:33 2025
    Reason: Reset Requested by CLI command reload
    Service:
2) No time
    Reason: Unknown
`show cores`
1 1234 Jul 25 11:41:12 2025 core.svc_sam_dme.6.1234.1753443666.gz
""",
}


class TimelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        root = Path(cls.folder.name, "bundle_extracted")
        stamp = time.mktime((2025, 12, 1, 0, 0, 0, 0, 0, -1))
        for relative, text in FILES.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            os.utime(path, (stamp, stamp))
        events, cls.scanned = reload_timeline.scan([root])
        cls.events = reload_timeline.deduplicate(events)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def find(self, text):
        return [e for e in self.events if text in e.event]

    def test_shutdown_triggers_from_process_tree(self):
        fmc = self.find("Reboot requested by the manager (FMC) 192.0.2.100")
        self.assertEqual(len(fmc), 1)
        self.assertEqual(fmc[0].time, datetime(2025, 7, 23, 12, 56, 42))
        self.assertEqual(len(self.find("reboot command in CLISH by user admin")), 1)

    def test_syslog_year_from_file_time_and_messages(self):
        started = self.find("Cisco software started")
        self.assertEqual(started[0].time, datetime(2025, 7, 23, 13, 0, 21))
        self.assertEqual(len(self.find("FTD graceful shutdown")), 1)

    def test_traceback_and_crash_files(self):
        self.assertEqual(len(self.find("LINA traceback")), 1)
        cores = {e.detail: e.time for e in self.events if e.category == "Core file"}
        self.assertEqual(cores["core.lina.11.38967.1732272744.gz"], datetime(2024, 11, 22, 10, 52, 24))
        self.assertEqual(cores["crashinfo_lina.13949.20250808.235100"], datetime(2025, 8, 8, 23, 51))
        self.assertEqual(len(self.find("LINA core file being written")), 1)

    def test_boot_estimated_from_uptime_only_on_change(self):
        boots = self.find("estimated from uptime")
        self.assertEqual([b.time for b in boots], [datetime(2025, 7, 15, 14, 5, 11), datetime(2025, 7, 23, 13, 23)])

    def test_fxos_reset_reasons_and_mce(self):
        reasons = self.find("FXOS reset reason")
        self.assertEqual(reasons[0].time, datetime(2025, 7, 22, 23, 50, 33))
        self.assertIn("Reset Requested by CLI command reload", reasons[0].event)
        self.assertIsNone(reasons[-1].time)
        self.assertEqual(len(self.find("Chassis start")), 1)
        mce = self.find("Machine Check Exception")
        self.assertEqual(mce[0].time, datetime(2025, 4, 27, 9, 43, 55))
        self.assertIn("Corrected error", mce[0].event)

    def test_mixed_time_zones_sorted_in_utc(self):
        shutdown = self.find("syslog-ng stopping")[0]
        boot = self.find("syslog-ng starting")[0]
        self.assertEqual(shutdown.utc, datetime(2025, 8, 18, 12, 54, 17))
        self.assertLess(self.events.index(shutdown), self.events.index(boot))

    def test_distinct_core_files_are_not_merged(self):
        names = [e.detail for e in self.events if e.category == "Core file"]
        self.assertIn("core.lina.11.100.1754701595.gz", names)
        self.assertIn("core.lina.11.200.1754701595.gz", names)
        self.assertIn("core.svc_sam_dme.6.1234.1753443666.gz", names)
        self.assertEqual(len(names), len(set(names)))

    def test_merged_events_keep_line_range(self):
        events = [
            reload_timeline.Event(datetime(2025, 1, 1, 0, 0, s), "UTC", "Hardware", "Hardware error (kernel)", f"x/messages:{n}", f"line {n}")
            for s, n in ((0, 10), (5, 11), (9, 12))
        ]
        merged = reload_timeline.deduplicate(events)
        self.assertEqual((len(merged), merged[0].count, merged[0].source), (1, 3, "x/messages:10-12"))

    def test_assumed_offset_for_logs_without_time_zone(self):
        event = reload_timeline.Event(datetime(2025, 1, 1, 10, 0), "", "Boot", "x", "f:1", "")
        reload_timeline.deduplicate([event], reload_timeline.parse_offset("+02:00"))
        self.assertEqual(event.utc, datetime(2025, 1, 1, 8, 0))


if __name__ == "__main__":
    unittest.main()
