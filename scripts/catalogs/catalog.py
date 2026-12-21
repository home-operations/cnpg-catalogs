"""The catalogs: one per OS, with an image for each PostgreSQL major and its extensions."""

from catalogs.models import Document, Target
from catalogs.sources import Sources

KUSTOMIZATION: Document = {
    "apiVersion": "kustomize.config.k8s.io/v1beta1",
    "kind": "Kustomization",
    "resources": ["catalog.yaml"],
}


def catalog_name(os: str) -> str:
    return f"home-operations-minimal-{os}"


def catalog(sources: Sources, os: str) -> Document:
    return {
        "apiVersion": "postgresql.cnpg.io/v1",
        "kind": "ClusterImageCatalog",
        "metadata": {
            "name": catalog_name(os),
            "labels": {
                "images.cnpg.io/family": "postgresql",
                "images.cnpg.io/type": "minimal",
                "images.cnpg.io/os": os,
                "images.cnpg.io/publisher": "home-operations.com",
            },
        },
        "spec": {"images": [_catalog_image(sources, target) for target in sources.targets(os)]},
    }


def _catalog_image(sources: Sources, target: Target) -> Document:
    image: Document = {
        "major": target.major,
        "image": sources.postgresql.image_for(target).image,
    }
    if extensions := sources.extensions_for(target):
        image["extensions"] = [extension.catalog_entry(target) for extension in extensions]
    return image
