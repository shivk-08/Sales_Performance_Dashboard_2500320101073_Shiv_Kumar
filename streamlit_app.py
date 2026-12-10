
import streamlit as st
import pandas as pd
import plotly.express as px

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Sales Performance Dashboard",
    page_icon="📊",
    layout="wide"
)

# ---------------- PROFESSIONAL LIGHT THEME ----------------
st.markdown("""
<style>
.stApp {
    background: #f5f7fb;
    color: #172033;
}

[data-testid="stSidebar"] {
    background: #e9eff8;
    border-right: 1px solid #dce4ef;
}

[data-testid="stMetric"] {
    background: white;
    padding: 22px;
    border-radius: 15px;
    border: 1px solid #e1e7f0;
    box-shadow: 0 4px 12px rgba(0,0,0,0.04);
}

[data-testid="stMetricLabel"] {
    color: #64748b !important;
}

[data-testid="stMetricValue"] {
    color: #173b70 !important;
    font-weight: 750;
}

h1, h2, h3 {
    color: #173b70 !important;
}

p, label {
    color: #334155;
}

.stButton button, .stDownloadButton button {
    background: #2563eb;
    color: white;
    border-radius: 9px;
    border: none;
}

.stButton button:hover, .stDownloadButton button:hover {
    background: #1d4ed8;
    color: white;
}
</style>
""", unsafe_allow_html=True)


# ---------------- LOAD DATA ----------------
@st.cache_data
def load_data():
    paths = [
        "data/processed/superstore_clean.csv",
        "superstore_clean.csv"
    ]

    for path in paths:
        try:
            return pd.read_csv(path)
        except FileNotFoundError:
            continue

    return None


df = load_data()

st.sidebar.title("📊 SUPERSTORE")
st.sidebar.caption("Sales Intelligence Platform")

if df is None:
    st.error("Dataset not found. Please check your CSV file location.")
    st.stop()

df.columns = df.columns.str.strip()


# ---------------- COLUMN DETECTION ----------------
def find_col(options):
    for col in options:
        if col in df.columns:
            return col
    return None


sales_col = find_col(["Sales", "sales"])
profit_col = find_col(["Profit", "profit"])
order_col = find_col(["Order ID", "Order_ID", "order_id"])
date_col = find_col(["Order Date", "Order_Date", "order_date"])
region_col = find_col(["Region", "region"])
category_col = find_col(["Category", "category"])
product_col = find_col(["Product Name", "Product_Name", "product_name"])
state_col = find_col(["State", "state"])

required = [
    sales_col, profit_col, order_col, date_col,
    region_col, category_col, product_col
]

if any(col is None for col in required):
    st.error("Some required columns are missing from your dataset.")
    st.write("Available columns:", list(df.columns))
    st.stop()

df[sales_col] = pd.to_numeric(df[sales_col], errors="coerce")
df[profit_col] = pd.to_numeric(df[profit_col], errors="coerce")
df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

df = df.dropna(subset=[sales_col, profit_col, date_col])


# ---------------- CHART STYLE FUNCTION ----------------
def style_chart(fig):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(
            family="Arial",
            size=13,
            color="#172033"
        ),
        title=dict(
            font=dict(size=19, color="#173b70")
        ),
        xaxis=dict(
            title_font=dict(color="#172033"),
            tickfont=dict(color="#334155"),
            gridcolor="#e5eaf1",
            zerolinecolor="#cbd5e1"
        ),
        yaxis=dict(
            title_font=dict(color="#172033"),
            tickfont=dict(color="#334155"),
            gridcolor="#e5eaf1",
            zerolinecolor="#cbd5e1"
        ),
        legend=dict(
            font=dict(color="#172033")
        ),
        margin=dict(l=20, r=20, t=60, b=30)
    )
    return fig


# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.header("🔎 Filters")

regions = sorted(df[region_col].dropna().unique())
categories = sorted(df[category_col].dropna().unique())

selected_regions = st.sidebar.multiselect(
    "Select Region",
    regions,
    default=regions
)

selected_categories = st.sidebar.multiselect(
    "Select Category",
    categories,
    default=categories
)

years = sorted(df[date_col].dt.year.dropna().unique())

selected_years = st.sidebar.multiselect(
    "Select Year",
    years,
    default=years
)

filtered = df[
    df[region_col].isin(selected_regions)
    & df[category_col].isin(selected_categories)
    & df[date_col].dt.year.isin(selected_years)
].copy()

if filtered.empty:
    st.warning("No data available for the selected filters.")
    st.stop()


# ---------------- DASHBOARD HEADER ----------------
st.title("📊 Sales Performance Dashboard")
st.caption("Retail & E-commerce Business Intelligence | Superstore Dataset")

st.divider()


# ---------------- KPI CARDS ----------------
total_sales = filtered[sales_col].sum()
total_profit = filtered[profit_col].sum()
total_orders = filtered[order_col].nunique()
avg_sales = filtered[sales_col].mean()

c1, c2, c3, c4 = st.columns(4)

c1.metric("💰 Total Sales", f"${total_sales:,.2f}")
c2.metric("📈 Total Profit", f"${total_profit:,.2f}")
c3.metric("🛒 Total Orders", f"{total_orders:,}")
c4.metric("📦 Average Sales", f"${avg_sales:,.2f}")

st.divider()


# ---------------- SALES TREND ----------------
st.subheader("📅 Monthly Sales Trend")

monthly = (
    filtered.groupby(filtered[date_col].dt.to_period("M"))[sales_col]
    .sum()
    .reset_index()
)

monthly.columns = ["Month", "Sales"]
monthly["Month"] = monthly["Month"].astype(str)

fig_trend = px.line(
    monthly,
    x="Month",
    y="Sales",
    markers=True,
    title="Monthly Revenue Growth"
)

st.plotly_chart(
    style_chart(fig_trend),
    use_container_width=True
)


# ---------------- REGIONAL & CATEGORY ANALYSIS ----------------
left, right = st.columns(2)

with left:
    st.subheader("🌎 Regional Sales")

    regional = (
        filtered.groupby(region_col)[sales_col]
        .sum()
        .reset_index()
        .sort_values(sales_col, ascending=True)
    )

    fig_region = px.bar(
        regional,
        x=sales_col,
        y=region_col,
        orientation="h",
        color=sales_col,
        title="Sales by Region"
    )

    st.plotly_chart(
        style_chart(fig_region),
        use_container_width=True
    )


with right:
    st.subheader("🗂️ Category Analysis")

    category = (
        filtered.groupby(category_col)[sales_col]
        .sum()
        .reset_index()
    )

    fig_category = px.pie(
        category,
        names=category_col,
        values=sales_col,
        hole=0.45,
        title="Sales Distribution"
    )

    st.plotly_chart(
        style_chart(fig_category),
        use_container_width=True
    )


# ---------------- TOP PRODUCTS ----------------
st.divider()
st.subheader("🏆 Top 10 Products")

top_products = (
    filtered.groupby(product_col)[sales_col]
    .sum()
    .nlargest(10)
    .reset_index()
    .sort_values(sales_col)
)

fig_products = px.bar(
    top_products,
    x=sales_col,
    y=product_col,
    orientation="h",
    color=sales_col,
    title="Top Performing Products"
)

st.plotly_chart(
    style_chart(fig_products),
    use_container_width=True
)


# ---------------- DATA TABLE ----------------
st.divider()
st.subheader("📋 Detailed Sales Data")

st.dataframe(
    filtered.head(100),
    use_container_width=True,
    hide_index=True
)


# ---------------- DOWNLOAD ----------------
csv = filtered.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Download Filtered Sales Data",
    data=csv,
    file_name="sales_report.csv",
    mime="text/csv"
)

st.sidebar.divider()
st.sidebar.success("Dashboard Loaded Successfully")
st.sidebar.caption("Sales Performance Analytics")
