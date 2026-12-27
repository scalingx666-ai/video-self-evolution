#!/usr/bin/env python3
"""Check that schemas are valid JSON Schema documents and examples match their required keys.

If `jsonschema` is installed (dev extra) the examples are also validated against the schemas.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = [
    ("content_genome.schema.json", "content_genome.example.json"),
    ("prediction_run.schema.json", "prediction_run.example.json"),
]


def main() -> int:
    try:
        import jsonschema  # type: ignore
    except Exception:
        jsonschema = None

    schemas = sorted((ROOT / "schemas").glob("*.schema.json"))
    if not schemas:
        print("no schemas found")
        return 1
    for path in schemas:
        doc = json.loads(path.read_text())
        for key in ("$schema", "title", "type", "properties"):
            if key not in doc:
                print(f"{path.name}: missing {key}")
                return 1

    for schema_name, example_name in PAIRS:
        schema = json.loads((ROOT / "schemas" / schema_name).read_text())
        example = json.loads((ROOT / "examples" / example_name).read_text())
        missing = [k for k in schema.get("required", []) if k not in example]
        if missing:
            print(f"{example_name}: missing required keys {missing}")
            return 1
        if jsonschema is not None:
            jsonschema.validate(example, schema)
        print(f"ok  {example_name} <-> {schema_name}")
    print(f"checked {len(schemas)} schemas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
