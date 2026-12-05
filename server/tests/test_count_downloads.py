import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import count_downloads as cd  # noqa: E402


def access(ts, uri, status=200, method="GET"):
    return json.dumps({"level": "info", "ts": ts, "logger": "http.log.access.log0", "msg": "handled request",
                       "request": {"proto": "HTTP/1.1", "method": method, "host": "clockendar.eu", "uri": uri},
                       "status": status, "size": 100})


# 2026-12-05 12:00 UTC = 13:00 in Warsaw; 2026-12-05 23:30 UTC = 6 Dec 00:30 in Warsaw.
NOON, LATE = 1796479200.0, 1796520600.0


class CountTest(unittest.TestCase):
    def test_counts_downloads_and_checks(self):
        lines = [
            '{"level":"info","ts":1.0,"logger":"admin","msg":"started"}',  # Caddy's own log
            "not json",
            access(NOON, "/download/Clockendar-1.8.2.exe"),
            access(NOON + 1, "/download/Clockendar-1.8.2.exe?x=1"),
            access(NOON + 2, "/download/Clockendar-1.8.2.exe", method="HEAD"),   # not a download
            access(NOON + 3, "/download/Clockendar-1.8.2.exe", status=304),     # nothing sent
            access(NOON + 4, "/download/Clockendar-1.8.1.exe", status=404),
            access(NOON + 5, "/version.json"),
            access(LATE, "/download/Clockendar-1.8.2.exe"),
            access(LATE + 1, "/version.json"),
        ]
        stats = cd.tally(cd.empty(), cd.parse(lines))
        self.assertEqual(stats["downloads"]["total"], 3)
        self.assertEqual(stats["downloads"]["versions"], {"1.8.2": 3})
        self.assertEqual(stats["downloads"]["days"], {"2026-12-05": 2, "2026-12-06": 1})
        self.assertEqual(stats["checks"]["days"], {"2026-12-05": 1, "2026-12-06": 1})
        self.assertEqual(stats["last_ts"], LATE + 1)

    def test_never_counts_a_line_twice(self):
        lines = [access(NOON, "/download/Clockendar-1.8.2.exe"), access(NOON + 60, "/version.json")]
        stats = cd.tally(cd.empty(), cd.parse(lines))
        stats = cd.tally(stats, cd.parse(lines))  # the same lines come again with the next --since
        self.assertEqual(stats["downloads"]["total"], 1)
        self.assertEqual(stats["checks"]["days"], {"2026-12-05": 1})

    def test_keeps_no_visitor_data(self):
        line = json.loads(access(NOON, "/download/Clockendar-1.8.2.exe"))
        line["request"]["remote_ip"] = "203.0.113.7"
        stats = cd.tally(cd.empty(), cd.parse([json.dumps(line)]))
        self.assertNotIn("203.0.113.7", json.dumps(stats))


if __name__ == "__main__":
    unittest.main()
