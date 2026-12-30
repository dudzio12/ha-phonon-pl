"""Turns numbers, dates, times, amounts and symbols into Polish words."""

from pathlib import Path
import re

from num2words import num2words

from formulas import formulas

MONTHS = "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia".split()
# Feminine ordinals; other forms are built from them by changing the ending.
_ORD = {i + 1: w for i, w in enumerate(
    "pierwsza druga trzecia czwarta piąta szósta siódma ósma dziewiąta dziesiąta jedenasta dwunasta "
    "trzynasta czternasta piętnasta szesnasta siedemnasta osiemnasta dziewiętnasta".split())}
_ORD |= {20: "dwudziesta", 30: "trzydziesta", 40: "czterdziesta", 50: "pięćdziesiąta", 60: "sześćdziesiąta",
         70: "siedemdziesiąta", 80: "osiemdziesiąta", 90: "dziewięćdziesiąta", 0: "zerowa"}

# symbol: (1, 2-4, 5+, fraction, feminine)
_PER_HOUR = " na godzinę"
UNITS = {
    "°C": ("stopień", "stopnie", "stopni", "stopnia", False),
    "°": ("stopień", "stopnie", "stopni", "stopnia", False),
    "%": ("procent", "procent", "procent", "procent", False),
    "kWh": ("kilowatogodzina", "kilowatogodziny", "kilowatogodzin", "kilowatogodziny", True),
    "MWh": ("megawatogodzina", "megawatogodziny", "megawatogodzin", "megawatogodziny", True),
    "Wh": ("watogodzina", "watogodziny", "watogodzin", "watogodziny", True),
    "kW": ("kilowat", "kilowaty", "kilowatów", "kilowata", False),
    "W": ("wat", "waty", "watów", "wata", False),
    "V": ("wolt", "wolty", "woltów", "wolta", False),
    "A": ("amper", "ampery", "amperów", "ampera", False),
    "hPa": ("hektopaskal", "hektopaskale", "hektopaskali", "hektopaskala", False),
    "km/h": tuple(w + _PER_HOUR for w in ("kilometr", "kilometry", "kilometrów", "kilometra")) + (False,),
    "m/s": tuple(w + " na sekundę" for w in ("metr", "metry", "metrów", "metra")) + (False,),
    "µg/m³": tuple(w + " na metr sześcienny" for w in ("mikrogram", "mikrogramy", "mikrogramów", "mikrograma")) + (False,),
    "m³": tuple(w for w in ("metr sześcienny", "metry sześcienne", "metrów sześciennych", "metra sześciennego")) + (False,),
    "m²": ("metr kwadratowy", "metry kwadratowe", "metrów kwadratowych", "metra kwadratowego", False),
    "km": ("kilometr", "kilometry", "kilometrów", "kilometra", False),
    "cm": ("centymetr", "centymetry", "centymetrów", "centymetra", False),
    "mm": ("milimetr", "milimetry", "milimetrów", "milimetra", False),
    "m": ("metr", "metry", "metrów", "metra", False),
    "kg": ("kilogram", "kilogramy", "kilogramów", "kilograma", False),
    "g": ("gram", "gramy", "gramów", "grama", False),
    "l": ("litr", "litry", "litrów", "litra", False),
    "lx": ("luks", "luksy", "luksów", "luksa", False),
    "dB": ("decybel", "decybele", "decybeli", "decybela", False),
    "ppm": ("pe pe em",) * 4 + (False,),
    "GB": ("gigabajt", "gigabajty", "gigabajtów", "gigabajta", False),
    "MB": ("megabajt", "megabajty", "megabajtów", "megabajta", False),
    "h": ("godzina", "godziny", "godzin", "godziny", True),
    "min": ("minuta", "minuty", "minut", "minuty", True),
    "s": ("sekunda", "sekundy", "sekund", "sekundy", True),
}
_GROSZ = ("grosz", "grosze", "groszy", "grosza", False)
CURRENCIES = {
    "zł": (("złoty", "złote", "złotych", "złotego", False), _GROSZ),
    "PLN": (("złoty", "złote", "złotych", "złotego", False), _GROSZ),
    "€": (("euro",) * 4 + (False,), ("cent", "centy", "centów", "centa", False)),
    "EUR": (("euro",) * 4 + (False,), ("cent", "centy", "centów", "centa", False)),
    "$": (("dolar", "dolary", "dolarów", "dolara", False), ("cent", "centy", "centów", "centa", False)),
}
ABBREVIATIONS = {"np.": "na przykład", "m.in.": "między innymi", "ok.": "około", "itd.": "i tak dalej", "itp.": "i tym podobne",
          "tzn.": "to znaczy", "tzw.": "tak zwany", "godz.": "godzina", "nr": "numer", "ul.": "ulica", "dr": "doktor"}

_NUMBER = r"(?<![\w,.])([-−–]?)(\d{1,3}(?:[  ]\d{3})+|\d+)(?:[.,](\d+))?"
_ALT = lambda d: "|".join(re.escape(k) for k in sorted(d, key=len, reverse=True))


def ordinal(n: int, ending: str) -> str:
    """Ending: "a" (siódma), "ą" (siódmą), "ej" (siódmej) or "ego" (siódmego)."""
    def form(w: str) -> str:
        if ending == "a":
            return w
        return w[:-1] + ("i" if w[-2] == "g" and ending != "ą" else "") + ending
    if n in _ORD:
        return form(_ORD[n])
    return f"{form(_ORD[n // 10 * 10])} {form(_ORD[n % 10])}"


def year(n: int) -> str:
    if n == 2000:
        return "dwutysięcznego"
    base, rest = (n // 1000 * 1000, n % 1000) if 2000 < n < 2100 else (n // 100 * 100, n % 100)
    if not (1000 < n < 2100) or not rest or rest > 99:
        return in_words(n)
    return f"{num2words(base, lang='pl')} {ordinal(rest, 'ego')}"


def in_words(n: int, feminine: bool = False) -> str:
    w = num2words(n, lang="pl")
    if feminine:
        w = "jedna" if n == 1 else re.sub(r"\bdwa$", "dwie", w)
    return w


def form(n: int, f: tuple) -> str:
    if n == 1:
        return f[0]
    return f[1] if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else f[2]


def number(minus: str, whole: str, fraction: str | None, f: tuple | None = None) -> str:
    feminine = bool(f and f[4])
    n = int(re.sub(r"\D", "", whole))
    fraction = (fraction or "").rstrip("0")
    if not fraction:
        w, j = in_words(n, feminine), f and form(n, f)
    else:
        if fraction == "5":
            w = f"{in_words(n, feminine)} i pół" if n else "pół"
        else:
            zeros = "zero " * (len(fraction) - len(fraction.lstrip("0")))
            w = f"{in_words(n)} przecinek {zeros}{in_words(int(fraction))}"
        j = f and f[3]
    return ("minus " if minus else "") + w + (f" {j}" if j else "")


def _amount(m: re.Match) -> str:
    major, minor = CURRENCIES[m[4]]
    n = int(re.sub(r"\D", "", m[2]))
    g = int(((m[3] or "") + "00")[:2])
    parts = [f"{in_words(n)} {form(n, major)}"] if n or not g else []
    if g:
        parts.append(f"{in_words(g)} {form(g, minor)}")
    return ("minus " if m[1] else "") + " ".join(parts)


def _date(d: str, month: str, r: str | None) -> str:
    return f"{ordinal(int(d), 'ego')} {month}" + (f" {year(int(r))} roku" if r else "")


def _numeric_date(m: re.Match) -> str:
    d, month, r = (m[1], m[2], m[3]) if m[1] else (m[6], m[5], m[4])
    return _date(d, MONTHS[int(month) - 1], r) if 1 <= int(d) <= 31 and 1 <= int(month) <= 12 else m[0]


def _clock(m: re.Match) -> str:
    h, minutes = int(m[2]), int(m[3])
    if h > 23 or minutes > 59:
        return m[0]
    with_na = (m[1] or "").lower().startswith("na")
    w = ordinal(h, "ą" if with_na else "ej" if m[1] else "a")
    return (m[1] or "") + w + ("" if not minutes else f" {'zero ' if minutes < 10 else ''}{in_words(minutes)}")


def _load_dictionary() -> dict[str, str]:
    lines = (Path(__file__).parent / "dictionary.txt").read_text(encoding="utf-8").splitlines()
    pairs = (w.split("=", 1) for w in lines if "=" in w and not w.startswith("#"))
    return {a.strip(): b.strip() for a, b in pairs}


DICTIONARY = _load_dictionary()
_PRONUNCIATION = re.compile(rf"(?<!\w)({_ALT(DICTIONARY)})(?![^\W\d_])(?=(\d?))") if DICTIONARY else None


def normalize(t: str) -> str:
    t = formulas(re.sub(r"https?://\S+", "link", t))
    if _PRONUNCIATION:
        t = _PRONUNCIATION.sub(lambda m: DICTIONARY[m[1]] + (" " if m[2] else ""), t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+", "", t)
    t = re.sub(r"[*_`#~|]+", " ", t)
    t = re.sub("[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f\u200d]", "", t)
    t = re.sub(r"[„”“«»‟\"]", "", t).replace("’", "'").replace("‘", "'").replace("…", ".")
    t = re.sub(r"\s+[—–]\s+", ", ", t).replace("—", "-")
    t = re.sub(r"\s*[×·]\s*", " razy ", t).replace("÷", " podzielić na ").replace("→", ", ")
    t = t.replace("μ", "µ").replace("º", "°").replace("m3", "m³").replace("m2", "m²")
    t = re.sub(rf"(?<!\w)({_ALT(ABBREVIATIONS)})(?=\s)", lambda m: ABBREVIATIONS[m[1]], t)
    t = re.sub(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b(?:\s*r(?:oku|\.))?|\b(\d{4})-(\d{2})-(\d{2})\b", _numeric_date, t)
    t = re.sub(rf"\b(\d{{1,2}})\s+({'|'.join(MONTHS)})(?:\s+(\d{{4}})(?:\s+r(?:oku|\.))?)?",
               lambda m: _date(m[1], m[2], m[3]) if 1 <= int(m[1]) <= 31 else m[0], t)
    t = re.sub(r"(?i)(\b(?:o|do|od|po|przed|około|na)(?:\s+godzin(?:ie|y|ę))?\s+)?\b(\d{1,2}):(\d{2})(?::\d{2})?\b", _clock, t)
    t = re.sub(r"(?i)\b(po)\s+1\s*(l|kg)(?!\w)", lambda m: f"{m[1]} {'litrze' if m[2].lower() == 'l' else 'kilogramie'}", t)
    t = re.sub(rf"{_NUMBER}\s*({_ALT(CURRENCIES)})(?!\w)", _amount, t)
    t = re.sub(rf"{_NUMBER}\s*({_ALT(UNITS)})(?![\w/])", lambda m: number(m[1], m[2], m[3], UNITS[m[4]]), t)
    t = re.sub(r"(?<=\d)\s*[-–]\s*(?=\d)", " do ", t)
    t = re.sub(_NUMBER + r"(?!\w)", lambda m: number(m[1], m[2], m[3]), t)
    t = re.sub(r"(?<=\d)(?=[^\W\d])|(?<=[^\W\d])(?=\d)", " ", t)
    t = re.sub(r"\d+", lambda m: in_words(int(m[0])), t)
    for symbol, word in {"&": " i ", "+": " plus ", "=": " równa się ", "%": " procent ", "°": " stopni ", "/": " "}.items():
        t = t.replace(symbol, word)
    t = re.sub(r"\s+([,.!?;:])", r"\1", re.sub(r"\s+", " ", t)).strip()
    # Phonon skips colons; an ellipsis gives a pause of about 0.35 s, between a comma and a full stop.
    return re.sub(r":(?=\s|$)", "...", t)
