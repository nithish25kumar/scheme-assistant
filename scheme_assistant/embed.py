"""Multilingual sentence embeddings (multilingual-e5-small, 8-bit ONNX, about 120 MB, runs on a CPU)."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

REPO = "Xenova/multilingual-e5-small"
REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
# The original SentencePiece vocabulary: same tokens as tokenizer.json, with about 240 MB less memory.
VOCAB_REPO = "intfloat/multilingual-e5-small"
VOCAB_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
BOS, PAD, EOS, UNK = 0, 1, 2, 3
MAX_TOKENS = 512


@lru_cache(maxsize=1)
def _load():
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from sentencepiece import SentencePieceProcessor

    model = hf_hub_download(REPO, "onnx/model_quantized.onnx", revision=REVISION)
    vocab = SentencePieceProcessor(model_file=hf_hub_download(VOCAB_REPO, "sentencepiece.bpe.model", revision=VOCAB_REVISION))
    return vocab, ort.InferenceSession(model, providers=["CPUExecutionProvider"])


def token_ids(vocab, text: str) -> list[int]:
    """XLM-RoBERTa ids: the vocabulary's own ids shifted by one, between the start and end marks."""
    pieces = [i + 1 if i > 2 else UNK for i in vocab.encode(text.strip())]
    return [BOS, *pieces[:MAX_TOKENS - 2], EOS]


def embed(texts: list[str], kind: str, batch: int = 1) -> np.ndarray:
    """kind is "query" or "passage"; the model was trained with these prefixes.

    One text at a time by default: the 8-bit model gives slightly different vectors when texts
    share a batch, enough to flip a close refusal, and a real question always comes alone.
    """
    vocab, session = _load()
    names = {i.name for i in session.get_inputs()}
    out = []
    for i in range(0, len(texts), batch):
        rows = [token_ids(vocab, f"{kind}: {t}") for t in texts[i:i + batch]]
        width = max(map(len, rows))
        ids = np.array([r + [PAD] * (width - len(r)) for r in rows], dtype=np.int64)
        mask = np.array([[1] * len(r) + [0] * (width - len(r)) for r in rows], dtype=np.int64)
        feeds = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        hidden = session.run(None, {k: v for k, v in feeds.items() if k in names})[0]
        m = mask[..., None]
        v = (hidden * m).sum(1) / m.sum(1)
        out.append(v / np.linalg.norm(v, axis=1, keepdims=True))
    return np.concatenate(out).astype(np.float32)
