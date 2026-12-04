FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends bind9 bind9-utils dnsutils \
    && rm -rf /var/lib/apt/lists/*

COPY named.conf /etc/bind/named.conf
COPY db.pqc.test /etc/bind/db.pqc.test
COPY entrypoint.sh /usr/local/bin/authoritative-entrypoint
RUN chmod 0755 /usr/local/bin/authoritative-entrypoint \
    && mkdir -p /var/lib/bind/keys /shared-anchor \
    && chown -R bind:bind /var/lib/bind

EXPOSE 15353/udp 15353/tcp
ENTRYPOINT ["/usr/local/bin/authoritative-entrypoint"]
