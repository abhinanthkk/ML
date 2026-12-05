# 🖥️ Local Desktop Agent

A command-line chat agent that runs on NVIDIA's hosted `nvidia/nemotron-3.5-lightning-30b-a3b` model. The model decides on its own when to call local Python functions (tools); the agent runs them and sends the results back to the model until it has a final answer. The tool-calling loop is written by hand using the OpenAI Python client against NVIDIA's OpenAI-compatible endpoint, with no agent framework.

> 💻 **Terminal only:** the agent runs in the command line. You type messages and read replies in the terminal; there is no web page or app interface.

---

## 📁 Assignment Structure

| Path | Description |
| :--- | :--- |
| `nvidia_agent.py` | The agent: API key loading, tools, tool schemas, the tool-calling loop, and the input loop |
| `README.md` | This report |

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

Each tool is a plain Python function. A small `tool()` helper turns it into the JSON schema the API expects, using the function's **name and docstring** plus a short description of each argument. Paths starting with `~` are expanded to your home folder.

---

## ⚙️ How It Works

1. **API key:** read from the `NVIDIA_API_KEY` environment variable, or from a `.env` file next to the script. If neither is found, the agent stops with a message explaining how to set it.
2. **Conversation:** kept in a `messages` list that starts with a system instruction telling the model to actually finish tasks with its tools, look before it acts, and end with a short summary.
3. **Each task** is added to the list and sent to NVIDIA's API (`integrate.api.nvidia.com/v1`) with the tool schemas, using the `openai` client (`temperature=0.2`, up to 2,048 tokens per reply).
4. **Tool calls:** if the reply asks for tools, the agent runs each one and sends the result back as a `tool` message. Errors (a bad path, unknown tool, or bad arguments) are sent back as text instead of crashing, so the model can try something else.
5. **Final answer:** when a reply has no tool calls, its text is printed. A single task can use at most 40 model turns, after which the agent replies `stopped: too many steps`.
6. Type `exit` to quit.

---

## 🚀 Running It

**You need:** Python 3.10 or newer, an internet connection, and a free NVIDIA API key from [build.nvidia.com](https://build.nvidia.com/).

Open a terminal in the `Assignment_4` folder, then follow the steps for your OS.

### 🐧 Linux / 🍎 macOS

```bash
python3 -m venv venv
source venv/bin/activate
pip install openai
export NVIDIA_API_KEY="nvapi-..."
python nvidia_agent.py
```

### 🪟 Windows (PowerShell)

```powershell
py -m venv venv
venv\Scripts\Activate.ps1
pip install openai
$env:NVIDIA_API_KEY="nvapi-..."
python nvidia_agent.py
```

If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.

### 🪟 Windows (Command Prompt)

```bat
py -m venv venv
venv\Scripts\activate.bat
pip install openai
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
Work agent ready. Give it a task (or 'exit').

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
| `run_command` | ✅ | ✅ mostly | ⚠️ limited |

The agent was written for **Ubuntu**: the system instruction tells the model it is on an Ubuntu laptop, and `run_command` asks for Linux shell commands.

- **macOS:** commands run with `/bin/sh`, and most Linux commands (`ls`, `mv`, `rm`, `grep`, …) work the same.
- **Windows:** commands run in **Command Prompt (`cmd.exe`)**, so Linux commands such as `ls` or `rm` fail. The model sees the error and can try again, but tasks that need `run_command` may not finish. Everything else works normally.

---

## ⚠️ Notes

- `write_file` asks before overwriting an existing file, and `run_command` asks before running any command. Read the command before you type `y`. The agent needs a real terminal because it reads these answers from the keyboard.
- `move_file` and `write_file` (for new files) do not ask first, and can reach anything your user account can access. The agent is meant for local, personal use only.
