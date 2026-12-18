#!/bin/bash
# Werkt alleen het thema Kernvers bij op hk-lms01, zonder de hele installatie opnieuw te draaien.
# Gebruik (ook vanaf de noVNC-console, alleen tekens zonder Shift):
#   wget -q raw.githubusercontent.com/yourib38/netfaro/main/configs/hk-lms01/thema-bijwerken.sh
#   sudo bash thema-bijwerken.sh
set -euo pipefail

MOODLE=/var/www/moodle
THEMA="$MOODLE/public/theme/kernvers"

# De kopie van de repository op de server (meestal ~/Netfaro van netfaro)
REPO=""
for map in /home/netfaro/Netfaro /home/*/Netfaro /root/Netfaro; do
  if [ -d "$map/.git" ]; then REPO="$map"; break; fi
done
if [ -z "$REPO" ]; then
  echo "Geen kopie van de repository gevonden (~/Netfaro). Eerst: git clone https://github.com/yourib38/Netfaro" >&2
  exit 1
fi

echo "== 1/3 Nieuwste versie ophalen in $REPO"
EIGENAAR="$(stat -c %U "$REPO")"
runuser -u "$EIGENAAR" -- git -C "$REPO" pull -q
runuser -u "$EIGENAAR" -- git -C "$REPO" log --oneline -1

echo "== 2/3 Thema kopiëren naar $THEMA"
rsync -a --delete "$REPO/apps/moodle/theme/kernvers/" "$THEMA/"
chown -R root:root "$THEMA"
chmod -R u=rwX,go=rX "$THEMA"

echo "== 3/3 Moodle bijwerken en caches legen"
sudo -u www-data php "$MOODLE/admin/cli/upgrade.php" --non-interactive | tail -n 3
sudo -u www-data php "$MOODLE/admin/cli/purge_caches.php"

echo "Klaar: theme_kernvers $(grep -o "release *= *'[^']*'" "$THEMA/version.php")"
