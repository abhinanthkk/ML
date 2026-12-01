# 🤖 Tool-Calling Chat Agent with NVIDIA Nemotron

A small command-line chat agent that uses NVIDIA's hosted `nemotron-3.5-lightning-30b-a3b` model. The model decides on its own when to call local Python functions (tools); the agent runs them and sends the results back to the model until it has a final answer. The tool-calling loop is written by hand with plain HTTP requests, with no agent framework.

> 💻 **Terminal only:** the agent runs in the command line. You type messages and read replies in the terminal; there is no web page or app interface.

---

## 📁 Assignment Structure

| Path | Description |
| :--- | :--- |
| `agent.py` | The agent: tool definitions, tool schemas, the tool-calling loop, and the input loop |
| `README.md` | This report |

---

## 🛠️ Tools

| Tool | What it does |
| :--- | :--- |
| `get_time()` | Returns the current date and time |
| `calculate(expr)` | Evaluates a basic math expression such as `25 * 4 + 10` |
| `add_note(text)` | Appends a note or to-do item to `notes.txt` |
| `show_notes()` | Returns all saved notes |

Each tool is a plain Python function. Its JSON schema (`TOOLS`) is built from the function's **name and docstring**, so the model knows what each tool does and which argument it takes.

---

## ⚙️ How It Works

1. The conversation is kept in a `messages` list that starts with a short system instruction.
2. Each user message is added to the list and sent to NVIDIA's OpenAI-compatible chat completions API (`integrate.api.nvidia.com`) together with the tool schemas, using `httpx`.
3. If the reply contains `tool_calls`, the agent runs each requested function, adds the result to `messages` as a `tool` message, and asks the model again.
4. When the reply has no tool calls, its text is printed as the answer.
5. Type `exit` to quit.

---

## 🚀 Running It

```bash
pip install httpx
export NVIDIA_API_KEY="your-key"
python agent.py
```

Get an API key from [build.nvidia.com](https://build.nvidia.com/).

### Example Output

```
Agent ready (type 'exit' to quit)

You: what's 25 * 4 + 10?
Bot: The result is **110**.

You: remind me to submit assignment 4
Bot: Note saved: "Submit assignment 4".

You: show my notes
Bot: Here are your notes:

- Submit assignment 4

You: exit
```

---

## ⚠️ Notes

- `calculate` uses `eval` with builtins disabled. That is not a real sandbox, so the agent is meant for local, personal use only.
- `notes.txt` is created in the directory you run the script from.
