"""Hal mar ku orod kombiitarka software-ka lagu dhisayo (internet ayuu u baahan yahay)."""
import tarfile
import urllib.request

from huggingface_hub import snapshot_download

# Model-ka NLLB-200 distilled 1.3B (int8)
snapshot_download(
    "OpenNMT/nllb-200-distilled-1.3B-ct2-int8",
    revision="70f572adafa4794890ce7826156a4209717855af",
    local_dir="model",
    allow_patterns=["model.bin", "config.json", "shared_vocabulary.json"],
)
# Tokenizer-ka NLLB (isku mid ayuu u yahay 600M iyo 1.3B)
snapshot_download(
    "JustFrederik/nllb-200-distilled-600M-ct2-int8",
    revision="f84941bd43259bdf2e6e56ab779bc30b481df5a0",
    local_dir="model",
    allow_patterns=["sentencepiece.bpe.model"],
)
# Codka Soomaaliga (Meta MMS-TTS)
snapshot_download(
    "willwade/mms-tts-multilingual-models-onnx",
    local_dir="voices",
    allow_patterns=["som/model.onnx", "som/tokens.txt"],
)

# Codadka Ingiriiska, Carabiga iyo Sawaaxiliga (Piper)
for name in ("en_US-lessac-medium", "ar_JO-kareem-medium", "sw_CD-lanfrica-medium"):
    url = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-{name}.tar.bz2"
    archive, _ = urllib.request.urlretrieve(url)
    with tarfile.open(archive, "r:bz2") as tar:
        tar.extractall("voices", filter="data")

# Qaamuusyada Carabiga (nooc go'an)
import arabic

url = "https://github.com/samt-qa/khizanat-almaajim/archive/f0faa08f5d21c512f9b66bd7929c8fd19f408562.tar.gz"
archive, _ = urllib.request.urlretrieve(url)
with tarfile.open(archive, "r:gz") as tar:
    tar.extractall("maajim", filter="data")
arabic.build(next(__import__("pathlib").Path("maajim").iterdir()) / "data")
