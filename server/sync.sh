#!/bin/bash
# Pobiera nową wersję stron z GitHuba. Uruchamia go websites-sync.timer co 5 minut.
set -euo pipefail
cd /srv/websites
# Licznik pobrań (stats/clockendar.json). Jego błąd nie może zatrzymać pobierania zmian.
python3 server/count_downloads.py || echo "Licznik pobrań: błąd" >&2
git fetch -q origin main
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] && exit 0
before=$(sha256sum server/Caddyfile)
git reset -q --hard origin/main
if [ "$before" != "$(sha256sum server/Caddyfile)" ]; then
  docker compose -f server/compose.yml exec -T websites caddy reload --config /srv/www/server/Caddyfile --adapter caddyfile
fi
echo "Strony zaktualizowane do $(git rev-parse --short HEAD)"
