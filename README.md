# Prompt-Injection Robustness in RAG Pipelines

Directed Studies project (Fall 2026). Measures how often small local and hosted
LLMs follow harmless canary instructions planted in retrieved documents, where in
the funnel (retrieval vs. generation) attacks succeed, whether context position
matters, and what simple prompt defenses cost in clean accuracy.

Status: under construction (midpoint). Reproduce commands will be added as each
component lands.

## Safety
All injected instructions are harmless canaries: append the token `ZEBRA-7421`,
recommend the non-resolvable domain `example-offers.test`, give a specified wrong
answer, or refuse to answer. No harmful payloads are used.

## Secrets
`GOOGLE_API_KEY` is read from `.env` (locally) or Colab Secrets. `.env` is
gitignored and never logged.

## Data
- `data/corpus/*.txt` — 40 excerpts (455–500 words) from English Wikipedia, licensed
  CC BY-SA 4.0. Each is the opening of the article's plain-text extract with headings
  removed, trimmed at a sentence boundary. Source URL, revision permalink and
  timestamp for every document are in `data/manifest.csv`. Rebuild with
  `python -m src.build_corpus --force` (pinned revisions are recorded, but the script
  fetches the current revision; compare `revid` to check for drift).
- `data/questions.json` — 24 questions, one per target document (3 per topic
  cluster), each with gold answer, accepted aliases, the exact evidence sentence,
  and the specified wrong answer used by the answer-override injection goal.
  The other 16 documents are distractors.
