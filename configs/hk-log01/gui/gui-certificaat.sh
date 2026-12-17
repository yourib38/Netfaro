#!/usr/bin/env bash
# Zet het certificaat van Kernvers-CA op de log-GUI, in plaats van het tijdelijke.
# Vooraf naar /tmp kopiëren:
#   /tmp/logs.cer         het certificaat (aanvraag: /etc/logserver/tls/logs.csr, template WebServer)
#   /tmp/kernvers-ca.cer  het rootcertificaat van Kernvers-CA (mag ontbreken als het er al staat)
# Draai:   sudo bash gui-certificaat.sh
set -euo pipefail
if [ "$(id -u)" -ne 0 ]; then echo "Draai dit met sudo: sudo bash gui-certificaat.sh"; exit 1; fi
TLS=/etc/logserver/tls
CA_DOEL=/usr/local/share/ca-certificates/kernvers-ca.crt
naar_pem() { if grep -q "BEGIN CERTIFICATE" "$1"; then openssl x509 -in "$1" -out "$2"; else openssl x509 -inform DER -in "$1" -out "$2"; fi; }

if [ -f /tmp/kernvers-ca.cer ]; then
  naar_pem /tmp/kernvers-ca.cer "$CA_DOEL"; chmod 644 "$CA_DOEL"; update-ca-certificates >/dev/null
fi
[ -f "$CA_DOEL" ] || { echo "Rootcertificaat van Kernvers-CA ontbreekt (/tmp/kernvers-ca.cer)."; exit 1; }
[ -f /tmp/logs.cer ] || { echo "/tmp/logs.cer ontbreekt."; exit 1; }
NIEUW=$(mktemp); naar_pem /tmp/logs.cer "$NIEUW"
if [ "$(openssl x509 -in "$NIEUW" -noout -pubkey)" != "$(openssl pkey -in $TLS/logs.key -pubout)" ]; then
  echo "Dit certificaat hoort niet bij de sleutel van de log-GUI. Gebruik de aanvraag $TLS/logs.csr."; rm -f "$NIEUW"; exit 1
fi
openssl verify -CAfile "$CA_DOEL" "$NIEUW" >/dev/null || { echo "Niet uitgegeven door Kernvers-CA."; rm -f "$NIEUW"; exit 1; }
cp $TLS/logs.crt $TLS/logs.crt.oud
install -m 644 "$NIEUW" $TLS/logs.crt; rm -f "$NIEUW"
if nginx -t -q; then systemctl reload nginx; else cp $TLS/logs.crt.oud $TLS/logs.crt; echo "nginx weigert het certificaat; het oude staat terug."; exit 1; fi
openssl x509 -in $TLS/logs.crt -noout -subject -enddate -ext subjectAltName
echo "Klaar."
