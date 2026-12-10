import csv
import json
from collections import defaultdict
from functools import lru_cache
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]
DATA_PATHS = (
    (ROOT / "data" / "processed" / "superstore_clean.csv", "cleaned"),
    (ROOT / "data" / "raw" / "demo_superstore.csv", "synthetic-demo"),
)
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y")
DEMO_YEARS = range(2020, 2026)
CSV_FIELDS = ("order_id", "order_date", "region", "category", "product_name", "sales", "profit")


def _column(row, name):
    normalized = {key.strip().lower().replace(" ", "_"): value for key, value in row.items()}
    return normalized[name]


def _parse_date(value):
    from datetime import datetime

    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue
    raise ValueError(f"Unsupported order date: {value!r}")


def _expand_demo_rows(seed_rows):
    rows = []
    for year in DEMO_YEARS:
        annual_adjustment = 1 + (year - 2024) * 0.035
        for index, seed in enumerate(seed_rows):
            row = seed.copy()
            row["order_id"] = seed["order_id"].replace("2024", str(year), 1)
            row["order_date"] = f"{year}{seed['order_date'][4:]}"
            if year == 2024:
                adjustment = 1
            else:
                variation = ((index * 3 + year) % 5 - 2) * 0.012
                adjustment = annual_adjustment * (1 + variation)
            row["sales"] = round(seed["sales"] * adjustment, 2)
            row["profit"] = round(seed["profit"] * adjustment, 2)
            rows.append(row)
    return rows


@lru_cache(maxsize=1)
def load_rows():
    for path, source in DATA_PATHS:
        if not path.is_file():
            continue

        with path.open("r", encoding="utf-8-sig", newline="") as file:
            rows = []
            for raw in csv.DictReader(file):
                row = {
                    "order_id": _column(raw, "order_id"),
                    "order_date": _parse_date(_column(raw, "order_date")).isoformat(),
                    "region": _column(raw, "region"),
                    "category": _column(raw, "category"),
                    "product_name": _column(raw, "product_name"),
                    "sales": float(_column(raw, "sales")),
                    "profit": float(_column(raw, "profit")),
                }
                rows.append(row)
        if not rows:
            raise ValueError(f"Dataset is empty: {path}")
        if source == "synthetic-demo":
            rows = _expand_demo_rows(rows)
        return rows, source

    raise FileNotFoundError("No dashboard dataset found in the deployment package.")


def build_payload(regions=None, categories=None, years=None):
    all_rows, source = load_rows()
    region_options = sorted({row["region"] for row in all_rows})
    category_options = sorted({row["category"] for row in all_rows})
    year_options = sorted({row["order_date"][:4] for row in all_rows})

    selected_regions = set(region_options) if regions is None else set(regions)
    selected_categories = set(category_options) if categories is None else set(categories)
    selected_years = set(year_options) if years is None else set(years)
    rows = [
        row for row in all_rows
        if row["region"] in selected_regions
        and row["category"] in selected_categories
        and row["order_date"][:4] in selected_years
    ]

    monthly = defaultdict(lambda: {"sales": 0.0, "profit": 0.0})
    yearly = defaultdict(lambda: {"sales": 0.0, "profit": 0.0})
    yearly_orders = defaultdict(set)
    regional = defaultdict(lambda: {"sales": 0.0, "profit": 0.0})
    category_totals = defaultdict(lambda: {"sales": 0.0, "profit": 0.0})
    product_sales = defaultdict(float)
    for row in rows:
        month = row["order_date"][:7]
        year = month[:4]
        monthly[month]["sales"] += row["sales"]
        monthly[month]["profit"] += row["profit"]
        yearly[year]["sales"] += row["sales"]
        yearly[year]["profit"] += row["profit"]
        yearly_orders[year].add(row["order_id"])
        regional[row["region"]]["sales"] += row["sales"]
        regional[row["region"]]["profit"] += row["profit"]
        category_totals[row["category"]]["sales"] += row["sales"]
        category_totals[row["category"]]["profit"] += row["profit"]
        product_sales[row["product_name"]] += row["sales"]

    sales = sum(row["sales"] for row in rows)
    profit = sum(row["profit"] for row in rows)
    return {
        "source": source,
        "options": {
            "regions": region_options,
            "categories": category_options,
            "years": year_options,
        },
        "summary": {
            "sales": sales,
            "profit": profit,
            "orders": len({row["order_id"] for row in rows}),
            "average_sale": sales / len(rows) if rows else 0,
            "records": len(rows),
        },
        "monthly": [
            {"month": key, **monthly[key]}
            for key in sorted(monthly)
        ],
        "yearly": [
            {"year": key, **yearly[key], "orders": len(yearly_orders[key])}
            for key in sorted(yearly)
        ],
        "regional": [
            {"name": key, **regional[key]}
            for key in sorted(regional)
        ],
        "categories": [
            {"name": key, **category_totals[key]}
            for key in sorted(category_totals)
        ],
        "products": [
            {"name": name, "sales": amount}
            for name, amount in sorted(product_sales.items(), key=lambda item: item[1], reverse=True)[:10]
        ],
        "rows": rows[:100],
        "csv_rows": rows,
    }


def _query_values(query, key):
    return [value for value in parse_qs(query).get(key, []) if value]


def response_for_query(query):
    filtered = _query_values(query, "filter") == ["1"]
    payload = build_payload(
        regions=_query_values(query, "region") if filtered else None,
        categories=_query_values(query, "category") if filtered else None,
        years=_query_values(query, "year") if filtered else None,
    )

    if _query_values(query, "download") == ["csv"]:
        from io import StringIO

        output = StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(payload["csv_rows"])
        body = output.getvalue().encode("utf-8")
        content_type = "text/csv; charset=utf-8"
        disposition = 'attachment; filename="sales_report.csv"'
    else:
        payload.pop("csv_rows")
        body = json.dumps(payload, allow_nan=False).encode("utf-8")
        content_type = "application/json; charset=utf-8"
        disposition = None

    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "public, max-age=60"),
    ]
    if disposition:
        headers.append(("Content-Disposition", disposition))
    return 200, headers, body


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, headers, body = response_for_query(urlsplit(self.path).query)
        self.send_response(status)
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)
