#!/usr/bin/env python3
# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
"""Parcel M3X2 (2026-11-24) added the pow family: pow and powr (-x: x fixed, y swept; -y: y fixed, x swept) and pown, rootn and compound (-n<token>), the tool's exact class
(`routine-sweep exact`, held in `marks` against golden's _pow_dyadic, _pown_dyadic and _rootn_dyadic), the generator's n-keyed names and the eighteen of the lists below. Every leg that
needs MPFR 4.2.0 (powr, rootn, compound) is SKIPPED BY NAME, with the MPFR the tool links, where the host's is older (WSL cft2204's 4.1.0): it is counted as a skip and never passes.
Test of routine-sweep (host/tools/routine_sweep.c, parcel M4X), its oracle header (host/tools/mpfr_tfn.h) and its image generator
(host/tools/gen_sweep_images.py), on the software backend. POSIX with make, a C compiler and MPFR and GMP to link (the system's:
WSL cft2204's MPFR 4.1.0 and GMP 6.2.1, on which mpfr_tfn.h builds for the thirteen routines); python3 with mpmath and pytest, which
python/tests/mathlib_harness.py needs. Skipped by name without any of them. The model is hw/test_c5_wide.py.

    python3 hw/test_routine_sweep.py [--only GROUP,...] [--names exp,sin] [--slice-bits 16] [--rate-lanes 262144]
                                     [--baseline-tree DIR] [--keep]

It builds the tool in a scratch copy of host/ (make routine-sweep positive-run) and its images with the generator, and runs, niced,
one process at a time:
  build     the tool builds with no warning (CONTROL: without the `#pragma GCC diagnostic` lines around mpfr_tfn.h it warns of
            unused functions, so the pragma takes a real warning away); `list` names the thirteen, each with a digest and none
            `no image` (the generator builds all thirteen), the digests the generator's manifest gives
  images    the generator is deterministic (twice into two directories: every file equal); each of the twelve one-operand routines' (the thirteen but atan2) image and bank run
            through positive-run deposit mathlib.evaluate's bits (and routines.run's) on 200 lanes under rne and 32 under each other
            attribute
  oracle    `routine-sweep oracle` against transcend.compute, bits and flags, for ALL THIRTEEN under all five attributes over the
            fp32 pools (mathlib_harness.pools and edge_pool, transcend_check's unary_pool, trig_pool and radian_pool) and the
            special classes (zeros, infinities, quiet and signalling NaNs, the subnormal and normal ends, +-1, the neighbours of
            every power of two from 2^-149 to 2^127, exp's and exp2's overflow and underflow edges, exp2's tie at emin - p, log1p's
            and expm1's -1 edges), and atan2 over the nine x of M4X's list against the pools' y
  agree     for each of --names (default the nine; atan, asin, acos and atan2 by --names; atan2 at three of its x) and each attribute, two 256-lane slices: the tool passes them, and every unmarked lane's
            mathlib.evaluate answer is the oracle's (so a lane the tool calls right is the fragment's own), and the tool's marks
            are evaluate's
  marks     exp's five marking lanes under each attribute (0, 5, 5, 5, 0 over slices that hold them, none off the list, no guess
            wrong); and at volume, images built with --bound-shift 34 (G' = 6): the tool's marks and wrong guesses over a 2^14
            slice equal Python's count over the same lanes
  whole     each of --names (default the nine) under `all` over four slices of 2^slice-bits (16): around 1, in the tiny range, large, negative -
            E the slice, cases = 5 E, nothing skipped, and L.parse_soak accepting it with cover {E, per_encoding 5}; each single
            attribute over one slice
  fast      CFT_SWEEP_ORACLE_CHECK=1 over the first 2^13 lanes of those slices: no difference between the fast path and
            ieee_tfn_oracle; CONTROL: a fast path that rounds rup as rtz is red
  refuse    an empty, reversed, past-2^32, negative or non-numeric range; a missing, a bad attribute; an unknown name, a name with
            no image; a bad x; a digest that is not the images'; a truncated image, a truncated bank, a missing marks file: each
            exit 2 and nothing run
  sabotage  CFT_SOAK_SABOTAGE=1, =2 and =3 exit 1 and name what they should, on --names (default the nine) (=3 on images with marks: --bound-shift 34); the same
            slice passes without
  plants    each built by the generator or a patch of the scratch copy, red where it says, its control green: exp table_entry (value
            mismatches), sin inf_flag_dropped (flag mismatches, no value mismatch), log1p pminn_dropped under rtz (flag mismatches),
            exp mark_silenced under rtz (flag mismatches by the .marks list and no value mismatch), raw_tfn given the wrong attribute
            (value mismatches), the tool stopping one lane early (parse_soak's cover rule refuses it)
  rule      atan2's tiny-quotient rule in the tool (`routine-sweep rule <op>`, and a sweep's judge): its classes (must mark, band, none) equal
            mathlib_inv_harness's (_tq_shape with _tq_band_tw: t < lo, lo <= t < hi) on lanes at both band edges of each of the nine x
            and four more (3, 0x3fffffff, a small normal x, a subnormal one), both signs of y, exact quotients among them, each x
            held to have must, band and out lanes in its set (or none at all where x has no rule); a sweep over a slice of must, band and
            out lanes is green, its rule line equal to the classes' counts; images built with --plant range_off and --plant range_low
            fail over a slice of must-mark lanes by the rule's name (CONTROL: the plain images pass the same slice), and a tool whose
            rule is doctored (no must-mark range; an edge moved) is red where the plants are green or the classes differ; with
            --baseline-tree DIR (a directory holding the baseline's host/), exp, log1p and tan slices give stdout byte for byte the
            baseline binary's
  unchanged (with --baseline-tree DIR, a directory holding the baseline's host/; needs MPFR 4.2) mpfr-check's output for
            CFT_MPFR_PHASES=transcend,trig,radian,table91 CFT_MPFR_FORMATS=fp32 `mpfr-check 24 7` is the baseline's, byte for byte, its
            first (version) line apart. Skipped by name on MPFR 4.1.
  rate      no assertion: each of --names (default the nine) under `all` over --rate-lanes (2^18) lanes on the software backend: the `device s`,
            `oracle s` line and lanes a second
  lines     (parcel M3Q) the tool's two lines of what it is doing: the progress line (CFT_SWEEP_PROGRESS_S) in a run, its `done` rising to the slice's size and the verdict
            lines judged as before; none at 0, a bad value refused; and the stop line a TERM gets, in a device call and in the oracle (CFT_SWEEP_STALL holds the first call
            there), with the seconds of the phase in flight in its figures; none under SIGKILL (the check's own negative), and none from a tool built without the handler
  legs      the judges this file uses, each leg of each failing alone on doctored input, and green on the real one

Prints one line a group and a last line "routine-sweep test: N checks, F failed, S skipped".
"""
from __future__ import annotations

import filecmp
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "python"))
sys.path.insert(0, os.path.join(ROOT, "python", "tests"))
sys.path.insert(0, os.path.join(ROOT, "host", "tests"))
import card_stress_lib as L  # noqa: E402
import test_c5_exhaustive as X  # noqa: E402  (copy_tree, patch_once, NICE)

CHECKS = 0
FAILS: list = []
SKIPS: list = []
NICE = X.NICE
ATTRS = ("rne", "rtz", "rdn", "rup", "rmm")
NINE = ("exp", "exp2", "expm1", "log", "log2", "log1p", "sin", "cos", "tan")
TWELVE = NINE + ("atan", "asin", "acos")           # the one-operand routines; atan2 (two operands) is the thirteenth
THIRTEEN = TWELVE + ("atan2",)
NKEYED = ("pown", "rootn", "compound")                # the integer-operand names: one set of five images a n (parcel M3X2)
EIGHTEEN = THIRTEEN + ("pow", "powr") + NKEYED        # routine_sweep.c's RTNS, in its order
N_LIST = (2, -2, 3, -3, 17, 2 ** 31 - 1, -2 ** 63)    # the seven n; gen_sweep_images.py's N_LIST and routine_sweep.c's NLIST are the two copies (held equal in `build`)
NEEDS_42 = ("powr", "rootn", "compound")              # mpfr_powr, mpfr_rootn_si and mpfr_compound_si exist from MPFR 4.2.0: the legs on them are SKIPPED BY NAME below it
PXS = (0x40400000, 0x3f000000)                         # the x a pow slice fixes (y swept): 3, whose y = 2 is exact, and 0.5
PYS = (0x40000000, 0x3fc00000)                         # the y a pow slice fixes (x swept): 2, the exact family's, and 1.5
# the nine x of M4X's brief (item 8): 1, -1, 1 + ulp, 2^40, the largest normal, the smallest normal, a subnormal, two full significands
X9 = (0x3f800000, 0xbf800000, 0x3f800001, 0x53800000, 0x7f7fffff, 0x00800000, 0x00000003, 0x3fb504f3, 0xc0490fdb)
MARKS_LINE = re.compile(r"^(\S+) (\S+): (\d+) marked \(rne (\S+), rtz (\S+), rdn (\S+), rup (\S+), rmm (\S+)\), (\d+) off the list, "
                        r"(\d+) guesses wrong$", re.M)
FIVE = (0x33ffffff, 0x347ffffe, 0x34fffffc, 0xb4800001, 0xb5000002)    # exp's marking lanes under rtz, rdn and rup
PRAGMAS = ('#pragma GCC diagnostic push\n', '#pragma GCC diagnostic ignored "-Wunused-function"\n',
           '#pragma GCC diagnostic ignored "-Wunused-variable"\n', '#pragma GCC diagnostic ignored "-Wunused-const-variable"\n',
           '#pragma GCC diagnostic pop\n')


def check(name: str, ok: bool, detail: str = "") -> bool:
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(f"{name}: {detail}")
        print(f"  FAIL  {name}  {detail}"[:420])
    return bool(ok)


def skip(name: str, why: str) -> None:
    SKIPS.append(f"{name}: {why}")
    print(f"  SKIP  {name} - {why}")


class Sweep:
    """A built routine-sweep and the images directory it reads."""

    def __init__(self, path: str, imgs: str):
        self.path, self.imgs = path, imgs

    def raw(self, *args, env=None, imgs=None, stdin=None, timeout: int = 900):
        e = dict(os.environ)
        e.pop("CFT_SOAK_ARTIFACT", None)                 # an agent's run never names a card
        e["CFT_SWEEP_IMAGES"] = imgs or self.imgs
        e.update(env or {})
        p = subprocess.run(NICE + [self.path] + [str(a) for a in args], capture_output=True, text=True, timeout=timeout, env=e,
                           input=stdin)
        return p.returncode, p.stdout, p.stderr

    def run(self, op, lo, hi, mode, **kw):
        """(rc, stdout + stderr, the verdict match or None)."""
        rc, out, err = self.raw(op, lo, hi, mode, **kw)
        return rc, out + err, L.SOAK_LINE.search(out)


def judge_run(rc, text, op, mode, lo, hi, k):
    """What every passing slice must meet: exit 0; the one verdict, for this op and mode; no value or flag mismatch; E the slice;
    cases = k E; nothing skipped; no disagreement line; L.parse_soak accepting it, unedited, under its cover rule."""
    ms = list(L.SOAK_LINE.finditer(text))
    if len(ms) != 1:
        return False, f"{len(ms)} verdict lines: rc {rc}: {text[-200:]}"
    m = ms[0]
    cases, vm, fm, enc, skp = int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7))
    if (m.group(1), m.group(2)) != (op, mode):
        return False, f"the verdict is for {m.group(1)} {m.group(2)}"
    if rc != 0:
        return False, f"rc {rc}: {text[:300]}"
    if vm or fm or L.SOAK_DISAGREE.search(text):
        return False, f"{vm} value and {fm} flag mismatches: {text[:300]}"
    if enc != hi - lo or cases != k * enc or skp != 0:
        return False, f"{cases} cases, {enc} encodings, {skp} skipped for a slice of {hi - lo} at k = {k}"
    try:
        v = L.parse_soak(text, rc, op, mode, None, k * (hi - lo), {"encodings": hi - lo, "per_encoding": k})
    except L.VerdictError as ex:
        return False, f"refused by parse_soak: {ex}"
    return (True, "") if v.ok else (False, "parse_soak says it failed")


def marks_of(text):
    """(M, [rne..rmm as ints or None], O, W) from the marks line."""
    m = MARKS_LINE.search(text)
    if not m:
        return None
    cols = [None if g == "-" else int(g) for g in m.group(4, 5, 6, 7, 8)]
    return int(m.group(3)), cols, int(m.group(9)), int(m.group(10))


def counts(m):
    return int(m.group(3)), int(m.group(4)), int(m.group(5))


def have_mpmath() -> bool:
    try:
        import mpmath  # noqa: F401
        import pytest  # noqa: F401
        return True
    except ModuleNotFoundError:
        return False


def mods():
    from cft_golden import FP32, mathlib as ml, routines, softfloat as sf, transcend as T
    import mathlib_harness as har
    return FP32, ml, routines, sf, T, har


def gen(outdir, *args):
    p = subprocess.run(NICE + [sys.executable, "-B", os.path.join(ROOT, "host", "tools", "gen_sweep_images.py"), "--out", outdir]
                       + list(args), capture_output=True, text=True, timeout=900)
    return p.returncode, p.stdout + p.stderr


def ntoken(n):
    """The op word's n token: decimal digits, m for a minus (routine_sweep.c's ntoken, the generator's)."""
    return ("m" if n < 0 else "") + str(abs(n))


def base_of(key):
    """A manifest key's routine name: pown-n3 is pown."""
    return key.split("-n")[0]


def label_of(key):
    """The `list` row's label of a manifest key (pown-n3: pown-f32-n3; exp: exp-f32)."""
    b = base_of(key)
    return f"{b}-f32" + (key[len(b):] if key != b else "")


def gen_account(manifest):
    """The generator's own account of what it built (send-back 1 of parcel M4X2): (BUILT, SKIPPED) - BUILT the (name, digest) of each `digest` line, in the order
    written, SKIPPED the names of its `skipped <name> not built at fp32` lines. The test follows these, so that a routine built later (parcel M4F1's atan) breaks
    no figure here; what must stay true is held by account_problems."""
    return (re.findall(r"^digest (\S+) ([0-9a-f]{8})$", manifest, re.M), re.findall(r"^skipped (\w+) not built at fp32$", manifest, re.M))


def account_problems(built, skipped):
    """What is wrong with a generator's account: BUILT and SKIPPED must be disjoint, a name once each (an n-keyed name once at each n of N_LIST, in order: pown-n2 ...),
    and together the tool's eighteen, BUILT in the tool's order."""
    keys = [n for n, _ in built]
    names = []
    for k in keys:
        if base_of(k) not in names:
            names.append(base_of(k))
    p = []
    if len(set(keys)) != len(keys) or len(set(skipped)) != len(skipped):
        p.append("a name twice")
    if set(names) & set(skipped):
        p.append(f"both built and skipped: {sorted(set(names) & set(skipped))}")
    if [n for n in EIGHTEEN if n not in names and n not in skipped]:
        p.append(f"neither built nor skipped: {[n for n in EIGHTEEN if n not in names and n not in skipped]}")
    if [n for n in names + list(skipped) if n not in EIGHTEEN]:
        p.append("a name that is not one of the eighteen")
    if names != [n for n in EIGHTEEN if n in names]:
        p.append("built names not in the tool's order")
    for n in names:
        if n in NKEYED and [k for k in keys if base_of(k) == n] != [f"{n}-n{ntoken(v)}" for v in N_LIST]:
            p.append(f"{n} is not built at each n of N_LIST in order")
        if n not in NKEYED and [k for k in keys if base_of(k) == n] != [n]:
            p.append(f"{n} is not built once")
    return p


def digest_judge(built, table):
    """The build step's rule (hw/card_stress.py, `routine images`): every row of the table must be among the built names with an equal digest, in the table's
    order - a row the generator skipped, or whose digest differs, fails by name (so does a table whose order is not the generator's); a built name with no row is NAMED
    and does not fail. Returns (failures, named)."""
    d = dict(built)
    fails = []
    for n, dg in table.items():
        if n not in d:
            fails.append(f"{n}: no digest line (skipped, or not built)")
        elif d[n] != dg:
            fails.append(f"{n}: the generator's digest is {d[n]}, the table's {dg}")
    if not fails and [n for n, _ in built if n in table] != list(table):
        fails.append("the table's order is not the generator's")
    return fails, [n for n, _ in built if n not in table]


def build_tool(tree: str, label: str, targets=("routine-sweep",)):
    """make in tree/host: (log, rc)."""
    p = subprocess.run(NICE + ["make", "-C", os.path.join(tree, "host"), "-j4"] + list(targets), capture_output=True, text=True,
                       timeout=900)
    return p.stdout + p.stderr, p.returncode


def plant_tool(built_tree: str, work: str, name: str, edits: list):
    """A copy of the built tree with each (file under host/, old, new) edit applied exactly once, rebuilt: its Sweep path or None."""
    tree = X.copy_tree(built_tree, os.path.join(work, "plant-" + name))
    for rel, old, new in edits:
        X.patch_once(os.path.join(tree, "host", *rel.split("/")), old, new, name)
    log, rc = build_tool(tree, name)
    exe = os.path.join(tree, "host", "routine-sweep")
    if rc != 0 or not os.path.exists(exe):
        print(f"  build of plant {name} failed (rc {rc}): {log[-500:]}")
        return None
    return exe


# ---------------------------------------------------------------------------------------------------
# the lanes
# ---------------------------------------------------------------------------------------------------

def special_lanes():
    out = {0x00000000, 0x80000000, 0x7f800000, 0xff800000, 0x7fc00000, 0xffc00000, 0x7fc00001, 0x7fffffff, 0x7f800001,
           0x7fa00000, 0xff800001, 0xffbfffff, 0x00000001, 0x80000001, 0x007fffff, 0x807fffff, 0x00800000, 0x80800000,
           0x7f7fffff, 0xff7fffff, 0x3f800000, 0xbf800000, 0x3f7fffff, 0x3f800001, 0xbf7fffff, 0xbf800001}
    for e in range(0, 255):                              # the neighbours of every power of two, both signs: every tiny gate
        for d in (-2, -1, 0, 1, 2):
            for s in (0, 0x80000000):
                v = (e << 23) + d
                if 0 <= v < 0x7f800000:
                    out.add(v | s)
    for x in (-1.0, -150.0, -149.0, -126.0, 88.72283935546875, -103.97, -87.33, 128.0, 127.99999, -150.00001):
        import struct
        b = struct.unpack("<I", struct.pack("<f", x))[0]
        out.update({(b + d) & 0xffffffff for d in (-3, -2, -1, 0, 1, 2, 3)})
    return out


def oracle_lanes(fn):
    FP32, ml, routines, sf, T, har = mods()
    import transcend_check as tc
    out = set(har.pools(FP32)) | special_lanes()
    for f in ("exp", "exp2", "expm1", "log", "log2", "log1p"):
        try:
            out |= set(har.edge_pool(FP32, f))
        except (ValueError, KeyError):
            pass
    for pool in (tc.unary_pool(FP32, 60, 7), tc.trig_pool(FP32, 60, 7), tc.radian_pool(FP32, 60, 7)):
        out |= set(pool)
    return sorted(out)


def tool_oracle(tool, op, attr, lanes, env=None):
    """routine-sweep oracle: {lane: (bits, flags)}, or (None, message)."""
    rc, out, err = tool.raw("oracle", op, attr, stdin="".join(f"{x:08x}\n" for x in lanes), env=env)
    rows = [ln.split() for ln in out.splitlines()]
    if rc != 0 or len(rows) != len(lanes):
        return None, f"rc {rc}, {len(rows)} lines for {len(lanes)} lanes: {err[-200:]}"
    return {int(a, 16): (int(b, 16), int(c, 16)) for a, b, c in rows}, ""


def diff_oracle(got, want):
    """The lanes where {lane: (bits, flags)} differ: [(lane, got, want)], and a lane-count difference is one more."""
    bad = [(x, got.get(x), w) for x, w in want.items() if got.get(x) != w]
    if len(got) != len(want):
        bad.append((-1, len(got), len(want)))
    return bad


# ---------------------------------------------------------------------------------------------------
# the groups
# ---------------------------------------------------------------------------------------------------

def mpfr_version(tool):
    """(major, minor, patch, text) of the MPFR the tool links, from its oracle line; (0, 0, 0, '?') if it says none."""
    rc, out, err = tool.raw("oracle", "exp-f32", "rne", stdin="")
    m = re.search(r"^oracle: MPFR (\d+)\.(\d+)\.(\d+)\S* with GMP", err, re.M)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), f"{m.group(1)}.{m.group(2)}.{m.group(3)}") if m else (0, 0, 0, "?")


def has_42(tool):
    return mpfr_version(tool)[:3] >= (4, 2, 0)


def skip_leg(group, name, tool):
    skip(f"{group}: {name}", f"needs MPFR 4.2.0, this build has {mpfr_version(tool)[3]}")


def expected_rows(built, skipped):
    """The `list` rows the generator's account says: [(label, kind)], kind `digest` or `no image`, in the tool's order: one row for each built name, seven for a built
    n-keyed name (one for each n, N_LIST's order), one `no image` row for a name that has none."""
    rows = []
    for n in EIGHTEEN:
        ks = [k for k, _ in built if base_of(k) == n]
        rows += [(label_of(k), "digest") for k in ks] if ks else [(f"{n}-f32", "no image")]
    return rows


def group_build(tool, log, tree, work, imgs, manifest):
    warns = [ln for ln in log.splitlines() if "warning:" in ln]
    check("build: the build of the whole library and the tool prints no warning (WSL's MPFR 4.1.0 builds mpfr_tfn.h)", not warns,
          f"{warns[:3]}")
    ctl = X.copy_tree(tree, os.path.join(work, "nopragma"))
    for line in PRAGMAS:
        X.patch_once(os.path.join(ctl, "host", "tools", "routine_sweep.c"), line, "", "no pragma")
    exe = os.path.join(ctl, "host", "routine-sweep")
    if os.path.exists(exe):
        os.remove(exe)
    clog, _rc = build_tool(ctl, "the build without the diagnostic pragma")
    cw = [ln for ln in clog.splitlines() if "warning:" in ln]
    check("build: CONTROL - the same source without its `#pragma GCC diagnostic` lines warns of mpfr_tfn.h's unused functions "
          "(-Wunused-function), so the pragma takes a real warning away", any("unused" in w for w in cw), f"{cw[:2]}")
    rc, out, err = tool.raw("list")
    rows = out.splitlines()
    names = [r.split("-f32")[0] for r in rows]
    built, skipped = gen_account(manifest)
    check("build: `list` names the eighteen, in the order of the brief (a name that has images at each n has a row for each, so its name repeats)",
          rc == 0 and list(dict.fromkeys(names)) == list(EIGHTEEN), f"rc {rc} {names}")
    dig = {label_of(k): v for k, v in built}
    listed = {r.split(":")[0]: re.search(r"digest (\S+)$", r).group(1) for r in rows if "digest" in r}
    check("build: `list` gives each routine the generator built (its `digest` lines) the digest the generator's manifest gives (two implementations of the same hash "
          "over five images and banks)", listed == dig and len(built) > 0, f"{listed} {dig}")
    noimg = [r.split("-f32")[0] for r in rows if r.endswith("no image")]
    want_rows = expected_rows(built, skipped)
    got_rows = [(r.split(":")[0], "no image" if r.endswith("no image") else "digest") for r in rows]
    check("build: `list` has exactly the rows the generator's account gives (derived from it: five images and a digest for each built name, a row for each of the seven n of an n-keyed name "
          "that is built, one `no image` row for a name that has none), in the tool's order", got_rows == want_rows and noimg == skipped and not account_problems(built, skipped),
          f"{rows} {built} {skipped}")
    # the same comparison on doctored accounts: an n-keyed name built at its seven n has seven rows where `list` shows one `no image` row, so today's rows are not those
    # (parcel M3CR: pown, rootn and compound are all built; the doctored account takes compound as skipped, which is what `list` said before parcel M3F3)
    fb = [x for x in built if base_of(x[0]) != "compound"]
    fake_rows = expected_rows(fb, list(skipped) + ["compound"])
    check("build: RED - the `list` check above, evaluated on lists in memory, is red when `list` says `no image` for a name the account did not skip (a doctored noimg with one built name added), "
          "when a built name is dropped, and when compound is taken as skipped (one `compound-f32: no image` row for the seven rows `list` has: a pattern that reads only `<name>-f32: ` rows would not see them)",
          not (noimg + [built[0][0]] == skipped) and got_rows[1:] != want_rows and fake_rows != got_rows and ("compound-f32", "no image") in fake_rows
          and len([r for r in got_rows if r[0].startswith("compound-f32-n")]) == 7 and ("compound-f32", "no image") not in got_rows, "")
    rc, out, err = tool.raw("list", imgs=os.path.join(work, "nowhere"))
    check("build: `list` with no images directory says `no image` eighteen times, one row a name and none for an n", rc == 0 and out.count("no image") == 18
          and len(out.splitlines()) == 18, out[:200])
    csrc = open(os.path.join(tree, "host", "tools", "routine_sweep.c")).read()
    gsrc = open(os.path.join(tree, "host", "tools", "gen_sweep_images.py")).read()
    nl = re.search(r"NLIST\[NNLIST\] = \{ ([^}]*) \};", csrc)
    c_ns = [(-2 ** 63 if t.strip() == "INT64_MIN" else int(t)) for t in nl.group(1).split(",")] if nl else None
    gn = re.search(r"^N_LIST = \(([^)]*)\)", gsrc, re.M)
    g_ns = [eval(t.strip(), {}) for t in gn.group(1).split("#")[0].split(",") if t.strip()] if gn else None
    check("build: the tool's table of the seven n (NLIST, read from routine_sweep.c) is the generator's N_LIST (read from gen_sweep_images.py), this file's and the catalog's ROUTINE_NS: "
          "the same seven in the same order", c_ns == g_ns == list(N_LIST) == list(L.ROUTINE_NS) and len(c_ns or []) == 7, f"{c_ns} {g_ns}")
    rc, out, err = tool.raw("exp-f32", 0, 4, "rne")
    check("build: the oracle line names the linked MPFR and GMP", re.search(r"^oracle: MPFR \S+ with GMP \S+, mpfr_ieee\.h's emulation$",
          err, re.M) is not None and L.SOAK_ORACLE_MPFR.search(err) is not None, err[:200])
    check("build: the backend line is the soaks', word for word", L.SOAK_SOFTWARE.search(err) is not None, err[:200])
    check("build: one image line an attribute, `image <name> <attr>: sha256 <64 hex>, I instructions, K words`",
          len(re.findall(r"^image exp rne: sha256 [0-9a-f]{64}, \d+ instructions, \d+ words$", err, re.M)) == 1, err[:400])


def group_images(tool, tree, work, imgs, manifest):
    FP32, ml, routines, sf, T, har = mods()
    d2 = os.path.join(work, "img-again")
    rc, o = gen(d2)
    same = rc == 0 and sorted(os.listdir(d2)) == sorted(os.listdir(imgs)) and all(
        filecmp.cmp(os.path.join(d2, f), os.path.join(imgs, f), shallow=False) for f in os.listdir(imgs))
    built, skipped = gen_account(manifest)
    expected_files = 15 * len(built) + 1                     # three files an attribute, five attributes, a built name; and manifest.txt
    check("images: the generator is deterministic - a second run into another directory writes the same files (15 for each built routine and the manifest: 196 with thirteen), byte for byte",
          same and len(os.listdir(imgs)) == expected_files, f"{len(os.listdir(imgs))} files, {expected_files} expected, {o[-200:]}")
    rc, o = gen(d2)
    check("images: a DIR that exists is refused (exit 2), nothing written", rc == 2 and "exists" in o, o[-200:])
    rc, o = gen(os.path.join(work, "img-bad"), "--names", "exp,nonesuch")
    check("images: an unknown name is refused, exit 2", rc == 2, o[-200:])
    rc, o = gen(os.path.join(work, "img-nk"), "--names", ",".join(NKEYED))      # all five attributes: a name has a `digest` line only when its five images are built (with --attrs rne the account was empty and this check passed vacuously, before parcel M3NR)
    nk_man = open(os.path.join(work, "img-nk", "manifest.txt")).read() if rc == 0 else ""
    nk_built, nk_skipped = gen_account(nk_man) if nk_man else ([], [])
    nk_keys = [k for k, _ in nk_built]
    want_nk = [f"{n}-n{ntoken(v)}" for n in ("pown", "rootn", "compound") for v in N_LIST]

    def nk_account_ok(rc_, skipped_, keys_):       # the account of parcel M3CR: all three built at the seven n in N_LIST's order, nothing skipped
        return rc_ == 0 and skipped_ == [] and keys_ == want_nk and all(any(base_of(k) == n for k in keys_) for n in NKEYED)
    check("images: `--names pown,rootn,compound` does not fail (exit 0): pown, rootn and compound (parcel M3F3's, merged) are all built at each of the seven n, in N_LIST's order, and nothing is skipped; "
          "a name is never both built and skipped, never an error. PINS today's account exactly (parcel M3CR): a name skipped again, or built at other n, fails it by name",
          nk_account_ok(rc, nk_skipped, nk_keys), f"rc {rc} {nk_skipped} {nk_keys} {o[-200:]}")
    check("images: ... and that account check is RED on doctored accounts (in memory, each unlike the real one): compound skipped (the account of parcels M3F2 and M3NR), a row of compound missing, "
          "compound's rows in another order, a name built twice, and a non-zero exit",
          not nk_account_ok(0, ["compound"], [k for k in nk_keys if base_of(k) != "compound"]) and not nk_account_ok(0, [], nk_keys[:-1])
          and not nk_account_ok(0, [], nk_keys[:-7] + list(reversed(nk_keys[-7:]))) and not nk_account_ok(0, [], nk_keys + nk_keys[:1]) and not nk_account_ok(1, [], nk_keys)
          and nk_account_ok(0, [], list(want_nk)), "")
    check("images: ... and the `skipped` check itself is red on a manifest with the name skipped twice and on one that is both built and skipped (a doctored account in memory)",
          account_problems([], NKEYED + ("pown",))[:1] == ["a name twice"] and any("both built and skipped" in x for x in account_problems([(f"pown-n{ntoken(N_LIST[0])}", "00000000")], ["pown"])), "")
    image_line = re.compile(r"^image \S+ \S+ instructions \d+ words \d+ image_sha256 [0-9a-f]{64} bank_sha256 [0-9a-f]{64} "
                            r"marks_sha256 [0-9a-f]{64} dag_digest [0-9a-f]{64} commit \S+$", re.M)
    check("images: the generator's account is whole - the names it built (`digest` lines) and the names it skipped (`skipped ... not built at fp32`) are disjoint, once each, "
          "BUILT in the tool's order, and together the thirteen", account_problems(built, skipped) == [], f"{account_problems(built, skipped)} {built} {skipped}")
    check("images: the manifest has an image line for each (built name, attribute) - 65 with thirteen - with its three sha256, dag_digest and commit",
          len(image_line.findall(manifest)) == 5 * len(built), f"{len(image_line.findall(manifest))} for {len(built)} built")
    # send-back 1 of parcel M4X2: the RED checks below evaluate the conditions of the checks above on doctored input - one on a doctored COPY of the images directory
    # (work/img-red), the others on doctored lists and on a manifest string held in memory; the digest judge's reds and greens, on doctored tables, follow them.
    red_dir = os.path.join(work, "img-red")
    shutil.copytree(imgs, red_dir)
    for ext in ("cftp", "bank", "marks"):
        os.remove(os.path.join(red_dir, f"{built[0][0]}-fp32-rne.{ext}"))
    check("images: RED - one built name's three files of one attribute removed: the derived file count is not the directory's (the deterministic-run check's figure)",
          len(os.listdir(red_dir)) != expected_files, f"{len(os.listdir(red_dir))} vs {expected_files}")
    shutil.rmtree(red_dir)
    check("images: RED - a `skipped` line added for a name that has a digest line: the account is not whole (built and skipped overlap)",
          any("both built and skipped" in x for x in account_problems(built, skipped + [built[0][0]])), "")
    check("images: RED - a built name dropped from both lists: the account is not whole (neither built nor skipped)",
          any("neither built nor skipped" in x for x in account_problems(built[1:], skipped)), "")
    check("images: RED - an image line dropped: the manifest's image lines are not 5 for each built name",
          len(image_line.findall(manifest.replace(image_line.findall(manifest)[0] + "\n", "", 1))) != 5 * len(built), "")
    last_plain = [x for x in built if base_of(x[0]) not in NKEYED][-1]
    check("images: GREEN - a name moved from built to skipped (the last built that is not n-keyed, as the generator would report it unbuilt) is still a whole account; this runs for the case on the real lists",
          len(built) > 0 and account_problems([x for x in built if x != last_plain], skipped + [last_plain[0]]) == [], "")
    # parcel M4X2: the generator's `digest` lines against hw/card_stress_lib.py's table of them, which the card driver holds its build step to: a moved fragment
    # fails the gate at its merge and not a night. The judge is a function, so that it is shown red on a doctored table as well as green on the real one.
    mdig = built
    fails_, named_ = digest_judge(mdig, L.ROUTINE_DIGESTS)
    doctored = dict(L.ROUTINE_DIGESTS)
    doctored["exp"] = doctored["exp"][:-1] + ("0" if doctored["exp"][-1] != "0" else "1")
    check("images: every row of hw/card_stress_lib.py's ROUTINE_DIGESTS is among the generator's `digest` lines with an equal digest, in the table's order (the build step's rule); "
          f"a built name with no row is named and does not fail ({named_ or 'none today'})", not fails_ and len(L.ROUTINE_DIGESTS) > 0, f"{fails_} {mdig} {L.ROUTINE_DIGESTS}")
    check("images: ... and the same judge is red on a table with one digit of exp's digest changed, on one with a row the generator skipped (a name never built, "
          "when it skipped none) and on one in another order; the table with a row dropped is green and names the built name it lacks",
          digest_judge(mdig, doctored)[0] and digest_judge(mdig, dict(L.ROUTINE_DIGESTS, **{(skipped or ["nonesuch"])[0]: "00000000"}))[0]
          and digest_judge(mdig, dict(reversed(list(L.ROUTINE_DIGESTS.items()))))[0]
          and digest_judge(mdig, {k: v for k, v in L.ROUTINE_DIGESTS.items() if k != "tan"}) == ([], ["tan"] + [n for n, _ in mdig if n not in L.ROUTINE_DIGESTS]), "")
    check("images: ... and green, naming the extra, on built names with one more than the table has: a name that can never be built or tabled (nonesuch), added to the real lists",
          digest_judge(mdig + [("nonesuch", "00000000")], L.ROUTINE_DIGESTS) == ([], named_ + ["nonesuch"]), "")
    # parcel M3X2: ROUTINE_N_DIGESTS, keyed (name, n), against the generator's `digest pown-n3 <8 hex>` lines: a row of the table needs the line with an equal digest
    ntab = {f"{nm}-n{ntoken(v)}": d for (nm, v), d in L.ROUTINE_N_DIGESTS.items()}
    nf, nn_ = digest_judge(mdig, ntab)
    check(f"images: every row of ROUTINE_N_DIGESTS ({len(ntab)} today: pown's, rootn's and compound's at the seven n, parcels M3NR and M3CR) is among the generator's `digest` lines (pown-n3 ...) "
          f"with an equal digest, and EVERY n-keyed name the generator built has its row (an n-keyed key named without one FAILS here, by name: "
          f"{[n for n in nn_ if base_of(n) in NKEYED] or 'none today'}); the 21 are 3 names x the 7 n of N_LIST, a count typed here",
          not nf and len(ntab) == 21 == 3 * len(N_LIST) and not [n for n in nn_ if base_of(n) in NKEYED]
          and sorted({base_of(k) for k in ntab}) == sorted(NKEYED) and all(sum(1 for k in ntab if base_of(k) == n) == 7 for n in NKEYED), f"{nf} {nn_}")
    ntab_nocomp = {k: v for k, v in ntab.items() if base_of(k) != "compound"}
    ntab_drop1 = {k: v for k, v in ntab.items() if k != "compound-n3"}
    check("images: RED - the row check above, evaluated on doctored tables in memory against the real account, is red for each: compound's seven rows absent (the table of parcel M3NR: its seven built "
          "names are named, so `not [n-keyed names without a row]` is false), one row of compound dropped (compound-n3 named), one digit of a row of compound changed (a failure), a row at n = 4 "
          "(no such built name: a failure); and green on the real table",
          sorted(n for n in digest_judge(mdig, ntab_nocomp)[1] if base_of(n) in NKEYED) == sorted(f"compound-n{ntoken(v)}" for v in N_LIST)
          and [n for n in digest_judge(mdig, ntab_drop1)[1] if base_of(n) in NKEYED] == ["compound-n3"]
          and digest_judge(mdig, dict(ntab, **{"compound-n3": ntab["compound-n3"][:-1] + ("0" if ntab["compound-n3"][-1] != "0" else "1")}))[0]
          and digest_judge(mdig, dict(ntab, **{"compound-n4": "00000000"}))[0]
          and not [n for n in nn_ if base_of(n) in NKEYED], "")
    check("images: ... and the same judge is red on a row for a name and n that can never be built (nonesuch-n3), on a row for pown at an n outside N_LIST, and, when the generator built an "
          "n-keyed name, on one digit of its digest changed",
          digest_judge(mdig, {"nonesuch-n3": "00000000"})[0] and digest_judge(mdig, {"pown-n4": "00000000"})[0]
          and all(digest_judge(mdig, {k: d[:-1] + ("0" if d[-1] != "0" else "1")})[0] for k, d in mdig if base_of(k) in NKEYED), "")
    ok = os.path.exists(os.path.join(tree, "host", "positive-run"))
    if not ok:
        skip("images: positive-run", "did not build")
        return
    rnd_of = {sf.RND_NAMES[r]: r for r in sf.RND_NAMES}
    rng = random.Random(11)
    pool = list(har.pools(FP32))
    for n in TWELVE:
        for ai, attr in enumerate(ATTRS):
            f = ml.fragment(n, FP32, rnd_of[attr])
            k = 200 if attr == "rne" else 32
            xs = rng.sample(pool, k)
            with open(os.path.join(work, "a.bin"), "wb") as fh:
                fh.write(b"".join(x.to_bytes(4, "little") for x in xs))
            stem = os.path.join(imgs, f"{n}-fp32-{attr}")
            p = subprocess.run(NICE + [os.path.join(tree, "host", "positive-run"), stem + ".cftp", "--a", os.path.join(work, "a.bin"),
                                       "--bank", stem + ".bank", "--out", os.path.join(work, "d.bin")], capture_output=True, text=True)
            raw = open(os.path.join(work, "d.bin"), "rb").read() if p.returncode == 0 else b""
            dep = [int.from_bytes(raw[i:i + 4], "little") for i in range(0, len(raw), 4)]
            outs, words = routines.run(f, xs)
            ev = [ml.evaluate(f, x) for x in xs]
            check(f"images: {n} {attr}: positive-run of the image and bank deposits mathlib.evaluate's bits on {k} lanes",
                  p.returncode == 0 and dep == [b for b, _w in ev], f"rc {p.returncode} {p.stderr[-200:]}")
            check(f"images: {n} {attr}: ... and routines.run's", dep == list(outs) if p.returncode == 0 else False, "")
    # parcel M3X2: pow and powr, the two shapes of a sweep (x fixed and y swept, y fixed and x swept) - one image serves both - and the n-keyed names at each n once built
    for n in ("pow", "powr"):
        for attr in ATTRS:
            f = ml.fragment(n, FP32, rnd_of[attr])
            k = 200 if attr == "rne" else 32
            stem = os.path.join(imgs, f"{n}-fp32-{attr}")
            for shape, fixed in (("x fixed, y swept", PXS[0]), ("y fixed, x swept", PYS[0])):
                vs = rng.sample(pool, k)
                pairs = [(fixed, v) if shape.startswith("x") else (v, fixed) for v in vs]
                for nm, col in (("a", 0), ("b", 1)):
                    with open(os.path.join(work, nm + ".bin"), "wb") as fh:
                        fh.write(b"".join(pr[col].to_bytes(4, "little") for pr in pairs))
                p = subprocess.run(NICE + [os.path.join(tree, "host", "positive-run"), stem + ".cftp", "--a", os.path.join(work, "a.bin"), "--b", os.path.join(work, "b.bin"),
                                           "--bank", stem + ".bank", "--out", os.path.join(work, "d.bin")], capture_output=True, text=True)
                raw = open(os.path.join(work, "d.bin"), "rb").read() if p.returncode == 0 else b""
                dep = [int.from_bytes(raw[i:i + 4], "little") for i in range(0, len(raw), 4)]
                check(f"images: {n} {attr} ({shape}): positive-run of the image and bank deposits mathlib.evaluate's bits on {k} lanes",
                      p.returncode == 0 and dep == [ml.evaluate(f, pr)[0] for pr in pairs], f"rc {p.returncode} {p.stderr[-200:]}")
    nb = [k for k, _ in built if base_of(k) in NKEYED]
    if not nb:
        skip("images: pown, rootn and compound positive-run", f"none of the three built at fp32 (the generator skipped {[n for n in skipped if n in NKEYED]} by name)")
    ntok = {ntoken(v): v for v in N_LIST}
    for key in nb:
        nm, tok = key.split("-n")
        for attr in ATTRS:
            f = ml.fragment(nm, FP32, rnd_of[attr], n=ntok[tok])
            k = 200 if attr == "rne" else 32
            xs = rng.sample(pool, k)
            with open(os.path.join(work, "a.bin"), "wb") as fh:
                fh.write(b"".join(x.to_bytes(4, "little") for x in xs))
            stem = os.path.join(imgs, f"{key}-fp32-{attr}")
            p = subprocess.run(NICE + [os.path.join(tree, "host", "positive-run"), stem + ".cftp", "--a", os.path.join(work, "a.bin"),
                                       "--bank", stem + ".bank", "--out", os.path.join(work, "d.bin")], capture_output=True, text=True)
            raw = open(os.path.join(work, "d.bin"), "rb").read() if p.returncode == 0 else b""
            dep = [int.from_bytes(raw[i:i + 4], "little") for i in range(0, len(raw), 4)]
            check(f"images: {key} {attr}: positive-run deposits mathlib.evaluate's bits on {k} lanes", p.returncode == 0 and dep == [ml.evaluate(f, x)[0] for x in xs], f"rc {p.returncode}")


def group_oracle(tool):
    FP32, ml, routines, sf, T, har = mods()
    rnd_of = {sf.RND_NAMES[r]: r for r in sf.RND_NAMES}
    findings = []
    nlanes = len(oracle_lanes("exp"))
    print(f"  oracle: {nlanes} lanes for each of the twelve unary names and 5 attributes ({12 * 5 * nlanes} comparisons)")
    for fn in THIRTEEN:
        if fn == "atan2":
            continue
        lanes = oracle_lanes(fn)
        for attr in ATTRS:
            got, why = tool_oracle(tool, f"{fn}-f32", attr, lanes)
            want = {x: T.compute(FP32, fn, x, 0, rnd_of[attr]) for x in lanes}
            bad = diff_oracle(got, want) if got is not None else [(-2, why, "")]
            check(f"oracle: {fn} {attr}: {len(lanes)} lanes, bits and flags equal transcend.compute's", not bad,
                  f"{len(bad)} differ: {[(hex(x), g, w) for x, g, w in bad[:3]]}")
            findings += bad[:2]
    ys = sorted(random.Random(3).sample(oracle_lanes("atan2"), 420) + [0, 0x80000000, 0x7f800000, 0xff800000, 0x7fc00000, 0x7fa00000,
                                                                       1, 0x00800000, 0x7f7fffff, 0x3f800000, 0xbf800000])
    print(f"  oracle: atan2 over {len(ys)} y for each of the nine x and 5 attributes ({9 * 5 * len(ys)} comparisons)")
    for x in X9:
        for attr in ATTRS:
            got, why = tool_oracle(tool, f"atan2-f32-x{x:08x}", attr, ys)
            want = {y: T.compute(FP32, "atan2", y, x, rnd_of[attr]) for y in ys}
            bad = diff_oracle(got, want) if got is not None else [(-2, why, "")]
            check(f"oracle: atan2 x={x:#010x} {attr}: {len(ys)} y, bits and flags equal transcend.compute's", not bad,
                  f"{len(bad)} differ: {[(hex(a), g, w) for a, g, w in bad[:3]]}")
    # NaN is the canonical quiet NaN on our side, as a row of its own
    got, _ = tool_oracle(tool, "log-f32", "rne", [0xbf800000, 0x7fa00001, 0xff800001, 0x7fc12345])
    check("oracle: log of -1, of two sNaNs and of a quiet NaN with a payload are all 0x7fc00000",
          got is not None and all(v[0] == 0x7fc00000 for v in got.values()), f"{got}")
    group_oracle_pow(tool)


def pow_lanes():
    """The swept lanes of the pow family's oracle legs: 48 of the pools and the special classes, and the specials and ends by hand (zeros, infinities, quiet and signalling NaNs, +-1, the
    smallest subnormal and normal, the largest normal)."""
    base = oracle_lanes("pow")
    rng = random.Random(5)
    hand = [0, 0x80000000, 0x7f800000, 0xff800000, 0x7fc00000, 0x7fa00000, 0x3f800000, 0xbf800000, 1, 0x00800000, 0x7f7fffff, 0xff7fffff, 0x40000000, 0xc0000000, 0x3f000000, 0x40400000]
    return sorted(set(rng.sample(base, 48)) | set(hand))


def group_oracle_pow(tool):
    """`routine-sweep oracle` for pow, powr, pown, rootn and compound against transcend.compute: pow and powr at the nine x (y swept) and the nine y (x swept) of the study's lists, pown, rootn
    and compound at the seven n; the legs of powr, rootn and compound need MPFR 4.2.0 and are SKIPPED BY NAME, one each, where the tool links an older MPFR (never passed)."""
    FP32, ml, routines, sf, T, har = mods()
    rnd_of = {sf.RND_NAMES[r]: r for r in sf.RND_NAMES}
    lanes = pow_lanes()
    v42 = has_42(tool)
    skipped_legs = 0
    for fn in ("pow", "powr"):
        if fn in NEEDS_42 and not v42:
            skip_leg("oracle", f"{fn}: its nine x and nine y legs (every lane through mpfr_{fn})", tool)
            skipped_legs += 1
            continue
        for kind, table in (("x", L.POW_X), ("y", L.POW_Y)):
            for w, _what in table:
                for attr in ATTRS:
                    got, why = tool_oracle(tool, f"{fn}-f32-{kind}{w:08x}", attr, lanes)
                    want = {v: (T.compute(FP32, fn, w, v, rnd_of[attr]) if kind == "x" else T.compute(FP32, fn, v, w, rnd_of[attr])) for v in lanes}
                    bad = diff_oracle(got, want) if got is not None else [(-2, why, "")]
                    check(f"oracle: {fn} {kind}={w:#010x} {attr}: {len(lanes)} swept lanes, bits and flags equal transcend.compute's", not bad,
                          f"{len(bad)} differ: {[(hex(x), g, w2) for x, g, w2 in bad[:3]]}")
    for fn in NKEYED:
        if fn in NEEDS_42 and not v42:
            skip_leg("oracle", f"{fn}: its seven n (every lane through mpfr_{'rootn_si' if fn == 'rootn' else 'compound_si'})", tool)
            skipped_legs += 1
            continue
        for n in N_LIST:
            prc, _po, perr = tool.raw("oracle", f"{fn}-f32-n{ntoken(n)}", "rne", stdin="")
            if prc == 2 and "does not fit this host's long" in perr:
                skip("oracle", f"{fn} n={n}: an n beyond this host's long (a Windows build: 32 bits), refused by the tool by name; the sweeps run on Linux")
                skipped_legs += 1
                continue
            for attr in ATTRS:
                got, why = tool_oracle(tool, f"{fn}-f32-n{ntoken(n)}", attr, lanes)
                if fn == "rootn" and n == 0:
                    continue
                want = {v: T.compute(FP32, fn, v, 0, rnd_of[attr], n=n) for v in lanes}
                bad = diff_oracle(got, want) if got is not None else [(-2, why, "")]
                check(f"oracle: {fn} n={n} {attr}: {len(lanes)} lanes, bits and flags equal transcend.compute's", not bad,
                      f"{len(bad)} differ: {[(hex(x), g, w2) for x, g, w2 in bad[:3]]}")
    print(f"  oracle: {skipped_legs} of the five pow-family names' legs not run, each SKIPPED by name above (MPFR {mpfr_version(tool)[3]})")


def slice_lanes(lo, n):
    return list(range(lo, lo + n))


AGREE_SLICES = (0x3f7fff80, 0x40490f00)
ATAN2_XS_RUN = (X9[0], X9[3], X9[8])     # the x that agree and whole run atan2 at: 1, 2^40, a full negative significand; the oracle group runs all nine


def ops_of(name):
    """[(op word, wrap)] of a name: <name>-f32 and the lane as it is, or for atan2 one op word a fixed x (ATAN2_XS_RUN) and the lane y paired with that x
    for mathlib.evaluate, which takes atan2's (y, x)."""
    if name in ("pow", "powr"):          # x fixed at 3 and y swept (lanes are y: evaluate takes (x, y)), and y fixed at 2 and x swept
        return [(f"{name}-f32-x{PXS[0]:08x}", lambda y, x=PXS[0]: (x, y)), (f"{name}-f32-y{PYS[0]:08x}", lambda x, y=PYS[0]: (x, y))]
    if name != "atan2":
        return [(f"{name}-f32", lambda y: y)]
    return [(f"atan2-f32-x{x:08x}", lambda y, x=x: (y, x)) for x in ATAN2_XS_RUN]


def group_agree(tool, names):
    FP32, ml, routines, sf, T, har = mods()
    rnd_of = {sf.RND_NAMES[r]: r for r in sf.RND_NAMES}
    for n in names:
      if n in NKEYED:
          skip(f"agree: {n}", "an n-keyed name has seven n and its fragment needs one: its lanes are held by `images` (positive-run at each n) and `oracle` (each n), not by this leg (parcel M3NR: named, not a crash)")
          continue
      if n in NEEDS_42 and not has_42(tool):
          skip_leg("agree", n, tool)
          continue
      for op, wrap in ops_of(n):
        for attr in ATTRS:
            f = ml.fragment(n, FP32, rnd_of[attr])
            for lo in AGREE_SLICES + ((0x40400000,) if n in ("pow", "powr") else ()):
                lanes = slice_lanes(lo, 256)
                got, why = tool_oracle(tool, op, attr, lanes)
                bad, py_marked = [], 0
                for x in lanes:
                    bits, fw = ml.evaluate(f, wrap(x))
                    if fw & ml.MARK:
                        py_marked += 1
                    elif got is None or got[x] != (bits, fw):
                        bad.append(x)
                rc, text, m = tool.run(op, lo, lo + 256, attr)
                ok, why2 = judge_run(rc, text, op, attr, lo, lo + 256, 1)
                mk = marks_of(text)
                check(f"agree: {op} {attr} [{lo:#x}, +256): every unmarked lane of mathlib.evaluate is the oracle's in bits and flags",
                      not bad and got is not None, f"{[hex(x) for x in bad[:3]]} {why}")
                check(f"agree: {op} {attr} [{lo:#x}, +256): the tool passes the slice and its marks ({mk and mk[0]}) are evaluate's "
                      f"({py_marked})", ok and mk is not None and mk[0] == py_marked, f"{why2} {mk}")


def group_marks(tool, work):
    FP32, ml, routines, sf, T, har = mods()
    rnd_of = {sf.RND_NAMES[r]: r for r in sf.RND_NAMES}
    tot, offs, wrongs = [0] * 5, 0, 0
    for lane in FIVE:
        rc, text, m = tool.run("exp-f32", lane - 4, lane + 5, "all")
        ok, why = judge_run(rc, text, "exp-f32", "all", lane - 4, lane + 5, 5)
        mk = marks_of(text)
        check(f"marks: exp [{lane - 4:#x}, +9) under all passes", ok, why)
        if mk:
            tot = [a + b for a, b in zip(tot, mk[1])]
            offs += mk[2]
            wrongs += mk[3]
    check("marks: exp's five lanes mark 0, 5, 5, 5, 0 under rne, rtz, rdn, rup, rmm", tot == [0, 5, 5, 5, 0], f"{tot}")
    check("marks: ... none of them off the list, and no guess wrong", offs == 0 and wrongs == 0, f"{offs} off, {wrongs} wrong")
    check("marks: ... and the model agrees: evaluate marks exactly those lanes under each attribute",
          all(sum(1 for x in FIVE if ml.evaluate(ml.fragment("exp", FP32, rnd_of[a]), x)[1] & ml.MARK) == c
              for a, c in zip(ATTRS, (0, 5, 5, 5, 0))), "")
    # at volume
    vol = os.path.join(work, "img-s34")
    rc, o = gen(vol, "--names", "exp,sin", "--attrs", "rtz", "--bound-shift", "34")
    check("marks: the generator makes the --bound-shift 34 images", rc == 0, o[-200:])
    for n in ("exp", "sin"):
        lo, cnt = 0x3f000000, 1 << 14
        rc, text, m = tool.run(f"{n}-f32", lo, lo + cnt, "rtz", imgs=vol)
        mk = marks_of(text)
        f = ml.build(n, FP32, sf.RND_RTZ, bound_shift=34).fragment()
        marked = guess_wrong = 0
        for x in range(lo, lo + cnt):
            bits, fw = ml.evaluate(f, x)
            if fw & ml.MARK:
                marked += 1
                if (bits, fw & 0x1f) != T.compute(FP32, n, x, 0, sf.RND_RTZ):
                    guess_wrong += 1
        vm = counts(m) if m else None
        check(f"marks: {n} at G' = 6 over [{lo:#x}, +2^14) under rtz: the tool's marks ({mk and mk[1][1]}) equal Python's ({marked}), "
              f"its wrong guesses ({mk and mk[3]}) Python's ({guess_wrong}), no unmarked lane wrong, every mark off the list",
              mk is not None and mk[1][1] == marked and mk[3] == guess_wrong and vm is not None and vm[1:] == (0, 0) and mk[2] == marked
              and marked > 0, f"{mk} {vm} python {marked} {guess_wrong}")
    group_marks_pow(tool, work)


def golden_class(T, fn, xa, xb=0, n=0, p=24):
    """The exact family's class of a lane from GOLDEN's own predicates (python/cft_golden/transcend.py), written here from their text and not from the tool: `exact` (the true result has
    at most p + 1 significant bits, and golden does not decide it in-lane), `inlane` (golden decides it in-lane: a power-of-two x at an integer exponent, y = 1, n = 0 and 1) or `none`.
    pow and powr: _pow_dyadic; pown: _pown_dyadic; rootn: _rootn_dyadic; compound has no golden predicate (the exact value (1 + x)^n is taken in exact rational arithmetic here)."""
    from fractions import Fraction
    FP32, = (mods()[0],)
    ux = T.unpack(FP32, xa)
    fin = lambda u: u.kind not in (T.ZERO, T.INF, T.NAN)      # noqa: E731
    if not fin(ux):
        return "none"
    if fn in ("pow", "powr"):
        uy = T.unpack(FP32, xb)
        if not fin(uy):
            return "none"
        if fn == "powr" and ux.sign:
            return "none"
        y_int, _ = T._integrality(uy)
        if ux.sign and not y_int:
            return "none"
        M, E = T._dyadic(ux)
        Y, F = T._dyadic(uy)
        if not uy.sign and Y == 1 and F == 0:
            return "inlane"
        if M == 1 and E == 0:
            return "inlane"                                   # |x| = 1
        r = T._pow_dyadic(FP32, ux, uy)
        if r is None:
            return "none"
        return "inlane" if r[0] == 1 else "exact"
    if fn == "pown":
        if n in (0, 1):
            return "inlane"
        r = T._pown_dyadic(FP32, ux.m, ux.e, n)
        if r is None:
            return "none"
        return "inlane" if r[0] == 1 else "exact"
    if fn == "rootn":
        if n == 1:
            return "inlane"
        if ux.sign and n % 2 == 0:
            return "none"
        r = T._rootn_dyadic(FP32, ux, n)
        if r is None:
            return "none"
        return "inlane" if T._dyadic(ux)[0] == 1 else "exact"
    if fn == "compound":
        if n in (0, 1):
            return "inlane"
        v = Fraction(-1 if ux.sign else 1) * ux.m * (Fraction(2) ** ux.e) + 1
        if v <= 0:
            return "none"
        v = v ** n
        if v.denominator & (v.denominator - 1):
            return "none"
        num = v.numerator
        while num and not num & 1:
            num >>= 1
        return "exact" if num.bit_length() <= p + 1 else "none"
    raise ValueError(fn)


def exact_lanes():
    """The lanes of the exact-class legs: every power of two, products of a power of two and a small odd number, the neighbours (one ulp each side) of both, random pool lanes and the specials; both signs."""
    FP32, ml, routines, sf, T, har = mods()
    out = {0, 0x80000000, 0x7f800000, 0xff800000, 0x7fc00000, 0x3f800000, 0xbf800000, 0x3f800001, 0x3f7fffff, 0x7f7fffff, 0x00800000, 1}
    for e in range(0, 255, 5):
        for mant in (0, 0x400000, 0x200000, 0x500000, 0x600000, 0x7ffffe, 0x000001, 0x100000):
            v = (e << 23) | mant
            out |= {v, v + 1, v - 1} if v > 0 else {v}
    out |= {0x40400000, 0x40a00000, 0x40e00000, 0x41100000, 0x3fc00000, 0x41200000, 0x40490fdb}       # 3, 5, 7, 9, 1.5, 10, pi
    out |= set(random.Random(9).sample(list(har.pools(FP32)), 40))
    return sorted({v for v in out if 0 <= v < 0x7fffffff} | {v | 0x80000000 for v in out if 0 <= v < 0x7fffffff})


def tool_exact(tool, op, lanes):
    rc, out, err = tool.raw("exact", op, stdin="".join(f"{x:08x}\n" for x in lanes))
    rows = [ln.split() for ln in out.splitlines()]
    if rc != 0 or len(rows) != len(lanes):
        return None
    return {int(a, 16): c for a, c in rows}


def group_marks_pow(tool, work):
    """The pow family's marks: the exact class of the tool against golden's three predicates on the lanes of the structured lists, a slice at y = 2 whose marks are all of the exact class, an
    unmarked power of two (decided in-lane), the exact line, and a doctored predicate red - in the tool's source (a rebuilt tool) and in the reading of golden's (the comparison itself)."""
    FP32, ml, routines, sf, T, har = mods()
    lanes = exact_lanes()
    v42 = has_42(tool)
    kind_map = {"exact": "exact", "inlane": "inlane", "none": "none"}
    ys = (0x40000000, 0x3f800000, 0x3fc00000, 0x3f000000, 0xbf800000, 0xc0000000, 0x40400000, 0x3e800000, 0x3eaaaaab, 0x40a00000, 0x41000000, 0x3f400000)
    allbad = []
    cnt = {"exact": 0, "inlane": 0, "none": 0}
    for fn in ("pow", "powr"):
        if fn in NEEDS_42 and not v42:
            skip_leg("marks", f"{fn}: the exact class against golden's _pow_dyadic", tool)
            continue
        for y in ys:
            got = tool_exact(tool, f"{fn}-f32-y{y:08x}", lanes)
            for x in lanes:
                g = golden_class(T, fn, x, y)
                if got is None or got[x] != kind_map[g]:
                    # a lane where golden answers `none` because the result is NaN (x < 0 with a non-integer y) while the tool says `inlane` (x a power of two at an integer exponent) is
                    # both "not the family": only the family (exact) is held there
                    if got is not None and g == "none" and got[x] == "inlane" and T.unpack(FP32, x).sign:
                        continue
                    allbad.append((fn, hex(x), hex(y), got and got[x], g))
                else:
                    cnt[g] += 1
        check(f"marks: {fn}: the tool's exact class (`routine-sweep exact`) is golden's (_pow_dyadic, _integrality, y = 1 and |x| = 1) on {len(lanes)} lanes at each of {len(ys)} y", not allbad, f"{allbad[:4]} ({len(allbad)})")
    check(f"marks: ... and the three classes all occur in those lanes (exact {cnt['exact']}, inlane {cnt['inlane']}, none {cnt['none']}): the comparison is not vacuous",
          all(v > 0 for v in cnt.values()) if v42 else cnt["exact"] > 0 and cnt["inlane"] > 0, str(cnt))
    ns = (2, -2, 3, -3, 17, 0, 1, 5, 2 ** 31 - 1)
    nbad = []
    for fn in NKEYED:
        if fn in NEEDS_42 and not v42:
            skip_leg("marks", f"{fn}: the exact class against golden's {'_rootn_dyadic' if fn == 'rootn' else 'exact (1 + x)^n'}", tool)
            continue
        for n in ns:
            if fn == "rootn" and n == 0:
                continue
            got = tool_exact(tool, f"{fn}-f32-n{ntoken(n)}", lanes)
            for x in lanes:
                g = golden_class(T, fn, x, 0, n) if abs(n) <= 17 or fn != "compound" else None
                if g is None:
                    continue
                if got is None or got[x] != kind_map[g]:
                    if got is not None and g == "none" and got[x] == "inlane" and fn == "rootn":
                        continue                              # a negative x with an even n: NaN, which the tool calls inlane for a power of two and golden none: neither is the family
                    nbad.append((fn, n, hex(x), got and got[x], g))
        check(f"marks: {fn}: the tool's exact class is golden's on {len(lanes)} lanes at each of {len(ns)} n", not nbad, f"{nbad[:4]} ({len(nbad)})")
    # a doctored golden predicate is red: _pow_dyadic returning None for everything leaves the tool's `exact` lanes unmatched
    got = tool_exact(tool, f"pow-f32-y{ys[0]:08x}", lanes)
    saved = T._pow_dyadic
    try:
        T._pow_dyadic = lambda fmt, ux, uy: None
        red = any(got[x] != golden_class(T, "pow", x, ys[0]) and not (got[x] == "inlane" and golden_class(T, "pow", x, ys[0]) == "none") for x in lanes)
    finally:
        T._pow_dyadic = saved
    check("marks: RED - golden's predicate doctored in memory (_pow_dyadic answers None for every lane) makes the class comparison fail on y = 2", red, "")
    # the slice at y = 2: every mark is the exact family's, counted apart; an unmarked power of two is decided; the exact line
    op = f"pow-f32-y{PYS[0]:08x}"
    lo = 0x40400000
    rc, text, m = tool.run(op, lo, lo + 0x2000, "all")
    ok, why = judge_run(rc, text, op, "all", lo, lo + 0x2000, 5)
    mk = marks_of(text)
    ex = re.search(rf"^{re.escape(op)} all: (\d+) marked on an exact lane$", text, re.M)
    named = re.findall(r"^  MARK (\w+) a=0x([0-9a-f]{8}) .*\(exact lane\)$", text, re.M)
    marked_lanes = sorted({int(a, 16) for _m, a in named})
    cls = tool_exact(tool, op, marked_lanes) or {}
    check("marks: pow y = 2 over 2^13 lanes from x = 3: the verdict passes; its marks (10: the lanes 0x40400000 and 0x40401000 under five attributes) are all counted on an exact lane and none off the list; "
          "the exact line follows the marks line; every MARK line is ' (exact lane)' and its lane is class `exact` in `exact`",
          ok and mk is not None and mk[0] == 10 and mk[2] == 0 and ex is not None and int(ex.group(1)) == 10 and len(named) == 10 and set(cls.values()) == {"exact"}
          and text.index("marked (rne") < text.index("marked on an exact lane"), f"{why} {mk} {ex and ex.group(0)} {len(named)} {cls}")
    check("marks: ... and L.parse_routine_marks reads it, the exact count 10 and each named lane exact",
          (lambda r: r["exact"] == 10 and r["off_list"] == 0 and all(n["exact"] for n in r["named"]))(L.parse_routine_marks(text, op, "all")), "")
    lo2 = 0x3ffffc00
    rc, text2, m2 = tool.run(op, lo2, lo2 + 0x800, "all")
    ok2, why2 = judge_run(rc, text2, op, "all", lo2, lo2 + 0x800, 5)
    mk2 = marks_of(text2)
    check("marks: pow y = 2 over 2^11 lanes around x = 2 (a power of two at an integer exponent, decided in-lane): the verdict passes, nothing marked, the exact line says 0 (an unmarked exact lane is judged "
          "as any: bits and flags equal MPFR's)", ok2 and mk2 is not None and mk2[0] == 0 and "0 marked on an exact lane" in text2, f"{why2} {mk2}")
    # the other ops print no exact line and no rule line; pow prints no rule line
    rc, t_exp, _m = tool.run("exp-f32", 0x33fffffb, 0x34000004, "all")
    check("marks: exp prints no exact line and no rule line, pow prints an exact line and no rule line (the rule is atan2's alone, the exact line the pow family's)",
          "marked on an exact lane" not in t_exp and "in the rule" not in t_exp and "marked on an exact lane" in text and "in the rule" not in text, "")
    # a doctored tool: the in-lane rule for a power-of-two x at an integer exponent removed -> x = 2^k at y = 2 is `exact`, which golden's predicate does not say
    exe = plant_tool(os.path.join(work, "tree"), work, "inlane_off", [("tools/routine_sweep.c", "            inlane = mpfr_integer_p(p) != 0;\n", "            inlane = 0;\n")])
    if exe:
        got2 = tool_exact(Sweep(exe, tool.imgs), op, [0x40800000, 0x40000000, 0x40400000])
        check("marks: RED - a tool whose in-lane rule for a power of two x is removed calls x = 4 and x = 2 at y = 2 `exact` where golden's predicate (M == 1) says inlane",
              got2 is not None and got2[0x40800000] == "exact" and got2[0x40000000] == "exact" and got2[0x40400000] == "exact", f"{got2}")
        rc, text3, m3 = Sweep(exe, tool.imgs).run(op, 0x3ffffc00, 0x3ffffc00 + 0x800, "all")
        check("marks: ... and a tool without it, over the slice around x = 2 (where nothing is marked), is the same green: the plant is red in the class only, where golden is compared",
              rc == 0, f"rc {rc}")


def slices_of(bits):
    n = 1 << bits
    return {"around 1": 0x3f800000 - n // 2, "tiny": 0x33800000 - n // 2, "large": 0x42b17218 - n // 2, "negative": 0xc0000000 - n // 2}


def group_whole(tool, names, bits):
    for name in names:
      if name in NKEYED:
          skip(f"whole: {name}", "an n-keyed name has seven n: its slices are the card's items' (the lead's slice logs), not this leg's (parcel M3NR: named, not a crash)")
          continue
      if name in NEEDS_42 and not has_42(tool):
          skip_leg("whole", name, tool)
          continue
      pw = name in ("pow", "powr")
      b = min(bits, 13) if pw else bits               # the pow family is ~1000 instructions a lane: its slices are 2^13 lanes (the others' 2^16)
      n = 1 << b
      for op, _wrap in ops_of(name):
        sl = dict(slices_of(b))
        if pw:
            sl["marking, x = 3 and its neighbours"] = 0x40400000       # at y = 2 the lanes 0x40400000 + k 4096 are exact squares of at most 12 bits: they mark
        for what, lo in sl.items():
            rc, text, m = tool.run(op, lo, lo + n, "all")
            ok, why = judge_run(rc, text, op, "all", lo, lo + n, 5)
            check(f"whole: {op} all over 2^{b} lanes {what} [{lo:#x}, +{n:#x}): judged by L.parse_soak", ok, why)
            if pw and what.startswith("marking") and op.startswith(f"{name}-f32-y"):
                mk = marks_of(text)
                ex = re.search(rf"^{re.escape(op)} all: (\d+) marked on an exact lane$", text, re.M)
                check(f"whole: {op}: the marking slice has marks (10: lanes 0x40400000 and 0x40401000 under five attributes), every one counted as on an exact lane ({ex and ex.group(1)}) and none off the list",
                      mk is not None and mk[0] == 10 and mk[2] == 0 and ex is not None and int(ex.group(1)) == mk[0], f"{mk} {ex and ex.group(0)}")
    lo = slices_of(bits)["around 1"]
    n = 1 << bits
    for attr in (ATTRS if "exp" in names else ()):      # once, with exp
        rc, text, m = tool.run("exp-f32", lo, lo + n, attr)
        ok, why = judge_run(rc, text, "exp-f32", attr, lo, lo + n, 1)
        check(f"whole: exp {attr} alone over 2^{bits} lanes around 1", ok, why)

    lo = slices_of(bits)["around 1"]
    for attr in (ATTRS if "exp" in names else ()):      # once, with exp
        rc, text, m = tool.run("exp-f32", lo, lo + n, attr)
        ok, why = judge_run(rc, text, "exp-f32", attr, lo, lo + n, 1)
        check(f"whole: exp {attr} alone over 2^{bits} lanes around 1", ok, why)


def group_fast(tool, names, bits):
    n = 1 << min(bits, 13)
    for name in names:
        if name in NEEDS_42 and not has_42(tool):
            skip_leg("fast", name, tool)
            continue
        for op, _wrap in ops_of(name):
            for what, lo in slices_of(bits).items():
                rc, text, m = tool.run(op, lo, lo + n, "all", env={"CFT_SWEEP_ORACLE_CHECK": "1"})
                ok, why = judge_run(rc, text, op, "all", lo, lo + n, 5)
                check(f"fast: {op} {what} [{lo:#x}, +{n:#x}) with the oracle beside every lane: no difference (no ORACLE line)",
                      ok and "ORACLE" not in text, why)


def group_refuse(tool, work, imgs):
    def refused(label, args, expect=None, **kw):
        rc, out, err = tool.raw(*args, **kw)
        ok = rc == 2 and L.SOAK_LINE.search(out) is None and " cases," not in out and (expect is None or expect in out + err)
        check(f"refuse: {label}: exit 2, no verdict line, nothing run", ok, f"rc {rc} out {out[:80]!r} err {err[-160:]!r}")
    for label, args in (("an empty range", ("exp-f32", 5, 5, "rne")), ("a reversed range", ("exp-f32", 9, 5, "rne")),
                        ("a range past 2^32", ("exp-f32", 0, 0x100000001, "rne")), ("a lo past 2^32", ("exp-f32", 0x100000000, 0x100000001, "rne")),
                        ("a negative lo", ("exp-f32", -1, 5, "rne")), ("a negative hi", ("exp-f32", 0, -5, "rne")),
                        ("a non-numeric lo", ("exp-f32", "abc", 5, "rne")), ("a lo of 1.5", ("exp-f32", "1.5", 5, "rne")),
                        ("a bare 0x", ("exp-f32", "0x", 5, "rne")), ("a number past 64 bits", ("exp-f32", 0, "99999999999999999999", "rne"))):
        refused(label, args)
    refused("a missing attribute", ("exp-f32", 0, 5))
    refused("an unknown attribute", ("exp-f32", 0, 5, "rnx"))
    refused("an unknown name", ("nonesuch-f32", 0, 5, "rne"), "unknown op")
    # the last name the generator built that this tool can run (powr, rootn and compound need MPFR 4.2: on an older one the control would be refused for that, not run)
    built_names = [base_of(k) for k, _ in gen_account(open(os.path.join(imgs, "manifest.txt")).read())[0]]
    n_ = [b for b in built_names if has_42(tool) or b not in NEEDS_42][-1]
    suffix_ = {"atan2": "-x3f800000", "pow": "-x40400000", "powr": "-x40400000"}.get(n_, "-n2" if n_ in NKEYED else "")
    stem_ = f"{n_}-n2" if n_ in NKEYED else n_
    noimg_dir = os.path.join(work, "img-noimage")
    shutil.copytree(imgs, noimg_dir)
    for attr in ("rne", "rtz", "rdn", "rup", "rmm"):
        os.remove(os.path.join(noimg_dir, f"{stem_}-fp32-{attr}.cftp"))
    refused(f"a name with no image ({n_}, the last the generator built, its five .cftp files removed from a copy of its output)",
            (f"{n_}-f32" + suffix_, 0, 5, "rne"), f"{stem_}-fp32-rne.cftp", imgs=noimg_dir)
    op_ = f"{n_}-f32" + suffix_
    rc, text, m = tool.run(op_, 0, 4, "rne")
    ok, why = judge_run(rc, text, op_, "rne", 0, 4, 1)
    check(f"refuse: CONTROL - the same op ({n_}) over the generator's own output, its images present, is run to a verdict and not refused", ok, why)
    refused("a name without -f32", ("exp", 0, 5, "rne"), "unknown op")
    refused("atan2 without its x", ("atan2-f32", 0, 5, "rne"), "atan2 takes")
    refused("an x with 7 digits", ("atan2-f32-x3f80000", 0, 5, "rne"), "eight hex")
    refused("an x that is not hex", ("atan2-f32-xzzzzzzzz", 0, 5, "rne"))
    refused("an x on a unary name", ("exp-f32-x3f800000", 0, 5, "rne"), "only atan2")
    # parcel M3X2: each refusal of the pow family's grammar, by its name, nothing run (exit 2 without a verdict)
    refused("pow with both -x and -y", ("pow-f32-x3f800000-y40000000", 0, 5, "rne"), "exactly one")
    refused("pow with neither", ("pow-f32", 0, 5, "rne"), "exactly one of")
    refused("powr with neither (a digest only)", ("powr-f32-d00000000", 0, 5, "rne"), "exactly one of")
    refused("pow with -y given before -x", ("pow-f32-y40000000-x3f800000", 0, 5, "rne"), "fixes one operand")
    refused("pow with -x after -d", ("pow-f32-d00000000-x3f800000", 0, 5, "rne"), "before -d")
    refused("-y on atan2", ("atan2-f32-y3f800000", 0, 5, "rne"), "only pow and powr take -y")
    refused("-y on a unary name", ("exp-f32-y3f800000", 0, 5, "rne"), "only pow and powr take -y")
    refused("-n on pow", ("pow-f32-n3", 0, 5, "rne"), "only pown, rootn and compound take -n")
    refused("-n on a unary name", ("exp-f32-n3", 0, 5, "rne"), "only pown, rootn and compound take -n")
    refused("-x on pown", ("pown-f32-x3f800000", 0, 5, "rne"), "only atan2")
    refused("-y on rootn", ("rootn-f32-y3f800000", 0, 5, "rne"), "only pow and powr take -y")
    refused("pown without its n", ("pown-f32", 0, 5, "rne"), "take their n")
    refused("an n that is not an integer", ("pown-f32-n3.5", 0, 5, "rne"), "decimal integer")
    refused("an empty n token", ("pown-f32-n", 0, 5, "rne"), "decimal integer")
    refused("an n of m alone", ("compound-f32-nm", 0, 5, "rne"), "decimal integer")
    refused("an n with a minus sign instead of m", ("pown-f32-n-3", 0, 5, "rne"))
    refused("an n with a leading zero", ("pown-f32-n03", 0, 5, "rne"), "canonical")
    refused("an n of m0", ("pown-f32-nm0", 0, 5, "rne"), "canonical")
    refused("an n past int64 (2^63)", ("pown-f32-n9223372036854775808", 0, 5, "rne"), "does not fit int64")
    refused("an n past int64 (-2^63 - 1)", ("pown-f32-nm9223372036854775809", 0, 5, "rne"), "does not fit int64")
    refused("an n of 20 digits", ("compound-f32-n99999999999999999999", 0, 5, "rne"), "does not fit int64")
    if struct.calcsize("l") == 4:
        refused("an n that fits int64 and not this host's long (3000000000)", ("pown-f32-n3000000000", 0, 5, "rne"), "does not fit this host's long")
    else:
        skip("refuse: an n that fits int64 and not the host's long", f"this host's long is {8 * struct.calcsize('l')} bits: every int64 fits (the sweeps run on Linux); a Windows build refuses it by name")
    refused("rootn's n = 0", ("rootn-f32-n0", 0, 5, "rne"), "n = 0")
    refused("an n-keyed name at an n with no images (pown n = 4, which N_LIST does not hold)", ("pown-f32-n4", 0, 5, "rne"), "cannot read")
    refused("`exact` on an op without the exact family", ("exact", "exp-f32"), "only pow, powr")
    check("refuse: CONTROL - pow at x fixed and at y fixed run to a verdict and are not refused (the same words the refusals above change)",
          all(judge_run(*tool.run(o, 0x3f800000, 0x3f800004, "rne")[:2], o, "rne", 0x3f800000, 0x3f800004, 1)[0] for o in ("pow-f32-x40400000", "pow-f32-y40000000")), "")
    refused("a digest that is not the images'", ("exp-f32-d00000000", 0, 5, "rne"), "digest")
    rc, out, err = tool.raw("list")
    d = re.search(r"^exp-f32: .*digest (\S+)$", out, re.M).group(1)
    rc, text, m = tool.run(f"exp-f32-d{d}", 0, 4, "rne")
    ok, why = judge_run(rc, text, f"exp-f32-d{d}", "rne", 0, 4, 1)
    check("refuse: CONTROL - the images' own digest is accepted, and the verdict names the op word as given", ok, why)
    refused("a bad digest word (7 digits)", ("exp-f32-d1234567", 0, 5, "rne"), "eight hex")
    refused("an unknown images directory", ("exp-f32", 0, 5, "rne"), "cannot read", imgs=os.path.join(work, "nowhere"))
    bad = os.path.join(work, "img-trunc")
    shutil.copytree(imgs, bad)
    with open(os.path.join(bad, "exp-fp32-rne.cftp"), "r+b") as fh:
        fh.truncate(100)
    refused("a truncated image (exp rne, 100 bytes)", ("exp-f32", 0, 5, "rne"), "exp-fp32-rne.cftp", imgs=bad)
    shutil.copy(os.path.join(imgs, "exp-fp32-rne.cftp"), os.path.join(bad, "exp-fp32-rne.cftp"))
    with open(os.path.join(bad, "exp-fp32-rtz.bank"), "r+b") as fh:
        fh.truncate(100)
    refused("a truncated bank (exp rtz, 100 bytes)", ("exp-f32", 0, 5, "rtz"), "exp-fp32-rtz.bank", imgs=bad)
    os.remove(os.path.join(bad, "exp-fp32-rdn.marks"))
    refused("a missing marks file (exp rdn)", ("exp-f32", 0, 5, "rdn"), "exp-fp32-rdn.marks", imgs=bad)
    with open(os.path.join(bad, "exp-fp32-rup.marks"), "w") as fh:
        fh.write("33ffffff\nnot hex\n")
    refused("a marks file with a line that is not hex", ("exp-f32", 0, 5, "rup"), "exp-fp32-rup.marks", imgs=bad)
    refused("a bad CFT_SWEEP_LANES", ("exp-f32", 0, 5, "rne"), env={"CFT_SWEEP_LANES": "0"})
    refused("a non-numeric CFT_SWEEP_LANES", ("exp-f32", 0, 5, "rne"), env={"CFT_SWEEP_LANES": "many"})
    refused("oracle with an unknown attribute", ("oracle", "exp-f32", "all"))
    rc, out, err = tool.raw("oracle", "exp-f32", "rne", stdin="3f800000\nxyz\n")
    check("refuse: oracle with a lane that is not hex: exit 2", rc == 2, f"rc {rc} {err[-100:]}")
    # a path that measures nothing says so and does not crash: one lane, an all-NaN slice
    rc, text, m = tool.run("exp-f32", 0x7fc00000, 0x7fc00001, "all")
    ok, why = judge_run(rc, text, "exp-f32", "all", 0x7fc00000, 0x7fc00001, 5)
    mk = marks_of(text)
    check("refuse: a slice of one lane that is a NaN runs: 5 cases, no mark, and the marks line says 0", ok and mk and mk[0] == 0, why)
    rc, text, m = tool.run("exp-f32", 0x7fc00000, 0x7fc01000, "rne", env={"CFT_SWEEP_LANES": "7"})
    ok, why = judge_run(rc, text, "exp-f32", "rne", 0x7fc00000, 0x7fc01000, 1)
    check("refuse: an all-NaN slice at 7 lanes a call (a short last call) is judged whole", ok, why)


def group_sabotage(tool, work, names):
    vol = os.path.join(work, "img-sab3")
    rc, o = gen(vol, "--bound-shift", "34", "--names", ",".join(names), "--attrs", "rtz")
    check("sabotage: the images with marks (--bound-shift 34) are generated", rc == 0, o[-200:])
    for n in names:
        lo = 0x3f7ff000
        for s, want in (("1", "MISMATCH"), ("2", "FLAGS")):
            rc, text, m = tool.run(f"{n}-f32", lo, lo + 512, "all", env={"CFT_SOAK_SABOTAGE": s})
            check(f"sabotage: {n} =1/2 {s} over 512 lanes exits 1 and prints {want} lines", rc == 1 and f"  {want} " in text,
                  f"rc {rc} {text[-200:]}")
        rc, text, m = tool.run(f"{n}-f32", lo, lo + 512, "all")
        ok, why = judge_run(rc, text, f"{n}-f32", "all", lo, lo + 512, 5)
        check(f"sabotage: {n} the same slice passes without", ok, why)
        lo3 = 0x3f000000
        rc, text, m = tool.run(f"{n}-f32", lo3, lo3 + 4096, "rtz", imgs=vol, env={"CFT_SOAK_SABOTAGE": "3"})
        mk = marks_of(text)
        check(f"sabotage: {n} =3 over 4096 lanes with marks ({mk and mk[0]}) exits 1 on the call's STATUS check alone: a FLAGS line "
              f"for STATUS[6], and no MISMATCH line", rc == 1 and "STATUS[6] set and no lane" in text
              and text.count("  FLAGS ") == 1 and "  MISMATCH " not in text
              and mk is not None and mk[0] == 0, f"rc {rc} {text[-300:]}")
        rc, text, m = tool.run(f"{n}-f32", lo3, lo3 + 4096, "rtz", imgs=vol)
        mk = marks_of(text)
        check(f"sabotage: {n} the same marked slice passes without =3 (marks counted, not failed)",
              rc == 0 and mk is not None and mk[0] > 0, f"rc {rc} {mk}")
    rc, text, m = tool.run("exp-f32", 0x3f800000, 0x3f800010, "rne", env={"CFT_SOAK_SABOTAGE": "3"})
    check("sabotage: =3 over a slice with no marked lane says so on stderr and passes (it sabotages nothing)",
          rc == 0 and "nothing is sabotaged" in text, f"rc {rc} {text[-200:]}")
    # parcel M3X2: pow at y = 2 over 64 lanes from x = 3 (whose lane 0x40400000 is marked under every attribute)
    for op in ("pow-f32-y40000000", "pow-f32-x40400000"):
        lo = 0x40400000
        for s, want in (("1", "MISMATCH"), ("2", "FLAGS")):
            rc, text, m = tool.run(op, lo, lo + 64, "all", env={"CFT_SOAK_SABOTAGE": s})
            check(f"sabotage: {op} =1/2 {s} over 64 lanes exits 1 and prints {want} lines", rc == 1 and f"  {want} " in text, f"rc {rc} {text[-200:]}")
        rc, text, m = tool.run(op, lo, lo + 64, "all")
        ok, why = judge_run(rc, text, op, "all", lo, lo + 64, 5)
        check(f"sabotage: {op} the same slice passes without", ok, why)
    op, lo = "pow-f32-y40000000", 0x40400000
    rc, text, m = tool.run(op, lo, lo + 64, "all", env={"CFT_SOAK_SABOTAGE": "3"})
    mk = marks_of(text)
    check("sabotage: pow =3 over the slice with x = 3 marked exits 1 on the call's STATUS check (STATUS[6] set and no lane's byte has bit 7) and counts no mark",
          rc == 1 and "STATUS[6] set and no lane" in text and mk is not None and mk[0] == 0, f"rc {rc} {text[-300:]}")


def run_plant_slice(exe, imgs, op, lo, hi, mode, env=None):
    t = Sweep(exe, imgs)
    rc, text, m = t.run(op, lo, hi, mode, env=env)
    return rc, text, m, (counts(m) if m else None)


def group_plants(tool, tree, work, imgs):
    base = Sweep(tool.path, imgs)

    def plant_imgs(name, *args):
        d = os.path.join(work, "pl-" + name)
        rc, o = gen(d, *args)
        check(f"plants: the generator builds {name}", rc == 0, o[-200:])
        return d

    # (a) a wrong word
    d = plant_imgs("table_entry", "--names", "exp", "--plant", "table_entry", "--attrs", "rne")
    rc, text, m, c = run_plant_slice(tool.path, d, "exp-f32", 0x3e800000, 0x3e804000, "rne")
    check("plants: exp table_entry over 2^14 normal x at 0.25 (the table's entry j = 3 is reached there only) is red in value mismatches", rc == 1 and c and c[1] > 0, f"rc {rc} {c}")
    rc, text, m, c = run_plant_slice(tool.path, imgs, "exp-f32", 0x3e800000, 0x3e804000, "rne")
    check("plants: ... CONTROL, the plain exp, is green", judge_run(rc, text, "exp-f32", "rne", 0x3e800000, 0x3e804000, 1)[0], f"{c}")
    # (b) a flag dropped: sin inf_flag_dropped
    d = plant_imgs("inf_flag_dropped", "--names", "sin", "--plant", "inf_flag_dropped", "--attrs", "rne")
    tot_v = tot_f = 0
    for lo in (0x7f800000, 0xff800000):
        rc, text, m, c = run_plant_slice(tool.path, d, "sin-f32", lo, lo + 1, "rne")
        tot_v += c[1] if c else 0
        tot_f += c[2] if c else 0
        check(f"plants: sin inf_flag_dropped at {lo:#x} exits 1", rc == 1, f"rc {rc}")
    check("plants: ... red in flag mismatches and in no value mismatch", tot_f > 0 and tot_v == 0, f"V {tot_v} F {tot_f}")
    rc, text, m, c = run_plant_slice(tool.path, imgs, "sin-f32", 0x7f800000, 0x7f800001, "rne")
    check("plants: ... CONTROL, the plain sin at +inf, is green", judge_run(rc, text, "sin-f32", "rne", 0x7f800000, 0x7f800001, 1)[0], f"{c}")
    # (c) log1p pminn_dropped under rtz at x = 2^emin
    d = plant_imgs("pminn_dropped", "--names", "log1p", "--plant", "pminn_dropped", "--attrs", "rtz")
    rc, text, m, c = run_plant_slice(tool.path, d, "log1p-f32", 0x00800000, 0x00800001, "rtz")
    check("plants: log1p pminn_dropped under rtz at x = 2^emin is red in flag mismatches", rc == 1 and c and c[2] > 0, f"rc {rc} {c}")
    rc, text, m, c = run_plant_slice(tool.path, imgs, "log1p-f32", 0x00800000, 0x00800001, "rtz")
    check("plants: ... CONTROL, the plain log1p, is green", judge_run(rc, text, "log1p-f32", "rtz", 0x00800000, 0x00800001, 1)[0], f"{c}")
    # (d) a mark silenced: red by the .marks list, and by no value mismatch
    d = plant_imgs("mark_silenced", "--names", "exp", "--plant", "mark_silenced", "--attrs", "rtz")
    tv = tf = tm = 0
    for lane in FIVE:
        rc, text, m, c = run_plant_slice(tool.path, d, "exp-f32", lane - 4, lane + 5, "rtz")
        mk = marks_of(text)
        tv += c[1] if c else 0
        tf += c[2] if c else 0
        tm += mk[0] if mk else 0
    check("plants: exp mark_silenced under rtz over the five lanes: 5 flag mismatches by the .marks list, no value mismatch, no mark counted",
          tf == 5 and tv == 0 and tm == 0, f"V {tv} F {tf} marks {tm}")
    tm = tf = 0
    for lane in FIVE:
        rc, text, m, c = run_plant_slice(tool.path, imgs, "exp-f32", lane - 4, lane + 5, "rtz")
        mk = marks_of(text)
        tf += c[2] if c else 0
        tm += mk[0] if mk else 0
    check("plants: ... CONTROL, the plain exp, marks the five and has no flag mismatch", tf == 0 and tm == 5, f"F {tf} marks {tm}")
    # (e) the oracle given the wrong attribute
    exe = plant_tool(tree, work, "oracle_attr", [("tools/mpfr_tfn.h", "        tunb = raw_tfn(runb, fn, a, b, nn, rnd);\n",
                                                "        tunb = raw_tfn(runb, fn, a, b, nn, rnd == MPFR_RNDN ? MPFR_RNDZ : rnd);\n")])
    if exe:
        rc, text, m, c = run_plant_slice(exe, imgs, "exp-f32", 0x3f000000, 0x3f001000, "rne")
        check("plants: raw_tfn given rtz for rne is red in value mismatches", rc == 1 and c and c[1] > 0, f"rc {rc} {c}")
    # (f) a count short
    exe = plant_tool(tree, work, "short", [("tools/routine_sweep.c", "for (i = 0; i < nl; i++) {   /* the lanes of one call */",
                                           "for (i = 0; i + 1 < nl; i++) {   /* the lanes of one call */")])
    if exe:
        rc, text, m, c = run_plant_slice(exe, imgs, "exp-f32", 0x3f000000, 0x3f000100, "all")
        try:
            L.parse_soak(text, rc, "exp-f32", "all", None, 5 * 256, {"encodings": 256, "per_encoding": 5})
            refused_by_cover = False
        except L.VerdictError as ex:
            refused_by_cover = "cases" in str(ex)
        m1 = L.SOAK_LINE.search(text)
        check("plants: the tool stopping one lane early (a call's last lane unjudged) exits 0 with no mismatch and a short count, "
              "and L.parse_soak's cover rule refuses the verdict", rc == 0 and m1 is not None and int(m1.group(3)) < 5 * 256
              and refused_by_cover, f"rc {rc} {m1 and m1.group(0)}")
    # parcel M3X2: a plant of pow's own (mark_silenced: the mark never set in the flag word), where the control marks x = 3 at y = 2 by design
    d = plant_imgs("pow_mark_silenced", "--names", "pow", "--plant", "mark_silenced", "--attrs", "rne")
    rc, text, m, c = run_plant_slice(tool.path, d, "pow-f32-y40000000", 0x40400000, 0x40400100, "rne")
    check("plants: pow mark_silenced under rne over 256 lanes from x = 3 (y = 2: 3^2 = 9 is exact, and the plant's V is not) is red in value or flag mismatches",
          rc == 1 and c and (c[1] > 0 or c[2] > 0), f"rc {rc} {c}")
    rc, text, m, c = run_plant_slice(tool.path, imgs, "pow-f32-y40000000", 0x40400000, 0x40400100, "rne")
    check("plants: ... CONTROL, the plain pow over the same slice, is green and counts its mark on an exact lane",
          judge_run(rc, text, "pow-f32-y40000000", "rne", 0x40400000, 0x40400100, 1)[0] and "1 marked on an exact lane" in text, f"{c}")
    # (g) the fast path rounding rup as rtz
    exe = plant_tool(tree, work, "fast_rup", [("tools/routine_sweep.c", "        case 3: away = !sign; break;                    /* rup */\n",
                                               "        case 3: away = 0; break;                        /* rup */\n")])
    if exe:
        rc, text, m, c = run_plant_slice(exe, imgs, "exp-f32", 0x3f000000, 0x3f000400, "all", env={"CFT_SWEEP_ORACLE_CHECK": "1"})
        check("plants: a fast path that rounds rup as rtz is red under CFT_SWEEP_ORACLE_CHECK=1: ORACLE value mismatches",
              rc == 1 and c and c[1] > 0 and "MISMATCH ORACLE rup" in text, f"rc {rc} {c}")
    rc, text, m, c = run_plant_slice(tool.path, imgs, "exp-f32", 0x3f000000, 0x3f000400, "all", env={"CFT_SWEEP_ORACLE_CHECK": "1"})
    check("plants: ... CONTROL, the real fast path under the same check, is green",
          judge_run(rc, text, "exp-f32", "all", 0x3f000000, 0x3f000400, 5)[0], f"{c}")
    if exe:
        rc, text, m, c = run_plant_slice(exe, imgs, "pow-f32-y3fc00000", 0x3f800000, 0x3f800400, "all", env={"CFT_SWEEP_ORACLE_CHECK": "1"})
        check("plants: ... and the same plant over pow at y = 1.5 (x swept: the two-operand fast path) is red too", rc == 1 and c and c[1] > 0 and "MISMATCH ORACLE rup" in text, f"rc {rc} {c}")
    rc, text, m, c = run_plant_slice(tool.path, imgs, "pow-f32-y3fc00000", 0x3f800000, 0x3f800400, "all", env={"CFT_SWEEP_ORACLE_CHECK": "1"})
    check("plants: ... CONTROL, the real fast path over pow at y = 1.5 under the same check, is green", judge_run(rc, text, "pow-f32-y3fc00000", "all", 0x3f800000, 0x3f800400, 5)[0], f"{c}")


RULE_X = X9 + (0x40400000, 0x3fffffff, 0x1f800000, 0x00000f00)     # the nine x, 3, a full significand just under 2, 2^-62, a subnormal
RULE_SIGN = 0x80000000


def rule_class_py(har, FP32, y, x):
    """The harness's class of the lane (y, x): 'must', 'band' or 'none' (_tq_shape's shape is None, or t at or past hi)."""
    t = har._tq_shape(FP32, (y, x))
    if t is None:
        return "none"
    lo, hi = har._tq_band_tw(FP32)
    return "must" if t < lo else ("band" if t < hi else "none")


def rule_edges_py(har, FP32, x):
    """(first |y| with t >= lo, first |y| with t >= hi) for x with the shape, by bisection on _tq_shape (monotone in |y|), or None."""
    if har._tq_shape(FP32, (1, x)) is None:
        return None
    lo, hi = har._tq_band_tw(FP32)

    def first(edge):
        a, b = 1, x                                           # at |y| = x t is 1, past both edges
        while a < b:
            m = (a + b) // 2
            t = har._tq_shape(FP32, (m, x))
            if t is None or t >= edge:
                b = m
            else:
                a = m + 1
        return a
    return first(lo), first(hi)


def rule_lanes(har, FP32, x, rng):
    """The lanes for x: both band edges and their neighbours, the ends of the shape, exact quotients (y = x 2^-k, where an encoding), the specials, random lanes
    in the must, band and out parts; each in both signs."""
    base = {0, 1, 2, 3, 0x007fffff, 0x00800000, 0x00800001, 0x3f800000, 0x7f7fffff, 0x7f800000, 0x7fc00000, 0x7fc00001, x - 1, x, x + 1}
    ed = rule_edges_py(har, FP32, x)
    if ed:
        for e in ed:
            base |= {e - 2, e - 1, e, e + 1, e + 2}
        for _ in range(40):
            for a, b in ((1, ed[0]), (ed[0], ed[1]), (ed[1], x)):      # must, band, out
                if a < b:
                    base.add(rng.randrange(a, b))
    if x >= 0x00800000 and x < 0x7f800000:
        for k in range(1, 254):
            if x - k * 0x800000 >= 0x00800000:
                base.add(x - k * 0x800000)                   # y = x 2^-k (x's significand, exact quotient 2^-k)
    out = set()
    for y in base:
        if 0 <= y < 0x80000000:
            out |= {y, y | RULE_SIGN}
    return sorted(out)


def group_rule(tool, tree, work, imgs, base_dir):
    FP32, ml, routines, sf, T, _har = mods()
    import random
    import mathlib_inv_harness as har           # _tq_shape and _tq_band_tw
    rng = random.Random(20261116)
    seen = {"must": 0, "band": 0, "none": 0}
    total = 0
    bad: list = []
    xs_with_all = []
    for x in RULE_X:
        op = f"atan2-f32-x{x:08x}"
        lanes = rule_lanes(har, FP32, x, rng)
        rc, out, err = tool.raw("rule", op, stdin="".join(f"{y:08x}\n" for y in lanes))
        rows = [ln.split() for ln in out.splitlines()]
        if rc != 0 or len(rows) != len(lanes):
            check(f"rule: `routine-sweep rule {op}` answers every lane", False, f"rc {rc}, {len(rows)} lines for {len(lanes)}: {err[-200:]}")
            continue
        got = {int(a, 16): c for a, c in rows}
        mine = {y: rule_class_py(har, FP32, y, x) for y in lanes}
        bad += [(hex(x), hex(y), got[y], mine[y]) for y in lanes if got[y] != mine[y]]
        cl = {c: sum(1 for y in lanes if mine[y] == c) for c in seen}
        for c in seen:
            seen[c] += cl[c]
        total += len(lanes)
        ed_ = rule_edges_py(har, FP32, x)
        # the harness's own edges say which parts x has (a small x has no |y| as small as the rule's range): the set holds each part x has and none it has not
        xs_with_all.append((x, (cl["must"] > 0) == bool(ed_ and ed_[0] > 1) and (cl["band"] > 0) == bool(ed_ and ed_[1] > ed_[0]) and cl["none"] > 0))
    check(f"rule: the tool's classes equal the harness's (_tq_shape, _tq_band_tw) on {total} lanes of {len(RULE_X)} x, both signs of y, both band edges and their "
          f"neighbours, exact quotients and random lanes among them", total > 0 and not bad, f"{bad[:4]} ({len(bad)} differ)")
    check("rule: the lanes are not all of one class - each x has in its set must lanes where the harness's edges give any, band lanes where they give any, and "
          f"lanes of neither (a negative x has none in the rule, a small x no must lane); set sizes over the {len(RULE_X)} x: {seen}",
          all(ok for _, ok in xs_with_all) and all(seen[c] > 0 for c in seen), f"{[(hex(x), ok) for x, ok in xs_with_all if not ok]} {seen}")
    # the edges the harness has, as first encodings, against the tool's own report of them
    x = 0x3f800000
    ed = rule_edges_py(har, FP32, x)
    rc, out, err = tool.raw("rule", f"atan2-f32-x{x:08x}", stdin="")
    check("rule: x = 1: the tool's edges (stderr of `rule`) are the harness's first encodings at lo and hi",
          rc == 0 and f"must mark |y| in [1, 0x{ed[0]:08x}), band [0x{ed[0]:08x}, 0x{ed[1]:08x})" in err, f"{ed} {err}")
    check("rule: a name with no rule is refused, exit 2: exp-f32 (a one-operand routine), atan2 with no x", tool.raw("rule", "exp-f32")[0] == 2
          and tool.raw("rule", "atan2-f32")[0] == 2, "")
    # a sweep over must, band and out lanes of x = 1
    lo, hi = ed[0] - 2048, ed[1] + 1024
    op = f"atan2-f32-x{x:08x}"
    rc, text, m = tool.run(op, lo, hi, "all")
    ok, why = judge_run(rc, text, op, "all", lo, hi, 5)
    mk = marks_of(text)
    rl = re.search(r"^(\S+) all: (\d+) in the rule \(must mark (\d+), band (\d+)\), (\d+) must-mark lanes not marked$", text, re.M)
    n_must, n_band = 2048, ed[1] - ed[0]
    check("rule: x = 1 over 2048 must-mark lanes, the whole band and 1024 out lanes: the verdict passes (exit 0), every mark is in the rule (0 off the list), "
          "the rule line's must mark is 5 x 2048 (every must lane marked under each attribute), its band count is between 1 and 5 x the band, and "
          "no must-mark lane is unmarked", ok and mk is not None and mk[2] == 0 and rl is not None and int(rl.group(3)) == 5 * n_must
          and 0 < int(rl.group(4)) < 5 * n_band and int(rl.group(5)) == 0 and mk[0] == int(rl.group(2)), f"{why} {mk} {rl and rl.group(0)}")
    # the marks inside the slice are the golden fragment's, on a sample of each part
    f = {a: ml.fragment("atan2", FP32, {sf.RND_NAMES[r]: r for r in sf.RND_NAMES}[a]) for a in ("rne", "rtz")}
    smp = [rng.randrange(lo, ed[0]) for _ in range(12)] + [rng.randrange(ed[0], ed[1]) for _ in range(12)] + [rng.randrange(ed[1], hi) for _ in range(12)]
    cls_of = {y: rule_class_py(har, FP32, y, x) for y in smp}
    okm = True
    for a, fr in f.items():
        for y in smp:
            mk_ = bool(ml.evaluate(fr, (y, x))[1] & ml.MARK)
            if cls_of[y] == "must" and not mk_ or cls_of[y] == "none" and mk_:
                okm = False
    check("rule: golden fragment (mathlib.evaluate) on 36 lanes of the slice under rne and rtz: every must-mark lane marked, no out lane marked (the band's either)",
          okm and {"must", "band", "none"} <= set(cls_of.values()), f"{[(hex(y), c) for y, c in cls_of.items()][:6]}")
    # negative x and a subnormal x: no rule, the rule line is all zeros
    rc, text, m = tool.run("atan2-f32-xbf800000", 0x19000000, 0x19000040, "rne")
    rl = re.search(r"in the rule \(must mark (\d+), band (\d+)\), (\d+) must-mark lanes not marked$", text, re.M)
    check("rule: x = -1 (the sign bit set): the rule line is 0, 0 and 0, and the slice passes",
          judge_run(rc, text, "atan2-f32-xbf800000", "rne", 0x19000000, 0x19000040, 1)[0] and rl is not None and rl.groups() == ("0", "0", "0"), text[-200:])
    # the plants: images built with each fail over a must-mark slice, by the rule's name; the plain images pass the same slice
    slice_lo, slice_hi = 0x19000000, 0x19002000                    # 2^-77, below the single word's edge 2^-76 and above the double word's 2^-100
    pln = {}
    for plant in ("range_off", "range_low"):
        d = os.path.join(work, "pl-" + plant)
        rc, o = gen(d, "--names", "atan2", "--plant", plant)
        check(f"rule: the generator builds atan2 with --plant {plant}", rc == 0, o[-200:])
        if rc != 0:
            continue
        dg = re.search(r"^digest atan2 (\S+)$", open(os.path.join(d, "manifest.txt")).read(), re.M)
        pln[plant] = (d, dg.group(1))
        pop = f"atan2-f32-x3f800000-d{dg.group(1)}"
        rc, text, m = Sweep(tool.path, d).run(pop, slice_lo, slice_hi, "all")
        rl = re.search(r"in the rule \(must mark (\d+), band (\d+)\), (\d+) must-mark lanes not marked$", text, re.M)
        check(f"rule: atan2 --plant {plant} over {slice_hi - slice_lo} must-mark lanes (x = 1, y near 2^-77) exits 1, names the rule in its FLAGS lines, and "
              f"counts {5 * (slice_hi - slice_lo)} must-mark lanes not marked, all of them flag mismatches",
              rc == 1 and m is not None and counts(m)[2] == 5 * (slice_hi - slice_lo) and counts(m)[1] == 0
              and rl is not None and int(rl.group(3)) == 5 * (slice_hi - slice_lo) and "(in the rule's must-mark range, and not marked)" in text,
              f"rc {rc} {m and m.group(0)} {rl and rl.group(0)}")
    rc, text, m = tool.run(op, slice_lo, slice_hi, "all")
    rl = re.search(r"in the rule \(must mark (\d+), band (\d+)\), (\d+) must-mark lanes not marked$", text, re.M)
    check("rule: ... CONTROL, the plain images over the same slice pass, every lane marked and in the rule's must mark",
          judge_run(rc, text, op, "all", slice_lo, slice_hi, 5)[0] and rl is not None and rl.groups() == (str(5 * (slice_hi - slice_lo)), "0", "0"), text[-200:])
    # a tool with a doctored rule: no must-mark range (the plants then pass, the classes are not the harness's), and an edge moved
    exe = plant_tool(tree, work, "rule_nomust", [("tools/routine_sweep.c", "        *yb_lo = first_t_at_least(x, RULE_EPS_DEN - RULE_EPS_NUM, RULE_EPS_DEN);\n",
                                                 "        *yb_lo = 1;\n")])
    if exe and "range_off" in pln:
        pop = f"atan2-f32-x3f800000-d{pln['range_off'][1]}"
        rc, text, m = Sweep(exe, pln["range_off"][0]).run(pop, slice_lo, slice_hi, "all")
        check("rule: a tool whose rule has no must-mark range (the first band lane is |y| = 1) passes the range_off images over the must-mark slice: it is the rule "
              "that makes the plant red", rc == 0 and m is not None and counts(m)[2] == 0, f"rc {rc} {m and m.group(0)}")
    exe = plant_tool(tree, work, "rule_edge", [("tools/routine_sweep.c", "#define RULE_EPS_NUM 28u ", "#define RULE_EPS_NUM 29u ")])
    if exe:
        got2, _ = tool_rule(Sweep(exe, imgs), "atan2-f32-x3f800000", [ed[0] - 1, ed[0], ed[1] - 1, ed[1]])
        mine2 = [rule_class_py(har, FP32, y, 0x3f800000) for y in (ed[0] - 1, ed[0], ed[1] - 1, ed[1])]
        check("rule: a tool whose INV_EPS_T is 29/10000 for 28/10000 gives other classes than the harness's at the band edges (the comparison is red on it)",
              got2 is not None and got2 != mine2, f"{got2} {mine2}")
    # every other op's stdout is the baseline binary's, byte for byte
    if not base_dir:
        skip("rule: other ops' stdout byte for byte", "needs --baseline-tree DIR (git archive REV host | tar -x -C DIR)")
        return
    bt = X.copy_tree(base_dir, os.path.join(work, "base-tree"))
    for exe_ in ("routine-sweep", "routine-sweep.exe"):
        if os.path.isfile(os.path.join(bt, "host", exe_)):
            os.remove(os.path.join(bt, "host", exe_))
    log, rc = build_tool(bt, "the baseline")
    bexe = os.path.join(bt, "host", "routine-sweep")
    if rc != 0 or not os.path.exists(bexe):
        check("rule: the baseline's routine-sweep builds", False, log[-300:])
        return
    for op_, lo_, hi_, mode_ in (("exp-f32", 0x33fffffb, 0x34000004, "all"), ("exp-f32", 0x3f000000, 0x3f001000, "rtz"),
                                 ("log1p-f32", 0x35400000, 0x35400010, "all"), ("log1p-f32", 0xb53ffff0, 0xb5400010, "rne"),
                                 ("tan-f32", 0x3f000000, 0x3f000400, "all"), ("sin-f32", 0x7f800000, 0x7f800003, "all")):
        r1 = tool.raw(op_, lo_, hi_, mode_)
        r2 = Sweep(bexe, imgs).raw(op_, lo_, hi_, mode_)
        check(f"rule: {op_} [{lo_:#x}, {hi_:#x}) {mode_}: this tool's stdout and exit status are the baseline's, byte for byte ({len(r1[1])} bytes)",
              r1[0] == r2[0] and r1[1] == r2[1] and len(r1[1]) > 100, f"rc {r1[0]} {r2[0]}: {r1[1][-150:]!r} vs {r2[1][-150:]!r}")


def tool_rule(tool, op, lanes):
    """routine-sweep rule: ([class of each lane], '') or (None, message)."""
    rc, out, err = tool.raw("rule", op, stdin="".join(f"{y:08x}\n" for y in lanes))
    rows = [ln.split() for ln in out.splitlines()]
    if rc != 0 or len(rows) != len(lanes):
        return None, f"rc {rc}: {err[-200:]}"
    return [c for _, c in rows], ""


def group_unchanged(tree, base_dir, work):
    probe = subprocess.run(["sh", "-c", "printf '#include <mpfr.h>\\n#if MPFR_VERSION < MPFR_VERSION_NUM(4,2,0)\\n#error old\\n#endif\\n' "
                                        "| cc -E -x c - >/dev/null 2>&1"])
    if probe.returncode != 0:
        skip("unchanged", "mpfr-check needs MPFR 4.2.0 or newer (Pi-variants, exp2m1 ...) and this host's is older; run it on the desktop's mingw64")
        return
    if not base_dir:
        skip("unchanged", "needs --baseline-tree DIR (git archive REV host | tar -x -C DIR)")
        return
    outs = []
    for label, t in (("this tree", tree), ("the baseline", base_dir)):
        t2 = X.copy_tree(t, os.path.join(work, "mc-" + label.replace(" ", "-")))
        for exe in ("mpfr-check", "mpfr-check.exe"):
            p = os.path.join(t2, "host", exe)
            if os.path.isfile(p):
                os.remove(p)
        log, rc = build_tool(t2, label, ("mpfr-check",))
        if rc != 0:
            check(f"unchanged: mpfr-check builds in {label}", False, log[-300:])
            return
        env = dict(os.environ, CFT_MPFR_PHASES="transcend,trig,radian,table91", CFT_MPFR_FORMATS="fp32")
        exe = os.path.join(t2, "host", "mpfr-check")
        p = subprocess.run(NICE + [exe if os.path.exists(exe) else exe + ".exe", "24", "7"], capture_output=True, text=True, env=env, timeout=3600)
        outs.append((p.returncode, p.stdout + p.stderr))
    (rc1, o1), (rc2, o2) = outs
    check("unchanged: mpfr-check's output and exit status are the baseline's, byte for byte, the first (version) line apart",
          rc1 == rc2 and o1.split("\n")[1:] == o2.split("\n")[1:] and len(o1) > 100, f"rc {rc1} {rc2}, {len(o1)} {len(o2)} bytes")


def group_rate(tool, names, lanes):
    print(f"  rate (software backend, {lanes} lanes under all, load: {os.getloadavg()[0]:.1f} on {os.cpu_count()} threads at the start):")
    for n in names:
        lo = 0x3f800000 - lanes // 2
        rc, text, m = tool.run(f"{n}-f32", lo, lo + lanes, "all", env={"CFT_SWEEP_LANES": "16384"})
        t = re.search(r"device ([\d.]+) s, oracle ([\d.]+) s", text)
        ok, why = judge_run(rc, text, f"{n}-f32", "all", lo, lo + lanes, 5)
        if t:
            d, o = float(t.group(1)), float(t.group(2))
            print(f"    {n:6s} device {d:8.2f} s oracle {o:6.2f} s  {lanes / (d + o):9.0f} lanes/s ({'ok' if ok else 'RED'})")
        else:
            print(f"    {n:6s} no timing line: {why}")


def term_case(exe: str, imgs: str, stall: str, after: float = 1.5, sig: str = "TERM", hold: str = "", second: float = 0.0):
    """Run a slice with the tool held in a phase (CFT_SWEEP_STALL), signal it after `after` seconds, and return (rc, the stop line's match or None, how long it took to end):
    the tool's stderr is read to its `image` line first, so the signal reaches the slice and not the start-up."""
    import signal as _sig
    e = dict(os.environ)
    e.pop("CFT_SOAK_ARTIFACT", None)
    e.update(CFT_SWEEP_IMAGES=imgs, CFT_SWEEP_STALL=stall, CFT_SWEEP_PROGRESS_S="0.2", CFT_SWEEP_LANES="64")
    if hold:
        e["CFT_SWEEP_TERM_HOLD"] = hold
    p = subprocess.Popen([exe, "exp-f32", "0x3f800000", "0x3f800100", "rne"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=e)
    first = p.stderr.readline()
    t_start = time.time()
    buf = [first]
    while "image exp" not in buf[-1] and buf[-1]:
        buf.append(p.stderr.readline())
    time.sleep(after)
    t_sig = time.time()
    p.send_signal(getattr(_sig, "SIG" + sig))
    if second:
        time.sleep(second)                     # a second TERM while the handler is held (GNU timeout sends two, 0.1 ms apart)
        try:
            p.send_signal(getattr(_sig, "SIG" + sig))
        except OSError:
            pass
    try:
        p.wait(timeout=20)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    rest = p.stderr.read()
    p.stdout.read()
    text = "".join(buf) + rest
    return p.returncode, L.ROUTINE_STOP_LINE.search(text), time.time() - t_sig


def group_lines(tool, tree, work, imgs):
    """Parcel M3Q: the tool's progress and stop lines (see the group's description above)."""
    op, lo, hi = "exp-f32", 0x3f800000, 0x3f801000
    rc, text, _m = tool.run(op, lo, hi, "rne", env={"CFT_SWEEP_LANES": "256", "CFT_SWEEP_PROGRESS_S": "0.0001"})
    prog = [L.ROUTINE_PROGRESS_LINE.fullmatch(x) for x in text.splitlines() if x.startswith("routine-sweep progress:")]
    done = [int(m.group(2)) for m in prog if m]
    check("lines: a run at 256 lanes a call over 4096 encodings writes progress lines the library's pattern matches (every one of them), a line a call (16)",
          prog and all(prog) and len(done) == 16, f"{len(prog)} lines: {text[-300:]}")
    check("lines: their `done` rises by a call's 256 to the slice's 4096 and every line says `of 4096`, and t does not go back",
          done == [256 * (i + 1) for i in range(16)] and all(int(m.group(3)) == 4096 for m in prog) and sorted(float(m.group(1)) for m in prog) == [float(m.group(1)) for m in prog], str(done))
    check("lines: the verdict of that run is judged as before (judge_run, its cover rule: parse_soak takes the log with the lines in it)", judge_run(rc, text, op, "rne", lo, hi, 1)[0], text[-300:])
    rc, text, _m = tool.run(op, lo, hi, "rne", env={"CFT_SWEEP_LANES": "256", "CFT_SWEEP_PROGRESS_S": "0"})
    check("lines: CFT_SWEEP_PROGRESS_S=0 writes none", rc == 0 and "routine-sweep progress" not in text, text[-200:])
    rc, text, _m = tool.run(op, lo, hi, "rne", env={"CFT_SWEEP_PROGRESS_S": "soon"})
    check("lines: a CFT_SWEEP_PROGRESS_S that is not a number is refused, exit 2, by name", rc == 2 and "CFT_SWEEP_PROGRESS_S" in text, f"rc {rc} {text[-200:]}")
    rc, text, _m = tool.run(op, lo, hi, "rne", env={"CFT_SWEEP_STALL": "nowhere:1"})
    check("lines: a CFT_SWEEP_STALL that names no phase is refused, exit 2, by name", rc == 2 and "CFT_SWEEP_STALL" in text, f"rc {rc} {text[-200:]}")
    rc, text, _m = tool.run(op, lo, hi, "rne", env={"CFT_SWEEP_LANES": "256"})
    check("lines: a run that is not stopped writes no stop line (and at the default 15 s, no progress line in this short a run)",
          rc == 0 and "stopped by TERM" not in text and "routine-sweep progress" not in text, text[-200:])
    # TERM, in each phase
    rc, m, took = term_case(tool.path, imgs, "device:30")
    check("lines: TERM in a device call (held there 30 s, signalled after 1.5 s) ends the tool at once with its stop line `in a device call`, the phase 1 to 6 s old and counted in the device's seconds",
          m is not None and m.group(1) == "in a device call" and 1.0 <= float(m.group(7)) <= 6.0 and float(m.group(5)) >= float(m.group(7)) and rc == -15 and took < 5.0,
          f"rc {rc}, {took:.1f} s, {m.group(0) if m else None}")
    rc, m, took = term_case(tool.path, imgs, "oracle:30")
    check("lines: TERM in the oracle (held there 30 s) says `in the oracle`, the phase 1 to 6 s old and counted in the oracle's seconds, the device's seconds those of the call before",
          m is not None and m.group(1) == "in the oracle" and 1.0 <= float(m.group(7)) <= 6.0 and float(m.group(6)) >= float(m.group(7)) and rc == -15 and took < 5.0,
          f"rc {rc}, {took:.1f} s, {m.group(0) if m else None}")
    check("lines: the stop line's `done` is 0 of the slice's 256 encodings (the first call, of 64 lanes, is the one held)",
          m is not None and int(m.group(3)) == 0 and int(m.group(4)) == 256, m.group(0) if m else "")
    rc, m, took = term_case(tool.path, imgs, "device:30", sig="KILL")
    check("lines: CONTROL - SIGKILL, which no handler can catch, leaves no stop line (so the check above can fail), and ends the tool with -9", m is None and rc == -9, f"rc {rc}, {m.group(0) if m else None}")
    # M3Q send-back 3: a second TERM while the first is being handled. CFT_SWEEP_TERM_HOLD=3 keeps the handler waiting 3 s before its write, and the second
    # TERM is sent 0.3 s after the first: the tool is inside the handler for 2.7 s more, whatever the machine's timing, so the second TERM arrives there
    # always. With signal()'s System V installation (SA_RESETHAND|SA_NODEFER) it kills the tool before the write; with the mask it waits for it.
    if sys.platform == "win32":
        skip("lines: a second TERM", "Windows has no TERM to deliver")
    else:
        rc, m, took = term_case(tool.path, imgs, "device:30", hold="3", second=0.3)
        check("lines: M3Q: a second TERM 0.3 s into a handler held 3 s (GNU timeout sends two) still gets the stop line written, and the tool ends by TERM (-15), after the hold",
              m is not None and m.group(1) == "in a device call" and rc == -15 and 2.0 <= took <= 8.0, f"rc {rc}, {took:.1f} s, {m.group(0) if m else None}")
        rc, m, took = term_case(tool.path, imgs, "device:30", hold="3")
        check("lines: M3Q: CONTROL - one TERM into the same hold writes the line after the hold (so the hold is what the check above waits in)", m is not None and rc == -15 and took >= 2.5, f"rc {rc}, {took:.1f} s")
        exe = plant_tool(tree, work, "term-signal-install", [("tools/routine_sweep.c", "sigaction(SIGTERM, &sa, NULL);", "signal(SIGTERM, on_term);")])
        if exe:
            rc, m, took = term_case(exe, imgs, "device:30", hold="3", second=0.3)
            check("lines: M3Q: a tool that installs the handler with signal() (System V under -std=c99) loses the stop line to the second TERM, and dies by TERM all the same: the mask is what keeps it",
                  m is None and rc == -15, f"rc {rc}, {took:.1f} s, {m.group(0) if m else None}")
    # a tool built without the handler is red where the plain one is green
    exe = plant_tool(tree, work, "no-term-handler", [("tools/routine_sweep.c", "    signal(SIGTERM, on_term);\n    rc = run_slice(&J, lo, hi);", "    rc = run_slice(&J, lo, hi);")])
    if exe:
        rc, m, took = term_case(exe, imgs, "device:30")
        check("lines: a tool built without the SIGTERM handler leaves no stop line under the same TERM (the plain tool's is above): the handler is what writes it", m is None and rc == -15, f"rc {rc}, {m.group(0) if m else None}")


def group_legs(tool, imgs, work):
    """Each leg of judge_run (and of the oracle and marks comparisons) failing alone on doctored input; green on the real one."""
    rc, text, m = tool.run("exp-f32", 0x3f800000, 0x3f800100, "all")
    op, lo, hi = "exp-f32", 0x3f800000, 0x3f800100
    check("legs: judge_run on a real run is green", judge_run(rc, text, op, "all", lo, hi, 5)[0], text[-200:])
    line = L.SOAK_LINE.search(text).group(0)
    cases = int(L.SOAK_LINE.search(text).group(3))

    def doctored(old, new, **kw):
        return judge_run(kw.get("rc", rc), text.replace(old, new, 1), kw.get("op", op), kw.get("mode", "all"), kw.get("lo", lo),
                         kw.get("hi", hi), kw.get("k", 5))[0]
    legs = {
        "exit status": doctored("x", "x", rc=1),
        "value mismatches": doctored("0 value mismatches", "1 value mismatches"),
        "flag mismatches": doctored("0 flag mismatches", "1 flag mismatches"),
        "a disagreement line": judge_run(rc, text + "  MISMATCH rne a=0x00000000 lib=0x1 mpfr=0x2\n", op, "all", lo, hi, 5)[0],
        "the op": judge_run(rc, text, "exp2-f32", "all", lo, hi, 5)[0],
        "the mode": judge_run(rc, text, op, "rne", lo, hi, 5)[0],
        "E": judge_run(rc, text, op, "all", lo, hi + 1, 5)[0],
        "cases": doctored(f"{cases} cases", f"{cases - 1} cases"),
        "skipped": doctored("0 skipped", "1 skipped"),
        "k": judge_run(rc, text, op, "all", lo, hi, 1)[0],
        "no verdict": judge_run(rc, text.replace(line, ""), op, "all", lo, hi, 5)[0],
        "two verdicts": judge_run(rc, text + line + "\n", op, "all", lo, hi, 5)[0],
    }
    for leg, ok in legs.items():
        check(f"legs: judge_run fails on its own, doctored {leg}", not ok, "")
    mk = marks_of(text)
    check("legs: marks_of reads the marks line and a doctored line has no parse", mk is not None and marks_of(text.replace("guesses", "gesses")) is None, f"{mk}")
    # the exact line, read by the driver's parser (hw/card_stress_lib.py): green on a real pow log, each damage refused by name, and refused for an op that has no exact family
    pop = "pow-f32-y40000000"
    rcp, ptext, _mp = tool.run(pop, 0x40400000, 0x40400010, "all")
    pr = None
    try:
        pr = L.parse_routine_marks(ptext, pop, "all")
    except L.VerdictError as e:
        pr = str(e)
    check("legs: parse_routine_marks reads a real pow log, the exact line 5 and its five MARK lines exact", isinstance(pr, dict) and pr["exact"] == 5 and sum(n["exact"] for n in pr["named"]) == 5, f"{pr}")
    damaged = {
        "the exact line gone": re.sub(r"^.*marked on an exact lane\n", "", ptext, flags=re.M),
        "the exact count above the total": ptext.replace("5 marked on an exact lane", "6 marked on an exact lane"),
        "the exact count with off the list over it": ptext.replace("0 off the list", "1 off the list").replace("5 marked on an exact lane", "5 marked on an exact lane"),
        "another op's exact line": ptext.replace("pow-f32-y40000000 all: 5 marked on", "pow-f32-y40000001 all: 5 marked on"),
        "a MARK line that is not exact": ptext.replace(" (exact lane)", "", 1),
        "a second exact line": ptext + "pow-f32-y40000000 all: 5 marked on an exact lane\n",
    }
    for what, t in damaged.items():
        try:
            L.parse_routine_marks(t, pop, "all")
            red = False
        except L.VerdictError:
            red = True
        check(f"legs: parse_routine_marks refuses a pow log with {what}", red, "")
    try:
        L.parse_routine_marks(tool.run("exp-f32", 0x33fffffb, 0x34000004, "all")[1] + "exp-f32 all: 0 marked on an exact lane\n", "exp-f32", "all")
        red = False
    except L.VerdictError:
        red = True
    check("legs: ... and refuses an exact line in the log of an op that has none (exp)", red, "")
    a = {1: (0x3f800000, 0x10), 2: (0x40000000, 0x10)}
    check("legs: diff_oracle is empty on equal maps", not diff_oracle(a, dict(a)), "")
    check("legs: diff_oracle sees a bits difference", bool(diff_oracle(a, {1: (0x3f800001, 0x10), 2: a[2]})), "")
    check("legs: diff_oracle sees a flags difference", bool(diff_oracle(a, {1: (0x3f800000, 0x00), 2: a[2]})), "")
    check("legs: diff_oracle sees a missing lane", bool(diff_oracle({1: a[1]}, a)), "")
    check("legs: diff_oracle sees a non-canonical NaN (0x7fe00000 for 0x7fc00000)", bool(diff_oracle({1: (0x7fe00000, 1)}, {1: (0x7fc00000, 1)})), "")
    # the agree group's comparison: evaluate of a PLANTED fragment is not the oracle's at x near 0.25, where table_entry acts
    FP32, ml, routines, sf, T, har = mods()
    lanes = slice_lanes(0x3e800000, 64)
    gotl, _ = tool_oracle(tool, "exp-f32", "rne", lanes)
    pf = ml.build("exp", FP32, sf.RND_RNE, plant="table_entry").fragment()
    plain = ml.fragment("exp", FP32, sf.RND_RNE)
    check("legs: the agree comparison is green on the plain exp over 64 lanes at 0.25", all(gotl[x] == ml.evaluate(plain, x) for x in lanes), "")
    check("legs: ... and red on exp with table_entry planted (evaluate is not the oracle's)",
          any(gotl[x] != ml.evaluate(pf, x) for x in lanes), "")
    # the marks group's comparison: the tool's count on --bound-shift 34 images is not the plain fragment's (0) over the same lanes
    vol = os.path.join(work, "img-legs-s34")
    rc, o = gen(vol, "--names", "exp", "--attrs", "rtz", "--bound-shift", "34")
    rc, text, m = tool.run("exp-f32", 0x3f000000, 0x3f000000 + 4096, "rtz", imgs=vol)
    mk = marks_of(text)
    py_plain = sum(1 for x in range(0x3f000000, 0x3f000000 + 256) if ml.evaluate(ml.fragment("exp", FP32, sf.RND_RTZ), x)[1] & ml.MARK)
    rc2, text2, m2 = tool.run("exp-f32", 0x3f000000, 0x3f000000 + 256, "rtz", imgs=vol)
    mk2 = marks_of(text2)
    check("legs: the marks comparison is red when Python counts the plain fragment (0) against the tool's G' = 6 images' marks over "
          f"the same 256 lanes ({mk2 and mk2[1][1]}); its other leg, the wrong-guess count, is the plain fragment's 0 against the tool's "
          f"({mk and mk[3]})", rc2 == 0 and mk2 is not None and py_plain == 0 and mk2[1][1] > 0, f"{mk2} {py_plain}")
    # the lead's box script (hw/card_stress_fixtures/box_m3x2_fixtures.sh): its exit status fails on a doctored job, and is 0 on the real tool where the tool's MPFR is 4.2.0 or newer
    script = os.path.join(HERE, "card_stress_fixtures", "box_m3x2_fixtures.sh")
    bad_tool = os.path.join(work, "not-the-tool.sh")
    with open(bad_tool, "w", newline="\n") as fh:
        fh.write("#!/bin/sh\nexit 0\n")
    os.chmod(bad_tool, 0o755)
    p1 = subprocess.run(["bash", script, ROOT, bad_tool, os.path.join(work, "box-bad")], capture_output=True, text=True, timeout=600, env=dict(os.environ, PYTHON=sys.executable))
    check("legs: box_m3x2_fixtures.sh with a tool that is not routine-sweep (it exits 0 and prints nothing) exits 1 and names each log that lacks its line", p1.returncode == 1 and "the log lacks" in p1.stderr, f"rc {p1.returncode} {p1.stderr[-200:]}")
    if has_42(tool):
        p3 = subprocess.run(["bash", script, ROOT, tool.path, os.path.join(work, "box-good")], capture_output=True, text=True, timeout=600, env=dict(os.environ, PYTHON=sys.executable))
        rows = [ln.split("\t") for ln in p3.stdout.splitlines()]
        check("legs: ... and with the real tool (MPFR 4.2 or newer) exits 0, eight logs and their INDEX rows (name, exit status, command, seconds), the powr slice's exact line 5",
              p3.returncode == 0 and len(rows) == 8 and all(len(r) == 3 for r in rows) and "5 marked on an exact lane" in open(os.path.join(work, "box-good", "rs3-box-powr-y-exact-all.txt")).read(), f"rc {p3.returncode} {p3.stderr[-200:]}")
    else:
        skip("legs: box_m3x2_fixtures.sh with the real tool exits 0", f"needs MPFR 4.2.0, this build has {mpfr_version(tool)[3]}: powr is refused at run time here, and the script exits 1 for it by design (the lead runs it on the box)")
        p2 = subprocess.run(["bash", script, ROOT, tool.path, os.path.join(work, "box-bad2")], capture_output=True, text=True, timeout=600, env=dict(os.environ, PYTHON=sys.executable))
        check("legs: ... and with the real tool on an MPFR below 4.2 it exits 1 (powr refused, exit 3, and its log lacks the exact line): a doctored environment is red", p2.returncode == 1, f"rc {p2.returncode}")
    got, _ = tool_oracle(tool, "exp-f32", "rne", [0x3f800000, 0x7fa00001])
    check("legs: tool_oracle's reading of the tool is the transcend value for exp(1) and exp(sNaN)",
          got == {0x3f800000: (0x402df854, 0x10), 0x7fa00001: (0x7fc00000, 0x01)}, f"{got}")


# ---------------------------------------------------------------------------------------------------

def main() -> int:
    args = sys.argv[1:]

    def opt(name, default=None):
        return args[args.index(name) + 1] if name in args else default

    only = set(opt("--only").split(",")) if opt("--only") else None
    names = tuple(opt("--names", ",".join(NINE + ("pow", "powr"))).split(","))      # the nine, and (parcel M3X2) pow and powr, whose powr legs need MPFR 4.2 and are skipped by name below it
    bits = int(opt("--slice-bits", "16"))
    rate_lanes = int(opt("--rate-lanes", str(1 << 18)))
    base = opt("--baseline-tree")
    keep = "--keep" in args

    def want(g):
        return only is None or g in only

    t0 = time.time()
    if os.name != "posix" or not shutil.which("make") or not (shutil.which("cc") or shutil.which("gcc")):
        skip("routine-sweep", "needs POSIX with make and a C compiler, and MPFR and GMP")
    elif not have_mpmath():
        skip("routine-sweep", "needs python3 with mpmath and pytest (python/tests/mathlib_harness.py)")
    elif subprocess.run(["sh", "-c", "printf '#include <mpfr.h>\\n#include <gmp.h>\\n' | cc -E -x c - >/dev/null 2>&1"]).returncode != 0:
        skip("routine-sweep", "MPFR's or GMP's headers are not installed (libmpfr-dev, libgmp-dev)")
    else:
        work = tempfile.mkdtemp(prefix="routine-sweep-test-")
        try:
            tree = X.copy_tree(ROOT, os.path.join(work, "tree"))
            for exe in ("routine-sweep", "routine-sweep.exe", "positive-run", "positive-run.exe"):
                if os.path.isfile(os.path.join(tree, "host", exe)):
                    os.remove(os.path.join(tree, "host", exe))
            log, rc = build_tool(tree, "this tree", ("routine-sweep", "positive-run"))
            exe = os.path.join(tree, "host", "routine-sweep")
            if rc != 0 or not os.path.exists(exe):
                check("build: routine-sweep builds in a scratch copy of host/", False, log[-400:])
            else:
                imgs = os.path.join(work, "img")
                grc, o = gen(imgs)
                if grc != 0:
                    check("images: the generator writes the images", False, o[-400:])
                else:
                    tool = Sweep(exe, imgs)
                    manifest = open(os.path.join(imgs, "manifest.txt")).read()
                    for name, fn in (("build", lambda: group_build(tool, log, tree, work, imgs, manifest)),
                                     ("images", lambda: group_images(tool, tree, work, imgs, manifest)),
                                     ("oracle", lambda: group_oracle(tool)),
                                     ("agree", lambda: group_agree(tool, names)),
                                     ("marks", lambda: group_marks(tool, work)),
                                     ("whole", lambda: group_whole(tool, names, bits)),
                                     ("fast", lambda: group_fast(tool, names, bits)),
                                     ("refuse", lambda: group_refuse(tool, work, imgs)),
                                     ("sabotage", lambda: group_sabotage(tool, work, tuple(n for n in names if n not in ("pow", "powr")))),   # pow and powr have their own legs inside the group (--bound-shift 34 is the one-word routines' device)
                                     ("plants", lambda: group_plants(tool, tree, work, imgs)),
                                     ("rule", lambda: group_rule(tool, tree, work, imgs, base)),
                                     ("unchanged", lambda: group_unchanged(ROOT, base, work)),
                                     ("rate", lambda: group_rate(tool, names, rate_lanes)),
                                     ("lines", lambda: group_lines(tool, tree, work, imgs)),
                                     ("legs", lambda: group_legs(tool, imgs, work))):
                        if want(name) and (name != "rate" or only is not None):
                            n0, f0 = CHECKS, len(FAILS)
                            t1 = time.time()
                            fn()
                            print(f"{name}: {CHECKS - n0} checks, {len(FAILS) - f0} failed, {time.time() - t1:.0f} s")
        finally:
            if not keep:
                shutil.rmtree(work, ignore_errors=True)
            else:
                print(f"kept {work}")
    print(f"routine-sweep test: {CHECKS} checks, {len(FAILS)} failed, {len(SKIPS)} skipped, {time.time() - t0:.0f} s")
    for f in FAILS:
        print("  FAILED:", f[:300])
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
