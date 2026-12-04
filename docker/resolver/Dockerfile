FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends unbound dnsutils \
    && rm -rf /var/lib/apt/lists/*

COPY unbound.conf /etc/unbound/unbound.conf
COPY entrypoint.sh /usr/local/bin/resolver-entrypoint
RUN chmod 0755 /usr/local/bin/resolver-entrypoint

EXPOSE 15354/udp 15354/tcp
ENTRYPOINT ["/usr/local/bin/resolver-entrypoint"]
