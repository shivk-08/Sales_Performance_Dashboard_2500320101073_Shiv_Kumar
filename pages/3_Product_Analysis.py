
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Product Analysis",
    page_icon="🏆",
    layout="wide"
)

st.title("🏆 Product Performance Analysis")
st.caption("Analyze product sales, profitability and category performance.")

@st.cache_data
def load_data():
    return pd.read_csv("data/processed/superstore_clean.csv")

df = load_data()
df.columns = [
    col.strip().replace("_", " ").title().replace("Id", "ID")
    for col in df.columns
]

df["Sales"] = pd.to_numeric(df["Sales"], errors="coerce")
df["Profit"] = pd.to_numeric(df["Profit"], errors="coerce")

df = df.dropna(subset=["Sales", "Profit", "Product Name", "Category"])

# Sidebar Filters
st.sidebar.header("Product Filters")

categories = sorted(df["Category"].dropna().unique())

selected_categories = st.sidebar.multiselect(
    "Select Category",
    categories,
    default=categories
)

filtered = df[df["Category"].isin(selected_categories)]

if filtered.empty:
    st.warning("No product data available.")
    st.stop()

st.divider()

# KPI Cards
total_products = filtered["Product Name"].nunique()
total_sales = filtered["Sales"].sum()
total_profit = filtered["Profit"].sum()

a, b, c = st.columns(3)

a.metric("Total Products", f"{total_products:,}")
b.metric("Product Sales", f"${total_sales:,.2f}")
c.metric("Product Profit", f"${total_profit:,.2f}")

st.divider()

# Top 10 Products
st.subheader("🏆 Top 10 Products by Sales")

top_products = (
    filtered.groupby("Product Name")["Sales"]
    .sum()
    .nlargest(10)
    .reset_index()
    .sort_values("Sales")
)

fig1 = px.bar(
    top_products,
    x="Sales",
    y="Product Name",
    orientation="h",
    color="Sales",
    text_auto=".2s",
    title="Best Selling Products",
    template="plotly_white"
)

st.plotly_chart(fig1, use_container_width=True)

# Bottom 10 Products
st.subheader("📉 Bottom 10 Products by Sales")

bottom_products = (
    filtered.groupby("Product Name")["Sales"]
    .sum()
    .nsmallest(10)
    .reset_index()
    .sort_values("Sales")
)

fig2 = px.bar(
    bottom_products,
    x="Sales",
    y="Product Name",
    orientation="h",
    color="Sales",
    text_auto=".2s",
    title="Lowest Selling Products",
    template="plotly_white"
)

st.plotly_chart(fig2, use_container_width=True)

# Category Performance
st.subheader("📊 Category Performance")

category_data = (
    filtered.groupby("Category")[["Sales", "Profit"]]
    .sum()
    .reset_index()
)

fig3 = px.bar(
    category_data,
    x="Category",
    y=["Sales", "Profit"],
    barmode="group",
    title="Sales vs Profit by Category",
    template="plotly_white"
)

st.plotly_chart(fig3, use_container_width=True)

# Product Table
st.subheader("📋 Product Performance Table")

product_table = (
    filtered.groupby("Product Name")[["Sales", "Profit"]]
    .sum()
    .reset_index()
    .sort_values("Sales", ascending=False)
)

st.dataframe(
    product_table,
    use_container_width=True,
    hide_index=True
)

# Download
st.download_button(
    "⬇️ Download Product Report",
    data=product_table.to_csv(index=False).encode("utf-8"),
    file_name="product_performance.csv",
    mime="text/csv"
)

st.success("Product Analysis Loaded Successfully")
