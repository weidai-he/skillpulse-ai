"""Fetch only the pinned CPU encoder and tokenizer, never input data."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
folder = Path("models/minilm")
folder.mkdir(parents=True, exist_ok=True)
for name, size in [
    ("tokenizer.json", 466247),
    ("onnx/model_quint8_avx2.onnx", 23046789),
]:
    output = folder / Path(name).name
    data = (
        output.read_bytes()
        if output.exists()
        else urlopen(
            f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REVISION}/{name}",
            timeout=90,
        ).read(size + 1)
    )
    check = sha256(data).hexdigest()
    expected = (
        "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21"
        if name.endswith(".onnx")
        else "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"
    )
    if len(data) != size or check != expected:
        raise ValueError("Unexpected encoder file")
    if not output.exists():
        output.write_bytes(data)
    print(output, check)
