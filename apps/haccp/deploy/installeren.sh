#!/usr/bin/env bash
# Installeert de HACCP-app op hk-haccp01 (Ubuntu Server 24.04), of werkt hem bij.
# Draai vanuit de map apps/haccp:   sudo bash deploy/installeren.sh
# Opnieuw draaien is veilig: de database, haccp.env en het certificaat blijven staan.
set -euo pipefail

BRON="$(cd "$(dirname "$0")/.." && pwd)"
APP=/opt/haccp
DATA=/var/lib/haccp
CONF=/etc/haccp

if [ "$(id -u)" -ne 0 ]; then
  echo "Draai dit met sudo: sudo bash deploy/installeren.sh"
  exit 1
fi

echo "== 1/9 Pakketten installeren"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-venv nginx sqlite3 openssl rsync curl >/dev/null

echo "== 2/9 Gebruiker en mappen"
id haccp >/dev/null 2>&1 || useradd --system --home-dir "$DATA" --shell /usr/sbin/nologin haccp
install -d -o haccp -g haccp -m 750 "$DATA"
install -d -o haccp -g haccp -m 750 /var/backups/haccp
install -d -o root -g haccp -m 750 "$CONF"
install -d -o root -g root -m 700 "$CONF/tls"
install -d -o root -g root -m 755 "$APP"

echo "== 3/9 App neerzetten in $APP"
rsync -a --delete --exclude '__pycache__' "$BRON/haccp" "$APP/"
install -m 644 "$BRON/wsgi.py" "$BRON/requirements.txt" "$APP/"
chown -R root:root "$APP/haccp"
chmod -R a+rX "$APP/haccp"

echo "== 4/9 Python-pakketten"
[ -d "$APP/venv" ] || /usr/bin/python3 -m venv "$APP/venv"
"$APP/venv/bin/pip" install -q --upgrade pip
"$APP/venv/bin/pip" install -q -r "$APP/requirements.txt"

echo "== 5/9 Instellingen"
if [ ! -f "$CONF/haccp.env" ]; then
  sed "s|^HACCP_GEHEIM=.*|HACCP_GEHEIM=$(openssl rand -hex 32)|" "$BRON/deploy/haccp.env.voorbeeld" > "$CONF/haccp.env"
  echo "   $CONF/haccp.env gemaakt. Vul de gegevens van Entra ID in."
fi
grep -q '^HACCP_BACKUP_MAP=' "$CONF/haccp.env" || echo 'HACCP_BACKUP_MAP=/var/backups/haccp' >> "$CONF/haccp.env"
chown root:haccp "$CONF/haccp.env"
chmod 640 "$CONF/haccp.env"
install -m 755 "$BRON/deploy/haccp-beheer" /usr/local/bin/haccp-beheer

echo "== 6/9 Certificaat"
if [ ! -f "$CONF/tls/haccp.key" ]; then
  openssl req -new -newkey rsa:2048 -nodes \
    -keyout "$CONF/tls/haccp.key" -out "$CONF/tls/haccp.csr" \
    -subj "/CN=haccp.intern.kernvers.nl/O=Kernvers Groep B.V." \
    -addext "subjectAltName=DNS:haccp.intern.kernvers.nl,DNS:hk-haccp01.intern.kernvers.nl" 2>/dev/null
  # Tijdelijk zelf ondertekend, tot het certificaat van Kernvers-CA er is.
  openssl x509 -req -in "$CONF/tls/haccp.csr" -signkey "$CONF/tls/haccp.key" -days 30 \
    -copy_extensions copyall -out "$CONF/tls/haccp.crt" 2>/dev/null
  chmod 600 "$CONF/tls/haccp.key"
  echo "   Aanvraag staat in $CONF/tls/haccp.csr. Laat die ondertekenen door Kernvers-CA."
fi

echo "== 7/9 Database (maakt hem aan, of werkt hem bij naar deze versie)"
# Even stoppen, zodat de oude versie niets schrijft terwijl de database wordt bijgewerkt.
# Toestellen bewaren wat ze in die paar seconden invullen in hun wachtrij.
systemctl stop haccp 2>/dev/null || true
haccp-beheer standaard-inrichting

echo "== 8/9 nginx en de service"
install -m 644 "$BRON/deploy/haccp-proxy.conf" /etc/nginx/snippets/haccp-proxy.conf
install -m 644 "$BRON/deploy/nginx-haccp.conf" /etc/nginx/sites-available/haccp
ln -sf /etc/nginx/sites-available/haccp /etc/nginx/sites-enabled/haccp
rm -f /etc/nginx/sites-enabled/default
nginx -t -q
systemctl enable -q nginx
systemctl reload nginx || systemctl restart nginx
install -m 644 "$BRON/deploy/haccp.service" /etc/systemd/system/haccp.service
systemctl daemon-reload
systemctl enable -q haccp
systemctl restart haccp
sleep 3

echo "== 9/9 Back-up en opruimen (timers)"
for unit in haccp-backup.service haccp-backup.timer haccp-opruimen.service haccp-opruimen.timer; do
  install -m 644 "$BRON/deploy/$unit" "/etc/systemd/system/$unit"
done
systemctl daemon-reload
systemctl enable -q --now haccp-backup.timer haccp-opruimen.timer
if [ -z "$(ls /var/backups/haccp/haccp-*.db.gz 2>/dev/null)" ]; then
  systemctl start haccp-backup.service || echo "   Eerste back-up mislukt. Kijk in: sudo journalctl -u haccp-backup -n 30"
fi

if curl -sk -o /dev/null -w "%{http_code}" https://127.0.0.1/inloggen | grep -q 200; then
  echo
  echo "Klaar. De app draait: https://haccp.intern.kernvers.nl"
else
  echo
  echo "De app reageert niet. Kijk in het log: sudo journalctl -u haccp -n 50"
  exit 1
fi
