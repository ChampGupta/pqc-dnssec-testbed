#!/bin/sh
set -eu

anchor_file="/shared-anchor/pqc.test.key"
attempt=0
while [ ! -s "$anchor_file" ]; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 60 ]; then
        echo "Timed out waiting for the authoritative DNSKEY trust anchor" >&2
        exit 1
    fi
    sleep 1
done

authority_ip="${AUTHORITY_IP:-127.0.0.1}"

sed "s/AUTHORITY_IP/$authority_ip/" /etc/unbound/unbound.conf > /run/unbound.conf
unbound-checkconf /run/unbound.conf
exec unbound -d -c /run/unbound.conf
