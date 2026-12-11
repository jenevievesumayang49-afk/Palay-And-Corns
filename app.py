"""Palay & Corns - Rice and Corn Monthly Stocks Dashboard (Streamlit)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_PATH = Path(__file__).parent / "data" / "rice_corn_stocks.csv"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
COLORS = {"Rice": "#2E7D32", "Corn": "#F9A825"}
SECTOR_COLORS = {"Household": "#6D4C41", "Commercial": "#1E88E5", "NFA": "#8E24AA"}

st.set_page_config(page_title="Palay & Corns", page_icon="🌾", layout="wide")

st.markdown(
    """
    <style>
    .hero {background: linear-gradient(120deg,#2E7D32,#9CCC65); padding: 1.6rem 2rem;
           border-radius: 14px; color: white; margin-bottom: 1rem;}
    .hero h1 {margin: 0; font-size: 2.2rem; color: white;}
    .hero p {margin: .3rem 0 0; opacity: .95;}
    div[data-testid="stMetric"] {background:#F3F7EC; border:1px solid #DCE8C8;
           padding: .8rem 1rem; border-radius: 12px;}
    </style>
    <div class="hero">
      <h1>🌾 Palay &amp; Corns</h1>
      <p>Monthly total stocks inventory of rice and corn by sector, 1980 to 2026.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading data...")
def load_data(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path, skiprows=1)            # first line is the file title
    raw.columns = [c.strip() for c in raw.columns]
    long = raw.melt(id_vars=["Sector", "Year"], value_vars=MONTHS,
                    var_name="Month", value_name="Stock")
    long["Stock"] = pd.to_numeric(long["Stock"], errors="coerce")  # ".." -> NaN
    long[["Commodity", "StockType"]] = long["Sector"].str.extract(r"^(\w+):\s*(\w+)")
    long["MonthNum"] = long["Month"].map({m: i + 1 for i, m in enumerate(MONTHS)})
    long["Date"] = pd.to_datetime(dict(year=long["Year"], month=long["MonthNum"], day=1))
    return long.dropna(subset=["Stock"]).sort_values("Date").reset_index(drop=True)


def fmt(n: float) -> str:
    return f"{n:,.0f}"


try:
    df = load_data(DATA_PATH)
except FileNotFoundError:
    st.error(f"Data file not found: {DATA_PATH}. Make sure data/rice_corn_stocks.csv is in the repo.")
    st.stop()

# ---------------- Sidebar filters ----------------
st.sidebar.header("Filters")
commodity = st.sidebar.radio("Commodity", ["Rice", "Corn"], horizontal=True)
y_min, y_max = int(df["Year"].min()), int(df["Year"].max())
year_range = st.sidebar.slider("Year range", y_min, y_max, (2000, y_max))
st.sidebar.caption("Figures are stock volumes as given in the source CSV (assumed metric tons). "
                   "Months marked '..' in the source are treated as not yet reported.")

mask = (df["Year"].between(*year_range))
view = df[mask & (df["Commodity"] == commodity)]
total = view[view["StockType"] == "Total"]
parts = view[view["StockType"] != "Total"]

if total.empty:
    st.warning("No data for this selection.")
    st.stop()

# ---------------- KPIs ----------------
latest = total.iloc[-1]
prev_year = total[total["Date"] == latest["Date"] - pd.DateOffset(years=1)]
yoy = None
if not prev_year.empty and prev_year["Stock"].iloc[0] > 0:
    yoy = (latest["Stock"] / prev_year["Stock"].iloc[0] - 1) * 100
peak = total.loc[total["Stock"].idxmax()]
low = total.loc[total["Stock"].idxmin()]

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"Latest total ({latest['Month'][:3]} {latest['Year']})", fmt(latest["Stock"]),
          f"{yoy:+.1f}% vs last year" if yoy is not None else None)
c2.metric("Average monthly stock", fmt(total["Stock"].mean()))
c3.metric(f"Peak ({peak['Month'][:3]} {peak['Year']})", fmt(peak["Stock"]))
c4.metric(f"Lowest ({low['Month'][:3]} {low['Year']})", fmt(low["Stock"]))

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📈 Trend", "🗓️ Seasonality", "🏬 Sectors", "🌽 Rice vs Corn", "📄 Data"])

# ---------------- Trend ----------------
with tab1:
    fig = px.line(total, x="Date", y="Stock", title=f"{commodity}: total monthly stock",
                  color_discrete_sequence=[COLORS[commodity]])
    fig.update_layout(yaxis_title="Stock", xaxis_title=None, hovermode="x unified")
    st.plotly_chart(fig, width="stretch")

    yearly = total.groupby("Year", as_index=False)["Stock"].mean()
    fig2 = px.bar(yearly, x="Year", y="Stock", title="Average monthly stock per year",
                  color_discrete_sequence=[COLORS[commodity]])
    fig2.update_layout(yaxis_title="Average stock")
    st.plotly_chart(fig2, width="stretch")

# ---------------- Seasonality ----------------
with tab2:
    heat = total.pivot_table(index="Year", columns="Month", values="Stock").reindex(columns=MONTHS)
    fig = px.imshow(heat, aspect="auto", color_continuous_scale="YlGn",
                    title=f"{commodity}: total stock by year and month", labels=dict(color="Stock"))
    st.plotly_chart(fig, width="stretch")

    seasonal = total.groupby("Month")["Stock"].mean().reindex(MONTHS).reset_index()
    fig = px.bar(seasonal, x="Month", y="Stock", title="Average stock by month (selected years)",
                 color_discrete_sequence=[COLORS[commodity]])
    st.plotly_chart(fig, width="stretch")

# ---------------- Sectors ----------------
with tab3:
    fig = px.area(parts, x="Date", y="Stock", color="StockType",
                  color_discrete_map=SECTOR_COLORS,
                  title=f"{commodity}: stock by sector (Household, Commercial, NFA)")
    fig.update_layout(xaxis_title=None, legend_title="Sector")
    st.plotly_chart(fig, width="stretch")

    share = parts[parts["Date"] == parts["Date"].max()]
    if share["Stock"].sum() > 0:
        fig = px.pie(share, names="StockType", values="Stock", hole=0.45,
                     color="StockType", color_discrete_map=SECTOR_COLORS,
                     title=f"Sector share, {share['Month'].iloc[0]} {share['Year'].iloc[0]}")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("No sector stock reported for the latest month.")

# ---------------- Rice vs Corn ----------------
with tab4:
    both = df[mask & (df["StockType"] == "Total")]
    fig = px.line(both, x="Date", y="Stock", color="Commodity", color_discrete_map=COLORS,
                  title="Total stock: rice vs corn")
    fig.update_layout(xaxis_title=None, hovermode="x unified")
    st.plotly_chart(fig, width="stretch")

# ---------------- Data ----------------
with tab5:
    table = view[["Date", "Year", "Month", "Sector", "Stock"]].copy()
    table["Date"] = table["Date"].dt.strftime("%Y-%m")
    st.dataframe(table, width="stretch", hide_index=True)
    st.download_button("⬇️ Download filtered data (CSV)", table.to_csv(index=False).encode("utf-8"),
                       file_name=f"{commodity.lower()}_stocks_{year_range[0]}_{year_range[1]}.csv",
                       mime="text/csv")

st.divider()
st.caption("Palay & Corns · Built with Streamlit and Plotly")
