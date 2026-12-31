"""No downloaded weights. This checks plumbing only."""

from pathlib import Path

import pytest

from skillpulse.nlp.providers import Transformer


def test_local_bio_inference(tmp_path: Path) -> None:
    torch = pytest.importorskip("torch")
    hf = pytest.importorskip("transformers")
    tokenizer = hf.BertTokenizer(
        vocab={"[PAD]": 0, "[UNK]": 1, "[CLS]": 2, "[SEP]": 3, "[MASK]": 4, "python": 5}
    )
    tokenizer.save_pretrained(tmp_path)
    config = hf.BertConfig(
        vocab_size=6,
        hidden_size=8,
        num_hidden_layers=1,
        num_attention_heads=2,
        intermediate_size=12,
        max_position_embeddings=64,
        id2label={0: "B", 1: "I", 2: "O"},
    )
    model = hf.BertForTokenClassification(config)
    with torch.no_grad():
        model.classifier.weight.zero_()
        model.classifier.bias.copy_(torch.tensor([10.0, 0.0, 0.0]))
    model.save_pretrained(tmp_path)
    result = Transformer(tmp_path).extract(" ".join(["Python"] * 80))
    assert len(result) == 80 and all(r.value == "Python" for r in result)
