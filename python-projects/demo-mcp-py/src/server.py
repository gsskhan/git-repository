import json
from datetime import date
from pathlib import Path
from mcp.server.mcpserver import MCPServer

server = MCPServer("ExpenseTracker")

# Project root (one level above src/)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "expenses.json"


def _load_expenses() -> list[dict]:
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def _save_expenses(items: list[dict]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(items, indent=2), encoding="utf-8")


@server.tool()
def add_expense(amount: float, category: str, note: str = "") -> str:
    """Record a new expense with an amount, category, and optional note."""
    items = _load_expenses()
    entry = {
        "id": len(items) + 1,
        "date": date.today().isoformat(),
        "amount": round(amount, 2),
        "category": category.strip().lower(),
        "note": note.strip(),
    }
    items.append(entry)
    _save_expenses(items)
    return json.dumps({"status": "saved", "expense": entry})


@server.tool()
def list_expenses(category: str | None = None) -> str:
    """List recorded expenses, optionally filtered by category."""
    items = _load_expenses()
    if category:
        target = category.strip().lower()
        items = [x for x in items if x["category"] == target]
    return json.dumps({"count": len(items), "expenses": items})


@server.tool()
def get_category_summary() -> str:
    """Return total spending grouped by category and overall total."""
    items = _load_expenses()
    totals: dict[str, float] = {}
    for item in items:
        cat = item["category"]
        totals[cat] = round(totals.get(cat, 0.0) + float(item["amount"]), 2)
    grand_total = round(sum(totals.values()), 2)
    return json.dumps({"by_category": totals, "grand_total": grand_total})


if __name__ == "__main__":
    server.run(transport="stdio")