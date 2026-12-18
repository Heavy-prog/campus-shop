#!/usr/bin/env bash
# Run Locust three times: normal load, high load without scaling, high load with scaling.
source "$(dirname "$0")/lib.sh"
OUT=$PWD/reports/load; mkdir -p "$OUT"
NORMAL=${NORMAL_USERS:-10}; HIGH=${HIGH_USERS:-100}; DURATION=${DURATION:-180s}

set_max() { for hpa in catalog frontend; do
    kubectl -n shop patch hpa "$hpa" -p "{\"spec\":{\"maxReplicas\":$1}}"; done; }
single_replicas() { for attempt in $(seq 60); do
    [ "$(kubectl -n shop get deployment catalog frontend -o jsonpath='{.items[*].status.replicas}')" = "1 1" ] && return
    sleep 5; done; echo "replicas did not return to 1"; return 1; }
run() { # name users
    echo "== $1: $2 users for $DURATION =="
    ( while true; do echo "$(date +%T) $(kubectl -n shop get hpa --no-headers | tr -s ' ' | tr '\n' ';')"; sleep 10; done > "$OUT/$1-replicas.log" ) &
    local sampler=$!
    # Locust exits with 1 when requests fail; overload is expected, so keep going.
    docker run --rm --network host --user "$(id -u)" -e HOME=/tmp -v "$PWD/tests/load:/load:ro" -v "$OUT:/out" \
        locustio/locust:2.32.2 -f /load/locustfile.py --headless -u "$2" -r 5 -t "$DURATION" \
        --host "$APP_URL" --csv "/out/$1" --html "/out/$1.html" --only-summary || true
    kill $sampler 2>/dev/null || true; wait $sampler 2>/dev/null || true
}
trap 'set_max 5' EXIT
set_max 1; single_replicas
run normal "$NORMAL"
run high-one-replica "$HIGH"
# Let the CPU readings fall, so that scaling starts from an idle shop.
sleep 90
set_max 5
run high-autoscaled "$HIGH"
echo "Replicas during the autoscaled run:"; cat "$OUT/high-autoscaled-replicas.log"
python3 - "$OUT" <<'PY' | tee "$OUT/summary.txt"
import csv, sys
print(f"{'run':<18}{'req/s':>8}{'median ms':>11}{'p95 ms':>8}{'failed %':>10}")
for run in ("normal", "high-one-replica", "high-autoscaled"):
    with open(f"{sys.argv[1]}/{run}_stats.csv") as f:
        total = [r for r in csv.DictReader(f) if r["Name"] == "Aggregated"][0]
    failed = 100 * int(total["Failure Count"]) / max(1, int(total["Request Count"]))
    print(f"{run:<18}{float(total['Requests/s']):>8.1f}{total['50%']:>11}{total['95%']:>8}{failed:>10.2f}")
PY
