#!/usr/bin/env bash
# Richt hk-log01 in als logserver (Ubuntu Server 24.04). Draai vanuit deze map:
#   sudo bash installeren.sh
# Opnieuw draaien is veilig.
set -euo pipefail
cd "$(dirname "$0")"
if [ "$(id -u)" -ne 0 ]; then
  echo "Draai dit met sudo: sudo bash installeren.sh"
  exit 1
fi

echo "== 1/4 rsyslog"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq rsyslog >/dev/null

echo "== 2/4 Map voor de ontvangen logs"
# rsyslog draait als gebruiker syslog, dus syslog moet in deze map kunnen schrijven.
install -d -o syslog -g adm -m 750 /var/log/ontvangen
chown -R syslog:adm /var/log/ontvangen

echo "== 3/4 Ontvangen op poort 514, per soort apparaat in een eigen map"
install -m 644 50-ontvangen.conf /etc/rsyslog.d/50-ontvangen.conf
install -m 644 apparaten.json /etc/rsyslog.d/apparaten.json
# Oude indeling (/var/log/ontvangen/<server>) verhuizen naar de nieuwe mappen.
if [ -d /var/log/ontvangen/hk-haccp01 ] && [ ! -e /var/log/ontvangen/linux/hk-haccp01 ]; then
  install -d -o syslog -g adm -m 750 /var/log/ontvangen/linux
  mv /var/log/ontvangen/hk-haccp01 /var/log/ontvangen/linux/hk-haccp01
fi
rsyslogd -N1 -f /etc/rsyslog.conf >/dev/null
systemctl enable -q rsyslog
systemctl restart rsyslog

# De logserver logt ook zijn eigen regels (inloggen, sudo) in zijn eigen map: hoofdkantoor/linux/hk-log01.
sed 's/target="10.1.30.41"/target="127.0.0.1"/' doorsturen.conf > /etc/rsyslog.d/60-logserver.conf
systemctl restart rsyslog

echo "== 4/4 Elke nacht inpakken en opruimen"
install -m 755 logserver-opruimen /usr/local/sbin/logserver-opruimen
install -m 644 logserver-opruimen.service logserver-opruimen.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q --now logserver-opruimen.timer

if ss -ltn | grep -q ':514 '; then
  echo
  echo "Klaar. hk-log01 luistert op TCP en UDP 514. Logs komen in /var/log/ontvangen/<locatie>/<soort>/<apparaat>."
else
  echo
  echo "rsyslog luistert niet op 514. Kijk in: sudo journalctl -u rsyslog -n 30"
  exit 1
fi
