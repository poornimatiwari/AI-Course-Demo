"""Translate Claude Code's Anthropic API (/v1/messages) to the Qwen server's OpenAI-style chat API.

Run: uv run proxy.py   (listens on 127.0.0.1:8787; ./claude-qwen starts it for you)
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx

import qwen

UPSTREAM = qwen.server_url() + qwen.api_path() + "/chat/completions"
KEY, MODEL = qwen.setting("QWEN_API_KEY"), qwen.model()
ALIAS = MODEL.split("/")[-1]  # Claude Code rejects model names containing "/"
MAX_OUT = int(os.getenv("QWEN_MAX_OUTPUT_TOKENS", "2048"))  # server rejects max_tokens above its context size
PORT = int(os.getenv("QWEN_PROXY_PORT", "8787"))
STOP = {"stop": "end_turn", "length": "max_tokens", "tool_calls": "tool_use"}
http = httpx.Client(timeout=httpx.Timeout(600, connect=20), headers={"Authorization": f"Bearer {KEY}"})


def as_text(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


def to_openai(body: dict) -> dict:
    messages = []
    if body.get("system"):
        messages.append({"role": "system", "content": as_text(body["system"])})
    for m in body.get("messages", []):
        content = m["content"]
        if isinstance(content, str):
            messages.append({"role": m["role"], "content": content})
            continue
        text = as_text(content)
        calls = [{"id": b["id"], "type": "function",
                  "function": {"name": b["name"], "arguments": json.dumps(b.get("input", {}))}}
                 for b in content if b.get("type") == "tool_use"]
        results = [b for b in content if b.get("type") == "tool_result"]
        for b in results:  # tool results must directly follow the assistant's tool calls
            messages.append({"role": "tool", "tool_call_id": b["tool_use_id"], "content": as_text(b.get("content", ""))})
        if calls:
            messages.append({"role": "assistant", "content": text or None, "tool_calls": calls})
        elif text and not results:
            messages.append({"role": m["role"], "content": text})
        elif text:
            messages.append({"role": "user", "content": text})
    out = {"model": MODEL, "messages": messages, "max_tokens": min(body.get("max_tokens", 4096), MAX_OUT)}
    for key in ("temperature", "top_p"):
        if key in body:
            out[key] = body[key]
    if body.get("stop_sequences"):
        out["stop"] = body["stop_sequences"][:4]
    if body.get("tools"):
        out["tools"] = [{"type": "function", "function": {
            "name": t["name"], "description": t.get("description", ""),
            "parameters": t.get("input_schema", {"type": "object", "properties": {}})}} for t in body["tools"]]
        choice = body.get("tool_choice", {}).get("type")
        if choice == "any":
            out["tool_choice"] = "required"
        elif choice == "tool":
            out["tool_choice"] = {"type": "function", "function": {"name": body["tool_choice"]["name"]}}
    return out


def parse_args(text: str) -> dict:
    try:
        value = json.loads(text or "{}")
        return value if isinstance(value, dict) else {}
    except ValueError:
        return {}


class UpstreamError(Exception):
    pass


def to_anthropic(data: dict) -> dict:
    if "choices" not in data:
        raise UpstreamError(json.dumps(data)[:500])
    choice = data["choices"][0]
    msg, content = choice["message"], []
    if msg.get("content"):
        content.append({"type": "text", "text": msg["content"]})
    for call in msg.get("tool_calls") or []:
        content.append({"type": "tool_use", "id": call["id"], "name": call["function"]["name"],
                        "input": parse_args(call["function"]["arguments"])})
    usage = data.get("usage") or {}
    return {"id": data.get("id", "msg_proxy"), "type": "message", "role": "assistant", "model": ALIAS,
            "content": content or [{"type": "text", "text": ""}],
            "stop_reason": STOP.get(choice.get("finish_reason"), "end_turn"), "stop_sequence": None,
            "usage": {"input_tokens": usage.get("prompt_tokens", 0), "output_tokens": usage.get("completion_tokens", 0)}}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        print(f"{self.command} {self.path} -> {args[1] if len(args) > 1 else ''}", file=sys.stderr)

    def send_json(self, status: int, data: dict) -> None:
        raw = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def event(self, name: str, data: dict) -> None:
        self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
        self.wfile.flush()

    def do_GET(self):
        if self.path.startswith("/v1/models"):
            self.send_json(200, {"data": [{"id": ALIAS, "type": "model", "display_name": ALIAS}]})
        else:
            self.send_json(404, {"error": "not found"})

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        path = self.path.split("?")[0]
        if path == "/v1/messages/count_tokens":
            chars = len(json.dumps(body.get("messages", []))) + len(json.dumps(body.get("system", ""))) \
                + len(json.dumps(body.get("tools", [])))
            return self.send_json(200, {"input_tokens": chars // 3})
        if path != "/v1/messages":
            return self.send_json(404, {"error": "not found"})
        payload = to_openai(body)
        try:
            if body.get("stream"):
                self.stream(payload)
            else:
                r = http.post(UPSTREAM, json=payload)
                if r.status_code != 200:
                    return self.send_json(r.status_code, {"type": "error", "error": {"type": "api_error", "message": r.text[:500]}})
                self.send_json(200, to_anthropic(r.json()))
        except (httpx.HTTPError, UpstreamError) as error:
            print(f"upstream error: {error}", file=sys.stderr)
            self.send_json(502, {"type": "error", "error": {"type": "api_error", "message": str(error)}})

    def stream(self, payload: dict) -> None:
        """The server's gateway breaks real streaming, so fetch the whole reply and replay it as a stream."""
        r = http.post(UPSTREAM, json=payload)
        if r.status_code != 200:
            return self.send_json(r.status_code, {"type": "error", "error": {"type": "api_error", "message": r.text[:500]}})
        msg = to_anthropic(r.json())
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        self.event("message_start", {"type": "message_start", "message": {
            **msg, "content": [], "stop_reason": None, "usage": {"input_tokens": msg["usage"]["input_tokens"], "output_tokens": 0}}})
        for i, block in enumerate(msg["content"]):
            if block["type"] == "text":
                start, delta = {"type": "text", "text": ""}, {"type": "text_delta", "text": block["text"]}
            else:
                start = {**block, "input": {}}
                delta = {"type": "input_json_delta", "partial_json": json.dumps(block["input"])}
            self.event("content_block_start", {"type": "content_block_start", "index": i, "content_block": start})
            self.event("content_block_delta", {"type": "content_block_delta", "index": i, "delta": delta})
            self.event("content_block_stop", {"type": "content_block_stop", "index": i})
        self.event("message_delta", {"type": "message_delta", "usage": {"output_tokens": msg["usage"]["output_tokens"]},
                                     "delta": {"stop_reason": msg["stop_reason"], "stop_sequence": None}})
        self.event("message_stop", {"type": "message_stop"})


if __name__ == "__main__":
    print(f"Proxy on http://127.0.0.1:{PORT} -> {UPSTREAM}", file=sys.stderr)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
