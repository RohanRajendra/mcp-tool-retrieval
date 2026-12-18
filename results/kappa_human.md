# Human check vs LLM judges

Pairs on the sheet: 50. Graded: 50. Blank: 0.

## Human vs Claude

- n = 50
- weighted kappa = 0.818 (linear weights)
- exact match = 80.0%
- within ±1 = 98.0%

Rows: Human grade. Columns: Claude grade.

| Human \ Claude | 0 | 1 | 2 | 3 | total |
|---|---|---|---|---|---|
| **0** | 8 | 1 | 1 | 0 | 10 |
| **1** | 4 | 10 | 0 | 0 | 14 |
| **2** | 0 | 2 | 11 | 2 | 15 |
| **3** | 0 | 0 | 0 | 11 | 11 |
| total | 12 | 13 | 12 | 13 | 50 |

## Human vs Gemini

- n = 43
- weighted kappa = 0.714 (linear weights)
- exact match = 62.8%
- within ±1 = 97.7%

Rows: Human grade. Columns: Gemini grade.

| Human \ Gemini | 0 | 1 | 2 | 3 | total |
|---|---|---|---|---|---|
| **0** | 9 | 0 | 0 | 0 | 9 |
| **1** | 12 | 2 | 0 | 0 | 14 |
| **2** | 1 | 1 | 6 | 2 | 10 |
| **3** | 0 | 0 | 0 | 10 | 10 |
| total | 22 | 3 | 6 | 12 | 43 |
