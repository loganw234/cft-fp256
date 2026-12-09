#!/usr/bin/env python3
# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
"""hip_campaign.py - the overnight proof's harness for the GPU backend's
fixed tier (round 3's G3D-2): a plan of arms cut into chunks, run one chunk
at a time on one GPU, resumable by chunk across windows, stopping at the
first difference with its case kept.

  hip_campaign.py plan PLAN --preset full|sample|sustained|plant
                  [--arms A,B,C,D] [--formats fp256,fp128]
  hip_campaign.py run STATE --plan PLAN --tree TREE --tools DIR
                  --plant-tools DIR --sums FILE --vendor nvidia|amd
                  --device N [--arms ...] [--formats ...] [--lock FILE]
                  [--until 'YYYY-MM-DD HH:MM'] [--stage-run ID]
                  [--stage-verdict TEXT] [--plant NAME] [--python PY]
                  [--git GIT] [--ldd LDD] [--timeout S]
  hip_campaign.py status STATE
  hip_campaign.py compare STATE [STATE ...]
  hip_campaign.py fuzzgen TREE FORMAT SEED COUNT OUT   (arm C's generator)

The arms, each its own tool, so that a window can be cut by arm:
  A  hip-fmadiff: the two lanes the kernels call, on the device; chunk k is
     lanes [k*size, (k+1)*size) of the counter-based stream (--base)
  B  hip-progdiff: the same streams as program lanes on a generic and a
     fixed handle, drawn on the host; chunk k at --base k*size, seed 1
  C  gen_programs.fuzz_cases(FORMATS[f], seed + k, size), imported from
     the tree, run by hip-corpus on sw and on hip:0 under each tier
     (staged; resident too on every tenth chunk): every output the same
  D  fma_edge_corpus.py --seed seed + k, the golden model's expected
     values, run by hip-corpus on hip:0 under the fixed tier: the output
     its .expect
A chunk's id is "<arm>:<k>". The order is a fixed interleave by arm, each
arm's j-th chunk at (j + 1/2) / (its chunks), so that a window cut short has
covered every arm in proportion.

The state, STATE/: campaign.json (the header: the plan, the tree's commit
and status, every tool's sha256 and its ldd line naming the GPU runtime,
the device's CFT_HIP_INFO line, hip-fmadiff's own device line held to it,
the preflight, the stage's verdict as given, the machine, the start);
chunks.jsonl, append-only, one line a finished chunk written and flushed
after its processes end (a chunk killed in the middle leaves no line and
is run again whole); starts.jsonl (each start: its preflight and the
GPU's and the machine's state); out/<chunk>.txt (each chunk's output);
summary.txt and SHA256SUMS, written at every exit. A start refuses to
cross a build: a header whose tools, commit, device line or plan differ
from this machine's now is refused by name, as verify/run.sh --resume
refuses to cross commits.

A difference stops the run at once: RED.json (the chunk, its commands,
the exit codes, the whole output, the device), case-<chunk>.txt (and the
case's files), the first reported lane run again alone where the stream is
counter-based; and every later start refuses until RED.json is moved aside
by hand. Exit 0: every chunk of the selection done, all green; 1: a
difference; 2: a run could not be made (a tool's exit 2, a signal, a time
out, a device or tier that is not the one meant) - never a red, and the
chunk is not recorded; 3: the window ended or the run was interrupted,
resumable; 4: refused to start.

Every path is an argument; the script reads no variable of its own. Each
tool runs with the eleven names verify/run.sh's GPU stages unset removed
from its environment, the tier set by CFT_HIP_TIER for each command that
opens a handle under one, and the device chosen as the stages choose it.
The device probe names generic (CFT_HIP_TIER=generic, since round 3's
G3E, whose default is the fixed tier) and requires "; tier generic, ", as
verify/run.sh's set-up probe does: the header's device line ("info") is
then the line the states made before G3E hold, and a start compares like
with like; hip-fmadiff links no libcft, hip-progdiff names both tiers
itself, and arm C's and D's hip-corpus runs name theirs. No operand is
ever held in a float: Python's integers and the tools' bytes only.
"""
import argparse
import hashlib
import json
import os
import re
import signal
import socket
import struct
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

# verify/run.sh's hip_setup unsets these eleven before any GPU run (its
# comment says why each; CFT_HIP_PROG_CHUNK since round 3's G3G); the
# campaign removes them from every tool's environment
UNSET = ("CFT_DIVSQRT_FULL", "CFT_DIVSQRT_SEQ", "CFT_HIP_PLANT", "CFT_HIP_CHUNK",
         "CFT_HIP_PAGE", "CFT_HIP_UPLOAD", "CFT_HIP_PROG_CHUNK", "CFT_HIP_TIER",
         "CFT_TRANSCEND_MINPREC", "XCL_EMULATION_MODE", "CFT_SEGRUN_PLANT")
SELECT = ("CUDA_VISIBLE_DEVICES", "CUDA_DEVICE_ORDER", "HIP_VISIBLE_DEVICES", "CFT_HIP_INFO")
TOOLS = {"A": "hip-fmadiff", "B": "hip-progdiff", "C": "hip-corpus", "D": "hip-corpus"}
OPS, STREAMS, FMTS = ("fma", "add", "sub", "mul"), ("study", "edge"), ("fp256", "fp128")
PRE_N, PRE_SEED = 2097152, 20261110          # the stage's own eight, one chunk of 2^21
HEX = "[0-9a-f]{64}"
FX = re.compile(r"^diff --format (fp256|fp128)(?: --op (add|sub|mul) \(steered\))? --stream "
                r"(study|edge): (\d+) cases from lane (\d+), seed (\d+), on (.*): generic and "
                rf"fixed differ on (\d+); first chunk \((\d+) cases\) sha256 inputs ({HEX}), "
                rf"generic ({HEX}), fixed ({HEX}); kernel ms: generator ([0-9.]+), generic "
                r"([0-9.]+) \(.*\), fixed ([0-9.]+) \(.*\); wall ([0-9.]+) s; plants (.*): "
                r"(GREEN|RED)$", re.M)
PD = re.compile(r"^progdiff --format (fp256|fp128) --op (fma|add|sub|mul) --stream (study|edge): "
                r"(\d+) cases from lane (\d+), seed (\d+), on \S+ \(the device: CFT_HIP_INFO's "
                r"line\): generic and fixed differ on (\d+) lanes \(one, chain; staged, "
                r"resident\) and (\d+) run words; the software handle (\d+); first chunk "
                rf"\((\d+) cases\) sha256 inputs ({HEX}), generic ({HEX}), fixed ({HEX}); ms: "
                r"generator ([0-9.]+), generic ([0-9.]+), fixed ([0-9.]+); wall ([0-9.]+) s; "
                r"route (?:\(a default build: not read\) )?(\d+) runs read, (\d+) not the kernel "
                r"wanted; plants (.*): (GREEN|RED)$", re.M)
DEVLINE = re.compile(r"^cft hip: hip:0 = (.*); this libcft: .*$", re.M)


class Stop(Exception):
    """The run ends here: code, the reason, and for a red what to keep."""
    def __init__(self, code, why, red=None):
        super().__init__(why)
        self.code, self.why, self.red = code, why, red


def now_text():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---- the plan --------------------------------------------------------------

class Arm:
    def __init__(self, f):
        self.name, self.kind, self.fmt, self.op, self.stream = f[0], f[1], f[2], f[3], f[4]
        self.seed, self.size, self.est = int(f[5]), int(f[6]), float(f[8])
        self.ks = ([int(x) for x in f[7].split(",")] if "," in f[7]
                   else list(range(int(f[7]))))


def read_plan(text):
    arms, seen = [], set()
    for no, line in enumerate(text.splitlines(), 1):
        s = line.split("#", 1)[0].split()
        if not s:
            continue
        why = None      # each check one line, the first that fails names the line (an elif chain)
        if len(s) != 9: why = "nine fields wanted (arm kind format op stream seed size chunks est-seconds)"  # noqa: E701,E501 CAMPAIGN-PLAN-FIELDS
        if not why and (s[1] not in "ABCD" or len(s[1]) != 1 or s[2] not in FMTS): why = "a kind of A, B, C or D and a format of fp256 or fp128 wanted"  # noqa: E701,E501 CAMPAIGN-PLAN-KIND
        if not why and s[1] in "AB" and (s[3] not in OPS or s[4] not in STREAMS): why = "an op (fma, add, sub, mul) and a stream (study, edge) wanted"  # noqa: E701,E501 CAMPAIGN-PLAN-OPS
        if not why and s[1] in "CD" and (s[3], s[4]) != ("-", "-"): why = "arms C and D take '-' for op and stream"  # noqa: E701,E501 CAMPAIGN-PLAN-DASH
        if not why and (not re.fullmatch(r"\d+", s[5]) or not re.fullmatch(r"[1-9]\d*", s[6])): why = "a seed and a size above zero wanted"  # noqa: E701,E501 CAMPAIGN-PLAN-SEED
        if not why and (not re.fullmatch(r"\d+(,\d+)*", s[7]) or not re.fullmatch(r"[0-9.]+", s[8])): why = "chunks as a count or a list i,j,k, and the estimated seconds a chunk"  # noqa: E701,E501 CAMPAIGN-PLAN-CHUNKS
        if not why and s[1] == "D" and int(s[6]) % 5: why = "fma_edge_corpus.py takes a multiple of 5 cases"  # noqa: E701,E501 CAMPAIGN-PLAN-FIVE
        if not why and s[0] in seen: why = "an arm named twice"   # noqa: E701 CAMPAIGN-PLAN-TWICE
        if why: raise Stop(4, f"the plan's line {no}, {line.strip()!r}: {why}")  # noqa: E701 CAMPAIGN-PLAN-REFUSE
        seen.add(s[0])
        arms.append(Arm(s))
    if not arms: raise Stop(4, "the plan names no arm")           # noqa: E701 CAMPAIGN-PLAN-EMPTY
    return arms


def order(arms):
    """The fixed interleave: arm i's j-th chunk at (2j + 1) / (2 n_i)."""
    keys = [(Fraction(2 * j + 1, 2 * len(a.ks)), i, k) for i, a in enumerate(arms)
            for j, k in enumerate(a.ks)]
    keys.sort()                                                   # CAMPAIGN-INTERLEAVE
    return [(arms[i], k) for _f, i, k in keys]


def make_plan(preset, kinds, formats):
    rows = []
    for f in formats:
        h = 1 if f == "fp256" else 0.5
        if preset == "full":                    # the lead's streams (decision 2)
            for op, n in (("fma", 512), ("add", 64), ("sub", 64), ("mul", 64)):
                for st in STREAMS:
                    rows.append(("A", f, op, st, 20261110, 1 << 30, n, round(22 * h)))
            for op in OPS:
                for st in STREAMS:
                    rows.append(("B", f, op, st, 1, 1 << 23, 64, 15))
            rows.append(("C", f, "-", "-", 17, 2000, 500, 60))
            rows.append(("D", f, "-", "-", 20261120, 131250, 2045, 15))
        elif preset == "sample":                # item 8's sample
            for op in OPS:
                rows.append(("A", f, op, "study", 20261110, 1 << 30, "0,1,1048576", round(22 * h)))
            for op in OPS:
                rows.append(("A", f, op, "edge", 20261110, 1 << 30, 1, round(22 * h)))
            for op in OPS:
                rows.append(("B", f, op, "study", 1, 1 << 23, 1, 20))
            rows.append(("C", f, "-", "-", 17, 2000, 20, 60))
            rows.append(("D", f, "-", "-", 20261120, 131250, 20, 15))
        elif preset == "sustained" and f == "fp256":    # 60 consecutive chunks
            rows.append(("A", f, "fma", "study", 20261110, 1 << 30,
                         ",".join(str(k) for k in range(100, 160)), 22))
        elif preset == "plant" and f == "fp256":        # the campaign's own plant run
            rows.append(("A", f, "fma", "study", 20261110, 1 << 30, 4, 22))
    out = [f"# hip_campaign.py plan, preset {preset}, written {now_text()}",
           "# arm kind format op stream seed size chunks est-seconds"]
    for r in rows:
        if r[0] not in kinds:
            continue
        nm = "-".join(x for x in (r[0], r[1], r[2], r[3]) if x != "-")
        out.append(" ".join(str(x) for x in (nm,) + r))
    return "\n".join(out) + "\n"


# ---- the record's own readers ----------------------------------------------

def read_sums(path):
    s = {"fmadiff": {}, "progdiff": {}, "plant": [], "fuzz": {}, "edge": {}}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        f = line.split("#", 1)[0].split()
        if not f:
            continue
        if f[0] in ("fmadiff", "progdiff") and len(f) == 6:
            s[f[0]][(f[1], f[2], f[3])] = (f[4], f[5])
        elif f[0] == "plant" and len(f) == 6:
            s["plant"].append((f[4], f[1], f[3], int(f[5])))
        elif f[0] in ("fuzz", "edge") and len(f) == 6:
            s[f[0]][f[1]] = (f[4], f[5])
        else: raise Stop(4, f"the sums file {path}: a line not understood: {line!r}")  # noqa: E701 CAMPAIGN-SUMS-LINE
    w = f"the sums file {path}: 16 fmadiff, 16 progdiff and 8 plant rows wanted"
    if len(s["fmadiff"]) != 16 or len(s["progdiff"]) != 16 or len(s["plant"]) != 8: raise Stop(4, w)  # noqa: E701,E501 CAMPAIGN-SUMS-ROWS
    return s


def seq_cases(raw):
    """A CFTSEQA1 corpus's cases, by gen_programs.py's documented layout:
    -> [(start, end, n, present, esz, nso, name)]."""
    p, out = 0, []
    while p < len(raw):
        if raw[p:p + 8] != b"CFTSEQA1":
            raise ValueError(f"not a CFTSEQA1 case at byte {p}")
        fmt, n, ib, bb, present, _fl, _fc, nsi, nso, nl = struct.unpack_from("<10I", raw, p + 8)
        esz = (4, 8, 16, 32)[fmt]
        q = p + 48 + nl + ib + bb + n * esz
        q += n * esz * (bool(present & 1) + bool(present & 2))
        q += (n + 7) // 8 if present & 4 else 0
        q += n * nsi * esz if present & 16 else 0
        out.append((p, q, n, present, esz, nso, raw[p + 48:p + 48 + nl].decode()))
        p = q
    return out


def seq_outputs(out, cases):
    """hip-corpus's output split by case (hip_corpus.c's run_progs): ten
    words (the program's max_deposits the third), the deposits, the counts,
    the lane bytes, the scratch-out. None when it does not split exactly."""
    p, sl = 0, []
    for _s, _e, n, present, esz, nso, _nm in cases:
        if p + 40 > len(out):
            return None
        md = struct.unpack_from("<10I", out, p)[2]
        q = p + 40 + n * md * esz + 4 * n + (n if present & 8 else 0) + n * nso * esz
        sl.append((p, q))
        p = q
    return sl if p == len(out) else None


def devpart(line):
    m = re.match(r"^cft hip: hip:0 = (.*); this libcft: ", line)
    return m.group(1) if m else None


def devlines(text):
    return [l for l in text.splitlines() if l.startswith("cft hip: hip:0 = ")]


# ---- the campaign ------------------------------------------------------------

class Campaign:
    def __init__(self, a):
        self.a, self.st = a, Path(a.state)
        self.child, self.dev = None, ""
        self.plant = a.plant or None

    # -- processes
    def argv0(self, path):
        """A tool by its path; where the OS cannot execute a script by its
        path (Windows: the fake tools of the campaign's own test) a file
        that starts with '#!' is handed to its interpreter."""
        if os.name == "nt":
            try:
                with open(path, "rb") as f:
                    head = f.readline()
            except OSError:
                return [str(path)]
            if head.startswith(b"#!"):
                return [sys.executable, str(path)] if b"python" in head else ["bash", str(path)]
        return [str(path)]

    def env(self, tier=None, info=False, plant=None):
        e = {k: v for k, v in os.environ.items() if k not in SELECT}
        e = {k: v for k, v in e.items() if k not in UNSET}        # CAMPAIGN-UNSET
        if self.a.vendor == "nvidia":
            e["CUDA_VISIBLE_DEVICES"], e["CUDA_DEVICE_ORDER"] = str(self.a.device), "PCI_BUS_ID"
        else:
            e["HIP_VISIBLE_DEVICES"] = str(self.a.device)
        if info:
            e["CFT_HIP_INFO"] = "1"
        if tier:
            e["CFT_HIP_TIER"] = tier
        if plant:
            e["CFT_HIP_PLANT"] = plant
        left = [k for k in UNSET if k in e and not (k == "CFT_HIP_TIER" and tier)
                and not (k == "CFT_HIP_PLANT" and plant)]
        if left:
            raise Stop(2, f"the environment: a tool would inherit {' '.join(left)}")
        return e

    def proc(self, argv, env, gpu=True):
        """One process, under the lead's lock when given one (its descriptor
        handed to the child, so a child left running holds it); its output,
        its exit code (None for a time out, which kills it by PID), seconds."""
        lk = None
        if gpu and self.a.lock:
            import fcntl
            lk = open(self.a.lock, "a")
            fcntl.flock(lk.fileno(), fcntl.LOCK_EX)
        try:
            t0 = time.monotonic()
            p = subprocess.Popen(argv, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 pass_fds=(lk.fileno(),) if lk else ())
            self.child = p
            try:
                out, _ = p.communicate(timeout=self.a.timeout)
                rc = p.returncode
            except subprocess.TimeoutExpired:
                p.kill()                                    # our own child, by PID
                out, _ = p.communicate()
                rc = None
            except BaseException:
                p.kill()                                    # interrupted: our own child, by PID
                p.wait()
                raise
            text = out.decode("utf-8", "replace").replace("\r\n", "\n")   # a Windows test's fakes
            return text, rc, time.monotonic() - t0
        finally:
            self.child = None
            if lk:
                lk.close()

    def tool(self, name, plants=False):
        return Path(self.a.plant_tools if plants else self.a.tools) / name

    # -- identity: what a header holds and a restart must match
    def identity(self, arms):
        a, idn = self.a, {}
        names = sorted({"hip-test", "hip-fmadiff"} | {TOOLS[x.kind] for x in arms})
        idn["tools"] = {}
        for nm in names + ["plants:hip-fmadiff"]:
            p = self.tool(nm.split(":")[-1], plants=nm.startswith("plants:"))
            if not p.is_file(): raise Stop(4, f"the tool {p} is not there")  # noqa: E701 CAMPAIGN-TOOL-THERE
            ld = subprocess.run(self.argv0(a.ldd) + [str(p)], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
            ln = next((l.strip() for l in ld.splitlines()
                       if re.search(r"libamdhip64|libcudart", l)), "")
            nort = f"ldd {p} names no GPU runtime (libamdhip64 or libcudart): not the GPU's"
            if not ln: raise Stop(4, nort)                        # noqa: E701 CAMPAIGN-LDD
            idn["tools"][nm] = {"sha256": sha_file(p), "ldd": re.sub(r" \(0x[0-9a-f]+\)", "", ln)}
        hd = subprocess.run(self.argv0(a.git) + ["-C", a.tree, "rev-parse", "HEAD"], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT).stdout.decode().strip()
        dirty = subprocess.run(self.argv0(a.git) + ["-C", a.tree, "status", "--porcelain"],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode()
        if not re.fullmatch(r"[0-9a-f]{40}", hd): raise Stop(4, f"the tree {a.tree} gives no commit: {hd[:200]}")  # noqa: E701,E501 CAMPAIGN-TREE-COMMIT
        idn["commit"], idn["status"] = hd, "clean" if not dirty.strip() else "DIRTY"
        # the probe names its tier, generic (round 3's G3E: unset is fixed
        # since then), so that its device line, the header's "info", stays the
        # line of the states made before G3E and comparable with theirs
        pt = None       # the next line is marked for the test: with it deleted the probe names no tier
        pt = "generic"                                            # CAMPAIGN-PROBE-GENERIC
        out, rc, _s = self.proc(self.argv0(self.tool("hip-test")) + ["hip:0", "-l", "open"],
                                self.env(info=True, tier=pt))
        info = next((l for l in out.splitlines() if l.startswith("cft hip: hip:0 = ")), "")
        w = (f"the device probe (hip-test hip:0 -l open) exited {rc} with no "
             f"CFT_HIP_INFO line: {out.strip()[-300:]}")
        if rc != 0 or not info: raise Stop(4, w)                  # noqa: E701 CAMPAIGN-PROBE
        w = f"the device probe does not say tier generic and one GPU visible: {info}"
        if "; tier generic, " not in info or "; of 1 visible" not in info: raise Stop(4, w)  # noqa: E701,E501 CAMPAIGN-PROBE-TIER
        idn["info"], idn["device"] = info, devpart(info)
        out, rc, _s = self.proc(self.argv0(self.tool("hip-fmadiff")) + ["diff", "1", "20261110"],
                                self.env())
        m = FX.search(out)
        w = (f"hip-fmadiff's own line does not name the probe's device "
             f"({idn['device']}): {out.strip()[-300:]}")
        if not m or not self.fx_device_ok(m.group(7), idn["device"]): raise Stop(4, w)  # noqa: E701,E501 CAMPAIGN-FX-PROBE
        idn["fmadiff_device"] = m.group(7)
        idn["tier"] = "generic"
        return idn

    @staticmethod
    def fx_device_ok(fxdev, dev):
        """hip-fmadiff links no libcft and prints no CFT_HIP_INFO line: its own
        "<name> (<arch>, bus <bus>)" held to the device line's name and bus,
        as verify/run.sh's hip_fxnamed holds it"""
        if not dev:
            return False
        nm = dev.split(" (", 1)[0]
        bus = re.search(r", bus ([0-9a-fA-F:.]+), ", dev)
        fb = re.match(r"^(.*) \(.*, bus ([0-9a-fA-F:.]+)\)$", fxdev)
        same = True     # the next line is marked for the test: with it deleted every device passes
        same = bool(bus and fb and fb.group(1).lower() == nm.lower() and fb.group(2).lower() == bus.group(1).lower())  # noqa: E501 CAMPAIGN-FX-DEVICE
        return same

    def hold_header(self, hdr, idn, plan_text):
        why = []
        for nm, v in hdr["tools"].items():
            got = idn["tools"].get(nm, {}).get("sha256")
            w = f"the tool {nm} is {got} here, {v['sha256']} in the header"
            if got != v["sha256"]: why.append(w)                  # noqa: E701 CAMPAIGN-TOOL-HOLD
        w = f"the tree is at {idn['commit']}, the header's {hdr['commit']}"
        if hdr["commit"] != idn["commit"]: why.append(w)          # noqa: E701 CAMPAIGN-COMMIT-HOLD
        w = f"the device line is now {idn['info']!r}, the header's {hdr['info']!r}"
        if hdr["info"] != idn["info"]: why.append(w)              # noqa: E701 CAMPAIGN-INFO-HOLD
        w = "the plan is not the header's"
        if hdr["plan"] != plan_text: why.append(w)                # noqa: E701 CAMPAIGN-PLAN-HOLD
        w = f"the plant is {self.plant}, the header's {hdr.get('plant')}"
        if hdr.get("plant") != self.plant: why.append(w)          # noqa: E701 CAMPAIGN-PLANT-HOLD
        w = ("this state was made by another build: " + "; ".join(why)
             + " - a campaign does not cross a build; start a new state")
        if why: raise Stop(4, w)                                  # noqa: E701 CAMPAIGN-HOLD-REFUSE

    # -- the preflight: the lane plants red at the stage's counts, green without
    def preflight(self, sums, dev):
        got, bad = [], []
        for name, fmt, op, want in sums["plant"]:
            argv = self.argv0(self.tool("hip-fmadiff", plants=True)) + \
                ["diff", str(PRE_N), str(PRE_SEED)] + (["--op", op] if op != "fma" else []) + \
                ["--format", fmt]
            out, rc, _s = self.proc(argv, self.env(plant=name))
            m = FX.search(out)
            n = int(m.group(8)) if m else None
            ok = (rc == 1 and n == want and m.group(17) == f"PLANTS COMPILED IN, "
                  f"CFT_HIP_PLANT={name}" and self.fx_device_ok(m.group(7), dev))
            w = (f"{name} ({fmt} {op}): exit {rc}, {n} lanes differing, the stage's "
                 f"{want}{'' if m else ': no last line - ' + out.strip()[-200:]}")
            if not ok: bad.append(w)                              # noqa: E701 CAMPAIGN-PREFLIGHT
            got.append({"plant": name, "format": fmt, "op": op, "lanes": n, "rc": rc})
        for fmt in FMTS:
            for op in ("fma", "sub", "mul"):
                argv = self.argv0(self.tool("hip-fmadiff", plants=True)) + \
                    ["diff", str(PRE_N), str(PRE_SEED)] + (["--op", op] if op != "fma" else []) + \
                    ["--format", fmt]
                out, rc, _s = self.proc(argv, self.env())
                m = FX.search(out)
                w = f"no plant, {fmt} {op}: exit {rc}, not GREEN"
                if not (rc == 0 and m and m.group(8) == "0" and m.group(18) == "GREEN"): bad.append(w)  # noqa: E701,E501 CAMPAIGN-PREFLIGHT-CONTROL
                got.append({"plant": "none", "format": fmt, "op": op,
                            "lanes": int(m.group(8)) if m else None, "rc": rc})
        w = ("the preflight: " + "; ".join(bad) + " - a campaign whose plants are "
             "not red proves nothing, so it does not start")
        if bad: raise Stop(4, w)                                  # noqa: E701 CAMPAIGN-PREFLIGHT-REFUSE
        return got

    # -- the state's chunk file
    def read_chunks(self, arms, fix=True):
        path, done = self.st / "chunks.jsonl", {}
        if not path.exists():
            return done
        raw = path.read_bytes()
        if raw and not raw.endswith(b"\n") and not fix:
            print("hip-campaign: chunks.jsonl's last line is torn; the next start drops it")
            raw = raw[:raw.rfind(b"\n") + 1]
        if raw and not raw.endswith(b"\n"):
            cut = raw.rfind(b"\n") + 1
            print(f"hip-campaign: chunks.jsonl's last line is torn ({len(raw) - cut} bytes, no "
                  f"newline): dropped, and its chunk is run again: {raw[cut:][:200]!r}")
            os.truncate(path, cut)                                # CAMPAIGN-TORN-DROP
            self.note({"torn_line_dropped": raw[cut:].decode("utf-8", "replace")})
            raw = raw[:cut]
        ids = {f"{x.name}:{k}" for x in arms for k in x.ks}
        for no, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
            unread = False
            try:
                r = json.loads(line)
                cid = r["id"]
            except (ValueError, KeyError, TypeError):
                unread = True
            if unread: raise Stop(4, f"chunks.jsonl's line {no} does not parse: {line[:200]!r}")  # noqa: E701,E501 CAMPAIGN-PARSE-REFUSE
            w = f"chunks.jsonl names the chunk {cid} twice (lines {done.get(cid, {}).get('_line')} and {no})"
            if cid in done: raise Stop(4, w)                      # noqa: E701 CAMPAIGN-DUP-REFUSE
            w = f"chunks.jsonl's line {no} names {cid}, which is not in the plan"
            if cid not in ids: raise Stop(4, w)                   # noqa: E701 CAMPAIGN-FOREIGN-REFUSE
            r["_line"] = no
            done[cid] = r
        return done

    def lenient_chunks(self):
        """for the summary of a run refused before its chunks were read"""
        done = {}
        try:
            for line in (self.st / "chunks.jsonl").read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                    done.setdefault(r["id"], r)
                except (ValueError, KeyError, TypeError):
                    pass
        except OSError:
            pass
        return done

    def note(self, obj):
        obj = dict(obj, time=now_text())
        with open(self.st / "starts.jsonl", "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(obj, sort_keys=True) + "\n")

    def conduct(self):
        """The GPU's and the machine's state, read inside the lock"""
        if self.a.vendor == "nvidia":
            cmd = ["nvidia-smi", "--query-gpu=index,name,memory.used,utilization.gpu",
                   "--format=csv,noheader", "-i", str(self.a.device)]
            apps = ["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory",
                    "--format=csv,noheader"]
        else:
            cmd, apps = ["amd-smi", "process"], None
        parts = []
        for c in (cmd, apps, ["ps", "-eo", "pid,pcpu,etimes,comm", "--sort=-pcpu"]):
            if not c:
                continue
            try:
                out, _rc, _s = self.proc(c, dict(os.environ))
            except OSError as e:
                out = f"({c[0]}: {e.strerror})"
            parts.append(" | ".join(l.strip() for l in out.splitlines()[:6] if l.strip()))
        try:
            parts.append("load " + Path("/proc/loadavg").read_text().strip())
        except OSError:
            pass
        line = " || ".join(parts)
        print(f"hip-campaign: {now_text()} conduct: {line[:600]}")
        return line

    # -- one chunk
    def run_chunk(self, arm, k, sums, dev):
        rec = {"argv": [], "rc": [], "parts": {}}
        log = []

        def run(label, path, args, env, gpu=True, tool=True):
            """one process of the chunk; its command as [tool's name] + arguments;
            a tool's exit 0 or 1 is read by the chunk, anything else is a run
            that could not be made; a generator's anything but 0 is that too"""
            argv = self.argv0(path) + args
            out, rc, secs = self.proc(argv, env, gpu)
            rec["argv"].append([Path(path).name] + args)
            rec["rc"].append(rc)
            rec["parts"][label] = round(rec["parts"].get(label, 0) + secs, 3)
            pc = len(re.findall(r"^case \d+ ", out, re.M))
            kept = re.sub(r"^case \d+ .*\n", "", out, flags=re.M)
            log.append(f"$ {' '.join(argv)}\n{kept}" + (f"({pc} per-case lines, not kept)\n"
                                                         if pc else ""))
            w = (f"{label}: {Path(path).name} exited {rc} - a run that could not be made, not a "
                 f"red: {out.strip()[-300:]}")
            if rc is None or (rc != 0 and (rc != 1 or not tool)): raise Stop(2, w)  # noqa: E701 CAMPAIGN-EXIT2
            return out, rc

        base = k * arm.size
        fields, red = {}, None
        if arm.kind in "AB":
            if arm.kind == "A":
                args = ["diff", str(arm.size), str(arm.seed)] \
                    + (["--op", arm.op] if arm.op != "fma" else []) \
                    + ["--stream", arm.stream, "--format", arm.fmt, "--base", str(base)]
                out, rc = run("tool", self.tool("hip-fmadiff"), args, self.env(plant=self.plant))
                m = FX.search(out)
                if m:
                    fields = dict(zip(("format", "op", "stream", "cases", "base", "seed", "device",
                                       "differ", "first", "in", "generic", "fixed", "ms_gen",
                                       "ms_generic", "ms_fixed", "wall_tool", "plants",
                                       "verdict"), m.groups()))
                    fields["op"] = fields["op"] or "fma"
                    w = f"{arm.name}:{k}: hip-fmadiff ran on {fields['device']}, not the header's device ({dev})"
                    if not self.fx_device_ok(fields["device"], dev): raise Stop(2, w)  # noqa: E701 CAMPAIGN-FX-CHUNK-DEVICE
            else:
                args = ["diff", str(arm.size), str(arm.seed), "--op", arm.op, "--stream",
                        arm.stream, "--format", arm.fmt, "--base", str(base)]
                out, rc = run("tool", self.tool("hip-progdiff"), args,
                              self.env(info=True, plant=self.plant))
                m = PD.search(out)
                if m:
                    g = m.groups()
                    fields = dict(zip(("format", "op", "stream", "cases", "base", "seed"), g[:6]))
                    fields.update(differ=str(int(g[6]) + int(g[7]) + int(g[8]) + int(g[18])),
                                  first=g[9],
                                  generic=g[11], fixed=g[12], plants=g[19], verdict=g[20],
                                  ms_gen=g[13], ms_generic=g[14], ms_fixed=g[15], wall_tool=g[16])
                    fields["in"] = g[10]
                    dl = devlines(out)
                    tiers = sorted(re.search(r"; tier (\w+), ", l).group(1) for l in dl
                                   if re.search(r"; tier (\w+), ", l))
                    w = (f"{arm.name}:{k}: hip-progdiff's device lines are not one generic and one "
                         f"fixed handle of the header's device")
                    if [devpart(l) for l in dl] != [dev] * 2: raise Stop(2, w)  # noqa: E701 CAMPAIGN-PROGDIFF-DEVICE
                    if tiers != ["fixed", "generic"]: raise Stop(2, w)          # noqa: E701 CAMPAIGN-PROGDIFF-TIERS
            w = f"{arm.name}:{k}: exit 0 and no last line of the tool's form"
            if rc == 0 and not fields: raise Stop(2, w)                       # noqa: E701 CAMPAIGN-NO-LAST-LINE
            want = (arm.fmt, arm.op, arm.stream, str(arm.size), str(base), str(arm.seed))
            line = tuple(fields.get(x) for x in ("format", "op", "stream", "cases", "base", "seed"))
            w = f"{arm.name}:{k}: the tool's line is not this chunk's: {fields}"
            if fields and line != want: raise Stop(2, w)                      # noqa: E701 CAMPAIGN-CHUNK-LINE
            bad = False
            bad = rc != 0 or not fields or fields["verdict"] != "GREEN" or fields["differ"] != "0" or fields["generic"] != fields["fixed"]  # noqa: E501 CAMPAIGN-RED-STOP
            if bad:
                red = {"kind": "difference", "count": fields.get("differ")}
            elif base == 0:
                row = sums["fmadiff" if arm.kind == "A" else "progdiff"].get(
                    (arm.fmt, arm.stream, arm.op))
                if row and arm.seed == (PRE_SEED if arm.kind == "A" else 1):
                    fields["record"] = "the recorded sums" if (fields["in"], fields["generic"]) \
                        == row else "NOT the recorded sums"
                    if fields["record"] != "the recorded sums": red = {"kind": "record", "want": row}  # noqa: E701,E501 CAMPAIGN-RECORD
            cases = arm.size
        elif arm.kind == "C":
            cases, fields, red = self.chunk_c(arm, k, sums, dev, run)
        else:
            cases, fields, red = self.chunk_d(arm, k, sums, dev, run)
        rec["fields"], rec["cases"] = fields, cases
        rec["out"] = "".join(log)
        if red is not None: raise Stop(1, f"RED at {arm.name}:{k}", red=dict(red, arm=arm.name, arm_kind=arm.kind, k=k, fields=fields, rec=rec))  # noqa: E701,E501 CAMPAIGN-RED-RAISE
        return rec

    def corpus_runs(self, label_files, corpus, dev, run, kind):
        """hip-corpus over one corpus on each handle: {label: (sha, per-case)}"""
        got = {}
        for label, tier, res in label_files:
            o = corpus.parent / f"{corpus.stem}.{label}.out"
            args = ["sw" if tier is None else "hip:0", str(corpus), str(o)] + \
                (["--per-case"] if kind == "C" else []) + (["--resident"] if res else [])
            out, rc = run(label, self.tool("hip-corpus"), args,
                          self.env(tier=tier, info=tier is not None), gpu=tier is not None)
            if tier is not None:
                dl = devlines(out)
                w = f"hip-corpus {label}: its device lines are not the header's device at tier {tier}: {dl[:1]}"
                if not dl or any(devpart(l) != dev or f"; tier {tier}, " not in l for l in dl): raise Stop(2, w)  # noqa: E701,E501 CAMPAIGN-CORPUS-DEVICE
            pc = re.findall(r"^case (\d+) (.*): (sha256 [0-9a-f]{64}|refused, no output)$", out, re.M)
            got[label] = {"rc": rc, "sha": sha_file(o) if o.exists() else None, "out": o,
                          "cases": pc, "text": out}
        return got

    def chunk_c(self, arm, k, sums, dev, run):
        w = self.st / "work"
        w.mkdir(exist_ok=True)
        corpus = w / f"{arm.name}-{k}.bin"
        out, _rc = run("gen", self.a.python, ["-B", str(Path(__file__).resolve()), "fuzzgen",
                                              self.a.tree, arm.fmt, str(arm.seed + k),
                                              str(arm.size), str(corpus)],
                       self.env(), gpu=False, tool=False)
        unread = False
        try:
            g = json.loads(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            unread = True
        if unread: raise Stop(2, f"{arm.name}:{k}: the generator printed no result: {out.strip()[-300:]}")  # noqa: E701,E501 CAMPAIGN-GEN-RESULT
        hs = [("sw", None, False), ("generic", "generic", False), ("fixed", "fixed", False)]
        if k % 10 == 0: hs += [("generic-res", "generic", True), ("fixed-res", "fixed", True)]  # noqa: E701,E501 CAMPAIGN-RESIDENT
        got = self.corpus_runs(hs, corpus, dev, run, "C")
        f = {"cases": g["cases"], "aug_left_out": g["aug"], "input": g["sha256"],
             "outputs": {x: got[x]["sha"] for x in got}}
        f["lanes"] = int(re.search(r"programs: \d+ cases, (\d+) lanes", got["sw"]["text"]).group(1)) \
            if re.search(r"programs: \d+ cases, (\d+) lanes", got["sw"]["text"]) else None
        red = None
        sw = got["sw"]
        diff = []       # the next line is marked for the test: with it deleted no handle differs
        diff = [x for x in got if got[x]["sha"] != sw["sha"] or got[x]["rc"] != 0]  # CAMPAIGN-FUZZ-DIFF
        if diff:
            i = next((j for j, (p, q) in enumerate(zip(sw["cases"], got[diff[0]]["cases"]))
                      if p != q), None)
            red = {"kind": "difference", "handles": diff, "case": i}
            self.keep_c(arm, k, corpus, got, i)
        elif k == 0 and arm.seed == 17 and g["cases"] >= 200 and arm.fmt in sums["fuzz"]:
            raw, ob = corpus.read_bytes(), sw["out"].read_bytes()
            cs = seq_cases(raw)
            sl = seq_outputs(ob, cs)
            pin = hashlib.sha256(raw[:cs[199][1]]).hexdigest()
            pout = hashlib.sha256(ob[:sl[199][1]]).hexdigest() if sl else None
            f["record"] = ("the recorded sums" if (pin, pout) == sums["fuzz"][arm.fmt]
                           else "NOT the recorded sums")
            f["prefix200"] = [pin, pout]
            if f["record"] != "the recorded sums": red = {"kind": "record", "want": sums["fuzz"][arm.fmt]}  # noqa: E701,E501 CAMPAIGN-RECORD-FUZZ
        if red is None:
            for x in list(got.values()):
                x["out"].unlink(missing_ok=True)
            corpus.unlink(missing_ok=True)
        f["gen_seconds_inside"] = g["seconds"]
        return g["cases"], f, red

    def keep_c(self, arm, k, corpus, got, i):
        """the differing case as a one-case corpus and each handle's output of it"""
        raw = corpus.read_bytes()
        cs = seq_cases(raw)
        tag = f"{arm.name}-{k}"
        if i is None or i >= len(cs):
            return
        (self.st / f"case-{tag}.bin").write_bytes(raw[cs[i][0]:cs[i][1]])
        for lb, x in got.items():
            sl = seq_outputs(x["out"].read_bytes(), cs) if x["out"].exists() else None
            if sl:
                (self.st / f"case-{tag}.{lb}.out").write_bytes(
                    x["out"].read_bytes()[sl[i][0]:sl[i][1]])

    def chunk_d(self, arm, k, sums, dev, run):
        w = self.st / "work" / f"{arm.name}-{k}"
        w.mkdir(parents=True, exist_ok=True)
        out, _rc = run("gen", self.a.python,
                       ["-B", str(Path(self.a.tree) / "host" / "tests" / "fma_edge_corpus.py"),
                        str(w), "--format", arm.fmt, "--count", str(arm.size), "--seed",
                        str(arm.seed + k), "--jobs", "2"], self.env(), gpu=False, tool=False)
        m = re.search(rf"edge-{arm.fmt}\.bin sha256 ({HEX}); expect ({HEX})", out)
        if not m: raise Stop(2, f"{arm.name}:{k}: fma_edge_corpus.py gave no sums line")  # noqa: E701,E501 CAMPAIGN-EDGE-SUMS
        corpus = w / f"edge-{arm.fmt}.bin"
        got = self.corpus_runs([("fixed", "fixed", False)], corpus, dev, run, "D")["fixed"]
        f = {"cases": arm.size, "input": m.group(1), "expect": m.group(2), "output": got["sha"]}
        red = None
        differs = False     # the next line is marked for the test: with it deleted nothing differs
        differs = got["rc"] != 0 or got["sha"] != m.group(2)                # CAMPAIGN-EDGE-DIFF
        if differs:
            red = {"kind": "difference", "handles": ["fixed"]}
            self.keep_d(arm, k, corpus, got["out"])
        elif k == 0 and arm.seed == 20261120 and arm.size == 131250 and arm.fmt in sums["edge"]:
            f["record"] = ("the recorded sums" if (m.group(1), m.group(2)) == sums["edge"][arm.fmt]
                           else "NOT the recorded sums")
            if f["record"] != "the recorded sums": red = {"kind": "record", "want": sums["edge"][arm.fmt]}  # noqa: E701,E501 CAMPAIGN-EDGE-RECORD
        if red is None:
            for p in sorted(w.iterdir()):
                p.unlink()
            w.rmdir()
        return arm.size, f, red

    def keep_d(self, arm, k, corpus, outp):
        """the first eight cases whose d or flags are not the golden model's"""
        raw = corpus.read_bytes()
        fmt, esz, n = struct.unpack_from("<IIQ", raw, 8)
        a0 = 24
        want = raw[a0 + 3 * n * esz + n:]
        got = outp.read_bytes() if outp.exists() else b""
        lines = [f"{arm.name}:{k}: {n} cases of {esz} bytes; the cases whose d or flags differ"]
        for i in range(n):
            wd, wf = want[i * esz:(i + 1) * esz], want[n * esz + i]
            gd = got[i * esz:(i + 1) * esz]
            gf = got[n * esz + i] if len(got) > n * esz + i else None
            if gd != wd or gf != wf:
                ops = [raw[a0 + j * n * esz + i * esz:a0 + j * n * esz + (i + 1) * esz][::-1].hex()
                       for j in range(3)]
                lines.append(f"case {i} rnd {raw[a0 + 3 * n * esz + i]}: a {ops[0]} b {ops[1]} "
                             f"c {ops[2]}; golden d {wd[::-1].hex()} flags {wf:#04x}; "
                             f"got d {gd[::-1].hex()} flags {gf}")
                if len(lines) > 8:
                    break
        (self.st / f"case-{arm.name}-{k}.txt").write_bytes(("\n".join(lines) + "\n").encode())
        (self.st / f"case-{arm.name}-{k}.bin").write_bytes(raw)

    # -- a red: keep it, run its lane again alone, refuse every later start
    def keep_red(self, stop, dev):
        r = stop.red
        rec = r.pop("rec")
        arm, k = r["arm"], r["k"]
        tag = f"{arm}-{k}"
        r.update(argv=rec["argv"], rc=rec["rc"], output=rec["out"], device=dev, time=now_text())
        lanes = [int(x) for x in re.findall(r"^  DIFF lane (\d+)", rec["out"], re.M)]
        if lanes:
            a0 = rec["argv"][0]
            argv = self.argv0(self.tool(a0[0])) + ["diff", "1"] + a0[3:]
            bi = argv.index("--base")
            argv[bi + 1] = str(lanes[0])
            out, rc, _s = self.proc(argv, self.env(info=r["arm_kind"] == "B", plant=self.plant))
            again = re.search(r": generic and fixed differ on (\d+)", out)
            rep = True      # the next line is marked for the test: with it deleted every lane reproduces
            rep = rc == 1 and bool(again) and again.group(1) != "0"     # CAMPAIGN-LANE-ALONE
            r["lane_alone"] = {"argv": argv[len(self.argv0(self.tool(a0[0]))):], "rc": rc,
                               "reproduces": rep, "output": out}
            r["note"] = ("the tool keeps the first eight lanes it finds and prints three: more "
                         "may differ than are shown; the count is the tool's")
        text = f"{arm}:{k} ({r['kind']}): {json.dumps(r.get('fields'), sort_keys=True)}\n" + \
            "".join(d + "\n" for d in re.findall(r"^  DIFF .*(?:\n {5}.*){0,2}", rec["out"], re.M))
        cp = self.st / f"case-{tag}.txt"
        cp.write_bytes((cp.read_bytes() if cp.exists() else b"") + text.encode())  # CAMPAIGN-RED-CASE
        (self.st / "RED.json").write_text(json.dumps(r, indent=1, sort_keys=True) + "\n",
                                          encoding="utf-8")
        return lanes[0] if lanes else None

    # -- the record at every exit
    def summary(self, arms, done, code, why):
        lines = [f"hip_campaign.py summary, {now_text()}: exit {code} - {why}"]
        for x in arms:
            d = [done[f"{x.name}:{k}"] for k in x.ks if f"{x.name}:{k}" in done]
            secs = sum(r["wall"] for r in d)
            cases = sum(r["cases"] for r in d)
            lines.append(f"  {x.name}: {len(d)} of {len(x.ks)} chunks, {cases} cases, {secs:.1f} s")
            for r in d:
                rc = r["fields"].get("record")
                if rc:
                    lines.append(f"    {r['id']}: {rc}")
        (self.st / "summary.txt").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
        files = sorted(p for p in self.st.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
        (self.st / "SHA256SUMS").write_bytes("".join(
            f"{sha_file(p)}  {p.relative_to(self.st).as_posix()}\n" for p in files).encode("utf-8"))
        print("\n".join(lines))


def p95(xs):
    xs = sorted(xs)
    return xs[max(0, -(-95 * len(xs) // 100) - 1)]


def hours_left(arms, done):
    rows, tot = [], 0.0
    for x in arms:
        w = sorted(done[f"{x.name}:{k}"]["wall"] for k in x.ks if f"{x.name}:{k}" in done)
        left = sum(1 for k in x.ks if f"{x.name}:{k}" not in done)
        per = w[len(w) // 2] if w else x.est
        tot += left * per
        rows.append(f"  {x.name}: {len(x.ks) - left} done, {left} left, "
                    f"{'median' if w else 'estimated'} {per:.1f} s a chunk, {left * per / 3600:.2f} h")
    return rows, tot / 3600


def cmd_run(a):
    st = Path(a.state)
    st.mkdir(parents=True, exist_ok=True)
    c = Campaign(a)
    arms, done, code, why = [], {}, 4, "refused to start"
    try:
        plan_text = Path(a.plan).read_text(encoding="utf-8")
        arms = read_plan(plan_text)
        w = (f"{st / 'RED.json'} is there: a difference is on record, and no start is made "
             f"until the lead moves it aside by hand")
        if (st / "RED.json").exists(): raise Stop(4, w)           # noqa: E701 CAMPAIGN-RED-BLOCKS
        sums = read_sums(a.sums)
        idn = c.identity(arms)
        c.dev = idn["device"]
        hp = st / "campaign.json"
        if hp.exists():
            c.hold_header(json.loads(hp.read_text(encoding="utf-8")), idn, plan_text)
        done = c.read_chunks(arms)
        pre = c.preflight(sums, idn["device"])
        if not hp.exists():
            hdr = dict(idn, plan=plan_text, plant=c.plant, machine=socket.gethostname(),
                       start=now_text(), preflight=pre, vendor=a.vendor, device_index=a.device,
                       stage={"run": a.stage_run or "not given",
                              "verdict": a.stage_verdict or "not given"})
            hp.write_text(json.dumps(hdr, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        c.note({"start": True, "preflight": pre, "conduct": c.conduct(), "until": a.until})
        until = time.mktime(time.strptime(a.until, "%Y-%m-%d %H:%M")) if a.until else None
        sel = [x for x in arms if x.kind in a.arms and x.fmt in a.formats]
        rows, h = hours_left(sel, done)
        print("hip-campaign: start; " + f"{h:.2f} h left at the measured rate\n" + "\n".join(rows))
        (st / "out").mkdir(exist_ok=True)
        n = 0
        for arm, k in order(arms):
            cid = f"{arm.name}:{k}"
            skip = arm not in sel
            skip = skip or cid in done                                    # CAMPAIGN-RESUME-SKIP
            if skip:
                continue
            walls = [done[f"{arm.name}:{j}"]["wall"] for j in arm.ks if f"{arm.name}:{j}" in done]
            w = (f"the window ends at {a.until}, and {cid} would end past it "
                 f"({'by the p95 of its arm' if walls else 'by its estimate'})")
            est = arm.est
            est = p95(walls) if walls else est                            # CAMPAIGN-WINDOW-P95
            if until and time.time() + est > until: raise Stop(3, w)      # noqa: E701 CAMPAIGN-WINDOW
            if n and n % 100 == 0:
                c.note({"conduct": c.conduct(), "after": n})
            t0 = time.monotonic()
            rec = c.run_chunk(arm, k, sums, idn["device"])
            n += 1
            outp = st / "out" / f"{cid.replace(':', '-')}.txt"
            outp.write_bytes(rec.pop("out").encode("utf-8"))
            try:
                load = Path("/proc/loadavg").read_text().split()[0]
            except OSError:
                load = None
            # wall: the chunk's processes; elapsed: the chunk whole, its sums and checks too
            rec.update(id=cid, arm=arm.name, k=k, kind=arm.kind, time=now_text(), load=load,
                       wall=round(sum(rec["parts"].values()), 3), out_sha256=sha_file(outp),
                       elapsed=round(time.monotonic() - t0, 3))
            with open(st / "chunks.jsonl", "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(rec, sort_keys=True) + "\n")
                f.flush()
                os.fsync(f.fileno())
            done[cid] = rec
            print(f"hip-campaign: {now_text()} {cid} green, {rec['wall']:.1f} s")
        left = sum(1 for x in arms for k in x.ks if f"{x.name}:{k}" not in done)
        code, why = 0, (f"the selection is done, every chunk green; {left} chunks of other arms "
                        f"left" if left else "the plan is done, every chunk green")
    except Stop as s:
        code, why = s.code, s.why
        if s.red is not None:
            lane = c.keep_red(s, c.dev)
            why = (f"RED: arm {s.red['arm']}, chunk {s.red['k']}, "
                   f"{'lane ' + str(lane) if lane is not None else s.red['kind']}: {s.why}; "
                   f"RED.json and the case kept; every later start refuses until RED.json is "
                   f"moved aside")
    except KeyboardInterrupt:
        code, why = 3, "interrupted: the chunk in flight leaves no line and runs again whole"
    except Exception as e:                  # the harness's own fault: never a red (exit 1)
        import traceback
        traceback.print_exc()
        code, why = 2, f"the harness failed, not a red: {e!r}"   # CAMPAIGN-HARNESS-FAULT
    if arms and not done:
        done = c.lenient_chunks()
    if arms:
        rows, h = hours_left([x for x in arms if x.kind in a.arms and x.fmt in a.formats], done)
        print("hip-campaign: end; " + f"{h:.2f} h left at the measured rate\n" + "\n".join(rows))
        c.summary(arms, done, code, why)
    print(f"hip-campaign: exit {code}: {why}")
    return code


def cmd_status(a):
    st = Path(a.state)
    hdr = json.loads((st / "campaign.json").read_text(encoding="utf-8"))
    arms = read_plan(hdr["plan"])
    c = Campaign(argparse.Namespace(state=a.state, plant=None))
    done = c.read_chunks(arms, fix=False)
    rows, h = hours_left(arms, done)
    print(f"{st}: {sum(len(x.ks) for x in arms)} chunks, {len(done)} done; {h:.2f} h left at the "
          f"measured rate" + ("; RED.json is there" if (st / "RED.json").exists() else ""))
    print("\n".join(rows))
    return 0


def cmd_compare(a):
    """every chunk run more than once, in one state or across states (a far
    chunk again, the other GPU): the same sums each time"""
    seen, bad, n = {}, 0, 0
    for s in a.states:
        for line in (Path(s) / "chunks.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            f = r["fields"]
            key = (r["kind"], f.get("format"), f.get("op"), f.get("stream"), f.get("seed"),
                   f.get("base"), f.get("cases"), r["id"].split(":")[0] if r["kind"] in "CD"
                   else "", r["k"] if r["kind"] in "CD" else "")
            val = {x: f.get(x) for x in ("in", "generic", "fixed", "differ", "input", "outputs",
                                         "expect", "output")}
            seen.setdefault(key, []).append((s, r["id"], val))
    for key, v in sorted(seen.items(), key=lambda t: str(t[0])):
        if len(v) < 2:
            continue
        n += 1
        same = all(x[2] == v[0][2] for x in v)
        bad += not same                                           # CAMPAIGN-COMPARE
        print(f"{'same' if same else 'DIFFER'}: {v[0][1]} in {len(v)} runs ({', '.join(x[0] for x in v)})")
    print(f"compare: {n} chunks run more than once, {bad} differing")
    return 1 if bad else 0


def cmd_fuzzgen(a):
    """arm C's generator: gen_programs.fuzz_cases imported from the tree"""
    t0 = time.monotonic()
    sys.path.insert(0, str(Path(a.tree) / "docs" / "studies" / "gpu-a"))
    import gen_programs as gp
    cases, aug, _ctrl = gp.fuzz_cases(gp.FORMATS[a.format], a.seed, a.count)
    blob = b"".join(cases)
    Path(a.out).write_bytes(blob)
    print(json.dumps({"cases": len(cases), "aug": aug, "sha256": hashlib.sha256(blob).hexdigest(),
                      "seconds": round(time.monotonic() - t0, 3)}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("plan")
    p.add_argument("out")
    p.add_argument("--preset", choices=("full", "sample", "sustained", "plant"), required=True)
    p.add_argument("--arms", default="A,B,C,D")
    p.add_argument("--formats", default="fp256,fp128")
    p = sp.add_parser("run")
    p.add_argument("state")
    for x in ("--plan", "--tree", "--tools", "--plant-tools", "--sums"):
        p.add_argument(x, required=True)
    p.add_argument("--vendor", choices=("nvidia", "amd"), required=True)
    p.add_argument("--device", type=int, required=True)
    p.add_argument("--arms", default="A,B,C,D")
    p.add_argument("--formats", default="fp256,fp128")
    p.add_argument("--lock")
    p.add_argument("--until")
    p.add_argument("--stage-run")
    p.add_argument("--stage-verdict")
    p.add_argument("--plant")
    p.add_argument("--python", default=sys.executable)
    p.add_argument("--git", default="git")
    p.add_argument("--ldd", default="ldd")
    p.add_argument("--timeout", type=float, default=900)
    p = sp.add_parser("status")
    p.add_argument("state")
    p = sp.add_parser("compare")
    p.add_argument("states", nargs="+")
    p = sp.add_parser("fuzzgen")
    p.add_argument("tree")
    p.add_argument("format", choices=FMTS)
    p.add_argument("seed", type=int)
    p.add_argument("count", type=int)
    p.add_argument("out")
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        Path(a.out).write_bytes(make_plan(a.preset, a.arms.split(","),
                                          a.formats.split(",")).encode("utf-8"))
        print(Path(a.out).read_text(encoding="utf-8"), end="")
        return 0
    if a.cmd == "run":
        a.arms, a.formats = a.arms.split(","), a.formats.split(",")
        bad = False     # the next line is marked for the test: with it deleted any --until passes
        bad = bool(a.until) and not re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", a.until)  # CAMPAIGN-UNTIL
        if bad:
            print("hip-campaign: --until is 'YYYY-MM-DD HH:MM'")
            return 4
        signal.signal(signal.SIGTERM, signal.default_int_handler)
        return cmd_run(a)
    return {"status": cmd_status, "compare": cmd_compare, "fuzzgen": cmd_fuzzgen}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
