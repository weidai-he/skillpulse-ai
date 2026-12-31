# 0001. Start with one Python project

Accepted in Phase 0.

The planned API, batch jobs and research tasks share posting definitions.
Independent releases would require coordinating those definitions across packages.

Use one Python 3.12 distribution, `skillpulse-ai`, with the import package
`skillpulse` under `src/`. uv manages the virtual environment and lockfile.
The source layout lets tests exercise imports through the installed distribution.
Keep pytest, Ruff and mypy in the development group. Use standard-library
settings until a feature needs additional validation or secret handling.

A single lockfile simplifies reproducibility but future ML libraries may constrain
other dependencies. Introduce optional groups when features need them. Revisit
a uv workspace when components require independent packaging or release cycles.
