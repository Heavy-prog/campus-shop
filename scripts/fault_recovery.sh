#!/usr/bin/env bash
# Kill one orders pod and show that Kubernetes replaces it while the shop stays up.
source "$(dirname "$0")/lib.sh"
victim=$(kubectl -n shop get pods -l app=orders -o jsonpath='{.items[0].metadata.name}')
kubectl -n shop get pods -l app=orders
start_probe reports/fault-recovery.log
started=$(date +%s)
kubectl -n shop delete pod "$victim" --grace-period=0 --force
kubectl -n shop rollout status deployment/orders --timeout=180s
echo "Two ready pods again after $(( $(date +%s) - started )) seconds"
stop_probe
kubectl -n shop get pods -l app=orders
if kubectl -n shop get pod "$victim" >/dev/null 2>&1; then echo "$victim still exists"; exit 1; fi
curl -fsS "$APP_URL/orders" >/dev/null
