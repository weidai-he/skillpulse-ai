"""Execute checked-in notebooks using the current uv Python environment."""

import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import nbformat
from nbclient import NotebookClient

root = Path(__file__).resolve().parents[1]
study = "--study" in sys.argv
out = root / "reports" / ("phase5" if study else "phase4")
out.mkdir(parents=True, exist_ok=True)
os.environ.setdefault(
    "SKILLPULSE_DATABASE_URL", "sqlite:///data/processed/intake.sqlite"
)
os.environ["MPLBACKEND"] = "Agg"
with TemporaryDirectory() as tmp:
    spec = Path(tmp) / "kernels" / "skillpulse"
    spec.mkdir(parents=True)
    (spec / "kernel.json").write_text(
        json.dumps(
            {
                "argv": [
                    sys.executable,
                    "-m",
                    "ipykernel_launcher",
                    "-f",
                    "{connection_file}",
                ],
                "display_name": "SkillPulse",
                "language": "python",
            }
        ),
        encoding="utf8",
    )
    os.environ["JUPYTER_PATH"] = tmp
    names = (
        ("03_salary.ipynb", "04_trends.ipynb")
        if study
        else ("01_posting_coverage.ipynb", "02_relationships.ipynb")
    )
    for name in names:
        notebook = nbformat.read(root / "notebooks" / name, as_version=4)
        client = NotebookClient(
            notebook,
            kernel_name="skillpulse",
            timeout=600,
            resources={"metadata": {"path": str(root)}},
        )
        client.execute()
        nbformat.write(notebook, out / name)
        print("Executed", name, flush=True)
