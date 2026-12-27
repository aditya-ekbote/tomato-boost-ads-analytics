# Leadership introduction and live demonstration

## Two-minute introduction

“Tomato sells Boost through paid clicks. Sales reports a three-times return, but restaurant owners are asking a different question. How many customers would have ordered anyway?

I started with the underlying transactions. Across nine cities, restaurants paid ₹7.77 million for clicks. A transparent 24-hour attribution rule credits ₹24.29 million in delivered sales. That is just over three rupees per rupee spent. It tells us which orders followed a click.

To estimate additional demand, I used the staggered rollout. Four cities received Boost before five others. I compared their changes over the same weeks, including restaurants that never advertised. In that matched period the attributed return was 2.994 times. The estimated additional return was 0.528 times.

Why am I cautious? There were only nine cities. Their earlier trends differed enough that a comparison before launch produced a similar gap. The uncertainty range includes both a loss and a gain. I would separate attributed sales from measured lift in every advertiser report and run a randomized holdout before changing prices.

The project also uncovered a reliability issue. National sales rose during week 21, but Kolkata lost about one fifth of its weekly GMV. Most of the decline came from fewer sessions becoming deliveries. One Android version had 606 UPI failures in 940 attempts. The following week the failure count returned close to normal. That is a strong reason to inspect payment logs.

I’ll show how the dashboards and analyst reproduce these conclusions, then how teams can test budget shifts, forecast with uncertainty and detect the next incident.”

## Five-minute demonstration

Prepare the local launcher, both dashboard tabs, the [API docs](http://127.0.0.1:8000/docs) and the [first-pass error](../reports/ai_error_analysis_initial.md). Leave internal filters reset. Keep the [screenshot set](screenshots/) available if the browser is slow.

| Time | Action | What to say |
|---|---|---|
| 0:00–0:35 | Overview, then Advertising | Point to 411 advertisers, ₹7.77 million spend, 3.124× credit and 0.528× study estimate. Explain that the overview covers different scopes. |
| 0:35–1:30 | Incrementality | Show 2.994× versus 0.528× over the same window. Point to the interval crossing zero, the pre-launch differences and sensitivity table. |
| 1:30–2:15 | Week 21 | Compare India with Kolkata. Expand the payment table. Show 606/940 failures, recovery and the conversion contribution. State what logs are missing. |
| 2:15–2:45 | Restaurant tab | Show the server-selected identity, spend per attributed delivery, weekly trend and attribution caveat. Explain why the demo has no account switcher. |
| 2:45–3:40 | AI analyst | Ask “Top 5 cities by CTR”. Open results and SQL. Ask “Show sales” and “Delete all orders”. Show case 30 from the error record and rerun its question. |
| 3:40–4:05 | Budget Optimiser | Keep Balanced and click Run optimisation. Explain the transfer between campaigns, fixed spend and absence of guaranteed lift. |
| 4:05–4:25 | Forecasting | Select India GMV and 14 days. Point to the 80% and 95% bands and measured coverage. |
| 4:25–4:50 | Anomaly Monitor | Select Kolkata and failure. Choose the highest-score checkout cell. Show the date, peer comparison and affected restaurants. |
| 4:50–5:00 | Executive page two | Ask for holdout approval and payment logs. Defer broad price changes. |

If Gemini is unavailable, demonstrate the named metric examples and disclose that the hosted route is offline. Avoid showing environment files or terminal credentials.
