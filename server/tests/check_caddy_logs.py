#!/usr/bin/env python3
"""Sprawdza dziennik prawdziwego Caddy (workflow „Serwer”) po serii zapytań:
do dziennika trafiają tylko pobrania i sprawdzenia aktualizacji, bez adresów IP i nagłówków,
a count_downloads liczy je poprawnie. Użycie: check_caddy_logs.py <plik z `docker logs`>."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import count_downloads as cd  # noqa: E402

lines = open(sys.argv[1], encoding="utf-8").read().splitlines()
access = [json.loads(l) for l in lines if l.startswith("{") and '"http.log.access' in l]
problems = []

for e in access:
    path = e.get("request", {}).get("uri", "").split("?")[0]
    if not (path.startswith("/download/") or path == "/version.json"):
        problems.append(f"zapisane zapytanie, które nie powinno trafić do dziennika: {path}")
    for key in ("remote_ip", "remote_port", "client_ip", "headers", "tls"):
        if key in e.get("request", {}):
            problems.append(f"w dzienniku zostało pole request>{key}")
    if "resp_headers" in e or "user_id" in e:
        problems.append("w dzienniku zostały nagłówki odpowiedzi albo user_id")
    if re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", json.dumps(e)):
        problems.append("w dzienniku jest adres IP")

stats = cd.tally(cd.empty(), cd.parse(lines))
want = {"total": 1, "versions": {"1.8.2": 1}}
got = {"total": stats["downloads"]["total"], "versions": stats["downloads"]["versions"]}
if got != want:
    problems.append(f"pobrania: {got}, oczekiwane {want}")
if sum(stats["checks"]["days"].values()) != 1:
    problems.append(f"sprawdzenia aktualizacji: {stats['checks']['days']}, oczekiwane 1")

print(f"Wpisów w dzienniku: {len(access)}")
if problems:
    print("\n".join(problems))
    sys.exit(1)
print("Dziennik i licznik w porządku.")
