#!/usr/bin/env bash
#MISE description="Validate the sources against their schemas and the catalogs against the CloudNativePG CRD"
set -euo pipefail

# yayamlls exits 0 when a schema fails to load, but files that validate produce no output.
if ! diagnostics=$(yayamlls validate postgresql.yaml extensions/ catalogs/) || [[ -n $diagnostics ]]; then
    echo "$diagnostics" >&2
    exit 1
fi
