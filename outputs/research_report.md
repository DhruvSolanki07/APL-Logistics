# Customer, Product & Profitability Performance Analysis in Supply Chain Operations
### APL Logistics (KWE Group) — Research Report (EDA, Insights & Recommendations)

## 1. Problem
APL Logistics lacked visibility into profitability by customer/product, discount-driven margin erosion, high- vs low-value customers, and market/category profit diagnostics — leaving pricing revenue-focused but profit-blind.

## 2. Data & Cleaning (Financial Validation)
- Source: `APL_Logistics.csv`, read with latin-1 encoding (names contain accented characters).
- Numeric fields coerced (`Sales`, `Order Profit Per Order`, discounts, quantities, prices); exact duplicates dropped; rows with missing/non-positive sales removed (0 dropped of 180,519).
- Derived fields: `Margin = Order Profit Per Order / Sales`, `IsLoss`, discount bands, customer/product/market aggregates.
- Note: `Benefit per order` equals `Order Profit Per Order` in this extract and is used as a cross-check, not double-counted.

## 3. Methodology
Revenue & profit overview → product/category profitability → customer contribution & value tiers → discount-impact diagnostics (bands, correlations, what-if) → market/regional diagnostics. All figures in the dashboard are recomputed live from the filtered rows, so any filter combination (segment × market × category × discount slider) is auditable.

## 4. Findings
### KPIs
Total revenue $36,784,734 · Total profit $3,966,903 · Margin 10.78% · Loss-making orders 18.7% · Customers 20,652 · Products 118.

### Discount bands (margin erosion)
| Band | Orders | Revenue | Profit | Margin | Loss share |
|---|---|---|---|---|---|
| 0% | 10,028 | $2,042,369 | $267,412 | 13.09% | 18.4% |
| 1-5% | 50,143 | $10,215,746 | $1,171,682 | 11.47% | 18.7% |
| 6-10% | 40,116 | $8,173,852 | $926,512 | 11.34% | 18.4% |
| 11-15% | 30,087 | $6,131,787 | $625,339 | 10.20% | 18.9% |
| 16-20% | 40,116 | $8,176,658 | $784,061 | 9.59% | 19.1% |
| >20% | 10,029 | $2,044,322 | $191,897 | 9.39% | 18.5% |
Correlation(discount rate, profit ratio) = -0.00; Correlation(discount rate, margin) = -0.02.

### Top customers by profit
- Customer 2641 (Consumer): profit $2,442, revenue $9,131, margin 26.7%, 43 orders
- Customer 1657 (Consumer): profit $2,197, revenue $9,224, margin 23.8%, 42 orders
- Customer 9833 (Consumer): profit $1,938, revenue $6,059, margin 32.0%, 24 orders
- Customer 2626 (Consumer): profit $1,929, revenue $6,274, margin 30.7%, 27 orders
- Customer 5004 (Home Office): profit $1,918, revenue $8,165, margin 23.5%, 45 orders
- Customer 3735 (Corporate): profit $1,906, revenue $6,019, margin 31.7%, 27 orders
- Customer 749 (Consumer): profit $1,855, revenue $7,649, margin 24.2%, 38 orders
- Customer 5560 (Corporate): profit $1,831, revenue $6,528, margin 28.1%, 29 orders
- Customer 10967 (Consumer): profit $1,822, revenue $5,734, margin 31.8%, 27 orders
- Customer 5053 (Corporate): profit $1,813, revenue $7,411, margin 24.5%, 33 orders

### Loss-making tail
4,069 customers and 3 products are loss-making in aggregate — see Dashboard › Customer / Product tabs for the ranked lists (all exportable).

### Best / worst Market × Category (by margin)
Best: Africa × Tennis & Racquet (23.3%); Pacific Asia × Cameras  (22.3%); LATAM × Soccer (20.4%); Europe × Baby  (20.4%); USCA × Trade-In (19.6%)
Worst: LATAM × As Seen on  TV! (-5.2%); Africa × Boxing & MMA (-2.9%); Africa × Fitness Accessories (0.1%); Europe × Strength Training (0.5%); Africa × Golf Shoes (0.5%)

## 5. Recommendations
1. Segment-based discount authority with a margin floor; approval required beyond the erosion band.
2. Customer value tiers (Champions / Core / At-Risk / Loss-Making) driving service, pricing and retention plays.
3. Product/category repricing, bundling or exit for the loss-making tail; protect high-margin categories in promotions.
4. Market playbooks: fix cost-to-serve (shipping mode, late delivery) where revenue is strong but profit is weak.
5. Incentivise profit & margin, not revenue alone; add Customer Value Index and Category Margin to monthly reviews.

## 6. Limitations
Order-level extract without explicit cost breakdown (freight, warehousing) or dates, so trend-over-time and causal discount effects are indicative, not causal. What-if discount maths assumes price/qty unchanged and the extra discount flows 1:1 against profit — a directional planning model, not a forecast.

## 7. Deliverables
- Streamlit dashboard: `app.py` (this project)
- This report: `outputs/research_report.md` · Executive summary: `outputs/executive_summary.md` · Machine-readable KPIs: `outputs/insights.json`
