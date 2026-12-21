#!/usr/bin/env bash
#MISE description="Run one catalog image, with all of its extensions, on a throwaway kind cluster"
#USAGE arg "<os>"
#USAGE arg "<major>"
set -euo pipefail

os=$1
major=$2
# renovate: datasource=github-releases depName=cloudnative-pg/cloudnative-pg
cnpg_version=v1.31.0

cluster="cnpg-catalogs-e2e-$os-$major"
# kind and kubectl stay out of the user's own kubeconfig and current context.
KUBECONFIG=$(mktemp)
export KUBECONFIG

kube() {
    kubectl --context "kind-$cluster" "$@"
}

diagnose() {
    kube get clusters,databases,pods --output wide
    kube get clusters,databases --output yaml
    kube get events --sort-by .lastTimestamp
    kube logs --selector cnpg.io/cluster=e2e --all-containers --tail 200
    kube --namespace cnpg-system logs deployment/cnpg-controller-manager --tail 200
}

finish() {
    local status=$?
    set +e
    if ((status != 0)); then
        diagnose
    fi
    kind delete cluster --name "$cluster"
    rm -f "$KUBECONFIG"
    exit "$status"
}
trap finish EXIT

kind create cluster --name "$cluster" --config .mise/kind.yaml

kube apply --server-side --filename "https://github.com/cloudnative-pg/cloudnative-pg/releases/download/$cnpg_version/cnpg-${cnpg_version#v}.yaml"
kube --namespace cnpg-system rollout status deployment/cnpg-controller-manager --timeout 5m

kube apply --kustomize "catalogs/minimal-$os"
CATALOG="catalogs/minimal-$os/catalog.yaml" MAJOR="$major" yq --null-input --from-file .mise/templates/e2e.yq | kube apply --filename -

kube wait cluster/e2e --for condition=Ready --timeout 10m
kube wait database/e2e --for jsonpath='{.status.applied}'=true --timeout 5m
