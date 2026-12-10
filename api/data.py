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

    monthly = defaultdict(float)
    regional = defaultdict(float)
    category_sales = defaultdict(float)
    product_sales = defaultdict(float)
    for row in rows:
        monthly[row["order_date"][:7]] += row["sales"]
        regional[row["region"]] += row["sales"]
        category_sales[row["category"]] += row["sales"]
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
        "monthly": [{"month": key, "sales": monthly[key]} for key in sorted(monthly)],
        "regional": [{"name": key, "sales": regional[key]} for key in sorted(regional)],
        "categories": [{"name": key, "sales": category_sales[key]} for key in sorted(category_sales)],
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
