"""CPU-only exploratory text clustering with fixed inputs for stability checks."""

import re
from hashlib import sha256
from pathlib import Path
from statistics import median
from typing import Any

import numpy as np

from skillpulse.analytics.cohort import Job, Row, clean

SEED = 417
ENCODER_SHA = "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21"
TOKENIZER_SHA = "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"


def embeddings(texts: list[str], folder: Path) -> Any:
    import onnxruntime as ort
    from sklearn.preprocessing import normalize
    from tokenizers import Tokenizer

    model = folder / "model_quint8_avx2.onnx"
    config = folder / "tokenizer.json"
    if (
        sha256(model.read_bytes()).hexdigest() != ENCODER_SHA
        or sha256(config.read_bytes()).hexdigest() != TOKENIZER_SHA
    ):
        raise ValueError("Encoder digest mismatch")
    tok = Tokenizer.from_file(str(config))
    tok.enable_truncation(max_length=256)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(
        str(model), sess_options=options, providers=["CPUExecutionProvider"]
    )
    output = []
    for text in texts:
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        vectors = []
        for sentence in sentences:
            piece = tok.encode(sentence)
            for part in [piece, *piece.overflowing]:
                ids = np.array([part.ids], dtype=np.int64)
                hidden = session.run(
                    None,
                    {
                        "input_ids": ids,
                        "attention_mask": np.ones_like(ids),
                        "token_type_ids": np.zeros_like(ids),
                    },
                )[0]
                vectors.append(hidden.mean(axis=1)[0])
        output.append(normalize(np.array(vectors)).mean(axis=0))
    return normalize(np.array(output))


def compare(
    rows: list[Job], folder: Path = Path("models/minilm"), repeats: int = 25
) -> Row:
    from sklearn.cluster import AgglomerativeClustering, KMeans
    from sklearn.decomposition import PCA
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics import adjusted_rand_score, silhouette_score
    from threadpoolctl import threadpool_limits

    texts = [clean(j.text) for j in rows if clean(j.text)]
    n = len(texts)
    if n < 10 or len(set(texts)) < 5:
        raise ValueError("Insufficient distinct texts for clustering")
    tf = TfidfVectorizer(
        stop_words="english",
        min_df=2,
        max_df=0.90,
        ngram_range=(1, 2),
        sublinear_tf=True,
        max_features=3000,
    )
    words = tf.fit_transform(texts).toarray()
    terms = tf.get_feature_names_out()
    if np.any(np.linalg.norm(words, axis=1) == 0):
        raise ValueError("Empty TF-IDF row")
    methods = {"TF-IDF": words, "MiniLM": embeddings(texts, folder)}
    scores = []
    projection = {}
    rng = np.random.default_rng(SEED)
    samples = [
        np.sort(rng.choice(n, int(n * 0.8), replace=False)) for _ in range(repeats)
    ]

    def fit(x: Any, k: int, method: str, seed: int) -> Any:
        if method == "K-means":
            return KMeans(n_clusters=k, n_init=20, random_state=seed).fit_predict(x)
        return AgglomerativeClustering(
            n_clusters=k, metric="cosine", linkage="average"
        ).fit_predict(x)

    with threadpool_limits(limits=1):
        for name, x in methods.items():
            pca = PCA(n_components=2, svd_solver="full")
            projection[name] = {
                "coordinates": pca.fit_transform(x).tolist(),
                "variance": pca.explained_variance_ratio_.tolist(),
            }
            for method in ("K-means", "Average linkage"):
                for k in (2, 3, 4):
                    labels = fit(x, k, method, SEED)
                    if len(set(labels)) != k:
                        continue
                    values = [
                        float(
                            adjusted_rand_score(
                                labels[ix], fit(x[ix], k, method, SEED + i)
                            )
                        )
                        for i, ix in enumerate(samples)
                    ]
                    clusters = []
                    for label in range(k):
                        contrast = words[labels == label].mean(axis=0) - words[
                            labels != label
                        ].mean(axis=0)
                        clusters.append(
                            {
                                "size": int(sum(labels == label)),
                                "terms": terms[np.argsort(-contrast)[:5]].tolist(),
                            }
                        )
                    scores.append(
                        {
                            "representation": name,
                            "method": method,
                            "k": k,
                            "silhouette": float(
                                silhouette_score(x, labels, metric="cosine")
                            ),
                            "median_ari": median(values),
                            "ari_q1": float(np.quantile(values, 0.25)),
                            "ari_q3": float(np.quantile(values, 0.75)),
                            "clusters": clusters,
                            "labels": labels.tolist(),
                        }
                    )
    return {
        "seed": SEED,
        "documents": n,
        "subset": len(samples[0]),
        "repeats": repeats,
        "scores": scores,
        "projection": projection,
        "encoder_sha": ENCODER_SHA,
    }
