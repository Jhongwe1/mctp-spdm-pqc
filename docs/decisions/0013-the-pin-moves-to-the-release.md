# ADR 0013 — The pin moves to the release, and each published number keeps the version it was measured at

**Date:** 2026-12-08
**Status:** accepted
**Amends:** [0001](0001-two-build-flavors.md), whose `pqc` flavor was the
4.0.0 release candidate, and [0009](0009-a-third-build-flavor.md), whose flavor
this retires. **Related:** [0003](0003-provenance-manifests.md),
[0004](0004-derivations-must-reproduce.md),
[0006](0006-patching-the-pinned-tree.md),
[0008](0008-a-superseded-judgement-is-kept-as-a-control.md)

## Context

libspdm 4.0.0 was released on 2026-12-03 as `2a44d71`, and spdm-emu
(`0fbe55a`), spdm-dump (`61a557d`) and the conformance suite (`b30b76a`) were
tagged 4.0.0 the same morning. The `pqc` flavor had been pinned to spdm-emu
`4.0.0-rc` (`5f01d2f`) with libspdm `8a92317` since 2026-08-11. It did not
take `4.0.0-rc2` (2026-09-29) or `4.0.0-rc3` (2026-10-19); `LOG.md`'s entry of
2026-09-29 left the move to week 14.

Between the two pins lie 477 libspdm commits, 61 spdm-emu commits and 11
spdm-dump commits. Thirty-one of them are this project's own changes (7, 22
and 2). The
OpenSSL that libspdm vendors, and that computes every signature here, went
from 3.5.5 to 3.5.9. And `--slot_count`, which the arm runners passed, is gone
(spdm-emu `cf411f6`): since `ce3b513` an unknown argument exits 1, so on the
release every arm they start would end in its argument list. Measured: the
4.0.0 requester given `--slot_count 1` prints "invalid --slot_count" and
exits 1.

Nothing was decided before it was measured. The release was built in a
scratch clone of this repository with a lab directory of its own, and every
runner behind a published number was run on it and compared with the
published run message by message. Then the same was done here, and those runs
are committed: `bench/remeasure.json` pairs each published run with its
repetition, and `harness/compare_runs.py --check` repeats the comparison.

| published, at 4.0.0-rc | at the 4.0.0 pin | why |
|---|---|---|
| Table 2's arms A0, A1, P1, P2 and P3, each with `--meas_op ALL`, `ONE_BY_ONE` and the negotiation alone: 15 captures | the same, message for message | — |
| S1, SLH-DSA-SHA2-128s: the requester exits 1 after 42 messages | completes, in 66 messages with `ALL` and 622 with `ONE_BY_ONE` | libspdm #4268 (`b068d55`), this project's change for candidate 16. Reverted on the 4.0.0 tree, S1 stops after the same 42 messages as at the rc |
| P2 with the responder's CHUNK_CAP cleared: completes in 40 messages | exit 1 after 10: `GET_CERTIFICATE` is answered `ERROR(ResponseTooLarge)` | libspdm #4103 (`34b108c`) answers a response too large to send without chunking with that error, and `libspdm_get_response_certificate()` still sizes its portion by its own buffer rather than by what can be sent, as #3754 reported in August. Candidate 49 |
| the DataTransferSize sweep, on the `pqc-dts` flavor and its patch: 12 captures | the same, on the plain `pqc` build with spdm-emu's own `--data_transfer_size` | spdm-emu #527 (`fd75485`), the patch this repository carried, upstream |
| Table 1: the verdicts of ten cases | the same | — |
| Table 1, row 3: the requester prints `ERROR_PEER` | the responder refuses to serve: "Slot 0: certificate chain not loaded; CERT_CAP requires one" | spdm-emu #550 (`30f9fc8`), this project's change for candidate 3, the defect row 3 found |
| Table 1, row 3b: nothing is printed | "certificate chain matches no provisioned root (LIBSPDM_STATUS_VERIF_NO_AUTHORITY), continuing" | spdm-emu #537 (`423ba4e`), this project's change for candidate 4, the defect row 3b found |
| Table 1's other nine captures | 104 bytes longer, in the requester's encapsulated `DIGESTS` | `--slot_count 1` left the requester one slot; the release provisions three |

Three of the findings that moved, moved because of a change this project sent
upstream from that very finding.

## The three options

1. **Move the pin, and re-take every published number at it**: rewrite
   Tables 1 and 2, sections 10 and 12 of `docs/pqc-cost.md`, the validator
   report and the claims behind them on the new captures, in one change.
2. **Move the pin, and keep each published number bound to the captures it was
   measured on**, saying which version that was; re-measure everything at the
   new pin, commit the re-measurement, and make the agreement — and each
   disagreement, with its cause — something CI checks. The tables migrate to
   the new captures afterwards, one change each.
3. **Keep the pin at the candidate**, and add the release as a fourth flavor.

## Decision

Option 2.

## Why

Option 1 changes what sentences say. Section 12 of `docs/pqc-cost.md` exists
because SLH-DSA did not complete; section 10's finding is a handshake that the
release refuses; Table 1's row 3 describes a responder that no longer behaves
that way. Rewriting them in the same change as the pin would mix a version
change with a change of claims, and the reader would lose the one thing that
shows each claim moved for a reason: the comparison. It would also make the
pin change as large as every document it touches, which is how a README comes
to misstate its own baseline.

Option 3 breaks the rule this repository holds hardest: `third_party/*.pin`
and `flavor_emu_ref()` are the single truth about versions. Two pins for one
flavor is two truths.

Option 2 keeps every published statement true as written, because each one is
about the captures it names and those captures name their build. And it makes
"the same at 4.0.0" a check rather than a sentence: `compare_runs.py --check`
fails on a difference nobody listed, and equally on a listed difference that
goes away. That second half matters when the pin moves again: if libspdm fixes
candidate 49, the P2 row stops differing, the check fails, and the reason
written beside it has to be rewritten before anything is green.

## What follows from it

- **The pins.** `pqc` is spdm-emu 4.0.0 with libspdm 4.0.0, written from the
  build's own `BUILD_PIN.txt`. `spdm-dump` is its 4.0.0 tag, and since this
  change `harness/build_spdm_dump.sh` checks that tag out: until now it cloned
  `main` and recorded what it got, so the pin was a record of 2026-08-11 that
  no build ever enforced. `third_party/spdm-h.pin` is re-verified against
  `spdm.h` at `2a44d71`. `stable` stays at 3.8.0: spdm-emu tagged no later 3.8
  release, and `docs/advisories.md` says what that leaves unpatched.
- **`pqc-dts` is retired.** Its patch is upstream, and the sweep reproduces 12
  of 12 captures on the plain build, so a third build exists for nothing.
  `third_party/spdm-emu-pqc-dts.pin` and `transport/data-transfer-size.patch`
  stay: they are the record of how the published sweep was made.
- **The device patch is re-verified, not re-made.** Both files it touches
  changed upstream (a comment and a new parameter in `meas.c`, a CMake minimum
  and C11 in `CMakeLists.txt`), none of it near the patch's hunks. The patch
  is byte-identical; `harness/apply_device_patch.sh` records the new
  pre-patch digests after both diffs were read.
- **`--slot_count 1` leaves the controlled set.** In the ab and matrix sets it
  is measured inert on the rc build, 24 of 24 captures the same without it, and
  `verify_repo.sh` accepts older manifests with exactly that flag put back. In
  the tamper and capture flows it was not inert, which is the 104 bytes above.
- **The published runs stay what the claims, figures and tables derive from.**
  Each table's caption names the version its captures were taken at and points
  at its re-measurement. Migrating a table to the release's captures is a
  change of its own, with its prose.
- **Found on the way**, recorded in `docs/upstream/README.md`: candidate 49
  (above); a requester killed by SIGPIPE, status 141, when its responder has
  already gone (row 3 at 4.0.0); and two in the conformance suite at
  `b30b76a` — with MUT_AUTH_CAP cleared four assertions about
  `ReqBaseAsymAlg` turn from PASS to FAIL, and the flipped-signature
  calibration of `harness/run_validator.sh` no longer fails any assertion.
  The suite's numbers at the release are therefore an observation from the
  scratch clone, not a committed run: a run whose calibration fails would
  re-assert nothing, and `verify_repo.sh` re-asserts the newest one.
- **Two defects of this repository's own**, also found by the release:
  `harness/spdm_status.py` read "receive_platform_data Error - 0" as SUCCESS
  and a `0x`-prefixed status not at all, so a failed tamper case was tabled as
  SUCCESS; and the controlled-set comment counted eighteen flags among
  seventeen.

## The check that would have caught the other choice

`harness/compare_runs.py --check`, in `verify_repo.sh`. Had the tables been
moved to the new captures silently, nothing would have failed and nothing
would have said that three rows changed meaning. Had the pin moved without
re-measuring, the check would have had no second run to compare and fails on
a pair it cannot read.

## What this does not decide

- Moving each table to the release's captures. Table 2 needs only its caption
  and the S1 row; Table 1 needs rows 3 and 3b rewritten; sections 10 and 12 of
  `docs/pqc-cost.md` need rewriting around candidates 49 and 16; the
  validator report needs a calibration that works at `b30b76a` first.
- The runs not repeated here: AF_MCTP and PCI DOE need the guest kernel and
  QEMU and were not re-run; fuzz, coverage and exposure are not compared.
  Their documents keep naming the version they were measured at.
- Whether `stable` should move to a 3.8 patch release. That needs an spdm-emu
  to pair it with, and there is none.
