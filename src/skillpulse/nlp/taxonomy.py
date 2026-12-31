"""First form is canonical. See docs/annotation.md for attribution and scope."""

import re
from collections.abc import Iterator

VERSION = "v1.2"
GROUPS = {
    "Programming languages": [
        "Python",
        "R|R language|R programming",
        "Go|Golang",
        "C|C language",
        "C++",
        "C#",
        "Java",
        "JavaScript",
        "Scala",
        "Julia",
        "TypeScript",
        "SAS",
    ],
    "SQL and databases": [
        "SQL|Structured Query Language",
        "PostgreSQL|Postgres",
        "MySQL",
        "SQL Server|Microsoft SQL Server",
        "SQLite",
        "MongoDB",
        "Redis",
        "Snowflake",
        "BigQuery",
        "NoSQL",
    ],
    "Statistics": [
        "Statistics|statistical analysis",
        "Bayesian inference|Bayesian statistics",
        "A/B testing|AB testing",
        "Hypothesis testing",
        "Regression|regression analysis",
        "Causal inference",
        "Experimental design",
    ],
    "Machine learning": [
        "Machine learning|ML",
        "Scikit-learn|sklearn|scikit learn",
        "XGBoost",
        "LightGBM",
        "Feature engineering",
        "Random forest|random forests",
        "Natural language processing|NLP",
    ],
    "Deep learning": [
        "Deep learning",
        "PyTorch",
        "TensorFlow",
        "Keras",
        "Neural networks|neural network",
        "Transformers|transformer models",
    ],
    "Generative AI": [
        "Generative AI|GenAI|generative artificial intelligence",
        "Large Language Models|LLM|LLMs|large language model",
        "Diffusion models",
        "GPT",
    ],
    "LLM engineering": [
        "Prompt engineering|prompt design",
        "Fine-tuning|fine tuning|finetuning",
        "LoRA",
        "LangChain",
        "LLM evaluation|LLM evaluations",
        "Hugging Face Transformers",
    ],
    "RAG": [
        "Retrieval-augmented generation|retrieval augmented generation|RAG",
        "Vector search",
        "Vector databases|vector database",
        "Embeddings|text embeddings",
        "pgvector",
        "FAISS",
        "Pinecone",
    ],
    "Cloud computing": [
        "AWS|Amazon Web Services|Amazon Web Services AWS",
        "Azure|Microsoft Azure",
        "Google Cloud|GCP|Google Cloud Platform",
        "Amazon S3|AWS S3",
        "SageMaker|Amazon SageMaker",
    ],
    "MLOps": [
        "MLOps|ML Ops",
        "MLflow",
        "Docker",
        "Kubernetes|K8s",
        "Model monitoring",
        "Model deployment",
        "Kubeflow",
    ],
    "Data engineering": [
        "ETL|extract transform load",
        "ELT",
        "Airflow|Apache Airflow",
        "dbt",
        "Data pipelines|data pipeline",
        "Data warehousing",
        "pandas",
        "NumPy",
        "Polars",
    ],
    "Data visualization": [
        "Tableau",
        "Power BI|PowerBI|Microsoft Power BI",
        "Matplotlib",
        "Seaborn",
        "Looker",
        "Excel|Microsoft Excel",
        "Data visualization",
    ],
    "Software engineering": [
        "Git",
        "CI/CD|continuous integration",
        "REST APIs|REST API",
        "FastAPI",
        "Unit testing",
        "Linux",
        "Agile",
        "Software engineering",
    ],
    "Distributed computing": [
        "Spark|Apache Spark|PySpark",
        "Hadoop|Apache Hadoop",
        "Kafka|Apache Kafka",
        "Dask",
        "Distributed computing",
        "Databricks",
    ],
}
ALIASES = {
    alias.casefold(): entry.split("|")[0]
    for entries in GROUPS.values()
    for entry in entries
    for alias in entry.split("|")
}
CATEGORIES = {
    entry.split("|")[0]: group for group, entries in GROUPS.items() for entry in entries
}


def canonical(text: str) -> str | None:
    return ALIASES.get(" ".join(text.split()).casefold())


def regex_matches(text: str) -> Iterator[tuple[int, int, str]]:
    for match in re.finditer(r"(?<![\w+#])(?:R|C|Go|SQL)(?![\w+#])", text):
        yield match.start(), match.end(), match[0]
    for match in re.finditer(
        r"(?<!\w)(?:C\+\+|C#|CI\s*/\s*CD|A\s*/\s*B testing|scikit[‐‑–-]learn|retrieval[‐‑–-]augmented generation)(?!\w)",
        text,
        re.IGNORECASE,
    ):
        key = canonical(
            re.sub(r"\s*/\s*", "/", match[0].translate(str.maketrans("‐‑–", "---")))
        )
        if key:
            yield match.start(), match.end(), key
