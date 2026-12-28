"""Qaamuus: ka raadi ereyga PDF-ka isticmaalaha (kombiitarkiisa ayuu ku kaydsan yahay)."""
import json
import os
import re
from pathlib import Path

STORE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Afyaqaan-qaamuus.json"
HEAD = re.compile(r"^([^\W\d_’'\-]+(?:-[^\W\d_]+)?)[¹²³⁴]?\s+(?:m\.|f\.|s\.|fk\.|qy\.|k\.|u\.|x\.)")


def build(path, progress=None):
    from pypdf import PdfReader
    pages = PdfReader(path).pages
    index, current = {}, None
    for n, page in enumerate(pages):
        for line in (page.extract_text() or "").split("\n"):
            m = HEAD.match(line.strip())
            if m:
                current = index.setdefault(m.group(1).rstrip('¹²³⁴').lower(), [])
                current.append(line.strip())
            elif current is not None and len(current[-1]) < 2000 and not line.strip().isdigit():
                current[-1] += " " + line.strip()
        if progress and n % 20 == 0:
            progress(n + 1, len(pages))
    if not index:
        raise ValueError("Faylkan erayo qaamuus lagama helin")
    STORE.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    return index


def load():
    return json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}


def search(index, word):
    word = word.strip().lower()
    if word in index:
        return "\n\n".join(index[word])
    near = sorted(w for w in index if w.startswith(word))[:30] if word else []
    return "Erayo u dhow: " + ", ".join(near) if near else "Lama helin."
