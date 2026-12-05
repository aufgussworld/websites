#!/usr/bin/env python3
"""Licznik pobrań clockendar.eu.

Kontener `websites` zapisuje w swoim dzienniku (stdout) tylko dwa rodzaje zapytań:
pobranie programu (/download/Clockendar-<wersja>.exe) i sprawdzenie aktualizacji
przez program (/version.json) – bez adresów IP i nagłówków (filtr w server/Caddyfile).
Ten skrypt, uruchamiany co 5 minut przez sync.sh, dolicza nowe wpisy do
stats/clockendar.json (poza gitem), który pokazuje strona clockendar.eu/statystyki/.
Zapisuje wyłącznie liczby: ile pobrań danej wersji i ile pobrań oraz sprawdzeń danego dnia.
"""
import datetime
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = "/srv/websites"
STATS = os.path.join(ROOT, "stats", "clockendar.json")
TZ = ZoneInfo("Europe/Warsaw")
DOWNLOAD = re.compile(r"^/download/Clockendar-(\d+\.\d+\.\d+)\.exe$")


def empty():
    return {"downloads": {"total": 0, "versions": {}, "days": {}}, "checks": {"days": {}}, "last_ts": 0.0}


def parse(lines):
    """Access-log entries of Caddy among the container's log lines: (ts, method, path, status)."""
    out = []
    for line in lines:
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not str(e.get("logger", "")).startswith("http.log.access"):
            continue
        req = e.get("request") or {}
        path = str(req.get("uri", "")).split("?", 1)[0]
        try:
            out.append((float(e["ts"]), str(req.get("method", "")), path, int(e.get("status", 0))))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def tally(stats, entries):
    """Adds entries newer than stats["last_ts"]; returns stats."""
    last = stats.get("last_ts", 0.0)
    for ts, method, path, status in sorted(entries):
        if ts <= last or method != "GET" or status != 200:
            continue
        day = datetime.datetime.fromtimestamp(ts, TZ).strftime("%Y-%m-%d")
        m = DOWNLOAD.match(path)
        if m:
            d = stats["downloads"]
            d["total"] += 1
            d["versions"][m.group(1)] = d["versions"].get(m.group(1), 0) + 1
            d["days"][day] = d["days"].get(day, 0) + 1
        elif path == "/version.json":
            c = stats["checks"]["days"]
            c[day] = c.get(day, 0) + 1
    if entries:
        stats["last_ts"] = max(last, max(e[0] for e in entries))
    return stats


def container_logs(since):
    cid = subprocess.run(["docker", "compose", "-f", os.path.join(ROOT, "server", "compose.yml"), "ps", "-q", "websites"],
                         capture_output=True, text=True, check=True).stdout.strip()
    if not cid:
        return []
    args = ["docker", "logs", cid]
    if since:
        args[2:2] = ["--since", datetime.datetime.fromtimestamp(since - 60, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")]
    r = subprocess.run(args, capture_output=True, text=True, check=True)
    return (r.stdout + "\n" + r.stderr).splitlines()


def main():
    try:
        with open(STATS, encoding="utf-8") as f:
            stats = json.load(f)
    except FileNotFoundError:
        stats = empty()
    stats = tally(stats, parse(container_logs(stats.get("last_ts", 0.0))))
    stats["updated"] = datetime.datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    os.makedirs(os.path.dirname(STATS), exist_ok=True)
    tmp = STATS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.chmod(tmp, 0o644)
    os.replace(tmp, STATS)


if __name__ == "__main__":
    sys.exit(main())
