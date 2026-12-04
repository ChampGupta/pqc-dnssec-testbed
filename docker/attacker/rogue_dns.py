#!/usr/bin/env python3
"""Return a forged DNSSEC answer for the isolated tampering test route."""

import socket
import struct
import time

LISTEN_ADDRESS = "0.0.0.0"
LISTEN_PORT = 15355
FORGED_ADDRESS = "203.0.113.66"
TARGET_NAME = "tampered.pqc.test"
DNS_TYPE_A = 1
DNS_CLASS_IN = 1


def decode_name(packet, offset):
    labels = []
    next_offset = None
    while True:
        length = packet[offset]
        if length & 0xC0 == 0xC0:
            pointer = ((length & 0x3F) << 8) | packet[offset + 1]
            if next_offset is None:
                next_offset = offset + 2
            offset = pointer
            continue
        offset += 1
        if length == 0:
            return ".".join(labels).lower(), next_offset or offset
        labels.append(packet[offset : offset + length].decode("ascii"))
        offset += length


def forged_answer(query):
    if len(query) < 12:
        return None

    transaction_id, query_flags, question_count, _, _, _ = struct.unpack(
        "!HHHHHH", query[:12]
    )
    if question_count != 1:
        return None

    name, name_end = decode_name(query, 12)
    if name_end + 4 > len(query):
        return None
    query_type, query_class = struct.unpack("!HH", query[name_end : name_end + 4])
    question = query[12 : name_end + 4]

    if name != TARGET_NAME or query_type != DNS_TYPE_A or query_class != DNS_CLASS_IN:
        print(f"Refusing unexpected query: {name} type={query_type}", flush=True)
        return None

    now = int(time.time())
    signer_name = b"\x04pqc\x04test\x00"
    rrsig_data = struct.pack(
        "!HBBIIIH",
        DNS_TYPE_A,
        13,
        3,
        300,
        now + 86400,
        now - 86400,
        65535,
    ) + signer_name + (b"\xA5" * 64)
    answer_owner = b"\xC0\x0C"
    address_data = socket.inet_aton(FORGED_ADDRESS)
    answer_a = answer_owner + struct.pack("!HHIH", DNS_TYPE_A, DNS_CLASS_IN, 300, 4)
    answer_a += address_data
    answer_sig = answer_owner + struct.pack(
        "!HHIH", 46, DNS_CLASS_IN, 300, len(rrsig_data)
    )
    answer_sig += rrsig_data

    response_flags = 0x8400 | (query_flags & 0x0100)
    header = struct.pack(
        "!HHHHHH", transaction_id, response_flags, 1, 2, 0, 0
    )
    print(
        f"Forged {name} A answer {FORGED_ADDRESS} with unmatched key tag 65535",
        flush=True,
    )
    return header + question + answer_a + answer_sig


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.bind((LISTEN_ADDRESS, LISTEN_PORT))
        print(f"Rogue DNS responder listening on UDP {LISTEN_PORT}", flush=True)
        while True:
            query, client = server.recvfrom(4096)
            response = forged_answer(query)
            if response is not None:
                server.sendto(response, client)


if __name__ == "__main__":
    main()
