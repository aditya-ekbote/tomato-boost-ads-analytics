# Daily forecast replay

## India delivered GMV

|Days|Selected model|MAE ₹|RMSE ₹|WAPE|80% covered|95% covered|
|---|---|---:|---:|---:|---:|---:|
|7|Calendar ridge|70,138|128,182|2.87%|73.3%|90.5%|
|14|Calendar ridge|71,561|132,254|2.92%|70.9%|91.8%|
|28|Calendar ridge|73,153|137,313|2.98%|65.5%|89.7%|

The last actual date is 2026-10-04. Forecasts start the next day in this historical simulation. Compare identical horizons. The model comparison file includes all cities, metrics and final-four-origin errors. For India the most frequent selection across metrics and horizons is Calendar ridge. Use the actual coverage above to judge tail risk.

## Observations

182 continuous days across 9 cities produced 26 Monday weeks. Calendar checks found 0 missing required cells after absent ad activity was treated as zero. Mean national weekend GMV was ₹2,851,906 compared with ₹2,245,610 on weekdays. First and last four-week mean daily GMV were ₹2,347,129 and ₹2,460,493. Peak day was 2026-08-15 at ₹3,909,262. Mean city-day spend was ₹0 before rollout and ₹9,103 afterwards. Festival and ordinary city-day GMV means were ₹407,206 and ₹267,048. Rainfall correlation with raw city-day GMV was 0.073. These unadjusted associations are confounded by city size and timing.

Kolkata seven-day calendar ridge MAE was ₹14,858 for Aug 17–23, ₹58,083 during Aug 24–30 and ₹15,071 for Aug 31–Sep 6. The incident stays in the replay. Outages and rollout shifts make extrapolation particularly risky.

## Validation and uncertainty

Daily conversions use deliveries per session. Failure uses failed attempts per attempt. Weekly rates use pooled counts. The initial training prefix is at least 56 days. Origins advance seven days. Each predicts a full horizon before seeing any outcomes. Candidates repeat the last value, repeat last week, use a trailing 28-day mean, average four matched weekdays, or fit a 56-day ridge regression with weekday indicators and linear trend. Only past targets and deterministic calendar positions enter. Six months cannot identify annual seasonality. No future rainfall, festivals, spend or traffic enter.

Choose lowest mean absolute error on origins fully observed by the first of the final four origins. Report final-four MAE separately. All-origin scores describe replay and include selection folds. WAPE divides total absolute error by total absolute actuals. Rate MAE and RMSE use percentage points. Windows can overlap and errors are dependent.

For each model and lead week, use 80th and 95th empirical absolute-error quantiles rounded up, pooling daily residuals from completed earlier windows. Validate once at least three prior windows have matured. Final bands use all matured errors. Truncate at zero and cap percentage rates at 100. A nominal 95% interval aims to contain 95 of 100 individual future observations. Actual coverage can be lower. Daily bounds cannot be summed into a total interval. Avoid commitments during launches, severe incidents or when validation errors are high. Series with gaps, fewer than 140 days or fewer than 28 positive days in the latest 56 are refused.
