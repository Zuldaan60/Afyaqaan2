"""Codka oo dhan OFFLINE: Piper (Ingiriis, Carabi, Sawaaxili) iyo Meta MMS (Soomaali) + sherpa-onnx."""
import array
import re
import tempfile

import lameenc
import sherpa_onnx

import soomaali
from engine import base_dir, chunks, join_wrapped

VOICES = {"Soomaali": "som", "Ingiriis": "en_US-lessac-medium",
          "Carabi": "ar_JO-kareem-medium", "Sawaaxili": "sw_CD-lanfrica-medium"}
_loaded = {}


def _voice(lang):
    if lang not in _loaded:
        name = VOICES[lang]
        folder = base_dir() / "voices" / (name if name == "som" else "vits-piper-" + name)
        model = folder / ("model.onnx" if name == "som" else name + ".onnx")
        vits = sherpa_onnx.OfflineTtsVitsModelConfig(
            model=str(model), tokens=str(folder / "tokens.txt"),
            data_dir="" if name == "som" else str(folder / "espeak-ng-data"))
        if name == "som":  # cod degan, aan boodboodin, xoogaa gaabis ah
            vits.noise_scale, vits.noise_scale_w, vits.length_scale = 0.5, 0.6, 1.08
        config = sherpa_onnx.OfflineTtsConfig(
            model=sherpa_onnx.OfflineTtsModelConfig(vits=vits, num_threads=4),
            max_num_sentences=8)
        if not model.exists() or not config.validate():
            raise RuntimeError(f"Codka {lang} lama helin")
        _loaded[lang] = sherpa_onnx.OfflineTts(config)
    return _loaded[lang]


def parts(text, lang):
    if lang == "Soomaali":
        text = soomaali.spoken(text)
    return [p for line in join_wrapped(text).split("\n") for p in chunks(line, 30) if re.search(r"\w", p)]


def speak(text, lang):
    """Qoraalka oo dhan hal mp3 (kaydinta)."""
    return _mp3(parts(text, lang), lang)


def stream(text, lang):
    """mp3 yaryar oo isku xiga, si codku isla markiiba u bilowdo."""
    todo, size = parts(text, lang), 1
    if not todo:
        raise RuntimeError("Qoraalkan lama akhrin karo")
    while todo:
        yield _mp3(todo[:size], lang)
        todo, size = todo[size:], 3


def _mp3(pieces, lang):
    tts, samples, rate = _voice(lang), array.array("h"), 16000
    for part in pieces:
        audio = tts.generate(part)
        rate = audio.sample_rate
        pcm = [int(max(-1.0, min(1.0, x)) * 32767) for x in audio.samples]
        loud = [i for i, x in enumerate(pcm) if abs(x) > 300]
        if loud:  # ka jar aamusnaanta dheer ee labada daraf
            pcm = pcm[max(0, loud[0] - rate // 50):loud[-1] + rate // 20]
        samples.extend(pcm)
        samples.extend([0] * (rate // 8))
    if not samples:
        raise RuntimeError("Qoraalkan lama akhrin karo")
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(64)
    encoder.set_in_sample_rate(rate)
    encoder.set_channels(1)
    encoder.set_quality(2)
    data = encoder.encode(samples.tobytes()) + encoder.flush()
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        f.write(data)
    return f.name
