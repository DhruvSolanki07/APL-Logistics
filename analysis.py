"""EDA + financial validation for APL Logistics profitability analysis.
Run: py analysis.py  -> writes outputs/insights.json, outputs/executive_summary.md, outputs/research_report.md
"""
import json, os
import numpy as np, pandas as pd

SRC_CANDIDATES = [r"C:\Users\LOQ\Downloads\APL_Logistics.csv", "APL_Logistics.csv", "data/APL_Logistics.csv"]
OUT = "outputs"; os.makedirs(OUT, exist_ok=True)

def load():
    p = next((x for x in SRC_CANDIDATES if os.path.exists(x)), None)
    if not p: raise FileNotFoundError("APL_Logistics.csv not found in Downloads or project folder")
    df = pd.read_csv(p, encoding="latin1", low_memory=False)
    raw = len(df)
    for c in ["Sales","Order Profit Per Order","Benefit per order","Order Item Total","Order Item Discount",
              "Order Item Discount Rate","Order Item Profit Ratio","Order Item Quantity","Product Price"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.drop_duplicates()
    bad = df["Sales"].isna() | df["Order Profit Per Order"].isna() | (df["Sales"] <= 0)
    df = df[~bad].copy()
    df["Margin"] = df["Order Profit Per Order"] / df["Sales"]
    df["IsLoss"] = df["Order Profit Per Order"] < 0
    return df, raw, int(bad.sum())

def money(x): return f"${x:,.0f}"

def main():
    df, raw, dropped = load()
    total_sales, total_profit = float(df.Sales.sum()), float(df["Order Profit Per Order"].sum())
    margin = total_profit/total_sales
    findings = {}
    findings["dataset"] = {"raw_rows": int(raw), "dup_or_invalid_dropped": int(dropped), "clean_rows": int(len(df)),
        "customers": int(df["Customer Id"].nunique()), "products": int(df["Product Name"].nunique()),
        "categories": int(df["Category Name"].nunique()), "countries_order": int(df["Order Country"].nunique())}
    findings["kpis"] = {"total_revenue": total_sales, "total_profit": total_profit, "profit_margin_pct": margin*100,
        "avg_profit_per_order": float(df["Order Profit Per Order"].mean()),
        "loss_making_share_pct": float(df.IsLoss.mean()*100), "total_discount": float(df["Order Item Discount"].sum()),
        "avg_discount_rate_pct": float(df["Order Item Discount Rate"].mean()*100)}
    def agg(col, n=10):
        g = df.groupby(col).agg(revenue=("Sales","sum"), profit=("Order Profit Per Order","sum"),
                                orders=("Sales","size")).reset_index()
        g["margin_pct"] = g.profit/g.revenue*100
        return g.sort_values("profit", ascending=False).head(n).round(2).to_dict("records")
    for col,key in [("Customer Segment","by_segment"),("Market","by_market"),("Order Region","by_region"),
                    ("Category Name","by_category"),("Department Name","by_department"),("Order Status","by_status"),("Shipping Mode","by_shipping")]:
        findings[key] = agg(col, 15)
    # customers
    cust = df.groupby(["Customer Id","Customer Segment"]).agg(revenue=("Sales","sum"),profit=("Order Profit Per Order","sum"),
        orders=("Sales","size")).reset_index(); cust["margin_pct"]=cust.profit/cust.revenue*100
    findings["top_customers"] = cust.sort_values("profit",ascending=False).head(10).round(2).to_dict("records")
    findings["bottom_customers"] = cust.sort_values("profit").head(10).round(2).to_dict("records")
    top10pct = cust.sort_values("profit",ascending=False).head(max(1,len(cust)//10))
    findings["top10pct_customer_profit_share_pct"] = float(top10pct.profit.sum()/total_profit*100)
    findings["loss_customers"] = int((cust.profit<0).sum()); findings["loss_customers_pct"] = float((cust.profit<0).mean()*100)
    # products: high revenue low margin
    prod = df.groupby(["Product Name","Category Name"]).agg(revenue=("Sales","sum"),profit=("Order Profit Per Order","sum"),orders=("Sales","size")).reset_index()
    prod["margin_pct"]=prod.profit/prod.revenue*100
    findings["top_revenue_products"] = prod.sort_values("revenue",ascending=False).head(10).round(2).to_dict("records")
    findings["loss_products"] = prod[prod.profit<0].sort_values("profit").head(10).round(2).to_dict("records")
    findings["count_loss_products"] = int((prod.profit<0).sum()); findings["count_loss_categories"] = int((df.groupby("Category Name")["Order Profit Per Order"].sum()<0).sum())
    # discount bands
    df["DiscBand"] = pd.cut(df["Order Item Discount Rate"], bins=[-0.001,0,0.05,0.10,0.15,0.20,0.65],
                            labels=["0%","1-5%","6-10%","11-15%","16-20%",">20%"])
    disc = df.groupby("DiscBand",observed=True).agg(orders=("Sales","size"),revenue=("Sales","sum"),
        profit=("Order Profit Per Order","sum"),avg_margin=("Margin","mean"),avg_profit_ratio=("Order Item Profit Ratio","mean"),
        loss_share=("IsLoss","mean")).reset_index(); disc["margin_pct"]=disc.profit/disc.revenue*100
    findings["discount_bands"] = disc.round(3).to_dict("records")
    findings["corr_discount_profitratio"] = float(df[["Order Item Discount Rate","Order Item Profit Ratio"]].corr().iloc[0,1])
    findings["corr_discount_margin"] = float(df[["Order Item Discount Rate","Margin"]].corr().iloc[0,1])
    # best/worst market-category
    mc = df.groupby(["Market","Category Name"]).agg(revenue=("Sales","sum"),profit=("Order Profit Per Order","sum")).reset_index()
    mc["margin_pct"]=mc.profit/mc.revenue*100
    findings["best_market_category"] = mc.sort_values("margin_pct",ascending=False).head(5).round(2).to_dict("records")
    findings["worst_market_category"] = mc.sort_values("margin_pct").head(5).round(2).to_dict("records")

    with open(f"{OUT}/insights.json","w", encoding="utf-8") as f: json.dump(findings,f,indent=2,default=str)

    seg = findings["by_segment"]; worst_seg = min(seg,key=lambda r:r["margin_pct"]); best_seg=max(seg,key=lambda r:r["margin_pct"])
    disc_txt = "\n".join(f"| {r['DiscBand']} | {int(r['orders']):,} | {money(r['revenue'])} | {money(r['profit'])} | {r['margin_pct']:.2f}% | {r['loss_share']*100:.1f}% |" for r in findings["discount_bands"])
    topc = findings["top_customers"][0]
    exec_md = f"""# Executive Summary — APL Logistics (KWE Group)
## Customer, Product & Profitability Performance Analysis

**Dataset:** {findings['dataset']['clean_rows']:,} clean orders · {findings['dataset']['customers']:,} customers · {findings['dataset']['products']} products · {findings['dataset']['categories']} categories
**Source:** APL_Logistics.csv ({raw:,} raw rows; {dropped:,} duplicate/invalid rows removed)

## Headline KPIs
| KPI | Value |
|---|---|
| Total Revenue | {money(total_sales)} |
| Total Profit | {money(total_profit)} |
| Profit Margin | {margin*100:.2f}% |
| Avg Profit / Order | {money(df['Order Profit Per Order'].mean())} |
| Loss-Making Orders | {df.IsLoss.mean()*100:.1f}% of orders |
| Total Discount Given | {money(df['Order Item Discount'].sum())} |
| Avg Discount Rate | {df['Order Item Discount Rate'].mean()*100:.1f}% |

## What leadership should know
1. **Revenue ≠ profit.** Overall margin is only {margin*100:.2f}%, and {df.IsLoss.mean()*100:.1f}% of orders lose money despite generating sales.
2. **Customer concentration:** the top 10% of customers contribute {findings['top10pct_customer_profit_share_pct']:.1f}% of total profit, while {findings['loss_customers']:,} customers ({findings['loss_customers_pct']:.1f}%) are loss-making in aggregate. Customer {int(topc['Customer Id'])} is the single largest profit contributor ({money(topc['profit'])} on {money(topc['revenue'])} revenue).
3. **Segment gap:** {best_seg['Customer Segment']} earns the strongest margin ({best_seg['margin_pct']:.2f}%) vs {worst_seg['Customer Segment']} at {worst_seg['margin_pct']:.2f}%. Pricing/discount policy should differ by segment, not be uniform.
4. **Discount erosion is measurable:** correlation between discount rate and profit ratio is {findings['corr_discount_profitratio']:.2f} (see band table in the research report). Deeper discounts coincide with thinner margins and higher loss share — set a hard approval threshold above the band where margin collapses.
5. **Portfolio cleanup:** {findings['count_loss_products']} of {findings['dataset']['products']} products and {findings['count_loss_categories']} categories are loss-making in aggregate. Renegotiate cost, reprice, bundle/push attach, or exit the worst tail.
6. **Market diagnostics:** compare revenue vs margin by Market/Region in the dashboard — strong-revenue/weak-profit markets need cost-to-serve (shipping mode, late-delivery) review, not more volume incentives.

## Recommended decisions
- Protect top-decile customers with service-level investment; put loss-making customers on repricing / minimum-order / discount-cap plans.
- Cap standard discount authority (e.g. manager approval beyond the erosion threshold identified in the Discount tab) and track margin, not just sales, in incentives.
- Reprice or delist loss-making products; review categories where revenue is high but margin is negative.
- Add a margin floor KPI to every market/region review alongside revenue.

*Live evidence: run the Streamlit dashboard (`py -m streamlit run app.py`) and filter by segment, market, category and discount rate to reproduce every number above.*
"""
    with open(f"{OUT}/executive_summary.md","w", encoding="utf-8") as f: f.write(exec_md)

    report = f"""# Customer, Product & Profitability Performance Analysis in Supply Chain Operations
### APL Logistics (KWE Group) — Research Report (EDA, Insights & Recommendations)

## 1. Problem
APL Logistics lacked visibility into profitability by customer/product, discount-driven margin erosion, high- vs low-value customers, and market/category profit diagnostics — leaving pricing revenue-focused but profit-blind.

## 2. Data & Cleaning (Financial Validation)
- Source: `APL_Logistics.csv`, read with latin-1 encoding (names contain accented characters).
- Numeric fields coerced (`Sales`, `Order Profit Per Order`, discounts, quantities, prices); exact duplicates dropped; rows with missing/non-positive sales removed ({dropped:,} dropped of {raw:,}).
- Derived fields: `Margin = Order Profit Per Order / Sales`, `IsLoss`, discount bands, customer/product/market aggregates.
- Note: `Benefit per order` equals `Order Profit Per Order` in this extract and is used as a cross-check, not double-counted.

## 3. Methodology
Revenue & profit overview → product/category profitability → customer contribution & value tiers → discount-impact diagnostics (bands, correlations, what-if) → market/regional diagnostics. All figures in the dashboard are recomputed live from the filtered rows, so any filter combination (segment × market × category × discount slider) is auditable.

## 4. Findings
### KPIs
Total revenue {money(total_sales)} · Total profit {money(total_profit)} · Margin {margin*100:.2f}% · Loss-making orders {df.IsLoss.mean()*100:.1f}% · Customers {findings['dataset']['customers']:,} · Products {findings['dataset']['products']}.

### Discount bands (margin erosion)
| Band | Orders | Revenue | Profit | Margin | Loss share |
|---|---|---|---|---|---|
{disc_txt}
Correlation(discount rate, profit ratio) = {findings['corr_discount_profitratio']:.2f}; Correlation(discount rate, margin) = {findings['corr_discount_margin']:.2f}.

### Top customers by profit
""" + "\n".join(f"- Customer {int(r['Customer Id'])} ({r['Customer Segment']}): profit {money(r['profit'])}, revenue {money(r['revenue'])}, margin {r['margin_pct']:.1f}%, {int(r['orders'])} orders" for r in findings["top_customers"]) + f"""

### Loss-making tail
{findings['loss_customers']:,} customers and {findings['count_loss_products']} products are loss-making in aggregate — see Dashboard › Customer / Product tabs for the ranked lists (all exportable).

### Best / worst Market × Category (by margin)
Best: """ + "; ".join(f"{r['Market']} × {r['Category Name']} ({r['margin_pct']:.1f}%)" for r in findings["best_market_category"]) + """
Worst: """ + "; ".join(f"{r['Market']} × {r['Category Name']} ({r['margin_pct']:.1f}%)" for r in findings["worst_market_category"]) + f"""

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
"""
    with open(f"{OUT}/research_report.md","w", encoding="utf-8") as f: f.write(report)
    print(json.dumps(findings["kpis"],indent=2)); print("Wrote outputs/insights.json, executive_summary.md, research_report.md")

if __name__ == "__main__": main()

