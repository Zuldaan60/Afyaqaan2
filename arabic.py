"""قاموس عربي: معاجم التراث (khizanat-almaajim) + المرادفات والأضداد. Dhammaan offline."""
import csv
import json
import re
import sqlite3

from engine import base_dir

BOOKS = [("mufradat", "المفردات في غريب القرآن - الراغب الأصفهاني"),
         ("sijistani", "غريب القرآن - السجستاني"),
         ("mukhtar", "مختار الصحاح"), ("misbah", "المصباح المنير"), ("maqayis", "مقاييس اللغة"),
         ("sihah", "الصحاح"), ("qamus", "القاموس المحيط"), ("lisan", "لسان العرب"),
         ("furuq", "الفروق اللغوية - العسكري"), ("addad", "الأضداد - ابن الأنباري")]


def norm(word):
    word = re.sub("[\u064b-\u065f\u0670\u0640]", "", word or "").strip()
    return re.sub("[أإآٱ]", "ا", word).replace("ى", "ي")


def build(data_dir, out="arabic.db"):
    """data_dir: folder-ka data/ ee khizanat-almaajim."""
    from pathlib import Path
    Path(out).unlink(missing_ok=True)
    db = sqlite3.connect(out)
    db.execute("CREATE TABLE e(book TEXT, root TEXT, head TEXT, text TEXT)")
    for book, _ in BOOKS:
        files = [f for f in sorted(Path(data_dir, book).glob("*.json")) if f.name != "meta.json"]
        assert files, book
        for f in files:
            db.executemany("INSERT INTO e VALUES(?,?,?,?)", [
                (book, norm(x.get("root")), norm(x.get("head")), x["text"])
                for x in json.loads(f.read_text(encoding="utf-8"))])
    db.execute("CREATE INDEX r ON e(root)")
    db.execute("CREATE INDEX h ON e(head)")
    db.commit()
    db.close()


def candidates(word):
    """Ereyga, kaddib qiyaasta asalka (الجذر)."""
    w = norm(word)
    yield w
    w = re.sub(r"^(و|ف|ب|ك|ل)?ال", "", w)
    yield w
    w = re.sub(r"(ات|ون|ين|ان|ها|هم|ة|ه)$", "", w) if len(w) > 3 else w
    yield w
    for form in (re.sub(r"^(است|مست|ان|ا|م|ت|ي)", "", w) if len(w) > 3 else w, w):
        yield form
        bare = re.sub("[اوي]", "", form)
        yield bare
        if len(bare) == 2:
            yield bare + bare[-1]
        if len(form) == 4:
            yield form[:2] + form[3]


def entries(db, word):
    for c in candidates(word):
        if len(c) < 2:
            continue
        rows = db.execute("SELECT book, head, text FROM e WHERE root=? OR head=?", (c, c)).fetchall()
        if rows:
            return c, rows
    return None, []


def synonyms(word):
    key = norm(word)
    parts = []
    path = base_dir() / "muraadif_hubsan.csv"
    if path.exists():
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                syn, ant = r["syn"].split("|"), r["ant"].split("|")
                if key == norm(r["word"]) or key in map(norm, syn):
                    same = [x for x in [r["word"]] + syn if norm(x) != key]
                    parts += ["المرادفات: " + "، ".join(same), "الأضداد: " + "، ".join(ant)]
                elif key in map(norm, ant):
                    parts += ["الأضداد: " + "، ".join([r["word"]] + syn)]
    path = base_dir() / "muraadif_weyn.json"
    found = False
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        bare = re.sub("^ال", "", key)
        hit = data.get(key) or data.get(bare) or data.get("ال" + bare)
        if hit:
            found = True
            if hit[0]:
                parts.append("مرادفات: " + "، ".join(hit[0][:40]))
            if hit[1]:
                parts.append("أضداد: " + "، ".join(hit[1][:40]))
    path = base_dir() / "muraadif.json"
    if path.exists() and not found:
        hit = json.loads(path.read_text(encoding="utf-8")).get(key)
        if hit:
            parts.append("\n(آلي من Arabic WordNet، قد يكون فيه خطأ)")
            if hit[0]:
                parts.append("مرادفات محتملة: " + "، ".join(hit[0][:15]))
            if hit[1]:
                parts.append("أضداد محتملة: " + "، ".join(hit[1][:10]))
    return "\n".join(parts)


def lookup(word, limit=2500):
    if not norm(word):
        return ""
    out = [synonyms(word) or "لم توجد مرادفات أو أضداد."]
    path = base_dir() / "arabic.db"
    if not path.exists():
        return out[0] + "\n\nقاعدة المعاجم غير موجودة."
    db = sqlite3.connect(path)
    root, rows = entries(db, word)
    db.close()
    if not rows:
        return out[0] + "\n\nلم توجد الكلمة في المعاجم. جرّب الجذر (مثلا: ظلم)."
    out.append(f"الجذر / المادة: {root}")
    for book, title in BOOKS:
        found = [t for b, _, t in rows if b == book]
        if found:
            text = "\n\n".join(found)
            out.append(f"════ {title} ════\n{text[:limit]}{' …' if len(text) > limit else ''}")
    return "\n\n".join(out)
