"""Send a real HTTP request with `requests` and show both sides as raw text."""

import ast
import json
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup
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


def python_to_json(body):
    """Return (body, converted).

    Students often type a Python dict instead of JSON: True/False/None, single quotes or a
    trailing comma. If the body is not valid JSON but is a valid Python dict or list, turn it
    into real JSON. Valid JSON, and anything else, is left exactly as typed.
    """
    try:
        json.loads(body)
        return body, False          # already JSON
    except ValueError:
        pass
    try:
        value = ast.literal_eval(body)   # safe: only reads literals, never runs code
    except (ValueError, SyntaxError):
        return body, False          # not Python either: send as typed (the server will say why)
    if not isinstance(value, (dict, list)):
        return body, False
    return json.dumps(value, indent=4 if "\n" in body.strip() else None), True


def pretty_body(text, content_type):
    """Make a JSON or HTML body easy to read. Anything else is returned unchanged.

    Only for showing on screen: the bytes sent over the network are not changed.
    """
    content_type = (content_type or "").lower()
    try:
        if "json" in content_type:
            return json.dumps(json.loads(text), indent=4, ensure_ascii=False)
        if "html" in content_type:
            return BeautifulSoup(text, "html.parser").prettify()
    except ValueError:
        pass  # not valid JSON after all: show it as it is
    return text


LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]", "0.0.0.0")


def normalize_url(url):
    """Add the missing scheme, the way a browser's address bar does.

    "example.com" and "www.example.com" become "https://...". Local addresses such as
    "localhost:8000/todos" become "http://...", because local servers rarely use HTTPS.
    URLs that already start with http:// or https:// are left alone.
    """
    url = url.strip()
    if "://" in url or not url:
        return url
    host = url.split("/")[0].rsplit(":", 1)[0].lower() if not url.startswith("[") \
        else url.split("]")[0] + "]"
    local = host in LOCAL_HOSTS or host.endswith(".localhost") or host.startswith("127.")
    return ("http://" if local else "https://") + url


def request_as_text(prepared, pretty=False):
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
    if pretty and body:
        body = pretty_body(body, prepared.headers.get("Content-Type"))
    return "\n".join(lines) + "\n\n" + body


def response_as_text(response, pretty=False):
    """Write a response the way it came back over the wire."""
    lines = [f"HTTP/1.1 {response.status_code} {response.reason}"]
    for name, value in response.headers.items():
        lines.append(f"{name}: {value}")
    body = response.text
    if pretty and body:
        body = pretty_body(body, response.headers.get("Content-Type"))
    return "\n".join(lines) + "\n\n" + body


def send(method, url, headers_text="", body="", pretty=False):
    """Send the request. Returns (request_text, response_text, converted).

    pretty=True formats JSON and HTML bodies for reading; False shows the exact bytes.
    """
    body, converted = python_to_json(body) if body.strip() else (body, False)
    url = normalize_url(url)
    request = requests.Request(method, url, headers=parse_headers(headers_text),
                               data=body.encode() if body.strip() else None)
    prepared = session.prepare_request(request)
    request_text = request_as_text(prepared, pretty)
    try:
        response = session.send(prepared, timeout=5)
    except requests.RequestException as error:
        return request_text, f"(no response)\n\n{error}", converted
    return request_text, response_as_text(response, pretty), converted
