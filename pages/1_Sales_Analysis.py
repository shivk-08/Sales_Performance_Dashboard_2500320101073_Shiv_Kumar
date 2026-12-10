
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Sales Analysis", page_icon="📈", layout="wide")

st.title("📈 Sales Analysis")
st.caption("Detailed revenue and sales performance analysis")

@st.cache_data
def load_data():
    return pd.read_csv("data/processed/superstore_clean.csv")

df = load_data()

df.columns = [
    col.strip().replace("_", " ").title().replace("Id", "ID")
    for col in df.columns
]


# Normalize column names
df.columns = [
    col.strip().lower().replace(" ", "_")
    for col in df.columns
]

date_col = "order_date"
sales_col = "sales"
profit_col = "profit"
category_col = "category"

df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
df[sales_col] = pd.to_numeric(df[sales_col], errors="coerce")
df[profit_col] = pd.to_numeric(df[profit_col], errors="coerce")
df = df.dropna(subset=[date_col, sales_col, profit_col])

st.divider()

# Filters
col1, col2 = st.columns(2)

with col1:
    categories = sorted(df[category_col].dropna().unique())
    selected_category = st.multiselect(
        "Select Category",
        categories,
        default=categories
    )

with col2:
    years = sorted(df[date_col].dt.year.dropna().unique())
    selected_year = st.multiselect(
        "Select Year",
        years,
        default=years
    )

filtered = df[
    df[category_col].isin(selected_category)
    & df[date_col].dt.year.isin(selected_year)
].copy()

if filtered.empty:
    st.warning("No data found for selected filters.")
    st.stop()

# KPIs
c1, c2, c3 = st.columns(3)

c1.metric("Total Sales", f"${filtered[sales_col].sum():,.2f}")
c2.metric("Total Profit", f"${filtered[profit_col].sum():,.2f}")
c3.metric("Total Records", f"{len(filtered):,}")

st.divider()

# Monthly sales
st.subheader("Monthly Sales Performance")

monthly = (
    filtered.groupby(filtered[date_col].dt.to_period("M"))[sales_col]
    .sum()
    .reset_index()
)

monthly.columns = ["Month", "Sales"]
monthly["Month"] = monthly["Month"].astype(str)

fig = px.area(
    monthly,
    x="Month",
    y="Sales",
    markers=True,
    title="Monthly Revenue Trend",
    template="plotly_white"
)

st.plotly_chart(fig, use_container_width=True)

# Category analysis
st.subheader("Category-wise Performance")

category_data = (
    filtered.groupby(category_col)[[sales_col, profit_col]]
    .sum()
    .reset_index()
)

fig2 = px.bar(
    category_data,
    x=category_col,
    y=sales_col,
    color=category_col,
    title="Sales by Category",
    template="plotly_white",
    text_auto=".2s"
)

st.plotly_chart(fig2, use_container_width=True)

# Profit analysis
fig3 = px.bar(
    category_data,
    x=category_col,
    y=profit_col,
    color=category_col,
    title="Profit by Category",
    template="plotly_white"
)

st.plotly_chart(fig3, use_container_width=True)

st.success("Sales Analysis Loaded Successfully")
