#!/bin/sh
set -eu

zone_name="${ZONE_NAME:-pqc.test.}"
key_dir="/var/lib/bind/keys"
signed_zone="/var/lib/bind/pqc.test.signed"
anchor_file="/shared-anchor/pqc.test.key"

mkdir -p "$key_dir" /run/named
chown -R bind:bind /var/lib/bind /run/named

if [ ! -f "$anchor_file" ]; then
    dnssec-keygen -q -a ECDSAP256SHA256 -n ZONE -f KSK -K "$key_dir" "$zone_name"
    dnssec-keygen -q -a ECDSAP256SHA256 -n ZONE -K "$key_dir" "$zone_name"
fi

if [ ! -f "$signed_zone" ]; then
    dnssec-signzone -q -S -K "$key_dir" -o "$zone_name" \
        -f "$signed_zone" /etc/bind/db.pqc.test
fi

set -- "$key_dir"/Kpqc.test.+013+*.key
if [ ! -f "$1" ]; then
    echo "No ECDSA P-256 DNSKEY generated for $zone_name" >&2
    exit 1
fi

ksk_file=""
for key_file in "$@"; do
    if grep -q 'DNSKEY 257 ' "$key_file"; then
        ksk_file="$key_file"
        break
    fi
done
if [ -z "$ksk_file" ]; then
    echo "Could not locate the zone's KSK for the Unbound trust anchor" >&2
    exit 1
fi

install -m 0444 "$ksk_file" "$anchor_file"
named-checkconf /etc/bind/named.conf
exec named -g -u bind -c /etc/bind/named.conf
