# 🤖 Tool-Calling Chat Agent with Gemini

A small command-line chat agent built on Google's Gemini API (`gemini-3.5-flash`). The model decides on its own when to call local Python functions (tools), and the `google-genai` SDK runs them automatically and feeds the results back into the conversation.

> 💻 **Terminal only:** the agent runs in the command line. You type messages and read replies in the terminal; there is no web page or app interface.

---

## 📁 Assignment Structure

| Path | Description |
| :--- | :--- |
| `agent.py` | The agent: tool definitions, chat session setup, and the input loop |
| `README.md` | This report |

---

## 🛠️ Tools

| Tool | What it does |
| :--- | :--- |
| `get_time()` | Returns the current date and time |
| `calculate(expr)` | Evaluates a basic math expression such as `25 * 4 + 10` |
| `add_note(text)` | Appends a note or to-do item to `notes.txt` |
| `show_notes()` | Returns all saved notes |

Each tool is a plain Python function. Gemini reads its **name, type hints and docstring** to decide when to call it, so no separate JSON schema is needed.

---

## ⚙️ How It Works

1. A Gemini client is created with the key in `GEMINI_API_KEY`.
2. A chat session is started with a short system instruction and the four tools.
3. Each user message is sent with `chat.send_message()`. If the model needs a tool, the SDK calls the function and returns its result to the model before the final reply.
4. Type `exit` to quit.

---

## 🚀 Running It

```bash
pip install google-genai
export GEMINI_API_KEY="your-key"
python agent.py
```

### Example

```
You: what's 25 * 4 + 10?
Bot: 110

You: remind me to submit assignment 4
Bot: Saved!

You: show my notes
Bot: submit assignment 4
```

---

## ⚠️ Notes

- `calculate` uses `eval` with builtins disabled. That is not a real sandbox, so the agent is meant for local, personal use only.
- `notes.txt` is created in the directory you run the script from.
