# Tutorial 7: The AI-Assisted SDLC

Use an AI agent to generate and evaluate a test suite, use it to catch a real bug, and evolve the design when a requirement changes.

**Individual.** Treat your AI agent like an inexperienced junior engineer: it assists, you decide.

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and use Python 3.14 or later. Run all commands from the repository root (`COMP5320-Tutorial7/`):

```bash
uv sync
uv run pytest --version
uv run python tools/t7.py init      # snapshot the starter BEFORE you change anything
```

Run `init` **once, before fixing any bug**. It saves the starting `src/` as your baseline, which the grader needs to check that your new tests fail first.

Reference files in `docs/`:
- [Rules](docs/rules.md): honest AI use, human-only work, no blind accept, gates. **Read first.**
- [Command cheat sheet](docs/command-cheat-sheet.md)
- [Codebase overview](docs/codebase.md): folder structure and what each file does
- [Mutation testing guide](docs/mutation-guide.md): reading results, re-running, labelling survivors

## Who does what

| | AI may do | HUMAN-ONLY |
|---|---|---|
| Activity 1 | Generate `tests/test_job_service.py`. Explain uncovered lines and surviving mutants. | The evaluation (`reports/evaluation.md`), the missing tests, the gap tests, the reflection answers. |
| Activity 2 | The integration tests, the diagnosis and fix, the impact analysis, the Strategy code and its tests. | None. You review the fix and the design against the checklists. |

**Marking your tests.** Put `# HAND-WRITTEN: <bug, mutant or rule>` directly above each test you write (e.g. `# HAND-WRITTEN: kills mutant #17`). Unmarked tests do not count, and AI-written tests must never carry the mark. Write at least **4**, all in Activity 1.

## The system: Field Repair Tracker

A repair company sends technicians to fix equipment at customers' sites. A **manager** creates repair **jobs** and assigns each one to a **technician**, who is then notified. You have joined the team that maintains this feature. It works in the happy case, but nobody has tested it properly.

`AssignJobService.assign(job_id, technician_id, caller)` in `src/service/job_service.py` must behave like this:

| Rule | Result |
|---|---|
| Caller is not a manager | 403 |
| Job does not exist | 404 |
| Technician does not exist | 409 |
| Technician is not available | 409 |
| Job already assigned | 409 |
| Technician already has 3 active jobs | 409 |
| Success | Save the assignment, then notify the technician exactly once |

---

## Activity 1: AI for Testing

`job_service.py` is finished but has no proper tests. Your AI agent drafts a suite, you judge it, then you fill its gaps by hand. A suite can look complete and still miss real mistakes.

### Step 1: Generate the test suite and start mutation testing

Give your AI agent this prompt. You may adapt it, but keep the requirements:

> Read `src/service/job_service.py` and the repository classes. Write `tests/test_job_service.py` with pytest. Use fixtures for a mock repository, mock notifier, sample job and sample technician; use `unittest.mock.MagicMock`, no real database. Cover: success; 403; 404; 409 (technician missing, unavailable, job already assigned, 3 active jobs). `notifier.send` must be called exactly once on success and never on failure. Use descriptive test names.

Check it runs with `uv run pytest tests/test_job_service.py -q`. Then, in a **second terminal**, run `uv run mutmut run` (usually under a minute) and keep working. Log this interaction in `AI_LOG.md`.

**Gate:** `uv run pytest -p randomly -q` passes 3 times in a row. (`pytest-randomly` shuffles the test order, so a test that secretly depends on another fails.)

### Step 2: Evaluate the suite and add the missing tests (HUMAN-ONLY)

The suite is green, but is it good? Fill **section 1 of `reports/evaluation.md` before you fix anything**. Judge the suite on four criteria and cite real test names:

| Criterion | What to look for |
|---|---|
| Assertion strength | A test that only checks `result is not None` passes even if the job got the wrong status. |
| Boundaries | "3 active jobs is rejected." Are 2, 3 and 4 tested? |
| Notification checks | Exact `assert_called_once_with(7, "Job 10 assigned")` or the weak `assert_called()`? Does any test prove `send` was **not** called on failure? |
| Isolation | Do the tests still pass in shuffled order? |

Then hand-write the missing checks **without asking your AI agent**. Start with the four TODOs in `tests/test_hand_written.py`; each says what to prove.

**Gate:** section 1 is complete and your hand-written tests pass.

### Step 3: Coverage and mutation analysis (HUMAN-ONLY: the tests)

By now `mutmut` has finished. Each surviving mutant is a change your tests did not notice; coverage shows which lines never ran.

```bash
uv run python tools/t7.py mutation                 # killed / survived / total, score, survivors
uv run mutmut show "<full name of a survivor>"     # what the change was
uv run pytest --cov=src/service --cov-branch --cov-report=term-missing --cov-fail-under=90
```

See the [mutation testing guide](docs/mutation-guide.md) for how to read the output. After adding tests, always re-run with `t7.py mutation`, not plain `mutmut run`.

You may ask your AI agent to **explain** an uncovered line or a surviving mutant. Then label each survivor in section 2 of `reports/evaluation.md` and **hand-write** a test for each gap, citing the mutant. Finally, answer the three reflection questions in section 4.

**Gate:** mutation score at least **80%**, branch coverage at least **90%**, and at least 2 killed mutants killed by your hand-written tests.

---

## Activity 2: AI for Maintenance

Your suite is green, but it only uses mocks, and a mock never "forgets" to save data. Two requests arrive. Your AI agent does the work; you review it.

> **Bug report:** `POST /jobs/{id}/assign` returns 200 and `"assigned"`, but the database still shows UNASSIGNED.

> **Change request:** each technician must be able to choose how they are notified, `PUSH` or `EMAIL`, through a new `notification_preference` field. Next sprint they also want `SMS`.

### Step 1: Diagnose and fix the bug

1. Run `uv run pytest tests/test_job_service.py`. It is green.
2. Ask your AI agent to write `tests/test_job_service_integration.py`. It repeats the same cases against `SqliteJobRepository` (via `repo_factory`), mocks only the notifier, and checks the **database state**, not just the returned object. Run it: the success case fails.
3. Give your AI agent the bug report. Ask for the root cause (service, repository or domain model?) and a **minimal fix**.

`repo_factory()` opens a **new connection** to the same database file on each call. Changes on one connection are visible to others only after a `commit`, so a fresh connection shows what another part of the system would read.

**You review the fix** and record your findings in `AI_LOG.md`:
- The root cause is in the repository's persistence call.
- The change is limited to `update_assignee` and its test (check with `uv run python tools/t7.py diff`).
- The success test reads the status through a **fresh connection** (call `repo_factory()` again). The same connection can see uncommitted data and pass wrongly.
- All existing tests still pass.

Tests that mock the repository can pass while persistence is broken. Only a test against a real database catches this kind of bug.

**Gate:** the integration test passes after the fix and the checklist is done.

### Step 2: Impact analysis before any code

Ask your AI agent for **analysis only, no code**: which classes and methods change, which tests need updating, the risk of an `if notification_preference == PUSH` inside `assign`, and a pattern that removes that risk.

That `if` is a trap: every new channel means editing `assign` again and risking the rules you just fixed. It breaks the **Open/Closed Principle** (open to extension, closed to modification). The **Strategy pattern** fixes it: one small class per channel, all with the same `send(recipient, message)`, and the service calls `send` on whichever it is given.

Paste the analysis into section 1 of `reports/impact_analysis.md`. **You check** that it names the Open/Closed Principle and Strategy. If not, ask "Which SOLID principle does this `if` violate?" and note the answer in section 2. Add anything it missed (stored data, existing records without a preference, an unknown value); this is optional.

**Gate:** `reports/impact_analysis.md` has your AI agent's analysis and your check in section 2.

### Step 3: Apply the Strategy pattern and review it

The public signature of `assign` stays unchanged. Ask your AI agent to create:

- `src/notification/strategy.py`: abstract `NotificationStrategy` with `send(recipient, message)`.
- `src/notification/push.py` and `email.py`: `PushNotificationStrategy` and `EmailNotificationStrategy`.
- `src/notification/registry.py`: each strategy registers itself with `@register("push")`, `@register("email")`.
- `src/notification/factory.py`: `get_notification_strategy(preference)` builds from the registry, with **no** `if`/`elif` on channel names.
- `Technician.notification_preference` (default `"push"`), stored in a new `technicians` column with the same default so existing rows keep working.
- `AssignJobService` receives a `NotificationStrategy` from outside (dependency injection) and has no `if` on the channel. The code that builds the service picks the channel with `get_notification_strategy(technician.notification_preference)`; `assign` never reads the preference.
- Tests: replace the existing fixture with `MagicMock(spec=NotificationStrategy)`; test both strategies; add `tests/test_ocp.py`, which defines a `SmsNotificationStrategy` **inside the test file**, registers it, and checks that the factory returns it for `"sms"` with no existing file changed. The test must clean up after itself so the new channel does not leak into other tests.

If your AI agent puts the channel choice inside `assign`, tell it to move that logic into the factory.

**You review** the result and record your findings in `AI_LOG.md`:
- **OCP:** adding an SMS strategy needs only a new file.
- **DIP:** the service imports the abstraction, not a concrete class.
- **Selection location:** the preference logic is in `factory.py`, not in `assign`.
- **Fixture:** the spec-restricted mock catches calls to methods that do not exist.
- **No regression:** earlier tests still pass, and new tests cover both strategies.

**Gate:** all tests pass, including `tests/test_ocp.py`.

---

## Submission

Submit exactly **two files**: `submission.json` (from `uv run python tools/t7.py pack`) and `AI_LOG.md`.

Before you submit:
1. Finish `AI_LOG.md`: replace the example row with your own and fill in the summary table at the end.
2. Run `pack` right before submitting (`pack --fast` skips mutation while you work; `watch` re-packs on every change). Read its **warnings**, for example fewer than 4 `HAND-WRITTEN` tests or a missing baseline.
3. Do not delete `.t7/` (your baseline) and do not edit `submission.json` by hand.
4. `pack` adds a hidden hash line at the end of `AI_LOG.md`. Do not delete it. If you edit the log after packing, run `pack` again.

Your reports, tests and source are packed automatically. Keep these file names exactly: `test_job_service_integration.py`, `test_ocp.py`, `reports/evaluation.md`, `reports/impact_analysis.md`. Keep the template's surviving-mutant table format in `evaluation.md` and the `N / M` format in the `AI_LOG.md` summary table.

## Grading (100 points)

| Area | Points |
|---|---|
| Activity 1: test quality (evaluation, mutation ≥ 80%, branch ≥ 90%, labelled survivors, reflection) | 40 |
| Activity 2: maintenance (bug caught and fixed minimally, impact analysis, Strategy with no channel `if`, SMS-in-test) | 35 |
| 4 hand-written tests from Activity 1, each tied to a gap or mutant | 10 |
| AI log and reflections (complete, honest, includes AI failures) | 15 |

Penalties: -10 for editing a test to hide a failure; -10 for mocking the repository in Activity 2; -10, and those tests do not count, for marking AI-written tests as `HAND-WRITTEN`; -5 per accepted AI output whose log row lacks a written reason and verification (max -15); -15 and possible cancellation for a fabricated or back-filled log.
