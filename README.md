# Tutorial 7: The AI-Assisted SDLC

Use an AI agent to generate and evaluate a test suite, use it to catch a real bug, and evolve the design when a requirement changes. 

**Individual.** You treat AI like an inexperienced junior engineer who assists but doesn't make the decisions.

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and use Python 3.14 or later. Open a terminal at the repository root (`COMP5320-Tutorial7/`). Run all commands from that folder:

```bash
uv sync
uv run pytest --version
uv run python tools/t7.py init      # snapshot the starter BEFORE you change anything
```

`init` saves the starting `src/` as your baseline. Run it **once, before fixing any bug**; the grader needs the original code to check that your new tests fail first.

Repository structure:

```text
COMP5320-Tutorial7/
├── README.md
├── pyproject.toml
├── Makefile                      # make verify | make mutation | make pack
├── AI_LOG.md                     # YOU fill this in (template inside)
├── src/
│   ├── domain/                   # models.py, errors.py
│   ├── repository/               # memory.py (fake), sqlite.py (real database)
│   ├── service/job_service.py    # AssignJobService
│   └── notification/notifier.py  # ConsoleNotifier
├── tests/
│   ├── conftest.py               # manager/staff callers, repo_factory (new DB connection each call)
│   └── test_hand_written.py      # worked example + 4 TODOs for you
├── reports/                      # templates: evaluation.md, impact_analysis.md
└── tools/t7.py                   # packs your work into submission.json
```

`uv run pytest` runs `tests/`. The starter has **four unfinished tests that are skipped with TODO messages** until you complete them (they are skipped, not failing, so that `mutmut` can run on the starter).

## Command cheat sheet

Run everything from the repository root (`COMP5320-Tutorial7/`).

| Command | What it does |
|---|---|
| `uv sync` | Creates `.venv` and installs the tools (once). |
| `uv run pytest -q` | Runs all tests in `tests/`. |
| `uv run pytest -p randomly -q` | Same, in a random order (run it 3 times; a test that secretly depends on another fails). |
| `uv run pytest --cov=src/service --cov-branch --cov-report=term-missing --cov-fail-under=90` | Coverage of the service. `Miss` and `Missing` show the lines and branches that never ran. |
| `uv run mutmut run` | First mutation run (see Activity 1, Step 1). |
| `uv run python tools/t7.py mutation` (or `make mutation`) | **Clean** mutation run: prints killed, survived, total and the **mutation score**, and lists the surviving mutants. Use this every time you add tests. |
| `uv run mutmut show "<full mutant name>"` | Shows what a mutant changed. |
| `uv run python tools/t7.py init` | Saves the starting code as your baseline (once, at the start). |
| `uv run python tools/t7.py diff` | Shows what you changed in `src/` since `init`. |
| `make verify` | Runs the tests and the coverage gate together. |
| `uv run python tools/t7.py pack` (or `make pack`) | Builds `submission.json` (runs mutation too). `pack --fast` skips mutation; `watch` re-packs on every file change. |

## Rules

1. **Be honest about AI use.** 'AI_LOG.md' must honestly record every AI interaction, including mistakes and rejected suggestions. Always log before acting. Never leave out or add interactions afterward, or take credit for work done by AI (or vice versa). Fabricated logs will be heavily penalized.
2. **Human-only work: the AI must NOT do it for you.** Items marked **HUMAN-ONLY** are the parts the original Tutorial 7 asks you to do yourself: judging the AI's test suite, hand-writing the tests that are missing, and answering the reflection questions. Do not ask the AI to write, draft, complete, rewrite or "improve" them, and do not paste AI output into them. Everywhere else you **direct** the AI and **review** what it produces.
3. **No blind accept.** Read every diff. If you cannot explain a change in one sentence, revert it. Write the explanation in the log (Reason and Verification columns).
4. **Never edit a test just to make it pass.** If you change one, write why in the log.
5. **Gates:** a step ends only when its gate passes. If the gate fails, fix the problem before you move on.

## Who does what: you or your AI agent

Every activity has work the AI is allowed to do and work that only you may do (**HUMAN-ONLY**). The AI is fast but unreliable, so the parts that need judgment are yours. Each step below says clearly which kind it is.

| | AI may do | HUMAN-ONLY (AI must not do) |
|---|---|---|
| Activity 1 | Generate `tests/test_job_service.py`; explain what each uncovered line or surviving mutant means | The 4-criteria evaluation (`reports/evaluation.md`), the tests that are missing, the tests for the coverage and mutation gaps (at least 4 hand-written tests), the reflection answers |
| Activity 2 | The integration tests, the diagnosis and fix, the impact analysis, the Strategy code and its tests | Nothing to write. You **review** the fix and the design against the checklists and check the AI's impact analysis |

**Marking your own tests.** Add this comment directly above each test you write yourself: `# HAND-WRITTEN: <the bug, mutant or rule being tested>` (e.g. `# HAND-WRITTEN: kills mutant #17`). Tests without this comment won't count. Don't use it for AI-generated tests. You write at least **4** tests yourself, all in Activity 1.

## The system you are working on: the Field Repair Tracker

**The story.** A repair company sends technicians to fix equipment at customers' sites. A **manager** creates repair **jobs** and assigns each job to a **technician**. When a job is assigned, the technician is sent a notification. You have joined the team that maintains this assignment feature. It already works in the happy case, but nobody has tested it properly.

**The code.** Everything is in `src/`. You will read most of these files during the tutorial:

| File | What it is |
|---|---|
| `src/service/job_service.py` | **The code you are testing.** `AssignJobService.assign(job_id, technician_id, caller)` holds the business rules below. |
| `src/repository/memory.py` | A *fake* repository that keeps jobs and technicians in Python dictionaries. Used for quick unit tests. |
| `src/repository/sqlite.py` | The *real* repository: stores jobs and technicians in an SQLite database file. This is what production uses. |
| `src/domain/models.py`, `src/domain/errors.py` | Plain data classes (`Job`, `Technician`, `Caller`) and the errors the service raises (`ForbiddenError` is 403, `NotFoundError` is 404, `ConflictError` is 409). |
| `src/notification/notifier.py` | `ConsoleNotifier`, which "sends" a message to a technician (by printing). |
| `tests/conftest.py` | Shared test helpers include 'manager' and 'staff' callers, along with repo_factory, which creates a new connection to the same database file each time it's called.. |
| `tests/test_hand_written.py` | Your starter: one worked example and four TODOs you complete yourself. |

**The rules.** `AssignJobService.assign(job_id, technician_id, caller)` must behave like this:

| Rule | Result |
| --- | --- |
| Caller is not a manager | 403 |
| Job does not exist | 404 |
| Technician does not exist | 409 |
| Technician is not available | 409 |
| Job already assigned | 409 |
| Technician already has 3 active jobs | 409 |
| Success | Save the assignment, then notify the technician exactly once |


---

## Activity 1: AI for Testing

**Where you are.** The assignment code in `src/service/job_service.py` is finished, but nobody has written a proper test suite for it. Writing a full suite by hand is slow, so you will let the AI draft one, and then judge how good it really is. The key idea of this activity: **a suite can look complete and still miss real mistakes**. You will find the gaps (with coverage and mutation testing) and fill them yourself with hand-written tests.

**Files you will care about**
- `src/service/job_service.py`: the code under test. Read it first.
- `tests/test_job_service.py`: does not exist yet. The AI will create it in Step 1.
- `tests/test_hand_written.py`: your starter with four TODOs; you will complete these in Step 2.
- `reports/evaluation.md`: the template where you write your findings.

### Step 1: Generate the test suite and start mutation testing

**What happens in this step.** You give the AI a prompt and it writes `tests/test_job_service.py` using mocks only (no real database). Then you start `mutmut` so it works in the background while you move on.

Give the AI this prompt. You are free to adapt it but keep the requirements:

> Read `src/service/job_service.py` and the repository classes. Write `tests/test_job_service.py` with pytest. Use fixtures for a mock repository, mock notifier, sample job and sample technician; use `unittest.mock.MagicMock`, no real database. Cover: success; 403; 404; 409 (technician missing, unavailable, job already assigned, 3 active jobs). `notifier.send` must be called exactly once on success and never on failure. Use descriptive test names.

Check that the file runs: `uv run pytest tests/test_job_service.py -q`. Then open a **second terminal** and start mutation testing (on this small project it usually takes under a minute, but keep working while it runs):

```bash
uv run mutmut run
```

Log this interaction in `AI_LOG.md`.

**Gate:** `uv run pytest -p randomly -q` passes on 3 reruns. (`pytest-randomly` shuffles test order each run, so a test that secretly depends on another fails here.)

### Step 2: Evaluate the output and add the missing tests (HUMAN-ONLY)

**What happens in this step.** The AI's suite is green, but is it good? Open `reports/evaluation.md` and fill **section 1 before you fix anything**. Judge the suite on four things, citing real test names:

| Criterion | What to look for |
|---|---|
| Assertion strength | A test that only checks `result is not None` passes even if the job got the wrong status. Look for weak checks. |
| Boundaries | The rule is "a technician with 3 active jobs is rejected". Are there tests with 2, 3 and 4 jobs? |
| Notification checks | Does it use `assert_called_once_with(7, "Job 10 assigned")` or the weak `assert_called()`? Is there any test that proves `send` was **not** called on failure? |
| Isolation | Do the tests still pass when the order is shuffled? |

Then add any error condition or check that is missing **by hand, without asking the AI**. A good place to start is the four TODOs in `tests/test_hand_written.py` (each TODO explains what to prove). Mark each test with `# HAND-WRITTEN: ...` as described above.

**Gate:** `reports/evaluation.md` section 1 is complete, and your hand-written tests pass.

### Step 3: Coverage and mutation analysis, then hand-write the gap tests (HUMAN-ONLY: the tests)

**What happens in this step.** By now `mutmut` has finished. Its surviving mutants are the exact changes your tests failed to notice. Coverage tells you which lines never ran.

```bash
uv run python tools/t7.py mutation                 # killed / survived / total, the mutation score, and the survivors' names
uv run mutmut show "<full name of a survivor>"     # see what the change was (copy the full name from the list)
uv run pytest --cov=src/service --cov-branch --cov-report=term-missing --cov-fail-under=90
```

**How to read the mutation output.** Each mutant is a small deliberate breakage of `job_service.py`. In the progress line, 🎉 means *killed* (a test failed, which is good) and 🙁 means *survived* (every test still passed, so your tests did not notice). The **mutation score** is killed divided by total, for example 24 of 30 is 80%. A mutant's name ends with a number (`...assign__mutmut_17` is mutant **#17**); use that number in your test comments. `mutmut show` needs the **full name**, not just the number.

**Important: re-run with the clean command.** `mutmut` remembers earlier results and does **not** re-test old mutants when only your tests changed. After you add tests, always run `uv run python tools/t7.py mutation` (or `make mutation`), which deletes its cache first. If you use plain `uv run mutmut run` you will keep seeing the old score.

You may ask the AI to **explain** what each uncovered line or surviving mutant means. Then label each surviving mutant in `reports/evaluation.md` section 2 with exactly one of: `weak assertion` (the line runs but its result is not checked), `missing test` (that behavior is never exercised), `equivalent` (the change cannot alter behavior; explain why in one line), or `spec gap` (the specification does not say what should happen). Then **you hand-write** a test for each gap, and cite the mutant in a comment (`# HAND-WRITTEN: kills mutant #17`). Do not ask the AI to write these tests.

Finally answer the three reflection questions in section 4 of `reports/evaluation.md`.

**Gate:** mutation score **at least 80%**, branch coverage **at least 90%**, and at least 2 of the killed mutants were killed by your hand-written tests.

---

## Activity 2: AI for Maintenance

**Where you are.** Your Activity 1 suite is green. But it only used mocks, and a mock never "forgets" to save data, so it cannot catch bugs in the real database code. Now a **bug report** arrives from production, and right after it a **change request** from the product team. In this activity the AI does the work and you act as the reviewer who decides whether the work is good.

> **Bug report:** `POST /jobs/{id}/assign` returns 200 and `"assigned"`, but the database still shows UNASSIGNED.

> **Change request:** each technician must be able to choose how they are notified, `PUSH` or `EMAIL`, through a new `notification_preference` field. Next sprint they also want `SMS`.

**Files you will care about**
- `tests/test_job_service.py`: the AI's mock suite from Activity 1.
- `tests/conftest.py`: `repo_factory()` opens a **new connection** to the same database file on each call. A connection is one open session with the database, and changes made on one connection are visible to the others only after a `commit`. This is how you simulate "a different part of the system reading the data".
- `src/repository/sqlite.py`: the real repository that saves and loads data.
- `src/service/job_service.py`: the service that decides when to save and when to notify.
- `src/notification/notifier.py`: today's single notifier.
- `reports/impact_analysis.md`: where you record the impact analysis.
- New files the AI will create: `tests/test_job_service_integration.py`; `src/notification/strategy.py`, `push.py`, `email.py`, `registry.py`, `factory.py`; `tests/test_ocp.py`.

### Step 1: Diagnose and fix the bug

**What happens in this step.** You will watch a green suite catch nothing, then catch a real bug once it touches a real database.

1. Run `uv run pytest tests/test_job_service.py`: it is green.
2. Ask the AI to write `tests/test_job_service_integration.py` that repeats the same cases against `SqliteJobRepository` (use the `repo_factory` fixture), mocking only the notifier, and that checks the **database state**, not only the returned object. Run it: the success case now fails. The AI's suite has caught a real bug.
3. Give the AI the bug report and ask it to read the service and the repository, identify the root cause (the service, the repository or the domain model?) and show a **minimal fix**.

**You review the fix** against this checklist and record your findings in `AI_LOG.md`:
- The root cause is found in the repository's persistence call.
- The change is limited to `update_assignee` and its test. (Run `uv run python tools/t7.py diff` to see exactly what changed since `init`.)
- The success test checks the status **in the database**, read through a **fresh connection** (call `repo_factory()` again), not only the returned object. If it reuses the same connection it can still see uncommitted data and may pass wrongly.
- All the existing tests still pass.

**The lesson.** Tests that mock the repository can pass while the real persistence is broken. Only a test against a real database catches this class of bug.

**Gate:** the integration test passes after the fix and the checklist is done.

### Step 2: Impact analysis before any code

**What happens in this step.** Before changing anything for the new requirement, think about what it will touch. Ask the AI for **analysis only, no code**: which classes and methods must change, which tests need updating, the risk of an `if notification_preference == PUSH` inside `assign`, and a design pattern that removes the risk.

The quick way, an `if` inside `assign`, is a trap: every new channel means editing `assign` again and risking the rules you just fixed. That breaks the **Open/Closed Principle** (code should be open to extension but closed to modification). The fix is the **Strategy pattern**: each channel is a small class with the same `send(recipient, message)` method, and the service just calls `send` on whichever one it is given.

Paste the analysis into `reports/impact_analysis.md` section 1. **You check** whether it names the Open/Closed Principle and Strategy. If it does not, ask: "Which SOLID principle does this `if` violate?" and note the answer in section 2. If you spot anything it missed (stored data, existing records without a preference, an unknown value), add it; this part is optional.

**Gate:** `reports/impact_analysis.md` has the AI's analysis and your check in section 2.

### Step 3: Apply the Strategy pattern and review it

**What happens in this step.** The AI writes the classes and their tests; you keep the public signature of `assign` unchanged and review the result. Ask it to create:

- `src/notification/strategy.py`: abstract `NotificationStrategy` with `send(recipient, message)`.
- `src/notification/push.py` and `src/notification/email.py`: `PushNotificationStrategy` and `EmailNotificationStrategy`.
- `src/notification/registry.py`: each strategy registers itself with `@register("push")`, `@register("email")`.
- `src/notification/factory.py`: `get_notification_strategy(preference)` builds from the registry with **no** `if`/`elif` on channel names.
- `Technician` gets a `notification_preference` field (default `"push"`), stored in a new column of the `technicians` table with the same default so existing rows keep working.
- `AssignJobService` receives a `NotificationStrategy` from outside (dependency injection), with no `if` on the channel inside `assign`. The code that builds the service chooses the channel with `get_notification_strategy(technician.notification_preference)` and passes it in; `assign` never reads the preference.
- Tests: the existing fixture replaced by `MagicMock(spec=NotificationStrategy)`, tests for both concrete strategies, and `tests/test_ocp.py`, which defines a `SmsNotificationStrategy` **inside the test file**, registers it, and checks that the factory returns it for `"sms"` without any existing file changing (and the test should clean up after itself so the new channel does not leak into other tests).

If the AI puts the choice of channel inside `assign`, tell it to move that logic into the factory.

**You review** the result against this checklist and record your findings in `AI_LOG.md`:
- **OCP:** adding an SMS strategy needs only a new file.
- **DIP:** the service imports the abstraction, not a concrete class.
- **Selection location:** the preference logic lives in `factory.py`, not in `assign`.
- **Fixture:** the spec-restricted mock catches calls to methods that do not exist.
- **No regression:** all earlier tests still pass, and new tests cover both concrete strategies.

**Gate:** all tests pass, including `tests/test_ocp.py`.

---

## Submission

Submit exactly **two files**:

1. `submission.json`, generated by `uv run python tools/t7.py pack`.
2. `AI_LOG.md`.

**Before you submit**
1. Finish `AI_LOG.md`: replace the example row with your own rows and fill in the summary table at the end.
2. Run `uv run python tools/t7.py pack` right before submitting (use `pack --fast` while you work to skip the mutation run, or `watch` to re-pack automatically). Read the **warnings** it prints, for example fewer than 4 `HAND-WRITTEN` tests or a missing baseline.
3. Do not delete the `.t7/` folder (it holds your baseline) and do not edit `submission.json` by hand.
4. `pack` adds a hidden line at the very end of `AI_LOG.md` (a hash, invisible when the file is rendered). Ignore it and do not delete it. If you edit `AI_LOG.md` after packing, simply run `pack` again.

Your reports (`reports/*.md`), tests and source are packed into `submission.json` automatically. Keep these file names exactly: `test_job_service_integration.py`, `test_ocp.py`, `reports/evaluation.md`, `reports/impact_analysis.md`. The surviving-mutant table in `evaluation.md` uses the template's format, and the summary table at the end of `AI_LOG.md` keeps the template's `N / M` format.

## Grading (100 points)

| Area | Points |
|---|---|
| Activity 1: test quality (evaluation, mutation ≥ 80%, branch ≥ 90%, labelled survivors, reflection) | 40 |
| Activity 2: maintenance (bug caught and fixed minimally, impact analysis, Strategy with no channel `if`, SMS-in-test) | 35 |
| 4 hand-written tests from Activity 1, each tied to a gap or mutant | 10 |
| AI log and reflections (complete, honest, includes AI failures) | 15 |

Penalties: -10 for editing a test to hide a failure; -10 for mocking the repository in Activity 2; -10, and those tests do not count, for marking AI-written tests as `HAND-WRITTEN`; -5 per accepted AI output whose log row lacks a written reason and verification (max -15); -15 and possible cancellation for a fabricated or back-filled log.