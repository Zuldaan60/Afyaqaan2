"""Nadiifinta Af Soomaaliga: tirooyinka (codka) iyo saxitaanka ereyada (turjumaadda)."""
import csv
import re
from pathlib import Path

ONES = ["eber", "kow", "laba", "saddex", "afar", "shan", "lix", "toddoba", "siddeed", "sagaal"]
TENS = ["", "toban", "labaatan", "soddon", "afartan", "konton", "lixdan", "toddobaatan", "siddeetan", "sagaashan"]


def number(n):
    for size, word in ((10**9, "bilyan"), (10**6, "milyan"), (1000, "kun"), (100, "boqol")):
        if n >= size:
            head, rest = divmod(n, size)
            text = word if head == 1 else f"{number(head)} {word}"
            return f"{text} iyo {number(rest)}" if rest else text
    if n < 10:
        return ONES[n]
    tens, one = divmod(n, 10)
    return f"{ONES[one]} iyo {TENS[tens]}" if one else TENS[tens]


def spoken(text):
    """Codku tirooyinka wuu ka boodaa, markaa erey ahaan u qor."""
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text).replace("%", " boqolkiiba")
    text = re.sub(r"\d{1,12}", lambda m: f" {number(int(m.group()))} ", text)
    return re.sub(r"[ \t]+", " ", text).replace("’", "'").strip()


def load_fixes(path):
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [(r["khalad"], r["sax"]) for r in csv.DictReader(f) if r.get("khalad") and r.get("sax")]


def clean(text, fixes):
    for wrong, right in fixes:
        text = re.sub(rf"\b{re.escape(wrong)}\b",
                      lambda m: right[:1].upper() + right[1:] if m.group()[0].isupper() else right,
                      text, flags=re.IGNORECASE)
    return re.sub(r" +([,.;:?!])", r"\1", text)
