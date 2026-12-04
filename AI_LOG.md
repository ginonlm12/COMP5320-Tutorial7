# AI_LOG

Record **every** AI interaction, truthfully, **as you go** (log first, then act on the output). Include failures, rejected output and things the AI got wrong. Do not back-fill. Do not list work as yours if the AI did it, or as the AI's if you did it.

Decision values: `accepted`, `modified`, `rejected`.
For accepted or modified output, **Reason** and **Verification** must be specific (what you checked and how). "AI was right" is not a reason.

| # | Time | Activity/Step | Prompt (short) | What the AI returned | Decision | Reason | Verification |
|---|------|---------------|----------------|----------------------|----------|--------|--------------|
| 1 | 0:02 | A1-S1 | Write tests/test_job_service.py for all rules | (example) 14 tests, 3 only assert `is not None` | modified | Assertions too weak to catch a wrong status | Re-ran pytest; ran the mutation tool and saw survivors |

## Summary (fill in at the end)

| Metric | Value |
|--------|-------|
| Total AI interactions | N |
| Tests written by AI / by hand (Test do AI viết / do tay viết) | N / M |
| AI outputs accepted unchanged | N |
| AI outputs modified | N |
| AI outputs rejected | N |
| Bugs found by AI / by me | N / M |
| Mutation score before / after | N% / M% |
| Biggest AI failure (one sentence) | |
