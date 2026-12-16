#!/usr/bin/env bash
# Installeert Moodle 5.3 (training) op hk-lms01, Ubuntu Server 24.04.
# Draai vanuit de map configs/hk-lms01:   sudo bash installeren.sh
# Opnieuw draaien is veilig: database, config.php, gegevens en certificaat blijven staan.
# Uitleg en de stappen erna: docs/servers/hk-lms01.md
set -euo pipefail

# ---------------------------------------------------------------------------
# Instellingen. Leeg = het script vraagt het als het draait.
# Wachtwoorden staan hier nooit: het script vraagt het wachtwoord van de beheerder.
ADRES=""            # adres van Moodle, zonder https://  (bijv. hk-lms01.intern.kernvers.nl)
EXTRA_NAMEN=""      # extra namen op het certificaat, met een spatie ertussen. Mag leeg blijven.
SITENAAM=""         # volledige naam van de site
KORTE_NAAM=""       # korte naam van de site
BEHEERDER=""        # gebruikersnaam van het beheeraccount in Moodle
BEHEERDER_MAIL=""   # mailadres van het beheeraccount
TAAL=""             # en of nl
# ---------------------------------------------------------------------------

# Vast, uit docs/servers/hk-lms01.md
MOODLE_BRANCH=MOODLE_503_STABLE
PLUGIN_BRANCH=MOODLE_503_STABLE
PG_VERSIE=17
PHP_VERSIE=8.3
SERVERNAAM=hk-lms01.intern.kernvers.nl
MOODLE=/var/www/moodle
DATA=/var/moodledata
PLUGINS=/opt/o365-moodle
TLS=/etc/moodle/tls
TIJDSERVER=10.1.20.10
DB=moodle
DB_GEBRUIKER=moodle

BRON="$(cd "$(dirname "$0")" && pwd)"
STAPPEN=12
stap() { echo; echo "== $1/$STAPPEN $2"; }

if [ "$(id -u)" -ne 0 ]; then
  echo "Draai dit met sudo: sudo bash installeren.sh"
  exit 1
fi
. /etc/os-release
if [ "${VERSION_ID:-}" != "24.04" ]; then
  echo "Dit script is gemaakt voor Ubuntu 24.04. Deze server heeft: ${PRETTY_NAME:-onbekend}."
  exit 1
fi

geinstalleerd() {
  # Moodle staat er als de tabel mdl_config bestaat.
  command -v psql >/dev/null 2>&1 || return 1
  sudo -u postgres psql -d "$DB" -tAc "SELECT 1 FROM pg_tables WHERE tablename = 'mdl_config'" 2>/dev/null | grep -q 1
}

vraag() {
  # vraag VARIABELE "Vraag"
  local naam=$1 tekst=$2 antwoord=""
  while [ -z "$antwoord" ]; do
    read -r -p "$tekst: " antwoord
  done
  printf -v "$naam" '%s' "$antwoord"
}

stap 1 "Controleren"
if ! curl -sS -o /dev/null --max-time 15 https://github.com; then
  echo "Geen verbinding met internet (github.com). Controleer IP, gateway, DNS en regel 6 op FGT-HQ-01."
  exit 1
fi
echo "   Internet werkt."

stap 2 "Instellingen"
WW=""
if [ -f "$MOODLE/config.php" ]; then
  ADRES=$(sed -n "s|^\$CFG->wwwroot *= *'https://\([^']*\)';|\1|p" "$MOODLE/config.php")
  echo "   Moodle heeft al een config.php. Adres: https://$ADRES"
fi
[ -n "$ADRES" ] || vraag ADRES "Adres van Moodle, zonder https:// (bijv. $SERVERNAAM)"
ADRES=${ADRES#https://}; ADRES=${ADRES%/}
if ! geinstalleerd; then
  [ -n "$SITENAAM" ]       || vraag SITENAAM "Volledige naam van de site"
  [ -n "$KORTE_NAAM" ]     || vraag KORTE_NAAM "Korte naam van de site"
  [ -n "$BEHEERDER" ]      || vraag BEHEERDER "Gebruikersnaam van de Moodle-beheerder"
  [ -n "$BEHEERDER_MAIL" ] || vraag BEHEERDER_MAIL "Mailadres van de Moodle-beheerder"
  while [ "$TAAL" != "en" ] && [ "$TAAL" != "nl" ]; do
    read -r -p "Taal van de site (en of nl): " TAAL
  done
  BEHEERDER=$(echo "$BEHEERDER" | tr '[:upper:]' '[:lower:]')
  echo
  echo "   Adres:        https://$ADRES"
  [ -z "$EXTRA_NAMEN" ] || echo "   Extra namen:  $EXTRA_NAMEN"
  echo "   Site:         $SITENAAM ($KORTE_NAAM)"
  echo "   Beheerder:    $BEHEERDER, $BEHEERDER_MAIL"
  echo "   Taal:         $TAAL"
  read -r -p "Klopt dit? (j/n): " ok
  [ "$ok" = "j" ] || { echo "Gestopt. Er is nog niets veranderd."; exit 1; }
  echo
  echo "   Wachtwoord van de beheerder. Minimaal 8 tekens, met een hoofdletter,"
  echo "   een kleine letter, een cijfer en een leesteken. Zet het daarna in Vaultwarden."
  while true; do
    read -r -s -p "   Wachtwoord: " WW; echo
    read -r -s -p "   Nog een keer: " WW2; echo
    if [ "$WW" != "$WW2" ]; then echo "   Niet hetzelfde. Opnieuw."; continue; fi
    if [ ${#WW} -lt 8 ] || ! [[ $WW =~ [A-Z] ]] || ! [[ $WW =~ [a-z] ]] || ! [[ $WW =~ [0-9] ]] || ! [[ $WW =~ [^A-Za-z0-9] ]]; then
      echo "   Te zwak. Opnieuw."; continue
    fi
    break
  done
  unset WW2
fi

stap 3 "Schijf, tijd en taal van de server"
if vgs ubuntu-vg >/dev/null 2>&1; then
  vrij=$(vgs --noheadings --units g --nosuffix -o vg_free ubuntu-vg | tr -d ' ' | cut -d. -f1)
  if [ "${vrij:-0}" -ge 1 ]; then
    lvextend -q -r -l +100%FREE /dev/ubuntu-vg/ubuntu-lv >/dev/null
    echo "   Schijf vergroot met ${vrij} GB (Ubuntu gebruikt bij installeren maar een deel)."
  fi
fi
timedatectl set-timezone Europe/Amsterdam
install -d /etc/systemd/timesyncd.conf.d
printf '[Time]\nNTP=%s\n' "$TIJDSERVER" > /etc/systemd/timesyncd.conf.d/kernvers.conf
systemctl restart systemd-timesyncd
locale-gen en_US.UTF-8 nl_NL.UTF-8 >/dev/null
echo "   Tijdzone Europe/Amsterdam, tijd van $TIJDSERVER."

stap 4 "Pakketten"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  nginx git unzip curl rsync composer qemu-guest-agent postgresql-common \
  php$PHP_VERSIE-fpm php$PHP_VERSIE-cli php$PHP_VERSIE-pgsql php$PHP_VERSIE-curl php$PHP_VERSIE-gd \
  php$PHP_VERSIE-intl php$PHP_VERSIE-mbstring php$PHP_VERSIE-xml php$PHP_VERSIE-zip php$PHP_VERSIE-soap \
  php$PHP_VERSIE-opcache >/dev/null
systemctl start qemu-guest-agent 2>/dev/null || true

stap 5 "PostgreSQL $PG_VERSIE (uit de PGDG-repository, Ubuntu 24.04 heeft zelf 16)"
if [ ! -f /etc/apt/sources.list.d/pgdg.sources ] && [ ! -f /etc/apt/sources.list.d/pgdg.list ]; then
  /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh -y >/dev/null
fi
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq postgresql-$PG_VERSIE >/dev/null
systemctl enable -q --now postgresql
pg_lsclusters

stap 6 "Moodle-code ($MOODLE_BRANCH)"
if [ ! -d "$MOODLE/.git" ]; then
  git clone -q --depth 1 --branch "$MOODLE_BRANCH" https://github.com/moodle/moodle.git "$MOODLE"
fi
echo "   $(grep -o "release *= *'[^']*'" "$MOODLE/public/version.php")"
# Sinds Moodle 5.1 komen de onderdelen van derden (map vendor) via Composer.
(cd "$MOODLE" && COMPOSER_ALLOW_SUPERUSER=1 composer install -q --no-dev --classmap-authoritative --no-interaction)

stap 7 "Plugins voor Entra ID: auth_oidc en local_o365 ($PLUGIN_BRANCH)"
if [ ! -d "$PLUGINS/.git" ]; then
  git clone -q --depth 1 --branch "$PLUGIN_BRANCH" https://github.com/microsoft/o365-moodle.git "$PLUGINS"
fi
rsync -a --delete --exclude .git "$PLUGINS/auth/oidc/" "$MOODLE/public/auth/oidc/"
rsync -a --delete --exclude .git "$PLUGINS/local/o365/" "$MOODLE/public/local/o365/"
chown -R root:root "$MOODLE"
chmod -R u=rwX,go=rX "$MOODLE"
echo "   auth_oidc $(grep -o "release = '[^']*'" "$MOODLE/public/auth/oidc/version.php"), local_o365 $(grep -o "release = '[^']*'" "$MOODLE/public/local/o365/version.php")"

stap 8 "Database en config.php"
install -d -o www-data -g www-data -m 2770 "$DATA"
if [ ! -f "$MOODLE/config.php" ]; then
  DB_WW=$(openssl rand -hex 24)
  sudo -u postgres psql -q -v ON_ERROR_STOP=1 >/dev/null <<SQL
DO \$\$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '$DB_GEBRUIKER') THEN
    ALTER ROLE $DB_GEBRUIKER LOGIN PASSWORD '$DB_WW';
  ELSE
    CREATE ROLE $DB_GEBRUIKER LOGIN PASSWORD '$DB_WW';
  END IF;
END \$\$;
SQL
  if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname = '$DB'" | grep -q 1; then
    sudo -u postgres psql -q -v ON_ERROR_STOP=1 -c \
      "CREATE DATABASE $DB OWNER $DB_GEBRUIKER ENCODING 'UTF8' LC_COLLATE 'en_US.UTF-8' LC_CTYPE 'en_US.UTF-8' TEMPLATE template0"
  fi
  umask 027
  cat > "$MOODLE/config.php" <<PHP
<?php  // Moodle configuration file. Gemaakt door configs/hk-lms01/installeren.sh

unset(\$CFG);
global \$CFG;
\$CFG = new stdClass();

\$CFG->dbtype    = 'pgsql';
\$CFG->dblibrary = 'native';
\$CFG->dbhost    = 'localhost';
\$CFG->dbname    = '$DB';
\$CFG->dbuser    = '$DB_GEBRUIKER';
\$CFG->dbpass    = '$DB_WW';
\$CFG->prefix    = 'mdl_';
\$CFG->dboptions = ['dbpersist' => 0, 'dbport' => '', 'dbsocket' => ''];

\$CFG->wwwroot   = 'https://$ADRES';
\$CFG->dataroot  = '$DATA';
\$CFG->admin     = 'admin';

\$CFG->directorypermissions = 02770;

// nginx stuurt alles wat geen bestand is naar r.php (zie nginx-moodle.conf).
\$CFG->routerconfigured = true;

// Bestanden uit de gegevensmap levert nginx zelf (location /dataroot/).
\$CFG->xsendfile = 'X-Accel-Redirect';
\$CFG->xsendfilealiases = ['/dataroot/' => \$CFG->dataroot];

// Paden naar programma's alleen hier, niet via de webpagina.
\$CFG->preventexecpath = true;

require_once(__DIR__ . '/lib/setup.php');

// There is no php closing tag in this file,
// it is intentional because it prevents trailing whitespace problems!
PHP
  umask 022
  unset DB_WW
  echo "   Database '$DB' en $MOODLE/config.php gemaakt."
else
  echo "   config.php staat er al, niets veranderd."
fi
# Alleen root en www-data mogen config.php lezen: het databasewachtwoord staat erin.
chown root:www-data "$MOODLE/config.php"
chmod 640 "$MOODLE/config.php"

stap 9 "PHP-instellingen"
install -m 644 "$BRON/php-moodle.ini" /etc/php/$PHP_VERSIE/fpm/conf.d/90-moodle.ini
# De controle bij installeren en bijwerken draait op de opdrachtregel, en wil dit ook daar zien.
printf '; Moodle (installeren.sh)\nmax_input_vars = 5000\n' > /etc/php/$PHP_VERSIE/cli/conf.d/90-moodle.ini
systemctl enable -q php$PHP_VERSIE-fpm
systemctl restart php$PHP_VERSIE-fpm

stap 10 "Certificaat en nginx"
NAMEN="$ADRES"
[ "$SERVERNAAM" = "$ADRES" ] || NAMEN="$NAMEN $SERVERNAAM"
for n in $EXTRA_NAMEN; do NAMEN="$NAMEN $n"; done
install -d -m 755 /etc/moodle
install -d -m 700 "$TLS"
if [ ! -f "$TLS/moodle.key" ]; then
  SAN=$(for n in $NAMEN; do printf 'DNS:%s,' "$n"; done); SAN=${SAN%,}
  openssl req -new -newkey rsa:2048 -nodes \
    -keyout "$TLS/moodle.key" -out "$TLS/moodle.csr" \
    -subj "/CN=$ADRES/O=Kernvers Groep B.V." -addext "subjectAltName=$SAN" 2>/dev/null
  # Tijdelijk zelf ondertekend, tot het certificaat van Kernvers-CA er is (certificaat.sh).
  openssl x509 -req -in "$TLS/moodle.csr" -signkey "$TLS/moodle.key" -days 30 \
    -copy_extensions copyall -out "$TLS/moodle.crt" 2>/dev/null
  chmod 600 "$TLS/moodle.key"
  echo "   Aanvraag gemaakt voor: $NAMEN"
fi
install -m 644 "$TLS/moodle.csr" /tmp/hk-lms01.csr
sed -e "s|@ADRES@|$ADRES|g" -e "s|@NAMEN@|$NAMEN|g" "$BRON/nginx-moodle.conf" > /etc/nginx/sites-available/moodle
ln -sf /etc/nginx/sites-available/moodle /etc/nginx/sites-enabled/moodle
rm -f /etc/nginx/sites-enabled/default
nginx -t -q
systemctl enable -q nginx
systemctl reload nginx 2>/dev/null || systemctl restart nginx

stap 11 "Moodle installeren"
if geinstalleerd; then
  echo "   Moodle is al geïnstalleerd, deze stap wordt overgeslagen."
else
  echo "   Dit duurt een paar minuten."
  sudo -u www-data /usr/bin/php "$MOODLE/admin/cli/install_database.php" \
    --agree-license --lang="$TAAL" \
    --fullname="$SITENAAM" --shortname="$KORTE_NAAM" \
    --adminuser="$BEHEERDER" --adminpass="$WW" --adminemail="$BEHEERDER_MAIL" >/tmp/moodle-installatie.log 2>&1 \
    || { echo "   Installeren mislukt. Kijk in /tmp/moodle-installatie.log"; exit 1; }
  unset WW
  sudo -u www-data /usr/bin/php "$MOODLE/admin/cli/cfg.php" --name=timezone --set=Europe/Amsterdam
  echo "   Klaar. Log: /tmp/moodle-installatie.log"
fi

stap 12 "Cron, logserver en controle"
install -m 644 "$BRON/moodle-cron" /etc/cron.d/moodle
install -m 644 "$BRON/../hk-log01/doorsturen.conf" /etc/rsyslog.d/60-logserver.conf
systemctl restart rsyslog
logger -t moodle "hk-lms01: Moodle geïnstalleerd of bijgewerkt"
sudo -u www-data /usr/bin/php "$MOODLE/admin/cli/cron.php" --keep-alive=0 >/dev/null 2>&1 || true

code=$(curl -sk --noproxy "*" -o /dev/null -w "%{http_code}" --resolve "$ADRES:443:127.0.0.1" "https://$ADRES/login/index.php" || true)
echo
if [ "$code" = "200" ]; then
  echo "Klaar. Moodle draait: https://$ADRES"
  echo
  echo "Nog doen (zie docs/servers/hk-lms01.md):"
  echo "  1. DNS-record op hk-dc01."
  echo "  2. Certificaat: de aanvraag staat in /tmp/hk-lms01.csr. Laat die ondertekenen op hk-ca01"
  echo "     en zet hem neer met: sudo bash certificaat.sh"
  echo "  3. Entra ID koppelen."
else
  echo "Moodle reageert niet goed (HTTP $code). Kijk in: sudo tail -n 50 /var/log/nginx/error.log"
  exit 1
fi
