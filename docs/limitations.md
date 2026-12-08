# Limitations

This is the page to read second, after the scope statement on the README's first
screen. That statement says what kind of thing this project is:

> **This project performs protocol-level correctness validation.
> It is not a security assessment.**

This page says where even that claim runs out. It was started as a skeleton in
week 11 and finished on 2026-09-23. Every entry is one of two kinds, and says
which:

- **Not done** — something this project did not attempt, stated so that nobody
  assumes it was.
- **Limit** — something it did, and the edge beyond which the result stops
  meaning anything.

**Limitations live next to their results** — standing rule 5, and it is not
negotiable here. Each entry is a summary with a pointer; the authoritative
version is beside the number it qualifies. A reader who only reads this page has
read the index, not the caveats.

---

## The six layers

| | layer | the question it answers |
|:-:|---|---|
| 1 | **scope** | what this project set out to do, and what it deliberately did not |
| 2 | **implementation** | what is this project's own work, and what is upstream's |
| 3 | **environment** | what about one laptop makes a number not transfer |
| 4 | **measurement** | what each number is a measurement *of*, and what it is not |
| 5 | **RATS** | what the appraisal decides, and what it has no opinion about |
| 6 | **upstream** | what is claimed about other people's repositories |

---

## 1. Scope

- **Not done. A security assessment.** No adversary was modelled who is not
  written down in [`threat-scope.md`](threat-scope.md), and the tamper cases are
  ones the author constructed rather than ones an adversary chose.
- **Not done. A cryptographic review.** No primitive, construction or parameter
  choice here was examined for soundness. The signature arithmetic that *is*
  checked (`harness/challenge_verify.py`) is checked for **agreement with
  OpenSSL**, which is a different claim.
- **Not done. Side-channel or fault-injection analysis.** Not timing, not power,
  not electromagnetic, and none of the byte counts in
  [`pqc-cost.md`](pqc-cost.md) should be read as saying anything about them.
- **Not done. A production deployment.** Two processes on one host, or one guest
  and one host. [`transports.md`](transports.md) is the closest this gets to a
  real link.
- ★ **Limit. No session is measured, although two exist.** None of the arms a
  published number rests on opens a secure session: they run with
  `--exe_session NO_END`. Two committed captures hold one anyway, and nothing
  here measures either: the week-1 run that left `--exe_session` at its default
  (SPDM 1.4, mutual authentication, 552 encrypted records), and the conformance
  suite's no-mut-auth arm, where the `FINISH_RSP` group passes
  <!--xclaim validator_finish_rsp_passes_without_mut_auth=135-->135 assertions.
  So anything about session keys, key update, heartbeat or encrypted records is
  **unmeasured** here, not unimportant.
  *Corrected 2026-09-23. This entry said "no secure session has ever been
  established; every capture stops at or before `FINISH`". That was true of the
  captures that had been decoded, which were 132 of 152.
  [`harness/census.sh`](../harness/census.sh) decoded the rest.*
- **Limit. ML-KEM is negotiated and never used.** Every post-quantum arm
  negotiates a KEM in `ALGORITHMS`, and no arm performs a key exchange; the only
  two sessions here used ECDHE P-384. The key-establishment column of
  [`pqc-cost.md`](pqc-cost.md) §1 is a negotiation result, not a cost.
- **Limit. "Conformance" means DMTF's suite ran and its failures were explained.
  It does not mean that anything conforms to DSP0274.** A conforming device is a
  claim about a product's whole implementation, across every capability it
  advertises. This project ran one emulator build through a suite whose shipped
  configuration tops out at SPDM 1.2, and whose baseline arm recorded
  <!--xclaim validator_baseline_not_tested=55-->55 assertions as not tested
  ([`validator-report.md`](validator-report.md) §6).

## 2. Implementation — what is this project's, and what is not

★ **This is the section that protects the reader from over-reading the rest.**

| | |
|---|---|
| **upstream's, entirely** | the SPDM handshake, chunking, the post-quantum algorithm support, the responder validator, the fuzz targets, `libspdm`, `spdm-emu`, `spdm-dump` |
| **this project's** | the tamper harness and proxy, the analysers (`pcapstat.py`, `fields.py`, `pcapcount.py`, `challenge_verify.py`), the reference-value → policy → verdict pipeline in `rats/`, the negative suite in `negative/`, the CI that turns red when a tampered measurement stops being rejected, the exposure analysis in `docs/advisories.md`, the census of every capture, and thirty-four upstream changes, thirty-two of them merged, and ten issues |

The wording that follows from it, and it is exact: **"I quantified it"** and
**"I connected it up"**, never *"I implemented SPDM"* or *"I added post-quantum
support"*.

- **Not done. Any SPDM protocol code.** Upstream's code was changed in exactly
  two places: [`device/`](../device/) changes where a measurement value comes
  from, and [`transport/data-transfer-size.patch`](../transport/data-transfer-size.patch)
  makes one parameter settable in a separate build flavor. Everything else is
  analysis around unmodified binaries.
- **Not done. Any cryptographic primitive.** ML-DSA, ML-KEM, SLH-DSA and ECDSA
  are the OpenSSL that `libspdm` vendors and links statically: 3.5.5 at
  4.0.0-rc, where the published numbers were measured, and 3.5.9 at 4.0.0.
- **Limit. The measurement values are fixtures.** The sample device library's
  measurements are not a hash of anything that was executed, and `device/`
  replaces where they come from, not what they mean
  ([`threat-scope.md`](threat-scope.md), assumption 3).
- **Limit. `negative/` is not an audit of libspdm.** It links nothing from
  libspdm and includes no libspdm header, deliberately. Reproducing the *class*
  of an advisory is not auditing an implementation for it.
- **Limit. The three advisories were found by other people**, reported by other
  people, and fixed by other people. What is this project's is checking the
  identifiers, diffing the two specification versions, and the exposure
  verdicts.

The same split for the three directories that look most like this project's own
work:

| | this project's | upstream's |
|---|---|---|
| `device/` | the loader, its file format, and the sixteen-line patch that calls it | the measurement block format (DSP0274) and the sample library the patch goes into |
| `certs/` | the three-level chain, generated here, and the checker that reads it out of DER | the signing, which is OpenSSL's; and the requester's own chains and responder slot 4, which are still DMTF's sample chains ([`certchain.md`](certchain.md)) |
| `figures/` | every figure, generated by `harness/mkfigures.py` from `bench/data/` and never drawn | — |

## 3. Environment

- **Limit. One machine.** Ubuntu 24.04 under WSL2 on a Windows 11 laptop,
  x86-64. [`env-baseline.md`](env-baseline.md) is generated rather than
  written, and every manifest records the host it ran on.
- **Limit. No real SPDM device.** Every responder here is `spdm_responder_emu`,
  including the one answering behind the QEMU NVMe device's DOE mailbox.
- **Limit. No hardware key protection.** Every private key is a file: DMTF's
  published sample keys for the requester and for responder slot 4, and this
  project's own for responder slot 0, generated locally and not committed
  ([`threat-scope.md`](threat-scope.md), assumption 4).
- **Limit. Two build flavors, and no others** (`third_party/spdm-emu-*.pin`,
  ADR 0001 and ADR 0013). `stable` is libspdm 3.8.0 and `pqc` is 4.0.0; the
  published numbers were measured at 4.0.0-rc and taken again at 4.0.0, and
  `pqc-dts`, `pqc` with larger buffers and one patch, was retired when the patch
  became spdm-emu's own option. Nothing here says anything
  about any other version — ★ including that `stable` is **AFFECTED** by
  DMTF-2026-0002, which is a fact about a deliberately pinned old build and not
  about libspdm today ([`advisories.md`](advisories.md) §3).
- **Limit. One crypto back end for the captures: OpenSSL**, vendored and
  statically linked by libspdm, 3.5.x rather than the host's 3.0.13.
  Post-quantum support exists only there. The fuzz build uses mbedtls, because
  upstream's fuzzing configuration does, so the fuzzed binary and the captured
  one are two different programs.
- **Limit. `TARGET=Release`**, which is why `LIBSPDM_ASSERT` expands to nothing.
  A Debug build is a different program for at least one purpose this project has
  measured.
- **Limit. The MCTP link runs in a guest kernel this host does not have**
  (ADR 0010), and the DOE mailbox is QEMU rather than silicon.
- **Limit. The build trees have to be on a Linux filesystem.** Under WSL2 the
  repository can live on `/mnt/c`, but the upstream trees cannot: across the 9P
  boundary one build took 90 minutes instead of 12 ([`RUNBOOK.md`](../RUNBOOK.md)
  §3A). That is why `LAB_DIR` defaults to `~/spdm-lab`, and a reproduction that
  ignores it is slow rather than wrong.

## 4. Measurement

- **Limit. Byte counts are deterministic and reported as single values.**
  Standing rule 2.
- **Not done. Any latency or timing figure.** Two processes on one host measure
  scheduling and I/O, not cryptography, so none is published. If one ever is, it
  arrives as a median, a p95 and a number of runs. The boot-budget model in
  [`pqc-cost.md`](pqc-cost.md) §11 has two measured terms, and the rest is
  reasoning, labelled as such.
- **Limit. Nothing here transfers to a BMC's CPU.** Everything ran on an x86-64
  laptop, and a BMC is a small ARM part — the AST2600's is a dual-core
  Cortex-A7. Byte and packet counts transfer; how long anything takes does not.
- **Limit. Every ratio is a property of a workload**, not of an algorithm. The
  post-quantum handshake ratio is
  <!--xclaim pqc_handshake_ratio_level3_meas_op_all=8.99-->8.99 with
  `--meas_op ALL` and
  <!--xclaim pqc_handshake_ratio_level3_meas_op_one_by_one=6.01-->6.01 over the
  emulator's default measurement flow, and publishing either without naming the
  flow is what makes a cost table unfalsifiable ([`pqc-cost.md`](pqc-cost.md)
  §6).
- **Limit. A computed figure is labelled computed**, beside the figure. Standing
  rule 4.
- **Limit. The MCTP packet counts come from `mctp-serial` in a QEMU guest.**
  That is DSP0253 byte stuffing, not SMBus or ASTLPC framing, so packet counts
  transfer and link bytes do not, and the MTUs other than 64 are hypotheses
  ([`fragmentation.md`](fragmentation.md)).
- **Limit. A short decode is not a short handshake.** `spdm_dump` stops at a
  certificate chain of 4,096 bytes, a limit measured rather than looked up, and
  the post-quantum chains are longer. The tools report a truncated decode as
  truncated rather than as a short count.
- **Limit. `harness/fields.py`'s capability-bit table is transcribed by hand**
  and pinned. `--check` cannot notice a bit upstream *renamed*, because a wrong
  name stays consistent with itself; [`RUNBOOK.md`](../RUNBOOK.md) §8.6 is the
  re-read after a pin moves.
- **Limit. AddressSanitizer misses an overflow from one struct member into the
  next.** Observed rather than read, and asserted by `negative/asan_demo.sh` so
  that a toolchain change turns the build red.
- ★ **Limit. `docs/negative-tests.md` §2.3 is a claim this project withdrew.**
  The sentence week ten set out to produce — *"my seeds are real messages"* —
  turned out to be false when measured against the alternative, and the losing
  numbers are committed.
- ★ **Limit. The fuzzing is three orders of magnitude short of meaning
  anything.** 11,432 executions at 9.07 per second. "No crashes" is the expected
  result and is reported as such.
- **Limit. Coverage is not correctness.** 69.7% of lines executed is 69.7% of
  lines that did not crash on one input.
- **Limit. Some published numbers are not re-derived by CI.** The fuzzing and
  coverage figures in the two entries above, and the edge counts of
  [`negative-tests.md`](negative-tests.md) §2.2, come from single local runs
  whose logs are committed, and nothing recomputes them. The census counts are
  recomputed only by running `harness/census.sh`, which needs `spdm_dump`; CI
  checks that every capture is covered, not what the census counted. Everything
  in `bench/claims.json`, and every `<!--claim-->` or `<!--xclaim-->` in a
  document, is recomputed on every push.

## 5. RATS

- **Limit. The appraisal decides freshness, integrity and version, and has no
  opinion about identity.** The `t3b_foreign` arm — a correct measurement
  presented with a certificate chain from an authority the requester was never
  told to trust — is judged **PASS** by both layers, because identity is not in
  this policy's job description. That is written beside the verdict.
- **Limit. The reference values are this project's own**, minted here and signed
  here. In a real deployment they come from the firmware publisher, and the
  `kid` field that looks decorative is how a verifier would choose between three
  of them.
- **Limit. They were minted from a capture of the very device they appraise**, so
  they cannot detect a device that was already wrong when the capture was taken,
  and two of the eight measurement blocks have no representation in the evidence
  format at all ([`threat-scope.md`](threat-scope.md)).
- **Limit. The version rule has a direction.** "Not lower than the reference"
  refuses a rollback below the reference value. It accepts a rollback that stays
  above it, and an attacker-built image that simply carries a higher number
  ([`rats-pipeline.md`](rats-pipeline.md)).
- **Limit. The `rats` job asserts that ten specific arms produce ten specific
  verdicts.** It does not assert that the policy catches anything else.
- **Not done. Revocation or rotation of reference values, or of the key that
  signs them.** That is a PKI problem, and nothing here attempts it.
- **Not done. A Relying Party.** The verdict ends as an exit code. A real one
  needs the result signed by the verifier, a bound on how long it stays fresh,
  and a decided action for FAIL and for no evidence at all — quarantine, retry,
  alert. None of them exists here.

## 6. Upstream

- **Limit. Thirty-two changes merged, and a maintainer's comment on what a
  change said on only four of them, #550, #559 and libspdm #4313 and #4377;
  on two others, #537 and #553, about where they sat.**
  `DMTF/spdm-emu` #524, #534, #526, #527 and #536 were merged between
  2026-09-28 and 2026-10-13, each as sent, and without a comment from a
  maintainer — at most a label and an approval — so the record shows what was
  accepted and not why. #527's only review was a contributor's, and #536 had none.
  `openbmc/spdm` 94773 received a −1 from an owner
  on patchset 1, for reading as AI-generated documentation that costs a
  reviewer more than it saves. The same owner said of patchset 2 that its
  instructions were unlike any other OpenBMC repository's, and patchset 3 was
  sent on 2026-09-23 in their layout
  ([`upstream/0002-openbmc-readme.md`](upstream/0002-openbmc-readme.md) §11–§12).
  It has had no review since, and its three threads are still open: on
  2026-10-12 the author chose to wait another week rather than answer them.
  #537, sent on 2026-10-13, was approved by `jyao1` on 2026-10-15 with the one
  comment: it was good, and should sit on `main` rather than on an unapproved
  pull request. That was met the same day, and `jyao1` merged it within the
  hour; #542, sent that day, was merged on 2026-10-16 without a review, and
  #545 and #546, sent on 2026-10-17, on 2026-10-19, #546 after an approval
  without a comment and #545 without a review. #548, sent on 2026-10-19, was
  merged on 2026-10-20 without a review; #550, sent that day, was revised the
  same day at the request of #532's reporter, approved that evening by that
  reporter and by a second user, and revised again on 2026-10-29 after the
  maintainer's comment of 2026-10-26, in two parts: the first asked for a
  change, which was made, and the second asked a question, answered with
  measurements and two ways forward. On 2026-11-02 he chose the first, and
  asked for four cases to be validated on both sides; a fourth version, for
  the requester's certificate too, was sent on 2026-11-03; he approved it on
  2026-11-06 and merged it on 2026-11-09. Of his two comments the day before
  the approval, one asked for an issue and a fix, sent to libspdm as #4299 and
  #4300 on 2026-11-07 and merged by him on 2026-11-09, after `steven-bellock`
  approved it without a comment; the other was answered with measurements. #551,
  candidate ③, sent on 2026-10-26 after the question it had been held for
  since 2026-10-12 was answered by measurement rather than asked, was merged
  the same day without a review. libspdm #4268, candidate 16, sent on
  2026-11-02, was merged on 2026-11-03 by `jyao1`, without a review.
  libspdm #4313, candidate 28, sent on 2026-11-11 and merged that day, drew the
  second comment on what a change said: within the hour `steven-bellock` wrote
  on its issue that the defect came from `13db5117`, not from his #3435, which
  the commit's `Fixes:` had named, and approved it. He was right; the line was
  changed and re-signed. #553, candidate 25, was sent the same evening; its
  first comment, on 2026-11-16, is its maintainer's, that the libspdm
  submodule needs to be updated. libspdm #4317, candidate 24, sent on
  2026-11-15, was approved by three reviewers without a comment on the code
  and merged on 2026-11-16. On 2026-11-17 `jyao1` reviewed #553 with changes
  requested: the root cause should be fixed, not worked around, and the
  libspdm update sent as a pull request of its own. It was sent as #554, the
  seventeenth, and he merged it that day without a review; #553 was rebased
  onto it, and the review stood until `jyao1` read it again. That evening
  `steven-bellock` approved the rebased version without a comment, and on
  2026-11-19 `jyao1` approved it, also without one, and merged it two minutes
  later, the eighteenth. That answers what the record could not say before:
  the diff approved is the one reviewed, now on #554's commit, so the
  review's first sentence was about the four red jobs, whose root cause #554
  fixed, and not about #553's change itself. On 2026-11-18 candidate 30 went to
  spdm-dump as #155, from a fork made that day; `steven-bellock` approved it
  that day without a comment, and its six checks pass. On 2026-11-21
  candidate 29 went as #556; `steven-bellock` approved it that day and
  `jyao1` merged it on 2026-11-23, both without a comment, the nineteenth.
  On 2026-11-23 candidate 33 went to DMTF's conformance suite as
  SPDM-Responder-Validator #245, from a fork made that evening;
  `steven-bellock` approved it that day and `jyao1` merged it on
  2026-11-25, both without a comment, the twentieth. On 2026-11-26 `jyao1`
  merged spdm-dump #155, without a comment, the twenty-first, and that day
  candidate 32 went as #559. On 2026-11-27 candidate 36 went as #560 and
  libspdm #4376 and #4377, and #559 had its tests added; that day
  `steven-bellock` typed libspdm #4374 a bug and assigned it to the author,
  without a comment. On 2026-11-30 `jyao1` merged #559, #560 and libspdm
  #4376, the twenty-second to the twenty-fourth, each as sent, and approved
  #4377 with a question that went that evening as libspdm #4382, with issue
  #4381; `steven-bellock` merged #4377 that day, the twenty-fifth. A second
  reviewer's question on #4382 led to a second version that three Windows
  Debug jobs rejected, out of stack, and to a third, the first again, with a
  correction; spdm-emu #561 and spdm-dump #156 followed #4382 that day.
  On 2026-12-01 `jyao1` merged #4382 as sent, the twenty-sixth, and
  `steven-bellock` approved #561 and #156; on 2026-12-02 candidate 40
  went to the conformance suite as SPDM-Responder-Validator #247. On
  2026-12-03 `jyao1` merged #561, #156 and #247, the twenty-seventh to the
  twenty-ninth, each as sent, and candidate 39 went as libspdm #4399, with
  issue #4398, which `steven-bellock` merged that evening, the thirtieth,
  as sent. On 2026-12-05 candidate 41 went to the conformance suite as
  SPDM-Responder-Validator #250, and candidate 45, found while naming 41's
  cases, as #251. On 2026-12-08 candidate 43 went as #565, with 48, found
  that day while measuring 43, as its first commit. Within the hour `jyao1`
  merged #250 and #251, the thirty-first and thirty-second, each as sent and
  without a comment, and asked on #565 why its first commit used a global
  variable; a second version, which checks inside the step's own function,
  replaced it that day.
- **Not done. Twenty-two of the fifty-two candidates were not sent as changes.**
  Thirty went as changes, three of them first as questions: candidate 4 as issue
  #533, answered on 2026-10-12, after which its assignee asked for the change,
  sent as #537; candidate 3 as issue #547 on 2026-10-19, after someone
  else had reported it on 2026-10-02 in an issue closed with the defect still
  in place; its maintainer invited the change, sent as #550 on 2026-10-20; and
  candidate 27, asked in #550's reply on 2026-11-03, which its maintainer
  called a bug and asked to have filed and fixed, sent to libspdm as issue
  #4299 and #4300 on 2026-11-07. Of
  the twenty-two, twelve are recorded only: candidate 31, found on 2026-11-17
  while measuring the libspdm update #553's maintainer asked for; 35 and
  37, found on 2026-11-26 while measuring 32 and running 34, 37 added to
  #552 on 2026-11-27; 38, found on 2026-11-30 while measuring 34's change,
  in a build that records the transcript; 42, found on 2026-12-02 in
  40's runs; 44, found on 2026-12-03 while measuring 39; 46 and 47, found
  on 2026-12-05 while reading and measuring 41; and 49 to 52, found on
  2026-12-08 while every published run was taken again at libspdm 4.0.0.
  43, found on 2026-12-03 while measuring 39, went as #565 on 2026-12-08,
  once it could be shown without a defective library, with 48, found that
  day when 43's simplest fix would have turned three configurations from
  exit 0 to exit 1; #565 was revised that day as its reviewer asked.
  41, found on
  2026-12-02 in 40's runs, went to the conformance suite as #250 on
  2026-12-05, once a Responder changed in the lab so that slot 1's chain
  does not verify had shown six of case 6's variants recording PASS checked
  against that chain; 45, found that day while naming 41's cases, went as
  #251; both merged on 2026-12-08. 39,
  found with 38, went as libspdm #4399 on 2026-12-03, with issue #4398,
  once it had been read to one function and measured in unit tests, under
  the sanitizers and end to end, and merged that evening. 40, found on 2026-11-30 while listing the
  value's copies for 34's follow-ups, went to the conformance suite as
  #247 on 2026-12-02, once a run had shown two of its cases reporting a
  signature FAIL that passes when the chain fits. 36, found with
  35 and 37 and measured to four defects in two repositories, went as
  changes on 2026-11-27: spdm-emu #560 and libspdm #4376 and #4377, the two
  to libspdm each after an issue. 34, found on 2026-11-21 while checking
  #556's description, went as libspdm #4382 on 2026-11-30, with issue
  #4381, when #4377's maintainer asked for it, and that day as spdm-emu
  #561 and spdm-dump #156 for those repositories' copies. Three more
  found on 2026-11-17 went as changes: 30, in spdm-dump, as #155 on
  2026-11-18, 33, in the conformance suite, as #245 on 2026-11-23, and 32,
  measured on 2026-11-23 to two defects and on 2026-11-26 to four, as #559
  that day. Of the other ten, one was withdrawn as never true, two had been fixed upstream before
  this project found them, one had been reported upstream since 2024 and no
  longer reproduces, one, candidate 22, was found on 2026-10-20 while testing
  #550 and went into its fourth version, merged on 2026-11-09, and one,
  candidate 23, found on 2026-10-29 while measuring the answer
  to #550's maintainer, was asked as issue #552. The second of the two fixed upstream first is candidate
  26, found on 2026-11-03 while validating #550's fourth version: libspdm
  #4257 had fixed it on 2026-10-27, and spdm-emu's libspdm is older than
  that. Candidate 24, found on 2026-11-02 while measuring candidate 16's
  cause, was measured again at libspdm's `main` and sent on 2026-11-15 as
  issue #4316 and #4317, merged on 2026-11-16. Candidate 29, found on
  2026-11-15 while testing 24, could not be reached until spdm-emu's libspdm
  had 24, which it has had since #554 on 2026-11-17; measured there, it was
  sent as #556 on 2026-11-21 and merged on 2026-11-23. Candidate 25, found on
  2026-11-02 while running spdm-emu's own command for 16, and candidate 28,
  found on 2026-11-11 in spdm-emu's own CI log, the failure 25 hides, were
  sent on 2026-11-11: 28 to libspdm as issue #4312 and #4313, approved within
  the hour and merged that day, and 25 as #553, whose first version turned four CI jobs red until spdm-emu's
  libspdm had 28, as its description said; that update went as #554, at a
  maintainer's request, and #553 was rebased onto it on 2026-11-17 and merged
  on 2026-11-19. Candidate 16's cause was found on 2026-11-02, and
  its change prepared, measured and sent the same day, as libspdm #4268, the
  first to libspdm, which merged it on 2026-11-03. One of the thirty, candidate 21, had been asked about upstream
  in 2025, in #458, an issue closed when its other half was fixed; it and
  candidate 15 were sent as #545 and #546 on 2026-10-17, and candidate 2 as
  #548 on 2026-10-19. Each of the rest is
  recorded with its evidence and the reason it was held back
  ([`upstream/README.md`](upstream/README.md)). They are evidence of reading
  closely, and are not claimed as contributions.
- **Limit. Each change was tested against the commit it was written on, and one
  of them again where it landed.** #524 against
  `spdm-emu` `16119ea`, #526, #527 and #534 against `eff07cf`, and #536
  against `8f36665`. #524 and #534 landed on exactly those commits. #526, #527
  and #536 landed by rebase on later ones, `13edd65`, `9975786` and
  `c1bdbe0`, with their bytes unchanged, and their `Tested:` runs were not
  repeated there. #537 was tested against #530's `9517beb` on `1229103`, and
  again, rebased, against `8674afe`, where it landed; #542 against `8674afe`
  too, and it landed by rebase on `423ba4e` with its bytes unchanged, where its
  runs were not repeated. #545 and #546 were tested against `376869f`, which
  was still `main` when they were sent; #545 landed on it, and #546, by rebase,
  on #545, with its bytes unchanged — the two edit different files — and its
  runs were not repeated there. #548 was tested against `ce3b513`, and landed
  by rebase on `897f13e`, the libspdm `4.0.0-rc3` sync, with its patch
  unchanged; its runs were not repeated there. #551 was tested
  against `f7fa183`, and landed on it, as `9cc8b46`. #550's first two
  versions were tested against `f7fa183`, and its third and its fourth
  against `9cc8b46`, where the fourth landed, as `30f9fc8` and `0e9d60c`, with
  its trees unchanged. libspdm #4268 was tested in `spdm-emu` `9cc8b46`, whose
  libspdm, `6cb52f2`, has the same four files the key selection involves as
  `6de8048`, the commit it is written on and where libspdm's unit tests were
  run; libspdm's `main` moved to `0df82c8` before it was sent, in none of
  those files, and its checks ran on that merge, which no build here has. It
  landed on `0f72079`, as `b068d55`, with its diff unchanged; its runs were
  not repeated there. libspdm #4300 was tested in `spdm-emu` `9cc8b46` too,
  whose libspdm, `6cb52f2`, has the same two files and sample keys as
  `c2b2573`, the commit it is written on and where libspdm's own build and
  unit tests were run; `main` had not moved when it was sent. It landed on
  `ee4199f`, one commit later, which changes two CI workflow files and
  nothing else, as `306502a`, with its diff unchanged; its runs were not
  repeated there.
  94773
  patchset 3 is against `openbmc/spdm` `32e9f8b`; upstream moves, and the gap
  it addresses may be closed by someone else first.
- **Not done. The SPDM 1.5 public-review feedback was drafted and is not
  recorded as submitted.** The window closed on 2026-08-31
  ([`upstream/spdm15-hybrid-feedback.md`](upstream/spdm15-hybrid-feedback.md)).
