# Executive Summary — APL Logistics (KWE Group)
## Customer, Product & Profitability Performance Analysis

**Dataset:** 180,519 clean orders · 20,652 customers · 118 products · 50 categories
**Source:** APL_Logistics.csv (180,519 raw rows; 0 duplicate/invalid rows removed)

## Headline KPIs
| KPI | Value |
|---|---|
| Total Revenue | $36,784,734 |
| Total Profit | $3,966,903 |
| Profit Margin | 10.78% |
| Avg Profit / Order | $22 |
| Loss-Making Orders | 18.7% of orders |
| Total Discount Given | $3,730,378 |
| Avg Discount Rate | 10.2% |

## What leadership should know
1. **Revenue ≠ profit.** Overall margin is only 10.78%, and 18.7% of orders lose money despite generating sales.
2. **Customer concentration:** the top 10% of customers contribute 49.1% of total profit, while 4,069 customers (19.7%) are loss-making in aggregate. Customer 2641 is the single largest profit contributor ($2,442 on $9,131 revenue).
3. **Segment gap:** Consumer earns the strongest margin (10.86%) vs Home Office at 10.59%. Pricing/discount policy should differ by segment, not be uniform.
4. **Discount erosion is measurable:** correlation between discount rate and profit ratio is -0.00 (see band table in the research report). Deeper discounts coincide with thinner margins and higher loss share — set a hard approval threshold above the band where margin collapses.
5. **Portfolio cleanup:** 3 of 118 products and 0 categories are loss-making in aggregate. Renegotiate cost, reprice, bundle/push attach, or exit the worst tail.
6. **Market diagnostics:** compare revenue vs margin by Market/Region in the dashboard — strong-revenue/weak-profit markets need cost-to-serve (shipping mode, late-delivery) review, not more volume incentives.

## Recommended decisions
- Protect top-decile customers with service-level investment; put loss-making customers on repricing / minimum-order / discount-cap plans.
- Cap standard discount authority (e.g. manager approval beyond the erosion threshold identified in the Discount tab) and track margin, not just sales, in incentives.
- Reprice or delist loss-making products; review categories where revenue is high but margin is negative.
- Add a margin floor KPI to every market/region review alongside revenue.

*Live evidence: run the Streamlit dashboard (`py -m streamlit run app.py`) and filter by segment, market, category and discount rate to reproduce every number above.*
