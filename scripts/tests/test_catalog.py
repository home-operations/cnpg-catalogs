from pathlib import Path

from catalogs.catalog import catalog
from tests.helpers import image, sources


def test_catalog(tmp_path: Path) -> None:
    loaded = sources(
        tmp_path,
        [image(17, "trixie"), image(18, "trixie", "bookworm")],
        {
            "postgis": {
                "ld_library_path": ["system"],
                "env": [{"name": "GDAL_DATA", "value": "${image_root}/share/gdal"}],
                "images": [image(18, "trixie", name="postgis")],
            },
            "pgvector": {"sql_name": "vector", "images": [image(18, "trixie", name="pgvector")]},
        },
    )
    trixie = catalog(loaded, "trixie")
    assert trixie["metadata"]["name"] == "home-operations-minimal-trixie"
    assert trixie["spec"]["images"] == [
        {"major": 17, "image": image(17)["image"]},
        {
            "major": 18,
            "image": image(18)["image"],
            "extensions": [
                {"name": "pgvector", "image": {"reference": image(18, name="pgvector")["image"]}},
                {
                    "name": "postgis",
                    "image": {"reference": image(18, name="postgis")["image"]},
                    "ld_library_path": ["system"],
                    "env": [{"name": "GDAL_DATA", "value": "${image_root}/share/gdal"}],
                },
            ],
        },
    ]
    assert catalog(loaded, "bookworm")["spec"]["images"] == [
        {"major": 18, "image": image(18)["image"]}
    ]
