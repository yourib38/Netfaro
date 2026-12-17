#!/usr/bin/env bash
# Zet de log-GUI op hk-log01: Grafana (de GUI), Loki (zoeken) en Alloy (leest de mappen in /var/log/ontvangen).
# Draai vanuit deze map:   sudo bash gui-installeren.sh
# Opnieuw draaien is veilig (werkt ook om bij te werken).
# Daarna: gui-certificaat.sh (certificaat van Kernvers-CA) en gui-entra.sh (inloggen met Microsoft).
set -euo pipefail
cd "$(dirname "$0")"
if [ "$(id -u)" -ne 0 ]; then echo "Draai dit met sudo: sudo bash gui-installeren.sh"; exit 1; fi

echo "== 1/8 Logserver zelf bijwerken (rsyslog, mappen)"
bash ../installeren.sh | tail -1

GEHEUGEN=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "$GEHEUGEN" -lt 5500 ]; then
  echo "   Let op: deze VM heeft ${GEHEUGEN} MB geheugen. Advies: 6 GB (6144 MB)."
fi

echo "== 2/8 Pakketbron van Grafana en pakketten"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq gnupg wget openssl nginx python3 >/dev/null
install -d -m 755 /etc/apt/keyrings
wget -q -O - https://apt.grafana.com/gpg.key | gpg --dearmor --yes -o /etc/apt/keyrings/grafana.gpg
echo "deb [signed-by=/etc/apt/keyrings/grafana.gpg] https://apt.grafana.com stable main" > /etc/apt/sources.list.d/grafana.list
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq grafana loki alloy >/dev/null
echo "   $(dpkg-query -W -f='grafana ${Version}, ' grafana)$(dpkg-query -W -f='loki ${Version}, ' loki)$(dpkg-query -W -f='alloy ${Version}' alloy)"

echo "== 3/8 Loki (logs 1 jaar doorzoekbaar)"
install -m 644 loki.yaml /etc/loki/config.yml
install -d -m 750 /var/lib/loki && chown -R loki: /var/lib/loki
systemctl enable -q loki
systemctl restart loki

echo "== 4/8 Alloy (leest /var/log/ontvangen)"
install -m 644 config.alloy /etc/alloy/config.alloy
usermod -aG adm alloy
systemctl enable -q alloy
systemctl restart alloy

echo "== 5/8 Grafana"
[ -f /etc/grafana/grafana.ini.origineel ] || cp /etc/grafana/grafana.ini /etc/grafana/grafana.ini.origineel
# grafana.ini van GitHub, maar een al ingestelde Entra-koppeling blijft staan
if grep -q '^client_id = [0-9a-f-]\{36\}$' /etc/grafana/grafana.ini 2>/dev/null; then
  CID=$(grep -m1 '^client_id = ' /etc/grafana/grafana.ini | awk '{print $3}')
  AAN=$(awk '/^\[auth.azuread\]/{s=1} s && /^enabled = /{print $3; exit}' /etc/grafana/grafana.ini)
else
  CID=""; AAN="false"
fi
install -m 640 -o root -g grafana grafana.ini /etc/grafana/grafana.ini
if [ -n "$CID" ]; then
  sed -i "/^\[auth.azuread\]/,/^\[/ s/^client_id = .*/client_id = $CID/" /etc/grafana/grafana.ini
  sed -i "/^\[auth.azuread\]/,/^\[/ s/^enabled = false$/enabled = $AAN/" /etc/grafana/grafana.ini
fi
if [ ! -s /etc/grafana/noodbeheer.wachtwoord ]; then
  openssl rand -base64 18 | tr -d '\n' > /etc/grafana/noodbeheer.wachtwoord
  echo "   Nood-account 'noodbeheer' gemaakt. Wachtwoord: sudo cat /etc/grafana/noodbeheer.wachtwoord (zet het in Vaultwarden)"
fi
[ -f /etc/grafana/entra.geheim ] || : > /etc/grafana/entra.geheim
chown root:grafana /etc/grafana/noodbeheer.wachtwoord /etc/grafana/entra.geheim
chmod 640 /etc/grafana/noodbeheer.wachtwoord /etc/grafana/entra.geheim
install -m 644 -o root -g grafana grafana-bron-loki.yaml /etc/grafana/provisioning/datasources/kernvers-loki.yaml
install -m 644 -o root -g grafana grafana-dashboards.yaml /etc/grafana/provisioning/dashboards/kernvers.yaml
install -d -m 755 -o root -g grafana /etc/grafana/provisioning/alerting
install -m 644 -o root -g grafana grafana-meldingen.yaml /etc/grafana/provisioning/alerting/kernvers-meldingen.yaml
install -d -o grafana -g grafana -m 755 /var/lib/grafana/dashboards/kernvers
install -m 644 -o grafana -g grafana dashboards/*.json /var/lib/grafana/dashboards/kernvers/
systemctl enable -q grafana-server
systemctl restart grafana-server

echo "== 6/8 Meldingen voor PIM+ (/status)"
install -m 755 logserver-meldingen.py /usr/local/sbin/logserver-meldingen
install -m 644 logserver-meldingen.service /etc/systemd/system/logserver-meldingen.service
systemctl daemon-reload
systemctl enable -q logserver-meldingen
systemctl restart logserver-meldingen

echo "== 7/8 HTTPS met nginx (https://logs.intern.kernvers.nl)"
install -d -m 755 /etc/logserver/www
install -m 644 kernvers-logo.svg /etc/logserver/www/logo.svg
install -d -m 750 /etc/logserver/tls
if [ ! -f /etc/logserver/tls/logs.key ]; then
  # Sleutel en aanvraag (CSR) voor Kernvers-CA. Tot het echte certificaat er is: tijdelijk zelf ondertekend.
  openssl req -new -newkey rsa:2048 -nodes -keyout /etc/logserver/tls/logs.key -out /etc/logserver/tls/logs.csr \
    -subj "/CN=logs.intern.kernvers.nl/O=Kernvers Groep B.V." \
    -addext "subjectAltName=DNS:logs.intern.kernvers.nl,DNS:hk-log01.intern.kernvers.nl" 2>/dev/null
  openssl x509 -req -in /etc/logserver/tls/logs.csr -signkey /etc/logserver/tls/logs.key -days 30 \
    -copy_extensions copy -out /etc/logserver/tls/logs.crt 2>/dev/null
  chmod 600 /etc/logserver/tls/logs.key
  echo "   Tijdelijk certificaat gemaakt. Aanvraag voor Kernvers-CA: /etc/logserver/tls/logs.csr"
fi
install -m 644 nginx-logs.conf /etc/nginx/sites-available/logs
ln -sf /etc/nginx/sites-available/logs /etc/nginx/sites-enabled/logs
rm -f /etc/nginx/sites-enabled/default
nginx -t -q
systemctl enable -q nginx
systemctl reload nginx || systemctl restart nginx

echo "== 8/8 Controle"
sleep 8
ok=1
for i in $(seq 1 20); do curl -fs http://127.0.0.1:3100/ready >/dev/null && break; sleep 3; done
curl -fs http://127.0.0.1:3100/ready >/dev/null && echo "   Loki: klaar" || { echo "   Loki: NIET klaar (journalctl -u loki -n 30)"; ok=0; }
systemctl is-active -q alloy && echo "   Alloy: draait" || { echo "   Alloy: draait NIET (journalctl -u alloy -n 30)"; ok=0; }
for i in $(seq 1 20); do curl -fs http://127.0.0.1:3000/api/health >/dev/null && break; sleep 3; done
curl -fs http://127.0.0.1:3000/api/health >/dev/null && echo "   Grafana: draait" || { echo "   Grafana: draait NIET (journalctl -u grafana-server -n 30)"; ok=0; }
curl -fs http://127.0.0.1:9095/status | head -1 | sed 's/^/   Status voor PIM+: /'
curl -fsk https://127.0.0.1/api/health -H 'Host: logs.intern.kernvers.nl' >/dev/null && echo "   nginx (HTTPS): werkt" || { echo "   nginx: werkt NIET"; ok=0; }
if [ "$ok" = 1 ]; then
  echo
  echo "Klaar. Open https://logs.intern.kernvers.nl vanaf een pc in beheer (VLAN 30)."
else
  exit 1
fi
