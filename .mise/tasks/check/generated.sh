#!/usr/bin/env bash
#MISE description="Fail if the committed catalogs are stale"
set -euo pipefail

fresh=$(mktemp -d)
trap 'rm -rf "$fresh"' EXIT

.mise/tasks/generate.sh "$fresh"
if ! diff -ru catalogs "$fresh"; then
    echo "catalogs/ is stale: run \`mise run generate\`" >&2
    exit 1
fi
