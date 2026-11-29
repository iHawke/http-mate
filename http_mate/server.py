"""A tiny to-do HTTP server built on Python's standard http.server.

The data lives in a Python dict, so every start is fresh.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# id -> to-do. Filled by reset_data().
TODOS = {}
NEXT_ID = 1
LOCK = threading.Lock()


def reset_data():
    """Put the two starter to-dos back."""
    global NEXT_ID
    with LOCK:
        TODOS.clear()
        TODOS[1] = {"id": 1, "title": "Learn HTTP", "done": False}
        TODOS[2] = {"id": 2, "title": "Try a POST request", "done": False}
        NEXT_ID = 3


class TodoHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    # ----- helpers -------------------------------------------------------

    def send_json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response_only(status)  # no Server/Date headers: keep it simple
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message, allow=None):
        body = json.dumps({"error": message}).encode()
        self.send_response_only(status)
        if allow:
            self.send_header("Allow", allow)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_no_content(self):
        self.send_response_only(204)
        self.end_headers()

    def read_json_body(self):
        """Return (data, None) or (None, (status, message))."""
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if content_type != "application/json":
            return None, (415, "Content-Type must be application/json")
        try:
            data = json.loads(raw)
        except ValueError:
            return None, (400, "Body is not valid JSON")
        if not isinstance(data, dict):
            return None, (400, "Body must be a JSON object")
        return data, None

    def route(self):
        """Return ('list', None), ('item', id) or (None, None) for an unknown path."""
        path = self.path.split("?")[0].rstrip("/")
        if path == "/todos":
            return "list", None
        if path.startswith("/todos/") and path[len("/todos/"):].isdigit():
            return "item", int(path[len("/todos/"):])
        return None, None

    def handle_method(self, method):
        kind, todo_id = self.route()
        if kind is None:
            self.discard_body()
            return self.send_error_json(404, "Not found")

        allowed = {"list": ("GET", "POST"), "item": ("GET", "PATCH", "DELETE")}[kind]
        if method not in allowed:
            self.discard_body()
            return self.send_error_json(405, f"{method} is not allowed here", ", ".join(allowed))

        getattr(self, f"{method.lower()}_{kind}")(todo_id)

    def discard_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)

    # ----- the five actions ---------------------------------------------

    def get_list(self, _):
        with LOCK:
            self.send_json(200, list(TODOS.values()))

    def get_item(self, todo_id):
        with LOCK:
            todo = TODOS.get(todo_id)
        if todo is None:
            return self.send_error_json(404, f"No to-do with id {todo_id}")
        self.send_json(200, todo)

    def post_list(self, _):
        global NEXT_ID
        data, error = self.read_json_body()
        if error:
            return self.send_error_json(*error)
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            return self.send_error_json(400, "A 'title' (text) is required")
        with LOCK:
            todo = {"id": NEXT_ID, "title": data["title"], "done": bool(data.get("done", False))}
            TODOS[NEXT_ID] = todo
            NEXT_ID += 1
        self.send_json(201, todo)

    def patch_item(self, todo_id):
        data, error = self.read_json_body()
        if error:
            return self.send_error_json(*error)
        with LOCK:
            todo = TODOS.get(todo_id)
            if todo is None:
                return self.send_error_json(404, f"No to-do with id {todo_id}")
            if "title" in data:
                if not isinstance(data["title"], str) or not data["title"].strip():
                    return self.send_error_json(400, "'title' must be non-empty text")
                todo["title"] = data["title"]
            if "done" in data:
                todo["done"] = bool(data["done"])
            self.send_json(200, todo)

    def delete_item(self, todo_id):
        with LOCK:
            todo = TODOS.pop(todo_id, None)
        if todo is None:
            return self.send_error_json(404, f"No to-do with id {todo_id}")
        self.send_no_content()

    # ----- http.server calls these --------------------------------------

    def do_GET(self):
        self.handle_method("GET")

    def do_POST(self):
        self.handle_method("POST")

    def do_PATCH(self):
        self.handle_method("PATCH")

    def do_DELETE(self):
        self.handle_method("DELETE")

    def do_PUT(self):
        self.handle_method("PUT")

    def log_message(self, *args):
        pass  # keep the terminal quiet


def start_server(port=8000):
    """Start the server in a background thread and return it.

    If the port is busy, a free one is picked. server.server_port tells you which.
    """
    reset_data()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), TodoHandler)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), TodoHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
