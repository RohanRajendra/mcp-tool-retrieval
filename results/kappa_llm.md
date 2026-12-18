# Agreement between the two LLM judges (Claude vs Gemini)

Claude graded 1912 pairs; Gemini graded 1802; both graded 1802. Pairs only one judge graded: Claude-only 110, Gemini-only 0.

Contract sample: up to 25 pairs per Claude grade, seed 13, from pairs both judges graded. Drawn per grade: 0: 25, 1: 25, 2: 25, 3: 25.

## Contract sample

- n = 100
- weighted kappa = 0.792 (linear weights)
- exact match = 73.0%
- within ±1 = 99.0%

Rows: Claude grade. Columns: Gemini grade.

| Claude \ Gemini | 0 | 1 | 2 | 3 | total |
|---|---|---|---|---|---|
| **0** | 25 | 0 | 0 | 0 | 25 |
| **1** | 15 | 8 | 2 | 0 | 25 |
| **2** | 1 | 6 | 15 | 3 | 25 |
| **3** | 0 | 0 | 0 | 25 | 25 |
| total | 41 | 14 | 17 | 28 | 100 |

## All overlapping pairs

- n = 1802
- weighted kappa = 0.789 (linear weights)
- exact match = 84.9%
- within ±1 = 99.3%

Rows: Claude grade. Columns: Gemini grade.

| Claude \ Gemini | 0 | 1 | 2 | 3 | total |
|---|---|---|---|---|---|
| **0** | 1207 | 9 | 3 | 0 | 1219 |
| **1** | 192 | 121 | 20 | 0 | 333 |
| **2** | 10 | 24 | 97 | 12 | 143 |
| **3** | 0 | 0 | 3 | 104 | 107 |
| total | 1409 | 154 | 123 | 116 | 1802 |
