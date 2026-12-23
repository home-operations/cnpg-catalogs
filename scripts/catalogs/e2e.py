"""The e2e test's manifests and SQL, and its CI matrix."""

from graphlib import TopologicalSorter

from catalogs.catalog import catalog_name
from catalogs.models import Document, Extension, Target
from catalogs.sources import Sources


def clusters(sources: Sources, target: Target) -> dict[str, list[Extension]]:
    """The e2e test's Clusters by name, each with its extensions, required ones first.

    Extensions share one Cluster, so that the test also shows they work together. An extension
    that asks for its own Cluster gets one, with the extensions it requires.
    """
    extensions = sources.extensions_for(target)
    clusters = {"e2e": [extension for extension in extensions if not extension.e2e.own_cluster]}
    for extension in extensions:
        if extension.e2e.own_cluster:
            clusters[f"e2e-{extension.name}"] = _with_required(sources, extension)
    return {name: _required_first(members) for name, members in clusters.items()}


def manifests(sources: Sources, target: Target) -> Document:
    """Each Cluster, and a Database that creates its extensions."""
    items = []
    for name, extensions in clusters(sources, target).items():
        items += [_cluster(name, target, extensions), _database(name, extensions)]
    return {"apiVersion": "v1", "kind": "List", "items": items}


def sql(extensions: list[Extension]) -> str:
    """One Cluster's psql script: each extension's SQL, after an echo of the extension's name."""
    return "".join(
        f"\\echo {extension.name}\n{extension.e2e.sql.rstrip()}\n"
        for extension in extensions
        if extension.e2e.sql
    )


def _cluster(name: str, target: Target, extensions: list[Extension]) -> Document:
    preload = [
        library for extension in extensions for library in extension.shared_preload_libraries
    ]
    return {
        "apiVersion": "postgresql.cnpg.io/v1",
        "kind": "Cluster",
        "metadata": {"name": name},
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
                "parameters": {
                    parameter: value
                    for extension in extensions
                    for parameter, value in extension.postgresql_parameters.items()
                },
                "shared_preload_libraries": list(dict.fromkeys(preload)),
                "extensions": [{"name": extension.name} for extension in extensions],
            },
        },
    }


def _database(name: str, extensions: list[Extension]) -> Document:
    return {
        "apiVersion": "postgresql.cnpg.io/v1",
        "kind": "Database",
        "metadata": {"name": name},
        "spec": {
            "name": "app",
            "owner": "app",
            "cluster": {"name": name},
            "extensions": [
                {"name": extension.sql_name}
                for extension in extensions
                if extension.create_extension
            ],
        },
    }


def _with_required(sources: Sources, extension: Extension) -> list[Extension]:
    """The extension, and every extension it requires, directly or not."""
    found: dict[str, Extension] = {}
    pending = [extension]
    while pending:
        current = pending.pop()
        if current.name not in found:
            found[current.name] = current
            pending += [sources.extensions[name] for name in current.required_extensions]
    return list(found.values())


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


ARCHITECTURES = ["amd64", "arm64"]


def matrix(sources: Sources) -> list[Document]:
    """Every catalog image on every architecture, as a GitHub Actions matrix."""
    return [
        {"os": target.os, "major": target.major, "arch": arch}
        for target in sources.postgresql.targets()
        for arch in ARCHITECTURES
    ]
