#!/usr/bin/env bash
# Zet het certificaat van Kernvers-CA op hk-lms01, in plaats van het tijdelijke.
# Vooraf vanaf hk-ca01 naar /tmp kopiëren (zie docs/servers/hk-lms01.md):
#   /tmp/hk-lms01.cer     het certificaat van deze server
#   /tmp/kernvers-ca.cer  het rootcertificaat van Kernvers-CA (mag ontbreken als het er al staat)
# Draai vanuit de map configs/hk-lms01:   sudo bash certificaat.sh
set -euo pipefail

TLS=/etc/moodle/tls
CERT=/tmp/hk-lms01.cer
CA=/tmp/kernvers-ca.cer
CA_DOEL=/usr/local/share/ca-certificates/kernvers-ca.crt

if [ "$(id -u)" -ne 0 ]; then
  echo "Draai dit met sudo: sudo bash certificaat.sh"
  exit 1
fi

naar_pem() {
  # certreq en certutil geven soms PEM (Base64) en soms DER (binair). nginx wil PEM.
  if grep -q "BEGIN CERTIFICATE" "$1"; then
    openssl x509 -in "$1" -out "$2"
  else
    openssl x509 -inform DER -in "$1" -out "$2"
  fi
}

echo "== 1/4 Rootcertificaat van Kernvers-CA"
if [ -f "$CA" ]; then
  naar_pem "$CA" "$CA_DOEL"
  chmod 644 "$CA_DOEL"
  update-ca-certificates >/dev/null
  echo "   $(openssl x509 -in "$CA_DOEL" -noout -subject)"
elif [ -f "$CA_DOEL" ]; then
  echo "   Staat er al."
else
  echo "   $CA ontbreekt. Kopieer hem eerst vanaf hk-ca01."
  exit 1
fi

echo "== 2/4 Certificaat van hk-lms01"
[ -f "$CERT" ] || { echo "   $CERT ontbreekt. Kopieer hem eerst vanaf hk-ca01."; exit 1; }
NIEUW=$(mktemp)
naar_pem "$CERT" "$NIEUW"
# Hoort het certificaat bij de sleutel op deze server?
if [ "$(openssl x509 -in "$NIEUW" -noout -pubkey)" != "$(openssl pkey -in "$TLS/moodle.key" -pubout)" ]; then
  echo "   Dit certificaat hoort niet bij de sleutel van deze server. Gebruik de aanvraag /tmp/hk-lms01.csr."
  rm -f "$NIEUW"
  exit 1
fi
if ! openssl verify -CAfile "$CA_DOEL" "$NIEUW" >/dev/null 2>&1; then
  echo "   Het certificaat is niet uitgegeven door Kernvers-CA."
  rm -f "$NIEUW"
  exit 1
fi
cp "$TLS/moodle.crt" "$TLS/moodle.crt.oud"
install -m 644 "$NIEUW" "$TLS/moodle.crt"
rm -f "$NIEUW"
openssl x509 -in "$TLS/moodle.crt" -noout -subject -enddate -ext subjectAltName | sed 's/^/   /'

echo "== 3/4 nginx herladen"
if nginx -t -q; then
  systemctl reload nginx
else
  cp "$TLS/moodle.crt.oud" "$TLS/moodle.crt"
  echo "   nginx weigert het certificaat. Het oude staat terug."
  exit 1
fi

echo "== 4/4 Controle door Moodle zelf"
# Moodle test onder andere de router door zijn eigen adres op te vragen.
# Daarvoor moet de server zijn eigen naam vinden (DNS-record op hk-dc01) en Kernvers-CA vertrouwen (stap 1).
if sudo -u www-data /usr/bin/php /var/www/moodle/admin/cli/checks.php; then
  echo
  echo "Klaar. Open Moodle op een pc in het domein: er hoort geen certificaatwaarschuwing meer te zijn."
else
  echo
  echo "Het certificaat staat erop, maar Moodle meldt nog iets (zie hierboven)."
  echo "Staat er 'Could not resolve host'? Dan ontbreekt het DNS-record op hk-dc01."
fi
