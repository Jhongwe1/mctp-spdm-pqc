# Building `openbmc/spdm` from a fresh checkout

The five build and test blockers behind candidate 1, the README sent to
`openbmc/spdm` as [94773](https://gerrit.openbmc.org/c/openbmc/spdm/+/94773) ([`0002`](0002-openbmc-readme.md)).
[`harness/build_openbmc_spdm.sh`](../../harness/build_openbmc_spdm.sh)
reproduces them on a stock Ubuntu 24.04. These two sections were moved here,
unchanged, from [`README.md`](README.md) on 2026-12-09.

## First build attempt — 2026-08-11

Target at `72e3ea9` (last commit 2026-07-31). Host: Ubuntu 24.04.4 LTS,
GCC 13.3.0, meson 1.12.0, on the distribution's default toolchain.

Repository shape, re-verified rather than taken from notes:

| | |
|---|---|
| tracked files | **31** |
| root `README.md` | **absent** |
| `OWNERS` | present |
| tests | 3 files: `test_mctp_transport_discovery`, `test_policy_manager`, `test_spdm_discovery` |
| untested source | `requester/utils/mapper.{cpp,hpp}`, `requester/utils/paths.{cpp,hpp}` |
| subprojects pulled | CLI11, phosphor-dbus-interfaces, phosphor-logging, sdbusplus, stdexec — 53 MB |
| build tree after a full attempt | 1.8 GB |

### Five blockers, in the order they appear

1. **`meson setup` fails: `python3 is missing modules: inflection, mako`.**
   Required by sdbusplus's code generator, not documented anywhere in the
   repository.

2. **Installing those modules into a virtualenv is not sufficient.** meson
   resolves the generator through `find_program('python3')`, which searches
   `PATH`. Running `venv/bin/meson` while `venv/bin` is *not* on `PATH` finds
   `/usr/bin/python3`, which still lacks the modules. The error message is
   also self-contradictory — it reports `found: NO modules: yaml` on one line
   and `missing modules: inflection, mako` on the next.

3. **`meson compile` then fails: `ModuleNotFoundError: No module named
   'jsonschema'`.** A third generator dependency, surfacing only after setup
   succeeds, so the three are discovered one build at a time.

4. **GCC 13.3.0 hits an internal compiler error** on
   `requester/utils/mapper.cpp:46`:
   `internal compiler error: in build_special_member_call, at cp/call.cc:11096`.
   An ICE is a compiler defect, but the operational fact stands: this file does
   not compile with the toolchain shipped in the current Ubuntu LTS.

5. **`tests/test_policy_manager.cpp:67` requires `std::formatter<std::thread::id>`.**
   `std::format("spdm_test_{}_{}", ..., std::this_thread::get_id())` fails the
   `formatter must be specialized` static assertion, because the libstdc++
   shipped with GCC 13 has no specialization for `std::thread::id`. The
   project declares C++23 and states no minimum compiler version.

   *(The specialization comes from a C++23 library paper adopted after GCC 13.
   Check the exact paper number and the libstdc++ version that implements it
   against the primary source before quoting either — this project does not
   repeat version claims it has not verified itself.)*

### What this is worth

Blockers 1 through 3 are exactly the kind of thing a `README.md` exists to
prevent, and this repository does not have one. A newcomer on a mainstream
distribution hits three undocumented failures before reaching a compiler error,
and there is nothing in the tree to tell them any of it is expected.

Blockers 4 and 5 are separate and sharper: **the repository does not build with
the default toolchain of the current Ubuntu LTS**, and it does not say which
toolchain it does need.

That gives two candidate contributions, both small, both verifiable, and both
useful to the next person:

- a `README.md` stating prerequisites, the generator modules, the `PATH` trap,
  and a build recipe that works
- a statement of the minimum compiler version, supported by the two failures
  above

Reproduction recipe as it stands today, which is what a README would say:

```bash
git clone https://github.com/openbmc/spdm.git && cd spdm
python3 -m venv .venv
. .venv/bin/activate          # must be activated: meson finds python3 via PATH
pip install meson ninja inflection mako pyyaml jsonschema
meson setup build             # succeeds: 808 targets
meson compile -C build        # fails on GCC 13.3 — see blockers 4 and 5
```

## The first build attempt, revisited — 2026-09-18

Blockers 1 to 3 are unchanged and are now written down in the README this
project is proposing. Blockers 4 and 5 turned out to be one blocker and a
compiler version.

**GCC 14.2 compiles the tree.** 863 targets, clean, at the same commit
`72e3ea9`. So the internal compiler error is GCC 13's and the
`std::formatter<std::thread::id>` failure is libstdc++ 13's, and neither is a
property of this repository beyond its choice of C++23.

The ICE was re-verified rather than taken from the August note, because a claim
about a compiler is a claim about a specific build and the tree had not moved:

```text
../requester/utils/mapper.cpp:46:5: internal compiler error:
    in build_special_member_call, at cp/call.cc:11096
```

★ **And a sixth blocker that the August attempt never reached**, because the
build stopped before the tests could run. With GCC 14 they do run, and one of
three fails on any machine that is not a BMC:

```text
C++ exception with description "sd_bus_request_name:
org.freedesktop.DBus.Error.AccessDenied: Permission denied" thrown in SetUp().
```

`test_policy_manager` requests a well-known name on the system bus, and a stock
D-Bus policy does not permit `xyz.openbmc_project.*` to be owned by an ordinary
user. It is an undocumented prerequisite rather than a defect, and one line
fixes it:

```sh
dbus-run-session -- sh -c \
  'DBUS_SYSTEM_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS meson test -C build'
```

3 of 3 OK. Both findings are in the README, because a newcomer hits both and
neither is written down anywhere in the tree. That is the whole argument for
the change.

> ⚠ **Corrected 2026-09-23: they were not, in the patchset that was sent.** The
> README of patchset 1 contains neither finding, and this paragraph was written
> from the plan for the file. Patchset 2 contains both.
> [`0002`](0002-openbmc-readme.md) §2 and §11.
>
> **And patchset 3, the same day, removes both again, on purpose.** Neither
> appears in any of 34 other OpenBMC READMEs, and the project's CI runs the
> tests under a `dbus-daemon` of its own, where the second is not a problem.
> The first survives in the commit message's `Tested:` line.
> [`0002`](0002-openbmc-readme.md) §12.

**What was read before writing it, and what it changed.** The obvious framing —
"there is no README, so write one" — is how change
[80422](https://gerrit.openbmc.org/c/openbmc/spdm/+/80422) died in May 2025: a
maintainer rejected it for *"hypotheticals that do not match the code"*, CI
voted `Verified-1` twice, and a bot abandoned it a year later. Reading that
change turned a guess into a specification, and it is quoted in full in
[`0002-openbmc-readme.md`](0002-openbmc-readme.md) §0.

---
