from pathlib import Path

from catalogs import e2e
from catalogs.models import Target
from catalogs.sources import Sources
from tests.helpers import image, sources


def _sources(root: Path) -> Sources:
    return sources(
        root,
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
            "wal2json": {
                "postgresql_parameters": {"output_plugin_libraries": "wal2json"},
                "create_extension": False,
                "e2e": {"sql": "SELECT 1;\nSELECT 2;\n"},
                "images": [image(18, "trixie")],
            },
            "crash": {
                "shared_preload_libraries": ["crash"],
                "create_extension": False,
                "e2e": {"own_cluster": True},
                "images": [image(18, "trixie")],
            },
            "routing-crash": {
                "required_extensions": ["pgrouting"],
                "e2e": {"own_cluster": True, "sql": "SELECT 3"},
                "images": [image(18, "trixie")],
            },
        },
    )


def test_manifests(tmp_path: Path) -> None:
    items = e2e.manifests(_sources(tmp_path), Target(18, "trixie"))["items"]
    clusters = {
        item["metadata"]["name"]: item["spec"] for item in items if item["kind"] == "Cluster"
    }
    databases = {
        item["metadata"]["name"]: item["spec"] for item in items if item["kind"] == "Database"
    }
    assert clusters["e2e"]["imageCatalogRef"]["name"] == "home-operations-minimal-trixie"
    assert {name: cluster["postgresql"] for name, cluster in clusters.items()} == {
        "e2e": {
            "parameters": {"output_plugin_libraries": "wal2json"},
            "shared_preload_libraries": ["pg_ivm", "shared"],
            "extensions": [
                {"name": "pg-ivm"},
                {"name": "pgaudit"},
                {"name": "postgis"},
                {"name": "wal2json"},
                {"name": "pgrouting"},
            ],
        },
        "e2e-crash": {
            "parameters": {},
            "shared_preload_libraries": ["crash"],
            "extensions": [{"name": "crash"}],
        },
        "e2e-routing-crash": {
            "parameters": {},
            "shared_preload_libraries": [],
            "extensions": [{"name": "postgis"}, {"name": "pgrouting"}, {"name": "routing-crash"}],
        },
    }
    assert {name: database["extensions"] for name, database in databases.items()} == {
        "e2e": [
            {"name": "pg_ivm"},
            {"name": "pgaudit"},
            {"name": "postgis"},
            {"name": "pgrouting"},
        ],
        "e2e-crash": [],
        "e2e-routing-crash": [
            {"name": "postgis"},
            {"name": "pgrouting"},
            {"name": "routing-crash"},
        ],
    }
    assert {name: database["cluster"]["name"] for name, database in databases.items()} == {
        name: name for name in clusters
    }


def test_sql(tmp_path: Path) -> None:
    clusters = e2e.clusters(_sources(tmp_path), Target(18, "trixie"))
    assert {name: e2e.sql(extensions) for name, extensions in clusters.items()} == {
        "e2e": "\\echo wal2json\nSELECT 1;\nSELECT 2;\n",
        "e2e-crash": "",
        "e2e-routing-crash": "\\echo routing-crash\nSELECT 3\n",
    }


def test_matrix(tmp_path: Path) -> None:
    loaded = sources(tmp_path, [image(17, "trixie"), image(18, "trixie", "bookworm")], {})
    assert e2e.matrix(loaded) == [
        {"os": "trixie", "major": 17, "arch": "amd64"},
        {"os": "trixie", "major": 17, "arch": "arm64"},
        {"os": "trixie", "major": 18, "arch": "amd64"},
        {"os": "trixie", "major": 18, "arch": "arm64"},
        {"os": "bookworm", "major": 18, "arch": "amd64"},
        {"os": "bookworm", "major": 18, "arch": "arm64"},
    ]
