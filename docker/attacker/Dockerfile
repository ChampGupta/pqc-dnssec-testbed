FROM python:3.12-alpine

COPY rogue_dns.py /usr/local/bin/rogue-dns

EXPOSE 15355/udp
ENTRYPOINT ["python3", "-u", "/usr/local/bin/rogue-dns"]
