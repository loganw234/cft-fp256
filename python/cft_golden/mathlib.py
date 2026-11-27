# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
"""The math library's golden generator (step 6, M1's build, parcels E1, MB1
and MB2): exp, exp2, expm1, log, log2 and log1p, as fragments of a tile
program.

transcend.py DEFINES exp, expm1, exp2, log, log1p and log2: bits and flags,
correctly rounded, for every argument. A tile has none of them as an
instruction. M1 builds each as a ROUTINE - a fragment of existing
instructions, in C4's shape (routines.Fragment), that the compiler inlines
where a node stands, as it inlines division and square root. This module
builds the fragments. They are built, not read from a program as C4's are:
the construction below IS the design of docs/studies/M1-exp-log.md, whose
model (docs/studies/m1/) this file ports into the tree; nothing here
imports it. It builds exp (parcel E1), exp2 and expm1 (parcel MB1), and log,
log2 and log1p (parcel MB2): all six.

The interface, and only this, is what a battery may rely on:

  fragment(name, fmt, rnd)  the specialised routines.Fragment of `name`
                            (one of NAMES) at fmt (FP32, FP64, FP128 or
                            FP256) under the program's attribute rnd, held to
                            invariants() - the widened form of C4's - as
                            routines.fragment() holds a division
  evaluate(f, x)            one lane: the argument's bits x run through
                            f's body, instruction by instruction, with
                            softfloat.compute as seq.py's ALU computes -
                            the pair (result bits, flag word)

What a fragment is (the study's sections 2.1, 2.2, 3.1 and 4). The exp
family's three share one shape and differ in the reduction, the
reconstruction and the specials:

  classify   NaN, signalling, infinity, zero, sign, the screens, the tiny
             gate: conditions the specials select on
  reduce     exp, expm1: n = round(x 8/ln2) by the magic-number FMA;
             r = x - n ln2/8 by Cody-Waite, |r| <= rho: at fp64, fp128 and
             fp256 ln2/8 in three words and r a double word; at fp32 ln2/8
             in five words and r in three (2.5)
             exp2: n = round(8x), exact by the same FMA; r' = x - n/8,
             exact; r = r' ln2 by TwoProd of r' against ln2's words - two,
             and r a double word, at fp64 to fp256; three, and r in three,
             at fp32 (this parcel's design: the study models only exp there)
  lookup     T_j = 2^(j/8), j = n mod 8, two words (three at fp32), a
             SELECT tree over j's three bits - bank words only, no scratch
             slot
  scale      2^k1 and 2^k2, k = floor(n/8) and k1 = floor(k/2), by integer
             arithmetic on the encoding of the magic-number sum
  tail,head  Y(r) = (e^r - 1)/r by Taylor: a single-word Horner tail
             (FMA) down to degree K, then K double-word steps (TwoProd by
             FMA, Fast2Sum where the exponents are ordered); expm1 plans one
             factor rho fewer, its n = 0 lanes being bounded relative to Z
  Z, recon   Z = e^r - 1 as a double word; V = T (1 + Z) = V_h + V_l; expm1's
             V' = T (1 + Z) - 2^-k, T_h - 2^-k by TwoSum and 2^-k taken as 0
             beyond k = p + G + 2
  final      R = rnd(V_h + V_l); the IN-LANE TEST: both ends of V's error
             interval, V_l - Bv rounded down and V_l + Bv rounded up with
             Bv = 2^-(p+G) |V_h|, are added to V_h under rnd; a lane where
             the two roundings differ is not decided and is MARKED
  fixed grid exp, exp2: a result that may be subnormal is rounded once on its
             own grid (k <= emin), its own test beside the main one; expm1's
             result is never subnormal off its tiny path
  specials   NaN, +-inf, +-0, the screens, in the order of the study's
             section 4, selected over the main path, lowest priority first:
             exp2's integer x exact with no flag, down to 2^(emin - man_w),
             and its tie at emin - p (half the smallest subnormal) answered
             by roundTiesToAway under rmm as transcend.exp2 has since profile
             3 (the study's model gave +0); expm1's tiny path fma(x, x, x)
             for |x| < 2^-(p+2) with its underflow cases, and -1, or
             -(1 - 2^-p) under rtz and rup, for x <= -(p+2) ln2

The log family (the study's 2.3 and 4; parcel MB2) has the same parts and is
not scaled, a result being always normal and never an overflow:

  reduce     x = 2^E m, m in [1, 2), a subnormal x scaled by 2^p, exactly
             (log1p: m is that of u = 1 + x = u_h + u_l by TwoSum);
             C = round(16 RECIP_SEED(m)) by the magic-number FMA, 8 to 16;
             C = 8 wraps (m' = m/2, C = 16, k = E + 1); c = C/16, exact;
             r = m' c - 1 is ONE FMA and EXACT, |r| < 0.0591 = 2^-4.081
  lookup     L_j = log(16/C), j = C mod 8, two words (three at fp32), the
             same SELECT tree over t's low bits; L_0 = 0
  lowword    log1p, reduction path: r_l = u_l 2^-k c, corrected by
             r_l/(1 + r), 1/(1 + r) by Newton steps from 1 - r, 2^-k taken
             as 0 past k = p + G + 2; at fp32 as a double word with
             rho - rho^2/2. |x| < 15/256 skips the reduction (r = x, k = 0,
             L = 0), the end of the path the study's defect 8 had at 2^-4
  tail,head  Y(r) = log1p(r)/r = sum (-1)^i r^i/(i+1): a single-word tail
             down to K, K double-word steps; at fp32 single, double (K2) and
             triple (K3) word steps
  Z, recon   r Y as a double word; the sum k ln2 + L_j + r Y, with ln 2 in
             three words, the first two TRUNCATED to p - nk bits so that
             k times either is exact (log, log1p); log2: F = L + r Y times
             1/ln2 in two words, then k + it; fp32 sums the terms of three
             words by levels - exactly (a TwoSum chain) down to 2^-48 of the
             scale, by rounded adds below
  final      as the exp family's: R = rnd(V_h + V_l) and the in-lane test
  specials   NaN, +-0 (log, log2: -inf with divideByZero; log1p: the operand),
             the negatives (NaN, invalid), +inf, log1p's -1 (-inf, divideByZero),
             log(1) = +0 and log2(2^k) = k exact with no flag and no mark, and
             log1p's tiny path fma(-x, x, x) for |x| < 2^-(p+2) with its
             underflow cases

The routine runs QUIET, its body, ENDQUIET, then RAISE of its flag word,
as C4's do (cftc/inline.py): the flag word's bits [4:0] are exactly the
operation's IEEE flags, in FLAGS's order, and bit 7 marks a lane the test
could not decide (R24; seq.RAISE_MARK). A marked lane's value is the
routine's best guess, rnd(V_h + V_l), and the caller replays the lane with
the definition. Its error bound is relative, 2^-(p+G) with G the guard:
44 at fp64, 46 at fp128 and fp256, 40 at fp32 (Logan, 2026-10-12, the
study's questions 1 and 2).

Two builders. fp64, fp128 and fp256 hold V as a DOUBLE word. fp32's double
word floors near 2^-44.7, short of 2^-(24+40), so fp32's reduction, table,
head and reconstruction carry THREE words (the study's 2.5).

The order of a fragment's instructions. The builders emit in the design's
order, in which the exp family's triple-word routines keep 33 to 36 values
live at once and its double word's 22 to 25: past seq.py's 32 registers at
fp32, so that routines.program refused them ("no register for the harness");
the log family's keep 21 to 24 and 14 to 18. A fragment is therefore
SCHEDULED (Build.fragment, schedule_order): the same instructions in another
topological order, which keeps 17 to 21 live at fp32 and 11 to 13 at the
double word's formats (LIVE_CAP). The order changes no value; the order-free
digest of the dataflow graph, dag_digest(), shows it. The instrumented form
(Build) keeps the design's order.

No augmented addition: the quad is built without R21 (revision 8's question
9), so every error-free sum is a Fast2Sum (3 instructions) where the
exponents of its two terms are provably ordered and a TwoSum (6) where they
are not, as the study's design has it: the double-word exp holds nine
Fast2Sums and one TwoSum, exp2 nine and none, expm1 ten and two, log, log2 and
log1p K + 3 Fast2Sums and one, none and two TwoSums, counted in
Build.meta["fast_two_sum"] and ["two_sum"]. That is the sense of "TwoSum, not
augadd".

Every constant is DERIVED - from mpmath at 3,000 bits or from an exact
rational - and rounded once. `python -m cft_golden.mathlib --check`
re-derives each constant that the built fragments hold, in integer
arithmetic that shares nothing with the generator or with mpmath, and
exits non-zero on a difference.

The instrumented form. build() returns a Build, which keeps what the
specialised fragment drops: the unpruned body, each instruction's phase,
and the probes (V_h, V_l, Bv, for the scaled exp family the biased exponent
Ek, and the values between). Build.fragment() is the fragment; the error
budget of
python/tests/mathlib_budget.py reads the rest. build(..., plant=name)
builds the fragment with one named fault, for the tests: each plant is a
defect the study's model found in itself or one a check of this file's
tests must see (PLANTS).

Marks, as the study's: every figure in a comment is READ, COMPUTED or
stated as a design; what was MEASURED is in docs/VALIDATION.md's entries for
parcels E1, MB1 and MB2, with their commands.

The trigonometric reduction (parcel M2G1, M2's build, wave 1) is beside the
six and is not one of them: the argument reduction that sin, cos and tan will
share, Payne-Hanek against 2/pi's bits in bank words, ported from the study's
model (docs/studies/M2-trig.md, 2.2 and 2.3; its section below). Its names
are public, and the later waves are briefed against them: TRIG_RANGE,
TRIG_LOST, trig_gates, plan_reduction, ReductionValue, reduction_front,
trig_reduction, reduction_audit, build_reduction, REDUCTION_PLANTS and
check_reduction_constants (`--check`, and `--only reduction`). It adds no
routine to NAMES and moves none of the six: their fragments are the ones they
were. fp32's triple-word reduction (parcel M2F1; G = 40, where this one's tail
refuses) is beside it: plan_reduction_tw, trig_reduction_tw, TRIG_TW_PLANTS and
check_reduction_tw_constants (`--only reduction-tw`), reduction_front's two
switches (rho_half, late_from), and build_reduction(FP32) at G = 40.

sin, cos and tan (parcel M2G2a, M2's build, wave 2, first half) are built on
that reduction, at fp64, fp128 and fp256 (fp32's, parcel M2F2, are the triple
word on M2F1's reduction, below), and are BESIDE the six, not among them:
TRIG_NAMES = ("sin", "cos", "tan") is a second tuple, and NAMES stays
the six. The six's whole battery (test_mathlib.py's SHAPE, digests, the 90-cell
mark-rate statistics, the plant table; mathlib_harness.py, mathlib_family.py;
host/tests/seq_check.py's eighth corpus) iterates NAMES, and LIVE_CAP is the
largest of the six's caps by format, so a routine that joins NAMES joins all of
them at once; the three have their own checks (python/tests/
mathlib_trig_harness.py and test_mathlib_trig.py), their own cap by function
and format (TRIG_LIVE_CAP, Logan's answer 9), and their own plants
(TRIG_PLANTS). build() and fragment() accept either tuple; at fp32 a trig name
is the TRIPLE word at G = 40, Logan's choice of 2026-10-27 from parcel M2X's
measurement, built by parcel M2F2 on M2F1's reduction (V = V0 + V1 + V2, 23
values live at most; TRIG_TW_ROUTINE_PLANTS, plan_trig_tw). The public names
are TRIG_NAMES, TRIG_LIVE_CAP, TRIG_PLANTS, TRIG_TW_ROUTINE_PLANTS, plan_trig,
plan_trig_tw, trig_rho, trig_after and check_trig_constants (`--check`, and
`--only trig`); trig_after() and plan_trig() are the sections fp32's builder
calls (trig_after with abs_by_xor, plan_trig for K and D). The design is
docs/studies/M2-trig.md, 2.1 and 2.4 to 2.6; the construction below IS the
study's model (docs/studies/m2/m2trig.py), ported, and nothing here imports it.

atan, asin, acos and atan2 (parcel M4G1, M4's build, wave 1) are beside all of
these: INV_NAMES = ("atan", "asin", "acos", "atan2") is a third tuple, and
NAMES and TRIG_NAMES stay as they were, for the reason TRIG_NAMES is beside
NAMES (the batteries that iterate them). Every function is sign (C + sigma
atan(n/d)) with 0 <= n <= d, built on ONE core, inv_core (a table of N = 8,
its index from RECIP_SEED with the 63/64 bias, one double-word quotient),
inv_recon and inv_final; parcel M4G1 builds the core and atan at fp64, fp128
and fp256, parcel M4G2 asin and acos and parcel M4G3 atan2 on the same three,
parcel M4F1 the core and atan at fp32 (its triple word: private names, its own
section after atan2's) and parcel M4F2 asin, acos and atan2 there. The public
names are INV_NAMES,
INV_FORMATS, INV_LIVE_CAP, INV_PLANTS, inv_cells, inv_rho, plan_inv,
inv_core, inv_recon, inv_final, build_inv_core and check_inv_constants
(`--check --only inv`); build() and fragment() accept a name that is built, a
lane of a fragment of two or more inputs (atan2's) is a tuple in its inputs'
order for evaluate() and Build.run(). The design is docs/studies/M4-invtrig.md
and Logan's answers of 2026-10-23 (docs/ROADMAP.md, "Logan's answers on M4's
study"); the construction below IS the study's model (docs/studies/m4/
m4inv.py), ported, and nothing here imports it. A change to a public name is
the lead's to approve.

pow and powr (parcel M3G1, M3's build, wave 1) are beside all of these:
POW_NAMES = ("pow", "powr", "pown", "rootn", "compound") is a fourth tuple, and
NAMES, TRIG_NAMES and INV_NAMES stay as they were. Every function is sign 2^t,
t = Y log2 |X|, carried as a double word at fp64, fp128 and fp256 on ONE core,
pow_core (M1's log2 planned at a larger guard GL, the product, M1's exp2 with a
double-word argument, the exact power of two, the rule beside 1 and the
screens); parcel M3G1 builds the core, pow and powr, parcel M3G2 pown, rootn and
compound on the same core at its anchor, parcel M3F1 the triple word at fp32 at
the second; pown and rootn at fp32 are the triple word too (parcel M3F2),
and compound is (parcel M3F3). The public names are POW_NAMES, POW_FORMATS, POW_LIVE_CAP, POW_PLANTS,
plan_pow, pow_core, build_pow_core and check_pow_constants (`--check --only
pow`), and the `n` of build() and fragment(); parcel M3G2's POW_INT_NAMES,
pow_n, POW_CHECK_NS, pow_check_ns, pow_check_attrs and check_pow_n_constants
(`--check --only pow-n`); and parcel M3F1's check_pow_tw_constants (`--check
--only pow-tw`). They are public module attributes and NOT in `__all__`:
test_mathlib_inv_asin.py:142 pins `tuple(__all__)` to M4G1's base, as M4F1's
names are not (test_mathlib_inv_tw.py:118). A lane of pow or powr is a tuple
(x, y) in the build's inputs' order; a lane of pown, rootn or compound is x
alone, n a constant of the fragment.
The design is docs/studies/M3-pow.md and Logan's answers of 2026-11-19
(docs/ROADMAP.md, "Logan's answers on M3's study"); the construction IS the
study's model (docs/studies/m3/m3pow.py), ported, and nothing here imports it.
"""

import argparse
import functools
import hashlib
import heapq
import math
import pathlib
import sys
import types
from fractions import Fraction

import mpmath

from . import asm, routines, seq
from . import softfloat as sf
from .formats import FP32, FP64, FP128, FP256, FpFormat

__all__ = ["fragment", "evaluate", "invariants", "flag_words", "build",
           "build_exp", "build_exp2", "build_expm1", "build_log",
           "build_log2", "build_log1p", "Build", "plan_exp", "plan_exp32",
           "plan_log", "plan_log32", "GUARD", "LIVE_CAP", "PLANTS", "FORMATS",
           "NAMES", "EXP_NAMES", "LOG_NAMES", "PHASE_ORDER", "dag_digest",
           "schedule_order", "check_constants", "main",
           "TRIG_RANGE", "TRIG_LOST", "trig_gates", "plan_reduction",
           "ReductionValue", "reduction_front", "trig_reduction",
           "reduction_audit", "build_reduction", "REDUCTION_PLANTS",
           "check_reduction_constants",
           "plan_reduction_tw", "trig_reduction_tw", "TRIG_TW_PLANTS",
           "check_reduction_tw_constants",
           "TRIG_NAMES", "TRIG_LIVE_CAP", "TRIG_PLANTS", "plan_trig",
           "trig_rho", "trig_after", "check_trig_constants",
           "TRIG_FORMATS", "TRIG_TW_ROUTINE_PLANTS", "plan_trig_tw",
           "INV_NAMES", "INV_FORMATS", "INV_LIVE_CAP", "INV_PLANTS",
           "inv_cells", "inv_rho", "plan_inv", "inv_core", "inv_recon",
           "inv_final", "build_inv_core", "check_inv_constants"]

EXP_NAMES = ("exp", "exp2", "expm1")   # the exp family (parcels E1 and MB1)
LOG_NAMES = ("log", "log2", "log1p")   # the log family (parcel MB2)
# the routines of the six-routine battery: all six, and ONLY the six. NAMES is
# what test_mathlib.py's FUNCS, mathlib_harness.py, mathlib_family.py and
# host/tests/seq_check.py's eighth corpus iterate, and what LIVE_CAP (a cap by
# format) is the largest of; sin, cos and tan are beside it, in TRIG_NAMES, so
# that none of that is run over them by accident (the module docstring)
NAMES = EXP_NAMES + LOG_NAMES
TRIG_NAMES = ("sin", "cos", "tan")     # the radian routines (parcel M2G2a)
# the inverse routines (parcel M4G1 builds the core and atan; M4G2 asin and
# acos, M4G3 atan2): beside NAMES and TRIG_NAMES, not in them, for the same
# reason as TRIG_NAMES
INV_NAMES = ("atan", "asin", "acos", "atan2")
# the pow family (parcel M3G1 builds the core, pow and powr; M3G2 pown, rootn
# and compound): beside NAMES, TRIG_NAMES and INV_NAMES, not in them, for the
# same reason. POW_FORMATS and the rest of its interface are in the section
# "pow and powr" below
POW_NAMES = ("pow", "powr", "pown", "rootn", "compound")
FORMATS = (FP32, FP64, FP128, FP256)
RNE, RTZ, RDN, RUP, RMM = (sf.RND_RNE, sf.RND_RTZ, sf.RND_RDN, sf.RND_RUP,
                           sf.RND_RMM)
ROUNDED = routines.ROUNDED

# The guard G: the error bound is 2^-(p+G) relative (Logan's decisions of
# 2026-10-12, the study's questions 1 and 2, "as recommended").
GUARD = {"fp32": 40, "fp64": 44, "fp128": 46, "fp256": 46}

# The table: N = 8 entries, read by a SELECT tree over bank words (the
# study's question 3).
N = 8
T_BITS = 3

# The bit of the flag word that marks a lane the in-lane test could not
# decide: bit 7, which RAISE reads as the mark (R24).
MARK = seq.RAISE_MARK
# the working precision of every derivation
LN2_BITS = 3000


# ---- exact arithmetic on encodings ----------------------------------------

def _frac(v):
    """An mpmath value as the exact Fraction it is (an mpf is a dyadic
    rational, so no rounding happens here). The sign is read from the mpf
    itself, the first field of its raw tuple: mpmath.libmp.to_man_exp
    returns the mantissa UNSIGNED by default (mpmath 1.3; 1.4 deprecates
    that default), which turns every negative value positive (through
    profile 3 the pool generators of vectors.py and
    host/tests/transcend_check.py took it so on the negative thresholds
    n ln2 and lost their signs: parcel E1's entry; since profile 3.1 they
    read the raw tuple as this does and call to_man_exp nowhere: parcel
    PS's)."""
    sign, man, ex, _bc = v._mpf_
    if not man and ex:
        raise ValueError(f"{v} is not a finite number")
    q = Fraction(int(man)) * (Fraction(2) ** int(ex))
    return -q if sign else q


def _enc(fmt: FpFormat, value, rnd=RNE):
    """The bits of the exact rational `value` rounded ONCE into fmt under
    rnd (zero is +0). The quotient is taken with eight guard bits and the
    remainder folded into a sticky bit below them, so round_pack sees the
    value's rounding position with the exact tie and sticky information."""
    v = Fraction(value)
    if v == 0:
        return 0
    sign = 1 if v < 0 else 0
    n, d = abs(v).numerator, abs(v).denominator
    e = n.bit_length() - d.bit_length() - fmt.prec - 8
    q, r = divmod(n, d << e) if e >= 0 else divmod(n << -e, d)
    return sf.round_pack(fmt, sign, (q << 1) | (1 if r else 0), e - 1, rnd)[0]


def _dec(fmt: FpFormat, bits):
    """The exact value of a finite encoding."""
    u = sf.unpack(fmt, bits)
    if u.kind == sf.ZERO:
        return Fraction(0)
    if u.kind in (sf.INF, sf.NAN):
        raise ValueError(f"{bits:#x} is not finite at {fmt.name}")
    v = Fraction(u.m) * (Fraction(2) ** u.e)
    return -v if u.sign else v


def _enc_exact(fmt: FpFormat, value):
    """_enc, refusing a value the format does not hold exactly."""
    bits = _enc(fmt, value)
    if _dec(fmt, bits) != Fraction(value):
        raise ValueError(f"{value} is not exact at {fmt.name}")
    return bits


def _pow2(fmt: FpFormat, k):
    """2^k as an encoding (exact: the format holds it)."""
    return _enc_exact(fmt, Fraction(2) ** k)


def _words(fmt: FpFormat, value, n):
    """`value` as n words, each the nearest to what is left: w0 = RN(v),
    w1 = RN(v - w0), ... as encodings."""
    v = Fraction(value)
    out = []
    for _ in range(n):
        b = _enc(fmt, v)
        out.append(b)
        v -= _dec(fmt, b)
    return out


def _truncated(fmt: FpFormat, value, nbits):
    """`value` truncated toward zero to `nbits` significant bits, exactly
    representable: so n * it is exact for any n of up to p - nbits bits."""
    v = Fraction(value)
    sign = -1 if v < 0 else 1
    v = abs(v)
    e = v.numerator.bit_length() - v.denominator.bit_length()
    while Fraction(2) ** e > v:
        e -= 1
    while Fraction(2) ** (e + 1) <= v:
        e += 1
    sc = Fraction(2) ** (nbits - 1 - e)
    t = Fraction(math.floor(v * sc)) / sc
    return _enc_exact(fmt, sign * t)


# ---- the constants, derived -------------------------------------------------

@functools.lru_cache(maxsize=None)
def _ln2():
    """ln 2 to 3,000 bits, as the exact rational it is."""
    with mpmath.workprec(LN2_BITS):
        return _frac(mpmath.log(2))


@functools.lru_cache(maxsize=None)
def _two_to_eighth(j):
    """2^(j/8) to 3,000 bits, as the exact rational it is."""
    with mpmath.workprec(LN2_BITS):
        return _frac(mpmath.mpf(2) ** (mpmath.mpf(j) / N))


def _coefficient(i):
    """The Taylor coefficient of r^i in Y(r) = (e^r - 1)/r, 1/(i+1)!:
    exact."""
    return Fraction(1, math.factorial(i + 1))


def _n_width(fmt: FpFormat):
    """nb: the bit width of the largest |n| the screens let through. The
    first Cody-Waite word holds p - nb bits, so n times it is exact. The
    overflow screen is (emax + 1) ln2 and the underflow screen (emin - p)
    ln2, so |n| is under N (max(emax + 1, p - emin) + 4): four more than
    the screens reach, for the rounding of n at their ends."""
    nmax = N * (max(fmt.emax + 1, -(fmt.emin - fmt.prec)) + 4)
    return nmax.bit_length()


def _screens(fmt: FpFormat):
    """(XOVF, XUNF) as encodings: the overflow screen RU((emax+1) ln 2)
    and the underflow screen RD((emin-p) ln 2). x >= XOVF gives e^x above
    2^(emax+1), an overflow under every attribute; x <= XUNF gives e^x
    below 2^(emin-p), under half the smallest subnormal. ln 2 is
    irrational, so neither screen is ever an equality."""
    l2 = _ln2()
    return (_enc(fmt, (fmt.emax + 1) * l2, RUP),
            _enc(fmt, (fmt.emin - fmt.prec) * l2, RDN))


def _screens_exp2(fmt: FpFormat):
    """(XOVF, XUNF) of exp2 as encodings: emax + 1 and emin - p, both exact
    (an integer of under 20 bits). x >= XOVF gives 2^x >= 2^(emax+1), an
    overflow under every attribute; x <= XUNF gives 2^x <= 2^(emin-p), at
    most half the smallest subnormal. At x = XUNF itself 2^x IS half of it,
    the tie between +0 and the smallest subnormal, which rmm (roundTiesToAway)
    rounds to the subnormal: the builder answers that one lane apart (the
    screen's quarter rounds to +0), as transcend.exp2 has since profile 3."""
    return (_enc_exact(fmt, fmt.emax + 1), _enc_exact(fmt, fmt.emin - fmt.prec))


def _screen_expm1(fmt: FpFormat):
    """XM1 as an encoding: RD(-(p+2) ln 2). x <= XM1 gives e^x under
    2^-(p+2), so expm1(x) lies within 2^-(p+2) of -1, nearer than half of the
    spacing 2^-p below 1: the answer is -1, or -(1 - 2^-p) under rtz and rup,
    never anything else. ln 2 is irrational, so the screen is never an
    equality."""
    return _enc(fmt, -(fmt.prec + 2) * _ln2(), RDN)


# ---- the log family's constants (parcel MB2) ---------------------------------

# The log family's reduction (the study's 2.3) leaves |r| < 0.0590820 = 2^-4.081
# over all 512 cells of RECIP_SEED, at C = 9 (the study's rmax.py; COMPUTED
# again, exactly, by --check from the seed table). RHO_LOG is that bound
# rounded up, the model's RHO = 0.0592, and the one rho of the family's plan.
# log1p's r = x path ends at SMALL_LOG = 15/256 = 0.0586, under it, so one
# (K, D) serves every path of the family; the first model's end at 2^-4 was
# past it (defect 8, the study's 3.6).
RHO_LOG = Fraction(592, 10000)
SMALL_LOG = Fraction(15, 256)


@functools.lru_cache(maxsize=None)
def _log16(C):
    """log(16/C) to 3,000 bits, as the exact rational it is, for C = 9 to 16
    (0 at C = 16): the table's values."""
    if C == 16:
        return Fraction(0)
    with mpmath.workprec(LN2_BITS):
        return _frac(mpmath.log(mpmath.mpf(16) / C))


@functools.lru_cache(maxsize=None)
def _inv_ln2():
    """1/ln 2 to 3,000 bits, as the exact rational it is."""
    with mpmath.workprec(LN2_BITS):
        return _frac(1 / mpmath.log(2))


def _log_coefficient(i):
    """The Taylor coefficient of r^i in Y(r) = log1p(r)/r, (-1)^i/(i+1):
    exact."""
    return Fraction((-1) ** i, i + 1)


def _k_width(fmt: FpFormat):
    """nk: the bit width of the largest |k| the log family's sum sees, with
    two to spare: the first two words of ln 2 hold p - nk bits each, so that
    k times either is exact (the study's 2.3). k is the exponent of x (of
    1 + x for log1p), at most emax + 1 and, for a subnormal x scaled by 2^p,
    at least emin - man_w; the bound used is the larger of emax + 1 and p - emin,
    plus 2."""
    kmax = max(fmt.emax + 1, -(fmt.emin - fmt.prec)) + 2
    return kmax.bit_length()


# ---- the plan: K and D ------------------------------------------------------

def _rho(fmt: FpFormat, cushion_bits):
    """The reduction's bound on |r_h|: (1/2 + 2^-cushion) ln2/N. The
    cushion covers the magic-number FMA picking the neighbour of the
    nearest n, which happens only where x 8/ln2 is within the rounding of
    8/ln2 times |n| of a half-integer: that is 2^(nb-p) of a unit, and the
    cushion exceeds it."""
    return (Fraction(1, 2) + Fraction(1, 2 ** cushion_bits)) * _ln2() / N


def _cushion(fmt: FpFormat):
    """30 bits at fp64 and wider, where 2^(nb-p) is 2^-39 or less; 12 at
    fp32, where it is 2^-13."""
    return 12 if fmt.prec <= 24 else 30


def plan_exp(fmt: FpFormat, G, rel_z=False):
    """(K, D) for the double-word exp family: K double-word head steps and a
    single-word tail to degree D of Y, the smallest whose estimated bound
    is two bits under 2^-(p+G): the tail through r^(K+1),
    2u rho^(K+1)/(K+1)! (u = 2^-p), within half the target, and with the
    truncation rho^(D+2)/(D+2)! (1 + rho) and the double word's own floor
    10 u^2 under the target (the study's 3.2). Exact rational arithmetic,
    so the plan is the same on every platform. `rel_z` plans expm1, whose
    n = 0 lanes are bounded relative to Z = r Y, not to V = 1 + Z: one factor
    rho fewer in the tail and in the truncation (the study's 3.2, K = 8)."""
    p = fmt.prec
    u = Fraction(1, 2 ** p)
    rho = _rho(fmt, _cushion(fmt))
    target = Fraction(1, 2 ** (p + G + 2))
    floor = 10 * u * u
    if floor >= target:
        raise ValueError(f"G = {G} is past the double word's floor at "
                         f"{fmt.name}: 10 u^2 = 2^{math.log2(floor):.1f}")
    extra = 0 if rel_z else 1

    def tail(K):
        return 2 * u * rho ** (K + extra) / math.factorial(K + 1)

    def trunc(D):
        return rho ** (D + 1 + extra) / math.factorial(D + 2) * (1 + rho)
    K = 1
    while tail(K) > target / 2 and K < 60:
        K += 1
    D = K
    while tail(K) + trunc(D) + floor > target and D < 150:
        D += 1
    return K, D


def plan_log(fmt: FpFormat, G):
    """(K, D) for the double-word log family: K double-word head steps and a
    single-word tail to degree D of Y(r) = log1p(r)/r, the smallest whose
    estimated bound is two bits under 2^-(p+G): the tail, 2u rho^K/(K+1)
    (u = 2^-p; the log family's V is about r Y, so a partial sum enters
    scaled by rho^K, not exp's rho^(K+1)), within half the target, and with
    the truncation rho^(D+1)/((D+2)(1 - rho)) and the double word's own
    floor 12 u^2 under the target (the study's 3.2). Exact rational
    arithmetic, so the plan is the same on every platform: (11, 23) at fp64
    and G = 44, (12, 38) and (12, 68) at fp128 and fp256 and G = 46, the
    study's figures."""
    p = fmt.prec
    u = Fraction(1, 2 ** p)
    rho = RHO_LOG
    target = Fraction(1, 2 ** (p + G + 2))
    floor = 12 * u * u
    if floor >= target:
        raise ValueError(f"G = {G} is past the double word's floor at "
                         f"{fmt.name}: 12 u^2 = 2^{math.log2(floor):.1f}")

    def tail(K):
        return 2 * u * rho ** K / (K + 1)

    def trunc(D):
        return rho ** (D + 1) / ((D + 2) * (1 - rho))
    K = 1
    while tail(K) > target / 2 and K < 60:
        K += 1
    D = K
    while tail(K) + trunc(D) + floor > target and D < 200:
        D += 1
    return K, D


def plan_log32(fmt: FpFormat, G):
    """(K3, K2, D) for the triple-word log family at fp32 (new design: the
    study models only exp there): K3 triple-word head steps, then K2
    double-word steps, then a single-word tail to degree D of Y(r) =
    log1p(r)/r, as plan_exp32 plans exp's, with the log family's weights. A
    partial sum y_i enters V = r Y scaled by r^i relative to V (not exp's
    rho^(i+1)), its coefficient is 1/(i+1) and a w-word step keeps about
    24 w - 2 bits of relative accuracy, so y_i needs
    need(i) = (p + G + 2) + log2(rho^i 2/(i+1)) bits: K3 is the first i
    whose need fits two words less two bits, K3 + K2 the first that fits one
    word less two; D the first degree whose truncation
    rho^(D+1)/((D+2)(1 - rho)) is under 2^-(p+G+3). Exact rational
    arithmetic."""
    p = fmt.prec
    rho = RHO_LOG

    def fits(i, bits):
        return rho ** i * 2 / (i + 1) <= Fraction(2) ** (bits - (p + G + 2))
    D = 1
    while rho ** (D + 1) / ((D + 2) * (1 - rho)) > Fraction(1, 2 ** (p + G + 3)):
        D += 1
    K3 = 0
    while not fits(K3, 2 * p - 2):
        K3 += 1
    K23 = K3
    while not fits(K23, p - 2):
        K23 += 1
    return K3, K23 - K3, D


# ---- the builder ------------------------------------------------------------

# Faults, for the tests: build(name, ..., plant=name) builds the fragment with
# one of them. Each is a defect the study's model found in itself (section
# 3.6) or the study's table of plants (section 8), or one a check of
# python/tests/test_mathlib.py needs to see fail. The value is (the families
# it applies to: "dw" the double word's, "tw" fp32's triple word; the
# routines it applies to; what it is).
_EXPS = "exp exp2 expm1"
_LOGS = "log log2 log1p"
_ALL = _EXPS + " " + _LOGS
PLANTS = {
    "table_entry": ("dw tw", _ALL, "the table's entry j = 3, high word one "
                    "ulp off (T_3 = 2^(3/8); log's L_3 = log(16/11)): the "
                    "study's first plant"),
    "c1_ulp": ("dw tw", "exp expm1", "the reduction's first word C1 one ulp "
               "off (the second)"),
    "bound_loose": ("dw tw", _ALL, "the in-lane bound 2^-40 smaller: Bv = "
                    "2^-(p+G+40) |V_h| (the third)"),
    "bound_wide": ("dw tw", _ALL, "the in-lane bound 2^16 times wider: marks "
                   "far more lanes than the law allows"),
    "bound_half": ("dw tw", _ALL, "the in-lane bound half as wide: Bv = "
                   "2^-(p+G+1) |V_h|"),
    "bound_double": ("dw tw", _ALL, "the in-lane bound twice as wide: Bv = "
                     "2^-(p+G-1) |V_h|"),
    "mark_silenced": ("dw tw", _ALL, "the mark never ORed into the flag word "
                      "(the fifth)"),
    "mark_forced": ("dw tw", _ALL, "the in-lane test's verdict forced to "
                    "'not decided': every lane of the main path marked"),
    "rl_through_y": ("dw", _EXPS, "defect 1: r_l carried through Y(r_h), not "
                     "e^(r_h)"),
    "c3_dropped": ("dw", "exp expm1", "Cody-Waite in two words: n C3 dropped "
                   "from r's low word (defect 2's kind, in exp's reduction)"),
    "tiny_gate_off": ("dw tw", "exp exp2", "the tiny-argument gate removed "
                      "(the study's tenth)"),
    "screen_ulp": ("dw tw", _EXPS, "the overflow screen one ulp low"),
    "head_short": ("dw", _ALL, "two fewer double-word head steps (K - 2)"),
    "tininess_klt_only": ("dw tw", "exp exp2", "tininess decided on k alone, "
                          "not after rounding"),
    "c0_wrong": ("dw tw", "exp exp2", "the fixed grid's offset at k = emin "
                 "2^-3, not 2^-4: C + V reaches 2 and the grid doubles"),
    "square_term_dropped": ("tw", _EXPS, "fp32: the square term of "
                            "e^(r1+r2) - 1 dropped (the study's defect 7)"),
    "two_sum_all": ("dw tw", _ALL, "every Fast2Sum built as a TwoSum: the "
                    "same values, 3 more instructions each, counted "
                    "otherwise"),
    "abs_by_copysign": ("dw tw", _ALL, "|x| built as copysign(x, +0): the "
                        "same values, an opcode outside the design's set"),
    "odd_dropped": ("dw tw", "exp exp2", "the fixed grid's round-to-odd of "
                    "V_l's share built as round-to-nearest: V_l is lost "
                    "where V_h is exactly on a half-grid point and |V_l| is "
                    "under half an ulp of the remainder, and no argument is "
                    "known to reach such a state (check_fixed_grid hands it "
                    "one)"),
    # exp2's own (parcel MB1)
    "exact_no_j": ("dw tw", "exp2", "exp2's exact test without j = 0: "
                   "r' = 0 alone takes x = j/8 for an integer (the study's "
                   "defect 6)"),
    "tie_screen": ("dw tw", "exp2", "the study's screen at x = emin - p "
                   "under rmm: the tie between +0 and the smallest "
                   "subnormal answered +0, as transcend.exp2 did before "
                   "profile 3"),
    "ln2_ulp": ("dw tw", "exp2", "exp2's reduction off by one ulp: the "
                "first word of ln 2 one ulp off"),
    "ln2_short": ("dw tw", "exp2", "ln 2 one word short in r = r' ln 2 "
                  "(the double word's low word, the triple word's third)"),
    # expm1's own (parcel MB1)
    "tiny_path_off": ("dw tw", "expm1 log1p", "the tiny path removed (expm1's "
                      "fma(x, x, x), log1p's fma(-x, x, x)): the main path "
                      "answers |x| < 2^-(p+2)"),
    "m1_screen_off": ("dw tw", "expm1", "the clamp to -1 removed: the main "
                      "path answers x <= -(p+2) ln 2"),
    "m1_answer_rne": ("dw tw", "expm1", "the clamp's answer -1 under every "
                      "attribute, not -(1 - 2^-p) under rtz and rup"),
    "clamp_low": ("dw tw", "expm1", "2^-k taken as 0 four k early, beyond "
                  "p + G - 2, where it is over the bound"),
    "ea_dropped": ("dw tw", "expm1", "the TwoSum error of T_h - 2^-k left "
                   "out of V"),
    "nminn_dropped": ("dw tw", "expm1", "the tiny path's underflow at "
                      "x = -2^emin under rtz and rup left out"),
    # the log family's own (parcel MB2)
    "ln2_two_words": ("dw tw", "log log1p", "defect 2: ln 2 one word short in "
                      "the sum - at the double word the first of p - nk bits "
                      "and the second of p, as the first model had it (k ln 2 "
                      "short by up to 2^3 times the bound), at fp32 the third "
                      "word dropped"),
    "ln2h_ulp": ("dw tw", "log log1p", "the sum's k ln 2 off by one ulp: the "
                 "first word of ln 2 one ulp off, so that k times it is not "
                 "exact"),
    "il2_short": ("dw tw", "log2", "log2's 1/ln 2 one word short: the low "
                  "word left out (fp32: the third)"),
    "il2h_ulp": ("dw tw", "log2", "log2's 1/ln 2 off by one ulp: the first "
                 "word one ulp off"),
    "r_ulp": ("dw tw", _LOGS, "the reduction off by one ulp: r = m' c - 1 "
              "times (1 + 2^-(p-1)), no longer exact"),
    "wrap_off": ("dw tw", _LOGS, "the wrap of C = 8 removed: m' = m, c = 1/2 "
                 "and k not incremented"),
    "small_2m4": ("dw tw", "log1p", "defect 8: log1p's r = x path out to "
                  "|x| < 2^-4, past rho"),
    "ul_dropped": ("dw tw", "log1p", "the low word u_l of 1 + x left out of "
                   "the reduction path"),
    "newton_short": ("dw", "log1p", "one Newton step fewer in 1/(1 + r): the "
                     "low word's correction accurate to 2^-33 only"),
    "rho2_dropped": ("tw", "log1p", "fp32: the square term of log1p(rho) = "
                     "rho - rho^2/2 dropped from the low word's correction "
                     "(2^-49 at fp32, far over the bound)"),
    "p2mk_unclamped": ("dw tw", "log1p", "2^-k built for every k, not taken "
                       "as 0 beyond p + G + 2 (defect 5: a NaN at "
                       "max_normal)"),
    "pminn_dropped": ("dw tw", "log1p", "the tiny path's underflow at "
                      "x = +2^emin under rtz and rdn left out"),
    "exact_x_one": ("dw tw", "log2", "log2's exact test as log's: x = 1 "
                    "alone, not every power of two"),
    # the scheduler's (parcel MB1): the reorder of the specialised body
    "reorder_misnumbered": ("dw tw", _ALL, "a reorder that renumbers one "
                            "operand wrong: still a topological order, but "
                            "one value changes"),
    "reorder_forward": ("dw tw", _ALL, "a reorder that puts one instruction "
                        "before an operand it reads"),
}


class Build:
    """A routine under construction and, finished, its instrumented form.

    The body is straight-line SSA in C4's shape: instruction i defines value
    i, each (opcode, attribute, srcs), a src ("in", name), ("v", i) or
    ("w", name). An instruction is hash-consed on (opcode, attribute,
    operands) as cftc's inliner shares them, and routines.simplify's rules
    apply as it is made, so a SELECT on a word, a SELECT of one value twice
    and an IOR of a value with itself are never emitted.

    Beside the body it keeps, and Build.fragment() drops:
      phase_of  the phase each instruction was made in (the study's section
                5.1 counts by these: classify, reduce, lookup, scale, tail,
                head, Z, recon, final, fixed-grid, special)
      probes    {name: ref}: the values the error budget reads, V_h, V_l,
                Bv, Ek, and the ones between
      roles     {role: ref}: every DERIVED constant (a table word, a
                Cody-Waite word, a coefficient, a screen, 2^-(p+G), ...) by
                what it is, so that `--check` can re-derive each
      words     every word made, used or not, {name: bits}
      meta      the parameters (G, K, D, the scale offset OFF, ...)
    """

    def __init__(self, fmt: FpFormat, rnd: int, name: str):
        self.fmt = fmt
        self.rnd = rnd
        self.name = name
        self.inputs = ("a",)
        self.body = []
        self.phase_of = []
        self.words = {}
        self.word_of = {}
        self.roles = {}
        self.probes = {}
        self.meta = {}
        self.phase = "setup"
        self.result = None
        self.flags = None
        self._keyed = {}
        self._eft = {"two_sum": 0, "fast_two_sum": 0}
        self._fired = set()          # the plants whose fault was reached

    # ---- words ----
    def word(self, bits, name=None):
        """The ref of the bank word holding `bits`: one word for each
        distinct bit pattern, named for the first request."""
        bits &= (1 << self.fmt.width) - 1
        if bits in self.word_of:
            return ("w", self.word_of[bits])
        nm = name or f"K{len(self.words)}"
        while nm in self.words:
            nm += "'"
        self.words[nm] = bits
        self.word_of[bits] = nm
        return ("w", nm)

    def const(self, role, bits, name=None):
        """word(), recording `role` for the check of the constants."""
        ref = self.word(bits, name or role)
        self.roles[role] = ref
        return ref

    def bits_of(self, s):
        return self.words[s[1]] if s[0] == "w" else None

    # ---- instructions ----
    def ins(self, op, srcs, rnd=None):
        if op in ROUNDED and rnd is None:
            rnd = RNE
        if op not in ROUNDED:
            rnd = None
        srcs = tuple(srcs)
        same = routines.simplify(op, srcs, self.bits_of, self.fmt.sign_mask)
        if same is not None:
            return same
        key = (op, rnd, srcs)
        if key in self._keyed:
            return self._keyed[key]
        self.body.append(key)
        self.phase_of.append(self.phase)
        ref = ("v", len(self.body) - 1)
        self._keyed[key] = ref
        return ref

    # The opcodes, operands in asm.OP_FIELDS' order (ADD and SUB read a and
    # c, MUL a and b, SELECT is c ? a : b).
    def fma(self, a, b, c, rnd=RNE):
        return self.ins(sf.OP_FMA, (a, b, c), rnd)

    def add(self, a, c, rnd=RNE):
        return self.ins(sf.OP_ADD, (a, c), rnd)

    def sub(self, a, c, rnd=RNE):
        return self.ins(sf.OP_SUB, (a, c), rnd)

    def mul(self, a, b, rnd=RNE):
        return self.ins(sf.OP_MUL, (a, b), rnd)

    def neg(self, a):
        return self.ins(sf.OP_NEG, (a,))

    def fmin(self, a, c):
        """MIN (parcel M2G2a: sin's and cos's clamp)."""
        return self.ins(sf.OP_MIN, (a, c))

    def fmax(self, a, c):
        """MAX (parcel M2G2a: sin's and cos's clamp)."""
        return self.ins(sf.OP_MAX, (a, c))

    def fabs(self, a):
        if self.meta.get("plant") == "abs_by_copysign":
            return self.ins(sf.OP_COPYSIGN, (a, self.word(0, "ZERO")))
        return self.ins(sf.OP_ABS, (a,))

    def sel(self, a, b, c):
        return self.ins(sf.OP_SELECT, (a, b, c))

    def cmplt(self, a, b):
        return self.ins(sf.OP_CMPLT, (a, b))

    def cmple(self, a, b):
        return self.ins(sf.OP_CMPLE, (a, b))

    def cmpeq(self, a, b):
        return self.ins(sf.OP_CMPEQ, (a, b))

    def iand(self, a, b):
        return self.ins(sf.OP_IAND, (a, b))

    def ior(self, a, b):
        return self.ins(sf.OP_IOR, (a, b))

    def ixor(self, a, b):
        return self.ins(sf.OP_IXOR, (a, b))

    def iadd(self, a, b):
        return self.ins(sf.OP_IADD, (a, b))

    def isub(self, a, b):
        return self.ins(sf.OP_ISUB, (a, b))

    def ishl(self, a, b):
        return self.ins(sf.OP_ISHL, (a, b))

    def ishr(self, a, b):
        return self.ins(sf.OP_ISHR, (a, b))

    def icmplt(self, a, b):
        return self.ins(sf.OP_ICMPLT, (a, b))

    def recip_seed(self, a):
        """About 1/a to 2^-8.5 from the 512-entry table (the log family's
        reduction reads it, as divfull does)."""
        return self.ins(sf.OP_RECIP_SEED, (a,))

    # ---- the error-free transformations (no augadd: question 9) ----
    def two_sum(self, a, c):
        """(s, e): s = RN(a + c) and e the exact error, any exponents
        (Knuth's six)."""
        self._eft["two_sum"] += 1
        s = self.add(a, c)
        a1 = self.sub(s, c)
        b1 = self.sub(s, a1)
        return s, self.add(self.sub(a, a1), self.sub(c, b1))

    def two_diff(self, a, nc):
        """(s, e): s = RN(a - nc) and e the exact error, a - nc = s + e,
        for any exponents: Knuth's six with the second operand given
        negated, as the products and errors of the double word are (nc = -c,
        so TwoSum(a, c) without a NEG)."""
        self._eft["two_sum"] += 1
        s = self.sub(a, nc)
        a1 = self.add(s, nc)
        b1 = self.sub(s, a1)
        da = self.sub(a, a1)
        dcn = self.add(nc, b1)
        return s, self.sub(da, dcn)

    def fast_two_sum(self, a, c):
        """(s, e) for |a| >= |c| or a = 0 (Dekker's three)."""
        if self.meta.get("plant") == "two_sum_all":
            return self.two_sum(a, c)
        self._eft["fast_two_sum"] += 1
        s = self.add(a, c)
        return s, self.sub(c, self.sub(s, a))

    # ---- finishing ----
    def finish(self, result, flags):
        self.result, self.flags = result, flags
        self.meta.update(self._eft)
        return self

    def live_indices(self):
        """The indices of the body the specialised fragment keeps, in
        order: the values the result or the flag word reaches."""
        need, stack = set(), [s for s in (self.result, self.flags)
                              if s[0] == "v"]
        while stack:
            v = stack.pop()
            if v not in need:
                need.add(v)
                stack.extend(s for s in self.body[v[1]][2] if s[0] == "v")
        return [i for i in range(len(self.body)) if ("v", i) in need]

    def fragment(self, schedule=True):
        """The specialised routines.Fragment: C4's own specialise() over
        the body - which drops the values neither the result nor the flag
        word reaches and the words they alone read - named for the routine,
        and then SCHEDULED: the same instructions in the order
        schedule_order() gives, so that the fragment keeps few values live at
        once (a pure permutation, shown by dag_digest()). `schedule=False`
        is the design's own order, the one the instrumented form keeps and
        the study's model emitted."""
        f = routines.specialise(routines.Fragment(
            self.meta.get("fn", "exp"), self.fmt, self.rnd, self.inputs,
            self.body, self.result, self.flags, self.words, "read"))
        if not schedule:
            return f
        keep = self.live_indices()
        if len(keep) != len(f.body):
            raise AssertionError(
                f"{self.name}: specialise() changed the body, {len(keep)} "
                f"live values of the build, {len(f.body)} instructions")
        order = schedule_order(f, [self.phase_of[i] for i in keep])
        g = permuted(f, order)
        plant = self.meta.get("plant")
        if plant == "reorder_misnumbered":
            g = _misnumbered(g)
        elif plant == "reorder_forward":
            g = _forward(g)
        return g

    def run(self, x, want=(), over=None):
        """One lane through the UNPRUNED body: (result bits, flag word,
        {probe: bits}) for the probes named in `want`. The result and the
        flag word are the specialised fragment's, value for value. `x` is an
        encoding, or for a build of two or more inputs a tuple of encodings in
        self.inputs' order (parcel M4G1).

        `over`, {probe name: bits}, replaces those probes' values as the
        body reaches them, so that what follows them runs on a state no
        argument is known to reach: python/tests/mathlib_harness's
        check_fixed_grid hands the fixed grid a V_h exactly on a half-grid
        point. A probe must be a value of the body, not a word, and what the
        body computes from a replaced probe is computed again: V_l is built
        from V_h, so replace both."""
        pos = {}
        for name, bits in (over or {}).items():
            ref = self.probes[name]
            if ref[0] != "v":
                raise ValueError(f"probe {name!r} is not a value of the body")
            pos[ref[1]] = bits & ((1 << self.fmt.width) - 1)
        vals = _values(self.fmt, self.body, self.words, x, pos, self.inputs)
        get = _getter(vals, self.words, x, self.inputs)
        return (get(self.result), get(self.flags),
                {k: get(self.probes[k]) for k in want if k in self.probes})


def _getter(vals, words, x, inputs=None):
    """The lane's value reader. `x` is an encoding, read for every ("in",
    name) source (the one-input fragments), or, for a fragment of two or more
    inputs (parcel M4G1), a tuple of encodings in `inputs` order, each name
    its own."""
    if isinstance(x, tuple):
        if inputs is None or len(inputs) != len(x):
            raise ValueError(f"a lane of {len(x)} inputs for a fragment of "
                             f"{None if inputs is None else len(inputs)}")
        lane = dict(zip(inputs, x))

        def get(s):
            if s[0] == "v":
                return vals[s[1]]
            if s[0] == "in":
                return lane[s[1]]
            return words[s[1]]
        return get
    if inputs is not None and len(inputs) > 1:
        raise ValueError(f"a fragment of {len(inputs)} inputs "
                         f"{tuple(inputs)} takes a tuple of encodings, not "
                         f"one")

    def get(s):
        if s[0] == "v":
            return vals[s[1]]
        if s[0] == "in":
            return x
        return words[s[1]]
    return get


def _values(fmt, body, words, x, over=None, inputs=None):
    """Every instruction's value on one lane, through softfloat.compute as
    seq.py's ALU calls it: a, b and c are the operand fields the opcode
    reads, the attribute is the instruction's (RNE where it has none).
    `over` {instruction index: bits} takes the place of those values. `x` and
    `inputs` as _getter's."""
    vals = []
    get = _getter(vals, words, x, inputs)
    for i, (op, r, srcs) in enumerate(body):
        if over and i in over:
            vals.append(over[i])
            continue
        ops = {"ra": 0, "rb": 0, "rc": 0}
        for s, field in zip(srcs, asm.OP_FIELDS[op]):
            ops[field] = get(s)
        vals.append(sf.compute(fmt, op, ops["ra"], ops["rb"], ops["rc"],
                               RNE if r is None else r)[0])
    return vals


# ---- the order of the body: the scheduler -----------------------------------
#
# The builders emit in the design's order, the study's: the classification
# first, the scale words and the table before the polynomial, the specials'
# conditions all computed at the start and read at the end. That order keeps
# many values live at once - 22 or 23 at the double word's formats and 33 or
# 34 at fp32 for exp (MEASURED, parcel E1) - and seq.py has 32 registers: the
# triple word's exp did not fit routines.program's allocation, "no register
# for the harness". The values a fragment computes do not depend on the order
# of its instructions, only on the dataflow, so the fragment is emitted in
# another: a topological order that keeps fewer values live. Nothing else
# changes - not an operand, an attribute or a word - and dag_digest() shows
# it: the order-free digest of the dataflow graph is the design's.
#
# Two orders are tried and the one that keeps fewer values live is taken (the
# first on a tie):
#   by phase   Kahn's algorithm taking, of the instructions ready, the one of
#              the earliest phase in PHASE_ORDER (then the earliest in the
#              design's order). The reduction runs first, whole, since it
#              collapses many partial sums into a few words; the polynomial
#              next; the table, the reconstruction and the scale words just
#              before they are read; the classification last, since the
#              specials that read it come last and it reads only x.
#   by depth   a depth-first walk from the flag word and then the result,
#              each instruction emitted just before its first reader, the
#              operand with the larger set of ancestors first (parcel E1's
#              finding: it keeps 11 live at the double word's formats and 25
#              at fp32, where the reduction's partial sums wait for r_1 and
#              r_2 across the polynomial).
# Neither is optimal and none is claimed to be: the live count is measured and
# pinned per fragment (test_mathlib.py's SHAPE), and LIVE_CAP is its maximum.

PHASE_ORDER = ("setup", "reduce", "red-setup", "red-window", "red-products",
               "red-coarse", "red-mid",
               # fp32's triple-word reduction (parcel M2F1): the late products
               # of positions 4 to 8 after the mid sum's first half, and the
               # triple word t after the lows, each in the model's place
               # (docs/studies/m2/tw32.py). Nothing of the six, of M2G1's
               # reductions or of M2G2a's fragments is built in these, so
               # their relative order, and what the scheduler takes from it,
               # is as it was.
               "red-products-low", "red-lower", "red-triple",
               "red-scale", "red-small",
               # atan, asin, acos and atan2 (parcel M4G1): the front, asin's
               # and acos's root, the index, the double-word numerator and
               # denominator, atan(s) and the table. z, tail, head, quotient,
               # recon, final, classify and special are the names below, in
               # the places the pins keep them. With these seven in this one
               # block schedule_order takes the design's order for atan, asin
               # and acos and the depth-first order for atan2 (below).
               "front", "sqrt", "index", "num", "den", "atan_s", "table",
               "lowword", "tail", "head", "head2", "head3", "Z", "lookup",
               "recon", "scale", "fixed-grid",
               # sin, cos and tan (parcel M2G2a): the squared reduced
               # argument, S's and C's tails and heads, sin(r) and cos(r), the
               # quadrant's select, tan's quotient; and, after "classify", the
               # range's mark. Nothing of the six is built in these.
               "z", "S-tail", "S-head",
               # fp32's triple-word polynomials (parcel M2F2): the double-word
               # steps (head2) and the triple-word steps (head3) of S and of C,
               # in the model's places (docs/studies/m2/tw32.py), after the
               # double word's S-head and C-head, which they do not displace
               "S-head2", "S-head3",
               "C-tail", "C-head", "C-head2", "C-head3", "sincos",
               "select", "quotient",
               "final", "classify", "range", "special")


def permuted(f, order):
    """The fragment f with its body in `order`, a permutation of the body's
    indices: value references renumbered, nothing else changed. It does not
    check that the order is topological; invariants() does."""
    n = len(f.body)
    if sorted(order) != list(range(n)):
        raise ValueError("the order is not a permutation of the body")
    new = {old: k for k, old in enumerate(order)}
    body = []
    for old in order:
        op, r, srcs = f.body[old]
        body.append((op, r, tuple(("v", new[s[1]]) if s[0] == "v" else s
                                  for s in srcs)))
    return routines.Fragment(f.op, f.fmt, f.rnd, f.inputs, body,
                             ("v", new[f.result[1]]), ("v", new[f.flags[1]]),
                             f.words, f.stage)


def _ranked_order(f, phases):
    rank = {p: k for k, p in enumerate(PHASE_ORDER)}
    n = len(f.body)
    indeg, users = [0] * n, [[] for _ in range(n)]
    for i, (_op, _r, srcs) in enumerate(f.body):
        for j in {s[1] for s in srcs if s[0] == "v"}:
            indeg[i] += 1
            users[j].append(i)
    ready = [(rank[phases[i]], i) for i in range(n) if indeg[i] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        _rk, i = heapq.heappop(ready)
        order.append(i)
        for u in users[i]:
            indeg[u] -= 1
            if indeg[u] == 0:
                heapq.heappush(ready, (rank[phases[u]], u))
    if len(order) != n:
        raise AssertionError("the body has a cycle")
    return order


def _dfs_order(f):
    n = len(f.body)
    anc = [0] * n
    for i, (_op, _r, srcs) in enumerate(f.body):
        m = 1 << i
        for s in srcs:
            if s[0] == "v":
                m |= anc[s[1]]
        anc[i] = m
    size = [bin(m).count("1") for m in anc]

    def deps(i):
        return sorted({s[1] for s in f.body[i][2] if s[0] == "v"},
                      key=lambda j: (-size[j], j))
    order, seen = [], set()
    for root in (f.flags[1], f.result[1]):
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(deps(root)))]
        while stack:
            node, it = stack[-1]
            for j in it:
                if j not in seen:
                    seen.add(j)
                    stack.append((j, iter(deps(j))))
                    break
            else:
                stack.pop()
                order.append(node)
    if len(order) != n:
        raise AssertionError("an instruction reaches neither the result nor "
                             "the flag word")
    return order


def schedule_order(f, phases):
    """The order of f's body that the fragment is emitted in: of the two
    candidates above, and the order f is handed in (the design's own), the one
    keeping fewest values live (the first of them on a tie, so the design's
    order only where it is strictly the lowest). `phases[i]` is the phase
    instruction i was built in.

    The design's order is a candidate for sin, cos and tan (parcel M2G2a),
    whose study's order was tuned by hand and keeps 26, 17 and 16 values live
    at fp64, fp128 and fp256 where the phase order keeps 30, 21 and 17 (its
    red-setup phase holds the setup before the window and the one after it,
    which the reduction emits after the window so that they are not live across
    it) and the depth-first order 31, 30 and 30. For the six it is never the
    lowest, and chooses nothing: their fragments are as they were.

    The reduction's own builds (build_reduction; fp64, fp128, fp256 and fp32
    at G = 18, under every attribute) take the design's order too: their
    scheduled fragments keep 26, 17, 16 and 22 values live where they kept 30,
    21, 17 and 24, the same dataflow in another order (the dag digest is
    equal). Nothing emits a reduction build's fragment alone (Build.run and
    reduction_audit read the build's whole body), so no result moves.

    atan, asin and acos (parcel M4G1 builds atan) take the design's order
    as well at fp64, fp128 and fp256, and atan2 the depth-first order: the
    seven names added to PHASE_ORDER above (front, sqrt, index, num, den,
    atan_s, table) stand in one block, and with them the phase order keeps
    more values live than the design's, so that INV_LIVE_CAP's caps (15, 16,
    16 and 19 at fp64, fp128 and fp256) are reached by the other candidates
    than the study (its question 9) assumed. At fp32 (the triple word,
    parcels M4F1 and M4F2) all four take the depth-first order: it keeps 25,
    25, 25 and 31 values live for atan, asin, acos and atan2, where the
    design's order keeps 26, 26, 26 and 33 (atan2's 33 does not fit the 32
    registers: routines.program places it nowhere) and the ranked order 38,
    37, 36 and 51 (MEASURED).

    pow and powr (parcel M3G1) add no phase: PHASE_ORDER holds every phase
    their builds use, and nothing here changed. They take the depth-first
    order, the lowest of the three: 30 values live for pow and 23, 22 and 22
    for powr at fp64, fp128 and fp256 under rne (the ranked order keeps 34, 32,
    32 and 26, 24, 24, the design's 40, 39, 39 and 37, 36, 36: MEASURED at the
    commit of parcel M3G1's entry)."""
    best = None
    for order in (_ranked_order(f, phases), _dfs_order(f),
                  list(range(len(f.body)))):
        live = permuted(f, order).live_max()
        if best is None or live < best[0]:
            best = (live, order)
    return best[1]


def dag_digest(f):
    """The sha256 of the fragment's dataflow graph, independent of the order
    of its instructions and of its words' names: each instruction is hashed
    from its opcode, its attribute and what its operands hash to (a word by
    its bits, the input by its name); the digest is that of the sorted
    instruction hashes and the hashes of the result and of the flag word.
    Two fragments with one digest compute one function on every argument."""
    h = [None] * len(f.body)

    def ref(s):
        if s[0] == "v":
            return "v:" + h[s[1]]
        if s[0] == "w":
            return "w:%x" % f.words[s[1]]
        return "in:" + s[1]
    for i, (op, r, srcs) in enumerate(f.body):
        text = "%s|%s|%s" % (sf.OP_NAMES[op], r,
                             ",".join(ref(s) for s in srcs))
        h[i] = hashlib.sha256(text.encode()).hexdigest()
    text = "\n".join(sorted(h)) + "\nresult:%s\nflags:%s" % (ref(f.result),
                                                             ref(f.flags))
    return hashlib.sha256(text.encode()).hexdigest()


def _misnumbered(g):
    """The plant reorder_misnumbered: the first SUB after the middle of the
    body whose first operand is a value has it renumbered to the value before
    it. The order is still topological; one value is wrong."""
    body = list(g.body)
    for i in range(len(body) // 2, len(body)):
        op, r, srcs = body[i]
        if op == sf.OP_SUB and srcs[0][0] == "v" and srcs[0][1] > 0:
            body[i] = (op, r, (("v", srcs[0][1] - 1),) + srcs[1:])
            break
    else:
        raise AssertionError("no SUB to misnumber")
    return routines.Fragment(g.op, g.fmt, g.rnd, g.inputs, body, g.result,
                             g.flags, g.words, g.stage)


def _forward(g):
    """The plant reorder_forward: the first instruction after the middle of
    the body that reads the one before it is exchanged with it, so that it
    reads a value not yet defined."""
    n = len(g.body)
    for i in range(n // 2, n):
        if ("v", i - 1) in g.body[i][2]:
            order = list(range(n))
            order[i - 1], order[i] = order[i], order[i - 1]
            return permuted(g, order)
    raise AssertionError("no adjacent pair to exchange")


# ---- the double word's constants, derived ------------------------------------

def _dw_constants(fn, fmt: FpFormat, G, K, D, shift, plant):
    """{role: bits}: every derived constant of the double-word exp, exp2 or
    expm1, each rounded once from an exact value:

      MAGIC            1.5 2^(p-1): n lands in t's low bits
      exp, expm1:
      INVLN2N          RN(8/ln2)
      NC1, NC2, C2, C3 the Cody-Waite words of ln2/8: C1 TRUNCATED to
                       p - nb bits, so n C1 is exact (nb: _n_width), C2 the
                       nearest to what is left and C3 to what is left
                       after that; NC1 and NC2 are the negations
      exp2:
      EIGHT, NINV8     8 and -1/8, exact: n = round(8 x), r' = x - n/8
      LN2H, NLN2H,     ln 2 as two words, RN and then RN of the rest: LN2H
      NLN2L            and the negations of both, which r = r' ln 2 by
                       TwoProd reads
      TH_j, TL_j       2^(j/8) as two words, RN and then RN of the rest
      Y_i              the tail's coefficient 1/(i+1)!, RN, i = K..D
      CH_i, CL_i       the head's, as two words, i = 0..K-1
      XOVF, XUNF       the screens: exp's (_screens), exp2's emax + 1 and
                       emin - p (_screens_exp2); expm1's XOVF is exp's
      XM1              expm1: RD(-(p+2) ln 2), the clamp to -1 (_screen_expm1)
      TINYM1, MINN,    expm1: 2^-(p+2), below which the tiny path answers,
      NMINN            and the smallest normal and its negative, where the
                       tiny path's underflow is decided
      TINYX            exp, exp2: 2^-(p+3): below it the result is decided by
                       the side of 1
      C0               exp, exp2: 2^-4, the fixed grid's offset at k = emin
      BREL             2^-(p+G): the bound; `shift` inflates it for the
                       mark-rate law (2^shift times as wide)
      UNFB, OVFB       the answers of the screens under rnd, which the
                       caller's attribute decides - added by the builder
    """
    p = fmt.prec
    l2 = _ln2()
    c = {}
    c["MAGIC"] = _enc_exact(fmt, Fraction(3, 2) * 2 ** (p - 1))
    if fn == "exp2":
        c["EIGHT"] = _enc_exact(fmt, N)
        c["NINV8"] = _enc_exact(fmt, Fraction(-1, N))
        hi, lo = _words(fmt, l2, 2)
        if plant == "ln2_ulp":
            hi += 1
        if plant == "ln2_short":
            lo = 0
        c["LN2H"] = hi
        c["NLN2H"], c["NLN2L"] = sf.negate(fmt, hi), sf.negate(fmt, lo)
    else:
        L = l2 / N
        c["INVLN2N"] = _enc(fmt, N / l2)
        C1 = _truncated(fmt, L, p - _n_width(fmt))
        rest = L - _dec(fmt, C1)
        C2 = _enc(fmt, rest)
        C3 = _enc(fmt, rest - _dec(fmt, C2))
        if plant == "c1_ulp":
            C1 += 1
        c["NC1"] = sf.negate(fmt, C1)
        c["NC2"] = sf.negate(fmt, C2)
        c["C2"], c["C3"] = C2, C3
    for j in range(N):
        hi, lo = _words(fmt, _two_to_eighth(j), 2)
        if plant == "table_entry" and j == 3:
            hi += 1
        c[f"TH{j}"], c[f"TL{j}"] = hi, lo
    for i in range(K, D + 1):
        c[f"Y{i}"] = _enc(fmt, _coefficient(i))
    for i in range(K):
        c[f"CH{i}"], c[f"CL{i}"] = _words(fmt, _coefficient(i), 2)
    if fn == "exp2":
        c["XOVF"], c["XUNF"] = _screens_exp2(fmt)
    else:
        c["XOVF"], c["XUNF"] = _screens(fmt)
    if plant == "screen_ulp":
        c["XOVF"] -= 1
    if fn == "expm1":
        del c["XUNF"]
        c["XM1"] = _screen_expm1(fmt)
        c["TINYM1"] = _pow2(fmt, -(p + 2))
        c["MINN"] = sf.min_normal_bits(fmt)
        c["NMINN"] = sf.min_normal_bits(fmt, 1)
    else:
        c["TINYX"] = _pow2(fmt, -(p + 3))
        c["C0"] = _pow2(fmt, -3 if plant == "c0_wrong" else -4)
    c["BREL"] = _pow2(fmt, -(p + G) + shift - _bound_plant(plant))
    return c


def _bound_plant(plant):
    """The bits a planted bound is off by: 2^-40 smaller (too loose: lanes
    that are not decided are not marked), 2^16 wider (marks far too many),
    half as wide and twice as wide (the bound's calibration, which the
    family's deepest windows pin)."""
    return {"bound_loose": 40, "bound_wide": -16, "bound_half": 1,
            "bound_double": -1}.get(plant, 0)


def _words_common(b: Build):
    """The words every builder uses, and their refs: the integers are raw
    encodings (two's complement), the flag words the values the flag word
    selects among."""
    fmt = b.fmt
    full = (1 << fmt.width) - 1
    mw = fmt.man_w

    def ib(v, name=None):
        v &= full
        return b.word(v, name or (f"I{v}" if v < 1 << 16 else None))
    r = {"ib": ib}
    r["ZERO"], r["ONE"] = b.word(0, "ZERO"), b.word(sf.one_bits(fmt), "ONE")
    r["INT1"] = ib(1)
    r["ABSM"] = ib(full ^ fmt.sign_mask, "ABSMASK")
    r["INF"] = b.word(sf.inf_bits(fmt), "INF")
    r["QBIT"] = ib(1 << (mw - 1), "QUIETBIT")
    r["QNAN"] = b.word(sf.qnan_bits(fmt), "QNAN")
    r["INX"] = ib(sf.FLAG_INEXACT, "FL_INEXACT")
    r["INXUNF"] = ib(sf.FLAG_INEXACT | sf.FLAG_UNDERFLOW, "FL_INEXACT_UNDER")
    r["OVFINX"] = ib(sf.FLAG_OVERFLOW | sf.FLAG_INEXACT, "FL_OVER_INEXACT")
    r["INVALID"] = ib(sf.FLAG_INVALID, "FL_INVALID")
    r["MARKW"] = ib(MARK, "FL_MARK")
    return r


def _scale_offset(fmt: FpFormat):
    """OFF: the biased exponent of the scaled domain's 2^0 sits OFF above
    the true one, so Ek = k + bias + OFF is positive for every k the main
    path sees, and bias + OFF is even so that k1 = floor(k/2) and
    k2 = k - k1 come from one shift (the study's 2.2). OFF = p + 8, or one
    more."""
    off = fmt.prec + 8
    if (fmt.bias + off) % 2:
        off += 1
    return off


def _classify_common(b: Build, k_):
    """The conditions every routine's specials select on, from x and words
    alone: |x| as an integer, NaN, signalling NaN, infinity, zero and the
    sign. Returns a namespace."""
    fmt = b.fmt
    x = ("in", "a")
    ib, ZERO, INF = k_["ib"], k_["ZERO"], k_["INF"]
    b.phase = "classify"
    cl = types.SimpleNamespace(x=x, XUNF=None, uns=None, m1s=None, tiny=None,
                               tinyx=None)
    cl.ax = b.iand(x, k_["ABSM"])                     # |x|, as an integer
    cl.isnan = b.icmplt(INF, cl.ax)
    cl.issnan = b.sel(ZERO, cl.isnan, b.iand(x, k_["QBIT"]))  # quiet bit clear
    cl.isinf = b.cmpeq(cl.ax, INF)
    cl.iszero = b.icmplt(cl.ax, k_["INT1"])
    cl.neg = b.ishr(x, ib(fmt.width - 1, "SIGN_SHIFT"))
    return cl


def _classify(b: Build, fn, c, k_):
    """The conditions the specials select on, from x and words alone: NaN,
    signalling NaN, infinity, zero, the sign, and the screens. Returns a
    namespace; `uns` and `tinyx` are exp's and exp2's, `m1s` and `tiny`
    expm1's."""
    x = ("in", "a")
    cl = _classify_common(b, k_)
    if fn == "expm1":
        cl.m1s = b.cmple(x, b.const("XM1", c["XM1"]))     # x <= XM1: -1
        cl.tiny = b.icmplt(cl.ax, b.const("TINYM1", c["TINYM1"]))  # < 2^-(p+2)
    else:
        cl.XUNF = b.const("XUNF", c["XUNF"])
        cl.uns = b.cmple(x, cl.XUNF)                  # x <= XUNF
    cl.ovs = b.cmple(b.const("XOVF", c["XOVF"]), x)   # x >= XOVF
    if fn != "expm1":
        # transcend.py decides |x| < 2^-(p+3) by the side of 1 alone: the
        # routine's R is that side (V = 1 + Z, Z with x's sign), so the
        # in-lane test, whose bound is relative to V, must not be consulted
        # there
        cl.tinyx = b.icmplt(cl.ax, b.const("TINYX", c["TINYX"]))
    return cl


def _scale(b: Build, fn, rnd, t, c, G, plant, k_):
    """2^k1 and 2^k2 from n, integers on the encoding of t (k = floor(n/8),
    k1 = floor(k/2), k2 = k - k1); and, for exp and exp2, the fixed grid's
    words (u = 2^(emin - p + 1 - k) in the scaled domain; Cu the offset
    C = 2^(emin - k), 2^-4 at k = emin; hu the half-grid u/2), for expm1
    2^-k, taken as 0 where k is past p + G + 2 (under the bound: the study's
    2.2 and 3.2)."""
    fmt = b.fmt
    p, mw = fmt.prec, fmt.man_w
    ib, ZERO = k_["ib"], k_["ZERO"]
    MANW = ib(mw, "MANTISSA_WIDTH")
    b.phase = "scale"
    sc = types.SimpleNamespace(sub_p=None, klt=None, Cu=None, hu=None,
                               npk=None)
    OFF = _scale_offset(fmt)
    half = (fmt.bias + OFF) // 2
    b.meta["OFF"] = OFF
    sc.Ek = b.ishr(b.isub(t, ib(c["MAGIC"] - N * (fmt.bias + OFF), "KOFFSET")),
                   ib(T_BITS))                        # k + bias + OFF
    E1 = b.ishr(sc.Ek, k_["INT1"])
    KB1 = ib(fmt.bias - half, "KBIAS1")
    sc.S1 = b.ishl(b.iadd(E1, KB1), MANW)             # 2^k1
    sc.S2 = b.ishl(b.iadd(b.isub(sc.Ek, E1), KB1), MANW)      # 2^k2
    b.probes.update(Ek=sc.Ek, S1=sc.S1, S2=sc.S2)
    if fn == "expm1":
        clamp = p + G + 2 - (4 if plant == "clamp_low" else 0)
        npk = b.ishl(b.isub(ib(2 * fmt.bias + OFF, "K_2BIAS_OFF"), sc.Ek),
                     MANW)
        kbig = b.icmplt(ib(clamp + fmt.bias + OFF, "K_CLAMP"), sc.Ek)
        sc.npk = b.sel(ZERO, npk, kbig)
        b.probes["NPK"] = sc.npk
    else:
        KD = fmt.emin + 2 * fmt.bias + OFF
        # sub_p: k <= emin; klt: k < emin
        sc.sub_p = b.icmplt(sc.Ek, ib(fmt.emin + fmt.bias + OFF + 1,
                                      "K_EMIN_P1"))
        sc.klt = b.icmplt(sc.Ek, ib(fmt.emin + fmt.bias + OFF, "K_EMIN"))
        sc.Cu = b.sel(b.ishl(b.isub(ib(KD, "K_KD"), sc.Ek), MANW),
                      b.const("C0", c["C0"]), sc.klt)
        if rnd in (RNE, RMM):
            sc.hu = b.ishl(b.isub(ib(KD - p, "K_KD_P"), sc.Ek), MANW)
            b.probes["hu"] = sc.hu
        b.probes.update(Cu=sc.Cu, sub_p=sc.sub_p, klt=sc.klt)
    return sc


def _fixed_grid(b: Build, plant, rnd, cl, sc, k_, R, Bv, mk, Vh, rest, tw):
    """A result that may be subnormal (k <= emin) is rounded once on its own
    grid: V_h split at C, the rest (V_l; at fp32 V_1 + V_2 rounded to odd)
    added after rounding to odd (its ulp is finer than u/4), rounded under
    rnd, C taken off again. `rest` is that rest as one word. Returns (Wsel,
    mk, tinyu). The double word's round-to-odd tests the sum's exactness
    against `rest` itself, the triple word's by the Fast2Sum error
    (_round_to_odd_add): the forms parcel E1 built, kept so that exp's
    instructions are the same."""
    ZERO, ONE, INT1 = k_["ZERO"], k_["ONE"], k_["INT1"]
    b.phase = "fixed-grid"
    Z0 = b.add(sc.Cu, Vh)
    W0 = b.sub(Z0, sc.Cu)
    zr = b.sub(Vh, W0)
    if plant == "odd_dropped":
        ro = b.add(zr, rest)                # round-to-nearest: rest can be lost
    elif tw:
        ro = _round_to_odd_add(b, zr, rest, INT1)
    else:
        s_ = b.add(zr, rest, RTZ)
        eq = b.cmpeq(b.sub(s_, zr), rest)
        ro = b.sel(s_, b.ior(s_, INT1), eq)       # round-to-odd of zr + rest
    Ws = b.sub(b.add(Z0, ro, rnd), sc.Cu)
    # the fixed grid's own test: V can straddle a boundary only where zr IS
    # one (+-u/2 for rne and rmm, 0 for the directed three) and |rest| <= Bv
    c1 = b.cmpeq(b.fabs(zr), sc.hu) if sc.hu is not None \
        else b.cmpeq(zr, ZERO)
    smallo = b.cmple(b.fabs(rest), Bv)
    msub = b.sel(smallo, ZERO, c1)
    Wsel = b.sel(Ws, R, sc.sub_p)
    mk = b.sel(ONE, mk, b.sel(msub, ZERO, sc.sub_p))
    # tininess after rounding: k < emin, or k = emin and the precision-p
    # rounding R of the scaled value is below 1
    tn = sc.klt if plant == "tininess_klt_only" else \
        b.sel(ONE, b.cmplt(R, ONE), sc.klt)
    tinyu = b.sel(tn, ZERO, sc.sub_p)
    b.probes.update(Ws=Ws)
    return Wsel, mk, tinyu


def _finalize(b: Build, fn, rnd, plant, c, cl, sc, k_, Wsel, mk, tinyu,
              exact):
    """The scaling by 2^k1 and 2^k2 (the one rounding), the flag word, and
    the specials in the study's order of priority, lowest first."""
    fmt = b.fmt
    p, mw = fmt.prec, fmt.man_w
    ZERO, ONE, INT1 = k_["ZERO"], k_["ONE"], k_["INT1"]
    INF, QNAN = k_["INF"], k_["QNAN"]
    INX, INXUNF, OVFINX = k_["INX"], k_["INXUNF"], k_["OVFINX"]
    x = cl.x
    b.phase = "final"
    Y1 = b.mul(Wsel, sc.S1)                           # exact
    FIN = b.mul(Y1, sc.S2, rnd)                       # the one rounding
    if rnd in (RNE, RMM, RUP):
        ovf = b.cmpeq(FIN, INF)
    else:       # the directed-down attributes answer max_normal, not +inf
        ovf = b.cmpeq(b.mul(Y1, sc.S2, RUP), INF)
    fl = INX if fn == "expm1" else b.sel(INXUNF, INX, tinyu)
    fl = b.sel(OVFINX, fl, ovf)
    if fn != "expm1" and plant != "tiny_gate_off":
        mk = b.sel(ZERO, mk, cl.tinyx)
    if plant == "mark_forced":
        mk = ONE
    if plant != "mark_silenced":
        fl = b.ior(fl, b.sel(k_["MARKW"], ZERO, mk))
    if fn == "exp2":
        fl = b.sel(ZERO, fl, exact)                   # an integer x is exact
    b.probes.update(FIN=FIN, mk=mk)

    b.phase = "special"
    bits = FIN
    if fn == "expm1":
        # |x| < 2^-(p+2): fma(x, x, x) under the attribute, x + x^2, on the
        # side of x that expm1 is on, and the underflow where it is tiny. The
        # IOR is question 12's one instruction, so that none reads only x
        tb = b.fma(b.ior(x, ZERO), x, x, rnd)
        ut = b.icmplt(cl.ax, b.const("MINN", c["MINN"]))  # |x| < 2^emin
        if rnd in (RTZ, RUP) and plant != "nminn_dropped":
            # x = -2^emin: expm1(x) is above it, toward zero, and rtz and rup
            # round that to the largest subnormal: tiny after rounding
            ut = b.sel(ONE, ut, b.cmpeq(x, b.const("NMINN", c["NMINN"])))
        if plant != "tiny_path_off":
            bits = b.sel(tb, bits, cl.tiny)
            fl = b.sel(b.sel(INXUNF, INX, ut), fl, cl.tiny)
        # x <= -(p+2) ln 2: -1, or -(1 - 2^-p) under rtz and rup
        m1b = sf.round_pack(fmt, 1, (1 << (p + 3)) - 1, -(p + 3),
                            RNE if plant == "m1_answer_rne" else rnd)[0]
        if plant != "m1_screen_off":
            bits = b.sel(b.const("M1B", m1b), bits, cl.m1s)
            fl = b.sel(INX, fl, cl.m1s)
    else:
        unfb = sf.round_pack(fmt, 0, 1, fmt.emin - mw - 2, rnd)[0]
        bits = b.sel(b.const("UNFB", unfb), bits, cl.uns)
        fl = b.sel(INXUNF, fl, cl.uns)
        if fn == "exp2" and rnd == RMM and plant != "tie_screen":
            # x = emin - p: 2^x is half the smallest subnormal, the tie
            # between +0 and it, and roundTiesToAway gives the subnormal; the
            # screen's quarter rounds to +0 (the smallest subnormal's
            # encoding is the integer 1)
            bits = b.sel(INT1, bits, b.cmpeq(x, cl.XUNF))
    ovfb = sf.round_pack(fmt, 0, 3, fmt.emax, rnd)[0]
    bits = b.sel(b.const("OVFB", ovfb), bits, cl.ovs)
    fl = b.sel(OVFINX, fl, cl.ovs)
    if fn == "expm1":
        bits = b.sel(x, bits, cl.iszero)              # expm1(+-0) = +-0
        infb = b.sel(b.word(sf.one_bits(fmt, 1), "NEGONE"), INF, cl.neg)
    else:
        bits = b.sel(ONE, bits, cl.iszero)
        infb = b.sel(ZERO, INF, cl.neg)               # exp(-inf) = +0
    fl = b.sel(ZERO, fl, cl.iszero)
    bits = b.sel(infb, bits, cl.isinf)
    fl = b.sel(ZERO, fl, cl.isinf)
    bits = b.sel(QNAN, bits, cl.isnan)
    fl = b.sel(b.sel(k_["INVALID"], ZERO, cl.issnan), fl, cl.isnan)
    return b.finish(bits, fl)


def _table(b: Build, c, t, k_, words):
    """The table's words T_j = 2^(j/8) by a SELECT tree over the three low
    bits of t - the integer j = n mod 8 - read from bank words only: for each
    function in `words` (j -> the role of that word of T_j) the tree over
    the eight entries."""
    ib = k_["ib"]
    bitsel = [b.iand(t, ib(1 << i)) for i in range(T_BITS)]

    def tree(vals):
        level = list(vals)
        for bit in bitsel:
            level = [b.sel(level[2 * m + 1], level[2 * m], bit)
                     for m in range(len(level) // 2)]
        return level[0]
    return [tree([b.const(nm(j), c[nm(j)]) for j in range(N)])
            for nm in words]


def _exact_flag(b: Build, plant, t, rp, k_):
    """exp2: 2^x is exact exactly when x is an integer: r' = 0 together with
    j = 0 (r' = 0 alone is every x = j/8)."""
    if plant == "exact_no_j":
        return b.cmpeq(rp, k_["ZERO"])
    jz = b.icmplt(b.iand(t, k_["ib"](N - 1)), k_["INT1"])
    return b.sel(b.cmpeq(rp, k_["ZERO"]), k_["ZERO"], jz)


def _build_dw(fn, fmt: FpFormat, rnd: int, G, shift, plant):
    """exp, exp2 or expm1 at fp64, fp128 and fp256: V as a double word (the
    module docstring; the study's 2.2 and 3.1). exp2 reduces by n = round(8x)
    exactly and multiplies the exact remainder by a two-word ln 2; expm1
    reduces as exp does, subtracts 2^-k from the table's high word by TwoSum
    and rounds without the fixed grid, since its result is never subnormal
    off its tiny path."""
    p = fmt.prec
    K, D = plan_exp(fmt, G, rel_z=(fn == "expm1"))
    if plant == "head_short":
        K -= 2
    c = _dw_constants(fn, fmt, G, K, D, shift, plant)
    b = Build(fmt, rnd, f"{fn}-{fmt.name}-{sf.RND_NAMES[rnd]}")
    b.meta.update(fn=fn, G=G, K=K, D=D, N=N, shift=shift, plant=plant,
                  family="double word")
    k_ = _words_common(b)
    ZERO, ONE = k_["ZERO"], k_["ONE"]
    MAGIC = b.const("MAGIC", c["MAGIC"])
    cl = _classify(b, fn, c, k_)
    x = cl.x

    # ---- reduce: n = round(x 8/ln2), r = x - n ln2/8 in two words ----------
    b.phase = "reduce"
    rp = None
    if fn == "exp2":
        # n = round(8x) is exact (8x is a power of two times x), r' = x - n/8
        # is exact (|r'| <= 1/16 and a multiple of x's ulp), and r = r' ln2 is
        # TwoProd of r' against ln 2's high word, its low word added by one
        # FMA: r = rh + rl with nrl = -rl
        t = b.fma(x, b.const("EIGHT", c["EIGHT"]), MAGIC)
        nf = b.sub(t, MAGIC)                          # n, as a float
        rp = b.fma(nf, b.const("NINV8", c["NINV8"]), x)   # r' = x - n/8
        rh = b.mul(rp, b.const("LN2H", c["LN2H"]))
        nre = b.fma(rp, b.const("NLN2H", c["NLN2H"]), rh)     # -(its error)
        nrl = b.fma(rp, b.const("NLN2L", c["NLN2L"]), nre)
        b.probes["rp"] = rp
    else:
        t = b.fma(x, b.const("INVLN2N", c["INVLN2N"]), MAGIC)
        nf = b.sub(t, MAGIC)                          # n, as a float
        r1 = b.fma(nf, b.const("NC1", c["NC1"]), x)   # x - n C1: exact
        Q = b.mul(nf, b.const("NC2", c["NC2"]))       # -n C2, rounded
        Qe = b.fma(nf, b.const("C2", c["C2"]), Q)     # -(its error): exact
        s, e = b.two_sum(r1, Q)                       # r1 + Q = s + e, exact
        rh = s
        # r = rh + rl with rl = e - Qe - n C3; nrl = -rl, as the products
        # below want it
        low = b.sub(Qe, e)
        nrl = low if plant == "c3_dropped" else b.fma(
            nf, b.const("C3", c["C3"]), low)
    nr = b.neg(rh)
    b.probes.update(t=t, nf=nf, rh=rh, nrl=nrl)

    # ---- lookup: T_j = 2^(j/8), j = n mod 8, a SELECT tree -----------------
    b.phase = "lookup"
    Th, Tl = _table(b, c, t, k_, (lambda j: f"TH{j}", lambda j: f"TL{j}"))
    b.probes.update(Th=Th, Tl=Tl)
    exact = _exact_flag(b, plant, t, rp, k_) if fn == "exp2" else None

    sc = _scale(b, fn, rnd, t, c, G, plant, k_)

    # ---- the polynomial Y(r) = sum r^i/(i+1)!: tail by FMA, head by pairs
    b.phase = "tail"
    y = b.const(f"Y{D}", c[f"Y{D}"])
    for i in range(D - 1, K - 1, -1):
        y = b.fma(y, rh, b.const(f"Y{i}", c[f"Y{i}"]))
    b.phase = "head"
    yh, yl = y, None
    for i in range(K - 1, -1, -1):
        CH = b.const(f"CH{i}", c[f"CH{i}"])
        CL = b.const(f"CL{i}", c[f"CL{i}"])
        pp = b.mul(yh, rh)
        ne = b.fma(yh, nr, pp)                        # pp - yh r = -(error)
        nl = b.fma(yl, nr, ne) if yl is not None else ne
        s, e = b.fast_two_sum(CH, pp)                 # |c| >= |pp|: ordered
        tt = b.sub(e, nl)
        yl = b.add(tt, CL) if c[f"CL{i}"] else tt
        yh = s

    # ---- Z = e^r - 1 as a double word ---------------------------------------
    b.phase = "Z"
    zp = b.mul(yh, rh)
    nze = b.fma(yh, nr, zp)
    nzl = b.fma(yl, nr, nze)
    # r_l enters through e^(r_h) ~ 1 + Z_h, rounded once (its error times
    # |r_l| is far below the bound), not through Y(r_h): that was the first
    # model's defect 1, an error of r_l r_h/2
    eh = yh if plant == "rl_through_y" else b.add(ONE, zp)
    nZl = b.fma(eh, nrl, nzl)
    b.probes.update(Yh=yh, Yl=yl, Zh=zp, nZl=nZl)

    # ---- reconstruct V = T (1 + Z) [ - 2^-k for expm1 ] as V_h + V_l --------
    b.phase = "recon"
    P = b.mul(Th, zp)
    nPe = b.fma(Th, b.neg(zp), P)                     # P - Th Zh = -(error)
    if fn == "expm1":
        # (T_h - 2^-k) = base + ea exactly. |base| >= |P| for every n but 0
        # (the study's 2.2, COMPUTED from the table: base is 0.0905 at n = 1
        # and -0.166 at n = -1 against |P| under 0.049 and 0.082, and larger
        # beyond); at n = 0, base is 0 and the Fast2Sum below is exact in any
        # order (S = P, e2 = 0)
        base, ea = b.two_diff(Th, sc.npk)
    else:
        base = Th
    S, e2 = b.fast_two_sum(base, P)                   # |base| >= |P|: ordered
    a1 = b.fma(Th, nZl, nPe)                          # -(Th Zl + Pe)
    a2 = b.fma(Tl, zp, Tl)                            # Tl (1 + Zh)
    lo = b.add(b.sub(e2, a1), a2)
    if fn == "expm1" and plant != "ea_dropped":
        lo = b.add(lo, ea)
    Vh, Vl = b.fast_two_sum(S, lo)                    # |S| >= |lo|: ordered
    b.probes.update(Vh=Vh, Vl=Vl)

    # ---- the final rounding and the in-lane test ----------------------------
    b.phase = "final"
    R = b.add(Vh, Vl, rnd)                            # the guess: rnd(Vh + Vl)
    # Bv = 2^-(p+G) |V_h|: exact; expm1's V_h is negative for x < 0
    Bv = b.mul(b.fabs(Vh) if fn == "expm1" else Vh, b.const("BREL", c["BREL"]))
    lo_dn = b.sub(Vl, Bv, RDN)
    lo_up = b.add(Vl, Bv, RUP)
    R1 = b.add(Vh, lo_dn, rnd)
    R2 = b.add(Vh, lo_up, rnd)
    mk = b.ixor(R1, R2)                               # nonzero: not decided
    b.probes.update(R=R, R1=R1, R2=R2, Bv=Bv)
    Wsel, tinyu = R, None
    if fn != "expm1":
        Wsel, mk, tinyu = _fixed_grid(b, plant, rnd, cl, sc, k_, R, Bv, mk,
                                      Vh, Vl, False)
    return _finalize(b, fn, rnd, plant, c, cl, sc, k_, Wsel, mk, tinyu, exact)


# ---- exp, exp2 and expm1 at fp32: three words where the bound needs them -----

def plan_exp32(fmt: FpFormat, G, rel_z=False):
    """(K3, K2, D) for the triple-word routines (the study's 2.5): K3
    triple-word head steps, then K2 double-word steps, then a single-word
    tail to degree D of Y. Y's partial sum y_i enters V scaled by
    rho^(i+1), and a w-word step keeps about 24 w - 2 bits of relative
    accuracy, so y_i needs  need(i) = (p + G + 2) + log2(rho^(i+1) 2/(i+1)!)
    bits: K3 is the first i whose need fits two words less two bits, K3 + K2
    the first that fits one word less two; D the first degree whose
    truncation rho^(D+1)/(D+2)! is under 2^-(p+G+3). Exact rational
    arithmetic. `rel_z` plans expm1, whose n = 0 lanes are bounded relative
    to Z = r Y, not to V = 1 + Z: y_i enters scaled by rho^i, one factor rho
    fewer."""
    p = fmt.prec
    rho = _rho(fmt, _cushion(fmt))
    extra = 0 if rel_z else 1

    def need_within(i, bits):
        return rho ** (i + extra) * 2 / math.factorial(i + 1) <= \
            Fraction(2) ** (bits - (p + G + 2))
    D = 1
    while rho ** (D + 1) / math.factorial(D + 2) > \
            Fraction(1, 2 ** (p + G + 3)):
        D += 1
    K3 = 0
    while not need_within(K3, 2 * p - 2):
        K3 += 1
    K23 = K3
    while not need_within(K23, p - 2):
        K23 += 1
    return K3, K23 - K3, D


def _tw_constants(fn, fmt: FpFormat, G, K3, K2, D, shift, plant):
    """{role: bits} for the triple-word routines: the double word's, with
    ln2/8 in five words at exp and expm1 (three of p - nb bits, so n times
    each is exact, then the nearest two to what is left) and ln 2 in three
    words at exp2 (RN, then RN of what is left, twice); the table and the
    three-word head in three words, and the double-word steps' in two."""
    p = fmt.prec
    l2 = _ln2()
    c = {}
    c["MAGIC"] = _enc_exact(fmt, Fraction(3, 2) * 2 ** (p - 1))
    if fn == "exp2":
        c["EIGHT"] = _enc_exact(fmt, N)
        c["NINV8"] = _enc_exact(fmt, Fraction(-1, N))
        w0, w1, w2 = _words(fmt, l2, 3)
        if plant == "ln2_ulp":
            w0 += 1
        if plant == "ln2_short":
            w2 = 0
        c["LN2_0"], c["LN2_1"], c["LN2_2"] = w0, w1, w2
        c["NLN2_0"], c["NLN2_1"] = sf.negate(fmt, w0), sf.negate(fmt, w1)
    else:
        L = l2 / N
        nb = _n_width(fmt)
        c["INVLN2N"] = _enc(fmt, N / l2)
        rest = L
        cw = []
        for _ in range(3):
            wd = _truncated(fmt, rest, p - nb)
            cw.append(wd)
            rest -= _dec(fmt, wd)
        l4 = _enc(fmt, rest)
        l5 = _enc(fmt, rest - _dec(fmt, l4))
        if plant == "c1_ulp":
            cw[0] += 1
        for i, wd in enumerate(cw):
            c[f"NL{i + 1}"] = sf.negate(fmt, wd)
        c["NL4"], c["L4"], c["NL5"] = sf.negate(fmt, l4), l4, sf.negate(fmt, l5)
    for j in range(N):
        for i, wd in enumerate(_words(fmt, _two_to_eighth(j), 3)):
            if plant == "table_entry" and (j, i) == (3, 0):
                wd += 1
            c[f"T{j}_{i}"] = wd
    lo_i = K3 + K2
    for i in range(lo_i, D + 1):
        c[f"Y{i}"] = _enc(fmt, _coefficient(i))
    for i in range(K3, lo_i):
        for k, wd in enumerate(_words(fmt, _coefficient(i), 2)):
            c[f"A{i}_{k}"] = wd
    for i in range(K3):
        for k, wd in enumerate(_words(fmt, _coefficient(i), 3)):
            c[f"B{i}_{k}"] = wd
    if fn == "exp2":
        c["XOVF"], c["XUNF"] = _screens_exp2(fmt)
    else:
        c["XOVF"], c["XUNF"] = _screens(fmt)
    if plant == "screen_ulp":
        c["XOVF"] -= 1
    if fn == "expm1":
        del c["XUNF"]
        c["XM1"] = _screen_expm1(fmt)
        c["TINYM1"] = _pow2(fmt, -(p + 2))
        c["MINN"] = sf.min_normal_bits(fmt)
        c["NMINN"] = sf.min_normal_bits(fmt, 1)
    else:
        c["TINYX"] = _pow2(fmt, -(p + 3))
        c["C0"] = _pow2(fmt, -3 if plant == "c0_wrong" else -4)
    c["BREL"] = _pow2(fmt, -(p + G) + shift - _bound_plant(plant))
    c["HALF"] = _pow2(fmt, -1)
    return c


def _round_to_odd_add(b: Build, a, c, one):
    """The sum a + c truncated, its last bit set where it was inexact:
    round-to-odd, for |a| >= |c| or either zero. Exact iff the Fast2Sum
    error c - ((a + c) - a) is zero."""
    s = b.add(a, c, RTZ)
    exact = b.cmpeq(b.sub(c, b.sub(s, a)), b.word(0, "ZERO"))
    return b.sel(s, b.ior(s, one), exact)


def _build_tw(fn, fmt: FpFormat, rnd: int, G, shift, plant):
    """exp, exp2 or expm1 at fp32, V as three words (the study's 2.5): the
    reduction's r = r0 + r1 + r2, the table's T = T0 + T1 + T2, the first
    Taylor terms and V itself in three words, the final rounding through
    round-to-odd of the low words. exp2 and expm1 are this parcel's design,
    by the structure of exp's: exp2's r = r' ln 2 is TwoProd of the exact
    remainder against ln 2's first two words and a rounded product with its
    third; expm1's V' subtracts 2^-k from the table's first word by TwoSum
    and puts the error in the level of the table's second word."""
    p = fmt.prec
    K3, K2, D = plan_exp32(fmt, G, rel_z=(fn == "expm1"))
    c = _tw_constants(fn, fmt, G, K3, K2, D, shift, plant)
    b = Build(fmt, rnd, f"{fn}-{fmt.name}-{sf.RND_NAMES[rnd]}-tw")
    b.meta.update(fn=fn, G=G, K3=K3, K2=K2, D=D, N=N, shift=shift,
                  plant=plant, family="triple word")
    k_ = _words_common(b)
    ZERO, ONE, INT1 = k_["ZERO"], k_["ONE"], k_["INT1"]
    MAGIC = b.const("MAGIC", c["MAGIC"])
    two_sum, fast_two_sum = b.two_sum, b.fast_two_sum
    cl = _classify(b, fn, c, k_)
    x = cl.x

    # ---- reduce: r as three words -------------------------------------------
    b.phase = "reduce"
    rp = None
    if fn == "exp2":
        # n = round(8x) and r' = x - n/8 exact as at the double word; r' ln 2
        # = r' (L0 + L1 + L2 + ...) by TwoProd against L0 and L1 (P0 + e0,
        # P1 + e1) and a rounded product with L2 (P2): the level-1 terms e0
        # and P1 summed by TwoSum, the level-2 terms (its error, e1, P2) by
        # two rounded adds - about 2^-77 - and the three words by a Fast2Sum
        # and a TwoSum. The terms dropped, r' (ln 2 - L0 - L1 - L2) and the
        # error of P2, are under 2^-77
        t = b.fma(x, b.const("EIGHT", c["EIGHT"]), MAGIC)
        nf = b.sub(t, MAGIC)
        rp = b.fma(nf, b.const("NINV8", c["NINV8"]), x)
        P0 = b.mul(rp, b.const("LN2_0", c["LN2_0"]))
        nE0 = b.fma(rp, b.const("NLN2_0", c["NLN2_0"]), P0)   # -e0
        P1 = b.mul(rp, b.const("LN2_1", c["LN2_1"]))
        nE1 = b.fma(rp, b.const("NLN2_1", c["NLN2_1"]), P1)   # -e1
        P2 = b.mul(rp, b.const("LN2_2", c["LN2_2"]))
        u0, u1 = b.two_diff(P1, nE0)                  # e0 + P1 = u0 + u1
        lvl2 = b.sub(b.add(P2, u1), nE1)              # P2 + u1 + e1
        r0, t1 = fast_two_sum(P0, u0)                 # |P0| >= |u0|: ordered
        r1, r2 = two_sum(t1, lvl2)
        b.probes["rp"] = rp
    else:
        # r = x - n ln2/8 from five words of ln2/8
        t = b.fma(x, b.const("INVLN2N", c["INVLN2N"]), MAGIC)
        nf = b.sub(t, MAGIC)
        a = b.fma(nf, b.const("NL1", c["NL1"]), x)        # exact
        q2 = b.mul(nf, b.const("NL2", c["NL2"]))          # exact
        q3 = b.mul(nf, b.const("NL3", c["NL3"]))          # exact
        q4 = b.mul(nf, b.const("NL4", c["NL4"]))
        e4n = b.fma(nf, b.const("L4", c["L4"]), q4)       # -(the error of q4)
        q5 = b.mul(nf, b.const("NL5", c["NL5"]))
        s0, s1 = two_sum(a, q2)
        u0, u1 = two_sum(s1, q3)
        v0, v1 = two_sum(u0, q4)
        rest_ = b.add(b.sub(b.add(u1, v1), e4n), q5)
        r0, t1 = two_sum(s0, v0)
        r1, r2 = two_sum(t1, rest_)
    nr0 = b.neg(r0)
    b.probes.update(t=t, nf=nf, r0=r0, r1=r1, r2=r2)

    # ---- the table, three words ---------------------------------------------
    b.phase = "lookup"
    T0, T1, T2 = _table(b, c, t, k_,
                        tuple(lambda j, i=i: f"T{j}_{i}" for i in range(3)))
    exact = _exact_flag(b, plant, t, rp, k_) if fn == "exp2" else None

    # ---- scale factors and the fixed grid (as the double word's) ------------
    sc = _scale(b, fn, rnd, t, c, G, plant, k_)

    # ---- Y(r0): a single tail, double-word steps, triple-word steps ---------
    b.phase = "tail"
    y = b.const(f"Y{D}", c[f"Y{D}"])
    lo_i = K3 + K2
    for i in range(D - 1, lo_i - 1, -1):
        y = b.fma(y, r0, b.const(f"Y{i}", c[f"Y{i}"]))
    b.phase = "head2"
    yh, yl = y, None
    for i in range(lo_i - 1, K3 - 1, -1):
        CH = b.const(f"A{i}_0", c[f"A{i}_0"])
        CL = b.const(f"A{i}_1", c[f"A{i}_1"])
        pp = b.mul(yh, r0)
        ne = b.fma(yh, nr0, pp)
        nl = b.fma(yl, nr0, ne) if yl is not None else ne
        s, e = fast_two_sum(CH, pp)
        tt = b.sub(e, nl)
        yl = b.add(tt, CL) if c[f"A{i}_1"] else tt
        yh = s
    b.phase = "head3"
    y0, y1, y2 = yh, yl, None
    for i in range(K3 - 1, -1, -1):
        C0w = b.const(f"B{i}_0", c[f"B{i}_0"])
        C1w = b.const(f"B{i}_1", c[f"B{i}_1"])
        C2w = b.const(f"B{i}_2", c[f"B{i}_2"])
        c1, c2 = c[f"B{i}_1"], c[f"B{i}_2"]
        p0 = b.mul(y0, r0)
        ne0 = b.fma(y0, nr0, p0)                      # = -e0
        p1 = b.mul(y1, r0) if y1 is not None else None
        ne1 = b.fma(y1, nr0, p1) if y1 is not None else None
        p2 = b.mul(y2, r0) if y2 is not None else None
        s0_, t0 = fast_two_sum(C0w, p0)               # level 0
        lv1 = [t0] + ([C1w] if c1 else []) + ([p1] if p1 is not None else [])
        acc, errs = lv1[0], []
        for term in lv1[1:]:
            acc, er = two_sum(acc, term)
            errs.append(er)
        acc, er = two_sum(acc, b.neg(ne0))
        errs.append(er)
        lv2 = errs + ([C2w] if c2 else [])
        s2_ = lv2[0]
        for term in lv2[1:]:
            s2_ = b.add(s2_, term)
        if ne1 is not None:
            s2_ = b.sub(s2_, ne1)
        if p2 is not None:
            s2_ = b.add(s2_, p2)
        a0, a1 = fast_two_sum(s0_, acc)
        a1, a2 = fast_two_sum(a1, s2_)
        y0, y1, y2 = a0, a1, a2

    # ---- Z = r Y with r = r0 + r1 + r2; e^(r0) for the low terms ------------
    b.probes.update(y0=y0, y1=y1, y2=y2, T0=T0, T1=T1, T2=T2)
    b.phase = "Z"
    z0 = b.mul(y0, r0)
    nze0 = b.fma(y0, nr0, z0)                         # -e
    z1a = b.mul(y1, r0)
    nze1 = b.fma(y1, nr0, z1a)
    # e^(r0) = 1 + Z(r0) as two words: r1 (~2^-28) needs it to 2^-44
    ep0, ep1 = fast_two_sum(ONE, z0)
    z1b = b.mul(ep0, r1)
    nze2 = b.fma(ep0, b.neg(r1), z1b)
    zz, e_a = two_sum(z1a, z1b)
    zz, e_b = two_sum(zz, b.neg(nze0))
    lvl2 = b.sub(b.sub(b.add(b.add(e_a, e_b), b.mul(y2, r0)), nze1), nze2)
    # e^(r0) to 2^-48: 1 + z0 is short by Z(r0)'s second word (z1a + e0,
    # about 2^-28.5), which times r1 (~2^-28) is 2^-57
    ep1 = b.add(ep1, b.sub(z1a, nze0))
    lvl2 = b.fma(ep1, r1, lvl2)
    lvl2 = b.fma(ep0, r2, lvl2)
    # e^(r1 + r2) - 1 = r1 + r2 + r1^2/2 + ...: at p = 24, r1 ~ 2^-28 and
    # r1^2/2 ~ 2^-57 is inside the bound's range (at fp64 it is 2^-116),
    # and it is e^(r0) r1^2/2
    if plant != "square_term_dropped":
        half_r1 = b.mul(b.mul(r1, b.const("HALF", c["HALF"])), ep0)
        lvl2 = b.fma(half_r1, r1, lvl2)
    Z0, Z1 = fast_two_sum(z0, zz)
    Z1, Z2 = fast_two_sum(Z1, lvl2)
    b.probes.update(Z0=Z0, Z1=Z1, Z2=Z2, ep0=ep0, ep1=ep1, lvl2=lvl2,
                    zz=zz, z0=z0)

    # ---- V = T (1 + Z) [ - 2^-k for expm1 ], three words --------------------
    b.phase = "recon"
    P0 = b.mul(T0, Z0)
    nP0 = b.fma(T0, b.neg(Z0), P0)                    # -(err)
    P1 = b.mul(T0, Z1)
    nP1 = b.fma(T0, b.neg(Z1), P1)
    Q1 = b.mul(T1, Z0)
    nQ1 = b.fma(T1, b.neg(Z0), Q1)
    if fn == "expm1":
        # (T0 - 2^-k) = base + ea exactly; |base| >= |P0| for every n but 0
        # and exact at n = 0, as at the double word, so the Fast2Sum holds.
        # ea is of the table's second word's size or less, and joins its level
        base, ea = b.two_diff(T0, sc.npk)
    else:
        base = T0
    S0, s1 = fast_two_sum(base, P0)
    m, m1 = two_sum(s1, T1)
    if fn == "expm1" and plant != "ea_dropped":
        m, m_ea = two_sum(m, ea)
    m, m2 = two_sum(m, b.neg(nP0))
    m, m3 = two_sum(m, P1)
    m, m4 = two_sum(m, Q1)
    l2_ = b.add(b.add(b.add(m1, m2), b.add(m3, m4)), T2)
    if fn == "expm1" and plant != "ea_dropped":
        l2_ = b.add(l2_, m_ea)
    l2_ = b.sub(b.sub(l2_, nP1), nQ1)
    l2_ = b.fma(T0, Z2, l2_)
    l2_ = b.fma(T1, Z1, l2_)
    l2_ = b.fma(T2, Z0, l2_)
    V0, V1 = fast_two_sum(S0, m)
    V1, V2 = fast_two_sum(V1, l2_)
    V0, V1 = fast_two_sum(V0, V1)
    b.probes.update(V0=V0, V1=V1, V2=V2)

    # ---- final: R = rnd(V0 + RO(V1 + V2)); the test on V1 + V2 -+ Bv --------
    b.phase = "final"
    lo = _round_to_odd_add(b, V1, V2, INT1)
    R = b.add(V0, lo, rnd)
    Bv = b.mul(b.fabs(V0) if fn == "expm1" else V0, b.const("BREL", c["BREL"]))
    lo_dn = _round_to_odd_add(b, V1, b.sub(V2, Bv, RDN), INT1)
    lo_up = _round_to_odd_add(b, V1, b.add(V2, Bv, RUP), INT1)
    R1 = b.add(V0, lo_dn, rnd)
    R2 = b.add(V0, lo_up, rnd)
    mk = b.ixor(R1, R2)
    b.probes.update(R=R, R1=R1, R2=R2, Bv=Bv, Vh=V0)
    Wsel, tinyu = R, None
    if fn != "expm1":
        Wsel, mk, tinyu = _fixed_grid(b, plant, rnd, cl, sc, k_, R, Bv, mk,
                                      V0, lo, True)
    return _finalize(b, fn, rnd, plant, c, cl, sc, k_, Wsel, mk, tinyu, exact)


# ---- log, log2 and log1p (parcel MB2) -----------------------------------------
#
# The study's 2.3 and 4. x = 2^E m with m in [1, 2) (a subnormal x scaled by
# 2^p, exactly; log1p's m is that of u = 1 + x). C = round(16 RECIP_SEED(m)) by
# the magic-number FMA, which takes the values 8 to 16 over the 512 seed cells;
# C = 8 wraps (m' = m/2, C = 16, k = E + 1); c = C/16; r = m' c - 1 is ONE FMA
# and EXACT, |r| < 0.0591. Then
#
#   log x    = k ln 2 + L_j + log1p(r),     L_j = log(16/C), j = C mod 8
#   log2 x   = k + (L_j + log1p(r))/ln 2
#   log1p(x) = log(u_h + u_l), u = 1 + x by TwoSum: the same core on u_h, the
#              low word folded in as r_l = u_l 2^-k c, corrected by r_l/(1 + r),
#              except that |x| < 15/256 skips the reduction (r = x, k = 0,
#              C = 16).
#
# log1p(r) = r Y(r), Y = sum (-1)^i r^i/(i+1): a single-word Horner tail from
# degree D down to K, then K double-word steps, as the exp family's.

def _log_constants(fn, fmt: FpFormat, G, K, D, shift, plant):
    """{role: bits}: every derived constant of the double-word log, log2 or
    log1p, each rounded once from an exact value:

      MAGIC, SIXTEEN,  1.5 2^(p-1), 16, 1/16 and -MAGIC/16, exact: the
      SIXTEENTH,       reduction's t = fma(seed, 16, MAGIC) is MAGIC + C, and
      NMAGIC16         c = C/16 is fma(t, 1/16, -MAGIC/16)
      HALF, NEGONE     1/2 (m' = m/2 where C = 8 wraps) and -1 (r = m' c - 1)
      MINN, P2P        the smallest normal and 2^p: a subnormal x is scaled
                       by 2^p, exactly (log1p: MINN decides its tiny path's
                       underflow, and 2^p is not used)
      LH_j, LL_j       L_j = log(16/C) as two words, RN and then RN of the
                       rest, C = 8 + j for j = 1..7; entry 0 is 0
      Y_i              the tail's coefficient (-1)^i/(i+1), RN, i = K..D
      CH_i, CL_i       the head's, as two words, i = 0..K-1
      log, log1p:
      LN2H, LN2M,      ln 2 in three words: the first two TRUNCATED to p - nk
      LN2L             bits (nk, _k_width), so that k times either is exact,
                       the third the nearest to what is left (the study's
                       2.3; two words, the first model's choice, were short
                       by up to 2^3 times the bound: its defect 2)
      log2:
      IL2H, NIL2H,     1/ln 2 as two words, RN and then RN of the rest, and
      NIL2L            the negations of both, which the product by FMA reads
      log1p:
      SMALL, TINY      15/256, below which the reduction is skipped (r = x),
                       and 2^-(p+2), below which the tiny path answers
      BREL             2^-(p+G): the bound; `shift` inflates it for the
                       mark-rate law (2^shift times as wide)
    """
    p = fmt.prec
    magic = Fraction(3, 2) * 2 ** (p - 1)
    c = {}
    c["MAGIC"] = _enc_exact(fmt, magic)
    c["SIXTEEN"] = _enc_exact(fmt, 16)
    c["SIXTEENTH"] = _enc_exact(fmt, Fraction(1, 16))
    c["NMAGIC16"] = _enc_exact(fmt, -magic / 16)
    c["HALF"] = _pow2(fmt, -1)
    c["NEGONE"] = _enc_exact(fmt, -1)
    c["MINN"] = sf.min_normal_bits(fmt)
    if fn != "log1p":
        c["P2P"] = _pow2(fmt, p)
    for j in range(N):
        hi, lo = _words(fmt, _log16(16 if j == 0 else 8 + j), 2)
        if plant == "table_entry" and j == 3:
            hi += 1
        c[f"LH{j}"], c[f"LL{j}"] = hi, lo
    for i in range(K, D + 1):
        c[f"Y{i}"] = _enc(fmt, _log_coefficient(i))
    for i in range(K):
        c[f"CH{i}"], c[f"CL{i}"] = _words(fmt, _log_coefficient(i), 2)
    if fn == "log2":
        hi, lo = _words(fmt, _inv_ln2(), 2)
        if plant == "il2_short":
            lo = 0
        if plant == "il2h_ulp":
            hi += 1
        c["IL2H"] = hi
        c["NIL2H"], c["NIL2L"] = sf.negate(fmt, hi), sf.negate(fmt, lo)
    else:
        l2, nk = _ln2(), _k_width(fmt)
        h = _truncated(fmt, l2, p - nk)
        rest = l2 - _dec(fmt, h)
        mid = _truncated(fmt, rest, p - nk)
        low = _enc(fmt, rest - _dec(fmt, mid))
        if plant == "ln2_two_words":
            mid, low = 0, _enc(fmt, rest)
        if plant == "ln2h_ulp":
            h += 1
        c["LN2H"], c["LN2M"], c["LN2L"] = h, mid, low
    if fn == "log1p":
        c["SMALL"] = _enc_exact(fmt, Fraction(1, 16) if plant == "small_2m4"
                                else SMALL_LOG)
        c["TINY"] = _pow2(fmt, -(p + 2))
    c["BREL"] = _pow2(fmt, -(p + G) + shift - _bound_plant(plant))
    return c


def _log_reduce(b: Build, fn, c, k_, cl, plant):
    """The reduction, the same at every format (the study's 2.3): the
    namespace of m' (mp), c (cc), t (tc), r (r), k as a float (kf), and,
    for log1p, u_l (ul). Returns it with the instructions of the "reduce"
    phase made."""
    fmt = b.fmt
    p, mw = fmt.prec, fmt.man_w
    ib, ZERO, ONE, INT1 = k_["ib"], k_["ZERO"], k_["ONE"], k_["INT1"]
    x = cl.x
    MAGIC = b.const("MAGIC", c["MAGIC"])
    MANW = ib(mw, "MANTISSA_WIDTH")
    red = types.SimpleNamespace(ul=None)
    b.phase = "reduce"
    koff = c["MAGIC"] - fmt.bias         # MAGIC's encoding less the bias
    if fn == "log1p":
        uh, red.ul = b.two_sum(ONE, x)               # u = 1 + x = uh + ul
        xn, eoff = uh, ib(koff, "K_OFFSET")
        b.probes.update(uh=uh, ul=red.ul)
    else:
        issub = b.icmplt(cl.ax, b.const("MINN", c["MINN"]))
        xn = b.sel(b.mul(x, b.const("P2P", c["P2P"])), x, issub)
        eoff = b.sel(ib(koff - p, "K_OFFSET_SUB"), ib(koff, "K_OFFSET"), issub)
    m = b.ior(b.iand(xn, ib(fmt.man_mask, "MANTISSA_MASK")), ONE)
    eb = b.ishr(xn, MANW)                            # the biased exponent
    seed = b.recip_seed(m)
    red.tc = b.fma(seed, b.const("SIXTEEN", c["SIXTEEN"]), MAGIC)
    wrap = b.icmplt(red.tc, ib(c["MAGIC"] + 9, "C_WRAP"))     # C <= 8
    red.mp = b.sel(b.mul(m, b.const("HALF", c["HALF"])), m, wrap)
    red.cc = b.sel(ONE, b.fma(red.tc, b.const("SIXTEENTH", c["SIXTEENTH"]),
                              b.const("NMAGIC16", c["NMAGIC16"])), wrap)
    if plant == "wrap_off":
        wrap = ZERO
        red.mp, red.cc = m, b.fma(red.tc, b.const("SIXTEENTH", c["SIXTEENTH"]),
                                  b.const("NMAGIC16", c["NMAGIC16"]))
    red.r = b.fma(red.mp, red.cc, b.const("NEGONE", c["NEGONE"]))   # exact
    if plant == "r_ulp":
        red.r = b.fma(red.r, b.word(_pow2(fmt, -(p - 1)), "ULP"), red.r)
    kb = b.iadd(b.iadd(eb, eoff), b.sel(INT1, ZERO, wrap))
    red.kb = kb
    red.kf = b.sub(kb, MAGIC)                        # k, as a float: exact
    b.probes.update(m=m, tc=red.tc, cc=red.cc, r=red.r, kf=red.kf)
    return red


def _log_finalize(b: Build, fn, rnd, plant, c, cl, k_, R, mk, r):
    """The flag word and the specials of log, log2 and log1p, in the study's
    order of priority (section 4), lowest first: the main path's inexact (+ the
    mark), the exact cases, log1p's tiny path, the infinity, the negatives,
    zero and -1, NaN."""
    fmt = b.fmt
    x = cl.x
    ib, ZERO, ONE = k_["ib"], k_["ZERO"], k_["ONE"]
    INF, QNAN = k_["INF"], k_["QNAN"]
    INX, INXUNF = k_["INX"], k_["INXUNF"]
    INVALID = k_["INVALID"]
    DIVZ = ib(sf.FLAG_DIVZERO, "FL_DIVZERO")
    NINF = b.word(sf.inf_bits(fmt, 1), "NINF")
    NEGONE = b.const("NEGONE", c["NEGONE"])
    b.phase = "final"
    fl = INX
    if plant == "mark_forced":
        mk = ONE
    if plant != "mark_silenced":
        fl = b.ior(fl, b.sel(k_["MARKW"], ZERO, mk))
    # the exact cases carry no flag, and no mark: log(1) = +0, log2(2^k) = k
    if fn == "log":
        fl = b.sel(ZERO, fl, b.cmpeq(x, ONE))
    elif fn == "log2":
        if plant == "exact_x_one":
            fl = b.sel(ZERO, fl, b.cmpeq(x, ONE))
        else:
            fl = b.sel(ZERO, fl, b.cmpeq(r, ZERO))
    b.probes.update(mk=mk)

    b.phase = "special"
    bits = R
    if fn == "log1p":
        # |x| < 2^-(p+2): fma(-x, x, x) = x - x^2 under the attribute, and
        # the underflow where it is tiny after rounding, |x| < 2^emin or x =
        # +2^emin under rtz and rdn. -x is x IXOR the sign bit: one
        # instruction, so that none reads only the input (question 12)
        nx = b.ixor(x, ib(fmt.sign_mask, "SIGN_BIT"))
        tb = b.fma(nx, x, x, rnd)
        ut = b.icmplt(cl.ax, b.const("MINN", c["MINN"]))
        if rnd in (RTZ, RDN) and plant != "pminn_dropped":
            ut = b.sel(ONE, ut, b.cmpeq(x, b.const("MINN", c["MINN"])))
        tiny = b.icmplt(cl.ax, b.const("TINY", c["TINY"]))
        if plant != "tiny_path_off":
            bits = b.sel(tb, bits, tiny)
            fl = b.sel(b.sel(INXUNF, INX, ut), fl, tiny)
        bits = b.sel(INF, bits, cl.isinf)
        fl = b.sel(ZERO, fl, cl.isinf)
        lt = b.cmplt(x, NEGONE)                    # x < -1, -inf included
        bits = b.sel(QNAN, bits, lt)
        fl = b.sel(INVALID, fl, lt)
        m1 = b.cmpeq(x, NEGONE)
        bits = b.sel(NINF, bits, m1)
        fl = b.sel(DIVZ, fl, m1)
        bits = b.sel(x, bits, cl.iszero)           # log1p(+-0) = +-0
        fl = b.sel(ZERO, fl, cl.iszero)
    else:
        bits = b.sel(INF, bits, cl.isinf)
        fl = b.sel(ZERO, fl, cl.isinf)
        negnz = b.sel(ZERO, cl.neg, cl.iszero)     # negative and not zero
        bits = b.sel(QNAN, bits, negnz)
        fl = b.sel(INVALID, fl, negnz)
        bits = b.sel(NINF, bits, cl.iszero)        # log(+-0) = -inf
        fl = b.sel(DIVZ, fl, cl.iszero)
    bits = b.sel(QNAN, bits, cl.isnan)
    fl = b.sel(b.sel(INVALID, ZERO, cl.issnan), fl, cl.isnan)
    return b.finish(bits, fl)


def _build_log_dw(fn, fmt: FpFormat, rnd: int, G, shift, plant):
    """log, log2 or log1p at fp64, fp128 and fp256: V as a double word (the
    study's 2.3). The sum's ordering claims, each COMPUTED from the table's
    values and the seed cells' runs (docs/VALIDATION.md, parcel MB2's entry
    gives the figures): |k ln 2_h| >= |L_j|
    wherever k != 0 (0.693 against at most 0.575) and the sum is exact at
    k = 0 (k ln 2_h = 0), so Fast2Sum adds them; |L_j| >= |r Y| at every C
    but 16 (0.0645 against at most 0.0340 at C = 15, the least ratio, 1.9),
    where L is 0 and the Fast2Sum is exact, so Fast2Sum adds r Y's high word
    to L in log2; log2's |k| >= |log2 m'| (m' from 0.941 to 1.883: log2 m'
    from -0.087 to 0.913) for k + G; |S| >= |lo| for the last. The study
    adds r Y to A = k ln 2_h + L_j by TwoSum, "the exponents can tie", and so
    does this; |A| >= |r Y| holds in every case but those where A is 0 (k = 0
    with C = 16, or the wrap), by a factor of 1.9 or more (k = 0 and C = 15:
    0.0645 against 0.0340; k = -1 and C = 9: 0.118 against 0.057, a factor
    of 2.1), so a Fast2Sum would do, 3 instructions fewer a call: not taken,
    to keep the study's counts."""
    p = fmt.prec
    K, D = plan_log(fmt, G)
    if plant == "head_short":
        K -= 2
    c = _log_constants(fn, fmt, G, K, D, shift, plant)
    b = Build(fmt, rnd, f"{fn}-{fmt.name}-{sf.RND_NAMES[rnd]}")
    b.meta.update(fn=fn, G=G, K=K, D=D, N=N, shift=shift, plant=plant,
                  family="double word", scaled=False)
    k_ = _words_common(b)
    ib, ZERO, ONE = k_["ib"], k_["ZERO"], k_["ONE"]
    MANW = ib(fmt.man_w, "MANTISSA_WIDTH")
    cl = _classify_common(b, k_)
    x = cl.x

    # ---- reduce: C, c, r = m' c - 1 exact, k -------------------------------
    red = _log_reduce(b, fn, c, k_, cl, plant)
    r = red.r

    # ---- lookup: L_j = log(16/C), j = C mod 8, a SELECT tree ----------------
    b.phase = "lookup"
    Lh, Ll = _table(b, c, red.tc, k_, (lambda j: f"LH{j}", lambda j: f"LL{j}"))
    b.probes.update(Lh=Lh, Ll=Ll)

    # ---- log1p: the low word of 1 + x, and the r = x path -------------------
    corr = None
    kf = red.kf
    if fn == "log1p":
        b.phase = "lowword"
        # r_l = u_l 2^-k c, and r_l/(1 + r) by y ~ 1/(1 + r) from 1 - r by
        # Newton steps: error r^2, then 2^-16, 2^-32, 2^-64 and the last step's
        # rounding. 2^-k is taken as 0 past k = p + G + 2, where u_l moves
        # log1p by less than the bound: the first model built it for every k
        # and answered a NaN at max_normal (the study's defect 5)
        p2mk = b.ishl(b.isub(ib(fmt.bias + c["MAGIC"], "K_BIAS_MAGIC"),
                             red.kb), MANW)
        if plant != "p2mk_unclamped":
            p2mk = b.sel(ZERO, p2mk, b.icmplt(
                ib(c["MAGIC"] + p + G + 2, "K_CLAMP"), red.kb))
        rl = b.mul(b.mul(red.ul, p2mk), red.cc)
        if plant == "ul_dropped":
            rl = b.mul(b.mul(ZERO, p2mk), red.cc)
        nr0 = b.neg(r)
        y = b.sub(ONE, r)
        for _ in range(2 if plant == "newton_short" else 3):
            e = b.fma(nr0, y, b.sub(ONE, y))             # 1 - (1 + r) y
            y = b.fma(y, e, y)
        corr = b.mul(rl, y)
        b.probes.update(rl=rl, yinv=y, corr=corr, p2mk=p2mk)
        # |x| < 15/256: r = x, k = 0, C = 16 (L = 0), no low word
        sm = b.icmplt(cl.ax, b.const("SMALL", c["SMALL"]))
        r = b.sel(x, r, sm)
        kf = b.sel(ZERO, kf, sm)
        Lh, Ll = b.sel(ZERO, Lh, sm), b.sel(ZERO, Ll, sm)
        corr = b.sel(ZERO, corr, sm)
        b.probes.update(r_used=r, kf_used=kf, small=sm)

    # ---- Y(r) = log1p(r)/r: a single-word tail, K double-word steps ---------
    b.phase = "tail"
    nr = b.neg(r)
    y = b.const(f"Y{D}", c[f"Y{D}"])
    for i in range(D - 1, K - 1, -1):
        y = b.fma(y, r, b.const(f"Y{i}", c[f"Y{i}"]))
    b.phase = "head"
    yh, yl = y, None
    for i in range(K - 1, -1, -1):
        CH = b.const(f"CH{i}", c[f"CH{i}"])
        CL = b.const(f"CL{i}", c[f"CL{i}"])
        pp = b.mul(yh, r)
        ne = b.fma(yh, nr, pp)                        # pp - yh r = -(error)
        nl = b.fma(yl, nr, ne) if yl is not None else ne
        s, e = b.fast_two_sum(CH, pp)                 # |c| >= |pp|: ordered
        tt = b.sub(e, nl)
        yl = b.add(tt, CL) if c[f"CL{i}"] else tt
        yh = s

    # ---- r Y as a double word: lp = lph - nlpl ------------------------------
    b.phase = "Z"
    lph = b.mul(yh, r)
    nlpe = b.fma(yh, nr, lph)
    nlpl = b.fma(yl, nr, nlpe)
    if corr is not None:
        nlpl = b.sub(nlpl, corr)
    b.probes.update(lph=lph, nlpl=nlpl)

    # ---- the sum ------------------------------------------------------------
    b.phase = "recon"
    if fn == "log2":
        # F = L + r Y as a double word, times 1/ln 2 (two words), then k + it
        F, fe = b.fast_two_sum(Lh, lph)               # |L| >= |r Y| or L = 0
        Fl = b.sub(b.add(fe, Ll), nlpl)
        gh = b.mul(F, b.const("IL2H", c["IL2H"]))
        nge = b.fma(F, b.const("NIL2H", c["NIL2H"]), gh)
        ngl = b.fma(F, b.const("NIL2L", c["NIL2L"]), nge)
        ngl = b.fma(Fl, b.const("NIL2H", c["NIL2H"]), ngl)    # G = gh - ngl
        S, e = b.fast_two_sum(kf, gh)                 # |k| >= |gh| or k = 0
        lo = b.sub(e, ngl)
    else:
        kl = b.mul(kf, b.const("LN2H", c["LN2H"]))    # exact
        km = b.mul(kf, b.const("LN2M", c["LN2M"]))    # exact
        A, a = b.fast_two_sum(kl, Lh)                 # |k ln2h| >= |L| or k = 0
        S0, s = b.two_sum(A, lph)                     # the exponents can tie
        S, sm_ = b.fast_two_sum(S0, km)
        t1 = b.add(b.add(s, a), sm_)
        t2 = b.fma(kf, b.const("LN2L", c["LN2L"]), t1)
        t3 = b.add(t2, Ll)
        lo = b.sub(t3, nlpl)
    Vh, Vl = b.fast_two_sum(S, lo)                    # |S| >= |lo|: ordered
    b.probes.update(Vh=Vh, Vl=Vl)

    # ---- the final rounding and the in-lane test ----------------------------
    b.phase = "final"
    R = b.add(Vh, Vl, rnd)                            # the guess: rnd(Vh + Vl)
    # Bv = 2^-(p+G) |V_h|: exact; V_h is negative for x < 1
    Bv = b.mul(b.fabs(Vh), b.const("BREL", c["BREL"]))
    lo_dn = b.sub(Vl, Bv, RDN)
    lo_up = b.add(Vl, Bv, RUP)
    R1 = b.add(Vh, lo_dn, rnd)
    R2 = b.add(Vh, lo_up, rnd)
    mk = b.ixor(R1, R2)                               # nonzero: not decided
    b.probes.update(R=R, R1=R1, R2=R2, Bv=Bv)
    return _log_finalize(b, fn, rnd, plant, c, cl, k_, R, mk, r)


def _log32_constants(fn, fmt: FpFormat, G, K3, K2, D, shift, plant):
    """{role: bits} for the triple-word log, log2 and log1p (fp32): the
    double word's small constants (MAGIC, SIXTEEN, SIXTEENTH, NMAGIC16, HALF,
    NEGONE, MINN, P2P, SMALL, TINY, BREL), the table in three words (L_j_i),
    the coefficients (-1)^i/(i+1) as single words for the tail (Y_i), double
    words for the K2 middle steps (A_i_k) and triple words for the K3 first
    (B_i_k), and, for log and log1p, ln 2 in three words (LN2_0 to LN2_2, each
    the nearest to what the ones before leave, and the negations of the first
    two, which the product's error by FMA reads), for log2 1/ln 2 the same
    way (IL2_k, NIL2_0, NIL2_1)."""
    p = fmt.prec
    magic = Fraction(3, 2) * 2 ** (p - 1)
    c = {}
    c["MAGIC"] = _enc_exact(fmt, magic)
    c["SIXTEEN"] = _enc_exact(fmt, 16)
    c["SIXTEENTH"] = _enc_exact(fmt, Fraction(1, 16))
    c["NMAGIC16"] = _enc_exact(fmt, -magic / 16)
    c["HALF"] = _pow2(fmt, -1)
    c["NEGONE"] = _enc_exact(fmt, -1)
    c["MINN"] = sf.min_normal_bits(fmt)
    if fn != "log1p":
        c["P2P"] = _pow2(fmt, p)
    for j in range(N):
        for i, wd in enumerate(_words(fmt, _log16(16 if j == 0 else 8 + j), 3)):
            if plant == "table_entry" and (j, i) == (3, 0):
                wd += 1
            c[f"L{j}_{i}"] = wd
    lo_i = K3 + K2
    for i in range(lo_i, D + 1):
        c[f"Y{i}"] = _enc(fmt, _log_coefficient(i))
    for i in range(K3, lo_i):
        for k, wd in enumerate(_words(fmt, _log_coefficient(i), 2)):
            c[f"A{i}_{k}"] = wd
    for i in range(K3):
        for k, wd in enumerate(_words(fmt, _log_coefficient(i), 3)):
            c[f"B{i}_{k}"] = wd
    if fn == "log2":
        w0, w1, w2 = _words(fmt, _inv_ln2(), 3)
        if plant == "il2_short":
            w2 = 0
        if plant == "il2h_ulp":
            w0 += 1
        c["IL2_0"], c["IL2_1"], c["IL2_2"] = w0, w1, w2
        c["NIL2_0"], c["NIL2_1"] = sf.negate(fmt, w0), sf.negate(fmt, w1)
    else:
        w0, w1, w2 = _words(fmt, _ln2(), 3)
        if plant == "ln2_two_words":
            w2 = 0
        if plant == "ln2h_ulp":
            w0 += 1
        c["LN2_0"], c["LN2_1"], c["LN2_2"] = w0, w1, w2
        c["NLN2_0"], c["NLN2_1"] = sf.negate(fmt, w0), sf.negate(fmt, w1)
    if fn == "log1p":
        c["SMALL"] = _enc_exact(fmt, Fraction(1, 16) if plant == "small_2m4"
                                else SMALL_LOG)
        c["TINY"] = _pow2(fmt, -(p + 2))
    c["BREL"] = _pow2(fmt, -(p + G) + shift - _bound_plant(plant))
    return c


def _cascade(b: Build, terms):
    """The exact sum of `terms`, [(ref, negated)], a term's ref holding its
    NEGATION where `negated` (the error of a product by FMA is held so): a
    TwoSum chain from the first term, which must not be negated. Returns
    (the chain's sum, the list of its errors, which are exact: sum + errors
    is the terms' sum)."""
    (acc, neg0), rest = terms[0], terms[1:]
    assert not neg0
    errs = []
    for ref, neg in rest:
        acc, e = b.two_diff(acc, ref) if neg else b.two_sum(acc, ref)
        errs.append(e)
    return acc, errs


def _plain_sum(b: Build, terms):
    """The sum of `terms`, [(ref, negated)], by rounded adds in the given
    order (the smallest first): the lowest level of a sum, whose terms are
    under 2^-47 of the result's scale, so that each add's error is under
    2^-72 of it."""
    (acc, neg0), rest = terms[0], terms[1:]
    if neg0:
        acc = b.neg(acc)
    for ref, neg in rest:
        acc = b.sub(acc, ref) if neg else b.add(acc, ref)
    return acc


def _build_log_tw(fn, fmt: FpFormat, rnd: int, G, shift, plant):
    """log, log2 or log1p at fp32: V as three words (new design: the study
    models only exp there; this is exp's and exp2's structure, MB1's, applied
    to the log family). r = m' c - 1 is exact in ONE word, so there is no
    reduction to carry; Y(r) is evaluated in triple-word, double-word and
    single-word Horner steps (plan_log32); the table and ln 2 (or 1/ln 2) are
    three words each, k ln 2 by TwoProd against ln 2's words; and V is the sum
    of the three words' terms by levels - exactly (a TwoSum chain) down to
    2^-48 of the scale, by rounded adds below - normalised by Fast2Sums, then
    the final rounding through round-to-odd of the low words as exp's."""
    p = fmt.prec
    K3, K2, D = plan_log32(fmt, G)
    c = _log32_constants(fn, fmt, G, K3, K2, D, shift, plant)
    b = Build(fmt, rnd, f"{fn}-{fmt.name}-{sf.RND_NAMES[rnd]}-tw")
    b.meta.update(fn=fn, G=G, K3=K3, K2=K2, D=D, N=N, shift=shift,
                  plant=plant, family="triple word", scaled=False)
    k_ = _words_common(b)
    ib, ZERO, ONE, INT1 = k_["ib"], k_["ZERO"], k_["ONE"], k_["INT1"]
    MANW = ib(fmt.man_w, "MANTISSA_WIDTH")
    two_sum, fast_two_sum = b.two_sum, b.fast_two_sum
    cl = _classify_common(b, k_)
    x = cl.x

    # ---- reduce: C, c, r = m' c - 1 exact, k --------------------------------
    red = _log_reduce(b, fn, c, k_, cl, plant)
    r = red.r

    # ---- lookup: L_j = log(16/C) in three words ------------------------------
    b.phase = "lookup"
    L0, L1, L2 = _table(b, c, red.tc, k_,
                        tuple(lambda j, i=i: f"L{j}_{i}" for i in range(3)))
    b.probes.update(L0=L0, L1=L1, L2=L2)

    # ---- log1p: the low word of 1 + x, and the r = x path --------------------
    kf, corr_h, corr_l = red.kf, None, None
    if fn == "log1p":
        b.phase = "lowword"
        # rho = r_l/(1 + r) with r_l = u_l 2^-k c, as a double word, and log1p
        # of it, rho - rho^2/2: at fp32 r_l is up to 2^-24, so rho^2/2 (2^-49)
        # is far over the bound and rho^3/3 (2^-73) is not. 2^-k is taken as 0
        # past k = p + G + 2, where u_l moves log1p by less than the bound
        # (defect 5). u_l 2^-k is exact; r_l = rlh + rll by TwoProd with c;
        # y = 1/(1 + r) from 1 - r by two single-word Newton steps and a
        # double-word one (y_h, y_l = y_h e: 2^-48); rho = rl y by TwoProd of
        # the high words and the two cross products
        p2mk = b.ishl(b.isub(ib(fmt.bias + c["MAGIC"], "K_BIAS_MAGIC"),
                             red.kb), MANW)
        if plant != "p2mk_unclamped":
            p2mk = b.sel(ZERO, p2mk, b.icmplt(
                ib(c["MAGIC"] + p + G + 2, "K_CLAMP"), red.kb))
        ul2 = b.mul(red.ul, p2mk)
        if plant == "ul_dropped":
            ul2 = b.mul(ZERO, p2mk)
        rlh = b.mul(ul2, red.cc)
        nrle = b.fma(ul2, b.neg(red.cc), rlh)             # rlh - ul2 c = -rll
        nr0 = b.neg(r)
        y = b.sub(ONE, r)
        for _ in range(2):
            e = b.fma(nr0, y, b.sub(ONE, y))              # 1 - (1 + r) y
            y = b.fma(y, e, y)
        e = b.fma(nr0, y, b.sub(ONE, y))
        yl = b.mul(y, e)
        rh = b.mul(rlh, y)
        nre = b.fma(rlh, b.neg(y), rh)                    # rh - rlh y = -erh
        # rho_l = erh + rlh y_l + rll y = rlh y_l - w1 with w1 = nre + nrle y;
        # held negated, with rho_h^2/2 taken off: nrho_l = -rho_l, ncorr_l =
        # -(rho_l - rho_h^2/2)
        w1 = b.fma(nrle, y, nre)
        nrho_l = b.fma(b.neg(rlh), yl, w1)
        hrh = b.mul(rh, b.const("HALF", c["HALF"]))
        corr_h = rh
        corr_l = nrho_l if plant == "rho2_dropped" else \
            b.fma(hrh, rh, nrho_l)
        b.probes.update(rl=rlh, yinv=y, corr=corr_h, p2mk=p2mk)
        # |x| < 15/256: r = x, k = 0, C = 16 (L = 0), no low word
        sm = b.icmplt(cl.ax, b.const("SMALL", c["SMALL"]))
        r = b.sel(x, r, sm)
        kf = b.sel(ZERO, kf, sm)
        L0, L1, L2 = (b.sel(ZERO, w, sm) for w in (L0, L1, L2))
        corr_h, corr_l = b.sel(ZERO, corr_h, sm), b.sel(ZERO, corr_l, sm)
        b.probes.update(r_used=r, kf_used=kf, small=sm)

    # ---- Y(r): a single tail, double-word steps, triple-word steps ----------
    b.phase = "tail"
    nr = b.neg(r)
    y = b.const(f"Y{D}", c[f"Y{D}"])
    lo_i = K3 + K2
    for i in range(D - 1, lo_i - 1, -1):
        y = b.fma(y, r, b.const(f"Y{i}", c[f"Y{i}"]))
    b.phase = "head2"
    yh, yl = y, None
    for i in range(lo_i - 1, K3 - 1, -1):
        CH = b.const(f"A{i}_0", c[f"A{i}_0"])
        CL = b.const(f"A{i}_1", c[f"A{i}_1"])
        pp = b.mul(yh, r)
        ne = b.fma(yh, nr, pp)
        nl = b.fma(yl, nr, ne) if yl is not None else ne
        s, e = fast_two_sum(CH, pp)
        tt = b.sub(e, nl)
        yl = b.add(tt, CL) if c[f"A{i}_1"] else tt
        yh = s
    b.phase = "head3"
    y0, y1, y2 = yh, yl, None
    for i in range(K3 - 1, -1, -1):
        C0w = b.const(f"B{i}_0", c[f"B{i}_0"])
        C1w = b.const(f"B{i}_1", c[f"B{i}_1"])
        C2w = b.const(f"B{i}_2", c[f"B{i}_2"])
        c1, c2 = c[f"B{i}_1"], c[f"B{i}_2"]
        p0 = b.mul(y0, r)
        ne0 = b.fma(y0, nr, p0)                       # = -e0
        p1 = b.mul(y1, r) if y1 is not None else None
        ne1 = b.fma(y1, nr, p1) if y1 is not None else None
        p2 = b.mul(y2, r) if y2 is not None else None
        s0_, t0 = fast_two_sum(C0w, p0)               # level 0
        lv1 = [t0] + ([C1w] if c1 else []) + ([p1] if p1 is not None else [])
        acc, errs = lv1[0], []
        for term in lv1[1:]:
            acc, er = two_sum(acc, term)
            errs.append(er)
        acc, er = two_sum(acc, b.neg(ne0))
        errs.append(er)
        lv2 = errs + ([C2w] if c2 else [])
        s2_ = lv2[0]
        for term in lv2[1:]:
            s2_ = b.add(s2_, term)
        if ne1 is not None:
            s2_ = b.sub(s2_, ne1)
        if p2 is not None:
            s2_ = b.add(s2_, p2)
        a0, a1 = fast_two_sum(s0_, acc)
        a1, a2 = fast_two_sum(a1, s2_)
        y0, y1, y2 = a0, a1, a2
    b.probes.update(y0=y0, y1=y1, y2=y2)

    # ---- r Y as terms: P0 + e0 + P1 + e1 + P2 --------------------------------
    b.phase = "Z"
    P0 = b.mul(y0, r)
    nE0 = b.fma(y0, nr, P0)                           # P0 - y0 r = -e0
    P1 = b.mul(y1, r)
    nE1 = b.fma(y1, nr, P1)
    P2 = b.mul(y2, r)

    # ---- the sum -------------------------------------------------------------
    b.phase = "recon"
    if fn == "log2":
        # F = L + r Y as three words
        F0s, Ea = fast_two_sum(L0, P0)                # |L0| >= |P0| or L0 = 0
        S1, errs = _cascade(b, [(Ea, False), (L1, False), (nE0, True),
                                (P1, False)])
        S2 = _plain_sum(b, [(P2, False), (nE1, True), (L2, False)]
                        + [(e, False) for e in errs])
        F0, F1 = fast_two_sum(F0s, S1)
        F1, F2 = fast_two_sum(F1, S2)
        F0, F1 = fast_two_sum(F0, F1)
        # G = F / ln 2: F times 1/ln 2 in three words, TwoProd for the
        # products of the first levels and rounded products below
        I0, I1, I2 = (b.const(f"IL2_{i}", c[f"IL2_{i}"]) for i in range(3))
        NI0, NI1 = (b.const(f"NIL2_{i}", c[f"NIL2_{i}"]) for i in range(2))
        g0 = b.mul(F0, I0)
        ng0 = b.fma(F0, NI0, g0)
        g1 = b.mul(F0, I1)
        ng1 = b.fma(F0, NI1, g1)
        g2 = b.mul(F1, I0)
        ng2 = b.fma(F1, NI0, g2)
        q0, q1, q2 = b.mul(F0, I2), b.mul(F1, I1), b.mul(F2, I0)
        # V = k + G
        S0, Ea = fast_two_sum(kf, g0)                 # |k| >= |g0| or k = 0
        S1, errs = _cascade(b, [(Ea, False), (ng0, True), (g1, False),
                                (g2, False)])
        S2 = _plain_sum(b, [(q2, False), (q1, False), (q0, False),
                            (ng2, True), (ng1, True)]
                        + [(e, False) for e in errs])
    else:
        # k ln 2: TwoProd against ln 2's first two words, a rounded product
        # with the third
        LN0, LN1, LN2 = (b.const(f"LN2_{i}", c[f"LN2_{i}"]) for i in range(3))
        NLN0, NLN1 = (b.const(f"NLN2_{i}", c[f"NLN2_{i}"]) for i in range(2))
        kP0 = b.mul(kf, LN0)
        knE0 = b.fma(kf, NLN0, kP0)                   # kP0 - k L0 = -e
        kP1 = b.mul(kf, LN1)
        knE1 = b.fma(kf, NLN1, kP1)
        kP2 = b.mul(kf, LN2)
        s1, Ea = fast_two_sum(kP0, L0)                # |kP0| >= |L0| or k = 0
        S0, Eb = two_sum(s1, P0)                      # the exponents can tie
        lv1 = [(Ea, False), (Eb, False), (knE0, True), (kP1, False),
               (L1, False), (nE0, True), (P1, False)]
        if corr_h is not None:
            lv1.append((corr_h, False))
        S1, errs = _cascade(b, lv1)
        lv2 = [(P2, False), (nE1, True), (L2, False), (kP2, False),
               (knE1, True)]
        if corr_l is not None:
            lv2.append((corr_l, True))                # held negated
        S2 = _plain_sum(b, lv2 + [(e, False) for e in errs])
    V0, V1 = fast_two_sum(S0, S1)
    V1, V2 = fast_two_sum(V1, S2)
    V0, V1 = fast_two_sum(V0, V1)
    b.probes.update(V0=V0, V1=V1, V2=V2, Vh=V0)

    # ---- final: R = rnd(V0 + RO(V1 + V2)); the test on V1 + V2 -+ Bv ---------
    b.phase = "final"
    lo = _round_to_odd_add(b, V1, V2, INT1)
    R = b.add(V0, lo, rnd)
    Bv = b.mul(b.fabs(V0), b.const("BREL", c["BREL"]))
    lo_dn = _round_to_odd_add(b, V1, b.sub(V2, Bv, RDN), INT1)
    lo_up = _round_to_odd_add(b, V1, b.add(V2, Bv, RUP), INT1)
    R1 = b.add(V0, lo_dn, rnd)
    R2 = b.add(V0, lo_up, rnd)
    mk = b.ixor(R1, R2)
    b.probes.update(R=R, R1=R1, R2=R2, Bv=Bv)
    return _log_finalize(b, fn, rnd, plant, c, cl, k_, R, mk, red.r)


def build(name, fmt: FpFormat, rnd: int, *, guard=None, bound_shift=0,
          plant=None, n=None) -> Build:
    """`name` (one of NAMES, or of TRIG_NAMES) at `fmt` under the program's
    attribute `rnd`, instrumented (Build.fragment() is the routine). `guard`
    overrides the guard G (GUARD's, by default); `bound_shift` makes the
    in-lane bound 2^shift times as wide, so that marks are common enough to
    count (the mark-rate law, the study's 3.4); `plant` builds one fault of
    PLANTS (of the six), or of TRIG_PLANTS and REDUCTION_PLANTS (sin, cos,
    tan; at fp32 also TRIG_TW_PLANTS and TRIG_TW_ROUTINE_PLANTS, which no
    other format has).

    atan, asin, acos and atan2 (parcel M4G1; INV_NAMES) are the double word
    at fp64, fp128 and fp256; at fp32 atan is the triple word (parcel M4F1:
    family "triple word", meta K3, K2 and D for K and D, probes Vh, Vl, V2 and
    the model's, `plant` one of _INV_TW_PLANTS), and asin, acos and atan2 are
    the triple word too (parcel M4F2: three-word front, probes u0, wq and W2
    beside w0, w1 and w2); a name not built is refused by name, with the
    parcel that builds it; `plant` is one of INV_PLANTS (_INV_TW_PLANTS at
    fp32), a plant the build cannot reach refused by name. The Build keeps:
      probes   Vh, Vl, Bv, R, R1, R2, mk, th, tl, tt, Kk, c, nh, P, Nh0, Nh,
               Nl, Dh, Dl, sh, sl, rem0 (th and tl as inv_recon reads them,
               after the front's forcing)
      phases   every instruction's, Build.phase_of: front, sqrt (asin, acos),
               index, num, den, quotient, z, tail, head, atan_s, table, recon,
               final, classify, special
      meta     fn, G, N, K, D, rho (an exact rational), shift, plant, family
               ("double word"), the Fast2Sum and TwoSum counts, and data: the
               index's magic-number FMA, ("index", its value), which M4G4's
               budget freezes
    A lane is an encoding, or for atan2 a tuple (y, x) in Build.inputs' order.

    pow and powr (parcel M3G1; POW_NAMES) are the double word at fp64, fp128 and
    fp256: sign 2^t, t = Y log2 |X| (the section "pow and powr"). A lane is a
    tuple (x, y) in Build.inputs' order, ("a", "b"). pown, rootn and compound
    (parcel M3G2) are built on the same core at those formats, keyed by n; a
    lane of theirs is x alone, ("a",). At fp32, pow and powr are the triple
    word (parcel M3F1), as are pown, rootn (parcel M3F2) and compound (parcel
    M3F3), the last keyed by n as the double word's. `n` is the integer operand of the three that
    take one: given to pow, powr or any other name it is a ValueError by name
    ("pow takes no integer operand"). `plant` is one of POW_PLANTS (a fault
    the build cannot reach is refused by name); `guard` and `bound_shift` as
    above. The Build keeps:
      probes   Vh, Vl, Bv, R, R1, R2, mk, th0, th, tl, ex, tinyt, FIN, r, Lh,
               Ll, tq, rp, rh, nrl (pow_core's)
      phases   every instruction's, Build.phase_of: classify, front, reduce,
               table, tail, head, head2, Z, lookup, scale, recon, final,
               fixed-grid, special
      meta     fn, G, GL, GE, KL, DL, KE, DE, B1, B2 (Fractions: plan_pow's),
               n (None), N, OFF, shift, plant, family ("double word"), the
               Fast2Sum and TwoSum counts

    sin, cos and tan at fp32 (parcel M2F2; Logan, 2026-10-27) are the TRIPLE
    word at G = 40: V = V0 + V1 + V2, built by _build_trig_tw on parcel M2F1's
    triple-word reduction (family "triple word"); at fp64, fp128 and fp256 the
    double word (family "double word"). The probes below are the double
    word's; the triple word keeps r0, r1, r2, s0, s1, s2, C0, C1, C2, V0, V1,
    V2 and Vh (= V0) instead of rh, rl, sh, sl, ch, cl, Vh and Vl, and its
    meta has poly (((K3, K2, D) of S, (K3, K2, D) of C)), KS = K3 + K2, KC,
    DS, DC and rho, overshoot and proofs (the cushion's computed bound, and
    the names of the static proofs that held). G is fp32's GUARD alone:
    plan_reduction_tw refuses any other by name.

    sin, cos and tan (parcel M2G2a). The Build keeps, for parcel M2G2b's
    budget and rate law:
      probes   Vh, Vl (V after the quadrant's sign, before its one rounding),
               Bv, R, R1, R2 (the guess and the test's two ends, BEFORE the
               clamp), mk (the mark, after it), sh, sl, ch, cl (sin(r_h) and
               cos(r_h) with r_l's share, before the select), and the
               reduction's: rh, rl, q, small, inrange and the rest
      phases   every instruction's, in Build.phase_of: the reduction's red-*
               (red-setup to red-mid are the ones the model's budget freezes),
               z, S-tail, S-head, C-tail, C-head, sincos, select, quotient
               (tan), final, classify, range, special
      meta     fn, G, R (the range's exponent, None at fp64), rho (the
               polynomials' bound on |r|, an exact rational), KS, DS, KC, DC,
               shift, plant, family ("double word"), the Fast2Sum and TwoSum
               counts, and trig_reduction's: exact, data, two_prod, reduction,
               reduction_mid
    A plant that cannot act at that function or format is refused by name
    ("does not apply")."""
    if n is not None and name not in POW_NAMES:
        raise ValueError(f"{name} takes no integer operand (n = {n!r})")
    if name in POW_NAMES:
        if fmt.name == "fp32":
            return _build_pow_tw_family(name, fmt, rnd, guard, bound_shift,
                                        plant, n)
        G = _pow_args(name, fmt, rnd, plant, guard, n)
        return _build_pow_family(name, fmt, rnd, G, bound_shift, plant, n)
    if name in INV_NAMES:
        G = _inv_args(name, fmt, rnd, plant, guard)
        if fmt.name == "fp32":
            return _build_inv_tw(name, fmt, rnd, G, bound_shift, plant)
        return _build_inv(name, fmt, rnd, G, bound_shift, plant)
    if name in TRIG_NAMES:
        if fmt not in FORMATS:
            raise ValueError(f"{fmt!r} is not one of the four formats")
        if rnd not in sf.RND_NAMES:
            raise ValueError(f"rounding attribute {rnd!r} is not one of the "
                             f"five")
        triple = fmt.name == "fp32"
        if plant is not None and plant not in TRIG_PLANTS \
                and plant not in REDUCTION_PLANTS:
            if plant not in _TW_PLANTS:
                raise ValueError(f"unknown plant {plant!r}: "
                                 f"{', '.join(TRIG_PLANTS)}, "
                                 f"{', '.join(REDUCTION_PLANTS)}, "
                                 f"{', '.join(_TW_PLANTS)} (fp32)")
            if not triple:
                raise ValueError(f"plant {plant!r} does not apply to "
                                 f"{name} at {fmt.name}: it is a fault of the "
                                 f"triple word's, fp32's")
        G = GUARD[fmt.name] if guard is None else guard
        if triple:
            return _build_trig_tw(name, fmt, rnd, G, bound_shift, plant)
        return _build_trig(name, fmt, rnd, G, bound_shift, plant)
    if name not in NAMES:
        raise ValueError(f"{name!r} is not a math-library routine built so "
                         f"far: {', '.join(NAMES + TRIG_NAMES + tuple(_INV_BUILDERS) + tuple(_POW_BUILDERS) + tuple(_POW_N_BUILDERS))}")
    if fmt not in FORMATS:
        raise ValueError(f"{fmt!r} is not one of the four formats")
    if rnd not in sf.RND_NAMES:
        raise ValueError(f"rounding attribute {rnd!r} is not one of the five")
    if plant is not None and plant not in PLANTS:
        raise ValueError(f"unknown plant {plant!r}: {', '.join(PLANTS)}")
    family = "tw" if fmt.name == "fp32" else "dw"
    if plant is not None:
        families, names, _text = PLANTS[plant]
        if family not in families.split():
            raise ValueError(f"plant {plant!r} does not apply to the "
                             f"{'triple' if family == 'tw' else 'double'}-"
                             f"word fragments ({fmt.name})")
        if name not in names.split():
            raise ValueError(f"plant {plant!r} does not apply to {name}: "
                             f"{names}")
    G = GUARD[fmt.name] if guard is None else guard
    if name in LOG_NAMES:
        if family == "tw":
            return _build_log_tw(name, fmt, rnd, G, bound_shift, plant)
        return _build_log_dw(name, fmt, rnd, G, bound_shift, plant)
    if family == "tw":
        return _build_tw(name, fmt, rnd, G, bound_shift, plant)
    return _build_dw(name, fmt, rnd, G, bound_shift, plant)


def build_log(fmt: FpFormat, rnd: int, **kw) -> Build:
    """build("log", fmt, rnd, ...)."""
    return build("log", fmt, rnd, **kw)


def build_log2(fmt: FpFormat, rnd: int, **kw) -> Build:
    """build("log2", fmt, rnd, ...)."""
    return build("log2", fmt, rnd, **kw)


def build_log1p(fmt: FpFormat, rnd: int, **kw) -> Build:
    """build("log1p", fmt, rnd, ...)."""
    return build("log1p", fmt, rnd, **kw)


def build_exp(fmt: FpFormat, rnd: int, **kw) -> Build:
    """build("exp", fmt, rnd, ...)."""
    return build("exp", fmt, rnd, **kw)


def build_exp2(fmt: FpFormat, rnd: int, **kw) -> Build:
    """build("exp2", fmt, rnd, ...)."""
    return build("exp2", fmt, rnd, **kw)


def build_expm1(fmt: FpFormat, rnd: int, **kw) -> Build:
    """build("expm1", fmt, rnd, ...)."""
    return build("expm1", fmt, rnd, **kw)


# ---- the trigonometric reduction (parcel M2G1) --------------------------------
#
# The argument reduction that sin, cos and tan share: |x| = n pi/2 + r, with
# r = r_h + r_l, |r| <= pi/4 (1 + 2^-30) (2^-11 at fp32, G = 18: see
# trig_reduction) and n mod 4 in the low bits of q's encoding.
# Payne-Hanek against 2/pi's bits, design A of the study's 2.2 and 2.3
# (docs/studies/M2-trig.md; Logan's answers of 2026-10-14: 2/pi in bank words
# read by a SELECT shifter, 2^1024 at fp128 and fp256, fp64's whole range,
# G = 44, 46, 46). The construction below IS the study's model
# (docs/studies/m2/, m2plan.py and m2red.py), ported; nothing here imports
# it, and the port is held to it in the parcel's entry. M2G2's routines build
# on this interface; a change to a public name below is the lead's to approve.
#
# x = M 2^e, M the p-bit integer significand, e = E - (p-1). 2/pi =
# sum_k c_k 2^-((k+1) b), each chunk c_k a b-bit integer held exactly as a
# float. The bucket g - 1 = floor((E - p - 1) / b) picks the window c_(g-1) ..
# c_(g-2+L); sigma = e - g b is in [2 - b, 1]; x 2/pi = 2^sigma S (mod 4),
# S = sum_(j<L) M c_(g-1+j) 2^-(jb), and S is reduced modulo m = 2^(2-sigma)
# in S-hat units, where every product has a fixed grid and fixed bounds
# whatever sigma is. So every piece is bounded once, at generation, over the
# chunks that can stand at its position (_analyse), and the generator emits
# only the operations the bounds need.
#
# The phases: red-setup (E, the bucket, sigma's powers of two, M), red-window
# (the SELECT shifter), red-products, red-coarse, red-mid (the exact sum, where
# the cancellation happens), red-lower, red-scale (t V, r = t pi/2 as a double
# word, n) and red-small (|x| < RD(pi/4) takes r = |x|).
#
# The claims. An instruction the generator calls EXACT (its rounding loses
# nothing, by the static bounds) is recorded in Build.meta["exact"], and a
# rounding that SELECTS an integer (a quotient, a split's high part, a
# bucket) in Build.meta["data"]. reduction_audit() checks every exact claim on
# a lane against the exact operation. Each static proof of the generator that
# fails is a ValueError that names it.
#
# Marks. Figures here are READ from the study, COMPUTED from the generator's
# own static bounds (the cushion past pi/4) or stated as design; what was
# MEASURED is in docs/VALIDATION.md's entry for parcel M2G1.

# |x| < 2^R, None the whole range (the study's 2.3; Logan's answer 2 of
# 2026-10-14).
TRIG_RANGE = {"fp32": None, "fp64": None, "fp128": 1024, "fp256": 1024}

# The deepest cancellation the reduction must carry, |t| >= 2^-(lost+1)
# (the study's 1.4). fp32, fp64: READ from docs/TRANSCENDENTALS.md, every
# binade searched by host/tools/pi_worstcase.py. fp128, fp256: the study's
# MEASURED figures over the stated range [1, 2^1024): 123 at value exponent
# 909, which is past the docs' sampled 121, and 244, for which 245 is kept.
TRIG_LOST = {"fp32": 29, "fp64": 61, "fp128": 123, "fp256": 245}

_TRIG_DELTA = 3                  # the reduction's share of the bound: 2^-delta
_TRIG_LOW_CAP = 4                # the lower pieces' bound, in units of 2^bottom
_TRIG_PLAN_B_MIN = 2             # no plan for a chunk narrower than this
# the header the library reduces with, which --check holds the chunks to
_TWO_OPI_HEADER = (pathlib.Path(__file__).resolve().parents[2] / "host" / "src"
                   / "mp_2opi.h")

# Faults of the reduction, for the tests: build_reduction(..., plant=name),
# trig_reduction(..., plant=name). Each is the defect named; the value is its
# description. A plant that could not act (the fault is not reached at that
# format) is refused by name, so that none passes by doing nothing.
REDUCTION_PLANTS = {
    "chunk": "one bit flipped in a stored chunk of 2/pi, the middle one",
    "window": "the window read one word late: the shift one too large",
    "mid_inexact": "the mid pieces rounded, design B's sum, while design A's "
                   "claims stand",
    "exact_add": "the mid sum's first TwoSum a plain add, still claimed exact",
    "quadrant_dropped": "the last quadrant count left out of the sum q holds",
    "bucket_nearest": "the bucket's floor rounded to nearest, not down",
    "pio2_low": "pi/2's low word dropped",
    "claims_lost": "no claim recorded: Build.meta has no exact or data",
    "range_short": "the range word 2^(R-1), not 2^R",
    "split_unproved": "the split's range proof not enforced: a configuration "
                      "refused by it is built",
    "fast_as_two_sum": "every Fast2Sum of the reduction built as a TwoSum: "
                       "the same values, 3 more instructions each",
    "lw_understated": "the static bound of the mid sum's low word, kept in "
                      "Build.meta['reduction_mid'], 8 bits too small: no "
                      "value changes, the computed cushion bound falls below "
                      "a measured overshoot",
}

_AUDITED = (sf.OP_ADD, sf.OP_SUB, sf.OP_MUL, sf.OP_FMA)


def trig_gates(fmt):
    """(gs, gc): the definition's tiny gates at `fmt` as exponents. sin's
    tiny path takes |x| < 2^gs and cos's and tan's |x| < 2^gc; below them
    transcend.py answers by the neighbour rules (2 e + p + 2 <= 0 for sin,
    2 e + p + 3 <= 0 for cos and tan, e = floor(log2 |x|)), so a reduction
    is wanted from 2^(min(gs, gc) - 1) up (plan_reduction's Egate): -27,
    -57, -119 for both at fp64, fp128 and fp256; -12 and -13 at fp32."""
    p = fmt.prec
    return -((p + 3) // 2) + 1, -((p + 4) // 2) + 1


@functools.lru_cache(maxsize=None)
def _two_over_pi_int(nbits):
    """floor(2/pi 2^nbits), from mpmath at nbits + 64 bits (--check holds it
    to host/src/mp_2opi.h and to an integer derivation of pi)."""
    with mpmath.workprec(nbits + 64):
        v = _frac(mpmath.mpf(2) / mpmath.pi * (mpmath.mpf(2) ** nbits))
    return v.numerator // v.denominator


def _reduction_chunks(b, count):
    """c_0 .. c_(count-1): 2/pi = sum c_k 2^-((k+1) b), each a b-bit integer
    (the bits [k b, (k+1) b) after the binary point)."""
    nb = b * count
    t = _two_over_pi_int(nb)
    return [(t >> (nb - (k + 1) * b)) & ((1 << b) - 1) for k in range(count)]


@functools.lru_cache(maxsize=None)
def _pi():
    """pi to 3,000 bits, as the exact rational it is."""
    with mpmath.workprec(LN2_BITS):
        return _frac(+mpmath.pi)


def _ulp_exp(v, p):
    """floor(log2 v) - p + 1 for a rational v > 0: the exponent of v's ulp."""
    e0 = v.numerator.bit_length() - v.denominator.bit_length()
    return e0 - (1 if Fraction(2) ** e0 > v else 0) - p + 1


def _plan_b(fmt, G, lost, Emax, Egate, delta, b, L=None, bottom=None):
    """The reduction's parameters at fmt for guard G, a cancellation `lost`
    (|t| >= 2^-(lost+1)), arguments |x| < 2^(Emax+1) down to 2^Egate, and the
    chunk width b (m2plan.plan_b):
      budget   t's absolute error allowed: 2^-(p+G+delta+lost+1)
      L        chunks a lane: the tail 2^(1+p-(L-1)b) within budget/4
      bottom   the S-hat exponent below which a piece may round: the lower
               pieces' double-word sum within budget/4."""
    p = fmt.prec
    P = types.SimpleNamespace(fmt=fmt, G=G, lost=lost, delta=delta)
    P.budget = -(p + G + delta + lost + 1)
    if bottom is None:
        babs = math.floor(P.budget - 2 + 2 * p - math.log2(3 * _TRIG_LOW_CAP))
        bottom = babs - 1
    P.bottom = bottom
    P.b = b
    P.L = L if L is not None else 1 + math.ceil((1 + p - (P.budget - 2)) / b)
    P.Emax, P.Egate = Emax, Egate
    G0min, G0max = Egate - p - 1, Emax - p - 1
    P.gm1_min, P.gm1_max = G0min // b, G0max // b
    P.Z = max(0, -P.gm1_min)
    P.nchunks = P.gm1_max + P.L          # c_0 .. c_(nchunks-1)
    P.K = P.Z + P.nchunks                # the stored words
    P.bits = P.nchunks * b
    P.chunks = _reduction_chunks(b, P.nchunks)
    P.words = [0] * P.Z + P.chunks       # the table the window reads
    P.shifts = P.gm1_max - P.gm1_min + 1
    P.rows = _analyse(P)
    return P


def _positions(P):
    """[(j, smallest nonzero chunk, largest chunk, any chunk zero)] over the
    chunks that can stand at position j, for every bucket the range has."""
    out = []
    for j in range(P.L):
        cs = [P.chunks[gm1 + j] if gm1 + j >= 0 else 0
              for gm1 in range(P.gm1_min, P.gm1_max + 1)]
        nz = [c for c in cs if c]
        out.append((j, min(nz) if nz else 0, max(cs), 0 in cs))
    return out


def _analyse(P):
    """Static bounds of every piece in S-hat units: for position j, T_j in
    [2^(p-1) cmin, (2^p - 1) cmax] 2^-(jb) on grid 2^-(jb); the TwoProd pieces
    P_j = RN(T_j) (grid >= max(2^-(jb), ulp(Tmin))) and rho_j = T_j - P_j
    (|rho_j| <= ulp(Tmax), grid 2^-(jb)). Rows (j, log2 Tmin, log2 Tmax, P's
    grid exponent, rho's bound exponent, rho's grid exponent), None for a
    position no bucket gives a chunk."""
    p = P.fmt.prec
    rows = []
    for j, cmin, cmax, _zero in _positions(P):
        if cmax == 0:
            rows.append((j, None, None, None, None, None))
            continue
        tmin = Fraction((1 << (p - 1)) * cmin, 1 << (j * P.b))
        tmax = Fraction(((1 << p) - 1) * cmax, 1 << (j * P.b))
        pgrid = max(-j * P.b, _ulp_exp(tmin, p))
        rows.append((j, math.log2(tmin), math.log2(tmax), pgrid,
                     _ulp_exp(tmax, p), -j * P.b))
    return rows


def plan_reduction(fmt, G, *, R="default", b=None):
    """The trigonometric reduction's plan at `fmt` for guard G, a
    types.SimpleNamespace, for every argument 2^Egate <= |x| < 2^R (the whole
    range where R is None). `R` is TRIG_RANGE's by default; a smaller R is
    planned with the same TRIG_LOST, which covers it. A larger one, and R =
    None where TRIG_RANGE is 1024 (fp128, fp256), is refused naming 2^1024,
    the range the cancellation was measured over; so is an R of 0 or less
    and a 2^R the format does not hold (fp64 at 1024).

    Fields: b (the chunk width, the widest for which the coarse sum is
    provably exact: searched downward from the exact combination's, unless
    `b` is given), L (chunks a lane), Z (leading zero words), K (words
    stored), nchunks, bits (of 2/pi), bottom, budget (log2 of t's error
    allowed), delta, gm1_min, gm1_max (the buckets g - 1), shifts, chunks
    (c_0 ..), words (Z zeros, then the chunks: the table), rows (the static
    bounds, _analyse), Emax and Egate (the exponents of the range's ends),
    and fmt, G, lost, R.

    Where no plan exists the answer is a ValueError that names the proof:
    "no plan: the exact combination needs b <= 2p + 1 + bottom = -7 ..." (fp32
    at G = 40), or "b = 109: the coarse sum is not exact" (fp128, a b given)."""
    if fmt.name not in TRIG_LOST:
        raise ValueError(f"{fmt.name}: no cancellation figure (TRIG_LOST)")
    if R == "default":
        R = TRIG_RANGE[fmt.name]
    if R is not None and (not isinstance(R, int) or isinstance(R, bool)
                          or R < 1):
        raise ValueError(f"R = {R!r}: the range is None or an exponent of "
                         f"at least 1")
    if R is not None and R > fmt.emax:
        raise ValueError(f"R = {R}: 2^R is not a finite {fmt.name} number "
                         f"(the largest power of two is 2^{fmt.emax}); the "
                         f"whole range is R = None")
    top = TRIG_RANGE[fmt.name]
    if top is not None and (R is None or R > top):
        raise ValueError(
            f"R = {R}: past 2^{top}, the range TRIG_LOST[{fmt.name!r}] = "
            f"{TRIG_LOST[fmt.name]} was measured over (pi_worstcase's search "
            f"of every binade of [1, 2^{top}), the study's 1.4)")
    p = fmt.prec
    lost = TRIG_LOST[fmt.name]
    gs, gc = trig_gates(fmt)
    Emax = (R - 1) if R is not None else fmt.emax
    Egate = min(gs, gc) - 1
    if b is not None and b < _TRIG_PLAN_B_MIN:
        raise ValueError(f"b = {b}: no plan for a chunk under "
                         f"{_TRIG_PLAN_B_MIN} bits")
    if b is None:
        budget = -(p + G + _TRIG_DELTA + lost + 1)
        bottom = math.floor(budget - 2 + 2 * p
                            - math.log2(3 * _TRIG_LOW_CAP)) - 1
        if 2 * p + 1 + bottom < _TRIG_PLAN_B_MIN:
            raise ValueError(
                f"no plan: the exact combination needs b <= 2p + 1 + bottom "
                f"= {2 * p + 1 + bottom} (budget {budget}, bottom {bottom})")
        if p - 4 < _TRIG_PLAN_B_MIN:
            raise ValueError(f"no plan: the coarse sum needs b <= p - 4 = "
                             f"{p - 4}")
    cand = b
    while True:
        P = _plan_b(fmt, G, lost, Emax, Egate, _TRIG_DELTA,
                    cand if cand is not None
                    else min(p - 4, 2 * p + 1 + bottom))
        # the coarse sum: three terms of at most m <= 2^b on the grid of P_1's
        # ulp, which a chunk with leading zeros makes finer
        pgrid1 = P.rows[1][3] if len(P.rows) > 1 else None
        if math.log2(3) + P.b - min(0, pgrid1 or 0) < p:
            P.R = R
            return P
        if b is not None:
            raise ValueError(
                f"b = {b}: the coarse sum is not exact (three terms of at "
                f"most 2^{b} on the grid 2^{pgrid1} of P_1's ulp need "
                f"log2(3) + b - min(0, {pgrid1}) < p = {p})")
        cand = P.b - 1
        if cand < _TRIG_PLAN_B_MIN:
            raise ValueError("no plan: the coarse sum is exact for no chunk "
                             f"of {_TRIG_PLAN_B_MIN} bits or more")


class ReductionValue:
    """A value of the reduction with static bounds: |v| <= 2^mag (mag a
    float, log2) and v a multiple of 2^grid (grid an int, the exponent). The
    generator's proofs of exactness read these two numbers and no lane's
    value: `ref` is the instruction (or word) holding it."""
    __slots__ = ("ref", "mag", "grid")

    def __init__(self, ref, mag, grid):
        self.ref, self.mag, self.grid = ref, mag, grid

    def __repr__(self):
        return (f"ReductionValue({self.ref}, mag {self.mag:.2f}, "
                f"grid {self.grid})")


def _lg(x):
    return math.log2(x) if x > 0 else -1e9


class _Red:
    """The reduction under construction: the Build, the plan, the plant and
    the claims. Not public: reduction_front() and trig_reduction() make one."""

    def __init__(self, b, P, plant, rho_half=False, late_from=None):
        self.b, self.P, self.plant = b, P, plant
        # the front's two switches (parcel M2F1), both off for M2G1's builds:
        # rho_half takes |rho_j| <= ulp(P_j)/2 and not ulp(P_j); late_from, an
        # int, leaves the products of the positions from it on to the tail
        if late_from is not None and (not isinstance(late_from, int)
                                      or isinstance(late_from, bool)
                                      or late_from < 2):
            raise ValueError(f"late_from = {late_from!r}: None, or the first "
                             f"late position, an int of 2 or more (the "
                             f"coarse sum reads positions 0 and 1)")
        self.rho_half, self.late_from = bool(rho_half), late_from
        self.fmt = fmt = b.fmt
        if P.fmt != fmt:
            raise ValueError(f"the plan is for {P.fmt.name}, the build for "
                             f"{fmt.name}")
        self.p, self.mw, self.bias = fmt.prec, fmt.man_w, fmt.bias
        self.bb = P.b
        self.full = (1 << fmt.width) - 1
        self.fired = set()
        if plant == "claims_lost":
            self.fired.add(plant)
        else:
            b.meta.setdefault("exact", set())
            b.meta.setdefault("data", set())
        b.meta["reduction"] = P
        b.meta.setdefault("two_prod", 0)
        self.ZERO = b.word(0, "ZERO")
        self.magic_val = Fraction(3, 2) * 2 ** (self.p - 1)
        self.magic_bits = _enc_exact(fmt, self.magic_val)
        self.magic = b.const("MAGIC", self.magic_bits)

    # words
    def wi(self, v):
        return self.b.word(v & self.full)

    def wx(self, v):
        return self.b.word(_enc_exact(self.fmt, v))

    def wv(self, v):
        return self.b.word(_enc(self.fmt, v))

    # claims
    def exact(self, ref):
        if self.plant != "claims_lost":
            self.b.meta["exact"].add(ref)
        return ref

    def data(self, ref):
        if self.plant != "claims_lost":
            self.b.meta["data"].add(ref)
        return ref

    def two_prod(self):
        self.b.meta["two_prod"] += 1

    def fast(self, a, c):
        if self.plant == "fast_as_two_sum":
            self.fired.add(self.plant)
            return self.b.two_sum(a, c)
        return self.b.fast_two_sum(a, c)

    def add_exact(self, a, c):
        """a + c claimed exact: both on known grids and the sum fits p bits
        by their bounds, else None (the static proof fails)."""
        g = min(a.grid, c.grid)
        mag = _lg(2 ** a.mag + 2 ** c.mag)
        if mag - g >= self.p:
            return None
        return ReductionValue(self.exact(self.b.add(a.ref, c.ref)), mag, g)

    def mod_m(self, fr, v, guard=False):
        """v reduced modulo m: q = MAGIC + round(v/m), r = v - q m, exact;
        with `guard`, 0 where |v| >= 2^(p-1) m (v's ulp is then a multiple of
        m)."""
        b = self.b
        q = self.data(b.fma(v.ref, fr.inv_m, self.magic))
        nq = self.exact(b.sub(self.magic, q))
        r = self.exact(b.fma(nq, fr.m, v.ref))
        if guard:
            thr = b.iadd(fr.m, self.wi((self.p - 1) << self.mw))
            small = b.cmplt(b.fabs(v.ref), thr)
            r = b.sel(r, self.ZERO, small)
        # |r| <= m <= 2^b, and r = v - q m is a multiple of min(grid, 2)
        return ReductionValue(r, min(v.mag, self.bb + 0.0), min(v.grid, 1))

    def check_fired(self):
        if self.plant is not None and self.plant not in self.fired:
            raise ValueError(f"plant {self.plant!r} does not apply at "
                             f"{self.fmt.name} (G = {self.P.G}, R = "
                             f"{self.P.R}): the fault is not reached")


def _window(R, shift):
    """The L words words[s + j], j < L, s the shift (an integer in the low
    bits of `shift`'s encoding), by a SELECT log-shifter: at the level of bit
    i an array of L + 2^i - 1 values, each the SELECT of two of the level
    above. Bank words only. -> [refs]."""
    b, P = R.b, R.P
    words = list(P.words)
    if R.plant == "chunk":
        words[P.Z + P.nchunks // 2] ^= 1 << (P.b // 2)
        R.fired.add("chunk")
    arr = [R.ZERO if k < P.Z else
           b.const(f"CHUNK{k - P.Z}", _enc_exact(R.fmt, c))
           for k, c in enumerate(words)]
    nbits = max(1, (P.shifts - 1).bit_length())
    for i in range(nbits - 1, -1, -1):
        bit = b.iand(shift, R.wi(1 << i))
        need = P.L + (1 << i) - 1
        nxt = []
        for k in range(need):
            lo = arr[k] if k < len(arr) else arr[-1]
            hi = arr[k + (1 << i)] if k + (1 << i) < len(arr) else arr[-1]
            nxt.append(b.sel(hi, lo, bit))
        arr = nxt
    return arr[:P.L]


def _front(R, x):
    b, P, fmt = R.b, R.P, R.fmt
    p, mw, bias, bb, L = R.p, R.mw, R.bias, R.bb, P.L
    wi, wx, wv, ZERO, MAGIC = R.wi, R.wx, R.wv, R.ZERO, R.magic
    fr = types.SimpleNamespace(plan=P, magic=MAGIC)
    b.phase = "red-setup"
    # E from the encoding; the bucket first, since the window needs it
    Eb = b.ishr(b.iand(x, wi(fmt.exp_mask << mw)), wi(mw))
    Ebm = b.ior(Eb, MAGIC)                              # MAGIC + Eb
    # G0p = G0 + 2 - b, G0 = Eb - bias - p - 1
    G0p = R.exact(b.sub(Ebm, wx(R.magic_val + bias + p + 1 - 2 + bb)))
    # g - 1 = floor((G0 + 1/2)/b) = floor((G0p + b - 3/2)/b)
    INVB = b.const("INVB", _enc(fmt, Fraction(1, bb)))
    FLOOROFF = b.const("FLOOROFF", _enc(fmt, Fraction(2 * bb - 3, 2 * bb)))
    y = b.fma(G0p, INVB, FLOOROFF)
    # the floor: RDN (the plant rounds to nearest)
    nearest = R.plant == "bucket_nearest"
    if nearest:
        R.fired.add("bucket_nearest")
    gm1m = R.data(b.add(y, MAGIC, RNE if nearest else RDN))   # MAGIC + (g-1)
    late = R.plant == "window"
    if late:
        R.fired.add("window")
    shift = b.iadd(gm1m, wi(P.Z + (1 if late else 0)))

    b.phase = "red-window"
    win = _window(R, shift)

    b.phase = "red-setup"
    # sigma, its powers of two (built on the encoding), and M: after the
    # window, so that they are not live across it
    gm1 = R.exact(b.sub(gm1m, MAGIC))
    sig = R.exact(b.fma(gm1, wx(-bb), G0p))             # sigma
    sigm = R.exact(b.add(sig, MAGIC))                   # MAGIC + sigma
    V = b.ishl(b.isub(sigm, wi(R.magic_bits - bias)), wi(mw))   # 2^sigma
    U = b.isub(wi((2 * bias) << mw), V)                         # 2^-sigma
    m = b.iadd(U, wi(2 << mw))                                  # 4U
    inv_m = b.isub(V, wi(2 << mw))                              # V/4
    b.probes.update(sig=sig, V=V, U=U, gm1=gm1, m=m, inv_m=inv_m)
    M = b.ior(b.iand(x, wi(fmt.man_mask)), wi((bias + p - 1) << mw))
    nM = b.ixor(M, wi(fmt.sign_mask))                   # -M, for TwoProd
    b.probes.update(M=M)
    fr.M, fr.nM, fr.U, fr.V, fr.m, fr.inv_m = M, nM, U, V, m, inv_m
    fr.sig, fr.gm1, fr.win = sig, gm1, win

    b.phase = "red-products"
    rows = {r[0]: r for r in P.rows}
    need = P.budget - 3                                 # S-hat accuracy
    built = {}

    def product(j, phase="red-products"):
        """(P_j, rho_j) of position j, built on the first request (in the
        phase `phase`) and kept: None where no bucket gives j a chunk, rho_j
        None where it is below the accuracy needed. The loop below asks for
        the early positions; the tail of a front built with late_from asks
        for the rest (fr.product), when it wants them."""
        if j in built:
            return built[j]
        keep, b.phase = b.phase, phase
        # the chunk scaled by 2^-(jb), exactly: one MUL, shared by the
        # product and its error
        Wj = win[j] if j == 0 else R.exact(
            b.mul(win[j], wx(Fraction(1, 2 ** (j * bb)))))
        _j, _lmin, lmax, pgrid, rhomag, rhogrid = rows[j]
        if lmax is None:
            res = None
        else:
            Pj = b.mul(M, Wj)
            if rhomag > need:                           # the low word counts
                R.two_prod()
                nrho = R.exact(b.fma(nM, Wj, Pj))       # = P - T = -rho
                rho = b.neg(nrho)
                # |rho_j| <= ulp(P_j) (the study's, and M2G1's) or, with the
                # switch rho_half, ulp(P_j)/2: P_j is the rounding to
                # nearest of T_j, so the tighter bound is the truth, and
                # fp32's triple word needs it (its lower group's proof)
                res = (ReductionValue(Pj, lmax + 1e-9, pgrid),
                       ReductionValue(rho, rhomag - 1.0 if R.rho_half
                                      else rhomag, rhogrid))
            else:
                res = (ReductionValue(Pj, lmax + 1e-9, pgrid), None)
        b.phase = keep
        built[j] = res
        return res

    early = L if R.late_from is None else min(L, R.late_from)
    prods = [product(j) for j in range(early)]
    if prods[0] is not None:
        b.probes.update(P0=prods[0][0].ref)
    fr.prods, fr.product = prods, product

    b.phase = "red-coarse"
    nqs = []                    # -k for every quadrant count taken out
    # A position whose chunk is zero in every bucket the range has (a range
    # below 2^p leaves position 0, and below 2^(p-b) position 1, without
    # one) contributes nothing: its pieces are left out.
    P0, rho0 = prods[0] if prods[0] is not None else (None, None)
    P1, _rho1 = prods[1] if len(prods) > 1 and prods[1] is not None \
        else (None, None)
    coarse = []
    if P0 is not None:
        coarse.append(R.mod_m(fr, P0, guard=True))
    if rho0 is not None:
        coarse.append(R.mod_m(fr, rho0))
    if P1 is not None:
        coarse.append(R.mod_m(fr, P1))
    if not coarse:
        raise ValueError("no coarse piece: the range leaves positions 0 and "
                         "1 without a chunk, and nothing fixes the quadrant")
    VI = coarse[0]
    for c in coarse[1:]:
        nxt = R.add_exact(VI, c)
        if nxt is None:
            raise ValueError(
                f"the coarse sum is not exact: 2^{VI.mag:.2f} on grid "
                f"2^{VI.grid} and 2^{c.mag:.2f} on grid 2^{c.grid} do not "
                f"fit {p} bits (b = {bb})")
        VI = nxt
    q1 = R.data(b.fma(VI.ref, V, MAGIC))                # MAGIC + round(VI/U)
    nk1 = R.exact(b.sub(MAGIC, q1))
    fI = R.exact(b.fma(nk1, U, VI.ref))                 # |fI| <= U/2
    nqs.append(nk1)
    b.probes.update(fI=fI)
    fr.coarse, fr.fI, fr.nqs = coarse, fI, nqs
    return fr


def reduction_front(b, x, P, *, plant=None, rho_half=False, late_from=None):
    """The reduction's front, appended to the Build `b` for the argument ref
    `x`: the setup (red-setup), the window (red-window), the products
    (red-products) and the coarse sum (red-coarse). The reduction is of |x|.
    A types.SimpleNamespace of refs and bounds:
      M, nM        the integer significand of |x| as a float, and -M
      U, V, m, inv_m   2^-sigma, 2^sigma, 4 U and V/4 (powers of two built on
                   the encoding), the quadrant unit and the modulus
      sig, gm1     sigma and g - 1, exact floats; magic, the word MAGIC
      prods        for j < L: None where no bucket gives position j a chunk,
                   else (P_j, rho_j), ReductionValues, T_j = M c 2^-(jb) =
                   P_j - rho_j exactly; rho_j None where it is below the
                   accuracy needed
      product      product(j, phase="red-products"): the same pair for any
                   position, built (in `phase`) on the first request and kept
      coarse, fI   the pieces mod m and f_I, |f_I| <= U/2, exact, which is
                   (P_0 + rho_0 + P_1) mod U
      nqs          the negated quadrant counts taken out so far, [-k_1]
    What follows (trig_reduction's mid, lower, scale and small parts) is what
    a triple word would replace. A static proof that fails is a ValueError
    naming it. `plant`: one of REDUCTION_PLANTS (the front's act).

    Two switches (parcel M2F1), both off by default, so that with them off
    nothing here differs from M2G1's front, instruction for instruction:
      rho_half     the bound on the low word of a product is ulp(P_j)/2, not
                   ulp(P_j): P_j is T_j rounded to nearest, so it is the
                   truth, and fp32's triple word needs it (with the looser
                   bound its lower group's proof "lower group: low word +
                   TwoSum error exact" fails at G = 40, by name). It changes
                   the static bounds of the rho pieces, and so which pieces
                   the tail splits and where it routes them, not a value
      late_from    an int of 2 or more: the products of the positions from it
                   on are not built here (`prods` then holds the positions
                   below it only) but when the tail asks, product(j,
                   "red-products-low"), after the upper group's sum: with the
                   triple word the 18 instructions of positions 4 to 8, and
                   the design's order keeps one value less live (23, not 24,
                   MEASURED on the study's model, all nine products first)."""
    if plant is not None and plant not in REDUCTION_PLANTS:
        raise ValueError(f"unknown plant {plant!r}: "
                         f"{', '.join(REDUCTION_PLANTS)}")
    return _front(_Red(b, P, plant, rho_half, late_from), x)


def _tail(R, x, fr):
    b, P, fmt = R.b, R.P, R.fmt
    p, mw, bias, bb, L = R.p, R.mw, R.bias, R.bb, P.L
    wi, wx, ZERO, MAGIC = R.wi, R.wx, R.ZERO, R.magic
    U, V = fr.U, fr.V
    prods, fI, nqs = fr.prods, fr.fI, fr.nqs
    variant = "B" if R.plant == "mid_inexact" else "A"
    if variant == "B":
        R.fired.add("mid_inexact")

    b.phase = "red-mid"
    bottom = P.bottom
    MQ = b.const("MQ", _enc_exact(
        fmt, Fraction(3, 2) * Fraction(2) ** (p - 1 + bottom)))
    mids, lows = [], []

    def place(v):
        """Classify a piece against the bottom: mid, split, or lower."""
        if v is None:
            return
        if v.grid >= bottom:
            mids.append(v)
        elif v.mag < bottom:
            lows.append(v)
        else:
            if v.mag >= p - 2 + bottom:
                if R.plant != "split_unproved":
                    raise ValueError(
                        f"the split's magic is out of range: a piece of "
                        f"2^{v.mag:.2f} on grid 2^{v.grid} reaches the "
                        f"magic's 2^{p - 2 + bottom} (p - 2 + bottom) at "
                        f"the bottom 2^{bottom}")
                R.fired.add("split_unproved")
            hi = R.exact(b.sub(R.data(b.add(v.ref, MQ)), MQ))
            lo = R.exact(b.sub(v.ref, hi))
            mids.append(ReductionValue(hi, v.mag + 1e-9, bottom))
            lows.append(ReductionValue(lo, bottom, v.grid))

    rho1 = prods[1][1] if len(prods) > 1 and prods[1] is not None else None
    place(rho1)
    for j in range(2, L):
        if prods[j] is None:
            continue
        Pj, rhoj = prods[j]
        if Pj.mag >= -1:                            # may carry quadrant bits
            Pj = R.mod_m(fr, Pj)
            Pj.mag = min(Pj.mag, prods[j][0].mag)
        place(Pj)
        place(rhoj)
    # the mid pieces, summed exactly: largest first, TwoSum where a plain
    # add is not provably exact, the low words added exactly
    mids.sort(key=lambda v: -v.mag)
    if not mids:
        raise ValueError("the mid sum has no piece: nothing lies above the "
                         "bottom")
    if variant == "A":
        # largest first into (h, lw), the double word h + lw exact
        # throughout: a piece goes into the low word where that sum is
        # provably exact, else into h where that is, else by TwoSum
        h = mids[0]
        lw = None
        planted = R.plant != "exact_add"
        for v in mids[1:]:
            if lw is not None:
                s = R.add_exact(lw, v)
                if s is not None:
                    lw = s
                    continue
            s = R.add_exact(h, v)
            if s is not None:
                h = s
                continue
            if not planted:
                # the plant: a plain add where a TwoSum is needed, claimed
                planted = True
                R.fired.add("exact_add")
                h = ReductionValue(R.exact(b.add(h.ref, v.ref)),
                                   _lg(2 ** h.mag + 2 ** v.mag),
                                   min(h.grid, v.grid))
                continue
            ss, ee = b.two_sum(h.ref, v.ref)
            g = min(h.grid, v.grid)
            nh = ReductionValue(ss, _lg(2 ** h.mag + 2 ** v.mag), g)
            ev = ReductionValue(ee, nh.mag - p, g)
            h = nh
            if lw is None:
                lw = ev
            else:
                nlw = R.add_exact(lw, ev)
                if nlw is None:
                    raise ValueError(
                        f"the mid sum's low word is not exact: 2^{lw.mag:.2f}"
                        f" on grid 2^{lw.grid} and 2^{ev.mag:.2f} on grid "
                        f"2^{ev.grid} do not fit {p} bits")
                lw = nlw
        b.probes.update(mid_h=h.ref)
        mid = {"h": (h.mag, h.grid), "lw": None}
        if lw is not None:
            under = R.plant == "lw_understated"
            if under:
                R.fired.add(R.plant)
            mid["lw"] = (lw.mag - (8 if under else 0), lw.grid)
        b.meta["reduction_mid"] = mid
        # the mid sum modulo U, exactly
        q2 = R.data(b.fma(h.ref, V, MAGIC))
        nk2 = R.exact(b.sub(MAGIC, q2))
        h2 = ReductionValue(R.exact(b.fma(nk2, U, h.ref)), h.mag, h.grid)
        nqs.append(nk2)
        # fI + mid, exactly, as a double word: TwoSum, then the low words
        s, e = b.two_sum(fI, h2.ref)
        if lw is not None:
            e = R.exact(b.add(e, lw.ref))
        # the quadrant once more: |s| <= U
        q3 = R.data(b.fma(s, V, MAGIC))
        nk3 = R.exact(b.sub(MAGIC, q3))
        s3 = R.exact(b.fma(nk3, U, s))
        nqs.append(nk3)
        xh, xl = b.two_sum(s3, e)                       # exact, renormalised
    else:
        # design B (the plant mid_inexact, and only that): the mid pieces
        # join the lower ones, summed with the double-word accuracy only;
        # fI is exact
        lows = mids + lows
        xh, xl = fI, None
    b.probes.update(xh=xh)

    b.phase = "red-lower"
    lows.sort(key=lambda v: -v.mag)
    b.meta.setdefault("reduction_mid", {})["lows"] = _lg(
        sum(2 ** v.mag for v in lows))
    lh = ll = None
    need = P.budget - 3
    acc_need = need + p                     # below this a plain add is fine
    for v in lows:
        if lh is None:
            lh = v.ref
            continue
        if v.mag > acc_need:
            lh, e = b.two_sum(lh, v.ref)
            ll = e if ll is None else b.add(ll, e)
        else:
            ll = v.ref if ll is None else b.add(ll, v.ref)
    if lh is None:
        lh = ZERO
    if variant == "B":
        # B: the coarse fraction and everything else; the lower sum is a
        # double word, its quadrant bits taken out once
        s, e = b.two_sum(xh, lh)
        if ll is not None:
            e = b.add(e, ll)
        q3 = R.data(b.fma(s, V, MAGIC))
        nk3 = R.exact(b.sub(MAGIC, q3))
        s3 = R.exact(b.fma(nk3, U, s))
        nqs.append(nk3)
        th, tl = b.two_sum(s3, e)
    else:
        # A: the exact part plus the lower double word (TwoSum of the
        # highs, the lows added, Fast2Sum); the lower part is below the
        # bottom, so no cancellation it causes reaches past u^2 |t|
        s, e = b.two_sum(xh, lh)
        lo = xl if ll is None else b.add(xl, ll)
        e = b.add(e, lo)
        th, tl = R.fast(s, e)
    b.probes.update(th=th, tl=tl)

    b.phase = "red-scale"
    th = R.exact(b.mul(th, V))
    tl = R.exact(b.mul(tl, V))
    ph, pl = _words(fmt, _pi() / 2, 2)
    if R.plant == "pio2_low":
        pl = 0
        R.fired.add("pio2_low")
    PH = b.const("PIO2H", ph)
    PL = b.const("PIO2L", pl)
    rh = b.mul(th, PH)
    nre = b.fma(b.neg(th), PH, rh)                      # rh - th PH
    rl = b.fma(th, PL, b.fma(tl, PH, b.neg(nre)))
    rh, rl = R.fast(rh, rl)
    # the quadrant: n' = -(sum of the -k), as MAGIC + n'; n' is congruent to
    # n mod 4 and is not n (BELIEVED: the reductions modulo m = 4U take out
    # multiples of 4 that n' does not count)
    counts = nqs[:-1] if R.plant == "quadrant_dropped" else nqs
    if R.plant == "quadrant_dropped":
        R.fired.add("quadrant_dropped")
    nsum = counts[0]
    for v in counts[1:]:
        nsum = R.exact(b.add(nsum, v))
    q = R.exact(b.sub(MAGIC, nsum))                     # MAGIC + n'

    b.phase = "red-small"
    # the reduction is of |x|: M carries no sign. sin and tan are odd and
    # cos even, so the routine applies x's sign with the quadrant's, to
    # the double word before its one rounding (rounding is not symmetric
    # under rdn and rup)
    ax = b.iand(x, wi(fmt.sign_mask ^ R.full))
    small = b.cmplt(ax, b.const("PIO4D", _enc(fmt, _pi() / 4, RDN)))
    rh = b.sel(ax, rh, small)
    rl = b.sel(ZERO, rl, small)
    q = b.sel(MAGIC, q, small)
    b.probes.update(rh=rh, rl=rl, q=q, small=small)
    inrange = None
    if P.R is not None:
        b.phase = "classify"
        Rbits = _pow2(fmt, P.R - 1 if R.plant == "range_short" else P.R)
        if R.plant == "range_short":
            R.fired.add("range_short")
        inrange = b.icmplt(ax, b.const("RANGE", Rbits))
        b.probes.update(inrange=inrange)
    return types.SimpleNamespace(rh=rh, rl=rl, q=q, small=small,
                                 inrange=inrange)


def trig_reduction(b, x, P, *, plant=None):
    """The trigonometric reduction appended to the Build `b` for the
    argument ref `x` (straight-line ALU instructions, bank words only, no
    scratch slot; RNE, and RDN for the bucket's floor), under the plan P of
    plan_reduction(). -> types.SimpleNamespace(rh, rl, q, small, inrange).
    For every x with 2^Egate <= |x| < 2^R (P.Egate, P.R):
      * r = rh + rl with |r - (|x| - n pi/2)| <= 2^-(p+G+3) |r| and
        rh = RN(rh + rl), n the integer of q's class (below) that |x| 2/pi
        is nearest;
      * |r| <= pi/4 (1 + 2^-30) at fp64, fp128 and fp256, but only
        pi/4 (1 + 2^-11) at fp32 (G = 18). The third quadrant count rounds
        the high word of the exact sum alone, and what it does not see - that
        sum's rounding error (2^-p of U), the mid sum's low word lw and the
        pieces below the bottom - can carry |r| past pi/4: with U >= 1/2,
        2 |t| - 1 <= 2^(1-p) + 4 (|lw| + |lower|), COMPUTED from the static
        bounds in Build.meta["reduction_mid"]: 2^-11.66 at fp32, 2^-33.04 at
        fp64, 2^-64.0 at fp128 and 2^-62.0 at fp256 (fp128 and fp256 have no
        lw);
      * q = MAGIC + n' on MAGIC's integer grid (its ulp is 1), with n'
        congruent to n (mod 4): n mod 4 is q's encoding & 3. n' is the sum of
        the quadrant counts taken out (k_1, k_2 and k_3), NOT the full count
        n. BELIEVED, not shown, to be why n' - n is a multiple of 4 and not
        always 0: the reductions modulo m = 4 U (m = 4 U in _front) take out
        multiples of m that n' does not count, and the window leaves out the
        chunks before c_(g-1), which the study's 2.2 says contribute
        multiples of 4. MEASURED, fp64's 3,853 main-family lanes: n' is
        congruent to n on every lane, runs from -4 to 6 and equals n on 121
        (x = 4.0: n = 3, n' = -1; x = 8.0: n = 5, n' = 1). A caller uses
        n mod 4 and nothing more;
      * `small` is nonzero where |x| < RD(pi/4); there rh = |x|, rl = +0 and
        q = MAGIC;
      * `inrange` is None where R is None, else nonzero exactly where
        |x| < 2^R (one ICMPLT, in the phase "classify", which PHASE_ORDER
        has between "final" and "special"); the caller marks the lane where
        it is zero;
      * the reduction is of |x|: the caller applies x's sign.
    Below 2^Egate, at zero, infinities and NaNs, and past 2^R, the values mean
    nothing: the caller's paths take those lanes.
    Phases red-setup, red-window, red-products, red-coarse, red-mid,
    red-lower, red-scale and red-small (b.phase is restored at the end).
    Probes: rh, rl, q, small, sig, U, V, fI, xh, th, tl, and gm1, m, inv_m,
    M, P0, mid_h, inrange. Build.meta gains "exact" and "data" (the claims),
    "two_prod", "reduction" (the plan) and "reduction_mid" (the bounds
    above). A static proof that fails is a ValueError naming it. `plant`:
    one of REDUCTION_PLANTS; one that could not act is refused."""
    if plant is not None and plant not in REDUCTION_PLANTS:
        raise ValueError(f"unknown plant {plant!r}: "
                         f"{', '.join(REDUCTION_PLANTS)}")
    R = _Red(b, P, plant)
    entry = b.phase
    out = _tail(R, x, _front(R, x))
    b.phase = entry
    R.check_fired()
    return out


def _main_lane(fmt, P, x):
    """x is a finite normal argument with 2^Egate <= |x| < 2^R."""
    ef = (x >> fmt.man_w) & fmt.exp_mask
    if ef == 0 or ef == fmt.exp_mask:
        return False
    return P.Egate <= ef - fmt.bias <= P.Emax


def reduction_audit(b, x, *, tally=None):
    """[(index, opcode name, phase)]: every instruction the build `b` of
    trig_reduction() claims exact (Build.meta["exact"]) whose result is not
    the exact operation on its operands' exact values, on the lane x (the
    argument's bits); empty when every claim holds. Stricter than the
    model's, which skipped a lane with a non-finite operand and every opcode
    but ADD, SUB, MUL and FMA without a word: a claim on any other opcode is
    REPORTED (it cannot be audited), as is, on a main lane (a finite x with
    2^Egate <= |x| < 2^R), a claimed instruction with a non-finite operand
    or result. On a lane that is not main (zero, an infinity or NaN, below
    2^Egate, 2^R and above) the claims are not asserted, since the values mean
    nothing there; they are counted. `tally`, a dict, gains "claims" (examined,
    skipped ones included), "nonfinite" (reported on a main lane) and
    "skipped" (not asserted, the lane not being main)."""
    if b.meta.get("reduction") is None:
        raise ValueError("the build holds no trig_reduction()")
    return _audit_values(b, x, _values(b.fmt, b.body, b.words, x), tally)


def _audit_values(b, x, vals, tally):
    """reduction_audit() on the lane whose instruction values are `vals`
    (_values of the unpruned body), so that a test that has them runs the
    lane once."""
    fmt, P = b.fmt, b.meta["reduction"]
    get = _getter(vals, b.words, x)
    main = _main_lane(fmt, P, x)
    t = tally if tally is not None else {}
    for k in ("claims", "nonfinite", "skipped"):
        t.setdefault(k, 0)
    bad = []
    for ref in sorted(b.meta.get("exact", ())):
        i = ref[1]
        op, _r, srcs = b.body[i]
        t["claims"] += 1
        if op not in _AUDITED:
            bad.append((i, sf.OP_NAMES[op], b.phase_of[i]))
            continue
        if not main:
            t["skipped"] += 1
            continue
        try:
            a = [_dec(fmt, get(s)) for s in srcs]
            got = _dec(fmt, vals[i])
        except ValueError:
            t["nonfinite"] += 1
            bad.append((i, sf.OP_NAMES[op], b.phase_of[i]))
            continue
        if op == sf.OP_ADD:
            want = a[0] + a[1]
        elif op == sf.OP_SUB:
            want = a[0] - a[1]
        elif op == sf.OP_MUL:
            want = a[0] * a[1]
        else:
            want = a[0] * a[1] + a[2]
        if got != want:
            bad.append((i, sf.OP_NAMES[op], b.phase_of[i]))
    return bad


def build_reduction(fmt, rnd=RNE, *, G=None, R="default", plant=None):
    """The reduction alone, for tests: a Build whose result is r_h and whose
    flags are q (not a flag word: Build.run() reads them, nothing compiles
    it). `fmt` is one of the four, `rnd` the program's attribute (recorded and
    used by nothing here: the reduction is RNE, and RDN for the bucket's
    floor), `G` the guard (GUARD's by default), `R` as plan_reduction()'s,
    `plant` one of REDUCTION_PLANTS. The probes are trig_reduction()'s; the
    lane's other values are in the unpruned body; Build.meta is
    trig_reduction()'s, with fn "reduction", G and R.

    fp32 at its GUARD, G = 40 (parcel M2F1), builds the TRIPLE word's
    reduction instead of refusing: trig_reduction_tw() on plan_reduction_tw(),
    whose result is r0 and whose flags are q, with r1, r2 and small among the
    probes; plant may then also be one of TRIG_TW_PLANTS. fp32 at G = 18 stays
    the double word's, and every other call is as it was."""
    if fmt not in FORMATS:
        raise ValueError(f"{fmt!r} is not one of the four formats")
    if rnd not in sf.RND_NAMES:
        raise ValueError(f"rounding attribute {rnd!r} is not one of the five")
    G = GUARD[fmt.name] if G is None else G
    triple = fmt.name == "fp32" and G == GUARD["fp32"]
    if plant is not None and plant not in REDUCTION_PLANTS:
        if plant in TRIG_TW_PLANTS and not triple:
            raise ValueError(f"plant {plant!r} does not apply at {fmt.name} "
                             f"(G = {G}): it is a fault of the triple word's "
                             f"reduction, fp32 at G = {GUARD['fp32']}")
        if plant not in TRIG_TW_PLANTS:
            raise ValueError(f"unknown plant {plant!r}: "
                             f"{', '.join(REDUCTION_PLANTS)}")
    P = plan_reduction_tw(fmt, G, R=R) if triple else \
        plan_reduction(fmt, G, R=R)
    b = Build(fmt, rnd, f"reduction-{fmt.name}-{sf.RND_NAMES[rnd]}")
    b.meta.update(fn="reduction", G=G, R=P.R, reduction_plant=plant)
    if triple:
        out = trig_reduction_tw(b, ("in", "a"), P, plant=plant)
        return b.finish(out.r0, out.q)
    out = trig_reduction(b, ("in", "a"), P, plant=plant)
    return b.finish(out.rh, out.q)


# ---- fp32's triple-word reduction (parcel M2F1) -------------------------------
#
# At fp32, G = 40 the double word's tail cannot serve (its mid sum's low word is
# not exact: trig_reduction() refuses by name), and Logan's decision of
# 2026-10-27 is that fp32's sin, cos and tan are the TRIPLE word. This is the
# reduction they stand on, parcel M2X's model (docs/studies/m2/tw32.py,
# reduce_tw and its helpers) ported: nothing here imports it, and the port is
# held to it in the parcel's VALIDATION entry. It shares _front() with the
# double word, with the two switches reduction_front() documents (the half-ulp
# bound on a product's low word, the late products of positions 4 to 8), and
# replaces _tail():
#
#   red-mid           the mid pieces routed to an UPPER group (bits from 2^bmid
#                     up, bmid = -20: reduced modulo U as the double word's mid
#                     sum was), a LOWER group (2^bottom to 2^bmid, a pure
#                     fraction) and the LOWS (below the bottom, which may
#                     round); each group an exact double word by the greedy of
#                     the study's design A; the lower group's high word hands
#                     its multiple of 2^bmid to the upper part as an exact
#                     carry, so no cancellation is left between the two; the
#                     third quadrant count is taken from the rounded exact
#                     upper part
#   red-products-low  the products of positions 4 to 8, built when the groups
#                     want their pieces (the front's late_from)
#   red-lower         the lows, a double word that may round
#   red-triple        the six words (lows, lower group, upper part) turned into
#                     the triple word t: VecSum twice, then renormalised
#   red-scale         t V exact, r = t pi/2 in three words (pi/2 in three)
#   red-small         |x| < RD(pi/4) takes r = |x|, quadrant 0
#
# The interface, which parcel M2F2 is briefed against (a change to it is the
# lead's to approve): plan_reduction_tw, trig_reduction_tw and TRIG_TW_PLANTS
# below, build_reduction(FP32) and check_reduction_tw_constants.

_TW_B = 16                 # the chunk width: the widest whose coarse sum is exact
_TW_BMID = -20             # the boundary between the upper and the lower group
_TW_LATE_FROM = 4          # the first position whose product is built late
_TW_OVER_MAX = Fraction(1, 2 ** 10)    # the cushion this tail will carry

# Faults of the triple word's tail, for the tests: trig_reduction_tw(...,
# plant=name) and build_reduction(FP32, plant=name). The REDUCTION_PLANTS apply
# to it too, where their fault is reached: chunk, window, bucket_nearest,
# quadrant_dropped, pio2_low (the third word), claims_lost, fast_as_two_sum,
# exact_add (the lower group's first TwoSum, carry_dropped being the upper's)
# and lw_understated (the recorded bounds of the lower terms, 2^(bmid-1) and
# the lower group's low word, 8 bits too small: the cushion falls below a
# measured overshoot); mid_inexact (design B), range_short (fp32 has no
# range) and split_unproved (no configuration the proofs refuse) cannot act
# and are refused by name.
TRIG_TW_PLANTS = {
    "carry_dropped": "the upper group's first TwoSum a plain add, its error "
                     "(a carry into the low word) dropped, still claimed "
                     "exact: the study's carry-dropped, exact_add's analogue; "
                     "only the arguments at the binade edges of the products "
                     "see it",
    "r2_dropped": "r's third word left out of r = t pi/2: r1 = w, r2 = +0",
}


def plan_reduction_tw(fmt=FP32, G=None, *, R="default"):
    """The triple word's plan: plan_reduction(fmt, G, b=16) for fp32 at G =
    GUARD["fp32"] = 40 (the model's tw_plan(): b 16, L 9, Z 3, K 18 words,
    bottom -56, budget -97, Egate -14, Emax 127, and the same rows; b = 16 is
    the widest chunk whose coarse sum is exact, b = 17 refuses by name), with
    the boundary between the two exact groups: bmid = -20, and the groups'
    spans in bits, span_upper = (b - 3) - bmid and span_lower = bmid -
    bottom, each of which must fit a double word with room (the greedy proves
    its sums piece by piece): the static proof "groups fit a double word", a
    ValueError by name. `R` as plan_reduction()'s; the whole range only (R
    None), the triple word's reduction having no range compare. G other than
    40, and fp32 only, are refused by name: G = 41 to 44 fail at the lower
    group's proof (MEASURED by parcel M2X, tw32_guard.out.txt)."""
    if fmt.name != "fp32":
        raise ValueError(f"{fmt.name}: the triple word's reduction is fp32's "
                         f"(the other formats' is the double word's)")
    G = GUARD[fmt.name] if G is None else G
    if G != GUARD[fmt.name]:
        raise ValueError(f"G = {G}: the triple word's reduction is built at "
                         f"G = {GUARD[fmt.name]} (GUARD): 41 to 44 fail at "
                         f"the lower group's proof, and G = 18 is the double "
                         f"word's")
    P = plan_reduction(fmt, G, R=R, b=_TW_B)
    if P.R is not None:
        raise ValueError(f"R = {P.R}: the triple word's reduction is of the "
                         f"whole range (R = None)")
    p = fmt.prec
    P.bmid = _TW_BMID
    P.span_upper = (P.b - 3) - P.bmid
    P.span_lower = P.bmid - P.bottom
    if not (P.span_upper <= 2 * p - 4 and P.span_lower <= 2 * p - 4):
        raise ValueError(
            f"static proof 'groups fit a double word' fails: upper "
            f"{P.span_upper} bits, lower {P.span_lower} bits, double word "
            f"{2 * p}")
    return P


def _tw_upper(q, bits=96):
    """q (a Fraction) rounded UP to a dyadic rational of `bits` fractional
    bits: an upper bound that keeps the plan's exact rational arithmetic
    small."""
    return Fraction(-((-q.numerator * 2 ** bits) // q.denominator), 2 ** bits)


def _tw_overshoot(p, lower_mag, e_mag, lwl_mag, low_mags):
    """The greatest 2|t| - 1 the triple word's reduction can leave, an exact
    rational (rounded up to 96 bits) from the static magnitudes its tail keeps.
    The last quadrant step centres xh0, the exact upper part's high word, so
    |xh| <= U/2 whatever the lower words are. What it does not see: xl, the
    rounding of that sum (|xl| <= ulp(xh0)/2 <= 2^-24 |xh0|, |xh0| <= U + |e|),
    and the lower terms (h_l - carry <= 2^lower_mag, lower_mag = bmid - 1:
    the carry took the multiples of 2^bmid up into the decision; the lower
    group's low word; the lows). With t = f V, V = 2^sigma <= 2 (sigma <= 1)
    and U V = 1:
        2|t| - 1 = 2 V (|f| - U/2) <= 2 V |xl| + 2 V |L|
                 <= 2^(1-p) (1 + |e|/U) + 4 |L|
    (|e| <= 2^e_mag, U >= 1/2), and 2^-60 for the rounding of r = t pi/2 and
    of t's triple word (2^-69.5 relative, MEASURED by parcel M2X). M2G1's
    double word is 2^(1-p) + 4 |L| (_trig_slack): this one adds the |e| term
    and the 2^-60, which is why it is a formula of its own."""
    lowsum = Fraction(2) ** math.ceil(lower_mag)
    if lwl_mag is not None:
        lowsum += Fraction(2) ** math.ceil(lwl_mag)
    for m in low_mags:
        lowsum += Fraction(2) ** math.ceil(m)
    return _tw_upper(Fraction(2) ** (1 - p)
                     * (1 + Fraction(2) ** math.ceil(e_mag + 1))
                     + 4 * lowsum + Fraction(1, 2 ** 60))


def _trig_slack_tw(b):
    """The greatest 2|t| - 1 the build's triple word can leave, as an exact
    rational, RECOMPUTED from the static magnitudes the build kept
    (Build.meta["reduction_tw"]: e, lower, lwl, lows) by _tw_overshoot():
    pi/4 (1 + it) is the rho the polynomials are planned at, 2^-18.91 at fp32
    (the model's COMPUTED figure)."""
    m = b.meta["reduction_tw"]
    return _tw_overshoot(b.fmt.prec, m["lower"], m["e"], m["lwl"], m["lows"])


def _check_trig_cushion_tw(b, rho):
    """A static proof, by name, the triple word's own (M2G1's
    _check_trig_cushion is a different formula, 2^(1-p) + 4 (|lw| + |lower|)):
    the computed overshoot of |r| past pi/4 (_trig_slack_tw) is within the
    cushion rho = pi/4 (1 + c) the polynomials are planned at, c = rho/(pi/4) -
    1, rho an exact rational. A ValueError that names it where it is not. The
    build's own rho (Build.meta["rho"]) passes with no room to spare."""
    slack = _trig_slack_tw(b)
    cushion = Fraction(rho) / (_pi() / 4) - 1
    if not slack <= cushion:
        raise ValueError(
            f"the triple word's computed cushion past pi/4, "
            f"2^{math.log2(slack):.2f} at {b.fmt.name} (G = {b.meta['G']}), "
            f"is past the polynomials' rho = pi/4 (1 + 2^"
            f"{math.log2(cushion) if cushion > 0 else -math.inf:.2f}): the "
            f"plan's truncation bound does not hold for every |r| the "
            f"reduction can leave")


def _tw_proof(R, ok, name, detail=""):
    """A static proof of the triple word's tail, by name: a ValueError where it
    fails (the model's AssertionError), recorded in Build.meta["proofs"] where
    it held."""
    if not ok:
        raise ValueError(f"static proof '{name}' fails: {detail}")
    R.b.meta.setdefault("proofs", []).append(name)


def _tw_sum_exact(R, pieces, label, plain=None):
    """The exact sum of ReductionValues as a double word (h, lw|None), by the
    study's design A greedy: largest first; a piece goes into the low word
    where that sum is provably exact (the static magnitudes and grids), else
    into the high word where that is, else by TwoSum, its error word then
    added to the low word. A plain add is built only where its proof holds, a
    proof that fails is a ValueError by name. `plain` names a plant that makes
    the first TwoSum a plain add, still claimed exact (carry_dropped for the
    upper group, exact_add for the lower)."""
    b, p = R.b, R.p
    pieces = sorted([v for v in pieces if v is not None], key=lambda v: -v.mag)
    if not pieces:
        return None, None
    h, lw = pieces[0], None
    planted = plain is None or R.plant != plain
    for v in pieces[1:]:
        if lw is not None:
            s = R.add_exact(lw, v)
            if s is not None:
                lw = s
                continue
        s = R.add_exact(h, v)
        if s is not None:
            h = s
            continue
        g = min(h.grid, v.grid)
        mag = _lg(2 ** h.mag + 2 ** v.mag)
        if not planted:
            planted = True               # the plant: a plain add, error dropped
            R.fired.add(plain)
            h = ReductionValue(R.exact(b.add(h.ref, v.ref)), mag, g)
            continue
        ss, ee = b.two_sum(h.ref, v.ref)
        h = ReductionValue(ss, mag, g)
        ev = ReductionValue(ee, mag - p, g)
        if lw is None:
            lw = ev
        else:
            lw2 = R.add_exact(lw, ev)
            _tw_proof(R, lw2 is not None,
                      f"{label}: low word + TwoSum error exact",
                      f"lw (mag {lw.mag:.2f}, grid {lw.grid}) + e (mag "
                      f"{ev.mag:.2f}, grid {ev.grid}) is not provably one "
                      f"word")
            lw = lw2
    return h, lw


def _tw_fast(R, a, c):
    """Fast2Sum (Build.fast_two_sum: three instructions) with its ordering
    claim recorded for the audit: z = s - a and e = c - z are exact where |a|
    >= |c| (or a = 0), so both are listed in Build.meta["exact"] and
    reduction_audit() checks them lane by lane, which the double word's
    R.fast() does not. fast_as_two_sum builds a TwoSum (six, no claim)."""
    b = R.b
    if R.plant == "fast_as_two_sum":
        R.fired.add(R.plant)
        return b.two_sum(a, c)
    s, e = b.fast_two_sum(a, c)
    R.exact(b.sub(s, a))             # z: the same instruction fast_two_sum made
    R.exact(e)
    return s, e


def _tw_to_triple(R, terms):
    """The exact sum of the float `terms` (smallest first, by their static
    magnitudes) as a triple word (t0, t1, t2): VecSum from the bottom (every
    TwoSum exact), VecSum again over the errors, the second pass's errors
    added (plain: their rounding is below 2^-72 of t), then renormalised:
    Fast2Sum(s, u) with its claim audited, TwoSum for the rest."""
    b = R.b
    s = terms[0]
    errs = []
    for a in terms[1:]:
        s, e = b.two_sum(a, s)
        errs.append(e)
    u = errs[0]
    qs = []
    for e in errs[1:]:
        u, q = b.two_sum(e, u)
        qs.append(q)
    lv2 = qs[0]
    for q in qs[1:]:
        lv2 = b.add(lv2, q)
    t0, w = _tw_fast(R, s, u)
    t1, t2 = b.two_sum(w, lv2)
    return t0, t1, t2


def _tw_two_prod(R, a, na, c):
    """(p, ne): p = a c rounded, ne = p - a c = -(the exact error), by one MUL
    and one FMA; `na` is -a (counted in Build.meta["two_prod"])."""
    R.two_prod()
    pr = R.b.mul(a, c)
    return pr, R.b.fma(na, c, pr)


def _tail_tw(R, x, fr):
    b, P, fmt = R.b, R.P, R.fmt
    p, L = R.p, P.L
    BM, BT = P.bmid, P.bottom
    wi, ZERO, MAGIC = R.wi, R.ZERO, R.magic
    U, V = fr.U, fr.V
    nqs, fI = fr.nqs, fr.fI
    need = P.budget - 3
    b.meta.setdefault("proofs", [])

    # the front's proofs again, by name, in the model's order: the coarse sum
    # and f_I = V_I - k U (|f_I| <= U/2 <= 2^(b-3), on the coarse sum's grid)
    mag, grid = fr.coarse[0].mag, fr.coarse[0].grid
    for c in fr.coarse[1:]:
        mag, grid = _lg(2 ** mag + 2 ** c.mag), min(grid, c.grid)
        _tw_proof(R, mag - grid < p, "coarse sum exact (P0, rho0, P1 mod m)",
                  f"mag {mag:.2f}, grid {grid}")
    fI_sv = ReductionValue(fI, P.b - 3.0, grid)
    _tw_proof(R, fI_sv.mag - fI_sv.grid < p, "f_I = V_I - k U exact",
              f"|f_I| <= 2^{fI_sv.mag} on grid 2^{fI_sv.grid}")

    # ---- the mid pieces, routed to the groups ------------------------------
    b.phase = "red-mid"
    magic_role = {BM: "MQ_MID", BT: "MQ"}

    def split(v, B):
        """v cut at 2^B by a magic number: hi (a multiple of 2^B), lo (|lo| <=
        2^(B-1)); both exact."""
        ok = v.mag < p - 2 + B
        if not ok and R.plant == "split_unproved":
            R.fired.add("split_unproved")
            ok = True
        _tw_proof(R, ok, f"split at 2^{B}: magic in range",
                  f"|v| < 2^{v.mag:.2f} against 2^{p - 2 + B}")
        MQ = b.const(magic_role[B], _enc_exact(
            fmt, Fraction(3, 2) * Fraction(2) ** (p - 1 + B)))
        hi = R.exact(b.sub(R.data(b.add(v.ref, MQ)), MQ))
        lo = R.exact(b.sub(v.ref, hi))
        return (ReductionValue(hi, _lg(2 ** v.mag + 2 ** (B - 1)), B),
                ReductionValue(lo, B - 1.0, v.grid))

    upper, lower, lows = [], [], []

    def route(v):
        if v is None:
            return
        if v.grid >= BM:
            upper.append(v)
            return
        if v.mag <= BM - 1:
            rest = v
        else:
            hi, rest = split(v, BM)
            upper.append(hi)
        if rest.grid >= BT:
            lower.append(rest)
        elif rest.mag < BT:
            lows.append(rest)
        else:
            hi, lo = split(rest, BT)
            lower.append(hi)
            lows.append(lo)

    def route_position(j, phase):
        pr = fr.product(j, phase)
        if pr is None:
            return
        Pj, rhoj = pr
        if Pj.mag >= -1:                                # may carry quadrant bits
            Pj = R.mod_m(fr, Pj)
            Pj.mag = min(Pj.mag, pr[0].mag)
        route(Pj)
        route(rhoj)

    late = R.late_from if R.late_from is not None else _TW_LATE_FROM
    route(fr.prods[1][1] if fr.prods[1] is not None else None)
    for j in range(2, min(late, L)):
        route_position(j, "red-products")

    # ---- the upper group: an exact double word, modulo U, with f_I ---------
    hu, lwu = _tw_sum_exact(R, upper, "upper group", plain="carry_dropped")
    _tw_proof(R, hu is not None, "upper group not empty")
    q2 = R.data(b.fma(hu.ref, V, MAGIC))
    nk2 = R.exact(b.sub(MAGIC, q2))
    h2 = ReductionValue(R.exact(b.fma(nk2, U, hu.ref)),
                        min(hu.mag, P.b - 3.0 + 1e-9), hu.grid)
    nqs.append(nk2)
    s, e = b.two_sum(fI, h2.ref)
    s_sv = ReductionValue(s, _lg(2 ** fI_sv.mag + 2 ** h2.mag),
                          min(fI_sv.grid, h2.grid))
    e_sv = ReductionValue(e, s_sv.mag - p, s_sv.grid)
    if lwu is not None:
        e_sv = R.add_exact(e_sv, lwu)
        _tw_proof(R, e_sv is not None,
                  "e + low word of the upper group exact")

    # ---- the low positions' products, then the lower group -----------------
    for j in range(late, L):
        route_position(j, "red-products-low")
    pieces = {"upper": len(upper), "lower": len(lower), "lows": len(lows)}
    b.phase = "red-mid"
    hl, lwl = _tw_sum_exact(R, lower, "lower group", plain="exact_add")
    _tw_proof(R, hl is not None, "lower group not empty")
    _tw_proof(R, hl.mag < p - 2 + BM, "carry: magic in range",
              f"|h_l| < 2^{hl.mag:.2f} against 2^{p - 2 + BM}")
    MQb = b.const("MQ_MID", _enc_exact(
        fmt, Fraction(3, 2) * Fraction(2) ** (p - 1 + BM)))
    c = R.exact(b.sub(R.data(b.add(hl.ref, MQb)), MQb))
    hl2 = R.exact(b.sub(hl.ref, c))
    c_sv = ReductionValue(c, _lg(2 ** hl.mag + 2 ** (BM - 1)), BM)
    e_sv = R.add_exact(e_sv, c_sv)
    _tw_proof(R, e_sv is not None, "e + carry exact")
    b.probes.update(carry=c)

    # ---- the exact upper part (f_I + h2 + low word + carry) as a double word,
    # ---- then the quadrant once more, on its high word ---------------------
    xh0, xl = b.two_sum(s, e_sv.ref)
    q3 = R.data(b.fma(xh0, V, MAGIC))
    nk3 = R.exact(b.sub(MAGIC, q3))
    xh = R.exact(b.fma(nk3, U, xh0))                    # |xh| <= U/2
    nqs.append(nk3)
    b.probes.update(xh=xh, xl=xl, hl=hl2, hu=hu.ref, h2=h2.ref, s=s,
                    e=e_sv.ref)

    # ---- the lows: a double word that may round (below the bottom) ---------
    b.phase = "red-lower"
    lows.sort(key=lambda v: -v.mag)
    acc_need = need + p                     # below this a plain add is fine
    lh = ll = None
    for v in lows:
        if lh is None:
            lh = v.ref
            continue
        if v.mag > acc_need:
            lh, er = b.two_sum(lh, v.ref)
            ll = er if ll is None else b.add(ll, er)
        else:
            ll = v.ref if ll is None else b.add(ll, v.ref)

    # ---- the overshoot of |r| past pi/4, from the pieces' static magnitudes
    shave = 8 if R.plant == "lw_understated" else 0     # the plant
    if shave:
        R.fired.add(R.plant)
    b.meta["reduction_tw"] = rt = {
        "bmid": BM, "bottom": BT, "pieces": pieces, "e": e_sv.mag,
        "carry_magic": MQb, "lower": BM - 1 - shave,
        "lwl": None if lwl is None else lwl.mag - shave,
        "lows": [v.mag for v in lows]}
    over = _trig_slack_tw(b)
    _tw_proof(R, over < _TW_OVER_MAX, "overshoot of |r| past pi/4 is small",
              f"over = {float(over):.3e}")
    rt["over"] = b.meta["overshoot"] = over
    rt["rho"] = b.meta["rho"] = _tw_upper(_pi() / 4 * (1 + over))

    # ---- the triple word t -------------------------------------------------
    b.phase = "red-triple"
    terms = [t for t in (ll, lh, lwl.ref if lwl is not None else None, hl2,
                         xl, xh) if t is not None]
    t0, t1, t2 = _tw_to_triple(R, terms)
    b.probes.update(t0=t0, t1=t1, t2=t2)

    # ---- scale by V, then r = t pi/2 in three words ------------------------
    b.phase = "red-scale"
    T0 = R.exact(b.mul(t0, V))
    T1 = R.exact(b.mul(t1, V))
    T2 = R.exact(b.mul(t2, V))
    pw = _words(fmt, _pi() / 2, 3)
    if R.plant == "pio2_low":
        pw[2] = 0                           # pi/2's last word dropped
        R.fired.add("pio2_low")
    PI0 = b.const("PIO2_0", pw[0])
    PI1 = b.const("PIO2_1", pw[1])
    PI2 = b.const("PIO2_2", pw[2])
    nT0 = b.neg(T0)
    nT1 = b.neg(T1)
    a, nea = _tw_two_prod(R, T0, nT0, PI0)              # T0 pi0
    bb, neb = _tw_two_prod(R, T0, nT0, PI1)             # T0 pi1
    cc, nec = _tw_two_prod(R, T1, nT1, PI0)             # T1 pi0
    u1, e1 = b.two_sum(bb, cc)
    u2, e2 = b.two_diff(u1, nea)                        # + the error of T0 pi0
    lv = b.add(e1, e2)
    lv = b.sub(lv, neb)
    lv = b.sub(lv, nec)
    lv = b.fma(T0, PI2, lv)
    lv = b.fma(T1, PI1, lv)
    lv = b.fma(T2, PI0, lv)
    dropped = R.plant == "r2_dropped"
    if dropped:
        R.fired.add(R.plant)
        lv = ZERO                                       # r's third word left out
    r0, w = _tw_fast(R, a, u2)
    r1, r2 = b.two_sum(w, lv)
    if dropped:
        r1, r2 = w, ZERO
    # the quadrant: n' = -(sum of the -k), as MAGIC + n'
    counts = nqs[:-1] if R.plant == "quadrant_dropped" else nqs
    if R.plant == "quadrant_dropped":
        R.fired.add("quadrant_dropped")
    nsum = counts[0]
    for v in counts[1:]:
        nsum = R.exact(b.add(nsum, v))
    q = R.exact(b.sub(MAGIC, nsum))                     # MAGIC + n'

    # ---- |x| < RD(pi/4): r = |x|, quadrant 0 -------------------------------
    b.phase = "red-small"
    # |x| = IAND(x, ABSM): the instruction a classification forming |x| the
    # same way would SHARE (Build.ins hash-conses), holding it live across the
    # polynomials. The model's classification forms it otherwise,
    # ixor(x, iand(x, SIGN)), and so must the routine on this reduction.
    ax = b.iand(x, wi(fmt.sign_mask ^ R.full))
    small = b.cmplt(ax, b.const("PIO4D", _enc(fmt, _pi() / 4, RDN)))
    r0 = b.sel(ax, r0, small)
    r1 = b.sel(ZERO, r1, small)
    r2 = b.sel(ZERO, r2, small)
    q = b.sel(MAGIC, q, small)
    b.probes.update(r0=r0, r1=r1, r2=r2, q=q, small=small, ax=ax)
    return types.SimpleNamespace(r0=r0, r1=r1, r2=r2, q=q, small=small,
                                 inrange=None, ax=ax)


def trig_reduction_tw(b, x, P, *, plant=None):
    """The triple-word trigonometric reduction appended to the Build `b` for
    the argument ref `x` (straight-line ALU instructions, bank words only, no
    scratch slot; RNE, and RDN for the bucket's floor), under the plan P of
    plan_reduction_tw(): fp32 at G = 40 (parcel M2F1; parcel M2X's tw32.py
    reduce_tw, ported). -> types.SimpleNamespace(r0, r1, r2, q, small,
    inrange, ax). For every x with 2^Egate <= |x| < 2^128 (P.Egate, the whole
    range):
      * r = r0 + r1 + r2 with |r - (|x| - n pi/2)| <= 2^-(p+G+3) |r| by the
        plan (the budget), MEASURED at most 2^-5.51 of 2^-(p+G) = 2^-69.5 of
        |r| by parcel M2X over its 14,021 arguments (tw32_reduce.out.txt),
        and n the integer of q's class (below) that |x| 2/pi is nearest;
      * r0 is the leading word and r1 + r2 the rest: r0 = RN(a + u2) of the
        scale step's Fast2Sum, r1 + r2 = w + lv exactly (TwoSum). MEASURED on
        the model's 14,021 arguments (13,801 not `small`), not proved: |r1| <=
        ulp(r0)/2 (largest 0.49997) and |r2| <= ulp(r1)/2 (largest 0.49987),
        r0 = RN(r0 + r1 + r2), |r1|/|r0| <= 2^-24.02; r1 = r2 = +0 on 4;
      * |r| <= rho = pi/4 (1 + over), over = Build.meta["overshoot"] the
        COMPUTED bound 2^-18.91 (2.029e-06) from the pieces' static
        magnitudes (_tw_overshoot), rho = Build.meta["rho"] that bound as an
        exact rational (rounded up to 96 fractional bits; 2^-18.91 is not a
        power of two, so trig_rho()'s argument cannot carry it), MEASURED at
        most 1.878e-06 (2^-19.02) at 0x4bb9109b on parcel M2X's 14,021
        arguments. The study's 2^-30 does not hold at fp32 (0x3f490fdb, the
        float just above pi/4, takes n = 0 and leaves |r| 2^-25.10 over;
        165 of the 14,021 are past it, READ from the model's run); M2G1's
        double word at G = 18 has 2^-11.66. _check_trig_cushion_tw proves by
        name that a rho covers _trig_slack_tw;
      * q = MAGIC + n' on MAGIC's integer grid, n' congruent to n (mod 4): n
        mod 4 is q's encoding & 3, as trig_reduction()'s;
      * `small` is nonzero where |x| < RD(pi/4); there r0 = |x|, r1 = r2 = +0
        and q = MAGIC;
      * `inrange` is None (the whole range); the reduction is of |x|: the
        caller applies x's sign.
    ax, the value red-small leaves, is IAND(x, ABSM) = |x| (ABSM the word with
    every bit but the sign): Build.ins HASH-CONSES, so a classification that
    forms |x| as iand(x, ABSM) SHARES this instruction and holds |x| live from
    the reduction to the end, one value more than the model's (24, not 23:
    MEASURED on the model with that one line changed, 938, 934 and 992
    instructions); parcel M2X's classification forms it as ixor(x, iand(x,
    SIGN)), and so must fp32's routines.
    Phases red-setup, red-window, red-products (positions 0 to 3),
    red-coarse, red-mid, red-products-low (positions 4 to 8), red-lower,
    red-triple, red-scale and red-small, in that order of PHASE_ORDER (b.phase
    is restored at the end). Probes: r0, r1, r2, q, small, ax, sig, U, V, fI,
    xh, xl, t0, t1, t2, carry, and gm1, m, inv_m, M, P0, hl, hu, h2, s, e.
    Build.meta gains "exact" and "data" (the claims: 64 instructions claimed
    exact, which reduction_audit() checks), "two_prod", "reduction" (the
    plan), "proofs" (the names of the static proofs that held, in order: 13),
    "reduction_tw" (bmid, bottom, the pieces by group and the magnitudes the
    cushion is recomputed from), "overshoot" (over, an exact rational) and
    "rho" (pi/4 (1 + over) rounded up to 96 bits, an exact rational, for
    plan_trig()). A static proof that fails is a ValueError naming it.
    `plant`: one of TRIG_TW_PLANTS or REDUCTION_PLANTS; one that could not act
    is refused by name. The front is _front() with its switches rho_half and
    late_from = 4."""
    if plant is not None and plant not in REDUCTION_PLANTS \
            and plant not in TRIG_TW_PLANTS:
        raise ValueError(f"unknown plant {plant!r}: "
                         f"{', '.join(list(REDUCTION_PLANTS) + list(TRIG_TW_PLANTS))}")
    if b.fmt.name != "fp32" or getattr(P, "bmid", None) is None:
        raise ValueError("the triple word's reduction is fp32's, planned by "
                         "plan_reduction_tw()")
    R = _Red(b, P, plant, rho_half=True, late_from=_TW_LATE_FROM)
    entry = b.phase
    out = _tail_tw(R, x, _front(R, x))
    b.phase = entry
    R.check_fired()
    return out


# ---- sin, cos and tan (parcel M2G2a) ------------------------------------------
#
# One fragment of nine parts, all run on every lane, whichever the function
# (the study's 2.1: parts 1 to 4 are instruction for instruction the same for
# the three, so cftc's inliner, which hash-conses a routine's instructions
# across the instances of a step, computes them once):
#
#   reduce    trig_reduction(): |x| = n pi/2 + r, r = r_h + r_l,
#             |r| <= rho = pi/4 (1 + 2^-30), q = MAGIC + n' with n' congruent
#             to n (mod 4): only q & 3 is used
#   z         z = r_h^2 as an exact double word (TwoProd)
#   S, C      S(z) = sin(r)/r = sum (-1)^k z^k/(2k+1)! and C(z) = cos(r) =
#             sum (-1)^k z^k/(2k)!, Taylor: a single-word Horner tail in z_h
#             from degree D down to K, then K double-word steps (the
#             coefficients' low words where they have one)
#   sincos    sin(r_h) = r_h S and cos(r_h) = C as double words, r_l's share
#             by the derivative: + cos(r_h) r_l and - sin(r_h) r_l
#   select    by q & 3 and the sign (s = sin(r), c = cos(r)): sin(|x|) is s,
#             c, -s, -c for n = 0..3, cos is c, -s, -c, s, tan is s/c or
#             -c/s, by a double-word quotient of its own; x's sign joins for
#             sin and tan. The sign goes onto the double word V before its one
#             rounding, since rdn and rup are not symmetric (the study's 3.6,
#             item 1)
#   final     R = rnd(V_h + V_l); the in-lane test with Bv = 2^-(p+G) |V_h|;
#             for sin and cos the clamp, a MAX and a MIN on each end and on
#             the guess (|sin x|, |cos x| < 1: Hermite-Lindemann)
#   classify  NaN, signalling, infinity, zero, the tiny gate, EMITTED LATE
#             (x is live to the end for the specials, so deriving the
#             conditions there keeps them out of the reduction's and the
#             polynomials' live ranges)
#   special   the range's mark (fp128, fp256), the tiny paths (one FMA under
#             the attribute; cos a constant word), +-0, +-inf, NaN: a SELECT
#             chain of constant words, lowest priority first
#
# trig_after() is everything from `select` on, written once and taking sin(r)
# and cos(r) as lists of words (two, or three whose low words round through
# round-to-odd as M1's fp32 finals do), so that fp32's triple word (parcel M2F2)
# calls it, and plan_trig() for its own rho, rather than copying them. The
# polynomials' construction is the double word's (_build_trig) at fp64, fp128
# and fp256 and the triple word's (_build_trig_tw) at fp32.

TRIG_PLANTS = {
    "quadrant_sign": "cos's sign taken from n's low bit alone (the study's "
                     "plant quadrant-sign): cos(3) has the wrong sign",
    "clamp_tight": "the clamp's ends one ulp inside rnd(+-1 -+ tiny)",
    "bound_loose": "the in-lane bound 2^-40 smaller: Bv = 2^-(p+G+40) |V_h|",
    "mark_silenced": "the mark never in the flag word",
    "coef": "S's z^1 coefficient without its low word",
    "newton_short": "tan's reciprocal one Newton step short",
    "tiny_gate_off": "no tiny path: every lane the main path's",
    "rl_dropped": "r_l's share (the derivative terms) left out",
    "zl_dropped": "z_l's share in the head left out",
    "clamp_off": "no clamp: not a fault, the |T| < 1 rule switched off",
    "sign_after_rounding": "x's sign applied to R, the rounded guess, and not "
                           "to V before its rounding (sin, tan): wrong under "
                           "rdn and rup",
    "range_unmarked": "past the stated range (fp128, fp256) the lane not "
                      "marked",
    "cos_zero_operand": "cos(+-0) answers the operand, as sin's and tan's "
                        "rows do, not 1",
    "inf_flag_dropped": "the infinities' invalid flag left out of the flag "
                        "word",
}

# Faults of fp32's triple-word routines beside the polynomials, for the tests:
# build(fn, FP32, rnd, plant=name). Each is a fault only a triple word has (a
# third word, a four-stage quotient); at the other formats they are refused by
# name ("does not apply"), as the faults of TRIG_TW_PLANTS (the triple word's
# reduction, parcel M2F1) are.
TRIG_TW_ROUTINE_PLANTS = {
    "c2_dropped": "S's z^1 coefficient without its THIRD word: a triple-word "
                  "step's coefficient has one, a double word's has none",
    "y2_dropped": "the head's running sum without its third word y2: the "
                  "term y2 z0 left out of every triple-word step",
    "quotient_fma": "tan's first remainder N0 - q0 D0 taken as one FMA, "
                    "rounded, and not as the two exact floats (N0 - m) and "
                    "(m - q0 D0): the model's first version, which lost 2^-48 "
                    "there",
    "bound_wide": "the in-lane bound 2^22 WIDER: Bv = 2^-(p+G-22) |V0|, "
                  "the double word's G = 18 at fp32, so that the lanes next "
                  "to the theory's centres of G = 18 mark (they are 2^22 "
                  "times the bound away at G = 40, and none may)",
}
_TW_PLANTS = {**TRIG_TW_PLANTS, **TRIG_TW_ROUTINE_PLANTS}

# The most values a trig fragment may keep live at once, by function and
# format: the most it keeps under any of the five attributes, SCHEDULED
# (Logan's answer 9 of 2026-10-14: a cap per function and format). MEASURED by
# parcel M2G2a; test_mathlib_trig.py pins each fragment's count and holds each
# entry to the maximum. The study's fragments keep 26, 17 and 16 live at fp64,
# fp128 and fp256 in the design's own order (costs.fp64, fp128,
# fp256.out.txt), past the six's 13, so the six's view LIVE_CAP is not the cap
# of these; and schedule_order takes that order for them, its other two
# keeping more live (30, 21, 17 and 31, 30, 30). fp32's triple word (parcel
# M2F2) keeps 23, in the design's order and scheduled, in all 15 fragments
# (parcel M2X's tw32_live.out.txt:17), and the cap of 23 has no slack: Logan's
# decision of 2026-10-27 (docs/ROADMAP.md, "Logan's answer on fp32") leaves
# 32 - 23 = 9 of seq.py's registers for a program's own values across a call.
# The table is routines.LIVE_CAP's three rows since M2's build, item 5
# (parcel M2C): routines.py names sin, cos and tan among its eleven routines,
# one statement per routine, and this is a VIEW of those rows - the same
# dicts, under the name this module's tests have always read - so a cap is
# stated once and the two cannot part.
TRIG_LIVE_CAP = {name: routines.LIVE_CAP[name] for name in TRIG_NAMES}


def _sin_coefficient(k):
    """The coefficient of z^k in S(z) = sin(r)/r, z = r^2: (-1)^k/(2k+1)!,
    exact."""
    return Fraction((-1) ** k, math.factorial(2 * k + 1))


def _cos_coefficient(k):
    """The coefficient of z^k in C(z) = cos(r), z = r^2: (-1)^k/(2k)!, exact."""
    return Fraction((-1) ** k, math.factorial(2 * k))


def trig_rho(cushion_bits=30):
    """pi/4 (1 + 2^-cushion_bits) as the exact rational it is: the bound on
    |r| the double word's polynomials are planned at (the study's 2.4; the
    reduction's own cushion is proved within it at every build,
    _check_trig_cushion). fp32's triple word is planned at its own."""
    return _pi() / 4 * (1 + Fraction(1, 2 ** cushion_bits))


def plan_trig(fmt: FpFormat, G, rho):
    """((KS, DS), (KC, DC)): the plan of S and of C for |r| <= rho (an exact
    rational) at `fmt` with guard G. The head covers every k whose term
    |c_k| rho^(2k) exceeds 2^-(G+3), where a single word's rounding would
    reach the bound: K double-word steps; the tail is single-word Horner steps
    from degree D down to K, D the first degree whose truncation
    |c_(D+1)| rho^(2D+2) is under 2^-(p+G+3). Exact rational arithmetic, so
    the plan is the same on every platform: K = 8 for S and for C at G = 44
    and 46, D = 12, 18 and 28 for S and 13, 19 and 29 for C at fp64, fp128 and
    fp256 (the study's 2.4). The one function fp32's builder (parcel M2F2) calls
    with its own rho, through plan_trig_tw()."""
    p = fmt.prec
    rho = Fraction(rho)
    z = rho * rho
    out = []
    for coef in (_sin_coefficient, _cos_coefficient):
        K = 0
        while abs(coef(K)) * z ** K > Fraction(1, 2 ** (G + 3)):
            K += 1
        D = K
        while abs(coef(D + 1)) * z ** (D + 1) > Fraction(1, 2 ** (p + G + 3)):
            D += 1
        out.append((K, D))
    return tuple(out)


def plan_trig_tw(fmt: FpFormat, G, rho, slack=2):
    """(S, C), each (K3, K2, D): the plan of fp32's triple-word polynomials
    for |r| <= rho (an exact rational) with guard G (parcel M2F2; parcel M2X's
    plan_tw_poly, ported). K and D are plan_trig()'s; the split of the K head
    steps is plan_exp32's rule on S and C in exact rationals: term k enters V
    at weight w_k = |c_k| rho^(2k), so its partial sum needs  need(k) = (p + G
    + slack) + log2 w_k  bits, and a triple-word step keeps 3p - 2, a
    double-word step 2p - 2 and a single-word step p - 2. K3 steps are
    triple-word (the first k whose need is within 2p - 2 ends them), K2 more
    are double-word (the first k within p - 2 ends those), then a single-word
    tail to degree D. `slack` is the rule's 2 bits. Two static proofs, by
    name, ValueErrors: "K3 + K2 is plan_trig's K" (the rule and the plan agree
    on where the head ends: MEASURED 4 + 3 = 7 for S and 5 + 3 = 8 for C at
    fp32, G = 40, at rho = 2^-30, 2^-18.91 and 2^-10 over pi/4 alike), and "a
    triple-word step is needed" (K3 of 1 or more: the polynomial's last step
    gives sin(r0) and cos(r0) their third word)."""
    p = fmt.prec
    z = Fraction(rho) ** 2
    plans = plan_trig(fmt, G, rho)
    out = []
    for name, coef, (K, D) in (("S", _sin_coefficient, plans[0]),
                               ("C", _cos_coefficient, plans[1])):
        def first(bits, coef=coef):
            k = 0
            while abs(coef(k)) * z ** k > Fraction(2) ** (bits - (p + G
                                                                  + slack)):
                k += 1
            return k
        k3, k23 = first(2 * p - 2), first(p - 2)
        if k23 != K:
            raise ValueError(
                f"static proof 'K3 + K2 is plan_trig's K' fails: {name} at "
                f"{fmt.name}, G = {G}: the head ends at {k23} by the rule "
                f"(slack {slack}) and at {K} by plan_trig")
        if k3 < 1:
            raise ValueError(
                f"static proof 'a triple-word step is needed' fails: {name} "
                f"at {fmt.name}, G = {G}: K3 = {k3}")
        out.append((k3, K - k3, D))
    return tuple(out)


@functools.lru_cache(maxsize=None)
def _order_ratio(name, k, rho, upto=60):
    """sup over z <= rho^2 of |z y_(k+1)(z)| / |c_k|, y_(k+1) the Horner
    partial sum of S (name "S") or C, bounded by the series' absolute values:
    the head step's Fast2Sum(c_k, z y) is ordered (|c_k| >= |z y|) while this
    is under 1. The series is summed to term `upto` and the rest bounded by
    twice the next term (each term is under 1/4000 of the one before from
    there on), so the figure is a bound and not a truncation. An exact
    rational."""
    coef = _sin_coefficient if name == "S" else _cos_coefficient
    z = Fraction(rho) ** 2
    s = sum(abs(coef(j)) * z ** (j - k) for j in range(k + 1, upto + 1))
    s += 2 * abs(coef(upto + 1)) * z ** (upto + 1 - k)
    return s / abs(coef(k))


def _trig_slack(b):
    """The greatest 2|t| - 1 the build's reduction can leave, from the static
    bounds it keeps (Build.meta["reduction_mid"]): 2^(1-p) + 4 (|lw| + |lower
    pieces|), M2G1's cushion (trig_reduction's docstring)."""
    mid = b.meta["reduction_mid"]
    lw = 2.0 ** mid["lw"][0] if mid.get("lw") else 0.0
    return 2.0 ** (1 - b.fmt.prec) + 4 * (lw + 2.0 ** mid["lows"])


def _check_trig_cushion(b, rho):
    """A static proof, by name: the reduction's computed overshoot of |r| past
    pi/4 (_trig_slack) is within the cushion rho = pi/4 (1 + c) the polynomials
    are planned at, c = rho/(pi/4) - 1. 2^-33.04, 2^-64.0 and 2^-62.0 at fp64,
    fp128 and fp256 against the 2^-30 of trig_rho(); fp32's double word at
    G = 18, 2^-11.66, is refused."""
    slack = _trig_slack(b)
    cushion = float(Fraction(rho) / (_pi() / 4) - 1)
    if not slack <= cushion:
        have, allowed = math.log2(slack), math.log2(cushion)
        raise ValueError(
            f"the reduction's computed cushion past pi/4, 2^{have:.2f} at "
            f"{b.fmt.name} (G = {b.meta['G']}), is past the polynomials' "
            f"rho = pi/4 (1 + 2^{allowed:.2f}): the plan's truncation bound "
            f"does not hold for every |r| the reduction can leave")


def _act(b, plant):
    """True where the build's plant is `plant`, and records that its fault
    was reached (a plant never reached is refused by name,
    _check_plant_fired)."""
    if b.meta.get("plant") != plant:
        return False
    b._fired.add(plant)
    return True


def _check_plant_fired(b):
    plant = b.meta.get("plant")
    if (plant in TRIG_PLANTS or plant in TRIG_TW_ROUTINE_PLANTS) \
            and plant not in b._fired:
        raise ValueError(f"plant {plant!r} does not apply to "
                         f"{b.meta['fn']} at {b.fmt.name}: the fault is not "
                         f"reached")


def trig_after(b, fn, x, q, sin_words, cos_words, *, G, inrange=None,
               quotient=None, shift=0, abs_by_xor=False):
    """Everything of sin, cos or tan after sin(r) and cos(r), appended to the
    Build `b` for the argument ref `x` (the phases select, quotient, final,
    classify, range and special); finishes the build and returns it. Written
    once: the double word's builder and parcel M2F2's fp32 call it.

      q            the reduction's q (MAGIC + n'): q & 3 is n mod 4 and
                   nothing more is used
      sin_words,   sin(r) and cos(r) as lists of words, high word first: two
      cos_words    (a double word) or three (fp32's triple word; the low words
                   then round through round-to-odd, as M1's fp32 finals do:
                   R = rnd(V0 + RO(V1 + V2)), and the test's two ends
                   RO(V1 + RD(V2 - Bv)) and RO(V1 + RU(V2 + Bv)))
      G, shift     the guard: Bv = 2^-(p+G) |V_h| 2^shift
      inrange      the reduction's `inrange` (None where it has no range):
                   zero marks the lane
      quotient     tan only: quotient(b, N, D) -> V, the words of N/D (lists,
                   as sin_words), in the phase "quotient" (set before the
                   call); the double word's is _trig_quotient
      abs_by_xor   how the classification forms |x| (parcel M2F2). False
                   (the default, M2G2a's 45 fragments): iand(x, ABSM).
                   True: ixor(x, iand(x, SIGN)), the model's (parcel M2X's
                   tw32.py), whose iand is the select's own. Build.ins
                   hash-conses, so the first form SHARES the instruction a
                   reduction forms |x| with (red-small's, in both
                   trig_reduction and trig_reduction_tw) and holds |x| live
                   from the reduction to the end; at fp32 that is one value
                   too many (24, not the cap's 23: MEASURED on the model by
                   parcel M2F1). fp32's builder passes True

    select by q & 3 (s = sin(r), c = cos(r)): sin(|x|) = s, c, -s, -c, cos =
    c, -s, -c, s and tan = s/c or -c/s, for n mod 4 = 0..3 (tan: the low bit);
    x's sign joins sin's and tan's, and the sign word is XORed onto every word
    of V before the rounding. R = rnd(V_h + V_l); the in-lane test with Bv =
    2^-(p+G) |V_h| and R1, R2 the roundings of V_h + RD(V_l - Bv) and V_h +
    RU(V_l + Bv), a lane with R1 != R2 marked; sin and cos clamp R1 (MAX), R2
    (MIN) and R (both) within [L1, U1], L1 = rnd(-1 + tiny) and U1 = rnd(1 -
    tiny): U1 is 1 under rne, rmm and rup and 1 - 2^-p under rtz and rdn, L1
    is -1 under rne, rmm and rdn and -(1 - 2^-p) under rtz and rup. The
    classification of x is emitted here, late.
    Then, lowest priority first: the range's mark, the tiny paths (|x| < the
    gate, 2^g with g from trig_gates(): sin x (1 - 2^-(p+2)), tan
    x (1 + 2^-(p+2)), each one FMA under the attribute, cos the constant
    rnd(1 - 2^-(p+3)); inexact, and underflow where the result is below
    2^emin), +-0 (the operand, cos 1; no flag), +-inf (the quiet NaN,
    invalid), NaN (the quiet NaN, invalid if signalling). The flag word is a
    SELECT chain of constant words: {0, invalid, inexact, underflow|inexact,
    inexact|mark}, without underflow for cos.

    Probes: Vh, Vl (V0, V1, V2 and Vh = V0 for three words), Bv, R, R1, R2
    (before the clamp), mk (the mark, after it). Roles (for check_trig_
    constants): ZERO, ONE, SIGN, INF, QNAN, FL_INVALID, FL_INEXACT,
    FL_INEXACT_MARK, FL_UNDER_INEXACT, INT1, INT2, SHIFT_W1, SHIFT_W2, ABSM,
    QBIT, BREL, U1, L1 (sin, cos), GATE, TINY_EPS (sin, tan), COSTINY (cos),
    MINN (sin, tan). A plant of TRIG_PLANTS acts through b.meta["plant"]."""
    fmt = b.fmt
    p, W, mw = fmt.prec, fmt.width, fmt.man_w
    rnd = b.rnd
    full = (1 << W) - 1
    if fn not in TRIG_NAMES:
        raise ValueError(f"{fn!r} is not one of {', '.join(TRIG_NAMES)}")
    s_w, c_w = list(sin_words), list(cos_words)
    n = len(s_w)
    if n not in (2, 3) or len(c_w) != n:
        raise ValueError(f"sin(r) and cos(r) are lists of two words or of "
                         f"three, the same number: {n} and {len(c_w)}")
    if fn == "tan" and quotient is None:
        raise ValueError("tan's quotient is the caller's: pass quotient=")
    ZERO = b.const("ZERO", 0)
    ONE = b.const("ONE", sf.one_bits(fmt))
    SIGN = b.const("SIGN", fmt.sign_mask)
    INF = b.const("INF", sf.inf_bits(fmt))
    QNAN = b.const("QNAN", sf.qnan_bits(fmt))
    INX = b.const("FL_INEXACT", sf.FLAG_INEXACT)
    INXM = b.const("FL_INEXACT_MARK", sf.FLAG_INEXACT | MARK)
    INVALID = b.const("FL_INVALID", sf.FLAG_INVALID)
    INT1 = b.const("INT1", 1)
    INT2 = b.const("INT2", 2)
    gs, gc = trig_gates(fmt)

    # ---- select by the quadrant, and the sign --------------------------------
    b.phase = "select"
    sx = b.iand(x, SIGN)                                  # x's sign bit
    b0 = b.iand(q, INT1)
    b1 = b.iand(q, INT2)
    after = _act(b, "sign_after_rounding") if fn in ("sin", "tan") else False
    if fn == "sin":
        V = [b.sel(c, s, b0) for s, c in zip(s_w, c_w)]
        sg = b.ishl(b1, b.const("SHIFT_W2", W - 2))
        sg = sg if after else b.ixor(sg, sx)
    elif fn == "cos":
        V = [b.sel(s, c, b0) for s, c in zip(s_w, c_w)]
        sg = b.ishl(b.ixor(b.ishl(b0, INT1), b1),
                    b.const("SHIFT_W2", W - 2))
        if _act(b, "quadrant_sign"):
            sg = b.ishl(b0, b.const("SHIFT_W1", W - 1))
    else:
        N = [b.sel(c, s, b0) for s, c in zip(s_w, c_w)]
        D = [b.sel(s, c, b0) for s, c in zip(s_w, c_w)]
        sg = b.ishl(b0, b.const("SHIFT_W1", W - 1))
        sg = sg if after else b.ixor(sg, sx)
        b.phase = "quotient"
        V = list(quotient(b, N, D))
        if len(V) != n:
            raise ValueError(f"tan's quotient gave {len(V)} words, not {n}")
    V = [b.ixor(v, sg) for v in V]

    # ---- the final rounding and the in-lane test --------------------------------
    b.phase = "final"
    brel = -(p + G) + shift - (40 if _act(b, "bound_loose") else 0)
    BREL = b.const("BREL", _pow2(fmt, brel))
    if n == 2:
        Vh, Vl = V
        Rg = b.add(Vh, Vl, rnd)
        Bv = b.mul(b.fabs(Vh), BREL)
        lo_dn = b.sub(Vl, Bv, RDN)
        lo_up = b.add(Vl, Bv, RUP)
        b.probes.update(Vh=Vh, Vl=Vl)
    else:
        Vh, V1, V2 = V
        lo = _round_to_odd_add(b, V1, V2, INT1)
        Rg = b.add(Vh, lo, rnd)
        Bv = b.mul(b.fabs(Vh), BREL)
        lo_dn = _round_to_odd_add(b, V1, b.sub(V2, Bv, RDN), INT1)
        lo_up = _round_to_odd_add(b, V1, b.add(V2, Bv, RUP), INT1)
        b.probes.update(V0=Vh, V1=V1, V2=V2, Vh=Vh)
    R1 = b.add(Vh, lo_dn, rnd)
    R2 = b.add(Vh, lo_up, rnd)
    b.probes.update(R=Rg, R1=R1, R2=R2, Bv=Bv)
    if fn in ("sin", "cos") and not _act(b, "clamp_off"):
        # |sin x|, |cos x| < 1 for every nonzero dyadic x: the rounding of the
        # true value lies within [rnd(-1+), rnd(1-)]
        tinyv = Fraction(1, 2 ** (3 * p))
        u1, l1 = _enc(fmt, 1 - tinyv, rnd), _enc(fmt, -1 + tinyv, rnd)
        if _act(b, "clamp_tight"):
            u1, l1 = u1 - 1, l1 - 1          # one ulp toward zero each
        U1 = b.const("U1", u1)
        L1 = b.const("L1", l1)
        R1 = b.fmax(R1, L1)
        R2 = b.fmin(R2, U1)
        Rg = b.fmin(b.fmax(Rg, L1), U1)
    if after:
        Rg = b.ixor(Rg, sx)                # the fault: x's sign after rounding
    mk = b.ixor(R1, R2)
    fl = INX if _act(b, "mark_silenced") else b.sel(INXM, INX, mk)
    bits = Rg

    # ---- classify x (late: see above) ----------------------------------------------
    b.phase = "classify"
    ABSM = b.const("ABSM", full ^ fmt.sign_mask)
    ax = b.ixor(x, b.iand(x, SIGN)) if abs_by_xor else b.iand(x, ABSM)
    isnan = b.icmplt(INF, ax)
    issnan = b.sel(ZERO, isnan, b.iand(x, b.const("QBIT", 1 << (mw - 1))))
    isinf = b.cmpeq(ax, INF)
    iszero = b.icmplt(ax, INT1)
    if _act(b, "tiny_gate_off"):
        tiny = ZERO
    else:
        tiny = b.icmplt(ax, b.const("GATE", _pow2(fmt, gs if fn == "sin"
                                                  else gc)))
    if inrange is not None:
        b.phase = "range"
        if not _act(b, "range_unmarked"):
            fl = b.sel(fl, INXM, inrange)
    b.probes.update(mk=mk)

    # ---- the tiny paths and the specials, lowest priority first ----------------------
    b.phase = "special"
    if fn == "cos":
        tb = b.const("COSTINY", _enc(fmt, 1 - Fraction(1, 2 ** (p + 3)), rnd))
        tfl = INX
    else:
        eps = Fraction(1, 2 ** (p + 2))
        tb = b.fma(x, b.const("TINY_EPS", _enc(fmt, -eps if fn == "sin"
                                               else eps)), x, rnd)
        MINN = b.const("MINN", sf.min_normal_bits(fmt))
        UNFINX = b.const("FL_UNDER_INEXACT",
                         sf.FLAG_UNDERFLOW | sf.FLAG_INEXACT)
        if fn == "sin":
            un = b.icmplt(b.iand(tb, b.const("ABSM", full ^ fmt.sign_mask)),
                          MINN)
        else:
            un = b.icmplt(ax, MINN)
        tfl = b.sel(UNFINX, INX, un)
    bits = b.sel(tb, bits, tiny)
    fl = b.sel(tfl, fl, tiny)
    if fn == "cos" and not _act(b, "cos_zero_operand"):
        bits = b.sel(ONE, bits, iszero)
    else:
        bits = b.sel(x, bits, iszero)
    fl = b.sel(ZERO, fl, iszero)
    bits = b.sel(QNAN, bits, isinf)
    fl = b.sel(ZERO if _act(b, "inf_flag_dropped") else INVALID, fl, isinf)
    bits = b.sel(QNAN, bits, isnan)
    fl = b.sel(b.sel(INVALID, ZERO, issnan), fl, isnan)
    return b.finish(bits, fl)


def _trig_quotient(b, N, D):
    """tan's quotient N/D of two double words, to 2^-(p+G) (the study's
    2.5): RECIP_SEED of D_h (8.5 bits), Newton steps y <- y + y (1 - D_h y)
    doubling 8 bits to at least p + 8, q_h = N_h y, the exact remainder
    N_h - q_h D_h + N_l - q_h D_l by FMA, q_l = remainder y, and Fast2Sum.
    Not C4's division, which rounds its two operands to single words first."""
    fmt = b.fmt
    ONE = b.const("ONE", sf.one_bits(fmt))
    SIGN = b.const("SIGN", fmt.sign_mask)
    (Nh, Nl), (Dh, Dl) = N, D
    y = b.recip_seed(Dh)
    nDh = b.ixor(Dh, SIGN)
    bits = 16 if _act(b, "newton_short") else 8
    while bits < fmt.prec + 8:
        e = b.fma(nDh, y, ONE)                           # 1 - D y
        y = b.fma(y, e, y)
        bits *= 2
    qh = b.mul(Nh, y)
    nqh = b.ixor(qh, SIGN)
    rem = b.fma(nqh, Dh, Nh)                             # N_h - q_h D_h
    rem = b.add(rem, Nl)
    rem = b.fma(nqh, Dl, rem)
    ql = b.mul(rem, y)
    return list(b.fast_two_sum(qh, ql))


def _build_trig(fn, fmt: FpFormat, rnd: int, G, shift, plant):
    """sin, cos or tan at fp64, fp128 or fp256 under the program's attribute
    rnd: V as a double word (the section's comment above; the study's
    docs/studies/m2/m2trig.py, ported onto trig_reduction)."""
    P = plan_reduction(fmt, G)
    rho = trig_rho()
    (KS, DS), (KC, DC) = plan_trig(fmt, G, rho)
    b = Build(fmt, rnd, f"{fn}-{fmt.name}-{sf.RND_NAMES[rnd]}")
    b.meta.update(fn=fn, G=G, R=P.R, rho=rho, KS=KS, DS=DS, KC=KC, DC=DC,
                  shift=shift, plant=plant, family="double word")
    x = ("in", "a")
    SIGN = b.const("SIGN", fmt.sign_mask)

    # ---- reduce --------------------------------------------------------------
    red = trig_reduction(b, x, P, plant=plant if plant in REDUCTION_PLANTS
                         else None)
    if plant not in REDUCTION_PLANTS:
        # a static proof of the clean build. A plant of the reduction is a
        # fault injected into it, and its build is made without the proof so
        # that the checks that find the fault can run: mid_inexact's computed
        # cushion is 2^10.96 at fp64, which the proof refuses by name
        _check_trig_cushion(b, rho)
    rh, rl, q = red.rh, red.rl, red.q

    # ---- z = r_h^2 as an exact double word ---------------------------------------
    b.phase = "z"
    zh = b.mul(rh, rh)
    nrh = b.ixor(rh, SIGN)
    nzl = b.fma(nrh, rh, zh)                            # zh - rh^2 = -zl
    nzh = b.ixor(zh, SIGN)

    def poly(coef, name, K, D):
        b.phase = name + "-tail"
        y = b.const(f"{name}_Y{D}", _enc(fmt, coef(D)))
        for k in range(D - 1, K - 1, -1):
            y = b.fma(y, zh, b.const(f"{name}_Y{k}", _enc(fmt, coef(k))))
        b.phase = name + "-head"
        yh, yl = y, None
        for k in range(K - 1, -1, -1):
            ch, cl = _words(fmt, coef(k), 2)
            if name == "S" and k == 1 and _act(b, "coef"):
                cl = 0
            CH = b.const(f"{name}_CH{k}", ch)
            pp = b.mul(yh, zh)
            ne = b.fma(yh, nzh, pp)                     # pp - yh zh = -err
            nl = b.fma(yl, nzh, ne) if yl is not None else ne
            if not _act(b, "zl_dropped"):
                nl = b.fma(yh, nzl, nl)                 # - yh zl
            s, e2 = b.fast_two_sum(CH, pp)              # |c| >= |pp|: ordered
            tt = b.sub(e2, nl)
            yl = b.add(tt, b.const(f"{name}_CL{k}", cl)) if cl else tt
            yh = s
        return yh, yl

    Sh, Sl = poly(_sin_coefficient, "S", KS, DS)
    Ch, Cl = poly(_cos_coefficient, "C", KC, DC)

    # ---- sin(r_h) = r_h S and cos(r_h) = C, r_l's share by the derivative -------------
    b.phase = "sincos"
    sh = b.mul(rh, Sh)
    ne = b.fma(nrh, Sh, sh)                             # sh - rh Sh = -err
    nsl = b.fma(nrh, Sl, ne)                            # -(err + rh Sl)
    nrl = b.ixor(rl, SIGN)
    dropped = _act(b, "rl_dropped")
    if not dropped:
        nsl = b.fma(Ch, nrl, nsl)                       # - cos(r_h) r_l
    sl = b.ixor(nsl, SIGN)
    cl = Cl if dropped else b.fma(sh, nrl, Cl)          # - sin(r_h) r_l
    b.probes.update(sh=sh, sl=sl, ch=Ch, cl=cl)

    trig_after(b, fn, x, q, [sh, sl], [Ch, cl], G=G, inrange=red.inrange,
               quotient=_trig_quotient if fn == "tan" else None, shift=shift)
    _check_plant_fired(b)
    return b


# ---- fp32's sin, cos and tan: the triple word (parcel M2F2) ---------------------
#
# Logan's decision of 2026-10-27: fp32's three routines are the TRIPLE word at
# G = 40, with a cap of 23 live values. This is parcel M2X's model
# (docs/studies/m2/tw32.py, build and its helpers) ported onto parcel M2F1's
# reduction and M2G2a's trig_after: nothing here imports the model, and the
# port is held to it (instruction for instruction, bank word for bank word,
# dag digest for dag digest) in the parcel's VALIDATION entry. The parts, by
# phase, in the design's order:
#
#   reduce     trig_reduction_tw(): |x| = n pi/2 + r, r = r0 + r1 + r2, |r| <=
#              rho = pi/4 (1 + over), over = 2^-18.91 COMPUTED, rho an exact
#              rational the plan of the polynomials is made at
#   z          z = r0^2 as an exact double word (z0, z1), TwoProd
#   S, C       Taylor in z, S(z) = sin(r)/r and C(z) = cos(r): a tail of
#              single-word FMAs in z0 (S-tail, C-tail), then K2 steps in
#              DOUBLE words (S-head2, C-head2: the coefficient in two words,
#              y = (yh, yl)), then K3 steps in TRIPLE words (S-head3, C-head3:
#              the coefficient in three words, y = (y0, y1, y2), three TwoProds
#              a step); plan_trig_tw() gives (K3, K2, D): S (4, 3, 9), C (5, 3, 9)
#   sincos     sin(r0) = r0 S and cos(r0) = C in three words, then r's lower
#              words by the derivative to second order, d = r1 + r2: sin gets
#              cos(r0) d - sin(r0) d^2/2 and cos gets -sin(r0) d - cos(r0)
#              d^2/2, each added to its three words (_tw_add_level1)
#   select ... trig_after(): the quadrant's select on three words, the final
#              rounding R = rnd(V0 + RO(V1 + V2)) and the in-lane test through
#              round-to-odd, the clamp, the classification (|x| as ixor(x,
#              iand(x, SIGN)): trig_after's abs_by_xor, see its docstring), the
#              specials; tan's quotient in three words is _trig_quotient_tw()
#
# Every Fast2Sum of the heads, of sin(r0) and of the quotient records its
# ordering claim in Build.meta["exact"] (_tw_fast_claimed) for reduction_audit(),
# as parcel M2X's audit has it (118 claims in sin and cos, 120 in tan, 64 of
# them the reduction's); each head step's ordering |c_k| > |z y| is a static
# proof, by name, in Build.meta["proofs"], after the reduction's 13.

def _tw_claim(b, ref):
    """`ref` recorded as an instruction claimed exact (Build.meta["exact"]),
    where the build records claims (the plant claims_lost has none)."""
    ex = b.meta.get("exact")
    if ex is not None:
        ex.add(ref)
    return ref


def _tw_fast_claimed(b, a, c):
    """Fast2Sum (three instructions) with its ordering claim recorded for the
    audit, as _tw_fast() does for the reduction's: z = s - a and e = c - z are
    exact where |a| >= |c| (or a = 0)."""
    s, e = b.fast_two_sum(a, c)
    _tw_claim(b, b.sub(s, a))                # z: the instruction fast_two_sum made
    _tw_claim(b, e)
    return s, e


def _tw_prod(b, a, na, c):
    """(p, ne): p = a c rounded, ne = p - a c = -(the exact error), by one MUL
    and one FMA; `na` is -a. Counted in Build.meta["two_prod"]."""
    b.meta["two_prod"] += 1
    pr = b.mul(a, c)
    return pr, b.fma(na, c, pr)


def _tw_poly_proof(b, ok, name, detail=""):
    """A static proof of the polynomials' steps, by name: a ValueError where it
    fails, listed in Build.meta["proofs"] where it held."""
    if not ok:
        raise ValueError(f"static proof '{name}' fails: {detail}")
    b.meta.setdefault("proofs", []).append(name)


def _tw_add_level1(b, base, m1, lvl2):
    """(b0, b1, b2) + m1 (a level-1 word) + lvl2 (a level-2 word), the sum
    renormalised: TwoSum(b1, m1), plain adds into the level-2 word,
    Fast2Sum(b0, .) with its claim recorded, TwoSum for the last."""
    b0, b1, b2 = base
    a1, a2 = b.two_sum(b1, m1)
    lv = b.add(b.add(b2, a2), lvl2)
    c0, c1 = _tw_fast_claimed(b, b0, a1)
    d1, d2 = b.two_sum(c1, lv)
    return c0, d1, d2


def _trig_quotient_tw(b, N, D):
    """tan's quotient N/D of two triple words (D0 not zero) as a triple word:
    a reciprocal y of D0 (RECIP_SEED and two Newton steps: one word, good to
    about 2^-24), then a long division with exact remainders, four stages q0 to
    q3. q0 = N0 y is one ulp off at most, so N0 - q0 D0 can need 25 bits and
    is NOT one FMA's exact result (parcel M2X's first version lost 2^-48 there,
    tan at 0x3a410113, 2^+16 Bv: the plant quotient_fma): it is the two exact
    floats (N0 - m) and (m - q0 D0), m = rnd(q0 D0). Then R1 = N - q0 D as a
    (high, low) pair, q1 = R1 y, R2 = R1 - q1 D, q2 = R2 y, R3 = R2 - q2 D,
    q3 = R3 y; each remainder is computed so that the rounding of q_i is inside
    the next. 60 instructions (the model's _quotient)."""
    fmt = b.fmt
    ONE = b.const("ONE", sf.one_bits(fmt))
    SIGN = b.const("SIGN", fmt.sign_mask)
    N0, N1, N2 = N
    D0, D1, D2 = D
    y = b.recip_seed(D0)
    nD0 = b.ixor(D0, SIGN)
    for _ in range(1 if _act(b, "newton_short") else 2):
        e = b.fma(nD0, y, ONE)                          # 1 - D0 y
        y = b.fma(y, e, y)
    q0 = b.mul(N0, y)
    nq0 = b.ixor(q0, SIGN)
    fused = _act(b, "quotient_fma")
    m_, nem = _tw_prod(b, q0, nq0, D0)                  # q0 D0 = m_ - nem
    w0 = b.fma(nq0, D0, N0) if fused else b.sub(N0, m_)   # exact: m_ within 2x of N0
    b_, neb = _tw_prod(b, q0, nq0, D1)                  # q0 D1 = b_ - neb
    c2 = b.fma(nq0, D2, N2)                             # N2 - q0 D2
    # R1 = (w0 + nem) + (N1 - b_) + neb + c2: the level-1 floats by TwoSums
    if fused:
        acc, lv = w0, None
    else:
        acc, e1 = b.two_sum(w0, nem)
        lv = e1
    acc, e2 = b.two_sum(acc, N1)
    R1a, e3 = b.two_diff(acc, b_)
    lv = b.add(e2 if lv is None else b.add(lv, e2), e3)
    lv = b.add(lv, neb)
    lv = b.add(lv, c2)
    q1 = b.mul(R1a, y)
    nq1 = b.ixor(q1, SIGN)
    a1 = b.fma(nq1, D0, R1a)                            # R1a - q1 D0
    a1b = b.fma(nq1, D1, lv)                            # lv - q1 D1
    R2 = b.add(a1, a1b)
    R2 = b.fma(nq1, D2, R2)
    q2 = b.mul(R2, y)
    nq2 = b.ixor(q2, SIGN)
    R3 = b.fma(nq2, D0, R2)
    R3 = b.fma(nq2, D1, R3)
    q3 = b.mul(R3, y)
    # q0 + q1 + q2 + q3 -> a triple word
    s0, w1 = _tw_fast_claimed(b, q0, q1)
    s1, w2 = b.two_sum(w1, q2)
    return [s0, s1, b.add(w2, q3)]


def _build_trig_tw(fn, fmt: FpFormat, rnd: int, G, shift, plant):
    """sin, cos or tan at fp32 under the program's attribute rnd: V as a
    TRIPLE word (the section's comment above; parcel M2X's tw32.py `build`,
    ported onto trig_reduction_tw and trig_after). `plant`: one of TRIG_PLANTS,
    of REDUCTION_PLANTS and TRIG_TW_PLANTS (acting in the reduction) or of
    TRIG_TW_ROUTINE_PLANTS; one that cannot act is refused by name."""
    P = plan_reduction_tw(fmt, G)
    b = Build(fmt, rnd, f"{fn}-{fmt.name}-{sf.RND_NAMES[rnd]}")
    b.meta.update(fn=fn, G=G, R=None, shift=shift, plant=plant,
                  family="triple word")
    x = ("in", "a")
    SIGN = b.const("SIGN", fmt.sign_mask)

    # ---- reduce ----------------------------------------------------------------
    in_red = plant in REDUCTION_PLANTS or plant in TRIG_TW_PLANTS
    red = trig_reduction_tw(b, x, P, plant=plant if in_red else None)
    rho = b.meta["rho"]
    if not in_red:
        # a static proof of the clean build (a plant of the reduction is a
        # fault injected into it, built without the proof so that the checks
        # that find it can run, as the double word's)
        _check_trig_cushion_tw(b, rho)
    r0, r1, r2, q = red.r0, red.r1, red.r2, red.q
    pl = plan_trig_tw(fmt, G, rho)
    (K3S, K2S, DS), (K3C, K2C, DC) = pl
    b.meta.update(poly=pl, KS=K3S + K2S, DS=DS, KC=K3C + K2C, DC=DC)

    # ---- z = r0^2 exactly, as a double word (z0, z1) -------------------------------
    b.phase = "z"
    nr0 = b.ixor(r0, SIGN)
    z0 = b.mul(r0, r0)
    nz1 = b.fma(nr0, r0, z0)                            # z0 - r0^2 = -z1
    z1 = b.ixor(nz1, SIGN)
    nz0 = b.ixor(z0, SIGN)
    zl_kept = not _act(b, "zl_dropped")

    def poly(coef, name, K3, K2, D):
        b.phase = name + "-tail"
        y = b.const(f"{name}_Y{D}", _enc(fmt, coef(D)))
        for k in range(D - 1, K3 + K2 - 1, -1):
            y = b.fma(y, z0, b.const(f"{name}_Y{k}", _enc(fmt, coef(k))))
        yh, yl = y, None

        def ordered(k):
            ratio = _order_ratio(name, k, rho)
            _tw_poly_proof(b, ratio < 1,
                           f"{name} k={k}: |c_k| > |z y| (Fast2Sum ordered)",
                           f"ratio {float(ratio):.3f}")
        b.phase = name + "-head2"
        for k in range(K3 + K2 - 1, K3 - 1, -1):         # double-word steps
            ch, cl = _words(fmt, coef(k), 2)
            CH = b.const(f"{name}_CH{k}", ch)
            pp = b.mul(yh, z0)
            ne = b.fma(yh, nz0, pp)                     # pp - yh z0 = -err
            nl = b.fma(yl, nz0, ne) if yl is not None else ne
            if zl_kept:
                nl = b.fma(yh, nz1, nl)                 # - yh z1
            s_, e2 = _tw_fast_claimed(b, CH, pp)        # Fast2Sum(c, pp): ordered
            tt = b.sub(e2, nl)
            yl = b.add(tt, b.const(f"{name}_CL{k}", cl)) if cl else tt
            yh = s_
            ordered(k)
        y0, y1, y2 = yh, yl, None
        b.phase = name + "-head3"
        for k in range(K3 - 1, -1, -1):                 # triple-word steps
            c0, c1, c2 = _words(fmt, coef(k), 3)
            if name == "S" and k == 1:
                if _act(b, "coef"):
                    c1 = c2 = 0                         # no low words
                if _act(b, "c2_dropped"):
                    c2 = 0                              # no third word
            ordered(k)
            # the terms of y' = c + y z by level, each product's error taken as
            # soon as the product is, each TwoSum's error added to the level-2
            # word as soon as it is made (few values live at once)
            a = b.mul(y0, z0)
            nea = b.fma(y0, nz0, a)                     # a - y0 z0 = -ea
            b.meta["two_prod"] += 1
            s0, t0 = _tw_fast_claimed(b, b.const(f"{name}_CH{k}", c0), a)
            lv, acc = None, t0

            def lvadd(lv, er):
                return er if lv is None else b.add(lv, er)
            if c1:
                acc, er = b.two_sum(acc, b.const(f"{name}_CL{k}", c1))
                lv = lvadd(lv, er)
            acc, er = b.two_diff(acc, nea)              # + ea
            lv = lvadd(lv, er)
            if zl_kept:
                bq = b.mul(y0, z1)
                neb = b.fma(y0, nz1, bq)                # -eb
                b.meta["two_prod"] += 1
                acc, er = b.two_sum(acc, bq)
                lv = lvadd(lv, er)
                lv = b.sub(lv, neb)                     # + eb
            if y1 is not None:
                cc = b.mul(y1, z0)
                nec = b.fma(y1, nz0, cc)                # -ec
                b.meta["two_prod"] += 1
                acc, er = b.two_sum(acc, cc)
                lv = lvadd(lv, er)
                lv = b.sub(lv, nec)                     # + ec
                if zl_kept:
                    lv = b.fma(y1, z1, lv)              # + y1 z1
            if c2:
                lv = b.add(lv, b.const(f"{name}_CT{k}", c2))
            if y2 is not None and not _act(b, "y2_dropped"):
                lv = b.fma(y2, z0, lv)                  # + y2 z0
            u_, v_ = _tw_fast_claimed(b, s0, acc)
            v2, w2 = b.two_sum(v_, lv)
            y0, y1, y2 = u_, v2, w2
        return y0, y1, y2

    S0, S1, S2 = poly(_sin_coefficient, "S", K3S, K2S, DS)
    C0, C1, C2 = poly(_cos_coefficient, "C", K3C, K2C, DC)

    # ---- sin(r0) = r0 S, three words; r's lower words to second order -------------
    b.phase = "sincos"
    p0, ne0 = _tw_prod(b, r0, nr0, S0)
    p1, ne1 = _tw_prod(b, r0, nr0, S1)
    p2 = b.mul(r0, S2)
    u1, v1 = b.two_diff(p1, ne0)                        # p1 + e0
    lvl = b.sub(b.add(v1, p2), ne1)                     # + p2 + e1
    a_, rest = _tw_fast_claimed(b, p0, u1)
    s0 = a_
    s1, s2 = b.two_sum(rest, lvl)                       # sin(r0) = (s0, s1, s2)
    b.probes.update(s0=s0, s1=s1, s2=s2, C0=C0, C1=C1, C2=C2)
    if _act(b, "rl_dropped"):
        SIN, COS = (s0, s1, s2), (C0, C1, C2)
    else:
        nr1 = b.ixor(r1, SIGN)
        nhr1 = b.mul(r1, b.const("NHALF", _pow2(fmt, -1) | fmt.sign_mask))
        # sin(r) = sin r0 + cos r0 d - sin r0 d^2/2, d = r1 + r2
        mc0 = b.mul(C0, r1)
        nmce = b.fma(C0, nr1, mc0)                      # mc0 - C0 r1 = -(the error)
        lc = b.neg(nmce)                                # + the error of C0 r1
        lc = b.fma(C0, r2, lc)
        lc = b.fma(C1, r1, lc)
        hs = b.mul(s0, nhr1)                            # -s0 r1 / 2
        lc = b.fma(hs, r1, lc)                          # - s0 r1^2 / 2
        SIN = _tw_add_level1(b, (s0, s1, s2), mc0, lc)
        # cos(r) = cos r0 - sin r0 d - cos r0 d^2/2: level 1 is -(s0 r1),
        # level 2 is its error's negation, -s0 r2, -s1 r1 and -C0 r1^2/2
        ms0 = b.mul(s0, r1)
        nmse = b.fma(s0, nr1, ms0)                      # ms0 - s0 r1 = -(the error)
        ns0, ns1 = b.ixor(s0, SIGN), b.ixor(s1, SIGN)
        hc = b.mul(C0, nhr1)                            # -C0 r1 / 2
        lc2 = b.fma(ns0, r2, nmse)
        lc2 = b.fma(ns1, r1, lc2)
        lc2 = b.fma(hc, r1, lc2)
        COS = _tw_add_level1(b, (C0, C1, C2), b.ixor(ms0, SIGN), lc2)
    b.probes.update(sinr=SIN[0], cosr=COS[0])

    trig_after(b, fn, x, q, list(SIN), list(COS), G=G, inrange=red.inrange,
               quotient=_trig_quotient_tw if fn == "tan" else None,
               shift=shift + (22 if _act(b, "bound_wide") else 0),
               abs_by_xor=True)
    _check_plant_fired(b)
    return b


# ---- atan, atan2, asin and acos: the core, and atan (parcel M4G1) -------------
#
# M4's design is docs/studies/M4-invtrig.md and Logan's answers of 2026-10-23
# (docs/ROADMAP.md, "Logan's answers on M4's study"). Every function is
#
#     result = sign (C + sigma atan(n/d)),    0 <= n <= d,
#
# C one of 0, pi/2, pi and sigma = +-1 by the quadrant. The reduction is a
# table of N = 8, its index from RECIP_SEED with the 63/64 bias, and ONE
# double-word quotient s = (n - c d)/(d + c n), c = k/8: atan(n/d) = atan(c) +
# atan(s), |s| <= rho = 0.0666671. This parcel builds the core (inv_core), the
# reconstruction (inv_recon), the final rounding and in-lane test (inv_final),
# and with them atan, the first whole function; parcels M4G2 (asin, acos) and
# M4G3 (atan2) build their front ends on the same three, at the anchors below.
# fp32 is the triple word (parcel M4F1: the core and atan, below atan2's
# section; asin, acos and atan2 there are parcel M4F2's, after M4F1's). The construction IS
# the study's model (docs/studies/m4/m4inv.py), ported instruction for
# instruction; nothing here imports it, and the port is held to it in the
# parcel's VALIDATION entry.
#
# The phases, in the design's order: front (min and max of |x| and 1, swap),
# sqrt (asin and acos), index, num, den (the double-word n - c d and d + c n),
# quotient, z, tail, head, atan_s, table, recon, final, classify, special.

INV_FORMATS = (FP64, FP128, FP256, FP32)
_INV_DW_FORMATS = (FP64, FP128, FP256)   # the double word's: fp32 is the triple word's
INV_N = 8                               # the table's cells
INV_BIAS = Fraction(63, 64)             # the index's bias: Sterbenz's premise
# t~ = n_h RECIP_SEED(d_h): the seed's relative error is below 2^-8.5 =
# 0.00276 (softfloat.recip_seed) and the product's rounding adds 2^-p
INV_EPS_T = Fraction(28, 10000)

# The most values an inverse routine may keep live at once, by function and
# format (Logan's answer 9 of 2026-10-23): atan 15, asin 16, acos 16, atan2 19
# at fp64, fp128 and fp256, and 25, 25, 25 and 31 at fp32 (the triple word).
# One row each: invariants() holds an inverse fragment to its own row and
# falls back to no other. The table is routines.LIVE_CAP's four rows since
# M4's cftc build (parcel M4C): routines.py names atan, asin, acos and atan2
# among its fifteen routines, and this is a VIEW of those rows - the same
# dicts, under the name this module's tests have read - so a cap is stated
# once and the two cannot part (TRIG_LIVE_CAP's form).
INV_LIVE_CAP = {name: routines.LIVE_CAP[name] for name in INV_NAMES}

# who builds what: a name of INV_NAMES not yet in _INV_BUILDERS is refused by
# name, saying whose it is
_INV_PARCEL = {"atan": "M4G1", "asin": "M4G2", "acos": "M4G2", "atan2": "M4G3"}

# Faults, for the tests: build("atan", fmt, rnd, plant=name) and
# build_inv_core(fmt, plant=name). {name: what it is}. A plant the build never
# reaches (a fault of asin's in atan) is refused by name, _check_inv_plant_
# fired. The study's table is docs/studies/m4/plants.py's, and the harness
# (python/tests/mathlib_inv_harness.py) says which check each is red in.
# M4G2 and M4G3 assign their own keys at their anchors, below.
INV_PLANTS = {
    "table_entry": "atan(3/8)'s table entry, the high word one ulp off",
    "coef": "the head's z^1 coefficient without its low word",
    "newton_short": "the quotient's reciprocal one Newton step short (16 "
                    "bits, not 32, to start the last step)",
    "sterbenz_bias": "the index k chosen without the 63/64 bias: n_h - c d_h "
                     "is then not always exact",
    "zl_dropped": "z's low word (s_l's share) left out of the head",
    "sl_dropped": "s's low word left out of atan(s) = s P",
    "pio2_low": "pi/2's low word dropped",
    "bound_loose": "the in-lane bound 2^40 too small: Bv = 2^-(p+G+40) |V_h|",
    "mark_silenced": "the mark never in the flag word",
    "tiny_gate_off": "no tiny path: every lane the main path's",
    "tiny_side": "the tiny path on the wrong side (away from zero, not "
                 "toward it)",
    "two_sum_all": "every Fast2Sum built as a TwoSum: the same values, 3 more "
                   "instructions each (a fault of the shape alone)",
}


def inv_cells(N=INV_N, eps=INV_EPS_T):
    """[(lo, hi)] for k = 0 to N - 1: the interval of t = n/d each k can be
    chosen for, exact rationals: k = round(N (63/64) t~) with |t~/t - 1| <=
    eps (t~ = n_h RECIP_SEED(d_h), the seed's error and the product's), k at
    most N - 1. The top cell reaches 1 + 2^-20 (n/d is a hair past 1 only
    through the low words of asin's and acos's double words; n_h <= d_h)."""
    M = N * INV_BIAS
    out = []
    for k in range(N):
        lo = Fraction(0) if k == 0 else (k - Fraction(1, 2)) / (M * (1 + eps))
        hi = (Fraction(1) + Fraction(1, 2 ** 20) if k == N - 1
              else (k + Fraction(1, 2)) / (M * (1 - eps)))
        out.append((lo, hi))
    return out


@functools.lru_cache(maxsize=None)
def inv_rho(N=INV_N):
    """(rho, least t/c, greatest t/c): rho is the largest |s| = |t - c| /
    (1 + t c) over every cell (s is monotone in t, so at a cell's ends), an
    exact rational, 0.0666671 at N = 8; and the Sterbenz margins, the least
    t/c and the greatest over k >= 1, which must lie inside [1/2, 2] so that
    n_h - c d_h is exact. A ValueError names the proof where they do not."""
    r = Fraction(0)
    lo_ratio, hi_ratio = Fraction(10), Fraction(0)
    for k, (lo, hi) in enumerate(inv_cells(N)):
        c = Fraction(k, N)
        for t in (lo, hi):
            r = max(r, abs(t - c) / (1 + t * c))
        if k:
            # the top cell's t is n/d, a hair past 1 only through the low
            # words; n_h <= d_h by the selection, so n_h/P <= 1/c there
            top = Fraction(1) if k == N - 1 else hi
            lo_ratio = min(lo_ratio, lo / c)
            hi_ratio = max(hi_ratio, top / c)
    if not (lo_ratio > Fraction(1, 2) and hi_ratio <= 2):
        raise ValueError(
            f"Sterbenz's premise fails at N = {N}: n_h / (c d_h) leaves "
            f"[1/2, 2] (least {float(lo_ratio):.6f}, greatest "
            f"{float(hi_ratio):.6f}), so n_h - c d_h is not exact; the "
            f"index's bias {INV_BIAS} does not keep the cells inside it")
    return r, lo_ratio, hi_ratio


def _inv_coef(k):
    """The Taylor coefficient of atan(s)/s in z = s^2: (-1)^k / (2k + 1),
    exact."""
    return Fraction(-1 if k % 2 else 1, 2 * k + 1)


def plan_inv(fmt: FpFormat, G, rho):
    """(K, D): the double-word head covers every i < K, whose term
    |c_i| rho^(2i) exceeds 2^-(G+3); the single-word tail runs from D down to
    K, D the first at or past K whose truncation |c_(D+1)| rho^(2D+2) (an
    alternating series) is within 2^-(p+G+3). 6 and 12 at fp64, 6 and 20 at
    fp128, 6 and 35 at fp256 (G = 44, 46, 46)."""
    p = fmt.prec
    z = rho * rho
    K = 0
    while abs(_inv_coef(K)) * z ** K > Fraction(1, 2 ** (G + 3)):
        K += 1
    D = K
    while abs(_inv_coef(D + 1)) * z ** (D + 1) > Fraction(1, 2 ** (p + G + 3)):
        D += 1
    return K, D


@functools.lru_cache(maxsize=None)
def _atan_rational(q):
    """atan of the rational q to 3,000 bits, as the exact rational it is."""
    with mpmath.workprec(LN2_BITS):
        return _frac(mpmath.atan(mpmath.mpf(q.numerator) / q.denominator))


def _inv_consts(b: Build):
    """The words every inverse routine shares, by role, as a namespace (one
    word for each distinct bit pattern; a role is checked by
    check_inv_constants)."""
    fmt = b.fmt
    p, W, mw = fmt.prec, fmt.width, fmt.man_w
    full = (1 << W) - 1
    k = types.SimpleNamespace()
    k.ZERO = b.const("ZERO", 0)
    k.ONE = b.const("ONE", sf.one_bits(fmt))
    k.SIGN = b.const("SIGN", fmt.sign_mask)
    k.ABSM = b.const("ABSM", full ^ fmt.sign_mask)
    k.INT1 = b.const("INT1", 1)
    k.INF = b.const("INF", sf.inf_bits(fmt))
    k.QNAN = b.const("QNAN", sf.qnan_bits(fmt))
    k.QBIT = b.const("QBIT", 1 << (mw - 1))
    k.INX = b.const("FL_INEXACT", sf.FLAG_INEXACT)
    k.INXM = b.const("FL_INEXACT_MARK", sf.FLAG_INEXACT | MARK)
    k.UNFINX = b.const("FL_UNDER_INEXACT",
                       sf.FLAG_UNDERFLOW | sf.FLAG_INEXACT)
    k.INVALID = b.const("FL_INVALID", sf.FLAG_INVALID)
    k.MINN = b.const("MINN", sf.min_normal_bits(fmt))
    k.MAGIC = b.const("MAGIC", _enc_exact(fmt, Fraction(3, 2) * 2 ** (p - 1)))
    return k


def _inv_pio2(b: Build):
    """(PIO2H, PIO2L): pi/2 as two words, RN and then RN of the rest (the
    plant pio2_low drops the second)."""
    hi, lo = _words(b.fmt, _pi() / 2, 2)
    ph = b.const("PIO2H", hi)
    pl = b.const("PIO2L", 0 if _act(b, "pio2_low") else lo)
    return ph, pl


def inv_core(b: Build, nh, dh, nl=None, dl=None) -> types.SimpleNamespace:
    """The core of atan, asin, acos and atan2, appended to the Build `b`
    (whose meta holds G, N, K and D: _build_inv and build_inv_core set them):
    the phases index, num, den, quotient, z, tail, head, atan_s and table, and
    the first of recon, from refs `nh` and `dh`, and `nl` and `dl` for
    double-word operands (both given; one of them alone is a ValueError). It
    computes theta0 = atan(n/d) = atan(c) + atan(s), c = k/8 with k =
    round(8 (63/64) t~) at most 7, t~ = n_h RECIP_SEED(d_h), s = (n - c d)/
    (d + c n) as a double word.

    Requires, on every lane whose result is used: 0 <= n <= d, n_h <= d_h, d_h
    finite, normal and nonzero. Anything else may leave garbage: the front's
    and the specials' selects own those lanes.

    Guarantees, on every lane that meets that, tested by python/tests/
    mathlib_inv_harness.py's `audit` and `core`: th + tl = atan(n/d) with
    |error| under 2^-(p+G) theta0 (G = b.meta["G"]); th and tl are an
    UNNORMALISED pair (th is not promised to be RN(th + tl): inv_recon
    normalises V); 0 <= th, and th is at most pi/4 plus under one ulp of pi/4
    (MEASURED by the core check: over its 60 lanes a format, three of them
    n = d, th - pi/4 is at most 0.77 ulp(pi/4); th is the Fast2Sum of the
    table's high word and the polynomial's; a sampled figure, not a proof);
    the index is exact:
    n_h / P is in [1/2, 2] for every k >= 1 and n_h - P is computed exactly
    (Sterbenz), which `audit` shows lane by lane.

    Returns a SimpleNamespace: th, tl; Kk, whose encoding's low three bits are
    k (0 <= k <= 7) and which is the word MAGIC exactly where k = 0; tt (t~);
    c (k/8, exact); nh, P (c d_h), Nh0 (n_h - P, exact), Nh, Nl (the
    numerator's double word); Dh, Dl (the denominator's); sh0 and rem0 (s_h
    before its Fast2Sum, and the exact remainder N_h - s_h D_h, which atan2's
    exact-quotient rule reads); sh, sl (s). Private: the Newton steps, the
    polynomial, the table's tree and every word's name but the roles
    check_inv_constants asks for. The Build's probes are these names, and
    b.meta["data"] holds the index's magic-number FMA."""
    if (nl is None) != (dl is None):
        raise ValueError("inv_core: n and d are both single words (nl = dl = "
                         "None) or both double words, not one of each")
    try:
        N, K, D = b.meta["N"], b.meta["K"], b.meta["D"]
    except KeyError as e:
        raise ValueError(f"inv_core needs a Build whose meta holds G, N, K "
                         f"and D (_build_inv and build_inv_core set them): "
                         f"{e} is missing") from None
    fmt, p = b.fmt, b.fmt.prec
    kw = _inv_consts(b)
    ZERO, ONE, SIGN, MAGIC = kw.ZERO, kw.ONE, kw.SIGN, kw.MAGIC

    # ---- the index: k = round(N (63/64) t~), c = k/N ---------------------------
    b.phase = "index"
    yd = b.recip_seed(dh)
    tt = b.mul(nh, yd)
    msel = Fraction(N) if _act(b, "sterbenz_bias") else N * INV_BIAS
    Kk = b.fma(tt, b.const("MSEL", _enc_exact(fmt, msel)), MAGIC)
    b.meta["data"].add(("index", Kk[1]))
    Kk = b.fmin(Kk, b.const("MAGICN1", _enc_exact(
        fmt, Fraction(3, 2) * 2 ** (p - 1) + N - 1)))
    kf = b.sub(Kk, MAGIC)
    c = b.mul(kf, b.const("INVN", _enc_exact(fmt, Fraction(1, N))))
    nc = b.ixor(c, SIGN)

    # ---- s = (n - c d)/(d + c n) as a double word --------------------------------
    b.phase = "num"
    P = b.mul(c, dh)
    nE = b.fma(nc, dh, P)                                # P - c d_h
    Nh0 = b.sub(nh, P)                                   # exact (Sterbenz)
    lo = nE
    if nl is not None:
        lo = b.add(lo, nl)
        lo = b.fma(nc, dl, lo)
        Nh, Nl = b.two_sum(Nh0, lo)
    else:
        Nh, Nl = b.fast_two_sum(Nh0, lo)                 # |Nh0| >= |nE|
    b.phase = "den"
    Q = b.mul(c, nh)
    nF = b.fma(nc, nh, Q)                                # Q - c n_h
    Dh, De = b.fast_two_sum(dh, Q)                       # d_h >= Q
    Dl = b.sub(De, nF)
    if dl is not None:
        Dl = b.add(Dl, dl)
        Dl = b.fma(c, nl, Dl)
    b.phase = "quotient"
    yr = b.recip_seed(Dh)
    nDh = b.ixor(Dh, SIGN)
    bits = 16 if _act(b, "newton_short") else 8
    while bits < p + 8:
        e = b.fma(nDh, yr, ONE)                          # 1 - D y
        yr = b.fma(yr, e, yr)
        bits *= 2
    sh0 = b.mul(Nh, yr)
    nsh0 = b.ixor(sh0, SIGN)
    rem0 = b.fma(nsh0, Dh, Nh)                           # exact
    rem = b.add(rem0, Nl)
    rem = b.fma(nsh0, Dl, rem)
    sl = b.mul(rem, yr)
    sh, sl = b.fast_two_sum(sh0, sl)
    b.probes.update(tt=tt, Kk=Kk, c=c, Nh=Nh, Nl=Nl, Dh=Dh, Dl=Dl, sh=sh,
                    sl=sl, rem0=rem0, nh=nh, P=P, Nh0=Nh0)

    # ---- z = s^2 and atan(s)/s -----------------------------------------------------
    b.phase = "z"
    nsh = b.ixor(sh, SIGN)
    zh = b.mul(sh, sh)
    nzl = b.fma(nsh, sh, zh)                             # zh - sh^2
    if not _act(b, "zl_dropped"):
        nzl = b.fma(b.add(nsh, nsh), sl, nzl)            # - 2 sh sl
    nzh = b.ixor(zh, SIGN)
    b.phase = "tail"
    yh = b.const(f"A_Y{D}", _enc(fmt, _inv_coef(D)))
    for k in range(D - 1, K - 1, -1):
        yh = b.fma(yh, zh, b.const(f"A_Y{k}", _enc(fmt, _inv_coef(k))))
    b.phase = "head"
    yl = None
    for k in range(K - 1, -1, -1):
        ch, cl = _words(fmt, _inv_coef(k), 2)
        if k == 1 and _act(b, "coef"):
            cl = 0
        CH = b.const(f"A_CH{k}", ch)
        pp = b.mul(yh, zh)
        ne = b.fma(yh, nzh, pp)                          # pp - yh zh
        nl_ = b.fma(yl, nzh, ne) if yl is not None else ne
        nl_ = b.fma(yh, nzl, nl_)                        # - yh zl
        s_, e2 = b.fast_two_sum(CH, pp)                  # |c| >= |pp|
        tt2 = b.sub(e2, nl_)
        yl = b.add(tt2, b.const(f"A_CL{k}", cl)) if cl else tt2
        yh = s_
    Ph, Pl = yh, yl
    b.phase = "atan_s"
    Ah = b.mul(sh, Ph)
    nAl = b.fma(nsh, Ph, Ah)                             # Ah - sh Ph
    nAl = b.fma(nsh, Pl, nAl)                            # - sh Pl
    if not _act(b, "sl_dropped"):
        nAl = b.fma(b.ixor(sl, SIGN), Ph, nAl)           # - sl Ph
    Al = b.ixor(nAl, SIGN)

    # ---- the table: atan(k/N) in two words ------------------------------------------
    b.phase = "table"
    nb = N.bit_length() - 1
    bitsel = [b.iand(Kk, b.const(f"KBIT{i}", 1 << i)) for i in range(nb)]

    def tree(vals):
        level = list(vals)
        for bit in bitsel:
            level = [b.sel(level[2 * m + 1], level[2 * m], bit)
                     for m in range(len(level) // 2)]
        return level[0]
    tw = [_words(fmt, _atan_rational(Fraction(k, N)), 2) for k in range(N)]
    if _act(b, "table_entry"):
        tw[3] = (tw[3][0] + 1, tw[3][1])
    Th = tree([b.const(f"TH{k}", t[0]) for k, t in enumerate(tw)])
    Tl = tree([b.const(f"TL{k}", t[1]) for k, t in enumerate(tw)])

    # ---- theta0 = atan(c) + atan(s) ---------------------------------------------------
    b.phase = "recon"
    th, te = b.fast_two_sum(Th, Ah)                      # |T| >= |A|, or T = 0
    tl = b.add(b.add(te, Tl), Al)
    b.probes.update(th=th, tl=tl)
    return types.SimpleNamespace(th=th, tl=tl, Kk=Kk, tt=tt, c=c, nh=nh, P=P,
                                 Nh0=Nh0, Nh=Nh, Nl=Nl, Dh=Dh, Dl=Dl,
                                 sh0=sh0, rem0=rem0, sh=sh, sl=sl)


def inv_recon(b: Build, th, tl, Ch, Cl, sigc, sx=None):
    """-> (Vh, Vl). Phase recon. V = C + sigma theta0, rounded by two Fast2Sums
    (|C| >= theta0 or C = 0 for the first, then the pair renormalised): Ch and
    Cl are refs (words, or SELECTs of words), C = Ch + Cl one of 0, pi/2, pi;
    `sigc` is a SELECT condition, sigma negative where its magnitude is not
    zero; `sx`, a sign word, is XORed onto both words of V before the one
    rounding, or None (acos). A front that forces theta0 (atan's infinities,
    atan2's table) does so between inv_core and this. Guarantees: Vh + Vl = C +
    sigma (th + tl) up to the three roundings (BELIEVED about 2^-(2p-3) of V, not
    measured by any check), and
    |Vl| <= ulp(Vh)/2 (Vh = RN(Vh + Vl)), which inv_final's test needs.
    Probes Vh and Vl."""
    kw = _inv_consts(b)
    b.phase = "recon"
    sg = b.sel(kw.SIGN, kw.ZERO, sigc)
    sth, stl = b.ixor(th, sg), b.ixor(tl, sg)
    Vh, Ve = b.fast_two_sum(Ch, sth)                     # |C| >= |theta0| or 0
    Vl = b.add(b.add(Ve, Cl), stl)
    Vh, Vl = b.fast_two_sum(Vh, Vl)
    if sx is not None:
        Vh, Vl = b.ixor(Vh, sx), b.ixor(Vl, sx)
    b.probes.update(Vh=Vh, Vl=Vl)
    return Vh, Vl


def inv_final(b: Build, Vh, Vl, *, G, shift) -> types.SimpleNamespace:
    """-> SimpleNamespace(R, R1, R2, Bv, mk, fl). Phase final. R = rnd(V_h +
    V_l) under the program's attribute; Bv = 2^-(p+G) |V_h| 2^shift; R1 and R2
    the roundings of V_h + RD(V_l - Bv) and V_h + RU(V_l + Bv), the two ends of
    V's error interval, and mk = R1 xor R2, not zero where the test cannot
    decide the lane; `fl` is the word inexact, or inexact with the mark (bit 7)
    where mk is not zero. The caller's specials select over R and fl, lowest
    priority first. Probes R, R1, R2, Bv, mk."""
    fmt, p, rnd = b.fmt, b.fmt.prec, b.rnd
    kw = _inv_consts(b)
    b.phase = "final"
    Rg = b.add(Vh, Vl, rnd)
    brel = -(p + G) + shift - (40 if _act(b, "bound_loose") else 0)
    Bv = b.mul(b.fabs(Vh), b.const("BREL", _pow2(fmt, brel)))
    lo_dn = b.sub(Vl, Bv, RDN)
    lo_up = b.add(Vl, Bv, RUP)
    R1 = b.add(Vh, lo_dn, rnd)
    R2 = b.add(Vh, lo_up, rnd)
    mk = b.ixor(R1, R2)
    fl = kw.INX if _act(b, "mark_silenced") else b.sel(kw.INXM, kw.INX, mk)
    b.probes.update(R=Rg, R1=R1, R2=R2, Bv=Bv, mk=mk)
    return types.SimpleNamespace(R=Rg, R1=R1, R2=R2, Bv=Bv, mk=mk, fl=fl)


def _build_atan(b: Build, x):
    """atan(x): n, d = min, max of |x| and 1 (swapped where |x| > 1), theta0 =
    atan(n/d) forced to 0 at +-inf, C = pi/2 and sigma negative under the swap,
    x's sign on V, then the classification and the specials, lowest priority
    first: the tiny path (|x| < 2^gc: fma(x, -2^-(p+2), x) under the
    attribute, with underflow where the result is below 2^emin), +-0, NaN. No
    clamp (the study's 2.7). The pattern the other three copy."""
    fmt, p = b.fmt, b.fmt.prec
    G, shift = b.meta["G"], b.meta["shift"]
    kw = _inv_consts(b)
    ZERO, ONE, SIGN, ABSM = kw.ZERO, kw.ONE, kw.SIGN, kw.ABSM
    PIO2h, PIO2l = _inv_pio2(b)
    gate = trig_gates(fmt)[1]

    # ---- the front ---------------------------------------------------------------
    b.phase = "front"
    ax = b.iand(x, ABSM)
    swap = b.icmplt(ONE, ax)                             # |x| > 1
    nh, dh = b.sel(ONE, ax, swap), b.sel(ax, ONE, swap)
    sx = b.iand(x, SIGN)

    core = inv_core(b, nh, dh)

    # ---- theta0 forced at the infinities, then V = C + sigma theta0 ----------------
    b.phase = "recon"
    isinf = b.cmpeq(ax, kw.INF)
    th, tl = b.sel(ZERO, core.th, isinf), b.sel(ZERO, core.tl, isinf)
    Ch, Cl = b.sel(PIO2h, ZERO, swap), b.sel(PIO2l, ZERO, swap)
    Vh, Vl = inv_recon(b, th, tl, Ch, Cl, swap, sx)
    b.probes.update(th=th, tl=tl)

    # ---- the final rounding and the in-lane test ------------------------------------
    fin = inv_final(b, Vh, Vl, G=G, shift=shift)
    bits_, fl = fin.R, fin.fl

    # ---- classify x (late), then the specials, lowest priority first -------------------
    b.phase = "classify"
    isnan = b.icmplt(kw.INF, ax)
    issnan = b.sel(ZERO, isnan, b.iand(x, kw.QBIT))
    iszero = b.icmplt(ax, kw.INT1)
    b.phase = "special"
    tiny = ZERO if _act(b, "tiny_gate_off") else \
        b.icmplt(ax, b.const("GATE", _pow2(fmt, gate)))
    eps = Fraction(1, 2 ** (p + 2))
    away = _act(b, "tiny_side")                          # atan rounds toward 0
    tb = b.fma(x, b.const("TINY_EPS", _enc(fmt, eps if away else -eps)), x,
               b.rnd)
    if away:
        un = b.icmplt(ax, kw.MINN)                       # |x| below 2^emin
    else:
        un = b.icmplt(b.iand(tb, ABSM), kw.MINN)         # the result below
    tfl = b.sel(kw.UNFINX, kw.INX, un)
    bits_ = b.sel(tb, bits_, tiny)
    fl = b.sel(tfl, fl, tiny)
    bits_ = b.sel(x, bits_, iszero)                      # +-0, exact
    fl = b.sel(ZERO, fl, iszero)
    bits_ = b.sel(kw.QNAN, bits_, isnan)
    fl = b.sel(b.sel(kw.INVALID, ZERO, issnan), fl, isnan)
    return b.finish(bits_, fl)


# the builders by function: M4G2 and M4G3 assign their own keys at their
# anchors. Each is builder(b, x...) -> b.finish(...), given a Build with its
# meta set and its inputs named (_build_inv).
_INV_BUILDERS = {"atan": _build_atan}

# ---- asin and acos: parcel M4G2 builds here ----

# (M4G2's builders and plants go at this anchor: assign into _INV_BUILDERS
# and INV_PLANTS, never edit their literals. Its role checks are registered
# after _INV_ROLE_CHECKS' definition, below: a statement here would run
# before that dict exists.)

INV_PLANTS.update({
    "domain_edge": "|x| > 1 tested as |x| >= 1: +-1 refused (asin and acos)",
    "u_low_dropped": "u = 1 - x^2's low word left out of the root's "
                     "residual (asin and acos)",
    "sqrt_product": "1 - x^2 formed directly, 1 - RN(x^2) by Fast2Sum plus "
                    "x^2's exact error, unnormalised near |x| = 1 (the "
                    "study's u_form direct; asin and acos)",
    "acos_quadrant": "acos's C and sigma with x's sign ignored, as if x were "
                     "not negative: acos(-x) answered as acos(|x|)",
})


def _asin_acos_front(b: Build, x):
    """The front asin and acos share, instruction for instruction (cftc's
    inliner shares their instructions up to C and sigma): |x| and its
    negation; the root w = sqrt((1 - |x|)(1 + |x|)) as a double word (phase
    sqrt: both factors exact by Fast2Sum, u = their product as a double word,
    RSQRT_SEED of u_h kept off zero by the MAX with TINYU = 2^(emin + 2p),
    Newton y <- y + (y/2)(1 - u_h y^2) until 8 bits doubled reach p + 8, w_h =
    u_h y, the residual u_h - w_h^2 exact by FMA plus u_l, w_l = it times y/2,
    Fast2Sum); the swap |x| > w; n and d as double words (n the lesser); x's
    sign (sx); for acos, xneg (x's sign bit set); then inv_core on the double
    words. Plants: u_low_dropped (u_l left out of the residual), sqrt_product
    (u formed as 1 - RN(x^2) plus x^2's exact error, the study's direct form).
    Probes: uh, ul, wh, wl, nl, dh, dl, and inv_core's. Returns a
    SimpleNamespace: ax, swap, sx, xneg (None for asin), core."""
    fmt, p = b.fmt, b.fmt.prec
    kw = _inv_consts(b)
    ZERO, ONE, SIGN, ABSM = kw.ZERO, kw.ONE, kw.SIGN, kw.ABSM
    b.phase = "front"
    ax = b.iand(x, ABSM)
    nax = b.ixor(ax, SIGN)

    # ---- w = sqrt(u), u = (1 - |x|)(1 + |x|), as a double word ---------------
    b.phase = "sqrt"
    if _act(b, "sqrt_product"):
        xx = b.mul(ax, ax)
        nxe = b.fma(nax, ax, xx)                         # xx - x^2
        uh, ue = b.fast_two_sum(ONE, b.ixor(xx, SIGN))
        ul = b.add(ue, nxe)
    else:
        a1, a1l = b.fast_two_sum(ONE, nax)               # 1 >= |x|
        b1, b1l = b.fast_two_sum(ONE, ax)
        uh = b.mul(a1, b1)
        na1 = b.ixor(a1, SIGN)
        nul = b.fma(na1, b1, uh)                         # uh - a1 b1
        nul = b.fma(na1, b1l, nul)                       # - a1 b1l
        ul = b.fma(a1l, b1, b.ixor(nul, SIGN))           # + a1l b1
    tinyu = b.const("TINYU", _pow2(fmt, fmt.emin + 2 * p))
    uc = b.fmax(uh, tinyu)
    yq = b.ins(sf.OP_RSQRT_SEED, (uc,))
    nuc = b.ixor(uc, SIGN)
    HALF = b.const("HALF", _pow2(fmt, -1))
    bits = 8
    while bits < p + 8:
        h = b.mul(nuc, yq)                               # -u y
        e = b.fma(h, yq, ONE)                            # 1 - u y^2
        yq = b.fma(b.mul(yq, HALF), e, yq)
        bits *= 2
    wh = b.mul(uh, yq)
    res = b.fma(b.ixor(wh, SIGN), wh, uh)                # uh - wh^2, exact
    if not _act(b, "u_low_dropped"):
        res = b.add(res, ul)
    wl = b.mul(res, b.mul(yq, HALF))
    wh, wl = b.fast_two_sum(wh, wl)
    b.probes.update(uh=uh, ul=ul, wh=wh, wl=wl)

    # ---- n <= d: |x| and w, the lesser first ----------------------------------
    b.phase = "front"
    swap = b.icmplt(wh, ax)                              # |x| > w
    nh, nl = b.sel(wh, ax, swap), b.sel(wl, ZERO, swap)
    dh, dl = b.sel(ax, wh, swap), b.sel(ZERO, wl, swap)
    sx = b.iand(x, SIGN)
    xneg = b.icmplt(ABSM, x) if b.meta["fn"] == "acos" else None
    b.probes.update(nl=nl, dh=dh, dl=dl)
    core = inv_core(b, nh, dh, nl, dl)
    return types.SimpleNamespace(ax=ax, swap=swap, sx=sx, xneg=xneg, core=core)


def _asin_acos_final(b: Build, x, fr, Vh, Vl):
    """The final rounding and the specials both functions share, lowest
    priority first for each (the part of the builders below the recon): the
    classification, asin's tiny path and +-0, acos(+1) = +0, the domain edge
    (|x| > 1, the infinities among them: the quiet NaN, invalid) and the
    NaNs. -> (bits, flag word)."""
    fmt, p, fn = b.fmt, b.fmt.prec, b.meta["fn"]
    kw = _inv_consts(b)
    ZERO, ONE, ABSM = kw.ZERO, kw.ONE, kw.ABSM
    ax = fr.ax
    fin = inv_final(b, Vh, Vl, G=b.meta["G"], shift=b.meta["shift"])
    bits_, fl = fin.R, fin.fl
    b.phase = "classify"
    isnan = b.icmplt(kw.INF, ax)
    issnan = b.sel(ZERO, isnan, b.iand(x, kw.QBIT))
    iszero = b.icmplt(ax, kw.INT1)
    b.phase = "special"
    if fn == "asin":
        gate = trig_gates(fmt)[0]
        tiny = ZERO if _act(b, "tiny_gate_off") else \
            b.icmplt(ax, b.const("GATE", _pow2(fmt, gate)))
        eps = Fraction(1, 2 ** (p + 2))
        away = not _act(b, "tiny_side")                  # asin rounds away
        tb = b.fma(x, b.const("TINY_EPS", _enc(fmt, eps if away else -eps)),
                   x, b.rnd)
        if away:
            un = b.icmplt(ax, kw.MINN)                   # |x| below 2^emin
        else:
            un = b.icmplt(b.iand(tb, ABSM), kw.MINN)     # the result below
        tfl = b.sel(kw.UNFINX, kw.INX, un)
        bits_ = b.sel(tb, bits_, tiny)
        fl = b.sel(tfl, fl, tiny)
        bits_ = b.sel(x, bits_, iszero)                  # +-0, exact
        fl = b.sel(ZERO, fl, iszero)
    else:
        isone = b.cmpeq(x, ONE)                          # acos(1) = +0, exact
        bits_ = b.sel(ZERO, bits_, isone)
        fl = b.sel(ZERO, fl, isone)
    onem = b.const("ONEM", sf.one_bits(fmt) - 1) \
        if _act(b, "domain_edge") else ONE
    edge = b.icmplt(onem, ax)
    bits_ = b.sel(kw.QNAN, bits_, edge)                  # |x| > 1: invalid
    fl = b.sel(kw.INVALID, fl, edge)
    bits_ = b.sel(kw.QNAN, bits_, isnan)
    fl = b.sel(b.sel(kw.INVALID, ZERO, issnan), fl, isnan)
    return bits_, fl


def _build_asin(b: Build, x):
    """asin(x): n, d = the lesser and the greater of |x| and w = sqrt((1 -
    |x|)(1 + |x|)) (the front, _asin_acos_front), theta0 = atan(n/d), C =
    pi/2 and sigma negative under the swap (|x| > w), x's sign on V, then the
    classification and the specials, lowest priority first: the tiny path
    (|x| < 2^gs: fma(x, +2^-(p+2), x) under the attribute, away from zero;
    underflow where |x| is below 2^emin), +-0, |x| > 1 (the quiet NaN,
    invalid), the NaNs. +-1 are main-path lanes (theta0 = 0 exactly: w = 0).
    Probes: the front's and the recon's th and tl. Plants beside the
    core's: u_low_dropped, sqrt_product, domain_edge, tiny_gate_off,
    tiny_side."""
    PIO2h, PIO2l = _inv_pio2(b)
    fr = _asin_acos_front(b, x)
    kw = _inv_consts(b)
    b.phase = "recon"
    Ch = b.sel(PIO2h, kw.ZERO, fr.swap)
    Cl = b.sel(PIO2l, kw.ZERO, fr.swap)
    Vh, Vl = inv_recon(b, fr.core.th, fr.core.tl, Ch, Cl, fr.swap, fr.sx)
    b.probes.update(th=fr.core.th, tl=fr.core.tl)
    bits_, fl = _asin_acos_final(b, x, fr, Vh, Vl)
    return b.finish(bits_, fl)


def _build_acos(b: Build, x):
    """acos(x): the same front and core as asin, C = 0 or pi by x's sign under
    the swap (pi where x < 0), else pi/2, sigma = (not swap) xor (x < 0) (the
    study's 2.1: x >= 0, swap 0 and +, else pi/2 and -; x < 0, swap pi and
    -, else pi/2 and +), no sign on V; then the classification and the
    specials: acos(+1) = +0 exact, |x| > 1 (the quiet NaN, invalid), the
    NaNs. -1 and +-0 are main-path lanes. Plants beside the core's:
    u_low_dropped, sqrt_product, domain_edge, acos_quadrant (x's sign ignored
    in C and sigma). Probes: as asin's."""
    PIO2h, PIO2l = _inv_pio2(b)
    hi, lo = _words(b.fmt, _pi(), 2)
    PIh, PIl = b.const("PIH", hi), b.const("PIL", lo)
    fr = _asin_acos_front(b, x)
    kw = _inv_consts(b)
    ZERO, ONE = kw.ZERO, kw.ONE
    b.phase = "recon"
    if _act(b, "acos_quadrant"):
        Ch, Cl = b.sel(ZERO, PIO2h, fr.swap), b.sel(ZERO, PIO2l, fr.swap)
        sigc = b.sel(ZERO, ONE, fr.swap)
    else:
        cpi_h, cpi_l = b.sel(PIh, ZERO, fr.xneg), b.sel(PIl, ZERO, fr.xneg)
        Ch, Cl = b.sel(cpi_h, PIO2h, fr.swap), b.sel(cpi_l, PIO2l, fr.swap)
        sigc = b.ixor(b.sel(ZERO, ONE, fr.swap), fr.xneg)
    Vh, Vl = inv_recon(b, fr.core.th, fr.core.tl, Ch, Cl, sigc, None)
    b.probes.update(th=fr.core.th, tl=fr.core.tl)
    bits_, fl = _asin_acos_final(b, x, fr, Vh, Vl)
    return b.finish(bits_, fl)


_INV_BUILDERS["asin"] = _build_asin
_INV_BUILDERS["acos"] = _build_acos


def _check_asin_acos_common(b, point):
    """The roles asin and acos share: TINYU = 2^(emin + 2p), emin from the
    IEEE fields (2 - 2^(ew-1), not fmt.emin), and HALF."""
    p = b.fmt.prec
    ew, _mw = _TRIG_FIELDS[b.fmt.name]
    point("TINYU", Fraction(2) ** (2 - 2 ** (ew - 1) + 2 * p))
    point("HALF", Fraction(1, 2))


def _check_asin_roles(b, tag, verify, point, bits_are, lo_pi, hi_pi):
    p = b.fmt.prec
    w0 = verify("PIO2H", "rn", lo_pi / 2, hi_pi / 2)
    verify("PIO2L", "rn", lo_pi / 2 - w0, hi_pi / 2 - w0)
    _check_asin_acos_common(b, point)
    point("GATE", Fraction(2) ** _check_trig_gate(p, True))
    point("TINY_EPS", Fraction(1, 2 ** (p + 2)))


def _check_acos_roles(b, tag, verify, point, bits_are, lo_pi, hi_pi):
    w0 = verify("PIO2H", "rn", lo_pi / 2, hi_pi / 2)
    verify("PIO2L", "rn", lo_pi / 2 - w0, hi_pi / 2 - w0)
    w1 = verify("PIH", "rn", lo_pi, hi_pi)
    verify("PIL", "rn", lo_pi - w1, hi_pi - w1)
    _check_asin_acos_common(b, point)


def _inv_refuse(name, fmt):
    """The refusals by name: a name of INV_NAMES not built at fp32 (the
    triple word: its builders are _INV_TW_BUILDERS'), and a name not yet
    built."""
    if fmt.name == "fp32":
        if name not in _INV_TW_BUILDERS:
            raise ValueError(f"{name} at fp32 is not built: fp32 is the "
                             f"triple word ("
                             f"{', '.join(_INV_TW_BUILDERS)} "
                             f"{'is' if len(_INV_TW_BUILDERS) == 1 else 'are'}"
                             f" built)")
        return
    if name not in _INV_BUILDERS:
        raise ValueError(f"{name!r} is not built yet: it is parcel "
                         f"{_INV_PARCEL[name]}'s ({', '.join(_INV_BUILDERS)} "
                         f"{'is' if len(_INV_BUILDERS) == 1 else 'are'} built)")


def _check_inv_plant_fired(b: Build):
    """A plant of INV_PLANTS whose fault the build never reached is refused by
    name (a fault of asin's in atan): the same check _check_plant_fired makes
    for the trig plants."""
    plant = b.meta.get("plant")
    if plant == "two_sum_all" and b._eft["two_sum"]:
        b._fired.add(plant)          # Build.fast_two_sum acts on it itself
    if plant in INV_PLANTS and plant not in b._fired:
        raise ValueError(f"plant {plant!r} does not apply to "
                         f"{b.meta['fn']} at {b.fmt.name}: the fault is not "
                         f"reached")


def _inv_args(name, fmt, rnd, plant, guard=None):
    if fmt not in FORMATS:
        raise ValueError(f"{fmt!r} is not one of the four formats")
    if rnd not in sf.RND_NAMES:
        raise ValueError(f"rounding attribute {rnd!r} is not one of the five")
    _inv_refuse(name, fmt)
    if plant is not None:
        triple = fmt.name == "fp32"
        table = _INV_TW_PLANTS if triple else INV_PLANTS
        if plant not in table:
            other = INV_PLANTS if triple else _INV_TW_PLANTS
            if plant in other:
                raise ValueError(
                    f"plant {plant!r} does not apply to {name} at "
                    f"{fmt.name}: it is a fault of the "
                    f"{'double' if triple else 'triple'} word's, "
                    f"{'fp64, fp128 and fp256' if triple else 'fp32'}'s")
            raise ValueError(f"unknown plant {plant!r}: {', '.join(table)}")
    return GUARD[fmt.name] if guard is None else guard


def _inv_setup(name, fmt, rnd, G, shift, plant):
    rho, _lo, _hi = inv_rho()
    K, D = plan_inv(fmt, G, rho)
    b = Build(fmt, rnd, f"{name}-{fmt.name}-{sf.RND_NAMES[rnd]}")
    b.meta.update(fn=name, G=G, N=INV_N, K=K, D=D, rho=rho, shift=shift,
                  plant=plant, family="double word", data=set())
    return b


def _build_inv(name, fmt, rnd, G, shift, plant):
    """One of INV_NAMES, built: a Build with its inputs named ("a" for
    atan, asin and acos; "a", "b" = y, x for atan2), its builder
    (_INV_BUILDERS[name]) called with the input refs and the Build finished."""
    b = _inv_setup(name, fmt, rnd, G, shift, plant)
    b.inputs = ("a", "b") if name == "atan2" else ("a",)
    _INV_BUILDERS[name](b, *[("in", n) for n in b.inputs])
    _check_inv_plant_fired(b)
    return b


def build_inv_core(fmt: FpFormat, rnd: int = RNE, *, G=None, plant=None,
                   double=False) -> Build:
    """The core alone, as build_reduction() is the reduction alone: a Build
    whose inputs are ("a", "b") = (n, d), or ("a", "b", "c", "d") = (n_h, n_l,
    d_h, d_l) with double=True (asin's and acos's double words), whose result
    is th and whose flags are tl (so nothing compiles it, and Build.run()
    reads it; a lane is a tuple in inputs order). `G` overrides the guard,
    `plant` is one of the faults inv_core acts on (table_entry, coef,
    newton_short, sterbenz_bias, zl_dropped, sl_dropped, and two_sum_all,
    which acts on every Fast2Sum); any other of INV_PLANTS is refused by name. Probes are inv_core's; meta fn is
    "inv_core"."""
    if fmt.name == "fp32":
        raise ValueError("build_inv_core is the double word's core: fp32's is "
                         "the triple word, built by _build_inv_core_tw "
                         "(parcel M4F1)")
    G = _inv_args("atan", fmt, rnd, plant, G)
    b = _inv_setup("inv_core", fmt, rnd, G, 0, plant)
    b.inputs = ("a", "b", "c", "d") if double else ("a", "b")
    refs = [("in", n) for n in b.inputs]
    if double:
        core = inv_core(b, refs[0], refs[2], refs[1], refs[3])
    else:
        core = inv_core(b, refs[0], refs[1])
    _check_inv_plant_fired(b)
    return b.finish(core.th, core.tl)


# ---- atan, atan2, asin and acos: the constants, checked ----------------------------
#
# check_inv_constants asks the BUILT fragment's words, by role, of enclosures
# that share nothing with the generator or with mpmath (the rules of the six's
# check, _why_not, and the shapes of the reduction's):
#
#   pi/2           Machin's formula in integers (_check_pi): two words, nearest
#                  and then nearest to what is left
#   atan(k/8)      the alternating series in integers (_check_atan_rational),
#                  k = 1 to 7: two words; beside it the identity atan(7/8) +
#                  atan(1/15) = pi/4 against Machin's pi
#   (-1)^k/(2k+1) exact: the tail's words nearest; the head's high word nearest
#                  and the low nearest to the rest, no low word at k = 0
#   (K, D)         again, from the cells re-derived in exact rationals
#   the seed       the premise the plan rests on: over all 512 cells of
#                  RECIP_SEED at both ends, |seed d - 1| within EPS_T less
#                  2^-(p-1)
#   the rest       the gate, the bound, the index's words, the flag words, the
#                  integers from the IEEE fields: exact
#
# A role the check does not ask for is a finding ("derived but not checked"),
# and so is a word the fragment holds that has none.

_INV_CHECK_BITS = 1024


@functools.lru_cache(maxsize=None)
def _check_atan_rational(a, b, bits):
    """(lo, hi): atan(a/b) enclosed, 0 <= a < b integers, from the alternating
    series sum (-1)^k t^(2k+1)/(2k+1) in integers: each term a floor of 2^bits
    over it (the loss under one unit a term), the series alternates (its tail
    is under the first term dropped, under one unit), so the true value is
    within (terms + 1) units of the signed sum. An enclosure is returned
    whatever it is; a caller that finds it straddling a rounding boundary
    refuses it as undecidable."""
    if not 0 <= a < b:
        raise ValueError(f"atan({a}/{b}): the series needs 0 <= a < b")
    one = 1 << bits
    total, k, num, den, sign = 0, 0, a, b, 1
    while True:
        t = (one * num) // (den * (2 * k + 1))
        if t == 0:
            break
        total += sign * t
        sign, k, num, den = -sign, k + 1, num * a * a, den * b * b
    slack = k + 1
    return Fraction(total - slack, one), Fraction(total + slack, one)


def _check_inv_seed(fmt: FpFormat, entry=None):
    """(findings, worst): the premise the plan rests on, over all 512 cells of
    RECIP_SEED at both ends of each: |seed d - 1| <= EPS_T - 2^-(p-1), the seed
    of the cell i being entry(i)/2^18 (again from its definition, _seed_entry;
    a test hands it another table). The product's rounding is the 2^-(p-1)."""
    entry = _seed_entry if entry is None else entry
    p = fmt.prec
    limit = INV_EPS_T - Fraction(1, 2 ** (p - 1))
    ulp = Fraction(1, 2 ** (p - 1))
    worst, at, out = Fraction(0), None, []
    for i in range(512):
        seed = Fraction(entry(i), 1 << 18)
        for m in (1 + Fraction(i, 512), 1 + Fraction(i + 1, 512) - ulp):
            r = abs(seed * m - 1)
            if r > worst:
                worst, at = r, i
    if worst > limit:
        out.append(f"RECIP_SEED at {fmt.name}: |seed d - 1| = "
                   f"{float(worst):.6g} in cell {at} is past EPS_T less "
                   f"2^-(p-1) = {float(limit):.6g}: the plan's cells are not "
                   f"those the index chooses from")
    return out, worst


def _check_inv_plan(fmt: FpFormat, G):
    """((K, D), rho): again, from the cells re-derived in exact rationals by
    their own formulas (the index chooses k = round(M t~) with M = 8 (63/64),
    so k is chosen for t~ in [(k - 1/2)/M, (k + 1/2)/M) and t = t~ / (1 +- e));
    K the first k whose term |c_k| rho^(2k) is within 2^-(G+3), D the first D
    >= K whose truncation |c_(D+1)| rho^(2D+2) is within 2^-(p+G+3)."""
    p = fmt.prec
    M = Fraction(8 * 63, 64)
    eps = Fraction(28, 10000)
    rho = Fraction(0)
    for k in range(8):
        c = Fraction(k, 8)
        lo = Fraction(0) if k == 0 else (2 * k - 1) / (2 * M) / (1 + eps)
        hi = (1 + Fraction(1, 1 << 20)) if k == 7 else \
            (2 * k + 1) / (2 * M) / (1 - eps)
        for t in (lo, hi):
            rho = max(rho, abs(t - c) / (1 + t * c))
    z = rho * rho
    K = next(k for k in range(400)
             if Fraction(1, 2 * k + 1) * z ** k <= Fraction(1, 2 ** (G + 3)))
    D = next(d for d in range(K, 800)
             if Fraction(1, 2 * d + 3) * z ** (d + 1)
             <= Fraction(1, 2 ** (p + G + 3)))
    return (K, D), rho


# the role checks of each function beyond the core's (pi/2 and the tiny path
# for atan): _INV_ROLE_CHECKS[name](b, tag, verify, point, bits_are, lo_pi,
# hi_pi); M4G2 and M4G3 assign their own at their anchors
def _check_atan_roles(b, tag, verify, point, bits_are, lo_pi, hi_pi):
    fmt, p = b.fmt, b.fmt.prec
    w0 = verify("PIO2H", "rn", lo_pi / 2, hi_pi / 2)
    verify("PIO2L", "rn", lo_pi / 2 - w0, hi_pi / 2 - w0)
    point("GATE", Fraction(2) ** _check_trig_gate(p, False))
    eps = Fraction(1, 2 ** (p + 2))
    point("TINY_EPS", -eps)


_INV_ROLE_CHECKS = {"atan": _check_atan_roles}
_INV_ROLE_CHECKS.update(asin=_check_asin_roles, acos=_check_acos_roles)  # M4G2


def _check_inv_build(b: Build, findings):
    """Every derived constant of one built inverse routine (or core) against
    its independent derivation, by role. -> constants checked."""
    fmt, p, W = b.fmt, b.fmt.prec, b.fmt.width
    fn, G = b.meta["fn"], b.meta["G"]
    ew, mw = _TRIG_FIELDS[fmt.name]
    tag, verify, point, seen, count = _verifier(b, findings)

    def bits_are(role, want):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            return
        count[0] += 1
        got = b.words[b.roles[role][1]]
        if got != want:
            findings.append(f"{tag} {role}: {got:#x} is not {want:#x}")

    lo_pi, hi_pi = _check_pi(_PI_CHECK_BITS)
    # the plan, from both ends of the cells' enclosure: rho and (K, D)
    plan, rho = _check_inv_plan(fmt, G)
    if (b.meta["K"], b.meta["D"]) != plan:
        findings.append(f"{tag}: the plan {(b.meta['K'], b.meta['D'])} is not "
                        f"the re-derived {plan}")
    if b.meta["rho"] != rho:
        findings.append(f"{tag}: rho = {float(b.meta['rho']):.9g} is not the "
                        f"cells' re-derived {float(rho):.9g}")
    # the coefficients
    K, D = plan
    coef = _inv_coef_check
    for k in range(K, D + 1):
        verify(f"A_Y{k}", "rn", coef(k), coef(k))
    for k in range(K):
        rest = coef(k)
        for i, letter in enumerate("HL"):
            role = f"A_C{letter}{k}"
            if i == 0 or rest != 0:
                rest -= verify(role, "rn", rest, rest)
            else:
                seen.add(role)
                if role in b.roles:
                    findings.append(f"{tag}: {role} is held, but the "
                                    f"coefficient is exact in one word")
    # the table: atan(k/8) in two words, from the series in integers
    for k in range(8):
        if k == 0:
            point("TH0", 0)
            point("TL0", 0)
            continue
        lo, hi = _check_atan_rational(k, 8, _INV_CHECK_BITS)
        # an enclosure that straddles a rounding boundary decides nothing: it
        # is REFUSED as undecidable (the straddle is asked with _enc, which
        # can only turn a verified word into a refusal, never pass a bad one)
        if _enc(fmt, lo) != _enc(fmt, hi):
            seen.update((f"TH{k}", f"TL{k}"))
            findings.append(f"{tag} TH{k}: undecidable: the enclosure of "
                            f"atan({k}/8) straddles a rounding boundary")
            continue
        w0 = verify(f"TH{k}", "rn", lo, hi)
        verify(f"TL{k}", "rn", lo - w0, hi - w0)
    # the index's words
    point("MAGIC", Fraction(3, 2) * Fraction(2) ** (p - 1))
    point("MSEL", Fraction(8 * 63, 64))
    point("MAGICN1", Fraction(3, 2) * Fraction(2) ** (p - 1) + 7)
    point("INVN", Fraction(1, 8))
    for i in range(3):
        bits_are(f"KBIT{i}", 1 << i)
    # the words of the specials and the final
    point("ZERO", 0)
    point("ONE", 1)
    bits_are("SIGN", 1 << (W - 1))
    bits_are("INF", ((1 << ew) - 1) << mw)
    bits_are("QNAN", (((1 << ew) - 1) << mw) | (1 << (mw - 1)))
    bits_are("ABSM", (1 << (W - 1)) - 1)
    bits_are("QBIT", 1 << (mw - 1))
    bits_are("INT1", 1)
    point("MINN", Fraction(2) ** (2 - 2 ** (ew - 1)))
    for role in ("FL_INVALID", "FL_INEXACT", "FL_INEXACT_MARK",
                 "FL_UNDER_INEXACT"):
        bits_are(role, _TRIG_FLAG_WORDS[role])
    if fn in _INV_ROLE_CHECKS:
        _INV_ROLE_CHECKS[fn](b, tag, verify, point, bits_are, lo_pi, hi_pi)
    if fn != "inv_core":
        point("BREL", Fraction(2) ** (-(p + G) + b.meta["shift"]))
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    used = {s[1] for i in b.live_indices() for s in b.body[i][2]
            if s[0] == "w"}
    nameless = sorted(n for n in used - {ref[1] for ref in b.roles.values()})
    if nameless:
        findings.append(f"{tag}: words the fragment holds with no role: "
                        f"{[(n, hex(b.words[n])) for n in nameless]}")
    return count[0]


def _inv_coef_check(k):
    """(-1)^k/(2k+1) again, in its own form (the check does not call
    _inv_coef)."""
    return Fraction(1, 2 * k + 1) if k % 2 == 0 else -Fraction(1, 2 * k + 1)


def check_inv_constants(builder=None, formats=_INV_DW_FORMATS,
                        attrs=sf.RND_MODES, names=None):
    """(lines, findings): re-derive every derived constant of every built
    inverse routine at each of `formats` and `attrs` (the section's comment
    above) and compare, by role; then pi/4 = atan(7/8) + atan(1/15) (the
    enclosures overlap) and the seed's premise. `names` default to the
    builders' (_INV_BUILDERS); `builder(name, fmt, rnd)` is build, or a
    faulted one for a test. `lines` say what was checked; `findings` are the
    differences, named by fragment and word, empty when none."""
    builder = builder or build
    names = tuple(_INV_BUILDERS) if names is None else tuple(names)
    lines, findings = [], []
    # the identity atan(7/8) + atan(1/15) = pi/4 (Machin's pi, 3,200 bits;
    # the series' two enclosures, 1,024 bits: the sum's is the wider)
    a7, b7 = _check_atan_rational(7, 8, _INV_CHECK_BITS)
    a1, b1 = _check_atan_rational(1, 15, _INV_CHECK_BITS)
    lo_pi, hi_pi = _check_pi(_PI_CHECK_BITS)
    if a7 + a1 <= hi_pi / 4 and lo_pi / 4 <= b7 + b1:
        lines.append("atan(7/8) + atan(1/15) = pi/4: the enclosure of the "
                     "series' sum and Machin's enclosure of pi/4 overlap")
    else:
        findings.append("atan(7/8) + atan(1/15) = pi/4: the enclosures of the "
                        "series and of Machin's formula do not overlap")
    for fmt in formats:
        out, worst = _check_inv_seed(fmt)
        findings.extend(f"seed: {s}" for s in out)
        lines.append(f"RECIP_SEED at {fmt.name}: all 512 cells at both ends, "
                     f"|seed d - 1| <= {float(worst):.6g}, within EPS_T less "
                     f"2^-(p-1)")
    for name in names:
        for fmt in formats:
            n_const = 0
            for rnd in attrs:
                b = builder(name, fmt, rnd)
                n_const += _check_inv_build(b, findings)
            m = b.meta
            lines.append(
                f"{name} {fmt.name}: G = {m['G']}, plan (K, D) = "
                f"{(m['K'], m['D'])}: {n_const} derived constants in "
                f"{len(attrs)} fragments, each the rounding its rule gives "
                f"for an enclosure of the true number (Machin's formula and "
                f"the arctangent series in integers), the plan re-derived "
                f"from the cells, the integers from the IEEE fields")
    return lines, findings


# ---- atan2: parcel M4G3 builds here ----

# (M4G3's builder, plants and role checks go at this anchor, the section's
# end, well apart from M4G2's above: assign into _INV_BUILDERS, INV_PLANTS and
# _INV_ROLE_CHECKS, never edit their literals.)


# atan2's six plants (the study's plants.py): faults of atan2's front, recon
# and specials, assigned beside M4G1's. Each acts through _act in
# _build_atan2; the other plants act on atan2 where the core and the final
# are the same code (tiny_gate_off and tiny_side are atan's, refused by name).
INV_PLANTS.update({
    "signed_zero": "atan2(+-0, -0) answered +-0, not +-pi: C from x's sign "
                   "only where x is not zero",
    "side_rule_off": "the exact-quotient rule not applied in-lane",
    "side_rule_sign": "the exact-quotient rule's FMA rounded away from zero, "
                      "not toward it",
    "range_off": "the tiny-quotient range not marked",
    "quadrant": "sigma from the swap alone: x's sign ignored",
    "prescale_d": "the 2^3p prescale keyed on d, as first designed (send-back "
                  "1): a tiny n under a large d keeps an inexact remainder",
})


def _build_atan2(b: Build, y, x):
    """atan2(y, x), y first (as C and transcend.py have it): n, d = min, max
    of |y| and |x| (swapped where |y| > |x|), both scaled by 2^3p where n is
    below 2^(emin+3p) (and d is not past 2^(emax-3p-2)) so that the quotient's
    FMA remainder is exact, both by 2^-2 where d is past 2^(emax-1) (the
    plant prescale_d keys the first on d, the first design); inv_core on the
    single words; theta0 forced to 0 where either operand is infinite or zero
    and to pi/4 where both are infinite; C = pi/2 under the swap, else pi
    where x's sign bit is set, else 0; sigma negative where swap differs from
    x's sign (plant quadrant: from the swap alone); y's sign on V. Then the
    specials, lowest priority first: the exact-quotient rule (x's sign bit
    clear, so x >= +0, and |y| <= |x|, k = 0, the remainder zero, s_h below
    atan's gate: FMA(ss, -2^-(p+2), ss) under the attribute, inexact), the
    tiny-quotient range (the same two conditions on x and |y|, t~ below
    2^(emin+p+2): the mark, the bits left), 9.2.1's zeros,
    the NaNs. The study's model (docs/studies/m4/m4inv.py :200 to :474) ported
    instruction for instruction."""
    fmt, p = b.fmt, b.fmt.prec
    G, shift = b.meta["G"], b.meta["shift"]
    kw = _inv_consts(b)
    ZERO, ONE, SIGN, ABSM = kw.ZERO, kw.ONE, kw.SIGN, kw.ABSM
    INF, INT1, QBIT = kw.INF, kw.INT1, kw.QBIT
    PIO2h, PIO2l = _inv_pio2(b)
    PIh, PIl = (b.const(r, w) for r, w in zip(("PIH", "PIL"),
                                              _words(fmt, _pi(), 2)))
    PIO4h, PIO4l = (b.const(r, w) for r, w in zip(("PIO4H", "PIO4L"),
                                                  _words(fmt, _pi() / 4, 2)))
    ga = trig_gates(fmt)[1]                # atan's gate, the rule's ga

    # ---- the front: n <= d, the prescales, the quadrant's conditions ---------
    b.phase = "front"
    ay, ax = b.iand(y, ABSM), b.iand(x, ABSM)
    swap = b.icmplt(ax, ay)                              # |y| > |x|
    n0, d0 = b.sel(ax, ay, swap), b.sel(ay, ax, swap)
    DSUB = b.const("DSUB", _pow2(fmt, fmt.emin + 3 * p))
    if _act(b, "prescale_d"):
        dsub = b.icmplt(d0, DSUB)
    else:
        nsub = b.icmplt(n0, DSUB)
        dok = b.icmplt(d0, b.const("DOK", _pow2(fmt, fmt.emax - 3 * p - 2)))
        dsub = b.sel(dok, ZERO, nsub)
    S3P = b.const("S3P", _pow2(fmt, 3 * p))
    n1 = b.sel(b.mul(n0, S3P), n0, dsub)
    d1 = b.sel(b.mul(d0, S3P), d0, dsub)
    dbig = b.icmplt(b.const("DBIG", _pow2(fmt, fmt.emax - 1) - 1), d0)
    QTR = b.const("QTR", _pow2(fmt, -2))
    nh = b.sel(b.mul(n1, QTR), n1, dbig)
    dh = b.sel(b.mul(d1, QTR), d1, dbig)
    xneg = b.icmplt(ABSM, x)                             # x's sign bit set
    sx = b.iand(y, SIGN)                                 # the result's sign

    core = inv_core(b, nh, dh)

    # ---- theta0 forced, C and sigma, V = C + sigma theta0 --------------------
    b.phase = "recon"
    yinf, xinf = b.cmpeq(ay, INF), b.cmpeq(ax, INF)
    yzero, xzero = b.icmplt(ay, INT1), b.icmplt(ax, INT1)
    s0 = b.sel(ONE, b.sel(ONE, b.sel(ONE, xzero, yzero), xinf), yinf)
    both = b.sel(xinf, ZERO, yinf)
    th, tl = b.sel(ZERO, core.th, s0), b.sel(ZERO, core.tl, s0)
    th, tl = b.sel(PIO4h, th, both), b.sel(PIO4l, tl, both)
    xc = b.sel(ZERO, xneg, xzero) if _act(b, "signed_zero") else xneg
    cpi_h, cpi_l = b.sel(PIh, ZERO, xc), b.sel(PIl, ZERO, xc)
    Ch, Cl = b.sel(PIO2h, cpi_h, swap), b.sel(PIO2l, cpi_l, swap)
    sigc = swap if _act(b, "quadrant") else b.ixor(swap, xneg)
    Vh, Vl = inv_recon(b, th, tl, Ch, Cl, sigc, sx)
    b.probes.update(th=th, tl=tl)

    # ---- the final rounding and the in-lane test -------------------------------
    fin = inv_final(b, Vh, Vl, G=G, shift=shift)
    bits_, fl = fin.R, fin.fl

    # ---- the specials, lowest priority first --------------------------------------
    b.phase = "special"
    c0 = b.sel(ZERO, b.sel(ZERO, ONE, xneg), swap)       # x > 0 and not swap
    kz = b.cmpeq(core.Kk, kw.MAGIC)
    ex = b.cmpeq(core.rem0, ZERO)
    small = b.icmplt(core.sh0, b.const("GATEA", _pow2(fmt, ga)))
    side = b.sel(b.sel(b.sel(small, ZERO, ex), ZERO, kz), ZERO, c0)
    ss = b.ixor(core.sh0, sx)
    eps = Fraction(1, 2 ** (p + 2))
    tb = b.fma(ss, b.const("SIDE_EPS", _enc(
        fmt, eps if _act(b, "side_rule_sign") else -eps)), ss, b.rnd)
    if not _act(b, "side_rule_off"):
        bits_ = b.sel(tb, bits_, side)
        fl = b.sel(kw.INX, fl, side)
    if not _act(b, "range_off"):
        rmk = b.sel(b.icmplt(core.tt, b.const(
            "TQR", _pow2(fmt, fmt.emin + p + 2))), ZERO, c0)
        fl = b.sel(kw.INXM, fl, rmk)
    zres = b.sel(ZERO, b.sel(ONE, b.sel(b.sel(ZERO, ONE, yinf), ZERO, xinf),
                             yzero), xneg)
    bits_ = b.sel(sx, bits_, zres)
    fl = b.sel(ZERO, fl, zres)
    ynan, xnan = b.icmplt(INF, ay), b.icmplt(INF, ax)
    ysn = b.sel(ZERO, ynan, b.iand(y, QBIT))
    xsn = b.sel(ZERO, xnan, b.iand(x, QBIT))
    anynan = b.sel(ONE, xnan, ynan)
    anysn = b.sel(ONE, xsn, ysn)
    bits_ = b.sel(kw.QNAN, bits_, anynan)
    fl = b.sel(b.sel(kw.INVALID, ZERO, anysn), fl, anynan)
    return b.finish(bits_, fl)


_INV_BUILDERS["atan2"] = _build_atan2


def _check_atan2_roles(b, tag, verify, point, bits_are, lo_pi, hi_pi):
    """atan2's words beyond the shared ones: pi/2, pi and pi/4 as two words
    each against Machin's enclosure (the low word the nearest to what the high
    leaves); the powers of two (2^(emin+3p), 2^3p, 2^-2, atan's gate, 2^(emin+
    p+2), -2^-(p+2)) as exact points, their exponents from the IEEE fields
    and p, not from fmt.emin or the generator; DOK and DBIG as integers."""
    fmt, p = b.fmt, b.fmt.prec
    ew, mw = _TRIG_FIELDS[fmt.name]
    emax = 2 ** (ew - 1) - 1
    emin = 2 - 2 ** (ew - 1)
    for hi_role, lo_role, k in (("PIO2H", "PIO2L", 2), ("PIH", "PIL", 1),
                                ("PIO4H", "PIO4L", 4)):
        w0 = verify(hi_role, "rn", lo_pi / k, hi_pi / k)
        verify(lo_role, "rn", lo_pi / k - w0, hi_pi / k - w0)
    point("DSUB", Fraction(2) ** (emin + 3 * p))
    point("S3P", Fraction(2) ** (3 * p))
    point("QTR", Fraction(1, 4))
    point("GATEA", Fraction(2) ** _check_trig_gate(p, False))
    point("TQR", Fraction(2) ** (emin + p + 2))
    point("SIDE_EPS", -Fraction(1, 2 ** (p + 2)))
    bits_are("DOK", (emax - 3 * p - 2 + emax) << mw)
    bits_are("DBIG", ((emax - 1 + emax) << mw) - 1)


_INV_ROLE_CHECKS["atan2"] = _check_atan2_roles


# ---- fp32: the triple word, the core and atan (parcel M4F1) ----
#
# fp32 has no double-word core: at p = 24 a double word floors near 2^-44.7,
# short of 2^-(p+G) at Logan's G = 40, so every value that carries the bound
# has three words (the study's 2.8, docs/studies/M4-invtrig.md; the model is
# docs/studies/m4/m4tw.py, which nothing here imports): the quotient s, z =
# s^2, the polynomial's head, atan(s), the table's atan(c), pi/2 and V. This
# section is that model, instruction for instruction and in its order, on the
# Build: the core (index, numerator and denominator as expansions, the
# quotient in three words, z, the tail, the double-word and triple-word head
# steps, atan(s), the table), the reconstruction, the final through
# round-to-odd, and atan. Asin, acos and atan2 at fp32 are parcel M4F2's, in
# the section after _build_inv_core_tw. Nothing here is public: the builders and the plants are
# private tables, so that INV_NAMES, INV_FORMATS, INV_PLANTS and __all__ are
# the double word's, as they were.
#
# The steps are the model's and not M2F2's (_tw_prod, _tw_add_level1): its
# TwoProd is MUL and an FMA of the negated operand (m4tw.py:110), its sums
# are TwoSum chains and its renormalisation three Fast2Sums.

_INV_TW_BUILDERS = {}     # {name: builder(b, x)}; filled below, after the builder

# The faults of the triple word, for build(name, FP32, rnd, plant=name):
# {name: what it is}. Each acts through _act; a plant the build cannot reach
# is refused by name (_check_inv_tw_plant_fired). The first three are the
# study's (m4tw.py PLANTS_TW) that act on atan; rem0_fma is the study's 3.6,
# item 5, the first version's fault, which the model's final form does not
# carry; the others are the double word's names (INV_PLANTS), acting here
# through the builders. These ten reach atan (parcel M4F1); the section after
# _build_inv_core_tw adds asin's, acos's and atan2's (parcel M4F2). head3_short is the study's VARIANT, inside the bound on
# the lanes the study sampled (2^-3.37 Bv at the worst, MEASURED on the model),
# and is not listed.
_INV_TW_PLANTS = {
    "q2_dropped": "the quotient's third word left out: s in two words",
    "z2_dropped": "s's third word left out of z's third word",
    "head3_two": "two of the planned triple-word head steps in two words "
                 "(K3 - 2, K2 + 2)",
    "rem0_fma": "the first remainder N0 - q0 D0 by one FMA and the TwoProd "
                "error dropped: inexact when q0 is not faithful (the "
                "study's 3.6, item 5)",
    "tiny_gate_off": "no tiny path: every lane the main path's",
    "tiny_side": "the tiny path on the wrong side (away from zero, not "
                 "toward it)",
    "table_entry": "atan(3/8)'s table entry, the high word one ulp off",
    "bound_loose": "the in-lane bound 2^40 too small: Bv = 2^-(p+G+40) |V0|",
    "bound_wide": "the in-lane bound 2^22 too wide: Bv = 2^-(p+G-22) |V0|, "
                  "which makes lanes mark",
    "mark_silenced": "the mark never in the flag word",
}


def _plan_inv_tw(fmt: FpFormat, G, rho):
    """(K3, K2, D), m4tw.py's plan_tw: y_i, the Horner value from degree i,
    enters V scaled by |c_i| z^i (V >= |atan s|), and a w-word step keeps
    about 24 w - 2 bits, so y_i needs (p + G + 2) + log2(2 |c_i| z^i) bits: K3
    is the first i whose need fits two words less two bits, K3 + K2 the first
    that fits one word less two; D the first degree whose truncation
    |c_(D+1)| z^(D+1) is under 2^-(p+G+3). (3, 3, 8) at fp32, G = 40."""
    p = fmt.prec
    z = rho * rho

    def within(i, bits):
        return 2 * abs(_inv_coef(i)) * z ** i <= Fraction(2) ** (bits - (p + G + 2))
    D = 1
    while abs(_inv_coef(D + 1)) * z ** (D + 1) > Fraction(1, 2 ** (p + G + 3)):
        D += 1
    K3 = 0
    while not within(K3, 2 * p - 2):
        K3 += 1
    K23 = K3
    while not within(K23, p - 2):
        K23 += 1
    return K3, K23 - K3, D


def _inv_setup_tw(name, fmt, rnd, G, shift, plant):
    rho, _lo, _hi = inv_rho()
    b = Build(fmt, rnd, f"{name}-{fmt.name}-{sf.RND_NAMES[rnd]}")
    b.meta["plant"] = plant
    K3, K2, D = _plan_inv_tw(fmt, G, rho)
    if _act(b, "head3_two"):
        # two of the planned triple-word steps in two words; the planner keeps
        # two bits a word, so a step is margin (the study's head3-short is
        # the one-step variant, inside the bound)
        K3, K2 = K3 - 2, K2 + 2
    b.meta.update(fn=name, G=G, N=INV_N, K3=K3, K2=K2, D=D, rho=rho,
                  shift=shift, family="triple word", data=set())
    return b


# the model's closures, on the Build ----------------------------------------

def _itw_neg(b, a):
    return b.ixor(a, b.word(b.fmt.sign_mask, "SIGN"))


def _itw_prod(b, a, c):
    """(p, e) with p + e = a c exactly: MUL, and the error by FMA of the
    negated operand, negated (m4tw.py's tp)."""
    pr = b.mul(a, c)
    return pr, _itw_neg(b, b.fma(_itw_neg(b, a), c, pr))


def _itw_chain(b, terms):
    """acc, errs: the terms (None skipped) summed by TwoSums in order."""
    terms = [t for t in terms if t is not None]
    acc, errs = terms[0], []
    for t in terms[1:]:
        acc, e = b.two_sum(acc, t)
        errs.append(e)
    return acc, errs


def _itw_plain(b, terms):
    """The terms (None skipped) summed by plain adds; None for no term."""
    terms = [t for t in terms if t is not None]
    if not terms:
        return None
    acc = terms[0]
    for t in terms[1:]:
        acc = b.add(acc, t)
    return acc


def _itw_renorm(b, a, c, d):
    """Three Fast2Sums: [s0, s1, s2], or [s0, t, None] where d is None."""
    s0, t = b.fast_two_sum(a, c)
    if d is None:
        return [s0, t, None]
    s1, s2 = b.fast_two_sum(t, d)
    s0, s1 = b.fast_two_sum(s0, s1)
    return [s0, s1, s2]


def _itw_words3(b, role, value):
    """`value` as three words, each a constant of its own role."""
    return [b.const(f"{role}{i}", w)
            for i, w in enumerate(_words(b.fmt, value, 3))]


def _itw_sel3(b, a, c, cnd):
    return [b.sel(a[i], c[i], cnd) for i in range(3)]


def _inv_core_tw(b, nv, dv) -> types.SimpleNamespace:
    """The core at fp32, appended to the Build `b` (whose meta holds G, N, K3,
    K2 and D: _inv_setup_tw sets them): the phases index, num, den, quotient,
    z, tail, head2, head3, atan_s and table, from `nv` and `dv`, each a list of
    three refs (None for a word the operand does not have): atan's and atan2's
    are single words, asin's and acos's three. It computes the pieces of
    theta0 = atan(n/d) = atan(c) + atan(s), c = k/8, k = round(8 (63/64) t~),
    t~ = n0 RECIP_SEED(d0), s = (n - c d)/(d + c n) in three words, as m4tw.py
    does, instruction for instruction.

    Returns a SimpleNamespace: Tv, Av (atan(c) and atan(s), three words each:
    _itw_theta adds them), sv (s), zv, Pv, Kk, tt, c, q0, nQe (None under the
    plant rem0_fma) and rem0. The Build's probes are s0, s1, s2 (where
    present), rem0, tt, Kk, the model's, and q0, N0 and D0. The three-word branch of num and den is parcel
    M4F2's (asin, acos): atan and atan2 cannot reach it; asin and acos do."""
    try:
        N, K3, K2, D = (b.meta[k] for k in ("N", "K3", "K2", "D"))
    except KeyError as e:
        raise ValueError(f"_inv_core_tw needs a Build whose meta holds G, N, "
                         f"K3, K2 and D (_inv_setup_tw sets them): {e} is "
                         f"missing") from None
    fmt, p = b.fmt, b.fmt.prec
    kw = _inv_consts(b)
    ZERO, ONE, MAGIC = kw.ZERO, kw.ONE, kw.MAGIC

    def neg(a):
        return _itw_neg(b, a)

    def tp(a, c):
        return _itw_prod(b, a, c)

    def chain(terms):
        return _itw_chain(b, terms)

    def plain(terms):
        return _itw_plain(b, terms)

    def renorm(a, c, d):
        return _itw_renorm(b, a, c, d)

    # ---- the index -----------------------------------------------------------
    b.phase = "index"
    yd = b.recip_seed(dv[0])
    tt = b.mul(nv[0], yd)
    Kk = b.fma(tt, b.const("MSEL", _enc_exact(fmt, N * INV_BIAS)), MAGIC)
    b.meta["data"].add(("index", Kk[1]))
    Kk = b.fmin(Kk, b.const("MAGICN1", _enc_exact(
        fmt, Fraction(3, 2) * 2 ** (p - 1) + N - 1)))
    kf = b.sub(Kk, MAGIC)
    c = b.mul(kf, b.const("INVN", _enc_exact(fmt, Fraction(1, N))))
    nc = neg(c)

    # ---- N = n - c d and D = d + c n, exact expansions --------------------------
    b.phase = "num"
    P = b.mul(c, dv[0])
    nE = b.fma(nc, dv[0], P)                             # P - c d0
    N0 = b.sub(nv[0], P)                                 # exact
    if nv[1] is None:
        Nv = list(b.fast_two_sum(N0, nE)) + [None]
    else:
        # N = N0 + (nE + n1 - c d1) + (the errors, - E1, n2, - c d2): N0 exact
        # and leading but for cancellation, the level-1 terms near 2^-24 of
        # n, the level-2 near 2^-48; three words, since N is not small beside
        # n where k = 0 (the study's 3.6)
        P1, E1 = tp(c, dv[1])
        lv1, errs = chain([nE, nv[1], neg(P1)])
        lv2 = plain(errs + [neg(E1), nv[2],
                            b.mul(nc, dv[2]) if dv[2] is not None else None])
        a_, e_ = b.two_sum(N0, lv1)
        b_, c_ = b.two_sum(e_, lv2)
        a_, b_ = b.fast_two_sum(a_, b_)
        Nv = [a_, b_, None if _act(b, "num_two_words") else c_]
    b.phase = "den"
    Q = b.mul(c, nv[0])
    nF = b.fma(nc, nv[0], Q)                             # Q - c n0
    Dh, De = b.fast_two_sum(dv[0], Q)
    if nv[1] is None:
        D1, D2 = b.two_sum(De, neg(nF))
        Dv = [Dh, D1, D2]
    else:
        Q1, F1 = tp(c, nv[1])
        lv1, errs = chain([De, neg(nF), dv[1], Q1])
        lv2 = plain(errs + [F1, dv[2],
                            b.mul(c, nv[2]) if nv[2] is not None else None])
        Dv = renorm(Dh, lv1, lv2)

    # ---- s = N/D in three words -----------------------------------------------
    b.phase = "quotient"
    yr = b.recip_seed(Dv[0])
    nD0 = neg(Dv[0])
    bits = 8
    while bits < p + 8:
        e = b.fma(nD0, yr, ONE)
        yr = b.fma(yr, e, yr)
        bits *= 2
    q0 = b.mul(Nv[0], yr)
    nq0 = neg(q0)
    if _act(b, "rem0_fma"):
        # the study's first version (3.6, item 5): one FMA, exact only when q0
        # is faithful, and q0 from a single-word reciprocal can be two ulps
        # off; the TwoProd error is not kept
        nQe = None
        rem0 = b.fma(nq0, Dv[0], Nv[0])
    else:
        # N0 - q0 D0 EXACTLY, as two words: q0 D0 by TwoProd, N0 - its head
        # exact by Sterbenz
        QD = b.mul(q0, Dv[0])
        nQe = b.fma(nq0, Dv[0], QD)                      # QD - q0 D0
        rem0 = b.sub(Nv[0], QD)                          # exact
    t1 = [rem0, nQe, Nv[1]]
    t2 = [Nv[2]] if Nv[2] is not None else []
    if Dv[1] is not None:
        PP = b.mul(q0, Dv[1])
        nPE = b.fma(nq0, Dv[1], PP)                      # PP - q0 D1
        t1.append(neg(PP))
        t2.append(nPE)
    if Dv[2] is not None:
        t2.append(b.mul(nq0, Dv[2]))
    r1h, errs = chain(t1)
    r1l = plain(errs + t2)
    q1 = b.mul(r1h, yr)
    nq1 = neg(q1)
    r2 = b.fma(nq1, Dv[0], r1h)                          # exact
    if r1l is not None:
        r2 = b.add(r2, r1l)
    if Dv[1] is not None:
        r2 = b.fma(nq1, Dv[1], r2)
    q2 = None if _act(b, "q2_dropped") else b.mul(r2, yr)
    sv = renorm(q0, q1, q2)
    b.probes.update({k: v for k, v in (("s0", sv[0]), ("s1", sv[1]),
                                       ("s2", sv[2]), ("rem0", rem0),
                                       ("tt", tt), ("Kk", Kk))
                     if v is not None})
    # beside the model's: the first quotient, and the numerator's and the
    # denominator's leading words, so that the first remainder N0 - q0 D0 can
    # be recomputed from the probes in exact rationals
    b.probes.update(q0=q0, N0=Nv[0], D0=Dv[0])

    # ---- z = s^2 in three words -------------------------------------------------
    b.phase = "z"
    z0, ze = tp(sv[0], sv[0])
    p01, e01 = tp(sv[0], b.add(sv[1], sv[1]))
    l1, ea = b.two_sum(p01, ze)
    l2 = b.add(ea, e01)
    l2 = b.fma(sv[1], sv[1], l2)
    if sv[2] is not None and not _act(b, "z2_dropped"):
        l2 = b.fma(b.add(sv[0], sv[0]), sv[2], l2)
    zv = renorm(z0, l1, l2)
    nzh = neg(zv[0])
    nzl = neg(zv[1])

    # ---- atan(s)/s: the tail, K2 double-word steps, K3 triple-word steps ---------
    b.phase = "tail"
    yv = b.const(f"A_Y{D}", _enc(fmt, _inv_coef(D)))
    for k in range(D - 1, K3 + K2 - 1, -1):
        yv = b.fma(yv, zv[0], b.const(f"A_Y{k}", _enc(fmt, _inv_coef(k))))
    b.phase = "head2"
    yh, yl = yv, None
    for k in range(K3 + K2 - 1, K3 - 1, -1):
        ch, cl = _words(fmt, _inv_coef(k), 2)
        CH = b.const(f"A_CH{k}", ch)
        pp = b.mul(yh, zv[0])
        ne = b.fma(yh, nzh, pp)
        nl = b.fma(yl, nzh, ne) if yl is not None else ne
        nl = b.fma(yh, nzl, nl)
        s_, e2 = b.fast_two_sum(CH, pp)
        tt2 = b.sub(e2, nl)
        yl = b.add(tt2, b.const(f"A_CL{k}", cl)) if cl else tt2
        yh = s_
    b.phase = "head3"
    y0, y1, y2 = yh, yl, None
    for k in range(K3 - 1, -1, -1):
        cw = _words(fmt, _inv_coef(k), 3)
        C0w = b.const(f"A_W0_{k}", cw[0])
        p0, e0 = tp(y0, zv[0])
        s0_, t0 = b.fast_two_sum(C0w, p0)
        lv1 = [t0, b.const(f"A_W1_{k}", cw[1]) if cw[1] else None, e0]
        lv2 = [b.const(f"A_W2_{k}", cw[2]) if cw[2] else None]
        if y1 is not None:
            p10, e10 = tp(y1, zv[0])
            lv1.append(p10)
            lv2.append(e10)
        p01_, e01_ = tp(y0, zv[1])
        lv1.append(p01_)
        lv2.append(e01_)
        acc, errs = chain(lv1)
        lv2 = errs + lv2
        if zv[2] is not None:
            lv2.append(b.mul(y0, zv[2]))
        if y1 is not None:
            lv2.append(b.mul(y1, zv[1]))
        if y2 is not None:
            lv2.append(b.mul(y2, zv[0]))
        s2_ = plain(lv2)
        a0, a1 = b.fast_two_sum(s0_, acc)
        a1, a2 = b.fast_two_sum(a1, s2_)
        y0, y1, y2 = a0, a1, a2
    Pv = [y0, y1, y2]

    # ---- atan(s) = s P, three words ------------------------------------------------
    b.phase = "atan_s"
    A0, Ae = tp(sv[0], Pv[0])
    b1_, be1 = tp(sv[0], Pv[1])
    c1_, ce1 = tp(sv[1], Pv[0])
    l1, errs = chain([Ae, b1_, c1_])
    l2 = plain(errs + [be1, ce1,
                       b.mul(sv[0], Pv[2]) if Pv[2] is not None else None,
                       b.mul(sv[1], Pv[1]),
                       b.mul(sv[2], Pv[0]) if sv[2] is not None else None])
    Av = renorm(A0, l1, l2)

    # ---- the table, three words ------------------------------------------------------
    b.phase = "table"
    nb = N.bit_length() - 1
    bitsel = [b.iand(Kk, b.const(f"KBIT{i}", 1 << i)) for i in range(nb)]

    def tree(vals):
        level = list(vals)
        for bit in bitsel:
            level = [b.sel(level[2 * m + 1], level[2 * m], bit)
                     for m in range(len(level) // 2)]
        return level[0]
    tw = [_words(fmt, _atan_rational(Fraction(k, N)), 3) for k in range(N)]
    if _act(b, "table_entry"):
        tw[3] = (tw[3][0] + 1, tw[3][1], tw[3][2])
    Tv = [tree([b.const(f"T{i}_{k}", t[i]) for k, t in enumerate(tw)])
          for i in range(3)]
    return types.SimpleNamespace(Tv=Tv, Av=Av, sv=sv, zv=zv, Pv=Pv, Kk=Kk,
                                 tt=tt, c=c, q0=q0, nQe=nQe, rem0=rem0)


def _itw_theta(b, Tv, Av):
    """theta0 = T + A in three words (phase recon): the Fast2Sum of the
    leading words, a TwoSum chain of the rest, renormalised."""
    b.phase = "recon"
    th, te = b.fast_two_sum(Tv[0], Av[0])
    l1, errs = _itw_chain(b, [te, Tv[1], Av[1]])
    l2 = _itw_plain(b, errs + [Tv[2], Av[2]])
    return _itw_renorm(b, th, l1, l2)


def _inv_recon_tw(b, thv, Cv, sigc, sx=None):
    """-> Vv, [V0, V1, V2]. Phase recon. V = C + sigma theta0 in three words:
    `thv` and `Cv` three refs each (words, or SELECTs of words), `sigc` a
    SELECT condition (sigma negative where its magnitude is not zero), sigma
    applied as the SELECT sg of the sign word SIGN or ZERO and an IXOR of each
    word of theta0; `sx`, a sign word, XORed onto each word of V, or None
    (acos). V0 is the Fast2Sum of C0 and sigma theta0's, then a TwoSum chain
    of the rest, renormalised. Probes Vh (= V0), Vl (= V1) and V2."""
    kw = _inv_consts(b)
    b.phase = "recon"
    sg = b.sel(kw.SIGN, kw.ZERO, sigc)
    st = [b.ixor(v, sg) for v in thv]
    V0, Ve = b.fast_two_sum(Cv[0], st[0])
    l1, errs = _itw_chain(b, [Ve, Cv[1], st[1]])
    l2 = _itw_plain(b, errs + [Cv[2], st[2]])
    Vv = _itw_renorm(b, V0, l1, l2)
    if sx is not None:
        Vv = [b.ixor(v, sx) for v in Vv]
    b.probes.update(Vh=Vv[0], Vl=Vv[1], V2=Vv[2])
    return Vv


def _inv_final_tw(b, Vv, *, G, shift) -> types.SimpleNamespace:
    """-> SimpleNamespace(R, R1, R2, Bv, mk, fl). Phase final. R = rnd(V0 +
    RO(V1 + V2)), RO the round-to-odd sum (_round_to_odd_add: V1 + V2
    truncated, its last bit set where inexact); Bv = 2^-(p+G) |V0| 2^shift (the
    word BREL); R1 and R2 the roundings of V0 + RO(V1 + RD(V2 - Bv)) and V0 +
    RO(V1 + RU(V2 + Bv)); mk = R1 xor R2, not zero where the test cannot
    decide the lane; `fl` the word inexact, or inexact with the mark (bit 7)
    where mk is not zero. Probes R, R1, R2, Bv, mk."""
    fmt, p, rnd = b.fmt, b.fmt.prec, b.rnd
    kw = _inv_consts(b)
    b.phase = "final"
    lo = _round_to_odd_add(b, Vv[1], Vv[2], kw.INT1)
    Rg = b.add(Vv[0], lo, rnd)
    brel = -(p + G) + shift
    if _act(b, "bound_loose"):
        brel -= 40
    if _act(b, "bound_wide"):
        brel += 22
    Bv = b.mul(b.fabs(Vv[0]), b.const("BREL", _pow2(fmt, brel)))
    lo_dn = _round_to_odd_add(b, Vv[1], b.sub(Vv[2], Bv, RDN), kw.INT1)
    lo_up = _round_to_odd_add(b, Vv[1], b.add(Vv[2], Bv, RUP), kw.INT1)
    R1 = b.add(Vv[0], lo_dn, rnd)
    R2 = b.add(Vv[0], lo_up, rnd)
    mk = b.ixor(R1, R2)
    fl = kw.INX if _act(b, "mark_silenced") else b.sel(kw.INXM, kw.INX, mk)
    b.probes.update(R=Rg, R1=R1, R2=R2, Bv=Bv, mk=mk)
    return types.SimpleNamespace(R=Rg, R1=R1, R2=R2, Bv=Bv, mk=mk, fl=fl)


def _build_atan_tw(b, x):
    """atan(x) at fp32 (m4tw.py's build for atan): n, d = min, max of |x| and
    1 (swapped where |x| > 1) as single words, the core, theta0 forced to 0
    where |x| is infinite, C = pi/2 under the swap (three words), sigma
    negative under it, x's sign on V, the final, then the classification and
    the specials, lowest priority first: the tiny path (|x| < 2^-13 gate:
    fma(x, -2^-(p+2), x) under the attribute, with underflow where the result
    is below 2^emin), +-0, the NaNs."""
    fmt, p = b.fmt, b.fmt.prec
    G, shift = b.meta["G"], b.meta["shift"]
    kw = _inv_consts(b)
    ZERO, ONE, SIGN, ABSM = kw.ZERO, kw.ONE, kw.SIGN, kw.ABSM
    gate = trig_gates(fmt)[1]

    b.phase = "front"
    ax = b.iand(x, ABSM)
    swap = b.icmplt(ONE, ax)                             # |x| > 1
    nv = [b.sel(ONE, ax, swap), None, None]
    dv = [b.sel(ax, ONE, swap), None, None]
    sx = b.iand(x, SIGN)

    core = _inv_core_tw(b, nv, dv)

    thv = _itw_theta(b, core.Tv, core.Av)
    PIO2 = _itw_words3(b, "PIO2W", _pi() / 2)
    Z3 = [ZERO, ZERO, ZERO]
    isinf = b.cmpeq(ax, kw.INF)
    thv = _itw_sel3(b, Z3, thv, isinf)
    Cv = _itw_sel3(b, PIO2, Z3, swap)
    Vv = _inv_recon_tw(b, thv, Cv, swap, sx)

    fin = _inv_final_tw(b, Vv, G=G, shift=shift)
    bits_, fl = fin.R, fin.fl

    b.phase = "classify"
    isnan = b.icmplt(kw.INF, ax)
    issnan = b.sel(ZERO, isnan, b.iand(x, kw.QBIT))
    iszero = b.icmplt(ax, kw.INT1)
    b.phase = "special"
    tiny = ZERO if _act(b, "tiny_gate_off") else \
        b.icmplt(ax, b.const("GATE", _pow2(fmt, gate)))
    eps = Fraction(1, 2 ** (p + 2))
    away = _act(b, "tiny_side")                          # atan rounds toward 0
    tb = b.fma(x, b.const("TINY_EPS", _enc(fmt, eps if away else -eps)), x,
               b.rnd)
    if away:
        un = b.icmplt(ax, kw.MINN)                       # |x| below 2^emin
    else:
        un = b.icmplt(b.iand(tb, ABSM), kw.MINN)         # the result below
    tfl = b.sel(kw.UNFINX, kw.INX, un)
    bits_ = b.sel(tb, bits_, tiny)
    fl = b.sel(tfl, fl, tiny)
    bits_ = b.sel(x, bits_, iszero)                      # +-0, exact
    fl = b.sel(ZERO, fl, iszero)
    bits_ = b.sel(kw.QNAN, bits_, isnan)
    fl = b.sel(b.sel(kw.INVALID, ZERO, issnan), fl, isnan)
    return b.finish(bits_, fl)


_INV_TW_BUILDERS["atan"] = _build_atan_tw


def _check_inv_tw_plant_fired(b):
    """A plant of _INV_TW_PLANTS whose fault the build never reached is
    refused by name, as _check_inv_plant_fired does for the double word's."""
    plant = b.meta.get("plant")
    if plant in _INV_TW_PLANTS and plant not in b._fired:
        raise ValueError(f"plant {plant!r} does not apply to "
                         f"{b.meta['fn']} at {b.fmt.name}: the fault is not "
                         f"reached")


def _build_inv_tw(name, fmt, rnd, G, shift, plant):
    """One of _INV_TW_BUILDERS, built at fp32: as _build_inv."""
    b = _inv_setup_tw(name, fmt, rnd, G, shift, plant)
    b.inputs = ("a", "b") if name == "atan2" else ("a",)
    _INV_TW_BUILDERS[name](b, *[("in", n) for n in b.inputs])
    _check_inv_tw_plant_fired(b)
    return b


def _build_inv_core_tw(fmt: FpFormat, rnd: int = RNE, *, G=None, plant=None,
                       triple=False) -> Build:
    """The triple-word core alone, as build_inv_core is the double word's: a
    Build whose inputs are ("a", "b") = (n, d), or ("a", "b", "c", "d", "e",
    "f") = (n0, n1, n2, d0, d1, d2) with triple=True (asin's and acos's
    three-word operands, asin's and acos's), whose result is theta0's first word
    and whose flags are its second (so nothing compiles it, and Build.run()
    reads it), and whose probes th0, th1 and th2 are theta0 = T + A in three
    words, with the core's. fp32 alone."""
    if fmt.name != "fp32":
        raise ValueError(f"_build_inv_core_tw is fp32's triple word, not "
                         f"{fmt.name}'s: build_inv_core is the double word's")
    G = _inv_args("atan", fmt, rnd, plant, G)
    b = _inv_setup_tw("inv_core", fmt, rnd, G, 0, plant)
    b.inputs = ("a", "b", "c", "d", "e", "f") if triple else ("a", "b")
    r = [("in", n) for n in b.inputs]
    if triple:
        core = _inv_core_tw(b, r[0:3], r[3:6])
    else:
        core = _inv_core_tw(b, [r[0], None, None], [r[1], None, None])
    thv = _itw_theta(b, core.Tv, core.Av)
    b.probes.update(th0=thv[0], th1=thv[1])
    if thv[2] is not None:
        b.probes.update(th2=thv[2])
    _check_inv_tw_plant_fired(b)
    return b.finish(thv[0], thv[1])


# ---- fp32: asin, acos and atan2 on the triple word (parcel M4F2) ----
#
# asin, acos and atan2 at fp32 are the model's (docs/studies/m4/m4tw.py) on the
# core parcel M4F1 built, instruction for instruction and in its order. What
# they add to atan's: asin's and acos's front, u = (1 - |x|)(1 + |x|) as an
# exact expansion of the four products of two exact double words, renormalised
# to three words, and its root w in three words (phase sqrt: RSQRT_SEED and
# Newton, w0, then two corrections from exact residuals: u0 - w0^2 by TwoProd
# and Sterbenz, and r - 2 w0 w1 with w0 w1 by TwoProd); n and d in three words,
# which is the core's three-word branch; atan2's front (the prescale keyed on
# n, the quadrant), its theta0 forced, its exact-quotient rule and its
# tiny-quotient range, which is 2^(emin+2p+2) here (2^-76 at fp32; the double
# word's is 2^(emin+p+2), and is the plant range_low). The model's header
# (m4tw.py:12 and :18) says "u0 - w0^2 by FMA" and "N0 - q0 D0 exact by FMA":
# that is the first version, and the code (:203 to :205, :289 to :291) is what
# is ported.
#
# The schedule: schedule_order takes the depth-first order for all four at
# fp32 (25, 25 and 31 values live for asin, acos and atan2; the design's order
# keeps 26, 26 and 33, and the allocator places atan2's design order nowhere).
# 31 of the 32 registers leaves a caller one (the study's 2.8).
#
# Faults of the triple word added here (the table's comment above says which
# are the study's): w2_dropped, root_fma, num_two_words and range_low are the
# triple word's alone; domain_edge, acos_quadrant, prescale_d, signed_zero,
# side_rule_off, side_rule_sign, range_off and quadrant are the double word's
# names, acting where the triple word has the same instructions. Not at fp32:
# u_low_dropped and sqrt_product, because the triple word forms u as the four
# products of two exact double words and has no "1 - RN(x^2)" to plant.

_INV_TW_PLANTS.update({
    "w2_dropped": "the root's third word left out: w in two words (the "
                  "study's w2-dropped; asin and acos)",
    "root_fma": "the root's residual u0 - w0^2 by one FMA and the TwoProd "
                "error dropped: inexact when w0 is not faithful (the "
                "study's 3.6, item 5; asin and acos)",
    "num_two_words": "the numerator N = n - c d cut to two words (the "
                     "study's 3.6, item 5's first version; asin and acos)",
    "range_low": "the tiny-quotient range at the double word's edge "
                 "2^(emin+p+2), not 2^(emin+2p+2) (the study's range-low; "
                 "atan2)",
    "domain_edge": "|x| > 1 tested as |x| >= 1: +-1 refused (asin and acos)",
    "acos_quadrant": "acos's C and sigma with x's sign ignored, as if x were "
                     "not negative: acos(-x) answered as acos(|x|)",
    "prescale_d": "the 2^3p prescale keyed on d, as first designed (send-back "
                  "1): a tiny n under a large d keeps an inexact remainder",
    "signed_zero": "atan2(+-0, -0) answered +-0, not +-pi: C from x's sign "
                   "only where x is not zero",
    "side_rule_off": "the exact-quotient rule not applied in-lane",
    "side_rule_sign": "the exact-quotient rule's FMA rounded away from zero, "
                      "not toward it",
    "range_off": "the tiny-quotient range not marked",
    "quadrant": "sigma from the swap alone: x's sign ignored",
})


def _asin_acos_front_tw(b, x):
    """The front asin and acos share at fp32 (m4tw.py :174 to :226): |x|, its
    negation; phase sqrt: both factors of u = (1 - |x|)(1 + |x|) exact by
    Fast2Sum, u as the expansion of their four products (TwoProd for three,
    one MUL), renormalised to three words; RSQRT_SEED of u0 kept off zero by
    the MAX with TINYU = 2^(emin+2p), Newton y <- y + (y/2)(1 - u y^2) until 8
    bits doubled reach p + 8, w0 = u0 y; u0 - w0^2 EXACTLY (w0^2 by TwoProd,
    u0 less its head exact by Sterbenz: one FMA is exact only for a faithful
    w0, the study's 3.6, item 5), w1 = it times y/2, then r - 2 w0 w1 - w1^2
    (w0 w1 by TwoProd, exact by Sterbenz), w2, renormalised; the swap |x| > w;
    n and d as three words (n the lesser); x's sign; for acos xneg; then the
    core on them. Plants: root_fma (u0 - w0^2 by one FMA, the TwoProd error
    dropped), w2_dropped. Probes: w0, w1, w2 (the model's, renormalised) and,
    beside them, u0, wq (w0 before the renormalisation) and W2 (w0^2's head,
    not under root_fma). -> SimpleNamespace(ax, swap, sx, xneg, core)."""
    fmt, p = b.fmt, b.fmt.prec
    kw = _inv_consts(b)
    ZERO, ONE, SIGN, ABSM = kw.ZERO, kw.ONE, kw.SIGN, kw.ABSM

    def neg(a):
        return _itw_neg(b, a)

    def tp(a, c):
        return _itw_prod(b, a, c)
    b.phase = "front"
    ax = b.iand(x, ABSM)
    nax = neg(ax)

    # ---- w = sqrt(u), u = (1 - |x|)(1 + |x|), in three words -------------------
    b.phase = "sqrt"
    a1, a1l = b.fast_two_sum(ONE, nax)                   # 1 >= |x|
    b1, b1l = b.fast_two_sum(ONE, ax)
    p0, e0 = tp(a1, b1)
    p1, e1 = tp(a1, b1l)
    p2, e2 = tp(a1l, b1)
    q3 = b.mul(a1l, b1l)
    l1, errs = _itw_chain(b, [e0, p1, p2])
    l2 = _itw_plain(b, errs + [e1, e2, q3])
    u = _itw_renorm(b, p0, l1, l2)
    uc = b.fmax(u[0], b.const("TINYU", _pow2(fmt, fmt.emin + 2 * p)))
    yq = b.ins(sf.OP_RSQRT_SEED, (uc,))
    nuc = neg(uc)
    HALF = b.const("HALF", _pow2(fmt, -1))
    bits = 8
    while bits < p + 8:
        h = b.mul(nuc, yq)
        e = b.fma(h, yq, ONE)
        yq = b.fma(b.mul(yq, HALF), e, yq)
        bits *= 2
    hy = b.mul(yq, HALF)                                 # 1/(2 sqrt u)
    w0 = b.mul(u[0], yq)
    if _act(b, "root_fma"):
        # the study's first version (3.6, item 5): one FMA, exact only when w0
        # is faithful; the TwoProd error is not kept
        r = b.fma(neg(w0), w0, u[0])
        rh, errs = _itw_chain(b, [r, u[1]])
    else:
        W2, W2e = tp(w0, w0)
        r = b.sub(u[0], W2)                              # exact
        rh, errs = _itw_chain(b, [r, neg(W2e), u[1]])
        b.probes.update(W2=W2)
    rl = _itw_plain(b, errs + [u[2]])
    w1 = b.mul(rh, hy)
    P, Pe = tp(w0, w1)
    r2 = b.sub(rh, b.add(P, P))
    r2 = b.sub(r2, b.add(Pe, Pe))
    if rl is not None:
        r2 = b.add(r2, rl)
    r2 = b.fma(neg(w1), w1, r2)
    w2 = None if _act(b, "w2_dropped") else b.mul(r2, hy)
    wv_ = _itw_renorm(b, w0, w1, w2)
    b.probes.update({k: v for k, v in (("w0", wv_[0]), ("w1", wv_[1]),
                                       ("w2", wv_[2])) if v is not None})
    b.probes.update(u0=u[0], wq=w0)

    # ---- n <= d: |x| and w, the lesser first --------------------------------------
    b.phase = "front"
    swap = b.icmplt(wv_[0], ax)                          # |x| > w
    nv = [b.sel(wv_[0], ax, swap), b.sel(wv_[1], ZERO, swap),
          b.sel(wv_[2], ZERO, swap) if wv_[2] is not None else None]
    dv = [b.sel(ax, wv_[0], swap), b.sel(ZERO, wv_[1], swap),
          b.sel(ZERO, wv_[2], swap) if wv_[2] is not None else None]
    sx = b.iand(x, SIGN)
    xneg = b.icmplt(ABSM, x) if b.meta["fn"] == "acos" else None
    core = _inv_core_tw(b, nv, dv)
    return types.SimpleNamespace(ax=ax, swap=swap, sx=sx, xneg=xneg,
                                 core=core)


def _asin_acos_special_tw(b, x, ax, bits_, fl):
    """The classification and the specials asin and acos share at fp32
    (m4tw.py :494 to :521), lowest priority first: asin's tiny path (|x| below
    its gate: fma(x, +2^-(p+2), x) under the attribute, away from zero, with
    underflow where |x| is below 2^emin) and +-0, acos(+1) = +0, |x| > 1 (the
    quiet NaN, invalid), the NaNs. -> (bits, flag word)."""
    fmt, p, fn = b.fmt, b.fmt.prec, b.meta["fn"]
    kw = _inv_consts(b)
    ZERO, ONE, ABSM = kw.ZERO, kw.ONE, kw.ABSM
    b.phase = "classify"
    isnan = b.icmplt(kw.INF, ax)
    issnan = b.sel(ZERO, isnan, b.iand(x, kw.QBIT))
    iszero = b.icmplt(ax, kw.INT1)
    b.phase = "special"
    if fn == "asin":
        gate = trig_gates(fmt)[0]
        tiny = ZERO if _act(b, "tiny_gate_off") else \
            b.icmplt(ax, b.const("GATE", _pow2(fmt, gate)))
        eps = Fraction(1, 2 ** (p + 2))
        away = not _act(b, "tiny_side")                  # asin rounds away
        tb = b.fma(x, b.const("TINY_EPS", _enc(fmt, eps if away else -eps)),
                   x, b.rnd)
        if away:
            un = b.icmplt(ax, kw.MINN)                   # |x| below 2^emin
        else:
            un = b.icmplt(b.iand(tb, ABSM), kw.MINN)     # the result below
        tfl = b.sel(kw.UNFINX, kw.INX, un)
        bits_ = b.sel(tb, bits_, tiny)
        fl = b.sel(tfl, fl, tiny)
        bits_ = b.sel(x, bits_, iszero)                  # +-0, exact
        fl = b.sel(ZERO, fl, iszero)
    else:
        isone = b.cmpeq(x, ONE)                          # acos(1) = +0, exact
        bits_ = b.sel(ZERO, bits_, isone)
        fl = b.sel(ZERO, fl, isone)
    onem = b.const("ONEM", sf.one_bits(fmt) - 1) \
        if _act(b, "domain_edge") else ONE
    edge = b.icmplt(onem, ax)
    bits_ = b.sel(kw.QNAN, bits_, edge)                  # |x| > 1: invalid
    fl = b.sel(kw.INVALID, fl, edge)
    bits_ = b.sel(kw.QNAN, bits_, isnan)
    fl = b.sel(b.sel(kw.INVALID, ZERO, issnan), fl, isnan)
    return bits_, fl


def _build_asin_tw(b, x):
    """asin(x) at fp32 (m4tw.py's build for asin): n, d = the lesser and the
    greater of |x| and w = sqrt((1 - |x|)(1 + |x|)) in three words (the
    front), the core, C = pi/2 under the swap (|x| > w) in three words, sigma
    negative under it, x's sign on V, the final, then the classification and
    the specials (_asin_acos_special_tw). +-1 are main-path lanes (w = 0).
    Plants beside the core's: w2_dropped, root_fma, num_two_words,
    domain_edge, tiny_gate_off, tiny_side."""
    kw = _inv_consts(b)
    G, shift = b.meta["G"], b.meta["shift"]
    fr = _asin_acos_front_tw(b, x)
    thv = _itw_theta(b, fr.core.Tv, fr.core.Av)
    PIO2 = _itw_words3(b, "PIO2W", _pi() / 2)
    Z3 = [kw.ZERO, kw.ZERO, kw.ZERO]
    Cv = _itw_sel3(b, PIO2, Z3, fr.swap)
    Vv = _inv_recon_tw(b, thv, Cv, fr.swap, fr.sx)
    fin = _inv_final_tw(b, Vv, G=G, shift=shift)
    bits_, fl = _asin_acos_special_tw(b, x, fr.ax, fin.R, fin.fl)
    return b.finish(bits_, fl)


def _build_acos_tw(b, x):
    """acos(x) at fp32: the same front and core as asin's, C = 0 or pi by x's
    sign under the swap (pi where x < 0), else pi/2, in three words, sigma =
    (not swap) xor (x < 0), no sign on V; then acos(+1) = +0, |x| > 1 and the
    NaNs. Plants beside the core's: w2_dropped, root_fma, num_two_words,
    domain_edge, acos_quadrant (x's sign ignored in C and sigma)."""
    kw = _inv_consts(b)
    ZERO, ONE = kw.ZERO, kw.ONE
    G, shift = b.meta["G"], b.meta["shift"]
    fr = _asin_acos_front_tw(b, x)
    thv = _itw_theta(b, fr.core.Tv, fr.core.Av)
    PIO2 = _itw_words3(b, "PIO2W", _pi() / 2)
    PI = _itw_words3(b, "PIW", _pi())
    Z3 = [ZERO, ZERO, ZERO]
    if _act(b, "acos_quadrant"):
        Cv = _itw_sel3(b, Z3, PIO2, fr.swap)
        sigc = b.sel(ZERO, ONE, fr.swap)
    else:
        Cv = _itw_sel3(b, _itw_sel3(b, PI, Z3, fr.xneg), PIO2, fr.swap)
        sigc = b.ixor(b.sel(ZERO, ONE, fr.swap), fr.xneg)
    Vv = _inv_recon_tw(b, thv, Cv, sigc, None)
    fin = _inv_final_tw(b, Vv, G=G, shift=shift)
    bits_, fl = _asin_acos_special_tw(b, x, fr.ax, fin.R, fin.fl)
    return b.finish(bits_, fl)


def _build_atan2_tw(b, y, x):
    """atan2(y, x) at fp32, y first (m4tw.py's build for atan2, :146 to :166,
    :426 to :434, :466 to :493): n, d = min, max of |y| and |x| (swapped where
    |y| > |x|) as single words, both scaled by 2^3p where n is below
    2^(emin+3p) (and d is not past 2^(emax-3p-2)) so that the remainders
    are exact (keyed on n; the plant prescale_d keys it on d, the first
    design), both by 2^-2 where d is past 2^(emax-1); the core; theta0 forced
    to 0 where either operand is infinite or zero and to pi/4 where both are
    infinite; C = pi/2 under the swap, else pi where x's sign bit is set, else
    0 (three words each); sigma negative where swap differs from x's sign; y's
    sign on V. Then the specials, lowest priority first: the exact-quotient
    rule (x's sign bit clear, |y| <= |x|, k = 0, both remainders zero, q0
    below atan's gate: fma(ss, -2^-(p+2), ss) under the attribute, inexact),
    the tiny-quotient range (the same two conditions, t~ below 2^(emin+2p+2),
    2^-76 at fp32: the mark, the bits left), 9.2.1's zeros, the NaNs. Plants
    beside the core's: prescale_d, signed_zero, quadrant, side_rule_off,
    side_rule_sign, range_off, range_low."""
    fmt, p = b.fmt, b.fmt.prec
    G, shift = b.meta["G"], b.meta["shift"]
    kw = _inv_consts(b)
    ZERO, ONE, SIGN, ABSM = kw.ZERO, kw.ONE, kw.SIGN, kw.ABSM
    INF, INT1, QBIT = kw.INF, kw.INT1, kw.QBIT
    ga = trig_gates(fmt)[1]                # atan's gate, the rule's ga

    # ---- the front: n <= d, the prescales, the quadrant's conditions ---------
    b.phase = "front"
    ay, ax = b.iand(y, ABSM), b.iand(x, ABSM)
    swap = b.icmplt(ax, ay)                              # |y| > |x|
    n0, d0 = b.sel(ax, ay, swap), b.sel(ay, ax, swap)
    # keyed on n (send-back 1): the remainders are about 2^-p n and 2^-2p n,
    # exact only while n >= 2^(emin+2p+1)
    DSUB = b.const("DSUB", _pow2(fmt, fmt.emin + 3 * p))
    if _act(b, "prescale_d"):
        dsub = b.icmplt(d0, DSUB)
    else:
        nsub = b.icmplt(n0, DSUB)
        dok = b.icmplt(d0, b.const("DOK", _pow2(fmt, fmt.emax - 3 * p - 2)))
        dsub = b.sel(dok, ZERO, nsub)
    S3P = b.const("S3P", _pow2(fmt, 3 * p))
    n1 = b.sel(b.mul(n0, S3P), n0, dsub)
    d1 = b.sel(b.mul(d0, S3P), d0, dsub)
    dbig = b.icmplt(b.const("DBIG", _pow2(fmt, fmt.emax - 1) - 1), d0)
    QTR = b.const("QTR", _pow2(fmt, -2))
    nv = [b.sel(b.mul(n1, QTR), n1, dbig), None, None]
    dv = [b.sel(b.mul(d1, QTR), d1, dbig), None, None]
    xneg = b.icmplt(ABSM, x)                             # x's sign bit set
    sx = b.iand(y, SIGN)                                 # the result's sign

    core = _inv_core_tw(b, nv, dv)

    # ---- theta0 forced, C and sigma, V = C + sigma theta0 --------------------
    thv = _itw_theta(b, core.Tv, core.Av)
    PIO2 = _itw_words3(b, "PIO2W", _pi() / 2)
    PI = _itw_words3(b, "PIW", _pi())
    PIO4 = _itw_words3(b, "PIO4W", _pi() / 4)
    Z3 = [ZERO, ZERO, ZERO]
    yinf, xinf = b.cmpeq(ay, INF), b.cmpeq(ax, INF)
    yzero, xzero = b.icmplt(ay, INT1), b.icmplt(ax, INT1)
    s0z = b.sel(ONE, b.sel(ONE, b.sel(ONE, xzero, yzero), xinf), yinf)
    both = b.sel(xinf, ZERO, yinf)
    thv = _itw_sel3(b, Z3, thv, s0z)
    thv = _itw_sel3(b, PIO4, thv, both)
    xc = b.sel(ZERO, xneg, xzero) if _act(b, "signed_zero") else xneg
    Cv = _itw_sel3(b, PIO2, _itw_sel3(b, PI, Z3, xc), swap)
    sigc = swap if _act(b, "quadrant") else b.ixor(swap, xneg)
    Vv = _inv_recon_tw(b, thv, Cv, sigc, sx)

    # ---- the final rounding and the in-lane test ----------------------------------
    fin = _inv_final_tw(b, Vv, G=G, shift=shift)
    bits_, fl = fin.R, fin.fl

    # ---- the specials, lowest priority first --------------------------------------
    b.phase = "special"
    c0 = b.sel(ZERO, b.sel(ZERO, ONE, xneg), swap)       # x > 0 and not swap
    kz = b.cmpeq(core.Kk, kw.MAGIC)
    if core.nQe is None:
        # under the plant rem0_fma the remainder is one FMA, with no error
        # word (nQe is None): the rule asks rem0 alone
        ex = b.cmpeq(core.rem0, ZERO)
    else:
        ex = b.sel(b.cmpeq(core.nQe, ZERO), ZERO, b.cmpeq(core.rem0, ZERO))
    small = b.icmplt(core.q0, b.const("GATEA", _pow2(fmt, ga)))
    side = b.sel(b.sel(b.sel(small, ZERO, ex), ZERO, kz), ZERO, c0)
    ss = b.ixor(core.q0, sx)
    eps = Fraction(1, 2 ** (p + 2))
    tb = b.fma(ss, b.const("SIDE_EPS", _enc(
        fmt, eps if _act(b, "side_rule_sign") else -eps)), ss, b.rnd)
    if not _act(b, "side_rule_off"):
        bits_ = b.sel(tb, bits_, side)
        fl = b.sel(kw.INX, fl, side)
    if not _act(b, "range_off"):
        # the tiny-quotient range, marked: below 2^(emin+2p+2) the third words
        # of s and V fall under the subnormal grid and Bv under minSub's
        # neighbourhood, so three words keep only two (send-back 1; the
        # double word's 2^(emin+p+2) is the plant range_low)
        tqr = fmt.emin + (p if _act(b, "range_low") else 2 * p) + 2
        rmk = b.sel(b.icmplt(core.tt, b.const("TQR", _pow2(fmt, tqr))),
                    ZERO, c0)
        fl = b.sel(kw.INXM, fl, rmk)
    zres = b.sel(ZERO, b.sel(ONE, b.sel(b.sel(ZERO, ONE, yinf), ZERO, xinf),
                             yzero), xneg)
    bits_ = b.sel(sx, bits_, zres)
    fl = b.sel(ZERO, fl, zres)
    ynan, xnan = b.icmplt(INF, ay), b.icmplt(INF, ax)
    ysn = b.sel(ZERO, ynan, b.iand(y, QBIT))
    xsn = b.sel(ZERO, xnan, b.iand(x, QBIT))
    anynan = b.sel(ONE, xnan, ynan)
    anysn = b.sel(ONE, xsn, ysn)
    bits_ = b.sel(kw.QNAN, bits_, anynan)
    fl = b.sel(b.sel(kw.INVALID, ZERO, anysn), fl, anynan)
    return b.finish(bits_, fl)


_INV_TW_BUILDERS["asin"] = _build_asin_tw
_INV_TW_BUILDERS["acos"] = _build_acos_tw
_INV_TW_BUILDERS["atan2"] = _build_atan2_tw


# the role checks of the three, registered where _check_inv_tw_build asks
# (atan's are inline there): {name: check(b, tag, verify, point, bits_are,
# lo_pi, hi_pi)}. Each word is derived again in its own form, from the IEEE
# fields and p, not from fmt.emin or the generator.

def _no_roles(*_args):
    """The role check of a routine with none beyond the shared ones."""


def _tw_words_exact(verify, roles, lo, hi):
    """Each role the nearest to what the words before leave of [lo, hi]."""
    rest_lo, rest_hi = lo, hi
    for role in roles:
        w = verify(role, "rn", rest_lo, rest_hi)
        rest_lo, rest_hi = rest_lo - w, rest_hi - w


def _tw_emin(b):
    ew, _mw = _TRIG_FIELDS[b.fmt.name]
    return 2 - 2 ** (ew - 1)


def _check_asin_acos_tw_common(b, point):
    """TINYU = 2^(emin+2p) and HALF."""
    point("TINYU", Fraction(2) ** (_tw_emin(b) + 2 * b.fmt.prec))
    point("HALF", Fraction(1, 2))


def _check_asin_tw_roles(b, tag, verify, point, bits_are, lo_pi, hi_pi):
    p = b.fmt.prec
    _check_asin_acos_tw_common(b, point)
    point("GATE", Fraction(2) ** _check_trig_gate(p, True))
    point("TINY_EPS", Fraction(1, 2 ** (p + 2)))


def _check_acos_tw_roles(b, tag, verify, point, bits_are, lo_pi, hi_pi):
    _check_asin_acos_tw_common(b, point)
    _tw_words_exact(verify, [f"PIW{i}" for i in range(3)], lo_pi, hi_pi)


def _check_atan2_tw_roles(b, tag, verify, point, bits_are, lo_pi, hi_pi):
    """atan2's words beyond the shared ones: pi and pi/4 in three words each
    against Machin's enclosure; the powers of two (2^(emin+3p), 2^3p, 2^-2,
    atan's gate, 2^(emin+2p+2) = 2^-76 at fp32, -2^-(p+2)) as exact points;
    DOK and DBIG as integers."""
    fmt, p = b.fmt, b.fmt.prec
    ew, mw = _TRIG_FIELDS[fmt.name]
    emax = 2 ** (ew - 1) - 1
    emin = _tw_emin(b)
    _tw_words_exact(verify, [f"PIW{i}" for i in range(3)], lo_pi, hi_pi)
    _tw_words_exact(verify, [f"PIO4W{i}" for i in range(3)], lo_pi / 4,
                    hi_pi / 4)
    point("DSUB", Fraction(2) ** (emin + 3 * p))
    point("S3P", Fraction(2) ** (3 * p))
    point("QTR", Fraction(1, 4))
    point("GATEA", Fraction(2) ** _check_trig_gate(p, False))
    point("TQR", Fraction(2) ** (emin + 2 * p + 2))
    point("SIDE_EPS", -Fraction(1, 2 ** (p + 2)))
    bits_are("DOK", (emax - 3 * p - 2 + emax) << mw)
    bits_are("DBIG", ((emax - 1 + emax) << mw) - 1)


_INV_TW_ROLE_CHECKS = {"asin": _check_asin_tw_roles,
                       "acos": _check_acos_tw_roles,
                       "atan2": _check_atan2_tw_roles}


# ---- fp32: the triple word's constants, checked ------------------------------
#
# _check_inv_tw_constants asks the BUILT fragment's words, by role, of
# enclosures that share nothing with the generator or with mpmath, as
# check_inv_constants does for the double word's:
#
#   pi/2           Machin's formula in integers (_check_pi): THREE words, each
#                  the nearest to what the ones before leave
#   atan(k/8)      the alternating series in integers (_check_atan_rational),
#                  k = 1 to 7: three words; atan(0) three zeros; beside them
#                  the identity atan(7/8) + atan(1/15) = pi/4
#   (-1)^k/(2k+1) exact: the tail's words nearest; the double-word steps' two
#                  words and the triple-word steps' three, each nearest to the
#                  rest and a word of zero not held
#   (K3, K2, D)    again, in another form (the thresholds as powers of two of
#                  2|c_i| z^i, not the model's bit counts), and rho from the
#                  cells re-derived in exact rationals (_check_inv_plan's)
#   the index      MAGIC, 8 (63/64), MAGIC + 7, 1/8 and the three bit masks
#   the rest       the gate (-13), -2^-(p+2), BREL = 2^-(p+G) (64), the flag
#                  words, the integers from the IEEE fields: exact
#
# A role the check does not ask for is a finding ("derived but not checked"),
# and so is a word the fragment holds that has none.

def _check_inv_tw_plan(fmt: FpFormat, G):
    """((K3, K2, D), rho) again: rho from the cells re-derived in exact
    rationals (_check_inv_plan's), D the first degree whose truncation
    |c_(D+1)| z^(D+1) is within 2^-(p+G+3); K3 the first i with 2 |c_i| z^i
    within 2^(p-G-4) (a triple-word step then keeps its 2p - 2 bits), K3 + K2
    the first i from K3 with 2 |c_i| z^i within 2^-(G+4) (a double-word step
    keeps p - 2): the model's bit-count form, written as the powers they
    are."""
    p = fmt.prec
    (_k, _d), rho = _check_inv_plan(fmt, G)
    z = rho * rho

    def term(i):
        return Fraction(2, 2 * i + 1) * z ** i
    D = next(d for d in range(1, 800)
             if Fraction(1, 2 * d + 3) * z ** (d + 1)
             <= Fraction(1, 2 ** (p + G + 3)))
    K3 = next(i for i in range(400) if term(i) <= Fraction(2) ** (p - G - 4))
    K23 = next(i for i in range(K3, 400)
               if term(i) <= Fraction(1, 2 ** (G + 4)))
    return (K3, K23 - K3, D), rho


def _check_inv_tw_build(b: Build, findings):
    """Every derived constant of one built fp32 inverse routine (or core)
    against its independent derivation, by role. -> constants checked."""
    fmt, p, W = b.fmt, b.fmt.prec, b.fmt.width
    fn, G = b.meta["fn"], b.meta["G"]
    ew, mw = _TRIG_FIELDS[fmt.name]
    tag, verify, point, seen, count = _verifier(b, findings)

    def bits_are(role, want):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            return
        count[0] += 1
        got = b.words[b.roles[role][1]]
        if got != want:
            findings.append(f"{tag} {role}: {got:#x} is not {want:#x}")

    def words_of_exact(roles, lo, hi):
        """Each role the nearest to what the words before leave of [lo, hi]; a
        role after the value is used up is not held."""
        rest_lo, rest_hi = lo, hi
        for i, role in enumerate(roles):
            if i == 0 or rest_lo != 0 or rest_hi != 0:
                w = verify(role, "rn", rest_lo, rest_hi)
                rest_lo, rest_hi = rest_lo - w, rest_hi - w
            else:
                seen.add(role)
                if role in b.roles:
                    findings.append(f"{tag}: {role} is held, but the "
                                    f"constant is used up by the words "
                                    f"before it")

    lo_pi, hi_pi = _check_pi(_PI_CHECK_BITS)
    plan, rho = _check_inv_tw_plan(fmt, G)
    held = (b.meta["K3"], b.meta["K2"], b.meta["D"])
    if held != plan:
        findings.append(f"{tag}: the plan (K3, K2, D) {held} is not the "
                        f"re-derived {plan}")
    if b.meta["rho"] != rho:
        findings.append(f"{tag}: rho = {float(b.meta['rho']):.9g} is not the "
                        f"cells' re-derived {float(rho):.9g}")
    K3, K2, D = plan
    coef = _inv_coef_check
    for k in range(K3 + K2, D + 1):
        verify(f"A_Y{k}", "rn", coef(k), coef(k))
    for k in range(K3, K3 + K2):
        words_of_exact((f"A_CH{k}", f"A_CL{k}"), coef(k), coef(k))
    for k in range(K3):
        words_of_exact(tuple(f"A_W{i}_{k}" for i in range(3)),
                       coef(k), coef(k))
    # the table: atan(k/8) in three words, from the series in integers
    for k in range(8):
        if k == 0:
            for i in range(3):
                point(f"T{i}_0", 0)
            continue
        lo, hi = _check_atan_rational(k, 8, _INV_CHECK_BITS)
        if _enc(fmt, lo) != _enc(fmt, hi):
            seen.update(f"T{i}_{k}" for i in range(3))
            findings.append(f"{tag} T0_{k}: undecidable: the enclosure of "
                            f"atan({k}/8) straddles a rounding boundary")
            continue
        words_of_exact(tuple(f"T{i}_{k}" for i in range(3)), lo, hi)
    # pi/2 in three words
    words_of_exact(tuple(f"PIO2W{i}" for i in range(3)), lo_pi / 2, hi_pi / 2)
    # the index's words
    point("MAGIC", Fraction(3, 2) * Fraction(2) ** (p - 1))
    point("MSEL", Fraction(8 * 63, 64))
    point("MAGICN1", Fraction(3, 2) * Fraction(2) ** (p - 1) + 7)
    point("INVN", Fraction(1, 8))
    for i in range(3):
        bits_are(f"KBIT{i}", 1 << i)
    # the words of the specials and the final
    point("ZERO", 0)
    point("ONE", 1)
    bits_are("SIGN", 1 << (W - 1))
    bits_are("INF", ((1 << ew) - 1) << mw)
    bits_are("QNAN", (((1 << ew) - 1) << mw) | (1 << (mw - 1)))
    bits_are("ABSM", (1 << (W - 1)) - 1)
    bits_are("QBIT", 1 << (mw - 1))
    bits_are("INT1", 1)
    point("MINN", Fraction(2) ** (2 - 2 ** (ew - 1)))
    for role in ("FL_INVALID", "FL_INEXACT", "FL_INEXACT_MARK",
                 "FL_UNDER_INEXACT"):
        bits_are(role, _TRIG_FLAG_WORDS[role])
    if fn == "atan":
        point("GATE", Fraction(2) ** _check_trig_gate(p, False))
        point("TINY_EPS", -Fraction(1, 2 ** (p + 2)))
    _INV_TW_ROLE_CHECKS.get(fn, _no_roles)(b, tag, verify, point, bits_are, lo_pi, hi_pi)
    if fn != "inv_core":
        point("BREL", Fraction(2) ** (-(p + G) + b.meta["shift"]))
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    used = {s[1] for i in b.live_indices() for s in b.body[i][2]
            if s[0] == "w"}
    nameless = sorted(n for n in used - {ref[1] for ref in b.roles.values()})
    if nameless:
        findings.append(f"{tag}: words the fragment holds with no role: "
                        f"{[(n, hex(b.words[n])) for n in nameless]}")
    return count[0]


def _check_inv_tw_constants(builder=None, attrs=sf.RND_MODES, names=None):
    """(lines, findings): re-derive every derived constant of every fp32
    inverse routine built (_INV_TW_BUILDERS) at each of `attrs` and compare,
    by role (the section's comment above); then pi/4 = atan(7/8) + atan(1/15)
    and the seed's premise at fp32. `builder(name, fmt, rnd)` is build, or a
    faulted one for a test. `lines` say what was checked; `findings` are the
    differences, named by fragment and word, empty when none."""
    builder = builder or build
    names = tuple(_INV_TW_BUILDERS) if names is None else tuple(names)
    lines, findings = [], []
    a7, b7 = _check_atan_rational(7, 8, _INV_CHECK_BITS)
    a1, b1 = _check_atan_rational(1, 15, _INV_CHECK_BITS)
    lo_pi, hi_pi = _check_pi(_PI_CHECK_BITS)
    if a7 + a1 <= hi_pi / 4 and lo_pi / 4 <= b7 + b1:
        lines.append("atan(7/8) + atan(1/15) = pi/4: the enclosure of the "
                     "series' sum and Machin's enclosure of pi/4 overlap")
    else:
        findings.append("atan(7/8) + atan(1/15) = pi/4: the enclosures of the "
                        "series and of Machin's formula do not overlap")
    out, worst = _check_inv_seed(FP32)
    findings.extend(f"seed: {s}" for s in out)
    lines.append(f"RECIP_SEED at fp32: all 512 cells at both ends, "
                 f"|seed d - 1| <= {float(worst):.6g}, within EPS_T less "
                 f"2^-(p-1)")
    for name in names:
        n_const = 0
        for rnd in attrs:
            b = builder(name, FP32, rnd)
            n_const += _check_inv_tw_build(b, findings)
        m = b.meta
        lines.append(
            f"{name} fp32 (triple word): G = {m['G']}, plan (K3, K2, D) = "
            f"{(m['K3'], m['K2'], m['D'])}: {n_const} derived constants in "
            f"{len(attrs)} fragments, each the rounding its rule gives for an "
            f"enclosure of the true number (Machin's formula and the "
            f"arctangent series in integers), the plan re-derived from the "
            f"cells, the integers from the IEEE fields")
    return lines, findings



# ---- pow and powr: the core of the pow family (parcel M3G1) -------------------
#
# M3's design is docs/studies/M3-pow.md and Logan's answers of 2026-11-19
# (docs/ROADMAP.md, "Logan's answers on M3's study"). Every function of the
# family is
#
#     result = sign 2^t,    t = Y log2 |X|,
#
# carried as a double word at fp64, fp128 and fp256: the logarithm is M1's log2
# (_log_reduce, _table, the polynomial, 1/ln 2 in two words) planned at a larger
# guard GL, t = Y L is TwoProd and two FMAs, and 2^t is M1's exp2 with a
# double-word argument (_table, _scale, the polynomial). pow and powr differ
# from each other only in the sign, the integrality of y and their tables of
# specials. This parcel builds the one core (pow_core) and with it pow and powr,
# the first two whole functions; parcel M3G2 (pown, rootn, compound) builds its
# front ends on the same core at the anchor below, parcel M3F1 (fp32, the triple
# word) its own section at the second. The construction IS the study's model
# (docs/studies/m3/m3pow.py :239 to :730), ported instruction for instruction
# and in its order; nothing here imports it, and the port is held to it in the
# parcel's VALIDATION entry.
#
# No phase is new: PHASE_ORDER holds every phase the model uses.

# the pow family's formats: fp32 is the triple word, parcel M3F1's
POW_FORMATS = (FP64, FP128, FP256)

# The most values a pow-family routine may keep live at once, by function and
# format (the plan's values; the study's 5.1): pow 30; powr 23 at fp64, 22 at
# fp128 and fp256; pown 21, rootn 19, compound 22; fp32's two are written
# below, beside the triple word's. One row each: invariants() holds a
# pow-family fragment to its own row and falls back to no other. The table is
# routines.LIVE_CAP's five rows since M3's build (parcel M3C): routines.py
# names the five among its twenty routines, one statement per routine, and
# this is a VIEW of those rows - the same dicts, under the name this module's
# tests have always read - so a cap is stated once and the two cannot part
# (as TRIG_LIVE_CAP's and INV_LIVE_CAP's are).
POW_LIVE_CAP = {name: routines.LIVE_CAP[name] for name in POW_NAMES}

# who builds what: a name of POW_NAMES in neither _POW_BUILDERS nor
# _POW_N_BUILDERS is refused by name, saying whose it is (at fp64, fp128 and
# fp256 all five are built, since parcel M3G2)
_POW_PARCEL = {"pow": "M3G1", "powr": "M3G1", "pown": "M3G2",
               "rootn": "M3G2", "compound": "M3G2"}

# Faults, for the tests: build("pow", fmt, rnd, plant=name) and
# build_pow_core(fmt, plant=name). {name: what it is}. The study's table is
# docs/studies/m3/plants.py's (section 8); the last six are this parcel's own
# (a fault each of the constants' check, of seq's, and of the shape, and
# log_short, which the study lists with its budget plants and which the direct
# bound sees). A plant
# the build never reaches (a fault of powr's in pow) is refused by name,
# _check_pow_plant_fired. The harness (python/tests/mathlib_pow_harness.py) and
# test_mathlib_pow.py's PLANTED say which check each is red in. M3G2 assigns its
# own keys at its anchor, below; the budget's two (bound_tight, zone_bound_off)
# are parcel M3G3's, in a table of their own (_POW_BUDGET_PLANTS, after M3G2's
# POW_PLANTS.update) with their rows in test_mathlib_pow_budget.py's matrix:
# both red in the budget, bound_tight in the direct bound too. log_short is in
# this table and tested here.
POW_PLANTS = {
    "exact_unmarked": "the RNE/RMM 'may be exact' test removed: an exact "
                      "representable result is left to the enclosure",
    "exact_rule_off": "the in-lane power-of-two rule removed: 2^n and "
                      "x = 2^E lanes are left to the test",
    "exact_rule_no_tl": "the power-of-two rule without t_l = 0, as rootn's: "
                        "pow wrongly calls 2^(k + f) exact",
    "midpoint_unmarked": "the fixed grid's midpoint test dropped (redundant "
                         "by design: equal to the control)",
    "pow_zero_nan": "pow(qNaN, +-0) answered NaN, not 1",
    "pow_one_nan": "pow(1, qNaN) answered NaN, not 1",
    "sign_even": "the parity of y read from the wrong bit: an even y taken "
                 "as odd",
    "integrality_wide": "the first design: MAGIC's band for y's integrality "
                        "taken up to 2^(p-1), not 2^(p-2)",
    "sign_odd_lost": "an odd y's sign dropped (the result's sign forced +)",
    "powr_neg_ok": "powr's x < 0 row removed (negative x goes to the core)",
    "powr_zero_zero": "powr(0, 0) answered 1, not invalid",
    "near_one_gate_off": "the inseparable-from-1 gate removed: lanes with "
                         "|t| below 2^-(p+3) left to the test",
    "side_rule_off": "the first design: beside 1 the mark is cleared and V's "
                     "own rounding answers, t_h having underflowed for a "
                     "subnormal y",
    "screen_low": "the overflow screen at emax + 1, not emax + 2",
    "mark_silenced": "the mark never set in the flag word",
    "bound_loose": "the in-lane bound 2^40 times too small (M1's plant): a "
                   "midpoint is decided by V's side",
    "zero_sign_lost": "the first design: a negative result rounding to zero "
                      "on the subnormal grid answered +0",
    # this parcel's own
    "log_table_entry": "the logarithm's table entry log(16/11), the high "
                       "word one ulp off (M1's table_entry)",
    "il2h_ulp": "1/ln 2's high word one ulp off (M1's il2h_ulp)",
    "screen_ulp": "the overflow screen's word one ulp below emax + 2",
    "y_one_loud": "the y = 1 row's flag word left inexact: x itself "
                  "answered with a flag raised",
    "two_sum_all": "every Fast2Sum built as a TwoSum: the same values, 3 more "
                   "instructions each (a fault of the shape alone)",
    "log_short": "the logarithm planned at G, not GL (the study's 3.6, item "
                 "8; the one of its three budget plants that the direct "
                 "bound sees: red over the region rhoedge at fp128 and "
                 "fp256, where GL is what holds the bound)",
}
# the plants whose fault is in the constants M1's generators derive
_POW_CONST_PLANT = {"log_table_entry": "table_entry", "il2h_ulp": "il2h_ulp"}


def _pow_t_reach(fmt):
    """T_f: the largest |t| the main path sees: the screens answer t_h >=
    emax + 2 and t_h <= emin - p - 2, so |t| < max(emax + 2, p - emin + 2)."""
    return max(fmt.emax + 2, fmt.prec - fmt.emin + 2)


def plan_pow(fmt: FpFormat, G=None) -> types.SimpleNamespace:
    """The pow family's plan at `fmt` (fp64, fp128 or fp256; anything else is
    refused by name): SimpleNamespace(G, GL, GE, KL, DL, KE, DE, B1, B2).
    G is the in-lane guard (GUARD's unless given); GL the logarithm's guard,
    G + ceil(log2 T_f) + 2 where plan_log accepts it (T_f = max(emax + 2,
    p - emin + 2), the largest |t| the main path sees), else the largest GL
    below it that plan_log accepts (its double-word floor 12 u^2), stepped
    down one at a time; GE = G + 2 the exponential's; (KL, DL) = plan_log(GL)
    and (KE, DE) = plan_exp(GE); B1 and B2 the bound's coefficients of |t_h| and
    |Y_h k|, exact Fractions: 2^-(2p-6) and 2^-(2p-5) where GL fell short of its
    target (fp64: 2^-100 and 2^-101), both 0 where it reached it (fp128 and
    fp256). A ValueError names the proof if GL falls to G and plan_log refuses
    G itself."""
    if fmt not in POW_FORMATS:
        raise ValueError(f"plan_pow: {fmt.name} is not one of "
                         f"{', '.join(f.name for f in POW_FORMATS)}"
                         + (" (fp32 is the triple word, parcel M3F1's)"
                            if fmt.name == "fp32" else ""))
    p = fmt.prec
    G = GUARD[fmt.name] if G is None else G
    extra = (_pow_t_reach(fmt) - 1).bit_length()       # ceil(log2 T_f)
    want = G + extra + 2
    GL = want
    while GL > G:
        try:
            plan_log(fmt, GL)
            break
        except ValueError:
            GL -= 1
    if GL == G:
        try:
            plan_log(fmt, G)
        except ValueError as e:
            raise ValueError(
                f"plan_pow: the logarithm cannot be planned at {fmt.name} "
                f"even at G = {G}, where the in-lane bound needs it (target "
                f"GL = {want}): {e}")
    GE = G + 2
    KL, DL = plan_log(fmt, GL)
    KE, DE = plan_exp(fmt, GE)
    short = GL != want
    B1 = Fraction(1, 2 ** (2 * p - 6)) if short else Fraction(0)
    B2 = Fraction(1, 2 ** (2 * p - 5)) if short else Fraction(0)
    return types.SimpleNamespace(G=G, GL=GL, GE=GE, KL=KL, DL=DL, KE=KE,
                                 DE=DE, B1=B1, B2=B2)


@functools.lru_cache(maxsize=None)
def _pow_constants(fmt, GL, KL, DL, GE, KE, DE, cplant, logfn="log2"):
    """(log constants at GL, exp2's at GE): M1's generators, called as the
    study's model calls them (shift 0), the logarithm's under `cplant`, a plant
    of _log_constants (table_entry, il2h_ulp) or None. `logfn` is the
    logarithm's name, "log2" (parcel M3G2: "log1p" for compound, whose
    constants are log1p's with 1/ln 2's two words and their negations added,
    which the sum k + F/ln 2 reads and log1p's generator does not make)."""
    cl = _log_constants(logfn, fmt, GL, KL, DL, 0, cplant)
    if logfn == "log1p":
        hi, lo = _words(fmt, _inv_ln2(), 2)
        if cplant == "il2h_ulp":       # the plant's fault, here as log2's
            hi += 1
        cl = dict(cl, IL2H=hi, NIL2H=sf.negate(fmt, hi),
                  NIL2L=sf.negate(fmt, lo))
    return (cl, _dw_constants("exp2", fmt, GE, KE, DE, 0, None))


def _pow_words(b: Build):
    """_words_common(b) with every word a ROLE: its `ib` registers the role it
    is named for (or I<v> for an unnamed integer), so that M1's helpers, which
    take `ib` from the namespace, give the constants' check every word of the
    fragment to hold to account. Returns the namespace."""
    fmt = b.fmt
    k_ = _words_common(b)
    full = (1 << fmt.width) - 1

    def ib(v, name=None):
        v &= full
        return b.const(name or f"I{v}", v)
    k_["ib"] = ib
    mw = fmt.man_w
    for role, bits in (("ZERO", 0), ("ONE", sf.one_bits(fmt)),
                       ("INT1", 1), ("ABSM", full ^ fmt.sign_mask),
                       ("INF", sf.inf_bits(fmt)),
                       ("QBIT", 1 << (mw - 1)), ("QNAN", sf.qnan_bits(fmt)),
                       ("FL_INEXACT", sf.FLAG_INEXACT),
                       ("FL_UNDER_INEXACT",
                        sf.FLAG_INEXACT | sf.FLAG_UNDERFLOW),
                       ("FL_OVER_INEXACT",
                        sf.FLAG_OVERFLOW | sf.FLAG_INEXACT),
                       ("FL_INVALID", sf.FLAG_INVALID),
                       ("FL_MARK", MARK)):
        b.const(role, bits)
    return k_


def _pow_classify_y(b: Build, k_, name="b"):
    """NaN, signalling NaN, infinity, zero, the sign bit and |v| of the input
    `name`, as _classify_common does for x (that one is "a"). Returns a
    namespace; x is the input's ref."""
    fmt = b.fmt
    ib, ZERO, INF = k_["ib"], k_["ZERO"], k_["INF"]
    v = ("in", name)
    c = types.SimpleNamespace(x=v)
    c.ax = b.iand(v, k_["ABSM"])
    c.isnan = b.icmplt(INF, c.ax)
    c.issnan = b.sel(ZERO, c.isnan, b.iand(v, k_["QBIT"]))
    c.isinf = b.cmpeq(c.ax, INF)
    c.iszero = b.icmplt(c.ax, k_["INT1"])
    c.neg = b.ishr(v, ib(fmt.width - 1, "SIGN_SHIFT"))
    return c


def _pow_integrality(b: Build, k_, yc):
    """(isint, odd) of y, in-lane: below 2^(p-2) by MAGIC (y + MAGIC rounds y
    to an integer, exactly when y is one, and its encoding's low bit is the
    integer's parity, MAGIC's value 3 2^(p-2) being even); from 2^(p-2) to
    2^(p-1) the encoding's bit 0 is the halves and bit 1 the units; from 2^(p-1)
    to 2^p every y is an integer and bit 0 is its parity; from 2^p up every y is
    an even integer, up to 2^262143 at fp256. Fifteen instructions. The plants
    integrality_wide (MAGIC's band taken to 2^(p-1)) and sign_even (the parity
    from bit 1)."""
    fmt = b.fmt
    p = fmt.prec
    ib, ZERO, ONE, INT1 = k_["ib"], k_["ZERO"], k_["ONE"], k_["INT1"]
    MAGIC = b.const("MAGIC", _enc_exact(fmt, Fraction(3, 2) * 2 ** (p - 1)))
    if _act(b, "integrality_wide"):
        small = b.icmplt(yc.ax, b.const("P2PM1", _pow2(fmt, p - 1)))
        yi = b.add(yc.ax, MAGIC)
        isint_s = b.cmpeq(b.sub(yi, MAGIC), yc.ax)
        par_s = b.iand(yi, INT1)
        below_p = b.icmplt(yc.ax, b.const("P2P_Y", _pow2(fmt, p)))
        odd_b = b.sel(b.iand(yc.ax, INT1), ZERO, below_p)
        return (b.sel(isint_s, ONE, small),
                b.sel(b.sel(par_s, ZERO, isint_s), odd_b, small))
    small = b.icmplt(yc.ax, b.const("P2PM2", _pow2(fmt, p - 2)))
    yi = b.add(yc.ax, MAGIC)
    isint_s = b.cmpeq(b.sub(yi, MAGIC), yc.ax)
    par_s = b.iand(yi, INT1)
    if _act(b, "sign_even"):
        par_s = b.iand(yi, ib(2, "I2"))
    mid = b.icmplt(yc.ax, b.const("P2PM1", _pow2(fmt, p - 1)))
    b0 = b.iand(yc.ax, INT1)
    isint_m = b.sel(ZERO, ONE, b0)
    odd_m = b.sel(ZERO, b.iand(yc.ax, ib(2, "I2")), b0)
    below_p = b.icmplt(yc.ax, b.const("P2P_Y", _pow2(fmt, p)))
    odd_b = b.sel(b0, ZERO, below_p)
    isint = b.sel(isint_s, b.sel(isint_m, ONE, mid), small)
    odd = b.sel(b.sel(par_s, ZERO, isint_s), b.sel(odd_m, odd_b, mid), small)
    return isint, odd


def _pow_logarithm(b: Build, k_, cl, cl_):
    """L = log2 |X| as a double word: M1's log2 (_log_reduce on |X|, the
    table, the polynomial's tail and head, the sum with 1/ln 2 in two words
    and k) at the logarithm's guard. Returns (r, kf, Lh, Ll, ul); the phases
    reduce, table, tail, head, Z and recon. Compound's (parcel M3G2) is log1p
    on x itself, with a "lowword" phase after the table; `ul` is u_l, the low
    word of 1 + x (None for the others)."""
    fmt = b.fmt
    ZERO = k_["ZERO"]
    KL, DL = b.meta["KL"], b.meta["DL"]
    b.phase = "reduce"
    compound = b.meta.get("fn") == "compound"
    if compound:
        # parcel M3G2: log1p on x itself (1 + x = u_h + u_l by TwoSum)
        red = _log_reduce(b, "log1p", cl_, k_, cl, None)
        if _act(b, "compound_onep_rounded"):
            red.ul = ZERO
    else:
        clx = types.SimpleNamespace(x=cl.ax, ax=cl.ax)
        red = _log_reduce(b, "log2", cl_, k_, clx, None)
    r, kf = red.r, red.kf
    b.phase = "table"
    Lh, Ll = _table(b, cl_, red.tc, k_,
                    (lambda j: f"LH{j}", lambda j: f"LL{j}"))
    corr = None
    if compound:
        # parcel M3G2: m3pow.py lines 323 to 340. u_l's share of r, r_l =
        # u_l 2^-k c (2^-k taken as 0 past k = p + GL + 2), the correction
        # r_l/(1 + r) by Newton steps on 1/(1 + r), and the SMALL path (|x| <
        # 15/256: r = x, k = 0, no table entry, no low word)
        ib, ONE = k_["ib"], k_["ONE"]
        p = fmt.prec
        b.phase = "lowword"
        p2mk = b.ishl(b.isub(ib(fmt.bias + cl_["MAGIC"], "K_BIAS_MAGIC"),
                             red.kb), ib(fmt.man_w, "MANTISSA_WIDTH"))
        p2mk = b.sel(ZERO, p2mk, b.icmplt(
            ib(cl_["MAGIC"] + p + b.meta["GL"] + 2, "K_CLAMP"), red.kb))
        rl = b.mul(b.mul(red.ul, p2mk), red.cc)
        nr0 = b.neg(r)
        yv = b.sub(ONE, r)
        for _ in range(3 if p < 100 else 4):
            e = b.fma(nr0, yv, b.sub(ONE, yv))
            yv = b.fma(yv, e, yv)
        corr = b.mul(rl, yv)
        sm = b.icmplt(cl.ax, b.const("SMALL", cl_["SMALL"]))
        r = b.sel(cl.x, r, sm)
        kf = b.sel(ZERO, kf, sm)
        Lh, Ll = b.sel(ZERO, Lh, sm), b.sel(ZERO, Ll, sm)
        corr = b.sel(ZERO, corr, sm)
    b.phase = "tail"
    nr = b.neg(r)
    yv = b.const(f"LY{DL}", cl_[f"Y{DL}"])
    for i in range(DL - 1, KL - 1, -1):
        yv = b.fma(yv, r, b.const(f"LY{i}", cl_[f"Y{i}"]))
    b.phase = "head"
    yh, yl = yv, None
    for i in range(KL - 1, -1, -1):
        CH = b.const(f"LCH{i}", cl_[f"CH{i}"])
        pp = b.mul(yh, r)
        ne = b.fma(yh, nr, pp)
        nl = b.fma(yl, nr, ne) if yl is not None else ne
        s, e = b.fast_two_sum(CH, pp)
        tt = b.sub(e, nl)
        if cl_[f"CL{i}"]:
            yl = b.add(tt, b.const(f"LCL{i}", cl_[f"CL{i}"]))
        else:
            yl = tt
        yh = s
    b.phase = "Z"
    lph = b.mul(yh, r)
    nlpe = b.fma(yh, nr, lph)
    nlpl = b.fma(yl, nr, nlpe)
    if corr is not None:
        nlpl = b.sub(nlpl, corr)         # parcel M3G2: compound's correction
    b.phase = "recon"
    il2h = b.const("IL2H", cl_["IL2H"])
    nil2h = b.const("NIL2H", cl_["NIL2H"])
    nil2l = b.const("NIL2L", cl_["NIL2L"])
    F, fe = b.fast_two_sum(Lh, lph)
    Fl = b.sub(b.add(fe, Ll), nlpl)
    gh = b.mul(F, il2h)
    nge = b.fma(F, nil2h, gh)
    ngl = b.fma(F, nil2l, nge)
    ngl = b.fma(Fl, nil2h, ngl)
    S, e = b.fast_two_sum(kf, gh)
    lo = b.sub(e, ngl)
    Lh2, Ll2 = b.fast_two_sum(S, lo)
    b.probes.update(r=r, Lh=Lh2, Ll=Ll2)
    return r, kf, Lh2, Ll2, red.ul


def _pow_product(b: Build, k_, Yh, Yl, Lh, Ll, kf, ybound):
    """t = Y L as a double word (TwoProd of Y_h and L_h, two FMAs for the
    rest), the screens on the rounded product, and the bound's coefficient w
    (Bv = |V_h| w at the test) made here so that t_h's last use is the
    exponential's reduction. Returns (th0, th, tl, ovs, uns, wB); wB is the
    BREL word alone where B1 and B2 are 0 (the test then multiplies by it
    without upward rounding)."""
    fmt = b.fmt
    p = fmt.prec
    m = b.meta
    G, B1, B2 = m["G"], m["B1"], m["B2"]
    shift = m["shift"]
    b.phase = "head2"
    NLh = b.neg(Lh)
    th0 = b.mul(Yh, Lh)
    ne = b.fma(Yh, NLh, th0)                  # th0 - Y_h L_h: exact
    ne = b.fma(Yh, b.neg(Ll), ne)
    if Yl is not None:
        ne = b.fma(Yl, NLh, ne)
    th, tl = b.fast_two_sum(th0, b.neg(ne))   # |th0| >= |tl| or th0 = 0
    b.probes.update(th0=th0, th=th, tl=tl)
    hi_t = fmt.emax + (1 if _act(b, "screen_low") else 2)
    tovf = _enc_exact(fmt, hi_t)
    if _act(b, "screen_ulp"):
        tovf = sf.next_down(fmt, tovf)[0]
    ovs = b.cmple(b.const("TOVF", tovf), th0)
    uns = b.cmple(th0, b.const("TUNF", _enc_exact(fmt, fmt.emin - p - 2)))
    if _act(b, "bound_loose"):
        shift -= 40
    wB = None
    if B1 or B2:
        b.phase = "head2"
        wB = b.const("BREL", _pow2(fmt, -(p + G) + shift))
        if B1:
            wB = b.fma(b.fabs(th), b.const("B1", _enc(fmt, B1 * 2 ** shift)),
                       wB, RUP)
        if B2:
            akf = b.fabs(kf)
            if isinstance(ybound, Fraction):
                # parcel M3G2's |n| or 1/|n|: a word, not a product
                wB = b.fma(akf, b.const("YB2", _enc(
                    fmt, ybound * B2 * 2 ** shift, RUP)), wB, RUP)
            else:
                yk = b.mul(akf, ybound, RUP)
                wB = b.fma(yk, b.const("B2", _enc(fmt, B2 * 2 ** shift,
                                                  RUP)), wB, RUP)
    return th0, th, tl, ovs, uns, wB, shift


def _pow_exp(b: Build, k_, ce, rnd, th, tl):
    """2^t: M1's exp2 with a double-word argument: n = round(8 t_h), r' = (t_h
    - n/8) + t_l by Fast2Sum, r = r' ln 2 in two words, the table, the scale
    words, the polynomial and V = T (1 + Z). Returns a namespace of tq, rp, rh,
    nrl, sc (_scale's), Vh, Vl, r (the reduced argument's high word is rh)."""
    fmt = b.fmt
    ib, ONE = k_["ib"], k_["ONE"]
    KE, DE, GE = b.meta["KE"], b.meta["DE"], b.meta["GE"]
    b.phase = "reduce"
    MAGIC = b.const("MAGIC", ce["MAGIC"])
    tq = b.fma(th, b.const("EIGHT", ce["EIGHT"]), MAGIC)
    nf = b.sub(tq, MAGIC)
    rp = b.fma(nf, b.const("NINV8", ce["NINV8"]), th)      # th - n/8: exact
    rh1, rl1 = b.fast_two_sum(rp, tl)
    LN2H = b.const("LN2H", ce["LN2H"])
    NLN2H = b.const("NLN2H", ce["NLN2H"])
    rh = b.mul(rh1, LN2H)
    nre = b.fma(rh1, NLN2H, rh)
    nrl = b.fma(rh1, b.const("NLN2L", ce["NLN2L"]), nre)
    nrl = b.fma(rl1, NLN2H, nrl)
    nrE = b.neg(rh)
    b.probes.update(tq=tq, rp=rp, rh=rh, nrl=nrl)
    b.phase = "lookup"
    Th, Tl = _table(b, ce, tq, k_, (lambda j: f"TH{j}", lambda j: f"TL{j}"))
    b.probes.update(nf=nf, Th=Th, Tl=Tl)
    b.phase = "scale"
    sc = _scale(b, "exp2", rnd, tq, ce, GE, None, k_)
    b.phase = "tail"
    yv = b.const(f"EY{DE}", ce[f"Y{DE}"])
    for i in range(DE - 1, KE - 1, -1):
        yv = b.fma(yv, rh, b.const(f"EY{i}", ce[f"Y{i}"]))
    b.phase = "head"
    yh, yl = yv, None
    for i in range(KE - 1, -1, -1):
        CH = b.const(f"ECH{i}", ce[f"CH{i}"])
        pp = b.mul(yh, rh)
        ne2 = b.fma(yh, nrE, pp)
        nl = b.fma(yl, nrE, ne2) if yl is not None else ne2
        s, e = b.fast_two_sum(CH, pp)
        tt = b.sub(e, nl)
        if ce[f"CL{i}"]:
            yl = b.add(tt, b.const(f"ECL{i}", ce[f"CL{i}"]))
        else:
            yl = tt
        yh = s
    b.phase = "Z"
    zp = b.mul(yh, rh)
    nze = b.fma(yh, nrE, zp)
    nzl = b.fma(yl, nrE, nze)
    eh = b.add(ONE, zp)
    nZl = b.fma(eh, nrl, nzl)
    b.phase = "recon"
    P = b.mul(Th, zp)
    nPe = b.fma(Th, b.neg(zp), P)
    Sx, e2 = b.fast_two_sum(Th, P)
    a1 = b.fma(Th, nZl, nPe)
    a2 = b.fma(Tl, zp, Tl)
    lo = b.add(b.sub(e2, a1), a2)
    Vh, Vl = b.fast_two_sum(Sx, lo)
    return types.SimpleNamespace(tq=tq, rp=rp, rh=rh, nrl=nrl, sc=sc, Vh=Vh,
                                 Vl=Vl)


def pow_core(b: Build, k_, cl, Yh, Yl, ybound, *, negres, sgnw, up,
             exact_tl=True) -> types.SimpleNamespace:
    """The core of the pow family, appended to the Build `b` (whose meta holds
    fn, G, GL, GE, KL, DL, KE, DE, B1, B2, shift, plant: _build_pow_family and
    build_pow_core set them): sign |X|^Y as a double word and its one rounding,
    in the study's model's order (docs/studies/m3/m3pow.py :309 to :599).

    Takes
      k_       _pow_words(b)'s namespace (_words_common's, its `ib` giving every
               word a role);
      cl       _classify_common(b, k_)'s namespace of X (X = x for pow and powr:
               parcel M3G2 passes the same shape for compound);
      Yh, Yl   refs, Y = Yh + Yl; Yl None for a single word;
      ybound   the term of the bound's |Y k| B2: a ref to |y| (pow, powr), or a
               Fraction (parcel M3G2's |n| or 1/|n|, taken as one word);
      negres   a SELECT condition word that is set where the result is
               negative, or None; sgnw the sign word (the sign bit on a
               negative result, 0 else) or None;
      up       the ref of "1's neighbour in the result's direction is above 1"
               for the rule beside 1 or a function of no arguments that makes
               it (called where the rule is built, in phase "final", so that a
               front making it there emits what the model does; not called
               under the plants side_rule_off and near_one_gate_off, which
               build no such rule);
      exact_tl False for rootn's form of the exact rule (no t_l = 0 test; also
               what the plant exact_rule_no_tl does).
    Requires nothing of a special lane (a NaN, an infinity, a zero, a negative
    x with a non-integer y): the front's SELECTs own those lanes. On every lane
    the screens do not take, |X| is finite, normal or subnormal, and nonzero.
    Emits the phases reduce, table, tail, head, head2, Z, lookup, scale, recon,
    final, fixed-grid and special's first lines (the screens).
    Guarantees, on every such lane: V = Vh + Vl is sign |X|^Y 2^-s to within
    Bv = |Vh| (2^-(p+G) + |t_h| B1 + |Y_h k| B2), the coefficient rounded upward
    (the study's 2.2 and 3.1; k is the logarithm's integer, the probe kf; B1 and
    B2 are 0 where the logarithm's guard GL reached its target), where s =
    floor(n/8) and n is the value of the probe nf, n = round(8 t_h): V is the
    result in the SCALED domain, before the two multiplications by 2^k1 and 2^k2
    (k1 + k2 = s) that make `bits` (the harness's bound_log2 takes the 2^-s off
    the true value); the mark is set where [V - Bv, V + Bv] holds a boundary of the
    attribute, and, under rne and rmm, a grid point, and cleared where the lane
    is decided exactly (the exact power of two) or beside 1 (|t_h| under
    2^-(p+3), where the result is the neighbour of 1 on the side the operands'
    signs give).
    Returns a namespace: bits and fl, the main path's answer and flag word after
    the rule beside 1 and the screens, for the front's specials to select over,
    lowest priority first; and Vh, Vl, Bv, R, R1, R2, mk, th0, th, tl, ex,
    tinyt, FIN, r, Lh, Ll, tq, rp, rh, nrl, all of them Build probes too.
    Private: the Newton and polynomial steps, the table's tree, _pow_logarithm,
    _pow_product, _pow_exp, and every word's name but the roles the constants'
    check names."""
    fmt = b.fmt
    p, mw = fmt.prec, fmt.man_w
    m = b.meta
    rnd = b.rnd
    G, GL, GE = m["G"], m["GL"], m["GE"]
    cl_, ce = _pow_constants(fmt, GL, m["KL"], m["DL"], GE, m["KE"], m["DE"],
                             _POW_CONST_PLANT.get(m.get("plant")),
                             "log1p" if m.get("fn") == "compound" else "log2")
    if m.get("plant") in _POW_CONST_PLANT:
        b._fired.add(m["plant"])
    ib, ZERO, ONE, INT1 = k_["ib"], k_["ZERO"], k_["ONE"], k_["INT1"]
    INF, INX = k_["INF"], k_["INX"]
    INXUNF, OVFINX = k_["INXUNF"], k_["OVFINX"]
    MARKW = k_["MARKW"]

    # ---- the logarithm: L = log2 |X| as a double word (M1's log2) ----------
    r, kf, Lh, Ll, ul = _pow_logarithm(b, k_, cl, cl_)

    # ---- t = Y L as a double word, the screens, the bound's coefficient ----
    th0, th, tl, ovs, uns, wB, shift = _pow_product(b, k_, Yh, Yl, Lh, Ll, kf,
                                                    ybound)

    # ---- 2^t: M1's exp2 with a double-word argument -------------------------
    ex_ = _pow_exp(b, k_, ce, rnd, th, tl)
    sc, Vh, Vl, rp, tq = ex_.sc, ex_.Vh, ex_.Vl, ex_.rp, ex_.tq

    # ---- the exact power of two, in-lane ------------------------------------
    b.phase = "final"
    jz = b.icmplt(b.iand(tq, ib(N - 1)), INT1)
    ex = b.sel(b.cmpeq(rp, ZERO), ZERO, jz)
    no_tl = _act(b, "exact_rule_no_tl")
    if exact_tl and not no_tl:
        ex = b.sel(b.cmpeq(tl, ZERO), ZERO, ex)
    ex = b.sel(b.cmpeq(r, ZERO), ZERO, ex)
    if ul is not None:
        # parcel M3G2: compound's extra condition, u_l = 0 (1 + x exact)
        ex = b.sel(b.cmpeq(ul, ZERO), ZERO, ex)
    if _act(b, "exact_rule_off"):
        ex = ZERO
    if m.get("fn") == "rootn":
        # parcel M3G2: V = 1 where the lane is exact (rootn's exact rule has
        # no t_l = 0 test, so the sum V is not trusted there)
        Vh, Vl = b.sel(ONE, Vh, ex), b.sel(ZERO, Vl, ex)
    if sgnw is not None:
        Vh, Vl = b.ixor(Vh, sgnw), b.ixor(Vl, sgnw)
    b.probes.update(Vh=Vh, Vl=Vl, ex=ex)

    # ---- the final rounding and the in-lane test ----------------------------
    R = b.add(Vh, Vl, rnd)
    aVh = b.fabs(Vh)
    ath = b.fabs(th)
    if wB is not None:
        Bv = b.mul(aVh, wB, RUP)
    else:
        Bv = b.mul(aVh, b.const("BREL", _pow2(fmt, -(p + G) + shift)))
    lo_dn = b.sub(Vl, Bv, RDN)
    lo_up = b.add(Vl, Bv, RUP)
    R1 = b.add(Vh, lo_dn, rnd)
    R2 = b.add(Vh, lo_up, rnd)
    mk = b.ixor(R1, R2)
    if rnd in (RNE, RMM) and not _act(b, "exact_unmarked"):
        g1 = b.add(Vh, lo_dn, RUP)
        g2 = b.add(Vh, lo_up, RDN)
        mk = b.sel(ONE, mk, b.cmple(g1, g2))
    b.probes.update(R=R, R1=R1, R2=R2, Bv=Bv)

    # ---- the fixed grid: a result that may be subnormal ---------------------
    b.phase = "fixed-grid"
    Cu = sc.Cu if sgnw is None else b.ixor(sc.Cu, sgnw)
    Z0 = b.add(Cu, Vh)
    W0 = b.sub(Z0, Cu)
    zr = b.sub(Vh, W0)
    s_ = b.add(zr, Vl, RTZ)
    eqv = b.cmpeq(b.sub(s_, zr), Vl)
    ro = b.sel(s_, b.ior(s_, INT1), eqv)
    Ws = b.sub(b.add(Z0, ro, rnd), Cu)
    if sgnw is not None and not _act(b, "zero_sign_lost"):
        # a negative result that rounds to zero on the subnormal grid: the
        # offset's subtraction gives +0 (x - x is +0 but under rdn), and the
        # answer is -0 (the first design lost it: the study's 3.6, item 7)
        Ws = b.ior(Ws, sgnw)
    if sc.hu is not None:
        c1 = b.cmpeq(b.fabs(zr), sc.hu)
        if _act(b, "midpoint_unmarked"):
            c1 = ZERO
        if not _act(b, "exact_unmarked"):
            c1 = b.sel(ONE, c1, b.cmpeq(zr, ZERO))
    else:
        c1 = b.cmpeq(zr, ZERO)
    smallo = b.cmple(b.fabs(Vl), Bv)
    msub = b.sel(smallo, ZERO, c1)
    Wsel = b.sel(Ws, R, sc.sub_p)
    mk = b.sel(ONE, mk, b.sel(msub, ZERO, sc.sub_p))
    tn = b.sel(ONE, b.cmplt(b.fabs(R), ONE), sc.klt)
    tinyu = b.sel(tn, ZERO, sc.sub_p)

    # ---- the scaling, the flag word, the mark -------------------------------
    b.phase = "final"
    Y1 = b.mul(Wsel, sc.S1)
    FIN = b.mul(Y1, sc.S2, rnd)
    ovf = b.cmpeq(b.mul(b.fabs(Y1), sc.S2, RUP), INF)
    fl = b.sel(OVFINX, b.sel(INXUNF, INX, tinyu), ovf)
    tinyt = b.icmplt(ath, b.const("TINYT", _pow2(fmt, -(p + 3))))
    if not _act(b, "near_one_gate_off"):
        mk = b.sel(ZERO, mk, tinyt)
    mk = b.sel(ZERO, mk, ex)
    if not _act(b, "mark_silenced"):
        fl = b.ior(fl, b.sel(MARKW, ZERO, mk))
    OFF = m["OFF"]
    lowk = b.icmplt(sc.Ek, ib(fmt.emin - p + 1 + fmt.bias + OFF, "K_SUBMIN"))
    exrep = b.sel(b.sel(ZERO, b.sel(ZERO, ONE, lowk), ovf), ZERO, ex)
    fl = b.sel(ZERO, fl, exrep)
    bits = FIN

    # ---- the rule beside 1, transcend.py's own -------------------------------
    # |t_h| below 2^-(p+3) puts the value strictly inside the half gap next to
    # 1, on the side the operands' signs give, whatever t_h's own value: it
    # may have underflowed to 0 (y down to the least subnormal). The first
    # design only cleared the mark there and let V's rounding answer, which
    # gave 1 under rup for pow(1.2, minSub) (the study's 3.6; the plant
    # side_rule_off). An exact lane (x = -1 with an integer y: t = 0) is not
    # beside 1 but on it, and keeps its exact answer.
    side_off = _act(b, "side_rule_off")
    gate_off = b.meta.get("plant") == "near_one_gate_off"
    if not side_off and not gate_off:
        b.phase = "final"
        upref = up() if callable(up) else up
        one_m = 1 << (p - 1)

        def nbr(sign, away):
            return b.const(f"NB{sign}{int(away)}", sf.round_pack(
                fmt, sign, 8 * one_m + (1 if away else -1), -(p - 1) - 3,
                rnd)[0])
        nb = b.sel(nbr(0, True), nbr(0, False), upref)
        if negres is not None:
            nb = b.sel(b.sel(nbr(1, True), nbr(1, False), upref), nb, negres)
        side = b.sel(ZERO, tinyt, ex)
        bits = b.sel(nb, bits, side)
        fl = b.sel(INX, fl, side)
    b.probes.update(FIN=FIN, mk=mk, tinyt=tinyt)

    # ---- the screens ---------------------------------------------------------
    b.phase = "special"

    def signed_pair(role, pos, neg):
        if negres is None:
            return b.const(role + "_P", pos)
        return b.sel(b.const(role + "_N", neg), b.const(role + "_P", pos),
                     negres)
    ovfb = signed_pair("OVFB", sf.round_pack(fmt, 0, 3, fmt.emax, rnd)[0],
                       sf.round_pack(fmt, 1, 3, fmt.emax, rnd)[0])
    unfb = signed_pair("UNFB", sf.round_pack(fmt, 0, 1, fmt.emin - mw - 2,
                                             rnd)[0],
                       sf.round_pack(fmt, 1, 1, fmt.emin - mw - 2, rnd)[0])
    bits = b.sel(ovfb, bits, ovs)
    fl = b.sel(OVFINX, fl, ovs)
    bits = b.sel(unfb, bits, uns)
    fl = b.sel(INXUNF, fl, uns)
    return types.SimpleNamespace(
        bits=bits, fl=fl, Vh=Vh, Vl=Vl, Bv=Bv, R=R, R1=R1, R2=R2, mk=mk,
        th0=th0, th=th, tl=tl, ex=ex, tinyt=tinyt, FIN=FIN, r=r, Lh=Lh, Ll=Ll,
        tq=tq, rp=rp, rh=ex_.rh, nrl=ex_.nrl)


def _pow_specials(b: Build, k_, cl, yc, isint, sgnw, bits, fl):
    """pow's rows of 9.2.1, lowest priority first (transcend.pow's order
    reversed): y = 1 (x itself, exact), x < 0 with y not an integer, x = +-inf,
    x = +-0, y = +-inf, a NaN, y = +-0 or x = +1, a sNaN. Each row's SELECT
    follows the row below it, so the order of the SELECTs is the rows'
    priority."""
    ZERO, ONE, INF, QNAN = k_["ZERO"], k_["ONE"], k_["INF"], k_["QNAN"]
    INVALID, INX = k_["INVALID"], k_["INX"]
    DIVZ = k_["ib"](sf.FLAG_DIVZERO, "FL_DIVZERO")
    x, y = cl.x, yc.x

    def sgn(v):
        return v if sgnw is None else b.ixor(v, sgnw)
    y1 = b.cmpeq(y, ONE)
    bits = b.sel(x, bits, y1)
    fl = b.sel(INX if _act(b, "y_one_loud") else ZERO, fl, y1)
    bad = b.sel(b.sel(ZERO, ONE, isint), ZERO, cl.neg)   # x < 0, y not int
    bits = b.sel(QNAN, bits, bad)
    fl = b.sel(INVALID, fl, bad)
    bits = b.sel(sgn(b.sel(ZERO, INF, yc.neg)), bits, cl.isinf)
    fl = b.sel(ZERO, fl, cl.isinf)
    bits = b.sel(sgn(b.sel(INF, ZERO, yc.neg)), bits, cl.iszero)
    fl = b.sel(b.sel(DIVZ, ZERO, yc.neg), fl, cl.iszero)
    gt1 = b.icmplt(ONE, cl.ax)                           # |x| > 1
    big = b.sel(b.sel(ZERO, INF, yc.neg), b.sel(INF, ZERO, yc.neg), gt1)
    yinf = b.sel(ONE, big, b.cmpeq(cl.ax, ONE))          # pow(-1, +-inf) = 1
    bits = b.sel(yinf, bits, yc.isinf)
    fl = b.sel(ZERO, fl, yc.isinf)
    anynan = b.sel(ONE, cl.isnan, yc.isnan)
    bits = b.sel(QNAN, bits, anynan)
    fl = b.sel(ZERO, fl, anynan)
    one_ = ZERO
    if not _act(b, "pow_zero_nan"):
        one_ = yc.iszero
    if not _act(b, "pow_one_nan"):
        one_ = b.sel(ONE, one_, b.cmpeq(x, ONE))
    bits = b.sel(ONE, bits, one_)
    fl = b.sel(ZERO, fl, one_)
    snan = b.sel(ONE, cl.issnan, yc.issnan)
    bits = b.sel(QNAN, bits, snan)
    fl = b.sel(INVALID, fl, snan)
    return bits, fl


def _powr_specials(b: Build, k_, cl, yc, bits, fl):
    """powr's rows (transcend.powr's docstring table), lowest priority first:
    y = 1, y = +-inf, y = +-0, x = +1, x = +inf, x = +-0, a NaN, x < 0 (before
    a quiet NaN exponent), a sNaN."""
    ZERO, ONE, INF, QNAN = k_["ZERO"], k_["ONE"], k_["INF"], k_["QNAN"]
    INVALID, INX = k_["INVALID"], k_["INX"]
    DIVZ = k_["ib"](sf.FLAG_DIVZERO, "FL_DIVZERO")
    x, y = cl.x, yc.x
    y1 = b.cmpeq(y, ONE)
    bits = b.sel(x, bits, y1)
    fl = b.sel(INX if _act(b, "y_one_loud") else ZERO, fl, y1)
    gt1 = b.icmplt(ONE, cl.ax)
    big = b.sel(b.sel(ZERO, INF, yc.neg), b.sel(INF, ZERO, yc.neg), gt1)
    bits = b.sel(big, bits, yc.isinf)
    fl = b.sel(ZERO, fl, yc.isinf)
    bits = b.sel(ONE, bits, yc.iszero)
    fl = b.sel(ZERO, fl, yc.iszero)
    xone = b.cmpeq(x, ONE)
    bits = b.sel(b.sel(QNAN, ONE, yc.isinf), bits, xone)
    fl = b.sel(b.sel(INVALID, ZERO, yc.isinf), fl, xone)
    zero_zero = _act(b, "powr_zero_zero")
    zz = ZERO if zero_zero else yc.iszero
    infr = b.sel(QNAN, b.sel(ZERO, INF, yc.neg), yc.iszero)
    bits = b.sel(infr, bits, cl.isinf)
    fl = b.sel(b.sel(INVALID, ZERO, yc.iszero), fl, cl.isinf)
    zres = b.sel(QNAN, b.sel(INF, ZERO, yc.neg), zz)
    zfl = b.sel(INVALID, b.sel(b.sel(ZERO, DIVZ, yc.isinf), ZERO, yc.neg), zz)
    if zero_zero:
        zres = b.sel(ONE, zres, yc.iszero)
        zfl = b.sel(ZERO, zfl, yc.iszero)
    bits = b.sel(zres, bits, cl.iszero)
    fl = b.sel(zfl, fl, cl.iszero)
    anynan = b.sel(ONE, cl.isnan, yc.isnan)
    bits = b.sel(QNAN, bits, anynan)
    fl = b.sel(ZERO, fl, anynan)
    if not _act(b, "powr_neg_ok"):
        negx = b.sel(ZERO, b.sel(ZERO, cl.neg, cl.iszero), cl.isnan)
        bits = b.sel(QNAN, bits, negx)
        fl = b.sel(INVALID, fl, negx)
    snan = b.sel(ONE, cl.issnan, yc.issnan)
    bits = b.sel(QNAN, bits, snan)
    fl = b.sel(INVALID, fl, snan)
    return bits, fl


def _build_pow(b: Build, x, y):
    """pow(x, y): the front end the others copy. Classify x and y, y's
    integrality and parity (_pow_integrality), the sign word (negative where x
    is negative and y an odd integer), pow_core on |x| and y, then pow's rows
    (_pow_specials). Returns (result, flag word): _build_pow_family finishes."""
    fmt = b.fmt
    k_ = _pow_words(b)
    ib, ZERO, ONE = k_["ib"], k_["ZERO"], k_["ONE"]
    SIGN = b.const("SIGN", fmt.sign_mask)
    b.phase = "classify"
    cl = _classify_common(b, k_)
    yc = _pow_classify_y(b, k_)
    b.phase = "front"
    isint, odd = _pow_integrality(b, k_, yc)
    negres = b.sel(odd, ZERO, cl.neg)
    if _act(b, "sign_odd_lost"):
        negres = None
    sgnw = None if negres is None else b.sel(SIGN, ZERO, negres)

    def up():
        gt1 = b.icmplt(ONE, cl.ax)                    # |x| > 1
        return b.sel(b.sel(ZERO, ONE, yc.neg), yc.neg, gt1)
    core = pow_core(b, k_, cl, yc.x, None, yc.ax, negres=negres, sgnw=sgnw,
                    up=up)
    b.phase = "special"
    return _pow_specials(b, k_, cl, yc, isint, sgnw, core.bits, core.fl)


def _build_powr(b: Build, x, y):
    """powr(x, y): as _build_pow, but x < 0 is invalid whatever y, so the result
    is never negative (no sign word) and y's integrality is not needed; powr's
    rows (_powr_specials). Returns (result, flag word)."""
    k_ = _pow_words(b)
    ZERO, ONE = k_["ZERO"], k_["ONE"]
    b.phase = "classify"
    cl = _classify_common(b, k_)
    yc = _pow_classify_y(b, k_)
    b.phase = "front"

    def up():
        gt1 = b.icmplt(ONE, cl.ax)
        return b.sel(b.sel(ZERO, ONE, yc.neg), yc.neg, gt1)
    core = pow_core(b, k_, cl, yc.x, None, yc.ax, negres=None, sgnw=None,
                    up=up)
    b.phase = "special"
    return _powr_specials(b, k_, cl, yc, core.bits, core.fl)


# the builders by function, pow's and powr's: each is builder(b, x, y) ->
# (result, flag word), given a Build with its meta set and its inputs named
# (_build_pow_family). M3G2's pown, rootn and compound are in a table of their
# own, _POW_N_BUILDERS, at its anchor below: builder(b, x), the integer operand
# from b.meta["n"].
_POW_BUILDERS = {"pow": _build_pow, "powr": _build_powr}

# ---- pown, rootn and compound: parcel M3G2 builds here ----

# (M3G2's builders and plants are at this anchor, the section's end, apart
# from M3F1's below: its own table _POW_N_BUILDERS, and POW_PLANTS.update;
# its role checks join by _POW_ROLE_CHECKS.update in its constants' section
# below. The tables' literals are unedited.)
#
# pown(x, n), rootn(x, n) and compound(x, n) on the one core (pow_core), n a
# CONSTANT of the fragment (the language checks it to int64's range and cftc
# builds the fragment for that n: the study's 2.6, question 2). The fragment of
# two n is two fragments with the same op, so the key is (name, fmt, rnd, n);
# nothing of routines.py changes (parcel M3C moves the key there). The three
# have one input, "a" = x: the lane is x alone, and the harness's lane is the
# pair (x, n) with n the build's constant.
#
#   pown     Y = n in one word (fp128, fp256, and fp64 where |n| fits 53 bits)
#            or two (n_h = RN(n), n_l the rest: fp64 above 2^53); ybound |n|
#   rootn    Y = 1/n in two words (RN(1/n), RN of the rest); ybound 1/|n|;
#            x < 0 is invalid for an even n; rootn's exact rule has no
#            t_l = 0 test and V = 1 where it holds
#   compound X = 1 + x as the exact double word TwoSum(1, x), through the
#            logarithm's log1p reduction on x itself (its low word in the
#            correction); never negative
#
# n = 0 and n = 1 are the small fragments (_build_pow_small): no core.

POW_INT_NAMES = ("pown", "rootn", "compound")

# the pow family's integer operand: int64 (the language checks it)
_POW_N_RANGE = (-2 ** 63, 2 ** 63 - 1)


def pow_n(name, n):
    """The integer operand of pown, rootn or compound, checked and returned: a
    Python int that is not a bool, in [-2^63, 2^63 - 1], else a ValueError by
    name; rootn(x, 0) is refused by name too (invalid for every x, a constant
    the compiler refuses)."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f"{name}: n = {n!r} is not an integer")
    lo, hi = _POW_N_RANGE
    if not lo <= n <= hi:
        raise ValueError(f"{name}: n = {n} is outside int64 [-2^63, "
                         f"2^63 - 1]")
    if name == "rootn" and n == 0:
        raise ValueError("rootn(x, 0) is invalid for every x: a constant the "
                         "compiler refuses")
    return n


def _pow_int_words(fmt, n):
    """(n_h, n_l): n as format words whose sum is n exactly, n_h = RN(n) and
    n_l the rest (None where n fits the format's p bits: always at fp128 and
    fp256, and at fp64 up to 2^53)."""
    hi = _enc(fmt, Fraction(n))
    rest = Fraction(n) - _dec(fmt, hi)
    return hi, (None if rest == 0 else _enc(fmt, rest))


def _pow_recip_words(fmt, n):
    """(RN(1/n), RN of the rest): 1/n in two words; the second is None where
    the first holds 1/n exactly (n a power of two)."""
    hi, lo = _words(fmt, Fraction(1, n), 2)
    return hi, (None if lo == 0 else lo)


def _pown_rows(b, k_, cl, n, sgnw, bits, fl):
    """pown's rows (the study's section 4 and m3pow.py :604 to :641), lowest
    priority first: x = +-0, x = +-inf, a NaN."""
    ZERO, INF, QNAN = k_["ZERO"], k_["INF"], k_["QNAN"]
    INVALID, INX = k_["INVALID"], k_["INX"]
    DIVZ = k_["ib"](sf.FLAG_DIVZERO, "FL_DIVZERO")

    def sgn(v):
        return v if sgnw is None else b.ixor(v, sgnw)
    bits = b.sel(sgn(ZERO if n > 0 else INF), bits, cl.iszero)
    fl = b.sel(DIVZ if n < 0 else ZERO, fl, cl.iszero)
    bits = b.sel(sgn(INF if n > 0 else ZERO), bits, cl.isinf)
    fl = b.sel(INX if _act(b, "n_row_loud") else ZERO, fl, cl.isinf)
    bits = b.sel(QNAN, bits, cl.isnan)
    fl = b.sel(b.sel(INVALID, ZERO, cl.issnan), fl, cl.isnan)
    return bits, fl


def _build_pown(b: Build, x):
    """pown(x, n), n = b.meta["n"] (not 0 or 1: those are _build_pow_small):
    classify x, the sign (x's where n is odd: sgnw = x's sign bit), Y = n's one
    or two words, pow_core on |x|, then pown's rows. At fp64 above 2^53 n is
    two words (n_h, n_l) and Y is a double word: the path _check_ybound and
    build_pow_core(double=True) hold, first used in a fragment here. The plants
    n_word_ulp (n_h one ulp off), n_low_dropped (n_l left out: the same
    fragment where n_l is absent) and n_row_loud (the x = +-inf row's inexact
    flag left raised). Returns (result, flag word)."""
    fmt, n = b.fmt, b.meta["n"]
    k_ = _pow_words(b)
    ONE, ZERO = k_["ONE"], k_["ZERO"]
    b.phase = "classify"
    cl = _classify_common(b, k_)
    b.phase = "front"
    odd = n % 2 != 0
    negres = cl.neg if odd else None
    sgnw = b.iand(cl.x, b.const("SIGN", fmt.sign_mask)) if odd else None
    hi, lo = _pow_int_words(fmt, n)
    if _act(b, "n_word_ulp"):
        hi += 1
    if _act(b, "n_low_dropped"):
        lo = None
    Yh = b.const("NH", hi)
    Yl = None if lo is None else b.const("NL", lo)

    def up():
        gt1 = b.icmplt(ONE, cl.ax)                    # |x| > 1
        return b.sel(ZERO, ONE, gt1) if n < 0 else gt1
    core = pow_core(b, k_, cl, Yh, Yl, Fraction(abs(n)), negres=negres,
                    sgnw=sgnw, up=up)
    b.phase = "special"
    return _pown_rows(b, k_, cl, n, sgnw, core.bits, core.fl)


def _build_rootn(b: Build, x):
    """rootn(x, n): as _build_pown with Y = 1/n in two words (RNH, RNL; RNL is
    absent where n is a power of two), ybound 1/|n|, the exact rule without
    its t_l = 0 test (exact_tl False) and V = 1 where it holds (pow_core), and
    rootn's rows: x = +-0 (+-0 or +-inf by n's sign, the sign by x's where n is
    odd, divideByZero for n < 0), x = +-inf, x < 0 invalid for an even n, a
    NaN. The plant rootn_m0_neg answers rootn(-0, n even) with the sign of x
    (squareRoot's row: -0); it is refused at an odd n, where sgnw already
    gives it. Returns (result, flag word)."""
    fmt, n = b.fmt, b.meta["n"]
    k_ = _pow_words(b)
    ONE, ZERO, INF, QNAN = k_["ONE"], k_["ZERO"], k_["INF"], k_["QNAN"]
    INVALID, INX = k_["INVALID"], k_["INX"]
    DIVZ = k_["ib"](sf.FLAG_DIVZERO, "FL_DIVZERO")
    b.phase = "classify"
    cl = _classify_common(b, k_)
    b.phase = "front"
    odd = n % 2 != 0
    negres = cl.neg if odd else None
    sgnw = b.iand(cl.x, b.const("SIGN", fmt.sign_mask)) if odd else None
    hi, lo = _pow_recip_words(fmt, n)
    if _act(b, "n_word_ulp"):
        hi += 1
    Yh = b.const("RNH", hi)
    Yl = None if lo is None else b.const("RNL", lo)

    def up():
        gt1 = b.icmplt(ONE, cl.ax)
        return b.sel(ZERO, ONE, gt1) if n < 0 else gt1
    core = pow_core(b, k_, cl, Yh, Yl, Fraction(1, abs(n)), negres=negres,
                    sgnw=sgnw, up=up, exact_tl=False)
    b.phase = "special"
    bits, fl = core.bits, core.fl

    def sgn(v):
        return v if sgnw is None else b.ixor(v, sgnw)
    bits = b.sel(sgn(INF if n > 0 else ZERO), bits, cl.isinf)
    fl = b.sel(INX if _act(b, "n_row_loud") else ZERO, fl, cl.isinf)
    zsign = sgnw
    if not odd and _act(b, "rootn_m0_neg"):
        zsign = b.iand(cl.x, b.const("SIGN", fmt.sign_mask))
    zb = ZERO if n > 0 else INF
    bits = b.sel(zb if zsign is None else b.ixor(zb, zsign), bits, cl.iszero)
    fl = b.sel(DIVZ if n < 0 else ZERO, fl, cl.iszero)
    if not odd:
        negnz = b.sel(ZERO, b.sel(ZERO, cl.neg, cl.iszero), cl.isnan)
        bits = b.sel(QNAN, bits, negnz)
        fl = b.sel(INVALID, fl, negnz)
    bits = b.sel(QNAN, bits, cl.isnan)
    fl = b.sel(b.sel(INVALID, ZERO, cl.issnan), fl, cl.isnan)
    return bits, fl


def _build_compound(b: Build, x):
    """compound(x, n) = (1 + x)^n: X = 1 + x as TwoSum's exact double word, the
    logarithm's log1p reduction on x itself with the low word u_l in a
    correction (_pow_logarithm, fn "compound"), Y = n as pown's (one or two
    words), never negative, `ex` carrying u_l = 0 (pow_core), the rule beside 1
    on the side of 1 + x > 1 iff x > 0 (inverted for n < 0), and compound's
    rows: x = +-inf (+inf for n > 0, else 0), x = +-0 (1), x = -1 (+0 for n >
    0, else +inf with divideByZero), x < -1 invalid, a NaN. The plants
    compound_onep_rounded (u_l dropped: 1 + x rounded before the logarithm),
    n_word_ulp, n_low_dropped and n_row_loud. Returns (result, flag word)."""
    fmt, n = b.fmt, b.meta["n"]
    k_ = _pow_words(b)
    ONE, ZERO, INF, QNAN = k_["ONE"], k_["ZERO"], k_["INF"], k_["QNAN"]
    INVALID, INX = k_["INVALID"], k_["INX"]
    DIVZ = k_["ib"](sf.FLAG_DIVZERO, "FL_DIVZERO")
    b.phase = "classify"
    cl = _classify_common(b, k_)
    b.phase = "front"
    hi, lo = _pow_int_words(fmt, n)
    if _act(b, "n_word_ulp"):
        hi += 1
    if _act(b, "n_low_dropped"):
        lo = None
    Yh = b.const("NH", hi)
    Yl = None if lo is None else b.const("NL", lo)

    def up():                                         # 1 + x > 1 iff x > 0
        return cl.neg if n < 0 else b.sel(ZERO, ONE, cl.neg)
    core = pow_core(b, k_, cl, Yh, Yl, Fraction(abs(n)), negres=None,
                    sgnw=None, up=up)
    b.phase = "special"
    bits, fl = core.bits, core.fl
    NEGONE = b.const("NEGONE", sf.one_bits(fmt, 1))
    bits = b.sel(INF if n > 0 else ZERO, bits, cl.isinf)
    fl = b.sel(INX if _act(b, "n_row_loud") else ZERO, fl, cl.isinf)
    bits = b.sel(ONE, bits, cl.iszero)
    fl = b.sel(ZERO, fl, cl.iszero)
    m1 = b.cmpeq(cl.x, NEGONE)
    bits = b.sel(ZERO if n > 0 else INF, bits, m1)
    fl = b.sel(DIVZ if n < 0 else ZERO, fl, m1)
    below = b.cmplt(cl.x, NEGONE)
    bits = b.sel(QNAN, bits, below)
    fl = b.sel(INVALID, fl, below)
    bits = b.sel(QNAN, bits, cl.isnan)
    fl = b.sel(b.sel(INVALID, ZERO, cl.issnan), fl, cl.isnan)
    return bits, fl


def _build_pow_small(name, fmt, rnd, n):
    """The fragments at n = 0 and n = 1, which need no core (the study's 2.1):
    n = 0: pown 1 and compound 1 (invalid below -1), a signalling NaN invalid;
    n = 1: pown and rootn x itself (a NaN quiet, invalid for a signalling
    one), compound 1 + x rounded once, inexact exactly where TwoSum's error is
    not zero, overflow only where the sum is infinite (rup at x = max), x = -1
    answered +0 under every attribute (1 + (-1) is -0 under rdn: the study's
    3.6, item 3), x < -1 invalid. family "small", inputs ("a",), 6 to 26
    instructions."""
    b = Build(fmt, rnd, f"{name}-{fmt.name}-{sf.RND_NAMES[rnd]}-n{n}")
    b.inputs = ("a",)
    b.meta.update(fn=name, n=n, family="small", G=GUARD[fmt.name], plant=None)
    k_ = _pow_words(b)
    ZERO, ONE, INF, QNAN = k_["ZERO"], k_["ONE"], k_["INF"], k_["QNAN"]
    INVALID, INX, OVFINX = k_["INVALID"], k_["INX"], k_["OVFINX"]
    b.phase = "classify"
    cl = _classify_common(b, k_)
    x = cl.x
    b.phase = "special"
    NEGONE = b.const("NEGONE", sf.one_bits(fmt, 1))
    if n == 0:
        bits = b.sel(QNAN, ONE, cl.issnan)
        fl = b.sel(INVALID, ZERO, cl.issnan)
        if name == "compound":
            below = b.cmplt(x, NEGONE)
            bits = b.sel(QNAN, bits, below)
            fl = b.sel(INVALID, fl, below)
        return b.finish(bits, fl)
    if name in ("pown", "rootn"):
        bits = b.sel(QNAN, x, cl.isnan)
        fl = b.sel(INVALID, ZERO, cl.issnan)
        return b.finish(bits, fl)
    s = b.add(ONE, x, rnd)
    _sn, err = b.two_sum(ONE, x)
    fl = b.sel(ZERO, INX, b.cmpeq(err, ZERO))
    fl = b.sel(OVFINX, fl, b.cmpeq(s, INF))
    bits = s
    bits = b.sel(INF, bits, cl.isinf)
    fl = b.sel(ZERO, fl, cl.isinf)
    bits = b.sel(ZERO, bits, b.cmpeq(x, NEGONE))
    below = b.cmplt(x, NEGONE)
    bits = b.sel(QNAN, bits, below)
    fl = b.sel(INVALID, fl, below)
    bits = b.sel(QNAN, bits, cl.isnan)
    fl = b.sel(b.sel(INVALID, ZERO, cl.issnan), fl, cl.isnan)
    return b.finish(bits, fl)


# the builders of the integer operand's three, a table of their own (M4's
# _INV_TW_BUILDERS' precedent: _POW_BUILDERS stays pow and powr, and the
# harness's FUNCS the two): builder(b, x) -> (result, flag word), given a Build
# whose meta["n"] is the checked integer operand
_POW_N_BUILDERS = {"pown": _build_pown, "rootn": _build_rootn,
                   "compound": _build_compound}

POW_PLANTS.update({
    # parcel M3G2's: the study's two, then one each of the checks the study's
    # table leaves bare (n_low_dropped: the low word of fp64's n above 2^53;
    # n_word_ulp: the constants' check of the n words; n_row_loud: seq's flag
    # byte on an n-keyed row). A plant the build cannot reach (rootn_m0_neg at
    # an odd n or in pown, n_low_dropped in rootn) is refused by name.
    "rootn_m0_neg": "rootn(-0, 2) answered -0 (squareRoot's row): the sign of "
                    "x, not +0, for an even n",
    "compound_onep_rounded": "1 + x rounded before the logarithm, its low "
                             "word u_l dropped",
    "n_low_dropped": "n_l left out of Y at fp64 above 2^53 (Y = n_h alone): "
                     "the same fragment where n_l is absent",
    "n_word_ulp": "the word of n (pown, compound) or of 1/n (rootn) one ulp "
                  "off",
    "n_row_loud": "the x = +-inf row's flag word left inexact (pown, rootn, "
                  "compound): the answer right, a flag raised",
})

# Faults of the first-order budget (parcel M3G3), a table of its own and not
# POW_PLANTS' keys: build, fragment and build_pow_core accept a key of either
# (_pow_args), and the tests of the other parcels read POW_PLANTS whole. They
# act where the plan has B1 or B2 (fp64: plan_pow gives both 0 at fp128 and
# fp256), by _pow_setup, and are refused by name where they do not
# (_check_pow_plant_fired).
_POW_BUDGET_PLANTS = {
    "bound_tight": "Bv's |t| and |Y k| terms dropped at fp64 (a uniform "
                   "2^-(p+G)): the plan's B1 and B2 set to 0",
    "zone_bound_off": "the design before send-back 1 at fp64: Bv's |Y k| term "
                      "dropped (B2 set to 0, B1 kept)",
}


# ---- fp32: the triple word, pow and powr (parcel M3F1) builds here ----


def _pow_refuse(name, fmt, n):
    """The refusals by name of the double word's paths: fp32 (the double
    word's core is not built there; the five at fp32 are the triple word,
    through build), a name not built (saying whose it is), an
    integer operand given to pow or powr, and, for pown, rootn and compound
    (parcel M3G2), n missing or not an int64 (pow_n's)."""
    if fmt.name == "fp32":
        raise ValueError(f"{name} at fp32 is not built on the double word's "
                         f"core: the five at fp32 are the triple word "
                         f"(build)")
    built = tuple(_POW_BUILDERS) + tuple(_POW_N_BUILDERS)
    if name not in built:
        raise ValueError(f"{name!r} is not built yet: it is parcel "
                         f"{_POW_PARCEL[name]}'s ({', '.join(built)} "
                         f"{'is' if len(built) == 1 else 'are'} built)")
    if name in _POW_N_BUILDERS:
        # parcel M3G2: n is a constant of the fragment, required
        if n is None:
            raise ValueError(f"{name} needs its integer operand n: a constant "
                             f"of the fragment (n=...)")
        pow_n(name, n)
    elif n is not None:
        raise ValueError(f"{name} takes no integer operand (n = {n!r}): "
                         f"its second operand is an input")


def _check_pow_plant_fired(b: Build):
    """A plant of POW_PLANTS whose fault the build never reached is refused by
    name (a fault of powr's in pow): _check_inv_plant_fired's rule."""
    plant = b.meta.get("plant")
    if plant == "two_sum_all" and b._eft["two_sum"]:
        b._fired.add(plant)          # Build.fast_two_sum acts on it itself
    # parcel M3G3: the budget's two plants (_POW_BUDGET_PLANTS) are refused
    # the same way where B1 and B2 are 0 (fp128 and fp256)
    if (plant in POW_PLANTS or plant in _POW_BUDGET_PLANTS) \
            and plant not in b._fired:
        raise ValueError(f"plant {plant!r} does not apply to "
                         f"{b.meta['fn']} at {b.fmt.name}: the fault is not "
                         f"reached")


def _pow_args(name, fmt, rnd, plant, guard, n):
    if fmt not in FORMATS:
        raise ValueError(f"{fmt!r} is not one of the four formats")
    if rnd not in sf.RND_NAMES:
        raise ValueError(f"rounding attribute {rnd!r} is not one of the five")
    _pow_refuse(name, fmt, n)
    # parcel M3G3: a key of POW_PLANTS or of _POW_BUDGET_PLANTS
    if plant is not None and plant not in POW_PLANTS \
            and plant not in _POW_BUDGET_PLANTS:
        raise ValueError(f"unknown plant {plant!r}: "
                         f"{', '.join(list(POW_PLANTS) + list(_POW_BUDGET_PLANTS))}")
    return GUARD[fmt.name] if guard is None else guard


def _pow_setup(name, fmt, rnd, G, shift, plant, n=None):
    P = plan_pow(fmt, G)
    b = Build(fmt, rnd, f"{name}-{fmt.name}-{sf.RND_NAMES[rnd]}")
    if plant == "log_short":
        P.GL = P.G
        P.KL, P.DL = plan_log(fmt, P.G)
        b._fired.add(plant)          # the plan is where the fault is
    # parcel M3G3: the budget's plants act on the plan's B1 and B2, which are
    # not 0 at fp64 alone (a fault of a coefficient that is 0 is not reached)
    if plant == "bound_tight" and (P.B1 or P.B2):
        P.B1 = P.B2 = Fraction(0)
        b._fired.add(plant)
    if plant == "zone_bound_off" and P.B2:
        P.B2 = Fraction(0)
        b._fired.add(plant)
    b.meta.update(fn=name, G=P.G, GL=P.GL, GE=P.GE, KL=P.KL, DL=P.DL, KE=P.KE,
                  DE=P.DE, B1=P.B1, B2=P.B2, shift=shift, plant=plant,
                  family="double word", N=N, n=n)
    return b


def _build_pow_family(name, fmt, rnd, G, shift, plant, n=None):
    """One of POW_NAMES, built: a Build with its inputs named (("a", "b") = (x,
    y) for pow and powr, ("a",) = x for pown, rootn and compound), its meta
    set, its front end (_POW_BUILDERS[name], or _POW_N_BUILDERS[name]: parcel
    M3G2's, n a constant, n = 0 and 1 the small fragments with no core)
    called with the input refs, and the Build finished."""
    if name in _POW_N_BUILDERS and n in (0, 1):
        # parcel M3G2: the small fragments have no core and no plant
        if plant is not None:
            raise ValueError(f"plant {plant!r} does not apply to {name} at "
                             f"{fmt.name}, n = {n}: the small fragment has "
                             f"no core")
        return _build_pow_small(name, fmt, rnd, n)
    b = _pow_setup(name, fmt, rnd, G, shift, plant, n)
    if name in _POW_N_BUILDERS:
        b.inputs = ("a",)                    # parcel M3G2: x; n is a constant
        bits, fl = _POW_N_BUILDERS[name](b, ("in", "a"))
    else:
        b.inputs = ("a", "b")
        bits, fl = _POW_BUILDERS[name](b, *[("in", i) for i in b.inputs])
    b.finish(bits, fl)
    _check_pow_plant_fired(b)
    return b


def build_pow_core(fmt: FpFormat, rnd: int = RNE, *, G=None, plant=None,
                   double=False) -> Build:
    """The core alone, as build_inv_core() is M4's: a Build whose inputs are
    ("a", "b") = (x, y), or ("a", "b", "c") = (x, y_h, y_l) with double=True (Y
    a double word: the path pown at fp64 takes, parcel M3G2's), whose result is
    V_h and whose flags are V_l (so nothing compiles it, and Build.run() reads
    it; a lane is a tuple in inputs order). It is pow_core on |x| with no front
    end: no sign word, and the rule beside 1 on the side of |x| > 1 alone, as
    y's sign is the front's; x must be a finite nonzero lane the screens do not
    take, which the core requires. `G` overrides the guard, `plant` is one of
    the faults pow_core acts on (the exact_*, bound_loose, midpoint_unmarked,
    mark_silenced, near_one_gate_off, side_rule_off, screen_low, screen_ulp,
    log_table_entry, il2h_ulp, log_short and two_sum_all); any other of POW_PLANTS is
    refused by name. Meta fn is "pow_core"."""
    G = _pow_args("pow", fmt, rnd, plant, G, None)
    b = _pow_setup("pow_core", fmt, rnd, G, 0, plant)
    b.inputs = ("a", "b", "c") if double else ("a", "b")
    k_ = _pow_words(b)
    b.phase = "classify"
    cl = _classify_common(b, k_)
    yh = ("in", "b")
    yl = ("in", "c") if double else None
    ybound = b.iand(yh, k_["ABSM"])

    def up():
        return b.icmplt(k_["ONE"], cl.ax)
    core = pow_core(b, k_, cl, yh, yl, ybound, negres=None, sgnw=None, up=up)
    _check_pow_plant_fired(b)
    return b.finish(core.Vh, core.Vl)


# ---- pow and powr: the constants, checked -------------------------------------
#
# check_pow_constants asks the BUILT fragment's words, by role, of enclosures
# that share nothing with the generator or with mpmath (the rules of the six's
# check, _why_not, and the shapes of M4's):
#
#   the logarithm (GL)   log(16/C_j) in two words from the atanh series in
#                        integers (_check_log16), the tail's and head's
#                        coefficients (-1)^i/(i+1), 1/ln 2 in two words
#                        (_check_inv_ln2) and its negations, the reduction's
#                        words (16, 1/16, -MAGIC/16, 1/2, -1, the smallest
#                        normal, 2^p, MAGIC)
#   the exponential (GE) ln 2 in two words (_check_ln2) and its negations,
#                        2^(j/8) in two words (_check_two_to_eighth), the
#                        coefficients 1/(i+1)! of (e^r - 1)/r, 8, -1/8, 2^-4
#   the plan             GL = G + ceil(log2 T_f) + 2 stepped down to what the
#                        polynomial reaches, T_f = max(emax + 2, p - emin + 2),
#                        and (KL, DL, KE, DE), again from exact rationals; B1
#                        and B2 from whether GL reached its target
#   the bound            B1 (2^-(2p-6)), B2 (the upward rounding of 2^-(2p-5)),
#                        BREL 2^-(p+G)
#   the rest             the screens (emax + 2 and emin - p - 2), 2^-(p+3), the
#                        neighbours of 1 under each attribute, the overflow and
#                        underflow responses, the integrality's words, the
#                        flag words, and every integer word from the IEEE
#                        fields (the reduction's and the scale's offsets) - these
#                        also where they act, on lanes pow(2, n/8) (the scale
#                        is _check_pow_scale's: parcel M1's _check_scale reads
#                        a one-input exp2 and does not fit a two-input build)
#
# A role the check does not ask for is a finding ("derived but not checked"),
# and so is a word the fragment holds that has none.

_POW_FLAG_WORDS = {"FL_INVALID": 0x01, "FL_DIVZERO": 0x02,
                   "FL_INEXACT": 0x10, "FL_UNDER_INEXACT": 0x18,
                   "FL_OVER_INEXACT": 0x14, "FL_MARK": 0x80}
# the small integers: I<v> roles, and why each is held
_POW_SMALL_INTS = (1, 2, 3, 4, 7)    # INT1; bit 1 (the integrality's parity,
                                     # the table's); T_BITS; the table's bit 2;
                                     # N - 1 (the exact rule's j = 0 test)


def _check_pow_plan(fmt, G):
    """(want, GL, (KL, DL), (KE, DE), B1, B2): the plan again, from exact
    rationals and the IEEE fields: T_f from emax and emin read off the exponent
    width, GL the first of want, want - 1, ... that the double word's floor
    (12 u^2 under 2^-(p+GL+2)) lets the polynomial reach, down to G; the
    exponential's from _check_plan (the independent ln 2)."""
    p = fmt.prec
    ew, _mw = _TRIG_FIELDS[fmt.name]
    emax, emin = 2 ** (ew - 1) - 1, 2 - 2 ** (ew - 1)
    tf = max(emax + 2, p - emin + 2)
    extra = 0
    while 2 ** extra < tf:
        extra += 1
    want = G + extra + 2
    GL = want
    u = Fraction(1, 2 ** p)
    while GL > G and 12 * u * u >= Fraction(1, 2 ** (p + GL + 2)):
        GL -= 1
    KD = _check_plan_log(fmt, "double word", GL)
    KDe = _check_plan(fmt, "double word", G + 2, _check_ln2()[1])
    short = GL != want
    B1 = Fraction(1, 2 ** (2 * p - 6)) if short else Fraction(0)
    B2 = Fraction(1, 2 ** (2 * p - 5)) if short else Fraction(0)
    return want, GL, KD, KDe, B1, B2


# parcel M3G2: the plan is a function of (fmt, G) alone and the check asks it
# again for every fragment (0.4 s at fp256): asked once
_check_pow_plan_cached = functools.lru_cache(maxsize=None)(_check_pow_plan)


def _check_pow_neighbour(rnd, sign, away, p):
    """The value (a Fraction) that 1 +- 2^-(p+2) (above 1 where `away`),
    negated where `sign`, rounds to under `rnd` into the format's neighbours
    of 1 (1 - 2^-p, 1, 1 + 2^-(p-1)), by the rules alone."""
    below, up = 1 - Fraction(1, 2 ** p), 1 + Fraction(1, 2 ** (p - 1))
    if rnd in (RNE, RMM):
        mag = Fraction(1)
    else:
        # the magnitude's direction: toward zero keeps it down, away from zero
        # up; rdn and rup are one or the other by the sign
        toward_zero = rnd == RTZ or (rnd == RDN and not sign) \
            or (rnd == RUP and sign)
        if toward_zero:
            mag = Fraction(1) if away else below
        else:
            mag = up if away else Fraction(1)
    return -mag if sign else mag


def _check_pow_responses(fmt, rnd, sign):
    """(overflow response, underflow response) as encodings for a result of
    sign `sign` (3 2^emax, and 2^(emin - mw - 2): a quarter of the least
    subnormal), by the rules alone and the IEEE fields."""
    ew, mw = _TRIG_FIELDS[fmt.name]
    S = 1 << (ew + mw)
    inf = ((1 << ew) - 1) << mw
    mx = (((1 << ew) - 2) << mw) | ((1 << mw) - 1)
    sg = S if sign else 0
    if rnd in (RNE, RMM):
        ovf, unf = inf | sg, sg
    elif rnd == RTZ:
        ovf, unf = mx | sg, sg
    elif rnd == RDN:
        ovf = (inf | sg) if sign else mx
        unf = (S | 1) if sign else 0
    else:
        ovf = mx | sg if sign else inf
        unf = sg if sign else 1
    return ovf, unf


def _check_pow_scale(b: Build, findings):
    """The scale offsets, the fixed grid's words and the table's wiring,
    where they act: lanes pow(2, n/8) (x = 2 and y = n/8 exact, so t = n/8
    exactly) over the range of k, each run through the unpruned body, its
    probes against exact values. -> lanes run."""
    fmt, p, mw = b.fmt, b.fmt.prec, b.fmt.man_w
    ew, _mw = _TRIG_FIELDS[fmt.name]
    emin = 2 - 2 ** (ew - 1)
    emax = 2 ** (ew - 1) - 1
    bias = emax
    OFF = b.meta["OFF"]
    two = (bias + 1) << mw
    ks = [emin - p - 2, emin - 2, emin - 1, emin, emin + 1, emin + p, -2, -1,
          0, 1, 2, emax - 1, emax, emax + 1]
    ns = [8 * k + j for k in ks for j in (0, 3, 5, 7)]
    ns += [8 * k + 1 for k in range(-9, 10, 3)]
    tag = f"{b.meta['fn']} {fmt.name} {sf.RND_NAMES[b.rnd]}"
    ran = 0
    for n in ns:
        if abs(n) >= 2 ** (p - 1):
            continue
        y = _enc_exact(fmt, Fraction(n, 8))
        _res, _fl, pr = b.run((two, y), ("nf", "th", "tl", "Ek", "S1", "S2",
                                         "rp", "sub_p", "klt", "Cu", "hu",
                                         "Th", "Tl"))
        t = _dec(fmt, pr["th"]) + _dec(fmt, pr["tl"])
        if t != Fraction(n, 8):
            findings.append(f"{tag} n = {n}: t = {t} for x = 2, y = n/8: the "
                            f"logarithm of 2 is not exactly 1")
            continue
        got_n = _dec(fmt, pr["nf"])
        if got_n != n:
            findings.append(f"{tag}: n = {n} was reduced to {got_n}")
            continue
        k, j = n // 8, n % 8
        ran += 1
        where = f"{tag} n = {n} (k = {k})"
        if pr["Ek"] != k + bias + OFF:
            findings.append(f"{where}: Ek = {pr['Ek']}, want "
                            f"{k + bias + OFF}")
        for nm, kk in (("S1", k // 2), ("S2", k - k // 2)):
            u = sf.unpack(fmt, pr[nm])
            if (u.kind != sf.NORM or u.sign or u.m != 1 << mw
                    or u.e + mw != kk):
                findings.append(f"{where}: {nm} = {pr[nm]:#x} is not 2^{kk}")
        if pr["rp"] != 0:
            findings.append(f"{where}: t = n/8, and the remainder is "
                            f"{pr['rp']:#x}, not 0")
        for nm, truth in (("sub_p", k <= emin), ("klt", k < emin)):
            if (pr[nm] == sf.one_bits(fmt)) != truth or pr[nm] not in (
                    0, sf.one_bits(fmt)):
                findings.append(f"{where}: {nm} = {pr[nm]:#x}, want {truth}")
        if k <= emin:
            cu = Fraction(2) ** (emin - k) if k < emin else Fraction(1, 16)
            if _dec(fmt, pr["Cu"]) != cu:
                findings.append(f"{where}: Cu is not {cu}")
            if "hu" in pr and _dec(fmt, pr["hu"]) != \
                    Fraction(2) ** (emin - p - k):
                findings.append(f"{where}: u/2 is not 2^{emin - p - k}")
        for nm, role in (("Th", f"TH{j}"), ("Tl", f"TL{j}")):
            if pr[nm] != b.words[b.roles[role][1]]:
                findings.append(f"{where}: the table read for j = {j} is not "
                                f"{role}")
    return ran


def _check_pow_build(b: Build, findings, scale=True):
    """Every derived constant of one built pow-family routine (or core) against
    its independent derivation, by role, and, with `scale`, the scale words
    where they act. -> (constants checked, lanes run)."""
    fmt, p, W = b.fmt, b.fmt.prec, b.fmt.width
    fn, G = b.meta["fn"], b.meta["G"]
    ew, mw = _TRIG_FIELDS[fmt.name]
    emax, emin = 2 ** (ew - 1) - 1, 2 - 2 ** (ew - 1)
    bias = emax
    tag, verify, point, seen, count = _verifier(b, findings)

    def bits_are(role, want):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            return
        count[0] += 1
        got = b.words[b.roles[role][1]]
        if got != want:
            findings.append(f"{tag} {role}: {got:#x} is not {want:#x}")

    def held_only_if(role, cond, why):
        seen.add(role)
        if (role in b.roles) != cond:
            findings.append(f"{tag}: {role} is {'held' if not cond else 'not held'}"
                            f", {why}")

    # ---- the plan, from exact rationals ----
    want, GL, (KL, DL), (KE, DE), B1, B2 = _check_pow_plan_cached(fmt, G)
    m = b.meta
    if (m["GL"], m["GE"]) != (GL, G + 2):
        findings.append(f"{tag}: (GL, GE) = {(m['GL'], m['GE'])} is not the "
                        f"re-derived {(GL, G + 2)}")
    if (m["KL"], m["DL"], m["KE"], m["DE"]) != (KL, DL, KE, DE):
        findings.append(f"{tag}: the plan {(m['KL'], m['DL'], m['KE'], m['DE'])}"
                        f" is not the re-derived {(KL, DL, KE, DE)}")
    if (m["B1"], m["B2"]) != (B1, B2):
        findings.append(f"{tag}: (B1, B2) = {(m['B1'], m['B2'])} is not the "
                        f"re-derived {(B1, B2)}")
    shift = m["shift"]
    # ---- the logarithm's words (GL) ----
    magic_bits = ((bias + p - 1) << mw) | (1 << (mw - 1))
    magic = Fraction(3, 2) * 2 ** (p - 1)
    point("MAGIC", magic)
    point("SIXTEEN", 16)
    point("SIXTEENTH", Fraction(1, 16))
    point("NMAGIC16", -magic / 16)
    point("HALF", Fraction(1, 2))
    point("NEGONE", -1)
    if fn == "compound":
        # parcel M3G2: log1p's reduction has no subnormal scaling
        held_only_if("MINN", False, "log1p's reduction (compound) does not "
                                    "scale a subnormal")
        held_only_if("P2P", False, "log1p's reduction (compound) does not "
                                   "scale a subnormal")
    else:
        point("MINN", Fraction(2) ** emin)
        point("P2P", Fraction(2) ** p)
    for j in range(N):
        lo, hi = _check_log16(16 if j == 0 else 8 + j)
        w = verify(f"LH{j}", "rn", lo, hi)
        verify(f"LL{j}", "rn", lo - w, hi - w)
    for i in range(KL, DL + 1):
        c = Fraction((-1) ** i, i + 1)     # the log1p series, again
        verify(f"LY{i}", "rn", c, c)
    for i in range(KL):
        rest = Fraction((-1) ** i, i + 1)
        w = verify(f"LCH{i}", "rn", rest, rest)
        rest -= w
        role = f"LCL{i}"
        if rest != 0:
            verify(role, "rn", rest, rest)
        else:
            held_only_if(role, False, "but the coefficient is exact in one "
                                      "word")
    lo, hi = _check_inv_ln2()
    w0 = verify("IL2H", "rn", lo, hi)
    point("NIL2H", w0, negated=True)
    verify("NIL2L", "rn", lo - w0, hi - w0, negated=True)
    # ---- the exponential's (GE) ----
    point("EIGHT", 8)
    point("NINV8", Fraction(-1, 8))
    l2lo, l2hi = _check_ln2()
    w0 = verify("LN2H", "rn", l2lo, l2hi)
    point("NLN2H", w0, negated=True)
    verify("NLN2L", "rn", l2lo - w0, l2hi - w0, negated=True)
    for j in range(N):
        lo, hi = _check_two_to_eighth(j)
        w = verify(f"TH{j}", "rn", lo, hi)
        verify(f"TL{j}", "rn", lo - w, hi - w)
    for i in range(KE, DE + 1):
        c = Fraction(1, math.factorial(i + 1))
        verify(f"EY{i}", "rn", c, c)
    for i in range(KE):
        rest = Fraction(1, math.factorial(i + 1))
        w = verify(f"ECH{i}", "rn", rest, rest)
        rest -= w
        if rest != 0:
            verify(f"ECL{i}", "rn", rest, rest)
        else:
            held_only_if(f"ECL{i}", False, "but the coefficient is exact in "
                                           "one word")
    point("C0", Fraction(1, 16))
    # ---- the bound ----
    point("BREL", Fraction(2) ** (-(p + G) + shift))
    held_only_if("B1", bool(B1), "B1 is 0 where GL reached its target")
    # parcel M3G2: pown, rootn and compound hold the word YB2 (|n| B2 or B2 /
    # |n|, upward) in place of B2 and its product with |y|: _check_pow_n_roles
    n_keyed = fn in POW_INT_NAMES
    held_only_if("B2", bool(B2) and not n_keyed, "B2 is 0 where GL reached "
                 "its target, and the integer operand's three hold YB2")
    if B1:
        verify("B1", "rn", B1 * 2 ** shift, B1 * 2 ** shift)
    if B2 and not n_keyed:
        verify("B2", "ru", B2 * 2 ** shift, B2 * 2 ** shift)
    # ---- the screens, the gate, the neighbours of 1, the responses ----
    point("TOVF", emax + 2)
    point("TUNF", emin - p - 2)
    point("TINYT", Fraction(1, 2 ** (p + 3)))
    # parcel M3G2: pown and rootn are negative where x is and n is odd
    neg_result = fn == "pow" or (fn in ("pown", "rootn")
                                 and b.meta["n"] % 2 != 0)
    for sign in ((0, 1) if neg_result else (0,)):
        for away in (0, 1):
            role = f"NB{sign}{away}"
            point(role, _check_pow_neighbour(b.rnd, sign, away, p))
    for sign, tail in ((0, "_P"), (1, "_N")):
        ovf, unf = _check_pow_responses(fmt, b.rnd, sign)
        if sign == 0 or neg_result:
            bits_are("OVFB" + tail, ovf)
            bits_are("UNFB" + tail, unf)
    # ---- the words every routine has, from the IEEE fields ----
    full = (1 << W) - 1
    point("ZERO", 0)
    point("ONE", 1)
    bits_are("INT1", 1)
    bits_are("ABSM", full ^ (1 << (W - 1)))
    bits_are("INF", ((1 << ew) - 1) << mw)
    bits_are("QNAN", (((1 << ew) - 1) << mw) | (1 << (mw - 1)))
    bits_are("QBIT", 1 << (mw - 1))
    bits_are("SIGN_SHIFT", W - 1)
    bits_are("MANTISSA_WIDTH", mw)
    bits_are("MANTISSA_MASK", (1 << mw) - 1)
    if neg_result or (n_keyed and "SIGN" in b.roles):
        bits_are("SIGN", 1 << (W - 1))
    for role, v in _POW_FLAG_WORDS.items():
        if role in b.roles or (role == "FL_DIVZERO" and fn != "pow_core"):
            bits_are(role, v)
    for v in _POW_SMALL_INTS:
        if f"I{v}" in b.roles:
            bits_are(f"I{v}", v)
    # the reduction's and the scale's offsets, from MAGIC's encoding
    bits_are("K_OFFSET", magic_bits - bias)
    if fn == "compound":
        held_only_if("K_OFFSET_SUB", False, "log1p's reduction (compound) "
                                            "does not scale a subnormal")
    else:
        bits_are("K_OFFSET_SUB", magic_bits - bias - p)
    bits_are("C_WRAP", magic_bits + 9)
    OFF = p + 8
    if (bias + OFF) % 2:
        OFF += 1
    if m.get("OFF") != OFF:
        findings.append(f"{tag}: OFF = {m.get('OFF')} is not the re-derived "
                        f"{OFF}")
    bits_are("KOFFSET", magic_bits - 8 * (bias + OFF))
    bits_are("KBIAS1", bias - (bias + OFF) // 2)
    bits_are("K_EMIN_P1", emin + bias + OFF + 1)
    bits_are("K_EMIN", emin + bias + OFF)
    kd = emin + 2 * bias + OFF
    bits_are("K_KD", kd)
    if b.rnd in (RNE, RMM):
        bits_are("K_KD_P", kd - p)        # the half grid: nearest attributes
    else:
        held_only_if("K_KD_P", False, "the half grid is the nearest "
                                      "attributes'")
    bits_are("K_SUBMIN", emin - p + 1 + bias + OFF)
    if fn == "pow":
        point("P2PM2", Fraction(2) ** (p - 2))
        point("P2PM1", Fraction(2) ** (p - 1))
        point("P2P_Y", Fraction(2) ** p)
    if fn in _POW_ROLE_CHECKS:
        _POW_ROLE_CHECKS[fn](b, tag, verify, point, bits_are, held_only_if)
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    used = {s[1] for i in b.live_indices() for s in b.body[i][2]
            if s[0] == "w"}
    nameless = sorted(n for n in used - {ref[1] for ref in b.roles.values()})
    if nameless:
        findings.append(f"{tag}: words the fragment holds with no role: "
                        f"{[(n, hex(b.words[n])) for n in nameless]}")
    if scale and fn in ("pow", "powr"):
        lanes = _check_pow_scale(b, findings)
    elif scale and n_keyed:
        lanes = _check_pow_n_scale(b, findings)
    else:
        lanes = 0
    return count[0], lanes


# the role checks of each function beyond the common ones: _POW_ROLE_CHECKS[fn]
# (b, tag, verify, point, bits_are); parcel M3G2 assigns its own at its anchor
_POW_ROLE_CHECKS = {}


# ---- pown, rootn and compound: the constants, checked (parcel M3G2) ------------
#
# check_pow_n_constants is check_pow_constants' shape for the three of an
# integer operand: every fragment of the n list (POW_CHECK_NS), through
# _check_pow_build's common roles (the logarithm's and the exponential's words,
# the plan, the bound, the screens, the neighbours of 1, the responses, the
# IEEE-field integers) and the roles of their own, below. n = 0 and n = 1 are
# the small fragments, whose used words are checked by _check_pow_small. A word
# with no role is a finding, and so is a role not asked for ("derived but not
# checked").
#
#   NH, NL     n_h = RN(n) and n_l = RN of the rest, of the exact integer n
#              (pown, compound): the sum is n; NL is absent where n fits p bits
#   RNH, RNL   RN(1/n) and RN of the rest, of the exact rational 1/n (rootn);
#              RNL is absent where 1/n is one word (n a power of two)
#   YB2        the upward rounding of |n| B2 2^shift (pown, compound) or of
#              B2 2^shift / |n| (rootn), where B2 is not 0 (fp64) and absent
#              where it is (fp128, fp256); B2's own word is absent
#   SMALL      15/256 (compound: below it the reduction is skipped), and
#   K_BIAS_MAGIC, K_CLAMP   the low word's 2^-k and its clamp (compound),
#              from MAGIC's encoding

# the n list of the golden stage and of --only pow-n: n = 0 and 1 (the small
# fragments), the sign and parity classes, a power of two (8: the scale words
# at every j of rootn), a mid value, the 32-bit and 64-bit edges and 2^53 + 1
# (n_l = 1 at fp64: the double-word Y)
POW_CHECK_NS = (0, 1, 2, -2, 3, -3, 8, 17, 1000, 2 ** 31 - 1, 2 ** 63 - 1,
                -2 ** 63, 2 ** 53 + 1)
_POW_CHECK_NS_WIDE = (0, 1, 3, -3, 17, -2 ** 63)       # fp128 and fp256


def pow_check_ns(name, fmt):
    """The n list of `name` at `fmt`: POW_CHECK_NS (13 n) at fp64, the 6 of
    (0, 1, 3, -3, 17, -2^63) at fp128 and fp256; rootn has no n = 0."""
    ns = POW_CHECK_NS if fmt.name == "fp64" else _POW_CHECK_NS_WIDE
    return tuple(n for n in ns if not (name == "rootn" and n == 0))


def pow_check_attrs(fmt, n):
    """The attributes of the n-keyed fragments the golden stage builds: all
    five at n = 0, 1 (small), 3, -3 and one large n (2^53 + 1 at fp64, -2^63
    above), rne and rtz at the others."""
    big = 2 ** 53 + 1 if fmt.name == "fp64" else -2 ** 63
    return sf.RND_MODES if n in (0, 1, 3, -3, big) else (RNE, RTZ)


def _check_pow_n_roles(b, tag, verify, point, bits_are, held_only_if):
    """The roles of pown, rootn and compound beyond the common ones (the
    section's comment): `held_only_if(role, held, why)` is _check_pow_build's."""
    fmt, p = b.fmt, b.fmt.prec
    fn, n, G = b.meta["fn"], b.meta["n"], b.meta["G"]
    ew, mw = _TRIG_FIELDS[fmt.name]
    bias = 2 ** (ew - 1) - 1
    _want, GL, _KD, _KDe, _B1, B2 = _check_pow_plan_cached(fmt, G)
    shift = b.meta["shift"]

    def two_words(first, second, value):
        w = verify(first, "rn", value, value)
        rest = value - w
        if rest != 0:
            verify(second, "rn", rest, rest)
        else:
            held_only_if(second, False, "but the first word is the value")
    if fn == "rootn":
        two_words("RNH", "RNL", Fraction(1, n))
        yb = Fraction(1, abs(n))
    else:
        # n_h = RN(n) by integer arithmetic (ties to even: a tie is where
        # the "rn" rule of an enclosure cannot choose), n_l the rest exactly
        mag = abs(n)
        drop = max(0, mag.bit_length() - p)
        q, r = divmod(mag, 1 << drop)
        if 2 * r > 1 << drop or (2 * r == 1 << drop and q & 1):
            q += 1
        hi = (q << drop) * (1 if n > 0 else -1)
        point("NH", hi)
        if n - hi != 0:
            point("NL", n - hi)
        else:
            held_only_if("NL", False, "but n is the first word")
        yb = Fraction(abs(n))
    if B2:
        verify("YB2", "ru", yb * B2 * 2 ** shift, yb * B2 * 2 ** shift)
    else:
        held_only_if("YB2", False, "B2 is 0 where GL reached its target")
    if fn == "compound":
        point("SMALL", Fraction(15, 256))
        magic_bits = ((bias + p - 1) << mw) | (1 << (mw - 1))
        bits_are("K_BIAS_MAGIC", bias + magic_bits)
        bits_are("K_CLAMP", magic_bits + p + GL + 2)


_POW_ROLE_CHECKS.update({name: _check_pow_n_roles for name in POW_INT_NAMES})


def _check_pow_n_scale(b: Build, findings):
    """The scale offsets, the fixed grid's words and the table's wiring, where
    they act, on one-input lanes whose t is exactly known: pown and compound at
    x = 2^E (pown) or 2^E - 1 (compound) where t = n E is an integer (j = 0),
    rootn at x = 2^E where E / n is an exact multiple of 1/8 (n a power of
    two: every j at n = 8). A lane whose probes th + tl are not that t is not
    run. -> lanes run (_check_pow_scale's bodies, on a one-input build)."""
    fmt, p, mw = b.fmt, b.fmt.prec, b.fmt.man_w
    ew, _mw = _TRIG_FIELDS[fmt.name]
    emin = 2 - 2 ** (ew - 1)
    emax = 2 ** (ew - 1) - 1
    bias = emax
    OFF = b.meta["OFF"]
    fn, n = b.meta["fn"], b.meta["n"]
    ks = [emin - p - 2, emin - 2, emin - 1, emin, emin + 1, emin + p, -2, -1,
          0, 1, 2, emax - 1, emax, emax + 1]
    lanes = []                       # (x encoding, t exactly)
    for k in ks:
        for j in (0, 3, 4, 5, 7):
            t = Fraction(8 * k + j, 8)
            if fn == "rootn":
                E = t * n
            elif fn == "pown":
                E = t / n
            else:
                E = None             # compound: x = 2^E - 1, t = n E
            if fn == "compound":
                continue
            if E.denominator != 1 or not emin - p + 1 <= E <= emax:
                continue
            lanes.append((sf.round_pack(fmt, 0, 1, int(E), RNE)[0], t))
    if fn == "compound":
        for E in (1, 2, 3, 5, -1, -2, -3):
            x = _enc_exact(fmt, Fraction(2) ** E - 1)
            lanes.append((x, Fraction(n * E)))
    tag = f"{fn} {fmt.name} {sf.RND_NAMES[b.rnd]} n = {n}"
    ran = 0
    for x, t in lanes:
        _res, _fl, pr = b.run(x, ("nf", "th", "tl", "Ek", "S1", "S2", "rp",
                                  "sub_p", "klt", "Cu", "hu", "Th", "Tl"))
        if _dec(fmt, pr["th"]) + _dec(fmt, pr["tl"]) != t:
            continue
        n8 = int(_dec(fmt, pr["nf"]))
        if Fraction(n8, 8) != t or abs(t) >= _pow_t_reach(fmt) - 3:
            continue
        k, j = n8 // 8, n8 % 8
        ran += 1
        where = f"{tag} t = {t} (k = {k})"
        if pr["Ek"] != k + bias + OFF:
            findings.append(f"{where}: Ek = {pr['Ek']}, want "
                            f"{k + bias + OFF}")
        for nm, kk in (("S1", k // 2), ("S2", k - k // 2)):
            u = sf.unpack(fmt, pr[nm])
            if (u.kind != sf.NORM or u.sign or u.m != 1 << mw
                    or u.e + mw != kk):
                findings.append(f"{where}: {nm} = {pr[nm]:#x} is not 2^{kk}")
        if _dec(fmt, pr["rp"]) != 0:
            findings.append(f"{where}: t = n/8, and the remainder is "
                            f"{pr['rp']:#x}, not 0")
        for nm, truth in (("sub_p", k <= emin), ("klt", k < emin)):
            if (pr[nm] == sf.one_bits(fmt)) != truth or pr[nm] not in (
                    0, sf.one_bits(fmt)):
                findings.append(f"{where}: {nm} = {pr[nm]:#x}, want {truth}")
        if k <= emin:
            cu = Fraction(2) ** (emin - k) if k < emin else Fraction(1, 16)
            if _dec(fmt, pr["Cu"]) != cu:
                findings.append(f"{where}: Cu is not {cu}")
            if "hu" in pr and _dec(fmt, pr["hu"]) != \
                    Fraction(2) ** (emin - p - k):
                findings.append(f"{where}: u/2 is not 2^{emin - p - k}")
        for nm, role in (("Th", f"TH{j}"), ("Tl", f"TL{j}")):
            if pr[nm] != b.words[b.roles[role][1]]:
                findings.append(f"{where}: the table read for j = {j} is not "
                                f"{role}")
    return ran


def _check_pow_small(b: Build, findings):
    """The small fragments (n = 0 and n = 1): every word the fragment reads
    carries a role and each of its roles is the IEEE-field value (the common
    words, NEGONE, the flag words). -> words checked."""
    fmt, W = b.fmt, b.fmt.width
    tag = f"{b.meta['fn']} {fmt.name} {sf.RND_NAMES[b.rnd]} n = {b.meta['n']}"
    ew, mw = _TRIG_FIELDS[fmt.name]
    full = (1 << W) - 1
    want = {"ZERO": 0, "ONE": sf.one_bits(fmt), "INT1": 1,
            "ABSM": full ^ (1 << (W - 1)),
            "INF": ((1 << ew) - 1) << mw,
            "QNAN": (((1 << ew) - 1) << mw) | (1 << (mw - 1)),
            "QBIT": 1 << (mw - 1), "SIGN_SHIFT": W - 1,
            "NEGONE": (1 << (W - 1)) | sf.one_bits(fmt)}
    want.update({"FL_INVALID": 0x01, "FL_INEXACT": 0x10,
                 "FL_OVER_INEXACT": 0x14})
    used = {s[1] for i in b.live_indices() for s in b.body[i][2]
            if s[0] == "w"}
    if b.result[0] == "w":
        used.add(b.result[1])
    if b.flags[0] == "w":
        used.add(b.flags[1])
    n_ok = 0
    for name in sorted(used):
        roles = [r for r, ref in b.roles.items() if ref[1] == name]
        if not roles:
            findings.append(f"{tag}: a word the fragment reads with no role: "
                            f"{name} = {b.words[name]:#x}")
            continue
        for r in roles:
            if r not in want:
                findings.append(f"{tag}: {r} is read and has no derivation")
            elif b.words[name] != want[r]:
                findings.append(f"{tag} {r}: {b.words[name]:#x} is not "
                                f"{want[r]:#x}")
            else:
                n_ok += 1
    return n_ok


def check_pow_n_constants(builder=None, formats=POW_FORMATS, attrs=None,
                          names=None, ns=None):
    """(lines, findings): re-derive every derived constant of every built
    pown, rootn and compound fragment at each of `formats`, at `ns` (default
    pow_check_ns) under `attrs` (default pow_check_attrs): the common roles of
    _check_pow_build, the n words (the section's comment), the small
    fragments' used words, and the scale words where they act. `builder(name,
    fmt, rnd, n)` is build with n=, or a faulted one for a test. `lines` say
    what was checked; `findings` are the differences, each naming its n."""
    builder = builder or (lambda name, fmt, rnd, n: build(name, fmt, rnd, n=n))
    names = tuple(_POW_N_BUILDERS) if names is None else tuple(names)
    lines, findings = [], []
    for name in names:
        for fmt in formats:
            n_const = n_lanes = n_frag = 0
            these = pow_check_ns(name, fmt) if ns is None else tuple(
                n for n in ns if not (name == "rootn" and n == 0))
            for n in these:
                for rnd in (pow_check_attrs(fmt, n) if attrs is None
                            else attrs):
                    b = builder(name, fmt, rnd, n)
                    mine = []
                    if n in (0, 1):
                        c, ln = _check_pow_small(b, mine), 0
                    else:
                        c, ln = _check_pow_build(b, mine,
                                                 rnd == sf.RND_MODES[0])
                    findings += [f"{s} (n = {n})" for s in mine]
                    n_const += c
                    n_lanes += ln
                    n_frag += 1
            lines.append(
                f"{name} {fmt.name}: n in {these}: {n_const} derived "
                f"constants in {n_frag} fragments, each the rounding its rule "
                f"gives for an enclosure of the true number (the n words of "
                f"the exact integer n or rational 1/n, the atanh series, the "
                f"integer 8th root), the plan re-derived in exact rationals, "
                f"the integers from the IEEE fields; {n_lanes} one-input "
                f"lanes of the scale words")
    return lines, findings


def check_pow_constants(builder=None, formats=POW_FORMATS,
                        attrs=sf.RND_MODES, names=None):
    """(lines, findings): re-derive every derived constant of every built
    pow-family routine at each of `formats` and `attrs` (the section's comment
    above) and compare, by role: the logarithm's and the exponential's words,
    the plan, the bound's coefficients, the screens, the neighbours of 1, the
    responses and the integer words; and the scale words where they act, on
    lanes pow(2, n/8). `names` default to the builders' (_POW_BUILDERS);
    `builder(name, fmt, rnd)` is build, or a faulted one for a test. `lines`
    say what was checked; `findings` are the differences, named by fragment and
    word, empty when none."""
    builder = builder or build
    names = tuple(_POW_BUILDERS) if names is None else tuple(names)
    lines, findings = [], []
    for name in names:
        for fmt in formats:
            n_const = n_lanes = 0
            for rnd in attrs:
                b = builder(name, fmt, rnd)
                c, ln = _check_pow_build(b, findings, rnd == attrs[0])
                n_const += c
                n_lanes += ln
            m = b.meta
            lines.append(
                f"{name} {fmt.name}: G = {m['G']}, GL = {m['GL']}, GE = "
                f"{m['GE']}, plan (KL, DL, KE, DE) = "
                f"{(m['KL'], m['DL'], m['KE'], m['DE'])}, B1 "
                f"{'0' if not m['B1'] else '2^-%d' % (m['B1'].denominator.bit_length() - 1)}: "
                f"{n_const} derived constants in {len(attrs)} fragments, "
                f"each the rounding its rule gives for an enclosure of the "
                f"true number (the atanh series, the integer 8th root), the "
                f"plan re-derived in exact rationals, the integers from the "
                f"IEEE fields; {n_lanes} lanes pow(2, n/8) of the scale "
                f"words")
    return lines, findings


# ---- fp32: the triple word, pow and powr (parcel M3F1) ----
#
# pow and powr at fp32 are the TRIPLE word at G = 40 (Logan, 2026-11-23): the
# study's 2.8 sketch built and measured by parcel M3X (docs/studies/m3/pw32.py,
# the model; nothing here imports it), ported here instruction for instruction
# and in the model's order. Every function of the family is still
#
#     result = sign 2^t,    t = y log2 |x|,
#
# with L = log2 |x| in THREE words to 72 bits (M1's fp32 log2, planned at GL =
# G + 8), the product t = y L in three words (t0, t1, t2), 2^t as M1's fp32 exp2
# with a three-word argument, V = V0 + V1 + V2, and the final rounding through
# round-to-odd (_round_to_odd_add) of V1 + V2, the test on V1 + V2 -+ Bv. What
# the double word's section above does in pow_core is done here in
# _pow_tw_core, which shares nothing with it but the classification, the
# integrality and the rows of the specials (M3G1's, called, never copied).
#
# The registers, which are Logan's accepted cost: pow reaches r31 with 32
# values live, powr r28 with 29 (MEASURED by the model's `live` mode and again
# by this build's shape check). The allocator has the 29 registers r3 to r31
# beside a call (regalloc.REGS); "30 less the cap" is M4C's first-spill rule
# (docs/studies/M4-invtrig.md, the note of 2026-11-11 at M4C; the arithmetic is
# docs/VALIDATION.md's, "fp32's 23 live leave 6 of the 29 registers beside a
# call: the 7th other value is the first spilled"): the other value a caller
# keeps across the call that is the first spilled is the (30 - cap)th. For pow
# that is -2 (the routine's own 32 live values leave no register, so a caller
# spills at once, as M4's atan2 does), for powr +1 (29 live fill the 29
# registers: the 1st other value is the first spilled). cftc's allocator is not
# run here; the first spill is parcel M3C's measurement.
#
# Faults of the triple word: _POW_TW_PLANTS, a table of its own (POW_PLANTS is
# M3G1's and a test pins its set); a plant the build cannot reach is refused by
# name, _check_pow_tw_plant_fired.

_POW_TW_PLANTS = {
    "l3_dropped": "the third word of L dropped: the product's rounded term "
                  "y L2 and L2's share of the sum are left out (the study's "
                  "l3_dropped)",
    "mark_silenced": "the mark never set in the flag word",
    "v2_dropped": "the exponential's third word V2 left out: V = V0 + V1",
    "lv2_dropped": "the product's lowest level left out: t = t0 + t1 with "
                   "t2 = 0 (the level Q2 + u1 + e1)",
    "r2_dropped": "r' ln 2's level 2 left out: r2 = 0 (the 3 x 3 product's "
                  "plain sum)",
    "il2h_ulp": "1/ln 2's first word one ulp off (a fault of the constants' "
                "check)",
    "ln2_ulp": "ln 2's first word one ulp off in the exponential (a fault of "
               "the constants' check)",
    "y_one_loud": "the y = 1 row's flag word left inexact: x itself answered "
                  "with a flag raised (a fault of seq's, M3G1's row)",
    "two_sum_all": "every Fast2Sum built as a TwoSum: the same values, 3 more "
                   "instructions each (a fault of the shape alone)",
}
# the plants whose fault is in the constants the generators derive
_POW_TW_CONST_PLANT = {"il2h_ulp": "log", "ln2_ulp": "exp"}

# the bound's coefficients of |t0| and |y k|: the study's estimate 2.8 (B1 about
# 2^-(3p-6), B2 about 2^-(3p-5)), the values M3X measured at G = 40 (the
# ladder's third try: pw32_bound-pow.out.txt). Exact Fractions.
_POW_TW_B1 = Fraction(1, 2 ** (3 * 24 - 6))
_POW_TW_B2 = Fraction(1, 2 ** (3 * 24 - 5))

# the phase each label is scheduled by (PHASE_ORDER's names; no new phase) and
# the study's part of each label, as the model's PHASE_MAP and PARTS
_POW_TW_PHASE_MAP = {
    "classify": "classify", "front": "front",
    "log-reduce": "reduce", "log-table": "table", "log-tail": "tail",
    "log-head2": "head2", "log-head3": "head3", "log-Z": "Z",
    "log-sum": "recon",
    "product": "reduce",
    "exp-reduce": "reduce", "exp-table": "lookup", "exp-scale": "scale",
    "exp-tail": "tail", "exp-head2": "head2", "exp-head3": "head3",
    "exp-Z": "Z", "exp-recon": "recon",
    "exact": "final", "test": "final", "fixed-grid": "fixed-grid",
    "final": "final", "beside-1": "final", "special": "special",
}
_POW_TW_PARTS = {
    "classify": "specials", "front": "specials", "special": "specials",
    "log-reduce": "logarithm", "log-table": "logarithm",
    "log-tail": "logarithm", "log-head2": "logarithm",
    "log-head3": "logarithm", "log-Z": "logarithm", "log-sum": "logarithm",
    "product": "product",
    "exp-reduce": "exponential", "exp-table": "exponential",
    "exp-scale": "exponential", "exp-tail": "exponential",
    "exp-head2": "exponential", "exp-head3": "exponential",
    "exp-Z": "exponential", "exp-recon": "exponential",
    "exact": "test", "test": "test", "fixed-grid": "test", "final": "test",
    "beside-1": "test",
}


def _plan_pow_tw(G=None) -> types.SimpleNamespace:
    """The triple word's plan at fp32: SimpleNamespace(G, GL, GE, KL, KE, B1,
    B2). G is GUARD["fp32"] = 40 and nothing else (a guard other than 40 is
    refused by name: the bound's B1 and B2 are measured at it); GL = G +
    ceil(log2 T_f), T_f = max(emax + 2, p - emin + 2) = 152 (COMPUTED:
    ceil(log2 152) = 8), so L reaches p + G + 8 = 72 bits; KL = plan_log32(fp32,
    GL) = (K3, K2, D) = (7, 6, 17) and KE = plan_exp32(fp32, G) = (3, 4, 9);
    GE = G (the exponential's guard: the triple word has no 'G + 2'); B1 =
    2^-(3p-6) and B2 = 2^-(3p-5), exact Fractions (M3X's measured values)."""
    G = GUARD["fp32"] if G is None else G
    if G != GUARD["fp32"]:
        raise ValueError(f"G = {G}: pow and powr at fp32 are built at G = "
                         f"{GUARD['fp32']} (GUARD), where parcel M3X measured "
                         f"the bound's B1 and B2")
    extra = (_pow_t_reach(FP32) - 1).bit_length()       # ceil(log2 T_f)
    GL = G + extra
    return types.SimpleNamespace(G=G, GL=GL, GE=G, KL=plan_log32(FP32, GL),
                                 KE=plan_exp32(FP32, G), B1=_POW_TW_B1,
                                 B2=_POW_TW_B2)


def _pow_tw_proofs(G, GL, plog, pexp, **over):
    """The twelve static proofs of the build, in exact rationals, each a check
    that raises a ValueError naming it ("static proof 'exp-truncation' failed:
    ...") before a lane runs; every proof is evaluated, so that one doctored
    plan names each proof it breaks. Returns the names that held, in order.
    `over` replaces a derived quantity (for the test that doctors one leg):
    tf (T_f), off (the scale offset), ln2 and iln2 (the three words of ln 2 and
    of 1/ln 2, as encodings), ln2_hi (the upper bound of ln 2 the range proof
    uses)."""
    fmt = FP32
    p = fmt.prec
    held, failed = [], []

    def proof(name, ok, why):
        if ok:
            held.append(name)
        else:
            failed.append(f"static proof {name!r} failed: {why}")
    K3, K2, D = plog
    rho_l = RHO_LOG
    proof("log-truncation",
          rho_l ** (D + 1) / ((D + 2) * (1 - rho_l))
          <= Fraction(1, 2 ** (p + GL + 3)),
          f"the log polynomial's truncation at degree {D} is over "
          f"2^-(p+GL+3) = 2^-{p + GL + 3}")
    for i, bits in ((K3, 2 * p - 2), (K3 + K2, p - 2)):
        proof(f"log-step-{i}-fits",
              rho_l ** i * 2 / (i + 1) <= Fraction(2) ** (bits - (p + GL + 2)),
              f"the log's partial sum y_{i} needs more than {bits} bits")
    proof("log-three-word-steps-first", K3 >= 1 and K3 + K2 <= D,
          f"K3 {K3}, K2 {K2}, D {D}: the tail starts after the steps")
    k3, k2, d = pexp
    rho_e = _rho(fmt, _cushion(fmt))
    proof("exp-truncation",
          rho_e ** (d + 1) / math.factorial(d + 2)
          <= Fraction(1, 2 ** (p + G + 3)),
          f"the exp polynomial's truncation at degree {d} is over "
          f"2^-(p+G+3)")
    # r' = (t0 - n/8) + t1 + t2: |t0 - n/8| <= 1/16 exactly (n by one rounding
    # of 8 t0), |t1| <= ulp(t0)/2 <= 2^-17 for |t0| < 2^8, t2 below that: so
    # |r| <= (1/16 + 2^-16) ln 2, inside the polynomial's rho
    ln2_hi = over.get("ln2_hi", Fraction(6931472, 10 ** 7))
    proof("exp-rho",
          (Fraction(1, 16) + Fraction(1, 2 ** 16)) * ln2_hi <= rho_e,
          "r' ln 2 past the exponential polynomial's rho")
    tf = over.get("tf", _pow_t_reach(fmt))
    proof("exp-magic-range", 8 * tf < 2 ** (p - 2),
          f"8 T_f = {8 * tf} is not under 2^(p-2): MAGIC's units digit is "
          f"not n")
    off = over.get("off", _scale_offset(fmt))
    half = (fmt.bias + off) // 2
    ok = True
    for k in range(fmt.emin - p - 2, fmt.emax + 3):
        ek = k + fmt.bias + off
        e1 = ek >> 1
        ok = ok and ek > 0 and 1 <= e1 + fmt.bias - half <= 2 ** fmt.exp_w - 2 \
            and 1 <= ek - e1 + fmt.bias - half <= 2 ** fmt.exp_w - 2
    proof("exp-scale-words-in-range", ok,
          "2^k1 or 2^k2 leaves the exponent field for some k the main path "
          "sees")
    # ln 2 in three words is short by under 2^-74 of itself, and the 3 x 3
    # product by levels drops level 3, about 2^-72 of r's scale (r <= 0.0434 =
    # 2^-4.5): 2^-77, under 2^-(p+G+2) = 2^-66 with 11 bits to spare
    w = over.get("ln2") or _words(fmt, _ln2(), 3)
    miss = abs(_ln2() - sum(_dec(fmt, v) for v in w))
    proof("ln2-three-words", miss < Fraction(1, 2 ** (3 * p + 1)),
          f"ln 2 less its three words is {float(miss):.3e}")
    proof("exp-r-level-3",
          Fraction(1, 2 ** (3 * p + 1)) * Fraction(1, 16)
          <= Fraction(1, 2 ** (p + G + 8)),
          "r's level-3 terms exceed 2^-(p+G+8)")
    iw = over.get("iln2") or _words(fmt, _inv_ln2(), 3)
    proof("inv-ln2-three-words",
          abs(_inv_ln2() - sum(_dec(fmt, v) for v in iw))
          < Fraction(1, 2 ** (3 * p + 1)), "1/ln 2 less its three words")
    proof("log-product-floor", p + GL + 2 <= 3 * p + 2,
          f"GL = {GL} asks for more than the three words can hold")
    if failed:
        raise ValueError("; ".join(failed))
    return held


class _PowTwBuild(Build):
    """Build that also records a LABEL per instruction (the study's cost by
    part, PBuild's), beside the phase the scheduler ranks by."""

    def __init__(self, fmt, rnd, name):
        super().__init__(fmt, rnd, name)
        self.label = "classify"
        self.label_of = []

    def ins(self, op, srcs, rnd=None):
        n0 = len(self.body)
        ref = super().ins(op, srcs, rnd)
        if len(self.body) > n0:
            self.label_of.append(self.label)
        return ref


def _pow_tw_at(b, label, phase):
    b.label, b.phase = label, phase


@functools.lru_cache(maxsize=None)
def _pow_tw_constants(G, GL, plog, pexp, cplant):
    """(log constants at GL, exp2's at G): M1's fp32 generators as the model
    calls them (shift 0); `cplant` is None, "log" (1/ln 2's first word one ulp
    off) or "exp" (ln 2's)."""
    return (_log32_constants("log2", FP32, GL, *plog, 0,
                             "il2h_ulp" if cplant == "log" else None),
            _tw_constants("exp2", FP32, G, *pexp, 0,
                          "ln2_ulp" if cplant == "exp" else None))


def _pow_tw_poly(b, c, K3, K2, D, r, nr, pre, lab):
    """Y(r): a single-word tail to degree D, K2 double-word steps, K3
    triple-word steps (M1's fp32 steps, _build_log_tw's, as the model's _poly3;
    the constants A{i}_k, B{i}_k and Y{i} are `c`'s, their roles prefixed
    `pre`, their labels `lab`-tail, -head2 and -head3). Returns y0, y1, y2."""
    two_sum, fast_two_sum = b.two_sum, b.fast_two_sum
    _pow_tw_at(b, f"{lab}-tail", "tail")
    y = b.const(f"{pre}Y{D}", c[f"Y{D}"])
    lo_i = K3 + K2
    for i in range(D - 1, lo_i - 1, -1):
        y = b.fma(y, r, b.const(f"{pre}Y{i}", c[f"Y{i}"]))
    _pow_tw_at(b, f"{lab}-head2", "head2")
    yh, yl = y, None
    for i in range(lo_i - 1, K3 - 1, -1):
        CH = b.const(f"{pre}A{i}_0", c[f"A{i}_0"])
        CL = b.const(f"{pre}A{i}_1", c[f"A{i}_1"])
        pp = b.mul(yh, r)
        ne = b.fma(yh, nr, pp)
        nl = b.fma(yl, nr, ne) if yl is not None else ne
        s, e = fast_two_sum(CH, pp)
        tt = b.sub(e, nl)
        yl = b.add(tt, CL) if c[f"A{i}_1"] else tt
        yh = s
    _pow_tw_at(b, f"{lab}-head3", "head3")
    y0, y1, y2 = yh, yl, None
    for i in range(K3 - 1, -1, -1):
        C0w = b.const(f"{pre}B{i}_0", c[f"B{i}_0"])
        C1w = b.const(f"{pre}B{i}_1", c[f"B{i}_1"])
        C2w = b.const(f"{pre}B{i}_2", c[f"B{i}_2"])
        c1, c2 = c[f"B{i}_1"], c[f"B{i}_2"]
        p0 = b.mul(y0, r)
        ne0 = b.fma(y0, nr, p0)                       # = -e0
        p1 = b.mul(y1, r) if y1 is not None else None
        ne1 = b.fma(y1, nr, p1) if y1 is not None else None
        p2 = b.mul(y2, r) if y2 is not None else None
        s0_, t0 = fast_two_sum(C0w, p0)               # level 0
        lv1 = [t0] + ([C1w] if c1 else []) + ([p1] if p1 is not None else [])
        acc, errs = lv1[0], []
        for term in lv1[1:]:
            acc, er = two_sum(acc, term)
            errs.append(er)
        acc, er = two_sum(acc, b.neg(ne0))
        errs.append(er)
        lv2 = errs + ([C2w] if c2 else [])
        s2_ = lv2[0]
        for term in lv2[1:]:
            s2_ = b.add(s2_, term)
        if ne1 is not None:
            s2_ = b.sub(s2_, ne1)
        if p2 is not None:
            s2_ = b.add(s2_, p2)
        a0, a1 = fast_two_sum(s0_, acc)
        a1, a2 = fast_two_sum(a1, s2_)
        y0, y1, y2 = a0, a1, a2
    return y0, y1, y2


def _pow_tw_core(b: Build, k_, cl, yc, *, negres, sgnw, up):
    """The core of fp32's pow and powr, appended to the Build `b` (a
    _PowTwBuild whose meta holds fn, G, GL, GE, KL, KE, B1, B2, shift, plant):
    sign |x|^y as three words and its one rounding, the model's order
    (docs/studies/m3/pw32.py :287 to :547), instruction for instruction. Takes
    k_ (_pow_words(b)'s), cl (_classify_common's, x = a), yc (_pow_classify_y's,
    y = b: ONE word, the triple word's y), negres (a SELECT condition set where
    the result is negative, or None), sgnw (the sign word or None) and up (a
    function of no arguments that makes "1's neighbour in the result's
    direction is above 1", called where the rule beside 1 is built). The
    phases: reduce, table, tail, head2, head3, Z, lookup, scale, recon, final,
    fixed-grid, special (no new phase: _POW_TW_PHASE_MAP).

    Guarantees, on every lane the screens do not take: V = V0 + V1 + V2 is
    sign |x|^y 2^-s to within Bv = |V0| (2^-(p+G) + |t0| B1 + |y k| B2), the
    coefficient rounded upward (s = floor(n/8), n the probe nf; k the
    logarithm's integer, the probe kf); the mark is set where [V - Bv, V + Bv]
    holds a boundary of the attribute (under rne and rmm also a grid point),
    cleared where the lane is decided exactly or beside 1. Returns a
    namespace: bits and fl for the front's specials to select over, and the
    probes' values."""
    fmt = FP32
    p, mw = fmt.prec, fmt.man_w
    m = b.meta
    rnd = b.rnd
    G, GL, plog, pexp = m["G"], m["GL"], m["KL"], m["KE"]
    B1, B2, sh = m["B1"], m["B2"], m["shift"]
    ib, ZERO, ONE, INT1 = k_["ib"], k_["ZERO"], k_["ONE"], k_["INT1"]
    INF, INX = k_["INF"], k_["INX"]
    INXUNF, OVFINX, MARKW = k_["INXUNF"], k_["OVFINX"], k_["MARKW"]
    two_sum, fast_two_sum = b.two_sum, b.fast_two_sum
    at = _pow_tw_at
    cplant = _POW_TW_CONST_PLANT.get(m.get("plant"))
    cl_, ce = _pow_tw_constants(G, GL, plog, pexp, cplant)
    if cplant:
        b._fired.add(m["plant"])
    if _act(b, "b1_dropped"):
        B1 = Fraction(0)

    # ---- the logarithm: L = log2|x| in three words -----------------------
    at(b, "log-reduce", "reduce")
    clx = types.SimpleNamespace(x=cl.ax, ax=cl.ax)
    red = _log_reduce(b, "log2", cl_, k_, clx, None)
    r, kf = red.r, red.kf
    at(b, "log-table", "table")
    t0_, t1_, t2_ = _table(b, cl_, red.tc, k_,
                           tuple(lambda j, i=i: f"L{j}_{i}" for i in range(3)))
    nr = b.neg(r)
    y0, y1, y2 = _pow_tw_poly(b, cl_, *plog, r, nr, "L", "log")
    at(b, "log-Z", "Z")
    P0 = b.mul(y0, r)
    nE0 = b.fma(y0, nr, P0)                           # = -e0
    P1 = b.mul(y1, r)
    nE1 = b.fma(y1, nr, P1)
    P2 = b.mul(y2, r)
    at(b, "log-sum", "recon")
    F0s, Ea = fast_two_sum(t0_, P0)                   # |L0| >= |P0| or L0 = 0
    S1, errs = _cascade(b, [(Ea, False), (t1_, False), (nE0, True),
                            (P1, False)])
    S2 = _plain_sum(b, [(P2, False), (nE1, True), (t2_, False)]
                    + [(e, False) for e in errs])
    F0, F1 = fast_two_sum(F0s, S1)
    F1, F2 = fast_two_sum(F1, S2)
    F0, F1 = fast_two_sum(F0, F1)
    I0, I1, I2 = (b.const(f"IL2_{i}", cl_[f"IL2_{i}"]) for i in range(3))
    NI0, NI1 = (b.const(f"NIL2_{i}", cl_[f"NIL2_{i}"]) for i in range(2))
    g0 = b.mul(F0, I0)
    ng0 = b.fma(F0, NI0, g0)
    g1 = b.mul(F0, I1)
    ng1 = b.fma(F0, NI1, g1)
    g2 = b.mul(F1, I0)
    ng2 = b.fma(F1, NI0, g2)
    q0, q1, q2 = b.mul(F0, I2), b.mul(F1, I1), b.mul(F2, I0)
    Sk0, Ek_ = fast_two_sum(kf, g0)                   # |k| >= |g0| or k = 0
    Sk1, errs = _cascade(b, [(Ek_, False), (ng0, True), (g1, False),
                             (g2, False)])
    Sk2 = _plain_sum(b, [(q2, False), (q1, False), (q0, False),
                         (ng2, True), (ng1, True)]
                     + [(e, False) for e in errs])
    L0, L1 = fast_two_sum(Sk0, Sk1)
    L1, L2 = fast_two_sum(L1, Sk2)
    L0, L1 = fast_two_sum(L0, L1)
    if _act(b, "l3_dropped"):
        L2 = ZERO
    b.probes.update(L0=L0, L1=L1, L2=L2, r=r, kf=kf)

    # ---- t = y L in three words ------------------------------------------
    Y = yc.x
    at(b, "product", "reduce")
    nL0, nL1 = b.neg(L0), b.neg(L1)
    Q0 = b.mul(Y, L0)
    pnE0 = b.fma(Y, nL0, Q0)                          # -(the error of Q0)
    Q1 = b.mul(Y, L1)
    pnE1 = b.fma(Y, nL1, Q1)
    Q2 = b.mul(Y, L2)
    u0, u1 = b.two_diff(Q1, pnE0)                     # e0 + Q1 = u0 + u1
    lv2 = b.sub(b.add(Q2, u1), pnE1)                  # Q2 + u1 + e1
    if _act(b, "lv2_dropped"):
        lv2 = ZERO
    th0 = Q0
    t0, tc1 = fast_two_sum(Q0, u0)                    # |Q0| >= |u0|
    t1, t2 = two_sum(tc1, lv2)
    b.probes.update(th0=th0, t0=t0, t1=t1, t2=t2)
    # the screens, on the rounded product (an overflowed product is +-inf)
    hi_t = fmt.emax + 2
    ovs = b.cmple(b.const("TOVF", _enc_exact(fmt, hi_t)), th0)
    uns = b.cmple(th0, b.const("TUNF", _enc_exact(fmt, fmt.emin - p - 2)))

    # ---- the bound's coefficient w: Bv = |V0| w --------------------------
    at(b, "test", "head2")
    wB = b.const("BREL", _pow2(fmt, -(p + G) + sh))
    if B1:
        wB = b.fma(b.fabs(t0), b.const("B1", _enc(fmt, B1 * 2 ** sh)), wB, RUP)
    if B2:
        yk = b.mul(b.fabs(kf), yc.ax, RUP)
        wB = b.fma(yk, b.const("B2", _enc(fmt, B2 * 2 ** sh, RUP)), wB, RUP)

    # ---- 2^t: M1's fp32 exp2 with a three-word argument ------------------
    at(b, "exp-reduce", "reduce")
    MAGIC = b.const("MAGIC", ce["MAGIC"])
    tq = b.fma(t0, b.const("EIGHT", ce["EIGHT"]), MAGIC)
    nf = b.sub(tq, MAGIC)
    rp = b.fma(nf, b.const("NINV8", ce["NINV8"]), t0)  # t0 - n/8: exact
    a0, a1 = fast_two_sum(rp, t1)                     # rp = 0 or |rp| >= |t1|
    R1_, R2_ = two_sum(a1, t2)
    R0_ = a0
    # r = r' ln 2: R x LN by levels (TwoProd of the first levels, rounded
    # products below), as M1's log2's k + F/ln 2 and exp2's r' ln 2
    LN0, LN1, LN2 = (b.const(f"LN2_{i}", ce[f"LN2_{i}"]) for i in range(3))
    NLN0, NLN1 = (b.const(f"NLN2_{i}", ce[f"NLN2_{i}"]) for i in range(2))
    c00 = b.mul(R0_, LN0)
    n00 = b.fma(R0_, NLN0, c00)
    c01 = b.mul(R0_, LN1)
    n01 = b.fma(R0_, NLN1, c01)
    c10 = b.mul(R1_, LN0)
    n10 = b.fma(R1_, NLN0, c10)
    d02, d11, d20 = b.mul(R0_, LN2), b.mul(R1_, LN1), b.mul(R2_, LN0)
    s0, E1 = fast_two_sum(c00, c01)                   # |c00| >= |c01|
    acc, errs = _cascade(b, [(E1, False), (c10, False), (n00, True)])
    s2 = _plain_sum(b, [(d20, False), (d11, False), (d02, False),
                        (n10, True), (n01, True)]
                    + [(e, False) for e in errs])
    r0, r1 = fast_two_sum(s0, acc)
    r1, r2 = fast_two_sum(r1, s2)
    r0, r1 = fast_two_sum(r0, r1)
    if _act(b, "r2_dropped"):
        r2 = ZERO
    nr0 = b.neg(r0)
    b.probes.update(tq=tq, nf=nf, rp=rp, r0=r0, r1=r1, r2=r2)
    at(b, "exp-table", "lookup")
    T0, T1, T2 = _table(b, ce, tq, k_,
                        tuple(lambda j, i=i: f"T{j}_{i}" for i in range(3)))
    b.probes.update(T0=T0, T1=T1, T2=T2)
    at(b, "exp-scale", "scale")
    sc = _scale(b, "exp2", rnd, tq, ce, G, None, k_)
    y0, y1, y2 = _pow_tw_poly(b, ce, *pexp, r0, nr0, "E", "exp")
    at(b, "exp-Z", "Z")
    z0 = b.mul(y0, r0)
    nze0 = b.fma(y0, nr0, z0)                         # -e
    z1a = b.mul(y1, r0)
    nze1 = b.fma(y1, nr0, z1a)
    ep0, ep1 = fast_two_sum(ONE, z0)
    z1b = b.mul(ep0, r1)
    nze2 = b.fma(ep0, b.neg(r1), z1b)
    zz, e_a = two_sum(z1a, z1b)
    zz, e_b = two_sum(zz, b.neg(nze0))
    lvl2 = b.sub(b.sub(b.add(b.add(e_a, e_b), b.mul(y2, r0)), nze1), nze2)
    ep1 = b.add(ep1, b.sub(z1a, nze0))
    lvl2 = b.fma(ep1, r1, lvl2)
    lvl2 = b.fma(ep0, r2, lvl2)
    half_r1 = b.mul(b.mul(r1, b.const("HALF", ce["HALF"])), ep0)
    lvl2 = b.fma(half_r1, r1, lvl2)
    Z0, Z1 = fast_two_sum(z0, zz)
    Z1, Z2 = fast_two_sum(Z1, lvl2)
    at(b, "exp-recon", "recon")
    Pa = b.mul(T0, Z0)
    nPa = b.fma(T0, b.neg(Z0), Pa)
    Pb = b.mul(T0, Z1)
    nPb = b.fma(T0, b.neg(Z1), Pb)
    Qa = b.mul(T1, Z0)
    nQa = b.fma(T1, b.neg(Z0), Qa)
    S0, s1 = fast_two_sum(T0, Pa)
    mm, m1 = two_sum(s1, T1)
    mm, m2 = two_sum(mm, b.neg(nPa))
    mm, m3 = two_sum(mm, Pb)
    mm, m4 = two_sum(mm, Qa)
    l2_ = b.add(b.add(b.add(m1, m2), b.add(m3, m4)), T2)
    l2_ = b.sub(b.sub(l2_, nPb), nQa)
    l2_ = b.fma(T0, Z2, l2_)
    l2_ = b.fma(T1, Z1, l2_)
    l2_ = b.fma(T2, Z0, l2_)
    V0, V1 = fast_two_sum(S0, mm)
    V1, V2 = fast_two_sum(V1, l2_)
    V0, V1 = fast_two_sum(V0, V1)
    if _act(b, "v2_dropped"):
        V2 = ZERO

    # ---- the exact power of two, in-lane ---------------------------------
    at(b, "exact", "final")
    jz = b.icmplt(b.iand(tq, ib(N - 1)), INT1)
    ex = b.sel(b.cmpeq(rp, ZERO), ZERO, jz)
    ex = b.sel(b.cmpeq(t1, ZERO), ZERO, ex)           # pow's t_l = 0
    ex = b.sel(b.cmpeq(r, ZERO), ZERO, ex)
    if sgnw is not None:
        V0, V1, V2 = (b.ixor(v, sgnw) for v in (V0, V1, V2))
    b.probes.update(V0=V0, V1=V1, V2=V2, Vh=V0, ex=ex)

    # ---- the final rounding and the in-lane test -------------------------
    at(b, "test", "final")
    lo = _round_to_odd_add(b, V1, V2, INT1)
    R = b.add(V0, lo, rnd)
    aV0 = b.fabs(V0)
    ath = b.fabs(t0)
    Bv = b.mul(aV0, wB, RUP)
    lo_dn = _round_to_odd_add(b, V1, b.sub(V2, Bv, RDN), INT1)
    lo_up = _round_to_odd_add(b, V1, b.add(V2, Bv, RUP), INT1)
    R1 = b.add(V0, lo_dn, rnd)
    R2 = b.add(V0, lo_up, rnd)
    mk = b.ixor(R1, R2)
    if rnd in (RNE, RMM):
        g1 = b.add(V0, lo_dn, RUP)
        g2 = b.add(V0, lo_up, RDN)
        mk = b.sel(ONE, mk, b.cmple(g1, g2))
    b.probes.update(R=R, R1=R1, R2=R2, Bv=Bv)

    # ---- the fixed grid: a result that may be subnormal ------------------
    at(b, "fixed-grid", "fixed-grid")
    Cu = sc.Cu if sgnw is None else b.ixor(sc.Cu, sgnw)
    Zg = b.add(Cu, V0)
    Wg = b.sub(Zg, Cu)
    zr = b.sub(V0, Wg)
    ro = _round_to_odd_add(b, zr, lo, INT1)
    Ws = b.sub(b.add(Zg, ro, rnd), Cu)
    if sgnw is not None:
        Ws = b.ior(Ws, sgnw)
    if sc.hu is not None:
        c1 = b.cmpeq(b.fabs(zr), sc.hu)
        c1 = b.sel(ONE, c1, b.cmpeq(zr, ZERO))
    else:
        c1 = b.cmpeq(zr, ZERO)
    smallo = b.cmple(b.fabs(lo), Bv)
    msub = b.sel(smallo, ZERO, c1)
    Wsel = b.sel(Ws, R, sc.sub_p)
    mk = b.sel(ONE, mk, b.sel(msub, ZERO, sc.sub_p))
    tn = b.sel(ONE, b.cmplt(b.fabs(R), ONE), sc.klt)
    tinyu = b.sel(tn, ZERO, sc.sub_p)

    # ---- the scaling, the flag word, the mark ----------------------------
    at(b, "final", "final")
    Y1 = b.mul(Wsel, sc.S1)
    FIN = b.mul(Y1, sc.S2, rnd)
    ovf = b.cmpeq(b.mul(b.fabs(Y1), sc.S2, RUP), INF)
    fl = b.sel(OVFINX, b.sel(INXUNF, INX, tinyu), ovf)
    tinyt = b.icmplt(ath, b.const("TINYT", _pow2(fmt, -(p + 3))))
    mk = b.sel(ZERO, mk, tinyt)
    mk = b.sel(ZERO, mk, ex)
    if not _act(b, "mark_silenced"):
        fl = b.ior(fl, b.sel(MARKW, ZERO, mk))
    OFF = m["OFF"]
    lowk = b.icmplt(sc.Ek, ib(fmt.emin - p + 1 + fmt.bias + OFF, "K_SUBMIN"))
    exrep = b.sel(b.sel(ZERO, b.sel(ZERO, ONE, lowk), ovf), ZERO, ex)
    fl = b.sel(ZERO, fl, exrep)
    bits = FIN

    # ---- the rule beside 1, transcend.py's own (this copy of M3G1's) -----
    at(b, "beside-1", "final")
    upref = up()
    one_m = 1 << (p - 1)

    def nbr(sign, away):
        return b.const(f"NB{sign}{int(away)}", sf.round_pack(
            fmt, sign, 8 * one_m + (1 if away else -1), -(p - 1) - 3,
            rnd)[0])
    nb = b.sel(nbr(0, True), nbr(0, False), upref)
    if negres is not None:
        nb = b.sel(b.sel(nbr(1, True), nbr(1, False), upref), nb, negres)
    side = b.sel(ZERO, tinyt, ex)
    bits = b.sel(nb, bits, side)
    fl = b.sel(INX, fl, side)
    b.probes.update(FIN=FIN, mk=mk, tinyt=tinyt)

    # ---- the screens ------------------------------------------------------
    at(b, "special", "special")

    def signed_pair(role, pos, neg):
        if negres is None:
            return b.const(role + "_P", pos)
        return b.sel(b.const(role + "_N", neg), b.const(role + "_P", pos),
                     negres)
    ovfb = signed_pair("OVFB", sf.round_pack(fmt, 0, 3, fmt.emax, rnd)[0],
                       sf.round_pack(fmt, 1, 3, fmt.emax, rnd)[0])
    unfb = signed_pair("UNFB", sf.round_pack(fmt, 0, 1, fmt.emin - mw - 2,
                                             rnd)[0],
                       sf.round_pack(fmt, 1, 1, fmt.emin - mw - 2, rnd)[0])
    bits = b.sel(ovfb, bits, ovs)
    fl = b.sel(OVFINX, fl, ovs)
    bits = b.sel(unfb, bits, uns)
    fl = b.sel(INXUNF, fl, uns)
    return types.SimpleNamespace(bits=bits, fl=fl)


def _build_pow_tw(b: Build, x, y):
    """pow(x, y) at fp32: _build_pow's front end (M3G1's classification,
    integrality and rows, called) on the triple word's core. Returns (result,
    flag word)."""
    fmt = b.fmt
    k_ = _pow_words(b)
    ZERO, ONE = k_["ZERO"], k_["ONE"]
    SIGN = b.const("SIGN", fmt.sign_mask)
    _pow_tw_at(b, "classify", "classify")
    cl = _classify_common(b, k_)
    yc = _pow_classify_y(b, k_)
    _pow_tw_at(b, "front", "front")
    isint, odd = _pow_integrality(b, k_, yc)
    negres = b.sel(odd, ZERO, cl.neg)
    sgnw = b.iand(x, SIGN) if negres is cl.neg else b.sel(SIGN, ZERO, negres)

    def up():
        gt1 = b.icmplt(ONE, cl.ax)                    # |x| > 1
        return b.sel(b.sel(ZERO, ONE, yc.neg), yc.neg, gt1)
    core = _pow_tw_core(b, k_, cl, yc, negres=negres, sgnw=sgnw, up=up)
    b.phase = "special"
    bits, fl = _pow_specials(b, k_, cl, yc, isint, sgnw, core.bits, core.fl)
    b.label_of = b.label_of[:len(b.body)]
    return bits, fl


def _build_powr_tw(b: Build, x, y):
    """powr(x, y) at fp32: x < 0 is invalid whatever y, so the result is never
    negative (no sign word) and y's integrality is not needed; powr's rows
    (_powr_specials). Returns (result, flag word)."""
    k_ = _pow_words(b)
    ZERO, ONE = k_["ZERO"], k_["ONE"]
    _pow_tw_at(b, "classify", "classify")
    cl = _classify_common(b, k_)
    yc = _pow_classify_y(b, k_)
    _pow_tw_at(b, "front", "front")

    def up():
        gt1 = b.icmplt(ONE, cl.ax)
        return b.sel(b.sel(ZERO, ONE, yc.neg), yc.neg, gt1)
    core = _pow_tw_core(b, k_, cl, yc, negres=None, sgnw=None, up=up)
    b.phase = "special"
    bits, fl = _powr_specials(b, k_, cl, yc, core.bits, core.fl)
    b.label_of = b.label_of[:len(b.body)]
    return bits, fl


_POW_TW_BUILDERS = {"pow": _build_pow_tw, "powr": _build_powr_tw}


def _check_pow_tw_plant_fired(b: Build):
    """A plant of _POW_TW_PLANTS whose fault the build never reached is
    refused by name (as _check_pow_plant_fired does for the double word's)."""
    plant = b.meta.get("plant")
    if plant == "two_sum_all" and b._eft["two_sum"]:
        b._fired.add(plant)          # Build.fast_two_sum acts on it itself
    if plant in _POW_TW_PLANTS and plant not in b._fired:
        raise ValueError(f"plant {plant!r} does not apply to "
                         f"{b.meta['fn']} at fp32: the fault is not reached")


def _build_pow_tw_family(name, fmt, rnd, guard, shift, plant, n):
    """pow or powr at fp32, built as the triple word (the section's comment):
    a Build (a _PowTwBuild) with its inputs named ("a", "b") = (x, y), its
    meta set, the front end called and the Build finished. build() routes
    here, before the double word's _pow_args, for every name of POW_NAMES at
    fp32. pown and rootn (parcel M3F2) go to _build_pow_tw_n_family, keyed by
    n, inputs ("a",); compound (parcel M3F3) to _build_pow_tw_c_family, keyed
    by n too. Refused by name: an integer operand `n` given
    to pow or powr, a plant outside
    _POW_TW_PLANTS (listing them), a guard other than 40, an attribute outside
    the five. `shift` inflates the bound 2^shift times (the mark-rate law).

    The Build keeps
      probes   L0, L1, L2 (L = log2 |x|, three words), r, kf (the reduction's
               r and k), th0 (the rounded product), t0, t1, t2 (t = y L),
               tq, nf, rp, r0, r1, r2 (the exponential's reduction), T0, T1,
               T2, V0, V1, V2 (after the sign), Vh (= V0), ex, R, R1, R2, Bv,
               mk, FIN, tinyt, and the scale's Ek, S1, S2, Cu, hu, sub_p, klt
      phases   every instruction's, Build.phase_of: classify, front, reduce,
               table, tail, head2, head3, Z, lookup, scale, recon, final,
               fixed-grid, special; and, beside them, label_of, the label of
               each instruction (the study's part: _POW_TW_PARTS)
      meta     fn, G, GL, GE (= G), KL and KE ((K3, K2, D) of the logarithm and
               of the exponential), B1, B2 (Fractions: 2^-66 and 2^-67), shift,
               plant, family ("triple word"), N, n (None), OFF, proofs (the
               names of the static proofs that held), and the Fast2Sum and
               TwoSum counts
    A lane is a tuple (x, y) of encodings. Registers: pow keeps 32 values live
    and reaches r31, powr 29 and r28 (POW_LIVE_CAP["pow"]["fp32"] = 32,
    ["powr"]["fp32"] = 29; MEASURED): M4C's first-spill rule (the allocator
    has the 29 registers r3 to r31) gives 30 less the cap = -2 for pow and +1
    for powr, so a caller spills at once beside a pow call, as M4's atan2
    does, and from its first other value beside a powr call; cftc's
    allocator is not run here. pown and rootn (parcel M3F2) keep 28 and 27
    live and reach r27 and r26 (routines.LIVE_CAP's rows): 2 other values beside
    a pown call and 3 beside a rootn call."""
    if name in _POW_TW_N_BUILDERS:
        # pown and rootn (parcel M3F2): n is a constant of the fragment
        return _build_pow_tw_n_family(name, fmt, rnd, guard, shift, plant, n)
    if name in _POW_TW_C_BUILDERS:
        # compound (parcel M3F3): n is a constant of the fragment
        return _build_pow_tw_c_family(name, fmt, rnd, guard, shift, plant,
                                      n)
    if name not in _POW_TW_BUILDERS:
        raise ValueError(f"{name} at fp32 is not built")
    if n is not None:
        raise ValueError(f"{name} takes no integer operand (n = {n!r}): its "
                         f"second operand is an input")
    if rnd not in sf.RND_NAMES:
        raise ValueError(f"rounding attribute {rnd!r} is not one of the five")
    if plant is not None and plant not in _POW_TW_PLANTS:
        raise ValueError(f"unknown plant {plant!r} at fp32: "
                         f"{', '.join(_POW_TW_PLANTS)}")
    P = _plan_pow_tw(guard)
    proofs = _pow_tw_proofs(P.G, P.GL, P.KL, P.KE)
    b = _PowTwBuild(fmt, rnd, f"{name}-fp32-{sf.RND_NAMES[rnd]}-tw")
    b.inputs = ("a", "b")
    b.meta.update(fn=name, G=P.G, GL=P.GL, GE=P.GE, KL=P.KL, KE=P.KE, B1=P.B1,
                  B2=P.B2, shift=shift, plant=plant, family="triple word", N=N,
                  n=None, proofs=proofs)
    bits, fl = _POW_TW_BUILDERS[name](b, *[("in", i) for i in b.inputs])
    b.finish(bits, fl)
    _check_pow_tw_plant_fired(b)
    return b


# pow and powr at fp32 hold their own live caps, the model's measured maxima
# (32: every register; the lead's reading of M3X is that the cap is not a
# margin), assigned beside the double word's rows
POW_LIVE_CAP["pow"]["fp32"] = 32
POW_LIVE_CAP["powr"]["fp32"] = 29


# ---- fp32 pow and powr: the constants, checked (parcel M3F1) ------------------
#
# check_pow_tw_constants asks the BUILT fragment's words, by role, of
# enclosures that share nothing with the generator or with mpmath (the rules of
# _check_inv_tw_constants and of check_pow_constants):
#
#   the logarithm (GL)   log(16/C_j) in three words from the atanh series in
#                        integers (_check_log16), the coefficients (-1)^i/(i+1)
#                        at their steps (the tail's single words LY, the double
#                        word steps' LA, the triple word steps' LB), 1/ln 2 in
#                        three words (_check_inv_ln2) and the negations of its
#                        first two, the reduction's words (16, 1/16,
#                        -MAGIC/16, 1/2, -1, the smallest normal, 2^p, MAGIC)
#   the exponential (G)  ln 2 in three words (_check_ln2) and the negations of
#                        its first two, 2^(j/8) in three words
#                        (_check_two_to_eighth), 1/(i+1)! at their steps (EY,
#                        EA, EB), 8, -1/8
#   the plan             GL = G + ceil(log2 T_f), T_f from the IEEE fields,
#                        (K3, K2, D) of both again from exact rationals (the
#                        thresholds as _check_plan_log's and _check_plan's),
#                        B1 = 2^-(3p-6), B2 = 2^-(3p-5) and the names of the
#                        static proofs
#   the bound            B1 (to nearest), B2 (upward), BREL = 2^-(p+G)
#   the rest             the screens (emax + 2 and emin - p - 2), 2^-(p+3), the
#                        neighbours of 1 under each attribute, the overflow and
#                        underflow responses, the integrality's words, the flag
#                        words and every integer word from the IEEE fields; and
#                        where they act, on lanes pow(2, n/8) (t = n/8 exactly,
#                        so t1 = t2 = 0), the scale words
#
# A role the check does not ask for is a finding ("derived but not checked"),
# and so is a word the fragment holds that has none.

def _check_pow_tw_plan(fmt, G):
    """(GL, (K3, K2, D) of the logarithm, (K3, K2, D) of the exponential, B1,
    B2, the names of the proofs): the plan again, from exact rationals and the
    IEEE fields. T_f = max(emax + 2, p - emin + 2) with emax and emin read off
    the exponent width, GL = G + the least e with 2^e >= T_f."""
    p = fmt.prec
    ew, _mw = _TRIG_FIELDS[fmt.name]
    emax, emin = 2 ** (ew - 1) - 1, 2 - 2 ** (ew - 1)
    tf = max(emax + 2, p - emin + 2)
    extra = 0
    while 2 ** extra < tf:
        extra += 1
    GL = G + extra
    KL = _check_plan_log(fmt, "triple word", GL)
    KE = _check_plan(fmt, "triple word", G, _check_ln2()[1])
    B1 = Fraction(1, 2 ** (3 * p - 6))
    B2 = Fraction(1, 2 ** (3 * p - 5))
    K3, K2, _D = KL
    proofs = ["log-truncation", f"log-step-{K3}-fits",
              f"log-step-{K3 + K2}-fits", "log-three-word-steps-first",
              "exp-truncation", "exp-rho", "exp-magic-range",
              "exp-scale-words-in-range", "ln2-three-words", "exp-r-level-3",
              "inv-ln2-three-words", "log-product-floor"]
    return GL, KL, KE, B1, B2, proofs


def _check_pow_tw_scale(b: Build, findings):
    """The scale offsets, the fixed grid's words and the tables' wiring, where
    they act: lanes pow(2, n/8) (x = 2 and y = n/8 exact, so t = n/8 exactly:
    t0 = n/8 and t1 = t2 = 0) over the range of k, each run through the
    unpruned body, its probes against exact values. -> lanes run."""
    fmt, p, mw = b.fmt, b.fmt.prec, b.fmt.man_w
    ew, _mw = _TRIG_FIELDS[fmt.name]
    emin = 2 - 2 ** (ew - 1)
    emax = 2 ** (ew - 1) - 1
    bias = emax
    OFF = b.meta["OFF"]
    two = (bias + 1) << mw
    ks = [emin - p - 2, emin - 2, emin - 1, emin, emin + 1, emin + p, -2, -1,
          0, 1, 2, emax - 1, emax, emax + 1]
    ns = [8 * k + j for k in ks for j in (0, 3, 5, 7)]
    ns += [8 * k + 1 for k in range(-9, 10, 3)]
    tag = f"{b.meta['fn']} {fmt.name} {sf.RND_NAMES[b.rnd]}"
    ran = 0
    for n in ns:
        if abs(n) >= 2 ** (p - 1):
            continue
        y = _enc_exact(fmt, Fraction(n, 8))
        _res, _fl, pr = b.run((two, y), ("nf", "t0", "t1", "t2", "Ek", "S1",
                                         "S2", "rp", "sub_p", "klt", "Cu",
                                         "hu", "T0", "T1", "T2"))
        t = _dec(fmt, pr["t0"]) + _dec(fmt, pr["t1"]) + _dec(fmt, pr["t2"])
        if t != Fraction(n, 8):
            findings.append(f"{tag} n = {n}: t = {t} for x = 2, y = n/8: the "
                            f"logarithm of 2 is not exactly 1")
            continue
        got_n = _dec(fmt, pr["nf"])
        if got_n != n:
            findings.append(f"{tag}: n = {n} was reduced to {got_n}")
            continue
        k, j = n // 8, n % 8
        ran += 1
        where = f"{tag} n = {n} (k = {k})"
        if pr["Ek"] != k + bias + OFF:
            findings.append(f"{where}: Ek = {pr['Ek']}, want "
                            f"{k + bias + OFF}")
        for nm, kk in (("S1", k // 2), ("S2", k - k // 2)):
            u = sf.unpack(fmt, pr[nm])
            if (u.kind != sf.NORM or u.sign or u.m != 1 << mw
                    or u.e + mw != kk):
                findings.append(f"{where}: {nm} = {pr[nm]:#x} is not 2^{kk}")
        if pr["rp"] != 0:
            findings.append(f"{where}: t = n/8, and the remainder is "
                            f"{pr['rp']:#x}, not 0")
        for nm, truth in (("sub_p", k <= emin), ("klt", k < emin)):
            if (pr[nm] == sf.one_bits(fmt)) != truth or pr[nm] not in (
                    0, sf.one_bits(fmt)):
                findings.append(f"{where}: {nm} = {pr[nm]:#x}, want {truth}")
        if k <= emin:
            cu = Fraction(2) ** (emin - k) if k < emin else Fraction(1, 16)
            if _dec(fmt, pr["Cu"]) != cu:
                findings.append(f"{where}: Cu is not {cu}")
            if "hu" in pr and _dec(fmt, pr["hu"]) != \
                    Fraction(2) ** (emin - p - k):
                findings.append(f"{where}: u/2 is not 2^{emin - p - k}")
        for i in range(3):
            if pr[f"T{i}"] != b.words[b.roles[f"T{j}_{i}"][1]]:
                findings.append(f"{where}: the table's word {i} is not "
                                f"T_{j}'s")
    return ran


def _check_pow_tw_build(b: Build, findings, scale=True):
    """Every derived constant of one built fp32 pow-family routine against its
    independent derivation, by role, and, with `scale`, the scale words where
    they act. -> (constants checked, lanes run)."""
    fmt, p, W = b.fmt, b.fmt.prec, b.fmt.width
    fn, G = b.meta["fn"], b.meta["G"]
    ew, mw = _TRIG_FIELDS[fmt.name]
    emax, emin = 2 ** (ew - 1) - 1, 2 - 2 ** (ew - 1)
    bias = emax
    tag, verify, point, seen, count = _verifier(b, findings)

    def bits_are(role, want):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            return
        count[0] += 1
        got = b.words[b.roles[role][1]]
        if got != want:
            findings.append(f"{tag} {role}: {got:#x} is not {want:#x}")

    def words_of(prefix_roles, lo, hi):
        """Each role the nearest to what the words before leave of [lo, hi]
        (a word of zero is held and exact)."""
        for role in prefix_roles:
            w = verify(role, "rn", lo, hi)
            lo, hi = lo - w, hi - w

    # ---- the plan, from exact rationals ----
    m = b.meta
    GL, KL, KE, B1, B2, proofs = _check_pow_tw_plan(fmt, G)
    if m["GL"] != GL or m["GE"] != G:
        findings.append(f"{tag}: (GL, GE) = {(m['GL'], m['GE'])} is not the "
                        f"re-derived {(GL, G)}")
    if (m["KL"], m["KE"]) != (KL, KE):
        findings.append(f"{tag}: the plan {(m['KL'], m['KE'])} is not the "
                        f"re-derived {(KL, KE)}")
    if (m["B1"], m["B2"]) != (B1, B2):
        findings.append(f"{tag}: (B1, B2) = {(m['B1'], m['B2'])} is not the "
                        f"re-derived {(B1, B2)}")
    if list(m["proofs"]) != proofs:
        findings.append(f"{tag}: the static proofs that held are "
                        f"{list(m['proofs'])}, not {proofs}")
    shift = m["shift"]
    # ---- the logarithm's words (GL) ----
    magic_bits = ((bias + p - 1) << mw) | (1 << (mw - 1))
    magic = Fraction(3, 2) * 2 ** (p - 1)
    point("MAGIC", magic)
    point("SIXTEEN", 16)
    point("SIXTEENTH", Fraction(1, 16))
    point("NMAGIC16", -magic / 16)
    point("HALF", Fraction(1, 2))
    point("NEGONE", -1)
    point("MINN", Fraction(2) ** emin)
    point("P2P", Fraction(2) ** p)
    for j in range(N):
        lo, hi = _check_log16(16 if j == 0 else 8 + j)
        words_of([f"L{j}_{i}" for i in range(3)], lo, hi)
    K3, K2, D = KL
    for i in range(K3 + K2, D + 1):
        c = Fraction((-1) ** i, i + 1)
        verify(f"LY{i}", "rn", c, c)
    for i in range(K3, K3 + K2):
        c = Fraction((-1) ** i, i + 1)
        words_of([f"LA{i}_{k}" for k in range(2)], c, c)
    for i in range(K3):
        c = Fraction((-1) ** i, i + 1)
        words_of([f"LB{i}_{k}" for k in range(3)], c, c)
    lo, hi = _check_inv_ln2()
    w0 = verify("IL2_0", "rn", lo, hi)
    w1 = verify("IL2_1", "rn", lo - w0, hi - w0)
    verify("IL2_2", "rn", lo - w0 - w1, hi - w0 - w1)
    point("NIL2_0", w0, negated=True)
    point("NIL2_1", w1, negated=True)
    # ---- the exponential's (G) ----
    point("EIGHT", 8)
    point("NINV8", Fraction(-1, 8))
    l2lo, l2hi = _check_ln2()
    w0 = verify("LN2_0", "rn", l2lo, l2hi)
    w1 = verify("LN2_1", "rn", l2lo - w0, l2hi - w0)
    verify("LN2_2", "rn", l2lo - w0 - w1, l2hi - w0 - w1)
    point("NLN2_0", w0, negated=True)
    point("NLN2_1", w1, negated=True)
    for j in range(N):
        lo, hi = _check_two_to_eighth(j)
        words_of([f"T{j}_{i}" for i in range(3)], lo, hi)
    K3, K2, D = KE
    for i in range(K3 + K2, D + 1):
        c = Fraction(1, math.factorial(i + 1))
        verify(f"EY{i}", "rn", c, c)
    for i in range(K3, K3 + K2):
        c = Fraction(1, math.factorial(i + 1))
        words_of([f"EA{i}_{k}" for k in range(2)], c, c)
    for i in range(K3):
        c = Fraction(1, math.factorial(i + 1))
        words_of([f"EB{i}_{k}" for k in range(3)], c, c)
    point("C0", Fraction(1, 16))
    # ---- the bound ----
    point("BREL", Fraction(2) ** (-(p + G) + shift))
    if m["plant"] == "b1_dropped":
        seen.add("B1")                     # the plant leaves B1 out
        if "B1" in b.roles:
            findings.append(f"{tag}: B1 is held under the plant b1_dropped")
    else:
        verify("B1", "rn", B1 * 2 ** shift, B1 * 2 ** shift)
    verify("B2", "ru", B2 * 2 ** shift, B2 * 2 ** shift)
    # ---- the screens, the gate, the neighbours of 1, the responses ----
    point("TOVF", emax + 2)
    point("TUNF", emin - p - 2)
    point("TINYT", Fraction(1, 2 ** (p + 3)))
    neg_result = fn == "pow"
    for sign in ((0, 1) if neg_result else (0,)):
        for away in (0, 1):
            point(f"NB{sign}{away}", _check_pow_neighbour(b.rnd, sign, away,
                                                          p))
    for sign, tail in ((0, "_P"), (1, "_N")):
        ovf, unf = _check_pow_responses(fmt, b.rnd, sign)
        if sign == 0 or neg_result:
            bits_are("OVFB" + tail, ovf)
            bits_are("UNFB" + tail, unf)
    # ---- the words every routine has, from the IEEE fields ----
    full = (1 << W) - 1
    point("ZERO", 0)
    point("ONE", 1)
    bits_are("INT1", 1)
    bits_are("ABSM", full ^ (1 << (W - 1)))
    bits_are("INF", ((1 << ew) - 1) << mw)
    bits_are("QNAN", (((1 << ew) - 1) << mw) | (1 << (mw - 1)))
    bits_are("QBIT", 1 << (mw - 1))
    bits_are("SIGN_SHIFT", W - 1)
    bits_are("MANTISSA_WIDTH", mw)
    bits_are("MANTISSA_MASK", (1 << mw) - 1)
    if neg_result:
        bits_are("SIGN", 1 << (W - 1))
    for role, v in _POW_FLAG_WORDS.items():
        if role in b.roles or role == "FL_DIVZERO":
            bits_are(role, v)
    for v in _POW_SMALL_INTS:
        if f"I{v}" in b.roles:
            bits_are(f"I{v}", v)
    # the reduction's and the scale's offsets, from MAGIC's encoding
    bits_are("K_OFFSET", magic_bits - bias)
    bits_are("K_OFFSET_SUB", magic_bits - bias - p)
    bits_are("C_WRAP", magic_bits + 9)
    OFF = p + 8
    if (bias + OFF) % 2:
        OFF += 1
    if m.get("OFF") != OFF:
        findings.append(f"{tag}: OFF = {m.get('OFF')} is not the re-derived "
                        f"{OFF}")
    bits_are("KOFFSET", magic_bits - 8 * (bias + OFF))
    bits_are("KBIAS1", bias - (bias + OFF) // 2)
    bits_are("K_EMIN_P1", emin + bias + OFF + 1)
    bits_are("K_EMIN", emin + bias + OFF)
    kd = emin + 2 * bias + OFF
    bits_are("K_KD", kd)
    if b.rnd in (RNE, RMM):
        bits_are("K_KD_P", kd - p)        # the half grid: nearest attributes
    elif "K_KD_P" in b.roles:
        seen.add("K_KD_P")
        findings.append(f"{tag}: K_KD_P is held, the half grid is the nearest "
                        f"attributes'")
    bits_are("K_SUBMIN", emin - p + 1 + bias + OFF)
    if fn == "pow":
        point("P2PM2", Fraction(2) ** (p - 2))
        point("P2PM1", Fraction(2) ** (p - 1))
        point("P2P_Y", Fraction(2) ** p)
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    used = {s[1] for i in b.live_indices() for s in b.body[i][2]
            if s[0] == "w"}
    nameless = sorted(n for n in used - {ref[1] for ref in b.roles.values()})
    if nameless:
        findings.append(f"{tag}: words the fragment holds with no role: "
                        f"{[(n, hex(b.words[n])) for n in nameless]}")
    lanes = _check_pow_tw_scale(b, findings) if scale else 0
    return count[0], lanes


def check_pow_tw_constants(builder=None, attrs=sf.RND_MODES, names=None):
    """(lines, findings): re-derive every derived constant of every fp32
    pow-family routine built (_POW_TW_BUILDERS) at each of `attrs` and compare,
    by role (the section's comment above), and the scale words where they act,
    on lanes pow(2, n/8). `names` default to pow and powr; `builder(name, fmt,
    rnd)` is build, or a faulted one for a test. `lines` say what was checked;
    `findings` are the differences, named by fragment and word, empty when
    none."""
    builder = builder or build
    names = tuple(_POW_TW_BUILDERS) if names is None else tuple(names)
    lines, findings = [], []
    for name in names:
        n_const = n_lanes = 0
        for rnd in attrs:
            b = builder(name, FP32, rnd)
            c, ln = _check_pow_tw_build(b, findings, rnd == attrs[0])
            n_const += c
            n_lanes += ln
        m = b.meta
        lines.append(
            f"{name} fp32 (triple word): G = {m['G']}, GL = {m['GL']}, plan "
            f"(K3, K2, D) = {m['KL']} (logarithm) and {m['KE']} "
            f"(exponential), B1 2^-{m['B1'].denominator.bit_length() - 1}, "
            f"B2 2^-{m['B2'].denominator.bit_length() - 1}: {n_const} derived "
            f"constants in {len(attrs)} fragments, each the rounding its rule "
            f"gives for an enclosure of the true number (the atanh series, "
            f"the integer 8th root), the plan and the names of the twelve "
            f"static proofs re-derived in exact rationals, the integers from "
            f"the IEEE fields; {n_lanes} lanes pow(2, n/8) of the scale "
            f"words")
    return lines, findings


# ---- fp32: pown and rootn on the triple word (parcel M3F2) ----
#
# pown(x, n) and rootn(x, n) at fp32 are the triple word of pow and powr
# (parcel M3F1's core, the section above) with the integer operand n a CONSTANT
# of the fragment: Y = n (pown) or 1/n (rootn) is not an input but up to three
# words of the bank, the lane is x alone, and the product t = Y L, the bound's
# |Y k| term, the exact rule and the rows are the n-keyed ones. They are built
# as docs/studies/m3/pw32n.py (parcel M3XN's model, measured) builds them,
# instruction for instruction, on _pow_tw_n_core: a copy of _pow_tw_core with
# those four places changed, never a parameter on it, so that pow's and powr's
# ten fragments do not move.
#
# compound at fp32 was NOT built by this parcel: its first-order budget was
# over 1 Bv at n = 1000 in the model's first version (M3XN's box run), and
# Logan's answer of 2026-11-24 split it from this parcel; parcel M3F3 built it
# as M3XN2's fixB, in the section "fp32: compound on the triple word" below.
#
# What is in this section:
#   _POW_TW_N_BUILDERS   {"pown", "rootn"}: a table of its own, beside
#                        _POW_TW_BUILDERS, which stays pow and powr (every
#                        loop over that one takes a pair lane and no n)
#   _POW_TW_N_PLANTS     this parcel's plants, a table of its own beside
#                        _POW_TW_PLANTS (whose nine keys a test pins); the two
#                        keys of _POW_TW_PLANTS the copied core reaches,
#                        l3_dropped and mark_silenced, act here too, and the
#                        other seven are refused by name
#   _pow_tw_y_words, _pow_tw_n_proofs, _pow_tw_n_core, _build_pown_tw,
#   _build_rootn_tw, _check_pow_tw_n_plant_fired
#   check_pow_tw_n_constants   the constants' check of the new words
# Where the facts come from: pown's n is held in as many words as it needs (one
# up to 24 bits, two up to 48, three for the rest of an int64: each word exact,
# their sum n); rootn's 1/n is THREE words (one where n is a power of two: the
# word is exact), because at two words rootn is red in the model's budget
# (M3XN, report section 2). Registers: pown keeps 28 values live and reaches
# r27, rootn 27 and r26 (routines.LIVE_CAP's rows; MEASURED over the n list at
# the five attributes): M4C's first-spill rule (the allocator has r3 to r31, 29
# registers: 30 less the cap) gives 2 other values beside a pown call and 3
# beside a rootn call, and cftc's allocator is not run here.

_POW_TW_N_PLANTS = {
    "n_word_ulp": "the first word of n (pown) or of 1/n (rootn) one ulp off "
                  "(the same fault as the double word's n_word_ulp)",
    "n_low_dropped": "pown: the words of n below the first left out, so the "
                     "same fragment where n has one word (refused where n "
                     "has one word)",
    "n_word3_dropped": "rootn: the third word of 1/n dropped (refused for "
                       "pown: it has no lane at a three-word n)",
    "n_row_loud": "the x = +-inf row's flag word left inexact: the answer "
                  "right, a flag raised (the double word's n_row_loud)",
    "rootn_m0_neg": "rootn(-0, n even) answered -0 (squareRoot's row): the "
                    "sign of x, not +0 (the double word's rootn_m0_neg)",
}
# the keys of _POW_TW_PLANTS the copied core reaches (the same fault in the
# same lines: M3XN's l3_dropped red in bound, mark_silenced red in rate and
# pools); the other seven are refused by name at a fragment of an integer
# operand
_POW_TW_N_SHARED_PLANTS = ("l3_dropped", "mark_silenced")


def _pow_tw_y_words(fn, n, words=None):
    """Y as encodings, zero words dropped (pw32n.y_words): pown's n as w0 =
    RN(n), w1 = RN(n - w0), w2 = RN of the rest, each exact, their sum n (an
    int64 is under 64 bits and three words of 24 hold it); rootn's 1/n as
    `words` words (default 3), each the nearest to what those before leave."""
    fmt = FP32
    if fn == "rootn":
        ws = _words(fmt, Fraction(1, n), 3 if words is None else words)
    else:
        ws, rest = [], Fraction(n)
        for _ in range(3 if words is None else words):
            if rest == 0:
                break
            w = _enc(fmt, rest)
            ws.append(w)
            rest -= _dec(fmt, w)
    return [w for w in ws if _dec(fmt, w) != 0]


def _pow_tw_y_error(fn, n, ws):
    """|Y - the sum of the words| / |Y|, an exact Fraction (Y = n or 1/n)."""
    y = Fraction(1, n) if fn == "rootn" else Fraction(n)
    s = sum((_dec(FP32, w) for w in ws), Fraction(0))
    return abs(y - s) / abs(y)


def _pow_tw_n_proofs(fn, n, G, GL, plog, pexp, ws, truncated=False, **over):
    """The seventeen static proofs of a pown or rootn build: _pow_tw_proofs'
    twelve and the five of the integer operand (n-int64, n-not-0-1,
    words-at-most-3, product-floor-3-words, and n-words-exact for pown or
    rootn-1/n-words for rootn), each evaluated, each a ValueError naming it
    ("static proof 'n-int64' failed: ..."), one doctored input naming each it
    breaks. `truncated` (a plant that drops a word, or a word count below what
    Y needs) leaves out the last, the one the truncation is meant to break;
    `over` is _pow_tw_proofs'. Returns the names that held, in order."""
    p = FP32.prec
    failed = []
    try:
        held = list(_pow_tw_proofs(G, GL, plog, pexp, **over))
    except ValueError as e:
        held = []
        failed.append(str(e))

    def proof(name, ok, why):
        if ok:
            held.append(name)
        else:
            failed.append(f"static proof {name!r} failed: {why}")
    proof("n-int64", -2 ** 63 <= n <= 2 ** 63 - 1,
          f"n = {n} is outside int64")
    proof("n-not-0-1", n not in (0, 1),
          "n = 0 and n = 1 are the small fragments (_build_pow_small)")
    proof("words-at-most-3", len(ws) <= 3, f"{len(ws)} words of Y")
    proof("product-floor-3-words", 3 * p >= p + GL,
          f"the product's three levels reach {3 * p} bits, GL asks {p + GL}")
    if not truncated:
        err = _pow_tw_y_error(fn, n, ws) if n != 0 else Fraction(1)
        if fn == "rootn":
            proof("rootn-1/n-words", err <= Fraction(1, 2 ** (3 * p - 2)),
                  f"1/n in {len(ws)} words is short by {float(err):.3e} of "
                  f"itself, over 2^-(3p-2); t = Y L needs 2^-(p+G) = "
                  f"2^-{p + G}")
        else:
            proof("n-words-exact", err == 0,
                  f"n = {n} in {len(ws)} words is short by {float(err):.3e}")
    if failed:
        raise ValueError("; ".join(failed))
    return held


def _pow_tw_n_core(b: Build, k_, cl, Yw, *, fn, n, negres, sgnw, up):
    """The core of fp32's pown and rootn, appended to the Build `b` (a
    _PowTwBuild whose meta holds fn, G, GL, GE, KL, KE, B1, B2, shift, plant,
    n): sign |x|^Y as three words and its one rounding, with Y = n or 1/n a
    constant of up to three words `Yw` (bank refs), the model's order
    (docs/studies/m3/pw32n.py :247 to :559), instruction for instruction. It is
    _pow_tw_core with four places changed: the product t = Y L takes Y in
    words (one word: the body of _pow_tw_core's), the bound's |Y k| term is the
    constant |n| (or 1/|n|) times |k|, the exact rule has the t_l = 0 test for
    pown and none for rootn (whose 1/n is inexact, so t1 is junk where t is an
    integer; V = 1 where the rule holds), and the rule beside 1's `up` is the
    sign of n's. Takes k_ (_pow_words(b)'s), cl (_classify_common's), negres
    (a SELECT condition set where the result is negative, or None), sgnw (the
    sign word or None) and up (a function of no arguments for the rule beside
    1). The screens (overflow and underflow of t) are here; the n-keyed rows
    are _pow_tw_n_rows'. Returns a namespace: bits and fl."""
    fmt = FP32
    p, mw = fmt.prec, fmt.man_w
    m = b.meta
    rnd = b.rnd
    G, GL, plog, pexp = m["G"], m["GL"], m["KL"], m["KE"]
    B1, B2, sh = m["B1"], m["B2"], m["shift"]
    ib, ZERO, ONE, INT1 = k_["ib"], k_["ZERO"], k_["ONE"], k_["INT1"]
    INF, INX = k_["INF"], k_["INX"]
    INXUNF, OVFINX, MARKW = k_["INXUNF"], k_["OVFINX"], k_["MARKW"]
    two_sum, fast_two_sum = b.two_sum, b.fast_two_sum
    at = _pow_tw_at
    cl_, ce = _pow_tw_constants(G, GL, plog, pexp, None)

    # ---- the logarithm: L = log2|x| in three words -----------------------
    at(b, "log-reduce", "reduce")
    clx = types.SimpleNamespace(x=cl.ax, ax=cl.ax)
    red = _log_reduce(b, "log2", cl_, k_, clx, None)
    r, kf = red.r, red.kf
    at(b, "log-table", "table")
    t0_, t1_, t2_ = _table(b, cl_, red.tc, k_,
                           tuple(lambda j, i=i: f"L{j}_{i}" for i in range(3)))
    nr = b.neg(r)
    y0, y1, y2 = _pow_tw_poly(b, cl_, *plog, r, nr, "L", "log")
    at(b, "log-Z", "Z")
    P0 = b.mul(y0, r)
    nE0 = b.fma(y0, nr, P0)                           # = -e0
    P1 = b.mul(y1, r)
    nE1 = b.fma(y1, nr, P1)
    P2 = b.mul(y2, r)
    at(b, "log-sum", "recon")
    F0s, Ea = fast_two_sum(t0_, P0)                   # |L0| >= |P0| or L0 = 0
    S1, errs = _cascade(b, [(Ea, False), (t1_, False), (nE0, True),
                            (P1, False)])
    S2 = _plain_sum(b, [(P2, False), (nE1, True), (t2_, False)]
                    + [(e, False) for e in errs])
    F0, F1 = fast_two_sum(F0s, S1)
    F1, F2 = fast_two_sum(F1, S2)
    F0, F1 = fast_two_sum(F0, F1)
    I0, I1, I2 = (b.const(f"IL2_{i}", cl_[f"IL2_{i}"]) for i in range(3))
    NI0, NI1 = (b.const(f"NIL2_{i}", cl_[f"NIL2_{i}"]) for i in range(2))
    g0 = b.mul(F0, I0)
    ng0 = b.fma(F0, NI0, g0)
    g1 = b.mul(F0, I1)
    ng1 = b.fma(F0, NI1, g1)
    g2 = b.mul(F1, I0)
    ng2 = b.fma(F1, NI0, g2)
    q0, q1, q2 = b.mul(F0, I2), b.mul(F1, I1), b.mul(F2, I0)
    Sk0, Ek_ = fast_two_sum(kf, g0)                   # |k| >= |g0| or k = 0
    Sk1, errs = _cascade(b, [(Ek_, False), (ng0, True), (g1, False),
                             (g2, False)])
    Sk2 = _plain_sum(b, [(q2, False), (q1, False), (q0, False),
                         (ng2, True), (ng1, True)]
                     + [(e, False) for e in errs])
    L0, L1 = fast_two_sum(Sk0, Sk1)
    L1, L2 = fast_two_sum(L1, Sk2)
    L0, L1 = fast_two_sum(L0, L1)
    if _act(b, "l3_dropped"):
        L2 = ZERO
    b.probes.update(L0=L0, L1=L1, L2=L2, r=r, kf=kf)

    # ---- t = Y L in three words: Y in up to three words ------------------
    # levels 0 (Y0 L0) and 1 (Y0 L1, Y1 L0) by TwoProd, level 2 (Y0 L2, Y1 L1,
    # Y2 L0) rounded, level 3 and below dropped (2^-72 of t, the logarithm's
    # own floor)
    at(b, "product", "reduce")
    nL0, nL1 = b.neg(L0), b.neg(L1)
    Y0 = Yw[0]
    Q0 = b.mul(Y0, L0)
    pnE0 = b.fma(Y0, nL0, Q0)                         # -(the error of Q0)
    Q1 = b.mul(Y0, L1)
    pnE1 = b.fma(Y0, nL1, Q1)
    Q2 = b.mul(Y0, L2)
    th0 = Q0
    if len(Yw) == 1:
        u0, u1 = b.two_diff(Q1, pnE0)                 # e0 + Q1 = u0 + u1
        lv2 = b.sub(b.add(Q2, u1), pnE1)              # Q2 + u1 + e1
        t0, tc1 = fast_two_sum(Q0, u0)                # |Q0| >= |u0|
        t1, t2 = two_sum(tc1, lv2)
    else:
        Y1 = Yw[1]
        R10 = b.mul(Y1, L0)
        pnE10 = b.fma(Y1, nL0, R10)
        R11 = b.mul(Y1, L1)
        lv2t = [(R11, False), (Q2, False)]
        if len(Yw) > 2:
            lv2t.insert(0, (b.mul(Yw[2], L0), False))
        # level 1: Q1 + Y1 L0 + e0 by a TwoSum chain (exact); the errors fall
        # to level 2 with the TwoProd errors of the level-1 products
        S1p, errsp = _cascade(b, [(Q1, False), (R10, False), (pnE0, True)])
        S2p = _plain_sum(b, lv2t + [(pnE1, True), (pnE10, True)]
                         + [(e, False) for e in errsp])
        t0, t1 = fast_two_sum(Q0, S1p)
        t1, t2 = fast_two_sum(t1, S2p)
        t0, t1 = fast_two_sum(t0, t1)
    b.probes.update(th0=th0, t0=t0, t1=t1, t2=t2)
    # the screens, on the rounded product (an overflowed product is +-inf)
    hi_t = fmt.emax + 2
    ovs = b.cmple(b.const("TOVF", _enc_exact(fmt, hi_t)), th0)
    uns = b.cmple(th0, b.const("TUNF", _enc_exact(fmt, fmt.emin - p - 2)))

    # ---- the bound's coefficient w: Bv = |V0| w --------------------------
    at(b, "test", "head2")
    wB = b.const("BREL", _pow2(fmt, -(p + G) + sh))
    if B1:
        wB = b.fma(b.fabs(t0), b.const("B1", _enc(fmt, B1 * 2 ** sh)), wB, RUP)
    if B2:
        # |Y k| is |k| times |n| (pown) or 1/|n| (rootn), a constant
        ay = Fraction(1, abs(n)) if fn == "rootn" else Fraction(abs(n))
        wB = b.fma(b.fabs(kf), b.const("YB2", _enc(fmt, ay * B2 * 2 ** sh,
                                                   RUP)), wB, RUP)

    # ---- 2^t: M1's fp32 exp2 with a three-word argument ------------------
    at(b, "exp-reduce", "reduce")
    MAGIC = b.const("MAGIC", ce["MAGIC"])
    tq = b.fma(t0, b.const("EIGHT", ce["EIGHT"]), MAGIC)
    nf = b.sub(tq, MAGIC)
    rp = b.fma(nf, b.const("NINV8", ce["NINV8"]), t0)  # t0 - n/8: exact
    a0, a1 = fast_two_sum(rp, t1)                     # rp = 0 or |rp| >= |t1|
    R1_, R2_ = two_sum(a1, t2)
    R0_ = a0
    LN0, LN1, LN2 = (b.const(f"LN2_{i}", ce[f"LN2_{i}"]) for i in range(3))
    NLN0, NLN1 = (b.const(f"NLN2_{i}", ce[f"NLN2_{i}"]) for i in range(2))
    c00 = b.mul(R0_, LN0)
    n00 = b.fma(R0_, NLN0, c00)
    c01 = b.mul(R0_, LN1)
    n01 = b.fma(R0_, NLN1, c01)
    c10 = b.mul(R1_, LN0)
    n10 = b.fma(R1_, NLN0, c10)
    d02, d11, d20 = b.mul(R0_, LN2), b.mul(R1_, LN1), b.mul(R2_, LN0)
    s0, E1 = fast_two_sum(c00, c01)                   # |c00| >= |c01|
    acc, errs = _cascade(b, [(E1, False), (c10, False), (n00, True)])
    s2 = _plain_sum(b, [(d20, False), (d11, False), (d02, False),
                        (n10, True), (n01, True)]
                    + [(e, False) for e in errs])
    r0, r1 = fast_two_sum(s0, acc)
    r1, r2 = fast_two_sum(r1, s2)
    r0, r1 = fast_two_sum(r0, r1)
    nr0 = b.neg(r0)
    b.probes.update(tq=tq, nf=nf, rp=rp, r0=r0, r1=r1, r2=r2)
    at(b, "exp-table", "lookup")
    T0, T1, T2 = _table(b, ce, tq, k_,
                        tuple(lambda j, i=i: f"T{j}_{i}" for i in range(3)))
    b.probes.update(T0=T0, T1=T1, T2=T2)
    at(b, "exp-scale", "scale")
    sc = _scale(b, "exp2", rnd, tq, ce, G, None, k_)
    y0, y1, y2 = _pow_tw_poly(b, ce, *pexp, r0, nr0, "E", "exp")
    at(b, "exp-Z", "Z")
    z0 = b.mul(y0, r0)
    nze0 = b.fma(y0, nr0, z0)                         # -e
    z1a = b.mul(y1, r0)
    nze1 = b.fma(y1, nr0, z1a)
    ep0, ep1 = fast_two_sum(ONE, z0)
    z1b = b.mul(ep0, r1)
    nze2 = b.fma(ep0, b.neg(r1), z1b)
    zz, e_a = two_sum(z1a, z1b)
    zz, e_b = two_sum(zz, b.neg(nze0))
    lvl2 = b.sub(b.sub(b.add(b.add(e_a, e_b), b.mul(y2, r0)), nze1), nze2)
    ep1 = b.add(ep1, b.sub(z1a, nze0))
    lvl2 = b.fma(ep1, r1, lvl2)
    lvl2 = b.fma(ep0, r2, lvl2)
    half_r1 = b.mul(b.mul(r1, b.const("HALF", ce["HALF"])), ep0)
    lvl2 = b.fma(half_r1, r1, lvl2)
    Z0, Z1 = fast_two_sum(z0, zz)
    Z1, Z2 = fast_two_sum(Z1, lvl2)
    at(b, "exp-recon", "recon")
    Pa = b.mul(T0, Z0)
    nPa = b.fma(T0, b.neg(Z0), Pa)
    Pb = b.mul(T0, Z1)
    nPb = b.fma(T0, b.neg(Z1), Pb)
    Qa = b.mul(T1, Z0)
    nQa = b.fma(T1, b.neg(Z0), Qa)
    S0, s1 = fast_two_sum(T0, Pa)
    mm, m1 = two_sum(s1, T1)
    mm, m2 = two_sum(mm, b.neg(nPa))
    mm, m3 = two_sum(mm, Pb)
    mm, m4 = two_sum(mm, Qa)
    l2_ = b.add(b.add(b.add(m1, m2), b.add(m3, m4)), T2)
    l2_ = b.sub(b.sub(l2_, nPb), nQa)
    l2_ = b.fma(T0, Z2, l2_)
    l2_ = b.fma(T1, Z1, l2_)
    l2_ = b.fma(T2, Z0, l2_)
    V0, V1 = fast_two_sum(S0, mm)
    V1, V2 = fast_two_sum(V1, l2_)
    V0, V1 = fast_two_sum(V0, V1)

    # ---- the exact power of two, in-lane ---------------------------------
    at(b, "exact", "final")
    jz = b.icmplt(b.iand(tq, ib(N - 1)), INT1)
    ex = b.sel(b.cmpeq(rp, ZERO), ZERO, jz)
    if fn != "rootn":
        ex = b.sel(b.cmpeq(t1, ZERO), ZERO, ex)       # pown's t_l = 0
    ex = b.sel(b.cmpeq(r, ZERO), ZERO, ex)
    if fn == "rootn":                         # V = 1 where the rule holds
        V0, V1, V2 = b.sel(ONE, V0, ex), b.sel(ZERO, V1, ex), \
            b.sel(ZERO, V2, ex)
    if sgnw is not None:
        V0, V1, V2 = (b.ixor(v, sgnw) for v in (V0, V1, V2))
    b.probes.update(V0=V0, V1=V1, V2=V2, Vh=V0, ex=ex)

    # ---- the final rounding and the in-lane test -------------------------
    at(b, "test", "final")
    lo = _round_to_odd_add(b, V1, V2, INT1)
    R = b.add(V0, lo, rnd)
    aV0 = b.fabs(V0)
    ath = b.fabs(t0)
    Bv = b.mul(aV0, wB, RUP)
    lo_dn = _round_to_odd_add(b, V1, b.sub(V2, Bv, RDN), INT1)
    lo_up = _round_to_odd_add(b, V1, b.add(V2, Bv, RUP), INT1)
    R1 = b.add(V0, lo_dn, rnd)
    R2 = b.add(V0, lo_up, rnd)
    mk = b.ixor(R1, R2)
    if rnd in (RNE, RMM):
        g1 = b.add(V0, lo_dn, RUP)
        g2 = b.add(V0, lo_up, RDN)
        mk = b.sel(ONE, mk, b.cmple(g1, g2))
    b.probes.update(R=R, R1=R1, R2=R2, Bv=Bv)

    # ---- the fixed grid: a result that may be subnormal ------------------
    at(b, "fixed-grid", "fixed-grid")
    Cu = sc.Cu if sgnw is None else b.ixor(sc.Cu, sgnw)
    Zg = b.add(Cu, V0)
    Wg = b.sub(Zg, Cu)
    zr = b.sub(V0, Wg)
    ro = _round_to_odd_add(b, zr, lo, INT1)
    Ws = b.sub(b.add(Zg, ro, rnd), Cu)
    if sgnw is not None:
        Ws = b.ior(Ws, sgnw)
    if sc.hu is not None:
        c1 = b.cmpeq(b.fabs(zr), sc.hu)
        c1 = b.sel(ONE, c1, b.cmpeq(zr, ZERO))
    else:
        c1 = b.cmpeq(zr, ZERO)
    smallo = b.cmple(b.fabs(lo), Bv)
    msub = b.sel(smallo, ZERO, c1)
    Wsel = b.sel(Ws, R, sc.sub_p)
    mk = b.sel(ONE, mk, b.sel(msub, ZERO, sc.sub_p))
    tn = b.sel(ONE, b.cmplt(b.fabs(R), ONE), sc.klt)
    tinyu = b.sel(tn, ZERO, sc.sub_p)

    # ---- the scaling, the flag word, the mark ----------------------------
    at(b, "final", "final")
    Y1 = b.mul(Wsel, sc.S1)
    FIN = b.mul(Y1, sc.S2, rnd)
    ovf = b.cmpeq(b.mul(b.fabs(Y1), sc.S2, RUP), INF)
    fl = b.sel(OVFINX, b.sel(INXUNF, INX, tinyu), ovf)
    tinyt = b.icmplt(ath, b.const("TINYT", _pow2(fmt, -(p + 3))))
    mk = b.sel(ZERO, mk, tinyt)
    mk = b.sel(ZERO, mk, ex)
    if not _act(b, "mark_silenced"):
        fl = b.ior(fl, b.sel(MARKW, ZERO, mk))
    OFF = m["OFF"]
    lowk = b.icmplt(sc.Ek, ib(fmt.emin - p + 1 + fmt.bias + OFF, "K_SUBMIN"))
    exrep = b.sel(b.sel(ZERO, b.sel(ZERO, ONE, lowk), ovf), ZERO, ex)
    fl = b.sel(ZERO, fl, exrep)
    bits = FIN

    # ---- the rule beside 1 -----------------------------------------------
    at(b, "beside-1", "final")
    upref = up()
    one_m = 1 << (p - 1)

    def nbr(sign, away):
        return b.const(f"NB{sign}{int(away)}", sf.round_pack(
            fmt, sign, 8 * one_m + (1 if away else -1), -(p - 1) - 3,
            rnd)[0])
    nb = b.sel(nbr(0, True), nbr(0, False), upref)
    if negres is not None:
        nb = b.sel(b.sel(nbr(1, True), nbr(1, False), upref), nb, negres)
    side = b.sel(ZERO, tinyt, ex)
    bits = b.sel(nb, bits, side)
    fl = b.sel(INX, fl, side)
    b.probes.update(FIN=FIN, mk=mk, tinyt=tinyt)

    # ---- the screens -----------------------------------------------------
    at(b, "special", "special")

    def signed_pair(role, pos, neg):
        if negres is None:
            return b.const(role + "_P", pos)
        return b.sel(b.const(role + "_N", neg), b.const(role + "_P", pos),
                     negres)
    ovfb = signed_pair("OVFB", sf.round_pack(fmt, 0, 3, fmt.emax, rnd)[0],
                       sf.round_pack(fmt, 1, 3, fmt.emax, rnd)[0])
    unfb = signed_pair("UNFB", sf.round_pack(fmt, 0, 1, fmt.emin - mw - 2,
                                             rnd)[0],
                       sf.round_pack(fmt, 1, 1, fmt.emin - mw - 2, rnd)[0])
    bits = b.sel(ovfb, bits, ovs)
    fl = b.sel(OVFINX, fl, ovs)
    bits = b.sel(unfb, bits, uns)
    fl = b.sel(INXUNF, fl, uns)
    return types.SimpleNamespace(bits=bits, fl=fl)


def _pow_tw_n_rows(b, k_, cl, fn, n, sgnw, bits, fl):
    """pown's and rootn's rows over the core's answer (pw32n.build :576 to
    :602, the double word's _pown_rows and _build_rootn's): pown at x = +-0
    (the sign by x's where n is odd; +-0 for n > 0, +-inf and divideByZero for
    n < 0), x = +-inf, a NaN; rootn at x = +-inf, +-0 (the sign by x's where n
    is odd; rootn_m0_neg takes x's at an even n), an even n's negative x
    (invalid), a NaN. Lowest priority first."""
    ZERO, INF, QNAN = k_["ZERO"], k_["INF"], k_["QNAN"]
    INVALID, INX = k_["INVALID"], k_["INX"]
    DIVZ = k_["ib"](sf.FLAG_DIVZERO, "FL_DIVZERO")

    def sgn(v):
        return v if sgnw is None else b.ixor(v, sgnw)
    loud = INX if _act(b, "n_row_loud") else ZERO
    if fn == "pown":
        bits = b.sel(sgn(ZERO if n > 0 else INF), bits, cl.iszero)
        fl = b.sel(DIVZ if n < 0 else ZERO, fl, cl.iszero)
        bits = b.sel(sgn(INF if n > 0 else ZERO), bits, cl.isinf)
        fl = b.sel(loud, fl, cl.isinf)
    else:
        bits = b.sel(sgn(INF if n > 0 else ZERO), bits, cl.isinf)
        fl = b.sel(loud, fl, cl.isinf)
        zsign = sgnw
        if n % 2 == 0 and _act(b, "rootn_m0_neg"):
            zsign = b.iand(cl.x, b.const("SIGN", FP32.sign_mask))
        zb = ZERO if n > 0 else INF
        bits = b.sel(zb if zsign is None else b.ixor(zb, zsign), bits,
                     cl.iszero)
        fl = b.sel(DIVZ if n < 0 else ZERO, fl, cl.iszero)
        if n % 2 == 0:
            negnz = b.sel(ZERO, b.sel(ZERO, cl.neg, cl.iszero), cl.isnan)
            bits = b.sel(QNAN, bits, negnz)
            fl = b.sel(INVALID, fl, negnz)
    bits = b.sel(QNAN, bits, cl.isnan)
    fl = b.sel(b.sel(INVALID, ZERO, cl.issnan), fl, cl.isnan)
    return bits, fl


def _build_pow_tw_n(b: Build, x, fn):
    """pown or rootn at fp32 (the shared body of the two front ends): classify
    x, the sign (x's where n is odd: sgnw = x's sign bit), Y's words from
    meta["yw"] as bank words (roles N0..N2 for pown, R0..R2 for rootn),
    _pow_tw_n_core, then the rows. Returns (result, flag word)."""
    fmt = b.fmt
    n = b.meta["n"]
    k_ = _pow_words(b)
    ZERO, ONE = k_["ZERO"], k_["ONE"]
    _pow_tw_at(b, "classify", "classify")
    cl = _classify_common(b, k_)
    _pow_tw_at(b, "front", "front")
    odd = n % 2 != 0
    negres = cl.neg if odd else None
    sgnw = b.iand(x, b.const("SIGN", fmt.sign_mask)) if odd else None
    pre = "R" if fn == "rootn" else "N"
    Yw = [b.const(f"{pre}{i}", w) for i, w in enumerate(b.meta["yw"])]

    def up():
        gt1 = b.icmplt(ONE, cl.ax)                    # |x| > 1
        return b.sel(ZERO, ONE, gt1) if n < 0 else gt1
    core = _pow_tw_n_core(b, k_, cl, Yw, fn=fn, n=n, negres=negres,
                          sgnw=sgnw, up=up)
    b.phase = "special"
    bits, fl = _pow_tw_n_rows(b, k_, cl, fn, n, sgnw, core.bits, core.fl)
    b.label_of = b.label_of[:len(b.body)]
    return bits, fl


def _build_pown_tw(b: Build, x):
    """pown(x, n) at fp32, n = b.meta["n"] (not 0 or 1: those are
    _build_pow_small): n in one to three words (_pow_tw_y_words), the triple
    word's core, pown's rows. Returns (result, flag word)."""
    return _build_pow_tw_n(b, x, "pown")


def _build_rootn_tw(b: Build, x):
    """rootn(x, n) at fp32, n = b.meta["n"] (not 1; rootn(x, 0) is refused by
    pow_n): 1/n in THREE words (one where n is a power of two), the triple
    word's core with the exact rule's t_l = 0 test left out and V = 1 where it
    holds, rootn's rows. Returns (result, flag word)."""
    return _build_pow_tw_n(b, x, "rootn")


_POW_TW_N_BUILDERS = {"pown": _build_pown_tw, "rootn": _build_rootn_tw}


def _check_pow_tw_n_plant_fired(b: Build):
    """A plant of _POW_TW_N_PLANTS or the two shared keys whose fault the build
    never reached is refused by name (as _check_pow_tw_plant_fired does)."""
    plant = b.meta.get("plant")
    if (plant in _POW_TW_N_PLANTS or plant in _POW_TW_N_SHARED_PLANTS) \
            and plant not in b._fired:
        raise ValueError(f"plant {plant!r} does not apply to {b.meta['fn']} "
                         f"at fp32: the fault is not reached")


def _build_pow_tw_n_family(name, fmt, rnd, guard, shift, plant, n):
    """pown or rootn at fp32 at the integer operand n, built as the triple
    word (the section's comment): a Build (a _PowTwBuild) with inputs ("a",)
    = x, its meta set (the core's, and n, yw: the encodings of Y's words,
    ywords: their count), the front end called and the Build finished. n = 0
    and n = 1 are the small fragments (_build_pow_small, no core, no plant).
    Refused by name: a missing n, an n outside int64 (pow_n's), rootn's n = 0,
    a plant outside _POW_TW_N_PLANTS and the two shared keys, and one the
    build cannot reach (n_low_dropped where n has one word, n_word3_dropped
    for pown: it has no lane at a three-word n, or where Y has under three
    words, rootn_m0_neg at an odd n or in pown)."""
    if n is None:
        raise ValueError(f"{name} needs its integer operand n: a constant of "
                         f"the fragment (n=...)")
    n = pow_n(name, n)
    if rnd not in sf.RND_NAMES:
        raise ValueError(f"rounding attribute {rnd!r} is not one of the five")
    if plant is not None and plant not in _POW_TW_N_PLANTS \
            and plant not in _POW_TW_N_SHARED_PLANTS:
        if plant in _POW_TW_PLANTS:
            raise ValueError(f"plant {plant!r} does not apply to {name} at "
                             f"fp32: the fault is not reached")
        raise ValueError(f"unknown plant {plant!r} at fp32: "
                         f"{', '.join(list(_POW_TW_N_PLANTS) + list(_POW_TW_N_SHARED_PLANTS))}")
    if n in (0, 1):
        if plant is not None:
            raise ValueError(f"plant {plant!r} does not apply to {name} at "
                             f"fp32, n = {n}: the small fragment has no core")
        return _build_pow_small(name, fmt, rnd, n)
    P = _plan_pow_tw(guard)
    ws = _pow_tw_y_words(name, n)
    if plant == "n_word_ulp":
        ws[0] += 1
    if plant == "n_low_dropped":
        if name == "rootn":
            raise ValueError("plant 'n_low_dropped' does not apply to rootn "
                             "at fp32: its Y is 1/n, not n's words")
        if len(ws) < 2:
            raise ValueError(f"plant 'n_low_dropped' does not apply to pown "
                             f"at fp32, n = {n}: n has one word")
        ws = ws[:1]
    if plant == "n_word3_dropped":
        if name == "pown":
            raise ValueError("plant 'n_word3_dropped' does not apply to pown "
                             "at fp32: pown has no lane at a three-word n")
        if len(ws) < 3:
            raise ValueError(f"plant 'n_word3_dropped' does not apply to "
                             f"rootn at fp32, n = {n}: 1/n has {len(ws)} "
                             f"words")
        ws = ws[:2]
    if plant == "rootn_m0_neg" and (name != "rootn" or n % 2):
        raise ValueError(f"plant 'rootn_m0_neg' does not apply to {name} at "
                         f"fp32, n = {n}: rootn at an even n only")
    truncated = plant in ("n_word_ulp", "n_low_dropped", "n_word3_dropped")
    proofs = _pow_tw_n_proofs(name, n, P.G, P.GL, P.KL, P.KE, ws, truncated)
    b = _PowTwBuild(fmt, rnd, f"{name}-fp32-{sf.RND_NAMES[rnd]}-tw-n{n}")
    b.inputs = ("a",)
    b.meta.update(fn=name, G=P.G, GL=P.GL, GE=P.GE, KL=P.KL, KE=P.KE, B1=P.B1,
                  B2=P.B2, shift=shift, plant=plant, family="triple word",
                  N=N, n=n, proofs=proofs, yw=tuple(ws), ywords=len(ws))
    if truncated:
        b._fired.add(plant)       # the fault is in the words, set above
    bits, fl = _POW_TW_N_BUILDERS[name](b, ("in", "a"))
    b.finish(bits, fl)
    _check_pow_tw_n_plant_fired(b)
    return b


# ---- the constants of fp32's pown and rootn, checked (parcel M3F2) ------------
#
# check_pow_tw_n_constants asks the BUILT fragment's words, by role, of the same
# independent enclosures as check_pow_tw_constants (the section above: the
# logarithm's and the exponential's tables, polynomials, reduction words, the
# screens, the neighbours of 1 and the responses), and of the new roles of the
# integer operand, derived in their own form from n alone:
#
#   N0..N2 (pown)    n in words, each the nearest to what the ones before
#                    leave of the exact integer n; the words' sum is n EXACTLY
#                    and none is zero (so the count is the right one)
#   R0..R2 (rootn)   1/n in words, each the nearest to what the ones before
#                    leave of 1/n; the sum within 2^-(3p-2) of 1/n, a power of
#                    two n a single exact word
#   YB2              the bound's |Y k| coefficient: |n| (pown) or 1/|n|
#                    (rootn) times B2 = 2^-(3p-5), rounded UPWARD
#   SIGN             held where n is odd (the result's sign), and only then
# It does not run check_pow_tw_scale's lanes (they take a pair lane):
# _check_pow_tw_n_scale runs lanes x = 2^m through the build instead.

_POW_TW_N_CHECK_NS = (3, -2, 17, 1000, 2 ** 24 + 1, 2 ** 40, 2 ** 48 + 1,
                      2 ** 62 + 2 ** 37 + 1)


def _check_pow_tw_n_scale(b: Build, findings):
    """The scale offsets and the fixed grid's words where they act, on lanes
    x = 2^m through the n-keyed build: pown (t = n m) at the m whose t has
    |8 t| below 2^(p-2), rootn (t = m / n) at the m that n divides, each run
    through the unpruned body, nf = 8 t, Ek, S1 and S2 against the exact k = t.
    -> lanes run (few where m is not representable: a large n of rootn)."""
    fmt, p, mw = b.fmt, b.fmt.prec, b.fmt.man_w
    ew, _mw = _TRIG_FIELDS[fmt.name]
    emin, emax = 2 - 2 ** (ew - 1), 2 ** (ew - 1) - 1
    bias, OFF = emax, b.meta["OFF"]
    fn, n = b.meta["fn"], b.meta["n"]
    tag = f"{fn} {fmt.name} {sf.RND_NAMES[b.rnd]} n = {n}"
    ran = 0
    for m in range(emin - p + 1, emax + 1):
        t = Fraction(n * m) if fn == "pown" else Fraction(m, n)
        if t.denominator != 1 or abs(8 * t) >= 2 ** (p - 2)                 or not emin - p - 2 <= t <= emax + 1:
            continue
        k = int(t)
        x = _enc_exact(fmt, Fraction(2) ** m)
        _res, _fl, pr = b.run((x,), ("nf", "t0", "t1", "t2", "Ek", "S1", "S2",
                                     "rp"))
        if _dec(fmt, pr["nf"]) != 8 * k or _dec(fmt, pr["rp"]) != 0 \
                or _dec(fmt, pr["t0"]) != t or _dec(fmt, pr["t1"]) != 0 \
                or _dec(fmt, pr["t2"]) != 0:
            findings.append(f"{tag}: x = 2^{m}: t is {_dec(fmt, pr['t0'])} + "
                            f"{_dec(fmt, pr['t1'])} + {_dec(fmt, pr['t2'])}, "
                            f"nf {_dec(fmt, pr['nf'])}, want t = {t}")
            continue
        ran += 1
        if pr["Ek"] != k + bias + OFF:
            findings.append(f"{tag}: x = 2^{m} (k = {k}): Ek = {pr['Ek']}, "
                            f"want {k + bias + OFF}")
        for nm, kk in (("S1", k // 2), ("S2", k - k // 2)):
            u = sf.unpack(fmt, pr[nm])
            if (u.kind != sf.NORM or u.sign or u.m != 1 << mw
                    or u.e + mw != kk):
                findings.append(f"{tag}: x = 2^{m} (k = {k}): {nm} = "
                                f"{pr[nm]:#x} is not 2^{kk}")
    return ran


def _check_pow_tw_n_build(b: Build, findings, scale=True):
    """Every derived constant of one built fp32 pown or rootn fragment against
    its independent derivation, by role (the section's comment; the constants
    shared with pow's and powr's are _check_pow_tw_build's, derived again).
    -> (constants checked, lanes run)."""
    fmt, p, W = b.fmt, b.fmt.prec, b.fmt.width
    fn, G, n = b.meta["fn"], b.meta["G"], b.meta["n"]
    ew, mw = _TRIG_FIELDS[fmt.name]
    emax, emin = 2 ** (ew - 1) - 1, 2 - 2 ** (ew - 1)
    bias = emax
    tag, verify, point, seen, count = _verifier(b, findings)
    tag = f"{tag} n = {n}"

    def bits_are(role, want):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            return
        count[0] += 1
        got = b.words[b.roles[role][1]]
        if got != want:
            findings.append(f"{tag} {role}: {got:#x} is not {want:#x}")

    def words_of(prefix_roles, lo, hi):
        for role in prefix_roles:
            w = verify(role, "rn", lo, hi)
            lo, hi = lo - w, hi - w
        return lo, hi
    m = b.meta
    GL, KL, KE, B1, B2, proofs = _check_pow_tw_plan(fmt, G)
    if m["GL"] != GL or m["GE"] != G:
        findings.append(f"{tag}: (GL, GE) = {(m['GL'], m['GE'])} is not the "
                        f"re-derived {(GL, G)}")
    if (m["KL"], m["KE"]) != (KL, KE):
        findings.append(f"{tag}: the plan {(m['KL'], m['KE'])} is not the "
                        f"re-derived {(KL, KE)}")
    if (m["B1"], m["B2"]) != (B1, B2):
        findings.append(f"{tag}: (B1, B2) = {(m['B1'], m['B2'])} is not the "
                        f"re-derived {(B1, B2)}")
    # the five proofs of the integer operand follow pow's twelve
    held = list(m["proofs"])
    extra = ["n-int64", "n-not-0-1", "words-at-most-3",
             "product-floor-3-words"]
    extra.append("rootn-1/n-words" if fn == "rootn" else "n-words-exact")
    if m["plant"] in ("n_word_ulp", "n_low_dropped", "n_word3_dropped"):
        extra = extra[:4]               # the plant leaves the last one out
    if held != proofs + extra:
        findings.append(f"{tag}: the static proofs that held are {held}, "
                        f"not {proofs + extra}")
    shift = m["shift"]
    # ---- the integer operand's words, in their own form ----
    roles = [f"{'R' if fn == 'rootn' else 'N'}{i}" for i in range(3)]
    held_roles = [r for r in roles if r in b.roles]
    if held_roles != roles[:len(held_roles)] or not held_roles:
        findings.append(f"{tag}: the word roles held are {held_roles}")
    if fn == "pown":
        # an exact integer may sit on a tie of the grid (2^24 + 1 between 2^24
        # and 2^24 + 2): the word is then the one with the even significand,
        # which _why_not's strict "rn" refuses, so the rule is written here
        left = Fraction(n)
        for role in held_roles:
            seen.add(role)
            count[0] += 1
            bits = b.words[b.roles[role][1]]
            w = _dec(fmt, bits)
            up = _dec(fmt, sf.next_up(fmt, bits)[0])
            dn = _dec(fmt, sf.next_down(fmt, bits)[0])
            tie = left in ((w + up) / 2, (w + dn) / 2)
            if not ((w + dn) / 2 <= left <= (w + up) / 2) or (tie
                                                            and bits & 1):
                findings.append(f"{tag} {role}: {bits:#x} = {_show(w)} is not"
                                f" the nearest (even on a tie) to {left}")
            left -= w
        if left != 0:
            findings.append(f"{tag}: n less its {len(held_roles)} words is "
                            f"{left}, not 0")
    else:
        inv = Fraction(1, n)
        left, _hi = words_of(held_roles, inv, inv)
        if abs(left) > abs(inv) / 2 ** (3 * p - 2):
            findings.append(f"{tag}: 1/n less its {len(held_roles)} words is "
                            f"{float(left):.3e}, over 2^-(3p-2) of itself")
    for r in held_roles:
        if b.words[b.roles[r][1]] & ((1 << (W - 1)) - 1) == 0:
            findings.append(f"{tag} {r}: a zero word is held")
    odd = n % 2 != 0
    ay = Fraction(1, abs(n)) if fn == "rootn" else Fraction(abs(n))
    verify("YB2", "ru", ay * B2 * 2 ** shift, ay * B2 * 2 ** shift)
    # ---- the logarithm's words (GL) ----
    magic_bits = ((bias + p - 1) << mw) | (1 << (mw - 1))
    magic = Fraction(3, 2) * 2 ** (p - 1)
    point("MAGIC", magic)
    point("SIXTEEN", 16)
    point("SIXTEENTH", Fraction(1, 16))
    point("NMAGIC16", -magic / 16)
    point("HALF", Fraction(1, 2))
    point("NEGONE", -1)
    point("MINN", Fraction(2) ** emin)
    point("P2P", Fraction(2) ** p)
    for j in range(N):
        lo, hi = _check_log16(16 if j == 0 else 8 + j)
        words_of([f"L{j}_{i}" for i in range(3)], lo, hi)
    K3, K2, D = KL
    for i in range(K3 + K2, D + 1):
        c = Fraction((-1) ** i, i + 1)
        verify(f"LY{i}", "rn", c, c)
    for i in range(K3, K3 + K2):
        c = Fraction((-1) ** i, i + 1)
        words_of([f"LA{i}_{k}" for k in range(2)], c, c)
    for i in range(K3):
        c = Fraction((-1) ** i, i + 1)
        words_of([f"LB{i}_{k}" for k in range(3)], c, c)
    lo, hi = _check_inv_ln2()
    w0 = verify("IL2_0", "rn", lo, hi)
    w1 = verify("IL2_1", "rn", lo - w0, hi - w0)
    verify("IL2_2", "rn", lo - w0 - w1, hi - w0 - w1)
    point("NIL2_0", w0, negated=True)
    point("NIL2_1", w1, negated=True)
    # ---- the exponential's (G) ----
    point("EIGHT", 8)
    point("NINV8", Fraction(-1, 8))
    l2lo, l2hi = _check_ln2()
    w0 = verify("LN2_0", "rn", l2lo, l2hi)
    w1 = verify("LN2_1", "rn", l2lo - w0, l2hi - w0)
    verify("LN2_2", "rn", l2lo - w0 - w1, l2hi - w0 - w1)
    point("NLN2_0", w0, negated=True)
    point("NLN2_1", w1, negated=True)
    for j in range(N):
        lo, hi = _check_two_to_eighth(j)
        words_of([f"T{j}_{i}" for i in range(3)], lo, hi)
    K3, K2, D = KE
    for i in range(K3 + K2, D + 1):
        verify(f"EY{i}", "rn", Fraction(1, math.factorial(i + 1)),
               Fraction(1, math.factorial(i + 1)))
    for i in range(K3, K3 + K2):
        c = Fraction(1, math.factorial(i + 1))
        words_of([f"EA{i}_{k}" for k in range(2)], c, c)
    for i in range(K3):
        c = Fraction(1, math.factorial(i + 1))
        words_of([f"EB{i}_{k}" for k in range(3)], c, c)
    point("C0", Fraction(1, 16))
    # ---- the bound, the screens, the gate, the neighbours, the responses ----
    point("BREL", Fraction(2) ** (-(p + G) + shift))
    verify("B1", "rn", B1 * 2 ** shift, B1 * 2 ** shift)
    point("TOVF", emax + 2)
    point("TUNF", emin - p - 2)
    point("TINYT", Fraction(1, 2 ** (p + 3)))
    for sign in ((0, 1) if odd else (0,)):
        for away in (0, 1):
            point(f"NB{sign}{away}", _check_pow_neighbour(b.rnd, sign, away,
                                                          p))
    for sign, tail in ((0, "_P"), (1, "_N")):
        ovf, unf = _check_pow_responses(fmt, b.rnd, sign)
        if sign == 0 or odd:
            bits_are("OVFB" + tail, ovf)
            bits_are("UNFB" + tail, unf)
    # ---- the words every routine has, from the IEEE fields ----
    full = (1 << W) - 1
    point("ZERO", 0)
    point("ONE", 1)
    bits_are("INT1", 1)
    bits_are("ABSM", full ^ (1 << (W - 1)))
    bits_are("INF", ((1 << ew) - 1) << mw)
    bits_are("QNAN", (((1 << ew) - 1) << mw) | (1 << (mw - 1)))
    bits_are("QBIT", 1 << (mw - 1))
    bits_are("SIGN_SHIFT", W - 1)
    bits_are("MANTISSA_WIDTH", mw)
    bits_are("MANTISSA_MASK", (1 << mw) - 1)
    # SIGN is held where n is odd (the sign word) or where rootn_m0_neg takes
    # x's sign at an even n, and not otherwise
    if odd or m["plant"] == "rootn_m0_neg":
        bits_are("SIGN", 1 << (W - 1))
    elif "SIGN" in b.roles:
        seen.add("SIGN")
        findings.append(f"{tag}: SIGN is held at an even n")
    for role, v in _POW_FLAG_WORDS.items():
        if role in b.roles or role == "FL_DIVZERO":
            bits_are(role, v)
    for v in _POW_SMALL_INTS:
        if f"I{v}" in b.roles:
            bits_are(f"I{v}", v)
    bits_are("K_OFFSET", magic_bits - bias)
    bits_are("K_OFFSET_SUB", magic_bits - bias - p)
    bits_are("C_WRAP", magic_bits + 9)
    OFF = p + 8
    if (bias + OFF) % 2:
        OFF += 1
    if m.get("OFF") != OFF:
        findings.append(f"{tag}: OFF = {m.get('OFF')} is not the re-derived "
                        f"{OFF}")
    bits_are("KOFFSET", magic_bits - 8 * (bias + OFF))
    bits_are("KBIAS1", bias - (bias + OFF) // 2)
    bits_are("K_EMIN_P1", emin + bias + OFF + 1)
    bits_are("K_EMIN", emin + bias + OFF)
    kd = emin + 2 * bias + OFF
    bits_are("K_KD", kd)
    if b.rnd in (RNE, RMM):
        bits_are("K_KD_P", kd - p)
    elif "K_KD_P" in b.roles:
        seen.add("K_KD_P")
        findings.append(f"{tag}: K_KD_P is held, the half grid is the nearest "
                        f"attributes'")
    bits_are("K_SUBMIN", emin - p + 1 + bias + OFF)
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    used = {s[1] for i in b.live_indices() for s in b.body[i][2]
            if s[0] == "w"}
    nameless = sorted(k for k in used - {ref[1] for ref in b.roles.values()})
    if nameless:
        findings.append(f"{tag}: words the fragment holds with no role: "
                        f"{[(k, hex(b.words[k])) for k in nameless]}")
    lanes = _check_pow_tw_n_scale(b, findings) if scale else 0
    return count[0], lanes


def check_pow_tw_n_constants(builder=None, attrs=sf.RND_MODES, names=None,
                             ns=None):
    """(lines, findings): re-derive every derived constant of fp32's pown and
    rootn (_POW_TW_N_BUILDERS) at each of `attrs` and, for each name, at each n
    of `ns` (default _POW_TW_N_CHECK_NS: odd and even, one to three words,
    rootn's three-word 1/n and a power of two's one word; pown only at 2^62 +
    2^37 + 1), by role (the section's comment). `builder(name, fmt, rnd, n)`
    is build with n=, or a faulted one for a test. `lines` say what was
    checked, one a function; `findings` are the differences, named by fragment
    and word, empty when none."""
    builder = builder or (lambda name, fmt, rnd, n: build(name, fmt, rnd, n=n))
    names = tuple(_POW_TW_N_BUILDERS) if names is None else tuple(names)
    ns = _POW_TW_N_CHECK_NS if ns is None else tuple(ns)
    lines, findings = [], []
    for name in names:
        n_const = n_lanes = n_frag = 0
        used = [k for k in ns
                if not (name == "rootn" and k == 2 ** 62 + 2 ** 37 + 1)]
        for n in used:
            for rnd in attrs:
                b = builder(name, FP32, rnd, n)
                c, ln = _check_pow_tw_n_build(b, findings, rnd == attrs[0])
                n_const += c
                n_lanes += ln
                n_frag += 1
        m = b.meta
        lines.append(
            f"{name} fp32 (triple word, integer operand): G = {m['G']}, GL = "
            f"{m['GL']}, plan (K3, K2, D) = {m['KL']} (logarithm) and "
            f"{m['KE']} (exponential): {n_const} derived constants in "
            f"{n_frag} fragments (n = {', '.join(str(k) for k in used)}, "
            f"under {len(attrs)} attributes), the words of n (pown: their "
            f"sum exactly n, none zero) or of 1/n (rootn: within 2^-(3p-2)), "
            f"YB2 rounded upward, SIGN only at an odd n, the plan and the "
            f"names of the seventeen static proofs re-derived; {n_lanes} "
            f"lanes x = 2^m of the scale words")
    return lines, findings


# ---- fp32: compound on the triple word (parcel M3F3) ----
#
# compound(x, n) = (1 + x)^n at fp32 is the triple word of pown's core (parcel
# M3F2's section above) with its logarithm log1p's, not log2's: u = 1 + x is
# split by TwoSum into uh + ul, the reduction and the table are log1p's, and a
# LOW-WORD block (label "log-lowword", scheduled in the phase "lowword") adds
# the part of the logarithm that the low word of 1 + x carries. It is built as
# docs/studies/m3/pw32c.py (parcel M3XN2's model) builds it with its variant
# fixB = "sum2+cross+cexact+yexact+rho3", instruction for instruction, on a
# COPY of _pow_tw_n_core (never a parameter on it, so that pown's and rootn's
# 155 fragments do not move). fixB's changes over M3XN's compound are four
# blocks in the low-word block (yexact: the reciprocal's residual in two words
# and exact products; cexact: the correction's low word by TwoProd and TwoSum;
# cross: rh * rho_l; rho3: the cube rho^3 / 3) and two compensated sums (the
# log-sum's S2 and the 1/ln 2 product's Sk2, _pow_tw_c_comp_sum). The model's
# header describes its first version: the code holds (the brief's rule).
#
# What differs from _pow_tw_n_core, place by place:
#   the logarithm   log1p's: _log_reduce(b, "log1p", ...), the constants
#                   _pow_tw_c_constants (log1p's plus the 1/ln 2 words; no P2P
#                   role, SMALL and TINY roles), the low-word block, two
#                   compensated sums
#   no sign word    negres = sgnw = None; the screens' words are the unsigned
#                   OVFB_P and UNFB_P
#   the exact rule  both tests: t_l = 0 and u_l = 0; V is not replaced by 1
#   beside 1        `up` is 1 + x > 1 iff x > 0 (the model's icmplt(ONE, |x|)
#                   there is read by nothing, and is not emitted)
#   the rows        x = +-inf, +-0, -1, below -1, NaN
#   probes          nf, kf and T0..T2 are set (the model's compound sets
#                   fewer: probes are no instructions)
# Words that are roles of compound alone: N0..N2 (n in words, as pown's),
# SMALL (15/256), K_BIAS_MAGIC, K_CLAMP, MANTISSA_WIDTH, THIRD (the format's
# nearest 1/3), HALF (the log's, the exponential's has the same bits), NEGONE,
# FL_INVALID, FL_DIVZERO; and the ones log1p's constants carry (TINY, K_OFFSET,
# ...). Registers (MEASURED over the n list, the five attributes): 32 values
# live, highest register r31 in every one of the 70 fragments (no odd/even
# pattern: pown's 28/27 and rootn's 27/26 had one), so a caller has 30 less 32
# = -2 registers and spills at once, as pow's does (the allocator has r3 to
# r31).

_POW_TW_C_PLANTS = {
    "compound_onep_rounded": "1 + x rounded before the logarithm: u_l, the "
                             "low word of 1 + x, dropped (the double word's "
                             "key of the same name, the same fault)",
    "n_word_ulp": "the first word of n one ulp off (the same fault as the "
                  "double word's n_word_ulp)",
    "n_low_dropped": "the words of n below the first left out, so the same "
                     "fragment where n has one word (refused where n has "
                     "one word)",
    "n_word3_dropped": "the third word of n dropped (refused where n has "
                       "under three words)",
    "n_row_loud": "the x = +-inf row's flag word left inexact: the answer "
                  "right, a flag raised (the double word's n_row_loud)",
}
# the keys of _POW_TW_PLANTS the copied core reaches (the same faults in the
# same lines); the other seven are refused by name at compound
_POW_TW_C_SHARED_PLANTS = ("l3_dropped", "mark_silenced")
# compound's labels: M3F1's tables and the one label of the low-word block
_POW_TW_C_PHASE_MAP = {**_POW_TW_PHASE_MAP, "log-lowword": "lowword"}
_POW_TW_C_PARTS = {**_POW_TW_PARTS, "log-lowword": "logarithm"}


@functools.lru_cache(maxsize=None)
def _pow_tw_c_constants(G, GL, plog, pexp):
    """(log1p's constants at GL with the 1/ln 2 words, exp2's at G): the
    model's (pw32n._consts for compound), shift 0, no constants' plant."""
    cl = dict(_log32_constants("log1p", FP32, GL, *plog, 0, None))
    w0, w1, w2 = _words(FP32, _inv_ln2(), 3)
    cl["IL2_0"], cl["IL2_1"], cl["IL2_2"] = w0, w1, w2
    cl["NIL2_0"], cl["NIL2_1"] = sf.negate(FP32, w0), sf.negate(FP32, w1)
    return cl, _tw_constants("exp2", FP32, G, *pexp, 0, None)


def _pow_tw_c_comp_sum(b, terms, extra=()):
    """A compensated sum of `terms` ([(ref, negated)], the first not
    negated): the TwoSum chain's sum plus the plain sum of the chain's errors
    and of `extra` (level-3 terms, [(ref, negated)]), added ONCE (the model's
    comp_sum, pw32c.py :57 to :66)."""
    acc, es = _cascade(b, terms)
    tail = [(e, False) for e in es] + list(extra)
    if not tail:
        return acc
    return b.add(acc, _plain_sum(b, tail))


def _pow_tw_c_core(b: Build, k_, cl, Yw, *, n):
    """The core of fp32's compound, appended to the Build `b` (a _PowTwBuild
    whose meta holds fn, G, GL, GE, KL, KE, B1, B2, shift, plant, n): the
    answer of (1 + x)^n with n a constant of up to three words `Yw` (bank
    refs), in the model's order (docs/studies/m3/pw32c.py :157 to :540, variant
    fixB), instruction for instruction. Takes k_ (_pow_words(b)'s) and cl
    (_classify_common's). The screens are here; the n-keyed rows are
    _pow_tw_c_rows'. Returns a namespace: bits and fl."""
    fmt = FP32
    p, mw = fmt.prec, fmt.man_w
    m = b.meta
    rnd = b.rnd
    G, GL, plog, pexp = m["G"], m["GL"], m["KL"], m["KE"]
    B1, B2, sh = m["B1"], m["B2"], m["shift"]
    ib, ZERO, ONE, INT1 = k_["ib"], k_["ZERO"], k_["ONE"], k_["INT1"]
    INF, INX = k_["INF"], k_["INX"]
    INXUNF, OVFINX, MARKW = k_["INXUNF"], k_["OVFINX"], k_["MARKW"]
    two_sum, fast_two_sum = b.two_sum, b.fast_two_sum
    at = _pow_tw_at
    cl_, ce = _pow_tw_c_constants(G, GL, plog, pexp)
    x = cl.x

    # ---- the logarithm: L = log2 (1 + x) in three words ------------------
    at(b, "log-reduce", "reduce")
    red = _log_reduce(b, "log1p", cl_, k_, cl, None)
    if _act(b, "compound_onep_rounded"):
        red.ul = ZERO
    r, kf = red.r, red.kf
    at(b, "log-table", "table")
    t0_, t1_, t2_ = _table(b, cl_, red.tc, k_,
                           tuple(lambda j, i=i: f"L{j}_{i}" for i in range(3)))
    # M1's triple-word log1p low word: rho = r_l / (1 + r) with r_l = u_l 2^-k
    # c as a double word, and log1p of it, rho - rho^2 / 2 + rho^3 / 3
    at(b, "log-lowword", "lowword")
    MANW = ib(mw, "MANTISSA_WIDTH")
    p2mk = b.ishl(b.isub(ib(fmt.bias + cl_["MAGIC"], "K_BIAS_MAGIC"), red.kb),
                  MANW)
    p2mk = b.sel(ZERO, p2mk, b.icmplt(
        ib(cl_["MAGIC"] + p + GL + 2, "K_CLAMP"), red.kb))
    ul2 = b.mul(red.ul, p2mk)
    rlh = b.mul(ul2, red.cc)
    nrle = b.fma(ul2, b.neg(red.cc), rlh)
    nr0 = b.neg(r)
    y = b.sub(ONE, r)
    for _ in range(2):
        e = b.fma(nr0, y, b.sub(ONE, y))
        y = b.fma(y, e, y)
    # yexact: nrho_l = nre + nrle y - rlh yl with every product exact
    # (TwoProd) and the residual e = 1 - (1 + r) y kept as two words
    omy = b.sub(ONE, y)                                  # exact (Sterbenz)
    ph_ = b.mul(nr0, y)
    pe_ = b.fma(nr0, y, b.neg(ph_))
    e_h, se_ = two_sum(omy, ph_)
    e_l = b.add(se_, pe_)
    yh = b.mul(y, e_h)
    ye = b.fma(y, e_h, b.neg(yh))
    yel = b.mul(y, e_l)
    rh = b.mul(rlh, y)
    nre = b.fma(rlh, b.neg(y), rh)
    pb = b.mul(nrle, y)
    pbe = b.fma(nrle, y, b.neg(pb))
    qh = b.mul(rlh, yh)
    qe = b.fma(rlh, yh, b.neg(qh))
    nrho_l, e3 = _cascade(b, [(nre, False), (pb, False), (qh, True)])
    n3 = ([(e, False) for e in e3] + [(pbe, False), (qe, True),
          (b.mul(rlh, ye), True), (b.mul(rlh, yel), True)])
    hrh = b.mul(rh, b.const("HALF", cl_["HALF"]))
    corr_h = rh
    # cexact: corr_l exactly: hrh * rh = ph + pe (TwoProd), ph + nrho_l =
    # corr_l + se (TwoSum); pe and se are level 3 (held negated)
    ph = b.mul(hrh, rh)
    pe = b.fma(hrh, rh, b.neg(ph))
    corr_l, se = two_sum(ph, nrho_l)
    corr_ll = [(pe, True), (se, True)]
    # cross: rho^2 / 2 gains rh * rho_l, a level-3 product
    ce_ = b.mul(rh, nrho_l)
    corr_ll.append((ce_, False))
    # nrho_l's level-3 terms (held negated like nrho_l itself)
    corr_ll += [(v, not ng) for v, ng in n3]
    # rho3: + rho^3 / 3 (rh = rho to 2^-24), a contribution as it stands
    cube = b.mul(b.mul(rh, rh), b.mul(rh, b.const(
        "THIRD", _enc(fmt, Fraction(1, 3)))))
    corr_ll.append((cube, False))
    sm = b.icmplt(cl.ax, b.const("SMALL", cl_["SMALL"]))
    r = b.sel(x, r, sm)
    kf = b.sel(ZERO, kf, sm)
    t0_, t1_, t2_ = (b.sel(ZERO, w, sm) for w in (t0_, t1_, t2_))
    corr_h, corr_l = b.sel(ZERO, corr_h, sm), b.sel(ZERO, corr_l, sm)
    corr_ll = [(b.sel(ZERO, v, sm), ng) for v, ng in corr_ll]
    nr = b.neg(r)
    y0, y1, y2 = _pow_tw_poly(b, cl_, *plog, r, nr, "L", "log")
    at(b, "log-Z", "Z")
    P0 = b.mul(y0, r)
    nE0 = b.fma(y0, nr, P0)                           # = -e0
    P1 = b.mul(y1, r)
    nE1 = b.fma(y1, nr, P1)
    P2 = b.mul(y2, r)
    at(b, "log-sum", "recon")
    F0s, Ea = fast_two_sum(t0_, P0)                   # |L0| >= |P0| or L0 = 0
    lv1 = [(Ea, False), (t1_, False), (nE0, True), (P1, False)]
    lv2 = [(P2, False), (nE1, True), (t2_, False)]
    lv1.append((corr_h, False))
    lv2.append((corr_l, True))                        # held negated
    S1, errs = _cascade(b, lv1)
    S2 = _pow_tw_c_comp_sum(b, lv2 + [(e, False) for e in errs], corr_ll)
    F0, F1 = fast_two_sum(F0s, S1)
    F1, F2 = fast_two_sum(F1, S2)
    F0, F1 = fast_two_sum(F0, F1)
    I0, I1, I2 = (b.const(f"IL2_{i}", cl_[f"IL2_{i}"]) for i in range(3))
    NI0, NI1 = (b.const(f"NIL2_{i}", cl_[f"NIL2_{i}"]) for i in range(2))
    g0 = b.mul(F0, I0)
    ng0 = b.fma(F0, NI0, g0)
    g1 = b.mul(F0, I1)
    ng1 = b.fma(F0, NI1, g1)
    g2 = b.mul(F1, I0)
    ng2 = b.fma(F1, NI0, g2)
    q0, q1, q2 = b.mul(F0, I2), b.mul(F1, I1), b.mul(F2, I0)
    Sk0, Ek_ = fast_two_sum(kf, g0)                   # |k| >= |g0| or k = 0
    Sk1, errs = _cascade(b, [(Ek_, False), (ng0, True), (g1, False),
                             (g2, False)])
    sk2t = [(q2, False), (q1, False), (q0, False), (ng2, True),
            (ng1, True)] + [(e, False) for e in errs]
    Sk2 = _pow_tw_c_comp_sum(b, sk2t)
    L0, L1 = fast_two_sum(Sk0, Sk1)
    L1, L2 = fast_two_sum(L1, Sk2)
    L0, L1 = fast_two_sum(L0, L1)
    if _act(b, "l3_dropped"):
        L2 = ZERO
    b.probes.update(L0=L0, L1=L1, L2=L2, r=r, kf=kf)

    # ---- t = Y L in three words: Y in up to three words ------------------
    at(b, "product", "reduce")
    nL0, nL1 = b.neg(L0), b.neg(L1)
    Y0 = Yw[0]
    Q0 = b.mul(Y0, L0)
    pnE0 = b.fma(Y0, nL0, Q0)                         # -(the error of Q0)
    Q1 = b.mul(Y0, L1)
    pnE1 = b.fma(Y0, nL1, Q1)
    Q2 = b.mul(Y0, L2)
    th0 = Q0
    if len(Yw) == 1:
        u0, u1 = b.two_diff(Q1, pnE0)                 # e0 + Q1 = u0 + u1
        lv2_ = b.sub(b.add(Q2, u1), pnE1)             # Q2 + u1 + e1
        t0, tc1 = fast_two_sum(Q0, u0)                # |Q0| >= |u0|
        t1, t2 = two_sum(tc1, lv2_)
    else:
        Y1 = Yw[1]
        R10 = b.mul(Y1, L0)
        pnE10 = b.fma(Y1, nL0, R10)
        R11 = b.mul(Y1, L1)
        lv2t = [(R11, False), (Q2, False)]
        if len(Yw) > 2:
            lv2t.insert(0, (b.mul(Yw[2], L0), False))
        S1p, errsp = _cascade(b, [(Q1, False), (R10, False), (pnE0, True)])
        S2p = _plain_sum(b, lv2t + [(pnE1, True), (pnE10, True)]
                         + [(e, False) for e in errsp])
        t0, t1 = fast_two_sum(Q0, S1p)
        t1, t2 = fast_two_sum(t1, S2p)
        t0, t1 = fast_two_sum(t0, t1)
    b.probes.update(th0=th0, t0=t0, t1=t1, t2=t2)
    # the screens, on the rounded product (an overflowed product is +-inf)
    hi_t = fmt.emax + 2
    ovs = b.cmple(b.const("TOVF", _enc_exact(fmt, hi_t)), th0)
    uns = b.cmple(th0, b.const("TUNF", _enc_exact(fmt, fmt.emin - p - 2)))

    # ---- the bound's coefficient w: Bv = |V0| w --------------------------
    at(b, "test", "head2")
    wB = b.const("BREL", _pow2(fmt, -(p + G) + sh))
    if B1:
        wB = b.fma(b.fabs(t0), b.const("B1", _enc(fmt, B1 * 2 ** sh)), wB, RUP)
    if B2:
        # |Y k| is |k| times |n|, a constant
        ay = Fraction(abs(n))
        wB = b.fma(b.fabs(kf), b.const("YB2", _enc(fmt, ay * B2 * 2 ** sh,
                                                   RUP)), wB, RUP)

    # ---- 2^t: M1's fp32 exp2 with a three-word argument ------------------
    at(b, "exp-reduce", "reduce")
    MAGIC = b.const("MAGIC", ce["MAGIC"])
    tq = b.fma(t0, b.const("EIGHT", ce["EIGHT"]), MAGIC)
    nf = b.sub(tq, MAGIC)
    rp = b.fma(nf, b.const("NINV8", ce["NINV8"]), t0)  # t0 - n/8: exact
    a0, a1 = fast_two_sum(rp, t1)                     # rp = 0 or |rp| >= |t1|
    R1_, R2_ = two_sum(a1, t2)
    R0_ = a0
    LN0, LN1, LN2 = (b.const(f"LN2_{i}", ce[f"LN2_{i}"]) for i in range(3))
    NLN0, NLN1 = (b.const(f"NLN2_{i}", ce[f"NLN2_{i}"]) for i in range(2))
    c00 = b.mul(R0_, LN0)
    n00 = b.fma(R0_, NLN0, c00)
    c01 = b.mul(R0_, LN1)
    n01 = b.fma(R0_, NLN1, c01)
    c10 = b.mul(R1_, LN0)
    n10 = b.fma(R1_, NLN0, c10)
    d02, d11, d20 = b.mul(R0_, LN2), b.mul(R1_, LN1), b.mul(R2_, LN0)
    s0, E1 = fast_two_sum(c00, c01)                   # |c00| >= |c01|
    acc, errs = _cascade(b, [(E1, False), (c10, False), (n00, True)])
    s2 = _plain_sum(b, [(d20, False), (d11, False), (d02, False),
                        (n10, True), (n01, True)]
                    + [(e, False) for e in errs])
    r0, r1 = fast_two_sum(s0, acc)
    r1, r2 = fast_two_sum(r1, s2)
    r0, r1 = fast_two_sum(r0, r1)
    nr0 = b.neg(r0)
    b.probes.update(tq=tq, nf=nf, rp=rp, r0=r0, r1=r1, r2=r2)
    at(b, "exp-table", "lookup")
    T0, T1, T2 = _table(b, ce, tq, k_,
                        tuple(lambda j, i=i: f"T{j}_{i}" for i in range(3)))
    b.probes.update(T0=T0, T1=T1, T2=T2)
    at(b, "exp-scale", "scale")
    sc = _scale(b, "exp2", rnd, tq, ce, G, None, k_)
    y0, y1, y2 = _pow_tw_poly(b, ce, *pexp, r0, nr0, "E", "exp")
    at(b, "exp-Z", "Z")
    z0 = b.mul(y0, r0)
    nze0 = b.fma(y0, nr0, z0)                         # -e
    z1a = b.mul(y1, r0)
    nze1 = b.fma(y1, nr0, z1a)
    ep0, ep1 = fast_two_sum(ONE, z0)
    z1b = b.mul(ep0, r1)
    nze2 = b.fma(ep0, b.neg(r1), z1b)
    zz, e_a = two_sum(z1a, z1b)
    zz, e_b = two_sum(zz, b.neg(nze0))
    lvl2 = b.sub(b.sub(b.add(b.add(e_a, e_b), b.mul(y2, r0)), nze1), nze2)
    ep1 = b.add(ep1, b.sub(z1a, nze0))
    lvl2 = b.fma(ep1, r1, lvl2)
    lvl2 = b.fma(ep0, r2, lvl2)
    half_r1 = b.mul(b.mul(r1, b.const("HALF", ce["HALF"])), ep0)
    lvl2 = b.fma(half_r1, r1, lvl2)
    Z0, Z1 = fast_two_sum(z0, zz)
    Z1, Z2 = fast_two_sum(Z1, lvl2)
    at(b, "exp-recon", "recon")
    Pa = b.mul(T0, Z0)
    nPa = b.fma(T0, b.neg(Z0), Pa)
    Pb = b.mul(T0, Z1)
    nPb = b.fma(T0, b.neg(Z1), Pb)
    Qa = b.mul(T1, Z0)
    nQa = b.fma(T1, b.neg(Z0), Qa)
    S0, s1 = fast_two_sum(T0, Pa)
    mm, m1 = two_sum(s1, T1)
    mm, m2 = two_sum(mm, b.neg(nPa))
    mm, m3 = two_sum(mm, Pb)
    mm, m4 = two_sum(mm, Qa)
    l2_ = b.add(b.add(b.add(m1, m2), b.add(m3, m4)), T2)
    l2_ = b.sub(b.sub(l2_, nPb), nQa)
    l2_ = b.fma(T0, Z2, l2_)
    l2_ = b.fma(T1, Z1, l2_)
    l2_ = b.fma(T2, Z0, l2_)
    V0, V1 = fast_two_sum(S0, mm)
    V1, V2 = fast_two_sum(V1, l2_)
    V0, V1 = fast_two_sum(V0, V1)

    # ---- the exact power of two, in-lane: t_l = 0 and u_l = 0 ------------
    at(b, "exact", "final")
    jz = b.icmplt(b.iand(tq, ib(N - 1)), INT1)
    ex = b.sel(b.cmpeq(rp, ZERO), ZERO, jz)
    ex = b.sel(b.cmpeq(t1, ZERO), ZERO, ex)           # pown's t_l = 0
    ex = b.sel(b.cmpeq(r, ZERO), ZERO, ex)
    ex = b.sel(b.cmpeq(red.ul, ZERO), ZERO, ex)       # compound's u_l = 0
    b.probes.update(V0=V0, V1=V1, V2=V2, Vh=V0, ex=ex)

    # ---- the final rounding and the in-lane test -------------------------
    at(b, "test", "final")
    lo = _round_to_odd_add(b, V1, V2, INT1)
    R = b.add(V0, lo, rnd)
    aV0 = b.fabs(V0)
    ath = b.fabs(t0)
    Bv = b.mul(aV0, wB, RUP)
    lo_dn = _round_to_odd_add(b, V1, b.sub(V2, Bv, RDN), INT1)
    lo_up = _round_to_odd_add(b, V1, b.add(V2, Bv, RUP), INT1)
    R1 = b.add(V0, lo_dn, rnd)
    R2 = b.add(V0, lo_up, rnd)
    mk = b.ixor(R1, R2)
    if rnd in (RNE, RMM):
        g1 = b.add(V0, lo_dn, RUP)
        g2 = b.add(V0, lo_up, RDN)
        mk = b.sel(ONE, mk, b.cmple(g1, g2))
    b.probes.update(R=R, R1=R1, R2=R2, Bv=Bv)

    # ---- the fixed grid: a result that may be subnormal ------------------
    at(b, "fixed-grid", "fixed-grid")
    Cu = sc.Cu
    Zg = b.add(Cu, V0)
    Wg = b.sub(Zg, Cu)
    zr = b.sub(V0, Wg)
    ro = _round_to_odd_add(b, zr, lo, INT1)
    Ws = b.sub(b.add(Zg, ro, rnd), Cu)
    if sc.hu is not None:
        c1 = b.cmpeq(b.fabs(zr), sc.hu)
        c1 = b.sel(ONE, c1, b.cmpeq(zr, ZERO))
    else:
        c1 = b.cmpeq(zr, ZERO)
    smallo = b.cmple(b.fabs(lo), Bv)
    msub = b.sel(smallo, ZERO, c1)
    Wsel = b.sel(Ws, R, sc.sub_p)
    mk = b.sel(ONE, mk, b.sel(msub, ZERO, sc.sub_p))
    tn = b.sel(ONE, b.cmplt(b.fabs(R), ONE), sc.klt)
    tinyu = b.sel(tn, ZERO, sc.sub_p)

    # ---- the scaling, the flag word, the mark ----------------------------
    at(b, "final", "final")
    Y1 = b.mul(Wsel, sc.S1)
    FIN = b.mul(Y1, sc.S2, rnd)
    ovf = b.cmpeq(b.mul(b.fabs(Y1), sc.S2, RUP), INF)
    fl = b.sel(OVFINX, b.sel(INXUNF, INX, tinyu), ovf)
    tinyt = b.icmplt(ath, b.const("TINYT", _pow2(fmt, -(p + 3))))
    mk = b.sel(ZERO, mk, tinyt)
    mk = b.sel(ZERO, mk, ex)
    if not _act(b, "mark_silenced"):
        fl = b.ior(fl, b.sel(MARKW, ZERO, mk))
    OFF = m["OFF"]
    lowk = b.icmplt(sc.Ek, ib(fmt.emin - p + 1 + fmt.bias + OFF, "K_SUBMIN"))
    exrep = b.sel(b.sel(ZERO, b.sel(ZERO, ONE, lowk), ovf), ZERO, ex)
    fl = b.sel(ZERO, fl, exrep)
    bits = FIN

    # ---- the rule beside 1: 1 + x > 1 iff x > 0 --------------------------
    at(b, "beside-1", "final")
    up = cl.neg if n < 0 else b.sel(ZERO, ONE, cl.neg)
    one_m = 1 << (p - 1)

    def nbr(sign, away):
        return b.const(f"NB{sign}{int(away)}", sf.round_pack(
            fmt, sign, 8 * one_m + (1 if away else -1), -(p - 1) - 3,
            rnd)[0])
    nb = b.sel(nbr(0, True), nbr(0, False), up)
    side = b.sel(ZERO, tinyt, ex)
    bits = b.sel(nb, bits, side)
    fl = b.sel(INX, fl, side)
    b.probes.update(FIN=FIN, mk=mk, tinyt=tinyt)

    # ---- the screens -----------------------------------------------------
    at(b, "special", "special")
    ovfb = b.const("OVFB_P", sf.round_pack(fmt, 0, 3, fmt.emax, rnd)[0])
    unfb = b.const("UNFB_P", sf.round_pack(fmt, 0, 1, fmt.emin - mw - 2,
                                           rnd)[0])
    bits = b.sel(ovfb, bits, ovs)
    fl = b.sel(OVFINX, fl, ovs)
    bits = b.sel(unfb, bits, uns)
    fl = b.sel(INXUNF, fl, uns)
    return types.SimpleNamespace(bits=bits, fl=fl)


def _pow_tw_c_rows(b, k_, cl, n, bits, fl):
    """compound's rows over the core's answer (pw32c.py :541 to :559, the
    double word's _build_compound's): x = +-inf (n_row_loud leaves the flag
    inexact), x = +-0 (1), x = -1 (+0 for n > 0, +inf and divideByZero for
    n < 0), x below -1 (invalid), a NaN. Lowest priority first."""
    ZERO, ONE, INF, QNAN = k_["ZERO"], k_["ONE"], k_["INF"], k_["QNAN"]
    INVALID, INX = k_["INVALID"], k_["INX"]
    DIVZ = k_["ib"](sf.FLAG_DIVZERO, "FL_DIVZERO")
    loud = INX if _act(b, "n_row_loud") else ZERO
    NEGONE = b.const("NEGONE", sf.one_bits(FP32, 1))
    bits = b.sel(INF if n > 0 else ZERO, bits, cl.isinf)
    fl = b.sel(loud, fl, cl.isinf)
    bits = b.sel(ONE, bits, cl.iszero)
    fl = b.sel(ZERO, fl, cl.iszero)
    m1 = b.cmpeq(cl.x, NEGONE)
    bits = b.sel(ZERO if n > 0 else INF, bits, m1)
    fl = b.sel(DIVZ if n < 0 else ZERO, fl, m1)
    below = b.cmplt(cl.x, NEGONE)
    bits = b.sel(QNAN, bits, below)
    fl = b.sel(INVALID, fl, below)
    bits = b.sel(QNAN, bits, cl.isnan)
    fl = b.sel(b.sel(INVALID, ZERO, cl.issnan), fl, cl.isnan)
    return bits, fl


def _build_compound_tw(b: Build, x):
    """compound(x, n) at fp32, n = b.meta["n"] (not 0 or 1: those are
    _build_pow_small): classify x, n's words from meta["yw"] as bank words
    (roles N0..N2), _pow_tw_c_core, then the rows. Returns (result, flag
    word)."""
    n = b.meta["n"]
    k_ = _pow_words(b)
    _pow_tw_at(b, "classify", "classify")
    cl = _classify_common(b, k_)
    _pow_tw_at(b, "front", "front")
    Yw = [b.const(f"N{i}", w) for i, w in enumerate(b.meta["yw"])]
    core = _pow_tw_c_core(b, k_, cl, Yw, n=n)
    b.phase = "special"
    bits, fl = _pow_tw_c_rows(b, k_, cl, n, core.bits, core.fl)
    b.label_of = b.label_of[:len(b.body)]
    return bits, fl


_POW_TW_C_BUILDERS = {"compound": _build_compound_tw}


def _check_pow_tw_c_plant_fired(b: Build):
    """A plant of _POW_TW_C_PLANTS or the two shared keys whose fault the
    build never reached is refused by name (as _check_pow_tw_n_plant_fired
    does)."""
    plant = b.meta.get("plant")
    if (plant in _POW_TW_C_PLANTS or plant in _POW_TW_C_SHARED_PLANTS) \
            and plant not in b._fired:
        raise ValueError(f"plant {plant!r} does not apply to {b.meta['fn']} "
                         f"at fp32: the fault is not reached")


def _build_pow_tw_c_family(name, fmt, rnd, guard, shift, plant, n):
    """compound at fp32 at the integer operand n, built as the triple word
    (the section's comment): a Build (a _PowTwBuild) with inputs ("a",) = x,
    its meta set (the core's, and n, yw: the encodings of n's words, ywords:
    their count), the front end called and the Build finished. n = 0 and n = 1
    are the small fragments (_build_pow_small, no core, no plant). Refused by
    name: a missing n, an n outside int64 (pow_n's), a plant outside
    _POW_TW_C_PLANTS and the two shared keys, and one the build cannot reach
    (n_low_dropped where n has one word, n_word3_dropped where n has under
    three). The Build keeps the probes of _pow_tw_n_core's (L0..L2, r, kf,
    th0, t0..t2, tq, nf, rp, r0..r2, T0..T2, V0..V2, Vh, ex, R, R1, R2, Bv, FIN,
    mk, tinyt and the scale's)."""
    if n is None:
        raise ValueError(f"{name} needs its integer operand n: a constant of "
                         f"the fragment (n=...)")
    n = pow_n(name, n)
    if rnd not in sf.RND_NAMES:
        raise ValueError(f"rounding attribute {rnd!r} is not one of the five")
    if plant is not None and plant not in _POW_TW_C_PLANTS \
            and plant not in _POW_TW_C_SHARED_PLANTS:
        if plant in _POW_TW_PLANTS or plant in _POW_TW_N_PLANTS:
            raise ValueError(f"plant {plant!r} does not apply to {name} at "
                             f"fp32: the fault is not reached")
        raise ValueError(f"unknown plant {plant!r} at fp32: "
                         f"{', '.join(list(_POW_TW_C_PLANTS) + list(_POW_TW_C_SHARED_PLANTS))}")
    if n in (0, 1):
        if plant is not None:
            raise ValueError(f"plant {plant!r} does not apply to {name} at "
                             f"fp32, n = {n}: the small fragment has no core")
        return _build_pow_small(name, fmt, rnd, n)
    P = _plan_pow_tw(guard)
    ws = _pow_tw_y_words(name, n)
    if plant == "n_word_ulp":
        ws[0] += 1
    if plant == "n_low_dropped":
        if len(ws) < 2:
            raise ValueError(f"plant 'n_low_dropped' does not apply to "
                             f"{name} at fp32, n = {n}: n has one word")
        ws = ws[:1]
    if plant == "n_word3_dropped":
        if len(ws) < 3:
            raise ValueError(f"plant 'n_word3_dropped' does not apply to "
                             f"{name} at fp32, n = {n}: n has {len(ws)} "
                             f"words")
        ws = ws[:2]
    truncated = plant in ("n_word_ulp", "n_low_dropped", "n_word3_dropped")
    proofs = _pow_tw_n_proofs(name, n, P.G, P.GL, P.KL, P.KE, ws, truncated)
    b = _PowTwBuild(fmt, rnd, f"{name}-fp32-{sf.RND_NAMES[rnd]}-tw-n{n}")
    b.inputs = ("a",)
    b.meta.update(fn=name, G=P.G, GL=P.GL, GE=P.GE, KL=P.KL, KE=P.KE, B1=P.B1,
                  B2=P.B2, shift=shift, plant=plant, family="triple word",
                  N=N, n=n, proofs=proofs, yw=tuple(ws), ywords=len(ws))
    if truncated:
        b._fired.add(plant)       # the fault is in the words, set above
    bits, fl = _POW_TW_C_BUILDERS[name](b, ("in", "a"))
    b.finish(bits, fl)
    _check_pow_tw_c_plant_fired(b)
    return b


# ---- the constants of fp32's compound, checked (parcel M3F3) ------------------
#
# check_pow_tw_c_constants asks the BUILT fragment's words, by role, of the same
# independent enclosures as check_pow_tw_n_constants (the logarithm's and the
# exponential's tables, polynomials, reduction words, the screens, the
# neighbours of 1 and the responses), adapted to log1p: the fragment has no
# P2P, MINN, K_OFFSET_SUB, SIGN, negative neighbours or negative screens (no
# sign word), and it has, derived in their own form here,
#
#   N0..N2          n in words, each the nearest to what the ones before leave;
#                   the sum is n EXACTLY and none is zero (as pown's)
#   YB2             |n| B2, rounded UPWARD
#   SMALL           15/256, the log1p's gate
#   K_BIAS_MAGIC    the low word's 2^-k: the bias plus MAGIC's encoding
#   K_CLAMP         the clamp of that power: MAGIC's encoding + p + GL + 2
#   THIRD           the format's nearest 1/3 (rho^3 / 3's constant)
#   NEGONE, FL_INVALID, FL_DIVZERO, MANTISSA_WIDTH   the rows' words
# It does not run check_pow_tw_scale's lanes (they take a pair lane):
# _check_pow_tw_c_scale runs lanes x = 2^E - 1 (1 + x = 2^E exactly) instead.

_POW_TW_C_CHECK_NS = _POW_TW_N_CHECK_NS


def _check_pow_tw_c_scale(b: Build, findings):
    """The scale offsets and the fixed grid's words where they act, on lanes
    x = 2^E - 1 (1 + x = 2^E exactly, E from -24 to 24, x = 0 at E = 0) through
    the n-keyed build: t = n E at the E whose |8 t| is below 2^(p-2), each run
    through the unpruned body, nf = 8 t, Ek, S1 and S2 against the exact k = t.
    -> lanes run (few where n is large: none past |n| = 2^19)."""
    fmt, p, mw = b.fmt, b.fmt.prec, b.fmt.man_w
    ew, _mw = _TRIG_FIELDS[fmt.name]
    emin, emax = 2 - 2 ** (ew - 1), 2 ** (ew - 1) - 1
    bias, OFF = emax, b.meta["OFF"]
    fn, n = b.meta["fn"], b.meta["n"]
    tag = f"{fn} {fmt.name} {sf.RND_NAMES[b.rnd]} n = {n}"
    ran = 0
    for E in range(-24, 25):
        t = Fraction(n * E)
        if abs(8 * t) >= 2 ** (p - 2) or not emin - p - 2 <= t <= emax + 1:
            continue
        k = int(t)
        x = _enc_exact(fmt, Fraction(2) ** E - 1)
        _res, _fl, pr = b.run((x,), ("nf", "t0", "t1", "t2", "Ek", "S1", "S2",
                                     "rp"))
        if _dec(fmt, pr["nf"]) != 8 * k or _dec(fmt, pr["rp"]) != 0 \
                or _dec(fmt, pr["t0"]) != t or _dec(fmt, pr["t1"]) != 0 \
                or _dec(fmt, pr["t2"]) != 0:
            findings.append(f"{tag}: x = 2^{E} - 1: t is {_dec(fmt, pr['t0'])}"
                            f" + {_dec(fmt, pr['t1'])} + "
                            f"{_dec(fmt, pr['t2'])}, nf {_dec(fmt, pr['nf'])},"
                            f" want t = {t}")
            continue
        ran += 1
        if pr["Ek"] != k + bias + OFF:
            findings.append(f"{tag}: x = 2^{E} - 1 (k = {k}): Ek = "
                            f"{pr['Ek']}, want {k + bias + OFF}")
        for nm, kk in (("S1", k // 2), ("S2", k - k // 2)):
            u = sf.unpack(fmt, pr[nm])
            if (u.kind != sf.NORM or u.sign or u.m != 1 << mw
                    or u.e + mw != kk):
                findings.append(f"{tag}: x = 2^{E} - 1 (k = {k}): {nm} = "
                                f"{pr[nm]:#x} is not 2^{kk}")
    return ran


def _check_pow_tw_c_build(b: Build, findings, scale=True):
    """Every derived constant of one built fp32 compound fragment against its
    independent derivation, by role (the section's comment above).
    -> (constants checked, lanes run)."""
    fmt, p, W = b.fmt, b.fmt.prec, b.fmt.width
    fn, G, n = b.meta["fn"], b.meta["G"], b.meta["n"]
    ew, mw = _TRIG_FIELDS[fmt.name]
    emax, emin = 2 ** (ew - 1) - 1, 2 - 2 ** (ew - 1)
    bias = emax
    tag, verify, point, seen, count = _verifier(b, findings)
    tag = f"{tag} n = {n}"

    def bits_are(role, want):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            return
        count[0] += 1
        got = b.words[b.roles[role][1]]
        if got != want:
            findings.append(f"{tag} {role}: {got:#x} is not {want:#x}")

    def words_of(prefix_roles, lo, hi):
        for role in prefix_roles:
            w = verify(role, "rn", lo, hi)
            lo, hi = lo - w, hi - w
        return lo, hi
    m = b.meta
    GL, KL, KE, B1, B2, proofs = _check_pow_tw_plan(fmt, G)
    if m["GL"] != GL or m["GE"] != G:
        findings.append(f"{tag}: (GL, GE) = {(m['GL'], m['GE'])} is not the "
                        f"re-derived {(GL, G)}")
    if (m["KL"], m["KE"]) != (KL, KE):
        findings.append(f"{tag}: the plan {(m['KL'], m['KE'])} is not the "
                        f"re-derived {(KL, KE)}")
    if (m["B1"], m["B2"]) != (B1, B2):
        findings.append(f"{tag}: (B1, B2) = {(m['B1'], m['B2'])} is not the "
                        f"re-derived {(B1, B2)}")
    held = list(m["proofs"])
    extra = ["n-int64", "n-not-0-1", "words-at-most-3",
             "product-floor-3-words", "n-words-exact"]
    if m["plant"] in ("n_word_ulp", "n_low_dropped", "n_word3_dropped"):
        extra = extra[:4]               # the plant leaves the last one out
    if held != proofs + extra:
        findings.append(f"{tag}: the static proofs that held are {held}, "
                        f"not {proofs + extra}")
    shift = m["shift"]
    # ---- n's words, in their own form (an exact integer may sit on a tie of
    # the grid: 2^24 + 1 between 2^24 and 2^24 + 2: the even significand) ----
    roles = [f"N{i}" for i in range(3)]
    held_roles = [r for r in roles if r in b.roles]
    if held_roles != roles[:len(held_roles)] or not held_roles:
        findings.append(f"{tag}: the word roles held are {held_roles}")
    left = Fraction(n)
    for role in held_roles:
        seen.add(role)
        count[0] += 1
        bits = b.words[b.roles[role][1]]
        w = _dec(fmt, bits)
        up = _dec(fmt, sf.next_up(fmt, bits)[0])
        dn = _dec(fmt, sf.next_down(fmt, bits)[0])
        tie = left in ((w + up) / 2, (w + dn) / 2)
        if not ((w + dn) / 2 <= left <= (w + up) / 2) or (tie and bits & 1):
            findings.append(f"{tag} {role}: {bits:#x} = {_show(w)} is not the "
                            f"nearest (even on a tie) to {left}")
        left -= w
    if left != 0:
        findings.append(f"{tag}: n less its {len(held_roles)} words is "
                        f"{left}, not 0")
    for r in held_roles:
        if b.words[b.roles[r][1]] & ((1 << (W - 1)) - 1) == 0:
            findings.append(f"{tag} {r}: a zero word is held")
    ay = Fraction(abs(n))
    verify("YB2", "ru", ay * B2 * 2 ** shift, ay * B2 * 2 ** shift)
    # ---- the logarithm's words (GL), log1p's ----
    magic_bits = ((bias + p - 1) << mw) | (1 << (mw - 1))
    magic = Fraction(3, 2) * 2 ** (p - 1)
    point("MAGIC", magic)
    point("SIXTEEN", 16)
    point("SIXTEENTH", Fraction(1, 16))
    point("NMAGIC16", -magic / 16)
    point("HALF", Fraction(1, 2))
    point("NEGONE", -1)
    point("SMALL", Fraction(15, 256))
    bits_are("K_BIAS_MAGIC", bias + magic_bits)
    bits_are("K_CLAMP", magic_bits + p + GL + 2)
    verify("THIRD", "rn", Fraction(1, 3), Fraction(1, 3))
    for j in range(N):
        lo, hi = _check_log16(16 if j == 0 else 8 + j)
        words_of([f"L{j}_{i}" for i in range(3)], lo, hi)
    K3, K2, D = KL
    for i in range(K3 + K2, D + 1):
        c = Fraction((-1) ** i, i + 1)
        verify(f"LY{i}", "rn", c, c)
    for i in range(K3, K3 + K2):
        c = Fraction((-1) ** i, i + 1)
        words_of([f"LA{i}_{k}" for k in range(2)], c, c)
    for i in range(K3):
        c = Fraction((-1) ** i, i + 1)
        words_of([f"LB{i}_{k}" for k in range(3)], c, c)
    lo, hi = _check_inv_ln2()
    w0 = verify("IL2_0", "rn", lo, hi)
    w1 = verify("IL2_1", "rn", lo - w0, hi - w0)
    verify("IL2_2", "rn", lo - w0 - w1, hi - w0 - w1)
    point("NIL2_0", w0, negated=True)
    point("NIL2_1", w1, negated=True)
    # ---- the exponential's (G) ----
    point("EIGHT", 8)
    point("NINV8", Fraction(-1, 8))
    l2lo, l2hi = _check_ln2()
    w0 = verify("LN2_0", "rn", l2lo, l2hi)
    w1 = verify("LN2_1", "rn", l2lo - w0, l2hi - w0)
    verify("LN2_2", "rn", l2lo - w0 - w1, l2hi - w0 - w1)
    point("NLN2_0", w0, negated=True)
    point("NLN2_1", w1, negated=True)
    for j in range(N):
        lo, hi = _check_two_to_eighth(j)
        words_of([f"T{j}_{i}" for i in range(3)], lo, hi)
    K3, K2, D = KE
    for i in range(K3 + K2, D + 1):
        verify(f"EY{i}", "rn", Fraction(1, math.factorial(i + 1)),
               Fraction(1, math.factorial(i + 1)))
    for i in range(K3, K3 + K2):
        c = Fraction(1, math.factorial(i + 1))
        words_of([f"EA{i}_{k}" for k in range(2)], c, c)
    for i in range(K3):
        c = Fraction(1, math.factorial(i + 1))
        words_of([f"EB{i}_{k}" for k in range(3)], c, c)
    point("C0", Fraction(1, 16))
    # ---- the bound, the screens, the gate, the neighbours, the responses ----
    point("BREL", Fraction(2) ** (-(p + G) + shift))
    verify("B1", "rn", B1 * 2 ** shift, B1 * 2 ** shift)
    point("TOVF", emax + 2)
    point("TUNF", emin - p - 2)
    point("TINYT", Fraction(1, 2 ** (p + 3)))
    for away in (0, 1):
        point(f"NB0{away}", _check_pow_neighbour(b.rnd, 0, away, p))
    ovf, unf = _check_pow_responses(fmt, b.rnd, 0)
    bits_are("OVFB_P", ovf)
    bits_are("UNFB_P", unf)
    # ---- the words every routine has, from the IEEE fields ----
    full = (1 << W) - 1
    point("ZERO", 0)
    point("ONE", 1)
    bits_are("INT1", 1)
    bits_are("ABSM", full ^ (1 << (W - 1)))
    bits_are("INF", ((1 << ew) - 1) << mw)
    bits_are("QNAN", (((1 << ew) - 1) << mw) | (1 << (mw - 1)))
    bits_are("QBIT", 1 << (mw - 1))
    bits_are("SIGN_SHIFT", W - 1)
    bits_are("MANTISSA_WIDTH", mw)
    bits_are("MANTISSA_MASK", (1 << mw) - 1)
    if "SIGN" in b.roles:
        seen.add("SIGN")
        findings.append(f"{tag}: SIGN is held, compound has no sign word")
    for role, v in _POW_FLAG_WORDS.items():
        if role in b.roles or role == "FL_DIVZERO":
            bits_are(role, v)
    for v in _POW_SMALL_INTS:
        if f"I{v}" in b.roles:
            bits_are(f"I{v}", v)
    bits_are("K_OFFSET", magic_bits - bias)
    bits_are("C_WRAP", magic_bits + 9)
    OFF = p + 8
    if (bias + OFF) % 2:
        OFF += 1
    if m.get("OFF") != OFF:
        findings.append(f"{tag}: OFF = {m.get('OFF')} is not the re-derived "
                        f"{OFF}")
    bits_are("KOFFSET", magic_bits - 8 * (bias + OFF))
    bits_are("KBIAS1", bias - (bias + OFF) // 2)
    bits_are("K_EMIN_P1", emin + bias + OFF + 1)
    bits_are("K_EMIN", emin + bias + OFF)
    kd = emin + 2 * bias + OFF
    bits_are("K_KD", kd)
    if b.rnd in (RNE, RMM):
        bits_are("K_KD_P", kd - p)
    elif "K_KD_P" in b.roles:
        seen.add("K_KD_P")
        findings.append(f"{tag}: K_KD_P is held, the half grid is the nearest "
                        f"attributes'")
    bits_are("K_SUBMIN", emin - p + 1 + bias + OFF)
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    used = {s[1] for i in b.live_indices() for s in b.body[i][2]
            if s[0] == "w"}
    nameless = sorted(k for k in used - {ref[1] for ref in b.roles.values()})
    if nameless:
        findings.append(f"{tag}: words the fragment holds with no role: "
                        f"{[(k, hex(b.words[k])) for k in nameless]}")
    lanes = _check_pow_tw_c_scale(b, findings) if scale else 0
    return count[0], lanes


def check_pow_tw_c_constants(builder=None, attrs=sf.RND_MODES, names=None,
                             ns=None):
    """(lines, findings): re-derive every derived constant of fp32's compound
    (_POW_TW_C_BUILDERS) at each of `attrs` and at each n of `ns` (default
    _POW_TW_C_CHECK_NS: one to three words of n, the three-word n included),
    by role (the section's comment). `builder(name, fmt, rnd, n)` is build
    with n=, or a faulted one for a test. `lines` say what was checked, one a
    function; `findings` are the differences, named by fragment and word,
    empty when none."""
    builder = builder or (lambda name, fmt, rnd, n: build(name, fmt, rnd, n=n))
    names = tuple(_POW_TW_C_BUILDERS) if names is None else tuple(names)
    ns = _POW_TW_C_CHECK_NS if ns is None else tuple(ns)
    lines, findings = [], []
    for name in names:
        n_const = n_lanes = n_frag = 0
        for n in ns:
            for rnd in attrs:
                b = builder(name, FP32, rnd, n)
                c, ln = _check_pow_tw_c_build(b, findings, rnd == attrs[0])
                n_const += c
                n_lanes += ln
                n_frag += 1
        m = b.meta
        lines.append(
            f"{name} fp32 (triple word, compound): G = {m['G']}, GL = "
            f"{m['GL']}, plan (K3, K2, D) = {m['KL']} (logarithm) and "
            f"{m['KE']} (exponential): {n_const} derived constants in "
            f"{n_frag} fragments (n = {', '.join(str(k) for k in ns)}, "
            f"under {len(attrs)} attributes), the words of n (their sum "
            f"exactly n, none zero), YB2 rounded upward, SMALL, K_BIAS_MAGIC, "
            f"K_CLAMP and THIRD in their own form, the plan and the names of "
            f"the seventeen static proofs re-derived; {n_lanes} lanes "
            f"x = 2^E - 1 of the scale words")
    return lines, findings


# ---- what is proved of every fragment ---------------------------------------
#
# C4's routines.invariants() held a division's and a root's fragments; the
# study (section 6, question 12) found four ways it fails these, and Logan's
# answer widens them. From parcel E1 this module held ITS fragments to the
# widened form, here, while routines.py kept C4's for division and root. M1's
# build, item 4, moved the widened form into routines.py: one statement for
# the routines, per routine (routines.CONTRACT, routines.LIVE_CAP), the
# math library's this module's form and division's and root's C4's, not
# loosened - and cftc's internal check holds every routine of an image to it.
# M2's build, item 5, added sin, cos and tan to those tables, eleven routines
# in all, the three under the same contract and caps of their own. What
# follows are VIEWS of it, under the names this module's tests and callers
# have always read: FLAG_WORDS, LIVE_CAP (by format), flag_words() and
# invariants(); TRIG_LIVE_CAP, above, is the three's rows.

# The values a flag word can take: C4's six, and inexact, overflow with
# inexact and underflow with inexact each with the mark. Never bits [6:5].
FLAG_WORDS = routines.MARKED_FLAG_WORDS

# The most values a fragment may keep live at once, by format: the most any
# of the six routines keeps under any of the five attributes, in the order
# the scheduler gives (MEASURED, parcels MB1 and MB2; SHAPE in
# test_mathlib.py pins each routine's exact count). In the design's own order
# the exp family at the double word keeps 22 to 25 live and at fp32's triple
# word 33 to 36 - past seq.py's 32 registers, so that routines.program refused
# fp32's exp ("no register for the harness"); the log family keeps 14 to 18
# at the double word and 21 to 24 at fp32, which fit. Scheduled they keep
#
#           fp32      fp64, fp128, fp256
#   exp      19            11
#   exp2     20            13
#   expm1    21            13
#   log      19            13
#   log2     17            13
#   log1p    20            12
#
# and the cap is the largest of each column, because that is what the design
# measures, so a growth is a change to look at. The log family needed no more
# than the exp family's: its maxima, 19, 17 and 20 at fp32 and 13, 13 and 12
# at the double word, are under the cap, so the cap is by format as MB1 set
# it, not by function and format. It leaves NREG - cap of
# seq.py's 32 registers for the program's own values across a call - 11 at
# fp32, 19 at the double word's formats - which the compiler's allocator
# spills when it must (C4's allocator does so around any routine). The caps
# are not a minimum: the scheduler is two cheap heuristics, and the triple
# word's state (the three words of y and of the running sums, with the
# table's, the reduction's and the sum's terms) is itself most of fp32's 17
# to 21. Since M1's build, item 4, the caps are stated in routines.LIVE_CAP,
# by routine and format, each of the six at these values; this is its view
# by format, the largest of the six's at each - the six's rows only (NAMES),
# so that the three's larger caps, TRIG_LIVE_CAP's, do not move it: it is
# {fp32: 21, fp64: 13, fp128: 13, fp256: 13}, as it was.
LIVE_CAP = {fmt.name: max(routines.LIVE_CAP[name][fmt.name] for name in NAMES)
            for fmt in FORMATS}
_BY_FORMAT = object()            # invariants()'s default cap: LIVE_CAP's

# The walk of the flag word's values, with its IOR rule: routines.py's, the
# one walk for every routine since M1's build, item 4 (C4's walk had no IOR
# rule, so it could not see through the instruction that ORs the mark in).
flag_words = routines.flag_words


def invariants(f, live_cap=_BY_FORMAT):
    """[str]: what does not hold of the fragment, empty when all does - the
    six's statement, routines.invariants() under routines.MATH_CONTRACT,
    each clause by name:

      * well formed: values read only after they are defined, the words
        named exist and are encodings at the format, each opcode takes its
        operands, the result and the flag word are values;
      * the flag word's values, by flag_words(), within FLAG_WORDS: never
        bits [6:5], the mark only with inexact (an IOR rule in the walk);
      * at most `live_cap` values live at once (by default the function's
        TRIG_LIVE_CAP at its format for sin, cos and tan, INV_LIVE_CAP's for
        atan, asin, acos and atan2, else LIVE_CAP's;
        None for no cap);
      * every instruction reading a word or an internal value, so none can
        be a language node's (cftc/inline.py's argument);
      * nothing left to simplify (routines.simplify), once specialised;
      * the attributes the routine's own: RNE, RTZ, RDN, RUP and the
        PROGRAM's (f.rnd), and none where an opcode does not round.

    It holds the fragment to the math library's statement whatever routine
    it names, so that a study's fragment is held to it too (docs/studies/m2/
    costs.py's sin, cos and tan, before M2's build); for one of the nine
    that is exactly routines.invariants(f), its routine's own, since
    routines.CONTRACT names MATH_CONTRACT for each and their caps are
    routines.LIVE_CAP's at every format: LIVE_CAP's for the six, the three's
    TRIG_LIVE_CAP rows for sin, cos and tan. C4's invariants, division's and
    root's still, admit RNE and RTZ only, cap the live count at 16 and allow
    no mark, which is how the study measured them failing these."""
    if live_cap is _BY_FORMAT:
        if f.op in POW_LIVE_CAP:
            # a pow-family fragment is held to its own row: no fallback to the
            # six's cap (parcel M3G1), and a format it has no row for is
            # refused, not capped by another's
            if f.fmt.name not in POW_LIVE_CAP[f.op]:
                raise ValueError(f"{f.op} has no live cap at {f.fmt.name}: "
                                 f"POW_LIVE_CAP holds "
                                 f"{', '.join(POW_LIVE_CAP[f.op])}")
            live_cap = POW_LIVE_CAP[f.op][f.fmt.name]
        elif f.op in INV_LIVE_CAP:
            # an inverse fragment is held to its own row: no fallback to the
            # six's cap (parcel M4G1)
            live_cap = INV_LIVE_CAP[f.op][f.fmt.name]
        else:
            live_cap = TRIG_LIVE_CAP.get(f.op, {}).get(
                f.fmt.name, LIVE_CAP.get(f.fmt.name))
    return routines.invariants(f, live_cap=live_cap,
                               contract=routines.MATH_CONTRACT)


# ---- the interface ----------------------------------------------------------

_CACHE = {}


def fragment(name, fmt: FpFormat, rnd: int, n=None):
    """The specialised routines.Fragment of `name` at `fmt` under the
    program's attribute `rnd`, held to invariants(): as routines.fragment()
    returns a division's. `name` is one of NAMES, or one of TRIG_NAMES (held to
    its own cap, TRIG_LIVE_CAP: fp32's is the triple word's, parcel M2F2), or
    one of INV_NAMES (INV_LIVE_CAP's cap; those not built yet are refused by
    name); any other is refused by name. The fragment is built once and shared.

    One of POW_NAMES is held to its own row, POW_LIVE_CAP's (pow and powr,
    parcel M3G1, and pown, rootn and compound, parcel M3G2, at fp64, fp128 and
    fp256; at fp32, the triple word: pow and powr, parcel M3F1, pown and
    rootn, parcel M3F2, and compound, parcel M3F3). `n` is the integer
    operand of pown, rootn and compound, required for them (parcel M3G2's
    key); given to any other name it is a ValueError by name, and it is part
    of the cache's key."""
    if name not in NAMES and name not in TRIG_NAMES             and name not in INV_NAMES and name not in POW_NAMES:
        raise ValueError(f"{name!r} is not a math-library routine built "
                         f"so far: "
                         f"{', '.join(NAMES + TRIG_NAMES + tuple(_INV_BUILDERS) + tuple(_POW_BUILDERS) + tuple(_POW_N_BUILDERS))}")
    if name in POW_INT_NAMES and n is not None:
        # checked before the cache (the lead, wave 2's merge): the cache is a
        # dict, which takes True and 1.0 for 1, so a bool or float n found
        # the n = 1 fragment and was never refused
        n = pow_n(name, n)
    key = (name, fmt, rnd, n)
    if key not in _CACHE:
        f = build(name, fmt, rnd, n=n).fragment()
        bad = invariants(f)
        if bad:
            raise AssertionError(f"{name} at {fmt.name}, rnd {rnd}: "
                                 f"{'; '.join(bad)}")
        _CACHE[key] = f
    return _CACHE[key]


def evaluate(f, x):
    """(result bits, flag word) of the fragment `f` on one lane whose
    argument is the encoding `x` (for a fragment of two or more inputs, a
    tuple of encodings in f.inputs' order): f's body run instruction by
    instruction through softfloat.compute, as seq.py's ALU computes (the
    operand fields the opcode reads, the instruction's own attribute). The flag
    word is the value the compiled routine RAISEs: bits [4:0] the operation's
    IEEE flags, bit 7 the mark."""
    for v in (x if isinstance(x, tuple) else (x,)):
        if not 0 <= v < 1 << f.fmt.width:
            raise ValueError(f"{v:#x} is not an encoding at {f.fmt.name}")
    vals = _values(f.fmt, f.body, f.words, x, None, f.inputs)
    get = _getter(vals, f.words, x, f.inputs)
    return get(f.result), get(f.flags)


# ---- the check of the constants ---------------------------------------------
#
# A constant here has been derived by the generator from mpmath at 3,000 bits
# and rounded once. This section derives each again, in integer arithmetic
# that shares nothing with the generator or with mpmath, and compares - not
# by regenerating and comparing the generator with itself, which a defect in
# the generator would survive, but by asking, of the bits the BUILT fragment
# holds, whether they are what the rounding rule gives for every value of an
# interval that encloses the true number:
#
#   ln 2          2 atanh(1/3) = 2 sum 1/((2k+1) 3^(2k+1)), floors of 2^3200
#                 over each term, the loss counted: width 2^-3190
#   2^(j/8)       the integer 8th root of 2^j 2^(8 1700), floor: width 2^-1700,
#                 exact (a degenerate interval) at j = 0
#   1/(i+1)!      exact
#
# and the rules - nearest, up, down, truncated to n bits - are asked of the
# fragment's words through softfloat's neighbours (next_up, next_down) and
# exact fractions, not through the generator's _enc. An enclosure that
# straddles a rounding boundary is REFUSED as undecidable, never passed.
#
# The words that are not rounded reals - the scale offsets, the fixed grid's
# C and u/2 - are checked where they act: lanes at the ends and the middle of
# the range, through the fragment's own instructions, against 2^k exactly.

def _iroot(n, k):
    """floor(n^(1/k)), integer Newton iteration."""
    if n < 2:
        return n
    x = 1 << ((n.bit_length() + k - 1) // k)
    while True:
        y = ((k - 1) * x + n // x ** (k - 1)) // k
        if y >= x:
            return x
        x = y


@functools.lru_cache(maxsize=None)
def _check_ln2():
    """(lo, hi): ln 2 enclosed, from the atanh series in integers."""
    bits = 3200
    one = 1 << bits
    total, k, pw = 0, 0, 3
    while True:
        t = one // ((2 * k + 1) * pw)
        if t == 0:
            break
        total += t
        k += 1
        pw *= 9
    return Fraction(2 * total, one), Fraction(2 * (total + k + 1), one)


@functools.lru_cache(maxsize=None)
def _check_two_to_eighth(j):
    """(lo, hi): 2^(j/8) enclosed, from the integer 8th root; degenerate at
    j = 0."""
    bits = 1700
    target = 1 << (j + 8 * bits)
    r = _iroot(target, N)
    if r ** N == target:
        return Fraction(r, 1 << bits), Fraction(r, 1 << bits)
    return Fraction(r, 1 << bits), Fraction(r + 1, 1 << bits)


def _show(v):
    """A rational for a message: 17 digits, or 2^k where it is too large for
    a float (a power of two of fp128 or fp256, as the range word is)."""
    try:
        return f"{float(v):.17g}"
    except OverflowError:
        return f"~2^{v.numerator.bit_length() - v.denominator.bit_length()}"


def _why_not(fmt, rule, bits, lo, hi, nbits=None):
    """None where `bits` is what `rule` gives for EVERY value of [lo, hi],
    else why not. rules: "rn" nearest, "ru" up, "rd" down, "trunc" toward
    zero to `nbits` significant bits (positive values), "exact"."""
    try:
        w = _dec(fmt, bits)
        up = _dec(fmt, sf.next_up(fmt, bits)[0])
        dn = _dec(fmt, sf.next_down(fmt, bits)[0])
    except ValueError:
        return f"{bits:#x} is not a finite encoding"
    if rule == "exact":
        ok = lo == hi == w
    elif rule == "rn":
        ok = (w + dn) / 2 < lo and hi < (w + up) / 2
    elif rule == "ru":
        ok = dn < lo and hi <= w
    elif rule == "rd":
        ok = w <= lo and hi < up
    elif rule == "trunc":
        u = sf.unpack(fmt, bits)
        sig = u.m.bit_length() - ((u.m & -u.m).bit_length() - 1)
        e = u.m.bit_length() - 1 + u.e
        if w == 0:
            # zero has no leading bit: it is the truncation of 0 alone (a
            # word dropped, as the log family's defect 2, is not one)
            ok = lo == hi == 0
        else:
            ok = (sig <= nbits and w <= lo
                  and hi < w + Fraction(2) ** (e - nbits + 1))
    else:
        raise ValueError(rule)
    if ok:
        return None
    return (f"{bits:#x} = {_show(w)} is not the {rule} rounding of "
            f"[{_show(lo)}, {_show(hi)}]")


def _check_scale(b: Build, findings):
    """The scale offsets, the fixed grid's words (exp, exp2), 2^-k and its
    clamp (expm1), the exactness of exp2's reduction and the table's wiring,
    where they act: lanes x = n ln2/8 (x = n/8 at exp2) over the range of k,
    each run through the unpruned body, its probes against exact values.
    -> lanes run."""
    fmt, p, mw = b.fmt, b.fmt.prec, b.fmt.man_w
    fn = b.meta["fn"]
    OFF = b.meta["OFF"]
    ks = [fmt.emin - p - 2, fmt.emin - 2, fmt.emin - 1, fmt.emin,
          fmt.emin + 1, fmt.emin + p, -2, -1, 0, 1, 2, fmt.emax - 1,
          fmt.emax, fmt.emax + 1]
    if fn == "expm1":
        # 2^-k and where it is taken as 0: the design's last k is p + G + 2
        clamp = p + b.meta["G"] + 2
        ks += [-(p + 3), -(p + 2), -(p + 1), p, p + 1, clamp - 2, clamp - 1,
               clamp, clamp + 1, clamp + 2, clamp + 4]
    ns = [8 * k + j for k in ks for j in (0, 3, 5, 7)]
    ns += [8 * k + 1 for k in range(-9, 10, 3)]
    l2 = _check_ln2()[0]
    tw = fmt.name == "fp32"
    ran = 0
    for n in ns:
        x = _enc_exact(fmt, Fraction(n, N)) if fn == "exp2" \
            else _enc(fmt, Fraction(n) * l2 / N)
        want = ["nf", "Ek", "S1", "S2", "rp"]
        want += ["NPK"] if fn == "expm1" else ["sub_p", "klt", "Cu", "hu"]
        want += ["T0", "T1", "T2"] if tw else ["Th", "Tl"]
        _res, _fl, pr = b.run(x, want)
        got_n = _dec(fmt, pr["nf"])
        if got_n.denominator != 1 or abs(got_n - n) > 1:
            findings.append(f"{fn} {fmt.name} {sf.RND_NAMES[b.rnd]}: n = {n} "
                            f"was reduced to {got_n}")
            continue
        n_ = int(got_n)
        k, j = n_ // N, n_ % N
        ran += 1
        where = f"{fn} {fmt.name} {sf.RND_NAMES[b.rnd]} n = {n_} (k = {k})"
        if pr["Ek"] != k + fmt.bias + OFF:
            findings.append(f"{where}: Ek = {pr['Ek']}, want "
                            f"{k + fmt.bias + OFF}")
        for nm, kk in (("S1", k // 2), ("S2", k - k // 2)):
            u = sf.unpack(fmt, pr[nm])
            if (u.kind != sf.NORM or u.sign or u.m != 1 << mw
                    or u.e + mw != kk):
                findings.append(f"{where}: {nm} = {pr[nm]:#x} is not 2^{kk}")
        if fn == "exp2" and pr["rp"] != 0:
            findings.append(f"{where}: x = n/8, and the remainder is "
                            f"{pr['rp']:#x}, not 0")
        if fn == "expm1":
            if k >= -(p + 4):
                two = Fraction(0) if k > clamp else Fraction(2) ** (-k)
                if _dec(fmt, pr["NPK"]) != two:
                    what = "0 (past the clamp)" if two == 0 else two
                    findings.append(f"{where}: 2^-k is {pr['NPK']:#x}, want "
                                    f"{what}")
        else:
            for nm, truth in (("sub_p", k <= fmt.emin), ("klt", k < fmt.emin)):
                if (pr[nm] == sf.one_bits(fmt)) != truth or pr[nm] not in (
                        0, sf.one_bits(fmt)):
                    findings.append(f"{where}: {nm} = {pr[nm]:#x}, want "
                                    f"{truth}")
            if k <= fmt.emin:
                cu = Fraction(2) ** (fmt.emin - k) if k < fmt.emin \
                    else Fraction(1, 16)
                if _dec(fmt, pr["Cu"]) != cu:
                    findings.append(f"{where}: Cu is not {cu}")
                if "hu" in pr and _dec(fmt, pr["hu"]) != \
                        Fraction(2) ** (fmt.emin - p - k):
                    findings.append(f"{where}: u/2 is not "
                                    f"2^{fmt.emin - p - k}")
        if tw:
            for i in range(3):
                if pr[f"T{i}"] != b.words[b.roles[f"T{j}_{i}"][1]]:
                    findings.append(f"{where}: the table's word {i} is not "
                                    f"T_{j}'s")
        else:
            for nm, role in (("Th", f"TH{j}"), ("Tl", f"TL{j}")):
                if pr[nm] != b.words[b.roles[role][1]]:
                    findings.append(f"{where}: the table read for j = {j} "
                                    f"is not {role}")
    return ran


def _check_plan(fmt, family, G, l2hi, rel_z=False):
    """The plan again, from the independent ln 2: (K, D) or (K3, K2, D),
    the smallest satisfying the study's conditions (plan_exp, plan_exp32);
    `rel_z` for expm1's, bounded relative to Z."""
    p = fmt.prec
    rho = (Fraction(1, 2) + Fraction(1, 2 ** _cushion(fmt))) * l2hi / N
    fact = math.factorial
    extra = 0 if rel_z else 1
    if family == "triple word":
        def fits(i, bits):
            return rho ** (i + extra) * 2 / fact(i + 1) <= \
                Fraction(2) ** (bits - (p + G + 2))
        D = next(d for d in range(1, 150)
                 if rho ** (d + 1) / fact(d + 2) <=
                 Fraction(1, 2 ** (p + G + 3)))
        K3 = next(i for i in range(60) if fits(i, 2 * p - 2))
        K23 = next(i for i in range(K3, 80) if fits(i, p - 2))
        return (K3, K23 - K3, D)
    u = Fraction(1, 2 ** p)
    target = Fraction(1, 2 ** (p + G + 2))

    def tail(K):
        return 2 * u * rho ** (K + extra) / fact(K + 1)

    def trunc(D):
        return rho ** (D + 1 + extra) / fact(D + 2) * (1 + rho)
    K = next(k for k in range(1, 60) if tail(k) <= target / 2)
    D = next(d for d in range(K, 150)
             if tail(K) + trunc(d) + 10 * u * u <= target)
    return (K, D)


def _verifier(b: Build, findings):
    """(tag, verify, point, seen, count) for one built routine: verify(role,
    rule, lo, hi, nbits, negated) checks the constant `role` as the built
    fragment holds it (negated: the held word is the constant's negation)
    against the rounding `rule` of the enclosure [lo, hi] and returns its
    value, for the next word; point(role, value) is the exact rule. `seen`
    collects the roles asked, `count[0]` counts them."""
    fmt = b.fmt
    tag = f"{b.meta['fn']} {fmt.name} {sf.RND_NAMES[b.rnd]}"
    seen = set()
    count = [0]

    def verify(role, rule, lo, hi, nbits=None, negated=False):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            return Fraction(0)
        count[0] += 1
        bits = b.words[b.roles[role][1]]
        if negated:
            bits = sf.negate(fmt, bits)
        msg = _why_not(fmt, rule, bits, lo, hi, nbits)
        if msg:
            findings.append(f"{tag} {role}: {msg}")
            return Fraction(0)
        return _dec(fmt, bits)

    def point(role, value, negated=False):
        return verify(role, "exact", Fraction(value), Fraction(value),
                      negated=negated)
    return tag, verify, point, seen, count


def _check_build(b: Build, findings):
    """Every derived constant of one built routine, against its independent
    derivation, and the scale words where they act. -> (constants checked,
    lanes run)."""
    fmt, p = b.fmt, b.fmt.prec
    fn = b.meta["fn"]
    tw = b.meta["family"] == "triple word"
    G = b.meta["G"]
    tag, verify, point, seen, count = _verifier(b, findings)

    l2lo, l2hi = _check_ln2()
    nb = _n_width(fmt)
    plan = _check_plan(fmt, b.meta["family"], G, l2hi, fn == "expm1")
    held_plan = ((b.meta["K3"], b.meta["K2"], b.meta["D"]) if tw
                 else (b.meta["K"], b.meta["D"]))
    if plan != held_plan:
        findings.append(f"{tag}: the plan {held_plan} is not the re-derived "
                        f"{plan}")
    point("MAGIC", Fraction(3, 2) * 2 ** (p - 1))
    if fn == "exp2":
        # n = round(8x), r' = x - n/8: 8 and -1/8 exact; r = r' ln 2 from
        # ln 2's nearest words, each the nearest to what the ones before leave
        point("EIGHT", N)
        point("NINV8", Fraction(-1, N))
        if tw:
            w0 = verify("LN2_0", "rn", l2lo, l2hi)
            w1 = verify("LN2_1", "rn", l2lo - w0, l2hi - w0)
            verify("LN2_2", "rn", l2lo - w0 - w1, l2hi - w0 - w1)
            point("NLN2_0", w0, negated=True)
            point("NLN2_1", w1, negated=True)
        else:
            w0 = verify("LN2H", "rn", l2lo, l2hi)
            point("NLN2H", w0, negated=True)
            verify("NLN2L", "rn", l2lo - w0, l2hi - w0, negated=True)
    else:
        verify("INVLN2N", "rn", Fraction(N) / l2hi, Fraction(N) / l2lo)
        # Cody-Waite: each word against what the ones before leave of ln2/8
        lo, hi = l2lo / N, l2hi / N
        if tw:
            for role in ("NL1", "NL2", "NL3"):
                w = verify(role, "trunc", lo, hi, nbits=p - nb, negated=True)
                lo, hi = lo - w, hi - w
            l4 = verify("L4", "rn", lo, hi)
            point("NL4", l4, negated=True)
            verify("NL5", "rn", lo - l4, hi - l4, negated=True)
        else:
            c1 = verify("NC1", "trunc", lo, hi, nbits=p - nb, negated=True)
            lo, hi = lo - c1, hi - c1
            c2 = verify("C2", "rn", lo, hi)
            point("NC2", c2, negated=True)
            verify("C3", "rn", lo - c2, hi - c2)
    # the table: 2^(j/8), each word the nearest to what the ones before leave
    nwords = 3 if tw else 2
    for j in range(N):
        vlo, vhi = _check_two_to_eighth(j)
        for i in range(nwords):
            role = f"T{j}_{i}" if tw else ("TH" if i == 0 else "TL") + str(j)
            w = verify(role, "rn", vlo, vhi)
            vlo, vhi = vlo - w, vhi - w
    # the Taylor coefficients 1/(i+1)!: exact, then rounded word by word
    if tw:
        K3, K2, D = held_plan
        names = {i: [f"Y{i}"] for i in range(K3 + K2, D + 1)}
        names.update({i: [f"A{i}_{k}" for k in range(2)]
                      for i in range(K3, K3 + K2)})
        names.update({i: [f"B{i}_{k}" for k in range(3)] for i in range(K3)})
    else:
        K, D = held_plan
        names = {i: [f"Y{i}"] for i in range(K, D + 1)}
        names.update({i: [f"CH{i}", f"CL{i}"] for i in range(K)})
    for i, roles in names.items():
        left = Fraction(1, math.factorial(i + 1))
        for role in roles:
            left -= verify(role, "rn", left, left)
    # the screens, by the rounding direction that makes each one safe; exp2's
    # are integers
    if fn == "exp2":
        point("XOVF", fmt.emax + 1)
        point("XUNF", fmt.emin - p)
    else:
        verify("XOVF", "ru", (fmt.emax + 1) * l2lo, (fmt.emax + 1) * l2hi)
    if fn == "exp":
        verify("XUNF", "rd", (fmt.emin - p) * l2hi, (fmt.emin - p) * l2lo)
    if fn == "expm1":
        # -(p+2) ln 2 is negative: the enclosure's ends swap
        verify("XM1", "rd", -(p + 2) * l2hi, -(p + 2) * l2lo)
        point("TINYM1", Fraction(2) ** -(p + 2))
        point("MINN", Fraction(2) ** fmt.emin)
        if b.rnd in (RTZ, RUP):
            point("NMINN", -(Fraction(2) ** fmt.emin))
    else:
        point("TINYX", Fraction(2) ** -(p + 3))
        point("C0", Fraction(1, 16))
    point("BREL", Fraction(2) ** -(p + G) * 2 ** b.meta["shift"])
    if tw:
        point("HALF", Fraction(1, 2))
    # the answers of the screens under the program's attribute (754 7.4): a
    # quarter of the smallest subnormal, rounded; a number past the largest;
    # for expm1 -1 less 2^-(p+3), rounded
    if fn == "expm1":
        point("M1B", Fraction(-1) if b.rnd in (RNE, RMM, RDN)
              else -(1 - Fraction(1, 2 ** p)))
    else:
        point("UNFB", _dec(fmt, sf.min_subnormal_bits(fmt)) if b.rnd == RUP
              else 0)
    seen.add("OVFB")
    want_ovf = (sf.inf_bits(fmt) if b.rnd in (RNE, RMM, RUP)
                else sf.max_normal_bits(fmt))
    count[0] += 1
    if b.words[b.roles["OVFB"][1]] != want_ovf:
        findings.append(f"{tag} OVFB: {b.words[b.roles['OVFB'][1]]:#x} is not "
                        f"the overflow result {want_ovf:#x} under "
                        f"{sf.RND_NAMES[b.rnd]}")
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    return count[0], _check_scale(b, findings)


# ---- the log family's constants, checked ------------------------------------
#
# The same way as the exp family's, with these enclosures (integer arithmetic,
# nothing shared with the generator or with mpmath):
#
#   log(16/C)   2 atanh((16 - C)/(16 + C)) = 2 sum t^(2k+1)/(2k+1), floors of
#               2^3200 over each term, the loss counted: width 2^-3190
#   1/ln 2      the reciprocal of ln 2's enclosure
#   RECIP_SEED  each of the 512 cells' table entry from its definition (the
#               nearest integer to 2^18/(1 + (i + 1/2)/2^9)), read again from
#               the instruction itself at the cell's two ends, then C, c, the
#               wrap and max |r| over the cells, exactly
#   the plan    (K, D) or (K3, K2, D) again, from RHO_LOG, itself held to the
#               cells' max |r|

@functools.lru_cache(maxsize=None)
def _check_log16(C):
    """(lo, hi): log(16/C) enclosed, C = 9 to 16, from the atanh series in
    integers; (0, 0) at C = 16."""
    if C == 16:
        return Fraction(0), Fraction(0)
    bits = 3200
    one = 1 << bits
    n, d = 16 - C, 16 + C
    total, k, pn, pd = 0, 0, n, d
    while True:
        t = (one * pn) // (pd * (2 * k + 1))
        if t == 0:
            break
        total += t
        k += 1
        pn *= n * n
        pd *= d * d
    return Fraction(2 * total, one), Fraction(2 * (total + k + 2), one)


@functools.lru_cache(maxsize=None)
def _check_inv_ln2():
    """(lo, hi): 1/ln 2 enclosed, from ln 2's."""
    lo, hi = _check_ln2()
    return 1 / hi, 1 / lo


def _seed_entry(i):
    """RECIP_SEED's table entry for the mantissa cell i, again from its
    definition (softfloat.py): the nearest integer to 2^18/(1 + (i + 1/2)/2^9),
    a tie to even, in integers. The seed of m in cell i is entry / 2^18."""
    den = (1 << 10) + 2 * i + 1
    q, r = divmod(1 << 28, den)
    if 2 * r > den or (2 * r == den and q & 1):
        q += 1
    return q


def _seed_C(i, entry=_seed_entry):
    """C = round(16 seed) for the cell i, by the magic-number FMA's rounding
    (nearest, a tie to even): entry/2^14 rounded."""
    q, r = divmod(entry(i), 1 << 14)
    if 2 * r > (1 << 14) or (2 * r == (1 << 14) and q & 1):
        q += 1
    return q


_CELLS = {}                      # the default table's cells, by format


def _check_recip_cells(fmt: FpFormat, entry=_seed_entry):
    """(findings, max |r|, the set of C): over all 512 cells of RECIP_SEED at
    `fmt`, from the definition of the table (`entry`, which a test can fault):
    the instruction gives the table's value at both ends of the cell
    (softfloat.recip_seed on the cell's lowest and highest mantissa), C is 8
    to 16, and r = m' c - 1 (c = C/16, or m' = m/2 and c = 1 where C = 8
    wraps) has |r| at most RHO_LOG at both ends of every cell, with
    SMALL_LOG under it too; max |r| is returned exactly. r is a multiple of
    2^-(p+3) under 2^-4.08, so it holds p - 1 bits and the FMA is exact."""
    if entry is _seed_entry:
        if fmt.name not in _CELLS:
            _CELLS[fmt.name] = _check_recip_cells(fmt, lambda i: _seed_entry(i))
        return _CELLS[fmt.name]
    p = fmt.prec
    out, cs, rmax = [], set(), Fraction(0)
    ulp = Fraction(1, 2 ** (p - 1))
    for i in range(512):
        C = _seed_C(i, entry)
        cs.add(C)
        lo_m = 1 + Fraction(i, 512)
        hi_m = 1 + Fraction(i + 1, 512) - ulp
        for m in (lo_m, hi_m):
            got = sf.recip_seed(fmt, _enc(fmt, m))[0]
            want = Fraction(entry(i), 1 << 18)
            if _dec(fmt, got) != want:
                out.append(f"RECIP_SEED at {fmt.name}: the cell {i} gives "
                           f"{float(_dec(fmt, got))!r}, the table "
                           f"{float(want)!r}")
                break
        if not 8 <= C <= 16:
            out.append(f"RECIP_SEED at {fmt.name}: the cell {i} gives C = {C}, "
                       f"outside 8 to 16")
            continue
        for m in (lo_m, hi_m):
            r = abs((m / 2) * 1 - 1) if C == 8 else abs(m * Fraction(C, 16) - 1)
            rmax = max(rmax, r)
    if rmax > RHO_LOG:
        out.append(f"RECIP_SEED at {fmt.name}: max |r| = {float(rmax)!r} is "
                   f"past RHO_LOG = {float(RHO_LOG)!r}")
    if SMALL_LOG > RHO_LOG:
        out.append(f"SMALL_LOG = {float(SMALL_LOG)!r} is past RHO_LOG")
    return out, rmax, cs


def _check_plan_log(fmt: FpFormat, family, G):
    """The plan again: (K, D) or (K3, K2, D), the smallest satisfying the
    conditions of plan_log and plan_log32, from RHO_LOG."""
    p = fmt.prec
    rho = RHO_LOG
    if family == "triple word":
        def fits(i, bits):
            return rho ** i * 2 / (i + 1) <= Fraction(2) ** (bits - (p + G + 2))
        D = next(d for d in range(1, 150)
                 if rho ** (d + 1) / ((d + 2) * (1 - rho)) <=
                 Fraction(1, 2 ** (p + G + 3)))
        K3 = next(i for i in range(60) if fits(i, 2 * p - 2))
        K23 = next(i for i in range(K3, 80) if fits(i, p - 2))
        return (K3, K23 - K3, D)
    u = Fraction(1, 2 ** p)
    target = Fraction(1, 2 ** (p + G + 2))

    def tail(K):
        return 2 * u * rho ** K / (K + 1)

    def trunc(D):
        return rho ** (D + 1) / ((D + 2) * (1 - rho))
    K = next(k for k in range(1, 60) if tail(k) <= target / 2)
    D = next(d for d in range(K, 200)
             if tail(K) + trunc(d) + 12 * u * u <= target)
    return (K, D)


def _floor_log2(v):
    """floor(log2 v) for a positive Fraction, exactly."""
    e = v.numerator.bit_length() - v.denominator.bit_length()
    while Fraction(2) ** e > v:
        e -= 1
    while Fraction(2) ** (e + 1) <= v:
        e += 1
    return e


def _log_scale_lanes(fmt: FpFormat, fn, G):
    """The arguments the reduction's integer words are checked on: x = m 2^E
    for the mantissas at which C changes (the first and last float of each
    run of cells, from the table), 1, 1 + ulp and 2 - ulp, at exponents from
    the smallest subnormal's to the largest normal's (log, log2: the
    subnormal ones are scaled by 2^p); log1p: x = +-m 2^E and u - 1 for
    u = m 2^E, with the exponents at the r = x path's end, the tiny path's
    and 2^-k's clamp."""
    p, mw = fmt.prec, fmt.man_w
    ulp = Fraction(1, 2 ** (p - 1))
    ms = {Fraction(1), 1 + ulp, Fraction(3, 2), 2 - ulp}
    prev = None
    for i in range(512):
        C = _seed_C(i)
        if C != prev:
            ms.add(1 + Fraction(i, 512))
            if i:
                ms.add(1 + Fraction(i, 512) - ulp)
        prev = C
    ms = sorted(ms)
    xs = set()
    if fn != "log1p":
        es = [fmt.emin - mw, fmt.emin - mw + 3, fmt.emin - mw // 2,
              fmt.emin - 1, fmt.emin, fmt.emin + 1, -1, 0, 1, p, fmt.emax - 1,
              fmt.emax]
        for e in es:
            for m in ms:
                xs.add(_enc(fmt, m * Fraction(2) ** e))
    else:
        clamp = p + G + 2
        es = [-(p + 3), -(p + 2), -(p + 1), -5, -4, -3, -2, -1, 0, 1, 2, p,
              clamp - 1, clamp, clamp + 1, clamp + 2, fmt.emax - 1, fmt.emax]
        for e in es:
            for m in ms:
                v = m * Fraction(2) ** e
                for s in (1, -1):
                    xs.add(_enc(fmt, s * v))
                if -2 <= e <= p:
                    xs.add(_enc(fmt, v - 1))
        for s in (1, -1):
            edge = _enc(fmt, s * SMALL_LOG)
            xs.update(edge + d for d in (-1, 0, 1))
    return sorted(x for x in xs
                  if sf.unpack(fmt, x).kind in (sf.NORM, sf.SUB)
                  and x != fmt.sign_mask)


def _check_log_scale(b: Build, findings):
    """The log family's reduction where it acts: the integer words (the
    exponent offsets, the wrap compare, the 2^-k word and its clamp) cannot be
    rounded reals, so lanes are run through the UNPRUNED body and its probes
    compared with exact values: C and t = MAGIC + C, c, r = m' c - 1 and k as
    floats, the table words read for j = C mod 8, and, for log1p, 1 + x = u_h +
    u_l, 2^-k (0 past the clamp) and the r = x path's selection. C comes from
    the table of _seed_entry, not from the instruction under test. -> lanes
    run."""
    fmt, p = b.fmt, b.fmt.prec
    fn, G = b.meta["fn"], b.meta["G"]
    tw = b.meta["family"] == "triple word"
    where = f"{fn} {fmt.name} {sf.RND_NAMES[b.rnd]}"
    magic = Fraction(3, 2) * 2 ** (p - 1)
    clamp = p + G + 2
    want = ["tc", "cc", "r", "kf"] + (["L0", "L1", "L2"] if tw
                                      else ["Lh", "Ll"])
    if fn == "log1p":
        want += ["uh", "ul", "p2mk", "r_used", "kf_used", "small"]
    ran = 0
    for x in _log_scale_lanes(fmt, fn, G):
        xv = _dec(fmt, x)
        if fn == "log1p":
            u = 1 + xv
            if u <= 0:
                continue
            uh_bits = _enc(fmt, u)
            m_src = _dec(fmt, uh_bits)
        else:
            if xv <= 0:
                continue
            m_src = xv
        e = _floor_log2(m_src)
        m = m_src / Fraction(2) ** e
        cell = int((m - 1) * 512)
        C = _seed_C(cell)
        wrap = C == 8
        mp_, c_eff = (m / 2, Fraction(1)) if wrap else (m, Fraction(C, 16))
        r_exp = mp_ * c_eff - 1
        k_exp = e + (1 if wrap else 0)
        j = C % 8
        _res, _fl, pr = b.run(x, want)
        ran += 1
        at = f"{where} x = {x:#x}"

        def val(name):
            """The probe's exact value, or its bits as a string where it is
            not a finite number (a faulted build can make one)."""
            try:
                return _dec(fmt, pr[name])
            except ValueError:
                return f"{pr[name]:#x} (not finite)"

        def show(v):
            return f"{float(v)!r}" if isinstance(v, Fraction) else v

        def differs(what, name, exp):
            got = val(name)
            if got != exp:
                findings.append(f"{at}: {what} is "
                                f"{show(got if name != 'tc' else got - magic)}"
                                f", want {show(exp - magic if name == 'tc' else exp)}")
        differs("t - MAGIC (C)", "tc", magic + C)
        differs("c", "cc", c_eff)
        differs("r", "r", r_exp)
        differs("k", "kf", k_exp)
        names = (("L0", f"L{j}_0"), ("L1", f"L{j}_1"), ("L2", f"L{j}_2")) if tw \
            else (("Lh", f"LH{j}"), ("Ll", f"LL{j}"))
        for probe, role in names:
            if pr[probe] != b.words[b.roles[role][1]]:
                findings.append(f"{at}: the table's word {probe} for j = {j} "
                                f"is {pr[probe]:#x}, not {role}")
        if fn == "log1p":
            differs("u_h of 1 + x", "uh", m_src)
            differs("u_l of 1 + x", "ul", u - m_src)
            differs("2^-k", "p2mk",
                    Fraction(0) if k_exp > clamp else Fraction(2) ** -k_exp)
            small = abs(xv) < SMALL_LOG
            if (pr["small"] != 0) != small:
                findings.append(f"{at}: the r = x path's flag is "
                                f"{pr['small'] != 0}, want {small}")
            differs("the r used", "r_used", xv if small else r_exp)
            differs("the k used", "kf_used", 0 if small else k_exp)
    return ran


def _check_build_log(b: Build, findings, lanes=True):
    """Every derived constant of one built log, log2 or log1p, against its
    independent derivation, the plan, the seed table's cells, and, with
    `lanes`, the reduction's words where they act (they do not depend on the
    attribute, so check_constants runs the lanes for the first only).
    -> (constants checked, lanes run)."""
    fmt, p = b.fmt, b.fmt.prec
    fn = b.meta["fn"]
    tw = b.meta["family"] == "triple word"
    G = b.meta["G"]
    tag, verify, point, seen, count = _verifier(b, findings)

    plan = _check_plan_log(fmt, b.meta["family"], G)
    held_plan = ((b.meta["K3"], b.meta["K2"], b.meta["D"]) if tw
                 else (b.meta["K"], b.meta["D"]))
    if plan != held_plan:
        findings.append(f"{tag}: the plan {held_plan} is not the re-derived "
                        f"{plan}")
    magic = Fraction(3, 2) * 2 ** (p - 1)
    point("MAGIC", magic)
    point("SIXTEEN", 16)
    point("SIXTEENTH", Fraction(1, 16))
    point("NMAGIC16", -magic / 16)
    point("HALF", Fraction(1, 2))
    point("NEGONE", -1)
    point("MINN", Fraction(2) ** fmt.emin)
    if fn != "log1p":
        point("P2P", Fraction(2) ** p)
    # the table: log(16/C_j), each word the nearest to what the ones before
    # leave
    nwords = 3 if tw else 2
    for j in range(N):
        lo, hi = _check_log16(16 if j == 0 else 8 + j)
        for i in range(nwords):
            role = f"L{j}_{i}" if tw else ("LH" if i == 0 else "LL") + str(j)
            w = verify(role, "rn", lo, hi)
            lo, hi = lo - w, hi - w
    # the coefficients (-1)^i/(i+1): exact, then rounded word by word
    if tw:
        K3, K2, D = held_plan
        names = {i: [f"Y{i}"] for i in range(K3 + K2, D + 1)}
        names.update({i: [f"A{i}_{k}" for k in range(2)]
                      for i in range(K3, K3 + K2)})
        names.update({i: [f"B{i}_{k}" for k in range(3)] for i in range(K3)})
    else:
        K, D = held_plan
        names = {i: [f"Y{i}"] for i in range(K, D + 1)}
        names.update({i: [f"CH{i}", f"CL{i}"] for i in range(K)})
    for i, roles in names.items():
        left = Fraction((-1) ** i, i + 1)
        for role in roles:
            left -= verify(role, "rn", left, left)
    # ln 2 (log, log1p) or 1/ln 2 (log2)
    if fn == "log2":
        lo, hi = _check_inv_ln2()
        if tw:
            w0 = verify("IL2_0", "rn", lo, hi)
            w1 = verify("IL2_1", "rn", lo - w0, hi - w0)
            verify("IL2_2", "rn", lo - w0 - w1, hi - w0 - w1)
            point("NIL2_0", w0, negated=True)
            point("NIL2_1", w1, negated=True)
        else:
            w0 = verify("IL2H", "rn", lo, hi)
            point("NIL2H", w0, negated=True)
            verify("NIL2L", "rn", lo - w0, hi - w0, negated=True)
    else:
        lo, hi = _check_ln2()
        if tw:
            w0 = verify("LN2_0", "rn", lo, hi)
            w1 = verify("LN2_1", "rn", lo - w0, hi - w0)
            verify("LN2_2", "rn", lo - w0 - w1, hi - w0 - w1)
            point("NLN2_0", w0, negated=True)
            point("NLN2_1", w1, negated=True)
        else:
            nk = _k_width(fmt)
            w0 = verify("LN2H", "trunc", lo, hi, nbits=p - nk)
            lo, hi = lo - w0, hi - w0
            w1 = verify("LN2M", "trunc", lo, hi, nbits=p - nk)
            verify("LN2L", "rn", lo - w1, hi - w1)
    if fn == "log1p":
        point("SMALL", SMALL_LOG)
        point("TINY", Fraction(2) ** -(p + 2))
    point("BREL", Fraction(2) ** -(p + G) * 2 ** b.meta["shift"])
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    cells, _rmax, _cs = _check_recip_cells(fmt)
    findings.extend(f"{tag}: {s}" for s in cells)
    return count[0], _check_log_scale(b, findings) if lanes else 0


def check_constants(builder=None, formats=FORMATS, attrs=sf.RND_MODES,
                    names=NAMES):
    """(lines, findings): re-derive every derived constant of every built
    fragment (the section's comment above) and run the scale words. `lines`
    say what was checked; `findings` are the differences, empty when none.
    `builder(name, fmt, rnd)` is build, or a faulted one for a test."""
    builder = builder or build
    lines, findings = [], []
    for name in names:
        for fmt in formats:
            n_const = n_lanes = 0
            for rnd in attrs:
                b = builder(name, fmt, rnd)
                if name in LOG_NAMES:
                    c, ln = _check_build_log(b, findings, rnd == attrs[0])
                else:
                    c, ln = _check_build(b, findings)
                n_const += c
                n_lanes += ln
            meta = b.meta
            plan = ((meta["K3"], meta["K2"], meta["D"]) if "K3" in meta
                    else (meta["K"], meta["D"]))
            what = ("reduction, table and 2^-k words" if name in LOG_NAMES
                    else "scale, fixed-grid, 2^-k and table words")
            lines.append(
                f"{name} {fmt.name}: G = {meta['G']}, plan {plan}: "
                f"{n_const} derived constants in {len(attrs)} fragments, "
                f"each the rounding its rule gives for every value of an "
                f"enclosure of the true number; {n_lanes} lanes of the "
                f"{what}")
            if name in LOG_NAMES:
                lines[-1] += (f"; RECIP_SEED's 512 cells: C from 8 to 16, max "
                              f"|r| = {float(_check_recip_cells(fmt)[1])!r}, "
                              f"under RHO_LOG")
    return lines, findings


# ---- the reduction's constants, checked ---------------------------------------
#
# The reduction's derived words - 2/pi's chunks, pi/2 in two words, RD(pi/4),
# MAGIC and the split's magic, 1/b and the floor's offset, 2^R - are asked of
# the BUILT reduction by role, as the six's are, against derivations that share
# nothing with the generator or with mpmath:
#
#   pi            Machin's formula, pi = 16 atan(1/5) - 4 atan(1/239), the series
#                 in integers (floors of 2^bits over each term, the loss
#                 counted: width 2^-(bits - 8) or so)
#   2/pi's chunks floor(2/pi 2^((k+1) b)) mod 2^b of the enclosure of 2/pi from
#                 that pi; an enclosure that straddles the last bit of a chunk
#                 is REFUSED as undecidable, never passed
#   the header    host/src/mp_2opi.h's first bits (the file the library reduces
#                 with: a bit stream, most significant word and bit first,
#                 parsed as python/tests/test_mp_consts.py's _parse_2opi does,
#                 copied here since the golden model imports no test); a missing
#                 or unreadable header is a difference by name
#   the rest      the rounding rules of the six's check (_why_not), exact
#                 fractions: pi/2 nearest, then nearest to what is left; RD(pi/4)
#                 down; 1/b and (2b - 3)/(2b) nearest; MAGIC, the split's magic
#                 and 2^R exact
#
# The words that are not rounded reals - the bucket offset, the shift counts -
# are checked where they act, by python/tests/test_mathlib_reduction.py's
# `setup`, on every exponent of the range.

_PI_CHECK_BITS = 3200


@functools.lru_cache(maxsize=None)
def _check_pi(bits):
    """(lo, hi): pi enclosed, from Machin's formula in integers. Each series
    term is a floor of 2^bits over it (the loss under one unit), the series
    alternates (its tail is under the first term dropped, under one unit):
    16 and 4 times a count of terms plus one of units either way."""
    one = 1 << bits

    def atan_inv(n):
        total, k, pw, sign = 0, 0, n, 1
        while True:
            t = one // ((2 * k + 1) * pw)
            if t == 0:
                return total, k
            total += sign * t
            sign, k, pw = -sign, k + 1, pw * n * n
    a5, k5 = atan_inv(5)
    a239, k239 = atan_inv(239)
    centre = 16 * a5 - 4 * a239
    slack = 16 * (k5 + 1) + 4 * (k239 + 1)
    return Fraction(centre - slack, one), Fraction(centre + slack, one)


def _read_two_opi(path, nbits):
    """floor(2/pi 2^nbits) as the header at `path` holds it (its first
    `nbits` bits), or a ValueError saying why not: the header is a bit stream
    of 32-bit words, most significant first (test_mp_consts._parse_2opi)."""
    try:
        text = pathlib.Path(path).read_text()
    except OSError as e:
        raise ValueError(f"{path} cannot be read ({e.__class__.__name__})")
    try:
        bits = int(text.split("#define CFT_TWO_OVER_PI_BITS")[1].split()[0])
        words = int(text.split("#define CFT_TWO_OVER_PI_WORDS")[1].split()[0])
        body = text.split("cft_two_over_pi[CFT_TWO_OVER_PI_WORDS] = {")[1]
        vals = [int(tok[2:10], 16) for tok in
                body.split("};")[0].replace(",", " ").split()
                if tok.startswith("0x")]
    except (IndexError, ValueError):
        raise ValueError(f"{path} is not the 2/pi header (CFT_TWO_OVER_PI_* "
                         f"and the array)")
    if len(vals) != words or bits != 32 * words:
        raise ValueError(f"{path}: {len(vals)} words read, {words} stated "
                         f"({bits} bits)")
    if nbits > bits:
        raise ValueError(f"{path} holds {bits} bits of 2/pi, {nbits} wanted")
    nw = -(-nbits // 32)
    v = 0
    for w in vals[:nw]:
        v = (v << 32) | w
    return v >> (32 * nw - nbits)


def _check_reduction_build(b, findings, header, triple=False):
    """Every derived constant of one built reduction against its independent
    derivation, and the chunks against the header. -> constants checked.
    `triple` (parcel M2F1): the triple word's, which holds pi/2 in three words
    (PIO2_0, PIO2_1, PIO2_2, each the nearest to what is left) and a second
    split magic, MQ_MID at the boundary between its two groups, the carry's
    as well."""
    fmt, p = b.fmt, b.fmt.prec
    P = b.meta["reduction"]
    tag, verify, point, seen, count = _verifier(b, findings)
    lo_pi, hi_pi = _check_pi(max(_PI_CHECK_BITS,
                                 -(-(P.bits + 256) // 64) * 64))
    point("MAGIC", Fraction(3, 2) * Fraction(2) ** (p - 1))
    point("MQ", Fraction(3, 2) * Fraction(2) ** (p - 1 + P.bottom))
    verify("INVB", "rn", Fraction(1, P.b), Fraction(1, P.b))
    off = Fraction(2 * P.b - 3, 2 * P.b)
    verify("FLOOROFF", "rn", off, off)
    if triple:
        point("MQ_MID", Fraction(3, 2) * Fraction(2) ** (p - 1 + P.bmid))
        w0 = verify("PIO2_0", "rn", lo_pi / 2, hi_pi / 2)
        w1 = verify("PIO2_1", "rn", lo_pi / 2 - w0, hi_pi / 2 - w0)
        verify("PIO2_2", "rn", lo_pi / 2 - w0 - w1, hi_pi / 2 - w0 - w1)
    else:
        w0 = verify("PIO2H", "rn", lo_pi / 2, hi_pi / 2)
        verify("PIO2L", "rn", lo_pi / 2 - w0, hi_pi / 2 - w0)
    verify("PIO4D", "rd", lo_pi / 4, hi_pi / 4)
    if P.R is not None:
        point("RANGE", Fraction(2) ** P.R)
    elif "RANGE" in b.roles:
        findings.append(f"{tag}: the range word RANGE is held where the "
                        f"range is the whole")
    # 2/pi's chunks: the integer derivation, and the header
    lo2, hi2 = 2 / hi_pi, 2 / lo_pi
    try:
        head = _read_two_opi(header, P.bits)
        head_why = None
    except ValueError as e:
        head, head_why = None, str(e)
        findings.append(f"{tag}: the header of 2/pi is missing or unusable: "
                        f"{head_why}")
    mask = (1 << P.b) - 1
    for k in range(P.nchunks):
        role, n = f"CHUNK{k}", (k + 1) * P.b
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            continue
        count[0] += 1
        got = _dec(fmt, b.words[b.roles[role][1]])
        n_lo, n_hi = math.floor(lo2 * 2 ** n), math.floor(hi2 * 2 ** n)
        if n_lo != n_hi:
            findings.append(f"{tag} {role}: undecidable: the enclosure of "
                            f"2/pi straddles a chunk's last bit, bit {n}")
        elif got != n_lo & mask:
            findings.append(f"{tag} {role}: {_hexfrac(got)} is not bits "
                            f"[{k * P.b}, {n}) of 2/pi, 0x{n_lo & mask:x} "
                            f"(Machin's formula)")
        if head is not None:
            want = (head >> (P.bits - n)) & mask
            if got != want:
                findings.append(f"{tag} {role}: {_hexfrac(got)} is not the "
                                f"header's bits [{k * P.b}, {n}), "
                                f"0x{want:x}")
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    return count[0]


def _hexfrac(v):
    return f"0x{int(v):x}" if v.denominator == 1 else f"{float(v):.17g}"


def check_reduction_constants(builder=None, formats=(FP64, FP128, FP256),
                              header=None):
    """(lines, findings): re-derive every derived constant of the built
    reduction at each of `formats` (the section's comment above) and compare,
    by role. `lines` say what was checked; `findings` are the differences,
    empty when none. `builder(fmt)` is build_reduction, or a faulted one for
    a test; `header` the path of 2/pi's header (host/src/mp_2opi.h)."""
    builder = builder or build_reduction
    header = header or _TWO_OPI_HEADER
    lines, findings = [], []
    for fmt in formats:
        b = builder(fmt)
        P = b.meta["reduction"]
        n = _check_reduction_build(b, findings, header)
        lines.append(
            f"reduction {fmt.name}: G = {P.G}, b = {P.b}, L = {P.L}, "
            f"{P.nchunks} chunks of {P.b} bits ({P.bits} bits of 2/pi): {n} "
            f"derived constants, each the rounding its rule gives for every "
            f"value of an enclosure of the true number (Machin's formula in "
            f"integers), the chunks also the bits of host/src/mp_2opi.h")
    return lines, findings


def check_reduction_tw_constants(builder=None, header=None):
    """(lines, findings): re-derive every derived constant of fp32's triple-word
    reduction (parcel M2F1; build_reduction(FP32), G = 40) as
    check_reduction_constants() does the others': MAGIC, the split magics at the
    bottom 2^-56 (MQ) and at the boundary between the two groups 2^-20
    (MQ_MID, which the carry reads as well: the build keeps the ref the carry
    uses, and a different one is a difference by name), INVB, FLOOROFF, pi/2 in
    three words (each the nearest to what is left) and RD(pi/4), each the
    rounding its rule gives for every value of an enclosure of the true number
    (Machin's formula in integers); the 18 chunks of 2/pi at b = 16 against
    that enclosure and against the bits of host/src/mp_2opi.h. `builder(fmt)` is
    build_reduction, or a faulted one for a test. `--only reduction-tw` prints
    the line; the default `--check` runs it and prints only its differences,
    because that output is pinned line for line by two tests."""
    builder = builder or build_reduction
    header = header or _TWO_OPI_HEADER
    findings = []
    b = builder(FP32)
    P = b.meta["reduction"]
    n = _check_reduction_build(b, findings, header, triple=True)
    rt = b.meta.get("reduction_tw") or {}
    n += 1
    if rt.get("carry_magic") != b.roles.get("MQ_MID"):
        findings.append(f"reduction fp32 (triple word): the carry's magic "
                        f"{rt.get('carry_magic')} is not the word MQ_MID "
                        f"{b.roles.get('MQ_MID')}")
    lines = [
        f"reduction fp32 (triple word): G = {P.G}, b = {P.b}, L = {P.L}, "
        f"{P.nchunks} chunks of {P.b} bits ({P.bits} bits of 2/pi): {n} "
        f"derived constants, each the rounding its rule gives for every "
        f"value of an enclosure of the true number (Machin's formula in "
        f"integers), pi/2 in three words, the split and the carry's magic "
        f"words at 2^{P.bottom} and 2^{P.bmid}, the chunks also the bits of "
        f"host/src/mp_2opi.h"]
    return lines, findings


# ---- the trig routines' constants, checked ------------------------------------
#
# sin, cos and tan (parcel M2G2a) hold, beyond the reduction's, the words
# below, each asked of the BUILT fragments by role (Build.roles) against a
# derivation that shares nothing with the generator or with mpmath:
#
#   the reduction's words   MAGIC, INVB, FLOOROFF, MQ, PIO2H, PIO2L, PIO4D,
#                 CHUNK<k> and RANGE are the words of the clean reduction,
#                 which check_reduction_constants() holds to Machin's formula
#                 in integers and to the header; a trig fragment's are those
#                 words or a difference by name
#   the plan      (K, D) of S and of C again, from the enclosure of pi by
#                 Machin's formula and the coefficients below, at both ends of
#                 the enclosure (a plan the two ends disagree on is refused as
#                 undecidable)
#   S_Y<k> S_CH<k> S_CL<k>, C_Y<k> C_CH<k> C_CL<k>
#                 the Taylor coefficients (-1)^k/(2k+1)! and (-1)^k/(2k)!,
#                 exact rationals: the tail's words k = K..D, each the
#                 nearest; the head's k < K, a high word the nearest and, where
#                 anything is left, a low word the nearest to what is left
#                 (and no low word where the coefficient is exact in one)
#   GATE          2^g, g the first exponent above the largest e with
#                 2e + p + 2 <= 0 (sin) or 2e + p + 3 <= 0 (cos, tan),
#                 e = floor(log2 |x|): the definition's neighbour rules
#   BREL          2^-(p+G) times 2^shift
#   TINY_EPS      -2^-(p+2) (sin) and +2^-(p+2) (tan), COSTINY (cos) and U1
#                 and L1 (sin, cos) the roundings of 1 - 2^-(p+3) and
#                 +-(1 - 2^-3p): 1 under rne, rmm and rup, 1 - 2^-p under rtz
#                 and rdn, and their mirrors; MINN 2^emin
#   ZERO ONE SIGN INF QNAN ABSM QBIT INT1 INT2 SHIFT_W1 SHIFT_W2 and the flag
#                 words (invalid 0x01, inexact 0x10, underflow with inexact
#                 0x18, inexact with the mark 0x90)
#                 from the IEEE fields of the formats (11, 52), (15, 112) and
#                 (19, 236) and the flags' layout, as integers
#
# and every word the fragment holds has a role. The words that are not
# rounded reals act where the pools, the structured centres and the specials
# run them.

_TRIG_FIELDS = {"fp64": (11, 52), "fp128": (15, 112), "fp256": (19, 236),
                "fp32": (8, 23)}
_TRIG_FLAG_WORDS = {"FL_INVALID": 0x01, "FL_INEXACT": 0x10,
                    "FL_UNDER_INEXACT": 0x18, "FL_INEXACT_MARK": 0x90}


@functools.lru_cache(maxsize=None)
def _clean_reduction_words(fmt):
    """({role: bits}, {every bits}) of the clean reduction at `fmt`: the roled
    words check_reduction_constants() holds to independent derivations, and all
    of its words, among them the ones with no role (shift counts, masks), which
    test_mathlib_reduction.py's `setup` holds where they act."""
    b = build_reduction(fmt)
    return ({role: b.words[ref[1]] for role, ref in b.roles.items()},
            frozenset(b.words.values()))


def _check_trig_gate(p, sin):
    """g with |x| < 2^g on the tiny path: the largest e = floor(log2 |x|) the
    definition's rule admits, 2e + p + 2 <= 0 for sin and 2e + p + 3 <= 0 for
    cos and tan, plus one."""
    extra = 2 if sin else 3
    e = 0
    while 2 * e + p + extra > 0:
        e -= 1
    return e + 1


def _check_trig_plan(fmt, G, rho):
    """((KS, DS), (KC, DC)) again: K the first k whose term |c_k| rho^(2k) is
    within 2^-(G+3), D the first D >= K whose truncation |c_(D+1)|
    rho^(2D+2) is within 2^-(p+G+3)."""
    p = fmt.prec
    z = rho * rho
    out = []
    for coef in (lambda k: Fraction(1, math.factorial(2 * k + 1)),
                 lambda k: Fraction(1, math.factorial(2 * k))):
        K = next(k for k in range(400)
                 if coef(k) * z ** k <= Fraction(1, 2 ** (G + 3)))
        D = next(d for d in range(K, 800)
                 if coef(d + 1) * z ** (d + 1)
                 <= Fraction(1, 2 ** (p + G + 3)))
        out.append((K, D))
    return tuple(out)


def _check_trig_plan_tw(fmt, G, rho):
    """((K3, K2, D) of S, (K3, K2, D) of C) again, for fp32's triple word, in
    integers: a term |c_k| rho^(2k) = w needs  p + G + 2 + log2 w  bits of
    its partial sum (the rule's 2 bits of slack): K3 is the first k that a
    double word (2p - 2 bits) holds, K3 + K2 the first that a single word
    (p - 2 bits) holds, D the first D >= K3 + K2 whose truncation w(D + 1) is
    within 2^-(p+G+3)."""
    p = fmt.prec
    z = rho * rho
    out = []
    for coef in (lambda k: Fraction(1, math.factorial(2 * k + 1)),
                 lambda k: Fraction(1, math.factorial(2 * k))):
        def first(bits, coef=coef):
            return next(k for k in range(400)
                        if coef(k) * z ** k * 2 ** (p + G + 2)
                        <= Fraction(2) ** bits)
        k3, k23 = first(2 * p - 2), first(p - 2)
        D = next(d for d in range(k23, 800)
                 if coef(d + 1) * z ** (d + 1)
                 <= Fraction(1, 2 ** (p + G + 3)))
        out.append((k3, k23 - k3, D))
    return tuple(out)


def _check_trig_build(b, findings, clean_words):
    """Every derived constant of one built sin, cos or tan against its
    independent derivation. `clean_words` is _clean_reduction_words() of the
    format. -> constants checked."""
    clean, clean_bits = clean_words
    fmt, p, W = b.fmt, b.fmt.prec, b.fmt.width
    fn, G, rnd = b.meta["fn"], b.meta["G"], b.rnd
    ew, mw = _TRIG_FIELDS[fmt.name]
    tag, verify, point, seen, count = _verifier(b, findings)

    def bits_are(role, want):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            return
        count[0] += 1
        got = b.words[b.roles[role][1]]
        if got != want:
            findings.append(f"{tag} {role}: {got:#x} is not {want:#x}")

    for role, want in sorted(clean.items()):
        seen.add(role)
        if role not in b.roles:
            findings.append(f"{tag}: the fragment has no constant {role}")
            continue
        count[0] += 1
        got = b.words[b.roles[role][1]]
        if got != want:
            findings.append(f"{tag} {role}: {got:#x} is not the reduction's "
                            f"{want:#x} (the clean reduction, held by "
                            f"--only reduction to Machin's formula and the "
                            f"header)")
    # the plan, from both ends of the enclosure of pi
    lo_pi, hi_pi = _check_pi(_PI_CHECK_BITS)
    tw = b.meta.get("family") == "triple word"
    if tw:
        # fp32's triple word is planned at its own rho = pi/4 (1 + over), over
        # the reduction's COMPUTED overshoot (an exact rational, not a power of
        # two): the build's rho is that, rounded UP to 96 fractional bits
        over, rho = b.meta["overshoot"], b.meta["rho"]
        lo_rho, hi_rho = lo_pi / 4 * (1 + over), hi_pi / 4 * (1 + over)
        if not lo_rho <= rho <= hi_rho + Fraction(1, 2 ** 96):
            findings.append(f"{tag}: rho is not pi/4 (1 + over) rounded up "
                            f"to 96 bits, over = {float(over):.4e}")
        plans = {_check_trig_plan_tw(fmt, G, lo_rho),
                 _check_trig_plan_tw(fmt, G, hi_rho)}
        held = tuple(b.meta["poly"])
    else:
        cushion = 1 + Fraction(1, 2 ** 30)
        plans = {_check_trig_plan(fmt, G, lo_pi / 4 * cushion),
                 _check_trig_plan(fmt, G, hi_pi / 4 * cushion)}
        held = ((b.meta["KS"], b.meta["DS"]), (b.meta["KC"], b.meta["DC"]))
    if len(plans) != 1:
        findings.append(f"{tag}: undecidable: the enclosure of pi gives two "
                        f"plans, {sorted(plans)}")
        plan = held
    else:
        (plan,) = plans
        if plan != held:
            findings.append(f"{tag}: the plan {held} is not the re-derived "
                            f"{plan}")
    # the coefficients
    for name, coef, shape in (
            ("S", lambda k: Fraction((-1) ** k, math.factorial(2 * k + 1)),
             plan[0]),
            ("C", lambda k: Fraction((-1) ** k, math.factorial(2 * k)),
             plan[1])):
        # the double word's (K, D); the triple word's (K3, K2, D): K = K3 + K2
        # head steps, the first K3 in three words (H, L, T), the rest in two
        K3, K, D = (0, shape[0], shape[1]) if not tw else (
            shape[0], shape[0] + shape[1], shape[2])
        for k in range(K, D + 1):
            verify(f"{name}_Y{k}", "rn", coef(k), coef(k))
        for k in range(K):
            rest, exact_in = coef(k), None
            for i, letter in enumerate("HLT"[:3 if k < K3 else 2]):
                role = f"{name}_C{letter}{k}"
                if i == 0 or rest != 0:
                    rest -= verify(role, "rn", rest, rest)
                    if rest == 0:
                        exact_in = ("", "one word", "two words")[i + 1]
                else:
                    seen.add(role)
                    if role in b.roles:
                        findings.append(f"{tag}: {role} is held, but the "
                                        f"coefficient is exact in {exact_in}")
    # the after-V section's words
    point("ZERO", 0)
    point("ONE", 1)
    bits_are("SIGN", 1 << (W - 1))
    bits_are("INF", ((1 << ew) - 1) << mw)
    bits_are("QNAN", (((1 << ew) - 1) << mw) | (1 << (mw - 1)))
    bits_are("ABSM", (1 << (W - 1)) - 1)
    bits_are("QBIT", 1 << (mw - 1))
    bits_are("INT1", 1)
    bits_are("INT2", 2)
    flag_roles = ["FL_INVALID", "FL_INEXACT", "FL_INEXACT_MARK"]
    if fn != "cos":
        flag_roles.append("FL_UNDER_INEXACT")
    for role in flag_roles:
        bits_are(role, _TRIG_FLAG_WORDS[role])
    if fn in ("sin", "cos"):
        bits_are("SHIFT_W2", W - 2)
    if fn == "tan":
        bits_are("SHIFT_W1", W - 1)
    if tw:
        bits_are("NHALF", (1 << (W - 1)) | (((1 << (ew - 1)) - 2) << mw))
    point("GATE", Fraction(2) ** _check_trig_gate(p, fn == "sin"))
    point("BREL", Fraction(2) ** (-(p + G) + b.meta["shift"]))
    one_below = 1 - Fraction(1, 2 ** p)
    up = Fraction(1) if rnd in (RNE, RMM, RUP) else one_below
    down = Fraction(-1) if rnd in (RNE, RMM, RDN) else -one_below
    if fn in ("sin", "cos"):
        point("U1", up)
        point("L1", down)
    if fn == "cos":
        point("COSTINY", up)
    else:
        eps = Fraction(1, 2 ** (p + 2))
        point("TINY_EPS", -eps if fn == "sin" else eps)
        point("MINN", Fraction(2) ** (2 - 2 ** (ew - 1)))
    unchecked = sorted(set(b.roles) - seen)
    if unchecked:
        findings.append(f"{tag}: derived but not checked: {unchecked}")
    used = {s[1] for i in b.live_indices() for s in b.body[i][2]
            if s[0] == "w"}
    nameless = sorted(n for n in used - {ref[1] for ref in b.roles.values()}
                      if b.words[n] not in clean_bits)
    if nameless:
        findings.append(f"{tag}: words the fragment holds with no role: "
                        f"{[(n, hex(b.words[n])) for n in nameless]}")
    return count[0]


# the formats sin, cos and tan are built at: the double word at fp64, fp128
# and fp256, the triple word at fp32 (parcel M2F2), last so that the first
# three keep their places in every listing and every generated list
TRIG_FORMATS = (FP64, FP128, FP256, FP32)


def check_trig_constants(builder=None, formats=TRIG_FORMATS,
                         attrs=sf.RND_MODES, names=TRIG_NAMES):
    """(lines, findings): re-derive every derived constant of the built sin,
    cos and tan at each of `formats` and `attrs` (the section's comment above)
    and compare, by role. `lines` say what was checked; `findings` are the
    differences, named by fragment and word, empty when none.
    `builder(name, fmt, rnd)` is build, or a faulted one for a test."""
    builder = builder or build
    lines, findings = [], []
    for name in names:
        for fmt in formats:
            n_const = 0
            for rnd in attrs:
                b = builder(name, fmt, rnd)
                n_const += _check_trig_build(b, findings,
                                             _clean_reduction_words(fmt))
            m = b.meta
            if m["family"] == "triple word":
                (s3, s2, ds), (c3, c2, dc) = m["poly"]
                lines.append(
                    f"{name} {fmt.name}: G = {m['G']}, plan S "
                    f"{(m['KS'], m['DS'])} = {s3} triple + {s2} double word "
                    f"steps, C {(m['KC'], m['DC'])} = {c3} + {c2}: {n_const} "
                    f"derived constants in {len(attrs)} fragments, each the "
                    f"rounding its rule gives for the exact coefficient or "
                    f"threshold (the polynomials planned at rho = pi/4 (1 + "
                    f"the reduction's computed overshoot), re-derived from "
                    f"the enclosure of pi), the reduction's words the clean "
                    f"reduction's, the integers from the IEEE fields")
                continue
            lines.append(
                f"{name} {fmt.name}: G = {m['G']}, plan S "
                f"{(m['KS'], m['DS'])}, C {(m['KC'], m['DC'])}: {n_const} "
                f"derived constants in {len(attrs)} fragments, each the "
                f"rounding its rule gives for the exact coefficient or "
                f"threshold, the reduction's words the clean reduction's, the "
                f"integers from the IEEE fields")
    return lines, findings


# ---- the module as a program ------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="python -m cft_golden.mathlib",
        description="The math library's golden generator: the fragments of "
                    + ", ".join(NAMES) + ", the trigonometric reduction "
                    "(reduction) and sin, cos and tan (trig).")
    ap.add_argument("--check", action="store_true",
                    help="re-derive every constant the built fragments "
                         "hold, in integer arithmetic of its own, and exit "
                         "1 on a difference")
    ap.add_argument("--only", default="",
                    help="a comma-separated list of routines, and the words "
                         "reduction, reduction-tw (fp32's triple-word "
                         "reduction, which prints its own line only here), "
                         "trig and inv (atan, asin, acos and atan2: its "
                         "lines, too, only here), and inv-tw (the same at "
                         "fp32, the triple word: atan, parcel M4F1; its "
                         "lines, too, only here), pow (pow and powr: its "
                         "lines, too, only here) and pow-n (pown, rootn and "
                         "compound, at the n list: its lines, too, only "
                         "here), to check or list "
                         "(default: all, the reduction and trig checked but "
                         "not listed, inv checked and its differences "
                         "printed), and pow-tw (the five at fp32, the "
                         "triple word: pow and powr parcel M3F1's, pown and "
                         "rootn parcel M3F2's, compound parcel M3F3's; its "
                         "lines, too, only here)")
    args = ap.parse_args(argv)
    only = tuple(n for n in args.only.split(",") if n)
    for n in only:
        if n not in NAMES and n not in ("reduction", "reduction-tw", "trig",
                                        "inv", "inv-tw", "pow", "pow-n", "pow-tw"):
            ap.error(f"--only {n!r}: one of {', '.join(NAMES)}, reduction, "
                     f"reduction-tw, trig, inv, inv-tw, pow, pow-n, pow-tw")
    names = tuple(n for n in only if n in NAMES) or (() if only else NAMES)
    reduction = not only or "reduction" in only
    reduction_tw = not only or "reduction-tw" in only
    trig = not only or "trig" in only
    inv = not only or "inv" in only
    inv_tw = not only or "inv-tw" in only
    pow_ = not only or "pow" in only
    pow_n_ = not only or "pow-n" in only
    pow_tw = not only or "pow-tw" in only
    if args.check:
        failed = False
        if names:
            lines, findings = check_constants(formats=FORMATS, names=names)
            for ln in lines:
                print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            print(f"mathlib --check: {len(names)} routines, {len(FORMATS)} "
                  f"formats, {len(findings)} differences")
            failed = bool(findings)
        if reduction:
            lines, findings = check_reduction_constants()
            for ln in lines:
                print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            print(f"mathlib --check (reduction): {len(lines)} formats, "
                  f"{len(findings)} differences")
            failed = failed or bool(findings)
        if reduction_tw:
            # parcel M2F1: fp32's triple word. The default run prints only its
            # differences: the output above and below is pinned line for line
            # by two tests (test_mathlib_trig.py's and test_mathlib_
            # reduction.py's), so a line of its own is `--only reduction-tw`
            lines, findings = check_reduction_tw_constants()
            if "reduction-tw" in only:
                for ln in lines:
                    print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            if "reduction-tw" in only:
                print(f"mathlib --check (reduction, triple word): "
                      f"{len(lines)} formats, {len(findings)} differences")
            failed = failed or bool(findings)
        if trig:
            lines, findings = check_trig_constants()
            for ln in lines:
                print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            print(f"mathlib --check (trig): {len(TRIG_NAMES)} routines, "
                  f"{len(TRIG_FORMATS)} formats, "
                  f"{len(findings)} differences")
            failed = failed or bool(findings)
        if inv:
            # parcel M4G1: atan (and, as they are built, asin, acos and
            # atan2). The default run prints only its differences: every
            # other line of the default --check is pinned, so the lines are
            # `--only inv`'s
            lines, findings = check_inv_constants()
            if "inv" in only:
                for ln in lines:
                    print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            if "inv" in only:
                print(f"mathlib --check (inv): {len(_INV_BUILDERS)} routines, "
                      f"{len(_INV_DW_FORMATS)} formats, "
                      f"{len(findings)} differences")
            failed = failed or bool(findings)
        if inv_tw:
            # parcel M4F1: fp32's triple word. As reduction-tw and inv above,
            # the default run prints only its differences
            lines, findings = _check_inv_tw_constants()
            if "inv-tw" in only:
                for ln in lines:
                    print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            if "inv-tw" in only:
                print(f"mathlib --check (inv, triple word): "
                      f"{len(_INV_TW_BUILDERS)} routines, 1 format, "
                      f"{len(findings)} differences")
            failed = failed or bool(findings)
        if pow_:
            # parcel M3G1: pow and powr (and, as they are built, pown, rootn
            # and compound). As inv above, the default run prints only its
            # differences: the lines are `--only pow`'s
            lines, findings = check_pow_constants()
            if "pow" in only:
                for ln in lines:
                    print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            if "pow" in only:
                print(f"mathlib --check (pow): {len(_POW_BUILDERS)} routines, "
                      f"{len(POW_FORMATS)} formats, "
                      f"{len(findings)} differences")
            failed = failed or bool(findings)
        if pow_n_:
            # parcel M3G2: pown, rootn and compound at the n list. As pow
            # above, the default run prints only its differences
            lines, findings = check_pow_n_constants()
            if "pow-n" in only:
                for ln in lines:
                    print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            if "pow-n" in only:
                print(f"mathlib --check (pow, integer operand): "
                      f"{len(_POW_N_BUILDERS)} routines, "
                      f"{len(POW_FORMATS)} formats, "
                      f"{len(findings)} differences")
            failed = failed or bool(findings)
        if pow_tw:
            # parcel M3F2: pown and rootn at fp32, the integer operand: its
            # own lines and count line BEFORE pow-tw's, so that pow-tw's last line
            # (a test pins it) and its lines stay as they were
            lines, findings = check_pow_tw_n_constants()
            if "pow-tw" in only:
                for ln in lines:
                    print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            if "pow-tw" in only:
                print(f"mathlib --check (pow, triple word, integer operand): "
                      f"{len(_POW_TW_N_BUILDERS)} routines, 1 format, "
                      f"{len(findings)} differences")
            failed = failed or bool(findings)
            # parcel M3F3: compound at fp32, its own block after M3F2's and
            # before pow-tw's, whose count line stays the last
            lines, findings = check_pow_tw_c_constants()
            if "pow-tw" in only:
                for ln in lines:
                    print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            if "pow-tw" in only:
                print(f"mathlib --check (pow, triple word, compound): "
                      f"{len(_POW_TW_C_BUILDERS)} routines, 1 format, "
                      f"{len(findings)} differences")
            failed = failed or bool(findings)
            # parcel M3F1: fp32's triple word. As inv-tw above, the default
            # run prints only its differences: every other line of it is the
            # base's, byte for byte
            lines, findings = check_pow_tw_constants()
            if "pow-tw" in only:
                for ln in lines:
                    print(ln)
            for fd in findings:
                print("DIFFERENCE:", fd)
            if "pow-tw" in only:
                print(f"mathlib --check (pow, triple word): "
                      f"{len(_POW_TW_BUILDERS)} routines, 1 format, "
                      f"{len(findings)} differences")
            failed = failed or bool(findings)
        return 1 if failed else 0
    if names:
        print(f"{'routine':8s} {'format':6s} {'rnd':4s} {'insns':>6s} "
              f"{'words':>6s} {'live':>5s}  cap")
    for name in names:
        for fmt in FORMATS:
            for rnd in sf.RND_MODES:
                f = fragment(name, fmt, rnd)
                print(f"{name:8s} {fmt.name:6s} {sf.RND_NAMES[rnd]:4s} "
                      f"{len(f):6d} {len(f.words):6d} {f.live_max():5d}  "
                      f"{LIVE_CAP[fmt.name]}")
    if "reduction" in only:
        for fmt in (FP64, FP128, FP256):
            b = build_reduction(fmt)
            P = b.meta["reduction"]
            by = {}
            for ph in b.phase_of:
                by[ph] = by.get(ph, 0) + 1
            print(f"reduction {fmt.name}: G = {P.G}, b = {P.b}, L = {P.L}, "
                  f"{P.K} words, {len(b.body)} instructions by phase {by}")
    if "reduction-tw" in only:
        b = build_reduction(FP32)
        P = b.meta["reduction"]
        by = {}
        for ph in b.phase_of:
            by[ph] = by.get(ph, 0) + 1
        print(f"reduction fp32 (triple word): G = {P.G}, b = {P.b}, "
              f"L = {P.L}, {P.K} words, {len(b.body)} instructions by "
              f"phase {by}")
    if "pow" in only:
        print(f"{'routine':8s} {'format':6s} {'rnd':4s} {'insns':>6s} "
              f"{'words':>6s} {'live':>5s}  cap")
        for name in _POW_BUILDERS:
            for fmt in POW_FORMATS:
                for rnd in sf.RND_MODES:
                    f = fragment(name, fmt, rnd)
                    print(f"{name:8s} {fmt.name:6s} {sf.RND_NAMES[rnd]:4s} "
                          f"{len(f):6d} {len(f.words):6d} {f.live_max():5d}  "
                          f"{POW_LIVE_CAP[name][fmt.name]}")
    if "pow-n" in only:
        # parcel M3G2: the integer operand's three at the n list
        print(f"{'routine':8s} {'format':6s} {'rnd':4s} {'n':>20s} "
              f"{'insns':>6s} {'words':>6s} {'live':>5s}  cap")
        for name in _POW_N_BUILDERS:
            for fmt in POW_FORMATS:
                for n in pow_check_ns(name, fmt):
                    for rnd in pow_check_attrs(fmt, n):
                        f = fragment(name, fmt, rnd, n)
                        print(f"{name:8s} {fmt.name:6s} "
                              f"{sf.RND_NAMES[rnd]:4s} {n:20d} {len(f):6d} "
                              f"{len(f.words):6d} {f.live_max():5d}  "
                              f"{POW_LIVE_CAP[name][fmt.name]}")
    if "pow-tw" in only:
        print(f"{'routine':8s} {'format':6s} {'rnd':4s} {'insns':>6s} "
              f"{'words':>6s} {'live':>5s}  cap")
        for name in _POW_TW_BUILDERS:
            for rnd in sf.RND_MODES:
                f = fragment(name, FP32, rnd)
                print(f"{name:8s} {'fp32':6s} {sf.RND_NAMES[rnd]:4s} "
                      f"{len(f):6d} {len(f.words):6d} {f.live_max():5d}  "
                      f"{POW_LIVE_CAP[name]['fp32']}")
        # parcel M3F2: pown and rootn at fp32, with the n each is built at
        print(f"{'routine':8s} {'format':6s} {'rnd':4s} {'insns':>6s} "
              f"{'words':>6s} {'live':>5s}  cap  {'n':>20s}")
        for name in _POW_TW_N_BUILDERS:
            for n in _POW_TW_N_CHECK_NS:
                if name == "rootn" and n == 2 ** 62 + 2 ** 37 + 1:
                    continue
                for rnd in sf.RND_MODES:
                    f = fragment(name, FP32, rnd, n)
                    print(f"{name:8s} {'fp32':6s} {sf.RND_NAMES[rnd]:4s} "
                          f"{len(f):6d} {len(f.words):6d} {f.live_max():5d}  "
                          f"{POW_LIVE_CAP[name]['fp32']:3d}  {n:20d}")
        # parcel M3F3: compound at fp32, with the n it is built at
        for name in _POW_TW_C_BUILDERS:
            for n in _POW_TW_C_CHECK_NS:
                for rnd in sf.RND_MODES:
                    f = fragment(name, FP32, rnd, n)
                    print(f"{name:8s} {'fp32':6s} {sf.RND_NAMES[rnd]:4s} "
                          f"{len(f):6d} {len(f.words):6d} {f.live_max():5d}  "
                          f"{POW_LIVE_CAP[name]['fp32']:3d}  {n:20d}")
    if "trig" in only:
        print(f"{'routine':8s} {'format':6s} {'rnd':4s} {'insns':>6s} "
              f"{'words':>6s} {'live':>5s}  cap")
        for name in TRIG_NAMES:
            for fmt in TRIG_FORMATS:
                for rnd in sf.RND_MODES:
                    f = fragment(name, fmt, rnd)
                    print(f"{name:8s} {fmt.name:6s} {sf.RND_NAMES[rnd]:4s} "
                          f"{len(f):6d} {len(f.words):6d} {f.live_max():5d}  "
                          f"{TRIG_LIVE_CAP[name][fmt.name]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
