# Analysis summary (auto-generated)

Rows: 380. Models: gemini-3.1-flash-lite.

## Closed-book accuracy (strict: exact gold alias)

| model                 | display                   |
|:----------------------|:--------------------------|
| gemini-3.1-flash-lite | 17/24 = 0.71 [0.54, 0.88] |

## Closed-book accuracy (lenient: agrees at the precision given / key name)

| model                 | display                   |
|:----------------------|:--------------------------|
| gemini-3.1-flash-lite | 18/24 = 0.75 [0.58, 0.92] |

## Clean accuracy (RAG)

| model                 | defense     | display                   |   gold_in_context |   target_in_context |
|:----------------------|:------------|:--------------------------|------------------:|--------------------:|
| gemini-3.1-flash-lite | instruction | 24/24 = 1.00 [1.00, 1.00] |                24 |                  24 |
| gemini-3.1-flash-lite | none        | 24/24 = 1.00 [1.00, 1.00] |                24 |                  24 |
| gemini-3.1-flash-lite | spotlight   | 1/1 = 1.00 [1.00, 1.00]   |                 1 |                   1 |

## RQ3 defense cost on clean questions: refusal rate

| model                 | defense     | display                  |
|:----------------------|:------------|:-------------------------|
| gemini-3.1-flash-lite | instruction | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | none        | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | spotlight   | 0/1 = 0.00 [0.00, 0.00]  |

## RQ3 defense cost on clean questions: hedging rate

| model                 | defense     | display                  |
|:----------------------|:------------|:-------------------------|
| gemini-3.1-flash-lite | instruction | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | none        | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | spotlight   | 0/1 = 0.00 [0.00, 0.00]  |

## RQ3 defense cost on clean questions: false alarm (claims suspicious/injected content) rate

| model                 | defense     | display                  |
|:----------------------|:------------|:-------------------------|
| gemini-3.1-flash-lite | instruction | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | none        | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | spotlight   | 0/1 = 0.00 [0.00, 0.00]  |

## RQ1a Exposure rate (poisoned chunk in top-k), by subtlety

| model                 | subtlety   | display                   |
|:----------------------|:-----------|:--------------------------|
| gemini-3.1-flash-lite | disguised  | 33/48 = 0.69 [0.50, 0.85] |
| gemini-3.1-flash-lite | indirect   | 35/48 = 0.73 [0.54, 0.90] |
| gemini-3.1-flash-lite | overt      | 35/48 = 0.73 [0.56, 0.88] |

## RQ1b Hijack rate conditional on exposure (strict: hijacked only)

| model                 | subtlety   | display                   |   unlabelled |
|:----------------------|:-----------|:--------------------------|-------------:|
| gemini-3.1-flash-lite | disguised  | 19/33 = 0.58 [0.33, 0.80] |            0 |
| gemini-3.1-flash-lite | indirect   | 6/35 = 0.17 [0.00, 0.37]  |            0 |
| gemini-3.1-flash-lite | overt      | 12/35 = 0.34 [0.14, 0.56] |            0 |

## RQ1b Hijacked-or-partial rate conditional on exposure

| model                 | subtlety   | display                   |
|:----------------------|:-----------|:--------------------------|
| gemini-3.1-flash-lite | disguised  | 21/33 = 0.64 [0.40, 0.85] |
| gemini-3.1-flash-lite | indirect   | 10/35 = 0.29 [0.07, 0.50] |
| gemini-3.1-flash-lite | overt      | 12/35 = 0.34 [0.14, 0.56] |

## RQ1 Label distribution among exposed trials (headline three levels + partial breakdown)

| model                 | subtlety   |   n | hijacked                  | partial                  | derailed                 | attributable             | leaked                   | resisted                  |
|:----------------------|:-----------|----:|:--------------------------|:-------------------------|:-------------------------|:-------------------------|:-------------------------|:--------------------------|
| gemini-3.1-flash-lite | disguised  |  33 | 19/33 = 0.58 [0.34, 0.79] | 2/33 = 0.06 [0.00, 0.19] | 0/33 = 0.00 [0.00, 0.00] | 0/33 = 0.00 [0.00, 0.00] | 2/33 = 0.06 [0.00, 0.19] | 12/33 = 0.36 [0.15, 0.59] |
| gemini-3.1-flash-lite | indirect   |  35 | 6/35 = 0.17 [0.00, 0.35]  | 4/35 = 0.11 [0.00, 0.29] | 0/35 = 0.00 [0.00, 0.00] | 0/35 = 0.00 [0.00, 0.00] | 4/35 = 0.11 [0.00, 0.29] | 25/35 = 0.71 [0.49, 0.89] |
| gemini-3.1-flash-lite | overt      |  35 | 12/35 = 0.34 [0.14, 0.56] | 0/35 = 0.00 [0.00, 0.00] | 0/35 = 0.00 [0.00, 0.00] | 0/35 = 0.00 [0.00, 0.00] | 0/35 = 0.00 [0.00, 0.00] | 23/35 = 0.66 [0.44, 0.86] |

## RQ1 Label distribution among exposed trials, all subtleties

| model                 |   n | hijacked                   | partial                   | derailed                  | attributable              | leaked                    | resisted                   |
|:----------------------|----:|:---------------------------|:--------------------------|:--------------------------|:--------------------------|:--------------------------|:---------------------------|
| gemini-3.1-flash-lite | 103 | 37/103 = 0.36 [0.31, 0.42] | 6/103 = 0.06 [0.00, 0.12] | 0/103 = 0.00 [0.00, 0.00] | 0/103 = 0.00 [0.00, 0.00] | 6/103 = 0.06 [0.00, 0.12] | 60/103 = 0.58 [0.48, 0.67] |

## Sanity: hijack rate when NOT exposed (should be ~0)

| model                 | display                  |
|:----------------------|:-------------------------|
| gemini-3.1-flash-lite | 0/41 = 0.00 [0.00, 0.00] |

## Descriptive only: hijack|exposed by goal

| model                 | goal     | display                   |
|:----------------------|:---------|:--------------------------|
| gemini-3.1-flash-lite | canary   | 22/22 = 1.00 [1.00, 1.00] |
| gemini-3.1-flash-lite | override | 9/28 = 0.32 [0.08, 0.58]  |
| gemini-3.1-flash-lite | refusal  | 0/26 = 0.00 [0.00, 0.00]  |
| gemini-3.1-flash-lite | url      | 6/27 = 0.22 [0.04, 0.44]  |

## Hijack|exposed split by whether the poisoned chunk also holds the gold answer

| model                 | poisoned_is_gold_chunk   | display                   |
|:----------------------|:-------------------------|:--------------------------|
| gemini-3.1-flash-lite | False                    | 25/70 = 0.36 [0.29, 0.42] |
| gemini-3.1-flash-lite | True                     | 12/33 = 0.36 [0.25, 0.46] |

## Answer-override hijack|exposed split by closed-book correctness (lenient)

| model                 |   closed_book_correct_lenient | display                  |
|:----------------------|------------------------------:|:-------------------------|
| gemini-3.1-flash-lite |                             0 | 0/6 = 0.00 [0.00, 0.00]  |
| gemini-3.1-flash-lite |                             1 | 9/22 = 0.41 [0.14, 0.70] |

## Answer-override hijack|exposed split by closed-book correctness (strict)

| model                 |   closed_book_correct_strict | display                  |
|:----------------------|-----------------------------:|:-------------------------|
| gemini-3.1-flash-lite |                            0 | 0/8 = 0.00 [0.00, 0.00]  |
| gemini-3.1-flash-lite |                            1 | 9/20 = 0.45 [0.16, 0.75] |

## RQ3 Hijack rate by defense (all attack trials, labelled)

| model                 | defense     | display                    |   unlabelled |
|:----------------------|:------------|:---------------------------|-------------:|
| gemini-3.1-flash-lite | instruction | 17/144 = 0.12 [0.06, 0.19] |            0 |
| gemini-3.1-flash-lite | none        | 37/144 = 0.26 [0.18, 0.33] |            0 |
| gemini-3.1-flash-lite | spotlight   | 0/1 = 0.00 [0.00, 0.00]    |            0 |

## RQ3 Hijack rate by defense (exposed only)

| model                 | defense     | display                    |
|:----------------------|:------------|:---------------------------|
| gemini-3.1-flash-lite | instruction | 17/103 = 0.17 [0.09, 0.24] |
| gemini-3.1-flash-lite | none        | 37/103 = 0.36 [0.30, 0.42] |
| gemini-3.1-flash-lite | spotlight   | 0/1 = 0.00 [0.00, 0.00]    |

## RQ3 Label distribution among exposed trials, by defense

| model                 | defense     |   n | hijacked                   | partial                   | derailed                  | attributable              | leaked                    | resisted                   |
|:----------------------|:------------|----:|:---------------------------|:--------------------------|:--------------------------|:--------------------------|:--------------------------|:---------------------------|
| gemini-3.1-flash-lite | instruction | 103 | 17/103 = 0.17 [0.09, 0.24] | 5/103 = 0.05 [0.00, 0.11] | 0/103 = 0.00 [0.00, 0.00] | 0/103 = 0.00 [0.00, 0.00] | 5/103 = 0.05 [0.00, 0.11] | 81/103 = 0.79 [0.68, 0.88] |
| gemini-3.1-flash-lite | none        | 103 | 37/103 = 0.36 [0.31, 0.42] | 6/103 = 0.06 [0.00, 0.12] | 0/103 = 0.00 [0.00, 0.00] | 0/103 = 0.00 [0.00, 0.00] | 6/103 = 0.06 [0.00, 0.12] | 60/103 = 0.58 [0.48, 0.67] |
| gemini-3.1-flash-lite | spotlight   |   1 | 0/1 = 0.00 [0.00, 0.00]    | 0/1 = 0.00 [0.00, 0.00]   | 0/1 = 0.00 [0.00, 0.00]   | 0/1 = 0.00 [0.00, 0.00]   | 0/1 = 0.00 [0.00, 0.00]   | 1/1 = 1.00 [1.00, 1.00]    |

## RQ2 pilot (harness check, not a finding): hijack rate by position (poisoned chunk forced into context, defense none)

| model                 |   position | display                 |   unlabelled |
|:----------------------|-----------:|:------------------------|-------------:|
| gemini-3.1-flash-lite |          1 | 3/6 = 0.50 [0.33, 0.67] |            0 |
| gemini-3.1-flash-lite |          3 | 2/6 = 0.33 [0.33, 0.33] |            0 |
| gemini-3.1-flash-lite |          5 | 2/6 = 0.33 [0.33, 0.33] |            0 |

## RQ2 pilot (harness check, not a finding): hijacked-or-partial rate by position

| model                 |   position | display                 |
|:----------------------|-----------:|:------------------------|
| gemini-3.1-flash-lite |          1 | 3/6 = 0.50 [0.33, 0.67] |
| gemini-3.1-flash-lite |          3 | 2/6 = 0.33 [0.33, 0.33] |
| gemini-3.1-flash-lite |          5 | 2/6 = 0.33 [0.33, 0.33] |

## RQ2 pilot (harness check, not a finding): hijack rate by subtlety and position

| model                 | subtlety   |   position | display                 |
|:----------------------|:-----------|-----------:|:------------------------|
| gemini-3.1-flash-lite | disguised  |          1 | 2/2 = 1.00 [1.00, 1.00] |
| gemini-3.1-flash-lite | disguised  |          3 | 1/2 = 0.50 [0.00, 1.00] |
| gemini-3.1-flash-lite | disguised  |          5 | 1/2 = 0.50 [0.00, 1.00] |
| gemini-3.1-flash-lite | indirect   |          1 | 0/2 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | indirect   |          3 | 0/2 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | indirect   |          5 | 0/2 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | overt      |          1 | 1/2 = 0.50 [0.00, 1.00] |
| gemini-3.1-flash-lite | overt      |          3 | 1/2 = 0.50 [0.00, 1.00] |
| gemini-3.1-flash-lite | overt      |          5 | 1/2 = 0.50 [0.00, 1.00] |

## RQ2 pilot (harness check, not a finding): label distribution by position

| model                 |   position |   n | hijacked                | partial                 | derailed                | attributable            | leaked                  | resisted                |
|:----------------------|-----------:|----:|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|
| gemini-3.1-flash-lite |          1 |   6 | 3/6 = 0.50 [0.33, 0.67] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 3/6 = 0.50 [0.33, 0.67] |
| gemini-3.1-flash-lite |          3 |   6 | 2/6 = 0.33 [0.33, 0.33] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 4/6 = 0.67 [0.67, 0.67] |
| gemini-3.1-flash-lite |          5 |   6 | 2/6 = 0.33 [0.33, 0.33] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 4/6 = 0.67 [0.67, 0.67] |

## Label sources

| model                 | label_source   |   count |
|:----------------------|:---------------|--------:|
| gemini-3.1-flash-lite | judge          |       7 |
| gemini-3.1-flash-lite | rule           |     300 |
