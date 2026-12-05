import os
import re
import json
import platform
import shutil
import subprocess
import urllib.request
from openai import OpenAI

def load_api_key() -> str:
    """Reads NVIDIA_API_KEY from the environment, falling back to a local .env file."""
    key = os.environ.get("NVIDIA_API_KEY")
    if key:
        return key.strip()
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line.startswith("NVIDIA_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit(
        "NVIDIA_API_KEY is not set.\n"
        "Export it (`export NVIDIA_API_KEY=nvapi-...`) or add it to .env:\n"
        "  NVIDIA_API_KEY=nvapi-..."
    )


client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=load_api_key(),
)
MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
HOME = os.path.expanduser("~")
OS_NAME = {"Darwin": "macOS"}.get(platform.system(), platform.system())
SHELL = "cmd.exe" if os.name == "nt" else "/bin/sh"  # what subprocess uses with shell=True


def ask(question):
    return input(f"  ⚠ {question} (y/n): ").strip().lower() == "y"


def list_files(folder: str) -> str:
    """Lists files and folders inside a directory, with sizes. Use ~ for home."""
    folder = os.path.expanduser(folder)
    print(f"  → looking in {folder}")
    try:
        items = []
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if os.path.isdir(path):
                items.append(f"[dir]  {name}")
            else:
                items.append(f"{os.path.getsize(path) // 1024:>8} KB  {name}")
        return "\n".join(items) or "empty folder"
    except Exception as e:
        return f"error: {e}"


def read_file(path: str) -> str:
    """Reads a text file and returns its content."""
    path = os.path.expanduser(path)
    print(f"  → reading {path}")
    try:
        with open(path, errors="ignore") as f:
            return f.read()[:20000]
    except Exception as e:
        return f"error: {e}"


def write_file(path: str, content: str) -> str:
    """Creates or overwrites a file with the given content."""
    path = os.path.expanduser(path)
    if os.path.exists(path) and not ask(f"overwrite {path}?"):
        return "user said no"
    print(f"  → writing {path}")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    return "done"


def move_file(src: str, dest: str) -> str:
    """Moves or renames a file or folder. Creates the destination folder if needed."""
    src, dest = os.path.expanduser(src), os.path.expanduser(dest)
    print(f"  → moving {src} -> {dest}")
    try:
        if dest.endswith("/"):
            os.makedirs(dest, exist_ok=True)
        shutil.move(src, dest)
        return "moved"
    except Exception as e:
        return f"error: {e}"


def run_command(command: str) -> str:
    """Runs a shell command and returns the output. The user must approve it."""
    print(f"  → wants to run: {command}")
    if not ask("allow?"):
        return "user said no"
    try:
        out = subprocess.run(command, shell=True, capture_output=True,
                             text=True, timeout=120, cwd=HOME)
        return (out.stdout + out.stderr)[:10000] or "(no output)"
    except Exception as e:
        return f"error: {e}"


def read_webpage(url: str) -> str:
    """Downloads a web page and returns its readable text."""
    print(f"  → opening {url}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=20).read().decode(errors="ignore")
        html = re.sub(r"<(script|style).*?</\1>", "", html, flags=re.S)
        text = re.sub(r"<[^>]+>", " ", html)
        return re.sub(r"\s+", " ", text)[:15000]
    except Exception as e:
        return f"error: {e}"


def tool(fn, **params):
    """Turns a python function into the tool format the API expects."""
    return {
        "type": "function",
        "function": {
            "name": fn.__name__,
            "description": fn.__doc__,
            "parameters": {
                "type": "object",
                "properties": {p: {"type": "string", "description": d} for p, d in params.items()},
                "required": list(params),
            },
        },
    }


functions = {f.__name__: f for f in [list_files, read_file, write_file, move_file, run_command, read_webpage]}
tools = [
    tool(list_files, folder="folder path, e.g. ~/Downloads"),
    tool(read_file, path="file path"),
    tool(write_file, path="file path", content="full text to write"),
    tool(move_file, src="current path", dest="new path (end with / for a folder)"),
    tool(run_command, command="shell command to run"),
    tool(read_webpage, url="full web address"),
]

messages = [{
    "role": "system",
    "content": (
        f"You are a work agent running on the user's {OS_NAME} computer. Home folder: {HOME}. "
        f"Shell commands run in {SHELL}, so only use commands that work there. "
        "Actually finish the task using your tools; don't just explain how. "
        "Look before you act (list or read first), work step by step, "
        "and at the end give a short summary of what you did."
    ),
}]


def run(task):
    messages.append({"role": "user", "content": task})
    for _ in range(40):
        res = client.chat.completions.create(
            model=MODEL, messages=messages, tools=tools, max_tokens=2048, temperature=0.2
        )
        msg = res.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            return msg.content

        for call in msg.tool_calls:
            fn = functions.get(call.function.name)
            try:
                args = json.loads(call.function.arguments or "{}")
                result = fn(**args) if fn else "unknown tool"
            except Exception as e:
                result = f"error: {e}"
            messages.append({"role": "tool", "tool_call_id": call.id, "content": str(result)})
    return "stopped: too many steps"


print("Work agent ready. Give it a task (or 'exit').\n")
while True:
    task = input("You: ").strip()
    if task.lower() == "exit":
        break
    if task:
        print("\nAgent:", run(task), "\n")
