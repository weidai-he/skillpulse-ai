from importlib import import_module

import pytest


@pytest.mark.parametrize(
    "name",
    [
        "api",
        "core",
        "db",
        "ingestion",
        "processing",
        "analytics",
        "statistics",
        "ml",
        "nlp",
        "ai",
    ],
)
def test_installed_subpackage(name: str) -> None:
    package = import_module(f"skillpulse.{name}")
    assert package.__package__ == f"skillpulse.{name}"
