#!/usr/bin/env bash
#MISE description="Fail if any image in the catalogs is not pinned by digest"
set -euo pipefail

unpinned=$(yq --no-doc '
    .. | select(tag == "!!str" and (key == "image" or key == "reference"))
    | select(test("@sha256:[a-f0-9]{64}$") | not)
    | filename + ": " + .
' catalogs/*/catalog.yaml)

if [[ -n $unpinned ]]; then
    echo "Images must be pinned by digest:" >&2
    echo "$unpinned" >&2
    exit 1
fi
