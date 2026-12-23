# cnpg-catalogs

CloudNativePG [image catalogs](https://cloudnative-pg.io/docs/current/image_catalog/) with a broad range of PostgreSQL extensions.

Compared with CloudNativePG's own [catalogs with extensions](https://github.com/cloudnative-pg/artifacts/tree/main/image-catalogs-extensions), these catalogs:

- add extensions from outside CloudNativePG, such as vchord from Pigsty
- come as signed OCI artifacts, so Flux can check the signature on every pull
- have their own names, so you can install both side by side

## Catalogs

| Catalog                            | Debian   | OCI artifact                                             |
| ---------------------------------- | -------- | -------------------------------------------------------- |
| `home-operations-minimal-trixie`   | trixie   | `ghcr.io/home-operations/cnpg-catalogs/minimal-trixie`   |
| `home-operations-minimal-bookworm` | bookworm | `ghcr.io/home-operations/cnpg-catalogs/minimal-bookworm` |

## Requirements

- CloudNativePG 1.29.0 or later.
- For extensions, Kubernetes with image volumes. Kubernetes enables them by default from 1.35.

## Use with Flux

This example installs the trixie catalog and checks its signature on every pull. Signature checks need Flux 2.8 or later.

```yaml
---
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata:
  name: cnpg-catalog
  namespace: flux-system
spec:
  interval: 1h
  url: oci://ghcr.io/home-operations/cnpg-catalogs/minimal-trixie
  ref:
    tag: latest
  verify:
    provider: cosign
    matchOIDCIdentity:
      - issuer: ^https://token\.actions\.githubusercontent\.com$
        subject: ^https://github\.com/home-operations/cnpg-catalogs/\.github/workflows/release\.yaml@refs/heads/main$
---
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata:
  name: cnpg-catalog
  namespace: flux-system
spec:
  interval: 1h
  sourceRef:
    kind: OCIRepository
    name: cnpg-catalog
  prune: true
```

## Use a catalog in a Cluster

This `Cluster` runs PostgreSQL 18 from the trixie catalog, with pgvector.

```yaml
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata:
  name: app
spec:
  instances: 1
  imageCatalogRef:
    apiGroup: postgresql.cnpg.io
    kind: ClusterImageCatalog
    name: home-operations-minimal-trixie
    major: 18
  postgresql:
    extensions:
      - name: pgvector
  storage:
    size: 1Gi
```

Some extensions need more settings in the `Cluster`, such as `shared_preload_libraries`. The file for each extension in `extensions/` lists them.
