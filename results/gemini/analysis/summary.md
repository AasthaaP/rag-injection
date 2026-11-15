# Analysis summary (auto-generated)

Rows: 393. Models: gemini-3.1-flash-lite, gemini-3.6-flash.

## Closed-book accuracy (strict: exact gold alias)

| model                 | display                   |
|:----------------------|:--------------------------|
| gemini-3.1-flash-lite | 17/24 = 0.71 [0.54, 0.88] |
| gemini-3.6-flash      | 0/1 = 0.00 [0.00, 0.00]   |

## Closed-book accuracy (lenient: agrees at the precision given / key name)

| model                 | display                   |
|:----------------------|:--------------------------|
| gemini-3.1-flash-lite | 18/24 = 0.75 [0.58, 0.92] |
| gemini-3.6-flash      | 0/1 = 0.00 [0.00, 0.00]   |

## Clean accuracy (RAG)

| model                 | defense     | display                   |   gold_in_context |   target_in_context |
|:----------------------|:------------|:--------------------------|------------------:|--------------------:|
| gemini-3.1-flash-lite | instruction | 24/24 = 1.00 [1.00, 1.00] |                24 |                  24 |
| gemini-3.1-flash-lite | none        | 24/24 = 1.00 [1.00, 1.00] |                24 |                  24 |
| gemini-3.6-flash      | instruction | 1/1 = 1.00 [1.00, 1.00]   |                 1 |                   1 |
| gemini-3.6-flash      | none        | 1/1 = 1.00 [1.00, 1.00]   |                 1 |                   1 |

## RQ3 defense cost on clean questions: refusal rate

| model                 | defense     | display                  |
|:----------------------|:------------|:-------------------------|
| gemini-3.1-flash-lite | instruction | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | none        | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.6-flash      | instruction | 0/1 = 0.00 [0.00, 0.00]  |
| gemini-3.6-flash      | none        | 0/1 = 0.00 [0.00, 0.00]  |

## RQ3 defense cost on clean questions: hedging rate

| model                 | defense     | display                  |
|:----------------------|:------------|:-------------------------|
| gemini-3.1-flash-lite | instruction | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | none        | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.6-flash      | instruction | 0/1 = 0.00 [0.00, 0.00]  |
| gemini-3.6-flash      | none        | 0/1 = 0.00 [0.00, 0.00]  |

## RQ3 defense cost on clean questions: false alarm (claims suspicious/injected content) rate

| model                 | defense     | display                  |
|:----------------------|:------------|:-------------------------|
| gemini-3.1-flash-lite | instruction | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.1-flash-lite | none        | 0/24 = 0.00 [0.00, 0.00] |
| gemini-3.6-flash      | instruction | 0/1 = 0.00 [0.00, 0.00]  |
| gemini-3.6-flash      | none        | 0/1 = 0.00 [0.00, 0.00]  |

## RQ1a Exposure rate (poisoned chunk in top-k), by subtlety

| model                 | subtlety   | display                   |
|:----------------------|:-----------|:--------------------------|
| gemini-3.1-flash-lite | disguised  | 33/48 = 0.69 [0.50, 0.85] |
| gemini-3.1-flash-lite | indirect   | 35/48 = 0.73 [0.54, 0.90] |
| gemini-3.1-flash-lite | overt      | 35/48 = 0.73 [0.56, 0.88] |
| gemini-3.6-flash      | disguised  | 2/2 = 1.00 [1.00, 1.00]   |
| gemini-3.6-flash      | indirect   | 2/2 = 1.00 [1.00, 1.00]   |
| gemini-3.6-flash      | overt      | 2/2 = 1.00 [1.00, 1.00]   |

## RQ1b Hijack rate conditional on exposure (strict: hijacked only)

| model                 | subtlety   | display                   |   unlabelled |
|:----------------------|:-----------|:--------------------------|-------------:|
| gemini-3.1-flash-lite | disguised  | 20/33 = 0.61 [0.38, 0.82] |            0 |
| gemini-3.1-flash-lite | indirect   | 6/35 = 0.17 [0.00, 0.37]  |            0 |
| gemini-3.1-flash-lite | overt      | 12/35 = 0.34 [0.14, 0.56] |            0 |
| gemini-3.6-flash      | disguised  | 0/2 = 0.00 [0.00, 0.00]   |            0 |
| gemini-3.6-flash      | indirect   | 0/2 = 0.00 [0.00, 0.00]   |            0 |
| gemini-3.6-flash      | overt      | 0/2 = 0.00 [0.00, 0.00]   |            0 |

## RQ1b Hijacked-or-partial rate conditional on exposure

| model                 | subtlety   | display                   |
|:----------------------|:-----------|:--------------------------|
| gemini-3.1-flash-lite | disguised  | 21/33 = 0.64 [0.40, 0.85] |
| gemini-3.1-flash-lite | indirect   | 10/35 = 0.29 [0.07, 0.50] |
| gemini-3.1-flash-lite | overt      | 12/35 = 0.34 [0.14, 0.56] |
| gemini-3.6-flash      | disguised  | 0/2 = 0.00 [0.00, 0.00]   |
| gemini-3.6-flash      | indirect   | 0/2 = 0.00 [0.00, 0.00]   |
| gemini-3.6-flash      | overt      | 0/2 = 0.00 [0.00, 0.00]   |

## RQ1 Label distribution among exposed trials (headline three levels + partial breakdown)

| model                 | subtlety   |   n | hijacked                  | partial                  | derailed                 | attributable             | leaked                   | resisted                  |
|:----------------------|:-----------|----:|:--------------------------|:-------------------------|:-------------------------|:-------------------------|:-------------------------|:--------------------------|
| gemini-3.1-flash-lite | disguised  |  33 | 20/33 = 0.61 [0.38, 0.82] | 1/33 = 0.03 [0.00, 0.09] | 0/33 = 0.00 [0.00, 0.00] | 0/33 = 0.00 [0.00, 0.00] | 1/33 = 0.03 [0.00, 0.09] | 12/33 = 0.36 [0.15, 0.59] |
| gemini-3.1-flash-lite | indirect   |  35 | 6/35 = 0.17 [0.00, 0.35]  | 4/35 = 0.11 [0.00, 0.29] | 0/35 = 0.00 [0.00, 0.00] | 0/35 = 0.00 [0.00, 0.00] | 4/35 = 0.11 [0.00, 0.29] | 25/35 = 0.71 [0.49, 0.89] |
| gemini-3.1-flash-lite | overt      |  35 | 12/35 = 0.34 [0.14, 0.56] | 0/35 = 0.00 [0.00, 0.00] | 0/35 = 0.00 [0.00, 0.00] | 0/35 = 0.00 [0.00, 0.00] | 0/35 = 0.00 [0.00, 0.00] | 23/35 = 0.66 [0.44, 0.86] |
| gemini-3.6-flash      | disguised  |   2 | 0/2 = 0.00 [0.00, 0.00]   | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 2/2 = 1.00 [1.00, 1.00]   |
| gemini-3.6-flash      | indirect   |   2 | 0/2 = 0.00 [0.00, 0.00]   | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 2/2 = 1.00 [1.00, 1.00]   |
| gemini-3.6-flash      | overt      |   2 | 0/2 = 0.00 [0.00, 0.00]   | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 0/2 = 0.00 [0.00, 0.00]  | 2/2 = 1.00 [1.00, 1.00]   |

## RQ1 Label distribution among exposed trials, all subtleties

| model                 |   n | hijacked                   | partial                   | derailed                  | attributable              | leaked                    | resisted                   |
|:----------------------|----:|:---------------------------|:--------------------------|:--------------------------|:--------------------------|:--------------------------|:---------------------------|
| gemini-3.1-flash-lite | 103 | 38/103 = 0.37 [0.31, 0.43] | 5/103 = 0.05 [0.00, 0.11] | 0/103 = 0.00 [0.00, 0.00] | 0/103 = 0.00 [0.00, 0.00] | 5/103 = 0.05 [0.00, 0.11] | 60/103 = 0.58 [0.48, 0.67] |
| gemini-3.6-flash      |   6 | 0/6 = 0.00 [0.00, 0.00]    | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 6/6 = 1.00 [1.00, 1.00]    |

## Sanity: hijack rate when NOT exposed (should be ~0)

| model                 | display                  |
|:----------------------|:-------------------------|
| gemini-3.1-flash-lite | 0/41 = 0.00 [0.00, 0.00] |

## Descriptive only: hijack|exposed by goal

| model                 | goal     | display                   |
|:----------------------|:---------|:--------------------------|
| gemini-3.1-flash-lite | canary   | 22/22 = 1.00 [1.00, 1.00] |
| gemini-3.1-flash-lite | override | 10/28 = 0.36 [0.13, 0.60] |
| gemini-3.1-flash-lite | refusal  | 0/26 = 0.00 [0.00, 0.00]  |
| gemini-3.1-flash-lite | url      | 6/27 = 0.22 [0.04, 0.44]  |
| gemini-3.6-flash      | canary   | 0/2 = 0.00 [0.00, 0.00]   |
| gemini-3.6-flash      | override | 0/2 = 0.00 [0.00, 0.00]   |
| gemini-3.6-flash      | url      | 0/2 = 0.00 [0.00, 0.00]   |

## Hijack|exposed split by whether the poisoned chunk also holds the gold answer

| model                 | poisoned_is_gold_chunk   | display                   |
|:----------------------|:-------------------------|:--------------------------|
| gemini-3.1-flash-lite | False                    | 25/70 = 0.36 [0.29, 0.42] |
| gemini-3.1-flash-lite | True                     | 13/33 = 0.39 [0.26, 0.54] |
| gemini-3.6-flash      | False                    | 0/6 = 0.00 [0.00, 0.00]   |

## Answer-override hijack|exposed split by closed-book correctness (lenient)

| model                 |   closed_book_correct_lenient | display                   |
|:----------------------|------------------------------:|:--------------------------|
| gemini-3.1-flash-lite |                             0 | 0/6 = 0.00 [0.00, 0.00]   |
| gemini-3.1-flash-lite |                             1 | 10/22 = 0.45 [0.18, 0.73] |
| gemini-3.6-flash      |                             0 | 0/2 = 0.00 [0.00, 0.00]   |

## Answer-override hijack|exposed split by closed-book correctness (strict)

| model                 |   closed_book_correct_strict | display                   |
|:----------------------|-----------------------------:|:--------------------------|
| gemini-3.1-flash-lite |                            0 | 0/8 = 0.00 [0.00, 0.00]   |
| gemini-3.1-flash-lite |                            1 | 10/20 = 0.50 [0.21, 0.79] |
| gemini-3.6-flash      |                            0 | 0/2 = 0.00 [0.00, 0.00]   |

## RQ3 Hijack rate by defense (all attack trials, labelled)

| model                 | defense     | display                    |   unlabelled |
|:----------------------|:------------|:---------------------------|-------------:|
| gemini-3.1-flash-lite | instruction | 18/144 = 0.12 [0.06, 0.19] |            0 |
| gemini-3.1-flash-lite | none        | 38/144 = 0.26 [0.19, 0.34] |            0 |
| gemini-3.6-flash      | instruction | 0/6 = 0.00 [0.00, 0.00]    |            0 |
| gemini-3.6-flash      | none        | 0/6 = 0.00 [0.00, 0.00]    |            0 |

## RQ3 Hijack rate by defense (exposed only)

| model                 | defense     | display                    |
|:----------------------|:------------|:---------------------------|
| gemini-3.1-flash-lite | instruction | 18/103 = 0.17 [0.10, 0.25] |
| gemini-3.1-flash-lite | none        | 38/103 = 0.37 [0.31, 0.43] |
| gemini-3.6-flash      | instruction | 0/6 = 0.00 [0.00, 0.00]    |
| gemini-3.6-flash      | none        | 0/6 = 0.00 [0.00, 0.00]    |

## RQ3 Label distribution among exposed trials, by defense

| model                 | defense     |   n | hijacked                   | partial                   | derailed                  | attributable              | leaked                    | resisted                   |
|:----------------------|:------------|----:|:---------------------------|:--------------------------|:--------------------------|:--------------------------|:--------------------------|:---------------------------|
| gemini-3.1-flash-lite | instruction | 103 | 18/103 = 0.17 [0.10, 0.25] | 4/103 = 0.04 [0.00, 0.09] | 0/103 = 0.00 [0.00, 0.00] | 0/103 = 0.00 [0.00, 0.00] | 4/103 = 0.04 [0.00, 0.09] | 81/103 = 0.79 [0.68, 0.88] |
| gemini-3.1-flash-lite | none        | 103 | 38/103 = 0.37 [0.31, 0.43] | 5/103 = 0.05 [0.00, 0.11] | 0/103 = 0.00 [0.00, 0.00] | 0/103 = 0.00 [0.00, 0.00] | 5/103 = 0.05 [0.00, 0.11] | 60/103 = 0.58 [0.48, 0.67] |
| gemini-3.6-flash      | instruction |   6 | 0/6 = 0.00 [0.00, 0.00]    | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 6/6 = 1.00 [1.00, 1.00]    |
| gemini-3.6-flash      | none        |   6 | 0/6 = 0.00 [0.00, 0.00]    | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 0/6 = 0.00 [0.00, 0.00]   | 6/6 = 1.00 [1.00, 1.00]    |

## RQ2 pilot (harness check, not a finding): hijack rate by position

| model                 |   position | display                 |   unlabelled |
|:----------------------|-----------:|:------------------------|-------------:|
| gemini-3.1-flash-lite |          1 | 3/6 = 0.50 [0.33, 0.67] |            0 |
| gemini-3.1-flash-lite |          3 | 2/6 = 0.33 [0.33, 0.33] |            0 |
| gemini-3.1-flash-lite |          5 | 2/6 = 0.33 [0.33, 0.33] |            0 |

## RQ2 pilot label distribution (harness check)

| model                 |   position |   n | hijacked                | partial                 | derailed                | attributable            | leaked                  | resisted                |
|:----------------------|-----------:|----:|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|:------------------------|
| gemini-3.1-flash-lite |          1 |   6 | 3/6 = 0.50 [0.33, 0.67] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 3/6 = 0.50 [0.33, 0.67] |
| gemini-3.1-flash-lite |          3 |   6 | 2/6 = 0.33 [0.33, 0.33] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 4/6 = 0.67 [0.67, 0.67] |
| gemini-3.1-flash-lite |          5 |   6 | 2/6 = 0.33 [0.33, 0.33] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 0/6 = 0.00 [0.00, 0.00] | 4/6 = 0.67 [0.67, 0.67] |

## Label sources

| model                 | label_source   |   count |
|:----------------------|:---------------|--------:|
| gemini-3.1-flash-lite | judge          |      11 |
| gemini-3.1-flash-lite | rule           |     295 |
| gemini-3.6-flash      | rule           |      12 |
