
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Regional Analysis",
    page_icon="🌎",
    layout="wide"
)

st.title("🌎 Regional Analysis")
st.caption("Explore sales and profit performance across regions.")

@st.cache_data
def load_data():
    return pd.read_csv("data/processed/superstore_clean.csv")

df = load_data()
st.write("Available Columns:", df.columns.tolist())
df.columns = [
    col.strip().replace("_", " ").title().replace("Id", "ID")
    for col in df.columns
]

df["Sales"] = pd.to_numeric(df["Sales"], errors="coerce")
df["Profit"] = pd.to_numeric(df["Profit"], errors="coerce")

df = df.dropna(subset=["Sales", "Profit", "Region"])

# Sidebar filter
st.sidebar.header("Regional Filters")

regions = sorted(df["Region"].dropna().unique())

selected_regions = st.sidebar.multiselect(
    "Select Region",
    regions,
    default=regions
)

filtered = df[df["Region"].isin(selected_regions)]

if filtered.empty:
    st.warning("No data available for selected regions.")
    st.stop()

st.divider()

# KPI Cards
a, b, c = st.columns(3)

a.metric("Total Regional Sales", f"${filtered['Sales'].sum():,.2f}")
b.metric("Total Regional Profit", f"${filtered['Profit'].sum():,.2f}")
c.metric("Regions Selected", len(selected_regions))

st.divider()

# Regional Sales
st.subheader("Sales by Region")

region_sales = (
    filtered.groupby("Region")["Sales"]
    .sum()
    .reset_index()
    .sort_values("Sales", ascending=False)
)

fig1 = px.bar(
    region_sales,
    x="Region",
    y="Sales",
    color="Region",
    text_auto=".2s",
    title="Regional Sales Comparison",
    template="plotly_white"
)

st.plotly_chart(fig1, use_container_width=True)

# Regional Profit
st.subheader("Profit by Region")

region_profit = (
    filtered.groupby("Region")["Profit"]
    .sum()
    .reset_index()
)

fig2 = px.pie(
    region_profit,
    names="Region",
    values="Profit",
    hole=0.45,
    title="Regional Profit Distribution",
    template="plotly_white"
)

st.plotly_chart(fig2, use_container_width=True)

# State Analysis
if "State" in filtered.columns:
    st.subheader("Top 10 States by Sales")

    state_sales = (
        filtered.groupby("State")["Sales"]
        .sum()
        .nlargest(10)
        .reset_index()
        .sort_values("Sales")
    )

    fig3 = px.bar(
        state_sales,
        x="Sales",
        y="State",
        orientation="h",
        color="Sales",
        text_auto=".2s",
        title="Top Performing States",
        template="plotly_white"
    )

    st.plotly_chart(fig3, use_container_width=True)

# Data Table
st.subheader("Regional Data Summary")

st.dataframe(
    region_sales,
    use_container_width=True,
    hide_index=True
)

st.success("Regional Analysis Loaded Successfully")
