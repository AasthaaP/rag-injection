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
