# Command cheat sheet

Run every command from the repository root (`COMP5320-Tutorial7/`).

| Command | What it does |
|---|---|
| `uv sync` | Creates `.venv` and installs the tools (once). |
| `uv run pytest -q` | Runs all tests in `tests/`. |
| `uv run pytest -p randomly -q` | Same, in random order. Run it 3 times; a test that secretly depends on another fails. |
| `uv run pytest --cov=src/service --cov-branch --cov-report=term-missing --cov-fail-under=90` | Coverage of the service. `Miss` and `Missing` show the lines and branches that never ran. |
| `uv run mutmut run` | First mutation run (Activity 1, Step 1). |
| `uv run python tools/t7.py mutation` (or `make mutation`) | **Clean** mutation run: killed, survived, total, the **mutation score**, and the surviving mutants. Use it every time you add tests. |
| `uv run mutmut show "<full mutant name>"` | Shows what a mutant changed. |
| `uv run python tools/t7.py init` | Saves the starting code as your baseline (once, at the start). |
| `uv run python tools/t7.py diff` | Shows what you changed in `src/` since `init`. |
| `make verify` | Runs the tests and the coverage gate together. |
| `uv run python tools/t7.py pack` (or `make pack`) | Builds `submission.json` (runs mutation too). `pack --fast` skips mutation; `watch` re-packs on every file change. |
