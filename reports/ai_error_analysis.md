# Analyst error analysis

Frozen evaluation. No holdout-specific routing changes were applied.

## Walkthrough · first-pass errors

See the [original returned answers and references](ai_error_analysis_initial.md). Both were false clarifications. No hidden answers were supplied to the planner.

Case 13 asked for additional GMV. The strict vocabulary rejected the verb ‘estimate’ before reaching the rollout query. Added estimation verbs to the shared vocabulary. The reference was ₹862,731.40, an uncertain difference-in-differences estimate.

Case 30 asked for percentage change in GMV from July to August. The location parser treated ‘in GMV’ as an unknown place. It now accepts metric names after that preposition. Expected change is ₹3,428,258 divided by ₹74,463,081, or about 4.60%.