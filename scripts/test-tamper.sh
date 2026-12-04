#!/bin/sh
set -u

log_file="results/security-test.log"
mkdir -p results

log() {
    printf '%s\n' "$*" | tee -a "$log_file"
}

log "=== DNSSEC tampering validation test: $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
if ! docker compose up -d --build authoritative attacker resolver client; then
    log "FAIL: Could not start the authoritative, attacker, resolver, and client services"
    exit 1
fi

# Restart Unbound so a previous cached SERVFAIL cannot make the attack test pass.
if ! docker compose restart resolver; then
    log "FAIL: Could not restart Unbound before the test"
    exit 1
fi

wait_attempt=0
while :; do
    if legitimate_output="$(docker compose exec -T client \
        dig @127.0.0.1 -p 15354 www.pqc.test A +dnssec +time=2 +tries=1 +noall +comments 2>&1)"; then
        :
    fi
    if printf '%s\n' "$legitimate_output" \
        | grep -E 'status: NOERROR' >/dev/null \
        && printf '%s\n' "$legitimate_output" \
        | grep -E 'flags:.*[ ;]ad[ ;]' >/dev/null; then
        break
    fi
    wait_attempt=$((wait_attempt + 1))
    if [ "$wait_attempt" -ge 30 ]; then
        log "FAIL: Timed out waiting for a DNSSEC-validated legitimate answer"
        log "$legitimate_output"
        docker compose logs resolver authoritative attacker 2>&1 | tee -a "$log_file"
        exit 1
    fi
    sleep 1
done

log "Legitimate query response:"
log "$legitimate_output"
log "PASS: www.pqc.test returned NOERROR with the AD flag"

attacker_log_before="$(docker compose logs --no-color attacker 2>&1)"
forged_response_pattern="Forged tampered.pqc.test A answer"
forged_response_count_before="$(printf '%s\n' "$attacker_log_before" \
    | grep -cF "$forged_response_pattern" || true)"

if tampered_output="$(docker compose exec -T client \
    dig @127.0.0.1 -p 15354 tampered.pqc.test A +dnssec +time=3 +tries=1 +noall +comments +answer 2>&1)"; then
    :
fi
log "Tampered query response:"
log "$tampered_output"

attacker_log_after="$(docker compose logs --no-color attacker 2>&1)"
forged_response_count_after="$(printf '%s\n' "$attacker_log_after" \
    | grep -cF "$forged_response_pattern" || true)"

tamper_pass=true
if [ "$forged_response_count_after" -le "$forged_response_count_before" ]; then
    log "FAIL: Rogue responder did not send a forged answer for the test query"
    tamper_pass=false
fi
if ! printf '%s\n' "$tampered_output" | grep -E 'status: SERVFAIL' >/dev/null; then
    log "FAIL: tampered.pqc.test did not return SERVFAIL"
    tamper_pass=false
fi
if printf '%s\n' "$tampered_output" | grep -E 'flags:.*[ ;]ad[ ;]' >/dev/null; then
    log "FAIL: tampered.pqc.test incorrectly included the AD flag"
    tamper_pass=false
fi
if printf '%s\n' "$tampered_output" | grep -F '203.0.113.66' >/dev/null; then
    log "FAIL: forged address was present in the resolver response"
    tamper_pass=false
fi
if [ "$tamper_pass" = true ]; then
    log "PASS: Unbound rejected the forged answer with SERVFAIL, no AD flag, and no forged address"
else
    docker compose logs resolver attacker 2>&1 | tee -a "$log_file"
    exit 1
fi

log "=== DNSSEC tampering validation test: PASS ==="
