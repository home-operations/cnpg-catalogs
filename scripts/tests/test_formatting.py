from catalogs.formatting import dump_json, dump_yaml


def test_dump_json() -> None:
    assert dump_json({"required": ["a", "b"], "nested": {"empty": {}}, "none": []}) == (
        '{\n  "required": ["a", "b"],\n  "nested": {\n    "empty": {}\n  },\n  "none": []\n}\n'
    )


def test_dump_yaml() -> None:
    assert dump_yaml({"images": [{"major": 18, "os": ["trixie"]}]}) == (
        "images:\n  - major: 18\n    os:\n      - trixie\n"
    )
