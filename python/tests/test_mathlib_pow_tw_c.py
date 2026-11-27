"""compound at fp32, the triple word (parcel M3F3): the golden generator's
build of mathlib.py's section "fp32: compound on the triple word", held to the
model (docs/studies/m3/pw32c.py, parcel M3XN2's fixB: its pins are the
harness's literals, never imported here) by dag digest and instruction counts,
the registers (32 live and r31 in every fragment), the pools, the regions, the
specials, the structured lanes, seq.py's compiled shape, the direct error
|V - f| / Bv, the constants of compound's own words, and the plants: every
plant red in a named check, every check red for some plant.

Named limits, which these tests do not hide: the pool has NO lane at n = 2^24 +
1, 2^40, 2^48 + 1, 2^62 + 2^37 + 1 and 2^35 + 7 (the pools check is "not run"
there); the direct error is a sample, a lower bound on the worst, and the
tinyt lanes (|t0| < 2^-27) are outside the model's first-order budget; fixB's
level-3 terms are held by the dag digest alone (no plant reds them); and the
tree has no first-order budget at fp32.
"""

import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

pytest.importorskip("mpmath")

from cft_golden import FP32, FP64, FP128, FP256, routines  # noqa: E402
from cft_golden import mathlib as ml  # noqa: E402
from cft_golden import softfloat as sf  # noqa: E402
from cft_golden import transcend  # noqa: E402

import mathlib_pow_harness as P  # noqa: E402

RNE, RTZ = sf.RND_RNE, sf.RND_RTZ
MODES = sf.RND_MODES
THREE_WORDS = 2 ** 62 + 2 ** 37 + 1
NS = P.TW_C_NS
POOLLESS = (2 ** 24 + 1, 2 ** 40, 2 ** 48 + 1, THREE_WORDS, 2 ** 35 + 7)


# ---- the tables, as they were, and the ones that are new ------------------------

def test_the_tables_other_parcels_read_are_what_they_were():
    """D1, D2 and D3: POW_FORMATS stays the double word's three, the tables of
    pow and powr and of pown and rootn are unchanged, compound has tables of
    its own (builders, plants, phase map and parts), and M3F1's maps do not
    know the low word's label."""
    assert ml.POW_FORMATS == (FP64, FP128, FP256)
    assert tuple(ml._POW_TW_BUILDERS) == ("pow", "powr")
    assert tuple(ml._POW_TW_N_BUILDERS) == ("pown", "rootn")
    assert tuple(ml._POW_TW_C_BUILDERS) == ("compound",)
    assert len(ml._POW_TW_PLANTS) == 9
    assert set(ml._POW_TW_N_PLANTS) == {"n_word_ulp", "n_low_dropped",
                                        "n_word3_dropped", "n_row_loud",
                                        "rootn_m0_neg"}
    assert set(ml._POW_TW_C_PLANTS) == {
        "compound_onep_rounded", "n_word_ulp", "n_low_dropped",
        "n_word3_dropped", "n_row_loud"}
    assert ml._POW_TW_C_SHARED_PLANTS == ("l3_dropped", "mark_silenced")
    assert all(isinstance(t, str) and len(t) > 20
               for t in ml._POW_TW_C_PLANTS.values())
    # the name collision: compound_onep_rounded is a key of POW_PLANTS (the
    # double word's, M3G2's) and of the fp32 table, each its own table with
    # one meaning
    assert "compound_onep_rounded" in ml.POW_PLANTS
    assert "log-lowword" not in ml._POW_TW_PHASE_MAP
    assert "log-lowword" not in ml._POW_TW_PARTS
    assert ml._POW_TW_C_PHASE_MAP["log-lowword"] in ml.PHASE_ORDER
    assert set(ml._POW_TW_C_PHASE_MAP) == set(ml._POW_TW_C_PARTS)
    assert routines.LIVE_CAP["compound"] == {"fp32": 32, "fp64": 22,
                                             "fp128": 22, "fp256": 22}
    assert ml.POW_LIVE_CAP["compound"] is routines.LIVE_CAP["compound"]


def test_the_log_lowword_phase_is_scheduled_in_its_own_phase():
    b = ml.build("compound", FP32, RNE, n=3)
    labels = {b.label_of[i] for i in b.live_indices()}
    assert "log-lowword" in labels
    assert {b.phase_of[i] for i in b.live_indices()
            if b.label_of[i] == "log-lowword"} == {"lowword"}


# ---- routing and the refusals ---------------------------------------------------

def test_the_generators_skip_contract_a_name_in_no_table_is_not_built(
        monkeypatch):
    """Taking compound out of its table (and its fragment out of the cache)
    sends it to the refusal of a name in no table, 'compound at fp32 is not
    built': the words the sweep generator's skip reads. Held as
    test_mathlib_inv.py:196 holds the double word's."""
    monkeypatch.setattr(ml, "_POW_TW_C_BUILDERS", {})
    monkeypatch.setattr(ml, "_CACHE", {})
    for call in (ml.build, ml.fragment):
        with pytest.raises(ValueError, match="compound at fp32 is not built"):
            call("compound", FP32, RNE, n=3)


def test_n_is_required_checked_and_given_to_no_other_name():
    for call in (ml.build, ml.fragment):
        with pytest.raises(ValueError, match="needs its integer operand"):
            call("compound", FP32, RNE)
    for bad in (True, 1.0, "3", 2 ** 63, -2 ** 63 - 1):
        with pytest.raises(ValueError):
            ml.fragment("compound", FP32, RNE, n=bad)
    for name in ("pow", "powr"):
        with pytest.raises(ValueError, match="takes no integer operand"):
            ml.build(name, FP32, RNE, n=3)
    with pytest.raises(ValueError, match="not one of the five"):
        ml.build("compound", FP32, 99, n=3)
    f3 = ml.fragment("compound", FP32, RNE, n=3)
    assert f3 is ml.fragment("compound", FP32, RNE, n=3)
    assert f3 is not ml.fragment("compound", FP32, RNE, n=5)


@pytest.mark.parametrize("plant", sorted(set(ml._POW_TW_PLANTS)
                                         - set(ml._POW_TW_C_SHARED_PLANTS))
                         + ["rootn_m0_neg"])
def test_a_plant_that_does_not_apply_is_refused_by_name(plant):
    """The seven other keys of _POW_TW_PLANTS and rootn_m0_neg: refused, one
    test a key, 'does not apply to compound at fp32: the fault is not
    reached'."""
    with pytest.raises(ValueError, match="does not apply to compound at "
                       "fp32: the fault is not reached"):
        ml.build("compound", FP32, RNE, n=3, plant=plant)


def test_the_plants_that_need_more_words_than_n_has_are_refused_by_name():
    with pytest.raises(ValueError, match="n_low_dropped.*n has one word"):
        ml.build("compound", FP32, RNE, n=3, plant="n_low_dropped")
    with pytest.raises(ValueError, match="n_word3_dropped.*has 2 words"):
        ml.build("compound", FP32, RNE, n=2 ** 24 + 1,
                 plant="n_word3_dropped")
    with pytest.raises(ValueError, match="small fragment has no core"):
        ml.build("compound", FP32, RNE, n=1, plant="n_row_loud")
    with pytest.raises(ValueError, match="unknown plant"):
        ml.build("compound", FP32, RNE, n=3, plant="no_such_plant")
    # the three-word n is NOT refused for lack of a lane: compound has
    # main-path lanes there (the cint region)
    ml.build("compound", FP32, RNE, n=THREE_WORDS, plant="n_word3_dropped")


def test_the_static_proofs_fire_on_a_doctored_word_count_naming_the_proof():
    """n = 2^24 + 1 needs two words; given one, 'n-words-exact' fails by name
    (the proofs are pown's, 17 names, the last n-words-exact)."""
    P_ = ml._plan_pow_tw(None)
    ws = ml._pow_tw_y_words("compound", 2 ** 24 + 1)
    assert len(ws) == 2
    held = ml._pow_tw_n_proofs("compound", 2 ** 24 + 1, P_.G, P_.GL, P_.KL,
                               P_.KE, ws)
    assert len(held) == 17 and held[-1] == "n-words-exact"
    with pytest.raises(ValueError, match="static proof 'n-words-exact' "
                       "failed"):
        ml._pow_tw_n_proofs("compound", 2 ** 24 + 1, P_.G, P_.GL, P_.KL,
                            P_.KE, ws[:1])
    with pytest.raises(ValueError, match="static proof 'words-at-most-3'"):
        ml._pow_tw_n_proofs("compound", 3, P_.G, P_.GL, P_.KL, P_.KE,
                            [1, 1, 1, 1])


# ---- the port: the model's digests, orders, counts, and the registers -----------

def test_the_shape_and_the_port_equal_the_models_at_every_n():
    """check_shape_tw_c (pins, digests, emitted orders, Fast2Sum and TwoSum
    counts, flag words, the invariants under the cap, the registers and the
    port) green at the 16 n (the 14 of the list and 5 and 2^35 + 7)."""
    for n in NS + P.TW_C_CAP_EXTRA_NS:
        assert P.check_shape_tw_c(n) == [], n


def test_every_fragment_keeps_32_values_live_and_reaches_r31():
    seen = set()
    for n in NS + P.TW_C_CAP_EXTRA_NS:
        for rnd in MODES:
            f = ml.fragment("compound", FP32, rnd, n)
            prog, _bank = routines.program(f)
            top = P.highest_register(prog)
            if n in (0, 1):
                seen.add((n, f.live_max(), top))
            else:
                seen.add((f.live_max(), top))
    assert seen == {(32, 31), (0, 3, 2), (1, 7, 6)}


def test_the_cap_is_the_maximum_a_cap_one_under_fails_by_name_and_a_missing_row_is_found():
    assert P.check_caps_tw_c() == []
    f = ml.fragment("compound", FP32, RNE, 3)
    assert routines.invariants(f, live_cap=31) == [
        "32 values live at once, past 31"]
    assert any("the cap is 31" in s for s in
               P.check_caps_tw_c(caps={"compound": {"fp32": 31}}))
    # the row missing while the builder exists
    out = P.check_caps_tw_c(caps={"compound": {"fp64": 22}})
    assert len(out) == 1 and "no fp32 row while the builder exists" in out[0]


def test_a_doctored_row_runs_the_real_assertion():
    """The pinned rows are held by the real comparison: a doctored digest, pin
    or register is a finding naming what differs."""
    n = 3
    builds = {rnd: P.tw_c_build_of(rnd, n) for rnd in MODES}
    frags = {rnd: b.fragment() for rnd, b in builds.items()}
    doc = dict(P.DIGESTS_TW_C)
    key = ("compound", n, "rne")
    doc[key] = ("0" * 64,) + doc[key][1:]
    out = P.check_port_tw_c(n, builds, digests=doc, fragments=frags)
    assert len(out) == 1 and "the Build's dag digest" in out[0]
    pins = dict(P.PINS_TW_C)
    k = ("compound", "fp32", "rne", n)
    pins[k] = (pins[k][0] + 1,) + pins[k][1:]
    out = P.check_shape_n("compound", FP32, n, MODES, None, pins=pins,
                          eft=P.EFT_TW_C, fragments=frags, builds=builds)
    assert len(out) == 1 and "instructions" in out[0]
    tops = dict(P.REG_TOP_TW_C)
    tops[("compound", n, "rne")] = 30
    out = P.check_registers_tw_c(n, frags, tops=tops)
    assert len(out) == 1 and "the highest register is r31, pinned r30" in out[0]
    # a label no map knows is a finding
    out = P.check_port_tw_c(n, builds, fragments=frags,
                            phase_map={"classify": "classify"})
    assert out and "maps to no PHASE_ORDER name" in out[0]


# ---- the pools' gap, the regions, the specials --------------------------------------

def test_the_pool_has_no_lane_at_five_of_the_n_and_the_matrix_says_not_run():
    lanes = {n: P.tw_c_pool_lanes(n) for n in NS + P.TW_C_CAP_EXTRA_NS}
    assert {n for n, c in lanes.items() if c == 0} == set(POOLLESS)
    assert all(lanes[n] > 0 for n in lanes if n not in POOLLESS)
    for n in POOLLESS:
        if n == 2 ** 35 + 7:
            continue
        red, not_run = P.red_checks_tw_c(None, n=n, region_count=4,
                                         bound_count=4)
        assert "pools" in not_run and "pools" not in red


def test_a_region_with_no_lane_is_not_measured_and_n_2_has_none():
    with pytest.raises(ValueError, match="no region named"):
        P.tw_c_region("int2", 3)
    assert not [r for r in P.REGION_NAMES_TW_C
                if P.tw_c_region_n_of(r) in (2, -2)]
    assert P.tw_c_region_n_of("cint4611686155866341377") == THREE_WORDS
    worst = P.bound_regions_tw_c(count=3, seed=5,
                                 names=("int", "cint4611686155866341377"))[1]
    assert set(worst) == {"int", "cint4611686155866341377"}
    nm = P.not_measured_tw_n(worst)
    assert all(m == 0 for _name, m, _t in nm)
    # a measured region is outside the NOT MEASURED list
    assert not any(name == "int" for name, _m, _t in nm)


def test_the_cint_regions_reach_the_main_path_at_a_large_n():
    """The reason for the model's own regions: regions.py's int branch keeps
    almost nothing with t of order 1 at a large n; cint<N> does."""
    for name in ("cint2147483647", "cint-9223372036854775808",
                 "cint4611686155866341377"):
        lanes = P.tw_c_region_cached(name, 20, 3)
        assert len(lanes) == 20
        assert P.reach_n("compound", FP32, lanes)[0] > 0, name


def test_the_exact_family_and_the_rows_are_golden_s_own():
    """(1 + x)^n exact (1 + x = 2^k): answered unmarked and equal to
    transcend's rule; x = -1, below -1, +-inf, +-0 and a NaN by the rows."""
    one_p = sf.one_bits(FP32)
    for n in (2, 3, -2, 1000):
        for rnd in MODES:
            f = ml.fragment("compound", FP32, rnd, n)
            for x in (one_p, P._enc(FP32, Fraction(3)),
                      P._enc(FP32, Fraction(-1, 2))):
                got = ml.evaluate(f, (x,))
                want = transcend.compute(FP32, "compound", x, 0, rnd, n)
                assert got[0] == want[0] and got[1] & 0x1F == want[1], \
                    (n, rnd, hex(x))
    for n in (3, -3, 2 ** 40):
        for rnd in MODES:
            f = ml.fragment("compound", FP32, rnd, n)
            for x in (sf.inf_bits(FP32), sf.zero_bits(FP32),
                      sf.zero_bits(FP32, 1), sf.one_bits(FP32, 1),
                      P._enc(FP32, Fraction(-2)), sf.qnan_bits(FP32),
                      sf.snan_bits(FP32), sf.inf_bits(FP32, 1)):
                got = ml.evaluate(f, (x,))
                assert got == transcend.compute(FP32, "compound", x, 0, rnd,
                                                n), (n, rnd, hex(x))


# ---- the constants: compound's own words, each derived in its own form -----------

def test_the_constants_check_is_clean_and_prints_its_block_in_order():
    lines, findings = ml.check_pow_tw_c_constants()
    assert findings == [] and len(lines) == 1
    assert "compound fp32 (triple word, compound)" in lines[0]
    assert "lanes x = 2^E - 1" in lines[0]
    findings, out = P.check_constants_cli_tw_c()
    assert findings == [], findings
    assert out[-1] == ("mathlib --check (pow, triple word): 2 routines, "
                       "1 format, 0 differences")


@pytest.mark.parametrize("role", ("N0", "YB2", "SMALL", "K_BIAS_MAGIC",
                                  "K_CLAMP", "THIRD", "IL2_1", "NEGONE",
                                  "MANTISSA_WIDTH", "FL_INVALID", "HALF"))
def test_a_word_off_by_one_is_a_finding_naming_its_role(role):
    def builder(name, fmt, rnd, n):
        b = ml.build(name, fmt, rnd, n=n)
        if role in b.roles:
            b.words[b.roles[role][1]] += 1
        return b
    lines, findings = ml.check_pow_tw_c_constants(builder=builder,
                                                  attrs=(RNE,), ns=(1000,))
    assert any(role in s for s in findings), (role, findings[:3])


def test_a_role_with_no_derivation_and_a_word_with_no_role_are_found():
    def builder(name, fmt, rnd, n):
        b = ml.build(name, fmt, rnd, n=n)
        b.roles["EXTRA_ROLE"] = b.roles["THIRD"]
        return b
    _l, findings = ml.check_pow_tw_c_constants(builder=builder,
                                               attrs=(RNE,), ns=(1000,))
    assert any("derived but not checked: ['EXTRA_ROLE']" in s
               for s in findings)


# ---- the plants: every plant red in a named check, every check red for some --------

# (plant, n, the checks that are red there, MEASURED at this commit by
# red_checks_tw_c at region_count = bound_count = 40, rne; the checks that
# ran and are green, and those not run, are the complement)
MATRIX = (
    ("compound_onep_rounded", 3, {"bound", "regions", "seq", "shape",
                                  "specials", "structured"}, ()),
    ("l3_dropped", 3, {"bound", "pools", "regions", "shape", "specials",
                       "structured"}, ("seq",)),
    ("mark_silenced", 3, {"pools", "regions", "seq", "shape", "specials",
                          "structured"}, ()),
    ("n_row_loud", 3, {"pools", "seq", "shape", "specials"}, ()),
    ("n_word_ulp", 3, {"bound", "constants", "pools", "regions", "seq",
                       "shape", "specials", "structured"}, ()),
    ("n_low_dropped", 2 ** 24 + 1, {"bound", "constants", "regions",
                                    "shape"}, ("pools",)),
    ("n_word3_dropped", THREE_WORDS, {"bound", "constants", "shape"},
     ("pools",)),
)


@pytest.mark.parametrize("plant,n,red_want,not_run_want", MATRIX)
def test_each_plant_is_red_in_the_checks_the_matrix_names(plant, n, red_want,
                                                          not_run_want):
    red, not_run = P.red_checks_tw_c(plant, n=n, region_count=40,
                                     bound_count=40)
    got = {k for k, v in red.items() if v}
    assert got == red_want, (plant, n, sorted(got))
    assert tuple(not_run) == tuple(not_run_want), (plant, n, not_run)
    # red, green and not run are disjoint and cover every check
    green = {k for k, v in red.items() if not v}
    assert got | green | set(not_run) == set(P.CHECKS_TW_C)
    assert not got & green and not (got | green) & set(not_run)


def test_every_check_is_red_for_some_plant_and_every_plant_is_in_the_matrix():
    reds = set()
    for _p, _n, r, _nr in MATRIX:
        reds |= r
    assert reds == set(P.CHECKS_TW_C)
    assert {p for p, *_ in MATRIX} == (set(ml._POW_TW_C_PLANTS)
                                       | set(ml._POW_TW_C_SHARED_PLANTS))


def test_the_control_is_green_where_the_plants_are_red():
    for n in (3, 1000, THREE_WORDS):
        red, _nr = P.red_checks_tw_c(None, n=n, region_count=8,
                                     bound_count=8)
        assert all(v == [] for v in red.values()), (n, red)


def test_a_plant_the_build_cannot_reach_is_refused_by_the_matrix():
    with pytest.raises(ValueError, match="does not apply to compound"):
        P.red_checks_tw_c("n_low_dropped", n=3)


# ---- the floor, and the tool ---------------------------------------------------------

def test_the_floor_names_compound_at_the_four_formats():
    sys.path.insert(0, str(ROOT / "host" / "tests"))
    import seq_check as sc
    floor = sc.POW_FRAG_FLOOR
    for k in ("fp32", "fp64", "fp128", "fp256"):
        for cut in (1, 2, 20, floor - 1):
            C = sc.routine_counters()
            for rnd in MODES:
                key = (k, "compound", rnd, 3)
                C["fragments"].add(key)
                C["frag_lanes"][key] = cut
                C["frag_progs"][key] = 2
            out = sc.pow_floor_findings(C, 1)
            assert len(out) == len(MODES), (k, cut)
            assert out[0].startswith(f"compound(x, n = 3) at {k} under ")
            assert f"compared {cut} lanes in 1 round" in out[0]
        C = sc.routine_counters()
        for rnd in MODES:
            key = (k, "compound", rnd, 3)
            C["fragments"].add(key)
            C["frag_lanes"][key] = floor
            C["frag_progs"][key] = 2
        assert sc.pow_floor_findings(C, 1) == []


def test_the_floors_tail_is_recomputed_at_260_fragments():
    from math import comb
    p = Fraction(7, 10)
    tail = sum(comb(63, k) * p ** k * (1 - p) ** (63 - k)
               for k in range(23))
    assert 9.6e-9 < float(tail) < 9.7e-9, float(tail)
    per = float(tail) / 3
    assert abs(per * 260 - 8.36e-7) < 1e-8
    assert abs(per * 260 * 3 - 2.51e-6) < 2e-8


import subprocess  # noqa: E402


@pytest.mark.skipif(not (ROOT / "host" / "cft.dll").exists()
                    and not (ROOT / "host" / "libcft.so").exists(),
                    reason="host/cft.dll (libcft) is not built here")
def test_seq_check_floor_plant_on_compound_is_red_at_fp32_and_fp64():
    """The tool, run (`--trials 250 --formats fp32 fp64`, the formats pair the
    trig part's reach check accepts): with compound(x, n = 3)'s lanes cut to
    one (POW_FRAGMENT_LANE_CUT, the test hook) it is red, naming the fragment
    and beginning with the part's own phrase. The clean run is
    test_mathlib_pow_tw_n.py's (fp32: 130 programs, no absence). The plant at
    ten lanes and at three rounds are not run here (a known limit: the floor's
    function is held at the four formats and at cuts 1, 2, 20 and the floor
    less one above)."""
    code = (
        "import sys; sys.path.insert(0, %r); import seq_check as sc;"
        " sc.POW_FRAGMENT_LANE_CUT.update({('compound', 3): 1});"
        " sys.argv = ['seq_check.py', '--trials', '250', '--formats',"
        " 'fp32', 'fp64']; sys.exit(sc.main())" % str(ROOT / "host" / "tests"))
    r = subprocess.run([sys.executable, "-B", "-c", code],
                       capture_output=True, text=True, cwd=ROOT, timeout=1500)
    out = r.stdout + r.stderr
    assert r.returncode == 1, out[-1500:]
    assert ("THE ROUTINE CORPUS'S POW PART DID NOT RUN EVERY FRAGMENT - "
            "compound(x, n = 3) at fp32 under rne compared") in out
    assert "under the floor of 24 a round" in out
