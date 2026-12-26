import asyncio
import streamlit as st
from mcp import Client
from agent import SERVER, answer, get_tools

st.title("MCP Power Agent")
allow_delete = st.sidebar.checkbox("Allow deleting notes")

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system",
        "content": "You are a helpful agent. Use tools when needed."}]
messages = st.session_state.messages

for m in messages:
    if m["role"] in ("user", "assistant") and m.get("content"):
        st.chat_message(m["role"]).write(m["content"])

async def run():
    async with Client(SERVER) as mcp:
        tools = await get_tools(mcp)
        return await answer(mcp, tools, messages,
                            confirm=lambda text: allow_delete)

question = st.chat_input("Ask something", max_chars=2000)
if question:
    st.chat_message("user").write(question)
    saved = len(messages)
    messages.append({"role": "user", "content": question})
    try:
        with st.spinner("Thinking..."):
            reply = asyncio.run(run())
        st.chat_message("assistant").write(reply)
    except Exception as e:
        del messages[saved:]
        st.error(f"Error: {e}")