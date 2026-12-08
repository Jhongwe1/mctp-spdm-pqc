# SPDM Device Attestation Lab

DMTF's SPDM reference implementation (`libspdm`, `spdm-emu`), run end to end
and turned into numbers anyone can re-check: a full requester/responder
handshake, three places to change one byte and which layer notices each, a RATS
verifier that compares the measurement with a reference value, and the cost of
post-quantum signatures on the wire.

> **Scope. This project performs protocol-level correctness validation.**
> **It is not a security assessment.**
>
> It answers "does this flow behave as specified, and what does it cost in bytes
> and round trips". It does not answer "is this system secure". What is and is
> not claimed is in [`docs/threat-scope.md`](docs/threat-scope.md); what I did
> not do is in [`docs/limitations.md`](docs/limitations.md).

![CI](https://github.com/Jhongwe1/mctp-spdm-pqc/actions/workflows/ci.yml/badge.svg?event=push)

**Upstream:** thirty-two changes merged, each byte-identical to what was sent:
eighteen to `DMTF/spdm-emu` — [#524](https://github.com/DMTF/spdm-emu/pull/524) on
2026-09-28, [#534](https://github.com/DMTF/spdm-emu/pull/534) on 10-04,
[#526](https://github.com/DMTF/spdm-emu/pull/526) on 10-05,
[#527](https://github.com/DMTF/spdm-emu/pull/527) on 10-12,
[#536](https://github.com/DMTF/spdm-emu/pull/536) on 10-13,
[#537](https://github.com/DMTF/spdm-emu/pull/537) on 10-15,
[#542](https://github.com/DMTF/spdm-emu/pull/542) on 10-16,
[#545](https://github.com/DMTF/spdm-emu/pull/545) and
[#546](https://github.com/DMTF/spdm-emu/pull/546) on 10-19,
[#548](https://github.com/DMTF/spdm-emu/pull/548) on 10-20,
[#551](https://github.com/DMTF/spdm-emu/pull/551) on 10-26,
[#550](https://github.com/DMTF/spdm-emu/pull/550) on 11-09,
[#554](https://github.com/DMTF/spdm-emu/pull/554) on 11-17,
[#553](https://github.com/DMTF/spdm-emu/pull/553) on 11-19,
[#556](https://github.com/DMTF/spdm-emu/pull/556) on 11-23,
[#559](https://github.com/DMTF/spdm-emu/pull/559) and
[#560](https://github.com/DMTF/spdm-emu/pull/560) on 11-30, and
[#561](https://github.com/DMTF/spdm-emu/pull/561) on 12-03 — eight to
`DMTF/libspdm`, [#4268](https://github.com/DMTF/libspdm/pull/4268) on 11-03,
[#4300](https://github.com/DMTF/libspdm/pull/4300) on 11-09,
[#4313](https://github.com/DMTF/libspdm/pull/4313) on 11-11,
[#4317](https://github.com/DMTF/libspdm/pull/4317) on 11-16,
[#4376](https://github.com/DMTF/libspdm/pull/4376) and
[#4377](https://github.com/DMTF/libspdm/pull/4377) on 11-30,
[#4382](https://github.com/DMTF/libspdm/pull/4382) on 12-01, and
[#4399](https://github.com/DMTF/libspdm/pull/4399) on 12-03, four to
`DMTF/SPDM-Responder-Validator`,
[#245](https://github.com/DMTF/SPDM-Responder-Validator/pull/245) on 11-25,
[#247](https://github.com/DMTF/SPDM-Responder-Validator/pull/247) on 12-03, and
[#250](https://github.com/DMTF/SPDM-Responder-Validator/pull/250) and
[#251](https://github.com/DMTF/SPDM-Responder-Validator/pull/251) on 12-08,
and two to `DMTF/spdm-dump`, [#155](https://github.com/DMTF/spdm-dump/pull/155)
on 11-26 and [#156](https://github.com/DMTF/spdm-dump/pull/156) on 12-03.
#537 began as a
design question, issue [#533](https://github.com/DMTF/spdm-emu/issues/533),
which a maintainer answered and whose assignee asked for the change; it makes
the requester and the attester sample say when a certificate chain matches no
root they were given. #542 makes `CoRimTool.py` encode every role and hash
name it already decodes; #545 lets the attester sample connect with its
defaults, #546 makes an invalid argument exit 1 rather than 0, #548 makes
`--help` list every capability the defaults set, and #551 lets `CoRimTool.py`
read the JSON its own `cbor_to_json` writes. #550 lets each certificate slot
on both sides depend on its own chain only. It began as a second design
question, issue [#547](https://github.com/DMTF/spdm-emu/issues/547), whose
maintainer invited the change, and both users the question was about approved
it the day it was sent; on 10-29 it was revised as its maintainer asked, so
that a responder that supports certificates stops when slot 0 has no chain,
and his question about the sample's key pairs was answered with measurements
and two ways to resolve it; he chose the first, asked for slots 1 and 4 to be
validated in all four combinations on both sides, and approved the fourth
version, which covers the requester's certificates as well. #4268, the
first change to libspdm, makes its sample key library sign with the default
key outside a multi-key connection, where it had made every SLH-DSA
signature with slot 4's key, so none verified; #4300 gives the requester
sample's slot 1 the chain made for it, where it read slot 0's, and was sent
at the maintainer's request with issue
[#4299](https://github.com/DMTF/libspdm/issues/4299); #4313, with issue
[#4312](https://github.com/DMTF/libspdm/issues/4312), makes a requester built
with `RECORD_TRANSCRIPT_DATA_SUPPORT` sign `FINISH` over the responder chain
of the session's slot rather than of its own slot number; #4317, with issue
[#4316](https://github.com/DMTF/libspdm/issues/4316), lets the six larger
SLH-DSA certificate chains its sample ships, 90,634 to 150,832 bytes, load at
SPDM 1.4, where a bound from before 1.4 refused them. #554 updates spdm-emu's
libspdm to a commit that has #4313 and #4317, sent as a pull request of its
own because a maintainer's review of #553 asked for it, and #553 makes the
requester exit 1 again on a failure after its `GET_ENDPOINT_INFO` step. Its
first version turned four of spdm-emu's CI jobs red: the session they run had
failed on `main` in every log GitHub still serves, with exit 0, because of the
defect #4313 fixes. Rebased onto #554, it passed all 45 checks, and both
maintainers approved it; the one whose review had requested changes merged
it. #556 lets the responder hold each of those six SLH-DSA chains as the
requester's: it had kept the requester's chain in a 65,535-byte buffer, so
mutual authentication failed with them. #245, the first change to DMTF's
conformance suite, makes one assertion of its `CHALLENGE_AUTH` cases, at SPDM
1.3 and later, log the RequesterContext the response carried, where it logged
a stack address; and #155, the first to spdm-dump, makes `spdm_dump` decode
post-quantum certificate chains again: since a June change of its own it had
stopped at the first chain above 4,096 bytes, every post-quantum one in
libspdm's samples, and exited 0. #559 makes the workflow named *Raw Public
Key* authenticate the keys it is named for: it had run a PSK session and
nothing that uses a public key, because of four defects in the two
programs; with it both provisioned keys authenticate, 1,618 messages here,
with the tests a maintainer asked about. #560, #4376 and #4377, three
changes for one candidate, the two to libspdm each after an issue, let a
connection with `ALIAS_CERT` get past the Responder's certificates, which
four defects in the two repositories had stopped; ECDSA P-384 and ML-DSA
complete here. #4382, after issue
[#4381](https://github.com/DMTF/libspdm/issues/4381), raises the SLH-DSA
tier of `LIBSPDM_MAX_CERT_CHAIN_SIZE`, which libspdm defines for builds with
transcript data, from 0x28000 to 0x40000, so that the two SLH-DSA-256f
AliasCert chains libspdm ships, 201,146 and 201,154 bytes, fit; #561 and
#156 do the same in spdm-emu's and spdm-dump's own copies of the value, and
#247 in the conformance suite's, where with such a chain 25 cases had run
only in part or not at all. #4399, with issue
[#4398](https://github.com/DMTF/libspdm/issues/4398), makes a build with
`RECORD_TRANSCRIPT_DATA_SUPPORT` read the peer's key for an `ENDPOINT_INFO`
signature with the post-quantum function when one is negotiated: it had
read it with the classical function only, so with ML-DSA no such signature
verified. spdm-emu's default flow then completes here, 2,632 messages with
ML-DSA-87, as without transcript data, and libspdm's nightly ran the two
new cases with transcript data, which passed. #250 stops the conformance
suite's case 6 from checking a Responder's signature against a certificate
chain its setup could not verify: libspdm copies a chain before it verifies
it, so with a slot whose chain does not verify, six of the case's variants
recorded 138 PASS against it; with the change that slot is not tested, and
nothing else changes. #251 numbers group 6's cases in the doc as the code
and `test.log` do. In review:
[`openbmc/spdm` 94773](https://gerrit.openbmc.org/c/openbmc/spdm/+/94773);
and spdm-emu's [#565](https://github.com/DMTF/spdm-emu/pull/565), sent on
2026-12-08 and revised that day as its reviewer asked. #565 has the
requester run its encapsulated `GET_ENDPOINT_INFO` only when the negotiated
capabilities allow it, and stop when it fails, where it had printed an
error and exited 0. A third question, issue [#552](https://github.com/DMTF/spdm-emu/issues/552),
found while measuring #550's answer, asks how the requester sample should
choose the key pair it erases; a maintainer has typed it a bug. The full record, including a −1 and what it
changed, is in [`docs/upstream/`](docs/upstream/README.md).

**On one page:** [`docs/one-pager.svg`](docs/one-pager.svg), Table 1, Figure 2
and what was and was not done on a sheet of A4, in Chinese. It is generated
from the same evidence by `harness/mkonepager.py`, and CI requires it to
still render to what is committed.

## What one changed byte does

| # | what was changed | who notices | result | status the requester printed |
|:-:|---|---|---|---|
| — | nothing (the control) | — | handshake completes | — |
| 1 | a measurement value on the device, before it is signed | nobody in SPDM; the RATS verifier does | handshake completes, verdict **FAIL** | none |
| 2a | the measurement record, in flight | the measurement signature | refused after `MEASUREMENTS` | `80020001` `VERIF_FAIL` |
| 2b | the signature, in flight | the measurement signature | refused after `MEASUREMENTS` | `80020001` `VERIF_FAIL` |
| 3 | a certificate the device serves | the device itself | no `CERTIFICATE` is ever sent | `8001000a` `ERROR_PEER` |
| 3b | whose chain it is, not its bytes | the requester's authority check | handshake completes | none — it is a warning |

<!-- capture: bench/data/w5-tamper-20260910T092621Z/t0_clean.decode.txt -->
_Table 1, condensed from [`docs/tamper.md`](docs/tamper.md). Rows 2a and 2b
print the same status for opposite reasons, and row 1 is invisible to SPDM by
design, which is why the verifier exists. SPDM 1.4,
<!--claim algorithms.negotiated.Asym=ECDSA_P384-->ECDSA P-384 with
<!--claim algorithms.negotiated.Hash=SHA_384-->SHA-384, measurements hashed with
<!--claim algorithms.negotiated.MeasHash=SHA_512-->SHA-512 — read back from
`ALGORITHMS` in the control capture rather than from the flags.
The `pqc` flavor, `spdm-emu` `5f01d2f` and `libspdm` `8a92317` (4.0.0-rc), with
this project's measurement-source patch. Captures, and every command line in
the run's manifest:
[`bench/data/w5-tamper-20260910T092621Z/`](bench/data/w5-tamper-20260910T092621Z/).
Taken again at the 4.0.0 pin, the ten verdicts are the same; rows 3 and 3b
print differently there, because of two changes this project sent upstream
from those rows ([ADR 0013](docs/decisions/0013-the-pin-moves-to-the-release.md))._

## Check it in five minutes

| to check that | time | how |
|---|---|---|
| the code runs | 10 s | the badge above, which counts the runs a push starts. The weekly `upstream` job builds other people's code and reports by notification, not on the badge. Each CI job states what it protects, and what it does not, in [`ci.yml`](.github/workflows/ci.yml) |
| the numbers are real | 90 s | `bash harness/verify_repo.sh` re-derives every published number from the committed captures, with zero tolerance. That includes the numbers on this page, which carry markers the same run checks |
| the packets are real | 60 s | the `.pcap` files under [`bench/data/`](bench/data/) are the raw captures, and each run directory has a `manifest.json` with its commands, upstream commits and file hashes |
| a tamper is still caught | 10 s | `python3 rats/appraise.py matrix --check`: ten arms, each with the verdict it must get. The `rats` CI job fails if any of them changes, row 1 of the table above included |
| I can read the protocol | 90 s | [`docs/handshake-walkthrough.md`](docs/handshake-walkthrough.md), the handshake message by message, with its numbers checked against a capture |
| I have run someone else's test suite | 60 s | [`docs/validator-report.md`](docs/validator-report.md): DMTF's conformance suite run four ways, and which of its failures were its own |
| I know where this stops | 90 s | [`docs/limitations.md`](docs/limitations.md) |

## Run it

```bash
git clone https://github.com/Jhongwe1/mctp-spdm-pqc && cd mctp-spdm-pqc

bash harness/verify_repo.sh              # ~90 s, no build: everything CI checks
python3 rats/appraise.py matrix --check  # needs opa: the ten RATS verdicts

bash harness/doctor.sh                   # prerequisites; changes nothing
bash harness/build_spdm_emu.sh pqc       # ~30 min: the pinned upstream build
bash harness/healthcheck.sh pqc          # one handshake, captured and checked
```

[`RUNBOOK.md`](RUNBOOK.md) is the step-by-step version, in Chinese, and says
what correct output looks like at every step.

---

## 1. Why I built this

SPDM lets a BMC ask a device for its firmware measurements, and it proves two
things about the answer: it came from the key the device holds, and nothing
changed it on the way. It does not say whether the measurement is the right one.
I built this lab to see that gap in real packets and real verdicts rather than
in a specification, and to measure what the post-quantum signatures that
`libspdm` gained in 2026 cost on the same link.

## 2. Architecture

Five diagrams, each answering one question. **Solid** means built here and
backed by evidence in this repository. **Dashed** means understood from the
specification or from upstream, and not built or not measured here.

### A. Who asks whom for what

```mermaid
flowchart LR
    subgraph V["Verifier, the BMC's role"]
        REQ["spdm_requester_emu<br/>checks the signatures"]
        APP["rats/appraise.py + OPA<br/>compares with reference values"]
        REQ -- "evidence" --> APP
    end
    ATT["Attester<br/>spdm_responder_emu"]
    END["Endorser<br/>this project's CA, certs/"]
    RVP["Reference Value Provider<br/>rats/mint_reference.sh"]
    RP["Relying Party<br/>scheduler, admission control"]
    REQ -- "GET_MEASUREMENTS + nonce" --> ATT
    ATT -- "MEASUREMENTS, signed" --> REQ
    END -- "root certificate, out of band" --> REQ
    RVP -- "reference values, COSE-signed" --> APP
    APP -.->|"attestation result"| RP
    style RP stroke-dasharray: 5 5
```

SPDM specifies the two arrows between the requester and the attester, and
nothing else. The Endorser and the Reference Value Provider are played by this
project's own keys; a real system uses the silicon vendor's PKI and the firmware
publisher's release metadata. There is no Relying Party: the verdict ends as an
exit code that CI asserts. [`docs/rats-roles.md`](docs/rats-roles.md)

### B. Who measures the measurer

```mermaid
flowchart TB
    ROT["Hardware root of trust<br/>immutable, measures first"]
    FW["Device firmware"]
    RSP["SPDM responder<br/>reports and signs measurements"]
    SRC["Measurement values<br/>here: a file, loaded by device/"]
    ROT -.->|"measures"| FW
    FW -.->|"runs"| RSP
    SRC -- "read at start-up" --> RSP
    style ROT stroke-dasharray: 5 5
    style FW stroke-dasharray: 5 5
```

In a real device each stage is measured by the one before it, starting from
something that cannot be changed. In this lab the chain stops at a file: the
responder reports whatever `device/` loads. That is deliberate. It makes row 1
of Table 1 easy to produce, and it is also the reason nothing here says anything
about a real root of trust.

### C. How an SPDM message reaches the other side

```mermaid
flowchart LR
    MSG["SPDM message"]
    SOCK["emulator socket<br/>MCTP-style framing"]
    AF["Linux AF_MCTP link<br/>mctp-serial, QEMU guest"]
    DOE["PCIe DOE mailbox<br/>QEMU NVMe"]
    HW["MCTP over I2C, I3C, PCIe VDM<br/>real hardware"]
    SEC["secured messages<br/>inside a session"]
    MSG --> SOCK
    MSG --> AF
    MSG --> DOE
    MSG -.-> HW
    MSG -.-> SEC
    style HW stroke-dasharray: 5 5
    style SEC stroke-dasharray: 5 5
```

Most captures use the emulator's socket, which frames messages the way MCTP
does and is not an MCTP network. Week 9 ran both arms of the post-quantum
comparison over a real Linux MCTP link, where the post-quantum handshake needs
<!--xclaim mctp_packet_ratio_level3_meas_op_all=8.29-->**8.29×** as many
packets, counted off the wire. The DOE mailbox carried one `GET_VERSION` and
nothing more. None of the arms a number rests on opens a secure session; two
committed captures do, and nothing is measured from either (section 6, the
last mistake). [`docs/transports.md`](docs/transports.md)

### D. How I check my own results

```mermaid
flowchart BT
    L1["every check is fed an input it must refuse"]
    L2["every number is re-derived from committed captures"]
    L3["tools with no shared input must agree"]
    L4["someone else's checker:<br/>DMTF's conformance suite, upstream review"]
    L5["independent security audit,<br/>formal verification"]
    L1 --> L2 --> L3 --> L4 -.-> L5
    style L5 stroke-dasharray: 5 5
```

The lower layers run on every push. The top solid layer is the only one I do
not control, and it has disagreed with me in both directions: the conformance
suite reported <!--xclaim validator_baseline_failures=8-->8 failures, of which
four were the suite's own, and an upstream reviewer found a policy my research
had concluded did not exist. The dashed layer is what a security assessment
would add.

### E. What it costs on a real server

```mermaid
flowchart LR
    BMC["BMC<br/>requester and verifier"]
    subgraph N["N attestable endpoints: GPUs, NICs, NVMe, PSUs, retimers"]
        D1["endpoint 1"]
        D2["endpoint 2"]
        DN["endpoint N"]
    end
    BMC -- "one handshake, measured here" --> D1
    BMC -.-> D2
    BMC -.-> DN
    style D2 stroke-dasharray: 5 5
    style DN stroke-dasharray: 5 5
```

<!-- capture: bench/data/w8-pqc-matrix-20260914T131557Z/A0-all.decode.txt -->

Measured per endpoint: the post-quantum handshake is
<!--xclaim pqc_handshake_ratio_level3_meas_op_all=8.99-->**8.99×** the bytes of
the classical one at NIST category 3, and a build with SLH-DSA compiled in
advertises a
<!--claim capabilities.responder.max_spdm_msg_size=163840-->163,840-byte message
buffer before any algorithm is chosen, even in its ECDSA handshakes. Not
measured: the bus round-trip time and the BMC's verification time, which is
where boot time goes. The model and what is missing from it are in
[`docs/pqc-cost.md`](docs/pqc-cost.md) §11. The multiplier is N, and on an
8-GPU server N is a few dozen.

## 3. Build and versions

Everything runs on Ubuntu 24.04 (WSL2 here). Upstream source is never copied
into this repository: [`third_party/*.pin`](third_party/) records the exact
commits, and `harness/build_spdm_emu.sh` rebuilds from them.

| flavor | `spdm-emu` / `libspdm` | used for |
|---|---|---|
| `stable` | 3.8.0 / 3.8.0 | the released-pair control |
| `pqc` | 4.0.0 (`0fbe55a` / `2a44d71`); 4.0.0-rc (`5f01d2f` / `8a92317`) until 2026-12-08 | every comparison arm, classical and post-quantum |
| `pqc-dts` | retired 2026-12-08 | the DataTransferSize sweep at 4.0.0-rc; its patch is now spdm-emu's own option |

Every arm of a comparison comes from one build, so the algorithm is the only
variable. The vendored OpenSSL is 3.5.9 at 4.0.0 and was 3.5.5 at 4.0.0-rc,
and it is the one that computes every signature; the host's own is 3.0.13
and has no ML-DSA. [ADR 0001](docs/decisions/0001-two-build-flavors.md) and
[ADR 0009](docs/decisions/0009-a-third-build-flavor.md) have the reasoning.

★ Every number on this page was measured at 4.0.0-rc, and each table says so.
On 2026-12-08 the pin moved to the 4.0.0 release and every run behind a
published table was taken again; `harness/compare_runs.py --check` compares
the two message by message, in CI, against
[`bench/remeasure.json`](bench/remeasure.json). Of 36 captures and 10
verdicts, three captures differ, each for a cause that file names, and three
of the findings that moved moved because of changes this project sent
upstream. [ADR 0013](docs/decisions/0013-the-pin-moves-to-the-release.md) has the table, and why the numbers keep their
version rather than being replaced.

## 4. What I did, and what I did not

| mine | upstream's |
|---|---|
| the tamper harness and the in-flight proxy that changes one byte | the SPDM handshake, chunking, the transcript |
| the analysers: `pcapstat.py`, `fields.py`, `pcapcount.py`, `challenge_verify.py` | the post-quantum algorithms (`libspdm` 4.0 and the OpenSSL it vendors) |
| the RATS pipeline: reference values, policy, verdict (`rats/`) | the responder validator and the fuzz targets |
| the negative suite: three advisory classes, 21 deliberately wrong implementations | `libspdm`, `spdm-emu` and `spdm-dump` themselves |
| the CI that goes red when a tampered measurement is accepted | |
| thirty-four upstream changes (thirty-two merged, two in review) and ten issues | |

The accurate verbs are "I measured it" and "I connected it up". I did not
implement SPDM, and I did not add post-quantum support.

| not done | why |
|---|---|
| implement SPDM | the value here is checking the reference implementation, not writing a second one nobody can verify |
| implement ML-DSA or ML-KEM | cryptographic primitives are for specialists; this uses the OpenSSL that `libspdm` vendors |
| change `libspdm`'s protocol logic | a patched library measures my code, not upstream's. The two patches here change where a measurement value comes from (`device/`) and make DataTransferSize settable (a separate build) |
| real hardware | no board. Emulators and QEMU throughout |
| measuring a secure session | no measured arm opens one. Two captures hold sessions, the week-1 run by accident and DMTF's conformance suite on purpose, and I measured nothing from either, so nothing is claimed about session keys or encrypted records |
| timing | two processes on one host measure scheduling, not cryptography. No latency number is published |
| side channels, fault injection | they need equipment and a method I do not have |

## 5. Measurements and evidence

Table 1 is above. Table 2 is what post-quantum authentication costs, with the
algorithm read back from the capture of every arm:

| arm | signature bytes, from the wire |
|---|--:|
| A0 ECDSA P-384 | <!--xclaim signature_bytes_ecdsa_p384_from_the_wire=96-->96 |
| A1 ECDSA P-521 | <!--xclaim signature_bytes_ecdsa_p521_from_the_wire=132-->132 |
| P1 ML-DSA-44 | <!--xclaim signature_bytes_ml_dsa_44_from_the_wire=2420-->2,420 |
| P2 ML-DSA-65 | <!--xclaim signature_bytes_ml_dsa_65_from_the_wire=3309-->3,309 |
| P3 ML-DSA-87 | <!--xclaim signature_bytes_ml_dsa_87_from_the_wire=4627-->4,627 |
| S1 SLH-DSA-SHA2-128s | <!--xclaim signature_bytes_slh_dsa_sha2_128s_from_the_wire=7856-->7,856 |

| handshake bytes, post-quantum ÷ classical | `--meas_op ALL` | `ONE_BY_ONE` |
|---|--:|--:|
| NIST category 3: ML-DSA-65 ÷ ECDSA P-384 | <!--xclaim pqc_handshake_ratio_level3_meas_op_all=8.99-->8.99× | <!--xclaim pqc_handshake_ratio_level3_meas_op_one_by_one=6.01-->6.01× |
| NIST category 5: ML-DSA-87 ÷ ECDSA P-521 | <!--xclaim pqc_handshake_ratio_level5_meas_op_all=10.91-->10.91× | <!--xclaim pqc_handshake_ratio_level5_meas_op_one_by_one=7.55-->7.55× |

_Table 2. The `pqc` flavor, `spdm-emu` `5f01d2f` and `libspdm` `8a92317`
(4.0.0-rc), one build for every arm; taken again at the 4.0.0 pin, every arm
the same message for message except S1, whose handshake completes there
(libspdm #4268, this project's) with a signature of the same length; SPDM
1.4; each arm's algorithms read back
from `ALGORITHMS`. Every arm's full command line is its `<arm>.cmdline.txt` in
[`bench/data/w8-pqc-matrix-20260914T131557Z/`](bench/data/w8-pqc-matrix-20260914T131557Z/)._

Each signature length is the difference between two message sizes, and every
one lands exactly on its FIPS 204, FIPS 205 or SEC 1 size. The certificate chain
alone grows
<!--xclaim pqc_certchain_ratio_mldsa65_vs_ecdsa384=10.18-->10.18×, and the
negotiation is byte-identical in all six groups
(<!--xclaim vca_bytes_spread_across_all_six_groups=0-->0 bytes apart). A ratio
is a property of a workload, so both measurement flows are shown. Details and
the full table: [`docs/pqc-cost.md`](docs/pqc-cost.md).

![Figure 2: bytes per handshake by algorithm](figures/fig2-pqc-cost.svg)

**The comparison is single-variable, and that is checked rather than intended.**
Arms A0 and P2 differ only in the last two lines below; everything above them is
identical in both. And the run fails if `ALGORITHMS` on the wire does not show
what the arm declared:

```diff
  controlled, identical in both arms:
    --ver 1.4 --sec_ver 1.2 --hash SHA_384 --meas_hash SHA_384 --aead AES_256_GCM
    --other_param OPAQUE_FMT_1 --key_schedule HMAC_HASH --meas_att HASH
    --meas_sum ALL --slot_count 1 --slot_id 0 --exe_conn DIGEST,CERT,CHAL,MEAS
    --exe_session NO_END --basic_mut_auth NO --mut_auth NO
    --req_asym ECDSA_P384 --req_pqc_asym NONE --meas_op ALL
- A0:  --asym ECDSA_P384  --dhe SECP_384_R1  --pqc_asym NONE       --kem NONE
+ P2:  --asym NONE        --dhe NONE         --pqc_asym ML_DSA_65  --kem ML_KEM_768  --pqc_first TRUE
```

From
[`A0-all.cmdline.txt`](bench/data/w8-pqc-matrix-20260914T131557Z/A0-all.cmdline.txt)
and
[`P2-all.cmdline.txt`](bench/data/w8-pqc-matrix-20260914T131557Z/P2-all.cmdline.txt).
Rebuild every figure from the data with `python3 harness/mkfigures.py`, and see
every cross-capture number with its derivation with
`python3 harness/check_claims.py --show`.

![Figure 1: the certificate chain, as sent](figures/fig1-certificate-chain.svg)

Other results, each with its evidence:

- **DataTransferSize** is a latency parameter that looks like a bandwidth one:
  across a 32× range, bytes move by a few percent and chunk round trips go from
  <!--xclaim dts_sweep_chunk_roundtrips_at_the_smallest=59-->59 to none.
  [`docs/pqc-cost.md`](docs/pqc-cost.md) §9,
  [Figure 3](figures/fig3-datatransfersize.svg).
- **Conformance.** Clearing one capability bit moved
  <!--xclaim validator_assertions_unlocked_by_one_capability_bit=611-->611
  assertions of DMTF's suite from not-executed to executed.
  [`docs/validator-report.md`](docs/validator-report.md).
- **RATS.** Ten arms, and the verdict for each is asserted by CI.
  [`docs/rats-pipeline.md`](docs/rats-pipeline.md).
- **Advisories.** Whether this project's own builds carry the three 2026
  `libspdm` advisories, measured five ways each: one of the two flavors does.
  [`docs/advisories.md`](docs/advisories.md).

## 6. Mistakes I made, and what they taught me

Five of them, each told as it happened: what I saw, what I thought it might be,
which guess I tested first and why, what it was, and what I do differently now.
The numbers here are history, quoted from [`LOG.md`](LOG.md), not claims CI
re-derives.

**The minimal handshake was not minimal (week 1).** `--exe_conn
DIGEST,CERT,CHAL,MEAS` should have been the smallest useful flow. It produced
1,116 packets in 53 seconds and exited 1
([the run](bench/data/healthcheck-pqc-20260811T052725Z/), kept on purpose). I
suspected the sample keys, the flag
not parsing, or something outside that flag running. I checked the parse first,
because one line of output settles it and nothing else matters if the flag did
not take. It had parsed. The cause was a second flag, `--exe_session`, whose
default runs fourteen more operations inside an encrypted session, one of which
fails on the sample keys. Set to `NO_END`, the same flow was 554 packets and
exited 0. **An exit code answers the question the program was asked, not the one
I meant**, so `harness/healthcheck.sh` now checks the capture and the log, not
only `$?`. And flag semantics come from the source, not from `--help`.

**A ratio I recorded and then withdrew (week 1).** Classical against
post-quantum came to 5.94× the bytes. The algorithms in that sentence were the
ones I had requested. So before anything else I read back what was negotiated,
from `ALGORITHMS` in both captures, because that is the claim the ratio rested
on. The negotiation was right. The comparison still was not: the classical run
spent 246 messages on errors from a measurement-index probe, and the
post-quantum decode stopped at packet 18 because the decoder has a compile-time
limit on chain size. The two captures did not contain the same operations.
**Single-variable is something you prove from both captures, not something you
intend**, and every published ratio now comes from arms whose control flags are
pinned in one list and whose negotiation is read back, or the run fails.

**The test case that separated nothing (week 9).** A document said a 177-byte
message separates the right MCTP packet formula from a plausible wrong one.
Writing a table, I computed the wrong formula's answer: `ceil(177/59)` is 3,
which is also the right one's. `59 × 3 = 177`. I suspected I had the rival
formula wrong, then that the test checked something else. Neither: the rival
was never written as code, so the test only confirmed that the right formula
gave the right answer. **A claim that two things differ has to evaluate both of
them.** The rival is now a function, the separating lengths are computed, and
every capture reports how many of its messages actually discriminate.

**The conformance suite said my responder was wrong, and the suite was wrong
(week 10).** DMTF's `SPDM-Responder-Validator` reported four `response
signature` failures. A bad signature, a capability mismatch, or a bug in the
suite. I tested none of them first. I looked for the fact that separates them,
and it was free: the cases that fail are exactly the ones that never fetch the
certificate, while fetching digests changes nothing. Then, rather than
publishing a mechanism read out of source, I rebuilt each signed transcript from
the capture and asked OpenSSL. The tool calibrates first, on the nine
connections the suite passes, and only then answers for the disputed ones.
Every one verifies. **When an instrument disagrees with the thing it measures, the
instrument is a hypothesis too**, and a calibration step is what turns a tool's
verdict into evidence.

**A census of the captures somebody chose to decode (week 12).** Seven documents
said no secure session had ever been established here, and so did the reason
one tool gave for an advisory verdict. Rewriting this README, I found a
claim's description mentioning `KEY_EXCHANGE_RSP`. I suspected the validator's
key exchanges had all aborted, as its report says for the default arm; or that
one arm had completed them; or that my evidence did not cover what I thought.
The third was cheapest to test, so I counted: 132 of 152 committed captures had
a decode, and every "no session" sentence rested on those. Decoding the other
20 found two completed sessions, one of them in the week-1 run cited above, at
SPDM 1.4 with 552 encrypted records. **A claim about "every capture" is a claim
about the captures you read.** `harness/census.sh` now reads all of them, and
`verify_repo.sh` fails if a capture is added that nothing reads.

## 7. Limitations

The short version. The long one, in six layers, is
[`docs/limitations.md`](docs/limitations.md).

- **No real device.** The responder is an emulator, its keys are files, and its
  measurement values are loaded from a file.
- **Numbers from x86, not from a BMC.** Byte and packet counts transfer.
  Performance does not, and none is published.
- **The reference values are mine.** A real verifier takes them from the
  firmware publisher, and nothing here handles their revocation or rotation.
- **The version rule has a direction.** Accepting "not lower than the
  reference" refuses a rollback below it. It accepts a rollback that stays
  above it, and an attacker-built image that simply carries a higher number.
- **No session measured, no side channels, no formal analysis.** Each is out of
  scope, and each is named where it would matter.
- **Upstream moves.** Every number is tied to the commits in `third_party/`,
  and a newer `libspdm` has to be measured again.

## 8. References

**Specifications, pinned** in [`third_party/`](third_party/) with the SHA-256
of the copy that was read:

- DMTF DSP0274, SPDM, **1.4.0** and **1.4.1**. Both, because the third advisory
  is a defect in 1.4.0's text: the `FINISH` transcript definition, which 1.4.1
  rewrote ([`docs/transcript.md`](docs/transcript.md)).
- The SPDM 1.5 post-quantum hybrid public review draft, June 2026
  ([`docs/upstream/spdm15-hybrid-feedback.md`](docs/upstream/spdm15-hybrid-feedback.md)).

**Cited for one fact each, not pinned:** DSP0236 (MCTP base) for the 64-byte
baseline transmission unit; DSP0253 (MCTP serial binding) for the framing of
the QEMU link; RFC 9334 for the RATS roles; FIPS 204 and 205 for the ML-DSA and
SLH-DSA signature sizes the wire is checked against; FIPS 203 only for ML-KEM's
security category, because no ML-KEM key exchange ever reached the wire. The
two sessions that did were ECDHE P-384.

**Upstream code**, by commit: `spdm-emu` `0fbe55a` and `libspdm` `2a44d71`
(4.0.0); the numbers above were measured at `5f01d2f` and `8a92317`
(4.0.0-rc) and taken again at these. The `stable`, `spdm-dump`, QEMU, Linux
and OPA pins are beside them in `third_party/`, with the retired `pqc-dts`.

**Advisories** against `libspdm`, each pinned at the repository advisory URL
that resolves (the global advisory database has none of them):
[DMTF-2026-0001](https://github.com/DMTF/libspdm/security/advisories/GHSA-j54w-759w-xj3m),
[DMTF-2026-0002](https://github.com/DMTF/libspdm/security/advisories/GHSA-m4wc-xmvg-369f),
and
[DMTF-2026-0003](https://github.com/DMTF/libspdm/security/advisories/GHSA-chjj-xvqx-c8w4),
the only one with a CVE, CVE-2026-61810.
[`docs/advisories.md`](docs/advisories.md) has what checking them found.

## Status

This is week 13 of a 14-week programme. The table is what exists today; the
plan is in [`docs/roadmap.md`](docs/roadmap.md), and what each week established
is in [`docs/progress.md`](docs/progress.md).

| Gate | Subject | State |
|:--|---|---|
| G0 | environment and version baseline | **complete** — [`docs/env-baseline.md`](docs/env-baseline.md) |
| G1 | full handshake, field by field | **complete** — seven message pairs, their numbers checked against a capture ([`docs/handshake-walkthrough.md`](docs/handshake-walkthrough.md)) |
| G2 | certificate chain, three tamper points | **complete** — Table 1 ([`docs/tamper.md`](docs/tamper.md)) |
| G3 | RATS verification pipeline | **complete** — Table 3 ([`docs/rats-pipeline.md`](docs/rats-pipeline.md)) |
| G4 | post-quantum cost quantification | **complete** — Table 2 and Figures 2 and 3 ([`docs/pqc-cost.md`](docs/pqc-cost.md)) |
| G5 | real transports (QEMU / AF_MCTP) | **complete** — Table 4 ([`docs/transports.md`](docs/transports.md)) |
| G6 | conformance and negative testing | **complete** — [`docs/validator-report.md`](docs/validator-report.md), [`docs/negative-tests.md`](docs/negative-tests.md), [`negative/`](negative/) |
| G7 | upstream contribution | **complete** — thirty-two changes merged (#524, #534, #526, #527, #536, #537, #542, #545, #546, #548, #551, and libspdm [#4268](https://github.com/DMTF/libspdm/pull/4268) on 2026-11-03, the first to libspdm; and on 2026-11-09 #550, sent on 2026-10-20, revised the same day at the request of #532's reporter and approved that evening by that reporter and a second user, then revised on 2026-10-29 as the maintainer asked, his second question answered with measurements, and on 2026-11-02 his choice made, with four cases to validate on both sides, for which a fourth version was sent on 2026-11-03 and approved by him on 2026-11-06; and libspdm [#4300](https://github.com/DMTF/libspdm/pull/4300), sent on 2026-11-07 at his request; and libspdm [#4313](https://github.com/DMTF/libspdm/pull/4313), sent on 2026-11-11, approved within the hour by `steven-bellock`, whose comment corrected which commit its `Fixes:` names, and merged that day; and libspdm [#4317](https://github.com/DMTF/libspdm/pull/4317), sent on 2026-11-15 so that the sample's six larger SLH-DSA certificate chains load at SPDM 1.4, approved by both maintainers and a third reviewer, and merged on 2026-11-16; and [#554](https://github.com/DMTF/spdm-emu/pull/554), the update of spdm-emu's libspdm to a commit with #4313 and #4317, sent on 2026-11-17 as a pull request of its own at the request of `jyao1`'s review of #553, measured first in the nine builds and on the 39 command lines of spdm-emu's workflows, and merged by him that day; and [#553](https://github.com/DMTF/spdm-emu/pull/553), sent on 2026-11-11, whose first version turned four CI jobs red until spdm-emu's libspdm had #4313, as its description said, reviewed with changes requested on 2026-11-17 and rebased onto #554 that day, all 45 checks passing, approved by `steven-bellock` that evening and by `jyao1` on 2026-11-19, who merged it two minutes later; and [#556](https://github.com/DMTF/spdm-emu/pull/556), candidate 29, sent on 2026-11-21 so that the responder holds the requester's longer SLH-DSA certificate chains, approved by `steven-bellock` that day and merged by `jyao1` on 2026-11-23; and [`DMTF/SPDM-Responder-Validator` #245](https://github.com/DMTF/SPDM-Responder-Validator/pull/245), candidate 33, sent on 2026-11-23, the first to DMTF's conformance suite, so that a `CHALLENGE_AUTH` case logs the RequesterContext it checks rather than an address, approved by `steven-bellock` that day and merged by `jyao1` on 2026-11-25; and [`DMTF/spdm-dump` #155](https://github.com/DMTF/spdm-dump/pull/155), candidate 30, sent on 2026-11-18, the first to spdm-dump, so that `spdm_dump` decodes post-quantum certificate chains again, approved by `steven-bellock` that day and merged by `jyao1` on 2026-11-26; and on 2026-11-30, merged by `jyao1`, [#559](https://github.com/DMTF/spdm-emu/pull/559), candidate 32, sent on 2026-11-26 so that the workflow named for raw public keys authenticates them, with the tests he had asked about, and two of candidate 36's three, [#560](https://github.com/DMTF/spdm-emu/pull/560) and libspdm [#4376](https://github.com/DMTF/libspdm/pull/4376), sent on 2026-11-27 so that a connection with `ALIAS_CERT` gets past the Responder's certificates; and libspdm [#4377](https://github.com/DMTF/libspdm/pull/4377), 36's third, approved by `jyao1` and merged by `steven-bellock` on 2026-11-30; and libspdm [#4382](https://github.com/DMTF/libspdm/pull/4382), candidate 34, sent on 2026-11-30 at `jyao1`'s request on #4377 and approved by him that day, then revised that day for a second reviewer's question, which turned three Windows jobs red, and returned to its first form with a correction, approved by `steven-bellock` that day and by that reviewer on 2026-12-01, when `jyao1` merged it; and on 2026-12-03, merged by `jyao1`, #4382's two follow-ups, [#561](https://github.com/DMTF/spdm-emu/pull/561) and [`DMTF/spdm-dump` #156](https://github.com/DMTF/spdm-dump/pull/156), sent on 2026-11-30, every check passing, and approved by `steven-bellock` on 2026-12-01, and [`DMTF/SPDM-Responder-Validator` #247](https://github.com/DMTF/SPDM-Responder-Validator/pull/247), candidate 40, the conformance suite's own copy of the value, sent on 2026-12-02 once a run had shown that with a Responder holding the SLH-DSA-256f AliasCert chain 25 of the suite's cases ran only in part or not at all, two of them reporting a signature FAIL that passes once the chain fits, and approved by `steven-bellock` that day; and libspdm [#4399](https://github.com/DMTF/libspdm/pull/4399), candidate 39, sent on 2026-12-03 so that a build with `RECORD_TRANSCRIPT_DATA_SUPPORT` verifies a post-quantum `ENDPOINT_INFO` signature, approved by both maintainers and merged by `steven-bellock` that day, its two new cases passing in libspdm's nightly run with transcript data; and the conformance suite's [#250](https://github.com/DMTF/SPDM-Responder-Validator/pull/250), candidate 41, and [#251](https://github.com/DMTF/SPDM-Responder-Validator/pull/251), candidate 45, sent on 2026-12-05 so that case 6 no longer checks a Responder's signature against a chain its setup could not verify, and so that the doc numbers group 6's cases as `test.log` does, and merged by `jyao1` on 2026-12-08), two in review — 94773, through three patchsets and a −1; and [#565](https://github.com/DMTF/spdm-emu/pull/565), candidates 43 and 48, sent on 2026-12-08 so that the requester runs its encapsulated `GET_ENDPOINT_INFO` only when the negotiated capabilities allow it, and stops when it fails, and revised that day as `jyao1` asked, without a global variable — and ten issues: three design questions, #533 and #547, each answered and turned into a change, #537 at its assignee's request and #550 at the maintainer's invitation, and [#552](https://github.com/DMTF/spdm-emu/issues/552), asked on 2026-10-29; and libspdm [#4299](https://github.com/DMTF/libspdm/issues/4299), the defect #4300 fixes, filed on 2026-11-07 as he asked, and [#4312](https://github.com/DMTF/libspdm/issues/4312), the defect #4313 fixes, filed on 2026-11-11, and [#4316](https://github.com/DMTF/libspdm/issues/4316), the defect #4317 fixes, filed on 2026-11-15, and [#4374](https://github.com/DMTF/libspdm/issues/4374) and [#4375](https://github.com/DMTF/libspdm/issues/4375), the defects #4376 and #4377 fix, filed on 2026-11-27, the first typed a bug and assigned to the author by `steven-bellock` that day and closed by #4376 on 2026-11-30, and the second assigned to the author that day too and closed by #4377 on 2026-11-30; and [#4381](https://github.com/DMTF/libspdm/issues/4381), the limit #4382 raises, filed on 2026-11-30, assigned to the author that day and closed by #4382 on 2026-12-01; and [#4398](https://github.com/DMTF/libspdm/issues/4398), the defect #4399 fixes, filed on 2026-12-03 ([`docs/upstream/`](docs/upstream/README.md)) |
| G8 | delivery and write-up | **in progress** — this README, [`docs/threat-scope.md`](docs/threat-scope.md) and [`docs/limitations.md`](docs/limitations.md) in week 12; in week 13 [`docs/one-pager.svg`](docs/one-pager.svg) and [`harness/demo.sh`](harness/demo.sh), the demo's terminal, which checks what it shows. Its dry run passed on 2026-09-30; the recording has not been made, and will not be linked here. Week 14 remains |

## How this was built

Much of the code and prose here was written with an AI coding assistant, Claude
Code, in sessions I directed. From 2026-09-10 on, a commit the assistant took
part in says so in a `Co-Authored-By:` trailer, and one of them, `010ba83`,
is missing it. The 89 commits before that date do not carry it, and its
absence there is not a claim that no assistant was involved. Three things do
not depend on trusting either of us:

- Every number is re-derived by CI from the committed captures, and every
  capture's `manifest.json` records the commands and upstream commits that made
  it.
- Facts are checked against primary sources, meaning the upstream code, the
  pinned specification PDFs and the advisory pages, and not against anyone's
  memory. `docs/roadmap.md` standing rule 7.
- `c-drills/` is the exception, on purpose. Its tests are the specification and
  its implementations are written by hand without an assistant, because they
  measure me rather than the system. `c-drills/DONE.txt` lists the finished
  ones.

Upstream projects set their own rules for AI assistance, and my first OpenBMC
change was reviewed under them; [`docs/upstream/`](docs/upstream/README.md) has
what that changed.

## Repository layout

```
harness/       build, capture, tamper, analysis, and verify_repo.sh (what CI runs)
bench/         pcapstat.py, claims.json, and data/: one directory per run, each
               with the captures and a manifest.json
rats/          reference values, the OPA policy, and the appraisal
device/        where a measurement value comes from, and the patch that reads it
certs/         this project's own three-level certificate chain and its checker
negative/      the three advisory classes as tests, against wrong implementations
transport/     real-transport glue: the MCTP link, the DOE probe, one patch
figures/       generated by harness/mkfigures.py, never drawn by hand
docs/          one document per result, decision records, upstream records, and
               one-pager.svg, generated by harness/mkonepager.py
c-drills/      eight C exercises drawn from problems this project hit
third_party/   upstream commit and document pins; no vendored source
```

## Licence

Original work here is under the licence in [LICENSE](LICENSE). `libspdm`,
`spdm-emu` and `spdm-dump` are DMTF projects under their own licences and are
referenced by commit, not copied.
