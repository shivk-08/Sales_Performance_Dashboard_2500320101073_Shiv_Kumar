import asyncio
import json
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from api import data as dashboard_data
from api.data import build_payload, handler, load_rows
from app import app as vercel_app


class DashboardApiTests(unittest.TestCase):
    def setUp(self):
        self.original_paths = dashboard_data.DATA_PATHS
        demo_path = Path(__file__).resolve().parents[1] / "data" / "raw" / "demo_superstore.csv"
        dashboard_data.DATA_PATHS = ((demo_path, "synthetic-demo"),)
        load_rows.cache_clear()

    def tearDown(self):
        dashboard_data.DATA_PATHS = self.original_paths
        load_rows.cache_clear()

    def request(self, path):
        server = HTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{server.server_port}{path}") as response:
                return response.headers, response.read()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def asgi_request(self, path, query=b"", method="GET"):
        messages = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            messages.append(message)

        asyncio.run(vercel_app({
            "type": "http",
            "method": method,
            "path": path,
            "query_string": query,
            "headers": [],
        }, receive, send))
        return messages

    def test_default_payload_contains_all_rows_and_unique_orders(self):
        source_rows, source = load_rows()
        payload = build_payload()

        self.assertEqual(payload["source"], source)
        self.assertEqual(payload["summary"]["records"], len(source_rows))
        self.assertEqual(
            payload["summary"]["orders"],
            len({row["order_id"] for row in source_rows}),
        )

    def test_synthetic_demo_spans_six_years(self):
        source_rows, source = load_rows()
        years = sorted({row["order_date"][:4] for row in source_rows})

        self.assertEqual(source, "synthetic-demo")
        self.assertEqual(years, ["2020", "2021", "2022", "2023", "2024", "2025"])
        self.assertEqual(len(source_rows), 72)

    def test_payload_includes_yearly_and_profit_breakdowns(self):
        payload = build_payload()

        self.assertEqual(len(payload["yearly"]), 6)
        self.assertTrue(all("profit" in row for row in payload["monthly"]))
        self.assertTrue(all("profit" in row for row in payload["regional"]))
        self.assertAlmostEqual(
            sum(row["sales"] for row in payload["yearly"]),
            payload["summary"]["sales"],
        )

    def test_filters_match_all_selected_dimensions(self):
        source_rows, _ = load_rows()
        selected = source_rows[0]
        payload = build_payload(
            regions=[selected["region"]],
            categories=[selected["category"]],
            years=[selected["order_date"][:4]],
        )

        self.assertGreater(payload["summary"]["records"], 0)
        self.assertTrue(all(
            row["region"] == selected["region"]
            and row["category"] == selected["category"]
            and row["order_date"].startswith(selected["order_date"][:4])
            for row in payload["csv_rows"]
        ))

    def test_explicit_empty_selection_returns_no_rows(self):
        payload = build_payload(regions=[], categories=[], years=[])

        self.assertEqual(payload["summary"]["records"], 0)
        self.assertEqual(payload["summary"]["orders"], 0)
        self.assertEqual(payload["csv_rows"], [])

    def test_http_endpoint_returns_json_payload(self):
        _, body = self.request("/")
        payload = json.loads(body)

        self.assertIn("summary", payload)
        self.assertIn("options", payload)
        self.assertIn("source", payload)

    def test_http_endpoint_honors_empty_selection(self):
        _, body = self.request("/?filter=1")
        payload = json.loads(body)

        self.assertEqual(payload["summary"]["records"], 0)

    def test_csv_download_uses_selected_filters(self):
        rows, _ = load_rows()
        selected = rows[0]
        query = urlencode({
            "filter": "1",
            "region": selected["region"],
            "category": selected["category"],
            "year": selected["order_date"][:4],
            "download": "csv",
        })
        headers, body = self.request(f"/?{query}")
        downloaded = body.decode("utf-8").splitlines()

        self.assertIn("text/csv", headers["Content-Type"])
        self.assertEqual(downloaded[0], "order_id,order_date,region,category,product_name,sales,profit")
        self.assertGreater(len(downloaded), 1)

    def test_vercel_asgi_entrypoint_serves_dashboard_and_data(self):
        page = self.asgi_request("/")
        api = self.asgi_request("/api/data")

        self.assertEqual(page[0]["status"], 200)
        self.assertIn(b"Sales Performance Dashboard", page[1]["body"])
        self.assertEqual(api[0]["status"], 200)
        self.assertEqual(json.loads(api[1]["body"])["source"], "synthetic-demo")

    def test_vercel_asgi_entrypoint_returns_not_found_for_unknown_path(self):
        response = self.asgi_request("/missing")

        self.assertEqual(response[0]["status"], 404)

    def test_vercel_asgi_entrypoint_supports_head(self):
        response = self.asgi_request("/", method="HEAD")

        self.assertEqual(response[0]["status"], 200)
        self.assertEqual(response[1]["body"], b"")


if __name__ == "__main__":
    unittest.main()
