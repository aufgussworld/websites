# Strony

Strony internetowe narzędzi Kamila. Repozytorium jest publiczne – to tylko pliki stron, które i tak każdy może
obejrzeć w przeglądarce. Kod programów leży w osobnych, prywatnych repozytoriach (np. `aufgussworld/clockendar`).

| Katalog | Adres |
| --- | --- |
| `clockendar.eu/` | https://clockendar.eu (www.clockendar.eu przekierowuje tutaj) |

## Jak to działa

Serwer Hostinger VPS (89.116.23.45), ten sam co CRM agencji:

```
internet ──► brama Caddy (/srv/caddy, HTTPS)  ──►  kontener websites (Caddy, pliki z /srv/websites)
```

- `server/compose.yml` – kontener `websites` w sieci Docker `edge`, serwuje katalogi stron.
- `server/Caddyfile` – która domena to który katalog, nagłówki bezpieczeństwa.
- `server/edge-websites.caddy` – wpis dla wspólnej bramy (na serwerze `/srv/caddy/sites/websites.caddy`).
- `server/websites-sync.timer` – co 5 minut serwer pobiera nową wersję z gałęzi `main`. **Zmiana na stronie = commit
  i push do `main`, po kilku minutach jest w internecie.**

## Instalacja na serwerze (raz, jako root)

```
apt-get install -y git && git clone https://github.com/aufgussworld/websites /srv/websites && bash /srv/websites/server/install.sh
```

## Nowa strona

1. DNS domeny: rekord A `@` (i `www`) → `89.116.23.45`.
2. Katalog `<domena>/` z plikami strony.
3. Blok `http://<domena> { root * /srv/www/<domena>; import wspolne }` w `server/Caddyfile`.
4. Blok domeny w `server/edge-websites.caddy`, push, a na serwerze jeszcze raz `bash /srv/websites/server/install.sh`
   (brama musi poznać nową domenę, żeby wystawić certyfikat).
