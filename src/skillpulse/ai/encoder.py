"""Local Sentence Transformers all-MiniLM-L6-v2 using its pinned ONNX export."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Any

VERSION = (
    "all-MiniLM-L6-v2/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/int8/mean-chunks-v1"
)


@lru_cache(maxsize=1)
def runtime() -> tuple[Any, Any]:
    import onnxruntime as ort
    from tokenizers import Tokenizer

    from skillpulse.analytics.clusters import ENCODER_SHA, TOKENIZER_SHA

    root = Path("models/minilm")
    model = root / "model_quint8_avx2.onnx"
    config = root / "tokenizer.json"
    for p, expected in ((model, ENCODER_SHA), (config, TOKENIZER_SHA)):
        if sha256(p.read_bytes()).hexdigest() != expected:
            raise OSError("Unverified local encoder")
    tok = Tokenizer.from_file(str(config))
    tok.enable_truncation(max_length=256)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    return tok, ort.InferenceSession(
        str(model), sess_options=options, providers=["CPUExecutionProvider"]
    )


def encode(texts: list[str]) -> list[list[float]]:
    import numpy as np

    tok, model = runtime()
    out = np.zeros((len(texts), 384))
    chunks: list[tuple[int, list[int]]] = []
    for i, t in enumerate(texts):
        item = tok.encode(t)
        chunks.extend((i, part.ids) for part in [item, *item.overflowing])
    for offset in range(0, len(chunks), 8):
        batch = chunks[offset : offset + 8]
        ids = np.zeros((len(batch), max(len(p) for _, p in batch)), dtype=np.int64)
        for j, (_, piece) in enumerate(batch):
            ids[j, : len(piece)] = piece
        mask = (ids != 0).astype(np.int64)
        hidden = model.run(
            None,
            {
                "input_ids": ids,
                "attention_mask": mask,
                "token_type_ids": np.zeros_like(ids),
            },
        )[0]
        for j, (owner, _) in enumerate(batch):
            out[owner] += (hidden[j] * mask[j, :, None]).sum(axis=0)
    norms = np.linalg.norm(out, axis=1, keepdims=True)
    if not np.all(np.isfinite(norms) & (norms > 0)):
        raise ValueError("Invalid embedding")
    return [list(map(float, row)) for row in out / norms]
