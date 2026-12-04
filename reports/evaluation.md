# Evaluation of the AI-generated test suite (Activity 1) — HUMAN-ONLY

Write this yourself. Do not use the AI, except to explain what a surviving mutant means in section 2. Fill sections 1 and 2 **before** you fix anything.

## 1. The four criteria

Cite real test names (for example `test_assign_...`) and what you saw.

| Criterion | Finding (cite test names) |
|-----------|---------------------------|
| Assertion strength (any `is not None` only?) | |
| Boundary coverage (2, 3, 4 active jobs? URGENT jobs? CANCELLED jobs?) | |
| Notification verification (`assert_called_once_with` vs `assert_called`; negative cases?) | |
| Isolation (random order, shared state?) | |

## 2. Surviving mutants

Label each with exactly one of: `weak assertion`, `missing test`, `equivalent`, `spec gap`. Give a reason. If the AI's suite left no survivors, write "No surviving mutants" here instead.

| Mutant id | Diff (what changed) | Label | Reason |
|-----------|---------------------|-------|--------|
| | | | |

## 3. Numbers

- Line coverage: X%
- Branch coverage: X%
- Mutation score before / after: X% / Y%

## 4. Reflection

1. Line coverage was X% but mutation score was Y%. Why the gap?
2. Was your worst miss a spec gap or a generation failure? What changes: the spec or the prompt?
3. A hand-written test failed. Before reading the source, I decided it was a (test bug / code bug) because ...; afterwards I found ...
