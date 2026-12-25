"""A stand-in for the model API, so the real Claude Code can be asked which
actions need permission without a login, a model or any cost.

It answers the main conversation with the tool calls it is given, one per turn,
and everything else with a short text.
"""
import json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MARK = "STUB-CALLS"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, kind="application/json"):
        self.send_response(200)
        self.send_header("content-type", kind)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(b"{}")

    do_HEAD = do_GET

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
        if "/messages" not in self.path or "count_tokens" in self.path:
            return self.reply(b'{"input_tokens": 1}')
        self.server.requests.append(data)
        messages = data.get("messages", [])
        main = bool(data.get("tools")) and MARK in json.dumps(messages[:1])
        done = sum(isinstance(b, dict) and b.get("type") == "tool_result"
                   for m in messages if isinstance(m.get("content"), list) for b in m["content"])
        calls = self.server.calls
        if main and done < len(calls):
            name, args = calls[done]
            block = {"type": "tool_use", "id": f"toolu_{done:04d}", "name": name, "input": {}}
            delta = {"type": "input_json_delta", "partial_json": json.dumps(args)}
            stop = "tool_use"
        else:
            block, delta, stop = {"type": "text", "text": ""}, {"type": "text_delta", "text": "done"}, "end_turn"
        message = {"id": f"msg_{done:04d}", "type": "message", "role": "assistant", "model": data.get("model"), "content": [],
                   "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}
        if not data.get("stream"):
            message.update(content=[{"type": "text", "text": "ok"}], stop_reason="end_turn")
            return self.reply(json.dumps(message).encode())
        events = [{"type": "message_start", "message": message},
                  {"type": "content_block_start", "index": 0, "content_block": block},
                  {"type": "content_block_delta", "index": 0, "delta": delta},
                  {"type": "content_block_stop", "index": 0},
                  {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 1}},
                  {"type": "message_stop"}]
        self.reply("".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode(), "text/event-stream")


def start(calls):
    """Serves on a free local port until the returned server is shut down."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.calls, server.requests = calls, []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
