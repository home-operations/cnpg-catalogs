#!/usr/bin/env bash
#MISE description="Push and sign every catalog, then tag them all <repository>/<catalog>:latest"
#USAGE arg "<repository>" help="For example ghcr.io/home-operations/cnpg-catalogs"
set -euo pipefail

repository=$1
revision="$(git branch --show-current)@$(git rev-parse --show-object-format):$(git rev-parse HEAD)"
archives=$(mktemp -d)
trap 'rm -rf "$archives"' EXIT

references=()
for directory in catalogs/*/; do
    catalog=$(basename "$directory")
    tar --create --gzip --file "$archives/$catalog.tar.gz" --directory "$directory" .
    # Without a tag, oras pushes the manifest by digest only. It rejects absolute paths, and names
    # the layer after the path it's given.
    reference=$(
        cd "$archives"
        oras push "$repository/$catalog" \
            --annotation org.opencontainers.image.source=https://github.com/home-operations/cnpg-catalogs \
            --annotation "org.opencontainers.image.revision=$revision" \
            --format go-template='{{.reference}}' \
            "$catalog.tar.gz:application/vnd.oci.image.layer.v1.tar+gzip"
    )
    references+=("$reference")
done

for reference in "${references[@]}"; do
    cosign sign --yes "$reference"
done

# latest only moves once every catalog is signed, so a failure leaves all of them on their last
# signed version.
for reference in "${references[@]}"; do
    oras tag "$reference" latest
done
