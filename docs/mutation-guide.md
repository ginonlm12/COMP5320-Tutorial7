# Mutation testing guide

A **mutant** is a small deliberate break in `src/service/job_service.py`, for example `>=` becomes `>`, a message becomes `None`, or a call is deleted. The built-in tool makes every mutant, runs all your tests against each one on a temporary copy of the project (your files are never changed), and reports the result. It works on Windows, macOS and Linux.

```bash
uv run python tools/t7.py mutation          # or: make mutation
uv run python tools/t7.py mutation --show 16
```

## Reading the output

```
  #16  line 44   KILLED   `technician.active_jobs >= limit` -> `technician.active_jobs > limit`
  #3   line 26   SURVIVED string 'Only managers can assign jobs' -> None
```

- **KILLED**: a test failed, so your tests noticed the change. Good.
- **SURVIVED**: every test still passed, so your tests did not notice.
- **Mutation score** = killed / total. For example, 17 of 21 is 81.0%.
- Each mutant has a number (`#16`) and the line it changes. Use that number in your `# HAND-WRITTEN` comments.
- `--show 16` prints the change as a diff of `job_service.py`, with the real line numbers.

Every run starts from scratch, so after you add tests just run it again. All your tests must pass first; the tool stops with an error if one fails.

## Labelling survivors

In section 2 of `reports/evaluation.md`, give each surviving mutant exactly one label:

| Label | Meaning |
|---|---|
| `weak assertion` | The line runs but its result is not checked. |
| `missing test` | The behavior is never exercised. |
| `equivalent` | The change cannot alter behavior. Say why in one line. |
| `spec gap` | The specification does not say what should happen. |

Then hand-write a test for each gap and cite the mutant (`# HAND-WRITTEN: kills mutant #16`).
