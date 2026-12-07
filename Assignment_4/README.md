# 🖥️ Local Desktop Agent

A single-file command-line agent that can inspect and edit local files, run shell commands after your approval, and read web pages. You give it a task in plain English; the model decides which tools to call, **Pydantic AI** runs the tool-calling loop, and the agent repeats until it has a final answer.

It uses NVIDIA's hosted `nvidia/nemotron-3.5-lightning-30b-a3b` model through the OpenAI-compatible endpoint at `integrate.api.nvidia.com/v1`.

> 💻 **Terminal only:** the agent runs in the command line. You type messages and read replies in the terminal; there is no web page or app interface.

---

## 📁 Assignment Structure

| Path | Description |
| :--- | :--- |
| `nvidia_agent.py` | The whole agent in one file: API key loading, model setup, tool definitions, and the terminal loop |
| `README.md` | This report |

---

## ✅ Why Pydantic AI

Pydantic AI brings several concrete benefits to this project:

- **Typed tool contracts.** Function arguments are declared with Python type hints, and Pydantic AI validates them before calling the tool. Malformed tool calls are caught early instead of reaching file or shell operations.
- **Schemas stay in sync with the code.** The model-facing JSON schema is generated from each function's signature and docstring, so there is no separate schema dictionary to update when a tool or parameter changes.
- **A reliable loop without custom plumbing.** Tool-call parsing, result messages, request limits, and the final answer are handled by `agent.run_sync()`. Fewer moving parts means fewer bugs in the part of the agent that is not the actual desktop actions.
- **Provider flexibility.** `OpenAIChatModel` and `OpenAIProvider` work with any OpenAI-compatible endpoint, so the model or provider can change without rewriting the tools.
- **Safer side effects.** The tools that write, move, or run commands are marked `sequential=True`, so they act as barriers and their approval prompts never overlap. The agent also supports tool approval hooks if it later grows a GUI or web interface.
- **Testable tools.** Each tool is a normal Python function, so it can be tested directly without calling a model, and a failing tool is easy to isolate from the model loop.
- **Appropriate scope.** It provides the tool-calling loop and validation this agent needs without imposing a graph, a multi-agent runtime, or a larger application architecture.

---

## 🛠️ Tools

| Tool | What it does |
| :--- | :--- |
| `list_files(folder)` | Lists the files and folders in a directory, with file sizes in KB |
| `read_file(path)` | Reads a text file and returns up to the first 20,000 characters |
| `write_file(path, content)` | Creates or overwrites a file; **asks you first** before overwriting an existing one |
| `move_file(src, dest)` | Moves or renames a file or folder; if `dest` ends with `/`, that folder is created first |
| `run_command(command)` | Runs a shell command in your home folder (2-minute timeout, first 10,000 characters of output); **asks you first** every time |
| `read_webpage(url)` | Downloads a web page, strips the HTML, and returns up to the first 15,000 characters of text |

Each tool is a plain Python function decorated with `@agent.tool_plain`. Pydantic AI builds the JSON schema the model sees from the function's **name, type hints, and docstring**, so there is no separate schema dictionary to maintain. Paths starting with `~` are expanded to your home folder.

---

## ⚙️ How It Works

1. **API key:** read from the `NVIDIA_API_KEY` environment variable, or from a `.env` file next to the script. If neither is found, the agent stops with a message explaining how to set it.
2. **Model:** an `OpenAIChatModel` points at NVIDIA's OpenAI-compatible endpoint, using `nvidia/nemotron-3.5-lightning-30b-a3b`.
3. **Agent:** a single `Agent` is created with a system instruction telling the model which OS it is on and which shell runs commands, to actually finish tasks with its tools, to look before it acts, and to end with a short summary. The agent is limited to one run at a time (`max_concurrency=1`), and the write/move/shell tools are marked `sequential=True`, so approval prompts never overlap.
4. **Tools:** each `@agent.tool_plain` function becomes a tool. Pydantic AI generates its schema from the signature and docstring, calls it when the model asks, and returns the result to the model.
5. **Each task:** `agent.run_sync(task, message_history=history)` runs the full tool-calling loop. The updated conversation is saved with `result.all_messages()`, so the next task remembers what happened before.
6. **Limits and errors:** a task can use at most 40 model requests (`UsageLimits(request_limit=40)`). Each tool catches its own exceptions and returns a short `error:` string, which is sent back to the model so it can try a different approach instead of crashing.
7. **Final answer:** when the model stops calling tools, its text is printed. Type `exit` to quit.

---

## 🚀 Running It

**You need:** Python 3.11 or newer, an internet connection, and a free NVIDIA API key from [build.nvidia.com](https://build.nvidia.com/).

Open a terminal in the `Assignment_4` folder, then follow the steps for your OS.

### 🐧 Linux / 🍎 macOS

```bash
python3 -m venv venv
source venv/bin/activate
pip install "pydantic-ai-slim[openai]"
export NVIDIA_API_KEY="nvapi-..."
python nvidia_agent.py
```

### 🪟 Windows (PowerShell)

```powershell
py -m venv venv
venv\Scripts\Activate.ps1
pip install "pydantic-ai-slim[openai]"
$env:NVIDIA_API_KEY="nvapi-..."
python nvidia_agent.py
```

If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.

### 🪟 Windows (Command Prompt)

```bat
py -m venv venv
venv\Scripts\activate.bat
pip install "pydantic-ai-slim[openai]"
set NVIDIA_API_KEY=nvapi-...
python nvidia_agent.py
```

### 🔑 Saving the key instead (any OS)

The `export` / `$env:` / `set` commands only last for the current terminal window. To avoid typing the key every time, create a file named `.env` next to `nvidia_agent.py`:

```
NVIDIA_API_KEY=nvapi-...
```

Never commit this file: add `.env` to your `.gitignore`.

### Example Session

Illustrative; the exact wording of replies will vary.

```
Local Desktop Agent ready on Linux (type 'exit' to quit)

You: what's in my Downloads folder?
  → looking in /home/you/Downloads

Agent: Your Downloads folder has 3 files: notes.pdf (120 KB), photo.jpg (2,340 KB) and old.zip (5,120 KB).

You: delete old.zip
  → wants to run: rm ~/Downloads/old.zip
  ⚠ allow? (y/n): y

Agent: Done. I removed old.zip from your Downloads folder.

You: exit
```

---

## 🖥️ Operating System Support

| Feature | Linux | macOS | Windows |
| :--- | :---: | :---: | :---: |
| File tools (`list_files`, `read_file`, `write_file`, `move_file`) | ✅ | ✅ | ✅ |
| `read_webpage` | ✅ | ✅ | ✅ |
| `run_command` | ✅ | ✅ | ✅ |

At start-up the agent detects your OS (`platform.system()`) and tells the model which one it is on and which shell runs its commands, so the model writes commands that work there:

- **Linux / macOS:** commands run with `/bin/sh` (for example `ls`, `df -h`, `grep`).
- **Windows:** commands run in **Command Prompt (`cmd.exe`)** (for example `dir`, `copy`, `del`). PowerShell-only commands need to be wrapped as `powershell -Command "..."`.

---

## ⚠️ Notes

- `write_file` asks before overwriting an existing file, and `run_command` asks before running any command. Read the command before you type `y`. The agent needs a real terminal because it reads these answers from the keyboard.
- `move_file` and `write_file` (for new files) do not ask first, and can reach anything your user account can access. The agent is meant for local, personal use only.
- Pydantic AI's own `requires_approval=True` tool option is available if this grows into a GUI or web app, where terminal prompts are not possible.
