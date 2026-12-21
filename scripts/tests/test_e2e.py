from pathlib import Path

from catalogs import e2e
from catalogs.models import Target
from tests.helpers import image, sources


def test_manifests(tmp_path: Path) -> None:
    loaded = sources(
        tmp_path,
        [image(18, "trixie", "bookworm")],
        {
            "pgaudit": {"shared_preload_libraries": ["shared"], "images": [image(18, "trixie")]},
            "pg-ivm": {
                "sql_name": "pg_ivm",
                "shared_preload_libraries": ["pg_ivm", "shared"],
                "images": [image(18, "trixie")],
            },
            "pgrouting": {"required_extensions": ["postgis"], "images": [image(18, "trixie")]},
            "postgis": {"images": [image(18, "trixie")]},
            "timescaledb-oss": {"images": [image(18, "bookworm")]},
        },
    )
    cluster, database = e2e.manifests(loaded, Target(18, "trixie"))["items"]
    assert cluster["spec"]["imageCatalogRef"]["name"] == "home-operations-minimal-trixie"
    assert cluster["spec"]["postgresql"] == {
        "shared_preload_libraries": ["pg_ivm", "shared"],
        "extensions": [
            {"name": "pg-ivm"},
            {"name": "pgaudit"},
            {"name": "postgis"},
            {"name": "pgrouting"},
        ],
    }
    assert database["spec"]["extensions"] == [
        {"name": "pg_ivm"},
        {"name": "pgaudit"},
        {"name": "postgis"},
        {"name": "pgrouting"},
    ]


def test_matrix(tmp_path: Path) -> None:
    loaded = sources(tmp_path, [image(17, "trixie"), image(18, "trixie", "bookworm")], {})
    assert e2e.matrix(loaded) == [
        {"os": "trixie", "major": 17},
        {"os": "trixie", "major": 18},
        {"os": "bookworm", "major": 18},
    ]
