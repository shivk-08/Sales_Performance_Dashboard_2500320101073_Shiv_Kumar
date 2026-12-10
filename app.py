from pathlib import Path

from api.data import response_for_query


INDEX_HTML = (Path(__file__).parent / "index.html").read_bytes()


async def app(scope, receive, send):
    if scope["type"] != "http":
        raise RuntimeError(f"Unsupported ASGI scope: {scope['type']}")

    if scope["method"] not in ("GET", "HEAD"):
        status = 405
        headers = [("Allow", "GET"), ("Content-Type", "text/plain; charset=utf-8")]
        body = b"Method not allowed"
    elif scope["path"] == "/":
        status = 200
        headers = [
            ("Content-Type", "text/html; charset=utf-8"),
            ("Content-Length", str(len(INDEX_HTML))),
        ]
        body = INDEX_HTML
    elif scope["path"] == "/api/data":
        status, headers, body = response_for_query(scope["query_string"].decode("ascii"))
    else:
        status = 404
        headers = [("Content-Type", "text/plain; charset=utf-8")]
        body = b"Not found"

    if scope["method"] == "HEAD":
        body = b""

    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [(name.lower().encode("ascii"), value.encode("latin-1")) for name, value in headers],
    })
    await send({"type": "http.response.body", "body": body})
