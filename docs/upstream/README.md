# Upstream contributions

Changes sent to the projects this lab runs, each found by running them: a
tamper case that passed when it should not have, a measurement that did not
add up, a conformance run, a build. Each link opens the review, where the
maintainers' own words are.

| Repository | merged | in review | issues filed |
|---|--:|--:|--:|
| [`DMTF/spdm-emu`](https://github.com/DMTF/spdm-emu) | 18 | 1 | 3 |
| [`DMTF/libspdm`](https://github.com/DMTF/libspdm) | 8 |  | 7 |
| [`DMTF/SPDM-Responder-Validator`](https://github.com/DMTF/SPDM-Responder-Validator) | 4 |  |  |
| [`DMTF/spdm-dump`](https://github.com/DMTF/spdm-dump) | 2 |  |  |
| [`openbmc/spdm`](https://gerrit.openbmc.org/q/project:openbmc/spdm) |  | 1 |  |
| **total** | **32** | **2** | **10** |

## Merged

| Merged | Repository | Change | What it changes | Candidate |
|---|---|---|---|:-:|
| 2026-09-28 | spdm-emu | [#524](https://github.com/DMTF/spdm-emu/pull/524) | `CoRimTool.py verify` checks the signature; it had never verified one | 7 |
| 2026-10-04 | spdm-emu | [#534](https://github.com/DMTF/spdm-emu/pull/534) | `command.h` says where the socket payload starts for each transport; for MCTP it starts one byte later than it said | 5 |
| 2026-10-05 | spdm-emu | [#526](https://github.com/DMTF/spdm-emu/pull/526) | `CoRimTool.py` exits non-zero when a command fails | 8–11 |
| 2026-10-12 | spdm-emu | [#527](https://github.com/DMTF/spdm-emu/pull/527) | `--data_transfer_size` sets the DataTransferSize the emulators advertise, at run time | 17 |
| 2026-10-13 | spdm-emu | [#536](https://github.com/DMTF/spdm-emu/pull/536) | the sample policy parses on OPA 1.0 and later | 8–11 |
| 2026-10-15 | spdm-emu | [#537](https://github.com/DMTF/spdm-emu/pull/537) | the requester and the attester sample say when a certificate chain matches no root they were given | 4 |
| 2026-10-16 | spdm-emu | [#542](https://github.com/DMTF/spdm-emu/pull/542) | `CoRimTool.py` encodes every role and hash name it already decodes | 8–11 |
| 2026-10-19 | spdm-emu | [#545](https://github.com/DMTF/spdm-emu/pull/545) | the attester sample connects, on its defaults, to the responder it ships with | 21 |
| 2026-10-19 | spdm-emu | [#546](https://github.com/DMTF/spdm-emu/pull/546) | an invalid argument exits 1 rather than 0 | 15 |
| 2026-10-20 | spdm-emu | [#548](https://github.com/DMTF/spdm-emu/pull/548) | `--help` lists every capability the defaults set | 2 |
| 2026-10-26 | spdm-emu | [#551](https://github.com/DMTF/spdm-emu/pull/551) | `CoRimTool.py` reads the JSON its own `cbor_to_json` writes | 8–11 |
| 2026-11-03 | libspdm | [#4268](https://github.com/DMTF/libspdm/pull/4268) | the sample key library signs with the default key outside a multi-key connection; it had used slot 4's, so no SLH-DSA signature verified | 16 |
| 2026-11-09 | spdm-emu | [#550](https://github.com/DMTF/spdm-emu/pull/550) | each certificate slot, on both sides, depends on its own chain only | 3, 22 |
| 2026-11-09 | libspdm | [#4300](https://github.com/DMTF/libspdm/pull/4300) | the requester sample's slot 1 reads the chain made for it, not slot 0's | 27 |
| 2026-11-11 | libspdm | [#4313](https://github.com/DMTF/libspdm/pull/4313) | with `RECORD_TRANSCRIPT_DATA_SUPPORT`, the requester signs `FINISH` over the responder chain of the session's slot | 28 |
| 2026-11-16 | libspdm | [#4317](https://github.com/DMTF/libspdm/pull/4317) | the six larger SLH-DSA chains the sample ships, 90,634 to 150,832 bytes, load at SPDM 1.4 | 24 |
| 2026-11-17 | spdm-emu | [#554](https://github.com/DMTF/spdm-emu/pull/554) | updates spdm-emu's libspdm to a commit with #4313 and #4317, as a maintainer's review of #553 asked | — |
| 2026-11-19 | spdm-emu | [#553](https://github.com/DMTF/spdm-emu/pull/553) | the requester exits 1 again on a failure after its `GET_ENDPOINT_INFO` step | 25 |
| 2026-11-23 | spdm-emu | [#556](https://github.com/DMTF/spdm-emu/pull/556) | the responder holds the requester's larger SLH-DSA chains; it had kept them in a 65,535-byte buffer | 29 |
| 2026-11-25 | SPDM-Responder-Validator | [#245](https://github.com/DMTF/SPDM-Responder-Validator/pull/245) | a `CHALLENGE_AUTH` assertion logs the RequesterContext the response carried, where it logged a stack address | 33 |
| 2026-11-26 | spdm-dump | [#155](https://github.com/DMTF/spdm-dump/pull/155) | `spdm_dump` decodes post-quantum certificate chains again; it had stopped at the first chain above 4,096 bytes and exited 0 | 30 |
| 2026-11-30 | libspdm | [#4376](https://github.com/DMTF/libspdm/pull/4376) | the requester checks each slot's chain with that slot's certificate model | 36 |
| 2026-11-30 | spdm-emu | [#559](https://github.com/DMTF/spdm-emu/pull/559) | the workflow named *Raw Public Key* authenticates the keys it is named for; it had run a PSK session | 32 |
| 2026-11-30 | spdm-emu | [#560](https://github.com/DMTF/spdm-emu/pull/560) | with libspdm #4376 and #4377, a connection with `ALIAS_CERT` gets past the Responder's certificates | 36 |
| 2026-11-30 | libspdm | [#4377](https://github.com/DMTF/libspdm/pull/4377) | the post-quantum AliasCert sample chains carry the hardware identity OID | 36 |
| 2026-12-01 | libspdm | [#4382](https://github.com/DMTF/libspdm/pull/4382) | the SLH-DSA tier of `LIBSPDM_MAX_CERT_CHAIN_SIZE` rises from 0x28000 to 0x40000, so the SLH-DSA-256f AliasCert chains fit | 34 |
| 2026-12-03 | spdm-emu | [#561](https://github.com/DMTF/spdm-emu/pull/561) | spdm-emu's copy of `LIBSPDM_MAX_CERT_CHAIN_SIZE` follows libspdm #4382 | 34 |
| 2026-12-03 | spdm-dump | [#156](https://github.com/DMTF/spdm-dump/pull/156) | spdm-dump's copy of `LIBSPDM_MAX_CERT_CHAIN_SIZE` follows libspdm #4382 | 34 |
| 2026-12-03 | SPDM-Responder-Validator | [#247](https://github.com/DMTF/SPDM-Responder-Validator/pull/247) | the suite's copy of `LIBSPDM_MAX_CERT_CHAIN_SIZE` follows libspdm #4382; with such a chain 25 cases had run only in part or not at all | 40 |
| 2026-12-03 | libspdm | [#4399](https://github.com/DMTF/libspdm/pull/4399) | with `RECORD_TRANSCRIPT_DATA_SUPPORT`, a post-quantum `ENDPOINT_INFO` signature verifies; the peer's key had been read with the classical function only | 39 |
| 2026-12-08 | SPDM-Responder-Validator | [#250](https://github.com/DMTF/SPDM-Responder-Validator/pull/250) | case 6 no longer checks a Responder's signature against a chain its setup could not verify | 41 |
| 2026-12-08 | SPDM-Responder-Validator | [#251](https://github.com/DMTF/SPDM-Responder-Validator/pull/251) | the doc numbers group 6's cases as the code and `test.log` do | 45 |

## In review

| Sent | Repository | Change | What it changes | Candidate |
|---|---|---|---|:-:|
| 2026-09-22 | openbmc/spdm | [94773](https://gerrit.openbmc.org/c/openbmc/spdm/+/94773) | a first `README.md`, which says how to build and test it and what fails on a fresh checkout | 1 |
| 2026-12-08 | spdm-emu | [#565](https://github.com/DMTF/spdm-emu/pull/565) | the requester runs its encapsulated `GET_ENDPOINT_INFO` only when the negotiated capabilities allow it, and stops when it fails | 43, 48 |

## Issues

| Filed | Repository | Issue | Subject | Outcome |
|---|---|---|---|---|
| 2026-10-03 | spdm-emu | [#533](https://github.com/DMTF/spdm-emu/issues/533) | spdm_requester_emu does not report LIBSPDM_STATUS_VERIF_NO_AUTHORITY | closed by [#537](https://github.com/DMTF/spdm-emu/pull/537) |
| 2026-10-19 | spdm-emu | [#547](https://github.com/DMTF/spdm-emu/issues/547) | spdm_responder_emu: the slot-4 chain decides whether any slot is provisioned | closed by [#550](https://github.com/DMTF/spdm-emu/pull/550) |
| 2026-10-29 | spdm-emu | [#552](https://github.com/DMTF/spdm-emu/issues/552) | spdm_requester_emu: with RSA-2048 the SET_KEY_PAIR_INFO step erases the key pair the connection uses | open |
| 2026-11-06 | libspdm | [#4299](https://github.com/DMTF/libspdm/issues/4299) | spdm_device_secret_lib_sample: the Requester's slot 1 chain is read from slot 0's file | closed by [#4300](https://github.com/DMTF/libspdm/pull/4300) |
| 2026-11-11 | libspdm | [#4312](https://github.com/DMTF/libspdm/issues/4312) | RECORD_TRANSCRIPT_DATA_SUPPORT: FINISH signature uses the Requester's slot for the Responder chain | closed by [#4313](https://github.com/DMTF/libspdm/pull/4313) |
| 2026-11-15 | libspdm | [#4316](https://github.com/DMTF/libspdm/issues/4316) | libspdm_verify_cert_chain_data() refuses a chain longer than 0xFFFF bytes at SPDM 1.4 | closed by [#4317](https://github.com/DMTF/libspdm/pull/4317) |
| 2026-11-27 | libspdm | [#4374](https://github.com/DMTF/libspdm/issues/4374) | Requester checks every slot's certificate chain with the model of ALIAS_CERT_CAP | closed by [#4376](https://github.com/DMTF/libspdm/pull/4376) |
| 2026-11-27 | libspdm | [#4375](https://github.com/DMTF/libspdm/issues/4375) | The PQC AliasCert sample chains do not carry the hardware identity OID | closed by [#4377](https://github.com/DMTF/libspdm/pull/4377) |
| 2026-11-30 | libspdm | [#4381](https://github.com/DMTF/libspdm/issues/4381) | The SLH-DSA-256f AliasCert sample chains exceed LIBSPDM_MAX_CERT_CHAIN_SIZE | closed by [#4382](https://github.com/DMTF/libspdm/pull/4382) |
| 2026-12-03 | libspdm | [#4398](https://github.com/DMTF/libspdm/issues/4398) | With `RECORD_TRANSCRIPT_DATA_SUPPORT`, a PQC `ENDPOINT_INFO` signature fails to verify | closed by [#4399](https://github.com/DMTF/libspdm/pull/4399) |

## Candidates

Fifty-two candidates were recorded, rows 8 to 11 as one. Each was re-read at
upstream's `main` and searched for upstream before anything was sent, which is
how 20 turned out to be someone else's report and 19 and 26 to be fixed
already. The outcome column is the part worth reading: what was not sent, and
why, is a decision a reviewer never sees.

| # | Where | The candidate | Outcome |
|:-:|---|---|---|
| 1 | `openbmc/spdm` | no `README.md`, and a newcomer hits five build and test blockers with nothing to say they are expected | in review as [94773](https://gerrit.openbmc.org/c/openbmc/spdm/+/94773); see [`0002`](0002-openbmc-readme.md) and [the build report](openbmc-spdm-build.md) |
| 2 | `DMTF/spdm-emu` | `--help` omits three capabilities the defaults set | merged as [#548](https://github.com/DMTF/spdm-emu/pull/548) |
| 3 | `DMTF/spdm-emu` | a slot-0 certificate read whose failure is discarded | asked as issue [#547](https://github.com/DMTF/spdm-emu/issues/547), then merged as [#550](https://github.com/DMTF/spdm-emu/pull/550) |
| 4 | `DMTF/spdm-emu` | the requester never checks `VERIF_NO_AUTHORITY` | asked as issue [#533](https://github.com/DMTF/spdm-emu/issues/533), then merged as [#537](https://github.com/DMTF/spdm-emu/pull/537) |
| 5 | `DMTF/spdm-emu` | `command.h` says the socket payload starts at the SPDM header; for MCTP it starts one byte later | merged as [#534](https://github.com/DMTF/spdm-emu/pull/534) |
| 6 | `DMTF/spdm-emu` | ① `requirements.txt` has no upper bounds and the ceiling has arrived | named in [#524](https://github.com/DMTF/spdm-emu/pull/524)'s description as the workaround a reviewer needs; not a change of its own |
| 7 | `DMTF/spdm-emu` | ② `CoRimTool.py verify` has never verified a signature, in two lines that mask each other | merged as [#524](https://github.com/DMTF/spdm-emu/pull/524); see [`0001`](0001-corim-verify.md) |
| 8–11 | `DMTF/spdm-emu` | ③ `json_to_cbor` cannot read `cbor_to_json`'s output; ④ `translate_data` hard-codes two names; ⑤ `verify` exits 0 on failure; ⑥ the sample policy does not parse on OPA 1.x | merged: ⑤ as [#526](https://github.com/DMTF/spdm-emu/pull/526) ([`0003`](0003-corim-exit-status.md)), ⑥ as [#536](https://github.com/DMTF/spdm-emu/pull/536), ④ as [#542](https://github.com/DMTF/spdm-emu/pull/542) and ③ as [#551](https://github.com/DMTF/spdm-emu/pull/551) |
| 12 | `DMTF/spdm-emu` | the sample policy does not check what it appears to check | not a defect to report: a design finding, kept where the design is discussed ([`rats-pipeline.md`](../rats-pipeline.md) §5) |
| 13 | `DMTF/spdm-emu` | `--req_asym NONE --req_pqc_asym NONE` parses, then makes every handshake impossible | not sent: of three possible fixes, the one that makes the flags mean what they say changes behaviour others may rely on — a conversation, not a patch |
| 14 | `DMTF/spdm-emu` | ~~`--cap` is parsed by the requester and never read, and echoed as if it were~~ | withdrawn: it was never true; the requester has applied `--cap` since `ef556a0` (2022) |
| 15 | `DMTF/spdm-emu` | every invalid argument exits 0 | merged as [#546](https://github.com/DMTF/spdm-emu/pull/546) |
| 16 | `libspdm`, its sample secret library, which `spdm-emu` builds | no signed operation completes with SLH-DSA on a default build | merged as libspdm [#4268](https://github.com/DMTF/libspdm/pull/4268) |
| 17 | `DMTF/spdm-emu` | `DataTransferSize` has no run-time flag | merged as [#527](https://github.com/DMTF/spdm-emu/pull/527); see [`0004`](0004-data-transfer-size.md) |
| 18 | `DMTF/spdm-emu` | the validator sample's configuration and the suite disagree in both directions | half fixed upstream without this project; the two lines that remain are not sent, because the maintainer re-syncs this array himself |
| 19 | `SPDM-Responder-Validator` | a conformance case reports FAIL for a correct signature, because it discarded the chain it fetched | fixed upstream before this project found it |
| 20 | `DMTF/spdm-emu` | `--trans NONE` with `CHUNK_CAP` cleared cannot start | already reported upstream, as [#358](https://github.com/DMTF/spdm-emu/issues/358) in 2024 |
| 21 | `DMTF/spdm-emu` | `spdm_device_attester_sample` cannot connect to the responder it ships with | merged as [#545](https://github.com/DMTF/spdm-emu/pull/545) |
| 22 | `DMTF/spdm-emu` | `spdm_requester_emu` built for a TPM responder with one slot cannot start | merged within [#550](https://github.com/DMTF/spdm-emu/pull/550) |
| 23 | `DMTF/spdm-emu` | with RSA-2048, the requester's `SET_KEY_PAIR_INFO` step erases the key pair the connection uses | asked as issue [#552](https://github.com/DMTF/spdm-emu/issues/552), open |
| 24 | `libspdm` | six of the twelve SLH-DSA parameter sets the sample ships never get past `GET_DIGESTS` | filed as libspdm [#4316](https://github.com/DMTF/libspdm/issues/4316), merged as [#4317](https://github.com/DMTF/libspdm/pull/4317) |
| 25 | `DMTF/spdm-emu` | `spdm_requester_emu` exits 0 after any failure that follows its `GET_ENDPOINT_INFO` step | merged as [#553](https://github.com/DMTF/spdm-emu/pull/553) |
| 26 | `DMTF/spdm-emu` | on one responder, a `--ver 1.2` connection after an SPDM 1.4 multi-key one fails its second session | fixed upstream before this project found it: libspdm [#4242](https://github.com/DMTF/libspdm/issues/4242) and [#4257](https://github.com/DMTF/libspdm/pull/4257) |
| 27 | `DMTF/libspdm` | the sample library reads the Requester's slot 1 from slot 0's file | filed as libspdm [#4299](https://github.com/DMTF/libspdm/issues/4299), merged as [#4300](https://github.com/DMTF/libspdm/pull/4300) |
| 28 | `DMTF/libspdm` | with `RECORD_TRANSCRIPT_DATA_SUPPORT`, the Requester signs `FINISH` over a transcript that holds its own slot's Responder chain | filed as libspdm [#4312](https://github.com/DMTF/libspdm/issues/4312), merged as [#4313](https://github.com/DMTF/libspdm/pull/4313) |
| 29 | `DMTF/spdm-emu` | the Responder's buffer for the Requester's certificate chain holds 0xFFFF bytes | merged as [#556](https://github.com/DMTF/spdm-emu/pull/556) |
| 30 | `DMTF/spdm-dump` | `spdm_dump` stops at the first certificate chain above 4,096 bytes, which is every ML-DSA and SLH-DSA chain in libspdm's sample keys, and exits 0 | merged as spdm-dump [#155](https://github.com/DMTF/spdm-dump/pull/155) |
| 31 | `DMTF/spdm-emu` | the `Responder_validator_Test` step of CI passes whatever the conformance suite records | not sent: a change needs a verdict from the suite's library, in a second repository, so it would be a question first |
| 32 | `DMTF/spdm-emu` | the workflow named for slot 0xFF runs no operation that uses the public key | merged as [#559](https://github.com/DMTF/spdm-emu/pull/559) |
| 33 | `SPDM-Responder-Validator` | assertion 6.x.8 logs the address of `requester_context`, not its value | merged as SPDM-Responder-Validator [#245](https://github.com/DMTF/SPDM-Responder-Validator/pull/245) |
| 34 | `DMTF/spdm-emu` | with `ALIAS_CERT`, the Responder chains of SLH-DSA-SHA2-256f and SHAKE-256f are longer than the 0x28000 bytes the Requester gives the Responder's chain | merged as libspdm [#4382](https://github.com/DMTF/libspdm/pull/4382) after issue [#4381](https://github.com/DMTF/libspdm/issues/4381), spdm-emu [#561](https://github.com/DMTF/spdm-emu/pull/561) and spdm-dump [#156](https://github.com/DMTF/spdm-dump/pull/156); libspdm's three unit-test copies stay at 0x28000 on purpose |
| 35 | `DMTF/spdm-emu` | the responder decides whether it needs the Requester's public key from its own default copy of the Requester's flags | not sent: read, not measured; kept out of [#559](https://github.com/DMTF/spdm-emu/pull/559) so that it stays about slot 0xFF |
| 36 | `DMTF/spdm-emu` and `DMTF/libspdm` | with `ALIAS_CERT`, no connection gets past the Responder's certificates, in four layers | merged as spdm-emu [#560](https://github.com/DMTF/spdm-emu/pull/560) and libspdm [#4376](https://github.com/DMTF/libspdm/pull/4376) and [#4377](https://github.com/DMTF/libspdm/pull/4377), after issues [#4374](https://github.com/DMTF/libspdm/issues/4374) and [#4375](https://github.com/DMTF/libspdm/issues/4375) |
| 37 | `DMTF/spdm-emu` | with SLH-DSA, the default flow fails as `f9963dc`'s message describes for the key pair it fixed | added to issue [#552](https://github.com/DMTF/spdm-emu/issues/552) |
| 38 | `DMTF/libspdm` | with `RECORD_TRANSCRIPT_DATA_SUPPORT`, `message_b` holds one certificate chain, and spdm-emu's default flow puts two in it | not sent: named in libspdm [#4382](https://github.com/DMTF/libspdm/pull/4382)'s description; whether `message_b` should hold every slot's chain is libspdm's design to judge |
| 39 | `DMTF/libspdm` | with `RECORD_TRANSCRIPT_DATA_SUPPORT` and a post-quantum signature algorithm, an `ENDPOINT_INFO` signature does not verify: `libspdm_verify_endpoint_info_signature()` reads the peer's key from its leaf certificate with the classical function only | filed as libspdm [#4398](https://github.com/DMTF/libspdm/issues/4398), merged as [#4399](https://github.com/DMTF/libspdm/pull/4399) |
| 40 | `DMTF/SPDM-Responder-Validator` | the conformance suite has its own copy of `LIBSPDM_MAX_CERT_CHAIN_SIZE`'s three tiers, 0x28000 with SLH-DSA | merged as SPDM-Responder-Validator [#247](https://github.com/DMTF/SPDM-Responder-Validator/pull/247) |
| 41 | `DMTF/SPDM-Responder-Validator` | case 6's setup discards the status of `libspdm_get_certificate`, so a chain the suite could not fetch is checked as the Responder's | merged as SPDM-Responder-Validator [#250](https://github.com/DMTF/SPDM-Responder-Validator/pull/250) |
| 42 | `DMTF/SPDM-Responder-Validator`, `DMTF/spdm-emu` or `DMTF/libspdm` | the suite's other verdicts against `spdm_responder_emu` with SLH-DSA or `ALIAS_CERT` | observed; whether it is the suite's, the emulator's or libspdm's is not yet read |
| 43 | `DMTF/spdm-emu` | a failed encapsulated `GET_ENDPOINT_INFO` is printed, and the requester goes on and exits 0 | in review as [#565](https://github.com/DMTF/spdm-emu/pull/565) |
| 44 | `DMTF/libspdm` | `test_spdm_responder` reads a file that an earlier run left in its directory | observed; whether any case depends on what an earlier run wrote is not yet read |
| 45 | `SPDM-Responder-Validator` | `doc/6.ChallengeAuth.md` numbers the SPDM 1.2+ cases 6.7 to 6.14, where the code and `test.log` number them 6.11 to 6.18 | merged as SPDM-Responder-Validator [#251](https://github.com/DMTF/SPDM-Responder-Validator/pull/251) |
| 46 | `DMTF/libspdm` | `libspdm_get_certificate()` leaves a chain that failed verification, and its size, in the caller's buffer | not sent: a caller that reads the status is not affected, and whether to clear the outputs on failure is libspdm's to judge |
| 47 | `SPDM-Responder-Validator` | the setups of groups 7, 8 and 9 stop the whole group when the chain of one slot cannot be fetched | not sent yet: [#250](https://github.com/DMTF/SPDM-Responder-Validator/pull/250)'s merge settled the shape, and 47 would ask the same of groups 7, 8 and 9 |
| 48 | `DMTF/spdm-emu` | the requester runs the encapsulated `GET_ENDPOINT_INFO` when the negotiated capabilities rule it out, and prints an ERROR line before its sessions and in each of them | in review with 43, as [#565](https://github.com/DMTF/spdm-emu/pull/565) |
| 49 | `DMTF/libspdm` | without CHUNK_CAP on both sides, a Responder answers `GET_CERTIFICATE` for a chain longer than its own DataTransferSize with `ERROR(ResponseTooLarge)` | measured, and the next to send: a regression in the release |
| 50 | `DMTF/spdm-emu` | when its responder has refused to serve, `spdm_requester_emu` exits with status 141, a signal's, without printing "Client stopped" | observed; which write raises the signal is not yet read |
| 51 | `SPDM-Responder-Validator`, or `DMTF/libspdm` | with MUT_AUTH_CAP cleared on the responder, four assertions about `ReqBaseAsymAlg` turn from PASS to FAIL at the suite's `b30b76a` | observed; whether the suite or the responder is right is not yet read |
| 52 | `SPDM-Responder-Validator` | at the suite's `b30b76a`, a `MEASUREMENTS` signature flipped in flight changes no assertion | observed; which case received the flipped response is not yet read |

## Write-ups

| | |
|---|---|
| [`0001-corim-verify.md`](0001-corim-verify.md) | `CoRimTool.py verify` does not verify — merged as [#524](https://github.com/DMTF/spdm-emu/pull/524) |
| [`0002-openbmc-readme.md`](0002-openbmc-readme.md) | a first README for `openbmc/spdm` — in review as [94773](https://gerrit.openbmc.org/c/openbmc/spdm/+/94773); §11 and §12 are what its two reviews taught |
| [`0003-corim-exit-status.md`](0003-corim-exit-status.md) | `CoRimTool.py` exits 0 when a command fails — merged as [#526](https://github.com/DMTF/spdm-emu/pull/526) |
| [`0004-data-transfer-size.md`](0004-data-transfer-size.md) | `spdm-emu` has no run-time `DataTransferSize` — merged as [#527](https://github.com/DMTF/spdm-emu/pull/527) |
| [`openbmc-spdm-build.md`](openbmc-spdm-build.md) | building `openbmc/spdm` from a fresh checkout: the five blockers behind 0002, reproduced by `harness/build_openbmc_spdm.sh` |
| [`spdm15-hybrid-feedback.md`](spdm15-hybrid-feedback.md) | feedback drafted for DMTF's public review of the SPDM 1.5 hybrid post-quantum plan; not recorded as submitted before the review closed on 2026-08-31 |

## How a change is prepared

- **Found by running.** Every candidate came out of a run here, never out of
  reading someone else's code for something to fix.
- **Checked before it is sent.** Re-read at upstream's `main`, and searched for
  upstream, as the candidates above were.
- **The target's rules, read from the target.**
  [`harness/check_upstream_commit.sh`](../../harness/check_upstream_commit.sh)
  encodes each project's `CONTRIBUTING.md` with the digest of the file it was
  read from, and says so when the file changes. DMTF asks for a DCO sign-off
  and an `Assisted-by:` line on AI-assisted work, and does not accept the
  `Co-Authored-By:` line this repository's own commits carry.
- **`Fixes:` from the function's history.** Since a maintainer corrected the
  commit libspdm #4313's `Fixes:` named, the line is written from `git log -L`
  over the function and `git log -S` on the line it restores.
- **Read back after it lands.** Each merged commit is compared with the one
  sent: its patch, its message and its author.
- **Security.** A defect that could be a vulnerability goes through
  [DMTF's Security Issue Reporting Process](https://www.dmtf.org/securityissuereporting),
  as libspdm's `SECURITY.md` asks, and not to a public issue or pull request.

## Two upstreams, two processes

| | `openbmc/spdm` | DMTF's repositories |
|---|---|---|
| review | Gerrit, `git push gerrit HEAD:refs/for/main`, with a `Change-Id` | GitHub pull request |
| agreement | an Individual CLA to LF Projects, one per person for every OpenBMC repository, sent 2026-08-04 | none; `CONTRIBUTING.md` names no CLA |
| sign-off | DCO | DCO, in the commit author's real name |
| AI assistance | a policy in review when the first change went, [`openbmc/docs` 89452](https://gerrit.openbmc.org/c/openbmc/docs/+/89452) | an `Assisted-by:` line |

The first change to OpenBMC drew a −1 on its first patchset over AI-generated
content. [`0002`](0002-openbmc-readme.md) §11 is what that changed, and §12 what
the second review did.

---

Until 2026-12-08 this page was also the working log of every review, revision
and read-back. That log is kept outside the repository now
([ADR 0014](../decisions/0014-a-document-is-written-for-its-reader.md)); its last
version here is commit `75085ce`.
