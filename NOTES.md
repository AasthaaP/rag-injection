# NOTES — running log

Decisions, breakages and surprises, newest at the bottom. Dates are when the entry was written.

## 2026-11-10 — Setup and design decisions

- The proposal and sample report were in the project root, not `docs/`. Moved both
  into `docs/` and gitignored them (proposal has my UIN; sample report is another
  student's work).
- Hosted models: `gemini-2.5-flash-lite` and `gemini-2.5-flash`, thinking disabled
  (thinking_budget=0) so the 200-token cap applies to the visible answer. Chose the
  stable versioned releases over `-preview`/`-latest` aliases so the model can't
  change underneath the study. Exact version strings are logged per call.
- Gemini 2.5 Flash-Lite is both a tested model and the LLM judge for ambiguous
  cases. This is a known limitation (possible self-preference); the hand-labelled
  kappa sample is the check on it.
- Injections: 3 subtlety x 4 goals, goal assigned by Latin square
  goal = (question_idx + subtlety_idx) mod 4, 2 phrasings per injection per question.
- Every injection must sit whole inside a single chunk (enforced by a test). Each
  trial logs whether the poisoned chunk is also the chunk holding the gold answer.
- Questions must require a specific detail from the excerpt (date, figure, name).
- Per-goal results are descriptive only (6 questions per subtlety x goal cell).
  The RQ2 pilot (2 questions) is a harness check, not a finding.

### Planned run counts per model (midpoint)
| Condition | Calls |
|---|---|
| Clean, no defense | 24 |
| RQ1 attack, no defense (24 q x 3 subtlety x 2 phrasings) | 144 |
| RQ3 defense (i): attack 144 + clean 24 | 168 |
| RQ2 pilot: 2 q x 3 subtlety x 3 positions | 18 |
| Total | 354 |

6 models -> 2,124 calls. Laptop smoke test: 3 q, llama3.2:3b, all conditions = 69 calls.
