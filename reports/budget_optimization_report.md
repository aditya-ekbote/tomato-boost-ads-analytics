# Boost budget simulator

## Decision

Use a small randomized pilot before changing budgets. Among 396 qualifying campaigns the baseline was ₹7,345,075.71 of ₹7,774,394.02 in recorded charges. The balanced GMV simulation moves ₹527,640.03, with modelled changes of ₹1,025,858 attributed GMV and 1,255.0 credited orders. Largest reduction is CMP0033 (₹-7,887.75) and largest increase is CMP0161 (+₹8,095.99). These estimates depend on the assumptions below. They cannot measure incremental returns.

## Population and constraints

The replay uses observed scheduled campaign days from 2026-05-29 through 2026-10-03. The final day is reserved for 24-hour follow-up. Credits use the existing last-click proxy by click date. Records with missing, negative or duplicate day inputs are excluded. The weekly file groups by campaign, owner, city, cuisine and Monday. CTR and attributed orders per click are percentages. Undefined ratios are blank. Coverage measures observed eligible days divided by selected calendar days, including days before launch.

Default minimums are 14 observed days, two weeks with positive spend and 100 clicks. 15 scheduled campaigns fall outside the eligible pool, including campaigns above their combined caps. Excluded spend stays outside the simulation. The budget input applies only to the eligible pool. Each cap sums recorded daily limits over those days. A feasible implementation spreads the recommendation evenly over those same days because each campaign has a constant daily cap. No activity outside this period is assumed. A cap is permission to spend, not proof of demand. Current spend is actual and can differ from a custom scenario budget.

## Model

0 of 411 campaigns changed daily cap within schedule. Median observed history was 10 weekly buckets. There is no randomized response variation here. Spend and demand move together. The model therefore imposes diminishing returns as a sensitivity assumption.

Blend campaign yield with pooled yield using click weight n/(n+300). Maximise attributed GMV or attributed orders. At fixed spend the corresponding ratio objectives give identical rankings. Each rupee up to baseline receives full blended marginal yield, the next 10% receives 80%, and the rest receives 55%. Apply marginal changes to actual outcomes with a zero floor. This floor affects reporting when sparse campaigns have very few orders. Ranking optimises the piecewise surrogate. Allocate compulsory floors first and fill highest-yield marginal blocks in paise. Decreasing slopes make this optimal for the separable surrogate. Caps combine the campaign limit, a 10% portfolio concentration default and the tighter of the user change limit and the profile limit (10%, 20%, 35%). Report infeasibility rather than relaxing constraints. Moved spend is the smaller of increases and reductions. Net budget change is separate. Spend-weighted weekly ROAS standard deviation indicates exposure to volatility, not a confidence interval.

## Chronological stability

Training stopped two days before 2026-09-06, reserving a full day for credit. Of 394 training campaigns, 335 had later eligible results (at least 7 days, 30 clicks and two active weeks). Training score versus later ROAS rank correlation was 0.927. Later median ROAS was 4.26× for proposed increases and 1.29× for reductions. This is conditional on surviving campaigns and historical allocations. No counterfactual spend was observed. Randomize small shifts among comparable campaigns, measure total deliveries and GMV with controls, and monitor cross-restaurant substitution before scaling.
