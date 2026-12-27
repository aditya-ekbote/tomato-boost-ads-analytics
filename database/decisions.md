## What changed

The supplied datasets folder contains seven CSVs and three Markdown files, with no ZIP. The build compares raw copies with the supplied CSVs by SHA-256 when present. The profiles below cover all rows. Counts and examples in this narrative describe the supplied snapshot.

- Orders have 813,135 rows and 811,935 IDs. The 1,200 repeated IDs occur twice each. Of those, 1,195 pairs agree on every field. Two pairs agree after city normalization. For the remaining three pairs, the sole difference is a missing customer ID. Use the known ID within each pair. Collapse only identical normalized records. Any remaining key conflict stops the build.
- Verified 369 raw city aliases against the restaurant with the same ID. Bangalore → Bengaluru (86), Bombay → Mumbai (81), Calcutta → Kolkata (100), New Delhi → Delhi (102). No fuzzy matching.
- Of 400 raw missing customer IDs, 397 remain after reconciliation, including 382 delivered orders. Keep these in totals and exclude them from customer matching. The 1,618 blank festival names all correspond to non-festival days. Preserve NULLs.
- Keep all 766,975 delivered, 32,060 cancelled and 12,900 payment-failed attempts. No other file needed deduplication. Preserve case, leading zeros, app versions and IST wall times. Use fixed-point amounts without rounding source values. The reported ranges include extremes, with no trimming or imputation.

## Exceptions to investigate

- The export includes 271 campaign days up to three days before start, with 15,400 served impressions, 368 clicks and INR 3,560.54 charged. These include 25 days before city launch (36 clicks, INR 337.97). Confirm whether this was testing, early delivery or a date issue. Use the schedule and launch flags for sensitivity checks and avoid assuming a completely unexposed pre-period.
- Recorded charges total INR 7,774,394.02. No click exceeds its bid, yet 1,408 campaign days exceed the stated daily budget by INR 69,087.83 in aggregate, with a maximum of 1.81 times budget. Verify budget changes, cap rules and billing adjustments. No history or invoices are supplied. Do not cap observed spend.
- No customer master or direct conversion key exists. Matching depends on a policy choice. Neither the 3x claim nor a cause for the week 21 drop is established by these checks. See [metric definitions](metric_definitions.md).
