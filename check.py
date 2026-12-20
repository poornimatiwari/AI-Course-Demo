"""Check what the Qwen server supports. Run: uv run check.py"""
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

import qwen

url, key = qwen.server_url(), qwen.setting("QWEN_API_KEY")
api = qwen.api_path()
http = httpx.Client(headers={"Authorization": f"Bearer {key}"}, timeout=120)
parsed = urlparse(url)
if parsed.scheme == "http" and parsed.hostname not in {"localhost", "127.0.0.1"}:
    print("NOTE  Plain http: your key and prompts are not encrypted. Fine on a private network or VPN only.")


def call(label: str, method: str, path: str, body: dict | None = None, base: str | None = None) -> dict | None:
    try:
        response = http.request(method, (base or url) + path, json=body)
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPStatusError as error:
        print(f"FAIL  {label}: HTTP {error.response.status_code} {error.response.text[:300]}")
    except (httpx.HTTPError, ValueError) as error:
        print(f"FAIL  {label}: {error}")
    else:
        print(f"OK    {label}")
        return data
    return None


models = call(f"Server reachable, key accepted ({api}/models)", "GET", f"{api}/models")
if not models:
    print("        (no model list; that is fine if the chat check below passes)")
if models:
    for item in models.get("data", []):
        limit = item.get("max_model_len")
        print(f"        model: {item.get('id')}" + (f"  (context {limit})" if limit else ""))
name = os.getenv("QWEN_MODEL", "").strip()
if not name:
    sys.exit("Set QWEN_MODEL in .env to one of the names above, then run this again.")

question = [{"role": "user", "content": "What is the weather in Delhi? Use the tool."}]
schema = {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}
app_ok = call(f"Demo app ({api}/chat/completions)", "POST", f"{api}/chat/completions",
              {"model": name, "messages": [{"role": "user", "content": "Say hello."}], "max_tokens": 512})
port = os.getenv("QWEN_PROXY_PORT", "8787")
proxy_url = f"http://127.0.0.1:{port}"
proxy = subprocess.Popen([sys.executable, str(Path(__file__).with_name("proxy.py"))],
                         stderr=subprocess.DEVNULL, env={**os.environ, "QWEN_PROXY_PORT": port})
try:
    for _ in range(50):  # wait up to 5s for the proxy to listen
        try:
            http.get(proxy_url + "/v1/models")
            break
        except httpx.HTTPError:
            time.sleep(0.1)
    reply = call("Claude Code via local proxy (/v1/messages)", "POST", "/v1/messages",
                 {"model": name, "messages": question, "max_tokens": 2048,
                  "tools": [{"name": "get_weather", "description": "Get the weather", "input_schema": schema}]},
                 base=proxy_url)
finally:
    proxy.terminate()
tools_ok = bool(reply) and any(b.get("type") == "tool_use" for b in reply.get("content") or [])
if reply:
    print("OK    Tool calling" if tools_ok else
          "FAIL  Tool calling: the model answered without using the tool. Claude Code cannot edit files or run commands without this.")
print(f"\nDemo app: {'ready' if app_ok else 'not ready'}.  Claude Code: {'ready' if tools_ok else 'not ready'}.")
sys.exit(0 if app_ok and tools_ok else 1)
