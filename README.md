# MCP Power Agent
An AI agent that uses a Groq LLM and an MCP server to call tools.

## Tools
| Tool | What it does |
|---|---|
| `calculate` | Arithmetic with `+ - * /` |
| `get_weather` | Current weather from Open-Meteo |
| `add_note` | Saves a note |
| `search_notes` | Finds saved notes |
| `delete_note` | Deletes a note after you confirm |
| `get_repo` | Details and README of a public GitHub repo |

## How it works
User → `agent.py` (MCP client + Groq) → `server.py` (tools)

The LLM chooses a tool, the server runs it, and the LLM uses the result to answer.

## Setup
1. Install Python 3.10+ and `uv`
2. Create a `.env` file:
   ```
   GROQ_API_KEY=your_key_here
   GROQ_MODEL=openai/gpt-oss-120b
   ```
3. Install packages: `uv sync`

## Run
```bash
uv run agent.py
```
Type `exit` to quit.

## Test
```bash
uv run pytest test_server.py
```

## Example prompts
- Check the weather in Jaipur, convert it to Fahrenheit and save it as a note
- Show all my notes
- What is the modelcontextprotocol/python-sdk repo about?

## Safety
- Calculator does not use `eval`
- Maximum 5 tool rounds per question
- Confirmation before deleting a note

## Limitations
- Chat history is lost when the agent closes
- `get_repo` needs the exact `owner/name` and reads only basic details and the README