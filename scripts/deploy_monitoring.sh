#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
kubectl apply -f k8s/monitoring/00-namespace.yaml
if ! kubectl -n monitoring get secret grafana-admin >/dev/null 2>&1; then
    kubectl -n monitoring create secret generic grafana-admin --from-literal=password="$(openssl rand -hex 12)"
fi
kubectl -n monitoring create configmap prometheus-config --from-file=k8s/monitoring/prometheus \
    --dry-run=client -o yaml | kubectl apply -f -
kubectl -n monitoring create configmap grafana-provisioning --from-file=k8s/monitoring/grafana \
    --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f k8s/monitoring/
# Restart so that changed configuration is read.
kubectl -n monitoring rollout restart deployment/prometheus deployment/grafana
for name in kube-state-metrics prometheus grafana; do
    kubectl -n monitoring rollout status "deployment/$name" --timeout=300s
done
PROM="http://$(minikube ip):30090"
for attempt in $(seq 30); do
    jobs=$(curl -s "$PROM/api/v1/query" --data-urlencode 'query=count by (job) (up == 1)' | grep -o '"job":"[^"]*"' | sort -u | wc -l || true)
    [ "$jobs" -eq 3 ] && break
    sleep 5
done
echo "Prometheus jobs delivering data: $jobs of 3"
[ "$jobs" -eq 3 ]
echo "Grafana password: kubectl -n monitoring get secret grafana-admin -o jsonpath='{.data.password}' | base64 -d"
