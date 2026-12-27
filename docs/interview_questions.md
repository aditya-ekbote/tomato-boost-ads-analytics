# Interview preparation

## Twenty technical questions

1. **Why use several fact tables?** An attempt, a click, an impression summary and a session summary have different grains. A single wide table would multiply events. Shared city, date, restaurant and campaign dimensions support compatible comparisons.

2. **What are the primary keys?** Orders use order ID and clicks use click ID. Impressions use campaign and date. Sessions use city, date, platform and app version. Tests check both single and composite uniqueness.

3. **How did you resolve duplicate orders?** I normalized known city aliases and reconciled a known customer ID only when the paired record was missing it. The 1,200 repeated IDs then agreed. A remaining disagreement blocks the build.

4. **How do you avoid inflated spend?** I sum click charges independently by campaign and day before joining impression totals. Credited orders are aggregated to the required grain. Raw cost is never summed from a repeated order join.

5. **Why a last-click rule?** No direct attribution key or official window was supplied. I use the same customer and restaurant, a strictly earlier click within 24 hours and no tied latest timestamp. The answer table shows alternative windows.

6. **How did you check the attribution SQL?** The main query ranks candidate clicks. The independent bridge groups simultaneous clicks and uses a temporal ASOF join. I compare credited deliveries, distinct clicks, customers and value.

7. **How do you handle null customer IDs?** Keep all 397 clean attempts, including 382 deliveries, in eligible aggregate totals. Never treat two missing IDs as a match.

8. **Why do Q4 and Q8 have different conversion numerators?** Q4 counts 42,150 distinct clicks with a delivery. Q8 counts 42,176 attributed orders. Multiple orders can follow one click.

9. **How is CTR weighted?** Divide summed recorded clicks by summed served impressions. An unweighted average of campaign CTRs would give small campaigns excessive influence.

10. **Why compare cities rather than advertisers?** Voluntary buyers may already be growing faster. City rollout offers a comparison less dependent on merchant selection and captures shifts between restaurants within the same city.

11. **Why exclude two weeks?** Clicks appeared before official launch dates. Removing May 25–31 and July 20–26 keeps the baseline and comparison windows clear of those exposures.

12. **What does parallel trends mean?** Without the rollout, the groups would have changed similarly. A large pre-launch placebo gap makes that assumption questionable even when individual tests lack power.

13. **Why not calculate standard errors over every order?** Exposure changes at city level. Treating hundreds of thousands of orders as independent rollout assignments would overstate precision. Welch intervals compare four and five city changes.

14. **What would change your confidence in lift?** A preregistered randomized holdout with adequate power, consistent pre-period performance, strong exposure separation and little spillover. Track all deliveries and contribution, including organic outcomes.

15. **How does the GMV decomposition work?** Sessions times deliveries per session times delivered GMV per delivery is exact. I change factors in all six orders and average the contributions so they reconcile without choosing an arbitrary ordering.

16. **How does the analyst avoid invented SQL?** Local rules or a schema-constrained provider identify intent. Python verifies the plan, owns the SQL expressions and checks the parsed query. DuckDB runs read-only with restrictions and a result cap.

17. **How did you evaluate unfamiliar language?** Sixty independent prompts have separate expected results and reference SQL. The initial run passed 58. A preposition and an estimation verb triggered two incorrect clarifications. The post-fix result reuses those questions.

18. **How do you enforce allocation constraints?** Allocate minimums in paise, sort remaining marginal blocks by estimated yield, then fill within campaign capacity, movement and concentration limits. Return infeasibility when the target cannot fit.

19. **How do you avoid forecast leakage?** Each rolling origin sees only earlier target values and deterministic calendar positions. Interval calibration uses completed earlier windows. No future weather or traffic is supplied.

20. **How do you detect a problem on a new app version?** Compare a volume-qualified platform, version and method cell with other attempts in the same city that day. The peer rule works before a release has its own weekday history.

## Ten business questions

1. **Can Sales defend 3×?** As a rough attribution description under the stated rule, yes. The exact Sales calculation remains unverified. Do not promise three rupees of new sales per rupee spent.

2. **Did Boost create any new orders?** The estimate is 1,515 additional deliveries, but the approximate interval ranges from −333 to 3,363. The evidence remains inconclusive.

3. **Does a 0.528× estimate mean Boost lost money?** No direct profitability conclusion is possible. Delivered item value excludes margin information, the causal estimate is uncertain and platform and restaurant economics differ.

4. **Are ads taking credit for organic demand?** They can. The gap between attributed and estimated incremental returns supports investigation. It cannot measure the exact number of organic orders credited.

5. **Should we raise or cut prices?** Keep the current schedule while testing capped bids or alternative click prices against controls. Require acceptable incremental contribution after costs before expansion.

6. **Whom should we target first?** Test new or lapsed customers separately from frequent repeat buyers. Treat lower organic purchase probability as a hypothesis and measure cross-restaurant substitution.

7. **Why did the national dashboard miss Kolkata?** The other eight cities gained ₹510,912 together and offset the ₹396,176 local decline. Monitor city and checkout segments alongside national totals.

8. **What should Product investigate first?** Android 7.4.0 UPI requests, release timing, gateway responses and retries. Compare with 7.3.5 and other payment methods before assigning technical responsibility.

9. **How much budget should we move?** The balanced scenario reallocates ₹527,640 across the eligible portfolio. Use it to design a smaller randomized pilot. It is not an authorization to move that amount.

10. **What should leadership approve today?** Transparent attribution labels, a powered holdout and a checkout monitoring owner. Set a decision gate on incremental contribution and payment reliability before broader rollout.
