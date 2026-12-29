"""Check what the Qwen server supports. Run: uv run check.py"""
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

import qwen

url, key, name = qwen.base_url(), qwen.setting("QWEN_API_KEY"), qwen.model()
http = httpx.Client(headers={"Authorization": f"Bearer {key}"}, timeout=120)
parsed = urlparse(url)
if parsed.scheme == "http" and parsed.hostname not in {"localhost", "127.0.0.1"}:
    print("NOTE  Plain http: your key and prompts are not encrypted. Do not send private data.")


def call(label: str, address: str, body: dict) -> dict | None:
    try:
        response = http.post(address, json={"model": name, **body})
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


weather = [{"role": "user", "content": "What is the weather in Delhi? Use the tool."}]
schema = {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}

chat = call("Chat", f"{url}/chat/completions",
            {"messages": [{"role": "user", "content": "Say hello in five words."}], "max_tokens": 50})
if chat:
    print(f"        Qwen said: {chat['choices'][0]['message']['content']}")

tools = call("Tool request accepted", f"{url}/chat/completions",
             {"messages": weather, "max_tokens": 200, "tools": [
                 {"type": "function", "function": {"name": "get_weather", "parameters": schema}}]})
if tools:
    used = bool(tools["choices"][0]["message"].get("tool_calls"))
    print("OK    Model called the tool" if used else "NOTE  Model answered without calling the tool")

# claude-qwen talks to Qwen through proxy.py, so test that path.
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
    messages = call("Claude Code via local proxy (optional)", f"{proxy_url}/v1/messages",
                    {"messages": weather, "max_tokens": 200, "tools": [{"name": "get_weather", "input_schema": schema}]})
finally:
    proxy.terminate()
claude_ok = bool(messages) and any(b.get("type") == "tool_use" for b in messages.get("content") or [])

print(f"\nDemo app: {'ready' if chat else 'not ready'}.  Claude Code: {'ready' if claude_ok else 'not ready'}.")
sys.exit(0 if chat else 1)
