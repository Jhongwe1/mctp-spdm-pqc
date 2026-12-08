# Roadmap

Fourteen weeks, nine gates, running 2026-08-11 to 2026-11-15. This is the
technical plan the repository is executed against, so that a half-finished
directory reads as scheduled rather than abandoned.

Anything not yet built is absent from the repository rather than sketched in
it. The status column below is the honest one; `README.md` carries the same
table and the two are kept in step.

## Gates

| Gate | Weeks | Subject | Definition of done | Status |
|:--|:--|---|---|---|
| **G0** | 1 | environment and version baseline | two pinned builds; health check passes items 4 and 7; `docs/env-baseline.md` committed | **complete** |
| **G1** | 2–3 | full handshake, field by field | every field of six message pairs annotated from a capture, in my own words | **complete** — seven pairs annotated in `docs/handshake-walkthrough.md`, 164 values asserted against their captures by CI, and four pairs whose *offsets* are reconstructed from the wire rather than transcribed. The three that are not, and why they are harder rather than merely undone, are in §10 |
| **G2** | 3–5 | certificate chain and three tamper points | three-layer self-signed chain accepted by the responder; three tamper points; **Table 1** with captures | **complete** — the chain, a tamper harness running ten controlled arms against a prior baseline, and **Table 1** with all three points measured (`docs/tamper.md`). Point 2 became two arms — the signed content changed in flight, and the signature changed in flight — because they are the pair that fails identically for opposite reasons, which is what the week's plan expected of points 1 and 2 and what point 1 turned out not to do |
| **G3** | 5–7 | RATS verification pipeline | reference values → policy → verdict; clean passes, tampered fails; four version-rollback cases | **complete** — the pipeline exists and is asserted by CI: a capture's measurement record, compared against a COSE-signed reference value under `rats/policy.rego`, over all ten tamper arms (**Table 3**, `docs/rats-pipeline.md`). The arm nothing in SPDM refused is judged FAIL and names the index; the arm where only the *signature* was altered is judged PASS, which separates a damaged link from a damaged device where one status code could not. The fourth clause is closed too: the secure version number is compared per index and one-sided, and four captures — an upgrade, a rollback, an exact match and a correct version beside an altered measurement — are appraised under the new rule **and** under a frozen copy of the equality rule it replaced. Exactly one verdict moves, `rats/test_svn_policy.sh` asserts that it is the only one, and `rats/rats_selftest.py` asserts that the two policies differ in code only inside one marked region. What `>=` still cannot see — a rollback that stays above the reference value — is beside the result in `docs/rats-pipeline.md` §5 |
| **G4** | 7–8 | post-quantum cost | **Table 2** and **Figure 2**: bytes and round trips, classical vs post-quantum, algorithm confirmed from the negotiated result rather than the requested one | **complete** — six algorithm groups arranged as three matched comparisons (classical against post-quantum at NIST categories 3 **and** 5, and lattice against hash-based at a fixed KEM), eighteen control variables pinned, twelve negotiated groups plus four derived facts read back off the wire and asserted per arm. Every ratio is published twice, once per measurement flow, and the gap widens with the security level: 8.99x at category 3 and 10.91x at category 5. Three findings the plan did not ask for: the Version-Capabilities-Algorithms exchange is the same 182 captured bytes (152 of them SPDM) in all six groups — same field widths, different algorithm bits — so nothing post-quantum costs anything to *negotiate*; every signature length in the table falls out of a message-size difference and matches its FIPS constant exactly, which is what says the measurement is calibrated; and `DataTransferSize` — swept over a 32x range on a third build flavour made to have a runtime flag for it — moves the byte total 3.1% while moving round trips from 59 to zero. **Figure 3** is that. The sweep contains its own control: the patched build told to use the unpatched value reproduces every count of its capture — bytes, packets, chunk round trips and the per-message-type table — while the files themselves differ in their nonces, which is the distinction between a deterministic count and reproducible content |
| **G5** | 9 | real transports | handshake over a transport that is not a TCP socket | **complete** — both arms of the post-quantum comparison run over a real Linux MCTP link (**Table 4**, `docs/transports.md` and `docs/fragmentation.md`): real endpoint IDs, a real route table, kernel-allocated tags, and packetisation at DSP0236's 64-byte baseline. **953 post-quantum packets against 115 classical, counted off the wire, and the model reproduces every one.** The packet ratio is 8.29x where the byte ratio is 9.11x, because a transmission unit is charged whole — a distinction no capture over a TCP socket can make. The control is that the same handshakes, recorded at the message layer, are byte-identical to week eight's socket-line captures, so the transport changed nothing about the protocol. Along the way the calibration found that the case this project had been publishing as *the* discriminating length, 177 bytes, discriminates nothing: `59 x 3 = 177`. Second route: an SPDM `GET_VERSION` across a real PCIe DOE mailbox on a QEMU NVMe device, driven from guest userspace because Linux 6.12 has no CMA-SPDM requester. Neither needed the host kernel to change — [ADR 0010](decisions/0010-a-kernel-the-host-does-not-have.md) |
| **G6** | 10–11 | conformance and negative testing | upstream responder validator run with a root cause for every failure; negative tests reproducing three 2026 advisory *classes* | **complete**. Four arms, 1,140 to 1,751 assertions each, and a root cause with a classification for every failure (`docs/validator-report.md`). Three of the four arms exist to make the suite say something other than PASS: one clears a single capability bit and unlocks **611** assertions and four entire test groups, with the capability delta read back off both captures and required to be that one bit in every negotiated version; one reaches the responder through an inert proxy and must reproduce the baseline exactly; and one flips the last byte of a measurement signature in flight and must move **exactly one** assertion, the one named `response signature`. Two upstream findings, and the second is the strongest this project has: the suite's four `CHALLENGE_AUTH` failures are its own test case freeing the certificate chain its setup fetched, and `harness/challenge_verify.py` **proves** the disputed signatures good after calibrating on the nine the suite accepts. Fuzzing and coverage are done and honest (`docs/negative-tests.md`): 312 deduplicated seeds from this project's own captures against upstream's 81, measured with `afl-showmap` rather than asserted — and on three targets this project's corpus reaches **fewer** edges than upstream's single hand-written seed. 11,432 executions at 9.07 per second, no crashes, and the arithmetic showing why that is the expected result rather than a lucky one. 69.7% line coverage, 76.5% of the responder handlers. **W11 closed the other half**: the three advisory classes are written as tests, 24 cases against **21 deliberately wrong implementations**, each of which must be caught by exactly the cases its own file declared in advance — rule 13 turned from a discipline into a build failure — plus two runs asserting what AddressSanitizer does and does not report. All three advisory identifiers were checked against their primary sources and all three are correct; **none is in GitHub's global advisory database, two have no CVE, and the one CVE is in neither NVD nor MITRE's CVE Services**. Whether this project's own builds carry the defects is a separate question answered separately, five ways per advisory, and one of the two flavors is **AFFECTED** (`docs/advisories.md`) |
| **G7** | 1–12 | upstream contribution | a change submitted to an upstream project, with reviewer correspondence | **complete — thirty-two changes merged, each byte-identical to what was sent: eighteen to `DMTF/spdm-emu`, [#524](https://github.com/DMTF/spdm-emu/pull/524) on 2026-09-28, [#534](https://github.com/DMTF/spdm-emu/pull/534) on 10-04, [#526](https://github.com/DMTF/spdm-emu/pull/526) on 10-05, [#527](https://github.com/DMTF/spdm-emu/pull/527) on 10-12, [#536](https://github.com/DMTF/spdm-emu/pull/536) on 10-13, [#537](https://github.com/DMTF/spdm-emu/pull/537) on 10-15, [#542](https://github.com/DMTF/spdm-emu/pull/542) on 10-16, [#545](https://github.com/DMTF/spdm-emu/pull/545) and [#546](https://github.com/DMTF/spdm-emu/pull/546) on 10-19, [#548](https://github.com/DMTF/spdm-emu/pull/548) on 10-20, [#551](https://github.com/DMTF/spdm-emu/pull/551) on 10-26, [#550](https://github.com/DMTF/spdm-emu/pull/550) on 11-09, [#554](https://github.com/DMTF/spdm-emu/pull/554) on 11-17, [#553](https://github.com/DMTF/spdm-emu/pull/553) on 11-19, [#556](https://github.com/DMTF/spdm-emu/pull/556) on 11-23, and [#559](https://github.com/DMTF/spdm-emu/pull/559) and [#560](https://github.com/DMTF/spdm-emu/pull/560) on 11-30, and [#561](https://github.com/DMTF/spdm-emu/pull/561) on 12-03, and eight to `DMTF/libspdm`, [#4268](https://github.com/DMTF/libspdm/pull/4268) on 11-03, [#4300](https://github.com/DMTF/libspdm/pull/4300) on 11-09, [#4313](https://github.com/DMTF/libspdm/pull/4313) on 11-11, [#4317](https://github.com/DMTF/libspdm/pull/4317) on 11-16, [#4376](https://github.com/DMTF/libspdm/pull/4376) and [#4377](https://github.com/DMTF/libspdm/pull/4377) on 11-30, [#4382](https://github.com/DMTF/libspdm/pull/4382) on 12-01, and [#4399](https://github.com/DMTF/libspdm/pull/4399) on 12-03, four to `DMTF/SPDM-Responder-Validator`, [#245](https://github.com/DMTF/SPDM-Responder-Validator/pull/245) on 11-25, [#247](https://github.com/DMTF/SPDM-Responder-Validator/pull/247) on 12-03, and [#250](https://github.com/DMTF/SPDM-Responder-Validator/pull/250) and [#251](https://github.com/DMTF/SPDM-Responder-Validator/pull/251) on 12-08, and two to `DMTF/spdm-dump`, [#155](https://github.com/DMTF/spdm-dump/pull/155) on 11-26 and [#156](https://github.com/DMTF/spdm-dump/pull/156) on 12-03**, by the two maintainers `CODEOWNERS` names, with no change to the code requested on any of them but #550, which was revised three times before it merged: once for a user's review, and twice for its maintainer; on #553 the review that requested changes asked for the libspdm update as a pull request of its own, and #553's diff did not change. #4313, candidate 28, with issue [#4312](https://github.com/DMTF/libspdm/issues/4312), was sent on 2026-11-11 and approved by `steven-bellock` within the hour, after his comment on the issue corrected which commit its `Fixes:` names. [#4317](https://github.com/DMTF/libspdm/pull/4317), candidate 24, with issue [#4316](https://github.com/DMTF/libspdm/issues/4316), was sent on 2026-11-15, approved by `jyao1`, a third reviewer and `steven-bellock`, and merged on 2026-11-16. [#554](https://github.com/DMTF/spdm-emu/pull/554), the update of spdm-emu's libspdm to `3f1253d`, which has #4313 and #4317, was no candidate: `jyao1`'s review of #553 asked for it as a pull request of its own on 2026-11-17, and it was measured, sent and merged by him that day. [#553](https://github.com/DMTF/spdm-emu/pull/553), candidate 25, sent on 2026-11-11, whose first version turned four of spdm-emu's CI jobs red until its libspdm had #4313, as its description said; on 2026-11-16 `steven-bellock` wrote there that the libspdm submodule needs to be updated, and on 2026-11-17 `jyao1` requested changes, asking for that update separately; #553 was rebased onto #554 that day, the same diff, and all 45 checks passed; `steven-bellock` approved it that evening, and `jyao1` on 2026-11-19, merging it two minutes later. [#556](https://github.com/DMTF/spdm-emu/pull/556), candidate 29, sent on 2026-11-21, was approved by `steven-bellock` that day and merged by `jyao1` on 2026-11-23, both without a comment: the responder had kept the requester's certificate chain in a 65,535-byte buffer, so mutual authentication failed with each of the six SLH-DSA chains #4317 lets load, as the requester's. [`DMTF/SPDM-Responder-Validator` #245](https://github.com/DMTF/SPDM-Responder-Validator/pull/245), candidate 33, sent on 2026-11-23, the first to DMTF's conformance suite, was approved by `steven-bellock` that day and merged by `jyao1` on 2026-11-25, both without a comment: one assertion of its `CHALLENGE_AUTH` cases, at SPDM 1.3 and later, logged a stack address where it meant the RequesterContext the response carried. [`DMTF/spdm-dump` #155](https://github.com/DMTF/spdm-dump/pull/155), candidate 30, sent on 2026-11-18, the first to spdm-dump, was approved by `steven-bellock` that day and merged by `jyao1` on 2026-11-26: since a June change of its own, `spdm_dump` stopped at the first certificate chain above 4,096 bytes, every post-quantum one in libspdm's samples, and exited 0. Merged on 2026-11-30 by `jyao1`: [#559](https://github.com/DMTF/spdm-emu/pull/559), candidate 32, sent on 2026-11-26: the workflow named *Raw Public Key* ran a PSK session and nothing that uses a public key, because of four defects in the two programs; with the change it authenticates both provisioned keys, 1,618 messages here, and all 45 checks pass; the tests he had asked about were added to it on 2026-11-27. And two of candidate 36's three, sent on 2026-11-27, [#560](https://github.com/DMTF/spdm-emu/pull/560) and libspdm [#4376](https://github.com/DMTF/libspdm/pull/4376); the third, [#4377](https://github.com/DMTF/libspdm/pull/4377), approved by him that day and merged by `steven-bellock` that evening, after his own approval; the two to libspdm each after an issue: with `ALIAS_CERT`, no connection got past the Responder's certificates, because of four defects in the two repositories; with the three, ECDSA P-384 and ML-DSA complete here, and every check passes. Merged on 2026-12-01 by `jyao1`: libspdm [#4382](https://github.com/DMTF/libspdm/pull/4382), candidate 34, sent on 2026-11-30 with issue [#4381](https://github.com/DMTF/libspdm/issues/4381) at his request on #4377: libspdm's default of `LIBSPDM_MAX_CERT_CHAIN_SIZE` with SLH-DSA, 0x28000, is shorter than the sample's SLH-DSA-256f AliasCert chains, and the change makes it 0x40000. `jyao1` approved it that day. A second reviewer asked whether the unit tests' copies of the value should change too: a second version that changed them turned three of tier 1's Windows Debug jobs red, their unit tests out of stack, and a third, the first again on the new `main`, followed within the half hour, with a correction; `steven-bellock` approved it that day and the second reviewer the next, and it merged as sent. Its follow-ups, spdm-emu [#561](https://github.com/DMTF/spdm-emu/pull/561) and spdm-dump [#156](https://github.com/DMTF/spdm-dump/pull/156), which bring those repositories' copies to the same value, sent that day, every check passing, and approved by `steven-bellock` on 2026-12-01, and [`DMTF/SPDM-Responder-Validator` #247](https://github.com/DMTF/SPDM-Responder-Validator/pull/247), candidate 40, sent on 2026-12-02 and approved by him that day, the conformance suite's own copy, which it uses without transcript data, where with a Responder holding the SLH-DSA-256f AliasCert chain 25 of its cases ran only in part or not at all and two reported a signature FAIL that passes once the chain fits, were merged by `jyao1` on 2026-12-03, each as sent. Merged on 2026-12-03 by `steven-bellock`: libspdm [#4399](https://github.com/DMTF/libspdm/pull/4399), candidate 39, with issue [#4398](https://github.com/DMTF/libspdm/issues/4398), sent that day: with transcript data, libspdm read the peer's key for an `ENDPOINT_INFO` signature with the classical function only, so with ML-DSA none verified; `jyao1` and he approved it, and that night libspdm's tier 2 ran its two new cases with transcript data and OpenSSL, and both passed. Merged on 2026-12-08 by `jyao1`, each as sent and without a comment: [`DMTF/SPDM-Responder-Validator` #250](https://github.com/DMTF/SPDM-Responder-Validator/pull/250), candidate 41, and [#251](https://github.com/DMTF/SPDM-Responder-Validator/pull/251), candidate 45, sent on 2026-12-05: case 6's setup did not read the status of its certificate fetch, and libspdm copies a chain before it verifies it, so with a slot whose chain does not verify six of the case's variants recorded 138 PASS checked against that chain; with #250 that slot is not tested and nothing else changes, and #251 numbers group 6's cases in the doc as the code and `test.log` do. In review: [`DMTF/spdm-emu` #565](https://github.com/DMTF/spdm-emu/pull/565), candidates 43 and 48, sent on 2026-12-08: the requester ran its encapsulated `GET_ENDPOINT_INFO` when the negotiated capabilities ruled it out, and when it failed printed an error and exited 0; with #565 it runs only when it can, and a failure ends the flow. `jyao1` asked that day why its first commit used a global variable, and a second version, which checks inside the step's own function, replaced it the same day. #551 — candidate ③, `CoRimTool.py` reading the JSON its own `cbor_to_json` writes — was sent on 2026-10-26, after the question it had been held for since 2026-10-12 was answered by measurement rather than asked, and merged the same day. [#550](https://github.com/DMTF/spdm-emu/pull/550) — candidate 3 — was sent on 2026-10-20 and merged on 2026-11-09: the change that the second design question, issue [#547](https://github.com/DMTF/spdm-emu/issues/547), asked about, sent after its maintainer invited a patch. An hour after it was sent, #532's reporter requested a change to it — read slot 4's chain only in a multi-key connection — which was right, and it was revised and pushed the same day; that evening both users the change credits approved it. On 2026-10-26 the maintainer asked for slot 0 to be required, and whether the sample library's key-pair data agree with the slots left empty: the first was made on 2026-10-29, and the second answered with measurements — they do not, on `main` either — and two ways to make them agree. On 2026-11-02 he chose the first, and asked for slots 1 and 4 to be validated in all four combinations, for the responder's certificate and the requester's: a fourth version, for both, was sent on 2026-11-03, approved by him on 2026-11-06, and merged by him on 2026-11-09. Of his two comments the day before, one called the sample library's reading of the requester's slot 1 from slot 0's file a bug, and asked for an issue and a fix: sent to libspdm on 2026-11-07 as issue [#4299](https://github.com/DMTF/libspdm/issues/4299) and [#4300](https://github.com/DMTF/libspdm/pull/4300), merged on 2026-11-09. The other was answered with measurements: what it called a second bug is the line #4268 changed. A third design question, issue [#552](https://github.com/DMTF/spdm-emu/issues/552), found in those measurements, was asked the same day. And a first change to libspdm, [#4268](https://github.com/DMTF/libspdm/pull/4268) — candidate 16 — was sent on 2026-11-02 and merged on 2026-11-03, without a review: outside a multi-key connection, the sample key library made every SLH-DSA signature with slot 4's key, so none verified. The cell as it read on the morning of 2026-12-08: thirty merged, and 94773, SPDM-Responder-Validator #250 and #251, and #565 in review. The cell as it read on 2026-12-05: thirty merged, and 94773 and SPDM-Responder-Validator #250 and #251 in review. The cell as it read on 2026-12-03: twenty-nine merged, and 94773 and libspdm #4399 in review. The cell as it read on 2026-12-02: twenty-six merged, and 94773, #561, #156 and SPDM-Responder-Validator #247 in review. The cell as it read on 2026-12-01: twenty-five merged, and 94773, libspdm #4382, #561 and #156 in review. The cell as it read on 2026-11-30: twenty-four merged, and 94773, libspdm #4377 and #4382 in review. The cell as it read on 2026-11-27: twenty-one merged, and 94773, #559, #560 and libspdm #4376 and #4377 in review. The cell as it read on 2026-11-26: twenty-one merged, and 94773 and #559 in review. The cell as it read on 2026-11-23: nineteen merged, and 94773, spdm-dump #155 and SPDM-Responder-Validator #245 in review. The cell as it read on 2026-11-21: eighteen merged, and 94773, spdm-dump #155 and #556 in review. The cell as it read on 2026-11-18: seventeen merged, and 94773, #553 and spdm-dump #155 in review. The cell as it read on 2026-11-17: seventeen merged, and 94773 and #553 in review. The cell as it read on 2026-11-12: fourteen merged, and 94773, libspdm #4313 and #553 in review. The cell as it read earlier on 2026-11-11: fourteen merged, and 94773 in review. The cell as it read on 2026-11-07: twelve merged, #550 approved, and #4300 in review. The cell as it read on the afternoon of 2026-11-03: twelve merged, and #550's fourth version in review. The cell as it read that morning: eleven merged, #550's fourth version prepared, and #4268 in review. The cell as it read on 2026-10-26: ten merged, #550 approved and waiting on the maintainers, and #551 sent. The cell as it read on 2026-10-19: nine merged, and a tenth, #548 — candidate 2 — sent that day, with issue #547 about candidate 3. The cell as it read on 2026-10-17: seven merged, and #545 and #546 — candidates 21 and 15 — sent that day. The design question, issue [#533](https://github.com/DMTF/spdm-emu/issues/533), was answered by one of them on 2026-10-12, and the change its assignee then asked for, #537, was approved by `jyao1` on 2026-10-15, rebased onto `main` at that maintainer's request, off the unapproved #530 it had been stacked on, and merged by `jyao1` the same day. The cell as it read on 2026-10-15: six merged, and #542 — `CoRimTool.py` encoding every role and hash name it decodes — sent that day. The cell as it read on 2026-10-13: #537 sent, stacked on a contributor's #530. The cell as it read on 2026-10-12: four changes merged — #524, #534, #526 and #527 — and the design question answered; a sixth change, #536, the sample policy on OPA 1.x, was sent the same day. The cell as it read on 2026-10-04: #524 merged on 2026-09-28, as sent, by a maintainer, with no change requested; the correspondence half is 94773's −1, two more comments and three patchsets. Two further changes, [#526](https://github.com/DMTF/spdm-emu/pull/526) and [#527](https://github.com/DMTF/spdm-emu/pull/527), were sent on 2026-09-29: #526 has since been approved by a maintainer, and #527 reviewed by a contributor who built [#531](https://github.com/DMTF/spdm-emu/pull/531) on its commit. On 2026-10-03 a fifth change, [#534](https://github.com/DMTF/spdm-emu/pull/534), was sent, and a design question was asked as issue [#533](https://github.com/DMTF/spdm-emu/issues/533); `docs/upstream/README.md` carries all of them. What follows is the cell as it stood before: **in progress — both changes sent; one reviewed twice by the same owner: a −1 on patchset 1, and on patchset 2 a comment that its instructions were unlike any other repository's. Patchset 3, in their layout, was sent on 2026-09-23** (`docs/upstream/0002-openbmc-readme.md` §11–§12). The −1 was for reading as AI-generated documentation that costs a reviewer more than it saves, and the audit it prompted found that the two findings the change existed for were not in the file that was sent. **Both prepared changes were submitted on 2026-09-22**: [`DMTF/spdm-emu` #524](https://github.com/DMTF/spdm-emu/pull/524) by GitHub pull request, DCO green, reviewers assigned by CODEOWNERS; and [`openbmc/spdm` 94773](https://gerrit.openbmc.org/c/openbmc/spdm/+/94773) by Gerrit, patchset 1. Each got its own freshness check in the hour before its push and **each check changed what was sent** — a second rebase for the first, a reinstall of two vanished linters for the second. What remains for this gate is the half nobody controls: a reply. Before that: environment prepared; **seventeen candidates with evidence** — `openbmc/spdm` prerequisites, `DMTF/spdm-emu` help text that disagrees with its own defaults, and two found on 2026-09-01 while explaining a tamper capture: a discarded slot-0 certificate read result, and a requester that never inspects `LIBSPDM_STATUS_VERIF_NO_AUTHORITY`. A fifth arrived on 2026-09-10 while writing the tamper proxy: `spdm_emu_common/command.h` documents the socket payload as "SPDM message, starting from SPDM_HEADER" when the MCTP transport puts a message-type byte in front of it, so a reader who trusts the comment is one byte out on every field. Seven more came from running DMTF's own published example on 2026-09-12, and a thirteenth on 2026-09-14 while pinning an A/B's control variables: `--req_asym NONE --req_pqc_asym NONE` parses, echoes back and then makes the handshake impossible, because the responder requires exactly one requester signature algorithm whenever `MUT_AUTH_CAP` is supported and `--mut_auth NO` does not clear that capability bit. Separately, DMTF's SPDM 1.5 hybrid-PQC review was read during its window and feedback drafted; **not sent**, and filed as evidence of timing rather than of contribution. Four more arrived on 2026-09-14 while building a transport sweep: `--cap` is parsed by the requester and never read, every invalid argument exits **0**, no signed operation completes with SLH-DSA on a build that ships its sample certificates, and `DataTransferSize` has no runtime flag — for which a 55-line patch with a control now exists. Seventeen in total. Two more arrived on 2026-09-20 from running the official conformance suite: `spdm-emu`'s validator configuration array and the `SPDM-Responder-Validator` submodule it configures disagree in both directions — three implemented cases are never requested, including the only two that test SPDM 1.3, and one requested case does not exist and prints nothing at all — and the suite itself reports a **valid** signature as FAIL in every case whose message mask omits `GET_CERTIFICATE`, because the case's own `libspdm_init_connection` frees the chain its setup fetched. The second is proved rather than argued. **Nineteen in total**, and on the same day both prepared changes were re-checked against an upstream that has not moved. Two of the nineteen are now sent; the other seventeen stay recorded with their reproductions rather than bundled, because six unrelated fixes in a first pull request is how a first pull request does not land. ★★ **The first review came back in 35 minutes** and corrected a research conclusion this project had written down: OpenBMC's AI-assistant policy exists, in review at `openbmc/docs` 89452 and 404 on `master`, so a grep over the merged tree could not see it. Answered the same day; the change already conformed. Neither change is merged and both threads are unresolved, so the gate stays open. |
| **G8** | 12–14 | delivery and write-up | README, limitations, threat scope, demo, one-page summary | **in progress** — week 13 delivered the one-page summary, `docs/one-pager.svg`, generated from the evidence and checked by CI like the figures, whose prose refuses to render when its data stops supporting a sentence; and `harness/demo.sh`, the demo's terminal, which runs every handshake live and checks each segment against the published tables, so its dry run is a test; it passed on 2026-09-30. The recording is the author's, has not been made, and will not be published: `harness/demo.sh` is what this repository holds of the demo. Before that, week 12 delivered the README, rewritten around a five-minute first screen, with every cross-capture number on it checked against `bench/claims.json`; `docs/threat-scope.md`, with what SPDM defends and does not; and `docs/limitations.md`, six layers with every entry labelled *not done* or *limit*. Writing them found seven documents and one tool that were wrong about this repository's own captures. The demo, the one-page summary and interview preparation are weeks 13 and 14 |

## Dependencies

```mermaid
flowchart LR
    G0[G0 environment] --> G1[G1 handshake]
    G1 --> G2[G2 tamper detection]
    G2 --> G3[G3 RATS pipeline]
    G1 --> G4[G4 PQC cost]
    G0 --> G4
    G2 --> G5[G5 transports]
    G3 --> G6[G6 conformance + CI]
    G4 --> G6
    G6 --> G8[G8 delivery]
    G7[G7 upstream] -.spans W01-W12.-> G8

    style G2 stroke-width:3px
    style G3 stroke-width:3px
    style G7 stroke-width:3px
```

G2, G3 and G7 are load-bearing. If time runs short the order of sacrifice is
G5 first, then the fuzzing half of G6, then the extra algorithm groups in G4.
Those three are not on the list.

## Deliverables

| # | Artifact | Gate | Kind |
|:--|---|:--:|---|
| 1 | field-by-field handshake annotation | G1 | written from captures |
| 2 | three-layer self-signed certificate chain, read from its DER rather than from a pretty-printer | G2 | evidence — [ADR 0005](decisions/0005-generated-inputs-are-evidence.md) says why it is not reproducible |
| 3 | **Table 1** — three tamper points, before/after, with three captures | G2 | measured — two of three; `docs/tamper.md` |
| 4 | `pcapstat.py` — capture statistics, written here, no dependencies | G2 | tool — exists, and CI requires it to agree with `fields.py` per message type |
| 5 | **Table 2** — post-quantum cost at four levels | G4 | measured — **six of six groups**, three matched comparisons, `docs/pqc-cost.md`. Every ratio is re-derived from its captures by `harness/check_claims.py`, and every signature length by subtracting a message's fixed part from it |
| 6 | **Figure 2** — handshake bytes by phase and round trips, and **Figure 3** — DataTransferSize against both | G4 | measured — `harness/mkfigures.py --check` re-renders both and requires the committed SVG to be byte-identical |
| 7 | **Table 3** — reference values, policy, and a verdict per arm | G3 | reproducible — `rats/`, `docs/rats-pipeline.md`, and the four rollback cases beside it under two policies |
| 8 | upstream responder-validator report, root cause per failure | G6 | reproducible — **done**, `docs/validator-report.md`. Four arms, eight failures rooted and classified, and two of the six root causes turned out to be upstream's rather than this responder's |
| 9 | negative test suite reproducing three advisory classes | G6 | reproducible — **done.** `negative/` holds three tests, **24 cases and 21 defect variants**; every case is moved by at least one defect, every defect must be caught by exactly the cases its file predicted, and a defect that moves an unpredicted case fails the build as loudly as one that moves nothing. Each file cites a pinned advisory. `docs/negative-tests.md` §6 |
| 10 | CI that re-runs the experiments and asserts the published numbers | G6 | mechanism — the `rats` job asserts that a **tampered** measurement is rejected and that the version rule moved exactly one verdict; `harness/check_claims.py` re-derives every published cross-capture ratio from the captures it names, at a tolerance of zero; the `negative` job builds and runs every declared defect variant; and a fifth job, `upstream`, runs **weekly rather than on every push** and checks that the tags the pins name still resolve to the commits the pins record, that libspdm still builds at that commit, and that the three advisories have not been edited since they were pinned |
| 11 | an upstream change with reviewer correspondence | G7 | **complete** — thirty-two changes merged: #524 on 2026-09-28, #534, #526 and #527 between 2026-10-04 and 10-12, #536 on 10-13, #537 on 10-15, #542 on 10-16, #545 and #546 on 10-19, #548 on 10-20, #551 on 10-26, `CoRimTool.py` reading its own `cbor_to_json` output, measured first, libspdm #4268, candidate 16, on 11-03, the first change to libspdm, and on 11-09 #550 and libspdm #4300: #550 sent on 10-20, approved by two users that evening, the change issue #547 asked about, at the maintainer's invitation, and revised on 10-29 as the maintainer asked, with his question about the sample's key pairs answered by measurement, and on 11-02 his choice made, for which a fourth version, on both sides, was sent on 11-03 and approved on 11-06; libspdm #4300 sent on 11-07 with issue #4299 at the maintainer's request; issue #552 asked on 10-29; libspdm #4313, with issue #4312, and #553 sent on 11-11, #4313 approved within the hour, its `Fixes:` corrected at its approver's comment, and merged that day; libspdm #4317, candidate 24, with issue #4316, sent on 11-15 and merged on 11-16; #554, the libspdm update `jyao1`'s review of #553 asked for as its own pull request, sent and merged on 11-17, and #553 rebased onto it that day, approved by `steven-bellock` that evening and by `jyao1`, whose review had requested changes, on 11-19, and merged by `jyao1` that day; spdm-dump #155, candidate 30, sent on 11-18, the first to spdm-dump, approved that day and merged by `jyao1` on 11-26; #556, candidate 29, sent on 11-21, approved that day and merged by `jyao1` on 11-23; SPDM-Responder-Validator #245, candidate 33, sent on 11-23, the first to the conformance suite, approved that day and merged by `jyao1` on 11-25; #559, candidate 32, sent on 11-26, all 45 checks passing, its tests added on 11-27, and #560 and libspdm #4376, candidate 36, with issues #4374 and #4375, sent on 11-27, merged by `jyao1` on 11-30; libspdm #4377, 36's third, approved by him and merged by `steven-bellock` on 11-30; libspdm #4382, candidate 34, with issue #4381, sent on 11-30 at his request and approved by him that day, revised for a second reviewer and returned to its first form when Windows ran out of stack, and merged by him on 12-01; its follow-ups spdm-emu #561 and spdm-dump #156, sent on 11-30, approved by `steven-bellock` on 12-01 and merged by `jyao1` on 12-03; SPDM-Responder-Validator #247, candidate 40, the conformance suite's copy of the value, sent on 12-02, approved that day and merged by `jyao1` on 12-03; libspdm #4399, candidate 39, with issue #4398, sent on 12-03, approved by `jyao1` and `steven-bellock` and merged by `steven-bellock` that day; SPDM-Responder-Validator #250, candidate 41, and #251, candidate 45, sent on 12-05 and merged by `jyao1` on 12-08; spdm-emu #565, candidates 43 and 48, sent on 12-08, in review, and revised that day as `jyao1` asked; 94773 carries the correspondence; as it stood on the morning of 2026-12-08: thirty merged, and SPDM-Responder-Validator #250 and #251 and spdm-emu #565 in review; as it stood on 2026-12-05: thirty merged, and SPDM-Responder-Validator #250 and #251 in review; as it stood on 2026-12-03: twenty-nine merged, and #4399 in review; as it stood on 2026-12-02: twenty-six merged, and #561, #156 and SPDM-Responder-Validator #247 in review; as it stood on 2026-12-01: twenty-five merged, and #4382, #561 and #156 in review; as it stood on 2026-11-30: twenty-four merged, and #4377 and #4382 in review; as it stood on 2026-11-27: twenty-one merged, and #559, #560, #4376 and #4377 in review; as it stood on 2026-11-26: twenty-one merged, and #559 in review; as it stood on 2026-11-23: nineteen merged, and spdm-dump #155 and SPDM-Responder-Validator #245 in review; as it stood on 2026-11-21: eighteen merged, and spdm-dump #155 and #556 in review; as it stood on 2026-11-18: seventeen merged, and #553 and spdm-dump #155 in review; as it stood on 2026-11-17: seventeen merged, and #553 in review; as it stood early on 2026-11-17: sixteen merged, and a second version of #553, with the libspdm update as its first commit, prepared and never sent; as it stood on 2026-11-15: fifteen merged, and #553 and libspdm #4317 in review; as it stood on 2026-11-12: fourteen merged, and #4313 approved; as it stood earlier on 2026-11-11: fourteen merged; as it stood on 2026-11-07: twelve merged, #550 approved, and libspdm #4300 in review; as it stood on the afternoon of 2026-11-03: twelve merged, and #550's fourth version in review; as it stood on the morning of 2026-11-03: eleven merged, #550's fourth version prepared, and libspdm #4268 in review; as it stood on 2026-10-26: ten merged, #550 waiting on the maintainers, and #551 sent; as it stood on 2026-10-19: nine merged, and #548 sent with issue #547; issue #533 was answered on 2026-10-12, and the change its assignee asked for went as #537 on 10-13, was approved on 10-15 with a request to rebase it onto `main`, and was merged the same day. As it stood on 2026-10-17: seven merged, and #545 and #546 sent. As it stood on 2026-10-15: six merged, and #542 sent. As it stood on 2026-10-12: four changes merged, and issue #533 answered on the day #536 was sent. As it stood on 2026-10-04: #526 and #527 had followed on 2026-09-29 (#526 approved, #527 reviewed), and #534 and issue #533 on 2026-10-03. As it stood on 2026-09-23: **both halves exist, 2026-09-22, and neither is finished** — the change exists twice, [`DMTF/spdm-emu` #524](https://github.com/DMTF/spdm-emu/pull/524) and [`openbmc/spdm` 94773](https://gerrit.openbmc.org/c/openbmc/spdm/+/94773), and the correspondence exists once: two inline comments from a reviewer 35 minutes after the push, then a −1 from an owner the same evening. Patchset 2 was pushed on 2026-09-23 and the same owner answered it within six minutes; patchset 3 was sent the same day. Nothing is merged. The external clock is why this gate started in week one, and it is still the thing that decides when it closes |
| 12 | `docs/threat-scope.md` — what is and is not defended against | G8 | **complete**, 2026-09-23 — the day-one outline is still there, with libspdm's own five-layer threat model, the implementation-layer section of 2026-09-20, and week 12's half: five things SPDM gives a requester and whether each was observed here, six it does not and what does, and the blind spot — the three 2026 advisories were C and a specification's text, not cryptography. Its level-2 row said *nothing in this project has ever established a secure session*; two committed captures that had never been decoded say otherwise, and the row now says so |
| 13 | `docs/limitations.md` | G8 | **complete**, 2026-09-23 — six layers, every entry labelled *not done* or *limit*, every `TODO(W12)` filled from evidence rather than from memory, and the scope entry corrected where it had been true only of the captures that were decoded |
| 14 | eight C drills with a compile-error trend | all | separate track |
| 15 | **Table 4** — MCTP packets per handshake, observed on a real link, against the model | G5 | measured — `docs/fragmentation.md` §3a; the calibration beside it reports how many of its lengths actually separate the model from the plausible wrong one |

Deliverable 10 is the one the rest depends on for credibility. A table can be
anything. A CI job that turns red when a tampered measurement is *not* rejected
is the reason a table can be believed, and it is why the assertion is written
as a negative: the pipeline must **fail** on tampered input, and CI checks that
it does.

## Standing rules

1. **Nothing unmeasured is published.** Every number points at a capture and a
   `manifest.json`.
2. **Not the best run.** Byte counts are deterministic and reported as single
   values; anything timing-related is reported as median and p95 over a stated
   number of runs.
3. **Protocol validation is not security assessment**, in those words, wherever
   the distinction could be blurred.
4. **No extrapolation.** A figure computed from a specification rather than
   observed is labelled as computed, beside the figure and not only in a
   footnote.
5. **Limitations sit next to the result**, not in a closing section.
6. **Versions are recorded**, by commit hash, automatically.
7. **Nothing is cited that has not been checked** against the primary source.
8. **Independent variables are verified, not assumed, and enumerated rather
   than spot-checked.** When an algorithm is requested, the result reports what
   was actually negotiated — in *every* direction the protocol negotiates
   separately. Confirming one field of a pair is not confirming the variable;
   2026-08-17 in `LOG.md` is what that costs.
9. **A published number is marked up so a machine can re-derive it.** Prose has
   no equivalent of `prov_begin`, so where a document states a measured value it
   carries a claim comment and `harness/fields.py --check` recomputes it from
   the capture on every CI run. Facts that are only stated are the ones that rot.
10. **An ignore rule does not outrank a manifest.** Every artifact a manifest
    attests to must be present and tracked, and `verify_repo.sh` checks it.
11. **A check is worth what it rejects, and something has to prove it rejects.**
    Every mechanism here has a companion that feeds it something wrong and
    requires it to fail: `pcapcount.py` against a capture built byte by byte,
    `fields.py --check` against a drifted number and an invented field name, the
    layout reconstruction against a message one byte short. A check that has
    never been observed failing is arithmetic that happens to agree.
12. **A number no document quotes is not checked by that document's checker.**
    `--check` guards the values someone chose to state; a tool computing twenty
    fields while seven are quoted is checked on seven, and 2026-08-28 in
    `LOG.md` is what that cost. Where two tools can reach the same quantity by
    different routes, they are made to agree — `pcapcount.py` owns the capture
    file and never reads a decode, `fields.py` owns the decode and never opens
    a capture, `certs/check_chain.py` owns the certificate files and never
    opens either, and CI requires their answers to reconcile.
13. **Two breaks caught by the same check are one check.** Rule 11 requires
    every mechanism to be observed rejecting something. That is not enough on
    its own: a suite where four broken inputs are all refused by the cheapest
    check reports four times the coverage it has, and one of the checks between
    them has still never done anything. So the negative tests assert that the
    rejections come through *distinct* mechanisms, and 2026-08-31 in `LOG.md`
    is the day that assertion found a redundant check in the suite that had
    just been written to demonstrate the rule.
14. **A generated input is evidence, and regenerating it is not reproducing
    it.** Some artifacts are neither captures nor derivations: the certificate
    chain is an *input* the captures depend on, and it cannot be reproduced —
    fresh keys, and an ECDSA signature whose DER length depends on its own
    integers. It is committed, the generator refuses to overwrite it, and what
    has to hold on any machine is the *relationship* rather than the bytes.
    [ADR 0005](decisions/0005-generated-inputs-are-evidence.md).
15. **A drill whose failure mode cannot occur teaches a superstition.** Before a
    C drill is committed, its tests are compiled **three** ways in a scratch
    directory: against the committed stub, which must build and fail; against a
    correct implementation, which must pass; and against the wrong one the
    drill exists to teach, which must be caught. Twice a drill has been written
    whose trap could not fire — 2026-08-28's `d1` and 2026-08-31's first `d6` —
    and both times reasoning about whether it would fire was the same reasoning
    that produced it. The first of the three was added to this rule on
    2026-09-01, after `d4` passed the two interesting compilations and failed
    the boring one: `make` builds every drill, so a stub that does not compile
    turns the badge red on the day it is committed. `c-drills/README.md` had
    described all three from the beginning; this rule had not.
16. **A category is not a prefix of a sentence.** Rule 13 requires distinct
    breaks to be refused by distinct checks, and something has to decide what
    "distinct" means. Comparing the refusal *messages* is not enough: on
    2026-09-01 two broken measurement records were caught by the same length
    test and passed the distinctness check anyway, because the two sentences
    differed in a number they had interpolated. Every mechanism that has to
    report *which* check rejected something returns a stable code beside the
    prose — `ms_status_t` in `device/`, `why_kind` in `fields.py` — and the
    tests compare codes.
17. **An instrument reports its own losses, or its output is not a
    measurement.** Two runs of the same experiment on 2026-09-18 returned
    different packet counts, and neither difference was in the thing being
    measured: an `AF_PACKET` socket silently discarded 33 packets under a
    burst, and a capture began two thirds of the way through because a `sleep`
    was standing in for a synchronisation. Both produced a plausible number
    rather than an error, and the first visible symptom of the second was a
    page of complaints about the *link*. So every capture here now reads the
    kernel's own drop counter and fails on a non-zero value, announces
    readiness rather than being slept at, and is cross-checked against the
    interface counters for the same window. Rule 13 applies to the pair: the
    counter comparison cannot see a late start and the reassembly check cannot
    see a uniform loss, so both are needed and neither is redundant.
18. **A claim that two things differ has to evaluate both of them.** For three
    weeks `docs/fragmentation.md` and a self-test comment asserted that 177
    bytes was the length separating the right MCTP packet formula from the
    plausible wrong one, because the wrong one "says 4". It says 3: `59 x 3 =
    177`. The self-test never computed the rival — it checked only that the
    right formula gave the right answer, which it would have done at any length
    — so a case chosen to discriminate, and named in print as *the* case that
    discriminates, discriminated nothing. Rival hypotheses are now written as
    code and evaluated, the separation is asserted rather than described, and
    `--observed` reports how many messages in a capture actually separate the
    two so that a run which discriminates nothing says so.
19. **A fix is correct in the state it leaves behind, not in isolation.**
    On 2026-09-12 a one-line change to an upstream verifier was written,
    committed, signed off and one keystroke from being sent. It was right: the
    tool passed a public key where a private scalar goes, so it refused every
    signature. Three lines below, the same function discarded the *return
    value* of `verify_signature()`, which is a bool rather than an exception.
    The two defects masked each other, and the correct fix for the first,
    applied alone, would have turned a verifier that accepts **nothing** into
    one that accepts **anything**.
    It was caught by writing a script to re-run the `Tested:` claims of a
    commit message that already existed — and the last claim, *"a corrupted
    signature is still refused"*, was false. So: **before sending a change,
    run its own commit message**, and when a defect is found in a function,
    read the rest of the function rather than the rest of the line.
    `rats/interop.sh` now keeps a half-patched copy of that file and asserts
    that it accepts a forged signature, because the story is not the
    mechanism; the check is.

20. **A test that did not run is not a test that failed, and only the text
    distinguishes them.** Week ten met the same shape five times in one day and
    it was a different disguise each time. DMTF's conformance suite records
    `NOT_TESTED` and counts it in neither half of its own footer, so 1,077 PASS
    and 8 FAIL describes 1,085 of 1,140 assertions. Three of its cases print
    `- skipped` because a configuration array does not name them, and a fourth
    prints **nothing at all** because the configuration names a case the library
    does not implement. `test_spdm_fips` exits non-zero saying *"valid only when
    LIBSPDM_FIPS_MODE is open"*, and `test_spdm_sample` exits non-zero saying it
    cannot open a fixture — neither is a failing assertion. And sixty-nine fuzz
    targets in a GCC build answer `file error` to being run with no argument,
    which the first version of `harness/run_coverage.sh` counted as six broken
    unit tests.
    None of these is distinguishable from a real failure by an exit status, a
    count, or a colour. Each one is distinguishable by **reading what it said**.
    So every tool here that reports a suite reports the three outcomes
    separately, `harness/validator_report.py` refuses a log whose footer and
    lines disagree, and the exclusion of fuzz targets from a unit-test run is
    taken from the source tree rather than from a pattern in a name.

21. **A claim about every capture is a claim about the captures that were
    read.** Week twelve found seven documents, and the reason one tool gave for
    an advisory verdict, saying that no secure session had ever been
    established here. Each was checked against every committed *decode*, and 20
    of the 152 committed captures had none; two of those 20 hold completed
    sessions, one of them in the week-1 run the README cites by name. A census
    has to say what it did not count, so `harness/census.sh` reads every
    capture and names the ones `spdm_dump` cannot, `verify_repo.sh` fails when a
    capture arrives that nothing reads, and `check_advisories.py` names the
    captures whose encrypted records it cannot see instead of reporting that a
    request was never sent. The same week's other instance was a record about a
    file written from the plan for the file: 0002 said two findings were in a
    README that did not contain them.

22. **A defect in a dependency is checked at the head of the repository that
    owns the code, not at the pointer of the repository that consumes it.**
    Upstream candidate ⑲ — a conformance case that reports a valid signature
    as FAIL — was written up on 2026-09-20, and every freshness check after it
    confirmed that `spdm-emu`'s submodule pointer, `c27bb1c`, had not moved.
    That was true and it was the wrong question: the suite's own `main` had
    fixed the case on 2026-09-15, five days before this project found it. A
    submodule pointer is the consumer's decision about when to update, and it
    lags by design. So a candidate is re-read at its owner's head before it is
    sent (`docs/upstream/README.md`, "Every candidate, re-read at the head"),
    `harness/recheck_upstream.sh` reads `libspdm`'s own `main` beside
    `spdm-emu`'s, and the duplicate search runs against the owner too — it is
    what turned ⑳ from a new finding into upstream's #358.

## External dates that do not wait

| Date | Event | Affects |
|---|---|---|
| 2026-08-04 | `libspdm 4.0.0-rc` — PQC reaches the main line | G0, G4 |
| 2026-08-31 | DMTF SPDM 1.5 hybrid-PQC public review closes | G2 |
| 2026-09-11 | EU CRA reporting obligations take effect | context |
| 2026-11-15 | repository complete | G8 |

The first and second lines are why this project is worth doing in this
particular quarter: large-scale operators have already written SPDM and
post-quantum requirements into procurement baselines, while the standard that
covers the combination is still in review. That gap is temporary.

## This plan will also expire

Its parent was written on 2026-07-27 and was overtaken thirteen days later by
a release. Any version number, date, flag or advisory identifier stated here
should be re-checked against its primary source before being repeated
anywhere it will be examined.
