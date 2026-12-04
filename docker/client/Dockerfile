FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends dnsutils python3 tcpdump \
    && rm -rf /var/lib/apt/lists/*
