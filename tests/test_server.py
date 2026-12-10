import pytest

from http_mate import __version__, client, server

JSON = "Content-Type: application/json"


@pytest.fixture(scope="module")
def base_url():
    running = server.start_server(port=0)
    yield f"http://127.0.0.1:{running.server_port}"
    running.shutdown()


@pytest.fixture(autouse=True)
def fresh_data():
    server.reset_data()


def status(response_text):
    return response_text.splitlines()[0]


def test_get_all(base_url):
    _, resp, _converted = client.send("GET", base_url + "/todos")
    assert status(resp) == "HTTP/1.1 200 OK"
    assert "Learn HTTP" in resp


def test_get_one(base_url):
    _, resp, _converted = client.send("GET", base_url + "/todos/1")
    assert status(resp) == "HTTP/1.1 200 OK"


def test_post(base_url):
    req, resp, _converted = client.send("POST", base_url + "/todos", JSON, '{"title": "Buy milk", "done": false}')
    assert req.startswith("POST /todos HTTP/1.1\nHost: 127.0.0.1:")
    assert "Content-Length: 36" in req
    assert status(resp) == "HTTP/1.1 201 Created"
    assert resp.endswith('{"id": 3, "title": "Buy milk", "done": false}')


def test_patch(base_url):
    _, resp, _converted = client.send("PATCH", base_url + "/todos/1", JSON, '{"done": true}')
    assert status(resp) == "HTTP/1.1 200 OK"
    assert '"done": true' in resp


def test_delete(base_url):
    _, resp, _converted = client.send("DELETE", base_url + "/todos/2")
    assert status(resp) == "HTTP/1.1 204 No Content"
    _, resp, _converted = client.send("GET", base_url + "/todos/2")
    assert status(resp) == "HTTP/1.1 404 Not Found"


@pytest.mark.parametrize("method, path, headers, body, expected", [
    ("POST", "/todos", JSON, '{"title": "Oops"', "400 Bad Request"),
    ("POST", "/todos", JSON, '{"done": true}', "400 Bad Request"),
    ("GET", "/todos/99", "", "", "404 Not Found"),
    ("GET", "/nothing", "", "", "404 Not Found"),
    ("DELETE", "/todos", "", "", "405 Method Not Allowed"),
    ("POST", "/todos/1", JSON, '{"title": "x"}', "405 Method Not Allowed"),
    ("POST", "/todos", "Content-Type: text/plain", "Buy milk", "415 Unsupported Media Type"),
])
def test_errors(base_url, method, path, headers, body, expected):
    _, resp, _converted = client.send(method, base_url + path, headers, body)
    assert status(resp) == "HTTP/1.1 " + expected


def test_common_headers_are_sent_in_order(base_url):
    from http_mate.app import EXAMPLES
    method, path, headers, body = EXAMPLES["POST"]
    req, _, _converted = client.send(method, base_url + path, headers, body)
    lines = req.splitlines()
    assert lines[2:5] == ["Accept: application/json", f"User-Agent: http-mate/{__version__}",
                          "Content-Type: application/json"]


def test_no_hidden_headers(base_url):
    req, _, _converted = client.send("GET", base_url + "/todos")
    assert req.splitlines()[:2] == ["GET /todos HTTP/1.1", f"Host: {base_url[7:]}"]
    assert req.count(":") == 2  # only the Host line (host + port)


def test_python_body_is_converted_to_json(base_url):
    body = """{"title": 'Buy milk', "done": False,}"""   # Python, not JSON
    req, resp, converted = client.send("POST", base_url + "/todos", JSON, body)
    assert converted
    assert req.endswith('{"title": "Buy milk", "done": false}')
    assert status(resp) == "HTTP/1.1 201 Created"


def test_valid_json_is_left_as_typed():
    body = '{"done":   true}'
    assert client.python_to_json(body) == (body, False)


def test_broken_body_is_sent_as_typed(base_url):
    _, resp, converted = client.send("POST", base_url + "/todos", JSON, '{"title": "Oops"')
    assert not converted
    assert status(resp) == "HTTP/1.1 400 Bad Request"


def test_pretty_json(base_url):
    _, resp, _ = client.send("GET", base_url + "/todos/1", pretty=True)
    assert resp.endswith('{\n    "id": 1,\n    "title": "Learn HTTP",\n    "done": false\n}')
    assert "Content-Length: 47" in resp   # headers still show the real byte count


def test_pretty_html():
    html = "<html><body><p>Hi</p></body></html>"
    assert client.pretty_body(html, "text/html; charset=utf-8").startswith("<html>\n <body>")


def test_pretty_leaves_other_bodies_alone():
    assert client.pretty_body("Buy milk", "text/plain") == "Buy milk"
    assert client.pretty_body("{broken", "application/json") == "{broken"


@pytest.mark.parametrize("typed, expected", [
    ("http://example.com", "http://example.com"),
    ("https://example.com", "https://example.com"),
    ("www.example.com", "https://www.example.com"),
    ("example.com", "https://example.com"),
    ("  example.com/path?q=1  ", "https://example.com/path?q=1"),
    ("localhost:8000/todos", "http://localhost:8000/todos"),
    ("127.0.0.1:11434/", "http://127.0.0.1:11434/"),
])
def test_normalize_url(typed, expected):
    assert client.normalize_url(typed) == expected


def test_send_without_scheme(base_url):
    port = base_url.rsplit(":", 1)[1]
    _, resp, _ = client.send("GET", f"localhost:{port}/todos")
    assert status(resp) == "HTTP/1.1 200 OK"


def test_app_builds():
    from http_mate.app import build_app
    build_app("http://127.0.0.1:8000")
