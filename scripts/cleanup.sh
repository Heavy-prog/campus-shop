#!/usr/bin/env bash
# Remove the application, the monitoring and the images that the builds created.
source "$(dirname "$0")/lib.sh"
kubectl delete namespace shop monitoring --ignore-not-found --timeout=180s
kubectl delete pv shop-postgres-pv --ignore-not-found
kubectl delete clusterrole,clusterrolebinding shop-prometheus shop-kube-state-metrics --ignore-not-found
# The volume is retained by design, so its files go separately.
minikube ssh -- sudo rm -rf /data/shop-postgres
containers=$(docker ps -aq --filter label=project=campus-shop)
[ -z "$containers" ] || docker rm -f $containers
images=$(docker images -q --filter label=project=campus-shop | sort -u)
[ -z "$images" ] || docker rmi -f $images
docker rmi -f shop-functional-tests 2>/dev/null || true
echo "Cleanup finished"; kubectl get namespaces; docker images
