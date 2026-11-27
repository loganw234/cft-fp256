# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
"""The larger runs of parcels E1, MB1 and MB2: the checks of test_mathlib.py at
sizes the golden stage does not run, as a script, for exp, exp2, expm1, log,
log2 and log1p.

    python python/tests/mathlib_runs.py pools   [--fn exp2] [--formats fp64]
        [--seq] [--edges]
    python python/tests/mathlib_runs.py lanes   --fn expm1 --format fp64
        --n 5000 --seed 3
    python python/tests/mathlib_runs.py bound   --fn exp2 --format fp64
        --random 2000 --weighted 2000
    python python/tests/mathlib_runs.py budget  --fn expm1 --format fp64
        --unit 300 --weighted 300
    python python/tests/mathlib_runs.py rate    --fn exp2 --format fp64
        --n 20000 --attrs rne,rtz [--statistics 18] [--alpha 0.001]
    python python/tests/mathlib_runs.py rategeom --fn log --format fp64
        --n 20000 --seeds 101-160
    python python/tests/mathlib_runs.py family  [--fn expm1] [--format fp64]
        [--centres 0]
    python python/tests/mathlib_runs.py sweep   --fn expm1 --format fp32
        --lo -0.3 --hi 0.3 --stride 1 --shard 0/36
    python python/tests/mathlib_runs.py family  --write | --check
    python python/tests/mathlib_runs.py live
    python python/tests/mathlib_runs.py reduction [--formats fp64,fp128,fp256]
        [--n 100000] [--seed 1] [--edge-width 8] [--halves-step 1] [--quick]
    python python/tests/mathlib_runs.py reduction-tw [--n 1000] [--seed 7]
        [--no-halves] [--quick]
    python python/tests/mathlib_runs.py pow-pools [--fn pow,powr]
        [--formats fp64,fp128,fp256] [--attrs rne,rtz,rdn,rup,rmm] [--seq]
        [--step N] [--lanes N] [--seed 1] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py pow-bound [--fn pow,powr]
        [--formats fp64,fp128,fp256] [--attrs rne] [--n N] [--seed 121]
        [--guard G] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py pow-budget [--fn pow,powr,pown,rootn,
        compound] [--formats fp64,fp128,fp256] [--regions a,b] [--n N]
        [--seed S] [--plant NAME] [--set desktop|box|reference]
        [--ns 3,-3|pool] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py pow-rate [--fn pow,powr,pown,rootn,
        compound] [--formats fp64,fp128,fp256] [--attrs rne,rtz]
        [--regions a,b] [--n N] [--seed S] [--shift K] [--statistics K]
        [--alpha A] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py pow-family [--fn pow,powr,pown,rootn,
        compound] [--formats fp64,fp128,fp256] [--attrs rne,rtz,rdn,rup,rmm]
        [--census] [--write | --check] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py trig-pools [--fn sin,cos,tan]
        [--formats fp64,fp128,fp256,fp32] [--attrs rne,rtz,rdn,rup,rmm] [--seq]
        [--step N] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py trig-bound [--fn sin,cos,tan]
        [--formats fp64,fp128,fp256,fp32] [--attrs rne] [--n N] [--seed 121]
        [--guard G] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py trig-budget [--fn sin,cos,tan]
        [--formats fp64,fp128,fp256,fp32]
        [--regions edge,near,zero,small,random[,quad]]
        [--n N] [--seed 121] [--attrs-step K | --no-attrs] [--guard G]
        [--quick] [--out PATH]
    python python/tests/mathlib_runs.py trig-rate [--fn sin,cos,tan]
        [--formats fp64,fp128,fp256,fp32] [--attrs rne,rtz] [--n N] [--seed 7]
        [--statistics K] [--alpha A] [--sigmas S] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py trig-family [--fn sin,cos,tan]
        [--formats fp64,fp128,fp256,fp32] [--attrs rne,rtz,rdn,rup,rmm]
        [--centres N] [--jmax J] [--quick] [--out PATH] | --write | --check
    python python/tests/mathlib_runs.py inv-pools [--fn atan,atan2]
        [--formats fp64,fp128,fp256,fp32] [--attrs rne,rtz,rdn,rup,rmm] [--seq]
        [--step N] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py inv-bound [--fn atan,atan2]
        [--formats fp64,fp128,fp256,fp32] [--attrs rne] [--n N] [--seed 121]
        [--guard G] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py inv-corner [--fn atan2]
        [--formats fp64,fp128,fp256] [--attrs rne,rtz,rdn,rup,rmm] [--n N]
        [--seed 101] [--seq] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py inv-budget [--fn atan,asin,acos,atan2]
        [--formats fp64,fp128,fp256] [--regions random,edge,big,small,diag]
        [--n N] [--seed 121] [--quick] [--out PATH]
    python python/tests/mathlib_runs.py inv-rate [--fn atan,asin,acos,atan2]
        [--formats fp64,fp128,fp256] [--attrs rne,rtz] [--regions random,edge]
        [--n N] [--seed 7] [--statistics K] [--alpha A] [--sigmas S]
        [--quick] [--out PATH]
    python python/tests/mathlib_runs.py inv-family [--fn atan,asin,acos,atan2]
        [--formats fp64,fp128,fp256] [--attrs rne,rtz,rdn,rup,rmm]
        [--centres N] [--quick] [--out PATH] | --write | --check
    python python/tests/mathlib_runs.py all     [--scale 1]

--fn is a list of exp, exp2, expm1, log, log2 and log1p (all six by default).
Each command
prints what it ran and what it measured, then a line "RESULT: ok" or
"RESULT: N findings" and exits 0 or 1. Pure Python, one process, one core:
the lanes are softfloat.compute one instruction at a time (about 1 ms a lane
at fp64 and 2 ms at fp256), the references mpmath and transcend.py. Every
sample is a function of --seed, so a run can be repeated.

  pools    the transcend pools through each fragment, with --edges the
           routine's edge pool as well, and with --seq through seq.py as a
           stand-alone program (every format, fp32 included: the scheduled
           fragments fit its 32 registers)
  lanes    random arguments with every bit random, and the weighted
           sampler's, through each fragment against transcend
  bound    |V - mpmath| / Bv over random arguments with every bit random,
           over the places each path's reduced argument is largest (expm1's
           first clamped k among them), over the weighted sampler and over x
           uniform on [-1, 1] (expm1's cancelling cells n = +-1 are there):
           the largest ratio found, a lower bound on the true worst
  budget   verifier-VM1b's first-order budget over the same regions: the
           bound it states, which the true worst cannot pass
           (mathlib_budget); fp64, fp128 and fp256 only
  rate     the mark-rate law with the bound inflated to G' = 6: each cell's
           count of marks against the SAMPLE'S OWN expectation (the sum of
           2^-G' m_V over its lanes, m_V the significand of the lane's true
           value), judged by its exact two-sided tail, and the cells of the
           run judged together: a cell is flagged when its tail is under
           alpha / K, K the independent statistics of the run (two a routine
           and format: rtz, rdn and rup mark the same lanes, rne and rmm the
           same), so that a run with nothing wrong is flagged with probability
           at most alpha (--alpha, 0.1%). --statistics K names the run's K
           when the run is several processes (the default is this process's
           own); --sigmas N is the plain N-sigma line, no multiplicity. A
           last line gives the run's smallest tail
  rategeom the same law without the fragment: for each seed of --seeds
           (a-b, inclusive) and each routine and format, the counts of marks
           the true-value geometry gives each class (directed, nearest), their
           z and exact tails, and how many of the seeds' runs the rule would
           have flagged against how many the law says it flags: the rule's
           false-alarm rate, measured; and per statistic the mean and
           variance of z over the seeds, which the law says are 0 and 1
  sweep    the bound over EVERY float of a range (--lo, --hi, decimal
           numbers, exact), every --stride-th of them, shard i of n of
           those (--shard i/n, so n processes cover the range): the largest
           ratio found and where, for the lead's box. A range of 2^23 floats
           (one binade) costs about 2 ms a lane at fp32 and fp64. The walk
           is of the lanes the stride and shard take (the arithmetic
           progression H.sweep_keys), not of every float of the range as it
           was before parcel MB2: one fp64 binade (2^52 floats) at stride
           2^30 is 2^22 lanes and begins at once, where the walk of every
           float would not have ended in years
  family   the committed windows (mathlib_family): every centre, its
           neighbours inside and outside, the census arguments that are
           not centres and, at fp128 and fp256, the deep arguments below
           the census (exp, expm1); exp2's lack of a family
  live     the live-value count of each fragment in the design's order and
           scheduled, that the reorder is a permutation (the digest of the
           dataflow graph), the lanes equal, and each fragment on seq.py
  reduction  the trigonometric reduction of parcel M2G1
           (mathlib.build_reduction, python/tests/test_mathlib_reduction.py's
           checks) at fp64, fp128 and fp256 by default: --n random arguments a
           format (exponent uniform over the range, every significand bit
           random, both signs), every power of two of the range, the products'
           binade edges widened to --edge-width significands either side, the
           floats next to the odd multiples of pi/4 in every --halves-step-th
           binade, the pools and the deepest cancellations; each lane against
           |x| 2/pi in exact rationals from host/src/mp_2opi.h (r's relative
           error under 2^-(p+G+3), the quadrant, the cushion past pi/4) and
           every claim of the build audited. Prints, a format, the lanes, r's
           largest error in units of 2^-(p+G), the largest overshoot past
           pi/4 against the computed bound, and the audit's tally. --quick
           takes every 16th power of two and leaves out the study's own
           families (the golden stage's smoke run). Not part of `all`
  reduction-tw  fp32's triple-word reduction of parcel M2F1
           (mathlib.build_reduction(FP32), G = 40; python/tests/
           test_mathlib_reduction_tw.py's checks) over the model's reduce mode's
           five families (docs/studies/m2/tw32_run.py, 14,021 arguments):
           --n random, bucket-edge, power-of-two and pool arguments (the
           study's redcheck, seed --seed), the products' binade edges, 2,000
           floats within 3 ulps of odd multiples of pi/4 of random size, the
           quadrant boundaries from k = 0, and the floats next to the odd
           multiples of pi/4 in every binade, which needs numpy (without it
           that family is skipped and said so). Per family and in total: r's
           largest relative error in units of 2^-(p+G), quadrants off, the
           audit's failures, the largest overshoot past pi/4 against the
           computed bound. --quick: --n 100 and every 20th lane. Not part of
           `all`
  trig-pools  sin, cos and tan (parcel M2G2a; mathlib.fragment at fp64, fp128
           and fp256, and at fp32, the triple word, parcel M2F2; python/tests/
           mathlib_trig_harness.py's checks): the whole radian pools (4,408,
           620 and 614 arguments, and 760 at fp32) through every
           configuration, every unmarked lane equal to transcend.py in bits
           and flag word, every past-range lane marked, every other mark on
           the committed list; with --seq each fragment as a stand-alone
           program on seq.py and as the compiled shape (QUIET, the body,
           ENDQUIET, RAISE) over the same lanes. --step N: every Nth lane of the
           pools (1: all). --quick: --step 8, and fp128 under rne and rtz where
           --formats and --attrs are not given (the golden stage's smoke
           run). Not part of `all`
  inv-pools  atan, asin, acos and atan2 (parcel M4G1 builds atan, M4G3
           atan2; the others join as they are built: --fn defaults to every
           function python/tests/mathlib_inv_harness.py has a pool for; at
           --formats fp32, the triple word, all four are built, parcels M4F1
           (atan) and M4F2 (the others): a function the triple word lacks is
           refused by name; fp32 is never a default; atan2's marks at fp32 are
           the harness's POOL_MARKS_TW): the
           pool (atan's unary: the stage's trig_pool, the vector sets' and
           test_transcend's brute pool, 333, 285 and 285 arguments at fp64,
           fp128 and fp256; atan2's PAIRS (y, x): the stage's atan2_pairs, the
           vector sets' and the brute pool's 9 x 9, 527, 479 and 479) through
           every configuration, each lane equal to transcend.py in bits and
           flag word or marked and on INV_POOL_MARKS; with --seq the fragment
           as a program on seq.py (y in r0, x in r1) and as the compiled shape
           over the same lanes. MEASURED at full size (atan, 15 configurations, one process,
           unniced, the desktop shared with other parcels and its load not
           measured): 11 s without --seq (peak memory 50 MB), 36 s with it
           (51 MB); --step 8 and --quick take less. atan2's full-size time
           is given in the entry of docs/VALIDATION.md. No code changes for
           asin or acos: the lanes, pools and tables come from the harness
           by function
  inv-bound  the same functions: |V - f(x)| / Bv under 1, mpmath at 4p + 200
           bits, at --n placed points of each of the function's regions
           (python/tests/mathlib_inv_harness.REGIONS_BY_FN: atan's edge, big,
           small and random, atan2's those and the diagonal, diag; a seed each
           from --seed on) of each format (3,000 a region at fp64 and 1,000 at
           fp128 and fp256 by default), each lane also against
           transcend.py; a lane of atan2 is a pair (y, x). The largest is a sampled lower bound. MEASURED at full
           size (atan, the defaults: 3,000 points a region at fp64, 1,000 at
           fp128 and fp256, rne; one process, unniced, the desktop shared and
           its load not measured): 93 s, peak memory 51 MB, RESULT: ok;
           --quick is 12 points a region. At --formats fp32 (the triple word,
           parcels M4F1 and M4F2; 20,000 points a region by default, the
           study's sample on the box) V is the sum of three words. atan2's
           full-size time is in the entry of docs/VALIDATION.md. No code
           changes for asin or acos
  inv-corner  atan2 (parcel M4G3; the study's corner.py): the region `tinyn`,
           send-back 1's corner, a tiny or subnormal |y| against a larger |x|
           that no pool reaches, --n sampled pairs (2,000 at fp64, 500 at fp128,
           300 at fp256 and, with --formats fp32, the triple word, parcel
           M4F2's, 1,000 by default, seed --seed 101) of each format under
           --attrs (all five by default): every unmarked lane equal to
           transcend.py in bits and flag word, and under rne every unmarked lane
           with y not zero and flag word exactly inexact within its bound
           (|V - f| / Bv under 1, mpmath at 4p + 200 bits, Bv not zero); with
           --seq the same lanes on seq.py equal to evaluate(). Prints per
           configuration the lanes, those marked and wrong, the largest
           |V - f| / Bv over the lanes tested and the lanes whose Bv
           underflowed. --quick: 12 lanes, fp128 under rne and rtz by
           default. Not part of `all`
  inv-budget  atan, asin, acos and atan2 (parcel M4G4; the study's 3.2): the
           first-order budget of mathlib_inv_budget over the harness's placed
           regions (REGIONS_BY_FN: random, edge, big, small and, for asin,
           acos and atan2, diag), --n lanes a region (12,000 at fp64 and
           3,000 at fp128 and fp256 by default, the study's box sizes; seed
           --seed 121 and one more each region). The lanes are END-WEIGHTED
           as M1's were: the edge region puts them at the table's cell ends
           (t within 64/2^16 of each cell's edge, +-2 ulps), big and small at
           the exponent ends, the diagonal beside the swap. Per cell: the
           main-path lanes, the instructions that round, the largest error
           and method error, the capacities, the BOUND and its residual, the
           sampled worst of inv-bound's check on the same lanes, and THE
           CELL'S FIGURE, the largest of the bound, the bound with its
           residual and the sampled worst, called which of them it is (a
           budget bounds its own sample and a sampled worst is a lower
           bound). A figure past the B of the families' thresholds
           (mathlib_inv_family.THRESHOLD_B) is a finding. The attributes' leg
           runs on the first 60 lanes. --quick: 100 lanes a region, fp128 only. Not
           part of `all`
  inv-rate  the same four (parcel M4G4; the study's 3.4): the mark-rate law
           with the bound inflated to G' = 6, --n lanes of each --regions
           (random and edge) at --attrs (rne and rtz; 50,000 at fp64 and
           20,000 at fp128 and fp256 by default), seed --seed 7. The cell is
           judged on its UNCROWDED distinct lanes by the exact two-sided tail
           of their count against each lane's own 2^-G' m (the flag rule of
           rate is --statistics, --alpha, --sigmas); the lanes whose true
           value is within an ulp of pi/4, pi/2, 3pi/4 or pi are judged
           apart (a finding only for more marks than the law allows); the
           repeats of the edge region are said (the multiplicity's
           inflation of sigma). --quick: 200 lanes, fp128 only. Not part of
           `all`
  inv-family  the same four (parcel M4G4; the study's 3.5): per cell the
           thresholds B gives, the committed STRUCT lanes' d, the study's
           census at its sizes (tiny, near, near1, ratio, diag) against its
           counts, every listed centre with its neighbours, the ratio
           family, the claims of zero and the deep arguments, the windows'
           exact edges, and the pools' committed marks held to the theory.
           --write regenerates mathlib_inv_family.INV_FAMILY from the
           theory; --check holds the committed list to a fresh generation.
           --quick: --centres 6, fp128 under rne and rtz. Not part of `all`
  trig-bound  sin, cos and tan: |V - f(x)| / Bv under 1, mpmath at 4p + 200
           bits, at --n placed points of each of the study's five regions
           (edge, near, zero, small, random; a seed each from --seed on) of
           each format (12,000 at fp64 and fp32 and 3,000 at fp128 and fp256
           by default, the study's box sizes), under --attrs (rne by default,
           the study's budgets), each lane also against transcend.py. The
           largest is a sampled lower bound. --quick: 12 points a region and
           fp128 only. Not part of `all`
  trig-budget  the first-order budget of sin, cos and tan (parcel M2G2b;
           python/tests/mathlib_trig_budget.py, the study's 3.2): the bound it
           states, M's largest value plus the rounding instructions' largest
           capacities in units of Bv, which the true worst cannot pass and which
           must be under 1, at --n lanes of each of the study's five regions
           (edge, near, zero, small, random; seeds --seed + 0, 1, 4, 2, 3: the
           study's 21, 22, 25, 23, 24, and its box runs' 121 to 125) of each
           format (12,000 at fp64 and fp32 and 3,000 at fp128 and fp256 by
           default) and, at fp32 only, the sixth of parcel M2X's tw32_box.sh,
           `quad` (seed --seed + 5, 126: the floats next to the odd multiples
           of pi/4 from k = 0, in every binade, needs numpy; the default regions
           at fp32 are all six), rne; no sampled lane's error past
           its bound; the residual stated beside it; and V bit-identical across
           the five attributes on every --attrs-step-th lane (1: every one),
           so that the rne budget is every attribute's. --quick: 12 lanes a
           region and fp128 only. Not part of `all`
  trig-rate  the mark-rate law of sin, cos and tan (parcel M2G2b): the bound
           inflated to G' = 6, --n lanes of the random region (50,000 at fp64
           and fp32 and 20,000 at fp128 and fp256 by default, seed --seed),
           each cell's
           count of marks against the sample's own expectation, judged by its
           exact two-sided tail, the cells of the run as the independent
           statistics they hold (--statistics K names the run's K when the run
           is several processes), every unmarked lane right and every marked
           guess right; under --attrs (rne and rtz by default). These cells are
           a family of their own, never added to test_mathlib.py's 90. --quick:
           400 lanes and fp128 only. Not part of `all`
  trig-family  the structured families of sin, cos and tan (parcel M2G2b;
           python/tests/mathlib_trig_family.py, the study's 3.5), wider than the
           golden stage's: for each format, function and attribute (all five
           by default) the census counts (the tiny family and the minimisers'
           neighbours equal the study's tables), every committed centre with
           its neighbours inside and outside its window and the deep arguments
           beyond the committed sample (--centres N: at most this many centres
           a cell, spread over the list; 0: all), the windows' exact edges
           (up to 40 centres a cell) and the study's three measured windows
           at fp64, and with --jmax J the minimisers' neighbours out to |j| = J
           (the study's 3.5: "the window beyond |j| = 4 is not measured"),
           each classified by the theory. --write regenerates the committed list
           (mathlib_trig_family.TRIG_FAMILY), --check holds it to the theory.
           --quick: --centres 6, fp128 only. Not part of `all`
  The trig commands take --out PATH, which writes the output there and
  REFUSES a path that exists, and end with their peak memory.
  all      a standard run of each, at modest sizes (--scale multiplies them)
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import mathlib_budget as B  # noqa: E402
import mathlib_family as F  # noqa: E402
import mathlib_harness as H  # noqa: E402
from cft_golden import mathlib as ml  # noqa: E402
from cft_golden import routines  # noqa: E402
from cft_golden import softfloat as sf  # noqa: E402

BY_NAME = {f.name: f for f in H.FORMATS}
RND_BY_NAME = {v: k for k, v in sf.RND_NAMES.items()}
T0 = time.perf_counter()
FINDINGS = []


OUT = None                              # --out's file, where a command opens one


def say(msg):
    line = f"[{time.perf_counter() - T0:7.1f}s] {msg}"
    print(line, flush=True)
    if OUT is not None:
        OUT.write(line + "\n")
        OUT.flush()


def note(findings):
    for s in findings:
        FINDINGS.append(s)
        print("   FINDING:", s, flush=True)
        if OUT is not None:
            OUT.write(f"   FINDING: {s}\n")
            OUT.flush()


def open_out(path):
    """--out: the file every line is written to as well, created EXCLUSIVELY:
    a path that exists is refused, before any work, so that a run never
    overwrites an earlier one's record."""
    global OUT
    if path is None:
        return
    try:
        OUT = open(path, "x", encoding="utf-8", newline="\n")
    except FileExistsError:
        raise SystemExit(f"--out {path}: the file exists; refusing to "
                         f"overwrite it")


def peak_memory_mb():
    """This process's peak resident memory in MB (resource on Linux, the
    peak working set through ctypes on Windows), or None."""
    try:
        import resource
        kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return kb / 1024 if sys.platform != "darwin" else kb / 1048576
    except ImportError:
        pass
    try:
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]
        c = Counters()
        c.cb = ctypes.sizeof(c)
        kernel, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),
                                          ctypes.byref(c), c.cb):
            return None
        return c.PeakWorkingSetSize / 1048576
    except (AttributeError, OSError, ImportError):
        return None


def formats_of(arg, default):
    return [BY_NAME[n] for n in (arg.split(",") if arg else default)]


def attrs_of(arg):
    return [RND_BY_NAME[n] for n in arg.split(",")] if arg else \
        list(sf.RND_MODES)


def fns_of(arg):
    names = arg.split(",") if arg else list(ml.NAMES)
    for n in names:
        if n not in ml.NAMES:
            raise SystemExit(f"--fn {n!r}: one of {', '.join(ml.NAMES)}")
    return names


# ---- the commands -----------------------------------------------------------

def cmd_pools(a):
    for fn in fns_of(a.fn):
        for fmt in formats_of(a.formats, [f.name for f in H.FORMATS]):
            for rnd in attrs_of(a.attrs):
                f = ml.fragment(fn, fmt, rnd)
                out, t = H.check_pools(f)
                note(out)
                line = (f"pools {fn} {fmt.name} {sf.RND_NAMES[rnd]}: {t.n} "
                        f"lanes, {len(t.marked)} marked (guess right "
                        f"{t.marked_right}), {len(t.wrong)} wrong unmarked; "
                        f"{len(f)} instructions, {f.live_max()} live")
                if a.edges:
                    out, te = H.check_edges(f)
                    note(out)
                    line += (f"; edge pool {te.n} lanes, {len(te.marked)} "
                             f"marked (guess right {te.marked_right}), "
                             f"{len(te.wrong)} wrong")
                if a.seq:
                    xs = sorted(set(H.pools(fmt)) | (set(H.edge_pool(fmt, fn))
                                                     if a.edges else set()))
                    out, ts = H.check_seq(f, xs)
                    note(out)
                    line += f"; seq.py {ts.n} lanes, {len(ts.wrong)} wrong"
                say(line)


def cmd_lanes(a):
    for fn in fns_of(a.fn):
        for fmt in formats_of(a.format, [f.name for f in H.FORMATS]):
            for rnd in attrs_of(a.attrs):
                f = ml.fragment(fn, fmt, rnd)
                out, t = H.check_random_lanes(f, a.n, a.seed)
                note(out)
                say(f"lanes {fn} {fmt.name} {sf.RND_NAMES[rnd]}: {t.n} random "
                    f"and weighted lanes, {len(t.marked)} marked, "
                    f"{len(t.wrong)} wrong unmarked, {len(t.guess_wrong)} "
                    f"wrong guesses")


def cmd_bound(a):
    for fn in fns_of(a.fn):
        for fmt in formats_of(a.format, ["fp64"]):
            b = ml.build(fn, fmt, sf.RND_RNE, guard=a.guard)
            for label, xs in (("random", H.random_main(fmt, a.random, a.seed,
                                                       fn)),
                              ("placed", H.placed(fmt, fn)),
                              ("weighted", H.weighted(fmt, a.weighted, a.seed,
                                                      fn)),
                              ("unit", H.uniform_unit(fmt, a.weighted,
                                                      a.seed, fn))):
                out, (worst, n) = H.check_bound(b, xs, label)
                note(out)
                say(f"bound {fn} {fmt.name} {label}: {n} lanes, largest "
                    f"|V - {fn}| / Bv = 2^{worst:+.2f}")


def cmd_sweep(a):
    from fractions import Fraction
    i, n = (int(v) for v in a.shard.split("/"))
    for fn in fns_of(a.fn):
        for fmt in formats_of(a.format, ["fp32"]):
            b = ml.build(fn, fmt, sf.RND_RNE, guard=a.guard)
            worst, where, lanes, main = -1e9, None, 0, 0
            for key in H.sweep_keys(fmt, Fraction(a.lo), Fraction(a.hi),
                                    a.stride, (i, n)):
                x = H.key_encoding(fmt, key)
                lanes += 1
                if not H.in_main(fmt, x, fn):
                    continue
                main += 1
                r = H.bound_log2(b, x)
                if r is not None and r > worst:
                    worst, where = r, x
                if r is not None and r >= 0:
                    note([f"bound: {fn} {fmt.name} {hex(x)} is past the "
                          f"bound at 2^{r:+.2f} of Bv"])
            say(f"sweep {fn} {fmt.name} [{a.lo}, {a.hi}] stride {a.stride} "
                f"shard {a.shard}: {lanes} floats, {main} on the main path, "
                f"largest |V - {fn}| / Bv = 2^{worst:+.2f}"
                + (f" at {hex(where)} = "
                   f"{float(ml._dec(fmt, where))!r}" if where is not None
                   else ""))


def cmd_budget(a):
    for fn in fns_of(a.fn):
        for fmt in formats_of(a.format, ["fp64", "fp128", "fp256"]):
            G = ml.GUARD[fmt.name] if a.guard is None else a.guard
            b = ml.build(fn, fmt, sf.RND_RNE, guard=G)
            bud = B.Budget(b)
            regions = (
                ("x in [-1, 1]" if fn in H.EXP_FUNCS else
                 "the cancelling cells",
                 H.uniform_unit(fmt, a.unit, a.seed, fn)),
                ("weighted to the reduction's ends",
                 H.weighted(fmt, a.weighted, a.seed, fn)),
                ("placed at each path's largest |r|", H.placed(fmt, fn)))
            for label, xs in regions:
                t = time.perf_counter()
                reg = B.Budget(b).add(xs).summary()
                bud.add(xs)
                ms = (time.perf_counter() - t) / max(1, reg['lanes']) * 1000
                say(f"budget {fn} {fmt.name} G = {G} {label}: {reg['lanes']} "
                    f"lanes, bound {reg['bound']:.4f} Bv "
                    f"(2^{-B.bits_log2(reg['bound']):+.2f}) "
                    f"= M {reg['Mmax']:.4f} + capacities {reg['S_cap']:.4f}; "
                    f"largest error found {reg['Emax']:.4f}; "
                    f"{ms:.0f} ms a lane")
            s = bud.summary()
            say(f"budget {fn} {fmt.name} G = {G} ALL REGIONS: {s['lanes']} "
                f"lanes, {s['rounding']} instructions ever round: the "
                f"budget's bound {s['bound']:.4f} Bv "
                f"(2^{-B.bits_log2(s['bound']):+.2f}), margin "
                f"{B.bits_log2(s['bound']):.2f} bits; M {s['Mmax']:.4f}, "
                f"capacities {s['S_cap']:.4f}, largest error found "
                f"{s['Emax']:.4f}")
            say("   by phase (observed maxima, capacities), in Bv: " +
                "; ".join(f"{k} {v[0]:.4f}, {v[1]:.4f}"
                          for k, v in sorted(s["by_phase"].items(),
                                             key=lambda kv: -kv[1][1])))
            say("   the largest capacities: " + "; ".join(
                f"#{i} {nm} {ph} {cap:.4f}" for i, nm, ph, cap, _o in
                bud.largest(4)))
            if s["bound"] >= 1 or s["Emax"] > s["bound"] * 1.001:
                note([f"budget: {fn} {fmt.name} G = {G}: the budget's bound "
                      f"is {s['bound']:.3f} Bv (not under 1), or a lane's "
                      f"error {s['Emax']:.3f} is past it"])


def cmd_rate(a):
    fns = fns_of(a.fn)
    fmts = formats_of(a.format, [f.name for f in H.FORMATS])
    rnds = attrs_of(a.attrs)
    k = a.statistics or H.rate_statistics(fns, fmts, rnds)
    say(f"rate: {len(fns) * len(fmts) * len(rnds)} cells, {k} statistics, "
        f"alpha {a.alpha:g}: a cell is flagged when its exact two-sided tail "
        f"is under {H.rate_level(k, a.alpha):.3g}"
        + (f" (or past {a.sigmas:g} sigma, the plain line)"
           if a.sigmas is not None else ""))
    smallest = None
    for fn in fns:
        for fmt in fmts:
            for rnd in rnds:
                out, st = H.check_rate(fmt, rnd, a.n, a.seed, sigmas=a.sigmas,
                                       fn=fn, statistics=k, alpha=a.alpha)
                note(out)
                cell = f"{fn} {fmt.name} {sf.RND_NAMES[rnd]}"
                say(f"rate {cell}: {st['marked']} of {st['n']} marked, "
                    f"{st['expected']:.1f} expected (sigma "
                    f"{st['sigma']:.1f}, {st['z']:+.2f}), two-sided tail "
                    f"{st['p']:.3g}, {st['wrong']} wrong unmarked, "
                    f"{st['guess_wrong']} wrong guesses")
                if smallest is None or st["p"] < smallest[0]:
                    smallest = (st["p"], cell)
    say(f"rate: the run's smallest two-sided tail is {smallest[0]:.3g} "
        f"({smallest[1]}); a tail that small somewhere among {k} statistics "
        f"has probability at most {min(1.0, k * smallest[0]):.3g}")


def parse_seeds(arg):
    """'101-160' or '7': the seeds, inclusive."""
    lo, _, hi = arg.partition("-")
    return range(int(lo), int(hi or lo) + 1)


def cmd_rategeom(a):
    fns = fns_of(a.fn)
    fmts = formats_of(a.format, ["fp64", "fp128", "fp256"])
    seeds = parse_seeds(a.seeds)
    k = a.statistics or 2 * len(fns) * len(fmts)
    level = H.rate_level(k, a.alpha)
    say(f"rategeom: {len(seeds)} runs of {len(fns) * len(fmts)} routines and "
        f"formats, {k} statistics, alpha {a.alpha:g}: flagged when a "
        f"two-sided tail is under {level:.3g}; n = {a.n}")
    zs = {}
    flagged, expected = 0, 0.0
    for seed in seeds:
        smallest, clean = (2.0, ""), 1.0
        for fn in fns:
            for fmt in fmts:
                smp = H.RateSample(fmt, fn, a.n, seed)     # not cached: memory
                counts = (("directed",
                           sum(smp.geometric_marks(sf.RND_RTZ))),
                          ("nearest", sum(smp.geometric_marks(sf.RND_RNE))))
                for cls, c in counts:
                    zs.setdefault((fn, fmt.name, cls), []).append(
                        (c - smp.mean) / smp.sigma)
                    p = smp.p_value(c)
                    if p < smallest[0]:
                        smallest = (p, f"{fn} {fmt.name} {cls}: {c} marked, "
                                    f"{smp.mean:.1f} expected")
                clean *= (1.0 - smp.rejection(level)) ** 2
        expected += 1.0 - clean
        hit = smallest[0] < level
        flagged += hit
        say(f"rategeom seed {seed}: smallest two-sided tail {smallest[0]:.3g}"
            f" ({smallest[1]})" + ("  FLAGGED" if hit else ""))
    say(f"rategeom: {flagged} of {len(seeds)} runs flagged at alpha "
        f"{a.alpha:g}; the law says {expected:.2f} (at most "
        f"{a.alpha * len(seeds):.2f})")
    for (fn, fmt_name, cls), z in sorted(zs.items()):
        m = sum(z) / len(z)
        v = sum((x - m) ** 2 for x in z) / max(1, len(z) - 1)
        bad = len(z) >= 30 and (abs(m) > 4.5 / len(z) ** 0.5 or
                                abs(v - 1) > 4.5 * (2 / (len(z) - 1)) ** 0.5)
        sd_v = (2 / max(1, len(z) - 1)) ** 0.5
        say(f"   {fn} {fmt_name} {cls}: mean z {m:+.3f} (sd "
            f"{len(z) ** -0.5:.3f}), variance of z {v:.3f} (sd {sd_v:.3f})"
            + ("  OFF THE LAW" if bad else ""))
        if bad:
            note([f"rategeom: {fn} {fmt_name} {cls}: over {len(z)} seeds the "
                  f"z of the count has mean {m:+.3f} and variance {v:.3f}, "
                  f"which is not the law's 0 and 1 (4.5 standard errors "
                  f"allowed)"])


def cmd_family(a):
    if a.write:
        F.write()
        say("FAMILY regenerated into python/tests/mathlib_family.py")
        return
    if a.check:
        found = H.check_family_list(F.FAMILY)
        note(found)
        n = sum(len(v) for per in F.FAMILY.values() for v in per.values())
        say(f"family --check: {n} lists, {len(found)} differ from the "
            f"theory's")
        return
    for fn in fns_of(a.fn):
        for fmt in formats_of(a.format, [f.name for f in H.FORMATS]):
            census = F.census_log(fmt) if fn in ("log", "log2") \
                else F.census(fmt)
            for rnd in attrs_of(a.attrs):
                f = ml.fragment(fn, fmt, rnd)
                if fn in H.NOFAMILY:
                    out, t = H.check_nofamily(f)
                    note(out)
                    say(f"family {fn} {fmt.name} {sf.RND_NAMES[rnd]}: no "
                        f"family; {t.n} lanes (the census, the deep "
                        f"arguments, the floats next to the exact cases), "
                        f"{len(t.marked)} marked, {len(t.wrong)} wrong "
                        f"unmarked")
                    continue
                listed = F.FAMILY[fn][fmt.name][sf.RND_NAMES[rnd]]
                cen = listed
                if a.centres:
                    cen = cen[::max(1, len(cen) // a.centres)][:a.centres]
                have = {F.argument(fmt, c) for c in listed}
                extra = [x for x in census if x not in have]
                out, st = H.check_family(f, cen, extra=extra, deep=True)
                note(out)
                say(f"family {fn} {fmt.name} {sf.RND_NAMES[rnd]}: "
                    f"{len(cen)} centres, {st['lanes']} lanes: theory says "
                    f"mark {st['mark']} (marked {st['marked_mark']}), clear "
                    f"{st['clear']} (marked {st['marked_clear']}), either "
                    f"{st['either']} (marked {st['marked_either']}), gated "
                    f"{st['gated']}; wrong unmarked {st['wrong']}, wrong "
                    f"guesses {st['guess_wrong']}")


def cmd_live(a):
    say("live values and the reorder: each fragment as the design emits it "
        "(schedule=False) and as scheduled; the reorder a permutation (the "
        "digest of the dataflow graph); the lanes equal; the scheduled "
        "fragment on seq.py through routines.program")
    for fn in fns_of(a.fn):
        for fmt in formats_of(a.format, [f.name for f in H.FORMATS]):
            for rnd in attrs_of(a.attrs):
                b = ml.build(fn, fmt, rnd)
                g = b.fragment(schedule=False)
                f = ml.fragment(fn, fmt, rnd)
                same = ml.dag_digest(f) == ml.dag_digest(g)
                line = (f"live {fn} {fmt.name} {sf.RND_NAMES[rnd]}: designed "
                        f"{g.live_max()}, scheduled {f.live_max()} (cap "
                        f"{ml.LIVE_CAP[fmt.name]}); same dataflow graph: "
                        f"{same}")
                if not same:
                    note([f"live: {fn} {fmt.name} {sf.RND_NAMES[rnd]}: the "
                          f"scheduled fragment is not the design's"])
                xs = list(H.pools(fmt))[::max(1, len(H.pools(fmt)) //
                                              a.lanes)]
                eq = all(ml.evaluate(f, x) == ml.evaluate(g, x) for x in xs)
                line += f"; {len(xs)} lanes equal to the design's order: {eq}"
                if not eq:
                    note([f"live: {fn} {fmt.name} {sf.RND_NAMES[rnd]}: the "
                          f"scheduled fragment differs from the design's "
                          f"order"])
                try:
                    outs, words = routines.run(f, xs)
                    ok = list(zip(outs, words)) == [ml.evaluate(f, x)
                                                    for x in xs]
                    line += f"; on seq.py equal to evaluate: {ok}"
                    if not ok:
                        note([f"live: {fn} {fmt.name}: seq.py differs"])
                except AssertionError as e:
                    line += f"; routines.program refuses it: {e}"
                    note([f"live: {fn} {fmt.name} {sf.RND_NAMES[rnd]}: "
                          f"routines.program refuses the fragment: {e}"])
                try:
                    routines.program(g)
                    line += "; the design's order fits"
                except AssertionError as e:
                    line += f"; the design's order: {e}"
                say(line)


def cmd_reduction(a):
    import math
    import random
    import test_mathlib_reduction as R
    batch = 4000
    for name in (a.formats.split(",") if a.formats else
                 ["fp64", "fp128", "fp256"]):
        if name not in ("fp64", "fp128", "fp256", "fp32"):
            raise SystemExit(f"--formats {name!r}: fp64, fp128, fp256 or fp32")
        fmt, G = R.BY_NAME[name], R.G_OF[name]
        b = R.build_of(name)
        P = b.meta["reduction"]
        fam = R.families(name)
        rng = random.Random(a.seed * 1000 + fmt.width)
        rand = []
        for _ in range(a.n):
            E = rng.randint(P.Egate, P.Emax)
            m = rng.getrandbits(fmt.prec - 1) | (1 << (fmt.prec - 1))
            rand.append(R._enc(fmt, rng.getrandbits(1), m, E - fmt.prec + 1))
        pows = [R._enc(fmt, 0, 1 << (fmt.prec - 1), E - fmt.prec + 1)
                for E in range(P.Egate, P.Emax + 1, 16 if a.quick else 1)]
        sets = [("random", rand), ("every power of two", pows),
                ("binade edges", R.edge_args(
                    fmt, P, ms_around=tuple(range(-a.edge_width,
                                                  a.edge_width + 1)))),
                ("odd multiples of pi/4", R.half_args(fmt, P, a.halves_step)),
                ("the study's families", [] if a.quick else
                 list(R.main_args(name)) + list(fam["edges"])
                 + list(fam["deep"]) + list(fam["pio4"]))]
        stats, tally, lanes = {}, {}, 0
        for label, xs in sets:
            before = len(FINDINGS)
            for i in range(0, len(xs), batch):
                run = R.run_lanes(b, xs[i:i + batch])
                note(R.check_reference(run, stats))
                note(R.check_audit(run, pin=R.CLAIMS[name]))
                note(R.check_cushion(run))
                for k, v in run.tally.items():
                    tally[k] = tally.get(k, 0) + v
                lanes += len(run.rows)
            say(f"reduction {name} {label}: {len(xs)} lanes, "
                f"{len(FINDINGS) - before} findings")
        bound = R.quadrant_slack(b)
        over = stats["over"]
        say(f"reduction {name}: G = {G}, b = {P.b}: {lanes} lanes; r's "
            f"largest relative error 2^{stats['worst']:.2f} of 2^-(p+G); "
            f"largest overshoot past pi/4 "
            f"{'none' if over <= 0 else '2^%.2f' % R._log2(over)} against the "
            f"computed bound 2^{bound:.2f}; audit: {tally['claims']} claims "
            f"examined, {tally['nonfinite']} non-finite, {tally['skipped']} "
            f"skipped")


def cmd_reduction_tw(a):
    import math
    from fractions import Fraction
    import test_mathlib_reduction as RT
    import test_mathlib_reduction_tw as W
    b = W.build_tw()
    P = b.meta["reduction"]
    fmt = W.FMT
    pos = lambda xs: [x for x in xs if not x & fmt.sign_mask]
    step = 20 if a.quick else 1
    sets = [("random, bucket edges, powers of two, pools (the study's "
             "redcheck arguments)",
             [x for fam in RT.redcheck_args(fmt, P, 100 if a.quick else a.n,
                                            a.seed) for x in fam]),
            ("the products' binade edges", RT.edge_args(fmt, P)),
            ("x within 3 ulps of odd multiples of pi/4, random size, both "
             "signs (2,000)", W.edge_sample()),
            ("the quadrant boundaries from k = 0 (0x3f490fdb) and 128 random "
             "k, positive", pos(W.quad_args()))]
    if a.no_halves:
        say("the odd multiples of pi/4 in every binade: skipped (--no-halves)")
    else:
        try:
            sets.append(("the floats next to the odd multiples of pi/4 in "
                         "every binade, positive (numpy)", W.half_family()))
        except ImportError as e:
            say(f"the odd multiples of pi/4 in every binade: skipped, numpy "
                f"is not importable ({e})")
    tally, total = {}, 0
    tot = {"worst": -math.inf, "worst_x": None, "over": Fraction(0),
           "quadrant off": 0, "bad": 0}
    over_bound = b.meta["overshoot"]
    say(f"reduction fp32 (triple word): G = {W.G}, b = {P.b}, L = {P.L}, "
        f"{len(b.body)} instructions; the computed bound on |r| past pi/4 "
        f"{float(over_bound):.4e} (2^{RT._log2(over_bound):.2f}), "
        f"{len(b.meta['exact'])} claims audited")
    for label, xs in sets:
        xs = xs[::step]
        before = len(FINDINGS)
        st, bad = {}, 0
        for i in range(0, len(xs), 4000):
            run = W.run_lanes_tw(b, xs[i:i + 4000])
            note(W.check_reference(run, st))
            note(W.check_audit(run))
            note(W.check_cushion(run))
            bad += len(run.bad)
            for k, v in run.tally.items():
                tally[k] = tally.get(k, 0) + v
        total += len(xs)
        if st["worst"] > tot["worst"]:
            tot["worst"], tot["worst_x"] = st["worst"], st["worst_x"]
        tot["over"] = max(tot["over"], st["over"])
        tot["quadrant off"] += st["quadrant off"]
        tot["bad"] += bad
        say(f"  {label}: {len(xs)} arguments: r's largest relative error "
            f"2^{st['worst']:.2f} of 2^-(p+G) at {st['worst_x']:#x}; quadrant "
            f"off {st['quadrant off']}; audit failures {bad}; largest "
            f"2|t| - 1 (|r| past pi/4) {float(st['over']):.3e}; "
            f"{len(FINDINGS) - before} findings")
    ov = tot["over"]
    bound = f"{float(over_bound):.3e} (2^{RT._log2(over_bound):.2f})"
    if ov > 0:
        over_text = (f"largest overshoot MEASURED {float(ov):.3e} "
                     f"(2^{RT._log2(ov):.2f}) against the COMPUTED bound "
                     f"{bound}, {float(over_bound / ov):.2f} times it (the "
                     f"model's: 1.1)")
    else:       # a sample without the half family: no lane passes pi/4
        over_text = (f"no argument is past pi/4, so no overshoot is measured "
                     f"and there is no ratio to the COMPUTED bound {bound}")
    say(f"TOTAL {total} arguments: r's largest relative error "
        f"2^{tot['worst']:.2f} of 2^-(p+G) at {tot['worst_x']:#x} (the "
        f"model's: 2^-5.51); quadrant off {tot['quadrant off']}; audit "
        f"failures {tot['bad']}; {over_text}; claims "
        f"examined {tally['claims']}, non-finite {tally['nonfinite']}, "
        f"skipped {tally['skipped']}")


def _trig_fns(arg):
    import mathlib_trig_harness as T
    names = arg.split(",") if arg else list(T.FUNCS)
    for n in names:
        if n not in T.FUNCS:
            raise SystemExit(f"--fn {n!r}: one of {', '.join(T.FUNCS)}")
    return names


def _trig_formats(arg, default):
    import mathlib_trig_harness as T
    names = arg.split(",") if arg else default
    for n in names:
        if n not in T.BY_NAME:
            raise SystemExit(f"--formats {n!r}: fp64, fp128, fp256 or fp32")
    return [T.BY_NAME[n] for n in names]


def _memory_line():
    mb = peak_memory_mb()
    return ("peak memory not available here" if mb is None
            else f"peak memory {mb:.0f} MB")


def cmd_trig_pools(a):
    """The whole radian pools through every configuration of sin, cos and tan
    (parcel M2G2a), with --seq the fragment as a program on seq.py and as the
    compiled shape over the same lanes."""
    import mathlib_trig_harness as T
    open_out(a.out)
    step = a.step if a.step else (8 if a.quick else 1)
    fmts = _trig_formats(a.formats, ["fp128"] if a.quick else
                         [f.name for f in T.ALL_FORMATS])
    rnds = attrs_of(a.attrs) if a.attrs else (
        [T.RNE, T.RTZ] if a.quick else list(sf.RND_MODES))
    for fmt in fmts:
        xs = list(T.radian_pools(fmt))[::step]
        for fn in _trig_fns(a.fn):
            for rnd in rnds:
                f = ml.fragment(fn, fmt, rnd)
                out, t = T.check_pools(f, xs)
                note(out)
                line = (f"trig-pools {fn} {fmt.name} {sf.RND_NAMES[rnd]}: "
                        f"{t.n} lanes, {len(t.marked)} marked (guess right "
                        f"{t.marked_right}), {len(t.range_marked)} past the "
                        f"range marked ({len(t.range_unmarked)} not), "
                        f"{len(t.off)} marks off the list, {len(t.wrong)} "
                        f"wrong unmarked; {len(f)} instructions, "
                        f"{f.live_max()} live")
                if a.seq:
                    out, lanes = T.check_seq(f, xs=xs)
                    note(out)
                    line += (f"; seq.py and the compiled shape over "
                             f"{len(lanes)} lanes: {len(out)} findings")
                say(line)
    say(f"trig-pools: {_memory_line()}")


def cmd_trig_bound(a):
    """|V - f(x)| / Bv at placed points of the study's five regions, sin, cos
    and tan (parcel M2G2a), each lane also against transcend.py."""
    import mathlib_trig_harness as T
    open_out(a.out)
    sizes = {"fp64": 12000, "fp128": 3000, "fp256": 3000, "fp32": 12000}
    fmts = _trig_formats(a.formats, ["fp128"] if a.quick else
                         [f.name for f in T.ALL_FORMATS])
    rnds = attrs_of(a.attrs) if a.attrs else [T.RNE]
    for fmt in fmts:
        n = a.n if a.n else (12 if a.quick else sizes[fmt.name])
        for fn in _trig_fns(a.fn):
            for rnd in rnds:
                b = ml.build(fn, fmt, rnd, guard=a.guard)
                for k, region in enumerate(T.REGIONS):
                    xs = T.sample(fmt, region, n, a.seed + k)
                    out, (worst, main, lanes) = T.check_bound(
                        b, xs, f"{region} seed {a.seed + k}")
                    note(out)
                    say(f"trig-bound {fn} {fmt.name} {sf.RND_NAMES[rnd]} "
                        f"{region} seed {a.seed + k}: {lanes} lanes, "
                        f"{main} main-path, largest |V - {fn}| / Bv = "
                        f"2^{worst:+.2f} (a sampled lower bound), "
                        f"{len(out)} findings")
    say(f"trig-bound: {_memory_line()}")


# trig-budget's seed of each region, from --seed: the study's order and its
# seeds 21 to 25 (edge, near, small, random, zero; the zero region was added
# after the first runs), 121 to 125 on its box
# (and parcel M2X's tw32_box.sh gave fp32's sixth region, `quad`, 126)
BUDGET_SEED_OFFSET = {"edge": 0, "near": 1, "small": 2, "random": 3, "zero": 4,
                      "quad": 5}


def cmd_trig_budget(a):
    """The first-order budget at the study's regions and sizes, sin, cos and
    tan (parcel M2G2b): the bound under 1, no lane past it, the residual, V the
    same under the five attributes."""
    import mathlib_trig_budget as TB
    import mathlib_trig_harness as T
    open_out(a.out)
    sizes = {"fp64": 12000, "fp128": 3000, "fp256": 3000, "fp32": 12000}
    fmts = _trig_formats(a.formats, ["fp128"] if a.quick else
                         [f.name for f in T.ALL_FORMATS])
    for r in (a.regions.split(",") if a.regions else ()):
        if r not in T.REGIONS_TW:
            raise SystemExit(f"--regions {r!r}: one of "
                             f"{', '.join(T.REGIONS_TW)}")
    for fmt in fmts:
        regions = a.regions.split(",") if a.regions else list(
            T.REGIONS_TW if fmt.name == "fp32" and not a.quick else T.REGIONS)
        if fmt.name != "fp32" and "quad" in regions:
            raise SystemExit("--regions 'quad': fp32's (the floats next to "
                             "the odd multiples of pi/4, parcel M2X's sixth)")
        n = a.n if a.n else (12 if a.quick else sizes[fmt.name])
        for fn in _trig_fns(a.fn):
            def build(r, fn=fn, fmt=fmt):
                return (T.build_of(fn, fmt, r) if a.guard is None
                        else ml.build(fn, fmt, r, guard=a.guard))
            b = build(T.RNE)
            attrs = None if a.no_attrs else {r: build(r)
                                             for r in sf.RND_MODES}
            G = b.meta["G"]
            worst = 0.0
            for region in regions:
                seed = a.seed + BUDGET_SEED_OFFSET[region]
                xs = T.sample(fmt, region, n, seed)
                t = time.perf_counter()
                out, s = TB.check_budget(
                    b, xs, f"{region} seed {seed}", attrs=attrs,
                    attr_xs=xs[::max(1, a.attrs_step)])
                note(out)
                worst = max(worst, s["bound"])
                ms = (time.perf_counter() - t) / max(1, s["lanes"]) * 1000
                margin = -TB.bits_log2(s["bound"])
                say(f"trig-budget {fn} {fmt.name} G = {G} rne {region} seed "
                    f"{seed}: {s['lanes']} lanes ({s['skipped']} not on the "
                    f"main path), {s['rounding']} instructions ever round, "
                    f"bound {s['bound']:.4f} Bv (2^{margin:+.2f}) = M "
                    f"{s['Mmax']:.4f} + capacities {s['S_cap']:.4f}"
                    f"; largest error found {s['Emax']:.4f}; residual "
                    f"{s['resid']:.3g} (measured, not bounded)"
                    + (f"; V the same under the five attributes on "
                       f"{s['attr_lanes']} lanes: {s['attr_differ']} differ"
                       if attrs is not None else "")
                    + f"; {ms:.0f} ms a lane, {len(out)} findings")
            say(f"trig-budget {fn} {fmt.name} G = {G} ALL REGIONS: the bound "
                f"is at most {worst:.4f} Bv (stated as far as the sample "
                f"reaches the regions' extremes)")
    say(f"trig-budget: {_memory_line()}")


def cmd_trig_rate(a):
    """The mark-rate law at the study's box sizes, sin, cos and tan (parcel
    M2G2b): each cell's count against the sample's own expectation."""
    import mathlib_trig_harness as T
    open_out(a.out)
    sizes = {"fp64": 50000, "fp128": 20000, "fp256": 20000, "fp32": 50000}
    fns = _trig_fns(a.fn)
    fmts = _trig_formats(a.formats, ["fp128"] if a.quick else
                         [f.name for f in T.ALL_FORMATS])
    rnds = attrs_of(a.attrs) if a.attrs else [T.RNE, T.RTZ]
    k = a.statistics or H.rate_statistics(fns, fmts, rnds)
    say(f"trig-rate: {len(fns) * len(fmts) * len(rnds)} cells, {k} "
        f"statistics, alpha {a.alpha:g}: a cell is flagged when its exact "
        f"two-sided tail is under {H.rate_level(k, a.alpha):.3g}"
        + (f" (or past {a.sigmas:g} sigma, the plain line)"
           if a.sigmas is not None else ""))
    smallest = None
    for fmt in fmts:
        n = a.n if a.n else (400 if a.quick else sizes[fmt.name])
        for fn in fns:
            for rnd in rnds:
                out, st = T.check_rate(fmt, rnd, fn, n, a.seed,
                                       sigmas=a.sigmas, statistics=k,
                                       alpha=a.alpha)
                note(out)
                cell = f"{fn} {fmt.name} {sf.RND_NAMES[rnd]}"
                say(f"trig-rate {cell}: {st['marked']} of {st['n']} marked, "
                    f"{st['expected']:.1f} expected (sigma {st['sigma']:.1f}, "
                    f"{st['z']:+.2f}), two-sided tail {st['p']:.3g}, "
                    f"{st['wrong']} wrong unmarked, {st['guess_wrong']} wrong "
                    f"guesses")
                if smallest is None or st["p"] < smallest[0]:
                    smallest = (st["p"], cell)
    say(f"trig-rate: the run's smallest two-sided tail is {smallest[0]:.3g} "
        f"({smallest[1]}); a tail that small somewhere among {k} statistics "
        f"has probability at most {min(1.0, k * smallest[0]):.3g}")
    say(f"trig-rate: {_memory_line()}")


def cmd_trig_family(a):
    """The structured families, wider than the golden stage's (parcel M2G2b):
    census counts, every centre and its window, the deep arguments, the
    windows' scans, the minimisers' neighbours out to --jmax."""
    import mathlib_trig_family as TF
    import mathlib_trig_harness as T
    if a.write:
        TF.write()
        say("TRIG_FAMILY regenerated into python/tests/mathlib_trig_family.py")
        return
    if a.check:
        found = T.check_family_list(TF.TRIG_FAMILY)
        note(found)
        n = sum(len(TF.expand(v)) for per in TF.TRIG_FAMILY.values()
                for p in per.values() for v in p.values())
        say(f"trig-family --check: {n} centres in the lists, {len(found)} "
            f"cells differ from the theory's")
        return
    open_out(a.out)
    fmts = _trig_formats(a.formats, ["fp128"] if a.quick else
                         [f.name for f in T.ALL_FORMATS])
    rnds = attrs_of(a.attrs) if a.attrs else (
        [T.RNE, T.RTZ] if a.quick else list(sf.RND_MODES))
    cap = a.centres if a.centres else (6 if a.quick else 0)
    for fmt in fmts:
        for fn in _trig_fns(a.fn):
            for rnd in rnds:
                f = ml.fragment(fn, fmt, rnd)
                cell = f"{fn} {fmt.name} {sf.RND_NAMES[rnd]}"
                for kind in ("tiny", "minnbr"):
                    # the minimisers' neighbours were censused at fp64, fp128
                    # and fp256 (MINNBR_RANGE); fp32 (parcel M2F2) has none
                    if kind == "minnbr" and fmt.name not in TF.MINNBR_RANGE:
                        continue
                    out, t = T.check_census_counts(f, kind)
                    note(out)
                    table = T.TINY_COUNTS if kind == "tiny" else T.MINNBR_COUNTS
                    want = table[fmt.name][fn][0 if rnd in T.NEAREST_ATTRS
                                               else 1]
                    say(f"trig-family {cell} census {kind}: {t.n} arguments, "
                        f"{len(t.marked)} marked (the study's {want}), "
                        f"{len(t.wrong)} wrong unmarked, {len(t.guess_wrong)} "
                        f"wrong guesses")
                every = TF.centres(fmt, rnd, fn)
                cen = every
                if cap and len(cen) > cap:
                    cen = cen[::max(1, len(cen) // cap)][:cap]
                extra = []
                if (a.jmax and a.jmax > TF.MINNBR_J
                        and fmt.name in TF.MINNBR_RANGE):
                    extra = TF.minnbr_arguments(fmt, J=a.jmax)
                out, st = T.check_family(f, cen, extra=extra, deep=True)
                note(out)
                say(f"trig-family {cell} family: {len(cen)} of {len(every)} "
                    f"centres, {st['lanes']} lanes: theory says mark "
                    f"{st['mark']} (marked {st['marked_mark']}), clear "
                    f"{st['clear']} (marked {st['marked_clear']}), either "
                    f"{st['either']} (marked {st['marked_either']}), gated "
                    f"{st['gated']}; wrong unmarked {st['wrong']}, wrong "
                    f"guesses {st['guess_wrong']}")
                tiny = [c for c in cen if c[0] != "m"]
                tiny = tiny[::max(1, len(tiny) // 40)][:40]
                out, n = T.check_windows(f, tiny)
                note(out)
                say(f"trig-family {cell} windows: {len(tiny)} centres, {n} "
                    f"lanes at the windows' exact edges (inner, half way, "
                    f"outer, twice as far, either side), {len(out)} findings")
                for (fn_, rn_, c, e, J), want in T.WINDOW_SCANS.items():
                    if (fn_, rn_) == (fn, sf.RND_NAMES[rnd]) and \
                            fmt.name == "fp64":
                        out, (cnt, lo, hi) = T.check_scan(f, c, e, J, want)
                        note(out)
                        say(f"trig-family {cell} scan {c} 2^-{e} j = -{J}.."
                            f"{J}: {cnt} marked, j = {lo} .. {hi} (the "
                            f"study's {want[0]}, {want[1]} .. {want[2]})")
    say(f"trig-family: {_memory_line()}")


def _inv_harness():
    import mathlib_inv_harness as I
    return I


def _inv_fns(arg):
    I = _inv_harness()
    names = arg.split(",") if arg else [n for n in I.FUNCS
                                        if n in I.POOL_FNS]
    for n in names:
        if n not in I.FUNCS:
            raise SystemExit(f"--fn {n!r}: one of {', '.join(I.FUNCS)}")
    return names


def _inv_formats(arg, default, fns=()):
    """The formats asked for. fp32 is the triple word (parcels M4F1: atan, and
    M4F2: the others): it is accepted where every function in `fns` is built
    there, and refused by name where one is not (none is not built since
    parcel M4F2)."""
    I = _inv_harness()
    names = arg.split(",") if arg else default
    for n in names:
        if n == "fp32":
            lacking = [f for f in fns if f not in ml._INV_TW_BUILDERS]
            if lacking or not fns:
                raise SystemExit(
                    f"--formats 'fp32': {', '.join(lacking or ('this',))} "
                    f"is not built at fp32: fp32 is the triple word "
                    f"({', '.join(ml._INV_TW_BUILDERS)} is built)")
        elif n not in I.BY_NAME:
            raise SystemExit(f"--formats {n!r}: fp64, fp128, fp256 or fp32 "
                             f"(fp32 is the triple word, parcels M4F1 and "
                             f"M4F2)")
    return [I.FP32 if n == "fp32" else I.BY_NAME[n] for n in names]


def cmd_inv_pools(a):
    """The whole unary pool through every configuration of the inverse
    routines built (parcel M4G1: atan), with --seq the fragment as a program
    on seq.py and as the compiled shape over the same lanes."""
    I = _inv_harness()
    open_out(a.out)
    step = a.step if a.step else (8 if a.quick else 1)
    fns = _inv_fns(a.fn)
    fmts = _inv_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in I.FORMATS], fns)
    rnds = attrs_of(a.attrs) if a.attrs else (
        [I.RNE, I.RTZ] if a.quick else list(sf.RND_MODES))
    for fmt in fmts:
        for fn in fns:
            xs = list(I.pool(fn, fmt))[::step]
            for rnd in rnds:
                f = ml.fragment(fn, fmt, rnd)
                marks = I.POOL_MARKS_TW if (fn, fmt.name) == ("atan2", "fp32")                     else None
                out, t = I.check_pools(f, xs, marks=marks)
                note(out)
                line = (f"inv-pools {fn} {fmt.name} {sf.RND_NAMES[rnd]}: "
                        f"{t.n} lanes, {len(t.marked)} marked (guess right "
                        f"{t.marked_right}), {len(t.off)} marks off the "
                        f"list, {len(t.wrong)} wrong unmarked; {len(f)} "
                        f"instructions, {f.live_max()} live")
                if a.seq:
                    out, lanes = I.check_seq(f, xs=xs)
                    note(out)
                    line += (f"; seq.py and the compiled shape over "
                             f"{len(lanes)} lanes: {len(out)} findings")
                say(line)
    say(f"inv-pools: {_memory_line()}")


def cmd_inv_corner(a):
    """atan2's corner at sampled size: the harness's check_corner over the
    region `tinyn` (parcel M4G3; the study's corner.py), under --attrs."""
    I = _inv_harness()
    open_out(a.out)
    if a.fn and a.fn != "atan2":
        raise SystemExit(f"--fn {a.fn!r}: the corner is atan2's (the only "
                         f"function with two operands built)")
    sizes = {"fp64": 2000, "fp128": 500, "fp256": 300, "fp32": 1000}
    fmts = _inv_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in I.FORMATS], ("atan2",))
    rnds = attrs_of(a.attrs) if a.attrs else (
        [I.RNE, I.RTZ] if a.quick else list(sf.RND_MODES))
    for fmt in fmts:
        n = a.n if a.n else (12 if a.quick else sizes[fmt.name])
        lanes = I.sample("atan2", fmt, "tinyn", n, a.seed)
        for rnd in rnds:
            f = ml.fragment("atan2", fmt, rnd)
            t0 = time.perf_counter()
            out, t = I.check_corner(f, lanes, b=ml.build("atan2", fmt, rnd),
                                    seq=a.seq)
            note(out)
            tail = ""
            if rnd == I.RNE:
                tail = (f"; largest |V - f| / Bv over the unmarked lanes "
                        f"tested 2^{t['largest']:+.2f}, {t['bv0']} whose Bv "
                        f"underflowed to 0")
            seq = (f"; seq.py differs from evaluate() on {t['differ']}"
                   if a.seq else "")
            say(f"inv-corner atan2 {fmt.name} {sf.RND_NAMES[rnd]} tinyn seed "
                f"{a.seed}{' on seq.py' if a.seq else ''}: {t['lanes']} "
                f"lanes, {len(f)} instructions: {t['wrong']} wrong unmarked, "
                f"{t['marked']} marked{tail}{seq}; {len(out)} findings; "
                f"{time.perf_counter() - t0:.0f}s")
    say(f"inv-corner: {_memory_line()}")


def cmd_inv_bound(a):
    """|V - f(x)| / Bv at placed points of the harness's regions, for the
    inverse routines built (parcel M4G1: atan), each lane also against
    transcend.py."""
    I = _inv_harness()
    open_out(a.out)
    sizes = {"fp64": 3000, "fp128": 1000, "fp256": 1000, "fp32": 20000}
    fns = _inv_fns(a.fn)
    fmts = _inv_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in I.FORMATS], fns)
    rnds = attrs_of(a.attrs) if a.attrs else [I.RNE]
    for fmt in fmts:
        n = a.n if a.n else (12 if a.quick else sizes[fmt.name])
        for fn in fns:
            for rnd in rnds:
                b = ml.build(fn, fmt, rnd, guard=a.guard)
                for k, region in enumerate(I.REGIONS_BY_FN[fn]):
                    xs = I.sample(fn, fmt, region, n, a.seed + k)
                    out, (worst, main, lanes) = I.check_bound(
                        b, xs, f"{region} seed {a.seed + k}")
                    note(out)
                    say(f"inv-bound {fn} {fmt.name} {sf.RND_NAMES[rnd]} "
                        f"{region} seed {a.seed + k}: {lanes} lanes, "
                        f"{main} main-path, largest |V - {fn}| / Bv = "
                        f"2^{worst:+.2f} (a sampled lower bound), "
                        f"{len(out)} findings")
    say(f"inv-bound: {_memory_line()}")


def _pow_harness():
    import mathlib_pow_harness as P
    return P


def _pow_fns(arg):
    P = _pow_harness()
    built = tuple(P.FUNCS) + tuple(P.INT_FUNCS)       # parcel M3G2: pown, ...
    names = arg.split(",") if arg else [n for n in built if n in P.POOL_FNS]
    for n in names:
        if n not in built:
            raise SystemExit(f"--fn {n!r}: one of {', '.join(built)} "
                             f"(the ones built)")
    return names


def _ns_of(a, P, fn, fmt):
    """The integer operands of --ns (a comma list; default the golden stage's
    n list at the format, mathlib.POW_CHECK_NS's), rootn's 0 left out and
    refused by name where asked for."""
    if not a.ns:
        # fp32 (parcel M3F2): the harness's own list, which has no 2^62 + 2^37
        # + 1 for rootn and takes 0 and 1 for pown (TW_N_NS); compound's is
        # TW_C_NS (parcel M3F3)
        if fmt.name == "fp32":
            return list(P.TW_C_NS if fn == "compound" else P.TW_N_NS[fn])
        return list(P.check_ns(fn, fmt))
    if a.ns == "pool":
        # parcel M3G3: the pool's own n (31 distinct), for the pools' box run
        return sorted({ln[1] for ln in P.pool(fn, fmt)}
                      - ({0} if fn == "rootn" else set()))
    ns = [int(v) for v in a.ns.split(",")]
    if fn == "rootn" and 0 in ns:
        raise SystemExit("--ns 0: rootn(x, 0) is invalid for every x, a "
                         "constant the compiler refuses")
    return ns


def _pow_n_pools(a, P, fn, fmt, rnds, step):
    """pown, rootn and compound's pools, per n: the pool's lanes of each n
    (every `step`-th) through the fragment of that n under every attribute
    (the model's marks pinned where step is the golden stage's), then the
    placed regions at each region's own n (--lanes a region)."""
    tw = fmt.name == "fp32"              # parcel M3F2: the triple word's
    twc = tw and fn == "compound"        # parcel M3F3: compound's own tables
    for n in _ns_of(a, P, fn, fmt):
        for rnd in rnds:
            if twc:
                out, t = P.check_pools_tw_c(rnd, n, step=step)
                f = P.tw_c_fragment_of(rnd, n)
            elif tw:
                out, t = P.check_pools_tw_n(fn, rnd, n, step=step)
                f = P.tw_n_fragment_of(fn, rnd, n)
            else:
                out, t = P.check_pools_n(fn, fmt, rnd, n, step=step)
                f = P.fragment_n(fn, fmt, rnd, n)
            note(out)
            line = (f"pow-pools {fn} {fmt.name} {sf.RND_NAMES[rnd]} n = {n}: "
                    f"{t.n} lanes, {len(t.marked)} marked, {len(t.wrong)} "
                    f"wrong unmarked; {len(f)} instructions, "
                    f"{f.live_max()} live")
            if a.seq and tw:
                out, lanes = (P.check_seq_tw_c(rnd, n) if twc
                              else P.check_seq_tw_n(fn, rnd, n))
                note(out)
                line += (f"; seq.py and the compiled shape over {len(lanes)} "
                         f"lanes: {len(out)} findings")
            say(line)
    cnt = a.lanes if a.lanes is not None else (
        12 if a.quick else ((P.REGION_LANES_TW_C if twc else
                             P.REGION_LANES_TW_N[fn]) if tw else
                            P.REGION_LANES[(fn, fmt.name)]))
    if not cnt:
        return
    for name in ((P.REGION_NAMES_TW_C if twc else P.REGION_NAMES_TW_N)
                 if tw else P.region_names_n(fn, fmt)):
        rn = P.tw_c_region_n_of(name) if twc else P.region_n_of(name)
        if a.ns and rn is not None and rn not in _ns_of(a, P, fn, fmt):
            continue
        for rnd in rnds:
            t0 = time.perf_counter()
            if twc:
                out, (lanes, marked, main) = P.check_regions_tw_c(
                    rnd, name, cnt, seed=a.seed)
            elif tw:
                out, (lanes, marked, main) = P.check_regions_tw_n(
                    fn, rnd, name, cnt, seed=a.seed)
            else:
                out, (lanes, marked, main) = P.check_regions_n(
                    fn, fmt, rnd, name, cnt)
            note(out)
            say(f"pow-regions {fn} {fmt.name} {sf.RND_NAMES[rnd]} {name}: "
                f"{lanes} lanes, {marked} marked, {main} reach the main "
                f"path, {len(out)} findings; "
                f"{time.perf_counter() - t0:.0f}s"
                + ("; NOT MEASURED" if not main else ""))


def _pow_n_bound(a, P, fn, fmt, rnds, n_pts):
    """pown, rootn and compound's direct error |V - f| / Bv over the regions at
    each region's own n (--ns keeps the regions whose n is listed). -> (regions
    measured, regions NOT MEASURED)."""
    measured = unmeasured = 0
    tw = fmt.name == "fp32"              # parcel M3F2: the triple word's
    twc = tw and fn == "compound"        # parcel M3F3: compound's own tables
    if tw and a.guard is not None and a.guard != ml.GUARD["fp32"]:
        raise SystemExit(f"--guard {a.guard}: the triple word is built at "
                         f"G = {ml.GUARD['fp32']} alone (its bound's B1 and "
                         f"B2 are measured there)")
    for rnd in rnds:
        for k, name in enumerate(
                (P.REGION_NAMES_TW_C if twc else P.REGION_NAMES_TW_N) if tw
                else P.region_names_n(fn, fmt)):
            rn = P.tw_c_region_n_of(name) if twc else P.region_n_of(name)
            if a.ns and rn is not None and rn not in _ns_of(a, P, fn, fmt):
                continue
            lanes = (P.tw_c_region_cached(name, n_pts, a.seed + k) if twc
                     else P.region_n_cached(fmt, fn, name, n_pts, a.seed + k))
            if not lanes and tw:
                # parcel M3F2: a region with no lane at all (pown's int63,
                # int1099511627776 and int281474976710657 at fp32) measured
                # nothing: named, and outside the pass count
                unmeasured += 1
                say(f"pow-bound {fn} {fmt.name} {sf.RND_NAMES[rnd]} {name} "
                    f"seed {a.seed + k}: NOT MEASURED (0 lanes: none of the "
                    f"region's lanes is on the main path)")
                continue
            if not lanes:
                continue
            if twc:
                out, (worst, main, total) = P.check_bound_tw_c_region(
                    rnd, name, lanes)
            elif tw:
                out, (worst, main, total) = P.check_bound_tw_n_region(
                    fn, rnd, name, lanes)
            else:
                out, (worst, main, total) = P.check_bound_n(
                    fn, fmt, rnd, name, lanes=lanes)
            note(out)
            if not main:
                unmeasured += 1
                say(f"pow-bound {fn} {fmt.name} {sf.RND_NAMES[rnd]} {name} "
                    f"seed {a.seed + k}: NOT MEASURED (0 main-path lanes of "
                    f"{total}), {len(out)} findings")
                continue
            measured += 1
            say(f"pow-bound {fn} {fmt.name} {sf.RND_NAMES[rnd]} {name} seed "
                f"{a.seed + k}: {total} lanes, {main} main-path, largest "
                f"|V - f| / Bv = 2^{worst:+.2f} (a sampled lower bound over "
                f"these lanes), {len(out)} findings")
    return measured, unmeasured


def _pow_formats(arg, default, fns=None):
    """The formats asked for: fp64, fp128 and fp256 (the double word's), and
    fp32, the triple word (pow and powr, parcel M3F1; pown and rootn, parcel
    M3F2; compound, parcel M3F3; never a default). `--fn`'s default is the five
    names, all built at fp32, so `--formats fp32` with no `--fn` runs all five
    (a name in no table of fp32's is refused by name, as before)."""
    P = _pow_harness()
    names = arg.split(",") if arg else default
    for n in names:
        if n == "fp32":
            built = tuple(P.TW_FUNS) + tuple(P.TW_N_FUNS) + (P.TW_C_FUN,)
            lacking = [f for f in (fns or P.FUNCS) if f not in built]
            if lacking:
                raise SystemExit(f"--formats 'fp32': {', '.join(lacking)} "
                                 f"{'is' if len(lacking) == 1 else 'are'} "
                                 f"not built at fp32 (pass --fn "
                                 f"{','.join(built)}; pow and powr are the "
                                 f"triple word, parcel M3F1's, pown and "
                                 f"rootn parcel M3F2's)")
            continue
        if n not in P.BY_NAME:
            raise SystemExit(f"--formats {n!r}: fp64, fp128 or fp256 (or "
                             f"fp32, for the five)")
    return [P.FP32 if n == "fp32" else P.BY_NAME[n] for n in names]


def cmd_pow_pools(a):
    """The whole pools of pow and powr (and what is built beyond them) through
    every configuration, with --seq the fragment as a program on seq.py over
    the same lanes, and the study's placed regions (the harness's REGION_NAMES)
    at --lanes lanes a region (the study's sizes by default: pow 400 at fp64
    and 80 above, powr half), seed --seed, every attribute, against
    transcend.py: a failure is an unmarked lane that differs in bits or flag
    word, and the pools' marks are counted against the model's.

    MEASURED by parcel M3G1 at full size (`pow-pools`, all defaults at its
    tree, whose --fn was pow and powr: `--fn pow,powr` since M3G2), one
    process, unniced, the desktop shared with other parcels and the GPU round
    (their load not measured): 207.5 s, peak memory 64 MB, RESULT: ok, 0
    findings. The whole pools of pow and powr at the three formats under the
    five attributes are 66 s of it (the pool lines' own intervals), the regions the rest. `--quick`: 3.5 s.

    pown, rootn and compound (parcel M3G2; `--fn pown,rootn,compound`) run per
    n of `--ns` (default the golden stage's list, mathlib.POW_CHECK_NS: 13 n at
    fp64, 6 at fp128 and fp256, rootn's 0 left out) through the fragment of that
    n, the pool's lanes of the n (the pool has 31 distinct n), then the regions
    at each region's own n (--lanes a region, default 400 at fp64 and 80
    above). MEASURED by parcel M3G2 at full size, one process a format,
    unniced, the desktop shared (load not measured), the harness and this file
    of tree 8526eb64 (the harness since changed in comments, and by
    `check_core_n`'s optional `builder`, whose default is the build as
    before and which no command of this file reaches):
    `--fn pown,rootn,compound --formats fp128` 102.4 s, `fp256` 178.5 s, `fp64`
    441.0 s (each the output's own last line), peak memory 68, 69 and 93 MB, RESULT: ok, 0 findings; pown's region
    int63 at fp64 is NOT MEASURED (0 of 400 lanes reach the main path), 5
    lines, one an attribute.

    At --formats fp32 (the triple word, parcel M3F1, for pow and powr; pown and rootn (parcel M3F2) and compound (parcel M3F3) run per n through the harness's _tw_n and _tw_c checks; never a
    default) the checks are the harness's _tw ones (the model's pool sizes and
    marks pinned: 794 and 823 lanes, 57, 55, 55, 55, 57 and 34, 33, 33, 33,
    34) and a region has 300 lanes (the model's): MEASURED at full size
    (`pow-pools --fn pow,powr --formats fp32`, one process, unniced, the
    desktop shared with parcel M3G2 and the GPU round, their load not
    measured): 271.3 s, peak
    memory 68 MB, RESULT: ok, 0 findings."""
    P = _pow_harness()
    open_out(a.out)
    step = a.step if a.step else (8 if a.quick else 1)
    fns = _pow_fns(a.fn)
    fmts = _pow_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in P.FORMATS], fns)
    rnds = attrs_of(a.attrs) if a.attrs else (
        [P.RNE, P.RTZ] if a.quick else list(sf.RND_MODES))
    for fmt in fmts:
        tw = fmt.name == "fp32"          # the triple word's checks (M3F1)
        for fn in fns:
            if fn in P.INT_FUNCS:                     # parcel M3G2
                _pow_n_pools(a, P, fn, fmt, rnds, step)
                continue
            whole = list(P.pool(fn, fmt))
            xs = whole[::step]
            for rnd in rnds:
                f = ml.fragment(fn, fmt, rnd)
                out, t = (P.check_pools_tw if tw else P.check_pools)(
                    f, None if step == 1 else xs)
                note(out)
                line = (f"pow-pools {fn} {fmt.name} {sf.RND_NAMES[rnd]}: "
                        f"{t.n} lanes, {len(t.marked)} marked (guess right "
                        f"{t.marked_right}), {len(t.wrong)} wrong unmarked; "
                        f"{len(f)} instructions, {f.live_max()} live")
                if a.seq:
                    out, lanes = (P.check_seq_tw if tw else P.check_seq)(
                        f, xs=xs)
                    note(out)
                    line += (f"; seq.py and the compiled shape over "
                             f"{len(lanes)} lanes: {len(out)} findings")
                say(line)
            n = a.lanes if a.lanes is not None else (
                12 if a.quick else (P.REGION_LANES_TW[fn] if tw else
                                    P.REGION_LANES[(fn, fmt.name)]))
            if n:
                regs = {r: P.region(fmt, fn, r, n, a.seed)
                        for r in P.REGION_NAMES[fn]}
                for rnd in rnds:
                    f = ml.fragment(fn, fmt, rnd)
                    t0 = time.perf_counter()
                    out, (lanes, marked) = P.check_regions(f, regs)
                    note(out)
                    say(f"pow-regions {fn} {fmt.name} {sf.RND_NAMES[rnd]} "
                        f"seed {a.seed}: {len(regs)} regions, {lanes} lanes "
                        f"({n} a region, the first design's lanes by name "
                        f"too), {marked} marked, {len(out)} findings; "
                        f"{time.perf_counter() - t0:.0f}s")
    say(f"pow-pools: {_memory_line()}")


def cmd_pow_bound(a):
    """|V - f(x, y)| / Bv at placed points of the harness's regions, for pow and
    powr (and what is built beyond them), each lane also against transcend.py;
    the study's budget is parcel M3G3's (`pow-budget`), this is the direct
    error.

    MEASURED by parcel M3G1 at full size (the defaults: 3,000 points a region
    at fp64, 1,000 at fp128 and fp256, seed 121, rne; --fn pow and powr, the
    default at its tree: `--fn pow,powr` since M3G2), one process a format,
    unniced, the desktop shared (load not measured), run apart because all
    three together would pass the ten minutes a run may take: `--formats fp64`
    380.5 s, `fp128` 153.2 s, `fp256` 227.1 s, each peak memory 64 to 65 MB,
    RESULT: ok, 0 findings. The largest |V - f| / Bv over the regions
    (sampled lower bounds): pow 2^-4.38 (fp64, zone), 2^-8.25 (fp128, zone),
    2^-7.84 (fp256, zone); powr 2^-4.21 (fp64, rhoedge), 2^-8.41, 2^-7.59.
    `--quick`: 2.0 s.

    pown, rootn and compound (parcel M3G2): the regions at each region's own n
    (`--ns` keeps the regions whose n is listed; nlow and m1edge always).
    MEASURED by parcel M3G2 at full size (3,000 points a region at fp64, 1,000
    at fp128 and fp256, seed 121, rne), `--fn pown,rootn,compound`, one
    process a format, unniced, the desktop shared (load not measured), tree
    8526eb64 for this file and the harness: `--formats fp128` 197.0 s, `fp256`
    295.6 s, `fp64` 537.4 s (past nine minutes: close to the ten a run may
    take), peak memory 68, 67 and 70 MB, RESULT: ok, 0 findings. The largest
    |V - f| / Bv over those regions (sampled lower bounds, over those lanes):
    2^-3.58 (fp64, compound at int1000), 2^-8.24 (fp128, pown at zone188000),
    2^-7.29 (fp256, compound at zone2990000). fp64: 29 regions measured, 1 NOT
    MEASURED (pown int63: 0 main-path lanes of 3,000).

    At --formats fp32 (the triple word, parcel M3F1, for pow and powr; pown and rootn (parcel M3F2) and compound (parcel M3F3) run per n, never
    a default) a region has 1,000 points and the check is the harness's
    check_bound_tw (V = V0 + V1 + V2): MEASURED at full size (`pow-bound
    --fn pow,powr --formats fp32`, one process, unniced, the desktop shared,
    load not measured): 250.6 s, peak memory 67 MB, RESULT: ok, 0 findings; the largest
    |V - f| / Bv over the regions (sampled lower bounds) is pow 2^-4.68 (zone),
    powr 2^-4.10 (zone); 22 regions measured, and powr's negint and negedge
    (no lane: the function has none) are printed NOT MEASURED, outside the
    pass count. pow's hugey has 37 main-path lanes of 1,000 and powr's 34, so
    they count as measured, thinly."""
    P = _pow_harness()
    open_out(a.out)
    sizes = {"fp64": 3000, "fp128": 1000, "fp256": 1000,
             "fp32": P.BOUND_POINTS_TW}
    fns = _pow_fns(a.fn)
    fmts = _pow_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in P.FORMATS], fns)
    rnds = attrs_of(a.attrs) if a.attrs else [P.RNE]
    measured = unmeasured = 0
    for fmt in fmts:
        n = a.n if a.n else (12 if a.quick else sizes[fmt.name])
        tw = fmt.name == "fp32"          # the triple word's checks (M3F1)
        for fn in fns:
            if fn in P.INT_FUNCS:                     # parcel M3G2
                m_, u_ = _pow_n_bound(a, P, fn, fmt, rnds, n)
                measured, unmeasured = measured + m_, unmeasured + u_
                continue
            for rnd in rnds:
                b = ml.build(fn, fmt, rnd, guard=a.guard)
                for k, region in enumerate(P.REGION_NAMES[fn]):
                    lanes = P.region(fmt, fn, region, n, a.seed + k)
                    if not lanes:
                        continue
                    out, (worst, main, total) = (
                        P.check_bound_tw if tw else P.check_bound)(
                        b, lanes, f"{region} seed {a.seed + k}")
                    note(out)
                    if not main:
                        # a region with no lane on the main path measured
                        # nothing: it is named, and is outside the pass count
                        unmeasured += 1
                        say(f"pow-bound {fn} {fmt.name} "
                            f"{sf.RND_NAMES[rnd]} {region} seed "
                            f"{a.seed + k}: NOT MEASURED (0 main-path lanes "
                            f"of {total}: the screens or the special rows "
                            f"answer them all), {len(out)} findings")
                        continue
                    measured += 1
                    say(f"pow-bound {fn} {fmt.name} {sf.RND_NAMES[rnd]} "
                        f"{region} seed {a.seed + k}: {total} lanes, "
                        f"{main} main-path, largest |V - f| / Bv = "
                        f"2^{worst:+.2f} (a sampled lower bound), "
                        f"{len(out)} findings")
    for fmt in fmts:
        if fmt.name != "fp32":
            continue
        # a region the function has no lane of at all (powr's negint and
        # negedge: pow's only) measured nothing: named, outside the pass count
        for fn in fns:
            if fn in P.INT_FUNCS:
                # pown, rootn and compound (parcels M3F2 and M3F3): n = 2 and
                # -2 have no region at all (the model's regions.py has none): printed, and not in
                # the count of regions, which are named per region
                say(f"pow-bound {fn} fp32: n = 2 and n = -2 have no region "
                    f"(the pools alone cover them): NOT MEASURED, in no count")
                continue
            for region in ("negint", "negedge"):
                if region not in P.REGION_NAMES[fn]:
                    unmeasured += len(rnds)
                    say(f"pow-bound {fn} fp32 {region}: NOT MEASURED (0 "
                        f"lanes: {fn} has no {region} region)")
    say(f"pow-bound: {measured} regions measured (the pass count), "
        f"{unmeasured} NOT MEASURED (0 main-path lanes), outside it")
    say(f"pow-bound: {_memory_line()}")


def _pow_budget_pb():
    import mathlib_pow_budget as PB
    return PB


# the cells of --set box: the study's box_m3s_sb1.sh (docs/studies/m3/),
# 10,000 lanes a cell at seed 3: the fix at volume at fp64, the zone and
# n = 1000 of fp128 and fp256, and (fp64) the plant zone_bound_off where the
# design before send-back 1 passed 1 Bv: compound's int1000 at 10,000 lanes
# (1.052 Bv, the model's box) and zone12000 at 20,000 (0.943)
_BOX_CELLS = {
    ("fp64", "pow"): ("negint", "rhoedge", "redb", "zone"),
    ("fp64", "pown"): ("zone12000", "int1000"),
    ("fp64", "compound"): ("zone12000", "int1000"),
    ("fp128", "pow"): ("zone", "rhoedge"),
    ("fp128", "pown"): ("zone188000", "int1000"),
    ("fp128", "compound"): ("zone188000", "int1000"),
    ("fp256", "pow"): ("zone", "rhoedge"),
    ("fp256", "pown"): ("zone2990000", "int1000"),
    ("fp256", "compound"): ("zone2990000", "int1000"),
}
_BOX_PLANTS = {("fp64", "compound"): (("zone12000", 20000),
                                      ("int1000", 10000))}
_QUICK_REGIONS = {"pow": ("edge", "zone"), "powr": ("wide", "rhoedge")}


NOT_MEASURED = []   # the cells a command named NOT MEASURED, for RESULT's line


def _pow_budget_cells(a, P, PB, fmt, fn, filtered=True):
    """[(region, count, seed, plant)] of fn at fmt: --set's cells. --regions
    keeps the cells of the named regions under every set (`filtered` False:
    the set's own cells, for the check that every name is one of them);
    --quick under box is 12 lanes a cell (unless --n) and the first two cells
    of the function; under reference the model's lane counts (a figure at
    other lanes is not the model's) and fp128 by default."""
    seed = a.seed if a.seed is not None else (3 if a.set == "box" else 1)
    wanted = a.regions.split(",") if a.regions and filtered else None
    if a.set == "reference":
        cells = [(k[2], PB.MODEL_FIGURES[k][0], PB.MODEL_SEED, k[3])
                 for k in PB.MODEL_FIGURES if k[:2] == (fmt.name, fn)]
        return cells if wanted is None else [c for c in cells
                                             if c[0] in wanted]
    if a.set == "box":
        names = _BOX_CELLS.get((fmt.name, fn), ())
        full = 12 if a.quick else None
        cells = [(r, a.n or full or 10000, seed, a.plant) for r in names]
        if not a.plant:
            cells += [(r, a.n or full or c, seed, "zone_bound_off")
                      for r, c in _BOX_PLANTS.get((fmt.name, fn), ())]
        if wanted is not None:
            cells = [c for c in cells if c[0] in wanted]
        return cells[:2] if a.quick else cells
    names = a.regions.split(",") if a.regions else (
        list(_QUICK_REGIONS.get(fn, ("int", "zone"))) if a.quick else
        list(P.region_names_n(fn, fmt) if fn in P.INT_FUNCS
             else P.REGION_NAMES[fn]))
    count = a.n if a.n else (12 if a.quick else (120 if fmt.name == "fp64"
                                                  else 40))
    return [(r, count, seed, a.plant) for r in names]


def cmd_pow_budget(a):
    """The first-order error budget of pow, powr, pown, rootn and compound
    (parcel M3G3; the study's 3.2): M's largest value plus each rounding's
    largest capacity in units of each lane's Bv, the residual beside, and the
    sampled worst of the direct bound over the same lanes, a cell's figure
    named for what it is (a budget bounds its own sample; a sampled worst is
    a lower bound). `--set desktop` (the default) is the study's 3.2 table at
    the harness's every region: 120 lanes a cell at fp64 and 40 above, seed 1;
    `--regions` keeps the cells of the regions it names under EVERY set (a
    name that is no region of the set is refused by name), and `--quick` is
    12 lanes a cell (box: and the first two cells of a function; reference:
    the model's lane counts, fp128 only by default).
    `--set box` the study's box_m3s_sb1.sh cells at 10,000 lanes, seed 3, and
    the plant zone_bound_off (compound's int1000 at 10,000 lanes and zone12000
    at 20,000); `--set reference` the 19 cells whose figures are the model's
    (mathlib_pow_budget.MODEL_FIGURES), the reference leg run on each. A cell
    with no main-path lane (hugey, int63) is printed NOT MEASURED, with its
    lane count, and is outside the pass count. --plant is a fault of the
    fragment (POW_PLANTS' or the budget's two, bound_tight and
    zone_bound_off), refused by name where it does not act. The attributes'
    leg runs V under the five attributes on the first 24 lanes of a cell."""
    P = _pow_harness()
    PB = _pow_budget_pb()
    import mathlib_pow_family as PF
    open_out(a.out)
    fns = _pow_fns(a.fn)
    fmts = _pow_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in P.FORMATS], fns)
    if a.set not in ("desktop", "box", "reference"):
        raise SystemExit(f"--set {a.set!r}: desktop, box or reference")
    measured = unmeasured = 0
    NOT_MEASURED.clear()
    if a.regions and a.set != "desktop":
        known = {c[0] for fmt in fmts for fn in fns
                 for c in _pow_budget_cells(a, P, PB, fmt, fn, False)}
        for r in a.regions.split(","):
            if r not in known:
                raise SystemExit(f"--regions {r!r}: not a region of --set "
                                 f"{a.set} for these --fn and --formats "
                                 f"({', '.join(sorted(known))})")
    for fmt in fmts:
        if fmt.name == "fp32":
            raise SystemExit("--formats fp32: the triple word has no "
                             "first-order budget in this build; its evidence "
                             "is the model's budgets (docs/studies/m3/: M3X "
                             "and M3XN), the box's 12,000-lane samples and "
                             "the card's sweeps (pow-bound is the direct "
                             "error)")
        for fn in fns:
            for region, count, seed, plant in _pow_budget_cells(
                    a, P, PB, fmt, fn):
                rn = P.region_n_of(region) if fn in P.INT_FUNCS else None
                if a.ns and rn is not None and rn not in _ns_of(
                        a, P, fn, fmt):
                    continue
                t0 = time.perf_counter()
                try:
                    found, rec = PB.run_cell(fmt, fn, region, count, seed,
                                             plant=plant, worst=True,
                                             attrs=24)
                except ValueError as e:
                    raise SystemExit(f"--plant {plant!r}: {e}")
                head = (f"pow-budget {fn} {fmt.name} rne {region} seed "
                        f"{seed}{' plant ' + plant if plant else ''}")
                if rec["status"] == "NOT MEASURED":
                    unmeasured += 1
                    NOT_MEASURED.append(f"pow-budget {fn} {fmt.name} "
                                        f"{region}")
                    note(found)
                    say(f"{head}: NOT MEASURED (0 main-path lanes of "
                        f"{rec['lanes']}: the screens or the special rows "
                        f"answer them all), {len(found)} findings")
                    continue
                if a.set == "reference":
                    if plant:
                        # the model's own plant cells are red by design (the
                        # plant's fault): only the reference leg judges them
                        found = []
                    found += PB.check_reference(fmt, fn, region, plant)[0]
                B = PF.THRESHOLD_B[(fn, fmt.name)]
                if rec["figure"] > B and not plant:
                    found.append(f"budget: {fn} {fmt.name} {region}: the "
                                 f"cell's figure {rec['figure']:.4g} Bv is "
                                 f"past the B {B} that the families' "
                                 f"thresholds use "
                                 f"(mathlib_pow_family.THRESHOLD_B)")
                measured += 1
                note(found)
                for n, s in rec["groups"]:
                    if not s["lanes"]:
                        continue
                    say(f"{head}{'' if n is None else f' n = {n}'}: "
                        f"{s['lanes']} main lanes of {rec['lanes']}, "
                        f"{s['rounding']} instructions round; max |E|/Bv "
                        f"{s['Emax']:.4g}, M {s['Mmax']:.4g}, capacities "
                        f"{s['S_cap']:.4g}, BOUND {s['bound']:.4g} Bv (+ "
                        f"residual {s['resid']:.3g}), the logarithm's sum "
                        f"{s['log_sum_cap']:.4g}, sampled worst "
                        f"{s.get('worst_sampled', 0.0):.4g}"
                        + ("; V is exactly f on every sampled lane"
                           if PB.exact_v(s) else ""))
                say(f"{head}: the cell's figure {rec['figure']:.4g} Bv "
                    f"({PB.B.bits_log2(rec['figure']):.2f} bits) is "
                    f"{rec['which']}; {len(found)} findings; "
                    f"{time.perf_counter() - t0:.0f}s")
    say(f"pow-budget: {measured} cells measured (the pass count), "
        f"{unmeasured} NOT MEASURED (0 main-path lanes), outside it")
    say(f"pow-budget: {_memory_line()}")


_RATE_SIZES = {"fp64": 600, "fp128": 300, "fp256": 200}


def cmd_pow_rate(a):
    """The mark-rate law of pow, powr, pown, rootn and compound (parcel M3G3;
    the study's 3.4): with the bound inflated (bound_shift) so that marks are
    common, the count of marks on the main-path lanes of a region against the
    law's, each lane's OWN probability p = 2 Bv / s (Bv and R the unplanted
    build's probes, so that fp64's |t| and |Y k| terms of Bv are in it), the
    statistic BERNOULLI (variance sum p (1 - p), the exact two-sided tail:
    the study's z values are the Poisson form, which is wrong where p is not
    small, and is printed beside as z_poisson). The inflation is the rule's
    (mathlib_pow_rate.choose_shift: the largest shift at which the largest p
    is under 1/2, and the expected marks at least 30) unless --shift; a cell
    that cannot reach 30 expected marks that way is NOT MEASURED, and a cell
    run at a shift that puts lanes at the cap (2 Bv / s at least 1) is
    printed CAPPED, its lanes at the cap counted apart (the cap leg: each
    must mark) and the cell outside the pass count. pow and powr at `wide`;
    pown, rootn and compound at `int` (n = 3) and `int-neg` (n = -3); the
    nearest class (rne) and the directed (rtz) by default: two independent
    statistics a cell, --statistics the run's count for the Bonferroni level
    (default: functions x formats x classes x regions)."""
    P = _pow_harness()
    import mathlib_pow_rate as PR
    open_out(a.out)
    fns = _pow_fns(a.fn)
    fmts = _pow_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in P.FORMATS], fns)
    rnds = attrs_of(a.attrs) if a.attrs else [P.RNE, P.RTZ]
    regions = {fn: (a.regions.split(",") if a.regions else
                    ["int", "int-neg"] if fn in P.INT_FUNCS else ["wide"])
               for fn in fns}
    cells = sum(len(regions[fn]) for fn in fns)
    stats = a.statistics or (len(fmts) * cells
                             * len({H.rate_class(r) for r in rnds}))
    judged = capped = unmeasured = 0
    NOT_MEASURED.clear()
    for fmt in fmts:
        if fmt.name == "fp32":
            raise SystemExit("--formats fp32: the triple word has no rate "
                             "check in this build (the model's rate cells, "
                             "docs/studies/m3/, are its evidence)")
        count = a.n if a.n else (150 if a.quick else _RATE_SIZES[fmt.name])
        for fn in fns:
            for region in regions[fn]:
                for rnd in rnds:
                    t0 = time.perf_counter()
                    out, st = PR.run_cell(fmt, fn, region, count, a.seed, rnd,
                                          shift=a.shift, statistics=stats,
                                          alpha=a.alpha)
                    note(out)
                    head = (f"pow-rate {fn} {fmt.name} {sf.RND_NAMES[rnd]} "
                            f"{region} seed {a.seed}")
                    if st["status"] == "NOT MEASURED":
                        unmeasured += 1
                        NOT_MEASURED.append(f"pow-rate {fn} {fmt.name} "
                                            f"{sf.RND_NAMES[rnd]} {region}")
                        say(f"{head}: NOT MEASURED ({st['lanes']} lanes, "
                            f"shift {st['shift']} is the rule's largest at "
                            f"which the largest p is under 1/2 and it "
                            f"expects {st['expected']:.1f} marks, under "
                            f"{PR.MIN_MARKS})")
                        continue
                    if st["status"] == "CAPPED":
                        capped += 1
                    else:
                        judged += 1
                    say(f"{head}: {st['status']}; {st['used']} lanes judged "
                        f"of {st['lanes']} ({st['excluded']} out: ex "
                        f"{st['ex_n']}, tinyt {st['tinyt_n']}, no p "
                        f"{st['excluded'] - st['ex_n'] - st['tinyt_n']}; "
                        f"{st['capped']} at the cap, "
                        f"{len(st['capped_unmarked'])} of them unmarked), "
                        f"shift {st['shift']}, largest p {st['pmax']:.3f}; "
                        f"marked {st['marks']}, expected "
                        f"{st['expected']:.1f} (sigma {st['sigma']:.2f}): z "
                        f"{st['z']:+.2f} (the Poisson form {st['z_poisson']:+.2f}), "
                        f"two-sided tail {st['p_value']:.3g}; "
                        f"{len(out)} findings; "
                        f"{time.perf_counter() - t0:.0f}s")
    say(f"pow-rate: {judged} cells judged (the pass count), {capped} CAPPED "
        f"and {unmeasured} NOT MEASURED, outside it")
    say(f"pow-rate: {_memory_line()}")


def cmd_pow_family(a):
    """The structured families of pow, powr, pown, rootn and compound (parcel
    M3G3; the study's 3.5): `--check` holds the committed list
    (mathlib_pow_family.POW_FAMILY) to a fresh generation from the theory,
    `--write` regenerates it. Otherwise the families' lanes (the generators',
    every lane the theory classes, --quick every 8th) through the fragments
    under --attrs (default rne and rtz): every lane the theory demands marked
    is, none it calls clear or decided or gated is (a mark off the list), the
    exact-case rule's four legs against golden's own classes (decided,
    marked, replay, off_rule), and the harness's structured rows held to the
    theory; --census the study's census at its sizes (300 a family, hard3p
    400; seed 1) with its counts and, at fp64, the model's pinned."""
    import mathlib_pow_family as PF
    P = _pow_harness()
    open_out(a.out)
    if a.write and a.check:
        raise SystemExit("--write and --check are exclusive")
    if a.write:
        PF.write()
        say(f"pow-family: wrote {PF.__file__}")
        return
    if a.check:
        out = PF.check_family_list(PF._FAMILY_CLASSES)
        note(out)
        say(f"pow-family --check: the committed list against a fresh "
            f"generation from the theory, {len(out)} findings")
        say(f"pow-family: {_memory_line()}")
        return
    fns = _pow_fns(a.fn)
    fmts = _pow_formats(a.formats, ["fp64"] if a.quick else
                        [f.name for f in P.FORMATS], fns)
    rnds = attrs_of(a.attrs) if a.attrs else [P.RNE, P.RTZ]
    step = 8 if a.quick else 1
    for fmt in fmts:
        if fmt.name == "fp32":
            raise SystemExit("--formats fp32: the triple word has no "
                             "structured families in this build (pow-pools "
                             "--seq runs the harness's structured rows)")
        for fn in fns:
            ns = PF.FAMILY_NS if fn in P.INT_FUNCS else ()
            for rnd in rnds:
                t0 = time.perf_counter()
                out, st = PF.check_family(fmt, rnd, fn, step=step)
                note(out)
                o2, rs = PF.check_exact_rule(
                    fmt, rnd, fn, lanes=PF.rule_lanes(fmt, fn)[::step])
                note(o2)
                o4, n4 = PF.check_y_one(fmt, rnd, fn)
                note(o4)
                o2 = o2 + o4
                say(f"pow-family {fn} {fmt.name} {sf.RND_NAMES[rnd]}: "
                    f"{sum(v[0] for v in st['per'].values())} lanes of "
                    f"{len(st['per'])} families, "
                    + ", ".join(f"{s} {st[s]} (marked {st['marked_' + s]})"
                                for s in PF.STAT)
                    + f"; guess wrong {st['guess_wrong']}, wrong unmarked "
                    f"{st['wrong']}; exact-case rule over {rs['lanes']} "
                    f"exact lanes: decided {rs['decided']}, marked "
                    f"{rs['marked']}, replay {rs['replay']}, off_rule "
                    f"{rs['off_rule']}; y = 1 / n = 0, 1 decided over {n4} "
                    f"lanes; {len(out) + len(o2)} findings; "
                    f"{time.perf_counter() - t0:.0f}s")
            o3, n3 = PF.check_structured_rows(
                fmt, fn, ns=P.check_ns(fn, fmt) if fn in P.INT_FUNCS else ())
            note(o3)
            say(f"pow-family {fn} {fmt.name}: the harness's structured rows "
                f"held to the theory: {n3} lane and attribute pairs, "
                f"{len(o3)} findings")
    if a.census:
        for fmt in fmts:
            for name in PF.CENSUS_FAMILIES:
                t0 = time.perf_counter()
                count = 60 if a.quick else PF.CENSUS_COUNT[name]
                counts, res = PF.census_run(fmt, name, count, rnds)
                line = ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
                wrong = sum(v[3] for r in res.values() for v in r.values())
                off = sum(v[4] for r in res.values() for v in r.values())
                note([f"census: {fmt.name} {name}: {wrong} wrong unmarked"]
                     if wrong else [])
                say(f"pow-family census {fmt.name} {name} ({count} drawn): "
                    f"classes {line}; "
                    + "; ".join(f"{sf.RND_NAMES[r]}: " + ", ".join(
                        f"{k} marked {v[1]}/{v[0]}" for k, v in sorted(
                            res[r].items())) for r in res)
                    + f"; {wrong} wrong unmarked, off_rule {off}; "
                    f"{time.perf_counter() - t0:.0f}s")
    say(f"pow-family: {_memory_line()}")


def _spread(items, cap):
    """At most `cap` of the items, spread over the list (all of them for cap
    0)."""
    items = list(items)
    if cap and len(items) > cap:
        return items[::max(1, len(items) // cap)][:cap]
    return items


def cmd_inv_budget(a):
    """The first-order budget of the inverse routines (parcel M4G4; the
    study's 3.2) over the harness's placed regions, each cell's figure."""
    import mathlib_inv_budget as IB
    import mathlib_inv_family as IF
    I = _inv_harness()
    open_out(a.out)
    sizes = {"fp64": 12000, "fp128": 3000, "fp256": 3000}
    fmts = _inv_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in I.FORMATS])
    for fmt in fmts:
        n = a.n if a.n else (100 if a.quick else sizes[fmt.name])
        for fn in _inv_fns(a.fn):
            regions = (a.regions.split(",") if a.regions
                       else list(I.REGIONS_BY_FN[fn]))
            b = ml.build(fn, fmt, I.RNE)
            attrs = {r: ml.build(fn, fmt, r) for r in sf.RND_MODES}
            for k, region in enumerate(regions):
                if region not in I.REGIONS_BY_FN[fn]:
                    raise SystemExit(f"--regions {region!r}: one of "
                                     f"{', '.join(I.REGIONS_BY_FN[fn])}")
                t0 = time.perf_counter()
                xs = I.sample(fn, fmt, region, n, a.seed + k)
                out, s = IB.check_budget(b, xs, region, attrs=attrs,
                                         attr_xs=xs[:60])
                worst = IB.sampled_worst(b, xs)
                fig, which = IB.cell_figure(s, worst)
                B = IF.THRESHOLD_B[(fn, fmt.name)]
                if fig > B:
                    out.append(f"budget: {fn} {fmt.name} {region}: the "
                               f"cell's figure {fig:.4g} Bv is past the B "
                               f"{B} that the families' thresholds use "
                               f"(mathlib_inv_family.THRESHOLD_B)")
                note(out)
                say(f"inv-budget {fn} {fmt.name} rne {region} seed "
                    f"{a.seed + k}: {s['lanes']} main lanes of {len(xs)}, "
                    f"{s['rounding']} instructions round; max |E|/Bv "
                    f"{s['Emax']:.4g}, max |M|/Bv {s['Mmax']:.4g}, "
                    f"capacities {s['S_cap']:.4g}, BOUND {s['bound']:.4g} Bv "
                    f"(+ residual {s['resid']:.3g}), sampled worst "
                    f"{worst:.4g}; the cell's figure {fig:.4g} Bv "
                    f"({IB.bits_log2(fig):.2f} bits) is {which}; "
                    f"{len(out)} findings; {time.perf_counter() - t0:.0f}s")
    say(f"inv-budget: {_memory_line()}")


def cmd_inv_rate(a):
    """The mark-rate law of the inverse routines with the bound inflated to
    G' = 6 (parcel M4G4; the study's 3.4), the crowded lanes judged apart."""
    import mathlib_inv_rate as IR
    I = _inv_harness()
    open_out(a.out)
    sizes = {"fp64": 50000, "fp128": 20000, "fp256": 20000}
    fmts = _inv_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in I.FORMATS])
    rnds = attrs_of(a.attrs) if a.attrs else [I.RNE, I.RTZ]
    regions = a.regions.split(",") if a.regions else list(IR.REGIONS)
    for r in regions:
        if r not in IR.REGIONS:
            raise SystemExit(f"--regions {r!r}: one of {', '.join(IR.REGIONS)}")
    fns = _inv_fns(a.fn)
    stats = a.statistics or H.rate_statistics(fns, fmts, rnds) * len(regions)
    for fmt in fmts:
        n = a.n if a.n else (200 if a.quick else sizes[fmt.name])
        for fn in fns:
            for region in regions:
                for rnd in rnds:
                    t0 = time.perf_counter()
                    out, st = IR.check_rate(fmt, rnd, fn, region, n, a.seed,
                                            statistics=stats, alpha=a.alpha,
                                            sigmas=a.sigmas)
                    note(out)
                    say(f"inv-rate {fn} {fmt.name} {sf.RND_NAMES[rnd]} "
                        f"{region} seed {a.seed} G'=6: {st['n']} lanes, "
                        f"{st['distinct']} distinct, marked {st['marked']} "
                        f"of the distinct against each lane's own "
                        f"{st['all_expected']:.1f} ({st['all_z']:+.1f} "
                        f"sigma); every lane counted {st['lanes_marked']} "
                        f"against {st['lanes_expected']:.1f} "
                        f"({st['lanes_z']:+.1f} sigma, "
                        f"{st['lanes_z_repeats']:+.1f} with repeats "
                        f"counted); the rest "
                        f"{st['rest_n']} lanes: {st['rest_marked']} against "
                        f"{st['rest_expected']:.1f} ({st['rest_z']:+.1f} "
                        f"sigma, tail {st['p']:.2g}); crowded "
                        f"{st['crowd_n']} lanes: {st['crowd_marked']} "
                        f"against {st['crowd_expected']:.1f}; repeats "
                        f"inflate sigma by {st['inflation']:.2f}; wrong "
                        f"unmarked {st['wrong']}, wrong guesses "
                        f"{st['guess_wrong']}; "
                        f"{time.perf_counter() - t0:.0f}s")
    say(f"inv-rate: {_memory_line()}")


def cmd_inv_family(a):
    """The structured families of the inverse routines (parcel M4G4; the
    study's 3.5): census counts, every listed centre and its window, the
    committed STRUCT lanes held to the predicate, the pools' marks."""
    import mathlib_inv_family as IF
    I = _inv_harness()
    if a.write:
        IF.write()
        say("INV_FAMILY regenerated into python/tests/mathlib_inv_family.py")
        return
    if a.check:
        found = IF.check_family_list(IF.INV_FAMILY)
        note(found)
        n = sum(len(IF.expand(v)) for per in IF.INV_FAMILY.values()
                for p in per.values() for v in p.values())
        say(f"inv-family --check: {n} entries in the lists, {len(found)} "
            f"cells differ from the theory's")
        return
    open_out(a.out)
    fmts = _inv_formats(a.formats, ["fp128"] if a.quick else
                        [f.name for f in I.FORMATS])
    rnds = attrs_of(a.attrs) if a.attrs else (
        [I.RNE, I.RTZ] if a.quick else list(sf.RND_MODES))
    cap = a.centres if a.centres else (6 if a.quick else 0)
    for fmt in fmts:
        for fn in _inv_fns(a.fn):
            must, clear = IF.thresholds(fmt, fn)
            for rnd in rnds:
                f = ml.fragment(fn, fmt, rnd)
                cell = f"{fn} {fmt.name} {sf.RND_NAMES[rnd]}"
                listed, between = IF.listed_between(fmt, rnd, fn)
                say(f"inv-family {cell}: B = {IF.THRESHOLD_B[(fn, fmt.name)]}"
                    f", must mark d < {must:.3f}, must not d > {clear:.3f}; "
                    f"{listed} listed centres, {between} between 0.7 and "
                    f"{must:.3f}")
                out, rep = IF.check_struct(fmt, rnd, fn)
                note(out)
                if rep:
                    bs = [b for _x, _d, b in rep if b is not None]
                    say(f"inv-family {cell} struct: {len(rep)} committed "
                        f"lanes, largest d {max(d for _x, d, _b in rep):.4f}"
                        f", largest own first-order figure b(x) "
                        f"{max(bs, default=0.0):.3g} Bv against B "
                        f"{IF.THRESHOLD_B[(fn, fmt.name)]}; "
                        f"{len(IF.over_b(fmt, fn, rep))} over B; "
                        f"{len(out)} findings")
                out, rep = IF.check_listed_figures(fmt, rnd, fn)
                note(out)
                if rep:
                    say(f"inv-family {cell} listed centres: {len(rep)}, "
                        f"largest d {max(d for _x, d, _b in rep):.4f}, "
                        f"largest b(x) {max(b for _x, _d, b in rep):.3g} Bv "
                        f"against B {IF.THRESHOLD_B[(fn, fmt.name)]}; "
                        f"{len(IF.over_b(fmt, fn, rep))} over B; "
                        f"{len(out)} findings")
                for family, lanes in IF.census_lanes(fmt, fn).items():
                    out, marked = IF.check_census_counts(f, family, lanes)
                    note(out)
                    say(f"inv-family {cell} census {family}: {len(lanes)} "
                        f"arguments, {len(marked)} marked (the study's "
                        f"{IF.census_expect(fmt, fn, rnd, family)}); "
                        f"{len(out)} findings")
                ents = IF.entries(fmt, rnd, fn)
                every = IF.expand(ents)
                cen = every
                if cap:
                    cen = _spread([c for c in every
                                   if c[0] in ("tiny", "win")], cap)
                    ents = [e for e in ents if e[0] not in ("tiny", "win")] \
                        + [("tiny", c[1], c[2], c[2]) if c[0] == "tiny" else c
                           for c in cen]
                out, st = IF.check_family(f, ents, deep=True)
                note(out)
                say(f"inv-family {cell} family: {len(cen)} of {len(every)} "
                    f"centres, {st['lanes']} lanes: theory says mark "
                    f"{st['mark']} (marked {st['marked_mark']}), clear "
                    f"{st['clear']} (marked {st['marked_clear']}), either "
                    f"{st['either']} (marked {st['marked_either']}), gated "
                    f"{st['gated']}; wrong unmarked {st['wrong']}, wrong "
                    f"guesses {st['guess_wrong']}")
                out, n = IF.check_windows(
                    f, _spread([c for c in IF.expand(ents)
                                if c[0] in ("tiny", "win")], 40))
                note(out)
                say(f"inv-family {cell} windows: {n} lanes at the windows' "
                    f"exact edges, {len(out)} findings")
    out, n = IF.check_pool_marks()
    note(out)
    say(f"inv-family pools: {n} committed pool marks held to the theory, "
        f"{len(out)} findings")
    say(f"inv-family: {_memory_line()}")


def cmd_all(a):
    s = a.scale
    ns = argparse.Namespace
    cmd_pools(ns(fn=None, formats=None, attrs=None, seq=False, edges=True))
    cmd_lanes(ns(fn=None, format=None, attrs=None, n=int(300 * s), seed=1))
    cmd_bound(ns(fn=None, format="fp32,fp64,fp128,fp256",
                 random=int(400 * s), weighted=int(400 * s), seed=1,
                 guard=None))
    cmd_budget(ns(fn=None, format=None, unit=int(60 * s),
                  weighted=int(60 * s), seed=1, guard=None))
    cmd_rate(ns(fn=None, format=None, attrs="rne,rtz", n=int(1500 * s),
                seed=11, sigmas=None, statistics=None, alpha=H.RATE_ALPHA))
    cmd_family(ns(write=False, check=True, fn=None, format=None, attrs=None,
                  centres=0))
    cmd_family(ns(write=False, check=False, fn=None,
                  format="fp64,fp128,fp256", attrs="rne,rtz",
                  centres=int(4 * s)))
    cmd_live(ns(fn=None, format=None, attrs="rne", lanes=60))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pools")
    p.add_argument("--fn")
    p.add_argument("--formats")
    p.add_argument("--attrs")
    p.add_argument("--seq", action="store_true")
    p.add_argument("--edges", action="store_true")
    p.set_defaults(fn_=cmd_pools)
    p = sub.add_parser("lanes")
    p.add_argument("--fn")
    p.add_argument("--format")
    p.add_argument("--attrs")
    p.add_argument("--n", type=int, default=1000)
    p.add_argument("--seed", type=int, default=1)
    p.set_defaults(fn_=cmd_lanes)
    p = sub.add_parser("bound")
    p.add_argument("--fn")
    p.add_argument("--format")
    p.add_argument("--random", type=int, default=400)
    p.add_argument("--weighted", type=int, default=400)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--guard", type=int,
                   help="G, instead of the decided one (fp32's at 46 fails)")
    p.set_defaults(fn_=cmd_bound)
    p = sub.add_parser("sweep")
    p.add_argument("--fn")
    p.add_argument("--format")
    p.add_argument("--lo", required=True)
    p.add_argument("--hi", required=True)
    p.add_argument("--stride", type=int, default=1)
    p.add_argument("--shard", default="0/1")
    p.add_argument("--guard", type=int)
    p.set_defaults(fn_=cmd_sweep)
    p = sub.add_parser("budget")
    p.add_argument("--fn")
    p.add_argument("--format")
    p.add_argument("--unit", type=int, default=60)
    p.add_argument("--weighted", type=int, default=60)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--guard", type=int)
    p.set_defaults(fn_=cmd_budget)
    p = sub.add_parser("rate")
    p.add_argument("--fn")
    p.add_argument("--format")
    p.add_argument("--attrs")
    p.add_argument("--n", type=int, default=2000)
    p.add_argument("--seed", type=int, default=11)
    p.add_argument("--sigmas", type=float, default=None,
                   help="the plain line at this many sigma, no multiplicity "
                        "(default: the exact-tail rule)")
    p.add_argument("--statistics", type=int, default=None,
                   help="the independent statistics of the whole run, when "
                        "the run is several processes (default: this "
                        "process's own, two a routine and format)")
    p.add_argument("--alpha", type=float, default=H.RATE_ALPHA,
                   help="the run's false-alarm rate")
    p.set_defaults(fn_=cmd_rate)
    p = sub.add_parser("rategeom")
    p.add_argument("--fn")
    p.add_argument("--format")
    p.add_argument("--n", type=int, default=2000)
    p.add_argument("--seeds", default="1-20", help="a-b, inclusive")
    p.add_argument("--statistics", type=int, default=None)
    p.add_argument("--alpha", type=float, default=H.RATE_ALPHA)
    p.set_defaults(fn_=cmd_rategeom)
    p = sub.add_parser("family")
    p.add_argument("--fn")
    p.add_argument("--format")
    p.add_argument("--attrs")
    p.add_argument("--centres", type=int, default=0,
                   help="at most this many centres a cell, spread over the "
                        "list (0: all)")
    p.add_argument("--write", action="store_true")
    p.add_argument("--check", action="store_true")
    p.set_defaults(fn_=cmd_family)
    p = sub.add_parser("live")
    p.add_argument("--fn")
    p.add_argument("--format")
    p.add_argument("--attrs")
    p.add_argument("--lanes", type=int, default=200)
    p.set_defaults(fn_=cmd_live)
    p = sub.add_parser("reduction")
    p.add_argument("--formats", help="fp64,fp128,fp256 (default); fp32 is "
                                     "the double word at G = 18")
    p.add_argument("--n", type=int, default=100000,
                   help="random arguments a format")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--edge-width", type=int, default=8,
                   help="significands either side of each binade edge "
                        "(the golden stage uses 2 below and 1 above)")
    p.add_argument("--halves-step", type=int, default=1,
                   help="every this many binades for the odd multiples of "
                        "pi/4")
    p.add_argument("--quick", action="store_true",
                   help="every 16th power of two, and not the study's own "
                        "families")
    p.set_defaults(fn_=cmd_reduction)
    p = sub.add_parser("reduction-tw")
    p.add_argument("--n", type=int, default=1000,
                   help="random arguments (the model's reduce mode: 1000)")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--no-halves", action="store_true",
                   help="leave out the odd multiples of pi/4 in every binade "
                        "(numpy)")
    p.add_argument("--quick", action="store_true",
                   help="--n 100 and every 20th argument")
    p.set_defaults(fn_=cmd_reduction_tw)
    p = sub.add_parser("trig-pools")
    p.add_argument("--fn", help="sin,cos,tan (all by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256,fp32 (all by default)")
    p.add_argument("--attrs", help="rne,rtz,rdn,rup,rmm (all by default)")
    p.add_argument("--seq", action="store_true")
    p.add_argument("--step", type=int, default=0,
                   help="every this many lanes of the pools (default 1)")
    p.add_argument("--quick", action="store_true",
                   help="--step 8, fp128 under rne and rtz by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_trig_pools)
    p = sub.add_parser("trig-bound")
    p.add_argument("--fn", help="sin,cos,tan (all by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256,fp32 (all by default)")
    p.add_argument("--attrs", help="rne (by default; the study's budgets)")
    p.add_argument("--n", type=int, default=0,
                   help="points a region (default 12,000 at fp64 and fp32, "
                        "3,000 at fp128 and fp256)")
    p.add_argument("--seed", type=int, default=121,
                   help="the first region's seed, one more each (the "
                        "study's box runs: 121 to 125)")
    p.add_argument("--guard", type=int,
                   help="G, instead of the decided one")
    p.add_argument("--quick", action="store_true",
                   help="12 points a region, fp128 only by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_trig_bound)
    p = sub.add_parser("trig-budget")
    p.add_argument("--fn", help="sin,cos,tan (all by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256,fp32 (all by default)")
    p.add_argument("--regions", help="edge,near,zero,small,random, and at "
                                     "fp32 quad (all by default: five, and "
                                     "six at fp32)")
    p.add_argument("--n", type=int, default=0,
                   help="lanes a region (default 12,000 at fp64 and fp32, "
                        "3,000 at fp128 and fp256)")
    p.add_argument("--seed", type=int, default=121,
                   help="edge's seed; near, small, random and zero take one "
                        "more each, in the study's order (its box runs: 121 "
                        "to 125; its own runs 21 to 25)")
    p.add_argument("--attrs-step", type=int, default=1,
                   help="V under the five attributes on every this many "
                        "lanes (default 1: every lane)")
    p.add_argument("--no-attrs", action="store_true",
                   help="leave the attributes' leg out")
    p.add_argument("--guard", type=int, help="G, instead of the decided one")
    p.add_argument("--quick", action="store_true",
                   help="12 lanes a region, fp128 only by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_trig_budget)
    p = sub.add_parser("trig-rate")
    p.add_argument("--fn", help="sin,cos,tan (all by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256,fp32 (all by default)")
    p.add_argument("--attrs", help="rne,rtz (by default)")
    p.add_argument("--n", type=int, default=0,
                   help="lanes a cell (default 50,000 at fp64 and fp32, "
                        "20,000 at fp128 and fp256)")
    p.add_argument("--seed", type=int, default=7,
                   help="the sample's seed (the study's box run: 7)")
    p.add_argument("--statistics", type=int, default=None,
                   help="the independent statistics of the whole run, when "
                        "the run is several processes (default: this "
                        "process's own, two a function and format)")
    p.add_argument("--alpha", type=float, default=H.RATE_ALPHA,
                   help="the run's false-alarm rate")
    p.add_argument("--sigmas", type=float, default=None,
                   help="the plain line at this many sigma, no multiplicity")
    p.add_argument("--quick", action="store_true",
                   help="400 lanes a cell, fp128 only by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_trig_rate)
    p = sub.add_parser("trig-family")
    p.add_argument("--fn", help="sin,cos,tan (all by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256,fp32 (all by default)")
    p.add_argument("--attrs", help="rne,rtz,rdn,rup,rmm (all by default)")
    p.add_argument("--centres", type=int, default=0,
                   help="at most this many centres a cell, spread over the "
                        "list (0: all)")
    p.add_argument("--jmax", type=int, default=0,
                   help="the minimisers' neighbours out to |j| = this "
                        "(the study's 4), classified by the theory")
    p.add_argument("--quick", action="store_true",
                   help="--centres 6, fp128 under rne and rtz by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.add_argument("--write", action="store_true")
    p.add_argument("--check", action="store_true")
    p.set_defaults(fn_=cmd_trig_family)
    p = sub.add_parser("inv-pools")
    p.add_argument("--fn", help="atan,atan2 (the functions built, by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default), or "
                                     "fp32 (the triple word, parcels M4F1 "
                                     "and M4F2: not a default)")
    p.add_argument("--attrs", help="rne,rtz,rdn,rup,rmm (all by default)")
    p.add_argument("--seq", action="store_true")
    p.add_argument("--step", type=int, default=0,
                   help="every this many lanes of the pools (default 1)")
    p.add_argument("--quick", action="store_true",
                   help="--step 8, fp128 under rne and rtz by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_inv_pools)
    p = sub.add_parser("inv-bound")
    p.add_argument("--fn", help="atan,atan2 (the functions built, by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default), or "
                                     "fp32 (the triple word, parcels M4F1 "
                                     "and M4F2: not a default)")
    p.add_argument("--attrs", help="rne (by default)")
    p.add_argument("--n", type=int, default=0,
                   help="points a region (default 3,000 at fp64, 1,000 at "
                        "fp128 and fp256, 20,000 at fp32)")
    p.add_argument("--seed", type=int, default=121,
                   help="the first region's seed, one more each")
    p.add_argument("--guard", type=int, help="G, instead of the decided one")
    p.add_argument("--quick", action="store_true",
                   help="12 points a region, fp128 only by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_inv_bound)
    p = sub.add_parser("inv-corner")
    p.add_argument("--fn", help="atan2 (the only one, the default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default), or "
                                     "fp32 (the triple word, parcel M4F2: "
                                     "not a default)")
    p.add_argument("--attrs", help="rne,rtz,rdn,rup,rmm (all by default)")
    p.add_argument("--n", type=int, default=0,
                   help="lanes (default 2,000 at fp64, 500 at fp128, 300 at "
                        "fp256, 1,000 at fp32)")
    p.add_argument("--seed", type=int, default=101,
                   help="the sampler's seed (the study's corner runs)")
    p.add_argument("--seq", action="store_true",
                   help="the same lanes on seq.py, equal to evaluate()")
    p.add_argument("--quick", action="store_true",
                   help="12 lanes, fp128 under rne and rtz by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_inv_corner)
    p = sub.add_parser("inv-budget")
    p.add_argument("--fn", help="atan,asin,acos,atan2 (all by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default)")
    p.add_argument("--regions", help="the harness's regions of each function "
                                     "(REGIONS_BY_FN: random, edge, big, "
                                     "small and, for asin, acos and atan2, "
                                     "diag; all by default)")
    p.add_argument("--n", type=int, default=0,
                   help="lanes a region (default 12,000 at fp64, 3,000 at "
                        "fp128 and fp256)")
    p.add_argument("--seed", type=int, default=121,
                   help="the first region's seed, one more each")
    p.add_argument("--quick", action="store_true",
                   help="100 lanes a region, fp128 only by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_inv_budget)
    p = sub.add_parser("inv-rate")
    p.add_argument("--fn", help="atan,asin,acos,atan2 (all by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default)")
    p.add_argument("--attrs", help="rne,rtz (by default)")
    p.add_argument("--regions", help="random,edge (both by default)")
    p.add_argument("--n", type=int, default=0,
                   help="lanes a cell (default 50,000 at fp64, 20,000 at "
                        "fp128 and fp256)")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--statistics", type=int, default=0,
                   help="the run's independent statistics K (default: this "
                        "process's own)")
    p.add_argument("--alpha", type=float, default=H.RATE_ALPHA)
    p.add_argument("--sigmas", type=float, default=None,
                   help="the plain N-sigma line instead of the exact tail")
    p.add_argument("--quick", action="store_true",
                   help="200 lanes a cell, fp128 only by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_inv_rate)
    p = sub.add_parser("inv-family")
    p.add_argument("--fn", help="atan,asin,acos,atan2 (all by default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default)")
    p.add_argument("--attrs", help="rne,rtz,rdn,rup,rmm (all by default)")
    p.add_argument("--centres", type=int, default=0,
                   help="at most this many centres a cell, spread over the "
                        "list (0: all)")
    p.add_argument("--quick", action="store_true",
                   help="--centres 6, fp128 under rne and rtz by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.add_argument("--write", action="store_true")
    p.add_argument("--check", action="store_true")
    p.set_defaults(fn_=cmd_inv_family)
    p = sub.add_parser("pow-pools")
    p.add_argument("--fn", help="a comma list (by default the five built: "
                                "pow, powr, pown, rootn, compound; all "
                                "five are built at fp32 too)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default); "
                                     "fp32, the triple word (parcels M3F1 "
                                     "M3F2 and M3F3), for the five, never "
                                     "by default")
    p.add_argument("--attrs", help="rne,rtz,rdn,rup,rmm (all by default)")
    p.add_argument("--seq", action="store_true")
    p.add_argument("--step", type=int, default=0,
                   help="every this many lanes of the pools (default 1: the "
                        "whole pool, the model's counts of marks pinned)")
    p.add_argument("--lanes", type=int, default=None,
                   help="lanes a placed region (default the study's: pow 400 "
                        "at fp64 and 80 above, powr half; 0: no regions)")
    p.add_argument("--seed", type=int, default=1,
                   help="the regions' seed (the study's: 1)")
    p.add_argument("--quick", action="store_true",
                   help="--step 8, 12 lanes a region, fp128 under rne and rtz "
                        "by default")
    p.add_argument("--ns", help="pown, rootn and compound's integer operands, "
                                "a comma list (default the golden stage's "
                                "n list, mathlib.POW_CHECK_NS)")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_pow_pools)
    p = sub.add_parser("pow-bound")
    p.add_argument("--fn", help="a comma list (by default the five built: "
                                "pow, powr, pown, rootn, compound; all "
                                "five are built at fp32 too)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default); "
                                     "fp32, the triple word (parcels M3F1 "
                                     "M3F2 and M3F3), for the five, never "
                                     "by default")
    p.add_argument("--attrs", help="rne (by default)")
    p.add_argument("--n", type=int, default=0,
                   help="points a region (default 3,000 at fp64, 1,000 at "
                        "fp128 and fp256)")
    p.add_argument("--seed", type=int, default=121,
                   help="the first region's seed, one more each")
    p.add_argument("--guard", type=int, help="G, instead of the decided one")
    p.add_argument("--quick", action="store_true",
                   help="12 points a region, fp128 only by default")
    p.add_argument("--ns", help="pown, rootn and compound's integer operands "
                                "(a comma list): the regions whose n is "
                                "listed (nlow and m1edge always)")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_pow_bound)
    p = sub.add_parser("pow-budget")
    p.add_argument("--fn", help="pow,powr,pown,rootn,compound (all by "
                                "default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default)")
    p.add_argument("--regions", help="a comma list of regions: the cells of "
                                     "these regions only, under every --set "
                                     "(desktop: default every region of the "
                                     "function; a name that is no region of "
                                     "box or reference is refused)")
    p.add_argument("--n", type=int, default=0,
                   help="lanes a cell (default 120 at fp64 and 40 above; "
                        "--set box 10,000)")
    p.add_argument("--seed", type=int, default=None,
                   help="the lanes' seed (default 1; --set box 3)")
    p.add_argument("--plant", help="a fault of the fragment (POW_PLANTS or "
                                   "bound_tight, zone_bound_off)")
    p.add_argument("--set", default="desktop",
                   help="desktop (the study's 3.2 at the desktop's sizes), "
                        "box (box_m3s_sb1.sh's cells) or reference (the "
                        "model's 19 cells, the reference leg)")
    p.add_argument("--ns", help="pown, rootn and compound's integer "
                                "operands: the regions whose n is listed "
                                "(nlow and m1edge always); 'pool' the pool's "
                                "31")
    p.add_argument("--quick", action="store_true",
                   help="12 lanes a cell, fp128 only by default; desktop: "
                        "two regions a function; box: the first two cells "
                        "of a function; reference: the model's lane counts "
                        "(a figure at other lanes is not the model's)")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_pow_budget)
    p = sub.add_parser("pow-rate")
    p.add_argument("--fn", help="pow,powr,pown,rootn,compound (all by "
                                "default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default)")
    p.add_argument("--attrs", help="rne,rtz (by default: one of each class)")
    p.add_argument("--regions", help="a comma list (default wide for pow and "
                                     "powr, int and int-neg for the three)")
    p.add_argument("--n", type=int, default=0,
                   help="lanes asked a cell (default 600 at fp64, 300 at "
                        "fp128, 200 at fp256)")
    p.add_argument("--seed", type=int, default=3, help="the lanes' seed")
    p.add_argument("--shift", type=int, default=None,
                   help="the bound inflated 2^SHIFT times (default the "
                        "rule's: the largest with p under 1/2)")
    p.add_argument("--statistics", type=int, default=0,
                   help="how many independent statistics the run judges "
                        "(default: formats x cells x classes)")
    p.add_argument("--alpha", type=float, default=H.RATE_ALPHA,
                   help="the run's chance of a false flag (0.001)")
    p.add_argument("--quick", action="store_true",
                   help="150 lanes a cell (the least that reaches 30 expected "
                        "marks at fp128), fp128 only by default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_pow_rate)
    p = sub.add_parser("pow-family")
    p.add_argument("--fn", help="pow,powr,pown,rootn,compound (all by "
                                "default)")
    p.add_argument("--formats", help="fp64,fp128,fp256 (all by default)")
    p.add_argument("--attrs", help="rne,rtz (by default); any of the five")
    p.add_argument("--census", action="store_true",
                   help="the study's census at its sizes (300 a family, "
                        "hard3p 400)")
    p.add_argument("--write", action="store_true",
                   help="regenerate the committed list in "
                        "mathlib_pow_family.py")
    p.add_argument("--check", action="store_true",
                   help="hold the committed list to a fresh generation")
    p.add_argument("--quick", action="store_true",
                   help="every 8th lane, 60 census lanes, fp64 only by "
                        "default")
    p.add_argument("--out", help="write the output here too; a path that "
                                 "exists is refused")
    p.set_defaults(fn_=cmd_pow_family)
    p = sub.add_parser("all")
    p.add_argument("--scale", type=float, default=1.0)
    p.set_defaults(fn_=cmd_all)
    a = ap.parse_args(argv)
    a.fn_(a)
    verdict = "ok" if not FINDINGS else f"{len(FINDINGS)} findings"
    if NOT_MEASURED:
        # parcel M3G3, send-back 1: a run with cells that measured nothing
        # says so on its RESULT line, naming them (pow-budget, pow-rate)
        shown = "; ".join(NOT_MEASURED[:8]) + (
            f"; and {len(NOT_MEASURED) - 8} more"
            if len(NOT_MEASURED) > 8 else "")
        verdict += (f" ({len(NOT_MEASURED)} NOT MEASURED, outside the pass "
                    f"count: {shown})")
    say(f"RESULT: {verdict}")
    return 1 if FINDINGS else 0


if __name__ == "__main__":
    sys.exit(main())
