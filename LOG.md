# Engineering log

Working notes, newest last. Each technical entry uses the same five parts:

**現象** what was observed ·
**假設** what it could have been ·
**先驗哪個、為什麼** which hypothesis was tested first and on what grounds ·
**根因** what it actually was ·
**教訓** what changes as a result

The third line is the one that matters. Anyone can list what they tried.
Choosing *which* hypothesis to test first, and being able to say on what
grounds, is the difference between an entry the next reader can reuse and one
they can only re-run.

Entries marked **`TODO(me)`** are placeholders for things only I can write —
what I read, what I concluded, how the drill went. They are left blank rather
than filled with something plausible.

**The dates are the real ones.** Every heading below carries the date its work
was done, and `git log` agrees: `harness/verify_repo.sh` requires at least one
commit authored on the date of every heading in this file. Week labels — `W10`,
`W11`, `plan/W11` — name units of the schedule, not days. Two entries carried
plan-calendar dates instead until 2026-09-22 and were corrected then; the
measurement and the reasoning are in
[`docs/decisions/0012-two-calendars-and-which-one-governs.md`](docs/decisions/0012-two-calendars-and-which-one-governs.md).

---

## 2026-08-11 · Day 1 · environment baseline

### Where the work happens: WSL2, not Docker, not native Windows

**現象** Host is Windows 11. Three plausible build environments: MinGW natively,
Docker Desktop, WSL2. Docker Desktop's daemon was not running; WSL2 with
Ubuntu 24.04.4 LTS was already up, with cmake 3.28.3, gcc 13.3, make 4.3,
python3 3.12, meson, ninja and shellcheck already installed.

**假設** (a) native Windows toolchain, (b) Docker, (c) WSL2.

**先驗哪個、為什麼** (c) first, because it was the only one already
functioning and because the failure mode of the other two was known to be
expensive: libspdm's CMake presets target GCC/Linux, and Docker Desktop on
Windows runs its Linux containers *inside* WSL2 anyway, so choosing Docker as
the primary environment would add a layer without removing one.

**根因** Not a fault — a choice. Recorded because "why not Docker" is a
reasonable question and the answer needs to be on record.

**教訓** WSL2 is the interactive environment; Docker is kept as the *hermetic*
one for CI and for anyone reproducing this on a different machine. Same
scripts, two entry points. Written up as
`docs/decisions/0002-wsl-and-docker-parity.md`.

Two consequences that had to be handled rather than discovered later:

- **Build trees go on ext4, never `/mnt/c`.** Compiling OpenSSL means tens of
  thousands of small file operations, and `/mnt/c` reaches NTFS through a
  9P protocol layer. `LAB_DIR` therefore defaults to `~/spdm-lab` while the
  repository itself can live anywhere.
- **Line endings.** The repo sits on NTFS but every script is run by bash.
  `.gitattributes` forces LF before the first `git add`, because after that
  point the index has already recorded whatever it first saw.

### Gerrit was already configured — by the other project

**現象** `ssh openbmc.gerrit` returned
`Hi Chung-Wei Lan, you have successfully connected over SSH.`
`~/.ssh/config` already had the `openbmc.gerrit` host block, and an ed25519
key was in place from 2026-08-04.

**根因** A separate OpenBMC project set this up. One Gerrit identity and one
CLA cover every OpenBMC repository, so this half of the upstream preparation
was already done.

**教訓** Two things follow, and the second one is a trap that would have
surfaced months later:

1. Gerrit's full name is the legal name, and the WSL git identity matches it
   (`Chung-Wei Lan`). Good — DCO requires the `Signed-off-by` line to match.
2. **The Windows-side git identity did not match** (`Jhongwe1`, an account
   handle). Any commit authored from the Windows side of the same machine
   would carry a `Signed-off-by` that Gerrit rejects. Fixed by aligning both.
   Nothing about this failure would have pointed at its cause.

**Resolved same day.** The Individual CLA was sent to
`manager@lfprojects.org` on **2026-08-04** under the other project, and one
agreement covers every OpenBMC repository. The Gerrit account, SSH key,
`commit-msg` hook and a rehearsed `%private,wip` submission were all completed
in the same window. Dates and evidence are in
[`docs/upstream/README.md`](docs/upstream/README.md).

So the item that was supposed to be day one's urgent one — the thing with a
queue in front of it — was already finished before this project started. Worth
noticing why: the queue was not shortened, it was simply entered earlier, fo
a different reason. Gate 7's remaining risk here is entirely technical.

One detail from that setup is worth carrying because it is the same mistake
this machine made again today: signing in to Gerrit with GitHub OAuth
populated the profile's full name from GitHub rather than the legal name, and
nothing indicates the problem until a `Signed-off-by:` is rejected. An identity
written down in one place and assumed everywhere else — which is exactly what
the Windows and WSL git configurations were doing this morning.

### A clone that looks like a hang

**現象** `git clone --recurse-submodules` on spdm-emu ran for well over ten
minutes, printing `Cloning into '...openssl/wycheproof'`,
`.../krb5`, `.../boringssl`, `.../tlsfuzzer` — none of which have anything to
do with SPDM.

**假設** (a) network stall, (b) genuinely that much data.

**先驗哪個、為什麼** (b), because it was checkable in one command without
interrupting anything: `du -sh` on the target directory. If the number is
growing, it is not stalled. It was growing, and reached 2.5 GB.

**根因** The dependency tree is deeper than it looks. `spdm-emu` carries
`libspdm`; it *separately* carries `SPDM-Responder-Validator`, which carries
its own copy of `libspdm`; `libspdm` vendors OpenSSL; and OpenSSL vendors its
own test tooling. Net effect: OpenSSL is downloaded twice, along with several
large test corpora.

**教訓** Two changes. `harness/build_spdm_emu.sh` gained `--seed-from`, so the
second flavor copies the first tree instead of paying the download again —
the flavors differ only in which libspdm tag is checked out. And the runbook
now states up front what this looks like and how to tell a slow clone from a
stuck one, because "it looks stuck but is not" is exactly what a runbook is
for.

### Editing a shell script while it is running

**現象** The build reported exit status 0, but the last line of output was
`harness/build_spdm_emu.sh: line 72: or,: command not found`. Line 72 is a
comment. No binaries were produced.

**假設** (a) a quoting bug in the script, (b) file corruption, (c) something
about how the script was being read.

**先驗哪個、為什麼** (c), because (a) and (b) cannot produce *this* symptom.
A comment line cannot be executed by a correct reader under any quoting
mistake — the `#` is consumed before word splitting. The only way a comment
becomes a command is if the reader's file offset no longer corresponds to the
file's content.

**根因** Two things, compounding.

1. **bash reads a script lazily.** It reads a block, executes it, then
   continues reading from the current byte offset. The script was edited
   during the ten-minute clone, every subsequent byte shifted, and bash
   resumed mid-line — executing the tail of a comment as a command.
2. **The exit status was a lie.** The script ran as
   `bash build.sh 2>&1 | tee log`, so the pipeline's status was `tee`'s,
   which succeeded. The failure was invisible to any caller checking `$?`.

**教訓** Do not edit a script that is currently executing; wait, or copy it
first. And a pipeline's exit status is the *last* command's — checking a build
through `| tee` without `set -o pipefail` or `PIPESTATUS` reports success fo
a build that failed. That second point is worth more than the first: it is a
silent-wrong-answer class of bug, and it is the same class as the reason
`bench/data/*/manifest.json` exists.

### Things the environment cannot do, recorded now rather than discovered late

| Capability | State | Consequence |
|---|---|---|
| system OpenSSL ML-DSA | absent — 3.0.13, needs ≥ 3.5 | affects only signing our own certificate chain in W03. libspdm builds its own OpenSSL, so the handshake and the PQC work are unaffected |
| `CONFIG_MCTP` in kernel | not set — WSL2 kernel | the `AF_MCTP` transport path is unavailable; main line unaffected |
| QEMU with `spdm_port` | not installed | the QEMU transport path is unavailable; main line unaffected |
| `tshark` | not installed | not needed — capture analysis is done by `harness/pcapcount.py`, which has no dependencies and is the seed of the analysis tool this project has to write anyway |

### The minimal handshake was not minimal, and the flag that mattered was the other one

**現象** `--exe_conn DIGEST,CERT,CHAL,MEAS` — supposedly the smallest useful
attestation flow — produced **1116 packets, 61,807 bytes, 53 seconds**, and the
requester exited 1 with:

```
ERROR: libspdm_set_certificate - 80010001
ERROR: do_certificate_provising_via_spdm - 80010001
ERROR: do_session_via_spdm - 80010001
```

**假設** (a) the sample key material is incomplete, (b) `--exe_conn` was not
parsed the way I read it, (c) something outside `--exe_conn` is running.

**先驗哪個、為什麼** (b) first — one line of output settles it, and if the
argument had not taken, nothing else is worth investigating. The emulato
echoes `exe_conn - 0x0000001e`, and the header defines
`DIGEST 0x2 | CERT 0x4 | CHAL 0x8 | MEAS 0x10` = `0x1e`. Parsed correctly.
That eliminated (b) and made (c) the only hypothesis consistent with an erro
inside `set_certificate`, which is `SET_CERT` — a flag that is *not* in `0x1e`.

Reading the source rather than guessing at flags:

```c
/* spdm_requester_emu.c — the session block, entered because the
   transport is not NONE and KEY_EX is set */
if ((m_exe_session & EXE_SESSION_KEY_EX) != 0) { do_session_via_spdm(false); }
if ((m_exe_session & EXE_SESSION_PSK)    != 0) { do_session_via_spdm(true);  }
```

**根因** `--exe_session` is a second flag with its own default, and its default
is **fourteen operations**:
`KEY_EX,PSK,KEY_UPDATE,HEARTBEAT,MEAS,MEL,DIGEST,CERT,GET_CSR,SET_CERT,GET_KEY_PAIR_INFO,SET_KEY_PAIR_INFO,EP_INFO,APP`.
All of it runs inside an encrypted session that a connection-phase attestation
flow does not need at all, and `SET_CERT` within it fails on the sample key
material. Constraining `--exe_conn` while leaving `--exe_session` at its
default constrains the smaller of the two.

Measured, same `--exe_conn` both times:

| `--exe_session` | packets | bytes | duration | exit |
|---|---:|---:|---:|:--:|
| default (14 operations) | 1116 | 61,807 | 53 s | **1** |
| `NO_END` (no session established) | 554 | 20,549 | 24 s | **0** |
| `KEY_EX` (one clean session) | 578 | 30,834 | 27 s | 0 |

`NO_END` is used because the parser has no token meaning "nothing", and
`NO_END` (0x4) sets neither `KEY_EX` (0x1) nor `PSK` (0x2) — the only two flags
that cause a session to be established at all. That is a side effect of the
flag rather than its purpose, so it is commented at the point of use.

**教訓** Three, and the third is the one worth carrying:

1. Cutting the output down is the right instinct, but only if you find *every*
   knob. One default left alone doubled the capture and broke the run.
2. Read the source for flag semantics. The help text lists the names; it does
   not say that two flags gate two different phases, and it does not say which
   phase an error came from.
3. **An exit status is not a verdict.** The requester does more than the
   handshake, so its status answers a broader question than the one being
   asked. `harness/healthcheck.sh` was changed to check the evidence as well —
   error lines in the log, packet count in the capture — because "exit 0" and
   "the thing I wanted happened" are different propositions. This is the same
   failure shape as the `| tee` problem earlier today, twice in one day.

**Also recorded, and not a result.** With the same flags, the classical flow
came to 20,549 bytes and the post-quantum flow to 122,057 bytes, a ratio of
5.94×. That is an observation, not a measurement: those are the algorithms the
requester was *asked* for. What was actually *negotiated* has to be read out of
the `ALGORITHMS` response in the capture, which needs `spdm_dump`. Until that is
done the number must not be quoted. Verifying the independent variable instead
of asserting it is the entire discipline; G4 is where this becomes a result.

Stage-by-stage cost of the connection phase, from the same session:

| Up to and including | packets | bytes | delta |
|---|---:|---:|---|
| `DIGEST` | 12 | 728 | — |
| `+ CERT` | 18 | 5,824 | +6 packets, +5,096 bytes (the certificate chain) |
| `+ CHAL` | 28 | 10,712 | +10 packets, +4,888 bytes |
| `+ MEAS` | 554 | 20,549 | **+526 packets**, +9,837 bytes |

`MEAS` accounts for 526 of the 554 packets and only half the bytes: the
emulator requests measurement blocks one at a time. Open question for G1 —
whether that per-block round trip is the emulator's choice or the protocol's.

### The stable build did not compile, exactly where the decision record said it might

**現象** `stable` reached 86%, built its OpenSSL, then failed:

```
library/pci_doe_requester_lib/pci_doe_spdm_vendor_send_receive.c:63:9:
error: passing argument 11 of 'libspdm_vendor_send_request_receive_response'
       from incompatible pointer type [-Werror=incompatible-pointer-types]
```

**假設** (a) a stale CMake cache from the seeded copy, (b) a genuine API
mismatch between the pinned `libspdm` and the current `spdm-emu`.

**先驗哪個、為什麼** (b), because the error names a specific argument of a
specific function and gives its type — a stale cache produces missing files o
link errors, not a type mismatch at a named parameter. (a) would also have been
cheap to test, but the evidence already pointed one way.

**根因** `libspdm` changed the signature of
`libspdm_vendor_send_request_receive_response` between 3.8.x and 4.0.0-rc, and
current `spdm-emu` calls the new form. This is exactly the risk written into
`docs/decisions/0001` a few hours earlier as accepted — and it turned out to be
same-day rather than eventual.

Walking the submodule pointer history showed the deeper problem: **no
`spdm-emu` commit has ever pointed at libspdm 3.8.2.** The pointer moves in
steps, and 3.8.1 and 3.8.2 landed between two of them. The tags, however,
correspond exactly — `spdm-emu 3.8.0` → `libspdm 3.8.0`, `spdm-emu 4.0.0-rc` →
`libspdm 4.0.0-rc`.

**教訓** The pin belongs on the pair upstream actually tests together, not on
the component I happened to care about. ADR 0001 was revised: pin the
`spdm-emu` tag and let `libspdm` follow its submodule pointer.

The cost is real and is written down rather than glossed: **the baseline is now
libspdm 3.8.0, not 3.8.2**, so it lacks the two 2026 advisory fixes. For byte
counts and round-trip counts that is immaterial, and saying so out loud is
cheaper than being asked. If any result ever turns on behaviour that changed
between those versions, it has to be re-run against a build that has it.

Two smaller notes. The failure was *loud* — a compile error, not a wrong
number — which is the property the original decision was betting on, and the
bet paid. And writing the risk down beforehand turned a surprise into a
scheduled decision: the response was already drafted before the failure
happened.

### The decoder ran out before the handshake did

**現象** `spdm_dump` on the two captures produced wildly different amounts of
output: 554 decoded messages for the classical capture, **18** for the
post-quantum one — despite the two captures holding 554 and 590 packets. The
post-quantum decode showed no `CHALLENGE` and no `MEASUREMENTS` at all.

**假設** (a) the post-quantum handshake genuinely stopped afte
`GET_CERTIFICATE`, and exit status 0 was hiding it; (b) the decoder stopped.

**先驗哪個、為什麼** Compared packet counts first, because it needs no tools
and it discriminates cleanly: a handshake that stopped early cannot produce
590 packets when the complete one produces 554. That pointed at (b) before
reading a single line of decode output.

**根因** Printed by the decoder itself, on its last line:

```
SPDM_CHUNK_RESPONSE (Attr=0x01(LastChunk), ChunkSize=0x00000f0d)
SPDM_CERTIFICATE (SlotID=0x00, PortLen=0x000041d5, RemLen=0x00000000)
SPDM cert_chain is too larger. Please increase LIBSPDM_MAX_CERT_CHAIN_SIZE and rebuild.
```

`LIBSPDM_MAX_CERT_CHAIN_SIZE` is a **compile-time constant** in the decoder's
own libspdm. An ML-DSA-65 certificate chain exceeds it, so `spdm_dump` gives up
partway through — while the emulator that produced the capture, built from the
same libspdm commit, handles it without complaint.

**教訓** A short decode is not a short handshake, and the health check now says
so out loud instead of reporting the decoded prefix as if it were the whole
capture. More generally: three times today a tool has answered a slightly
different question than the one being asked — `tee`'s exit status, the
requester's exit status, and now the decoder's output length. The pattern is
worth more than any of the three.

### What the captures actually contain

With the negotiation read back rather than assumed, section 11 of the health
check now records this on every run:

| | classical | post-quantum |
|---|---|---|
| SPDM version offered | 1.0, 1.1, 1.2, 1.3, 1.4 | same |
| negotiated Hash | SHA-384 | SHA-384 |
| negotiated MeasHash | SHA-512 | SHA-512 |
| negotiated Asym | **ECDSA-P384** | none |
| negotiated PqcAsym | none | **ML-DSA-65** |
| negotiated KEM | none | **ML-KEM-768** |
| negotiated AEAD | AES-256-GCM | AES-256-GCM |
| **certificate chain** | **1,655 bytes** | **16,853 bytes** |
| chunk round trips | **0** | **4** |
| `SPDM_ERROR` responses | 246 × `InvalidRequset` | 1 × `LargeResponse` |

Three things follow, and the second is the interesting one.

**The independent variable is now verified.** `ML_DSA_65` and `ML_KEM_768`
appear in the `ALGORITHMS` *response*, not only in the request. Earlier today
the same comparison was recorded as an observation because only the request
was known. It is a measurement now.

**Post-quantum does not merely cost more bytes — it changes the message flow.**
A 16,853-byte certificate chain exceeds the negotiated `DataTransferSize`
(0x1200 = 4,608 bytes), so the responder answers `GET_CERTIFICATE` with
`SPDM_ERROR(LargeResponse)` and the exchange falls into SPDM's chunking
mechanism: four `CHUNK_GET`/`CHUNK_RESPONSE` round trips to deliver one
certificate. **The classical path never executes that code at all.** On a real
BMC talking MCTP over I²C, where the transfer unit is smaller still, this is
the part that would be felt — not the byte count.

**The 5.94× total-byte ratio recorded earlier is withdrawn.** Not because
either run failed, but because the two captures cannot yet be shown to contain
the same operations: the classical one spends 246 of its messages on
`InvalidRequset` responses to a measurement-index probe, and the post-quantum
one cannot be decoded past packet 18. The certificate-chain comparison above
replaces it, and is sound for a specific reason — it is one protocol field,
read from both captures, with the negotiated algorithm confirmed in each.

Open for G1: the classical run issues 263 `GET_MEASUREMENTS` and receives 246
`InvalidRequset` errors and 17 `MEASUREMENTS`. That looks like the emulato
walking measurement indices and being told most do not exist. Whether that is
the emulator's choice or something the specification implies is a question fo
the field-by-field pass, and it dominates the packet count of every capture
this project will take.

### openbmc/spdm does not build on the current Ubuntu LTS

**現象** Five successive failures, each only visible after fixing the previous
one: two missing python modules at `meson setup`, a third at `meson compile`, a
GCC internal compiler error, and a C++23 library feature the compiler's
standard library does not have.

**根因** Recorded in full in [`docs/upstream/README.md`](docs/upstream/README.md),
including the one that cost the most time: installing the generator modules
into a virtualenv is not enough, because meson resolves `python3` through
`find_program`, which searches `PATH`. Running `venv/bin/meson` without
activating the venv finds `/usr/bin/python3` and fails with the same message as
before, which reads as "the fix did not work" rather than "the fix was applied
to the wrong interpreter".

**教訓** This is the contribution. The repository has **no `README.md`**, so
every one of those five is discovered by a newcomer, one build at a time,
with nothing in the tree suggesting any of it is expected. Two candidate
patches fall straight out: a README with the prerequisites and the `PATH` trap,
and a statement of the minimum compiler version — the second supported by two
concrete failures on a mainstream distribution's default toolchain.

Also worth noting for its own sake: the ICE is in
`requester/utils/mapper.cpp`, one of the two files that has no test coverage.
That is a coincidence, but it is the kind of coincidence worth being able to
point at.

**`TODO(me)`** — 緯穎 whitepaper, *SPDM Attestation between BMC and ERoT on AI
Server* (page updated 2026-08-06). Read it in full, not the abstract. Copy the
"challenges and future directions" section here point by point, in my own
words. Then write down the connection between it and the 2026-08-04 hardware
partitioning paper: partitioning produces multi-tenancy, and multi-tenancy
produces a trust question that attestation is the answer to. Partitioning
solves isolation; attestation is how you know the isolation held.

**`TODO(me)`** — What I am least sure about right now: _______________

> Leave that line honest. In three months it is the most useful thing on this
> page, because it is evidence that the uncertainty was real at the time and
> was later resolved.

---

## 2026-08-16 · the README named a version the repo does not build

**現象** `README.md` states the `stable` flavor is libspdm 3.8.2. So do fou
places in `RUNBOOK.md`, the usage comment of `harness/build_spdm_emu.sh`, and
an INFO verdict in `harness/healthcheck.sh`. What the build actually produces
is **3.8.0** — `third_party/spdm-emu-stable.pin` records it, and
`flavor_emu_ref()` in `harness/lib/common.sh` is what puts it there.

**假設** (a) the pin is stale and the documents are right; (b) the documents
are stale and the pin is right; (c) the two describe different things and both
are right.

**先驗哪個、為什麼** (b), and it needed no build to settle. The pin file is
*generated* — `build_spdm_emu.sh` writes `BUILD_PIN.txt` from
`git rev-parse HEAD` after the checkout, and `third_party/*.pin` is a copy of
it. A generated record and a hand-written sentence cannot disagree unless the
hand-written one is wrong, because the generated one is downstream of the
thing it describes. Checking (a) would have meant a rebuild; checking (b) meant
reading one function.

**根因** ADR 0001 was revised on 2026-08-11 — pin the `spdm-emu` tag and let
`libspdm` follow its submodule pointer, instead of pinning `libspdm` directly.
The mechanism changed, the ADR and this log recorded it, and six documents that
had quoted the *old* value were never revisited. Nothing failed: the version
string appears in no assertion, so no test, no `verify_repo.sh` check and no CI
job could see it. It survived five days precisely because it was inert.

**教訓** Two, and the second is the general one.

1. When a mechanism changes, grep for the old value before closing the change.
   The ADR is not the deliverable — the documents a reader actually opens are.
2. **This repository's whole claim is that every number points at its source, so
   a number that contradicts its own source is the most expensive kind of erro
   it can carry** — more expensive than a wrong measurement, because it
   discredits the mechanism rather than one result. The failure mode is
   specific: facts that are only ever *stated* have nothing checking them,
   while facts that are *computed* are checked every run. Where the two overlap,
   the stated one is the one that rots.

Fixed here, and the correction was not only the digit. The tables now name both
`spdm-emu` and `libspdm`, because naming only the one that is not pinned is
what made the drift possible; and the cost of the pinning rule — which ADR 0001
gave as "3.8.0 lacks the two 2026 advisory fixes" — was moved into `README.md`
and `RUNBOOK.md` next to the table, rather than left in ADR 0001 for a reade
who goes looking.

**That last sentence was itself wrong, and the next entry is about that.**

---

## 2026-08-17 · the sentence I promoted was one I had not checked

**現象** Asked to confirm the previous entry rather than accept it, the first
two claims held under direct measurement: the built tree is
`spdm-emu 3.8.0 → libspdm 3.8.0` with `VERSION.md` saying so, `BUILD_PIN.txt`
is byte-identical to the committed pin, and an exact-SHA sweep of every
`spdm-emu` commit that ever moved the `libspdm` gitlink shows **3.8.1 and 3.8.2
were never pointed at, once, in the entire history.** The third claim did not
hold. I had carried "3.8.0 lacks the two 2026 advisory fixes" out of ADR 0001
and into `README.md`, and I had never checked it.

**假設** (a) the claim is right and simply undocumented; (b) the advisory years
are wrong; (c) the affected releases are wrong; (d) some combination.

**先驗哪個、為什麼** None of them, first. Before fetching anything I checked
the claim against a number already on the table from the previous hour:
**libspdm 3.8.1 is dated 2025-09-03.** A release cut in 2025 cannot contain a
fix for a 2026 advisory. That is an internal contradiction, available for the
cost of re-reading two lines, and it converted "is this true" into "how is it
false" before any download. Only then was a clone worth making — blobless,
no checkout, outside `~/spdm-lab`, so nothing that produces a result could
change as a side effect of asking a question about it.

**根因** The sentence was written from memory and never verified. What upstream
history actually shows:

| range | released | commits | security content |
|---|---|---:|---|
| 3.8.0 → 3.8.1 | 2025-09-03 | 4 | **none** |
| 3.8.1 → 3.8.2 | 2026-04-03 | 10 | **one**, `Fix security vulnerability in GET_CSR parsing code` |

Not two, not spread over both releases, and no commit message in either range
names a CVE or GHSA identifier at all. Two further things fell out that matte
more than the correction:

- **`git cherry -v 4.0.0-rc 3.8.2` marks that security commit `-`.** It is a
  backport of main-line `713e32c0` from the same day, so **4.0.0-rc has the
  fix**. "3.8.2 is not an ancestor of 4.0.0-rc" is true and would have been a
  wrong thing to conclude from: on a maintenance branch the same fix has a
  different hash by construction, and ancestry is the wrong test. Patch-id is
  the right one.
- The gap the baseline really carries is the *main line* after 3.8.0, including
  an out-of-bounds read fix in `libspdm_process_general_opaque_data_check`
  (2026-06-26). That is a more useful thing to know than the original claim,
  and it is a class this project already has a drill for.

**教訓** Three, and the third is why this entry exists at all.

1. **Ancestry is not content.** Before concluding that a branch lacks a fix,
   compare by patch-id, not by `merge-base --is-ancestor`. The cheap test
   answers a neighbouring question — the same failure shape as `tee`'s exit
   status, now the fifth instance in this log.
2. **Check for internal contradiction before reaching for the network.** A
   2025 date under a 2026 claim is free to notice and settles the direction of
   the whole investigation.
3. **Moving a claim makes it mine.** The sentence had sat in ADR 0001 for five
   days without being examined; copying it into `README.md` put it on the page
   a stranger reads first, and that is the act that made it my assertion rathe
   than an inherited one. **I wrote the previous entry — about facts that are
   only ever stated having nothing to check them — and then committed exactly
   that failure one commit later.** Knowing the failure mode is not the same as
   being immune to it, which is the argument for mechanisms over intentions and
   is the reason `prov_begin` exists. There is no equivalent mechanism fo
   prose, so the substitute is a rule: **a claim that moves to a more prominent
   place gets re-checked at the moment it moves.**

Also settled while the clone was open, because it is what ADR 0001 rests on:
**4.0.0 has not been released.** `4.0.0-rc` (2026-08-04) is still the newest
tag; `main` is at 2026-08-13. The two-flavor decision is still current, and it
now has a date attached to when that was last true.

---

## 2026-08-17 · Day 2 · the handshake, and an audit of the week before it

### Auditing week one before building on it: three mechanisms that were reporting success

**現象** Before starting the field-by-field work, a check of what week one
actually left behind. The version pins held — both build trees are byte-identical
to their committed `.pin` files, and `stable` genuinely has no `--pqc_asym`. But
three mechanisms were found to be answering a different question than the one
they appeared to answer, and all three were reporting success while doing it:

1. `manifest.json` in all three committed runs lists `<arm>.req.log` and
   `<arm>.rsp.log` with a SHA-256 each. `.gitignore` line 55 is `*.log`. **Those
   twelve files were never in the repository.**
2. `repo_dirty` reads `true` in every manifest this project has produced,
   including runs from a clean checkout.
3. `third_party/` pinned two emulator builds and **not `spdm-dump`** — through
   which every statement about what was *negotiated* is read.

**假設** For (1): (a) the files were deleted after the run, (b) they were neve
added, (c) an ignore rule excluded them. For (2): (a) the tree really was dirty
every time, (b) the check runs at the wrong moment.

**先驗哪個、為什麼** For (1), `git check-ignore -v` on one of the files, because
it names the rule and the line number in a single command and distinguishes all
three hypotheses at once — a deleted file and an unadded file both produce no
output. It printed `.gitignore:55:*.log`.

For (2), read `prov_begin` rather than experiment, because a mechanism that has
produced the same answer on every run it has ever performed is more likely to be
structurally incapable of the other answer than to have encountered the same
condition every time. `mkdir -p "$PROV_RUN_DIR"` sits above the `git status`
call. **The directory it creates is what makes the tree dirty.**

**根因** Three different failures with one shape: a check placed where it cannot
fail. The ignore rule outranked the manifest, and no code compared them. The
dirty check ran after the thing that dirties. The decoder was outside the set of
things considered "upstream" because it is a reader rather than a producer, and
nobody had written down that a reading is part of a result.

**教訓** Four, and the last one is the general one.

1. **An ignore rule is not allowed to outrank a manifest.** `verify_repo.sh` now
   checks that every artifact a manifest attests to is present *and tracked*.
   Writing that check first is what found all twelve; a fix without it would
   have restored the files and left the hole.
2. **A field that cannot take more than one value is not an observation**, and
   it is worse than an absent field because a reader cannot tell the difference.
3. **A result's provenance includes the tools that read it**, not only the ones
   that produced it. `spdm-dump.pin` exists now.
4. **Auditing is cheapest immediately before building on something, and it is
   never the thing you planned to do that morning.** All three of these were
   invisible while everything was green, and all three would have been carried
   into every result this project produces afterwards. The trigger that found
   them was not suspicion — it was the ordinary act of asking, before adding a
   fifth run directory, what the first three actually contained.

### Determining a third-party binary's compile-time constant without rebuilding it

**現象** `spdm_dump` gives up partway through a post-quantum capture:
`SPDM cert_chain is too larger. Please increase LIBSPDM_MAX_CERT_CHAIN_SIZE and
rebuild.` `README.md` already recorded this as the decoder's compile-time
constant being too small. What it did not say is *what the constant is*, which
decides whether this is a limitation or a task.

**假設** From `libspdm/include/library/spdm_lib_config.h`, the macro can only be
one of three values: `0x1000` (4,096) with no post-quantum signature support
compiled in, `0x8000` (32,768) with ML-DSA, `0x28000` with SLH-DSA. The chain it
fails on is 16,853 bytes — **which `0x8000` would hold with room to spare.** So
either (a) the build has no ML-DSA support and the limit is 4,096, or (b) the
limit is larger and something else is failing.

**先驗哪個、為什麼** Neither by rebuilding, which is twenty minutes and changes
the thing being measured. `spdm_dump.c:850` compares the **size of a
`--rsp_cert_chain` file** against the macro *before parsing it*, and prints the
same message. That is an oracle: feed it files of known size and the constant
falls out of where the answer changes. Twenty probes, bisection from 1 to 2^20,
no rebuild and no patch.

```
  4096 bytes (0x1000)  accepted
  4097 bytes (0x1001)  REJECTED
```

**根因** `LIBSPDM_MAX_CERT_CHAIN_SIZE` is **4,096** in this build — the branch
taken when no post-quantum signature algorithm is compiled in. And
`spdm-emu-pqc`, which produced the capture and handles the same chain without
complaint, is built from **the same libspdm commit**. The difference is build
configuration, not version.

> ★ **Half false, corrected 2026-11-18.** The value is right; the branch is
> not. libspdm `8a92317` defines the macro only under
> `LIBSPDM_RECORD_TRANSCRIPT_DATA_SUPPORT`, which is 0, since `f0950fc8`, so
> the 4,096 is `spdm_dump.h`'s own fallback, from spdm-dump `f8a19b4`; and
> all fifteen ML-DSA and SLH-DSA support macros are 1. A version of
> spdm-dump, not its configuration; the fix went as `DMTF/spdm-dump` #155.
> `LOG.md` for 2026-11-18 has how it was found.

**教訓** Two.

1. **An input-validation check is a measuring instrument.** Anything that
   compares a caller-supplied quantity against an internal constant and reports
   the comparison will tell you the constant, and this one did it in eight
   seconds of shell. It is worth looking for that shape before reaching for a
   rebuild — a program that validates its inputs is a program that answers
   questions about itself.
2. **"Cannot" and "is not configured to" are different sentences**, and the
   README was carrying the first while the second was true. The correction is
   not cosmetic: one is a limitation to be documented in `limitations.md`, the
   other is a task with a known fix. `build_spdm_dump.sh` now runs the same
   bisection after every build, so the number is produced rather than
   remembered.

### The independent variable had two halves and only one was pinned

**現象** The post-quantum run of 2026-08-11 set `--pqc_asym ML_DSA_65` and its
`ALGORITHMS` response confirms `PqcAsym=ML_DSA_65`. Read one field further:
**`ReqPqcAsym=0x0004(ML_DSA_87)`**.

**假設** (a) a decoder artefact, (b) the responder ignored the request,
(c) `ReqPqcAsym` is negotiated separately and was never constrained.

**先驗哪個、為什麼** (c), by reading `--help` for a flag that would constrain it,
because if such a flag exists the question is answered and if it does not,
(a) and (b) are worth investigating. `--req_pqc_asym` exists, defaults to
`ML_DSA_44,ML_DSA_65,ML_DSA_87`, and was not passed.

**根因** SPDM authenticates in **two directions** and negotiates the algorithm
for each independently. `--pqc_asym` constrains the responder's signature;
`--req_pqc_asym` constrains the requester's. That capture therefore holds a
responder signing with ML-DSA-65 and a requester signing with ML-DSA-87 — while
the classical arm it would be compared against has a requester signing with
RSAPSS-3072. The requester's own certificate chain is **3,794 bytes** in the
classical arm, which is more than twice the responder's 1,655. Two arms whose
requester-side algorithm differs cannot be subtracted from each other.

**教訓** This is the same failure as the withdrawn 5.94× ratio, one week later,
and **it is hiding one layer deeper**. That one was "the number came from what
was requested rather than what was negotiated", and the fix was to read the
`ALGORITHMS` response. This one *was* read out of the `ALGORITHMS` response —
from the wrong field. So:

> **Verifying the independent variable means enumerating it, not spot-checking
> it.** "I confirmed the algorithm" is not a claim about a system with two
> independently negotiated algorithms. Every arm in `harness/capture.sh` now
> pins both directions, and `harness/fields.py` reports both whether or not
> anyone asks.

The general form is worth keeping: **when a check passes, ask what else is in
the same category as the thing you checked.** One `ReqAsym` row on the same
table would have shown this on 2026-08-11.

### 526 of 554 packets, and an open question closed from a source comment

**現象** The "minimal" handshake is 554 packets. 263 of them are
`GET_MEASUREMENTS`, 246 are `SPDM_ERROR(InvalidRequset)`, and 17 are
`MEASUREMENTS`. `LOG.md` left this open on 2026-08-11: is the per-block round
trip the emulator's choice or the protocol's?

**假設** (a) the protocol requires one request per measurement block, (b) the
emulator does it that way and there is a flag, (c) the responder is answering
badly.

**先驗哪個、為什麼** (b), by reading `spdm_requester_measurement.c` — because if
a flag exists it is one `--help` line away, and because (a) is a claim about
DSP0274 that would cost an hour of specification reading to settle either way.
Read the implementation first; it either names the alternative or rules it out.

**根因** Three causes stacked, and separating them is the whole answer:

- **The two-pass structure is required by the specification.** The source
  comment says why: *"In SPDM 1.2 spec, the L1/L2 will be reset in case of
  MEASUREMENT error. That impacts 1-by-1 calculation… The solution is: get the
  existing measurement list, then query measurement one by one."* A requeste
  building a signed transcript has to learn which indices exist before it
  starts, and the discovery pass is the one that absorbs the errors.
- **Walking the index space is the emulator's choice.** `--meas_op ALL` sends
  `MeasurementOperation = 0xFF` and gets every block in one message.
- **The early exit never fires because of the sample data.** Both loops break
  when they have collected `TotalNumberOfMeasurements` blocks. The eight that
  exist are `0x01–0x04, 0x10, 0x11, 0xFD, 0xFE`, and the last is `0xFE`.

Measured: `--meas_op ALL` gives **30 packets** instead of 554. And summing
`MeasurementRecordLength` over the eight indices under `ONE_BY_ONE` gives
**528 bytes**; the single `ALL` response carries a record of **528 bytes**.
**263 round trips and 1 round trip deliver the same measurement bytes.**

**教訓** Two.

1. **"Is this the protocol or the implementation" is answered by reading the
   implementation, not the specification.** The implementation names the
   specification's constraint where it is subject to one — this comment cites
   the SPDM 1.2 transcript rule directly — and where it does not, the behaviou
   is its own. Reading DSP0274 first would have found the L1/L2 rule and still
   not explained the 246 errors.
2. **A question left open in a log is an asset, not a debt**, provided it is
   written where it will be seen again. This one was closed by a source comment
   found while looking for something else, six days later, and the only reason
   it got closed is that it was written down as a question rather than
   dissolved into "measurements are slow".

### Two claims in this week's plan that the capture refutes

**現象** The plan for this week carries two facts marked as re-checked:
`CHUNK` is not in either side's default capabilities, and offering several
algorithms per group makes `NEGOTIATE_ALGORITHMS` larger. Both are wrong.

**假設** For `CHUNK`: (a) the plan is right and the capture is being misread,
(b) the plan's source is wrong, (c) the default changed between versions.

**先驗哪個、為什麼** (a) first, and cheaply: the post-quantum capture performs
four `CHUNK_GET`/`CHUNK_RESPONSE` round trips. **Chunking is not reachable
unless both sides negotiated `CHUNK_CAP`**, so behaviour that already happened
settles a question about capability bits without decoding anything. That
eliminated (a) before any bit was inspected.

**根因** `spdm_emu.c:115`'s `--help` string is hand-written and
`key.c:25`'s default is a hand-written initialiser, and nothing checks that they
agree. Requester defaults omit `CHUNK` and `EP_INFO_SIG` from the text;
responder defaults omit those two and `MEL`. `CHUNK_CAP` is set on **both**
builds, 3.8.0 included.

The second claim fell to a measurement rather than an argument. One arm offering
a single algorithm per group, against the stock arm offering two to four:
`NEGOTIATE_ALGORITHMS` is **56 bytes in both**, byte for byte the same `Length`
field, differing only in the values of fixed-width bitmasks. What does change
the size is a whole group being dropped (`--dhe NONE`: one fewe
`AlgStructure` table, 4 bytes) and the protocol version (1.3 is 48 bytes; 1.4's
two extra tables are the difference, while `PQCAsymAlgo` was carved out of
reserved space and cost nothing).

**教訓** Two, and the second is why this entry is not just a correction.

1. **`--help` is documentation, and documentation is a stated fact.** The wire
   is a computed one. Where they disagree the wire wins, and this is the third
   time this project has been caught by the same distinction — after the
   `--exe_session` default and the libspdm version number. The rule that follows
   is narrow and usable: **a default value read from help text is a hypothesis.**
2. **The plan's assumption about message size was reasonable and still wrong**,
   and the difference between "offering more costs bytes" and "offering more
   costs certainty" is the difference between optimising the wrong thing and the
   right one. The cost of offering everything you support is that **you do not
   know what you are using until you read the response** — which is not a
   bandwidth problem and cannot be fixed by trimming flags.

### The documentation mechanism, and proving it turns red

**現象** `docs/handshake-walkthrough.md` is a document made almost entirely of
stated facts — 84 numbers read out of captures. Two entries in this log, one day
apart, are about stated facts going wrong.

**假設** Not a fault to diagnose; a design choice with three options: write the
numbers and re-check them by hand periodically; generate the whole document from
the captures; or write the document by hand and have a machine check its
numbers.

**先驗哪個、為什麼** The third, because the first is exactly the discipline this
project has twice failed to sustain, and the second discards the reason to write
a walkthrough at all. **The value of this document is the sentences, not the
tables**, and a generator would produce the tables and none of the sentences.

**根因** — **教訓** Every number in the document is marked up as
`<!--claim key=value-->`, invisible when rendered, and `harness/fields.py
--check` re-derives it from the decode file the section names. `verify_repo.sh`
runs it; CI runs `verify_repo.sh`. 84 claims across five captures.

Three things this was made to fail on before being trusted, because **green is
worth nothing until it has been shown it can go red**:

| broken deliberately | result |
|---|---|
| a byte count changed from 528 to 529 | `FAIL: document says 529, capture says 528` |
| a claim naming a field the tool does not compute | `FAIL: 'measurements.mode' is not a field this tool computes` |
| the capture path pointed at a file that does not exist | `FAIL: capture not found` |

The second matters most: without it, a claim could be satisfied by inventing a
field name, and the mechanism would be theatre.

And the limits are written into §10 of the document itself, because **a check
trusted beyond its reach is worse than no check**. The capability-bit names are
transcribed from a header by hand, so a renamed bit would stay self-consistent
and pass. Most of the offsets come from struct definitions rather than from the
wire — three messages have been confirmed byte for byte, and the document says
which three.

**`TODO(me)`** — 緯穎 whitepaper, still unread. Carried from Day 1 deliberately
rather than quietly dropped.

**`TODO(me)`** — `c-drills` D1 and D3. D3 has been outstanding since week one and
`DONE.txt` is still empty. The drills measure whether C can still be written
correctly with no compiler to ask, which is a thing that decays silently and
which nothing else in this repository would notice. **A week where the project
track ran a week ahead and the drill track ran a week behind is the shape of the
risk, not an accident of scheduling.**

**`TODO(me)`** — What I am least sure about right now: _______________

---

## 2026-08-28 · Day 3 · the offsets, and the field nobody quoted

Eleven days after Day 2. The project track resumed where it stopped; the drill
track had not moved, which is the risk Day 2 wrote down and then demonstrated.

### A field that was wrong for eleven days inside a tool that checks 84 facts

**現象** While building the layout reconstruction below, `message_bytes.total`
for the walkthrough capture read **15,803**. That number is supposed to exclude
transport framing. `harness/pcapcount.py` reports the same capture as **11,441**
bytes *including* framing. A total that excludes something cannot exceed the
total that includes it.

**假設** (a) the hex dump repeats some bytes, (b) `pcapcount.py` is
undercounting, (c) `parse_hex` is summing lines it should not.

**先驗哪個、為什麼** (a), by printing the block structure of one packet — thirty
seconds, no rebuild, and it separates all three at once. Deliberately not (b):
`pcapcount.py` has a self-test in `verify_repo.sh` that builds a capture byte by
byte and checks the parser against it, and `fields.py` had nothing equivalent.
**Doubting the tool that is checked before the tool that is not is the wrong
order**, and it would have cost an afternoon.

**根因** `spdm_dump -x` prints a packet that carries mutual authentication as
**two** hex blocks — the encapsulated message first, then the carrier — and the
carrier already contains the encapsulated message byte for byte. `parse_hex`
summed every hex row under a packet number, so those bytes were counted twice:
**4,512 bytes, 40% of the total.**

A second fault sat in the same place and was quieter. `fields.py` paired blocks
to messages **by position**, and the print order is the reverse of the decode
line's, which names the carrier first. So the carrier's bytes were being handed
to the message it carries. Packet 21's `CHALLENGE_AUTH` measured 482 bytes. It
is 478.

**教訓** No number in `docs/handshake-walkthrough.md` moved. Every
`message_bytes` claim there is a first-message size for `GET_CAPABILITIES`,
`NEGOTIATE_ALGORITHMS` or `ALGORITHMS`, and none of those is ever encapsulated.
So the mechanism was reporting 84/84 correct while a field it also computed was
wrong by 40%.

> **The reach of a checking mechanism is the set of facts someone chose to
> state, not the set of facts the tool produces.** `fields.py` computes about
> twenty fields; the document quotes seven. It was checked on seven.

The response is not "write more claims" — the next unquoted field would sit in
exactly the same position. It is a **second tool that has to agree.**
`pcapcount.py` owns the capture file and never reads a decode; `fields.py` owns
the decode and never opens a capture. `verify_repo.sh` now requires

```
pcap captured bytes == SPDM message bytes + 5 x messages
```

on every capture whose decode is complete — the five being the four-byte MCTP
header plus the message-type byte, taken apart in `docs/transports.md` on Day 2
for an entirely different reason. Four captures satisfy it exactly. It finds
nothing today, and the source says that it finds nothing today, because a check
added after the bug it would have caught should admit which side of that line it
is on.

### Two equations and one unknown, which is what makes an offset falsifiable

**現象** §10 of the walkthrough states the hole in its own checking: the offset
columns come from struct definitions in `spdm.h`, so **a wrong offset printed
beside a right value passes every test in this repository.** The document's
sharpest claim — that the responder's nonce sits at `4 + digest_size` rathe
than at a fixed offset — was arithmetic, not a measurement.

**假設** for how to close it: (a) confirm each message against `spdm_dump -x` by
eye, as three already were; (b) write a second SPDM parser and diff it against
`spdm_dump`; (c) reconstruct each message's layout and require it to close on a
quantity that appears nowhere in the document.

**先驗哪個、為什麼** (c). (a) checks this document once and not the next capture,
so it decays the moment anything is re-run. (b) is the thing `fields.py`'s own
header warns against — a second parser is a second thing to keep correct, and it
would be the wrong one. (c) costs an afternoon and then runs on every build.

**根因** Not a bug; a property. Every field of an SPDM response is a constant
size, a size fixed by something negotiated several messages earlier, a size the
message itself carries, or the remainder — so the layout can be **rebuilt** and
then contradicted:

```
CHALLENGE_AUTH, packet 14, 238 bytes from the hex dump
  4 header + 48 CertChainHash + 32 Nonce + 48 MeasurementSummaryHash
    + 2 OpaqueLength + 0 OpaqueData + 8 RequesterContext = 142
  238 - 142 = 96 = ECDSA-P384, which is what ALGORITHMS negotiated
```

The total comes from the hex dump and the signature size from `ALGORITHMS`.
Neither is typed into the document, so the equation is between two independent
readings of the capture. And there is a second one: `RequesterContext` is chosen
by the requester and echoed back unchanged, so reading eight bytes at the
predicted offset 134 and comparing them against the request constrains the same
unknowns again — using no constant from the tool at all.

**教訓** A reconstruction that closes proves nothing unless it could have failed,
so `verify_repo.sh` now builds a correct `CHALLENGE_AUTH` and three broken ones
— a byte short, a context that does not echo, a different signature algorithm —
and requires every break to be rejected.

> **The value is in being over-determined by one.** A determined system restates
> its inputs. One spare equation is what turns "the layout is this" from an
> assertion into something the capture is able to refuse.

What the spare equation bought immediately: `MeasurementSummaryHash` is sized by
`BaseHashAlgo`, not by `MeasurementHashAlgo`. This connection negotiated both —
SHA-384 and SHA-512 — and the document could not say which applied. The two
hypotheses differ by 16 bytes and only one closes. **A question answered by
arithmetic on bytes already in hand, rather than by the specification section I
had not read.**

Three more things fell out unasked. The mutual-authentication `CHALLENGE_AUTH`
closes on a 384-byte RSAPSS-3072 signature against the responder's 96-byte
ECDSA-P384 — the 08-17 lesson about a two-halved independent variable, restated
as a byte count that nobody had to be looking for. The `ONE_BY_ONE` first pass
closes on a residue of **0** and the second on **96**, which is the two-pass
structure measured rather than argued from a source comment. And the request
length settled the next entry.

### The request is 12 bytes, so the answer is both

**現象** §7 has carried an open question since 08-17: is `Nonce` present in
`GET_MEASUREMENTS` when `GenerateSignature` is clear? libspdm's struct has it
unconditionally, and where DSP0274 stands was unread.

**假設** (a) always present, (b) conditional on the signature bit, (c) present,
but `SlotIDParam` is not.

**先驗哪個、為什麼** None of them by reading. The request's **total length** was
already in a hex dump committed on 08-16, and it separates all three at once:
with `GenerateSignature` the request is 45 bytes, without it **12**. The missing
33 is 32 + 1, which is `Nonce` **and** `SlotIDParam` together — no other subset
of those fields sums to 33.

**根因** Both are conditional on that bit. Which reads as deliberate once it is
visible: with no signature to produce there is no transcript to keep fresh, so
no nonce, and no key to select, so no slot.

**教訓** The question sat filed as "specification unread" for eleven days, and
the answer was in a file that had already been committed.

> **Re-ask an open question against the evidence accumulated since, not only
> against the source you meant to read.** The blocker was never access to
> DSP0274.

The answer is recorded in §7 as the weaker kind it is — arithmetic on one
emulator's bytes rather than a specification requirement — and the question is
left standing above it, per §10's rule.

### The alignment lesson that this struct cannot teach

**現象** Writing `c-drills/d1`, whose stated pitfall is "do not cast the buffe
to a struct pointer — it works on x86 and faults on ARM." The test hands the
parser a deliberately odd address, and a reference implementation that does cast
was written to confirm the test catches it. UndefinedBehaviorSanitizer said
nothing.

**假設** (a) the sanitizer flag is not actually on, (b) the address was not odd,
(c) the cast is legal here.

**先驗哪個、為什麼** (c), by `_Alignof`. One line, and no rebuild of anything.
(a) and (b) both blame the apparatus, and the apparatus had just caught a
misaligned load in a different test inside the same binary, so it was demonstrably
working. **A tool that has just been observed working is the last thing to
suspect, not the first.**

**根因** `struct { uint8_t version, code, param1, param2; }` has an alignment
requirement of **1**. Every member is a byte, so a cast to it cannot be
misaligned at any address on any architecture. Strict aliasing still argues
against the cast, and padding would bite the moment someone adds a `uint16_t`,
but neither faults and no sanitizer reports either.

**教訓** The lesson is true for structs with multi-byte members and false fo
this one — and it would have been taught here as though it were true, then
repeated in an interview.

> **A drill whose failure mode cannot occur teaches a superstition, and a
> superstition is worse than a gap, because it gets repeated with confidence.**

So `d1` gained a second function: reading a 32-bit little-endian field at a
caller-supplied offset, which is where the fault actually lives, and which is
`DataTransferSize` at offset 12 of this project's own `GET_CAPABILITIES`. The
tests were then run against **two** wrong implementations before being
committed. `off + 4 > len` is caught by AddressSanitizer as a buffer overflow,
because the sum wraps at an offset near `SIZE_MAX` and the bound passes; the
`uint32_t` cast is caught by UBSan as a misaligned load. A test suite that a
wrong implementation also passes is not a specification, and there is no way to
know which one you have written without trying it.

### A prerequisite for the certificate work, checked early and already failing

**現象** The next stage needs the *system* OpenSSL to sign ML-DSA certificates.
Measured today rather than in the week that needs it:

```
$ openssl version
OpenSSL 3.0.13 30 Jan 2024
$ openssl list -signature-algorithms | grep -i ml-dsa
(no output)
```

**根因** Ubuntu 24.04 LTS ships OpenSSL 3.0.x. Which release first offers ML-DSA
is **not checked here**, and should not be repeated from memory until it is.
What is measured is that this one does not offer it.

**教訓** This is unrelated to `libspdm`, which builds its own OpenSSL submodule —
so the emulator signs ML-DSA happily while the command line on the same machine
cannot produce a post-quantum certificate at all.

> **Two OpenSSLs in one project, and only one of them is pinned.** The pinned one
> is in `third_party/*.pin`. The other is whatever the distribution shipped, and
> until today nothing in this repository recorded that it exists.

The options — a newer OpenSSL from source, the provider route, or generating the
chain with `libspdm`'s own tooling — are unresearched. Recorded now so the week
that needs it starts from a known constraint instead of discovering one.

### A manifest says a file is unaltered. It does not say the file is still true.

**現象** After the double count above was fixed, `verify_repo.sh` passed every
check — including the one that re-hashes every artifact against its manifest.
And `bench/data/w2-baseline-20260816T172221Z/walkthrough.fields.json`, committed
and attested, still contained `"total": 15803`, a number `fields.py` had stopped
producing an hour earlier.

**假設** (a) the file was never actually committed, (b) the re-hashing check is
broken, (c) the re-hashing check is answering a different question than the one
I was asking of it.

**先驗哪個、為什麼** (c), by re-reading the check's own output line: *present,
tracked, and unaltered.* Thirty seconds, and it is the cheapest of the three by
an order of magnitude — (a) and (b) both require going and looking at a
mechanism that had just been extended and was demonstrably working on 76 othe
files. **When a check passes and the world looks wrong, read what the check
actually claims before doubting that it does it.**

**根因** `capture.sh` writes a `*.fields.json` beside each capture, and
`prov_finish` hashes it into `manifest.json` alongside the pcap. But those two
files are not the same kind of thing. A pcap is **evidence**: its meaning cannot
change, so knowing it is unaltered is knowing everything. A `fields.json` is a
**derivation** — this project's tool's reading of a decode at one moment — and
when the tool changes, a file that nobody touched becomes false while its hash
still matches perfectly.

**教訓**

> **Integrity and currency are different properties, and a digest only gives you
> the first.** "This file has not been altered" and "this file is still true"
> are the same sentence only for inputs, never for outputs.

Two consequences, and the second was unplanned.

`verify_repo.sh` now requires every committed derivation to **reproduce**: run
`fields.py` on the decode beside it and demand equality. Scoped to the run
directories a document cites, discovered by reading their `<!-- capture: -->`
directives rather than from a list — a list is the same failure one level up.

And the repair itself. There is no mechanism here for re-stamping a manifest,
and there should not be: a manifest that can be rewritten attests to nothing. So
the fix was a **new run**, not an edited old one — which meant re-taking all five
captures on the same pins, eleven days after the first set. Every arm reproduced
**to the byte**: 554/20,549, 584/114,751, 566/20,396, 30/11,441, 30/11,441.
Nonces and timestamps differ. Nothing this repository states does.

So `docs/handshake-walkthrough.md` can now say something it could not say this
morning: **every word of it was written against one capture and all 128 of its
claims verify against a different one.** That is the difference between a capture
and a measurement, and it is the evidence for a rule the roadmap had been
asserting since week one — that byte counts are deterministic and are reported
as single values rather than ranges.

Worth noticing about the order this happened in: the reproducibility result was
not an experiment anyone designed. It fell out of refusing to edit a manifest.
**A constraint that makes the cheap repair impossible is sometimes the reason
the expensive one produces something.**

**`TODO(me)`** — 緯穎 whitepaper, still unread. Carried from Day 1 and Day 2.
That is two carries, which is the point where a carried item gets scheduled o
dropped honestly rather than carried a third time.

**`TODO(me)`** — `c-drills`. `d1` now exists with a contract, tests and a stub,
and `d3` has existed since week one. **`DONE.txt` is still empty and
`SCORECARD.md` still has eight blank rows.** Three working days have gone into
mechanisms that check themselves; the track that measures whether *I* can still
write C with no compiler to ask has produced nothing. Day 2 wrote that down as a
risk. Eleven days later it is not a risk, it is a fact, and it is the largest
gap in this repository.

**`TODO(me)`** — `CERTIFICATE` is the next message worth reconstructing:
`PortionLength` is carried in the message, so header + lengths + portion ought to
account for every byte. "Ought to" is not a measurement, which is why it is
written in §10 as a task and not in §5 as a fact.

**`TODO(me)`** — What I am least sure about right now: _______________

## 2026-08-31 · Day 4 · a chain of my own, and the two it did not replace

Week three. The plan asked for a three-layer certificate chain accepted by the
responder, a diagram naming who holds each private key, the PCIe SAN, and a
submission to DMTF's SPDM 1.5 review before it closed today. All of that is
here. What is worth writing down is mostly the six things that were not planned,
four of which are mistakes I made and one of which I had already documented
eleven days ago and made again.

### The plan told me to cite a specification I cannot read

**現象** `plan/W03` §2.2 is unambiguous: the leaf certificate must carry a
`subjectAltName` `otherName` under OID `2.23.147` holding Vendor, Device, Class
Code, Revision and Subsystem IDs, per PCIe r6.1 §6.31.3, and a QEMU DOE endpoint
rejects a certificate without it. The obvious move is to add it and continue.

**假設** (a) the plan is right and this is simply what an SPDM leaf carries;
(b) the plan is right about PCIe but PCIe is not the only specification with an
opinion; (c) the plan is wrong.

**先驗哪個、為什麼** (b), and by the cheapest possible test: `grep`. The pinned
`libspdm` and `spdm-emu` trees are on this machine, and `spdm-emu`'s own
`openssl.cnf` — the one that generates the sample certificates every capture in
this repository has read — is thirty lines long. Reading it cost nothing and
answered the question before any certificate was generated. **Checking what the
reference implementation already does is faster than checking what a
specification says, and it is available first.**

**根因** Both. `2.23.147` appears **zero** times in `libspdm`, zero times in
`spdm-emu`, and zero times in DSP0274 1.4.0's 306 pages. What the reference
implementation emits is `1.3.6.1.4.1.412.274.1` — `id-DMTF-device-info`, defined
in DSP0274 §425 as a UTF8String of exactly three colon-separated fields,
`Manufacturer:Product:SerialNumber`, with no field permitted to contain a colon.
The sample leaf carries `ACME:WIDGET:1234567890`.

So there are two device-identity OIDs, from two specifications, answering the
same question for two different stacks. A PCIe device speaking SPDM is subject to
both. Carrying only the PCIe one would have produced a certificate that satisfies
the transport and ignores the protocol — and I would have had no idea, because
nothing in this project's toolchain reads either.

**教訓** The leaf carries both, and only one of them is claimed to be verified.
DSP0274 is a public PDF; the PCIe Base Specification is behind PCI-SIG
membership and was not read. So `2.23.147` is labelled *asserted by the plan, not
checked against its primary source* everywhere it appears — in `openssl.cnf`, in
`certs/README.md`, in `docs/certchain.md`, and in the checker's own output.

> **A repository that says "nothing is cited that has not been checked" has to be
> able to carry something unchecked, labelled, rather than either dropping it o
> quietly promoting it.** Dropping it loses a W09 prerequisite for a rule that
> was not about that. Promoting it makes every other citation worth less.

What *was* checked about the unverifiable one is stated as its own fact: the
string appears nowhere in the specification the project does have, and nowhere in
the code the project runs. That is a smaller claim than "PCIe requires this", and
it is true.

### 1897 bytes, computed twice, by two tools that share no input

**現象** The self-signed chain needed some way to be more than "it was accepted".
Acceptance is a boolean and this repository does not publish booleans.

**假設** (a) report the file sizes and the handshake's exit code; (b) diff the
capture against the sample-chain capture and report the delta; (c) predict the
chain's size on the wire from the files on disk, then read it back out of the
capture with a tool that never opens a certificate.

**先驗哪個、為什麼** (c), because it is the only one that can be **wrong**.
(a) restates its inputs. (b) measures a difference without explaining it. (c)
makes a claim before the evidence exists, and the evidence can refuse it.

**根因** DSP0274 Table 39: the chain on the wire is a 4-byte little-endian
`Length`, then `RootHash` of H bytes, then the DER certificates. So

```
certs/check_chain.py, from the files:   4 + 48 + (504 + 573 + 768) = 1897
harness/fields.py, from the capture:                                 1897
```

and the second tool recovered `504 + 573 + 768` by walking DER through bytes it
read off the wire, and confirmed that the 48 bytes at offset 20 are `sha384` of
`certs/out/ca.cert.der`. `check_chain.py` never opens a capture. `fields.py`
never opens a certificate. Neither was told the other's answer.

**教訓** `CERTIFICATE` turned out to be over-determined by three rather than by
one, and the fourth equation is a different kind from the other three:

| | equation | |
|---|---|---|
| closure | message length = 16 + `LargePortionLength` | length |
| agreement | chain `Length` = `PortionLength` + `RemainderLength` | length |
| structure | the certificates parse as DER, consuming the chain exactly | length |
| **digest** | `RootHash` = SHA-384 of the first certificate | **not a length** |

> **Two lengths can agree because both were derived from the same wrong
> assumption. A 48-byte digest cannot.** Where a message carries a hash of
> something else it carries, that is the cheapest independent equation available,
> and it is worth going looking for.

It is reported rather than enforced, because DSP0274 permits a chain whose root
is not among its certificates — so a mismatch is a fact about the chain, not a
malformed message. CI feeds the tool an altered `RootHash` and requires the field
to turn false, which is a different assertion from requiring a refusal and had to
be written as one.

Two things the specification settled that the captures could not, and the
distinction is worth keeping. Table 39 makes `Length` **four bytes**, not two
beside two reserved — indistinguishable below 65,536 bytes, which is every chain
this project has captured. And Table 44 against Table 46 is asymmetric: the
request's large offset/length pair is **absent** when `Param1` bit 7 is clear,
while the response's 16-bit pair is **reserved**, meaning still present. Fou
zero bytes that a parser reading "reserved" as "absent" would swallow.

> **Arithmetic on the evidence answers the questions whose alternatives differ on
> the evidence. The others need reading, and the way to tell them apart is to ask
> whether the hypotheses produce different bytes here.**

### I replaced the certificate chain and replaced one third of it

**現象** The self-signed capture is 11,821 SPDM bytes against the control's
11,337. The chain is 242 bytes larger. 484 is not 242.

**假設** (a) my arithmetic is wrong; (b) the chain is fetched more than once;
(c) something else changed between the two arms.

**先驗哪個、為什麼** (b), because `fields.py` already prints
`responder slot 0: … fetched 2x` and had been printing it since week two. Zero
cost, and a factor of exactly two is the shape of a repetition rather than of an
error. **When a number is wrong by an integer multiple, check for a repetition
before checking the arithmetic.**

**根因** Confirmed in one line — this flow fetches the responder's chain twice,
once before `CHALLENGE` and once after mutual authentication, so 2 × 242 = 484.
That took a minute and was not the finding.

The finding was in the next line of the same output. In the arm running **my**
chain, the requester's certificate chain is still 3,794 bytes with a root hash of
`e59ee211…` — which is `sha384` of upstream's `rsa3072/ca.cert.der`. And slot 4
is still 1,660 bytes under `ed79ce9a…`, upstream's `ecp384` root.

**Four chain fetches, three distinct roots, one handshake.** Mine on responde
slot 0. Upstream's `ecp384` root on responder slot 4, because `--slot_count`
depopulates the *requester's* slots and not the responder's — which is itself a
thing I had written a wrong comment about, below. And upstream's `rsa3072` root
for the requester, because SPDM negotiates the requester's signature algorithm
separately, `ReqAsym` settled on `RSAPSS_3072`, and libspdm's sample library
picks its certificate directory from the negotiated algorithm. A chain installed
in `ecp384/` never serves the direction that chose `rsa3072/`.

**教訓** This is 2026-08-17 again, in a mechanism that has nothing to do with the
first one. That day the independent variable had two halves and only one was
pinned. Today the certificate material has three parts and I replaced one.

> **The shape of the mistake is not "I forgot a flag". It is "I described a thing
> in the singular that the system implements in the plural".** "The certificate
> chain", "the signature algorithm", "the measurement" — every one of those is a
> set in SPDM, and the singular is where the error hides.

The failure mode outside an emulator is worth stating plainly. A vendo
provisioning "the device certificate" replaces one chain, for one slot, under one
algorithm. Everything else keeps what it had, and on a reference design what it
had is the reference implementation's sample chain, whose private keys are
published in the upstream repository. The handshake completes. Every signature
verifies. Nothing in the flow says which anchor was used.

So the count is now a field: `layout.distinct_root_hashes`, re-derived from the
capture on every CI run. **The difference between having noticed something and
having measured it is whether it can go wrong again without anyone being told.**

### The one thing in that commit nothing could check was the comment

**現象** `harness/capture.sh` gained two arms with `--slot_count 1`, and a
comment explaining that the flag leaves only this project's certificates on the
wire. It was committed. The capture taken about an hour later shows the
responder's `ProvisionedSlotMask` is `0x13` and slot 4 is served from upstream's
chain, exactly as before.

**假設** (a) the flag did not take effect; (b) the flag does something other than
what I assumed; (c) the capture is of the wrong binary.

**先驗哪個、為什麼** (b), by diffing the two arms' `DIGESTS` lines, which is one
`grep`. (a) and (c) both accuse the apparatus, and the apparatus had just
produced six other arms that reproduced to the byte. **A tool that has just been
observed working is the last thing to suspect** — the same reasoning as the
alignment entry on 2026-08-28, and it was right for the same reason.

**根因** `--slot_count` sets the **requester's** provisioned slot count. Its
`DIGESTS` mask went `0x07` to `0x01`; the responder's stayed `0x13`. The flag is
worth keeping, both arms carry it identically, and the pair is still a
one-variable comparison — but the sentence explaining *why* it was there was
false.

**教訓** Every number in that commit was checked by something. The byte counts by
`fields.py`, the artifacts by a manifest, the claims by `--check`. The one
sentence that was wrong was the prose, and prose is the only thing in this
repository with no mechanism behind it.

> **The parts of a commit that nothing can check are exactly the parts most
> likely to be wrong, because they are the only parts where being wrong is
> free.** Rule 9 says a published number is marked up so a machine can re-derive
> it. There is no equivalent for a justification, and there probably cannot be —
> so the answer is to notice that a justification is a claim, and to be as
> suspicious of it as of a number.

The comment now says what the flag does, what it was believed to do, and which
capture refuted it. That is longer than the original and it is the useful length.

### A checking suite is a thing that has to be checked

Two of today's mechanisms failed on their first run, in different ways, and both
failures were about the suite's relationship to itself rather than to its
subject.

**現象 (i)** A new check reads every tracked file and refuses a PEM private-key
header in any of them. It failed immediately. The file it found one in was
`harness/verify_repo.sh` — the check itself, which lists the headers it forbids.

**現象 (ii)** `certs/check_chain.py --self-test` breaks the chain four ways and
requires each to be rejected. All four were rejected. Two of them by the same
message.

**先驗哪個、為什麼** Neither needed a hypothesis. (i) prints the offending path.
(ii) prints the rejecting message, and reading four lines was enough to see that
two were identical. Both were found by looking at output that was already there —
which is the point: **a suite that reports only pass or fail hides this class of
defect completely, and one that prints what it did shows it for free.**

**根因** (i) A checker that spells out what it forbids becomes an instance of it.
The markers are assembled from pieces at run time now, so no tracked file
contains the byte sequence and the check's answer about this file is the true
one.

(ii) The bundle was compared against the concatenation of the individual
certificate files *before* being walked as DER. That comparison catches
everything the walk would catch, so the walk had never rejected anything — it was
arithmetic that happened to agree, which is precisely what rule 11 exists to
prevent, inside the suite written to demonstrate rule 11. Swapping the two gave
each check something only it can find: the walk catches a malformed bundle, the
comparison catches a well-formed bundle holding the wrong certificates.

**教訓** Rule 11 is not sufficient on its own, and rule 13 is now written down:

> **Two breaks caught by the same check are one check.** A suite where fou
> broken inputs are all refused by the cheapest check reports four times the
> coverage it has. So the self-test asserts that the rejections arrive through
> *distinct* mechanisms, and prints how many.

The same assertion is in the `CERTIFICATE` negative test — four rejections
through four distinct checks — and it is cheap enough that it should probably be
in all of them.

### I wrote d1's mistake again, eleven days after documenting it

**現象** `d6` is the packed-struct drill. Its first version was built on the
five-byte MCTP transport framing, on the reasoning that `harness/verify_repo.sh`
asserts `pcap bytes == SPDM bytes + 5 × messages`, and that taking the 5 from
`sizeof` would be the classic padding mistake. Compiled against a correct
reference implementation, two checks failed. Compiled against the *wrong* one,
the same two failed.

**假設** (a) the reference implementation is wrong; (b) the tests are wrong;
(c) the premise is wrong.

**先驗哪個、為什麼** (c), by one `printf` of `sizeof` and `_Alignof`. Cheape
than reading either the tests or the implementation, and it is the assumption
that both of the others rest on. **When a correct implementation and a wrong one
fail identically, the thing they have in common is the suspect, and what they
have in common is the premise.**

**根因** Upstream's `mctp_header_t` is four `uint8_t` members. Its alignment is
1, `sizeof` is exactly 4, the framing struct is exactly 5, and there is no
padding to be wrong about. The trap could not fire.

This is the same defect `d1` had on 2026-08-28 — "do not cast the buffer to a
struct pointer, it faults on ARM", for a struct whose alignment is 1 — and it was
written a second time by the person who wrote that entry.

**教訓** `d6` moved to `spdm_measurement_block_dmtf_header_t`: a `uint8_t`
followed by a `uint16_t`, three bytes on the wire and four in C, where the
padding moves a **field** as well as a **size**. Beside it in the same drill sits
`{uint8_t, uint8_t, uint16_t}`, which is identical packed or not, so the contrast
is the lesson instead of the rule that packing is always needed. `spdm.h` opens
with `#pragma pack(1)` on line 14 and closes it 1,813 lines later, which settles
what upstream thinks.

The test bytes are 38 real bytes from packet 30 of this week's capture, and they
close: `MeasurementSize` 11 = 3 + `ValueSize` 8, and 19 = 3 + 16. With `sizeof`
the first test reads 11 = 4 + 8 and the walk stops.

> **Knowing a lesson is not the same as being able to recognise the situation it
> applies to.** I could recite d1's finding. I did not notice I was constructing
> it again, because the two structs look nothing alike and the reasoning that
> produced the error was the reasoning I would use to check it.

The mechanism that caught it is the one written *because* of d1: every drill's
tests are compiled against a correct implementation and against the wrong one the
drill exists to teach, in a scratch directory, before the drill is committed.
That is now rule 15. The general form is worth more than the drill:

> **Before writing a check, compile the failure. Reasoning about whether a trap
> fires is exactly the reasoning that produced the trap.**

`d5` passed the same gate for a different reason, and it is worth noting because
the outcome looked identical. Its wrong version — `p[0] << 24` on a `uint8_t`
promoted to a signed `int` — produces the **correct value** on every compile
anyone will use. Only UndefinedBehaviorSanitizer separates it from the right
answer. A drill that checked values alone would have taught nothing and passed.

### A tool change and an evidence run are one unit of work

**現象** Today's baseline was captured twice, forty minutes apart, and only the
second is committed.

**根因** Not a mistake, a cost. `capture.sh` writes a `*.fields.json` beside each
capture, and ADR 0004 requires a committed derivation to reproduce from its
inputs. Extending `fields.py` after a run makes every derivation in it false
while its digest still matches — the 2026-08-28 finding, arriving this time as a
scheduled expense rather than as a surprise. I extended `fields.py` twice: once
for `CERTIFICATE`, and again for `DIGESTS` and the chain list, after the first
capture had already been taken.

**教訓** The first run was moved out of `bench/data/` rather than deleted, and it
was never committed, never cited, and is not evidence of anything. But the
sequencing lesson is real:

> **A tool change and the evidence run that follows it are one unit of work.
> Planning them as two is how a stale derivation gets committed** — and the only
> reason one did not is that the check added on 2026-08-28 went red.

Which is the more useful half of this entry. The check that made today cost an
extra six minutes is the same check that made 08-28 cost a re-run of five arms.
It has now been observed working twice, on the same failure, and both times the
alternative was publishing a number that was quietly false.

### The 08/31 window, and what it is honestly worth

DMTF's SPDM 1.5 hybrid-PQC industry review closed today. The WIP is eight pages
and was read in full; DSP0274 1.4.0 was read only where a captured field name led.
Both PDFs' digests are recorded, and the WIP's own page 8 gives the deadline and
the channel — which is what `plan/W03` said to verify rather than assume, and it
was worth doing, because the page asks **two specific questions** rather than
inviting general comment. One of them is *does your company require algorithm
combinations besides the highlighted ones*, which a graduate project cannot
answer and should not pretend to.

The angle chosen is a tension inside the WIP's own text. The hybrid guideline
says message fields carrying a certificate chain will hold "the concatenation of
two pieces of data for the two algorithms". Requirement 2 says a 1.4 device that
already has a Traditional chain and a PQC chain is upgradeable. But such a device
holds them in **two slots**, each fetched and cached independently through
`GET_DIGESTS`, and concatenation puts them in one. This project has measured both
sides — 1,655 bytes and no chunking classically, 16,853 bytes and fou
`CHUNK_GET` round trips with ML-DSA-65, on one binary against a negotiated
`DataTransferSize` of 4,608.

The draft is 297 words, asks rather than asserts, and every number in it names
the run and the claim key that checks it. The one figure that is arithmetic
rather than measurement — the rough size of a concatenated hybrid chain — says so
in the draft itself.

**`TODO(me)`** — it is not sent. It needs a DMTF portal account and it has to be
in your own words rather than a draft's. If it goes unsent, that is recorded as a
missed window and not quietly dropped: *"I read the WIP during the review period
and wrote a question I did not send"* is a true sentence and *"I submitted
feedback"* would not be.

Evidence strength was written down before anyone could ask: **lower than a GitHub
pull request.** A portal submission may produce no public URL, no review thread
and no confirmation it was read. It is evidence of **timing** — that the
implementation and the standards draft were being worked on in the same weeks —
and G7 still rests on the two repository candidates.

### The same comment was wrong twice in one day, in two files

**現象** After everything above was committed and pushed, I re-read every tracked
document against what the day had actually produced. Twenty-six markdown files,
**zero dangling links**, and the two gate tables agreeing row for row — and five
things stale, one of which had been stale since before the day started.

**假設** for the one that mattered: `docs/threat-scope.md` says the certificate
chain is "self-signed and trusted by configuration". Is that (a) still true,
(b) true but now incomplete, or (c) false?

**先驗哪個、為什麼** (b), because the day's own finding decides it and no new
work was needed to check. Three roots were measured; the document describes one
chain. **A statement that was true when written and is now a weaker version of
what was measured is worse than no statement**, because it reads as the current
state and a reader has no reason to doubt it.

**根因** The other four have one shape between them, and it is the shape of an
entry written six hours earlier on this same page:

| file | what was stale |
|---|---|
| `.github/workflows/ci.yml` | a comment listing what the `verify` job does — four checks, where it now runs twelve |
| `harness/doctor.sh` | "affects W03 certificate signing only", the twin of a message already corrected in `healthcheck.sh` |
| `docs/transports.md` | a footer naming the 08-28 run as though it were the current one |
| `RUNBOOK.md` | an interview line quoting 128/128 in the present tense |

**Every one of them is prose.** Not a number — `--check` re-derives 174 of those
against captures. Not an artifact — the manifests re-hash 258 tracked files. Not
a version — the pins compare themselves. **Prose.**

**教訓** The entry above says the parts of a commit nothing can check are the
parts most likely to be wrong, because being wrong there is free. That entry was
written about one comment. The re-read found four more, in files nobody had
touched, including one describing a CI job whose contents had roughly tripled.

> **There is no mechanism for prose, and the honest consequence is not to invent
> a weak one — it is to schedule the re-read.** The claim checker, the manifest
> re-hash and the pin comparison all exist because a person cannot be relied on
> to remember. Documentation drift has no equivalent, so the only tool left is
> going back and looking, on purpose, at a fixed point in the week.

Two things were also **missing** rather than stale, and both are the same
omission. Every citation of DSP0274 and of the SPDM 1.5 draft named a title and
a version and nothing else — but a version number does not identify a document,
since a working draft, a published revision and an errata update can all be
"1.4.0" to someone who found the PDF by searching. So both specifications are
now pinned by SHA-256, with the **list of sections actually read**, which is the
part that bounds the claim: DSP0274 is 306 pages and this project has opened
five tables and four clauses of it.

`quoted-in=` makes it a mechanism rather than a note: `verify_repo.sh` requires
every file a pin names to carry that pin's digest, so moving a pin without
moving the documents turns the build red. That is `CLAUDE.md`'s standing
instruction to grep for the old version number after touching a pin, with the
remembering removed — and 2026-08-16 is the day that instruction was needed and
not followed.

The check was broken twice before being believed: a digest moved by one
character, and a `quoted-in=` naming a file that does not exist. Both rejected.

**`TODO(me)`** — the re-read is currently a thing that happened once because
somebody asked. It should be the last item of the end-of-day list, not the
thing after it, and `CLAUDE.md` should say so. Until it does, this is a
discipline, and the whole argument of this repository is that disciplines are
the things that fail in week six.

### What is measured, and what is still a claim about myself

**`TODO(me)`** — `c-drills`. `d5` and `d6` now exist with contracts, tests and
stubs, both validated against reference implementations that were deliberately
not committed. That makes **four** drills waiting and **zero** finished.
`DONE.txt` is empty for the fourth working day running and `SCORECARD.md` has
eight blank rows.

Day 2 called this a risk. Day 3 called it a fact and the largest gap in the
repository. Today it is the same fact with two more rows in front of it, and the
honest description has changed shape: the project track is not merely running
ahead, it is **generating work for a track that has never started**. Two more
specifications for an implementer who has not written one yet is not progress on
that track; on some readings it is the opposite.

There is no mechanism that can fix this, and that is the point of it. Every othe
gap in this repository got closed by writing a check. This one measures whether I
can write C with nothing to ask, and the only thing that moves it is sitting down
with paper for twenty minutes.

**`TODO(me)`** — 緯穎 whitepaper, still unread. Third carry. Day 3 said a
carried item gets scheduled or dropped honestly at the second carry rather than
carried a third time, and this is the third. **Dropped**, not carried: it is not
on the W04 plan and pretending otherwise has cost three lines a week for three
weeks.

**`TODO(me)`** — W04 prerequisite, checked today rather than on the morning it is
needed: `os_stub/spdm_device_secret_lib_sample/` holds 21 files and `meas.c` is
33,452 bytes, exactly as `plan/W03` §8 predicted. And the hard-coded security
version number it warns about is not only in the source — it is on the wire. It
is `07 00 00 00 00 00 00 00`, the eight-byte value of measurement block index
`0x10`, `ValueType 0x87`, and it is now the test data in `c-drills/d6`. **A
constant that has to become configurable before any RATS policy can be tested
against more than one input, measured before the week that has to change it.**

**`TODO(me)`** — `CERTIFICATE` and `DIGESTS` are reconstructed; `VERSION`,
`CAPABILITIES` and `ALGORITHMS` are not, and §10 now says why rather than just
that. They have no signature, no echoed nonce and no self-declared inner length,
so there is no spare equation. `ALGORITHMS` may be reachable through its
`AlgStructure` count and `VERSION` through its version-entry count. Neither has
been tried, and neither is claimed.

**`TODO(me)`** — What I am least sure about right now: _______________


## 2026-09-01 · Day 5 · one byte, three places, and the layer that was not there

### Two predictions were written down, and the capture chose the other one

**現象** `plan/W04` §3 says tamper point ① — flip one byte of the device's own
measurement — makes the requester fail at **measurement signature
verification**. Before touching anything I read `meas.c` and predicted the
opposite: the handshake would complete, exit 0, every signature verifying.
Both predictions went into the record before the run.

The capture: `t1_meas`, exit 0, 30 packets, `CHALLENGE_AUTH` present,
`MEASUREMENTS` present, and the 528-byte measurement record differing from the
control in **exactly one of its eight blocks** — index `0x01`, the one whose
pre-image was changed.

**假設** Three, before running:

1. the signature check fails, because the record no longer matches — the plan's
   answer;
2. the handshake completes, because the responder signs what it actually sent,
   so the pair the requester verifies is self-consistent;
3. it completes but something else complains — the `MeasurementSummaryHash` in
   `CHALLENGE_AUTH` disagreeing with the blocks, say.

**先驗哪個、為什麼** (3) first, and by reading rather than running, because it
was the only one that could have been settled the wrong way by an accident of
this emulator's flags. It falls immediately:
`libspdm_generate_measurement_summary_hash` obtains its blocks by calling
`libspdm_measurement_collection` — the same function — so both sides of that
comparison move together. That also answered a design question I had been about
to get wrong, which is whether the summary hash needed a third hook. It did not.

With (3) gone, (1) and (2) differ on one question — *whose bytes does the
signature cover* — and that is a question the capture answers definitively. So
the run was worth doing rather than arguing about.

**根因** The responder signs a transcript of the messages it has sent, with its
own key. Change the input and it computes a new record and signs **that**. For
a signature check to fail, the bytes signed and the bytes verified have to
differ, and there are exactly two ways to arrange that: change them in flight,
or sign with a key that does not match the presented certificate. Changing the
source is neither.

The certificate chain behaves differently for a reason that is easy to say and
easy to skip past: the requester holds an **anchor it was given out of band**. A
measurement has no anchor. The requester has no idea what this device's firmware
hash should be, and nothing in SPDM gives it one.

**教訓** The plan's own diagram draws reference-value comparison *outside* the
protocol, and its table then predicted the protocol would do it. Both were
written by the same person on the same day. **A document can contradict itself
across two representations of the same thing, and the prose is the half that
will be believed**, because a table row is a sentence and a diagram is work.

The transferable version, and the sentence this whole week exists to be able to
say:

> SPDM proves that a measurement came from this device. It does not prove that
> the measurement is correct. The first is a signature; the second needs
> reference values, and reference values are not in the protocol.

A tampered measurement passing every check this repository currently owns is
not a disappointing result. It is the empirical case for Gate 3, and it is
stronger than the argument for Gate 3 was yesterday.

### The certificate byte flip failed earlier than expected, and for the wrong reason

**現象** `t3_cert` flips one byte inside the intermediate certificate's ECDSA
`s` value — chosen by `certs/check_chain.py --locate` so the certificate still
parses and exactly one link breaks. Result: exit 1, 10 packets, no
`CHALLENGE_AUTH`. The week's DoD is met and the pcap proves it.

I nearly wrote "the requester rejected the tampered certificate chain". That
sentence is false.

**假設** Why did it stop?

1. the requester verified the chain and refused it — the expected path;
2. the responder never served the chain at all;
3. the responder crashed at startup and the requester found nothing listening.

**先驗哪個、為什麼** (2), because it is the one the capture can settle without
any further runs, and because the decode already contained the thing that
settles it — I had simply read the error line first. There is **no
`CERTIFICATE` message anywhere in the capture**, and the last message is
`SPDM_ERROR(InvalidRequset)` in answer to `GET_CERTIFICATE`. (3) dies at the
same time: the responder answered eight messages before that.

Then one field: `ProvisionedSlotMask` is `0x13` in the clean run and **`0x12`**
here. Slot 0 is gone.

**根因** `libspdm_read_responder_public_certificate_chain` calls
`libspdm_verify_cert_chain_data` on the file it just read and returns false
(`read_pub_cert.c:447`). The device refused to serve a chain it could not
itself validate — which is good behaviour, and is not the certificate-chain
*verification* the tamper point was meant to exercise.

And the failure is silent. `spdm_responder_emu` assigns `res` three times —
slot 0, slot 1, slot 4 — and tests it once
(`spdm_responder_spdm.c:495-553`), so the slot-0 failure is discarded. `data`
stays `NULL`, the slot is left unprovisioned, and the responder starts
normally. **The only trace anywhere is one bit in a mask field on the wire.**

**教訓** Three artifacts described this run and they answered three different
questions: the exit code said 1, the requester's log said
`do_authentication_via_spdm - 8001000a`, and the pcap said *no certificate was
ever sent*. Only the third is about the thing being tested. That is the same
shape as 2026-08-11, where `tee`, the requester and `spdm_dump` each answered a
slightly different question and the plausible summary was wrong — and the rule
from it held again today: **look at the evidence, not at `$?`.**

The narrower lesson is worth keeping separately: **a byte flipped on the
device's own disk cannot reach the requester's verifier, because the device
checks first.** Reaching that verifier requires corrupting bytes after the
device has loaded them — which is tamper point ②, and this is now an argument
for building the proxy rather than a plan item that says to.

### The case that had to be added, and the one that did not fail

**現象** If corrupted bytes cannot reach the requester's chain verification,
then nothing measured this week exercises it. So: leave the chain internally
perfect and change *whose* it is. `t3b_foreign` has the responder serve DMTF's
own `ecp384` chain, signing with DMTF's leaf key, while the requester's trust
anchor is still this project's root — a different file, left alone.

The handshake **completed**. Exit 0, 30 packets, every signature verified,
against a device whose entire chain descends from a CA the requester was never
given.

**假設** 1. the swap did not take effect and our chain was served anyway;
2. the requester does not check the root at all in this configuration;
3. it checks, and does not treat the answer as fatal.

**先驗哪個、為什麼** (1) first, because it is the cheapest and because a
harness bug that looks like a finding is the worst outcome available. The
capture: slot 0 carried **1,655 bytes rooted at `ed79ce9a…`** where the clean
run carried 1,897 rooted at `df0ee8f9…`, and `distinct_root_hashes` fell from 3
to 2. The swap took.

Then (2) against (3), by reading libspdm rather than inferring from behaviour.
`libspdm_verify_peer_cert_chain_buffer_authority` exists, walks every
provisioned root, and returns false when none matches. So it checks.

**根因**

```c
/* Provided cert is valid but is not authoritative(mismatch the root cert). */
#define LIBSPDM_STATUS_VERIF_NO_AUTHORITY \
    LIBSPDM_STATUS_CONSTRUCT(LIBSPDM_SEVERITY_WARNING, LIBSPDM_SOURCE_CRYPTO, 0x0003)
```

`SEVERITY_WARNING`. And `libspdm_try_get_certificate` sets that status without
a `goto done` — unlike the integrity check three lines above it, which has one
(`libspdm_req_get_certificate.c:483-496`). The status survives to the return,
and `spdm_requester_emu` calls the API form that discards the trust anchor and
tests `LIBSPDM_STATUS_IS_ERROR`. A warning is not an error.

**This is a design decision, not a defect.** libspdm returns a distinct status
and an out-parameter naming the anchor precisely so an integrator can apply
policy — a device may legitimately present a chain from a CA the verifier
learns about by other means. What the sample application does with it is what a
sample does.

**教訓** The finding is not "libspdm accepts untrusted chains". It is:

> An integrator who checks only `LIBSPDM_STATUS_IS_ERROR` has silently accepted
> every certificate chain that parses. On a real BMC that is the difference
> between "this device is genuine" and "this device presented well-formed
> papers".

Two things about how this arrived. First, **the experiment that failed to
measure what it was designed to measure is what produced the experiment that
did.** `t3b_foreign` is not in any plan; it exists because `t3_cert`'s result
made the gap visible. That is the sequence worth being able to describe.

Second, and less comfortable: **the same acceptance is in a capture I committed
a week ago.** `w3-baseline-20260831T143123Z/selfsigned`, packet 12, slot 4's
chain, root `ed79ce9a…` — in neither of the two roots that requester
provisioned. Week 3 counted three trust anchors and called it a finding. It did
not ask whether the requester had been given all three. The number was on the
page and the question was not, which is a more useful description of how this
was missed than "I did not notice".

### A distinctness check that could not distinguish

**現象** `docs/roadmap.md` standing rule 13, added on 2026-08-31, says two
breaks caught by the same check are one check. So the new measurement-record
walk got a suite: four malformed records, each required to be refused, and a
check requiring the four refusals to be *distinct*. It passed on the first run.
It should not have.

**假設** The four cases were caught by 1. four different checks; 2. fewer, with
the distinctness test too weak to notice; 3. fewer, and the test was right but
I misread it.

**先驗哪個、為什麼** (2), because the distinctness test was mine and written
ten minutes earlier, and because reading four lines is cheaper than reasoning
about four code paths. It keyed on the refusal **message**:

```python
key = (rec["why"] or "").split(":")[0].split(",")[0][:28]
```

Two of the four cases produced *the same check* — a block whose declared size
runs past the record — and two different sentences, because the sentences
interpolate the size. `...declares 99 bytes` and `...declares 900 bytes` differ
in the twenty-eighth character. The keys differed; the checks did not.

**根因** The case meant to exercise "MeasurementSize disagrees with the DMTF
value size" used a size of 99 in a 30-byte record, so the length test caught it
first and the equation being tested never ran. Fixing the fixture is one line —
use a size that fits and still disagrees. Fixing the *test* is the real repair:
every mechanism that has to report which check rejected something now returns a
stable code beside the prose (`why_kind` in `fields.py`, `ms_status_t` in
`device/`), and the suite compares codes.

**教訓** Rule 13 was written to stop a suite from reporting more coverage than
it has. Its first implementation reported more coverage than it had, in the
same way, one day after being written. **A rule about redundant checks needs a
mechanism to decide what "distinct" means, and a prefix of a formatted string
is not one** — it is a fingerprint of the interpolated data, not of the code
path.

That is now rule 16, and the shape it generalises to is worth more than the
instance: **when a check's answer is going to be compared, the thing compared
has to be a category the code chose, not a rendering the code produced.** It is
the same reason this repository asserts on `layout.*` keys rather than on
`fields.py`'s printed table.

### Changing one tool made every derivation it had ever produced false

**現象** Adding the measurement-record walk to `fields.py` turned
`verify_repo.sh` red in a step that had nothing to do with it: seven committed
`*.fields.json` under `w3-baseline-20260831T143123Z` no longer reproduce from
their own decodes. Nothing about those captures changed. The tool did.

**假設** 1. regenerate the seven files in place; 2. re-stamp the manifest that
attests to them; 3. take a new run.

**先驗哪個、為什麼** None of them, first — check what the repository already
decided. `docs/decisions/0004` and the 2026-08-28 entry cover this exact case
and reject (1) and (2) in as many words: a manifest says a file is unaltered,
not that it is still true, and *"there is no mechanism here for re-stamping a
manifest and there should not be"*. So (3), and the question left was which
binary should take it.

**根因** The patched responder was in the tree. A baseline taken from it would
still be correct — with no fixture named, the added lines do nothing — but the
control for `docs/tamper.md` would then come from a binary carrying the code
under test. So the patch was reverted, the tree rebuilt, `w4-baseline` taken
from a binary with no patch in it, and the patch re-applied and rebuilt after.
Two rebuilds to keep one sentence honest.

All seven arms reproduced to the packet: 554/20,549, 584/114,751, 566/20,396,
30/11,441, 30/11,441, 30/11,337, 30/11,821 — the same numbers as 08-16, 08-28
and 08-31, now from a binary that had been rebuilt twice in between.

**教訓** The cost is not the rerun; it is that the cost is **invisible when the
tool is changed**. `fields.py` grew one key and that was a four-minute
consequence in a repository with eleven runs. At thirty it is not four minutes,
and nothing warns you at the moment of writing the key.

So the invariant that mattered got a mechanism rather than a re-run. The
528-byte stock measurement record is the number both of `docs/tamper.md`'s
control claims rest on, and `verify_repo.sh` now re-derives it **from the
decodes** — not from the committed derivations — across every baseline run in
the repository: one SHA-256, fourteen arms, five runs, four dates, two
certificate chains, and binaries built before and after the patch existed.
**A derivation goes stale when its tool changes. A capture does not.** Checks
that have to survive a tool change should be written against the capture.

### Two upstream candidates, found the same way as the last one

**`TODO(me)`** Both are in `docs/upstream/README.md` with the capture that
produced them: the discarded slot-0 read result above, and the requester that
never inspects `NO_AUTHORITY`. Neither is submitted. Both are small,
documentation-adjacent, and neither is a vulnerability — the second is
explicitly a hand-off the library underneath designed on purpose.

Stating what they are worth before anyone asks: what they demonstrate is
reading a reference implementation closely enough to find where its samples
stop being examples, with a committed capture behind each. *"I found a security
bug in libspdm"* is not the claim, would not survive review, and is the version
of this that a portfolio is tempted into.

G7 now has **four** candidates and **zero** submissions. Four candidates is not
four times better than one. The count going up while the submission count stays
at zero is the thing to watch, and this is the second week it has done that.

### The stub that did not compile, and the third condition nobody had written down

**現象** `c-drills/d4_bst_delete.c` was validated the way rule 15 requires:
compiled against a correct implementation (30/30 pass, no leaks) and against
the wrong one the drill exists to teach (caught by six checks *and* by
LeakSanitizer, which the lost subtree also leaks). Then the committed version —
the stubbed one, the one that actually goes in — **failed to compile**, twice,
under `-Werror`.

**根因** Both were the test harness reasoning about a stub that returns
`(size_t)-1`. `-Wmaybe-uninitialized` on a buffer the stub never fills, and
then `-Wstringop-overread` on a `memcmp` whose bound gcc could prove was
`(size_t)-1` — because the only path past `if (k != n)` while `bst_inorder`
always returns `(size_t)-1` is one where `n` is also `(size_t)-1`. gcc was
right both times, and the second one found a helper that could not state its
own limit.

**教訓** Rule 15 names two conditions — the correct implementation passes, the
wrong one is caught — and CI enforces a third that the rule does not mention:
**the stub compiles.** `make` builds every drill so a syntax error is caught
immediately, so a drill whose stub does not build turns the badge red on the
day it is committed, with nothing written down. Validating a drill means three
compilations, not two, and only two of them are about the exercise.


### Four places this week left the plan, and what each cost

**現象** `CLAUDE.md` says every deviation from the plan goes in this file with
the reason, and the entries above record two — the secure version number being
a `uint64_t` rather than the plan's `uint32`, and `--flip-byte 12` landing in
that field instead of in a measurement. Re-reading `plan/W04` against what was
actually built found two more that had gone unrecorded, plus one shape change
worth stating.

**根因** All four have the same origin: the plan was written on 2026-08-11,
before the code it describes existed, and its specifics are guesses about an
interface nobody had designed yet. That is not a defect in the plan. It is what
a plan is.

| the plan says | what exists | why |
|---|---|---|
| `./harness/run_pair.sh t0_clean …` | `harness/tamper.sh` | `run_pair.sh` has never existed. `capture.sh` and `lib/handshake.sh` already own "start a responder, wait for the socket, run a requester, keep the evidence", and a second copy would be a second place for its four failure modes to be wrong differently |
| `docs/meas-c.patch` | `device/meas-from-file.patch` | it is source, not documentation, and `device/README.md` already declared patches to be this directory's artifact kind. `docs/` links to it |
| `bench/data/{t0_clean,t1_meas,t3_cert}/` — three run directories | one run directory, seven cases by prefix | a run directory is one `prov_begin`/`prov_finish` pair, and these seven cases share a control, a chain, a build and a set of flags. Splitting them would produce seven manifests attesting to the same provenance and no place for `cases.tsv` to live |
| `--svn N` and `--flip-byte N` | both, plus `--flip-block/--flip-offset` | `--flip-byte` alone makes the caller compute a file offset by hand, and the offset that matters is *inside a value*. The by-block form reports the absolute offset, which is what `docs/tamper.md` has to state |

**教訓** Three of the four are the same decision made three times: **use the
mechanism that already exists rather than the name the plan happened to use.**
The fourth is the one the plan could not have got right, because the file
format it addresses did not exist when it was written.

What is worth extracting is the failure mode I nearly had. Deviations one and
three were made without being noticed as deviations at all — `run_pair.sh` was
absent, `tamper.sh` was obviously the right shape, and the plan's sentence
simply stopped being read. **An unrecorded deviation is not a decision, it is
drift**, and the difference between them is entirely whether somebody wrote
down the alternative that was rejected. The two that did get recorded were
recorded because the plan was *wrong* and being wrong is loud. The two that did
not were recorded nowhere because the plan was merely *stale*, and stale is
quiet.

So the re-read that found them is the same instrument as the one on
2026-08-31, pointed at a different target: that one compared documents against
the day's results, this one compares the day's results against the plan. Both
exist because there is no mechanism for either, and the honest response to that
is to schedule the reading rather than to invent a weak check.

### The same file went stale again, and the re-read was still not scheduled

**現象** Yesterday's last entry ended with a `TODO(me)`: the re-read that had
just found five stale documents *"is currently a thing that happened once
because somebody asked. It should be the last item of the end-of-day list, not
the thing after it."*

Today it happened once because somebody asked. It found eight things, and one
of them is `.github/workflows/ci.yml` — **the same file, the same comment, for
the same reason.** Yesterday it named four checks where the job ran twelve.
Today it named ten where the job runs twenty-two.

**假設** Why did a day's work leave eight documents behind?

1. carelessness — the documents were forgotten in the rush to push;
2. the documents are not reachable from the work, so nothing pointed at them;
3. they were reachable but the pointer only exists in one direction.

**先驗哪個、為什麼** (1) is untestable and flattering to reject, so it goes
last. (2) is checkable in one command and false: `verify_repo.sh` reports zero
dangling links across twenty-eight markdown files, and every one of the eight
is linked from something.

(3) is the one that survives, and the eight sort cleanly into two kinds:

| kind | what it is | examples |
|---|---|---|
| **a summary of a mechanism** | prose that restates what a script does, kept in a second place | `ci.yml`'s comment, `certs/README.md`'s usage block, `c-drills/README.md`'s table, the RUNBOOK's command appendix, `README.md`'s manifest list |
| **a statement a new measurement contradicts** | prose that was true and is now weaker than what is known | `threat-scope.md`'s "trusted by configuration", `rats-roles.md`'s "show that tampering changes the evidence — G2" |

**根因** Both kinds have the same shape and it is not carelessness. **The work
points at the document; the document does not point at the work.** `tamper.sh`
does not know that `RUNBOOK`'s appendix lists commands. `verify_repo.sh` does
not know that `ci.yml` describes it. The measurement that made "trusted by
configuration" too generous did not know that sentence existed.

Every one of them is a **second copy** — of a step list, of a usage line, of a
belief — and a second copy has no mechanism connecting it to the first. That is
the same finding as yesterday, stated one level up: *there is no mechanism for
prose.* Yesterday's version was about a comment. This one is about a category.

The eighth was different and worth separating: there was no
`docs/decisions/0006`. Patching a pinned build tree changes what "the pin
describes the binary" means, which is the foundation of ADRs 0001 and 0003, and
`CLAUDE.md` says a decision that changes the repository's shape gets a record.
That one was not stale — it was **absent**, and absence is the failure mode a
re-read is worst at catching, because nothing is there to read.

**教訓** Yesterday's TODO said the re-read should be scheduled rather than
requested. It was not, and the cost was one file going stale twice in two days.
So it is now the sixth item of the end-of-day list rather than a note about
one, and `ci.yml`'s comment says out loud that it is a summary which has
already rotted once and that the script is the list.

But the sharper lesson is about which documents to re-read, because "re-read
everything" does not survive week six either. **The ones that rot are the
second copies**, and they are enumerable: a comment describing a script, a
usage block listing a tool's modes, a table indexing files in a directory, and
any sentence stating what a measurement has not yet been taken to check. Four
shapes. That is a list short enough to actually walk.

And one of them cannot be caught by re-reading at all. A missing ADR is not a
stale sentence; it is a decision that was made without being written down, and
the only prompt for it is asking *"did anything I did this week change the
shape of the repository?"* — which is a question, not a document.
### What is measured, and what is still a claim about myself

**`TODO(me)`** — `c-drills`. `d4` now exists with a contract, tests and a stub,
validated three ways. That makes **five** drills waiting and **zero** finished.
`DONE.txt` is empty for the fifth working day running.

Day 2 called this a risk, Day 3 a fact, Day 4 "the project track is generating
work for a track that has never started". Today is the fifth day and the
description has not needed to change, which is itself the finding. There is no
mechanism that can close this one and that is the point of it: it measures
whether C can still be written with nothing to ask, and the only thing that
moves it is twenty-five minutes with paper.

**`TODO(me)`** — Table 1 has no row showing a signature verification actually
failing. Two of three tamper points are measured and **neither of them is
detected by a signature**: one is not detected at all, and one never reaches
the wire. Point ② is now the only case that would produce that row, which makes
next week's proxy load-bearing in a way the plan did not anticipate.

**`TODO(me)`** — `--flip-byte 12`, the example in `plan/W04`'s own text, lands
inside the secure version number rather than in a measurement value. The
generator refuses it and says so. Worth noting because the plan was written
before the file format existed, and it is the second thing this week where the
plan's specifics were overtaken by reading the source — the first being that
the secure version number is a `uint64_t`, not the `uint32` the plan describes.

**`TODO(me)`** — What I am least sure about right now: _______________

## 2026-09-10 · Day 6 · the same byte on both sides of one signature

Week five, taken nine days after week four ended. Table 1 is finished, and the
row that carries it is the one where nothing happened.

### A document misled its own author for nine days, and that is the measurement

**現象** Today started with "I am not sure whether the last session ended at
week three or week four — the RUNBOOK says week three." It says week three
because `RUNBOOK.md` §0, the thirty-second summary at the top, still read
**"W03 收工(2026-08-31)… 三個篡改點還沒開始"**. Section 8.8 of the *same
file*, 850 lines further down, explains all three tamper points in detail. The
file had been contradicting itself since 2026-09-01.

**假設** Why did the first screen rot while the section it contradicts was
being written?

1. carelessness on a busy day;
2. §0 is not reachable from the work, so nothing pointed at it;
3. the end-of-day list does not mention it;
4. the re-read that was supposed to catch exactly this was pointed somewhere
   else.

**先驗哪個、為什麼** (3) is checkable in seconds and false: `CLAUDE.md` item 4
says *"進度有變就更新 RUNBOOK.md"*, which covers it exactly. (2) is false too —
`git log` shows `RUNBOOK.md` was edited twice on 09-01, once to add §8.8 and
once to extend the appendix. The file was open. The screen was not read.

(1) and (4) are the same answer told at two altitudes, and (4) is the one that
transfers. 2026-08-28's commit is literally titled *"a runbook first screen that
is not stale"*, so the failure mode was known, named, and fixed once by hand
eleven days before it recurred.

**根因** The 09-01 entry enumerated four shapes of second copy that rot — a
comment describing a script, a usage block listing a tool's modes, a table
indexing a directory, and a sentence stating what a measurement has not yet been
taken to check. **It missed a fifth, and the fifth is the one with the most
readers: a status summary of the whole repository.** Every one of the four it
named is a *local* copy, describing a thing next to it. §0 describes
*everything*, so nothing in particular is next to it, and no piece of work feels
responsible for it.

**教訓** Two, and only one of them is a mechanism.

The mechanism: `verify_repo.sh` now extracts a state token per gate from all
three tables — `README.md`, `docs/roadmap.md`, `RUNBOOK.md`, in two languages
and three formats — and requires them to agree, plus the week number from the
two files that state one. `CLAUDE.md` already required two of the tables to be
kept in step; that was a discipline, and the difference between a discipline and
a mechanism was nine days.

The honest part: **that check would not have caught today.** The three tables'
G2 rows all said "in progress" and all three were right. What rotted was the
prose beside the state token, and the week number at the top. The week number is
mechanisable and is now checked; the prose is not, and pretending otherwise
would be worse than admitting it. What is genuinely new is only this: a reader
who is told "week three finished" stops reading before the section that explains
week four, so the week number is the load-bearing half of a first screen even
though it is the least interesting fact on it.

And one more thing worth writing down: **the bug report was a person being
confused.** No script produced it. That is the only kind of evidence there is
for a documentation defect, and it arrived nine days late because there was
nobody else reading.

### The week's headline claim was refuted by the previous week's own capture

**現象** `plan/W05.md` §0.6 gives the sentence the week is supposed to earn:
*"其中兩個會產生一模一樣的錯誤訊息 —— 改量測值跟改傳輸中的簽章"*. Point 1 does
not produce an error message. `t1_meas` completed on 09-01 with exit 0 and every
signature verifying, and `docs/tamper.md` said so a week before the plan's
sentence was due to be written.

**假設** What do you do with a plan whose flagship claim is already dead?

1. drop the claim and report four rows honestly;
2. keep hunting for a variant of point 1 that does fail;
3. find the pair somewhere else.

**先驗哪個、為什麼** (2) first, because it is cheap to reason about and it
decides the other two. For a signature check to fail, the bytes signed and the
bytes verified have to differ. There are exactly two ways: change them after
signing, or sign with a mismatched key. Changing the *source* is neither, so no
variant of point 1 — a different index, a different offset, the whole record —
can fail. (2) is not slow, it is impossible, and knowing that took five minutes
of asking who signs what rather than an afternoon of arms.

That leaves (1) and (3), and (3) is strictly better if the pair exists.
It does: **split point 2.** Flip a byte of the measurement *record* in flight,
and flip a byte of the *signature* in flight. Both reach the verifier. Both
fail. The only difference between them is which side of the signature the byte
was on.

**根因** The plan's error is a specific one and worth naming precisely. It
assumed *what* was changed determines the outcome — a measurement value, in both
cases. What determines the outcome is *when relative to the signature*. Point 1
and point 2 differ in both variables at once, so they were never a controlled
pair; 2a and 2b differ in exactly one.

**教訓** The measured version is stronger than the planned one, and it is
stronger for a reason that generalises: **a pair that demonstrates "same symptom,
opposite cause" has to hold everything else constant, including the layer the
symptom comes from.** `t2a_record` and `t2b_sig` are the same message, the same
index, the same offset in spirit, and the same status — `80020001`,
`VERIF_FAIL`, severity ERROR, source CRYPTO. `t1_meas` was never in that
comparison; it is a row about a layer that does not exist.

The interview sentence changes accordingly, and gets better:

> I did three tampers and one of them produced no error at all — the one where
> the device's own measurement was changed, because the device signs what it
> reads. So the two that produce the *same* message are both on the wire: one
> where the signed content changed and one where the signature changed. Same
> number, opposite causes, and the only thing that separates them is the pcap.

### The equation refused the plan's field list, which is what it was for

**現象** `harness/tamper_proxy.py` will not flip a byte until it can close

    len(message) - signature_offset  ==  the size ECDSA P-384 signs

Built with the field list from `plan/W05.md` §2.2, it computes `signature_offset`
= 570 and gets 104 where 96 was required, and refuses.

**假設** Either the message is not what the plan says, or the arithmetic is
wrong, or `BaseAsymSel` was read from the wrong offset.

**先驗哪個、為什麼** The third is cheapest to eliminate and would poison
everything: `ALGORITHMS` also carries its own `Length` field, so requiring
`Length == len(message)` costs one line and confirms the whole struct is being
read at the right base. It closed. So the offsets are right and the field list
is not.

**根因** `spdm.h:936-949`:

```c
    /*uint8_t                measurement_record[measurement_record_length];
     * uint8_t                nonce[32];
     * uint16_t               opaque_length;
     * uint8_t                opaque_data[opaque_length];
     * uint8_t                requester_context[SPDM_REQ_CONTEXT_SIZE];
     * uint8_t                signature[key_size];*/
```

`RequesterContext`, eight bytes, added in SPDM 1.3. The plan predates the
version this project pins and its diagram omits it. 104 − 96 = 8.

**教訓** This is the third time the same discipline has paid, and the first time
it paid against a document rather than against a decoder. §8.3b of the RUNBOOK
introduced it: an offset cannot be recomputed the way a value can, because a
decoder prints fields and not positions, so the answer was to reconstruct the
whole message and require the leftover to equal something known independently.

What is new today is that **the independently known quantity came off the wire in
the same connection.** The proxy watches `ALGORITHMS` go past, reads
`BaseAsymSel`, and sizes the signature from what was negotiated rather than from
what was requested. That is standing rule 8 applied inside a tool rather than
inside a report, and it means the refusal is not "the plan disagrees with my
constant" but "the plan disagrees with this connection".

`--self-test` now feeds the parser thirteen broken messages and fails if any of
its thirteen *named* checks was never exercised. The first version counted
distinct string prefixes and called that coverage, which reported three checks
where six inputs had fired only three of them — a suite measuring its own
vocabulary rather than its own reach.

### The comment I would have believed, and the byte it costs

**現象** `spdm_emu/spdm_emu_common/command.h` is the only written description of
the socket framing:

```
 *   payload (SPDM message, starting from SPDM_HEADER): PayloadSize (little endian)
```

It is wrong for the default transport. For MCTP the payload starts with
libspdm's message-type byte — `0x05` — and the SPDM header begins at
`payload[1]`.

**假設** Reading `payload[1]` as the `RequestResponseCode` gives `0x10` for a
`GET_VERSION`, which is not a request code at all. Either the comment is wrong,
or the capture is framed differently from the socket, or the transport was not
MCTP.

**先驗哪個、為什麼** The capture, because it costs one command and this repo
already has fifty-five of them:

```
pkt  0  len=   9  00 00 00 c0 05 10 84 00 00
                  └─ 4 B, pcap only ─┘ └┬┘ └── SPDM header ──┘
                                        MCTP message type
```

`send_platform_data` writes the *same buffer* to the pcap with a four-byte
synthesised `mctp_header_t` in front, so the pcap answers a question about the
socket. Five bytes of framing, not four — which is a number
`verify_repo.sh` has been asserting since week two, in the equation
`captured == SPDM bytes + 5 × messages`. **The correct answer was already
committed, in an assertion, and I still had to go and look.**

**根因** The comment is not exactly false; it is unqualified. It is accurate for
`SOCKET_TRANSPORT_TYPE_NONE`, where the payload really does begin at the SPDM
header. It is the default transport that makes it wrong, and defaults are what
people read comments for.

**教訓** Two.

The small one is filed: upstream candidate five, two lines of comment naming the
transport dependency. It is trivial, it changes no behaviour, and it is the
right first submission to a repository nobody there knows me in — small,
checkable in one command against a file the repository itself produces, and
found by hitting it rather than by reading about it.

The larger one is about where a fact lives. Three places described this framing:
a comment (wrong), an assertion in `verify_repo.sh` (right, and phrased as
arithmetic rather than as a sentence), and every committed capture (right, and
unreadable without a tool). **The one that was wrong is the only one written for
a human**, and that is not a coincidence — it is the only one nothing executes.

### The control was not clean, and it was my proxy that dirtied it

**現象** The passthrough arm — the proxy forwarding with nothing changed — exited
1, with `ERROR: receive_platform_data Error - 2` in the requester's log. The
handshake itself was complete: 30 packets, 11,337 bytes, `CHALLENGE_AUTH` and
`MEASUREMENTS` both present, the measurement record byte-identical to the
control.

**假設** ① the proxy corrupts something late in the connection; ② the requester
always exits 1 in this configuration; ③ the proxy closes too early.

**先驗哪個、為什麼** ② first, because it is one run and it decides whether there
is a problem at all: the same command without the proxy exits **0**. So there is
a problem and it is mine. Between ① and ③, the log line names a *receive* that
failed rather than a field that was wrong, which points at the connection's end
rather than at its content.

**根因** `spdm_requester_emu.c:253` sends `SHUTDOWN` through
`communicate_platform_data`, which **waits for a reply**, and
`spdm_responder_emu.c:126` sends one back before it stops looping. My proxy tore
the connection down the moment it saw `SHUTDOWN` go past, on the theory that the
requester says it and leaves. It does not.

**教訓** The transferable half is not about SPDM. **A transparent proxy does not
get to have opinions about when a conversation is over.** The peers close; it
notices. Every opinion I gave it was a place for it to be subtly different from
no proxy at all — and "subtly different" is exactly the failure a control exists
to detect and exactly the one an exit code hides.

Which is the other half: **that arm exists because the instrument is new.**
Rows 2a and 2b of Table 1 mean nothing without it. A proxy that mangled a 1.9 KB
`CERTIFICATE` would fail both tamper arms, and "the tamper was detected" is what
that looks like from the outside. `docs/measurement.md` now says this out loud
as a field of the template: **a new instrument needs its own control**, and it is
the field most often skipped because it feels like testing the test.

### Two digests in the draft were sixteen real characters and forty-eight invented ones

**現象** The first draft of `docs/tamper.md` carried

```
<!--claim …blocks.0x01.value_sha256=ce5dea03475fdf73e93d2f83a4d55b6ba2c1fd1cc6f8a4a4e0e66d8b6ba1e5f3-->
```

The real value is `ce5dea03475fdf73fa645ac2865d866a7e1aa6afae38be25c4b6f1525e3d0dc8`.
The first sixteen characters are right. The remaining forty-eight were invented.
The same happened to a second digest, in the row beside it.

**假設** How does a fabricated digest get into a document in a repository whose
entire argument is that its numbers point at captures?

1. carelessness;
2. the value was not available when the prose was written;
3. **the value was available in a truncated form, and the truncation is
   invisible once it is pasted.**

**先驗哪個、為什麼** (2) is false — the run had finished and the digests were in
`t2a_record.fields.json`. (3) is testable by looking at what was on screen, and
it is what happened: the summary script that surveyed the run printed
`sha=ce5dea03475fdf73`, sixteen characters, because that is what fits in a
table. Sixteen characters of a SHA-256 is a **prefix**, and a prefix pasted into
a field that wants a full digest is a hole exactly forty-eight characters wide.
Nothing about the result looks wrong. It is hex, it is the right length, it
starts correctly.

**根因** Every tool in this repository prints truncated digests, because full
ones do not fit in a table and `f2a14684e8fae9ff…` is how a human recognises one.
That is the right display and it is also a fabrication hazard, and the two are
the same property: **a truncated digest is designed to look like the digest.**

**教訓** The mechanism did its job, and that is the whole point of it. Every
claim in the document was rewritten from `fields.py`'s own output and the two
that changed were printed loudly; `fields.py --check` then confirmed 52/52
against the captures. It cost one command. Without the claim markup, two
fabricated digests would be sitting in the flagship document of a repository
whose thesis is that its numbers can be re-derived — and *nothing would ever
have found them*, because no reader checks a digest by eye and no reviewer has
the capture.

So the rule this produces is narrow and worth obeying: **never type a digest.
Copy it from a machine-readable output, or have a tool write it.** The moment a
digest is transcribed by a human from a display, it is not evidence any more,
and the display that makes it easy is the one that truncated it to help.

There is a smaller repo-shaped follow-on. `harness/tamper.sh`'s table and
several tool summaries print sixteen-character prefixes. They should stay — they
are for reading — but nothing that prints a prefix should ever be the place a
number is *copied* from, and the JSON beside it always exists. `TODO(me)`:
consider printing prefixes with a trailing `…` everywhere, so a pasted one is
syntactically invalid rather than plausibly complete.

### An empty chain is what a wrong layout looks like

**現象** `bench/pcapstat.py` gained the certificate-chain reconstruction, and it
reported **0 chains reassembled** on every capture taken with the `4.0.0-rc`
pair — while reporting three chains, correctly, on the one arm built from
`3.8.0`.

**假設** ① the reconstruction is wrong; ② the newer responder does something
different; ③ the newer captures are broken.

**先驗哪個、為什麼** ③ is refuted for free: `fields.py` reads those same captures
and reconstructs the chain, and has since week three. So the captures are fine
and one of the two parsers is reading something the other is not. That makes ②
worth one grep before ①, and the grep found it.

**根因** SPDM 1.4 adds `LargeCertChain`, bit 7 of `Param1`. When it is set,
`libspdm_rsp_certificate.c:212-229` writes **zero** into the 16-bit
`PortionLength` and `RemainderLength` and puts the real values in 32-bit fields
further in, with the chain starting at offset 16 rather than 8. The `4.0.0-rc`
responder sets it whenever `LARGE_RESP_CAP` was negotiated. `3.8.0` never does.

So my parser read offset 4, got 0, and reported a chain of length nought.
`fields.py` already handled both layouts — `CERT_LARGE_BIT` is in it — and the
verify step that says "chain at 16" had been printing the answer for a week.

**教訓** **A zero-valued field in the wrong layout does not look like an error.
It looks like data.** The parser did not crash, did not warn, and produced a
number: zero chains, zero bytes, everything self-consistent. What made it
visible was having one capture from a different upstream version in the same
directory, and that was luck rather than design — the `classical-stable` arm
exists to compare two releases' byte counts, not to catch this.

The generalisable form is the one to keep: **when two layouts share a struct and
one zeroes the other's fields, the zero is the trap.** The fix is not to read the
right offset; it is to *assert the other layout's fields are zero*, which turns
"I guessed the layout" and "the responder used that layout" into different
outcomes. `pcapstat.py` now does that and says so if they are not.

### A verdict that named the wrong stage

**現象** The first full run of the new arms reported
`t2a_record: stopped-after-CHALLENGE` — with `meas 1` in the column beside it.

**假設** Either the message count is wrong or the verdict vocabulary is.

**先驗哪個、為什麼** The count is produced by `fields.py` from the decode, agrees
with `pcapstat.py` from the capture, and both say one `MEASUREMENTS` arrived. So
the verdict is wrong, and it is wrong in a specific way: `run_case` had four
outcomes and none of them was "the message arrived and its signature did not
verify", so control fell through to the last `else`.

**根因** The vocabulary was written when every failure mode in the file happened
*before* a message could arrive. Point 2 is the first case where the exchange
completes and the verification does not, and there was no word for it.

**教訓** **A verdict that names the wrong stage is worse than no verdict**,
because it reads like an observation rather than like a gap. `stopped-after-
CHALLENGE` is a sentence somebody could have written into a document, and it
would have been wrong about which layer refused what, which is the one thing
Table 1 is about.

The table now also carries the status the requester actually printed, named
rather than quoted: `harness/spdm_status.py` decodes severity and source
arithmetically from the value — `0x80020001` is ERROR / CRYPTO / 0x0001 — and
looks up only the name. That distinction matters more than it sounds: it is why
`0x40020003` reads as a **warning** without anybody having to remember that
`VERIF_NO_AUTHORITY` is one, and the top nibble is the entire difference between
a row that stops a connection and a row that does not.

### `kill "${RPID:-0}"`

**現象** A scratch script died with exit 15 before printing anything.

**根因** `kill 0` sends `SIGTERM` to the whole **process group**, and `${RPID:-0}`
supplies `0` when the variable is unset — which it is on the first call, before
anything has been started.

**教訓** The default in `${VAR:-default}` is chosen for the case where the
variable is missing, and `0` is the most dangerous possible choice for something
about to be passed to `kill`. **A safe default is one whose meaning is "do
nothing", and for `kill` that is the empty string with a guard, not a number
that happens to be valid.** Sixty seconds to find, and it belongs here because
the same shape — a placeholder that is also a legal input — is what
`--flip-byte 12` was in week four and what a zero `PortionLength` was this
morning. Three of them in two weeks.

### Four places this week left the plan, and what each cost

| the plan says | what exists | why |
|---|---|---|
| `Tbl 1`, four rows, points ①②③ | five rows over ten arms | point ① produces no error, so the "identical message" pair had to come from inside point ②. The extra rows are `t0_proxy` (the instrument's control) and `t2a`/`t2b` |
| `pcapstat.py --out` producing the Markdown table | not built | this repository already has a mechanism for "the numbers in a document are generated": `<!--claim-->` plus `fields.py --check`. A second emitter would be a second copy with nothing holding it to the first, which is the failure mode the last two weeks have been about. Table 1's byte columns are claim-marked instead |
| `--flip-last-byte` | `--flip-signature N` and `--flip-record INDEX:OFFSET` | flipping the last byte requires no understanding of the message and cannot state which field it hit. `--flip-record` is what makes 2a possible at all |
| `MEASUREMENTS` field list without `RequesterContext` | eight bytes further along | the plan predates SPDM 1.3. The proxy refuses rather than guesses |

Three of the four are the same decision: **use the mechanism that already
exists rather than the name the plan happened to use** — which is word for word
the finding of 09-01, made again, which suggests it is a property of executing
a plan written thirty days before the tools existed rather than an insight.

The one that is not is the second, and it is a decision rather than a drift: the
plan asked for a generator, and the argument against it is one this repository
already made twice this fortnight. That is what a deviation record is for.

### The re-read found six more, and one of them was the defect I had just filed upstream

**現象** After everything above was committed and pushed, the sixth item of the
end-of-day list — the re-read — was run properly rather than assumed. It found
six things, and the first is the one worth leading with:

**`docs/transports.md` quotes `command.h`'s wrong comment verbatim, and does not
say it is wrong.** The same comment I spent the afternoon filing as upstream
candidate five. Four paragraphs below the quotation, in the same section, the
document prints `00 00 00 c0 05 10 84 00 00` and explains that the `05` is the
MCTP message type. **The refutation has been sitting next to the sentence for a
month.**

**假設** How does a repository end up carrying, in its own documentation, the
exact defect it is proposing to fix in somebody else's?

1. the document was written before the defect was understood;
2. the quotation was treated as source rather than as a claim;
3. the re-read after finding the defect never happened.

**先驗哪個、為什麼** (1) is true and uninteresting — `transports.md` predates
today by three weeks. (3) is false in an embarrassing way: the re-read *did*
happen, today, and it is what found this. What it did not happen is *at the
moment the defect was found*, which was six hours earlier.

(2) is the one that transfers, and it is checkable: the document introduces the
block with **"`command.h` states their byte order"**. That sentence treats the
comment as an authority. Every other quotation in that file is introduced as
something to be checked against the bytes — and the bytes are printed, and they
disagree, and nobody put the two next to each other because they are in
different subsections about different topics.

**根因** **A quotation is a claim, and this repository has a rule for claims and
no mechanism for quotations.** `<!--claim-->` covers numbers. `third_party/*.pin`
covers versions. Nothing covers "somebody else's prose, reproduced here" — and
reproducing prose is precisely how a defect propagates from one repository into
another, because it arrives already looking authoritative.

**教訓** The narrow fix is in: the quotation now carries a red note saying which
line is wrong, for which transport, with the refuting bytes named and the
upstream candidate linked.

The general one is a rule I will actually be able to follow: **when you find
that an upstream statement is wrong, grep your own repository for it before
writing the patch.** It costs one command, and the alternative is proposing a
fix to a project while shipping the bug yourself. `grep -rn "starting from
SPDM_HEADER"` returns four files here, and only one of them was wrong.

The other five, each smaller:

| what | why it had rotted |
|---|---|
| `figures/` was empty while `README.md`'s layout tree listed it as "generated figures" | the directory has been an advertised promise since 2026-08-11. Shape three — a table indexing a directory — pointed at a directory with nothing in it |
| `docs/threat-scope.md` had no row for an on-path attacker | the proxy is the first result here that is about an adversary rather than a specification boundary, and the document was written when there were none |
| `docs/threat-scope.md` and `docs/rats-roles.md` cited `w4-tamper-*` | the run they name still exists and still supports the claim, so this is the *mild* form — a live claim citing evidence that has been superseded rather than refuted. Both moved |
| `harness/healthcheck.sh` hard-codes a run family in its output, which is then generated into `docs/env-baseline.md` | a script that prints a specific run's path produces a generated document that rots on a schedule nobody controls. It now names no run |
| `README.md`'s manifest list said nothing about the proxy's reports | the same list the 2026-09-01 re-read fixed for the patch digest and the fixtures. **Second time.** Its job is "which bytes produced this", and an intervention is as much an input as a fixture |

Worth noticing that the manifest list is now the only thing in this repository
that has rotted twice and been fixed twice by hand. That is the signature of a
list that wants a mechanism, and the mechanism is available: the manifest
schema knows its own keys, so the document could be generated from a real
manifest rather than described beside one. `TODO(me)`.

### The figure that was a promise for a month

**現象** `plan/W05.md`'s DoD carries one line I could not tick by looking:
*"Fig 1 憑證鏈層級圖(W3 已做,確認還在)"*. It is not there. `figures/` holds a
`README.md` and nothing else, and has since 2026-08-11.

**假設** Either W03 produced it and it was lost, or W03 never produced it and
the plan assumed it had.

**先驗哪個、為什麼** `git log -- figures/` returns one commit, the one that
created the README. It was never produced. The plan's line is a *prediction
written as an observation*, which is the same class of statement as
"三個篡改點還沒開始" was this morning — a sentence about the repository's state
written by somebody who was not looking at the repository.

**根因** `figures/README.md` states the rule — every figure is produced by a
script from a run directory, none is drawn by hand — and the rule was never
exercised, so nothing enforced it and nothing produced anything. **A rule with
no instances is indistinguishable from a rule nobody follows**, and after four
weeks the difference stops mattering.

**教訓** `harness/mkfigures.py` renders Figure 1 — the three certificates, their
DER sizes, and `4 + 48 + 1845 = 1897` on the wire — and every number on it is
read from `certs/check_chain.py`, `harness/fields.py` and `bench/pcapstat.py`.
`--check` re-renders and requires the committed SVG to be identical;
`verify_repo.sh` runs it, and a deliberately drifted file was fed to it to
confirm it says so.

The part worth keeping is about ordering. I nearly skipped this on the grounds
that a diagram is decoration and the week's real work was done. It is not
decoration in *this* repository, because the repository's claim is that its
numbers can be re-derived — and a figure is the one artifact where a reader
cannot check that for themselves. So a figure here has to be *generated* or it
has to be *absent*, and for a month it was absent while being advertised, which
is the worst of the three states.

### A check that failed for a reason that had nothing to do with what it checks

**現象** The verify run after the re-read printed these two lines, in this
order:

```
    ok   gen_measurements.py and the C builder write identical bytes (336 bytes)
  FAIL gen_measurements.py and the C builder disagree about the file format
```

One line apart. The same step. The `ok` came from `make`; the `FAIL` came from
the shell wrapping it.

**假設** ① `make interop` really failed after printing that it succeeded;
② the step's condition is reading something other than `make`'s status;
③ a transient — the run also printed `make: Warning: File
'measurement_source_test' has modification time 0.032 s in the future`.

**先驗哪個、為什麼** ③ first, because if it is transient the other two do not
matter and because it is one re-run. It did not reproduce: `make interop` alone
exited 0, twelve lines, five times.

That leaves ① and ②, and ② is checkable by reading one line:

```bash
if make -C device --no-print-directory interop 2>&1 | head -2 | sed 's/^/  /'; then
```

The condition is a **pipeline**, and `lib/common.sh` turns on `set -o
pipefail`, so its status is any non-zero member's. My first guess was that
`head -2` closed the pipe and `make` died of SIGPIPE — and the first attempt to
reproduce it **refuted that**: `PIPESTATUS=0 0 0`, every time. Twelve short
lines fit in a 64 KB pipe buffer, so `make` finishes writing before `head` has
read anything.

The reproduction was wrong, not the theory, and what was missing was the
warning. `interop`'s recipe is several commands, and the last interesting one is
`gen_measurements.py --describe | sed`, which runs **after** the summary line.
Without the warning, `head -2` takes the summary and the first `--describe`
line and exits while that `sed` is mid-write — sometimes early enough to matter
and sometimes not. With the warning, the warning *is* line one, so `head` exits
one line sooner, before `--describe` runs at all, and the kill is certain.

Forced by giving the binary a future mtime:

```
  run 1: pipeline=141 PIPESTATUS=141 0        <- 141 = 128 + 13 = SIGPIPE
  run 2: pipeline=141 PIPESTATUS=141 0
  ... 5 of 5

  captured first, judged on make's own status:
  run 1: make=0  lines=12
  ... 5 of 5
```

**根因** `set -o pipefail` and a consumer that exits before end of input are
individually reasonable and jointly a bug: the producer gets `SIGPIPE`, 0
becomes 141, and 141 is not zero. The clock skew was not the cause. It was the
thing that turned an intermittent failure into a deterministic one by shifting
where `head` stopped reading — which is why it appeared on a day when nothing
about `device/` had changed.

`CLAUDE.md` already carries the neighbouring rule, from a different day:
*不要 `| tee` 接建置卻不看 `set -o pipefail` / `PIPESTATUS`*. That one is about
`pipefail` being **off** and a failure being hidden. This is the mirror image —
`pipefail` **on**, and a success being hidden — and the two look nothing alike
while having the same shape.

**教訓** The bug is one line. The interesting part is what looking for its
siblings found.

`grep -n 'if .*| *\(head\|grep -q\)' harness/*.sh` returns eight sites, and
**two of them invert their answer**:

```bash
if openssl list -signature-algorithms 2>/dev/null | grep -qi 'ml-dsa'; then
```

`grep -q` exits **at the first match**. So on a machine that *has* ML-DSA,
`openssl` is killed writing the rest of the list, the pipeline is 141, and the
branch reports **"no ML-DSA (needs >= 3.5)"** — the reverse of the truth, on
the single check that decides whether week eight's post-quantum certificate
chain is possible. It has never fired here because this machine's OpenSSL is
3.0.13 and there is no match, so the wrong branch happens to be the right
answer. It would have failed the day the machine was upgraded, which is the day
somebody would trust it most.

A third is worse in a quieter way. `lib/handshake.sh`'s `hs_port_is_listening`
is the same shape, and it runs in a loop on **every handshake this repository
takes**. When `grep -q` matches early enough to kill `ss`, "the port is
listening" is reported as "it is not", the caller keeps waiting, and ten
seconds later the run fails with `return 91` and no explanation. That function
exists *specifically* to replace a `sleep 3` race, and it had a race of its own
that gets more likely as the machine gets busier.

All eight are now captured into a variable and matched with a here-string,
which is a redirection rather than a pipeline and has no second process to
lose. And the class has a guard: `verify_repo.sh` flags any `if`/`while`/`&&`
whose pipeline ends in `head`, `grep -q`, `grep -m` or `sed Nq`, skipping the
ones inside `$( )` because a substitution's status is discarded. Fed a
deliberately broken line it names the file, the line and the fix; on the
repaired tree it passes.

Three things worth keeping, in increasing order of generality:

1. **A check that fails for a reason unrelated to what it checks is worse than
   no check**, because the failure is specific, legible and wrong. "The two
   implementations of the file format disagree" is a sentence somebody would
   have acted on.
2. **A wrong reproduction is not a wrong hypothesis.** The first attempt showed
   `PIPESTATUS=0 0 0` and I nearly filed the whole thing as a flake. What was
   missing was the *warning* — the condition that had made it deterministic in
   the first place — and reproducing a bug means reproducing its context, not
   its command.
3. **When a defect is found in one line, grep for its shape before fixing it.**
   One line was broken today. Seven more were broken and quiet, two of them in
   the direction that reports success as failure, and the cheapest moment to
   find them was while the shape was still in my head.

### What is measured, and what is still a claim about myself

**`TODO(me)`** — `c-drills`. `d2` now exists: contract, tests, stub, validated
**four** ways rather than three, because the drill's own comment calls a second
version correct and a comment that says so without checking is what the last two
weeks have been about. That makes **six** drills waiting and **zero** finished.
`DONE.txt` is empty for the sixth working day running.

What changed today is only that the number is now printed by
`verify_repo.sh` rather than described in a paragraph. It does not fail the
build, and it should not: whether to spend an evening with paper is not a
decision a script gets to make. What it does fail on is a drill listed as
finished whose compile-error count was never recorded — currently vacuous, and
load-bearing the moment the first one lands.

`d2` is also the drill with the shortest paper time in the series, ten minutes,
and the highest ratio of consequence to effort: the wrong version is caught by
AddressSanitizer with a two-byte out-of-bounds read, because `src + SIZE_MAX`
wraps the address space to `src - 1`. That is GHSA-m4wc-xmvg-369f's primitive,
reproduced in twenty lines.

**`TODO(me)`** — Table 1's row 1 is now the argument for Gate 3 rather than a
loose end, and Gate 3 has not started. Both its prerequisites are met: the
secure version number takes three values on the wire, and the build already
fails if an in-flight tamper stops being rejected. What is missing is the half
that needs a reference value, and that is the half nothing in this repository
can do yet.

**`TODO(me)`** — `docs/upstream/README.md` now lists **five** candidates and
**zero** submissions. The oldest is twenty-four days old. The newest is two
lines of a comment, which is the smallest and most likely to land, and it is the
one to send first. The DMTF portal account for the SPDM 1.5 feedback is still
not created and that window has closed.

**`TODO(me)`** — What I am least sure about right now: _______________


---

## 2026-09-12 · Day 7 · the fix that would have been worse than the bug

Week six. Gate 3's first half: a measurement compared against a signed
reference value, a policy, a verdict, and a CI job that turns red when a
tampered measurement stops being rejected. Three entries, and the middle one is
the only one I would tell somebody about.

### The published example does not run, and the first root cause was not the root cause

**現象** Before connecting anything of this project's, I ran DMTF's own
eight-command example from `spdm_emu/spdm_device_verifier_tool/readme.md`
verbatim, on the sample data that ships beside it. Step 3 printed
`Signature verification failed`, and every step after it failed on a missing
file.

I also fell into this repository's own second red line while doing it: my
scratch script printed `exit=0` after each step, because `$?` after `cmd | tail`
is `tail`'s status. The output was right and the exit code was meaningless.

**假設** Three, and they are not equally likely:

1. the environment — a Python dependency at a version the tool predates;
2. the tool — a defect in `CoRimTool.py`;
3. the data — the signed file really is bad, and the verifier is right.

**先驗哪個、為什麼** (3) first, because it is the only one that would make
everything else a waste of time, and because it is checkable *without either of
the other two being true*: the signature can be verified by a third party. I
built the COSE `Sig_structure` by hand — `["Signature1", protected, b"",
payload]` — and checked it with `ecdsa` alone. `True`. So the file is sound and
the verifier is wrong, and (3) is eliminated by evidence rather than by
assumption.

Then (2) before (1), for a bad reason that turned out to be lucky: I had already
read the function. `VerifySignedCbor` builds its key as
`EC2Key(crv='P_256', d=key)` where `key` came from `VerifyingKey.to_string()`
— the public point, 64 bytes, where the private scalar goes. `SignCbor`, three
lines above, does the same construction correctly with a `SigningKey`.

**I fixed that line and it still failed.** That is the useful part of this
entry. A hypothesis that explains the symptom is not the same as the hypothesis
that causes it, and the difference is visible only when you test the fix rather
than the reasoning.

**根因** Both (1) and (2), stacked, each sufficient on its own.

(1) is `requirements.txt` with no upper bounds. `cbor2` ≥ 6.0 decodes the
contents of a `CBORTag` as **immutable** containers — arrays become `tuple`,
maps become `FrozenDict` — and `pycose`'s `CoseMessage.decode` type-checks for
`list`. The sharpest statement of it is that **pycose cannot decode its own
`encode()` output**: 79 bytes, byte-identical through a `cbor2` round trip,
`TypeError`. Bisected: 6.1.4 fails, 5.6.5 and 5.4.6 work.

(2) is the key. With `cbor2` pinned, the unmodified tool still says *failed*;
with the one line changed it says *passed* and the whole example runs through to
`opa eval`.

**教訓** Two, and the second is more general than the tool.

**Run the published example first, unchanged, before connecting anything of
your own.** If I had wired my measurement record in on day one, the same
failure would have looked like my bug, and I would have spent a day inside my
own code. Four of this week's seven upstream findings came from the fifth
command of somebody else's tutorial.

**A wrong reproduction is not a wrong hypothesis, and a partial fix is not a
wrong root cause.** 2026-09-10's entry has the first half of that sentence. This
is the second: the key defect was real, was the thing I had reasoned to, and was
not sufficient. What settled it was applying the fix and re-running — not
re-reading the argument that produced it.

### The one-line fix that would have been worse than the bug

**現象** The commit was written. Subject line under fifty characters, body
wrapped at seventy-two, `Tested:` lines, `Signed-off-by:` with my legal name, on
a branch, on top of upstream `main`. One keystroke from a pull request.

Then I ran a script whose only job was to re-execute the `Tested:` claims of
that commit message, because a claim I send to somebody else is one I should
have run. The last claim was *"a corrupted signature is still refused"*. I
flipped the last byte of the 64-byte signature and the patched tool printed
**Signature verification passed** and wrote the 996-byte payload.

**假設** Three:

1. the flip did not land inside the signature;
2. `verify_signature()` raises for some inputs and not others, and this one
   slipped through a branch;
3. `verify_signature()` does not raise at all.

**先驗哪個、為什麼** (1) first, and not because it is likely — because it is the
only one that would make the other two irrelevant, and because it costs one
`cbor2.loads` and a comparison. Decoded both files: one byte differs, at offset
1118, which is the last byte of the 64-byte signature element of the COSE_Sign1
array. Eliminated.

(3) before (2), because (2) requires the library to be inconsistent and (3)
requires only that I did not read its signature. Reading it took four seconds:

```python
def verify_signature(self, *args, **kwargs) -> bool:
    """:returns: True for a valid signature or False for an invalid signature"""
```

**根因** `CoRimTool.py` calls `cose_msg.verify_signature(Algorithm)` and
**discards the return value**. The function returns a bool; it does not raise on
a bad signature. So the `except Exception` around it catches key-construction
errors and nothing else, and control falls through to the payload write and
`print("Signature verification passed")`.

Two defects, three lines apart, in one function, **and they mask each other**.
The key defect makes `EC2Key` raise before any signature is examined, so the
tool refuses everything and looks fail-closed. Repair it alone and the tool
accepts everything.

**The change I was one keystroke from sending would have converted a verifier
that accepts nothing into a verifier that accepts anything.** Not a regression I
would have introduced by carelessness — a regression that follows from a fix
that is correct, minimal, and exactly what the symptom asks for.

**教訓** Three, in increasing order of how much I would want to be asked about
them.

1. **Run your own commit message.** Not the change — the *claims*. Mine had
   four `Tested:` lines and the fourth was false, and the only reason I know is
   that re-running them was mechanical enough to be worth automating. A
   `Tested:` line is a promise made to a stranger; running it is the cheapest
   thing in the whole exercise and it is the step with nothing forcing it.

2. **When a defect is found in a line, read the rest of the function.**
   2026-09-10's lesson was *grep for the shape before fixing it*, and it found
   seven more instances of one pattern across the repository. This is the same
   instruction pointed the other way: not outward across files, but **downward
   through the enclosing scope**, because the two defects that mask each other
   are almost always neighbours. Three lines apart, in this case.

3. **A fix is correct in the state it leaves behind, not in isolation.** This is
   now standing rule 17 in `docs/roadmap.md`. "Is this change right?" is the
   wrong question when the surrounding code is also wrong; the question is
   "what is true after this lands?" — and the honest answer here was *worse than
   before*, for a change that reviews cleanly in one line of diff.

And a mechanism, because a lesson with no mechanism is a mood.
`rats/interop.sh` now keeps a **half-patched** copy of `CoRimTool.py` beside the
fully patched one and asserts that the half-patched one **accepts** a forged
signature. If that ever stops being true, the second half of the bug report is
wrong and must not be sent. The near-miss is not a story any more; it is a
check, and it runs whenever the interoperability comparison does.

### Comparing sets of hashes cannot see which hash belongs where

**現象** DMTF ships `SpdmSamplePolicy.rego` with the tools, and week six's plan
was to use it. Reading it first — `default SPDM_HASH_CHECK = false;
SPDM_HASH_CHECK { ev_hash_list == ref_hash_list }` — both sides are **partial
set** rules. It compares a *set* of digests against a *set* of digests.

**假設** What can a set comparison not see?

1. which index a digest belongs to;
2. duplicates, which collapse into one member;
3. an empty reference, since `set() == set()` is true;
4. the digest algorithm, which both sides carry and neither reads.

**先驗哪個、為什麼** (1) first, because it is the one with a consequence I can
state in a sentence about hardware rather than about Rego: measurement index 1
is the immutable ROM and index 2 is the mutable firmware, so a device presenting
its firmware digest as its ROM digest has said something false about which parts
of it can change — and the multiset is unchanged. If that were not true the rest
would be pedantry.

**根因** All four are real, and **(3) was wrong as I first wrote it**, which is
the part worth keeping.

I asserted in the self-test that set comparison passes *any* empty reference. It
does not: with an empty reference and real evidence, the two sets differ and the
sample correctly refuses. The self-test failed on my expectation, not on the
policy. The hole is narrower and worse — **both** sides empty — which is a
device that answered `GET_MEASUREMENTS` with nothing, appraised against a
reference that names nothing, and declared good. That fails **open**, on the
least trustworthy input a verifier will ever see.

The measured version, against the real file under `--v0-compatible` rather than
against my model of it: the sample **accepts** the index swap, **accepts** the
all-empty pair, **accepts** an algorithm substitution, and correctly refuses the
duplicate. Four of eleven cases in `rats/rats_selftest.py` are ones it lets
through.

**教訓** The lesson is not about Rego.

**A claim about somebody else's code is a claim, and mine was wrong in the
direction that flattered me.** "Their policy passes an empty reference" is a
better story than "their policy passes an empty reference *and* empty evidence,
which is a narrower case". I had the second and wrote the first, and what caught
it was a test I wrote to check the policy rather than to check myself.

The generalisation, which is the reason this entry exists: **when a test fails
against an expectation, the expectation is a hypothesis too.** Every previous
entry in this log treats a failing check as evidence about the system. This one
was evidence about the sentence I had written about the system, and I nearly
debugged the model instead of the claim.

### Two defects that only exist somewhere else

**現象** Everything was green: `verify_repo.sh` all passed, the interoperability
run agreed on sixteen comparisons, the health check reported `PASS=8 FAIL=0`,
twelve commits on a clean tree. Then the clone — `git clone` into
`$LAB_DIR/cleanclone-w6`, run the same suite there, because that is the only
check that answers "what will somebody else see".

Two failures, in a tree whose only difference from this one is **where it sits
on the disk**.

**假設** For the first, `t3_cert.verdict.json differs from the committed
verdict`:

1. the appraisal is not deterministic;
2. something in the verdict depends on the environment;
3. the clone is stale.

For the second, `rats/cose.py no longer verifies CoRimTool.py's signature`:

1. `cose.py` is broken;
2. the committed interop fixture is broken;
3. something in the clone changed the key.

**先驗哪個、為什麼** For the first, (3) costs one `git log` and is false. Then
(2) before (1), because nine of the ten arms reproduced exactly and a
non-deterministic appraisal would not be selective — so whatever it is, it is
something `t3_cert` has and the others do not. `t3_cert` is the arm whose
handshake never reaches `MEASUREMENTS`, so its entire committed verdict is the
*text of a refusal*. Opening it: the text begins `/mnt/c/Users/Key20/...`.

For the second, (3) first, on the grounds that two things had just failed in the
same run and a common cause is cheaper to test than two independent ones. The
clone's `rats/keys/` held a key with a timestamp of ninety seconds earlier. It
had been generated *by my own check script*, which runs `mint_reference.sh`.

**根因** Both are the same shape and neither can occur in the tree where the
code was written.

`_rel()` exists in `rats/appraise.py` for exactly this: a committed derivation
holding an absolute path only reproduces on the machine that wrote it. I applied
it to the verdict dictionary and not to the exception messages, and the only arm
whose verdict *is* an exception message is the one that failed.

`mint_reference.sh` generated a signing key because there was not one. The
private half is deliberately untracked, so **"there is not one" is what a fresh
clone looks like** — and generating one silently replaces the key that every
committed reference value was signed with. The script already refused to
*overwrite* an existing key. That is a different condition: "do not overwrite
something that exists" against "do not create something whose absence is
load-bearing". Only the second one fires on somebody else's machine.

**教訓** Three, and the third is the one I will keep.

**A property about other people's machines has to be tested on one.** Every
check in `verify_repo.sh` runs in the tree that produced the thing it checks,
and none of them can see an absolute path, because the absolute path is correct
there. `RUNBOOK.md` §10 has described the clean-clone re-run as a delivery step
since week one; it found two defects the first time it was run as a routine one,
and it cost ninety seconds.

**A guard is a shape, not a sentence.** The overwrite guard and the missing-key
guard read like the same precaution and protect against opposite states. When
writing one, the question worth asking is *which machine does this fire on* —
because a guard that only fires on the author's machine is a guard for the one
person who does not need it.

**And the cheapest place to find out what your repository promises is to stop
being inside it.** The private key's absence is a published property: it is in
`rats/README.md`, in `mint_reference.sh`'s header, and in the reasoning behind
ADR 0005. All three were written by someone who had the key.

### What is measured, and what is still a claim about myself

**`TODO(me)`** — `c-drills`. `d7` now exists: contract, tests, stub, validated
**five** ways rather than three, because it is the first drill whose contract
admits two correct answers and "both designs pass" is exactly the kind of claim
a comment makes and nothing checks. Both were written and both pass, 151 and
152 checks; the difference of one is the byte the leave-a-slot-empty design
cannot store. That makes **seven** drills waiting and **zero** finished.
`DONE.txt` has been empty for the seventh working day running.

The stub run found a defect in the tests themselves — `rb_capacity() - 1`
underflowing to `SIZE_MAX` when capacity is zero, which is this drill's own trap
inside the test that teaches it — and it was visible only because standing rule
15 requires running against the stub. That is twice now that the *boring* one of
the three compilations has been the one that found something.

**`TODO(me)`** — Gate 3's first half is done and the second is not. The secure
version number is compared for **equality**, so `svn5` and `svn9` produce the
same verdict with the same message: a rollback and an upgrade are
indistinguishable, which is the one distinction a rollback rule exists to make.
Week 7 is `evidence >= reference` and four cases, and the fourth is the one that
matters — it has to prove that loosening the version rule did not loosen the
integrity rule.

**`TODO(me)`** — `docs/upstream/` now lists **twelve** candidates and **zero**
submissions, and for the first time one of them is *prepared* rather than
*noticed*: branch, commit, pull-request body, checklist, and a re-run of its own
`Tested:` lines. The keystroke is mine and I have not made it. The oldest
candidate is thirty-two days old.

**`TODO(me)`** — Two of the eight measurement blocks cannot be appraised by
anything, because DMTF's evidence format has no encoding for a raw bit stream
that is not a secure version number. One of them is `DEVICE_MODE`, which is
where a device says whether it is in a debug mode. I reproduced that behaviour
for interoperability and printed a coverage number beside every verdict, and I
am not sure that is the right trade — the alternative is an evidence format of
my own that no DMTF tool can read.

**`TODO(me)`** — What I am least sure about right now: _______________


---

## 2026-09-13 · Day 8 · the re-read, and a sentence that was reasoned rather than run

Not new work. `CLAUDE.md`'s end-of-day list, item by item, done properly rather
than from memory — the same exercise as 2026-09-10, which found three things.
This one found fourteen, and the last one was mine.

### Fourteen, and the pattern behind twelve of them

**現象** Everything was committed, pushed and green. Asked to confirm that every
file which should have changed had changed, I read rather than remembered, with
`git grep -n -iE 'G3|gate 3|RATS'` over every tracked document.

Fourteen places needed work. The two that matter most:

- `RUNBOOK.md`'s first screen, the "⚠️ three things to remember" row, still
  said *"there are only two CI jobs, `verify` and `drills`; the `rats` job that
  should really be green — the one asserting that a tampered measurement must
  be judged FAIL — does not exist until G2/G3."* **It exists. I built it
  yesterday.** The sentence that told the reader what CI does not protect was
  itself the thing that had stopped being true.
- The same screen said six drills where there are seven, and *"today: start
  Gate 3"*.

And ten more of the same shape: `harness/doctor.sh` did not know `opa` existed;
`RUNBOOK.md` §2's tool list did not mention it; Appendix A had 116 lines of
command reference and zero `rats` commands; the glossary had `CoRIM` and not
`COSE`, `OPA` or `kid`; `docs/tamper.md` said *"the verifier that would refuse
it does not exist yet"*; `docs/certchain.md` said the RATS policy *"is Gate 3,
not this week"*; `docs/threat-scope.md` had two rows still pointing forward;
`device/README.md` stated Gate 3's rule as `>=` when the policy compares for
equality.

**假設** Why did twelve documents fall behind in one day?

1. carelessness at the end of a long session;
2. the end-of-day list names three documents — `LOG.md`, `README.md`/
   `roadmap.md`, `RUNBOOK.md` — and nothing names the rest;
3. the mechanism that exists for this only checks a state token, not prose.

**先驗哪個、為什麼** (3), because it is checkable in one run and it is the one I
would otherwise have assumed had covered me. `verify_repo.sh`'s gate-table check
compares a *state word* per gate across three files, plus the week number. It
passed the whole time. It was designed to pass: 2026-09-10's own entry says so
in as many words — *"that check would not have caught today"* — and then
yesterday I let the check's existence stand in for the thing it explicitly does
not do.

(2) is true and is the smaller half. The list says *"update `RUNBOOK.md` if
progress changed"*, and progress changing is exactly when eleven other files
change too.

**根因** **A forward reference is a claim with a timer on it**, and this
repository is full of them because it is written a week at a time. *"That is
Gate 3"*, *"does not exist yet"*, *"要到 G2/G3 才存在"* — every one was true
when written, every one becomes false on a specific day, and nothing points at
them on that day. They are the opposite of the stale-number problem
`fields.py --check` solves: a number that drifts from its capture is *wrong
about a fact*; a forward reference is **right about the past and read as the
present**.

**教訓** Two, and the first is the cheap one.

`git grep -iE 'G3|gate 3|RATS|not started|yet'` over `*.md` costs four seconds,
and it is now the first thing in the end-of-day sequence rather than an
afterthought — before the gate tables, because the gate tables are the three
files that already have a mechanism.

The second is the general form, and it is the one worth keeping: **when a gate
closes, the sentences that will rot are the ones written while it was open.**
They are findable by name — the gate's name is in them. That is a grep, and the
only reason it did not happen yesterday is that nothing asked for it.

### The paperwork I thought was done, for a project it does not cover

**現象** *"等等,你說要簽 CLA 嗎?我之前好像忘記了"* — asked the day before the
first change was due to go out, with the branch built, the commit signed off and
a checklist beside it saying the paperwork was in order.

**假設** Where does the confusion come from?

1. it is done — the Individual CLA went to `manager@lfprojects.org` on
   2026-08-04, and `docs/upstream/README.md` has the row to prove it;
2. it is done for the wrong project;
3. the target has no CLA at all and the question does not apply;
4. the documents here never said which of those was true.

**先驗哪個、為什麼** (3) first, because it is the only one answerable from a
primary source rather than from my own notes, and because if it is true the
other three stop mattering. `DMTF/spdm-emu` has a `CONTRIBUTING.md`. Reading it,
with `grep -ci 'contributor license agreement\\|\\bCLA\\b'`: **zero**.

Then (2), which is (1) with the scope stated: the agreement is the Linux
Foundation's, sent for OpenBMC, and covers every OpenBMC repository. DMTF is a
different standards body. The two share one line of process — the sign-off —
and nothing else.

(4) is the real finding and it was answered by the question existing. A
documentation defect has no other kind of witness, which is 2026-09-10's lesson
arriving a second time: the person confused by a document is the bug report.

**根因** Three things, in increasing order of how much they cost.

`CONTRIBUTING.md` requires the **DCO** — real name, reachable address, matching
the commit author, per DSP4014 — and no CLA. It also has a section this project
had not read at all: **AI assistance must be declared** with
`Assisted-by: AGENT_NAME:MODEL_VERSION`, and an AI must **not** be named in
`Signed-off-by` (the DCO is a certification only a human can make) or in
`Co-authored-by` (authorship rests with the humans responsible). The maintainers
use it on their own merges — `Assisted-by: Claude Code:claude-sonnet-5` on #519.

**The prepared commit had no `Assisted-by:` line.** That is rule 3, and it was
missing from a change that was otherwise reviewed, tested and one keystroke from
being sent. The checklist beside it had eleven ticks and no box for it.

And the sharper half: **this repository's own convention is a violation there.**
Every commit here carries `Co-Authored-By: Claude Opus 5 …`. Correct here,
forbidden by rule 2 upstream. The prepared commit did not carry it — but by
habit rather than by design, and a habit is not a mechanism.

**教訓** The mechanism first.
`harness/check_upstream_commit.sh` encodes the rules **read out of the target's
own `CONTRIBUTING.md`**, records that file's SHA-256, and says so when the
target's copy no longer matches — because a rule set that has moved is precisely
what a returning contributor does not re-read. Ten rules, nine self-test cases,
eight of which break exactly one rule.

Only the DMTF profile exists. OpenBMC's — Gerrit, `Change-Id`, a CLA whose state
no script here can see — waits for week 9 and a real commit to check against.
Writing it now would be a check whose failure mode has never fired, which is the
mistake `d1` and `d6` already taught.

Then the rule, which generalises past upstreams: **the contribution rules of a
project you have not contributed to are not the ones you already know.** The
comfortable failure here was not forgetting to do the paperwork. It was
*remembering having done it* — and the memory was accurate, for a different
organisation.

And two more, small and familiar, both of which this repository caught by
itself.

The first version of the "is an AI named in the sign-off" test used the bare
pattern `ai`, which matched **`gmail`** in the author's own address and reported
a compliant commit as a violation. Word boundaries. That is 2026-09-10's *"a
check that fails for a reason unrelated to what it checks"* for the third time
in four days, and it is now a self-test case of its own rather than a sentence
in a log.

And the new script's very first `verify_repo.sh` run was **red**, on
`a branch can be decided by SIGPIPE` — the guard added on 2026-09-10 after that
shape inverted two branches elsewhere in `harness/`. I had written four
`if printf … | grep -q` conditions in a file whose whole purpose is checking
things carefully. The guard named the file, the line and the fix, and the fix
was the one that entry prescribes: a here-string, which is a redirection with no
second process to lose.

That is the most encouraging thing in this entry. A rule written four days ago,
after a bug that took an afternoon, refused its own shape in new code written by
the person who wrote the rule — **before it could reach a commit.** It is the
only kind of evidence that a mechanism is worth more than a lesson.

### The sentence I wrote from reasoning rather than from a run

**現象** Fixing the twelve above, I added `opa` to `doctor.sh` as a FAIL rather
than an INFO, and wrote the justification into three places: *"without it,
`harness/verify_repo.sh` skips the whole appraisal — loudly, and still green. A
check that is green because nothing asked it looks exactly like a check that is
green because nothing is wrong."*

Then, because the new pin check had not been observed rejecting anything —
standing rule 11 — I wrote a script that feeds it four broken states. The fourth
removes `opa` from `PATH`. **`verify_repo.sh` returned 1.**

**假設** 1. the test removed more than `opa`; 2. something unrelated failed;
3. the sentence is wrong.

**先驗哪個、為什麼** (1) first, because the first attempt set `PATH` to three
directories and would have taken `shellcheck` with it — a test that breaks two
things and blames one. Re-run with a `PATH` filtered to remove exactly the one
directory `opa` lives in. Still 1, and the failing line named itself:

```
FAIL rats/appraise.py self-test failed — a policy that cannot reject is not a policy
```

**根因** The sentence was wrong, and it was wrong because I had written the
thing that falsifies it the day before and then reasoned about the system
instead of running it. `rats/rats_selftest.py` opens with a check for `opa` and
exits 2 — *"this self-test would pass by not running"* — which is deliberate,
correct, and exactly the principle the false sentence was invoking. The two
steps then disagreed: one hard-failed, and the next printed a loud "skipped" and
passed, explaining that a green run would be misleading. **The explanation
described a state the script could no longer reach.**

**教訓** The mechanism first: the matrix step now fails too, so a missing engine
is one red line for one reason rather than two steps with different opinions.
`doctor.sh`, `RUNBOOK.md` §2 and the first screen say what actually happens, and
the RUNBOOK note carries the correction in brackets rather than quietly reading
as if it had always said that.

The lesson is a narrower version of yesterday's, and narrower is better.
Yesterday: *run your own commit message*. Today: **a sentence about your own
system's behaviour is a claim, and the cost of checking it is one command.** I
had three: `opa` removed from `PATH`, and the exit code. What made me write it
instead of run it is that it was a *justification* rather than a *result* — it
was there to explain why `doctor.sh` should fail, and explanations do not feel
like the kind of thing that needs evidence.

That is the same shape as 2026-09-12's third entry, where a claim about DMTF's
policy was wrong in the direction that flattered it. Both times the false
sentence was in a supporting role. **Nothing checks the reasoning you use to
justify a check.**

---

## 2026-09-14 · Day 9 · a rule that had to be shown to do something, and a ratio that was not one number

### The four cases were already on the disk

**現象** `plan/W07` §3 opens Monday with a recipe: write four measurement
fixtures with `device/gen_measurements.py`, mint one reference value with
`rats/build_reference.py`, appraise each with `rats/run_appraisal.sh`. Two of
those three files do not exist. Neither does `rats/cases/`. And the one that
does exist, `gen_measurements.py`, produces a `.bin` that `rats/appraise.py`
has no way to accept — it takes a decoded capture, not a fixture.

**假設** 1. the files were renamed and the plan is one rename behind;
2. the plan predates them and describes what it expected to need;
3. the plan is describing a *different*, simpler pipeline than the one that was
   actually built, and the difference matters.

**先驗哪個、為什麼** (2), because it is answerable from a date and because if it
is true the interesting question is (3). `plan/W07.md`'s header says
2026-08-11 — day one of fourteen. `rats/` was written on 2026-09-10 and
2026-09-12. The plan is not one rename behind; it is a month ahead of a design
it could not have known about.

Then (3), which is the one worth the time. The plan's pipeline appraises the
**fixture**. The one that was built appraises the **528-byte measurement record
sliced out of the `MEASUREMENTS` message**, and `rats/README.md` says why in as
many words: feeding the fixture compares a document against itself, and it
deletes the conveyance, which is the entire subject of RATS. So the recipe is
not merely using old names. It is describing an experiment that cannot fail in
the way the week needs it to.

**根因** **A fourteen-week plan describes each week's work in the tools it
expects to need**, and six weeks in, the tools exist, are better, and have a
shape the plan could not have anticipated. The recipe is the first thing to
rot; the *question* it was written to answer does not rot at all.

And the question was already answered by the disk. `bench/data/w5-tamper-
20260910T092621Z` holds four real handshakes taken on 2026-09-10 with the
responder reading four different fixtures: `t0_clean` at SVN 7, `svn9` at 9,
`svn5` at 5, and `t1_meas` at 7 with one byte of measurement index 1 changed.
Those are the plan's S-eq, S-up, S-down and S-hash, end to end, already
provenanced, already committed. Nothing needed generating.

**教訓** Three, and the middle one is the week's.

*Read a plan for its question, not for its commands.* The four cases were the
point; `run_appraisal.sh` was a guess about how they would be produced.

★ *Changing a judgement is worth nothing; being able to show what the change
did is the whole of it.* So the old rule was **frozen** rather than deleted —
`rats/policy-v0-equality.rego`, the same file with `svn == ref` — and the four
captures are appraised under both. Eight cells, and exactly one is allowed to
move. Read the frozen column for S-up and S-down and they are the same line:
that is what "cannot tell an update from an attack" looks like as output rather
than as a sentence about output. `rats/rats_selftest.py` asserts that the two
policies differ in code only inside one marked region, and that check was fed a
policy with an unrelated check disabled and refused it.

And the honest half, which is sharper than the objection the plan anticipated.
The plan says the cost of `>=` is that it cannot stop a version an attacker
invented — true, and the digest rule handles it. The real cost is that
**`>=` only stops a rollback BELOW the reference value.** A device on version 9
pushed back to 7 satisfies `7 >= 7` and this policy says PASS. Closing that
needs a reference value that moves with each published firmware, which is a
property of the release process, or a verifier that remembers the highest
version it has seen, which needs state that a one-shot derivation does not have.
Both are beside the result in `docs/rats-pipeline.md` §5 rather than after it.

### Six packets, and a status code that named no flag

**現象** The first run of `harness/run_pair.sh`, built from `plan/W07` §2.2's
eighteen controlled flags, died immediately on every arm:

```
ERROR: libspdm_init_connection - 0x8001000a
```

Six packets. Both emulators echoed every flag back exactly as intended —
`req_asym - 0x0000`, `mut_auth - 0x00`, `asym - 0x00000080`. Nothing in either
log named a flag, and `harness/spdm_status.py` has no entry for that code.

**假設** 1. `--ver 1.4` asks for a version this pair does not fully implement;
2. `--other_param OPAQUE_FMT_1` drops a bit the responder requires, since the
   default carries `MULTI_KEY_CONN` as well;
3. one of the four mutual-authentication flags is refused in a combination the
   parser accepts;
4. the build is wrong in some way unrelated to flags.

**先驗哪個、為什麼** None of them individually. **Bisection, because the
hypothesis space is eighteen flags and four of them are new to this script**,
and because each test is a two-second handshake — the cheapest possible way to
turn four opinions into one fact. Five configurations: the full set, the set
with `--other_param` restored to its default, the set without `--other_param`
at all, the set without `--ver`, and the set without the two requester-signature
flags.

The last one worked. 22 packets, exit 0. A second bisection over the two flags
separately showed that either alone is fine and **only the pair is fatal**,
which turns a guess into a statement about a condition with an `&&` in it.

**根因** `libspdm/library/spdm_responder_lib/libspdm_rsp_algorithms.c`:

```c
if (MUT_AUTH_CAP is mutually supported || requester advertises EP_INFO_CAP_SIG) {
    algo_size     = libspdm_get_req_asym_signature_size(req_base_asym_alg);
    pqc_algo_size = libspdm_get_req_pqc_asym_signature_size(req_pqc_asym_alg);
    if (((algo_size == 0) && (pqc_algo_size == 0)) ||
        ((algo_size != 0) && (pqc_algo_size != 0))) {
        return INVALID_REQUEST;
    }
}
```

**Exactly one requester signature algorithm. Never zero, never both.**

And the trap is one level up: `--mut_auth` and `--basic_mut_auth` are *flow*
policy. They decide whether the encapsulated exchange runs. They do not clear
`MUT_AUTH_CAP` or `EP_INFO_CAP_SIG` out of `m_use_requester_capability_flags`,
and both bits are set by default — which the captures confirm rather than
assume, since `fields.py` lists both in the requester's advertised flags in
every arm of every run this project has ever taken.

So `plan/W07` §2.2, which was right about every other default it listed and was
itself the product of reading the source, contains one line that cannot work.

**教訓** The mechanism first: the requester's own algorithm is **pinned** to one
classical value in every arm rather than removed, which costs one 4-byte
`AlgStructure` entry that is byte-identical across all four arms, and the
per-message-type table proves it rather than a comment claiming it.

Then the rule, and it is a sharpening of a rule this project already had.
*Read the source, not the help* was already standing; it produced §2.2's list
and the list is otherwise correct. What it does not cover is this: **a value
the parser accepts is not a configuration the protocol accepts.** The argument
parser validates against a table of names; the thing that refuses this lives in
a different library, in a conditional with two capability flags in it, and
returns a status code that names none of them. Between "the flag parsed" and
"the handshake worked" there is a layer, and the only tool that sees into it is
a capture.

★ And the reason it was caught in two minutes rather than a day: the script
**refuses to record numbers from a run whose negotiated algorithms are not the
ones it declared.** That check was written for a different failure — a
responder silently choosing a different algorithm — and the first thing it ever
did was refuse a handshake that had not happened at all. A check written for
one failure mode catching a different one on its first use is the best evidence
available that it was worth writing.

Filed as upstream candidate thirteen. It is not being sent yet, because the
first change is still prepared-and-unsent and sending a second finding to a
project you have never spoken to is a way of having zero conversations.

### I predicted the difference would not move, and it moved by exactly nine signatures

**現象** The post-quantum A/B was run through both measurement flows. The
ratios came out at **8.99×** for `--meas_op ALL` and **6.01×** for
`ONE_BY_ONE`, which is what was expected: the index walk adds ~9,000 bytes of
traffic that is identical in both arms, and a constant added to both sides
pulls a ratio toward 1.

The prediction that went with it was that the **difference** would be
unchanged, because a constant added to both sides cancels. It was not:

```
--meas_op ALL          P2 - A0 = +52,407
--meas_op ONE_BY_ONE   P2 - A0 = +78,111
```

25,704 bytes unaccounted for.

**假設** 1. the two `ONE_BY_ONE` arms differ in something besides the
   algorithms — a contaminated arm, which would invalidate the whole table;
2. the extra traffic is not constant: the walk makes the post-quantum arm do
   something more than once;
3. an arithmetic or tooling error in how the totals were produced.

**先驗哪個、為什麼** (1), first and immediately, because it is the only one of
the three that would make every number published today worthless, and because
it is the cheapest to settle: `bench/pcapstat.py` reports bytes per message
type, and a contaminated arm shows up as *any* non-measurement message
differing between A0 and P2. Every one of them is equal —
`NEGOTIATE_ALGORITHMS` 48, `ALGORITHMS` 52, `DIGESTS` 300, `GET_CERTIFICATE`
48, `CHALLENGE` 44 — and `DELIVER_ENCAPSULATED_RESPONSE` is absent from both.
So (1) is out, and what remains is a real property of the flow.

**根因** Counted, not inferred, because the arithmetic alone would have been an
observation dressed as a measurement. Seventeen `MEASUREMENTS` responses in
each `ONE_BY_ONE` arm:

```
A0-obo   50  65  105 x5  161  169 x2  185  201 x5  281
P2-obo   50  65  105 x5  3374 3382 x2 185  3414 x5 3494
```

Eight are byte-identical between the arms. **Nine differ, and every one of the
nine differs by exactly 3,213** — 3374−161, 3382−169, 3414−201, 3494−281. That
is one ML-DSA-65 signature minus one ECDSA P-384 signature, 3,309 − 96, nine
times, 28,917 bytes.

`--meas_op ONE_BY_ONE` does not merely add constant traffic. It makes the
responder **sign nine times instead of once**.

**教訓** The result: a post-quantum signature is not a per-handshake cost. It is
a per-signed-response cost, and the flow decides how many of those there are.
Both ratios are published, each naming its flow, in `docs/pqc-cost.md` §4 —
because "post-quantum SPDM is N× bigger" without the flow beside it is a number
nobody can reproduce and nobody can falsify, and the two numbers here differ by
half.

The method, which is the part that generalises: **the useful prediction is the
one that is wrong in a specific number.** "The ratio will shrink" is
unfalsifiable — it shrank, and it would have taught nothing. "The difference
will be identical" was wrong by 25,704, and 25,704 divides by 3,213 exactly
nine times, which pointed straight at the cause. A prediction that cannot be
wrong arithmetically cannot be informative when it is right.

And the smaller one, which is this repository's eighth or ninth restatement of
the same thing: the per-message-type table settled hypothesis (1) in one glance
because two independent parsers already agree on it. The work that makes a
question cheap to answer is done before the question is asked.

### "Every capture is truncated", said the check that had just been written

**現象** `spdm_dump` stops partway through the post-quantum arm — its
`LIBSPDM_MAX_CERT_CHAIN_SIZE` is a compile-time constant — so `fields.py` sees
13,365 of 58,736 SPDM bytes, 22.8%. `bench/pcapstat.py` has reported that
shortfall since it was written; `fields.py --check`, which is the tool a
*document's* numbers are checked with, did not. So a line was added to say it.

It reported **every capture in the repository** as truncated, including ones
whose decode is provably complete.

**假設** 1. the truncation flag is being set wrongly by the parser;
2. the new line reads the right value and the value is wrong;
3. the new line does not read the value it thinks it does.

**先驗哪個、為什麼** (3), because (1) and (2) would have made
`bench/pcapstat.py` misbehave too, and it does not — it takes the truncation
branch for the post-quantum arm and the byte-for-byte branch for the classical
one, on the same data, in the same run. One consumer is right and one is wrong,
so the difference is in the consumers.

**根因** `flatten()` renders every value as a **string**, because its purpose is
comparing against a `<!--claim k=v-->` in a document. `"False"` is a true
string. The new line asked `if flat.get("source.decode_truncated")` and got
truthiness from a five-character string.

**教訓** The fix is one line — read the document, not its rendering — and the
shape is one this month has now produced four times: a check that fails for a
reason unrelated to what it checks. `ai` matching `gmail`. A SIGPIPE deciding a
branch. A count of `SPDM_ERROR` standing in for a count of large-response
errors, written *today*, in the same sitting. And this.

They have one thing in common and it is worth naming: **every one of them is a
value crossing a representation boundary** — a word into a regex, a process's
status into a pipeline's, a category into a total, a boolean into a string. The
check itself was right in all four cases. What was wrong was the assumption
that the thing being handed to it still meant what it meant one layer up.

There is no general mechanism for that, which is why the specific ones matter:
a self-test case per boundary. `bench/pcapstat.py --selftest` now builds three
`InvalidRequest` and two `LargeResponse` errors and requires them counted
apart, and four deliberate breaks were applied to a scratch copy to confirm it
refuses each of them. The string-truthiness one has no companion test and is
therefore the weakest of the four fixes, which is stated here rather than
discovered later.

### The badge was red for two days and the script was right

**現象** *"好像 run fail 用 gh 看一下"* — asked after everything else in this
entry was written, committed and pushed. `gh run list`:

```
failure  docs: the front doors of what week seven added   2026-09-14
failure  docs: the week's commands, in the quick reference 2026-09-14
failure  bench: the health check, after the flow moved     2026-09-14
failure  log: the paperwork that covered a different project 2026-09-12
failure  log: day eight, and a sentence reasoned not run    2026-09-12
failure  log: the two defects that exist somewhere else     2026-09-12
success  docs: a runbook command citing last week's run     2026-09-10
```

**Six consecutive red builds**, starting two days before any of today's work.
Every local run of `harness/verify_repo.sh` in that window passed, including
four today.

**假設** 1. something in today's eleven commits broke it;
2. it has been broken since 2026-09-12 and today is incidental;
3. the runner and this workstation differ in something neither reports.

**先驗哪個、為什麼** (2) first, and it is answerable before reading a single
log line: the first red run is `34702651918`, pushed on 2026-09-12, and today's
work did not exist then. That reorders everything — it is not a regression to
find, it is a state to explain. Then (3), by diffing the failures:

```
2026-09-12  FAIL rats/appraise.py self-test failed — a policy that cannot reject is not a policy
2026-09-14  FAIL rats/appraise.py self-test failed — a policy that cannot reject is not a policy
            FAIL opa is not installed, so the appraisal cannot be evaluated
```

One root cause, reported once and then twice. Nothing from this week added a
failure; the second line is 2026-09-13's own change making the same condition
louder.

**根因** **The `verify` job never installed `opa`.** Only the `rats` job did.

`harness/verify_repo.sh` hard-fails without `opa` — deliberately, since
2026-09-13, on the grounds that *a self-test that passes by not running is
worse than no self-test*. That reasoning is correct and the entry above this
one records measuring it. The job that runs that script had an environment
that could not satisfy it.

So two things were true at once and **neither was visible from the other**: the
script was right, and the job was wrong. Locally `opa` is on `PATH`, so every
local run agreed with the script. On the runner it is not, so every remote run
agreed with the job.

★ And `third_party/opa.pin` had been carrying this line the whole time:

```
consumed-by=rats/policy.rego,rats/appraise.py,harness/verify_repo.sh,.github/workflows/ci.yml
```

**The pin already named both the script that needs the tool and the workflow
that has to provide it.** The fact was written down, in the right file, before
the defect existed. Nothing read it.

**教訓** Three, and they are in increasing order of how much they generalise.

The fix: both jobs install `opa`, and the download URL is now read out of
`third_party/opa.pin` rather than written into the workflow, because two copies
of a version are two places for it to drift from the pin — which is the rule
this repository already had and had not applied to its own CI.

The mechanism: `harness/lib/ci_tools_check.py` states the invariant that was
violated — **a job must not run a tool it does not install** — and derives it
from `consumed-by=` rather than from a second list. It is given a copy of the
workflow with the install step deleted, which is the exact state of
2026-09-12, and required to refuse it; it names both jobs.

And the rule, which is the one worth keeping: **"it passes here" and "it passes
in CI" are different claims, and only one of them is the one being made.**
Every summary written this week said `verify_repo.sh` passes. Every one of them
was true, and none of them was the claim a reader of the badge would take from
it. The end-of-day sequence now ends with `gh run watch --exit-status` rather
than with `git push`, because a push is not a result.

There is a fourth, and it is uncomfortable enough to write down plainly. The
repository has a standing warning that **green is not protection**, repeated in
three documents. It had no warning about the opposite, which turns out to be
cheaper to fall into: **red and unread protects nothing either, and it looks
exactly like working.** Six builds is not an oversight, it is a habit, and the
habit was that the badge was something this project produced rather than
something it read.

**`TODO(me)`** — Gate 3 is closed. The version rule is `>=`, four captures
prove it moved exactly one verdict, and CI asserts the whole 2×4 table. What I
am not sure about is whether freezing the old policy is a pattern or a one-off:
it cost forty lines and a structural check, and it is the only reason the claim
"I changed one thing" is checkable. Doing it for every future judgement would
fill `rats/` with fossils. Not doing it leaves the next change unprovable.

**`TODO(me)`** — Gate 4 has two algorithm groups of six and the apparatus for
the other four. What is missing is not arms: it is that `bench/pcapstat.py`
cannot reassemble a certificate chain that arrived through the chunking layer,
so the chain length for every post-quantum arm comes from the decode alone —
one tool, not two. Week 8.

**`TODO(me)`** — `c-drills`. `d8` now exists: contract, tests, stub, validated
four ways. **Eight** drills waiting and **zero** finished. `DONE.txt` has been
empty for the ninth working day running, and the scorecard — the one number
this whole track exists to produce — has eight blank rows. The drills are not
the part of this project that is behind schedule; they are the part that has
not started.

**`TODO(me)`** — `docs/upstream/` now lists **thirteen** candidates and
**zero** submissions. The prepared one is two days older than it was.

**`TODO(me)`** — The badge. Six red builds went unread, and the mechanism
added today only catches the *next* job that runs a tool it does not install.
What I do not have is anything that notices a red build at all — the check
runs inside CI, so a CI failing for a new reason reports it to the same place
nobody was looking. The only fix I can see is the habit, which is now step four
of the daily sequence in `RUNBOOK.md` §11, and a habit is what this repository
replaces with a mechanism wherever it can.

**`TODO(me)`** — What I am least sure about right now: _______________


## 2026-09-14 · Day 10 · a flag that was accepted and ignored, twice, in two different programs

Gate 4 closed. Six algorithm groups, a DataTransferSize sweep on a build made to
have one, two figures, a chunk reassembler, and four upstream candidates. The
entry below is about one shape that turned up three times in one day, because
that is the part worth keeping.

### The parameter with no flag, and the flag that did nothing

**現象** `DataTransferSize` decides whether a message crosses the wire once or as
a chunking exchange, and a chunk costs a whole request/response round trip. It is
the parameter a BMC integrator tunes. `spdm-emu` has no flag for it: it is
`LIBSPDM_RECEIVER_BUFFER_SIZE` minus transport overhead, in a header.

So I patched one in, built a third flavour, and swept six values from 1,024 to
32,768. Twelve arms. Every one exited 0. Every one negotiated exactly the
algorithms it declared. **And every one advertised 32,768.**

**假設** Three, in the order I could test them.

1. **The flag never reached the parser.** Cheapest to check and the most common
   cause of "my flag did nothing" — a typo, or a parse arm that never fires.
2. **The flag reached the parser and the value was overwritten afterwards** by
   something later in initialisation.
3. **The flag reached the right place and the library refused it**, silently,
   because I ignored a return value.

**先驗哪個、為什麼** I checked ① first, and not because it was most likely. It was
because it is the only one of the three that is answered by a file I already had:
the requester's own log, already written, already committed. `grep` on it costs
nothing and eliminates a whole branch. It was there:
`data_transfer_size - 0x00000400`. So the parse fired and ① was gone in about
four seconds.

That left ② and ③, which are both "somewhere inside libspdm", and here I made the
mistake worth writing down: **I tried to answer them by reading.** I read
`libspdm_register_device_buffer_func`, then `libspdm_register_transport_layer_func`,
then `libspdm_check_context`, then every assignment to
`local_context.capability.data_transfer_size` in the library, then
`need_session_info_for_data`, then the capabilities message builder — to establish
that nothing overwrote my value. Which was *true*, and which is why reading could
never have found the answer: **③ is not visible in any of the code that runs. It
is visible only in the value I threw away.**

The thing that answered it in one incremental rebuild was four lines:

```c
libspdm_return_t dts_status = libspdm_set_data(...);
printf("data_transfer_size applied - 0x%08x status 0x%08x\n",
       m_use_data_transfer_size, (unsigned int)dts_status);
```

`status 0x80010002` — `LIBSPDM_STATUS_INVALID_STATE_LOCAL`. The field cannot be
set once the buffers are registered. Twenty minutes of reading, replaced by one
print of a return value I had discarded on the line I wrote it.

**根因** Two, and only one of them is in the patch.

The patch's own bug is that `libspdm_set_data` is the wrong mechanism for this
field, and the right one is to register a smaller receive buffer — which is where
libspdm derives the value from in the first place, so the documented route was
always the simpler one. Rewritten that way it worked first try, and the wire
agreed: `DataTransSize=0x00000400` on both sides.

The reason it *cost* twenty minutes is that **I ignored a `libspdm_return_t`.**
Every call in that library returns one. I wrote the call, did not assign the
result, and then went looking for an explanation in the places where an
explanation could not be.

**教訓** Three, and the third is the one I want to still believe in December.

**① A check earns its place by rejecting something, and this one did on its first
run.** I had added a `DTS=` clause to `check_negotiated.py` that hour, for a
reason that felt like box-ticking: DataTransferSize is not an algorithm, so the
existing negotiation check did not look at it, and it seemed wrong to read eleven
independent variables back off the wire and take the twelfth on trust. That clause
is the only thing standing between this repository and a published
"DataTransferSize sweep" in which the parameter never moved — twelve captures,
each honestly labelled with the value it was *asked* for, showing a beautiful
flat line. Exit codes would not have caught it. Byte totals would not: they *did*
differ between arms, because the arms differ in other ways. **What caught it was
reading the independent variable back out of the message that carries it.** I have
now written that rule into a harness three times — 2026-08-17 for algorithms,
2026-09-14 for this — and both times it found something, and both times I had
thought of it as diligence rather than as a load-bearing part of the experiment.
The rejected run is kept at `bench/data/w8-dts-sweep-20260914T132232Z` because
standing rule 11 asks for evidence that a check rejects, and a directory of twelve
refused captures is better evidence than an argument.

**② "Read the source before writing the flag" is not the whole rule. The other
half is: read the source to find out WHERE to look, then measure.** Week 1's
lesson was the opposite mistake — I read `--help` instead of the source and it
cost a day. The correction overshot. Today I read the source *instead of*
measuring, on a question the source structurally could not answer, because the
failing branch was a return value nobody stored. Reading tells you which
mechanisms exist. It does not tell you which one returned an error. The cheap
instrument beats the careful argument, and an incremental rebuild here is ninety
seconds.

**③ ★ The same shape appeared three times today, in three different programs, and
the third time was mine.** A flag that is accepted, confirmed, and then has no
effect:

- **`--cap` on `spdm_requester_emu`.** Parsed, validated against the requester's
  own capability table, echoed back as `cap - 0x8882f7c6`, stored in
  `m_use_capability_flags` — and only `spdm_responder_spdm.c:174` ever reads that
  variable. The requester ignores it, and tells you it accepted it.

  > ★ **False, corrected 2026-09-29.** `spdm_requester_spdm.c:179` reads it too,
  > and has since 2022; on the pinned build `--cap CERT,CHAL` puts
  > `Flags 0x00000006` on the wire. The `grep` behind this bullet had been
  > shortened by hand and the shortening dropped the requester's two lines. So
  > the shape this entry describes appeared twice that day, not three times,
  > and the two that remain stand. `LOG.md` for 2026-09-29 has how it was found.
- **Every invalid argument in `spdm-emu`** ends `print_usage(); exit(0)`. A typo
  in a flag produces a process that exited *successfully* without speaking SPDM.
  I have now seen this exact shape in DMTF's `CoRimTool.py verify` too, which on
  2026-09-12 reported failure on stdout and exited 0.
- **My own patch**, above. Accepted, echoed, refused, and silent about the
  refusal.

The common structure is that an acknowledgement was produced by a *different*
piece of code from the one that would have acted on it. `cap - 0x...` is printed
by the parser and consumed by nobody. `exit(0)` is written by the error path. My
`printf` reported the value I *asked* for and not the value that took effect. **So
the design rule is: never let a program confirm a request; let it report the
state.** `harness/run_pair.sh` does not print the flags it passed — it prints what
came back off the wire, and refuses the run when the two disagree. That is the
same rule, and it is why today's mistake cost twenty minutes instead of appearing
in a table.

### Two provenance holes, one of which was already written down

**現象** While auditing what the sweep's second build meant, I checked what a
`manifest.json` actually attests to. Two things it does not.

`libspdm` statically links **its own OpenSSL**, from a submodule: 3.5.5. The
system `openssl` is 3.0.13. ML-DSA, ML-KEM and SLH-DSA arrived in OpenSSL 3.5.
Every manifest recorded `openssl_cli: OpenSSL 3.0.13`, every pin said
`crypto=openssl`, and **the library that computed every post-quantum signature
this project has published appeared nowhere.** A reader taking the recorded
version for the backend would conclude the captures are impossible.

And separately: `harness/apply_device_patch.sh` has been leaving
`DEVICE_PATCH.txt` beside `BUILD_PIN.txt` since 2026-09-01, and nothing folded it
into a manifest. Every capture since then came from a binary that is the pinned
commit *plus a patch*, and said so nowhere. (Those captures are still valid — the
patch is inert unless `SPDM_MEASUREMENTS_FILE` is set, and the A/B clears it per
arm — but "still valid" is a thing the reader has to be able to check.)

**假設** Not needed. The interesting question was not what was wrong.

**先驗哪個、為什麼** The question worth asking was **why five weeks of end-of-day
audits did not catch it**, and the answer was in `RUNBOOK.md`. Its obstacles
table has said, since week 7:

> **一個專案裡兩個 OpenSSL,只有一個被釘住**
> *(two OpenSSLs in one project, only one of them pinned)*

**I knew. I wrote it down. In prose.** And then every audit for five weeks read
that line, understood it, and moved on, because the audits check that documents
agree with the repository and that document was *correct*.

**根因** A defect recorded as prose is not a defect that gets fixed. Standing rule
9 exists for exactly this and I had aimed it at the wrong half of the problem: it
requires a published *number* to be re-derivable by a machine, so that facts which
are only stated cannot rot. What it does not require is that a stated *gap* become
a check. So the gap stayed stated, correctly, for five weeks.

**教訓** ★ **The end-of-day audit asks "does what I wrote still match what is
true". It should also ask "is anything I wrote a description of something broken
that nobody is fixing".** Those find different defects. The first is about drift;
the second is about a note that is doing the job of a mechanism. `RUNBOOK.md`'s
obstacles table is full of the second kind by construction — that is what it is
*for* — so the useful discipline is to re-read that table weekly and ask, of every
row, whether it is a constraint (fine, leave it) or a debt (then it needs a
mechanism or a date). The OpenSSL row was a debt wearing a constraint's clothes.
It is now `crypto-openssl-vendored` and `crypto-openssl-version` in three pins,
and the row has been rewritten to say what is still genuinely blocked (signing my
own PQC certificates) rather than what has been fixed.

Two smaller things from the same audit, both worth a line:

- **`--pin-only`.** Backfilling those fields by rebuilding would have replaced the
  binaries behind every published capture in order to fix their provenance, which
  is a worse trade than leaving it wrong. So `build_spdm_emu.sh` gained a mode
  that rewrites a pin from the tree as it stands, carries `built-at` forward, and
  compiles nothing. It then failed silently on the one flavour with no pin yet:
  `sed` on a missing file exits 2, and `set -o pipefail` with `set -e` killed the
  script mid-assignment with nothing printed. The only flavour the option existed
  to serve was the only one it could not serve.
- **`GROUPS` is a bash special variable.** `GROUPS=(...)` is silently ignored and
  `${GROUPS[@]}` returns the current user's group IDs, so the first run of the new
  matrix generated arms called `1000-all`, `27-all` and `20-all`. `set -u` cannot
  catch it — the variable *is* set. Renamed to `ALGO_GROUPS`.

### What the six groups bought that two could not

Short, because the document says it properly. Three things came out of having six
arms instead of two, and none of them was visible at two.

**The gap is a function of the security level.** 8.99× at NIST category 3 and
**10.91×** at category 5, same flow. One matched pair gives a number; two give a
trend, and a trend is falsifiable in a way a number is not.

**Every signature length falls out of a message-size difference and lands on its
FIPS constant exactly.** `CHALLENGE_AUTH` is 142 bytes of content fixed by the
negotiated hash plus one signature. Subtract 142 from the six arms: 96, 132,
2,420, 3,309, 4,627, 7,856. ECDSA P-384 and P-521, ML-DSA 44/65/87,
SLH-DSA-SHA2-128s — **not one of those numbers is an input anywhere in this
pipeline.** This is the best thing measured this week and it was not planned. It
does two jobs at once: it says the instrument is calibrated, and it *proves* the
142 is constant across the arms rather than assuming it, because if the fixed part
moved the residuals would not land on published constants.

**The negotiation is free, byte for byte.** Six VCA-only arms, all 182 captured
bytes, identical whether the thing being agreed is ECDSA P-384 or
SLH-DSA-SHA2-128s. `ALGORITHMS` selects a bit. Then the same 152-byte SPDM
subtotal turned up inside every full capture, which makes two routes to one number
where I had expected to need the standalone arm to *produce* it. It produces
nothing; it corroborates.

And one expectation the plan had backwards. `plan/W08` said `CHUNK` is absent from
the emulator's default capabilities and must be added to observe chunking. It is
present on both sides — `key.c`, plainly. So I inverted the experiment and removed
it from the responder, expecting the post-quantum handshake to fail at certificate
retrieval. **It got cheaper: three fewer round trips and nine fewer bytes**,
because libspdm then windows `GET_CERTIFICATE` to `DataTransferSize` instead of
asking for the whole chain, being refused three times, and chunking. A capability
that is optional in the specification, on by default in the implementation, and
at this chain size a net cost. The finding is about libspdm's requester policy and
the document says so.

### Bookkeeping

**`TODO(me)`** — `docs/pqc-cost.md` was restructured today and its section numbers
moved. `LOG.md`'s 2026-09-14 Day 9 entry points at "§4" of the document as it
stood that morning. I am deliberately not editing that: a dated entry describes
what was true on its date, and rewriting history to keep a cross-reference tidy
costs more than the reference is worth. Every *current* pointer was re-checked
with `grep -rn 'pqc-cost.md.*§'`.

**`TODO(me)`** — SLH-DSA does not complete a handshake on this build. Certificate
retrieval and X.509 verification both work; both signed operations fail; the
`CHALLENGE_AUTH` arrives at exactly 142 + 7,856 bytes so the responder signed
correctly and at the right length. What is left is verification, and the status is
unrecoverable because `TARGET=Release` compiles libspdm's debug output out. **A
`Debug` build is the next step and it is a whole rebuild, so it is not today's.**
Filed as upstream candidate 16 with the bisection as evidence.

**`TODO(me)`** — MCTP packetisation is still computed, not measured. No
`CONFIG_MCTP` in this kernel and no QEMU installed. The chunk model is validated
against twelve captures over a 32× range; the MCTP arithmetic is validated against
nothing, and is labelled `[computed]` at every appearance. Gate 5's problem.

**`TODO(me)`** — `c-drills`. Eight drills waiting, **zero** finished, tenth
working day. `c-drills/mock/round1.md` now exists: two problems, forty-five
minutes, the rules, and a review sheet. The paper is mine to set and the answers
are not mine to write — the number that track exists to produce is how many
compile errors a paper version has when it is first typed in, and an
implementation written by anything but him sets that number to nothing.

**`TODO(me)`** — `docs/upstream/` lists **seventeen** candidates and **zero**
submissions. Four arrived today. The prepared one is three days older than it was.
Seventeen findings and no conversations is starting to be its own finding.

**`TODO(me)`** — What I am least sure about right now: _______________

---

## 2026-09-18 · Day 11 · the case chosen to discriminate, which discriminated nothing

Gate 5 closed, both routes. A handshake over a real Linux MCTP link with real
endpoint IDs, real routing, kernel-allocated tags and real packetisation; and an
SPDM message across a real PCIe DOE mailbox. `docs/fragmentation.md` no longer
opens §5 with *"No packet count here has been observed."*

Three things happened today that are worth keeping, and the order matters: the
first is about a blocker that was never a blocker, the second is about a claim
that had been published for three weeks and was arithmetically false, and the
third is about two runs of one experiment that disagreed for two different
reasons, neither of them the thing being measured.

The second is the one to read.

---

### 1. Eight weeks of "the kernel does not have it" was a sentence, not a constraint

**現象** Since 2026-08-11 every MCTP packet count in this repository has carried
a `[computed]` label, because:

```console
$ zcat /proc/config.gz | grep CONFIG_MCTP
# CONFIG_MCTP is not set
```

That is accurate and it was treated as the end of the matter. `docs/roadmap.md`
scheduled Gate 5 for week nine and the week-nine plan's own stop-loss said that
if the kernel had no `CONFIG_MCTP`, "the cost of changing kernels is too high —
skip it and record it in `env-baseline.md`."

**假設** Three ways to get a kernel that has it.

1. **Rebuild the host kernel.** Microsoft publishes the WSL2 source, twenty
   minutes, one line in `.wslconfig`, reversible.
2. **Extract a distribution kernel and boot it in QEMU.** Ubuntu's own 6.8 has
   `CONFIG_MCTP=y` and `CONFIG_MCTP_SERIAL=m` — I checked the `.config` in the
   headers package rather than assuming.
3. **Build a guest kernel with everything compiled in, and give the guest the
   host's filesystem as its root over virtio-9p.**

**先驗哪個、為什麼** Not the cheapest. The one whose failure mode I could live
with.

★ (1) is the shortest path by a wide margin and I rejected it before trying it,
for a reason that is the whole argument of this repository: **`host_kernel` is
recorded in twenty-five `manifest.json` files in `bench/data/`.** Replacing the
host kernel makes every one of those lines name a kernel that no longer exists
on the machine. ADR 0001 keeps two spdm-emu builds rather than one for exactly
this reason and ADR 0009 adds a third rather than rebuild `pqc` with different
buffers. **A kernel is a build.** The rule does not stop applying because the
artifact is bigger.

(2) needs modules, modules need an initramfs, and an initramfs is a dependency
chase with a boot failure at the end of each wrong guess. (3) removes that
entire class: 9p, virtio and MCTP all `=y`, no modules, no initramfs.

**根因** The blocker was never "this machine cannot run MCTP". It was **"this
machine's kernel cannot"**, and those are different sentences that happen to be
true at the same time. The subsystem did not have to be on the host. It had to
be somewhere the same binaries could run — and a guest whose root filesystem is
the host's own is somewhere the same binaries can run, from the same paths,
against the same certificates. `spdm_requester_emu`, built in week one,
unchanged.

Boot to payload: 5.6 seconds. Kernel build: thirteen minutes, once.

**教訓** **A constraint stated about one machine is not a constraint about the
work.** I spent eight weeks labelling numbers `[computed]` and writing careful
sentences about why they were not measured, and every one of those sentences was
true. None of them was the question. The question was "where can this run", and
I never asked it because the answer to "can this run here" was so clearly no.

The generalisation, which is the part I want to keep: when a capability is
missing, the useful move is not to look for a way to add it *here*. It is to ask
what the smallest thing is that must be true, and then to notice that "here" was
never in the requirement. The requirement was that the binaries, the
certificates and the analysis be the same. A virtual machine sharing the host's
filesystem satisfies that more exactly than a rebuilt host kernel would have,
because a rebuilt host kernel changes the thing all the previous evidence was
recorded against.

ADR 0010 is the decision. It says "a kernel is a build" in those words, because
that is the sentence that took eight weeks.

---

### 2. ★ The case chosen to separate two formulas, which separated nothing

This is the one worth the entry.

**現象** With a real link available, the first thing to do was not to run the
handshake. It was to calibrate: send messages of chosen lengths, count packets,
and check the formula `docs/fragmentation.md` has been publishing since
2026-08-28.

That document names the case that does the separating:

> `bench/exp04_fragmentation.py --selftest` contains the case that separates the
> two formulas rather than one they agree on: a 177-byte message at MTU 64 is
> **3** packets (`ceil(178/64)`), and the subtract-the-header version says 4
> (`ceil(177/59)`).

I put 177 in the calibration set because of that sentence, ran it, got 3
packets — and then, writing the table, computed `ceil(177/59)` to fill in the
"wrong formula" column.

**`59 × 3 = 177`.** It is 3. The two formulas agree at 177.

**假設** Three, and I could test all of them in under a minute, which is itself
the point.

1. **I have the wrong rival formula.** Maybe the subtract-the-header version is
   `ceil((L+1)/(MTU-4))` or `ceil(L/(MTU-4))`, and one of those gives 4 at 177.
2. **The selftest is checking something else and the prose is a bad summary.**
3. **The claim is simply false and nothing ever evaluated it.**

**先驗哪個、為什麼** (1), because it is the only one that would leave the
document correct, and because being wrong about which formula is the rival is a
more interesting error than being wrong about arithmetic. Two lines of Python:
`ceil(178/60) = 3`, `ceil(177/60) = 3`. No variant gives 4.

Then (2), by reading the selftest, which took ten seconds:

```python
if mctp_packets(177, 64) != 3:
    bad(...)
```

**根因** (3), and the mechanism is specific enough to be worth naming.

**The rival formula was never written down as code.** It existed in a comment
and in a paragraph of prose, and the assertion underneath it checked only that
*the right formula gave the right answer* — which it would have done just as
happily at 64, or at 128, or at any of the 300 lengths in 1..399 where the two
candidates agree. The test could not have failed for the reason it claimed to
exist. It was a check about one hypothesis, captioned as a comparison of two.

And the caption was load-bearing. The whole paragraph exists to make a
methodological point — *do not test where the hypotheses agree* — and it
illustrates that point with a case where they agree.

**教訓** This repository already has a rule for the shape next door. Standing
rule 11: *a check is worth what it rejects, and something has to prove it
rejects.* Rule 15: *a drill whose failure mode cannot occur teaches a
superstition.* Both are about checks. Neither covers this, because what failed
here was not a check — it was a **claim about two things, that only ever touched
one of them**.

★ So rule 18, added today: **a claim that two things differ has to evaluate both
of them.** Not describe the second one. Evaluate it, in code, in the same
process, and assert the difference.

The fix is not a corrected number. `mctp_packets_subtract_header()` is now a
function beside the real one; the selftest computes the separating lengths
(`[60, 61, 62, 63]` are the smallest) rather than naming one; 177 is pinned as a
case that must reproduce and must **not** discriminate, so the error cannot come
back quietly; and `--observed` now prints the rival's answer beside the model's
for every message in a capture and says how many of them actually separate the
two. The calibration run reports **7 of 12**. The post-quantum handshake reports
**14 of 46**. A capture that separated nothing would now say so in one line.

That last part is the bit I would not have thought of before today. It is not
enough for the *test suite* to discriminate. The **evidence** has to carry its
own discriminating power on its face, because the next person to read the table
is going to read the table and not the selftest.

What it cost: about twenty minutes, all of it after the measurement was already
correct. What it would have cost in an interview, asked "how do you know that
formula is right", is the whole answer.

---

### 3. Two runs of one experiment, two different numbers, neither of them the link

**現象** The first full run reported 953 MCTP packets for the post-quantum arm
and the model reproduced every message. I changed the calibration lengths and
re-ran. **920 packets**, and eighty-six complaints of the form:

```
packet 48: continuation for (8, 9, 0, True) with no SOM before it
```

A start-of-message packet missing is what a *lossy link* looks like from the far
end. I had built the link out of a pty pair, which has no flow control worth the
name, so that reading was available and comfortable.

**假設**

1. **The link dropped packets.** The pty buffer overflowed under a burst of
   nine hundred.
2. **The bridge lost them.** A `sendto` that returned short and was not checked.
3. **The capture lost them.** The measurement, not the thing measured.

**先驗哪個、為什麼** (3) first, and not because it was most likely — I thought
(1) was. Because it was the only one that would invalidate *the instrument*
rather than produce a finding about the link, and an instrument that is wrong
makes every other hypothesis untestable. Also it was the cheapest: the interface
counters were already in the sidecar.

`tx_dropped 0`, `rx_errors 0`, at both ends. The link had lost nothing. The
`AF_PACKET` socket had: a Python loop doing one `select` and one `recvfrom` per
packet cannot keep up with a burst of nine hundred, and the socket discards what
it cannot buffer. **33 packets, silently.**

Fixed — bigger buffer, drain to `EAGAIN` rather than one packet per `select`,
and `PACKET_STATISTICS` read at the end so a non-zero drop count fails the
capture — and re-ran.

**237 packets** where 368 were sent, and now *every* packet was an orphan
continuation. The first record in the file had `SOM` clear.

**根因** Two faults, found in the order they could be told apart, and the second
was hiding behind the first.

The second one: the capture started two thirds of the way through. The guest
runs `python3` out of a root filesystem exported over 9p, so the interpreter's
own start-up — every import, stat and read — crosses that. The generator was
started after `sleep 0.7`. **A sleep is not a synchronisation primitive**, and
the failure mode is not an error, it is a plausible number.

**教訓** Both faults produced *plausible output*. Not a crash, not a non-zero
exit — a packet count, in the right format, that a reader would have believed.
The first symptom of the second fault was a page of complaints about the link,
which is a diagnosis of the wrong subsystem produced confidently by a correct
analysis reading a broken input.

★ Rule 17, added today: **an instrument reports its own losses, or its output is
not a measurement.** The capture now reads the kernel's own drop counter and
refuses itself on a non-zero value; it creates a readiness file after `bind()`
and the traffic generator blocks on that file instead of on a duration; and
`--observed` compares the capture's packet count against the interface counters
for the same window.

★ And rule 13 earns its keep here, which is the detail I want on the record:
**the two faults are caught by different checks, and neither check can see the
other's fault.** The interface-counter comparison cannot detect a late start —
the counters are read when the capture starts, so a late start makes them agree
perfectly. The reassembly check cannot detect a uniform loss that happens to
take whole messages. Two failures, two mechanisms, and a suite with only one of
them would have reported twice the coverage it had.

This is the third time this project has found that a green result came from a
tool answering a slightly different question than the one asked. 2026-08-11 was
`$?` from three programs. 2026-09-14 was a flag parsed and never read. Today was
an instrument that could not report its own loss. **The shape is constant: the
thing that reports success is not the thing that was supposed to succeed.**

---

### What the day produced

| | |
|---|---|
| Gate 5, route ③ | both arms over a real MCTP link. **A0 115 packets, P2 953**, model reproduces every one, `tx_dropped` 0 |
| Gate 5, route ② | `lspci -vvv` sees a DOE capability; DOE Discovery enumerates three protocols; one `GET_VERSION` returns `VERSION` advertising 1.0–1.4 |
| ★ the control | the same two handshakes at the message layer are byte-identical to week eight's socket-line captures — 22/6,559 and 46/58,966, same per-message length sequence. **The transport changed nothing about the protocol** |
| ★ the transport result | **packet ratio 8.29× where the byte ratio is 9.11×**, because a transmission unit is charged whole. On a bus where per-packet cost dominates, 8.29 is the number to quote, and no socket capture can say so |
| new claims in `bench/claims.json` | five, including both controls, re-derived at tolerance 0 |
| new standing rules | 17 and 18 |
| new ADR | 0010 — a kernel is a build |
| retired sentence | *"No packet count here has been observed."* |

**A number that got smaller.** `docs/fragmentation.md` used to say the MCTP
column was `COMPUTED`. It now says `MEASURED since 2026-09-18` — at one
transmission unit. 128 and 256 are still computed and still labelled, because
`mctp-serial` fixes its MTU at 68 in the driver and no other value is reachable
on that binding. That is stated where the table is, not in a closing section.

---

**`TODO(me)`** — `c-drills`. Eight drills, **zero** finished, eleventh working
day, `SCORECARD.md` still eight empty rows, `mock/round1.md` set on 2026-09-14
and still not sat. This is now the largest gap in the repository by a wide
margin and its shape has not changed since Day 10: the project track is
producing work for a track that has never started. The implementations are not
mine to write — the number that track exists to produce is how many compile
errors a paper version has when it is first typed in, and an implementation
written by anything else sets that number to nothing.

**`TODO(me)`** — Two upstream changes are now prepared and not sent. The
`openbmc/spdm` README is written against the review that killed the 2025 attempt
and passes OpenBMC's own prettier and markdownlint; the DMTF `CoRimTool.py` fix
has been ready since 2026-09-12. **Eighteen findings and zero conversations.**
The number of findings is no longer the interesting quantity.

**`TODO(me)`** — SLH-DSA still does not complete a handshake on this build, and
the status is still unrecoverable under `TARGET=Release`. Unchanged from Day 10.

**`TODO(me)`** — The DOE route sends one message. A full handshake over DOE
needs either an in-kernel CMA-SPDM requester — which arrives in a later Linux
than 6.12 — or a userspace SPDM state machine, which is libspdm's job and not
`doe_probe`'s. Named rather than left as an absence.

**`TODO(me)`** — What I am least sure about right now: _______________

## 2026-09-20 · Day 12 · the instrument said I was wrong, and the instrument was wrong

Gate 6's upper half. DMTF's own conformance suite, run four ways against this
project's responder; libspdm's own fuzz targets, seeded from this project's own
captures and measured against the corpus upstream ships; and a coverage figure
so that "no crashes" has a denominator.

Two things are worth keeping and they point in opposite directions. The first is
a claim I was able to make stronger than expected — the suite reports four
failures and the device is not at fault, and that is **proved** rather than
argued. The second is a claim I had to withdraw: the sentence this week was
supposed to produce about fuzz seeds is false, and I have the numbers that say
so.

The second is the one to read.

---

### 1. Four FAILs, and how to tell whose fault they are

**現象** `SPDM-Responder-Validator`, at the submodule commit `spdm-emu 4.0.0-rc`
already pins, reports eight failing assertions against this responder. Four of
them are in `CHALLENGE_AUTH` and all four carry the same message:

```
test assertion 6.2.7  - FAIL response signature
test assertion 6.3.7  - FAIL response signature
test assertion 6.12.7 - FAIL response signature
test assertion 6.13.7 - FAIL response signature
```

A signature that does not verify is the worst thing a conformance report can
say about a device. It is also the thing a device owner is least equipped to
argue with.

**假設** Three, and the third is the one nobody reaches for first.

1. **The responder's signature is wrong.** Some transcript the responder
   includes and the specification does not, or an off-by-one in a length.
2. **The suite is testing something this configuration does not support**, and
   the FAIL is a capability question wearing a cryptography costume — the same
   shape as the other four failures, which are `MutAuthRequested` and are
   plainly configuration.
3. **The suite is wrong.** Not "the suite tests something optional", but: the
   assertion is unsatisfiable for a reason that lives inside the suite.

**先驗哪個、為什麼** None of them first. **The discriminating fact first**, and
it was free.

The case names encode which messages each case sends. Reading them out of the
source rather than from the documentation:

| case | mask | result |
|---|---|---|
| 6.1 `A1B1C1` | VCA + `GET_DIGESTS` + `GET_CERTIFICATE` | PASS |
| 6.2 `A1B2C1` | VCA only | **FAIL** |
| 6.3 `A1B3C1` | VCA + `GET_DIGESTS` | **FAIL** |
| 6.14 `A1B4C1` | VCA + `GET_CERTIFICATE` | PASS |

6.14 omits the digests and passes; 6.3 performs them and fails. **The
certificate fetch is necessary and sufficient and the digests are irrelevant.**
That single comparison removes hypothesis 1 almost entirely — a transcript
defect would not be conditional on whether the *requester* fetched a
certificate — and it points at a missing input rather than a wrong output.

Reading the source then gives the mechanism in three lines: the case's setup
fetches the chain at `:202`, the case body calls `libspdm_init_connection()` at
`:363`, that sends `GET_VERSION`, `GET_VERSION` calls `libspdm_reset_context()`,
and `libspdm_reset_context` frees `connection_info.peer_used_cert_chain[]`.

**And there I stopped, because a mechanism read out of source is a story.**
2026-09-12 is in this file because a story exactly that plausible — "the key is
constructed wrongly, therefore the verifier accepts nothing" — was true and
incomplete, and acting on it alone would have turned a verifier that accepts
nothing into one that accepts anything. Standing rule 19 came out of that day.
So the story does not get published; the arithmetic does.

**根因** `harness/challenge_verify.py` rebuilds `M1M2 = A || B || C` from the
capture and hands the verification to OpenSSL — this file owns structure,
OpenSSL owns cryptography, which is `certs/check_chain.py`'s division and its
words. ★ **It calibrates before it answers**: it verifies the nine connections
that *did* fetch the certificate and that the suite passes, and only if all nine
verify does it report on the two that did not.

```
calibration   9 of 9 verify
disputed      2 of 2 verify
  packet 284   M1M2  266 B (144 +   0 + 122)  -> True
  packet 306   M1M2  370 B (144 + 104 + 122)  -> True
```

The middle term is the finding in one number: 1,775 bytes of certificate
exchange in the transcripts that pass, **0** and **104** in the two that fail,
and the signatures over those shorter transcripts are good.

**So: the responder is correct, the specification is not involved, and the
conformance suite reports a conforming device as non-conforming.** Upstream
candidate ⑲.

**教訓** Two, and the second is the general one.

★ **A calibration step is what converts a tool's verdict into evidence.** The
verification tool could have been written to answer only the disputed question.
It would have produced the same `True` twice and been worth nothing, because a
reader cannot distinguish "the signatures are good" from "the transcript model
is wrong in a way that happens to verify". Checking it first against the case
everyone agrees about is what makes the disagreement mean something — and the
tool exits 1 without offering a verdict if the calibration fails, so the order
is a mechanism rather than an intention.

★★ **And the general one: when a measuring instrument disagrees with the thing
being measured, the instrument is a hypothesis too.** I have spent eleven weeks
building tools that check this project's claims. This is the first week one of
those tools was pointed at somebody else's tool, and the answer was that the
other one was wrong. The reflex when a respected reference implementation says
your device fails is to look at your device; the reflex that produced this
result was to ask what would have to be true for the suite to be right, notice
that it needed a public key it did not have, and then go and check.

---

### 2. A sentence I had planned to say, and the measurement that withdrew it

**現象** The plan for this week names the seed corpus as one of three things
the fuzzing half is worth doing for:

> *"My fuzz seeds are not random, they are messages extracted from my own real
> handshake pcaps. AFL needs a structurally valid input to mutate from —
> give it random bytes and it will spend millions of executions circling the
> version field of `GET_VERSION`."*

The first half is true and I built the exporter for it. The second half compares
against something nobody does.

**假設** Two readings of "better", and they are not the same claim.

1. **Better than random bytes.** Trivially true, and worthless: no one seeds a
   fuzzer with random bytes, so the comparison has no opponent.
2. **Better than the corpus libspdm already ships.** `unit_test/fuzzing/seeds/`,
   69 directories, 81 files, mostly one hand-written seed per target. This is
   the real rival and it is the one standing rule 18 requires to be evaluated:
   *a claim that two things differ has to evaluate both of them.*

**先驗哪個、為什麼** The second, because the first cannot fail. `afl-showmap -C`
executes an entire corpus and reports the union of the edges it reached —
deterministic, so a single value rather than a distribution, and comparable
across corpora by construction.

**根因** The first run drew seeds from the two published handshakes, `A0-all`
and `P2-all`. It lost.

```
  target                          upstream   mine   both   added
  test_spdm_responder_algorithms       601    378    601      +0
  test_spdm_responder_version          442    442    442      +0
```

378 against 601 on `algorithms`, and **zero** edges added to upstream's corpus.
Ten of seventeen targets could not be seeded at all.

The reason is not about fuzzing. **Two successful handshakes contain exactly one
well-formed message per type and nothing else** — no version mismatch, no
invalid parameter, no error path, because a handshake that took one would not
have completed. And ten targets were empty because no capture in this repository
contains a `KEY_EXCHANGE`: `harness/lib/arms.sh` pins `--exe_session NO_END`,
which does not include `EXE_SESSION_KEY_EX`, and **no arm of this project's A/B
has ever established a secure session.** That file has said so in its own
comment since it was written in week eight. It took a fuzz corpus to make the
consequence visible.

Adding one capture — the conformance run, which sends malformed and
version-mismatched requests *deliberately* — reversed it:

```
  test_spdm_responder_algorithms       601    685    711    +110
  test_spdm_responder_capabilities     436    535    535     +99
  test_spdm_responder_measurements    3630   3744   3744    +114
```

**Same tool, same method, different source run.** And even then, on three of
thirteen comparable targets my corpus still reaches fewer edges than upstream's
single hand-written seed, and on five the union exceeds both — the two corpora
are **complementary rather than ordered**, which is a more useful finding than
either of the two sentences I might have written.

**教訓** ★ **A seed is not good because it is real. It is good because the run
it came from went somewhere.** "Real" is a property of provenance and it feels
like a quality argument; it is not one. The quality argument is about coverage
of *behaviour*, and a capture of a run that succeeded is a capture of the happy
path by definition.

★★ And the methodological half: **the first run is committed, with its losing
numbers.** `w10-fuzz-20260919T185226Z` produced a table where my corpus adds
nothing, and deleting it and keeping only the run that won would have left a
page asserting exactly what this week disproved. The pair is the finding.

---

### 3. Deviations from `plan/W10`, with reasons

`CLAUDE.md` asks for the reason rather than the conclusion. The plan was
written on 2026-08-16; seven of its statements did not survive contact.

| plan said | actually | why it matters |
|---|---|---|
| the validator has **20 test groups** | the README documents 20; **12** have a source file. PSK, encapsulated, CSR, `SET_CERTIFICATE` and chunking have no implementation | saying "twenty groups" to anyone who has read the tree converts "has done this" into "has not read it" |
| `libspdm` has **six fuzz targets** | six target *families*, **about sixty-nine** individual targets | an order of magnitude, in the direction that makes upstream look less thorough than it is |
| my seeds beat random seeds | the rival is upstream's shipped corpus, and on three targets **it wins** | §2 |
| `spdm-emu`'s disclaimer, quoted and marked "✅ quoted correctly" | the quote in the plan is a paraphrase. The actual text is *"This package is only the sample code to show the concept. It does not have a full validation such as robustness functional test and fuzzing test. It does not meet the production quality yet."* | a paraphrase in quotation marks is the thing standing rule 7 exists to prevent, and it was marked as checked |
| Friday: check whether the `openbmc/spdm` change got a reply | it was never sent. `docs/upstream/README.md` rows 42–43 have said `TODO(me)` since September | nothing to check. What the day became instead is in §4 |
| run `./bin/test_spdm_fips` | it **refuses to run**: `LIBSPDM_FIPS_MODE` is `0` in `spdm_lib_config.h:139` and the test says *"valid only when LIBSPDM_FIPS_MODE is open"* rather than passing vacuously | good test design, and it means the FIPS vectors are **not** exercised here. `docs/threat-scope.md` says so |
| the `rats` CI job arrives in W11 | it has existed since 2026-09-12 | `CLAUDE.md` still carries the stale sentence; the file is the author's to change |
| DoD: `LOG.md ≥ 46`, `commit ≥ 96` | 13 entries and 170 commits before today | different counting bases. Entries here are per *day*, not per event. Recorded rather than silently ignored |

None of these changed the shape of the week. All seven are the same failure
mode — a planning document written before the tree was read — and the response
is the one this project already uses for version numbers: **the tree is the
truth and the document gets corrected.**

---

### 4. Three bugs I wrote today, and what each one cost

Worth recording because all three are in the harness rather than in the thing
being measured, and all three had the same symptom: **no error.**

**The proxy that never stopped.** `run_validator.sh` started
`harness/tamper_proxy.py` without `--once`. Its `run()` loops on `accept()`
forever, so the arm's handshake completed, its capture was written, and the
script hung on `wait` with every artifact correct. Cost: one aborted run,
removed because it had no manifest and therefore, by this repository's own rule
3, no result. The fix is one flag and eight lines of comment saying why.

**Sixty-nine fuzz targets counted as failing unit tests.** `run_coverage.sh`
discovered its test binaries as `test_*` in `build_cov/bin`. A GCC build of
libspdm also produces every fuzz target, uninstrumented, and a fuzz target run
with no argument prints `file error` and exits 1. The first run reported "77
unit tests, 6 failed" — and six failures would have gone into
`docs/negative-tests.md` as if the library were broken. The exclusion is now
taken from the directory names under `unit_test/fuzzing/` rather than from a
pattern.

**A `grep` that matched nothing.** Truncating the 24 MB of test chatter used a
`grep | grep -v | tail` pipeline inside a command group, under `set -e` and
`pipefail` from `lib/common.sh`. A test whose output format the pattern did not
match returned 1 and took the whole script down *between two passing tests*.
Symptom: a run directory with nine kilobytes in it and no manifest.

★ **All three produced a plausible-looking intermediate state rather than a
failure**, which is the property standing rule 17 was written about in September
for captures. It is not specific to captures.

---

### 5. What went right, recorded so it can be repeated

- **The control came first, again.** `proxy-inert` was run before
  `proxy-flip-sig` and asserted to reproduce the baseline exactly. Without it,
  the single regression in the tampered arm would be indistinguishable from a
  proxy that cannot forward a 1.6 MB conformance run.
- **The transcription was checked rather than trusted.** The `--cap` list minus
  `MUT_AUTH` is transcribed from `key.c`, and the assertion is not that the
  transcription is right — it is that the two captures' `Flags` words differ in
  `MUT_AUTH_CAP` and nothing else, **in every negotiated version**. A missing
  bit in the list fails that check by name.
- **The advisory identifiers stayed out.** `plan/W11` names four. None has been
  checked against a primary source from this machine, so `negative/negative.h`
  says so and W11 fetches them. A wrong identifier attached to a real class is
  worse than no identifier.
- **The freshness check happened immediately before the offer.** Both prepared
  upstream changes were re-checked today rather than assumed: `DMTF/spdm-emu` is
  still at `ea77f25`, `openbmc/spdm` still has no README and is zero commits
  further on, and the README's linters were re-run with configs fetched today.
  A change verified in September and sent in October is a change verified
  against a repository that no longer exists.

## 2026-09-22 · Day 13 · four identifiers that were right, and a URL that was not

Gate 6's lower half. The three advisory classes written as tests that can fail,
the identifiers checked against their primary sources, and — because the
question was there and the evidence was reachable — whether this project's own
two builds carry the defects.

Four things worth keeping. The first is the one I did not expect to be a
finding at all, and the last is a prediction of mine that the machinery
refused.

---

### 1. Every identifier was correct and the obvious URL returned 404

**現象** `plan/W11` names three GHSA identifiers and one CVE. W10 refused to
write any of them into a source file — standing rule 7 — so the first task of
the week was to check them. The first request returned 404. So did the second
and the third:

```
404  https://api.github.com/advisories/GHSA-m4wc-xmvg-369f
404  https://api.github.com/advisories/GHSA-j54w-759w-xj3m
404  https://api.github.com/advisories/GHSA-chjj-xvqx-c8w4
404  https://cveawg.mitre.org/api/cve/CVE-2026-61810
```

Four for four, from two independent databases.

**假設** Three, and they are not equally likely.

1. **The identifiers are wrong.** A plan written weeks ahead naming four
   plausible-looking advisory IDs is exactly the shape of a fabricated
   citation, and rule 7 exists because that shape is common.
2. **The advisories exist somewhere else.** GitHub's *global* database ingests
   advisories for packages in ecosystems it knows — npm, PyPI, Go. A C library
   built with CMake is in none of them.
3. **The request needs authentication.** Plausible for a rate limit, less so
   for a 404.

**先驗哪個、為什麼** (2), and on grounds that had nothing to do with the
advisories.

**A 404 from an aggregator and a 404 from the owner are different claims, and
only one of them had been made.** Every one of those URLs asks a database that
collects other people's advisories. The repository that publishes them had not
been asked, and asking it is one request.

The second reason is about the plan rather than the protocol: the surrounding
details were *internally consistent in a way fabrications usually are not*. The
CVSS vector `AV:A/AC:L/AT:P/PR:N/UI:N/VC:N/VI:H/VA:N` scores to 6.0 under the
4.0 metrics, the affected ranges `3.4–3.8.1` and `3.0–3.8.1` fit a real release
history, and the five internal anchor names were spelled the way a real
document spells them. A wrong identifier usually arrives with wrong
neighbours.

**根因** All three are **repository advisories** on `DMTF/libspdm`, published
through GitHub's per-repository security advisory feature, and never ingested
into the global database because libspdm is not in a package ecosystem it
covers. One request to `api.github.com/repos/DMTF/libspdm/security-advisories`
returned all five advisories the project has ever published, 2023 and 2026.

And the checking produced three facts I would have got wrong by assuming:

| | |
|---|---|
| **two of the three have no CVE at all**, and they are the two with the *higher* score — 6.9 against 6.0 | DMTF-2026-0001 says why: *"due to the unlikely chance of implementation in a production device, no CVE has been issued"* |
| `CVE-2026-61810` is in **neither** NVD nor MITRE's CVE Services | GitHub is a CNA and assigned it; the record had not propagated |
| libspdm 3.8.2 was published **133 seconds** after the advisory it fixes | 19:23:38Z and 19:25:51Z on 2026-04-03 |

**教訓** **Whether an identifier resolves is a property of the database you
asked, not of the identifier.** So a citation has to carry the URL that
*resolves*, and this repository now pins one per advisory
(`third_party/dmtf-2026-000N.pin`) with the retrieval digest and an
`in-global-advisory-database=no` field, because the absence is the part a
reader will trip over.

The stronger version, which is about how to answer a question rather than how
to cite one: **when a lookup fails, the next question is "did I ask the thing
that owns the answer", not "is the answer wrong".** I had three hypotheses and
the cheapest discriminating request settled it in twenty seconds, which is
2026-09-20's lesson arriving in a different costume — *the discriminating fact
first, and it was free*.

---

### 2. A capability that 96 captures advertise and an intersection reported absent

**現象** The exposure checker needs to know whether the responder advertises
`MEL_CAP` and `CHUNK_CAP`, because DMTF-2026-0002 requires both. Its first
version took the **intersection** of the responder flags over every committed
capture and reported `CHUNK_CAP` **absent** — which would have turned the
verdict from AFFECTED into PRESENT-NOT-REACHABLE.

**假設** (a) the responder genuinely does not advertise it; (b) the flags
parser is reading the wrong side of the exchange; (c) some captures clear it.

**先驗哪個、為什麼** (c), immediately, because **this repository contains arms
named after doing exactly that.** `A0-nochunk` and `P2-nochunk` exist so that
`docs/pqc-cost.md` can compare a chunked fetch against a windowed one; clearing
`CHUNK_CAP` is their entire purpose. The hypothesis was not a guess about the
data, it was a memory of why the data exists.

**根因** 96 of 98 captures advertise it. Two clear it deliberately. An
intersection over a set that includes deliberate negative controls reports the
controls as the configuration.

**教訓** **"The configuration lacks X" and "an experiment removed X" are
different facts, and a set intersection erases the difference.** The tool now
reports a count — `MEL_CAP and CHUNK_CAP advertised together in 96 of 98` — and
a precondition is satisfied when at least one capture shows all the bits it
needs, with the count printed beside the verdict.

★ And the general form, which is the half worth carrying: **a negative control
is data that is supposed to disagree, so any aggregate computed across a corpus
that contains one is computing something else.** This repository has spent ten
weeks building arms whose job is to differ. Every statistic over "all captures"
is now suspect by default, and the two that exist are counts rather than
intersections.

---

### 3. The first draft of the sanitizer demonstration did not compile, and that was the result

**現象** `negative/test_oversized_field.c` was meant to show that
AddressSanitizer reports an overflow out of a bare `char[64]` and says nothing
about the same overflow into the next member of an enclosing struct. It did not
build:

```
error: '__builtin___memcpy_chk' forming offset [64, 71] is out of the
bounds [0, 64] of object 'cn' with type 'char[64]' [-Werror=array-bounds=]
```

**假設** (a) the test is wrong; (b) `-Werror` is too strict for a deliberate
overflow; (c) the compiler is telling me something.

**先驗哪個、為什麼** (c), because of *which* builtin is named. `__builtin___
memcpy_chk` is `_FORTIFY_SOURCE`'s fortified `memcpy`, and it only appears when
the compiler can prove a size — so the diagnostic is not a style complaint, it
is a static bounds check that fired. And it fired on the **bare array** half
and not on the struct-member half, which is the same asymmetry the runtime
demonstration was written to show, one layer earlier.

**根因** `__builtin_object_size` of a sub-object reports the size of the object
that *encloses* it, so `f.cn` is 320 bytes to the fortifier and `cn` is 64. GCC
therefore rejects one and not the other — and it can only do either because the
length was a literal `72`.

**教訓** **The static check draws the same line the sanitizer draws, and it
only draws it when the length is a constant.** A firmware length is never a
constant: it is a field off the wire. So the demonstration makes the length
`volatile`, which is what makes it honest rather than a compiler exercise, and
`negative/asan_demo.sh` now asserts both halves at run time so that a toolchain
upgrade changing either answer turns the build red instead of quietly
invalidating a paragraph in `docs/negative-tests.md`.

★ The line worth keeping: **three layers were supposed to be watching this
overflow — the compiler, the sanitizer, and the bound in the code — and each of
them watches a different subset.** Which is rule 11 pointed at the instruments
rather than at the code: *a check is worth what it rejects*, and until this
week nothing here had established what AddressSanitizer rejects.

---

### 4. ★ A prediction of mine that the machinery refused

**現象** Each negative test declares, in advance, exactly which cases a given
deliberately-wrong implementation must move. `test_transcript_coverage.c`
defect 3 — *the whole message is demanded, authenticator included* — was
declared to move cases 0, 4 and 6, the three that expect `NEG_OK`. The runner
refused it:

```
[3] **BAD**  the signature appended to its own
             got      NEG_OK   <-- the input was ACCEPTED
WRONG DOOR   1 case(s) moved that were not predicted to
```

**假設** (a) the runner's set comparison is wrong; (b) case 3 is redundant with
another case; (c) the prediction is wrong.

**先驗哪個、為什麼** (c), because the other seven defects had just passed on the
same comparison code, and because the report named the direction: the
unpredicted case was **ACCEPTED**, not merely moved. A comparison bug does not
produce a coherent severity. And "accepted" is a specific enough claim to check
by hand in one line.

**根因** Case 3 feeds a transcript whose last slice covers the whole `FINISH`
including its signature — and defect 3 demands exactly that. **The one mistake
refuses every correct transcript and accepts the one incoherent one**, because
covering-the-authenticator is both what it wrongly requires and what case 3
wrongly does.

**教訓** I had reasoned about a defect in one direction — *what will it
refuse* — and a defect has two. The declaration is now `{0, 3, 4, 6}` with
`{3}` as the accepted subset, and the comment beside it says which came first.

★ **That is the mechanism doing the job the rule was written for.** Standing
rule 11 says a check is worth what it rejects. Rule 13 says two breaks caught
by one check are one check. Both were satisfiable by hand for nine weeks and
neither was ever exercised against *my own reasoning* until the prediction was
written down where a build could disagree with it. **The difference between a
discipline and a mechanism is whether it can tell you that you are wrong on a
Tuesday.**

---

### And one thing that was spent rather than learned

`negative/test_offset_length.c` and `negative/test_oversized_field.c` contain
worked, correct versions of what `c-drills` D2 and D8 ask for. Writing them
this week **cost those two drills their measurement** — particularly D2's
second question, *which version did you reach for first*, which was the only
evidence in this repository about what gets reached for under time pressure.

It was a deliberate trade with a cheap alternative that was not taken: doing
the two drills first, on paper, would have cost twenty-five minutes and kept
both. `c-drills/SCORECARD.md` records it as a decision with its price rather
than leaving two rows that quietly mean something else than the other six.

**教訓** — and it is a scheduling one rather than a technical one:
**when two pieces of work share a subject and one of them is a measurement of
me, the measurement goes first, because it is the only one of the two that
cannot be redone.**

## 2026-09-22 · Day 14 · two changes sent, and a premise I wrote down before I measured it

Gate 7's outward half. Both prepared changes went out — `DMTF/spdm-emu`
[#524](https://github.com/DMTF/spdm-emu/pull/524) by pull request and
`openbmc/spdm` [94773](https://gerrit.openbmc.org/c/openbmc/spdm/+/94773) by
Gerrit — each after its own freshness check, and **each check changed what was
sent**.

Three things worth keeping. The middle one is about me rather than about
somebody else's code, and it is the one I would talk about.

---

### 1. The push target in my own instructions was the wrong repository

**現象** `docs/upstream/0002-openbmc-readme.md` §7, written on 2026-09-18 and
reviewed against its own checklist, says:

```sh
git push origin HEAD:refs/for/main
```

`git remote -v` in that working tree says:

```
origin	https://github.com/openbmc/spdm.git (fetch)
origin	https://github.com/openbmc/spdm.git (push)
```

That is the **read-only GitHub mirror**. There was no Gerrit remote in the tree
at all.

**假設** Three.

1. **The instruction is right and the tree is wrong** — a remote was configured
   once and removed.
2. **The instruction was copied from the rehearsal**, which ran against a
   different repository.
3. **Gerrit accepts `refs/for/` through the GitHub URL** by some redirect.
   Written down because it was the comfortable one, not because it was
   plausible.

**先驗哪個、為什麼** (2), because it is the only one that explains *why the
error survived a review*. (1) predicts a deletion nobody performed; (3) predicts
a mechanism nobody has documented. (2) predicts a sentence that was true where
it was written and false where it was pasted — which is the shape of every
instruction defect there has ever been.

And it costs one `grep`: `docs/upstream/README.md` records the rehearsal as
`git push openbmc.gerrit HEAD:refs/for/master`, against `openbmc/docs`, on
2026-08-05.

**根因** The rehearsal tree had a Gerrit remote. This tree was cloned from
GitHub for the *build* work — the five blockers of 2026-08-11 — and never
acquired one, because nothing had ever been pushed from it. The instruction
generalised `HEAD:refs/for/<branch>`, which is the part that transfers, and
carried `origin` with it, which is the part that does not.

Repaired by reading rather than guessing: `ssh openbmc.gerrit gerrit
ls-projects` returns `openbmc/spdm`, so the remote is
`ssh://openbmc.gerrit/openbmc/spdm`, and `git push --dry-run` printed
`* [new reference] HEAD -> refs/for/main` before anything real was sent.

**教訓** ★ **A rehearsal proves the path it took. Its coverage is the set of
things that were identical between it and the real run — and nobody writes that
set down.** The 2026-08-05 rehearsal proved the CLA, the DCO, the `commit-msg`
hook and Gerrit's CI, and every one of those transferred. It could not prove a
remote that exists in one working tree and not another, and **it gave no signal
that it had not.**

Same defect class as `--exe_session`, and as the `| tee` that swallowed a
build's exit code: the thing that was never checked is invisible *because*
nothing about it failed.

---

### 2. Eleven entries agreed with `git log` and two did not — and I had already written the ADR explaining why all of them disagreed

**現象** Filling in §8's `Opened:` field, sitting directly beneath `URL:`,
raised the question of which calendar this project's dates are on. I answered
from memory — *prose follows the plan calendar, commits follow the real one* —
wrote an ADR whose Context section said the repository had kept two clocks since
day one, and then went to measure it.

| | heading | the commit that introduced it |
|---|---|---|
| Day 1 – Day 11 | 2026-08-11 … 2026-09-18 | **the same dates** |
| Day 12 | `2026-10-12` | `6ea2e8d`, 2026-09-20 |
| Day 13 | `2026-10-19` | `648d2a2`, 2026-09-22 |

The premise was false for eleven of the thirteen entries it described.

**假設** Two, once the numbers were on the table.

1. **A deliberate convention**, adopted at Day 12 and applied from there.
2. **Drift**, beginning when the real clock outran the fourteen-week plan.

**先驗哪個、為什麼** (1) first, and deliberately in a place where it would have
to show up if it were true. `third_party/*.pin` was that place: a systematic
convention about dates would reach the pins.

It had not. They carry no date field at all except `retrieved-at=`, and those
held a **real time of day with a substituted date** — `18:18:25Z` is 02:18 the
following morning at +0800, an hour and a half before `f2afa02` committed them.
A convention does not half-apply to a timestamp.

**根因** Both, in sequence. It started as arithmetic — weeks 10 and 11 were
executed in two sessions, so the prose took the plan's dates for those weeks —
and was then *remembered* as a convention, which is how it survived two sessions
and reached 31 occurrences across 19 tracked files.

What decided the repair was neither hypothesis. **`plan/` is gitignored, and
`verify_repo.sh` fails the build if it ever becomes tracked.** A reader of the
published repository cannot open the calendar those dates are on. They can open
`git log`, which disagrees with them by 22 and 27 days. All 31 were converted;
`W10` and `W11` stay everywhere they appear, because they name work rather than
days. [ADR 0012](docs/decisions/0012-two-calendars-and-which-one-governs.md).

**教訓** ★ **I wrote the decision record before I ran the measurement, and the
measurement falsified its first paragraph.**

Standing rule 7 — do not cite what you have not checked — reads like a rule
about other people's advisory numbers. It is a rule about your own premises, and
those are harder, because a premise about your own repository arrives feeling
like recall instead of like a citation. There is no external 404 to stop you.

The narrower lesson, and the one that decided the fix: **a convention that
points at something you did not publish is not a convention.** It is an
explanation the reader cannot check, offered by a repository whose entire claim
is that its claims can be checked —
[0004](docs/decisions/0004-derivations-must-reproduce.md) aimed at dates rather
than at figures.

`harness/verify_repo.sh` now requires every `## YYYY-MM-DD` heading in this file
to have at least one commit authored that day. Run against this morning's tree
it fails on exactly the two entries above and passes on the other eleven, which
is the only reason it is worth adding. CI's `verify` job gained
`fetch-depth: 0`, because `actions/checkout` fetches one commit by default and a
check that cannot fail is what that ADR is about.

---

### 3. A checklist item written about a hypothetical fired on its first real use

**現象** `0002-openbmc-readme.md` §6 says to re-run prettier and markdownlint
before sending, *"because a rebase can change nothing in the file and everything
about whether they are installed."* `README.md` had not changed. `openbmc/spdm`
had not moved — still `72e3ea9`. Both linters were gone from the machine.

**假設** Barely a debugging situation, but the response is a real choice.
(a) Skip them — the file is unchanged and they passed on 2026-09-18.
(b) Reinstall at the pinned versions and re-run.

**先驗哪個、為什麼** (b), on the ground that actually separates them: the commit
message contains a sentence claiming they were run. **A `Tested:` line is a
claim about a command that produced output**, and the last time that output
existed was four days and one machine state ago.

**根因** Not established, and it does not need to be. `command -v prettier` and
`command -v markdownlint` both returned nothing; Node 18.19.1 and npx 9.2.0 were
present; `npx --yes prettier@3.3.3` had them back in seconds. Whether an `npx`
cache was cleared or a `node_modules` deleted is a question about this machine,
not about the change.

Re-run at the pinned versions — 3.3.3 and 0.41.0, deliberately below current,
because this box has Node 18 and markdownlint-cli 0.42 uses a regular-expression
`v` flag that needs Node 20 — with both configs fetched from
`openbmc-build-scripts` on the day rather than from a copy. Clean, both.

**教訓** **The environment is a variable in every `Tested:` line, and it is the
one nobody pins.** The tree was pinned, the tool versions were pinned, the
configs were re-fetched. What changed was whether the tools existed at all, and
no pin expresses that.

---

### 4. The policy I had concluded did not exist, produced by a reviewer in 35 minutes

Written after the entry above, on the same day, because the review arrived
before the day ended.

**現象** `0002-openbmc-readme.md` §4 said OpenBMC has no AI-assistant policy:
the word does not appear in `CONTRIBUTING.md`, digest `e27c7768…`, checked on
2026-09-18 and checked again in the hour before the push. Thirty-five minutes
after the change was pushed, Chinmay Shripad Hegde commented on the
`Assisted-by:` line and linked
[`openbmc/docs` 89452](https://gerrit.openbmc.org/c/openbmc/docs/+/89452),
`coding-assistants.md` — *"Document AI coding assistant policy"*, by Ed Tanous.

**假設** Two.

1. **The policy is new**, written after 2026-09-18, and the research was right
   when it was done.
2. **It was there the whole time** and the instrument could not see it.

**先驗哪個、為什麼** (2), on one observable that separates them cheaply:
`raw.githubusercontent.com/openbmc/docs/master/coding-assistants.md` returns
**404**. A policy merged recently would be present there and carry a date. A
document that is absent from `master` but has a Gerrit URL with a patchset
number in it — `/89452/4/` — is *in review*, and that is a state a grep over a
merged tree cannot represent at all.

**根因** 89452 is open, at patchset 4. The instrument was a `grep` over one
merged file; the conclusion written down from it was about an organisation.
Both of these find it in one command:

```
gerrit query project:openbmc/docs message:"AI coding"        -> 89452
gerrit query project:openbmc/docs file:coding-assistants.md  -> 89452
```

★ and `message:Assisted-by` — the query that looks like the obvious one —
returns nothing. Run on 2026-09-22, after the fact, because "it was findable"
is a claim and claims get checked.

**教訓** ★ **A project's rules live in its open changes as well as in its tree.
"The word does not appear in `CONTRIBUTING.md`" is a measurement of one file,
and it was written down as a conclusion about a project.**

This is finding 2 again — a narrow true measurement promoted to a wide claim —
four hours later and pointed outward instead of inward. The difference is who
caught it: not me, and not any check I could have written. It took a stranger
35 minutes against four days of my own preparation, **and that is the entire
argument for sending work to people instead of checking it against yourself.**

The change already conformed to the policy — one human `Signed-off-by` matching
the author, no `Co-authored-by`, and `Assisted-by: Claude Code:claude-opus-5` in
the `AGENT_NAME:MODEL_VERSION` form it specifies. That is luck and is recorded
as luck. Conforming to a rule you did not know existed is not compliance; it is
a convention carried over from DMTF that happened to match.

**And the audit of my own reply had a broken check inside it.** Thirteen claims
were verified mechanically before the reply was posted. One came back BAD: *no
AI in Signed-off-by*. The line is

```
Signed-off-by: Chung-Wei Lan <zwwe1f@gmail.com>
```

and the test was `grep -ci -e claude -e AI`, which matched the `ai` in **gmail**.
The same shape as the pipeline exit code, the decode length and the validator's
`return 0`: an easy signal standing in for the real criterion. It was caught
only because a BAD verdict on a line I had already read was implausible enough
to be worth looking at — which is not a mechanism, and is why the replacement
check matches `\bAI\b` and six agent names instead.

**Where it leaves the change.** Both comments answered the same day; neither is
a change request, so no patchset 2 was pushed — Ratan Gupta and Patrick
Williams had just been added and had not spoken, and one revision that answers
everything beats two that answer half. By 11:10 UTC every one of the six people
in `OWNERS` was on the change, **including Patrick Williams**, who rejected
80422 with *"I don't know why we are adding a README with hypotheticals that do
not match the code."* The change was written to answer that sentence. He has
not said anything yet, and that is the next thing worth waiting for.

---

### And the thing that went right, which is the point of the day

Everything local said #524 was intact: `patch-id` unchanged across the second
rebase (`40e9bb3b…`), the blob unchanged (`a5762c04…`), 392 CRLF and 0 bare LF.

**None of those is a number GitHub computes.** The pull request page
independently reports `1 commit`, `1 file changed`, `+3 −2`, and renders lines
206–218 rather than the whole file — the same claim, reached by somebody else
along a different path.

Standing rule 12 was written about two implementations of CoRIM being made to
agree. It applies here, and this is the first time in this project that the
second implementation belonged to somebody else.

The line endings were the row with a way to go wrong. Git for Windows carries
`core.autocrlf=true` in its **system** configuration on this machine; the WSL
git that owns the branch has it unset in all three scopes. A push from the wrong
side would have turned a two-line change into `+392 −392` — still one file, so
the file count would not have shown it, and the two lines worth reading would
have been buried under 390 that were not.

**What Gate 7 still owes is the half nobody controls** — and some of it arrived
before the day ended, from the repository I had written off as the slow one.

`openbmc/spdm` last merged on 2026-07-31, has 37 changes open, and its
`CONTRIBUTING.md` has a section called "Pace of Review" that makes a week a
reasonable wait. **It took 35 minutes.** `DMTF/spdm-emu`, which merged three
commits in the two days before #524 was opened and looked like the fast one, has
said nothing.

★ **The prediction was reasonable, was based on real numbers, and was wrong in
the direction that mattered.** A repository's merge rate measures what its
maintainers finish, not how fast they read — and those are different people's
attention, on different days. Finding 4 is what the "slow" one sent back, and it
was the one thing four days of preparation had got wrong.

## 2026-09-23 · Day 15 · a census of what I had read, and a −1 for what I had written

Week 12: the README, the threat scope and the limitations page. It is a writing
week, and writing is the activity that produces claims fastest, so it was also
the week the most claims got checked. Four findings. The second is the one I
would talk about.

---

### 1. A −1, and an audit of the thing it was about

**現象** `openbmc/spdm` 94773, patchset 1, Code-Review −1 from Patrick
Williams, one of the repository's two owners, at 19:17 UTC on 2026-09-22:

> I'm not interested in reviewing AI-generated documentation. There are bits
> here that are potentially useful but I'm not merging something that is a
> waste of human time to read.

Marked resolved. A statement, not a question.

**假設** Three, about what the objection actually is.

1. **The tool.** The `Assisted-by:` trailer said an AI was involved, and that
   alone decides it. Then only disclosure matters, and nothing about the text
   could change the answer.
2. **The reading cost.** 130 lines, most of which restate code a maintainer
   already knows. Then the text is the problem, and a shorter, denser one
   answers it.
3. **The facts.** Something in the README is wrong, and "AI-generated" is
   shorthand for "not checked".

**先驗哪個、為什麼** (1) against (2) first, because they call for opposite
responses, and the reviewer's own public record separates them for the price of
two queries. On 80422 he refused a README for describing code that did not
exist. On 89452, the AI-policy change, he argued against making attribution
mandatory and wrote that he uses AI tools in his own work. So the objection is
not to the tool. It is (2), in his own words: *a waste of human time to read.*

Then (3), because (2) invites a shorter README and a shorter README is only
better if what remains is right. I checked the file that was sent against every
claim this project had made about it, and that is where the finding was.

**根因** Three defects, all of which every earlier check had passed:

| | defect |
|:-:|---|
| 1 | `README.md` was committed as **100755** — copied off `/mnt/c`, where DrvFs reports every file executable, into a tree with `core.filemode=true` |
| 2 | ★ **the two findings the change existed for were not in the file.** `GCC` 0 times, `dbus-run-session` 0 times. `0002` §2 said *"Both are in the README"*, `docs/upstream/README.md` said it again, and the reply on the change called them *"the two build notes"* |
| 3 | the commit message said three newcomer problems were "stated explicitly", and the file stated two |

The checklist in `0002` §6 said *"Read the diff."* The diff was read. Reading it
was not checking it: nobody compared a sentence *about* the file with the file.
The record had been written from the plan for the file.

**教訓** ★ **A record about an artifact is checked against the artifact, claim by
claim, and the check is a `grep`, not a reading.** "The README contains X" is
one command to verify and it was never run, for four days, through three
documents that repeated it.

And the one about the review, which is not technical: **the reviewer's time is
the scarce resource, and text that is cheap to generate moves its cost onto the
person reading it.** Patchset 2 is 59 lines, every command in it re-run that
day, prepared without a sign-off because 89452 says an AI agent must not add
one. What it is not is an argument: a −1 is dropped by any patchset that
changes the file, read from the copy condition on 14 changes, so there was
never anything to argue *about*. Whether it comes back is decided by the file.

`check_upstream_commit.sh` now refuses an executable file without a `#!` line,
and against the real patchset 1 it reports exactly that one failure.

`TODO(me)` — what I think Patrick meant, in my own words, and whether I agree.

---

### 2. ★ A census of the captures I had chosen to decode

**現象** Rewriting the README, I was reading the `meaning` of every claim in
`bench/claims.json` to decide which numbers could go on the first screen. The
one for `validator_baseline_failures` says four of the eight are
*"KEY_EXCHANGE_RSP 'mut_auth_requested'"*. The draft I had just written said,
three times, that no key exchange had ever reached the wire, and
`docs/threat-scope.md` level 2 had said since 2026-09-20 that *no arm of any
experiment here has ever established a secure session*.

**假設** Three.

1. **All of the suite's key exchanges aborted**, as `validator-report.md` §3
   says of the default arm, so both statements are true.
2. **The arm that clears `MUT_AUTH_CAP` completed them**, and the statement was
   written about the wrong set of arms.
3. **My evidence covered less than my claim** — the statement was checked
   against something narrower than "any experiment".

**先驗哪個、為什麼** (2), because it was free: the suite's own per-assertion
results are committed, and a `FINISH_RSP` assertion cannot pass without a
session. One query over `caps-no-mut-auth.assertions.json`: group 9 passes
**135**, group 12 **22**, group 13 **49**, group 16 **22**. Sessions, then, in a
committed run, established against this project's responder.

That made (3) the real question, because (2) was a consequence of it: *why had
nobody noticed?* The claim had been checked against the committed decodes. So
I counted what the decodes covered.

**根因** **132 of the 152 committed captures had a decode; 20 did not.** Two of
those twenty hold completed sessions:

| capture | what is in it |
|---|---|
| `w10-validator-…/caps-no-mut-auth.pcap` | 73 `KEY_EXCHANGE`, 4 `FINISH_RSP`, at SPDM 1.1 and 1.2, over ECDHE P-384 |
| `healthcheck-pqc-20260811T052725Z/minimal.pcap` | ★ **the week-1 run the README cites as a counter-example**: one mutually authenticated **SPDM 1.4** session, then **552 encrypted records** |

The second is the one worth the entry. The run that taught this project *the
exit code is not the verdict* had, the whole time, been holding the evidence
against seven documents that were written later, in a capture nobody had
decoded. Why that run has no decode beside it I do not know, and it does not
matter: nothing asked.

And it went one level further than sessions. By the emulator's own source, a 1.4
session with `--exe_session` at its default sends
`GET_MEASUREMENT_EXTENSION_LOG` inside it — the request that reaches
DMTF-2026-0002 — and the requester logged no error for it. The records are
encrypted, so no census can show it. `docs/advisories.md` had said *no committed
capture contains that request*. What is true is narrower: no capture shows it,
and no `stable` responder, the affected one, has ever been asked it. (The
verdicts all stand. The session ran on `pqc`, which has the fix. `GET_CSR`
appears in no capture in cleartext, and the emulator sends it only under a
connection flag the week-1 run did not set.)

**教訓** ★★ **A claim about every capture is a claim about the captures that
were read.** Standing rule 21. It is Day 13's finding 2 — *an intersection over
a corpus that contains negative controls* — from the other side: that one
counted captures that were supposed to disagree, and this one did not count
captures at all.

The mechanism, because a rule that only lives in a paragraph is the thing this
project exists to replace: `harness/census.sh` decodes every committed capture
that has no decode, into a provenance-stamped run, and lists all 152 with the
counts the session and advisory claims rest on — 14 of them as *unreadable*,
decided by zero decoded messages and not by an exit status, because `spdm_dump`
answers an AF_MCTP link capture with its own usage text. `verify_repo.sh` fails
when a capture arrives that nothing reads. `check_advisories.py` says "not in
cleartext" and names the captures it cannot see into, instead of "never sent".
Seven documents and one tool's verdict reason were corrected in place, with the
date.

★ What makes it worth telling rather than just fixing: **I had copied the false
sentence into the new README four times before I found it.** The README was
being rewritten to be more checkable, and the rewrite propagated the one claim
nothing checked. The instinct to trust a sentence because it is already in the
repository is exactly as strong when you are the one who wrote it.

And the question the census leaves open, which is a better experiment than
anything this week planned: the week-1 capture's mutually authenticated 1.4
`FINISH` is exactly the message DMTF-2026-0003 is about. libspdm's source
appends `OpaqueData` to the transcript before signing — 1.4.1's meaning — and
verifying that one signature over both candidate transcripts would turn a
reading of source into a measurement.

---

### 3. A rule the target's own history breaks

**現象** Preparing patchset 2 without a sign-off meant the author adds it with
`git commit --amend -s`, which puts `Signed-off-by` after `Change-Id`.
`check_upstream_commit.sh --profile openbmc` required the `Change-Id` on the last
line, so it would refuse the one command a person uses to sign.

**假設** (a) the check is right and the command is wrong; (b) the check encodes
a rule OpenBMC does not have.

**先驗哪個、為什麼** (b), measured rather than argued, because it is the kind of
question the target's history answers directly: the trailer order of the 15 most
recent commits merged into `openbmc/spdm`.

**根因** All 15 put `Signed-off-by` after `Change-Id`. The rule came from
2026-09-18, when a trailer appended as a *new paragraph* made the hook add a
second `Change-Id`; the check generalised it to "last line", which is stricter
than what the hook reads. Old rule against the 15: fails 15. New rule, "in the
last paragraph": passes 15.

**教訓** **A rule learned from one failure is fitted to that failure, and the
target's history is the cheapest test set there is.** The script's own header
says a check that invents a rule the project does not have is worse than none;
it had done exactly that, and the only reason it surfaced is that someone
finally needed to sign a commit it had not signed itself.

---

### 4. Seven sentences in a README that were false before they were committed

Not a debugging story, and recorded because the count is the point. The new
README's first draft was checked sentence by sentence against the repository
before it was committed, and seven were wrong:

| the draft said | what is true |
|---|---|
| every commit carries the `Co-Authored-By:` trailer | 110 of 200. None before 2026-09-10, and 110 of 111 from then on |
| FIPS 203 sizes are checked on the wire | no ML-KEM key exchange ever happened; FIPS 203 supplies a security category and nothing else |
| the `rats` job fails if a tampered measurement is judged PASS | two tampered arms are *expected* to pass — the signature-only tamper, and the foreign chain |
| both upstream changes were reviewed | one was |
| the handshake walkthrough covers every field of every message | seven pairs, three still open, as its own §10 says |
| "seventeen" control flags | the command-line header lists 17 and the old README said 18; the number was dropped for the diff that shows them |
| no session was ever established | finding 2 |

Two more were left out rather than corrected, because nothing here supports
them: the plan's *"x86 with AVX2"* (no manifest records CPU flags) and the
skeleton's *"~8 GB"* of memory (nothing records it).

**教訓** **Writing for a reader with ninety seconds is not the same as writing
fewer claims.** The shorter README makes more claims per line than the long one
did, and every one of them is the kind a reader repeats. The xclaim marker
exists so that the numbers among them cannot drift from `bench/claims.json`.
The sentences have no marker, and the only check they get is the one I did
today.

---

### Deviations from `plan/W12`, with reasons

| the plan says | what was done | why |
|---|---|---|
| `LOG.md ≥ 54`, `commit ≥ 114` | 17 day-entries, and over 210 commits | the counting basis recorded on 2026-09-20: entries here are per day, not per event |
| README runs `make tables`, `make emu`, `make rats` | the README gives the scripts that exist | there is no top-level Makefile, and a first screen that names commands which fail is worse than a longer one |
| `docs/upstream.md` with a candidates section | the section is in `docs/upstream/README.md` | that file has been the upstream record since week 1, and its links would not survive a move |
| five diagrams, *"自己畫"* — drawn yourself | drafted by the assistant in Mermaid, from the repository's own evidence | the week's DoD needed them; what the plan was protecting is that I can draw them without the page, and that is `TODO(me)`: each one redrawn on paper, from memory |
| the ninety-second test with somebody who does not know SPDM | not done | it needs a person, and it is the only check of the first screen that is not the author |

### Not done today, and the reason for each

- **Pushing patchset 2.** The sign-off is a DCO certification and the push is
  the author's; `0002` §11 has the three commands.
- **The ninety-second test with somebody who does not know SPDM.** W12's
  README test needs a person, and it is the only check of the first screen
  that is not me.
- **`c-drills`, D3, D4, D5 and D7 by hand.** Zero of eight are finished. The
  repository now says in its README that this directory is written without an
  assistant, which makes it the part of the project an interviewer can test
  in the room.

## 2026-09-24 · Day 16 · patchset 3, and what each fact had been checked against

The day was 94773. Patchset 2 went out at 15:59 UTC on 2026-09-23 and was
answered in under six minutes; patchset 3 went out at 17:08 UTC, which is 01:08
here, so the commits and this entry are dated the 24th. Four findings, and three
of them have one shape: a fact that was true, checked against the wrong thing.
The first is the one I would talk about.

---

### 1. ★ "Still nothing like any other instructions we have"

**現象** Patchset 2, signed and pushed by me at 15:59:39 UTC, passed CI at
16:01:09, and the −1 on patchset 1 was dropped by the copy rule. At 16:05:21
Patrick Williams replied in his own thread on patchset 1, with no vote:

> This is still nothing like any other instructions we have.

**假設** Three, about what "instructions" means.

1. **The instructions.** Patchset 2 told a reader to pin GCC 14, make a
   virtualenv and wrap the tests in `dbus-run-session`. If no other OpenBMC
   README does any of that, the sentence means those lines.
2. **The file.** Length, headings, what the sections are for. Then the same
   instructions in a shorter file would not answer it.
3. **The source.** No README is wanted from me, and the sentence is the polite
   form of that. Then no patchset answers it.

**先驗哪個、為什麼** (1) and (2) together, and first, because both are
measurable against the other repositories in an afternoon, and (3) is not
measurable at all: only the reviewer can answer it, so it is what is left if
the other two come back clean. The measurement was the `README.md` of 34
OpenBMC repositories, counted by pattern.

**根因** (1). What patchset 2 added appears in 0 (a GCC version), 0
(`dbus-run-session`) and 1 (a virtualenv) of the 34. And the `dbus-run-session`
line was not only unusual but unnecessary: OpenBMC's CI runs a repository's
unit tests in a privileged container, under a `dbus-daemon` that
`dbus-unit-test.py` starts with the system bus configuration, and in the job for
patchset 3 `test_policy_manager` passes. The `AccessDenied` I documented is what
running the tests outside the project's path looks like on my machine. The two
findings that day 15 found missing from patchset 1, and that patchset 2 put
back, were findings about my environment.

**教訓** ★ **Measure the target's conventions before writing for it.** *What only
the person who built it knows* was the argument for this change, and it was
knowledge about my machine rather than about the project. The survey that showed
it is one script and 34 READMEs. It could have been run before patchset 1 and
was not, because *what do their READMEs say?* did not feel like a question. The
same numbers answer (2) as well: patchset 3 is 28 lines against a median of
91.5, under the most common build heading, in a layout taken from
phosphor-post-code-manager.

`TODO(me)` — what "instructions" meant to him, in my own words, once he says.

---

### 2. ★ A sentence true on the day and false on the merge

**現象** Asked for one more pass before sending, I read the open changes as well
as the tree: 37 on `openbmc/spdm`, this one included. A chain by this change's
own reviewers — Ratan Gupta's 80264, Chinmay Shripad Hegde's 80267 *"spdmd: Add
libspdm dependency and device secret lib"*, and others at patchsets 38 to 42,
all updated that day — adds `dependency('libspdm')`. The README said *"It does
not run the SPDM protocol itself; libspdm is not a dependency."*

**假設** Either that is the only sentence the chain breaks, or the chain also
moves what the README says about the service, the bus name, the paths,
`--state-dir` or `policy.json` — in which case one deletion is not enough and
the README should wait for the chain.

**先驗哪個、為什麼** The second, because it decides between those two responses,
and it is mechanical: the current patchset of each of the other 36, every added
or removed line that names a fact the README states.

**根因** Only 80267. The sentence was true of `32e9f8b` and had been checked
against `32e9f8b` and nothing else. It was also a negative statement about a
feature in flight — the mirror image of what 80422 was refused for: that README
described code that did not exist yet, and this one would have denied code that
was about to.

**教訓** ★ **A document sent for review is checked against the tree it will merge
into, not only the tree it was written from.** In a repository with 37 open
changes, "true today" is the weaker claim. The sentence was deleted rather than
reworded, so what remains is true before the chain lands and after it, only less
complete after. There was no rebuild, because no build file reads `README.md`;
the linters, which do, were re-run.

---

### 3. A `Tested:` line written before its command ran

The first candidate for patchset 3 said that `ninja -C` on the build directory
*"then reports no work to do"*. It had been written before it was run, and run,
it failed: the directory had been configured with an in-tree `.venv` that was
deleted when patchset 2 was finalised. Standing rule 19 — before sending a
change, run its own commit message — caught it before the sign-off rather than
after. The line now says what ran: GCC 14, a fresh build directory, 863 of 863
targets, and no `FAILED:`, `error:` or `warning:` line in the log itself.

It is a recurring mistake here, and it keeps having the same cause: the sentence
describes what the command is for, and gets written while the command is still
an intention.

---

### 4. Two reports that said more than they had measured

- **A count without its method.** A working note summarised the survey as *"19
  `meson setup build`, 18 `ninja -C build`"*. Those were the counts of two
  regular expressions that match the whole family — `meson build`, `meson
  builddir`, `meson <build directory>`. The literal lines are 5 and 8. Found
  when a stricter probe disagreed, one step before the note's wording would have
  gone into `0002` §12.
- **A report from the previous run.** The first read-back after the push printed
  *patchset 2*. The `detail` fetch had failed on DNS, WSL's first lookup after
  idle, and `curl -o` leaves the previous file in place, so the summary read the
  last run's bytes as fresh. `files`, fetched a second later, said 28 lines. The
  helper, which is not in this repository, now deletes before it fetches and
  keeps nothing from a failed fetch.

**教訓** Standing rule 17, in two new places: **an instrument reports its own
losses, or its output is not a measurement.** A number carries the method that
produced it, and a report carries the age of its input. Both had lost theirs one
step before being believed, and both looked like a result.

---

### Who pressed what

The assistant's `git commit --amend` of the prepared candidate was refused by
its own permission classifier, as a destructive git operation, and was not
worked around. I applied the reviewed message and signed it in one command. The
sign-off, the push and the decision not to reply were mine; the checks before
each were not, and they are in `0002` §12.

### Not done today, and the reason for each

- **Replies to the three open threads.** My decision on the day: wait for the
  reviewers' next move. The cost, recorded rather than argued: the notification
  of patchset 3 carries no word of what changed, and Chinmay Shripad Hegde's two
  threads, whose requests patchset 2 met, stay open. No ping before 2026-10-07.
- **The ninety-second test, and `c-drills`.** Carried from day 15, for the same
  reasons.

## 2026-09-29 · Day 17 · checked against the owner, the evidence and the bytes

Week 13 in one day, in two sittings: the first from 21:00 to 22:45 here, the
second from 22:45 past midnight, so the last commits are dated the 30th. G7
closed — #524 was merged on the 28th — and two more changes went out. Most of
the day's findings have the shape day 16 named: a fact checked against
something other than the thing it is about. Four are worth the five parts; the
rest are a list.

---

### 1. ★ A defect fixed five days before I found it

**現象** Re-reading every unsent upstream candidate at upstream's head, ⑲ —
`SPDM-Responder-Validator` reporting a valid signature as FAIL in four
`CHALLENGE_AUTH` cases — turned out to be fixed on the suite's own `main`:
`65bcccc` and `ad6db5c`, authored 2026-09-07 and 09-14, merged 09-15. I wrote it
up on 09-20, and every freshness check after that said it was still there.

**假設** (1) the fix sat on a branch and had not reached `main`; (2) it landed
after my last check; (3) my checks read something other than the suite's
`main`.

**先驗哪個、為什麼** (3), because it is the only one that says something about my
checks rather than about upstream, and it is settled in a minute from my own
scripts: which URL did each freshness check fetch?

**根因** (3). Every check read `spdm-emu`'s submodule pointer to the suite,
`c27bb1c` — unchanged, true, and the wrong question. A submodule pointer is the
consumer's decision about when to update, and it lags by design: `c27bb1c` was
seven weeks old on the day I wrote ⑲ up.

**教訓** ★ **Standing rule 22: a defect in a dependency is checked at the head of
the repository that owns the code, not at the pointer of the one that consumes
it.** The duplicate search belongs to the owner too. It is what turned ⑳, found
while testing 0004, from a new finding into upstream #358, open since 2024.

---

### 2. ★ A one-page summary with two false sentences

**現象** `harness/mkonepager.py` renders `docs/one-pager.svg`, and its draft had
been left overflowing A4 by 7 px. Before trimming it I read every sentence
against the repository. Two were false: *the verifier cannot see an attacker's
higher version number* — `docs/rats-pipeline.md` says in as many words that it
is not a hole, because the digest rule is AND-ed with the version rule — and
*every number on this page is read from the evidence*, when #524, the dates and
the hashes are typed by hand. Three more said more than they had:
*reproduced three 2026 advisories* (the tests encode the classes), a footer
naming one build flavor where the sweep ran on `pqc-dts`, and *down to 0* typed
as a literal. And the overflow guard compared the page with where the last
paragraph began, not where it ended, with a 5 mm margin no printer keeps.

**假設** (1) carelessness in these sentences only; (2) prose that restates data
drifts from it because nothing binds the two; (3) the numbers were right and
only the words were wrong.

**先驗哪個、為什麼** (2), because it predicts where the next error will be — any
sentence the generator prints without reading anything — and that is checkable:
every such sentence was listed, and each was traced to a file.

**根因** (2). The false sentences were written from a memory of documents rather
than from the documents, and the generator had no way to refuse them. The
DataTransferSize range on the page came from the flags that asked for it, not
from `CAPABILITIES`: red line 1, on a page this time, though all twelve arms
agree.

**教訓** ★ **Prose that restates evidence is checked against the evidence before
it is printed.** The generator now refuses to render (exit 2) when the data
stops supporting a sentence in it, reads the range back off the captures, and
measures where the ink ends. And the render is the check the coordinates cannot
be: the first one showed four Chinese line breaks the width arithmetic could not
see — a full stop alone on a line, two lines opening with a comma, one ending
with an opening quote.

---

### 3. ★ The hour before the keystroke

**現象** I asked for the steps to sign and send 0003 and 0004. Before they were
given, every claim either change made was re-run against the committed
branches rather than the trees they were prepared in. Three things did not hold
as recorded, though none changed a result.

**假設** For each recorded fact, one of three: still true; true but never
measured; false.

**先驗哪個、為什麼** What a reviewer will reproduce first — the pull requests' own
commands and sentences — because an error there costs the most; then the
`Tested:` lines; then whether what was built is what would be sent.

**根因**
- 0004's record said the committed diff had the tested diff's `patch-id`.
  `git patch-id` ignores whitespace, so it cannot say *byte for byte*. The
  eight files' blob hashes can, and they matched.
- 0004 §3's *invalid values exit 0* had been measured as `$(… | head -1);
  rc=$?` — the exit status of `head`. Measured on the emulator itself it is 0,
  for all six values, on both programs. Right by accident.
- The body of #527 said `--trans NONE` without `CHUNK_CAP` starts once the
  option is set, and no `Tested:` line covered it. NONE cannot be captured, so
  the requester's `-v` trace was decoded message by message until it reached a
  `MEASUREMENTS`.

**教訓** Standing rule 19 — run a change's own commit message before sending it —
reaches further than the commit message: to the pull request's body, and to the
evidence the record cites for itself. Each of the three was a sentence with no
instrument behind it, and only one kind of check finds that: running, on the
day, what the sentence says.

---

### 4. A demo that failed twice before anyone recorded it

**現象** `harness/demo.sh` runs the video's six segments live and checks each
against the published tables. Its first dry run failed segment 3 with *"no
MEASUREMENTS response carried a record"*, about a handshake that had completed.
Fixed, it then failed in the clean-clone re-run with exit 2: *could not stage
certs/out*.

**假設** For the first: the capture, the decode, or the appraisal's input. For
the second: the build tree, the chain, or the clone.

**先驗哪個、為什麼** The appraisal's input first, because a completed handshake had
been appraised as having no evidence, so the capture was fine and the question
was what the appraisal reads. And the clone second, because the demo passed in
the tree that wrote it and failed only where nothing uncommitted exists.

**根因** The appraisal reads the record's bytes from `spdm_dump -x` output beside
the decode — `harness/fields.py` derives the name — and only the decode had been
made. And a fresh clone has this project's certificates and not their private
keys, which `.gitignore` keeps out on purpose.

**教訓** A script that checks what it shows turns a dry run into a test, and the
clean clone finds the failure the author's tree cannot show — the same shape as
2026-09-12's generated key. The better fix was a question, not a key: which of
the demo's claims depends on whose chain signs? None — and that was measured, not
argued: a keyless clone on `spdm-emu`'s sample chain produced every status and
every verdict the keyed tree did.

---

### Smaller things, each checked

- **⑭ was never true.** Its evidence was a `grep` shortened by hand — twelve
  lines to six, three cut to `...` — and the cut removed
  `spdm_requester_spdm.c:179`, the line that disproved it. Measured:
  `--cap CERT,CHAL` gives `Flags` `0x00000006` against `0x0002f7c6`. Evidence is
  the command's output, pasted, or it is a paraphrase.
- **The weekly CI run of 2026-09-28 failed** at the advisory fetch and skipped
  the libspdm build, while the README's badge still said passing. The rewritten
  step retries, and says NO DATA (exit 2) or NEW (exit 3) rather than nothing.
- **The run behind Figure 3 did not name its build**: it ran before its pin was
  written. `verify_repo.sh` now requires every run behind a published number to
  name one, and the sweep was re-run on the pinned build, 12 of 12 arms identical.
- **The figures had never been rendered.** Six overlaps, found by looking.
  `docs/tamper.md` said the measurement hash was SHA-384; it is SHA-512.
- **Porting ⑰ to 4.0.0-rc2 found two defects** in this project's own `pqc-dts`
  patch that the sweep could not reach, and a third rule the first port missed
  (`docs/upstream/README.md`).
- **Twice an `exit(0)` made a run that never happened look passed**: `--pcap`
  with `--trans NONE` or `TCP` prints the usage and exits 0.
- **libspdm 4.0.0-rc2, 3.8.3 and DMTF-2026-0004** were all published on the 29th.
  Not re-pinned; that is W14's, and `harness/recheck_upstream.sh` starts it.
- **The stale-sentence grep** found `docs/limitations.md` still saying *two changes
  sent, neither merged*. It also found 0002 calling `openbmc/docs` 89452 *in
  review*; Gerrit says it still is, so that sentence stays.
- Two passages pointed at private notes in `study/`; both were cut.
- A commit message was taken from a file that a refused write had left in its
  earlier state. Amended before the push; the tree unchanged.

### Deviations from the plan

| plan/W13 | what was done | why |
|---|---|---|
| the one-pager made in Word, Docs or LaTeX | generated from the evidence, checked byte for byte by CI | a page edited by hand drifts from the numbers it quotes |
| text on figures in English (CLAUDE.md) | the one-pager is in Chinese | my decision: the people it is handed to read Chinese first. The figure inside it stays English |
| the plan's wording for the project summary: a full handshake over PCIe DOE, the conformance suite "passed", the post-quantum cost as `GET_CERTIFICATE` round trips, ML-DSA "with ML-KEM" | not used | this repository contradicts all four: DOE carried one `GET_VERSION`; the suite reported eight failures; `GET_CERTIFICATE` is 3 and 3; ML-KEM was negotiated and never used |
| the demo typed live in three terminals | one scripted terminal that checks itself | a failed command is the most expensive thing in a recording, and a self-checking script makes the dry run a test |
| `verify.sh`, a list of `curl -s … \| grep` | `harness/recheck_upstream.sh`, three answers | an outage prints nothing, and nothing reads as unchanged |
| the third timed C round | skipped | my decision: none of the three has been sat, so there is no trend to extend; W14 raises fundamentals to ten hours instead |
| `LOG.md` at 58 entries | 19, this one included | an entry here is a day with several findings; the count was never the point |
| 120 commits | 230 | — |

### Who pressed what

I signed off both commits with `git commit --amend -s`, pushed them to my fork
and opened both pull requests. Each step waited until the assistant had
verified the one before: the trees unchanged by the sign-off, the fork's refs
equal to the signed commits, and each pull request's head, title and body read
back from the API. The one-pager's upstream line was written after the pull
requests existed, not before.

### Not done, and the reason for each

- **The demo recording and printing the one-pager.** Mine, next.
- **`c-drills`.** Eight drills, no implementations, and no timed round sat: the
  largest gap in this repository, and one only I can close.
- **DMTF-2026-0004's assessment and the re-pin to 4.0.0-rc2.** W14
  (`docs/advisories.md` §5).
- `TODO(me)` — one sentence, in my own words, on what the hour before the send
  changed about how I check a claim.

## 2026-09-30 · Day 18 · negative tests that tested something else

Week 13's close, in one sitting after midnight, straight after day 17's. Not a
new week: what was left of it was mine to do — record the demo, print the page
— and a list to tick, and I asked for every tick to be measured rather than
remembered. The demo's dry run passed. The recording and the printing are
still not done, so week 13 is not closed. Three findings are worth the five
parts, and the first two are one shape: a negative test that injected a fault,
just not the fault it was written to catch.

---

### 1. ★ A fix tested on the marker, not on the sentence

**現象** On 2026-09-29 `docs/tamper.md`'s caption said the measurement hash was
`SHA_384`; it is `SHA_512`. The fix, `71b5f24`, put
`<!--claim algorithms.negotiated.MeasHash=SHA_512-->` in front of the word in
both captions, and was tested on a copy whose *marker* said `SHA_384`: rc 1.
Re-checking the captions today, I changed the *word* instead and left the
marker alone. `harness/fields.py --check` passed it, 56 of 56.

**假設** (1) the checker reads the text beside a marker and normalises it too
loosely; (2) it reads only the marker; (3) the copy was not the copy I thought
it was.

**先驗哪個、為什麼** (3) first: it is the cheapest, and it would void the other
two — the copy differed from `docs/tamper.md` in exactly one line. Then (2)
over (1), because the code answers it in sixteen lines (`fields.py`
1879–1894); and then measured anyway, because reading says what should happen,
not what does. Word changed: rc 0. Marker changed: rc 1, `FAIL line 51`.

**根因** (2). A `claim` marker binds a key to the capture, and nothing binds the
marker to the word a reader reads. `harness/check_claims.py` does bind them
for `xclaim` — *a marker whose visible text was not updated* is one of its
self-test cases — so the difference was never a decision: the two checkers
were written five weeks apart, `fields.py --check` on 2026-08-17 and the
visible-text check on 09-23. The fix of the 29th closed the fault injected into
it, not the fault that had happened.

**教訓** ★ **A negative test injects the fault that happened, not the neighbour
that is easier to write.** And then a count, before saying anything about the
present: all 271 `claim` markers in tracked Markdown, code examples aside,
were read with the text beside them. 228 are followed by their value, 32 by the
value in another notation (a hash's first sixteen characters, bytes with
spaces, a list, a word for a number), and 4 carry an empty value before prose.
The other 7 were read by hand — *yes*, *set*, *they match*, *absent*, *no*, a
value on the next line, a root named by description — and agree too. Nothing
published is wrong; what is missing is the mechanism that would say so next
time.

---

### 2. ★ A self-test that passed a mutation it never made

**現象** The caption re-check has a self-test: each fact is broken once, and
the audit must then fail. It printed `ok` for every case, three runs in a row —
including a mutation of Table 1's flavor whose target string contained a line
break the README does not have, so the text was never changed.

**假設** (1) the audit cannot see the flavor; (2) the mutation never reached the
audit; (3) the self-test's verdict cannot tell a caught mutation from findings
that were already there.

**先驗哪個、為什麼** (2), because it is one comparison — the mutated text
against the original — and until it is answered, (1) cannot be judged at all.

**根因** (2) and (3) together. The target was typed from memory of the README's
line breaks. And the self-test asked "did the audit report anything?" while
the unmutated audit was itself reporting one to four findings — its own first
bugs, and §3's label — so a mutation that did nothing still counted as caught.

**教訓** A negative control is vacuous in two ways: the fault never arrives, or
the verdict cannot tell it from the background. Both are checked now — every
mutation must change its input and must add findings over the unmutated run —
and against a clean baseline it is 13 of 13. Standing rule 11, applied to the
instrument that applies it.

---

### 3. Two sentences that were true, and said less than they seemed to

**現象** Both passed every check. `docs/pqc-cost.md`'s Table 2 named arm S1
`SLH-DSA-128s`: the pinned `spdm.h` defines two algorithms by that name,
SHA2 at `0x08` and SHAKE at `0x10`. And the one-pager's footer said the
DataTransferSize sweep ran on *the same two commits plus one patch*: its
manifest also raises both message buffers, sender and receiver, to `0x8080`,
which is what lets the sweep go above the default 4,608 bytes at all.

**假設** (1) harmless shorthand, since only one variant was ever run; (2)
written from memory; (3) every check read only the part of each sentence that
was there.

**先驗哪個、為什麼** (3), because it is the only one that predicts whether the
next such sentence is caught, and it is answered by asking what reads each:
nothing reads the table's row labels — its markers are below the table — and
the generator compared the sweep's commits and nothing after them.

**根因** (3), with (2) as how they came to be written. Each was compared, where
it was compared at all, with the part it stated — never with the thing that
lists the whole.

**教訓** An incomplete statement is found by resolving it against what
enumerates the whole: the pinned header for a name, the manifest for a list of
differences. Other prose can share the gap. The row now says
`SLH-DSA-SHA2-128s`, and the generator refuses to render unless the sweep's
manifest names a patch and both buffers.

---

### Smaller things, each checked

- **Upstream, at 17:38 UTC on the 29th** (01:38 here): #526 and #527 open, no
  comments, no reviews, upstream CI 45 of 45 on heads that have not moved, both
  mergeable and still based on `spdm-emu` `main` `eff07cf`, so no rebase. #496,
  which overlaps #527 (`docs/upstream/0004-data-transfer-size.md`), has not
  moved since June. 94773 has not moved since 09-23 17:10 UTC: patchset 3,
  Verified +1, no Code-Review vote. The first read of the CI results returned
  403 — the anonymous rate limit, 0 of 60 left — and was taken as no data, not
  as unchanged, and read again after the reset.
- **The demo's dry run passed**: `bash harness/demo.sh`, exit 0, last line
  `ok`, 12.7 s without pauses, and every segment printed what RUNBOOK §11.12
  says to point at. Run again in a clean clone without private keys, below.
- **The captions were re-checked by a script, not by eye**: the four tables and
  figures at six sites, and the one-pager's footer — 142 checks. Flavor and both
  commits against each run's `manifest.json`, its `BUILD_PIN.txt`, the pin and
  `flavor_emu_ref()`; SPDM version and algorithms read from the raw
  `ALGORITHMS` bytes of every capture cited, at offsets taken that day from
  the pinned `spdm.h`, and compared with `fields.json`, a second route to the
  same bytes; the command-line files against the manifest's hashes. It found
  §3's label. The script is not committed: what recurs is already in CI — the
  markers, and the figures' captions through `mkfigures.py --check` — and what
  it adds beyond them is §1's gap, which wants a mechanism rather than a
  one-off.
- **The printable PDF of the one-pager had lost 73 of its 252 digits** — from
  its text layer, not from the paper: `pdftotext` read the tamper run's name as
  `w -tamper- T Z`, and `patchset 3）` as `patchset ）`. It had been printed from
  HTML that embedded the SVG as an `<img>`, and that route reproduces the text
  layer line for line; inline SVG, or printing the SVG itself as RUNBOOK §11.12
  says, keeps all 252. Replaced. Paper was never affected; anything that copies
  or searches the PDF's text would have been. (The first draft of this entry
  said *almost all* the digits. It was 73, re-counted before committing.)
- **`docs/roadmap.md`'s G4 row said 182 bytes** where four other places say
  152. Both are right — 182 captured, 152 of them SPDM, six 5-byte MCTP headers
  between them — and the row now says which.
- **The clean clone, before the status commits** (RUNBOOK §12.1), at `925ff32`,
  with no private keys, no `study/` and no `plan/`: `verify_repo.sh`, all checks
  passed; `rats/appraise.py matrix --check`, ok; `c-drills` builds, and its test
  target runs nothing, because no drill is marked done; the demo ran on
  `spdm-emu`'s sample chain, said so on screen, and ended `ok`; and the three
  build trees' `BUILD_PIN.txt` match the committed pins.

### Decisions, both mine

- **The demo video will not be published** once it is recorded: not uploaded,
  not linked from this repository, shown on request. `harness/demo.sh` is what
  the repository holds of the demo.
- **Week 13 stays open** until the recording and the printing are done. Not
  tonight.

### Not done, and the reason for each

- **Recording the demo, and printing the page.** Mine; not tonight.
- **A check that binds a `claim` marker to the text beside it**, as
  `check_claims.py` already does for `xclaim`. Not built: a mechanism over 271
  markers in five notations wants its own tests and its own day, not the last
  hour of a week. First in week 14.
- **Saying it aloud** — three numbers at random and how each was measured, and
  the story at four lengths (plan §6, Sunday). Mine.
- **`c-drills`.** Eight drills, no implementations. Mine, always.
- Day 17's `TODO(me)`. Mine.

## 2026-09-30 · Day 19 · re-read at the owner, and searched for

A second sitting the same night, from 03:10 here, for one question asked in
three parts: are the remaining upstream candidates still there, are #526 and
#527 all right — both checked "the newest way" — and why are they not all sent
at once. The first two answers were yes. Everything the checking found wrong
was this project's own. Three findings are worth the five parts.

---

### 1. ★ An instrument that could not see the event it was written for

**現象** `harness/recheck_upstream.sh`, written the day before so that week 14
would know whether anything had moved, printed `same` for #526 and #527:
open, 0 comments, 0 review comments. Reading the reviews, the timeline and the
check runs by hand agreed. The agreement was luck: its rows compared two
counters, and a maintainer's decision need not move either.

**假設** (1) an approval without a comment moves `comments` or
`review_comments`, so the tool would have seen it; (2) it moves neither, so the
tool prints `same` for an approved pull request; (3) it moves only
`updated_at`, which the tool does not compare either.

**先驗哪個、為什麼** (2), because it is the one in which the tool is silently
wrong, and because it can be measured on somebody else's pull request instead
of waited for on mine: five recently closed `libspdm` pull requests, their
reviews listed, their counters read. #3987: `APPROVED` by a
maintainer, an empty body, `comments` 0, `review_comments` 0.

**根因** (2). The rows were written from what a reply looks like — a comment —
and not from what a maintainer's decision looks like: a review, a label (#524
was labelled `bug` two minutes before it merged), a merge.

**教訓** ★ **An instrument that watches for an event is tested against the
event, not against its most common symptom.** The rows now carry the reviews,
the labels and the head, three more sources are read (#496, #358 and the
conformance suite's own `main`), and the self-test contains an approval with
no comment at all: fifteen cases, a baseline and fourteen mutations, and each
mutation first shows that it changed its input. That a request for changes behaves the same way is
inferred, not measured, and the script's header says so.

---

### 2. A merge ref three months old

**現象** `git ls-remote` listed `refs/pull/496/merge`, which on GitHub is the
test merge of a pull request into its base. A trial merge of #496 onto today's
`main`, in a throwaway clone, conflicted in three files.

**假設** (1) GitHub recomputes the merge ref whenever the base moves; (2) it
computes it when the head is pushed and leaves it; (3) `ls-remote` showed a
stale copy of something current.

**先驗哪個、為什麼** the one the objects answer without asking GitHub
anything: the merge commit's parents and date. `bcec6fa`, 2026-06-27, first
parent `2f053dc`, 33 commits behind today's `main`. That rules out (1) and
(3) in one command.

**根因** (2), as far as this pull request shows. For #526 and #527 I had
checked that the merge ref's first parent is today's `main`, which is why
theirs mean something; for #496, its existence alone would have read as
"mergeable".

**教訓** A derived artefact carries the date it was derived on. Check its
inputs, not its existence: a merge ref proves nothing until its first parent
is today's `main`. It is candidate ⑲'s submodule pointer again — the
consumer's copy of an answer, read as if it were the answer.

---

### 3. Two citations of my own, copied rather than pasted

**現象** To re-read candidate 4 at the head I listed every
`libspdm_get_certificate` call in `spdm_emu`: none is in
`spdm_requester_spdm.c`, the file `docs/upstream/README.md` names; the
requester's four are in `spdm_requester_authentication.c`. To re-read ①, I
printed `requirements.txt`: six lines, where the page quoted four.

**假設** (1) upstream moved the code after 09-01 and the file after 09-12; (2)
the citations were wrong from the day they were written; (3) a file was
renamed.

**先驗哪個、為什麼** (1) and (3) together, because one command answers both:
the same four line numbers, 63, 71, 78 and 107, at the pin `5f01d2f` and at
`eff07cf`, and the same `requirements.txt` blob, `fabca0ad`, at both. So (2).

**根因** (2). Both were written by hand: a file name from memory of where the
requester lives, a package list shortened onto one row. Neither changed a
conclusion — every call site tests `IS_ERROR` only, and no line of the six has
an upper bound — and both were public for weeks.

**教訓** Candidate ⑭'s lesson, *evidence is the command's output, pasted*,
covers the parts of a record that look like metadata as well: the file name
and the quoted file are evidence. Re-reading a claim at the head means
regenerating its citation, not re-reading the sentence.

---

### Smaller things, each checked

- **Upstream, 19:14–19:39 UTC on the 29th** (03:14–03:39 here). The three
  owners' heads unchanged: `spdm-emu` `eff07cf`, `libspdm` `a6994ee`, and the
  suite's own `main` `7acde98`, read from the suite. #526 and #527: the
  trees behind `refs/pull/N/head` are the tested trees, the merge refs sit on
  today's `main`, no review, comment or label, upstream CI 45 of 45. Their
  `Tested:` runs were repeated on the bytes GitHub serves: 0003's four lines,
  and the repro block taken from the body GitHub returns, run as it stands in
  a fresh virtualenv, `exit 0` before and `exit 1` after; 0004's runs, 25 of
  25 rows identical to the send session's, and `--trans NONE` without
  `CHUNK_CAP` decoded message by message as far as `MEASUREMENTS` rather than
  judged by its `rc=0`. 0004's build was not repeated.
- **All thirteen unsent candidates are still present**, each at the head of
  the repository that owns it, and **29 searches found none reported
  upstream** — the first search for any of them; until tonight the rule that
  turned ⑳ into #358 had been applied only to what was sent.
- **Two facts that order what goes next**: #358 is assigned to its reporter,
  so ⑳ starts with a question there; and all 91 of ⑮'s `exit(0)` are in
  `process_args()`, where #527 adds 25 lines and #496 54, so ⑮ goes last.
- **`libspdm` #3996**, opened on the 29th, changes the value written into the
  TCP binding's `PayloadLen`, not the header's size. Nothing #527 states
  depends on it.
- **DMTF-2026-0004's record drifted**: its credits gained a finder and its
  `updated_at` did not move, so the hash caught what the timestamp did not.
  Read, not re-pinned: its assessment is week 14's first task, and the re-pin
  belongs with it. Until then the recheck reports it as `CHANGED`, which is
  correct.
- **`harness/check_upstream_commit.sh` refused a linked worktree**, the way I
  had pointed it at the two pull requests' refs. It now asks git for the top
  of the tree; three self-test cases, one it must accept and two it must
  refuse.
- **My own, tonight, all caught before they were pushed**: a count read from a
  hunk header, `+818,60`, where the diff has 54 added lines; four sentences in
  the first draft of the upstream section that said more than the outputs
  behind them — a checker that is not committed, a build that was not
  repeated, a trial merge called `merge-tree`, and two issues described before
  they were read; and a commit subject of 51 characters, committed past a
  check that had printed 51. Amended before the push, and every commit after
  it was gated on the check instead of shown it.
- **The clean clone, before the documentation commits**, at `0a61035`:
  `verify_repo.sh`, all checks passed; `rats/appraise.py matrix --check`, ok;
  `c-drills` builds; the demo ended `ok` on `spdm-emu`'s sample chain; the
  three build trees' `BUILD_PIN.txt` match the pins.

### Decisions

- **Mine: everything found tonight is fixed tonight**, offered with a
  recommendation, rather than left for week 14.
- **The order of what is sent next is by event, not by list**: ⑱'s two lines
  and candidate 5 once either pull request is answered, since neither touches
  a file #496 or #527 does; ⑳ after #527 merges and a question on #358;
  candidate 2 after #527 and #496, which both edit `print_usage()`; 4 and ⑬
  as issues first; ⑮ last; ⑯ not before a Debug build has a root cause.

### Not done, and the reason for each

- **Re-pinning DMTF-2026-0004.** With its assessment, week 14.
- **Committing the script that checked candidate 2** against the program's
  own tables. Scratch tonight; it becomes evidence if candidate 2 is sent.
- **Recording the demo, printing the page, saying it aloud, `c-drills`, Day
  17's `TODO(me)`.** Mine, as before. Week 13 stays open.

## 2026-10-04 · Day 20 · a reviewer was right, and two more were sent

One sitting from 02:00 here, for four questions: was the reviewer on #527
right, was candidate 4 still worth an issue, was candidate 5 still worth a pull
request, and which candidate was waiting for #496. Yes, yes, yes, and ⑮ —
though #496 is no longer what it waits for. Every answer was measured on the
head on the day it was sent, and the author pressed every key that left the
machine. Three findings are worth the five parts.

---

### 1. ★ "Nothing changed" was evidence only after the library said something had

**現象** With the requester's slot-0 trust anchor swapped for a stock root that
never signed the responder's chain, the capture was the stock arm's, message
for message: 578 messages in the same order, exit 0, and the same four lines
of output.

**假設** (1) libspdm returned `VERIF_NO_AUTHORITY` and the requester ignored it,
which is the finding; (2) the swap was never read — another algorithm's
directory, or a trust anchor loaded from somewhere else; (3) the authority
check did not run at all.

**先驗哪個、為什麼** (2) and (3), because either would make the identical capture
mean nothing, and one measurement separates all three: the value the library
returns at the call. `gdb`, with a `FinishBreakpoint` on
`libspdm_get_certificate_ex`, on the binary as built — no rebuild, so what was
measured is upstream's program and not a copy with a `printf` in it. Stock
files: `0x00000000`, three times. Swapped: `0x40020003`, three times.

**根因** (1). The library noticed, and said so in a status whose severity
`LIBSPDM_STATUS_IS_ERROR` does not count, and the requester tests nothing else.

**教訓** ★ **An unchanged outcome is evidence of indifference only beside a
measurement that shows the input was read.** It is 2026-09-30's rule, that a
mutation must be shown to land, met from the other side: there a self-test
proved each mutation changed its input; here a return value proved the swap
reached the code that should have reacted. And the instrument that reaches the
unmodified program comes before the one that needs a rebuild.

---

### 2. A reproduction that passed by luck

**現象** The block written for the issue — the responder started with `&`, the
requester straight after — was run verbatim, and both sides exited 0.

**假設** (1) the requester retries its `connect()` until the responder listens;
(2) the responder was simply first, and a slower machine reverses the order;
(3) something in the shell makes the order fixed.

**先驗哪個、為什麼** (1), because if it holds the block is safe everywhere and
nothing else matters, and reading `init_client()` and its caller at the head
answers it.

**根因** (2). `init_client()` calls `connect()` once and returns `false` after
printing `Connect Error`; `platform_client_routine()` returns on that, and
nothing loops. The block worked because the responder won a race.

**教訓** A reproduction written for someone else is a claim about their
machine. A clean run on mine cannot test it; reading the code path that would
make it deterministic can. The issue says two terminals.

---

### 3. A table cell shortened into another claim

**現象** The issue's draft said the requester prints nothing about the status.
README Table 1, under the column "status the requester printed", said for 3b:
"only a warning".

**假設** (1) on 4.0.0-rc, on 2026-09-01, the requester did print a warning,
and no longer does; (2) the cell was shortened from a source that said
something else; (3) a debug build printed one.

**先驗哪個、為什麼** (1), because it is the one that would make the issue wrong.
`t3b_foreign.req.log` against `t0_clean.req.log` from 2026-09-01, with the hex
masked: the same six lines, so nothing was printed then either. Then the
source: `docs/tamper.md` says "none — it is a warning".

**根因** (2). In week 12's rewrite of the README (`0b1e467`, 2026-09-23), "none
— it is a warning" became "only a warning" under a column that makes it a
printed message. The cell carries no claim marker, so no check could see it.

**教訓** A table cell's claim is its header and its text together, and
shortening the text under a header can turn it into a different claim. Prose
copied from a source is checked against the source after it is shortened, not
only before. Fixed in `ef0fb88`.

---

### Smaller things, each checked

- **Upstream, 18:12–20:00 UTC on the 3rd** (02:12–04:00 here). `spdm-emu`
  `main` unmoved at `eff07cf`; `libspdm` at `319fd96`, 38 commits on, none in
  the certificate path. #526 approved by `steven-bellock`, with no comment.
  #527 reviewed and approved by `LeonLinAtAMI`, whose #531 carries #527's
  commit byte for byte. #532 is candidate 3, filed by someone else. #496
  unmoved. 94773 unmoved since 2026-09-23.
- **The reviewer's sentence was checked, not taken on trust**: without
  `CHUNK_CAP`, both `*_spdm.c` set `max_spdm_msg_size` to the given value, and
  0004 §3 measured `1024/1024`. The author acknowledged it with a reaction.
  Nothing waits on a written reply: `main` has no ruleset, and #527 reports
  `clean` with the thread open.
- **The first run for candidate 4 could not be used**: with the requester's
  default flow both arms ended 141 and 124, and both captures stopped at
  exactly 163,840 bytes. The stock arm failing in the same way assigned it to
  the setup, and naming the flow removed it. Where the default flow breaks was
  not traced; nothing here depends on it.
- **Candidate 5 was re-measured on four transports**: the comment is right for
  NONE only, and PCI_DOE's first payloads are not SPDM at all. Prepared
  unsigned, compiled under four targets' own flags with a negative control,
  then signed and pushed by the author as `d1ec185`, the tree unchanged.
  Upstream CI 45 of 45, DCO among them, the last check at 20:08 UTC.
- **#531's default path on NONE reads as #358's fix**, and #531 does not cite
  #358. Not built here, so not said there.
- **Mine, caught before anything left**: an "is it unpatched?" check that
  grepped for a word libspdm's own error message contains; a width check
  aimed at a whole file whose licence line is already 112 characters; and
  "nothing is printed" in the issue's draft.
- **No clean clone today**: only documentation changed. `verify_repo.sh` passed
  on the tree of each commit.

### Decisions

- **The author's**: a reaction to #527's suggestion rather than a reply; the
  issue submitted after he asked for a second look at whether it was needed,
  which found it not necessary but worth sending — its one real cost is the
  change it offers if the answer is yes.
- **Mine**: #527's commit left alone, because #531 is built on it and already
  says the sentence; `MCTP_KERNEL` added to the issue's sentence about real
  responders, which made an inference checkable; the two sends recorded in
  `docs/upstream/README.md` rather than in new numbered files, because
  neither needs more than its section.

### Not done, and the reason for each

- **Building #531** to see whether it fixes #358. Not this project's change;
  one build, when there is a reason to say it there.
- **The one-page summary** stays as it is: it says its data stops at
  2026-09-29, and its upstream line is still true of that day.
- **Recording the demo, printing the page, saying it aloud, `c-drills`, Day
  17's `TODO(me)`.** The author's, as before. Week 13 stays open.

## 2026-10-12 · Day 21 · a step that had never run, and four of four merged

One sitting from 23:00 here, into the 13th, for three questions: what had
merged, why CI was red, and which of the remaining candidates are worth
sending. All four pull requests sent to `DMTF/spdm-emu` are merged; CI was
red for a reason of this repository's own; and of the rest, two are worth
sending and none is necessary. Three findings are worth the five parts; the
third came after midnight, from a question the author asked.

---

### 1. ★ A scheduled step's first run was its first test

**現象** The weekly `upstream` job failed on 2026-10-05 and 2026-10-12, exit
134 in "Its own unit tests": `test_spdm_requester` aborted in
`req_get_digests_case24`, at `get_digests.c:1488`, `Assertion 'false'
failed`. The libspdm commit is pinned, so the code under test was the same
on the day the step was written, 2026-09-22, as on the days it failed. The
step had never passed: on 2026-09-28, the first scheduled run, an earlier
step had stopped the job.

**假設** (1) the runner image moved — a new compiler or library under a
pinned source; (2) libspdm `8a92317` fails its own unit tests in a Release
build, an upstream defect of exactly the kind this job is there to notice;
(3) the step runs the tests in a way upstream does not.

**先驗哪個、為什麼** (3), because the line number chooses between them for
free: 1488 is the `assert(false)` after
`libspdm_read_responder_public_certificate_chain()` returns false — a file
read. (1) was weak already: the two failures ran on different runner images,
20260927 and 20261004, and failed identically. (2) was contradicted twice:
libspdm's own workflow at that commit runs `make copy_sample_key`, then
`cd build/bin`, before every test; and this repository's `w10-coverage` run,
which does the same in a Debug build, records `test_spdm_requester ok`. Then
one build of a clean clone with the job's exact commands, and four arms: as
the job ran it, `cd bin` only, keys only, and both.

**根因** (3). The tests open their keys by relative path; the step copied no
keys and ran from `build/`. Either half alone fails at the same assertion,
with the responder at 40 groups failed; both together pass — requester 52
groups, responder 45, `test_crypt`, and the three other binaries libspdm's
workflow runs for this configuration. Fixed in `0451fac`, which also runs
every binary before failing: under `bash -e` the old loop stopped at the
first, so on both red runs only the requester ran.

**教訓** ★ **A check that has never run is a claim, not a check — and a
scheduled one runs for the first time unattended, in public.** This step was
written on 2026-09-22 and first executed on 2026-10-05, and its first result
landed on the README's badge. The repository already held a working
invocation of the same tests, `harness/run_coverage.sh`; the step was written
fresh instead of derived from it. So a job that only runs on a schedule is
dispatched by hand on the day it is written, and a new invocation of an
upstream tool starts from the one that already works — week 1's rule, read
the source before writing the flags, applied to the CI file.

---

### 2. A badge read that answered a different question

**現象** `ci.yml` said a failure in the weekly job had not changed the
README's badge on 2026-09-28, "fetched and read afterwards". On 2026-10-12
the badge said failing, and the last push run was green.

**假設** (1) GitHub changed how an unfiltered badge picks its run; (2) the
earlier read came after a later run had passed; (3) a cached image.

**先驗哪個、為什麼** None of them can be tested now: the earlier read left no
record but its sentence. What can be measured is the present, and the
present decides what to do. At 15:21 UTC, with no run after the failed one:
unfiltered `failing`, `?branch=main` `failing`, `?event=schedule` `failing`,
`?event=push` `passing`.

**根因** Not established. Whatever the earlier read saw, the unfiltered badge
follows scheduled runs now, which is the opposite of what `ci.yml`'s own
argument for a weekly job assumed.

**教訓** A sentence that records what something did *not* do needs the
conditions it was read under, or it reads as a property of the system. The
badge now asks for `event=push` (`614bc7c`), which makes the assumption true
by construction rather than by one observation, and the `ci.yml` sentence is
corrected in place rather than deleted.

---

### Smaller things, each checked

- **Merged**: #534 on 2026-10-04 by `steven-bellock`, seven hours after it was
  opened; #526 on 10-05, by him; #527 on 10-12, by `jyao1`. Each by rebase,
  with its message and every changed blob byte-identical to what was sent
  (1, 1 and 8 blobs), read from the API rather than from the notification.
- **#533 answered**: option 1, assigned to `LeonLinAtAMI`. Not sent from here.
- **`9975786` is not ours**: Leon's fix for an em dash in `command.h` that
  broke MSVC under code page 950. None of the three patches adds a byte
  outside ASCII — checked, because #534 edited that file.
- **The advisory step's four `DRIFT` lines** are GitHub adding a `comments`
  count to the advisory API. With that key removed, 0001–0003 hash to their
  pins byte for byte; 0004 also carries the credit change already known, and
  no `updated_at` moved. A hash of the whole record cannot tell a publisher's
  edit from a schema change; W14's re-pin decides what to hash.
- **`recheck_upstream.sh` said `NO DATA` ten times**, the anonymous allowance
  spent, and called none of them unchanged. Each was read by hand.
- **④ re-judged**: the tables it should consult were in the file all along, so
  it needs no maintainer's call. ⑥ is eleven parse errors on OPA 1.20.2. Both
  are outside every open pull request; 2 and ⑮ are inside four.
- **Mine, caught before committing**: "all four landed on later commits", in
  `docs/limitations.md`. #524 and #534 landed on exactly the commits they were
  tested against.
- **No clean clone today**: the one code change is a CI step a clean clone
  does not run; its body was extracted from `ci.yml` and run directly, with
  two mutations. `verify_repo.sh` passed.

### Decisions

- **The author's**: 94773 waits one more week, after being shown that Gerrit's
  attention set holds him and three threads are open; which of ⑥ and ④ to
  send, if either, is his to choose from the list in `docs/upstream/README.md`.
- **Mine, delegated**: the badge counts push runs only, because the job that
  turned it red builds other people's code, which is `ci.yml`'s own argument;
  and the fix and this record are pushed tonight. Dispatching the weekly job
  by hand is a write to GitHub, so it is his keystroke; if he does not, the
  scheduled run on 2026-10-19 tests the fix.

### Not done, and the reason for each

- **The fixed step has not run on GitHub.** Only a dispatch or 2026-10-19's
  schedule can run it there.
- **#536 is in review** — see below. Nothing there is the author's to do
  until someone answers.
- **The one-page summary** still says 2026-09-29, and its upstream line is
  true of that day. It is worth updating before it is printed, and it has not
  been printed.
- **Recording the demo, printing the page, saying it aloud, `c-drills`, Day
  17's `TODO(me)`.** The author's, as before. Week 13 stays open.

### After midnight: candidate ⑥, prepared

- **The author asked me to choose** among ⑥, ④ and a question about ⑮. ⑥:
  a reviewer can check all of it from the change alone, it touches nothing
  any open pull request touches, and it sits where #524 and #526 landed.
  Prepared on `8f36665` as `5800c37`, unsigned, after a duplicate search that
  found nothing; `docs/upstream/README.md` has the steps that send it.
- **The first run of its checks printed nothing and exited 1.** The check
  script had a bug, and its stderr was not captured, so the run looked like a
  quiet failure of the change. Nothing was concluded from it. A check that
  prints nothing has not checked anything: stderr goes where stdout goes.
- **The run then found the commit message wrong**: it said the readme's
  command exited 1 before the change. `opa eval` exits 2 on a parse error,
  and `opa check` exits 1. Corrected before signing; the tree, `89010fc`, did
  not change. Week 1's lesson, that an exit status is not a verdict, met from
  a new direction: two commands of one program report the same failure with
  different statuses.
- **After ⑥, eight of the twenty candidates are unsent and still true**: ④,
  sendable now; ⑮, ③ and 2, later and question-first; 13 and 16, which need
  work before they are sendable; ① and 18, which will not be sent.
- **Sent as #536**, 16:52 UTC, by the author, after the second look below:
  head `09557d7`, tree `89010fc` as tested, body byte-identical to the draft
  (1245 bytes, read back from the API), reviewers by CODEOWNERS. Checks:
  45 of 45, DCO among them, the last at 17:15 UTC.

### 3. ★ A compatibility claim measured on the wrong binary

**現象** The prepared message said `import rego.v1` "keeps the file valid where
v0 is still the default" — every 0.x release. The author had signed and
pushed it, and before opening the pull request asked once more whether the
change was needed at all.

**假設** (1) the claim holds for every 0.x release; (2) it holds only from the
release that introduced `import rego.v1`; (3) 1.20.2 under `--v0-compatible`
parses as an old release does, so the check already made covers the claim.

**先驗哪個、為什麼** (3), because it was what the sentence had silently rested
on, and testing it cost three downloads: OPA's official 0.58.0, 0.59.0 and
0.70.0 static binaries, each checked against its release's sha256 first.

**根因** (2). 0.58.0 rejects the change with three `rego_parse_error`; 0.59.0
and 0.70.0 read it and give the same `data.spdm` as the old file. And (3) was
wrong as a method: a new binary in compatibility mode is not an old binary.
The change trades the releases before 0.59.0 for every release since, which
is the right trade, and the message now says it is one — corrected and
re-signed by the author as `09557d7` before any pull request pointed at it.

**教訓** ★ **A compatibility claim is a claim about versions, so it is
measured on those versions or not written.** The other checks of the night
had all passed when the question was asked; it found the one sentence that
had generalised past its measurement, and that is what asking again is for.

## 2026-10-13 · Day 22 · a change asked for, and five of five merged

Two sittings. From 01:45 here, #533's assignee having asked this project to
send the change itself, stacked on his #530, it was prepared and tested; from
21:00 the author reviewed it, and the freshness check before his sign-off found
that the ground under it had moved. Sent as #537 at 21:19. #536 had merged in
between, so all five pull requests sent to `DMTF/spdm-emu` before it are
merged. Three
findings are worth the five parts, and two of them are about the instruments
rather than the thing measured.

---

### 1. ★ A sample that had never connected, and the first suspect was ours

**現象** The attester sample, run against the shipped responder to exercise its
two new lines, stopped after four messages: `GET_CAPABILITIES` answered with
`ERROR(InvalidRequest)`, `libspdm_init_connection - 0x8001000a`, exit status 0.
Run with `--ver` from 1.0 to 1.4, it sent the same four messages each time.

**假設** (1) this change, or #530 under it, broke it; (2) #527 — the author's
own, merged hours earlier — broke it, since it changed how the emulators size
their buffers and `GET_CAPABILITIES` carries those sizes; (3) the sample's own
configuration breaks a rule the responder enforces, and always has.

**先驗哪個、為什麼** (1) was already excluded by the design of the test: the
build without the change failed identically. Of the other two, (2) first,
because it is the one whose cost lands on this project if it is true — a merged
change of ours breaking a shipped sample — and because the 4.0.0-rc2 build,
from before #527, was already on disk: one run, and a byte comparison of the two
requests. The five identical `--ver` runs were read as a symptom as well: five
inputs, one output, so the option never reached the context — and the source
agreed, because the sample never sets the SPDM version.

**根因** (3). At `eff07cf` the request is byte-identical: `Flags` `0x000072c6`,
no `CHUNK_CAP`, `DataTransferSize` 4,608, `MaxSPDMmsgSize` 163,840. libspdm
requires the two sizes to be equal without `CHUNK_CAP`
(`libspdm_rsp_capabilities.c` 239–244), and the requester emulator, with the
same two sizes, passes because it sets `CHUNK_CAP`. `--cap` cannot rescue the
sample: `process_args()` accepts it only from the requester and the responder.
Since #531, `--max_spdm_msg_size 4608` can — the request then carries 4,608
twice and the sample runs to the end — which was found only when this entry's
own sentences were audited. No workflow runs the sample, so nothing had
noticed. It is candidate 21, and
since #531 the sample tells the new size helpers that it chunks while not
saying so on the wire.

**教訓** ★ **When one of the suspects is your own merged work, test that one
first — not because it is the likeliest, but because being wrong about it costs
you, and someone else is already relying on it.** And a sample that is built
but never run is not tested by being built: CI compiling the attester said
nothing about whether it works. Five different inputs giving one output is the
instrument saying that the input never arrived.

---

### 2. ★ A comparator that could not say "different"

**現象** The first before-and-after comparison reported the same message order,
by hash, for the stock and the swapped anchors and for the builds without and
with the change: every pair the same.

**假設** (1) the orders really are the same, which is what the issue had found
with a full decode; (2) the comparator reads something that is the same in
every record, so it would call anything the same.

**先驗哪個、為什麼** Neither was tested at the time, and that is the finding: (1)
was what was expected, so the result was not questioned. It was caught by
accident, when the attester's raw records were printed to diagnose finding 1
and every one of them began `00 00 00 c0`.

**根因** (2). Each record in these captures starts with four bytes of MCTP
header, and the comparator took the message type from byte 0. Every item was
`00`, so it was comparing lengths, and any two flows of equal length hashed
alike. Fixed to read byte 4, and it now prints how many distinct items a
sequence holds — 24 for the requester's flows — so a sequence with one is
visibly broken. The comparison was re-run before anything was written down.

**教訓** ★ **"Same" from an instrument means something only after it has shown
that it can say "different".** The repository already holds that rule for its
tamper arms, where a mutation must change its input before its verdict counts;
here it applied to the measuring tool itself. A positive control can cost one
line: print what the comparator saw.

---

### 3. The freshness check that moved the commit

**現象** The change was prepared at 18:36 UTC on the 12th, on #530's head
`92034e5`. When the author had reviewed it, eighteen hours later, `main` had
two new commits and #530's head was `9517beb`.

**假設** (1) #530's change itself had been revised in review; (2) a rebase only,
its lines unchanged; (3) the commits now under it change what the tests
measure, even if #530 did not.

**先驗哪個、為什麼** (1) and (2) together, with one `range-diff`, because it is
cheap and decides whether what the author had reviewed was still the thing to
be sent. Then (3), by re-running everything, because one of the new commits,
#531, had changed the attester's size setup and the buffer sizes, and the
commit message states those sizes.

**根因** (2), and not (3): #531 merged, #530 was rebased onto it with its added
and removed lines identical, and every measurement came out the same. But one
sentence in the message was no longer true — "on #530's head (92034e5)" — and
#530's patch-id had changed although its lines had not, because patch-id
hashes the surrounding context as well.

**教訓** **A hash in a commit message is a claim with an expiry date: the next
rebase of the change below it.** The base belongs in the record, where it can
be dated, and the message now says "on top of #530". And a stacked change
cannot rely on its base keeping its patch-id; when #530 lands, the way this
branch is rebased has to allow for that.

---

### Smaller things, each checked

- **#536 merged**, 06:45 UTC, by `jyao1`, with no review and no comment; it
  landed as `1229103` on `c1bdbe0`, with message, author and blob
  byte-identical to `09557d7`. Five of five.
- **Leon's responder-side paragraph**, addressed to `steven-bellock`, read
  against libspdm `98caf80`: it holds — `IS_ERROR` only at line 611, and the
  status overwritten at 723. Not this project's question, and left alone.
- **The slot-1 line nobody predicted**, in the attester variant with one root,
  was explained by the root hash at the head of each saved chain — slot 1
  chains to `ca1.cert.der` — and not by assumption.
- **The throwaway patch's first version provisioned before negotiation** and
  loaded no root; its own `printf` said so, which is why it had one.
- **The pull request's body first compared as different**, because the reviewed
  files had been read through `wsl -- cat` from Git Bash into two zero-byte
  files. Both comparisons failing at once, and two sizes of zero, said the
  check was broken rather than the body; re-run inside WSL, byte-identical.
- **Reviewers**: the API gives the author `pull` on `DMTF/spdm-emu`, so Leon,
  who offered to review, is mentioned in the body instead.
- **#537's checks**: 45 of 45, DCO and all eighteen VS2019 builds among them,
  the last at 13:41:55 UTC — the MSVC builds being the one place this change
  could not be compiled here.
- **Clean clone at `42eeff1`**, before this entry: `verify_repo.sh`,
  `rats/appraise.py matrix --check` and `make -C c-drills` all exit 0, and the
  libspdm pin matches for all three flavours.
- **Mine, caught before committing**, by reading every new sentence against
  what was measured: "with at most a label or an approval" in
  `docs/limitations.md` — #534 had both; a "now" in the README for a change
  still in review; "every pull request sent is merged", written while #537
  was open; "four open pull requests edit `spdm_emu.h`", one of which had
  merged; "the responder hashed the same in every build", true only within
  each stack; and "no command line gets past it" for candidate 21, which
  `--max_spdm_msg_size 4608` measurably does since #531.

### Decisions

- **The author's**: I write the C, he reviews and signs; no separate reply on
  #533, the pull request being the reply; record tonight and push.
- **Mine, delegated**: stacked on #530 now, as a normal pull request rather
  than a draft, because the assignee asked for exactly that and a draft does
  not notify the code owners; `EMU_INFO`, inline, no new macro; the attester
  tested through a local patch rather than not at all, and the patch not sent.

### Not done, and the reason for each

- **Candidate 21 is not sent.** Which of its two fixes is right is the
  maintainers' call, so it is a question, and the author's to ask when he
  chooses.
- **Candidate 20 is not re-measured**, although #531, which may close #358, has
  merged. One build and one run; not part of this change.
- **The fixed weekly CI step has not run on GitHub**, and **the one-page
  summary** still says 2026-09-29: as on Day 21.
- **Recording the demo, printing the page, saying it aloud, `c-drills`, Day
  17's `TODO(me)`.** The author's. Week 13 stays open.

## 2026-10-15 · Day 23 · an approval that came with a rule

One sitting, from 20:30 here. #537 had been approved, with a request to rebase
it onto `main` rather than onto the unapproved #530 beneath it. It was rebased,
every run repeated, sent back by the author and merged by the maintainer at
22:07 here, and candidate ④, the CoRIM names, went as #542. Four findings are
worth the five parts: the second is a sentence of this repository's that its
own evidence had contradicted for a month, and the fourth is the author's
question about a red check.

---

### 1. ★ A conflict that was not ours

**現象** GitHub showed #537 as conflicting once `main` had taken six commits on
10-14 and 10-15, and the maintainer, approving its commit, asked for it on
`main`:
*"In general please do not rely on unapproved branch, that will cause
dependency issue unnecessarily."*

**假設** (1) `main`'s new commits touch #537's own lines; (2) the conflict is
#530's, the commit underneath; (3) both.

**先驗哪個、為什麼** (2), by merging each commit onto `main` with
`git merge-tree --write-tree`, which needs no working tree and answers (1) and
(2) at once: if #537's commit alone merges clean, the rebase has nothing of its
own to resolve. `jyao1` had written *"conflict again..."* on #530's page the
day before, which made (2) the likelier, but a likelier answer is not a
measured one.

**根因** (2). `9517beb` conflicts with `main` in `doc/spdm_emu.md`, `key.c`,
`spdm_emu.c` and `spdm_emu.h`, which #529, #538 and #540 also edit; #537's
commit alone merges clean, and the rebase had nothing to resolve. Stacked on
#530, the change had taken on #530's conflicts as its own.

**教訓** ★ **Stack on what is merged, not on what is promised.** A dependency
on an open change belongs in the description, where it costs nothing, not in
the commit graph, where every conflict and every rebase of the change below
becomes yours. Day 22 records the stack as my decision, made because the
assignee asked for it. The person who merges decides the order; when the two
differ, ask the one who merges before building on the other's word.

---

### 2. ★ A sentence about silence, contradicted by its own log

**現象** #529's new help text: *"A Responder using slow algorithms, such as
SLH_DSA, needs a large value to give the Requester enough time."* Candidate 16
— no signed operation completes with SLH-DSA — had been put down to signature
verification by elimination, and `docs/upstream/README.md` and
`docs/pqc-cost.md` both said that the requester exits 1 having printed nothing.

**假設** (1) a timeout: a CTExponent of 0 leaves no time for a slow signer,
and verification was never reached; (2) verification, as written; (3)
something else, which the silence had hidden.

**先驗哪個、為什麼** None of them by a new run. The arm's requester log was
already in the repository and costs nothing to read, and the hypotheses predict
different things in it: a timeout and a failed verification end in different
statuses, if the requester printed any.

**根因** It had printed one. `S1-all.req.log` and `S1-obo.req.log` begin
`ERROR: do_authentication_via_spdm - 80020001` — `LIBSPDM_STATUS_VERIF_FAIL`,
*"verification of the provided signature digest, signature, or AEAD tag
failed"* — written by `EMU_ERR` to stderr. (2) holds and (1) is out. And
"printed nothing" was false on the day it was written: the logs and both
sentences were committed on 2026-09-14.

**教訓** ★ **"Printed nothing" is a universal claim about a file, and it gets
the check that "every capture" and "never" get: the whole file, read, before
the sentence is written.** A hint from upstream is a hypothesis, tested against
the evidence already on disk before anything is rewritten; here the evidence
had held the answer for a month. And the status says what the old sentence
hid: a correctly sized SLH-DSA signature from the shipped responder gets the
status Table 1 shows for a signature altered in flight.

---

### 3. A fact recorded three times, and not read

**現象** The script that applies ④ stopped before editing anything: `STOP: CR
in file`.

**假設** (1) the checkout converted the line endings; (2) the file is CRLF
upstream; (3) the script wrote the CR itself.

**先驗哪個、為什麼** (1) and (2) together, with `git ls-files --eol`, which
reports the index and the working tree side by side, before reading any of the
script.

**根因** (2): `i/crlf w/crlf`. `CoRimTool.py` is stored with CRLF, all 392
lines, where `OpaTool.py`, `SpdmMeasurement.py` and the policy beside it are LF.
This repository knew: `docs/upstream/0001-corim-verify.md` and
`0003-corim-exit-status.md` record "392 CRLF, 0 bare LF" for #524 and #526,
and `docs/upstream/README.md` records it again for #524's rebase. I wrote the
edit script without reading them. Its guard, written for this repository's own
rule — LF everywhere — stopped it, and the script was changed to keep the
file's endings and to count them before and after the edit.

**教訓** **The third time a file needs the same care, the care belongs in the
tool, not in a record somebody has to remember to read.** A guard that refuses
an unexpected byte did here what the record could not: it turned a 392-line
diff, in which a reviewer would have had to find three lines, into the three
lines.

---

### 4. ★ A red check, minutes after the merge

**現象** Minutes after #537 merged, `DMTF/spdm-emu`'s front page showed *"Some
checks were not successful"* for `main`, and the author asked whether his
change had caused it.

**假設** (1) the change breaks the MSVC build with OpenSSL, which nothing here
can compile; (2) the merge produced a tree other than the one the pull request
tested; (3) the CI's own infrastructure.

**先驗哪個、為什麼** (2) first, because it is one API call and it settles (1)
as well: if `main`'s tree is the tree that passed all 45 checks on the pull
request, the code cannot have changed between green and red. Then the failing
job's list of steps, because a step's name says what was being done when it
failed, before a line of log is read.

**根因** (3). `423ba4e`'s tree is `216ee85`, the pull request's, and its
message is byte-identical. The one failure, `VS2019_openssl_build`, stopped in
its second step, `actions/checkout`, with *"unable to access
'https://github.com/google/boringssl.git/': Empty reply from server"*, fetching
a submodule five levels down; its build and test steps were skipped. The other
43 checks of the same commit, seventeen VS2019 builds among them, passed.

**教訓** ★ **A red check is a statement about a step, not about a commit.**
Read which step failed, and compare the tree with the one that passed, before
asking whose change it was; the last thing merged is a suspect, not a cause.
It is CLAUDE.md's second red line — an exit status is not a verdict — at the
size of a CI page.

---

### Smaller things, each checked

- **The runs on `main`**: 578, 576 and 582 messages, in the orders of
  2026-10-13; slots 0, 4, 0 / 4, 4 / 0, 4, 0, 0, 4 with the anchors swapped and
  none with the stock ones; the attester with the throwaway root patch, slot 1
  or slots 0 and 4, its eight chains and measurement identical without and with
  the change. The responder's binary is the same in both builds, and a clean
  rebuild of the commit reproduces the tested binaries.
- **The libspdm sync** could not be checked out with `git submodule update`:
  this clone's submodules come from a local mirror, and a commit no ref reaches
  is re-fetched from there over a `file` transport that git refuses. Fetched
  from GitHub by hash and given a ref. The nested Mbed TLS pointer had moved
  too; synced, and a rebuild compiled nothing.
- **My own blind guard**: the matrix script refused to start a run if a
  responder was already running, with `pgrep -x spdm_responder_emu`, and
  `pgrep` never matches a process name longer than fifteen characters. It could
  not fire. The runs stand on other evidence: the script waited for each
  responder to exit, and every one exited 0 after saying it had stopped, so
  none was left for the next run. The later scripts use `pgrep -f`.
- **My own record went stale in five minutes.** The record of the rebase was
  committed at 14:12 UTC calling #537 in review; it had merged at 14:07:58,
  after my last read at 14:03. Caught because the author asked about the red
  check, before anything was pushed, and recorded in the commit after it. The
  freshness check belongs immediately before the commit that states the
  state, not before the writing of it.
- **Candidate 3**: tonight's first account to the author filed it as resolved,
  on #532's closed state alone. Reading the responder at `8674afe` corrected
  that before anything was written down: the shared `res` is still there.
- **⑳**: #358's case no longer fails at `8674afe`. Not bisected to #531, and
  #358 is someone else's issue, so nothing was said there.
- **The rebased commit's sign-off** was stripped before the author reviewed
  it, so that his sign-off on `9fdfdf1` is a statement about the bytes that
  were rebased and re-tested, not one carried over from `5195934`.
- **The reply on #537** is the author's draft, reviewed before posting; three
  changes were suggested and taken — a causal "so", "against main", and a
  sentence acknowledging the request — and he posted it at 13:41 UTC.
- **Checks**: 45 of 45 on #537's `9fdfdf1`, all eighteen VS2019 builds among
  them — the one compiler the change never met here; 45 of 45 on #542's
  `0bdb70b`, the last at 14:08:55 UTC.
- **Clean clones at `7eaddc9` and at `8484226`**, before this entry:
  `verify_repo.sh`, `rats/appraise.py matrix --check` and `make -C c-drills`
  all exit 0 in both, and the libspdm pin matches for all three flavours.
- **Mine, caught before committing**, by reading every new sentence against
  what was measured: "the one file in that directory stored with CRLF" — its
  `readme.md` is CRLF too; "the same" for the runs with the requester's
  `CHUNK_CAP` cleared, which were read from their logs, without a trace; and
  "which this file recorded", for a fact recorded in `0001` and `0003`. After
  the merge, before the push, two more in `docs/limitations.md` that #537 had
  made false: that no merged change drew a maintainer's comment, and that each
  change was tested against one upstream commit.

### Decisions

- **The author's**: one more change tonight; the reply's wording; record and
  push tonight.
- **Mine, delegated**: ④ as that change, the one sendable row that needs no
  maintainer's call; the approved diff kept exactly, so the copyright year that
  #530 had carried in `spdm_requester_authentication.c` was not added back; the
  sign-off stripped from the rebased commit.

### Not done, and the reason for each

- **Candidate 3 is not raised again.** A maintainer closed the issue, and its
  reporter had offered a fix; whether, and where, is the author's question.
- **Candidate 21 is not sent**, as on Day 22: a question, and the author's to
  ask.
- **#358 gets no line from here**: someone else's issue, and the author's if he
  wants one.
- **Candidate 16's Debug build** is not this session's.
- **The weekly CI step and the one-page summary**: as on Day 22. **Recording
  the demo, printing the page, saying it aloud, `c-drills`, Day 17's
  `TODO(me)`**: the author's. Week 13 stays open.

## 2026-10-17 · Day 24 · a question that had been asked

One sitting, from 16:58 here. #542 had merged overnight, and so had #530, the
pull request two rows of the candidate table had been waiting on. The author
asked which two candidates were best sent next, and delegated the choice.
Candidate 21 and candidate 15 were prepared on `main` `376869f`, every
`Tested:` line run on the committed bytes, and left one sign-off and one push
from the author. Four findings are worth the five parts; the first changed what
was sent, and the second is this project's own harness doing what candidate 15
describes. The author signed, pushed and opened both the same evening, as #545
and #546.

---

### 1. ★ A design question that upstream had already answered

**現象** Candidate 21, recorded on 2026-10-13, ended: *"A question first,
because which of the two is upstream's call"* — set `CHUNK_CAP` in the
attester, or make its `MaxSPDMmsgSize` follow the flags it does set.

**假設** (1) the choice is open, and an issue is the right first step; (2)
upstream has made it already, for code next to the attester; (3) someone has
asked it already, and been answered.

**先驗哪個、為什麼** (3), then (2). A duplicate search is one query, and it
decides whether there is a question at all; the rule that it comes before
anything is written up as new dates from 2026-09-30. (2) next, by `git log -S`
on the samples next to the attester, because if a sibling had been fixed, its
fix is the answer and its commit the citation.

**根因** (3) and (2) — and this repository had known half of it. #458, opened
2025-12-16, says that `18e49ea`, *"Adjust MaxSPDMMsgSize based on CHUNK_CAP"*,
fixed the requester and the responder, and asks whether the attester and
validator samples were missed. Its reporter ran the validator sample, confirmed
the case gone on 2026-08-28, and it was closed; nobody answered for the
attester. 0004's duplicate search found #458 on 2026-09-29 and recorded it as
*"Closed as no longer reproducing"*, for both samples, which the issue does not
say. Two weeks later candidate 21 was written up as new without a search of its
own, and the one record that would have connected them said the problem was
gone. `18e49ea` landed as `5ef1123` in #428, which also raised
`LIBSPDM_MAX_SPDM_MSG_SIZE` from `0x1200`, equal to `DataTransferSize`, to
`0x28000` in builds with SLH-DSA (`97aeeed`): the attester broke in the pull
request that fixed its siblings, and the choice the row called upstream's had
been made fourteen months before.

**教訓** ★ **A closed issue is read against every part of what it reported, and
summarised that way: "no longer reproducing" is a claim about each part, and
#458 was closed for one of its two.** And "upstream's call" is a claim about
upstream's history — the closed issues and `git log -S` on the sibling code
come before the word "question". Day 23's third finding was a record nobody
read; this is a record read once, summarised too widely, and then trusted.

---

### 2. ★ My harness passed a run that never happened

**現象** The run harness reported `client_rc=0 responder_rc=0` for the
attester on `--trans NONE`, with logs of 177 and 176 lines.

**假設** (1) the run worked, and the parser of the capture failed; (2) one of
the two programs refused its arguments; (3) a port collision.

**先驗哪個、為什麼** (2), from the first and last lines of each log, which cost
nothing and decide between all three: a refused argument prints the usage.

**根因** (2), both programs. The harness passed `--pcap` to every run, and
`open_pcap_packet_file()` has no link type for NONE, so `process_args()`
printed the usage and called `exit(0)` in the responder and in the attester.
Nothing ran, and the exit statuses said success: candidate 15, the defect being
prepared that hour, the third time it has bitten this project's own testing
(twice on 2026-09-29 testing 0004).

**教訓** **A harness that reads exit statuses inherits every exit status that
lies.** Red line 2 applies to the tools written to check upstream, not only to
upstream: each run now asserts that the usage was not printed, and `--pcap` is
left off where the transport has no link type. The run became the example in
the pull request.

---

### 3. A test suite that did not reach one of its targets

**現象** Candidate 15's test runs every option `process_args()` matches, alone
and with the value `__bogus__`, on four programs: 476 cases, 423 rejected.

**假設** (1) 423 rejections cover the 101 changed exits, since every option
was run both ways; (2) some exits need an input no generic value produces.

**先驗哪個、為什麼** Neither by reading the 1,200 lines: a throwaway build in
which exit *k* returns *k* + 1 makes every site name itself, so the statuses
the cases produce are the coverage, measured.

**根因** (2): 98 of 101. The two expected — an `#ifdef _MSC_VER` branch and a
failed allocation — and one not: `--iface` rejects only an empty or overlong
name, and `__bogus__` is a valid one. Two cases more reached it, 99 of 101.

**教訓** **Coverage is measured on the build, not inferred from the inputs.**
The instrument is cheap when the sites are already distinct statements: number
them. It is the rule of 2026-09-14 — print the return value before reading
the library — applied to a test instead of to a bug.

---

### 4. Two sentences of mine, false, before anything was sent

**現象** The sentence audit of the two commit messages and the two pull
request bodies, run before the sign-off.

**假設** (1) none, since every number came from a run; (2) a number right and
a description of it wrong.

**先驗哪個、為什麼** (2), by reading each sentence against the log it came
from rather than against the summary of it.

**根因** (2), twice. *"refused before connecting"*: the attester's log shows
`connect success!` before the refusal — the socket was connected, and no SPDM
message was sent; now *"refused before GET_VERSION is sent"*. And *"prints the
usage … for everything it rejects"*: two of the 101 exits print a message and
no usage. A third was incomplete rather than false: "every option, alone and
with a bogus value" had not been run for `-h` and `--help` with a value; it was
run, eight cases, all 0.

**教訓** **A number checked against a run can sit inside a sentence that is not
checked against anything.** The audit reads words against the log, and the
summary is not the log.

---

### Smaller things, each checked

- **#542 as it landed**: `5b6e3a7` on `423ba4e`, the 1,535-byte message and
  the blob of `CoRimTool.py`, `08a4e885`, identical to `0bdb70b`.
- **Candidate 21's runs** changed one binary: the requester, the responder and
  the validator sample build byte-identical with and without the change. The
  secured messages differ in length from run to run, by the transport's random
  padding, so the runs are compared by the files saved and the cleartext
  messages, not by message length.
- **One pair of the workflow runs took one second**: the slot-0xFF pair, whose
  requester and responder both drop certificates for `PUB_KEY_ID`. Its capture
  holds 20 messages, and neither log a usage text.
- **The README's own table of what was done** said "six upstream changes (four
  merged, two in review)", false since 2026-10-13 and past two sentence audits,
  because each audit read the sentences that were new. Corrected.
- **`docs/limitations.md` §6 still said six changes merged**, in the heading
  of the bullet whose body `fad81eb` had given #542's merge: the README table's
  miss again, the same day. Found by grepping the docs for every count of
  changes before recording #545 and #546; corrected.
- **Clean clones at `c54ab88` and at `fad81eb`**, before this entry:
  `verify_repo.sh`, `rats/appraise.py matrix --check` and `make -C c-drills`
  all exit 0 in both, and the libspdm pin matches for all three flavours.

### Decisions

- **The author's**: that two be chosen, and the choice delegated; the
  sign-offs, the pushes and the pull requests.
- **Mine, delegated**: 21 and 15, both as pull requests rather than issues; 21
  by deriving `chunk_cap` from the flags, as `5ef1123` did, rather than by
  adding `CHUNK_CAP`, which would change what the sample advertises; 2 held
  for another day; 3 and ③ kept as questions.

### Not done, and the reason for each

- **Review of the two pull requests**, opened by the author at 13:09 UTC as
  #545 and #546: the maintainers'.
- **Candidate 2**: after these two; it does not go stale.
- **Candidates 3 and ③**: questions, and the author's to ask.
- **A build of the attester before #428**, to show it connected while both
  sizes were `0x1200`: read from the commits, not built.
- **`CHUNK_CAP` added instead**: inferred to connect, not built.
- **Candidate 16's Debug build** is not this session's.
- **The weekly CI step and the one-page summary**: as on Day 22; the step's
  next scheduled run is on 2026-10-19.
- **Recording the demo, printing the page, saying it aloud, `c-drills`, Day
  17's `TODO(me)`**: the author's. Week 13 stays open.

## 2026-10-19 · Day 25 · a text fix that had a behaviour

One sitting, from 20:00 here. #545 and #546 had merged overnight: nine of
nine. The author asked for the next two of the open candidates and delegated
the choice. Candidate 2 was prepared as a pull request on `main` `ce3b513` and
candidate 3 as an issue, each measured first; the author signed, and opened
both on pages pre-filled from the reviewed files, as #548 and #547. Four
findings are worth the five parts; the first changed what the pull request
says, and the second is this project's own tooling.

---

### 1. ★ A text fix that had a behaviour

**現象** Candidate 2 was recorded on 2026-08-17 as "`--help` omits three
capabilities the defaults set", and judged "a text fix outranked by ② on
usefulness"; every re-read since repeated the judgement.

**假設** (1) the omission is cosmetic: nobody uses the default list as a
value; (2) somebody does — starts from the documented list to change one flag
— and then the difference is behaviour.

**先驗哪個、為什麼** (2), by doing exactly that: each program's `--help` list
passed back as `--cap`, against no `--cap`, read on the wire. Two pairs of runs
turn a judgement about readers into a measurement.

**根因** (2). On `main` the lists advertise `Flags` `0x8800f7c6` and
`0xb818fbf7` instead of `0x8882f7c6` and `0xb99afbf7`, a `MaxSPDMmsgSize` of
4,608 instead of 163,840, and the default flow sends 32 messages fewer —
`GET_ENDPOINT_INFO` and `GET_MEASUREMENT_EXTENSION_LOG` among them — while
both programs exit 0. With the change, the same 2,272 messages in the same
order.

**教訓** ★ **The cost of a documentation defect is measured by following the
document.** "Cosmetic" was a claim about how the text is used, held for two
months without using it once; the measurement became the pull request's
table.

---

### 2. ★ The safeguard was the damage

**現象** The candidate-3 runs stopped on their first case:
`rsp/ecp384/bundle_responder.certchain4.de does not exist`, and so did the
other four.

**假設** (1) the sample files were renamed upstream before `ce3b513`; (2) the
script that ran was not the one written; (3) the copy of `build/bin` was
incomplete.

**先驗哪個、為什麼** (2): the name in the message lacks one letter, and the
session had reported the script changed on disk after it was written. Reading
it costs nothing and decides between all three.

**根因** (2). Every script of the session had gone through
`sed -i 's/\r$//'`, typed into PowerShell and passed through `wsl.exe`; sed
received `s/r$//` and deleted a trailing `r` from every line. The strip had
never been needed — the files were written with LF, 0 CR lines by
`awk '/\r/'`. The earlier scripts were read line by line: none ended a line in
`r`, and the one that edited the upstream file had its result checked against
the diff before. What stopped this one was the line before each removal,
`[ -f "$O/$SIDE/$F" ] || …`. Without it `rm` would have failed, the run gone
on with every file in place, and five runs would have said that removing a
chain changes nothing.

**教訓** **A cleaning step is an operation, and is measured like one: count
what it is meant to remove before running it.** And asserting that the input
exists before changing it is not paperwork: here it is the difference between
a loud stop and a false negative.

---

### 3. A sentence from someone else's report, measured before it was repeated

**現象** #532, the report of candidate 3 by someone else, says the responder
then serves an empty chain and *"No log line points at the missing file."* The
draft of #547 was about to say the same.

**假設** (1) true at `ce3b513`; (2) true when #532 was written, and changed
since; (3) never true for a missing file, and true of something else.

**先驗哪個、為什麼** The responder's own logs of the runs already made — free,
and they decide (1) against the rest; then `git log -S` on the message, for
(2).

**根因** (3). `libspdm_read_input_file()` prints `Unable to open file` with
the name, and has since `56eb4b2`, 2021-05-01, so at #532's time too. The
silent case is a chain that opens and does not verify:
`libspdm_read_responder_public_certificate_chain()` returns false after
`libspdm_verify_cert_chain_data()` without a word — the case this project's
`t3_cert` produced on 2026-09-10, and the reason its only trace was
`ProvisionedSlotMask`.

**教訓** **Another reporter's sentence is a citation like any other, and is
measured before it is repeated.** Measuring it did more than keep a false
sentence out: it found the case that is silent, which is the stronger report.

---

### 4. Three sentences of mine, before anything was sent

**現象** The sentence audit of the issue's draft, against the runs,
`git blame` and #532's text.

**假設** (1) none, since every number came from a run; (2) words about
history and structure, which no run checks.

**先驗哪個、為什麼** (2), because the numbers had been checked by the runs that
made them and the words had not been checked by anything.

**根因** (2), three times. *"the last paragraph of #532"*: the one before it.
*"these lines did not change"*: #538 did edit `spdm_responder_spdm.c`,
elsewhere; `git blame` dates lines 504–565 to `e0abd5e`, 2026-06-09, and the
sentence now says that. *"The difference is the slot-1 row"*: the slot-4 row
differs as well, and is the one a requester with defaults meets.

**教訓** **A claim about a file is a claim about lines, and is checked with
`blame`, not with the list of commits that touched the file.** Day 24's lesson
held again: the numbers were right and the sentences around them were not.

---

### Smaller things, each checked

- **#545 and #546 as they landed**: `ad6095f` and `ce3b513`, with trees,
  patch-ids and messages identical to `afa4bb1` and `0dd5f75`, committed by
  Jiewen Yao; #546 with one approval and no text, #545 with no review.
- **Both shapes of candidate 3 are five days old, in one commit**: `8674afe`
  chained the requester's own reads and gave the responder's reads of the
  Requester's chains one shared `res`. #17, whose requester half `c0f2e43`
  says it fixes, is still open.
- **`docs/limitations.md` would have kept "most of the twenty-one candidates
  were not sent"**: eleven have gone as changes. Found by counting the table
  before writing the status lines; it now says ten were not. My first draft of
  that file's last bullet also said #546 landed on `376869f`; it landed on
  #545's commit.
- **The issue and the pull request** were opened by the author on pages
  pre-filled from the reviewed files, each URL decoded and compared with them
  before it was opened, and both read back byte-identical. The push to the fork
  was run here at the author's instruction: he sent the command.
- **The weekly CI run** at 09:53 UTC on `988c42b`: five of five jobs green, and
  the `upstream` job's unit-test step, which had never passed before `0451fac`,
  passed for the first time.
- **94773** re-read: unchanged since 2026-09-23.
- **#548's checks**: DCO success and 45 of 45 check runs, all eighteen VS
  builds among them, the last at 13:13:12 UTC; `mergeable_state` clean. My
  watcher for them could not read its own file for the hour it ran — a Git
  Bash path inside inline Python, which Windows Python cannot open — so it
  waited out its timeout; the figures are from the read at its end, 13:52 UTC.
- **A clean clone at `928a505`**, the record's commit, before this entry:
  `verify_repo.sh`, `rats/appraise.py matrix --check` and `make -C c-drills`
  all exit 0, and the libspdm pin matches for all three flavours.

### Decisions

- **The author's**: that the next two be chosen, and the choice delegated; the
  sign-off; that the push be run for him; both submissions.
- **Mine, delegated**: 2 as a pull request and 3 as an issue; for 3, a
  question between two behaviours rather than a patch, because #532's reporter
  had offered the change; ③, 13 and 16 held.

### Not done, and the reason for each

- **Review of #548 and an answer to #547**: the maintainers'. If #547 is
  answered and #532's reporter does not take the change, whether it goes from
  here is the author's call.
- **Candidates ③, 13 and 16**: a question, a conversation, a Debug build.
- **94773**: the author's decision, due today and not yet taken.
- **The one-page summary**: still the 2026-09-29 snapshot.
- **Recording the demo, printing the page, saying it aloud, `c-drills`, Day
  17's `TODO(me)`**: the author's. Week 13 stays open.

## 2026-10-20 · Day 26 · a reproduction without removing anything

One sitting, from 15:36 here. #548 had merged overnight, ten of ten, and #547
had five new comments, the last the maintainer's: *"I do not mind to fix. Feel
free to submit patch if you want"*, and a question — with the emulator's own
keys the slot-4 file is always there, so how is this reproduced without
removing it? The author asked what the issue needed and for the candidate best
sent now, and delegated the choice. Candidate 3 went as option 2, #550, after
48 runs against `main` at `f7fa183`; the author signed, opened it, and
answered the question in #547. Four findings are worth the five parts. The
first is the sentence of mine that got out.

---

### 1. ★ A sentence that got out, and why the audit missed it

**現象** #550's body said the requester built for a one-slot TPM responder
stops "reading the responder's roots for slots 1 and 4". Seven minutes after
the pull request was opened, reading `spdm_requester_spdm.c` for row 22 showed
reads of the roots of slots 0 and 1, and none of slot 4.

**假設** (1) a second read of slot 4's root elsewhere; (2) the numbers came
from a different log than the claim is about.

**先驗哪個、為什麼** Both in one step, since each was cheap: the requester's
own log of that run is one `grep`, and the lines that read the roots are
sixty-four. The log decides between them; the code says what the sentence
should have said.

**根因** (2). The requester's log has *"unsupported slot_id 1"* and stops. The
lines *"unsupported slot_id 1"* and *"unsupported slot_id 4"* are in the
**responder's** log of the same run — its own chain reads, which this change is
about. Four other sentences of the drafts had been caught before signing, each
by setting it beside the runs: they claimed more than had been run. This one
named no case; it stated a mechanism, and a mechanism is checked against code,
which the audit did not open. The author corrected the body on GitHub at
09:29 and 09:34 UTC; the sentence now ends *"reading the responder's roots
for slot 1."*, read back after each edit.

**教訓** ★ **A "because" is a claim with its own source, and the source of a
mechanism is the code, not the nearest log line that mentions the same
numbers.** Checking each sentence against the runs catches over-counting; it
cannot catch a cause attributed to the wrong process, because the numbers are
right.

---

### 2. ★ A reproduction without removing anything

**現象** `jyao1` asked how #547 is reproduced without removing a file. Every
sample-key directory the emulator reads chains from ships all three, so with
the emulator's own keys it is not.

**假設** (1) it cannot be, inside spdm-emu: the case lives outside, on #532's
single-identity board; (2) a configuration the project itself supports has
fewer chains than the emulator reads; (3) a chain that does not verify — but
that is still changing a file.

**先驗哪個、為什麼** (2), because it is the only one that answers the question
as asked, and the TPM library's `CMakeLists.txt` says what it accepts:
responder slot IDs *"must include slot 0"*, and nothing more.

**根因** (2). `DEVICE=tpm` with `LIBSPDM_TPM_RESPONDER_SLOT_IDS=0`, one handle
and one NV index, nothing removed: on `main` no slot is provisioned and the
requester exits 1; with the change, slot 0 is, and it exits 0. Two caveats came
with it and are in the record: the requester built with that setting stops
first — candidate 22 — so the runs used the default TPM build's requester; and
the TPM reader returns false for an unconfigured slot without writing `*data`,
which is why the change assigns each slot's chain only on its own read's
success.

**教訓** ★ **When a maintainer asks how a defect appears without the step that
looks artificial, look first for a configuration the project supports in which
that step is unnecessary.** A use case outside the project asks to be
believed; a configuration inside it can be run.

---

### 3. A hypothesis refuted by a log before it was written down

**現象** The TPM reader's early return, read with the shared `res`, implied
that upstream's own TPM job provisions no slot today.

**假設** (1) it does provision none, and the job passes because nobody checks
the requester's exit status; (2) the job's configuration covers all three
slots.

**先驗哪個、為什麼** The job log of `f7fa183`'s run: one `gh api` GET, and it
decides between them before the claim reached a draft.

**根因** (2). *"Responder configured slots: 0;1;4"*, and `DIGESTS` with
`0x13`: the default configuration gives all three slots one key and one chain.
What survived is narrower — a one-slot configuration — and became finding 2.

**教訓** **Code says what can happen; the log says what does. Read the log of
the run before describing the run from the code.**

---

### 4. A control build that was too fast

**現象** After a libspdm and an OpenSSL bump, the control build of `f7fa183`
finished in 21 seconds.

**假設** (1) make missed the submodule change; (2) some of it was rebuilt and
some was not; (3) both bumps were small.

**先驗哪個、為什麼** Count it: the `.c` files that changed between `1d98f73`
and `6cb52f2` against the objects in the build log, then `ldd` and the
OpenSSL objects' dates.

**根因** (2). Every changed libspdm file was recompiled. OpenSSL is built by an
`ExternalProject`, which did not rebuild: the binaries load `libcrypto.so.3`
from the build tree, built on 2026-10-13 from the earlier pointer. Both sides
of the A/B load the same library, so the comparison stands, and the record
says what was linked. The scratch `BUILT_FROM` written by my build script had
recorded the submodule's checkout, `45e844f`, as if it were what the binaries
ran; the new TPM build directory did build `45e844f`.

**教訓** **A build that is too fast is a measurement: count what it rebuilt
against what changed. And a provenance note written from the source tree says
what was checked out, not what was linked.**

---

### Smaller things, each checked

- **#548 as it landed**: `f7fa183` on `897f13e`, with the patch-id
  (`7d805a68395d`) and the message of `aecb922`; no review. #549, by
  `steven-bellock`, had moved libspdm to `6cb52f2` the evening before.
- **#547's thread**, recorded in full in `docs/upstream/README.md`: #532's
  reporter and a second user chose option 2; the maintainer doubted the use
  case, then invited a patch. The author's answer went as two comments, at
  09:07 and 09:08 UTC, together byte-identical to the reviewed text.
- **The push to the fork** was run here: the author's request had said to
  push it, and he signed first. The pull request was his click, on a page
  pre-filled from the reviewed files, read back byte-identical.
- **Four sentences of the drafts claimed more than had been run**, found
  before signing: the `--ver 1.2` and post-quantum results, run with the chain
  removed, stated for "removed or altered"; "slot 1 removed or altered", run
  removed only; "a line for each slot not provisioned", which slot 4
  contradicts in a connection that is not multi-key; and a universal "between
  any two runs" from four runs. The fifth, finding 1, was of another kind.
- **The checks of #550**: DCO success and 44 of 45 check runs, the last at
  09:28:37 UTC. The failure, which the author saw first, is `actions/checkout`
  in one Windows job failing to reach github.com for a submodule four levels
  down (`libspdm` → OpenSSL → `oqs-provider`), before anything was built — the
  class of 2026-10-15's failure on `main`. The seventeen Windows builds that
  got past checkout passed, as did the TPM job and the seven format checks.
- **Packages installed in WSL for the TPM build**, those upstream's
  `build_CI_TPM.yml` installs: `swtpm` 0.7.3, `tpm2-tools` 5.6,
  `tpm2-openssl` 1.2.0, `libtss2-dev` 4.0.1. Each TPM run started its own
  `swtpm` with upstream's `script/setup-tpm.sh`, which leaves the simulator
  running and its state in `/tmp`; both were removed after every run.
- **The 42 sample runs took fifty minutes**, one after another, because the
  emulator's port is fixed; running them in separate network namespaces was
  refused by this session's permission classifier, and was not worked around.
- **`PCI_DOE` prints a different `[PSK]` value on every run**, `main`'s own
  responder included: the only difference between the logs of `main` and the
  change on the workflows' commands.
- **94773** read at 09:11 UTC: unchanged since 2026-09-23 17:10 UTC.

### Decisions

- **The author's**: that a candidate be chosen and sent, the choice delegated;
  the sign-off; the pull request; the answer in #547 and its two comments; the
  correction of the body.
- **Mine, delegated**: candidate 3 as option 2 now, rather than first asking
  #532's reporter again — the maintainer had invited the patch, and the
  reporter had answered without taking it; the TPM configuration as the answer
  to the maintainer's question; the Requester's chains left alone, because
  there `res` also decides mutual authentication; 22 held until #550 has an
  answer.

### Not done, and the reason for each

- **Review of #550, and the maintainer's answer in #547**: theirs.
- **Re-running a check that failed before it built**: the maintainers'; the
  author's permission on the repository is read-only.
- **Candidate 22, and ③, 13 and 16**: after #550; a question; a conversation;
  a Debug build.
- **94773**: the author's.
- **The one-page summary**: still the 2026-09-29 snapshot.
- **Recording the demo, printing the page, saying it aloud, `c-drills`, Day
  17's `TODO(me)`**: the author's. Week 13 stays open.

## 2026-10-20 · Day 26, evening · the warning our own table had shown

A second sitting, from 18:15 here. An hour after #550 was opened, `annamdi`,
#532's reporter, requested a change: read slot 4's chain, and report it, only
in a multi-key connection. It was right. The revision was measured in 84
runs, the author signed it and the push to the fork was run here on his word,
and the body and two replies were his. One finding is worth the five parts.

---

### 1. ★ A false alarm we had measured, and a sentence fixed instead of the code

**現象** `annamdi` asked why slot 4's chain is read when `multi_key_conn_rsp`
is false. `8c43299` read it in every connection, and when the read failed it
printed `Slot 4: certificate chain not loaded, not provisioned` — with
`--ver 1.2` too, where slot 4 can never be provisioned.

**假設** (1) a preference, not a defect: the line is true either way, since
the chain did not load and the slot is not provisioned; (2) a false alarm
that this project's runs had already shown and nobody read as one; (3)
skipping the read could change what is provisioned somewhere.

**先驗哪個、為什麼** (2) and (3) together, since both are in our own data and
in one function: `t1`'s rows with `--ver 1.2`, and every use of `data4` and
`res4` in the callback. (1) is answered by (2): a warning that fires where
nothing could have been done is not true in the way a warning has to be.

**根因** (2). `t1`'s B1 and B6, `--ver 1.2` with slot 4's chain removed (in
B6 slot 1's too), printed the slot-4 line, and the record read them as the
change working. In
the audit before sending, a draft sentence, "a line for each slot not
provisioned", was corrected because slot 4 in a connection without multi-key
is not provisioned and prints nothing: the sentence was made to fit the code,
and the code was not asked whether it should read a chain it cannot use. The
author's answer in #547 had named both halves of the cause: slot 4's chain is
read in every connection although slot 4 is provisioned only in a multi-key
one, *and* that read decides for slots 0 and 1. `8c43299` fixed only the
second. Not (3): `data4` is used again only by the Requester's reads further
down, which assign it afresh, and the runs agree — the first version and the
revision differ only where the read was skipped, by the warning and by the
reader's own `Unable to open file`.

**教訓** ★ **When a sentence has to be corrected because the code contradicts
it, ask the code first; the correction may belong there. And when the cause
has been written down in two halves, check the change against each half.** A
warning that fires where nothing could have been provisioned trains its
reader to ignore it, and the reviewer whose deployment it was saw that on one
reading.

---

### Smaller things, each checked

- **The amend was refused.** This session's permission classifier refused
  `git commit --amend` of the signed, pushed `8c43299`, and it was not worked
  around. The revision went as a new commit on a new branch from `main`, and
  the author's one command applied the reviewed message and the sign-off.
- **`multi_key_data_size` was kept on purpose.** `jyao1`'s `ea77f25`
  introduced it so that the multi-key query would not overwrite `data_size`,
  slot 0's chain size. Before the reads, `data_size` would have been safe; a
  reviewer should not have to work out the order to see that.
- **A connection without multi-key at 1.4**: `--other_param OPAQUE_FMT_1` on
  the requester leaves `MULTI_KEY_CONN` out of `NEGOTIATE_ALGORITHMS`
  (`libspdm_rsp_algorithms.c` 1080–1101): `DIGESTS` `0x03`/`0x03`, and the
  message sequence of the default run.
- **The 78 sample runs took 95 minutes**, one after another, for the fixed
  port.
- **The replies went on the pull request, not in the two threads.** They read
  in order after the force-push; posting them again in the threads would have
  notified the reviewer twice more.
- **The checks of `dcf2cc4`**: DCO success and 45 of 45 check runs, the last
  at 12:46:33 UTC, `mergeable_state` clean; the Windows job whose checkout
  failed on `8c43299` got past it and passed.

### Decisions

- **The author's**: the sign-off; the instruction to push; the body; the
  replies and their wording.
- **Mine, delegated**: the review accepted in full rather than the line
  defended as true; one revised commit, force-pushed with a lease on
  `8c43299`, rather than a correction on top, since `main` takes each commit
  of a rebase merge; the query moved rather than repeated; the Requester's
  chains still left alone.

### Not done, and the reason for each

- **`annamdi`'s answer and the maintainers' review**: theirs.
- **Candidate 22, and ③, 13 and 16**: as this morning.
- **94773, the one-page summary, the demo, `c-drills`, Day 17's
  `TODO(me)`**: as this morning; the author's. Week 13 stays open.

## 2026-10-26 · Day 27 · a call the files had already made

Six days after #550 was revised. The first read of the day found it approved
twice on the evening of the 20th — by `annamdi` and by `giovanni-cf`, the two
users whose deployments #547 is about — and waiting on the maintainers since;
`main` has not moved. The author asked for the one candidate best sent now,
as a change or a question, and delegated the choice. Candidate ③, the CoRIM
tool's JSON that its own `json_to_cbor` cannot read, was measured at `f7fa183`
and prepared as a change, `baedf75`, unsigned; the sign-off, the push and the
pull request are his. Two findings are worth the five parts.

---

### 1. ★ A "maintainer's call" that three commands settled

**現象** Row ③ had been held since 2026-10-12 with one reason, repeated on
10-17, 10-19 and 10-20: *which JSON form is canonical is the maintainer's
call; a question first.* Today it went as a change, not a question.

**假設** (1) the two forms — the bare map `json_to_cbor` reads and the
wrapped one `cbor_to_json` writes — are two candidates, and only the
maintainer can pick; (2) the shipped files have picked already, because
something downstream reads one of the forms, so the other side has to move;
(3) the difference between the forms is more than the two outer keys, so a
question is needed to scope the fix before anything is written.

**先驗哪個、為什麼** (3) first: it is one experiment — strip the two keys
from `cbor_to_json`'s output, encode, compare bytes — and its answer decides
whether (1) and (2) are even about a small thing. Then (2), by reading what
consumes `cbor_to_json`'s output: the readme's flow and the sample policy.

**根因** (3) is false: with the two keys removed the encoder gives back the
sample's 996 bytes exactly, so the wrapper is the whole difference. (2) is
true: the readme's verification flow writes the wrapped file for the policy,
and `SpdmSamplePolicy.rego` reads the reference through
`corim.unsigned_corim_map`, so that form is fixed by every policy written
against it, and `json_to_cbor` is the only side free to change. (1) was
never tested: for six weeks the row carried a judgement about the decision
space that no run had been asked about, and the run that collapsed it took
three commands and a `grep`.

**教訓** ★ **"The maintainer's call" names a hypothesis about the space of
answers, and the space can be measured like anything else. Before deferring
a candidate as a question, run the cheapest experiment that could make the
question disappear.** The sequencing rule of 2026-09-30 — not everything at
once — is about a reviewer's attention; it says nothing about whether a row
is a question or a change, and it had been letting a content judgement go
unexamined under cover of a scheduling one.

---

### 2. The file that did not match its own listing

**現象** The script that applies the change asserted that `GenCbor`'s first
three lines occur once in `CoRimTool.py`, and found them zero times — in a
file whose listing, read earlier through `sed -n`, showed exactly those
lines.

**假設** (1) the worktree held a different revision than the listing; (2)
the file's bytes differ from what the terminal shows, by line ending; (3)
the script's own string had a typo.

**先驗哪個、為什麼** (2), because it is one `awk` over the file and the
other two would each have needed a diff; and because the repository already
has a rule about line endings, in the other direction.

**根因** (2). `CoRimTool.py` and `readme.md` are CRLF upstream, every line —
the terminal drops the CR when it prints — and the anchor ended in LF. The
script now reads each file's own ending, asserts the file does not mix them,
and writes with the same; the committed blobs carry a CR on every line, as
the originals do.

**教訓** **A listing is a rendering.** The project's rule that no tool may
normalise a capture was written for evidence; the same rule holds for code
someone else owns, where the cost is a 392-line diff of nothing that a
reviewer would be right to refuse. Match bytes, not what the screen shows.

---

### Smaller things, each checked

- **The approvals had sat unread for six days.** The 20th's record ends
  with "`annamdi`'s answer, then the maintainers'"; the answer came that
  afternoon, after the record was committed. Nothing reads upstream between
  sessions, so the read is the first act of a session, and today it was.
- **The refusal line for a signed file.** `cbor_to_json` reads the signed
  `.corim` too, as the readme says, and `json_to_cbor` cannot encode that in
  any form — signing is `sign`'s job — so the change answers it with a line
  in the file's own style rather than a `KeyError` one key deeper.
- **`py_compile`'s `__pycache__`** was reported by `check_upstream_commit.sh`
  as uncommitted changes. It was, and the checker was right to say so.
- **The duplicate search**, five queries, finds only this project's own
  merged pull requests; #542's body had already named this as what it did
  not fix.

### Decisions

- **The author's**: that one candidate be chosen and sent, the choice
  delegated; the sign-off, the push and the pull request, still to come.
- **Mine, delegated**: ③ as a change rather than the question the record
  had planned, for the measured reason above; the fix in `json_to_cbor`
  rather than `cbor_to_json`; a line for the signed case; one readme
  sentence; and 22 held until #550 has the maintainers' answer, since
  `c0f2e43` made the requester's stop deliberate.

### Not done, and the reason for each

- **The sign-off, the push and the pull request for ③**: the author's;
  everything up to them is one command away.
- **#550's merge**: the maintainers'.
- **Candidates 22, 13 and 16**: after #550, as a question; a conversation; a
  Debug build.
- **94773, the one-page summary, the demo, `c-drills`, Day 17's
  `TODO(me)`**: not read or touched today; the author's. Week 13 stays open.

## 2026-10-26 · Day 27, afternoon · sent as #551, and a link nobody wrote

Candidate ③ went as #551 at 05:28 UTC, from the author's keystrokes: the
sign-off, the first push on his word, the page, and the second push by his
own hand. Before he opened the page he read its preview and caught something
the audit of the text had not. One finding is worth the five parts.

---

### 1. ★ A link nobody wrote

**現象** On the pre-filled page's preview, `#6.500` and `#6.501` rendered
with `#6` as a link, to a 2021 issue of `jyao1`'s about a memory leak, and
`.500` as text. The author asked whether that was right.

**假設** (1) GitHub links `#` followed by digits wherever it renders
Markdown, so the readme's own `#6.552(svn)` is linked too and the notation
has to go everywhere; (2) it links them in issues, pull requests and commit
messages only, and leaves rendered files alone, so the fix is confined to
the two texts; (3) a code span or a backslash in the body is enough, and
the commit message can stay as it is.

**先驗哪個、為什麼** (2) against (1) first, because it decides how much has
to change and costs one request: the readme as GitHub serves it, as HTML.
Then (3) by reasoning rather than a run: a commit message is plain text to
GitHub, so nothing in it can be escaped, and the reference an unmerged
commit makes becomes a line on the issue on the day the commit reaches the
repository.

**根因** (2). The served HTML of the readme has `#6.552(svn)` as text, with
no anchor, and the body's `(tag 500)` renders as text. The commit message
cannot be protected, so both texts say `tag 500` and `tag 501` now, one line
each, and the code comment and the readme sentence keep CDDL's notation,
which is the file's own. The message changed, so the commit did: `2ee099d`
for `5698f6e`, the same tree, signed again by the author.

**教訓** ★ **Text that someone else's renderer will show has to be read in
that renderer, not in the editor.** Every audit of these texts has been of
bytes against files, and the file was right; the preview was the first
reading of the rendering, and the author did it. `0001` §6 gains the line.

---

### Smaller things, each checked

- **The replacement push was refused here**, by the permission classifier,
  as the amend was on 2026-10-20; the author ran the prepared script, which
  checked the same five things before pushing. He had opened the pull
  request first, so for twenty-three minutes #551's head was the first
  signed commit under the new body. The force-push is on the timeline.
- **The rendered readme was measured, not assumed**, through the API's HTML
  rendering, before the sentence about rendered files was written.
- **The freshness read and the duplicate search** were repeated before each
  push: nothing moved, nothing found.
- **The checks on `2ee099d`**: DCO success and 45 of 45 check runs success,
  the last at 06:16:12 UTC; `mergeable_state` clean; no review and no comment
  at 06:16 UTC.

### Decisions

- **The author's**: the sign-off, twice; both pushes, one by his word and
  one by his hand; the pull request; and the catch.
- **Mine, delegated**: `tag 500` in prose rather than an escaped `#6.500`;
  the code comment and the readme sentence left in the file's notation.

### Not done, and the reason for each

- **#551's review, and #550's merge**: the maintainers'.
- **Candidates 22, 13 and 16, 94773, the one-page summary, the demo,
  `c-drills`, Day 17's `TODO(me)`**: as this morning.

## 2026-10-30 · Day 28 · #550 for its maintainer, and the answer's own runs

From 19:10 here on 2026-10-29 into the 30th. #551 had been merged three days
earlier, and `jyao1` had commented on #550 seven minutes after: slot 0 is a
must-have when `CERT_CAP` is set, and the other slots are acceptable if the
sample library's data agree. The first became #550's third version; the
second, measured, became a question back, with two ways forward; and the
measuring found candidate 23, asked as #552. The author's keystrokes sent all
of it — the sign-off, the push, the body, the issue and the reply — and each
was read back byte for byte. Two findings are worth the five parts.

---

### 1. ★ The answer's own runs

**現象** To answer whether "any data in sample library is consistent with
slot 1 and slot 4 … E.g. KeyPair ID", twelve runs used RSA-2048 on both
sides, so that KeyPairID 1, the one the requester asks about, would be the
key pair the connection uses. Eleven of them reported the two fields the
question was about, `DIGESTS` and `KEY_PAIR_INFO`, and exited 0; the twelfth,
`main` with slot 4's chain removed, stopped at `GET_DIGESTS`, which is #547.
None of the twelve opened a session: the eleven printed
`ERROR: libspdm_start_session - 8001000a`.

**假設** (1) The change does it: a slot left empty breaks the session, so
#550 has a defect the comment did not ask about. (2) RSA-2048 is broken in
this build or in libspdm, whatever the flow does. (3) Something the default
flow does between reading `KEY_PAIR_INFO` and `KEY_EXCHANGE` changes the key
pair the session needs.

**先驗哪個、為什麼** (1) first, because it is the one that would make the
reply wrong and the change unsendable, and because the runs to test it
already existed: the twelve included `main` with nothing removed, and it
opened no session either — so not (1). Then (3) against (2) with one control
rather than a debugger. RSA-3072, ECDSA P-256 and the default P-384 open
their sessions in the same flow, so (2) would have to be specific to one key
size; and KeyPairID 1, RSA-2048's primary key pair, is the one key pair the
flow's `SET_KEY_PAIR_INFO` step touches. If (3), leaving that step out of
`--exe_conn` and `--exe_session` gives RSA-3072's sequence exactly.

**根因** (3). It did: 2,256 messages, RSA-3072's sequence with the same
options. `do_set_key_pair_info_via_spdm()` sets KeyPairID 1's association to
none and then erases it, hard-coded since 2024; the responder does what it
is asked — DSP0274 lets `SET_KEY_PAIR_INFO` remove an association — clears
slots 0 and 1's key usage, and refuses `KEY_EXCHANGE` on slot 0. The values
the reply quotes were read before that step — the code calls GET before SET,
and `0x03` is the value before the change — so they stand. Recorded as row
23, asked as #552, and one sentence in the reply points at it.

**教訓** ★ **A run chosen to make one field unambiguous has to be read whole
before the field is quoted.** Choosing RSA-2048 made `KEY_PAIR_INFO` speak
about the key pair in use, and the same choice is what lined a hard-coded
constant up with the key pair in use. The fields were right; the run around
them was broken, and the first thing anyone reproducing the reply would have
seen is the failure, not the fields. Exit 0 said nothing either way.

### 2. A reviewer's question is a pointer to the reviewer's own work

**現象** `jyao1`'s second comment asked whether the sample library's data
are consistent with slots 1 and 4 when they are not there, "E.g. KeyPair
ID". The sample library is not part of #550, and the comment named no
function.

**假設** (1) He suspects #550 itself reports a wrong KeyPairID for a slot it
leaves empty. (2) He is applying DSP0274's multi-key rule — a slot with an
associated key pair belongs in `ProvisionedSlotMask` — and asks whether the
emulator breaks it. (3) He is pointing at an inconsistency he already knows
of, in his own code.

**先驗哪個、為什麼** (3) first, by searching libspdm's issues and pull
requests for the comment's terms: it costs a query, and if it is true it
changes the terms the answer has to be written in. Then (1) against (2) by
measuring on `main` as well as on the change, because a question about
consistency answered only for the change answers about the wrong thing.

**根因** (3) and (2) together. libspdm #3638 is his, open since June: in the
device sample, `assoc_cert_slot_mask` is not consistent with the slots'
certificates. His #3650 set the table that associates each primary key pair
with slots 0 and 1 and each secondary with slot 4. That table does not
follow which chains load, and libspdm's `DIGESTS` cannot report a slot that
has a key pair and no chain (#2493), so the two disagree for any slot left
empty — on `main` as with the change. Not (1).

**教訓** **Before measuring an answer to a reviewer's question, search the
reviewer's own history for it.** The question was his #3638 again, from the
emulator's side, and the reply could say so in his terms — #3650's table,
#2493's state — and offer the two ways his own constraints leave, instead of
a fix that would have been one more design he had not chosen.

---

### Smaller things, each checked

- **A status that was not a verdict.** The first wording of v3's slot-0
  `Tested:` line said the requester exits 1. Measured: status 141, `SIGPIPE`,
  raised while it sends its shutdown to the socket the responder closed; the
  failure itself is `libspdm_init_connection`'s, `0x80040001`. The line says
  that now.
- **The first TPM runs measured the machine.** Without the three variables
  `build_CI_TPM.yml` sets, every case on both builds failed after six
  messages, looking for `/dev/tpm0`. Kept apart and not used; the runs with
  the variables set are the ones quoted.
- **`exit()` was new to the file**: declared for every toolchain the CI
  builds, through `spdm_emu.h`'s unconditional `stdlib.h`, checked before the
  push.
- **The order of the sends changed**: the issue before the reply, since the
  reply needed its number, and the reply after the 45 checks, since its first
  words are "done in the update".
- **The approvals stand** after the force-push, on `dcf2cc4`.
- **Every send was read back**: the commit (tree `2a9704b`, one sign-off),
  the branch, the body (3,820 bytes), #552 (2,553 bytes) and the reply
  (2,253 bytes), each byte-identical to the reviewed file; DCO and 45 of 45
  check runs success.

### Decisions

- **The author's**: the sign-off, the push, the body, the issue and the
  reply — five keystrokes; and delegating the fork in the second comment.
- **Mine, delegated**: #550 changed for the first comment only; the second
  answered with measurements and two ways, recommending the first; 23 sent
  now, as a question; 22 held; the issue before the reply, and the reply
  after the checks; one sentence added to the reviewed reply.

### Not done, and the reason for each

- **#550's fourth version**: `jyao1`'s choice between the two ways.
- **#552's change**: the maintainers' answer first.
- **Candidate 22**: after #550's answer.
- **Candidates 13 and 16, 94773, the one-page summary, the demo,
  `c-drills`, Day 17's `TODO(me)`**: as before.

## 2026-11-02 · Day 29 · the right size, by the wrong key

From 04:19 here. The author asked whether #550's third version and #552 had
been answered, and whether another candidate should go now. Neither had
been — one working day, on the maintainer's calendar — and nothing went. The
two record commits of 2026-10-30 were pushed on his word. The wait went to
candidate 16, which in seven weeks had never had a cause, and now has one.
Two findings are worth the five parts.

---

### 1. ★ A signature of the right size, made with the wrong key

**現象** Re-run at `9cc8b46`, SLH-DSA-SHA2-128s still fails both signed
operations with `80020001`, while `DIGEST,CERT` completes and ML-DSA passes —
as on 2026-09-14, when the responder's signature had measured exactly 7,856
bytes and the requester had verified a chain whose every signature is
SLH-DSA. § ⑯ had concluded "not signing", and that what was left was the
requester's verification.

**假設** (1) Chunking: SLH-DSA's signed responses are chunked, and the
transcript or the signature comes out of reassembly different. (2) The
sample's files: the responder's private key does not pair with the leaf it
sends. (3) libspdm's SLH-DSA signing and verification disagree — on the
context string, on pure or pre-hash, or on the bytes signed.

**先驗哪個、為什麼** (1) first, because the old control could not have
tested it — ML-DSA-44's `CHALLENGE_AUTH` is 2,562 bytes and never chunked —
and one run with ML-DSA-87, whose signed responses are chunked, does: it
passed. Then (2), because it needs no build, only a byte comparison over
fifteen directories: every pair matched, and I called (2) rejected. Then the
twelve parameter sets, to tell a systematic fault from a wrong mapping: every
reachable one failed. Then (3) by reading, before a Debug build: signing and
verification were mirror images, of each other and of ML-DSA's. The
asymmetry was one level up, in which file the responder reads — and (2)'s
check had verified the files, not that.

**根因** In a connection that is not multi-key the responder signs with
KeyPairID 0, and the sample library reads slot 4's key, `end_responder4.key`,
whenever the KeyPairID equals slot 4's; its key pair table has no SLH-DSA key
pair, so slot 4's is 0 too. Every SLH-DSA signature is made with slot 4's key
and checked against slot 0's certificate, and the requester is right to
refuse it. libspdm #3650's, since 2026-06-11. Shown by intervention: with
`end_responder4.key` holding `end_responder.key`'s bytes and nothing else
changed, every arm it was tried on passes — three parameter sets and both
signed operations at `9cc8b46`, and S1's own run on the build of 2026-09-14.

**教訓** ★ **Check the path the program takes at run time, not only the data
it might take.** The fifteen key pairs were right, and "the keys are wrong"
was declared rejected on that; what was wrong was which of two right keys was
read. Two of § ⑯'s deductions made the same move: a signature of the correct
size was taken for a signature by the correct key, and a control was taken to
cover a path it never ran. **A control rules out only what it shares with the
failing case, and a check of data at rest says nothing about the code that
picks it.** One file changed and everything else held is what decided.

### 2. "No answer" is counted on the other side's calendar

**現象** The author: the change pushed and the issue opened on 2026-10-29
"seem to have had no response". Three days and four hours had passed, and
neither had a comment.

**假設** (1) The question was unwelcome, or missed. (2) The maintainer was
busy elsewhere. (3) Too little of his working time had passed to call it
silence.

**先驗哪個、為什麼** (2) and (3) first: both are read from public data in two
queries — his public activity, and this project's own record of how long its
questions waited — and a reminder sent on (1) costs goodwill if (2) or (3) is
the truth.

**根因** (2) and (3). The reply went at 23:59 on a Thursday in UTC+8, where
his activity falls; one working day followed, in which his public activity
was his own libspdm pull request and one review elsewhere, and then a
weekend. This project's questions have been answered in two hours and in
nine days, and #550's first round took six.

**教訓** **Silence is measured in the other side's working days, against
their own record, before it is called silence** — and the wait is for making
the next candidate ready, not for sending it.

---

### Smaller things, each checked

- **The decoder's limit, again.** `spdm_dump` stops after the first
  `CERTIFICATE` of every post-quantum capture here — "cert_chain is too
  larger", its `LIBSPDM_MAX_CERT_CHAIN_SIZE` — so the first message counts,
  taken from its decode, gave `CHALLENGE_AUTH` 0 for arms that had completed.
  Counted from `pcapstat`'s reassembly instead. Red line 2's short decode,
  hit by the tool that wrote the counts.
- **A quoting fault voided one run.** PowerShell split a double-quoted
  pattern inside the `wsl … bash -lc '…'` string, and the first
  `verify_repo.sh` run's output was lost; it was run again from a script
  file, and every later command went through one.
- **Six of the twelve parameter sets never get past `GET_DIGESTS`**, with
  chains of 90,634 bytes and more: row 24, not investigated.
- **`--slot_count` is gone** (#538), so S1's controlled options lost one for
  the re-run; S1's own command line was kept for the build of 2026-09-14.
- **The requester's twin**: libspdm's line 225 selects the requester's own
  post-quantum key the same way. Read, not measured.
- **The push**: `verify_repo.sh` passed, `19be578..bc0e6ab` went out on the
  author's word, and the push run's four jobs passed; the weekly upstream job
  is skipped on a push by design.

### Decisions

- **The author's**: the push; and delegating what to do while waiting, and
  what to do with 16's cause.
- **Mine, delegated**: no reminder yet and no new send; the wait spent on
  16; its change prepared here next and held until #550's answer.

### Not done, and the reason for each

- **16's change**: prepared next, and held — the same maintainer, and #3650's
  code.
- **Row 24's limit**: to be read before anything is said of it.
- **#550's fourth version, #552's change, candidate 22**: as on 2026-10-30.
- **Candidate 13, 94773, the one-page summary, the demo, `c-drills`, Day 17's
  `TODO(me)`**: as before.

## 2026-11-02 · Day 29, afternoon · fixed in the matrix, half-fixed for a user

From 04:19 UTC. The author asked for 16's change, prepared in libspdm
locally and unsigned, and tested on every SLH-DSA parameter set, on ML-DSA, on
the traditional algorithms, on a multi-key connection and with the requester
signing; then for a second check, from another angle, of whether it needed
sending; then delegated the rest. It is prepared as `8e1a97c`, tree
`20b1b0c`, on libspdm `main` `6de8048`, and not sent. The morning's plan, to
hold it until #550's answer, is changed (Decisions). Three findings are worth
the five parts.

---

### 1. ★ The matrix said fixed; the user's command said half

**現象** Every arm of the A/B matrix moved as predicted, and the change was
ready to describe as a fix. For the second check the author asked for,
upstream's own PQC command was run with SLH-DSA selected and everything else
default. Before the change, the first `CHALLENGE` fails; after it, the run goes
on for 1,978 messages, its second `KEY_EXCHANGE` fails with `80020001` — and
the requester exits 0.

**假設** (1) A fifth site the change missed. (2) The default flow reaches a
case the matrix had held apart: the default is multi-key, and the matrix's own
row "multi-key, SLH-DSA, slot 4: pass, then VERIF_FAIL" is such a case. (3)
Something else in a flow far longer than any arm: candidate 23's
`SET_KEY_PAIR_INFO`, or a timeout.

**先驗哪個、為什麼** (2) first, because the capture on disk answers it with no
new run: the failing `KEY_EXCHANGE` asks for SlotID 4, at message 1,971. Then
the same command without multi-key, which separates (2) from (1) and (3) by
one option: it passes whole, 2,636 messages, `KEY_EXCHANGE` on slots 0 and 1
and the PSK session, no error — on its second attempt, after my harness's 120
seconds cut the first short with exit status 124.

**根因** (2). spdm-emu's default flow is multi-key, and its second session uses
slot 4, where SLH-DSA has KeyPairID 0: the trade the change makes knowingly.
The matrix showed it as one row; the default flow shows it as its last session
failing, behind an exit status of 0.

**教訓** ★ **An isolated variable says whether a change works; only the user's
own command says what a user will meet after it.** Run both before deciding to
send, and write both into the text: the pull request's table had the row, and
still did not say what anyone running the documented command would see.

### 2. ★ "The same on both builds" because neither ran

**現象** The first run of the traditional arms: 24 runs, and 8 more of the
multi-key arms with traditional algorithms, the two builds identical in every
one, every one exit status 1.

**假設** (1) A failure in the traditional path present on both builds, older
than the change. (2) The arms never reached a signature. (3) The runner broke.

**先驗哪個、為什麼** (2) first: the message count and the key files opened are
columns the runner already prints. Six messages, and no key file:
`NEGOTIATE_ALGORITHMS` had been answered with `ERROR(InvalidRequest)` on both
builds.

**根因** My configuration: `--dhe NONE` and `--kem NONE` together, which the
responder refuses at negotiation. With `--dhe SECP_384_R1`, the one option
changed, the arms ran: 11 of 12 pass identically, SM2_P256 fails
identically, and the multi-key ones pass identically.

**教訓** **"No difference" is evidence only where the variable was observed on
both sides.** The exit statuses agreed perfectly and said nothing; the
key-file column, empty in all 32, said that nothing had been compared.
2026-10-04's finding again, from the other direction: there, nothing changed
and the library had to be shown to have noticed; here, nothing changed because
nothing ran.

### 3. An exit status set by the wrong call

**現象** After the change, the default multi-key run logs `ERROR:
libspdm_start_session - 80020001` for its second session and exits 0. The
mutual-authentication arms, failing the same way in a shorter flow, had exited
1.

**假設** (1) The requester treats its second session as optional. (2)
Something overwrites the flag `main` returns. (3) The runner reports a status
other than the requester's.

**先驗哪個、為什麼** (3) by reading `harness/lib/handshake.sh`: `hs_run` returns
the requester's own status. Then the requester, by reading: `main` returns
`!result`, line 147 sets `result` false and line 294 true, and line 204 assigns
it the result of the platform call for the encapsulated `GET_ENDPOINT_INFO` —
(2). Then an intervention instead of more reading: the same failing run with
`EP_INFO` left out of the default `--exe_conn`.

**根因** (2): exit status 1 without `EP_INFO`, 0 with it. `8e33385`, 2025-06-06,
reused the routine's `result` for that call, so after it every `goto done`
returns success. Candidate 25.

**教訓** **When one failure gives two exit statuses in two flows, the difference
between the flows is the instrument**: take one step out and see whether the
status follows. Red line 2, in the program under test as much as in this
project's harness.

---

### Smaller things, each checked

- **The bytes main has.** The four files the key selection involves are the
  same blobs at `6cb52f2`, which spdm-emu builds, and at libspdm `main`; the
  sample library differs only in `psk.c`.
- **The variable, observed.** strace shows which private key file each side
  opens; this morning that had been inferred from an intervention.
- **The judges, mutated.** The capture reader refused three wrong expectations,
  and uncrustify refused a copy with one continuation line indented two columns
  less.
- **ASCII.** libspdm's CI rejects a commit message with a non-ASCII byte; my
  drafts use dashes that are not ASCII. All three texts are ASCII, counted by
  bytes.
- **Sentences, before anything left.** "11 traditional algorithms, both roles"
  (the requester side had two), "so GET_DIGESTS gets ERROR" (a cause read, not
  measured, written as one), "the same four files", "both sessions" (three),
  "the same two lines" as #3668's (two of four), "SHAKE-128f the same" (with
  multi-key only). The 72-column check stopped one amend.
- **Row 24's cause, read.** `libspdm_verify_cert_chain_data()` refuses chain
  data over `0xFFFF - (4 + LIBSPDM_MAX_HASH_SIZE)` bytes; not instrumented.
- **The quoting fault, again.** A `wsl -- bash -c` line lost its `$x`; done
  again from a script file.

### Decisions

- **The author's**: the four predictions answered with "explain them", and the
  explanations into `study/` (Q39–Q43); the second check; and "decide the
  rest".
- **Mine, delegated**: the guard, not the table; both texts to carry the
  default flow's result; the send on the author's keystrokes, not on #550's
  answer — a change from the morning, because neither of #550's two ways touches
  this, it goes to another repository with a second code owner, and it is a
  change, not a question; this record now, before the send; 24 and 25
  recorded, not sent.

### Not done, and the reason for each

- **Sending 16's change**: the fork, the sign-off, the push and the pull
  request are the author's.
- **SLH-DSA key pairs in `key_pair.c`**: the maintainer's call; offered in the
  text.
- **Changes for 24 and 25**: after 16, and 25 after #550.
- **#550's fourth version, #552's change, candidate 22, candidate 13, 94773,
  the one-page summary, the demo, `c-drills`, Day 17's `TODO(me)`**: as before.

## 2026-11-02 · Day 29, late afternoon · sent to libspdm, and a check that could pass without running

Candidate 16's change went to libspdm as #4268 at 08:43 UTC, from the
author's keystrokes: the fork, the sign-off, the word for the push, and the
pull request. It is this project's first change to libspdm. Before the push,
the freshness check failed for reasons of its own. One finding is worth the
five parts.

---

### 1. ★ A check whose verdict did not read its searches

**現象** The freshness run before the push, at 07:16 UTC, said NOT FRESH.
It named three open pull requests, #4258, #3671 and #3629, as new and
touching the change's files; and each of its four searches of the last 24
hours, for `SLH-DSA`, `KeyPairID`, `key_pair_id` and `end_responder4`,
printed `accepts 1 arg(s), received 4` where a count belonged.

**假設** (1) The three edit what the change depends on, and the push waits
until they are read. (2) The filter takes in more than the change depends
on. (3) The searches never ran, and nothing in the script notices.

**先驗哪個、為什麼** (1) against (2) first: it decides whether anything is
sent, and the answer was already in the output, the files each pull request
touches. Then (3), because a search that did not run looks, in a summary,
like a search that found nothing.

**根因** (2) and (3). In the sample library the three touch only
`set_cert.c`, the `SET_CERTIFICATE` writer, and none of the four functions
it defines is named in the five files the change depends on — the two
readers, `key_pair.c`, `sign.c` and the header. The filter had been the
whole directory; it now names the five, and only #3668 and #3637 match, as
that afternoon. The searches handed jq's `--arg` to `gh api --jq`, which took
it as its expression and the next three words as arguments, printed its
error, and the loop went on. And the verdict never read their status: with
the filter right and the searches still broken, the script would have printed
FRESH having searched nothing. The query is now built in the string; re-run
at 07:18 and 07:26 UTC, 0 for each, and FRESH.

**教訓** ★ **A check guards a send only if its own failure can change the
verdict, and it has been run on a known answer before it guards anything.**
The read-back was tested on #551 both ways before it was used; the freshness
script's first real run was its test, and two of its steps could print an
error and still count as a pass. `0001` §6 gains the line.

---

### Smaller things, each checked

- **The read-back's own first test** ran with #551's title file missing — it
  was in another session's folder — and went on to ask GitHub for the checks
  of an empty SHA, HTTP 422. It now stops on a missing file; then it read
  #551 as identical against its own files, and as three differences against
  libspdm's texts and a wrong SHA.
- **libspdm `main` moved at 05:48 UTC**, to `0df82c8`: Steven Bellock's *Make
  Basic Constraints optional in the leaf certificate*, in
  `libspdm_crypt_cert.c`, its unit test and the changelog — none of the five
  files, and not row 24's lines. The pull request stays on `6de8048`, where it
  was tested; its checks run it merged onto `0df82c8`, a combination no build
  here has run.
- **The signed commit, as GitHub stores it**: tree `20b1b0c`, parent
  `6de8048`, and the reviewed message with one line added, the sign-off, in
  ASCII. This project's `check_upstream_commit.sh`, written for spdm-emu,
  flags the 66-character subject, the two unwrapped `Fixes:` lines and a
  `CONTRIBUTING.md` that is not spdm-emu's, as expected; libspdm's own
  commit-message encoding check passed on it.
- **The pull request as opened**: title and body byte-identical to the
  reviewed files, the body 3,799 bytes; one commit, two files, +20 −8;
  `jyao1` and `steven-bellock` requested by CODEOWNERS.
- **The checks on `d8c077c`**: 56 of 56 success — DCO at 08:44:01 UTC, and
  55 in four workflows, the last, Fuzzing, at 08:59:55 UTC; `mergeable_state`
  clean; no review and no comment at 09:02 UTC. `main`'s own 53 at
  `0df82c8`: 52 success, one skipped.

### Decisions

- **The author's**: the fork, the sign-off, the word for the push, and the
  pull request.
- **Mine**: none new since the afternoon's; the push was run here on his
  word, by the script that checks the signed commit and refuses to overwrite
  a branch.

### Not done, and the reason for each

- **#4268's review**: the maintainers'. A comment that comes back is read
  here first; the reply is the author's.
- **SLH-DSA key pairs for slot 4**: a second change, if asked for.
- **Changes for 24 and 25**: after 16, and 25 after #550; 24 re-read at the
  head first, since `libspdm_crypt_cert.c` has moved.
- **#550's fourth version, #552's change, candidate 22, candidate 13, 94773,
  the one-page summary, the demo, `c-drills`, Day 17's `TODO(me)`**: as before.

## 2026-11-03 · Day 30 · option 1, and the other half of "consistent"

### 1. "Everything must be consistent" is a list of places

**Phenomenon.** `jyao1` answered #550 at 15:34 UTC on 2026-11-02: *"I am OK
with option-1. Please validate carefully to ensure the final state is
consistent. Since slot 0 is always there, we need to handle 4 cases {slot 1
and slot 4, slot 1 only, slot 4 only, no slot 1 or slot 4}. Also please
validate for responder side cert and requester side cert in mut auth case."*
Before it: *"If you prefer to make slot 1/4 optional, the everything must be
consistent."*

**Hypotheses.**
1. The Requester's side needs validating only: the change is the
   Responder's, and mutual authentication has to keep working with it.
2. The Requester's side has #547's shape too, and "consistent" asks for the
   same change there.
3. Option 1 writes the sample library's key-pair table, which belongs to the
   process, not the connection, so a responder that outlives a connection
   carries the write into the next.

**Which first, and why.** 2, by reading, because it decided the scope of
everything after it and cost minutes. The Requester's per-slot chains had
been written three weeks earlier, in `8674afe`, in the same fixed 0/1/4
shape, and were: the requester stops at the first of its three chains that
does not load and exits; the responder reads its copy of them into one `res`
that slot 4's read alone decides, and that `res` decides whether mutual
authentication is requested; and the requester exits without the root of
the responder's slot 1, which was candidate 22. Then 3, by reading
`key_pair.c`: `libspdm_get_key_pair_id_by_slot()` reads the masks option 1
writes, and the sample library's key choice for KeyPairID 0 compares against
it — candidate 16's mechanism. Measured with a build that leaves the slot
removed: after a multi-key connection without slot 4, the next connection,
without multi-key, fails its `CHALLENGE` (`VERIF_FAIL`), with ECDSA P-384
and with ML-DSA-87; with the give-back, both complete.

**Root cause.** The emulator's slots were a fixed configuration on both
sides — `jyao1`'s words: *"The old solution uses a fixed configuration and
requires slot 0/1/4."* #547 found one of the four places that assumed it, and
v3 fixed that one.

**Lesson.** A maintainer's *"everything must be consistent"* is a scope
statement, not a standard of care. Before writing the change, list every
place the old invariant is assumed — here every read of a slot's chain, on
either side — because a bug report names only the place where it was found.
And a change made to process-wide state on behalf of one connection has to be
undone for the next; the cheapest proof that the undoing matters is a build
without it.

### 2. The mutation landed on the disk, not where the program reads

**Phenomenon.** In a run that removed only the Requester's slot-0 chain, the
responder also said the Requester's slot 1 had not loaded.

**Hypotheses.** 1. The change reads slot 1 wrongly. 2. The sample library
reads slot 1 from slot 0's file, so every "slot 1 removed" case so far
removed a file nothing reads. 3. The harness removed the wrong file.

**Which first, and why.** 2, because it is one function to read, and if true
it voids a whole column. It was: the Requester's per-slot readers give slot 4
its own file and every other slot `bundle_requester.certchain.der`. The 56
runs that removed `bundle_requester.certchain1.der` had removed it, as the
harness checked, and changed nothing, which it did not check: wherever the
requester got as far as its `DIGESTS`, they still showed slot 1. They were re-run with a local change
to the reader, and an assertion per run that the Requester's `DIGESTS` has
exactly the case's slots — 80 runs, none not as wanted.

**Root cause.** The harness verified the mutation where it made it, in the
file system, not where the program under test reads it.

**Lesson.** Check a mutation at the first observable the program produces
from it, not at the input you changed: the earlier rule, that a mutation must
be shown to have changed its input, holds here and still let 56 runs through.
And read the anomalous line in a run that passed; it was the only signal.

### 3. A failure is the change's only after the same run passes without it

**Phenomenon.** Two requesters on one responder, slot 4 removed: a multi-key
first connection, then a `--ver 1.2` one, whose second session failed with
`VERIF_FAIL` — exactly the failure the give-back exists to prevent, on the
build that has it.

**Hypotheses.** 1. The give-back does not work. 2. Something else carried
over between the connections. 3. The 1.2 run fails on its own.

**Which first, and why.** 3 and 2 at once, with the control: the same two
connections with nothing removed, on `main`. It fails the same way; two 1.2
connections in turn do not; and a single 1.2 connection without slot 4
passes. So it is the emulator's, across connections, unrelated to #550 —
candidate 26 — and the give-back is shown with a second connection at 1.4
without multi-key instead: there the control passes on `main` and on the
final build, both builds with the give-back pass without slot 4, and both
builds without it fail.

**Root cause.** Not read; recorded as 26.

**Lesson.** Before reading a failure as the change's, run the same thing
with nothing removed on `main`. Here it turned the test that looked like the
change's failure into a defect the change has nothing to do with, and moved
the evidence to a connection where the control passes.

### 4. A second decoder, and the binary under each sentence

**Phenomenon.** Before anything was sent, the author asked for the work to
be confirmed from another angle, because the first pass had already caught
my own instruments twice (§2, and a runner field read as one connection).

**Hypotheses.**
1. `wire.py` is wrong in a way that agrees with itself: it had been wrong
   once already, on 1.4 offsets, and it infers multi-key `DIGESTS` from the
   message size.
2. A sentence rests on a binary other than the one being sent: the commits
   were rearranged in the night, three commits first and then two, and the
   builds were named after them.
3. CI does something never done here: it builds with mbedtls, with
   `LIBSPDM_DEBUG_LIBSPDM_ASSERT_CONFIG=3`, which turns any assert into
   exit 1, and with MSVC at `/W4 /WX`.

**Which first, and why.** 2, because it was the cheapest and the most
decisive: each tested binary set records the hashes of the sources it was
built from, and those either are the two commits' blobs or are not. The
sets behind the tables were; but the sentence on the root of the
responder's slot 1 had run only against the responder before its last edit,
which added the designated-slot rule. Re-run, three runs on the final
binaries and `main`'s control, it holds. Then 1, with upstream's `spdm_dump` (DMTF/spdm-dump
`9d91f21`, unmodified) on all 459 captures. The pinned build stopped at the
first ML-DSA-87 certificate chain, record 22, and exited 0 — the
compile-time `LIBSPDM_MAX_CERT_CHAIN_SIZE` of 0x1000 that `healthcheck.sh`
already warns about — so a second build of it, with the ceiling raised, in
its own directory. 457 of 459 captures agree with `wire.py` on every field
compared; the two that differ are the PQC probes summarised before
`wire.py` reassembled chunks, the gap they exposed. From `spdm_dump` alone
both four-case tables in the description come out the same, and every
`KEY_PAIR_INFO` response, its mask blanked, is identical to the same
KeyPairID's with nothing removed, 2,811 of 2,811: option 1 changes nothing
but `AssocCertSlotMask`. Then 3, with `build_CI.yml`'s own configure line
for mbedtls, built from the commits' bytes: `main` and both commits pass
`-Werror`, and the workflow commands, the validator sample and the four
cases give what the openssl builds gave. MSVC cannot be run here; libspdm
builds its own `uint8_t |= (1 << n)` under the same flags, and the new forms
are cast. That one stays CI's to show.

**Root cause.** None in the change. What was found was in the evidence: a
decoder that ends at a compile-time constant without saying so, and one
sentence tested a build behind.

**Lesson.** A second decoder is a second opinion only if it fails
differently, and only if it says when it cannot read. This one's limit is a
constant where `wire.py`'s were offsets and a size guess, and where it gave
up it still exited 0, so its silence would have read as agreement. And a
sentence is tested on a binary known by the hashes of its sources, not by a
branch or a build name: that is what found the one sentence whose evidence
was a build behind.

## 2026-11-03 · Day 30, midday · #550's fourth version sent, and a citation that moved

#550's fourth version went at 03:56 UTC, from the author's keystrokes: the
sign-off, the word for the push, the title and description, and the reply.
An hour before, libspdm #4268, this project's first change there, had been
merged. One finding is worth the five parts.

---

### 1. ★ A citation is a claim about someone else's change

**Phenomenon.** At 03:44 UTC, between the author's sign-off (03:41:52) and
the push, the freshness check read libspdm #4268 as closed: merged by
`jyao1` at 02:49:06 UTC, as `b068d55`. #550's description, its reply and its
first commit's message each cite #4268 for why each connection gives back
the slot the one before it removed: without that, the sample library signs
with slot 4's key for KeyPairID 0.

**Hypotheses.**
1. The merge takes away the give-back's reason at #550's base, so the change
   should drop it, or wait for spdm-emu's libspdm to move.
2. The merge changes nothing at #550's base, because spdm-emu builds the
   libspdm its submodule names; only how the sentence reads has changed.
3. What was merged is not what was sent: it went in on a later commit, and
   its diff or its message could differ.

**Which first, and why.** 2, because it decided whether the code moves or
only the text, and it is three reads: spdm-emu `main`'s gitlink for libspdm
is `6cb52f2`; `6cb52f2` is 50 commits behind `b068d55`; and its
`read_priv_key_pem.c` compares the KeyPairID with slot 4's alone (line 77),
and slot 4's is 0 when it has no key pair, where `b068d55` selects the
default key for KeyPairID 0 first (79–80). So at the base
the sentence is true, and the give-back still needed. Then 3: the diff and
the message, as GitHub serves them, are byte-identical to `d8c077c`'s.

**Root cause.** None in the change. The texts cited #4268 without its state,
which was complete when they were written and incomplete an hour before they
were sent: a reader who had just merged the fix could read the reason as
gone. The description and the reply each gained one clause, *(DMTF/libspdm#4268
fixes that in libspdm; spdm-emu's libspdm, 6cb52f2, predates it)*, and the
signed commit keeps its citation, which is true of its own tree, rather than
ask for a second sign-off.

**Lesson.** ★ **A citation is a claim about someone else's change, and it
goes stale when that change moves.** The freshness check before a send
covered the branch it goes to and the thread it answers; it saw the merge
only because #4268 was on its list as this project's other open change, not
because #550's texts cite it. Re-read what the texts cite, too. `0001` §6
gains the line.

---

### Smaller things, each checked

- **The signed commits**, before the push: `3985d32` and `ddb5fd1`, trees
  `fddf3f7` and `f193f1f`, the bytes tested; each message the reviewed file
  with one line added, the sign-off; author and committer the author;
  `check_upstream_commit.sh`, every rule satisfied on each.
- **KeyPairID 1 at `0x00`** in the give-back runs' second connections, `0x03`
  in the first: the requester's own `SET_KEY_PAIR_INFO` step, candidate 23's,
  sets KeyPairID 1's association to none and erases it in the first
  connection, read in `spdm_requester_key_pair_info.c`; `main`'s
  two-connection controls show the same. Not the change's.
- **The push**: freshness read again at 03:55:40 UTC, unchanged; forced over
  `b20e680` with a lease on it at 03:56 UTC; read back at 03:56:17: head
  `ddb5fd1`, two commits, +239 −76. The title, the description (6,923 bytes)
  and the reply (comment 6595072958, 2,252 bytes, at 03:58:14 UTC), read back
  at 03:58:36 UTC: byte-identical to the files.
- **The checks on `ddb5fd1`**: 45 of 45 success — DCO at 03:56:09 UTC, and 44
  in GitHub Actions, the last at 04:20:59 UTC; `mergeable_state` clean; no
  comment after the reply at 04:21 UTC.

### Decisions

- **The author's**: the sign-off, the word for the push, the title and
  description, and the reply.
- **Mine**: the clause in the description and the reply, and not asking for
  a second sign-off for the commit's citation.

### Not done, and the reason for each

- **#550's review**: the maintainer's. If he asks whether the give-back stays
  once spdm-emu's libspdm has `b068d55`: the key no longer depends on it, and
  what it still does is start each connection with slot 4's key pair as a
  fresh responder has it. Reasoned, not measured with `b068d55`; measured if
  asked.
- **The one-page summary's upstream line**, as of 2026-09-29: the author's
  call before he prints.
- **26, 27, 24, 25, #552, 13, 94773, the demo, `c-drills`, Day 17's
  `TODO(me)`**: as before.

## 2026-11-07 · Day 31 · a bug filed as asked, and a second one already fixed

#550 was approved by its maintainer on 2026-11-06. The day before he had
commented twice, on the last two paragraphs of the reply of 2026-11-03, each
time calling what it described a bug and asking for an issue. The first is
one: the Requester's slot 1 reads slot 0's file. It went to libspdm as issue
#4299 and its fix, #4300. The second is the line #4268 changed, and was
answered with measurements instead. Read at 00:16 here; the issue, the
sign-off, the push, the pull request and the reply were the author's, between
02:02 and 02:26. Three findings are worth the five parts.

---

### 1. ★ "Another bug" was the fix the reply had cited, in a parenthesis

**Phenomenon.** The maintainer quoted the reply's sentence that a later
connection without multi-key "would sign with slot 4's key, because the
sample library picks it for KeyPairID 0 when slot 4 has no key pair", called
it another bug, asked *"Why the code pick KeyPairID 0???"*, said libspdm
should fail when slot 4 is requested without a certificate, and asked for an
issue. The sentence went on: *(DMTF/libspdm#4268 fixes that in libspdm;
spdm-emu's libspdm, 6cb52f2, predates it)*. He had merged #4268 that
morning.

**Hypotheses.**
1. #4268 does not cover this path: something besides its comparison picks
   slot 4's key, and the reply was wrong to cite it.
2. He means a defect in the library, not in the sample: a request naming a
   slot that has no chain is not refused.
3. He read the main clause, and the parenthesis did not register: the
   behaviour is #4268's, and his question has an answer.

**Which first, and why.** 1, because it is the one that would make this
project's own statement false, and it costs one build: #4268's two files on
spdm-emu's libspdm, under #550 without its give-back, with strace on the
Responder to see which key file each connection opens. Then 2: three request
handlers read, and one request for slot 4 run with and without its chain. 3
is what is left if both come back clean; it can be answered, not measured.

**Root cause.** Not 1: without #4268 the second connection opens
`end_responder4.key` and fails in 14 messages; with its two files it opens
only `end_responder.key`, 46 times, and passes in 2,272. The same requester
binary in both. Not 2: `GET_CERTIFICATE` for slot 4 without its chain is
answered `ERROR(InvalidRequest)`, and `CHALLENGE` and `KEY_EXCHANGE` make the
same check. So 3. The reply put the defect in its main clause and the fix in
a parenthesis, added an hour after #4268 merged to keep the sentence true at
#550's base (Day 30, midday), and the one reader who had merged the fix read
the defect.

**Lesson.** ★ **When a maintainer calls something a bug, measure first the
hypothesis that would make your own earlier statement wrong; then answer with
the measurement, and offer the filing rather than refuse it.** And a text that
names a defect and the change that fixes it says in its main clause which of
the two the reader faces. `0001` §6 gains that line, and one more: a
reference to another repository is written in full. Today's reply had a bare
`#4268`, which on spdm-emu links spdm-emu's #4268; it was caught on the last
read, and the posted comment's three links all go to libspdm.

---

### 2. ★ The instruments of 2026-11-03 had gone with the session that ran them

**Phenomenon.** Today needed the decoding of 2026-11-03: which sample file
each slot's digest came from, which slot each request named. The runs of that
day were all on the lab disk, each with the summary its decoder wrote. The
decoder, the run harness, `assert4.py` and `edit_r1.py` were not. They had
lived in that session's scratchpad, and the directory no longer exists.

**Hypotheses.**
1. Copies are on the lab disk, beside the runs or the binaries.
2. They can be recovered from what the binaries record of how they were
   built.
3. They are gone, and a rebuilt decoder has to be shown to read the old
   captures the way the old one did before it is trusted with new ones.

**Which first, and why.** 1, one `find`: no copy. 2: each `BUILT_FROM` names
the blobs that were compiled, not the tools that measured the result. One of
those ids did let that day's responder without the give-back be rebuilt
byte-identically, blob `e86ed94`, so its binaries could stand as today's
control. So 3.

**Root cause.** The evidence was kept with the project and the instruments
with the session. The summaries were readable; the numbers in them could no
longer be derived again by the program that derived them.

**Lesson.** ★ **An instrument kept apart from its evidence is lost with the
session that ran it.** Today's decoder reads captures with
`bench/pcapstat.py`'s framing and chunk reassembly, and was run first on two
captures of 2026-11-03 whose summaries survive. Every value both decoders
print agreed but one: the old summary gives the slots `GET_CERTIFICATE` named
as `0,4`, the new decoder `0, 4, 0`, and `pcapstat.py`'s own count of that
message in the capture is three, at packets 9, 11 and 25. The new one also
lists the encapsulated requests carried in `ENCAPSULATED_RESPONSE_ACK`, which
the old one did not. Today's decoder, run harness, and build and check
scripts are kept in `scratch-1107/tools` beside the runs.

---

### 3. The same quoting fault, a third time

**Phenomenon.** The reply to #550, 1,708 bytes, copied to the lab disk,
arrived as 1,656 bytes with no letter r in it.

**Hypotheses.**
1. The copy was cut short.
2. The step that strips carriage returns stripped something else.
3. The source changed between the copy and the check.

**Which first, and why.** 2, because the command was `tr -d "\r"` typed
inline, through PowerShell and `wsl -- bash -c`: the shape that ate a
trailing r on 2026-10-19 and one inside a word on 2026-11-03. Counting the
letter in both files decides it, and needs nothing else: 52 in the source,
none in the copy.

**Root cause.** The backslash did not survive two shells, and `tr` was told
to delete r. The rule that would have prevented it — anything with a quote or
a backslash goes into a script file — was known and written down, and was not
followed once, for a command that looked too small to need it.

**Lesson.** ★ **A rule that depends on noticing the exception is broken on
the occasion that looks too small for it.** What caught it was a byte count
printed after the copy, not the rule. So every copy is compared with its
source byte for byte, and what is posted is the source itself: the reply
posted was never touched. Today's other copies, each made through a script
file, compared identical.

---

### Smaller things, each checked

- **A W_ENCAP pass is not evidence for the new chain.** With `--req_slot_id
  1`, the encapsulated `GET_CERTIFICATE` fetches slot 0's chain, and slots 0
  and 1 share the key, so a pass shows no regression and nothing more.
  WO_ENCAP was added, where no chain crosses the wire in the session.
- **`script/format_nix.sh --check` returned 1**, with 136 failures, every one
  in the local `build/` directory, which a checkout does not have. On a clean
  export of the tree it returns 0.
- **Real copies for the runs, not hard links.** The responder writes
  `slot_id_N_cert_chain.der` into its directory on `SET_CERTIFICATE`; through
  a hard link that would have rewritten the binary directory the next run
  starts from. Changed before the first run.
- **Bit `0x10` of an `ALGORITHMS` response is the Requester's multi-key
  connection** (`rsp_algorithms.c` 803 at `6cb52f2`). `bench/pcapstat.py`
  prints it as `MULTI_KEY_CONN`, the bit's name; a connection whose Responder
  side is not multi-key carries it, as today's second connections do.
- **Two sentences corrected before they were sent.** "In every algorithm
  directory": four of the 28 `sample_key` directories have no
  `bundle_requester.certchain1.der`, so it reads "each of the 24 directories
  these readers use". "Once no key pair has slot 4": the other algorithms'
  key pairs keep it, so it reads "no key pair of that algorithm".
- **The read-back script said DIFFERS for an identical title.** It read its
  expected file twice through a process substitution, and the second read
  was empty. Fixed and read again: identical.
- **Day 30's open item, "not measured with `b068d55`; measured if asked"**,
  was in effect asked, and is measured: #4268's two files alone make the
  second connection pass without the give-back.

### Decisions

- **The author's**: the issue, the sign-off, the push, the pull request and
  the reply; and the second comment left to me.
- **Mine**: answer the second comment rather than file it, and offer to;
  give slot 1 a branch of its own rather than reshape the Requester's reader
  like the Responder's, which would also move slots 2, 3 and 5 to 7; write the
  change on libspdm `main`, and test it on spdm-emu's libspdm, which has the
  same two files.

### Not done, and the reason for each

- **#550's merge and #4300's review**: the maintainers'.
- **spdm-emu after #4300**: when its libspdm moves past it, its Requester's
  slot 1 changes there too. Nothing in spdm-emu's CI passes `--req_slot_id`.
- **`pcapstat.py`'s name for bit `0x10`**: its group names are the ones
  `harness/fields.py` uses, so that `--check` can compare the two; a rename is
  a change to both, not for today.
- **26, #552, 13, 24, 25, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**:
  as before.

## 2026-11-11 · Day 32 · fourteen of fourteen merged, and the failure an exit status hid

The author asked whether what he had sent had merged, and for the next
candidate. Read from 11:42 UTC: #550 and libspdm #4300 had merged on
2026-11-09, each byte for byte as signed, so every pull request this project
has sent to DMTF, fourteen, is merged; 94773 and #552 had not moved. The next
candidate was 25, whose two conditions had both been met that day. Confirming
what 25 hides, in upstream's own CI log, found 28: the failure 25 hides, every
day since August, in libspdm. Both are prepared; neither is sent. Three
findings.

---

### 1. ★ The failure a silent exit status hid was in upstream's own CI log, every day

**Phenomenon.** To cite, rather than assume, that a CI step judges the
requester by its exit status, the log of `0e9d60c`'s run of
`gcc_mbedtls_build` was read for the step's shell (`bash -e`). Two lines
further down: `ERROR: libspdm_start_session - 8001000f` and `ERROR:
do_session_via_spdm - 8001000f`, in a step that passed.

**Hypotheses.**
1. #550, merged that morning, broke a session: this project's own regression.
2. Noise: a negative case, or a line from a process whose failure is expected.
3. A real session failure, hidden by candidate 25.

**Which first, and why.** 1, because it would be the most urgent and it is one
fetch away: the same job's log at `9cc8b46`, before #550, has the same two
lines. Not 1. Then the step's own echo lines place them: the second run of
`Test_RECORD_TRANSCRIPT_DATA_consistent`, a requester built with
`LIBSPDM_RECORD_TRANSCRIPT_DATA_SUPPORT=1` against a responder built without
it, the case the step exists to check. `8001000f` is
`LIBSPDM_STATUS_SESSION_MSG_ERROR`, "Decrypt error from peer". So 3. A scan of
the four jobs that run that step finds it in each of the 109 runs that got that
far, from 2026-08-17, the oldest log GitHub still serves; one more was
cancelled before that session.

**Root cause.** Reproduced here, then cut by five runs: the second
`KEY_EXCHANGE` session, on slot 4 with mutual authentication, has its `FINISH`
answered `ERROR(DecryptError)`; slot 0's passes. It fails with slot 4's
session first, with both programs built with the option, and with
`WO_ENCAP`; it passes with `--mut_auth NO`; strace shows the requester opening
the same key file as the control. Then read:
`libspdm_generate_finish_req_signature()` looks up the responder's chain with
its `slot_id` parameter, which is `req_slot_id_param`, the requester's own
slot; its two sibling functions use `session_info->peer_used_cert_chain_slot_id`,
since libspdm #3435 (`0f0e189`, 2025-12-19). One line, as they have it, and the
four failing runs pass. Candidate 28; libspdm's own unit tests give the same
results with and without the line, in both configurations.

**Lesson.** ★ **Before sending a change that makes failures count, find what
it will start counting: run the CI's own command lines with it, and read the
CI's own logs for lines that should have failed a step.** Without the second,
25's pull request would have turned four jobs red with no explanation; with it,
the description says why before anyone asks, and the failure it uncovers is
already root-caused. The log scan's first version reported no error anywhere:
it took the step's printed script, which names the same echo, for its output.
`0e9d60c`, known to have the error, was in its list and said so.

---

### 2. ★ The defect was a rule someone had written down, broken twenty months later

**Phenomenon.** Candidate 25: the requester exits 0 after its session fails,
whenever the failure comes after the `GET_ENDPOINT_INFO` step. On `0e9d60c`,
#552's command lines print two `ERROR` lines and exit 0.

**Hypotheses.**
1. Deliberate: failures after that step are meant to be non-fatal, as the
   in-session steps of `do_session_via_spdm()` print and carry on.
2. The exit status was never meant to report the flow's outcome.
3. Accidental: one statement after the flow starts sets `result` to true.

**Which first, and why.** 1 and 2 before 3, because either would make the
change a design opinion rather than a fix, and both are settled by history,
not by a run. A search of the tracker for "exit code" found #265
(`steven-bellock`, 2023: CI reports success when a test fails) and its fix.

**Root cause.** #290 made `platform_client_routine()` hold `result` false until
the flow's last step and changed the `SHUTDOWN` call at `done:` from `result =
communicate_platform_data(...)` to `if (!communicate_platform_data(...))`, for
exactly this reason. So neither 1 nor 2: 3. `8e33385` (2025-06-06) put the
removed shape back, for the encapsulated `GET_ENDPOINT_INFO`. Measured, each
twice: #552's failure and a slot-4 key mismatch exit 0 on `main` and 1 with the
call tested directly, with the same messages; with `EP_INFO` left out of
`--exe_conn`, 1 on both, and the captures show `GET_ENDPOINT_INFO` sent once in
the first and not at all in the second.

**Lesson.** ★ **For a change that restores a behaviour, find the change that
made the behaviour a rule, and cite it.** It decides defect against design, it
turns the description from an opinion into a regression, and the earlier fix
often already has the shape the new one should take: 25's is #290's own.
`0001` §6 gains the line.

---

### 3. ★ The build's own check stopped it twice: once wrongly, once rightly

**Phenomenon.** Before compiling, today's build script hashes every file of
`0e9d60c`'s tree, and of libspdm `6cb52f2`'s, in the source tree it is about
to build. It refused: 15 spdm-emu files and 10 libspdm files differed. After a
fix, one did.

**Hypotheses.**
1. The lab's source trees had been changed.
2. The check computes something other than the blob of the bytes on disk.
3. The list of expected blobs is wrong.

**Which first, and why.** 2, because the 25 shared one thing 1 would not
explain: every one contains carriage returns. One file hashed three ways
decides it.

**Root cause.** `git hash-object` applies the attributes of the repository the
shell is in, not those of the file's own: the script ran from inside this one,
whose `.gitattributes` says `eol=lf`, and hashed a normalised copy — `010c806`
for a README whose blob is `ed55ed7`, which `--no-filters`, or the same command
from `/tmp`, gives. With `--no-filters`, from `/`, the tree matched in full.
The one difference left was real: the copy of the tree built for #550's CI
comparison on 2026-11-03 still carried that day's probe, a loop asking for
every KeyPairID, in `spdm_requester_key_pair_info.c`. The probe's build had
recorded it, every other build that day had recorded `main`'s blob, and
nothing had been built from the copy since. Put back; the probe kept aside.

**Lesson.** ★ **A provenance check hashes the bytes the compiler reads:
`--no-filters`, from outside any repository. And a copy of a source tree,
which has no `git status`, keeps what its last test changed until something
reads it file by file.** The false alarm cost ten minutes; without the check,
the real one would have been a build of `0e9d60c` and a probe, labelled
`0e9d60c`. `0001` §6 gains this line too.

---

### Smaller things, each checked

- **A case planned as a failure was not one.** A responder without
  `PSK_WITH_CONTEXT` exits 0 on both builds with no error: the requester drops
  every step the responder's capabilities do not cover
  (`spdm_requester_spdm.c` 474–526), and sent no `PSK_EXCHANGE`. The second
  failure became a key that does not match its certificate.
- **What two runs of one binary do not share.** The first comparator also
  compared message lengths, and called a responder without PSK "different".
  Two runs of `main` differ in the length of 1,067 of 1,708 secured messages,
  and of the CSR, whose DER signature is 523 to 525 bytes. Those are compared by
  code only now, and every pair compares equal.
- **247 `ERROR` responses in #552's run, and one is the session's.** 246
  answer `GET_MEASUREMENTS` for indices with no block, `InvalidRequest`, the
  default flow's own enumeration; the 247th answers `KEY_EXCHANGE`.
- **The read-back script's first test called a byte-identical body
  different.** `gh --jq .body` adds a newline of its own; the script drops one
  byte now, and was tested both ways on #546 and libspdm #4300.
- **A one-second CI run is a real one.** The raw-public-key pair sends 20
  messages: the requester drops `CHALLENGE`, measurements, `EP_INFO` and
  `KEY_EXCHANGE` for `PUB_KEY_ID` (`spdm_requester_spdm.c` 568–571).
- **Parallel runs on one port.** The last half of the comparison ran inside
  its own network namespace (`unshare -rn`), so that two responders could
  listen on 2323 at once with the workflows' own command lines.
- **A new build directory needs the sample certificates.** libspdm's unit tests
  with `RECORD_TRANSCRIPT_DATA_SUPPORT=1`, first on mbedtls, failed
  certificate cases with and without the change alike: the directory had never
  had `copy_sample_key` run, which libspdm's workflow does. With it, on
  OpenSSL, every suite passes but `test_spdm_sample`'s two known cases.

### Decisions

- **Mine**: 25 over 24 (a question to libspdm) and 26 (cause unread); #290's
  shape for the fix, not a second variable; 28 measured by intervention before
  it is written as a cause; both prepared to be sent together, 28 first.
- **The author's**: whether and in what order they go; the issue, the
  sign-offs and the pull requests; the push of this repository.

### Not done, and the reason for each

- **25 and 28 upstream**: the author's keystrokes.
- **The Windows jobs**: run the same command lines; not runnable here.
- **26, #552, 13, 24, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**: as
  before.

## 2026-11-12 · Day 33 · two sent, and the commit a `Fixes:` line should have named

A second sitting the same night, from 01:10 here, 17:10 UTC: 28 went to
libspdm as issue #4312 and pull request #4313, and 25 to spdm-emu as #553.
Every step was the author's keystroke or word, every text was read back byte
for byte, and every push followed a read of upstream made minutes before it.
Eleven minutes after #4313 was opened, the author of the commit its `Fixes:`
line named said on the issue which commit had introduced the defect, and two
minutes later he approved the pull request. He was right. One finding is
worth the five parts.

---

### 1. ★ A `Fixes:` line taken from where the reading began, not from the function's history

**Phenomenon.** #4313's commit ended `Fixes: 0f0e189e8cd4 ("Add
peer_used_cert_chain_slot_id to session_info")`, libspdm #3435, by
`steven-bellock`. At 17:33 UTC he wrote on #4312: *"To be clear though, this
issue was introduced by"* `13db5117`, linking its diff of
`libspdm_req_finish.c`; the anchor in the link is the SHA-256 of that path.

**Hypotheses.**
1. He is right, and the commit names the wrong origin.
2. The two commits share it: one changed what `slot_id` holds, the other used
   it to choose the chain.
3. He means another defect in the same lines.

**Which first, and why.** 1 and 2 together: both are answered by the two
commits' diffs of that one file, which the lab's libspdm already holds, and
the answer was owed before #4313 merged as it stood. `13db5117` (Jiewen Yao,
2025-10-29, *"Add key_pair_id param for signing HAL API for multi-key."*)
gave `libspdm_generate_finish_req_signature()` a `slot_id` parameter, the
requester's own slot, for the key pair it signs with, and removed
`slot_id = spdm_context->connection_info.peer_used_cert_chain_slot_id;`, the
line that had set it to the responder's slot before the responder's chain is
read. `0f0e189`, seven weeks later, gave the chain lookup a slot argument and
passed it that `slot_id`. Not 3: the line #4313 adds is the line `13db5117`
removed, with the session's field that `0f0e189` added.

**Root cause.** 1, with 2 as its mechanism: between the two commits the wrong
slot decided only whether the responder's raw public key or its chain went
into the transcript, and from `0f0e189` on it also chose the chain. The fix
puts back what `13db5117` removed, so `Fixes:` names `13db5117`. On 11-11 the
line was taken from the commit where the two sibling functions changed,
because that is where the comparison began; the function's own history was
not read. Read now: `git log -L` over the function lists four commits whose
diffs of it touch `slot_id`, `13db5117` among them, and `git log -S` on the
removed line lists three, of which `13db5117` took it out of this function.
That line alone was changed; the author re-signed the commit as `6495195`,
the tree unchanged, and it replaced `d65fe0e` with a lease. The approval
stayed, and the CI ran again, 56 of 56. His reply on #4312 says so.

**Lesson.** ★ **A `Fixes:` line is a claim about history: take it from the
history of the function the change touches — the commit that removed what the
change puts back — and not from the commit where the reading began.**
`git log -L` and `git log -S` name `13db5117` in seconds; the author of the
commit named instead did it within the hour, in public. `0001` §6 gains the
line.

---

### Smaller things, each checked

- **A watcher that knows which red is expected.** #553 turns four jobs red on
  purpose, so `ci_watch.sh` takes the expected failures as *workflow / job*
  and failed step, stops at any other, and reports an expected one that stays
  green. Run before it watched anything: on a commit with a real failure and
  nothing expected, it named *Version 1.3 with Certificates /
  gcc_openssl_build*, step *Build*; on `main`, green, with 25's four, it
  reported all four as not having failed. On #553 it ended with exactly
  those four: 41 of 45 check runs success, each failure at
  `Test_RECORD_TRANSCRIPT_DATA_consistent`. In two of them the next step,
  `Emu_PCIDOE_Test`, did not run; its command lines were in 11-11's runs on
  the same builds, exit 0 before and after.
- **The signing check printed a wrong label.** `v1111_signed.sh` said *parent
  = main 0e9d60c* while checking 28 against `839bc24`, which it did compare.
  It prints the parent it compares now; its self-test passes seven of seven.
- **Two things recalled, then read.** #4313's first CI was recalled here as 55
  check runs; the API says 56, the last at 17:38:37 UTC. And libspdm `main`
  moved during the review, to `9741bd5`, dependabot's two workflow files; the
  push script checks the blob of the one file the change touches, which had
  not moved.
- **One other open pull request touches `spdm_requester_emu.c`**: `jyao1`'s
  #496, open since 2026-06-04 and in conflict with `main`. It adds
  declarations and a step early in `platform_client_routine()`, and assigns
  `result` nowhere.

### Decisions

- **Mine**: change #4313's `Fixes:` rather than leave it, since it stays in
  libspdm's history and its approver had said otherwise in public; change that
  line alone; send 25 without waiting for #4313's second CI run, since its
  tree had already passed; the wording of the reply, offered.
- **The author's**: the issue, the three sign-offs, the word for each push,
  the two pull requests, the reply and whether to post it, and the push of
  this repository.

### Not done, and the reason for each

- **#4313's merge and #553's review**: the maintainers'. Until spdm-emu's
  libspdm includes #4313, #553's four jobs stay red, as its description says.
- **26, #552, 13, 24, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**: as
  before.

## 2026-11-15 · Day 34 · one merged, one already fixed, one sent

From 20:50 here, 12:50 UTC. The author asked which of the changes had
merged, and for the best unsent candidate to be chosen, measured again and
sent. libspdm #4313 had merged on 2026-11-11, as `b7c415a`, its diff and
message those of the signed commit: fifteen merged. Candidate 26, the first
choice, turned out to have been fixed upstream a week before this project
found it. Candidate 24 went to libspdm as issue #4316 and pull request #4317,
each step the author's keystroke, each text read back byte for byte. Three
findings are worth the five parts.

---

### 1. ★ A defect recorded from the consumer's copy, a second time

**Phenomenon.** Row 26: on one responder, a `--ver 1.2` connection after an
SPDM 1.4 multi-key one fails its second session with `VERIF_FAIL`. Recorded
on 2026-11-03 at spdm-emu's `main`, cause not read.

**Hypotheses.** 1. Multi-key state survives into the next connection, as the
row's own words suggest. 2. The sample library's key pair table survives, the
mechanism of candidate 16, which libspdm #4268 changed and spdm-emu's libspdm
predates. 3. Something in one kind of session only, since the first session
of the failing connection passes.

**Which first, and why.** None of them by reading. Seven pairs of connections
cost three minutes in parallel network namespaces and split all three at
once: the first connection at 1.4 without multi-key, at 1.3, and at 1.2; the
second at 1.2, 1.3 and 1.4. A first connection at 1.3 fails the second, and
so does 1.4 without multi-key, so 1 is out and the row's "multi-key" was
never the variable. The last message of each failing run is
`PSK_EXCHANGE_RSP`, so it is 3, and the file to read is the sample's
`psk.c`. Then, before a line of a fix: the same file at libspdm's `main`.

**Root cause.** `psk.c` kept Salt_0 in a global that a session at SPDM 1.3
or later set to 0xFF and nothing cleared. libspdm's `main` has had the `else`
since 2026-10-27, `8160d90`, for an issue its maintainer filed on 2026-10-23;
spdm-emu's libspdm is from 2026-10-19. The row was written a week after the
fix, from the consumer's copy, with no duplicate search. Measured: spdm-emu
`0e9d60c` on libspdm `7d53225` completes both pairs it was given.

**Lesson.** ★ **The rule ⑲ taught on 2026-09-29, check a dependency's defect
at the head of the repository that owns the code, was applied to rows being
sent and not to rows being recorded.** A row written "cause not read" is the
row most likely to be someone else's fixed bug, because nothing was read. On
the day a row is recorded: one run on the owner's `main`, and one search of
its issues for the failing step's name. Here that was `PSK`, and #4242's
title has it.

### 2. A control that passed because its mutation reached nothing

**Phenomenon.** To show that 24's change leaves the per-connection limit in
place, SLH-DSA-SHA2-192f was run with `LARGE_RESP_CAP` cleared. It completed,
108,254 bytes of chain and all.

**Hypotheses.** 1. The change removes a limit it should not. 2. `--cap` did
not take effect. 3. The bit was cleared on the side that does not decide.

**Which first, and why.** 2 and 3 together, from bytes already on disk: the
`Flags` word of `GET_CAPABILITIES` had bit 31 clear, so the option took
effect, and the run's sequence of codes and lengths had the digest of the run
it was a control for, so nothing downstream had changed. That leaves 3, and
one sentence of DSP0274: `LargeCertChain` follows the Responder's bit.

**Root cause.** The bit was cleared on the Requester. On the Responder,
`GET_CERTIFICATE` is answered `ERROR(DataTooLarge)` with the chain's length,
and SHA2-128f, whose chain fits, completes.

**Lesson.** The rule of 2026-11-03, check a mutation at the first observable
the program makes from it, has a cheap form: a control whose capture is
identical to the run it controls has controlled nothing. Compare the two
before reading the verdict.

### 3. A restored file that `make` did not see

**Phenomenon.** The new unit test was shown to fail on `main`'s library by
putting the changed test file into `main`'s tree. After the trap restored
the file and its blob matched, `main`'s test program still listed the new
test, failing.

**Hypotheses.** 1. The restore failed. 2. The program was not rebuilt.

**Which first, and why.** 2: the blob check had passed, and the restore used
`cp -p`, which gives the file back its old date.

**Root cause.** `make` compares dates; a file restored with its old date is
older than the object built from the mutation, so nothing is rebuilt. The
build tree held a program that no source in it describes.

**Lesson.** After restoring a source file in a tree that has a build
directory, rebuild and compare the program's digest with the one from before
the mutation; a matching blob says the source is back, not the binary.
Touched, rebuilt: 30 passed, and no line names the new test.

---

### Smaller things, each checked

- **24 went as a change, not as the question the row planned.** The library's
  own constants answer the question: `SPDM_MAX_CERTIFICATE_CHAIN_SIZE_14`
  exists, the sample's readers pass `SPDM_MESSAGE_VERSION_14`, and
  `LIBSPDM_MAX_CERT_CHAIN_SIZE` defaults to 0x28000 when SLH-DSA is enabled.
- **No `Fixes:` line.** The bound was the literal `0xFFFF` before SPDM 1.4
  existed; `git log -G` on the constant in that file lists two commits, one
  that named it and one that merged two functions. Neither introduced it.
- **Every completed run read back.** `PqcAsymSel`, slot 0's digest and the
  chain in `CERTIFICATE`, from the capture's bytes, against the sample file:
  thirteen of thirteen, and seven more in the whole flow. The reader refused
  a capture given under another set's name.
- **An open pull request on the same two files**, #4315: the diff applies on
  top of its head without a conflict, and #4317's description says so.
- **Candidate 29**, in spdm-emu, found by the row about the Requester's own
  chain: a 0xFFFF-byte buffer for it. A probe build completes the flow.
- **Not built here**: clang as a whole, and 32 bits; the machine lacks the
  archiver and the headers. #4317's CI has both, and passed: 56 of 56 check
  runs, the last at 14:35:12 UTC.

### Decisions

- **Mine**: 26 before 24, and stopping at 26 once `main` had the fix; 24 as
  an issue and a change together; the bound from the version alone, with the
  capability left to the code that has it; the test's chain, the longest;
  no `Fixes:`; naming 29 in the description without promising it.
- **The author's**: the issue, the sign-off, the pull request, and the word
  for the push, given with the request.

### Not done, and the reason for each

- **#4317's and #553's reviews**: the maintainers'.
- **29**: cannot be reached until spdm-emu's libspdm has 24.
- **#552, 13, 18, 20, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**: as
  before.

## 2026-11-17 · Day 35 · one merged, one answered, and four found on the way

From 03:36 here, 19:36 UTC on the 16th. The author said that what had been
sent seemed to have moved, that a maintainer had answered, and to settle
it; and, while it ran, to look for more candidates. libspdm #4317 had merged
at 17:41 UTC, its message the signed one and its diff rebased over a change
merged 37 seconds before it: sixteen merged. On #553 a maintainer had
written one sentence: the libspdm submodule needs to be updated. The update
was built, run and prepared as a first commit of #553, unsigned. Four
candidates came out of measuring it, and one of them, in spdm-dump, was
prepared as well. Nothing was sent: the sign-off, the push and the reply are
the author's. Three findings are worth the five parts.

---

### 1. ★ A sentence that does not say whose it is

**Phenomenon.** On #553, from `steven-bellock`: "Now that those pull requests
have been merged, the libspdm submodule needs to be updated." A passive
sentence, on the author's pull request, with no review beside it.

**Hypotheses.** 1. A note to the other maintainer, who has made most of the
syncs. 2. A request to the author, in this pull request. 3. A request to the
author for a pull request of its own.

**Which first, and why.** Not the sentence a fourth time; it holds no more
on the fourth reading than on the first. The two things that decide what
each reading costs. The history of the path: twelve commits to `libspdm` in
spdm-emu since May, ten by the two maintainers, and one of those the first
of two commits in a maintainer's own feature pull request, so 2 has a
precedent and so has 1. And the price of the update itself, because if it
breaks the build then who makes it is a real question, and if it is free
then it is not: nine builds and thirty-nine command lines.

**Root cause.** None to find; the sentence is short. The update is free: no
source change, the same messages in 25 of the 27 runs that have a baseline,
and in the other two the session that fails in every log of those jobs
that GitHub still serves, back to August.

**Lesson.** ★ **When a request can be read two ways, and one reading is
cheap, measured and can be undone with one push, do that one and say the
other in the reply.** Asking which was meant costs the maintainer a day and
a second sentence; guessing silently costs him a surprise. A first commit
with its evidence, and "I can drop it" beside it, costs him nothing in
either case. The measuring comes before the offer, not after it is
accepted.

### 2. A comparison without its noise floor, twice in one hour

**Phenomenon.** The validator, run on the updated build: `pass=0 fail=0`,
four lines, exit 0. Later, with the right file, 144 lines differ between
main's `test.log` and the update's.

**Hypotheses.** For the first: the update broke the suite and it says
nothing; the runner connected too early; the program prints no verdict at
all. For the second: the update changed 144 results; or the 144 lines are
not results.

**Which first, and why.** Each time the same instrument on main alone,
because it is one run and it removes the update from the question. Main
also printed four lines. Main's mbedtls build against main's OpenSSL build
also differed in 144 lines.

**Root cause.** The first: the verdict is in `test.log`, in the directory
the sample runs in, and the runner counted words on stdout and then removed
that directory. This repository's own report has a section with that title.
The second: one assertion logs an address where it means a value.

**Lesson.** A difference means nothing until the same comparison has been
run on two things that should not differ. And a count of zero is a
reading, not an absence: zero passes from a suite of thousands was the
instrument reporting on itself. Eleven such runs sit in the run directory;
they show what CI sees, an exit status that cannot be anything else, and
nothing more.

> ★ **Counted twice, corrected 2026-11-24 (Day 38).** 144 is the number of
> lines in the diff of two `test.log` files, 72 from each; each file has 72
> such lines, one address repeated. The conclusion stands: they are the only
> lines that differ.

### 3. The number beside the exit status

**Phenomenon.** In the table of command lines, one row: both sides exit 0,
no `ERROR` line, 20 messages, among rows of two thousand and more. It is the
workflow named for slot 0xFF, and it is the same on main.

**Hypotheses.** 1. The flow for a provisioned public key is that short.
2. A step is skipped. 3. It fails and says nothing.

**Which first, and why.** The capture, because it is already there: six
messages of negotiation, a `PSK_EXCHANGE`, twelve secured messages. No
`CHALLENGE` and no `KEY_EXCHANGE`, so not 1: nothing in the run uses the
key the job is named for. Then one run with `--verbose`, one line of it:
`slot_id - 0`. Then one with the slot given: it stops at the first signed
step with an error.

**Root cause.** Not read. That is row 32's status, and its words are
"observed".

**Lesson.** The comparison of 2026-11-11 had the same row, and it was
counted among "26 the same". Same as main is a statement about the change
under test and says nothing about the row. Read the column of counts once
as a column: the outlier is a finding whether or not it differs.

---

### The rest, briefly

- **`git -C libspdm`, with no repository there, runs in the parent.** The
  submodule had not been initialised, because this clone's submodule URLs
  point at local paths and git refused the `file` transport. The fetch and
  the checkout meant for libspdm went to spdm-emu's worktree and failed
  there, by luck. Every such command now checks first that the directory is
  the top of its own repository.
- **A one-line check through `wsl -- bash -c`**, quoted, again: PowerShell
  split it and ran several of its words as commands. Nothing changed. Script
  files, as the note says.
- **The first form of 30's change** was one number. spdm-emu's header,
  found by a search made afterwards, has libspdm's whole block; the second
  form copies the block by script from libspdm's file, and three copies
  hash the same.
- **The second commit's message** had a `Tested:` paragraph that the first
  commit makes false. It was rewritten, so the sign-off it carried no
  longer applies to it, and it is unsigned again.

### Decisions

- **Mine**: the update inside #553, as its first commit; the head of
  libspdm's `main` and not the first commit that has #4313; the second
  commit's diff untouched; 30 as libspdm's block; 31 to 33 recorded only.
- **The author's**: the sign-off on both commits, the push, the
  description, the reply, and whether 30 goes now.

### Not done, and the reason for each

- **#553's second version**: prepared; unsigned and unsent.
- **30**: prepared; the author has no fork of spdm-dump.
- **32's cause**: not read today.
- **The Windows jobs, and `chunk_device_sample.yml`'s**: not runnable here.
- **#552, 13, 18, 20, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**: as
  before.

## 2026-11-17 · Day 35, evening · a review that chose, and a check that could not fail

From 10:08 here, 02:08 UTC, when `jyao1` reviewed #553 with changes
requested: fix the root cause, not a work-around, and send the libspdm
update as a pull request of its own. The morning's second version, the
update as #553's first commit, had not been sent; it was set aside. The
update went alone, to libspdm's new head, as #554 at 11:47, and `jyao1`
merged it at 14:57: seventeen merged. #553 was rebased onto it at 17:54,
the same diff, and its CI passed, 45 of 45, for the first time. The
sign-offs, the pushes' words, the pull request, the reply, the description,
the note and the second review request were the author's. Three findings
are worth the five parts.

---

### 1. ★ The morning's reading, answered before it was sent

**Phenomenon.** At 06:00 the update was prepared inside #553, on the
reading that the maintainer's sentence asked the author for it there. Four
hours later the other maintainer asked for it as a pull request of its own.

**Hypotheses.** 1. The morning's rule, take the cheap reversible reading
and offer the other, was wrong. 2. The rule was right and its premise was
not: one maintainer's sentence is not the other's decision. 3. Neither: the
reading was a guess, and what was prepared under it is what matters.

**Which first, and why.** What of the morning's work survived the review,
because that is what being wrong had cost. The measurements did not carry
over, but only because libspdm's head had moved and moved Mbed TLS with it;
the method did: the nine builds, the 39 command lines, the comparison by
messages and codes, the scan of the conformance log, the checker for the
signed commit. All of it ran again, unchanged, on the new target. What was
lost was the packaging: two commits in #553 and a reply
offering to remove the first.

**Root cause.** The reading decided only the packaging. Which pull request
carries a gitlink is a maintainer's call, and the repository has two; the
sentence was one of theirs. The evidence that the update was free was
independent of who would make it.

**Lesson.** ★ **Build the evidence so it does not depend on the reading;
let the reading choose only the packaging, and keep the packaging unsent
until it is the only thing left to decide.** The morning's rule held where
it mattered, since nothing wrong went out, but for a different reason than
it gave: it was not cheap because it could be undone, it was cheap because
the part that took the hours was the part the review did not touch.

### 2. ★ A pass from a check that could not fail

**Phenomenon.** #554's CI: 45 of 45 green, including the four jobs that
had been red on #553's first version.

**Hypotheses.** 1. The session those jobs run now opens. 2. It still fails
and the step passes, as it did on `main` in every log since August,
because the requester exits 0 after the failure. 3. The second run did not
run at all.

**Which first, and why.** The job logs, because 2 is not a hypothesis
about this pull request but a known property of the step: its verdict is
the requester's exit status, and #553, the fix for that exit status, was
not in #554. Green could not tell 1 from 2. The same scan on `main`'s run
42547056500 first, to show that it finds the lines it looks for.

**Root cause.** None to find: main's run, two `ERROR` lines in each of the
four jobs; #554's, none, with the second run's marker present in each. The
failure is gone. And on #553 rebased, the same scan, where now a pass does
mean the session opened, because the step's program is the fixed one.

**Lesson.** Before reading a pass, ask whether that check could have
failed on the thing under test. Here it could not, until the second of two
changes landed, so the first one's evidence had to come from the log, with
a control. This is the second red line again, met from the other side: an
exit status is not a verdict, and neither is a check built on one.

### 3. A script that waited for its own log

**Phenomenon.** The measuring script for the new target sat for 35
minutes after every lane had written its result. The author asked why it
had not finished.

**Hypotheses.** 1. A lane hung: an emulator pair that did not exit. 2. The
last build was slow. 3. The script was waiting on something that was not a
lane.

**Which first, and why.** The process tree, because one look at it
separates all three: every lane had exited, and the shell had one child
left, `tee`.

**Root cause.** The script sent its output through `exec > >(tee -a log)`
and ended with a bare `wait`. In bash 5.1 and later a bare `wait` waits for
the last process substitution as well as for the background jobs; `tee`
ends when its input closes, which is when the script ends. Each waited for
the other. A second script ran the
remaining steps; the next one waits on its lanes' process ids.

**Lesson.** Wait on what you started, by name. A script that redirects
itself has a child it never wrote a line to start, and "wait for
everything" includes it. And when a run is late, look at what is running
before guessing why.

---

### The rest, briefly

- **The target moved from `0c2fc5b` to `3f1253d`**, libspdm's head from
  02:01 UTC, which updates Mbed TLS. Open libspdm #4307 changes the
  signature of a handler spdm-emu registers, so the next sync after it will
  need a source change; this one did not.
- **The readback of #554's description** was one byte longer than the
  file: the newline the reading adds. The first 1,977 bytes are the same.
- **The reply on #553** was shorter than the draft: the author left out a
  paragraph answering the other reading of "work-around". If that reading
  was meant, it comes back on the re-review.
- **PowerShell 5.1 strips the double quotes** inside a single-quoted
  argument to a native program: two `gh --jq` expressions with a string in
  them failed to parse. `gh` with strings goes in a Git Bash script file.

### Decisions

- **Mine**: the update alone, to `3f1253d`; every build again from empty
  directories; #553 rebased as the measured tree, its author date kept,
  one `Tested:` paragraph put in the past tense; the description's last
  part rewritten; the job logs read for both pull requests.
- **The author's**: each sign-off, each push's word, #554, the reply, the
  description, the note, and asking `jyao1` again.

### Not done, and the reason for each

- **#553**: `jyao1`'s second reading.
- **29**: not yet run on `619fa2b`, where its precondition now holds.
- **30**: the author has no fork of spdm-dump.
- **32's cause**: not read.
- **#552, 13, 18, 20, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**: as
  before.

## 2026-11-18 · Day 36 · a fork, and a cause that only fit

From 11:57 here, 03:57 UTC, when the author asked whether anything had
merged and for the best candidate to send. Nothing had merged since the
day before. `steven-bellock` had approved #553's rebased version, with
`jyao1`'s review still to be revisited, and had typed #552 a bug.
Candidate 30 was chosen, read again against its sources, built again from
its tree, and sent as `DMTF/spdm-dump` #155 at 12:19, from a fork made
three minutes earlier; its workflow run waits for a maintainer's approval.
The fork, the sign-off, the push's word and the pull request were the
author's. Two findings are worth the five parts.

---

### 1. ★ A value measured right, and a cause that only fit it

**Phenomenon.** Writing up for the author why `spdm_dump` stops at
message 22 led back to Day 2, where the same 4,096 bytes had been measured
out of the pinned binary. The cause written there is libspdm's branch for
a build with no post-quantum signature algorithm. Candidate 30's message,
written the day before, gives another: spdm_dump's own fallback.

**Hypotheses.** 1. Both were true at different times: in August the
pinned libspdm still defined the macro, and the fallback came later. 2.
The pinned build really had no post-quantum algorithms, a build option,
so Day 2 was right for it whatever the fallback says. 3. Day 2's cause was
never true: the value fit a row of libspdm's table, and the table was not
in effect.

**Which first, and why.** The pinned commits, because each hypothesis
names a different source for the value, and the pin says which sources the
binary was built from. spdm-dump `9d91f21` contains `f8a19b4`, whose
fallback is `0x1000`; its libspdm, `8a92317`, contains `f0950fc8`, which
defines the macro only under `LIBSPDM_RECORD_TRANSCRIPT_DATA_SUPPORT`, 0
there; and all fifteen ML-DSA and SLH-DSA support macros are 1, with
nothing in spdm-dump or in `harness/build_spdm_dump.sh` changing them.

**Root cause.** 3. The bisection measured the value and nothing else. The
cause was matched to the value from a table, and the table's premise, that
libspdm defines the macro in this build, was never checked; it had been
false since before this project started. Two paths give 4,096, and the
record named the wrong one. On 2026-11-17 the right cause went into row
30 without a search for the old one. Today's first search, for the old
sentence's words, found three places; a search for the claim found five,
because `docs/handshake-walkthrough.md` says it in other words and the
build script's comment says "no PQC". Four now carry a marked correction
with the original kept, and the comment is rewritten.

**Lesson.** ★ **An instrument gives a value, not a reason. A reason
matched to the value from a table is an inference, and its premise is
checked like any other claim, by reading what the build compiled.** And
when a cause is overturned, search for the claim, not the sentence: the
same mistake is worded differently in each file it reached.

### 2. A row that described the flow, not the capture

**Phenomenon.** The re-check before the sign-off found two rows of
2026-11-17's capture log with the requester exiting 1, both SLH-DSA, in a
table about a decoder, while the description's rows said each capture
held "`DIGEST,CERT,CHAL` and one session".

**Hypotheses.** 1. The two captures are broken, and their numbers in the
table are wrong. 2. The captures are whole, and the failure is in the
flow, not in what was recorded. 3. The description says more, or less,
than the captures hold.

**Which first, and why.** The decoded captures, since the changed
`spdm_dump` decodes every message in them: whatever happened is on the
wire. Each of the nine holds two `KEY_EXCHANGE` sessions, `SlotID` 0 and
then 4. With ML-DSA and the classical algorithms both finish; with
SLH-DSA the second fails, as libspdm #4268's description says it does
with SLH-DSA in a multi-key connection, and the capture ends at its
response.

**Root cause.** 2 and 3. The numbers were right. The words beside them
described the options as they were expected to run, one session, without
being read off a capture; the only visible sign was two exit statuses, in
a column the table did not use.

**Lesson.** A column a table does not report is still evidence; read it
before reusing the run. The rows now give the options, and one sentence
says what the SLH-DSA captures hold.

---

### The rest, briefly

- **The rebuild.** From the committed tree, in empty directories: the
  mbedtls `spdm_dump` is byte for byte 11-17's; the OpenSSL one differs in
  716 bytes, not investigated; the 18 decodes are 11-17's outputs.
- **The readback of #155's description** was one byte longer than the
  file, again the newline the reading adds; the readback now drops it
  before comparing, and the description is identical, 2,591 bytes.
- **The workflow run is `action_required`**, waiting for a maintainer to
  approve it, as GitHub does for a contributor new to a repository. DCO
  passed at once.
- **Candidate 29** stays unsent: it is not prepared, and in a build
  without post-quantum signature algorithms `spdm_emu.h` gives
  `LIBSPDM_MAX_CERT_CHAIN_SIZE` `0x1000`, below the `0xFFFF` it would
  replace, so it needs spdm-emu's nine builds and 39 command lines first.

### Decisions

- **Mine**: 30 over 29 and 23; the description corrected before the
  sign-off, the commit left as prepared; the Day 2 cause corrected in
  place, marked, in all five places.
- **The author's**: the fork, the sign-off, the push's word, the pull
  request.

### Not done, and the reason for each

- **#155**: a maintainer's approval of its workflow run, then the review.
- **#553**: `jyao1`'s second reading.
- **29**: to be prepared and measured on `619fa2b`.
- **32's cause**: not read.
- **#552, 13, 18, 20, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**: as
  before.

## 2026-11-22 · Day 37 · identifiers from memory

From 20:24 here on 2026-11-21, 12:24 UTC, when the author said more had
merged, and asked for it to be confirmed and for the best candidate to be
sent. #553 had merged on 2026-11-19, as signed; spdm-dump #155 had been
approved, and its six checks had passed. Candidate 29 was chosen, measured
on `6c22261` and on #555, read again against its sources, and sent as
#556 at 01:48 on the 22nd, 17:48 UTC on the 21st; its 45 checks passed,
the 18 Windows builds that were not run here among them. The
sign-off, the push's word and the pull request were the author's. Three
findings are worth the five parts, and the first happened three times.

---

### 1. ★ An identifier completed from memory

**Phenomenon.** Recording #155's state, the query for its workflow runs
printed nothing, while the check runs on the same head printed six, all
successful. Earlier, before the push, the freshness check had compared the
file's blob at `main` with an expected value that could not have matched.

**Hypotheses.** 1. #155 has no workflow run: the one that waited for
approval was never started, and the six check runs come from somewhere
else. 2. The query names the head by a value that matches nothing. 3. The
read failed, and the failure went to `/dev/null` with the rest of its
errors.

**Which first, and why.** 2, because it costs one read and it is the only
one whose input was typed rather than copied: `head_sha=50f0667a`. The
check runs had been read by `50f0667`, which GitHub resolves as a prefix;
`head_sha` is compared whole, and GitHub answers a filter that matches
nothing with an empty list, not an error. `.head.sha` gave
`50f06670d2b8…`, and with it the query returns run 44236558968,
*build_CI_test*, started at 13:59:20 UTC on 2026-11-18, success.

**Root cause.** 2. Seven characters came from the record and the eighth
from nowhere. The freshness check's blob had been made the same way: its
seven-character prefix, `ad14c59`, completed to forty from memory. That
one failed closed, since a value that cannot match makes the check say
NOT FRESH, and it was replaced before the push with the value read from
the tree. This one failed open: an empty list reads as "there are none".
A third of the same kind was in this record's first draft: the sentence
on why `git log -S` missed the history in §2 was written from what the
lesson was remembered to say, and, run, it was wrong in its detail.

**Lesson.** ★ **An identifier, a count or a mechanism is data, not
memory: copy it from a tool's output in the same session, or have a tool
resolve it (`rev-parse`, `.head.sha`), and never complete it by hand.**
And an empty result from a filter is an answer only once the same query,
given a value known to exist, returns something.

### 2. A constant's history, read by a substring

**Phenomenon.** Before replacing the buffer's size, its history, with
`git log -S'SPDM_MAX_CERTIFICATE_CHAIN_SIZE'` on the file: `210ce99` and
`45a7001`. Neither chose the size, and the change that bounded it, #469,
for #468, was not in the list.

**Hypotheses.** 1. The bound was set in another file, and this line only
inherited it. 2. `-S` cannot see a change that swaps the name for a longer
one that contains it. 3. #469's change reached the file through a merge
that `git log` simplified away.

**Which first, and why.** 2, because the line names
`SPDM_MAX_CERTIFICATE_CHAIN_SIZE_14` in some versions and the shorter name
in others, and `-S` counts how many times its string occurs: a swap
leaves that count where it was. `-G`, which matches the changed lines
themselves, lists four commits: `210ce99`; `eb42a2e`, 2024-11-15, which
made it `_14`, 0xFFFFFFFF; `80ff9c9`, #469, 2026-01-27, which bounded it
back to 0xFFFF for #468, as four gigabytes cannot be allocated on a
constrained system; and `45a7001`.

**Root cause.** 2. `-S` answers where the number of occurrences changed,
not where the line changed.

**Lesson.** Read a constant's history with `-G` on its line, or `-S` on
each of its spellings, before replacing it, and read the reason of whoever
chose the value it has: here #468's reason became a constraint the change
had to keep, a bound, and a sentence of its message.

### 3. A claim with the coverage of its query

**Phenomenon.** The description's table said each value of
`LIBSPDM_MAX_CERT_CHAIN_SIZE` is above the longest chain in libspdm's
sample keys for its algorithms. A wider search found two of 201,114 and
201,122 bytes, above 0x28000.

**Hypotheses.** 1. The table's numbers are wrong. 2. The search behind
them covered fewer files than the sentence claims. 3. The two files are in
the tree, but no sample program loads them.

**Which first, and why.** 2, because the sentence is universal and was
read off a pattern, so the pattern decides what it covers. It had left
out the `_alias` files. Then 3, by reading the source:
`spdm_responder_spdm.c` loads them when `ALIAS_CERT_CAP` is set.

**Root cause.** 2. Every number was right; the sentence claimed more files
than were searched. It now says "Requester chain", which the search did
cover, and the two files are row 34, an observation not yet run.

**Lesson.** A universal claim inherits the coverage of the query it was
read from: write the query's scope into the sentence, or widen the query
until it covers the sentence.

---

### The rest, briefly

- **A flag with no reason.** The command line of 2026-11-15 carried
  `--other_param OPAQUE_FMT_1`, and the matrix inherited it. Nothing in
  this defect needs it; run again without it, the results are the same,
  and the description's example has none. Every flag in a published
  reproduction needs a reason that applies to it.
- **Applying is not merging.** 29's diff does not apply to #555 with `git
  apply`, whose context lines changed; a three-way cherry-pick does, with
  the tree `git merge-tree` gives, and runs there as it does on `main`.
- **A count that stood.** `test.log` gave 2,819 assertions where the
  description says 2,723: the pattern had also matched the 96 summary
  lines. 2,723 is the suite's total.
- **The 404.** The freshness check read GitHub's "Branch not found" body,
  printed on standard output, as a branch that exists. It failed closed,
  and now requires that message.
- **#553 merged as signed**: `6c22261` has `af38869`'s tree, parent,
  author and message, byte for byte. `jyao1` approved it two minutes
  before, without a comment: the diff reviewed with changes requested,
  now on #554's commit.

### Decisions

- **Mine**: 29 over 23 and 31 to 34; five sentences corrected before the
  sign-off; 34 recorded as an observation, not sent; "nineteenth" in the
  tracker's intro, wrong since 2026-11-18 and never pushed, corrected to
  the count it is now.
- **The author's**: the sign-off, the push's word, the pull request.

### Not done, and the reason for each

- **#556**: the review.
- **#155**: a maintainer's merge.
- **34**: a run with `ALIAS_CERT` and SLH-DSA-256f.
- **The author's repository**: eleven commits ahead of `origin`; pushing
  it is the author's word.
- **32's cause**: not read.
- **#552, 13, 18, 20, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**: as
  before.

## 2026-11-24 · Day 38 · a fix that stayed in its script

From 00:49 here on 2026-11-24, 16:49 UTC on the 23rd, when the author said
more had merged, and asked for it to be confirmed and for the best
candidate to be pushed. #556 had merged on 2026-11-23, as signed.
Candidate 32 was measured first and turned out to be two defects;
candidate 33 was chosen, built, measured with a negative control, read
again against its sources, and sent as `DMTF/SPDM-Responder-Validator`
#245 at 01:34 on the 24th, 17:34 UTC on the 23rd: the first change to
DMTF's conformance suite. Its DCO check passed; its workflow run waits for
a maintainer. The fork, the sign-off, the push's word and the pull request
were the author's. Four findings are worth the five parts, and the first
had been found once before.

---

### 1. ★ A fix that stayed in its script

**Phenomenon.** The freshness check before the push printed
`ok: fork {"message":"Not Found",…}`, and then `FRESH`. The author had not
made the fork yet.

**Hypotheses.** 1. The fork existed, and the body was stale. 2. The check
took any output as the fork's description, and `gh` prints a 404's body
on standard output. 3. The `--jq` filter failed and printed its input.

**Which first, and why.** 2, because the line it printed already said
`Not Found`: the evidence was in the check's own output, and reading it
cost nothing. Run against a repository that does not exist, `gh api`
exits 1 and prints the body on standard output; against one that exists,
0 and the name. The check had asked only whether its `$(…)` was empty.

**Root cause.** 2. On 2026-11-21 the same mechanism, in the branch check
of that day's freshness script, had read a 404 as a branch that exists.
It failed closed then; it was fixed in that script, by requiring the
404's message, and recorded as a sentence about that check. Tonight's
script was written new, and its fork check made the same reading on the
other side: a fork that did not exist read as present, so the check
would have let a push through instead of stopping one. It was caught
because the state was known, no fork, when the check said otherwise.

**Lesson.** ★ **A defect that belongs to a tool's interface (here, where
`gh` puts an error) is fixed once per script, unless it is written down as
a rule about the interface, where the next script is written from.** And a
new check is run first in a state whose answer is known to be no; the
same check, given a value that exists, is its control.

### 2. A self-test that set its own environment

**Phenomenon.** The sign-off check, run once on the real, unsigned commit
before it was handed to the author, expected `Signed-off-by: K <…>`, and
reported the author's own name as the wrong author. Its self-test, run in
the same step, passed all seven of its cases.

**Hypotheses.** 1. The git identity in WSL had changed. 2. The expected
name came from somewhere other than the script's default. 3. The commit
had been made with another identity.

**Which first, and why.** 2: the author line it printed was right, and only
the expected one was strange, so the question was where `K` came from. In
WSL, `$NAME` holds `K`, the same as the hostname and as Windows's
`COMPUTERNAME`.

**Root cause.** 2. The script read `NAME=${NAME:-…}`. The self-test
exported `NAME` itself for its fake identity, so it could never meet the
environment's value. Had the check not been run on the real commit, the
author's correct sign-off would have been refused at the step before the
push.

**Lesson.** A self-test that sets its own inputs proves the logic, not the
deployment. Run each check once on the real object, in the environment it
will run in, and in a state whose right answer is known: here an unsigned
commit, where exactly the two sign-off assertions may fail. And name a
script's variables so that no environment already has them.

### 3. A count that was a diff's, and a reason nobody had measured

**Phenomenon.** Row 33 said that 144 lines of a default run's `test.log`
carry the address; a run has 72. And the reason the change first looked
worth sending, that two runs' `test.log` would then compare equal, was
false, and found false before the change was written.

**Hypotheses.** For the count: 1. the suite's cases had changed since
2026-11-17; 2. 144 counted both sides of a diff. For the reason: 1. the
request carries a fixed context; 2. it carries a random one.

**Which first, and why.** Both by reading one thing each, `grep -c` in one
`test.log` and the line that fills the request, because each settles its
question in one command.

**Root cause.** 2 and 2. `diff | grep -c '^[<>]'` counts each changed line
once from each file, and on 2026-11-17 the number moved from a sentence
about a comparison into a sentence about a run. And the request's
RequesterContext comes from `libspdm_get_random_number` (line 505): the
reason had never been measured; it was the shape the defect suggested.

**Lesson.** A number taken from a comparison names the comparison: write
"144 lines of a diff", or count in one file. And the reason a change is
worth sending is measured like its result, before it is written down.

### 4. A workflow named for what it never did

**Phenomenon.** spdm-emu's workflow *Raw Public Key* is green on `main` as
of 2026-11-23, and its command lines, run here, give 20 records: a PSK
session, exit 0 on both sides, nothing that uses a public key.

**Hypotheses.** 1. The responder never loads its public key, so there is
nothing to authenticate against. 2. The requester never chooses slot 0xFF,
and the flow drops everything that needs a key. 3. The workflow needs a
flag it does not pass.

**Which first, and why.** 2, by changing one thing: the requester given
`--slot_id 0xFF`. If `CHALLENGE` then completes, the responder's side is
provisioned and the gap is the requester's choice; one run, seconds. It
completed, and the run then ended at basic mutual authentication, which
no reading so far had pointed to.

**Root cause.** Two, read after the runs. The requester decides on slot
0xFF from its own default copy of the responder's flags, not from the
flags the responder sent, since `eb42a2e` (2024-11-15); and the
responder's encapsulated flow for basic mutual authentication begins with
`GET_DIGESTS` and slot 0, whatever the requester's slot. How that flow
should go with a raw public key is a question for the specification, so
32 stays recorded.

**Lesson.** A CI job's name is a claim about what it covers: count what it
exercised on the wire before counting it as protection. And when one
change at a time costs seconds, it separates causes that reading would
have merged into one.

---

### The rest, briefly

- **The case numbers** were inferred from the function's case IDs as 6.4
  to 6.11; `test.log` says 6.11 to 6.18. Found by reading the numbers out
  of the runs before writing them.
- **A parser that found nothing** in eight captures: linktype 291 puts a
  four-byte MCTP header before the message-type byte. A count of zero was
  read as the parser's fault rather than as an absence, and the parser was
  calibrated on `GET_VERSION`.
- **One second for a full build, and one error**: the suite's mbedtls
  build compiles 155 small objects, and the "error" was `error.c.o`. Both
  were read in the log before either number was used.
- **A check that printed and did not stop**: the line-length check named an
  85-character line, and the amend went ahead. It now ends the step.
- **The negative control landed**: the lab Responder's inverted byte was on
  the wire in 78 of 78 `CHALLENGE_AUTH`s before the 36 `FAIL` lines were
  read as its effect, and the libspdm file was restored to its blob after
  the build.

### Decisions

- **Mine**: 33 over 32, 34, 31 and #552, with 32 measured first within a
  time limit; the message prints the response's RequesterContext, the value
  the assertion judges, as assertions 2 to 5 print the response's fields;
  no `Fixes:` trailer, because the suite's history has none; the count in
  row 33 corrected in five places, with a mark.
- **The author's**: the fork, the sign-off, the push's word, the pull
  request.

### Not done, and the reason for each

- **#245**: a maintainer's approval of its workflow run, then the review.
- **#155**: a maintainer's merge.
- **32**: what the specification asks of basic mutual authentication with
  a raw public key.
- **34**: a run with `ALIAS_CERT` and SLH-DSA-256f.
- **The author's repository**: fourteen commits ahead of `origin`; pushing
  it is the author's word.
- **#552, 13, 18, 20, 94773, the demo, `c-drills`, Day 17's `TODO(me)`**: as
  before.

## 2026-11-26 · Day 39 · a count that stopped where its run did

From 13:24 here, 05:24 UTC, when the author said a pull request seemed to
have merged, and asked for it to be confirmed and for the best candidate
to be pushed, with anything fixable found on the way recorded. Two had
merged: `DMTF/SPDM-Responder-Validator` #245 on 2026-11-25 and
`DMTF/spdm-dump` #155 that morning, the twentieth and twenty-first.
Candidate 32, recorded on 2026-11-23 as two layers with the second left to
the specification, was measured again on spdm-emu's new `main` and turned
out to be four defects, all in spdm-emu; the specification and libspdm's
own interfaces answer the open question. It went as #559 that afternoon,
and all 45 checks passed; within the hour `jyao1` asked why CI had not
caught it, and whether more such runs should be added. Candidate 36,
found among 34's runs, was measured to four layers in two repositories.
Four findings are worth the five parts.

---

### 1. ★ A count that stopped where its run did

**Phenomenon.** On 2026-11-23 candidate 32 was "two layers": the
requester never chooses slot 0xFF, and with the slot given, basic mutual
authentication ends in an `ERROR`. Measured again today, it is four: the
responder has the first defect's mirror, and behind the second, with
basic mutual authentication turned off, `KEY_EXCHANGE` is answered
`ERROR(Unspecified)` because the responder hands libspdm SlotIDParam 0xFF
where the field is 0xF.

**Hypotheses.** 1. The two pull requests merged since, #555 and the
libspdm update in it, brought the new defects. 2. The 2026-11-23 run
stopped at the first failure, and the count was of what it reached. 3. The
2026-11-23 reading of the code was wrong.

**Which first, and why.** 1, because it has a cheap control: the same
command lines on the binaries built on 2026-11-21, from `498a4b9`'s tree
and libspdm `3f1253d`, before either pull request. If the third defect is
there too, it is older than both.

**Root cause.** 2. The 2026-11-21 binaries fail the same way, 536 messages
and `ERROR(Unspecified)` to `KEY_EXCHANGE`. libspdm printed nothing; a
breakpoint on `libspdm_generate_error_response` named the line that
answers, a check that the Requester's slot is 0xF, and the emulator line
that hands it 0xFF came in with `45a7001` on 2026-09-01. The 2026-11-23
run stopped at `GET_ENCAPSULATED_REQUEST`, so nothing after it was ever
reached, and the count was "what this run reached". The mirror
in the responder cannot show at all while the requester's defect stands,
because no slot 0xFF is chosen that would need it.

**Lesson.** ★ **A run that stops at a failure gives a lower bound on the
defects behind it. Before writing a count, switch off the step it stopped
at, one variable at a time, until the run completes or the stop is
explained; and when the defect is one direction of a symmetric pair, read
the other direction.** The question left to the specification on
2026-11-23 has its answer there, `CHALLENGE` alone is one of the basic
flow's orderings, and in the library, whose encapsulated `CHALLENGE`
takes 0xFF; the new defect's answer was the library's contract,
`keyexlib.h`, which the breakpoint led to in one step.

### 2. ★ A cause that fitted the wire

**Phenomenon.** With `ALIAS_CERT` added to the responder, every run ended
in `80020001` right after the Responder's certificates, with ECDSA P-384,
ML-DSA-87 and SLH-DSA-128f. On the wire, slot 0, which holds the AliasCert
chain, was reported as DeviceCert.

**Hypotheses.** 1. The requester checks slot 0's chain with the model the
wire reports, DeviceCert, and the AliasCert chain fails it. 2. The
requester takes the model from somewhere else, and another chain fails.
3. The sample's alias chains are themselves wrong.

**Which first, and why.** 1, because it fitted the wire and one lab build
could test it: report AliasCert for slot 0 and change nothing else. If 1
were the cause, the runs would pass.

**Root cause.** Not 1. The build put AliasCert on the wire, and every run
failed as before. A Debug build of `main` then named the check, *Hardware
identity OID present in alias leaf certificate*, and the chain, slot 4's,
a DeviceCert chain: libspdm's Requester checks every slot with the one
model `ALIAS_CERT_CAP` gives, where DSP0274 1.4.1 says that with multiple
keys the model in each slot should be evaluated on its own. Corrected in a lab
build, all four algorithms passed their certificates and stopped at
`SET_CERTIFICATE`, which named a third layer, in spdm-emu's requester, and,
for ML-DSA and SLH-DSA, a fourth, in libspdm's sample keys. The report
the wire showed is a defect too; it is not the one the runs stopped at.

**Lesson.** ★ **A cause read from the wire is a hypothesis until a change
to it moves the outcome. When the change lands and the outcome does not
move, the next step is to name the failing check with a tool that prints
it, not to read the wire again for the next candidate.** What made the
first reading persuasive was that the wire did show a real defect. And the
day's first lesson held four times over: each correction let the run reach
its next stop.

### 3. A negative control that swapped a file nothing read

**Phenomenon.** After the change, the responder given another key as the
Requester's public key completed the whole flow, 1,618 messages, exit 0:
a "wrong" key accepted.

**Hypotheses.** 1. The responder does not verify the Requester's
signature, a real defect. 2. The swapped file is not the one the
responder reads. 3. The swap did not land.

**Which first, and why.** 3 was already asserted by the script, the file
differed from the original. 2 before 1, because one `strace` of the run
answers it, where 1 needs the library read.

**Root cause.** 2. The file was chosen from the `ALGORITHMS` line's `Asym`,
`ECDSA_P384`; the Requester signs with `ReqAsym`, `RSAPSS_3072`, and the
responder opens `rsa3072/end_requester.key.pub.der`. Swapping that one, and
seeing the mutated responder open it, the run fails as it should: the
encapsulated `CHALLENGE_AUTH` is answered `ERROR(InvalidResponseCode)`.

**Lesson.** The rule was known, written on 2026-11-03: a mutation is
checked at the program's first observable, not at its input. It was
applied as "the file differs", which is the input. For a file, the first
observable is the program opening it; `strace -e openat` on the mutated
run is that check, and it now runs before a negative result is read.

### 4. An identifier completed from its prefix, a third time

**Phenomenon.** The freshness check written for the push compared the two
changed files' blobs on `main` with two 40-character ids; both had been
completed by hand from the seven characters of a diff header.

**Hypotheses.** 1. The ids were pasted from a tool. 2. They were typed.

**Which first, and why.** Neither needed a hypothesis: `git rev-parse
0ffa9e0:<path>` resolves each in one command, and both differed after the
seventh character.

**Root cause.** 2. The script was written quickly, after a long run of
work, from the diff on screen. The comparison runs only when `main` has
moved, so the wrong ids would have stayed silent until the day it moved,
and then failed closed.

**Lesson.** The rule from 2026-11-21 is that an identifier is copied or
resolved, never completed. What failed is when it is applied: at the end
of writing a script, a `grep -oE '[0-9a-f]{40}'` over it, each id resolved
again by a tool, is the step that makes the rule hold; the ids in this
script now carry the command that produced them.

### The rest, briefly

- **GitHub's search limit** answered half of the duplicate searches with
  its error, which the script printed where a count belonged. Paced, and a
  failed search now counts as a failure, not as zero.
- **A control that did not control the query form.** The duplicate
  searches since 2026-11-24 were date-bounded and their control was not;
  a date-bounded control was added.
- **Command tokens typed from memory**: `--exe_conn VER,CAP,ALGO` for
  candidate 23's control; the requester refused them and exited 1, so
  it failed closed. Re-run with the lists read from `--help`.
- **#245 merged by rebase over #244, on the same file**, so "byte for byte"
  could not be said of it: its patch id is `c1ee40d`'s, and `c1ee40d`
  picked onto the merged commit's parent gives the merged tree exactly.
- **Candidate 23**, re-measured on `0ffa9e0`: unchanged, 570 messages,
  except that the requester now exits 1, which is #553.
- **Candidate 35**, new: the responder reads the same default copy of the
  Requester's flags for `EP_INFO_CAP_SIG`, to decide whether to load the
  Requester's chains. Read, not run, and kept out of 32's change.
- **A decoder that stopped early, read as a run that did.** 34's
  SLH-DSA-256f run given a larger buffer decoded to 106 records; the
  capture holds 178, and `spdm_dump` stops at its 201 KB chain. The rule is
  the project's second: a short decode is not a short handshake. The
  capture's own record count is now printed beside the decoded one.
- **A limit nearly written down as a defect.** Raw public keys with
  ML-DSA-87 failed on `main` and with #559 alike, `CHALLENGE` answered
  `ResponseTooLarge`; the command lines leave out `CHUNK`, and 4,608 bytes
  do not hold an ML-DSA-87 signature. With `CHUNK`, 1,738 messages, exit 0.
- **"Eight days"** between #155's approval and its merge was a subtraction
  of dates; the timestamps give seven and a half.
- **The CI log could not show the change; its timing could.** The *Raw
  Public Key* job prints only the responder's output, the same four lines
  before and after. Its `Emu_Test` step took 5 and 6 s on `main`, the
  step's own `sleep 5s`, and 71 s on #559.

### Decisions

- 32 sent as two commits, the responder's first: the second alone turns
  the workflow red, and the order keeps each commit green.
- 36 recorded, not sent: four layers in two repositories. ② first, to
  libspdm, with a unit test; ① and ③ to spdm-emu after; ④ as a question.
- `jyao1`'s question answered with the command lines measured both ways;
  adding them offered as a third commit or a pull request of its own,
  his choice, as he asked for #553's libspdm update as one of its own.
- This repository not pushed: the author's word.

### Not done, and the reason for each

- The comment for #552 is drafted; posting it is the author's. The reply
  to `jyao1` he posted at 15:27 UTC: the draft, rewritten short and plain
  at his request.
- The CI lines are not added to #559 until `jyao1` says where.
- The Windows builds were not run, as there is no Windows build here, and
  the TPM workflow was not run, as it is not set up here.
- 36's changes are not prepared: ② needs a libspdm unit test, and ④ is
  libspdm's choice between its keys and its code.
- 37 is read and observed, not intervened.
- The C drills stay at 0 of 8: they are the author's.

## 2026-11-27 · Day 40 · a failure taken for the expected one

From 19:00 here, 11:00 UTC, when the author said a maintainer had answered
and taken something in libspdm for himself, and asked for the candidate
best sent now, with a change sent alongside each question, in as many
repositories as it took. `steven-bellock` had opened libspdm #4373 from
#559 and assigned it to himself; `jyao1` had not said where #559's tests
should go. Candidate 36 went as two issues and three pull requests in two
repositories, and #559's tests as its third commit, every check passing on
each. Asked afterwards whether the change went the wrong way, it was read
again from four sides: it held, and two of its descriptions had left
something out. At 15:07 UTC `steven-bellock` typed #4374 a bug and
assigned it to the author. Four findings are worth the five parts.

---

### 1. ★ A failure taken for the expected one

**Phenomenon.** The lines drafted on 2026-11-26 for #559's tests, read
again to be committed, judged the runs that must fail by the requester's
exit status: given a public key that is not the peer's, the requester
exits 1. The same day two of this project's own controls failed as
expected: the negative lines cut out of the CI step and run on `main`, which
stopped in 2 s, and the changed case 30 run against `main`'s library.

**Hypotheses.** 1. The failures are the ones meant: authentication refused,
the test's assertion. 2. They are other failures with the same status: a
requester that never connects, a program not found, a binary that is not
the test. 3. Some of each.

**Which first, and why.** 2, because each has a check that separates it
from 1 in seconds: the line run with no responder at all, and each
control's trace and log, which say where it stopped.

**Root cause.** 2, three times. With no responder the requester prints
`Connect Error - 6f` and exits 1, and the drafted line passes. The control
cut from the step had lost the step's first `cd`, so it stopped because the
programs were not there. And the unit-test control ran
`test_spdm_requester_get_certificate`, a fuzz harness that exits 1 without
an input file; libspdm's unit tests are in `test_spdm_requester`. The lines
sent require the failure in `do_authentication_via_spdm`, and the
no-responder run now fails them at that check; both controls were run
again and fail where they should: on `main` the wrong key is accepted and
the line says so, and case 30 stops at its slot 1 step.

**Lesson.** ★ **A negative result names where it failed.** "It failed" is
satisfied by every way of failing, so a run that must fail is judged by the
function, the line or the case that failed, and a control that fails as
expected is read as closely as a run that passes: its trace, then its log.
It is the project's second rule, that an exit status is not a verdict,
applied to the runs meant to fail, where it is easiest to forget; one of
the three was in a line other people will maintain.

### 2. ★ A test that set a value nothing read

**Phenomenon.** With #4376's change, libspdm's existing
`req_get_certificate_case30` failed in its sub case 2, at the leaf
certificate's hardware identity OID.

**Hypotheses.** 1. The change is wrong: it rejects a chain the Requester
should accept. 2. The sub case sets up something the change now reads and
the old code ignored.

**Which first, and why.** 2, because reading the sub case's setup answers
it, and 1 would need the specification read against that setup anyway.

**Root cause.** 2. The sub case had the Responder report the AliasCert
model without `ALIAS_CERT_CAP` and send the DeviceCert chain, and DSP0274
1.4.1 forbids the AliasCert model without `ALIAS_CERT_CAP` (Table 15). It
passed because the model it set was recorded and never used; with the
change, the DeviceCert leaf, which carries the OID, is held to the
AliasCert rule. The sub case now sets the bit and sends the AliasCert
chain, and then, the bit still set, gets a DeviceCert chain from slot 1,
the case #4376 fixes; against `main`'s library it fails at that step only.

**Lesson.** When a change makes code read a value it ignored, the tests
that set that value are its first readers, and one that fails is checked
against the specification before either it or the change is altered: a
legal setup that fails is a regression, an illegal one a test that never
tested what it set. The description says which, so that a reviewer does
not have to find out.

### 3. ★ A description that covered two values of four

**Phenomenon.** After the five were sent, the author asked whether the
change went the wrong way. It held; but #4376's description spoke of the
DeviceCert and AliasCert models, and the change reaches a third.

**Hypotheses.** 1. A GenericCert slot is checked as before. 2. It is now
checked with the GenericCert model, under other rules.

**Which first, and why.** Read first where the model is used,
`libspdm_x509_common_certificate_check()`, then call it: which rules apply
is cheap to confirm with a call, and a reading alone had already missed it.

**Root cause.** 2. The check now takes the slot's recorded model, which can
be any value of Table 42; in slots 1 to 7, GenericCert, under which some
fields of the leaf may be empty and, as with DeviceCert, the leaf may carry
the hardware identity OID. Before, those slots were held to the model of
`ALIAS_CERT_CAP`. `SET_CERTIFICATE` already checks a GenericCert chain that
way, and DSP0274 1.4.1 leaves the contents of such certificates outside its
scope (paragraph 130); in a lab copy of case 85 a DeviceCert chain in a
GenericCert slot passes, with `ALIAS_CERT_CAP` set and clear. The same
reading found a sentence of #560's that said "read, not run"; run, it is 12
messages and `80020001` after slot 1's `CERTIFICATE`, in four builds alike.
Both descriptions were edited at 14:29 UTC, before anyone had responded.

**Lesson.** ★ **Checking each sentence finds the false ones, not the missing
ones.** When a change replaces one global value with one per item, its
description takes the values the item can have from the type that defines
them and says what each now gets; here that is Table 42's four, and the
description had two. The question that found the gap was not "is each claim
true" but "what else does this reach".

### 4. A shell remembered

**Phenomenon.** The simulation of #559's step ran under `bash -eo pipefail`.

**Hypotheses.** 1. That is how GitHub runs a step. 2. That is how it runs
one that says `shell: bash`, and one that says nothing runs otherwise.

**Which first, and why.** Neither needed testing: #559's own job log prints
the shell.

**Root cause.** 2. The log says `shell: /usr/bin/bash -e {0}`: no
`pipefail`, which comes, with `--noprofile --norc`, only with an explicit
`shell: bash`. The simulation was run again under `bash -e`, with a
stand-in for the runner's `netstat`, which WSL lacks.

**Lesson.** The environment of a simulated step is read from a real run of
it, from the first lines the runner prints, not recalled: the rule of
2026-11-26's command tokens, one level down.

### The rest, briefly

- **An exit status read after a substitution.** A script printed each test
  binary's status with `$?` after a `$(basename …)`, so it printed 0 for
  every one; caught where `FAILED` stood beside `rc=0`. The status is now
  stored on the run's own line.
- **`cd D && a & b & c & wait`**: `&&` binds tighter than `&`, so only `a`
  ran in `D`, and two watchers of CI ran in this repository and wrote two
  logs here, which git ignored. Deleted; each job now has its own
  `( cd D && … ) &`.
- **An exit status through two shells.** `verify_repo.sh`, run from
  PowerShell as `wsl -- bash -lc '…; echo "rc=$?"'`, printed `rc=0` above
  its own *checks failed*, and the same line around `false` prints `rc=0`
  too. The rule of 2026-10-19, that a command line through two shells goes
  in a script file, had not been followed; the banner was read before the
  number, and from a script the status is read on its own line.
- **A prediction not checked against the change.** I told the author that
  editing a description notifies no one; the edit to #560 put
  `DMTF/libspdm#4376` in it for the first time, which added a
  cross-reference to #4376's timeline. Harmless, and the two now link both
  ways; before an edit, its references are compared old and new.
- **References in order.** Five items that cite each other cannot all cite
  numbers that exist: the issues went first, then the spdm-emu change, then
  the libspdm ones, each text citing only numbers already given.
- **Yesterday's rule, applied.** SLH-DSA-SHA2-256f's runs decode to 106
  records, where `spdm_dump` stops at the 201 KB chain; the captures hold
  2,140 and 3,178, counted from the files.
- **A watch on the eight items**, polling every ten minutes, found
  `steven-bellock`'s triage of #4374 at 15:08 UTC, a minute after it.

### Decisions

- 36 sent as three changes, each correct and mergeable alone, the libspdm
  ones each after an issue: the author's rule that a change goes with its
  question. A question whose answer decides the code, #552's, stays one.
- #559's tests added as a third commit before `jyao1` had chosen; the
  comment offers to move them.
- #4373 left to `steven-bellock`, who assigned it to himself; #559 does not
  depend on it.
- 36's fifth layer left as it is and named in #560: which way to fix it is
  spdm-emu's choice.
- The two descriptions edited rather than commented on: nobody had
  responded, and an edit keeps one description whole.
- Nothing new sent until the five are reviewed.
- This repository not pushed: the author's word.

### Not done, and the reason for each

- No workflow of spdm-emu sets `ALIAS_CERT`, so #560's checks do not reach
  the change; a command line for it can come with the libspdm update that
  has #4376.
- The sample verification callback's change is built, not run:
  `test_spdm_sample` fails on `main` too, without `dice_cert/`.
- The Windows builds and the TPM workflow were not run, as neither is set
  up here.
- 34 waits behind 36; 35, 31, 13, 18, 20 and 94773 are as recorded.
- The C drills stay at 0 of 8: they are the author's.

## 2026-11-30 · Day 41 · a value with six homes

From 19:30 here, 11:30 UTC, when the author said that some of the changes
had merged and that a maintainer had answered on #4377, and asked whether
the question was the one this project had left to the maintainers. Three
had merged overnight, #4376, #559 and #560, each as sent. `jyao1` approved
#4377 and asked whether to enlarge the SLH-DSA value of
`LIBSPDM_MAX_CERT_CHAIN_SIZE`, and for an issue and a pull request: candidate
34. Measured first, it went that evening as libspdm #4381 and #4382, with a
reply on #4377. Three findings are worth the five parts.

---

### 1. ★ Rebuilt is not changed

**Phenomenon.** In spdm-emu's default build, libspdm's `spdm_lib_config.h`
swapped for the change's and `make` run again rebuilt 347 objects, and both
programs came out byte-identical to the build before. libspdm's own build
did the same: 607 objects rebuilt, 80 test executables identical.

**Hypotheses.** 1. The swap did not take: a stale header, or a build that
did not read it. 2. The value is compiled out in this configuration. 3. The
programs differ, and the comparison cannot see it.

**Which first, and why.** 1 and 3, because each has a check that takes
seconds: each requester prints in its `--help` the value it was built with,
and the same comparison in a build with transcript data, where the value is
used, must say the programs differ.

**Root cause.** 2. libspdm defines the macro only with
`LIBSPDM_RECORD_TRANSCRIPT_DATA_SUPPORT`, since `f0950fc8`; without it,
spdm-emu's requester reads spdm-emu's own copy, in `spdm_emu.h`. With
transcript data the two builds differ, and the requester prints 262,144
where it printed 163,840; with spdm-emu's copy changed instead, the default
build prints 262,144. So the run `jyao1` quoted changes only with
spdm-emu's two lines, and #4381 says so.

**Lesson.** ★ **`make` measures timestamps, not content.** "This change does
nothing here" is shown by bytes, beside a configuration where the same
comparison must differ. And a value defined in several places is changed
where the failing build reads it: which definition a build uses is asked of
the build before the file is chosen.

### 2. ★ A stop after a fix

**Phenomenon.** With transcript data and the change, the run with
`ALIAS_CERT` and SLH-DSA-SHA2-256f stopped at 108 messages instead of 86:
slot 0's chain arrived, and the Responder answered slot 4's
`GET_CERTIFICATE` with `ERROR(Unspecified)`.

**Hypotheses.** 1. The change is incomplete: another buffer sized by the
value. 2. The second chain overflows something else, the transcript. 3.
Something about slot 4 itself, as in 37.

**Which first, and why.** Two runs separate the three: the same flow
without `ALIAS_CERT`, before and after, where slots 0 and 4 hold
150,832-byte chains; and a Debug build of the changed Responder, 74
seconds, which names the call that fails.

**Root cause.** 2, and it was there before the change. The Debug Responder
prints `libspdm_append_managed_buffer 0x24d74 fail, rest 0xef66 only`:
`message_b`, sized for the digests and one chain, holds slot 0's 201,442
bytes and cannot take slot 4's 150,900. Without `ALIAS_CERT` the flow stops
at the same request after 82 messages, before and after. It is candidate
38, and #4382's description says where the run now stops and why.

**Lesson.** A fix that moves a failure later is read at the new stop, and
the case the fix does not touch is run before and after it: here that
showed the stop was older than the change. Left unexplained, a later stop
reads as the change failing, to a reviewer as much as to me.

### 3. A negative that tested nothing

**Phenomenon.** The checker for the author's signed commit was given four
negatives before use, and one of them, a signed commit whose message had
been edited, printed `SIGNED OK`.

**Hypotheses.** 1. The checker does not compare the message. 2. The edit did
not change the message.

**Which first, and why.** 2: a count printed beside it said the edited word
occurred 0 times in the message.

**Root cause.** 2. The edit replaced `byte-identical`, a word of the pull
request's description, not of the commit message. Redone with an edit
asserted to change its input, `0x40000` to `0x40001`, the checker says
`NOT OK` and prints the line.

**Lesson.** 2026-09-30's rule, that a self-test shows each mutation changed
its input, was known and not applied to a checker of my own; a printed
count caught it, and only because it was read. The assertion belongs in the
harness, before the mutated case runs: the first version would have kept a
checker never shown to read the message.

### The rest, briefly

- **A question mark.** The author asked whether `jyao1`'s *"Should we…?"*
  could be a test. Read against his record: the value is his own,
  `8f053cb4`; on #559 he asked *"Should we add more raw-pub-key-test in
  CI?"* and merged the tests that answered it; on #553 he disagreed with
  `CHANGES_REQUESTED`, not with a question; and here he approved #4377 in
  the same minute and asked for an issue and a pull request. A request,
  answered with the numbers and two alternatives, so that "no" or another
  value costs him one line.
- **Counts from the file.** The captures were counted record by record from
  the pcap: `spdm_dump`, built with the same 0x28000, stops at the same
  chains.
- **Three events after a watch was stopped.** On 2026-11-27, between 15:10
  and 15:44 UTC, `steven-bellock` renamed #4377, assigned #4375 to the
  author and approved #4376; that day's record said "#4375 not yet".
  Corrected; #4377's new title says libspdm's titles carry no component.
- **A red check read before it was believed.** One of #4382's 56 checks
  failed, CIFuzz's *Fuzzing*. Its log: in *Build Fuzzers*, the OSS-Fuzz
  image's `apt-get update` could not reach Ubuntu's archive, exit code 100,
  before libspdm was compiled; the fuzzers never ran. Not re-run, as only
  libspdm's maintainers can, and not retriggered by a push.
- **An output with its head missing.** The unit tests' task output began
  mid-line; the run's own logs held the rest: both builds, 80 hashes each,
  and the one "error" in them a file named `error.c.o`.

### Decisions

- 34 sent as one issue and one pull request, with a reply: what `jyao1`
  asked for. The author's concern was the number of pull requests, so
  spdm-emu's two lines and spdm-dump's copy are named in the issue, to
  follow the value agreed.
- 0x40000, which Tier 2 already builds and which leaves 60,922 bytes;
  0x32000, and a larger value for the two 256f sets only, are offered.
- The unit tests' copies left at 0x28000: no unit test reads an SLH-DSA
  AliasCert chain.
- 38 and 39 recorded, not sent.
- This repository not pushed: the author's word.

### Not done, and the reason for each

- spdm-emu's change, `3fe03c6`, waits for the value, and spdm-dump's copy
  with it.
- 38: whether `message_b` should hold every slot's chain is libspdm's design
  to judge. 39 has not been read.
- No Windows build was run, as none is set up here; #4382's checks run them.
- The C drills stay at 0 of 8: they are the author's.

## 2026-12-01 · Day 42 · a stand-in for a platform

From 23:57 here on 11-30, 15:57 UTC, when the author asked whether the issue
and pull request sent that evening had been merged, assigned or answered,
and whether spdm-emu's and spdm-dump's copies of the value could follow.
#4377 had merged, the twenty-fifth. `jyao1` had approved #4382, and a second
reviewer asked whether the unit tests' copies should change too. Measured,
a second version of #4382 and the two follow-ups went shortly before 01:00
here; three Windows jobs rejected the second version within three minutes,
and a third, the first again, went at 01:21 with a correction. Three
findings are worth the five parts.

---

### 1. ★★ A stand-in stated as the platform

**Phenomenon.** #4382's second version set the unit tests' copies to
0x40000, and went with a reply saying the unit tests "still pass with a 1
MiB stack, MSVC's default". Within three minutes three of tier 1's Windows
jobs, the OpenSSL Debug builds of `windows-x64-vs`, `windows-ia32-vs` and
`windows-x64-clang`, stopped in *Test Requester* with
`EXCEPTION_STACK_OVERFLOW` in `req_get_certificate_case12`. The author saw
them before the watch reported them.

**Hypotheses.** 1. The jobs failed for a reason of their own. 2. On Windows
the deepest case needs more than 1 MiB, where on Linux with GCC it needed
788 KiB. 3. Something else in the second version: its two copyright lines.

**Which first, and why.** 1 and 3 by comparison, because it was free: the
same three jobs were green on the first version and on `main` after #4377,
whose sample keys the second version sits on; the second version differs
from that `main` in the copies and two comment lines, and the comment lines
had changed no byte in four builds. Then 2 from the job log, which names
the case: the one the Linux bisection had named. The third version, on the
same `main`, passed all three.

**Root cause.** 2. The number was measured on Linux with GCC, `ulimit -s
1024` and the peak of the stack mapping: true for that compiler. The Windows
Debug builds use more stack on the same path, and the reply turned the
stand-in into a statement about MSVC. Their Release builds, MinGW's Debug
build and every mbedtls build passed.

**Lesson.** ★★ **A number measured on a stand-in carries its scope in the
text**, and a claim about a platform this lab cannot run waits for that
platform's checks or says that it is unmeasured there. When a change grows
the stack everywhere, its margin is decided on the tightest platform the
target's CI runs, and that platform was not here. The fallback had been
named before the push and was taken within the half hour; the correction
stands beside the claim it corrects.

### 2. ★ The target's own checks, run again when a change grows

**Phenomenon.** In the lab, libspdm's `check_copyright_date.sh` failed on
the second version: line 3 of two of the unit tests' headers said
2021-2025.

**Hypotheses.** 1. The script needs history the lab worktree does not
have. 2. A rule the first version never met, as its files already said
2026.

**Which first, and why.** The script, 30 lines, read first: it lists the
files changed since `origin/main` and wants the current year on line 3 of
each C file under `include/`, `library/` and the unit tests.

**Root cause.** 2. The first version changed `spdm_lib_config.h`, which
said 2021-2026, and the changelog, which is not C; the copies under
`fuzzing` and `test_size` said 2021-2025. Made 2021-2026, as upstream
writes it; every test executable of four builds was byte-identical across
the edit, and the third version, which leaves those files alone, does not
need it.

**Lesson.** A change that grows to new files runs the target's own checks
again: the first version's green said nothing about the second's files.
In the lab it cost seconds; on the pull request it would have been one more
red check in front of the reviewers.

### 3. A no-op predicted from another build's premise

**Phenomenon.** spdm-dump's mbedtls `spdm_dump` changed bytes with the
two-line change, where I had predicted it byte-identical, because "mbedtls
has no post-quantum algorithms".

**Hypotheses.** 1. Build noise: a timestamp or a path. 2. The block's
SLH-DSA branch is taken with mbedtls too.

**Which first, and why.** 1, by a rebuild with nothing changed, which gave
both builds' bytes again; then 2, by a probe compiled with the target's own
flags.

**Root cause.** 2. spdm-dump's build compiles every post-quantum macro as 1
whatever the crypto library; libspdm's own mbedtls build sets them to 0,
which is why its unit tests read 0x1000 and its 80 test executables did not
change. The premise was true of one build and was carried to another.

**Lesson.** "No change here" is measured per build, and its premise probed
with that build's flags. Measured, it became a better fact for the
description: both of spdm-dump's builds stopped at record 106, and both now
decode all 3,178 records.

### The rest, briefly

- **A mechanism left out.** A draft of #4382's description said the
  deepest case's third chain buffer was in the test's receive function. Its
  declarations there belong to cases 0x11 and 0x12, though a frame holds
  them whatever case runs, and a size derived from the value is another
  candidate; nothing measured which. The sentence came out, and the
  description says what was measured: the case, and the peak before and
  after. Finding 1 is the same lesson from the other side.
- **The deepest case before the change, checked.** The source reversed in
  the same tree and the stack shrunk to 480 KiB: `req_get_certificate_case12`
  failed there too, and the second version rebuilt byte for byte afterwards.
- **Eleven links that pointed nowhere.** Nine section links written on
  11-30 began with `##`, as rec41's constant held the `#`; two of RUNBOOK's
  contents links were older. Found by a check of the 233 same-file links,
  written today, against the ids GitHub renders; fixed in a commit of their
  own. `verify_repo.sh` has no such check: offered, not added.
- **A count that stopped in October.** `docs/limitations.md` §2 said "six
  upstream changes, four of them merged, and one issue", written on
  2026-10-13. Day 24 corrected the README's twin and §6, not this one; and
  §6's chronology had not been given 11-30's merges. Now twenty-nine,
  twenty-five and nine.
- **A seventh home for the value.** SPDM-Responder-Validator's
  `spdm_responder_test.h`, found by searching every DMTF repository's `main`
  for the macro, where 11-30's list had come from the repositories at hand.
  Candidate 40.
- **A rebase to keep a message true.** The first version's message gave the
  chain sizes before #4377; on the new `main` they are 201,146 and 201,154,
  so the later versions were rebased and say so.
- **Noise named.** Two runs of the fuzzing seed replay differ in the
  RequesterNonce and the hashes made from it; `test_crypt` prints nothing in
  a Release build.
- **`spdm_dump` exits 0 at a chain it cannot hold.** 106 of 3,178 records,
  and #156's description says so.

### Decisions

- The second reviewer's suggestion taken with its cost measured, and
  returned when Windows refused it. The correction offers what would let the
  copies follow, the unit tests' chain buffers off the stack, as a pull
  request of its own: the tests' structure is the maintainers' to choose.
- The follow-ups sent now: `jyao1` approved the value, and the second
  reviewer's question extended it. If `steven-bellock` asks for another
  value, each changes in two lines.
- Candidate 40 recorded, not sent.
- The link fixes committed on their own; a link check for `verify_repo.sh`
  offered.
- This repository not pushed: the author's word.

### Not done, and the reason for each

- Candidate 40: whether the suite negotiates SLH-DSA has not been read.
- spdm-emu's libspdm is still `6216105`, without #4376 or #4377; its update
  is a pull request of its own, as #554 was.
- No Windows compiler is set up here: tier 1's Windows jobs are this lab's
  only measurement of that platform, and the reply should have said so.
- The C drills stay at 0 of 8: they are the author's.

## 2026-12-03 · Day 43 · the same count, a different failure

From 00:07 here, 16:07 UTC on 12-02, when the author asked what had merged
and for the candidate best sent now. #4382 had merged on 12-01, as sent, the
twenty-sixth, and #561 and #156 had been approved. Candidate 40 was
measured in fourteen conformance runs and went to the suite as #247 at
00:56 here. Its checks waited eight minutes on an incident at GitHub, and
by 01:18 all six had passed; they build the suite and run no Responder.
Three findings are worth the five parts.

---

### 1. ★★ The same count, a different failure

**Phenomenon.** With the AliasCert chain in slot 0, cases 6.12 and 6.13 had
one FAIL each before the change, "response signature", and one FAIL each
after it, in the same words. By their verdict counts only the PASS had
moved, from 7 to 55.

**Hypotheses.** 1. One failure, reached later because more checks ran
before it. 2. Two failures: the one before is the change's, and the one
after another's, which the first had hidden. 3. Noise between runs.

**Which first, and why.** 3 first, because it decides whether 7 against 55
means anything, and it was already measured: two runs of the Responder's
defaults on each side gave the same `test.log`, RequesterContext values
masked. Then 1 against 2 from the log itself, which names the slot before
each slot's checks: before, the FAIL is slot 0's first check and the case
stops; after, slot 0 passes and the FAIL is at slot 4, where the run
without `ALIAS_CERT` fails too.

**Root cause.** 2. Case 6's setup fetches each slot's chain into the
suite's buffer and does not read the status. A case that does not fetch it
again hands that buffer to libspdm as the peer's chain, without reading
that result either, and checks the signature against it. Slot 0's chain
had not fit, so a correct signature failed, and the case's stop at its
first FAIL kept slot 4's own failure out of sight.

**Lesson.** ★★ **Compare failures by where they are, not by how many.** A
count that stays the same across a change can be one failure fixed and
another uncovered, and a test that stops at its first FAIL shows only one
of them. And a FAIL from a conformance suite says something about the
device only once the suite's own steps are known to have worked; here one
had not, which is candidate 41.

### 2. ★ A candidate held on one question

**Phenomenon.** Candidate 40 had stood since 11-30 as "read, not run", on
one question: whether the suite negotiates SLH-DSA at all.

**Hypotheses.** 1. It offers classical algorithms only, so the value's
SLH-DSA tier is compiled and never reached by a chain that long. 2. It
offers SLH-DSA, and a long chain fails somewhere else first, in its message
buffer, 0x28000 too. 3. The chain buffer is the first thing to fail.

**Which first, and why.** 1, by reading what each group's setup asks for,
which took seconds: groups 4 to 16 offer all three ML-DSA and all twelve
SLH-DSA sets. Then which value each build sees, by a probe compiled with
the suite's own flags rather than by following two headers' `#ifndef`
chains: since the suite took libspdm with #4382 its value depends on the
build, 0x28000 without transcript data and 0x40000 with it. Only then the
fourteen runs, with the controls chosen before any was read: the CI's own
configuration twice on each side, a chain that fits, and ML-DSA-87.

**Root cause.** 3, measured. 2 is there as well, for 5.7 and 5.9 only,
before and after the change: candidate 42.

**Lesson.** The question that can make a run pointless goes first, answered
by the cheapest instrument that answers it; and the controls that could
void a run are named before its result is read, so the result cannot pick
them.

### 3. A check that failed for its own reason

**Phenomenon.** A one-line check that the build script carried no carriage
return, `tr -d "\r" < f | cmp - f` given to `wsl -- bash -c` from
PowerShell, printed `differ: byte 6, line 1`.

**Hypotheses.** 1. The file has CRLF line ends, as the Write tool's files
had on 09-01. 2. The check is broken.

**Which first, and why.** Where it failed, first: byte 6 of
`#!/usr/bin/env` is an `r`, not a line end, so 2 was the likelier. Then the
count with Git Bash, `tr -cd '\r' | wc -c`: no carriage return in any of
the scripts.

**Root cause.** 2. Through PowerShell and `wsl.exe`, `"\r"` reached `tr` as
`r`: the check deleted every letter r and compared. It is the fourth time
this shape has bitten here, and the rule against an inline `bash -c` with a
quote or a backslash was known; this check looked too small for it.

**Lesson.** A failed check is first a question about the check, and its
coordinates often answer it: byte 6 is not a line end. And a rule with an
exception for small commands is broken at the exception: a check of a check
goes through a script file like everything else.

### The rest, briefly

- **The stack, stated with its scope.** Day 42's lesson, applied: frames
  per compiler, the peak on Linux, MSVC named as not measured, and the fact
  that spdm-emu's Windows jobs run the sample. What Windows does is left to
  its jobs.
- **A link that would have pointed into the wrong repository.** A draft of
  #247's description wrote `#4382` bare; in the suite's repository GitHub
  would have linked the suite's own #4382. Written `DMTF/libspdm#4382`, and
  the description checked for bare references before it went.
- **A sentence that would have said too much.** "Each case offers every
  ML-DSA and SLH-DSA set" became "test groups 4 to 16" once counted: 1 and 2
  negotiate no algorithm.
- **An empty result read with a control, and what the control proved.**
  The first read-back found no check on #247's head; #245's head, queried
  the same way, returned two check suites, and GitHub's status page had
  reported an incident with webhooks and Actions since 16:26 UTC, Actions
  in a major outage since 16:50. The checks came at 17:04 and had all
  passed by 17:18, while the list of Actions runs still showed none for
  #247; it showed the run by 18:59. #245's run, nine days old, had shown
  that the query works, not that the list was current.
- **#4382 merged byte for byte.** Its merged commit is `169fc97` in tree,
  parent, author and message; only the committer differs.
- **A list in the upstream records that had stopped.** The intro's note of
  which rows changed when stopped at 11-27, and 11-30's two records were
  missing from it; both added, from their commits' diffs.
- **libspdm 4.0.0 is being prepared upstream**, #4390, open; this
  project's pins name 4.0.0-rc.

### Decisions

- Candidate 40 sent now: the last copy of a value three repositories had
  accepted, measured to be a defect rather than a tidy-up.
- Candidate 41 recorded, not sent: a small change, held until #247 is
  answered.
- Candidate 42 recorded, not read.
- Nothing re-triggered on #247 from this side: the outage was GitHub's.
- This repository not pushed: the author's word.

### Not done, and the reason for each

- 41's change and 42's reading: one change at a time to the suite.
- MSVC: no Windows compiler is set up here.
- Re-pinning to libspdm 4.0.0: not tagged yet, and a decision of its own,
  with an ADR.
- The C drills stay at 0 of 8: they are the author's.

## 2026-12-03 · Day 44 · the summaries agreed

From 05:13 here, 21:13 UTC on 12-02, when the author asked for candidate 39
to be dug to its root and sent, and for whatever else turned up on the way
to be recorded. 39 was read to one function, measured, and went to libspdm
as #4398 and #4399 at 12:15 and 12:27 here; its 57 checks had passed by
12:50, and none of them runs its two new cases where the defect is. At
10:53 libspdm 4.0.0 had been released, and at 10:03–10:04 #247, #561 and
#156 had been merged; both were read only while these records were written.
Four findings are worth the five parts.

---

### 1. ★★ The summaries agreed, and the verifications had failed

**Phenomenon.** With only the Requester's half of 39's change, a Release run
of spdm-emu with ML-DSA-87 ended with both programs at exit 0, 2,632
messages, and the code sequence of the full change, `c69810f31ea0`.

**Hypotheses.** 1. The Responder's half is not needed: the default flow never
reaches its branch. 2. The branch is reached and fails, somewhere the
summaries do not look. 3. It fails, and the flow retries and succeeds.

**Which first, and why.** 1, because it decides whether the change needs its
second half at all, and a Debug build answers it, since there the defect is
an assert and not a return value: the batch ran its Debug pairs first, and
the half change's Debug Responder stopped at `libspdm_crypt_cert.c` 272, so
the branch is reached. Then 2 against 3, from the Requester's log, which had
four lines `libspdm_get_endpoint_info - 8001000a`, `ERROR_PEER`, and from the
capture: the one rejection in the clear is a `CHUNK_SEND_ACK` whose 12 bytes
end in `14 7f 09 00`, `ERROR(InvalidResponseCode)`, where the full change's
16 bytes end in an `ENCAPSULATED_RESPONSE_ACK`.

**Root cause.** 2. The Responder's answer to a chunked request travels inside
the last `CHUNK_SEND_ACK`, so a sequence of message codes sees `0x05` either
way, and the other three rejections were inside the session. spdm-emu prints
a failed encapsulated request and goes on, candidate 43, so the exit status
stays 0.

**Lesson.** ★★ An exit status, a message count and a code sequence are
summaries, and each answers a narrower question than "did every
verification pass". Red line 2 named three; this is a fourth. The question
is answered by content: decode the message the summary flattens, read the
error lines, or make the build loud, as Debug did. And a unit case aimed at
one half, case 11 here, catches what an end-to-end summary cannot.

### 2. ★ A green that could not have been red

**Phenomenon.** #4399's 57 checks passed, and tier 1 has a job built with
transcript data, `config-record-transcript`.

**Hypotheses.** 1. That job ran the two new cases with transcript data and
they passed: the checks confirm the fix. 2. It ran them and they were
skipped. 3. It did not build them.

**Which first, and why.** The logs rather than the summary: for each of the
45 jobs, what the two cases printed, with the same file's old case 1 as the
control that the reading works. The same question had been asked earlier of
a sentence drafted for the pull request, that no sanitizer job reaches this
path: tier 2's `configs` job builds `config-record-transcript-openssl` under
clang's sanitizers every night, read from the workflow before the sentence
went anywhere.

**Root cause.** 2. The job builds with Mbed TLS, for which libspdm's CMake
turns every post-quantum algorithm off, so the cases skip; the 18 jobs that
ran them have no transcript data, where they pass without the change too.

**Lesson.** A check proves only what it could have failed on. Before a green
is cited, what each job ran is read from its log, and the question is
whether it would have been red without the change. A claim about someone
else's CI is read from their workflow, not inferred from its job names.

### 3. A job that never started

**Phenomenon.** The unit-test matrix, started with `setsid nohup … &` inside a
`wsl` call, had after 16 minutes written a 0-byte log and no output
directory, while the task waiting for it was still waiting.

**Hypotheses.** 1. It runs, and its output is buffered. 2. It died at once,
when the `wsl` call returned. 3. It never started: a wrong path.

**Which first, and why.** The first observable, which should have been read
in the first minute: the script prints its start line before anything else,
and there was none.

**Root cause.** 2. A process detached inside a `wsl` invocation does not
outlive the invocation's return here; the waiter was waiting on a file
nothing would write. Run instead in the foreground of a background task, the
matrix printed its start line within seconds.

**Lesson.** "Started" means a fork succeeded, not that the work runs. The
first thing a job prints is read within a minute, before anyone waits on its
last.

### 4. A sentence four records walked past

**Phenomenon.** Writing today's counts, the README's first screen named #559,
#560, #4376 and #4377 as merged and, a paragraph later, as in review, and it
described none of #4382, #561, #156 and #247.

**Hypotheses.** 1. The paragraph holds one state in two places, and only one
was updated. 2. Each record edited the items that moved and the counts,
which can be checked, and did not re-read the prose around them.

**Which first, and why.** `git log -L` over the paragraph: the merged list and
its number changed with every record since 11-30; the "In review" sentence
last changed on 11-27.

**Root cause.** Both: one state written twice, and four records since 11-30
that each changed only what had moved, by exact-match edits. Nothing checks
that a change is not in both lists.

**Lesson.** A list of states is rewritten whole when any item changes state,
and read once in full afterwards.

### The rest, briefly

- **A gate that counted lines.** The private-material gate counted matching
  lines, and RUNBOOK's status cells are single lines of tens of kilobytes,
  so any edit re-adds a whole cell and the gate fired on what the cell
  already held. It now counts occurrences term by term, takes as private
  only the notes' tokens that no tracked file contains, and was shown to
  fail on a planted token.
- **Short shas, again.** The first read-back of the three merges reported
  every field of all three as different: the sent commits had been looked
  up by 7-character shas in an API that takes full ones, and three 404s were
  compared as data. Everything different, in the same way, was the tell.
  Taken from the API, all three match.
- **A prediction that did not happen.** Pushing a commit that says
  `Fix #4398.` to the fork added nothing to #4398's timeline; only the pull
  request's cross-reference did. Said so at the time.
- **A suspicion dismissed by history.** e7c879b freed a provisioned PQC key
  only for slot 0xFF, where this function's slot is 0xF; `git log -S` showed
  that e7109d15, #3701, had made it 0xF in July.
- **An observation fixed upstream before it was recorded.** `cc8df8b`, for
  `steven-bellock`'s own #4394, removed `test_spdm_sample.c`'s 0x2000
  definition, seen here on 12-01 and never written into the records.
- **#247's stack on Windows**, left on 12-02 to spdm-emu's Windows jobs:
  they ran the sample with it on `0fbe55a`, in Release, and passed. Debug
  with MSVC is run by no one.
- **One failed job on spdm-emu's `main`**, in `actions/checkout`, fetching a
  third-party submodule before anything was compiled.

### Decisions

- 39 sent as an issue and a pull request, its unit cases in the same commit,
  at once rather than after 4.0.0: the author's choices. Not rebased onto
  4.0.0: everything was measured on `cc8df8b`, and the checks run on the
  merge.
- 43 recorded, to be raised once #4399 is merged; 44 recorded, not read.
- This repository not pushed: the author's word.

### Not done, and the reason for each

- 41: no longer held, now that #247 is merged; not prepared today.
- Re-pinning to libspdm 4.0.0: released today, and a decision of its own,
  with an ADR.
- MSVC Debug: no Windows compiler here, and no upstream job runs it.
- The C drills stay at 0 of 8: they are the author's.

## 2026-12-05 · Day 45 · a pass on a rejected chain

From 06:41 here, 22:41 UTC on 12-04, when the author asked whether #4399 had
merged, for the candidate best sent now to be dug to its root and sent, and
for whatever turned up on the way to be recorded. #4399 had merged at 05:57
here on 12-04, and libspdm's nightly had then run its two new cases where
the defect was, and passed. 41 was read and measured between 06:50 and
07:20; after the author's answers it went to the conformance suite at 11:58
as #250, and 45, found while naming 41's cases, followed at 12:06 as #251.
Four findings are worth the five parts.

---

### 1. ★★ A PASS on a chain the library had rejected

**Phenomenon.** With slot 1's chain made not to verify, the suite's 6.12
recorded 24 PASS for slot 1, the signature among them, while 6.11, the same
slot and the same chain, recorded NOT_TESTED, "get_certificate failure".

**Hypotheses.** 1. The fault did not reach 6.12: it saw an unchanged chain.
2. 6.12 checked the signature against a chain it got elsewhere, the setup's,
whose fetch had failed unnoticed. 3. 6.12 does not use the chain for the
signature at all.

**Which first, and why.** 1, because if the mutation had not landed nothing
else could be read from the run. The capture, rather than the Responder's
own log line, showed every whole slot 1 chain differing from the sample file
in its last byte, and a DER walk put that byte inside the leaf's signature.
Then 2 against 3, by reading where each case gets its chain: 6.12's mask has
no `GET_CERTIFICATE`, so it hands `libspdm_set_data()` the chain the setup
fetched at line 257, whose status nothing reads, and verifies the signature
with the key that call takes from the leaf.

**Root cause.** 2, made possible by the order inside libspdm:
`libspdm_get_certificate()` copies each portion into the caller's buffer and
sets the size (451–472) before it verifies the chain (475–489). A chain that
arrives whole and fails verification is in the buffer anyway; its leaf's key
is the Responder's, so the signature verifies and the case records PASS. On
12-02 the same discarded status had produced FAILs, when the chain did not
fit and the buffer held part of one.

**Lesson.** ★★ A discarded status does not give one wrong answer. It gives
whatever the leftover output produces: PASS when the bytes happen to be
usable, FAIL when they are not. 12-02 had seen only the FAIL half and called
that the defect. Method: for an ignored status, read the callee for when it
writes each output relative to each of its checks, list what the outputs
hold on every failure path, and build one fault per path, placed after any
check the other side makes first; here that was the Responder's own check of
its chains, row 3 of the README's Table 1.

### 2. ★ The consistent fix that dropped 532 passes

**Phenomenon.** The setups of six other groups return false when this fetch
fails. The same three lines in case 6's setup removed the 138 false passes
and looked like the obviously reviewable change.

**Hypotheses.** 1. Consistency wins: one shape across the setups is worth a
coarser result. 2. It over-corrects: the defect is per slot, and the group
is written per slot. 3. Neither: a chain the suite cannot verify should be a
FAIL of the Responder.

**Which first, and why.** Neither by argument. Each shape had a convention
behind it, the other setups for the first, the cases that fetch their own
chain for the second, and two conventions cannot settle which is right.
Both were cheap to measure, one incremental build and four runs of two and a
half minutes, so both were run and compared section by section. 3 was set
aside unrun: it changes what the suite claims, and that is the maintainers'
to decide.

**Root cause.** The convention the first shape copies is per group, and the
defect is per slot. With it, all thirteen cases of group 6 report only that
a setup failed, and the 532 passes slots 0 and 4 and cases 6.4 and 6.6 earn
go with the 138. The second removes the 138 and changes 14 of the 126
sections of `test.log`: slot 1's in those six cases, and the totals.

**Lesson.** ★ "Consistent with the code around it" has more than one
neighbourhood. When two conventions point different ways, measure both
shapes and send the one whose change in verdicts equals the defect, no more
and no less, with the other offered in a sentence. A three-line diff is easy
to review; a change in verdicts that matches the defect is what makes it
right.

### 3. A comparison that compared nothing

**Phenomenon.** The suite's own gcc builds, before and after, printed
"programs that changed:" with nothing under it, though the source had
changed.

**Hypotheses.** 1. The change compiled to the same code. 2. The swapped
file was not rebuilt. 3. The comparison looked at nothing.

**Which first, and why.** 3, the cheapest, and the one that would leave the
other two unanswerable: `bin/` did not exist. The suite built on its own
produces libraries only, so both lists of checksums were empty, and two
empty lists agree. Then 2: the log showed one object rebuilt, the changed
file's, and the library written again.

**Root cause.** A loop over an empty glob.

**Lesson.** The class of 11-21's empty filter result: a comparison has to
print how many things it compared, and fail at zero. The comparison written
for the spdm-emu builds reported its count every time and so could not have
done this; the one written in a hurry for the suite's own tree did not.

### 4. Headings the pattern never saw

**Phenomenon.** Renumbering group 6's doc found 80 lines to change where 88
were expected; the eight headings were missing.

**Hypotheses.** 1. The headings are written differently. 2. The lines end in
something the pattern does not allow. 3. The expected count is wrong.

**Which first, and why.** 2, because counting carriage returns costs a
second and this repository has been bitten by them before: 831 lines, 831
CRs. The suite's docs are CRLF in the repository itself, with no
`.gitattributes`.

**Root cause.** `$` after the digits, with a `\r` before the end of the line.
The assertion lines had matched only because their pattern's `.*` swallowed
the `\r`.

**Lesson.** The asserted count is what stopped it: the script refused to
write a file with eight of its 88 changes missing. For an edit in someone
else's repository, measure its line endings first, keep them, and assert
that the count of CRs is unchanged after the edit; and show the edit is only
what it claims by transforming it back to the original, byte for byte.

### The rest, briefly

- **#4399 merged, and the nightly answered.** `steven-bellock` merged it at
  21:57 UTC on 12-03, its bytes as sent. The issue its nightly run opened,
  #4411, was read through the job logs rather than its title: 380 of 382
  jobs passed, `config-record-transcript-openssl` printed `[ OK ]` for both
  new cases, and the failures were HTTP 502 in a reporting step and a macOS
  job that never got a runner.
- **A count five records walked past.** `docs/limitations.md` said "One of
  the twenty-two" since 11-26, when twenty-two candidates had gone as
  changes; five record commits since then moved that total to twenty-six
  and left the sentence. A search for the phrases that track a running total
  found it, and nothing else stale.
- **A number given before the records were searched.** 46 was announced in
  the session as "5.5 is not implemented"; the validator report had
  recorded that on 09-20. It is cited, not numbered, and 46 and 47 are the
  two that are new.
- **An anchor found twice, and refused.** The lab patch's anchor, a line
  indented 20 spaces, is a substring of a line indented 24; the patcher
  counted two and wrote nothing.
- **The heredoc's backslashes, again**, in a regular expression for the
  numbering sweep: the Edit tool, with the backslash built from `chr(92)`.
- **A keystroke that did not take.** Of the author's two signing commands
  only the first changed anything; `v45_signed.sh` said NOT READY with three
  reasons, all the sign-off's, and the reflog showed no amend. 41 went
  alone, and 45 after he signed again.
- **One more result in every search.** Before the second push each search
  had one more result than before; each was #250, and was listed rather than
  assumed.
- **A line range from memory.** The sample library's check of a chain was
  cited as 1006–1015 in the session and in the study notes; read again, it
  is 1006–1017.

### Decisions

- 41 sent in the shape the measurements chose, the other offered in its
  description: the author left the choice to the measurements.
- 45 sent the same day, as a pull request of its own: the author's choice.
- Re-pinning to libspdm 4.0.0 in a session of its own, with an ADR: the
  author left the choice, and a change to the repository's shape is not
  made at the end of a long day.
- This repository not pushed: the author's word.

### Not done, and the reason for each

- 47: to be raised once #250 is answered, since the answer decides which
  way those setups go.
- 43: needs a trigger that is not a defect of libspdm.
- 46: libspdm's to judge; recorded.
- The one-pager's upstream line is as of 2026-09-29, by design; offered
  for updating before it is printed.
- The C drills stay at 0 of 8: they are the author's.

## 2026-12-08 · Day 46 · a pin is a measurement

From 00:10 here, 16:10 UTC on 12-07, when the author asked for the pin to
move to libspdm 4.0.0, released on 12-03, and for the candidate best sent
now to be dug to its root and sent, with whatever turned up on the way
recorded. The release was built first in a scratch clone of this repository,
with a lab directory of its own, and every runner behind a published number
was run on it and compared with its published run, message by message. Then
the pin moved here: the rc build was run once more without the flag the
release had dropped, the lab was rebuilt from GitHub at 4.0.0, and every run
behind a published table was taken again, with the comparison made a step of
`verify_repo.sh`; a clean clone of the move passed every check, and each
build's `BUILD_PIN.txt` is its pin byte for byte. Candidate 43 was measured
on the release, reshaped by the measurement, and sent at 09:16 here as #565,
two commits, once the author had signed them. Four findings are worth the
five parts.

---

### 1. ★★ Three findings the release moved, and the comparison that said why

**Phenomenon.** Of 36 captures and 10 verdicts taken again at 4.0.0, three
captures differed and two rows of Table 1 printed what they had not: S1,
SLH-DSA, completed where it had stopped after 42 messages; P2 with the
responder's CHUNK_CAP cleared stopped after 10 where it had completed in 40;
row 3's responder refused to serve, and row 3b's requester warned.

**Hypotheses.** 1. The harness, not the release: `--slot_count` had just left
every command line. 2. The comparison, not the captures: too strict, it calls
equal things different. 3. The release, with a cause for each difference
that can be named.

**Which first, and why.** 1, because it would explain every difference at
once and it changed in the same session: the rc build, run again without the
flag, gave the 24 published captures of the ab and matrix sets message for
message. 2 by the comparison's own self-test, which has to see one flipped
`CERTIFICATE` byte and one dropped record, and by the 33 pairs it called
equal. Then 3, each difference to a commit by a control rather than by
plausibility: with #4268 reverted on the 4.0.0 tree, S1 stops after the same
42 messages as at the rc; the strings rows 3 and 3b now print are found by
`git log -S` in `30f9fc8` and `423ba4e`; and P2 to `34b108c`, finding 2.

**Root cause.** 3, five times. Three of the causes are this project's own
changes upstream, each sent from the finding that moved: #4268 from S1,
#550 from row 3, #537 from row 3b.

**Lesson.** ★★ A pin is a measurement, not an edit. Take every published run
again at the new pin and compare it with the old one message by message;
give each difference a cause found by a control, a revert or the commit that
added the printed words; and make the expected differences part of the check,
so that one which disappears fails as loudly as one which appears. The
published numbers keep the version they were measured at, and the comparison,
not a sentence, says what they are at the new one (ADR 0013).

### 2. ★ A fix that made a known defect fatal (candidate 49)

**Phenomenon.** With the responder's CHUNK_CAP cleared, ML-DSA-65's handshake
completed at the rc in 40 messages; at 4.0.0 the responder answers the first
`GET_CERTIFICATE` with `ERROR(ResponseTooLarge)` and the requester exits 1.

**Hypotheses.** 1. The certificate handler changed. 2. The emulator's
buffers changed. 3. The policy for an oversized response changed.

**Which first, and why.** 1, the nearest and cheapest: the handler's file is
the same byte for byte at both pins. Then 2: `spdm_emu.h` has the same buffer
sizes at both. Then 3: the dispatcher's diff holds #4103, `34b108c`, which
answers a response too large to send without chunking with that error.

**Root cause.** The handler sizes a portion by the response buffer it is
handed, which spdm-emu sizes for receiving; the dispatcher judges it by the
sender's DataTransferSize, 0x100 smaller. The rc sent the 4,608-byte
response anyway; 4.0.0 refuses it. #3754 had reported the cap, with this
analysis and a fix, on 2026-08-19, and its reporter closed it the next day
without a change. The MEL handler beside it caps by the sender's size.

**Lesson.** When a change turns a silent condition into an error, every
configuration that met the condition unnoticed fails from then on. Search
the tracker for the silent condition, not the error: here the analysis was
already written, in an issue closed as done.

### 3. ★ A parser that read a byte count as SUCCESS, and a test that agreed

**Phenomenon.** Table 1's row 3 at 4.0.0 was tabled with status
`00000000 SUCCESS`, for a requester that had exited 141.

**Hypotheses.** 1. The requester succeeded. 2. The parser misread its log.
3. The requester printed no status.

**Which first, and why.** 2, because reading the log costs a second and
decides all three: "ERROR: receive_platform_data Error - 0", then
"ERROR: libspdm_init_connection - 0x80040001".

**Root cause.** `harness/spdm_status.py` took one to eight hex digits after
the dash and no `0x`: it read the byte count as status 0 and skipped the real
status. Its self-test asserted the first misreading, under a comment saying
that reading would be wrong. Over the 401 committed logs the fixed parser
reads two differently, both `w9-doe` responder logs that no document quotes.

**Lesson.** A self-test that asserts what the code does rather than what it
should do guards the bug. Where a comment and an assertion disagree, one of
them is the defect.

### 4. The fix that would have failed three configurations (candidate 43)

**Phenomenon.** 43's change looked like two lines of `goto done`. Measured,
it also turned three configurations from exit 0 to exit 1: a responder or a
requester without ENCAP, and a requester without EP_INFO_SIG.

**Hypotheses.** 1. Right: a requested step that cannot run is an error.
2. Wrong: the flow is meant to skip what the capabilities rule out. 3. A
second defect, which the fix only exposes.

**Which first, and why.** One more run, a responder without EP_INFO_SIG: the
requester skipped the whole step and printed nothing, because
`spdm_client_init()` takes out of the flow the steps the negotiated
capabilities rule out (`1b92269`). The rule for capabilities lives there, not
in `platform_client_routine()`, so 2 and 3 hold together.

**Root cause.** `8e33385` added the encapsulated exchange to a step that was
already gated, without its own conditions: it is attempted when it cannot
work (48) and, when it can and fails, ignored (43). Two commits, gate first.

**Lesson.** "Consistent with the code around it" has a third neighbourhood:
the place where the code decides the same question for the siblings. Find
it before choosing between the two nearest.

### The rest, briefly

- **A flag inert in one flow and not in another.** `--slot_count 1` moved only
  the requester's own slots. In the arms, which run no encapsulated exchange,
  it changed no byte; in the tamper and capture flows, which authenticate the
  requester, it left its encapsulated `DIGESTS` 104 bytes short. An
  inertness claim is per flow.
- **The suite at `b30b76a`**, in the scratch clone: 2,723 PASS and nothing
  else, and the calibration's flipped signature changes no assertion (52);
  with MUT_AUTH_CAP cleared, four assertions about `ReqBaseAsymAlg` fail (51).
  Not committed: a run whose calibration fails re-asserts nothing, and
  `verify_repo.sh` re-asserts the newest.
- **A pin that was a record.** `build_spdm_dump.sh` cloned `main` and wrote
  down what it got; on 2026-08-11 that was the rc tag, by luck.
- **A requester killed by a signal** (50): status 141 when its responder had
  refused to serve, and the capture it was to write 0 bytes.
- **Four checks met the move.** Two read today's state instead of the record
  they describe: the one-pager took OpenSSL's version from today's pin, and
  would have printed the rc's libspdm beside 4.0.0's OpenSSL, a pair no
  build ever had; it reads the run's manifest now. And the validator
  report's 73 and 71 were compared with whatever suite tree the lab held,
  which the move had replaced; the check now runs at `c27bb1c`, where the
  counts were taken, and only prints them otherwise. Two capture loops
  assumed every capture has a header and met the first that has none, row
  3's at 4.0.0; they list it now. And the census of captures was taken again
  for the new runs.
- **"The newest" is a sort by name.** `mkfigures.py` and `mkonepager.py`
  take the last `*-tamper-*` run in name order, and `w14` sorts before `w5`:
  the published figures stay on the published run by that accident, not by
  a rule. Recorded, not changed: changing it changes what the figures draw
  from, which ADR 0013 leaves to a change of its own.
- **The health check at the new pin**: 10 PASS, 0 FAIL, 2 INFO, and
  `docs/env-baseline.md` regenerated from it.
- **Two more sentences went past the evidence**, in the first draft of
  today's records: a chain of 163,824 bytes, which is the Length the
  requester asked for, where the capture's four portions add to 16,853; and
  the requester rejecting the encapsulated signature, which is the
  Responder's to verify. Each was checked against the capture or the code
  before it was written.
- **#565's checks**: 45 of 45 passed by 01:38:58 UTC. At `0fbe55a` none of
  those jobs had printed either ERROR line, so their green says that
  nothing they run changes; the verdicts rest on the lab's runs.
- **"Eighteen flags"**, since 2026-09-14, over seventeen.
- **A subject of 53 characters**, committed after a check that printed the
  length instead of stopping the commit: 2026-09-30's lesson, again. Amended
  before anything left the machine, the tree unchanged.
- **A timestamp typed** into the freshness check for #496, caught by reading
  the value before using it.
- **Five sentences of the ADR's first draft** went past the evidence: a reason
  for skipping rc2 and rc3 that was mine, not the record's; "each found by
  running the captures"; "every runner"; a stop that had not been run; and
  "every case's capture" for a case that had none. Each was checked against
  its source before the file was written.
- **`ERROR(InvalidRequest)`** in a draft before the byte was decoded; it is
  `InvalidResponseCode`.

### Decisions

- The pin moves and each published number keeps its version, with the
  comparison in CI: ADR 0013, its option 2.
- `pqc-dts` retired: its patch is upstream and the sweep is the same on the
  plain build.
- No validator run committed at 4.0.0 until its calibration works there.
- 43 sent as two commits, the gate before the `goto done`: #565, once the
  author had signed them and said to send.

### Not done, and the reason for each

- Moving each table to the release's captures: a change of its own each.
- 49: the next to prepare, with a unit test, as libspdm requires.
- 52: which case received the flipped response has not been read.
- AF_MCTP and PCI DOE: not re-run; they need the guest kernel and QEMU.
- The choice of "the newest" tamper run by name: changing it moves the
  figures, which is the tables' migration, not this change.
- The C drills stay at 0 of 8: they are the author's.

## 2026-12-08 · Day 46, afternoon · a guard one layer too high

From the morning's records on. #250 and #251 had merged nine and twelve
minutes after those records were committed, and `jyao1` had asked on #565,
forty minutes after it was opened, why its first commit used a global
variable and whether the check could be made inside the EP_INFO function.
The answer went as code: a second version that does the check there,
measured as the first was, signed by the author at 15:11 here and pushed
over the first with `--force-with-lease`; he replaced the description and
replied under the review. Two findings are worth the five parts.

---

### 1. ★ A guard that could not fire

**Phenomenon.** The second version's diffstat gave
`spdm_requester_endpoint_info.c` +95 −43, where the change adds 52 lines to
it and removes none.

**Hypotheses.** 1. The change is larger than drafted: a block moved or
re-indented. 2. The script that applied it rewrote the line endings:
upstream keeps this file in CRLF. 3. Git normalised them on the way into
the index.

**Which first, and why.** 2 and 3 together, by counting bytes, which costs a
command and decides both: at `0fbe55a` the file has 43 lines and 43 CRs, and
`git ls-files --eol` says `i/crlf w/crlf` with no attribute, so git keeps
what it is given; the diff's 43 removed lines are the file's 43 CRLF lines.
1 fell with them: 95 − 43 = 52.

**Root cause.** The script read the file with Python's `read_text()`, in
text mode, whose universal newlines turn every CRLF into LF before the
script sees a byte, and wrote LF back. It had a check for CR bytes, but the
check read the decoded text, from which they were already gone: it could
not fire on any file. The self-test's mutations met the same file the same
way: two `sed` patterns anchored with `$`, which matches nothing before a
CR, as on 12-05, changed nothing, and the check that each mutation lands
said so.

**Lesson.** ★ A guard has to read the bytes it protects, below every layer
that can normalise them, and it has to be fired once on purpose before it is
trusted: one CRLF file fed to this one would have shown that it passes
everything. On 10-15 a guard of the same kind stopped an edit script at a
CRLF file, as it should; this one sat one layer too high to see the same
byte. What caught it was a number printed in passing, the diffstat: read
the size of a change before its content.

### 2. A control whose expected value was remembered

**Phenomenon.** The freshness check for the second version failed on its
control: #553's inline review comments read 0, where the check expected
some.

**Hypotheses.** 1. The query is wrong, the endpoint or the filter, and would
read 0 for any pull request. 2. The premise is wrong: #553 has no inline
review comment. 3. GitHub served a stale or partial answer.

**Which first, and why.** 2, by reading #553's reviews, a second endpoint,
which separates 1 from 2: three reviews, `jyao1`'s with changes requested
and a body of 135 characters, and no inline comment. Then 1, on a pull
request that has some: #550 reads 2, and the check takes that as its
control now.

**Root cause.** The expected value came from memory, of #553 as reviewed
with changes requested. A review's body and its inline comments live at
different endpoints, and #553's review had only a body.

**Lesson.** A control's expected value is a measurement too: read it once,
write down when, and choose it of the same kind as what the check reads, an
inline comment for a check of inline comments. This one failed loudly; one
remembered the same way could as easily have passed.

### The rest, briefly

- **Records are a snapshot.** #250 and #251 merged at 01:57 and 02:01 UTC,
  nine and twelve minutes after the records that call them in review were
  committed, and `jyao1`'s review of #565 came at 01:56. Both merged as
  sent: #250 on the parent it was sent on, with the same tree; #251 on
  #250, with the same patch; #247's pair as the control.
- **The answer went as code.** +54 −34 in three files, where the first
  version was +42 −25 in four: no global, the exchange in one place instead
  of two. In seven cases, each twice, each commit gives the first version's
  exit status, message count and code sequence; the failing case prints two
  ERROR lines, the function's and its caller's, where the first printed one.
  One behaviour differs, and the first commit's message says so: in a
  session, a failed `GET_ENDPOINT_INFO` is no longer followed by the
  encapsulated one.
- **A reply shorter than its draft.** The read-back compared the reply with
  the reviewed draft and said MISMATCH: the author had cut it to its first
  sentence and set `GET_ENDPOINT_INFO` in code type. His words are his; the
  record quotes what was posted, and the description carries the rest.
- **A build that refused its tree.** The first build stopped because the
  re-pin lab's spdm-emu tree carries this project's device patch in libspdm;
  the second version was built from the candidate's clean copy, its
  requester put back to the base and checked first.
- **Backslashes eaten again** when the self-test was derived through a
  heredoc; it is generated from a file now, the backslash written as
  `chr(92)`.
- **A count two updates behind.** The table of what is this project's, in
  `docs/limitations.md`, still said thirty-one upstream changes, twenty-nine
  of them merged: 12-03's count, which neither 12-05's records nor this
  morning's changed. Found by searching every tracked file for the word
  "thirty", not for the phrases being changed; it says thirty-four and
  thirty-two now.
- **#565's checks on the second version**: 45 of 45, in eleven workflows,
  passed by 07:35:32 UTC; as on the first version, their green says that
  nothing they run changes, and the verdicts rest on the lab's runs.

### Decisions

- #565 answered with a second version rather than a comment: the reviewer's
  suggestion, made and measured, as two commits again, with the first
  version's runs as its control.
- The reply is the author's, as he posted it; the read-back's mismatch is
  recorded, not corrected.

### Not done, and the reason for each

- 49: still the next to prepare, with the unit test libspdm asks for.
- 47: #250's merge answers the question it waited for; not prepared today.
- This repository's push: on the author's word.

## 2026-12-09 · Day 47 · a record kept for its writer

The 37 commits held since 2026-11-15 were pushed on the author's word, and CI
passed on `75085ce`. The author then asked for `RUNBOOK.md` and
`docs/upstream/` to stop being tracked, because they held too much personal
record for a repository other people will read, and asked whether a stranger
would find it strange. A stranger would. What follows is why, and why the cut
was made through the files rather than around them
([ADR 0014](docs/decisions/0014-a-document-is-written-for-its-reader.md)).

---

### 1. ★ A record kept where the work happened

**Phenomenon.** Read as a stranger would read it, the repository opened on its
author's working log. After the CI badge, the README's first screen was a
117-line paragraph of merge dates. `RUNBOOK.md`, a manual, opened with about
150 KB of daily progress and to-do lists, more than half the file.
`docs/upstream/README.md` was 6,361 lines, 49 of its 56 sections dated events,
with 581 clock times and the two maintainers named 304 times. Its sentences
were accurate; they were written for the person doing the work, not for the
one reading it.

**Hypotheses.** 1. The two paths are the wrong ones to publish, as the first
instruction said. 2. The paths are right and their content is mixed: a manual
and an index, each with a log grown into it. 3. Only the volume is wrong, and
the same content, shorter, would do.

**Which first, and why.** 1, because it was the instruction and the cheapest
to test: count what depends on the two paths. There were 153 references, 31 of
them links. Eleven scripts tell a user to read RUNBOOK when they fail. A pin
names one of the five write-ups and CI checks it, and two CI checks would have
gone red. And the two things a reader sees first, the README paragraph and its
G7 row, are in neither path. So 1 would have removed what readers need and kept
what they do not, which pointed to 2. 3 fell to reading: a shorter ledger is
still a ledger.

**Root cause.** Records were written where the work happened, by the person
doing it, for the next session. The manual's first screen was where the author
looked each morning, and the upstream page was where each event was appended.
"Kept exact" became "kept everything", and each copy of a count had to be
updated by hand in five files: 18 of the 37 commits pushed today changed the
upstream page, and two copies were found wrong on one day.

**Lesson.** ★ A document has a reader, and the reader decides what goes in it,
not what was observed. A working log is worth keeping, somewhere other than
the front door. A number the reader needs is stated where they look for it and
checked against the list it counts; restating it and keeping the copies in
step by discipline is what failed. And when an instruction names files,
measure what the files contain before moving them: the line between what
belongs and what does not ran through them, not between them.

### What changed

- `docs/upstream/README.md` is a 186-line index, built from GitHub's records of
  the author's pull requests and issues: what each change does and when it
  merged, and what became of each candidate. The build report that the OpenBMC
  script reproduces moved, unchanged, to a file of its own.
- The README's upstream paragraph is four lines. Its G7 row and the roadmap's
  are a sentence each, and `docs/limitations.md` section 6 keeps its limits in
  33 lines instead of 200.
- `RUNBOOK.md` section 0 says what this is and where to start: 1,965 bytes
  where there were 149,850. Its gate table went, so the check that three tables
  agree now compares two. Five interview notes left the manual and two left
  the reports.
- `verify_repo.sh` counts the index's merged rows and checks every
  "<n> changes merged" in the README, the roadmap and the limitations against
  the count. Two controls: a sentence made wrong fails and names its line, and
  no sentence at all fails too.
- The working log is in `records/`: ignored, with its own git history, and
  `verify_repo.sh` refuses to track it.

### Decisions

- Cut by content, not by path (ADR 0014). History is not rewritten; the old
  log's last version here is `75085ce`.
- `LOG.md`, `docs/progress.md` and the decision records stay as written,
  because they are records of their day.

### Not done, and the reason for each

- `records/` has no remote. Creating a private repository is the author's
  click.
- Long gate-table cells that describe the work rather than the log, such as
  the roadmap's G6 at 2,429 characters, are left for a separate pass.
- 49 and 47, as before.
