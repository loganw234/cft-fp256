#!/usr/bin/env python3
# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
"""The stand-in for every command of hw/card_stress.py's dry run: no XRT, no card.

    card_stress_standin.py LEG -- <the real argv the driver would have run>

It prints the verdict lines the real tool prints - the text of each printf is the one in the
tool's source (hw/card_stress_lib.py cites file and line for each), and the numbers are those
quoted in docs/VALIDATION.md's 2026-10-06 and 2026-10-12 card runs - so the driver's parsers
read real shapes, not shapes invented for them. And it misbehaves when told to, so the driver's
failure policy meets each kind of failure:

    CFT_STANDIN_SCENARIO=<file.json>   a list of rules
        {"leg": "dt-full", "nth": [2, 3], "do": "fail"}          the 2nd and 3rd dt-full
        {"leg": "soak", "image": "quad", "from": 4, "do": "slow:2"}
      leg: the leg's name, or "soak" for every sweep job, or "telemetry"; image: quad, single or
      deep (from the xclbin's file name; optional); nth: a list, or from/to: a range, of the
      1-based count of invocations of that leg (and image, when given).
      do: fail        the tool's own failure verdict (a wrong answer), exit 1
          nodevice    "no such device", exit 2 (a no-device open)
          poison      a tile left running by an abandoned run: refused at open, exit 2
          hang        sleeps forever, ignoring nothing
          hangdeaf    sleeps forever and ignores SIGTERM (the driver must escalate to KILL)
          garbage     exits 0 and prints nothing a parser can read
          crash       exits 139 with no verdict
          mismatch    (soak) a disagreement with its operands, exit 1
          short       (soak, the -all and -wide modes) a slice one ENCODING short: the tool ran
                      [lo, hi - 1) and says so, its counts consistent, exit 0
          shortcase   (soak, the same modes) the right encodings and ONE CASE too few, exit 0; (soak, a random op) ONE CASE fewer
                      than the real tool prints for the count asked, exit 0
          badenc      (soak, the same modes) the right cases, and an encodings clause ONE TOO FEW: the tool's own account of
                      what it covered contradicts the job, though its case count is the job's, exit 0
          skipoff     (soak, the hard-case and class-level modes) one skipped slot more and one case fewer than the mode's
                      whole-space counts spread over the slice: the cover rule (cases + skipped = k x E) still holds, so
                      only the sum over a covered item's slices can tell, exit 0
          nochunk     (soak, a chunked tool) the pass-size stderr line left out
          wrongchunk  (soak) a pass-size line saying twice the pass size the tool's name carries
          defchunk    (soak) a pass-size line, from a tool whose name carries no pass size (the default build prints none)
          slow:N      N seconds, then the normal verdict
        and for a routine-sweep op (parcel M4X2; fail, mismatch, short, shortcase and badenc act on it as on the others):
          marks       three marked lanes on the list, all right (rtz, rdn, rup of the slice's first encoding)
          offlist     one marked lane off the list, right
          wrongguess  one marked lane on the list whose guess is WRONG
          manymarks   40 marks (three off the list, two wrong) of which the tool shows 16 MARK lines
          nomarks     the marks line left out
          badmarks    a marks line whose total is not the sum of its attributes
          digest      the tool's refusal of an op word whose digest is not its images', exit 2
          noimage     the tool's refusal of a missing image file, exit 2
          oracleslow:N  (parcel M3Q) N seconds in the oracle with the tool's progress lines, then the normal verdict; a TERM prints its stop line
          devicestall   (parcel M3Q) one progress line, then a device call that never returns; a TERM prints its stop line (see routine_pace)
    CFT_STANDIN_STATE=<dir>            where the counts are kept (required with a scenario)
    CFT_STANDIN_SOAK_RATE=<cases/s>    a soak takes cases / rate seconds (default 0: at once)
    CFT_STANDIN_TILES=<n>              tiles the identity says (default: 4 for a path with "quad")
    CFT_STANDIN_MPFR=<version>         the MPFR the wide modes' oracle line names (default 4.2.2, the pin)
    CFT_STANDIN_NO_WIDE=1              a soak built without MPFR=1: it refuses every wide mode, exit 2 (the divsqrt soak `unknown op`,
                                       and hard-space's `unknown hard-case mode`; the clause-5 soak its usage text, run or dump)
    CFT_STANDIN_NO_LIST=1              (routine-sweep) a tool from before `list`: its usage text, exit 2
    CFT_STANDIN_LIST_MISSING=<names>   (routine-sweep) `list` says of each name (exp,tan) that only four of its five images were found
    CFT_STANDIN_PROBE_NOFMT=<fmt>      (rate-probe) an image that lacks a format: every row at <fmt> is refused, by the library's name
                                       (CFT_ERR_UNSUPPORTED) and never timed, as host/tools/rate_probe.c refuses it
  The rate-probe leg (parcel TP) prints the lines host/tools/rate_probe.c prints, with rates of its own that differ by op, format and tile
  (probe_rate below) and no sleep; "fail" is its sabotage: every row's check red, exit 1; "software" a probe that opened the software backend.
  Every soak job also prints "standin: env CFT_SOAK_ARTIFACT=... CFT_XRT_TILES=..." (the two variables as the job was handed
  them, "<unset>" for none): the tests hold a host-pool job to neither, and a card job to its image and tile.

Python 3.10 or later; standard library only. The text below that is NOT a tool's own is marked.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import signal
import sys
import tempfile
import time


def count(state: str, key: str) -> int:
    """The 1-based invocation number for `key`, kept in a file under a lock (soak jobs of one
    wave run at once)."""
    os.makedirs(state, exist_ok=True)
    lock = os.path.join(state, "lock")
    for _ in range(2000):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            break
        except FileExistsError:
            time.sleep(0.005)
    try:
        p = os.path.join(state, "n-" + re.sub(r"[^A-Za-z0-9_.-]", "_", key))
        n = 0
        if os.path.exists(p):
            n = int(open(p).read() or 0)
        n += 1
        with open(p, "w") as fh:
            fh.write(str(n))
        return n
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


OP = ""      # a soak job's op (argv[1] after the binary), for rules that name one

# Parcel M4X2: host/tools/routine_sweep.c, as the dry run and the build step's test doubles meet it. THE STAND-IN'S OWN COPIES (the suite holds
# them to hw/card_stress_lib.py's ROUTINE_DIGESTS and to the real `routine-sweep list`, the fixture hw/card_stress_fixtures/rs-list.txt): the digests of the thirteen
# routines that have images, and the instructions and words of exp's five (the tool's own image lines, step1 of the same run); every
# other routine's image lines carry the exp numbers - a count that adds up, not a measurement - and a hash the stand-in makes up.
# Parcel M3X2: the eighteen of routine_sweep.c's RTNS: pow and powr have images and a digest. Parcel M3NR (2026-11-26): pown and rootn have images at each of the seven n (their
# digests ROUTINE_STANDIN_N_DIGESTS, keyed (name, token): the library's ROUTINE_N_DIGESTS, to which the suite holds them, and the real tool's `list` at 5fff2868), so `list` has
# a row `pown-f32-n3: images ..., digest ...` for each of the 14 and the tool runs them. Parcel M3CR (2026-11-27): compound, built at fp32 since parcel M3F3, has its seven rows too (the 21),
# so `list` has 21 n-keyed rows and no `no image` row (36 lines: the fifteen and the 21); an op word of an n-keyed name at an n with no row (n = 4) is refused as a tool refuses a name with
# no image (exit 2).
ROUTINE_NAMES = ("exp", "exp2", "expm1", "log", "log2", "log1p", "sin", "cos", "tan", "atan", "asin", "acos", "atan2",
                 "pow", "powr", "pown", "rootn", "compound")
ROUTINE_FAMILY = ("pow", "powr", "pown", "rootn", "compound")      # the names that have the exact family and its line
ROUTINE_ATTRS = ("rne", "rtz", "rdn", "rup", "rmm")
ROUTINE_STANDIN_DIGESTS = {"exp": "043b3bb5", "exp2": "ce1e05a9", "expm1": "e63ada45", "log": "e84c29cb", "log2": "c274c957",
                           "log1p": "38ea27d9", "sin": "05eb28b1", "cos": "98b93d46", "tan": "dbfd4a4e",
                           "atan": "d22abd22", "asin": "005fc862", "acos": "2f8ca421", "atan2": "a86a60d8",
                           "pow": "7043fd38", "powr": "8aefb175"}
ROUTINE_STANDIN_N_DIGESTS = {("pown", "2"): "c0dbd1ed", ("pown", "m2"): "7b7e380e", ("pown", "3"): "70850195", ("pown", "m3"): "405367c2", ("pown", "17"): "7cf40cd5",
                             ("pown", "2147483647"): "713ef7b0", ("pown", "m9223372036854775808"): "4e97c4d7",
                             ("rootn", "2"): "eb9c2d7d", ("rootn", "m2"): "ec791a25", ("rootn", "3"): "2fcd23e4", ("rootn", "m3"): "05c656e7", ("rootn", "17"): "5dc14439",
                             ("rootn", "2147483647"): "93319d6c", ("rootn", "m9223372036854775808"): "37a80323",
                             ("compound", "2"): "30114732", ("compound", "m2"): "e6d0ef97", ("compound", "3"): "7bb31722", ("compound", "m3"): "3a1bd1e8", ("compound", "17"): "dea0925f",
                             ("compound", "2147483647"): "2b45a536", ("compound", "m9223372036854775808"): "3c98597e"}
ROUTINE_EXP_SIZES = {"rne": (387, 71), "rtz": (385, 71), "rdn": (385, 71), "rup": (384, 70), "rmm": (387, 71)}
ROUTINE_POW_SIZES = {"rne": (930, 143), "rtz": (925, 145), "rdn": (926, 146), "rup": (926, 144), "rmm": (930, 143)}     # pow's, the tool's own image lines (MEASURED 2026-11-24)
_NTOK = r"(?:0|m?[1-9][0-9]*)"
ROUTINE_OP = re.compile(
    r"^(?:(?P<n_plain>exp|exp2|expm1|log|log2|log1p|sin|cos|tan|atan|asin|acos)-f32"
    r"|(?P<n_atan2>atan2)-f32-x(?P<ax>[0-9a-f]{8})"
    r"|(?P<n_pow>powr?)-f32-(?P<k>[xy])(?P<w>[0-9a-f]{8})"
    r"|(?P<n_nkey>pown|rootn|compound)-f32-n(?P<t>" + _NTOK + r"))"
    r"(?:-d(?P<d>[0-9a-f]{8}))?$")
EXP_SMOKE_LANE = 0x33ffffff           # exp's marked lane in the lead's smoke slice: rtz and rdn guess 1.0, rup the next float up (all right)
EXP_SMOKE_MARKS = (("rtz", 0x3f800000), ("rdn", 0x3f800000), ("rup", 0x3f800001))


POW_SMOKE_LANE = 0x40400000           # pow with y = 2 fixed: x = 3, whose 3^2 = 9 is exact: marked under all five attributes, every guess wrong (the tool's own, MEASURED)
POW_SMOKE_GUESS = {"rne": 0x41100000, "rtz": 0x410fffff, "rdn": 0x410fffff, "rup": 0x41100000, "rmm": 0x41100000}


def routine_marks(name: str, attrs, lo: int, hi: int, do: str, fixed=None):
    """The marked lanes this stand-in says a routine slice has: [(attribute, lane, guess, wrong, off_list, exact)] in the tool's order (attribute
    by attribute). By default exp's three in the smoke slice and pow's five at y = 2 (the tool's own, MEASURED), none elsewhere; `do` makes others. A name of the pow
    family (ROUTINE_FAMILY) has the exact family: its marks are on an exact lane unless off the list (the last field), as the tool classes them."""
    fam = name in ROUTINE_FAMILY
    if do == "marks":
        return [(a, lo, 0x3f800000 + i, False, False, fam) for i, a in enumerate(attrs) if a in ("rtz", "rdn", "rup")] if len(attrs) > 1 else \
            [(attrs[0], lo, 0x3f800000, False, False, fam)]
    if do == "offlist":
        return [(attrs[0], lo, 0x3f800000, False, True, False)]
    if do == "wrongguess":
        return [(attrs[0], lo, 0x3f800000, True, False, fam)]
    if do == "exactmarks":
        return [(attrs[i % len(attrs)], lo + i, 0x3f800000, False, False, True) for i in range(3)]
    if do == "manymarks":
        res = []
        for i in range(40):
            a = attrs[(i * len(attrs)) // 40]
            off = i in (3, 20, 33)
            res.append((a, lo + i, 0x3f800000, i in (7, 31), off, fam and not off))
        return res
    if name == "exp" and lo <= EXP_SMOKE_LANE < hi:
        return [(a, EXP_SMOKE_LANE, g, False, False, False) for a, g in EXP_SMOKE_MARKS if a in attrs]
    if name == "pow" and fixed == ("y", 0x40000000) and lo <= POW_SMOKE_LANE < hi:
        return [(a, POW_SMOKE_LANE, POW_SMOKE_GUESS[a], True, False, True) for a in attrs]
    return []


def routine_pace(do: str, total: int) -> None:
    """Parcel M3Q: the lines host/tools/routine_sweep.c writes while it runs (its progress line, and its stop line from the TERM handler), word for word.
      oracleslow:N   N seconds in the oracle (device 0.3 s, then the oracle's seconds growing, a progress line every half second), then the normal
                     verdict; a TERM before that prints the stop line `in the oracle`, exit 143
      devicestall    one progress line and then a device call that never returns; a TERM prints the stop line `in a device call` with the seconds
                     it had lasted. Where no handler can run (the driver ends the process, Git Bash on Windows), the progress line is all a log has."""
    kind, _, arg = do.partition(":")
    t0 = time.time()
    st = {"dev": 0.3, "orc": 0.0, "done": 0, "pstart": t0}

    def stop(*_a) -> None:
        now = time.time()
        in_phase = now - st["pstart"]
        dev, orc = st["dev"] + (in_phase if kind == "devicestall" else 0.0), st["orc"] + (in_phase if kind != "devicestall" else 0.0)
        err(f"routine-sweep stopped by TERM: {'in a device call' if kind == 'devicestall' else 'in the oracle'} at t={now - t0:.1f} s: "
            f"{st['done']} of {total} encodings, device {dev:.1f} s, oracle {orc:.1f} s, in this phase {in_phase:.1f} s")
        os._exit(143)

    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, stop)

    def progress() -> None:
        err(f"routine-sweep progress: t={time.time() - t0:.1f} s: {st['done']} of {total} encodings, device {st['dev']:.1f} s, oracle {st['orc']:.1f} s")

    if kind == "devicestall":
        progress()
        state = os.environ.get("CFT_STANDIN_STATE")
        if state:
            with open(os.path.join(state, f"hang-soak-{os.getpid()}.pid"), "w") as fh:
                fh.write(str(os.getpid()))
        st["pstart"] = time.time()
        time.sleep(10 ** 6)
        sys.exit(0)
    secs = float(arg or 0)
    st["pstart"] = time.time()
    n = 0
    while time.time() - t0 < secs:
        time.sleep(0.25)
        n += 1
        st["orc"] = time.time() - t0 - 0.3 if time.time() - t0 > 0.3 else 0.0
        st["done"] = int(total * min(1.0, (time.time() - t0) / max(secs, 1e-9)) * 0.9)
        st["pstart"] = time.time()
        if n % 2 == 0:
            progress()


def routine_main(real, do: str) -> int:
    """A routine-sweep invocation: `list`, or `<op word> <lo> <hi> <attribute|all>` (the tool's lines, stderr then stdout)."""
    op = real[1]
    if os.environ.get("CFT_SWEEP_STALL"):
        # parcel M3Q, send-back 2: the real tool would hold a call for this variable's seconds; no run of the driver may hand it one (the sweep job, `list`, the build step's smoke jobs), so the stand-in
        # refuses whichever run is handed it, and a driver that lets a stray value through goes red by name where it passes it
        err("routine-sweep: (stand-in) CFT_SWEEP_STALL reached this run: the driver must not pass the tool's test hook on")
        return 2
    if op == "list":
        if os.environ.get("CFT_STANDIN_NO_LIST"):          # a routine-sweep from before `list`: the usage text, exit 2 (routine_sweep.c: argc != 5)
            err(f"usage: {real[0]} <op word> <lo> <hi> <rne|rtz|rdn|rup|rmm|all>")
            return 2
        missing = [x for x in (os.environ.get("CFT_STANDIN_LIST_MISSING") or "").split(",") if x]
        # CFT_STANDIN_LIST_N=pown:3:0123abcd,pown:m3:0123abcd: the rows of an n-keyed name that has images (the tool's `<name>-f32-n<token>: ...`), which the stand-in has none of
        nrows: dict = {}       # parcel M3NR: the rows of pown, rootn and compound at each n, in the tool's order
        for (nm, tok), dg in ROUTINE_STANDIN_N_DIGESTS.items():
            nrows.setdefault(nm, []).append((tok, dg))
        listed_by_env = {}
        for item in (os.environ.get("CFT_STANDIN_LIST_N") or "").split(","):
            if item:
                nm, tok, dg = item.split(":")
                listed_by_env.setdefault(nm, []).append((tok, dg))
        nrows.update(listed_by_env)             # CFT_STANDIN_LIST_N names a name's rows in full: they replace that name's own
        dropped = [x for x in (os.environ.get("CFT_STANDIN_LIST_DROP") or "").split(",") if x]       # a `list` that leaves a name's row out altogether
        for n in ROUTINE_NAMES:
            if n in dropped:
                continue
            if n in missing:                                # routine_sweep.c:830, some of the five images not found
                out(f"{n}-f32: 4 of 5 images found (cannot read {os.environ.get('CFT_SWEEP_IMAGES') or 'sweep-images'}/{n}-fp32-rmm.cftp)")
            elif n in nrows:
                for tok, dg in nrows[n]:
                    out(f"{n}-f32-n{tok}: images rne rtz rdn rup rmm, digest {dg}")
            elif n in ROUTINE_STANDIN_DIGESTS:
                out(f"{n}-f32: images rne rtz rdn rup rmm, digest {ROUTINE_STANDIN_DIGESTS[n]}")
            else:
                out(f"{n}-f32: no image")
        return 0
    m = ROUTINE_OP.match(op)
    if m is None or len(real) != 5:
        err(f"routine-sweep: {op}: unknown op (the eighteen are exp exp2 expm1 log log2 log1p sin cos tan atan asin acos atan2 pow powr pown rootn compound, "
            f"each as <name>-f32 and the suffix its kind takes)")
        return 2
    name = m.group("n_plain") or m.group("n_atan2") or m.group("n_pow") or m.group("n_nkey")
    d = m.group("d")
    fixed = (m.group("k"), int(m.group("w"), 16)) if m.group("n_pow") else None
    lo, hi, mode = int(real[2], 0), int(real[3], 0), real[4]
    if not 0 <= lo < hi <= 1 << 32 or (mode != "all" and mode not in ROUTINE_ATTRS):
        err(f"routine-sweep: [{real[2]}, {real[3]}) must satisfy 0 <= lo < hi <= 2^32, and the mode one of rne rtz rdn rup rmm all")
        return 2
    attrs = ROUTINE_ATTRS if mode == "all" else (mode,)
    imgdir = os.environ.get("CFT_SWEEP_IMAGES") or "sweep-images"
    out(f"standin: env CFT_SWEEP_IMAGES={os.environ.get('CFT_SWEEP_IMAGES', '<unset>')}")
    out(f"standin: env CFT_SWEEP_STALL={os.environ.get('CFT_SWEEP_STALL', '<unset>')}")        # parcel M3Q: the tool's test hook, which a night's job must not inherit
    nkey = (name, m.group("t")) if m.group("n_nkey") else None
    have = nkey in ROUTINE_STANDIN_N_DIGESTS if nkey else name in ROUTINE_STANDIN_DIGESTS
    if do == "noimage" or not have:       # an n-keyed name at an n the generator does not build has no image (n = 4)
        stem = f"{name}-n{m.group('t')}" if m.group("n_nkey") else name
        err(f"routine-sweep: cannot read {imgdir}/{stem}-fp32-{attrs[0] if d is None else 'rne'}.cftp")
        return 2
    real_d = ROUTINE_STANDIN_N_DIGESTS[nkey] if nkey else ROUTINE_STANDIN_DIGESTS[name]
    if do == "digest" or (d is not None and d != real_d):
        want = real_d
        err(f"routine-sweep: {op} names digest {d or '00000000'}, the images' digest is {want if d != want else 'ffffffff'}")
        return 2
    art = os.environ.get("CFT_SOAK_ARTIFACT")
    if do == "software":
        art = None
    err(f"soaking the {'DEVICE' if art else 'software'} backend{': ' + art if art else ''}")
    err(f"oracle: MPFR {os.environ.get('CFT_STANDIN_MPFR') or '4.2.2'} with GMP 6.3.0, mpfr_ieee.h's emulation")
    for a in attrs:
        ninsn, nwords = (ROUTINE_POW_SIZES if name in ("pow", "powr") else ROUTINE_EXP_SIZES)[a]
        err(f"image {name} {a}: sha256 {hashlib.sha256((name + a).encode()).hexdigest()}, {ninsn} instructions, {nwords} words")
    if do.startswith(("oracleslow:", "devicestall")):
        routine_pace(do, hi - lo)
    err(f"{op} {mode}: device 0.000 s, oracle 0.000 s, 16384 lanes a call")
    enc = hi - lo - (1 if do == "short" else 0)
    cases = enc * len(attrs) - (1 if do == "shortcase" else 0)
    marks = routine_marks(name, attrs, lo, hi, do, fixed)
    fam = name in ROUTINE_FAMILY
    shown = {True: 0, False: 0}          # the family's exact-lane marks have a budget of sixteen of their own, the others another (routine_sweep.c: shown_e, shown_k)
    for a, lane, guess, wrong, off, ex in marks:
        if shown[ex and fam] < 16:
            shown[ex and fam] += 1
            out(f"  MARK {a} a=0x{lane:08x} guess=0x{guess:08x} {'WRONG' if wrong else 'right'}"
                f"{' (exact lane)' if ex and fam else ' (off the list)' if off else ''}")
    bad = do in ("fail", "mismatch")
    if bad:
        out(f"  MISMATCH {attrs[0]} a=0x{lo:08x} lib=0x3f800000 mpfr=0x3f800001")
        out(f"  FLAGS {attrs[0]} a=0x{lo:08x} lib=0x01 mpfr=0x00")
    out(f"{op} {mode}: {cases} cases, {int(bad)} value mismatches, {int(bad)} flag mismatches, "
        f"{enc - (1 if do == 'badenc' else 0)} encodings, 0 skipped")
    if do != "nomarks":
        counts = [sum(1 for k in marks if k[0] == a) if a in attrs else "-" for a in ROUTINE_ATTRS]
        total = sum(k for k in counts if k != "-") + (1 if do == "badmarks" else 0)
        out(f"{op} {mode}: {total} marked (rne {counts[0]}, rtz {counts[1]}, rdn {counts[2]}, rup {counts[3]}, rmm {counts[4]}), "
            f"{sum(1 for k in marks if k[4])} off the list, {sum(1 for k in marks if k[3])} guesses wrong")
        if fam and do != "exactmissing":
            out(f"{op} {mode}: {sum(1 for k in marks if k[5])} marked on an exact lane")
    return 1 if bad else 0

# The checks a slice of each exhaustive conversion/scaleB mode makes for every encoding of its operand:
# host/tools/clause5_soak.c's "Exhaustive modes" section, and hw/card_stress_lib.py's PER_ENCODING (the
# driver's tests hold this copy to the real tool's logs). cvtto32-all skips the pairs whose rounded value
# leaves the target's range; the stand-in does not know the operands, so it skips a third, which is
# only a count that adds up.
EXH_PER = {"conv32to64-all": 1, "cvtto32-all": 4, "cvtfrom32-all": 2, "cvtfrom64-all": 2,
           "scaleb32-all": 17, "scaleb32-wide": 568}

# The coverage wave's index-based modes (parcels HC and CL): op -> (the mode's indices, k checks an index, the skipped slots
# over its whole space). The stand-in cannot build the operands, so it SPREADS the whole space's skips evenly over the indices:
# a slice [lo, hi) skips g x (F(hi) - F(lo)) slots with F(x) = x x (whole skips / g) // indices (g = k where a skipped index
# skips all its k slots - the hard-case modes - and 1 for cvtto64-class, whose unit is a pair), so ANY partition of the space
# into slices gives the whole space's totals exactly, which is what the driver's whole-space check holds a covered item to.
# The suite holds this table equal to the library's, item for item. cvtto64-class's skips depend on the attribute.
IDX = {"div32-hard": (21235788, 4, 20596560), "div64-hard": (289685696, 4, 346253600), "sqrt64-hard": (4456448, 1, 2710696),
       "conv64to32-class": (136192, 1, 0), "rint64-class": (35840, 4, 0), "cvtto64-class": (40768, 4, None),
       "cvtfrom64-class": (50923, 1, 0), "scaleb64-class": (72648, 4, 0)}
CVTTO64_SKIPPED = {"rne": 72067, "rtz": 71588, "rdn": 77931, "rup": 71594, "rmm": 72086}
SCALEB_LIST = {"scaleb32": 17, "scaleb64": 27}       # the exponent lists random scaleB runs a batch against (clause5_soak.c)
# The wide modes of the divsqrt soak (parcel HXa; their catalog entries, parcel HXc): the eight hard spaces join IDX, the f64hard ones
# with div64-hard's and sqrt64-hard's figures (the tool's hard-space and hard-count name them so); the six fp32 slices and sixteen
# low-bit windows make one case an index over 2^32 indices and skip none (EXH_PER's 1). The suite holds both to the library's.
IDX.update({"div128-hard": (289931696, 4, 346256596), "div256-hard": (293864352, 4, 346250232),
            "sqrt128-hard": (4456448, 1, 2711437), "sqrt256-hard": (4456448, 1, 2710648),
            "div128-f64hard": IDX["div64-hard"], "div256-f64hard": IDX["div64-hard"],
            "sqrt128-f64hard": IDX["sqrt64-hard"], "sqrt256-f64hard": IDX["sqrt64-hard"]})
WIDE_FLAT = tuple([f"{op}{w}-f32" for op in ("sqrt", "recip") for w in (64, 128, 256)]
                  + [f"{op}{w}-win-{h}" for op in ("sqrt", "recip") for w in (128, 256) for h in ("ones", "zeros", "alt", "key")])
EXH_PER.update({op: 1 for op in WIDE_FLAT})
WIDE = WIDE_FLAT + ("div128-f64hard", "div256-f64hard", "sqrt128-f64hard", "sqrt256-f64hard",
                    "div128-hard", "div256-hard", "sqrt128-hard", "sqrt256-hard")
# The wide modes of the clause-5 soak (parcel HXb): its ten class spaces join IDX - k the tile's lanes at the format for rint and scaleB
# (2 at fp128, 1 at fp256), the four targets for cvtto, 1 for the rest, none skipped - and its two fp32 slices through the wide rint make
# one case an encoding (EXH_PER's 1). `dump <job> size` answers each space, which the driver's build step asks of an MPFR=1 build; a tool
# built without MPFR=1 (CFT_STANDIN_NO_WIDE=1) refuses every one with its usage text, exit 2, as the default clause5_soak.c does. The
# suite holds both tables to the library's.
IDX.update({"rint128-class": (137344, 2, 0), "rint256-class": (537600, 1, 0), "scaleb128-class": (317448, 2, 0),
            "scaleb256-class": (1370952, 1, 0), "conv128to64-class": (1979424, 1, 0), "conv256to128-class": (63208320, 1, 0),
            "cvtto128-class": (91872, 4, 0), "cvtto256-class": (205440, 4, 0), "cvtfrom128-class": (50923, 1, 0),
            "cvtfrom256-class": (50923, 1, 0)})
WIDE_C5_FLAT = ("rint128-f32", "rint256-f32")
EXH_PER.update({op: 1 for op in WIDE_C5_FLAT})
WIDE_C5 = ("rint128-class", "rint256-class", "scaleb128-class", "scaleb256-class") + WIDE_C5_FLAT + (
    "conv128to64-class", "conv256to128-class", "cvtto128-class", "cvtto256-class", "cvtfrom128-class", "cvtfrom256-class")


def wide_c5_oracle(op: str) -> str:
    """The clause-5 soak's wide modes' stderr line naming the oracle (clause5_soak.c's wide_run): MPFR through mpfr_c5.h's rules for the
    class modes - the version CFT_STANDIN_MPFR's, the pin's 4.2.2 by default - and the CPU's fp32 rint for the two fp32 slices."""
    if op in WIDE_C5_FLAT:
        return "oracle: the CPU's float, rint32's: the wide result must be the fp32 result widened (an exact identity)"
    return (f"oracle: MPFR {os.environ.get('CFT_STANDIN_MPFR') or '4.2.2'} with GMP 6.3.0, mpfr_ieee.h's emulation; "
            f"mpfr_c5.h's clause-5 rules")


def wide_oracle(op: str, mode: str) -> str:
    """The wide mode's stderr line naming its oracle, divsqrt_soak.c's wide_run (line 1944 on): the CPU's double at fp64, MPFR at fp128
    and fp256 - the version the stand-in says is CFT_STANDIN_MPFR's, the pin's 4.2.2 by default - and the ladder where there is one."""
    if op.startswith(("sqrt64", "recip64")):
        return f"oracle: the CPU's double{' (rmm rides its rne result: no ties)' if mode == 'rmm' else ''}; the ladder: the CPU's float"
    ladder = ("; the ladder: the CPU's float" if op.endswith("-f32")
              else "; the ladder: not under rmm for division (fp64 has ties, the CPU no rmm)" if op.startswith("div") and op.endswith("f64hard")
              and mode == "rmm" else "; the ladder: the CPU's double" if op.endswith("f64hard") else "")
    return f"oracle: MPFR {os.environ.get('CFT_STANDIN_MPFR') or '4.2.2'} with GMP 6.3.0, mpfr_ieee.h's emulation{ladder}"


def wide_ladder(op: str, mode: str, cases: int) -> str:
    """The ladder's own line (stdout, before the verdict) of a slice or f64hard mode, '' for the others: every case rounded back to the
    narrow format, none under rmm for an f64hard division."""
    if not (op.endswith("-f32") or op.endswith("f64hard")):
        return ""
    n = 0 if (op.startswith("div") and op.endswith("f64hard") and mode == "rmm") else cases
    return (f"  ladder: {n} of the {cases} cases rounded to {'fp32' if op.endswith('-f32') else 'fp64'} and checked against the "
            f"CPU's own, 0 value and 0 flag disagreements")


def idx_skipped(op: str, mode: str, lo: int, hi: int) -> int:
    space, k, whole = IDX[op]
    if whole is None:
        whole = CVTTO64_SKIPPED[mode]
    g = k if op.endswith("hard") else 1
    per = whole // g
    return g * ((hi * per) // space - (lo * per) // space)


def scaleb_cases(count: int, batch: int, ln: int) -> int:
    """Random scaleB's cases at a BATCH (clause5_soak.c drv_scaleb): a batch of n = min(left, BATCH) operands makes n x ln cases
    and takes that many off the count."""
    total, left = 0, count
    while left > 0:
        n = min(left, batch)
        total += n * ln
        left = left - n * ln if left > n * ln else 0
    return total


# What each other RANDOM op's tool prints as `cases` for a count: (cases a count, cases added to every slice). The tools' own counting, READ
# in host/tools/divsqrt_soak.c (run_batch: cases += n) and host/tools/clause5_soak.c (each drv_*; drv_cvtfrom's four source types; drv_next64's
# eight edge cases), and MEASURED with them as built at f707fa3b on the software backend at counts 1 to 20000 (hw/card_stress_fixtures/rnd-*.txt).
# This table is the stand-in's OWN, as scaleb_cases is: hw/card_stress_lib.py's RANDOM_CASES says the same, and the suite holds both to the
# real logs, so neither is the other's source. cvtto32 and cvtto64 are not here: the real tools print about 2.3 and 2.0 cases a count (the in-range
# lanes of four targets), the driver holds them to more than zero, and this prints the count.
RANDOM_PER = {"div32": (1, 0), "div64": (1, 0), "sqrt64": (1, 0), "rint64": (1, 0), "conv64to32": (1, 0), "conv32to64": (1, 0),
              "rem32": (1, 0), "rem64": (1, 0), "logb64": (1, 0), "class64": (1, 0), "cvtfrom32": (4, 0), "cvtfrom64": (4, 0),
              "nextup64": (1, 8), "nextdown64": (1, 8)}


def random_cases(op: str, count: int, batch: int) -> int:
    """A random slice's cases as the real tool prints them: random scaleB's at its BATCH (scaleb_cases), the table above for the rest, the
    count for an op that has no figure (cvtto32, cvtto64)."""
    if op in SCALEB_LIST:
        return scaleb_cases(count, batch, SCALEB_LIST[op])
    per = RANDOM_PER.get(op)
    return count if per is None else count * per[0] + per[1]


def chunk_of(argv0: str) -> int:
    """The pass size a chunked tool's name carries (divsqrt-soak-c16384, .exe or not), 0 for the default tool."""
    m = re.search(r"-c(\d+)(?:\.exe)?$", os.path.basename(argv0))
    return int(m.group(1)) if m else 0


def image_name(args) -> str:
    for a in args:
        low = os.path.basename(a).lower()
        if low.endswith(".xclbin"):
            for n in ("quad", "single", "deep"):
                if n in low:
                    return n
    art = os.environ.get("CFT_SOAK_ARTIFACT", "")
    for n in ("quad", "single", "deep"):
        if n in os.path.basename(art).lower():
            return n
    return ""


def rule_for(leg: str, image: str):
    sc = os.environ.get("CFT_STANDIN_SCENARIO")
    if not sc:
        return None
    state = os.environ.get("CFT_STANDIN_STATE") or os.path.dirname(sc)
    rules = json.load(open(sc))
    hit = None
    cache = {}
    for r in rules:
        if r.get("leg") != leg:
            continue
        if r.get("image") and r["image"] != image:
            continue
        if r.get("op") and r["op"] != OP:
            continue
        key = f"{leg}-{r.get('image') or 'any'}-{r.get('op') or 'any'}"
        if key not in cache:
            cache[key] = count(state, key)
        n = cache[key]
        if "nth" in r and n in r["nth"]:
            hit = r["do"]
        elif "from" in r and n >= r["from"] and n <= r.get("to", 10 ** 9):
            hit = r["do"]
    return hit


def sha_of(path: str):
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
            n += len(b)
    return h.hexdigest(), n


def find_xclbin(args):
    for a in args:
        if a.lower().endswith(".xclbin"):
            return a
    return None


def out(s: str = "") -> None:
    sys.stdout.write(s + "\n")
    sys.stdout.flush()


def err(s: str) -> None:
    sys.stderr.write(s + "\n")
    sys.stderr.flush()


def apply_misbehaviour(do: str, leg: str, xb) -> bool:
    """True when the behaviour ended the run; False for 'slow' (carry on afterwards)."""
    if do == "hang" or do == "hangdeaf":
        if do == "hangdeaf" and hasattr(signal, "SIGTERM"):
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
        state = os.environ.get("CFT_STANDIN_STATE")
        if state:
            with open(os.path.join(state, f"hang-{leg}-{os.getpid()}.pid"), "w") as fh:
                fh.write(str(os.getpid()))
        out("standin: hanging")
        time.sleep(10 ** 6)
        sys.exit(0)
    if do == "nodevice":
        err(f"device {xb}: no such device\n  opening device 0: (stand-in) xclbin not loadable")
        if leg == "soak":
            err(f"cft_open({xb}) failed: no such device")
        sys.exit(2)
    if do == "poison":
        err("device " + str(xb) + ": internal error\n  tile 2 (cft_krnl:{cft_krnl_2}) is already running "
            "when this handle opens it (stand-in)")
        sys.exit(2)
    if do == "garbage":
        out("(stand-in) a log with no verdict line")
        sys.exit(0)
    if do == "crash":
        err("(stand-in) segmentation fault")
        sys.exit(139)
    if do.startswith("slow:"):
        time.sleep(float(do[5:]))
        return False
    return False


PROBE_OPS = ("div", "sqrt", "rint", "scaleb", "fma", "mul", "add")        # host/tools/rate_probe.c's grid; the suite holds this copy to the library's
PROBE_FORMATS = ("fp32", "fp64", "fp128", "fp256")


def probe_rate(op: str, fmt: str, tile: str) -> float:
    """The elements a second this stand-in says a row ran at: NOT a measurement. It differs by format (the narrower the faster), by op and by tile, so that
    a table built from it shows a row, a column or a tile read from the wrong place; tile is the CFT_XRT_TILES value ('1', '1,3', 'all' or 'none')."""
    first = int(tile.split(",")[0]) if tile.split(",")[0].isdigit() else 0
    return float(8_000_000 // (1 + PROBE_FORMATS.index(fmt)) + 100_000 * PROBE_OPS.index(op) + 1_000 * first)


def main() -> int:
    argv = sys.argv[1:]
    if "--" not in argv:
        print("usage: card_stress_standin.py LEG -- <real argv>", file=sys.stderr)
        return 2
    leg = argv[0]
    real = argv[argv.index("--") + 1:]
    global OP
    OP = real[1] if leg == "soak" and len(real) > 1 else ""
    xb = find_xclbin(real)
    image = image_name(real)
    # the header goes to stderr for telemetry, whose stdout is parsed as the tool's own
    (err if leg == "telemetry" else out)("standin: would run: " + " ".join(real))
    if hasattr(os, "nice") and leg != "telemetry":
        # how the driver started this process: its niceness, and its parent's command line
        # (on Linux, the `timeout` wrapper), for the tests to hold to the stated policy
        out(f"standin: nice {os.nice(0)}")
        try:
            with open(f"/proc/{os.getppid()}/cmdline", "rb") as fh:
                out("standin: parent: " + fh.read().replace(bytes([0]), b" ").decode("utf-8", "replace").strip())
        except OSError:
            pass
    if leg == "soak":
        # what the driver's environment handed this job: the tests hold a host-pool job to "<unset>" for both
        # (a host job must not be able to name the card), and a card job to its image and its tile
        out(f"standin: env CFT_SOAK_ARTIFACT={os.environ.get('CFT_SOAK_ARTIFACT', '<unset>')} "
            f"CFT_XRT_TILES={os.environ.get('CFT_XRT_TILES', '<unset>')}")
    do = rule_for("soak" if leg == "soak" else leg, image) or ""
    fail = do == "fail"
    if do and do not in ("fail", "mismatch", "wrongsha", "wrongtiles", "software", "short", "shortcase", "badenc", "skipoff",
                         "nochunk", "wrongchunk", "defchunk", "marks", "offlist", "wrongguess", "manymarks", "nomarks", "badmarks",
                         "digest", "noimage") and not do.startswith(("oracleslow:", "devicestall")):
        apply_misbehaviour(do, leg, xb)

    tiles = int(os.environ.get("CFT_STANDIN_TILES") or (4 if "quad" in (xb or "") else 1))

    if leg == "telemetry":
        # NOT a tool's own text: the shape xbutil's JSON is BELIEVED to have, with values moving
        # a little each call so a trend exists. The driver reads numbers wherever they are.
        n = count(os.environ.get("CFT_STANDIN_STATE") or os.path.join(tempfile.gettempdir(), "card-stress-standin"),
                  "telemetry-values")
        rep = real[real.index("-r") + 1] if "-r" in real else "electrical"
        if rep == "thermal":
            doc = {"thermals": [{"location_id": "fpga0", "description": "FPGA Temperature", "temp_C": str(30 + n * 0.5)},
                                {"location_id": "hbm", "description": "HBM Temperature", "temp_C": str(32 + n * 0.25)}]}
        elif rep == "electrical":
            doc = {"power_consumption_watts": str(15.0 + 0.5 * (n % 7)),
                   "power_rails": [{"id": "12v_pex", "description": "12 Volts PCI Express",
                                    "voltage": {"volts": "12.1"}, "current": {"amps": str(1.2 + 0.1 * (n % 5))}}]}
        else:
            print("ERROR: unknown report " + rep, file=sys.stderr)
            return 1
        if "--output" in real:
            with open(real[real.index("--output") + 1], "w") as fh:
                json.dump(doc, fh)
            out("Successfully wrote the JSON file")
        else:
            out(json.dumps(doc))
        return 0

    if leg == "api-test":
        if fail:
            out("api-test: 3 FAILED")
            return 1
        out("api-test: all contract checks passed")
        return 0

    if leg.startswith("dt-"):
        sha, size = sha_of(xb)
        if do == "wrongsha":
            sha = "0" * 64
        if do == "wrongtiles":
            tiles = tiles + 1
        mode = "i" if "-i" in real else leg
        out("libcft build commit=0123456789abcdef tracked=clean untracked=none")
        out(f"device: backend xrt, {tiles} tile{'s' if tiles != 1 else ''}, contract 0x00000b00, "
            f"formats fp32 fp64 fp128 fp256")
        out(f"image: sha256 {sha}, {size} bytes, VERSION 0x00000b00, CAPS 0x19faffff, CAPS2 0x00187ffc")
        if mode == "i":
            if fail:
                out("\n23 checks, 1 failed")
                return 1
            out("\n23 checks, 0 failed")
            out("the device image's identity holds")
            return 0
        checks = {"dt-q8": 2733, "dt-full": 10373, "dt-r": 2416, "dt-b": 180}.get(leg, 100)
        if fail:
            out(f"\n{checks} checks, 2 failed")
            return 1
        out(f"\n{checks} checks, 0 failed")
        out("not on this device, each named above: NOT COMPARED 0 formats, 0 buffers legs, 0 opcodes "
            "and 0 other legs; NOT TESTED 5; NOT RUN 0")
        out("the device and the software backend agree on every case that RAN, bits and flags")
        return 0

    if leg == "card-segrun":
        if fail:
            out("  FAIL  the certificates made on this card: ...")
            out("== card-segrun: 6 checks, 1 failed")
            out("   logs kept in /nonexistent/stand-in")
            return 1
        out("  ok    the certificates made on this card: 695 checks, 0 failed, 0 skipped")
        out("== card-segrun: 6 checks, 0 failed")
        return 0

    if leg == "seq-check":
        dev = real[real.index("--device") + 1]
        out(f"device {dev}: backend xrt, {tiles} tiles, contract 0x00000b00, seq_features 0x7ff1f, "
            f"max_scratch 4096; the model runs at 4096 scratch slots a lane")
        out("\n1234 programs run through both implementations, 321 refused by both")
        if fail:
            out("3 DISAGREEMENTS")
            return 1
        out(f"the device ({dev}) and the golden model agree on every program it ran: deposits, counts, flags "
            f"and status, and every lane byte where asked; it refused by name every program needing a bit "
            f"it does not publish")
        return 0

    if leg in ("acceptance", "acceptance-rev8"):
        dev = real[real.index("--device") + 1]
        rev8 = leg == "acceptance-rev8"
        only = real[real.index("--only") + 1].split(",") if "--only" in real else None
        tgt = real[real.index("--target") + 1] if "--target" in real else None
        n = len(only) if only else (9 if rev8 else 20)
        slow = int(os.environ.get("CFT_STANDIN_ACCEPT_SECONDS") or 0)
        on = dev + (f" as {tgt}" if tgt else "")
        name = "acceptance rev8" if rev8 else "acceptance"
        if fail:
            out(f"\n== verdicts\nFAIL (stand-in)\n{name}: {n - 1} of {n} PASS on {on} (set); 100 checks ok, "
                f"2 failed, {slow} s")
            return 1
        out("\n== verdicts")
        out(f"{name}: {n} of {n} PASS on {on} (set); {n * 9 + 9} checks ok, 0 failed, {slow or 371} s")
        return 0

    if leg == "resident":
        if fail:
            out("2 row(s) FAILED a check")
            return 1
        out("every row: status clean, the same bytes on every unit, on repeat, and in software")
        return 0

    if leg == "selftest":
        if fail:
            out("CONFORMANCE FAILED: a case differs (stand-in)")
            return 1
        out("1224915 cases checked")
        return 0

    if leg == "rate-probe":
        # host/tools/rate_probe.c's lines (parcel TP), real argv [tool, artifact, seconds a row]; the rates are probe_rate's
        art, secs = real[1], float(real[2])
        tile = os.environ.get("CFT_XRT_TILES") or "all"
        out(f"standin: env CFT_XRT_TILES={os.environ.get('CFT_XRT_TILES', '<unset>')}")
        out(f"rate-probe: backend {'software' if do == 'software' else 'DEVICE ' + art}")
        out(f"rate-probe: N 4096, {secs:g} s a row, tile {tile}")
        nofmt = os.environ.get("CFT_STANDIN_PROBE_NOFMT") or ""
        red = refused = timed = 0
        for fmt in PROBE_FORMATS:
            for op in PROBE_OPS:
                if fmt == nofmt:
                    refused += 1
                    out(f"rate-probe: row op={op} format={fmt} tile={tile} refused=CFT_ERR_UNSUPPORTED why=operation or format not available on this device")
                    continue
                r = probe_rate(op, fmt, tile)
                calls = max(3, int(secs * r / 4096))
                elements = calls * 4096
                line = f"rate-probe: row op={op} format={fmt} tile={tile} elements={elements} seconds={elements / r:.4f} rate={elements / float(f'{elements / r:.4f}'):.1f}"
                timed += 1
                if fail:
                    red += 1
                    out(line + " check=red mismatched=1 flags_device=0x00 flags_software=0x00")
                else:
                    out(line + " check=ok")
        out(f"rate-probe: {len(PROBE_OPS) * len(PROBE_FORMATS)} rows, {timed} timed, {refused} refused, {red} red")
        out("rate-probe: A CHECK FAILED" if red else "rate-probe: every check ok")
        return 1 if red else 0

    if leg == "soak":
        op = real[1]
        if op == "list" or ROUTINE_OP.match(op):
            return routine_main(real, do)           # parcel M4X2: host/tools/routine_sweep.c
        if op == "hard-space" and len(real) == 3:
            # the tool's hard-space line for an index mode (divsqrt_soak.c, hard_space_cmd and whard_space_cmd: its first line; the
            # segments are not here), which the driver's build step asks of an MPFR=1 build; CFT_STANDIN_NO_WIDE=1 is a tool built
            # without MPFR, which knows no wide mode and refuses it as the default build refuses any mode it does not have, exit 2
            m = real[2]
            if m in IDX and m.endswith("hard") and not (m in WIDE and os.environ.get("CFT_STANDIN_NO_WIDE")):
                out(f"{m} k={IDX[m][1]} total={IDX[m][0]}")
                return 0
            if m in WIDE_FLAT and not os.environ.get("CFT_STANDIN_NO_WIDE"):
                out(f"{m} k=1 total={1 << 32}\n{'fp32' if m.endswith('-f32') else 'L'} 0 {1 << 32}")
                return 0
            err(f"unknown hard-case mode {m}")
            return 2
        if op == "dump" and len(real) == 4 and real[3] == "size" and real[2] in WIDE_C5:
            # the clause-5 soak's `dump <job> size` of a wide mode (clause5_soak.c, wclass_dump), which the driver's build step asks of an
            # MPFR=1 build; a tool built without MPFR=1 has no such job and prints its usage, exit 2
            if os.environ.get("CFT_STANDIN_NO_WIDE"):
                err(f"usage: {real[0]} rint32 <lo> <hi> <rne|rtz|rdn|rup|rmm>")
                return 2
            out(str(1 << 32 if real[2] in WIDE_C5_FLAT else IDX[real[2]][0]))
            return 0
        tail = ""                 # the exhaustive modes' ", E encodings, S skipped" clause
        refuse = None             # a range the tool refuses by name, after its backend line, exit 2
        chunk = chunk_of(real[0])
        if op in WIDE and os.environ.get("CFT_STANDIN_NO_WIDE"):
            refuse, cases, mode = f"unknown op {op}", 0, real[4]    # a tool built without MPFR=1 (divsqrt_soak.c's main): exit 2, no verdict
        elif op in WIDE_C5 and os.environ.get("CFT_STANDIN_NO_WIDE"):
            # the clause-5 soak built without MPFR=1 (clause5_soak.c's main): its usage text, exit 2, no verdict
            refuse, cases, mode = f"usage: {real[0]} rint32 <lo> <hi> <rne|rtz|rdn|rup|rmm>", 0, real[4]
        elif op in WIDE_FLAT and not 0 <= int(real[2], 0) < int(real[3], 0) <= 1 << 32:
            refuse = f"need 0 <= lo < hi <= {1 << 32} (the indices of {op}), got [{real[2]}, {real[3]})"
            cases, mode = 0, real[4]
        elif op in WIDE_C5_FLAT and not 0 <= int(real[2], 0) < int(real[3], 0) <= 1 << 32:
            refuse = f"need 0 <= lo < hi <= 2^32 (the encodings of a 32-bit operand), got [{real[2]}, {real[3]})"
            cases, mode = 0, real[4]
        elif op in IDX:
            lo, hi = int(real[2], 0), int(real[3], 0)
            space, k, _w = IDX[op]
            mode = real[4]
            if not 0 <= lo < hi <= space:
                refuse = f"need 0 <= lo < hi <= {space} (the indices of {op}), got [{real[2]}, {real[3]})"
                cases = 0
            else:
                enc = hi - lo - (1 if do == "short" else 0)
                skipped = idx_skipped(op, mode, lo, lo + enc) + (1 if do == "skipoff" else 0)
                cases = enc * k - skipped - (1 if do == "shortcase" else 0)       # skipoff: skipped one slot more, cases one fewer, the sum k x E
                if skipped and op == "cvtto64-class":
                    out(f"  skipped {skipped} lane-target pairs outside the target range (invalid table is model-pinned)")
                tail = f", {enc - (1 if do == 'badenc' else 0)} encodings, {skipped} skipped"
        elif op in ("sqrt32", "rint32", "nextup32", "nextdown32", "logb32", "class32") or op in EXH_PER:
            lo, hi = int(real[2], 0), int(real[3], 0)
            cases = hi - lo + (8 if op in ("nextup32", "nextdown32") else 0)
            mode = real[4] if len(real) > 4 else ("rne" if op == "conv32to64-all" else "-")
            if op in EXH_PER:
                enc = hi - lo - (1 if do == "short" else 0)
                skipped = (enc * EXH_PER[op]) // 3 if op == "cvtto32-all" else 0
                cases = enc * EXH_PER[op] - skipped - (1 if do == "shortcase" else 0)
                if skipped:
                    out(f"  skipped {skipped} lane-target pairs outside the target range "
                        f"(invalid table is model-pinned)")
                tail = f", {enc - (1 if do == 'badenc' else 0)} encodings, {skipped} skipped"
        else:
            # a random op: the cases the real tool prints for the count (random_cases above); the chunked tools' BATCH sets scaleB's rounding,
            # and the default tools' is 4096 (before 2026-10-22 a default tool's scaleB printed the count here, which no tool does)
            cases = random_cases(op, int(real[2], 0), chunk or 4096) - (1 if do == "shortcase" else 0)      # shortcase: ONE CASE too few
            mode = real[4] if len(real) > 4 else ("rne" if op == "conv32to64" else "-")
        art = os.environ.get("CFT_SOAK_ARTIFACT")
        if do == "software":
            art = None            # a soak that fell back to the software backend
        err(f"soaking the {'DEVICE' if art else 'software'} backend{': ' + art if art else ''}")
        if do == "wrongchunk":
            n = (chunk or 4096) * 2
            err(f"soaking with BATCH {n} and CFT_CHUNK {n} (the defaults are 4096)")
        elif do == "defchunk" and not chunk:
            err("soaking with BATCH 16384 and CFT_CHUNK 16384 (the defaults are 4096)")
        elif chunk and chunk != 4096 and do != "nochunk":
            err(f"soaking with BATCH {chunk} and CFT_CHUNK {chunk} (the defaults are 4096)")
        if refuse:
            err(refuse)
            return 2
        if op in WIDE:
            err(wide_oracle(op, mode))          # the wide modes name their oracle on stderr before they run (wide_run)
        elif op in WIDE_C5:
            err(wide_c5_oracle(op))             # so do the clause-5 soak's (its wide_run)
        rate = float(os.environ.get("CFT_STANDIN_SOAK_RATE") or 0)
        if rate > 0:
            time.sleep(cases / rate)
        ladder = wide_ladder(op, mode, cases) if op in WIDE else ""
        if do == "mismatch":
            out(f"  MISMATCH {mode if mode != '-' else op} a=0x3f800001 lib=0x3f800000 cpu=0x3f800001")
            out(f"  FLAGS {mode if mode != '-' else op} a=0x3f800002 lib=0x01 cpu=0x00")
            if ladder:
                out(ladder)
            out(f"{op} {mode}: {cases} cases, 1 value mismatches, 1 flag mismatches{tail}")
            return 1
        if ladder:
            out(ladder)                         # the ladder's line, before the verdict (wide_run)
        out(f"{op} {mode}: {cases} cases, 0 value mismatches, 0 flag mismatches{tail}")
        return 0

    print(f"card_stress_standin: no stand-in for leg {leg!r}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
