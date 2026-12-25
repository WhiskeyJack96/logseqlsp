"""Start the built LSP against a scratch Logseq API and initialize over stdio."""

import http.server
import json
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path


def fail_on_timeout(_signal, _frame):
    raise TimeoutError("Timed out waiting for an LSP initialize response")


def read_message(stream):
    headers = {}
    while True:
        line = stream.readline()
        if not line:
            raise EOFError("LSP closed stdout before responding")
        if line == b"\r\n":
            break
        name, value = line.decode("ascii").split(":", 1)
        headers[name.lower()] = value.strip()
    return json.loads(stream.read(int(headers["content-length"])))


def smoke(binary, graph):
    requested_graph = threading.Event()

    class MockLogseq(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path != "/api" or body.get("method") != "logseq.App.getCurrentGraph":
                self.send_error(400, "Unexpected Logseq API request")
                return
            payload = json.dumps({"name": "scratch", "path": str(graph)}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            requested_graph.set()

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), MockLogseq) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with subprocess.Popen(
                [binary, "--port", str(server.server_port), "--logging=false"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            ) as lsp:
                try:
                    request = json.dumps({
                        "jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"processId": None, "rootUri": graph.as_uri(),
                                   "capabilities": {}},
                    }).encode()
                    signal.signal(signal.SIGALRM, fail_on_timeout)
                    signal.alarm(10)
                    lsp.stdin.write(f"Content-Length: {len(request)}\r\n\r\n".encode() + request)
                    lsp.stdin.flush()
                    result = read_message(lsp.stdout)
                    assert requested_graph.wait(1), "Logseq API was not called"
                    assert result.get("id") == 1 and "error" not in result, result
                    capabilities = result["result"]["capabilities"]
                    assert capabilities["hoverProvider"] is True, capabilities
                    assert capabilities["definitionProvider"] is True, capabilities
                    assert "documentLinkProvider" in capabilities, capabilities
                finally:
                    signal.alarm(0)
                    lsp.kill()
        finally:
            server.shutdown()
            thread.join()
    print("LSP initialization passed against mock Logseq")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="logseqlsp-smoke-") as directory:
        smoke(str(Path(sys.argv[1]).resolve()), Path(directory))
