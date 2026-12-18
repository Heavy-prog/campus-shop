#!/usr/bin/env bash
# Deploy the images of this build. An existing deployment gets a rolling update.
if ! minikube status >/dev/null 2>&1; then
    minikube start --driver=docker --container-runtime=containerd --cpus=2 --memory=5g \
        --ports=30080:30080,30090:30090,30300:30300 --addons=metrics-server
fi
source "$(dirname "$0")/lib.sh"
: "${REGISTRY:?}" "${TAG:?}"
kubectl apply -f k8s/app/00-namespace.yaml
if ! kubectl -n shop get secret shop-db >/dev/null 2>&1; then
    kubectl -n shop create secret generic shop-db --from-literal=password="$(openssl rand -hex 16)"
fi
updating=false
# CHECK_UPDATE=false skips the availability check, for a shop that is down to begin with.
if [ "${CHECK_UPDATE:-true}" = true ] && kubectl -n shop get deployment frontend >/dev/null 2>&1; then
    updating=true
    echo "Rolling update from $(kubectl -n shop get deployment frontend -o jsonpath='{.spec.template.spec.containers[0].image}')"
    start_probe reports/rolling-update.log
fi
for file in k8s/app/*.yaml; do
    sed "s|__REGISTRY__|$REGISTRY|g; s|__TAG__|$TAG|g" "$file" | kubectl apply -f -
done
for name in postgres catalog orders frontend; do
    kubectl -n shop rollout status "deployment/$name" --timeout=300s
done
if $updating; then stop_probe; fi
# Routing to new pods can lag a few seconds behind their readiness.
for path in /healthz / /orders; do
    curl -fsS -o /dev/null --retry 10 --retry-all-errors --retry-delay 3 "$APP_URL$path"
done
curl -fsS "$APP_URL/healthz" | grep "\"$TAG\""
echo "Shop, catalog, orders and database answer"
# The autoscaler needs CPU readings before it can act.
for hpa in catalog frontend; do
    kubectl -n shop wait "hpa/$hpa" --for=condition=ScalingActive --timeout=180s
done
kubectl -n shop get deployments,pods,services,hpa,pvc
kubectl get pv shop-postgres-pv
