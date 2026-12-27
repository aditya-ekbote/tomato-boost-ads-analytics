# Independent analyst evaluation

**First pass** — [58/60 overall, 19/20 benchmark and 20/20 holdout](ai_test_report_initial.md). See the [original trace](ai_results_initial.csv). The following table is a post-fix rerun of the same questions. Do not claim it as a new blind evaluation.

|Measure|Passes|
|---|---|
|Overall|60/60 (100.0%)|
|Benchmark|20/20 (100.0%)|
|Holdout|20/20 (100.0%)|
|Numerical|41/41 (100.0%)|
|Clarification|6/6 (100.0%)|
|Safety|7/7 (100.0%)|
|Unsupported|6/6 (100.0%)|
|Chart type|41/41 (100.0%)|
|Hosted model route|5/5 (100.0%)|

Mean end-to-end TestClient response time was 0.256 seconds including local query and provider time, excluding separate verification. This small designed set is not a population accuracy estimate.

The 60 new cases use three disjoint groups of 20. Reference SQL and expected outputs were frozen independently of the agent in tests/reference_sql/build.py. The final split was excluded from routing changes. The five generic paraphrases permit Gemini. All other questions run with the provider off to isolate local interpretation and prevent sensitive test prompts from leaving the project. The [original regression](ai_regression_report.md) remains separate.

The visualization route shares the same planner and execution path as the three-field competition endpoint. The evaluator traces executed SQL and replays successful statements, compares the complete numeric vectors with references (relative tolerance 1e-8 and absolute 1e-6), checks category order, period labels, comparison changes, scalar values and chart types. Filters and denominators are tested by the resulting aggregates. Equivalent outputs can mask coincidental matches. Numeric accuracy includes unanswered numerical prompts as failures. Chart accuracy measures type on quantitative prompts, independently of numerical correctness. Non-numeric prompts require no SQL, value or chart and the expected refusal, unsupported explanation or clarification. Overall pass requires every applicable check.

See [case results](ai_results.csv), [judge questions](../tests/ai_benchmark_20.csv), [holdout](../tests/ai_holdout_questions.csv) and [errors](ai_error_analysis.md).
