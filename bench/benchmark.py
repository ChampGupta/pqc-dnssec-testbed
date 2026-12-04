#!/usr/bin/env python3
"""Small dependency-free DNS benchmark client for reproducible test runs."""

import argparse
import concurrent.futures
import csv
import json
import socket
import statistics
import struct
import threading
import time
from pathlib import Path


TYPE_CODES = {"A": 1, "AAAA": 28, "TXT": 16, "DNSKEY": 48, "SOA": 6}


def encode_name(name):
    labels = name.rstrip(".").split(".")
    encoded = b"".join(bytes((len(label.encode("ascii")),)) + label.encode("ascii") for label in labels)
    return encoded + b"\0"


def make_query(name, query_type, ident, edns_size):
    question = encode_name(name) + struct.pack("!HH", TYPE_CODES[query_type], 1)
    additional = b""
    additional_count = 0
    if edns_size:
        additional = b"\0" + struct.pack("!HHIH", 41, edns_size, 0, 0)
        additional_count = 1
    header = struct.pack("!HHHHHH", ident, 0x0100, 1, 0, 0, additional_count)
    return header + question + additional


def receive_tcp(sock):
    length_data = receive_exact(sock, 2)
    message_length = struct.unpack("!H", length_data)[0]
    return receive_exact(sock, message_length)


def receive_exact(sock, length):
    chunks = []
    remaining = length
    while remaining:
        chunk = sock.recv(remaining)
        if not chunk:
            raise OSError("TCP connection closed before the full DNS message arrived")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def parse_flags(message):
    if len(message) < 12:
        raise ValueError("DNS reply is shorter than its 12-byte header")
    return struct.unpack("!H", message[2:4])[0]


def one_query(args, index):
    ident = (index + 1) & 0xFFFF
    query = make_query(args.name, args.type, ident, args.edns_size)
    start = time.perf_counter_ns()
    udp_bytes_out = len(query)
    udp_bytes_in = 0
    tcp_bytes_out = 0
    tcp_bytes_in = 0
    transport = "udp"
    error = ""
    rcode = ""
    truncated = False
    fallback = False

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.settimeout(args.timeout)
            udp.sendto(query, (args.server, args.port))
            response, _ = udp.recvfrom(65535)
        udp_bytes_in = len(response)
        flags = parse_flags(response)
        truncated = bool(flags & 0x0200)
        rcode = str(flags & 0x000F)

        if args.transport == "tcp" or (args.transport == "udp" and truncated and args.tcp_fallback):
            fallback = args.transport == "udp" and truncated
            transport = "tcp"
            tcp_query = make_query(args.name, args.type, ident, args.edns_size)
            with socket.create_connection((args.server, args.port), timeout=args.timeout) as tcp:
                tcp.settimeout(args.timeout)
                framed_query = struct.pack("!H", len(tcp_query)) + tcp_query
                tcp.sendall(framed_query)
                tcp_response = receive_tcp(tcp)
            tcp_bytes_out = len(framed_query)
            tcp_bytes_in = len(tcp_response) + 2
            rcode = str(parse_flags(tcp_response) & 0x000F)
    except (OSError, ValueError) as exc:
        error = str(exc)

    elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
    request_count = 1 + int(transport == "tcp")
    response_count = int(not error) + int(transport == "tcp" and not error)
    row = {
        "index": index,
        "elapsed_ms": elapsed_ms,
        "initial_transport": args.transport,
        "final_transport": transport,
        "udp_truncated": truncated,
        "tcp_fallback": fallback,
        "rcode": rcode,
        "error": error,
        "dns_requests": request_count,
        "dns_responses": response_count,
        "udp_dns_bytes_out": udp_bytes_out,
        "udp_dns_bytes_in": udp_bytes_in,
        "tcp_dns_bytes_out": tcp_bytes_out,
        "tcp_dns_bytes_in": tcp_bytes_in,
    }
    return row


def run_worker(args, indexes):
    return [one_query(args, index) for index in indexes]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", default="resolver")
    parser.add_argument("--port", type=int, default=15354)
    parser.add_argument("--name", default="www.pqc.test")
    parser.add_argument("--type", choices=sorted(TYPE_CODES), default="A")
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--transport", choices=("udp", "tcp"), default="udp")
    parser.add_argument("--tcp-fallback", action="store_true")
    parser.add_argument("--edns-size", type=int, default=1232)
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--json", required=True, help="path for JSON run summary and query samples")
    parser.add_argument("--csv", required=True, help="path for per-query CSV")
    args = parser.parse_args()
    if args.count < 1 or args.concurrency < 1:
        parser.error("--count and --concurrency must be positive")
    if args.edns_size < 512 or args.edns_size > 65535:
        parser.error("--edns-size must be between 512 and 65535")

    buckets = [[] for _ in range(min(args.concurrency, args.count))]
    for index in range(args.count):
        buckets[index % len(buckets)].append(index)

    start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(buckets)) as pool:
        batches = list(pool.map(lambda indexes: run_worker(args, indexes), buckets))
    duration_s = time.perf_counter() - start
    rows = sorted((row for batch in batches for row in batch), key=lambda row: row["index"])

    latencies = [row["elapsed_ms"] for row in rows]
    successful = [row for row in rows if not row["error"]]
    summary = {
        "server": args.server,
        "port": args.port,
        "name": args.name,
        "type": args.type,
        "count": args.count,
        "concurrency": len(buckets),
        "configured_transport": args.transport,
        "tcp_fallback_enabled": args.tcp_fallback,
        "edns_size": args.edns_size,
        "timeout_seconds": args.timeout,
        "duration_seconds": duration_s,
        "queries_per_second": len(successful) / duration_s if duration_s else 0,
        "successful_queries": len(successful),
        "failed_queries": len(rows) - len(successful),
        "udp_truncated_responses": sum(row["udp_truncated"] for row in rows),
        "tcp_fallbacks": sum(row["tcp_fallback"] for row in rows),
        "tcp_queries": sum(row["final_transport"] == "tcp" for row in rows),
        "dns_request_messages": sum(row["dns_requests"] for row in rows),
        "dns_response_messages": sum(row["dns_responses"] for row in rows),
        "dns_payload_bytes_sent": sum(row["udp_dns_bytes_out"] + row["tcp_dns_bytes_out"] for row in rows),
        "dns_payload_bytes_received": sum(row["udp_dns_bytes_in"] + row["tcp_dns_bytes_in"] for row in rows),
        "latency_ms": {
            "mean": statistics.fmean(latencies) if latencies else None,
            "median": statistics.median(latencies) if latencies else None,
            "p95": percentile(latencies, 0.95),
            "p99": percentile(latencies, 0.99),
            "min": min(latencies) if latencies else None,
            "max": max(latencies) if latencies else None,
        },
        "note": "DNS payload byte and message counters are application-level counts, not IP packet counts. Use the accompanying PCAPs for packet counts.",
        "errors": [row["error"] for row in rows if row["error"]],
    }

    json_path = Path(args.json)
    csv_path = Path(args.csv)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps({"summary": summary, "queries": rows}, indent=2) + "\n")
    with csv_path.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(summary, indent=2))
    if summary["failed_queries"]:
        raise SystemExit(1)


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int((len(ordered) - 1) * fraction + 0.5)))
    return ordered[index]


if __name__ == "__main__":
    main()
