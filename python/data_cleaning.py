"""Clean Sample Superstore data; writes a consistent, auditable output."""
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORT = ROOT / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
REPORT.mkdir(parents=True, exist_ok=True)

KAGGLE_FILE = RAW / "Sample - Superstore.csv"
DEMO_FILE = RAW / "demo_superstore.csv"

COLUMN_MAP = {
    "Row ID": "row_id", "Order ID": "order_id", "Order Date": "order_date",
    "Ship Date": "ship_date", "Ship Mode": "ship_mode", "Customer ID": "customer_id",
    "Customer Name": "customer_name", "Segment": "segment",
    "Country/Region": "country", "Country": "country",
    "City": "city", "State": "state", "Postal Code": "postal_code",
    "Region": "region", "Product ID": "product_id", "Category": "category",
    "Sub-Category": "sub_category", "Product Name": "product_name",
    "Sales": "sales", "Quantity": "quantity", "Discount": "discount", "Profit": "profit"
}
REQUIRED = ["order_id", "order_date", "customer_id", "product_id", "region",
            "category", "product_name", "sales", "quantity"]

def load_source():
    path = KAGGLE_FILE if KAGGLE_FILE.exists() else DEMO_FILE
    if not path.exists():
        raise FileNotFoundError("Place Kaggle CSV at data/raw/Sample - Superstore.csv")
    # Classic Kaggle file can contain Windows-1252 characters.
    df = pd.read_csv(path, encoding="latin-1")
    return df, path.name

def main():
    raw, source_name = load_source()
    raw_count = len(raw)
    df = raw.rename(columns=COLUMN_MAP).copy()
    # Normalize names and trim text.
    for col in df.select_dtypes(include=["object", "str"]).columns:
        df[col] = df[col].astype("string").str.strip()
    for col in ["sales", "profit", "quantity", "discount", "postal_code"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["order_date", "ship_date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce", dayfirst=False)

    missing_required = [c for c in REQUIRED if c not in df.columns]
    if missing_required:
        raise ValueError(f"Missing expected columns after mapping: {missing_required}")

    # Flag rather than silently discard invalid values.
    reasons = pd.Series("", index=df.index, dtype="string")
    reasons.loc[df[REQUIRED].isna().any(axis=1)] += "missing_required;"
    if "sales" in df:
        reasons.loc[df["sales"] < 0] += "negative_sales;"
    if "quantity" in df:
        reasons.loc[df["quantity"] <= 0] += "nonpositive_quantity;"
    if "order_date" in df:
        reasons.loc[df["order_date"].isna()] += "invalid_order_date;"
    if "ship_date" in df:
        reasons.loc[df["ship_date"].isna()] += "invalid_ship_date;"

    # Exact duplicate lines are removed; duplicate Row ID values are also reported.
    duplicate_mask = df.duplicated(keep="first")
    reasons.loc[duplicate_mask] += "duplicate_row;"
    rejected_mask = reasons.ne("")
    rejected = df.loc[rejected_mask].copy()
    rejected["rejection_reason"] = reasons.loc[rejected_mask]

    clean = df.loc[~rejected_mask].copy()
    if "row_id" in clean.columns:
        clean = clean.drop_duplicates(subset=["row_id"], keep="first")

    clean["order_year"] = clean["order_date"].dt.year
    clean["order_month_num"] = clean["order_date"].dt.month
    clean["order_month"] = clean["order_date"].dt.strftime("%Y-%m")
    clean["shipping_days"] = (clean["ship_date"] - clean["order_date"]).dt.days
    clean["profit_margin"] = np.where(clean["sales"] != 0, clean["profit"] / clean["sales"], np.nan)

    # Canonical column order; absent optional fields are added as nulls for SQL consistency.
    canonical = ["row_id","order_id","order_date","ship_date","ship_mode","customer_id",
        "customer_name","segment","country","city","state","postal_code","region",
        "product_id","category","sub_category","product_name","sales","quantity",
        "discount","profit","order_year","order_month_num","order_month",
        "shipping_days","profit_margin"]
    for c in canonical:
        if c not in clean.columns:
            clean[c] = pd.NA
    clean = clean[canonical]

    clean.to_csv(OUT / "superstore_clean.csv", index=False, date_format="%Y-%m-%d")
    rejected.to_csv(OUT / "rejected_rows.csv", index=False, date_format="%Y-%m-%d")

    quality = pd.DataFrame([
        ["source_file", source_name],
        ["source_rows", raw_count],
        ["clean_rows", len(clean)],
        ["rejected_rows", len(rejected)],
        ["duplicate_rows", int(duplicate_mask.sum())],
        ["missing_required_rows", int(reasons.str.contains("missing_required").sum())],
        ["negative_sales_rows", int((pd.to_numeric(df["sales"], errors="coerce") < 0).sum())],
        ["invalid_order_date_rows", int(df["order_date"].isna().sum())],
        ["source_sales_non_null", float(pd.to_numeric(df["sales"], errors="coerce").sum())],
        ["clean_sales", float(clean["sales"].sum())],
        ["rejected_sales", float(pd.to_numeric(rejected.get("sales", pd.Series(dtype=float)), errors="coerce").sum())],
    ], columns=["metric","value"])
    quality.to_csv(REPORT / "data_quality_report.csv", index=False)

    print(f"Source: {source_name}")
    print(f"Rows: source={raw_count:,}, clean={len(clean):,}, rejected={len(rejected):,}")
    print(f"Clean sales total: {clean['sales'].sum():,.2f}")
    print(f"Saved: {OUT / 'superstore_clean.csv'}")
    print(f"Saved: {REPORT / 'data_quality_report.csv'}")

if __name__ == "__main__":
    main()
