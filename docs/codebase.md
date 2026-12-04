# Codebase overview

## Repository structure

```text
COMP5320-Tutorial7/
├── README.md
├── pyproject.toml
├── Makefile                      # make verify | make mutation | make pack
├── AI_LOG.md                     # YOU fill this in (template inside)
├── docs/                         # rules, cheat sheet, codebase overview, mutation guide
├── src/
│   ├── domain/                   # models.py, errors.py
│   ├── repository/               # memory.py (fake), sqlite.py (real database)
│   ├── service/job_service.py    # AssignJobService
│   └── notification/notifier.py  # ConsoleNotifier
├── tests/
│   ├── conftest.py               # manager/staff callers, repo_factory
│   └── test_hand_written.py      # worked example + 4 TODOs for you
├── reports/                      # templates: evaluation.md, impact_analysis.md
└── tools/t7.py                   # packs your work into submission.json
```

`uv run pytest` runs `tests/`. The four unfinished tests in `test_hand_written.py` are **skipped** (not failing) until you complete them, so mutation testing can run on the starter (it needs every test to pass).

## Files you will read

| File | What it is |
|---|---|
| `src/service/job_service.py` | **The code you are testing.** `AssignJobService.assign(job_id, technician_id, caller)` holds the business rules. |
| `src/repository/memory.py` | A *fake* repository that keeps jobs and technicians in Python dictionaries. Used for quick unit tests. |
| `src/repository/sqlite.py` | The *real* repository: stores jobs and technicians in an SQLite database file. This is what production uses. |
| `src/domain/models.py`, `src/domain/errors.py` | Data classes (`Job`, `Technician`, `Caller`) and the errors the service raises: `ForbiddenError` (403), `NotFoundError` (404), `ConflictError` (409). |
| `src/notification/notifier.py` | `ConsoleNotifier`, which "sends" a message to a technician by printing it. |
| `tests/conftest.py` | The `manager` and `staff` callers, and `repo_factory`, which opens a **new connection** to the same database file on each call. |
| `tests/test_hand_written.py` | Your starter: one worked example and four TODOs. |
