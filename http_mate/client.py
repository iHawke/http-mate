"""Send a real HTTP request with `requests` and show both sides as raw text."""

from urllib.parse import urlsplit

import requests
from urllib3.util import SKIP_HEADER

# By default requests/urllib3 quietly add User-Agent, Accept, Accept-Encoding and
# Connection headers. We switch them off so students see only the headers they
# wrote, plus the two the client must add: Host and Content-Length.
session = requests.Session()
session.headers = {}


def parse_headers(text):
    """Turn 'Name: value' lines into a dict, in the order typed. Blank lines are ignored."""
    headers = {}
    for line in text.splitlines():
        if ":" in line:
            name, value = line.split(":", 1)
            headers[name.strip()] = value.strip()
    # Tell urllib3 not to add its own User-Agent / Accept-Encoding if the student didn't.
    typed = {name.lower() for name in headers}
    for name in ("User-Agent", "Accept-Encoding"):
        if name.lower() not in typed:
            headers[name] = SKIP_HEADER
    return headers


def request_as_text(prepared):
    """Write a prepared request the way it travels over the wire."""
    url = urlsplit(prepared.url)
    target = url.path or "/"
    if url.query:
        target += "?" + url.query
    lines = [f"{prepared.method} {target} HTTP/1.1", f"Host: {url.netloc}"]
    for name, value in prepared.headers.items():
        if value != SKIP_HEADER:
            lines.append(f"{name}: {value}")
    body = prepared.body or ""
    if isinstance(body, bytes):
        body = body.decode(errors="replace")
    return "\n".join(lines) + "\n\n" + body


def response_as_text(response):
    """Write a response the way it came back over the wire."""
    lines = [f"HTTP/1.1 {response.status_code} {response.reason}"]
    for name, value in response.headers.items():
        lines.append(f"{name}: {value}")
    return "\n".join(lines) + "\n\n" + response.text


def send(method, url, headers_text="", body=""):
    """Send the request. Returns (request_text, response_text)."""
    request = requests.Request(method, url, headers=parse_headers(headers_text),
                               data=body.encode() if body.strip() else None)
    prepared = session.prepare_request(request)
    request_text = request_as_text(prepared)
    try:
        response = session.send(prepared, timeout=5)
    except requests.RequestException as error:
        return request_text, f"(no response)\n\n{error}"
    return request_text, response_as_text(response)
