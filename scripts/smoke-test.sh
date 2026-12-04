#!/bin/sh
set -eu

docker compose up -d --build authoritative resolver client

attempt=0
until docker compose exec -T resolver \
    dig @127.0.0.1 -p 15354 www.pqc.test A +dnssec +time=1 +tries=1 +noall +comments \
    | grep -E 'flags:.* ad' >/dev/null; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then
        echo "Timed out waiting for a DNSSEC-validated answer" >&2
        docker compose logs authoritative resolver >&2
        exit 1
    fi
    sleep 1
done

echo "Validated resolver answer:"
docker compose exec -T client \
    dig @127.0.0.1 -p 15354 www.pqc.test A +dnssec +time=2 +tries=1 +noall +answer +comments

echo "Direct authoritative answer:"
docker compose exec -T client \
    dig @127.0.0.1 -p 15353 www.pqc.test A +dnssec +time=2 +tries=1 +noall +answer +comments
