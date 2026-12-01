import os
from datetime import datetime
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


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


chat = client.chats.create(
    model="gemini-3.5-flash",
    config=types.GenerateContentConfig(
        system_instruction="You're a helpful assistant. Keep replies short.",
        tools=[get_time, calculate, add_note, show_notes],
    ),
)

print("Agent ready (type 'exit' to quit)\n")
while True:
    msg = input("You: ")
    if msg.lower() == "exit":
        break
    reply = chat.send_message(msg)
    print("Bot:", reply.text, "\n")
