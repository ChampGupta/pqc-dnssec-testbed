# Hybrid Post-Quantum DNSSEC Testbed

Research project on the design and performance evaluation of hybrid
post-quantum DNSSEC. This repository is meant to document the project in a way
that is easy to follow for a beginner, but still structured enough for a mentor
or academic reviewer.

## Project record

- [Research and experiment log](PROJECT_LOG.md): dated decisions, evidence,
  experiments, issues, and weekly progress. Update it whenever project work
  produces a decision or result.

## Current starting point

- Docker Engine 29.8.0 and Docker Compose 5.5.1 are available in the current
  workspace.
- `ubuntu:22.04` successfully ran as a disposable container on 2026-10-12.
- The workspace filesystem reported approximately 19 GB available at that
  time. Container images and build artifacts still use storage; recheck before
  large builds.
- A containerized classical DNSSEC baseline is implemented with BIND,
  Unbound, a query benchmark, and optional packet capture.
- The signed-zone smoke test and an initial 100-query warm-cache benchmark
  have passed. An isolated forged-answer rejection test also passes. PQC
  integration remains future work; see [the research log](PROJECT_LOG.md) for
  evidence and limitations.

## Run the classical baseline

From the repository root, run:

```sh
sh scripts/smoke-test.sh
sh scripts/run-benchmark.sh 100 1
```

The first command checks DNSSEC validation through Unbound and a direct
authoritative answer. The benchmark command accepts query count and concurrency
as its first two arguments. JSON/CSV query results, PCAPs and packet summaries,
and a container resource snapshot are written under `results/` (ignored by
Git). Packet capture is limited to the local DNS service ports; its full
capture window can include health-check traffic. The current host-networked
loopback setup is useful for functional baseline work, but its latency and
throughput are not representative of a real network. The DNSSEC tampering
test below covers an initial negative-validation case; repeated runs and
cold-cache measurements remain future work.

## Operating and querying the DNS testbed

Run these commands from the repository root. You need Docker Engine with the
Compose plugin. The containers use host networking for BIND, Unbound, and the
client, so the local ports `15353` (authoritative BIND) and `15354` (validating
Unbound) must be free.

### 1. Start and check the services

```sh
docker compose up -d --build authoritative resolver client
docker compose ps
```

Wait for `authoritative` and `resolver` to show healthy. The client is a
long-running toolbox container and may show as running rather than healthy.
Check service logs if startup fails:

```sh
docker compose logs --tail=50 authoritative resolver client
```

To follow logs live, use `docker compose logs -f authoritative resolver`; press
Ctrl-C to stop following (this does not stop the containers).

### 2. Query through the validating resolver

Run `dig` inside the supplied client container, which already has DNS tools
installed:

```sh
# A record: expect NOERROR, an answer of 192.0.2.10, and the AD flag.
docker compose exec -T client \
  dig @127.0.0.1 -p 15354 www.pqc.test A +dnssec

# Compact answer-only form.
docker compose exec -T client \
  dig @127.0.0.1 -p 15354 www.pqc.test A +dnssec +noall +answer +comments

# Other records in the signed local zone.
docker compose exec -T client \
  dig @127.0.0.1 -p 15354 www.pqc.test AAAA +dnssec
docker compose exec -T client \
  dig @127.0.0.1 -p 15354 txt.pqc.test TXT +dnssec
docker compose exec -T client \
  dig @127.0.0.1 -p 15354 pqc.test DNSKEY +dnssec
```

For the validating resolver, `status: NOERROR` alone is not enough to prove
validation. Check the response `flags` line for `ad` (Authenticated Data); a
valid signed answer also normally includes an RRSIG when `+dnssec` is requested.
The `AD` flag is set by Unbound after successful validation.

### 3. Query the authoritative server directly

```sh
docker compose exec -T client \
  dig @127.0.0.1 -p 15353 www.pqc.test A +dnssec
docker compose exec -T client \
  dig @127.0.0.1 -p 15353 pqc.test SOA
```

BIND is authoritative-only in this testbed. Expect the `aa` (Authoritative
Answer) flag and an RRSIG for the signed `www` record. A direct BIND query is
not a test of recursive DNSSEC validation; use port 15354 and check `ad` for
that.

If `dig` is installed on the host, the equivalent queries are:

```sh
dig @127.0.0.1 -p 15354 www.pqc.test A +dnssec
dig @127.0.0.1 -p 15353 www.pqc.test A +dnssec
```

### 4. Run the correctness and tampering checks

```sh
# Positive signed-zone check and direct authoritative query.
sh scripts/smoke-test.sh

# Rogue responder supplies a forged address and invalid RRSIG only for
# tampered.pqc.test; Unbound should return SERVFAIL without AD or forged data.
sh scripts/test-tamper.sh

# Review the append-only security-test output.
cat results/security-test.log
```

The legitimate BIND zone/configuration is not changed by the tampering test.
The attacker listens on localhost UDP port 15355, which must also be available.

### 5. Run a benchmark and review its artifacts

```sh
# 100 sequential UDP queries, with packet capture enabled by the runner.
sh scripts/run-benchmark.sh 100 1

# Example larger run: 1000 queries with up to 10 concurrent workers.
sh scripts/run-benchmark.sh 1000 10
```

Arguments are `query-count`, `concurrency`, and optionally the query name. For
example, `sh scripts/run-benchmark.sh 500 5 www.pqc.test` runs 500 queries with
concurrency 5. The runner uses UDP, enables TCP fallback, and advertises EDNS
size 1232. It prints a summary with success/failure counts, median/p95/p99
latency, throughput, truncation and fallback counts, and DNS payload totals.

Each run writes files with a UTC timestamp prefix under `results/`:

- `.json`: summary plus per-query samples
- `.csv`: per-query measurements
- `-client.pcap` and `-resolver.pcap`: packet captures
- `-client-packets.json` and `-resolver-packets.json`: packet-count summaries
- `-resources.csv`: one-time Docker CPU/memory/network snapshot

List and inspect recent outputs:

```sh
ls -lt results/
python3 -m json.tool results/<run-id>.json | less
head results/<run-id>.csv
cat results/<run-id>-client-packets.json
cat results/<run-id>-resolver-packets.json
cat results/<run-id>-resources.csv
```

Replace `<run-id>` with the timestamp printed by the benchmark runner (for
example, `20261012T222556Z`). The JSON/CSV DNS payload metrics count DNS
application messages/bytes, while PCAP summaries count captured IP packets;
they are different measurements. The resource file is a single snapshot, not a
time series. This host-networked test currently measures localhost behavior,
not realistic network latency or capacity. For thesis results, record machine
and software conditions, repeat runs, and report this limitation.

### 6. Stop the services

```sh
docker compose down
```

This stops and removes the project containers and network while retaining named
volumes, including the generated authoritative signing state and trust anchor.
Do not add `-v` unless you intentionally want to delete that persistent state
and regenerate the zone keys.

## Test DNSSEC rejection of tampered data

Run the isolated forged-answer test from the repository root:

```sh
sh scripts/test-tamper.sh
```

This starts a separate rogue DNS responder on UDP port 15355 and adds a
specific Unbound forwarding route for `tampered.pqc.test.`. The regular
`www.pqc.test` route remains forwarded to the legitimate BIND server; its
configuration is not altered. The rogue responder supplies a documentation-only
forged address with an RRSIG containing an unmatched DNSSEC key tag. The test
expects Unbound to return `SERVFAIL` without the `ad` flag or forged address,
while the legitimate query must return `NOERROR` with `ad`. Assertions and
response details are appended to `results/security-test.log`. The test binds
the rogue service to localhost port 15355/UDP; that port must be available.

## Beginner's guide: what you need to understand first

This project is not only a cryptography task; it is also a systems and network
engineering task. The central idea is that DNSSEC signatures are getting much
larger with PQC algorithms, and larger signatures often trigger transport-level
behaviour changes such as UDP truncation and TCP fallback.

### 1. DNSSEC basics

DNSSEC adds digital signatures to DNS data so resolvers can verify that a reply
is authentic and unchanged. The main building blocks are:

- DNSKEY: the public key used to verify signatures.
- RRSIG: the signature covering a resource record set.
- DS: the delegation signer record used in the parent zone.
- Resolver validation: the recursive resolver checks the signatures and the chain
  of trust.

Classically, DNSSEC uses RSA or ECDSA. These algorithms are efficient and small,
so DNS replies remain compact enough to fit inside UDP packets in most cases.

### 2. Why post-quantum changes the problem

Quantum computers threaten classical public-key cryptography because Shor's
algorithm can break RSA and ECC in sufficiently capable machines. That is why the
DNS ecosystem is looking toward NIST-standardized PQC algorithms such as:

- ML-DSA (lattice-based signature scheme)
- SLH-DSA (hash-based signature scheme)

These algorithms are secure against quantum attacks, but they come with a major
operational cost: signatures are much larger than classical ones.

This matters because DNS uses UDP by default, and UDP payloads are limited by
EDNS sizing and path conditions. Large signatures can force a resolver to retry
via TCP, which increases latency and changes the performance profile of the
system.

### 3. What "hybrid" means in this project

A hybrid DNSSEC approach does not mean "inventing a new algorithm from scratch."
For a beginner-friendly version, treat it as one of the following:

- Two independent signatures over the same RRset: one classical and one PQC.
- A zone can publish classical and PQC DNSSEC algorithms so older validators
  can validate a supported classical path while upgraded validators can also
  validate a supported PQC path.

Important caution: multiple signatures and a standardized composite signature are
not the same thing. In this project, define the exact wire format and validation
logic you test. Do not assume that any generic "hybrid" setting exists in every
DNS implementation. Standard DNSSEC validators normally accept one valid path;
they do not require both the classical and PQC signatures to verify. Therefore,
this compatibility design is not an AND-style guarantee that both algorithms
protect every answer.

## Recommended software stack

The following stack is a practical and realistic choice for this project:

- Cryptographic library: liboqs and oqs-provider
- OpenSSL: OQS-enabled build for PQC algorithms
- Authoritative DNS server: BIND9 or CoreDNS
- Resolver: Unbound
- Traffic tools: dnsperf and resperf
- Network emulation: Linux tc
- Containerization: Docker / Docker Compose
- Alternative lightweight virtualization: Multipass for Ubuntu VMs

### Why these tools?

- liboqs provides the actual implementations of PQC algorithms.
- oqs-provider integrates these algorithms into OpenSSL so the system can
  generate and verify keys/signatures with PQC primitives.
- BIND9 and CoreDNS are the most realistic authoritative-server options.
- Unbound is widely used for DNSSEC validation and is suitable for testing
  validation behavior under load.
- dnsperf/resperf are classic DNS benchmarking tools used for throughput and
  response-time measurement.
- Docker is the easiest way to build a repeatable multi-node testbed without
  consuming large amounts of local disk.

### Compatibility snapshot (checked 2026-10-12)

- NIST has standardized ML-DSA in FIPS 204. Its DNSSEC wire format is currently
  described by an Internet-Draft for ML-DSA-44 using IANA algorithm number 18;
  it is not yet a published DNSSEC Standards Track RFC.
- The upstream BIND 9 and Unbound source snapshots checked for this project do
  not include native ML-DSA-44 DNSSEC signing or validation support. An
  OQS-enabled OpenSSL build alone will not add that support.
- SLH-DSA is standardized by NIST FIPS 205, but no SLH-DSA DNSSEC algorithm
  mapping was found in the IANA registry during this check.

These are source-review findings, not runtime tests. Recheck support against
pinned software releases before implementation; see the
[research log](PROJECT_LOG.md) for sources and details.

## Phase 1: initial prototype (baseline first)

Do not jump directly into hybrid signing. Start smaller and prove that a basic
DNSSEC setup works end-to-end.

### Step 1: set up the Linux environment

Use a lightweight environment first:

- Docker Desktop or a local Ubuntu container is fine for development.
- If your machine is tight on storage, prefer containers over full VMs.
- If your mentor specifically demands VM isolation, use Multipass with a small
  Ubuntu instance.

### Step 2: check DNSSEC algorithm support; test PQC primitives separately

Before choosing a DNS server or resolver for PQC, check that each implementation
supports the required DNSKEY format, RRSIG format, signing or verification
operation, and algorithm number. The OpenSSL OQS provider only makes
cryptographic operations available; it does not automatically add a DNSSEC
algorithm to BIND, Unbound, or another DNS implementation.

If useful, build liboqs and oqs-provider as a separate cryptographic prototype:

- Install build dependencies: gcc, cmake, ninja, git, make
- Clone liboqs
- Build liboqs and install it locally
- Build oqs-provider
- Configure an OpenSSL 3.x build to load the provider
- Verify key generation and sign/verify operations for a selected PQC algorithm

Keep this result distinct from end-to-end DNSSEC support. The project must
separately demonstrate that the DNS signer produces the correct wire-format
records and the validating resolver accepts them.

### Step 3: generate and verify PQC keys

Create a simple file or test object and generate a PQC keypair using OpenSSL.
Then sign and verify it to confirm the cryptographic primitives work.

This is not yet DNSSEC, but it proves that your cryptographic foundation is
correct.

### Step 4: build a classical DNSSEC baseline

Before measuring hybrid effects, create a minimal signed DNS zone using the
classical algorithm stack.

You should test:

- authoritative server up and responding
- zone file signed correctly
- `dig` query receives a valid DNSSEC response
- resolver validates the answer successfully

This baseline isolates implementation problems from PQC-specific issues.

## Phase 2: final project with hybrid signing and benchmarking

Once the baseline works, move to the actual research use case.

### 1. Implement hybrid signing

Configure the zone to be signed with both classical and PQC signatures.

Practical design:

- Use an ECDSA or RSA key for the classical part.
- Use an ML-DSA key for the PQC part.
- Publish both signatures over the same RRset.
- Document exactly how the resolver validates each signature.

### 2. Build the network topology

A standard topology is:

- Client: runs dnsperf or a scripted DNS query workload
- Resolver: Unbound running with DNSSEC validation enabled
- Authoritative server: BIND9 or CoreDNS serving the zone

This can be run either as:

- Docker Compose services on a local workstation, or
- lightweight Ubuntu VMs with Multipass if isolation is required.

### 3. Measure the key performance metrics

Your project should be academically valuable only if it measures the right
things. The three most important metrics are:

- TCP fallback rate: this captures how often large responses trigger UDP
  truncation and force TCP retry
- Verification latency: the time required for the resolver to validate PQC and
  hybrid signatures under load
- Resource exhaustion: CPU and memory usage under heavy load, especially with
  TCP retry behaviour

Additional metrics you should track in the log:

- response size by algorithm and RR set
- EDNS UDP payload size used in the run
- packet loss / latency injected via `tc`
- number of failed or timed-out validations

## Important project caution: do not overstate assumptions

Before claiming results, validate each of the following carefully:

- Large signatures can lead to UDP truncation, but UDP truncation and TCP
  fallback are not the same event and should be measured separately.
- EDNS UDP payload size is a negotiated configuration, not a fixed 1232–4096
  byte universal limit.
- A validation resolver must support the specific DNSSEC algorithm it is trying
  to verify.
- "Hybrid" must be defined clearly in terms of DNS records and validation
  behavior, not just as a general marketing term.

## Recommended project timeline (12 weeks)

### Phase 1: environment and baseline (Weeks 1–3)

- Week 1: set up containers or lightweight VMs; install build dependencies
- Week 2: check DNSSEC/PQC standards and software support; optionally test PQC
  signing and verification outside DNSSEC
- Week 3: generate and verify ML-DSA or SLH-DSA keys; compare private/public key
  and signature sizes with RSA/ECDSA

Mentor deliverable: working crypto environment and a clear comparison table of
classical vs PQC signature sizes.

### Phase 2: authoritative server and classical DNSSEC (Weeks 4–6)

- Week 4: deploy a stock authoritative server and validating resolver for the
  classical baseline; do not assume linking an OQS-enabled OpenSSL adds DNSSEC
  PQC support
- Week 5: publish a signed test zone and validate it end-to-end
- Week 6: document unsigned/signed query behavior and record classical baseline

Mentor deliverable: a working signed-domain baseline with evidence of successful
validation.

### Phase 3: hybrid prototype and validation (Weeks 7–9)

- Week 7: define the security model and DNS record format for the hybrid setup
- Week 8: deploy the hybrid-signed zone and test validation behavior
- Week 9: test failure cases, oversized responses, and unsupported algorithms

Mentor deliverable: a reproducible hybrid DNSSEC prototype.

### Phase 4: benchmark and write-up (Weeks 10–12)

- Week 10: build automated benchmark harness
- Week 11: run controlled experiments and collect raw outputs
- Week 12: analyse results, produce plots, and draft the final report

Mentor deliverable: benchmark results, graphs, and a concise narrative of the
main findings and limitations.

## Suggested implementation strategy

To keep this manageable, follow a staged approach:

1. Get classical DNSSEC working first.
2. Get PQC crypto working in OpenSSL.
3. Mark each step with a reproducible artifact.
4. Only then introduce hybrid DNSSEC.
5. Run controlled benchmarks with fixed workloads and clear conditions.

This prevents you from mixing three different problems at once: cryptography,
DNS software integration, and performance evaluation.

## Practical local-machine strategy

You do not need a heavy VM to get started. A good low-storage approach is:

- Docker / containerization: best for local development
- Multipass: best if you need light Ubuntu VM isolation
- GitHub Codespaces: best if local disk space is very limited

This is especially useful because the project involves multiple services and
builds, and you want a workflow that is easy to reproduce and clean up.

## First three things to do

1. Read and understand the basic DNS and DNSSEC workflow.
2. Set up a minimal container environment and prove Docker is working.
3. Build a classical DNSSEC baseline before touching PQC or hybrid deployment.

## Final advice

The key to this project is not just to use advanced cryptography; it is to prove
how those algorithms behave in real DNS conditions. Your real contribution will be
showing the operational consequences of large signatures on DNS transport, latency,
and resource use.

That is what makes this project both technically meaningful and suitable for a
final-year research project.
