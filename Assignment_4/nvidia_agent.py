"""Local Desktop Agent: a single-file command-line agent built with Pydantic AI.

The agent can inspect and edit local files, run shell commands after approval,
and read web pages. Pydantic AI owns the tool-calling loop; this file only
defines the tools, the model configuration, and the terminal UI.
"""

import os

# Keep the CLI output clean; set the variable before importing Pydantic AI.
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

import platform
import re
import shutil
import subprocess
import urllib.request

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.usage import UsageLimits

MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
BASE_URL = "https://integrate.api.nvidia.com/v1"
HOME = os.path.expanduser("~")
OS_NAME = {"Darwin": "macOS"}.get(platform.system(), platform.system())
SHELL = "cmd.exe" if os.name == "nt" else "/bin/sh"
MAX_REQUESTS = 40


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


def ask(question: str) -> bool:
    return input(f"  ⚠ {question} (y/n): ").strip().lower() == "y"


agent = Agent(
    OpenAIChatModel(
        MODEL,
        provider=OpenAIProvider(base_url=BASE_URL, api_key=load_api_key()),
    ),
    system_prompt=(
        f"You are a work agent running on the user's {OS_NAME} computer. Home folder: {HOME}. "
        f"Shell commands run in {SHELL}, so only use commands that work there. "
        "Actually finish the task using your tools; don't just explain how. "
        "Look before you act (list or read first), work step by step, "
        "and at the end give a short summary of what you did."
    ),
    max_concurrency=1,
)


@agent.tool_plain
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


@agent.tool_plain
def read_file(path: str) -> str:
    """Reads a text file and returns its content."""
    path = os.path.expanduser(path)
    print(f"  → reading {path}")
    try:
        with open(path, errors="ignore") as f:
            return f.read()[:20000]
    except Exception as e:
        return f"error: {e}"


@agent.tool_plain(sequential=True)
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


@agent.tool_plain(sequential=True)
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


@agent.tool_plain(sequential=True)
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


@agent.tool_plain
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


def main() -> None:
    history = []
    print(f"Local Desktop Agent ready on {OS_NAME} (type 'exit' to quit)\n")
    while True:
        task = input("You: ").strip()
        if task.lower() == "exit":
            break
        if not task:
            continue
        result = agent.run_sync(
            task,
            message_history=history,
            usage_limits=UsageLimits(request_limit=MAX_REQUESTS),
        )
        history = result.all_messages()
        print("\nAgent:", result.output, "\n")


if __name__ == "__main__":
    main()
