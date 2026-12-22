from pathlib import Path

import pytest

from catalogs.sources import SourceError, load_sources
from tests.helpers import image, sources, write_sources


def errors(root: Path) -> list[str]:
    with pytest.raises(SourceError) as e:
        load_sources(root)
    return str(e.value).splitlines()


def test_sql_name_defaults_to_the_filename(tmp_path: Path) -> None:
    extensions = sources(
        tmp_path,
        [image(18, "trixie")],
        {
            "pgaudit": {"images": [image(18, "trixie")]},
            "pgvector": {"sql_name": "vector", "images": [image(18, "trixie")]},
        },
    ).extensions
    assert extensions["pgaudit"].sql_name == "pgaudit"
    assert extensions["pgvector"].sql_name == "vector"


def test_field_errors(tmp_path: Path) -> None:
    root = write_sources(
        tmp_path,
        [{"major": 18, "os": ["trixie", "trixie"], "image": "example.com/postgresql:18"}],
        {
            "pgaudit": {
                "sql_name": "",
                "shared_preload_libraries": [],
                "e2e": {"sql": ""},
                "images": [],
            }
        },
    )
    assert errors(root) == [
        "postgresql.yaml: images.0.os: Value error, lists trixie more than once",
        (
            "postgresql.yaml: images.0.image: String should match pattern "
            "'^[^\\s:@]+:[^\\s@]+@sha256:[a-f0-9]{64}$'"
        ),
        "extensions/pgaudit.yaml: sql_name: String should have at least 1 character",
        (
            "extensions/pgaudit.yaml: shared_preload_libraries: "
            "List should have at least 1 item after validation, not 0"
        ),
        "extensions/pgaudit.yaml: e2e.sql: String should have at least 1 character",
    ]


def test_errors_across_files(tmp_path: Path) -> None:
    root = write_sources(
        tmp_path,
        [image(18, "trixie", "bookworm"), image(18, "trixie")],
        {
            "pgrouting": {
                "required_extensions": ["postgis", "postgsi"],
                "images": [image(18, "trixie", "bookworm"), image(19, "trixie")],
            },
            "postgis": {"images": [image(18, "trixie")]},
        },
    )
    assert errors(root) == [
        "postgresql.yaml: PostgreSQL 18 on trixie is listed more than once",
        "extensions/pgrouting.yaml: PostgreSQL 19 on trixie has no base image in postgresql.yaml",
        "extensions/pgrouting.yaml: PostgreSQL 18 on bookworm needs postgis, which has no image for it",
        "extensions/pgrouting.yaml: PostgreSQL 19 on trixie needs postgis, which has no image for it",
        "extensions/pgrouting.yaml: requires postgsi, which isn't in extensions/",
    ]


def test_required_extensions_cycle(tmp_path: Path) -> None:
    root = write_sources(
        tmp_path,
        [image(18, "trixie")],
        {
            "a": {"required_extensions": ["b"], "images": [image(18, "trixie")]},
            "b": {"required_extensions": ["a"], "images": [image(18, "trixie")]},
        },
    )
    assert errors(root) == ["extensions/: required_extensions form a cycle: a -> b -> a"]
