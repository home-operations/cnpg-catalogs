"""The e2e test's manifests, and its CI matrix."""

from graphlib import TopologicalSorter

from catalogs.catalog import catalog_name
from catalogs.models import Document, Extension, Target
from catalogs.sources import Sources


def manifests(sources: Sources, target: Target) -> Document:
    """A Cluster that runs one catalog image with all of its extensions, and a Database that
    creates them."""
    extensions = _required_first(sources.extensions_for(target))
    preload = [
        library for extension in extensions for library in extension.shared_preload_libraries
    ]
    cluster = {
        "apiVersion": "postgresql.cnpg.io/v1",
        "kind": "Cluster",
        "metadata": {"name": "e2e"},
        "spec": {
            "instances": 1,
            "imageCatalogRef": {
                "apiGroup": "postgresql.cnpg.io",
                "kind": "ClusterImageCatalog",
                "name": catalog_name(target.os),
                "major": target.major,
            },
            "storage": {"size": "1Gi"},
            "postgresql": {
                "shared_preload_libraries": list(dict.fromkeys(preload)),
                "extensions": [{"name": extension.name} for extension in extensions],
            },
        },
    }
    database = {
        "apiVersion": "postgresql.cnpg.io/v1",
        "kind": "Database",
        "metadata": {"name": "e2e"},
        "spec": {
            "name": "app",
            "owner": "app",
            "cluster": {"name": "e2e"},
            "extensions": [{"name": extension.sql_name} for extension in extensions],
        },
    }
    return {"apiVersion": "v1", "kind": "List", "items": [cluster, database]}


def _required_first(extensions: list[Extension]) -> list[Extension]:
    """Order extensions so that each comes after the extensions it requires; ties go by name.

    CloudNativePG creates a Database's extensions in this order, without CASCADE.
    """
    by_name = {extension.name: extension for extension in extensions}
    sorter = TopologicalSorter({name: e.required_extensions for name, e in by_name.items()})
    sorter.prepare()
    ordered = []
    while sorter.is_active():
        ready = sorted(sorter.get_ready())
        ordered += [by_name[name] for name in ready]
        sorter.done(*ready)
    return ordered


def matrix(sources: Sources) -> list[Document]:
    """Every catalog image, as a GitHub Actions matrix."""
    return [{"os": target.os, "major": target.major} for target in sources.postgresql.targets()]
