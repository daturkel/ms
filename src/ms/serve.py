"""`ms watch`: rebuild on change and serve the HTML with live reload."""

import threading
import time
import webbrowser
from argparse import Namespace
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from rich.text import Text

from ms.config import output_path, resolve, template_file
from ms.matter import SECTIONS
from ms.outputs import build_outputs, pick_outputs
from ms.ui import BuildError, clock, console, fail, note, reset_warnings

# Injected into the page as it is served (the HTML file on disk stays clean). Polls the
# server's version endpoint and reloads when the build changes, keeping scroll position.
LIVE_RELOAD_JS = """<script>
(function () {
  var y = sessionStorage.getItem('lr_scroll');
  if (y !== null) { sessionStorage.removeItem('lr_scroll'); window.scrollTo(0, +y); }
  var version = null;
  setInterval(function () {
    fetch('/__version', { cache: 'no-store' })
      .then(function (r) { return r.text(); })
      .then(function (v) {
        if (version === null) version = v;
        else if (v !== version) {
          sessionStorage.setItem('lr_scroll', window.scrollY);
          location.reload();
        }
      })
      .catch(function () {});
  }, 500);
})();
</script>
"""


class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(
        self, request: object, client_address: object
    ):  # dropped connections are routine
        pass


def make_handler(directory: Path, html_name: str) -> type[SimpleHTTPRequestHandler]:
    page = directory / html_name

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a: Any, **kw: Any):
            super().__init__(*a, directory=str(directory), **kw)

        def log_message(self, format: str, *args: Any):  # keep the terminal quiet
            pass

        def _send(self, body: bytes, ctype: str, status: int = 200):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path == "/__version":
                try:
                    version = str(page.stat().st_mtime_ns)
                except OSError:
                    version = "0"
                return self._send(version.encode(), "text/plain")
            if path in ("/", "/" + html_name):
                try:
                    text = page.read_text(encoding="utf-8")
                except OSError:
                    return self._send(b"building...", "text/plain", 503)
                head, sep, tail = text.rpartition("</body>")
                text = head + LIVE_RELOAD_JS + sep + tail if sep else text + LIVE_RELOAD_JS
                return self._send(text.encode("utf-8"), "text/html; charset=utf-8")
            return super().do_GET()

    return Handler


def start_server(directory: Path, html_name: str, port: int) -> tuple[QuietServer, int]:
    """Serve `directory` on localhost in a background thread; try a few ports."""
    handler = make_handler(directory, html_name)
    for p in range(port, port + 10):
        try:
            server = QuietServer(("127.0.0.1", p), handler)
        except OSError:
            continue
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server, p
    raise BuildError(f"no free port in {port}-{port + 9}")


def cmd_watch(args: Namespace, root: Path, raw: dict[str, Any]):
    """Rebuild the HTML whenever chapters, the template or the config change, and
    serve it with live reload."""
    names = pick_outputs(args.targets, ["html"])

    def signature(a: Namespace) -> tuple[tuple[str, int], ...]:
        folders = [root / a.chapters, *(root / s for s in SECTIONS)]
        paths = [p for folder in folders for p in folder.glob("*.md")]
        paths += [template_file(a, root), root / a.config]
        return tuple((str(p), p.stat().st_mtime_ns) for p in sorted(paths) if p.exists())

    server, port = start_server(root / args.out, output_path(args, root, "html").name, args.port)
    url = f"http://127.0.0.1:{port}/"
    console.print(
        Text.assemble(
            ("watching ", "bold"),
            "chapters, template and config  ",
            ("→ ", "dim"),
            (url, "underline cyan"),
        )
    )
    note("Ctrl-C to stop")
    if args.open:
        webbrowser.open(url)

    last, last_err = None, None
    try:
        while True:
            try:
                a = resolve(raw, root)  # re-read ms.toml every pass
                sig = signature(a)
                if sig != last:
                    last = sig
                    reset_warnings()
                    console.print(
                        Text.assemble(
                            (f"[{clock(datetime.now(), seconds=True)}] ", "dim"),
                            "change detected, rebuilding",
                        )
                    )
                    build_outputs(a, root, names)
                last_err = None
            except BuildError as e:  # a bad edit shouldn't kill the watcher
                if str(e) != last_err:  # report each distinct error once
                    fail(str(e))
                    last_err = str(e)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        console.print("\nstopped")
    finally:
        server.shutdown()
