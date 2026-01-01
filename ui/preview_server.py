from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Dict


class PreviewServer:
    def __init__(self, host: str = "127.0.0.1", port: int = 8765) -> None:
        self.host = host
        self.port = port
        self.spec: Dict[str, str] = {}
        self._thread: threading.Thread | None = None
        self._server: HTTPServer | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return

        class Handler(BaseHTTPRequestHandler):
            def _set_headers(self, code=200, content="text/html"):
                self.send_response(code)
                self.send_header("Content-type", content)
                self.end_headers()

            def do_GET(self):  # noqa: N802
                if self.path == "/theme.json":
                    self._set_headers(content="application/json")
                    self.wfile.write(json.dumps(self.server.spec).encode("utf-8"))
                else:
                    self._set_headers()
                    html = self.server.html_template.format(
                        palette=json.dumps(self.server.spec.get("palette", {})),
                        typography=json.dumps(self.server.spec.get("typography", {})),
                    )
                    self.wfile.write(html.encode("utf-8"))

        server = HTTPServer((self.host, self.port), Handler)
        server.spec = self.spec  # type: ignore[attr-defined]
        server.html_template = self._html()  # type: ignore[attr-defined]
        self._server = server
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self._thread = thread

    def update(self, spec: Dict[str, str]) -> None:
        self.spec = spec
        if self._server:
            self._server.spec = spec  # type: ignore[attr-defined]

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
        if self._thread:
            self._thread.join(timeout=1)
        self._server = None
        self._thread = None

    def url(self) -> str:
        return f"http://{self.host}:{self.port}/"

    def _html(self) -> str:
        return """
<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>ASTRA UI Preview</title>
    <style>
      body {
        font-family: "Inter", sans-serif;
        background: #0f0f12;
        color: #fff;
        padding: 24px;
      }
      .swatch {
        display: flex;
        gap: 16px;
      }
      .swatch div {
        width: 120px;
        height: 80px;
        border-radius: 16px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.25);
      }
      .component {
        margin-top: 24px;
        background: rgba(255,255,255,0.05);
        border-radius: 24px;
        padding: 24px;
      }
    </style>
  </head>
  <body>
    <h1>ASTRA Visual Preview</h1>
    <p>Live palette + typography sample.</p>
    <div id="palette" class="swatch"></div>
    <section class="component">
      <h2>Chat Bubble</h2>
      <p id="bubble">Streaming answer preview…</p>
      <button id="button">Primary Action</button>
    </section>
    <script>
      async function loadSpec() {
        const res = await fetch('/theme.json');
        const spec = await res.json();
        const palette = spec.palette || {};
        const paletteEl = document.getElementById('palette');
        paletteEl.innerHTML = '';
        Object.entries(palette).forEach(([key, color]) => {
          const div = document.createElement('div');
          div.style.background = color;
          div.title = key + ': ' + color;
          paletteEl.appendChild(div);
        });
        document.body.style.background = palette.background || '#0f0f12';
        document.getElementById('bubble').style.background = palette.secondary || '#1f1f23';
        document.getElementById('button').style.background = palette.accent || '#7c3aed';
      }
      loadSpec();
      setInterval(loadSpec, 2000);
    </script>
  </body>
</html>
        """


PREVIEW_SERVER = PreviewServer()


__all__ = ["PreviewServer", "PREVIEW_SERVER"]
