# Project Research Log

**Project:** Design and Implementation of a Hybrid Post-Quantum DNSSEC Testbed
with Performance Benchmarking  
**Started:** 2026-10-12  
**Purpose:** Maintain an auditable record of project decisions, implementation,
experiments, evidence, limitations, and weekly progress for the final-year
project and a possible research paper.

## How to maintain this log

- Add a dated entry when a decision is made, a command or experiment is run, a
  result is obtained, or a limitation is discovered. Distinguish observation
  from interpretation.
- For experiments, record the objective, exact versions and configuration,
  command, workload and network conditions, expected result, actual result,
  artifacts, and deviations. Preserve raw output and data alongside the code
  where practical; do not replace raw measurements with plots alone.
- Record unsuccessful runs too. Do not silently discard outliers or change
  parameters after seeing results; explain any exclusions and reruns.
- Use a stable experiment ID (for example, `EXP-001`) and link it to scripts,
  configuration, and data paths as those are added.
- Record source URLs and access dates for standards, papers, software, and
  benchmark tools before relying on claims from them.
- Never put credentials, private keys, or other secrets in this repository.

## Research question and scope

**Working question:** How do classical, post-quantum, and hybrid DNSSEC signing
approaches affect DNS response size, transport behavior, validation cost, and
service performance under controlled workloads and network conditions?

This is a working question, not a final claim. The exact algorithms, definition
of “hybrid,” DNS software, and metrics must be pinned down after checking
standards support and what can be implemented reproducibly in the available
time. In particular, “hybrid” may mean independently verifiable classical and
PQC signatures over the same RRset; it must not be treated as a new composite
DNSSEC algorithm without a defined wire format and interoperable support.

## Environment and initial evidence

### ENV-001: Workspace and container smoke test

- **Date:** 2026-10-12
- **Environment:** Linux x86_64 workspace at `/workspaces/pqc-dnssec-testbed`.
- **Tools observed:** Docker Engine 29.8.0; Docker Compose 5.5.1.
- **Storage observed:** Workspace filesystem reported 32 GB total, 11 GB used,
  and 19 GB available. This is a point-in-time measurement, not a guarantee.
- **Command:** `docker run --rm ubuntu:22.04 uname -a`
- **Expected:** Docker downloads the base image if needed, starts a disposable
  Ubuntu container, and prints its kernel/platform information.
- **Observed:** Image pulled successfully; command printed Linux kernel and
  `x86_64` platform information and exited successfully.
- **Conclusion:** A container-based Linux workflow is available in the current
  workspace. This does not yet demonstrate multi-container networking, DNS
  operation, or the resource capacity of the user's personal machine.
- **Artifact:** Command result was visible in the interactive terminal; no
  separate raw-output file has been created yet.

## Decisions and hypotheses

### DEC-001: Begin in the existing Docker workspace

- **Date:** 2026-10-12
- **Decision:** Use the already-working container environment for initial
  development rather than asking the user to install a local VM first.
- **Reason:** Docker is available and a disposable Ubuntu container ran
  successfully. This avoids consuming additional local laptop disk for the
  initial setup.
- **Caveat:** Docker still consumes storage for images/builds, and the present
  workspace's reported free space is finite. Confirm whether this workspace is
  persistent and what resource limits apply before long-running benchmarks.
- **Revisit when:** The first multi-container DNS prototype is run, or if the
  mentor requires full VM isolation.

### HYP-001: A classical DNSSEC baseline is the right first DNS prototype

- **Date:** 2026-10-12
- **Hypothesis:** Proving ordinary authoritative DNS, DNSSEC signing, and
  validating resolution first will isolate basic testbed failures from PQC
  algorithm and integration failures.
- **Disconfirming check:** A containerized authoritative-server/resolver setup
  cannot return and validate a signed test-zone answer under a recorded
  configuration.
- **Status:** Not tested.

### HYP-002: PQC support requires more than an OpenSSL provider

- **Date:** 2026-10-12
- **Hypothesis:** A DNS server and validating resolver need explicit support for
  the relevant DNSSEC algorithms and their DNSKEY/RRSIG representation; merely
  making a cryptographic primitive available through OpenSSL is insufficient
  evidence of end-to-end DNSSEC support.
- **Disconfirming check:** Demonstrate end-to-end generation, publication, and
  validation with the selected implementations, including interoperable DNS
  records and a resolver that reports successful validation.
- **Status:** Not tested; standards and software support research is required.

## Technical corrections to verify during research

- Large signatures can increase DNS response sizes, cause truncation and TCP
  retry, and may encounter IP fragmentation. These are related but distinct
  outcomes; measure them separately rather than calling all oversized UDP
  replies “TCP fallback.”
- EDNS UDP payload size is negotiated/configured, not a universal fixed
  1232–4096-byte limit. Record the advertised size and network path MTU for each
  run.
- A validating resolver must implement the signature algorithm to validate
  it. “Require validation for both” is not a generic configuration switch and
  must be specified in terms of DNSSEC semantics and tested implementation.
- Multiple signatures over an RRset and a standardized composite/hybrid
  signature are not interchangeable concepts. Define the project mode using
  actual DNS records and validation behavior.
- `dnsperf` and `resperf` can generate DNS workloads, but latency, fallback,
  validation cost, and resource consumption need appropriately instrumented
  measurements; no single tool output should be assumed to provide every
  metric.

## Standards and software compatibility check

**Checked:** 2026-10-12  
**Status:** Initial source review complete; runtime interoperability testing is
still required.

### User requirements recorded

- Docker containers are acceptable; a full virtual machine is not required.
- The intended compatibility behavior is that older validators, which do not
  implement the PQC algorithm, can still validate using the classical algorithm.
- The intended upgraded behavior is to make both classical and PQC signature
  paths available. Whether upgraded clients must validate both (AND policy) or
  may validate either (standard DNSSEC behavior) must be made explicit in the
  thesis and experiments.

### Findings

| Area | Source-backed finding | Project impact |
|---|---|---|
| DNSSEC algorithm agility | RFC 6840 Section 5.11 says validators should accept any single valid path and must not insist that all algorithms signaled in the DNSKEY RRset work. | Dual classical/PQC signing can support older validators via a valid classical path, but DNSSEC's normal validation model does not enforce both signatures. Do not claim an AND-style hybrid security property without a separate, explicitly implemented validation policy. |
| DNSKEY/RRSIG requirements | RFC 4034 defines the DNSKEY, DS, and RRSIG records; RFC 4035 describes signing and validation behavior. | PQC support must include the DNSSEC wire representation and signer/validator logic, not only a cryptographic primitive. |
| ML-DSA standard | NIST FIPS 204 standardizes ML-DSA. The current DNSSEC mapping found is Internet-Draft `draft-westerbaan-dnssec-mldsa-04` (dated August 2026, expires February 2027), which is not an IETF standard. It specifies ML-DSA-44 and DNSSEC algorithm number 18; the IANA registry currently references draft version 03 for that codepoint. | ML-DSA-44 is the best candidate for a PQC DNSSEC feasibility prototype, subject to signer and resolver support. Treat the DNSSEC mapping as draft/specification work, not as a published Standards Track RFC. |
| IANA implementation status | For algorithm 18, the IANA registry lists use for signing and validation as MAY and implementation for signing and validation as MAY. | Algorithm registration does not imply broad implementation or deployment; end-to-end support must be found and tested. |
| ML-DSA sizes | The DNSSEC ML-DSA draft specifies a 1,312-octet ML-DSA-44 public key and a 2,420-octet signature. | These fixed-format sizes provide an evidence-backed input to later DNS response-size experiments; total DNS message size must still be measured. |
| SLH-DSA | NIST FIPS 205 standardizes SLH-DSA. No SLH-DSA DNSSEC algorithm mapping was found in the current IANA DNSSEC algorithm registry. | Do not include SLH-DSA in the end-to-end DNSSEC prototype unless a mapping and interoperable implementation are found. It may be evaluated separately as a primitive only. |
| BIND 9 | The upstream `main` source snapshot checked initializes RSA, ECDSA, Ed25519, and Ed448 DNSSEC handlers; its algorithm constants list has no algorithm 18 / MLDSA44 entry. | Current upstream BIND 9 source checked here does not provide native ML-DSA-44 DNSSEC signing support. A PQC OpenSSL provider alone will not add it. |
| Unbound | The upstream `master` validator algorithm dispatch checked recognizes standard algorithms through Ed448, but has no MLDSA44/algorithm 18 case. | Current upstream Unbound source checked here does not provide native ML-DSA-44 DNSSEC validation support. End-to-end ML-DSA validation cannot be assumed. |
| Classical DNSSEC baseline | BIND 9 and Unbound have documented DNSSEC roles and classic algorithm support. | Use them as provisional baseline candidates; first prove a classical signed-zone answer validates. Pin exact release versions or commit IDs when creating the testbed. |

The source review is pinned to BIND commit
`606435b3359b9777a0b9ba93b81a0bf87ace1609` and Unbound commit
`eafb02716650266f886def92dd7487b2831a96f3`. These source states were inspected
on the check date; absence of support in these snapshots does not prove that no
fork or later version implements it. Select and record actual release versions
when building the baseline.

### Provisional decision

1. Keep BIND 9 plus Unbound as candidates for the classical container baseline.
2. Use ECDSA P-256 (DNSSEC algorithm 13) as the small classical comparison
   candidate, pending verification in the selected package builds.
3. Prioritize ML-DSA-44 (DNSSEC algorithm 18) for PQC feasibility research,
   while treating the DNSSEC mapping as an Internet-Draft and implementation
   support as not yet available in the upstream source snapshots checked.
4. Do not yet promise an end-to-end dual-signed DNSSEC deployment. If native
   support cannot be found or implemented in time, revise the scope with the
   mentor rather than presenting primitive-level OpenSSL support as DNSSEC.

### DEC-002: Use standard DNSSEC multi-algorithm validation semantics

- **Date:** 2026-10-12
- **Decision:** The PQC-aware validator will accept either a valid classical
  chain or a valid PQC chain, consistent with standard DNSSEC validator
  behavior. Retain the classical chain so older validators without ML-DSA
  support can continue validating classically.
- **Source:** RFC 6840 Section 5.11.
- **Implication:** This project evaluates algorithm agility and compatibility;
  it does not claim that both signatures are cryptographically required for
  each answer. Requiring both would need a separate non-standard validation
  policy and is not part of the current scope.
- **Status:** Selected by the user on 2026-10-12.

### Sources checked on 2026-10-12

| Source | What it supports |
|---|---|
| [RFC 4034](https://www.rfc-editor.org/rfc/rfc4034.html) | DNSKEY, DS, and RRSIG record formats |
| [RFC 4035](https://www.rfc-editor.org/rfc/rfc4035.html) | DNSSEC server and validating resolver behavior |
| [RFC 6840, Section 5.11](https://www.rfc-editor.org/rfc/rfc6840.html#section-5.11) | Validators accept any single valid path; they must not require every signaled algorithm to work |
| [IANA DNSSEC Algorithm Numbers](https://www.iana.org/assignments/dns-sec-alg-numbers) | Current registry, including MLDSA44 algorithm 18 and its implementation/use statuses |
| [draft-westerbaan-dnssec-mldsa-04](https://datatracker.ietf.org/doc/draft-westerbaan-dnssec-mldsa/) | Current draft DNS representation for ML-DSA-44; not an endorsed IETF standard |
| [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) | ML-DSA algorithm standard |
| [NIST FIPS 205](https://csrc.nist.gov/pubs/fips/205/final) | SLH-DSA algorithm standard |
| [BIND 9 upstream algorithm constants](https://github.com/isc-projects/bind9/blob/606435b3359b9777a0b9ba93b81a0bf87ace1609/lib/dns/include/dns/keyvalues.h) and [algorithm handler initialization](https://github.com/isc-projects/bind9/blob/606435b3359b9777a0b9ba93b81a0bf87ace1609/lib/dns/dst_api.c) | Algorithms registered in the checked BIND source snapshot |
| [Unbound upstream DNSSEC validation algorithms](https://github.com/NLnetLabs/unbound/blob/eafb02716650266f886def92dd7487b2831a96f3/validator/val_secalgo.c) | Algorithms recognized in the checked Unbound validator source snapshot |

## Project phases and progress

The schedule below is a working 12-week plan; extend to 16 weeks if needed.
Dates are not committed until the academic calendar and mentor reporting day
are confirmed.

| Week | Focus | Evidence / mentor deliverable | Status |
|---|---|---|---|
| 1 | Scope, environment, literature and standards review | Research question, architecture draft, source register, working container | In progress |
| 2 | Classical DNS and DNSSEC concepts | Annotated protocol notes; unsigned and signed query flow | Not started |
| 3 | Reproducible classical signed-zone baseline | Repeatable signed test zone and successful validating query | Not started |
| 4 | Baseline measurements | Response sizes, latency, throughput, resource collection method | Not started |
| 5 | PQC algorithm and DNSSEC integration survey | Support matrix with sources and implementation decision | Not started |
| 6 | First PQC signing/verification prototype | Reproducible crypto-level test, clearly separated from DNSSEC | Not started |
| 7 | DNS wire-format and signer integration design | Defined hybrid representation and validation requirements | Not started |
| 8 | Hybrid prototype | Signed records and documented interoperability result | Not started |
| 9 | Validation and failure cases | Correct, invalid, unsupported, and oversized-response tests | Not started |
| 10 | Automated benchmark harness | Versioned scenarios, raw outputs, repeat procedure | Not started |
| 11 | Controlled benchmark campaign | Repeated data for agreed scenarios and resource metrics | Not started |
| 12 | Analysis and writing | Plots, methods, limitations, draft results and conclusions | Not started |
| 13–16 | Contingency / extended experiments | Replication, alternative configurations, paper revision | Optional |

### Weekly progress entries

#### Week 1 — 2026-10-12

- **Goal:** Establish the project record and verify the initial container
  environment.
- **Completed:** Inspected the repository; reviewed the project brief and
  research scope; confirmed Docker/Compose availability and workspace storage;
  ran `ubuntu:22.04` successfully; created the research log and structured the
  project README; completed an initial standards and upstream source check for
  DNSSEC algorithm agility and ML-DSA/SLH-DSA support.
- **Tools used:** Docker Engine 29.8.0, Docker Compose 5.5.1, Ubuntu 22.04
  container runtime, local Linux workspace, Git-based repository tracking.
- **Evidence:** `ENV-001` above; project README and source-backed findings in
  this log.
- **Not completed:** No DNS server, resolver, DNSSEC zone, PQC algorithm, or
  benchmark has been set up or tested.
- **Risks / blockers:** Need confirm mentor's definition of hybrid DNSSEC,
  available weekly reporting dates, and whether container isolation is
  acceptable. Container use has since been accepted by the user; the meaning of
  dual-signature validation still needs to be made explicit with the mentor.
- **Next actions:** Select exact container images/releases, build and verify
  the classical DNSSEC baseline, and test legacy-compatible behavior only after
  an ML-DSA-capable signer and validator are identified.

#### Week 1 update — 2026-10-12

- **Completed since the initial entry:** Implemented the Docker Compose
  classical DNSSEC topology (BIND authoritative server, Unbound validating
  resolver, and client/benchmark container), generated an ECDSA P-256 signed
  `pqc.test.` zone, and verified a DNSSEC-authenticated answer through Unbound.
- **Benchmark evidence:** A 100-query UDP run completed with 100 successes,
  zero errors, zero truncations, and zero TCP fallbacks. The run used localhost
  with host networking and a warm resolver cache; the observed throughput is
  not a network-performance result and must not be compared as final data.
- **Capture debugging:** Initial PCAP analysis reported zero packets because
  the parser expected packet lines to begin with `IP`, whereas verbose
  `tcpdump` prefixes them with timestamps and puts transport protocol details
  in the IP header line. The runner now waits for both tcpdump processes to
  report readiness and leaves a one-second drain interval before stopping them.
  The parser now recognizes timestamped IPv4/IPv6 packet lines and counts
  `proto UDP` / `proto TCP` headers.
- **Capture verification:** In run `20261012T222556Z`, the client-side capture
  contained 200 UDP IP packets for 100 request/response exchanges; the
  resolver-side capture contained 2 UDP packets during the full window. The
  latter capture can contain resolver health-check traffic and should not be
  attributed to the benchmark workload without a controlled cache-miss run.
  Both PCAPs now parse to nonzero counts. These are captured IP packets, not
  DNS messages.
- **Artifacts and tools:** `compose.yaml`, `docker/`, `bench/`,
  `scripts/smoke-test.sh`, `scripts/run-benchmark.sh`, and ignored run files in
  `results/`; Docker Compose, BIND, Unbound, Python 3, and tcpdump. See `EXP-002`
  and `EXP-003` below.
- **Still pending:** Repeatable controlled benchmark runs, accurate cold-cache/
  authoritative-path measurements, and any PQC DNSSEC implementation.

#### Security validation update — 2026-10-13

- **Objective:** Exercise DNSSEC validation against a forged DNS answer in an
  isolated attacker service without modifying the legitimate BIND zone or
  configuration.
- **Implementation:** Added an independent bridge-networked `attacker` service
  publishing UDP port 15355 only on host loopback. Unbound now forwards the
  more-specific `tampered.pqc.test.` route to that responder; ordinary
  `pqc.test.` queries still forward to BIND on port 15353. The responder returns
  a forged `203.0.113.66` A record and a fabricated algorithm-13 RRSIG with
  key tag 65535 and a non-valid signature. The BIND configuration and signed
  zone were not changed.
- **Automated test:** `sh scripts/test-tamper.sh` starts the services, restarts
  Unbound to clear prior cached failures, confirms `www.pqc.test` returns
  `NOERROR` with `ad`, and verifies `tampered.pqc.test` returns `SERVFAIL`
  without `ad` or the forged address. It appends response details and PASS/FAIL
  assertions to `results/security-test.log`.
- **Observed result:** Passed on 2026-10-13. The attacker log confirms that
  Unbound sent the tampered A query to the rogue responder multiple times.
  Unbound returned `SERVFAIL`, `ad` was absent, and the forged address was not
  returned. A direct authoritative query still returned the original legitimate
  `www.pqc.test` address and RRSIG.
- **Limitations:** This is a controlled DNSSEC bogus-signature validation
  test, not a general transparent network MITM or packet-rewriting proxy. The
  forged answer uses a deliberately unmatched key tag as well as invalid
  signature bytes. Test port 15355/UDP must be available.
- **Files:** `compose.yaml`, `docker/resolver/unbound.conf`,
  `docker/attacker/Dockerfile`, `docker/attacker/rogue_dns.py`,
  `scripts/test-tamper.sh`, and `README.md`. See experiment `EXP-004`.

### Initial project status (updated 2026-10-12)

- **Project scope defined:** The project is focused on designing and evaluating a
  hybrid post-quantum DNSSEC testbed with performance benchmarking.
- **Research direction fixed:** The work will proceed in measured phases: DNSSEC
  baseline, PQC algorithm support, hybrid DNSSEC prototype, and benchmarking.
- **Environment prepared:** Docker is available and working; a disposable Ubuntu
  container has successfully run in the workspace.
- **Documentation started:** The project README and research log are in place to
  record methods, decisions, weekly progress, and artifacts.
- **Current milestone:** The classical DNSSEC testbed, initial benchmark path,
  and forged-answer DNSSEC rejection test are implemented and smoke-tested.
  Capture and packet analysis are verified; controlled benchmark methodology
  remains. Separately resolve the ML-DSA signer/validator implementation gap.

## Next work package: feasibility check and classical DNSSEC baseline

**Planned:** 2026-10-12  
**Status:** Initial source review, classical baseline, and one negative
validation test complete; benchmark-method refinement remains.

The next step is to verify feasibility and build a small classical DNSSEC
baseline. Do not begin by compiling a custom PQC-enabled DNS stack: an OpenSSL
provider alone does not establish DNS signer, DNS record-format, or resolver
support, and custom builds could consume time and storage before the system
design is confirmed.

### Work sequence

1. **Confirm requirements:** Docker containers are acceptable according to the
   user. The compatibility goal is recorded in the source review above. Ask the
   mentor to confirm whether the PQC-aware test requires one valid path (normal
   DNSSEC behavior) or an experimental policy requiring both algorithms.
2. **Check standards and software feasibility:** Initial standards and upstream
   source review is complete; see the source-backed findings above. Do not infer
   DNSSEC support from a cryptographic library's algorithm list.
3. **Choose a minimal topology:** Compare candidate authoritative server and
   validating resolver options using compatibility, reproducibility, resource
   needs, and implementation effort. Record the selected versions and reason.
4. **Build the classical baseline:** **Completed.** The containerized testbed
   signs a local zone with ECDSA P-256 and validates it through Unbound.
5. **Prove baseline behavior:** **Initial positive and negative validation
   tests are complete.** `scripts/test-tamper.sh` confirms that Unbound accepts
   the valid signed answer and rejects the forged answer. Broader failure-mode
   coverage may be added later.
6. **Define the first benchmark protocol:** **Initial harness implemented.**
   It records response size, latency, query rate, failures, EDNS UDP payload
   size, PCAP packet counts, and a resource snapshot. Repeated controlled,
   cold-cache measurements remain; do not interpret localhost warm-cache
   readings as PQC results.

### Exit criteria and mentor evidence

- A source-backed compatibility/feasibility table for the DNS software and
  algorithms under consideration. **Completed as an initial source review;**
  exact release/commit pinning remains.
- A diagram or concise description of client, validating resolver, and
  authoritative server.
- A reproducible signed-zone query that validates, plus a negative validation
  test.
- Saved configuration, software versions, commands, and raw outputs, referenced
  from a dated log entry.
- A reviewed definition of the hybrid mode before any hybrid implementation.

### Expected first deliverable

A small container-based classical DNSSEC testbed and a short feasibility note.
The initial note is now recorded in this log. If end-to-end PQC DNSSEC cannot be
implemented with selected tools in the project timeframe, revise the scope with
the mentor before investing in custom protocol or server changes.

## Experiment register

| ID | Date | Experiment | Status | Artifacts / notes |
|---|---|---|---|---|
| EXP-001 | 2026-10-12 | Disposable Ubuntu container smoke test | Passed | Details recorded under `ENV-001`; terminal output not separately archived |
| EXP-002 | 2026-10-12 | Classical DNSSEC signed-zone smoke test and 100-query UDP run | Passed, initial | BIND/Unbound testbed; 100 successful queries, no errors, truncation, or TCP fallback; localhost warm-cache result only; outputs under ignored `results/` |
| EXP-003 | 2026-10-12 | Loopback packet-capture and PCAP analyzer verification | Passed after fix | Run `20261012T222556Z`: 200 client-side UDP packets and 2 resolver-side UDP packets; full-window counts can include health checks; artifacts under ignored `results/` |
| EXP-004 | 2026-10-13 | Forged-answer DNSSEC rejection test | Passed | `sh scripts/test-tamper.sh`; valid query returned `NOERROR`/AD, rogue answer returned `SERVFAIL` without AD; details in ignored `results/security-test.log` |

## Implementation and capture notes — 2026-10-12

- **Topology:** BIND authoritative service listens on `127.0.0.1:15353`;
  Unbound validating resolver listens on `127.0.0.1:15354`; the benchmark
  client queries Unbound. Docker host networking is used because the workspace
  bridge-network path was unavailable during initial setup. Services bind to
  loopback.
- **Classical signing:** The local `pqc.test.` zone is signed with ECDSA P-256
  (DNSSEC algorithm 13). The generated KSK is provided to Unbound as a trust
  anchor. A successful answer included the `ad` flag; a direct authoritative
  answer included an RRSIG.
- **Benchmark procedure:** `sh scripts/run-benchmark.sh 100 1` sends 100
  sequential UDP DNS requests through `127.0.0.1:15354`, enables TCP fallback,
  and sets an EDNS UDP payload size of 1232 bytes. Per-query DNS payload/message
  counts, latency percentiles, throughput, truncation, fallback/errors, PCAP
  packet summaries, and `docker stats` snapshots are saved under `results/`.
- **Capture scope:** `capture-client` filters loopback traffic on port 15354;
  `capture-resolver` filters port 15353. The runner waits up to five seconds
  for tcpdump readiness and allows one second for capture shutdown/drain.
  Captures cover the full interval, so periodic health-check DNS packets may be
  included. On the client path, 100 queries produced 200 captured UDP IP
  packets, i.e. one request and one response per query. The warm-cache run did
  not necessarily generate a corresponding 100-query authoritative workload.
- **Analyzer correction:** `tcpdump -v -r` output begins packet headers with a
  timestamp and reports transport as `proto UDP (17)` / `proto TCP (6)`;
  matching lines only when they started with `IP` caused valid PCAPs to be
  incorrectly summarized as zero packets. The parser now recognizes timestamped
  IPv4/IPv6 headers and counts protocol fields. Transport counts were verified
  as 200/200 UDP on the client capture and 2/2 UDP on the resolver capture for
  run `20261012T222556Z`.
- **Interpretation limits:** Host-networked loopback latency and throughput,
  including the observed 100-query run, are functional smoke measurements, not
  realistic deployment performance. A 100-query run is too small for final
  thesis conclusions. The packet count is an IP packet count and is not
  interchangeable with DNS transaction/message count.

## Source register

Sources reviewed so far are listed here with access date and claim. See the
compatibility-check section above for fuller findings and caveats.

| ID | Source | Accessed | Relevance / claim checked |
|---|---|---|---|
| SRC-001 | [RFC 4034](https://www.rfc-editor.org/rfc/rfc4034.html) | 2026-10-12 | DNSKEY, DS, and RRSIG record formats |
| SRC-002 | [RFC 4035](https://www.rfc-editor.org/rfc/rfc4035.html) | 2026-10-12 | DNSSEC signing and resolver validation behavior |
| SRC-003 | [RFC 6840 §5.11](https://www.rfc-editor.org/rfc/rfc6840.html#section-5.11) | 2026-10-12 | Validator accepts any single valid path and must not require every signaled algorithm to work |
| SRC-004 | [IANA DNSSEC Algorithm Numbers](https://www.iana.org/assignments/dns-sec-alg-numbers) | 2026-10-12 | Codepoints and implementation/use status; registry last updated 2026-08-10 |
| SRC-005 | [draft-westerbaan-dnssec-mldsa-04](https://datatracker.ietf.org/doc/draft-westerbaan-dnssec-mldsa/) | 2026-10-12 | ML-DSA-44 DNSSEC wire mapping, algorithm 18, sizes, and draft status |
| SRC-006 | [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) | 2026-10-12 | ML-DSA standard |
| SRC-007 | [NIST FIPS 205](https://csrc.nist.gov/pubs/fips/205/final) | 2026-10-12 | SLH-DSA standard |
| SRC-008 | [BIND 9 keyvalues.h](https://github.com/isc-projects/bind9/blob/606435b3359b9777a0b9ba93b81a0bf87ace1609/lib/dns/include/dns/keyvalues.h), [dst_api.c](https://github.com/isc-projects/bind9/blob/606435b3359b9777a0b9ba93b81a0bf87ace1609/lib/dns/dst_api.c) | 2026-10-12 | Algorithm constants and handler initialization in pinned source |
| SRC-009 | [Unbound val_secalgo.c](https://github.com/NLnetLabs/unbound/blob/eafb02716650266f886def92dd7487b2831a96f3/validator/val_secalgo.c) | 2026-10-12 | Supported DNSSEC algorithms in pinned validator source |

## Open questions

- Which maintained signer and validator can implement MLDSA44 algorithm 18
  end-to-end, and what fallback scope is realistic if neither candidate
  supports it natively?
- Is the available workspace persistent, and what CPU, RAM, and network limits
  apply to benchmark runs?
- Which signature algorithms and security levels are feasible to compare in
  12–16 weeks?
- What reproducibility, citation, and data-retention requirements does the
  department or intended research venue impose?