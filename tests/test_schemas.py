import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_schema_files_have_required_keys():
    files = sorted((ROOT / "schemas").glob("*.schema.json"))
    assert len(files) == 5
    for path in files:
        doc = json.loads(path.read_text())
        assert doc["$schema"].startswith("https://json-schema.org/")
        assert doc["title"]
        assert doc["type"] == "object"
        assert "properties" in doc


def test_examples_have_required_keys():
    pairs = [
        ("content_genome.schema.json", "content_genome.example.json"),
        ("prediction_run.schema.json", "prediction_run.example.json"),
    ]
    for schema_name, example_name in pairs:
        schema = json.loads((ROOT / "schemas" / schema_name).read_text())
        example = json.loads((ROOT / "examples" / example_name).read_text())
        for key in schema["required"]:
            assert key in example, (example_name, key)
