import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from mcp import Client, StdioServerParameters

load_dotenv()
llm = Groq()
MODEL = os.getenv("GROQ_MODEL")
SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(Path(__file__).parent / "server.py")],
)

def ask_terminal(text):
    return input(f"  Delete '{text}'? (y/n): ").strip().lower() == "y"

async def get_tools(mcp):
    listed = await mcp.list_tools()
    return [{"type": "function", "function": {
        "name": t.name, "description": t.description,
        "parameters": t.input_schema}} for t in listed.tools]

async def answer(mcp, tools, messages, confirm=ask_terminal):
    for _ in range(5):  # maximum tool rounds
        reply = llm.chat.completions.create(
            model=MODEL, messages=messages, tools=tools
        ).choices[0].message

        if not reply.tool_calls:
            messages.append({"role": "assistant", "content": reply.content})
            return reply.content

        messages.append({
            "role": "assistant",
            "tool_calls": [c.model_dump() for c in reply.tool_calls],
        })

        for call in reply.tool_calls:
            name = call.function.name
            print(f"  [tool] {name} {call.function.arguments}")
            try:
                args = json.loads(call.function.arguments or "{}")
                if name == "delete_note" and not confirm(args.get("text")):
                    messages.append({"role": "tool", "tool_call_id": call.id,
                                     "content": "Deletion not allowed by user"})
                    continue
                result = await mcp.call_tool(name, args)
                output = "\n".join(
                    b.text for b in result.content if b.type == "text"
                ) or "No results"
            except Exception as e:
                output = f"Tool error: {e}"
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": output}
            )
    return "I stopped after too many tool calls."

async def main():
    async with Client(SERVER) as mcp:
        listed = await mcp.list_tools()
        tools = [{
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.input_schema,
            },
        } for t in listed.tools]

        messages = [{"role": "system",
                     "content": "You are a helpful agent. Use tools when needed."}]
        while True:
            question = input("\nYou: ").strip()
            if question.lower() in ("exit", "quit"):
                break
            messages = messages[:1] + messages[1:][-20:]
            while len(messages) > 1 and messages[1]["role"] != "user":
                del messages[1]
            saved = len(messages)
            messages.append({"role": "user", "content": question[:2000]})
            try:
                print("Agent:", await answer(mcp, tools, messages))
            except Exception as e:
                del messages[saved:]
                print("Error:", e)

if __name__ == "__main__":
    asyncio.run(main())