#!/bin/bash
# Jednorazowa instalacja stron na serwerze (jako root). Można uruchomić ponownie – niczego nie psuje.
#   apt-get install -y git && git clone https://github.com/aufgussworld/websites /srv/websites && bash /srv/websites/server/install.sh
set -euo pipefail
readonly DIR=/srv/websites EDGE=/srv/caddy
fail() { echo "BŁĄD: $*" >&2; exit 1; }

[ "$(id -u)" = 0 ] || fail "uruchom jako root"
[ -d "$DIR/.git" ] || fail "brak $DIR – najpierw git clone (patrz pierwsza linia skryptu)"
[ -d "$EDGE/sites" ] || fail "brak $EDGE/sites – brama Caddy nie jest zainstalowana"
docker network inspect edge >/dev/null 2>&1 || fail "brak sieci Docker edge"

echo "=== 1. Kontener websites ==="
docker run --rm --network none -v "$DIR:/srv/www:ro" caddy:2 \
  caddy validate --config /srv/www/server/Caddyfile --adapter caddyfile >/dev/null || fail "server/Caddyfile nie przeszedł sprawdzenia"
docker compose -f "$DIR/server/compose.yml" up -d

echo "=== 2. Automatyczne pobieranie zmian co 5 minut ==="
install -m 644 "$DIR/server/websites-sync.service" "$DIR/server/websites-sync.timer" /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now websites-sync.timer

echo "=== 3. Brama Caddy: sprawdzenie i przeładowanie ==="
# Najpierw sprawdzenie całej konfiguracji bramy z nowym plikiem, w osobnym kontenerze – zła nie trafia na serwer.
tmp=$(mktemp -d)
cp "$EDGE"/sites/*.caddy "$tmp"/ 2>/dev/null || true
cp "$DIR/server/edge-websites.caddy" "$tmp/websites.caddy"
docker run --rm --network none -v "$EDGE/config/Caddyfile:/etc/caddy/Caddyfile:ro" -v "$tmp:/srv/caddy/sites:ro" caddy:2 \
  caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null || { rm -rf "$tmp"; fail "konfiguracja bramy nie przeszła sprawdzenia – nic nie zmieniono"; }
rm -rf "$tmp"
install -m 644 "$DIR/server/edge-websites.caddy" "$EDGE/sites/websites.caddy"
(cd "$EDGE" && docker compose exec -T caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile)

echo "=== GOTOWE ==="
