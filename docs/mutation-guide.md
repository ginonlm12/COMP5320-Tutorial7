# Mutation testing guide

A **mutant** is a small deliberate break in `src/service/job_service.py`. `mutmut` makes many of them and runs your tests against each one.

## Reading the output

- 🎉 **killed**: a test failed, so your tests noticed the change. Good.
- 🙁 **survived**: every test still passed, so your tests did not notice.
- **Mutation score** = killed / total. For example, 24 of 30 is 80%.
- A mutant's name ends with its number: `...assign__mutmut_17` is mutant **#17**. Use this number in your `# HAND-WRITTEN` comments.
- `uv run mutmut show "<full mutant name>"` shows the change. It needs the **full name**, not just the number.

## Re-running

`mutmut` does not re-test old mutants when only your tests changed, so plain `uv run mutmut run` keeps showing the old score. After adding tests, run:

```bash
uv run python tools/t7.py mutation      # or: make mutation
```

It clears the cache first, then prints killed, survived, total, the score and the survivors.

## Labelling survivors

In section 2 of `reports/evaluation.md`, give each surviving mutant exactly one label:

| Label | Meaning |
|---|---|
| `weak assertion` | The line runs but its result is not checked. |
| `missing test` | The behavior is never exercised. |
| `equivalent` | The change cannot alter behavior. Say why in one line. |
| `spec gap` | The specification does not say what should happen. |

Then hand-write a test for each gap and cite the mutant (`# HAND-WRITTEN: kills mutant #17`).
