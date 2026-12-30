"""Tijaabi model-ka dhabta ah (qaamuus la'aan) 6-da jiho; natiijada: tijaabo.txt"""
import sys
from engine import Translator

CASES = [
    ("Ingiriis", "Soomaali", "The children are going to school today."),
    ("Soomaali", "Ingiriis", "Carruurtu maanta dugsiga ayay aadayaan."),
    ("Carabi", "Soomaali", "يذهب الأطفال إلى المدرسة اليوم."),
    ("Soomaali", "Carabi", "Carruurtu maanta dugsiga ayay aadayaan."),
    ("Sawaaxili", "Soomaali", "Watoto wanaenda shule leo."),
    ("Soomaali", "Sawaaxili", "Carruurtu maanta dugsiga ayay aadayaan."),
]

t = Translator(model_dir="model")
failed = 0
with open("tijaabo.txt", "w", encoding="utf-8-sig") as out:
    for src, tgt, text in CASES:
        result = t.translate(text, src, tgt).strip()
        ok = bool(result) and result != text
        failed += not ok
        out.write(f"{src} -> {tgt} [{'OK' if ok else 'KHALAD'}]\n{text}\n{result}\n\n")
import cod
for lang, text in (("Soomaali", "Subax wanaagsan"), ("Ingiriis", "Good morning"),
                   ("Carabi", "صباح الخير"), ("Sawaaxili", "Habari za asubuhi")):
    cod.speak(text, lang)
    print("cod OK:", cod.VOICES[lang])
print("Failed:", failed)
sys.exit(1 if failed else 0)
