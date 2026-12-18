#!/usr/bin/env bash
# Put the version of the last successful build back online, with monitoring.
# Run as the jenkins user after a cleanup or a server restart. Set TAG to choose another version.
set -euo pipefail
cd "$(dirname "$0")/.."
export REGISTRY=${REGISTRY:-adminsufi}
if [ -z "${TAG:-}" ]; then
    build=$(awk '$1 == "lastSuccessfulBuild" {print $2}' "$HOME/jobs/campus-shop/builds/permalinks")
    [ "${build:-0}" -gt 0 ] || { echo "No successful build yet"; exit 1; }
    TAG=v$build
fi
export TAG
echo "Putting $REGISTRY/shop-*:$TAG online"
CHECK_UPDATE=false bash scripts/deploy_app.sh
bash scripts/deploy_monitoring.sh
echo "ONLINE: $TAG"
