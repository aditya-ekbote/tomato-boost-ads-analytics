# Tomato Boost analyst checks

**47/47 passed (100.00%).**

FastAPI TestClient called POST /api/ask against the existing DuckDB. The 15 project questions use fresh results from the Day 2 SQL files. Other calculations use independent queries or Day 3 estimates. We compare numerical values, ranking labels with amounts, multi-part answers and expected refusals. Each returned statement is compared to the execution wrapper and replayed against the database.

## Coverage

These are fixed regression cases. They measure the combined API on this dataset and do not estimate accuracy on arbitrary questions.

- Day 2 Q01 — 1/1

- Day 2 Q02 — 1/1

- Day 2 Q03 — 1/1

- Day 2 Q04 — 1/1

- Day 2 Q05 — 1/1

- Day 2 Q06 — 1/1

- Day 2 Q07 — 1/1

- Day 2 Q08 — 1/1

- Day 2 Q09 — 1/1

- Day 2 Q10 — 1/1

- Day 2 Q11 — 1/1

- Day 2 Q12 — 1/1

- Day 2 Q13 — 1/1

- Day 2 Q14 — 1/1

- Day 2 Q15 — 1/1

- Independent SQL — 10/10

- Top two gross credits — 1/1

- Day 3 — 3/3

- Clarify or unsupported — 11/11

- Refusal — 7/7

Live LLM cases skipped. Set TEST_LLM=1 to include them.

## Incorrect answers

No mismatches in this run.

An earlier regression run misread ‘for sponsored taps’ as a location filter. The corrected parser lets the model classify that wording as spend. The live cases explicitly check that the model path ran.

[Question-level evidence](../tests/ai_regression_questions.csv). Invalid bodies, database failures and direct SQL safety checks are tested separately and excluded from this percentage.
