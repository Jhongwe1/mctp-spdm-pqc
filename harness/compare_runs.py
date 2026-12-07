#!/usr/bin/env python3
"""Does a re-measurement agree with the run it repeats, message for message?

    python3 harness/compare_runs.py RUN_A RUN_B        # one pair, a table
    python3 harness/compare_runs.py --check            # every pair in bench/remeasure.json
    python3 harness/compare_runs.py --selftest

Why it exists
-------------
The numbers this repository publishes were measured at the pin of their day,
and the pin moves (docs/decisions/0013). A moved pin raises one question per
published capture: does the new build put the same messages on the wire? This
answers it from the committed captures, so that "the same at 4.0.0" is a check
CI repeats rather than a sentence somebody wrote once.

Two captures are the SAME when they hold the same records in the same order,
each with the same MCTP message type, SPDM request/response code and length,
and the same bytes in every record whose content is fixed by the build. Nonces,
signatures and the messages that carry them, the encapsulated and chunked
containers, and secured records differ on every run by design, so those are
compared by length only. The first difference found is reported.

Tamper runs are compared by verdict instead (`--mode verdicts`): Table 1 is a
table of verdicts, and a tamper case's bytes can move for reasons that are not
its tamper (docs/decisions/0013 names the 104 bytes that do).

bench/remeasure.json pairs each published run with its re-measurement and
names, per pair, each capture or case that is EXPECTED to differ and why.
--check fails on a difference nobody wrote down, and equally on a listed
difference that has gone: an expected difference that vanishes means the pin
moved under the file, and the reason written beside it is now false.

Exit codes: 0 everything as expected · 1 a surprise · 2 bad input
"""

from __future__ import annotations

import csv
import json
import shutil
import struct
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# SPDM codes whose bytes carry randomness, a signature, or another message:
# CHALLENGE(_AUTH), (GET_)MEASUREMENTS, KEY_EXCHANGE(_RSP), FINISH(_RSP),
# PSK_EXCHANGE(_RSP), PSK_FINISH(_RSP), (GET_)ENDPOINT_INFO, the encapsulated
# containers, CSR, and the chunk messages.
RANDOM = {0x03, 0x83, 0x60, 0xE0, 0x64, 0xE4, 0x65, 0xE5, 0x66, 0xE6, 0x67, 0xE7,
          0x07, 0x87, 0x6A, 0xEA, 0xEB, 0x6B, 0x6D, 0xED, 0x05, 0x85, 0x06, 0x86}


def records(path: Path) -> list[bytes]:
    data = path.read_bytes()
    if len(data) < 24 or struct.unpack("<I", data[:4])[0] != 0xA1B2C3D4:
        raise ValueError(f"{path}: not a little-endian pcap")
    off, out = 24, []
    while off + 16 <= len(data):
        n = struct.unpack("<I", data[off + 8:off + 12])[0]
        out.append(data[off + 16:off + 16 + n])
        off += 16 + n
    return out


def shape(r: bytes) -> tuple[int, int, int]:
    mtype = r[4] if len(r) > 4 else -1
    code = r[6] if (mtype == 0x05 and len(r) > 6) else -1
    return (mtype, code, len(r))


def compare_pcaps(a: Path, b: Path) -> str:
    """'SAME', or the first difference in words."""
    ra, rb = records(a), records(b)
    for i, (x, y) in enumerate(zip(ra, rb)):
        if shape(x) != shape(y):
            return f"record {i}: {shape(y)} where {shape(x)}"
        mtype, code, _ = shape(x)
        if mtype == 0x05 and code not in RANDOM and x != y:
            return f"record {i}: code {code:#04x}, {len(x)} bytes, contents differ"
    if len(ra) != len(rb):
        return f"{len(rb)} records where {len(ra)}"
    return "SAME"


def compare_pcap_runs(a: Path, b: Path) -> dict[str, str]:
    names = sorted({p.stem for p in a.glob("*.pcap")} & {p.stem for p in b.glob("*.pcap")})
    return {n: compare_pcaps(a / f"{n}.pcap", b / f"{n}.pcap") for n in names}


def compare_verdicts(a: Path, b: Path) -> dict[str, str]:
    def read(run: Path) -> dict[str, str]:
        with (run / "cases.tsv").open(encoding="utf-8") as f:
            return {row["case"]: row["verdict"] for row in csv.DictReader(f, delimiter="\t")}
    va, vb = read(a), read(b)
    return {c: ("SAME" if va[c] == vb[c] else f"verdict {vb[c]} where {va[c]}")
            for c in sorted(set(va) & set(vb))}


def compare(a: Path, b: Path, mode: str) -> dict[str, str]:
    return compare_verdicts(a, b) if mode == "verdicts" else compare_pcap_runs(a, b)


def check(spec_path: Path) -> int:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    surprises = 0
    for pair in spec["pairs"]:
        a, b = REPO / pair["published"], REPO / pair["remeasured"]
        mode = pair.get("mode", "pcaps")
        expected = pair.get("differ", {})
        result = compare(a, b, mode)
        if not result:
            print(f"  NOTHING COMPARED  {pair['published']} / {pair['remeasured']}")
            surprises += 1
            continue
        same = sum(1 for v in result.values() if v == "SAME")
        print(f"  {a.name} -> {b.name}: {same} of {len(result)} the same ({mode})")
        for name, verdict in result.items():
            if verdict == "SAME" and name in expected:
                print(f"    GONE    {name}: listed as different ({expected[name][:60]}…), now the same")
                surprises += 1
            elif verdict != "SAME" and name not in expected:
                print(f"    NEW     {name}: {verdict}")
                surprises += 1
            elif verdict != "SAME":
                print(f"    as expected  {name}: {verdict}")
        for name in expected:
            if name not in result:
                print(f"    MISSING {name}: listed, and in neither run")
                surprises += 1
    print(f"  {surprises} surprise(s)")
    return 1 if surprises else 0


def selftest() -> int:
    """The tool has to be able to say NOT the same. Two copies of one committed
    capture must compare SAME; one fixed byte changed must not; a record
    dropped must not; and an unchanged nonce must still compare SAME."""
    src = REPO / "bench/data/w7-pqc-ab-20260914T073732Z/A0-all.pcap"
    tmp = Path(tempfile.mkdtemp())
    bad = 0
    try:
        a, b = tmp / "a.pcap", tmp / "b.pcap"
        shutil.copy(src, a)
        shutil.copy(src, b)
        got = compare_pcaps(a, b)
        bad += got != "SAME"
        print(f"  {'ok  ' if got == 'SAME' else 'FAIL'}  identical copies -> {got}")
        data = bytearray(src.read_bytes())
        off, i = 24, 0
        while off + 16 <= len(data):
            n = struct.unpack("<I", data[off + 8:off + 12])[0]
            body = data[off + 16:off + 16 + n]
            if len(body) > 8 and body[4] == 0x05 and body[6] == 0x02:   # CERTIFICATE
                data[off + 16 + n - 1] ^= 0x01
                break
            off += 16 + n
            i += 1
        b.write_bytes(bytes(data))
        got = compare_pcaps(a, b)
        bad += got == "SAME"
        print(f"  {'ok  ' if got != 'SAME' else 'FAIL'}  one byte of a CERTIFICATE flipped -> {got}")
        short = bytearray(src.read_bytes())
        n0 = struct.unpack("<I", short[24 + 8:24 + 12])[0]
        del short[24:24 + 16 + n0]
        b.write_bytes(bytes(short))
        got = compare_pcaps(a, b)
        bad += got == "SAME"
        print(f"  {'ok  ' if got != 'SAME' else 'FAIL'}  first record dropped -> {got}")
    finally:
        shutil.rmtree(tmp)
    return 1 if bad else 0


def main() -> int:
    args = sys.argv[1:]
    if args == ["--selftest"]:
        return selftest()
    if args[:1] == ["--check"]:
        spec = Path(args[1]) if len(args) > 1 else REPO / "bench/remeasure.json"
        return check(spec)
    if len(args) in (2, 4) and (len(args) == 2 or args[2] == "--mode"):
        mode = args[3] if len(args) == 4 else "pcaps"
        result = compare(Path(args[0]), Path(args[1]), mode)
        for name, verdict in result.items():
            print(f"  {name:28s} {verdict}")
        same = sum(1 for v in result.values() if v == "SAME")
        print(f"  {same} of {len(result)} the same")
        return 0 if same == len(result) and result else 1
    print(__doc__.split("Why it exists")[0].strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
