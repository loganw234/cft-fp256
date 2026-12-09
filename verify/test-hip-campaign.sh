#!/bin/bash
# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
#
# verify/test-hip-campaign.sh - verify/hip_campaign.py's own test, with no GPU
# (round 3's G3D-2). Fake tools - hip-fmadiff, hip-progdiff, hip-corpus and
# hip-test, written here in Python with scripted last lines and exits - and a
# fake tree (its two corpus generators), git and ldd stand in for the real
# ones, so that each requirement of the harness is shown, on any host:
#   1  the recorded sums file: verify/run.sh's HIP_TIER_SUMS row for row, the
#      preflight's eight counts G3D-1's entry records, GPU-A's captured fuzz
#      sums, and the referee's files as fma_edge_corpus.py makes them
#   2  a resumed run skips exactly the chunks done, and a tool's exit 2 stops
#      the run (exit 2), not a red
#   3  a tool's exit 1 stops at once (exit 1): RED.json, the case, the lane
#      run alone; a later start refuses until RED.json is moved aside
#   4  a torn last line of chunks.jsonl is dropped by name, its chunk run again
#   5  a changed tool, 6 a changed commit: refused by name (exit 4)
#   7  a duplicate and a foreign chunk id: refused by name (exit 4)
#   8  a tool's exit 2 and exit 3: a run that could not be made, never a red
#   9  the interleave: every prefix of a run holds each arm in proportion
#  10  the window: no chunk starts that would end past --until (exit 3)
#  11  none of the eleven names the GPU stages unset reaches a tool (round 3's
#      G3G's CFT_HIP_PROG_CHUNK among them), the tier and
#      the device set as the stages set them
#  12  a preflight plant not red at its count, green, echoing another plant or
#      on another GPU refuses the start
#  13  a tool whose ldd names no GPU runtime refuses the start
#  14  a difference in the fuzz arm and in the referee arm keeps the case
#  15  the campaign's own plant (fixed-rmm, the plants' build) stops at chunk 0
#  16  a preflight control (no plant) that is not green refuses the start
#  17  chunk 0 not the recorded sums is a red of kind record (arms A and B),
#  18  and so is arm C's first 200 programs not GPU-A's
#  19  the window by an arm's p95 wall once one of its chunks is done
#  20  another plan, 21 another plant, 22 another device line on a state:
#      refused by name (with 5 and 6, every hold of the header)
#  23  hip-fmadiff naming another GPU than the probe's refuses the start
#  24  hip-progdiff's two handles not one generic and one fixed: exit 2
#  25  a red whose first lane does not differ alone says so in RED.json
#  26  arm C runs resident on one chunk in ten (chunk 0, not chunk 1)
#  27  hip-progdiff's device lines not the header's device: exit 2
#  28  a tool's exit 0 with no last line of its form: exit 2
#  29  a plan line not of the form (each field), an arm twice, no arm, an
#      --until not of the form: refused by name (exit 4)
#  30  a sums file with a line not understood or a row of a kind missing
#  31  a tool not there, a tree with no commit, a device probe failing, with
#      no line, not tier generic or not one GPU, hip-fmadiff's probe silent
#  32  in a chunk: hip-fmadiff on another GPU, a tool's line for another
#      chunk, hip-corpus's device lines missing or of another device or tier,
#      either generator with no result: exit 2, never a red
#  33  a fuzz case every handle refuses, and the referee exiting 1 with its
#      output as expected: each a red
#  34  arm D's chunk 0 not the recorded referee files: a red of kind record
#  35  a line of chunks.jsonl that does not parse: refused by name
#  36  the harness's own fault: exit 2, never a red
#  37  compare: a chunk run twice with different sums exits 1
#  38  hip-fmadiff naming the probe's GPU on another bus (two cards alike), or
#      a line without a bus or not of the form, 39 another GPU on the
#      probe's bus: the start refused (each term of the device test)
#  40  chunk 0 at another seed or size, or a format with no fuzz or edge row
#      in the sums file: not held to the record (exit 0)
#  41  --arms and --formats: only the arms selected run
#  42  the device probe names its tier, generic (round 3's G3E: the fake
#      hip-test, as the library since then, opens unset as fixed), and the
#      header's device line says generic; a probe that names no tier is
#      refused (mutant PROBE-GENERIC)
# and, since send-back 3, scenarios more in cases 2 (a resume of a whole
# file says nothing torn), 14 (a referee case's flags alone), 16 (a control
# with no line), 25 (a lane alone that exits 1 with no line), 28 (a tool's
# exit 1 with no line is a red), 29 (a line with two faults is named by its
# first) and 30 (rows of five fields, an unknown row of six). Every operand
# of every and/or of the harness was run as a one-term mutant; each turns a
# case red or is named below.
# With --mutants each check is run again against a copy of the harness with
# one marked line (# CAMPAIGN-<name>) deleted, and must then FAIL, by name.
# What it cannot show: the real tools' behaviour on a GPU (the sample, the
# plant run and the resume on both GPUs are that), and these sites of the
# harness, each unmarked for its reason:
#  - each single term of the chunk's red (RED-STOP, the whole line marked):
#    hip-fmadiff says RED and exits 1 from one count (hip_fmadiff.cpp :374,
#    :377), hip-progdiff from one sum (hip_progdiff.c :615, :628), and both sum
#    the first chunk's outputs they compare lane by lane, so the exit, the
#    word, the count and the two sums move together; an exit 0 with no line
#    is case 28's; the preflight control's terms (PREFLIGHT-CONTROL) likewise
#  - a time out within EXIT2 (rc None also fails rc 0 and rc 1), and a
#    generator's exit 1 there (it leaves no result, case 32's)
#  - the environment guard behind UNSET (it fires only if that filter is lost)
#  - the corpus reader's "not a CFTSEQA1 case": reached only after hip-corpus
#    has run every handle on the corpus, which refuses such a case first
#  - the referee's output against its .expect (hip-corpus holds every result
#    and flag to the corpus's expected values and exits 1, hip_corpus.c :38 to
#    :41, :388 to :390; the line is marked, EDGE-DIFF, and case 33 its exit)
#  - the fsync of each chunk's line (a power loss alone shows it)
#  - an interrupt's exit 3 (a Windows process cannot catch SIGTERM; the resume
#    on both GPUs showed SIGTERM and SIGKILL)
#  - argparse's own refusals of a missing or unknown argument (exit 2)
#  - the preflight plants' exit 1 and the lane alone's exit and count (one
#    count drives the tool's exit and its count)
#  - the environment guard's own terms (behind UNSET, as the guard is)
#  - chunk 0's row lookup (SUMS-ROWS holds 16 distinct keys of each kind)
#  - an empty chunks.jsonl called torn (the harness never leaves one), and
#    keep_c's index past the cases (it comes from zipping the case lines)
#  - no plant as False rather than None (read alike everywhere)
#  - and, not checks: make_plan's presets, which processes take the lock,
#    status's torn-line note, the header's "not given", the note every
#    hundredth chunk, SHA256SUMS, and the end's summary and hours.
# Run by hand and recorded; no stage runs it.
#   bash verify/test-hip-campaign.sh [--python PY] [--mutants]
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=python3; MUT=0
while [ $# -gt 0 ]; do
  case $1 in --python) PY=$2; shift 2;; --mutants) MUT=1; shift;; *) echo "usage: $0 [--python PY] [--mutants]"; exit 2;; esac
done
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
w() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }
TW=$(w "$T")
mkdir -p "$T/fake" "$T/tools" "$T/ptools" "$T/bin" "$T/tree/docs/studies/gpu-a" "$T/tree/host/tests"

# ---- the fakes
cat > "$T/fake/fake.py" <<'EOF'
import hashlib, json, os, re, struct, sys
from pathlib import Path
T = Path(__file__).resolve().parent.parent
NAMES = ("CFT_DIVSQRT_FULL", "CFT_DIVSQRT_SEQ", "CFT_HIP_PLANT", "CFT_HIP_CHUNK", "CFT_HIP_PAGE",
         "CFT_HIP_UPLOAD", "CFT_HIP_PROG_CHUNK", "CFT_HIP_TIER", "CFT_TRANSCEND_MINPREC", "XCL_EMULATION_MODE",
         "CFT_SEGRUN_PLANT", "CUDA_VISIBLE_DEVICES", "CUDA_DEVICE_ORDER", "HIP_VISIBLE_DEVICES",
         "CFT_HIP_INFO")
DEV = ("NVIDIA GeForce RTX 5060 Ti (sm_120, 36 multiprocessors, bus 0000:05:00.0, 16283 MiB), HIP "
       "platform nvidia, runtime 12090, driver 13040; of 1 visible, CUDA_VISIBLE_DEVICES=1")
FXDEV = "NVIDIA GeForce RTX 5060 Ti (sm_120, bus 0000:05:00.0)"
TRUE = {"fixed-rmm": 47369, "fixed-flag": 437283, "fixed-steer": 1360549, "fixed-mulsign": 16161,
        "fixed128-rmm": 46670, "fixed128-flag": 433577, "fixed128-steer": 1361603,
        "fixed128-mulsign": 16161}
def ctl():
    p = T / "control.json"
    return json.loads(p.read_text()) if p.exists() else {}
def h(*a):
    return hashlib.sha256(repr(a).encode()).hexdigest()
def info(tier, dev=None):
    return (f"cft hip: hip:0 = {dev or ctl().get('dev', DEV)}; this libcft: HIP_ARCH 120, stage 64 "
            f"MiB; tier {tier}, fixed kernels 134/59 registers")
def log(tool, plants, argv):
    env = {k: os.environ[k] for k in NAMES if k in os.environ}
    with open(T / "calls.jsonl", "a") as f:
        f.write(json.dumps({"tool": tool, "plants": plants, "argv": argv, "env": env}) + "\n")
def rows():
    r = {}
    for l in (T / "sums.txt").read_text(encoding="utf-8").splitlines():
        f = l.split("#", 1)[0].split()
        if f and f[0] in ("fmadiff", "progdiff"):
            r[(f[0], f[1], f[2], f[3])] = (f[4], f[5])
    return r
def diffopts(argv):
    o = {"op": "fma", "stream": "study", "format": "fp256", "base": "0"}
    pos, i = [], 1
    while i < len(argv):
        if argv[i].startswith("--"):
            o[argv[i][2:]] = argv[i + 1]; i += 2
        else:
            pos.append(argv[i]); i += 1
    return int(pos[0]), int(pos[1]), o
def lanes(tool, n, seed, o, plants):
    c, plant = ctl(), os.environ.get("CFT_HIP_PLANT")
    if plant and not plants:
        print(f"{tool}: CFT_HIP_PLANT=\"{plant}\" is set, and this {tool} is a default build, which "
              "has no plants"); sys.exit(2)
    key = f"{o['format']}-{o['op']}-{o['stream']}-{o['base']}"
    rc = c.get("exit", {}).get(key, 0)
    if rc in (2, 3):
        print(f"{tool}: a scripted exit {rc}"); sys.exit(rc)
    if key in c.get("silent", []):
        sys.exit(0)
    if key in c.get("silent1", []):
        sys.exit(1)
    base = int(o["base"])
    differ = 0
    if plant:
        differ = c.get("plant_counts", {}).get(plant, TRUE.get(plant, 99))
    elif rc == 1:
        differ = 7
    elif n == 1 and base in c.get("red_lanes", []):
        differ = 1
    kind = "fmadiff" if tool == "hip-fmadiff" else "progdiff"
    rec = rows().get((kind, o["format"], o["stream"], o["op"]))
    if base == 0 and rec and seed == (20261110 if kind == "fmadiff" else 1):
        sin, sout = rec
    else:
        sin, sout = h(kind, o, seed, "in"), h(kind, o, seed, "out")
    sfix = sout if not differ else h("bad", sout)
    for l in ([base + 5, base + 9, base + 11] if differ and n > 1 else [base] if differ else []):
        print(f"  DIFF lane {l} rnd 0: a 00 b 01 c 02\n     generic d 03 flags 0x00\n"
              f"       fixed d 04 flags 0x00")
    return differ, sin, sout, sfix
def fmadiff(argv, plants):
    n, seed, o = diffopts(argv)
    differ, sin, sout, sfix = lanes("hip-fmadiff", n, seed, o, plants)
    key = f"{o['format']}-{o['op']}-{o['stream']}-{o['base']}"
    seed += key in ctl().get("seed_off", [])
    fx = ctl().get("fxdev_at", {}).get(o["base"], ctl().get("fxdev", FXDEV))
    fx = ctl().get("fxdev_plants", fx) if plants and os.environ.get("CFT_HIP_PLANT") else fx
    op = "" if o["op"] == "fma" else f" --op {o['op']} (steered)"
    echo = ctl().get("plant_echo", os.environ.get("CFT_HIP_PLANT", "none"))
    pl = f"PLANTS COMPILED IN, CFT_HIP_PLANT={echo}" if plants else "none compiled in"
    print(f"diff --format {o['format']}{op} --stream {o['stream']}: {n} cases from lane {o['base']}, "
          f"seed {seed}, on {fx}: generic and fixed differ on {differ}; first "
          f"chunk ({min(n, 2097152)} cases) sha256 inputs {sin}, generic {sout}, fixed {sfix}; kernel "
          f"ms: generator 1.0, generic 2.0 (5e+08 a second), fixed 1.0 (1e+09 a second); wall 0.1 s; "
          f"plants {pl}: {'RED' if differ else 'GREEN'}")
    sys.exit(1 if differ else 0)
def progdiff(argv, plants):
    n, seed, o = diffopts(argv)
    if os.environ.get("CFT_HIP_INFO") == "1":
        for tier in ctl().get("tiers", ["generic", "fixed"]):
            print(info(tier, ctl().get("pdev")))
    differ, sin, sout, sfix = lanes("hip-progdiff", n, seed, o, plants)
    print(f"progdiff --format {o['format']} --op {o['op']} --stream {o['stream']}: {n} cases from "
          f"lane {o['base']}, seed {seed}, on hip:0 (the device: CFT_HIP_INFO's line): generic and "
          f"fixed differ on {differ} lanes (one, chain; staged, resident) and 0 run words; the "
          f"software handle 0; first chunk ({min(n, 524288)} cases) sha256 inputs {sin}, generic "
          f"{sout}, fixed {sfix}; ms: generator 1.0, generic 1.0, fixed 1.0; wall 0.1 s; route (a "
          f"default build: not read) 0 runs read, 0 not the kernel wanted; plants none set: "
          f"{'RED' if differ else 'GREEN'}")
    sys.exit(1 if differ else 0)
def hiptest(argv, plants):
    pr = ctl().get("probe", {})
    if os.environ.get("CFT_HIP_INFO") == "1" and not pr.get("noinfo"):
        print(info(pr.get("tier", os.environ.get("CFT_HIP_TIER") or "fixed")))   # unset: fixed, since G3E
    print("open: ok")
    sys.exit(pr.get("rc", 0))
def corpus(argv, plants):
    art, cp, op = argv[0], Path(argv[1]), Path(argv[2])
    per, res = "--per-case" in argv, "--resident" in argv
    tier = os.environ.get("CFT_HIP_TIER")
    label = "sw" if art == "sw" else f"{tier}{'-res' if res else ''}"
    ci = ctl().get("cinfo")
    if art != "sw" and os.environ.get("CFT_HIP_INFO") == "1" and ci != "none":
        print(info("generic" if ci == "tier" and tier == "fixed" else tier or "generic",
                   "AMD Radeon RX 7600 (gfx1102, 16 multiprocessors, bus 0000:03:00.0, 8176 MiB)"
                   if ci == "dev" else None))
    raw, c = cp.read_bytes(), ctl().get("corrupt", {})
    bad = c.get("case") if c.get("label") == label else None
    ref = ctl().get("refuse_all")
    if raw[:8] == b"CFTSEQA1":
        p, out, i = 0, b"", 0
        while p < len(raw):
            fmt, n, ib, bb, pres, _a, _b, nsi, nso, nl = struct.unpack_from("<10I", raw, p + 8)
            esz = (4, 8, 16, 32)[fmt]
            q = p + 48 + nl + ib + bb + n * esz * (1 + bool(pres & 1) + bool(pres & 2))
            q += ((n + 7) // 8 if pres & 4 else 0) + (n * nsi * esz if pres & 16 else 0)
            word = hashlib.sha256(raw[p:q]).digest()[:4]
            one = struct.pack("<10I", 1, 0, 0, 0, 0, 0, 0, 0, 0, i == bad) + word * n \
                + (bytes(n) if pres & 8 else b"") + bytes(n * nso * esz)
            if i == ref:
                one = b""
                if per:
                    print(f"case {i} {raw[p + 48:p + 48 + nl].decode()}: refused, no output")
            elif per:
                print(f"case {i} {raw[p + 48:p + 48 + nl].decode()}: sha256 "
                      f"{hashlib.sha256(one).hexdigest()}")
            out += one; p = q; i += 1
        op.write_bytes(out)
        print(f"programs: {i} cases, {i} lanes, {int(ref is not None)} refused by libcft, 0.0 s")
        if ref is not None:
            sys.exit(1)
    else:
        fmt, esz, n = struct.unpack_from("<IIQ", raw, 8)
        tail = bytearray(raw[24 + 3 * n * esz + n:])
        if bad is not None:
            tail[n * esz + bad if c.get("flag") else bad * esz] ^= 1
        op.write_bytes(bytes(tail))
        print(f"elementwise fp: {n} cases; pass 1 (a case a call) 0.0 s, pass 2 (five calls) 0.0 s "
              f"and agreed with pass 1; against the corpus's expected values "
              f"{1 if bad is not None else 0} results and 0 flags differ")
    print(f"{cp} on {art}{' --resident' if res else ''}: sha256 "
          f"{hashlib.sha256(op.read_bytes()).hexdigest()}")
    sys.exit(1 if (bad is not None or ctl().get("edge_rc")) and raw[:8] != b"CFTSEQA1" else 0)
def main(tool, plants):
    argv = sys.argv[1:]
    log(tool, plants, argv)
    {"hip-fmadiff": fmadiff, "hip-progdiff": progdiff, "hip-test": hiptest,
     "hip-corpus": corpus}[tool](argv, plants)
EOF
for d in tools ptools; do
  for t in hip-fmadiff hip-progdiff hip-corpus hip-test; do
    printf '#!/usr/bin/env python3\nimport sys\nsys.path.insert(0, %s)\nimport fake\nfake.main("%s", %s)\n' \
      "\"$TW/fake\"" "$t" "$([ $d = ptools ] && echo True || echo False)" > "$T/$d/$t"
    chmod +x "$T/$d/$t"
  done
done
cat > "$T/bin/git" <<EOF
#!/usr/bin/env python3
import sys
if "rev-parse" in sys.argv: print(open("$TW/commit.txt").read().strip())
EOF
cat > "$T/bin/ldd" <<EOF
#!/usr/bin/env python3
import os, sys
bad = open("$TW/noruntime.txt").read().split() if os.path.exists("$TW/noruntime.txt") else []
if os.path.basename(sys.argv[1]) not in bad:
    print("\tlibcudart.so.12 => /usr/local/cuda/lib64/libcudart.so.12 (0x00007f0000000000)")
EOF
chmod +x "$T/bin/git" "$T/bin/ldd"
cat > "$T/tree/docs/studies/gpu-a/gen_programs.py" <<'EOF'
import json, os, struct, sys
from pathlib import Path
FORMATS = {"fp256": "fp256", "fp128": "fp128"}
def fuzz_cases(fmt, seed, trials):
    c = Path(__file__).resolve().parents[4] / "control.json"
    if c.exists() and json.loads(c.read_text()).get("gen_silent"):
        sys.stdout = open(os.devnull, "w")      # the harness's fuzzgen then prints nothing
    out, esz = [], 32 if fmt == "fp256" else 16
    for t in range(trials):
        n, name = 1 + (seed * 7 + t) % 5, f"{fmt} fuzz {t}".encode()
        image = bytes([seed % 256, t % 256]) * 8
        out.append(b"CFTSEQA1" + struct.pack("<10I", 3 if fmt == "fp256" else 2, n, len(image), 0, 8,
                                             0, 0, 0, 0, len(name)) + name + image + bytes(n * esz))
    return out, 0, {}
EOF
cat > "$T/tree/host/tests/fma_edge_corpus.py" <<'EOF'
import argparse, hashlib, json, struct
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--format"); ap.add_argument("--count", type=int)
ap.add_argument("--seed", type=int); ap.add_argument("--jobs")
a = ap.parse_args()
esz, n = (32 if a.format == "fp256" else 16), a.count
body = hashlib.sha256(str(a.seed).encode()).digest() * (n * esz * 4 // 32 + 1)
tail = body[:n * esz + n]
data = b"CFTGPUA1" + struct.pack("<IIQ", 3 if esz == 32 else 2, esz, n) + body[:3 * n * esz] + \
    bytes(i % 5 for i in range(n)) + tail
Path(a.out).mkdir(parents=True, exist_ok=True)
(Path(a.out) / f"edge-{a.format}.bin").write_bytes(data)
(Path(a.out) / f"edge-{a.format}.expect").write_text(hashlib.sha256(tail).hexdigest() + "\n")
c = Path(__file__).resolve().parents[3] / "control.json"
if not (c.exists() and json.loads(c.read_text()).get("edge_silent")):
    print(f"fma_edge_corpus: {n} cases (seed {a.seed}) in 0.0 s wall; edge-{a.format}.bin sha256 "
          f"{hashlib.sha256(data).hexdigest()}; expect {hashlib.sha256(tail).hexdigest()}")
EOF
echo 4b3e41c115f0b7a4ef3f478622f732a3852030af > "$T/commit.txt"
# the test's sums: the real file, its fuzz and edge rows the fakes' own
"$PY" -B - "$TW" "$(w "$ROOT")" <<'EOF'
import hashlib, sys
from pathlib import Path
T, R = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(T / "tree/docs/studies/gpu-a"))
import gen_programs as gp
out = []
for l in (R / "verify/hip_campaign_sums.txt").read_text(encoding="utf-8").splitlines():
    f = l.split()
    if f and f[0] == "fuzz":
        cs = gp.fuzz_cases(f[1], 17, 200)[0]
        blob = b"".join(cs)
        l = f"fuzz {f[1]} - - {hashlib.sha256(blob).hexdigest()} PENDING"
    out.append(l)
(T / "sums.txt").write_text("\n".join(out) + "\n")
EOF

# the fuzz rows' outputs and the edge rows: what the fakes make of chunk 0
SUMS_FIX() {
  "$PY" -B - "$TW" <<'EOF'
import hashlib, subprocess, sys
from pathlib import Path
T = Path(sys.argv[1])
sys.path.insert(0, str(T / "tree/docs/studies/gpu-a"))
import gen_programs as gp
lines = (T / "sums.txt").read_text(encoding="utf-8").splitlines()
for i, l in enumerate(lines):
    f = l.split()
    if f and f[0] == "fuzz":
        blob = b"".join(gp.fuzz_cases(f[1], 17, 200)[0])
        (T / "f200.bin").write_bytes(blob)
        subprocess.run([sys.executable, str(T / "tools/hip-corpus"), "sw", str(T / "f200.bin"),
                        str(T / "f200.out")], stdout=subprocess.DEVNULL)
        lines[i] = f"fuzz {f[1]} - - {f[4]} {hashlib.sha256((T / 'f200.out').read_bytes()).hexdigest()}"
    if f and f[0] == "edge":
        r = subprocess.run([sys.executable, str(T / "tree/host/tests/fma_edge_corpus.py"),
                            str(T / "e0"), "--format", f[1], "--count", "131250", "--seed",
                            "20261120", "--jobs", "2"], stdout=subprocess.PIPE).stdout.decode()
        b = r.split("bin sha256 ")[1].split(";")[0]
        e = r.split("expect ")[1].strip()
        lines[i] = f"edge {f[1]} - - {b} {e}"
(T / "sums.txt").write_text("\n".join(lines) + "\n")
EOF
}
SUMS_FIX
rm -f "$T/calls.jsonl"

# ---- the plans
cat > "$T/plan1.txt" <<'EOF'
A-fp256-fma-study A fp256 fma study 20261110 1073741824 3 22
A-fp128-add-edge A fp128 add edge 20261110 1073741824 2 11
B-fp256-sub-study B fp256 sub study 1 8388608 1 20
C-fp256 C fp256 - - 17 300 2 60
D-fp128 D fp128 - - 20261120 131250 2 15
EOF
cat > "$T/plan2.txt" <<'EOF'
A-seven A fp256 fma study 20261110 1073741824 7 22
A-three A fp256 sub study 20261110 1073741824 3 22
A-one A fp128 mul edge 20261110 1073741824 1 11
EOF
cat > "$T/plan3.txt" <<'EOF'
A-long A fp256 fma study 20261110 1073741824 3 7200
EOF
cat > "$T/plan4.txt" <<'EOF'
A-fp256-fma-study A fp256 fma study 20261110 1073741824 4 22
EOF

# ---- running the harness
SCRIPT="$(w "$ROOT")/verify/hip_campaign.py"
camp() {   # <state> <plan> [args...]: the exit code; the output in $T/run.txt
  local st=$1 pl=$2; shift 2
  "$PY" -B "$SCRIPT" run "$TW/$st" --plan "$TW/$pl" --tree "$TW/tree" --tools "$TW/tools" \
    --plant-tools "$TW/ptools" --sums "$TW/sums.txt" --vendor nvidia --device 1 \
    --git "$TW/bin/git" --ldd "$TW/bin/ldd" --python "$PY" "$@" > "$T/run.txt" 2>&1
}
ctl() { printf '%s\n' "$1" > "$T/control.json"; }
greens() { sed -n 's/^hip-campaign: .* \([A-Za-z0-9-]*:[0-9]*\) green, .*/\1/p' "$T/run.txt" | sort; }
ids() { "$PY" -B -c "import json,sys; [print(json.loads(l)['id']) for l in open(sys.argv[1])]" "$T/$1/chunks.jsonl" | tr -d '\r' | sort; }
planids() { awk '!/^#/ && NF == 9 { n = split($8, k, ","); if (n > 1) { for (i = 1; i <= n; i++) print $1 ":" k[i] } else for (i = 0; i < $8; i++) print $1 ":" i }' "$T/$1" | sort; }
why=""
fail() { why="$*"; return 1; }
has() { grep -qF -- "$1" "$T/run.txt" || fail "the output does not say \"$1\": $(tail -n 2 "$T/run.txt" | tr '\n' ' ' | cut -c1-300)"; }
reset() { rm -rf "$T/$1" "$T/control.json" "$T/calls.jsonl" "$T/noruntime.txt"; }
later() { "$PY" -c "import time; print(time.strftime('%Y-%m-%d %H:%M', time.localtime(time.time() + $1 * 3600)))" | tr -d '\r'; }
sumsx() {   # <out> <row's first words>: the test's sums with that row's first sum one digit off
  "$PY" -B - "$TW/sums.txt" "$TW/$1" "$2" <<'EOF'
import sys
src, out, pre = sys.argv[1:4]
lines = open(src, encoding="utf-8").read().splitlines()
row = next((i for i, l in enumerate(lines) if l.startswith(pre)), None)
if row is None:
    sys.exit("no row " + pre)
f = lines[row].split()
f[4] = f[4][:-1] + ("0" if f[4][-1] != "0" else "1")
lines[row] = " ".join(f)
open(out, "w", encoding="utf-8", newline=chr(10)).write(chr(10).join(lines) + chr(10))
EOF
}

c1() {   # the recorded sums file, held to its sources
  "$PY" -B - "$(w "$ROOT")" "${SUMSFILE:-$(w "$ROOT")/verify/hip_campaign_sums.txt}" "${RUNSH:-$(w "$ROOT")/verify/run.sh}" > "$T/run.txt" 2>&1 <<'EOF' || fail "$(tail -n 3 "$T/run.txt" | tr '\n' ' ')"
import hashlib, re, subprocess, sys, tempfile
from pathlib import Path
R, S, RUN = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = [l.split() for l in S.read_text(encoding="utf-8").splitlines() if l.split() and not l.startswith("#")]
want = [l.split() for l in re.search(r'^HIP_TIER_SUMS="\n(.*?)^"$', RUN.read_text(encoding="utf-8"), re.M | re.S)
        .group(1).splitlines() if l.strip()]
got = [r for r in rows if r[0] in ("fmadiff", "progdiff")]
bad = []
if got != want:
    bad.append(f"its 32 rows are not run.sh's HIP_TIER_SUMS: {[r[:4] for r, x in zip(got, want) if r != x][:3]} "
               f"({len(got)} rows against {len(want)})")
val = re.sub(r"\s+", " ", (R / "docs/VALIDATION.md").read_text(encoding="utf-8"))
m = re.search(r"hip-fmadiff's own eight at 2\^21.*?fixed-rmm ([\d,]+) lanes, -flag ([\d,]+), -steer \(`--op "
              r"sub`\) ([\d,]+), -mulsign \(`--op mul`\) ([\d,]+), fixed128-rmm ([\d,]+), -flag ([\d,]+), "
              r"-steer ([\d,]+), -mulsign ([\d,]+)", val, re.S)
counts = [int(x.replace(",", "")) for x in m.groups()] if m else []
if [int(r[5]) for r in rows if r[0] == "plant"] != counts:
    bad.append(f"its plant rows are not G3D-1's eight counts {counts}")
cap = dict(reversed(l.split()) for l in (R / "docs/studies/gpu-a/captured/programs.sha256").read_text(encoding="utf-8").splitlines() if l.strip())
for r in rows:
    if r[0] == "fuzz" and (r[4], r[5]) != (cap[f"fuzz-{r[1]}.bin"], cap[f"ref-fuzz-{r[1]}.out"]):
        bad.append(f"its fuzz {r[1]} row is not GPU-A's captured fuzz-{r[1]}.bin and ref-fuzz-{r[1]}.out")
    if r[0] == "edge":
        d = tempfile.mkdtemp()
        o = subprocess.run([sys.executable, "-B", str(R / "host/tests/fma_edge_corpus.py"), d, "--format",
                            r[1], "--count", "131250", "--jobs", "2"], stdout=subprocess.PIPE).stdout.decode()
        mm = re.search(r"sha256 ([0-9a-f]{64}); expect ([0-9a-f]{64})", o)
        if not mm or (mm.group(1), mm.group(2)) != (r[4], r[5]):
            bad.append(f"its edge {r[1]} row is not what fma_edge_corpus.py makes: {mm and mm.groups()}")
print("; ".join(bad) if bad else f"32 rows = HIP_TIER_SUMS, the 8 counts = G3D-1's, fuzz = GPU-A's, edge = the generator's")
sys.exit(1 if bad else 0)
EOF
}
c2() {   # resume: exactly the chunks not done run again; a tool's exit 2 stops at exit 2, no red
  reset s2
  ctl '{"exit": {"fp256-fma-study-1073741824": 2}}'
  camp s2 plan1.txt; local rc=$?
  [ $rc = 2 ] || { fail "the scripted exit 2 gave exit $rc"; return; }
  [ ! -e "$T/s2/RED.json" ] || { fail "exit 2 wrote RED.json"; return; }
  greens > "$T/g1"; [ -s "$T/g1" ] || { fail "nothing ran before the exit 2"; return; }
  rm -f "$T/control.json"
  camp s2 plan1.txt; rc=$?
  [ $rc = 0 ] || { fail "the resumed run exited $rc: $(tail -n 1 "$T/run.txt")"; return; }
  greens > "$T/g2"
  ! grep -q "last line is torn" "$T/run.txt" || { fail "a resume of a whole chunks.jsonl called its last line torn"; return; }
  planids plan1.txt | comm -23 - "$T/g1" > "$T/want2"
  cmp -s "$T/g2" "$T/want2" || { fail "the resumed run ran $(wc -l < "$T/g2") chunks, not the $(wc -l < "$T/want2") left ($(comm -12 "$T/g1" "$T/g2" | head -n 2 | tr '\n' ' ')ran again)"; return; }
  ids s2 > "$T/i2"; planids plan1.txt | cmp -s - "$T/i2" || fail "chunks.jsonl is not the plan's ids once each"
}
c3() {   # a red: stops at once, keeps the case, runs the lane alone; later starts refuse until moved
  reset s3
  ctl '{"exit": {"fp128-add-edge-1073741824": 1}, "red_lanes": [1073741829]}'
  camp s3 plan1.txt; local rc=$?
  [ $rc = 1 ] || { fail "the scripted exit 1 gave exit $rc"; return; }
  [ -e "$T/s3/RED.json" ] || { fail "no RED.json"; return; }
  grep -q '"reproduces": true' "$T/s3/RED.json" || { fail "RED.json does not say the lane alone reproduces"; return; }
  grep -q '"device": "NVIDIA' "$T/s3/RED.json" || { fail "RED.json names no device"; return; }
  grep -q '^  DIFF lane 1073741829' "$T/s3/case-A-fp128-add-edge-1.txt" 2>/dev/null || { fail "no case file with the DIFF lines"; return; }
  ! ids s3 | grep -qx 'A-fp128-add-edge:1' || { fail "the red chunk was recorded as done"; return; }
  [ "$(greens | wc -l)" = "$(ids s3 | wc -l)" ] || { fail "a chunk ran after the red"; return; }
  rm -f "$T/control.json"
  camp s3 plan1.txt; rc=$?
  [ $rc = 4 ] || { fail "a start after the red exited $rc, not 4"; return; }
  has "RED.json is there" || return
  mv "$T/s3/RED.json" "$T/s3/RED.moved"
  camp s3 plan1.txt; rc=$?
  [ $rc = 0 ] || fail "with RED.json moved aside the run exited $rc"
}
c4() {   # a torn last line: dropped by name, its chunk run again
  reset s4; camp s4 plan1.txt || { fail "the first run exited $?"; return; }
  local last; last=$(tail -n 1 "$T/s4/chunks.jsonl" | sed 's/.*"id": "\([^"]*\)".*/\1/')
  "$PY" -B -c "import sys; p=sys.argv[1]; b=open(p,'rb').read(); open(p,'wb').write(b[:-12])" "$T/s4/chunks.jsonl"
  camp s4 plan1.txt; local rc=$?
  [ $rc = 0 ] || { fail "the start after the tear exited $rc: $(tail -n 1 "$T/run.txt")"; return; }
  has "last line is torn" || return
  [ "$(greens)" = "$last" ] || { fail "the start after the tear ran [$(greens | tr '\n' ' ')], not the torn chunk $last"; return; }
  ids s4 > "$T/i4"; planids plan1.txt | cmp -s - "$T/i4" || fail "chunks.jsonl is not the plan's ids once each after the tear"
}
c5() {   # a changed tool is refused by name
  reset s5; camp s5 plan1.txt || { fail "the first run exited $?"; return; }
  cp "$T/tools/hip-progdiff" "$T/hp.bak"; echo "# changed" >> "$T/tools/hip-progdiff"
  camp s5 plan1.txt; local rc=$?; mv "$T/hp.bak" "$T/tools/hip-progdiff"
  [ $rc = 4 ] || { fail "a changed hip-progdiff gave exit $rc"; return; }
  has "the tool hip-progdiff is"
}
c6() {   # a changed commit is refused by name
  reset s6; camp s6 plan1.txt || { fail "the first run exited $?"; return; }
  echo 1111111111111111111111111111111111111111 > "$T/commit.txt"
  camp s6 plan1.txt; local rc=$?
  echo 4b3e41c115f0b7a4ef3f478622f732a3852030af > "$T/commit.txt"
  [ $rc = 4 ] || { fail "a changed commit gave exit $rc"; return; }
  has "the tree is at 1111111111"
}
c7() {   # a duplicate id, then a foreign one: refused by name
  reset s7; camp s7 plan1.txt || { fail "the first run exited $?"; return; }
  cp "$T/s7/chunks.jsonl" "$T/c7.bak"
  head -n 1 "$T/c7.bak" >> "$T/s7/chunks.jsonl"
  camp s7 plan1.txt; local rc=$?
  [ $rc = 4 ] || { fail "a duplicate id gave exit $rc"; return; }
  has "twice" || return
  cp "$T/c7.bak" "$T/s7/chunks.jsonl"
  head -n 1 "$T/c7.bak" | sed 's/"id": "[^"]*"/"id": "Z-foreign:0"/' >> "$T/s7/chunks.jsonl"
  camp s7 plan1.txt; rc=$?
  [ $rc = 4 ] || { fail "a foreign id gave exit $rc"; return; }
  has "which is not in the plan"
}
c8() {   # a tool's exit 2 and exit 3: could not run (exit 2), never a red
  local x rc
  for x in 2 3; do
    reset s8
    ctl "{\"exit\": {\"fp256-fma-study-2147483648\": $x}}"
    camp s8 plan1.txt; rc=$?
    [ $rc = 2 ] || { fail "a tool's exit $x gave exit $rc"; return; }
    [ ! -e "$T/s8/RED.json" ] || { fail "a tool's exit $x wrote RED.json"; return; }
    has "not a red" || return
  done
}
c9() {   # the interleave: every prefix holds each arm in proportion (within 2 chunks)
  reset s9; camp s9 plan2.txt || { fail "the run exited $?"; return; }
  "$PY" -B -c "
import json, sys
seq = [json.loads(l)['arm'] for l in open(sys.argv[1])]
n = {a: seq.count(a) for a in set(seq)}; N = len(seq); c = dict.fromkeys(n, 0); worst = 0
for L, a in enumerate(seq, 1):
    c[a] += 1
    worst = max([worst] + [abs(c[x] - L * n[x] / N) for x in n])
print(f'order {seq}, worst {worst:.2f}'); sys.exit(0 if worst < 2 else 1)" "$T/s9/chunks.jsonl" > "$T/order.txt" \
    || fail "an arm out of proportion: $(cat "$T/order.txt")"
}
c10() {  # the window: no chunk starts that would end past --until
  reset s10
  local u rc
  u=$("$PY" -c "import time; print(time.strftime('%Y-%m-%d %H:%M', time.localtime(time.time() + 3600)))")
  camp s10 plan3.txt --until "$u"; rc=$?
  [ $rc = 3 ] || { fail "a chunk estimated at 2 h against a window of 1 h: exit $rc"; return; }
  [ ! -s "$T/s10/chunks.jsonl" ] || { fail "a chunk ran past the window"; return; }
  [ ! -e "$T/s10/RED.json" ] || { fail "the window's exit 3 wrote RED.json"; return; }
  has "would end past it" || return
  u=$("$PY" -c "import time; print(time.strftime('%Y-%m-%d %H:%M', time.localtime(time.time() + 3 * 3600)))")
  camp s10 plan3.txt --until "$u"; rc=$?
  [ $rc = 0 ] || fail "a window of 3 h: exit $rc"
}
c11() {  # the eleven names never reach a tool; the tier and the device as the stages set them
  reset s11
  local x="EXPORTED"   # every exported value a sentinel no run sets itself
  CFT_DIVSQRT_FULL=$x CFT_DIVSQRT_SEQ=$x CFT_HIP_PLANT=$x CFT_HIP_CHUNK=$x CFT_HIP_PAGE=$x CFT_HIP_UPLOAD=$x \
  CFT_HIP_PROG_CHUNK=$x CFT_HIP_TIER=$x CFT_TRANSCEND_MINPREC=$x XCL_EMULATION_MODE=$x CFT_SEGRUN_PLANT=$x \
  HIP_VISIBLE_DEVICES=$x CUDA_VISIBLE_DEVICES=$x CFT_HIP_INFO=$x camp s11 plan1.txt; local rc=$?
  [ $rc = 0 ] || { fail "with the eleven exported the run exited $rc: $(tail -n 1 "$T/run.txt")"; return; }
  "$PY" -B -c "
import json, sys
bad, n = [], 0
for l in open(sys.argv[1]):
    r = json.loads(l); e, a = r['env'], r['argv']; n += 1
    ok = {'CUDA_VISIBLE_DEVICES': {'1'}, 'CUDA_DEVICE_ORDER': {'PCI_BUS_ID'}}
    if r['tool'] == 'hip-corpus' and a[0] != 'sw': ok.update(CFT_HIP_TIER={'generic', 'fixed'}, CFT_HIP_INFO={'1'})
    if r['tool'] in ('hip-test', 'hip-progdiff'): ok['CFT_HIP_INFO'] = {'1'}
    if r['tool'] == 'hip-test': ok['CFT_HIP_TIER'] = {'generic'}
    if r['plants'] and r['tool'] == 'hip-fmadiff': ok['CFT_HIP_PLANT'] = {'fixed-rmm', 'fixed-flag', 'fixed-steer', 'fixed-mulsign', 'fixed128-rmm', 'fixed128-flag', 'fixed128-steer', 'fixed128-mulsign'}
    if any(k not in ok or v not in ok[k] for k, v in e.items()) or set(ok) - {'CFT_HIP_TIER', 'CFT_HIP_PLANT'} - set(e): bad.append((r['tool'], a[:2], e))
print(f'{n} calls, {len(bad)} with another environment', bad[:2]); sys.exit(1 if bad or not n else 0)" "$T/calls.jsonl" > "$T/env.txt" || fail "a tool saw: $(cut -c1-300 "$T/env.txt")"
}
c12() {  # a preflight plant not at its count, one green, one echoing another plant, one on another GPU: refused
  local x
  for x in '{"plant_counts": {"fixed128-flag": 5}}' '{"plant_counts": {"fixed-steer": 0}}'            '{"plant_echo": "fixed-other"}' '{"fxdev_plants": "NVIDIA GeForce RTX 4070 (sm_89, bus 0000:01:00.0)"}'; do
    reset s12; ctl "$x"
    camp s12 plan1.txt; local rc=$?
    [ $rc = 4 ] || { fail "$x: the start exited $rc"; return; }
    has "the preflight" || return
    [ ! -s "$T/s12/chunks.jsonl" ] || { fail "$x: a chunk ran"; return; }
  done
}
c13() {  # a tool whose ldd names no GPU runtime
  reset s13; echo hip-progdiff > "$T/noruntime.txt"
  camp s13 plan1.txt; local rc=$?
  rm -f "$T/noruntime.txt"
  [ $rc = 4 ] || { fail "a tool with no GPU runtime: exit $rc"; return; }
  has "names no GPU runtime"
}
c14() {  # a difference in the fuzz arm and in the referee arm: the case kept
  reset s14; ctl '{"corrupt": {"label": "fixed", "case": 2}}'
  camp s14 plan1.txt; local rc=$?
  [ $rc = 1 ] || { fail "a fuzz case differing under the fixed tier: exit $rc"; return; }
  grep -q '"handles": \[' "$T/s14/RED.json" || { fail "RED.json names no handle"; return; }
  ls "$T"/s14/case-C-fp256-*.bin >/dev/null 2>&1 && ls "$T"/s14/case-C-fp256-*.fixed.out >/dev/null 2>&1 \
    || { fail "the fuzz case's one-case corpus and outputs not kept"; return; }
  "$PY" -B -c "import json,sys; r=json.load(open(sys.argv[1])); sys.exit(0 if r['case'] == 2 else 1)" "$T/s14/RED.json" \
    || { fail "RED.json does not name case 2"; return; }
  reset s14b; ctl '{"corrupt": {"label": "fixed", "case": 7}}'
  printf 'D-fp128 D fp128 - - 20261120 1250 1 15\n' > "$T/plan5.txt"
  camp s14b plan5.txt; rc=$?
  [ $rc = 1 ] || { fail "a referee case differing: exit $rc"; return; }
  grep -q '^case 7 ' "$T/s14b/case-D-fp128-0.txt" || { fail "the referee's case file does not name case 7"; return; }
  reset s14b; ctl '{"corrupt": {"label": "fixed", "case": 7, "flag": true}}'
  camp s14b plan5.txt; rc=$?     # and one differing in its flags alone
  [ $rc = 1 ] || { fail "a referee case's flags differing: exit $rc"; return; }
  grep -q '^case 7 ' "$T/s14b/case-D-fp128-0.txt" || fail "the referee's case file does not name case 7 (its flags)"
}
c15() {  # the campaign's own plant: the plants' build under fixed-rmm stops at chunk 0
  reset s15
  "$PY" -B "$SCRIPT" run "$TW/s15" --plan "$TW/plan4.txt" --tree "$TW/tree" --tools "$TW/ptools" \
    --plant-tools "$TW/ptools" --sums "$TW/sums.txt" --vendor nvidia --device 1 --plant fixed-rmm \
    --git "$TW/bin/git" --ldd "$TW/bin/ldd" --python "$PY" > "$T/run.txt" 2>&1; local rc=$?
  [ $rc = 1 ] || { fail "the plant run exited $rc"; return; }
  has "chunk 0" || return
  [ -e "$T/s15/RED.json" ] || { fail "no RED.json"; return; }
  "$PY" -B "$SCRIPT" run "$TW/s15" --plan "$TW/plan4.txt" --tree "$TW/tree" --tools "$TW/ptools" \
    --plant-tools "$TW/ptools" --sums "$TW/sums.txt" --vendor nvidia --device 1 --plant fixed-rmm \
    --git "$TW/bin/git" --ldd "$TW/bin/ldd" --python "$PY" > "$T/run.txt" 2>&1; rc=$?
  [ $rc = 4 ] || fail "a start after the plant's red exited $rc"
}
c16() {  # a preflight control (no plant) that is not green: the start refused, no header
  reset s16; ctl '{"exit": {"fp128-fma-study-0": 1}}'
  camp s16 plan4.txt; local rc=$?
  [ $rc = 4 ] || { fail "a control that differs: exit $rc"; return; }
  has "no plant, fp128 fma" || return
  [ ! -e "$T/s16/campaign.json" ] || { fail "a header was written"; return; }
  reset s16; ctl '{"silent": ["fp128-mul-study-0"]}'
  camp s16 plan4.txt; rc=$?      # and a control (and its plant) that prints no line
  [ $rc = 4 ] || { fail "a control with no line: exit $rc"; return; }
  has "no plant, fp128 mul"
}
c17() {  # chunk 0 not the recorded sums (arm A here; arm B's is the same line): a red of kind record
  reset s17; sumsx sums-a.txt "fmadiff fp256 study fma" || { fail "no row to move"; return; }
  camp s17 plan4.txt --sums "$TW/sums-a.txt"; local rc=$?
  [ $rc = 1 ] || { fail "chunk 0 against another record: exit $rc"; return; }
  grep -q '"kind": "record"' "$T/s17/RED.json" 2>/dev/null || fail "RED.json is not of kind record"
}
c18() {  # arm C's first 200 programs not GPU-A's sums: a red of kind record
  reset s18; sumsx sums-c.txt "fuzz fp256" || { fail "no row to move"; return; }
  printf 'C-fp256 C fp256 - - 17 300 1 60\n' > "$T/plan6.txt"
  camp s18 plan6.txt --sums "$TW/sums-c.txt"; local rc=$?
  [ $rc = 1 ] || { fail "arm C's chunk 0 against another record: exit $rc"; return; }
  grep -q '"kind": "record"' "$T/s18/RED.json" 2>/dev/null || fail "RED.json is not of kind record"
}
c19() {  # the window by the arm's p95 wall once a chunk is done: one of 2 h does not start in 1 h
  reset s19
  printf 'A-long A fp256 fma study 20261110 1073741824 3 5\n' > "$T/plan7.txt"
  camp s19 plan7.txt --until "$(later 3)" || { fail "the first run exited $?"; return; }
  "$PY" -B -c "
import json, sys
p = sys.argv[1]; r = json.loads(open(p).readline()); r['wall'] = 7200.0
open(p, 'w', newline=chr(10)).write(json.dumps(r, sort_keys=True) + chr(10))" "$T/s19/chunks.jsonl"
  camp s19 plan7.txt --until "$(later 1)"; local rc=$?
  [ $rc = 3 ] || { fail "a done chunk of 2 h against a window of 1 h: exit $rc"; return; }
  has "by the p95 of its arm"
}
c20() {  # another plan on a state: refused by name
  reset s20; camp s20 plan4.txt || { fail "the first run exited $?"; return; }
  { cat "$T/plan4.txt"; echo "# a comment"; } > "$T/plan8.txt"
  camp s20 plan8.txt; local rc=$?
  [ $rc = 4 ] || { fail "another plan: exit $rc"; return; }
  has "the plan is not the header's"
}
c21() {  # another plant on a state: refused by name
  reset s21; camp s21 plan4.txt || { fail "the first run exited $?"; return; }
  camp s21 plan4.txt --plant fixed-rmm; local rc=$?
  [ $rc = 4 ] || { fail "another plant: exit $rc"; return; }
  has "the plant is fixed-rmm"
}
c22() {  # another device line on a state (its runtime moved): refused by name
  reset s22; camp s22 plan4.txt || { fail "the first run exited $?"; return; }
  ctl '{"dev": "NVIDIA GeForce RTX 5060 Ti (sm_120, 36 multiprocessors, bus 0000:05:00.0, 16283 MiB), HIP platform nvidia, runtime 99999, driver 13040; of 1 visible, CUDA_VISIBLE_DEVICES=1"}'
  camp s22 plan4.txt; local rc=$?
  [ $rc = 4 ] || { fail "another device line: exit $rc"; return; }
  has "the device line is now"
}
c23() {  # hip-fmadiff naming another GPU than the probe's: the start refused
  reset s23; ctl '{"fxdev": "NVIDIA GeForce RTX 4070 (sm_89, bus 0000:01:00.0)"}'
  camp s23 plan4.txt; local rc=$?
  [ $rc = 4 ] || { fail "hip-fmadiff on another GPU: exit $rc"; return; }
  has "does not name the probe's device"
}
c24() {  # hip-progdiff's two handles both generic: a run that could not be made (exit 2), not a red
  reset s24; ctl '{"tiers": ["generic", "generic"]}'
  camp s24 plan1.txt; local rc=$?
  [ $rc = 2 ] || { fail "hip-progdiff with two generic handles: exit $rc"; return; }
  has "one generic and one fixed handle" || return
  [ ! -e "$T/s24/RED.json" ] || fail "it wrote RED.json"
}
c25() {  # a red whose first lane does not differ alone: RED.json says it does not reproduce
  reset s25; ctl '{"exit": {"fp128-add-edge-1073741824": 1}, "red_lanes": []}'
  camp s25 plan1.txt; local rc=$?
  [ $rc = 1 ] || { fail "the scripted exit 1 gave exit $rc"; return; }
  grep -q '"reproduces": false' "$T/s25/RED.json" || { fail "RED.json does not say the lane alone does not reproduce"; return; }
  reset s25; ctl '{"exit": {"fp128-add-edge-1073741824": 1}, "silent1": ["fp128-add-edge-1073741829"]}'
  camp s25 plan1.txt; rc=$?      # and a lane alone that exits 1 with no line: kept as not reproducing
  [ $rc = 1 ] || { fail "a red whose lane alone prints nothing: exit $rc"; return; }
  grep -q '"reproduces": false' "$T/s25/RED.json" 2>/dev/null || fail "RED.json does not say the silent lane alone does not reproduce"
}
c26() {  # arm C runs resident on chunk 0, one chunk in ten, and not on chunk 1
  reset s26; camp s26 plan1.txt || { fail "the run exited $?"; return; }
  local n; n=$("$PY" -B -c "import json,sys; print(sum(1 for l in open(sys.argv[1]) if (r := json.loads(l))['tool'] == 'hip-corpus' and '--resident' in r['argv']))" "$T/calls.jsonl" | tr -d '\r')
  [ "$n" = 2 ] || fail "$n resident hip-corpus calls, not 2 (chunk 0's generic and fixed)"
}
c27() {  # hip-progdiff's two device lines not the header's device: exit 2, not a red
  reset s27; ctl '{"pdev": "AMD Radeon RX 7600 (gfx1102, 16 multiprocessors, bus 0000:03:00.0, 8176 MiB), HIP platform amd, runtime 71626385, driver 71626385; of 1 visible, HIP_VISIBLE_DEVICES=0"}'
  camp s27 plan1.txt; local rc=$?
  [ $rc = 2 ] || { fail "hip-progdiff on another device: exit $rc"; return; }
  has "one generic and one fixed handle of the header" || return
  [ ! -e "$T/s27/RED.json" ] || fail "it wrote RED.json"
}
c28() {  # a tool's exit 0 with no last line of its form: exit 2, neither green nor a red
  reset s28; ctl '{"silent": ["fp256-fma-study-1073741824"]}'
  camp s28 plan1.txt; local rc=$?
  [ $rc = 2 ] || { fail "exit 0 and no last line: exit $rc"; return; }
  has "exit 0 and no last line" || return
  [ ! -e "$T/s28/RED.json" ] || { fail "it wrote RED.json"; return; }
  reset s28; ctl '{"silent1": ["fp256-fma-study-1073741824"]}'
  camp s28 plan1.txt; rc=$?      # and its exit 1 with no last line: a red, kept
  [ $rc = 1 ] || { fail "exit 1 and no last line: exit $rc"; return; }
  [ -e "$T/s28/RED.json" ] || fail "exit 1 and no last line wrote no RED.json"
}
c29() {  # a plan line not of the form, an arm twice, no arm, an --until not of the form: refused by name (exit 4)
  local x want rc i=0
  while IFS='|' read -r x want; do
    i=$((i + 1)); reset s29
    printf '%s\n' "$x" > "$T/plan9.txt"
    camp s29 plan9.txt < /dev/null; rc=$?
    [ $rc = 4 ] || { fail "plan $i ($x): exit $rc"; return; }
    has "$want" || return
  done <<'EOF'
A-x A fp256 fma study 20261110 1073741824 3|nine fields wanted
A-x E fp256 fma study 20261110 1073741824 3 22|a kind of A, B, C or D
A-x AB fp256 fma study 20261110 1073741824 3 22|a kind of A, B, C or D
A-x A fp64 fma study 20261110 1073741824 3 22|a kind of A, B, C or D
A-x A fp256 div study 20261110 1073741824 3 22|an op (fma, add, sub, mul)
A-x A fp256 fma wide 20261110 1073741824 3 22|an op (fma, add, sub, mul)
C-x C fp256 fma - 17 300 2 60|arms C and D take
A-x A fp256 fma study s1 1073741824 3 22|a seed and a size above zero
A-x A fp256 fma study 20261110 0 3 22|a seed and a size above zero
A-x A fp256 fma study 20261110 1073741824 1,x 22|chunks as a count or a list
A-x A fp256 fma study 20261110 1073741824 3 fast|chunks as a count or a list
D-x D fp128 - - 20261120 131251 2 15|a multiple of 5 cases
# a comment alone|the plan names no arm
A-x E fp256 fma study 20261110 1073741824 3|nine fields wanted
A-x A fp256 div study 20261110 1073741824 3|nine fields wanted
C-x C fp256 fma - 17 300 2|nine fields wanted
A-x A fp256 fma study s1 1073741824 3|nine fields wanted
D-x D fp128 - - 20261120 131251 2|nine fields wanted
EOF
  reset s29; { cat "$T/plan4.txt"; cat "$T/plan4.txt"; } > "$T/plan9.txt"
  camp s29 plan9.txt; rc=$?
  [ $rc = 4 ] || { fail "an arm twice: exit $rc"; return; }
  has "an arm named twice" || return
  reset s29; { cat "$T/plan4.txt"; echo "A-fp256-fma-study A fp256 fma study 20261110 1073741824 4"; } > "$T/plan9.txt"
  camp s29 plan9.txt; rc=$?      # an arm twice with eight fields: named by its first fault
  [ $rc = 4 ] || { fail "an arm twice with eight fields: exit $rc"; return; }
  has "nine fields wanted" || return
  reset s29; camp s29 plan4.txt --until "soon"; rc=$?
  [ $rc = 4 ] || { fail "--until soon: exit $rc"; return; }
  has "--until is"
}
c30() {  # a sums file with a line not understood, or a row of each kind missing: refused by name (exit 4)
  local x rc
  for x in garbage fmadiff progdiff plant five-fmadiff five-plant five-fuzz six-unknown; do
    reset s30
    case $x in
      garbage) { cat "$T/sums.txt"; echo "nonsense row"; } > "$T/sums-x.txt" ;;
      five-*) { cat "$T/sums.txt"; awk -v k="${x#five-}" '$1 == k { print $1, $2, $3, $4, $5; exit }' "$T/sums.txt"; } > "$T/sums-x.txt" ;;
      six-unknown) { cat "$T/sums.txt"; echo "nonsense a b c d e"; } > "$T/sums-x.txt" ;;
      *) awk -v k="$x" '$1 == k && !d { d = 1; next } { print }' "$T/sums.txt" > "$T/sums-x.txt" ;;
    esac
    camp s30 plan4.txt --sums "$TW/sums-x.txt"; rc=$?
    [ $rc = 4 ] || { fail "a sums file with $x: exit $rc"; return; }
    case $x in fmadiff|progdiff|plant) has "rows wanted" || return ;; *) has "a line not understood" || return ;; esac
  done
}
c31() {  # the start's identity: a tool not there, a tree with no commit, a probe that fails, prints
         # no line, is not tier generic or not one GPU, hip-fmadiff's probe silent: refused (exit 4)
  local x rc
  reset s31; mv "$T/tools/hip-progdiff" "$T/hp.away"
  camp s31 plan1.txt; rc=$?; mv "$T/hp.away" "$T/tools/hip-progdiff"
  [ $rc = 4 ] || { fail "a tool not there: exit $rc"; return; }
  has "is not there" || return
  reset s31; echo "fatal: not a git repository" > "$T/commit.txt"
  camp s31 plan4.txt; rc=$?; echo 4b3e41c115f0b7a4ef3f478622f732a3852030af > "$T/commit.txt"
  [ $rc = 4 ] || { fail "a tree with no commit: exit $rc"; return; }
  has "gives no commit" || return
  for x in '{"probe": {"rc": 1}}|exited 1 with no' '{"probe": {"noinfo": true}}|exited 0 with no' \
           '{"probe": {"tier": "fixed"}}|does not say tier generic' \
           '{"dev": "NVIDIA GeForce RTX 5060 Ti (sm_120, 36 multiprocessors, bus 0000:05:00.0, 16283 MiB), HIP platform nvidia, runtime 12090, driver 13040; of 2 visible, CUDA_VISIBLE_DEVICES=1"}|does not say tier generic' \
           '{"silent": ["fp256-fma-study-0"]}|does not name the probe'; do
    reset s31; ctl "${x%%|*}"
    camp s31 plan4.txt; rc=$?
    [ $rc = 4 ] || { fail "${x%%|*}: exit $rc"; return; }
    has "${x#*|}" || return
  done
}
c32() {  # inside a chunk - hip-fmadiff on another GPU, a tool's line for another chunk, hip-corpus's
         # device lines missing, of another device or tier, either generator with no result: exit 2, no red
  local x rc
  for x in '{"fxdev_at": {"1073741824": "NVIDIA GeForce RTX 4070 (sm_89, bus 0000:01:00.0)"}}|hip-fmadiff ran on' \
           '{"seed_off": ["fp256-fma-study-1073741824"]}|line is not this chunk' \
           '{"cinfo": "none"}|device lines are not the header' '{"cinfo": "dev"}|device lines are not the header' \
           '{"cinfo": "tier"}|device lines are not the header' '{"gen_silent": true}|the generator printed no result' \
           '{"edge_silent": true}|gave no sums line'; do
    reset s32; ctl "${x%%|*}"
    camp s32 plan1.txt; rc=$?
    [ $rc = 2 ] || { fail "${x%%|*}: exit $rc"; return; }
    has "${x#*|}" || return
    [ ! -e "$T/s32/RED.json" ] || { fail "${x%%|*}: it wrote RED.json"; return; }
  done
}
c33() {  # a fuzz case every handle refuses (outputs alike, every exit 1): a red, not a green chunk
  reset s33; ctl '{"refuse_all": 3}'
  camp s33 plan1.txt; local rc=$?
  [ $rc = 1 ] || { fail "a case refused by every handle: exit $rc"; return; }
  grep -q '"handles": \[' "$T/s33/RED.json" 2>/dev/null || { fail "RED.json names no handle"; return; }
  reset s33; ctl '{"edge_rc": 1}'     # and the referee's run exiting 1 with its output as expected
  camp s33 plan1.txt; rc=$?
  [ $rc = 1 ] || { fail "the referee exiting 1 with the expected output: exit $rc"; return; }
  grep -q '"handles": \[' "$T/s33/RED.json" 2>/dev/null || fail "RED.json names no handle (arm D)"
}
c34() {  # arm D's chunk 0 not the referee's recorded files: a red of kind record
  reset s34; sumsx sums-d.txt "edge fp128" || { fail "no row to move"; return; }
  printf 'D-fp128 D fp128 - - 20261120 131250 1 15\n' > "$T/plan10.txt"
  camp s34 plan10.txt --sums "$TW/sums-d.txt"; local rc=$?
  [ $rc = 1 ] || { fail "arm D's chunk 0 against another record: exit $rc"; return; }
  grep -q '"kind": "record"' "$T/s34/RED.json" 2>/dev/null || fail "RED.json is not of kind record"
}
c35() {  # a line of chunks.jsonl that does not parse, not the last (so not torn): refused by name
  reset s35; camp s35 plan1.txt || { fail "the first run exited $?"; return; }
  { head -n 1 "$T/s35/chunks.jsonl"; echo "not json"; tail -n +2 "$T/s35/chunks.jsonl"; } > "$T/c35.tmp"
  mv "$T/c35.tmp" "$T/s35/chunks.jsonl"
  camp s35 plan1.txt; local rc=$?
  [ $rc = 4 ] || { fail "a line that does not parse: exit $rc"; return; }
  has "does not parse"
}
c36() {  # the harness's own fault (an interpreter for the generator that is not there): exit 2, never a red
  reset s36; camp s36 plan1.txt --python "$TW/no-such-python"; local rc=$?
  [ $rc = 2 ] || { fail "the harness's own fault: exit $rc"; return; }
  has "the harness failed, not a red" || return
  [ ! -e "$T/s36/RED.json" ] || fail "it wrote RED.json"
}
c37() {  # compare: one chunk run twice with different sums exits 1, naming it
  rm -rf "$T/s37a" "$T/s37b"; mkdir -p "$T/s37a" "$T/s37b"
  printf '%s\n' '{"id": "A-x:0", "k": 0, "kind": "A", "fields": {"format": "fp256", "op": "fma", "stream": "study", "seed": "1", "base": "0", "cases": "8", "in": "aa", "generic": "bb", "fixed": "bb", "differ": "0"}}' > "$T/s37a/chunks.jsonl"
  sed 's/"generic": "bb", "fixed": "bb"/"generic": "cc", "fixed": "cc"/' "$T/s37a/chunks.jsonl" > "$T/s37b/chunks.jsonl"
  "$PY" -B "$SCRIPT" compare "$TW/s37a" "$TW/s37b" > "$T/run.txt" 2>&1; local rc=$?
  [ $rc = 1 ] || { fail "a chunk run twice with different sums: compare exit $rc"; return; }
  has "DIFFER: A-x:0"
}

CASES="c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 c12 c13 c14 c15 c16 c17 c18 c19 c20 c21 c22 c23 c24 c25 c26"
c38() {  # hip-fmadiff naming the probe's GPU on another bus (two cards alike), or a line without a
         # bus or not of the form: the start refused (exit 4)
  local x rc
  for x in '{"fxdev": "NVIDIA GeForce RTX 5060 Ti (sm_120, bus 0000:06:00.0)"}' \
           '{"fxdev": "NVIDIA GeForce RTX 5060 Ti"}' \
           '{"dev": "NVIDIA GeForce RTX 5060 Ti (sm_120, 36 multiprocessors, 16283 MiB), HIP platform nvidia, runtime 12090, driver 13040; of 1 visible, CUDA_VISIBLE_DEVICES=1"}'; do
    reset s38; ctl "$x"
    camp s38 plan4.txt; rc=$?
    [ $rc = 4 ] || { fail "$x: exit $rc"; return; }
    has "does not name the probe's device" || return
  done
}
c39() {  # hip-fmadiff naming another GPU on the probe's bus: the start refused (exit 4)
  reset s39; ctl '{"fxdev": "NVIDIA GeForce RTX 4070 (sm_89, bus 0000:05:00.0)"}'
  camp s39 plan4.txt; local rc=$?
  [ $rc = 4 ] || { fail "another GPU on the same bus: exit $rc"; return; }
  has "does not name the probe's device"
}
c40() {  # chunk 0 at another seed or size, or a format the sums file has no row of: not held to the
         # record, green (exit 0)
  local x rc
  awk '!($1 == "fuzz" && $2 == "fp256") && !($1 == "edge" && $2 == "fp128")' "$T/sums.txt" > "$T/sums-n.txt"
  while IFS='|' read -r x s; do
    reset s40; printf '%s\n' "$x" > "$T/plan11.txt"
    camp s40 plan11.txt --sums "$TW/$s" < /dev/null; rc=$?
    [ $rc = 0 ] || { fail "$x ($s): exit $rc"; return; }
  done <<'EOF'
A-s A fp256 fma study 7 1073741824 1 22|sums.txt
C-s C fp256 - - 18 300 1 60|sums.txt
C-t C fp256 - - 17 100 1 60|sums.txt
D-s D fp128 - - 7 131250 1 15|sums.txt
D-t D fp128 - - 20261120 1250 1 15|sums.txt
C-n C fp256 - - 17 300 1 60|sums-n.txt
D-n D fp128 - - 20261120 131250 1 15|sums-n.txt
EOF
}

c41() {  # --arms and --formats: only the arms selected run (here arm A at fp128)
  reset s41; camp s41 plan1.txt --arms A --formats fp128; local rc=$?
  [ $rc = 0 ] || { fail "a selection: exit $rc"; return; }
  local got; got=$(ids s41 | tr '\n' ' ')
  [ "$got" = "A-fp128-add-edge:0 A-fp128-add-edge:1 " ] || fail "the selection ran $got"
}

c42() {  # the device probe names generic (round 3's G3E), and the header says it
  reset s42; camp s42 plan4.txt; local rc=$?
  [ $rc = 0 ] || { fail "a run: exit $rc - $(tail -n 1 "$T/run.txt" | cut -c1-200)"; return; }
  "$PY" -B -c "
import json, sys
p = [json.loads(l) for l in open(sys.argv[1])]
p = [r['env'].get('CFT_HIP_TIER') for r in p if r['tool'] == 'hip-test']
h = json.load(open(sys.argv[2], encoding='utf-8'))
print(f'the probe calls with CFT_HIP_TIER {p}; the header: tier {h.get(\"tier\")}, {h[\"info\"][-70:]}')
sys.exit(0 if p == ['generic'] and h.get('tier') == 'generic' and '; tier generic, ' in h['info'] else 1)"     "$T/calls.jsonl" "$T/s42/campaign.json" > "$T/probe.txt" 2>&1 || fail "$(cut -c1-300 "$T/probe.txt")"
}

CASES="$CASES c27 c28 c29 c30 c31 c32 c33 c34 c35 c36 c37 c38 c39 c40 c41 c42"
nf=0; nc=0
for c in $CASES; do
  nc=$((nc + 1)); why=""
  if $c; then echo "ok    $c"; else echo "FAIL  $c: $why"; nf=$((nf + 1)); fi
done
if [ $MUT = 1 ]; then
  # each marked line deleted in a copy of the harness: the case named must then fail
  for e in INTERLEAVE:c9 UNSET:c11 LDD:c13 TOOL-HOLD:c5 COMMIT-HOLD:c6 PREFLIGHT:c12 TORN-DROP:c4 \
           DUP-REFUSE:c7 FOREIGN-REFUSE:c7 EXIT2:c8 RED-STOP:c3 RED-CASE:c3 RED-BLOCKS:c3 \
           RESUME-SKIP:c2 WINDOW:c10 PREFLIGHT-CONTROL:c16 RECORD:c17 RECORD-FUZZ:c18 \
           WINDOW-P95:c19 PLAN-HOLD:c20 PLANT-HOLD:c21 INFO-HOLD:c22 FX-DEVICE:c23 \
           PROGDIFF-TIERS:c24 LANE-ALONE:c25 RESIDENT:c26 PROGDIFF-DEVICE:c27 NO-LAST-LINE:c28 \
           PLAN-FIELDS:c29 PLAN-KIND:c29 PLAN-OPS:c29 PLAN-DASH:c29 PLAN-SEED:c29 PLAN-CHUNKS:c29 \
           PLAN-FIVE:c29 PLAN-TWICE:c29 PLAN-REFUSE:c29 PLAN-EMPTY:c29 UNTIL:c29 SUMS-LINE:c30 \
           SUMS-ROWS:c30 TOOL-THERE:c31 TREE-COMMIT:c31 PROBE:c31 PROBE-TIER:c31 FX-PROBE:c31 \
           FX-CHUNK-DEVICE:c32 CHUNK-LINE:c32 CORPUS-DEVICE:c32 GEN-RESULT:c32 EDGE-SUMS:c32 \
           FUZZ-DIFF:c14 EDGE-DIFF:c14 EDGE-RECORD:c34 PARSE-REFUSE:c35 HARNESS-FAULT:c36 \
           COMPARE:c37 RED-RAISE:c3 HOLD-REFUSE:c5 PREFLIGHT-REFUSE:c12 PROBE-GENERIC:c42; do
    m=${e%%:*}; c=${e#*:}; nc=$((nc + 1))
    grep -q "# .*CAMPAIGN-$m\$" "$ROOT/verify/hip_campaign.py" || { echo "FAIL  mutant $m: no marked line in the harness"; nf=$((nf + 1)); continue; }
    grep -v "# .*CAMPAIGN-$m\$" "$ROOT/verify/hip_campaign.py" > "$T/mutant.py"
    SAVED=$SCRIPT; SCRIPT="$TW/mutant.py"; why=""
    if $c; then echo "FAIL  mutant $m: $c stayed green with the line deleted"; nf=$((nf + 1))
    else echo "ok    mutant $m: $c red - $why" | cut -c1-240; fi
    SCRIPT=$SAVED
  done
  # the sums file's own mutants: a digit moved in it, and in the runner's table
  for e in sums runsh; do
    nc=$((nc + 1))
    if [ $e = sums ]; then sed '0,/^fmadiff fp256 edge sub 3ea7/s//fmadiff fp256 edge sub 3eb7/' "$ROOT/verify/hip_campaign_sums.txt" > "$T/m.sums"
      SUMSFILE="$TW/m.sums" c1 && r=green || r=red
    else sed '0,/^progdiff fp128 study add 4c00/s//progdiff fp128 study add 4c01/' "$ROOT/verify/run.sh" > "$T/m.run.sh"
      RUNSH="$TW/m.run.sh" c1 && r=green || r=red
    fi
    if [ $r = red ]; then echo "ok    mutant $e: c1 red - $why" | cut -c1-240; else echo "FAIL  mutant $e: c1 stayed green"; nf=$((nf + 1)); fi
  done
fi
echo "test-hip-campaign: $nc cases, $nf failed"
[ $nf = 0 ]
