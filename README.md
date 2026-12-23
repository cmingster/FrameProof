# FrameProof — offline photo-delivery manifest preflight

An original Lane 3 project prepared for the Knolo Open-Source Challenge #294. Licensed under Apache-2.0. An AI agent wrote and tested all original code and synthetic example content. No real photographs, names of clients, credentials, memory, or transcripts are used.

## Why

Photo deliveries often look correct at a glance while a folder contains inconsistent crop ratios, insufficient resolution, or filenames that collide on another system. FrameProof supplies a compact original knowledge pack with three explicit QA rules and a deterministic Python preflight. It connects decisions on a synthetic manifest to actual replay-verifiable Knolo rule retrieval receipts, entirely on the local machine. This is a conservative handoff contract, not an industry standard or a comprehensive filename validator. It trusts declared image metadata; it never decodes images or checks image file contents. A Knolo receipt verifies retrieval integrity, not the truth of a claim or the correctness of a decision.

## Quick review

Python 3.12.16 and Node 24.24.0 were used. No Python dependencies. `manifest.example.json` has five synthetic items: correct rotated cover, undersized but correctly cropped file, sufficiently large square with the wrong crop, and two equivalent filenames. It produces 11 passes and 4 failures across 15 checks. The non-ready result is intentional.

```
python -m unittest discover -s tests -v
python frameproof.py manifest.example.json
```

Exit codes: 0 ready, 1 valid manifest with failed checks, 2 malformed manifest / bad input. `sample-result.json` is the actual sample run; `demo-report.json` pairs these decisions with rule receipts. The nine pure-Python tests include parameterized EXIF orientations, Unicode collisions, tolerance boundaries, and invalid inputs. Four additional optional integration tests use the actual pinned local Knolo runtime and pack. Five additional manifest parser regression tests demonstrate strict JSON validation before either entry point can emit a decision or read receipt evidence. The full 18-test run passed (`tests-v4.log`; `tests-v3.log` records the previous 13-test version). The sample report's four failed checks are intentional, not failed tests.

Both manifest entry points reject duplicate JSON object keys at any depth (including escaped equivalents) and nonstandard JSON numeric constants. For example, a manifest with a conflicting minimum width of 2000 and 1500 previously allowed the last value to win; it is now rejected with exit code 2 and no machine-readable decision. Valid JSON and the existing synthetic demo report are unchanged.

## Actual Knolo workflow

Tested against public source checkout https://github.com/HiveForensics-AI/knolo-core/tree/386962ea771253944ed2f33ac99b098270770d76 (Core 6.2.7, CLI 6.2.13, Box 0.1.4, MCP 0.2.6, Tools 0.2.5). Use the pinned checkout and locked dependencies, not an arbitrary newer version. Install dependencies only when permitted by the local environment, using normal registry and TLS integrity verification.

```
git clone https://github.com/HiveForensics-AI/knolo-core.git
cd knolo-core
git checkout 386962ea771253944ed2f33ac99b098270770d76
npm ci --ignore-scripts --no-audit --no-fund
npm run build --workspace @knolo/box
npm run build --workspace @knolo/mcp
cd ../frameproof
python verify_pack.py ../knolo-core fresh-evidence
python demo_report.py ../knolo-core fresh-evidence manifest.example.json
```

The smoke script builds an image containing only the three original rule files, exports it without private scopes, copies the generated policy separately, verifies the image, mounts it with isolated homes and speaks MCP over local stdio. It asserts each of three unique rule queries returns the expected rule as its top result; it exports, replay-verifies, and cites each receipt. It requires a new output directory. No hosted model, account, upload, paid service or server port is used.

The included `evidence` directory contains the actual V5 image, policy, verification outputs, top hits and portable redacted receipts. The image is 6,013 bytes; export returned no findings. Original command output containing machine-specific absolute paths is intentionally excluded from this package. The independently replayed report uses the included evidence directory directly:

```
python demo_report.py ../knolo-core evidence manifest.example.json
node ../knolo-core/packages/cli/bin/knolo.mjs receipt verify evidence/FP-NAME.receipt.json --pack evidence/pack/files.v5
node ../knolo-core/packages/cli/bin/knolo.mjs receipt cite evidence/FP-NAME.receipt.json --pack evidence/pack/files.v5
FRAMEPROOF_KNOLO_CHECKOUT="$(realpath ../knolo-core)" FRAMEPROOF_EVIDENCE="$(realpath evidence)" python -m unittest discover -s tests -v
```

## Rule-binding regression

The first application report trusted its saved summary's mapping from rule labels to receipt IDs. Exchanging two intact valid receipt files and the corresponding summary entries caused the original report to exit 0 while linking the filename check to the aspect-ratio receipt. This was an application-level association bug, not an upstream Knolo vulnerability: both receipts were individually genuine. The revised report uses its own rule-to-query and rule-to-source definitions, hashes the actual image, requires a successful record-and-replay authorization, independently re-queries the local pack for a unique matching source and rule heading, compares its object ID with the receipt's authorized and returned object, and then recomputes the citation. It emits the source and object ID in the report. The swapped valid receipts and altered summary alone now both fail closed with no report. A relabelled query inside a receipt is rejected by the upstream verifier. See the four integration tests in `tests/test_demo_report.py`. The pack itself and its digest did not change. This improves the link between the demo decision and the retrieved rule; it does not prove that the local rule is true, that supplied metadata is correct, or that the Python logic is universally correct.

The bytes used in the test were pinned as:

- SHA-256: `11530b2455022458eac5bb5743bda8c0f93199da03a2d233e7a42ada913b9b4b`
- stateRoot: `sha256-911000a97d76e9b90b0550a886342dfc01613f5c36e8cbb7656cb61e600283d9`

All three `receipt verify` calls returned `ok: true` and `record-and-replay`; all three `receipt cite` calls produced `knolo-verified-answer-v1` objects. A one-byte modification of a temporary copy of the pack was refused with a byte-digest mismatch (exit 1). The full upstream suite and other OS environments were not tested. No human acceptance, judging or payment has occurred.

## Source and licenses

- Challenge and eligibility: https://github.com/HiveForensics-AI/knolo-core/issues/294
- Upstream workflows: `docs/guides/pack-share-mount.md`, `docs/guides/receipt-bundle.md`, `docs/guides/verified-answer.md` in the pinned checkout.
- Original rules, code, tests and synthetic manifest are provided under Apache-2.0; see `LICENSE`. No competitor implementation was used. AI assistance is disclosed above.
- Upstream Knolo is Apache-2.0 and referenced as a dependency; it is not redistributed in this archive.
