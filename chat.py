"""Chat with Qwen in the terminal. Run: uv run chat.py"""
from openai import OpenAIError

import qwen
from db import History


def main() -> None:
    client, model = qwen.client(), qwen.model()
    messages = [{"role": "system", "content": "You are a helpful assistant."}]
    history = History(model)
    print(f"Chatting with {model}. Type 'exit' to stop.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            history.close()
            return
        if text.lower() in {"exit", "quit"}:
            history.close()
            return
        if not text:
            continue
        messages.append({"role": "user", "content": text})
        print("Qwen: ", end="", flush=True)
        reply = ""
        try:
            # No streaming: the server's gateway returns no chunks, so fetch the whole reply.
            response = client.chat.completions.create(model=model, messages=messages)
            reply = response.choices[0].message.content or ""
            print(reply)
        except OpenAIError as error:
            print(f"\nRequest failed: {error}")
            messages.pop()
            continue
        messages.append({"role": "assistant", "content": reply})
        history.add("user", text)
        history.add("assistant", reply)


if __name__ == "__main__":
    main()
