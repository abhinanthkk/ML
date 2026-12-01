import os
import json
from datetime import datetime
import httpx

API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
HEADERS = {"Authorization": f"Bearer {os.environ['NVIDIA_API_KEY']}"}


def get_time() -> str:
    """Returns the current date and time."""
    return datetime.now().strftime("%d %b %Y, %I:%M %p")


def calculate(expr: str) -> str:
    """Solves a basic math expression like '25 * 4 + 10'."""
    try:
        return str(eval(expr, {"__builtins__": {}}))
    except Exception:
        return "couldn't calculate that"


def add_note(text: str) -> str:
    """Saves a note or todo item."""
    with open("notes.txt", "a") as f:
        f.write(text + "\n")
    return "saved"


def show_notes() -> str:
    """Shows all saved notes."""
    if not os.path.exists("notes.txt"):
        return "no notes yet"
    return open("notes.txt").read()


FUNCS = {f.__name__: f for f in [get_time, calculate, add_note, show_notes]}
ARGS = {"calculate": "expr", "add_note": "text"}  # the one string arg each takes, if any
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": f.__doc__,
            "parameters": {
                "type": "object",
                "properties": {ARGS[name]: {"type": "string"}} if name in ARGS else {},
                "required": [ARGS[name]] if name in ARGS else [],
            },
        },
    }
    for name, f in FUNCS.items()
]

messages = [{"role": "system", "content": "You're a helpful assistant. Keep replies short."}]


def ask(msg: str) -> str:
    messages.append({"role": "user", "content": msg})
    while True:
        r = httpx.post(API_URL, headers=HEADERS, timeout=60,
                       json={"model": MODEL, "messages": messages, "tools": TOOLS})
        r.raise_for_status()
        reply = r.json()["choices"][0]["message"]
        messages.append(reply)
        if not reply.get("tool_calls"):
            return reply["content"]
        for call in reply["tool_calls"]:
            fn = call["function"]
            args = json.loads(fn["arguments"] or "{}")
            result = FUNCS[fn["name"]](**args) if fn["name"] in FUNCS else "unknown tool"
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})


print("Agent ready (type 'exit' to quit)\n")
while True:
    msg = input("You: ")
    if msg.lower() == "exit":
        break
    print("Bot:", ask(msg), "\n")
