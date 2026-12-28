"""Hal mar ku orod kombiitarka software-ka lagu dhisayo (internet ayuu u baahan yahay)."""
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
