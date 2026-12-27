"""Reproduce the three local studies from the project root."""
from pathlib import Path
import numpy as np
import pandas as pd
from backend import budget_optimizer as opt, forecasting as fc, anomaly_detection as ad

OUT=Path(__file__).resolve().parent/"results"
REPORT=OUT.parents[1]/"reports"


def budget():
    d=opt.history()
    t,w=opt.prepare(d,d.day_.min(),d.day_.max())
    s,r=opt.scenarios(t)
    s.to_csv(OUT/"budget_scenarios.csv",index=False,float_format="%.6f")
    r.to_csv(OUT/"budget_recommendations.csv",index=False,float_format="%.6f")
    w.to_csv(OUT/"budget_weekly.csv",index=False)
    b=opt.backtest(d)
    balanced=s.iloc[2]
    shifts=r[r.scenario=="Balanced"].sort_values("change")
    counts=d[d.in_schedule].groupby("campaign").capacity.nunique()
    text=f"""# Boost budget simulator

## Decision

Use a small randomized pilot before changing budgets. Among {len(t)} qualifying campaigns the baseline was ₹{t.spend.sum():,.2f} of ₹{d.spend.sum():,.2f} in recorded charges. The balanced GMV simulation moves ₹{balanced.moved:,.2f}, with modelled changes of ₹{balanced.gmv_change:,.0f} attributed GMV and {balanced.orders_change:,.1f} credited orders. Largest reduction is {shifts.iloc[0].campaign} (₹{shifts.iloc[0].change:,.2f}) and largest increase is {shifts.iloc[-1].campaign} (+₹{shifts.iloc[-1].change:,.2f}). These estimates depend on the assumptions below. They cannot measure incremental returns.

## Population and constraints

The replay uses observed scheduled campaign days from {d.day_.min().date()} through {(d.day_.max()-pd.Timedelta(days=1)).date()}. The final day is reserved for 24-hour follow-up. Credits use the existing last-click proxy by click date. Records with missing, negative or duplicate day inputs are excluded. The weekly file groups by campaign, owner, city, cuisine and Monday. CTR and attributed orders per click are percentages. Undefined ratios are blank. Coverage measures observed eligible days divided by selected calendar days, including days before launch.

Default minimums are 14 observed days, two weeks with positive spend and 100 clicks. {len(counts)-len(t)} scheduled campaigns fall outside the eligible pool, including campaigns above their combined caps. Excluded spend stays outside the simulation. The budget input applies only to the eligible pool. Each cap sums recorded daily limits over those days. A feasible implementation spreads the recommendation evenly over those same days because each campaign has a constant daily cap. No activity outside this period is assumed. A cap is permission to spend, not proof of demand. Current spend is actual and can differ from a custom scenario budget.

## Model

{int((counts>1).sum())} of {len(counts)} campaigns changed daily cap within schedule. Median observed history was {w.groupby('campaign').week.nunique().median():.0f} weekly buckets. There is no randomized response variation here. Spend and demand move together. The model therefore imposes diminishing returns as a sensitivity assumption.

Blend campaign yield with pooled yield using click weight n/(n+300). Maximise attributed GMV or attributed orders. At fixed spend the corresponding ratio objectives give identical rankings. Each rupee up to baseline receives full blended marginal yield, the next 10% receives 80%, and the rest receives 55%. Apply marginal changes to actual outcomes with a zero floor. This floor affects reporting when sparse campaigns have very few orders. Ranking optimises the piecewise surrogate. Allocate compulsory floors first and fill highest-yield marginal blocks in paise. Decreasing slopes make this optimal for the separable surrogate. Caps combine the campaign limit, a 10% portfolio concentration default and the tighter of the user change limit and the profile limit (10%, 20%, 35%). Report infeasibility rather than relaxing constraints. Moved spend is the smaller of increases and reductions. Net budget change is separate. Spend-weighted weekly ROAS standard deviation indicates exposure to volatility, not a confidence interval.

## Chronological stability

Training stopped two days before {b['split']}, reserving a full day for credit. Of {b['trained']} training campaigns, {b['matched']} had later eligible results (at least 7 days, 30 clicks and two active weeks). Training score versus later ROAS rank correlation was {b['rank_correlation']:.3f}. Later median ROAS was {b['increased_later_roas']:.2f}× for proposed increases and {b['reduced_later_roas']:.2f}× for reductions. This is conditional on surviving campaigns and historical allocations. No counterfactual spend was observed. Randomize small shifts among comparable campaigns, measure total deliveries and GMV with controls, and monitor cross-restaurant substitution before scaling.
"""
    (REPORT/"budget_optimization_report.md").write_text(text,encoding="utf8")
    return s,b


def forecasts():
    p=fc.panel()
    runs=[]
    for city in ["India",*sorted(p.city.unique())]:
        t=fc.series(p,city)
        for key in fc.METRICS:
            for h in fc.HORIZONS:
                try:
                    runs.append(tuple(d.assign(city=city) for d in fc.forecast(t,key,h)))
                except ValueError as exc:
                    print(city,key,h,str(exc))
    r,m=[pd.concat(seq,ignore_index=True) for seq in zip(*runs)]
    r.to_csv(OUT/"forecast_results.csv",index=False)
    m.to_csv(OUT/"forecast_model_comparison.csv",index=False)
    t=fc.series(p)
    weeks=fc.series(p,weekly=True)
    for name,d in [("daily",t),("weekly",weeks)]:
        d.to_csv(OUT/f"forecast_{name}.csv")
    winners=m[m.selected & m.city.eq("India")]
    g=winners[winners.metric.eq("gmv")]
    detail="\n".join(f"|{a.horizon}|{a.model}|{a.mae:,.0f}|{a.rmse:,.0f}|{a.wape_pct:.2f}%|{a.coverage80:.1f}%|{a.coverage95:.1f}%|" for a in g.itertuples())
    k=fc.series(p,"Kolkata")
    dates=pd.date_range("2026-08-17","2026-09-06",freq="7D")
    misses=[np.abs(k.gmv.loc[day:day+pd.Timedelta(days=6)].to_numpy()-fc.predict(k.gmv.loc[k.index<day].to_numpy(),7,"gmv")[-1]).mean() for day in dates]
    text=f"""# Daily forecast replay

## India delivered GMV

|Days|Selected model|MAE ₹|RMSE ₹|WAPE|80% covered|95% covered|
|---|---|---:|---:|---:|---:|---:|
{detail}

The last actual date is {t.index.max().date()}. Forecasts start the next day in this historical simulation. Compare identical horizons. The model comparison file includes all cities, metrics and final-four-origin errors. For India the most frequent selection across metrics and horizons is {winners.model.mode().iloc[0]}. Use the actual coverage above to judge tail risk.

## Observations

{len(t)} continuous days across {p.city.nunique()} cities produced {len(weeks)} Monday weeks. Calendar checks found {p[fc.TOTALS].isna().sum().sum()} missing required cells after absent ad activity was treated as zero. Mean national weekend GMV was ₹{t.loc[t.index.weekday>=5,'gmv'].mean():,.0f} compared with ₹{t.loc[t.index.weekday<5,'gmv'].mean():,.0f} on weekdays. First and last four-week mean daily GMV were ₹{t.gmv.head(28).mean():,.0f} and ₹{t.gmv.tail(28).mean():,.0f}. Peak day was {t.gmv.idxmax().date()} at ₹{t.gmv.max():,.0f}. Mean city-day spend was ₹{p[p.date<p.launch_date].spend.mean():,.0f} before rollout and ₹{p[p.date>=p.launch_date].spend.mean():,.0f} afterwards. Festival and ordinary city-day GMV means were ₹{p[p.is_festival].gmv.mean():,.0f} and ₹{p[~p.is_festival].gmv.mean():,.0f}. Rainfall correlation with raw city-day GMV was {p.rain_mm.corr(p.gmv):.3f}. These unadjusted associations are confounded by city size and timing.

Kolkata seven-day calendar ridge MAE was ₹{misses[0]:,.0f} for Aug 17–23, ₹{misses[1]:,.0f} during Aug 24–30 and ₹{misses[2]:,.0f} for Aug 31–Sep 6. The incident stays in the replay. Outages and rollout shifts make extrapolation particularly risky.

## Validation and uncertainty

Daily conversions use deliveries per session. Failure uses failed attempts per attempt. Weekly rates use pooled counts. The initial training prefix is at least 56 days. Origins advance seven days. Each predicts a full horizon before seeing any outcomes. Candidates repeat the last value, repeat last week, use a trailing 28-day mean, average four matched weekdays, or fit a 56-day ridge regression with weekday indicators and linear trend. Only past targets and deterministic calendar positions enter. Six months cannot identify annual seasonality. No future rainfall, festivals, spend or traffic enter.

Choose lowest mean absolute error on origins fully observed by the first of the final four origins. Report final-four MAE separately. All-origin scores describe replay and include selection folds. WAPE divides total absolute error by total absolute actuals. Rate MAE and RMSE use percentage points. Windows can overlap and errors are dependent.

For each model and lead week, use 80th and 95th empirical absolute-error quantiles rounded up, pooling daily residuals from completed earlier windows. Validate once at least three prior windows have matured. Final bands use all matured errors. Truncate at zero and cap percentage rates at 100. A nominal 95% interval aims to contain 95 of 100 individual future observations. Actual coverage can be lower. Daily bounds cannot be summed into a total interval. Avoid commitments during launches, severe incidents or when validation errors are high. Series with gaps, fewer than 140 days or fewer than 28 positive days in the latest 56 are refused.
"""
    (REPORT/"forecasting_report.md").write_text(text,encoding="utf8")
    return winners


def anomalies():
    x,p=ad.candidates()
    city,cells=ad.investigate(x,p)
    a=ad.detect(x)
    a.to_csv(OUT/"anomaly_alerts.csv",index=False)
    cells[cells.contribution_rank<=3].to_csv(OUT/"anomaly_contributions.csv",index=False)
    # Incident labels are used only after the generic detection pass.
    start=pd.Timestamp("2026-08-24")
    end=start+pd.Timedelta(days=6)
    runs=[]
    for level in [2.5,3.,3.5,4.]:
        alerts=ad.detect(x,level)
        local=alerts[alerts.city.eq("Kolkata")&alerts.date.between(start,end)]
        def delay(metric,segment):
            return (local[(local.metric==metric)&(local.segment==segment)].date.min()-start).days
        runs.append(dict(threshold=level,alerts=len(alerts),repeated=alerts["repeat"].sum(),
            overruns=alerts.metric.eq("overrun").sum(),outside_case=len(alerts)-len(local),
            gmv_delay_days=delay("gmv","City"),payment_delay_days=delay("failure","City"),
            peer_delay_days=delay("failure","android / 7.4.0 / UPI")))
    replay=pd.DataFrame(runs)
    replay.to_csv(OUT/"anomaly_backtest.csv",index=False)
    rec=city[(city.city=="Kolkata")&(city.metric=="failure")&(city.date>=start)].sort_values("date")
    first=rec[rec.score>=3].date.min()
    recovered=rec[(rec.date>first)&(rec.score<3)].iloc[0]
    top=cells[(cells.date.between(start,end))&(cells.city=="Kolkata")].groupby(["platform","app_version","payment_method"])[["failed","attempts","excess_failures"]].sum().sort_values("excess_failures").iloc[-1]
    days=rec[rec.date.between(start,end)]
    summary=replay.iloc[1]
    text=f"""# End-of-day anomaly replay

## Independent validation

The detector uses no fixed incident city, app version or incident calendar. Comparing its output with the known Kolkata case beginning August 24 gives a city GMV detection delay of {summary.gmv_delay_days:.0f} day(s), city payment failure delay of {summary.payment_delay_days:.0f} day(s) and payment cell delay of {summary.peer_delay_days:.0f} day(s). The strongest disjoint cell by excess failures was {' / '.join(top.name)} with {top.failed:.0f} failures in {top.attempts:.0f} attempts. Peak city failure rate was {days.observed.max():.2f}%. The first subsequent city reading below threshold was {recovered.date.date()} at {recovered.observed:.2f}% versus {recovered.expected:.2f}% expected. This supports recovery of the rate. Logs are needed to diagnose the technical cause.

Default thresholds yield {len(a)} alert-days, {int(summary.repeated)} consecutive repeats and {int(summary.overruns)} scheduled campaign overruns. {int(summary.outside_case)} are outside the labelled city-week, an unreviewed pool that includes valid operational breaches. Counts at thresholds 2.5, 3, 3.5 and 4 were {', '.join(map(str,replay.alerts))}. Small budget breaches dominate volume. Filter them separately or increase the warning threshold. No full incident labels exist to estimate precision or recall.

## Rules

Use the median of up to six prior qualifying same weekdays, requiring four nonmissing readings among the previous six observations. Exclude the present date. Dispersion is the greater of 1.4826 MAD and a relative floor (city GMV 5.5%, AOV 3.5%, spend and checkout rates 10%, segment GMV 12%, remaining series 5%). Percentages also use a binomial noise floor with variance multiplied by 1.25. Click attribution allows multiple deliveries, so the proportion approximation is heuristic. Trigger on declines in GMV, orders, sessions, conversion, AOV, spend, CTR or credited orders per click, and increases in failed or cancelled shares. Credit waits one day for matching. Missing observations and zero denominators do not trigger alerts.

Require 100 city attempts or deliveries for order metrics, 500 sessions, 1,000 ad impressions or 150 clicks as appropriate. Segment GMV requires 40 cuisine or 15 restaurant attempts. For each city and date, compare platform × version × method to all remaining attempts in that city with a half-count correction. Require 40 cell attempts, 100 peers, six failures and four percentage points excess. This supports new releases. Any scheduled positive-cap breach scores 3 plus 10 times relative overrun. This is a policy score. Default warning is 3 and critical is 5. IDs are unique per date, city, metric and segment. Repeats on adjacent dates remain visible.

## Triage

City diagnostics compare sessions, deliveries per session, AOV, cancellations and payment failures with historical baselines. Payment cells rank observed failures minus attempts times historical city failure rate. Review restaurant coverage within each cell. Do not add overlapping restaurant counts, parent alerts or multiple metric impacts. Impact is a deviation in native units or excess events for rates, not proven lost revenue. No notifications are sent.
"""
    (REPORT/"anomaly_detection_report.md").write_text(text,encoding="utf8")
    return replay


if __name__=="__main__":
    print(budget()[0])
    print(forecasts().shape)
    print(anomalies())

