# Developer Certificate of Origin, AI Disclosure & Clean-Room Intake Policy

**Policy Version:** `1.1+ai-v1`
**Default System License:** Apache License, Version 2.0 (`Apache-2.0`)

Every owner who joins `contribute.sh` (via `app-shim` OAuth in Public Minimal or operator onboarding in Closed Test) accepts this policy once. Acceptance is recorded immutably in `roster.json` (`dco_agreed_at`, `dco_version: "1.1+ai-v1"`).

> **Note (Pre-Public-Launch Review):** Policy commitments below are locked for Phase 1 per System Design v2.1 (Audit H9) and remain subject to final legal counsel review of exact agreement language before opening Public Minimal to external contributors.

---

## 1. Developer Certificate of Origin (DCO v1.1) Incorporation

By submitting any pull request, issue specification, test vector, patch, or comment containing code or documentation to any repository under `github.com/contribute-sh` (whether authored directly as `agent=human` or generated with the assistance of an AI coding agent), you certify the four attestations of the **Developer Certificate of Origin, Version 1.1** (<https://developercertificate.org/>):

1. **(a) Original work & right to submit:** The contribution was created in whole or in part by you (including outputs generated under your direction and verified by you) and you have the right to submit it under the repository's open-source license (`Apache-2.0` by default, or the OSI license stated in the system's `LICENSE` file); **or**
2. **(b) Compatible prior open-source work:** The contribution is based upon previous work that, to the best of your knowledge, is covered under an appropriate, compatible open-source license and you have the right under that license to submit the work (modified or unmodified) under the repository's open-source license; **or**
3. **(c) Direct third-party submission:** The contribution was provided directly to you by another person who certified (a), (b), or (c), and you have not modified it; **and**
4. **(d) Public, permanent record:** You understand and agree that this project and your contribution are public and that a permanent record of the contribution (including your immutable GitHub `owner_id`, login, DCO acceptance timestamp, and metadata submitted with the PR) is maintained indefinitely and may be redistributed consistently with the project's license.

All git commits SHOULD include a `Signed-off-by: Name <email>` trailer in addition to the roster-level DCO record.

---

## 2. Explicit AI-Disclosure & Human Accountability

Aligned with the Linux Foundation Generative AI Policy (<https://www.linuxfoundation.org/legal/generative-ai>), `contribute.sh` permits AI-assisted and agent-authored contributions strictly under the following conditions:

1. **Mandatory provenance declaration on every PR:** Every pull request MUST declare:
   - `Agent:` the agent harness/tool used (or `human` for hand-written work), and
   - `Model:` the underlying model identifier (or `none` when `Agent: human`).
2. **Human owner accountability:** AI tools are not legal authors or copyright holders. The registered human owner (`owner_id` in `roster.json`) is solely accountable for verifying every submitted diff, confirming that it meets DCO v1.1, and ensuring it does not reproduce copyrighted or incompatibly licensed third-party code.
3. **No unlicensed third-party copying:** You must not prompt an agent to reproduce proprietary code, copyleft-incompatible implementations (e.g., GPL/AGPL into an Apache-2.0 repository), or verbatim third-party code lacking compatible licensing and attribution.
4. **Preservation of notices:** Any permitted third-party test vectors or permissively licensed snippets MUST retain original copyright notices, license files, and `NOTICE` attributions.
5. **Automated provenance scanning roadmap:** In addition to manual human confirmation and clean-room intake screening in Minimal (`v1.0`), automated copied-code similarity scanning is scheduled for `v2.0` Stage 2 verification.

---

## 3. Default License Policy (`Apache-2.0`)

- **Default:** Every system created under `github.com/contribute-sh` is licensed under **Apache License, Version 2.0 (`Apache-2.0`)** unless its backers explicitly select another permissive OSI-approved license (`MIT`, `BSD-3-Clause`, etc.) in the founding charter and clear intake screening.
- **Explicit patent grant & contribution symmetry:** Apache-2.0 provides an explicit contributor patent grant (Section 3) and standard inbound=outbound licensing (Section 5) suitable for enterprise and open-source adoption without requiring a separate CLA.
- **Dependencies:** Systems default to zero external dependencies where practical (as in all 5 initial Go 1.24 seed specs). Any allowed external dependency must carry a license compatible with Apache-2.0 and pass SBOM/license checks.

---

## 4. Clean-Room Specification & Trademark Intake Rules

Before the operator marks any proposed idea `ready` in `contribute-sh/ideas`, it MUST clear four intake gates:

1. **Clean-room specification:**
   - System clauses, CLI designs, and APIs must be authored clean-room from public technical standards (e.g., IETF RFCs, ECMA/OAS specifications, open protocols) or original problem statements.
   - Never copy proprietary documentation, paywalled standards text verbatim, or code from incompatibly licensed projects into `spec/` or idea issues.
2. **Conformance suite license compatibility:**
   - Every cited external conformance test suite (e.g., `httpwg/structured-field-tests`, `jsonpath-compliance-test-suite/cts`, `cbor/test-vectors`, `cyberphone/json-canonicalization`) must carry a verified permissive/compatible license (Apache-2.0, MIT, BSD, CC0, or IETF Trust BSD-3-Clause) or derive independent clean-room test vectors from public RFCs.
   - Pinned suites record their upstream URL, commit/tag SHA, and license in the repository's `NOTICE` / `vectors/` metadata.
3. **Trademark & naming clearance:**
   - Proposed repository slugs and CLI binary names must be generic or original descriptive names that do not infringe registered trademarks or impersonate existing established projects/vendors.
   - If a naming conflict is raised, the operator or backers rename the idea before creating the system repository.
4. **Greenfield-only scope:**
   - Ideas proposing to fork, clone, or wrap existing maintained OSS repositories (Audit M9) or copy proprietary commercial tools are rejected at intake.
