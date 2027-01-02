"""Explicit planning estimates and included-component costing policies."""

from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from price_validation import EvidenceError, amount, read_records, valid_url


SOURCE_KINDS = frozenset({"exact_product", "category", "search", "reference"})


def load_budgets(root, errors):
    budgets = {}
    for path in sorted(Path(root).glob("budget_*.json")):
        for record, origin in read_records(path, errors):
            budgets.setdefault((record["file"], record["option"]), []).append((record, origin))
    return budgets


def budget_candidate(records):
    if len(records) != 1:
        raise EvidenceError("expected one budget record per option; duplicate estimates require review")
    record, origin = records[0]
    if record.get("price_kind") not in ("estimate", "included_component") or record.get("currency") != "USD":
        raise EvidenceError("budget record must identify a USD estimate or included-component cost")
    if record["price_kind"] == "included_component":
        if not isinstance(record.get("included_with"), str) or not record["included_with"].strip():
            raise EvidenceError("included-component cost requires an included_with parent description")
    if record.get("source_kind") not in SOURCE_KINDS:
        raise EvidenceError("budget source_kind must identify an exact product, category, search, or reference")
    for field in ("unit", "basis", "assumptions", "checked_at"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise EvidenceError(f"budget record requires a nonempty {field}")
    try:
        checked = datetime.fromisoformat(record["checked_at"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise EvidenceError("budget checked_at must be an ISO timestamp") from exc
    if checked.utcoffset() is None:
        raise EvidenceError("budget checked_at requires a timezone")
    source = valid_url(record.get("source"))
    host = urlsplit(source).hostname.lower()
    if host == "commonwealthrobotics.com" or host.endswith(".commonwealthrobotics.com"):
        raise EvidenceError("budget source cannot use the Commonwealth Robotics placeholder")
    price = float(amount(record.get("price")))
    return {"record": origin, **record, "price": price, "source": source}
