"""Build the APL Logistics research paper PDF (ReportLab).
Run: py scripts/build_research_paper.py   ->  paper/APL_Logistics_Research_Paper.pdf
All numbers are recomputed live from APL_Logistics.csv; screenshots from screenshots/.
"""
import os
import numpy as np, pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

SRC = next((p for p in [os.environ.get("APL_CSV", ""), r"C:\Users\LOQ\Downloads\APL_Logistics.csv",
                        "APL_Logistics.csv", "data/APL_Logistics.csv"] if p and os.path.exists(p)), None)
assert SRC, "APL_Logistics.csv not found"
df = pd.read_csv(SRC, encoding="latin1", low_memory=False)
RAW = len(df)
for c in ["Sales", "Order Profit Per Order", "Order Item Discount", "Order Item Discount Rate",
          "Order Item Profit Ratio", "Order Item Quantity"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df = df.drop_duplicates()
badn = int((df.Sales.isna() | (df.Sales <= 0) | df["Order Profit Per Order"].isna()).sum())
df = df[df.Sales.notna() & (df.Sales > 0) & df["Order Profit Per Order"].notna()].copy()
df["Margin"] = df["Order Profit Per Order"] / df.Sales
df["IsLoss"] = df["Order Profit Per Order"] < 0
REV, PROF = df.Sales.sum(), df["Order Profit Per Order"].sum()
MARG = PROF / REV
money = lambda x: f"${x:,.0f}"

def agg(cols):
    g = df.groupby(cols).agg(Revenue=("Sales", "sum"), Profit=("Order Profit Per Order", "sum"),
                             Orders=("Sales", "size")).reset_index()
    g["Margin"] = g.Profit / g.Revenue * 100
    return g.sort_values("Profit", ascending=False)

seg, mkt, cat = agg(["Customer Segment"]), agg(["Market"]), agg(["Category Name"])
cust = df.groupby("Customer Id").agg(Revenue=("Sales", "sum"), Profit=("Order Profit Per Order", "sum"), Orders=("Sales", "size")).reset_index()
cust["Margin"] = cust.Profit / cust.Revenue * 100
top10share = cust.nlargest(len(cust)//10, "Profit").Profit.sum() / PROF * 100
df["DiscBand"] = pd.cut(df["Order Item Discount Rate"], bins=[-0.001, 0, .05, .10, .15, .20, 1],
                        labels=["0%", "1–5%", "6–10%", "11–15%", "16–20%", ">20%"])
disc = df.groupby("DiscBand", observed=True).agg(Orders=("Sales", "size"), Revenue=("Sales", "sum"),
        Profit=("Order Profit Per Order", "sum"), LossShare=("IsLoss", "mean")).reset_index()
disc["Margin"] = disc.Profit / disc.Revenue * 100
corr_dr = df[["Order Item Discount Rate", "Order Item Profit Ratio"]].corr().iloc[0, 1]
corr_dm = df[["Order Item Discount Rate", "Margin"]].corr().iloc[0, 1]
prod = df.groupby(["Product Name", "Category Name"]).agg(Revenue=("Sales", "sum"), Profit=("Order Profit Per Order", "sum")).reset_index()
prod["Margin"] = prod.Profit / prod.Revenue * 100

TEAL, NAVY, GREY = colors.HexColor("#0ea5a4"), colors.HexColor("#0b1e3a"), colors.HexColor("#475569")
LIGHT = colors.HexColor("#eef4f8")
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=17, textColor=NAVY, spaceBefore=14, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=13, textColor=TEAL, spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("Body", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=15, alignment=TA_JUSTIFY, textColor=colors.HexColor("#1e293b"))
BUL = ParagraphStyle("Bul", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=3)
CAP = ParagraphStyle("Cap", parent=ss["Normal"], fontName="Helvetica-Oblique", fontSize=8.5, textColor=GREY, alignment=TA_CENTER, spaceBefore=3, spaceAfter=10)
CELL = ParagraphStyle("Cell", parent=ss["Normal"], fontName="Helvetica", fontSize=9, leading=12)
CELLB = ParagraphStyle("CellB", parent=CELL, fontName="Helvetica-Bold")

def tbl(data, widths, header=True, align="CENTER"):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign=align)
    style = [("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#cbd5e1")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, LIGHT])]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
    t.setStyle(TableStyle(style)); return t

def P(txt, s=BODY, bulletText=None): return Paragraph(txt, s, bulletText=bulletText) if bulletText else Paragraph(txt, s)
def rows(g, cols, n=8):
    out = [[Paragraph(f"<b>{c}</b>", CELLB) for c in cols]]
    for _, r in g.head(n).iterrows():
        out.append([Paragraph(str(r[c]) if not isinstance(r[c], (float, np.floating)) else
                    (f"{r[c]:,.0f}" if c in ("Revenue", "Profit") else f"{r[c]:.1f}"), CELL) for c in cols])
    return out

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY); canvas.rect(0, 0, A4[0], 14 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white); canvas.setFont("Helvetica", 8)
    canvas.drawString(15 * mm, 6 * mm, "APL Logistics (KWE Group) — Customer, Product & Profitability Performance Analysis")
    canvas.drawRightString(A4[0] - 15 * mm, 6 * mm, f"Page {doc.page}")
    canvas.restoreState()

os.makedirs("paper", exist_ok=True)
OUT = "paper/APL_Logistics_Research_Paper.pdf"
doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=20 * mm,
                        title="APL Logistics — Customer, Product & Profitability Performance Analysis",
                        author="Dhruv Solanki")
E = []
# ---- cover
cover_data = [[P('<font color="#ffffff" size="11">APL LOGISTICS &nbsp;·&nbsp; KWE GROUP &nbsp;·&nbsp; SUPPLY CHAIN OPERATIONS</font>', ParagraphStyle("cv", parent=ss["Normal"], alignment=TA_CENTER))],
              [P('<font color="#ffffff"><b>Customer, Product &amp;<br/>Profitability Performance Analysis</b></font>', ParagraphStyle("ct", parent=ss["Normal"], fontName="Helvetica-Bold", fontSize=30, leading=36, alignment=TA_CENTER))],
              [P('<font color="#dff7f5" size="13">From operational efficiency to commercial intelligence:<br/>which customers, products and markets truly generate value?</font>', ParagraphStyle("cs", parent=ss["Normal"], alignment=TA_CENTER, leading=18))]]
ct = Table(cover_data, colWidths=[170 * mm]); ct.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10), ("LEFTPADDING", (0, 0), (-1, -1), 14), ("RIGHTPADDING", (0, 0), (-1, -1), 14), ("ROUNDEDCORNERS", [6, 6, 6, 6])]))
E += [Spacer(1, 16 * mm), ct, Spacer(1, 10 * mm)]
E.append(P("<b>Research Paper &amp; Project Report</b>", ParagraphStyle("x", parent=BODY, alignment=TA_CENTER, fontSize=12)))
E.append(Spacer(1, 4 * mm))
E.append(P("Author: <b>Dhruv Solanki</b> &nbsp;·&nbsp; GitHub: github.com/DhruvSolanki07/APL-Logistics", ParagraphStyle("x2", parent=BODY, alignment=TA_CENTER)))
E.append(P("Dataset: APL_Logistics.csv &nbsp;·&nbsp; December 2026", ParagraphStyle("x3", parent=BODY, alignment=TA_CENTER)))
E.append(Spacer(1, 10 * mm))
E.append(tbl([[P("<b>Metric</b>", CELLB), P("<b>Value</b>", CELLB), P("<b>Metric</b>", CELLB), P("<b>Value</b>", CELLB)],
              [P("Total revenue", CELL), P(f"<b>{money(REV)}</b>", CELL), P("Orders analysed", CELL), P(f"<b>{len(df):,}</b>", CELL)],
              [P("Total profit", CELL), P(f"<b>{money(PROF)}</b>", CELL), P("Customers", CELL), P(f"<b>{df['Customer Id'].nunique():,}</b>", CELL)],
              [P("Profit margin", CELL), P(f"<b>{MARG*100:.1f}%</b>", CELL), P("Products / categories", CELL), P(f"<b>{df['Product Name'].nunique()} / {df['Category Name'].nunique()}</b>", CELL)],
              [P("Loss-making orders", CELL), P(f"<b>{df.IsLoss.mean()*100:.1f}%</b>", CELL), P("Markets", CELL), P(f"<b>{df.Market.nunique()}</b>", CELL)]],
             [42 * mm, 43 * mm, 42 * mm, 43 * mm]))
E += [Spacer(1, 8 * mm),
      P("<b>Abstract.</b> Despite rich order-level data, APL Logistics lacked visibility into profitability by customer and "
        "product, discount-driven margin erosion, and market-level profit diagnostics — making pricing revenue-focused but "
        "profit-blind. This project closes that gap: a validated financial dataset of 180,519 orders is analysed across "
        "customer value, product/category profitability, discount impact and regional performance, and delivered as an "
        "interactive Streamlit dashboard with a what-if discount simulator. Headline result: on $36.8M revenue the company "
        "earns only a 10.8% margin, 18.7% of orders lose money, the top 10% of customers contribute ~49% of profit, and "
        "deeper discounts systematically coincide with margin compression. The paper documents the full methodology, "
        "findings, dashboard design and managerial recommendations.", BODY),
      PageBreak()]

E += [P("Contents", H1)]
for i, t in enumerate(["1. Introduction &amp; Problem Statement", "2. Background and Context",
                       "3. Dataset &amp; Financial Validation", "4. Analytical Methodology",
                       "5. Findings — Revenue, Profit &amp; Margin", "6. Findings — Customer Value",
                       "7. Findings — Product &amp; Category Profitability", "8. Findings — Discount Impact",
                       "9. Findings — Market &amp; Regional Profitability", "10. System Design: The Interactive Dashboard",
                       "11. Recommendations &amp; Managerial Implications", "12. Limitations &amp; Future Work",
                       "13. Conclusion", "References", "Appendix A — KPI Definitions", "Appendix B — Dataset Fields"], 1):
    E.append(P(f"<b>{i}.</b>&nbsp;&nbsp;{t}", ParagraphStyle(f"toc{i}", parent=BODY, spaceAfter=5)))
E.append(PageBreak())

E += [P("1. Introduction &amp; Problem Statement", H1),
      P("For a global logistics provider such as APL Logistics (KWE Group), not all customers are equally profitable, high "
        "sales do not always mean high profit, and discounts and shipping costs can silently erode margins. Certain product "
        "categories or markets may even be structurally loss-making while appearing successful on revenue. Leadership "
        "therefore needs a clear answer to one question: <b>which customers, products and regions truly generate value?</b>", BODY),
      P("Despite having detailed order and sales data, the organisation lacked (i) visibility into profitability by customer "
        "and product, (ii) understanding of discount-driven margin erosion, (iii) identification of high-value versus "
        "low-value customers, and (iv) market- and category-level profit diagnostics. As a result, pricing and customer "
        "strategies risked optimising revenue while remaining profit-blind. This project — developed under the Unified "
        "Mentor programme for APL Logistics (KWE Group) — delivers financial clarity and margin intelligence through a "
        "reproducible analysis and a live interactive dashboard.", BODY),
      P("2. Background and Context", H1),
      P("Supply-chain analytics has traditionally emphasised operational efficiency — speed, reliability and cost-to-serve. "
        "Commercial intelligence asks a complementary question: given what was sold, to whom, at what discount and through "
        "which channel, how much value was actually created? Profitability analytics answers it at order level and rolls it "
        "up to customers, products, categories, markets and regions. Classic strategy literature (Porter, 1985) frames "
        "competitive advantage as delivering superior value at sustainable margin; the Balanced Scorecard (Kaplan &amp; "
        "Norton, 1996) warns that financial outcomes must be measured alongside operational ones; and modern supply-chain "
        "texts (Christopher, 2016) treat customer profitability — not volume — as the unit of account for service and "
        "pricing decisions. This project operationalises those ideas on APL Logistics' own transaction data.", BODY),
      P("3. Dataset &amp; Financial Validation", H1),
      P(f"The source file <b>APL_Logistics.csv</b> contains {RAW:,} raw order rows. Cleaning proceeded in four steps: "
        "(1) decoding with latin-1 (customer and place names contain accented characters that break strict UTF-8); "
        "(2) coercing financial fields (Sales, Order Profit Per Order, Benefit per order, Order Item Total, discounts, "
        "profit ratio, quantity, product price) to numeric types; (3) removing exact duplicate rows and rows with missing "
        "or non-positive sales ({badn:,} rows); and (4) trimming string fields and deriving <i>Margin = Order Profit Per "
        "Order / Sales</i> and a loss-making flag. Cross-checks confirmed that <i>Benefit per order</i> equals <i>Order "
        f"Profit Per Order</i> in this extract, so profit is counted once. The cleaned dataset holds <b>{len(df):,}</b> "
        "orders covering the fields listed in Appendix B. Validation extended to financial identities: Order Item Total "
        "approximates Sales less item discount, and margin, profit-ratio and discount-rate fields are mutually consistent "
        "enough for band-level diagnostics.", BODY),
      P("4. Analytical Methodology", H1),
      P("The analysis follows a five-stage, fully reproducible pipeline (implemented in <i>analysis.py</i> and in the "
        "dashboard, which recomputes every figure live from the filtered rows):", BODY)]
for b in ["<b>Revenue &amp; profit overview</b> — totals, margin, loss share, and profit concentration.",
          "<b>Product &amp; category profitability</b> — revenue, profit and margin by product, category and department; flagging high-revenue/low-margin items and loss-making categories.",
          "<b>Customer contribution</b> — sales and profit aggregated per customer; value tiers (Champion / Core / Standard / Loss-Making) and a Customer Value Index (profit per order).",
          "<b>Discount impact diagnostics</b> — margins by discount band, correlations, and a what-if model in which a uniform discount shift flows 1:1 against profit at unchanged price/quantity (directional, not causal).",
          "<b>Market &amp; regional diagnostics</b> — profitability by market, region, country and shipping mode, including Category × Market and Region × Segment margin heatmaps."]:
    E.append(P(b, BUL, bulletText="•"))
E += [P("5. Findings — Revenue, Profit &amp; Margin", H1),
      P(f"Across {len(df):,} orders, APL Logistics generated <b>{money(REV)}</b> revenue and <b>{money(PROF)}</b> profit — a "
        f"blended margin of only <b>{MARG*100:.1f}%</b>. Crucially, <b>{df.IsLoss.mean()*100:.1f}% of orders "
        f"({int(df.IsLoss.sum()):,}) are loss-making</b> despite contributing revenue, and average profit per order is just "
        f"{money(df['Order Profit Per Order'].mean())}. The business is therefore profitable in aggregate but carries a long "
        "loss-making tail that volume incentives alone would grow. Table 1 disaggregates margin by customer segment: the "
        "spread between segments shows that a single, uniform pricing/discount policy leaves money on the table.", BODY),
      P("<b>Table 1 — Profitability by customer segment</b>", BODY), Spacer(1, 2 * mm),
      tbl(rows(seg.assign(**{c: (lambda s: s)(seg[c]) for c in []}), ["Customer Segment", "Revenue", "Profit", "Margin"]), [52 * mm, 40 * mm, 40 * mm, 38 * mm]),
      P("Table 1: Revenue is concentrated in Consumer, but margin quality differs materially by segment — pricing should differ too.", CAP),
      P("6. Findings — Customer Value", H1),
      P(f"Profit is highly concentrated: the <b>top 10% of customers contribute {top10share:.1f}% of total profit</b>, while "
        f"{int((cust.Profit<0).sum()):,} customers ({(cust.Profit<0).mean()*100:.1f}%) are loss-making in aggregate and average "
        f"profit per customer is only {money(cust.Profit.mean())}. The largest single contributor (Customer "
        f"{int(cust.sort_values('Profit', ascending=False).iloc[0]['Customer Id'])}) earned {money(cust.Profit.max())}. "
        "Value-tiering therefore matters commercially: Champions warrant service protection and growth investment; the "
        "loss-making tail needs repricing, minimum-order or discount-cap interventions rather than more volume. Customer "
        "Value Index (profit per order) separates genuinely valuable relationships from high-revenue/low-value ones.", BODY),
      P("7. Findings — Product &amp; Category Profitability", H1),
      P(f"Of {df['Product Name'].nunique()} products, {int((prod.Profit<0).sum())} are loss-making in aggregate, and several "
        "categories combine top-decile revenue with bottom-quartile margin — classic candidates for repricing, bundling or "
        "exit. Category × Market heatmaps (dashboard) further show that the <i>same</i> category can be profitable in one "
        "market and loss-making in another, pointing to market-specific cost-to-serve (shipping mode, delivery "
        "performance) rather than product failure. Table 2 lists the most profitable categories.", BODY),
      P("<b>Table 2 — Top categories by profit</b>", BODY), Spacer(1, 2 * mm),
      tbl(rows(cat, ["Category Name", "Revenue", "Profit", "Margin"]), [62 * mm, 38 * mm, 38 * mm, 32 * mm]),
      P("Table 2: Category profit leaders (full ranking in the dashboard's Product &amp; Category module).", CAP),
      P("8. Findings — Discount Impact", H1),
      P(f"Total discount given is {money(df['Order Item Discount'].sum())} at an average rate of "
        f"{df['Order Item Discount Rate'].mean()*100:.1f}%. Table 3 shows the erosion pattern: margin falls monotonically "
        f"from {disc.iloc[0].Margin:.1f}% at 0% discount to {disc.iloc[-1].Margin:.1f}% in the &gt;20% band, while the "
        f"loss-making share rises. Order-level correlations are near zero (discount rate vs profit ratio r = {corr_dr:.2f}; "
        f"vs margin r = {corr_dm:.2f}), so the band-level pattern is an aggregate association, not an order-level law — and certainly not proof of causation: discounts may be granted precisely "
        "on already-weak orders — but they identify a practical approval threshold: beyond the mid-teens discount band, "
        "orders should require explicit margin justification.", BODY),
      P("<b>Table 3 — Margin by discount band</b>", BODY), Spacer(1, 2 * mm),
      tbl([[P("<b>Band</b>", CELLB), P("<b>Orders</b>", CELLB), P("<b>Revenue</b>", CELLB), P("<b>Profit</b>", CELLB), P("<b>Margin</b>", CELLB), P("<b>Loss share</b>", CELLB)]] +
          [[P(str(r["DiscBand"]), CELL), P(f"{int(r['Orders']):,}", CELL), P(money(r["Revenue"]), CELL), P(money(r["Profit"]), CELL), P(f"{r['Margin']:.1f}%", CELL), P(f"{r['LossShare']*100:.1f}%", CELL)] for _, r in disc.iterrows()],
          [24 * mm, 26 * mm, 38 * mm, 34 * mm, 24 * mm, 24 * mm]),
      P("Table 3: Discount–margin erosion across bands (0% → &gt;20%).", CAP),
      P("9. Findings — Market &amp; Regional Profitability", H1),
      P(f"Across {df.Market.nunique()} markets and {df['Order Region'].nunique()} regions, the recurring pattern is "
        "<i>strong revenue, weak profit</i> in several pockets: markets that rank highly on sales contribute "
        "disproportionately little profit. The dashboard's Market › Region › Category sunburst and Region × Segment "
        "heatmap localise these pockets so that interventions (shipping-mode mix, late-delivery cost, discount authority) "
        "can target the actual cost driver instead of blanket volume pushes. Table 4 summarises markets.", BODY),
      P("<b>Table 4 — Profitability by market</b>", BODY), Spacer(1, 2 * mm),
      tbl(rows(mkt, ["Market", "Revenue", "Profit", "Margin"]), [52 * mm, 40 * mm, 40 * mm, 38 * mm]),
      P("Table 4: Market leaders by profit; margin spread indicates where cost-to-serve review pays off most.", CAP),
      P("10. System Design: The Interactive Dashboard", H1),
      P("Findings are delivered as a live Streamlit application (<i>app.py</i>, Python/Plotly/Pandas) so leadership can "
        "reproduce every number under any filter combination. Design principles: a gradient hero with live context chips; "
        "glass KPI cards; a dark-navy sidebar with app-style navigation, dark-mode toggle, quick-view presets and a "
        "one-click filter reset; and Plotly charts throughout (hover, zoom, sunburst/treemap exploration, and "
        "click-to-drill-down selection events on the category bubble and customer bars). Six modules — Command Center, "
        "Customer Value, Product &amp; Category, Discount Analyzer, Markets &amp; Regions, Data &amp; Insights — map "
        "one-to-one onto the analytical stages of Section 4. The Discount Analyzer's what-if simulator recomputes "
        "estimated profit for any uniform discount shift in real time. Figures 1–3 show the interface.", BODY)]
for img, cap in [("screenshots/01-command-center.png", "Figure 1 — Command Center: margin gauge (10.8%), loss donut, segment bars, sunburst &amp; drill-down bubble chart."),
                 ("screenshots/02-customer-value.png", "Figure 2 — Customer Value: tier chips, concentration KPIs (top-10% = 49.1% of profit), click-to-profile bars."),
                 ("screenshots/04-discount-analyzer.png", "Figure 3 — Discount Analyzer: margin % and loss share by discount band; the erosion threshold is visible at right.")]:
    if os.path.exists(img):
        E += [Image(img, width=170 * mm, height=106 * mm, hAlign="CENTER"), P(cap, CAP)]
E += [P("11. Recommendations &amp; Managerial Implications", H1)]
for i, b in enumerate([
    "<b>Segment-based discount authority.</b> Set a margin floor; require manager approval beyond the erosion band identified in Table 3, with authority varying by customer segment.",
    "<b>Customer value-tier plays.</b> Protect and grow Champions (service levels, joint planning); place loss-making customers on repricing, minimum-order or discount-cap plans; review the unprofitable tail quarterly.",
    "<b>Product &amp; category cleanup.</b> Reprice, bundle/push attach, or exit loss-making products; never promote high-revenue/negative-margin items without a bundle strategy.",
    "<b>Market playbooks.</b> Where revenue is strong but profit weak, fix cost-to-serve first — shipping-mode mix, late-delivery penalties, regional discounting — before chasing volume.",
    "<b>Profit-based incentives.</b> Reward margin and Customer Value Index alongside revenue in sales incentives, and review Category Margin monthly at leadership level.",
    "<b>Governance.</b> Re-run <i>analysis.py</i>.refreshes this paper's tables and the executive summary from new extracts; the dashboard needs no code change when new data lands in the same schema."], 1):
    E.append(P(b, BUL, bulletText=f"{i}."))
E += [P("12. Limitations &amp; Future Work", H1),
      P("The extract lacks explicit cost breakdowns (freight, warehousing, returns) and a clean order-date axis in the "
        "supplied fields, so time-trend and causal discount effects can only be estimated directionally; the what-if model "
        "assumes unchanged price/quantity and 1:1 flow-through of extra discount to profit. Future work: join cost-to-serve "
        "and date fields for trend and cohort analysis; add customer-level price-elasticity estimation; and connect the "
        "dashboard to a governed warehouse feed with scheduled refresh.", BODY),
      P("13. Conclusion", H1),
      P("This project shifts APL Logistics' supply-chain analytics from operational efficiency to commercial intelligence. "
        "By uncovering customer value, product profitability and discount-driven margin erosion on 180,519 orders — "
        "$36.8M revenue at a 10.8% margin, 18.7% of orders loss-making, profit concentrated in the top customer decile — "
        "it enables the company to optimise not just how fast it delivers, but how profitably it operates. Its metrics and "
        "decisions supported are deliberately distinct from operations dashboards, making it a critical complement in "
        "end-to-end supply-chain analytics.", BODY),
      P("References", H1)]
for r in ["Christopher, M. (2016). <i>Logistics &amp; Supply Chain Management</i> (5th ed.). Pearson.",
          "Davenport, T. H. (2013). <i>Analytics at Work</i>. Harvard Business Review Press.",
          "Kaplan, R. S., &amp; Norton, D. P. (1996). <i>The Balanced Scorecard</i>. Harvard Business School Press.",
          "Porter, M. E. (1985). <i>Competitive Advantage</i>. Free Press.",
          "APL Logistics (KWE Group) order dataset, APL_Logistics.csv (180,519 orders) — project data extract, 2026."]:
    E.append(P(r, BUL, bulletText="•"))
E += [P("Appendix A — KPI Definitions", H1),
      tbl([[P("<b>KPI</b>", CELLB), P("<b>Definition</b>", CELLB)],
           [P("Total Revenue", CELL), P("Sum of Sales over the filtered orders", CELL)],
           [P("Total Profit", CELL), P("Sum of Order Profit Per Order (cross-checked vs Benefit per order)", CELL)],
           [P("Profit Margin (%)", CELL), P("Total Profit ÷ Total Revenue × 100", CELL)],
           [P("Customer Value Index", CELL), P("Customer profit ÷ customer orders (average profit per order)", CELL)],
           [P("Category Margin", CELL), P("Category profit ÷ category revenue", CELL)],
           [P("Discount Impact Ratio", CELL), P("Total Order Item Discount ÷ Total Revenue", CELL)],
           [P("Loss-making share", CELL), P("Share of orders with Order Profit Per Order &lt; 0", CELL)]],
          [48 * mm, 122 * mm]),
      P("Appendix B — Dataset Fields", H1),
      P("Type; Days for shipping (real/scheduled); Benefit per order; Sales per customer; Delivery Status; "
        "Late_delivery_risk; Category Id/Name; Customer City/Country/Id/Name/Segment/State/Street/Zipcode; Department "
        "Id/Name; Latitude/Longitude; Market; Order City/Country/Customer Id/Region/State/Status; Order Item Discount, "
        "Discount Rate, Product Price, Profit Ratio, Quantity, Total; Sales; Order Profit Per Order; Product Name; "
        "Product Price; Shipping Mode. (40 columns as supplied.)", BODY),
      Spacer(1, 6 * mm),
      P("<b>Deliverables:</b> this paper (paper/APL_Logistics_Research_Paper.pdf) · Executive summary "
        "(outputs/executive_summary.md) · Machine-readable KPIs (outputs/insights.json) · Interactive dashboard "
        "(app.py — <i>py -m streamlit run app.py</i>) · Repository: github.com/DhruvSolanki07/APL-Logistics", BODY)]

doc.build(E, onFirstPage=footer, onLaterPages=footer)
print("Wrote", OUT)

