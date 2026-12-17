#!/usr/bin/env bash
# Inloggen met Microsoft (Entra ID) aanzetten in de log-GUI.
# Nodig: de app-registratie "Logserver Kernvers" in Entra ID (client-ID) en een client secret.
# Draai:   sudo bash gui-entra.sh
# Het geheim typ of plak je zelf; het komt alleen in /etc/grafana/entra.geheim (alleen root en grafana).
set -euo pipefail
if [ "$(id -u)" -ne 0 ]; then echo "Draai dit met sudo: sudo bash gui-entra.sh"; exit 1; fi
INI=/etc/grafana/grafana.ini

CID_NU=$(awk '/^\[auth.azuread\]/{s=1} s && /^client_id = /{print $3; exit}' "$INI")
read -r -p "Client-ID van de app-registratie [Enter = $CID_NU]: " CID
CID=${CID:-$CID_NU}
if ! [[ "$CID" =~ ^[0-9a-fA-F-]{36}$ ]]; then echo "Dat is geen geldig client-ID."; exit 1; fi
read -r -s -p "Client secret (Value, je ziet niets terwijl je typt of plakt): " GEHEIM; echo
if [ ${#GEHEIM} -lt 20 ]; then echo "Dat geheim is te kort. Gebruik de Value, niet de Secret ID."; exit 1; fi

printf '%s' "$GEHEIM" > /etc/grafana/entra.geheim
unset GEHEIM
chown root:grafana /etc/grafana/entra.geheim
chmod 640 /etc/grafana/entra.geheim
sed -i "/^\[auth.azuread\]/,/^\[/ s/^client_id = .*/client_id = $CID/" "$INI"
sed -i "/^\[auth.azuread\]/,/^\[/ s/^enabled = .*/enabled = true/" "$INI"
systemctl restart grafana-server
sleep 5
if curl -fs http://127.0.0.1:3000/api/health >/dev/null; then
  echo "Klaar. Op https://logs.intern.kernvers.nl staat nu de knop 'Inloggen met Microsoft (Kernvers)'."
else
  echo "Grafana start niet. Kijk in: journalctl -u grafana-server -n 30"
  exit 1
fi
