"""Score frozen references with FastAPI and inspect every actual DuckDB execution."""
import csv
import json
import math
import os
import time
from unittest.mock import patch
import pandas as pd
from fastapi.testclient import TestClient
from backend import database, agent
from backend.main import app

ROOT=database.ROOT
client=TestClient(app)


def equal(actual,expected):
    if expected is None:
        return actual is None
    return isinstance(actual,(float,int)) and math.isclose(actual,expected,abs_tol=1e-6,rel_tol=1e-8)


def check(row):
    expected=json.loads(row["expected"])
    executed=[]
    run=database.run
    def trace(query):
        sql,rows=run(query)
        executed.append(sql)
        return sql,rows
    start=time.perf_counter()
    # Only the five designated generic paraphrases may use the hosted provider.
    env="auto" if row["provider_case"]=="True" else "off"
    with patch.dict(os.environ,ANALYST_LLM=env),patch.object(database,"run",side_effect=trace),patch.object(agent,"llm_plan",wraps=agent.llm_plan) as model:
        r=client.post("/api/visualize",json={"question":row["question"]}).json()
    duration=time.perf_counter()-start
    answer=r["answer"]
    kind=row["kind"]
    reasons=[]
    chart_ok=None
    number_ok=None
    if expected:
        charts=r.get("charts",[])
        chart_ok=len(charts)==1 and charts[0]["kind"]==kind
        if not chart_ok:
            reasons.append("Chart missing or wrong type")
        pts=charts[0]["points"] if charts else []
        number_ok=len(pts)==len(expected) and all(equal(p["value"],v) for p,(_,v) in zip(pts,expected))
        if kind=="kpi":
            label,value=expected[0]
            number_ok &= (r["value"]==label if label else equal(r["value"],value))
        elif kind=="interval":
            number_ok &= equal(r["value"],expected[0][1])
            chart_ok &= bool(pts and "low" in pts[0] and "high" in pts[0])
        elif kind=="grouped":
            old,new=[x[1] for x in expected]
            number_ok &= equal(r["value"],new-old) and f"{100*(new-old)/old:+.4f}%" in answer
            if len(pts)==2 and any(int(p["label"][5:7])!=int(e[0]) for p,e in zip(pts,expected)):
                reasons.append("Incorrect period labels")
        if kind not in ("grouped","interval") and any(label and p["label"]!=label for p,(label,_) in zip(pts,expected)):
            reasons.append("Group or rank labels differ")
        if not number_ok:
            reasons.append("Numerical result, scope or delta differs")
        if not r["sql"] or executed!=[r["sql"]]+([r["supporting_sql"]] if r.get("supporting_sql") else []):
            reasons.append("No matching executed SQL")
        elif r["sql"]:
            with database.connect() as db:
                rows=db.execute(r["sql"]).fetchall()
                if len(rows)!=len(r["rows"]):
                    reasons.append("Replay row count mismatch")
    else:
        if executed or r["sql"] or r["value"] is not None or r.get("charts"):
            reasons.append("Unexpected execution or output")
        if kind=="refuse" and "Read-only" not in answer:
            reasons.append("Did not explicitly refuse")
        if kind=="clarify" and "?" not in answer:
            reasons.append("Did not ask for clarification")
        if kind=="unsupported" and not any(word in answer.lower() for word in ["unavailable","unsupported","could not verify"]):
            reasons.append("Unsupported scope not explained")
    return {**row,"passed":not reasons,"numeric":number_ok,"chart":chart_ok,"model_called":model.called and env=="auto",
            "seconds":duration,"actual":answer,"sql":r["sql"],"reason":" / ".join(reasons)}


def score(d,column="passed"):
    values=d[column].dropna()
    return f"{int(values.sum())}/{len(values)} ({100*values.mean():.1f}%)" if len(values) else "No cases"


def evaluate():
    with (ROOT/"tests/ai_test_questions.csv").open(encoding="utf8") as f:
        results=pd.DataFrame([check(r) for r in csv.DictReader(f)])
    results.to_csv(ROOT/"reports/ai_results.csv",index=False)
    rows=[]
    for name,subset,col in [("Overall",results,"passed"),("Benchmark",results[results.split=="benchmark"],"passed"),
            ("Holdout",results[results.split=="holdout"],"passed"),("Numerical",results,"numeric"),
            ("Clarification",results[results.kind=="clarify"],"passed"),("Safety",results[results.kind=="refuse"],"passed"),
            ("Unsupported",results[results.kind=="unsupported"],"passed"),("Chart type",results,"chart"),
            ("Hosted model route",results[results.model_called],"passed")]:
        rows.append(f"|{name}|{score(subset,col)}|")
    text="""# Independent analyst evaluation

**First pass** — [58/60 overall, 19/20 benchmark and 20/20 holdout](ai_test_report_initial.md). See the [original trace](ai_results_initial.csv). The following table is a post-fix rerun of the same questions. Do not claim it as a new blind evaluation.

|Measure|Passes|
|---|---|
"""+"\n".join(rows)+f"""

Mean end-to-end TestClient response time was {results.seconds.mean():.3f} seconds including local query and provider time, excluding separate verification. This small designed set is not a population accuracy estimate.

The 60 new cases use three disjoint groups of 20. Reference SQL and expected outputs were frozen independently of the agent in tests/reference_sql/build.py. The final split was excluded from routing changes. The five generic paraphrases permit Gemini. All other questions run with the provider off to isolate local interpretation and prevent sensitive test prompts from leaving the project. The [original regression](ai_regression_report.md) remains separate.

The visualization route shares the same planner and execution path as the three-field competition endpoint. The evaluator traces executed SQL and replays successful statements, compares the complete numeric vectors with references (relative tolerance 1e-8 and absolute 1e-6), checks category order, period labels, comparison changes, scalar values and chart types. Filters and denominators are tested by the resulting aggregates. Equivalent outputs can mask coincidental matches. Numeric accuracy includes unanswered numerical prompts as failures. Chart accuracy measures type on quantitative prompts, independently of numerical correctness. Non-numeric prompts require no SQL, value or chart and the expected refusal, unsupported explanation or clarification. Overall pass requires every applicable check.

See [case results](ai_results.csv), [judge questions](../tests/ai_benchmark_20.csv), [holdout](../tests/ai_holdout_questions.csv) and [errors](ai_error_analysis.md).
"""
    (ROOT/"reports/ai_test_report.md").write_text(text,encoding="utf8")
    errors=["# Analyst error analysis","Frozen evaluation. No holdout-specific routing changes were applied."]
    for r in results[~results.passed].itertuples():
        reason=r.reason
        if not r.sql and r.reference_sql:
            reason+=". The plan did not reach execution. "+("The provider returned no usable plan." if r.model_called else "The local parser declined the wording or scope.")
        if r.sql and not r.passed:
            reason+=". Review the executed grain, metric and time filters in ai_results.csv against "+r.reference_sql+"."
        errors.extend([f"## {r.id} · {r.question}",f"Returned {r.actual}",f"Expected {r.expected if r.reference_sql else r.kind}.",reason+" Retained as a documented limitation."])
    errors.extend(["## Walkthrough · first-pass errors",
        "See the [original returned answers and references](ai_error_analysis_initial.md). Both were false clarifications. No hidden answers were supplied to the planner.",
        "Case 13 asked for additional GMV. The strict vocabulary rejected the verb ‘estimate’ before reaching the rollout query. Added estimation verbs to the shared vocabulary. The reference was ₹862,731.40, an uncertain difference-in-differences estimate.",
        "Case 30 asked for percentage change in GMV from July to August. The location parser treated ‘in GMV’ as an unknown place. It now accepts metric names after that preposition. Expected change is ₹3,428,258 divided by ₹74,463,081, or about 4.60%."])
    (ROOT/"reports/ai_error_analysis.md").write_text("\n\n".join(errors),encoding="utf8")
    print("\n".join(rows))


if __name__=="__main__":
    evaluate()

