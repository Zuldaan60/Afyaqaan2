"""Maskaxda turjumaadda: NLLB-200 (CTranslate2), si buuxda offline."""
import csv
import re
import sys
from pathlib import Path

LANGS = {"Soomaali": "som_Latn", "Carabi": "arb_Arab",
         "Ingiriis": "eng_Latn", "Sawaaxili": "swh_Latn"}


def base_dir():
    # PyInstaller wuxuu faylasha ku furaa _MEIPASS
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parent))


def split_sentences(line):
    return [s for s in re.split(r"(?<=[.!?؟۔])\s+", line.strip()) if s]


def chunks(line, limit=60):
    """Jumlado; kuwa aadka u dheer waa la kala jaraa si aan waxba u lumin."""
    out = []
    for sentence in split_sentences(line):
        words = sentence.split()
        while len(words) > limit:
            cut = next((i + 1 for i in range(limit - 1, limit // 2, -1)
                        if words[i][-1] in ",;:،؛"), limit)
            out.append(" ".join(words[:cut]))
            words = words[cut:]
        out.append(" ".join(words))
    return out


def key(text):
    text = re.sub(r"[\u064B-\u0652\u0640]", "", text)
    return " ".join(text.lower().split()).rstrip(".!?؟۔ ")


def load_glossary(path):
    """CSV: from,to,source,target  ->  {(from, to, source): target}"""
    table = {}
    if Path(path).exists():
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if all(row.get(c) for c in ("from", "to", "source", "target")):
                    table[(row["from"], row["to"], key(row["source"]))] = row["target"]
    return table


class Translator:
    def __init__(self, model_dir=None, glossary=None):
        import ctranslate2
        import sentencepiece
        model_dir = Path(model_dir or base_dir() / "model")
        if not (model_dir / "model.bin").exists():
            raise FileNotFoundError(f"Model-ka lama helin: {model_dir}")
        self.model = ctranslate2.Translator(str(model_dir), device="cpu", compute_type="int8")
        # Akhri bytes si magac folder oo aan Latin ahayn u shaqeeyo
        self.sp = sentencepiece.SentencePieceProcessor(
            model_proto=(model_dir / "sentencepiece.bpe.model").read_bytes())
        self.glossary = glossary or {}

    def translate(self, text, src, tgt, progress=None, stop=None):
        """Turjun qoraal dheer; progress(dhammaaday, wadar), stop() -> True si loo joojiyo."""
        if src == tgt:
            return text
        hit = self.glossary.get((src, tgt, key(text)))
        if hit:
            return hit
        lines = [chunks(line) for line in text.strip().split("\n")]
        flat = [c for line in lines for c in line]
        done = []
        for i in range(0, len(flat), 8):
            if stop and stop():
                break
            done += self._batch(flat[i:i + 8], src, tgt)
            if progress:
                progress(len(done), len(flat))
        it = iter(done)
        return "\n".join(" ".join(next(it, "") for _ in line).strip() for line in lines).strip()

    def _batch(self, parts, src, tgt):
        out = [self.glossary.get((src, tgt, key(p))) for p in parts]
        todo = [i for i, hit in enumerate(out) if not hit]
        if todo:
            tokens = [[LANGS[src]] + self.sp.encode(parts[i], out_type=str) + ["</s>"] for i in todo]
            results = self.model.translate_batch(
                tokens, target_prefix=[[LANGS[tgt]]] * len(tokens), beam_size=4,
                max_decoding_length=512, no_repeat_ngram_size=4)
            for i, r in zip(todo, results):
                out[i] = self.sp.decode(r.hypotheses[0][1:])
        return out
