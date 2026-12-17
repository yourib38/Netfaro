#!/usr/bin/env bash
# Installeert Moodle 5.3 (training) op hk-lms01, Ubuntu Server 24.04. Of werkt de installatie bij.
# Draai vanuit de map configs/hk-lms01:   sudo bash installeren.sh
# Opnieuw draaien is veilig: database, config.php, gegevens, certificaat en instellingen blijven staan.
# Uitleg en de stappen erna: docs/servers/hk-lms01.md
set -euo pipefail

# ---------------------------------------------------------------------------
# Instellingen (gekozen door Youri, 16 december 2026). Leeg = het script vraagt het.
# Wachtwoorden staan hier nooit: die vraagt het script.
ADRES="training.intern.kernvers.nl"   # adres van Moodle voor medewerkers
SITENAAM="Kernvers Training"
KORTE_NAAM="Training"
BEHEERDER="adm-youri"                 # beheeraccount in Moodle
BEHEERDER_MAIL="youri.bochoven@infonetfaro.onmicrosoft.com"  # mailadres van het beheeraccount
TAAL="nl"                             # standaardtaal. Duits en Engels kunnen medewerkers zelf kiezen.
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
TRAININGEN=/opt/kernvers/trainingen
BACKUPS=/var/backups/moodle
TLS=/etc/moodle/tls
TIJDSERVER=10.1.20.10
PIM=10.1.30.30
DB=moodle
DB_GEBRUIKER=moodle

BRON="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$BRON/../.." && pwd)"
STAPPEN=15
stap() { echo; echo "== $1/$STAPPEN $2"; }
moodle_php() { sudo -u www-data /usr/bin/php "$@"; }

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

vraag_geheim() {
  # vraag_geheim VARIABELE "Vraag": twee keer typen, niet zichtbaar.
  local naam=$1 tekst=$2 een="" twee=""
  while true; do
    read -r -s -p "   $tekst: " een; echo
    read -r -s -p "   Nog een keer: " twee; echo
    if [ -z "$een" ]; then echo "   Leeg. Opnieuw."; continue; fi
    if [ "$een" != "$twee" ]; then echo "   Niet hetzelfde. Opnieuw."; continue; fi
    break
  done
  printf -v "$naam" '%s' "$een"
}

stap 1 "Controleren"
if ! curl -sS -o /dev/null --max-time 15 https://github.com; then
  echo "Geen verbinding met internet (github.com). Controleer IP, gateway, DNS en regel 6 op FGT-HQ-01."
  exit 1
fi
echo "   Internet werkt."

stap 2 "Vragen (daarna loopt het script zonder vragen door)"
if [ -f "$MOODLE/config.php" ]; then
  ADRES=$(sed -n "s|^\$CFG->wwwroot *= *'https://\([^']*\)';|\1|p" "$MOODLE/config.php")
  echo "   Moodle heeft al een config.php. Adres: https://$ADRES"
fi
[ -n "$ADRES" ] || vraag ADRES "Adres van Moodle, zonder https://"
ADRES=${ADRES#https://}; ADRES=${ADRES%/}

WW=""
if ! geinstalleerd; then
  [ -n "$SITENAAM" ]       || vraag SITENAAM "Volledige naam van de site"
  [ -n "$KORTE_NAAM" ]     || vraag KORTE_NAAM "Korte naam van de site"
  [ -n "$BEHEERDER" ]      || vraag BEHEERDER "Gebruikersnaam van de Moodle-beheerder"
  [ -n "$BEHEERDER_MAIL" ] || vraag BEHEERDER_MAIL "Mailadres van de Moodle-beheerder ($BEHEERDER)"
  BEHEERDER=$(echo "$BEHEERDER" | tr '[:upper:]' '[:lower:]')
  echo
  echo "   Adres:      https://$ADRES (en https://$SERVERNAAM)"
  echo "   Site:       $SITENAAM ($KORTE_NAAM)"
  echo "   Beheerder:  $BEHEERDER, $BEHEERDER_MAIL"
  echo "   Taal:       $TAAL (Duits en Engels ook te kiezen)"
  read -r -p "Klopt dit? (j/n): " ok
  [ "$ok" = "j" ] || { echo "Gestopt. Er is nog niets veranderd."; exit 1; }
  echo
  echo "   Wachtwoord van $BEHEERDER. Minimaal 8 tekens, met een hoofdletter, een kleine letter,"
  echo "   een cijfer en een leesteken. Zet het daarna in Vaultwarden."
  while true; do
    vraag_geheim WW "Wachtwoord"
    if [ ${#WW} -lt 8 ] || ! [[ $WW =~ [A-Z] ]] || ! [[ $WW =~ [a-z] ]] || ! [[ $WW =~ [0-9] ]] || ! [[ $WW =~ [^A-Za-z0-9] ]]; then
      echo "   Te zwak. Opnieuw."; continue
    fi
    break
  done
fi

# SNMP voor PIM+: alleen vragen als het nog niet is ingesteld.
SNMP_VERSIE=""
if [ ! -f /etc/snmp/snmpd.conf.d/toegang.conf ]; then
  echo
  echo "   SNMP voor PIM+ (hk-pim01). Vraag de instellingen aan wie PIM+ inricht."
  while [ "$SNMP_VERSIE" != "2c" ] && [ "$SNMP_VERSIE" != "3" ] && [ "$SNMP_VERSIE" != "later" ]; do
    read -r -p "   SNMP-versie (2c, 3, of 'later'): " SNMP_VERSIE
  done
  if [ "$SNMP_VERSIE" = "2c" ]; then
    vraag_geheim SNMP_COMMUNITY "Community"
  elif [ "$SNMP_VERSIE" = "3" ]; then
    vraag SNMP_GEBRUIKER "   SNMPv3-gebruiker"
    echo "   Wachtwoorden: minimaal 8 tekens. Verificatie SHA, versleuteling AES."
    vraag_geheim SNMP_AUTH "Wachtwoord voor verificatie (SHA)"
    vraag_geheim SNMP_PRIV "Wachtwoord voor versleuteling (AES)"
  fi
fi

# Mail: alleen vragen als er nog geen SMTP-server is ingesteld.
SMTP_SERVER=""
if ! geinstalleerd || [ -z "$(moodle_php "$MOODLE/admin/cli/cfg.php" --name=smtphosts 2>/dev/null)" ]; then
  echo
  echo "   Mail uit Moodle (nieuwe trainingen en herinneringen). Er moet een SMTP-server zijn."
  read -r -p "   SMTP-server met poort, bijv. mail.voorbeeld.nl:587 (Enter = later): " SMTP_SERVER
  if [ -n "$SMTP_SERVER" ]; then
    SMTP_BEVEILIGING=""
    while [ "$SMTP_BEVEILIGING" != "tls" ] && [ "$SMTP_BEVEILIGING" != "ssl" ]; do
      read -r -p "   Beveiliging: tls (STARTTLS, meestal poort 587) of ssl (meestal poort 465): " SMTP_BEVEILIGING
    done
    vraag SMTP_GEBRUIKER "   Gebruikersnaam voor de SMTP-server"
    vraag_geheim SMTP_WW "Wachtwoord voor de SMTP-server"
    vraag SMTP_AFZENDER "   Afzender van de mail (bijv. training@...)"
  fi
fi

stap 3 "Schijf, tijd en talen van de server"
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
locale-gen en_US.UTF-8 nl_NL.UTF-8 de_DE.UTF-8 >/dev/null
echo "   Tijdzone Europe/Amsterdam, tijd van $TIJDSERVER."

stap 4 "Pakketten"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  nginx git unzip curl rsync composer qemu-guest-agent postgresql-common snmpd \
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

stap 7 "Plugins: Entra ID (auth_oidc, local_o365) en Kernvers (thema, meldingen)"
if [ ! -d "$PLUGINS/.git" ]; then
  git clone -q --depth 1 --branch "$PLUGIN_BRANCH" https://github.com/microsoft/o365-moodle.git "$PLUGINS"
else
  git -C "$PLUGINS" pull -q --ff-only || echo "   Plugins van Microsoft bijwerken lukte niet, de oude versie blijft staan."
fi
rsync -a --delete --exclude .git "$PLUGINS/auth/oidc/" "$MOODLE/public/auth/oidc/"
rsync -a --delete --exclude .git "$PLUGINS/local/o365/" "$MOODLE/public/local/o365/"
rsync -a --delete "$REPO/apps/moodle/theme/kernvers/" "$MOODLE/public/theme/kernvers/"
rsync -a --delete "$REPO/apps/moodle/local/kernvers/" "$MOODLE/public/local/kernvers/"
install -d -m 755 /opt/kernvers
rsync -a --delete "$REPO/apps/moodle/trainingen/" "$TRAININGEN/"
chown -R root:root "$MOODLE" /opt/kernvers
chmod -R u=rwX,go=rX "$MOODLE" /opt/kernvers
echo "   auth_oidc $(grep -o "release = '[^']*'" "$MOODLE/public/auth/oidc/version.php"), local_o365 $(grep -o "release = '[^']*'" "$MOODLE/public/local/o365/version.php")"
echo "   theme_kernvers $(grep -o "release *= *'[^']*'" "$MOODLE/public/theme/kernvers/version.php"), local_kernvers $(grep -o "release *= *'[^']*'" "$MOODLE/public/local/kernvers/version.php")"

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
# Herstarten leegt ook de cache van PHP (OPcache), zodat nieuwe code meteen telt.
systemctl restart php$PHP_VERSIE-fpm

stap 10 "Certificaat en nginx"
NAMEN="$ADRES"
[ "$SERVERNAAM" = "$ADRES" ] || NAMEN="$NAMEN $SERVERNAAM"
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

stap 11 "Moodle installeren of bijwerken"
if geinstalleerd; then
  echo "   Moodle staat er al. Nieuwe of bijgewerkte plugins worden geïnstalleerd."
  moodle_php "$MOODLE/admin/cli/upgrade.php" --non-interactive >/tmp/moodle-bijwerken.log 2>&1 \
    || { echo "   Bijwerken mislukt. Kijk in /tmp/moodle-bijwerken.log"; exit 1; }
else
  echo "   Dit duurt een paar minuten."
  # Eerst met een willekeurig wachtwoord: wat op de opdrachtregel staat, is even te zien met ps.
  # Het echte wachtwoord gaat daarna via stdin (geheim.php).
  moodle_php "$MOODLE/admin/cli/install_database.php" \
    --agree-license --lang="$TAAL" \
    --fullname="$SITENAAM" --shortname="$KORTE_NAAM" \
    --adminuser="$BEHEERDER" --adminpass="Tijdelijk-$(openssl rand -hex 12)!" --adminemail="$BEHEERDER_MAIL" \
    >/tmp/moodle-installatie.log 2>&1 \
    || { echo "   Installeren mislukt. Kijk in /tmp/moodle-installatie.log"; exit 1; }
  printf '%s' "$WW" | moodle_php "$MOODLE/public/local/kernvers/cli/geheim.php" --gebruiker="$BEHEERDER"
  unset WW
  echo "   Geïnstalleerd. Log: /tmp/moodle-installatie.log"
fi

stap 12 "Moodle instellen: talen, thema, mail, back-up van cursussen"
install -d -o root -g www-data -m 750 "$BACKUPS"
install -d -o www-data -g www-data -m 2750 "$BACKUPS/cursussen"
if [ -n "$SMTP_SERVER" ]; then
  moodle_php "$MOODLE/admin/cli/cfg.php" --name=smtphosts --set="$SMTP_SERVER"
  moodle_php "$MOODLE/admin/cli/cfg.php" --name=smtpsecure --set="$SMTP_BEVEILIGING"
  moodle_php "$MOODLE/admin/cli/cfg.php" --name=smtpauthtype --set=LOGIN
  moodle_php "$MOODLE/admin/cli/cfg.php" --name=smtpuser --set="$SMTP_GEBRUIKER"
  moodle_php "$MOODLE/admin/cli/cfg.php" --name=noreplyaddress --set="$SMTP_AFZENDER"
  printf '%s' "$SMTP_WW" | moodle_php "$MOODLE/public/local/kernvers/cli/geheim.php" --instelling=smtppass
  unset SMTP_WW
fi
moodle_php "$MOODLE/public/local/kernvers/cli/inrichten.php"

stap 13 "Trainingen"
moodle_php "$MOODLE/public/local/kernvers/cli/trainingen.php" --map="$TRAININGEN"
moodle_php "$MOODLE/public/local/kernvers/cli/koppel_groepen.php"

stap 14 "Cron, back-up, SNMP en logserver"
install -m 644 "$BRON/moodle-cron" /etc/cron.d/moodle
install -m 755 "$BRON/moodle-backup" /usr/local/sbin/moodle-backup
install -m 755 "$BRON/moodle-backup-status" /usr/local/sbin/moodle-backup-status
install -m 644 "$BRON/moodle-backup.service" "$BRON/moodle-backup.timer" /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q --now moodle-backup.timer
if [ ! -f /var/lib/moodle-backup/status ]; then
  echo "   Eerste back-up maken."
  systemctl start moodle-backup.service || echo "   Eerste back-up mislukt. Kijk in: sudo journalctl -u moodle-backup -n 30"
fi

[ -f /etc/snmp/snmpd.conf.kernvers-origineel ] || cp /etc/snmp/snmpd.conf /etc/snmp/snmpd.conf.kernvers-origineel
install -m 640 -o root -g Debian-snmp "$BRON/snmpd.conf" /etc/snmp/snmpd.conf
install -d -m 755 /etc/snmp/snmpd.conf.d
if [ "$SNMP_VERSIE" = "2c" ]; then
  umask 077
  printf '# Gemaakt door installeren.sh. Alleen hk-pim01 en de server zelf.\nrocommunity %s %s -V alles\nrocommunity %s 127.0.0.1 -V alles\n' \
    "$SNMP_COMMUNITY" "$PIM" "$SNMP_COMMUNITY" > /etc/snmp/snmpd.conf.d/toegang.conf
  umask 022
  unset SNMP_COMMUNITY
elif [ "$SNMP_VERSIE" = "3" ]; then
  systemctl stop snmpd
  umask 077
  # snmpd zet deze regel bij het starten om in een versleuteld account en haalt hem dan weg.
  printf 'createUser %s SHA "%s" AES "%s"\n' "$SNMP_GEBRUIKER" "$SNMP_AUTH" "$SNMP_PRIV" >> /var/lib/snmp/snmpd.conf
  chown Debian-snmp:Debian-snmp /var/lib/snmp/snmpd.conf
  printf '# Gemaakt door installeren.sh.\nrouser %s priv -V alles\n' "$SNMP_GEBRUIKER" > /etc/snmp/snmpd.conf.d/toegang.conf
  umask 022
  unset SNMP_AUTH SNMP_PRIV
fi
[ ! -f /etc/snmp/snmpd.conf.d/toegang.conf ] || { chown root:Debian-snmp /etc/snmp/snmpd.conf.d/toegang.conf; chmod 640 /etc/snmp/snmpd.conf.d/toegang.conf; }
systemctl enable -q snmpd
systemctl restart snmpd
if [ -f /etc/snmp/snmpd.conf.d/toegang.conf ]; then
  echo "   SNMP staat aan voor PIM+ ($PIM)."
else
  echo "   SNMP: nog geen toegang ingesteld. Draai dit script opnieuw als je de gegevens hebt."
fi

install -m 644 "$BRON/../hk-log01/doorsturen.conf" /etc/rsyslog.d/60-logserver.conf
systemctl restart rsyslog
logger -t moodle "hk-lms01: Moodle geïnstalleerd of bijgewerkt"

stap 15 "Controle"
moodle_php "$MOODLE/admin/cli/cron.php" --keep-alive=0 >/dev/null 2>&1 || true
code=$(curl -sk --noproxy "*" -o /dev/null -w "%{http_code}" --resolve "$ADRES:443:127.0.0.1" "https://$ADRES/login/index.php" || true)
echo
if [ "$code" = "200" ]; then
  echo "Klaar. Moodle draait: https://$ADRES"
  # Alleen noemen wat nog echt open staat.
  open=()
  getent hosts "$ADRES" >/dev/null || open+=("DNS-records op hk-dc01 (hk-lms01 en training).")
  if [ "$(openssl x509 -in "$TLS/moodle.crt" -noout -issuer 2>/dev/null | sed 's/^issuer=//')" = \
       "$(openssl x509 -in "$TLS/moodle.crt" -noout -subject 2>/dev/null | sed 's/^subject=//')" ]; then
    open+=("Certificaat: laat /tmp/hk-lms01.csr ondertekenen op hk-ca01 en zet hem neer met: sudo bash certificaat.sh")
  fi
  [ -n "$(moodle_php "$MOODLE/admin/cli/cfg.php" --component=auth_oidc --name=clientid 2>/dev/null)" ] \
    || open+=("Entra ID koppelen (zie docs/servers/hk-lms01.md).")
  [ -n "$(moodle_php "$MOODLE/admin/cli/cfg.php" --name=smtphosts 2>/dev/null)" ] \
    || open+=("Mail: draai dit script opnieuw als je de SMTP-gegevens hebt.")
  [ -f /etc/snmp/snmpd.conf.d/toegang.conf ] \
    || open+=("SNMP: draai dit script opnieuw als je de gegevens voor PIM+ hebt.")
  if [ ${#open[@]} -gt 0 ]; then
    echo
    echo "Nog doen:"
    for i in "${!open[@]}"; do echo "  $((i + 1)). ${open[$i]}"; done
  fi
else
  echo "Moodle reageert niet goed (HTTP $code). Kijk in: sudo tail -n 50 /var/log/nginx/error.log"
  exit 1
fi
