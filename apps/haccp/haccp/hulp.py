"""Tijd, getallen en teksten in het Nederlands."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TIJDZONE = ZoneInfo("Europe/Amsterdam")

DAGEN = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]
MAANDEN = ["januari", "februari", "maart", "april", "mei", "juni", "juli",
           "augustus", "september", "oktober", "november", "december"]


def nu():
    return datetime.now(timezone.utc)


def nu_utc():
    return naar_tekst(nu())


def naar_tekst(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lees_tijd(tekst):
    """Leest een tijd als 2026-12-14T09:30:00Z of 2026-12-14T09:30:00.123Z."""
    if not tekst:
        return None
    try:
        moment = datetime.fromisoformat(tekst.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def lokaal(moment):
    if isinstance(moment, str):
        moment = lees_tijd(moment)
    return moment.astimezone(TIJDZONE) if moment else None


def vandaag():
    return lokaal(nu()).date()


def lokale_datum(moment):
    return lokaal(moment).date().isoformat()


def lees_datum(tekst, standaard=None):
    try:
        return date.fromisoformat(tekst)
    except (TypeError, ValueError):
        return standaard


def datum_tekst(dag, met_jaar=False):
    if isinstance(dag, str):
        dag = date.fromisoformat(dag)
    tekst = f"{DAGEN[dag.weekday()]} {dag.day} {MAANDEN[dag.month - 1]}"
    return f"{tekst} {dag.year}" if met_jaar else tekst


def tijd_tekst(moment):
    m = lokaal(moment)
    return m.strftime("%H:%M") if m else ""


def datum_tijd_tekst(moment):
    m = lokaal(moment)
    return m.strftime("%d-%m-%Y %H:%M") if m else ""


def klok(dag, hhmm):
    """Lokale datum + 'hh:mm' -> tijd in UTC."""
    uur, minuut = (int(x) for x in hhmm.split(":"))
    return datetime(dag.year, dag.month, dag.day, uur, minuut, tzinfo=TIJDZONE).astimezone(timezone.utc)


def getal_tekst(waarde, decimalen=1):
    if waarde is None:
        return ""
    tekst = f"{abs(waarde):.{decimalen}f}".replace(".", ",")
    return ("−" if waarde < 0 else "") + tekst


def kort_getal(waarde):
    """7.0 -> '7', 7.5 -> '7,5', -18.0 -> '−18'."""
    if waarde is None:
        return ""
    return getal_tekst(waarde, 0 if float(waarde).is_integer() else 1)


def graden(waarde):
    return f"{getal_tekst(waarde)} °C" if waarde is not None else ""


def grens_tekst(minimum, maximum):
    if minimum is not None and maximum is not None:
        return f"{kort_getal(minimum)} tot {kort_getal(maximum)} °C"
    if maximum is not None:
        return f"maximaal {kort_getal(maximum)} °C"
    if minimum is not None:
        return f"minimaal {kort_getal(minimum)} °C"
    return "geen grens"


def lees_getal(tekst):
    """'4,5' of '-18' -> float. Lege of foute invoer -> None."""
    if tekst is None:
        return None
    if isinstance(tekst, (int, float)):
        return float(tekst)
    tekst = str(tekst).strip().replace(",", ".").replace("−", "-").replace(" ", "")
    if not tekst:
        return None
    try:
        return float(tekst)
    except ValueError:
        return None


def binnen_grens(waarde, minimum, maximum):
    if waarde is None:
        return True
    if minimum is not None and waarde < minimum:
        return False
    if maximum is not None and waarde > maximum:
        return False
    return True


def plus_minuten(moment, minuten):
    return moment + timedelta(minutes=minuten)
