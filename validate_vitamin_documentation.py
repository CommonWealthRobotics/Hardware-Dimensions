#!/usr/bin/env python3
"""Validate flat vitamin descriptions and the four-view documentation asset contract."""

import argparse
import json
from pathlib import Path
import struct


CONTROL_KEYS = {"scriptGit", "scriptFile", "actuator", "shaft", "motor"}
VIEW_KEYS = {"top": "illustrationTop", "front": "illustrationFront", "left": "illustrationLeft", "isometric": "illustrationIsometric"}
RESERVED_KEYS = CONTROL_KEYS | set(VIEW_KEYS.values()) | {"illustrationSize"}


def metadata_errors(catalog):
    if not isinstance(catalog, dict) or not isinstance(catalog.get("meta"), dict):
        return ["catalog requires a meta object"]
    sizes = {name: values for name, values in catalog.items() if name != "meta"}
    if not sizes or any(not isinstance(values, dict) for values in sizes.values()):
        return ["catalog requires size objects"]
    keys = set().union(*(values.keys() for values in sizes.values()))
    meta = catalog["meta"]
    errors = []
    for key in sorted(keys):
        if key in RESERVED_KEYS:
            errors.append(f"measurement collides with reserved metadata: {key}")
        elif not isinstance(meta.get(key), str) or not meta[key].strip():
            errors.append(f"missing string description: {key}")
    for key in sorted(set(meta) - keys - RESERVED_KEYS):
        errors.append(f"description has no corresponding size parameter: {key}")
    for key in CONTROL_KEYS & meta.keys():
        if not isinstance(meta[key], str) or not meta[key].strip():
            errors.append(f"control metadata must remain a string: {key}")
    return errors


def validate(root, baseline=None):
    root = Path(root)
    errors = []
    paths = sorted((root / "json").glob("*.json"))
    if not paths:
        return {"types": 0, "parameter_descriptions": 0, "images": 0, "errors": ["no vitamin catalogs found"]}
    previous = json.loads(Path(baseline).read_text()) if baseline is not None else {}
    descriptions = 0
    images = 0
    for path in paths:
        try:
            catalog = json.loads(path.read_text())
        except (OSError, ValueError) as error:
            errors.append(f"{path.name}: {error}")
            continue
        errors.extend(f"{path.name}: {message}" for message in metadata_errors(catalog))
        if not isinstance(catalog, dict) or not isinstance(catalog.get("meta"), dict):
            continue
        sizes = {name: values for name, values in catalog.items() if name != "meta"}
        if not sizes or any(not isinstance(values, dict) for values in sizes.values()):
            continue
        descriptions += len(set().union(*(values.keys() for values in sizes.values())))
        meta = catalog["meta"]
        if path.name in previous:
            old = previous[path.name]
            if sizes != {name: values for name, values in old.items() if name != "meta"}:
                errors.append(f"{path.name}: size values changed from baseline")
            for key in CONTROL_KEYS:
                if meta.get(key) != old["meta"].get(key):
                    errors.append(f"{path.name}: reserved {key} changed from baseline")
        sample = meta.get("illustrationSize")
        if not isinstance(sample, str) or sample not in sizes:
            errors.append(f"{path.name}: illustrationSize must name an existing size")
        for view, key in VIEW_KEYS.items():
            expected = f"documentation/images/{path.stem}/{view}.png"
            if meta.get(key) != expected:
                errors.append(f"{path.name}: {key} must be {expected}")
                continue
            image = root / expected
            try:
                with image.open("rb") as stream:
                    header = stream.read(24)
                if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
                    raise ValueError("not a PNG image")
                width, height = struct.unpack(">II", header[16:24])
                if width == 0 or height == 0:
                    raise ValueError("empty PNG dimensions")
                images += 1
            except (OSError, ValueError) as error:
                errors.append(f"{path.name}/{view}: {error}")
    return {"types": len(paths), "parameter_descriptions": descriptions, "images": images, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--baseline", type=Path, help="optional pre-edit catalog snapshot for preservation checks")
    args = parser.parse_args()
    report = validate(args.root, args.baseline)
    print(json.dumps(report, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
