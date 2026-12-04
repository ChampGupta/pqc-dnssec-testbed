#!/usr/bin/env python3
"""Summarize captured IP packet counts by transport using tcpdump output."""

import argparse
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcap", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = subprocess.run(
        ["tcpdump", "-nn", "-v", "-r", args.pcap],
        check=True,
        capture_output=True,
        text=True,
    )
    packets = [
        line for line in result.stdout.splitlines() if " IP " in line or " IP6 " in line
    ]
    summary = {
        "pcap": str(Path(args.pcap).name),
        "captured_ip_packets": len(packets),
        "udp_packets": sum("proto UDP (" in line for line in packets),
        "tcp_packets": sum("proto TCP (" in line for line in packets),
        "packet_filter": "port 15354 (client capture) or port 15353 (resolver capture)",
        "capture_stderr": result.stderr.strip(),
        "note": "Counts include matching packets during the full capture window, including any health checks; they are IP packets, not DNS messages, and TCP framing or segmentation can make counts differ.",
    }
    Path(args.output).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
