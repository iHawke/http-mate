# 🌐 http-mate

A teaching playground that shows what an HTTP **client sends** and what the **server sends back**,
using GET, POST, PATCH and DELETE.

![The http-mate playground: example buttons, method, URL, headers and body, with the client request and server response side by side](docs/images/http-mate.png)

```
POST /todos HTTP/1.1                 HTTP/1.1 201 Created
Host: 127.0.0.1:8000                 Content-Type: application/json
Accept: application/json             Content-Length: 45
User-Agent: http-mate/0.2.0
Content-Type: application/json       {"id": 3, "title": "Buy milk", "done": false}
Content-Length: 36

{"title": "Buy milk", "done": false}
```

## Install and run

Install it in its own virtual environment. This keeps Gradio and its many dependencies away
from your other Python projects, and on macOS (Homebrew) and recent Linux a plain
`pip install` outside a virtual environment is refused with an
`externally-managed-environment` error.

**macOS / Linux / GitBash(Windows)**

Install globally:
```bash
# Install
pip install git+https://github.com/iHawke/http-mate
# To run:
http-mate
```

Install in a virtual env:
```bash
mkdir git-projects
cd git-projects
python3 -m venv venv
source venv/bin/activate    # GitBash(Windows): could be "venv/Scripts/activate"
pip install git+https://github.com/iHawke/http-mate
# To run:
http-mate
```

**Windows** (Command Prompt or PowerShell)
```bat
mkdir git-projects
cd git-projects
python -m venv venv
venv\Scripts\activate
pip install git+https://github.com/iHawke/http-mate
http-mate
```

When you are done, press `Ctrl+C` to stop the app, then leave the virtual environment
(same command on every system):

```bash
deactivate
```

Your browser opens the playground (usually at http://127.0.0.1:7860). A small to-do server
starts at the same time on http://127.0.0.1:8000 (or another free port if 8000 is busy).

Next time, you only need to activate the environment and start the app:

```bash
# macOS / Linux
cd git-projects
source venv/bin/activate
http-mate
```

```bat
:: Windows
cd git-projects
venv\Scripts\activate
http-mate
```

To remove everything, delete the `venv` folder inside `git-projects`.

## Updating

To get the latest version, activate the environment and upgrade:

```bash
# macOS / Linux
cd git-projects
source venv/bin/activate
pip install --upgrade git+https://github.com/iHawke/http-mate
```

```bat
:: Windows
cd git-projects
venv\Scripts\activate
pip install --upgrade git+https://github.com/iHawke/http-mate
```

Check which version you have with `pip show http-mate` (it also appears in the
`User-Agent` header the app sends).

If pip says `Requirement already satisfied` but you know there is a newer version,
force a fresh install:

```bash
pip install --upgrade --force-reinstall git+https://github.com/iHawke/http-mate
```

## How to use it

1. Click an example button, or choose a method and type a URL, headers and body yourself.
   Every example starts with two common headers, `Accept: application/json` (the format
   the client wants back) and `User-Agent: http-mate/0.2.0` (which program is asking).
   Change or delete them to see what happens.
2. Press **Send**.
3. Left: the exact request that went over the network. Right: the exact response.

**Clear** resets the method, headers, body and both panels (the URL stays as it is) and puts the two
starter to-dos back on the server. Restarting the app also resets the data, because the
server keeps everything in memory.

## The to-do API

| Method | Path | What it does | Success status |
|---|---|---|---|
| GET | `/todos` | List all to-dos | `200 OK` |
| GET | `/todos/{id}` | Get one to-do | `200 OK` |
| POST | `/todos` | Create a to-do (JSON body, needs `title`) | `201 Created` |
| PATCH | `/todos/{id}` | Change `title` and/or `done` (JSON body) | `200 OK` |
| DELETE | `/todos/{id}` | Delete a to-do | `204 No Content` |

Errors you can trigger:

| Status | When |
|---|---|
| `400 Bad Request` | The body is not valid JSON, or `title` is missing |
| `404 Not Found` | Unknown id or unknown path |
| `405 Method Not Allowed` | e.g. `DELETE /todos` or `POST /todos/1` (see the `Allow` header) |
| `415 Unsupported Media Type` | A POST/PATCH body without `Content-Type: application/json` |

## Try it from code too

The server is real, so it works with any client while the app is running:

```bash
curl -i http://127.0.0.1:8000/todos
```

## Project layout

```
http_mate/server.py   the to-do server (standard library http.server)
http_mate/client.py   sends requests with `requests` and formats both sides as text
http_mate/app.py      the Gradio page and the `http-mate` command
tests/                pytest tests
```

Run the tests with `pip install -e ".[test]"` and then `pytest`.
