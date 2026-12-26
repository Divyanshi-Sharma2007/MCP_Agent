import ast
import operator
from mcp.server import MCPServer
import json
from pathlib import Path
import httpx

mcp = MCPServer("power-agent")

OPS = {ast.Add: operator.add, ast.Sub: operator.sub,
       ast.Mult: operator.mul, ast.Div: operator.truediv}

def evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](evaluate(node.left), evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -evaluate(node.operand)
    raise ValueError("Only numbers and + - * / are allowed")

@mcp.tool()
def calculate(expression: str) -> float:
    """Evaluate an arithmetic expression, such as '(25 * 4) + 10'."""
    return evaluate(ast.parse(expression, mode="eval").body)

NOTES_FILE = Path(__file__).parent / "notes.json"

@mcp.tool()
def get_weather(city: str) -> str:
    """Get the current temperature and wind speed for a city."""
    geo = httpx.get("https://geocoding-api.open-meteo.com/v1/search",
                    params={"name": city, "count": 1}, timeout=10)
    geo.raise_for_status()
    results = geo.json().get("results")
    if not results:
        return f"City not found: {city}"
    place = results[0]
    res = httpx.get("https://api.open-meteo.com/v1/forecast",
                    params={"latitude": place["latitude"],
                            "longitude": place["longitude"],
                            "current": "temperature_2m,wind_speed_10m"},
                    timeout=10)
    res.raise_for_status()
    now = res.json()["current"]
    return (f"{place['name']}, {place.get('country', '')}: "
            f"{now['temperature_2m']} °C, wind {now['wind_speed_10m']} km/h")

def load_notes() -> list[str]:
    if NOTES_FILE.exists():
        return json.loads(NOTES_FILE.read_text(encoding="utf-8"))
    return []

@mcp.tool()
def add_note(text: str) -> str:
    if not text.strip() or len(text) > 500:
        return "Note must be 1 to 500 characters"
    """Save a note."""
    notes = load_notes() + [text]
    NOTES_FILE.write_text(json.dumps(notes, indent=2), encoding="utf-8")
    return "Note saved"

@mcp.tool()
def search_notes(keyword: str) -> list[str]:
    """Find saved notes containing a keyword. Use an empty keyword to list all."""
    return [n for n in load_notes() if keyword.lower() in n.lower()]

@mcp.tool()
def delete_note(text: str) -> str:
    """Delete one note. The text must exactly match a saved note, so search first."""
    notes = load_notes()
    if text not in notes:
        return "No note with that exact text"
    notes.remove(text)
    NOTES_FILE.write_text(json.dumps(notes, indent=2), encoding="utf-8")
    return "Note deleted"

@mcp.tool()
def get_repo(repo: str) -> str:
    """Get details and README of a public GitHub repo, given as 'owner/name'."""
    url = f"https://api.github.com/repos/{repo}"
    info = httpx.get(url, timeout=10)
    if info.status_code != 200:
        return f"Could not get repo (status {info.status_code})"
    data = info.json()
    readme = httpx.get(f"{url}/readme", timeout=10,
                       headers={"Accept": "application/vnd.github.raw+json"})
    text = readme.text[:3000] if readme.status_code == 200 else "No README"
    return (f"{data['full_name']}: {data['description']}\n"
            f"Stars: {data['stargazers_count']}, Language: {data['language']}\n"
            f"README:\n{text}")

if __name__ == "__main__":
    mcp.run()