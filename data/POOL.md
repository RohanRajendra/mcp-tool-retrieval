# Judging pool

Built by `scripts/build_pool.py` from `runs/<system>.tsv`.

## Pool depth per system

| System | Depth |
|---|---|
| bm25 | 10 |
| dense | 10 |
| hybrid | 30 |
| hybrid_rw | 10 |
| hybrid_ex | 10 |
| hybrid_rw_ex | 30 |

## Size

- Queries: 40
- Total pairs: 1802
- Pairs per query: min 36, mean 45.0, max 56

## Unique share of each system's top 10

Share of a system's top-10 results (over all queries) that no other system has in its top 10.

| System | Unique share |
|---|---|
| bm25 | 32.5% |
| dense | 27.3% |
| hybrid | 8.5% |
| hybrid_rw | 7.2% |
| hybrid_ex | 12.5% |
| hybrid_rw_ex | 11.5% |

## Pairwise top-10 overlap

Mean over queries of |A top 10 ∩ B top 10| / 10.

| | bm25 | dense | hybrid | hybrid_rw | hybrid_ex | hybrid_rw_ex |
|---|---|---|---|---|---|---|
| bm25 | 1.00 | 0.38 | 0.62 | 0.52 | 0.43 | 0.40 |
| dense | 0.38 | 1.00 | 0.59 | 0.61 | 0.49 | 0.48 |
| hybrid | 0.62 | 0.59 | 1.00 | 0.71 | 0.54 | 0.50 |
| hybrid_rw | 0.52 | 0.61 | 0.71 | 1.00 | 0.54 | 0.62 |
| hybrid_ex | 0.43 | 0.49 | 0.54 | 0.54 | 1.00 | 0.76 |
| hybrid_rw_ex | 0.40 | 0.48 | 0.50 | 0.62 | 0.76 | 1.00 |

## Pairs per query

| Query | Pairs |
|---|---|
| q01 | 36 |
| q02 | 38 |
| q03 | 47 |
| q04 | 54 |
| q05 | 45 |
| q06 | 45 |
| q07 | 44 |
| q08 | 36 |
| q09 | 43 |
| q10 | 42 |
| q11 | 49 |
| q12 | 46 |
| q13 | 45 |
| q14 | 49 |
| q15 | 52 |
| q16 | 43 |
| q17 | 45 |
| q18 | 42 |
| q19 | 52 |
| q20 | 37 |
| q21 | 51 |
| q22 | 39 |
| q23 | 47 |
| q24 | 41 |
| q25 | 43 |
| q26 | 38 |
| q27 | 41 |
| q28 | 37 |
| q29 | 42 |
| q30 | 46 |
| q31 | 54 |
| q32 | 56 |
| q33 | 48 |
| q34 | 39 |
| q35 | 40 |
| q36 | 45 |
| q37 | 51 |
| q38 | 52 |
| q39 | 50 |
| q40 | 52 |
