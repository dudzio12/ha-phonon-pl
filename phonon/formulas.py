"""Reads formulas aloud: turns LaTeX and plain notation such as Δ = b² − 4ac into Polish words."""

import re

LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz", "a be ce de e ef gie ha i jot ka el em en o pe ku er es te u fał wu iks igrek zet".split()))
GREEK = {"alpha": "alfa", "beta": "beta", "gamma": "gamma", "delta": "delta", "epsilon": "epsilon", "varepsilon": "epsilon",
           "theta": "teta", "lambda": "lambda", "mu": "mi", "pi": "pi", "rho": "ro", "sigma": "sigma", "tau": "tau", "phi": "fi",
           "varphi": "fi", "omega": "omega", "infty": "nieskończoność"}
OPERATIONS = {"cdot": "razy", "times": "razy", "div": "podzielić na", "pm": "plus minus", "leq": "mniejsze lub równe", "le": "mniejsze lub równe",
             "geq": "większe lub równe", "ge": "większe lub równe", "neq": "nie równa się", "ne": "nie równa się", "approx": "około",
             "sin": "sinus", "cos": "kosinus", "tan": "tangens", "tg": "tangens", "ctg": "kotangens", "log": "logarytm",
             "ln": "logarytm naturalny", "sum": "suma", "int": "całka", "to": "dąży do", "rightarrow": "strzałka", "circ": "stopni"}
SYMBOLS = {"=": "równa się", "+": "plus", "-": "minus", "−": "minus", "–": "minus", "*": "razy", "·": "razy", "×": "razy", "/": "przez",
         "<": "mniejsze od", ">": "większe od", "±": "plus minus", "≤": "mniejsze lub równe", "≥": "większe lub równe", "≈": "około",
         "≠": "nie równa się", "Δ": "delta", "∆": "delta", "π": "pi", "%": "procent"}
_GROUP = r"\{((?:[^{}]|\{[^{}]*\})*)\}"
_NOT_WORDS = r"(?!(?:to|do|na|i|w|z|o|u|co|od|po|za|ze|we|ma|by)\b)"
# Formula without markup: a run of symbols with an equals sign and a power, a root or a delta.
_BARE = re.compile(rf"(?<!\w)(?:(?:{_NOT_WORDS}[A-Za-z]{{1,3}}(?![^\W\d_²³])|\d+(?:[.,]\d+)?|[Δ∆π√±=+\-−–*/()²³^{{}}_·×])\s*){{3,}}")
_LATEX = re.compile(r"\\\((.+?)\\\)|\\\[(.+?)\\\]|\$\$(.+?)\$\$|\$([^$\n]*[\\^_=][^$\n]*)\$", re.S)


def _power(w: str) -> str:
    w = w.strip()
    return {"2": " do kwadratu ", "3": " do sześcianu "}.get(w, f" do potęgi {read(w)} ")


def read(t: str) -> str:
    t = re.sub(r"\\(?:left|right|displaystyle|,|;|!|quad)", " ", t).replace("²", "^2").replace("³", "^3")
    t = re.sub(r"\\(?:text|mathrm|operatorname)" + _GROUP, lambda m: f" \0{m[1]}\0 ", t)
    for _ in range(3):  # nested fractions and roots
        t = re.sub(r"\\[dt]?frac\s*" + _GROUP + r"\s*" + _GROUP, lambda m: f" \0{read(m[1])}, przez {read(m[2])}\0 ", t)
        t = re.sub(r"\\sqrt\s*" + _GROUP, lambda m: f" \0pierwiastek z {read(m[1])}\0 ", t)
    t = re.sub(r"√\s*\(([^()]*)\)|√\s*(\w+)", lambda m: f" \0pierwiastek z {read(m[1] or m[2])}\0 ", t)
    t = re.sub(r"\^\s*(?:" + _GROUP + r"|(\d+|\w))", lambda m: f" \0{_power(m[1] or m[2])}\0 ", t)
    result = []
    for i, chunk in enumerate(t.split("\0")):
        if i % 2:  # already read
            result.append(chunk)
            continue
        for m in re.finditer(r"\\([A-Za-z]+)|(\d+(?:[.,]\d+)?)|([A-Za-z])|(\S)", chunk):
            if m[1]:
                n = m[1]
                result.append(GREEK.get(n.lower()) or OPERATIONS.get(n) or n)
            elif m[3]:
                result.append(LETTERS[m[3].lower()])
            elif m[4]:
                result.append(SYMBOLS.get(m[4], ""))
            else:
                result.append(m[2])
    return re.sub(r"\s+", " ", " ".join(result)).replace(" ,", ",").strip()


def formulas(t: str) -> str:
    t = _LATEX.sub(lambda m: f" {read(next(g for g in m.groups() if g))} ", t)

    def bare(m: re.Match) -> str:
        w = m[0]
        return f"{read(w)} " if "=" in w and re.search(r"[²³^√Δ∆]", w) else w
    return re.sub(r"(?<=\w)²", " do kwadratu", _BARE.sub(bare, t)) if "m²" not in t else _BARE.sub(bare, t)
