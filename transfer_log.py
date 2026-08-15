import json
from pathlib import Path

LOG_FILE = Path("transfers.json")


def _load() -> list:
    if LOG_FILE.exists():
        try:
            return json.loads(LOG_FILE.read_text())
        except Exception:
            return []
    return []


def save_request(ticket: dict, user_email: str, user_company: str) -> None:
    """Append a completed transfer ticket to the persistent log."""
    records = _load()
    records.append({
        "ticket_id":    ticket["id"],
        "item":         ticket["item"],
        "qty":          ticket["qty"],
        "from_store":   ticket["from_store"],
        "to_store":     ticket["to_store"],
        "issued":       ticket["issued"],
        "user_email":   user_email.lower(),
        "user_company": user_company,
        "status":       "Pending Courier Pickup",
    })
    LOG_FILE.write_text(json.dumps(records, indent=2))


def get_sent(user_email: str) -> list:
    """Requests initiated by this user (they are the receiving store)."""
    return [r for r in _load() if r.get("user_email") == user_email.lower()]


def get_received(store_name: str) -> list:
    """Requests directed at this store as the supplying store."""
    return [r for r in _load() if r.get("from_store") == store_name]


def cancel_request(ticket_id: str) -> bool:
    """Mark a transfer request as Cancelled. Returns True if found."""
    records = _load()
    found = False
    for r in records:
        if r.get("ticket_id") == ticket_id:
            r["status"] = "Cancelled"
            found = True
            break
    if found:
        LOG_FILE.write_text(json.dumps(records, indent=2))
    return found
