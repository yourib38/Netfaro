-- Database van de HACCP-app van Kernvers (SQLite).
-- Tijden staan in UTC (2026-12-14T09:30:00Z). Datum en moment zijn lokale tijd (Europe/Amsterdam).

CREATE TABLE IF NOT EXISTS vestigingen (
    code      TEXT PRIMARY KEY,                 -- W01 t/m W34, FAB
    naam      TEXT NOT NULL,
    soort     TEXT NOT NULL CHECK (soort IN ('winkel', 'fabriek')),
    plaats    TEXT NOT NULL DEFAULT '',
    opening   TEXT NOT NULL DEFAULT '07:00',    -- hh:mm
    sluiting  TEXT NOT NULL DEFAULT '18:00',
    actief    INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS meetpunten (
    id         INTEGER PRIMARY KEY,
    vestiging  TEXT NOT NULL REFERENCES vestigingen(code),
    naam       TEXT NOT NULL,
    soort      TEXT NOT NULL CHECK (soort IN ('koeling', 'vriezer', 'vitrine')),
    minimum    REAL,                            -- leeg = geen ondergrens
    maximum    REAL,                            -- leeg = geen bovengrens
    volgorde   INTEGER NOT NULL DEFAULT 0,
    actief     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS schoonmaaktaken (
    id         INTEGER PRIMARY KEY,
    vestiging  TEXT NOT NULL REFERENCES vestigingen(code),
    taak       TEXT NOT NULL,
    moment     TEXT NOT NULL CHECK (moment IN ('opening', 'sluiting')),
    volgorde   INTEGER NOT NULL DEFAULT 0,
    actief     INTEGER NOT NULL DEFAULT 1
);

-- Grenzen voor kerntemperatuur (per handeling) en ontvangst (per soort product).
CREATE TABLE IF NOT EXISTS normen (
    sleutel   TEXT PRIMARY KEY,                 -- kern-bereiden, ontvangst-gekoeld
    soort     TEXT NOT NULL CHECK (soort IN ('kern', 'ontvangst')),
    naam      TEXT NOT NULL,
    minimum   REAL,
    maximum   REAL,
    volgorde  INTEGER NOT NULL DEFAULT 0
);

-- Alles wat iemand invult. Een registratie wordt nooit aangepast, en binnen de bewaartermijn nooit verwijderd.
-- De triggers die dat afdwingen staan in db.py.
CREATE TABLE IF NOT EXISTS registraties (
    id              INTEGER PRIMARY KEY,
    uuid            TEXT NOT NULL UNIQUE,       -- gemaakt op het toestel, voorkomt dubbel opslaan
    soort           TEXT NOT NULL CHECK (soort IN ('temperatuur', 'kern', 'ontvangst', 'schoonmaak')),
    vestiging       TEXT NOT NULL REFERENCES vestigingen(code),
    datum           TEXT NOT NULL,              -- lokale datum JJJJ-MM-DD
    moment          TEXT,                       -- opening of sluiting
    meetpunt_id     INTEGER REFERENCES meetpunten(id),
    taak_id         INTEGER REFERENCES schoonmaaktaken(id),
    norm            TEXT,                       -- sleutel uit normen (kern en ontvangst)
    omschrijving    TEXT,                       -- product, of leverancier en product
    waarde          REAL,                       -- gemeten temperatuur
    minimum         REAL,                       -- grens op het moment van meten
    maximum         REAL,
    controles       TEXT,                       -- ontvangst: verpakking en datum in orde (JSON)
    uitkomst        TEXT NOT NULL CHECK (uitkomst IN ('goed', 'controle', 'afwijking')),
    controle_van    INTEGER REFERENCES registraties(id),
    maatregel       TEXT,
    opmerking       TEXT,
    gebruiker       TEXT NOT NULL,
    gebruiker_naam  TEXT NOT NULL,
    gemeten_op      TEXT NOT NULL,              -- tijd op het toestel
    ontvangen_op    TEXT NOT NULL,              -- tijd op de server
    offline         INTEGER NOT NULL DEFAULT 0,
    demo            INTEGER NOT NULL DEFAULT 0,
    bron            TEXT NOT NULL DEFAULT 'app', -- app, of papier: later ingevoerd van de papieren noodlijst
    papier_door     TEXT                        -- naam of paraaf op de papieren lijst
);
CREATE INDEX IF NOT EXISTS idx_reg_vestiging_datum ON registraties (vestiging, datum);
CREATE INDEX IF NOT EXISTS idx_reg_controle ON registraties (controle_van);
CREATE INDEX IF NOT EXISTS idx_reg_uitkomst ON registraties (uitkomst);

CREATE TABLE IF NOT EXISTS afwijkingen (
    id                INTEGER PRIMARY KEY,
    registratie_id    INTEGER NOT NULL UNIQUE REFERENCES registraties(id),
    vestiging         TEXT NOT NULL REFERENCES vestigingen(code),
    reden             TEXT NOT NULL,
    status            TEXT NOT NULL CHECK (status IN ('open', 'afgehandeld')),
    ontstaan_op       TEXT NOT NULL,
    afgehandeld_door  TEXT,
    afgehandeld_naam  TEXT,
    afgehandeld_op    TEXT,
    afhandeling       TEXT,
    demo              INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_afw_status ON afwijkingen (status, vestiging);

-- Een correctie zet een nieuwe waarde naast de oude. De oude waarde blijft staan.
CREATE TABLE IF NOT EXISTS correcties (
    id              INTEGER PRIMARY KEY,
    registratie_id  INTEGER NOT NULL REFERENCES registraties(id),
    oude_waarde     REAL,
    nieuwe_waarde   REAL,
    reden           TEXT NOT NULL,
    gebruiker       TEXT NOT NULL,
    gebruiker_naam  TEXT NOT NULL,
    tijd            TEXT NOT NULL,
    demo            INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_corr_registratie ON correcties (registratie_id);
CREATE INDEX IF NOT EXISTS idx_corr_tijd ON correcties (tijd);

CREATE TABLE IF NOT EXISTS logboek (
    id         INTEGER PRIMARY KEY,
    tijd       TEXT NOT NULL,
    gebruiker  TEXT NOT NULL,
    actie      TEXT NOT NULL,
    details    TEXT NOT NULL DEFAULT '',
    ip         TEXT NOT NULL DEFAULT '',
    hash       TEXT                             -- vingerafdruk van deze regel plus de vorige (keten)
);
CREATE INDEX IF NOT EXISTS idx_logboek_tijd ON logboek (tijd);

CREATE TABLE IF NOT EXISTS instellingen (
    sleutel  TEXT PRIMARY KEY,
    waarde   TEXT NOT NULL
);
