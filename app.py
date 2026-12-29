"""APL Logistics — Profitability Intelligence Dashboard (interactive UI v2).
Run: py -m streamlit run app.py
Features: sidebar navigation, dark-mode toggle, quick presets, click-to-drill-down
Plotly charts (selection events), sunburst/treemap/gauge/concentration analytics,
what-if discount simulator, CSV exports. Data logic unchanged from v1.
UI design inspired by modern analytics products (Linear / Retool / Vercel-style:
gradient hero, glass KPI cards, pill navigation, dark sidebar).
"""
import os
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="APL Logistics | Profitability Intelligence", page_icon="🚚", layout="wide",
                   initial_sidebar_state="expanded")

PALETTE = ["#0ea5a4", "#2563eb", "#f59e0b", "#8b5cf6", "#f43f5e", "#22c55e", "#06b6d4", "#f97316"]
CANDIDATES = [os.environ.get("APL_CSV", ""), r"C:\Users\LOQ\Downloads\APL_Logistics.csv",
              "data/APL_Logistics.csv.gz", "APL_Logistics.csv", "data/APL_Logistics.csv"]
SRC = next((p for p in CANDIDATES if p and os.path.exists(p)), None)

# ---------------------------------------------------------------- data
@st.cache_data(show_spinner="Loading & validating APL Logistics orders…")
def load(path):
    df = pd.read_csv(path, encoding="latin1", low_memory=False)
    raw = len(df)
    for c in ["Sales", "Order Profit Per Order", "Benefit per order", "Order Item Total", "Order Item Discount",
              "Order Item Discount Rate", "Order Item Profit Ratio", "Order Item Quantity", "Product Price",
              "Days for shipping (real)", "Late_delivery_risk"]:
        if c in df: df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.drop_duplicates()
    df = df[df["Sales"].notna() & (df["Sales"] > 0) & df["Order Profit Per Order"].notna()].copy()
    for c in df.select_dtypes(include=["object", "str"]):
        df[c] = df[c].astype(str).str.strip()
    df["Margin"] = df["Order Profit Per Order"] / df["Sales"]
    df["IsLoss"] = df["Order Profit Per Order"] < 0
    df["Customer Name"] = (df["Customer Fname"] + " " + df["Customer Lname"]).str.strip()
    df["DiscountBand"] = pd.cut(df["Order Item Discount Rate"], bins=[-0.001, 0, 0.05, 0.10, 0.15, 0.20, 1.0],
                                labels=["0%", "1–5%", "6–10%", "11–15%", "16–20%", ">20%"])
    return df, raw

if not SRC:
    st.error("APL_Logistics.csv not found. Place it in this folder, in `data/`, or in Downloads, then refresh.")
    st.stop()
df, RAW_ROWS = load(SRC)
money = lambda x: f"${x:,.0f}"
pct = lambda x: f"{x*100:.1f}%" if pd.notna(x) else "—"

def agg(d, cols):
    g = d.groupby(cols, dropna=False).agg(Revenue=("Sales", "sum"), Profit=("Order Profit Per Order", "sum"),
        Orders=("Sales", "size"), Discount=("Order Item Discount", "sum")).reset_index()
    g["Margin %"] = np.where(g.Revenue != 0, g.Profit / g.Revenue * 100, 0)
    g["Loss %"] = (d.groupby(cols, dropna=False)["IsLoss"].mean().values * 100) if len(d) else 0
    return g.sort_values("Profit", ascending=False)

def styled(g):
    return (g.style.format({"Revenue": money, "Profit": money, "Margin %": "{:.1f}%", "Loss %": "{:.1f}%", "Discount": money})
            .background_gradient(subset=["Margin %"], cmap="RdYlGn").background_gradient(subset=["Profit"], cmap="RdYlGn"))

# ---------------------------------------------------------------- theme / style
dark = st.sidebar.toggle("🌙 Dark mode", value=False, key="dark_mode") if False else None  # sidebar built below; placeholder replaced
# (dark toggle is actually rendered in the sidebar section; default light)
DARK = bool(st.session_state.get("dark_mode", False))
TEMPLATE = "plotly_dark" if DARK else "plotly_white"
BG = "#0b1220" if DARK else "#f4f7fb"
CARD = "#111c33" if DARK else "#ffffff"
INK = "#e5e7eb" if DARK else "#0f172a"
MUT = "#94a3b8" if DARK else "#64748b"
PLOT_BG = "rgba(0,0,0,0)"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
html, body, [class*="css"] {{ font-family:'Inter',sans-serif; }}
.stApp {{ background:{BG}; color:{INK}; }}
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#0b1e3a 0%,#0f766e 130%); }}
[data-testid="stSidebar"] * {{ color:#e2e8f0 !important; }}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ color:#cbd5e1 !important; font-weight:600; }}
.hero {{ background:linear-gradient(120deg,#0ea5a4 0%,#2563eb 55%,#7c3aed 100%); border-radius:20px;
  padding:26px 30px; color:#fff; box-shadow:0 18px 40px rgba(37,99,235,.28); margin-bottom:18px; }}
.hero h1 {{ margin:0; font-size:30px; font-weight:800; letter-spacing:-.5px; }}
.hero p {{ margin:6px 0 0; opacity:.92; font-size:14px; }}
.chip {{ display:inline-block; background:rgba(255,255,255,.18); border:1px solid rgba(255,255,255,.35);
  padding:4px 12px; border-radius:999px; font-size:12px; font-weight:600; margin:10px 6px 0 0; backdrop-filter:blur(4px); }}
.kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin:6px 0 16px; }}
.kpi {{ background:{CARD}; border:1px solid {'#1e293b' if DARK else '#e2e8f0'}; border-radius:16px; padding:16px 18px;
  box-shadow:0 6px 18px rgba(15,23,42,.07); border-top:4px solid var(--c,#0ea5a4); }}
.kpi .lbl {{ font-size:11px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; color:{MUT}; }}
.kpi .val {{ font-size:24px; font-weight:800; color:{INK}; margin:4px 0 2px; letter-spacing:-.5px; }}
.kpi .sub {{ font-size:12px; color:{MUT}; }}
.card {{ background:{CARD}; border:1px solid {'#1e293b' if DARK else '#e2e8f0'}; border-radius:18px; padding:18px 20px;
  box-shadow:0 6px 18px rgba(15,23,42,.06); margin-bottom:14px; height:100%; }}
.card h3 {{ margin:0 0 4px; font-size:16px; color:{INK}; }}
.card p {{ margin:0; font-size:13px; color:{MUT}; line-height:1.55; }}
.sect {{ font-size:21px; font-weight:800; color:{INK}; margin:14px 0 2px; letter-spacing:-.4px; }}
.sectsub {{ color:{MUT}; font-size:13px; margin-bottom:12px; }}
div.stButton > button, div.stDownloadButton > button {{ border-radius:999px; font-weight:700; }}
div[data-testid="stRadio"] div[role="radiogroup"] label {{ background:{CARD}; border:1px solid {'#1e293b' if DARK else '#e2e8f0'};
  border-radius:999px; padding:5px 12px; }}
header[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ padding-top:1.2rem; max-width:1520px; }}
</style>""", unsafe_allow_html=True)

def fig_style(fig, title=None, h=380, ytitle=None, xtitle=None):
    fig.update_layout(template=TEMPLATE, height=h, paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
                      font=dict(family="Inter", color=INK, size=12),
                      margin=dict(l=10, r=10, t=45, b=10), hovermode="closest",
                      legend=dict(bgcolor=PLOT_BG))
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=16, color=INK)))
    if ytitle: fig.update_yaxes(title=ytitle)
    if xtitle: fig.update_xaxes(title=xtitle)
    fig.update_xaxes(gridcolor="#24344d" if DARK else "#e5eaf2")
    fig.update_yaxes(gridcolor="#24344d" if DARK else "#e5eaf2")
    return fig

CHART_CFG = {"displayModeBar": True, "responsive": True, "scrollZoom": True}
def chart(fig, key=None, selectable=False):
    kw = dict(config=CHART_CFG)
    if selectable:
        return st.plotly_chart(fig, on_select="rerun", selection_mode="points", key=key, **kw)
    return st.plotly_chart(fig, **kw)

def sel_point(sel):
    """Return point_number of first selected point, or None (Streamlit selection API)."""
    try:
        pts = sel["selection"]["points"]
        return pts[0].get("point_number", pts[0].get("customdata")) if pts else None
    except Exception:
        return None

def kpi_cards(items):
    cells = "".join(f'<div class="kpi" style="--c:{c}"><div class="lbl">{l}</div><div class="val">{v}</div><div class="sub">{s}</div></div>'
                    for l, v, s, c in items)
    st.markdown(f'<div class="kpi-grid">{cells}</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- sidebar: brand + nav + theme
st.sidebar.markdown("## 🚚 APL Logistics\n**Profitability Intelligence**\n<span style='opacity:.75;font-size:12px'>KWE Group · Supply Chain Operations</span>", unsafe_allow_html=True)
_PAGES = ["📈 Command Center", "👥 Customer Value", "📦 Product & Category",
          "🏷️ Discount Analyzer", "🌍 Markets & Regions", "🗂️ Data & Insights"]
_qp = st.query_params.get("page", "")
if _qp and "page" not in st.session_state and any(_qp.lower() in p.lower() for p in _PAGES):
    st.session_state["page"] = next(p for p in _PAGES if _qp.lower() in p.lower())
page = st.sidebar.radio("Navigate", _PAGES, key="page", label_visibility="collapsed")
st.sidebar.toggle("🌙 Dark mode", key="dark_mode")
st.sidebar.markdown(f"**{len(df):,}** clean orders · **{RAW_ROWS:,}** raw rows")

with st.sidebar.expander("🎛️ Filters", expanded=True):
    def multi(label, col, key):
        vals = sorted(df[col].dropna().unique().tolist())
        if key not in st.session_state: st.session_state[key] = vals
        picked = st.multiselect(label, vals, key=key)
        return picked or vals
    segments = multi("Customer Segment", "Customer Segment", "f_seg")
    markets  = multi("Market", "Market", "f_mkt")
    regions  = multi("Order Region", "Order Region", "f_reg")
    cats     = multi("Category", "Category Name", "f_cat")
    depts    = multi("Department", "Department Name", "f_dept")
    statuses = multi("Order Status", "Order Status", "f_status")
    ship     = multi("Shipping Mode", "Shipping Mode", "f_ship")
    disc_lo, disc_hi = st.slider("Discount rate range", 0.0, 0.25, (0.0, 0.25), step=0.01, key="f_disc")
    loss_only = st.checkbox("Loss-making orders only", key="f_loss")
    min_rev = st.number_input("Min. order sales ($)", 0, 2000, 0, step=10, key="f_minrev")
    product_search = st.text_input("Product name contains…", key="f_prod")
    customer_id = st.number_input("Customer ID (0 = all)", 0, int(df["Customer Id"].max()), 0, step=1, key="f_custid")
    if st.button("↺ Reset all filters", use_container_width=True):
        for k in ["f_seg", "f_mkt", "f_reg", "f_cat", "f_dept", "f_status", "f_ship"]:
            st.session_state.pop(k, None)
        st.session_state.update({"f_disc": (0.0, 0.25), "f_loss": False, "f_minrev": 0, "f_prod": "", "f_custid": 0, "preset": "All orders"})
        st.toast("Filters reset"); st.rerun()

# ---------------------------------------------------------------- main filter + preset
f = df[df["Customer Segment"].isin(segments) & df["Market"].isin(markets) & df["Order Region"].isin(regions)
       & df["Category Name"].isin(cats) & df["Department Name"].isin(depts) & df["Order Status"].isin(statuses)
       & df["Shipping Mode"].isin(ship) & df["Order Item Discount Rate"].between(disc_lo, disc_hi) & (df["Sales"] >= min_rev)]
if loss_only: f = f[f.IsLoss]
if product_search: f = f[f["Product Name"].str.contains(product_search, case=False, na=False)]
if customer_id: f = f[f["Customer Id"] == customer_id]

f = f.copy()
preset = st.radio("Quick view", ["All orders", "🔴 Loss-making only", "🏷️ Discounted >10%", "💎 No discount (premium)", "⭐ Corporate segment"],
                  horizontal=True, key="preset")
if preset == "🔴 Loss-making only": f = f[f.IsLoss]
elif preset == "🏷️ Discounted >10%": f = f[f["Order Item Discount Rate"] > 0.10]
elif preset == "💎 No discount (premium)": f = f[f["Order Item Discount Rate"] == 0]
elif preset == "⭐ Corporate segment": f = f[f["Customer Segment"] == "Corporate"]

rev, prof = float(f.Sales.sum()), float(f["Order Profit Per Order"].sum())
margin = prof / rev if rev else 0

st.markdown(f"""<div class="hero"><h1>🚚 APL Logistics — Profitability Intelligence</h1>
<p>Which customers, products and markets <b>truly</b> make money? Interactive margin analytics across
{len(df):,} orders — filter on the left, click any chart point to drill down.</p>
<span class="chip">📦 {len(f):,} orders in view ({len(f)/len(df)*100:.1f}% of data)</span>
<span class="chip">👥 {f['Customer Id'].nunique():,} customers</span>
<span class="chip">📁 {f['Category Name'].nunique()} categories</span>
<span class="chip">🌍 {f['Market'].nunique()} markets</span></div>""", unsafe_allow_html=True)

kpi_cards([
    ("Total Revenue", money(rev), f"{len(f):,} orders", "#2563eb"),
    ("Total Profit", money(prof), f"{pct(margin)} margin", "#16a34a"),
    ("Profit Margin", pct(margin), "profit ÷ revenue", "#0ea5a4"),
    ("Avg Profit / Order", money(f["Order Profit Per Order"].mean() if len(f) else 0), "per order", "#8b5cf6"),
    ("Loss-Making", pct(f.IsLoss.mean() if len(f) else 0), f"{int(f.IsLoss.sum()):,} orders", "#f43f5e"),
    ("Discount Given", money(f["Order Item Discount"].sum()), f"avg {pct(f['Order Item Discount Rate'].mean())} rate", "#f59e0b"),
])

# ================================================================ PAGES
if page == "📈 Command Center":
    st.markdown('<div class="sect">Margin at a glance</div><div class="sectsub">Is the business healthy in the current view? How concentrated is profit?</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1, 1.4])
    with c1:
        fig = go.Figure(go.Indicator(mode="gauge+number", value=margin * 100,
            number=dict(suffix="%", font=dict(size=30, color=INK)),
            gauge=dict(axis=dict(range=[-10, 40]), bar=dict(color="#0ea5a4"),
                       steps=[dict(range=[-10, 0], color="#fecdd3"), dict(range=[0, 10], color="#fde68a"), dict(range=[10, 40], color="#bbf7d0")],
                       threshold=dict(line=dict(color="#f43f5e", width=4), thickness=0.9, value=10))))
        chart(fig_style(fig, "Profit margin % (target ≥10%)", 300))
    with c2:
        loss_share = float(f.IsLoss.mean()) if len(f) else 0
        fig = go.Figure(go.Pie(labels=["Profitable", "Loss-making"], values=[1 - loss_share, loss_share],
                               hole=0.68, marker=dict(colors=["#22c55e", "#f43f5e"])))
        fig.update_traces(textinfo="percent+label", textfont=dict(color=INK))
        chart(fig_style(fig, "Orders: profitable vs loss-making", 300))
    with c3:
        seg_g = agg(f, ["Customer Segment"])
        fig = go.Figure()
        fig.add_bar(x=seg_g["Customer Segment"], y=seg_g.Revenue, name="Revenue", marker_color="#2563eb")
        fig.add_bar(x=seg_g["Customer Segment"], y=seg_g.Profit, name="Profit", marker_color="#16a34a")
        chart(fig_style(fig, "Revenue vs profit by customer segment", 300, ytitle="$"))
    st.markdown('<div class="sect">Where does profit come from?</div><div class="sectsub">Sunburst: zoom by clicking Market → Region → Category. Bubble chart: <b>click a bubble</b> to drill into that category.</div>', unsafe_allow_html=True)
    c1, c2 = st.columns([1.15, 1])
    sun_data = f.groupby(["Market", "Order Region", "Category Name"]).agg(Profit=("Order Profit Per Order", "sum"), Revenue=("Sales", "sum")).reset_index()
    sun_data = sun_data[sun_data.Revenue > 0]
    with c1:
        if len(sun_data):
            fig = px.sunburst(sun_data, path=["Market", "Order Region", "Category Name"], values="Revenue",
                              color="Profit", color_continuous_scale="RdYlGn", hover_data=["Profit"])
            chart(fig_style(fig, "Revenue explorer — Market › Region › Category (colour = profit)", 520))
    with c2:
        g = agg(f, ["Category Name"]).head(40)
        if len(g):
            g = g.reset_index(drop=True)
            fig = px.scatter(g, x="Revenue", y="Profit", size="Orders", color="Margin %", hover_name="Category Name",
                             color_continuous_scale="RdYlGn", text="Category Name")
            fig.update_traces(textposition="top center", textfont=dict(size=9, color=INK))
            fig.add_hline(y=0, line_dash="dash", line_color="#f43f5e")
            sel = chart(fig_style(fig, "Category revenue vs profit — click a bubble 👇", 520, ytitle="Profit $", xtitle="Revenue $"),
                        key="cat_bubble", selectable=True)
            idx = sel_point(sel)
            if idx is not None and 0 <= idx < len(g):
                r = g.iloc[idx]
                st.success(f"**{r['Category Name']}** — Revenue {money(r.Revenue)} · Profit {money(r.Profit)} · Margin {r['Margin %']:.1f}% · {int(r.Orders):,} orders · Loss share {r['Loss %']:.1f}%")
                sub = agg(f[f["Category Name"] == r["Category Name"]], ["Market"])
                st.dataframe(styled(sub), use_container_width=True, hide_index=True)
            else:
                st.caption("👆 Click any bubble above to see its market breakdown here.")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="sect">By segment</div>', unsafe_allow_html=True)
        st.dataframe(styled(agg(f, ["Customer Segment"])), use_container_width=True, hide_index=True)
    with c2:
        st.markdown('<div class="sect">By order status — where profit leaks</div>', unsafe_allow_html=True)
        st.dataframe(styled(agg(f, ["Order Status"])), use_container_width=True, hide_index=True)

elif page == "👥 Customer Value":
    st.markdown('<div class="sect">Customer Value Dashboard</div><div class="sectsub">Who creates value, who destroys it? <b>Click a bar</b> to open that customer\'s profile.</div>', unsafe_allow_html=True)
    cust = (f.groupby(["Customer Id", "Customer Name", "Customer Segment", "Customer Country"], dropna=False)
              .agg(Revenue=("Sales", "sum"), Profit=("Order Profit Per Order", "sum"), Orders=("Sales", "size"),
                   AvgMargin=("Margin", "mean"), LossShare=("IsLoss", "mean")).reset_index())
    cust["Margin %"] = cust.Profit / cust.Revenue * 100
    cust["Customer Value Index"] = cust.Profit / cust.Orders
    q90, q75 = cust.Profit.quantile(0.90), cust.Profit.quantile(0.75)
    cust["Value Tier"] = np.select([cust.Profit <= 0, cust.Profit >= q90, cust.Profit >= q75],
        ["🔴 Loss-Making", "🏆 Champion (top 10%)", "⭐ Core (top 25%)"], default="Standard")
    tier_view = st.radio("Show customers", ["All", "🏆 Champions", "⭐ Core", "🔴 Loss-Making"], horizontal=True, key="cust_tier")
    show_cust = cust if tier_view == "All" else cust[cust["Value Tier"].str.contains(tier_view.split()[-1])] if tier_view != "🏆 Champions" else cust[cust["Value Tier"] == "🏆 Champion (top 10%)"]
    top10 = cust.nlargest(max(1, len(cust) // 10), "Profit").Profit.sum()
    kpi_cards([("Top-10% profit share", pct(top10 / prof if prof else 0), "profit concentration", "#2563eb"),
               ("Loss-making customers", f"{int((cust.Profit<0).sum()):,}", pct((cust.Profit < 0).mean() if len(cust) else 0), "#f43f5e"),
               ("Avg profit / customer", money(cust.Profit.mean() if len(cust) else 0), "Customer Value Index base", "#0ea5a4"),
               ("Champions", f"{int((cust['Value Tier']=='🏆 Champion (top 10%)').sum()):,}", "top-decile profit", "#f59e0b")])
    c1, c2 = st.columns(2)
    with c1:
        t = cust.nlargest(15, "Profit").reset_index(drop=True)
        fig = px.bar(t[::-1], x="Profit", y="Customer Id", orientation="h", color="Profit", color_continuous_scale="Blues",
                     hover_data={"Customer Name": True, "Customer Segment": True, "Revenue": True})
        sel = chart(fig_style(fig, "🏆 Top 15 customers by profit — click one", 460, xtitle="Profit $"), key="cust_top", selectable=True)
        idx = sel_point(sel)
        pick = None
        if idx is not None and 0 <= idx < len(t):
            pick = t.iloc[len(t) - 1 - idx]  # bar[::-1] reverses rows
    with c2:
        t2 = cust.nsmallest(15, "Profit").reset_index(drop=True)
        fig = px.bar(t2, x="Profit", y="Customer Id", orientation="h", color="Profit", color_continuous_scale="RdYlGn")
        chart(fig_style(fig, "🔴 Bottom 15 customers by profit (loss tail)", 460, xtitle="Profit $"))
    if pick is not None:
        st.success(f"**Customer {int(pick['Customer Id'])} — {pick['Customer Name']}** ({pick['Customer Segment']}, {pick['Customer Country']}) · "
                   f"Profit {money(pick.Profit)} · Revenue {money(pick.Revenue)} · Margin {pick['Margin %']:.1f}% · {int(pick.Orders)} orders · Tier: {pick['Value Tier']}")
        sub = f[f["Customer Id"] == pick["Customer Id"]]
        cc1, cc2 = st.columns(2)
        with cc1: st.dataframe(styled(agg(sub, ["Category Name"]).head(10)), use_container_width=True, hide_index=True)
        with cc2: st.dataframe(styled(agg(sub, ["Shipping Mode"])), use_container_width=True, hide_index=True)
    else:
        st.caption("👆 Click a bar in the Top-15 chart to open that customer's profile (top categories & shipping modes).")
    # concentration curve
    srt = cust.sort_values("Profit", ascending=False).reset_index(drop=True)
    conc = pd.DataFrame({"customers_pct": np.arange(1, len(srt) + 1) / max(len(srt), 1) * 100,
                         "cum_profit_pct": srt.Profit.cumsum().values / prof * 100 if prof else 0}) if len(srt) else pd.DataFrame()
    if len(conc):
        fig = px.line(conc, x="customers_pct", y="cum_profit_pct", title="Profit concentration curve — % of profit held by top X% of customers")
        fig.add_vline(x=10, line_dash="dash", annotation_text="Top 10%")
        fig.add_vline(x=25, line_dash="dash", annotation_text="Top 25%")
        chart(fig_style(fig, None, 360, ytitle="% of total profit", xtitle="% of customers (best first)"))
    st.markdown('<div class="sect">Customer table</div>', unsafe_allow_html=True)
    st.dataframe(show_cust.sort_values("Profit", ascending=False).style.format(
        {"Revenue": money, "Profit": money, "Margin %": "{:.1f}%", "AvgMargin": "{:.2f}", "LossShare": "{:.0%}", "Customer Value Index": money}),
        use_container_width=True, hide_index=True)
    st.download_button("⬇ Download customer table (CSV)", show_cust.to_csv(index=False).encode(), "customers.csv", "text/csv")

elif page == "📦 Product & Category":
    st.markdown('<div class="sect">Product & Category Performance</div><div class="sectsub">Treemap size = revenue, colour = margin. Heatmap exposes loss-making Market × Category pockets.</div>', unsafe_allow_html=True)
    g = agg(f, ["Category Name", "Department Name"])
    if len(g):
        fig = px.treemap(g, path=["Department Name", "Category Name"], values="Revenue", color="Margin %",
                         color_continuous_scale="RdYlGn", hover_data=["Profit", "Orders"])
        chart(fig_style(fig, "Category treemap — Department › Category (colour = margin %)", 520))
    piv = f.pivot_table(index="Category Name", columns="Market", values="Margin", aggfunc="mean") * 100
    if not piv.empty:
        fig = px.imshow(piv, text_auto=".0f", color_continuous_scale="RdYlGn", aspect="auto",
                        title="Category × Market average margin % (red = loss-making pockets)")
        chart(fig_style(fig, None, 620))
    prod = agg(f, ["Product Name", "Category Name"]).reset_index(drop=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="sect">⚠️ High-revenue, low-margin products</div>', unsafe_allow_html=True)
        if len(prod):
            risky = prod[prod.Revenue >= prod.Revenue.quantile(0.75)].sort_values("Margin %").head(20)
            st.dataframe(styled(risky), use_container_width=True, hide_index=True)
    with c2:
        st.markdown('<div class="sect">Top products by profit</div>', unsafe_allow_html=True)
        st.dataframe(styled(prod.head(20)), use_container_width=True, hide_index=True)
    if len(prod):
        fig = px.scatter(prod.head(60), x="Revenue", y="Margin %", size="Orders", color="Profit",
                         hover_name="Product Name", color_continuous_scale="RdYlGn")
        fig.add_hline(y=0, line_dash="dash", line_color="#f43f5e")
        chart(fig_style(fig, "Product revenue vs margin (top-60) — bottom-right = danger zone", 420, ytitle="Margin %", xtitle="Revenue $"))
    st.download_button("⬇ Download product table (CSV)", prod.to_csv(index=False).encode(), "products.csv", "text/csv")

elif page == "🏷️ Discount Analyzer":
    st.markdown('<div class="sect">Discount Impact Analyzer</div><div class="sectsub">Find the discount threshold where margin collapses, then simulate policy changes live.</div>', unsafe_allow_html=True)
    if len(f):
        bands = f.groupby("DiscountBand", observed=True).agg(Orders=("Sales", "size"), Revenue=("Sales", "sum"),
            Profit=("Order Profit Per Order", "sum"), AvgMargin=("Margin", "mean"),
            AvgProfitRatio=("Order Item Profit Ratio", "mean"), LossShare=("IsLoss", "mean")).reset_index()
        bands["Margin %"] = bands.Profit / bands.Revenue * 100
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(bands, x="DiscountBand", y="Margin %", color="Margin %", color_continuous_scale="RdYlGn",
                         text="Margin %", title="Margin % by discount band")
            fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside")
            chart(fig_style(fig, None, 380))
        with c2:
            fig = go.Figure()
            fig.add_scatter(x=bands.DiscountBand, y=bands["Margin %"], mode="lines+markers", name="Margin %", marker=dict(color="#0ea5a4", size=10), line=dict(color="#0ea5a4", width=3))
            fig.add_scatter(x=bands.DiscountBand, y=bands.LossShare * 100, mode="lines+markers", name="Loss share %", marker=dict(color="#f43f5e", size=10), line=dict(color="#f43f5e", width=3))
            chart(fig_style(fig, "Margin % vs loss share % by discount band", 380, ytitle="%"))
        st.dataframe(bands.style.format({"Revenue": money, "Profit": money, "Margin %": "{:.1f}%", "AvgMargin": "{:.2f}",
                                          "AvgProfitRatio": "{:.2f}", "LossShare": "{:.1%}"}), use_container_width=True, hide_index=True)
        st.info(f"Correlation(discount rate, profit ratio) = **{f[['Order Item Discount Rate','Order Item Profit Ratio']].corr().iloc[0,1]:.2f}** · "
                f"Correlation(discount rate, margin) = **{f[['Order Item Discount Rate','Margin']].corr().iloc[0,1]:.2f}** (directional, not causal)")
        st.markdown('<div class="sect">🔮 What-if discount simulator</div><div class="sectsub">Drag the slider — the curve shows estimated profit at every shift; the marker is your scenario. Assumes price/qty unchanged, extra discount flows 1:1 against profit.</div>', unsafe_allow_html=True)
        delta = st.slider("Shift every discount rate by (percentage points)", -0.10, 0.15, 0.0, step=0.01, format="%+.2f", key="whatif_delta")
        shifts = np.round(np.arange(-0.10, 0.151, 0.01), 2)
        scen_profit = []
        for d in shifts:
            nr = (f["Order Item Discount Rate"] + d).clip(0, 0.9)
            scen_profit.append(float((f["Order Profit Per Order"] + (f.Sales * (1 - nr) - f["Order Item Total"])).sum()))
        scen = pd.DataFrame({"Shift": shifts, "Est. profit": scen_profit})
        fig = go.Figure()
        fig.add_scatter(x=scen.Shift, y=scen["Est. profit"], mode="lines", line=dict(color="#2563eb", width=3), name="Estimated profit")
        cur = scen.iloc[(scen.Shift - delta).abs().argsort()[:1]]
        fig.add_scatter(x=cur.Shift, y=cur["Est. profit"], mode="markers", marker=dict(color="#f43f5e", size=16, symbol="star"), name="Your scenario")
        fig.add_hline(y=prof, line_dash="dash", line_color="#16a34a", annotation_text=f"Today {money(prof)}")
        chart(fig_style(fig, "Estimated total profit vs discount shift", 400, ytitle="Est. profit $", xtitle="Discount shift"))
        new_rate = (f["Order Item Discount Rate"] + delta).clip(0, 0.9)
        new_profit = float((f["Order Profit Per Order"] + (f.Sales * (1 - new_rate) - f["Order Item Total"])).sum())
        kpi_cards([("Today's profit", money(prof), "current view", "#16a34a"),
                   (f"Profit at {delta:+.0%} shift", money(new_profit), f"{pct(new_profit/prof-1 if prof else 0)} vs today", "#f43f5e" if new_profit < prof else "#0ea5a4"),
                   ("New margin", pct(new_profit / rev if rev else 0), f"was {pct(margin)}", "#8b5cf6")])
        scen["Est. margin %"] = scen["Est. profit"] / rev * 100 if rev else 0
        scen["Shift"] = scen.Shift.map(lambda d: f"{d:+.0%}")
        st.dataframe(scen.style.format({"Est. profit": money, "Est. margin %": "{:.1f}%"}), use_container_width=True, hide_index=True)

elif page == "🌍 Markets & Regions":
    st.markdown('<div class="sect">Market & Regional Profit</div><div class="sectsub">Where is revenue strong but profit weak? Sunburst zooms Market › Region › Category.</div>', unsafe_allow_html=True)
    sun_data = f.groupby(["Market", "Order Region", "Category Name"]).agg(Profit=("Order Profit Per Order", "sum"), Revenue=("Sales", "sum")).reset_index()
    sun_data = sun_data[sun_data.Revenue > 0]
    if len(sun_data):
        fig = px.sunburst(sun_data, path=["Market", "Order Region", "Category Name"], values="Revenue",
                          color="Profit", color_continuous_scale="RdYlGn", hover_data=["Profit"])
        chart(fig_style(fig, "Market explorer (colour = profit)", 540))
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="sect">By Market</div>', unsafe_allow_html=True)
        st.dataframe(styled(agg(f, ["Market"])), use_container_width=True, hide_index=True)
    with c2:
        st.markdown('<div class="sect">By Order Region</div>', unsafe_allow_html=True)
        st.dataframe(styled(agg(f, ["Order Region"])), use_container_width=True, hide_index=True)
    piv = f.pivot_table(index="Order Region", columns="Customer Segment", values="Margin", aggfunc="mean") * 100
    if not piv.empty:
        fig = px.imshow(piv, text_auto=".0f", color_continuous_scale="RdYlGn", aspect="auto")
        chart(fig_style(fig, "Region × Segment average margin %", 520))
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="sect">Top 20 order countries by profit</div>', unsafe_allow_html=True)
        st.dataframe(styled(agg(f, ["Order Country"]).head(20)), use_container_width=True, hide_index=True)
    with c2:
        st.markdown('<div class="sect">Shipping mode economics</div>', unsafe_allow_html=True)
        st.dataframe(styled(agg(f, ["Shipping Mode"])), use_container_width=True, hide_index=True)

else:  # Data & Insights
    st.markdown('<div class="sect">Data & Insights</div><div class="sectsub">Live findings for the current filters, recommendations, method notes and exports.</div>', unsafe_allow_html=True)
    if len(f):
        seg_g = agg(f, ["Customer Segment"]); cat_g = agg(f, ["Category Name"]); mkt_g = agg(f, ["Market"])
        cards = [
            ("🎯 Margin verdict", f"{pct(margin)} margin on {money(rev)} revenue; {pct(f.IsLoss.mean())} of orders lose money — revenue growth alone is not profit growth."),
            ("🏆 Best segment", f"{seg_g.iloc[0]['Customer Segment']} leads at {seg_g.iloc[0]['Margin %']:.1f}% margin. Tailor discount authority by segment instead of one-size-fits-all."),
            ("📦 Top category", f"{cat_g.iloc[0]['Category Name']} contributes the most profit ({money(cat_g.iloc[0].Profit)}). Protect it in promotions; audit the negative tail for repricing/exit."),
            ("🌍 Top market", f"{mkt_g.iloc[0]['Market']} is the profit leader ({money(mkt_g.iloc[0].Profit)}). Check Markets tab for strong-revenue/weak-profit pockets."),
            ("🏷️ Discount bleed", f"{money(f['Order Item Discount'].sum())} given away ({pct(f['Order Item Discount'].sum()/rev if rev else 0)} of revenue) at avg {pct(f['Order Item Discount Rate'].mean())} — see the erosion threshold in the Discount Analyzer."),
            ("👥 Customer tail", f"{int((agg(f, ['Customer Id']).Profit<0).sum()):,} customers are loss-making in aggregate. Reprice, set minimums/caps, or reduce service cost for this tail."),
        ]
        for i in range(0, len(cards), 3):
            cols = st.columns(3)
            for col, (t, txt) in zip(cols, cards[i:i+3]):
                col.markdown(f'<div class="card"><h3>{t}</h3><p>{txt}</p></div>', unsafe_allow_html=True)
    st.markdown('<div class="sect">Recommendations</div>', unsafe_allow_html=True)
    for t, txt in [("1 · Segment-based discount authority", "Margin floor + manager approval beyond the erosion band (Discount Analyzer)."),
                   ("2 · Customer value tiers", "Invest in Champions; reprice/cap the loss-making tail with minimum-order rules."),
                   ("3 · Product cleanup", "Reprice, bundle or exit loss-making products; stop promoting high-revenue/negative-margin items."),
                   ("4 · Market playbooks", "Fix cost-to-serve (shipping mode, late delivery) where revenue is strong but profit is weak."),
                   ("5 · Profit-based incentives", "Reward margin & Customer Value Index, not revenue alone — review monthly.")]:
        st.markdown(f'<div class="card"><h3>{t}</h3><p>{txt}</p></div>', unsafe_allow_html=True)
    with st.expander("🧪 Method & data quality", expanded=False):
        st.markdown(f"Source: `APL_Logistics.csv` · {RAW_ROWS:,} raw rows → {len(df):,} clean rows after dedup + removing missing/non-positive sales. "
                    "Encoding latin-1 (accented names). Profit = `Order Profit Per Order` (cross-checked vs `Benefit per order`). "
                    "Margin = Profit ÷ Sales. What-if discounts are directional (extra discount flows 1:1 against profit), not causal forecasts. "
                    "Full detail: `outputs/research_report.md` · `outputs/executive_summary.md` (regenerate with `py analysis.py`).")
    cols = [c for c in ["Customer Id", "Customer Segment", "Category Name", "Department Name", "Product Name", "Market", "Order Region",
                        "Order Country", "Sales", "Order Item Discount Rate", "Order Item Profit Ratio", "Order Profit Per Order",
                        "Margin", "Order Status", "Shipping Mode"] if c in f.columns]
    st.markdown(f'<div class="sect">Filtered order records ({len(f):,})</div>', unsafe_allow_html=True)
    st.dataframe(f[cols].head(1000), use_container_width=True, hide_index=True)
    st.download_button("⬇ Download filtered orders (CSV)", f[cols].to_csv(index=False).encode(), "filtered_orders.csv", "text/csv")

st.markdown("---")
st.caption("APL Logistics (KWE Group) · Customer, Product & Profitability Performance Analysis · Streamlit + Plotly · UI: gradient hero, glass KPI cards, click-to-drill-down charts, dark mode")
