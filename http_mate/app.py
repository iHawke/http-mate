"""The Gradio playground: pick a method, press Send, see both sides of HTTP."""

import base64
from pathlib import Path

import gradio as gr

from http_mate import __version__, client, server

# Headers every example starts with. They are shown in the Headers box,
# so students can see them, change them or delete them.
COMMON_HEADERS = f"Accept: application/json\nUser-Agent: http-mate/{__version__}"
JSON_HEADERS = COMMON_HEADERS + "\nContent-Type: application/json"

# One ready-made example per button: (method, path, headers, body)
EXAMPLES = {
    "GET All": ("GET", "/todos", COMMON_HEADERS, ""),
    "GET One": ("GET", "/todos/1", COMMON_HEADERS, ""),
    "POST": ("POST", "/todos", JSON_HEADERS, '{"title": "Buy milk", "done": false}'),
    "PATCH": ("PATCH", "/todos/1", JSON_HEADERS, '{"done": true}'),
    "DELETE": ("DELETE", "/todos/2", COMMON_HEADERS, ""),
    "400 Bad JSON": ("POST", "/todos", JSON_HEADERS, '{"title": "Oops"'),
    "404 Not Found": ("GET", "/todos/99", COMMON_HEADERS, ""),
    "405 Not Allowed": ("DELETE", "/todos", COMMON_HEADERS, ""),
    "415 Not JSON": ("POST", "/todos", COMMON_HEADERS + "\nContent-Type: text/plain", "Buy milk"),
}

FAVICON = str(Path(__file__).with_name("globe.svg"))  # the 🌐 browser-tab icon

# Put the icon right inside the page so Chrome never shows a cached Gradio logo instead.
_ICON_DATA = base64.b64encode(Path(FAVICON).read_bytes()).decode()
HEAD = f'<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,{_ICON_DATA}">'

CSS = """
.raw textarea { font-family: ui-monospace, Menlo, Consolas, monospace !important; }
.panel [data-testid="block-info"] { font-size: calc(var(--block-title-text-size) + 2px) !important;
                                    white-space: pre; }  /* keep the double spaces */
"""


def build_app(base_url):
    def load_example(name):
        method, path, headers, body = EXAMPLES[name]
        return method, base_url + path, headers, body

    # The radio buttons at the top: which server to talk to, and its starting URL.
    servers = {
        "Local TODO server": base_url.replace("127.0.0.1", "localhost") + "/todos",
        "Local Ollama": "http://localhost:11434/",
        "Local Ollama OpenAI": "http://localhost:11434/v1/chat/completions",
    }
    # The note shown next to the radio buttons for each choice.
    ollama_note = ("Make sure your local Ollama server is running. `ollama serve` starts the server. "
                   "`ollama ps` shows your running models. "
                   "`ollama show MODEL` shows the model's capabilities.")
    notes = {
        "Local TODO server": f"A tiny to-do server is running at `{base_url}`. "
                             "Pick an example (or write your own request), press **Send**, "
                             "and compare what the client sends with what the server sends back.",
        "Local Ollama": ollama_note,
        "Local Ollama OpenAI": ollama_note,
    }

    def clear():
        """Reset the server data and the fields (but keep the URL)."""
        server.reset_data()
        return "GET", COMMON_HEADERS, "", "", ""

    with gr.Blocks(title="http-mate") as demo:
        gr.Markdown("# 🌐 http-mate")
        with gr.Row(equal_height=True):
            with gr.Column(scale=11, min_width=0):  # 55% of the width
                server_choice = gr.Radio(list(servers), value="Local TODO server", label="Server")
            with gr.Column(scale=9, min_width=0):   # 45%
                server_note = gr.Markdown(notes["Local TODO server"], container=True)
        with gr.Row():
            example_buttons = {name: gr.Button(name, size="sm") for name in EXAMPLES}

        # Left column: method + URL on top, headers below. Right column: body.
        with gr.Row(equal_height=True):
            with gr.Column(scale=1):
                with gr.Row():
                    method = gr.Dropdown(["GET", "POST", "PATCH", "DELETE"], value="GET",
                                         label="Method", scale=1, min_width=140)
                    url = gr.Textbox(servers["Local TODO server"], label="URL", scale=4)
                headers = gr.Textbox(COMMON_HEADERS, label="Headers (one per line, Name: value)",
                                     lines=3, elem_classes="raw")
            with gr.Column(scale=1):
                body = gr.Textbox(label="Body", lines=8, elem_classes="raw")
        with gr.Row(equal_height=True):
            send = gr.Button("Send", variant="primary", scale=2)
            clear_button = gr.Button("Clear", scale=2)
            # Pretty print formats JSON and HTML bodies; off shows the exact bytes sent and received.
            pretty = gr.Checkbox(value=True, label="Pretty print", scale=1,
                                 min_width=160, container=False, elem_classes="pretty")

        with gr.Row():
            sent = gr.Textbox(label="🖥️  What the client sends", lines=18,
                              elem_classes=["raw", "panel"])
            received = gr.Textbox(label="🗄️  What the server sends back", lines=18,
                                  elem_classes=["raw", "panel"])

        server_choice.change(lambda choice: (servers[choice], notes[choice]),
                             inputs=server_choice, outputs=[url, server_note])
        for name, button in example_buttons.items():
            button.click(lambda n=name: load_example(n), outputs=[method, url, headers, body])
        def send_request(method, url, headers, body, pretty):
            url = client.normalize_url(url)  # "example.com" -> "https://example.com"
            sent_text, received_text, converted = client.send(method, url, headers, body, pretty)
            if converted:
                gr.Info("The body was Python, not JSON, so it was converted "
                        "(for example False → false, None → null).")
            return url, sent_text, received_text  # the URL box shows the full URL

        send.click(send_request, [method, url, headers, body, pretty], [url, sent, received])
        clear_button.click(clear, outputs=[method, headers, body, sent, received])
    return demo


def main():
    running = server.start_server()
    base_url = f"http://127.0.0.1:{running.server_port}"
    print(f"🌐 http-mate to-do server running at {base_url}")
    build_app(base_url).launch(css=CSS, head=HEAD, inbrowser=True, favicon_path=FAVICON)


if __name__ == "__main__":
    main()
