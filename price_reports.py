"""Spreadsheet export with explicit price provenance and purchase-unit assumptions."""

import csv
from pathlib import Path


COLUMNS = (
    "checked_at", "file", "option", "price_status", "source_kind", "previous_source",
    "result_source", "previous_price", "result_price", "currency", "unit", "basis",
    "assumptions", "errors",
)


def write_csv_report(report, path):
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for entry in report["options"]:
            before = entry["current"]
            after = {**before, **entry["changes"]}
            notes = {
                "unit": "not established",
                "basis": "Price not verified in this run; see JSON research records",
                "assumptions": "Confirm product identity and purchase quantity before ordering",
            }
            if entry["price_status"] in ("estimate", "included_component"):
                notes = {key: entry["budget"][key] for key in notes}
            elif entry["price_status"] == "live_verified":
                source = entry["live"][0]
                notes = {
                    "unit": "one item",
                    "basis": f"Live USD package price divided by {source['pack_quantity']}; {source['url']}",
                    "assumptions": "Reviewed product mapping; shipping and tax excluded; confirm fit and packaging before ordering",
                }
                if source["provider"] == "assembly":
                    components = "; ".join(f"{part['quantity']} x {part['name']} ({part['url']})" for part in source["components"])
                    notes["unit"] = "one complete assembly"
                    notes["basis"] = f"Live sum of all verified components, divided by {source['pack_quantity']}: {components}"
                    notes["assumptions"] = "Complete component pricing only; no partial total; shipping, tax and unlisted accessories excluded"
            elif entry["price_status"] == "historical_research":
                notes = {
                    "unit": "one item",
                    "basis": "; ".join(r["notes"] for r in entry["research"] if r.get("price_verified") is True),
                    "assumptions": "Dated observation explicitly enabled; not a fresh fetch",
                }
            writer.writerow({
                "checked_at": report["checked_at"], "file": entry["file"], "option": entry["option"],
                "price_status": entry["price_status"], "source_kind": entry.get("source_kind", "unclassified"),
                "previous_source": before.get("source", "not provided"), "result_source": after.get("source", "not provided"),
                "previous_price": before.get("price", "not provided"), "result_price": after.get("price", "not provided"),
                "currency": "USD", **notes, "errors": "; ".join(entry["errors"]),
            })
