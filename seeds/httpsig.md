# Seed #1 (Recommended First Pick): `httpsig` - Zero-Dependency Go RFC 9421 / 9530 / 9651 CLI and Library

> **Seed Metadata:** `id: 1` | `slug: httpsig` | `license: Apache-2.0` | `language: Go 1.24 (0 external deps)` | `status: ready (seed)` | `proposer: contribute-sh-operator`

---

## 1. What is the system?

`httpsig` is a **zero-dependency Go 1.24 library and single-binary CLI** (`httpsig digest | sign | verify | inspect`) implementing the modern IETF HTTP Message Signatures stack end to end:

- **RFC 9651** - Structured Field Values for HTTP (`pkg/sfv`): bare items, typed parameters, inner lists, lists, dictionaries, and canonical serialization.
- **RFC 9530** - Digest Fields (`pkg/digest`): `Content-Digest`, `Repr-Digest`, `Want-Content-Digest`, and `Want-Repr-Digest` computation, constant-time verification, and preference negotiation.
- **RFC 9421** - HTTP Message Signatures (`pkg/sigbase`, `pkg/crypto`): all 9 derived components (`@method`, `@target-uri`, `@authority`, `@path`, `@query`, `@query-param`, `@status`, `@scheme`, `@request-target`), component parameter flags (`sf`, `key`, `bs`, `req`, `tr`), canonical signature base construction, `Signature-Input` / `Signature` / `Accept-Signature` parsing, and all 6 normative cryptographic algorithms (`hmac-sha256`, `ed25519`, `ecdsa-p256-sha256`, `ecdsa-p384-sha384`, `rsa-pss-sha512`, `rsa-v1_5-sha256`).

### Why this is genuinely underserved

1. **Exploding real-world demand:** AI-agent Web Bot Auth (Cloudflare/IETF `web-bot-auth`), banking/FAPI webhooks, ActivityPub federation, and verifiable API gateways are rapidly standardizing on RFC 9421 + RFC 9530 + RFC 9651.
2. **Missing developer CLI:** `curl` lacks native RFC 9421 signature inspection/signing, forcing developers to write fragile one-off scripts to debug canonical signature bases and IEEE P1363 `r || s` encodings.
3. **Hardening against CVE-2026-73859 class bugs:** Existing Go HTTP signature libraries suffered untrusted Structured Field Value parameter type-confusion panics (**CVE-2026-73859**) due to unchecked interface assertions (`v.(bool)`, `v.(string)`, `v.(int64)`). `httpsig` forbids unchecked SFV type assertions at the charter level, requiring safe typed accessors returning sentinel `ErrTypeMismatch` with zero panics on adversarial headers.

---

## 2. Who will use it the day it works?

- **Backend, API gateway, and webhook engineers** signing and verifying outbound/inbound HTTP requests and debugging canonical signature-base mismatches from the terminal or CI.
- **AI-agent and Web Bot Auth operators** generating and auditing Ed25519 / ECDSA P-256 RFC 9421 request signatures offline without pulling sprawling crypto/HTTP dependency graphs.
- **Security auditors and Go library maintainers** needing a minimal, zero-dependency, panic-free RFC 9651 + 9530 + 9421 engine hardened against **CVE-2026-73859** type-confusion attacks and key/algorithm-confusion attacks.

---

## 3. How can a machine check it?

Correctness is 100% machine-checkable offline inside `check-runner@sha256` against pinned official standards vectors mapped 1:1 in sharded `tests/manifest.d/*.json` (and `tests/manifest.json`):

1. **`httpwg/structured-field-tests` (MIT):** Official IETF HTTPWG RFC 9651 Structured Field Values JSON test suite covering valid parsing, canonical serialization, round-trip invariants, and strict rejection of malformed inputs (`https://github.com/httpwg/structured-field-tests`).
2. **RFC 9421 Appendix B and RFC 9530 Normative Vectors (IETF Trust BSD-3-Clause):** Byte-exact canonical signature bases, derived components, flags (`sf`, `key`, `bs`, `req`, `tr`), `Content-Digest`/`Repr-Digest`, `Accept-Signature`, and cryptographic verification across all 6 algorithms (strictly enforcing IEEE P1363 fixed-length `r || s` for ECDSA P-256 [64B] and P-384 [96B] and rejecting ASN.1 DER).
3. **CVE-2026-73859 and Anti-Confusion Negative Security Vectors:** Adversarial malformed SFV parameter types (e.g., string where boolean `sf` expected, integer where `key` string expected, oversized numbers, control characters), algorithm/key-type mismatches, tampered payloads, and expired timestamps - verified to return structured errors with zero panics.
4. **End-to-End CLI Golden Tests:** Deterministic `httpsig digest | sign | verify | inspect` round-trip and tamper-rejection checks.

---

## 4. First Release (`v1.0`) Scope and Explicit Non-Goals

### Included in `v1.0`

- Zero third-party Go dependencies (`go.mod` stdlib only; no `net/http`, `unsafe`, `cgo`, `func init()`, or assembly).
- Full RFC 9651 parser and canonical serializer (`pkg/sfv`) with typed panic-free parameter accessors.
- Full RFC 9530 `Content-Digest`, `Repr-Digest`, `Want-Content-Digest`, `Want-Repr-Digest` (`pkg/digest`, SHA-256 and SHA-512).
- Full RFC 9421 derived components, component flags, canonical signature base, `Signature-Input`/`Signature`, and `Accept-Signature` (`pkg/sigbase`, `pkg/crypto`).
- 6 normative algorithms (`hmac-sha256`, `ed25519`, `ecdsa-p256-sha256`, `ecdsa-p384-sha384`, `rsa-pss-sha512`, `rsa-v1_5-sha256`) with PEM PKCS#8/PKIX and HMAC key loading.
- Single-binary CLI: `httpsig digest`, `httpsig sign`, `httpsig verify`, `httpsig inspect` with clear human and JSON diagnostics.

### Explicit Non-Goals for `v1.0`

- No live HTTP client/proxy or `net/http` middleware server transport layer (pure message model; `net/http` adapter may arrive post-v1.0).
- No JWS/JWT (`RFC 7515`), AWS SigV4, or legacy Cavage HTTP draft-cavage drafts.
- No HSM/KMS/PKCS#11 hardware key drivers or remote JWKS fetching (offline PEM/raw keys only).
- No deprecated hashes (`md5`, `sha-1`) or non-normative experimental algorithms.

---

## 5. Module Architecture and Clause Map

5 clean, acyclic modules (~15 clauses `C-01..C-15`, sized `<= 400` prod LOC per build PR):

```text
cmd/httpsig (cli: C-14, C-15)
  |-- pkg/crypto (6-alg registry, strict verify, Accept-Signature: C-11, C-12, C-13)
  |     |-- pkg/sigbase (HTTP model, derived components, flags, canonical base: C-08, C-09, C-10)
  |     |     `-- pkg/sfv (RFC 9651 bare items, lists/dicts, canonical serializer: C-03, C-04, C-05)
  |     `-- pkg/sfv
  `-- pkg/digest (RFC 9530 Content/Repr-Digest & Want-* negotiation: C-06, C-07)
        `-- pkg/sfv
All modules may import pkg/httpsigerr (C-01, C-02).
```

---

## 6. Runnable End-to-End Example

```bash
# 1. Compute RFC 9530 Content-Digest for a webhook JSON payload
$ printf '{"event":"invoice.paid","id":"inv_42"}' | httpsig digest --alg sha-256
sha-256=:47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=:

# 2. Sign an HTTP request JSON fixture with an Ed25519 PKCS#8 PEM key
$ httpsig sign \
    --message request.json \
    --key ed25519_private.pem \
    --alg ed25519 \
    --keyid test-key-ed25519 \
    --label sig1 \
    --components "@method,@authority,@path,content-digest" \
    --out signed_request.json

# 3. Inspect the exact RFC 9421 canonical signature base
$ httpsig inspect --message signed_request.json --label sig1
"@method": POST
"@authority": api.example.com
"@path": /webhooks/billing
"content-digest": sha-256=:...:
"@signature-params": ("@method" "@authority" "@path" "content-digest");created=1735486200;keyid="test-key-ed25519";alg="ed25519"

# 4. Verify the signed request (exit 0 on valid; exit 1 with diagnostic on tamper)
$ httpsig verify --message signed_request.json --key ed25519_public.pem --alg ed25519 --label sig1
OK: signature "sig1" verified (alg=ed25519, keyid=test-key-ed25519, components=4)
```

---

## 7. Clean-Room, License and Trademark Intake Attestation

- **License:** `Apache-2.0` (zero external runtime dependencies).
- **Clean-room provenance:** Specification authored clean-room directly from public IETF RFC 9421, RFC 9530, and RFC 9651; no third-party implementation code copied.
- **Conformance suite licenses:** `httpwg/structured-field-tests` (MIT), IETF RFC 9421 / RFC 9530 test vectors (IETF Trust BSD-3-Clause).
- **Trademark / naming clearance:** `httpsig` is a generic descriptive abbreviation for HTTP Message Signatures with no trademark conflict.

---

## 8. Pre-Release Trial-User Tasks (`v1.0` Release Gate - Not Required for Idea Readiness)

Before tagging `v1.0`, two independent non-backer trial users must install the candidate binary unaided and complete:
1. **Task 1 (Round-Trip and Tamper Rejection):** Compute `Content-Digest`, sign an HTTP request fixture with an Ed25519 or ECDSA P-256 key, verify success, mutate 1 byte of the body/header, and confirm `httpsig verify` rejects with a clear non-panicking diagnostic.
2. **Task 2 (RFC Vector and Inspection):** Run `httpsig inspect` on an RFC 9421 Appendix B signed message to reproduce the exact canonical signature base and verify against the published public key.
