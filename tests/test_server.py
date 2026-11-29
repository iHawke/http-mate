import pytest

from http_mate import client, server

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
    _, resp = client.send("GET", base_url + "/todos")
    assert status(resp) == "HTTP/1.1 200 OK"
    assert "Learn HTTP" in resp


def test_get_one(base_url):
    _, resp = client.send("GET", base_url + "/todos/1")
    assert status(resp) == "HTTP/1.1 200 OK"


def test_post(base_url):
    req, resp = client.send("POST", base_url + "/todos", JSON, '{"title": "Buy milk", "done": false}')
    assert req.startswith("POST /todos HTTP/1.1\nHost: 127.0.0.1:")
    assert "Content-Length: 36" in req
    assert status(resp) == "HTTP/1.1 201 Created"
    assert resp.endswith('{"id": 3, "title": "Buy milk", "done": false}')


def test_patch(base_url):
    _, resp = client.send("PATCH", base_url + "/todos/1", JSON, '{"done": true}')
    assert status(resp) == "HTTP/1.1 200 OK"
    assert '"done": true' in resp


def test_delete(base_url):
    _, resp = client.send("DELETE", base_url + "/todos/2")
    assert status(resp) == "HTTP/1.1 204 No Content"
    _, resp = client.send("GET", base_url + "/todos/2")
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
    _, resp = client.send(method, base_url + path, headers, body)
    assert status(resp) == "HTTP/1.1 " + expected


def test_common_headers_are_sent_in_order(base_url):
    from http_mate.app import EXAMPLES
    method, path, headers, body = EXAMPLES["POST"]
    req, _ = client.send(method, base_url + path, headers, body)
    lines = req.splitlines()
    assert lines[2:5] == ["Accept: application/json", "User-Agent: http-mate/0.1.0",
                          "Content-Type: application/json"]


def test_no_hidden_headers(base_url):
    req, _ = client.send("GET", base_url + "/todos")
    assert req.splitlines()[:2] == ["GET /todos HTTP/1.1", f"Host: {base_url[7:]}"]
    assert req.count(":") == 2  # only the Host line (host + port)


def test_app_builds():
    from http_mate.app import build_app
    build_app("http://127.0.0.1:8000")
