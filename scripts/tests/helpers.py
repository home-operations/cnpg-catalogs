from pathlib import Path
from typing import Any

import yaml

from catalogs.sources import Sources, load_sources


def image(major: int, *oses: str, name: str = "postgresql") -> dict[str, Any]:
    return {
        "major": major,
        "os": list(oses),
        "image": f"example.com/{name}:{major}@sha256:{'0' * 64}",
    }


def write_sources(root: Path, base: list[dict[str, Any]], extensions: dict[str, Any]) -> Path:
    (root / "postgresql.yaml").write_text(yaml.safe_dump({"images": base}))
    (root / "extensions").mkdir()
    for name, extension in extensions.items():
        (root / "extensions" / f"{name}.yaml").write_text(yaml.safe_dump(extension))
    return root


def sources(root: Path, base: list[dict[str, Any]], extensions: dict[str, Any]) -> Sources:
    return load_sources(write_sources(root, base, extensions))
