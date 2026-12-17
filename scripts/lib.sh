# Shared by the pipeline scripts.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
APP_URL="http://$(minikube ip 2>/dev/null || true):30080"

# start_probe LOG [PATH]: request the page twice a second and log each HTTP status.
start_probe() {
    local path=${2:-/}
    PROBE_LOG=$1; mkdir -p "$(dirname "$PROBE_LOG")"; : > "$PROBE_LOG"
    while true; do
        curl -s -o /dev/null -m 5 -w '%{http_code}\n' "$APP_URL$path" >> "$PROBE_LOG" || true
        sleep 0.5
    done &
    PROBE_PID=$!
    trap 'kill $PROBE_PID 2>/dev/null || true' EXIT
}
# Print the result; fail when any request failed.
stop_probe() {
    kill "$PROBE_PID" 2>/dev/null || true; wait "$PROBE_PID" 2>/dev/null || true; trap - EXIT
    local total failed
    total=$(wc -l < "$PROBE_LOG"); failed=$(grep -vc '^200$' "$PROBE_LOG" || true)
    echo "Availability: $((total - failed)) of $total requests returned 200"
    [ "$total" -gt 0 ] && [ "$failed" -eq 0 ]
}
