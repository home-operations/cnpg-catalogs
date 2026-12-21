"""YAML and JSON formatted the way oxfmt formats them, so that generated files pass lint."""

import json
from typing import Any

import yaml


class _Dumper(yaml.SafeDumper):
    def increase_indent(self, flow: bool = False, indentless: bool = False) -> None:
        return super().increase_indent(flow, False)


def dump_yaml(document: Any) -> str:
    return yaml.dump(document, Dumper=_Dumper, sort_keys=False)


def dump_json(document: Any) -> str:
    return _json(document, indent="") + "\n"


def _json(value: Any, indent: str) -> str:
    """Puts each member of an object on its own line, and anything else on one line."""
    if not isinstance(value, dict) or not value:
        return json.dumps(value, ensure_ascii=False)
    inner = indent + "  "
    members = [f"{inner}{json.dumps(key)}: {_json(member, inner)}" for key, member in value.items()]
    return "{\n" + ",\n".join(members) + "\n" + indent + "}"
