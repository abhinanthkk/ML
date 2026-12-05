# 🤖 Tool-Calling Chat Agent with NVIDIA Nemotron

A command-line chat agent that runs on NVIDIA's hosted `nvidia/nemotron-3.5-lightning-30b-a3b` model. The model decides on its own when to call local Python functions (tools); the agent runs them and sends the results back to the model until it has a final answer. The tool-calling loop is written by hand using the OpenAI Python client against NVIDIA's OpenAI-compatible endpoint, with no agent framework.

> 💻 **Terminal only:** the agent runs in the command line. You type messages and read replies in the terminal; there is no web page or app interface.

---

## 📁 Assignment Structure

| Path | Description |
| :--- | :--- |
| `nvidia_agent.py` | The agent: tool definitions, tool schemas, the tool-calling loop, and the input loop |
| `README.md` | This report |

---

## 🛠️ Tools

| Tool | What it does |
| :--- | :--- |
| `list_files(folder)` | Lists files and folders in a directory, with sizes |
| `read_file(path)` | Reads a text file (first 20,000 characters) |
| `write_file(path, content)` | Creates or overwrites a file, asking before overwriting |
| `move_file(src, dest)` | Moves or renames a file or folder, creating folders as needed |
| `run_command(command)` | Runs a Linux shell command after the user approves it |
| `read_webpage(url)` | Downloads a web page and returns its readable text |

Each tool is a plain Python function. Its JSON schema is built from the function's **name, docstring, and parameters**, so the model knows what each tool does and which arguments it takes.

---

## ⚙️ How It Works

1. The conversation is kept in a `messages` list that starts with a short system instruction describing the machine and the expected working style.
2. Each user message is added to the list and sent to NVIDIA's OpenAI-compatible chat completions API (`integrate.api.nvidia.com`) together with the tool schemas, using the `openai` Python client.
3. If the reply contains `tool_calls`, the agent runs each requested function (asking for approval where needed), adds the result to `messages` as a `tool` message, and asks the model again.
4. When the reply has no tool calls, its text is printed as the answer.
5. Type `exit` to quit. A single task can use at most 40 model turns.

---

## 🚀 Running It

```bash
python -m venv venv
source venv/bin/activate
pip install openai
export NVIDIA_API_KEY="your-key"
python nvidia_agent.py
```

You can also put the key in a `.env` file next to the script (it is gitignored):

```
NVIDIA_API_KEY=nvapi-...
```

Get an API key from [build.nvidia.com](https://build.nvidia.com/).

### Example Output

```
Work agent ready. Give it a task (or 'exit').

You: how big is my Downloads folder?
  → looking in /home/you/Downloads
Agent: Your Downloads folder contains 3 files: ...

You: delete the oldest one
  → wants to run: rm ~/Downloads/old.pdf
  ⚠ allow? (y/n): y
Agent: Done — I removed old.pdf.

You: exit
```

---

## ⚠️ Notes

- `write_file` asks before overwriting an existing file, and `run_command` asks before running any shell command. The agent needs a real terminal because it reads keyboard input.
- `run_command` runs commands with `shell=True`, and `move_file` can move anything the user can access. The agent is meant for local, personal use only.
