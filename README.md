# 🚚 APL Logistics — Customer, Product & Profitability Performance Analysis

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Interactive_Charts-3F4F75?logo=plotly&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-EDA-150458?logo=pandas&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

**Profitability Intelligence dashboard for APL Logistics (KWE Group)** — a full-scale, interactive
Streamlit analytics project on `APL_Logistics.csv` (180,519 orders, 20,652 customers, 118 products):
which customers, products, categories, markets and discount policies *truly* generate profit — not just revenue.

## 📸 Screenshots

| Command Center — margin gauge, donut, sunburst explorer | Customer Value — tiers, top/bottom customers |
|---|---|
| ![Command Center](screenshots/01-command-center.png) | ![Customer Value](screenshots/02-customer-value.png) |

| Product & Category — treemap & margin heatmaps | Discount Analyzer — margin erosion by discount band |
|---|---|
| ![Product & Category](screenshots/03-product-category.png) | ![Discount Analyzer](screenshots/04-discount-analyzer.png) |

| Markets & Regions — sunburst Market › Region › Category |
|---|
| ![Markets & Regions](screenshots/05-markets-regions.png) |

> Deep-link any page: `http://localhost:8501/?page=customer|product|discount|markets`
> (re-capture screenshots anytime with `py scripts/take_screenshots.py` while the app is running).

## 📄 Research paper (PDF)
**[APL_Logistics_Research_Paper.pdf](paper/APL_Logistics_Research_Paper.pdf)** — 9-page paper covering the
problem statement, dataset & financial validation, five-stage methodology, all profitability findings
(customer, product, discount, market), dashboard design with screenshots, recommendations, limitations
and references. Regenerate anytime with `py scripts/build_research_paper.py`.

## 🔑 Key findings (from the data)

| KPI | Value |
|---|---|
| Total Revenue | $36,784,734 |
| Total Profit | $3,966,903 |
| Profit Margin | **10.8%** |
| Loss-making orders | **18.7%** (33,784 orders) |
| Discount given | $3,730,378 (avg 10.2% rate) |
| Top-10% customers' profit share | 49.1% |

High sales ≠ high profit: nearly 1 in 5 orders loses money, the top decile of customers drives ~half of
profit, and deeper discounts systematically coincide with thinner margins — the dashboard quantifies all of it live.

## 🛠️ Tech stack
Python · Streamlit · Plotly (sunburst, treemap, gauge, heatmaps, click-to-drill-down selection events) ·
Pandas/NumPy · custom CSS theming (dark mode, glass KPI cards, gradient hero)

## Run the dashboard
```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```
Or double-click `run_dashboard.bat`. The app auto-finds the CSV in `Downloads\APL_Logistics.csv`,
the project folder, `data\APL_Logistics.csv.gz` (committed, so **Streamlit Cloud deploys work out of
the box — set Main file path to `app.py`, branch `main`**), or `data\` (override with `APL_CSV`).

## Generate the written deliverables
```powershell
py analysis.py
```
Writes `outputs/insights.json`, `outputs/executive_summary.md`, `outputs/research_report.md`.

## Dashboard modules (UI v2 — interactive redesign)
Gradient hero + glass KPI cards, dark-navy sidebar navigation, **dark-mode toggle**, quick-view presets
(All / Loss-making / Discounted >10% / Premium / Corporate), and a working **Reset filters** button.
Design style inspired by modern analytics products (Linear / Retool / Vercel: Inter font, teal→blue→violet
hero, pill controls, card surfaces). *Note: a Stitch design was attempted but the Stitch MCP returned
401 (sign-in required), so the redesign was implemented directly in Streamlit/CSS/Plotly instead.*

1. **📈 Command Center** — margin gauge, profitable-vs-loss donut, segment bars, zoomable Market›Region›Category
   **sunburst**, and a category bubble chart where **clicking a bubble drills into that category's market table**.
2. **👥 Customer Value** — tier filter chips (Champions/Core/Loss-Making), top/bottom customer bars —
   **click a bar to open that customer's profile** — plus a profit-concentration curve.
3. **📦 Product & Category** — Department›Category **treemap**, Category × Market margin heatmap, revenue-vs-margin scatter.
4. **🏷️ Discount Analyzer** — margin vs loss-share by discount band + a **what-if simulator**: drag the shift slider
   and watch the estimated-profit curve, scenario marker and KPI cards update live.
5. **🌍 Markets & Regions** — sunburst explorer, Region × Segment heatmap, country/shipping tables.
6. **🗂️ Data & Insights** — auto-generated insight cards for the current filters, recommendation cards, exports.

Sidebar filters: customer segment, market, region, category, department, order status, shipping mode,
discount-rate range slider, loss-only toggle, min sales, product search, customer ID.

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit dashboard (6 modules, live filters) |
| `analysis.py` | EDA / financial validation → research report + executive summary |
| `run_dashboard.bat` | One-click launcher |
| `outputs/` | insights.json, research_report.md, executive_summary.md |

## Key definitions
- **Profit** = sum of `Order Profit Per Order` (cross-checked vs `Benefit per order`)
- **Margin %** = Profit ÷ Sales · **Customer Value Index** = profit per order for that customer
- **Discount Impact Ratio** = total discount ÷ revenue
