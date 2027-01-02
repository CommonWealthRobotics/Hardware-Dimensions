"""Shared validation for supplier evidence and explicit budget estimates."""

from decimal import Decimal, InvalidOperation
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit


class EvidenceError(ValueError):
    pass


def valid_url(value):
    if not isinstance(value, str) or any(c.isspace() or ord(c) < 32 for c in value):
        raise EvidenceError("URL must be an absolute HTTP(S) URL without whitespace")
    try:
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password or parts.netloc.endswith(":"):
            raise ValueError()
        parts.port
        if not re.fullmatch(r"[A-Za-z0-9.-]+", parts.hostname):
            raise ValueError()
    except ValueError as exc:
        raise EvidenceError("invalid HTTP(S) URL") from exc
    return value


def amount(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise EvidenceError("price must be a positive scalar number")
    if isinstance(value, str) and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise EvidenceError("price must not contain a currency symbol, range, or separator")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise EvidenceError("invalid numeric price") from exc
    if not result.is_finite() or result <= 0 or not math.isfinite(float(result)) or float(result) == 0:
        raise EvidenceError("price must be finite and positive")
    return result


def loads(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise EvidenceError(f"duplicate JSON key: {key}")
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=pairs)


def read_records(path, errors):
    try:
        records = loads(path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise EvidenceError("expected a list of records")
    except (OSError, ValueError) as exc:
        errors.append(f"{path.name}: {exc}")
        return []
    result = []
    for index, record in enumerate(records):
        if not isinstance(record, dict) or not isinstance(record.get("file"), str) or Path(record["file"]).name != record["file"] or not record["file"].endswith(".json") or not isinstance(record.get("option"), str) or record["option"] == "meta":
            errors.append(f"{path.name}[{index}]: invalid file/option")
        else:
            result.append((record, f"{path.name}[{index}]"))
    return result


