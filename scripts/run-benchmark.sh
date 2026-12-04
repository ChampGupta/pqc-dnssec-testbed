#!/bin/sh
set -eu

count="${1:-100}"
concurrency="${2:-1}"
name="${3:-www.pqc.test}"
run_id="$(date -u +%Y%m%dT%H%M%SZ)"
export RUN_ID="$run_id"

mkdir -p results
docker compose up -d --build authoritative resolver client
docker compose --profile capture up -d capture-client capture-resolver

cleanup() {
    docker compose --profile capture stop capture-client capture-resolver >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

capture_attempt=0
until docker compose --profile capture logs --no-color capture-client capture-resolver 2>&1 \
    | grep -q 'listening on lo'; do
    capture_attempt=$((capture_attempt + 1))
    if [ "$capture_attempt" -ge 50 ]; then
        echo "Packet capture did not become ready within 5 seconds" >&2
        docker compose --profile capture logs --no-color capture-client capture-resolver >&2
        exit 1
    fi
    sleep 0.1
done

docker compose exec -T client python3 /bench/benchmark.py \
    --server 127.0.0.1 \
    --port 15354 \
    --name "$name" \
    --count "$count" \
    --concurrency "$concurrency" \
    --transport udp \
    --tcp-fallback \
    --edns-size 1232 \
    --json "/results/$run_id.json" \
    --csv "/results/$run_id.csv"

sleep 1
cleanup
trap - EXIT INT TERM

docker compose exec -T client python3 /bench/analyze_capture.py \
    --pcap "/results/$run_id-client.pcap" \
    --output "/results/$run_id-client-packets.json"
docker compose exec -T client python3 /bench/analyze_capture.py \
    --pcap "/results/$run_id-resolver.pcap" \
    --output "/results/$run_id-resolver-packets.json"

for service in authoritative resolver client; do
    container_id="$(docker compose ps -q "$service")"
    if [ -n "$container_id" ]; then
        docker stats --no-stream \
            --format '{{.Name}},{{.CPUPerc}},{{.MemUsage}},{{.NetIO}}' \
            "$container_id"
    fi
done > "results/$run_id-resources.csv"

printf 'Run artifacts: results/%s-*\n' "$run_id"
