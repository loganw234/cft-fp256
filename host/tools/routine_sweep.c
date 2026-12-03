/* Copyright 2026 Logan W.
 * SPDX-License-Identifier: Apache-2.0
 *
 * routine-sweep - every argument of a routine, by name, run through libcft as the compiled program and compared in bits and
 * flags with MPFR (parcel M4X, 2026-11-09). Fp32's bound has no budget (docs/ROADMAP.md, Logan's answer 3 on M4's study): its
 * evidence is the box's samples and an exhaustive sweep of the 2^32 arguments of each function. This is the tool that sweeps,
 * in the soaks' form (host/tools/divsqrt_soak.c): a slice [lo, hi) of the encodings, a verdict line, the first sixteen
 * disagreements shown, the backend chosen by CFT_SOAK_ARTIFACT (unset: the software backend, which is the CPU fallback), so that
 * the card can run it slice by slice.
 *
 *   routine-sweep <op> <lo> <hi> <rne|rtz|rdn|rup|rmm|all>
 *   routine-sweep oracle <op> <rne|rtz|rdn|rup|rmm>      hex lanes on stdin, "lane result flags" a line each out; no device, no image
 *   routine-sweep list                                   the eighteen, each with its images found or `no image` (pown, rootn and compound: a row for each n found)
 *   routine-sweep rule atan2-f32-x<8 hex digits>         hex y lanes on stdin, "lane none|must|band" a line each out: atan2's rule's class of each (below)
 *   routine-sweep exact <pow, powr, pown, rootn or compound op>   hex swept lanes on stdin, "lane none|exact|inlane" a line each out: the exact family's class (below)
 *
 * op is <name>-f32 for exp, exp2, expm1, log, log2, log1p, sin, cos, tan, atan, asin and acos, and atan2-f32-x<8 hex digits> for
 * atan2 with x fixed and y swept (r0 the lanes' y, r1 the fixed x). The pow family (parcel M3X2): pow-f32-x<8 hex digits> and powr-f32-x<8 hex digits>
 * fix x and sweep y (stream a holds the fixed x, stream b the swept lanes), pow-f32-y<8 hex digits> and powr-f32-y<8 hex digits> fix y and sweep x
 * (stream a the swept lanes, stream b the fixed y); exactly one of -x and -y, which for atan2 keeps its meaning (atan2's fixed second operand) and no
 * other op takes. pown-f32-n<token>, rootn-f32-n<token> and compound-f32-n<token> sweep x for a fixed integer n, the token decimal with an m for a
 * minus (n3, nm3, n17, n2147483647, nm9223372036854775808); an n beyond int64 or this host's long (32 bits on Windows) is exit 2, naming it, and rootn's
 * n = 0 is refused. In every verdict line `a=` is the SWEPT lane, whichever stream it is in. Any op may end -d<8 hex digits>, the first 32 bits of the
 * sha256 of the five attributes' image and bank bytes, rne to rmm (image then bank, each attribute): a digest that is not the
 * images' is exit 2, which is how a slice is tied to the fragment it ran. [lo, hi) is 0 <= lo < hi <= 2^32, decimal or 0x; a
 * slice is any part of the space and a run keeps no state.
 *
 * THE IMAGES are the compiled shape of the routine's fragment (python/tests/mathlib_harness.r24_program), written by
 * host/tools/gen_sweep_images.py as <name>-fp32-<attr>.cftp (the program), .bank (its constants) and .marks (the lanes that must
 * mark, one hex word a line; empty for pow, powr, pown, rootn and compound, whose marks are the exact family's, below). The stem of pown, rootn and
 * compound is <name>-n<token>, one set a n; `list` looks for the seven n of NLIST. They are read from CFT_SWEEP_IMAGES, else from sweep-images/ beside the binary. A missing or
 * unreadable file, a load the device refuses, or a bank that is not the program's n_consts words is exit 2, naming the file and
 * cft_last_error(). Atan, asin, acos and atan2 have an image only once parcels M4F1 and M4F2 are merged.
 *
 * A CALL is L lanes (16384, -DLANES=n at build, CFT_SWEEP_LANES at run), consecutive encodings in stream a and, for atan2, x in
 * stream b: one cft_program_run_ex a call, with lane_flags, counts, flags_out and bus_out all asked for. Each lane is judged
 * against ieee_tfn_oracle (host/tools/mpfr_tfn.h, mpfr-check's own):
 *   unmarked   its bits are the oracle's (a NaN is the canonical quiet NaN, 0x7fc00000, which MPFR compares only as a class and
 *              the contract's row fixes, so it is checked here) and its byte's [4:0] are the oracle's flags;
 *   marked     (byte bit 7: R24's mark, a lane whose last bit the routine's own test could not decide, to be replayed) counted,
 *              and its guess compared in value and flags. A wrong guess is counted and named and does NOT fail the slice: the
 *              replay decides a marked lane;
 *   a lane on the image's .marks list that is not marked is a flag mismatch, named; a mark not on the list is counted as "off
 *   the list", named, and fails nothing - the first sweeps are what find them.
 *
 * THE RULE, for an atan2 op: the lanes the routine marks as a RANGE, whatever a list holds. A lane is classed from y and the fixed x by exact
 * arithmetic (rule_setup_x below, which cites the constants' sources) as must mark (x's sign bit clear, |y| < x, t = |y / x| under lo), band (lo <=
 * t < hi, where the seed decides, so a mark there is neither required nor forbidden) or neither. A marked lane in the rule is counted in the rule,
 * not off the list; "off the list" is then a mark neither listed nor in the rule; an UNMARKED must-mark lane is a flag mismatch, as one on the list
 * is, and fails the slice. After the marks line comes
 *     <op> <mode>: R in the rule (must mark P, band B), Q must-mark lanes not marked
 * and a MARK line in the rule ends " (in the rule: must mark)" or " (in the rule: band)". No other op prints these.
 * THE EXACT FAMILY, for pow, powr, pown, rootn and compound ops and no other op: the routine marks by design a lane whose true result is exact (at most
 * p + 1 = 25 significant bits: a point or a midpoint of the grid), except where it decides in-lane (a power of two x at an integer exponent, y = 1, n = 0
 * and 1: docs/studies/M3-pow.md 2.7, question 4 (a)). exact_class below says which; a marked lane of the family is counted in
 * the line that follows the marks line
 *     <op> <mode>: X marked on an exact lane
 * and not as "off the list", and its MARK line ends " (exact lane)" (these have a budget of sixteen of their own, so that a slice of thousands of them does
 * not hide an off-list mark); a mark on a lane that is not the family, or that golden decides in-lane, is "off the list", as for any op. An unmarked exact
 * lane is judged as any unmarked lane: nothing "must mark".
 * Each call is held as mathlib_harness.check_r24 holds one: the OR of the bytes' [4:0] is flags_out; STATUS[6] is set exactly
 * when a byte's bit 7 is; no byte has [6:5]; every count is 1; STATUS has no other bit. A failure is a flag mismatch, named by
 * the call's range.
 *
 * THE WORD all runs the five attributes in one job: the five images loaded once, each call run five times, and each lane
 * evaluated once. The fast path is y = f(x) truncated to p + 1 bits by RNDZ with its ternary t at MPFR's widest exponents (the
 * construction rmm_round already rests on): where y is a number, t is not zero, MPFR's overflow and underflow flags are clear and
 * 2^-125 <= |y| < 2^127, every attribute's answer follows from y's last kept bit and its sign, the flags are exactly inexact, and
 * no tie is possible. Every other lane (every exact, special, subnormal or overflowing one) takes ieee_tfn_oracle under each
 * attribute. CFT_SWEEP_ORACLE_CHECK=N (4096 by default; 1 checks every lane; encodings that are multiples of N, so slices
 * compose) runs ieee_tfn_oracle beside the fast path, and a difference is a value mismatch named ORACLE.
 *
 * Output. stdout: the verdict, which hw/card_stress_lib.py's SOAK_LINE matches and no other line does,
 *     <op> <mode>: N cases, V value mismatches, F flag mismatches, E encodings, 0 skipped
 * (E = hi - lo; N = E, or 5 E under all), then
 *     <op> <mode>: M marked (rne a, rtz b, rdn c, rup d, rmm e), O off the list, W guesses wrong     (an attribute not run: -)
 * and the lines "  MISMATCH <mode> a=0x.. lib=0x.. mpfr=0x..", "  FLAGS <mode> a=0x.. lib=0x.. mpfr=0x.." and
 * "  MARK <mode> a=0x.. guess=0x.. right|WRONG", sixteen of each kind at most. stderr: the backend line the soaks print, word
 * for word; "oracle: MPFR <v> with GMP <v>, mpfr_ieee.h's emulation"; "image <name> <attr>: sha256 <image and bank>, I
 * instructions, K words" for each image; and "<op> <mode>: device S s, oracle S s, L lanes a call". Exit 0 when V and F are
 * zero, 1 when not (and after "  library call failed", as the soaks), 2 for a usage, image, open or load failure, with no
 * verdict.
 *
 * Negative controls, after the library computes (CFT_SOAK_SABOTAGE; each must exit 1): =1 flips the low bit of the first
 * unmarked lane's result of every call; =2 flips a flag bit of that lane's byte; =3 clears bit 7 of every byte: the call's
 * STATUS check sees that wherever a lane was marked, and a cleared lane is then judged as unmarked, so one on the image's
 * .marks list is also a flag mismatch and one whose guess was wrong a value mismatch (in a slice with no marked lane it does
 * nothing, and says so on stderr).
 */
#if !defined(_WIN32) && !defined(_POSIX_C_SOURCE)
#  define _POSIX_C_SOURCE 200112L
#endif
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <string.h>
#include <time.h>
#ifdef _WIN32
#  include <windows.h>
#  include <io.h>
#else
#  include <unistd.h>
#  include <poll.h>
#endif

#include <gmp.h>
#include <mpfr.h>

#include "../include/cft.h"

#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#pragma GCC diagnostic ignored "-Wunused-variable"
#pragma GCC diagnostic ignored "-Wunused-const-variable"
#include "mpfr_tfn.h"
#pragma GCC diagnostic pop

#ifndef LANES
#define LANES 16384
#endif
#define MAXLANES (1u << 24)
#define SHOW 16

static const fdesc F32 = { "fp32", CFT_FP32, 8, 23, 24, 127, -126, 4 };
#define QNAN32 0x7fc00000u

/* kind: how an op word fixes the operands. K_UNARY: x swept, nothing fixed. K_ATAN2: the first operand y swept and the second x fixed (-x).
 * K_POW: pow and powr, either y swept for a fixed x (-x) or x swept for a fixed y (-y). K_NKEY: pown, rootn, compound, x swept for a fixed
 * integer n (-n<token>), whose images are one set a n. */
enum { K_UNARY, K_ATAN2, K_POW, K_NKEY };
typedef struct { const char *name; int fn; int kind; } rtn;
#define NRTN 18
static const rtn RTNS[NRTN] = {
    { "exp", TF_EXP, K_UNARY }, { "exp2", TF_EXP2, K_UNARY }, { "expm1", TF_EXPM1, K_UNARY }, { "log", TF_LOG, K_UNARY },
    { "log2", TF_LOG2, K_UNARY }, { "log1p", TF_LOG1P, K_UNARY }, { "sin", TF_SIN, K_UNARY }, { "cos", TF_COS, K_UNARY },
    { "tan", TF_TAN, K_UNARY }, { "atan", TF_ATAN, K_UNARY }, { "asin", TF_ASIN, K_UNARY }, { "acos", TF_ACOS, K_UNARY },
    { "atan2", TF_ATAN2, K_ATAN2 },
    { "pow", TF_POW, K_POW }, { "powr", TF_POWR, K_POW },
    { "pown", TF_POWN, K_NKEY }, { "rootn", TF_ROOTN, K_NKEY }, { "compound", TF_COMPOUND, K_NKEY },
};
/* The n the images of pown, rootn and compound are built for, in the generator's order: gen_sweep_images.py's N_LIST is the other copy
 * (hw/test_routine_sweep.py holds the two equal). `list` looks for these and no others. */
#define NNLIST 7
static const int64_t NLIST[NNLIST] = { 2, -2, 3, -3, 17, 2147483647, INT64_MIN };
static const struct { const char *name; mpfr_rnd_t mr; int rmm; } ATT[5] = {
    { "rne", MPFR_RNDN, 0 }, { "rtz", MPFR_RNDZ, 0 }, { "rdn", MPFR_RNDD, 0 }, { "rup", MPFR_RNDU, 0 },
    { "rmm", MPFR_RNDN, 1 },
};

static cft_device *dev;
static uint64_t cases, vmis, fmis, nmarked[5], off_list, wrong_guess;
static uint64_t in_must, in_band, must_unmarked;   /* atan2: marks in the rule's must-mark range and band; must-mark lanes left unmarked */
static uint64_t exact_marked;             /* the pow family: marks on a lane of the exact family (exact_class 1), counted apart from "off the list" */
static int shown_m, shown_f, shown_k, shown_e;
static int sabotage;                       /* 0, or CFT_SOAK_SABOTAGE's 1, 2 or 3 */
static uint64_t sab3_cleared;              /* sabotage 3: the marks it cleared */
static double t_device, t_oracle_s;

/* ---- time ---------------------------------------------------------- */
static double now_s(void)
{
#ifdef _WIN32
    LARGE_INTEGER f, t;
    QueryPerformanceFrequency(&f);
    QueryPerformanceCounter(&t);
    return (double)t.QuadPart / (double)f.QuadPart;
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + 1e-9 * (double)ts.tv_nsec;
#endif
}

/* ---- what the tool was doing (parcel M3Q) ------------------------------
 * A slice that the driver stops for want of time says nothing of why: the times are printed once, at the end. Two lines on stderr say it,
 * and hw/card_stress_lib.py's ROUTINE_PROGRESS_LINE and ROUTINE_STOP_LINE read them (a log without either is read as before):
 *     routine-sweep progress: t=T s: D of N encodings, device S s, oracle S s
 *       at most every CFT_SWEEP_PROGRESS_S seconds (15 by default; 0 for none), after a call's oracle. T is the seconds since the tool
 *       began (image loading and the device's open included), D the encodings whose oracle has finished.
 *     routine-sweep stopped by TERM: in a device call|in the oracle|between calls at t=T s: D of N encodings, device S s, oracle S s,
 *       in this phase P s
 *       from a SIGTERM handler (the driver's `timeout` sends it on POSIX), which only calls write, clock_gettime, poll (the test hold only), signal and raise (all on POSIX's async-signal-safe list) and
 *       reads the globals below: the phase and the second it began are set by the one thread that runs the slice. The seconds of the
 *       phase in flight are added to its side's, so the split is the tool's at the stop. A device call that stays stuck shows as a
 *       device call whose P grows. GNU timeout sends TERM twice, to the child and then, about 0.1 ms later, to its group, so on POSIX the
 *       handler is installed with sigaction, TERM in its own mask and neither SA_RESETHAND nor SA_NODEFER: the second TERM stays pending
 *       until the line is written, and the handler then ends the tool by the default TERM (timeout's rc 124). With glibc's signal() under
 *       -std=c99 (System V: SA_RESETHAND|SA_NODEFER) the second TERM killed the tool before its write, and the line was lost on the card
 *       (measured by the lead, 2026-12-03). A TERM that cannot interrupt the call (an uninterruptible wait) still prints nothing, and the
 *       last progress line is all there is. Windows has no TERM to deliver (the driver ends the process), so there the progress line is
 *       what a log holds. A progress line is written between calls, so a stuck call writes none: its age shows.
 *     CFT_SWEEP_STALL=device:S or oracle:S makes the first call's device phase (or its oracle) wait S seconds: a hook for the tests of these lines.
 *     CFT_SWEEP_TERM_HOLD=S makes the handler wait S seconds (poll, async-signal-safe) before its write, so a test can send the
 *       second TERM while the first is being handled; off when unset, and nothing on Windows. */
static volatile int ph_now;                /* 0 between calls, 1 a device call, 2 the oracle */
static volatile double ph_t0;              /* now_s() when that phase began */
static volatile uint64_t ph_done, ph_total;   /* encodings whose oracle has finished; the slice's size */
static double t_prog_start, t_prog_last, prog_every = 15.0;
static int stall_ph;                       /* CFT_SWEEP_STALL=device:S or oracle:S: the first call (or first call's oracle) waits S seconds, for the tests of the stop line */
static double stall_s;
static volatile double term_hold_s;       /* CFT_SWEEP_TERM_HOLD=S: the handler waits S seconds before it writes (tests only) */

static void stall_if(int ph)               /* only where the slice stands in phase ph, once */
{
    double t_end;
    if (stall_ph != ph)
        return;
    stall_ph = 0;
    t_end = now_s() + stall_s;
    while (now_s() < t_end) {
#ifdef _WIN32
        Sleep(20);
#else
        struct timespec ts = { 0, 20 * 1000 * 1000 };
        nanosleep(&ts, NULL);
#endif
    }
}

static size_t sig_str(char *p, const char *s)
{
    size_t n = 0;
    while (s[n]) { p[n] = s[n]; n++; }
    return n;
}

static size_t sig_u(char *p, uint64_t v)
{
    char t[24];
    size_t n = 0, k = 0;
    do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) p[k++] = t[--n];
    return k;
}

static size_t sig_s(char *p, double s)           /* seconds to a tenth, without printf */
{
    uint64_t ms = (uint64_t)(s * 10.0 + 0.5);
    size_t k = sig_u(p, ms / 10);
    p[k++] = '.';
    p[k++] = (char)('0' + ms % 10);
    return k;
}

static void on_term(int sig)
{
    char b[300];
    size_t n = 0;
    double t = now_s();
    int ph = ph_now;
    double in = ph ? t - ph_t0 : 0.0, dv = t_device, orc = t_oracle_s;
    (void)sig;
#ifndef _WIN32
    if (term_hold_s > 0.0) {               /* test hook: poll is on POSIX's async-signal-safe list (nanosleep is not); a second TERM is held off by the mask, so it cannot cut this short */
        double t_end = t + term_hold_s;
        while (now_s() < t_end) {
            poll(NULL, 0, 20);
        }
    }
#endif
    if (in < 0.0) in = 0.0;
    if (ph == 1) dv += in; else if (ph == 2) orc += in;
    n += sig_str(b + n, "routine-sweep stopped by TERM: ");
    n += sig_str(b + n, ph == 1 ? "in a device call" : ph == 2 ? "in the oracle" : "between calls");
    n += sig_str(b + n, " at t=");
    n += sig_s(b + n, t - t_prog_start);
    n += sig_str(b + n, " s: ");
    n += sig_u(b + n, ph_done);
    n += sig_str(b + n, " of ");
    n += sig_u(b + n, ph_total);
    n += sig_str(b + n, " encodings, device ");
    n += sig_s(b + n, dv);
    n += sig_str(b + n, " s, oracle ");
    n += sig_s(b + n, orc);
    n += sig_str(b + n, " s, in this phase ");
    n += sig_s(b + n, in);
    n += sig_str(b + n, " s\n");
#ifdef _WIN32
    (void)_write(2, b, (unsigned)n);
#else
    if (write(2, b, n) < 0) { /* nothing to do about it */ }
#endif
    signal(SIGTERM, SIG_DFL);
    raise(SIGTERM);
}

static void progress_line(void)
{
    double t = now_s();
    if (prog_every <= 0.0 || t - t_prog_last < prog_every)
        return;
    t_prog_last = t;
    fprintf(stderr, "routine-sweep progress: t=%.1f s: %llu of %llu encodings, device %.1f s, oracle %.1f s\n", t - t_prog_start,
            (unsigned long long)ph_done, (unsigned long long)ph_total, t_device, t_oracle_s);
}

/* ---- parsing ------------------------------------------------------- */

static int hexval(int c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

/* A non-negative number, decimal or 0x hex, the whole string, no sign, no space, no overflow of 64 bits. */
static int parse_u64(const char *s, uint64_t *out)
{
    uint64_t v = 0;
    unsigned base = 10;
    if (!s || !*s)
        return 0;
    if (s[0] == '0' && (s[1] == 'x' || s[1] == 'X')) {
        base = 16;
        s += 2;
        if (!*s)
            return 0;
    }
    for (; *s; s++) {
        int d = hexval((unsigned char)*s);
        if (d < 0 || (unsigned)d >= base)
            return 0;
        if (v > (UINT64_MAX - (uint64_t)d) / base)
            return 0;
        v = v * base + (uint64_t)d;
    }
    *out = v;
    return 1;
}

/* Exactly eight hex digits. */
static int parse_hex8(const char *s, uint32_t *out)
{
    uint32_t v = 0;
    int i;
    for (i = 0; i < 8; i++) {
        int d = hexval((unsigned char)s[i]);
        if (d < 0)
            return 0;
        v = (v << 4) | (uint32_t)d;
    }
    if (s[8])
        return 0;
    *out = v;
    return 1;
}

typedef struct {
    int ri;
    int has_x; uint32_t x;                 /* -x: atan2's fixed second operand, or pow's and powr's fixed x (y swept) */
    int has_y; uint32_t y;                 /* -y: pow's and powr's fixed y (x swept) */
    int has_n; long n; char ntok[24];      /* -n: the n of pown, rootn and compound; ntok its canonical token (n3 is "3", n-3 is "m3") */
    int has_d; uint32_t d;
} opspec;

/* n as the op word's token: the decimal digits, an `m` for a minus. */
static void ntoken(int64_t n, char *out, size_t cap)
{
    uint64_t u = n < 0 ? (uint64_t)0 - (uint64_t)n : (uint64_t)n;
    snprintf(out, cap, "%s%llu", n < 0 ? "m" : "", (unsigned long long)u);
}

/* The n token (after the `n`): `m`? then decimal digits, no leading zero, no `m0`; it must fit int64 and then this host's long. */
static int parse_ntoken(const char *t, size_t len, long *out, const char **why)
{
    uint64_t v = 0;
    size_t i = 0;
    int neg = 0;
    if (len && t[0] == 'm') {
        neg = 1;
        i = 1;
    }
    if (i >= len) {
        *why = "-n takes a decimal integer, m for a minus (n3, nm3, n17, n2147483647, nm9223372036854775808)";
        return 0;
    }
    if (t[i] == '0' && (len - i > 1 || neg)) {
        *why = "the n token is canonical: no leading zero, and no m0 (n0 is zero)";
        return 0;
    }
    for (; i < len; i++) {
        unsigned d;
        if (t[i] < '0' || t[i] > '9') {
            *why = "-n takes a decimal integer, m for a minus (n3, nm3, n17, n2147483647, nm9223372036854775808)";
            return 0;
        }
        d = (unsigned)(t[i] - '0');
        if (v > (UINT64_MAX - d) / 10) {
            *why = "n does not fit int64";
            return 0;
        }
        v = v * 10 + d;
    }
    if (neg ? v > ((uint64_t)1 << 63) : v > (((uint64_t)1 << 63) - 1)) {
        *why = "n does not fit int64";
        return 0;
    }
    {
        int64_t n64 = neg ? (int64_t)((uint64_t)0 - v) : (int64_t)v;
        if ((int64_t)(long)n64 != n64) {
            *why = "n does not fit this host's long (MPFR's integer operand: 32 bits on Windows; the sweeps run on Linux, where it is 64)";
            return 0;
        }
        *out = (long)n64;
    }
    return 1;
}

/* <name>-f32 then, by the name's kind, -x<8 hex> (atan2; pow and powr with y swept), -y<8 hex> (pow and powr, x swept) or -n<token> (pown, rootn,
 * compound), then -d<8 hex> for any. 0 and a message on failure. */
static int parse_op(const char *s, opspec *o, const char **why)
{
    size_t k, nl;
    const char *rest = NULL;
    int kind, fixed = 0;
    memset(o, 0, sizeof *o);
    o->ri = -1;
    for (k = 0; k < NRTN; k++) {
        nl = strlen(RTNS[k].name);
        if (!strncmp(s, RTNS[k].name, nl) && !strncmp(s + nl, "-f32", 4) &&
            (s[nl + 4] == 0 || s[nl + 4] == '-')) {
            o->ri = (int)k;
            rest = s + nl + 4;
            break;
        }
    }
    if (o->ri < 0) {
        *why = "unknown op (the eighteen are exp exp2 expm1 log log2 log1p sin cos tan atan asin acos atan2 pow powr pown rootn compound, "
               "each as <name>-f32 and the suffix its kind takes)";
        return 0;
    }
    kind = RTNS[o->ri].kind;
    /* walk the suffixes by hand: one of -x -y -n, then -d */
    while (*rest) {
        char buf[9];
        uint32_t v;
        int c = rest[0] == '-' ? rest[1] : 0;
        if (c != 'x' && c != 'y' && c != 'n' && c != 'd') {
            *why = "bad suffix (after <name>-f32 only -x<8 hex digits>, -y<8 hex digits>, -n<integer> and -d<8 hex digits> may follow)";
            return 0;
        }
        if (c == 'n') {
            size_t len = 0;
            const char *t = rest + 2;
            while (t[len] && t[len] != '-')
                len++;
            if (o->has_d || fixed) {
                *why = fixed ? "an op word fixes one operand: -x, -y or -n is given once, before -d" : "-n is given before -d";
                return 0;
            }
            if (kind != K_NKEY) {
                *why = "only pown, rootn and compound take -n";
                return 0;
            }
            if (!parse_ntoken(t, len, &o->n, why))
                return 0;
            memcpy(o->ntok, t, len);
            o->ntok[len] = 0;
            o->has_n = 1;
            fixed = 1;
            rest = t + len;
            continue;
        }
        if (strlen(rest) < 10) {
            *why = "a -x, -y or -d word is exactly eight hex digits";
            return 0;
        }
        memcpy(buf, rest + 2, 8);
        buf[8] = 0;
        if (!parse_hex8(buf, &v)) {
            *why = "a -x, -y or -d word is exactly eight hex digits";
            return 0;
        }
        if (c == 'd') {
            if (o->has_d) {
                *why = "-d is given once";
                return 0;
            }
            o->has_d = 1;
            o->d = v;
        } else {
            if (o->has_d || fixed) {
                *why = fixed ? "an op word fixes one operand: exactly one of -x and -y for pow and powr, -x for atan2, -n for pown, rootn and "
                               "compound, given once and before -d"
                             : "-x and -y are given before -d";
                return 0;
            }
            if (c == 'x' ? (kind != K_ATAN2 && kind != K_POW) : kind != K_POW) {
                *why = c == 'x' ? "only atan2 (the fixed second operand of atan2(y, x)) and pow and powr (x fixed, y swept) take -x"
                                : "only pow and powr take -y (y fixed, x swept)";
                return 0;
            }
            if (c == 'x') {
                o->has_x = 1;
                o->x = v;
            } else {
                o->has_y = 1;
                o->y = v;
            }
            fixed = 1;
        }
        rest += 10;
    }
    if (kind == K_ATAN2 && !o->has_x) {
        *why = "atan2 takes its fixed x as atan2-f32-x<8 hex digits>";
        return 0;
    }
    if (kind == K_POW && !o->has_x && !o->has_y) {
        *why = "pow and powr take exactly one of -x<8 hex digits> (x fixed, y swept) and -y<8 hex digits> (y fixed, x swept)";
        return 0;
    }
    if (kind == K_NKEY && !o->has_n) {
        *why = "pown, rootn and compound take their n as <name>-f32-n<integer> (nm3 for -3)";
        return 0;
    }
    if (RTNS[o->ri].fn == TF_ROOTN && o->n == 0) {
        *why = "rootn's n = 0 is invalid for every x (a constant the compiler refuses), and there is no sweep of it";
        return 0;
    }
    return 1;
}

static int mode_of(const char *s)
{
    int i;
    for (i = 0; i < 5; i++)
        if (!strcmp(ATT[i].name, s))
            return i;
    return !strcmp(s, "all") ? 5 : -1;
}

/* ---- files --------------------------------------------------------- */

static char imgdir[1024];

static void set_imgdir(const char *argv0)
{
    const char *e = getenv("CFT_SWEEP_IMAGES");
    if (e && *e) {
        snprintf(imgdir, sizeof imgdir, "%s", e);
    } else {
        const char *p = argv0 ? argv0 : "", *last = NULL;
        size_t n;
        for (; *p; p++)
            if (*p == '/' || *p == '\\')
                last = p;
        n = last ? (size_t)(last - argv0) : 0;
        if (n > sizeof imgdir - 20)
            n = sizeof imgdir - 20;
        if (last)
            snprintf(imgdir, sizeof imgdir, "%.*s/sweep-images", (int)n, argv0);
        else
            snprintf(imgdir, sizeof imgdir, "sweep-images");
    }
}

/* the images' stem: <name>, or <name>-n<token> for pown, rootn and compound (one set of five a n) */
static void stem_of(char *buf, size_t n, int ri, const char *ntok)
{
    if (RTNS[ri].kind == K_NKEY)
        snprintf(buf, n, "%s-n%s", RTNS[ri].name, ntok);
    else
        snprintf(buf, n, "%s", RTNS[ri].name);
}

static void path_of(char *buf, size_t n, const char *stem, int m, const char *ext)
{
    snprintf(buf, n, "%s/%s-fp32-%s.%s", imgdir, stem, ATT[m].name, ext);
}

/* 0 and *why filled on failure; the buffer is malloc'd (one spare byte). */
static int read_file(const char *path, uint8_t **buf, size_t *n)
{
    FILE *f = fopen(path, "rb");
    size_t cap = 1 << 14, have = 0;
    uint8_t *b;
    if (!f)
        return 0;
    b = (uint8_t *)malloc(cap);
    if (!b) {
        fclose(f);
        return 0;
    }
    for (;;) {
        size_t got;
        if (have == cap) {
            uint8_t *nb = (uint8_t *)realloc(b, cap * 2);
            if (!nb) {
                free(b);
                fclose(f);
                return 0;
            }
            b = nb;
            cap *= 2;
        }
        got = fread(b + have, 1, cap - have, f);
        have += got;
        if (got == 0)
            break;
    }
    fclose(f);
    *buf = b;
    *n = have;
    return 1;
}

typedef struct {
    uint8_t *img, *bank;
    size_t imgn, bankn;
    uint32_t *marks;
    size_t nmarks;
    char sha[65];
    char ipath[1100], bpath[1100];
    cft_program *prog;
    uint32_t ninsn, nwords;
} image;

static void hex_of(const uint8_t *d, size_t n, char *out)
{
    static const char x[] = "0123456789abcdef";
    size_t i;
    for (i = 0; i < n; i++) {
        out[2 * i] = x[d[i] >> 4];
        out[2 * i + 1] = x[d[i] & 15];
    }
    out[2 * n] = 0;
}

static int cmp_u32(const void *a, const void *b)
{
    uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b;
    return x < y ? -1 : x > y;
}

/* Read the three files of (routine, attribute). 0 and a message on a missing or bad file. */
static int load_files(const char *stem, int m, image *im, char *msg, size_t msgn)
{
    char mpath[1100];
    uint8_t *mk = NULL, *cat;
    size_t mkn = 0, i, line = 1;
    uint32_t v = 0;
    int digits = 0;
    uint8_t d32[32];
    memset(im, 0, sizeof *im);
    path_of(im->ipath, sizeof im->ipath, stem, m, "cftp");
    path_of(im->bpath, sizeof im->bpath, stem, m, "bank");
    path_of(mpath, sizeof mpath, stem, m, "marks");
    if (!read_file(im->ipath, &im->img, &im->imgn)) {
        snprintf(msg, msgn, "cannot read %s", im->ipath);
        return 0;
    }
    if (!read_file(im->bpath, &im->bank, &im->bankn)) {
        snprintf(msg, msgn, "cannot read %s", im->bpath);
        return 0;
    }
    if (!read_file(mpath, &mk, &mkn)) {
        snprintf(msg, msgn, "cannot read %s", mpath);
        return 0;
    }
    im->marks = (uint32_t *)malloc((mkn / 2 + 2) * sizeof(uint32_t));
    for (i = 0; i <= mkn; i++) {
        int c = i < mkn ? mk[i] : '\n';
        if (c == '\n' || c == '\r') {
            if (digits)
                im->marks[im->nmarks++] = v;
            v = 0;
            digits = 0;
            if (c == '\n')
                line++;
        } else if (hexval(c) >= 0 && digits < 8) {
            v = (v << 4) | (uint32_t)hexval(c);
            digits++;
        } else {
            snprintf(msg, msgn, "%s line %lu: not a hex lane", mpath, (unsigned long)line);
            free(mk);
            return 0;
        }
    }
    free(mk);
    qsort(im->marks, im->nmarks, sizeof(uint32_t), cmp_u32);
    cat = (uint8_t *)malloc(im->imgn + im->bankn + 1);
    memcpy(cat, im->img, im->imgn);
    memcpy(cat + im->imgn, im->bank, im->bankn);
    cft_sha256(cat, im->imgn + im->bankn, d32);
    free(cat);
    hex_of(d32, 32, im->sha);
    return 1;
}

/* The first 32 bits of the sha256 of the five attributes' image and bank, rne to rmm. */
static uint32_t digest_of(const image im[5])
{
    size_t tot = 0, at = 0;
    int m;
    uint8_t *cat, d32[32];
    for (m = 0; m < 5; m++)
        tot += im[m].imgn + im[m].bankn;
    cat = (uint8_t *)malloc(tot + 1);
    for (m = 0; m < 5; m++) {
        memcpy(cat + at, im[m].img, im[m].imgn);
        at += im[m].imgn;
        memcpy(cat + at, im[m].bank, im[m].bankn);
        at += im[m].bankn;
    }
    cft_sha256(cat, tot, d32);
    free(cat);
    return ((uint32_t)d32[0] << 24) | ((uint32_t)d32[1] << 16) | ((uint32_t)d32[2] << 8) | d32[3];
}

static void free_image(image *im)
{
    if (im->prog)
        cft_program_free(im->prog);
    free(im->img);
    free(im->bank);
    free(im->marks);
    memset(im, 0, sizeof *im);
}

/* ---- the oracle, as bits ------------------------------------------- */

static mpfr_t o_out, o_chk;                /* precision 24 */

static void put32(uint8_t *b, uint32_t v)
{
    b[0] = (uint8_t)v; b[1] = (uint8_t)(v >> 8); b[2] = (uint8_t)(v >> 16); b[3] = (uint8_t)(v >> 24);
}

/* The exact fp32 value in `v` as its encoding; a NaN is the canonical quiet NaN. A value that is not an fp32 value is an
 * internal error (exit 3), not a mismatch. */
static uint32_t mpfr_to_bits(const mpfr_t v)
{
    float fl;
    uint32_t b;
    if (mpfr_nan_p(v))
        return QNAN32;
    if (mpfr_inf_p(v))
        return mpfr_signbit(v) ? 0xff800000u : 0x7f800000u;
    if (mpfr_zero_p(v))
        return mpfr_signbit(v) ? 0x80000000u : 0u;
    fl = mpfr_get_flt(v, MPFR_RNDN);
    mpfr_set_flt(o_chk, fl, MPFR_RNDN);
    if (!mpfr_equal_p(o_chk, v)) {
        fprintf(stderr, "routine-sweep: internal error: the oracle's value is not an fp32 value\n");
        exit(3);
    }
    memcpy(&b, &fl, 4);
    return b;
}

/* ieee_tfn_oracle for one lane under attribute m: the answer's bits and the contract's flags. */
static void slow_lane(int fn, int m, uint32_t a, uint32_t bx, long nn, uint32_t *bits, uint32_t *flags)
{
    uint8_t ba[4], bb[4];
    put32(ba, a);
    put32(bb, bx);                         /* a unary call passes a real word: tfn_class_flags reads bb */
    ieee_tfn_oracle(&F32, fn, ATT[m].mr, ATT[m].rmm, ba, bb, nn, o_out, flags);
    *bits = mpfr_to_bits(o_out);
}

static mpfr_t j_w;                         /* judge()'s, precision 24 */
static mpfr_t f_a, f_b, f_y;               /* the fast path's: precisions 24, 24, 25 */

/* The fast path (see the header). 1 and the five attributes' bits and flags if the lane is on it, else 0. */
static int fast_lane(int fn, uint32_t a, uint32_t bx, long nn, uint32_t ob[5], uint32_t of[5])
{
    uint8_t ba[4], bb[4];
    cls ca, cb;
    mpfr_exp_t save_emin = mpfr_get_emin(), save_emax = mpfr_get_emax();
    int t, ok, m, sign;
    double d;
    uint64_t db, m52;
    uint32_t m24, guard, E;
    put32(ba, a);
    put32(bb, bx);
    classify(&F32, ba, &ca);
    if (ca.is_nan || ca.is_inf || ca.is_zero)
        return 0;
    if (TFN_NARGS[fn] == 2) {              /* atan2, pow, powr: both operands; the n of pown, rootn and compound is not a lane */
        classify(&F32, bb, &cb);
        if (cb.is_nan || cb.is_inf || cb.is_zero)
            return 0;
    }
    enc_to_mpfr(&F32, ba, f_a);
    enc_to_mpfr(&F32, bb, f_b);
    mpfr_set_emin(mpfr_get_emin_min());
    mpfr_set_emax(mpfr_get_emax_max());
    mpfr_clear_flags();
    t = raw_tfn(f_y, fn, f_a, f_b, nn, MPFR_RNDZ);
    ok = mpfr_number_p(f_y) && !mpfr_zero_p(f_y) && t != 0 && !mpfr_overflow_p() && !mpfr_underflow_p();
    if (ok) {
        mpfr_exp_t e = mpfr_get_exp(f_y);             /* |y| in [2^(e-1), 2^e) */
        ok = e >= -124 && e <= 127;                    /* 2^-125 <= |y| < 2^127 */
    }
    mpfr_set_emin(save_emin);
    mpfr_set_emax(save_emax);
    if (!ok)
        return 0;
    sign = mpfr_signbit(f_y) != 0;
    d = mpfr_get_d(f_y, MPFR_RNDZ);                    /* y has 25 bits and the exponent is in range: exact */
    if (d < 0)
        d = -d;
    memcpy(&db, &d, 8);
    m52 = db & 0xfffffffffffffull;
    if (m52 & 0xfffffffull) {                           /* the 25 bits are the top 24 of the 52 */
        fprintf(stderr, "routine-sweep: internal error: the fast path's y has more than 25 bits\n");
        exit(3);
    }
    m24 = (uint32_t)((1u << 23) | (uint32_t)(m52 >> 29));
    guard = (uint32_t)((m52 >> 28) & 1);
    E = (uint32_t)((int)((db >> 52) & 0x7ff) - 1023);
    for (m = 0; m < 5; m++) {
        int away = 0;
        uint32_t mm = m24, ee = E;
        switch (m) {
        case 0: away = (int)guard; break;               /* rne: above the midpoint (t != 0) if the guard is set, else below */
        case 1: away = 0; break;                        /* rtz */
        case 2: away = sign; break;                     /* rdn: a negative value moves away from zero */
        case 3: away = !sign; break;                    /* rup */
        default: away = (int)guard; break;              /* rmm: no tie is possible, so it is rne */
        }
        if (away) {
            mm++;
            if (mm == (1u << 24)) {
                mm = 1u << 23;
                ee++;
            }
        }
        ob[m] = ((uint32_t)sign << 31) | ((ee + 127u) << 23) | (mm & 0x7fffffu);
        of[m] = CFT_FLAG_INEXACT;
    }
    return 1;
}

/* ---- the exact family (pow, powr, pown, rootn, compound) -------------------------------------------------------------------------------- */

/* A marked lane's value can be exact, and then the routine marks it by design (docs/studies/M3-pow.md 2.7, question 4 (a)): its core's V is within
 * Bv of the exact value, so a rounding boundary is marked. The family is every lane whose true result f(x, y) or f(x, n) is a number of at most p + 1 = 25
 * significant bits: a point of the 24-bit grid or a midpoint of it, which is exactly the value golden's _pow_dyadic, _pown_dyadic and _rootn_dyadic
 * return an (m, e) for with m under p + 2 bits (python/cft_golden/transcend.py). Here that is MPFR's ternary 0 at precision 25 with the widest
 * exponents, the fast path's own construction, and the operands finite and not zero.
 * Golden decides some of those in-lane, and the routine does too, so a MARK on one is a fault, not the family: x a power of two at an exponent t = y E
 * that is an integer (2^n, 0.5^n, 4^0.5, and |x| = 1), y = 1, and for the n-keyed names n = 0 and n = 1 and, for pown, a power of two x, for rootn a
 * power of two x with |n| dividing E. compound has no golden predicate (transcend.py has no _compound_dyadic): its family is the 25-bit rule alone.
 * exact_class: 0 not the family (a mark is "off the list"), 1 the family (a mark is counted as exact), 2 decided in-lane (a mark is a fault, "off the list"). */
static int pow2_regular(const mpfr_t v)
{
    return mpfr_regular_p(v) && mpfr_min_prec(v) == 1;
}

static int exact_class(int fn, uint32_t a, uint32_t bx, long nn)
{
    uint8_t ba[4], bb[4];
    cls ca, cb;
    mpfr_exp_t save_emin = mpfr_get_emin(), save_emax = mpfr_get_emax();
    int t, inlane = 0, exact;
    put32(ba, a);
    put32(bb, bx);
    classify(&F32, ba, &ca);
    if (ca.is_nan || ca.is_inf || ca.is_zero)
        return 0;
    if (TFN_NARGS[fn] == 2) {
        classify(&F32, bb, &cb);
        if (cb.is_nan || cb.is_inf || cb.is_zero)
            return 0;
    }
    enc_to_mpfr(&F32, ba, f_a);
    enc_to_mpfr(&F32, bb, f_b);
    switch (fn) {
    case TF_POW:
    case TF_POWR:
        if (mpfr_cmp_ui(f_b, 1) == 0)
            inlane = 1;
        else if (pow2_regular(f_a)) {
            mpfr_t p;
            mpfr_init2(p, 64);
            mpfr_mul_si(p, f_b, (long)mpfr_get_exp(f_a) - 1, MPFR_RNDN);   /* 24 bits times at most 8: exact */
            inlane = mpfr_integer_p(p) != 0;
            mpfr_clear(p);
        }
        break;
    case TF_POWN:
        inlane = nn == 0 || nn == 1 || pow2_regular(f_a);
        break;
    case TF_ROOTN:
        if (nn == 1)
            inlane = 1;
        else if (pow2_regular(f_a) && nn != 0) {
            unsigned long k = nn < 0 ? 0ul - (unsigned long)nn : (unsigned long)nn;
            long e = (long)mpfr_get_exp(f_a) - 1;
            inlane = ((unsigned long)(e < 0 ? -e : e)) % k == 0;
        }
        break;
    case TF_COMPOUND:
        inlane = nn == 0 || nn == 1;
        break;
    default:
        return 0;
    }
    mpfr_set_emin(mpfr_get_emin_min());
    mpfr_set_emax(mpfr_get_emax_max());
    mpfr_clear_flags();
    t = raw_tfn(f_y, fn, f_a, f_b, nn, MPFR_RNDZ);
    exact = t == 0 && mpfr_regular_p(f_y) && !mpfr_overflow_p() && !mpfr_underflow_p();
    mpfr_set_emin(save_emin);
    mpfr_set_emax(save_emax);
    if (inlane)
        return 2;
    return exact ? 1 : 0;
}

/* ---- reporting ----------------------------------------------------- */

static void rep_mismatch(const char *what, const char *mode, uint32_t a, uint32_t lib, uint32_t want, const char *who)
{
    if (shown_m++ < SHOW)
        printf("  MISMATCH %s%s%s a=0x%08lx %s=0x%08lx mpfr=0x%08lx\n", what, what[0] ? " " : "", mode,
               (unsigned long)a, who, (unsigned long)lib, (unsigned long)want);
}

static void rep_flags(const char *mode, uint32_t a, uint32_t lib, uint32_t want, const char *note)
{
    if (shown_f++ < SHOW)
        printf("  FLAGS %s a=0x%08lx lib=0x%02lx mpfr=0x%02lx%s\n", mode, (unsigned long)a, (unsigned long)lib,
               (unsigned long)want, note);
}

/* ---- one job ------------------------------------------------------- */

typedef struct {
    int ri, fn, mode;                      /* mode: 0..4 one attribute, 5 all */
    int first, last;                       /* attributes run: first..last */
    uint32_t x;                            /* atan2's fixed x (the rule's) */
    uint32_t fix;                          /* the fixed operand's word, whichever the op fixes (0 for a unary op) */
    int shape;                             /* 0 one operand (and n for the n-keyed), 1 swept lane is operand a, fixed is b, 2 fixed is a, swept is b */
    long nn;                               /* the n of pown, rootn, compound (else 0) */
    int fam;                               /* pow, powr, pown, rootn, compound: the exact family is counted */
    char stem[64];                         /* the images' stem */
    image im[5];
    uint32_t chk;                          /* CFT_SWEEP_ORACLE_CHECK */
    size_t lanes;
    int rule;                              /* atan2 with a positive finite x: the tiny-quotient rule applies (rule_setup) */
    uint32_t yb_lo, yb_hi;                 /* |y| encodings: [1, yb_lo) must mark, [yb_lo, yb_hi) is the band (|y| < x only) */
} job;

/* ---- the tiny-quotient rule (atan2) ------------------------------------ */

/* The fp32 routine marks every lane whose quotient t = |y| / x is in the tiny-quotient range: x's sign bit clear, |y| <= |x| and
 * t~ = n0 RECIP_SEED(d0) under TQR = 2^(emin + 2p + 2) = 2^-76 (python/cft_golden/mathlib.py, _build_atan2_tw, the constant TQR).
 * t~ is t within the seed's error, which python/cft_golden/mathlib.py's INV_EPS_T = 28/10000 bounds, so as
 * python/tests/mathlib_inv_harness.py's _tq_band_tw gives them
 *     lo = 2^-76 (1 - INV_EPS_T) and hi = 2^-76 / (1 - INV_EPS_T):
 * t < lo is MUST MARK (inside whatever the seed does), lo <= t < hi is the BAND (the seed decides), and the rest is neither.
 * _tq_shape's shape: y and x finite, y not zero, x's sign bit clear, |y| < x. The classes are exact, in GMP integers: t is
 * monotone in |y|'s encoding, so the two edges are found once, by bisection, as the first |y| encodings at or past lo and hi. */
#define RULE_EXP (-126 + 2 * 24 + 2)       /* emin + 2p + 2 at fp32 */
#define RULE_EPS_NUM 28u                   /* INV_EPS_T = 28 / 10000 */
#define RULE_EPS_DEN 10000u

/* value(e) = m 2^k for a finite non-negative encoding e */
static void enc_mk(uint32_t e, uint32_t *m, int *k)
{
    uint32_t ex = (e >> 23) & 0xffu, f = e & 0x7fffffu;
    if (ex == 0) { *m = f; *k = -149; }
    else { *m = f | 0x800000u; *k = (int)ex - 150; }
}

/* t(y) >= 2^RULE_EXP * num / den, that is value(y) den >= value(x) num 2^RULE_EXP, for the encodings y and x */
static int t_at_least(uint32_t y, uint32_t x, uint32_t num, uint32_t den)
{
    uint32_t my, mx;
    int ky, kx, kmin;
    mpz_t l, r;
    int ge;
    enc_mk(y, &my, &ky);
    enc_mk(x, &mx, &kx);
    kx += RULE_EXP;
    kmin = ky < kx ? ky : kx;
    mpz_init_set_ui(l, my);
    mpz_mul_ui(l, l, den);
    mpz_mul_2exp(l, l, (mp_bitcnt_t)(ky - kmin));
    mpz_init_set_ui(r, mx);
    mpz_mul_ui(r, r, num);
    mpz_mul_2exp(r, r, (mp_bitcnt_t)(kx - kmin));
    ge = mpz_cmp(l, r) >= 0;
    mpz_clear(l);
    mpz_clear(r);
    return ge;
}

/* the first |y| encoding in [1, x] with t >= 2^RULE_EXP num / den (at |y| = x, t = 1 is past both edges) */
static uint32_t first_t_at_least(uint32_t x, uint32_t num, uint32_t den)
{
    uint32_t lo = 1, hi = x;
    while (lo < hi) {
        uint32_t mid = lo + (hi - lo) / 2;
        if (t_at_least(mid, x, num, den)) hi = mid; else lo = mid + 1;
    }
    return lo;
}

static void rule_setup_x(uint32_t x, int *rule, uint32_t *yb_lo, uint32_t *yb_hi)
{
    *rule = x != 0 && x < 0x7f800000u;     /* x's sign bit clear, finite, not zero */
    *yb_lo = *yb_hi = 0;
    if (*rule) {
        *yb_lo = first_t_at_least(x, RULE_EPS_DEN - RULE_EPS_NUM, RULE_EPS_DEN);
        *yb_hi = first_t_at_least(x, RULE_EPS_DEN, RULE_EPS_DEN - RULE_EPS_NUM);
    }
}

static void rule_setup(job *J)
{
    J->rule = 0;
    if (J->fn == TF_ATAN2)
        rule_setup_x(J->x, &J->rule, &J->yb_lo, &J->yb_hi);
}

/* 0: not in the rule; 1: must mark; 2: the band */
static int rule_class_of(int rule, uint32_t yb_lo, uint32_t yb_hi, uint32_t x, uint32_t a)
{
    uint32_t ay = a & 0x7fffffffu;
    if (!rule || ay == 0 || ay >= 0x7f800000u || ay >= x)
        return 0;
    return ay < yb_lo ? 1 : (ay < yb_hi ? 2 : 0);
}

static int rule_class(const job *J, uint32_t a)
{
    return rule_class_of(J->rule, J->yb_lo, J->yb_hi, J->x, a);
}

static int on_list(const image *im, uint32_t a)
{
    size_t lo = 0, hi = im->nmarks;
    while (lo < hi) {
        size_t mid = (lo + hi) / 2;
        if (im->marks[mid] < a) lo = mid + 1; else hi = mid;
    }
    return lo < im->nmarks && im->marks[lo] == a;
}

/* Run one attribute's program over the call; the call-level checks. 0 on a library failure. */
static int run_call(job *J, int m, const uint32_t *A, const uint32_t *B, size_t nl, uint32_t *dep, uint8_t *lfl,
                    uint32_t *cnt, uint64_t lo)
{
    cft_run_args ra;
    cft_status st;
    uint32_t fl = 0, bus = 0, orb = 0, marked = 0, c1 = 1;
    size_t i;
    double t0 = now_s(), dt;
    ph_t0 = t0;
    ph_now = 1;
    stall_if(1);
    memset(&ra, 0, sizeof ra);
    ra.struct_size = sizeof ra;
    ra.a = A;
    ra.b = TFN_NARGS[J->fn] == 2 ? (const void *)B : NULL;
    ra.n = nl;
    ra.bank = J->im[m].bank;
    ra.bank_bytes = J->im[m].bankn;
    ra.deposits = dep;
    ra.counts = cnt;
    ra.flags_out = &fl;
    ra.bus_out = &bus;
    ra.lane_flags = lfl;
    ra.lane_flags_bytes = nl;
    st = cft_program_run_ex(J->im[m].prog, &ra);
    dt = now_s() - t0;
    ph_now = 0;                        /* before the add: a TERM between them undercounts a call, and never counts it twice */
    t_device += dt;
    if (st != CFT_OK) {
        const char *detail = cft_last_error();
        printf("  library call failed\n");
        fprintf(stderr, "cft_program_run_ex(%s %s, lanes 0x%08lx..) failed: %s%s%s\n", J->stem, ATT[m].name,
                (unsigned long)lo, cft_strerror(st), (detail && *detail) ? " - " : "", (detail && *detail) ? detail : "");
        return 0;
    }
    if (sabotage) {
        size_t pick = 0;
        for (i = 0; i < nl; i++)
            if (!(lfl[i] & CFT_LANE_MARKED)) { pick = i; break; }
        if (sabotage == 1) {
            dep[pick] ^= 1u;
        } else if (sabotage == 2) {
            lfl[pick] ^= 1u;
        } else if (sabotage == 3) {
            for (i = 0; i < nl; i++) {
                if (lfl[i] & CFT_LANE_MARKED)
                    sab3_cleared++;
                lfl[i] = (uint8_t)(lfl[i] & ~CFT_LANE_MARKED);
            }
        }
    }
    for (i = 0; i < nl; i++) {
        orb |= lfl[i] & CFT_FLAGS_ALL;
        marked |= (lfl[i] & CFT_LANE_MARKED) ? 1u : 0u;
    }
#define CALLBAD(msg) do { fmis++; if (shown_f++ < SHOW) \
    printf("  FLAGS %s call a=0x%08lx..0x%08lx %s\n", ATT[m].name, (unsigned long)lo, (unsigned long)(lo + nl - 1), msg); } while (0)
    if (fl != orb)
        CALLBAD("flags_out is not the OR of the lanes' bytes");
    if ((bus & CFT_STATUS_MARKED) != 0 && !marked)
        CALLBAD("STATUS[6] set and no lane's byte has bit 7");
    if ((bus & CFT_STATUS_MARKED) == 0 && marked)
        CALLBAD("a lane's byte has bit 7 and STATUS[6] is clear");
    if (bus & ~(uint32_t)CFT_STATUS_MARKED)
        CALLBAD("STATUS has a bit beside STATUS[6]");
    for (i = 0; i < nl; i++)
        if (lfl[i] & (CFT_LANE_DEPOSIT_OVERFLOW | CFT_LANE_SCRATCH_RANGE)) {
            CALLBAD("a lane's byte has bit 5 or 6");
            break;
        }
    for (i = 0; i < nl; i++)
        if (cnt[i] != c1) {
            CALLBAD("a deposit count is not 1");
            break;
        }
#undef CALLBAD
    return 1;
}

/* The operands (a, b) of the swept lane v: the job's shape says which stream holds it. */
static void operands(const job *J, uint32_t v, uint32_t *oa, uint32_t *ob)
{
    if (J->shape == 2) {
        *oa = J->fix;
        *ob = v;
    } else {
        *oa = v;
        *ob = J->fix;
    }
}

/* Judge one lane of attribute m: lib bits (unmarked or guess) and byte against the oracle's bits and flags. */
static void judge(job *J, int m, uint32_t a, uint32_t lib, uint8_t byte, uint32_t ob, uint32_t of)
{
    const char *mode = ATT[m].name;
    int bad = lib != ob;
    cases++;
    if (bad && ob != QNAN32) {
        /* the decision is agree()'s: the bits differ, so ask it whether the VALUES do */
        uint8_t lb[4], wb[4];
        put32(lb, lib);
        put32(wb, ob);
        enc_to_mpfr(&F32, wb, j_w);
        bad = !agree(&F32, lb, j_w);
    }
    if (byte & CFT_LANE_MARKED) {
        int wrong = bad || (byte & CFT_FLAGS_ALL) != of;
        int listed = on_list(&J->im[m], a);
        int rc = rule_class(J, a);
        int ec = 0;
        nmarked[m]++;
        if (rc == 1)
            in_must++;
        else if (rc == 2)
            in_band++;
        else if (!listed) {
            if (J->fam) {
                uint32_t qa, qb;
                operands(J, a, &qa, &qb);
                ec = exact_class(J->fn, qa, qb, J->nn) == 1;
            }
            if (ec)
                exact_marked++;
            else
                off_list++;
        }
        if (wrong)
            wrong_guess++;
        /* the family's marks have a budget of their own, so that the sixteen shown are not all the exact ones that a slice at y = 2 is full of */
        if (ec ? shown_e++ < SHOW : shown_k++ < SHOW)
            printf("  MARK %s a=0x%08lx guess=0x%08lx %s%s\n", mode, (unsigned long)a, (unsigned long)lib,
                   wrong ? "WRONG" : "right",
                   rc == 1 ? " (in the rule: must mark)" : rc == 2 ? " (in the rule: band)" : ec ? " (exact lane)" : listed ? "" : " (off the list)");
        return;
    }
    if (bad) {
        vmis++;
        rep_mismatch("", mode, a, lib, ob, "lib");
    }
    if ((byte & CFT_FLAGS_ALL) != of) {
        fmis++;
        rep_flags(mode, a, byte & CFT_FLAGS_ALL, of, "");
    }
    if (rule_class(J, a) == 1) {
        must_unmarked++;
        fmis++;
        rep_flags(mode, a, byte, of, " (in the rule's must-mark range, and not marked)");
    } else if (on_list(&J->im[m], a)) {
        fmis++;
        rep_flags(mode, a, byte, of, " (on the marks list, and not marked)");
    }
}

static int run_slice(job *J, uint64_t lo, uint64_t hi)
{
    size_t L = J->lanes, i, nl;
    uint32_t *A = (uint32_t *)malloc(L * 4), *B = (uint32_t *)malloc(L * 4), *cnt = (uint32_t *)malloc(L * 4);
    uint32_t *dep[5] = { 0 };
    uint8_t *lfl[5] = { 0 };
    uint64_t at;
    int m, rc = 0;
    int fn = J->fn;
    if (!A || !B || !cnt) {
        fprintf(stderr, "routine-sweep: out of memory\n");
        return 2;
    }
    for (m = J->first; m <= J->last; m++) {
        dep[m] = (uint32_t *)malloc(L * 4);
        lfl[m] = (uint8_t *)malloc(L);
        if (!dep[m] || !lfl[m]) {
            fprintf(stderr, "routine-sweep: out of memory\n");
            return 2;
        }
    }
    ph_total = hi - lo;
    ph_done = 0;
    for (i = 0; i < L; i++) {              /* the fixed operand's stream, whichever it is */
        if (J->shape == 2)
            A[i] = J->fix;
        else
            B[i] = J->fix;
    }
    for (at = lo; at < hi; at += nl) {
        double t0;
        uint32_t *S = J->shape == 2 ? B : A;   /* the swept lanes' stream */
        nl = (size_t)(hi - at < L ? hi - at : L);
        for (i = 0; i < nl; i++)
            S[i] = (uint32_t)(at + i);
        for (m = J->first; m <= J->last; m++)
            if (!run_call(J, m, A, B, nl, dep[m], lfl[m], cnt, at)) {
                rc = 1;
                goto out;
            }
        t0 = now_s();
        ph_t0 = t0;
        ph_now = 2;
        stall_if(2);
        for (i = 0; i < nl; i++) {   /* the lanes of one call */
            uint32_t a = S[i], oa, obw, ob[5], of[5];   /* a: the swept lane, which every verdict line names */
            operands(J, a, &oa, &obw);
            if (J->mode < 5) {
                slow_lane(fn, J->mode, oa, obw, J->nn, &ob[J->mode], &of[J->mode]);
            } else if (fast_lane(fn, oa, obw, J->nn, ob, of)) {
                if (J->chk && a % J->chk == 0) {
                    for (m = 0; m < 5; m++) {
                        uint32_t sb, sf;
                        slow_lane(fn, m, oa, obw, J->nn, &sb, &sf);
                        if (sb != ob[m] || sf != of[m]) {
                            vmis++;
                            rep_mismatch("ORACLE", ATT[m].name, a, ob[m], sb, "fast");
                        }
                    }
                }
            } else {
                for (m = 0; m < 5; m++)
                    slow_lane(fn, m, oa, obw, J->nn, &ob[m], &of[m]);
            }
            for (m = J->first; m <= J->last; m++)
                judge(J, m, a, dep[m][i], lfl[m][i], ob[m], of[m]);
        }
        {
            double dt = now_s() - t0;
            ph_now = 0;
            t_oracle_s += dt;
        }
        ph_done = at + nl - lo;
        progress_line();
    }
out:
    for (m = J->first; m <= J->last; m++) {
        free(dep[m]);
        free(lfl[m]);
    }
    free(A);
    free(B);
    free(cnt);
    return rc;
}

/* ---- main ---------------------------------------------------------- */

static void usage(const char *p)
{
    fprintf(stderr,
            "usage: %s <op> <lo> <hi> <rne|rtz|rdn|rup|rmm|all>\n"
            "       %s oracle <op> <rne|rtz|rdn|rup|rmm>        hex lanes on stdin\n"
            "       %s rule atan2-f32-x<8 hex digits>           hex y lanes on stdin, \"lane none|must|band\" a line each out\n"
            "       %s exact <op>                               (pow, powr, pown, rootn, compound) hex swept lanes on stdin, \"lane none|exact|inlane\"\n"
            "       %s list\n"
            "  op: <name>-f32 for exp exp2 expm1 log log2 log1p sin cos tan atan asin acos; atan2-f32-x<8 hex digits>;\n"
            "      pow-f32-x<8 hex digits> and powr-f32-x<..> (x fixed, y swept; stream a the fixed x, stream b the swept lanes);\n"
            "      pow-f32-y<8 hex digits> and powr-f32-y<..> (y fixed, x swept; stream a swept, stream b the fixed y);\n"
            "      pown-f32-n<n>, rootn-f32-n<n>, compound-f32-n<n> (x swept, an integer n; m for a minus: nm3; n must fit int64 and this host's long);\n"
            "      any may end -d<8 hex digits>, the images' digest (routine-sweep list prints them). `a=` in every verdict line is the swept lane.\n"
            "  [lo, hi): 0 <= lo < hi <= 2^32, decimal or 0x\n"
            "  CFT_SWEEP_IMAGES (the images' directory, else sweep-images/ beside the binary), CFT_SOAK_ARTIFACT, CFT_XRT_TILES,\n"
            "  CFT_SWEEP_LANES, CFT_SWEEP_ORACLE_CHECK, CFT_SOAK_SABOTAGE (=1 flips the low bit of, =2 a flag bit of, the first\n"
            "  UNMARKED lane of each call, not the first lane: a marked first lane would only make a wrong guess, which fails\n"
            "  nothing; =3 clears every mark)\n", p, p, p, p, p);
}

static void oracle_init(void)
{
    mpfr_init2(o_out, 24);
    mpfr_init2(o_chk, 24);
    mpfr_init2(f_a, 24);
    mpfr_init2(f_b, 24);
    mpfr_init2(f_y, 25);
    mpfr_init2(j_w, 24);
}

static void oracle_line(void)
{
    fprintf(stderr, "oracle: MPFR %s with GMP %s, mpfr_ieee.h's emulation\n", mpfr_get_version(), gmp_version);
}

/* The shape of a parsed op in a job: which stream holds the swept lane, the fixed word, the n, and the images' stem. */
static void job_shape(job *J, const opspec *o)
{
    J->ri = o->ri;
    J->fn = RTNS[o->ri].fn;
    J->x = o->x;
    J->nn = o->has_n ? o->n : 0;
    J->fam = RTNS[o->ri].kind == K_POW || RTNS[o->ri].kind == K_NKEY;
    switch (RTNS[o->ri].kind) {
    case K_ATAN2:                          /* y swept in stream a, the fixed x in stream b */
        J->shape = 1;
        J->fix = o->x;
        break;
    case K_POW:
        if (o->has_y) {                    /* x swept in stream a, the fixed y in stream b */
            J->shape = 1;
            J->fix = o->y;
        } else {                           /* the fixed x in stream a, y swept in stream b */
            J->shape = 2;
            J->fix = o->x;
        }
        break;
    default:                               /* one swept operand; the n-keyed ops' n is J->nn */
        J->shape = 0;
        J->fix = 0;
        break;
    }
    stem_of(J->stem, sizeof J->stem, o->ri, o->ntok);
}

/* One row for the images of a (name, stem) the directory holds: `<label>: images rne rtz rdn rup rmm, digest <8 hex>`, or `<label>: N of 5 images found (why)`;
 * `have` is how many of the five were found (0 prints nothing here: the caller decides what a name with none is). */
static int list_one(int ri, const char *stem, const char *label, int *have_out)
{
    image im[5];
    char msg[1300];
    int have = 0, ok = 1, m;
    for (m = 0; m < 5; m++) {
        memset(&im[m], 0, sizeof im[m]);
        if (load_files(stem, m, &im[m], msg, sizeof msg))
            have++;
        else
            ok = 0;
    }
    (void)ri;
    if (ok)
        printf("%s: images rne rtz rdn rup rmm, digest %08lx\n", label, (unsigned long)digest_of(im));
    else if (have)
        printf("%s: %d of 5 images found (%s)\n", label, have, msg);
    for (m = 0; m < 5; m++)
        free_image(&im[m]);
    *have_out = have;
    return ok;
}

/* `list`: a row a name in the tool's order. For pown, rootn and compound the images are a set for each n, so the rows are one for each n of NLIST
 * (the seven the generator builds) that has any file, `<name>-f32-n<token>: ...`, and, when none has, the one row `<name>-f32: no image`. */
static int cmd_list(const char *argv0)
{
    int ri;
    set_imgdir(argv0);
    for (ri = 0; ri < NRTN; ri++) {
        char label[96], stem[96];
        int have = 0, any = 0, k;
        if (RTNS[ri].kind != K_NKEY) {
            snprintf(label, sizeof label, "%s-f32", RTNS[ri].name);
            list_one(ri, RTNS[ri].name, label, &have);
            if (!have)
                printf("%s: no image\n", label);
            continue;
        }
        for (k = 0; k < NNLIST; k++) {
            char tok[24];
            ntoken(NLIST[k], tok, sizeof tok);
            stem_of(stem, sizeof stem, ri, tok);
            snprintf(label, sizeof label, "%s-f32-n%s", RTNS[ri].name, tok);
            list_one(ri, stem, label, &have);
            any += have > 0;
        }
        if (!any)
            printf("%s-f32: no image\n", RTNS[ri].name);
    }
    return 0;
}

static int cmd_oracle(int argc, char **argv)
{
    opspec o;
    const char *why = "";
    char line[256];
    int m;
    if (argc != 4) {
        usage(argv[0]);
        return 2;
    }
    if (!parse_op(argv[2], &o, &why)) {
        fprintf(stderr, "routine-sweep: %s: %s\n", argv[2], why);
        return 2;
    }
    m = mode_of(argv[3]);
    if (m < 0 || m > 4) {
        fprintf(stderr, "routine-sweep: oracle takes one of rne rtz rdn rup rmm, not %s\n", argv[3]);
        return 2;
    }
    oracle_init();
    oracle_line();
    while (fgets(line, sizeof line, stdin)) {
        char *s = line;
        size_t n;
        uint64_t v;
        uint32_t bits, fl;
        while (*s == ' ' || *s == '\t')
            s++;
        n = strlen(s);
        while (n && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ' || s[n - 1] == '\t'))
            s[--n] = 0;
        if (!n)
            continue;
        {
            char tmp[300];
            const char *h = s;
            if (s[0] == '0' && (s[1] == 'x' || s[1] == 'X'))
                h = s + 2;
            snprintf(tmp, sizeof tmp, "0x%s", h);
            if (!*h || !parse_u64(tmp, &v) || v > 0xffffffffull) {
                fprintf(stderr, "routine-sweep: oracle: not a 32-bit hex lane: %s\n", s);
                return 2;
            }
        }
        {
            job J0;
            uint32_t oa, ob;
            memset(&J0, 0, sizeof J0);
            job_shape(&J0, &o);
            operands(&J0, (uint32_t)v, &oa, &ob);
            slow_lane(RTNS[o.ri].fn, m, oa, ob, J0.nn, &bits, &fl);
        }
        printf("%08lx %08lx %02lx\n", (unsigned long)v, (unsigned long)bits, (unsigned long)fl);
    }
    return 0;
}

/* routine-sweep rule <atan2 op>: hex y lanes on stdin, "lane class" a line each out (none, must or band): the tiny-quotient rule's class
 * of each, with no device and no image, and the two edges on stderr. The class a sweep's judge uses, for tests to hold to the harness. */
static int cmd_rule(int argc, char **argv)
{
    opspec o;
    const char *why = "";
    char line[256];
    int rule;
    uint32_t yb_lo, yb_hi;
    if (argc != 3) {
        usage(argv[0]);
        return 2;
    }
    if (!parse_op(argv[2], &o, &why)) {
        fprintf(stderr, "routine-sweep: %s: %s\n", argv[2], why);
        return 2;
    }
    if (RTNS[o.ri].fn != TF_ATAN2) {
        fprintf(stderr, "routine-sweep: rule: only atan2 has a tiny-quotient rule, not %s\n", RTNS[o.ri].name);
        return 2;
    }
    rule_setup_x(o.x, &rule, &yb_lo, &yb_hi);
    fprintf(stderr, "rule: x 0x%08lx, %s, must mark |y| in [1, 0x%08lx), band [0x%08lx, 0x%08lx), |y| < x only\n", (unsigned long)o.x,
            rule ? "the rule applies" : "no rule (x's sign bit is set, or x is zero, infinite or a NaN)", (unsigned long)yb_lo,
            (unsigned long)yb_lo, (unsigned long)yb_hi);
    while (fgets(line, sizeof line, stdin)) {
        char *s = line;
        size_t n;
        uint64_t v;
        int c;
        while (*s == ' ' || *s == '\t')
            s++;
        n = strlen(s);
        while (n && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ' || s[n - 1] == '\t'))
            s[--n] = 0;
        if (!n)
            continue;
        {
            char tmp[300];
            const char *h = s;
            if (s[0] == '0' && (s[1] == 'x' || s[1] == 'X'))
                h = s + 2;
            snprintf(tmp, sizeof tmp, "0x%s", h);
            if (!*h || !parse_u64(tmp, &v) || v > 0xffffffffull) {
                fprintf(stderr, "routine-sweep: rule: not a 32-bit hex lane: %s\n", s);
                return 2;
            }
        }
        c = rule_class_of(rule, yb_lo, yb_hi, o.x, (uint32_t)v);
        printf("%08lx %s\n", (unsigned long)v, c == 1 ? "must" : c == 2 ? "band" : "none");
    }
    return 0;
}

/* routine-sweep exact <pow, powr, pown, rootn or compound op>: hex swept lanes on stdin, "lane none|exact|inlane" a line each out: the exact family's class of
 * each (exact_class above: 0 none, 1 exact, 2 inlane), with no device and no image. The class the sweep's judge uses, for tests to hold to golden's own
 * predicates (python/cft_golden/transcend.py: _pow_dyadic, _pown_dyadic, _rootn_dyadic). */
static int cmd_exact(int argc, char **argv)
{
    opspec o;
    job J;
    const char *why = "";
    char line[256];
    if (argc != 3) {
        usage(argv[0]);
        return 2;
    }
    if (!parse_op(argv[2], &o, &why)) {
        fprintf(stderr, "routine-sweep: %s: %s\n", argv[2], why);
        return 2;
    }
    memset(&J, 0, sizeof J);
    job_shape(&J, &o);
    if (!J.fam) {
        fprintf(stderr, "routine-sweep: exact: only pow, powr, pown, rootn and compound have an exact family, not %s\n", RTNS[o.ri].name);
        return 2;
    }
    oracle_init();
    oracle_line();
    while (fgets(line, sizeof line, stdin)) {
        char *s = line;
        size_t n;
        uint64_t v;
        uint32_t oa, ob;
        int c;
        while (*s == ' ' || *s == '\t')
            s++;
        n = strlen(s);
        while (n && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ' || s[n - 1] == '\t'))
            s[--n] = 0;
        if (!n)
            continue;
        {
            char tmp[300];
            const char *h = s;
            if (s[0] == '0' && (s[1] == 'x' || s[1] == 'X'))
                h = s + 2;
            snprintf(tmp, sizeof tmp, "0x%s", h);
            if (!*h || !parse_u64(tmp, &v) || v > 0xffffffffull) {
                fprintf(stderr, "routine-sweep: exact: not a 32-bit hex lane: %s\n", s);
                return 2;
            }
        }
        operands(&J, (uint32_t)v, &oa, &ob);
        c = exact_class(J.fn, oa, ob, J.nn);
        printf("%08lx %s\n", (unsigned long)v, c == 1 ? "exact" : c == 2 ? "inlane" : "none");
    }
    return 0;
}

int main(int argc, char **argv)
{
    opspec o;
    const char *why = "", *art;
    uint64_t lo, hi;
    int mode, m, rc = 0, i;
    job J;
    char opword[256];
    cft_status ost;
    const char *e;

    t_prog_start = now_s();                 /* the progress lines' t is the seconds since the process began, start-up included */
    if (argc == 2 && !strcmp(argv[1], "list"))
        return cmd_list(argv[0]);
    if (argc >= 2 && !strcmp(argv[1], "oracle"))
        return cmd_oracle(argc, argv);
    if (argc >= 2 && !strcmp(argv[1], "rule"))
        return cmd_rule(argc, argv);
    if (argc >= 2 && !strcmp(argv[1], "exact"))
        return cmd_exact(argc, argv);
    if (argc != 5) {
        usage(argv[0]);
        return 2;
    }
    if (strlen(argv[1]) >= sizeof opword) {
        fprintf(stderr, "routine-sweep: the op word is too long\n");
        return 2;
    }
    strcpy(opword, argv[1]);
    if (!parse_op(argv[1], &o, &why)) {
        fprintf(stderr, "routine-sweep: %s: %s\n", argv[1], why);
        return 2;
    }
    if (!parse_u64(argv[2], &lo) || !parse_u64(argv[3], &hi)) {
        fprintf(stderr, "routine-sweep: [lo, hi) is two non-negative numbers, decimal or 0x: %s %s\n", argv[2], argv[3]);
        return 2;
    }
    if (lo >= hi || hi > (1ull << 32)) {
        fprintf(stderr, "routine-sweep: [%s, %s) must satisfy 0 <= lo < hi <= 2^32\n", argv[2], argv[3]);
        return 2;
    }
    mode = mode_of(argv[4]);
    if (mode < 0) {
        fprintf(stderr, "routine-sweep: unknown rounding mode %s (rne rtz rdn rup rmm all)\n", argv[4]);
        return 2;
    }
    memset(&J, 0, sizeof J);
    job_shape(&J, &o);
    J.mode = mode;
    J.first = mode < 5 ? mode : 0;
    J.last = mode < 5 ? mode : 4;
    J.lanes = LANES;
    rule_setup(&J);
    if ((e = getenv("CFT_SWEEP_LANES")) && *e) {
        uint64_t v;
        if (!parse_u64(e, &v) || v < 1 || v > MAXLANES) {
            fprintf(stderr, "routine-sweep: CFT_SWEEP_LANES is a number from 1 to %u\n", MAXLANES);
            return 2;
        }
        J.lanes = (size_t)v;
    }
    J.chk = 4096;
    if ((e = getenv("CFT_SWEEP_ORACLE_CHECK")) && *e) {
        uint64_t v;
        if (!parse_u64(e, &v) || v > 0xffffffffull) {
            fprintf(stderr, "routine-sweep: CFT_SWEEP_ORACLE_CHECK is a number (0 checks no lane)\n");
            return 2;
        }
        J.chk = (uint32_t)v;
    }
    if ((e = getenv("CFT_SOAK_SABOTAGE")) && (*e == '1' || *e == '2' || *e == '3'))
        sabotage = *e - '0';

    /* the files: all five when the word is all or a digest is named, else the one attribute's */
    set_imgdir(argv[0]);
    {
        int need_all = (mode == 5) || o.has_d;
        char msg[1300];
        for (m = 0; m < 5; m++)
            if (need_all || m == mode)
                if (!load_files(J.stem, m, &J.im[m], msg, sizeof msg)) {
                    fprintf(stderr, "routine-sweep: %s\n", msg);
                    return 2;
                }
        if (o.has_d) {
            uint32_t d = digest_of(J.im);
            if (d != o.d) {
                fprintf(stderr, "routine-sweep: %s names digest %08lx, the images' digest is %08lx\n", opword,
                        (unsigned long)o.d, (unsigned long)d);
                return 2;
            }
        }
    }

    art = getenv("CFT_SOAK_ARTIFACT");
    if (art && !*art)
        art = NULL;
    ost = cft_open(art, 0, &dev);
    if (ost != CFT_OK) {
        const char *detail = cft_last_error();
        fprintf(stderr, "cft_open(%s) failed: %s%s%s\n", art ? art : "software", cft_strerror(ost),
                (detail && *detail) ? " - " : "", (detail && *detail) ? detail : "");
        return 2;
    }
    fprintf(stderr, "soaking the %s backend%s%s\n", art ? "DEVICE" : "software", art ? ": " : "", art ? art : "");
    oracle_init();
    oracle_line();
    for (m = J.first; m <= J.last; m++) {
        image *im = &J.im[m];
        cft_program_info pi;
        ost = cft_program_load(dev, im->img, im->imgn, &im->prog);
        if (ost != CFT_OK) {
            const char *detail = cft_last_error();
            fprintf(stderr, "routine-sweep: the device refused %s: %s%s%s\n", im->ipath, cft_strerror(ost),
                    (detail && *detail) ? " - " : "", (detail && *detail) ? detail : "");
            cft_close(dev);
            return 2;
        }
        memset(&pi, 0, sizeof pi);
        pi.struct_size = sizeof pi;
        ost = cft_program_get_info(im->prog, &pi);
        if (ost != CFT_OK) {
            fprintf(stderr, "routine-sweep: no program info for %s: %s\n", im->ipath, cft_strerror(ost));
            cft_close(dev);
            return 2;
        }
        im->ninsn = pi.n_insns;
        im->nwords = pi.n_consts;
        if (pi.max_deposits != 1 || (size_t)pi.n_consts * 4 != im->bankn || pi.format != CFT_FP32) {
            fprintf(stderr, "routine-sweep: %s is not an fp32 program of one deposit with the %lu constants of %s (%lu bytes)\n",
                    im->ipath, (unsigned long)pi.n_consts, im->bpath, (unsigned long)im->bankn);
            cft_close(dev);
            return 2;
        }
        fprintf(stderr, "image %s %s: sha256 %s, %lu instructions, %lu words\n", J.stem, ATT[m].name, im->sha,
                (unsigned long)im->ninsn, (unsigned long)im->nwords);
    }

    if ((e = getenv("CFT_SWEEP_PROGRESS_S")) && *e) {
        char *end = NULL;
        double v = strtod(e, &end);
        if (*end || !(v >= 0.0) || v > 86400.0) {
            fprintf(stderr, "routine-sweep: CFT_SWEEP_PROGRESS_S is a number of seconds from 0 (no progress lines) to 86400\n");
            cft_close(dev);
            return 2;
        }
        prog_every = v;
    }
    if ((e = getenv("CFT_SWEEP_STALL")) && *e) {
        char *end = NULL;
        int ph = !strncmp(e, "device:", 7) ? 1 : !strncmp(e, "oracle:", 7) ? 2 : 0;
        double v = ph ? strtod(e + 7, &end) : 0.0;
        if (!ph || *end || !(v >= 0.0) || v > 86400.0) {
            fprintf(stderr, "routine-sweep: CFT_SWEEP_STALL is device:S or oracle:S, S seconds from 0 to 86400\n");
            cft_close(dev);
            return 2;
        }
        stall_ph = ph;
        stall_s = v;
    }
    if ((e = getenv("CFT_SWEEP_TERM_HOLD")) && *e) {
        char *end = NULL;
        double v = strtod(e, &end);
        if (*end || !(v >= 0.0) || v > 600.0) {
            fprintf(stderr, "routine-sweep: CFT_SWEEP_TERM_HOLD is a number of seconds from 0 to 600\n");
            cft_close(dev);
            return 2;
        }
        term_hold_s = v;
    }
    t_prog_last = now_s();
#ifdef _WIN32
    signal(SIGTERM, on_term);
#else
    {   /* not signal(): glibc's under -std=c99 is System V (SA_RESETHAND|SA_NODEFER), and timeout's second TERM would kill the tool before its write */
        struct sigaction sa;
        memset(&sa, 0, sizeof sa);
        sa.sa_handler = on_term;
        sigemptyset(&sa.sa_mask);
        sigaddset(&sa.sa_mask, SIGTERM);
        sigaction(SIGTERM, &sa, NULL);
    }
#endif
    rc = run_slice(&J, lo, hi);
    signal(SIGTERM, SIG_DFL);
    if (rc == 2) {
        cft_close(dev);
        return 2;
    }
    if (sabotage == 3 && !sab3_cleared)
        fprintf(stderr, "sabotage 3: no lane of this slice is marked, so nothing was cleared and nothing is sabotaged\n");
    printf("%s %s: %llu cases, %llu value mismatches, %llu flag mismatches, %llu encodings, 0 skipped\n", opword, argv[4],
           (unsigned long long)cases, (unsigned long long)vmis, (unsigned long long)fmis, (unsigned long long)(hi - lo));
    {
        uint64_t tot = 0;
        char col[5][24];
        for (i = 0; i < 5; i++) {
            if (i >= J.first && i <= J.last) {
                tot += nmarked[i];
                snprintf(col[i], sizeof col[i], "%llu", (unsigned long long)nmarked[i]);
            } else {
                snprintf(col[i], sizeof col[i], "-");
            }
        }
        printf("%s %s: %llu marked (rne %s, rtz %s, rdn %s, rup %s, rmm %s), %llu off the list, %llu guesses wrong\n", opword,
               argv[4], (unsigned long long)tot, col[0], col[1], col[2], col[3], col[4], (unsigned long long)off_list,
               (unsigned long long)wrong_guess);
    }
    if (J.fam)
        printf("%s %s: %llu marked on an exact lane\n", opword, argv[4], (unsigned long long)exact_marked);
    if (J.fn == TF_ATAN2)
        printf("%s %s: %llu in the rule (must mark %llu, band %llu), %llu must-mark lanes not marked\n", opword, argv[4],
               (unsigned long long)(in_must + in_band), (unsigned long long)in_must, (unsigned long long)in_band,
               (unsigned long long)must_unmarked);
    fprintf(stderr, "%s %s: device %.3f s, oracle %.3f s, %lu lanes a call\n", opword, argv[4], t_device, t_oracle_s,
            (unsigned long)J.lanes);
    for (m = 0; m < 5; m++)
        free_image(&J.im[m]);
    cft_close(dev);
    return (rc || vmis || fmis) ? 1 : 0;
}
