#!/usr/bin/env python3
# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
"""The dry run's tests for hw/card_stress.py: no XRT, no card, no amd-arc-box.

    python3 hw/test_card_stress.py [--only NAME,...] [--no-plants] [--skip-groups NAME,... --skip-why TEXT]      (bash hw/test-card-stress.sh)

Three kinds of group, then the plants (the groups, by name, are in hw/test-card-stress.sh):
  parsers   the verdict parsers on REAL logs - the software backend's own runs of the same
            tools (hw/card_stress_fixtures/, made in WSL on 2026-10-16 from this tree's
            sources) - and on lines built from the tools' printf text; every parser must fail
            loudly on a log with its verdict line removed, doubled, damaged or contradicted by
            the exit status; and each parser's wording is found in the tool's own source.
  commands  the legs' command lines and timeouts, read off a Driver without running it.
  scenarios the driver itself as a subprocess against hw/card_stress_standin.py, which prints
            the tools' verdict lines and fails, hangs, loses the device or disagrees on a
            schedule: the scheduler, the rotation, the deadline, the stop file, the failure
            policy, the timeouts, the stray processes, the guard, the disk floor, the metrics,
            the sweep's resume and the report.
  plants    a NEGATIVE CONTROL for each class of check: one defect put back into a copy of the
            code, and the scenario written for it must FAIL. A check that cannot fail proves
            nothing (the standard hw/test-sweep-judge.sh sets).
  pool, seeds, trees   (parcel DR2, 2026-10-20) the host pool - the card's waves and the pool's slices by
            reach, STOP and the deadline, a host job's failure, --resume, the lock on the metrics
            file - the seed schedule over the catalog and across runs (--earlier-runs, an old run
            resumed), and coverage by tree (the tree the driver records, the report's section, --also).
  items, chunk, records, notes, standin   (parcel DR3, 2026-10-21) items: the 35 hard-case and class-level items in the catalog - held to
            the documents' figures and to the REAL tools' logs, planned, served to the end of their spaces and refused when short; chunk:
            --sweep-chunk, the tool's pass-size line held to the request, random scaleB's cases at a BATCH, and the rule for which random
            streams are repeats of which; records: the campaign's own space, --records/--sign-key/--device-key and their refusals, the record
            sink on a real dry run's records (refused as they stand; written with the one field that says 'dry run' changed in a scratch
            directory) and a real, NOT dry run of the driver over test doubles (POSIX); notes: --quick --sweep-items after an empty wave,
            figure_extracts' cpu filter (needs CARD_STRESS_METRICS), and standin_alive (its own group, `standin`, which its plants run).
            Since parcel SR2 (2026-10-21) the records group also holds the host pool's slices, which are version-2 records: the sink's totals by
            subject kind equal to the raw legs' and to what `sweep_record.py verify` prints, a host slice of a run with no host/ tree refused by
            name, and the campaign ids of all 125 items unchanged; its plants for the format run hw/test_sweep_record.py from a plant's copy.
  cadence   (parcel BC, 2026-10-27) a cycle's battery is planned for its image and visit: the driver as a process over two cadences at once (the selftest's
            default, every third visit of an image, and `--every acceptance=2`, since a check that only ever saw 3 could not tell a cadence from a constant),
            stopped by the STOP file after five cycles - the visits a leg is not due on are LEFT OUT (named in cycle_start's `left_out` and on the cycle
            line, with the text of its own N, no leg recorded), a leg that was due and did not run stays a skipped leg, status.txt counts legs alone - and the
            report's cadence line for each leg read from those very records. The unit checks of the plan, the rule for acceptance-rev8 on the single and the
            skips that stay skips are in `commands` (its quick checks included); `normal` holds the single's cycle_start.
  Two suites of this file in one WSL distro at once collide: the card guard scans every process of the distro, and a stand-in with
            CFT_SOAK_ARTIFACT in its environment makes the other suite's drivers refuse to start (guard_refused, rc 2, no records).

  resume   (parcel DR4, 2026-10-21) --resume counts coverage per tree class: the counting on synthetic files (each part of the report's key
            alone, an old run's trees derived from its commit, an unknown class never counted, the events), the planner held to the report's
            figures, the driver itself resuming a file from another host/ tree and from another rtl/ tree, and - when CARD_STRESS_RESUME_RUN
            names a directory holding a real file of the lead's stress run (his two nights', his three nights', or a later night's) - the planner over
            that real file, its expectations derived from the file itself (parcel P5, 2026-10-22) and the figures MEASURED on his two files held exactly
            only for those files, by sha256.

  wide     (parcel HXc, 2026-10-26) the 102 wide-format items of phase 1: the catalog (only with mpfr=True, after the 125) and its figures held to
            the real tool's output (hw/card_stress_fixtures/wx-*, the box's eight-slice counts of div128-hard and div256-hard among them), each kind's
            real log through parse_soak and the stand-in's lines held to it, --mpfr-prefix refused by name at the command line, the warnings' sorting,
            the plans, the items served and covered (dry), refused by name without --mpfr-prefix (dry), and the build line with MPFR=1 and its
            checks on the driver's real path over test doubles (POSIX: skipped by name elsewhere). Since 2026-10-27 (parcel HXb) also the 60
            wide clause-5 items after the 102: their catalog entries held to the real tool's output (hw/card_stress_fixtures/wc-*), each mode's
            real log through parse_soak and the stand-in's lines held to it, and clause5-soak's checks in the build scenario.
            Since parcel HXd (2026-10-27) the group also holds the format table (OP_FORMAT, Item.format: the table is the catalog's 80 ops - 68 before parcel HXb's twelve - and no other, each
            op's format is the C tools' - the 30 wide ops' READ from divsqrt_soak.c's table of modes - and an op with no format is refused by name) and, in the dry
            run of the wide items, the report's format column and group line and the page's reducer (it refuses the dry run by design, and reads its wide records
            with the flag turned off in a copy). The plants of HXd (CARD_STRESS_PLANT='HXd: ') also run the report's test (`plant_report`) and the page's
            (`plant_progress`, which lays out hw/ and site/ side by side so that a plant of site/nightly.html has its own page) on a plant's copy of the code.

  routine  (parcel M4X2, 2026-11-09) the nine routine items of host/tools/routine_sweep.c (parcel M4X) after the 287: the catalog (the 125 and the first 287 held, by hash of vars(), to
            f0e301c8's, whose tree is main's 69d97469; every field of the nine; the digests held to the real tool's `list` and the generator's manifest, both the box's, as fixtures rs-*; atan2's nine x through a table of
            the test's own), parse_routine_marks on nine real logs (the box's two software logs, the card's three, four made in WSL) and every damage it must refuse, the stand-in's lines held to
            the real ones and each of its misbehaviours through the parser, the driver's plans and guard, nine items served in a dry run with exp covered whole, the report's routine block and rates
            bucket and the reducer on that run, the refusal without --mpfr-prefix, and the build step on the driver's real path over test doubles (a fake generator that writes the box's real manifest,
            the stand-in as routine-sweep; POSIX): `routine images` and `mpfr routine-sweep`, red for a moved digest, a missing digest, another commit, a generator that fails or writes no manifest,
            a missing image, an oracle naming MPFR 4.1.0, a tool with no `list` and marks that are not the smoke's; python/figure_extracts.py's rule for the routine op words and host/Makefile's
            rule for routine-sweep. Plants: CARD_STRESS_PLANT='M4X2: ' (some also run the report's and the page's tests, as HXd's do).
            Parcel M3X2 (2026-11-24) added the pow family: the catalog is 344 with mpfr (the first 308 held by hash of vars() to f7a1ce95's, pow's and powr's 36 typed in this file from the study's lists, the n-keyed names
            having no item until parcel M3NR), the digests of the fifteen held to rs3-list.txt and rs3-images-manifest.txt, parse_routine_marks on the real pow logs (rs3-*) and its exact line (every damage refused,
            the line refused for any other op), the stand-in's lines for pow ops held to the real ones and each of its misbehaviours through the parser, the build step red by name on a moved pow digest, a `list` that lacks a pow row or an
            n-keyed row, and `--sweep-items pown-f32-n3-...` refused naming the table. Plants: CARD_STRESS_PLANT='M3X2: '.
            Parcel M3NR (2026-11-26) added the 14 n-keyed rows (pown's and rootn's at the seven n): the catalog was 358 with mpfr and the routine op words 71 then, the rows a literal typed in this file
            (DOC_N_ROWS), the 14 items after the 344 in the table's order, compound with no row then (not built at fp32 until parcel M3F3; see M3CR below) and `--sweep-items` of it refused then, a pown
            word at a row's n with another digest refused as any wrong digest is, the stand-in's `list` and its runs of the 14, and the build step red by name on a row's moved or missing digest line
            and on a `list` that lacks a row or gives another digest, in the driver's own tables. Plants: CARD_STRESS_PLANT='M3NR: '.
            Parcel M3CR (2026-11-27) added compound's seven rows (built at fp32 by parcel M3F3): the table has 21 rows (DOC_N_ROWS, typed), the catalog is 365 with mpfr and the routine op words 78,
            the stand-in's `list` has 36 lines (the fifteen and the 21, no `no image`), and `--sweep-items` of an n-keyed word at an n with no row (n = 4, any of the three names) is refused naming the table.
            Plants: CARD_STRESS_PLANT='M3CR: '.

  probe    (parcel TP, 2026-10-28) the card's rates and the probe leg: the driver's dry run with --rate-probe (the quad's tile 1 alone, then its four tiles together, one
            process a tile; the single's and the deep's one; kind `probe`, no sweep, no rate, no skipped leg), the same run without the flag (nothing recorded, built or
            written, the other legs and the sweep's coverage one for one the run with the probe's), what the probe does when the card misbehaves (a check red, no device,
            the software backend, an image without fp256), once an image a process and again after a resume, the deadline's estimate, the flag's arguments, and
            host/tools/rate_probe.c built against a libcft.a of the software backend and run with "-" (POSIX with cc and make: skipped by name elsewhere): its check passes,
            goes red under both sabotage modes, refuses by name what the library cannot run, and refuses a bad command line. The parser on three real logs
            (rp-sw*.txt) and what it refuses is in `parsers`; the real make with --rate-probe is in `buildreal`. Two development aids of the plants: CARD_STRESS_PLANT_EXCEPT=<text>
            leaves out the plants whose name contains <text> (`TP: ` is parcel TP's), and CARD_STRESS_PLANT_APPLY_ONLY=1 makes no copy and runs no scenario, only checks that
            every edit of every plant matches exactly once where it is (a way to see that a change moved no plant's anchor text).

  testfiles   (parcel TG, 2026-10-23) hw/test_card_stress_report.py and hw/test_card_stress_progress.py, each run as a process and made checks of this suite: a crash,
            a hang, a missing summary line, an exit status or a failed count above 0, each FAIL line; their SKIP lines are passed on as this suite's, by name and with the
            file's reason; eleven controls on stand-in files, run first, show those checks able to fail.

  P5 additions (2026-10-22, KL-39, KL-42, KL-23, KL-44, KL-32, KL-13), each in a group above: telemetry - the status file's telemetry line carries the
            sample's time and up to twelve values, and the report counts an HBM temperature's zeros by name and leaves them out of its range; chunk - every
            random slice of a DEFAULT run is held to the cases its tool prints (the real tools' logs, rnd-*.txt in hw/card_stress_fixtures, and the
            stand-in's own table), a short one is parse_error; build - the images' manifests (the lead's three real ones, as fixtures; refused or flagged,
            in-process and as dry runs over a scratch repository) and vectors/out (refused at the start); buildreal - the scratch tree is the files git
            tracks, so a built host/ does not fail the group, and a run with the selftest leg and no vectors/out is refused.

POSIX-only checks (the `nice` and `timeout` wrappers, a process that ignores SIGTERM) are
SKIPped by name on Windows and run under WSL or on the box. Everything runs niced by the
caller's choice; nothing here starts anything heavy. Prints one line a group and a last line
"card-stress test: N checks, F failed, S skipped".
"""
from __future__ import annotations

import atexit
import contextlib
import gzip
import hashlib
import importlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
# CARD_STRESS_TEST_ROOT: a copy of this file run from a plant's directory (see plants) reads the
# real tree's tool sources, not its own parent directory
ROOT = os.environ.get("CARD_STRESS_TEST_ROOT") or os.path.dirname(HERE)
sys.path.insert(0, HERE)
import card_stress_lib as L  # noqa: E402

POSIX = os.name == "posix"
FIX = os.path.join(HERE, "card_stress_fixtures")
# an image the driver's OWN environment names, as an operator's shell might: no host-pool job may inherit it
LEAKED_ARTIFACT = "/leaked/by/the/environment.xclbin"

CHECKS = 0
FAILS: list = []
SKIPS: list = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(f"{name}: {detail}")
        print(f"  FAIL  {name}  {detail}"[:400])
    return bool(ok)


def rmtree_force(path) -> None:
    """shutil.rmtree that also removes read-only files. The object files of a git repository are read-only, and on Windows
    shutil.rmtree(path, ignore_errors=True) leaves such a directory behind without a word (found 2026-10-20: thirteen of this
    parcel's own, each holding a scratch repository the tree tests made)."""
    def fix(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    try:
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=fix)
        else:
            shutil.rmtree(path, onerror=fix)
    except OSError:
        pass


def skip(name: str, why: str) -> None:
    SKIPS.append(f"{name}: {why}")
    print(f"  SKIP  {name} - {why}")


# ---------------------------------------------------------------------------------------
# the parsers
# ---------------------------------------------------------------------------------------

def fixture(name: str) -> str:
    with open(os.path.join(FIX, name), "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def fixture_job(index: dict, nm: str):
    """(op, lo, hi, mode) of the soak command a fixture was made with, read from INDEX.txt, so
    the slice a check holds a log to is the one the log was made over."""
    cmd = re.sub(r" \[\d+ s\]$", "", index[nm][1]).split()
    while cmd and (cmd[0] == "env" or "=" in cmd[0]):
        cmd.pop(0)
    return cmd[1], int(cmd[2], 0), int(cmd[3], 0), (cmd[4] if len(cmd) > 4 else None)


def raises(fn) -> bool:
    try:
        fn()
    except L.VerdictError:
        return True
    return False


def squash(text: str) -> str:
    """A source file with adjacent string literals joined, so a message the tool prints from
    two literals is found as one (C: "a" "b"; Python: "a" f"b"; shell is left as it is)."""
    return re.sub(r'"\s*\n\s*f?"', "", text)


def source_has(path: str, *frags: str) -> list:
    with open(os.path.join(ROOT, path), "r", encoding="utf-8", errors="replace") as fh:
        text = squash(fh.read())
    return [f for f in frags if f not in text]


def rp_standin_rate(op: str, fmt: str, tile: str) -> float:
    """The elements a second the rate-probe stand-in says (hw/card_stress_standin.py, probe_rate): THIS FILE'S OWN copy of its rule, so that a change of the stand-in's is seen
    and not followed. It is not a measurement: it differs by format (the narrower the faster), by op and by tile, so that a table built from it shows a row, a column or a tile
    read from the wrong place."""
    first = int(tile.split(",")[0]) if tile.split(",")[0].isdigit() else 0
    return float(8_000_000 // (1 + L.PROBE_FORMATS.index(fmt)) + 100_000 * L.PROBE_OPS.index(op) + 1_000 * first)


def group_parsers(tag: str = "") -> list:
    """Returns [(name, ok, detail)] so a plant can ask whether any check failed."""
    out: list = []

    def c(name: str, ok: bool, detail: str = "") -> None:
        out.append((name, bool(ok), detail))

    index = {}
    with open(os.path.join(FIX, "INDEX.txt"), "r", encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip() and not ln.startswith("#"):
                nm, rc, cmd = ln.rstrip("\n").split("\t", 2)
                index[nm] = (int(rc), cmd)

    def rc_of(nm: str) -> int:
        return index[nm][0]

    # -- api-test: a real log, and its damages
    t = fixture("api-test.txt")
    v = L.parse_api_test(t, rc_of("api-test.txt"))
    c("api-test real log: pass, failed 0", v.ok and v.counts == {"failed": 0})
    c("api-test: the log without its verdict line is refused",
      raises(lambda: L.parse_api_test(t.replace("api-test: all contract checks passed", ""), 0)))
    c("api-test: a doubled verdict line is refused",
      raises(lambda: L.parse_api_test(t + "api-test: all contract checks passed\n", 0)))
    c("api-test: a pass line with a nonzero exit status is refused", raises(lambda: L.parse_api_test(t, 1)))
    c("api-test: FAILED with exit 1 is a failure with its count",
      (lambda r: (not r.ok) and r.counts == {"failed": 3})(L.parse_api_test("x\napi-test: 3 FAILED\n", 1)))
    c("api-test: 'FAILED' with exit 0 is refused", raises(lambda: L.parse_api_test("api-test: 3 FAILED\n", 0)))
    c("api-test: a damaged line (contract chekcs) is refused",
      raises(lambda: L.parse_api_test(t.replace("contract checks", "contract chekcs"), 0)))

    # -- device-test: real logs of the four matrices (the software backend), and damages
    for nm, mode in (("dt-q8-sw.txt", "q8"), ("dt-n256-sw.txt", "full"), ("dt-r-sw.txt", "r"),
                     ("dt-b-sw.txt", "b")):
        t = fixture(nm)
        v = L.parse_device_test(t, rc_of(nm), mode)
        m = re.search(r"^(\d+) checks, 0 failed$", t, re.M)
        c(f"device-test {nm}: pass with the log's own count", v.ok and v.counts["checks"] == int(m.group(1)),
          str(v.counts))
        c(f"device-test {nm}: NOT TESTED and NOT RUN are the log's own, not defaults",
          v.counts.get("not_tested") == int(re.search(r"NOT TESTED (\d+)", t).group(1))
          and v.counts.get("not_run") == int(re.search(r"NOT RUN (\d+)", t).group(1)))
        c(f"device-test {nm}: no totals line is refused",
          raises(lambda t=t, mode=mode: L.parse_device_test(re.sub(r"(?m)^\d+ checks, \d+ failed$", "", t), 0, mode)))
        c(f"device-test {nm}: a doubled totals line is refused",
          raises(lambda t=t, mode=mode: L.parse_device_test(t + "\n5 checks, 0 failed\n", 0, mode)))
        c(f"device-test {nm}: no agreement line is refused",
          raises(lambda t=t, mode=mode: L.parse_device_test(
              re.sub(r"(?m)^the device and the software backend agree.*$", "", t), 0, mode)))
        c(f"device-test {nm}: failures beside the agreement line are refused",
          raises(lambda t=t, mode=mode: L.parse_device_test(
              re.sub(r"(?m)^(\d+) checks, 0 failed$", r"\1 checks, 2 failed", t), 1, mode)))
        c(f"device-test {nm}: pass with exit status 1 is refused",
          raises(lambda t=t, mode=mode: L.parse_device_test(t, 1, mode)))
    tq = fixture("dt-q8-sw.txt")
    f = L.parse_device_test(re.sub(r"(?m)^(\d+) checks, 0 failed$", r"\1 checks, 4 failed", tq)
                            .replace("the device and the software backend agree on every case that RAN, bits and flags", ""),
                            1, "q8")
    c("device-test: a failing log (4 failed, no agreement line, exit 1) is a failure with its count",
      (not f.ok) and f.counts["failed"] == 4)
    c("device-test: the NOT-lines summary and the agreement phrase must agree about absence",
      raises(lambda: L.parse_device_test(
          tq.replace("that RAN, bits and flags", ", bits and flags"), 0, "q8")))

    # -- device-test -i: built from the printf text (a real -i needs an xclbin), checked
    ident = ("libcft build x\n"
             "device: backend xrt, 4 tiles, contract 0x00000b00, formats fp32 fp64 fp128 fp256\n"
             "image: sha256 " + "ab" * 32 + ", 51714554 bytes, VERSION 0x00000b00, CAPS 0x19faffff, CAPS2 0x001877fc\n"
             "\n25 checks, 0 failed\nthe device image's identity holds\n")
    v = L.parse_device_test(ident, 0, "i")
    c("device-test -i: identity, tiles and counts read", v.ok and v.extra["tiles"] == 4
      and v.extra["image_sha256"] == "ab" * 32 and v.counts == {"checks": 25, "failed": 0})
    c("device-test -i: no identity line is refused", raises(lambda: L.parse_device_test(
        ident.replace("image: sha256", "image: sha25"), 0, "i")))
    c("device-test -i: 0 failed without the 'identity holds' line is refused", raises(lambda: L.parse_device_test(
        ident.replace("the device image's identity holds", ""), 0, "i")))

    # -- card-segrun: the printf text, and the card's own quoted line
    sg = ("  ok    the certificates made on this card: 695 checks, 0 failed, 0 skipped\n"
          "== card-segrun: 6 checks, 0 failed\n")
    v = L.parse_card_segrun(sg, 0)
    c("card-segrun: totals and the gate's counts", v.ok and v.counts == {"checks": 6, "failed": 0}
      and v.extra["gate_checks"] == 695 and v.extra["gate_skipped"] == 0)
    v = L.parse_card_segrun("== card-segrun: 6 checks, 1 failed\n   logs kept in /tmp/x\n", 1)
    c("card-segrun: a failure is a failure, and its kept directory is read", (not v.ok) and v.extra["kept_dir"] == "/tmp/x")
    c("card-segrun: no totals line is refused", raises(lambda: L.parse_card_segrun("  ok    something\n", 0)))
    c("card-segrun: a pass with exit status 1 is refused", raises(lambda: L.parse_card_segrun(sg, 1)))

    # -- seq_check --device: a real log (the software backend), and damages
    t = fixture("seq-sw.txt")
    v = L.parse_seq_check(t, rc_of("seq-sw.txt"), "sw")
    c("seq_check real log: pass, its own program counts", v.ok and v.counts["programs"] == 741
      and v.counts["refused_by_both"] == 259, str(v.counts))
    c("seq_check: the wrong device named is refused", raises(lambda: L.parse_seq_check(t, 0, "x.xclbin")))
    c("seq_check: the software backend's verdict (--device ignored) is refused",
      raises(lambda: L.parse_seq_check(t.replace("the device (sw) and the golden model agree on every program it ran",
                                                 "libcft and the golden model agree on every program"), 0, "sw")))
    c("seq_check: no verdict line is refused",
      raises(lambda: L.parse_seq_check(re.sub(r"(?m)^the device \(sw\) and the golden.*$", "", t), 0, "sw")))
    c("seq_check: no count line is refused",
      raises(lambda: L.parse_seq_check(re.sub(r"(?m)^\d+ programs run through both.*$", "", t), 0, "sw")))
    f = L.parse_seq_check("\n5 programs run through both implementations, 1 refused by both\n3 DISAGREEMENTS\n", 1, "sw")
    c("seq_check: DISAGREEMENTS is a failure with its count", (not f.ok) and f.counts["disagreements"] == 3)
    s2 = L.parse_seq_check("SKIP  the routine corpus (the eighth): mpmath is not installed here\n" + t, 0, "sw")
    c("seq_check: an inner SKIP is counted in the record, not hidden", s2.counts.get("inner_skips") == 1)

    # -- acceptance: a real log (the software backend), the card's quoted lines, damages
    t = fixture("acc-sw.txt")
    v = L.parse_acceptance(t, rc_of("acc-sw.txt"), device="sw")
    c("acceptance real log: pass, its own counts", v.ok and v.counts["entries"] == 1 and v.counts["checks"] == 16
      and v.counts["failed"] == 0, str(v.counts))
    t8 = fixture("acc-rev8-sw.txt")
    v = L.parse_acceptance(t8, rc_of("acc-rev8-sw.txt"), device="sw", rev8=True, target="u50-rev8-quad")
    c("acceptance rev8 real log (the software backend, --target u50-rev8-quad): pass, its own counts",
      v.ok and v.counts["entries"] == 1 and v.counts["checks"] == 27 and v.counts["reported_seconds"] == 87, str(v.counts))
    c("acceptance rev8: the rev7 set's parser refuses the rev8 log", raises(lambda: L.parse_acceptance(t8, 0, device="sw")))
    q = "acceptance rev8: 9 of 9 PASS on ~/cardday-rev8q/cft_hw_quad.xclbin as u50-rev8-quad (set); 115 checks ok, 0 failed, 353 s\n"
    v = L.parse_acceptance(q, 0, device="~/cardday-rev8q/cft_hw_quad.xclbin", rev8=True, target="u50-rev8-quad")
    c("acceptance rev8: docs/VALIDATION.md's card line (rev8q), read", v.ok and v.counts["entries"] == 9
      and v.counts["checks"] == 115 and v.counts["reported_seconds"] == 353)
    q2 = "acceptance: 20 of 20 PASS on ~/cardday-rev8a/cft_hw_single.xclbin (set); 174 checks ok, 0 failed, 371 s\n"
    v = L.parse_acceptance(q2, 0, device="~/cardday-rev8a/cft_hw_single.xclbin")
    c("acceptance: docs/VALIDATION.md's card line (rev8a, 20 of 20, 174 checks), read",
      v.ok and v.counts["entries"] == 20 and v.counts["checks"] == 174)
    c("acceptance: the other set's line is refused", raises(lambda: L.parse_acceptance(q, 0, device="~/cardday-rev8q/cft_hw_quad.xclbin")))
    c("acceptance: the wrong target is refused",
      raises(lambda: L.parse_acceptance(q, 0, device="~/cardday-rev8q/cft_hw_quad.xclbin", rev8=True, target="u50-rev8-deep")))
    c("acceptance: the wrong device is refused", raises(lambda: L.parse_acceptance(q2, 0, device="other.xclbin")))
    f = L.parse_acceptance(q2.replace("20 of 20", "19 of 20").replace("0 failed", "3 failed"), 1, device="~/cardday-rev8a/cft_hw_single.xclbin")
    c("acceptance: 19 of 20 with 3 failed is a failure", (not f.ok) and f.counts["failed"] == 3)
    c("acceptance: no verdict line is refused", raises(lambda: L.parse_acceptance("== verdicts\nPASS x\n", 0, device="sw")))

    # -- the soaks: real logs, the sabotage controls' failing logs, damages
    for nm, op, vm, art, exp in (("soak-sqrt32.txt", "sqrt32", "rne", None, 1048576),
                                 ("soak-div32.txt", "div32", "rne", None, None),
                                 ("c5-nextup32.txt", "nextup32", "-", None, 1048576 + 8),
                                 ("c5-rint32.txt", "rint32", "rne", None, 262144),
                                 ("c5-conv32to64.txt", "conv32to64", "rne", None, None)):
        t = fixture(nm)
        v = L.parse_soak(t, rc_of(nm), op, vm, art, exp)
        c(f"soak {nm}: pass, the log's own cases", v.ok and v.counts["value_mismatches"] == 0, str(v.counts))
        c(f"soak {nm}: no verdict line is refused", raises(lambda t=t, op=op, vm=vm, exp=exp: L.parse_soak(
            re.sub(r"(?m)^\S+ \S+: \d+ cases.*$", "", t), 0, op, vm, None, exp)))
        c(f"soak {nm}: another job's verdict (wrong op) is refused",
          raises(lambda t=t, vm=vm, exp=exp: L.parse_soak(t, 0, "nosuchop", vm, None, exp)))
        if exp is not None:
            c(f"soak {nm}: a slice whose case count is not the expected one is refused",
              raises(lambda t=t, op=op, vm=vm, exp=exp: L.parse_soak(t, 0, op, vm, None, exp + 1)))
        dev = t.replace("soaking the software backend", "soaking the DEVICE backend: /box/img.xclbin")
        c(f"soak {nm}: the DEVICE line (the source's format) is read and held to the image",
          L.parse_soak(dev, 0, op, vm, "/box/img.xclbin", exp).ok)
        c(f"soak {nm}: the software backend's line, for a job told to soak a card, is refused",
          raises(lambda t=t, op=op, vm=vm, exp=exp: L.parse_soak(t, 0, op, vm, "/box/img.xclbin", exp)))
        c(f"soak {nm}: a card soak that names another image is refused",
          raises(lambda dev=dev, op=op, vm=vm, exp=exp: L.parse_soak(dev, 0, op, vm, "/box/other.xclbin", exp)))
    c("soak: a random job with 0 cases is refused (no zero-case 'pass')",
      raises(lambda: L.parse_soak("soaking the software backend\ndiv32 rne: 0 cases, 0 value mismatches, 0 flag mismatches\n",
                                  0, "div32", "rne", None, None)))
    c("soak: 'library call failed' is refused as a verdict (the device did not answer)",
      raises(lambda: L.parse_soak("soaking the DEVICE backend: /a.xclbin\n  library call failed\n"
                                  "sqrt32 rne: 4096 cases, 0 value mismatches, 0 flag mismatches\n",
                                  1, "sqrt32", "rne", "/a.xclbin", 1 << 20)))
    c("soak: ... and the driver classifies that log as the card not answering",
      L.classify_infra("soaking the DEVICE backend: /a.xclbin\n  library call failed\n") == "no_device")
    for nm, op, vm, exp, ncase, vmis, fmis in (("soak-sqrt32-sab.txt", "sqrt32", "rne", 65536, 65536, 65536, 0),
                                               ("c5-rint32-sab.txt", "rint32", "rne", 65536, 65536, 32, 0)):
        t = fixture(nm)
        v = L.parse_soak(t, rc_of(nm), op, vm, None, exp)
        c(f"soak {nm}: the sabotage control's real failing log is a failure with its counts and operands",
          (not v.ok) and v.counts["cases"] == ncase and v.counts["value_mismatches"] == vmis
          and v.counts["flag_mismatches"] == fmis and len(v.extra["disagreements"]) >= 3
          and all(re.search(r"a=0x[0-9a-f]+", d) for d in v.extra["disagreements"]), str(v.counts))
        c(f"soak {nm}: a failing log with exit status 0 is refused", raises(lambda t=t, op=op, vm=vm, exp=exp:
                                                                         L.parse_soak(t, 0, op, vm, None, exp)))

    parsers_exhaustive(c, index, rc_of)

    # -- cft-selftest and cft-resident: the source's text
    c("cft-selftest: '1224915 cases checked'", L.parse_selftest("1224915 cases checked\n", 0).counts == {"cases": 1224915})
    c("cft-selftest: CONFORMANCE FAILED is a failure", not L.parse_selftest("CONFORMANCE FAILED: x\n", 1).ok)
    c("cft-selftest: 0 cases is refused", raises(lambda: L.parse_selftest("0 cases checked\n", 0)))
    c("cft-selftest: silence is refused", raises(lambda: L.parse_selftest("", 0)))
    ok = "every row: status clean, the same bytes on every unit, on repeat, and in software\n"
    c("cft-resident: pass", L.parse_resident(ok, 0).ok)
    c("cft-resident: '2 row(s) FAILED a check' is a failure", L.parse_resident("2 row(s) FAILED a check\n", 1).counts == {"failed": 2})
    c("cft-resident: silence is refused", raises(lambda: L.parse_resident("", 0)))

    # -- the parsers' wording is in the tools' own sources
    for path, frags in (
            ("host/tests/api_test.c", ["api-test: all contract checks passed\\n", "api-test: %d FAILED\\n"]),
            ("host/tests/device_test.c", ["\\n%d checks, %d failed\\n", "the device image's identity holds\\n",
                                          "the device and the software backend agree on every case that RAN, bits and flags\\n",
                                          "not on this device, each named above: NOT COMPARED %d format%s, %d buffers leg%s, "
                                          "%d opcode%s and %d other leg%s; NOT TESTED %d; NOT RUN %d\\n",
                                          "image: sha256 %s, %llu bytes, VERSION 0x%08x, CAPS 0x%08x",
                                          "device: backend %s, %u tile%s, contract 0x%08x, formats"]),
            ("hw/card-segrun.sh", ['== card-segrun: $checks checks, $failed failed',
                                   "the certificates made on this card: "]),
            ("host/tests/seq_check.py", ["programs run through both implementations, ",
                                         "agree on every program it ran: deposits, counts, flags and status, and every lane byte where asked; "
                                         "it refused by name every program needing a bit it does not publish"]),
            ("programs/acceptance.py", ["checks ok, {T.bad} failed, ", "'made' if args.write else 'PASS'"]),
            ("host/tools/divsqrt_soak.c", ["%s %s: %llu cases, %llu value mismatches, %llu flag mismatches\\n",
                                           "soaking the %s backend%s%s\\n", "  library call failed\\n"]),
            ("host/tools/clause5_soak.c", ["%s %s: %llu cases, %llu value mismatches, %llu flag mismatches\\n",
                                           "soaking the %s backend%s%s\\n", "  library call failed in %s\\n"]),
            ("host/tools/cft_selftest.c", ["cases checked\\n"]),
            ("host/tools/cft_resident.cpp", ["every row: status clean, the same bytes on every unit, on repeat, and in software",
                                             "row(s) FAILED a check"])):
        missing = source_has(path, *frags)
        c(f"{path}: every wording a parser reads is in the source", not missing, f"not found: {missing}")
    # -- rate-probe (parcel TP, 2026-10-28): host/tools/rate_probe.c on the software backend ("-"), three real logs (INDEX.txt), and what the parser refuses
    grid = [(o, f) for f in L.PROBE_FORMATS for o in L.PROBE_OPS]
    t = fixture("rp-sw.txt")
    v, why = rp_parse_ok(lambda: L.parse_rate_probe(t, rc_of("rp-sw.txt")))
    c("rate-probe real log: pass, 28 rows timed, none refused, none red, the grid whole (every op at every format, once)",
      v is not None and v.ok and v.counts == {"rows": 28, "timed": 28, "refused": 0, "red": 0}
      and [(r["op"], r["format"]) for r in v.extra["rows"]] == grid and all(r["check"] == "ok" and r["rate"] > 0 and r["tile"] == "none" for r in v.extra["rows"]), why)
    c("rate-probe: the header's seconds and tile are read, and the backend is the software one",
      v is not None and v.extra["seconds_a_row"] == 0.05 and v.extra["tile"] == "none" and v.extra["backend"] == "software" and v.notes == [], why)
    ts = fixture("rp-sw-sab.txt")
    vs, why = rp_parse_ok(lambda: L.parse_rate_probe(ts, rc_of("rp-sw-sab.txt")))
    c("rate-probe: the tool's own negative control (CFT_RATE_PROBE_SABOTAGE=1) is a failing run: not ok, 28 red, every row one element different, the sabotage said in the notes",
      vs is not None and not vs.ok and vs.counts == {"rows": 28, "timed": 28, "refused": 0, "red": 28} and rc_of("rp-sw-sab.txt") == 1
      and all(r["check"] == "red" and r["mismatched"] == 1 for r in vs.extra["rows"]) and any("SABOTAGE" in n for n in vs.notes), why)
    tn = fixture("rp-sw-fp128max.txt")
    vn, why = rp_parse_ok(lambda: L.parse_rate_probe(tn, rc_of("rp-sw-fp128max.txt")))
    c("rate-probe: a library without fp256 refuses the seven fp256 rows BY NAME (CFT_ERR_UNSUPPORTED), times the other 21, and a refusal is not a failure",
      vn is not None and vn.ok and vn.counts == {"rows": 28, "timed": 21, "refused": 7, "red": 0}
      and [(r["op"], r["format"], r["refused"]) for r in vn.extra["rows"] if "refused" in r] == [(o, "fp256", "CFT_ERR_UNSUPPORTED") for o in L.PROBE_OPS]
      and all("rate" not in r for r in vn.extra["rows"] if "refused" in r) and len(vn.notes) == 7, why)
    c("rate-probe: the log of a clean run with a nonzero exit status, and of the sabotaged one with 0, are both refused",
      rp_raises(lambda: L.parse_rate_probe(t, 1)) and rp_raises(lambda: L.parse_rate_probe(ts, 0)))
    c("rate-probe: a log with no verdict line is refused", rp_raises(lambda: L.parse_rate_probe(t.replace("rate-probe: every check ok\n", ""), 0)))
    c("rate-probe: a log with two verdict lines is refused", rp_raises(lambda: L.parse_rate_probe(t + "rate-probe: A CHECK FAILED\n", 0)))
    c("rate-probe: a summary that does not count the rows is refused", rp_raises(lambda: L.parse_rate_probe(t.replace("28 timed", "27 timed"), 0)))
    c("rate-probe: a grid with a row left out is refused (a probe that left rows out without saying so proves less than it claims)",
      rp_raises(lambda: L.parse_rate_probe(re.sub(r"^rate-probe: row op=add format=fp256 .*\n", "", t, flags=re.M).replace("28 rows, 28 timed", "27 rows, 27 timed"), 0)))
    c("rate-probe: a row twice is refused", rp_raises(lambda: L.parse_rate_probe(t.replace("rate-probe: row op=mul format=fp32", "rate-probe: row op=div format=fp32", 1), 0)))
    c("rate-probe: a row for an op or a format the probe does not have is refused", rp_raises(lambda: L.parse_rate_probe(t.replace("op=add format=fp256", "op=pow format=fp256"), 0))
      and rp_raises(lambda: L.parse_rate_probe(t.replace("op=add format=fp256", "op=add format=fp16"), 0)))
    c("rate-probe: a rate that is not its elements over its seconds is refused", rp_raises(lambda: L.parse_rate_probe(re.sub(r"rate=\d+\.\d", "rate=999999999.9", t, count=1), 0)))
    c("rate-probe: a row that times nothing is refused", rp_raises(lambda: L.parse_rate_probe(re.sub(r"elements=\d+", "elements=0", t, count=1), 0)))
    red1 = t.replace("check=ok", "check=red", 1).replace("0 refused, 0 red", "0 refused, 1 red").replace("every check ok", "A CHECK FAILED")
    c("rate-probe: a red check without its mismatch clause is refused (the summary and the verdict agreeing with the rows, so that this rule alone refuses it), and so is a mismatch clause on an ok check",
      rp_raises(lambda: L.parse_rate_probe(red1, 1)) and rp_raises(lambda: L.parse_rate_probe(ts.replace(" mismatched=1", "", 1), 1))
      and rp_raises(lambda: L.parse_rate_probe(t.replace("check=ok", "check=ok mismatched=1 flags_device=0x00 flags_software=0x00", 1), 0)))
    tf = re.sub(r"^rate-probe: row op=div format=fp32 .*$", "rate-probe: row op=div format=fp32 tile=none timed_call_failed=CFT_ERR_TIMEOUT after=3 why=a call did not complete",
                t, count=1, flags=re.M).replace("28 timed, 0 refused, 0 red", "27 timed, 0 refused, 1 red").replace("every check ok", "A CHECK FAILED")
    vf, why = rp_parse_ok(lambda: L.parse_rate_probe(tf, 1))
    c("rate-probe: a timed call that failed is a red row (not timed, not refused), the leg a failure, and the library's error name and the calls it got through are kept",
      vf is not None and not vf.ok and vf.counts == {"rows": 28, "timed": 27, "refused": 0, "red": 1}
      and vf.extra["rows"][0].get("timed_call_failed") == "CFT_ERR_TIMEOUT" and vf.extra["rows"][0]["after"] == 3 and vf.extra["rows"][0]["check"] == "red" and "rate" not in vf.extra["rows"][0], why)
    c("rate-probe: a row for another tile than the header's is refused", rp_raises(lambda: L.parse_rate_probe(t.replace("tile=none elements", "tile=3 elements", 1), 0)))
    c("rate-probe: a verdict that says ok over a red row, and one that says failed over none, are refused",
      rp_raises(lambda: L.parse_rate_probe(ts.replace("A CHECK FAILED", "every check ok"), 0)) and rp_raises(lambda: L.parse_rate_probe(t.replace("every check ok", "A CHECK FAILED"), 1)))
    c("rate-probe: a probe asked to open an image that says it opened the software backend (or another image) is refused, and so is a device where software was asked for",
      rp_raises(lambda: L.parse_rate_probe(t, 0, "/x/quad.xclbin")) and rp_raises(lambda: L.parse_rate_probe(t.replace("backend software", "backend DEVICE /x/quad.xclbin"), 0))
      and rp_raises(lambda: L.parse_rate_probe(t.replace("backend software", "backend DEVICE /x/other.xclbin"), 0, "/x/quad.xclbin"))
      and rp_parse_ok(lambda: L.parse_rate_probe(t.replace("backend software", "backend DEVICE /x/quad.xclbin"), 0, "/x/quad.xclbin"))[0] is not None)
    allref = re.sub(r"^(rate-probe: row op=\S+ format=\S+ tile=\S+) elements=.*$", r"\1 refused=CFT_ERR_UNSUPPORTED why=none", t, flags=re.M).replace("28 timed, 0 refused", "0 timed, 28 refused")
    c("rate-probe: a run that refused every row, and so measured nothing, is refused (it is neither a pass nor a rate)", rp_raises(lambda: L.parse_rate_probe(allref, 0)))
    missing = source_has("host/tools/rate_probe.c", "rate-probe: backend %s%s%s\\n", "rate-probe: N %d, %g s a row, tile %s%s\\n",
                         "rate-probe: row op=%s format=%s tile=%s elements=%llu seconds=%.4f rate=%.1f", " check=ok\\n",
                         " check=red mismatched=%d flags_device=0x%02x flags_software=0x%02x\\n", "refused=%s why=%s\\n", "timed_call_failed=%s after=%llu why=%s\\n",
                         "rate-probe: %d rows, %d timed, %d refused, %d red\\n", "every check ok", "A CHECK FAILED", ", SABOTAGE (one bit flipped)")
    c("host/tools/rate_probe.c: every wording the rate-probe parser reads is in the source", not missing, f"not found: {missing}")
    import card_stress_standin as ST
    c("rate-probe: the stand-in's grid is the library's, op for op and format for format", ST.PROBE_OPS == L.PROBE_OPS and ST.PROBE_FORMATS == L.PROBE_FORMATS)
    rp_rate = rp_standin_rate
    for tile, art in (("1", "/x/quad.xclbin"), ("all", "/x/single.xclbin")):
        sp = subprocess.run([sys.executable, "-B", os.path.join(HERE, "card_stress_standin.py"), "rate-probe", "--", "host/rate-probe", art, "2"], capture_output=True, text=True,
                            env=dict(os.environ, **({"CFT_XRT_TILES": tile} if tile != "all" else {}), CFT_STANDIN_SCENARIO="", CFT_STANDIN_STATE=""), timeout=60)
        vp, why = rp_parse_ok(lambda: L.parse_rate_probe(sp.stdout, sp.returncode, art))
        c(f"rate-probe: the stand-in's lines (tile {tile}) are the grammar the parser reads, whole, and their rates are the stand-in's own",
          vp is not None and vp.ok and vp.counts == {"rows": 28, "timed": 28, "refused": 0, "red": 0} and vp.extra["tile"] == tile
          and all(abs(r["rate"] - rp_rate(r["op"], r["format"], tile)) < 0.001 * r["rate"] for r in vp.extra["rows"]), why or sp.stderr[-200:])
    return out


SOAK_EXH_LINE = re.compile(r"^(\S+) (\S+): (\d+) cases, (\d+) value mismatches, (\d+) flag mismatches, "
                           r"(\d+) encodings, (\d+) skipped$", re.M)


def c_array_len(src_text: str, decl: str) -> int:
    """Entries of the C array whose declaration starts with `decl`: the numbers between its braces."""
    i = src_text.index(decl)
    body = src_text[src_text.index("{", i) + 1:src_text.index("}", i)]
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    return len([x for x in body.replace("\n", " ").split(",") if x.strip()])


def parse_ok(fn):
    """(Verdict, '') or (None, the VerdictError's text): a check about a log that SHOULD parse must go red when the parser
    refuses it, not crash the whole group."""
    try:
        return fn(), ""
    except L.VerdictError as e:
        return None, str(e)


def rp_raises(fn) -> bool:
    """raises(), for the rate-probe parser (parcel TP): a refusal BY NAME is a VerdictError. Any other exception is a parser that crashed on the log, which is no refusal:
    the check goes red and the group goes on (a plant that makes the parser crash is caught at the check about that refusal, not by a crash of the group)."""
    try:
        fn()
    except L.VerdictError:
        return True
    except Exception:
        return False
    return False


def rp_parse_ok(fn):
    """parse_ok(), for the same: (Verdict, '') or (None, why), why being the refusal's text or the crash's name."""
    try:
        return fn(), ""
    except L.VerdictError as e:
        return None, str(e)
    except Exception as e:
        return None, f"the parser crashed: {type(e).__name__}: {e}"


def parsers_exhaustive(c, index: dict, rc_of) -> None:
    """The clause-5 soak's exhaustive conversion and scaleB modes (the -all and -wide jobs; parcel EX) on
    REAL logs of the software backend. Their verdict line says what they covered, ", E encodings, S
    skipped", and a slice is held to it exactly: E the slice's encodings, and cases + S the checks an
    encoding takes times E. Every refusal below is shown on a real log with one thing changed."""
    items = {it.name: it for it in L.sweep_items()}
    standin = os.path.join(HERE, "card_stress_standin.py")
    good = (("c5x-conv32to64-all.txt", "conv32to64-all"), ("c5x-cvtto32-all.txt", "cvtto32-all-rup"),
            ("c5x-cvtto32-all-nan.txt", "cvtto32-all-rne"), ("c5x-cvtfrom32-all.txt", "cvtfrom32-all-rup"),
            ("c5x-cvtfrom64-all.txt", "cvtfrom64-all-rtz"), ("c5x-scaleb32-all.txt", "scaleb32-all-rdn"),
            ("c5x-scaleb32-wide.txt", "scaleb32-wide-rup"))
    for nm, iname in good:
        it = items[iname]
        op, lo, hi, mode = fixture_job(index, nm)
        t = fixture(nm)
        m = SOAK_EXH_LINE.search(t)
        c(f"exhaustive {nm}: the real verdict line carries the encodings and skipped clause", m is not None)
        if m is None:
            continue
        cases, enc, skp = int(m.group(3)), int(m.group(6)), int(m.group(7))
        exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)
        c(f"exhaustive {nm}: made by the command line of {iname} (its job word and mode word)",
          (op, mode) == (it.op, it.mode) and m.group(1) == it.op and m.group(2) == it.verdict_mode)
        v, why = parse_ok(lambda: L.parse_soak(t, rc_of(nm), it.op, it.verdict_mode, None, exp, cover))
        c(f"exhaustive {nm}: pass, with the log's own cases, encodings and skipped",
          v is not None and v.ok and v.counts == {"cases": cases, "value_mismatches": 0, "flag_mismatches": 0,
                                                  "encodings": enc, "skipped": skp}, why or str(v.counts))
        c(f"exhaustive {nm}: the encodings are the slice's {hi - lo}, and cases + skipped are "
          f"{it.per_encoding} for each", enc == hi - lo and cases + skp == it.per_encoding * (hi - lo),
          f"{cases} + {skp} vs {it.per_encoding} x {hi - lo}")
        if it.exact:
            c(f"exhaustive {nm}: the catalog's expected_cases is the real tool's count, and nothing was skipped",
              exp == cases and skp == 0, f"{exp} vs {cases}, skipped {skp}")
        else:
            c(f"exhaustive {nm}: cases are not a function of the slice (expected_cases is None): coverage is "
              f"the encodings alone plus the identity", exp is None and cover is not None)
        for what, tweak in (("longer by one encoding", dict(cover, encodings=hi - lo + 1)),
                            ("shorter by one encoding", dict(cover, encodings=hi - lo - 1)),
                            ("with one more check an encoding", dict(cover, per_encoding=it.per_encoding + 1)),
                            ("with one fewer check an encoding", dict(cover, per_encoding=it.per_encoding - 1))):
            c(f"exhaustive {nm}: a slice {what} than the log is refused",
              raises(lambda tweak=tweak: L.parse_soak(t, 0, it.op, it.verdict_mode, None, exp, tweak)))
        if it.exact:
            c(f"exhaustive {nm}: a count of cases one more than the real one is refused",
              raises(lambda: L.parse_soak(t, 0, it.op, it.verdict_mode, None, exp + 1, cover)))
        line = m.group(0)
        for what, bad in (("its encodings clause removed", line.replace(f", {enc} encodings, {skp} skipped", "")),
                          ("one encoding fewer printed", line.replace(f", {enc} encodings,", f", {enc - 1} encodings,")),
                          ("one case more printed", line.replace(f": {cases} cases,", f": {cases + 1} cases,")),
                          ("one skipped pair more printed", line.replace(f", {skp} skipped", f", {skp + 1} skipped"))):
            c(f"exhaustive {nm}: the log with {what} is refused",
              raises(lambda bad=bad: L.parse_soak(t.replace(line, bad), 0, it.op, it.verdict_mode, None, exp, cover)))
        c(f"exhaustive {nm}: no verdict line is refused", raises(lambda: L.parse_soak(
            t.replace(line, ""), 0, it.op, it.verdict_mode, None, exp, cover)))
        c(f"exhaustive {nm}: a doubled verdict line is refused", raises(lambda: L.parse_soak(
            t + line + "\n", 0, it.op, it.verdict_mode, None, exp, cover)))
        c(f"exhaustive {nm}: another job's verdict (wrong op) is refused", raises(lambda: L.parse_soak(
            t, 0, "nosuchop", it.verdict_mode, None, exp, cover)))
        dev = t.replace("soaking the software backend", "soaking the DEVICE backend: /box/img.xclbin")
        pv, why = parse_ok(lambda: L.parse_soak(dev, 0, it.op, it.verdict_mode, "/box/img.xclbin", exp, cover))
        c(f"exhaustive {nm}: the DEVICE line is read and held to the image; the software line, for a card job, is refused",
          pv is not None and pv.ok
          and raises(lambda: L.parse_soak(t, 0, it.op, it.verdict_mode, "/box/img.xclbin", exp, cover))
          and raises(lambda: L.parse_soak(dev, 0, it.op, it.verdict_mode, "/box/other.xclbin", exp, cover)), why)
        # the stand-in must print what the real tool prints for the same slice
        argv = [sys.executable, standin, "soak", "--", "host/clause5-soak", op, str(lo), str(hi)] + ([mode] if mode else [])
        p = subprocess.run(argv, capture_output=True, text=True, timeout=60)
        sm = SOAK_EXH_LINE.search(p.stdout)
        c(f"exhaustive {nm}: the dry-run stand-in prints the real tool's line for this slice "
          f"({'whole' if it.exact else 'the encodings, and cases + skipped'})",
          sm is not None and sm.group(1, 2, 4, 5, 6) == m.group(1, 2, 4, 5, 6)
          and (sm.group(0) == m.group(0) if it.exact else int(sm.group(3)) + int(sm.group(7)) == cases + skp),
          (sm.group(0) if sm else p.stdout[-200:]) + " | " + m.group(0))
    t = fixture("c5x-cvtto32-all-nan.txt")
    v, why = parse_ok(lambda: L.parse_soak(t, 0, "cvtto32-all", "rne", None, None,
                                           items["cvtto32-all-rne"].cover_spec(0x7FC00000, 0x7FC01000)))
    c("exhaustive cvtto32-all: a slice that compared nothing because every pair was skipped (all NaN) is a pass "
      "with 0 cases, not 'the tool ran nothing'", v is not None and v.ok and v.counts["cases"] == 0 and v.counts["skipped"] == 4 * 4096
      and raises(lambda: L.parse_soak(t, 0, "cvtto32-all", "rne", None, None,
                                      dict(items["cvtto32-all-rne"].cover_spec(0x7FC00000, 0x7FC01000), encodings=4095))), why)
    for nm, iname in (("c5x-conv32to64-all-sab.txt", "conv32to64-all"), ("c5x-cvtto32-all-sab.txt", "cvtto32-all-rne"),
                      ("c5x-cvtfrom32-all-sab.txt", "cvtfrom32-all-rne"), ("c5x-cvtfrom64-all-sab.txt", "cvtfrom64-all-rne"),
                      ("c5x-scaleb32-all-sab.txt", "scaleb32-all-rne"), ("c5x-scaleb32-wide-sab.txt", "scaleb32-wide-rne")):
        it = items[iname]
        op, lo, hi, mode = fixture_job(index, nm)
        t = fixture(nm)
        m = SOAK_EXH_LINE.search(t)
        exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)
        v, why = parse_ok(lambda: L.parse_soak(t, rc_of(nm), it.op, it.verdict_mode, None, exp, cover))
        c(f"exhaustive {nm}: the sabotage control's real failing log is a failure with its counts, its slice's "
          f"encodings and operands", v is not None and (not v.ok) and v.counts["value_mismatches"] == int(m.group(4)) > 0
          and v.counts["encodings"] == hi - lo and len(v.extra["disagreements"]) >= 3
          and all(re.search(r"a=0x[0-9a-f]+", d) for d in v.extra["disagreements"]), why or str(v.counts))
        c(f"exhaustive {nm}: a failing log with exit status 0 is refused",
          raises(lambda: L.parse_soak(t, 0, it.op, it.verdict_mode, None, exp, cover)))
        c(f"exhaustive {nm}: a failing log whose slice ran one encoding short is refused, not recorded as a failure",
          raises(lambda: L.parse_soak(t, 1, it.op, it.verdict_mode, None, exp, dict(cover, encodings=hi - lo + 1))))
    c("exhaustive: a probe-degraded job (the directed modes not honoured: 0 cases, 0 encodings) is refused for any slice",
      raises(lambda: L.parse_soak("soaking the software backend\nscalbn probe: directed-mode values NOT honoured; this job is "
                                  "covered by rne + the model matrix\nscaleb32-all rtz: 0 cases, 0 value mismatches, 0 flag "
                                  "mismatches, 0 encodings, 0 skipped\n", 0, "scaleb32-all", "rtz", None,
                                  items["scaleb32-all-rtz"].expected_cases(0, 1 << 20),
                                  items["scaleb32-all-rtz"].cover_spec(0, 1 << 20))))
    c("exhaustive: the older tool's line (no clause) is refused for a job that must say what it covered, and is still read "
      "for the jobs that do not", raises(lambda: L.parse_soak(
          "soaking the software backend\nscaleb32-all rdn: 4456448 cases, 0 value mismatches, 0 flag mismatches\n", 0,
          "scaleb32-all", "rdn", None, items["scaleb32-all-rdn"].expected_cases(0, 1 << 18),
          items["scaleb32-all-rdn"].cover_spec(0, 1 << 18)))
      and (parse_ok(lambda: L.parse_soak(fixture("c5-rint32.txt"), 0, "rint32", "rne", None, 262144))[0] or L.Verdict(False, {})).ok)
    # the catalog's per-encoding counts are the tool's own constants (read from its source)
    with open(os.path.join(ROOT, "host", "tools", "clause5_soak.c"), "r", encoding="utf-8") as fh:
        src = fh.read()
    n17 = c_array_len(src, "static const int64_t SCALEB_N32[]")
    lo_e = int(re.search(r"#define WIDE_LO \((-?\d+)\)", src).group(1))
    hi_e = int(re.search(r"#define WIDE_HI (\d+)", src).group(1))
    nb = c_array_len(src, "static const int64_t BEYOND[]")
    c("exhaustive: PER_ENCODING's scaleb counts are the C source's lists: 17 directed exponents, the range "
      f"{lo_e}..{hi_e} and its {nb} witnesses", L.PER_ENCODING["scaleb32-all"] == n17 == 17
      and L.PER_ENCODING["scaleb32-wide"] == (hi_e - lo_e + 1) + nb == 568 and (lo_e, hi_e) == (-278, 277))
    import importlib
    st_mod = importlib.import_module("card_stress_standin")       # HERE is on sys.path
    c("exhaustive: the stand-in's per-encoding table is the library's", st_mod.EXH_PER == L.PER_ENCODING)


# ---------------------------------------------------------------------------------------
# a Driver, read but not run: the legs' command lines
# ---------------------------------------------------------------------------------------

def script_job_lines(env_vars: dict):
    """The job lines hw/run-c5-soak.sh would run: its job-list block, lifted out of the script and run by bash
    with the given variables (as the script sets them), printing one tuple a line: (name, op, a, b, mode or
    None). None when there is no bash."""
    bash = shutil.which("bash")
    if not bash:
        return None
    with open(os.path.join(ROOT, "hw", "run-c5-soak.sh"), "r", encoding="utf-8") as fh:
        text = fh.read()
    a = text.index("\n{\n", text.index("# ---- job list")) + 1
    b = text.index('} > "$OUT/joblist"', a)
    pre = "set -euo pipefail\n" + "".join(f'{k}="{v}"\n' for k, v in env_vars.items())
    p = subprocess.run([bash, "-c", pre + text[a:b + 1]], capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise SystemExit(f"the script's job-list block did not run: {p.stderr[-300:]}")
    rows = []
    for ln in p.stdout.splitlines():
        w = ln.split()
        rows.append((w[0], w[1], int(w[2]), int(w[3]), w[4] if len(w) > 4 else None))
    return rows


def catalog_checks(c, mod, d, q) -> None:
    """The driver's catalog of the soaks' campaigns, and the exhaustive conversion and scaleB items parcel EX
    added to it: their order, their per-encoding counts, their command lines, which of them reach the tile, and
    that the campaign script's own job lines are the catalog's, item for item."""
    L = mod.L                    # the lib the driver under test imported (a plant's copy has its own)
    items = L.sweep_items()
    by_name = {it.name: it for it in items}
    new = (["conv32to64-all"] + [f"cvtto32-all-{m}" for m in L.MODES5]
           + [f"cvtfrom32-all-{m}" for m in L.MODES4] + [f"cvtfrom64-all-{m}" for m in L.MODES4]
           + [f"scaleb32-all-{m}" for m in L.MODES4] + [f"scaleb32-wide-{m}" for m in L.MODES4])
    names = [it.name for it in items]
    i0 = names.index("class32") + 1
    c("catalog: the 22 exhaustive conversion and scaleB items follow class32, in the script's order",
      names[i0:i0 + 22] == new, str(names[i0:i0 + 22]))
    camp = items[:90]                 # the scripts' campaign; the coverage wave's 35 index-based items are appended after it
    exh = [it for it in camp if it.kind == "exhaustive"]
    c("catalog: the scripts' campaign is the first 90 items - 36 exhaustive (the 14 of the last run and the 22 new) and 54 random, "
      "none gone - and the coverage wave's 35 exhaustive hard-case and class-level items follow it",
      len(items) == 125 and len(exh) == 36 and len(camp) - len(exh) == 54 and all(it.kind == "random" for it in items[i0 + 22:90])
      and all(it.kind == "exhaustive" and it.level in ("hard", "class") for it in items[90:]),
      f"{len(exh)} exhaustive of the first {len(camp)}, {len(items)} in all")
    c("catalog: the new items have per-encoding counts 1, 4, 2, 2, 17, 568; only cvtto32-all has no fixed case count",
      [(by_name[n].per_encoding, by_name[n].exact) for n in ("conv32to64-all", "cvtto32-all-rne", "cvtfrom32-all-rup",
                                                              "cvtfrom64-all-rdn", "scaleb32-all-rtz", "scaleb32-wide-rne")]
      == [(1, True), (4, False), (2, True), (2, True), (17, True), (568, True)])
    c("catalog: only the new items say what they covered (the 14 older exhaustive items and every random one do not)",
      sorted(it.name for it in camp if it.per_encoding is not None and it.name not in new) == []
      and all(by_name[n].per_encoding is not None for n in new))
    c("catalog: a probe that allows rne alone leaves the new cvtfrom and scaleB items rne alone and cvtto32-all its five",
      [it.name for it in L.sweep_items(("rne",), ("rne",)) if it.name in new]
      == ["conv32to64-all"] + [f"cvtto32-all-{m}" for m in L.MODES5] + ["cvtfrom32-all-rne", "cvtfrom64-all-rne",
                                                                          "scaleb32-all-rne", "scaleb32-wide-rne"])
    # which items reach the tile: the library's own classification, read from its source
    cft_h = open(os.path.join(ROOT, "host", "include", "cft.h"), "r", encoding="utf-8", errors="replace").read()
    c5_c = open(os.path.join(ROOT, "host", "src", "clause5.c"), "r", encoding="utf-8", errors="replace").read()
    flat = re.sub(r"\s+", " ", re.sub(r"^\s*\*", " ", cft_h, flags=re.M))
    c("reach: the library's own classification says what it says: COMPOSED (cft_rint, cft_scaleb, cft_cmp_sig) and "
      "HOST (everything else), and that cft_div and cft_sqrt are composed", "COMPOSED (cft_rint, cft_scaleb, cft_cmp_sig)" in flat
      and "HOST (everything else)" in flat and "the composed operations (cft_div, cft_sqrt, cft_rint, cft_scaleb" in flat)
    heads = {"rint": "roundToIntegral: composed", "scaleb": "scaleB: composed", "conv": "format conversion: host",
             "cvt": "integer conversions: host", "logb": "logB: host", "next": "nextUp / nextDown: host",
             "class": "classification: host", "rem": "remainder: host"}
    c("reach: host/src/clause5.c's section headings are the ones this classification was read from",
      all(f"/* ---- {h}" in c5_c for h in heads.values()))
    fam = {"sqrt": L.TILE, "div": L.TILE, "rint": L.TILE, "scaleb": L.TILE, "conv": L.HOST, "cvt": L.HOST,
           "logb": L.HOST, "next": L.HOST, "class": L.HOST, "rem": L.HOST}
    bad = [(it.name, it.reach) for it in items
           if it.reach != fam[re.match(r"(sqrt|div|rint|scaleb|conv|cvt|logb|next|class|rem)", it.op).group(1)]]
    c("reach: every item is marked as its operation's family is (sqrt, div, rint, scaleb: tile; conversions, "
      "next, logb, class, rem: host)", not bad, str(bad[:4]))
    c("reach: the table has no operation the catalog does not use; of the scripts' 90 items 43 reach the tile and 47 do not, and "
      "of the coverage wave's 35, 22 do (13 hard-case, 9 class-level: rint64-class and scaleb64-class) and 13 do not",
      set(L.OP_REACH) == {it.op for it in L.sweep_items(mpfr=True)} and sum(it.reach == L.TILE for it in camp) == 43
      and sum(it.reach == L.HOST for it in camp) == 47
      and sum(it.reach == L.TILE for it in items[90:]) == 22 and sum(it.reach == L.HOST for it in items[90:]) == 13
      and sum(it.reach == L.TILE for it in items) == 65,
      f"{sorted(set(L.OP_REACH) ^ {it.op for it in L.sweep_items(mpfr=True)})}")
    c("reach: of the 54 random items 25 reach the tile (div32, div64, sqrt64 x4 each; rint64 x5; scaleb32, scaleb64 x4 "
      "each) and 29 are host; of the 36 exhaustive items of the scripts' campaign 18 and 18",
      [(k, r, sum(it.kind == k and it.reach == r for it in camp))
       for k in ("random", "exhaustive") for r in (L.TILE, L.HOST)]
      == [("random", "tile", 25), ("random", "host", 29), ("exhaustive", "tile", 18), ("exhaustive", "host", 18)]
      and sorted({it.op for it in items if it.kind == "random" and it.reach == L.TILE})
      == ["div32", "div64", "rint64", "scaleb32", "scaleb64", "sqrt64"]
      and "rem32" in {it.op for it in items if it.reach == L.HOST} and "rem64" in {it.op for it in items if it.reach == L.HOST})
    c5_head = c5_c[:c5_c.index("#include")]
    c("reach: cft_rem is HOST by the header of host/src/clause5.c ('HOST - cft_convert, the integer conversions, cft_logb, "
      "cft_next_*, cft_class, cft_total_order*, cft_rem') and by its code (no cft_run in its section)",
      re.search(r"HOST - cft_convert, the integer conversions, cft_logb, cft_next_\*,\s*\*\s*cft_class, cft_total_order\*, cft_rem\.", c5_head) is not None
      and "cft_run(" not in c5_c[c5_c.index("/* ---- remainder: host"):c5_c.index("The magnitude forms of minimum and maximum")])
    # a wave job for a new item: its command line, what the verdict must cover, what the record says
    d.items = items
    d.rate = {}
    # a HOST item is planned for the pool (the cpu pseudo-image, reach host), never for the card; a TILE item for the card
    H = L.HOST
    wave = d.plan_wave(d.cpu, 3600, 1, ["cvtto32-all-rup"], H)
    j = wave[0]
    b = d.soak_binary(j["item"])
    c("a wave job for cvtto32-all-rup: clause5-soak cvtto32-all <lo> <hi> rup, over the probe size from 0",
      j["argv"] == [b, "cvtto32-all", "0", str(j["units"]), "rup"] and j["units"] == d.a.probe_cases, str(j["argv"]))
    c("... it must cover its slice's encodings at 4 checks an encoding, with no fixed case count, and its record says "
      "reach host", j["cover"] == {"encodings": j["units"], "per_encoding": 4} and j["expected"] is None
      and j["sweep"]["reach"] == "host", str((j["cover"], j["expected"], j["sweep"])))
    j = d.plan_wave(d.cpu, 3600, 1, ["conv32to64-all"], H)[0]
    c("a wave job for conv32to64-all: no mode word, exactly one case an encoding, record reach host",
      j["argv"] == [b, "conv32to64-all", "0", str(j["units"])] and j["expected"] == j["units"]
      and j["cover"] == {"encodings": j["units"], "per_encoding": 1} and j["sweep"]["reach"] == "host", str(j["argv"]))
    j = d.plan_wave(q, 3600, 1, ["scaleb32-wide-rdn"])[0]
    c("a wave job for scaleb32-wide-rdn: 568 checks an encoding, record reach tile",
      j["argv"][1:] == ["scaleb32-wide", "0", str(j["units"]), "rdn"] and j["expected"] == 568 * j["units"]
      and j["cover"]["per_encoding"] == 568 and j["sweep"]["reach"] == "tile")
    j = d.plan_wave(q, 3600, 1, ["rint32-rne"])[0]
    c("a wave job for an older exhaustive item is as it was (the encodings, no coverage clause) and says reach tile",
      j["expected"] == j["units"] and j["cover"] is None and j["sweep"]["reach"] == "tile")
    j = d.plan_wave(d.cpu, 3600, 1, ["nextup32"], H)[0]
    c("nextup32 still expects its 8 edge cases beyond the slice, reach host",
      j["expected"] == j["units"] + 8 and j["cover"] is None and j["sweep"]["reach"] == "host")
    j = d.plan_wave(d.cpu, 3600, 1, ["cvtfrom64-rne"], H)[0]
    c("a random item's job records its reach, has no coverage clause to check, and is held to the cases its tool prints for the count asked "
      "(KL-23: four a count for cvtfrom64; a default run held no random slice to anything before 2026-10-22)",
      j["cover"] is None and j["expected"] == 4 * j["sweep"]["count"] and j["sweep"]["reach"] == "host" and "count" in j["sweep"])
    j = d.plan_wave(d.cpu, 3600, 1, ["nextup64"], H)[0]
    c("... nextup64's is the count and its eight edge cases; cvtto32's is None, by name (its cases are the draws'); random scaleB's is the count "
      "rounded up by whole batches of 4096 operands against its 17 exponents, the default tools' batch",
      j["expected"] == j["sweep"]["count"] + 8 and d.plan_wave(d.cpu, 3600, 1, ["cvtto32-rne"], H)[0]["expected"] is None
      and (lambda js: js["expected"] == (lambda n: sum(min(n - 69632 * k, 4096) * 17 for k in range(-(-n // 69632))))(js["sweep"]["count"]))
      (d.plan_wave(q, 3600, 1, ["scaleb32-rne"])[0]))
    # the campaign script's own job lines are the catalog's, item for item, in order, with its seeds and slices
    def compare_script(label, env_vars, probe_limited):
        rows = script_job_lines(env_vars)
        if rows is None:
            skip(f"catalog: {label}", "no bash on this host")
            return
        # the clause-5 items the SCRIPT runs: the hard-case and class-level items are the driver's own, appended by the coverage wave
        cat = [it for it in (L.sweep_items(("rne",), ("rne",)) if probe_limited else L.sweep_items())
               if it.tool == "clause5" and it.level not in ("hard", "class")]
        order: list = []
        for r in rows:
            if (r[1], r[4]) not in order:
                order.append((r[1], r[4]))
        c(f"catalog: {label}: the script's job lines run the catalog's clause-5 items in the catalog's order",
          order == [(it.op, it.mode) for it in cat], f"{len(order)} vs {len(cat)}; first difference "
          f"{next(((a, b2) for a, b2 in zip(order, [(it.op, it.mode) for it in cat]) if a != b2), None)}")
        okslices = okseed = True
        why = ""
        for it in cat:
            mine = [r for r in rows if (r[1], r[4]) == (it.op, it.mode)]
            if it.kind == "exhaustive":
                n = int(env_vars["WIDE_SLICES"]) if it.op == "scaleb32-wide" else int(env_vars["SLICES"])
                span = int(env_vars.get("QUICK_WIDE_SPAN" if it.op == "scaleb32-wide" else "QUICK_SPAN", 1 << 32))
                if not (len(mine) == n and mine[0][2] == 0 and mine[-1][3] == span
                        and all(mine[k][3] == mine[k + 1][2] for k in range(n - 1))
                        and len({r[3] - r[2] for r in mine}) == 1
                        and [r[0] for r in mine] == [f"{it.name}-{k}" for k in range(n)]):
                    okslices, why = False, f"{it.name}: {len(mine)} slices {mine[:1]}"
            elif len(mine) != 1 or mine[0][3] != it.base_seed or mine[0][0] != it.name:
                okseed, why = False, f"{it.name}: {mine[:1]} vs seed {it.base_seed:#x}"
        c(f"catalog: {label}: every exhaustive item's slices tile its span, and every random item has the script's seed",
          okslices and okseed, why)

    compare_script("full campaign", dict(SLICES=64, WIDE_SLICES=1024, RANDN=30000000, SCALEB_MODES="rne rtz rdn rup",
                                         CVTFROM_MODES="rne rtz rdn rup", WIDE_MODES="rne rtz rdn rup"), False)
    compare_script("QUICK campaign", dict(SLICES=4, QUICK_SPAN=1 << 24, WIDE_SLICES=4, QUICK_WIDE_SPAN=1 << 16, RANDN=2000000,
                                          SCALEB_MODES="rne rtz rdn rup", CVTFROM_MODES="rne rtz rdn rup",
                                          WIDE_MODES="rne rtz rdn rup"), False)
    compare_script("campaign with every directed probe failed (rne alone)",
                   dict(SLICES=64, WIDE_SLICES=1024, RANDN=30000000, SCALEB_MODES="rne", CVTFROM_MODES="rne",
                        WIDE_MODES="rne"), True)


def exhaustive_conversion_items(L) -> list:
    """The 22 exhaustive conversion and scaleB items parcel EX added, in the catalog's order: none of them is in --quick's
    own four (sqrt32-rne, rint32-rne, div32-rne, nextup32), which is the case that misled 2026-10-19's smoke."""
    return (["conv32to64-all"] + [f"cvtto32-all-{m}" for m in L.MODES5] + [f"cvtfrom32-all-{m}" for m in L.MODES4]
            + [f"cvtfrom64-all-{m}" for m in L.MODES4] + [f"scaleb32-all-{m}" for m in L.MODES4]
            + [f"scaleb32-wide-{m}" for m in L.MODES4])


def quick_checks(c, mod, tmp: str, imgs: dict) -> None:
    """--quick's revision-8 leg and sweep, read off a Driver without running it (parcel DR1, 2026-10-20): the routine entry the
    smoke now runs on the quad; --quick with --sweep-items, which used to plan only quick's own four items, so that every wave
    was empty whenever none was named and the log said the campaign was finished; and why a wave is empty, said by cause."""
    L = mod.L
    q, s, dp = imgs["quad"], imgs["single"], imgs["deep"]

    def drv(*extra):
        a = mod.parse_args(["--out", os.path.join(tmp, "quick"), "--quick", "--root", ROOT, "--rev8-images",
                            os.path.join(tmp, "quick-imgs"), "--disk-extra", ""] + list(extra))
        d = mod.Driver(a)
        d.items = L.sweep_items()
        return d

    d0 = drv()
    r8 = d0.leg_cmd("acceptance-rev8", q, 1)
    only = r8.argv[r8.argv.index("--only") + 1].split(",")
    c("quick: the quad's revision-8 leg is phi4_extended_fp64 and one routine entry (no compile), with --lib",
      only == ["phi4_extended_fp64", "lotkavolterra-rk4-tangent-fp64"] and "--lib" in r8.argv, str(only))
    rd, ls = d0.leg_cmd("acceptance-rev8", dp, 1), d0.plan_battery(s, 1)
    c("quick: the deep's revision-8 leg, whose one entry compiles for 40 minutes and is not cached, is a SKIPPED leg naming --quick (it is planned: a leg that "
      "was due and could apply and did not run); the single's is left out of the battery, with its rule's text",
      isinstance(rd, mod.Skip) and rd.reason.startswith("--quick:") and "acceptance-rev8" in d0.plan_battery(dp, 1)[0]
      and "acceptance-rev8" not in ls[0] and "no entry for u50-rev8" in ls[1].get("acceptance-rev8", ""), str(getattr(rd, "reason", rd)))
    byname = {it.name: it for it in d0.items}
    c("quick: without --sweep-items the sweep is still its own: four items on the quad, sqrt32-rne then rint32-rne on a single; "
      "all TILE items now (the fourth was nextup32, a host item, which is the pool's)",
      d0.quick_items(q, 0) == ["sqrt32-rne", "rint32-rne", "div32-rne", "rint64-rne"]
      and [d0.quick_items(s, 0), d0.quick_items(s, 1)] == [["sqrt32-rne"], ["rint32-rne"]]
      and all(byname[n].reach == L.TILE for n in d0.quick_items(q, 0)), str(d0.quick_items(q, 0)))
    c("quick: the pool's own list is host items only: a plain exhaustive one (with edge cases), one that says what it covered, "
      "and a random one", list(mod.QUICK_HOST_ITEMS) == ["nextup32", "conv32to64-all", "rem32"]
      and all(byname[n].reach == L.HOST for n in mod.QUICK_HOST_ITEMS))
    ex = exhaustive_conversion_items(L)
    c("quick: the 22 exhaustive conversion and scaleB items are 22, and not one is in quick's own four", len(ex) == 22
      and not set(ex) & {"sqrt32-rne", "rint32-rne", "div32-rne", "rint64-rne"})
    # --quick with --sweep-items: the named items, in the order named; the shuffle shows "named", not "the catalog's"
    named = ex[::-1]
    d1 = drv("--sweep-items", ",".join(named))
    forced = d1.quick_items(q, 0)
    wave = d1.plan_wave(q, 3600, 4, forced)
    c("quick with --sweep-items: the quad's wave is four jobs, one a tile, on the first four items named in the order named "
      "(none of them one of quick's own)", forced == named[:4] and [(j["tile"], j["item"].name) for j in wave]
      == [(1, named[0]), (2, named[1]), (3, named[2]), (4, named[3])], str([j["item"].name for j in wave]))
    for j in wave:
        d1.served[j["item"].name] = 1                       # as run_wave counts a slice served
    w5 = d1.plan_wave(s, 3600, 1, d1.quick_items(s, 0))
    d1.served[named[4]] = 1
    w6 = d1.plan_wave(s, 3600, 1, d1.quick_items(s, 1))
    c("quick with --sweep-items: a single image takes one item a wave, the least served first - the next two items named, "
      "not the first four again", [j["item"].name for j in w5 + w6] == named[4:6] and [j["tile"] for j in w5 + w6] == [None, None],
      str([j["item"].name for j in w5 + w6]))
    d2 = drv("--sweep-items", f"{ex[14]},{ex[14]},{ex[15]}")
    c("quick with --sweep-items: a name given twice is one item, and fewer items than tiles are fewer jobs",
      d2.quick_items(q, 0) == [ex[14], ex[15]] and len(d2.plan_wave(q, 3600, 4, d2.quick_items(q, 0))) == 2)
    d1.disabled_items = {named[0]: "x"}
    d1.intervals = {named[1]: [(0, L.EXH)]}
    c("quick with --sweep-items: an item that is disabled or covered is passed over, and the wave takes the least served "
      "of the rest (named[0..4] are served and named[0], [1] are out; of the eight TILE items named, [5] to [7] are unserved "
      "and then [2]; the host items named are the pool's, not the card's)",
      d1.quick_items(q, 0) == [named[5], named[6], named[7], named[2]], str(d1.quick_items(q, 0)))
    # a fixed list with a disabled item no longer loses the whole wave
    d3 = drv()
    d3.disabled_items = {"sqrt32-rne": "x"}
    w3 = d3.plan_wave(q, 3600, 4, d3.quick_items(q, 0))
    c("quick: one disabled item in quick's own four no longer empties the quad's wave: the other three run, on their own tiles",
      [(j["tile"], j["item"].name) for j in w3] == [(2, "rint32-rne"), (3, "div32-rne"), (4, "rint64-rne")], str(w3))
    # an empty wave says why: the campaign is finished only when it is. (ex[14..17] are scaleb32-all, TILE items; ex[0..13] are
    # host items, the pool's, which the card is not asked to run - the checks after d8)
    d4 = drv("--sweep-items", f"{ex[14]},{ex[17]}")
    d4.intervals = {ex[14]: [(0, L.EXH)], ex[17]: [(0, 1 << 31), (1 << 31, L.EXH)]}
    f4 = d4.quick_items(q, 0)
    why4, cause4 = d4.why_no_wave(f4)
    c("empty wave, every item named is covered: the campaign IS finished, and says so for the items named, with how many",
      f4 == [] and d4.plan_wave(q, 3600, 4, f4) == [] and cause4 == "finished"
      and why4 == "nothing left to run for the items named by --sweep-items: all 2 are exhaustive and covered", why4)
    d5 = drv("--sweep-items", f"{ex[14]},{ex[15]}")
    d5.disabled_items = {ex[14]: "3 slices in a row gave no readable verdict", ex[15]: "3 slices in a row gave no readable verdict"}
    f5 = d5.quick_items(q, 0)
    why5, cause5 = d5.why_no_wave(f5)
    c("empty wave, every item disabled: NOT finished, and the sentence names the cause and the items",
      d5.plan_wave(q, 3600, 4, f5) == [] and cause5 == "blocked" and "NOT finished" in why5 and "2 disabled" in why5
      and ex[14] in why5 and "nothing left to run" not in why5, why5)
    d6 = drv("--sweep-items", f"{ex[14]},{ex[15]}")
    d6.intervals = {ex[14]: [(0, L.EXH)]}
    d6.disabled_items = {ex[15]: "x"}
    why6, cause6 = d6.why_no_wave(d6.quick_items(q, 0))
    c("empty wave, one covered and one disabled: NOT finished, and both causes are named",
      cause6 == "blocked" and "1 covered" in why6 and "1 disabled" in why6, why6)
    d7 = drv("--sweep-items", ",".join(ex))
    old = ["sqrt32-rne", "rint32-rne", "div32-rne", "rint64-rne"]
    why7, cause7 = d7.why_no_wave(old)
    c("empty wave, the case of 2026-10-19: quick's own four planned with --sweep-items naming 22 others: every one is "
      "outside --sweep-items, NOT finished, and nothing is called covered",
      d7.plan_wave(q, 3600, 4, old) == [] and cause7 == "blocked" and "4 outside --sweep-items" in why7
      and "NOT finished" in why7 and "covered" not in why7 and "nothing left to run" not in why7, why7)
    d8 = drv("--sweep-items", "scaleb32-wide-rtz")
    d8.items = L.sweep_items(("rne",), ("rne",), ("rne",))
    why8, cause8 = d8.why_no_wave(d8.quick_items(q, 0))
    c("empty wave, an item named that this run's probes ruled out: it says so by name",
      cause8 == "blocked" and "not in this run's catalog" in why8 and "scaleb32-wide-rtz" in why8, why8)
    # verifier-VDR1 (b-1): "finished" is decided over the campaign, not over the wave's own list
    d9 = drv()
    d9.intervals = {"sqrt32-rne": [(0, L.EXH)]}
    f9 = d9.quick_items(s, 0)
    why9, cause9 = d9.why_no_wave(f9)
    c("empty wave, a single image whose sqrt32-rne is covered: its list plans no job while sqrt32-rtz is still to run, and "
      "the sentence says the campaign is NOT finished and what remains, not that nothing is left",
      f9 == ["sqrt32-rne"] and d9.plan_wave(s, 3600, 1, f9) == []
      and [j["item"].name for j in d9.plan_wave(s, 3600, 1, None)] == ["sqrt32-rtz"]
      and cause9 == "blocked" and "NOT finished" in why9 and "1 covered: sqrt32-rne" in why9
      and "can still run (sqrt32-rtz," in why9 and "nothing left to run" not in why9, why9)
    # ... and the smoke goes on to the single's second item when its first cannot run (881bbcb stopped at the empty wave)
    import contextlib
    import io
    d10 = drv()
    d10.intervals = {"sqrt32-rne": [(0, L.EXH)]}
    asked: list = []
    d10.guard = lambda waiting_ok: None
    d10.run_wave = lambda img, wave: asked.append([j["item"].name for j in wave]) or []
    with contextlib.redirect_stdout(io.StringIO()):
        d10.sweep_phase(s, 20.0)
    c("quick: a single image whose first item cannot run goes on to its second (rint32-rne) in the same smoke",
      asked == [["rint32-rne"]], str(asked))
    # a HOST item is the CPU pool's, not the card's: the card's wave never takes one, and the sentence for an empty wave names it so
    # (not covered, not disabled, and not "a defect in this driver")
    d11 = drv("--sweep-items", f"{ex[14]},{ex[0]}")
    d11.intervals = {ex[14]: [(0, L.EXH)]}
    why11, cause11 = d11.why_no_wave(d11.quick_items(q, 0))
    c("empty wave, a covered tile item and a host item named: the host item is called the CPU pool's - not covered, not a defect - "
      "and the campaign is NOT finished (the pool has work)", d11.quick_items(q, 0) == [] and cause11 == "blocked"
      and "1 covered" in why11 and "1 a host item the CPU pool runs, not the card" in why11 and "defect" not in why11
      and "nothing left to run" not in why11, why11)
    d12 = drv("--sweep-items", f"{ex[0]},{ex[1]}")
    c("only host items named: the card's wave is empty by design (quick_items gives none, plan_wave plans none), whatever is served",
      d12.quick_items(q, 0) == [] and d12.plan_wave(q, 3600, 4, []) == [] and d12.plan_wave(q, 3600, 4, [ex[0]]) == [])


def group_commands(src: str = HERE) -> list:
    out: list = []

    def c(name: str, ok: bool, detail: str = "") -> None:
        out.append((name, bool(ok), detail))

    sys.path.insert(0, src)
    import importlib
    # a plant's copy has its own card_stress_lib: the driver module must import THAT, not the cached real one
    saved_lib = sys.modules.pop("card_stress_lib", None) if os.path.abspath(src) != os.path.abspath(HERE) else None
    mod = importlib.import_module("card_stress")
    tmp = tempfile.mkdtemp(prefix="cs-cmd-")
    try:
        a = mod.parse_args(["--out", os.path.join(tmp, "o"), "--until", "2099-01-01 00:00", "--root", ROOT,
                            "--rev8-images", os.path.join(tmp, "imgs")])
        d = mod.Driver(a)
        imgs = {}
        for n, (dflt, tiles, target, sha) in mod.IMAGES.items():
            im = mod.Image(n, f"/box/{n}.xclbin", tiles, target, sha)
            im.sha = sha
            imgs[n] = im
        q, s, dp = imgs["quad"], imgs["single"], imgs["deep"]
        x = q.path

        def argv(leg, img=q, visit=1):
            r = d.leg_cmd(leg, img, visit)
            return r if isinstance(r, mod.Skip) else r.argv

        c("api-test: host/api-test", argv("api-test")[-1].endswith(os.path.join("host", "api-test")))
        c("dt-i: run-device-test.sh IMAGE -i", argv("dt-i")[-3:] == [os.path.join(ROOT, "hw", "run-device-test.sh"), x, "-i"],
          str(argv("dt-i")))
        c("dt-q8: -q -n 8", argv("dt-q8")[-3:] == ["-q", "-n", "8"])
        c("dt-full: -n 4096", argv("dt-full")[-2:] == ["-n", "4096"])
        c("dt-r: -r", argv("dt-r")[-1] == "-r")
        c("dt-b: -b -n 4096", argv("dt-b")[-3:] == ["-b", "-n", "4096"])
        c("card-segrun: hw/card-segrun.sh IMAGE", argv("card-segrun")[-2].endswith("card-segrun.sh") and argv("card-segrun")[-1] == x)
        sq = argv("seq-check")
        c("seq-check: --trials 250 on the four formats, --device IMAGE",
          "--trials" in sq and sq[sq.index("--trials") + 1] == "250" and sq[sq.index("--formats") + 1:sq.index("--formats") + 5]
          == ["fp32", "fp64", "fp128", "fp256"] and sq[sq.index("--device") + 1] == x)
        ac = argv("acceptance")
        c("acceptance: acceptance.py --device IMAGE (the whole rev7 set)", ac[-2:] == ["--device", x] and "--only" not in ac)
        r8 = argv("acceptance-rev8")
        only = r8[r8.index("--only") + 1].split(",")
        c("acceptance-rev8 on the quad: --set rev8 --target u50-rev8-quad --images DIR",
          r8[r8.index("--set") + 1] == "rev8" and r8[r8.index("--target") + 1] == "u50-rev8-quad" and "--images" in r8)
        c("acceptance-rev8 on the quad: eight workloads and the twelve routine entries, the two long compiles left out",
          len(only) == 20 and "riccati_extended_fp64" not in only and "gray_scott_extended_fp64" not in only
          and all(e in only for e in mod.REV8_ROUTINE_ENTRIES), str(only))
        c("acceptance-rev8 on the quad: the routine entries make the leg name --lib, this tree's host/libcft.so (the "
          "XRT-linked one the build step checked)",
          "--lib" in r8 and r8[r8.index("--lib") + 1] == os.path.join(os.path.abspath(ROOT), "host", "libcft.so"), str(r8[-4:]))
        left = d.left_out("acceptance-rev8", s, 1)
        c("acceptance-rev8: the single has no entry (programs/acceptance.py, REV8), so the leg cannot apply to it and every visit's battery LEAVES IT OUT, "
          "naming the target and the rule - it is not planned, so it is no skipped leg - and a leg_cmd asked for it anyway answers a Skip with that text",
          bool(left) and "no entry for u50-rev8" in left and "(programs/acceptance.py, REV8)" in left
          and all("acceptance-rev8" not in d.plan_battery(s, v)[0] and d.plan_battery(s, v)[1].get("acceptance-rev8") == left
                  and d.left_out("acceptance-rev8", s, v) == left and argv("acceptance-rev8", s, v).reason == left for v in (1, 2, 3, 4)),
          str(left))
        c("acceptance-rev8: the quad's and the deep's first visit plan it and leave nothing out",
          all("acceptance-rev8" in d.plan_battery(i, 1)[0] and d.plan_battery(i, 1)[1] == {} for i in (q, dp)))
        c("acceptance-rev8: the deep's one entry is a 40-minute compile with no cache, so it is SKIPPED by name: planned on every visit, a skipped leg of its own, "
          "not a leg left out",
          isinstance(argv("acceptance-rev8", dp), mod.Skip) and "gray_scott_extended" in argv("acceptance-rev8", dp).reason
          and all("acceptance-rev8" in d.plan_battery(dp, v)[0] for v in (1, 2, 3, 4)))
        t_uncached = d.leg_cmd("acceptance-rev8", q, 1).timeout
        os.makedirs(os.path.join(tmp, "imgs"), exist_ok=True)
        for e in mod.REV8_ENTRIES["u50-rev8-quad"] + mod.REV8_ENTRIES["u50-rev8-deep"]:
            if e in mod.REV8_ROUTINE_ENTRIES:
                continue                   # a routine entry's files are committed: nothing of it is ever in the cache
            for ext in (".cftp", ".bank"):
                open(os.path.join(tmp, "imgs", e + ext), "w").close()
        r8c = d.leg_cmd("acceptance-rev8", q, 1)
        c("acceptance-rev8: with every workload cached the quad runs twenty-one, riccati and the twelve routine entries "
          "included, and the timeout drops its compile allowance", len(r8c.argv[r8c.argv.index("--only") + 1].split(",")) == 21
          and r8c.timeout == t_uncached - mod.REV8_FIRST_COMPILE_ALLOWANCE, f"{r8c.timeout} vs {t_uncached}")
        c("acceptance-rev8: the routine entries are never 'uncached' (their image and bank are committed files): with "
          "the workloads cached the timeout is the leg's own, not the leg's plus the 4-hour compile allowance",
          r8c.timeout == float(mod.DEFAULT_TIMEOUTS["acceptance-rev8"]), str(r8c.timeout))
        r8d = d.leg_cmd("acceptance-rev8", dp, 1)
        c("acceptance-rev8: with the cache the deep runs gray_scott_extended, and names no --lib (no routine entry)",
          not isinstance(r8d, mod.Skip) and "--lib" not in r8d.argv)
        plan = {v: d.plan_battery(q, v) for v in range(1, 8)}
        c("selftest: every third visit of an image: it is in the battery of visits 1, 4 and 7 and LEFT OUT of 2, 3, 5 and 6, each time with the text "
          "'every 3 visits of an image; this is visit N' - not planned, so no skip and no leg",
          [("selftest" in plan[v][0]) for v in plan] == [True, False, False, True, False, False, True]
          and all(plan[v][1] == {"selftest": f"every 3 visits of an image; this is visit {v}"} for v in (2, 3, 5, 6))
          and all(plan[v][1] == {} for v in (1, 4, 7)), str({v: plan[v][1] for v in plan}))
        c("selftest: a visit's battery is the run's battery in its order less what the visit leaves out, and the quad's visits leave out nothing but the selftest",
          all(plan[v][0] == [x for x in mod.BATTERY if x not in plan[v][1]] for v in plan) and all(set(plan[v][1]) <= {"selftest"} for v in plan))
        c("selftest: a leg_cmd asked for it on a visit that leaves it out answers a Skip with the same text (run_cycle never asks: its plan has left it out); "
          "on a visit that plans it, a command",
          [isinstance(d.leg_cmd("selftest", q, v), mod.Skip) for v in (1, 2, 3, 4)] == [False, True, True, False]
          and d.leg_cmd("selftest", q, 2).reason == plan[2][1]["selftest"])
        e2 = mod.Driver(mod.parse_args(["--out", os.path.join(tmp, "o2"), "--until", "2099-01-01 00:00", "--root", ROOT, "--rev8-images",
                                        os.path.join(tmp, "imgs"), "--every", "acceptance=2,selftest=1"]))
        c("--every LEG=N sets a leg's cadence: acceptance=2 plans it on visits 1 and 3 and leaves it out of 2, with N in the text; selftest=1 plans it on every visit",
          [("acceptance" in e2.plan_battery(q, v)[0]) for v in (1, 2, 3)] == [True, False, True]
          and e2.plan_battery(q, 2)[1] == {"acceptance": "every 2 visits of an image; this is visit 2"}
          and all("selftest" in e2.plan_battery(q, v)[0] for v in (1, 2, 3)))
        # the skips that are skips stay skips: a leg that was due and could apply and did not run is a leg of status skipped, on every visit
        dd = mod.Driver(a)
        dd.disabled_legs["selftest"] = "cft-selftest does not link XRT (ldd)"
        c("a disabled leg is never left out: the selftest, disabled, stays in the battery of visit 2 too, and leg_cmd skips it by name with the build's reason on "
          "every visit, as before",
          all("selftest" in dd.plan_battery(q, v)[0] and "selftest" not in dd.plan_battery(q, v)[1] for v in (1, 2, 3))
          and [dd.leg_cmd("selftest", q, v).reason for v in (1, 2, 3)] == ["cft-selftest does not link XRT (ldd)"] * 3)
        c("timeouts: every leg has one, from the card's measured times with a floor",
          all(mod.DEFAULT_TIMEOUTS[leg] >= 300 for leg in mod.BATTERY))
        ok8, why8 = rev8_table_matches(mod)
        c("REV8_ENTRIES is acceptance.py's table: REV8's ten workloads then REV8_ROUTINES' twelve, entry for entry and target "
          "for target (read from its source), and acceptance.py has no other REV8 name this test has not been shown", ok8, why8)
        # the sweep's argv is the soak scripts' job line, one slice
        d.items = L.sweep_items()
        d.rate = {}
        wave = d.plan_wave(q, 3600, 4)
        c("a wave on the quad is four jobs, one a tile (CFT_XRT_TILES 1..4), on four different items",
          [j["tile"] for j in wave] == [1, 2, 3, 4] and len({j["item"].name for j in wave}) == 4)
        c("a wave on a single is one job, no tile pin", [j["tile"] for j in d.plan_wave(s, 3600, 1)] == [None])
        c("the first slice is the probe size, then the measured rate sizes the next",
          wave[0]["units"] == a.probe_cases)
        d.rate["sqrt32@quad"] = 2.0e5
        w2 = d.plan_wave(q, 3600, 1)
        c("a measured rate of 2e5 cases/s and a 600 s target make a slice of 2e5*600 rounded down to whole 2^20 atoms",
          w2[0]["item"].name == "sqrt32-rne" and w2[0]["units"] == (int(2.0e5 * 600) // L.ATOM) * L.ATOM, str(w2[0]["units"]))
        d.rate["sqrt32@quad"] = 2.0e6
        c("a rate high enough for more than 2^28 in the target is held at 2^28",
          d.plan_wave(q, 3600, 1)[0]["units"] == 1 << 28)
        c("near the deadline the slice is sized to the time left, not the target",
          d.plan_wave(q, 60, 1)[0]["slice_secs"] == 45.0)
        names = [it.name for it in d.items]
        c("the campaign has run-soak.sh's 5 exhaustive sqrt32 and 12 random divsqrt items first",
          names[:5] == [f"sqrt32-{m}" for m in L.MODES5] and names[5] == "div32-rne" and names[16] == "sqrt64-rup")
        catalog_checks(c, mod, d, q)
        quick_checks(c, mod, tmp, imgs)
        # the guard's matching rules, on synthetic command lines (what is a card user and what is not)
        def user(*args):
            return mod.card_user({"pid": 0, "ppid": 0, "args": list(args)})

        c("guard rules: device-test, run-device-test.sh, card-segrun.sh, card-identity.sh with an xclbin ARE card users",
          all(user(*a) for a in (("/x/device-test", "/i/q.xclbin", "-q"), ("bash", "hw/run-device-test.sh", "/i/q.xclbin", "-i"),
                                 ("bash", "hw/card-segrun.sh", "/i/q.xclbin"), ("bash", "hw/card-identity.sh", "/i/q.xclbin"))))
        c("guard rules: rate-probe (parcel TP, the probe leg's tool) with an xclbin IS a card user, as a tool named with .exe too, and with - (the software backend) it is NOT",
          bool(user("host/rate-probe", "/i/q.xclbin", "2")) and bool(user("/x/rate-probe.exe", "/i/q.xclbin", "2")) and not user("host/rate-probe", "-", "2"))
        c("guard rules: acceptance.py, seq_check.py and cft-segrun with --device <xclbin> ARE; with sw, sw:N or cft:// they are NOT",
          all(user(*a) for a in (("python3", "programs/acceptance.py", "--device", "/i/q.xclbin"),
                                 ("python3", "host/tests/seq_check.py", "--device", "/i/q.xclbin"),
                                 ("host/cft-segrun", "--device=/i/q.xclbin")))
          and not any(user(*a) for a in (("python3", "programs/acceptance.py", "--device", "sw"),
                                         ("python3", "host/tests/seq_check.py", "--device", "sw:2048"),
                                         ("host/cft-segrun", "--device", "cft://h:1"))))
        c("guard rules: hw/verify-image.sh (xclbinutil, no card; the gate's images stage runs it), cp, sha256sum, an editor and "
          "xclbinutil are NOT card users even with an xclbin argument",
          not any(user(*a) for a in (("bash", "hw/verify-image.sh", "/i/q.xclbin"), ("cp", "/i/q.xclbin", "/j/"),
                                     ("sha256sum", "/i/q.xclbin"), ("vim", "/i/q.xclbin"), ("xclbinutil", "-i", "/i/q.xclbin", "--info"))))
        c("guard rules: xbutil/xrt-smi examine (what the driver's telemetry runs) is NOT a card user; program, reset and validate ARE",
          not user("xbutil", "examine", "-d", "0000:02:00.1", "-r", "thermal") and not user("xrt-smi", "examine", "-d", "x")
          and all(user("xbutil", sub, "-d", "0000:02:00.1") for sub in ("program", "reset", "validate")))
        c("guard rules: a verify/run.sh run is recognised as one to allow beside it",
          mod.is_verify_run({"pid": 0, "ppid": 0, "args": ["bash", "verify/run.sh", "--only", "seq"]})
          and not mod.is_verify_run({"pid": 0, "ppid": 0, "args": ["bash", "hw/card-segrun.sh", "x.xclbin"]}))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        sys.path.remove(src)
        sys.modules.pop("card_stress", None)
        if saved_lib is not None:
            sys.modules["card_stress_lib"] = saved_lib
    return out


def rev8_table_matches(mod) -> tuple:
    """(ok, why): the driver's table is programs/acceptance.py's REV8 (ten workloads, a name and a target each) and then
    its REV8_ROUTINES (twelve routine entries, a name, a system and a target each), read from the source: every entry,
    every target and the order, with the routine names the leg treats as having no compile the same ten. Parcel MA added
    REV8_ROUTINES (six entries) on 2026-10-19 and this test read REV8 alone, counting its ten, so the six went by unseen;
    parcel M2A added four on 2026-11-04 and parcel M4A two on 2026-11-11, and the count moved with them; so any other
    module-level name that begins REV8 makes this red until it has been looked at and added to `known`."""
    with open(os.path.join(ROOT, "programs", "acceptance.py"), "r", encoding="utf-8") as fh:
        text = fh.read()
    m = re.search(r"^REV8 = \((.*?)\)\n#", text, re.S | re.M)
    r = re.search(r"^REV8_ROUTINES = \(.*?\)\)\n", text, re.S | re.M)
    if not m or not r:
        return False, "REV8 or REV8_ROUTINES is not where this test reads it in programs/acceptance.py"
    pairs = re.findall(r'\("([a-z0-9_]+)", "(u50-rev8[a-z-]*)"\)', m.group(1))
    trips = re.findall(r'\("([a-z0-9-]+)", "([a-z0-9-]+)", "(u50-rev8[a-z-]*)"\)', r.group(0))
    table: dict = {"u50-rev8-quad": [], "u50-rev8": [], "u50-rev8-deep": []}
    for name, target in pairs:
        table[target].append(name)
    for name, _system, target in trips:
        table[target].append(name)
    known = {"REV8", "REV8_ROUTINES", "REV8_STEPS", "REV8_ORDER", "REV8_TILES"}
    other = sorted(set(re.findall(r"^(REV8\w*) = ", text, re.M)) - known)
    ok = (table == mod.REV8_ENTRIES and len(pairs) == 10 and len(trips) == 12
          and list(mod.REV8_ROUTINE_ENTRIES) == [n for n, _s, _t in trips] and not other)
    return ok, (f"REV8 has {len(pairs)} entries and REV8_ROUTINES {len(trips)}; the table differs by "
                f"{sorted({n for v in table.values() for n in v} ^ {n for v in mod.REV8_ENTRIES.values() for n in v})}; "
                f"routine names {list(mod.REV8_ROUTINE_ENTRIES) == [n for n, _s, _t in trips]}; other REV8 names {other}")


# ---------------------------------------------------------------------------------------
# the driver as a process, against the stand-ins
# ---------------------------------------------------------------------------------------

class Env:
    def __init__(self, tmp: str):
        self.tmp = tmp
        self.imgs: dict = {}
        self.shas: dict = {}
        for n in ("quad", "single", "deep"):
            d = os.path.join(tmp, "img", n)
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, f"cft_hw_{n}.xclbin")
            data = os.urandom(65536)
            with open(p, "wb") as fh:
                fh.write(data)
            sha = hashlib.sha256(data).hexdigest()
            with open(os.path.join(d, "SHA256SUMS"), "w") as fh:
                fh.write(f"{sha}  cft_hw_{n}.xclbin\n")
            self.imgs[n] = p
            self.shas[n] = sha
        self.n = 0


class Run:
    def __init__(self, out: str, proc=None):
        self.out = out
        self.proc = proc
        self.rc = None
        self.text = ""

    def finish(self, cap: float) -> "Run":
        try:
            self.text, _ = self.proc.communicate(timeout=cap)
            self.rc = self.proc.returncode
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.text, _ = self.proc.communicate()
            self.rc = "TIMEOUT"
        if self.text is None and getattr(self, "stdout_path", None):       # the driver wrote to a file, not a pipe
            with open(self.stdout_path, "r", encoding="utf-8", errors="replace") as fh:
                self.text = fh.read()
        return self

    @property
    def recs(self) -> list:
        p = os.path.join(self.out, "metrics.jsonl")
        return L.read_records(p)[0] if os.path.exists(p) else []

    def legs(self, leg=None, image=None, kind=None, status=None) -> list:
        return [r for r in self.recs if r.get("type") == "leg"
                and (leg is None or r["leg"] == leg) and (image is None or r["image"] == image)
                and (kind is None or r["kind"] == kind) and (status is None or r["status"] == status)]

    def events(self, name=None) -> list:
        return [r for r in self.recs if r.get("type") == "event" and (name is None or r["event"] == name)]

    def last(self, typ: str):
        r = [x for x in self.recs if x.get("type") == typ]
        return r[-1] if r else None


def pid_alive(pid: int) -> bool:
    if POSIX:
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
    p = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
    return str(pid) in p.stdout


def standin_alive(pid: int) -> bool:
    """Whether `pid` is still a card_stress_standin.py process. pid_alive alone cannot tell it from the NEXT process the OS gave
    that pid to (Windows hands a freed pid out again at once - to the very tasklist that asks, or to another session's process),
    so a hung stand-in the driver had killed could look alive: the hang check failed once in 7.5 minutes of a Git Bash run, six
    reruns of the same scenario passed, and this is the likely cause (BELIEVED). When the command line cannot be read it is ALIVE
    (verifier-VDR1, 2026-10-20, notes 2 and 3; fixed 2026-10-21): on Windows that is a PowerShell call that times out (the 60 s limit,
    on a loaded desktop: it used to raise and error the scenario instead of failing it), cannot be started, fails, or reads an empty
    command line of a pid that is still there (the code treated that as dead while this text said alive). The one empty answer that
    is dead is the pid's having exited between the first look and the query, which a second look at the pid tells."""
    if not pid_alive(pid):
        return False
    if POSIX:
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as fh:
                return b"card_stress_standin" in fh.read()
        except OSError:
            return False
    try:
        q = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                            f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"],
                           capture_output=True, text=True, timeout=60)
    except (subprocess.TimeoutExpired, OSError):
        return True
    if q.returncode != 0:
        return True
    if not q.stdout.strip():
        return pid_alive(pid)
    return "card_stress_standin" in q.stdout


def start_driver(env: Env, name: str, args: list, scenario=None, src: str = HERE, extra_env=None,
                 base_extra=None, pre_stop: bool = False, to_file: bool = False) -> Run:
    """to_file: send the driver's output to a file instead of a pipe. A scenario that polls while a long run writes a
    lot of log would otherwise stall the driver in print() once the pipe's small buffer is full, because nothing
    reads it until the run ends."""
    env.n += 1
    out = os.path.join(env.tmp, f"{env.n:02d}-{name}")
    state = out + "-state"
    os.makedirs(state, exist_ok=True)
    if pre_stop:
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "STOP"), "w") as fh:
            fh.write("stale")
    cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", out, "--dry-run",
           "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--kill-after", "2",
           "--guard-poll", "1"]
    for n, p in env.imgs.items():
        cmd += ["--image", f"{n}={p}"]
    cmd += (base_extra or []) + args
    e = dict(os.environ)
    e["CFT_STANDIN_STATE"] = state
    if scenario is not None:
        sc = os.path.join(state, "scenario.json")
        with open(sc, "w") as fh:
            json.dump(scenario, fh)
        e["CFT_STANDIN_SCENARIO"] = sc
    e.update(extra_env or {})
    if to_file:
        stdout_path = out + "-stdout.txt"
        with open(stdout_path, "w", encoding="utf-8") as sink:
            proc = subprocess.Popen(cmd, stdout=sink, stderr=subprocess.STDOUT, text=True, env=e, cwd=ROOT)
    else:
        stdout_path = None
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=e, cwd=ROOT)
    r = Run(out, proc)
    r.state = state
    r.stdout_path = stdout_path
    return r


def run_driver(env: Env, name: str, args: list, scenario=None, cap: float = 240, **kw) -> Run:
    return start_driver(env, name, args, scenario, **kw).finish(cap)


def until(seconds: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() + seconds))


def wait_for(cond, timeout: float, step: float = 0.25) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(step)
    return False


def log_text(r: Run, rec: dict) -> str:
    p = os.path.join(r.out, rec["log"]) if rec.get("log") else None
    if not p or not os.path.exists(p):
        return ""
    if p.endswith(".gz"):
        with gzip.open(p, "rt", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    with open(p, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


# -- scenarios: each returns [(name, ok, detail)] ----------------------------------------

def scn_normal(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    # the driver is started with CFT_SOAK_ARTIFACT in ITS OWN environment (a card job sets its own over it; a host job
    # must not inherit it: the pool removes it from the child's environment)
    R = run_driver(env, "normal", ["--quick"], src=src, extra_env={"CFT_SOAK_ARTIFACT": LEAKED_ARTIFACT})
    env.normal = R
    legs = R.legs()
    cpu = [r for r in legs if r["image"] == "cpu"]
    c("normal: exit 0, every leg passed (quick is a check)", R.rc == 0, f"rc {R.rc}: {R.text[-300:]}")
    c("normal: 40 leg records: 39 passes (36 on the card's images, the 3 host slices on cpu) and the one named skip",
      len(legs) == 40 and sum(r["status"] == "pass" for r in legs) == 39 and sum(r["status"] == "skipped" for r in legs) == 1
      and len(cpu) == 3, f"{len(legs)} legs, {sorted({r['status'] for r in legs})}")
    skipped = [(r["leg"], r["image"]) for r in legs if r["status"] == "skipped"]
    c("normal: the one skip is acceptance-rev8 on the deep (a 40-minute compile uncached, and --quick), a leg of its own with its reason",
      skipped == [("acceptance-rev8", "deep")] and all(r["reason"] for r in legs if r["status"] == "skipped"))
    cs = [r for r in R.recs if r.get("type") == "cycle_start"]
    c("normal: quick visits quad, single, deep once each, in that order", [r["image"] for r in cs] == ["quad", "single", "deep"])
    c("normal: acceptance-rev8 cannot apply to the single, so its cycle_start leaves it out of the battery and names why, the quad's and the deep's cycle_start "
      "leave nothing out and plan quick's whole battery, and no cycle_start has a cadence (quick's battery has no selftest)",
      len(cs) == 3 and "acceptance-rev8" not in cs[1]["battery"] and list(cs[1].get("left_out", {})) == ["acceptance-rev8"]
      and "no entry for u50-rev8" in cs[1].get("left_out", {}).get("acceptance-rev8", "") and cs[0].get("left_out") == {} == cs[2].get("left_out")
      and "acceptance-rev8" in cs[0]["battery"] and cs[0]["battery"] == cs[2]["battery"]
      and cs[1]["battery"] == [x for x in cs[0]["battery"] if x != "acceptance-rev8"] and all(r.get("every") == {} for r in cs), str(cs[1:2]))
    c("normal: and no leg of acceptance-rev8 is recorded for the single, nor a skip for it; the driver's cycle line says what it left out",
      not R.legs("acceptance-rev8", "single") and "left out: acceptance-rev8 (the revision-8 set has no entry for u50-rev8" in R.text
      and len(re.findall(r"left out:", R.text)) == 1, R.text[-400:])
    c("normal: run_start is the first record and run_end the last", R.recs[0]["type"] == "run_start" and R.recs[-1]["type"] == "run_end"
      and R.recs[-1]["reason"] == "quick_done")
    b = R.last("build")
    c("normal: the build record is ok and holds the images' hash checks",
      b is not None and b["ok"] and sum(1 for s in b["steps"] if s["name"].startswith("image ") and s["ok"]) == 3)
    rs = R.recs[0]
    c("normal: run_start carries each image's SHA-256, as hashed", all(rs["images"][n]["sha256"] == env.shas[n] for n in env.shas))
    ids = R.legs("dt-i")
    c("normal: each dt-i read the image's SHA-256 and tile count (the file's, 4/1/1)",
      len(ids) == 3 and all((r["extra"] or {}).get("image_sha256") == env.shas[r["image"]]
                            and (r["extra"] or {}).get("tiles") == (4 if r["image"] == "quad" else 1) for r in ids))
    c("normal: every card leg record has its image's hash, its times and a log", all(
        r["image_sha256"] == env.shas[r["image"]] and r["start_epoch"] <= r["end_epoch"] and (r["status"] == "skipped" or r["log"])
        for r in legs if r["image"] != "cpu"))
    c("normal: a passing leg's log is gzipped and readable", all(
        r["log_kept"] == "gz" and os.path.exists(os.path.join(R.out, r["log"])) and "standin: would run" in log_text(R, r)
        for r in legs if r["status"] == "pass"))
    sw = R.legs(kind="sweep")
    swc, swh = [r for r in sw if r["image"] != "cpu"], [r for r in sw if r["image"] == "cpu"]
    c("normal: the quad's sweep is four jobs on tiles 1 to 4; the others one job, no tile",
      sorted(r["tile"] for r in sw if r["image"] == "quad") == [1, 2, 3, 4] and all(r["tile"] is None for r in sw if r["image"] != "quad"))
    c("normal: every sweep job reports its cases (read from its verdict line) and its rate", all(
        (r["counts"] or {}).get("cases", 0) > 0 and (r["rate"] or {}).get("unit") == "cases/s" for r in sw))
    c("normal: nextup32's slice reports the 8 edge cases beyond its range, read, not assumed",
      [(r["counts"] or {}).get("cases", 0) - (r["sweep"]["hi"] - r["sweep"]["lo"]) for r in sw if r["sweep"]["item"] == "nextup32"] == [8])
    c("normal: every sweep job on the card's images soaked the DEVICE (the stand-in prints the line only when CFT_SOAK_ARTIFACT is "
      "set), and NONE of them is a host item: the card's sweep picked tile items only",
      all("soaking the DEVICE backend: " + env.imgs[r["image"]] in log_text(R, r) for r in swc)
      and {r["sweep"]["reach"] for r in swc} == {"tile"}, str(sorted({r["sweep"]["item"] for r in swc})))
    c("normal: the host pool ran quick's three host items once each, as CPU jobs: image cpu, no tile, no image hash, reach host, "
      "each recording the worker, the host and the tools' build id",
      sorted(r["sweep"]["item"] for r in swh) == ["conv32to64-all", "nextup32", "rem32"]
      and all(r["tile"] is None and r["image_sha256"] is None and r["sweep"]["reach"] == "host" and r["kind"] == "sweep"
              and set(r["sweep"]["pool"]) == {"worker", "host", "build_id"} for r in swh), str([r["sweep"] for r in swh][:1]))
    c("normal: no host job named the card although the driver's own environment did: each said 'soaking the software backend', "
      "never DEVICE, and was handed neither CFT_SOAK_ARTIFACT nor CFT_XRT_TILES (the stand-in prints what it was given)",
      len(swh) == 3 and all("soaking the software backend" in log_text(R, r) and "DEVICE" not in log_text(R, r)
                            and "standin: env CFT_SOAK_ARTIFACT=<unset> CFT_XRT_TILES=<unset>" in log_text(R, r) for r in swh),
      str([log_text(R, r)[:400] for r in swh][:1]))
    c("normal: a card job is handed its own image and its tile, over the leaked variable",
      len(swc) >= 1 and all(f"standin: env CFT_SOAK_ARTIFACT={env.imgs[r['image']]} CFT_XRT_TILES={r['tile'] or '<unset>'}" in log_text(R, r)
                            for r in swc), f"{len(swc)} card sweep jobs")
    r8 = R.legs("acceptance-rev8", "quad")
    t8 = log_text(R, r8[0]) if r8 else ""
    c("normal: the quad's revision-8 leg ran phi4_extended_fp64 and one routine entry, naming --lib (the stand-in prints "
      "the command it was given)", len(r8) == 1 and r8[0]["status"] == "pass"
      and "--only phi4_extended_fp64,lotkavolterra-rk4-tangent-fp64" in t8 and " --lib " in t8, t8[:300])
    c("normal: status.txt exists and names the legs, the card, the sweep, the host pool and the deadline",
      all(k in open(os.path.join(R.out, "status.txt")).read() for k in ("legs", "card ", "sweep ", "hostpool   3 worker(s)",
                                                                          "deadline", "FINISHED: quick_done")))
    c("normal: metrics.jsonl lines are whole JSON, one per record (read_records finds none bad)",
      L.read_records(os.path.join(R.out, "metrics.jsonl"))[1:] == (False, []))
    if POSIX:
        t = log_text(R, R.legs("dt-q8")[0])
        want_nice = min(19, os.nice(0) + 10)      # `nice -n 10` adds to the caller's niceness
        c(f"normal (POSIX): a leg runs at `nice -n 10` (this test's own niceness {os.nice(0)} + 10, at most 19: {want_nice})",
          f"standin: nice {want_nice}" in t, t[:200])
        c("normal (POSIX): a leg runs under `timeout --signal=TERM -k 2 <secs>s`",
          re.search(r"standin: parent: timeout --signal=TERM -k 2 \d+s ", t) is not None, t[:300])
    return out


def scn_cadence(env: Env, src: str = HERE) -> list:
    """Parcel BC (2026-10-27): a cycle's battery is planned for its image and visit. Two cadences at once, neither alone the only 3: the selftest's, which is
    the default's (every third visit of an image), and acceptance's, given with `--every acceptance=2` (every second). Send-back 1 of the verifier VBC: every
    check of the cadence used N = 3, so a driver or a report that took every leg's N as 3 passed them. The visits a leg is not due on leave it out of the battery
    - cycle_start names it in `left_out`, with the text of its own N, and the cycle line of driver.log says so - and record no leg of it (before, a skipped leg
    each). A leg that was due and did not run - `resident`, due every visit, whose estimate is made to end past the deadline - is still a skipped leg, and
    status.txt counts legs alone. Then the report states each cadence, its own N, from these very records. The run is ended by STOP after the fifth cycle, not
    by the clock, so that the visits counted do not depend on the machine's speed."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    r = start_driver(env, "cadence", ["--until", until(900), "--legs", "api-test,acceptance,resident,selftest", "--weights", "quad=1,single=0,deep=0",
                                      "--no-sweep", "--deadline-grace", "0", "--timeout", "acceptance=30,selftest=30,resident=3000", "--every", "acceptance=2"],
                     src=src, to_file=True)
    try:
        wait_for(lambda: sum(1 for x in r.recs if x.get("type") == "cycle_end") >= 5, 180)
    finally:
        with open(os.path.join(r.out, "STOP"), "w") as fh:
            fh.write("stop")
        r.finish(90)
    cs = [x for x in r.recs if x.get("type") == "cycle_start"]
    ended = sorted(x["cycle"] for x in r.recs if x.get("type") == "cycle_end")
    whole = set(ended[:5])        # these ended before STOP was written, so every leg of them was reached; a sixth cycle may have been cut by the STOP
    N = {"acceptance": 2, "selftest": 3}
    due = lambda leg, v: (v - 1) % N[leg] == 0
    text = lambda leg, v: f"every {N[leg]} visits of an image; this is visit {v}"
    c("cadence: it ran at least five whole cycles and ended at the STOP file, exit 0", r.rc == 0 and len(ended) >= 5, f"rc {r.rc}, {len(ended)} cycles ended")
    c("cadence: the quad's visits are 1, 2, 3 ... in order", [x["visit"] for x in cs] == list(range(1, len(cs) + 1)), str([x["visit"] for x in cs]))
    c("cadence: each cycle_start plans acceptance (--every acceptance=2) on the visits 1, 3, 5 ... and the selftest (the default's 3) on 1, 4, 7 ..., and on "
      "no other, and names each in left_out, with the text of its own cadence, on the others",
      bool(cs) and all(all((leg in x["battery"]) == due(leg, x["visit"]) and ((leg in x.get("left_out", {})) == (not due(leg, x["visit"])))
                           and (due(leg, x["visit"]) or x.get("left_out", {}).get(leg) == text(leg, x["visit"])) for leg in N) for x in cs),
      str([(x["visit"], x["battery"], x.get("left_out")) for x in cs[:3]]))
    c("cadence: the rest of every battery is planned whole and in order, nothing else is left out, and the cadences in force are recorded, each its own N: "
      "every = acceptance 2, selftest 3",
      bool(cs) and all([b for b in x["battery"] if b not in N] == ["api-test", "resident"] and set(x.get("left_out", {})) <= set(N)
                       and x.get("every") == N for x in cs), str([x.get("every") for x in cs[:2]]))
    st, ac = r.legs("selftest"), r.legs("acceptance")
    c("cadence: a selftest leg and an acceptance leg only in a cycle that planned it, a pass in the first, and no skipped leg anywhere carries a cadence's text",
      bool(st) and bool(ac) and {x["cycle"] for x in st} <= {x["cycle"] for x in cs if due("selftest", x["visit"])}
      and {x["cycle"] for x in ac} <= {x["cycle"] for x in cs if due("acceptance", x["visit"])}
      and st[0]["status"] == "pass" and ac[0]["status"] == "pass" and st[0]["cycle"] == ac[0]["cycle"] == cs[0]["cycle"]
      and not any("visits of an image" in (x["reason"] or "") for x in r.legs(status="skipped")),
      str([(x["cycle"], x["status"]) for x in st + ac]))
    done = [x for x in cs if x["cycle"] in whole]
    c("cadence: every whole cycle that planned a leg has its leg, and no whole cycle that left it out has one (acceptance, then the selftest)",
      all(any(y["cycle"] == x["cycle"] for y in r.legs(leg)) == due(leg, x["visit"]) for x in done for leg in N),
      str([(x["visit"], due("acceptance", x["visit"]), due("selftest", x["visit"])) for x in done]))
    res = r.legs("resident")
    c("cadence: resident, due every visit and made to end past the deadline, is a SKIPPED leg in every whole cycle, with the estimate's reason: a skip that is "
      "one stays one",
      bool(res) and {x["cycle"] for x in res} >= whole and all(x["status"] == "skipped" and x["reason"].startswith("its estimate") for x in res),
      str([(x["cycle"], x["status"], x["reason"]) for x in res[:2]]))
    stx = open(os.path.join(r.out, "status.txt"), encoding="utf-8").read()
    m = re.search(r"^legs\s+(\d+): (.*)$", stx, re.M)
    n_skipped = sum(1 for x in r.legs() if x["status"] == "skipped")
    c("cadence: status.txt counts the legs alone - its total and its skipped are the records' (the visits a leg was not due on are in neither)",
      bool(m) and int(m.group(1)) == len(r.legs()) and f"skipped {n_skipped}" in m.group(2), m.group(0) if m else stx[:300])
    lines = r.text.splitlines()
    line = lambda v: next((ln for ln in lines if re.search(rf"\bcycle {v}: quad \(visit {v}\)", ln)), "")
    c("cadence: the cycle line of driver.log names each leg a visit left out, with its reason and its own N (every 2 visits for acceptance, every 3 for the selftest), "
      "and says nothing of it when nothing was left out",
      bool(line(1)) and "left out" not in line(1)
      and "left out: acceptance (every 2 visits of an image; this is visit 2); selftest (every 3 visits of an image; this is visit 2), sweep" in line(2)
      and "left out: selftest (every 3 visits of an image; this is visit 3), sweep" in line(3), f"{line(1)!r} / {line(2)!r} / {line(3)!r}")
    rp = os.path.join(src, "card_stress_report.py")         # src is HERE, or a plant's copy of the code
    if os.path.exists(rp):
        p = subprocess.run([sys.executable, "-B", "-I", rp, r.out, "--no-write"], capture_output=True, text=True, timeout=120)
        for leg, ordinal in (("acceptance", "2nd"), ("selftest", "3rd")):
            m = re.search(rf"^{leg}: every {ordinal} visit of an image - ran in (\d+) cycles?, (?:due and not run in (\d+) cycles? \(skipped, or the run ended first\), )?"
                          rf"not due in (\d+)$", p.stdout, re.M)
            ran, not_due = len({x["cycle"] for x in r.legs(leg) if x["status"] != "skipped"}), sum(1 for x in cs if not due(leg, x["visit"]))
            c(f"cadence: the report states the cadence and the counts of these records for {leg}, every {ordinal} visit: ran in as many cycles as have a {leg} "
              "leg that ran, not due in as many as left it out", p.returncode == 0 and bool(m) and (int(m.group(1)), int(m.group(3))) == (ran, not_due),
              f"rc {p.returncode}; records say ran {ran}, not due {not_due}; report line {m.group(0) if m else None}")
    return out


def scn_fail_and_parse(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    sc = [{"leg": "dt-full", "nth": [1], "do": "fail"},{"leg": "api-test", "nth": [2], "do": "garbage"},
          {"leg": "dt-i", "image": "deep", "nth": [1], "do": "wrongsha"}]
    R = run_driver(env, "fail", ["--quick", "--legs", "api-test,dt-i,dt-full", "--no-sweep"], sc, src=src)
    f = R.legs("dt-full", "quad")[0]
    c("fail: a failing leg (the tool's own '2 failed') is status fail with its counts", f["status"] == "fail" and f["counts"]["checks"] == 10373
      and f["counts"]["failed"] == 2 and f["rc"] == 1, str(f))
    c("fail: its log is kept whole (not compressed) and holds the tool's text",
      f["log_kept"] == "whole" and f["log"].endswith(".log") and "2 failed" in log_text(R, f))
    c("fail: the run goes on after it (dt-full ran on the single and the deep, the quad's api-test..)",
      len(R.legs("dt-full")) == 3 and len(R.legs()) == 9)
    g = R.legs("api-test", "single")[0]
    c("fail: a log no parser can read is parse_error, not a pass, not a zero count",
      g["status"] == "parse_error" and g["counts"] is None and g["log_kept"] == "whole" and "expected one verdict line" in g["reason"], str(g))
    w = R.legs("dt-i", "deep")[0]
    c("fail: a dt-i that read another image's SHA-256 is a wrong answer (fail), by name",
      w["status"] == "fail" and "sha256" in w["reason"] and w["log_kept"] == "whole", str(w))
    c("fail: quick exits 1 when a leg did not pass", R.rc == 1, f"rc {R.rc}")
    return out


def scn_timeout(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R = run_driver(env, "hang", ["--quick", "--legs", "api-test,dt-i", "--no-sweep", "--timeout", "api-test=3"],
                   [{"leg": "api-test", "nth": [1], "do": "hang"}], src=src, cap=120)
    a = R.legs("api-test", "quad")
    a0 = a[0] if a else {}
    a1 = a[1] if len(a) > 1 else {}
    c("timeout: the hung leg is status timeout, timed_out, signalled", len(a) == 2 and a0.get("status") == "timeout"
      and a0.get("timed_out") and a0.get("killed") in ("TERM", "KILL"), str([(x["status"], x["killed"]) for x in a]))
    c("timeout: it ended near its limit (3 s) plus the grace, not at the stand-in's 10^6 s", 2.5 <= a0.get("duration_s", 0) < 25, str(a0.get("duration_s")))
    c("timeout: the retry after the pause (attempt 2) ran and passed", a1.get("attempt") == 2 and a1.get("status") == "pass")
    c("timeout: a pause event and no recovery yet (the first failure only waits)", len(R.events("pause")) == 1 and not R.events("recover_start"))
    pids = [int(open(os.path.join(R.state, f)).read()) for f in os.listdir(R.state) if f.startswith("hang-")]
    c("timeout: the hung stand-in's process is gone (no stray process)", pids and not any(pid_alive(p) for p in pids), str(pids))
    c("timeout: the card-using api-test failure streak did not stop a run that then passed (exit 0 or quick's 1)", R.rc in (0, 1))
    return out


def scn_deaf(env: Env, src: str = HERE) -> list:
    out: list = []
    R = run_driver(env, "deaf", ["--quick", "--legs", "dt-i", "--no-sweep", "--timeout", "dt-i=3", "--max-card-failures", "50"],
                   [{"leg": "dt-i", "image": "quad", "nth": [1], "do": "hangdeaf"}], src=src, cap=120)
    a = R.legs("dt-i", "quad")
    pids = [int(open(os.path.join(R.state, f)).read()) for f in os.listdir(R.state) if f.startswith("hang-")]
    out.append(("deaf: a process that ignores SIGTERM is escalated to KILL after --kill-after",
                bool(a) and a[0]["status"] == "timeout" and a[0]["killed"] == "KILL" and a[0]["duration_s"] >= 4.5, str(a[:1])))
    out.append(("deaf: and it is dead afterwards", pids and not any(pid_alive(p) for p in pids), str(pids)))
    return out


def scn_nodevice(env: Env, src: str = HERE) -> list:
    """The ladder: pause and retry; the second consecutive failure opens another image and comes back."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R = run_driver(env, "nodevice", ["--quick", "--legs", "dt-i,api-test", "--no-sweep", "--max-card-failures", "6"],
                   [{"leg": "dt-i", "nth": [1, 2], "do": "nodevice"}], src=src, cap=120)
    d = R.legs("dt-i", "quad")
    c("nodevice: the first two opens fail as no_device, attempts 1 and 2",
      [(x["attempt"], x["status"], x["kind"]) for x in d[:2]] == [(1, "no_device", "battery"), (2, "no_device", "battery")], str(d[:2]))
    c("nodevice: after the first failure it waits (pause) and retries the same leg", [e["detail"] for e in R.events("pause")][0].startswith("card not answering (consecutive failure 1)"))
    rec = [x for x in R.legs("dt-i", kind="recovery")]
    c("nodevice: after the second it opens ANOTHER image and then this one again (two recovery dt-i legs, both pass)",
      len(rec) == 2 and rec[0]["image"] != "quad" and rec[1]["image"] == "quad" and all(x["status"] == "pass" for x in rec), str([(x["image"], x["status"]) for x in rec]))
    c("nodevice: the events say so, in order", [e["event"] for e in R.events() if e["event"] in ("pause", "recover_start", "image_switch", "recover_end")]
      == ["pause", "pause", "recover_start", "image_switch", "recover_end"])
    c("nodevice: the run then went on (api-test and the other images' dt-i ran)", len(R.legs("api-test")) == 3 and len(R.legs("dt-i", "single", "battery")) == 1)
    c("nodevice: no_device is a failure for quick's exit status", R.rc == 1)
    return out


def scn_cardlost(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R = run_driver(env, "cardlost", ["--quick", "--legs", "dt-i,api-test", "--no-sweep", "--max-card-failures", "4"],
                   [{"leg": "dt-i", "from": 1, "do": "nodevice"}], src=src, cap=120)
    c("cardlost: after N consecutive failures the driver stops with exit 3", R.rc == 3, f"rc {R.rc}: {R.text[-300:]}")
    c("cardlost: it wrote why (STOPPED.txt names the failure)", os.path.exists(os.path.join(R.out, "STOPPED.txt"))
      and "card_lost" in open(os.path.join(R.out, "STOPPED.txt")).read())
    c("cardlost: run_end says card_lost, exit 3", (R.last("run_end") or {}).get("reason") == "card_lost" and R.last("run_end")["exit"] == 3)
    c("cardlost: api-test (which needs no card) passing between the failures did not reset the count",
      len(R.legs("api-test", status="pass")) >= 1)
    c("cardlost: it did not go on to the third image", not R.legs(image="deep"))
    c("cardlost: the card is idle: no hang left, the driver's children all ended", R.proc.poll() is not None)
    return out


def scn_stopfile(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    r = start_driver(env, "stop", ["--until", until(45), "--legs", "api-test,dt-i,dt-q8,dt-full,dt-r", "--no-sweep"],
                     [{"leg": "dt-full", "nth": [1], "do": "slow:4"}], src=src)
    log = os.path.join(r.out, "driver.log")
    began = wait_for(lambda: os.path.exists(log) and "leg dt-full on quad starts" in open(log).read(), 120)
    t_touch = time.time()
    with open(os.path.join(r.out, "STOP"), "w") as fh:
        fh.write("stop")
    r.finish(90)
    c("stopfile: the driver reached dt-full (the slow leg) before the file was touched", began)
    df = r.legs("dt-full", "quad")
    c("stopfile: the leg running when STOP appeared ran to its end (a verdict, status pass, its 4 s)",
      len(df) == 1 and df[0]["status"] == "pass" and df[0]["duration_s"] >= 3.5 and df[0]["start_epoch"] < t_touch, str(df[:1]))
    c("stopfile: no leg started after STOP was touched", all(x["start_epoch"] < t_touch for x in r.legs()), str([x["leg"] for x in r.legs() if x["start_epoch"] >= t_touch]))
    c("stopfile: it ended cleanly: reason stop_file, exit 0", r.rc == 0 and (r.last("run_end") or {}).get("reason") == "stop_file", f"rc {r.rc}")
    # a stale STOP file at the start is refused, not obeyed (it would end a long run after its first leg)
    r2 = start_driver(env, "stop2", ["--quick", "--legs", "api-test", "--no-sweep"], src=src, pre_stop=True).finish(60)
    c("stopfile: a STOP file already there at the start is refused by name (exit 2), no run begun",
      r2.rc == 2 and "remove it to start" in r2.text and not os.path.exists(os.path.join(r2.out, "metrics.jsonl")), f"rc {r2.rc}: {r2.text[-200:]}")
    return out


def scn_deadline(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    t0 = time.time()
    deadline = t0 + 16
    R = run_driver(env, "deadline", ["--until", until(16), "--legs", "api-test,dt-i,dt-q8", "--no-sweep"],
                   [{"leg": "dt-q8", "nth": [2], "do": "fail"}], src=src, cap=120)
    legs = R.legs()
    c("deadline: ended at the deadline (reason deadline), exit 0 even with a failing leg in the run",
      R.rc == 0 and (R.last("run_end") or {}).get("reason") == "deadline", f"rc {R.rc}: {R.text[-200:]}")
    c("deadline: several cycles ran before it, and the failing leg was recorded", len({x["cycle"] for x in legs}) >= 2
      and any(x["status"] == "fail" for x in legs), str(len(legs)))
    c("deadline: no leg started after the deadline", all(x["start_epoch"] <= deadline + 0.5 for x in legs),
      str([x["start"] for x in legs if x["start_epoch"] > deadline + 0.5]))
    c("deadline: it ended within a few seconds of the deadline", (R.last("run_end")["epoch"] - deadline) < 15, str(R.last("run_end")["epoch"] - deadline))
    return out


def scn_rotation(env: Env, src: str = HERE) -> list:
    R = run_driver(env, "rotation", ["--until", until(35), "--legs", "api-test", "--no-sweep"], src=src, cap=120)
    cs = [r["image"] for r in R.recs if r.get("type") == "cycle_start"]
    want = L.smooth_wrr({"quad": 4, "single": 1, "deep": 1}, len(cs))
    out = [("rotation: the images visited are the weighted rotation (quad 4, single 1, deep 1), in its order",
            len(cs) >= 6 and cs == want, f"{cs} vs {want}"),
           ("rotation: the quad has four visits in every six",
            cs[:6].count("quad") == 4 and cs[:6].count("single") == 1 and cs[:6].count("deep") == 1, str(cs[:6]))]
    return out


def scn_diskfloor(env: Env, src: str = HERE) -> list:
    R = run_driver(env, "disk", ["--quick", "--legs", "api-test,dt-i", "--disk-floor-gb", "1000000000"], src=src, cap=60)
    return [("disk floor: below the floor the driver stops before any leg - not a host slice either - exit 3, reason disk_floor",
             R.rc == 3 and not R.legs() and (R.last("run_end") or {}).get("reason") == "disk_floor", f"rc {R.rc} legs {len(R.legs())}"),
            ("disk floor: it says which filesystem and how much, in STOPPED.txt",
             os.path.exists(os.path.join(R.out, "STOPPED.txt"))
             and "GB free, floor" in open(os.path.join(R.out, "STOPPED.txt")).read(), "")]


def spawn_sleeper(args_tail: list):
    """A process whose command line looks like `args_tail` and does nothing: python -c <sleep> <tail>."""
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"] + args_tail,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def scn_guard(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    sl = spawn_sleeper(["device-test", env.imgs["quad"]])
    try:
        time.sleep(1.5)
        R = run_driver(env, "guard-a", ["--quick", "--legs", "api-test", "--no-sweep"], src=src, cap=90)
        c("guard: another process on the card (device-test with an xclbin) refuses the start, exit 2",
          R.rc == 2 and "guard_refused" in R.text and str(sl.pid) in R.text, f"rc {R.rc}: {R.text[-300:]}")
        c("guard: a refused start leaves no metrics file behind", not os.path.exists(os.path.join(R.out, "metrics.jsonl")))
        c("guard: and the guard did not kill what it detected (the sleeper is still alive)", sl.poll() is None)
    finally:
        sl.kill()
        sl.wait()
    sv = spawn_sleeper(["bash", "verify/run.sh", "--only", "seq"])
    try:
        time.sleep(1.5)
        R = run_driver(env, "guard-b", ["--quick", "--legs", "api-test", "--no-sweep"], src=src, cap=90)
        b = R.events("beside")
        c("guard: a verify/run.sh run (no card) is allowed beside it, and the run records that it ran",
          R.rc == 0 and len(R.legs("api-test")) == 3 and b and str(sv.pid) in b[0]["detail"], f"rc {R.rc}: {R.text[-200:]}")
        c("guard: and status.txt names it", "verify/run.sh pid " + str(sv.pid) in open(os.path.join(R.out, "status.txt")).read())
    finally:
        sv.kill()
        sv.wait()
    # between legs: wait for the other process to finish, then go on
    r = start_driver(env, "guard-c", ["--until", until(600), "--legs", "api-test,dt-i", "--no-sweep"],
                     [{"leg": "dt-i", "from": 1, "do": "slow:2"}], src=src)
    try:
        wait_for(lambda: r.legs("api-test"), 90)
        s2 = spawn_sleeper(["cft-selftest", "vectors/out", env.imgs["quad"]])
        t_sl = time.time()
        got = wait_for(lambda: r.events("guard_wait"), 90)
        n_during = len(r.legs())
        time.sleep(3)
        c("guard: a card user appearing mid-run makes the driver wait (guard_wait recorded)", got)
        c("guard: and no leg starts while it is there", len(r.legs()) == n_during or all(x["start_epoch"] < t_sl + 2 for x in r.legs()[n_during:]),
          f"{n_during} -> {len(r.legs())}")
        s2.kill()
        s2.wait()
        cleared = wait_for(lambda: r.events("guard_clear"), 60)
        c("guard: when it ends the driver goes on (guard_clear)", cleared)
    finally:
        with open(os.path.join(r.out, "STOP"), "w") as fh:
            fh.write("x")
        r.finish(120)
    return out + stage_guard_checks(env)


def stage_guard_checks(env: Env) -> list:
    """KL-28 (2026-10-22): verify/run.sh's `cardstress` stage runs this suite, and the suite's drivers cannot start while another process uses
    the card (the guard refuses: guard_refused). So the stage is SKIPPED, by name, with the pids the driver's own guard sees, and never passes
    or fails for it: here a process that looks like device-test with an xclbin is alive, and the real runner is asked for the stage. If the
    stage ran anyway the suite would start inside it: CARD_STRESS_NESTED_PROBE makes that suite end at once (main), so a defect is a red
    check in seconds, not a second suite. The runner's run directory (verify/state/<id>, ignored by git) is removed by the exact path it printed."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    runner = os.path.join(ROOT, "verify", "run.sh")
    bash = shutil.which("bash")           # by PATH order: on Windows a bare "bash" is found in System32 first, which is the WSL launcher
    if not os.path.isfile(runner) or not bash:
        skip("stage guard", "needs verify/run.sh and bash")
        return out
    if os.environ.get("CARD_STRESS_NESTED_PROBE"):
        return out
    posix_runner = runner.replace("\\", "/")
    sl = spawn_sleeper(["device-test", env.imgs["quad"]])
    made = []
    try:
        time.sleep(1.5)
        e = dict(os.environ, CARD_STRESS_NESTED_PROBE="1")
        runs = []
        for extra in ([], ["--require-all"]):
            p = subprocess.run([bash, posix_runner, "--only", "cardstress", "--fresh"] + extra, capture_output=True, text=True, env=e,
                               timeout=240, cwd=ROOT)
            runs.append(p)
            m = re.search(r"^== run (\S+)$", p.stdout, re.M)
            if m:
                made.append(os.path.join(ROOT, "verify", "state", m.group(1)))
        a, b = runs
        row = re.search(r"^cardstress\s+SKIP\s+(.*)$", a.stdout, re.M)
        c("stage guard: while another process uses the card the `cardstress` stage is SKIPPED, by name, and says why - the driver's guard would "
          "refuse every driver the suite starts (guard_refused) - and names the pid the guard sees (the exit status is 0: a skip is not a failure)",
          a.returncode == 0 and row is not None and "guard_refused" in row.group(1) and f"pid {sl.pid}" in row.group(1),
          f"rc {a.returncode}: {a.stdout[-400:]}")
        c("stage guard: ... the verdict counts the skip (VERDICT line) and --require-all FAILS the run for it (exit 1)",
          "VERDICT" in a.stdout and "skip" in a.stdout.lower() and b.returncode != 0 and re.search(r"^cardstress\s+SKIP", b.stdout, re.M) is not None,
          f"rc {b.returncode}: {b.stdout[-300:]}")
        c("stage guard: ... and the suite did not start inside the stage (no nested probe's refusal in either log)",
          "refusing to run inside a stage probe" not in a.stdout + b.stdout + a.stderr + b.stderr, a.stderr[-200:])
    except subprocess.TimeoutExpired as ex:
        c("stage guard: the runner answered within four minutes", False, f"timed out: {ex}")
    finally:
        sl.kill()
        sl.wait()
        for d in made:
            rmtree_force(d)
    return out


def intervals_of(R_list: list, item: str):
    iv = []
    for R in R_list:
        for x in R.legs(kind="sweep", status="pass"):
            if x["sweep"]["item"] == item:
                iv.append((x["sweep"]["lo"], x["sweep"]["hi"]))
    return iv


def scn_sweep(env: Env, src: str = HERE) -> list:
    """The sweep across a restart. Run A passes one slice, then every soak job loses the device until the
    driver stops (card_lost): the failed slice is NOT covered. Run B resumes the same directory and must
    start at that slice, not skip it, and carry on contiguously."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    rate = {"CFT_STANDIN_SOAK_RATE": "4000000"}
    sc = [{"leg": "soak", "op": "sqrt32", "from": 2, "do": "nodevice"}]
    # one image (the quad), one item: the slices of one campaign line run one after another, so
    # coverage and rates are comparable across the restart
    args = ["--legs", "api-test", "--weights", "quad=1,single=0,deep=0", "--sweep-items", "sqrt32-rne",
            "--sweep-minutes", "quad=1,single=1,deep=1", "--sweep-slice-seconds", "2", "--min-slice-seconds", "3",
            "--quarantine-after", "5", "--probe-cases", str(1 << 20)]
    A = run_driver(env, "sweepA", ["--until", until(120)] + args + ["--max-card-failures", "4"], sc, src=src, cap=150,
                   extra_env=rate)
    legsA = [x for x in A.legs(kind="sweep") if x["sweep"]["item"] == "sqrt32-rne"]
    passA = [x for x in legsA if x["status"] == "pass"]
    badA = [x for x in legsA if x["status"] == "no_device"]
    c("sweep: run A passed one slice (the probe, 2^20) and then lost the device on every job until it stopped",
      A.rc == 3 and len(passA) == 1 and (passA[0]["sweep"]["lo"], passA[0]["sweep"]["hi"]) == (0, 1 << 20) and len(badA) >= 3
      and (A.last("run_end") or {}).get("reason") == "card_lost", f"rc {A.rc}, {len(passA)} passed, {len(badA)} failed")
    c("sweep: every failed attempt was at the same place, the start of the first uncovered slice, 2^20",
      bool(badA) and {x["sweep"]["lo"] for x in badA} == {1 << 20}, str({x["sweep"]["lo"] for x in badA}))
    iv, _served, _cases, _seeds, _dis = L.sweep_coverage(A.recs)
    c("sweep: the coverage the records give is the passed slice alone: the failed slices are not covered",
      L.merge_intervals(iv.get("sqrt32-rne", [])) == [(0, 1 << 20)], str(iv))
    if len(passA) != 1 or not badA:
        return out
    return out + scn_sweep_resume(env, A, args, rate, src)


def scn_sweep_resume(env: Env, A: Run, args: list, rate: dict, src: str) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    env.n += 1
    cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", A.out, "--resume", "--dry-run",
           "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--kill-after", "2", "--guard-poll", "1",
           "--until", until(22), "--max-card-failures", "20"] + args
    for n, p in env.imgs.items():
        cmd += ["--image", f"{n}={p}"]
    e = dict(os.environ)
    e.update(rate)
    e["CFT_STANDIN_STATE"] = A.state
    e.pop("CFT_STANDIN_SCENARIO", None)          # the device answers again
    p = subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=ROOT, timeout=150)
    R = Run(A.out)
    R.rc, R.text = p.returncode, p.stdout
    recs = R.recs
    c("sweep resume: the resumed run appended to the same metrics file (two run_start records, the second resumed)",
      [r.get("resumed") for r in recs if r.get("type") == "run_start"] == [False, True], str(R.text[-300:]))
    second = [i for i, r in enumerate(recs) if r.get("type") == "run_start"][1]
    after = [r for r in recs[second:] if r.get("type") == "leg" and r["kind"] == "sweep"]
    c("sweep resume: the slice that lost the device before the restart was redone FIRST: B's first slice starts at 2^20 and passes",
      bool(after) and after[0]["status"] == "pass" and after[0]["sweep"]["lo"] == 1 << 20,
      f"B's first slice {after[0]['sweep'] if after else None}")
    iv = intervals_of([R], "sqrt32-rne")
    merged = L.merge_intervals(iv)
    c("sweep resume: after the restart the passing slices are ONE contiguous range from 0, longer than A's, nothing skipped",
      len(merged) == 1 and merged[0][0] == 0 and merged[0][1] > (1 << 20) * 2, str(merged[:3]))
    c("sweep resume: no range was run twice by a passing slice", bool(merged) and sum(h - l for l, h in iv) == merged[0][1] - merged[0][0],
      f"{sum(h - l for l, h in iv)} vs {merged}")
    cycles = [r["cycle"] for r in recs if r.get("type") == "cycle_start"]
    c("sweep resume: cycle numbers continue across the restart (none twice, in order)", len(cycles) == len(set(cycles)) and cycles == sorted(cycles), str(cycles))
    c("sweep resume: rates were rebuilt from the records (the resumed run's first slice is rate-sized, not the probe)",
      bool(after) and (after[0]["sweep"]["hi"] - after[0]["sweep"]["lo"]) != (1 << 20),
      str([x["sweep"]["hi"] - x["sweep"]["lo"] for x in after][:4]))
    return out


def dg(d, *keys):
    """d[k1][k2]... or None when any step is missing: a check about a record a broken driver left incomplete must go red,
    not crash the scenario."""
    for k in keys:
        d = d.get(k) if isinstance(d, dict) else None
    return d


def stop_run(r: Run) -> None:
    with open(os.path.join(r.out, "STOP"), "w") as fh:
        fh.write("stop")


def scn_sweep_all(env: Env, src: str = HERE) -> list:
    """The exhaustive conversion and scaleB items (parcel EX: conv32to64-all, cvtto32-all, cvtfrom32-all, scaleb32-wide)
    served by the driver against the stand-in. A: four of them, one a tile, each to the end of the 2^32 space - every
    slice held to its encodings and to its checks, reach recorded, the status file and the report saying how much of
    the space each kind has seen. B: a slice the tool ran one encoding or one case short is parse_error, not covered,
    and served again. C: a refused slice survives a restart as a gap and is the first thing the resumed run serves."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    names = ["conv32to64-all", "cvtto32-all-rup", "cvtfrom32-all-rne", "scaleb32-wide-rdn"]
    base = SWEEP_ALL_BASE
    # -- A: served to the end
    r = start_driver(env, "sweepall", ["--until", until(300), "--sweep-items", ",".join(names)] + base, src=src, to_file=True)

    def complete():
        iv = L.sweep_coverage(r.recs)[0]
        return all(iv.get(n) and L.first_gap(iv[n]) is None for n in names)

    done = wait_for(complete, 200, 0.5)
    stop_run(r)
    r.finish(90)
    legs = r.legs(kind="sweep")
    c("sweep all: the four items were each served to the end of the space (2^32 encodings, no gap), then it stopped on STOP",
      done and r.rc == 0, f"done {done}, rc {r.rc}")
    c("sweep all: every slice passed", bool(legs) and all(x["status"] == "pass" for x in legs),
      str(sorted({x["status"] for x in legs})))
    per = {"conv32to64-all": 1, "cvtto32-all-rup": 4, "cvtfrom32-all-rne": 2, "scaleb32-wide-rdn": 568}
    host = {"conv32to64-all": "host", "cvtto32-all-rup": "host", "cvtfrom32-all-rne": "host", "scaleb32-wide-rdn": "tile"}
    for n in names:
        mine = sorted((x for x in legs if x["sweep"]["item"] == n), key=lambda x: x["sweep"]["lo"])
        enc = sum(dg(x, "counts", "encodings") or 0 for x in mine)
        c(f"sweep all {n}: the slices' encodings add up to exactly 2^32 and are contiguous from 0 (each slice's own "
          f"count read from its verdict line)", bool(mine) and enc == EXH_T and mine[0]["sweep"]["lo"] == 0
          and mine[-1]["sweep"]["hi"] == EXH_T and all(a["sweep"]["hi"] == b["sweep"]["lo"] for a, b in zip(mine, mine[1:])),
          f"{enc} encodings in {len(mine)} slices")
        c(f"sweep all {n}: each slice's verdict covered its slice, and its checks were {per[n]} an encoding",
          bool(mine) and all(dg(x, "counts", "encodings") == x["sweep"]["hi"] - x["sweep"]["lo"] == dg(x, "sweep", "expected_encodings")
                             and (dg(x, "counts", "cases") or 0) + (dg(x, "counts", "skipped") or 0) == per[n] * (dg(x, "counts", "encodings") or 0)
                             for x in mine))
        if n == "cvtto32-all-rup":
            c(f"sweep all {n}: no fixed count of cases is expected of it (its cases depend on the operands), and some pairs "
              f"were skipped", bool(mine) and all("expected_cases" not in x["sweep"] for x in mine)
              and sum(dg(x, "counts", "skipped") or 0 for x in mine) > 0)
        else:
            c(f"sweep all {n}: its cases are exactly {per[n]} a encoding, expected_cases recorded, nothing skipped",
              bool(mine) and all(dg(x, "sweep", "expected_cases") == per[n] * (x["sweep"]["hi"] - x["sweep"]["lo"])
                                 == dg(x, "counts", "cases") and dg(x, "counts", "skipped") == 0 for x in mine))
        job_word = {"conv32to64-all": "conv32to64-all", "cvtto32-all-rup": "cvtto32-all",
                    "cvtfrom32-all-rne": "cvtfrom32-all", "scaleb32-wide-rdn": "scaleb32-wide"}[n]
        c(f"sweep all {n}: every record says its reach ({host[n]}) and the tool's job word ({job_word})",
          bool(mine) and all(dg(x, "sweep", "reach") == host[n] and dg(x, "sweep", "op") == job_word for x in mine))
    c("sweep all: the first slice of each item is the probe size and the later ones are whole 2^20 atoms, capped at 2^28 on the "
      "card and at 2^36 for a host job",
      all((lambda sl, cap: bool(sl) and sl[0]["sweep"]["lo"] == 0 and sl[0]["sweep"]["hi"] == 1 << 20
           and all((x["sweep"]["hi"] - x["sweep"]["lo"]) % (1 << 20) == 0 and (x["sweep"]["hi"] - x["sweep"]["lo"]) <= cap for x in sl))
          (sorted((x for x in legs if x["sweep"]["item"] == n), key=lambda x: x["sweep"]["lo"]),
           1 << 36 if host[n] == "host" else 1 << 28) for n in names))
    c("sweep all: the three host items ran on the pool (image cpu) and the one tile item on the card (the quad)",
      all({x["image"] for x in legs if x["sweep"]["item"] == n} == ({"cpu"} if host[n] == "host" else {"quad"}) for n in names))
    st = open(os.path.join(r.out, "status.txt")).read()
    # the exhaustive items' spaces: 2^32 for each of the scripts' 36 (18 tile, 18 host), and for the coverage wave's 35 the indices of
    # the mode's own space (the library's table; the catalog check holds each to the documents' figures)
    ex_items = [it for it in L.sweep_items() if it.kind == "exhaustive"]
    sp_all = sum(it.space for it in ex_items)
    sp_t = sum(it.space for it in ex_items if it.reach == "tile")
    sp_h = sum(it.space for it in ex_items if it.reach == "host")
    c("sweep all: status.txt says what the tile has seen and what it has not, on a line of its own that begins 'reach': one tile "
      "item done of 40 (18 of the scripts' and the coverage wave's 22), three host items of 31 (18 and 13)",
      re.search(r"^reach      tile items: exhaustive %s of %s encodings .*; host items: exhaustive %s of %s encodings .*; "
                r"the tile computes nothing for a host item$" % (f"{EXH_T:,}", f"{sp_t:,}", f"{3 * EXH_T:,}", f"{sp_h:,}"), st, re.M)
      is not None and len(ex_items) == 71 and sp_t > 18 * EXH_T and sp_h > 18 * EXH_T, st[st.find("reach"):][:400])
    c("sweep all: and its sweep line counts all 71 exhaustive items' encodings, the new ones included, each over its own space",
      f"exhaustive {4 * EXH_T:,} of {sp_all:,} encodings" in st and sp_all == sp_t + sp_h, st[st.find("sweep "):][:200])
    rp = os.path.join(HERE, "card_stress_report.py")
    p = subprocess.run([sys.executable, "-B", "-I", rp, r.out, "--no-write"], capture_output=True, text=True, timeout=120)
    t = p.stdout
    c("sweep all: the report gives each item's reach and totals the coverage by reach",
      p.returncode == 0 and re.search(r"^  conv32to64-all\s.*\shost\s+fp32 -> fp64$", t, re.M) and re.search(r"^  scaleb32-wide-rdn\s.*\stile\s+fp32$", t, re.M)
      and re.search(r"^  reach tile: 1 exhaustive item\(s\) seen; covered %d of %d encodings \(100\.000%%\); fully covered 1 of 1$" % (EXH_T, EXH_T), t, re.M)
      and re.search(r"^  reach host: 3 exhaustive item\(s\) seen; covered %d of %d encodings \(100\.000%%\); fully covered 3 of 3$" % (3 * EXH_T, 3 * EXH_T), t, re.M)
      is not None, t[t.find("exhaustive items"):][:900])
    return out + scn_sweep_short(env, src, base)


def scn_sweep_short(env: Env, src: str, base: list) -> list:
    """B: a slice the tool ran one encoding or one case short is parse_error, by the rule written for it, not covered,
    and served again. Three of the items are HOST items, which the pool serves (image cpu), and one is a TILE item that has
    a cover spec (scaleb32-wide), which the card serves: the two paths each hold a slice to what it covered, so each is
    shown here, and a plant of either is caught by its own item."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    sc = [{"leg": "soak", "op": "cvtto32-all", "nth": [1], "do": "short"},
          {"leg": "soak", "op": "cvtto32-all", "nth": [2], "do": "shortcase"},
          {"leg": "soak", "op": "conv32to64-all", "nth": [1], "do": "shortcase"},
          {"leg": "soak", "op": "cvtfrom64-all", "nth": [1], "do": "short"},
          {"leg": "soak", "op": "scaleb32-wide", "nth": [1], "do": "short"},
          {"leg": "soak", "op": "scaleb32-wide", "nth": [2], "do": "shortcase"},
          {"leg": "soak", "op": "scaleb32-wide", "nth": [3], "do": "badenc"}]
    bn = ["cvtto32-all-rne", "conv32to64-all", "cvtfrom64-all-rne", "scaleb32-wide-rne"]
    r2 = start_driver(env, "sweepshort", ["--until", until(120), "--sweep-items", ",".join(bn)] + base, sc, src=src,
                      to_file=True)

    def served():
        return all(any(x["status"] == "pass" and x["sweep"]["item"] == n for x in r2.legs(kind="sweep")) for n in bn)

    got = wait_for(served, 90, 0.4)
    stop_run(r2)
    r2.finish(60)
    for n, want in (("cvtto32-all-rne", ["encodings where the slice has", "checks where"]),
                    ("conv32to64-all", ["cases where the slice has"]), ("cvtfrom64-all-rne", ["cases where the slice has"]),
                    ("scaleb32-wide-rne", ["cases where the slice has", "cases where the slice has", "encodings where the slice has"])):
        mine = sorted((x for x in r2.legs(kind="sweep") if x["sweep"]["item"] == n), key=lambda x: x["start_epoch"])
        k = len(want)
        c(f"sweep short {n}: the first {k} slice(s) came back short and were refused as parse_error, by the rule written for each "
          f"({', '.join(want)}), with no counts recorded",
          got and len(mine) > k and all(x["status"] == "parse_error" and x["counts"] is None and w in (x["reason"] or "")
                                         for x, w in zip(mine[:k], want)), str([(x["status"], x["reason"]) for x in mine[:k + 1]]))
        c(f"sweep short {n}: the same slice [0, 2^20) was served again each time, and then passed",
          got and all((x["sweep"]["lo"], x["sweep"]["hi"]) == (0, 1 << 20) for x in mine[:k + 1]) and mine[k]["status"] == "pass"
          and mine[k]["counts"]["encodings"] == 1 << 20,
          f"got {got}; " + str([(x["sweep"]["lo"], x["sweep"]["hi"], x["status"], (x["reason"] or "")[:60]) for x in mine[:k + 1]]))
        iv, served_n, _cases, _seeds, _dis = L.sweep_coverage(r2.recs)
        c(f"sweep short {n}: the refused slices are not covered: the coverage the records give starts with the passing slice "
          f"and counts only passing slices", (iv.get(n) or [(None, None)])[0][0] == 0
          and served_n.get(n) == sum(1 for x in mine if x["status"] == "pass"))
    return out + scn_sweep_gap(env, src, base)


def scn_sweep_gap(env: Env, src: str, base: list) -> list:
    """C: a refused slice is a gap that survives a restart, and is the first thing the resumed run serves."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    scc = [{"leg": "soak", "op": "cvtto32-all", "from": 1, "do": "short"}]
    r3 = start_driver(env, "sweepgapA", ["--until", until(90), "--sweep-items", "cvtto32-all-rup"] + base, scc, src=src,
                      to_file=True)
    wait_for(lambda: len(r3.legs(kind="sweep")) >= 2, 60, 0.3)
    stop_run(r3)
    r3.finish(60)
    a = r3.legs(kind="sweep")
    c("sweep gap: run A's every attempt came back short and was refused (parse_error); the item has no coverage at all",
      len(a) >= 2 and all(x["status"] == "parse_error" and (x["sweep"]["lo"], x["sweep"]["hi"]) == (0, 1 << 20) for x in a)
      and not L.sweep_coverage(r3.recs)[0].get("cvtto32-all-rup"), str([(x["status"], x["sweep"]["lo"]) for x in a][:4]))
    os.remove(os.path.join(r3.out, "STOP"))                 # a stale STOP would refuse the resume, by design
    env.n += 1
    cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", r3.out, "--resume", "--dry-run",
           "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--kill-after", "2", "--guard-poll", "1",
           "--until", until(14), "--sweep-items", "cvtto32-all-rup"] + base
    for nm, pth in env.imgs.items():
        cmd += ["--image", f"{nm}={pth}"]
    e = dict(os.environ)
    e["CFT_STANDIN_STATE"] = r3.state
    e.pop("CFT_STANDIN_SCENARIO", None)                     # the tool is whole again
    pr = subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=ROOT, timeout=150)
    recs = L.read_records(os.path.join(r3.out, "metrics.jsonl"))[0]
    second = [i for i, x in enumerate(recs) if x.get("type") == "run_start"][1]
    after = [x for x in recs[second:] if x.get("type") == "leg" and x["kind"] == "sweep"]
    c("sweep gap: the resumed run served the refused slice FIRST: its first slice starts at 0 and passes",
      pr.returncode == 0 and bool(after) and after[0]["status"] == "pass" and after[0]["sweep"]["lo"] == 0
      and after[0]["counts"]["encodings"] == after[0]["sweep"]["hi"] - after[0]["sweep"]["lo"], f"rc {pr.returncode}: {pr.stdout[-300:]}")
    iv = L.sweep_coverage(recs)[0].get("cvtto32-all-rup", [])
    c("sweep gap: and the passing slices that followed are one contiguous range from 0",
      len(L.merge_intervals(iv)) == 1 and L.merge_intervals(iv)[0][0] == 0, str(L.merge_intervals(iv)[:3]))
    return out


EXH_T = 1 << 32
SWEEP_ALL_BASE = ["--legs", "api-test", "--weights", "quad=1,single=0,deep=0", "--sweep-minutes", "quad=5,single=5,deep=5",
                  "--sweep-slice-seconds", "600", "--min-slice-seconds", "3", "--quarantine-after", "1000"]


def scn_disagree(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R = run_driver(env, "disagree", ["--quick", "--legs", "api-test", "--sweep-minutes", "quad=1,single=1,deep=1"],
                   [{"leg": "soak", "op": "sqrt32", "nth": [1], "do": "mismatch"}], src=src, cap=120)
    f = R.legs(kind="sweep", status="fail")
    c("disagreement: a soak that disagrees with the CPU oracle is status fail with its counts", len(f) == 1
      and f[0]["counts"]["value_mismatches"] == 1 and f[0]["counts"]["flag_mismatches"] == 1, str(f[:1]))
    c("disagreement: its record holds the operands (the MISMATCH and FLAGS lines, with a=0x...)",
      f and len(f[0]["disagreements"]) == 2 and all("a=0x" in d for d in f[0]["disagreements"]), str(f[:1]))
    c("disagreement: its log is kept whole", f and f[0]["log_kept"] == "whole" and "MISMATCH" in log_text(R, f[0]))
    c("disagreement: the slice counts as covered (a verdict was reached) and the sweep went on", len(R.legs(kind="sweep")) >= 8)
    iv, served, cases, seeds, dis = L.sweep_coverage(R.recs)
    c("disagreement: sweep_coverage lists it with its operands", len(dis) == 1 and dis[0]["lines"] and dis[0]["item"] == "sqrt32-rne")
    c("disagreement: status.txt counts it", "disagreements 1" in open(os.path.join(R.out, "status.txt")).read())
    return out


def telemetry_order_checks(src: str = HERE) -> list:
    """Whether two samples that overlap are recorded in the order their readings were taken, FORCED rather than waited for
    (parcel DR1, 2026-10-20; scn_telemetry's check of the stand-in's temperature saw one pair swapped on a busy desktop). A
    sample A takes its reading and is held inside its examine call, as a process the OS has not yet scheduled again; a second
    sample B then starts. A driver that lets B run takes B's reading second and appends B's record FIRST; one that serialises
    its samples keeps B waiting, and the records come out A, B. No load, no luck: the interleaving is the test's own."""
    import importlib
    import threading
    out: list = []
    sys.path.insert(0, src)
    saved_lib = sys.modules.pop("card_stress_lib", None) if os.path.abspath(src) != os.path.abspath(HERE) else None
    tmp = tempfile.mkdtemp(prefix="cs-tel-")
    go, go2 = threading.Event(), threading.Event()
    try:
        mod = importlib.import_module("card_stress")
        a = mod.parse_args(["--out", tmp, "--root", ROOT, "--dry-run", "--telemetry-reports", "thermal"])
        d = mod.Driver(a)
        mu = threading.Lock()
        taken: list = []
        held, b_in = threading.Event(), threading.Event()

        def examine(tool, rep, mode):
            with mu:
                taken.append(threading.current_thread().name)
                n = len(taken)
            if threading.current_thread().name == "A":
                held.set()
                go.wait(30)                    # A holds its reading, n = 1, and is not scheduled again until released
            else:
                b_in.set()
            return {"FPGA Temperature": 30.0 + 0.5 * n}, "", None

        d.examine = examine
        ta = threading.Thread(target=d.telemetry, args=("A",), name="A")
        tb = threading.Thread(target=d.telemetry, args=("B",), name="B")
        ta.start()
        held.wait(10)
        tb.start()
        if b_in.wait(1.5):                     # unserialised, B reads and appends at once; serialised, it waits for A
            tb.join(10)
        go.set()
        ta.join(10)
        tb.join(10)
        recs = [r for r in L.read_records(os.path.join(tmp, "metrics.jsonl"))[0] if r.get("type") == "telemetry"]
        whens = [r["when"] for r in recs]
        temps = [(r.get("values") or {}).get("thermal.FPGA Temperature") for r in recs]
        epochs = [r["epoch"] for r in recs]
        out.append(("telemetry: two samples that overlap are recorded in the order their readings were taken (A took "
                    "n=1 and was held; B started meanwhile)", taken == ["A", "B"] and whens == taken
                    and temps == [30.5, 31.0] and epochs == sorted(epochs) and not ta.is_alive() and not tb.is_alive(),
                    f"readings taken {taken}, records appended {whens}, temperatures {temps}"))
        # the run's stop reaches a timer sample that is in flight, with the run's own "end" sample waiting behind it
        d.a.telemetry_reports = "thermal,electrical"           # two examine calls a sample
        taken2: list = []
        held2 = threading.Event()

        def examine2(tool, rep, mode):
            with mu:
                taken2.append(threading.current_thread().name)
            if threading.current_thread().name == "T":
                held2.set()
                go2.wait(30)
            return {"FPGA Temperature": 50.0}, "", None

        d.examine = examine2
        tt = threading.Thread(target=d.telemetry, args=("timer",), name="T")
        te = threading.Thread(target=d.telemetry, args=("end",), name="E")
        tt.start()
        held2.wait(10)
        d.tel_stop.set()
        te.start()
        go2.set()
        tt.join(10)
        te.join(10)
        whens2 = [r["when"] for r in L.read_records(os.path.join(tmp, "metrics.jsonl"))[0]
                  if r.get("type") == "telemetry" and r["when"] in ("timer", "end")]
        out.append(("telemetry: a timer sample the run's stop reaches while it is in flight is dropped at its next "
                    "examine call, and the 'end' sample waiting behind it is taken and recorded", taken2 == ["T", "E", "E"]
                    and whens2 == ["end"] and not tt.is_alive() and not te.is_alive(),
                    f"examine calls {taken2}, records {whens2}"))
    except Exception as e:                     # a driver that cannot be driven this way is a red check, not a crash
        out.append(("telemetry: two samples that overlap are recorded in the order their readings were taken (the driver "
                    "could not be driven)", False, repr(e)))
    finally:
        go.set()
        go2.set()
        sys.path.remove(src)
        sys.modules.pop("card_stress", None)
        if saved_lib is not None:
            sys.modules["card_stress_lib"] = saved_lib
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def scn_telemetry(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R = run_driver(env, "tel", ["--until", until(9), "--legs", "api-test", "--no-sweep", "--telemetry-seconds", "1"], src=src, cap=90)
    tel = [r for r in R.recs if r.get("type") == "telemetry"]
    timer = [r for r in tel if r["when"] == "timer"]
    c("telemetry: a timer sample every second between legs (at least three)", len(timer) >= 3, f"{len(timer)} of {len(tel)}")
    ok = [r for r in tel if r["ok"]]
    def tkey(r):
        return [k for k in r["values"] if k.startswith("thermal.") and "FPGA Temperature" in k][0]

    c("telemetry: samples carry numbers, labelled by the report and the reading's own description",
      bool(ok) and all(k.startswith(("thermal.", "electrical.")) for k in ok[0]["values"])
      and any("FPGA Temperature" in k for k in ok[0]["values"]) and any("current" in k for k in ok[0]["values"]), str(ok[:1]))
    c("telemetry: a report that fails (mechanical: unknown to the stand-in) is an error in the record while the others still read",
      all(r["ok"] and "mechanical" in (r["error"] or "") for r in tel), str([r["error"] for r in tel[:2]]))
    c("telemetry: host load, memory and free disk are in the sample where the host reports them", all(r["host"] and "disk_free_gb" in r["host"] for r in tel))
    xs = [r["epoch"] for r in ok]
    ts = [r["values"][tkey(r)] for r in ok]
    c("telemetry: the stand-in's temperature rises with time and the samples show it, in order",
      len(ts) >= 3 and ts == sorted(ts) and ts[-1] > ts[0] and xs == sorted(xs), str(ts))
    # the parser on text and JSON, and on garbage, directly
    c("telemetry parser: JSON with string numbers", L.parse_telemetry('{"thermals":[{"description":"HBM","temp_C":"35"}]}') == {"thermals.HBM.temp_C": 35.0})
    c("telemetry parser: as-is text rows", L.parse_telemetry("  FPGA Temperature   : 31 C\n  Power   15.5 W\nnot a row\n") ==
      {"FPGA Temperature": 31.0, "Power": 15.5})
    c("telemetry parser: nothing readable is {} (never a reading of 0)", L.parse_telemetry("ERROR: no device\n") == {})
    # KL-39: the status file's telemetry line, from a run, carries the time of the last sample (its record's ts), not None
    try:
        with open(os.path.join(R.out, "status.txt"), "r", encoding="utf-8") as fh:
            tl = next((ln for ln in fh.read().splitlines() if ln.startswith("telemetry  ")), "")
    except OSError:
        tl = ""
    c("telemetry: status.txt's telemetry line, from a run against the stand-in, begins with the time of the run's last sample - the ts of its "
      "record - and says what took it, never None", bool(tel) and tl.startswith(f"telemetry  {tel[-1]['ts']} (") and "None" not in tl, tl[:200])
    return out + telemetry_order_checks(src) + scn_telemetry_hang(env, src) + telemetry_status_checks(src) + hbm_report_checks(src)


def scn_telemetry_hang(env: Env, src: str = HERE) -> list:
    """What the sampler's lock can cost the driver when the vendor tool hangs, as a process against the stand-in (parcel DR1,
    2026-10-20, the lead's question). EVERY examine call hangs (the stand-in sleeps for ever) and --telemetry-timeout is 2 s: each
    is killed at 2 s, so a sample - one report, as JSON and then as text - takes about 4 s and lets go of the lock. STOP is touched
    while the run's own first sample is in flight. The run goes on to what it must - that sample, the timer's, its own `end` - and
    ends by STOP, within about two samples, one timeout and a margin of the moment it was touched, however long a hung call would
    have been. The bound is measured from the run, not from a sample: 2 x the time from the run's start to its first telemetry
    record (that sample and about 0.6 s of setup) + 2 s + 10 s. Every sample is an error record, never a reading, no hung
    process is left, and no two samples ran at once (each takes at least 2 x 2 s, so two records 3.5 s apart or more)."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    r = start_driver(env, "telhang", ["--until", until(300), "--legs", "api-test", "--no-sweep", "--telemetry-seconds", "1",
                                      "--telemetry-timeout", "2", "--telemetry-reports", "electrical"],
                     [{"leg": "telemetry", "from": 1, "do": "hang"}], src=src)
    began = wait_for(lambda: any(f.startswith("hang-telemetry-") for f in os.listdir(r.state)), 60)
    t_stop = time.time()
    stop_run(r)
    r.finish(120)
    recs = r.recs
    tel = [x for x in recs if x.get("type") == "telemetry"]
    end = r.last("run_end") or {}
    pids = [int(open(os.path.join(r.state, f)).read()) for f in os.listdir(r.state) if f.startswith("hang-telemetry-")]
    to_first = (tel[0]["epoch"] - recs[0]["epoch"]) if tel and recs else 0.0     # run_start to the first telemetry record
    late = end.get("epoch", 1e9) - t_stop
    alive = [p for p in pids if standin_alive(p)]
    c("telemetry hang: every examine call hung and was killed at --telemetry-timeout: each sample is an error record "
      "('timed out'), never a reading, and no hung process is left", began and bool(tel) and bool(pids)
      and all((not x["ok"]) and x["values"] is None and "timed out" in (x["error"] or "") for x in tel) and not alive,
      f"began {began}; {len(tel)} samples (timed out, ok) {[('timed out' in (x['error'] or ''), x['ok']) for x in tel]}; "
      f"{len(pids)} hung calls, stand-ins still alive {alive}")
    for pid in alive:                  # a check that fails must not leave a hung stand-in behind: it is ours, killed by its pid
        try:
            if POSIX:
                os.kill(pid, signal.SIGKILL)
            else:
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            pass
    c("telemetry hang: no two samples ran at once (consecutive records at least a sample, 3.5 s, apart)",
      len(tel) >= 2 and all(b["epoch"] - a["epoch"] >= 3.5 for a, b in zip(tel, tel[1:])),
      str([round(b["epoch"] - a["epoch"], 1) for a, b in zip(tel, tel[1:])]))
    c("telemetry hang: STOP, touched while the first sample was in flight, ended the run (exit 0, stop_file) within 2 x the "
      "time from the run's start to its first telemetry record, one timeout and 10 s of it",
      r.rc == 0 and end.get("reason") == "stop_file" and 0 < late <= 2 * to_first + 2 + 10,
      f"rc {r.rc}, {end.get('reason')}, ended {late:.1f} s after STOP; the first telemetry record came {to_first:.1f} s "
      f"after the run began")
    return out


def scn_build_refusals(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    q = env.imgs["quad"]
    sums = os.path.join(os.path.dirname(q), "SHA256SUMS")
    good = open(sums).read()
    try:
        with open(sums, "w") as fh:
            fh.write("0" * 64 + "  cft_hw_quad.xclbin\n")
        R = run_driver(env, "badsums", ["--quick", "--legs", "api-test", "--no-sweep"], src=src, cap=60)
        c("build: an image that is not what SHA256SUMS says stops the run before any leg, exit 3",
          R.rc == 3 and not R.legs() and not R.last("build")["ok"] and any("SHA256SUMS says" in s["detail"] for s in R.last("build")["steps"]), f"rc {R.rc}")
        os.remove(sums)
        R = run_driver(env, "nosums", ["--quick", "--legs", "api-test", "--no-sweep"], src=src, cap=60)
        c("build: an image with no SHA256SUMS beside it stops the run too", R.rc == 3 and not R.legs(), f"rc {R.rc}: {R.text[-400:]}")
    finally:
        with open(sums, "w") as fh:
            fh.write(good)
    R = run_driver(env, "wrongsha", ["--quick", "--legs", "api-test", "--no-sweep", "--sha", "quad=" + "1" * 64], src=src, cap=60)
    c("build: an image that is not the hash the driver was given stops the run (exit 3)",
      R.rc == 3 and not R.legs() and any("this driver was given" in s["detail"] for s in R.last("build")["steps"]), f"rc {R.rc}")
    R = run_driver(env, "badarg", ["--quick", "--legs", "nosuchleg"], src=src, cap=30)
    c("args: an unknown leg is refused by name", R.rc != 0 and "nosuchleg" in R.text)
    intree = os.path.join(ROOT, f"card-stress-intree-{os.getpid()}")
    try:
        cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", intree, "--dry-run", "--quick",
               "--legs", "api-test", "--no-sweep", "--telemetry-seconds", "0", "--disk-extra", ""]
        for n, pth in env.imgs.items():
            cmd += ["--image", f"{n}={pth}"]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, cwd=ROOT)
        c("build: an --out inside the checkout that git does not ignore is refused by name (exit 2), nothing run",
          p.returncode == 2 and "inside the checkout" in (p.stdout + p.stderr)
          and not os.path.exists(os.path.join(intree, "metrics.jsonl")), f"rc {p.returncode}: {(p.stdout + p.stderr)[-200:]}")
    finally:
        shutil.rmtree(intree, ignore_errors=True)
    import importlib
    sys.path.insert(0, src)
    mod = importlib.import_module("card_stress")
    try:
        import contextlib
        import io
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                mod.parse_args(["--out", os.path.join(env.tmp, "x")])
            refused = False
        except SystemExit:
            refused = True
        c("args: a long run (no --dry-run, no --quick) without --until is refused", refused)
    finally:
        sys.path.remove(src)
        sys.modules.pop("card_stress", None)
    # parcel P5 (2026-10-22): the images' manifests (KL-42) and vectors/out (KL-44), refused or flagged at the start
    return out + manifest_judge_checks(src) + manifest_driver_checks(env, src) + scn_manifests(env, src) + vectors_checks(env, src)


def scn_buildreal(env: Env, src: str = HERE) -> list:
    """The driver's build step and the real api-test, not dry: a scratch copy of the tree, the real make
    (XRT=0, the one thing this host can build), a fake ldd that says what the XRT-linked tools would say,
    a second fake that says they are not linked, and a make that cannot find XRT."""
    out: list = copy_tracked_checks()

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    need = [x for x in ("make", "cc", "git", "bash") if not shutil.which(x)]
    if not POSIX or need:
        skip("buildreal", "needs POSIX with make, cc, git and bash" + (f" (missing: {', '.join(need)})" if need else ""))
        return out
    root = os.path.join(env.tmp, "tree")
    if not os.path.isdir(root):
        os.makedirs(os.path.join(root, "programs"))
        # the files git tracks under host/ and hw/ and nothing else (KL-13): in a checkout where host/ is built, a copy that took the
        # executables and the generated build id (all but objects and libraries, until 2026-10-22) made `make` find the tools up to
        # date, and cft-segrun reported the checkout's build id, not this tree's
        try:
            copy_tracked(ROOT, root)
        except RuntimeError as e:
            skip("buildreal", f"git cannot list the tracked files of this tree ({e})")
            return out
        shutil.copy(os.path.join(ROOT, "programs", "acceptance.py"), os.path.join(root, "programs", "acceptance.py"))
        for git in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-qm", "t"]):
            subprocess.run(["git", "-C", root] + git, capture_output=True, timeout=120)
    fake_ok = os.path.join(env.tmp, "fakebin-ok")
    fake_no = os.path.join(env.tmp, "fakebin-no")
    fake_opt = os.path.join(env.tmp, "fakebin-opt")
    for d, body in ((fake_ok, "echo '\tlibxrt_coreutil.so.2 => /fake/libxrt_coreutil.so.2 (0x0)'"),
                    (fake_no, "echo '\tnot a dynamic executable'"),
                    (fake_opt, 'case "$1" in *cft-selftest) echo "\tnot a dynamic executable";; '
                               '*) echo "\tlibxrt_coreutil.so.2 => /fake/libxrt_coreutil.so.2 (0x0)";; esac')):
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "ldd"), "w") as fh:
            fh.write("#!/bin/sh\n" + body + "\n")
        os.chmod(os.path.join(d, "ldd"), 0o755)

    def drive(name, fake, extra):
        env.n += 1
        o = os.path.join(env.tmp, f"{env.n:02d}-{name}")
        cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", root, "--out", o, "--quick",
               "--legs", "api-test", "--no-sweep", "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1",
               "--kill-after", "2", "--guard-poll", "1", "--build-jobs", "2"]
        for n, pth in env.imgs.items():
            cmd += ["--image", f"{n}={pth}", "--sha", f"{n}={env.shas[n]}"]
        e = dict(os.environ)
        e["PATH"] = fake + os.pathsep + e["PATH"]
        p = subprocess.run(cmd + extra, capture_output=True, text=True, env=e, cwd=ROOT, timeout=900)
        r = Run(o)
        r.rc, r.text = p.returncode, p.stdout + p.stderr
        return r

    R = drive("real-ok", fake_ok, ["--make-xrt-flags", "XRT=0"])
    b = R.last("build")
    c("buildreal: the real make of all, device-test, api-test, remote-test, divsqrt-soak and clause5-soak succeeds",
      b is not None and any(s["name"] == "make" and s["ok"] and "XRT=0" in s["detail"] and "divsqrt-soak" in s["detail"]
                            and "clause5-soak" in s["detail"] and "remote-test" in s["detail"] for s in b["steps"]),
      str(b and [s for s in b["steps"] if s["name"] == "make"]))
    c("buildreal: every tool is asserted XRT-linked (ldd), the build id equals cft-segrun's, the clause-5 probes ran",
      b is not None and b["ok"] and sum(1 for s in b["steps"] if s["name"].startswith("xrt ") and s["ok"]) >= 9
      and any(s["name"] == "build id" and s["ok"] for s in b["steps"]) and any(s["name"] == "probes" and s["ok"] for s in b["steps"]),
      f"rc {R.rc}: {R.text[-400:]}")
    ap = R.legs("api-test")
    c("buildreal: the REAL api-test ran through the driver on each image: pass, 'failed' 0 read from its own line",
      R.rc == 0 and len(ap) == 3 and all(x["status"] == "pass" and x["counts"] == {"failed": 0} for x in ap)
      and all("api-test: all contract checks passed" in log_text(R, x) and "standin" not in log_text(R, x) for x in ap), f"rc {R.rc}")
    c("buildreal: telemetry with no xbutil on the host is recorded as an error, not a reading, and the run goes on",
      all((not t["ok"]) and t["values"] is None and t["error"] for t in R.recs if t.get("type") == "telemetry"))
    c("buildreal: without --rate-probe the make names no rate-probe, no step holds it to XRT, and the tool is not built (parcel TP: a flag off changes nothing of the build)",
      b is not None and not any("rate-probe" in s["name"] or "rate-probe" in s["detail"] for s in b["steps"]) and not os.path.exists(os.path.join(root, "host", "rate-probe")),
      str(b and [s["detail"][:120] for s in b["steps"] if s["name"] == "make"]))
    fake_rp = os.path.join(env.tmp, "fakebin-rp")
    os.makedirs(fake_rp, exist_ok=True)
    with open(os.path.join(fake_rp, "ldd"), "w") as fh:
        fh.write('#!/bin/sh\ncase "$1" in *rate-probe) echo "\tnot a dynamic executable";; *) echo "\tlibxrt_coreutil.so.2 => /fake/libxrt_coreutil.so.2 (0x0)";; esac\n')
    os.chmod(os.path.join(fake_rp, "ldd"), 0o755)
    Q = drive("real-probe-nolink", fake_rp, ["--make-xrt-flags", "XRT=0", "--rate-probe"])
    qb = Q.last("build")
    c("buildreal: with --rate-probe the real make also makes rate-probe, and a rate-probe that ldd says does not link XRT stops the run before any leg (exit 3), by name",
      Q.rc == 3 and not Q.legs() and qb is not None and not qb["ok"] and os.path.exists(os.path.join(root, "host", "rate-probe"))
      and any(s["name"] == "make" and s["ok"] and "rate-probe" in s["detail"].split(":")[0] and "clause5-soak" in s["detail"] for s in qb["steps"])
      and any(s["name"] == "xrt rate-probe" and not s["ok"] and "does NOT link XRT" in s["detail"] for s in qb["steps"])
      and all(s["ok"] for s in qb["steps"] if s["name"].startswith("xrt ") and s["name"] != "xrt rate-probe"), f"rc {Q.rc}: {Q.text[-300:]}")
    N = drive("real-nolink", fake_no, ["--make-xrt-flags", "XRT=0"])
    nb = N.last("build")
    c("buildreal: tools that ldd says do not link XRT stop the run before any leg (exit 3), by name",
      N.rc == 3 and not N.legs() and nb is not None and not nb["ok"]
      and any(s["name"].startswith("xrt ") and not s["ok"] and "does NOT link XRT" in s["detail"] for s in nb["steps"]), f"rc {N.rc}: {N.text[-300:]}")
    O = drive("real-optional", fake_opt, ["--make-xrt-flags", "XRT=0", "--legs", "api-test,selftest"])
    ob = O.last("build")
    sel = O.legs("selftest")
    c("buildreal: an optional tool (cft-selftest) that ldd says is not linked disables ITS leg, by name, and the run goes on",
      O.rc == 0 and ob is not None and ob["ok"] and len(sel) == 3 and all(x["status"] == "skipped" and "does not link XRT" in (x["reason"] or "") for x in sel)
      and len(O.legs("api-test", status="pass")) == 3, f"rc {O.rc}: {O.text[-300:]}")
    V = drive("real-novectors", fake_ok, ["--make-xrt-flags", "XRT=0", "--legs", "api-test,selftest"])
    vb = V.last("build")
    c("buildreal: a run whose battery has the selftest leg, on a tree with no vectors/out, stops before any leg (exit 3), the vectors step "
      "failed and names `make vectors` (KL-44); the same run with the leg not in its battery was the first one above",
      V.rc == 3 and not V.legs() and vb is not None and not vb["ok"]
      and any(s["name"] == "vectors" and not s["ok"] and s["detail"].startswith("vectors_out_missing:") and "make vectors" in s["detail"]
              for s in vb["steps"]), f"rc {V.rc}: {V.text[-300:]}")
    X = drive("real-noxrt", fake_ok, ["--xrt-root", "/nonexistent-xrt-root"])
    xb = X.last("build")
    c("buildreal: a make that cannot find XRT stops the run before any leg (exit 3), the make step failed",
      X.rc == 3 and not X.legs() and xb is not None and any(s["name"] == "make" and not s["ok"] for s in xb["steps"]), f"rc {X.rc}: {X.text[-300:]}")
    return out


# a defect in the driver, injected into a copy: its leg tally raises once, on the third pass. The driver must record
# it (driver_error, with its traceback) and go on, as an unattended run has to.
INJECT = [("card_stress.py", "    def tally(self, image: str, status: str) -> None:\n        with self.tally_lock:",
           "    def tally(self, image: str, status: str) -> None:\n        if status == 'pass' and self.counts.get('pass', 0) == 2 and not getattr(self, '_boom', False):\n"
           "            self._boom = True\n            raise RuntimeError('injected fault')\n        with self.tally_lock:")]


def scn_internal_error(env: Env, src: str = HERE) -> list:
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    if src == HERE:
        src = make_plant_copy(env, "inject", INJECT)
    R = run_driver(env, "inject", ["--until", until(26), "--legs", "api-test,dt-i", "--no-sweep"], src=src, cap=120)
    e = R.events("driver_error")
    c("internal error: an unexpected exception in a cycle is recorded as driver_error with its traceback",
      len(e) == 1 and "injected fault" in e[0]["detail"] and "Traceback" in e[0].get("traceback", ""), f"rc {R.rc}: {R.text[-300:]}")
    c("internal error: and the run went on: more cycles ran, and it ended at the deadline, exit 0",
      R.rc == 0 and len({x["cycle"] for x in R.legs()}) >= 3 and (R.last("run_end") or {}).get("reason") == "deadline",
      f"rc {R.rc}, cycles {sorted({x['cycle'] for x in R.legs()})}")
    return out


def scn_signal(env: Env, src: str = HERE) -> list:
    """kill <pid> instead of touching STOP: one SIGTERM ends the run after the leg running; a second terminates that leg."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    if not POSIX:
        skip("signal", "needs POSIX (SIGTERM semantics)")
        return out
    r = start_driver(env, "sig1", ["--until", until(120), "--legs", "api-test,dt-i,dt-q8", "--no-sweep"],
                     [{"leg": "dt-i", "nth": [1], "do": "slow:5"}], src=src)
    log = os.path.join(r.out, "driver.log")
    began = wait_for(lambda: os.path.exists(log) and "leg dt-i on quad starts" in open(log).read(), 90)
    t0 = time.time()
    r.proc.send_signal(signal.SIGTERM)
    r.finish(90)
    di = r.legs("dt-i", "quad")
    c("signal: one SIGTERM: the leg running when it arrived ran to its end (pass, its 5 s)",
      bool(began) and len(di) == 1 and di[0]["status"] == "pass" and di[0]["duration_s"] >= 4.5, f"rc {r.rc}: {r.text[-300:]}")
    c("signal: ... the run ended, exit 0, reason signal, and no leg started after the signal",
      r.rc == 0 and (r.last("run_end") or {}).get("reason") == "signal" and all(x["start_epoch"] < t0 for x in r.legs()),
      f"rc {r.rc}, {(r.last('run_end') or {}).get('reason')}")
    r2 = start_driver(env, "sig2", ["--until", until(120), "--legs", "dt-i", "--no-sweep", "--timeout", "dt-i=60"],
                      [{"leg": "dt-i", "nth": [1], "do": "hang"}], src=src)
    log2 = os.path.join(r2.out, "driver.log")
    began2 = wait_for(lambda: os.path.exists(log2) and "leg dt-i on quad starts" in open(log2).read(), 90)
    r2.proc.send_signal(signal.SIGTERM)
    time.sleep(1.5)
    r2.proc.send_signal(signal.SIGTERM)
    r2.finish(60)
    d2 = r2.legs("dt-i", "quad")
    pids = [int(open(os.path.join(r2.state, f)).read()) for f in os.listdir(r2.state) if f.startswith("hang-")]
    c("signal: a second SIGTERM terminates the leg running, long before its 60 s timeout, and the run ends",
      bool(began2) and bool(d2) and d2[0]["killed"] in ("TERM", "KILL") and d2[0]["duration_s"] < 30 and r2.rc in (0, 3), f"rc {r2.rc}: {d2[:1]}")
    c("signal: and what it started is gone", bool(pids) and not any(pid_alive(x) for x in pids), str(pids))
    return out


def scn_torn_tail(env: Env, src: str = HERE) -> list:
    """A run killed mid-append leaves a last line with no newline. --resume must repair it (keep the torn bytes
    beside the file, cut back to the last whole record), not fuse the next record onto it."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    A = run_driver(env, "torn", ["--quick", "--legs", "api-test", "--no-sweep"], src=src)
    mp = os.path.join(A.out, "metrics.jsonl")
    nA = len(A.recs)
    torn = b'{"type":"leg","cycle":9,"image":"qu'
    with open(mp, "ab") as fh:
        fh.write(torn)
    env.n += 1
    cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", A.out, "--resume", "--dry-run",
           "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--kill-after", "2", "--guard-poll", "1",
           "--quick", "--legs", "api-test", "--no-sweep"]
    for n, pth in env.imgs.items():
        cmd += ["--image", f"{n}={pth}"]
    e = dict(os.environ)
    e["CFT_STANDIN_STATE"] = A.state
    p = subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=ROOT, timeout=150)
    recs, partial, bad = L.read_records(mp)
    side = [f for f in os.listdir(A.out) if f.startswith("metrics.torn-")]
    c("torn tail: the resume ran (exit 0) and the file is whole: every line parses, no partial tail, more records than before",
      p.returncode == 0 and not partial and not bad and len(recs) > nA, f"rc {p.returncode}, partial {partial}, bad {bad}, {len(recs)} vs {nA}: {p.stdout[-300:]}")
    c("torn tail: the torn bytes were kept beside the file, exactly",
      len(side) == 1 and open(os.path.join(A.out, side[0]), "rb").read() == torn, str(side))
    c("torn tail: the run recorded it (a torn_tail event after the second run_start)",
      any(r.get("type") == "event" and r.get("event") == "torn_tail" for r in recs))
    return out


def scn_item_disabled(env: Env, src: str = HERE) -> list:
    """A sweep item whose every slice gives a log no parser can read must not starve the others: it is tried
    three times (--quarantine-after 2, and more than that in a row), disabled, recorded, and the sweep goes on."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    sc = [{"leg": "soak", "op": "sqrt32", "from": 1, "do": "garbage"}]
    R = run_driver(env, "disable", ["--until", until(30), "--legs", "api-test", "--weights", "quad=1,single=0,deep=0",
                                    "--sweep-items", "sqrt32-rne,rint32-rne", "--sweep-minutes", "quad=1,single=1,deep=1",
                                    "--sweep-slice-seconds", "2", "--min-slice-seconds", "3", "--probe-cases", str(1 << 20)],
                   sc, src=src, cap=120, extra_env={"CFT_STANDIN_SOAK_RATE": "4000000"})
    bad = [x for x in R.legs(kind="sweep") if x["sweep"]["op"] == "sqrt32"]
    ev = R.events("item_disabled")
    good = [x for x in R.legs(kind="sweep", status="pass") if x["sweep"]["item"] == "rint32-rne"]
    c("item disabled: the item whose logs cannot be read was tried three times (all parse_error) and then disabled, recorded",
      len(bad) == 3 and all(x["status"] == "parse_error" for x in bad) and len(ev) == 1 and "sqrt32-rne" in ev[0]["detail"],
      f"{len(bad)} attempts {[x['status'] for x in bad]}, {len(ev)} events")
    c("item disabled: the other item went on past it (at least three passing slices, some after the event)",
      len(good) >= 3 and any(x["start_epoch"] > ev[0]["epoch"] for x in good) if ev else False, f"{len(good)} passing")
    c("item disabled: nothing of the disabled item started after the event", bool(ev) and all(x["start_epoch"] < ev[0]["epoch"] for x in bad))
    c("item disabled: status.txt names it", "disabled   sweep items: sqrt32-rne" in open(os.path.join(R.out, "status.txt")).read())
    return out + scn_quick_sweep(env, src)


def scn_quick_sweep(env: Env, src: str = HERE) -> list:
    """--quick with --sweep-items, as a process against the stand-in (parcel DR1, 2026-10-20). A: EX's 22 exhaustive items,
    none of them one of quick's own four - the case of 2026-10-19's smoke, whose every wave was empty while the log said
    the campaign was finished: the waves are now the first four named on the quad and the next two, then the next two, on
    the single and the deep. B: the only item named is disabled on the way: the empty wave that follows says so, by name,
    and does not say the campaign is finished."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    named = exhaustive_conversion_items(L)[::-1]            # reversed: "the order named" is not the catalog's order
    R = run_driver(env, "quicksweep", ["--quick", "--legs", "api-test", "--sweep-items", ",".join(named)], src=src, cap=150)
    sw = sorted((x for x in R.legs(kind="sweep") if x["image"] != "cpu"), key=lambda x: (x["start_epoch"], x["tile"] or 0))
    quad = sorted((x for x in sw if x["image"] == "quad"), key=lambda x: x["tile"] or 0)
    names_of = lambda im: [x["sweep"]["item"] for x in sw if x["image"] == im]
    c("quick sweep: with --sweep-items naming 22 items none of which is quick's own, the quad's wave is the first four named, "
      "one a tile, in the order named", [(x["tile"], x["sweep"]["item"]) for x in quad] == [(i + 1, named[i]) for i in range(4)],
      str([(x["tile"], x["sweep"]["item"]) for x in quad]))
    c("quick sweep: the single and then the deep take one item a wave, the next two named each, not the first again",
      names_of("single") == named[4:6] and names_of("deep") == named[6:8], f"{names_of('single')} {names_of('deep')}")
    host = [x for x in R.legs(kind="sweep") if x["image"] == "cpu"]
    c("quick sweep: all eight card slices passed, each of quick's own size (2^18 encodings), and the smoke exits 0",
      len(sw) == 8 and all(x["status"] == "pass" and x["sweep"]["hi"] - x["sweep"]["lo"] == 1 << 18 for x in sw) and R.rc == 0,
      f"rc {R.rc}, {len(sw)} slices, {sorted({x['status'] for x in sw})}")
    c("quick sweep: and the 14 host items among the 22 named were each served once by the pool, as CPU jobs (the card was asked "
      "for none of them), every slice passed and the file holds every one",
      sorted(x["sweep"]["item"] for x in host) == sorted(n for n in named if n not in {x["sweep"]["item"] for x in sw})
      and len(host) == 14 and all(x["status"] == "pass" and x["tile"] is None for x in host)
      and len({x["sweep"]["item"] for x in host} & {x["sweep"]["item"] for x in sw}) == 0, f"{len(host)} host slices")
    c("quick sweep: no wave was empty (no sweep_empty event), and the log never says the campaign is finished",
      not R.events("sweep_empty") and "nothing left to run" not in R.text, str([e["detail"] for e in R.events("sweep_empty")][:2]))
    R2 = run_driver(env, "quickdisabled", ["--quick", "--legs", "api-test", "--sweep-items", "sqrt32-rne"],
                    [{"leg": "soak", "op": "sqrt32", "from": 1, "do": "garbage"}], src=src, cap=150)
    dis, emp = R2.events("item_disabled"), R2.events("sweep_empty")
    c("quick sweep: the only item named gave three unreadable slices and was disabled (quad, then the single's two waves)",
      len(R2.legs(kind="sweep")) == 3 and all(x["status"] == "parse_error" for x in R2.legs(kind="sweep")) and len(dis) == 1,
      f"{[x['status'] for x in R2.legs(kind='sweep')]}, {len(dis)} events")
    c("quick sweep: the empty wave that follows says it is blocked, by name and by cause - the item disabled - and that the "
      "campaign is NOT finished, and the old 'nothing left to run in this campaign' is not said",
      len(emp) == 1 and emp[0].get("cause") == "blocked" and "sqrt32-rne" in emp[0]["detail"] and "disabled" in emp[0]["detail"]
      and "NOT finished" in emp[0]["detail"] and "nothing left to run" not in emp[0]["detail"] + R2.text
      and emp[0]["image"] == "deep" and bool(dis) and dis[0]["epoch"] <= emp[0]["epoch"], str([e["detail"] for e in emp][:2]))
    rp = os.path.join(src, "card_stress_report.py")         # src is HERE, or a plant's copy of the code
    if os.path.exists(rp):
        p = subprocess.run([sys.executable, "-B", "-I", rp, R2.out, "--no-write"], capture_output=True, text=True, timeout=120)
        c("quick sweep: the report reads a run directory that holds a sweep_empty event: exit 0, and its events line counts it",
          p.returncode == 0 and re.search(r"^\s*events\s*:.*\bsweep_empty 1\b", p.stdout, re.M) is not None,
          f"rc {p.returncode}: {p.stderr[-160:]}")
    return out


def scn_report(env: Env, src: str = HERE) -> list:
    """The report script on the normal run's records, held to figures counted here from the records
    themselves (not by the report's code); then the same run with one record changed."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    rp = os.path.join(src, "card_stress_report.py")     # src is HERE, or a plant's copy of the code
    if not os.path.exists(rp):
        skip("report", "hw/card_stress_report.py is not there")
        return out
    R = env.normal
    jpath = os.path.join(env.tmp, "rep.json")
    p = subprocess.run([sys.executable, "-B", "-I", rp, R.out, "--json", jpath], capture_output=True, text=True, timeout=120)
    txt = p.stdout
    legs = R.legs()
    n_pass = sum(r["status"] == "pass" for r in legs)
    n_skip = sum(r["status"] == "skipped" for r in legs)
    c("report: runs on a finished run, exit 0", p.returncode == 0, p.stderr[-300:])
    c("report: it states the legs recorded, passes and skips as counted from the records",
      f"{len(legs)} recorded; pass {n_pass}" in txt and f"skipped {n_skip}" in txt, txt[txt.find("== TOTALS"):][:300])
    c("report: it names every image and leg", all(k in txt for k in ("quad", "single", "deep", "dt-full", "card-segrun", "acceptance-rev8")))
    c("report: it writes report.txt beside the metrics", os.path.exists(os.path.join(R.out, "report.txt")))
    try:
        j = json.load(open(jpath))
        c("report: --json holds the same run as data", isinstance(j, dict) and len(j) > 3, str(list(j)[:6]))
    except (OSError, ValueError) as e:
        c("report: --json holds the same run as data", False, repr(e))
    cov = sum(r["sweep"]["hi"] - r["sweep"]["lo"] for r in legs
              if r["kind"] == "sweep" and r["status"] == "pass" and r["sweep"]["item"] == "sqrt32-rne")
    m = re.search(r"^\s*sqrt32-rne\s+(\d+)\s+(\d+)\s+(\d+)\s+([0-9.]+)%", txt, re.M)
    c("report: sqrt32-rne's covered encodings and percentage are the ones counted from the records",
      bool(m) and int(m.group(3)) == cov and abs(float(m.group(4)) - 100.0 * cov / 2 ** 32) < 0.0006,
      f"records say {cov}; report line {m.group(0) if m else None}")
    # parcel EX: the table's last column was the item's reach; since parcel HXd (2026-10-27) the column before the last is, and the last is its format
    mr = re.search(r"^\s*sqrt32-rne\s.*\s(\w+)\s+fp32$", txt, re.M)
    recs_reach = {r["sweep"].get("reach") for r in legs if r["kind"] == "sweep" and r["sweep"]["item"] == "sqrt32-rne"}
    c("report: and its reach column (the one before the last, the format's) is what the driver wrote into every one of its records (sqrt32 reaches the tile)",
      bool(mr) and recs_reach == {"tile"} and mr.group(1) == "tile",
      f"records say {sorted(map(str, recs_reach))}; report line {mr.group(0) if mr else None}")
    # a copy with one record changed must change the report, to the new truth
    cp = os.path.join(env.tmp, "rep-copy")
    os.makedirs(cp, exist_ok=True)
    recs = L.read_records(os.path.join(R.out, "metrics.jsonl"))[0]
    for r in recs:
        if r.get("type") == "leg" and r["leg"] == "dt-full" and r["image"] == "quad":
            r["status"] = "fail"
            r["counts"] = {"checks": 1, "failed": 1}
            r["log"] = "logs/the-planted-failure.log"
            break
    with open(os.path.join(cp, "metrics.jsonl"), "w") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")
    p2 = subprocess.run([sys.executable, "-B", "-I", rp, cp, "--no-write"], capture_output=True, text=True, timeout=120)
    c("report: one leg changed to fail: the totals say pass one fewer and fail 1, and the failure is listed with its log path",
      f"{len(legs)} recorded; pass {n_pass - 1}, fail 1" in p2.stdout and "the-planted-failure.log" in p2.stdout
      and "the-planted-failure.log" not in txt, p2.stdout[p2.stdout.find("== TOTALS"):][:300])
    return out


# ---------------------------------------------------------------------------------------
# parcel DR2 (2026-10-20): the host pool, the seeds, and coverage by tree
# ---------------------------------------------------------------------------------------

@contextlib.contextmanager
def lib_from(src: str):
    """card_stress_lib as the copy of the code under test in `src` has it (a plant's own, not the cached real one)."""
    saved = sys.modules.pop("card_stress_lib", None)
    sys.path.insert(0, src)
    try:
        yield importlib.import_module("card_stress_lib")
    finally:
        sys.path.remove(src)
        sys.modules.pop("card_stress_lib", None)
        if saved is not None:
            sys.modules["card_stress_lib"] = saved


def git_out(*args) -> "str | None":
    """git's output at ROOT, or None: the test's own reading of the facts the driver records, by its own commands."""
    try:
        p = subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


# the host-pool scenarios: a non-quick run whose card sweep has nothing to do (the items named are host items), a card leg
# that is quick, and a stand-in that runs a soak at 4 M cases a second
POOL_BASE = ["--legs", "api-test", "--weights", "quad=1,single=0,deep=0", "--sweep-minutes", "quad=5,single=5,deep=5",
             "--sweep-slice-seconds", "2", "--min-slice-seconds", "3", "--probe-cases", str(1 << 20), "--kill-after", "2"]
POOL_RATE = {"CFT_STANDIN_SOAK_RATE": "4000000"}


def pool_unit_checks(src: str = HERE) -> list:
    """In-process, on a Driver that is never run (parcel DR2). Over a whole rotation of the catalog the card's wave plans TILE
    items and never a HOST one, and the pool plans HOST items and never a tile one; two workers never take one item; and the
    seed guard refuses a slice whose tool state another (item, n) already started from."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    sys.path.insert(0, src)
    saved_lib = sys.modules.pop("card_stress_lib", None) if os.path.abspath(src) != os.path.abspath(HERE) else None
    tmp = tempfile.mkdtemp(prefix="cs-pool-")
    try:
        mod = importlib.import_module("card_stress")
        L2 = mod.L
        d = mod.Driver(mod.parse_args(["--out", os.path.join(tmp, "o"), "--dry-run", "--root", ROOT]))
        d.items = L2.sweep_items()
        q = mod.Image("quad", "/box/quad.xclbin", 4, "u50-rev8-quad", None)
        card, pool = {}, {}
        for _ in range(33):                                   # 132 card jobs: every one of the 65 tile items about twice
            for j in d.plan_wave(q, 3600, 4):
                card[j["item"].name] = j["item"].reach
                d.served[j["item"].name] = d.served.get(j["item"].name, 0) + 1
        d.served = {}
        for _ in range(120):                                  # two turns of the 60 host items
            j = d.pool_plan()
            if j is None:
                break
            pool[j["item"].name] = (j["item"].reach, j["sweep"]["reach"], j["tile"])
            d.pool_busy.pop(j["item"].name, None)             # the slice is done
            d.served[j["item"].name] = d.served.get(j["item"].name, 0) + 1
        c("pool: over a whole rotation the card's waves plan the 65 TILE items (the 43 of the scripts' campaign and the coverage "
          "wave's 22) and not one host item",
          len(card) == 65 and set(card.values()) == {"tile"}, f"{len(card)} items, reaches {sorted(set(card.values()))}")
        c("pool: and the pool's slices are the 60 HOST items (the 47 and the wave's 13 class-level ones) and not one tile item, no "
          "tile pinned, each record saying reach host",
          len(pool) == 60 and {v[0] for v in pool.values()} == {"host"} and {v[1] for v in pool.values()} == {"host"}
          and {v[2] for v in pool.values()} == {None}, f"{len(pool)} items, {sorted({v[0] for v in pool.values()})}")
        d.pool_busy.clear()
        j1, j2 = d.pool_plan(), d.pool_plan()
        c("pool: two workers never take one item at once (the second plan, with the first still in flight, is another item)",
          j1 is not None and j2 is not None and j1["item"].name != j2["item"].name
          and set(d.pool_busy) == {j1["item"].name, j2["item"].name})
        # the seed guard
        it = next(i for i in d.items if i.kind == "random" and i.reach == L2.TILE)
        st = it.seed_for(0) | 1
        d.seed_n = {}
        d.seed_states = {st: ("some-other-item", 7)}
        try:
            d.plan_wave(q, 3600, 1, [it.name])
            raised = None
        except RuntimeError as e:
            raised = str(e)
        c("seeds: a slice whose tool state another (item, n) already started from is refused, by name, naming both",
          raised is not None and it.name in raised and "some-other-item" in raised and "slice 7" in raised, str(raised))
        d.seed_states = {st: (it.name, 0)}
        try:
            again = len(d.plan_wave(q, 3600, 1, [it.name])) == 1
        except RuntimeError:
            again = False
        c("seeds: the same item and n again (a slice served again after a failure) is not refused", again)
        # the run's rules reach a worker: started below the disk floor (above any disk's free space) it plans nothing and returns at once
        d3 = mod.Driver(mod.parse_args(["--out", os.path.join(tmp, "o3"), "--dry-run", "--root", ROOT, "--disk-floor-gb", "1000000000"]))
        os.makedirs(d3.out, exist_ok=True)     # the floor is read from the filesystem the run's directory is on
        d3.items = L2.sweep_items()
        t3 = threading.Thread(target=d3.pool_worker, args=(1,), daemon=True)
        t3.start()
        t3.join(5)
        returned = not t3.is_alive()
        d3.pool_stop.set()                     # (only a worker that did not return needs this)
        t3.join(10)
        c("pool: a worker started below the disk floor plans nothing and returns at once",
          returned and not d3.pool_busy and not d3.served and d3.pool_served == 0, f"returned {returned}")
    except Exception as e:                     # a driver that cannot be driven this way is a red check, not a crash
        c("pool: the driver could be driven in-process", False, repr(e))
    finally:
        sys.path.remove(src)
        sys.modules.pop("card_stress", None)
        if saved_lib is not None:
            sys.modules["card_stress_lib"] = saved_lib
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def cpu_parse_checks(src: str = HERE) -> list:
    """parse_soak(cpu=True), the parser of a host-pool job, on REAL logs of the software backend (hw/card_stress_fixtures/: the same
    tools, made on the path the pool runs, with no CFT_SOAK_ARTIFACT): they pass; the same log whose backend line names a DEVICE
    is refused by name (a CPU job that opened the card); and so is one that names no backend."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    index = {}
    with open(os.path.join(FIX, "INDEX.txt"), "r", encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip() and not ln.startswith("#"):
                nm, rc, cmd = ln.rstrip("\n").split("\t", 2)
                index[nm] = (int(rc), cmd)
    with lib_from(src) as L2:
        items = {it.name: it for it in L2.sweep_items()}

        def refusal(fn):
            try:
                fn()
            except L2.VerdictError as e:
                return str(e)
            return None
        for nm, iname in (("c5-nextup32.txt", "nextup32"), ("c5x-conv32to64-all.txt", "conv32to64-all"),
                          ("c5x-cvtto32-all.txt", "cvtto32-all-rup")):
            it = items[iname]
            op, lo, hi, mode = fixture_job(index, nm)
            t, rc = fixture(nm), index[nm][0]
            exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)

            def parse(text, it=it, exp=exp, cover=cover, rc=rc):
                return L2.parse_soak(text, rc, it.op, it.verdict_mode, None, exp, cover, cpu=True)
            why = refusal(lambda: parse(t))
            dev = refusal(lambda: parse(t.replace("soaking the software backend", "soaking the DEVICE backend: /box/quad.xclbin")))
            none = refusal(lambda: parse(t.replace("soaking the software backend\n", "")))
            c(f"cpu parser {nm}: a real log of the software backend passes as a host job's, and a log that names a DEVICE is refused "
              f"as a CPU job that opened the card, one that names no backend is refused",
              "soaking the software backend" in t and why is None and dev is not None and dev.startswith(L2.CPU_OPENED_CARD)
              and none is not None and "software backend" in none, f"{why} | {dev} | {none}")
    return out


def append_lock_checks(src: str = HERE) -> list:
    """The metrics file has one writer at a time in this process (parcel DR2). Eight threads - the host pool's workers, the card's
    thread, the telemetry sampler - append at one instant, over and over. THE CAUSE, on every platform: the write is slowed by 5 ms
    inside, and no two threads may ever be inside it together (a lock held across the write makes this true; without it all eight
    are). THE SYMPTOM is what the file shows without the lock, and the two kinds of host show it differently (MEASURED with this
    check's own shape, 60 trials of eight threads by twelve rounds, the lock replaced by a no-op). Windows, whose emulation of
    O_APPEND seeks to the end and then writes, lets two writers at once overwrite each other: records were lost in 60 trials of 60
    (2,841 of 5,760 records in all; a dry run lost a leg record that way when the pool's workers finished together) and the file's
    order was not its epochs' order in 7 (Windows 11, Python 3.12.9). POSIX appends atomically, so no record is lost or torn, but
    the epoch is stamped before the write, so without the lock the file's order stops being its epochs' order: in 53 trials of 60
    (WSL2, Ubuntu 22.04, Python 3.10.12; 12 of 12 for verifier-VDR2). With the lock all of it is 0 of 60 on both. The check asks for
    the three things together - every record in the file, none torn, in the order of its epochs - and is red without the lock on both
    hosts (every time on Windows, most times on POSIX), which is why the cause is checked as well. An earlier version of this
    docstring said that only Windows shows the symptom, and gave 4 damaged trials in 60 with no record lost: the script that
    measured that gave both of its passes' files one name, so the second pass appended to the first's and the duplicates hid the loss."""
    out: list = []
    tmp = tempfile.mkdtemp(prefix="cs-app-")
    real_write = os.write
    try:
        with lib_from(src) as L2:
            n_thr, rounds = 8, 12
            state = {"in": 0, "max": 0}
            mu = threading.Lock()

            def slow_write(fd, data):
                with mu:
                    state["in"] += 1
                    state["max"] = max(state["max"], state["in"])
                time.sleep(0.005)
                try:
                    return real_write(fd, data)
                finally:
                    with mu:
                        state["in"] -= 1

            def run(path):
                bar = threading.Barrier(n_thr)

                def work(k):
                    for i in range(rounds):
                        bar.wait()
                        L2.append_record(path, {"type": "t", "k": k, "i": i})
                ts = [threading.Thread(target=work, args=(k,)) for k in range(n_thr)]
                for t in ts:
                    t.start()
                for t in ts:
                    t.join(120)

            os.write = slow_write
            try:
                run(os.path.join(tmp, "slow.jsonl"))
            finally:
                os.write = real_write
            out.append(("pool: no two threads are ever inside the metrics file's write at once (eight threads, twelve rounds, the write "
                        "slowed to 5 ms: the most at once was one)", state["max"] == 1, f"{state['max']} writers at once"))
            path = os.path.join(tmp, "metrics.jsonl")
            run(path)
            recs, partial, bad = L2.read_records(path)
            got = sorted((r["k"], r["i"]) for r in recs)
            ep = [r["epoch"] for r in recs]
            out.append(("pool: records written by eight threads at one instant are all in the file, none torn, and in the order of their epochs",
                        got == [(k, i) for k in range(n_thr) for i in range(rounds)] and not bad and not partial and ep == sorted(ep),
                        f"{len(recs)} of {n_thr * rounds} records, bad {bad}"))
    finally:
        os.write = real_write
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def scn_pool_stop(env: Env, src: str = HERE) -> list:
    """STOP and the deadline end host jobs. A host job is in flight (nextup32's first slice hangs for ever) and another
    item's slices run all the while (logb32's, quick). A: STOP is touched during a card leg that takes 9 s. No host slice starts
    after it; the run ends when the card leg has, not when the hung job would have; the hung job is terminated and recorded
    as an EVENT and not as a slice (a killed slice recorded as a parse_error would count toward disabling its item). B: the
    same with the deadline."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    base = POOL_BASE + ["--sweep-items", "nextup32,logb32", "--host-workers", "2"]
    base[base.index("--legs") + 1] = "dt-full"
    sc = [{"leg": "soak", "op": "nextup32", "nth": [1], "do": "hang"}, {"leg": "dt-full", "nth": [1], "do": "slow:9"}]
    r = start_driver(env, "poolstop", ["--until", until(180)] + base, sc, src=src, extra_env=POOL_RATE)
    log = os.path.join(r.out, "driver.log")
    began = wait_for(lambda: os.path.exists(log) and "leg dt-full on quad starts" in open(log).read()
                     and any(f.startswith("hang-soak-") for f in os.listdir(r.state)), 120)
    time.sleep(2.0)
    t_touch = time.time()
    n_before = len([x for x in r.legs(kind="sweep") if x["image"] == "cpu"])
    stop_run(r)
    r.finish(120)
    end = r.last("run_end") or {}
    host = [x for x in r.legs(kind="sweep") if x["image"] == "cpu"]
    pids = [int(open(os.path.join(r.state, f)).read()) for f in os.listdir(r.state) if f.startswith("hang-soak-")]
    ab = [e for e in r.events("host_job_abandoned")]
    c("pool stop: the host pool was working beside the card leg (logb32 slices recorded, nextup32's first hung) when STOP was touched",
      began and n_before >= 2 and len(pids) == 1, f"began {began}, {n_before} host slices before, {len(pids)} hung")
    c("pool stop: no host slice STARTED after STOP (a second of margin for a worker that had just passed its check)",
      began and not [x for x in host if x["start_epoch"] > t_touch + 1.0],
      str([(x["sweep"]["item"], round(x["start_epoch"] - t_touch, 1)) for x in host if x["start_epoch"] > t_touch + 1.0][:4]))
    c("pool stop: the run ended by STOP (exit 0) when the card leg had, nine seconds long, plus the pool's grace and a margin",
      r.rc == 0 and end.get("reason") == "stop_file" and end.get("epoch", 1e12) - t_touch <= 9 + 2 + 15,
      f"rc {r.rc}, {end.get('reason')}, {end.get('epoch', 0) - t_touch:.1f} s after STOP")
    c("pool stop: the hung host job was terminated (its process is gone) and is NOT a recorded slice: an event names it, no leg "
      "of nextup32 exists, and the item was neither disabled nor quarantined",
      bool(pids) and not any(pid_alive(p) for p in pids) and len(ab) == 1 and "nextup32" in ab[0]["detail"]
      and not [x for x in host if x["sweep"]["item"] == "nextup32"]
      and not r.events("item_disabled") and not r.events("quarantine"), f"{len(ab)} events, {[x['sweep']['item'] for x in host][:3]}")
    # B: the deadline
    sc2 = [{"leg": "soak", "op": "nextup32", "nth": [1], "do": "hang"}]
    t0 = time.time()
    deadline = t0 + 14
    r2 = start_driver(env, "pooldeadline", ["--until", until(14)] + POOL_BASE + ["--sweep-items", "nextup32,logb32", "--host-workers", "2"],
                      sc2, src=src, extra_env=POOL_RATE)
    r2.finish(120)
    end2 = r2.last("run_end") or {}
    host2 = [x for x in r2.legs(kind="sweep") if x["image"] == "cpu"]
    pids2 = [int(open(os.path.join(r2.state, f)).read()) for f in os.listdir(r2.state) if f.startswith("hang-soak-")]
    c("pool deadline: the run ended at the deadline (exit 0), no host slice started after it, and the hung job was terminated "
      "and recorded as an event and not as a slice",
      r2.rc == 0 and end2.get("reason") == "deadline" and end2.get("epoch", 1e12) - deadline <= 20
      and not [x for x in host2 if x["start_epoch"] > deadline + 1.0] and len(host2) >= 2
      and len(pids2) == 1 and not any(pid_alive(p) for p in pids2) and len(r2.events("host_job_abandoned")) == 1
      and not [x for x in host2 if x["sweep"]["item"] == "nextup32"],
      f"rc {r2.rc}, {end2.get('reason')}, {end2.get('epoch', 0) - deadline:.1f} s past it, {len(host2)} host slices")
    return out


def git_in(repo, *args):
    """git run in `repo` with its identity given on the command line, so that nobody's configuration is read for it or changed."""
    return subprocess.run(["git", "-c", "user.name=card-stress-test", "-c", "user.email=card-stress-test@example.invalid",
                           "-c", "commit.gpgsign=false", "-C", repo] + list(args), capture_output=True, text=True, timeout=60)


# the files the driver's build step looks into at --root, for the marker strings that tell it a tree is not stale (a driver
# started on a scratch repository without them ends at the build step, "build_failed")
MARKER_FILES = ("host/tests/seq_check.py", "programs/acceptance.py", "hw/card-segrun.sh", "hw/card_stress.py")


def make_scratch_repo(path, copy=()):
    """A repository of its own with one commit (the files of `copy`, copied from this tree, or empty), for a test that moves
    HEAD; None where git cannot make one."""
    try:
        os.makedirs(path, exist_ok=True)
        if subprocess.run(["git", "init", "-q", path], capture_output=True, text=True, timeout=60).returncode != 0:
            return None
        for rel in copy:
            os.makedirs(os.path.dirname(os.path.join(path, rel)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, rel), os.path.join(path, rel))
        if copy and git_in(path, "add", "-A").returncode != 0:
            return None
        return path if git_in(path, "commit", "-q", "--allow-empty", "-m", "first").returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def pool_tree_unit_checks(src: str = HERE) -> list:
    """A moved tree stops the host pool's workers (parcel DR2, after verifier-VDR2's (b-1): the records said so and the workers asked
    should_stop(git=False)). In-process, on Drivers that are never run, rooted in a scratch repository with the tree test switched on
    (--check-tree-in-dry-run: a plain dry run has it off by design) whose HEAD this test moves. The main loop's test says tree_moved;
    a worker started after the move plans nothing and returns at once, and has latched the same stop."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    tmp = tempfile.mkdtemp(prefix="cs-tree-")
    repo = make_scratch_repo(os.path.join(tmp, "repo"))
    if repo is None:
        skip("pool tree (unit)", "git cannot make a scratch repository on this host")
        rmtree_force(tmp)
        return []
    sys.path.insert(0, src)
    saved_lib = sys.modules.pop("card_stress_lib", None) if os.path.abspath(src) != os.path.abspath(HERE) else None
    try:
        mod = importlib.import_module("card_stress")
        L2 = mod.L

        def driver(name, *extra):
            d = mod.Driver(mod.parse_args(["--out", os.path.join(tmp, name), "--dry-run", "--root", repo] + list(extra)))
            os.makedirs(d.out, exist_ok=True)
            d.items = L2.sweep_items()
            d.head = d.git_head()
            return d
        dm, dw, dp = driver("main", "--check-tree-in-dry-run"), driver("worker", "--check-tree-in-dry-run"), driver("plain")
        before = [dm.should_stop(), dw.should_stop()]
        moved = git_in(repo, "commit", "-q", "--allow-empty", "-m", "second").returncode == 0 and dm.git_head() != dm.head
        sm = dm.should_stop()
        t = threading.Thread(target=dw.pool_worker, args=(1,), daemon=True)
        t.start()
        t.join(5)
        returned = not t.is_alive()
        dw.pool_stop.set()                     # (only a worker that did not return needs this)
        t.join(10)
        sp = dp.should_stop()
        c("pool tree: before HEAD moves no driver is told to stop (git is on, in a scratch repository, so the checks below can fail)",
          before == [None, None] and bool(dm.head) and dm.tree_check and dw.tree_check, f"{before}, head {dm.head[:12]}")
        c("pool tree: the main loop's test says tree_moved, exit 3, once HEAD has moved",
          moved and sm is not None and sm.reason == "tree_moved" and sm.exit_code == 3, f"moved {moved}, {sm and (sm.reason, sm.exit_code)}")
        c("pool tree: a worker started after HEAD moved plans nothing and returns at once, having latched the same stop (no host slice starts)",
          returned and not dw.pool_busy and not dw.served and dw.pool_served == 0 and dw.tree_stop is not None
          and dw.tree_stop.reason == "tree_moved", f"returned {returned}, busy {list(dw.pool_busy)}, latched {dw.tree_stop and dw.tree_stop.reason}")
        c("pool tree: a plain --dry-run does not test the tree, by design (its --root may be a checkout somebody is committing to)",
          sp is None and not dp.tree_check, f"{sp}")
    except Exception as e:                     # a driver that cannot be driven this way is a red check, not a crash
        c("pool tree: the driver could be driven in-process", False, repr(e))
    finally:
        sys.path.remove(src)
        sys.modules.pop("card_stress", None)
        if saved_lib is not None:
            sys.modules["card_stress_lib"] = saved_lib
        rmtree_force(tmp)
    c("pool tree: the scratch repository is removed afterwards (git's object files are read-only, which keeps a plain rmtree from "
      "removing it on Windows)", not os.path.exists(tmp), tmp)
    return out


def scn_pool_tree(env: Env, src: str = HERE) -> list:
    """A moved tree stops the host pool, as a process (parcel DR2, after verifier-VDR2's (b-1)). git is ENABLED - a dry run has the tree
    test off unless --check-tree-in-dry-run - and the driver's --root is a scratch repository whose HEAD this test moves while a card
    leg of 12 s is in flight. The main loop looks at the tree only between legs, so in those seconds only a worker's own test can stop
    the pool, which is running two quick host items all the while. After the commit no host slice may START; the run ends at the
    leg's end by tree_moved (exit 3), recorded as the main loop records any stop (one event, run_end's reason)."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    repo = make_scratch_repo(os.path.join(env.tmp, "treerepo"), MARKER_FILES)
    if repo is None:
        skip("pool tree", "git cannot make a scratch repository on this host")
        return []
    base = POOL_BASE + ["--sweep-items", "logb32,class32", "--host-workers", "2", "--root", repo, "--check-tree-in-dry-run"]
    base[base.index("--legs") + 1] = "dt-full"
    sc = [{"leg": "dt-full", "nth": [1], "do": "slow:12"}]
    r = start_driver(env, "pooltree", ["--until", until(180)] + base, sc, src=src, extra_env=POOL_RATE)
    log = os.path.join(r.out, "driver.log")
    began = wait_for(lambda: os.path.exists(log) and "leg dt-full on quad starts" in open(log).read()
                     and len([x for x in r.legs(kind="sweep") if x["image"] == "cpu"]) >= 3, 120)
    q = git_in(repo, "commit", "-q", "--allow-empty", "-m", "second")
    t_move = time.time()
    n_before = len([x for x in r.legs(kind="sweep") if x["image"] == "cpu"])
    if not wait_for(lambda: r.proc.poll() is not None, 30):      # the run ends by itself within the leg's seconds; a defect must
        stop_run(r)                                              # not make this wait for the deadline
    r.finish(120)
    end = r.last("run_end") or {}
    host = [x for x in r.legs(kind="sweep") if x["image"] == "cpu"]
    late = [x for x in host if x["start_epoch"] > t_move + 1.0]
    ev = r.events("tree_moved")
    c("pool tree: the pool was working beside the card's 12-second leg when HEAD moved (three host slices already recorded)",
      began and q.returncode == 0 and n_before >= 3, f"began {began}, commit rc {q.returncode}, {n_before} host slices before")
    c("pool tree: after HEAD moved no host slice STARTED (a second of margin for a worker that had just passed its check), though the "
      "card's leg went on for seconds more",
      began and not late, str([(x["sweep"]["item"], round(x["start_epoch"] - t_move, 1)) for x in late][:5]))
    c("pool tree: the run ended by tree_moved at the main loop's next check, exit 3, recorded as it records any stop: one event "
      "tree_moved and run_end's reason tree_moved",
      r.rc == 3 and end.get("reason") == "tree_moved" and end.get("exit") == 3 and len(ev) == 1,
      f"rc {r.rc}, run_end {end.get('reason')}, {len(ev)} events")
    return out


def scn_pool_failure(env: Env, src: str = HERE) -> list:
    """A host job's failure is its item's, never the card's. Every nextup32 job prints the tool's 'no such device' and exits 2
    (what makes a CARD leg no_device and counts toward stopping the run); logb32's first slice disagrees with the oracle.
    --max-card-failures is 2, so the card's rule, applied to a host job, would stop this run in its second slice."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    sc = [{"leg": "soak", "op": "nextup32", "from": 1, "do": "nodevice"}, {"leg": "soak", "op": "logb32", "nth": [1], "do": "mismatch"}]
    R = run_driver(env, "poolfail", ["--until", until(14)] + POOL_BASE + ["--sweep-items", "nextup32,logb32,class32", "--host-workers", "3",
                                                                          "--max-card-failures", "2", "--quarantine-after", "2"],
                   sc, src=src, cap=120, extra_env=POOL_RATE)
    host = [x for x in R.legs(kind="sweep") if x["image"] == "cpu"]
    nu = [x for x in host if x["sweep"]["item"] == "nextup32"]
    lb = sorted((x for x in host if x["sweep"]["item"] == "logb32"), key=lambda x: x["start_epoch"])
    st = open(os.path.join(R.out, "status.txt")).read()
    c("pool failure: the run was not stopped by its host jobs failing: it ran to its deadline (exit 0, no STOPPED.txt), "
      "though --max-card-failures is 2",
      R.rc == 0 and (R.last("run_end") or {}).get("reason") == "deadline" and not os.path.exists(os.path.join(R.out, "STOPPED.txt")),
      f"rc {R.rc}: {R.text[-200:]}")
    c("pool failure: a host job that prints 'no such device' is a parse_error of ITS item - never no_device - three times, "
      "and then the item is disabled, recorded, and the pool goes on with the others",
      len(nu) == 3 and all(x["status"] == "parse_error" for x in nu) and len(R.events("item_disabled")) == 1
      and "nextup32" in R.events("item_disabled")[0]["detail"] and len([x for x in host if x["status"] == "pass"]) >= 3,
      str([(x["status"], x["reason"]) for x in nu][:3]))
    c("pool failure: nor did it start the card's recovery ladder (no pause, no image switch), and the card's streak is 0",
      not R.events("pause") and not R.events("recover_start") and not R.events("image_switch")
      and re.search(r"^card\s+consecutive failures 0 of 2$", st, re.M) is not None, st[st.find("card "):][:80])
    c("pool failure: a host job that disagrees with the oracle is a recorded disagreement (status fail, with its operands) and "
      "the slice counts as covered; the next slice of the item passes",
      len(lb) >= 2 and lb[0]["status"] == "fail" and lb[0]["disagreements"] and lb[1]["status"] == "pass"
      and "disagreements 1" in st, str([(x["status"]) for x in lb][:3]))
    api = R.legs("api-test")
    c("pool failure: the card's own legs were not touched: there were api-test legs and every one passed",
      len(api) >= 1 and all(x["status"] == "pass" for x in api), f"{len(api)} legs: {sorted({x['status'] for x in api})}")
    return out


def scn_pool_survives(env: Env, src: str = HERE) -> list:
    """A failure in the CARD's cycle must not take the host pool's jobs with it. The cycle's tally raises once (the fault of
    scn_internal_error: the driver records driver_error, terminates what the card side started, and goes on); a host job is in
    flight meanwhile (nextup32's first slice takes 9 s). It must run to its end and be recorded as a pass, not be killed with the
    card's children and recorded as a failure of its item."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    if src == HERE:
        src = make_plant_copy(env, "inject-pool", INJECT)
    base = list(POOL_BASE)
    base[base.index("--legs") + 1] = "api-test,dt-i"
    R = run_driver(env, "poolsurvive", ["--until", until(26)] + base + ["--sweep-items", "nextup32", "--host-workers", "1"],
                   [{"leg": "soak", "op": "nextup32", "nth": [1], "do": "slow:9"}], src=src, cap=120, extra_env=POOL_RATE)
    first = sorted((x for x in R.legs(kind="sweep") if x["image"] == "cpu"), key=lambda x: x["start_epoch"])[:1]
    err = R.events("driver_error")
    c("pool survives: the card's cycle failed (one driver_error, its traceback recorded) while a host job was in flight",
      len(err) == 1 and "injected fault" in err[0]["detail"] and bool(first) and first[0]["start_epoch"] < err[0]["epoch"] < first[0]["end_epoch"],
      f"{len(err)} driver_error events; first host slice {[(x['start_epoch'], x['end_epoch']) for x in first]}")
    c("pool survives: the host job in flight when the card's cycle failed ran to its end and is a recorded PASS (not killed with the "
      "card's children and recorded as a failure of its item), and the run went on to its deadline",
      bool(first) and first[0]["status"] == "pass" and not first[0]["killed"] and first[0]["duration_s"] >= 8.5
      and R.rc == 0 and (R.last("run_end") or {}).get("reason") == "deadline" and not R.events("item_disabled"),
      f"rc {R.rc}: {first[:1]}")
    return out


def scn_pool_nice(env: Env, src: str = HERE) -> list:
    """POSIX: a host job is niced and under `timeout` like every leg (the stand-in prints how it was started). Skipped by name on
    Windows, which has neither."""
    if not POSIX:
        skip("pool nice", "needs POSIX (`nice` and `timeout`)")
        return []
    R = run_driver(env, "poolnice", ["--quick", "--legs", "api-test", "--sweep-items", "nextup32,rem32", "--host-workers", "2"],
                   src=src, cap=120)
    host = [x for x in R.legs(kind="sweep") if x["image"] == "cpu"]
    want = min(19, os.nice(0) + 10)          # `nice -n 10` adds to the caller's niceness
    return [(f"pool nice (POSIX): a host job runs at `nice -n 10` (this test's own niceness {os.nice(0)} + 10, at most 19: {want}) and under "
             f"`timeout --signal=TERM -k 2 <secs>s`, like every leg",
             len(host) == 2 and all(f"standin: nice {want}" in log_text(R, x)
                                    and re.search(r"standin: parent: timeout --signal=TERM -k 2 \d+s ", log_text(R, x)) is not None for x in host),
             str([log_text(R, x)[:300] for x in host][:1]))]


def scn_pool_resume(env: Env, src: str = HERE) -> list:
    """--resume holds for the pool: a run stopped after some host slices is continued from the records alone - the next slice is
    the first uncovered one, nothing is run twice, and the rate measured on the cpu image is rebuilt (the first slice is not the
    probe size again)."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    args = POOL_BASE + ["--sweep-items", "nextup32", "--host-workers", "1", "--sweep-slice-seconds", "4"]
    A = start_driver(env, "poolresA", ["--until", until(120)] + args, src=src, extra_env=POOL_RATE)
    wait_for(lambda: len([x for x in A.legs(kind="sweep", status="pass") if x["image"] == "cpu"]) >= 3, 90)
    stop_run(A)
    A.finish(60)
    passA = [x for x in A.legs(kind="sweep", status="pass") if x["image"] == "cpu"]
    covA = max((x["sweep"]["hi"] for x in passA), default=0)
    c("pool resume: run A served at least three host slices of nextup32, the first the probe size, from 0",
      len(passA) >= 3 and passA[0]["sweep"]["lo"] == 0 and passA[0]["sweep"]["hi"] == 1 << 20, f"{len(passA)} slices")
    if len(passA) < 3:
        return out
    os.remove(os.path.join(A.out, "STOP"))               # a stale STOP would refuse the resume, by design
    env.n += 1
    cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", A.out, "--resume", "--dry-run",
           "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--guard-poll", "1", "--until", until(14)] + args
    for nm, pth in env.imgs.items():
        cmd += ["--image", f"{nm}={pth}"]
    e = dict(os.environ)
    e.update(POOL_RATE)
    e["CFT_STANDIN_STATE"] = A.state
    e.pop("CFT_STANDIN_SCENARIO", None)
    p = subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=ROOT, timeout=150)
    R = Run(A.out)
    recs = R.recs
    second = [i for i, x in enumerate(recs) if x.get("type") == "run_start"][1]
    after = [x for x in recs[second:] if x.get("type") == "leg" and x["kind"] == "sweep" and x["image"] == "cpu"]
    c("pool resume: the resumed run's first host slice starts exactly where run A's coverage ended, and passes",
      p.returncode == 0 and bool(after) and after[0]["status"] == "pass" and after[0]["sweep"]["lo"] == covA,
      f"rc {p.returncode}; A covered to {covA}; B's first {after[0]['sweep'] if after else None}")
    allpass = [x for x in recs if x.get("type") == "leg" and x["kind"] == "sweep" and x["image"] == "cpu" and x["status"] == "pass"]
    iv = [(x["sweep"]["lo"], x["sweep"]["hi"]) for x in allpass]
    merged = L.merge_intervals(iv)
    c("pool resume: after it the passing host slices are one contiguous range from 0, longer than A's, and no range was run twice",
      len(merged) == 1 and merged[0][0] == 0 and merged[0][1] > covA and sum(h - l for l, h in iv) == merged[0][1], str(merged[:3]))
    c("pool resume: the rate measured on cpu was rebuilt from the records (B's first slice is not the probe size again)",
      bool(after) and after[0]["sweep"]["hi"] - after[0]["sweep"]["lo"] != 1 << 20, str([x["sweep"]["hi"] - x["sweep"]["lo"] for x in after][:3]))
    return out


def seed_checks(src: str = HERE) -> list:
    """The seed schedule, shown with the method of docs/studies/swp-a/seed_audit.py over the driver's own catalog: the tool
    starts from state = seed | 1, and no two (item, n) may start it from one state."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    with lib_from(src) as L2:
        rnd = [it for it in L2.sweep_items() if it.kind == "random"]
        c("seeds: the index table is the catalog's 54 random items, by name, in the catalog's order, each once; item i has index i",
          [it.name for it in rnd] == list(L2.RANDOM_SEED_ORDER) and len(set(L2.RANDOM_SEED_ORDER)) == 54
          and [it.seed_index for it in rnd] == list(range(54)))
        probed = {it.name: it.seed_index for it in L2.sweep_items(("rne",), ("rne",)) if it.seed_index is not None}
        c("seeds: an item's seeds do not depend on which other items exist: a run whose probes dropped the directed scaleB and cvtFrom "
          "modes (fewer than the 54 random items, some) gives every item it still has the same index",
          0 < len(probed) < 54 and all(L2.RANDOM_SEED_INDEX[n] == i for n, i in probed.items()), f"{len(probed)} random items")
        ns = list(range(600)) + [10 ** 5, 10 ** 6, 2 ** 20, 2 ** 31, 2 ** 38]
        states: dict = {}
        for it in rnd:
            for n in ns:
                states.setdefault(it.seed_for(n) | 1, []).append((it.name, n))
        c("seeds: over the 54 random items x 605 slice numbers (to 2^38) no two (item, n) start the tool from one state "
          "(seed_audit.py's method: count the states the tool's `| 1` leaves)", len(states) == 54 * len(ns),
          f"{len(states)} states for {54 * len(ns)} slices; shared: {[v for v in states.values() if len(v) > 1][:2]}")
        c("seeds: every seed is odd, so the tool's `| 1` changes nothing, and fits the 64 bits strtoull reads",
          all(it.seed_for(n) % 2 == 1 and it.seed_for(n) < 2 ** 64 for it in rnd for n in ns))
        old: dict = {}
        for it in rnd:
            for n in range(57):
                old.setdefault((it.base_seed + 7919 * n) | 1, []).append((it.name, n))
        shared_old = sum(len(v) for v in old.values() if len(v) > 1)
        c("seeds: CONTROL, the same method on the schedule before 2026-10-20 (base_seed + 7919 n, 54 items x n = 0..56, the grid of "
          "seed_audit.py) finds 2,962 of 3,078 slices on a shared state, as the study did: the check can fail",
          shared_old == 2962 and len(old) == 1597, f"{shared_old} slices shared, {len(old)} states")
        try:
            rnd[0].seed_for(2 ** 39)
            refused = None
        except ValueError as e:
            refused = str(e)
        c("seeds: a slice number the seed has no room for is refused, by name", refused is not None and rnd[0].name in refused, str(refused))
        saved = dict(L2.RANDOM_SEED_INDEX)
        try:
            del L2.RANDOM_SEED_INDEX["rem32"]
            try:
                L2.sweep_items()
                unnamed = None
            except ValueError as e:
                unnamed = str(e)
        finally:
            L2.RANDOM_SEED_INDEX.clear()
            L2.RANDOM_SEED_INDEX.update(saved)
        c("seeds: a random item missing from the table is refused by name when the catalog is built (append it, never insert)",
          unnamed is not None and "rem32" in unnamed and "RANDOM_SEED_ORDER" in unnamed, str(unnamed))
    return out


def scn_seeds(env: Env, src: str = HERE) -> list:
    """The seeds across runs, as processes (parcel DR2). A: a fresh run draws each item from n = 0 with the new seeds. B: a new
    --out that NAMES A (--earlier-runs) starts every item above A's highest n, so no seed repeats. C: a named directory that is
    no run is refused by name, before anything starts. D: a run made by the schedule before 2026-10-20 (the old formula, the
    collisions the study measured in it) is RESUMED by this driver: its new slices continue the n, meet none of the old states,
    and say seed_scheme 2."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    def rnd(R):
        return [x for x in R.legs(kind="sweep") if "seed_n" in x["sweep"]]

    items = "div32-rne,div32-rtz"
    qargs = ["--quick", "--legs", "api-test", "--sweep-items", items]
    idx = {n: i for i, n in enumerate(L.RANDOM_SEED_ORDER)}          # the table as this test knows it: by name
    A = run_driver(env, "seedsA", qargs, src=src, cap=150)
    sa = rnd(A)
    na = {}
    for x in sa:
        na.setdefault(x["sweep"]["item"], []).append(x["sweep"]["seed_n"])
    c("seeds A: a fresh run draws both items from n = 0, contiguous, each seed (item index << 40) | (n << 1) | 1 as the test computes it, "
      "and the record says seed_scheme 2",
      len(sa) == 6 and all(sorted(v) == list(range(len(v))) for v in na.values()) and set(na) == set(items.split(","))
      and all(x["sweep"]["seed"] == (idx[x["sweep"]["item"]] << 40) | (x["sweep"]["seed_n"] << 1) | 1 and x["sweep"]["seed_scheme"] == 2
              for x in sa), f"{len(sa)} slices, n by item {na}")
    maxa = {k: max(v) for k, v in na.items()}
    B = run_driver(env, "seedsB", qargs + ["--earlier-runs", A.out], src=src, cap=150)
    sb = rnd(B)
    nb = {}
    for x in sb:
        nb.setdefault(x["sweep"]["item"], []).append(x["sweep"]["seed_n"])
    rsb = B.recs[0] if B.recs else {}
    c("seeds B: a new --out naming run A starts each item at A's highest n + 1 and goes on contiguously",
      len(sb) == 6 and all(sorted(v) == list(range(maxa[k] + 1, maxa[k] + 1 + len(v))) for k, v in nb.items()), f"A's max {maxa}, B's n {nb}")
    c("seeds B: run_start says which runs were named and the first n each item got from them",
      (rsb.get("earlier_runs") or {}).get("first_n") == {k: v + 1 for k, v in maxa.items()}
      and [d["dir"] for d in (rsb.get("earlier_runs") or {}).get("dirs", [])] == [A.out], str(rsb.get("earlier_runs"))[:300])
    st_a = {x["sweep"]["seed"] | 1 for x in sa}
    st_b = {x["sweep"]["seed"] | 1 for x in sb}
    c("seeds B: no seed of B is a seed of A: the tool's states (seed | 1) of the two runs are twelve different ones",
      len(st_a) == 6 and len(st_b) == 6 and not st_a & st_b, f"{len(st_a)} + {len(st_b)} states, common {sorted(st_a & st_b)[:2]}")
    # C: refused by name
    empty = os.path.join(env.tmp, "not-a-run")
    os.makedirs(empty, exist_ok=True)
    damaged = os.path.join(env.tmp, "damaged-run")
    os.makedirs(damaged, exist_ok=True)
    with open(os.path.join(damaged, "metrics.jsonl"), "w") as fh:
        fh.write('{"type":"run_start"}\nthis line is not json\n')
    C1 = run_driver(env, "seedsC1", qargs + ["--earlier-runs", empty], src=src, cap=60)
    C2 = run_driver(env, "seedsC2", qargs + ["--earlier-runs", damaged], src=src, cap=60)
    C3 = run_driver(env, "seedsC3", qargs + ["--earlier-runs", A.out + "-no-such"], src=src, cap=60)
    c("seeds C: a named directory with no metrics.jsonl is refused by name (exit 2), the directory and the file named, and nothing started",
      C1.rc == 2 and empty in C1.text and "no metrics.jsonl" in C1.text and not os.path.exists(os.path.join(C1.out, "metrics.jsonl")),
      f"rc {C1.rc}: {C1.text[-300:]}")
    c("seeds C: so are a directory whose metrics.jsonl has a line that does not parse, and one that does not exist",
      C2.rc == 2 and damaged in C2.text and "do not parse" in C2.text and C3.rc == 2 and "not a directory" in C3.text,
      f"{C2.rc}: {C2.text[-200:]} | {C3.rc}: {C3.text[-200:]}")
    # D: a run made by the old schedule, resumed by this driver
    edits = [("card_stress_lib.py", "        return (self.seed_index << 40) | (n << 1) | 1\n", "        return self.base_seed + 7919 * n\n"),
             ("card_stress.py", "                if prior is not None and prior != (it.name, n):\n", "                if False:\n"),
             ("card_stress.py", '                                "seed_scheme": L.SEED_SCHEME, "tile": None}', '                                "tile": None}')]
    old_src = make_plant_copy(env, "oldseeds", edits)       # a copy of the code as it was: the old seeds, no guard, no marker
    names4 = "div32-rne,div32-rtz,div32-rdn,div32-rup"
    O = run_driver(env, "seedsOld", ["--quick", "--legs", "api-test", "--sweep-items", names4], src=old_src, cap=150)
    so = rnd(O)
    old_states = [x["sweep"]["seed"] | 1 for x in so]
    c("seeds D: the run made by the old schedule is what the study found: old seeds (base_seed + 7919 n), no seed_scheme, and two items "
      "that started the tool from one state", len(so) == 8 and all("seed_scheme" not in x["sweep"] for x in so)
      and len(set(old_states)) < len(old_states), f"{len(so)} slices, {len(set(old_states))} states")
    maxo = {}
    for x in so:
        maxo[x["sweep"]["item"]] = max(maxo.get(x["sweep"]["item"], -1), x["sweep"]["seed_n"])
    env.n += 1
    cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", O.out, "--resume", "--dry-run",
           "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--kill-after", "2", "--guard-poll", "1",
           "--quick", "--legs", "api-test", "--sweep-items", names4]
    for nm, pth in env.imgs.items():
        cmd += ["--image", f"{nm}={pth}"]
    e = dict(os.environ)
    e["CFT_STANDIN_STATE"] = O.state
    p = subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=ROOT, timeout=150)
    R2 = Run(O.out)
    sr = [x for x in rnd(R2) if "seed_scheme" in x["sweep"]]
    new_states = [x["sweep"]["seed"] | 1 for x in sr]
    nr = {}
    for x in sr:
        nr.setdefault(x["sweep"]["item"], []).append(x["sweep"]["seed_n"])
    c("seeds D: this driver resumed the old run (exit 0, no driver_error), continued every item's n from the old run's highest + 1 "
      "(not from 0), and the new slices say seed_scheme 2",
      p.returncode == 0 and not R2.events("driver_error") and len(sr) >= 8 and set(nr) == set(names4.split(","))
      and all(sorted(v) == list(range(maxo[k] + 1, maxo[k] + 1 + len(v))) for k, v in nr.items()), f"rc {p.returncode}: n {nr}, old max {maxo}: {p.stdout[-200:]}")
    c("seeds D: and the new seeds are safe beside the old: the new slices' states are all different from each other and from every old "
      "state, though the old ones collide among themselves",
      len(set(new_states)) == len(new_states) > 0 and not set(new_states) & set(old_states), f"{len(new_states)} new, {len(set(old_states))} old")
    return out


# ---- coverage by tree: a synthetic pair of runs with known truth ----

TREE_A = {"commit": "a" * 40, "dirty": False, "dirty_files": 0, "rtl": "1" * 40, "rtl_dirty": False, "host_src": "2" * 40,
          "host_src_dirty": False, "cc": "gcc (fixture) 11.4.0"}
TREE_B = {"commit": "b" * 40, "dirty": False, "dirty_files": 0, "rtl": "3" * 40, "rtl_dirty": False, "host_src": "2" * 40,
          "host_src_dirty": False, "cc": "gcc (fixture) 12.2.0"}          # another RTL tree, the same host/ tree, another compiler
TREE_OLD = {"commit": "c" * 40, "dirty": False, "dirty_files": 0}      # a run from before 2026-10-20: it recorded no tree
M20, M28 = 1 << 20, 1 << 28


def tree_fixture(path: str, parts: list) -> None:
    """A metrics.jsonl: for each part (tree, [slice, ...]) a run_start naming the tree, then the slices, all passing. A slice is
    (image, item, op, reach, lo, hi) for an exhaustive item or (image, item, op, reach, n, count) for a random one."""
    recs = []
    t = 1_800_000_000.0
    for k, (tree, slices) in enumerate(parts):
        t += 10
        recs.append({"type": "run_start", "v": 1, "ts": L.iso(t), "epoch": t, "run_id": f"fixture-{k}", "host": "fixture", "out": path,
                     "argv": [], "settings": {"until": None, "quick": False, "dry_run": True}, "tree": tree,
                     "images": {n: {"sha256": "0" * 64, "bytes": 1, "tiles": 1, "path": "x", "target": "t"} for n in ("quad", "single", "deep")},
                     "deadline": None, "resumed": k > 0})
        for (image, item, op, reach, a, b) in slices:
            t += 5
            sw = {"item": item, "tool": "clause5", "op": op, "mode": "rne", "reach": reach, "tile": None}
            if item.startswith("div32"):
                sw.update(count=b, seed=(a << 1) | 1, seed_n=a, seed_scheme=2)
                cases = b
            else:
                sw.update(lo=a, hi=b)
                cases = b - a
            recs.append({"type": "leg", "v": 1, "ts": L.iso(t), "epoch": t, "cycle": 1, "image": image, "image_sha256": None,
                         "leg": f"sweep-{item}", "kind": "sweep", "attempt": 1, "start": L.iso(t - 4), "end": L.iso(t),
                         "start_epoch": t - 4, "end_epoch": t, "duration_s": 4.0, "rc": 0, "status": "pass", "timed_out": False,
                         "killed": None, "counts": {"cases": cases, "value_mismatches": 0, "flag_mismatches": 0},
                         "rate": {"value": cases / 4.0, "unit": "cases/s"}, "sweep": sw, "disagreements": None, "log": None,
                         "log_kept": "none", "reason": None, "tile": None, "extra": None})
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")


def union_len(iv: list) -> int:
    """The length of a union of [lo, hi) intervals, counted here by plain sorting (not by the library's code)."""
    n, end = 0, -1
    for lo, hi in sorted(iv):
        if hi > max(lo, end):
            n += hi - max(lo, end)
            end = hi
    return n


def tree_record_checks(env: Env, src: str = HERE) -> list:
    """The driver records the tree it runs from (parcel DR2): rtl and host/ tree hashes, whether each is modified, and the compiler,
    read here by the test's own git commands. Skipped by name where git cannot read this tree at all (a worktree whose .git file
    names a Windows path, read from WSL: the driver then records nothing, honestly, and there is nothing to compare)."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    if git_out("rev-parse", "HEAD:rtl") is None:
        skip("trees: run_start records the tree", "git cannot read this tree on this host (a worktree whose .git file names a Windows path, "
             "read from WSL), so the driver records none and there is nothing to compare it with")
        return []
    R = run_driver(env, "treerec", ["--quick", "--legs", "api-test", "--no-sweep"], src=src, cap=150)
    tr = (R.recs[0] if R.recs else {}).get("tree") or {}
    dirty_rtl = git_out("status", "--porcelain", "--untracked-files=all", "--", "rtl")
    dirty_host = git_out("status", "--porcelain", "--untracked-files=all", "--", "host")
    want_cc = None
    try:
        p = subprocess.run([os.environ.get("CC", "cc"), "--version"], capture_output=True, text=True, timeout=30)
        want_cc = (p.stdout or p.stderr).strip().splitlines()[0].strip() if p.returncode == 0 and (p.stdout or p.stderr).strip() else None
    except (OSError, subprocess.TimeoutExpired):
        pass
    c("trees: run_start records the tree the driver runs from: git rev-parse HEAD:rtl and HEAD:host as this test reads them, whether "
      "each is modified, and the compiler's version line",
      tr.get("rtl") == git_out("rev-parse", "HEAD:rtl") and tr.get("host_src") == git_out("rev-parse", "HEAD:host")
      and tr.get("rtl_dirty") == bool(dirty_rtl) and tr.get("host_src_dirty") == bool(dirty_host) and tr.get("cc") == want_cc
      and bool(tr.get("rtl")), str(tr))
    return out


def scn_trees(env: Env, src: str = HERE) -> list:
    """Coverage kept apart by tree (parcel DR2). (1) The driver records the tree it runs from: rtl and host/ tree hashes, whether each is
    modified, and the compiler, read here by the test's own git commands. (2) The report counts a tile item's coverage per RTL tree
    with the images beneath, and a host item's per host/ tree and compiler, on a synthetic pair of runs whose truth is counted here:
    the other tree's slices are disjoint from the first tree's, so a report that summed trees would show it. (3) --also adds a
    second run directory to that section alone; a run that recorded no tree is kept apart by its commit."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    out += tree_record_checks(env, src)
    # (2)
    d1 = os.path.join(env.tmp, "trees-d1")
    d2 = os.path.join(env.tmp, "trees-d2")
    os.makedirs(d1, exist_ok=True)
    os.makedirs(d2, exist_ok=True)
    S = "sqrt32-rne"
    P1 = [(TREE_A, [("quad", S, "sqrt32", "tile", 0, M28), ("single", S, "sqrt32", "tile", M28, M28 + M20), ("deep", S, "sqrt32", "tile", 0, M20),
                    ("quad", "rint32-rne", "rint32", "tile", 0, M20),
                    ("quad", "div32-rne", "div32", "tile", 0, 1000), ("single", "div32-rne", "div32", "tile", 1, 500),
                    ("cpu", "nextup32", "nextup32", "host", 0, M20)]),
          (TREE_B, [("quad", S, "sqrt32", "tile", M28 + M20, M28 + 2 * M20), ("cpu", "nextup32", "nextup32", "host", M20, 2 * M20)])]
    P2 = [(TREE_A, [("quad", S, "sqrt32", "tile", M28 + 2 * M20, M28 + 3 * M20), ("cpu", "nextup32", "nextup32", "host", 2 * M20, 3 * M20)]),
          (TREE_OLD, [("quad", S, "sqrt32", "tile", 0, M20), ("quad", "nextup32", "nextup32", "host", 0, M20)])]
    tree_fixture(os.path.join(d1, "metrics.jsonl"), P1)
    tree_fixture(os.path.join(d2, "metrics.jsonl"), P2)
    rp = os.path.join(src, "card_stress_report.py")             # src is HERE, or a plant's copy of the code
    jp = os.path.join(env.tmp, "trees.json")

    def report(*extra):
        p = subprocess.run([sys.executable, "-B", "-I", rp, d1, "--no-write", "--json", jp] + list(extra), capture_output=True, text=True, timeout=120)
        try:
            js = json.load(open(jp, encoding="utf-8"))
        except (OSError, ValueError):
            js = {}
        return p, js

    def cls(js, kind):
        return [x for x in (js.get("sweep") or {}).get("trees", {}).get("classes", []) if x["kind"] == kind]

    def item(cl, name, which="exhaustive"):
        """The entry for an item in a class, or {} when there is no such class or item: a report that lost a class is a red
        check, not a crash."""
        return next((e for e in (cl or {}).get(which, []) if e["item"] == name), {})
    p1, j1 = report()
    tile, hostc = cls(j1, "tile"), cls(j1, "host")
    ta = next((x for x in tile if x["key"] == "1" * 40), {})
    tb = next((x for x in tile if x["key"] == "3" * 40), {})
    sa = item(ta, S) if ta else {}
    union_a = union_len([(0, M28), (M28, M28 + M20), (0, M20)])
    c("trees: a tile item's coverage is counted per RTL tree: two runs' trees are two classes, and nothing is summed across them",
      p1.returncode == 0 and len(tile) == 2 and ta and tb and item(tb, S).get("covered") == M20 and sa.get("covered") == union_a == M28 + M20,
      f"rc {p1.returncode}; {[(x['key'][:4], x['label']) for x in tile]}; A {sa.get('covered')} want {union_a}; B {item(tb, S).get('covered') if tb else None}")
    c("trees: and the images are reported separately beneath the tree: what quad, single and deep each covered ALONE (the quad's and "
      "the deep's overlap, so the tree's figure is their union and not their sum)",
      sa.get("by_image") == {"quad": M28, "single": M20, "deep": M20} and sa.get("covered") < sum(sa.get("by_image", {}).values())
      and ta.get("total", {}).get("by_image", {}).get("quad") == M28 + M20 and ta.get("images") == ["quad", "single", "deep"],
      str(sa.get("by_image")))
    dv = item(ta, "div32-rne", "random") if ta else {}
    c("trees: a random tile item has its slices, cases, highest seed_n and cases by image under the tree",
      dv.get("slices") == 2 and dv.get("cases") == 1500 and dv.get("max_seed_n") == 1 and dv.get("by_image") == {"quad": 1000, "single": 500}, str(dv))
    ha = next((x for x in hostc if x["key"].startswith("2" * 40) and "11.4.0" in x["key"]), {})
    hb = next((x for x in hostc if x["key"].startswith("2" * 40) and "12.2.0" in x["key"]), {})
    c("trees: a host item's coverage is counted by what it is about, the library's source (host/'s tree) AND the compiler: the same "
      "host/ tree under two compilers is two classes, on the cpu image",
      len(hostc) == 2 and item(ha, "nextup32").get("covered") == M20 and item(hb, "nextup32").get("covered") == M20
      and item(ha, "nextup32").get("by_image") == {"cpu": M20}, str([(x["key"][-12:], x["total"]) for x in hostc]))
    t1 = p1.stdout
    c("trees: the text says which key it uses (the RTL tree for tile items, the host/ tree and compiler for host items), names each "
      "class, and the header shows the tree's parts",
      "== SWEEP COVERAGE BY TREE ==" in t1 and "git rev-parse HEAD:rtl" in t1 and "host/" in t1 and "compiler" in t1
      and f"RTL tree {'1' * 12}" in t1 and f"RTL tree {'3' * 12}" in t1 and f"host/ tree {'2' * 12}, compiler gcc (fixture) 11.4.0" in t1
      and re.search(r"^tree\s+: commit a+ \(clean\), rtl 1{12}, host/ 2{12}, cc gcc \(fixture\) 11\.4\.0; commit b+", t1, re.M) is not None, t1[t1.find("== SWEEP COVERAGE BY TREE"):][:700])
    # (3)
    p2, j2 = report("--also", d2)
    tile2, host2 = cls(j2, "tile"), cls(j2, "host")
    ta2 = next((x for x in tile2 if x["key"] == "1" * 40), {})
    tb2 = next((x for x in tile2 if x["key"] == "3" * 40), {})
    to2 = [x for x in tile2 if x["key"].startswith("unrecorded:")]
    want_a2 = union_len([(0, M28 + M20), (M28 + 2 * M20, M28 + 3 * M20)])
    c("trees --also: a second run directory adds to the tree it ran on and to no other: tree A gains the second run's slice (a gap of "
      "tree B's range stays between them), tree B is as it was, and a run that recorded no tree is a class of its own, kept apart by its commit",
      p2.returncode == 0 and item(ta2, S).get("covered") == want_a2
      and item(tb2, S).get("covered") == M20 and len(to2) == 1 and "c" * 12 in to2[0]["label"] and item(to2[0], S).get("covered") == M20
      and len(tile2) == 3, f"rc {p2.returncode}; A {item(ta2, S).get('covered')} want {want_a2}; classes {[x['label'][:40] for x in tile2]}")
    ha2 = next((x for x in host2 if x["key"].startswith("2" * 40) and "11.4.0" in x["key"]), {})
    c("trees --also: a host item's second run on the same host/ tree and compiler adds to the same class (nextup32: two ranges, 2 x 2^20), "
      "and the old run's host slices (on the quad, before the pool) are their own class, by commit",
      item(ha2, "nextup32").get("covered") == 2 * M20 and len(host2) == 3 and any(x["key"].startswith("unrecorded:") for x in host2),
      str([(x["key"][-14:], item(x, "nextup32").get("covered")) for x in host2]))
    c("trees --also: the sections before it are of the first directory alone, as they were (the same legs line with and without)",
      re.search(r"^legs\s+: .*$", p1.stdout, re.M).group(0) == re.search(r"^legs\s+: .*$", p2.stdout, re.M).group(0))
    p3 = subprocess.run([sys.executable, "-B", "-I", rp, d1, "--no-write", "--also", os.path.join(env.tmp, "no-such-run")], capture_output=True,
                        text=True, timeout=60)
    c("trees --also: a directory with no metrics.jsonl is refused by name (exit 2)",
      p3.returncode == 2 and "no-such-run" in p3.stderr and "metrics.jsonl" in p3.stderr, f"rc {p3.returncode}: {p3.stderr[-200:]}")
    return out


# ---------------------------------------------------------------------------------------
# parcel DR3 (2026-10-21): the coverage wave's items, pass size and signed records, in the driver
# ---------------------------------------------------------------------------------------

M4, M5 = ("rne", "rtz", "rdn", "rup"), ("rne", "rtz", "rdn", "rup", "rmm")
# The documents' figures for the 35 index-based items (docs/CARDDAY.md; HC's and CL's VALIDATION entries), written out here and not
# read from the library: op -> (indices, k checks an index, attributes, reach, the (cases, skipped) of the whole space by attribute,
# None for k x indices and 0). The tool's own `hard-count` and whole-space runs (hw/card_stress_fixtures/count-*, cl-*) hold them.
DOC_INDEX = {
    "div32-hard": (21_235_788, 4, M4, "tile", {m: (64_346_592, 20_596_560) for m in M4}),
    "div64-hard": (289_685_696, 4, M4, "tile", {m: (812_489_184, 346_253_600) for m in M4}),
    "sqrt64-hard": (4_456_448, 1, M5, "tile", {m: (1_745_752, 2_710_696) for m in M5}),
    "conv64to32-class": (136_192, 1, M4, "host", None),
    "rint64-class": (35_840, 4, M5, "tile", None),
    "cvtto64-class": (40_768, 4, M5, "host", {"rne": (91_005, 72_067), "rtz": (91_484, 71_588), "rdn": (85_141, 77_931),
                                              "rup": (91_478, 71_594), "rmm": (90_986, 72_086)}),
    "cvtfrom64-class": (50_923, 1, M4, "host", None),
    "scaleb64-class": (72_648, 4, M4, "tile", None),
}
DOC_NAMES = [f"{op}-{m}" for op, v in DOC_INDEX.items() for m in v[2]]


def read_bytes(path: str) -> bytes:
    """A file's bytes, or b'' where it is not there: a check about a file a broken driver did not write must go red, not crash."""
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return b""


def raises_in(L2, fn) -> bool:
    """raises(), for the library a check imported itself (lib_from gives a module of its own, with its own VerdictError)."""
    try:
        fn()
    except L2.VerdictError:
        return True
    return False


def parse_ok_in(L2, fn):
    """parse_ok(), for the same."""
    try:
        return fn(), ""
    except L2.VerdictError as e:
        return None, str(e)


def fixture_index() -> dict:
    index = {}
    with open(os.path.join(FIX, "INDEX.txt"), "r", encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip() and not ln.startswith("#"):
                nm, rc, cmd = ln.rstrip("\n").split("\t", 2)
                index[nm] = (int(rc), cmd)
    return index


@contextlib.contextmanager
def driver_from(src: str, extra=()):
    """A Driver (never run) of the copy of the code in `src`, in a scratch directory: (module, driver, lib). A plant's copy has its own
    library and its own sweep_record.py, which the driver imports when --records is asked for, and python/ (cft_sign, cft_golden) is
    where the real tree has it."""
    pydir = os.path.join(ROOT, "python")
    plant = os.path.abspath(src) != os.path.abspath(HERE)
    sys.path.insert(0, src)
    sys.path.insert(1, pydir)
    saved = {k: sys.modules.pop(k, None) for k in ("card_stress_lib", "sweep_record")} if plant else {}
    tmp = tempfile.mkdtemp(prefix="cs-dr3-")
    try:
        mod = importlib.import_module("card_stress")
        d = mod.Driver(mod.parse_args(["--out", os.path.join(tmp, "o"), "--dry-run", "--root", ROOT] + list(extra)))
        d.items = mod.L.sweep_items()
        d.rate = {}
        yield mod, d, mod.L
    finally:
        sys.path.remove(src)
        sys.path.remove(pydir)
        sys.modules.pop("card_stress", None)
        if plant:
            sys.modules.pop("sweep_record", None)
            for k, v in saved.items():
                if v is not None:
                    sys.modules[k] = v
        rmtree_force(tmp)


@contextlib.contextmanager
def sr_from(src: str):
    """hw/sweep_record.py as the copy of the code in `src` has it (a plant's own), with its library: (module, lib)."""
    pydir = os.path.join(ROOT, "python")                    # a plant's copy sits outside the tree: its imports still need python/
    sys.path.insert(0, src)
    sys.path.insert(0, pydir)
    saved = {k: sys.modules.pop(k, None) for k in ("sweep_record", "card_stress_lib")} if os.path.abspath(src) != os.path.abspath(HERE) else {}
    try:
        mod = importlib.import_module("sweep_record")
        yield mod, mod.L
    finally:
        sys.path.remove(src)
        sys.path.remove(pydir)
        if saved:
            sys.modules.pop("sweep_record", None)
            for k, v in saved.items():
                if v is not None:
                    sys.modules[k] = v


def index_item_checks(src: str = HERE) -> list:
    """The 35 index-based items (parcels HC and CL) in the catalog: their spaces, k, reach, attributes, exactness and whole-space
    figures against the documents' and against the REAL tools' logs; each real log through parse_soak with the item's own rule, and
    damaged every way the rule must refuse; the stand-in printing the real tool's line; and the plans the driver makes for them."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    index = fixture_index()
    with lib_from(src) as L2:
        raises = lambda fn: raises_in(L2, fn)               # noqa: E731
        parse_ok = lambda fn: parse_ok_in(L2, fn)           # noqa: E731
        everything = L2.sweep_items()
        by = {it.name: it for it in everything}
        new = everything[90:]
        c("index items: the 35 follow the scripts' 90, in HC's then CL's order, one a (mode, attribute) and each attribute its "
          "operation's", [it.name for it in new] == DOC_NAMES and len(new) == 35, str([it.name for it in new][:5]))
        bad = []
        for op, (space, k, ms, reach, whole) in DOC_INDEX.items():
            for m in ms:
                it = by.get(f"{op}-{m}")
                if it is None:
                    bad.append(f"{op}-{m} missing")
                    continue
                w = whole[m] if whole else (k * space, 0)
                got = (it.op, it.mode, it.kind, it.space, it.per_encoding, it.reach, it.tool, it.verdict_mode, it.whole, it.exact)
                want = (op, m, "exhaustive", space, k, reach, "divsqrt" if op.endswith("-hard") else "clause5", m, w,
                        op in ("conv64to32-class", "rint64-class", "cvtfrom64-class", "scaleb64-class"))
                if got != want:
                    bad.append(f"{it.name}: {got} vs {want}")
        c("index items: each has the documents' space, k, reach, tool, verdict word and whole-space figures, and is exact where "
          "its cases are k x E (the four class modes that skip nothing) and not for the hard-case modes and cvtto64-class",
          not bad, "; ".join(bad[:2]))
        if any(f"{op}-{m}" not in by for op, spec in DOC_INDEX.items() for m in spec[2]):
            return out              # a catalog without one of the 35 is red at the two checks above; the rest look an item up by name
        it = by["rint64-class-rne"]
        c("index items: the job line is `<tool> <op> <lo> <hi> <attribute>` over the item's own indices",
          it.argv("B", lo=3, hi=9) == ["B", "rint64-class", "3", "9", "rne"] and by["sqrt64-hard-rmm"].argv("B", lo=0, hi=7) ==
          ["B", "sqrt64-hard", "0", "7", "rmm"])
        lim = {i.name for i in L2.sweep_items(("rne",), ("rne",)) if i.level in ("hard", "class")}
        c("index items: a probe that allows rne alone leaves scaleb64-class and cvtfrom64-class rne alone and the others their modes",
          {n for n in lim if n.startswith(("scaleb64-class", "cvtfrom64-class"))} == {"scaleb64-class-rne", "cvtfrom64-class-rne"}
          and len(lim) == 35 - 3 - 3, str(len(lim)))
        # the whole-space figures against the real tool's own counts
        for mode, (space, k, _ms, _r, whole) in ((m, DOC_INDEX[m]) for m in ("div32-hard", "div64-hard", "sqrt64-hard")):
            lines = fixture(f"count-{mode}.txt").splitlines()
            tot = next((ln.split() for ln in lines if ln.startswith("total ")), None)
            segs = [ln.split() for ln in lines[1:] if ln and not ln.startswith(("total ", "maxskip "))]
            c(f"index items: hard-count of {mode}'s whole space (the real tool's log) gives {space:,} indices, the cases and "
              f"skipped slots the catalog holds, and its segments add up",
              tot is not None and tuple(int(x) for x in tot[1:]) == (space,) + whole["rne"]
              and sum(int(s[1]) for s in segs) == space and sum(int(s[2]) for s in segs) == whole["rne"][0]
              and sum(int(s[3]) for s in segs) == whole["rne"][1] and by[f"{mode}-rne"].whole == whole["rne"], str(tot))
        # real logs, each through the item's own rule
        goods = (("hc-div32-hard.txt", "div32-hard-rne"), ("hc-div64-hard.txt", "div64-hard-rtz"),
                 ("hc-sqrt64-hard.txt", "sqrt64-hard-rmm"), ("cl-conv64to32-class.txt", "conv64to32-class-rne"),
                 ("cl-rint64-class.txt", "rint64-class-rmm"), ("cl-cvtto64-class.txt", "cvtto64-class-rup"),
                 ("cl-cvtfrom64-class.txt", "cvtfrom64-class-rtz"), ("cl-scaleb64-class.txt", "scaleb64-class-rdn"))
        standin = os.path.join(src, "card_stress_standin.py")           # src: the code under test, or a plant's copy of it
        for nm, iname in goods:
            it = by[iname]
            op, lo, hi, mode = fixture_job(index, nm)
            t = fixture(nm)
            m = SOAK_EXH_LINE.search(t)
            if m is None:
                c(f"index {nm}: the real verdict line carries the encodings and skipped clause", False)
                continue
            cases, enc, skp = int(m.group(3)), int(m.group(6)), int(m.group(7))
            exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)
            if cover is None:                    # an item with no cover rule is a red check here, not a crash further down
                c(f"index {nm}: {iname} has a cover rule: its verdict line says what a slice covered, and the slice is held to it", False)
                continue
            rc = index[nm][0]
            v, why = parse_ok(lambda: L2.parse_soak(t, rc, it.op, it.verdict_mode, None, exp, cover))
            c(f"index {nm}: made by {iname}'s command line; passes with the log's own cases, encodings and skipped, E the slice's "
              f"{hi - lo:,} indices and cases + skipped k x E (k = {it.per_encoding})",
              (op, mode) == (it.op, it.mode) and v is not None and v.ok and enc == hi - lo and cases + skp == it.per_encoding * (hi - lo)
              and v.counts == {"cases": cases, "value_mismatches": 0, "flag_mismatches": 0, "encodings": enc, "skipped": skp}, why)
            if lo == 0 and hi == it.space:
                c(f"index {nm}: a whole-space log: its cases and skipped are the catalog's whole-space figures for {iname}",
                  (cases, skp) == it.whole, f"{(cases, skp)} vs {it.whole}")
            if it.exact:
                c(f"index {nm}: the catalog's expected_cases is the real tool's count, and nothing was skipped",
                  exp == cases and skp == 0, f"{exp} vs {cases}, skipped {skp}")
            else:
                c(f"index {nm}: its cases are not a function of the slice (expected_cases is None): coverage is the indices "
                  f"alone plus k x E", exp is None and cover is not None)
            for what, tweak in (("longer by one index", dict(cover, encodings=hi - lo + 1)),
                                ("shorter by one index", dict(cover, encodings=hi - lo - 1)),
                                ("with one more check an index", dict(cover, per_encoding=it.per_encoding + 1)),
                                ("with one fewer check an index", dict(cover, per_encoding=it.per_encoding - 1))):
                c(f"index {nm}: a slice {what} than the log is refused",
                  raises(lambda tweak=tweak: L2.parse_soak(t, 0, it.op, it.verdict_mode, None, exp, tweak)))
            if it.exact:
                c(f"index {nm}: a count of cases one more than the real one is refused",
                  raises(lambda: L2.parse_soak(t, 0, it.op, it.verdict_mode, None, exp + 1, cover)))
            line = m.group(0)
            for what, bad in (("its encodings clause removed", line.replace(f", {enc} encodings, {skp} skipped", "")),
                              ("one index fewer printed", line.replace(f", {enc} encodings,", f", {enc - 1} encodings,")),
                              ("one case more printed", line.replace(f": {cases} cases,", f": {cases + 1} cases,")),
                              ("one skipped slot more printed", line.replace(f", {skp} skipped", f", {skp + 1} skipped"))):
                c(f"index {nm}: the log with {what} is refused",
                  raises(lambda bad=bad: L2.parse_soak(t.replace(line, bad), 0, it.op, it.verdict_mode, None, exp, cover)))
            c(f"index {nm}: no verdict line, a doubled one and another job's verdict are each refused",
              raises(lambda: L2.parse_soak(t.replace(line, ""), 0, it.op, it.verdict_mode, None, exp, cover))
              and raises(lambda: L2.parse_soak(t + line + "\n", 0, it.op, it.verdict_mode, None, exp, cover))
              and raises(lambda: L2.parse_soak(t, 0, "nosuchop", it.verdict_mode, None, exp, cover)))
            dev = t.replace("soaking the software backend", "soaking the DEVICE backend: /box/img.xclbin")
            pv, why = parse_ok(lambda: L2.parse_soak(dev, 0, it.op, it.verdict_mode, "/box/img.xclbin", exp, cover))
            c(f"index {nm}: the DEVICE line is read and held to the image, the software line for a card job is refused, and a CPU "
              f"job's log that names a DEVICE is refused",
              pv is not None and pv.ok and raises(lambda: L2.parse_soak(t, 0, it.op, it.verdict_mode, "/box/img.xclbin", exp, cover))
              and raises(lambda: L2.parse_soak(dev, 0, it.op, it.verdict_mode, None, exp, cover, cpu=True)), why)
            argv = [sys.executable, standin, "soak", "--", "host/" + ("divsqrt-soak" if it.tool == "divsqrt" else "clause5-soak"),
                    op, str(lo), str(hi), mode]
            p = subprocess.run(argv, capture_output=True, text=True, timeout=60)
            sm = SOAK_EXH_LINE.search(p.stdout)
            c(f"index {nm}: the dry-run stand-in prints the real tool's line for this slice "
              f"({'whole' if lo == 0 and hi == it.space and it.exact or iname == 'cvtto64-class-rup' else 'its indices, and cases + skipped'})",
              sm is not None and sm.group(1, 2, 4, 5, 6) == m.group(1, 2, 4, 5, 6)
              and (sm.group(0) == m.group(0) if (it.exact or iname == "cvtto64-class-rup") else int(sm.group(3)) + int(sm.group(7)) == cases + skp),
              (sm.group(0) if sm else p.stdout[-200:]) + " | " + m.group(0))
        for nm, iname in (("hc-div32-hard-sab.txt", "div32-hard-rne"), ("cl-rint64-class-sab.txt", "rint64-class-rne")):
            it = by[iname]
            op, lo, hi, mode = fixture_job(index, nm)
            t = fixture(nm)
            exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)
            v, why = parse_ok(lambda: L2.parse_soak(t, index[nm][0], it.op, it.verdict_mode, None, exp, cover))
            c(f"index {nm}: the mode's own negative control, a real failing log, is a failure with its counts and operands, "
              f"and a failing log with exit status 0 is refused",
              v is not None and (not v.ok) and v.counts["value_mismatches"] > 0 and v.counts["encodings"] == hi - lo
              and len(v.extra["disagreements"]) >= 3 and all(re.search(r"a=0x[0-9a-f]+", x) for x in v.extra["disagreements"])
              and raises(lambda: L2.parse_soak(t, 0, it.op, it.verdict_mode, None, exp, cover)), why)
        # the stand-in's tables are the library's (the stand-in of `src`, loaded from its file: a cached import of the real one would hide a plant)
        import importlib.util
        st_spec = importlib.util.spec_from_file_location("card_stress_standin_under_test", standin)
        st_mod = importlib.util.module_from_spec(st_spec)
        st_spec.loader.exec_module(st_mod)
        diff = []
        for op, (space, k, ms, _r, whole) in DOC_INDEX.items():
            if st_mod.IDX[op][:2] != (space, k):
                diff.append(op)
            for m in ms:
                ws = whole[m][1] if whole else 0
                if (st_mod.IDX[op][2] if st_mod.IDX[op][2] is not None else st_mod.CVTTO64_SKIPPED[m]) != ws:
                    diff.append(f"{op}-{m}")
        cuts = [0, 1, 777, 65536, 1 << 20, 3_000_001, 4_000_000, 21_235_787, 21_235_788]
        sums_ok = all(sum(st_mod.idx_skipped(op, m, a, b) for a, b in zip(cs, cs[1:])) == (whole[m][1] if whole else 0)
                      for op, (space, _k, ms, _r, whole) in DOC_INDEX.items() for m in ms
                      for cs in [[x for x in cuts if x < space] + [space]])
        c("index items: the stand-in's tables (indices, k, whole-space skips) are the documents' and the library's, and its skips "
          "spread over any partition of a space add up to the whole space's exactly", not diff and sums_ok, str(diff[:3]))
    return out


def index_plan_checks(src: str = HERE) -> list:
    """The jobs the driver plans for the index-based items, in-process: the space is the item's own (a short last slice, a whole-space
    first slice for a small space, none after it), the card's wave takes tile items and the pool host ones, and a record says what the
    slice was held to."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    try:
        with driver_from(src) as (mod, d, L2):
            q = mod.Image("quad", "/box/quad.xclbin", 4, "u50-rev8-quad", None)
            j = d.plan_wave(q, 3600, 1, ["rint64-class-rne"])[0]
            b = d.soak_binary(j["item"])
            c("index plan: rint64-class-rne's first slice is the WHOLE space (35,840 indices: the probe, 2^20, is cut to it): "
              "`clause5-soak rint64-class 0 35840 rne`, cover 4 checks an index, 143,360 cases expected, reach tile, tile pinned only "
              "in a wave of several",
              j["argv"] == [b, "rint64-class", "0", "35840", "rne"] and j["cover"] == {"encodings": 35840, "per_encoding": 4}
              and j["expected"] == 143360 and j["sweep"]["reach"] == "tile" and (j["lo"], j["hi"]) == (0, 35840), str(j["argv"]))
            d.intervals["rint64-class-rne"] = [(0, 35840)]
            c("index plan: once the whole space is covered the item is no longer planned (no gap)",
              d.plan_wave(q, 3600, 1, ["rint64-class-rne"]) == [])
            j = d.plan_wave(q, 3600, 1, ["div64-hard-rtz"])[0]
            c("index plan: div64-hard-rtz's first slice is the probe 2^20 from 0, cover 4 checks an index, NO fixed case count (a "
              "skipped index skips its four slots), reach tile",
              (j["lo"], j["hi"]) == (0, 1 << 20) and j["cover"] == {"encodings": 1 << 20, "per_encoding": 4} and j["expected"] is None
              and j["sweep"]["reach"] == "tile" and "expected_cases" not in j["sweep"], str((j["lo"], j["hi"], j["cover"])))
            sp = 289_685_696
            d.intervals["div64-hard-rtz"] = [(0, sp - 100)]
            j = d.plan_wave(q, 3600, 1, ["div64-hard-rtz"])[0]
            c("index plan: the last slice is short and ends exactly at the space's end, 289,685,696, not at 2^32",
              (j["lo"], j["hi"]) == (sp - 100, sp), str((j["lo"], j["hi"])))
            d.intervals["div64-hard-rtz"] = [(0, 1 << 20)]
            d.rate = {"div64-hard@quad": 1e9}
            j = d.plan_wave(q, 3600, 1, ["div64-hard-rtz"])[0]
            c("index plan: with a rate measured the next slice is a whole number of 2^20 atoms capped at the card's 2^28",
              j["lo"] == 1 << 20 and j["hi"] - j["lo"] == 1 << 28 and (j["hi"] - j["lo"]) % (1 << 20) == 0, str((j["lo"], j["hi"])))
            d.intervals["div64-hard-rtz"] = [(0, 1 << 20), ((1 << 20) + (1 << 28), sp - (1 << 20))]
            j = d.plan_wave(q, 3600, 1, ["div64-hard-rtz"])[0]
            c("index plan: a gap in the middle is served before the tail, and bounded by the next covered range",
              (j["lo"], j["hi"]) == (1 << 20, (1 << 20) + (1 << 28)), str((j["lo"], j["hi"])))
            j = d.plan_wave(d.cpu, 3600, 1, ["cvtto64-class-rne"], L2.HOST)[0]
            c("index plan: a host class item goes to the pool's plan (image cpu), reach host, with a cover but no fixed count of "
              "cases (cvtto64-class skips pairs)",
              j["sweep"]["reach"] == "host" and j["cover"] == {"encodings": 40768, "per_encoding": 4} and j["expected"] is None
              and j["tile"] is None, str(j["sweep"]))
            c("index plan: the card's sweep never plans a host class item and the pool never a tile one",
              d.plan_wave(q, 3600, 1, ["cvtto64-class-rne"]) == [] and d.plan_wave(d.cpu, 3600, 1, ["rint64-class-rne"], L2.HOST) == [])
    except Exception as e:                      # a driver that cannot be driven this way is a red check, not a crash
        c("index plan: the driver could be driven in-process", False, repr(e))
    return out


INDEX_TILE = ["div32-hard-rne", "sqrt64-hard-rmm", "rint64-class-rne", "scaleb64-class-rne"]
INDEX_HOST = ["cvtto64-class-rne", "conv64to32-class-rtz", "cvtfrom64-class-rup"]


def scn_index_items(env: Env, src: str = HERE) -> list:
    """The index-based items served by the driver against the stand-in, to the end of their own spaces: four tile items on the quad's
    four tiles (a hard-case item that needs several slices, one whose space is smaller than the probe, two class items) and three host
    items on the pool. Every slice held to its indices and to k x E, the space's end exact (a short last slice), the whole-space
    check run once per item, the status file and the report counting each item over its own space."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    names = INDEX_TILE + INDEX_HOST
    space = {f"{op}-{m}": v[0] for op, v in DOC_INDEX.items() for m in v[2]}
    kk = {f"{op}-{m}": v[1] for op, v in DOC_INDEX.items() for m in v[2]}
    r = start_driver(env, "indexitems", ["--until", until(300), "--sweep-items", ",".join(names)] + SWEEP_ALL_BASE, src=src, to_file=True)

    def complete():
        iv = L.sweep_coverage(r.recs)[0]
        return all(iv.get(n) and L.first_gap(iv[n], space[n]) is None for n in names)

    done = wait_for(complete, 200, 0.5)
    stop_run(r)
    r.finish(90)
    legs = r.legs(kind="sweep")
    c("index items: the seven items were each served to the end of their own space, then it stopped on STOP",
      done and r.rc == 0, f"done {done}, rc {r.rc}")
    c("index items: every slice passed", bool(legs) and all(x["status"] == "pass" for x in legs), str(sorted({x["status"] for x in legs})))
    for n in names:
        mine = sorted((x for x in legs if x["sweep"]["item"] == n), key=lambda x: x["sweep"]["lo"])
        enc = sum(dg(x, "counts", "encodings") or 0 for x in mine)
        c(f"index items {n}: the slices' indices are contiguous from 0 to exactly {space[n]:,} and add up to it, none run twice "
          f"(each slice's own count read from its verdict line)",
          bool(mine) and enc == space[n] and mine[0]["sweep"]["lo"] == 0 and mine[-1]["sweep"]["hi"] == space[n]
          and all(a["sweep"]["hi"] == b["sweep"]["lo"] for a, b in zip(mine, mine[1:])), f"{enc} in {len(mine)} slices")
        c(f"index items {n}: each slice's verdict covered its slice and made {kk[n]} checks an index, held to what the record says",
          bool(mine) and all(dg(x, "counts", "encodings") == x["sweep"]["hi"] - x["sweep"]["lo"] == dg(x, "sweep", "expected_encodings")
                             and (dg(x, "counts", "cases") or 0) + (dg(x, "counts", "skipped") or 0) == kk[n] * (dg(x, "counts", "encodings") or 0)
                             for x in mine))
        if n.startswith(("rint64-class", "scaleb64-class", "conv64to32-class", "cvtfrom64-class")):
            c(f"index items {n}: its cases are exactly {kk[n]} an index, expected_cases recorded, nothing skipped",
              bool(mine) and all(dg(x, "sweep", "expected_cases") == kk[n] * (x["sweep"]["hi"] - x["sweep"]["lo"]) == dg(x, "counts", "cases")
                                 and dg(x, "counts", "skipped") == 0 for x in mine))
        else:
            c(f"index items {n}: no fixed count of cases is expected of it (a skipped index skips its slots) and some were skipped",
              bool(mine) and all("expected_cases" not in x["sweep"] for x in mine) and sum(dg(x, "counts", "skipped") or 0 for x in mine) > 0)
    hard = sorted((x for x in legs if x["sweep"]["item"] == "div32-hard-rne"), key=lambda x: x["sweep"]["lo"])
    c("index items: div32-hard-rne took the probe [0, 2^20) and then a last slice that is SHORT (the space is no multiple of 2^20) and "
      "ends at 21,235,788; each class item's one slice is the whole space",
      len(hard) == 2 and (hard[0]["sweep"]["lo"], hard[0]["sweep"]["hi"]) == (0, 1 << 20) and hard[1]["sweep"]["hi"] == 21_235_788
      and (hard[1]["sweep"]["hi"] - hard[1]["sweep"]["lo"]) % (1 << 20) != 0
      and all(len([x for x in legs if x["sweep"]["item"] == n]) == 1 for n in ("rint64-class-rne", "scaleb64-class-rne", "cvtto64-class-rne")),
      str([(x["sweep"]["lo"], x["sweep"]["hi"]) for x in hard]))
    c("index items: the four tile items ran on the card (the quad, reach tile) and the three host items on the pool (image cpu, reach host)",
      all({(x["image"], x["sweep"]["reach"]) for x in legs if x["sweep"]["item"] == n} == {("quad", "tile")} for n in INDEX_TILE)
      and all({(x["image"], x["sweep"]["reach"]) for x in legs if x["sweep"]["item"] == n} == {("cpu", "host")} for n in INDEX_HOST))
    ev = r.events("whole_space_ok")
    c("index items: the whole-space check ran once for each of the seven items and found every one's slices adding up to the whole "
      "space's cases and skipped slots, and none disagreed",
      sorted(e["item"] for e in ev) == sorted(names) and not r.events("whole_space_mismatch"), str([e["item"] for e in ev]))
    st = open(os.path.join(r.out, "status.txt")).read()
    cov = sum(space[n] for n in names)
    ex_items = [it for it in L.sweep_items() if it.kind == "exhaustive"]
    c("index items: status.txt counts the seven items' indices over their own spaces in its sweep line",
      f"exhaustive {cov:,} of {sum(it.space for it in ex_items):,} encodings" in st, st[st.find("sweep "):][:200])
    rp = os.path.join(src, "card_stress_report.py")
    p = subprocess.run([sys.executable, "-B", "-I", rp, r.out, "--no-write"], capture_output=True, text=True, timeout=120)
    t = p.stdout
    tt, th = sum(space[n] for n in INDEX_TILE), sum(space[n] for n in INDEX_HOST)
    c("index items: the report counts each item over its own space - the item says [N indices], 100.000% of it - totals the "
      "coverage by reach from those spaces, and says what a class-level and a hard-case pass are",
      p.returncode == 0
      and re.search(r"^  rint64-class-rne \[35,840 indices\]\s+1\s+143360\s+35840\s+100\.000%", t, re.M)
      and re.search(r"^  div32-hard-rne \[21,235,788 indices\]\s+2\s+\d+\s+21235788\s+100\.000%", t, re.M)
      and re.search(r"^  reach tile: 4 exhaustive item\(s\) seen; covered %d of %d encodings \(100\.000%%\); fully covered 4 of 4$"
                    % (tt, tt), t, re.M)
      and re.search(r"^  reach host: 3 exhaustive item\(s\) seen; covered %d of %d encodings \(100\.000%%\); fully covered 3 of 3$"
                    % (th, th), t, re.M)
      and "claim at the class level (L2), PLAUSIBLE and not proved" in t and "deterministic space of constructed operands" in t,
      t[t.find("exhaustive items"):][:900])
    return out + scn_index_refusals(env, src)


def scn_index_refusals(env: Env, src: str = HERE) -> list:
    """A slice the tool ran one index or one case short is parse_error, by the rule written for it, not covered, and served again - the
    hard-case items and the class items alike; and a tool whose skips are wrong by one slot passes every slice's cover rule (cases +
    skipped is still k x E) and is caught only by the SUM over the covered item, which must say whole_space_mismatch."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    sc = [{"leg": "soak", "op": "div32-hard", "nth": [1], "do": "short"},
          {"leg": "soak", "op": "div32-hard", "nth": [2], "do": "shortcase"},
          {"leg": "soak", "op": "div32-hard", "nth": [3], "do": "badenc"},
          {"leg": "soak", "op": "cvtto64-class", "nth": [1], "do": "short"},
          {"leg": "soak", "op": "rint64-class", "nth": [1], "do": "shortcase"},
          {"leg": "soak", "op": "sqrt64-hard", "from": 1, "do": "skipoff"}]
    bn = ["div32-hard-rne", "cvtto64-class-rne", "rint64-class-rne", "sqrt64-hard-rmm"]
    space = {"div32-hard-rne": 21_235_788, "cvtto64-class-rne": 40_768, "rint64-class-rne": 35_840, "sqrt64-hard-rmm": 4_456_448}
    r = start_driver(env, "indexshort", ["--until", until(180), "--sweep-items", ",".join(bn)] + SWEEP_ALL_BASE, sc, src=src, to_file=True)

    def covered_all():
        iv = L.sweep_coverage(r.recs)[0]
        return all(iv.get(n) and L.first_gap(iv[n], space[n]) is None for n in bn)

    got = wait_for(covered_all, 120, 0.4)
    stop_run(r)
    r.finish(60)
    for n, want in (("div32-hard-rne", ["encodings where the slice has", "checks where", "encodings where the slice has"]),
                    ("cvtto64-class-rne", ["encodings where the slice has"]), ("rint64-class-rne", ["cases where the slice has"])):
        mine = sorted((x for x in r.legs(kind="sweep") if x["sweep"]["item"] == n), key=lambda x: x["start_epoch"])
        k = len(want)
        c(f"index short {n}: the first {k} slice(s) came back short and were refused as parse_error, by the rule written for each "
          f"({', '.join(want)}), with no counts recorded",
          got and len(mine) > k and all(x["status"] == "parse_error" and x["counts"] is None and w in (x["reason"] or "")
                                         for x, w in zip(mine[:k], want)), str([(x["status"], x["reason"]) for x in mine[:k + 1]]))
        c(f"index short {n}: the same first slice was served again each time, and then passed; the refused ones are not covered",
          got and len(mine) > k and len({(x["sweep"]["lo"], x["sweep"]["hi"]) for x in mine[:k + 1]}) == 1 and mine[k]["status"] == "pass"
          and (L.sweep_coverage(r.recs)[0].get(n) or [(None, None)])[0][0] == 0
          and L.sweep_coverage(r.recs)[1].get(n) == sum(1 for x in mine if x["status"] == "pass"),
          str([(x["sweep"]["lo"], x["sweep"]["hi"], x["status"]) for x in mine[:k + 1]]))
    bad = r.events("whole_space_mismatch")
    ok = r.events("whole_space_ok")
    c("index short: sqrt64-hard-rmm, whose every slice is one skipped slot off (cases + skipped still k x E: every slice passed its "
      "cover rule), is caught by the whole-space check: ONE whole_space_mismatch event naming it and the figures, and the others' ok",
      got and len(bad) == 1 and bad[0]["item"] == "sqrt64-hard-rmm" and "NOT the whole space's" in bad[0]["detail"]
      and bad[0]["cases"] < bad[0]["want_cases"] and bad[0]["skipped"] > bad[0]["want_skipped"]
      and sorted(e["item"] for e in ok) == sorted(n for n in bn if n != "sqrt64-hard-rmm")
      and all(x["status"] == "pass" for x in r.legs(kind="sweep") if x["sweep"]["item"] == "sqrt64-hard-rmm"),
      str([e["detail"][:200] for e in bad]))
    return out


def cases_in(text: str) -> int:
    """The cases a soak log's verdict line says (the first number of its one verdict line)."""
    m = re.search(r"^\S+ \S+: (\d+) cases,", text, re.M)
    return int(m.group(1)) if m else -1


def synth_run(path: str, legs: list, tree: "dict | None" = None) -> None:
    """A metrics.jsonl for the report: a run_start, then each leg (image, sweep block, cases) as a passing sweep leg."""
    recs = []
    t = 1_800_000_000.0
    recs.append({"type": "run_start", "v": 1, "ts": L.iso(t), "epoch": t, "run_id": "fixture-0", "host": "fixture", "out": path, "argv": [],
                 "settings": {"until": None, "quick": False, "dry_run": True}, "tree": tree or {"commit": "a" * 40},
                 "images": {n: {"sha256": "0" * 64, "bytes": 1, "tiles": 1, "path": "x", "target": "t"} for n in ("quad", "single", "deep")},
                 "deadline": None, "resumed": False})
    for image, sw, cases in legs:
        t += 5
        recs.append({"type": "leg", "v": 1, "ts": L.iso(t), "epoch": t, "cycle": 1, "image": image, "image_sha256": None,
                     "leg": "sweep-" + sw["item"], "kind": "sweep", "attempt": 1, "start": L.iso(t - 4), "end": L.iso(t),
                     "start_epoch": t - 4, "end_epoch": t, "duration_s": 4.0, "rc": 0, "status": "pass", "timed_out": False,
                     "killed": None, "counts": {"cases": cases, "value_mismatches": 0, "flag_mismatches": 0},
                     "rate": {"value": cases / 4.0, "unit": "cases/s"}, "sweep": sw, "disagreements": None, "log": None,
                     "log_kept": "none", "reason": None, "tile": None, "extra": None})
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "metrics.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")


def chunk_unit_checks(src: str = HERE) -> list:
    """The pass size (parcel CK's chunked tools) in the driver, in-process: the tool's own stderr line read from REAL logs and held
    to the request, random scaleB's cases at a BATCH, and the rule for what is a repeat of what when the pass size differs."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    with lib_from(src) as L2:
        raises = lambda fn: raises_in(L2, fn)               # noqa: E731
        parse_ok = lambda fn: parse_ok_in(L2, fn)           # noqa: E731
        by = {it.name: it for it in L2.sweep_items()}
        tc = fixture("chunk-scaleb32-c16384.txt")
        td = fixture("chunk-scaleb32-default.txt")

        def parse(text, chunk, exp=None, op="scaleb32", mode="rne", cover=None, rc=0):
            return L2.parse_soak(text, rc, op, mode, None, exp, cover, chunk=chunk)
        v, why = parse_ok(lambda: parse(tc, 16384, 278528))
        c("chunk: the chunked tool's REAL log ('soaking with BATCH 16384 and CFT_CHUNK 16384 (the defaults are 4096)') asked as pass size "
          "16384 passes, and the verdict says its batch and chunk",
          v is not None and v.ok and v.extra.get("batch") == 16384 and v.extra.get("chunk") == 16384 and v.counts["cases"] == 278528, why)
        c("chunk: ... asked at 8192, at 4096 or as the default tool it is refused, by name (the numbers disagree with the request; "
          "a default job's tool does not print them)",
          all(raises(lambda ch=ch: parse(tc, ch)) for ch in (8192, 4096, None)))
        c("chunk: the line wrong in either number is refused: BATCH 16384 with CFT_CHUNK 4096, and the other way",
          raises(lambda: parse(tc.replace("CFT_CHUNK 16384", "CFT_CHUNK 4096"), 16384))
          and raises(lambda: parse(tc.replace("BATCH 16384", "BATCH 4096"), 16384)))
        c("chunk: the line twice, or the chunked log without its line, is refused for a job asked at 16384",
          raises(lambda: parse(tc.replace("soaking the software backend\n", "soaking the software backend\n" + tc.splitlines()[1] + "\n"), 16384))
          and raises(lambda: parse(td, 16384)))
        v, why = parse_ok(lambda: parse(td, None, 139264))
        c("chunk: the default tool's REAL log passes as a default job and its verdict carries no batch or chunk (its record is as it was)",
          v is not None and v.ok and "batch" not in v.extra and "chunk" not in v.extra, why)
        v, why = parse_ok(lambda: parse(td, 4096, 139264))
        c("chunk: a tool built at 4096 prints no pass-size line, so a job asked at 4096 passes on the default log and says 4096 and 4096; "
          "and a line in that log is refused",
          v is not None and v.extra.get("batch") == 4096 and v.extra.get("chunk") == 4096
          and raises(lambda: parse(tc, 4096)), why)
        for nm, iname, cl in (("chunk-rint64-class-c16384.txt", "rint64-class-rne", 16384), ("chunk-sqrt64-hard-c16384.txt", "sqrt64-hard-rne", 16384)):
            it = by[iname]
            op, lo, hi, mode = fixture_job(fixture_index(), nm)
            t = fixture(nm)
            v, why = parse_ok(lambda: L2.parse_soak(t, 0, it.op, it.verdict_mode, None, it.expected_cases(lo, hi), it.cover_spec(lo, hi), chunk=cl))
            c(f"chunk {nm}: a class-level or hard-case slice of the chunked tool passes its own rule, at batch {cl}",
              v is not None and v.ok and v.extra.get("batch") == cl, why)
        # random scaleB's cases at a BATCH: the real tools' lines
        s32, s64 = by["scaleb32-rne"], by["scaleb64-rne"]
        c("chunk: random scaleB's cases are its count rounded up by whole batches: for 100,000 the REAL tool printed 139,264 at 4096, "
          "278,528 at 16384 (scaleb32) and 442,368 at 16384 (scaleb64), and Item.random_cases gives each",
          s32.random_cases(100000, 4096) == cases_in(td) == 139264 and s32.random_cases(100000, 16384) == cases_in(tc) == 278528
          and s64.random_cases(100000, 16384) == cases_in(fixture("chunk-scaleb64-c16384.txt")) == 442368,
          f"{s32.random_cases(100000, 4096)} {s32.random_cases(100000, 16384)} {s64.random_cases(100000, 16384)}")
        c("chunk: ... a count that is a whole number of batches is its own (17 x 4096 x 4 at 4096), a count below one batch's cases is "
          "rounded up to the batch, and count 0, batch 0 and an exhaustive item have no figure (the other random ops' are held below)",
          s32.random_cases(17 * 4096 * 4, 4096) == 17 * 4096 * 4 and s32.random_cases(5, 16384) == 5 * 17
          and s32.random_cases(0, 4096) is None and s32.random_cases(10, 0) is None
          and by["rint64-class-rne"].random_cases(10, 4096) is None)
        # the stand-in prints what the chunked tool prints
        standin = os.path.join(src, "card_stress_standin.py")
        pr = subprocess.run([sys.executable, standin, "soak", "--", "host/clause5-soak-c16384", "scaleb32", "100000", "5", "rne"],
                            capture_output=True, text=True, timeout=60)
        pr2 = subprocess.run([sys.executable, standin, "soak", "--", "host/clause5-soak-c16384", "scaleb64", "100000", "5", "rne"],
                             capture_output=True, text=True, timeout=60)
        c("chunk: the stand-in, told the chunked tool's name, prints the real tool's pass-size line and its cases (278,528 and 442,368)",
          "soaking with BATCH 16384 and CFT_CHUNK 16384 (the defaults are 4096)" in pr.stderr and cases_in(pr.stdout) == 278528
          and cases_in(pr2.stdout) == 442368, pr.stderr[-200:] + pr.stdout[-120:])
        # the stream rule: what is a repeat of what
        try:
            with driver_from(src, ["--sweep-chunk", "16384"]) as (mod, d, L3):
                cf = next(i for i in d.items if i.name == "cvtfrom64-rne")
                cv = next(i for i in d.items if i.name == "conv64to32-rne")
                st_cf, st_cv = cf.seed_for(0) | 1, cv.seed_for(0) | 1

                def planned(it, states):
                    d.seed_n, d.seed_states = {}, states
                    try:
                        d.plan_wave(d.cpu, 3600, 1, [it.name], L3.HOST)
                        return None
                    except RuntimeError as e:
                        return str(e)
                c("chunk streams: a cvtfrom slice at 16384 from a state another item's DEFAULT-batch slice used is NOT refused - its draws "
                  "go to other source types, so it is another stream",
                  planned(cf, {(st_cf, 4096): ("another-item", 3)}) is None)
                why = planned(cf, {(st_cf, 16384): ("another-item", 3)})
                c("chunk streams: ... a cvtfrom slice from a state a slice at the SAME batch used is refused, naming the batch and both",
                  why is not None and "batch 16384" in why and "another-item" in why and "slice 3" in why, str(why))
                why = planned(cv, {st_cv: ("another-item", 3)})
                c("chunk streams: every other item is keyed by its state alone: a chunked conv64to32 slice from a state a default slice "
                  "used IS refused (its operand sequence is the same at any batch), and the item's own slice again is not",
                  why is not None and "another-item" in why and planned(cv, {st_cv: (cv.name, 0)}) is None, str(why))
        except Exception as e:
            c("chunk streams: the driver could be driven in-process", False, repr(e))
        # records a chunked run left, and what a later run takes from them
        tmp = tempfile.mkdtemp(prefix="cs-chunk-")
        try:
            def run_dir(name, batch):
                recs = []
                for n in range(5 if batch is None else 10):
                    for iname in ("cvtfrom64-rne", "conv64to32-rne"):
                        it = by[iname]
                        sw = {"item": iname, "op": it.op, "tool": "clause5", "count": 1 << 20, "seed": it.seed_for(n), "seed_n": n}
                        if batch:
                            sw.update(batch=batch, chunk=batch)
                        recs.append({"type": "leg", "kind": "sweep", "status": "pass", "image": "cpu", "sweep": sw,
                                     "counts": {"cases": 1 << 20}})
                d = os.path.join(tmp, name)
                os.makedirs(d)
                with open(os.path.join(d, "metrics.jsonl"), "w") as fh:
                    for r in recs:
                        fh.write(json.dumps(r) + "\n")
                return d
            A, B = run_dir("A", None), run_dir("B", 16384)
            fl = lambda dirs, b: L2.earlier_runs(dirs, b)[0]
            c("chunk streams: --earlier-runs: a default earlier run (n to 4) floors BOTH items for a default run, and for a chunked run "
              "only conv64to32 (cvtfrom's chunked draws are other draws); a chunked earlier run (n to 9) floors both for a chunked "
              "run and only conv64to32 for a default one; and with no batch given every slice counts, as before the chunked tools",
              fl([A], 4096) == {"cvtfrom64-rne": 5, "conv64to32-rne": 5} and fl([A], 16384) == {"conv64to32-rne": 5}
              and fl([B], 16384) == {"cvtfrom64-rne": 10, "conv64to32-rne": 10} and fl([B], 4096) == {"conv64to32-rne": 10}
              and fl([A], None) == {"cvtfrom64-rne": 5, "conv64to32-rne": 5} and fl([B], None) == {"cvtfrom64-rne": 10, "conv64to32-rne": 10},
              f"{fl([A], 4096)} {fl([A], 16384)} {fl([B], 16384)} {fl([B], 4096)}")
            states = L2.earlier_runs([B], 16384)[1]
            c("chunk streams: the streams an earlier run started are keyed (state, batch) for a cvtfrom item and by state for the rest",
              (by["cvtfrom64-rne"].seed_for(3) | 1, 16384) in states and (by["conv64to32-rne"].seed_for(3) | 1) in states
              and (by["cvtfrom64-rne"].seed_for(3) | 1) not in states)
        finally:
            rmtree_force(tmp)
    return out


def chunk_report_checks(env: Env, src: str = HERE) -> list:
    """The report with chunked slices: a random item's coverage is a row of its own per batch (a cvtfrom slice's operands, and every
    slice's flag comparison, depend on it), and the sweep section says the pass size of an item that ran at another than the default;
    a run with none is reported as before."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    rp = os.path.join(src, "card_stress_report.py")
    if not os.path.exists(rp):
        skip("chunk report", "hw/card_stress_report.py is not there")
        return out
    cl = {"item": "rint64-class-rne", "tool": "clause5", "op": "rint64-class", "mode": "rne", "reach": "tile", "lo": 0, "hi": 35840,
          "tile": None, "batch": 16384, "chunk": 16384}
    r0 = {"item": "cvtfrom64-rne", "tool": "clause5", "op": "cvtfrom64", "mode": "rne", "reach": "host", "count": 1 << 20, "seed": 3,
          "seed_n": 1, "seed_scheme": 2, "tile": None}
    r1 = dict(r0, seed=5, seed_n=2, batch=16384, chunk=16384)
    d1, d2 = os.path.join(env.tmp, "rep-chunk"), os.path.join(env.tmp, "rep-nochunk")
    tree = {"commit": "b" * 40, "rtl": "c" * 40, "rtl_dirty": False, "host_src": "d" * 40, "host_src_dirty": False, "cc": "gcc 11"}
    synth_run(d1, [("quad", cl, 143360), ("cpu", r0, 1 << 20), ("cpu", r1, 1 << 20)], tree)
    synth_run(d2, [("quad", {k: v for k, v in cl.items() if k not in ("batch", "chunk")}, 143360), ("cpu", r0, 1 << 20)], tree)
    p1 = subprocess.run([sys.executable, "-B", "-I", rp, d1, "--no-write"], capture_output=True, text=True, timeout=120)
    p2 = subprocess.run([sys.executable, "-B", "-I", rp, d2, "--no-write"], capture_output=True, text=True, timeout=120)
    t1, t2 = p1.stdout, p2.stdout
    c("chunk report: a run with chunked slices says the pass size of each item that ran at another than 4096, and how many slices at each",
      p1.returncode == 0 and "pass size, items with a slice that ran at another than the default 4096" in t1
      and re.search(r"^  rint64-class-rne\s+1 at 16384$", t1, re.M) and re.search(r"^  cvtfrom64-rne\s+1 at 4096, 1 at 16384$", t1, re.M),
      t1[t1.find("slices:"):][:500])
    tr1 = t1[t1.find("== SWEEP COVERAGE BY TREE =="):]
    c("chunk report: coverage by tree keeps a random item's chunked and default streams in rows of their own, never summed",
      re.search(r"^\s+cvtfrom64-rne\s+1\s", tr1, re.M) and re.search(r"^\s+cvtfrom64-rne @batch 16384\s+1\s", tr1, re.M),
      tr1[tr1.find("random items (cases by image"):][:500])
    c("chunk report: a run with no chunked slice has no pass-size lines and one row for the item, as it always had",
      p2.returncode == 0 and "pass size" not in t2 and "@batch" not in t2 and re.search(r"^\s+cvtfrom64-rne\s+1\s", t2[t2.find("== SWEEP COVERAGE BY TREE =="):], re.M) is not None,
      t2[:200])
    return out


def scn_chunk(env: Env, src: str = HERE) -> list:
    """--sweep-chunk against the stand-in, a dry run: the sweep's slices - the card's and the pool's - run the -c<N> tools and the
    battery's legs the default ones; every record carries the batch and chunk the tool said, held to the request; a tool that
    leaves its line out, says another number, or (a default job) says one at all, is refused by name; random scaleB is held to the
    cases its BATCH gives. And, without the flag, nothing changes."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    names = ["scaleb64-rne", "rint64-class-rne", "div32-hard-rne", "sqrt64-hard-rup", "cvtfrom64-rne"]
    sc = [{"leg": "soak", "op": "rint64-class", "nth": [1], "do": "nochunk"}, {"leg": "soak", "op": "div32-hard", "nth": [1], "do": "wrongchunk"}]
    R = run_driver(env, "chunk", ["--quick", "--legs", "api-test", "--sweep-chunk", "16384", "--sweep-items", ",".join(names)], sc, src=src,
                   cap=150)
    sw = R.legs(kind="sweep")
    good = [x for x in sw if x["status"] == "pass"]
    bad = [x for x in sw if x["status"] != "pass"]
    c("chunk run: every slice that passed carries the batch and chunk its tool said, 16384 and 16384, on the card's images and on the pool",
      bool(good) and all(dg(x, "sweep", "batch") == 16384 and dg(x, "sweep", "chunk") == 16384 for x in good)
      and {x["image"] for x in good} >= {"quad", "cpu"}, str(sorted({x["image"] for x in good})))
    c("chunk run: the two slices whose tool left out its line or said another number were refused as parse_error, by name, with no batch "
      "recorded, and the items went on (served again, passing)",
      len(bad) == 2 and all(x["status"] == "parse_error" and "asked to run at pass size 16384" in (x["reason"] or "") and "batch" not in x["sweep"]
                            for x in bad)
      and {x["sweep"]["item"] for x in bad} == {"rint64-class-rne", "div32-hard-rne"}
      and all(any(g["sweep"]["item"] == b["sweep"]["item"] for g in good) for b in bad), str([(x["status"], x["reason"]) for x in bad]))
    c("chunk run: the tools the sweep ran are the -c16384 ones (the stand-in prints the command it was given): every sweep log, the card's "
      "and the pool's, names clause5-soak-c16384 or divsqrt-soak-c16384, and the battery's api-test the default host/api-test",
      bool(sw) and all(re.search(r"would run: .*(clause5|divsqrt)-soak-c16384 ", log_text(R, x)) for x in sw if x["log"])
      and all("api-test" in log_text(R, x) and "-c16384" not in log_text(R, x) for x in R.legs("api-test")), "")
    rs = R.recs[0]
    c("chunk run: run_start records the pass size, and so does settings.json",
      dg(rs, "settings", "sweep_chunk") == 16384 and json.load(open(os.path.join(R.out, "settings.json"))).get("sweep_chunk") == 16384)

    def bf(count, b, ln):
        total, left = 0, count
        while left > 0:
            n = min(left, b)
            total += n * ln
            left = left - n * ln if left > n * ln else 0
        return total
    rnd = [x for x in good if x["sweep"]["item"] == "scaleb64-rne"]
    c("chunk run: a random scaleB slice is held to the cases its BATCH gives (the count rounded up by whole batches of 27 exponents, "
      "computed here): expected_cases is recorded, is not the count, and is what the tool printed",
      bool(rnd) and all(x["sweep"].get("expected_cases") == bf(x["sweep"]["count"], 16384, 27) == dg(x, "counts", "cases")
                        and x["sweep"]["expected_cases"] != x["sweep"]["count"] for x in rnd), str([x["sweep"] for x in rnd][:1]))
    # the same items without the flag: nothing changes
    sc2 = [{"leg": "soak", "op": "rint64-class", "nth": [1], "do": "defchunk"}]
    D = run_driver(env, "nochunk", ["--quick", "--legs", "api-test", "--sweep-items", ",".join(names)], sc2, src=src, cap=150)
    dsw = D.legs(kind="sweep")
    dbad = [x for x in dsw if x["status"] != "pass"]
    c("no chunk: without the flag no sweep record has a batch or chunk, run_start and settings.json do not name a pass size, and the tools "
      "are the default ones",
      bool(dsw) and all("batch" not in x["sweep"] and "chunk" not in x["sweep"] for x in dsw) and "sweep_chunk" not in D.recs[0]["settings"]
      and "sweep_chunk" not in json.load(open(os.path.join(D.out, "settings.json")))
      and all("-c16384" not in log_text(D, x) and "-c4096" not in log_text(D, x) for x in dsw if x["log"]), "")
    c("no chunk: a default job whose tool says it ran at a pass size is refused by name (that binary is not the default build)",
      len(dbad) == 1 and dbad[0]["status"] == "parse_error" and "default tool says it ran at BATCH 16384" in (dbad[0]["reason"] or ""),
      str([(x["status"], x["reason"]) for x in dbad]))
    # the flag's own refusals, by name, before anything starts
    refused = []
    for bad_n in ("5000", "0", "70000", "-4096", "4097", "8191"):
        p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", os.path.join(env.tmp, "x-" + bad_n),
                            "--dry-run", "--quick", "--sweep-chunk", bad_n], capture_output=True, text=True, timeout=60)
        refused.append(p.returncode == 2 and "--sweep-chunk" in p.stderr and "multiple of 4096 up to 65536" in p.stderr)
    c("chunk args: a pass size that is not a positive multiple of 4096 up to 65536 is refused by name (exit 2), the Makefile's own rule",
      all(refused), str(refused))
    return out


# The digest of the campaign records of the scripts' 90 items, by name and id, in catalog order - MEASURED at 827c3cf, before this parcel
# touched hw/sweep_record.py (a clean clone, `campaign_digest` below run there): the campaign of an item whose space is 2^32 must stay
# what it was, byte for byte, so that every campaign id a run has already written stays valid.
OLD_CAMPAIGN_DIGEST = "b8555f2f9edc1cf9ac4c097eb57e2553f4b7cbf3933831744ed653a5d415432d"
CONV32TO64_CAMPAIGN_ID = "c2aaacbea9016dc8da1472d1a71f15e161d49bdecdb2db6cadc4177a4fb3edc1"      # docs/SWEEP-RECORDS.md's own figure
# The same digest over all 125 items (the 90 and DR3's 35) - MEASURED at 77c5dbca, DR3's merge, before version 2 of the record (scratch campaign_ids.py,
# run in a `git archive` of that commit and at the parcel's tree: equal): a host item's campaign is the one record whoever computed the slice.
CAMPAIGN_DIGEST_125 = "2e8d96089a143918556275f5321c28f3fd9e78cae8b6044fe4dd88fbe52536b2"


def campaign_digest(SR, items) -> str:
    h = hashlib.sha256()
    for it in items:
        h.update(f"{it.name} {SR.record_id(SR.campaign_body(it))}\n".encode())
    return h.hexdigest()


def campaign_space_checks(src: str = HERE) -> list:
    """A campaign record says its item's own space (hw/sweep_record.py, changed at the lead's word on 2026-10-21): the 90 old items' campaign
    records and ids are byte for byte what they were at 827c3cf, the 35 new ones say their own spaces, and counts_problem now catches an
    interval past a new item's real space."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    with sr_from(src) as (SR, LS):
        items = LS.sweep_items()
        dg_now = campaign_digest(SR, items[:90])
        c("campaign space: the campaign records of the scripts' 90 items hash to what they did at 827c3cf (one digest over every name and "
          "id), and conv32to64-all's id is the one docs/SWEEP-RECORDS.md prints",
          dg_now == OLD_CAMPAIGN_DIGEST and SR.record_id(SR.campaign_body(next(i for i in items if i.name == "conv32to64-all"))) ==
          CONV32TO64_CAMPAIGN_ID, dg_now)
        c("campaign space: the campaign ids of all 125 items, the 90 and the 35, are what they were at 77c5dbca, before version 2 (one digest over every "
          "name and id): no campaign id moved when the host pool's slices became records, and a campaign is version 1 still",
          campaign_digest(SR, items) == CAMPAIGN_DIGEST_125 and len(items) == 125 and all(SR.campaign_body(i)["v"] == 1 for i in items),
          campaign_digest(SR, items))
        c("campaign space: every old exhaustive item's campaign says 2^32 and every random one's has no space",
          all((SR.campaign_body(i).get("space") == (1 << 32)) if i.kind == "exhaustive" else ("space" not in SR.campaign_body(i)) for i in items[:90]))
        bad = []
        for op, (space, k, ms, _r, whole) in DOC_INDEX.items():
            for m in ms:
                it = next(i for i in items if i.name == f"{op}-{m}")
                camp = SR.campaign_body(it)
                camp["id"] = SR.record_id(camp)
                try:
                    SR.check_shape(camp, "test")
                except SR.Refusal as e:
                    bad.append(f"{it.name}: {e}")
                if (camp.get("space"), camp.get("per_encoding"), camp.get("exact")) != (space, k, op in ("conv64to32-class", "rint64-class", "cvtfrom64-class", "scaleb64-class")):
                    bad.append(f"{it.name}: {camp}")
        c("campaign space: each of the 35 new items' campaign says its own space (the documents'), its checks an index and whether its cases are "
          "exact, and is a campaign the verifier's form accepts", not bad, "; ".join(bad[:2]))
        d32 = next(i for i in items if i.name == "div32-hard-rne")
        camp = SR.campaign_body(d32)
        past = {"kind": "slice", "lo": 21_235_000, "hi": 21_235_789, "cases": 4 * 789, "skipped": 0}
        ends = {"kind": "slice", "lo": 21_235_000, "hi": 21_235_788, "cases": 4 * 788, "skipped": 0}
        r64 = next(i for i in items if i.name == "rint64-class-rne")
        cr = SR.campaign_body(r64)
        old = next(i for i in items if i.name == "sqrt32-rne")
        co = SR.campaign_body(old)
        why = SR.counts_problem(camp, past)
        c("campaign space: counts_problem refuses an interval one past a new item's real space, by name and figure (21,235,789 past 21,235,788; "
          "35,841 past 35,840), and accepts one that ends exactly at it",
          why is not None and "past the campaign's space of 21235788" in why and SR.counts_problem(camp, ends) is None
          and "past the campaign's space of 35840" in (SR.counts_problem(cr, {"kind": "slice", "lo": 0, "hi": 35841, "cases": 4 * 35841,
                                                                               "skipped": 0}) or "")
          and SR.counts_problem(cr, {"kind": "slice", "lo": 0, "hi": 35840, "cases": 4 * 35840, "skipped": 0}) is None, str(why))
        c("campaign space: an old item's space is still 2^32: an interval to 2^32 is accepted and one past it is refused",
          SR.counts_problem(co, {"kind": "slice", "lo": 0, "hi": 1 << 32, "cases": 1 << 32}) is None
          and "past the campaign's space of 4294967296" in (SR.counts_problem(co, {"kind": "slice", "lo": 0, "hi": (1 << 32) + 1,
                                                                                    "cases": (1 << 32) + 1}) or ""))
    return out


def make_key(tmp: str, name: str):
    """A throwaway Ed25519 key made now by python/cft_sign.py keygen in `tmp`: (path, public key hex, secret seed hex). Never a real key, never in a
    tree (the caller holds `tmp` to be outside every working tree)."""
    path = os.path.join(tmp, name)
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(ROOT, "python", "cft_sign.py"), "keygen", "--out", path],
                       capture_output=True, text=True, timeout=60)
    pub = re.findall(r"[0-9a-f]{64}", p.stdout)
    seed = re.search(r"^seed ([0-9a-f]{64})$", open(path).read(), re.M) if os.path.exists(path) else None
    return (path, pub[-1], seed.group(1)) if pub and seed else (None, None, None)


def outside_trees(path: str) -> bool:
    """Whether `path` is outside every git working tree (a key made there could be used by the driver): the test's own temp directory is,
    unless the machine's temp directory is inside a repository, in which case the key tests are skipped by name."""
    p = os.path.abspath(path)
    return not any(os.path.exists(os.path.join(d, ".git")) for d in [p] + list(_parents(p)))


def _parents(p: str):
    while True:
        q = os.path.dirname(p)
        if q == p:
            return
        yield q
        p = q


def parse_refusal(mod, argv: list):
    """The text a refused command line printed, or None when it was accepted."""
    import io
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf):
            mod.parse_args(argv)
        return None
    except SystemExit:
        return buf.getvalue()


def records_args_checks(env: Env, src: str = HERE) -> list:
    """--records, --sign-key and --device-key at the command line, in-process: each refusal by name before anything starts, a key inside a git
    working tree refused (key-in-tree) whether or not it exists, the secret never read into a setting; and without the flags nothing is
    written or recorded that was not."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    kd = tempfile.mkdtemp(prefix="cs-key-")
    scratch = os.path.join(env.tmp, "keyrepo")
    try:
        if not outside_trees(kd):
            skip("records args", f"the temp directory {kd} is inside a git working tree: a key made here would be refused (key-in-tree)")
            return out
        key, pub, seed = make_key(kd, "a.key")
        c("records args: a throwaway key is made at run time by cft_sign.py keygen, outside every git working tree", key is not None, str(key))
        if key is None:
            return out
        with driver_from(src) as (mod, d, L2):
            base = ["--out", os.path.join(kd, "o"), "--quick", "--root", ROOT]
            r = parse_refusal(mod, base + ["--dry-run", "--records", "--sign-key", key])
            c("records args: --records with --dry-run is refused by name - the exporter refuses a run whose legs came from stand-ins - and "
              "nothing starts", r is not None and "refused with --dry-run" in r and "sweep_record" in r and "stand-ins" in r, str(r))
            r = parse_refusal(mod, base + ["--records"])
            c("records args: --records alone is refused: version 1 puts the device in every record, so it needs --sign-key or --device-key",
              r is not None and "needs a device" in r and "--sign-key" in r and "--device-key" in r, str(r))
            r = parse_refusal(mod, base + ["--sign-key", key])
            c("records args: --sign-key without --records is refused", r is not None and "give --records too" in r, str(r))
            r = parse_refusal(mod, base + ["--records", "--sign-key", key, "--device-key", pub])
            c("records args: --sign-key and --device-key together are refused (the key that signs names the device)",
              r is not None and "alternatives" in r, str(r))
            r = parse_refusal(mod, base + ["--records", "--device-key", "ab" * 31])
            c("records args: a --device-key that is not a public key is refused by name", r is not None and "64 lowercase hex" in r, str(r))
            r = parse_refusal(mod, base + ["--records", "--sign-key", os.path.join(ROOT, "hw", "never-made.key")])
            c("records args: a key path inside this repository is refused by name (key-in-tree) before any file is read, though no file is there",
              r is not None and "key-in-tree" in r, str(r))
            repo = make_scratch_repo(scratch)
            kin, _p, _s = make_key(scratch, "in.key") if repo else (None, None, None)
            r = parse_refusal(mod, base + ["--records", "--sign-key", kin]) if kin else None
            c("records args: a real key file inside ANOTHER git working tree is refused by name (key-in-tree) too",
              (repo is None and skip("records args", "git cannot make a scratch repository here") is None) or
              (kin is not None and r is not None and "key-in-tree" in r), str(r))
            if POSIX:
                loose = os.path.join(kd, "loose.key")
                shutil.copy(key, loose)
                os.chmod(loose, 0o644)
                r = parse_refusal(mod, base + ["--records", "--sign-key", loose])
                c("records args (POSIX): a key file others may read is refused by name (key-file)", r is not None and "key-file" in r, str(r))
            else:
                skip("records args (POSIX): a key file others may read", "Windows' permissions are ACLs, which cft_sign.py does not check")
            r = parse_refusal(mod, base + ["--records", "--sign-key", os.path.join(kd, "missing.key")])
            c("records args: a key file that is not there is refused by name (key-file), not a crash", r is not None and "key-file" in r, str(r))
            import io
            with contextlib.redirect_stderr(io.StringIO()):
                a = mod.parse_args(base + ["--records", "--sign-key", key])
                b = mod.parse_args(base + ["--records", "--device-key", pub])
            c("records args: a good key and --records, or --device-key and --records, are accepted; the key's PATH is a setting and its "
              "SECRET is in no setting (the namespace settings.json is written from)",
              a.records and a.sign_key == key and b.records and b.device_key == pub and a.device_key is None
              and seed not in json.dumps(vars(a), default=str) and seed not in json.dumps(vars(b), default=str), "")
    finally:
        rmtree_force(kd)
        rmtree_force(scratch)
    # without the flags: no file, no setting, no status line - the run is as it was
    R = run_driver(env, "norec", ["--quick", "--legs", "api-test", "--sweep-items", "rint64-class-rne"], src=src, cap=100)
    # a run that never started (no status, no settings, no records: seen once in WSL, on 2026-10-21, and not again in the rerun) is a red check
    # that says what the driver printed, not an IndexError that ends the group
    st = open(os.path.join(R.out, "status.txt")).read() if os.path.exists(os.path.join(R.out, "status.txt")) else None
    sj = os.path.join(R.out, "settings.json")
    c("records args: without --records no records file is written, run_start names no records, settings.json names no records, key or pass "
      "size, and status.txt has no records line",
      bool(R.recs) and st is not None and os.path.exists(sj)
      and not os.path.exists(os.path.join(R.out, "sweep-records.jsonl")) and "records" not in R.recs[0]["settings"]
      and not (set(json.load(open(sj))) & {"records", "sign_key", "device_key", "sweep_chunk"})
      and "records    " not in st and R.rc == 0, f"rc {R.rc}: {R.text[-300:]}")
    return out


# What a real run's run_start.tree says of host/ and the compiler (hw/card_stress.py tree_facts), fixed here so that the host slices' records do
# not depend on whether git and a compiler are on the machine running the test.
HOST_TREE = {"host_src": "ab" * 20, "host_src_dirty": False, "cc": "cc (a test compiler) 1.0"}


def records_sink_checks(env: Env, src: str = HERE) -> list:
    """The driver's record sink on the records of a real dry run (the stand-in's slices of index-based items, host and card): REFUSED as
    they stand - the exporter refuses a dry run - and, with one flag of run_start set to say the run was real, written, held to the
    verifier and to the driver's own coverage, the host-pool slices (version 2) with the card's (version 1). This is how --records is
    exercised end to end on every platform without weakening that refusal: the same stream gives records only when the one field that says
    'a dry run' is changed, in a scratch directory, by the test; nothing in the driver or the exporter offers such a switch. A leg the
    exporter refuses is named and the run goes on, a host slice of a run that recorded no host/ tree among them; a resumed run continues
    its file and counts it by what computed each record."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    kd = tempfile.mkdtemp(prefix="cs-key-")
    try:
        if not outside_trees(kd):
            skip("records sink", f"the temp directory {kd} is inside a git working tree")
            return out
        key, pub, seed = make_key(kd, "s.key")
        key2, pub2, _s2 = make_key(kd, "t.key")
        if key is None or key2 is None:
            c("records sink: throwaway keys were made", False)
            return out
        R = run_driver(env, "recsrc", ["--quick", "--legs", "api-test", "--sweep-items",
                                       "rint64-class-rne,div32-hard-rne,sqrt64-hard-rmm,scaleb64-class-rne,cvtto64-class-rne,conv64to32-class-rtz"],
                       src=src, cap=150)
        recs = R.recs
        card = [r for r in recs if r.get("type") == "leg" and r.get("kind") == "sweep" and r["status"] == "pass" and r["image"] != "cpu"]
        host = [r for r in recs if r.get("type") == "leg" and r.get("kind") == "sweep" and r["status"] == "pass" and r["image"] == "cpu"]
        c("records sink: the source run is a dry run with card slices on the quad, the single and the deep and host slices on the pool",
          dg(recs[0], "settings", "dry_run") is True and len(card) >= 8 and len(host) == 2 and {r["image"] for r in card} == {"quad", "single", "deep"},
          f"{len(card)} card, {len(host)} host")
        card_cases, host_cases = (sum(r["counts"]["cases"] for r in x) for x in (card, host))
        want_cases = card_cases + host_cases                  # the driver's own coverage of every clean slice it recorded, card and host

        def feed_all(mod, sink, stream, dry_flag, via=None, host_tree=HOST_TREE):
            for r in stream:
                r = json.loads(json.dumps(r))
                if r.get("type") == "run_start":
                    if dry_flag is not None:
                        r["settings"]["dry_run"] = dry_flag
                    if host_tree:
                        r["tree"] = dict(r["tree"], **host_tree)
                (via.rec if via is not None else sink.feed)(r)

        with driver_from(src) as (mod, d, L2):
            def new_sink(path, k=None, dev=None):
                ev = []
                return mod.RecordSink(path, k, dev, emit=lambda name, detail, **kw: ev.append((name, detail))), ev
            # 1. the stream as it stands: refused, nothing written
            p1 = os.path.join(kd, "dry.jsonl")
            s1, ev1 = new_sink(p1, key)
            try:
                feed_all(mod, s1, recs, None)
                crash1 = None
            except Exception as e:                 # a refusal that escapes the sink would end a long run: a red check, not a crash
                crash1 = repr(e)
            c("records sink: the dry run's records fed as they stand are REFUSED by the exporter: one records_disabled event naming the dry run, "
              "every finished slice, card and host-pool, counted as not exported, and no file",
              crash1 is None and not os.path.exists(p1) and [n for n, _ in ev1].count("records_disabled") == 1 and "dry run" in ev1[0][1]
              and s1.refused.get("disabled") == len(card) + len(host) and s1.written == 0, str(crash1 or ev1[:2]))
            SR = s1.SR
            ex = SR.Exporter(public=bytes.fromhex(pub))
            try:
                ex.run_start(dict(recs[0]))
                raised = None
            except SR.Refusal as e:
                raised = (e.name, e.why)
            c("records sink: and the exporter itself still refuses that run_start, by name (metrics: a dry run)",
              raised is not None and raised[0] == "metrics" and "dry run" in raised[1], str(raised))
            # 2. the same stream with the one field changed: written, through the driver's own rec(), signed
            os.makedirs(d.out, exist_ok=True)
            p2 = os.path.join(kd, "signed.jsonl")
            s2, ev2 = new_sink(p2, key)
            d.sink = s2
            feed_all(mod, s2, recs, False, via=d)
            ring = os.path.join(kd, "ring.keyring")
            with open(ring, "w", newline="\n") as fh:
                fh.write(f"key {pub} Throwaway%20Holder\n")
            parsed = []
            try:
                parsed = SR.parse_file(read_bytes(p2))
                rep = SR.verify_records(parsed, SR.read_keyring(ring), require_signed=True)
                vr = (rep["clean"], rep["cases"], len(rep["findings"]), rep["slices"], rep["campaigns"], rep["unsigned"])
            except SR.Refusal as e:
                vr = ("refused", str(e))
            all_items = {r["sweep"]["item"] for r in card + host}
            c("records sink: through Driver.rec the same stream, with only settings.dry_run said False, is written: the file verifies signed by "
              "the throwaway key against its keyring, every finished slice - the card's AND the host pool's - is one record, no finding, and the "
              "cases total is the driver's own coverage of all of them",
              vr == (len(card) + len(host), want_cases, 0, len(card) + len(host), len(all_items), 0), str(vr))
            kinds = {k: (v["records"], v["clean"], v["cases"]) for k, v in rep["kinds"].items()} if vr[0] != "refused" else None
            want_kinds = {"card": (len(card), len(card), card_cases), "host": (len(host), len(host), host_cases)}
            says = f"by subject: card {len(card)} record(s), {len(card)} clean ({card_cases} cases); host {len(host)} record(s), {len(host)} clean ({host_cases} cases)"
            c("records sink: the totals by subject kind - what verify reports, what the sink counted (the figures its records_summary event says) "
              "and the raw legs' own summed apart - are equal: card and host, records, clean and cases",
              kinds == want_kinds and {k: tuple(v) for k, v in s2.kinds.items()} == want_kinds and s2.written == len(card) + len(host)
              and says in s2.summary(), f"{kinds} {s2.kinds} {s2.summary()[-260:]}")
            vc = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "sweep_record.py"), "verify", p2, "--keyring", ring], capture_output=True, text=True, timeout=120)
            m1 = re.search(r"(\d+) slices and 0 streams; (\d+) clean \((\d+) cases\), 0 FINDINGS", vc.stdout)
            m2 = re.search(r"by subject: card (\d+) clean \((\d+) cases\); host (\d+) clean \((\d+) cases\)\n", vc.stdout)
            c("records sink: the case total `sweep_record.py verify` PRINTS (the command, not the library) is the driver's coverage of all the clean "
              "slices it recorded, card and host, and its line by subject says each kind's: the three figures agree",
              vc.returncode == 0 and m1 is not None and m2 is not None and int(m1.group(1)) == int(m1.group(2)) == len(card) + len(host)
              and int(m1.group(3)) == want_cases and tuple(int(x) for x in m2.groups()) == (len(card), card_cases, len(host), host_cases),
              (vc.stdout + vc.stderr)[-300:])
            v2 = [r for _n, r in parsed if r["kind"] != "campaign" and r["v"] == 2]
            c("records sink: the host-pool slices are in the file as version-2 records whose subject is run_start's host/ tree and compiler, nothing of "
              "a card image, the card slices are version 1, no records_host_slices event is said (it is retired) and not one leg was refused",
              len(v2) == len(host) and all(r["subject"] == {"src": HOST_TREE["host_src"], "dirty": False, "cc": HOST_TREE["cc"]} for r in v2)
              and all(r["v"] == 1 and "image" in r["subject"] for _n, r in parsed if r["kind"] != "campaign" and r["v"] != 2)
              and "records_host_slices" not in [n for n, _ in ev2] and not s2.refused and "record_refused" not in [n for n, _ in ev2],
              str([(n, x[:60]) for n, x in ev2]))
            camps = {r["operation"] + "-" + r.get("attribute", ""): r for _n, r in parsed if r["kind"] == "campaign"}
            c("records sink: the campaign records say each item's own space (div32-hard 21,235,788, rint64-class 35,840, and the host items' own: "
              "cvtto64-class 40,768) and, for a host item, reach host and the oracle kind; Driver.rec still wrote metrics.jsonl first, every record of it",
              camps.get("div32-hard-rne", {}).get("space") == 21_235_788 and camps.get("rint64-class-rne", {}).get("space") == 35_840
              and camps.get("cvtto64-class-rne", {}).get("space") == 40_768 and camps["cvtto64-class-rne"]["reach"] == "host"
              and camps["cvtto64-class-rne"]["oracle"] == "host-fpu+glibc" and len(L.read_records(d.metrics)[0]) == len(recs), str(sorted(camps)))
            def slurp(pth):
                return read_bytes(pth).decode("utf-8", "replace")
            secret_in = any(seed in slurp(pth) for pth in (p2, d.metrics))
            c("records sink: the key's secret is in neither the records nor metrics.jsonl", not secret_in and seed not in s2.summary())
            # 3. unsigned, for a later `sign`: the file verifies only as unsigned, and sign makes it verify signed
            p3 = os.path.join(kd, "unsigned.jsonl")
            s3, _ev3 = new_sink(p3, None, pub)
            feed_all(mod, s3, recs, False)
            try:
                rep3 = SR.verify_records(SR.parse_file(read_bytes(p3)), None, require_signed=False)
                un = (rep3["clean"], rep3["unsigned"])
                try:
                    SR.verify_records(SR.parse_file(read_bytes(p3)), None, require_signed=True)
                    sig_needed = False
                except SR.Refusal as e:
                    sig_needed = e.name == "signature"
            except SR.Refusal as e:
                un, sig_needed = ("refused", str(e)), False
            c("records sink: with --device-key the records are written unsigned (verify without --allow-unsigned refuses them: signature) and "
              "name the key's device (host-pool records included)", un == (len(card) + len(host), len(card) + len(host)) and sig_needed
              and s3.ex.device == SR.device_of(bytes.fromhex(pub)), str(un))
            # 4. a leg the exporter refuses is named and the run goes on
            p4 = os.path.join(kd, "refused.jsonl")
            s4, ev4 = new_sink(p4, key)
            stream = json.loads(json.dumps(recs))
            victim = next(r for r in stream if r.get("type") == "leg" and r.get("kind") == "sweep" and r["status"] == "pass"
                          and r["image"] != "cpu" and r["sweep"]["item"] == "rint64-class-rne")
            victim["counts"]["cases"] += 1                     # a count the item's own rule (4 an index) would not have passed
            try:
                feed_all(mod, s4, stream, False)
                crashed = None
            except Exception as e:                              # a refusal that escapes the sink would end a long run
                crashed = repr(e)
            rep4 = SR.verify_records(SR.parse_file(read_bytes(p4)), None, require_signed=True) if os.path.exists(p4) else {"clean": -1}
            named = [x for n, x in ev4 if n == "record_refused"]
            c("records sink: a leg whose counts the exporter refuses is a record_refused event naming the refusal and the leg, the sink does not "
              "crash, and every other slice is still written",
              crashed is None and len(named) == 1 and named[0].startswith("metrics:") and "rint64-class-rne" in named[0] and "counts" in named[0]
              and s4.refused == {"metrics": 1} and rep4["clean"] == len(card) + len(host) - 1, f"{crashed} {named[:1]} {rep4['clean']}")
            # 4b. a host-pool slice of a run that recorded no host/ tree is refused by name, never written with a tree it does not have; the card's are
            p4b = os.path.join(kd, "notree.jsonl")
            s4b, ev4b = new_sink(p4b, key)
            try:
                feed_all(mod, s4b, recs, False, host_tree={"host_src": None})
                crashed_b = None
            except Exception as e:
                crashed_b = repr(e)
            named_b = [x for n, x in ev4b if n == "record_refused"]
            # a sink that wrote nothing (a refusal that escaped it, a plant) is a red check, not a crash on a file that is not there
            rep4b = (SR.verify_records(SR.parse_file(read_bytes(p4b)), None, require_signed=True) if os.path.exists(p4b)
                     else {"clean": -1, "kinds": {"card": {"records": -1, "cases": -1}, "host": {"records": -1, "cases": -1}}})
            c("records sink: the host-pool slices of a run that recorded no host/ tree are each a record_refused event saying so (a refusal named "
              "metrics), the sink does not crash, and the card's slices are written: the file's host total is 0 and the card's is the driver's",
              crashed_b is None and len(named_b) == len(host) and all(x.startswith("metrics:") and "no host/ tree" in x for x in named_b)
              and s4b.refused == {"metrics": len(host)} and rep4b["kinds"]["host"]["records"] == 0 and rep4b["kinds"]["card"]["cases"] == card_cases
              and rep4b["clean"] == len(card) and s4b.kinds["host"] == [0, 0, 0] and "refused: {'metrics': 2}" in s4b.summary(),
              f"{crashed_b} {named_b[:1]} {rep4b['kinds']}")
            # 5. a resumed run continues its file: campaigns not repeated, another key refused, a torn tail cut back
            p5 = os.path.join(kd, "resume.jsonl")
            s5, _ev5 = new_sink(p5, key)
            not_deep = [r for r in recs if r.get("type") != "leg" or r.get("kind") != "sweep" or r["image"] != "deep"]
            feed_all(mod, s5, not_deep, False)
            first_n = s5.written
            s6, _ev6 = new_sink(p5, key)
            notes = s6.adopt(R.recs[0]["run_id"])
            feed_all(mod, s6, [r for r in recs if r.get("type") == "run_start" or r.get("type") == "build"
                               or (r.get("type") == "leg" and r.get("kind") == "sweep" and r["image"] == "deep")], False)
            lines = read_bytes(p5).split(b"\n")
            ncamp = sum(1 for ln in lines if b'"kind":"campaign"' in ln)
            try:
                rep5 = SR.verify_records(SR.parse_file(read_bytes(p5)), None, require_signed=True)
                v5 = (rep5["clean"], rep5["campaigns"])
            except SR.Refusal as e:
                v5 = ("refused", str(e))
            c("records sink: a resumed run's sink adopts the file (its campaigns are known: none is written twice) and the file, all of it, "
              "verifies as one run's, every slice once, card and host-pool",
              first_n > 0 and notes and v5 == (len(card) + len(host), ncamp) and ncamp == len(all_items), f"{v5} {ncamp} {notes}")
            c("records sink: and the resumed sink's totals by subject kind are the whole file's - the records the first part wrote (counted again from "
              "the file by adopt) and the deep image's it wrote itself - as the one-run sink's were",
              {k: tuple(v) for k, v in s6.kinds.items()} == want_kinds and s6.written == len(card) + len(host)
              and f"card {len(card)} record(s), {len(card)} clean ({card_cases} cases)" in s6.summary(),
              f"{s6.kinds} want {want_kinds}")
            s7, _ev7 = new_sink(p5, key2)
            try:
                s7.adopt(R.recs[0]["run_id"])
                other = None
            except mod.RecordsError as e:
                other = str(e)
            c("records sink: a resume with ANOTHER key is refused by name (the file is one device's), not appended to",
              other is not None and "device" in other, str(other))
            with open(p5, "ab") as fh:
                fh.write(b'{"kind":"slice","lo":0,"hi')
            s8, _ev8 = new_sink(p5, key)
            n8 = s8.adopt(R.recs[0]["run_id"])
            c("records sink: a torn last line (a write cut short) is cut back to the last whole record, and said",
              read_bytes(p5).endswith(b"\n") and any("torn" in x for x in n8), str(n8))
    finally:
        rmtree_force(kd)
    return out


def scn_records_real(env: Env, src: str = HERE) -> list:
    """--records on a run that is NOT a dry run: the driver's real path (its build step, its guard, its tools run as processes, its record
    sink) over a scratch checkout whose tools and `make` and `ldd` are TEST DOUBLES - shell scripts that run the stand-in. The exporter
    refuses a dry run's legs and cannot tell a double from a card, which is exactly why this lives in a throwaway tree under the test's
    temp directory and offers nothing a real run could reach. A: the default tools, signed with a throwaway key; the file verifies against
    its keyring and its case total is the driver's coverage of ALL the clean slices, the card's and the host pool's (the host slice is a
    version-2 record whose subject is the host/ tree and compiler the run recorded); the secret is nowhere in the run.
    B: --sweep-chunk, unsigned with --device-key: the build step runs `make SOAK_CHUNK=n soak-chunk` with the default build's flags,
    every slice says its pass size, `sweep_record.py sign` signs the file, and it verifies."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    need = [x for x in ("git", "sh", "nice", "timeout") if not shutil.which(x)]
    if not POSIX or need:
        skip("records real", "needs POSIX with git, sh, nice and timeout" + (f" (missing: {', '.join(need)})" if need else ""))
        return out
    kd = tempfile.mkdtemp(prefix="cs-key-")
    try:
        if not outside_trees(kd):
            skip("records real", f"the temp directory {kd} is inside a git working tree")
            return out
        key, pub, seed = make_key(kd, "r.key")
        ring = os.path.join(kd, "r.keyring")
        with open(ring, "w", newline="\n") as fh:
            fh.write(f"key {pub} Throwaway%20Holder\n")
        root = os.path.join(env.tmp, "faketree")
        for rel in ("host/tests/seq_check.py", "programs/acceptance.py", "hw/card-segrun.sh"):
            os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
            shutil.copy(os.path.join(ROOT, rel), os.path.join(root, rel))
        shutil.copy(os.path.join(src, "card_stress.py"), os.path.join(root, "hw", "card_stress.py"))
        standin = os.path.join(src, "card_stress_standin.py")

        def script(path, body):
            with open(path, "w") as fh:
                fh.write("#!/bin/sh\n" + body + "\n")
            os.chmod(path, 0o755)
        run_standin = f"exec '{sys.executable}' '{standin}'"
        for name in ("divsqrt-soak", "clause5-soak"):
            script(os.path.join(root, "host", name), f'case "$1" in probe) exit 0;; esac\n{run_standin} soak -- "$0" "$@"')
        script(os.path.join(root, "host", "api-test"), f'{run_standin} api-test -- "$0" "$@"')
        script(os.path.join(root, "host", "cft-segrun"), 'echo FAKEBUILDID')
        for name in ("device-test", "remote-test", "cft-audit", "cft-selftest"):
            script(os.path.join(root, "host", name), "exit 0")
        open(os.path.join(root, "host", "libcft.so"), "w").close()
        for git in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-qm", "t"]):
            subprocess.run(["git", "-C", root] + git, capture_output=True, timeout=120)
        fb = os.path.join(env.tmp, "fakebin-rec")
        os.makedirs(fb, exist_ok=True)
        script(os.path.join(fb, "ldd"), "echo '\tlibxrt_coreutil.so.2 => /fake/libxrt_coreutil.so.2 (0x0)'")
        script(os.path.join(fb, "make"),
               'echo "$@" >> "$FAKE_MAKE_LOG"\ndir=.; prev=; n=\nfor a in "$@"; do\n  case "$prev" in -C) dir="$a";; esac\n'
               '  case "$a" in print-build-id) echo FAKEBUILDID; exit 0;; SOAK_CHUNK=*) n="${a#SOAK_CHUNK=}";; esac\n  prev="$a"\ndone\n'
               'if [ -n "$n" ]; then for t in divsqrt-soak clause5-soak; do cp "$dir/$t" "$dir/$t-c$n"; done; fi\nexit 0')
        items = "rint64-class-rne,scaleb64-class-rne,div32-hard-rne,sqrt64-hard-rmm,cvtto64-class-rne"

        def drive(name, extra):
            env.n += 1
            o = os.path.join(env.tmp, f"{env.n:02d}-{name}")
            makelog = os.path.join(env.tmp, f"{env.n:02d}-{name}-make.log")
            cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", root, "--out", o, "--quick", "--legs", "api-test",
                   "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--kill-after", "2", "--guard-poll", "1",
                   "--build-jobs", "2", "--make-xrt-flags", "XRT=0", "--sweep-items", items]
            for n, pth in env.imgs.items():
                cmd += ["--image", f"{n}={pth}", "--sha", f"{n}={env.shas[n]}"]
            e = dict(os.environ)
            e["PATH"] = fb + os.pathsep + e["PATH"]
            e["FAKE_MAKE_LOG"] = makelog
            p = subprocess.run(cmd + extra, capture_output=True, text=True, env=e, cwd=ROOT, timeout=300)
            r = Run(o)
            r.rc, r.text = p.returncode, p.stdout + p.stderr
            r.makelog = open(makelog).read().splitlines() if os.path.exists(makelog) else []
            return r

        def cardslices(r):
            return [x for x in r.legs(kind="sweep", status="pass") if x["image"] != "cpu"]

        def hostslices(r):
            return [x for x in r.legs(kind="sweep", status="pass") if x["image"] == "cpu"]

        def parse_records(path):
            with sr_from(src) as (SRm, _LS):
                return [r for _n, r in SRm.parse_file(read_bytes(path)) if r["kind"] != "campaign"]

        def sr(*args):
            return subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "sweep_record.py")] + list(args),
                                  capture_output=True, text=True, timeout=120)

        def slurp_tree(d):
            blob = b""
            for dp, _dn, fns in os.walk(d):
                for fn in fns:
                    with open(os.path.join(dp, fn), "rb") as fh:
                        blob += fh.read()
            return blob
        # A: the default tools, signed
        A = drive("rec-real-a", ["--records", "--sign-key", key])
        rf = os.path.join(A.out, "sweep-records.jsonl")
        cs, hs_legs = cardslices(A), hostslices(A)
        card_cases_a, host_cases_a = (sum(x["counts"]["cases"] for x in z) for z in (cs, hs_legs))
        v = sr("verify", rf, "--keyring", ring) if os.path.exists(rf) else None
        m = re.search(r"(\d+) slices and 0 streams; (\d+) clean \((\d+) cases\), 0 FINDINGS", v.stdout) if v else None
        mk = re.search(r"by subject: card (\d+) clean \((\d+) cases\); host (\d+) clean \((\d+) cases\)\n", v.stdout) if v else None
        c("records real (A): a run that is not a dry run, with --records and --sign-key, exits 0 and its run_start says it was real and "
          "names the records file, signed",
          A.rc == 0 and dg(A.recs[0], "settings", "dry_run") is False and dg(A.recs[0], "settings", "records") == {"file": "sweep-records.jsonl", "signed": True}
          and len(cs) >= 8 and len(hs_legs) >= 1, f"rc {A.rc}: {A.text[-300:]}")
        c("records real (A): sweep_record.py verify of the file against its keyring says clean (exit 0), one record for every finished slice - the "
          "card's and the host pool's - and a case total equal to the driver's coverage of all of them (summed here from metrics.jsonl), "
          "and its line by subject says the card's and the host's",
          v is not None and v.returncode == 0 and m is not None and int(m.group(1)) == int(m.group(2)) == len(cs) + len(hs_legs)
          and int(m.group(3)) == card_cases_a + host_cases_a and mk is not None
          and tuple(int(x) for x in mk.groups()) == (len(cs), card_cases_a, len(hs_legs), host_cases_a), (v.stdout + v.stderr)[-300:] if v else "no file")
        recs_a = parse_records(rf) if os.path.exists(rf) else []
        tr_a = A.recs[0].get("tree") or {}
        gh = subprocess.run(["git", "-C", root, "rev-parse", "HEAD:host"], capture_output=True, text=True, timeout=60).stdout.strip()
        want_sub = {"src": tr_a.get("host_src")}
        if isinstance(tr_a.get("host_src_dirty"), bool):
            want_sub["dirty"] = tr_a["host_src_dirty"]
        if isinstance(tr_a.get("cc"), str):
            want_sub["cc"] = tr_a["cc"]
        c("records real (A): the host-pool slice is a version-2 record whose subject is the host/ tree the run recorded (and git says it is: "
          "`git rev-parse HEAD:host` of the run's checkout), its dirty flag and compiler as run_start has them, and the card slices are version 1",
          len([r for r in recs_a if r["v"] == 2]) == len(hs_legs) and all(r["subject"] == want_sub for r in recs_a if r["v"] == 2)
          and want_sub["src"] == gh and len(gh) in (40, 64) and all(r["v"] == 1 for r in recs_a if "image" in r["subject"]), f"{want_sub} {gh}")
        c("records real (A): signed by the throwaway key, the keyring's holder named; its secret is in no file of the run (settings, "
          "metrics, logs, records, driver.log)", v is not None and pub in v.stdout and "Throwaway%20Holder" in v.stdout
          and seed.encode() not in slurp_tree(A.out), v.stdout[-200:] if v else "")
        hs, sm = A.events("records_host_slices"), A.events("records_summary")
        say_a = (f"by subject: card {len(cs)} record(s), {len(cs)} clean ({card_cases_a} cases); "
                 f"host {len(hs_legs)} record(s), {len(hs_legs)} clean ({host_cases_a} cases)")
        c("records real (A): the host-pool slice is in the file, so no records_host_slices event is said (it is retired); the summary event names "
          "the key and says, by subject kind, the same records, clean slices and cases as the raw legs and as verify, and no leg was refused",
          not hs and len(sm) == 1 and f"signed by key {pub}" in sm[0]["detail"] and say_a in sm[0]["detail"]
          and "refused: none" in sm[0]["detail"] and not A.events("record_refused"), str([e["detail"][:260] for e in sm]))
        c("records real (A): the default tools were built and run: no soak-chunk in the make log, no -c in any tool's name",
          bool(A.makelog) and not any("soak-chunk" in ln for ln in A.makelog) and all("sweep" not in x or "batch" not in x["sweep"] for x in cs), str(A.makelog[:2]))
        # B: --sweep-chunk, unsigned, signed afterwards by `sweep_record.py sign`
        B = drive("rec-real-b", ["--sweep-chunk", "16384", "--records", "--device-key", pub])
        bf = os.path.join(B.out, "sweep-records.jsonl")
        cb = cardslices(B) + hostslices(B)                  # every finished slice of the run, on the card's images and the pool
        mk_def = next((ln.split() for ln in B.makelog if " all " in ln + " " and "SOAK_CHUNK" not in ln), [])
        mk_chk = next((ln.split() for ln in B.makelog if "SOAK_CHUNK=16384" in ln and "soak-chunk" in ln), [])

        def flags(tokens):
            i = tokens.index("-j2") + 1 if "-j2" in tokens else 0
            fl = []
            while i < len(tokens) and re.fullmatch(r"[A-Z0-9_]+=\S*", tokens[i]) and not tokens[i].startswith("SOAK_CHUNK="):
                fl.append(tokens[i])
                i += 1
            return fl
        c("records real (B): the build step ran the default make and then `make -C host SOAK_CHUNK=16384 soak-chunk`, with exactly the flags "
          "the default build took (XRT=0 here, and C5DEFS where the probe found roundeven)",
          bool(mk_def) and bool(mk_chk) and mk_chk[:2] == ["-C", mk_def[1]] and flags(mk_chk) == flags(mk_def) and "XRT=0" in flags(mk_chk)
          and mk_chk[-1] == "soak-chunk" and mk_chk[-2] == "SOAK_CHUNK=16384", f"{mk_def} | {mk_chk}")
        c("records real (B): every finished slice, on the card's images and the pool, carries the pass size its tool said (16384 and 16384), and "
          "the record file's run says the build asserted the chunked tools XRT-linked",
          B.rc == 0 and bool(cb) and all(dg(x, "sweep", "batch") == 16384 and dg(x, "sweep", "chunk") == 16384 for x in B.legs(kind="sweep", status="pass"))
          and any(s["name"] == "xrt divsqrt-soak-c16384" and s["ok"] for s in (B.last("build") or {}).get("steps", [])), f"rc {B.rc}: {B.text[-300:]}")
        vu = sr("verify", bf)
        vu2 = sr("verify", bf, "--allow-unsigned")
        signed = os.path.join(kd, "b-signed.jsonl")
        sg = sr("sign", bf, "--key", key, "--out", signed)
        vs = sr("verify", signed, "--keyring", ring) if sg.returncode == 0 else None
        mb = re.search(r"(\d+) slices and 0 streams; (\d+) clean \((\d+) cases\)", vs.stdout) if vs else None
        c("records real (B): --device-key writes unsigned records (verify refuses them without --allow-unsigned, accepts them with it), "
          "`sweep_record.py sign` with the key signs the whole file, and the signed file verifies against the keyring with the driver's own case total",
          vu.returncode == 2 and vu2.returncode == 0 and sg.returncode == 0 and vs is not None and vs.returncode == 0 and mb is not None
          and int(mb.group(1)) == len(cb) and int(mb.group(3)) == sum(x["counts"]["cases"] for x in cb),
          f"{vu.returncode} {vu2.returncode} {sg.returncode} {(vs.stdout + vs.stderr)[-200:] if vs else ''}")
    finally:
        rmtree_force(kd)
    return out


def quick_empty_wave_checks(env: Env, src: str = HERE) -> list:
    """VDR1-1: --quick with --sweep-items ends an image's sweep after ONE empty wave. A host-only list leaves every card wave empty; the quad
    (one quick wave) and the single and the deep (two) each say so once - not twice, which is what the smoke would do on those two images if
    the empty wave were followed by the next one of quick's own list while items are named."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R = run_driver(env, "quickempty", ["--quick", "--legs", "api-test", "--sweep-items", "nextup32"], src=src, cap=120)
    emp = R.events("sweep_empty")
    c("quick sweep: with --sweep-items an empty wave ends the image's sweep at once - one sweep_empty event for each of the quad, the "
      "single and the deep, in that order, not two for the images that have two quick waves - and the smoke still exits 0",
      [e["image"] for e in emp] == ["quad", "single", "deep"] and all(e.get("cause") == "blocked" for e in emp) and R.rc == 0
      and len(R.legs(kind="sweep")) == 1, f"rc {R.rc}: {[(e['image'], e.get('cause')) for e in emp]}")
    return out


def standin_alive_checks() -> list:
    """VDR1-2 and VDR1-3: standin_alive on Windows asks PowerShell for a process's command line. A call that times out must not error the
    scenario (it counts the pid as alive: the check then fails, as it should for a stand-in it cannot show is gone), and an unreadable
    command line is ALIVE, as the docstring says: a call that fails, or reads an empty command line of a pid that is still there. An
    empty answer for a pid that has exited since the first look is the process having ended between the two calls: dead. Run here on any
    platform, by naming the Windows branch (POSIX set False) and giving it a PowerShell that times out, fails or answers."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    g = globals()
    saved = (g["POSIX"], g["pid_alive"], subprocess.run)

    def with_ps(answer, alive):
        """standin_alive(1234) with POSIX False, pid_alive answering from `alive` (a list, one answer a call), and subprocess.run being `answer`."""
        calls = list(alive)
        g["POSIX"] = False
        g["pid_alive"] = lambda pid: calls.pop(0) if calls else False
        subprocess.run = answer
        try:
            return standin_alive(1234)
        except Exception as e:
            return f"raised {type(e).__name__}"
        finally:
            g["POSIX"], g["pid_alive"], subprocess.run = saved

    def cp(rc, stdout):
        return lambda *a, **k: subprocess.CompletedProcess(a[0] if a else [], rc, stdout, "")

    def timeout(*a, **k):
        raise subprocess.TimeoutExpired(a[0] if a else "powershell", 60)

    def missing(*a, **k):
        raise FileNotFoundError("powershell")
    c("standin_alive: a PowerShell call that times out does not raise: the pid counts as alive (VDR1-2)", with_ps(timeout, [True]) is True,
      str(with_ps(timeout, [True])))
    c("standin_alive: a PowerShell that cannot be started, or fails, counts the pid as alive", with_ps(missing, [True]) is True and with_ps(cp(1, ""), [True]) is True)
    c("standin_alive: an EMPTY command line of a pid that is still there is unreadable, so ALIVE - the docstring's word, now the code's "
      "(VDR1-3)", with_ps(cp(0, ""), [True, True]) is True and with_ps(cp(0, "  \r\n"), [True, True]) is True,
      str((with_ps(cp(0, ""), [True, True]), with_ps(cp(0, "  \r\n"), [True, True]))))
    c("standin_alive: an empty answer for a pid that has exited since the first look is the process gone between the two calls: dead",
      with_ps(cp(0, ""), [True, False]) is False)
    c("standin_alive: a command line that names card_stress_standin is alive, another program's (a recycled pid) is dead, and a pid that is "
      "not alive at the first look is dead without asking",
      with_ps(cp(0, "python card_stress_standin.py soak"), [True]) is True and with_ps(cp(0, "notepad.exe"), [True]) is False
      and with_ps(cp(0, "x"), [False]) is False)
    return out


def fx_cpu_filter_checks(env: Env, src: str = HERE) -> list:
    """DR2's note on python/figure_extracts.py: a `cpu` (host-pool) sweep leg runs beside the card and is no card activity. The stress figure's
    power by activity, made from a real run's metrics.jsonl (set CARD_STRESS_METRICS to it: the lead's stress copy is the committed figures'
    source), must be the same when a cpu leg sits over every telemetry sample - the samples taken between legs must not become 'sweep, host
    items only'. Skipped by name without the file."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    path = os.environ.get("CARD_STRESS_METRICS", "")
    if not path or not os.path.isfile(path):
        skip("fx filter", "set CARD_STRESS_METRICS to a finished run's metrics.jsonl (the stress copy the committed figures come from)")
        return out
    import importlib.util
    fe_path = os.path.join(src, "figure_extracts.py")
    if not os.path.exists(fe_path):
        fe_path = os.path.join(ROOT, "python", "figure_extracts.py")
    sys.path.insert(0, os.path.join(ROOT, "python"))
    try:
        spec = importlib.util.spec_from_file_location("figure_extracts_under_test", fe_path)
        FE = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(FE)
        base = FE.make_stress(path, root=ROOT)["data"]["telemetry"]["power_by_activity"]
        recs = L.read_records(path)[0]
        host_leg = next(r for r in recs if r.get("type") == "leg" and r.get("kind") == "sweep" and r["sweep"].get("op") == "nextup32"
                        and r["status"] == "pass")
        extra = [dict(host_leg, image="cpu", start_epoch=r["epoch"] - 0.5, end_epoch=r["epoch"] + 0.5)
                 for r in recs if r.get("type") == "telemetry" and r.get("epoch")]
        dp = os.path.join(env.tmp, "fx-doctored.jsonl")
        with open(dp, "w", encoding="utf-8", newline="\n") as fh:
            for r in recs + extra:
                fh.write(json.dumps(r) + "\n")
        withcpu = FE.make_stress(dp, root=ROOT)["data"]["telemetry"]["power_by_activity"]
        c("fx filter: the stress figure's power by activity from the real run, and from the same run with a cpu sweep leg over every telemetry "
          "sample, are the same: a pool slice is not 'sweep, host items only' (the samples between legs stay between legs)",
          base == withcpu and base["quad"]["between legs"]["n"] > 0, f"{base['quad'].get('between legs')} vs {withcpu['quad'].get('between legs')}, "
          f"host-only {base['quad'].get('sweep, host items only')} vs {withcpu['quad'].get('sweep, host items only')}")
    except Exception as e:
        c("fx filter: the stress figure could be made from the real run and from the doctored one", False, repr(e))
    finally:
        sys.path.remove(os.path.join(ROOT, "python"))
    return out


# ---------------------------------------------------------------------------------------
# parcel DR4 (2026-10-21): --resume counts coverage per tree class
# ---------------------------------------------------------------------------------------

# The tree a resuming run starts from in the in-process checks (fake hashes), and the file's runs on other trees, one part of the key
# different at a time. TREE_OLD (above) is a run from before 2026-10-20: a commit, a clean checkout and no tree.
T_NOW = {"commit": "e" * 40, "dirty": False, "dirty_files": 0, "rtl": "1" * 40, "rtl_dirty": False, "host_src": "2" * 40,
         "host_src_dirty": False, "cc": "gcc (fixture) 11.4.0"}
RS_TILE, RS_HOST = "sqrt32-rne", "nextup32"
M3 = 3 * M20


def tree_with(**kw) -> dict:
    t = dict(T_NOW)
    t.update(kw)
    return t


def sl_tile(a: int, b: int, item: str = RS_TILE, op: str = "sqrt32") -> tuple:
    return ("quad", item, op, "tile", a, b)


def sl_host(a: int, b: int) -> tuple:
    return ("cpu", RS_HOST, "nextup32", "host", a, b)


def resume_case(src: str, parts: list, now: dict, rev=None, events: bool = False) -> dict:
    """What a Driver that is never run plans after RESUMING a synthetic file (tree_fixture's parts) from the tree `now`: the first gap of the
    tile and of the host item (None: covered), the tally, the counts it keeps (served, sums, seeds, rates) and, with `events`, the events
    tree_events makes. `rev` stands in for git, a dict (commit, rel) -> tree hash, so the derivation under test is the test's own."""
    with driver_from(src) as (mod, d, L2):
        evs: list = []
        d.event = lambda name, detail, **kw: evs.append((name, detail, kw))
        os.makedirs(d.out, exist_ok=True)
        tree_fixture(d.metrics, parts)
        d.load_state()
        d.tree = dict(now)
        if rev is not None:
            d.git_tree = lambda commit, rel: rev.get((commit, rel))
        d.count_by_class()
        if events:
            d.tree_events()

        def gap(name, reach):
            pick = d.pick_item({}, set(), name, reach)
            return None if pick is None else pick[1]
        return {"tile": gap(RS_TILE, L2.TILE), "host": gap(RS_HOST, L2.HOST), "tally": d.class_tally, "not_counted": d.not_counted,
                "served": dict(d.served), "file_slices": d.file_slices, "sums": {k: list(v) for k, v in d.sums.items()}, "seed_n": dict(d.seed_n),
                "rate": dict(d.rate), "events": evs, "iv": {k: list(v) for k, v in d.intervals.items()}}


def resume_unit_checks(src: str = HERE) -> list:
    """The resume's counting, in-process, on synthetic files whose truth is written here: a slice counts when the class of the run it ran
    under - the report's key: the rtl/ tree for a tile item, the host/ tree and the compiler for a host item - is KNOWN and is this run's.
    One part of the key differs at a time; an old run's trees are derived from its commit (here by a stand-in for git); an unknown class
    is never counted; and the three events say what changed and what was left out."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    E = L.EXH
    A = tree_with(host_src="4" * 40, commit="f" * 40)                 # another host/ tree, the same rtl/ tree
    B = tree_with(rtl="3" * 40, commit="b" * 40)                      # another rtl/ tree, the same host/ tree and compiler
    CC2 = tree_with(cc="gcc (fixture) 12.2.0", commit="f" * 40)       # the same trees, another compiler
    MOD = tree_with(rtl_dirty=True, host_src_dirty=True)
    OLD = {"commit": "c" * 40, "dirty": False, "dirty_files": 0}      # before 2026-10-20: a commit, a clean checkout, no tree
    rev = {("c" * 40, "rtl"): T_NOW["rtl"], ("c" * 40, "host"): T_NOW["host_src"]}    # git's answer for that commit: this run's trees
    both = [sl_tile(0, M3), sl_host(0, M3)]
    try:
        r = resume_case(src, [(T_NOW, both)], T_NOW)
        c("resume: a resume on the trees of the file counts every slice, as it always did: both items go on from the file's coverage and "
          "nothing is left out", r["tile"] == (M3, E) and r["host"] == (M3, E) and r["not_counted"] == (0, 0)
          and r["tally"]["counted"] == {"tile": 1, "host": 1}, str((r["tile"], r["host"], r["not_counted"])))
        r = resume_case(src, [(A, both)], T_NOW)
        c("resume: a host slice of another host/ tree is not counted: the host item starts again at 0, while the tile item, on the same "
          "rtl/ tree, goes on", r["host"] == (0, E) and r["tile"] == (M3, E) and r["not_counted"] == (1, 0), str((r["tile"], r["host"], r["not_counted"])))
        c("resume: the rotation counts are this class's: an item whose slices are all of another class has served none here, one of this "
          "class has served its slice, while the file's own count of finished slices (which the records_partial event says) stays 2",
          RS_HOST not in r["served"] and r["served"].get(RS_TILE) == 1 and r["file_slices"] == 2, str((r["served"], r["file_slices"])))
        r = resume_case(src, [(CC2, [sl_host(0, M3)])], T_NOW)
        c("resume: the same host/ tree under another compiler is another class: the host slice is not counted",
          r["host"] == (0, E) and r["not_counted"] == (1, 0), str((r["host"], r["not_counted"])))
        r = resume_case(src, [(B, both)], T_NOW)
        c("resume: a tile slice of another rtl/ tree is not counted: the tile item starts again at 0, while the host item, on the same "
          "host/ tree and compiler, goes on", r["tile"] == (0, E) and r["host"] == (M3, E) and r["not_counted"] == (1, 0),
          str((r["tile"], r["host"], r["not_counted"])))
        r = resume_case(src, [(B, [sl_tile(0, M3)]), (T_NOW, [sl_tile(M3, 2 * M3)])], T_NOW)
        c("resume: each slice is counted by its own run's class: with a run on another rtl/ tree before this tree's, the first gap is "
          "that other run's range (0, 3 x 2^20) and not the end of the file's coverage", r["tile"] == (0, M3) and r["not_counted"] == (1, 0)
          and r["served"].get(RS_TILE) == 1, str((r["tile"], r["not_counted"], r["served"])))
        rc, rm, rs = (resume_case(src, [(T_NOW, both)], MOD), resume_case(src, [(MOD, both)], T_NOW), resume_case(src, [(MOD, both)], MOD))
        c("resume: a tree with uncommitted changes is a class of its own, as in the report: a clean run's slices are not counted by a "
          "modified one nor the reverse, and a modified run counts a modified one",
          rc["tile"] == (0, E) and rc["host"] == (0, E) and rm["tile"] == (0, E) and rm["host"] == (0, E)
          and rs["tile"] == (M3, E) and rs["host"] == (M3, E), str((rc["tile"], rm["tile"], rs["tile"])))
        # the old run: no tree recorded, its commit's trees from git
        r = resume_case(src, [(OLD, both)], T_NOW, rev)
        c("resume: a run before 2026-10-20 recorded no tree: its tile slice is counted by the rtl/ tree git derives for its commit (this run's), "
          "its host slice is not, for no compiler was recorded and the class is unknown", r["tile"] == (M3, E) and r["host"] == (0, E)
          and r["not_counted"] == (0, 1) and [(u["reach"], u["why"], u["n"]) for u in r["tally"]["unknown"]] == [("host", "compiler not recorded", 1)],
          str((r["tile"], r["host"], r["tally"]["unknown"])))
        r2 = resume_case(src, [(OLD, both)], T_NOW, {**rev, ("c" * 40, "rtl"): "7" * 40})
        c("resume: the derived tree is the commit's: an old run whose commit has ANOTHER rtl/ tree is of another class, not counted",
          r2["tile"] == (0, E) and r2["not_counted"] == (1, 1), str((r2["tile"], r2["not_counted"])))
        r = resume_case(src, [({"commit": "d" * 40, "dirty": False, "dirty_files": 0}, both)], T_NOW, rev, events=True)
        ev = [e for e in r["events"] if e[0] == "slices_not_counted"]
        c("resume: an old run whose commit this checkout does not hold is of an unknown class: none of its slices is counted (both items "
          "start at 0) and ONE event says so, naming the commit and the reason", r["tile"] == (0, E) and r["host"] == (0, E)
          and r["not_counted"] == (0, 2) and len(ev) == 1 and "d" * 12 in ev[0][1] and "not in this checkout" in ev[0][1]
          and ev[0][2].get("unknown_class") == 2, str((r["tile"], r["host"], r["not_counted"], [e[1][:200] for e in ev])))
        NOCC = tree_with(cc=None)
        r = resume_case(src, [(NOCC, both)], NOCC)
        c("resume: a class that lacks a part is never counted, not even by a run that lacks the same part: with no compiler recorded by "
          "either, the host slice (the keys are equal, 'compiler not recorded') is not counted, and the tile slice, whose key is whole, is",
          r["host"] == (0, E) and r["tile"] == (M3, E) and r["not_counted"] == (0, 1), str((r["tile"], r["host"], r["not_counted"])))
        r = resume_case(src, [({}, both)], {})
        c("resume: a run that recorded nothing, resumed by a run that can read nothing: the keys are equal ('unrecorded:?') and no slice is "
          "counted", r["tile"] == (0, E) and r["host"] == (0, E) and r["not_counted"] == (0, 2), str((r["tile"], r["host"], r["not_counted"])))
        r = resume_case(src, [({"commit": "c" * 40, "dirty": True, "dirty_files": 2}, [sl_tile(0, M3)])], T_NOW, rev)
        c("resume: an old run recorded dirty is not derived: its commit's tree is not what ran, so its slices are of an unknown class and "
          "not counted, by name", r["tile"] == (0, E) and r["not_counted"] == (0, 1) and "not recorded clean" in r["tally"]["unknown"][0]["why"],
          str((r["tile"], r["tally"]["unknown"])))
        REC = tree_with(commit="c" * 40)                                   # recorded the rtl/ tree this run has
        good = resume_case(src, [(REC, [sl_tile(0, M3)])], T_NOW, rev)
        bad = resume_case(src, [(REC, [sl_tile(0, M3)])], T_NOW, {**rev, ("c" * 40, "rtl"): "5" * 40})
        c("resume: where a run recorded its trees and git is asked about its commit the two must agree: equal, the slice is counted; a "
          "recorded rtl/ tree that is not git's for the commit is of an unknown class, by name, and not counted",
          good["tile"] == (M3, E) and good["not_counted"] == (0, 0) and bad["tile"] == (0, E) and bad["not_counted"] == (0, 1)
          and "git does not give" in bad["tally"]["unknown"][0]["why"], str((good["tile"], bad["tile"], bad["tally"]["unknown"])))
        # what stays the whole file's, and what is this class's alone
        W = "rint64-class-rne"                                              # an item with whole-space figures: its sums are held to them
        r = resume_case(src, [(B, [sl_tile(0, 35840, W, "rint64-class")]), (T_NOW, [sl_tile(0, 10000, W, "rint64-class")])], T_NOW)
        c("resume: the cases an item's whole-space check adds up are this class's alone: another tree's covering slice is not in them",
          r["sums"].get(W) == [10000, 0] and r["not_counted"] == (1, 0), str(r["sums"].get(W)))
        r = resume_case(src, [(B, [("quad", "div32-rne", "div32", "tile", 5, 1000)])], T_NOW)
        c("resume: the seeds and the rates stay the whole file's: a random item's next slice number is above a slice of another tree's and "
          "its rate is known, while its rotation count in this class is none", r["seed_n"].get("div32-rne") == 6 and "div32@quad" in r["rate"]
          and "div32-rne" not in r["served"] and r["not_counted"] == (1, 0), str((r["seed_n"], list(r["rate"]), r["served"])))
        # the events
        ra = resume_case(src, [(B, [sl_tile(0, M20)])], T_NOW, events=True)
        rh = resume_case(src, [(A, [sl_host(0, M20)])], T_NOW, events=True)
        rk = resume_case(src, [(CC2, [sl_host(0, M20)])], T_NOW, events=True)
        rn = resume_case(src, [(T_NOW, [sl_tile(0, M20), sl_host(0, M20)])], T_NOW, events=True)
        ro = resume_case(src, [(OLD, [sl_tile(0, M20)])], T_NOW, {**rev, ("c" * 40, "rtl"): "7" * 40}, events=True)

        def evs(r, name):
            return [e for e in r["events"] if e[0] == name]
        t1 = evs(ra, "tree_changed")
        c("resume: tree_changed names an rtl/ tree that changed, both trees (before, now), and only that",
          len(t1) == 1 and t1[0][2].get("before") == "3" * 40 and t1[0][2].get("now") == "1" * 40 and not evs(ra, "host_tree_changed"),
          str([(e[0], e[2]) for e in ra["events"]]))
        t2 = evs(rh, "host_tree_changed")
        c("resume: host_tree_changed names a host/ tree that changed, both trees (before, now) and the compilers, and says nothing of rtl/",
          len(t2) == 1 and t2[0][2].get("before") == "4" * 40 and t2[0][2].get("now") == "2" * 40 and t2[0][2].get("cc_now") == T_NOW["cc"]
          and not evs(rh, "tree_changed"), str([(e[0], e[2]) for e in rh["events"]]))
        t3 = evs(rk, "host_tree_changed")
        c("resume: host_tree_changed also says the compiler changed under one host/ tree (the host key is the tree AND the compiler)",
          len(t3) == 1 and t3[0][2].get("before") == t3[0][2].get("now") == "2" * 40 and t3[0][2].get("cc_before") == "gcc (fixture) 12.2.0"
          and t3[0][2].get("cc_now") == T_NOW["cc"], str([(e[0], e[2]) for e in rk["events"]]))
        c("resume: a resume on the very trees of the file records none of the three events (tree_changed, host_tree_changed, slices_not_counted)",
          not rn["events"], str([(e[0], e[2]) for e in rn["events"]]))
        t4 = evs(ro, "tree_changed")
        c("resume: tree_changed over an old run says that its tree is derived from its commit, and names the derived tree",
          len(t4) == 1 and t4[0][2].get("before") == "7" * 40 and "derived from its commit" in t4[0][1], str([(e[0], e[1][:160]) for e in ro["events"]]))
        try:                                       # a record is data: junk in it must not stop a resume
            rj = resume_case(src, [({"commit": 123, "dirty": False, "rtl": 5, "host_src": ["x"], "cc": {"a": 1}}, both)], T_NOW, rev, events=True)
            ok, why = (rj["tile"] == (0, E) and rj["host"] == (0, E) and rj["not_counted"] == (0, 2) and len(evs(rj, "slices_not_counted")) == 1
                       and not evs(rj, "tree_changed") and not evs(rj, "host_tree_changed")), str([(e[0], e[1][:100]) for e in rj["events"]])
        except Exception as e:
            ok, why = False, repr(e)
        c("resume: junk in a run_start's tree (a number for a commit, a list for a tree) is an unknown class, said once by name, and does not stop "
          "the resume", ok, why)
        rx = resume_case(src, [({"commit": "d" * 40, "dirty": False, "dirty_files": 0}, [sl_host(0, M20)]), (A, [sl_host(0, M20)])], T_NOW, rev, events=True)
        tx = evs(rx, "host_tree_changed")
        c("resume: host_tree_changed counts the host slices left out as of another class OR of an unknown class (here one of each: 2), and does not "
          "give the compiler as the only reason", len(tx) == 1 and "(2 finished host slice(s) of other classes or of an unknown class" in tx[0][1]
          and "compiler was not recorded" not in tx[0][1], str([e[1][-240:] for e in rx["events"] if e[0] == "host_tree_changed"]))
        # more unknown classes than any cap: four old runs, each of a commit this checkout does not hold, with a tile and a host slice, are eight
        rm = resume_case(src, [({"commit": ch * 40, "dirty": False, "dirty_files": 0}, both) for ch in "5678"], T_NOW, rev, events=True)
        em = evs(rm, "slices_not_counted")
        c("resume: EVERY unknown class is named, not the first few: four old runs of commits this checkout does not hold are eight unknown classes "
          "(a tile and a host each), and the one event's text names all eight by run and commit, and its unknown_by_run field lists all eight",
          rm["not_counted"] == (0, 8) and len(em) == 1 and em[0][1].count("slice(s) of the run started") == 8
          and all(ch * 12 in em[0][1] for ch in "5678") and len(em[0][2].get("unknown_by_run") or []) == 8,
          str((rm["not_counted"], len(em), em[0][1].count("slice(s) of the run started") if em else None, len((em[0][2].get("unknown_by_run") or []) if em else []))))
    except Exception as e:                         # a driver that cannot be driven this way is a red check, not a crash
        c("resume: the driver could be driven in-process", False, repr(e))
    return out


def resume_report_checks(env: Env, src: str = HERE) -> list:
    """The planner and the report cannot drift: over a file of five runs on four trees, the coverage the driver keeps of an item equals
    the one the report's section by tree gives the class of the resuming run's tree - and both equal the count made here by hand."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    A = tree_with(host_src="4" * 40, commit="f" * 40)
    B = tree_with(rtl="3" * 40, commit="b" * 40)
    CC2 = tree_with(cc="gcc (fixture) 12.2.0", commit="d" * 40)
    parts = [(T_NOW, [sl_tile(0, M20), sl_host(0, M20)]), (A, [sl_tile(M20, 2 * M20), sl_host(M20, 2 * M20)]),
             (B, [sl_tile(2 * M20, 3 * M20), sl_host(2 * M20, 3 * M20)]), (CC2, [sl_host(3 * M20, 4 * M20)]),
             (T_NOW, [sl_tile(4 * M20, 5 * M20), sl_host(4 * M20, 5 * M20)])]
    # by hand: the tile class (rtl 1111) holds runs 1, 2 and 5: [0, M20), [M20, 2 M20), [4 M20, 5 M20) = 3 M20; the host class (host 2222 with
    # the compiler 11.4.0) holds runs 1, 3 and 5: [0, M20), [2 M20, 3 M20), [4 M20, 5 M20) = 3 M20; run 4's host slice is another compiler
    d1 = os.path.join(env.tmp, "resume-rep")
    os.makedirs(d1, exist_ok=True)
    tree_fixture(os.path.join(d1, "metrics.jsonl"), parts)
    jp = os.path.join(env.tmp, "resume-rep.json")
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), d1, "--no-write", "--json", jp],
                       capture_output=True, text=True, timeout=120)
    try:
        classes = json.load(open(jp, encoding="utf-8"))["sweep"]["trees"]["classes"]
    except (OSError, ValueError, KeyError):
        classes = []

    def reported(kind, key, item):
        cl = next((x for x in classes if x["kind"] == kind and x["key"] == key), {})
        return next((e["covered"] for e in cl.get("exhaustive", []) if e["item"] == item), None)

    try:
        r = resume_case(src, parts, T_NOW)
        with lib_from(src) as L2:
            mine = {n: L2.covered(r["iv"].get(n, [])) for n in (RS_TILE, RS_HOST)}
        rep = {RS_TILE: reported("tile", T_NOW["rtl"], RS_TILE), RS_HOST: reported("host", T_NOW["host_src"] + "|" + T_NOW["cc"], RS_HOST)}
        c("resume: the planner counts what the report puts in this run's class: per item, the coverage the driver keeps is the report's "
          "for the class of the same tree, and both are the 3 x 2^20 counted by hand", p.returncode == 0 and mine == rep == {RS_TILE: M3, RS_HOST: M3},
          f"rc {p.returncode}; planner {mine}; report {rep}")
    except Exception as e:
        c("resume: the planner counts what the report puts in this run's class", False, repr(e))
    return out


def cur_tree(cc: str) -> "dict | None":
    """The `tree` the driver records for ROOT, read here by this test's own commands (a modified directory is a class of its own, so the
    test reads that the way the driver does) with the compiler line `cc`; None where git cannot read this tree."""
    rtl, host, head = git_out("rev-parse", "HEAD:rtl"), git_out("rev-parse", "HEAD:host"), git_out("rev-parse", "HEAD")
    if not (rtl and host and head):
        return None
    return {"commit": head, "dirty": False, "dirty_files": 0, "rtl": rtl, "host_src": host, "cc": cc,
            "rtl_dirty": bool(git_out("status", "--porcelain", "--untracked-files=all", "--", "rtl")),
            "host_src_dirty": bool(git_out("status", "--porcelain", "--untracked-files=all", "--", "host"))}


def resume_run(env: Env, name: str, parts: list, args: list, src: str, seconds: int = 14) -> Run:
    """The driver, dry, RESUMING a synthetic metrics.jsonl (tree_fixture's parts) with the compiler it is told (CC: this interpreter, whose
    `--version` line is the same every time), against the stand-in; the run ends at its deadline."""
    env.n += 1
    out = os.path.join(env.tmp, f"{env.n:02d}-{name}")
    state = out + "-state"
    os.makedirs(out)
    os.makedirs(state)
    tree_fixture(os.path.join(out, "metrics.jsonl"), parts)
    cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", out, "--resume", "--dry-run",
           "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--kill-after", "2", "--guard-poll", "1",
           "--until", until(seconds)] + args
    for nm, pth in env.imgs.items():
        cmd += ["--image", f"{nm}={pth}"]
    e = dict(os.environ)
    e.update(POOL_RATE)
    e["CFT_STANDIN_STATE"] = state
    e["CC"] = sys.executable
    e.pop("CFT_STANDIN_SCENARIO", None)
    p = subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=ROOT, timeout=150)
    R = Run(out)
    R.rc, R.text, R.state = p.returncode, p.stdout, state
    return R


def scn_resume(env: Env, src: str = HERE) -> list:
    """The driver itself, dry, resuming a file whose earlier run stood on another tree, three times: another host/ tree (the host item must
    start again at 0 on the pool while the tile item goes on from the file's coverage), another rtl/ tree (the reverse), and the same
    trees (both go on, no event). The first slice each reach plans after the resume, the three events and status.txt are read."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    pc = subprocess.run([sys.executable, "--version"], capture_output=True, text=True, timeout=30)
    cc = (pc.stdout or pc.stderr).strip().splitlines()[0].strip() if pc.returncode == 0 else None
    now = cur_tree(cc) if cc else None
    if now is None:
        skip("resume run: the driver resuming a file from another tree", "git cannot read this tree on this host, so the driver records none "
             "and there is nothing to key the earlier run against")
        return []
    args = POOL_BASE + ["--sweep-items", f"{RS_TILE},{RS_HOST}", "--host-workers", "1", "--sweep-slice-seconds", "4"]
    both = [sl_tile(0, M3), sl_host(0, M3)]

    def first(R, image):
        starts = [i for i, x in enumerate(R.recs) if x.get("type") == "run_start"]
        after = [x for x in R.recs[starts[-1]:] if x.get("type") == "leg" and x["kind"] == "sweep" and x["image"] == image
                 and x["status"] == "pass"] if starts else []
        return after[0]["sweep"] if after else None

    def status(R):
        try:
            with open(os.path.join(R.out, "status.txt"), "r", encoding="utf-8") as fh:
                return fh.read()
        except OSError:
            return ""

    def evs(R, name):
        return [x for x in R.events() if x["event"] == name]

    other_host = dict(now, host_src="4" * 40, commit="f" * 40)
    other_rtl = dict(now, rtl="3" * 40, commit="b" * 40)
    R = resume_run(env, "resume-host", [(other_host, both)], args, src)
    q, h = first(R, "quad"), first(R, "cpu")
    ev = evs(R, "host_tree_changed")
    c("resume run (host/ tree changed): the host item starts again at 0 on the pool, the tile item goes on from the file's coverage "
      "(3 x 2^20)", R.rc == 0 and h is not None and h["lo"] == 0 and q is not None and q["lo"] == M3,
      f"rc {R.rc}; quad first {q and q['lo']}, cpu first {h and h['lo']}; {R.text[-200:]}")
    c("resume run (host/ tree changed): host_tree_changed names both host/ trees, the other events do not appear for rtl/, and "
      "slices_not_counted counts the one host slice left out",
      len(ev) == 1 and ev[0].get("before") == "4" * 40 and ev[0].get("now") == now["host_src"] and not evs(R, "tree_changed")
      and len(evs(R, "slices_not_counted")) == 1 and evs(R, "slices_not_counted")[0].get("other_class") == 1,
      str([(x["event"], x.get("before"), x.get("now"), x.get("other_class")) for x in R.events()][:6]))
    c("resume run (host/ tree changed): status.txt says what the run left out of its figures",
      "resume     this run counts its own tree class: 1 finished sweep slice(s) of other classes and 0 of an unknown class" in status(R),
      status(R)[-300:])
    R = resume_run(env, "resume-rtl", [(other_rtl, both)], args, src)
    q, h = first(R, "quad"), first(R, "cpu")
    ev = evs(R, "tree_changed")
    c("resume run (rtl/ tree changed): the tile item starts again at 0 on the quad, the host item goes on from the file's coverage "
      "(3 x 2^20)", R.rc == 0 and q is not None and q["lo"] == 0 and h is not None and h["lo"] == M3,
      f"rc {R.rc}; quad first {q and q['lo']}, cpu first {h and h['lo']}; {R.text[-200:]}")
    c("resume run (rtl/ tree changed): tree_changed names both rtl/ trees and host_tree_changed does not appear",
      len(ev) == 1 and ev[0].get("before") == "3" * 40 and ev[0].get("now") == now["rtl"] and not evs(R, "host_tree_changed"),
      str([(x["event"], x.get("before"), x.get("now")) for x in R.events()][:6]))
    R = resume_run(env, "resume-same", [(now, both)], args, src)
    q, h = first(R, "quad"), first(R, "cpu")
    c("resume run (the same trees): both items go on from the file's coverage, as the driver always did",
      R.rc == 0 and q is not None and q["lo"] == M3 and h is not None and h["lo"] == M3, f"rc {R.rc}; quad first {q and q['lo']}, cpu first {h and h['lo']}")
    c("resume run (the same trees): no tree_changed, host_tree_changed or slices_not_counted, and no `resume` line in status.txt",
      not any(evs(R, n) for n in ("tree_changed", "host_tree_changed", "slices_not_counted")) and "\nresume " not in status(R),
      str([x["event"] for x in R.events()][:8]))
    return out


# The lead's two real files of the stress run, by the sha256 the box recorded for each (SHA256SUMS.box, copied with them): resume_real_checks holds the figures
# MEASURED on each of them exactly when the file it is given IS that file, and derives what it expects from the file itself for any other (a later night's).
RESUME_REAL_TWO_NIGHT = "38f243c792c7089c811156d51f17f9ccb58b2037b2336cf6d59d3a208a78fb2e"      # 1,308 lines: 2026-10-19 and the resume of 2026-10-20
RESUME_REAL_THREE_NIGHT = "de4ee37900917762e4ba071d434eb28204f92fed6c5056e88a70ccce6516e986"    # 1,910 lines: and the nightly of 2026-10-21


def coverage_state_gaps(path: str) -> "tuple":
    """{item: first uncovered encoding or None (complete)} for every item of the whole file `path`, as the study's script
    docs/studies/sched-a/coverage_state.py prints them (its per-run table, run here on the file: it merges the intervals itself and holds its union to an
    independent merge), or None where it gives none, with why by name: no script, not run, its own check failed (its first CHECK FAIL line)."""
    script = os.path.join(ROOT, "docs", "studies", "sched-a", "coverage_state.py")
    if not os.path.isfile(script):
        return None, "the script is not in this checkout"
    try:
        p = subprocess.run([sys.executable, "-B", "-I", script, f"FILE={path}"], capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"the script could not be run ({e.__class__.__name__})"
    if p.returncode != 0:
        fails = [ln for ln in p.stdout.splitlines() if ln.startswith("CHECK FAIL")]
        return None, f"the script's own check failed: {fails[0][:200]}" if fails else f"the script exited {p.returncode}"
    out: dict = {}
    for m in re.finditer(r"^([a-z0-9-]+)\s+(?:tile|host)\s+\d+\s+[0-9.]+%\s+(?:complete|\((\d+), \d+\))", p.stdout, re.M):
        out.setdefault(m.group(1), int(m.group(2)) if m.group(2) is not None else None)      # the first table is the whole file's
    return (out, "") if out else (None, "the script printed no coverage table")


def resume_real_checks(env: Env, src: str = HERE) -> list:
    """The planner over a copy of a REAL file of the lead's stress run (the two nights of 2026-10-19 and 2026-10-20, or those and the nightly of
    2026-10-21, or any later night's: all from the box): a resume at the second run's commit, 0b7c959. CARD_STRESS_RESUME_RUN names the run's directory
    (the one holding metrics.jsonl); without it this is skipped by name. **What it expects it derives from the file itself** (parcel P5, 2026-10-22: the
    check used to hold the two-night file's own numbers, 552 slices and 320 counted and four first gaps, so it failed on every later night while the
    driver was right): the run_starts and the finished sweep slices are counted here by a scan of the records; each run's rtl/ and host/ trees are what
    it recorded or, for a run that recorded none, what git derives for its commit; the slices of a class are counted, and its coverage merged, here;
    the whole file's first gaps are what the study's script docs/studies/sched-a/coverage_state.py prints for the same file; the unknown-class tally is
    the host slices of the run_starts that recorded no compiler. The figures MEASURED on the lead's own two files (552 slices, 320 counted, 232 host
    slices not counted; 756 on three nights; the four wide gaps of each) are held exactly, but only when the file's sha256 is that file's."""
    run = os.environ.get("CARD_STRESS_RESUME_RUN")
    if not run or not os.path.isfile(os.path.join(run, "metrics.jsonl")):
        skip("resume real: the planner over a real file of the stress run", "CARD_STRESS_RESUME_RUN does not name a run directory holding a "
             "metrics.jsonl (the lead's box/resume-1020/run or box/nightly-1021/run)")
        return []
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    first_run, second_run = "881bbcb676bbede9da20858325b7a966c56a25bf", "0b7c95996c12c01027f6c4905faa597ec8e22ef0"
    if git_out("cat-file", "-e", first_run + "^{commit}") is None:
        skip("resume real: the planner over a real file of the stress run", f"{first_run[:7]} is not in this checkout, so the first run's trees cannot be derived")
        return []
    nightly = ("conv32to64-all,cvtto32-all-rne,cvtto32-all-rtz,cvtto32-all-rdn,cvtto32-all-rup,cvtto32-all-rmm,cvtfrom32-all-rne,cvtfrom32-all-rtz,"
               "cvtfrom32-all-rdn,cvtfrom32-all-rup,cvtfrom64-all-rne,cvtfrom64-all-rtz,cvtfrom64-all-rdn,cvtfrom64-all-rup,scaleb32-all-rne,"
               "scaleb32-all-rtz,scaleb32-all-rdn,scaleb32-all-rup,scaleb32-wide-rne,scaleb32-wide-rtz,scaleb32-wide-rdn,scaleb32-wide-rup").split(",")
    wide_names = [n for n in nightly if n.startswith("scaleb32-wide")]
    metrics = os.path.join(run, "metrics.jsonl")
    sha = hashlib.sha256(read_bytes(metrics)).hexdigest()
    known = {RESUME_REAL_TWO_NIGHT: "two-night", RESUME_REAL_THREE_NIGHT: "three-night"}.get(sha)
    try:
        with driver_from(src) as (mod, d, L2):
            os.makedirs(d.out, exist_ok=True)
            shutil.copyfile(metrics, d.metrics)
            d.load_state()
            starts = [r for r in d.file_recs if r.get("type") == "run_start"]
            reach = {i.name: i.reach for i in d.items}

            def plan():
                """item -> where the driver's own pick_item starts it (None: covered)"""
                picks = {n: d.pick_item({}, set(), n, reach[n]) for n in nightly}
                return {n: (None if p is None else p[1][0]) for n, p in picks.items()}
            before = plan()                                   # the whole file's coverage: what the planner counted before DR4
            d.tree = dict(starts[1]["tree"])                  # a resume at the second run's commit: its trees and its compiler
            d.count_by_class()
            after = plan()
            t = d.class_tally

            # ---- what the file says, derived here (a scan of the records, git's trees, the library's merge: not the driver's counting)
            scan = L2.read_records(d.metrics)[0]
            n_starts, cur, fin = 0, -1, []
            for r in scan:
                if r.get("type") == "run_start":
                    n_starts += 1
                    cur += 1
                elif r.get("type") == "leg" and r.get("kind") == "sweep" and r.get("status") in ("pass", "fail"):
                    sw = r.get("sweep") if isinstance(r.get("sweep"), dict) else {}
                    if sw.get("item"):
                        fin.append((cur, sw["item"], L2.slice_reach(sw), sw.get("lo"), sw.get("hi")))

            def tree_of(rs: dict, key: str, rel: str):
                """a run's rtl or host/ tree as the class key takes it: what it recorded, else git's for its commit when its checkout was clean"""
                tr = rs.get("tree") if isinstance(rs.get("tree"), dict) else {}
                if isinstance(tr.get(key), str) and tr[key]:
                    return tr[key], tr.get(key + "_dirty") is True
                if tr.get("dirty") is False and isinstance(tr.get("commit"), str):
                    return d.git_tree(tr["commit"], rel), False
                return None, False
            want_rtl, _w = tree_of(starts[1], "rtl", "rtl")
            want_host, _w = tree_of(starts[1], "host_src", "host")
            want_cc = starts[1]["tree"].get("cc")
            counted, other, unknown_by = {"tile": 0, "host": 0}, {"tile": 0, "host": 0}, {}
            kept = {n: [] for n in nightly}               # the intervals of the slices the resume counts, by item
            for run_i, item, rch, lo, hi in fin:
                rs = starts[run_i]
                if rch not in (L2.TILE, L2.HOST):
                    why, same = "reach unknown", False
                elif rch == L2.TILE:
                    rtl, dirty = tree_of(rs, "rtl", "rtl")
                    why = None if rtl else "no rtl/ tree recorded"
                    same = bool(rtl) and not dirty and rtl == want_rtl
                else:
                    host, hdirty = tree_of(rs, "host_src", "host")
                    cc = (rs.get("tree") or {}).get("cc") or None
                    why = "no host/ tree recorded" if not host else (None if cc else "compiler not recorded")
                    same = why is None and not hdirty and host == want_host and cc == want_cc
                if why is not None:
                    unknown_by[(run_i, rch, why)] = unknown_by.get((run_i, rch, why), 0) + 1
                elif same:
                    counted[rch] += 1
                    if item in kept and lo is not None:
                        kept[item].append((lo, hi))
                else:
                    other[rch] += 1
            whole = {n: [] for n in nightly}              # the whole file's intervals, every run, by item
            for run_i, item, rch, lo, hi in fin:
                if item in whole and lo is not None:
                    whole[item].append((lo, hi))

            def first(iv: list):
                g = L2.first_gap(iv, L2.EXH)
                return None if g is None else g[0]
            want_before = {n: first(whole[n]) for n in nightly}
            want_after = {n: first(kept[n]) for n in nightly}
            study, study_why = coverage_state_gaps(d.metrics)
            wide = {n: study[n] for n in wide_names} if study and all(n in study for n in wide_names) else {}
            if study and not wide:
                study_why = "the script's table has no row for " + ", ".join(n for n in wide_names if n not in study)
            elif any(g is None for g in wide.values()):
                study_why = "the script finds complete (no first gap): " + ", ".join(n for n, g in wide.items() if g is None)
            if known == "two-night":                      # the committed capture of THIS file, read at run time: the study's own record of the same four numbers
                try:
                    with open(os.path.join(ROOT, "docs", "studies", "sched-a", "coverage_state.out"), "r", encoding="utf-8") as fh:
                        cap = fh.read()
                except OSError:
                    cap = ""
                capture = {n: int(g) for n, g in re.findall(r"^(scaleb32-wide-r\w\w)\s+tile\s+\d+\s+[0-9.]+% \((\d+), 4294967296\)", cap, re.M)}
                c("resume real: the study's committed capture of the two-night file (docs/studies/sched-a/coverage_state.out, read here) gives the four wide "
                  "items' first gaps, and the study's script run here on the same file prints the same", set(capture) == set(wide_names) and capture == wide
                  and all(0 < g < L2.EXH for g in capture.values()), f"{capture} / {wide}")
            c("resume real: the study's script (docs/studies/sched-a/coverage_state.py, run here on this file) gives the four wide items' first gaps, "
              "each inside the space", set(wide) == set(wide_names) and all(g is not None and 0 < g < L2.EXH for g in wide.values()), f"{wide}; {study_why}")
            c("resume real: the file is the lead's: its first run_start recorded no tree and is 881bbcb's, the second is 0b7c959's with its trees, "
              "every later one recorded its trees and its compiler; and the driver counts the run_starts and the finished sweep slices the file has "
              "(%d and %d, scanned here)" % (n_starts, len(fin)),
              len(starts) == n_starts >= 2 and "rtl" not in starts[0]["tree"] and starts[0]["tree"].get("commit") == first_run
              and starts[1]["tree"].get("commit") == second_run and all(all(k in r["tree"] for k in ("rtl", "host_src", "cc")) for r in starts[1:])
              and t["slices"] == len(fin), str((len(starts), n_starts, t["slices"], len(fin))))
            if known:
                exact = {"two-night": (2, 552), "three-night": (3, 756)}[known]
                c(f"resume real: the {known} file (sha256 {sha[:12]}), whose figures were MEASURED: {exact[0]} run_starts and {exact[1]} finished sweep slices",
                  (n_starts, len(fin)) == exact, str((n_starts, len(fin))))
            c("resume real: the second run's recorded rtl/ and host/ trees are what git derives for its commit (equal where both exist)",
              d.git_tree(second_run, "rtl") == starts[1]["tree"]["rtl"] and d.git_tree(second_run, "host") == starts[1]["tree"]["host_src"],
              str((d.git_tree(second_run, "rtl"), starts[1]["tree"]["rtl"])))
            host = [n for n in nightly if reach[n] == L2.HOST]
            gaps_ok = bool(study) and all(before[n] == study.get(n, "absent") for n in nightly)
            c("resume real: the planner over the WHOLE file's coverage (what a resume planned before DR4) starts each of the nightly's 22 items where the study's "
              "script finds its first gap, and where the intervals of every run merge to - a complete item is not planned at all (%d host items and %d tile "
              "items are); the four wide items at the gaps above" % (sum(1 for n in host if before[n] is None),
                                                                      sum(1 for n in nightly if reach[n] == L2.TILE and before[n] is None)),
              gaps_ok and before == want_before and len(host) == 14 and all(before[n] == g for n, g in wide.items()),
              (f"{study_why}; " if study_why else "") + str({n: (before[n], want_before[n], study.get(n, "absent") if study else None) for n in nightly if before[n] != want_before[n]
                   or (study and before[n] != study.get(n, "absent"))} or {n: before[n] for n in wide_names}))
            c("resume real: a resume at 0b7c959 plans each of the 22 where the intervals of the slices of ITS class merge to a gap - the tile slices of every run "
              "whose rtl/ tree is its (the first run's derived from its commit), and the host slices of its class (host/ tree and compiler) alone - the first "
              "run recorded no compiler, so its are not counted - and a tile item that the counted slices complete is not planned",
              after == want_after and len(host) == 14,
              str({n: (after[n], want_after[n]) for n in nightly if after[n] != want_after[n]} or {n: after[n] for n in list(wide_names) + host[:2]}))
            exp_unknown = sorted(((rch, why, n) for (run_i, rch, why), n in unknown_by.items()), key=lambda x: (str(x[0]), x[1], x[2]))
            c("resume real: the tally is the file's: the finished slices of the runs of its class counted (%d tile, %d host), of another class (%d, %d), "
              "and the unknown ones named by run - %s - each derived here from the run_starts' trees and compilers"
              % (counted["tile"], counted["host"], other["tile"], other["host"], ", ".join(f"{n} {rch} ({why})" for rch, why, n in exp_unknown) or "none"),
              t["counted"] == counted and t["other"] == other and sorted(((u["reach"], u["why"], u["n"]) for u in t["unknown"]), key=lambda x: (str(x[0]), x[1], x[2])) == exp_unknown
              and t["slices"] == len(fin) == sum(counted.values()) + sum(other.values()) + sum(n for _r, _w2, n in exp_unknown),
              str((t["counted"], t["other"], [(u["reach"], u["n"], u["why"]) for u in t["unknown"]])))
            if known == "two-night":
                c("resume real: the two-night file's MEASURED figures: 320 tile slices counted (both runs), the first run's 232 host slices not counted (no compiler "
                  "recorded), none of another class, and all 14 host items had been covered by the whole file", t["counted"] == {"tile": 320, "host": 0}
                  and t["other"] == {"tile": 0, "host": 0} and [(u["reach"], u["n"], u["why"]) for u in t["unknown"]] == [("host", 232, "compiler not recorded")]
                  and all(before[n] is None for n in host), str(t["unknown"]))
            if known == "three-night":
                c("resume real: the three-night file's MEASURED figures: the first run's 232 host slices still not counted (no compiler recorded) and the four "
                  "wide gaps 0x5a900000, 0x5be00000, 0x5ba00000 and 0x5c100000 (the nightly's own report's first_uncovered), planned the same before and after the "
                  "class counting", [(u["reach"], u["n"], u["why"]) for u in t["unknown"]] == [("host", 232, "compiler not recorded")]
                  and [after[n] for n in wide_names] == [0x5a900000, 0x5be00000, 0x5ba00000, 0x5c100000] == [before[n] for n in wide_names],
                  str(([after[n] for n in wide_names], t["unknown"])))
    except Exception as e:
        import traceback
        c("resume real: the planner could be driven over the real file", False, repr(e) + " " + traceback.format_exc()[-300:])
    return out


def group_resume(env: Env, src: str = HERE) -> list:
    """Parcel DR4, --resume counts coverage per tree class: the counting on synthetic files (each part of the key, an old run's derived trees,
    an unknown class, the events), the planner against the report, the driver resuming from another tree, and a real file of the stress run."""
    return resume_unit_checks(src) + resume_report_checks(env, src) + scn_resume(env, src) + resume_real_checks(env, src)


def group_items(env: Env, src: str = HERE) -> list:
    """Parcel DR3, the coverage wave's items in the driver: the catalog and its real logs, the plans, the served items and their refusals."""
    return index_item_checks(src) + index_plan_checks(src) + scn_index_items(env, src)


def group_chunk(env: Env, src: str = HERE) -> list:
    """Parcel DR3, the pass size: the tool's line read and held to the request, the rule for what is a repeat of what, the report, the run."""
    return (chunk_unit_checks(src) + chunk_report_checks(env, src) + scn_chunk(env, src) + random_count_checks(src)
            + scn_random_short(env, src))


def group_records(env: Env, src: str = HERE) -> list:
    """Parcel DR3, signed records from the driver: the campaign's own space, the flags and their refusals, the sink on a real dry run's
    records, and a real (not dry) run over test doubles."""
    return (campaign_space_checks(src) + records_args_checks(env, src) + records_sink_checks(env, src) + scn_records_real(env, src))


def group_notes(env: Env, src: str = HERE) -> list:
    """Parcel DR3, four verifiers' notes: --quick --sweep-items stops after one empty wave, the Windows stand-in check, figure_extracts' filter."""
    return quick_empty_wave_checks(env, src) + standin_alive_checks() + fx_cpu_filter_checks(env, src)


# ---------------------------------------------------------------------------------------
# parcel HXc (2026-10-26): the wide-format items of phase 1 in the catalog, the soak's build line with MPFR, the refusal without it
# ---------------------------------------------------------------------------------------

_W_F32 = (1 << 32, 1, (1 << 32, 0), "exhaustive")
# The documents' figures for the 30 wide modes (parcel HXa's report, section 4; docs/CARDDAY.md's table of its modes), written out here and
# not read from the library: op -> (indices, k, the whole space's (cases, skipped), level). The real tool's outputs (hw/card_stress_fixtures/
# wx-*, the box's two eight-slice counts among them) hold them; they hold the library. In the study's rank order (5.4: 1, 2, 4, 6, 7).
DOC_WIDE = {"div128-hard": (289_931_696, 4, (813_470_188, 346_256_596), "hard"),
            "div256-hard": (293_864_352, 4, (829_207_176, 346_250_232), "hard"),
            "sqrt128-hard": (4_456_448, 1, (1_745_011, 2_711_437), "hard"), "sqrt256-hard": (4_456_448, 1, (1_745_800, 2_710_648), "hard"),
            "div128-f64hard": (289_685_696, 4, (812_489_184, 346_253_600), "hard"),
            "div256-f64hard": (289_685_696, 4, (812_489_184, 346_253_600), "hard"),
            "sqrt128-f64hard": (4_456_448, 1, (1_745_752, 2_710_696), "hard"), "sqrt256-f64hard": (4_456_448, 1, (1_745_752, 2_710_696), "hard")}
DOC_WIDE.update({op: _W_F32 for op in ("sqrt128-f32", "recip128-f32", "sqrt256-f32", "recip256-f32", "sqrt64-f32", "recip64-f32")})
DOC_WIDE.update({f"{o}{w}-win-{h}": _W_F32 for o in ("sqrt", "recip") for w in (128, 256) for h in ("ones", "zeros", "alt", "key")})
DOC_WIDE_NAMES = ([f"{op}-{m}" for op in list(DOC_WIDE)[:14] for m in M5]           # the hard, f64hard and slice modes: five attributes
                  + [f"{op}-{m}" for op in list(DOC_WIDE)[14:] for m in ("rne", "rup")])   # the sixteen windows: rne and rup (phase 1)
# The build's warning lines as amd-arc-box printed them (box/day-1023/smoke-new/driver.log, 2026-10-24: the smoke's fresh build), and the
# MPFR=1 builds' in WSL (this parcel: make divsqrt-soak MPFR=1, and SOAK_CHUNK=16384 MPFR=1 soak-chunk)
BOX_WARNINGS = ["tools/cft_resident.cpp:264:46: warning: \u2018uint32_t xrt::kernel::read_register(uint32_t) const\u2019 is deprecated: It is not r",
                "tools/cft_resident.cpp:265:48: warning: \u2018uint32_t xrt::kernel::read_register(uint32_t) const\u2019 is deprecated: It is not r",
                "tools/divsqrt_soak.c:73: warning: ignoring \u2018#pragma STDC FENV_ACCESS\u2019 [-Wunknown-pragmas]",
                "tools/clause5_soak.c:167: warning: ignoring \u2018#pragma STDC FENV_ACCESS\u2019 [-Wunknown-pragmas]"]
MPFR_BUILD_WARNING = "tools/divsqrt_soak.c:79: warning: ignoring \u2018#pragma STDC FENV_ACCESS\u2019 [-Wunknown-pragmas]"
WIDE_LOGS = (("wx-sqrt128-f32.txt", "sqrt128-f32-rne"), ("wx-recip64-f32.txt", "recip64-f32-rup"), ("wx-sqrt256-f32.txt", "sqrt256-f32-rmm"),
             ("wx-recip256-win-key.txt", "recip256-win-key-rup"), ("wx-sqrt128-win-ones.txt", "sqrt128-win-ones-rne"),
             ("wx-div128-f64hard.txt", "div128-f64hard-rtz"), ("wx-div256-f64hard-rmm.txt", "div256-f64hard-rmm"),
             ("wx-sqrt128-f64hard.txt", "sqrt128-f64hard-rdn"), ("wx-div256-hard.txt", "div256-hard-rne"),
             ("wx-div128-hard.txt", "div128-hard-rup"), ("wx-sqrt256-hard.txt", "sqrt256-hard-rmm"))
# parcel HXb (2026-10-27): the wide clause-5 modes' documents' figures (docs/CARDDAY.md; docs/studies/hx/hx_spaces.out's spaces), written out
# here and not read from the library: op -> (indices, k, the whole space's (cases, skipped), level, reach). The real tool's outputs
# (hw/card_stress_fixtures/wc-*) hold them; they hold the library. k differs by format as the tile's lanes do (2 at fp128, 1 at fp256).
DOC_WIDE_C5 = {"rint128-class": (137_344, 2, (274_688, 0), "class", "tile"), "rint256-class": (537_600, 1, (537_600, 0), "class", "tile"),
               "scaleb128-class": (317_448, 2, (634_896, 0), "class", "tile"),
               "scaleb256-class": (1_370_952, 1, (1_370_952, 0), "class", "tile"),
               "rint128-f32": (1 << 32, 1, (1 << 32, 0), "exhaustive", "tile"), "rint256-f32": (1 << 32, 1, (1 << 32, 0), "exhaustive", "tile"),
               "conv128to64-class": (1_979_424, 1, (1_979_424, 0), "class", "host"),
               "conv256to128-class": (63_208_320, 1, (63_208_320, 0), "class", "host"),
               "cvtto128-class": (91_872, 4, (367_488, 0), "class", "host"), "cvtto256-class": (205_440, 4, (821_760, 0), "class", "host"),
               "cvtfrom128-class": (50_923, 1, (50_923, 0), "class", "host"), "cvtfrom256-class": (50_923, 1, (50_923, 0), "class", "host")}
DOC_WIDE_C5_NAMES = [f"{op}-{m}" for op in DOC_WIDE_C5 for m in M5]
# parcels M4X2 and M4CAT: the thirteen routines' digests and item names, typed here from host/tools/routine_sweep.c's op grammar and the real
# `routine-sweep list` (hw/card_stress_fixtures/rs-list.txt), in the tool's order; atan2 is nine items (ATAN2_X), the others one each
# PROVENANCE of the two fixtures (parcel M4CAT, 2026-11-11): WSL cft2204 on the desktop, from a bundle clone of the branch tip just before the fixtures'
# own commit: `make -C host MPFR=1 routine-sweep` (MPFR 4.1.0, GMP 6.2.1), `python3 -B host/tools/gen_sweep_images.py --out <new dir>` (its manifest.txt
# is rs-images-manifest.txt, whose `commit` line names the commit built), `CFT_SWEEP_IMAGES=<that dir> host/routine-sweep list` (rs-list.txt); neither edited.
DOC_ROUTINE_DIGESTS = [("exp", "043b3bb5"), ("exp2", "ce1e05a9"), ("expm1", "e63ada45"), ("log", "e84c29cb"), ("log2", "c274c957"),
                       ("log1p", "38ea27d9"), ("sin", "05eb28b1"), ("cos", "98b93d46"), ("tan", "dbfd4a4e"),
                       ("atan", "d22abd22"), ("asin", "005fc862"), ("acos", "2f8ca421"), ("atan2", "a86a60d8")]
DOC_ATAN2_XS = [0x3f800000, 0xbf800000, 0x3f800001, 0x53800000, 0x7f7fffff, 0x00800000, 0x00000003, 0x3fb504f3, 0xc0490fdb]    # the lead's nine, in his order
DOC_ROUTINE_OPS = [f"{n}-f32-d{d}" for n, d in DOC_ROUTINE_DIGESTS if n != "atan2"] + [f"atan2-f32-x{x:08x}-d{DOC_ROUTINE_DIGESTS[-1][1]}" for x in DOC_ATAN2_XS]
DOC_ROUTINE_NAMES = [f"{op}-all" for op in DOC_ROUTINE_OPS]
# parcel M3X2 (2026-11-24): the pow family's 36 items, typed from docs/studies/M3-pow.md question 5 (a) (the nine x and the nine y, in the order of the lead's
# measured slices, docs/studies/m3/pw32_slice-oracle.out.txt) and from the generator's `digest` lines (rs3-images-manifest.txt, the lead's to approve), in the tool's
# order: pow's eighteen (every y at each x, then every x at each y), powr's eighteen. They are appended to the 21 and the 308 keep their places.
DOC_POW_DIGESTS = [("pow", "7043fd38"), ("powr", "8aefb175")]
DOC_POW_XS = [0x3f000000, 0x3f7fffff, 0x3f800001, 0x3fc00000, 0x40000000, 0x40400000, 0x41200000, 0x00800000, 0x7f7fffff]
DOC_POW_YS = [0xc0000000, 0xbf800000, 0xbf000000, 0x3f000000, 0x3fc00000, 0x40000000, 0x40400000, 0x35800000, 0x49800000]
DOC_POW_OPS = [f"{n}-f32-{k}{w:08x}-d{d}" for n, d in DOC_POW_DIGESTS for k, ws in (("x", DOC_POW_XS), ("y", DOC_POW_YS)) for w in ws]
DOC_POW_NAMES = [f"{op}-all" for op in DOC_POW_OPS]
DOC_NKEYED = ("pown", "rootn", "compound")                     # the three n-keyed names of routine_sweep.c: pown and rootn have 7 rows each (parcel M3NR), compound 7 (parcel M3CR, after M3F3 built it)
# parcel M3NR (2026-11-26) and M3CR (2026-11-27): the 21 rows of ROUTINE_N_DIGESTS, TYPED here (name, n, the op word's token, digest) from the generator's `digest pown-n3 <8 hex>` lines
# (gen_sweep_images.py --names pown,rootn,compound at 1111d75f, equal to parcel M3F3's report), the real tool's `list` holding the 21 on Windows (compound's n = -2^63 refused there), never read from the table they pin.
DOC_N_ROWS = [("pown", 2, "n2", "c0dbd1ed"), ("pown", -2, "nm2", "7b7e380e"), ("pown", 3, "n3", "70850195"), ("pown", -3, "nm3", "405367c2"),
              ("pown", 17, "n17", "7cf40cd5"), ("pown", 2147483647, "n2147483647", "713ef7b0"), ("pown", -9223372036854775808, "nm9223372036854775808", "4e97c4d7"),
              ("rootn", 2, "n2", "eb9c2d7d"), ("rootn", -2, "nm2", "ec791a25"), ("rootn", 3, "n3", "2fcd23e4"), ("rootn", -3, "nm3", "05c656e7"),
              ("rootn", 17, "n17", "5dc14439"), ("rootn", 2147483647, "n2147483647", "93319d6c"), ("rootn", -9223372036854775808, "nm9223372036854775808", "37a80323"),
              ("compound", 2, "n2", "30114732"), ("compound", -2, "nm2", "e6d0ef97"), ("compound", 3, "n3", "7bb31722"), ("compound", -3, "nm3", "3a1bd1e8"),
              ("compound", 17, "n17", "dea0925f"), ("compound", 2147483647, "n2147483647", "2b45a536"), ("compound", -9223372036854775808, "nm9223372036854775808", "3c98597e")]
DOC_N_OPS = [f"{nm}-f32-{tok}-d{d}" for nm, _, tok, d in DOC_N_ROWS]
DOC_N_NAMES = [f"{op}-all" for op in DOC_N_OPS]
DOC_N_LIST_ENV = ",".join(f"{nm}:{tok[1:]}:{d}" for nm, _, tok, d in DOC_N_ROWS)         # CFT_STANDIN_LIST_N's form: name:token:digest, token without its n
BASE_VARS_308 = "0cc63fa2a23102828f06fdf6e659dd8c0b69a3879715c9700d303e7a1df304dd"    # vars() of the 308, hashed, at f7a1ce95 (the base of parcel M3X2)
WIDE_C5_LOGS = (("wc-rint128-class.txt", "rint128-class-rne"), ("wc-rint256-class.txt", "rint256-class-rmm"),
                ("wc-scaleb128-class.txt", "scaleb128-class-rup"), ("wc-scaleb256-class.txt", "scaleb256-class-rdn"),
                ("wc-rint128-f32.txt", "rint128-f32-rne"), ("wc-rint256-f32.txt", "rint256-f32-rmm"),
                ("wc-conv128to64-class.txt", "conv128to64-class-rtz"), ("wc-conv256to128-class.txt", "conv256to128-class-rne"),
                ("wc-cvtto128-class.txt", "cvtto128-class-rmm"), ("wc-cvtto256-class.txt", "cvtto256-class-rdn"),
                ("wc-cvtfrom128-class.txt", "cvtfrom128-class-rup"), ("wc-cvtfrom256-class.txt", "cvtfrom256-class-rtz"))


def fake_mpfr_prefix(path: str, version: str = "4.2.2", libs=("libmpfr.a", "libgmp.a")) -> str:
    """A directory shaped as verify/build-mpfr-oracle.sh's prefix: include/mpfr.h saying `version`, and empty static libraries. Nothing
    links against it here (the dry run builds nothing, and the build test's make is a double); the driver reads its shape."""
    os.makedirs(os.path.join(path, "include"), exist_ok=True)
    os.makedirs(os.path.join(path, "lib"), exist_ok=True)
    with open(os.path.join(path, "include", "mpfr.h"), "w") as fh:
        fh.write(f'/* a stand-in */\n#define MPFR_VERSION_STRING "{version}"\n')
    for x in libs:
        open(os.path.join(path, "lib", x), "w").close()
    return path


# The format of each of the 38 ops the coverage waves had before the wide modes, as host/tools/clause5_soak.c's and divsqrt_soak.c's headers say it
# (parcel HXd), written out here and not read from the library: the operand's format, or both ends of a conversion - the number in cvtto and cvtfrom is the floating
# format, the integers the other end. The 30 wide ops' formats are READ below from divsqrt_soak.c's own table of modes (WMODES), not from their names.
DOC_FORMAT = {
    "sqrt32": "fp32", "div32": "fp32", "rint32": "fp32", "scaleb32": "fp32", "scaleb32-all": "fp32", "scaleb32-wide": "fp32", "nextup32": "fp32",
    "nextdown32": "fp32", "logb32": "fp32", "class32": "fp32", "rem32": "fp32", "div32-hard": "fp32",
    "sqrt64": "fp64", "div64": "fp64", "rint64": "fp64", "scaleb64": "fp64", "nextup64": "fp64", "nextdown64": "fp64", "logb64": "fp64", "class64": "fp64",
    "rem64": "fp64", "div64-hard": "fp64", "sqrt64-hard": "fp64", "rint64-class": "fp64", "scaleb64-class": "fp64",
    "conv32to64": "fp32 -> fp64", "conv32to64-all": "fp32 -> fp64", "conv64to32": "fp64 -> fp32", "conv64to32-class": "fp64 -> fp32",
    "cvtto32": "fp32 -> the integer targets", "cvtto32-all": "fp32 -> the integer targets", "cvtto64": "fp64 -> the integer targets",
    "cvtto64-class": "fp64 -> the integer targets",
    "cvtfrom32": "the integer sources -> fp32", "cvtfrom32-all": "the integer sources -> fp32", "cvtfrom64": "the integer sources -> fp64",
    "cvtfrom64-all": "the integer sources -> fp64", "cvtfrom64-class": "the integer sources -> fp64",
}


def wide_formats_from_c() -> dict:
    """mode -> 'fp64' | 'fp128' | 'fp256' for the wide modes, read from divsqrt_soak.c's WMODES table, in which each mode names the format it computes in
    (WF64, WF128, WF256) as its fourth field."""
    with open(os.path.join(ROOT, "host", "tools", "divsqrt_soak.c"), "r", encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    body = text[text.index("static const wmode WMODES[] = {"):]
    body = body[:body.index("};")]
    return {m.group(1): "fp" + m.group(2) for m in re.finditer(r'\{\s*"([a-z0-9-]+)",\s*WK_\w+,\s*\d+,\s*WF(\d+),\s*\d+\s*\}', body)}


def wide_c5_formats_from_c() -> dict:
    """Parcel HXb: job -> format for the clause-5 soak's twelve wide modes, read from clause5_soak.c's WJOBS table, in which each job names its kind
    (WJ_RINT, WJ_SCALEB, WJ_RINTF32, WJ_CONV, WJ_CVTTO, WJ_CVTFROM), its wide format (WF128, WF256) and a conversion's destination (WF64, WF128, or -1):
    the format it computes in, and both ends of a conversion (cvtto's other end the integer targets, cvtfrom's the integer sources), as DOC_FORMAT
    names the older ops'."""
    with open(os.path.join(ROOT, "host", "tools", "clause5_soak.c"), "r", encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    body = text[text.index("static const wjob WJOBS[] = {"):]
    body = body[:body.index("};")]
    out = {}
    for m in re.finditer(r'\{\s*"([a-z0-9-]+)",\s*WJ_(\w+),\s*WF(\d+),\s*(WF(\d+)|-1),\s*\w+\s*\}', body):
        job, kind, w, d = m.group(1), m.group(2), m.group(3), m.group(5)
        out[job] = {"CONV": f"fp{w} -> fp{d}", "CVTTO": f"fp{w} -> the integer targets",
                    "CVTFROM": f"the integer sources -> fp{w}"}.get(kind, f"fp{w}")
    return out


def format_table_checks(src: str = HERE) -> list:
    """Parcel HXd, the format of every op (hw/card_stress_lib.py, OP_FORMAT, Item.format): the table names every op of the full catalog and no other, each
    op's format is the one this file's own table gives for the 38 older ops (DOC_FORMAT, typed from the C tools' headers, not read from them) and the one
    divsqrt_soak.c's table of modes gives for the 30 wide ops (read from the file) and clause5_soak.c's WJOBS for the 12 wide clause-5 ops (read from
    that file; parcel HXb), a conversion names both ends, an op with no format is refused by name
    where an item is made of it, and none of the strings is matched by the screen the nightly page's reducer holds a published string to (_PATHY and
    _IPV4: what they match is in the last check's name), which is asked here, not copied."""
    from collections import Counter
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    wide_c = wide_formats_from_c()
    wide_c5 = wide_c5_formats_from_c()          # parcel HXb: the clause-5 soak's twelve wide modes, read from clause5_soak.c's WJOBS
    want = dict(DOC_FORMAT)
    want.update(wide_c)
    want.update(wide_c5)
    with lib_from(src) as L2:
        full = L2.sweep_items(mpfr=True)
        routine_ops = {it.op for it in full if it.tool == "routine"}         # parcels M4X2 and M4CAT: twenty-one more ops (twelve routines one op each, atan2 nine x), all fp32, checked apart below
        ops = {it.op for it in full} - routine_ops
        c("format: the C tool's table of modes gives the 30 wide ops their formats (fp64 x 2, fp128 x 14, fp256 x 14), and they are the library's wide ops",
          set(wide_c) == set(L2.WIDE_OPS) and sorted(Counter(wide_c.values()).items()) == [("fp128", 14), ("fp256", 14), ("fp64", 2)], str(sorted(Counter(wide_c.values()).items())))
        c("format: clause5_soak.c's table of its wide modes (WJOBS) gives the 12 wide clause-5 ops their formats - fp128 x 3 and fp256 x 3 (rint, "
          "scaleB and the fp32 slice through the wide rint), the narrowings fp128 -> fp64 and fp256 -> fp128, and each wide format to the integer "
          "targets and from the integer sources - and they are the library's WIDE_C5_OPS (parcel HXb)",
          set(wide_c5) == set(L2.WIDE_C5_OPS) and sorted(Counter(wide_c5.values()).items()) == sorted(
              [("fp128", 3), ("fp256", 3), ("fp128 -> fp64", 1), ("fp256 -> fp128", 1), ("fp128 -> the integer targets", 1),
               ("fp256 -> the integer targets", 1), ("the integer sources -> fp128", 1), ("the integer sources -> fp256", 1)]),
          str(sorted(Counter(wide_c5.values()).items())))
        c("format: the table names every op of the full catalog (80 ops) and no other, and the documents' table is over the same 80",
          set(L2.OP_FORMAT) - routine_ops == ops and len(ops) == 80 and set(want) == ops, f"{sorted(set(L2.OP_FORMAT) ^ ops)} {sorted(set(want) ^ ops)}")
        c("format: the routine ops (parcels M4X2, M4CAT: twelve routines one op each and atan2 at nine x, 21 op words; parcel M3X2: pow and powr at eighteen each, 36 more; parcel M3NR: pown and rootn at seven n each, 14 more; parcel M3CR: compound at seven n, 7 more) are the table's other 78 - 158 ops in all - and each is fp32, the format of the programs they run",
          set(L2.OP_FORMAT) == ops | routine_ops and len(routine_ops) == len(DOC_ROUTINE_NAMES) + len(DOC_POW_NAMES) + len(DOC_N_NAMES) == 78
          and routine_ops == {n.rsplit("-all", 1)[0] for n in DOC_ROUTINE_NAMES + DOC_POW_NAMES + DOC_N_NAMES} and all(L2.OP_FORMAT[op] == "fp32" for op in routine_ops),
          str(sorted(routine_ops)))
        want.update({op: "fp32" for op in routine_ops})
        ops = ops | routine_ops
        bad ={op: (L2.OP_FORMAT.get(op), f) for op, f in want.items() if L2.OP_FORMAT.get(op) != f}
        c("format: each op's format is the one this file's own table gives for the 38 older ops (DOC_FORMAT, typed from the C tools' headers) and the one the C "
          "tool's table of modes gives for the 30 wide ops (read from divsqrt_soak.c), and the one clause5_soak.c's WJOBS gives for the 12 wide clause-5 ops "
          "(read from that file; parcel HXb); a conversion names both ends (cvtto: fp32, fp64, fp128 or fp256 to the integer targets; cvtfrom: the integer "
          "sources to fp32, fp64, fp128 or fp256; conv: fp32 -> fp64, fp64 -> fp32, fp128 -> fp64, fp256 -> fp128), a slice, f64hard or window item the "
          "format it computes in", not bad, str(list(bad.items())[:3]))
        c("format: every item of the full catalog carries its op's format (Item.format), and the catalog uses sixteen distinct strings (ten before parcel "
          "HXb's six), so a table that said fp32 of everything would be red here", all(it.format == want.get(it.op) for it in full)
          and len({it.format for it in full}) == 16,
          f"{len({it.format for it in full})} distinct")
        c("format: the wide items' formats follow their ops: div128-hard fp128, sqrt256-f64hard fp256, sqrt64-f32 fp64, recip128-f32 fp128, "
          "recip256-win-key fp256 (an f64hard or slice item computes in the wide format, the slice named by its claim)",
          {n: it.format for n, it in {i.name: i for i in full}.items() if n in ("div128-hard-rne", "sqrt256-f64hard-rtz", "sqrt64-f32-rup", "recip128-f32-rne", "recip256-win-key-rup")}
          == {"div128-hard-rne": "fp128", "sqrt256-f64hard-rtz": "fp256", "sqrt64-f32-rup": "fp64", "recip128-f32-rne": "fp128", "recip256-win-key-rup": "fp256"})
        w5 = {"rint256-class-rne": "fp256", "scaleb128-class-rtz": "fp128", "rint128-f32-rup": "fp128", "conv256to128-class-rdn": "fp256 -> fp128",
              "cvtto128-class-rmm": "fp128 -> the integer targets", "cvtfrom256-class-rne": "the integer sources -> fp256"}
        c("format: the wide clause-5 items' formats follow their ops (parcel HXb): rint256-class fp256, scaleb128-class fp128, rint128-f32 fp128 (the slice "
          "named by its claim), conv256to128-class fp256 -> fp128, cvtto128-class fp128 -> the integer targets, cvtfrom256-class the integer sources -> fp256",
          {n: it.format for n, it in {i.name: i for i in full}.items() if n in w5} == w5)
        # an op with no format is refused by name: the reach table gets the op (an item needs a reach first), the format table does not
        L2.OP_REACH["nosuch-op"] = L2.TILE
        try:
            try:
                L2.Item("nosuch-op-rne", "divsqrt", "exhaustive", "nosuch-op", "rne")
                made = None
            except ValueError as e:
                made = str(e)
            try:
                L2.format_of("nosuch-op")
                direct = None
            except ValueError as e:
                direct = str(e)
        finally:
            del L2.OP_REACH["nosuch-op"]
        c("format: an op with no format is refused BY NAME where an item is made of it, and by format_of, naming OP_FORMAT",
          made is not None and "'nosuch-op'" in made and "OP_FORMAT" in made and direct == made, f"{made}; {direct}")
        c("format: the refusal is of the op alone: every op of the catalog still makes its items", all(L2.format_of(op) == want[op] for op in ops))
    q = subprocess.run([sys.executable, "-B", "-I", "-c",
                        "import sys, json; sys.path.insert(0, sys.argv[1]); import card_stress_lib as L, card_stress_progress as P; "
                        "print(json.dumps([sorted(f for f in set(L.OP_FORMAT.values()) if P._PATHY.search(f) or P._IPV4.search(f)), "
                        "[bool(P._PATHY.search(x) or P._IPV4.search(x)) for x in ('fp32 /srv/data/x', 'fp32 -> /usr/lib', 'fp32 10.0.0.7')]]))", src],
                       capture_output=True, text=True, timeout=120)
    try:
        offenders, controls = json.loads(q.stdout)
    except ValueError:
        offenders, controls = ["(the reducer could not be imported: %s)" % (q.stderr[-160:],)], []
    c("format: none of the formats is matched by the screen the page's reducer holds a published string to (card_stress_progress._PATHY and _IPV4: a drive "
      "letter, a UNC path, ~/ or a /word/word path, each at the start of a string or after whitespace, a quote, a bracket, = : , or ;, and a dotted IPv4 "
      "address - not a slash inside a word: 'fp32/fp64' passes it); the screen is asked here, not copied, and its controls are a /word/word path twice "
      "and an address (it can fail)", offenders == [] and controls == [True, True, True], f"{offenders} {controls}")
    return out


def wide_catalog_checks(src: str = HERE) -> list:
    """The 102 wide items in the catalog (parcel HXc): only with mpfr=True and after the 125, the documents' figures held to the real tool's
    output (hard-space, hard-count, the box's eight-slice counts), each real log of the five kinds through parse_soak with its item's rule and
    damaged every way the rule must refuse, the sabotage logs failures, the chunked tool's log, the oracle line, the claims, and the stand-in
    printing the real tool's lines from tables equal to the library's."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    index = fixture_index()
    with lib_from(src) as L2:
        raises = lambda fn: raises_in(L2, fn)               # noqa: E731
        parse_ok = lambda fn: parse_ok_in(L2, fn)           # noqa: E731
        old, full = L2.sweep_items(), L2.sweep_items(mpfr=True)
        c("wide catalog: without mpfr the catalog is the 125 items it was, none of them wide or making a claim, and with it those 125 come "
          "first, every attribute the same", len(old) == 125 and [vars(a) for a in old] == [vars(b) for b in full[:125]]
          and not any(a.mpfr or a.claim for a in old), f"{len(old)}, {len(full)}")
        # HXc's 102, the divsqrt items after the 125 - chosen by tool, not by a slice, so that a plant that changes their number is
        # caught here by the count, as before parcel HXb, and not by a KeyError; parcel HXb's 60 clause5 items follow (wide_c5_catalog_checks)
        wide = [it for it in full[125:] if it.tool == "divsqrt"]
        by = {it.name: it for it in wide}
        c("wide catalog: the 102 wide items follow, in the study's rank order (the wide hard cases, the fp64 hard cases widened, the fp32 "
          "slice at fp128 and fp256, then at fp64, the sixteen windows), the windows under rne and rup alone",
          [it.name for it in wide] == DOC_WIDE_NAMES and len(wide) == 102, str([it.name for it in wide][:4]))
        bad = []
        for it in wide:
            sp, k, whole, level = DOC_WIDE.get(it.op, (None, None, None, None))
            got = (it.kind, it.tool, it.verdict_mode, it.space, it.per_encoding, it.whole, it.level, it.reach, it.exact, it.mpfr, it.seed_index)
            want = ("exhaustive", "divsqrt", it.mode, sp, k, whole, level, "tile", level == "exhaustive", True, None)
            if got != want:
                bad.append(f"{it.name}: {got} vs {want}")
        c("wide catalog: each item has the documents' space, k, whole-space figures and level, reaches the tile, runs divsqrt-soak, is exact "
          "for the slices and windows alone (one case an index, none skipped) and takes no seed", not bad and len(wide) == 102, "; ".join(bad[:2]))
        c("wide catalog: OP_REACH says tile of each of the 30 modes and names no op the MPFR catalog does not use; PER_ENCODING is 1 for the "
          "22 slice and window modes", all(L2.OP_REACH.get(op) == L2.TILE for op in DOC_WIDE) and set(L2.OP_REACH) == {i.op for i in full}
          and all(L2.PER_ENCODING.get(op) == 1 for op, v in DOC_WIDE.items() if v[3] == "exhaustive"))
        badc = []
        for it in wide:
            fmt = "fp" + re.match(r"[a-z]+(\d+)-", it.op).group(1)
            want = ([f"every fp32 input, widened exactly to {fmt}", "(L1 over the fp32 slice)"] if it.op.endswith("-f32") else
                    ["low 32 fraction bits", f"through the {fmt}", "(L1 over the window)"] if "-win-" in it.op else
                    ["the fp64 hard cases", f"widened exactly to {fmt}", "(hard)"] if it.op.endswith("f64hard") else
                    [f"the {fmt}", "own hard cases", f"{it.space:,} indices", "(hard)"])
            if not (isinstance(it.claim, str) and all(w in it.claim for w in want) and it.claim.endswith(f", under {it.mode}")
                    and "swept" not in it.claim):
                badc.append(f"{it.name}: {it.claim!r}")
        c("wide catalog: each item's claim names its space and its level, under its attribute, and never says 'swept' (Logan's answer 3)",
          not badc, "; ".join(badc[:2]))
        # the documents' figures, held to the real tool's own output
        spaces = {m.group(1): (int(m.group(3)), int(m.group(2)))
                  for m in re.finditer(r"^(\S+) k=(\d+) total=(\d+)$", fixture("wx-hard-space.txt"), re.M)}
        c("wide catalog: `hard-space` of every wide mode (the real tool's log) gives the documents' indices and k, and they are the catalog's",
          spaces == {op: v[:2] for op, v in DOC_WIDE.items()} and all((it.space, it.per_encoding) == spaces.get(it.op) for it in wide),
          str(sorted(set(spaces) ^ set(DOC_WIDE))[:4]))
        for nm, op in (("wx-count-sqrt128-hard.txt", "sqrt128-hard"), ("wx-count-sqrt256-hard.txt", "sqrt256-hard"),
                       ("wx-count-sqrt128-f64hard.txt", "sqrt128-f64hard"), ("wx-count-div128-f64hard.txt", "div128-f64hard"),
                       ("wx-count-sqrt128-f32.txt", "sqrt128-f32"), ("wx-count-recip256-win-alt.txt", "recip256-win-alt")):
            tot = re.search(r"^total (\d+) (\d+) (\d+)$", fixture(nm), re.M)
            got = tuple(int(x) for x in tot.groups()) if tot else None
            c(f"wide catalog: `hard-count` of {op}'s whole space (the real tool's log, {index.get(nm, (0, '?'))[1][-60:]}) is the documents' "
              f"and the catalog's whole-space figures", got == (DOC_WIDE[op][0],) + DOC_WIDE[op][2]
              and all(it.whole == got[1:] for it in wide if it.op == op), f"{got}")
        for m in ("div128-hard", "div256-hard"):
            t = fixture(f"wx-box-count-{m}.txt")
            cuts = [(int(a), int(b)) for a, b in re.findall(rf"^# host/divsqrt-soak hard-count {m} (\d+) (\d+)$", t, re.M)]
            tots = [tuple(int(x) for x in g) for g in re.findall(r"^total (\d+) (\d+) (\d+)$", t, re.M)]
            n = DOC_WIDE[m][0]
            c(f"wide catalog: the box's `hard-count` of {m} over eight slices (the lead's run, held to the box's sums) tiles [0, {n:,}) and adds "
              f"up to the documents' and the catalog's whole-space cases and skipped slots, each slice's indices its own",
              len(cuts) == len(tots) == 8 and cuts[0][0] == 0 and cuts[-1][1] == n and all(a[1] == b[0] for a, b in zip(cuts, cuts[1:]))
              and all(t3[0] == b - a for t3, (a, b) in zip(tots, cuts)) and (sum(x[0] for x in tots),) + tuple(sum(x[i] for x in tots) for i in (1, 2))
              == (n,) + DOC_WIDE[m][2] and by[f"{m}-rne"].whole == DOC_WIDE[m][2], f"{len(cuts)} slices, {tots[:1]}")
        # the real logs, each through its item's own rule
        standin = os.path.join(src, "card_stress_standin.py")

        def norm(text):
            return re.sub(r"MPFR \S+ with GMP \S+", "MPFR V with GMP G", text)
        for nm, iname in WIDE_LOGS:
            it, t = by[iname], fixture(nm)
            op, lo, hi, mode = fixture_job(index, nm)
            m = SOAK_EXH_LINE.search(t)
            exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)
            if m is None or cover is None:
                c(f"wide {nm}: a verdict line with its encodings clause, and a cover rule for {iname}", False)
                continue
            cases, enc, skp = int(m.group(3)), int(m.group(6)), int(m.group(7))
            v, why = parse_ok(lambda: L2.parse_soak(t, index[nm][0], it.op, it.verdict_mode, None, exp, cover, cpu=True))
            c(f"wide {nm}: made by {iname}'s command line; passes with the log's own counts, E the slice's {hi - lo:,} indices and cases + "
              f"skipped k x E (k = {it.per_encoding})" + ("; exactly one case an index, none skipped" if it.exact else "; no fixed case count"),
              (op, mode) == (it.op, it.mode) and v is not None and v.ok and enc == hi - lo and cases + skp == it.per_encoding * enc
              and v.counts == {"cases": cases, "value_mismatches": 0, "flag_mismatches": 0, "encodings": enc, "skipped": skp}
              and ((exp == cases and skp == 0) if it.exact else exp is None), why)
            line = m.group(0)
            for what, dmg in (("its encodings clause removed", line.replace(f", {enc} encodings, {skp} skipped", "")),
                              ("one index fewer printed", line.replace(f", {enc} encodings,", f", {enc - 1} encodings,")),
                              ("one case more printed", line.replace(f": {cases} cases,", f": {cases + 1} cases,"))):
                c(f"wide {nm}: the log with {what} is refused",
                  raises(lambda dmg=dmg: L2.parse_soak(t.replace(line, dmg), 0, it.op, it.verdict_mode, None, exp, cover, cpu=True)))
            p = subprocess.run([sys.executable, standin, "soak", "--", "host/divsqrt-soak", op, str(lo), str(hi), mode],
                               capture_output=True, text=True, timeout=60)
            sm = SOAK_EXH_LINE.search(p.stdout)
            lad = [ln for ln in t.splitlines() if ln.startswith("  ladder: ")]
            ora = [ln for ln in t.splitlines() if ln.startswith("oracle: ")]
            c(f"wide {nm}: the dry-run stand-in prints the real tool's oracle line (but the versions) and ladder line, and its verdict line "
              + ("whole" if it.exact else "for these indices, with cases + skipped the real tool's"),
              sm is not None and sm.group(1, 2, 4, 5, 6) == m.group(1, 2, 4, 5, 6)
              and (sm.group(0) == line if it.exact else int(sm.group(3)) + int(sm.group(7)) == cases + skp)
              and [norm(x) for x in p.stderr.splitlines() if x.startswith("oracle: ")] == [norm(x) for x in ora] and len(ora) == 1
              and ([x for x in p.stdout.splitlines() if x.startswith("  ladder: ")] == lad if it.exact else
                   len([x for x in p.stdout.splitlines() if x.startswith("  ladder: ")]) == len(lad)),
              f"{sm.group(0) if sm else p.stdout[-160:]} | {line}")
        for nm, iname, ladder in (("wx-sqrt128-f32-sab.txt", "sqrt128-f32-rne", False), ("wx-sqrt128-f32-sab2.txt", "sqrt128-f32-rne", True),
                                  ("wx-div128-hard-sab.txt", "div128-hard-rmm", False)):
            it, t = by[iname], fixture(nm)
            op, lo, hi, mode = fixture_job(index, nm)
            exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)
            v, why = parse_ok(lambda: L2.parse_soak(t, index[nm][0], it.op, it.verdict_mode, None, exp, cover, cpu=True))
            dis = v.extra["disagreements"] if v is not None else []
            c(f"wide {nm}: the mode's own negative control ({'the CPU narrow result flipped: the ladder' if ladder else 'the library result flipped'}"
              f" names it), a real failing log, is a failure with its counts and operands, and with exit status 0 it is refused",
              v is not None and not v.ok and v.counts["value_mismatches"] > 0 and v.counts["encodings"] == hi - lo and len(dis) >= 3
              and all(re.search(r"a=0x[0-9a-f]+", x) for x in dis) and all((" ladder " in x) == ladder for x in dis)
              and raises(lambda: L2.parse_soak(t, 0, it.op, it.verdict_mode, None, exp, cover, cpu=True)), why)
        nm = "wx-chunk-sqrt128-f32-c16384.txt"
        it, t = by["sqrt128-f32-rne"], fixture(nm)
        op, lo, hi, mode = fixture_job(index, nm)
        v, why = parse_ok(lambda: L2.parse_soak(t, 0, op, mode, None, it.expected_cases(lo, hi), it.cover_spec(lo, hi), cpu=True, chunk=16384))
        c("wide: the chunked MPFR=1 tool's real log passes at its pass size (16384, said on its stderr line) and is refused as a default job's",
          v is not None and v.ok and v.extra.get("batch") == v.extra.get("chunk") == 16384
          and raises(lambda: L2.parse_soak(t, 0, op, mode, None, it.expected_cases(lo, hi), it.cover_spec(lo, hi), cpu=True)), why)
        mp = [n for n, _i in WIDE_LOGS if not n.startswith(("wx-recip64", "wx-sqrt64"))]
        c("wide: the oracle line of every fp128 and fp256 log reads MPFR and GMP's versions (4.1.0 and 6.2.1: WSL's system MPFR, which made "
          "these logs), and an fp64 log has none (its oracle is the CPU's double)",
          all((L2.SOAK_ORACLE_MPFR.search(fixture(n)) or re.match("", "")).groups() == ("4.1.0", "6.2.1") for n in mp)
          and L2.SOAK_ORACLE_MPFR.search(fixture("wx-recip64-f32.txt")) is None)
        import importlib.util
        spec = importlib.util.spec_from_file_location("card_stress_standin_wide", standin)
        st = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(st)
        cuts = [0, 1, 777, 65536, 1 << 20, 3_000_001, 4_456_447, 21_496_240, 200_000_001]
        c("wide: the stand-in's tables are the library's (the eight hard spaces' indices, k and skipped slots; one case an index for the "
          "other 22), and its skips spread over any partition of a hard space add up to the whole space's exactly",
          set(st.WIDE) == set(DOC_WIDE) and all(st.IDX[op] == (v[0], v[1], v[2][1]) for op, v in DOC_WIDE.items() if v[3] == "hard")
          and all(st.EXH_PER.get(op) == 1 for op, v in DOC_WIDE.items() if v[3] == "exhaustive")
          and all(sum(st.idx_skipped(op, "rne", a, b) for a, b in zip(cs, cs[1:])) == v[2][1]
                  for op, v in DOC_WIDE.items() if v[3] == "hard" for cs in [[x for x in cuts if x < v[0]] + [v[0]]]))
    q = subprocess.run([sys.executable, "-B", "-I", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import card_stress_progress as P; "
                        "print(len([n for n in sys.argv[2].split(',') if n in P._CAT]))", src, ",".join(DOC_WIDE_NAMES)],
                       capture_output=True, text=True, timeout=120)
    c("wide: the nightly page's catalog knows every wide item, so a night that names one does not list it as unknown to the catalog",
      q.returncode == 0 and q.stdout.strip() == str(len(DOC_WIDE_NAMES)), (q.stdout + q.stderr)[-200:])
    return out


def wide_c5_catalog_checks(src: str = HERE) -> list:
    """Parcel HXb's 60 wide clause-5 items: after the 227 (HXc's 102 still the divsqrt items after the 125), the documents' figures held to the
    real tool's output (`dump <mode> size`, whole-space runs), each real log of the twelve modes through parse_soak with its item's rule and
    damaged every way the rule must refuse, the sabotage logs failures, the chunked tool's log, the oracle lines, the claims, the stand-in's
    tables and lines, the build's warning lines all known, and the nightly page's catalog."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    index = fixture_index()
    standin = os.path.join(src, "card_stress_standin.py")
    with lib_from(src) as L2:
        raises = lambda fn: raises_in(L2, fn)               # noqa: E731
        parse_ok = lambda fn: parse_ok_in(L2, fn)           # noqa: E731
        full = L2.sweep_items(mpfr=True)
        c5 = [it for it in full[125:] if it.tool == "clause5"]          # chosen by tool; their place is the next check's
        by = {it.name: it for it in c5}
        c("wide c5 catalog: the 60 wide clause-5 items follow the 227 - the 125 and HXc's 102, every one a divsqrt item - in the study's order "
          "(rank 3: the class modes of rint and scaleB; rank 5: the fp32 slice through the wide rint; then the wide conversions), each under "
          "all five attributes (parcel M4X2: the 287 are the first 287 of the catalog, the routine items follow them; the routine group's own count is "
          "its catalog check)", len(full) == 287 + len(DOC_ROUTINE_NAMES) + len(DOC_POW_NAMES) + len(DOC_N_NAMES) and [it.name for it in full[227:287]] == DOC_WIDE_C5_NAMES
          and [it.name for it in full[125:227]] == DOC_WIDE_NAMES and all(it.tool == "divsqrt" for it in full[125:227]),
          f"{len(full)}: {[it.name for it in full[227:]][:3]}")
        bad = []
        for it in c5:
            sp, k, whole, level, reach = DOC_WIDE_C5.get(it.op, (None,) * 5)
            got = (it.kind, it.tool, it.verdict_mode, it.space, it.per_encoding, it.whole, it.level, it.reach, it.exact, it.mpfr, it.seed_index)
            want = ("exhaustive", "clause5", it.mode, sp, k, whole, level, reach, True, True, None)
            if got != want:
                bad.append(f"{it.name}: {got} vs {want}")
        c("wide c5 catalog: each item has the documents' space, k, whole-space figures (k x the indices, none skipped) and level, the reach of "
          "its operation (rint and scaleB tile, the conversions host), runs clause5-soak, is exact and takes no seed", not bad and len(c5) == 60,
          "; ".join(bad[:2]))
        r64 = next(it for it in full if it.name == "rint64-class-rne")
        c("wide c5 catalog: k is the tile's lanes at each format - rint128-class 2, rint256-class 1, scaleb128-class 2, scaleb256-class 1 - "
          "where rint64-class's is fp64's 4, and cvtto's the four targets",
          (by["rint128-class-rne"].per_encoding, by["rint256-class-rne"].per_encoding, by["scaleb128-class-rne"].per_encoding,
           by["scaleb256-class-rne"].per_encoding, r64.per_encoding, by["cvtto256-class-rmm"].per_encoding) == (2, 1, 2, 1, 4, 4))
        c("wide c5 catalog: OP_REACH says tile of rint and scaleB's six modes and host of the six conversions; PER_ENCODING is 1 for the two "
          "-f32 modes", all(L2.OP_REACH.get(op) == v[4] for op, v in DOC_WIDE_C5.items())
          and all(L2.PER_ENCODING.get(op) == 1 for op in ("rint128-f32", "rint256-f32")))
        badc = []
        for it in c5:
            fmt = "fp" + re.search(r"(128|256)", it.op).group(1)
            want = ([f"every fp32 input, widened exactly to {fmt}", "the CPU's fp32 rint", "(an exact identity; L1 over the fp32 slice)"]
                    if it.op.endswith("-f32") else [f"({it.op}'s {it.space:,} indices)", "against MPFR", "(L2, PLAUSIBLE)"]
                    + (["an exact conversion"] if it.op.startswith("cvtfrom") else ["every class of dropped bits"] if not
                       it.op.startswith("scaleb") else ["subnormal strips"])
                    + ([f"each case in each of {fmt}'s {it.per_encoding} lane"] if it.reach == "tile" else []))
            if not (isinstance(it.claim, str) and all(w in it.claim for w in want) and it.claim.endswith(f", under {it.mode}")
                    and "swept" not in it.claim):
                badc.append(f"{it.name}: {it.claim!r}")
        c("wide c5 catalog: each item's claim names its space, its level and its oracle, under its attribute, never 'swept'; a cvtfrom claim "
          "says an exact conversion, not every class of dropped bits", not badc, "; ".join(badc[:2]))
        sizes = {m.group(1): int(m.group(2)) for m in re.finditer(r"^(\S+) (\d+)$", fixture("wc-dump-size.txt"), re.M)}
        c("wide c5 catalog: `dump <mode> size` of each of the twelve modes (the real tool's log) gives the documents' indices, and they are "
          "the catalog's", sizes == {op: v[0] for op, v in DOC_WIDE_C5.items()} and all(it.space == sizes.get(it.op) for it in c5),
          str(sorted(set(sizes) ^ set(DOC_WIDE_C5))[:4]))

        def norm(text):
            return re.sub(r"MPFR \S+ with GMP \S+", "MPFR V with GMP G", text)
        for nm, iname in WIDE_C5_LOGS:
            it, t = by[iname], fixture(nm)
            op, lo, hi, mode = fixture_job(index, nm)
            m = SOAK_EXH_LINE.search(t)
            exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)
            if m is None or cover is None:
                c(f"wide c5 {nm}: a verdict line with its encodings clause, and a cover rule for {iname}", False)
                continue
            cases, enc, skp = int(m.group(3)), int(m.group(6)), int(m.group(7))
            v, why = parse_ok(lambda: L2.parse_soak(t, index[nm][0], it.op, it.verdict_mode, None, exp, cover, cpu=True))
            c(f"wide c5 {nm}: made by {iname}'s command line; passes with exactly {it.per_encoding} case(s) an index, E the slice's {hi - lo:,} "
              f"indices, none skipped" + (" - the whole space" if (lo, hi) == (0, it.space) else ""),
              (op, mode) == (it.op, it.mode) and v is not None and v.ok and enc == hi - lo and cases == it.per_encoding * enc == exp
              and skp == 0, why)
            line = m.group(0)
            for what, dmg in (("its encodings clause removed", line.replace(f", {enc} encodings, {skp} skipped", "")),
                              ("one index fewer printed", line.replace(f", {enc} encodings,", f", {enc - 1} encodings,")),
                              ("one case fewer printed", line.replace(f": {cases} cases,", f": {cases - 1} cases,"))):
                c(f"wide c5 {nm}: the log with {what} is refused",
                  raises(lambda dmg=dmg: L2.parse_soak(t.replace(line, dmg), 0, it.op, it.verdict_mode, None, exp, cover, cpu=True)))
            p = subprocess.run([sys.executable, standin, "soak", "--", "host/clause5-soak", op, str(lo), str(hi), mode],
                               capture_output=True, text=True, timeout=60)
            sm = SOAK_EXH_LINE.search(p.stdout)
            ora = [ln for ln in t.splitlines() if ln.startswith("oracle: ")]
            c(f"wide c5 {nm}: the dry-run stand-in prints the real tool's verdict line and its oracle line (but the versions)",
              sm is not None and sm.group(0) == line and len(ora) == 1
              and [norm(x) for x in p.stderr.splitlines() if x.startswith("oracle: ")] == [norm(x) for x in ora],
              f"{sm.group(0) if sm else p.stdout[-160:]} | {line} | {p.stderr[-160:]}")
        for nm, iname in (("wc-rint128-class-sab.txt", "rint128-class-rne"), ("wc-cvtto256-class-sab.txt", "cvtto256-class-rmm"),
                          ("wc-rint256-f32-sab.txt", "rint256-f32-rne")):
            it, t = by[iname], fixture(nm)
            op, lo, hi, mode = fixture_job(index, nm)
            exp, cover = it.expected_cases(lo, hi), it.cover_spec(lo, hi)
            v, why = parse_ok(lambda: L2.parse_soak(t, index[nm][0], it.op, it.verdict_mode, None, exp, cover, cpu=True))
            dis = v.extra["disagreements"] if v is not None else []
            c(f"wide c5 {nm}: the mode's own negative control (the library's first result of a call flipped), a real failing log, is a failure "
              f"with its counts and operands named, and with exit status 0 it is refused",
              v is not None and not v.ok and v.counts["value_mismatches"] > 0 and v.counts["encodings"] == hi - lo and len(dis) >= 2
              and all(re.search(r"a=0x[0-9a-f]+", x) for x in dis)
              and raises(lambda: L2.parse_soak(t, 0, it.op, it.verdict_mode, None, exp, cover, cpu=True)), why)
        nm = "wc-chunk-rint128-class-c16384.txt"
        it, t = by["rint128-class-rne"], fixture(nm)
        op, lo, hi, mode = fixture_job(index, nm)
        v, why = parse_ok(lambda: L2.parse_soak(t, 0, op, mode, None, it.expected_cases(lo, hi), it.cover_spec(lo, hi), cpu=True, chunk=16384))
        c("wide c5: the chunked MPFR=1 clause5-soak's real log passes at its pass size (16384, said on its stderr line; a class case still alone "
          "in each lane) and is refused as a default job's", v is not None and v.ok and v.extra.get("batch") == v.extra.get("chunk") == 16384
          and raises(lambda: L2.parse_soak(t, 0, op, mode, None, it.expected_cases(lo, hi), it.cover_spec(lo, hi), cpu=True)), why)
        cls_logs = [n for n, _i in WIDE_C5_LOGS if "-f32" not in n]
        c("wide c5: the oracle line of every class log reads MPFR and GMP's versions (4.1.0 and 6.2.1: WSL's system MPFR, which made these "
          "logs), and a -f32 log names the CPU's fp32 rint and no MPFR",
          all((L2.SOAK_ORACLE_MPFR.search(fixture(n)) or re.match("", "")).groups() == ("4.1.0", "6.2.1") for n in cls_logs)
          and all(L2.SOAK_ORACLE_MPFR.search(fixture(n)) is None and "oracle: the CPU's float, rint32's" in fixture(n)
                  for n in ("wc-rint128-f32.txt", "wc-rint256-f32.txt")))
        import importlib.util
        spec = importlib.util.spec_from_file_location("card_stress_standin_wide_c5", standin)
        st = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(st)
        c("wide c5: the stand-in's tables are the library's (the ten class spaces' indices and k, none skipped; one case an encoding for the "
          "two -f32 modes) and it names the twelve modes as the clause-5 soak's wide ones",
          set(st.WIDE_C5) == set(DOC_WIDE_C5) and all(st.IDX[op] == (v[0], v[1], 0) for op, v in DOC_WIDE_C5.items() if v[3] == "class")
          and all(st.EXH_PER.get(op) == 1 for op, v in DOC_WIDE_C5.items() if v[3] == "exhaustive"))
    with driver_from(src) as (mod, d0, L3):
        lines = [ln for ln in fixture("wc-build-warnings.txt").splitlines() if not ln.startswith("#")]
        makes = [lines[:2], lines[2:]]
        sorted_ = [mod.sort_warnings(x) for x in makes]
        c("wide c5: the warning lines of the driver's make line under MPFR=1 and of its soak-chunk make (the real logs) are the two soaks' "
          "FENV_ACCESS pragma lines, known, none new: the wide clause-5 modes add no warning line",
          len(lines) == 4 and all(len(x) == 2 for x in makes) and all(new == [] and len(known) == 2 for known, new in sorted_), str(sorted_))
    q = subprocess.run([sys.executable, "-B", "-I", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import card_stress_progress as P; "
                        "print(len([n for n in sys.argv[2].split(',') if n in P._CAT]))", src, ",".join(DOC_WIDE_C5_NAMES)],
                       capture_output=True, text=True, timeout=120)
    c("wide c5: the nightly page's catalog knows every wide clause-5 item", q.returncode == 0 and q.stdout.strip() == "60",
      (q.stdout + q.stderr)[-200:])
    return out


def wide_driver_checks(env: Env, src: str = HERE) -> list:
    """The driver's side, in-process: --mpfr-prefix held to the pin at the command line (each refusal by name), a wide item named without
    it accepted for the run to refuse, the make words, the warnings' sorting on the box's real lines, and the plans for the wide items."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    tmp = tempfile.mkdtemp(prefix="cs-hxc-")
    try:
        good = fake_mpfr_prefix(os.path.join(tmp, "pin"))
        with driver_from(src) as (mod, d0, L2):
            base = ["--dry-run", "--out", os.path.join(tmp, "o"), "--root", ROOT]
            pin = re.search(r"^MPFR_V=(\S+)$", open(os.path.join(ROOT, "verify", "build-mpfr-oracle.sh"), encoding="utf-8").read(), re.M)
            c("wide driver: the pin is verify/build-mpfr-oracle.sh's MPFR_V, read from the checkout (4.2.2)",
              pin is not None and mod.mpfr_pin(ROOT) == pin.group(1) == "4.2.2", str(mod.mpfr_pin(ROOT)))
            refusals = {}
            for what, path in (("not a directory", os.path.join(tmp, "nosuch")),
                               ("no include/mpfr.h", fake_mpfr_prefix(os.path.join(tmp, "nohdr"))),
                               ("another version", fake_mpfr_prefix(os.path.join(tmp, "v421"), "4.2.1")),
                               ("no static libgmp.a", fake_mpfr_prefix(os.path.join(tmp, "nogmp"), libs=("libmpfr.a",)))):
                if what == "no include/mpfr.h":
                    os.remove(os.path.join(path, "include", "mpfr.h"))
                refusals[what] = parse_refusal(mod, base + ["--mpfr-prefix", path])
            words = {"not a directory": "is not a directory", "no include/mpfr.h": "cannot be read", "another version": "is MPFR 4.2.1, and the pin is 4.2.2",
                     "no static libgmp.a": "no libgmp.a"}
            c("wide driver: --mpfr-prefix is refused at the command line, by name, for a directory that is not there, one with no mpfr.h, one "
              "whose mpfr.h is another version than the pin, and one without the pin's static libgmp.a",
              all(r is not None and "--mpfr-prefix" in r and "refused" in r and words[w] in r for w, r in refusals.items()),
              "; ".join(f"{w}: {(r or 'ACCEPTED')[-100:]}" for w, r in refusals.items()))
            a = mod.parse_args(base + ["--mpfr-prefix", good, "--sweep-items", "div128-hard-rne,sqrt32-rne"])
            c("wide driver: the pinned prefix is accepted and made absolute; a wide item named by --sweep-items is accepted with it and without "
              "it (the run refuses it, by name), and a name that is no item is still refused",
              a.mpfr_prefix == os.path.abspath(good) and parse_refusal(mod, base + ["--sweep-items", "div128-hard-rne,recip64-f32-rup"]) is None
              and "not an item" in (parse_refusal(mod, base + ["--sweep-items", "div128-hard-rnf"]) or ""))
            known, new = mod.sort_warnings(BOX_WARNINGS)
            k2, n2 = mod.sort_warnings(BOX_WARNINGS + [MPFR_BUILD_WARNING, "tools/x.c:9:1: warning: unused variable 'y'", BOX_WARNINGS[0]])
            c("wide driver: the build's warnings are sorted - the box's four of a fresh build (the two deprecated read_register calls, the two "
              "soaks' FENV_ACCESS pragma) and the MPFR=1 build's pragma line known; a line no pattern takes, and a pattern past its count (a "
              "third read_register, a second divsqrt pragma), new",
              known == BOX_WARNINGS and new == [] and mod.sort_warnings([MPFR_BUILD_WARNING]) == ([MPFR_BUILD_WARNING], [])
              and k2 == BOX_WARNINGS and n2 == [MPFR_BUILD_WARNING, "tools/x.c:9:1: warning: unused variable 'y'", BOX_WARNINGS[0]], str(n2))
            c("wide driver: without --mpfr-prefix the make lines gain nothing and the catalog has no wide item",
              d0.mpfr_flags() == [] and not any(it.mpfr for it in d0.catalog()) and len(d0.catalog()) == 125)
        with driver_from(src, ["--mpfr-prefix", good]) as (mod, d, L2):
            d.items = d.catalog()
            q = mod.Image("quad", "/box/quad.xclbin", 4, "u50-rev8-quad", None)
            c("wide driver: with it the make lines gain MPFR=1 MPFR_PREFIX=<the prefix> and the catalog the 102 wide items after the 125, "
              "and parcel HXb's 60 wide clause-5 items after those",
              d.mpfr_flags() == ["MPFR=1", f"MPFR_PREFIX={os.path.abspath(good)}"] and len(d.items) == 287 + len(DOC_ROUTINE_NAMES) + len(DOC_POW_NAMES) + len(DOC_N_NAMES)
              and [it.name for it in d.items[125:227]] == DOC_WIDE_NAMES and [it.name for it in d.items[227:287]] == DOC_WIDE_C5_NAMES
              and [it.name for it in d.items[287:]] == DOC_ROUTINE_NAMES + DOC_POW_NAMES + DOC_N_NAMES)       # parcel M4X2: the routine items after the 287; parcel M3X2: the pow family's 36 after them; parcel M3NR: the 14 n-keyed
            j = d.plan_wave(q, 3600, 1, ["div256-hard-rtz"])[0]
            b = d.soak_binary(j["item"])
            c("wide plan: div256-hard-rtz's first slice is `divsqrt-soak div256-hard 0 2^20 rtz`, four checks an index, no fixed case count, "
              "reach tile", j["argv"] == [b, "div256-hard", "0", str(1 << 20), "rtz"] and j["cover"] == {"encodings": 1 << 20, "per_encoding": 4}
              and j["expected"] is None and j["sweep"]["reach"] == "tile" and b.replace("\\", "/").endswith("host/divsqrt-soak"), str(j["argv"]))
            d.intervals["div256-hard-rtz"] = [(0, 293_864_352 - 77)]
            j = d.plan_wave(q, 3600, 1, ["div256-hard-rtz"])[0]
            c("wide plan: its last slice ends exactly at its space's end, 293,864,352", (j["lo"], j["hi"]) == (293_864_352 - 77, 293_864_352))
            j = d.plan_wave(q, 3600, 1, ["sqrt128-win-ones-rup"])[0]
            c("wide plan: a window item's slice expects exactly its indices as cases, one check an index",
              j["expected"] == j["units"] == j["hi"] - j["lo"] and j["cover"] == {"encodings": j["units"], "per_encoding": 1})
            c("wide plan: the host pool never plans a wide item (they all reach the tile)",
              d.plan_wave(d.cpu, 3600, 1, ["sqrt64-f32-rne"], L2.HOST) == [])
        with driver_from(src) as (mod, d, L2):
            d.items = d.catalog()
            q = mod.Image("quad", "/box/quad.xclbin", 4, "u50-rev8-quad", None)
            c("wide plan: without --mpfr-prefix a wide item is never planned (it is not in the run's catalog)",
              d.plan_wave(q, 3600, 1, ["div256-hard-rtz"]) == [] and d.pick_item({}, set(), "sqrt64-f32-rne", L2.TILE) is None)
    except Exception as e:                      # a driver that cannot be driven this way is a red check, not a crash
        c("wide driver: the driver could be driven in-process", False, repr(e))
    finally:
        rmtree_force(tmp)
    return out


WIDE_SERVED = ["div128-f64hard-rtz", "sqrt128-hard-rmm", "sqrt64-f32-rup", "recip256-win-key-rne"]


def scn_wide_items(env: Env, src: str = HERE) -> list:
    """The wide items served by the driver against the stand-in, with --mpfr-prefix: one of each kind on the quad's four tiles, each to the
    end of its own space, every slice held to its indices and k x E, the whole-space check once each, run_start and settings.json naming
    the prefix and the pin, and the report counting each over its own space and stating its claim by space and level."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    pfx = fake_mpfr_prefix(os.path.join(env.tmp, "wide-pin"))
    sp = {n: DOC_WIDE[n.rsplit("-", 1)[0]][0] for n in WIDE_SERVED}
    r = start_driver(env, "wideitems", ["--until", until(300), "--mpfr-prefix", pfx, "--sweep-items", ",".join(WIDE_SERVED)] + SWEEP_ALL_BASE,
                     src=src, to_file=True)

    def complete():
        iv = L.sweep_coverage(r.recs)[0]
        return all(iv.get(n) and L.first_gap(iv[n], sp[n]) is None for n in WIDE_SERVED)

    done = wait_for(complete, 240, 0.5)
    stop_run(r)
    r.finish(90)
    legs = r.legs(kind="sweep")
    c("wide items: the four were each served to the end of their own space, every slice passed, and the run stopped on STOP",
      done and r.rc == 0 and bool(legs) and all(x["status"] == "pass" for x in legs), f"done {done}, rc {r.rc}, {sorted({x['status'] for x in legs})}")
    for n in WIDE_SERVED:
        mine = sorted((x for x in legs if x["sweep"]["item"] == n), key=lambda x: x["sweep"]["lo"])
        k = DOC_WIDE[n.rsplit("-", 1)[0]][1]
        c(f"wide items {n}: its slices tile [0, {sp[n]:,}) once, each slice's verdict covering its indices with {k} check(s) an index, on the "
          f"quad (reach tile), held to what the record says",
          bool(mine) and mine[0]["sweep"]["lo"] == 0 and mine[-1]["sweep"]["hi"] == sp[n]
          and all(a["sweep"]["hi"] == b["sweep"]["lo"] for a, b in zip(mine, mine[1:]))
          and all(dg(x, "counts", "encodings") == x["sweep"]["hi"] - x["sweep"]["lo"] == dg(x, "sweep", "expected_encodings")
                  and (dg(x, "counts", "cases") or 0) + (dg(x, "counts", "skipped") or 0) == k * dg(x, "counts", "encodings")
                  and (x["image"], x["sweep"]["reach"]) == ("quad", "tile") for x in mine), f"{len(mine)} slices")
    ev = r.events("whole_space_ok")
    c("wide items: the whole-space check ran once for each and found its slices adding up to the whole space's cases and skipped slots",
      sorted(e["item"] for e in ev) == sorted(WIDE_SERVED) and not r.events("whole_space_mismatch"), str([e["item"] for e in ev]))
    st = r.recs[0] if r.recs else {}
    sj = json.loads(read_bytes(os.path.join(r.out, "settings.json")) or b"{}")
    c("wide items: run_start's settings name the prefix and the pin (4.2.2), and settings.json the prefix",
      dg(st, "settings", "mpfr") == {"prefix": os.path.abspath(pfx), "pin": "4.2.2"} and sj.get("mpfr_prefix") == os.path.abspath(pfx),
      str(dg(st, "settings", "mpfr")))
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), r.out, "--no-write"], capture_output=True,
                       text=True, timeout=120)
    t = p.stdout
    claims = ["    div128-f64hard (rtz): the fp64 hard cases of the division (div64-hard's 289,685,696 indices), widened exactly to fp128",
              "    sqrt128-hard (rmm): the fp128 square root's own hard cases", "    sqrt64-f32 (rup): every fp32 input, widened exactly to fp64",
              "    recip256-win-key (rne): every pattern of the low 32 fraction bits of x = 1.H L in [1, 2) under H = a keyed draw"]
    wf = {"div128-f64hard-rtz": "fp128", "sqrt128-hard-rmm": "fp128", "sqrt64-f32-rup": "fp64", "recip256-win-key-rne": "fp256"}
    c("wide items: the report names each item's format in the last column of its row (div128-f64hard fp128, sqrt64-f32 fp64, recip256-win-key fp256) and totals "
      "the wide group on a line of its own, the run having served wide items alone",
      p.returncode == 0 and all(re.search(rf"^  {re.escape(n)}(?: \[[\d,]+ indices\])?\s+\d+.*\s+tile\s+{f}$", p.stdout, re.M) for n, f in wf.items())
      and f"  group wide: 4 exhaustive item(s) seen; covered {sum(sp.values())} of {sum(sp.values())} encodings (100.000%); fully covered 4 of 4" in p.stdout
      and "  group base" not in p.stdout, p.stdout[p.stdout.find("exhaustive items"):][:1200])
    c("wide items: the report counts each over its own space (div128-f64hard-rtz [289,685,696 indices] at 100%), the tile's total from "
      "those spaces, and states each mode's claim by space and level under the sweep table",
      p.returncode == 0 and re.search(r"^  div128-f64hard-rtz \[289,685,696 indices\]\s+\d+\s+812489184\s+289685696\s+100\.000%", t, re.M)
      and re.search(r"^  sqrt64-f32-rup\s+\d+\s+4294967296\s+4294967296\s+100\.000%", t, re.M)
      and f"reach tile: 4 exhaustive item(s) seen; covered {sum(sp.values())} of {sum(sp.values())} encodings (100.000%)" in t
      and all(x in t for x in claims) and "(L1 over the window)" in t and "(L1 over the fp32 slice)" in t, t[t.find("exhaustive items"):][:1500])
    # parcel HXd: the nightly page's reducer on the same run. It refuses a dry run by design (its slices ran against stand-ins); with the flag turned off in a
    # COPY of the records - the driver's own wide records, nothing else changed - it reads them: the wide group alone, each row's format and group.
    rp = os.path.join(src, "card_stress_progress.py")
    q = subprocess.run([sys.executable, "-B", "-I", rp, r.out, "--commit", "none"], capture_output=True, text=True, timeout=120)
    c("wide items: the page's reducer refuses the dry run by design, naming it (status 2, nothing written), whatever the wide items in it",
      q.returncode == 2 and "dry run" in q.stderr and q.stdout == "", f"rc {q.returncode}: {q.stderr[-200:]}")
    cp = os.path.join(env.tmp, "wide-reduce")
    os.makedirs(cp, exist_ok=True)
    with open(os.path.join(r.out, "metrics.jsonl"), encoding="utf-8") as fh:
        recs = [json.loads(x) for x in fh if x.strip()]
    for x in recs:
        if x.get("type") == "run_start":
            x["settings"]["dry_run"] = False
    with open(os.path.join(cp, "metrics.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(json.dumps(x, separators=(",", ":")) + "\n" for x in recs))
    q = subprocess.run([sys.executable, "-B", "-I", rp, cp, "--commit", "none"], capture_output=True, text=True, timeout=120)
    try:
        dj = json.loads(q.stdout)
    except ValueError:
        dj = {}
    served = [k for k in (dj.get("now") or {}).get("classes", []) if k["served"]]
    c("wide items: with the flag turned off in a copy, the reducer reads the driver's own wide records: one served class (the tile's), its four rows each with the "
      "format and the group of its item, and the wide group alone in its totals, over the four items and what they cover",
      q.returncode == 0 and len(served) == 1 and served[0]["kind"] == "tile"
      and {x["item"]: (x["format"], x["group"]) for x in served[0]["items"]} == {n: (f, "wide") for n, f in wf.items()}
      and [(g["group"], g["items"], g["complete"], g["covered"], g["space"]) for g in served[0]["groups"]]
      == [("wide", 4, 4, sum(sp.values()), sum(sp.values()))], f"rc {q.returncode}: {q.stderr[-200:]} {str(served)[:300]}")
    return out


def scn_wide_refused(env: Env, src: str = HERE) -> list:
    """A run WITHOUT --mpfr-prefix whose --sweep-items names wide items: each is refused by name - one skipped sweep leg, image '-', at the
    start - and never served nor covered, the report lists them under its skipped legs, and the older item named beside them is served as
    it always was; nothing in run_start or settings.json speaks of an MPFR."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    names = ["div256-hard-rne", "sqrt128-win-alt-rup", "rint64-class-rne"]
    r = start_driver(env, "widerefused", ["--until", until(300), "--sweep-items", ",".join(names)] + SWEEP_ALL_BASE, src=src, to_file=True)
    done = wait_for(lambda: bool(L.sweep_coverage(r.recs)[0].get("rint64-class-rne")), 120, 0.5)
    stop_run(r)
    r.finish(90)
    sk = r.legs(kind="sweep", status="skipped")
    c("wide refused: each wide item named is ONE skipped sweep leg naming it and the reason (no --mpfr-prefix), image '-', and the run exits 0",
      r.rc == 0 and sorted(x["sweep"]["item"] for x in sk) == ["div256-hard-rne", "sqrt128-win-alt-rup"]
      and all(x["image"] == "-" and "no --mpfr-prefix" in (x["reason"] or "") and x["leg"] == f"sweep-{x['sweep']['item']}"
              and dg(x, "sweep", "refused") == "no-mpfr-prefix" for x in sk), f"rc {r.rc}: {[(x['leg'], x['image']) for x in sk]}")
    iv, served = L.sweep_coverage(r.recs)[:2]
    c("wide refused: neither wide item ran, passed or is covered, and the older item named beside them was served and covered",
      done and not any(x["sweep"]["item"] in names[:2] for x in r.legs(kind="sweep") if x["status"] != "skipped")
      and not any(n in iv or n in served for n in names[:2]) and L.first_gap(iv.get("rint64-class-rne", []), 35_840) is None)
    st = r.recs[0] if r.recs else {}
    sj = json.loads(read_bytes(os.path.join(r.out, "settings.json")) or b"{}")
    c("wide refused: run_start's settings and settings.json say nothing of an MPFR (the keys absent, as before the wide items)",
      bool(st) and "mpfr" not in (st.get("settings") or {}) and bool(sj) and "mpfr_prefix" not in sj)
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), r.out, "--no-write"], capture_output=True,
                       text=True, timeout=120)
    c("wide refused: the report lists each under its skipped legs with the reason, and neither in its coverage table",
      p.returncode == 0 and re.search(r'^  sweep-div256-hard-rne: 1 x "a wide item, REFUSED: no --mpfr-prefix', p.stdout, re.M)
      and re.search(r'^  sweep-sqrt128-win-alt-rup: 1 x "a wide item, REFUSED: no --mpfr-prefix', p.stdout, re.M)
      and not re.search(r"^  (div256-hard-rne|sqrt128-win-alt-rup) ", p.stdout, re.M), p.stdout[p.stdout.find("skipped legs"):][:400])
    return out


# Parcel HXb: one item of each kind of the wide clause-5 modes - the two tile class modes, the fp32 slice, and the three host conversions
# (conv256to128-class's 63 M indices left out: its slices are the same code as conv128to64-class's, sixty times over)
WIDE_C5_SERVED = ["rint128-class-rne", "scaleb256-class-rmm", "rint256-f32-rup", "conv128to64-class-rtz", "cvtto256-class-rdn",
                  "cvtfrom128-class-rup"]


def scn_wide_c5_items(env: Env, src: str = HERE) -> list:
    """Parcel HXb's wide clause-5 items served by the driver against the stand-in, with --mpfr-prefix: three tile items on the quad's tiles and
    three host items on the pool, each to the end of its own space, every slice held to its indices and to k x E with nothing skipped and
    its cases expected, the whole-space check once each, and the report counting each over its own space and stating its claim."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    pfx = fake_mpfr_prefix(os.path.join(env.tmp, "wide-c5-pin"))
    op_of = {n: n.rsplit("-", 1)[0] for n in WIDE_C5_SERVED}
    sp = {n: DOC_WIDE_C5[op_of[n]][0] for n in WIDE_C5_SERVED}
    r = start_driver(env, "widec5items", ["--until", until(300), "--mpfr-prefix", pfx, "--sweep-items", ",".join(WIDE_C5_SERVED)]
                     + SWEEP_ALL_BASE, src=src, to_file=True)

    def complete():
        iv = L.sweep_coverage(r.recs)[0]
        return all(iv.get(n) and L.first_gap(iv[n], sp[n]) is None for n in WIDE_C5_SERVED)

    done = wait_for(complete, 240, 0.5)
    stop_run(r)
    r.finish(90)
    legs = r.legs(kind="sweep")
    c("wide c5 items: the six were each served to the end of their own space, every slice passed, and the run stopped on STOP",
      done and r.rc == 0 and bool(legs) and all(x["status"] == "pass" for x in legs), f"done {done}, rc {r.rc}, {sorted({x['status'] for x in legs})}")
    for n in WIDE_C5_SERVED:
        mine = sorted((x for x in legs if x["sweep"]["item"] == n), key=lambda x: x["sweep"]["lo"])
        _sp, k, _whole, _level, reach = DOC_WIDE_C5[op_of[n]]
        where = ("quad", "tile") if reach == "tile" else ("cpu", "host")
        c(f"wide c5 items {n}: its slices tile [0, {sp[n]:,}) once, each slice's verdict covering its indices with exactly {k} case(s) an "
          f"index, its expected cases recorded, nothing skipped, on {where[0]} (reach {where[1]})",
          bool(mine) and mine[0]["sweep"]["lo"] == 0 and mine[-1]["sweep"]["hi"] == sp[n]
          and all(a["sweep"]["hi"] == b["sweep"]["lo"] for a, b in zip(mine, mine[1:]))
          and all(dg(x, "counts", "encodings") == x["sweep"]["hi"] - x["sweep"]["lo"] == dg(x, "sweep", "expected_encodings")
                  and dg(x, "counts", "cases") == k * dg(x, "counts", "encodings") == dg(x, "sweep", "expected_cases")
                  and dg(x, "counts", "skipped") == 0 and (x["image"], x["sweep"]["reach"]) == where for x in mine),
          f"{len(mine)} slices, {sorted({(x['image'], x['sweep']['reach']) for x in mine})}")
    ev = r.events("whole_space_ok")
    c("wide c5 items: the whole-space check ran once for each and found its slices adding up to the whole space's cases and skipped slots",
      sorted(e["item"] for e in ev) == sorted(WIDE_C5_SERVED) and not r.events("whole_space_mismatch"), str([e["item"] for e in ev]))
    st = r.recs[0] if r.recs else {}
    c("wide c5 items: run_start's settings name the prefix and the pin (4.2.2)",
      dg(st, "settings", "mpfr") == {"prefix": os.path.abspath(pfx), "pin": "4.2.2"}, str(dg(st, "settings", "mpfr")))
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), r.out, "--no-write"], capture_output=True,
                       text=True, timeout=120)
    t = p.stdout
    claims = ["    rint128-class (rne): every class of dropped bits, with a walking one over the kept and dropped bits, at every rounding "
              "position of fp128", "    scaleb256-class (rmm): x 2^n landing in every one of fp256's 238 subnormal strips by three routes",
              "    rint256-f32 (rup): every fp32 input, widened exactly to fp256, through the fp256 roundToIntegral",
              "    conv128to64-class (rtz): every class of dropped bits, with a walking one, at every rounding position of the fp128 -> fp64",
              "    cvtto256-class (rdn): every class of dropped bits, with a walking one, at every rounding position of fp256 against the four",
              "    cvtfrom128-class (rup): every bit length and pattern of the i64 and u64 sources"]
    tile = [n for n in WIDE_C5_SERVED if DOC_WIDE_C5[op_of[n]][4] == "tile"]
    host = [n for n in WIDE_C5_SERVED if n not in tile]
    tot = {w: sum(sp[n] for n in ns) for w, ns in (("tile", tile), ("host", host))}
    want = [("exit 0", p.returncode == 0),
            ("rint128-class-rne's row", re.search(r"^  rint128-class-rne \[137,344 indices\]\s+\d+\s+274688\s+137344\s+100\.000%", t, re.M)),
            ("rint256-f32-rup's row", re.search(r"^  rint256-f32-rup\s+\d+\s+4294967296\s+4294967296\s+100\.000%", t, re.M))]
    want += [(f"reach {w}'s total", f"reach {w}: 3 exhaustive item(s) seen; covered {tot[w]} of {tot[w]} encodings (100.000%)" in t)
             for w in ("tile", "host")]
    want += [(x.strip()[:24], x in t) for x in claims + ["(L2, PLAUSIBLE)", "(an exact identity; L1 over the fp32 slice)"]]
    miss = [w for w, ok in want if not ok]
    c("wide c5 items: the report counts each over its own space (rint128-class-rne [137,344 indices] at 100%), each reach's total from "
      "those spaces, and states each mode's claim by space and level under the sweep table",
      not miss, f"not found: {miss}; rc {p.returncode}; {t[t.find('exhaustive items'):][:600]!r}")
    return out


def scn_wide_c5_refused(env: Env, src: str = HERE) -> list:
    """Parcel HXb: a run WITHOUT --mpfr-prefix whose --sweep-items names wide clause-5 items: each is refused by name, one skipped sweep leg
    at the start, never served nor covered, and the older item named beside them served as it always was."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    names = ["cvtto128-class-rne", "rint128-f32-rmm", "rint64-class-rne"]
    r = start_driver(env, "widec5refused", ["--until", until(300), "--sweep-items", ",".join(names)] + SWEEP_ALL_BASE, src=src, to_file=True)
    done = wait_for(lambda: bool(L.sweep_coverage(r.recs)[0].get("rint64-class-rne")), 120, 0.5)
    stop_run(r)
    r.finish(90)
    sk = r.legs(kind="sweep", status="skipped")
    iv, served = L.sweep_coverage(r.recs)[:2]
    c("wide c5 refused: each wide clause-5 item named is ONE skipped sweep leg naming it and the reason (no --mpfr-prefix), image '-'; "
      "neither ran or is covered, the older item beside them was served and covered, and the run exits 0",
      done and r.rc == 0 and sorted(x["sweep"]["item"] for x in sk) == ["cvtto128-class-rne", "rint128-f32-rmm"]
      and all(x["image"] == "-" and "no --mpfr-prefix" in (x["reason"] or "") and dg(x, "sweep", "refused") == "no-mpfr-prefix" for x in sk)
      and not any(x["sweep"]["item"] in names[:2] for x in r.legs(kind="sweep") if x["status"] != "skipped")
      and not any(n in iv or n in served for n in names[:2]) and L.first_gap(iv.get("rint64-class-rne", []), 35_840) is None,
      f"done {done}, rc {r.rc}: {[(x['leg'], x['image']) for x in sk]}")
    return out


FAKE_GEN = """import os, subprocess, sys
# a test double for host/tools/gen_sweep_images.py (parcel M4X2): writes the manifest of a real generation (FAKE_GEN_MANIFEST: the suite's
# rs3-images-manifest.txt since parcel M3X2, with the 21 digest lines of pown, rootn and compound in place of their `skipped` lines since parcel M3NR and M3CR: nkeyed_manifest) with this tree's HEAD as its commit, into the --out directory it is given, which it refuses to find there already.
# FAKE_GEN_FAIL=<rc> exits so; FAKE_GEN_MOVE=<name> changes that routine's digest; FAKE_GEN_DROP=<name> leaves its digest line out;
# FAKE_GEN_EXTRA=<line> adds a line; FAKE_GEN_COMMIT=<sha> says another commit; FAKE_GEN_NOMAN=1 writes no manifest.
out = sys.argv[sys.argv.index("--out") + 1]
if os.path.exists(out):
    sys.stderr.write("gen_sweep_images: %s exists\\n" % out)
    sys.exit(2)
if os.environ.get("FAKE_GEN_FAIL"):
    sys.exit(int(os.environ["FAKE_GEN_FAIL"]))
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
com = os.environ.get("FAKE_GEN_COMMIT") or subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
lines = []
for ln in open(os.environ["FAKE_GEN_MANIFEST"], encoding="utf-8").read().splitlines():
    if ln.startswith("commit "):
        ln = "commit " + com
    mv, dr = os.environ.get("FAKE_GEN_MOVE"), os.environ.get("FAKE_GEN_DROP")
    if mv and ln.startswith("digest " + mv + " "):
        ln = ln[:-1] + ("0" if ln[-1] != "0" else "1")
    if dr and ln.startswith("digest " + dr + " "):
        continue
    lines.append(ln)
if os.environ.get("FAKE_GEN_EXTRA"):
    lines.append(os.environ["FAKE_GEN_EXTRA"])
os.makedirs(out)
if not os.environ.get("FAKE_GEN_NOMAN"):
    open(os.path.join(out, "manifest.txt"), "w", newline="\\n").write("\\n".join(lines) + "\\n")
"""


def nkeyed_manifest(env: Env) -> str:
    """The manifest the fake generator copies (parcel M3NR, M3CR): the fixture rs3-images-manifest.txt (the real generator's at M3X2: fifteen digests, `skipped` for pown, rootn and compound) with the
    three `skipped` lines replaced by the 21 `digest pown-n3 <8 hex>` lines of DOC_N_ROWS (typed in this file), as the generator writes them since parcel M3F3: nothing is skipped. A test double's manifest, not a record of a run; the fixture is not touched."""
    path = os.path.join(env.tmp, "rs4-images-manifest.txt")
    if not os.path.exists(path):
        keep = [ln for ln in open(os.path.join(FIX, "rs3-images-manifest.txt"), encoding="utf-8").read().splitlines()
                if ln not in ("skipped pown not built at fp32", "skipped rootn not built at fp32", "skipped compound not built at fp32")]
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(keep + [f"digest {nm}-{tok} {d}" for nm, _, tok, d in DOC_N_ROWS]) + "\n")
    return path


def fake_build_tree(env: Env, src: str, tag: str):
    """A scratch checkout whose tools, `make`, `ldd` and host/tools/gen_sweep_images.py are test doubles (scn_records_real's pattern), and a function
    that drives the REAL build path over it (not a dry run): (root, fakebin, prefix, drive(name, extra, env_extra, items) -> Run). Shared by the wide
    build scenario (parcel HXc) and the routine one (parcel M4X2)."""
    root = os.path.join(env.tmp, f"faketree-{tag}")
    for rel in ("host/tests/seq_check.py", "programs/acceptance.py", "hw/card-segrun.sh", "verify/build-mpfr-oracle.sh"):
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        shutil.copy(os.path.join(ROOT, rel), os.path.join(root, rel))
    shutil.copy(os.path.join(src, "card_stress.py"), os.path.join(root, "hw", "card_stress.py"))
    standin = os.path.join(src, "card_stress_standin.py")

    def script(path, body):
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\n" + body + "\n")
        os.chmod(path, 0o755)
    run_standin = f"exec '{sys.executable}' '{standin}'"
    for name in ("divsqrt-soak", "clause5-soak"):
        script(os.path.join(root, "host", name), f'case "$1" in probe) exit 0;; esac\n{run_standin} soak -- "$0" "$@"')
    script(os.path.join(root, "host", "api-test"), f'{run_standin} api-test -- "$0" "$@"')
    script(os.path.join(root, "host", "cft-segrun"), "echo FAKEBUILDID")
    for name in ("device-test", "remote-test", "cft-audit", "cft-selftest"):
        script(os.path.join(root, "host", name), "exit 0")
    open(os.path.join(root, "host", "libcft.so"), "w").close()
    script(os.path.join(root, "host", "routine-sweep"), f'{run_standin} soak -- "$0" "$@"')       # parcel M4X2: routine-sweep over the stand-in
    gen = os.path.join(root, "host", "tools", "gen_sweep_images.py")
    os.makedirs(os.path.dirname(gen), exist_ok=True)
    with open(gen, "w") as fh:
        fh.write(FAKE_GEN)
    for git in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-qm", "t"]):
        subprocess.run(["git", "-C", root] + git, capture_output=True, timeout=120)
    fb = os.path.join(env.tmp, f"fakebin-{tag}")
    os.makedirs(fb, exist_ok=True)
    script(os.path.join(fb, "ldd"), "echo '\tlibxrt_coreutil.so.2 => /fake/libxrt_coreutil.so.2 (0x0)'")
    # the make double: logs its words, prints FAKE_MAKE_WARN's lines (separated by '|') as a build's output (not print-build-id's), and makes
    # the chunked tools
    script(os.path.join(fb, "make"),
           'echo "$@" >> "$FAKE_MAKE_LOG"\ndir=.; prev=; n=\nfor a in "$@"; do\n  case "$prev" in -C) dir="$a";; esac\n'
           '  case "$a" in print-build-id) echo FAKEBUILDID; exit 0;; SOAK_CHUNK=*) n="${a#SOAK_CHUNK=}";; esac\n  prev="$a"\ndone\n'
           'if [ -n "$FAKE_MAKE_WARN" ]; then printf "%s\\n" "$FAKE_MAKE_WARN" | tr "|" "\\n"; fi\n'
           'if [ -n "$n" ]; then for t in divsqrt-soak clause5-soak; do cp "$dir/$t" "$dir/$t-c$n"; done; fi\nexit 0')
    pfx = fake_mpfr_prefix(os.path.join(env.tmp, f"{tag}-build-pin"))

    def drive(name, extra, env_extra=None, items="sqrt128-f32-rne,div128-hard-rtz,rint64-class-rne"):
        env.n += 1
        o = os.path.join(env.tmp, f"{env.n:02d}-{name}")
        makelog = os.path.join(env.tmp, f"{env.n:02d}-{name}-make.log")
        cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", root, "--out", o, "--quick", "--legs", "api-test",
               "--telemetry-seconds", "0", "--disk-extra", "", "--retry-pause", "1", "--kill-after", "2", "--guard-poll", "1",
               "--build-jobs", "2", "--make-xrt-flags", "XRT=0", "--sweep-items", items]
        for n, pth in env.imgs.items():
            cmd += ["--image", f"{n}={pth}", "--sha", f"{n}={env.shas[n]}"]
        e = dict(os.environ, PATH=fb + os.pathsep + os.environ["PATH"], FAKE_MAKE_LOG=makelog, FAKE_GEN_MANIFEST=nkeyed_manifest(env),
                 **(env_extra or {}))
        p = subprocess.run(cmd + extra, capture_output=True, text=True, env=e, cwd=ROOT, timeout=300)
        r = Run(o)
        r.rc, r.text = p.returncode, p.stdout + p.stderr
        r.makelog = open(makelog).read().splitlines() if os.path.exists(makelog) else []
        r.steps = {s["name"]: s for s in (r.last("build") or {}).get("steps", [])}
        return r
    return root, fb, pfx, drive


def scn_wide_build(env: Env, src: str = HERE) -> list:
    """The build with --mpfr-prefix on the driver's REAL path (not a dry run) over a scratch checkout whose tools and `make` and `ldd` are
    test doubles (scn_records_real's): MPFR=1 MPFR_PREFIX=<prefix> on the default make line and on `soak-chunk`'s, nothing else changed;
    the check that the tool has the wide modes (hard-space div128-hard) and that its oracle line names the pin, run on divsqrt-soak and
    on divsqrt-soak-cN; a tool whose oracle names another MPFR, or one built without MPFR=1, stops the run (build_failed); and the
    warnings: the known ones said as known, a new one as new, in a NOTE."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    need = [x for x in ("git", "sh", "nice", "timeout") if not shutil.which(x)]
    if not POSIX or need:
        skip("wide build", "needs POSIX with git, sh, nice and timeout" + (f" (missing: {', '.join(need)})" if need else ""))
        return out
    root, fb, pfx, drive_ = fake_build_tree(env, src, "wide")

    def drive(name, extra, env_extra=None):
        return drive_(name, extra, env_extra, "sqrt128-f32-rne,div128-hard-rtz,rint64-class-rne")
    def mpfr_words(tokens):
        """The two words from MPFR=1 on, in a make line's words; [] where it has none (a red check, not a crash)."""
        return tokens[tokens.index("MPFR=1"):tokens.index("MPFR=1") + 2] if "MPFR=1" in tokens else []
    known4 = "|".join(BOX_WARNINGS)
    newline = "tools/divsqrt_soak.c:812:9: warning: unused variable 'q' [-Wunused-variable]"
    A = drive("wide-build-a", ["--mpfr-prefix", pfx], {"FAKE_MAKE_WARN": known4 + "|" + newline})
    B = drive("wide-build-b", [], {"FAKE_MAKE_WARN": known4})
    mk_a = next((ln.split() for ln in A.makelog if " all " in ln + " "), [])
    mk_b = next((ln.split() for ln in B.makelog if " all " in ln + " "), [])
    want = ["MPFR=1", f"MPFR_PREFIX={os.path.abspath(pfx)}"]
    c("wide build A: with --mpfr-prefix the default make line carries MPFR=1 MPFR_PREFIX=<the prefix> after the XRT flags and C5DEFS, "
      "before the targets, and is otherwise the line a run without it makes (B)",
      bool(mk_a) and bool(mk_b) and [x for x in mk_a if x not in want + ["routine-sweep"]] == mk_b and mpfr_words(mk_a) == want
      and "all" in mk_a and mk_a.index("MPFR=1") < mk_a.index("all") and not any(x.startswith("MPFR") for x in mk_b), f"{mk_a} | {mk_b}")
    s = A.steps.get("mpfr divsqrt-soak") or {}
    c("wide build A: the build step checks the tool: hard-space div128-hard rc 0 with the catalog's space, and one case of sqrt128-f32 whose "
      "oracle line names MPFR 4.2.2, the pin; the wide items were then served and passed, and the run exited 0",
      s.get("ok") is True and "289,931,696 indices k=4" in s.get("detail", "") and "names MPFR 4.2.2 with GMP 6.3.0" in s.get("detail", "")
      and A.rc == 0 and {x["sweep"]["item"] for x in A.legs(kind="sweep", status="pass")} >= {"sqrt128-f32-rne", "div128-hard-rtz", "rint64-class-rne"},
      f"rc {A.rc}: {s} {A.text[-300:]}")
    dlog_a = read_bytes(os.path.join(A.out, "driver.log")).decode("utf-8", "replace")
    dlog_b = read_bytes(os.path.join(B.out, "driver.log")).decode("utf-8", "replace")
    c("wide build: the box's four known warnings are said as known and bring no NOTE (B); a fifth, new line is said as new in the step and "
      "named in a NOTE (A)",
      "5 warning line(s), 4 known and 1 new" in (A.steps.get("make") or {}).get("detail", "") and "NOTE: make printed 1 warning line(s)" in dlog_a
      and newline[:60] in dlog_a and "4 warning line(s), 4 known and 0 new" in (B.steps.get("make") or {}).get("detail", "")
      and "warning line(s) that are not its known ones" not in dlog_b, f"{(A.steps.get('make') or {}).get('detail', '')[-160:]} | {(B.steps.get('make') or {}).get('detail', '')[-160:]}")
    c("wide build B: without --mpfr-prefix no mpfr step is made, the wide items named are skipped by name, and the older one is served",
      B.rc == 0 and not any(n.startswith("mpfr") for n in B.steps) and len(B.legs(kind="sweep", status="skipped")) == 2
      and any(x["sweep"]["item"] == "rint64-class-rne" for x in B.legs(kind="sweep", status="pass")), f"rc {B.rc}: {sorted(B.steps)[:6]}")
    C = drive("wide-build-c", ["--mpfr-prefix", pfx, "--sweep-chunk", "16384"])
    mk_c = next((ln.split() for ln in C.makelog if " all " in ln + " "), [])
    mk_k = next((ln.split() for ln in C.makelog if "soak-chunk" in ln), [])
    c("wide build C: under --sweep-chunk the soak-chunk make line carries the same MPFR words as the default make line, and both tools are "
      "checked, divsqrt-soak and divsqrt-soak-c16384, the chunked one at its pass size",
      bool(mk_k) and mpfr_words(mk_k) == want and mpfr_words(mk_c) == want
      and (C.steps.get("mpfr divsqrt-soak") or {}).get("ok") is True and (C.steps.get("mpfr divsqrt-soak-c16384") or {}).get("ok") is True
      and C.rc == 0, f"rc {C.rc}: {mk_k}")
    D = drive("wide-build-d", ["--mpfr-prefix", pfx], {"CFT_STANDIN_MPFR": "4.1.0"})
    s = D.steps.get("mpfr divsqrt-soak") or {}
    c("wide build D: a tool whose oracle line names MPFR 4.1.0 (a header that said the pin, a library that is not) fails the step, by name, "
      "and the run stops before any leg (build_failed, exit 3)",
      s.get("ok") is False and "names MPFR 4.1.0" in s.get("detail", "") and "the pin is 4.2.2" in s.get("detail", "") and D.rc == 3
      and not D.legs(kind="sweep") and any(e.get("reason") == "build_failed" for e in D.events()), f"rc {D.rc}: {s}")
    E = drive("wide-build-e", ["--mpfr-prefix", pfx], {"CFT_STANDIN_NO_WIDE": "1"})
    s = E.steps.get("mpfr divsqrt-soak") or {}
    c("wide build E: a tool built without MPFR=1 (hard-space div128-hard exits 2) fails the step, by name, and the run stops (exit 3)",
      s.get("ok") is False and "exited 2" in s.get("detail", "") and "MPFR=1" in s.get("detail", "") and E.rc == 3 and not E.legs(kind="sweep"),
      f"rc {E.rc}: {s}")
    # parcel HXb: clause5-soak's wide modes, checked beside divsqrt-soak's in the same runs
    s5 = A.steps.get("mpfr clause5-soak") or {}
    c("wide build A (clause5): the build step checks clause5-soak too: `dump <mode> size` of the twelve wide clause-5 modes rc 0 with the "
      "catalog's spaces, and one index of rint128-class (2 cases) whose oracle line names MPFR 4.2.2, the pin",
      s5.get("ok") is True and "for the 12 wide clause-5 modes" in s5.get("detail", "") and "rint128-class (2 cases)" in s5.get("detail", "")
      and "names MPFR 4.2.2 with GMP 6.3.0" in s5.get("detail", ""), f"{s5}")
    c("wide build C (clause5): under --sweep-chunk both clause-5 tools are checked, clause5-soak and clause5-soak-c16384, the chunked one at "
      "its pass size", (C.steps.get("mpfr clause5-soak") or {}).get("ok") is True
      and (C.steps.get("mpfr clause5-soak-c16384") or {}).get("ok") is True, f"{sorted(n for n in C.steps if n.startswith('mpfr'))}")
    s5 = D.steps.get("mpfr clause5-soak") or {}
    c("wide build D (clause5): a clause5-soak whose oracle line names MPFR 4.1.0 fails its step, by name",
      s5.get("ok") is False and "names MPFR 4.1.0" in s5.get("detail", "") and "the pin is 4.2.2" in s5.get("detail", ""), f"{s5}")
    s5 = E.steps.get("mpfr clause5-soak") or {}
    c("wide build E (clause5): a clause5-soak built without MPFR=1 (`dump rint128-class size` exits 2, the usage text) fails its step, by "
      "name", s5.get("ok") is False and "dump rint128-class size` exited 2" in s5.get("detail", "") and "MPFR=1" in s5.get("detail", ""),
      f"{s5}")
    return out


# ---------------------------------------------------------------------------------------
# parcel M4X2 (2026-11-09): the routine items - host/tools/routine_sweep.c's fp32 routines as items of the card's nightly catalog
# ---------------------------------------------------------------------------------------

# The two digests below are sha256 of the sorted fields of every item (vars()) of the catalog's first 125 and first 287 items, computed with the
# expression in routine_catalog_checks at f0e301c8, the commit this parcel was made from, by importing `git show f0e301c8:hw/card_stress_lib.py` (the branch was
# replayed onto main at its merge; main's 69d97469 has f0e301c8's tree, so `git show 69d97469:hw/card_stress_lib.py` gives the same file):
# the same expression over the tip's library gives the same two, which is must-have (1), "the 287 keep their places and their fields".
BASE_VARS_125 = "623065ad41772d311b375990da49c94aa44a2b2351487c9aaaf02e1931035327"
BASE_VARS_287 = "b6d52edd3cb7c31edc421d0d54da24c1b51af6a7864fd4b3d48826a1de2fd41d"
RS_ART = "$HOME/cardday-rev8q/cft_hw_quad.xclbin"            # the image path the card fixtures hold, the home directory written $HOME
RS_MASK = [(re.compile(r"sha256 [0-9a-f]{64}"), "sha256 H"), (re.compile(r"device \d+\.\d+ s, oracle \d+\.\d+ s"), "device T s, oracle T s"),
           (re.compile(r"MPFR \S+ with GMP \S+,"), "MPFR V with GMP V,")]


def rs_mask(text: str) -> list:
    """A routine-sweep log as lines, the stand-in's own header lines out and the numbers a machine makes (hashes, times, library versions) masked."""
    out = []
    for ln in text.splitlines():
        if ln.startswith("standin:"):
            continue
        for rx, sub in RS_MASK:
            ln = rx.sub(sub, ln)
        out.append(ln)
    return out


def rs_standin(args: list, env_extra=None, src: str = HERE) -> "tuple[int, str]":
    """The stand-in's run of `soak -- host/routine-sweep ARGS`: (rc, its stderr then its stdout), the order a driver log of these slices has."""
    e = dict(os.environ)
    for k in ("CFT_SOAK_ARTIFACT", "CFT_XRT_TILES", "CFT_STANDIN_SCENARIO", "CFT_STANDIN_MPFR"):
        e.pop(k, None)
    e.update(env_extra or {})
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_standin.py"), "soak", "--", "host/routine-sweep"] + args,
                       capture_output=True, text=True, env=e, timeout=120)
    return p.returncode, p.stderr + p.stdout


def routine_catalog_checks(src: str = HERE) -> list:
    """The 21 routine items in the catalog (parcels M4X2, M4CAT): only with mpfr=True and after the 287, the first 287 and the 125 unchanged field for
    field, every field of the 21, their digests held to the real tool's `list` and to the generator's manifest (fixtures), the atan2 items
    (nine, from the real table), the claims, and the group each item is in."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    index = fixture_index()
    with lib_from(src) as L2:
        old, full = L2.sweep_items(), L2.sweep_items(mpfr=True)
        h = lambda items: hashlib.sha256("\n".join(repr(sorted(vars(i).items())) for i in items).encode()).hexdigest()      # noqa: E731
        c("routine catalog: the 125 items without mpfr and the first 287 with it are the base's, field for field (vars() of each, hashed; the digests are those of f0e301c8's tree, main's 69d97469), "
          "and every one of them is in group base (the 125) or wide (HXc's and HXb's): the routine items add to them and change none",
          h(old) == BASE_VARS_125 and h(full[:287]) == BASE_VARS_287 and len(old) == 125
          and all(i.group == "base" for i in full[:125]) and all(i.group == "wide" for i in full[125:287]) and not any(i.tool == "routine" for i in full[:287]),
          f"{len(old)} {h(old)[:12]} {h(full[:287])[:12]}")
        rs = full[287:308]
        pw = full[308:344]
        nk = full[344:]
        c("routine catalog: the 21 routine items (twelve routines one each, atan2 nine) follow the 287, in the tool's order, named <op word>-all; the pow family's 36 follow them, then the 21 n-keyed "
          "(parcel M3NR: 14, parcel M3CR: compound's 7), and the catalog is 365 items with mpfr and 125 without",
          len(full) == 365 == 287 + len(DOC_ROUTINE_NAMES) + len(DOC_POW_NAMES) + len(DOC_N_NAMES) and [it.name for it in rs] == DOC_ROUTINE_NAMES and [it.name for it in pw] == DOC_POW_NAMES
          and [it.name for it in nk] == DOC_N_NAMES and not any(it.tool == "routine" for it in old), f"{len(full)}: {[it.name for it in rs][:2]}")
        c("routine catalog: the first 308 items with mpfr are the base's, field for field (vars() of each, hashed; the digest is f7a1ce95's, the base of parcel M3X2): the pow family's 36 add to them and "
          "change none, in places, names or fields",
          h(full[:308]) == BASE_VARS_308 and h(full[:287]) == BASE_VARS_287, f"{h(full[:308])[:12]}")
        bad = []
        for it, op_ in zip(rs, DOC_ROUTINE_OPS):
            got = (it.tool, it.kind, it.op, it.mode, it.verdict_mode, it.exact, it.per_encoding, it.space, it.level, it.whole, it.mpfr, it.reach, it.format,
                   it.extra_cases, it.seed_index, it.group, it.base_seed, it.layout_dependent)
            want = ("routine", "exhaustive", op_, "all", "all", True, 5, 1 << 32, "exhaustive", (5 << 32, 0), True, "tile", "fp32",
                    0, None, "routine", 0, False)
            if got != want:
                bad.append(f"{it.name}: {got} vs {want}")
        c("routine catalog: each item runs routine-sweep's `all` mode (the op word the item's name ends in -all), is exact with five checks an encoding over 2^32 encodings "
          "and none skipped (whole space 5 x 2^32, 0), reaches the tile, is fp32, takes no seed, and is in group routine", not bad and len(rs) == 21, "; ".join(bad[:2]))
        bad = []
        for it, op_ in zip(pw, DOC_POW_OPS):
            got = (it.tool, it.kind, it.op, it.mode, it.verdict_mode, it.exact, it.per_encoding, it.space, it.level, it.whole, it.mpfr, it.reach, it.format,
                   it.extra_cases, it.seed_index, it.group, it.base_seed, it.layout_dependent)
            want = ("routine", "exhaustive", op_, "all", "all", True, 5, 1 << 32, "exhaustive", (5 << 32, 0), True, "tile", "fp32",
                    0, None, "routine", 0, False)
            if got != want:
                bad.append(f"{it.name}: {got} vs {want}")
        c("routine catalog: the pow family's 36 items have the 21's fields (parcel M3X2: the `all` mode, exact, five checks over 2^32 encodings, tile, fp32, no seed, group routine, so that "
          "no figure of the report, the reducer or the page moves for them), and are 18 an op: every y at each of nine x, then every x at each of nine y, pow then powr",
          not bad and len(pw) == 36 and [it.op for it in pw] == DOC_POW_OPS and len(set(DOC_POW_OPS)) == 36, "; ".join(bad[:2]))
        bad = []
        for it, op_ in zip(nk, DOC_N_OPS):
            got = (it.tool, it.kind, it.op, it.mode, it.verdict_mode, it.exact, it.per_encoding, it.space, it.level, it.whole, it.mpfr, it.reach, it.format,
                   it.extra_cases, it.seed_index, it.group, it.base_seed, it.layout_dependent)
            want = ("routine", "exhaustive", op_, "all", "all", True, 5, 1 << 32, "exhaustive", (5 << 32, 0), True, "tile", "fp32",
                    0, None, "routine", 0, False)
            if got != want:
                bad.append(f"{it.name}: {got} vs {want}")
        c("routine catalog: the 21 n-keyed items have the 21 routine items' fields (parcel M3NR: the `all` mode, exact, five checks over 2^32 encodings, tile, fp32, no seed, group routine), and each says "
          "its images' digest in its claim",
          not bad and len(nk) == 21 and all(f"(its images' digest {d})" in it.claim and "swept" not in it.claim for it, (_, _, _, d) in zip(nk, DOC_N_ROWS)), "; ".join(bad[:2]))
        c("routine catalog: ROUTINE_N_DIGESTS is the 21 rows typed in this file (DOC_N_ROWS: the generator's `digest` lines at 1111d75f, M3F3's report) and no other - pown's seven, rootn's seven then "
          "compound's seven (parcel M3CR), each in ROUTINE_NS' order - and the n-keyed names have an item for each row and for nothing else (none at n = 4); ROUTINE_NS is "
          "the seven n of the study, in the generator's order",
          list(L2.ROUTINE_N_DIGESTS.items()) == [((nm, v), d) for nm, v, _, d in DOC_N_ROWS] and len(L2.ROUTINE_N_DIGESTS) == len(DOC_N_ROWS) == 21
          and sum(1 for k in L2.ROUTINE_N_DIGESTS if k[0] == "compound") == 7 and not any(k[1] == 4 for k in L2.ROUTINE_N_DIGESTS)
          and [v for nm, v, _, _ in DOC_N_ROWS if nm == "compound"] == [v for nm, v, _, _ in DOC_N_ROWS if nm == "pown"] == [v for nm, v, _, _ in DOC_N_ROWS if nm == "rootn"]
          and not any(it.op.startswith(f"{nm}-f32-n4-") for it in full for nm in DOC_NKEYED)
          and [it.op for it in full if it.op.split("-")[0] in DOC_NKEYED] == DOC_N_OPS
          and list(L2.ROUTINE_NS) == [2, -2, 3, -3, 17, 2 ** 31 - 1, -2 ** 63] and [v for _, v, _, _ in DOC_N_ROWS[:7]] == list(L2.ROUTINE_NS)
          and L2.ROUTINE_NKEYED == DOC_NKEYED and all(L2.routine_op_parts(f"{n}-f32-n3") for n in DOC_NKEYED), str(L2.ROUTINE_N_DIGESTS))
        c("routine catalog: OP_REACH says tile and OP_FORMAT fp32 of each of the 78 op words (the 21, the pow family's 36 and the 21 n-keyed), both built from the digest tables (a new digest needs no third edit)",
          all(L2.OP_REACH.get(it.op) == "tile" and L2.OP_FORMAT.get(it.op) == "fp32" for it in rs + pw + nk)
          and {op for op in L2.OP_REACH if L2.ROUTINE_OP.match(op)} == {it.op for it in rs + pw + nk} == {op for op in L2.OP_FORMAT if L2.ROUTINE_OP.match(op)}
          and len({it.op for it in rs + pw + nk}) == 78)
        # the digests: the real tool's own `list` (the box's, at c99df121) and the generator's manifest (the same run's), parsed here, never read from the table they test
        lst = [re.fullmatch(r"(\w+)-f32: (images rne rtz rdn rup rmm, digest ([0-9a-f]{8})|no image)", ln) for ln in fixture("rs-list.txt").splitlines()]
        listed = [(m.group(1), m.group(3)) for m in lst if m and m.group(3)]
        noimg = [m.group(1) for m in lst if m and not m.group(3)]
        man = fixture("rs-images-manifest.txt")
        mdig = re.findall(r"^digest (\w+) ([0-9a-f]{8})$", man, re.M)
        c("routine catalog: ROUTINE_DIGESTS' first thirteen rows are the real tool's `list` (rs-list.txt: thirteen routines with five images and a digest each, none with no image), in its order; and the "
          "generator's manifest of the same run (rs-images-manifest.txt) has the same thirteen `digest` lines",
          len(lst) == 13 and all(lst) and list(L2.ROUTINE_DIGESTS.items())[:13] == listed == mdig == DOC_ROUTINE_DIGESTS
          and noimg == [] and len(listed) == 13, f"{listed} {mdig}")
        # parcel M3X2: the fifteen and the three with no image, from the real tool's `list` and the generator's manifest of a later run (rs3-*, made by the parcel from its build)
        lst3 = [re.fullmatch(r"(\w+)-f32: (images rne rtz rdn rup rmm, digest ([0-9a-f]{8})|no image)", ln) for ln in fixture("rs3-list.txt").splitlines()]
        listed3 = [(m.group(1), m.group(3)) for m in lst3 if m and m.group(3)]
        noimg3 = [m.group(1) for m in lst3 if m and not m.group(3)]
        mdig3 = re.findall(r"^digest (\S+) ([0-9a-f]{8})$", fixture("rs3-images-manifest.txt"), re.M)
        skip3 = re.findall(r"^skipped (\S+) not built at fp32$", fixture("rs3-images-manifest.txt"), re.M)
        c("routine catalog: ROUTINE_DIGESTS is the real tool's `list` at parcel M3X2 (rs3-list.txt: eighteen rows, the fifteen with five images and a digest each in the tool's order, pown, rootn and "
          "compound `no image`), and the generator's manifest of the same run (rs3-images-manifest.txt) has the same fifteen `digest` lines, `skipped` lines for the three, and no digest line for them",
          len(lst3) == 18 and all(lst3) and list(L2.ROUTINE_DIGESTS.items()) == listed3 == mdig3 == DOC_ROUTINE_DIGESTS + DOC_POW_DIGESTS and noimg3 == list(DOC_NKEYED) == skip3
          and L2.ROUTINE_NAMES == tuple(m.group(1) for m in lst3), f"{listed3} {mdig3} {noimg3} {skip3}")
        c("routine catalog: every routine item's op word is the tool's op grammar - <name>-f32, then -x<8 hex> (atan2), -x or -y <8 hex> (pow and powr, one of them) or -n<token> (pown, rootn, compound), "
          "and -d<8 hex> - and its digest is the table's",
          all(L2.ROUTINE_OP.match(it.op) and L2.ROUTINE_OP.match(it.op).group("d") == L2.ROUTINE_DIGESTS.get(it.op.split("-")[0]) for it in rs + pw)
          and not L2.ROUTINE_OP.match("exp-f32-d043b3b") and not L2.ROUTINE_OP.match("exp-f32-d043b3bb5-all") and not L2.ROUTINE_OP.match("nosuch-f32")
          and not L2.ROUTINE_OP.match("atan2-f32-d043b3bb5") and not L2.ROUTINE_OP.match("pow-f32-x3f000000-y3f000000-d7043fd38") and not L2.ROUTINE_OP.match("pow-f32-n3")
          and not L2.ROUTINE_OP.match("pow-f32-d7043fd38") and not L2.ROUTINE_OP.match("pown-f32-x3f000000") and not L2.ROUTINE_OP.match("pown-f32-n03")
          and L2.routine_op_parts("pown-f32-nm9223372036854775808-dffffffff") == ("pown", ("n", -2 ** 63), "ffffffff")
          and L2.routine_op_parts("pow-f32-y3f000000") == ("pow", ("y", 0x3f000000), None))
        # claims: by space and level, never "swept", none with ", under " (the wide claims block takes those), the images' digest named
        c("routine catalog: each of the twelve claims of the one-op routines (atan2's nine are checked below) names the space (every fp32 x), the routine as the compiled program, its images' digest, the five attributes, the unmarked lanes' bits and "
          "flags equal to MPFR's, the marked lanes counted and their guess compared, not decided, and the level (L1 over the fp32 slice); none says 'swept' or contains ', under '",
          all(isinstance(it.claim, str) and f"every fp32 x through {it.op.split('-')[0]} as the compiled program (its images' digest {L2.ROUTINE_DIGESTS[it.op.split('-')[0]]})" in it.claim
              and "each of the five attributes" in it.claim and "an unmarked lane's bits and flags equal to MPFR's" in it.claim
              and "a marked lane counted and its guess compared, not decided" in it.claim and it.claim.endswith("(L1 over the fp32 slice)")
              and "swept" not in it.claim and ", under " not in it.claim for it in rs[:12]) and len(rs[:12]) == 12 and not any(it.op.startswith("atan2-") for it in rs[:12]),
          rs[0].claim if rs else "no routine item")
        # atan2: one item for each of the lead's nine x, in his order, from the real table
        xs = DOC_ATAN2_XS
        c("routine catalog: ATAN2_X is the lead's nine x in his order (1, -1, one ulp above 1, 2^40, the largest normal, the smallest normal, a subnormal, two full significands)",
          [x for x, _ in L2.ATAN2_X] == xs and len({x for x, _ in L2.ATAN2_X}) == 9)
        at = [it for it in rs if it.op.startswith("atan2-")]
        a2d = L2.ROUTINE_DIGESTS.get("atan2")
        c("routine catalog: ROUTINE_DIGESTS holds atan2, whose nine items the checks below read", a2d is not None and len(at) == 9, f"digest {a2d}, {len(at)} atan2 items")
        c("routine catalog: the real table makes nine atan2 items, one an x, op atan2-f32-x<x>-d<digest>, named ...-all, in the lead's order, each in group routine",
          [it.op for it in at] == [f"atan2-f32-x{x:08x}-d{a2d}" for x in xs] and [it.name for it in at] == [f"atan2-f32-x{x:08x}-d{a2d}-all" for x in xs]
          and all(it.group == "routine" and it.exact and it.per_encoding == 5 for it in at) and rs[-9:] == at and len(at) == 9, str([it.name for it in at][:2]))
        # the pow family: the study's lists typed in this file, each item's claim says its operand, what it is, the digest and that it is not the whole space of pairs
        c("routine catalog: POW_X and POW_Y are the study's nine x and nine y in the lead's order, typed here from docs/studies/M3-pow.md question 5 (0.5, 1 - 2^-24, 1 + 2^-23, 1.5, 2, 3, 10, 2^-126, "
          "the largest normal; -2, -1, -0.5, 0.5, 1.5, 2, 3, 2^-20, 2^20)",
          [x for x, _ in L2.POW_X] == DOC_POW_XS and [y for y, _ in L2.POW_Y] == DOC_POW_YS and len(set(DOC_POW_XS)) == len(set(DOC_POW_YS)) == 9)
        pd = dict(L2.ROUTINE_DIGESTS)
        c("routine catalog: a pow or powr claim says every fp32 y for that x (or every fp32 x for that y) and what it is, the routine as the compiled program with its images' digest, that it is not the "
          "whole space of (x, y) pairs, the five attributes, that a mark on an exact lane is counted apart; never 'swept' or ', under '",
          all((f"every fp32 y for x = 0x{w:08x} ({dict(L2.POW_X).get(w)}) through {it.op.split('-')[0]} as the compiled program (its images' digest {pd.get(it.op.split('-')[0])})" in it.claim
               if "-f32-x" in it.op else
               f"every fp32 x for y = 0x{w:08x} ({dict(L2.POW_Y).get(w)}) through {it.op.split('-')[0]} as the compiled program (its images' digest {pd.get(it.op.split('-')[0])})" in it.claim)
              and "not the whole space of (x, y) pairs" in it.claim and "each of the five attributes" in it.claim and "counted apart" in it.claim
              and ", under " not in it.claim and "swept" not in it.claim and it.claim.count("(L1 over the fp32 slice)") == 1
              for it in pw for w in [int((re.search(r"-f32-[xy]([0-9a-f]{8})-d", it.op) or [0, "-1"])[1], 16)]) and len(pw) == 36,
          pw[0].claim if pw else "no pow item")
        c("routine catalog: the claims of the 21 older routine items are the base's words, with no sentence of the pow family's added",
          all("counted apart" not in it.claim for it in rs) and rs[0].claim.endswith("(L1 over the fp32 slice)") and at[0].claim.endswith("(L1 over the fp32 slice)"))
        c("routine catalog: an atan2 claim says every fp32 y for that x and what x is, and not the whole space of (y, x) pairs (Logan's answer 1), and never ', under '",
          all(f"every fp32 y for x = 0x{x:08x} ({what}) through atan2 as the compiled program (its images' digest {a2d})" in it.claim
              and "not the whole space of (y, x) pairs" in it.claim and ", under " not in it.claim and "swept" not in it.claim
              for it, (x, what) in zip(at, L2.ATAN2_X)) and len(at) == 9, at[0].claim if at else "no atan2 item")
        c("routine catalog: an op the tables do not hold is refused BY NAME where the item is made (OP_REACH first, then OP_FORMAT), as any item",
          raises_value(lambda: L2.Item("zz-all", "routine", "exhaustive", "zz-f32-d00000000", "all", verdict_mode="all")))
        # the stand-in's copy of the digests is its own, and equal to the library's
        import importlib.util
        sp = importlib.util.spec_from_file_location("rs_standin_copy", os.path.join(src, "card_stress_standin.py"))
        sm = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(sm)
        c("routine catalog: the stand-in's own table of the 21 n-keyed digests (parcels M3NR, M3CR) is the 21 rows typed in this file (DOC_N_ROWS: the generator's at 1111d75f, held to the real tool's `list` "
          "by hand at parcel M3CR, recorded in docs/VALIDATION.md) and the library's, key for key (its token for the library's n)",
          sm.ROUTINE_STANDIN_N_DIGESTS == {(nm, tok[1:]): d for nm, _, tok, d in DOC_N_ROWS}
          and sm.ROUTINE_STANDIN_N_DIGESTS == {(nm, L2.routine_ntoken(v)): d for (nm, v), d in L2.ROUTINE_N_DIGESTS.items()} and len(sm.ROUTINE_STANDIN_N_DIGESTS) == 21)
        c("routine catalog: the stand-in's own table of digests (the fifteen) and its list of the eighteen names are the library's and the real tool's `list` (rs3-list.txt), and its op pattern is the library's",
          sm.ROUTINE_STANDIN_DIGESTS == dict(L2.ROUTINE_DIGESTS) and list(sm.ROUTINE_NAMES) == list(L2.ROUTINE_NAMES) == [n for n, _ in listed3] + noimg3
          and list(sm.ROUTINE_ATTRS) == list(L2.ROUTINE_ATTRS) and sm.ROUTINE_OP.pattern == L2.ROUTINE_OP.pattern and tuple(sm.ROUTINE_FAMILY) == ("pow", "powr") + tuple(DOC_NKEYED))
    return out


def raises_value(fn) -> bool:
    """fn raises ValueError (format_of) or KeyError (OP_REACH) naming the op it was given: zz-f32-d00000000."""
    try:
        fn()
    except (ValueError, KeyError) as e:
        return "zz-f32-d00000000" in str(e)
    return False


def routine_parser_checks(src: str = HERE) -> list:
    """parse_routine_marks and parse_routine on the real logs - the box's tool run and the card's first run, and four of this parcel's - and every damage each
    must refuse; the card logs' DEVICE line against the artifact, and refused as a CPU job's; the stand-in's lines held to the real ones."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    index = fixture_index()
    with lib_from(src) as L2:
        raises = lambda fn: raises_in(L2, fn)               # noqa: E731
        parse_ok = lambda fn: parse_ok_in(L2, fn)           # noqa: E731
        mk = lambda v: (v.extra.get("marks") if v is not None else None) or {"by_attr": {}, "named": [], "not_named": None}      # noqa: E731
        tm = lambda v: (v.extra.get("times") if v is not None else None) or {}                                                 # noqa: E731

        def job(nm):
            op, lo, hi, mode = fixture_job(index, nm)
            return op, hi - lo, mode

        def whole(nm, art=None, cpu=False):
            op, n, mode = job(nm)
            k = 5 if mode == "all" else 1
            return L2.parse_routine(fixture(nm), index[nm][0], op, mode, art, n * k, {"encodings": n, "per_encoding": k}, cpu=cpu)
        # -- each real log
        v, why = parse_ok(lambda: whole("rs-exp-all-marks.txt"))
        c("routine real log (the box, software): exp-f32 over 9 encodings under all passes - 45 cases, 9 encodings, 0 skipped, 0 mismatches - with 3 marked (rne 0, rtz 1, rdn 1, rup 1, rmm 0), "
          "0 off the list, 0 guesses wrong, the three named lanes right, and the timing line read",
          v is not None and v.ok and v.counts == {"cases": 45, "value_mismatches": 0, "flag_mismatches": 0, "encodings": 9, "skipped": 0, "marked": 3, "off_list": 0, "guesses_wrong": 0}
          and mk(v)["by_attr"] == {"rne": 0, "rtz": 1, "rdn": 1, "rup": 1, "rmm": 0} and mk(v)["not_named"] == 0
          and [(n["attr"], n["lane"], n["guess"]) for n in mk(v)["named"]] == [("rtz", 0x33ffffff, 0x3f800000), ("rdn", 0x33ffffff, 0x3f800000), ("rup", 0x33ffffff, 0x3f800001)]
          and not any(n["wrong"] or n["off_list"] for n in mk(v)["named"]) and tm(v) == {"device_s": 0.005, "oracle_s": 0.0, "lanes_a_call": 16384}, why or str(v))
        v, why = parse_ok(lambda: whole("rs-exp-all-sab.txt"))
        c("routine real log (the box, CFT_SOAK_SABOTAGE=1): 5 value mismatches and exit 1 - a failing verdict (ok False) with the marks as they were; the log with exit 0 is refused",
          v is not None and not v.ok and v.counts["value_mismatches"] == 5 and v.counts["marked"] == 3 and len(v.extra["disagreements"]) == 5
          and raises(lambda: L2.parse_routine(fixture("rs-exp-all-sab.txt"), 0, "exp-f32", "all", None, 45, {"encodings": 9, "per_encoding": 5})), why or str(v))
        v, why = parse_ok(lambda: whole("rs-exp-d-all.txt"))
        c("routine real log (this parcel's, the catalog's op word exp-f32-d043b3bb5): the same verdict and marks as the box's, under the op word with the digest",
          v is not None and v.ok and v.counts["cases"] == 45 and v.counts["marked"] == 3 and mk(v)["by_attr"].get("rup") == 1, why or str(v))
        v, why = parse_ok(lambda: whole("rs-exp-rtz.txt"))
        c("routine real log (one attribute, rtz): 9 cases for 9 encodings (one check an encoding), 1 marked in rtz and the four others '-' (None), the timing line the job's",
          v is not None and v.ok and v.counts["cases"] == 9 and v.counts["marked"] == 1
          and mk(v)["by_attr"] == {"rne": None, "rtz": 1, "rdn": None, "rup": None, "rmm": None} and tm(v).get("lanes_a_call") == 16384, why or str(v))
        v, why = parse_ok(lambda: whole("rs-exp-s34-all.txt"))
        c("routine real log (images made with --bound-shift 34, 4096 encodings): 529 marked (rne 113, rtz 101, rdn 101, rup 101, rmm 113), all 529 off the list, 0 wrong, sixteen MARK "
          "lines (the tool's limit for marks of any kind, right ones included), so 513 are not named; each named lane off the list",
          v is not None and v.ok and v.counts["marked"] == v.counts["off_list"] == 529 and v.counts["guesses_wrong"] == 0 and len(mk(v)["named"]) == 16
          and mk(v)["not_named"] == 513 and all(n["off_list"] and not n["wrong"] for n in mk(v)["named"])
          and mk(v)["by_attr"] == {"rne": 113, "rtz": 101, "rdn": 101, "rup": 101, "rmm": 113}, why or str(v))
        v, why = parse_ok(lambda: whole("rs-card-exp-all-marks.txt", art=RS_ART))
        c("routine real log (the card, rev8q, tile 1): the box's software verdict and marks, from a log whose backend line names the DEVICE - the artifact the job was given - and nothing else",
          v is not None and v.ok and v.counts["cases"] == 45 and v.counts["marked"] == 3 and tm(v).get("device_s") == 0.002, why or str(v))
        v, why = parse_ok(lambda: whole("rs-card-tan-all.txt", art=RS_ART))
        c("routine real log (the card, tan over 2^20 encodings): 5,242,880 cases, 1,048,576 encodings, 0 marked, device 5.497 s and oracle 3.638 s",
          v is not None and v.ok and v.counts["cases"] == 5242880 and v.counts["encodings"] == 1048576 and v.counts["marked"] == 0 and tm(v).get("device_s") == 5.497
          and tm(v).get("oracle_s") == 3.638, why or str(v))
        v, why = parse_ok(lambda: whole("rs-card-exp-all-2p24.txt", art=RS_ART))
        c("routine real log (the card, exp over 2^24 encodings): 83,886,080 cases, 0 marked, device 36.657 s, oracle 38.249 s",
          v is not None and v.ok and v.counts["cases"] == 83886080 and v.counts["marked"] == 0 and tm(v) == {"device_s": 36.657, "oracle_s": 38.249, "lanes_a_call": 16384},
          why or str(v))
        card = fixture("rs-card-exp-all-marks.txt")
        c("routine card log: refused for another artifact; refused as a CPU job's (a software job whose log names a DEVICE); the software log refused as a card job's (no DEVICE line)",
          raises(lambda: L2.parse_routine(card, 0, "exp-f32", "all", "$HOME/other.xclbin", 45, {"encodings": 9, "per_encoding": 5}))
          and raises(lambda: whole("rs-card-exp-all-marks.txt", cpu=True)) and raises(lambda: whole("rs-exp-all-marks.txt", art=RS_ART)))
        c("routine real log (a digest that is not the images'): the tool's refusal, exit 2, has no verdict line - a parse_error, not a pass",
          raises(lambda: L2.parse_routine(fixture("rs-exp-d-wrong.txt"), 2, "exp-f32-d00000000", "all", None, 45, {"encodings": 9, "per_encoding": 5}))
          and "names digest 00000000, the images' digest is 043b3bb5" in fixture("rs-exp-d-wrong.txt"))
        c("routine: parse_soak is not edited for the marks - it reads the verdict of a routine log by the soak's own rule, and the marks parser alone refuses what is wrong with the marks",
          L2.parse_soak(fixture("rs-exp-all-marks.txt"), 0, "exp-f32", "all", None, 45, {"encodings": 9, "per_encoding": 5}).counts["cases"] == 45
          and raises(lambda: L2.parse_routine_marks(fixture("rs-exp-all-marks.txt").replace("3 marked", "4 marked"), "exp-f32", "all")))
        # -- damages: each must be refused, and the refusal must name what is wrong
        real = fixture("rs-exp-all-marks.txt")
        one = fixture("rs-exp-rtz.txt")
        many = fixture("rs-exp-s34-all.txt")
        marks_line = "exp-f32 all: 3 marked (rne 0, rtz 1, rdn 1, rup 1, rmm 0), 0 off the list, 0 guesses wrong"
        mark_rup = "  MARK rup a=0x33ffffff guess=0x3f800001 right\n"
        assert marks_line in real and mark_rup in real
        timing = [ln for ln in real.splitlines() if ln.startswith("exp-f32 all: device")][0]
        cases_ = [
            ("the marks line left out", real.replace(marks_line + "\n", ""), "exp-f32", "all", "found 0"),
            ("the marks line twice", real.replace(marks_line + "\n", marks_line + "\n" + marks_line + "\n"), "exp-f32", "all", "found 2"),
            ("the marks line of another op", real.replace(marks_line, marks_line.replace("exp-f32 all", "exp2-f32 all")), "exp-f32", "all", "the line is for"),
            ("the marks line of another mode", real.replace(marks_line, marks_line.replace("exp-f32 all", "exp-f32 rtz")), "exp-f32", "all", "the line is for"),
            ("a total that is not the sum", real.replace("3 marked", "4 marked"), "exp-f32", "all", "sum to 3"),
            ("an attribute's count changed", real.replace("rtz 1, rdn 1", "rtz 2, rdn 1"), "exp-f32", "all", "sum to"),
            ("a dash under all", real.replace("rne 0,", "rne -,"), "exp-f32", "all", "the job ran"),
            ("a number where one attribute leaves a dash", one.replace("rne -", "rne 0"), "exp-f32-d043b3bb5", "rtz", "the job ran"),
            ("more off the list than marked", real.replace("0 off the list", "4 off the list"), "exp-f32", "all", "off the list of 3"),
            ("more wrong than marked", real.replace("0 guesses wrong", "4 guesses wrong"), "exp-f32", "all", "guesses wrong of 3"),
            ("a MARK line gone", real.replace(mark_rup, ""), "exp-f32", "all", "MARK lines where 3 marked show"),
            ("a MARK line more", real.replace(mark_rup, mark_rup + mark_rup), "exp-f32", "all", "MARK lines where 3 marked show"),
            ("a MARK line of an attribute the job did not run", one.replace("MARK rtz", "MARK rdn"), "exp-f32-d043b3bb5", "rtz", "which this job did not run"),
            ("a WRONG line where the line says none wrong", real.replace(mark_rup, mark_rup.replace("right", "WRONG")), "exp-f32", "all", "WRONG MARK lines"),
            ("an (off the list) line where the line says none", real.replace(mark_rup, mark_rup.replace("right", "right (off the list)")), "exp-f32", "all", "off the list)' MARK lines"),
            ("the MARK lines of another attribute than the counts say", real.replace("MARK rup", "MARK rtz"), "exp-f32", "all", "MARK lines of"),
            ("seventeen MARK lines where the total shows sixteen", many.replace("exp-f32 all: 20480 cases", "  MARK rne a=0x3f000999 guess=0x3fd30956 right (off the list)\nexp-f32 all: 20480 cases"), "exp-f32", "all", "MARK lines where 529 marked show"),
            ("fifteen MARK lines where the total shows sixteen", many.replace("  MARK rne a=0x3f00008e guess=0x3fd309c2 right (off the list)\n", ""), "exp-f32", "all", "MARK lines where 529 marked show"),
            ("a timing line twice", real + timing + "\n", "exp-f32", "all", "lines match"),
            ("a timing line of another op", real.replace(timing, timing.replace("exp-f32 all", "exp-f32 rtz")), "exp-f32", "all", "routine timing: the line is for"),
        ]
        for nm_, text, op_, mode_, want in cases_:
            try:
                L2.parse_routine_marks(text, op_, mode_)
                got = "accepted"
            except L2.VerdictError as e:
                got = str(e)
            c(f"routine marks damage: {nm_} - refused, naming it", want in got, got[:200])
        # the same damages through the whole slice's parse (the driver's parser): a parse_error, never a pass
        c("routine slice damage: a damaged marks line is a VerdictError of parse_routine as well (the driver's parser), the undamaged log passing",
          raises(lambda: L2.parse_routine(real.replace("3 marked", "4 marked"), 0, "exp-f32", "all", None, 45, {"encodings": 9, "per_encoding": 5}))
          and not raises(lambda: L2.parse_routine(real, 0, "exp-f32", "all", None, 45, {"encodings": 9, "per_encoding": 5})))
        c("routine slice damage: the soak verdict's own rules still bind a routine slice - a case fewer, an encoding fewer, a mismatch with exit 0, a library failure - each refused",
          all(raises(lambda t=t, rc=rc: L2.parse_routine(t, rc, "exp-f32", "all", None, 45, {"encodings": 9, "per_encoding": 5}))
              for t, rc in ((real.replace("45 cases", "44 cases"), 0), (real.replace("9 encodings", "8 encodings"), 0), (real.replace("0 value mismatches", "1 value mismatches"), 0),
                            (real, 1), (real.replace("exp-f32 all: 45", "  library call failed\nexp-f32 all: 45"), 1))))
        t_off = real.replace("0 off the list", "1 off the list").replace(mark_rup, mark_rup.replace("right", "right (off the list)"))
        t_wr = real.replace("0 guesses wrong", "1 guesses wrong").replace(mark_rup, mark_rup.replace("right", "WRONG"))
        vo, w1 = parse_ok(lambda: L2.parse_routine(t_off, 0, "exp-f32", "all", None, 45, {"encodings": 9, "per_encoding": 5}))
        vw, w2 = parse_ok(lambda: L2.parse_routine(t_wr, 0, "exp-f32", "all", None, 45, {"encodings": 9, "per_encoding": 5}))
        c("routine: an off-list mark and a wrong guess leave the verdict ok (the tool exits 0 and its V and F are 0), counted and named",
          vo is not None and vo.ok and vo.counts["off_list"] == 1 and (mk(vo)["named"] or [{}])[-1].get("off_list") is True
          and vw is not None and vw.ok and vw.counts["guesses_wrong"] == 1 and (mk(vw)["named"] or [{}])[-1].get("wrong") is True, f"{w1} {w2}")
        # -- atan2's tiny-quotient rule (parcel M4RR): the logs made with it, the record before it, and every damage the parser must refuse
        rl_of = lambda nm: [ln for ln in fixture(nm).splitlines() if " in the rule (" in ln][0]          # noqa: E731
        v, why = parse_ok(lambda: whole("rs-atan2-rule-all.txt"))
        c("routine rule log (x = 1, 73,728 encodings: 2,176 must-mark lanes, the 70,531 of the band, 1,021 past it): passes, 286,760 marked all in the rule - 10,880 "
          "must mark and 275,880 band - 0 off the list, 0 must-mark lanes not marked; the sixteen named lanes are all 'must mark' and 286,744 are not named",
          v is not None and v.ok and v.counts == {"cases": 368640, "value_mismatches": 0, "flag_mismatches": 0, "encodings": 73728, "skipped": 0, "marked": 286760,
                                                  "off_list": 0, "guesses_wrong": 0, "rule_must": 10880, "rule_band": 275880, "must_unmarked": 0}
          and len(mk(v)["named"]) == 16 and all(n["rule"] == "must mark" and not n["off_list"] for n in mk(v)["named"]) and mk(v)["not_named"] == 286744, why or str(v))
        v, why = parse_ok(lambda: whole("rs-atan2-rule-rtz.txt"))
        c("routine rule log (x = 0x3fb504f3 under rtz, 4,096 encodings): 4,096 marked, 818 must mark and 3,278 band, 0 off the list, the four other attributes '-'",
          v is not None and v.ok and v.counts["marked"] == 4096 and (v.counts.get("rule_must"), v.counts.get("rule_band"), v.counts["off_list"]) == (818, 3278, 0)
          and mk(v)["by_attr"] == {"rne": None, "rtz": 4096, "rdn": None, "rup": None, "rmm": None}, why or str(v))
        v, why = parse_ok(lambda: whole("rs-atan2-plain-must.txt"))
        c("routine rule log (the plain images over 1,024 must-mark lanes): 5,120 marked, all must mark, the slice passes",
          v is not None and v.ok and (v.counts["marked"], v.counts.get("rule_must"), v.counts.get("rule_band"), v.counts.get("must_unmarked")) == (5120, 5120, 0, 0), why or str(v))
        for nm_ in ("rs-atan2-range-off.txt", "rs-atan2-range-low.txt"):
            v, why = parse_ok(lambda nm_=nm_: whole(nm_))
            c(f"routine rule log ({nm_[3:-4]}, exit 1): a FAILING verdict (ok False) of 5,120 flag mismatches, 0 marked, 0 in the rule and 5,120 must-mark lanes not marked",
              v is not None and not v.ok and v.counts["flag_mismatches"] == 5120 and v.counts["marked"] == 0 and (v.counts.get("rule_must"), v.counts.get("must_unmarked")) == (0, 5120), why or str(v))
        v, why = parse_ok(lambda: whole("rs-atan2-xneg.txt"))
        c("routine rule log (x = -1, the sign bit set): no mark, the rule line 0, 0 and 0 (read, so the keys are present and zero)",
          v is not None and v.ok and v.counts["marked"] == 0 and (v.counts.get("rule_must"), v.counts.get("rule_band"), v.counts.get("must_unmarked")) == (0, 0, 0), why or str(v))
        # a record before the rule: the same log with no rule line, its in-the-rule marks '(off the list)' and the line counting them off the list
        ra = fixture("rs-atan2-rule-all.txt")
        old_ = (ra.replace(rl_of("rs-atan2-rule-all.txt") + "\n", "").replace(" (in the rule: must mark)", " (off the list)")
                .replace("286760 marked (rne 57352, rtz 57352, rdn 57352, rup 57352, rmm 57352), 0 off the list", "286760 marked (rne 57352, rtz 57352, rdn 57352, rup 57352, rmm 57352), 286760 off the list"))
        opa, nA, _ = job("rs-atan2-rule-all.txt")
        v, why = parse_ok(lambda: L2.parse_routine(old_, 0, opa, "all", None, nA * 5, {"encodings": nA, "per_encoding": 5}))
        c("routine rule: a record made BEFORE the rule (the same log with no rule line, the marks '(off the list)' and counted so) is read as it always was: ok, 286,760 off the list, "
          "and no rule_must, rule_band or must_unmarked key (absent is not zero)",
          v is not None and v.ok and v.counts["off_list"] == 286760 and not any(k in v.counts for k in ("rule_must", "rule_band", "must_unmarked"))
          and all(n["rule"] is None and n["off_list"] for n in mk(v)["named"]), why or str(v))
        rule_ln, rule_rtz, off_ln = rl_of("rs-atan2-rule-all.txt"), fixture("rs-atan2-rule-rtz.txt"), rl_of("rs-atan2-range-off.txt")
        pre = "atan2-f32-x3f800000-da86a60d8 all: "
        damages = [
            ("the rule line left out, the MARK lines still in the rule", ra.replace(rule_ln + "\n", ""), opa, "all", "no rule line"),
            ("the rule line twice", ra.replace(rule_ln + "\n", rule_ln + "\n" + rule_ln + "\n"), opa, "all", "routine rule line: 2 lines"),
            ("the rule line of another mode", ra.replace(rule_ln, rule_ln.replace(" all: ", " rtz: ")), opa, "all", "the rule line is for"),
            ("the rule line of another op", ra.replace(rule_ln, rule_ln.replace("x3f800000", "x3f800001")), opa, "all", "the rule line is for"),
            ("a must mark and band that do not sum to the lanes in the rule", ra.replace("286760 in the rule", "286761 in the rule"), opa, "all", "sum to"),
            ("more MARK lines in the rule's must mark than the rule line says", rule_rtz.replace("(must mark 818, band 3278)", "(must mark 0, band 4096)"),
             "atan2-f32-x3fb504f3-da86a60d8", "rtz", "MARK lines in the rule's must mark"),
            ("a rule line for an op that has no rule (exp)", real.replace(marks_line + "\n", marks_line + "\nexp-f32 all: 3 in the rule (must mark 3, band 0), 0 must-mark lanes not marked\n"),
             "exp-f32", "all", "no tiny-quotient rule"),
            ("a MARK line in the rule in a log with no rule line (exp)", real.replace(mark_rup, mark_rup.replace("right", "right (in the rule: band)")), "exp-f32", "all", "no rule line"),
        ]
        for nm_, text, op_, mode_, want in damages:
            try:
                L2.parse_routine_marks(text, op_, mode_)
                got = "accepted"
            except L2.VerdictError as e:
                got = str(e)
            c(f"routine rule damage: {nm_} - refused, naming it", want in got, got[:200])
        # a rule line that claims more lanes in the rule and off the list than were marked, on the real log (the totals are checked, not the lines)
        try:
            L2.parse_routine_marks(rule_rtz.replace("0 off the list, 0 guesses wrong", "10 off the list, 0 guesses wrong"), "atan2-f32-x3fb504f3-da86a60d8", "rtz")
            got = "accepted"
        except L2.VerdictError as e:
            got = str(e)
        c("routine rule damage: 4,096 marked of which 4,096 are in the rule and 10 off the list - refused, naming the lanes in the rule and off the list that are more than the marked",
          "together more than the 4096 marked" in got, got[:200])
        ro = fixture("rs-atan2-range-off.txt")
        oo, nO, _ = job("rs-atan2-range-off.txt")
        c("routine rule damage: 5,120 must-mark lanes not marked where the verdict line has 4,999 flag mismatches - refused (each is a flag mismatch of the tool's), through parse_routine",
          raises(lambda: L2.parse_routine(ro.replace("5120 flag mismatches", "4999 flag mismatches").replace("5120 cases", "5120 cases"), 1, oo, "all", None, nO * 5, {"encodings": nO, "per_encoding": 5}))
          and not raises(lambda: L2.parse_routine(ro, 1, oo, "all", None, nO * 5, {"encodings": nO, "per_encoding": 5})), "")
        # -- the stand-in's lines are the real tool's
        rc, txt = rs_standin(["exp-f32", "0x33fffffb", "0x34000004", "all"], src=src)
        c("routine stand-in: for the box's slice (exp-f32 0x33fffffb..0x34000004 under all) it prints exactly the real tool's lines (rs-exp-all-marks), stderr then stdout, the hashes and times masked",
          rc == 0 and rs_mask(txt) == rs_mask(fixture("rs-exp-all-marks.txt")), "\n".join(rs_mask(txt)[:12]))
        rc, txt = rs_standin(["exp-f32-d043b3bb5", "0x33fffffb", "0x34000004", "rtz"], src=src)
        c("routine stand-in: under one attribute (rtz) it prints the real tool's lines (rs-exp-rtz): one image line, nine cases, the four dashes",
          rc == 0 and rs_mask(txt) == rs_mask(fixture("rs-exp-rtz.txt")), "\n".join(rs_mask(txt)[:10]))
        rc, txt = rs_standin(["list"], src=src)
        list30 = rs_mask(fixture("rs3-list.txt"))[:15] + [f"{nm}-f32-{tok}: images rne rtz rdn rup rmm, digest {d}" for nm, _, tok, d in DOC_N_ROWS]
        c("routine stand-in: `list` prints the real tool's 36 lines (parcels M3NR, M3CR): the fifteen with digests (rs3-list's, the real tool's at M3X2, the first thirteen the older rs-list's), then the 21 rows of "
          "pown, rootn and compound at the seven n (typed in this file, DOC_N_ROWS: the real tool's `list` at parcel M3CR, run on Windows with MPFR 4.2.2 from this tree's own build, n = -2^63 refused there by name) and no `no image` row",
          rc == 0 and rs_mask(txt) == list30 and len(list30) == 36 == 15 + 21 and not any(x.endswith("no image") for x in rs_mask(txt)) and rs_mask(txt)[:len(rs_mask(fixture("rs-list.txt")))] == rs_mask(fixture("rs-list.txt")), txt[:200])
        rc, txt = rs_standin(["exp-f32-d00000000", "0x33fffffb", "0x34000004", "all"], src=src)
        c("routine stand-in: a digest that is not the images' is refused as the real tool refuses it (rs-exp-d-wrong), exit 2, no verdict",
          rc == 2 and rs_mask(txt) == rs_mask(fixture("rs-exp-d-wrong.txt")), txt[:200])
        rc, txt = rs_standin(["exp-f32", "0x33fffffb", "0x34000004", "all"], {"CFT_SOAK_ARTIFACT": RS_ART, "CFT_XRT_TILES": "1"}, src=src)
        c("routine stand-in: with an artifact it prints the DEVICE line the card's log has (rs-card-exp-all-marks, the image path and the timing masked), the rest the same",
          [x for x in rs_mask(txt) if not x.startswith("soaking")] == [x for x in rs_mask(fixture("rs-card-exp-all-marks.txt")) if not x.startswith("soaking")]
          and f"soaking the DEVICE backend: {RS_ART}" in txt and f"soaking the DEVICE backend: {RS_ART}" in fixture("rs-card-exp-all-marks.txt"))
        # each misbehaviour, through the driver's parser
        def via(do, *, mode="all", lo="0x33fffffb", hi="0x34000004", op="exp-f32-d043b3bb5", envx=None):
            with tempfile.TemporaryDirectory() as td:
                sc = os.path.join(td, "sc.json")
                with open(sc, "w") as fh:
                    json.dump([{"leg": "soak", "nth": [1], "do": do}], fh)
                e = {"CFT_STANDIN_SCENARIO": sc, "CFT_STANDIN_STATE": td}
                e.update(envx or {})
                p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_standin.py"), "soak", "--", "host/routine-sweep", op, lo, hi, mode],
                                   capture_output=True, text=True, env=dict(os.environ, **e), timeout=120)
            n = int(hi, 0) - int(lo, 0)
            k = 5 if mode == "all" else 1
            return p.returncode, p.stderr + p.stdout, (n, k)
        for do, want in (("marks", ("ok", 3, 0, 0)), ("offlist", ("ok", 1, 1, 0)), ("wrongguess", ("ok", 1, 0, 1)), ("manymarks", ("ok", 40, 3, 2))):
            rc, txt, (n, k) = via(do)
            v, why = parse_ok(lambda txt=txt, rc=rc, n=n, k=k: L2.parse_routine(txt, rc, "exp-f32-d043b3bb5", "all", None, n * k, {"encodings": n, "per_encoding": k}))
            c(f"routine stand-in `{do}`: parsed ok, {want[1]} marked, {want[2]} off the list, {want[3]} guesses wrong (never a failure of the slice)",
              v is not None and v.ok and (v.counts["marked"], v.counts["off_list"], v.counts["guesses_wrong"]) == want[1:] and rc == 0, why or str(v))
        rc, txt, _ = via("manymarks")
        c("routine stand-in `manymarks`: forty marks, sixteen MARK lines (the tool's limit), so 24 not named",
          txt.count("\n  MARK ") == 16 and "40 marked" in txt and L2.parse_routine_marks(txt, "exp-f32-d043b3bb5", "all")["not_named"] == 24, txt[-300:])
        for do, want in (("nomarks", "found 0"), ("badmarks", "sum to")):
            rc, txt, (n, k) = via(do)
            try:
                L2.parse_routine(txt, rc, "exp-f32-d043b3bb5", "all", None, n * k, {"encodings": n, "per_encoding": k})
                got = "accepted"
            except L2.VerdictError as e:
                got = str(e)
            c(f"routine stand-in `{do}`: refused by the marks parser, naming it", want in got, got[:160])
        for do, want in (("fail", "value mismatches"), ("mismatch", "value mismatches")):
            rc, txt, (n, k) = via(do)
            v, why = parse_ok(lambda txt=txt, rc=rc, n=n, k=k: L2.parse_routine(txt, rc, "exp-f32-d043b3bb5", "all", None, n * k, {"encodings": n, "per_encoding": k}))
            c(f"routine stand-in `{do}`: a failing verdict (ok False, exit 1) with a MISMATCH line", v is not None and not v.ok and rc == 1 and "  MISMATCH " in txt, why or str(v))
        for do in ("short", "shortcase", "badenc"):
            rc, txt, (n, k) = via(do)
            c(f"routine stand-in `{do}`: refused by the soak's cover rule, as for the other exhaustive tools",
              raises(lambda txt=txt, rc=rc, n=n, k=k: L2.parse_routine(txt, rc, "exp-f32-d043b3bb5", "all", None, n * k, {"encodings": n, "per_encoding": k})))
        for do, want in (("digest", "names digest"), ("noimage", "cannot read")):
            rc, txt, (n, k) = via(do)
            c(f"routine stand-in `{do}`: exit 2 with the tool's refusal ({want}) and no verdict line - a parse_error", rc == 2 and want in txt
              and raises(lambda txt=txt, rc=rc, n=n, k=k: L2.parse_routine(txt, rc, "exp-f32-d043b3bb5", "all", None, n * k, {"encodings": n, "per_encoding": k})), txt[-200:])
        c("routine stand-in: the refusals' texts are the tool's (host/tools/routine_sweep.c prints 'names digest' and 'cannot read %s' and the image files end .cftp)",
          not source_has("host/tools/routine_sweep.c", "%s names digest %08lx, the images' digest is %08lx", "cannot read %s", '"cftp"'))
        c("routine marks: the patterns quote the tool's printf lines (the marks line, a MARK line and the timing line), at the lines the library's comment cites",
          not source_has("host/tools/routine_sweep.c", "%s %s: %llu marked (rne %s, rtz %s, rdn %s, rup %s, rmm %s), %llu off the list, %llu guesses wrong",
                         '"  MARK %s a=0x%08lx guess=0x%08lx %s%s\\n"', "%s %s: device %.3f s, oracle %.3f s, %lu lanes a call", "#define SHOW 16"))
    return out

def routine_pow_checks(src: str = HERE) -> list:
    """The pow family's marks and exact line (parcel M3X2): parse_routine_marks and parse_routine on the real logs of the tool (rs3-*), every damage of the exact line and of the MARK lines it must
    refuse, the exact line absent for the other thirteen, the stand-in's lines held to the real ones for the pow ops, each of its misbehaviours through the parser, and the tool's printf lines
    quoted at the text the library's comment cites."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    index = fixture_index()
    with lib_from(src) as L2:
        raises = lambda fn: raises_in(L2, fn)               # noqa: E731
        parse_ok = lambda fn: parse_ok_in(L2, fn)           # noqa: E731
        mk = lambda v: (v.extra.get("marks") if v is not None else None) or {"by_attr": {}, "named": [], "not_named": None}      # noqa: E731

        def job(nm):
            op, lo, hi, mode = fixture_job(index, nm)
            return op, hi - lo, mode

        def whole(nm, text=None, rc=None):
            op, n, mode = job(nm)
            k = 5 if mode == "all" else 1
            return L2.parse_routine(text if text is not None else fixture(nm), index[nm][0] if rc is None else rc, op, mode, None, n * k, {"encodings": n, "per_encoding": k})
        v, why = parse_ok(lambda: whole("rs3-pow-y-exact-all.txt"))
        c("routine real log (pow, y = 2 fixed, 256 x from 3.0 under all): passes - 1,280 cases, 256 encodings - with 5 marked (one under each attribute), 0 off the list, 5 guesses wrong, "
          "5 marked on an exact lane (counts.exact_marked), every named lane (exact lane) and the guesses compared",
          v is not None and v.ok and v.counts == {"cases": 1280, "value_mismatches": 0, "flag_mismatches": 0, "encodings": 256, "skipped": 0, "marked": 5, "off_list": 0, "guesses_wrong": 5, "exact_marked": 5}
          and mk(v)["by_attr"] == {"rne": 1, "rtz": 1, "rdn": 1, "rup": 1, "rmm": 1} and mk(v)["not_named"] == 0 and len(mk(v)["named"]) == 5
          and all(n["exact"] and n["lane"] == 0x40400000 and not n["off_list"] and n["wrong"] for n in mk(v)["named"]), why or str(v))
        v, why = parse_ok(lambda: whole("rs3-pow-x-all.txt"))
        c("routine real log (pow, x = 2 fixed, 256 y from 1.0 under all): passes with 0 marked, 0 on an exact lane (the exact line is there and says 0)",
          v is not None and v.ok and v.counts["marked"] == 0 and v.counts["exact_marked"] == 0 and v.counts["encodings"] == 256 and "marked on an exact lane" in fixture("rs3-pow-x-all.txt"), why or str(v))
        v, why = parse_ok(lambda: whole("rs3-pow-y-exact-rtz.txt"))
        c("routine real log (the same slice under rtz alone): 256 cases, 1 marked (rtz 1, the other four `-`), 1 on an exact lane",
          v is not None and v.ok and v.counts["cases"] == 256 and v.counts["marked"] == 1 and v.counts["exact_marked"] == 1
          and mk(v)["by_attr"] == {"rne": None, "rtz": 1, "rdn": None, "rup": None, "rmm": None}, why or str(v))
        # damage of the exact line and its MARK lines, each on the real log
        nm = "rs3-pow-y-exact-all.txt"
        op, n, mode = job(nm)
        real = fixture(nm)
        damage = {
            "the exact line gone": re.sub(r"^.*marked on an exact lane\n", "", real, flags=re.M),
            "the exact count above the total": real.replace(": 5 marked on an exact lane", ": 6 marked on an exact lane"),
            "the exact count and the off-list count above the total": real.replace("0 off the list", "1 off the list"),
            "the exact line gone from a log with no mark at all": None,
            "the exact line of another op": real.replace(f"{op} all: 5 marked on", f"{op}0 all: 5 marked on"),
            "the exact line of another mode": real.replace(f"{op} all: 5 marked on", f"{op} rtz: 5 marked on"),
            "a second exact line": real + f"{op} all: 5 marked on an exact lane\n",
            "an exact lane's MARK line without its suffix": real.replace(" (exact lane)", "", 1),
            "a MARK line fewer": real.replace("  MARK rup", "  MARKX rup", 1),
            "the exact count lower than the MARK lines it names": real.replace(": 5 marked on an exact lane", ": 4 marked on an exact lane"),
        }
        nx_op, _nn, _nm = job("rs3-pow-x-all.txt")
        no_marks = fixture("rs3-pow-x-all.txt")
        damage["the exact line gone from a log with no mark at all"] = None
        for what, t in damage.items():
            if t is None:       # judged on the log of the slice that marks nothing, where no MARK line can give the line's absence away
                c(f"routine exact damage: {what} - refused by the marks parser",
                  raises(lambda: L2.parse_routine_marks(re.sub(r"^.*marked on an exact lane\n", "", no_marks, flags=re.M), nx_op, "all")) and not raises(lambda: L2.parse_routine_marks(no_marks, nx_op, "all")), what)
                continue
            c(f"routine exact damage: {what} - refused by the marks parser",
              raises(lambda t=t: L2.parse_routine_marks(t, op, "all")) and not raises(lambda: L2.parse_routine_marks(real, op, "all")), what)
        c("routine exact damage: an exact count of 6 over 5 marked, with no off-list lane, on the pow log with no mark (0 marked, 1 exact) - refused: the exact count is held to the total by itself",
          raises(lambda: L2.parse_routine_marks(no_marks.replace(": 0 marked on an exact lane", ": 1 marked on an exact lane"), nx_op, "all")))
        e_exp = fixture("rs-exp-all-marks.txt") + "exp-f32 all: 3 marked on an exact lane\n"
        c("routine exact damage: an exact line in the log of exp (an op that has none) - refused, and the real exp log is read as it was",
          raises(lambda: L2.parse_routine_marks(e_exp, "exp-f32", "all")) and not raises(lambda: L2.parse_routine_marks(fixture("rs-exp-all-marks.txt"), "exp-f32", "all")))
        c("routine exact damage: an exact line saying 0 in the log of exp (an op that has none), where no MARK line gives it away - refused",
          raises(lambda: L2.parse_routine_marks(fixture("rs-exp-all-marks.txt") + "exp-f32 all: 0 marked on an exact lane\n", "exp-f32", "all")))
        c("routine exact damage: an exact-lane MARK suffix in the log of exp - refused",
          raises(lambda: L2.parse_routine_marks(fixture("rs-exp-all-marks.txt").replace("  MARK rtz a=0x33ffffff guess=0x3f800000 right", "  MARK rtz a=0x33ffffff guess=0x3f800000 right (exact lane)"), "exp-f32", "all")))
        c("routine exact damage: a rule line for pow (the tiny-quotient rule is atan2's alone) - refused",
          raises(lambda: L2.parse_routine_marks(real + f"{op} all: 5 in the rule (must mark 5, band 0), 0 must-mark lanes not marked\n", op, "all")))
        c("routine exact: the old logs of atan2 and exp are read as before - no key `exact` in their counts (rs-exp-all-marks), and the pow log's keys are the old ones plus exact_marked",
          "exact_marked" not in whole("rs-exp-all-marks.txt").counts and "exact_marked" in whole(nm).counts)
        c("routine exact: routine_has_exact is the pow family's four-name rule (pow, powr, pown, rootn, compound op words), and no other op's",
          all(L2.routine_has_exact(f"{k}-f32-x3f800000-d00000000") for k in ("pow", "powr")) and all(L2.routine_has_exact(f"{k}-f32-n3") for k in ("pown", "rootn", "compound"))
          and not any(L2.routine_has_exact(f"{k}-f32") for k in ("exp", "atan", "log1p")) and not L2.routine_has_exact("atan2-f32-x3f800000-da86a60d8") and not L2.routine_has_exact("powx"))
        # the tool's own printf lines, at the text the library cites
        c("routine exact: the patterns quote the tool's printf lines (the exact line, the exact-lane MARK suffix and its budget of sixteen)",
          not source_has("host/tools/routine_sweep.c", '"%s %s: %llu marked on an exact lane\\n"', '" (exact lane)"', "shown_e++ < SHOW"))
        # the stand-in prints the real tool's lines for the pow ops
        rc, txt = rs_standin(["pow-f32-y40000000-d7043fd38", "0x40400000", "0x40400100", "all"], src=src)
        c("routine stand-in: for the pow slice at y = 2 (rs3-pow-y-exact-all) it prints exactly the real tool's lines (the hashes, instruction counts and times masked), the exact line included",
          rc == 0 and [x for x in rs_mask(txt) if not x.startswith("image ")] == [x for x in rs_mask(fixture("rs3-pow-y-exact-all.txt")) if not x.startswith("image ")], "\n".join(rs_mask(txt)[:14]))
        rc, txt = rs_standin(["pow-f32-x40000000-d7043fd38", "0x3f800000", "0x3f800100", "all"], src=src)
        c("routine stand-in: for the pow slice at x = 2 with no mark (rs3-pow-x-all) it prints the real tool's lines, the exact line saying 0",
          rc == 0 and [x for x in rs_mask(txt) if not x.startswith("image ")] == [x for x in rs_mask(fixture("rs3-pow-x-all.txt")) if not x.startswith("image ")], "\n".join(rs_mask(txt)[:14]))
        rc, txt = rs_standin(["pow-f32-y40000000-d7043fd38", "0x40400000", "0x40400100", "rtz"], src=src)
        c("routine stand-in: the same slice under rtz (rs3-pow-y-exact-rtz): one image line, the four dashes, one mark",
          rc == 0 and [x for x in rs_mask(txt) if not x.startswith("image ")] == [x for x in rs_mask(fixture("rs3-pow-y-exact-rtz.txt")) if not x.startswith("image ")], "\n".join(rs_mask(txt)[:10]))
        # (the fixture is the real tool's refusal of pown at M3X2, when pown had no image: the shape of a name with no image, which compound at an n with no row has now)
        for fname, args in (("rs3-refuse-pown-no-image.txt", ["compound-f32-n4", "0", "5", "all"]),):
            rc, txt = rs_standin(args, src=src)
            c(f"routine stand-in (parcel M3CR): compound at n = 4, which has no row and no image, is refused as the real tool refuses a name with no image ({fname}, pown's at M3X2): exit 2, "
              f"'cannot read ...compound-n4-fp32-rne.cftp', no verdict",
              rc == 2 and "compound-n4-fp32-rne.cftp" in txt and "pown-n3-fp32-rne.cftp" in fixture(fname) and "cannot read" in txt and "cannot read" in fixture(fname)
              and " cases," not in txt, txt[:200])
        rc, txt = rs_standin(["compound-f32-n3-d7bb31722", "0", "5", "all"], src=src)
        c("routine stand-in (parcel M3CR): compound at n = 3 with its row's digest runs (exit 0, 25 cases = 5 encodings x the five attributes of `all`, 0 skipped), and with another digest is refused by "
          "the digest, naming the images' own, 7bb31722",
          rc == 0 and "25 cases, 0 value mismatches, 0 flag mismatches, 5 encodings, 0 skipped" in txt
          and rs_standin(["compound-f32-n3-d00000000", "0", "5", "all"], src=src)[0] == 2
          and "the images' digest is 7bb31722" in rs_standin(["compound-f32-n3-d00000000", "0", "5", "all"], src=src)[1], txt[:200])
        rc, txt = rs_standin(["pown-f32-n3-d70850195", "0", "5", "all"], src=src)
        c("routine stand-in (parcel M3NR): pown at n = 3 with its row's digest runs (exit 0, a verdict of 25 cases = 5 encodings x the five attributes of `all`: the stand-in's own count, card_stress_standin.py's `cases = enc * len(attrs)`; the real tool's run on 2026-11-26 was `pown-f32-n3-d70850195 0 5 rne`, ONE attribute, 5 cases, 0 mismatches, a different slice and mode, so the two counts are not compared); pown at n = 4, which has no row and "
          "no image, is refused `cannot read ...pown-n4-fp32-rne.cftp`; and pown n = 3 with another digest is refused by the digest, naming the images' own (the tool's wording)",
          rc == 0 and "25 cases, 0 value mismatches, 0 flag mismatches, 5 encodings, 0 skipped" in txt
          and rs_standin(["pown-f32-n4", "0", "5", "all"], src=src)[0] == 2 and "pown-n4-fp32-rne.cftp" in rs_standin(["pown-f32-n4", "0", "5", "all"], src=src)[1]
          and rs_standin(["pown-f32-n3-d00000000", "0", "5", "all"], src=src)[0] == 2
          and "the images' digest is 70850195" in rs_standin(["pown-f32-n3-d00000000", "0", "5", "all"], src=src)[1], txt[:200])
        # each misbehaviour of the stand-in for a pow op, through the driver's parser
        POP = "pow-f32-y40000000-d7043fd38"

        def via(do, *, mode="all", lo="0x40400000", hi="0x40400100", op=POP):
            with tempfile.TemporaryDirectory() as td:
                sc = os.path.join(td, "sc.json")
                with open(sc, "w") as fh:
                    json.dump([{"leg": "soak", "nth": [1], "do": do}], fh)
                e = {"CFT_STANDIN_SCENARIO": sc, "CFT_STANDIN_STATE": td}
                p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_standin.py"), "soak", "--", "host/routine-sweep", op, lo, hi, mode],
                                   capture_output=True, text=True, env=dict(os.environ, **e), timeout=120)
            n = int(hi, 0) - int(lo, 0)
            return p.returncode, p.stderr + p.stdout, (n, 5 if mode == "all" else 1)
        parse = lambda txt, rc, n, k: L2.parse_routine(txt, rc, POP, "all", None, n * k, {"encodings": n, "per_encoding": k})        # noqa: E731
        for do, want in (("marks", (3, 0, 0, 3)), ("offlist", (1, 1, 0, 0)), ("wrongguess", (1, 0, 1, 1)), ("exactmarks", (3, 0, 0, 3)), ("manymarks", (40, 3, 2, 37))):
            rc, txt, (n, k) = via(do)
            v, why = parse_ok(lambda txt=txt, rc=rc, n=n, k=k: parse(txt, rc, n, k))
            c(f"routine stand-in (pow) `{do}`: parsed ok, {want[0]} marked, {want[1]} off the list, {want[2]} guesses wrong, {want[3]} on an exact lane (never a failure of the slice)",
              v is not None and v.ok and rc == 0 and (v.counts["marked"], v.counts["off_list"], v.counts["guesses_wrong"], v.counts["exact_marked"]) == want, why or str(v))
        rc, txt, _ = via("manymarks")
        c("routine stand-in (pow) `manymarks`: 40 marks, 37 on an exact lane: sixteen exact-lane MARK lines and the three off-list ones (their own budgets, so the off-list ones are not hidden "
          "behind the exact ones), 21 not named",
          txt.count("(exact lane)") == 16 and txt.count("(off the list)") == 3 and "40 marked" in txt and "37 marked on an exact lane" in txt
          and L2.parse_routine_marks(txt, POP, "all")["not_named"] == 21, txt[-300:])
        for do, want in (("exactmissing", "no exact line"), ("nomarks", "found 0"), ("badmarks", "sum to")):
            rc, txt, (n, k) = via(do)
            try:
                parse(txt, rc, n, k)
                got = "accepted"
            except L2.VerdictError as e:
                got = str(e)
            c(f"routine stand-in (pow) `{do}`: refused by the marks parser, naming it", want in got, got[:160])
        for do in ("fail", "mismatch"):
            rc, txt, (n, k) = via(do)
            v, why = parse_ok(lambda txt=txt, rc=rc, n=n, k=k: parse(txt, rc, n, k))
            c(f"routine stand-in (pow) `{do}`: a failing verdict (ok False, exit 1) with a MISMATCH line", v is not None and not v.ok and rc == 1 and "  MISMATCH " in txt, why or str(v))
        for do in ("short", "shortcase", "badenc"):
            rc, txt, (n, k) = via(do)
            c(f"routine stand-in (pow) `{do}`: refused by the soak's cover rule", raises(lambda txt=txt, rc=rc, n=n, k=k: parse(txt, rc, n, k)))
        for do, want in (("digest", "names digest"), ("noimage", "cannot read")):
            rc, txt, (n, k) = via(do)
            c(f"routine stand-in (pow) `{do}`: exit 2 with the tool's refusal ({want}) and no verdict - a parse_error", rc == 2 and want in txt and raises(lambda txt=txt, rc=rc, n=n, k=k: parse(txt, rc, n, k)), txt[-200:])
        # the stand-in's op grammar is the tool's: the op words the tool refuses are none of its ops (its pattern is the library's, held above) and the library's refuses them too
        import importlib.util as _iu
        _sp = _iu.spec_from_file_location("rs_standin_copy2", os.path.join(src, "card_stress_standin.py"))
        _sm = _iu.module_from_spec(_sp)
        _sp.loader.exec_module(_sm)
        bad_ops = ("pow-f32-x3f800000-y40000000", "pow-f32", "pow-f32-n3", "pown-f32-x3f800000", "atan2-f32-y3f800000", "pown-f32-n03", "rootn-f32-y3f800000")
        c("routine stand-in: the op words the tool's grammar refuses (both -x and -y, none, -n on pow, -x on pown, -y on atan2, a leading zero) are matched by neither the stand-in's pattern nor the library's",
          not any(_sm.ROUTINE_OP.match(o) or L2.ROUTINE_OP.match(o) for o in bad_ops), str([o for o in bad_ops if _sm.ROUTINE_OP.match(o)]))
        # the real logs of the refusals (rs3-refuse-*) are exit 2 with no verdict line and a message that names the rule
        for fname, word in (("rs3-refuse-x-and-y.txt", "exactly one"), ("rs3-refuse-n-on-pow.txt", "only pown, rootn and compound take -n"), ("rs3-refuse-y-on-atan2.txt", "only pow and powr take -y"),
                            ("rs3-refuse-pown-past-int64.txt", "does not fit int64"), ("rs3-refuse-rootn-zero.txt", "n = 0"), ("rs3-refuse-pow-no-suffix.txt", "exactly one of"),
                            ("rs3-refuse-pown-no-image.txt", "cannot read")):
            t = fixture(fname)
            c(f"routine real log ({fname}): exit {index[fname][0]}, the tool's message names the rule ({word!r}) and there is no verdict line",
              index[fname][0] == 2 and word in t and L2.SOAK_LINE.search(t) is None, t[:160])
    return out


def routine_driver_checks(env: Env, src: str = HERE) -> list:
    """The driver's side, in-process (parcel M4X2): the routine items in the run's catalog only with --mpfr-prefix, the plan of a slice (argv, cover, expected cases, the group in
    its record), no -cN tool under --sweep-chunk, the guard's rule for a routine-sweep that holds an image, and the host pool never planning a routine item."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    tmp = tempfile.mkdtemp(prefix="cs-m4x2-")
    try:
        good = fake_mpfr_prefix(os.path.join(tmp, "pin"))
        op = "exp-f32-d043b3bb5"
        with driver_from(src, ["--mpfr-prefix", good]) as (mod, d, L2):
            d.items = d.catalog()
            q = mod.Image("quad", "/box/quad.xclbin", 4, "u50-rev8-quad", None)
            j = d.plan_wave(q, 3600, 1, [f"{op}-all"])[0]
            b = d.soak_binary(j["item"])
            c("routine plan: the first slice of exp-f32-d043b3bb5-all is `routine-sweep exp-f32-d043b3bb5 <lo> <hi> all` from the build's host/routine-sweep, five checks an encoding "
              "(cases 5 x E, E encodings, covered by the rule), reach tile, and the record says group routine",
              j["argv"] == [b, op, str(j["lo"]), str(j["hi"]), "all"] and b.replace("\\", "/").endswith("host/routine-sweep") and j["lo"] == 0
              and j["cover"] == {"encodings": j["hi"] - j["lo"], "per_encoding": 5} and j["expected"] == 5 * (j["hi"] - j["lo"])
              and j["sweep"]["reach"] == "tile" and j["sweep"].get("group") == "routine" and j["sweep"]["op"] == op and j["sweep"]["mode"] == "all", str(j["argv"]))
            d.intervals[f"{op}-all"] = [(0, (1 << 32) - 77)]
            j = d.plan_wave(q, 3600, 1, [f"{op}-all"])[0]
            c("routine plan: its last slice ends exactly at 2^32", (j["lo"], j["hi"]) == ((1 << 32) - 77, 1 << 32))
            k = d.plan_wave(q, 3600, 1, ["sqrt32-rne"])[0]
            c("routine plan: an older item's slice record has no `group` (no older item's record gains a field), and the host pool never plans a routine item (they reach the tile)",
              "group" not in k["sweep"] and d.plan_wave(d.cpu, 3600, 1, [f"{op}-all"], L2.HOST) == [])
        with driver_from(src, ["--mpfr-prefix", good, "--sweep-chunk", "16384"]) as (mod, d, L2):
            d.items = d.catalog()
            q = mod.Image("quad", "/box/quad.xclbin", 4, "u50-rev8-quad", None)
            j = d.plan_wave(q, 3600, 1, [f"{op}-all"])[0]
            w = d.plan_wave(q, 3600, 1, ["div256-hard-rtz"])[0]
            c("routine plan: under --sweep-chunk a routine slice runs the one routine-sweep (no -cN build exists: the tool has no pass size), while a divsqrt slice runs divsqrt-soak-c16384",
              d.soak_binary(j["item"]).replace("\\", "/").endswith("host/routine-sweep") and d.soak_binary(w["item"]).replace("\\", "/").endswith("host/divsqrt-soak-c16384")
              and j["argv"][0] == d.soak_binary(j["item"]))
        with driver_from(src) as (mod, d, L2):
            d.items = d.catalog()
            q = mod.Image("quad", "/box/quad.xclbin", 4, "u50-rev8-quad", None)
            c("routine plan: without --mpfr-prefix a routine item is never planned (it is not in the run's catalog: the 125)",
              len(d.catalog()) == 125 and d.plan_wave(q, 3600, 1, [f"{op}-all"]) == [] and d.mpfr_flags() == [])
        # the guard: a routine-sweep that holds an image is a card user, by its environment as the soaks are, and by an xclbin argument
        if not POSIX:
            skip("routine guard", "needs POSIX (a process's environment is read from /proc)")
        else:
            with driver_from(src) as (mod, d, L2):
                script = os.path.join(tmp, "routine-sweep")
                with open(script, "w") as fh:
                    fh.write("#!/bin/sh\nsleep 20\n")
                os.chmod(script, 0o755)
                procs = []
                try:
                    for art in ("/i/q.xclbin", None):
                        e = dict(os.environ)
                        e.pop("CFT_SOAK_ARTIFACT", None)
                        if art:
                            e["CFT_SOAK_ARTIFACT"] = art
                        procs.append(subprocess.Popen([script, op, "0", "1", "all"], env=e))
                    time.sleep(0.5)
                    held = mod.card_user({"pid": procs[0].pid, "ppid": 0, "args": [script, op, "0", "1", "all"]})
                    free = mod.card_user({"pid": procs[1].pid, "ppid": 0, "args": [script, op, "0", "1", "all"]})
                    c("routine guard: a routine-sweep whose environment holds CFT_SOAK_ARTIFACT IS a card user (named by the image), one without it is NOT, and an xclbin argument makes it one "
                      "(and a software run, `-`-less, is not)", bool(held) and "q.xclbin" in held and free is None
                      and bool(mod.card_user({"pid": 0, "ppid": 0, "args": ["host/routine-sweep", "/i/q.xclbin"]}))
                      and mod.card_user({"pid": 0, "ppid": 0, "args": ["host/routine-sweep", op, "0", "1", "all"]}) is None, f"{held} {free}")
                finally:
                    for p in procs:
                        p.kill()
                        p.wait()
    except Exception as e:                      # a driver that cannot be driven this way is a red check, not a crash
        c("routine driver: the driver could be driven in-process", False, repr(e))
    finally:
        rmtree_force(tmp)
    return out


ROUTINE_SERVED = list(DOC_ROUTINE_NAMES)          # the 21 items: exp..tan (index 0..8), atan, asin, acos, then atan2 at its nine x


def scn_routine_items(env: Env, src: str = HERE) -> list:
    """The 21 routine items named by --sweep-items and served by the driver against the stand-in, with --mpfr-prefix: exp covered whole and its whole-space event, every slice's
    record carrying the marks, the times and the group, the lane exp marks found in its slice, the run stopped on STOP; the report's routine block, group line and rates bucket; the
    reducer on a copy; and, without --mpfr-prefix, exp and tan (two of the 21) refused by name."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    pfx = fake_mpfr_prefix(os.path.join(env.tmp, "routine-pin"))
    expn = ROUTINE_SERVED[0]
    r = start_driver(env, "routineitems", ["--until", until(300), "--mpfr-prefix", pfx, "--sweep-items", ",".join(ROUTINE_SERVED)] + SWEEP_ALL_BASE, src=src, to_file=True)

    def complete():
        iv = L.sweep_coverage(r.recs)[0]
        return bool(iv.get(expn)) and L.first_gap(iv[expn], 1 << 32) is None

    done = wait_for(complete, 240, 0.5)
    stop_run(r)
    r.finish(90)
    legs = r.legs(kind="sweep")
    c("routine items: exp was served to the end of 2^32, every slice of the run passed, and the run stopped on STOP",
      done and r.rc == 0 and bool(legs) and all(x["status"] == "pass" for x in legs), f"done {done}, rc {r.rc}, {sorted({x['status'] for x in legs})}")
    mine = sorted((x for x in legs if x["sweep"]["item"] == expn), key=lambda x: x["sweep"]["lo"])
    c("routine items: exp's slices tile [0, 2^32) once, each slice's verdict covering its encodings with exactly five checks each and none skipped, its expected cases and encodings recorded, "
      "on the quad (reach tile), in group routine, and recording no pass size (the tool has none)",
      bool(mine) and mine[0]["sweep"]["lo"] == 0 and mine[-1]["sweep"]["hi"] == 1 << 32
      and all(a["sweep"]["hi"] == b["sweep"]["lo"] for a, b in zip(mine, mine[1:]))
      and all(dg(x, "counts", "encodings") == x["sweep"]["hi"] - x["sweep"]["lo"] == dg(x, "sweep", "expected_encodings")
              and dg(x, "counts", "cases") == 5 * dg(x, "counts", "encodings") == dg(x, "sweep", "expected_cases") and dg(x, "counts", "skipped") == 0
              and (x["image"], x["sweep"]["reach"], x["sweep"].get("group")) == ("quad", "tile", "routine") and "batch" not in x["sweep"] and "chunk" not in x["sweep"]
              for x in mine), f"{len(mine)} slices")
    c("routine items: every routine slice's record carries the marks in its counts (marked, off_list, guesses_wrong), its extra (marks by attribute, the named lanes, how many are not "
      "named; times: device s, oracle s, lanes a call), and no other kind of slice's record has them",
      all(all(isinstance(dg(x, "counts", k), int) for k in ("marked", "off_list", "guesses_wrong")) and isinstance(dg(x, "extra", "marks", "by_attr"), dict)
          and dg(x, "extra", "marks", "not_named") == 0 and isinstance(dg(x, "extra", "times", "device_s"), float) for x in legs), str(legs[0].get("counts")))
    lane = [x for x in mine if x["sweep"]["lo"] <= 0x33ffffff < x["sweep"]["hi"]]
    others = [x for x in mine if x not in lane]
    c("routine items: exactly one slice of exp holds the lane 0x33ffffff, and it alone has the three marks the real tool finds there (rtz 1, rdn 1, rup 1, right, on the list; the stand-in's copy of "
      "the box's figures), the others none", len(lane) == 1 and dg(lane[0], "counts", "marked") == 3 and dg(lane[0], "extra", "marks", "by_attr") == {"rne": 0, "rtz": 1, "rdn": 1, "rup": 1, "rmm": 0}
      and [(n["attr"], n["lane"]) for n in dg(lane[0], "extra", "marks", "named")] == [("rtz", 0x33ffffff), ("rdn", 0x33ffffff), ("rup", 0x33ffffff)]
      and all(dg(x, "counts", "marked") == 0 for x in others), f"{len(lane)} {dg(lane[0], 'counts') if lane else None}")
    ev = r.events("whole_space_ok")
    c("routine items: the whole-space check ran for exp and found its slices adding up to 5 x 2^32 cases and 0 skipped, and found no mismatch anywhere",
      [e["item"] for e in ev if e["item"] == expn] == [expn] and not r.events("whole_space_mismatch")
      and next(e for e in ev if e["item"] == expn)["cases"] == 5 << 32 and next(e for e in ev if e["item"] == expn)["skipped"] == 0, str([e["item"] for e in ev]))
    served = {x["sweep"]["item"] for x in legs}
    c("routine items: all 21 items were served (each at least one slice) in the quad's tiles, and the run's status file has a `routine` line with their marks",
      served == set(ROUTINE_SERVED) and bool(re.search(r"^routine    \d+ slice\(s\) of the routine items: marked \d+ \(off the list 0, guesses wrong 0\)",
                                                          read_bytes(os.path.join(r.out, "status.txt")).decode("utf-8", "replace"), re.M)), str(sorted(served)))
    log0 = log_text(r, mine[0]) if mine else ""
    c("routine items: a routine job was handed CFT_SWEEP_IMAGES (the run's images directory: the dry run names one, sweep-images-dry, in the run's own output directory) and, on the quad, "
      "CFT_SOAK_ARTIFACT and its tile",
      f"standin: env CFT_SWEEP_IMAGES={os.path.join(os.path.abspath(r.out), 'sweep-images-dry')}" in log0 and "standin: env CFT_SOAK_ARTIFACT=" in log0
      and "CFT_SOAK_ARTIFACT=<unset>" not in log0, log0[:400])
    # the report
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), r.out, "--no-write", "--json", os.path.join(env.tmp, "routine-report.json")],
                       capture_output=True, text=True, timeout=120)
    t = p.stdout
    try:
        rj = json.loads(read_bytes(os.path.join(env.tmp, "routine-report.json")))
    except ValueError:
        rj = {}
    rr = ((rj.get("sweep") or {}).get("routine") or [])
    exp_r = next((x for x in rr if x["item"] == expn), {})
    n_exp = len(mine)
    c("routine items: the report states the routine group on a line of its own and the sentence naming the groups, no base group line (the run served routine items alone), the 21 rows with "
      "the format fp32 in their last column",
      p.returncode == 0 and re.search(r"^  group routine: \d+ exhaustive item\(s\) seen; covered \d+ of \d+ encodings", t, re.M) and "  group base:" not in t
      and "group routine is the routine sweeps' items" in t and re.search(rf"^  {re.escape(expn)}\s+\d+.*\s+tile\s+fp32$", t, re.M), t[t.find("exhaustive items"):][:900])
    c("routine items: the report's routine block gives exp's claim, its slices, its marks by attribute (rne 0, rtz 1, rdn 1, rup 1, rmm 0), nothing off the list or wrong, none not named, the "
      "three lanes the tool named and the device and oracle seconds summed - and --json says the same under sweep.routine, with the named lanes only where they were off the list or wrong (none)",
      f"    {expn}: every fp32 x through exp as the compiled program (its images' digest 043b3bb5)" in t
      and f"{n_exp} slice(s); marked 3 (rne 0, rtz 1, rdn 1, rup 1, rmm 0); off the list 0; guesses wrong 0; marks no MARK line named 0; device " in t
      and exp_r.get("slices") == n_exp and exp_r.get("marked") == 3 and exp_r.get("by_attr") == {"rne": 0, "rtz": 1, "rdn": 1, "rup": 1, "rmm": 0} and exp_r.get("named") == []
      and exp_r.get("named_other") == 3 and exp_r.get("not_named") == 0 and isinstance(exp_r.get("device_s"), float), t[t.find("a routine item"):][:900])
    lo_ = (rj.get("rates") or {}).get("left_out") or {}
    c("routine items: the rates leave the routine slices out in a bucket of their own (`routine`, listed with its reason), the buckets still adding to the sweep legs seen, and no rate row is "
      "made of a routine slice", lo_.get("routine") == len(legs) and sum(lo_.values()) == (rj.get("rates") or {}).get("seen") and not (rj.get("rates") or {}).get("rows")
      and re.search(r"^  routine: \d+ - a routine-sweep slice", t, re.M) is not None, str(lo_))
    # the nightly page's reducer on a copy with the dry-run flag turned off
    rp = os.path.join(src, "card_stress_progress.py")
    cp = os.path.join(env.tmp, "routine-reduce")
    os.makedirs(cp, exist_ok=True)
    with open(os.path.join(r.out, "metrics.jsonl"), encoding="utf-8") as fh:
        recs = [json.loads(x) for x in fh if x.strip()]
    for x in recs:
        if x.get("type") == "run_start":
            x["settings"]["dry_run"] = False
    with open(os.path.join(cp, "metrics.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(json.dumps(x, separators=(",", ":")) + "\n" for x in recs))
    q = subprocess.run([sys.executable, "-B", "-I", rp, cp, "--commit", "none"], capture_output=True, text=True, timeout=120)
    try:
        dj = json.loads(q.stdout)
    except ValueError:
        dj = {}
    sv = [k for k in (dj.get("now") or {}).get("classes", []) if k["served"]]
    c("routine items: with the flag turned off in a copy, the reducer reads the driver's own routine records: one served class (the tile's), the 21 rows each with format fp32 and group routine, "
      "the routine group alone in the class's groups and totals, and the night's `after.groups` written (a class with a routine row served has it)",
      q.returncode == 0 and len(sv) == 1 and sv[0]["kind"] == "tile" and {x["item"]: (x["format"], x["group"]) for x in sv[0]["items"]} == {n: ("fp32", "routine") for n in ROUTINE_SERVED}
      and [(g["group"], g["items"]) for g in sv[0]["groups"]] == [("routine", len(ROUTINE_SERVED))]
      and sorted(((dj.get("nights") or [{}])[-1].get("after") or {}).get("groups", {}).get(sv[0]["id"], {})) == ["routine"], f"rc {q.returncode}: {q.stderr[-200:]} {str(sv)[:300]}")
    # without --mpfr-prefix: refused by name
    r2 = start_driver(env, "routinerefused", ["--until", until(300), "--sweep-items", f"{ROUTINE_SERVED[0]},{ROUTINE_SERVED[8]},rint64-class-rne"] + SWEEP_ALL_BASE, src=src, to_file=True)
    done2 = wait_for(lambda: bool(L.sweep_coverage(r2.recs)[0].get("rint64-class-rne")), 120, 0.5)
    stop_run(r2)
    r2.finish(90)
    sk = r2.legs(kind="sweep", status="skipped")
    iv2, served2 = L.sweep_coverage(r2.recs)[:2]
    c("routine refused: a routine item named in a run without --mpfr-prefix is ONE skipped sweep leg naming it, image '-', the reason saying `a routine item` (not `a wide item`), "
      "refused: no-mpfr-prefix and group routine in its sweep; neither ran or is covered; the older item beside them was served; the run exits 0",
      done2 and r2.rc == 0 and sorted(x["sweep"]["item"] for x in sk) == sorted([ROUTINE_SERVED[0], ROUTINE_SERVED[8]])
      and all(x["image"] == "-" and "a routine item, REFUSED: no --mpfr-prefix" in (x["reason"] or "") and "wide item" not in (x["reason"] or "")
              and dg(x, "sweep", "refused") == "no-mpfr-prefix" and dg(x, "sweep", "group") == "routine" for x in sk)
      and not any(x["sweep"]["item"] in ROUTINE_SERVED for x in r2.legs(kind="sweep") if x["status"] != "skipped")
      and not any(n in iv2 or n in served2 for n in ROUTINE_SERVED) and L.first_gap(iv2.get("rint64-class-rne", []), 35_840) is None,
      f"done {done2}, rc {r2.rc}: {[(x['leg'], x['image']) for x in sk]}")
    p2 = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), r2.out, "--no-write"], capture_output=True, text=True, timeout=120)
    c("routine refused: the report lists each under its skipped legs with the reason, and neither in its coverage table; and a run with no routine slice has no routine block, group line or rates bucket",
      p2.returncode == 0 and re.search(rf'^  sweep-{re.escape(ROUTINE_SERVED[0])}: 1 x "a routine item, REFUSED: no --mpfr-prefix', p2.stdout, re.M)
      and not re.search(rf"^  {re.escape(ROUTINE_SERVED[0])} ", p2.stdout, re.M) and "a routine item (parcel M4X2" not in p2.stdout and "group routine" not in p2.stdout
      and not re.search(r"^  routine: \d+ - ", p2.stdout, re.M), p2.stdout[p2.stdout.find("skipped legs"):][:400])
    return out


def scn_routine_build(env: Env, src: str = HERE) -> list:
    """The build step of the routine items on the driver's REAL path over a scratch checkout whose tools, `make`, `ldd` and generator are test doubles (fake_build_tree; the generator
    writes the box's real manifest, the tool is the stand-in): `routine images` and `mpfr routine-sweep` made with --mpfr-prefix and only then, routine-sweep a make target and a tool held to
    ldd after the literal lists, the images directory new each run and handed to the routine job, and each failure fatal by name: a moved digest, a missing digest, another commit, a generator
    that fails, a missing image, an oracle naming another MPFR, a routine-sweep with no `list`."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    need = [x for x in ("git", "sh", "nice", "timeout") if not shutil.which(x)]
    if not POSIX or need:
        skip("routine build", "needs POSIX with git, sh, nice and timeout" + (f" (missing: {', '.join(need)})" if need else ""))
        return out
    root, fb, pfx, drive = fake_build_tree(env, src, "routine")
    item = ROUTINE_SERVED[0]
    names = f"{item},sqrt128-f32-rne"

    def rd(*a, **k):
        return drive(*a, items=names, **k)
    A = rd("routine-build-a", ["--mpfr-prefix", pfx], {"CFT_SOAK_ARTIFACT": LEAKED_ARTIFACT})
    B = rd("routine-build-b", [])
    mk_a = next((ln.split() for ln in A.makelog if " all " in ln + " "), [])
    mk_b = next((ln.split() for ln in B.makelog if " all " in ln + " "), [])
    c("routine build A: with --mpfr-prefix routine-sweep is the LAST make target, after the literal lists (so `targets = [...]` reads as it did), and the make line is otherwise the same words as "
      "the line without it (B), which has no routine-sweep",
      bool(mk_a) and bool(mk_b) and mk_a[-1] == "routine-sweep" and "routine-sweep" not in mk_b and [x for x in mk_a if x not in ("MPFR=1", "routine-sweep") and not x.startswith("MPFR_PREFIX=")] == mk_b,
      f"{mk_a} | {mk_b}")
    s1, s2 = A.steps.get("routine images") or {}, A.steps.get("mpfr routine-sweep") or {}
    m = re.search(r"into (\S+) \(a new directory, kept\)", s1.get("detail", ""))
    d1 = m.group(1) if m else ""
    c("routine build A: the step `routine images` ran the generator into a NEW directory under the run's output (sweep-images-<stamp>), checked the manifest's commit against HEAD and its thirteen `digest` "
      "lines against the table, and kept the directory; the step `mpfr routine-sweep` listed the thirteen with five images and the table's digests and passed the smoke job (45 cases, 3 marked lanes) with "
      "the oracle line at the pin - while the driver itself held an image in its environment (the job was started without it, or the soak's CPU rule would have refused its DEVICE line)",
      s1.get("ok") is True and s2.get("ok") is True and os.path.basename(d1).startswith("sweep-images-") and os.path.dirname(d1) == os.path.abspath(A.out) and os.path.isdir(d1)
      and os.path.exists(os.path.join(d1, "manifest.txt")) and "equal ROUTINE_DIGESTS for the 15 routines and ROUTINE_N_DIGESTS' 21 rows" in s1.get("detail", "")
      and "skipped" not in s1.get("detail", "")
      and "names the 15 routines with five images" in s2.get("detail", "") and "45 cases, 3 marked lanes right and on the list" in s2.get("detail", "")
      and "pow job pow-f32-y40000000-d7043fd38 0x40400000 0x40400100 all passed (1280 cases, 5 marked lanes, all on an exact lane)" in s2.get("detail", "")
      and "names MPFR 4.2.2 with GMP 6.3.0" in s2.get("detail", "") and A.rc == 0, f"rc {A.rc}: {s1} {s2}")
    c("routine build A: the xrt step holds routine-sweep to ldd after the literal list (links libxrt_coreutil), and the run served the routine item and a wide one and passed them",
      (A.steps.get("xrt routine-sweep") or {}).get("ok") is True and {x["sweep"]["item"] for x in A.legs(kind="sweep", status="pass")} >= {item, "sqrt128-f32-rne"},
      str(A.steps.get("xrt routine-sweep")))
    lg = [log_text(A, x) for x in A.legs(kind="sweep", status="pass") if x["sweep"]["item"] == item]
    c("routine build A: a routine slice of the real path was handed the images directory the step made (CFT_SWEEP_IMAGES=<that directory>)",
      bool(d1) and bool(lg) and all(f"standin: env CFT_SWEEP_IMAGES={d1}" in t for t in lg), str(lg[:1])[:300])
    c("routine build B: without --mpfr-prefix neither routine step is made, the routine tool is neither a make target nor held to ldd, no images directory is made, and the run is what it was",
      B.rc == 0 and "routine images" not in B.steps and "mpfr routine-sweep" not in B.steps and "xrt routine-sweep" not in B.steps
      and not any(n.startswith("sweep-images-") for n in os.listdir(B.out)), f"rc {B.rc}: {sorted(B.steps)[:8]}")
    A3 = rd("routine-build-stall", ["--mpfr-prefix", pfx], {"CFT_SWEEP_STALL": "oracle:600"})
    c("routine build stall: with CFT_SWEEP_STALL=oracle:600 in the driver's own environment the build step's tool runs (`list`, the exp smoke, the pow job) are not handed it: both routine steps pass "
      "(the stand-in refuses any run it reaches), and so does the run",
      (A3.steps.get("routine images") or {}).get("ok") is True and (A3.steps.get("mpfr routine-sweep") or {}).get("ok") is True and A3.rc == 0,
      f"rc {A3.rc}: {A3.steps.get('mpfr routine-sweep')}")
    A2 = rd("routine-build-a2", ["--mpfr-prefix", pfx])
    d2 = (re.search(r"into (\S+) \(a new directory, kept\)", (A2.steps.get("routine images") or {}).get("detail", "")) or [None, ""])[1]
    c("routine build: another run starts in a directory of its own - the images directory is never the last run's (the generator refuses one that exists) and the first run's is still there",
      bool(d1) and bool(d2) and d1 != d2 and os.path.isdir(d1) and os.path.isdir(d2) and A2.rc == 0, f"{d1} {d2}")

    def red(name, envx, step, want, why=""):
        X = rd(f"routine-build-{name}", ["--mpfr-prefix", pfx], envx)
        s = X.steps.get(step) or {}
        c(f"routine build red: {why} - the step `{step}` fails, by name ({want}), the run stops before any leg (build_failed, exit 3)",
          s.get("ok") is False and all(w in s.get("detail", "") for w in want) and X.rc == 3 and not X.legs(kind="sweep") and any(e.get("reason") == "build_failed" for e in X.events()),
          f"rc {X.rc}: {s}")
        return X
    red("moved", {"FAKE_GEN_MOVE": "exp"}, "routine images", ("exp: the generator's digest is 043b3bb0", "ROUTINE_DIGESTS has 043b3bb5", "fragment moved", "new, its coverage from nothing"),
        "a moved fragment (the generator's exp digest is not the table's)")
    red("dropped", {"FAKE_GEN_DROP": "tan"}, "routine images", ("tan: the generator's digest is not given", "ROUTINE_DIGESTS has dbfd4a4e"), "a routine whose digest line the manifest lacks")
    red("moved-atan", {"FAKE_GEN_MOVE": "atan"}, "routine images", ("atan: the generator's digest is d22abd20", "ROUTINE_DIGESTS has d22abd22", "fragment moved"),
        "a moved fragment (the generator's atan digest is not the table's)")
    red("dropped-atan2", {"FAKE_GEN_DROP": "atan2"}, "routine images", ("atan2: the generator's digest is not given", "ROUTINE_DIGESTS has a86a60d8"), "atan2, whose digest line the manifest lacks")
    # parcel M3X2: pow and powr, and the rows of the n-keyed names
    red("moved-pow", {"FAKE_GEN_MOVE": "pow"}, "routine images", ("pow: the generator's digest is 7043fd30", "ROUTINE_DIGESTS has 7043fd38", "fragment moved"),
        "a moved fragment (the generator's pow digest is not the table's)")
    red("dropped-powr", {"FAKE_GEN_DROP": "powr"}, "routine images", ("powr: the generator's digest is not given", "ROUTINE_DIGESTS has 8aefb175"), "powr, whose digest line the manifest lacks")
    red("missing-pow", {"CFT_STANDIN_LIST_MISSING": "pow"}, "mpfr routine-sweep", ("pow: `routine-sweep list` says", "4 of 5 images found"), "an image of pow the tool cannot find (list: four of the five)")
    red("list-lacks-powr", {"CFT_STANDIN_LIST_DROP": "powr"}, "mpfr routine-sweep", ("powr: `routine-sweep list` says 'nothing'",), "a `list` that lacks powr's row (a name with a row in the table)")
    red("list-lacks-nkeyed", {"CFT_STANDIN_LIST_DROP": "compound"}, "mpfr routine-sweep", ("compound-f32-n2: `routine-sweep list` says 'nothing'", "ROUTINE_N_DIGESTS"),
        "a `list` that lacks compound's rows (a name whose seven rows are in the table; parcel M3CR: compound is built at fp32)")
    red("list-lacks-rootn", {"CFT_STANDIN_LIST_DROP": "rootn"}, "mpfr routine-sweep", ("rootn-f32-n2: `routine-sweep list` says 'nothing'", "ROUTINE_N_DIGESTS"),
        "a `list` that lacks rootn's rows (a name whose seven rows are in the table)")
    with open(os.path.join(env.tmp, "routine-pow-scenario.json"), "w") as fh:
        json.dump([{"leg": "soak", "op": "pow-f32-y40000000-d7043fd38", "nth": [1], "do": "offlist"}], fh)
    red("pow-marks", {"CFT_STANDIN_SCENARIO": os.path.join(env.tmp, "routine-pow-scenario.json"), "CFT_STANDIN_STATE": os.path.join(env.tmp, "routine-pow-scenario-state")},
        "mpfr routine-sweep", ("marks", "off the list"), "marks that are not the pow smoke's (one lane off the list where the smoke has five on an exact lane)")
    red("commit", {"FAKE_GEN_COMMIT": "0" * 40}, "routine images", ("the manifest's commit is", "this checkout's HEAD is"), "a manifest made from another commit")
    red("genfail", {"FAKE_GEN_FAIL": "1"}, "routine images", ("gen_sweep_images.py --out <dir>` exited 1",), "a generator that exits 1")
    red("noman", {"FAKE_GEN_NOMAN": "1"}, "routine images", ("no readable manifest.txt",), "a generator that writes no manifest")
    red("missing", {"CFT_STANDIN_LIST_MISSING": "exp"}, "mpfr routine-sweep", ("exp: `routine-sweep list` says", "4 of 5 images found"), "an image the tool cannot find (list: four of the five)")
    red("mpfr41", {"CFT_STANDIN_MPFR": "4.1.0"}, "mpfr routine-sweep", ("names MPFR 4.1.0", "the pin is 4.2.2"), "an oracle line naming MPFR 4.1.0")
    red("nolist", {"CFT_STANDIN_NO_LIST": "1"}, "mpfr routine-sweep", ("`routine-sweep list` exited 2", "no `list`"), "a routine-sweep from before `list`")
    sc = os.path.join(env.tmp, "routine-scenario.json")
    with open(sc, "w") as fh:
        json.dump([{"leg": "soak", "op": "exp-f32-d043b3bb5", "nth": [1], "do": "offlist"}], fh)
    red("marks", {"CFT_STANDIN_SCENARIO": sc, "CFT_STANDIN_STATE": os.path.join(env.tmp, "routine-scenario-state")}, "mpfr routine-sweep", ("marks", "1 off the list"),
        "marks that are not the smoke's (one lane off the list, where the smoke has three right ones on it)")
    E = rd("routine-build-extra", ["--mpfr-prefix", pfx], {"FAKE_GEN_EXTRA": "digest nosuch 12345678"})
    s = E.steps.get("routine images") or {}
    c("routine build: a manifest digest the table lacks (a name that is none of the eighteen) is SAID in the step, with its digest, and does not fail it",
      s.get("ok") is True and "also has digests for nosuch 12345678" in s.get("detail", "") and E.rc == 0, f"rc {E.rc}: {s}")
    # the n-keyed rows (parcels M3NR, M3CR: the 21 of the table, on the driver's real path over the stand-in's `list` and nkeyed_manifest's digest lines)
    G = rd("routine-n-green", ["--mpfr-prefix", pfx])
    sg1, sg2 = G.steps.get("routine images") or {}, G.steps.get("mpfr routine-sweep") or {}
    c("routine build (n-keyed): with the table's 21 rows, a manifest with the 21 `digest pown-n3 <8 hex>` lines (DOC_N_ROWS) and nothing skipped, and the stand-in's `list` rows `pown-f32-n3: ... digest "
      "70850195` ..., both steps pass and name the 21 rows",
      sg1.get("ok") is True and sg2.get("ok") is True and "ROUTINE_N_DIGESTS' 21 rows" in sg1.get("detail", "") and "(21) with its digest and no `no image`" in sg2.get("detail", "")
      and "skipped" not in sg1.get("detail", "") and G.rc == 0, f"rc {G.rc}: {sg1} {sg2}")

    def redn(name, envx, step, want, why):
        X = rd(f"routine-n-{name}", ["--mpfr-prefix", pfx], envx)
        s = X.steps.get(step) or {}
        c(f"routine build red (n-keyed): {why} - the step `{step}` fails, by name ({want}), the run stops before any leg (build_failed, exit 3)",
          s.get("ok") is False and all(w in s.get("detail", "") for w in want) and X.rc == 3 and not X.legs(kind="sweep"), f"rc {X.rc}: {s}")
    rows_but_n3 = ",".join(f"{nm}:{tok[1:]}:{d}" for nm, _, tok, d in DOC_N_ROWS if (nm, tok) != ("pown", "n3"))
    redn("no-digest", {"FAKE_GEN_DROP": "pown-n3"}, "routine images", ("pown-n3: the generator's digest is not given", "ROUTINE_N_DIGESTS has 70850195"),
         "the manifest has no digest line for a (name, n) of the table (pown, 3)")
    redn("moved", {"FAKE_GEN_MOVE": "pown-n3"}, "routine images", ("pown-n3: the generator's digest is 70850190", "ROUTINE_N_DIGESTS has 70850195"),
         "the manifest's digest of a (name, n) is not the table's (pown, 3)")
    redn("moved-rootn", {"FAKE_GEN_MOVE": "rootn-nm9223372036854775808"}, "routine images", ("rootn-nm9223372036854775808: the generator's digest is 37a80320", "ROUTINE_N_DIGESTS has 37a80323"),
         "the manifest's digest of a (name, n) is not the table's (rootn, -2^63)")
    redn("no-row", {"CFT_STANDIN_LIST_N": rows_but_n3}, "mpfr routine-sweep", ("pown-f32-n3: `routine-sweep list` says 'nothing'", "ROUTINE_N_DIGESTS"),
         "a `list` with no row for a (name, n) of the table (the row `pown-f32-n3: ...` is one the pattern `^(\\S+)-f32: ` does not read)")
    redn("row-digest", {"CFT_STANDIN_LIST_N": rows_but_n3 + ",pown:3:ffffffff"}, "mpfr routine-sweep", ("pown-f32-n3: `routine-sweep list` says", "digest ffffffff"),
         "a `list` row of a (name, n) whose digest is not the table's")
    X = rd("routine-n-compound-built", ["--mpfr-prefix", pfx], {"FAKE_GEN_EXTRA": "digest compound-n4 12345678"})
    s = X.steps.get("routine images") or {}
    c("routine build (n-keyed): a manifest digest of compound at n = 4, which the table has no row for, is SAID in the step, with its digest, and does not fail it (the build step holds the table's rows, not "
      "the generator's names: hw/test_routine_sweep.py's `images` leg fails by name on a built n-keyed name with no row)",
      s.get("ok") is True and "also has digests for compound-n4 12345678" in s.get("detail", "") and X.rc == 0, f"rc {X.rc}: {s}")
    # --sweep-items: an n-keyed op word with no row is refused by name by the command itself; one with a row is accepted with its digest and refused as any wrong digest with another
    def sweep_items_run(item, tag):
        return subprocess.run([sys.executable, "-B", "-I", "-c",
                               "import sys; sys.path.insert(0, sys.argv[1]); import card_stress as C; a = C.parse_args(['--root', sys.argv[2], '--out', sys.argv[3], '--quick', '--legs', 'api-test', "
                               "'--sweep-items', sys.argv[4]]); print('ACCEPTED', a.sweep_items)", src, root, os.path.join(env.tmp, f"routine-nkeyed-{tag}"), item],
                              capture_output=True, text=True, timeout=120, cwd=ROOT)
    p = sweep_items_run("compound-f32-n4-d00000000-all", "compound")
    c("routine items: --sweep-items compound-f32-n4-d00000000-all is refused by name - compound at n = 4 has no row (parcel M3CR: compound has seven rows, at the seven n): the table ROUTINE_N_DIGESTS "
      "is named and compound is not said to be unbuilt - exit 2 (argparse), nothing run",
      p.returncode == 2 and "ROUTINE_N_DIGESTS" in p.stderr and "no row of that table" in p.stderr and "pown, rootn and compound are items" in p.stderr and "not built" not in p.stderr
      and "M3F3" not in p.stderr and "refused" in p.stderr and "ACCEPTED" not in p.stdout, p.stderr[-300:])
    p = sweep_items_run("compound-f32-n3-d7bb31722-all", "compound-n3-right")
    c("routine items: ... and compound at n = 3 with its row's digest is ACCEPTED, as compound at -2^63 with its row's", p.returncode == 0 and "ACCEPTED compound-f32-n3-d7bb31722-all" in p.stdout
      and sweep_items_run("compound-f32-nm9223372036854775808-d3c98597e-all", "compound-last").returncode == 0, p.stderr[-300:] + p.stdout[-100:])
    p = sweep_items_run("compound-f32-n3-d00000000-all", "compound-n3-wrong")
    c("routine items: ... and compound at n = 3 with another digest is refused as any routine item with a wrong digest is (`not an item`, the n-keyed message not used)",
      p.returncode == 2 and "not an item" in p.stderr and "ROUTINE_N_DIGESTS" not in p.stderr and "no row of that table" not in p.stderr, p.stderr[-300:])
    p = sweep_items_run("pown-f32-n4-d00000000-all", "pown-n4")
    c("routine items: ... and pown at an n with no row (n = 4) is refused by the same words, the table named", p.returncode == 2 and "ROUTINE_N_DIGESTS" in p.stderr and "no row of that table" in p.stderr
      and "refused" in p.stderr, p.stderr[-300:])
    p = sweep_items_run("pown-f32-n3-d70850195-all", "pown-n3-right")
    c("routine items: ... and pown at n = 3 with its row's digest is ACCEPTED (an item of the catalog), as rootn at -2^63 with its row's", p.returncode == 0 and "ACCEPTED pown-f32-n3-d70850195-all" in p.stdout
      and sweep_items_run("rootn-f32-nm9223372036854775808-d37a80323-all", "rootn-last").returncode == 0, p.stderr[-300:] + p.stdout[-100:])
    p = sweep_items_run("pown-f32-n3-d00000000-all", "pown-n3-wrong")
    c("routine items: ... and pown at n = 3 with another digest is refused as any routine item with a wrong digest is (`not an item`, the n-keyed message not used)",
      p.returncode == 2 and "not an item" in p.stderr and "ROUTINE_N_DIGESTS" not in p.stderr and "compound" not in p.stderr, p.stderr[-300:])
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", root, "--out", os.path.join(env.tmp, "routine-nosuch-refused"), "--quick", "--legs", "api-test",
                        "--sweep-items", "pow-f32-x3f000000-d00000000-all"], capture_output=True, text=True, timeout=120, cwd=ROOT)
    c("routine items: ... and a pow op word with the wrong digest is refused as any name that is not an item (not by the n-keyed message)",
      p.returncode == 2 and "not an item" in p.stderr and "ROUTINE_N_DIGESTS" not in p.stderr, p.stderr[-300:])
    return out


def routine_fe_checks(src: str = HERE) -> list:
    """python/figure_extracts.py's rule for the routine op words (parcel M4X2), read from routine_sweep.c's op grammar: a routine op word is a tile op by a pattern and not by the
    table of fifty-one; held here as the pytest file holds it (python/tests/test_figure_extracts.py), on the copy of the code under test (a plant has its own)."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    fe_path = os.path.join(src, "figure_extracts.py")
    if not os.path.exists(fe_path):
        fe_path = os.path.join(ROOT, "python", "figure_extracts.py")
    spec = importlib.util.spec_from_file_location("m4x2_figure_extracts", fe_path)
    fe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fe)
    ops = list(DOC_ROUTINE_OPS) + list(DOC_POW_OPS) + list(DOC_N_OPS)
    c("routine figure_extracts: the rule - each of the 78 routine op words (the 21, the pow family's 36 and the 21 n-keyed, atan2's with its x, pow's and powr's with their x or y, pown's, rootn's and compound's with their n) is a tile op, though none is in the table of fifty-one; a word outside the grammar is not",
      len(ops) == 78 and all(fe.is_tile_op(op) and op not in fe.STRESS_TILE_OPS for op in ops) and fe.is_tile_op("atan2-f32-x3f800000-d12345678") and not fe.is_tile_op("exp-f32-d043b3bb")
      and not fe.is_tile_op("pow-f32-x3f000000-y3f000000") and fe.is_tile_op("pown-f32-nm3") and not fe.is_tile_op("pow-f32-n3")
      and not fe.is_tile_op("exp-f32-d043b3bb5-all") and not fe.is_tile_op("sqrt33") and fe.is_tile_op("sqrt32"), str([op for op in ops if not fe.is_tile_op(op)]))
    served = set(ops) | {"sqrt32", "rem32"}
    c("routine figure_extracts: tile_ops_served names the routine ops a run served after the table's, a run that served none gives exactly the table's, and the host ops are the rest",
      fe.tile_ops_served(served) == ["sqrt32"] + sorted(ops) and fe.tile_ops_served({"sqrt32", "rem32"}) == ["sqrt32"], str(fe.tile_ops_served(served)))
    reach = {op: "tile" for op in ops}
    reach.update(sqrt32="tile", rem32="host")
    try:
        fe._check_reach(served, reach)
        ok_reach = True
    except fe.ExtractError:
        ok_reach = False
    bad = dict(reach)
    bad[ops[0]] = "host"
    try:
        fe._check_reach(served, bad)
        refused = ""
    except fe.ExtractError as e:
        refused = str(e)
    c("routine figure_extracts: the reach check passes the library's tile for every routine op and refuses, by name, a routine op the library calls host (the control)",
      ok_reach and ops[0] in refused and "OP_REACH and STRESS_TILE_OPS disagree" in refused, refused[:200])
    return out


def routine_makefile_checks(src: str = HERE) -> list:
    """host/Makefile (parcel M4X2): routine-sweep is relinked every time under MPFR=1, as the soaks are - soak-mpfr-always is among its prerequisites - and not otherwise.
    Read from make's own database (`make -pn`) of the Makefile under test (a plant has its own): POSIX with make."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    if not POSIX or not shutil.which("make"):
        skip("routine makefile", "needs POSIX with make")
        return out
    mk = os.path.join(src, "Makefile")
    if not os.path.exists(mk):
        mk = os.path.join(ROOT, "host", "Makefile")

    def prereqs(*flags):
        p = subprocess.run(["make", "-C", os.path.join(ROOT, "host"), "-f", mk, "-pn"] + list(flags) + ["routine-sweep"], capture_output=True, text=True, timeout=120)
        m = [ln for ln in p.stdout.splitlines() if re.match(r"^routine-sweep(?:\.exe)?: ", ln)]
        return m[0] if m else "(no rule)"
    with_ = prereqs("MPFR=1")
    without = prereqs()
    c("routine makefile: under MPFR=1 routine-sweep's prerequisites include soak-mpfr-always (so a binary linked against another MPFR, or without XRT, is relinked and never taken for the build's)",
      "soak-mpfr-always" in with_ and "tools/routine_sweep.c" in with_, with_)
    c("routine makefile: without MPFR=1 they do not (the rule is what it was), and the rule's sources are the same", "soak-mpfr-always" not in without and "tools/routine_sweep.c" in without, without)
    return out


M3Q_OP = "pow-f32-x3f7fffff-d7043fd38"          # parcel M3Q's item: pow at x = 1 - 2^-24, one of the five whose ranges the box's night 1201 quarantined
M3Q_ITEM = M3Q_OP + "-all"


def m3q_stop(phase: str, t: float, done: int, of: int, dev: float, orc: float, inp: float) -> str:
    """The tool's stop line (host/tools/routine_sweep.c on_term), typed here from its source, not from the library's regex."""
    return (f"routine-sweep stopped by TERM: {phase} at t={t:.1f} s: {done} of {of} encodings, device {dev:.1f} s, oracle {orc:.1f} s, "
            f"in this phase {inp:.1f} s\n")


def m3q_prog(t: float, done: int, of: int, dev: float, orc: float) -> str:
    return f"routine-sweep progress: t={t:.1f} s: {done} of {of} encodings, device {dev:.1f} s, oracle {orc:.1f} s\n"


def m3q_attribution_checks(src: str = HERE) -> list:
    """Parcel M3Q: whose timeout a routine slice's was, from the tool's own lines (L.attribute_timeout), the old logs read as before, and a log with
    the new lines in it parsed to the verdict it had without them."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    OF = 61865984
    with lib_from(src) as L2:
        at = lambda text, dur=1920.0, stale=60.0: L2.attribute_timeout(text, dur, stale)                      # noqa: E731
        pre = "soaking the DEVICE backend: x.xclbin\n" + m3q_prog(15.0, 100, OF, 5.0, 10.0)
        a = at("")
        c("M3Q attribution: a log with no line of the tool's time (a tool from before, or killed before its first line) is unknown, with no source and its reason",
          (a["by"], a["source"]) == ("unknown", None) and "no line" in a["why"], str(a))
        a = at(m3q_stop("in the oracle", 1919.0, 40000000, OF, 292.0, 1603.5, 2.1))
        c("M3Q attribution: a stop line in the oracle with the oracle's seconds the larger is the oracle's, the split and the encodings done in its figures",
          a["by"] == "oracle" and (a["device_s"], a["oracle_s"], a["done"], a["of"], a["source"]) == (292.0, 1603.5, 40000000, OF, "stop line"), str(a))
        a = at(m3q_stop("in a device call", 1919.0, 40000000, OF, 292.5, 1603.5, 0.4))
        c("M3Q attribution: a stop line in a device call that has lasted 0.4 s (a call in flight, not a stall) with the oracle's seconds the larger is the oracle's",
          a["by"] == "oracle", str(a))
        a = at(m3q_stop("in a device call", 1919.0, 40000000, OF, 292.0 + 90.0, 1603.5, 90.0))
        c("M3Q attribution: a stop line in a device call that has lasted 90 s (more than the 60 s) is the card's whatever the split - a stalled device call is not the oracle's",
          a["by"] == "card" and "stuck" not in a["why"] and "stopped in a device call" in a["why"], str(a))
        a = at(m3q_stop("between calls", 1919.0, 40000000, OF, 1500.0, 300.0, 0.0))
        c("M3Q attribution: a stop line with the device's seconds the larger is the card's (slow, answering: counted as before)", a["by"] == "card", str(a))
        a = at(pre + m3q_prog(1900.0, 50000000, OF, 292.0, 1500.0), dur=1920.0)
        c("M3Q attribution: a progress line 20 s before the stop, oracle seconds the larger, is the oracle's, and says how old it was",
          a["by"] == "oracle" and a["source"] == "progress line" and a["age_s"] == 20.0, str(a))
        a = at(pre + m3q_prog(1500.0, 50000000, OF, 292.0, 1200.0), dur=1920.0)
        c("M3Q attribution: a progress line 420 s before the stop (more than the 60 s: a stall, or not known) is unknown, not the oracle's, however the split stands",
          a["by"] == "unknown" and a["age_s"] == 420.0 and "not known" in a["why"], str(a))
        a = at(pre + m3q_prog(1900.0, 50000000, OF, 1200.0, 300.0), dur=1920.0)
        c("M3Q attribution: a fresh progress line with the device's seconds the larger is the card's", a["by"] == "card", str(a))
        a = at(pre + m3q_prog(1900.0, 50000000, OF, 292.0, 1500.0) + m3q_stop("in a device call", 1919.0, 50000000, OF, 392.0, 1500.0, 100.0))
        c("M3Q attribution: a stop line after a fresh progress line decides (the last word is the stop's)", a["by"] == "card", str(a))
        a = at(pre + m3q_prog(1500.0, 50000000, OF, 292.0, 1200.0), dur=1920.0, stale=500.0)
        c("M3Q attribution: the bound is the argument's (the same line with 500 s allowed is fresh and the oracle's)", a["by"] == "oracle", str(a))
        # old logs and the fixtures: no line anywhere in them, and a log with the lines inserted is the verdict it was
        index = fixture_index()
        nm = "rs-exp-all-marks.txt"
        op, lo, hi, mode = fixture_job(index, nm)
        n = hi - lo
        k = 5 if mode == "all" else 1
        base = L2.parse_routine(fixture(nm), index[nm][0], op, mode, None, n * k, {"encodings": n, "per_encoding": k})
        lines = fixture(nm).splitlines(keepends=True)
        mixed = "".join(lines[:2] + [m3q_prog(15.0, 3, n, 0.1, 0.0), m3q_prog(30.0, 6, n, 0.2, 0.0)] + lines[2:])
        v, why = parse_ok_in(L2, lambda: L2.parse_routine(mixed, index[nm][0], op, mode, None, n * k, {"encodings": n, "per_encoding": k}))
        c("M3Q attribution: a real passing log with two progress lines in it parses to the verdict it had without them (counts and marks equal)",
          v is not None and v.ok == base.ok and v.counts == base.counts and v.extra.get("marks") == base.extra.get("marks"), str(why))
        c("M3Q attribution: and the fixtures' logs, made before the lines, are all read as having none (every rs-*.txt log: unknown, no source)",
          all(at(fixture(f))["source"] is None for f in sorted(index) if f.startswith("rs") and f.endswith(".txt") and "manifest" not in f and "list" not in f),
          "")
    return out


def m3q_write_metrics(path: str, recs: list) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")


def m3q_leg(status: str, lo: int, hi: int, item: str = M3Q_ITEM, tool: str = "routine", dur: float = 1920.0, n: int = 0) -> dict:
    return {"type": "leg", "cycle": 1, "image": "quad", "leg": f"sweep-{item}", "kind": "sweep", "attempt": 1, "status": status, "duration_s": dur,
            "start_epoch": 1.0e9 + n, "end_epoch": 1.0e9 + n + dur, "counts": None, "timed_out": status == "timeout",
            "sweep": {"item": item, "tool": tool, "op": item[:-4], "mode": "all", "reach": "tile", "lo": lo, "hi": hi, "tile": 1, "jobs": 1}}


def m3q_planner_checks(env: Env, src: str = HERE) -> list:
    """Parcel M3Q, in the planner: the retry's sizes, the floor, the quarantine only at the floor, and a resume's rebuilding all of it from the records."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    pfx = fake_mpfr_prefix(os.path.join(env.tmp, "m3q-plan-pin"))
    A, FL = 1 << 20, 4 << 20
    with driver_from(src, ["--mpfr-prefix", pfx]) as (mod, d, L2):
        d.items = L2.sweep_items(mpfr=True)
        c("M3Q retry: the floor is 4 x ATOM = 2^22 encodings", L2.RETRY_FLOOR == FL == 1 << 22, str(L2.RETRY_FLOOR))
        full = 101_711_872                                 # night 1201's first range, 97 x 2^20
        lo = 0x30b00000
        c("M3Q retry: a routine slice that timed out is not counted toward the quarantine above the floor, and its range is not quarantined",
          not d.slice_failed(M3Q_ITEM, "routine", lo, lo + full, "timeout") and not d.slice_failed(M3Q_ITEM, "routine", lo, lo + full, "timeout")
          and not d.fail_slices and not d.quarantine, str(d.fail_slices))
        c("M3Q retry: the cap on a slice over it is half, to a whole ATOM (97 x 2^20 -> 48 x 2^20)", d.retry_cap(M3Q_ITEM, lo, 1 << 28) == 48 * A, str(d.retry_cap(M3Q_ITEM, lo, 1 << 28)))
        c("M3Q retry: a slice that starts past the range is not cut", d.retry_cap(M3Q_ITEM, lo + full, 1 << 28) == 1 << 28)
        c("M3Q retry: a slice that starts before it and reaches into it is cut, one that ends where it starts is not",
          d.retry_cap(M3Q_ITEM, lo - 10 * A, 1 << 28) == 48 * A and d.retry_cap(M3Q_ITEM, lo - 10 * A, 10 * A) == 10 * A)
        c("M3Q retry: a slice smaller than the cap keeps its size", d.retry_cap(M3Q_ITEM, lo, 5 * A) == 5 * A)
        c("M3Q retry: another item is not cut", d.retry_cap("pow-f32-x3f800001-d7043fd38-all", lo, 1 << 28) == 1 << 28)
        # the halving down to the floor and no further, then quarantine only after --quarantine-after failures AT the floor
        d2 = mod.Driver(mod.parse_args(["--out", os.path.join(env.tmp, "m3q-plan-b"), "--dry-run", "--root", ROOT, "--mpfr-prefix", pfx]))
        sizes, size, q = [], 128 * A, False
        for _ in range(20):
            c2 = d2.retry_cap(M3Q_ITEM, 0, size)
            sizes.append(c2)
            q = d2.slice_failed(M3Q_ITEM, "routine", 0, c2, "timeout")
            if q:
                break
            size = c2
        c("M3Q retry: from 128 x 2^20 each failure halves the slice down to the floor and stays there (128, 64, 32, 16, 8, 4, 4 x 2^20), and the quarantine comes at the second failure AT the floor and not before",
          q and [x // A for x in sizes] == [128, 64, 32, 16, 8, 4, 4], str([x // A for x in sizes]))
        c("M3Q retry: the quarantined range is the floor-sized one, counted twice", d2.fail_slices == {(M3Q_ITEM, 0, FL): 2}, str(d2.fail_slices))
        # every other failure, and every other tool, counts as before, at any size
        d3 = mod.Driver(mod.parse_args(["--out", os.path.join(env.tmp, "m3q-plan-c"), "--dry-run", "--root", ROOT, "--mpfr-prefix", pfx]))
        r1 = d3.slice_failed(M3Q_ITEM, "routine", 0, 100 * A, "no_device")
        r2 = d3.slice_failed(M3Q_ITEM, "routine", 0, 100 * A, "no_device")
        r3 = d3.slice_failed("sqrt32-rne", "divsqrt", 0, 100 * A, "timeout")
        r4 = d3.slice_failed("sqrt32-rne", "divsqrt", 0, 100 * A, "timeout")
        c("M3Q retry: a no-device failure of a routine slice, and a timeout of another tool's slice, count toward the quarantine at any size (the second one quarantines), as before",
          (r1, r2, r3, r4) == (False, True, False, True) and not d3.slow, str((r1, r2, r3, r4, d3.slow)))
        # a resume rebuilds the caps and the counts from the records alone
        recs = [m3q_leg("timeout", 0, full, n=0), m3q_leg("timeout", 0, full, n=2000),
                m3q_leg("timeout", 0, 8 * A, item="pow-f32-x3f800001-d7043fd38-all", n=4000), m3q_leg("timeout", 0, FL, item="pow-f32-x3f800001-d7043fd38-all", n=6000),
                m3q_leg("timeout", 0, FL, item="pow-f32-x3f800001-d7043fd38-all", n=8000)]
        d4 = mod.Driver(mod.parse_args(["--out", os.path.join(env.tmp, "m3q-plan-d"), "--dry-run", "--root", ROOT, "--mpfr-prefix", pfx, "--resume", "--probe-cases", str(1 << 28)]))
        d4.items = L2.sweep_items(mpfr=True)
        m3q_write_metrics(d4.metrics, recs)
        d4.load_state()
        other = "pow-f32-x3f800001-d7043fd38-all"
        c("M3Q resume: two timeouts of 97 x 2^20 at the same lo leave no quarantine (the old rule's), and a cap of 48 x 2^20 over their range",
          M3Q_ITEM not in d4.quarantine and d4.retry_cap(M3Q_ITEM, 0, 1 << 28) == 48 * A, f"{d4.quarantine} {d4.retry_cap(M3Q_ITEM, 0, 1 << 28)}")
        c("M3Q resume: an item whose records hold two timeouts at the floor has that range quarantined, from the records alone",
          d4.quarantine.get(other) == [(0, FL)], str(d4.quarantine))
        c("M3Q resume: the planner's next slice of that item starts past the quarantined floor-sized range, and of the first item at its lo at half the size (97 x 2^20 -> 48 x 2^20)",
          [(j["lo"], j["hi"] - j["lo"]) for j in d4.plan_wave(mod.Image("quad", "/x/quad.xclbin", 4, "u50", None), 600.0, 1, [other])][:1] == [(FL, FL)]
          and [(j["lo"], j["hi"] - j["lo"]) for j in d4.plan_wave(mod.Image("quad", "/x/quad.xclbin", 4, "u50", None), 600.0, 1, [M3Q_ITEM])][:1] == [(0, 48 * A)],
          str([(j["lo"], j["hi"]) for j in d4.plan_wave(mod.Image("quad", "/x/quad.xclbin", 4, "u50", None), 600.0, 1, [other])]))
    return out


def m3q_run(env: Env, name: str, rules: list, extra: list, src: str = HERE, secs: int = 240, done=None, **kw) -> Run:
    """A dry run of the one routine item on the quad's tiles against the stand-in, one job a wave: the first slice 2^27 encodings (--probe-cases), a job
    that may run 4 s (--sweep-job-limit), the tool's progress older than 3 s a stall (--attribution-stale)."""
    pfx = fake_mpfr_prefix(os.path.join(env.tmp, f"m3q-pin-{name}"))
    args = (["--until", until(secs + 60), "--legs", "api-test", "--weights", "quad=1,single=0,deep=0", "--sweep-items", M3Q_ITEM, "--mpfr-prefix", pfx,
             "--sweep-minutes", "quad=3,single=3,deep=3", "--sweep-slice-seconds", "2", "--min-slice-seconds", "3", "--probe-cases", str(1 << 27),
             "--sweep-job-limit", "4", "--attribution-stale", "3", "--soak-jobs", "1"] + extra)
    r = start_driver(env, name, args, rules, src=src, to_file=True, **kw)
    wait_for(lambda: done(r) if done else False, secs, 0.5)         # the run is stopped when its scenario has happened (a loaded desktop takes a while to start one)
    stop_run(r)
    return r.finish(120)


def m3q_slices(R: Run) -> list:
    return sorted((x for x in R.legs(kind="sweep") if x["sweep"].get("item") == M3Q_ITEM), key=lambda x: x["start_epoch"])


def scn_m3q_oracle(env: Env, src: str = HERE) -> list:
    """Two slices in a row that run out of time in the oracle, the tool's lines in their logs: the driver does not call them the card's, and serves the same lo at half the size."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R = m3q_run(env, "m3q-oracle", [{"leg": "soak", "op": M3Q_OP, "nth": [1, 2], "do": "oracleslow:60"}], ["--max-card-failures", "2"], src=src,
                done=lambda r: len([x for x in m3q_slices(r) if x["status"] == "pass"]) >= 5)
    sl = m3q_slices(R)
    to = [x for x in sl if x["status"] == "timeout"]
    att = [x.get("attribution") or {} for x in to]
    c("M3Q oracle timeout: the first two slices of the run timed out, both from lo 0, the first at 2^27 encodings and the second at half (2^26), and the third from lo 0 at 2^25 passed",
      len(to) == 2 and [(x["sweep"]["lo"], x["sweep"]["hi"] - x["sweep"]["lo"]) for x in to] == [(0, 1 << 27), (0, 1 << 26)]
      and len(sl) >= 3 and sl[2]["status"] == "pass" and (sl[2]["sweep"]["lo"], sl[2]["sweep"]["hi"]) == (0, 1 << 25),
      str([(x["status"], x["sweep"]["lo"], x["sweep"]["hi"]) for x in sl[:4]]))
    c("M3Q oracle timeout: each record keeps status timeout, and its `attribution` says the oracle's, with the tool's own split (device 0.3 s, the oracle's seconds, the encodings done of the slice) and the source of it",
      len(att) == 2 and all(a.get("by") == "oracle" and a.get("device_s") == 0.3 and a.get("oracle_s", 0) > 0.5 and 0 < a.get("done", 0) < a.get("of", 0)
                            and a.get("source") in ("stop line", "progress line") for a in att)
      and all(x["status"] == "timeout" and x["timed_out"] for x in to), str(att))
    c("M3Q oracle timeout: and each record's reason says it ran out of time in the oracle, not that the card did not answer",
      all("ran out of time in the oracle" in (x.get("reason") or "") for x in to), str([x.get("reason") for x in to]))
    if POSIX:
        c("M3Q oracle timeout: on POSIX the limit's TERM reached the tool's handler: its stop line, in the oracle, is the source (the progress lines alone are Windows's)",
          all(a.get("source") == "stop line" and a.get("phase") == "in the oracle" for a in att), str(att))
    else:
        c("M3Q oracle timeout: where the driver ends the process (no TERM to a Windows tool) the last progress line is the source",
          all(a.get("source") == "progress line" for a in att), str(att))
    c("M3Q oracle timeout: neither counts toward the card's streak: no pause, no recovery, no image switch, and with --max-card-failures 2 the run did not stop as card_lost "
      "(two timeouts counted would have)",
      not R.events("pause") and not R.events("recover_start") and not R.events("image_switch") and (R.last("run_end") or {}).get("reason") != "card_lost" and R.rc != 3,
      f"rc {R.rc}, {(R.last('run_end') or {}).get('reason')}, {len(R.events('pause'))} pauses")
    ev = R.events("oracle_timeout")
    c("M3Q oracle timeout: two oracle_timeout events say whose it was, with device s, oracle s and the encodings done of the slice, and none says `card not answering`",
      len(ev) == 2 and all("oracle" in e["detail"] and "device 0.3 s" in e["detail"] and " of " in e["detail"] and e.get("done") and e.get("of") for e in ev)
      and not any("card not answering" in e.get("detail", "") for e in R.recs if e.get("type") == "event"), str([e["detail"][:160] for e in ev]))
    c("M3Q oracle timeout: two slice_retry events say the next cap, and no quarantine was recorded (the slice never failed at the floor)",
      len(R.events("slice_retry")) == 2 and not R.events("quarantine"), str([e["detail"][:120] for e in R.events("slice_retry")]))
    # the invariant: no slice overlapping a range that timed out is larger than half of it (the ladder recedes as the sweep leaves the region)
    bad = [(x["sweep"]["lo"], x["sweep"]["hi"]) for x in sl if x["status"] == "pass" for t in to
           if x["sweep"]["lo"] < t["sweep"]["hi"] and t["sweep"]["lo"] < x["sweep"]["hi"] and x["sweep"]["hi"] - x["sweep"]["lo"] > (t["sweep"]["hi"] - t["sweep"]["lo"]) // 2]
    c("M3Q oracle timeout: every slice that passed over the timed-out range is at most half the size of the timed-out slice it overlaps", not bad and len(sl) > 3, str(bad[:3]))
    st = open(os.path.join(R.out, "status.txt"), encoding="utf-8").read()
    c("M3Q oracle timeout: status.txt's sweep line counts the quarantined ranges (none here)", "quarantined ranges 0 in 0 item(s)" in st, "")
    return out


def scn_m3q_stall(env: Env, src: str = HERE) -> list:
    """A device call that never returns, and an old tool that writes no line, stay the card's: counted, paused for, as before; and the retry still halves."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R = m3q_run(env, "m3q-stall", [{"leg": "soak", "op": M3Q_OP, "nth": [1], "do": "devicestall"}], [], src=src,
                done=lambda r: any(x["status"] == "pass" for x in m3q_slices(r)))
    sl = m3q_slices(R)
    to = [x for x in sl if x["status"] == "timeout"]
    a = (to[0].get("attribution") or {}) if to else {}
    c("M3Q device stall: the slice whose device call never returned is a timeout the CARD's: by `card` where the stop line says a call stuck for more than the bound (POSIX), `unknown` where only "
      "its first progress line, older than the bound, is there (Windows)",
      len(to) == 1 and a.get("by") == ("card" if POSIX else "unknown") and a.get("source") == ("stop line" if POSIX else "progress line"), str(a))
    pe = R.events("pause")
    c("M3Q device stall: it paused as before (`card not answering (consecutive failure 1)`) and raised no oracle_timeout event",
      len(pe) >= 1 and pe[0]["detail"].startswith("card not answering (consecutive failure 1)") and not R.events("oracle_timeout"), str([e["detail"] for e in pe[:2]]))
    c("M3Q device stall: the status of the record is timeout and its reason the old words (no verdict within, signalled)",
      bool(to) and to[0]["status"] == "timeout" and to[0]["reason"].startswith("no verdict within 4 s; signalled"), str(to[0].get("reason") if to else None))
    c("M3Q device stall: the retry is still the same lo at half the size, 2^26, and passed",
      len(sl) >= 2 and (sl[1]["sweep"]["lo"], sl[1]["sweep"]["hi"] - sl[1]["sweep"]["lo"]) == (0, 1 << 26) and sl[1]["status"] == "pass", str([(x["status"], x["sweep"]["lo"], x["sweep"]["hi"]) for x in sl[:3]]))
    pids = [int(open(os.path.join(R.state, f)).read()) for f in os.listdir(R.state) if f.startswith("hang-")]
    c("M3Q device stall: the stalled stand-in's process is gone", bool(pids) and not any(pid_alive(p) for p in pids), str(pids))
    # a tool that wrote no line: the old `hang` (an old tool's log)
    R2 = m3q_run(env, "m3q-noline", [{"leg": "soak", "op": M3Q_OP, "nth": [1], "do": "hang"}], [], src=src,
                 done=lambda r: any(x["status"] == "pass" for x in m3q_slices(r)))
    t2 = [x for x in m3q_slices(R2) if x["status"] == "timeout"]
    a2 = (t2[0].get("attribution") or {}) if t2 else {}
    c("M3Q no line: a slice whose tool wrote no line of its time (an old tool's log) is unknown, the card's as before: it paused, and no oracle_timeout was raised",
      len(t2) == 1 and a2.get("by") == "unknown" and a2.get("source") is None and R2.events("pause") and not R2.events("oracle_timeout"), str(a2))
    return out


def scn_m3q_floor(env: Env, src: str = HERE) -> list:
    """Timeouts at every size: the slice is halved to the floor, quarantined after two failures AT the floor, and the sweep goes on past it; other failures quarantine as before."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    FL = 4 << 20
    R = m3q_run(env, "m3q-floor", [{"leg": "soak", "op": M3Q_OP, "from": 1, "to": 4, "do": "oracleslow:60"}], ["--quarantine-after", "2", "--probe-cases", str(1 << 24)], src=src,
                done=lambda r: bool(r.events("quarantine")) and any(x["status"] == "pass" for x in m3q_slices(r)))
    sl = m3q_slices(R)
    to = [x for x in sl if x["status"] == "timeout"]
    c("M3Q floor: four timeouts, all from lo 0, at 16, 8, 4 and 4 x 2^20 encodings (the floor is 4 x 2^20) and no fifth: the halving stops at the floor and two failures there end it",
      [(x["sweep"]["lo"], (x["sweep"]["hi"] - x["sweep"]["lo"]) >> 20) for x in to] == [(0, 16), (0, 8), (0, 4), (0, 4)], str([(x["sweep"]["lo"], x["sweep"]["hi"]) for x in to]))
    q = R.events("quarantine")
    c("M3Q floor: one quarantine event, after the fourth timeout and not before, for [0, 2^22) with the two attempts",
      len(q) == 1 and (q[0].get("lo"), q[0].get("hi"), q[0].get("attempts")) == (0, FL, 2) and "failed to finish 2 times" in q[0]["detail"],
      str([(e.get("lo"), e.get("hi"), e.get("attempts")) for e in q]))
    recs = R.recs
    first_q = next((i for i, r in enumerate(recs) if r.get("type") == "event" and r.get("event") == "quarantine"), None)
    nto_before = sum(1 for r in recs[:first_q] if r.get("type") == "leg" and r.get("status") == "timeout") if first_q is not None else None
    c("M3Q floor: exactly four timeouts were recorded before the quarantine, and the run was never card_lost (oracle timeouts)", nto_before == 4 and R.rc != 3, f"{nto_before}, rc {R.rc}")
    nxt = [x for x in sl if x["status"] == "pass"]
    c("M3Q floor: the sweep went on past the quarantined range: the next slice that passed starts at 2^22 and nothing starts inside [0, 2^22) afterwards",
      bool(nxt) and nxt[0]["sweep"]["lo"] == FL and not [x for x in sl[4:] if x["sweep"]["lo"] < FL], str([(x["status"], x["sweep"]["lo"], x["sweep"]["hi"]) for x in sl[:7]]))
    st = open(os.path.join(R.out, "status.txt"), encoding="utf-8").read()
    c("M3Q floor: status.txt's sweep line counts it: `quarantined ranges 1 in 1 item(s)`", "quarantined ranges 1 in 1 item(s)" in st, "")
    out += m3q_report_checks(env, R, src)
    # a no-device failure of a routine slice is quarantined at the second failure at any size, as before
    R2 = m3q_run(env, "m3q-nodev", [{"leg": "soak", "op": M3Q_OP, "nth": [1, 2], "do": "nodevice"}], ["--quarantine-after", "2", "--max-card-failures", "9"], src=src,
                 done=lambda r: bool(r.events("quarantine")))
    q2 = R2.events("quarantine")
    c("M3Q floor: two no-device failures of the same 2^27 slice quarantine it at that size, as before (the halving is for timeouts)",
      len(q2) == 1 and (q2[0].get("lo"), q2[0].get("hi")) == (0, 1 << 27) and not R2.events("slice_retry"), str([(e.get("lo"), e.get("hi")) for e in q2]))
    return out


def m3q_standin_checks(env: Env, src: str = HERE) -> list:
    """The stand-in's two lines are the tool's (the library's patterns, which group `lines` of hw/test_routine_sweep.py holds to the real tool's output): its progress lines
    in a slow-oracle slice (both hosts), its stop line under TERM (POSIX; where no signal can be delivered the check is skipped by name)."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    state = os.path.join(env.tmp, "m3q-standin-state")
    os.makedirs(state, exist_ok=True)
    sc = os.path.join(state, "scenario.json")
    with open(sc, "w") as fh:
        json.dump([{"leg": "soak", "op": M3Q_OP, "nth": [1], "do": "oracleslow:2"}, {"leg": "soak", "op": M3Q_OP, "nth": [2], "do": "devicestall"}], fh)
    e = dict(os.environ, CFT_STANDIN_STATE=state, CFT_STANDIN_SCENARIO=sc, CFT_SOAK_ARTIFACT=os.path.join(env.tmp, "x.xclbin"))
    argv = [sys.executable, "-B", "-I", os.path.join(src, "card_stress_standin.py"), "soak", "--", os.path.join(ROOT, "host", "routine-sweep"), M3Q_OP, "0", "1048576", "all"]
    p = subprocess.run(argv, capture_output=True, text=True, env=e, timeout=60)
    lines = [x for x in (p.stdout + p.stderr).splitlines() if x.startswith("routine-sweep progress")]
    with lib_from(src) as L2:
        c("M3Q stand-in: a slow-oracle slice writes progress lines (at least three in 2 s) and each is matched whole by the library's pattern, then the verdict",
          p.returncode == 0 and len(lines) >= 3 and all(L2.ROUTINE_PROGRESS_LINE.fullmatch(x) for x in lines) and "1048576 encodings, 0 skipped" in p.stdout,
          f"rc {p.returncode}: {lines[:2]} {p.stderr[-200:]}")
        if not POSIX:
            skip("M3Q stand-in: the stop line", "Windows delivers no TERM to a process, so no handler runs (the progress line above is what a log holds there)")
            return out
        q = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=e)
        time.sleep(2.0)
        q.terminate()
        so, se = q.communicate(timeout=30)
        m = L2.ROUTINE_STOP_LINE.fullmatch(next((x for x in se.splitlines() if x.startswith("routine-sweep stopped")), ""))
        c("M3Q stand-in: its device-stall slice under TERM writes the stop line, matched whole by the library's pattern, `in a device call`, exit 143",
          m is not None and m.group(1) == "in a device call" and q.returncode == 143, f"rc {q.returncode}: {se[-200:]}")
    return out


def m3q_report_checks(env: Env, R: Run, src: str = HERE) -> list:
    """The report of a run whose slice was quarantined at the floor: the range named with its values, the attempts, and each timeout's attribution."""
    out: list = []
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), "--no-git", "--no-write", R.out], capture_output=True, text=True,
                       timeout=180, env=dict(os.environ, PYTHONIOENCODING="utf-8"), encoding="utf-8")
    t = p.stdout
    out.append(("M3Q report: the quarantined range is named with the item, [lo, hi) in hex, the swept operand's values (y, for pow at a fixed x), the attempts and when",
                p.returncode == 0 and "quarantined ranges (1; 1 still skipped by a resume, 0 released by the floor rule):" in t
                and re.search(r"^  pow-f32-x3f7fffff-d7043fd38-all \[0x00000000, 0x00400000\) = y from 0 up to 5\.88e-39 \(not included\), 2 attempts, at \d{4}-\d\d-\d\d \d\d:\d\d:\d\d; none of it covered since$",
                              t, re.M) is not None, f"rc {p.returncode}: {t[t.find('quarantined ranges') - 100:][:500] if 'quarantined ranges' in t else p.stderr[-300:]}"))
    out.append(("M3Q report: the timeouts are counted by whose they were (the four of the run are the oracle's), on the line after the slices'",
                re.search(r"^timeouts by whose they were: oracle 4, card 0, unknown 0 ", t, re.M) is not None, ""))
    return out


def m3q_replay_checks(env: Env, src: str = HERE) -> list:
    """Night 1201's own records (its quarantined ranges are the box's), a copy of them, with no card: the planner of this code rebuilds the retry from them. Named by CARD_STRESS_NIGHT_1201
    (the run directory holding metrics.jsonl); skipped by name without it."""
    d0 = os.environ.get("CARD_STRESS_NIGHT_1201")
    if not d0 or not os.path.exists(os.path.join(d0, "metrics.jsonl")):
        skip("M3Q replay", "CARD_STRESS_NIGHT_1201 does not name a run directory holding a metrics.jsonl (the lead's box/nightly-1201/run)")
        return []
    out: list = []
    work = os.path.join(env.tmp, "m3q-replay")
    os.makedirs(work, exist_ok=True)
    shutil.copy(os.path.join(d0, "metrics.jsonl"), os.path.join(work, "metrics.jsonl"))           # load_state repairs a torn tail in place: a copy
    pfx = fake_mpfr_prefix(os.path.join(env.tmp, "m3q-replay-pin"))
    with driver_from(src, ["--mpfr-prefix", pfx]) as (mod, d, L2):
        d.out, d.metrics = work, os.path.join(work, "metrics.jsonl")
        d.items = L2.sweep_items(mpfr=True)
        d.load_state()
        full = {it.name.split("-d")[0]: it.name for it in d.items if it.tool == "routine"}
        out.append(("M3Q replay: from night 1201's records no range is quarantined (the nine failed twice at full size and never at the floor)", not d.quarantine, str(d.quarantine)))
        img = mod.Image("quad", "/x/quad.xclbin", 4, "u50", None)
        want = {"pow-f32-x3f7fffff": 0x30b00000, "pow-f32-x3f800001": 0x34f00000, "powr-f32-x3f7fffff": 0x30300000, "powr-f32-x3f800001": 0x31200000,
                "powr-f32-x7f7fffff": 0x3ed00000, "pow-f32-x3fc00000": 0x43f00000}
        got = {}
        for nm, lo in want.items():
            j = d.plan_wave(img, 3600.0, 1, [full[nm]])
            got[nm] = (j[0]["lo"], j[0]["hi"] - j[0]["lo"]) if j else None
        out.append(("M3Q replay: each of the six items the nine ranges and pow's x = 1.5 belong to is served again from its first uncovered lo, at no more than half of the size that timed out",
                    all(got[nm] and got[nm][0] == lo and got[nm][1] <= 101_711_872 // 2 for nm, lo in want.items()), str({k: (hex(v[0]), v[1]) for k, v in got.items() if v})))
    return out


def m3q_released_checks(env: Env, src: str = HERE) -> list:
    """Send-back 1: the report of a records file holding both kinds of quarantine - a routine range that timed out twice at a size above the floor (the old rule's, which a driver
    of the floor rule rebuilds no quarantine for: RELEASED), and three that it still holds (a routine range quarantined at the floor, a routine one a no-device open quarantined at a large
    size, another tool's that timed out twice at a large size) - says which is which, in the header's counts and on each line."""
    out: list = []
    A, FL = 1 << 20, 4 << 20
    rt, other = M3Q_ITEM, "sqrt32-rne"
    recs = []
    n = 0

    def leg(status, lo, hi, item, tool):
        nonlocal n
        n += 1
        r = m3q_leg(status, lo, hi, item=item, tool=tool, n=n * 10)
        r["start"] = r["end"] = f"2026-12-01 10:00:{n:02d}"
        return r

    def ev(item, lo, hi, detail_only):
        r = {"type": "event", "event": "quarantine", "ts": "2026-12-01 11:00:00", "epoch": 1.0e9 + 5000,
             "detail": f"{item} [{lo}, {hi}) failed to finish 2 times; the sweep moves past it", "item": item}
        if not detail_only:
            r.update(lo=lo, hi=hi, attempts=2)
        return r
    for _ in range(2):
        recs.append(leg("timeout", 0, 97 * A, rt, "routine"))                       # released: timeouts only, above the floor
    recs.append(ev(rt, 0, 97 * A, True))                                              # (a record from before the event's fields: its detail text)
    for _ in range(2):
        recs.append(leg("timeout", 200 * A, 200 * A + FL, rt, "routine"))             # held: at the floor
    recs.append(ev(rt, 200 * A, 200 * A + FL, False))
    for _ in range(2):
        recs.append(leg("no_device", 400 * A, 497 * A, rt, "routine"))                # held: a no-device open, at a large size
    recs.append(ev(rt, 400 * A, 497 * A, False))
    for st in ("timeout", "timeout", "no_device"):
        recs.append(leg(st, 600 * A, 697 * A, rt, "routine"))                          # released: of three failed slices only the no-device one counts, and the event says 2 attempts
    recs.append(ev(rt, 600 * A, 697 * A, False))
    for _ in range(2):
        recs.append(leg("timeout", 0, 97 * A, other, "divsqrt"))                       # held: another tool's timeouts
    recs.append(ev(other, 0, 97 * A, False))
    d = os.path.join(env.tmp, "m3q-released")
    m3q_write_metrics(os.path.join(d, "metrics.jsonl"), recs)
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), "--no-git", "--no-write", d], capture_output=True, text=True,
                       timeout=180, env=dict(os.environ, PYTHONIOENCODING="utf-8"), encoding="utf-8")
    t = p.stdout
    lines = [x for x in t.splitlines() if x.startswith("  ") and "failed" not in x and "[0x" in x and "attempts" in x]
    rel = [x for x in lines if "RELEASED by the floor rule" in x]
    out.append(("M3Q released: the header counts four quarantined ranges, three still skipped by a resume and one released by the floor rule",
                "quarantined ranges (5; 3 still skipped by a resume, 2 released by the floor rule)" in t, f"rc {p.returncode}: {[x for x in t.splitlines() if 'quarantined ranges' in x][:2]}"))
    out.append(("M3Q released: exactly two lines say RELEASED: the routine range that timed out twice above the floor (its event has no fields, read by its detail text) and the mixed one "
                "(two timeouts above the floor and a no-device open: the driver counts one failure, so it quarantines nothing, and the report agrees)",
                len(rel) == 2 and any("[0x00000000, 0x06100000)" in x for x in rel) and any("[0x25800000, 0x2b900000)" in x for x in rel), str(rel)))
    out.append(("M3Q released: the floor-sized range, the one two no-device opens quarantined and the other tool's carry no RELEASED, five lines in all",
                len(lines) == 5 and not [x for x in lines if "RELEASED" in x and ("0x0c800000" in x or "0x19000000" in x)] and sum("RELEASED" in x for x in lines) == 2, str(lines)))
    return out


def m3q_stall_drop_checks(env: Env, src: str = HERE) -> list:
    """Send-back 1: a CFT_SWEEP_STALL in the driver's own environment does not reach a routine job (the stand-in prints the variable as its job was handed it)."""
    out: list = []
    R = m3q_run(env, "m3q-stalldrop", [], [], src=src, extra_env={"CFT_SWEEP_STALL": "oracle:600"},
                done=lambda r: any(x["status"] == "pass" for x in m3q_slices(r)))
    sl = [x for x in m3q_slices(R) if x["status"] == "pass"]
    txt = log_text(R, sl[0]) if sl else ""
    out.append(("M3Q stall drop: with CFT_SWEEP_STALL=oracle:600 in the driver's environment the first routine slice passed, and its job was handed the variable unset",
                bool(sl) and "standin: env CFT_SWEEP_STALL=<unset>" in txt and "oracle:600" not in txt, txt[:300]))
    return out


def m3q_term_hold_drop_checks(env: Env, src: str = HERE) -> list:
    """Send-back 3: a CFT_SWEEP_TERM_HOLD (and a CFT_SWEEP_STALL) in the driver's own environment does not reach what Driver.spawn starts with the sweep jobs' drop list: the real spawn
    is called, with a child that prints the two variables as it was handed them."""
    code = """import sys, os, tempfile
sys.path.insert(0, sys.argv[1])
import card_stress as C
class D:
    children = {}
    def wrap(self, argv, t):
        return list(argv)
d = tempfile.mkdtemp()
lg = os.path.join(d, "l")
os.environ["CFT_SWEEP_TERM_HOLD"] = "3"
os.environ["CFT_SWEEP_STALL"] = "oracle:600"
child = "import os; print('hold=' + os.environ.get('CFT_SWEEP_TERM_HOLD', '<unset>') + ' stall=' + os.environ.get('CFT_SWEEP_STALL', '<unset>'))"
p, f, full = C.Driver.spawn(D(), [sys.executable, "-c", child], {}, lg, d, 30, drop=C.SWEEP_JOB_DROPS)
p.wait()
f.close()
print(open(lg).read().strip())
"""
    q = subprocess.run([sys.executable, "-B", "-I", "-c", code, src], capture_output=True, text=True, timeout=120, cwd=ROOT)
    return [("M3Q term hold drop: with CFT_SWEEP_TERM_HOLD=3 and CFT_SWEEP_STALL=oracle:600 in the driver's environment, a job spawned with SWEEP_JOB_DROPS is handed both unset",
             q.returncode == 0 and q.stdout.strip().endswith("hold=<unset> stall=<unset>"), (q.stdout + q.stderr)[-300:])]


def scn_m3q(env: Env, src: str = HERE) -> list:
    return (m3q_attribution_checks(src) + m3q_planner_checks(env, src) + m3q_standin_checks(env, src) + scn_m3q_oracle(env, src) + scn_m3q_stall(env, src)
            + scn_m3q_floor(env, src) + m3q_released_checks(env, src) + m3q_stall_drop_checks(env, src) + m3q_term_hold_drop_checks(env, src) + m3q_replay_checks(env, src))


def group_routine(env: Env, src: str = HERE) -> list:
    """Parcel M4X2, the routine items: the catalog and its digests, the marks' parser on the real logs and every damage, the stand-in, the driver's plans and guard, the items served
    and covered in a dry run with their report and reduced night, refused without --mpfr-prefix, and the build step over test doubles (POSIX)."""
    return (routine_catalog_checks(src) + routine_parser_checks(src) + routine_pow_checks(src) + routine_fe_checks(src) + routine_makefile_checks(src) + routine_driver_checks(env, src)
            + scn_routine_items(env, src) + scn_routine_build(env, src))


def group_wide(env: Env, src: str = HERE) -> list:
    """Parcel HXc, the wide-format items: the catalog and its real logs, the driver's command line and plans, the items served and covered,
    refused without --mpfr-prefix, and the build line with MPFR on the driver's real path over test doubles (POSIX)."""
    return (format_table_checks(src) + wide_catalog_checks(src) + wide_c5_catalog_checks(src) + wide_driver_checks(env, src)
            + scn_wide_items(env, src) + scn_wide_refused(env, src) + scn_wide_c5_items(env, src) + scn_wide_c5_refused(env, src)
            + scn_wide_build(env, src))


# ---------------------------------------------------------------------------------------
# parcel P5 (2026-10-22): the driver before the nights run it. KL-39 the status file's telemetry line, KL-32 the HBM temperature's zeros in
# the report, KL-23 a random slice held to its count in a default run, KL-42 the images' manifests, KL-44 vectors/out, KL-13 buildreal's copy
# ---------------------------------------------------------------------------------------

def red_not_crash(fn):
    """P5's checks call what the fixes added (a library function, a driver method): run against code that lacks it - the base's, which is how this branch
    shows its checks red - an AttributeError is one RED CHECK naming what is missing, not a crash of the whole suite that hides the other groups."""
    def wrapper(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:
            import traceback
            return [(f"{fn.__name__}: the code under test has what this check needs", False, repr(e) + " " + traceback.format_exc()[-240:])]
    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


# a sample as xbutil's JSON gives it, by report: five temperatures (the HBM one at 0, as it reads in most samples), the power the card draws
# and thirty rails (take_sample prefixes each label with its report)
TEL_THERMAL = {"devices[0].thermals.FPGA HBM.temp_C": 0.0, "devices[0].thermals.FPGA.temp_C": 36.0, "devices[0].thermals.Int Vcc.temp_C": 41.0,
               "devices[0].thermals.PCB Top Front.temp_C": 32.0, "devices[0].thermals.PCB Top Rear.temp_C": 35.0}
TEL_ELECTRICAL = dict({"devices[0].electrical.power_consumption_max_watts": 150.0, "devices[0].electrical.power_consumption_watts": 20.5},
                      **{f"devices[0].electrical.power_rails.Rail {i}.current.amps": float(i) for i in range(30)})


def telemetry_status_checks(src: str = HERE) -> list:
    """KL-39 (2026-10-22): status.txt's telemetry line carried None for the sample's time and the first six values of the record, because
    the driver kept the sample it had built and append_record stamped the time on its own copy. In-process: a sample is taken (the vendor
    tool's answers are given), status.txt is written, and its line is read; and the line's builder on the cases it has words for."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    try:
        with driver_from(src, ["--telemetry-reports", "thermal,electrical"]) as (mod, d, L2):
            os.makedirs(d.out, exist_ok=True)
            d.run_id = "p5"
            d.examine = lambda tool, rep, mode: (dict({"thermal": TEL_THERMAL, "electrical": TEL_ELECTRICAL}[rep]), "", None)
            d.telemetry("timer")
            d.write_status()
            recs = [r for r in L2.read_records(d.metrics)[0] if r.get("type") == "telemetry"]
            ts = recs[-1].get("ts") if recs else None
            with open(d.status_path, "r", encoding="utf-8") as fh:
                line = next((ln for ln in fh.read().splitlines() if ln.startswith("telemetry  ")), "")
            shown = [p for p in line.split("): ", 1)[1].split("; ")] if "): " in line else []
            vals = [p for p in shown if "=" in p]
            c("telemetry status: the line begins with the sample's own time, the ts of its record in metrics.jsonl, and says what took it "
              "- never None", isinstance(ts, str) and bool(ts) and line.startswith(f"telemetry  {ts} (timer): ") and "None" not in line
              and (d.last_tel or {}).get("ts") == ts, f"ts {ts!r}: {line[:160]}")
            c("telemetry status: it names more than six values (12 of this sample's 37), the temperatures first, then the power the card "
              "draws, then the rest in the record's order, and counts what it leaves out",
              len(vals) == 12 and all(v.startswith("thermal.") for v in vals[:5]) and all("power_consumption" in v for v in vals[5:7])
              and vals[7].startswith("electrical.") and shown[-1] == "25 more value(s) in metrics.jsonl", f"{len(vals)}: {shown[-3:]}")
            c("telemetry status: the HBM temperature's 0 is marked as no reading, and only that value is",
              sum("(no reading)" in v for v in vals) == 1 and "FPGA HBM.temp_C=0.0 (no reading)" in line, line[:300])
            c("telemetry status: the line is the library's telemetry_line of the kept record (one builder, no copy in the driver)",
              line == L2.telemetry_line(d.last_tel), "")
            nov = L2.telemetry_line({"ts": "2026-10-22 06:00:00", "when": "end", "image": None, "values": None, "error": "thermal: no values"})
            c("telemetry status: a sample with no values says so and why, as before; one with no time says that, not None",
              nov == "telemetry  2026-10-22 06:00:00 (end): no values parsed (thermal: no values)"
              and L2.telemetry_line({"values": {"electrical.x": 1.0}}) == "telemetry  time not recorded: electrical.x=1.0", nov)
    except Exception as e:                     # a driver that cannot be driven this way is a red check, not a crash
        c("telemetry status: the driver could be driven in-process", False, repr(e))
    return out


def run_report(src: str, run_dir: str, json_path: str):
    """The report script of the code under test on a run directory: (text, the summary as data)."""
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), run_dir, "--json", json_path, "--no-write"],
                       capture_output=True, text=True, timeout=120)
    try:
        with open(json_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = {}
    return p.stdout, data


@red_not_crash
def hbm_report_checks(src: str = HERE) -> list:
    """KL-32 (2026-10-22): the card's FPGA HBM temperature reads 0 in most samples (670 of 865 in the long run), and the report's range for it
    was that artifact. Synthetic runs of ten samples: the zeros are counted by name and left out of the label's statistics; a rail that reads a
    flat 0 in every sample is not touched; a label that read 0 in every sample has no range; a run with no zero says nothing."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    hbm = "thermal.devices[0].thermals.FPGA HBM.temp_C"
    fpga = "thermal.devices[0].thermals.FPGA.temp_C"
    rail = "electrical.devices[0].electrical.power_rails.1.2 Volts HBM.current.amps"
    tmp = tempfile.mkdtemp(prefix="cs-hbm-")

    def make(name: str, hbm_values: list):
        d = os.path.join(tmp, name)
        os.makedirs(d)
        t = 1_800_000_000.0
        recs = [{"type": "run_start", "v": 1, "ts": L.iso(t), "epoch": t, "run_id": "hbm-0", "host": "fixture", "out": d, "argv": [],
                 "settings": {"until": None, "quick": False, "dry_run": True}, "tree": {"commit": "a" * 40}, "images": {},
                 "deadline": None, "resumed": False}]
        for i, x in enumerate(hbm_values):
            t += 60
            recs.append({"type": "telemetry", "v": 1, "ts": L.iso(t), "epoch": t, "cycle": 1, "image": "quad", "when": "timer", "ok": True,
                         "values": {hbm: x, fpga: 36.0 + i % 3, rail: 0.0}, "host": None, "raw": None, "error": None})
        with open(os.path.join(d, "metrics.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for r in recs:
                fh.write(json.dumps(r) + "\n")
        text, data = run_report(src, d, os.path.join(tmp, name + ".json"))
        T = data.get("telemetry", {})
        return text, T, {x["label"]: x for x in T.get("labels", [])}

    try:
        mixed = [0.0, 0.0, 0.0, 35.0, 0.0, 33.0, 32.0, 0.0, 0.0, 31.0]
        text, T, lab = make("mixed", mixed)
        c("hbm report: the zeros are counted by name (6 of 10 samples) in the summary and in the text",
          T.get("no_reading") == [{"label": hbm, "zero": 6, "of": 10, "kept": 4}]
          and re.search(r"^  NO READING: %s read 0 in 6 of 10 samples\." % re.escape(hbm), text, re.M) is not None, str(T.get("no_reading")))
        c("hbm report: and left out of the label's range: its samples are the 4 that read, 31 to 35 (not 0 to 35)",
          hbm in lab and (lab[hbm]["n"], lab[hbm]["min"], lab[hbm]["max"]) == (4, 31.0, 35.0), str(lab.get(hbm)))
        c("hbm report: nothing else is touched: the FPGA temperature keeps its 10 samples, and a rail that reads a flat 0 in every sample "
          "keeps its 10 and its range 0 to 0 and is not called a missing reading",
          lab.get(fpga, {}).get("n") == 10 and lab.get(rail, {}).get("n") == 10 and (lab[rail]["min"], lab[rail]["max"]) == (0.0, 0.0)
          and all(x["label"] != rail for x in T.get("no_reading", [])), str((lab.get(fpga), lab.get(rail))))
        text, T, lab = make("allzero", [0.0] * 10)
        c("hbm report: a label that read 0 in every sample has no range at all, and the text says every sample read 0",
          hbm not in lab and T.get("no_reading") == [{"label": hbm, "zero": 10, "of": 10, "kept": 0}]
          and "every sample read 0" in text and lab.get(fpga, {}).get("n") == 10, str(T.get("no_reading")))
        text, T, lab = make("nozero", [35.0, 34.0, 33.0, 32.0, 31.0, 30.0, 31.0, 32.0, 33.0, 34.0])
        c("hbm report: a run whose HBM temperature never reads 0 has no such line, no entry, and the full range",
          T.get("no_reading") == [] and "NO READING" not in text and (lab[hbm]["n"], lab[hbm]["min"], lab[hbm]["max"]) == (10, 30.0, 35.0), str(lab.get(hbm)))
        try:
            with lib_from(src) as L2:
                c("hbm report: the rule is the library's one (the status line uses it too): the HBM temperature at exactly 0, nothing else",
                  L2.no_reading(hbm, 0.0) and L2.no_reading(hbm, 0) and not L2.no_reading(hbm, 31.0) and not L2.no_reading(fpga, 0.0)
                  and not L2.no_reading(rail, 0.0) and not L2.is_hbm_temperature(rail) and not L2.no_reading(hbm, False))
        except AttributeError as e:
            c("hbm report: the rule is the library's one (the status line uses it too): the HBM temperature at exactly 0, nothing else", False, repr(e))
    finally:
        rmtree_force(tmp)
    return out


# -- KL-23: a random slice held to its count ---------------------------------------------

def soak_command(index: dict, nm: str):
    """(tool, op, count, mode) of a RANDOM soak a fixture was made with, read from INDEX.txt: `[env ...] host/<tool> OP COUNT SEED [MODE]`."""
    cmd = re.sub(r" \[\d+ s\]$", "", index[nm][1]).split()
    while cmd and (cmd[0] == "env" or "=" in cmd[0]):
        cmd.pop(0)
    return cmd[0], cmd[1], int(cmd[2], 0), (cmd[4] if len(cmd) > 4 else None)


@red_not_crash
def random_count_checks(src: str = HERE) -> list:
    """KL-23 (2026-10-22): a default run held no random slice to the count it asked, so a random tool that stopped short counted as covered if it
    printed one case. Item.random_cases now gives the cases of every random op whose tool's counting is known, and the suite holds that to the
    REAL tools' logs - 10,000 cases (three batches at 4096) for twelve ops, 200,000 from older logs for div32 and conv32to64, and the chunked tools' at
    20,000 - to the stand-in's own table, and to the catalog."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    with lib_from(src) as L2:
        raises = lambda fn: raises_in(L2, fn)               # noqa: E731
        by = {it.name: it for it in L2.sweep_items()}
        index = fixture_index()
        rows = [("div32-rne", "soak-div32.txt", 4096), ("div64-rne", "rnd-div64.txt", 4096), ("sqrt64-rne", "rnd-sqrt64.txt", 4096),
                ("rint64-rne", "rnd-rint64.txt", 4096), ("conv64to32-rne", "rnd-conv64to32.txt", 4096),
                ("conv32to64", "c5-conv32to64.txt", 4096), ("rem32", "rnd-rem32.txt", 4096), ("rem64", "rnd-rem64.txt", 4096),
                ("logb64", "rnd-logb64.txt", 4096), ("class64", "rnd-class64.txt", 4096),
                ("cvtfrom32-rne", "rnd-cvtfrom32.txt", 4096), ("cvtfrom64-rne", "rnd-cvtfrom64.txt", 4096),
                ("nextup64", "rnd-nextup64.txt", 4096), ("nextdown64", "rnd-nextdown64.txt", 4096),
                ("cvtfrom64-rne", "rnd-cvtfrom64-c16384.txt", 16384), ("nextup64", "rnd-nextup64-c16384.txt", 16384),
                ("div64-rne", "rnd-div64-c16384.txt", 16384)]
        bad = []
        for iname, nm, batch in rows:
            it, t = by[iname], fixture(nm)
            _tool, op, count, mode = soak_command(index, nm)
            want = it.random_cases(count, batch)
            try:
                v = L2.parse_soak(t, index[nm][0], it.op, it.verdict_mode, None, want, None, chunk=None if batch == 4096 else batch)
                held = v.ok and v.counts["cases"] == want
                short = raises(lambda: L2.parse_soak(t, index[nm][0], it.op, it.verdict_mode, None, want + 1, None, chunk=None if batch == 4096 else batch))
            except (L2.VerdictError, TypeError) as e:          # a TypeError: random_cases gave no figure (None + 1), as the base's does for these ops
                held, short = False, str(e)
            if not (op == it.op and held and short is True and want == cases_in(t)):
                bad.append((nm, want, cases_in(t), held, short))
        c("random counts: for every random op but four (cvtto32 and cvtto64, drawn; the two scaleBs, held in the chunk checks), "
          "Item.random_cases is what the REAL tool printed for the count it was asked - at 10,000 "
          "(three batches at 4096) for 12 ops, at 200,000 (older logs) for div32 and conv32to64, at 20,000 through the chunked tools' 16384 for 3 - the log passes with that figure, "
          "and is refused when the slice is asked one case more", not bad and len(rows) == 17, str(bad[:3]))
        c("random counts: the multiples are what the tools do, not the count: four a count for cvtfrom32 and cvtfrom64, the count and eight "
          "for nextup64 and nextdown64, the count for the rest",
          by["cvtfrom32-rne"].random_cases(10000, 4096) == 40000 == cases_in(fixture("rnd-cvtfrom32.txt"))
          and by["nextdown64"].random_cases(10000, 4096) == 10008 == cases_in(fixture("rnd-nextdown64.txt"))
          and by["rem64"].random_cases(10000, 4096) == 10000 == cases_in(fixture("rnd-rem64.txt"))
          and by["cvtfrom64-rne"].random_cases(20000, 16384) == by["cvtfrom64-rne"].random_cases(20000, 4096) == 80000)
        c("random counts: cvtto32 and cvtto64 are NOT held to a count, by name: their cases are the in-range lanes of four targets (the draws'), "
          "so Item.random_cases is None for all ten of their items; the REAL logs show why, and that cases + skipped is four a count "
          "(22,865 + 17,135 and 20,150 + 19,850 at 10,000), which parse_soak does not read - a known limit",
          all(by[f"{op}-{m}"].random_cases(10000, 4096) is None for op in ("cvtto32", "cvtto64") for m in L2.MODES5)
          and list(L2.RANDOM_CASES_DRAWN) == ["cvtto32", "cvtto64"]
          and cases_in(fixture("rnd-cvtto32.txt")) + int(re.search(r"skipped (\d+) lane-target", fixture("rnd-cvtto32.txt")).group(1)) == 40000
          and cases_in(fixture("rnd-cvtto64.txt")) + int(re.search(r"skipped (\d+) lane-target", fixture("rnd-cvtto64.txt")).group(1)) == 40000
          and 0 < cases_in(fixture("rnd-cvtto32.txt")) < 40000)
        gaps = sorted({it.op for it in by.values() if it.kind == "random"
                       and it.op not in L2.SCALEB_LIST and it.op not in L2.RANDOM_CASES and it.op not in L2.RANDOM_CASES_DRAWN})
        c("random counts: every random op in the catalog has a figure or is named as drawn - a new random op with neither is red here, "
          "not unheld without a word", not gaps and len({it.op for it in by.values() if it.kind == "random"}) == 18, str(gaps))
        # the stand-in prints what the tools print, from a table of its own
        sys.path.insert(0, src)
        try:
            si = importlib.import_module("card_stress_standin")
            diff = [(it.op, n, b) for it in by.values() if it.kind == "random" and it.random_cases(1, 4096) is not None
                    for n in (1, 4095, 4096, 4097, 10000, 100000) for b in (4096, 16384)
                    if si.random_cases(it.op, n, b) != it.random_cases(n, b)]
        finally:
            sys.path.remove(src)
            sys.modules.pop("card_stress_standin", None)
        c("random counts: the stand-in's own table gives the library's figure for every op that has one, at six counts and two batches "
          "(two tables read from the tools, neither the other's source)", not diff, str(diff[:3]))
    return out


@red_not_crash
def scn_random_short(env: Env, src: str = HERE) -> list:
    """KL-23 as a process: a DEFAULT run (no --sweep-chunk) whose tool printed one case too few for a random slice. Two card items (div32,
    cvtfrom32 is a host item) and three host ones; the first slice of each came back short. It is parse_error, by the rule, not covered, and
    the item's next slice (the same seed number) passes with its expected_cases recorded."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    ops = {"div32": "div32-rne", "cvtfrom32": "cvtfrom32-rne", "rem32": "rem32", "nextup64": "nextup64"}
    sc = [{"leg": "soak", "op": op, "nth": [1], "do": "shortcase"} for op in ops]
    r = start_driver(env, "randshort", ["--until", until(120), "--sweep-items", ",".join(ops.values())] + SWEEP_ALL_BASE, sc, src=src, to_file=True)

    def served():
        return all(any(x["status"] == "pass" and x["sweep"]["item"] == n for x in r.legs(kind="sweep")) for n in ops.values())

    got = wait_for(served, 90, 0.4)
    stop_run(r)
    r.finish(60)
    for op, name in ops.items():
        mine = sorted((x for x in r.legs(kind="sweep") if x["sweep"]["item"] == name), key=lambda x: x["start_epoch"])
        first, second = (mine + [None, None])[:2]
        c(f"random short {name}: the first slice came back one case short and was refused as parse_error, by the rule "
          f"('cases where the slice has'), with no counts recorded",
          got and first is not None and first["status"] == "parse_error" and first["counts"] is None
          and "cases where the slice has" in (first["reason"] or ""), str(first and (first["status"], first["reason"])))
        c(f"random short {name}: the next slice began from the same seed number and passed, with the figure it was held to recorded as "
          f"expected_cases and printed in full",
          got and second is not None and second["status"] == "pass" and second["sweep"]["seed_n"] == first["sweep"]["seed_n"]
          and second["sweep"].get("expected_cases") == second["counts"]["cases"] and second["counts"]["cases"] > 0, str(second and second["sweep"]))
        iv, served_n, _cases, seeds, _dis = L.sweep_coverage(r.recs)
        c(f"random short {name}: the refused slice is not covered: the item has been served once by the passing slice alone",
          served_n.get(name) == sum(1 for x in mine if x["status"] == "pass") and seeds.get(name, -1) >= 0)
    return out


# -- KL-42: the images' manifests ----------------------------------------------------

def manifest_text(sha: str, commit: str, sources: "str | None" = None, tree: str = "clean", drop: tuple = ()) -> str:
    """A manifest in the real format: the quad's, as hw/rebuild-2022.sh wrote it, with the fields given put in its place."""
    t = fixture("manifest-quad.txt")
    t = re.sub(r"^sha256:.*$", lambda m: f"sha256:        {sha}", t, flags=re.M)
    t = re.sub(r"^commit:.*$", lambda m: f"commit:        {commit}", t, flags=re.M)
    t = re.sub(r"^tree:.*$", lambda m: f"tree:          {tree}", t, flags=re.M)
    t = re.sub(r"^bitstream_sources:.*$", lambda m: f"bitstream_sources: {sources or 'rtl/ and hw/ identical to ' + commit}", t, flags=re.M)
    return "".join(ln for ln in t.splitlines(True) if not any(ln.startswith(k + ":") for k in drop))


@red_not_crash
def manifest_judge_checks(src: str = HERE) -> list:
    """KL-42: the library's judgement of a manifest, on the REAL ones (the three images', as hw/rebuild-2022.sh wrote them and the lead copied
    them from the build host on 2026-10-22) and on those with one field changed. Pure: no git, no driver."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    with lib_from(src) as L2:
        real = {n: fixture(f"manifest-{n}.txt") for n in ("quad", "single", "deep")}
        parsed = {n: L2.parse_manifest(t) for n, t in real.items()}
        shas = {n: parsed[n].get("sha256", "") for n in real}                # (the cross-check against the IMAGES table follows)
        commit = "688b6530e3af18f1de1d82888a8fc8875b1787f4"
        rtl = "44b963dd6ba2fcf99e002c5face5ca94aad4515c"
        c("manifest: the three real manifests parse: sha256, commit, tree and bitstream_sources are read, an indented hdlparam line is not a key, "
          "and `artifact:` names the build's file (cft_hw.xclbin), not the staged one",
          all(parsed[n].get("sha256") == shas[n] and parsed[n].get("commit") == commit and parsed[n].get("tree") == "clean"
              and parsed[n].get("bitstream_sources") == f"rtl/ and hw/ identical to {commit}" and parsed[n].get("artifact") == "cft_hw.xclbin"
              and "hdlparam" in "".join(real[n].splitlines()) and "EN_FP32" not in parsed[n] and "hdlparam" not in parsed[n] for n in real),
          str({n: parsed[n].get("sha256", "")[:12] for n in parsed}))
        # (the driver's own table of the images' hashes was read from VALIDATION.md at 582953c; the manifests are the build host's, 2026-10-22)
        sys.path.insert(0, src)
        try:
            mod = importlib.import_module("card_stress")
            tbl = {n: v[3] for n, v in mod.IMAGES.items()}
        finally:
            sys.path.remove(src)
            sys.modules.pop("card_stress", None)
        c("manifest: each real manifest's sha256 is the hash the driver's IMAGES table holds for that image (two records, made apart, agree)",
          all(tbl.get(n) == parsed[n].get("sha256") for n in real), str(tbl))
        c("manifest: the manifest sits beside its xclbin under the pair of names the staging keeps: cft_hw_quad.xclbin -> cft_hw_quad.manifest.txt",
          L2.manifest_path("/x/cardday-rev8q/cft_hw_quad.xclbin") == "/x/cardday-rev8q/cft_hw_quad.manifest.txt"
          and L2.manifest_path("/x/odd") == "/x/odd.manifest.txt")

        def judge(text, sha, checkout=rtl, rtl_of=lambda cm: rtl, dry=False, dirty=False):
            return L2.judge_manifest(text, sha, checkout, rtl_of, dry=dry, checkout_dirty=dirty)
        # state, refused?, a word the why must carry
        table = [
            ("the real quad manifest, the right image, this checkout's rtl tree", judge(real["quad"], shas["quad"]), "ok", False, "44b963dd6ba2"),
            ("a manifest that is another image's (the single's sha256 on the quad)", judge(real["single"], shas["quad"]), "sha256_mismatch", True, "another image's"),
            ("a manifest with no sha256 line", judge(manifest_text("", commit, drop=("sha256",)), shas["quad"]), "sha256_mismatch", True, "no sha256"),
            ("a manifest whose sha256 is not 64 hex digits", judge(manifest_text("4f99", commit), shas["quad"]), "sha256_mismatch", True, "64 hex"),
            ("a commit whose rtl tree is not this checkout's", judge(real["quad"], shas["quad"], checkout="1" * 40), "rtl_differs", True, "111111111111"),
            ("rtl/ modified when it was built", judge(manifest_text(shas["quad"], commit, f"MODIFIED - rtl/ or hw/ differs from {commit}, this "
                                                                    "bitstream is not reproducible: rtl/cft_x.sv hw/link.cfg "), shas["quad"]),
             "rtl_modified", True, "modified"),
            ("only hw/ modified: the rtl tree is the commit's, and is judged on the trees", judge(manifest_text(shas["quad"], commit, f"MODIFIED - rtl/ or hw/ differs from {commit}, this "
                                                                                                "bitstream is not reproducible: hw/link.cfg "), shas["quad"]), "ok", False, "hw/ differed"),
            ("MODIFIED with no file named", judge(manifest_text(shas["quad"], commit, f"MODIFIED - rtl/ or hw/ differs from {commit}"), shas["quad"]),
             "rtl_modified", True, "modified"),
            ("a DIRTY tree and no bitstream_sources line (a manifest from before the scoped line)", judge(manifest_text(shas["quad"], commit, tree="DIRTY - this artifact does "
                                                                                                                "not correspond to any commit", drop=("bitstream_sources",)), shas["quad"]),
             "rtl_modified", True, "DIRTY"),
            ("a clean tree and no bitstream_sources line: the whole tree was the commit's, so rtl/ was", judge(manifest_text(shas["quad"], commit, drop=("bitstream_sources",)), shas["quad"]),
             "ok", False, "44b963dd6ba2"),
            ("no sources line and no tree line", judge(manifest_text(shas["quad"], commit, drop=("bitstream_sources", "tree")), shas["quad"]),
             "unverified", False, "does not say"),
            ("a commit this checkout does not hold: FLAGGED, not refused", judge(real["quad"], shas["quad"], rtl_of=lambda cm: None), "commit_unknown", False, "688b6530e3af"),
            ("no whole commit named (unknown, as hw/rebuild-2022.sh writes it when git failed)", judge(manifest_text(shas["quad"], "unknown", "rtl/ and hw/ identical to unknown"), shas["quad"]),
             "commit_unknown", False, "no whole commit"),
            ("this checkout's own rtl tree unreadable", judge(real["quad"], shas["quad"], checkout=None), "unverified", False, "cannot be read"),
            ("a manifest whose bitstream_sources names another commit than its commit: line is not read at its word: FLAGGED",
             judge(manifest_text(shas["quad"], commit, "rtl/ and hw/ identical to " + "1" * 40), shas["quad"]), "unverified", False, "not one build's"),
            ("this checkout's rtl/ has uncommitted changes: HEAD's tree is the image's but is not what runs from here: FLAGGED",
             judge(real["quad"], shas["quad"], dirty=True), "unverified", False, "uncommitted"),
            ("... but a commit whose tree differs is refused whether or not the checkout is dirty", judge(real["quad"], shas["quad"], checkout="1" * 40, dirty=True),
             "rtl_differs", True, "111111111111"),
            ("no manifest: FLAGGED, not refused", judge(None, shas["quad"]), "missing", False, "no manifest"),
            ("no manifest in a dry run: neutral", judge(None, shas["quad"], dry=True), "dry_run", False, "stand-in"),
            ("an empty manifest", judge("", shas["quad"]), "sha256_mismatch", True, "no sha256"),
            ("a manifest that is not text at all", judge("\x00\x01 binary\n", shas["quad"]), "sha256_mismatch", True, "no sha256"),
        ]
        bad = []
        for what, r, state, refuse, word in table:
            if not (r["state"] == state and r["refuse"] is refuse and word.lower() in r["why"].lower()):
                bad.append((what, r["state"], r["refuse"], r["why"][:80]))
        every = all(judge(real[n], shas[n])["state"] == "ok" and judge(real[n], shas[n])["commit"] == commit for n in real)
        c("manifest: the judgement, case by case (%d): ok, the refusals, the flags, the dry run's neutral state, and an empty or "
          "binary manifest - each with its own state, whether it refuses, and a reason that names it; and all three real ones are ok" % len(table),
          not bad and every, str(bad[:3]))
        r = judge(real["quad"], shas["quad"])
        c("manifest: an ok verdict carries what run_start records beside the image's SHA-256: the manifest's sha256, commit, tree and "
          "bitstream_sources, and the commit's rtl tree", r["sha256"] == shas["quad"] and r["commit"] == commit and r["rtl"] == rtl
          and r["tree"] == "clean" and r["sources"] == f"rtl/ and hw/ identical to {commit}", str(r))
        ok_s, det_s = L2.manifest_step("quad", r)
        ref = judge(real["quad"], shas["quad"], checkout="1" * 40)
        fl = judge(None, shas["quad"])
        c("manifest: the build step: ok for ok; NOT ok for a refusal, which says REFUSED and the file; ok for a flag, which says NOT CHECKED, by state",
          ok_s and det_s.startswith("ok: ") and not L2.manifest_step("quad", dict(ref, file="cft_hw_quad.manifest.txt"))[0]
          and "REFUSED" in L2.manifest_step("quad", dict(ref, file="cft_hw_quad.manifest.txt"))[1]
          and "cft_hw_quad.manifest.txt" in L2.manifest_step("quad", dict(ref, file="cft_hw_quad.manifest.txt"))[1]
          and L2.manifest_step("quad", fl)[0] and "NOT CHECKED" in L2.manifest_step("quad", fl)[1] and "missing" in L2.manifest_step("quad", fl)[1])
    return out


def manifest_repo(path: str):
    """A scratch repository whose HEAD has two commits that differ in rtl/ (and the files the driver's build step looks for): (path,
    [commit1, commit2], [rtl tree 1, rtl tree 2]), or None where git cannot make one."""
    repo = make_scratch_repo(path, MARKER_FILES)
    if repo is None:
        return None
    os.makedirs(os.path.join(repo, "rtl"), exist_ok=True)
    cs, trees = [], []
    for k in (1, 2):
        with open(os.path.join(repo, "rtl", "a.sv"), "w", newline="\n") as fh:
            fh.write(f"// revision {k}\n")
        if git_in(repo, "add", "-A").returncode != 0 or git_in(repo, "commit", "-q", "-m", f"rtl {k}").returncode != 0:
            return None
        cs.append(git_in(repo, "rev-parse", "HEAD").stdout.strip())
        trees.append(git_in(repo, "rev-parse", "HEAD:rtl").stdout.strip())
    return repo, cs, trees


def stage_images(env: Env, tag: str, manifests: dict) -> dict:
    """Copies of the test's three images (each file with its SHA256SUMS) in a directory of their own, each with the manifest text given for
    it beside it under the staged pair of names (none for a name not in `manifests`): {name: path}."""
    out = {}
    for n, p in env.imgs.items():
        d = os.path.join(env.tmp, f"mf-{tag}", n)
        os.makedirs(d, exist_ok=True)
        q = os.path.join(d, os.path.basename(p))
        shutil.copy(p, q)
        shutil.copy(os.path.join(os.path.dirname(p), "SHA256SUMS"), os.path.join(d, "SHA256SUMS"))
        if manifests.get(n) is not None:
            with open(q[:-len(".xclbin")] + ".manifest.txt", "w", encoding="utf-8", newline="\n") as fh:
                fh.write(manifests[n])
        out[n] = q
    return out


def manifest_driver_checks(env: Env, src: str = HERE) -> list:
    """KL-42, in-process, on a Driver rooted in a scratch repository (two commits, rtl/ differing): pre_check reads each image's manifest
    and holds it to the image and to HEAD's rtl tree, and the build step's manifest check refuses or flags - exactly as a real (not dry)
    run does, which a dry run's process cannot show for a missing manifest (its stand-ins have none, by design)."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    mr = manifest_repo(os.path.join(env.tmp, "mfrepo-unit"))
    if mr is None:
        skip("manifest driver", "git cannot make a scratch repository on this host")
        return out
    repo, (c1, c2), (t1, t2) = mr
    sha = env.shas["quad"]
    other = "0123456789abcdef0123456789abcdef01234567"
    cases = {"ok": manifest_text(sha, c2), "differs": manifest_text(sha, c1), "sha": manifest_text(env.shas["single"], c2),
             "unknown": manifest_text(sha, other), "modified": manifest_text(sha, c2, f"MODIFIED - rtl/ or hw/ differs from {c2}, this "
                                                                                   f"bitstream is not reproducible: rtl/a.sv "), "none": None}
    want = {"ok": ("ok", False), "differs": ("rtl_differs", True), "sha": ("sha256_mismatch", True), "unknown": ("commit_unknown", False),
            "modified": ("rtl_modified", True), "none": ("missing", False)}
    got: dict = {}
    try:
        for dry in (False, True):
            for key, text in cases.items():
                if dry and key not in ("none", "ok"):
                    continue
                imgs = stage_images(env, f"unit-{key}-{int(dry)}", {"quad": text})
                with driver_from(src, ["--root", repo]) as (mod, d, L2):
                    d.dry = dry
                    os.makedirs(d.out, exist_ok=True)
                    d.started = True
                    d.images["quad"] = mod.Image("quad", imgs["quad"], 4, "u50-rev8-quad", None)
                    d.pre_check()
                    steps: list = []
                    d.check_manifest(d.images["quad"], lambda n, ok, det: steps.append((n, ok, det)))
                    evs = [r for r in (L2.read_records(d.metrics)[0] if os.path.exists(d.metrics) else []) if r.get("type") == "event"]
                    got[(key, dry)] = (dict(d.images["quad"].manifest or {}), steps, evs, dict(d.tree))
    except Exception as e:                     # a driver that cannot be driven this way is a red check, not a crash
        import traceback
        c("manifest driver: the driver could be driven in-process", False, repr(e) + " " + traceback.format_exc()[-400:])
        return out
    bad = []
    for key, (state, refuse) in want.items():
        m, steps, evs, _tree = got[(key, False)]
        flagged = state in ("commit_unknown", "missing")
        step_ok = (len(steps) == 1 and steps[0][0] == "manifest quad" and steps[0][1] is (not refuse)
                   and (state in steps[0][2]) and (("NOT CHECKED" in steps[0][2]) is flagged))
        ev_ok = (len(evs) == 1 and evs[0]["event"] == "image_manifest_unchecked" and evs[0]["state"] == state) if flagged else not evs
        if not (m.get("state") == state and m.get("refuse") is refuse and step_ok and ev_ok and m.get("file") == "cft_hw_quad.manifest.txt"):
            bad.append((key, m.get("state"), m.get("refuse"), steps, [e["event"] for e in evs]))
    c("manifest driver: a real run judges the manifest beside the image: ok; the sha256 of another image, a commit whose rtl tree is not "
      "HEAD's, and rtl/ modified are REFUSED (the step is not ok); a commit the checkout lacks and a missing manifest are FLAGGED (the step "
      "is ok, says NOT CHECKED, and an event image_manifest_unchecked names the state); only a flag has the event", not bad, str(bad[:2]))
    m = got[("ok", False)][0]
    c("manifest driver: what run_start records for it: the manifest's commit (HEAD's), that commit's rtl tree, its sha256 equal to the "
      "image's, its tree and bitstream_sources, and the file's name - and the tree the run is keyed by is still the checkout's rtl",
      m.get("commit") == c2 and m.get("rtl") == t2 and m.get("sha256") == sha and m.get("tree") == "clean"
      and m.get("sources") == f"rtl/ and hw/ identical to {c2}" and got[("ok", False)][3].get("rtl") == t2, str(m))
    m = got[("differs", False)][0]
    c("manifest driver: the commit with another rtl tree is recorded as what it is (its commit and its tree), and the coverage key stays "
      "the checkout's: tree.rtl is HEAD's, not the manifest's", m.get("commit") == c1 and m.get("rtl") == t1 != t2
      and got[("differs", False)][3].get("rtl") == t2, str(m))
    md, ms = got[("none", True)][0], got[("none", True)][1]
    c("manifest driver: a DRY run with no manifest (the stand-ins' images have none) is neutral: state dry_run, a step that is ok, no event "
      "- and one WITH a manifest is judged as a real run judges it", md.get("state") == "dry_run" and ms and ms[0][1] and not got[("none", True)][2]
      and got[("ok", True)][0].get("state") == "ok", str((md.get("state"), ms)))
    return out


@red_not_crash
def scn_manifests(env: Env, src: str = HERE) -> list:
    """KL-42 as processes: dry runs rooted in the scratch repository, with a manifest beside each stand-in image. A: all three name HEAD:
    ok, recorded in run_start, shown in status.txt and the report. B: the quad's names the other commit (rtl differs): the run does not
    start - exit 3, no leg, the failing step named. C: the single's is the quad's. D: rtl/ modified. E: a commit the checkout lacks:
    flagged, the run goes on. F: no manifests (the dry run's own case): the run is as it always was."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    mr = manifest_repo(os.path.join(env.tmp, "mfrepo"))
    if mr is None:
        skip("manifests", "git cannot make a scratch repository on this host")
        return out
    repo, (c1, c2), (t1, t2) = mr
    base = ["--root", repo, "--quick", "--legs", "api-test", "--no-sweep"]

    def drive(tag, manifests):
        imgs = stage_images(env, tag, manifests)
        args = list(base)
        for n, p in imgs.items():
            args += ["--image", f"{n}={p}"]
        return run_driver(env, "mf-" + tag, args, src=src, cap=120)

    def steps(R, name):
        b = R.last("build")
        return [s for s in (b["steps"] if b else []) if s["name"] == name]

    sh = env.shas
    A = drive("ok", {n: manifest_text(sh[n], c2) for n in sh})
    rs = A.recs[0]
    mfs = {n: rs["images"][n].get("manifest") or {} for n in sh}
    c("manifests A: three manifests that name HEAD and the images' hashes: the run goes (exit 0, every leg passes) and run_start records, "
      "beside each SHA-256, the manifest's commit and its rtl tree (state ok, HEAD's, tree.rtl unchanged)",
      A.rc == 0 and bool(A.legs()) and all(m.get("state") == "ok" and m.get("commit") == c2 and m.get("rtl") == t2 and m.get("sha256") == sh[n]
                                             for n, m in mfs.items()) and rs["tree"]["rtl"] == t2, f"rc {A.rc}: {A.text[-200:]}")
    c("manifests A: ... a build step `manifest <image>` for each, ok", all(len(steps(A, f"manifest {n}")) == 1 and steps(A, f"manifest {n}")[0]["ok"] for n in sh))
    st = open(os.path.join(A.out, "status.txt"), encoding="utf-8").read()
    c("manifests A: status.txt has an `images` line that says each was built at HEAD's commit with its rtl tree",
      re.search(r"^images     quad built at %s, rtl %s \(this checkout's\); single .*; deep " % (c2[:12], t2[:12]), st, re.M) is not None, st[:600])
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), A.out, "--no-write"], capture_output=True, text=True, timeout=120)
    c("manifests A: and the report's header says it of each image", p.returncode == 0 and f"built at {c2[:12]}, rtl {t2[:12]} (this checkout's)" in p.stdout, p.stdout[:300])
    B = drive("differs", dict({n: manifest_text(sh[n], c2) for n in sh}, quad=manifest_text(sh["quad"], c1)))
    fb = steps(B, "manifest quad")
    c("manifests B: the quad's manifest names a commit whose rtl tree is not HEAD's: the run does not start (exit 3), no leg, the build record "
      "is not ok and the step `manifest quad` is the one that failed and says rtl_differs, REFUSED; STOPPED.txt says so",
      B.rc == 3 and not B.legs() and B.last("build") is not None and not B.last("build")["ok"] and len(fb) == 1 and not fb[0]["ok"]
      and "rtl_differs" in fb[0]["detail"] and "REFUSED" in fb[0]["detail"] and all(steps(B, f"manifest {n}")[0]["ok"] for n in ("single", "deep"))
      and os.path.exists(os.path.join(B.out, "STOPPED.txt")) and "rtl_differs" in open(os.path.join(B.out, "STOPPED.txt"), encoding="utf-8").read(),
      f"rc {B.rc}: {B.text[-300:]}")
    c("manifests B: ... run_start had recorded it before the refusal (state rtl_differs, the manifest's commit and rtl tree, tree.rtl HEAD's)",
      (B.recs[0]["images"]["quad"].get("manifest") or {}).get("state") == "rtl_differs"
      and (B.recs[0]["images"]["quad"]["manifest"] or {}).get("rtl") == t1 and B.recs[0]["tree"]["rtl"] == t2)
    C = drive("sha", dict({n: manifest_text(sh[n], c2) for n in sh}, single=manifest_text(sh["quad"], c2)))
    fc = steps(C, "manifest single")
    c("manifests C: a manifest that is another image's (the single's carries the quad's sha256): refused, exit 3, no leg, by name",
      C.rc == 3 and not C.legs() and len(fc) == 1 and not fc[0]["ok"] and "sha256_mismatch" in fc[0]["detail"], f"rc {C.rc}: {C.text[-200:]}")
    D = drive("modified", dict({n: manifest_text(sh[n], c2) for n in sh},
                               deep=manifest_text(sh["deep"], c2, f"MODIFIED - rtl/ or hw/ differs from {c2}, this bitstream is not reproducible: rtl/a.sv ")))
    fd = steps(D, "manifest deep")
    c("manifests D: a manifest that says rtl/ was modified when the image was built: refused, exit 3, no leg, by name",
      D.rc == 3 and not D.legs() and len(fd) == 1 and not fd[0]["ok"] and "rtl_modified" in fd[0]["detail"], f"rc {D.rc}: {D.text[-200:]}")
    E = drive("unknown", dict({n: manifest_text(sh[n], c2) for n in sh}, deep=manifest_text(sh["deep"], "0123456789abcdef0123456789abcdef01234567")))
    fe = steps(E, "manifest deep")
    ev = E.events("image_manifest_unchecked")
    c("manifests E: a manifest that names a commit this checkout does not hold is FLAGGED: the step is ok and says NOT CHECKED, an event "
      "image_manifest_unchecked names the image and the state, run_start records commit_unknown, and the run goes on (exit 0, legs pass)",
      E.rc == 0 and bool(E.legs()) and len(fe) == 1 and fe[0]["ok"] and "NOT CHECKED" in fe[0]["detail"] and "commit_unknown" in fe[0]["detail"]
      and len(ev) == 1 and ev[0]["image"] == "deep" and ev[0]["state"] == "commit_unknown"
      and (E.recs[0]["images"]["deep"].get("manifest") or {}).get("state") == "commit_unknown", f"rc {E.rc}: {E.text[-200:]}")
    F = drive("none", {})
    c("manifests F: no manifests, as a dry run's stand-in images have none: the run is as it always was (exit 0, legs pass, every build step ok), "
      "each image's manifest is recorded as state dry_run, and there is no event and no step to say otherwise",
      F.rc == 0 and bool(F.legs()) and F.last("build")["ok"] and not F.events("image_manifest_unchecked")
      and all((F.recs[0]["images"][n].get("manifest") or {}).get("state") == "dry_run" for n in sh)
      and not [s for s in F.last("build")["steps"] if s["name"].startswith("manifest ") and not s["ok"]], f"rc {F.rc}: {F.text[-200:]}")
    return out


# -- KL-44: vectors/out --------------------------------------------------------------

@red_not_crash
def vectors_checks(env: Env, src: str = HERE) -> list:
    """KL-44 (2026-10-22): the driver neither checked nor made vectors/out, so on a clean clone the selftest leg failed at every third visit of
    each image. The library's check (what `cd vectors && sha256sum -c --quiet SHA256SUMS` says) on planted directories, and the driver's
    build step in-process on a Driver that is not dry."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    tmp = tempfile.mkdtemp(prefix="cs-vec-")
    try:
        with lib_from(src) as L2:
            def tree(name, files, sums=True, extra=None):
                root = os.path.join(tmp, name)
                os.makedirs(os.path.join(root, "vectors", "out"))
                lines = []
                for fn, data in files.items():
                    with open(os.path.join(root, "vectors", "out", fn), "wb") as fh:
                        fh.write(data)
                    lines.append(f"{hashlib.sha256(data).hexdigest()}  out/{fn}")
                if sums:
                    with open(os.path.join(root, "vectors", "SHA256SUMS"), "w", newline="\n") as fh:
                        fh.write("\n".join(lines) + "\n")
                for fn, data in (extra or {}).items():
                    with open(os.path.join(root, "vectors", "out", fn), "wb") as fh:
                        fh.write(data)
                return root
            files = {"a.jsonl": b"one\n", "b.jsonl": b"two\n"}
            whole = tree("whole", files, extra={"unlisted.jsonl": b"not in the record\n"})
            c("vectors: out/ whole and holding to SHA256SUMS passes (an unlisted file does not matter, as for sha256sum -c)",
              L2.vectors_problem(whole) is None, str(L2.vectors_problem(whole)))
            noout = os.path.join(tmp, "noout")
            os.makedirs(os.path.join(noout, "vectors"))
            p = L2.vectors_problem(noout)
            c("vectors: no vectors/out is refused by name (vectors_out_missing) and says `make vectors`",
              p is not None and p.startswith("vectors_out_missing:") and "make vectors" in p, str(p))
            bad = tree("bad", files)
            with open(os.path.join(bad, "vectors", "out", "b.jsonl"), "wb") as fh:
                fh.write(b"tw0\n")
            p = L2.vectors_problem(bad)
            c("vectors: a file that differs from SHA256SUMS is refused by name (vectors_out_mismatch), the file and `make vectors` named",
              p is not None and p.startswith("vectors_out_mismatch:") and "out/b.jsonl (differs)" in p and "make vectors" in p, str(p))
            gone = tree("gone", files)
            os.remove(os.path.join(gone, "vectors", "out", "a.jsonl"))
            p = L2.vectors_problem(gone)
            c("vectors: a listed file that is missing is refused the same way", p is not None and p.startswith("vectors_out_mismatch:")
              and "out/a.jsonl (missing)" in p, str(p))
            p1 = L2.vectors_problem(tree("nosums", files, sums=False))
            c("vectors: out/ with no SHA256SUMS to hold it to is refused by name (vectors_out_unheld)", p1 is not None and p1.startswith("vectors_out_unheld:"), str(p1))
            malformed = tree("malformed", files)
            with open(os.path.join(malformed, "vectors", "SHA256SUMS"), "w", newline="\n") as fh:
                fh.write("not a sha256 line\n")
            pm = L2.vectors_problem(malformed)
            emptyrec = tree("emptyrec", files)
            with open(os.path.join(emptyrec, "vectors", "SHA256SUMS"), "w", newline="\n") as fh:
                fh.write("\n")
            pe = L2.vectors_problem(emptyrec)
            pn, pb = L2.vectors_problem(noout), L2.vectors_problem(bad)
            # the tracked record CHANGED while vectors/out is whole: well formed, a wrong hash for out/b.jsonl. `make vectors` writes vectors/out only and cannot clear this
            changed = tree("changedrec", files)
            rec_path = os.path.join(changed, "vectors", "SHA256SUMS")
            with open(rec_path, "r", encoding="utf-8") as fh:
                rec_text = fh.read()
            with open(rec_path, "w", newline="\n") as fh:
                fh.write(rec_text.replace(hashlib.sha256(b"two\n").hexdigest(), "0" * 64))
            pc = L2.vectors_problem(changed)
            c("vectors: a CHANGED tracked record - well formed, a wrong hash for out/b.jsonl, vectors/out whole - is refused as a mismatch (the file named), and the refusal "
              "names the remedy that clears it, `git checkout -- vectors/SHA256SUMS`, beside `make vectors`, which writes vectors/out only and cannot",
              pc is not None and pc.startswith("vectors_out_mismatch:") and "out/b.jsonl (differs)" in pc and "git checkout -- vectors/SHA256SUMS" in pc
              and "make vectors" in pc, str(pc))
            c("vectors: what each refusal says puts it right: the three vectors_out_unheld ones (the tracked record missing, malformed, empty) say `git checkout -- "
              "vectors/SHA256SUMS` and do not send the operator to `make vectors`, which writes vectors/out/SHA256SUMS, another file, and would not restore the tracked "
              "one; the missing refusal says `make vectors` and not `git checkout`; the mismatch refusal, which cannot tell a differing vectors/out from a changed record, names both",
              all(q is not None and q.startswith("vectors_out_unheld:") and "git checkout -- vectors/SHA256SUMS" in q and "make vectors" not in q for q in (p1, pm, pe))
              and pn is not None and "make vectors" in pn and "git checkout" not in pn
              and all(q is not None and "make vectors" in q and "git checkout -- vectors/SHA256SUMS" in q for q in (pb, pc)), str((p1, pm, pe, pn, pb, pc)))
            esc = tree("esc", files)
            with open(os.path.join(esc, "vectors", "SHA256SUMS"), "a", newline="\n") as fh:
                fh.write(f"{hashlib.sha256(b'x').hexdigest()}  ../outside.txt\n")
            p2 = L2.vectors_problem(esc)
            c("vectors: a SHA256SUMS line that points outside vectors/ is refused, not followed", p2 is not None and "outside vectors/" in p2, str(p2))
            # the repository's own record has the shape this reads
            with open(os.path.join(ROOT, "vectors", "SHA256SUMS"), "r", encoding="utf-8") as fh:
                lines = [ln for ln in fh.read().splitlines() if ln.strip()]
            c("vectors: the repository's vectors/SHA256SUMS is read by this check's own line pattern: every line is '<sha256>  out/<file>'",
              len(lines) >= 100 and all(re.fullmatch(r"[0-9a-f]{64}  out/\S+", ln) for ln in lines), f"{len(lines)} lines")
        # the driver's build step, not dry: which runs look, and which say why not
        rows = []
        for label, extra, dry, disabled, root, want_ok, want_text in (
                ("selftest in the battery, vectors/out missing", ["--legs", "api-test,selftest"], False, None, noout, False, "vectors_out_missing"),
                ("selftest in the battery, vectors/out whole", ["--legs", "api-test,selftest"], False, None, whole, True, "holds to it"),
                ("the default battery (selftest in it), vectors/out missing", [], False, None, noout, False, "vectors_out_missing"),
                ("selftest not in the battery", ["--legs", "api-test"], False, None, noout, True, "not in this run's battery"),
                ("--quick (no selftest)", ["--quick"], False, None, noout, True, "not in this run's battery"),
                ("selftest disabled by the build (tool not built)", ["--legs", "api-test,selftest"], False, "cft-selftest was not built", noout, True, "disabled"),
                ("a dry run", ["--legs", "api-test,selftest"], True, None, noout, True, "dry run")):
            with driver_from(src, ["--root", root] + extra) as (mod, d, L2):
                d.dry = dry
                if disabled:
                    d.disabled_legs["selftest"] = disabled
                steps: list = []
                d.check_vectors(lambda n, ok, det: steps.append((n, ok, det)))
                if not (len(steps) == 1 and steps[0][0] == "vectors" and steps[0][1] is want_ok and want_text in steps[0][2]):
                    rows.append((label, steps))
        c("vectors: the build step looks at vectors/out only when the selftest leg will read it (it is in the battery, was built, and the run is "
          "not dry) and then refuses a missing one; every other case passes the step and says why it did not look", not rows, str(rows[:2]))
    finally:
        rmtree_force(tmp)
    return out


# -- KL-13: buildreal's scratch copy ------------------------------------------------------

def copy_tracked(src_root: str, dst_root: str, rels=("host", "hw")) -> list:
    """Copy into dst_root the files git TRACKS under `rels` of src_root, and nothing else: the list of what was copied. buildreal's scratch
    repository was made with shutil.copytree and an ignore list of __pycache__, *.o, *.lo, *.a and *.so, which in a checkout where host/ is
    built also took the executables and the generated build id, so `make` there found the tools up to date and cft-segrun's build id was
    the checkout's, not the scratch repository's: two of its checks failed in every built tree, the gate's fresh clone after its earlier
    stages among them (KL-13). A file git lists that is gone from the working tree is skipped."""
    p = subprocess.run(["git", "-C", src_root, "ls-files", "-z", "--"] + list(rels), capture_output=True, timeout=120)
    if p.returncode != 0:
        raise RuntimeError("git ls-files: " + p.stderr.decode("utf-8", "replace")[-200:])
    copied = []
    for rel in (x.decode("utf-8", "surrogateescape") for x in p.stdout.split(b"\0") if x):
        s = os.path.join(src_root, rel)
        if not os.path.isfile(s):
            continue
        d = os.path.join(dst_root, rel)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)
        copied.append(rel)
    return copied


def copy_tracked_checks() -> list:
    """KL-13: copy_tracked on a scratch repository that looks like a built checkout (built products, a generated header, objects and a
    cache beside the tracked files, and a tracked file that is gone), and on this tree."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    tmp = tempfile.mkdtemp(prefix="cs-trk-")
    try:
        repo = make_scratch_repo(os.path.join(tmp, "repo"))
        if repo is None:
            skip("copy tracked", "git cannot make a scratch repository on this host")
            return []
        tracked = {"host/Makefile": b"all:\n", "host/src/a.c": b"int a;\n", "hw/run.sh": b"#!/bin/sh\n", "hw/sub/b.py": b"b = 1\n", "host/gone.c": b"x\n"}
        for rel, data in tracked.items():
            os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
            with open(os.path.join(repo, rel), "wb") as fh:
                fh.write(data)
        os.chmod(os.path.join(repo, "hw/run.sh"), 0o755)
        git_in(repo, "add", "-A")
        git_in(repo, "commit", "-q", "-m", "tracked")
        os.remove(os.path.join(repo, "host/gone.c"))
        built = ["host/api-test", "host/cft-segrun", "host/gen/build_id.h", "host/libcft.a", "host/src/a.o", "hw/__pycache__/x.pyc", "hw/untracked.sh"]
        for rel in built:
            os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
            with open(os.path.join(repo, rel), "wb") as fh:
                fh.write(b"built\n")
        dst = os.path.join(tmp, "dst")
        copied = copy_tracked(repo, dst)
        got = sorted(os.path.relpath(os.path.join(dp, f), dst).replace("\\", "/") for dp, _d, fs in os.walk(dst) for f in fs)
        want = sorted(r for r in tracked if r != "host/gone.c")
        c("copy tracked: of a scratch repository that looks built, only the files git tracks are copied - not the executables, the generated "
          "build id, the objects and libraries, the cache or an untracked script - and a tracked file gone from the tree is skipped",
          got == want and sorted(copied) == want, f"got {got}")
        c("copy tracked: contents are the working tree's, and a tracked script keeps its execute bit",
          all(open(os.path.join(dst, r), "rb").read() == tracked[r] for r in want)
          and (not POSIX or os.access(os.path.join(dst, "hw/run.sh"), os.X_OK)), "")
        dst2 = os.path.join(tmp, "dst2")
        copied2 = copy_tracked(ROOT, dst2)
        ls = git_out("ls-files", "--", "host", "hw")
        listed = sorted(x for x in (ls or "").splitlines() if x and os.path.isfile(os.path.join(ROOT, x)))
        got2 = sorted(os.path.relpath(os.path.join(dp, f), dst2).replace("\\", "/") for dp, _d, fs in os.walk(dst2) for f in fs)
        old = os.path.join(tmp, "old")
        shutil.copytree(os.path.join(repo, "host"), os.path.join(old, "host"), ignore=shutil.ignore_patterns("__pycache__", "*.o", "*.lo", "*.a", "*.so"))
        took = sorted(os.path.relpath(os.path.join(dp, f), old).replace("\\", "/") for dp, _d, fs in os.walk(old) for f in fs)
        c("copy tracked: the copy it replaces (copytree leaving out only __pycache__, *.o, *.lo, *.a and *.so) takes the built executables and the "
          "generated build id of this same scratch repository - so the check above can fail", "host/api-test" in took and "host/gen/build_id.h" in took
          and "host/libcft.a" not in took and "host/src/a.o" not in took, str(took))
        c("copy tracked: of this tree, exactly what `git ls-files host hw` lists (%d files), built or not" % len(listed),
          ls is not None and len(listed) > 100 and got2 == listed and sorted(copied2) == listed, f"{len(got2)} copied, {len(listed)} listed")
    finally:
        rmtree_force(tmp)
    return out


# ---------------------------------------------------------------------------------------
# the plants: one defect put back into a copy of the code; the scenario for it must FAIL
# ---------------------------------------------------------------------------------------

def make_plant_copy(env: Env, name: str, edits: list) -> str:
    """A copy of hw/'s code (and this test) in a directory of its own with each edit applied.
    An edit that does not match exactly once is an error: a plant that did not apply would
    prove nothing."""
    d = os.path.join(env.tmp, "plant-" + name)
    os.makedirs(d, exist_ok=True)
    # hw/sweep_record.py finds python/ (cft_sign, cft_golden) BESIDE the directory that holds it, so a plant's copy, one level down in
    # env.tmp, needs one there: without it a driver run from a copy that asks for --records cannot start (ModuleNotFoundError: cft_sign),
    # and a plant of that scenario goes red at every check for a reason that is not its own. Made once, by copy, never by link.
    pyd = os.path.join(env.tmp, "python")
    if not os.path.isdir(pyd):
        os.makedirs(pyd)
        shutil.copy(os.path.join(ROOT, "python", "cft_sign.py"), pyd)
        shutil.copytree(os.path.join(ROOT, "python", "cft_golden"), os.path.join(pyd, "cft_golden"),
                        ignore=shutil.ignore_patterns("__pycache__"))
    for f in os.listdir(HERE):
        if f.endswith((".py", ".sh")):
            shutil.copy(os.path.join(HERE, f), os.path.join(d, f))
    if os.path.isdir(FIX) and not os.path.exists(os.path.join(d, "card_stress_fixtures")):
        shutil.copytree(FIX, os.path.join(d, "card_stress_fixtures"))
    if any(e[0] == "figure_extracts.py" for e in edits):          # lives in python/, not hw/: a plant of it gets its own copy
        shutil.copy(os.path.join(ROOT, "python", "figure_extracts.py"), os.path.join(d, "figure_extracts.py"))
    if any(e[0] == "nightly.html" for e in edits):                # lives in site/: a plant of the page gets its own copy (plant_progress lays out a tree for it)
        shutil.copy(os.path.join(ROOT, "site", "nightly.html"), os.path.join(d, "nightly.html"))
    if any(e[0] == "rate_probe.c" for e in edits):                # lives in host/tools/: a plant of the probe tool gets its own copy (group_probe_tool builds it)
        shutil.copy(os.path.join(ROOT, "host", "tools", "rate_probe.c"), os.path.join(d, "rate_probe.c"))
    if any(e[0] == "Makefile" for e in edits):                    # lives in host/: a plant of the Makefile's rule gets its own copy (group_probe_tool makes the tool with it)
        shutil.copy(os.path.join(ROOT, "host", "Makefile"), os.path.join(d, "Makefile"))
    for fname, old, new in edits:
        p = os.path.join(d, fname)
        with open(p, "r", encoding="utf-8", newline="") as fh:
            text = fh.read()
        if text.count(old) != 1:
            raise SystemExit(f"plant {name}: {old[:70]!r} found {text.count(old)} times in {fname}; "
                             f"the plant did not apply, so it would prove nothing")
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(text.replace(old, new))
    return d


def plant_parsers(env: Env, src: str) -> list:
    """The parser group, run as a subprocess from the plant's directory (so it imports the plant's
    card_stress_lib), reading the real tree's tool sources."""
    e = dict(os.environ)
    e["CARD_STRESS_TEST_ROOT"] = ROOT
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "test_card_stress.py"), "--only", "parsers", "--no-plants"],
                       capture_output=True, text=True, env=e, timeout=120)
    bad = [ln.strip()[6:].strip() for ln in p.stdout.splitlines() if ln.startswith("  FAIL  ")]
    if p.returncode != 0 and not bad:
        bad = [f"parser group crashed under the plant: {p.stderr[-200:]}"]
    return [(b, False, "") for b in bad] or [("parser group passes under the plant", True, "")]


def plant_standin(env: Env, src: str) -> list:
    """The `standin` group of THIS test (standin_alive's own checks), run as a subprocess from the plant's directory, so it tests the plant's
    copy of the test; every FAIL line it prints is a failing check, named by its text."""
    e = dict(os.environ)
    e["CARD_STRESS_TEST_ROOT"] = ROOT
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "test_card_stress.py"), "--only", "standin", "--no-plants"],
                       capture_output=True, text=True, env=e, timeout=120)
    bad = [ln.strip()[6:].strip() for ln in p.stdout.splitlines() if ln.startswith("  FAIL  ")]
    if p.returncode != 0 and not bad:
        bad = [f"the standin group crashed under the plant: {p.stderr[-200:]}"]
    return [(b, False, "") for b in bad] or [("the standin group passes under the plant", True, "")]


def plant_sweep_record(env: Env, src: str, groups: str = "host,export,forms") -> list:
    """hw/test_sweep_record.py's own groups, run as a subprocess from the plant's directory, so that it tests the plant's sweep_record.py (and
    the plant's library); the real tree's docs/, certificates/ and python/ are named by SWEEP_RECORD_TEST_ROOT. Every FAIL line it prints is a
    failing check, named by its text. The plants of the signed-record format's version 2 run through it."""
    e = dict(os.environ)
    e["SWEEP_RECORD_TEST_ROOT"] = ROOT
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "test_sweep_record.py"), "--only", groups], capture_output=True, text=True,
                       env=e, timeout=300)
    bad = [ln.strip()[6:].strip() for ln in p.stdout.splitlines() if ln.startswith("  FAIL  ")]
    if p.returncode != 0 and not bad:
        bad = [f"the sweep-record test crashed under the plant: {p.stderr[-200:]}"]
    return [(b, False, "") for b in bad] or [("the sweep-record test passes under the plant", True, "")]


def plant_report(env: Env, src: str) -> list:
    """The report's own test (hw/test_card_stress_report.py), run from the plant's directory so it tests the plant's
    report; every FAIL line it prints is a failing check, named by its text."""
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "test_card_stress_report.py")], capture_output=True,
                       text=True, timeout=300)
    bad = [re.sub(r"^\s*FAIL \[[^\]]*\] ", "", ln).strip() for ln in p.stdout.splitlines() if ln.lstrip().startswith("FAIL [")]
    if p.returncode != 0 and not bad:
        bad = [f"the report test crashed under the plant: {p.stderr[-200:]}"]
    return [(b, False, "") for b in bad] or [("the report test passes under the plant", True, "")]


def plant_progress(env: Env, src: str) -> list:
    """The nightly page's own test (hw/test_card_stress_progress.py), run on the plant's copy of the code and, for a plant of the page, on its copy of
    site/nightly.html, in a tree laid out as the repository is - hw/ and site/ side by side, where the test finds its page and its data file; every FAIL
    line it prints is a failing check, named by its text."""
    root = src + "-tree"
    shutil.rmtree(root, ignore_errors=True)
    hw, site = os.path.join(root, "hw"), os.path.join(root, "site")
    os.makedirs(site)
    shutil.copytree(src, hw, ignore=shutil.ignore_patterns("nightly.html", "__pycache__"))
    page = os.path.join(src, "nightly.html")
    shutil.copy(page if os.path.exists(page) else os.path.join(ROOT, "site", "nightly.html"), os.path.join(site, "nightly.html"))
    shutil.copy(os.path.join(ROOT, "site", "nightly.json"), os.path.join(site, "nightly.json"))
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(hw, "test_card_stress_progress.py")], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=600)
    bad = [re.sub(r"^\s*FAIL\s+", "", ln).strip() for ln in p.stdout.splitlines() if ln.lstrip().startswith("FAIL ")]
    if p.returncode != 0 and not bad:
        bad = [f"the progress test crashed under the plant: {p.stderr[-200:]}"]
    return [(b, False, "") for b in bad] or [("the progress test passes under the plant", True, "")]


def plants(env: Env) -> None:
    """Each plant is one defect put back into a copy of the code, run through the scenario written for it,
    which must FAIL - and fail at the check named for it, not merely somewhere: an earlier draft of this
    went red for every plant because the copy's root was wrong and the driver refused to start. So a
    CONTROL run comes first: an unmodified copy, run through the heaviest scenarios, must pass every check."""
    streak_old = ('        elif st in ("timeout", "no_device"):\n            self.streak += 1\n'
                  '            if self.streak >= self.a.max_card_failures:')
    # CARD_STRESS_PLANT=<text>: a development aid - run only the plants whose name contains it, and no control
    pick = os.environ.get("CARD_STRESS_PLANT")
    # two more development aids (parcel TP, 2026-10-28), for a reader who must run the older plants apart from a parcel's, or check that a change left every
    # plant's anchor text in place without running a scenario: CARD_STRESS_PLANT_EXCEPT=<text> leaves out the plants whose name contains <text> (the control
    # still runs), and CARD_STRESS_PLANT_APPLY_ONLY=1 makes no copy and runs no scenario: each plant is one check, that every one of its edits matches exactly
    # once in the file it names (where this tree keeps it), which is what make_plant_copy would refuse
    leave_out = os.environ.get("CARD_STRESS_PLANT_EXCEPT")
    apply_only = bool(os.environ.get("CARD_STRESS_PLANT_APPLY_ONLY"))
    if not pick and not apply_only:
        ctl = make_plant_copy(env, "control", [])
        for nm, fn in (("normal", scn_normal), ("fail", scn_fail_and_parse), ("nodevice", scn_nodevice),
                       ("parsers", plant_parsers),
                       ("resume", lambda env, src: resume_unit_checks(src) + resume_report_checks(env, src))):
            res = fn(env, ctl)
            bad = [n for n, ok, _ in res if not ok]
            check(f"plants: the CONTROL (an unmodified copy of the code) passes the {nm} checks", not bad, "; ".join(bad)[:300])
        print("plants: control done")
    P = [
        ("a timed-out leg is not classified as a timeout",
         [("card_stress.py", '        if res.timed_out:\n            return ("timeout"', '        if False:\n            return ("timeout"')],
         scn_timeout, ["timeout: the hung leg is status timeout"]),
        ("the stop file is ignored",
         [("card_stress.py", '        if os.path.exists(self.stop_path):\n            return Stop("stop_file"',
           '        if False:\n            return Stop("stop_file"')],
         scn_stopfile, ["stopfile: it ended cleanly: reason stop_file", "stopfile: no leg started after STOP"]),
        ("the guard sees nobody",
         [("card_stress.py", "            users, beside = find_card_users()\n", "            users, beside = [], []\n")],
         scn_guard, ["guard: another process on the card"]),
        ("the disk floor is never checked",
         [("card_stress.py", "            if free < self.a.disk_floor_gb:", "            if False:")],
         scn_diskfloor, ["disk floor: below the floor the driver stops before any leg"]),
        ("a slice that failed to finish is counted covered",
         [("card_stress_lib.py", '        if not item or r.get("status") not in ("pass", "fail"):',
           '        if not item or r.get("status") not in ("pass", "fail", "no_device", "timeout"):')],
         scn_sweep, ["sweep resume: the slice that lost the device before the restart was redone FIRST",
                     "sweep: the coverage the records give is the passed slice alone"]),
        ("a wrong image's SHA-256 is not checked",
         [("card_stress.py", '                if e.get("image_sha256") != img.sha:', "                if False:")],
         scn_fail_and_parse, ["fail: a dt-i that read another image's SHA-256 is a wrong answer"]),
        ("a soak that ran on the software backend passes",
         [("card_stress_lib.py", "        if not dev or sw:\n", "        if False:\n")],
         scn_soak_software, ["a card soak that says 'software backend' is parse_error"]),
        ("nextup32's eight edge cases are forgotten",
         [("card_stress_lib.py", 'verdict_mode="-", extra_cases=8, exact=True))\n    items.append(Item("nextdown32"',
           'verdict_mode="-", extra_cases=0, exact=True))\n    items.append(Item("nextdown32"')],
         scn_normal, ["normal: exit 0, every leg passed"]),
        ("the second consecutive failure does not open another image",
         [("card_stress.py", "        if streak >= 2:\n            other = self.other_image(img)",
           "        if streak >= 99:\n            other = self.other_image(img)")],
         scn_nodevice, ["nodevice: after the second it opens ANOTHER image"]),
        ("the run never stops for a card that does not answer",
         [("card_stress.py", streak_old, streak_old.replace("if self.streak >= self.a.max_card_failures:", "if False:"))],
         scn_cardlost, ["cardlost: after N consecutive failures the driver stops with exit 3"]),
        ("a log with no verdict line passes api-test",
         [("card_stress_lib.py", '    if len(p) + len(f) != 1:\n        raise VerdictError(f"api-test: expected one verdict line',
           '    if False:\n        raise VerdictError(f"api-test: expected one verdict line')],
         scn_fail_and_parse, ["fail: a log no parser can read is parse_error", "the scenario crashed"]),
        ("SIGTERM is not handled",
         [("card_stress.py", "        for s in (signal.SIGINT, signal.SIGTERM):\n            try:\n                signal.signal(s, handler)",
           "        for s in ():\n            try:\n                signal.signal(s, handler)")],
         scn_signal, ["signal: one SIGTERM"]),
        ("an unexpected exception in a cycle ends the run",
         INJECT + [("card_stress.py", "                except Exception as e:\n                    # An unexpected",
                    "                except ZeroDivisionError as e:\n                    # An unexpected")],
         scn_internal_error, ["internal error: an unexpected exception in a cycle is recorded"]),
        ("an --out inside the checkout is accepted",
         [("card_stress.py", "        rel = os.path.relpath(self.out, self.root)\n",
           "        return None\n        rel = os.path.relpath(self.out, self.root)\n")],
         scn_build_refusals, ["build: an --out inside the checkout"]),
        ("the XRT-link assertion is dropped",
         [("card_stress.py", 'step(f"xrt {exe}", rc == 0 and "xrt_coreutil" in out,', 'step(f"xrt {exe}", rc == 0,')],
         scn_buildreal, ["buildreal: tools that ldd says do not link XRT"]),
        ("an item whose slices cannot be read is never disabled",
         [("card_stress.py", "                if self.item_bad[it.name] > self.a.quarantine_after:", "                if False:")],
         scn_item_disabled, ["item disabled: the item whose logs cannot be read"]),
        ("a torn last line of metrics.jsonl is not repaired on resume",
         [("card_stress.py", "        self.repair_tail()\n        recs, _partial, bad = L.read_records(self.metrics)",
           "        recs, _partial, bad = L.read_records(self.metrics)")],
         scn_torn_tail, ["torn tail: the resume ran"]),
        ("an optional tool that is not XRT-linked stops the whole run",
         [("card_stress.py", '            if exe in optional and not (rc == 0 and "xrt_coreutil" in out):', "            if False:")],
         scn_buildreal, ["buildreal: an optional tool (cft-selftest)"]),
        ("the exit status is not compared with the verdict",
         [("card_stress_lib.py", "    if ok and rc != 0:", "    if False:")],
         plant_parsers, ["a pass line with a nonzero exit status is refused", "pass with exit status 1 is refused"]),
        ("verify-image.sh is counted as a card user",
         [("card_stress.py", '"card-identity.sh",\n                "seq_check.py"',
           '"card-identity.sh",\n                "verify-image.sh", "seq_check.py"')],
         lambda env, src: group_commands(src), ["guard rules: hw/verify-image.sh"]),
        ("a verdict line's count is read as 0 when its pattern misses",
         [("card_stress_lib.py", '    m = _one(DT_TOTAL, text, "device-test totals")\n    checks, failed = int(m.group(1)), int(m.group(2))',
           '    m = DT_TOTAL.search(text)\n    checks, failed = (int(m.group(1)), int(m.group(2))) if m else (0, 0)')],
         plant_parsers, ["no totals line is refused"]),
        # parcel EX: the exhaustive conversion and scaleB items, and which items reach the tile
        ("a slice that ran one encoding short is covered",
         [("card_stress_lib.py", '        if enc != cover["encodings"]:', "        if False:")],
         lambda env, src: scn_sweep_short(env, src, SWEEP_ALL_BASE) + plant_parsers(env, src),
         ["sweep short cvtto32-all-rne: the first 2 slice(s) came back short", "a slice shorter by one encoding than the log is refused"]),
        ("a slice that made one check too few is covered",
         [("card_stress_lib.py", "        if cases + skp != want:", "        if False:")],
         lambda env, src: scn_sweep_short(env, src, SWEEP_ALL_BASE) + plant_parsers(env, src),
         ["sweep short cvtto32-all-rup: the first 2 slice(s)", "sweep short cvtto32-all-rne: the first 2 slice(s) came back short",
          "the log with one case more printed is refused"]),
        ("the driver does not hold a slice to what it covered",
         [("card_stress.py", '            cover = job["cover"]\n', "            cover = None\n")],
         lambda env, src: scn_sweep_short(env, src, SWEEP_ALL_BASE),
         ["sweep short scaleb32-wide-rne: the first 3 slice(s) came back short"]),
        ("the host pool does not hold a slice to what it covered",
         [("card_stress.py", '        exp, cover = job["expected"], job["cover"]\n', '        exp, cover = job["expected"], None\n')],
         lambda env, src: scn_sweep_short(env, src, SWEEP_ALL_BASE),
         ["sweep short cvtto32-all-rne: the first 2 slice(s) came back short"]),
        ("a refused slice is counted covered, so a restart skips it",
         [("card_stress_lib.py", '        if not item or r.get("status") not in ("pass", "fail"):',
           '        if not item or r.get("status") not in ("pass", "fail", "parse_error"):')],
         lambda env, src: scn_sweep_short(env, src, SWEEP_ALL_BASE) + scn_sweep_gap(env, src, SWEEP_ALL_BASE),
         ["sweep short cvtto32-all-rne: the refused slices are not covered", "sweep gap: the resumed run served the refused slice FIRST"]),
        ("a slice that compared nothing because every pair was skipped is refused",
         [("card_stress_lib.py", "    elif expected_cases is None and cases == 0:", "    if expected_cases is None and cases == 0:")],
         plant_parsers, ["a slice that compared nothing because every pair was skipped (all NaN) is a pass"]),
        ("the stand-in prints the wrong count of checks for scaleb32-wide",
         [("card_stress_standin.py", '"scaleb32-all": 17, "scaleb32-wide": 568}', '"scaleb32-all": 17, "scaleb32-wide": 567}')],
         plant_parsers, ["the dry-run stand-in prints the real tool's line for this slice", "the stand-in's per-encoding table is the library's"]),
        ("the library's per-encoding count for scaleb32-wide is one too many",
         [("card_stress_lib.py", '"scaleb32-all": 17, "scaleb32-wide": 556 + 12}', '"scaleb32-all": 17, "scaleb32-wide": 556 + 13}')],
         plant_parsers, ["PER_ENCODING's scaleb counts are the C source's lists"]),
        ("remainder is marked as reaching the tile",
         [("card_stress_lib.py", '"rem32": HOST, "rem64": HOST,', '"rem32": TILE, "rem64": HOST,')],
         lambda env, src: group_commands(src), ["reach: of the 54 random items 25 reach the tile"]),
        ("a driver that does not record an item's reach",
         [("card_stress.py", '                                "reach": it.reach, "lo": lo, "hi": hi, "tile": None}',
           '                                "lo": lo, "hi": hi, "tile": None}')],
         lambda env, src: scn_sweep_all(env, src), ["sweep all conv32to64-all: every record says its reach (host)"]),
        ("the status file does not state which items reach the tile",
         [("card_stress.py", '            lines.append("reach      " + "; ".join(', '            lines.append("xreach     " + "; ".join(')],
         lambda env, src: scn_sweep_all(env, src), ["sweep all: status.txt says what the tile has seen"]),
        ("the report prints every item as reaching the tile",
         [("card_stress_report.py", '                      _reach_text(e["reach"]), _format_text(e.get("format"))]\n                     for e in W["exhaustive"]])',
           '                      "tile", _format_text(e.get("format"))]\n                     for e in W["exhaustive"]])')],
         plant_report, ["sweep.exh[logb32].reach", "sweep.exh[conv32to64-all].reach", "sweep.exh[cvtfrom32-all-rne].reach"]),
        ("the report totals the coverage by reach wrongly (every item counted as a tile item)",
         [("card_stress_report.py", '        mine = [e for e in exh if e["reach"] == key]\n',
           '        mine = [e for e in exh if (e["reach"] == key or key == TILE)]\n')],
         plant_report, ["sweep.total.reach"]),
        ("the report prints every exhaustive item as a host item, whatever the records say",
         [("card_stress_report.py", '                      _reach_text(e["reach"]), _format_text(e.get("format"))]\n                     for e in W["exhaustive"]])',
           '                      "host", _format_text(e.get("format"))]\n                     for e in W["exhaustive"]])')],
         lambda env, src: scn_report(env, src), ["report: and its reach column (the one before the last, the format's) is what the driver wrote into every one of its records"]),
        # parcel DR1 (2026-10-20): the telemetry sampler's order, the revision-8 table, --quick with --sweep-items
        ("the telemetry sampler is not serialised",
         [("card_stress.py", "        with self.tel_lock:\n            self.take_sample(when, img)\n", "        self.take_sample(when, img)\n")],
         lambda env, src: telemetry_order_checks(src) + scn_telemetry_hang(env, src),
         ["telemetry: two samples that overlap are recorded in the order their readings were taken",
          "telemetry hang: no two samples ran at once"]),
        ("the run's stop does not reach a timer sample in flight",
         [("card_stress.py", '                    if when == "timer" and self.tel_stop.is_set():\n'
           '                        return          # the run is ending and its own "end" sample is next: not behind this one\n', "")],
         lambda env, src: telemetry_order_checks(src),
         ["telemetry: a timer sample the run's stop reaches while it is in flight is dropped"]),
        ("the driver appends telemetry records in swapped pairs",
         [("card_stress.py", "        self.last_tel = self.rec(rec)      # the record as written: it carries the ts append_record stamped (the status line reads it)\n",
           "        held = getattr(self, '_held', None)\n        if held is None:\n            self._held = rec\n"
           "        else:\n            self.rec(rec)\n            self.rec(held)\n            self._held = None\n"
           "        self.last_tel = rec\n")],
         scn_telemetry, ["telemetry: the stand-in's temperature rises with time and the samples show it, in order"]),
        ("the revision-8 table drops a routine entry",
         [("card_stress.py", '"phasefollower-rk4-tangent-fp64", "phasefollower-rk4-tangent-fp256")', '"phasefollower-rk4-tangent-fp64")')],
         lambda env, src: group_commands(src), ["REV8_ENTRIES is acceptance.py's table"]),
        ("a routine entry counts as an image that is not cached",
         [("card_stress.py", "            missing = [e for e in chosen if e not in REV8_ROUTINE_ENTRIES\n                       and not all(",
           "            missing = [e for e in chosen\n                       if not all(")],
         lambda env, src: group_commands(src), ["acceptance-rev8: the routine entries are never 'uncached'",
                                                "acceptance-rev8: with every workload cached the quad runs fifteen"]),
        ("the revision-8 leg does not name --lib for the routine entries",
         [("card_stress.py", '                argv += ["--lib", os.path.join(R, "host", "libcft.so")]\n', "                pass\n")],
         lambda env, src: group_commands(src), ["acceptance-rev8 on the quad: the routine entries make the leg name --lib"]),
        ("--quick ignores --sweep-items again",
         [("card_stress.py", "        if self.sweep_only:\n            names = [n for n in dict.fromkeys(self.sweep_only)",
           "        if False:\n            names = [n for n in dict.fromkeys(self.sweep_only)")],
         lambda env, src: group_commands(src) + scn_quick_sweep(env, src),
         ["quick with --sweep-items: the quad's wave is four jobs", "quick sweep: with --sweep-items naming 22 items"]),
        ("an item outside --sweep-items is called covered in the empty wave's sentence",
         [("card_stress.py", '                return "outside --sweep-items", n\n', '                return "covered", n\n')],
         lambda env, src: group_commands(src), ["empty wave, the case of 2026-10-19"]),
        ("an empty wave still says the campaign is finished",
         [("card_stress.py", "                why, cause = self.why_no_wave(forced)\n",
           '                why, cause = "nothing left to run in this campaign", "finished"\n')],
         lambda env, src: scn_quick_sweep(env, src),
         ["quick sweep: the empty wave that follows says it is blocked"]),
        # verifier-VDR1's two (2026-10-20): "finished" decided over the campaign, and the smoke's next item
        ("the finished sentence is decided over the wave's list again",
         [("card_stress.py", "        campaign = named or [it.name for it in self.items]\n",
           "        campaign = list(forced) if forced else (named or [it.name for it in self.items])\n")],
         lambda env, src: group_commands(src), ["empty wave, a single image whose sqrt32-rne is covered"]),
        ("an empty quick wave ends the image's sweep again",
         [("card_stress.py", "                if self.quick and not self.sweep_only and waves + 1 < self.quick_waves(img):\n",
           "                if False:\n")],
         lambda env, src: group_commands(src), ["quick: a single image whose first item cannot run goes on to its second"]),
        # the lead's question about ab92598: the narrowed pid test must still see a stand-in that really is left hung
        ("a hung examine call is not killed at its timeout",
         [("card_stress.py", "def expand(path: str) -> str:\n    return os.path.expandvars(os.path.expanduser(path))\n",
           "def expand(path: str) -> str:\n    return os.path.expandvars(os.path.expanduser(path))\n\n\n"
           "def _run_no_kill(argv, timeout):\n"
           "    p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)\n"
           "    out, err = p.communicate(timeout=timeout)     # a timeout raises and the child is left running: the defect\n"
           "    return subprocess.CompletedProcess(argv, p.returncode, out, err)\n"),
          ("card_stress.py", 'p = subprocess.run(argv + ["--format", "JSON", "--output", path], capture_output=True,\n'
           '                                   text=True, timeout=a.telemetry_timeout)',
           'p = _run_no_kill(argv + ["--format", "JSON", "--output", path], a.telemetry_timeout)'),
          ("card_stress.py", "p = subprocess.run(argv, capture_output=True, text=True, timeout=a.telemetry_timeout)",
           "p = _run_no_kill(argv, a.telemetry_timeout)")],
         lambda env, src: scn_telemetry_hang(env, src),
         ["telemetry hang: every examine call hung and was killed at --telemetry-timeout"]),
        # parcel DR2 (2026-10-20): the host pool, the seeds, coverage by tree
        ("a host job inherits CFT_SOAK_ARTIFACT and CFT_XRT_TILES from the driver's environment",
         [("card_stress.py", "        for k in drop:\n            env.pop(k, None)\n", "        for k in ():\n            env.pop(k, None)\n")],
         scn_normal, ["normal: no host job named the card although the driver's own environment did"]),
        ("the card's sweep picks host items too (and the pool tile items)",
         [("card_stress.py", "            if reach is not None and it.reach != reach:\n                continue\n",
           "            if False:\n                continue\n")],
         lambda env, src: pool_unit_checks(src), ["pool: over a whole rotation the card's waves plan the 65 TILE items", "pool: and the pool's slices are the 60 HOST items"]),
        ("the host pool does not look for a stop before it starts a slice",
         [("card_stress.py", "                stop = self.should_stop()\n                if stop is not None:",
           "                stop = None\n                if stop is not None:")],
         lambda env, src: pool_unit_checks(src) + scn_pool_stop(env, src),
         ["pool stop: no host slice STARTED after STOP", "pool: a worker started below the disk floor plans nothing"]),
        ("the host pool's workers do not test the tree before they start a slice",
         [("card_stress.py", "                stop = self.should_stop()\n                if stop is not None:",
           "                stop = self.should_stop(git=False)\n                if stop is not None:")],
         lambda env, src: pool_tree_unit_checks(src) + scn_pool_tree(env, src),
         ["pool tree: after HEAD moved no host slice STARTED", "pool tree: a worker started after HEAD moved plans nothing"]),
        ("the tree test stays off in a dry run even when asked for",
         [("card_stress.py", "        self.tree_check = (not a.dry_run) or bool(getattr(a, \"check_tree_in_dry_run\", False))",
           "        self.tree_check = not a.dry_run")],
         lambda env, src: pool_tree_unit_checks(src),
         ["pool tree: before HEAD moves no driver is told to stop", "pool tree: the main loop's test says tree_moved"]),
        ("a host job the run's end terminated is recorded as a slice of its item",
         [("card_stress.py", "        if slot[\"abandon\"] or (self.hard and res.killed):\n", "        if False:\n")],
         scn_pool_stop, ["pool stop: the hung host job was terminated", "pool deadline: the run ended at the deadline"]),
        ("a CPU job's log that names a DEVICE passes",
         [("card_stress_lib.py", "        if dev:\n            raise VerdictError(f\"{CPU_OPENED_CARD}", "        if False:\n            raise VerdictError(f\"{CPU_OPENED_CARD}")],
         lambda env, src: cpu_parse_checks(src), ["cpu parser c5-nextup32.txt"]),
        ("a host job's log is read for the card's failures: 'no such device' is no_device",
         [("card_stress.py", "            infra = L.classify_infra(text) if cmd.card else None\n", "            infra = L.classify_infra(text)\n")],
         scn_pool_failure, ["pool failure: a host job that prints 'no such device' is a parse_error of ITS item"]),
        ("a host job's failure is counted in the card's streak",
         [("card_stress.py", "        with self.pool_lock:\n            self.pool_served += 1\n",
           "        with self.pool_lock:\n            self.pool_served += 1\n            if rec[\"status\"] != \"pass\":\n                self.streak += 1\n")],
         scn_pool_failure, ["pool failure: nor did it start the card's recovery ladder"]),
        ("a resumed run does not read the cpu image's slices",
         [("card_stress_lib.py", "        if r.get(\"type\") != \"leg\" or r.get(\"kind\") != \"sweep\":\n            continue\n        sw = r.get(\"sweep\") or {}\n        item = sw.get(\"item\")\n",
           "        if r.get(\"type\") != \"leg\" or r.get(\"kind\") != \"sweep\" or r.get(\"image\") == \"cpu\":\n            continue\n        sw = r.get(\"sweep\") or {}\n        item = sw.get(\"item\")\n")],
         scn_pool_resume, ["pool resume: the resumed run's first host slice starts exactly where run A's coverage ended"]),
        ("a failure in the card's cycle terminates the host pool's jobs too",
         INJECT + [("card_stress.py", "                    self.terminate_children(card_only=True)\n", "                    self.terminate_children()\n")],
         scn_pool_survives, ["pool survives: the host job in flight when the card's cycle failed ran to its end"]),
        ("a host job is not niced",
         [("card_stress.py", "            if self.a.nice and shutil.which(\"nice\"):\n",
           "            if self.a.nice and shutil.which(\"nice\") and not threading.current_thread().name.startswith(\"host-pool\"):\n")],
         scn_pool_nice, ["pool nice (POSIX): a host job runs at `nice -n 10`"]),
        ("the metrics file is written by several threads without a lock",
         [("card_stress_lib.py", "    with _APPEND_LOCK:\n        now = time.time()", "    if True:\n        now = time.time()")],
         lambda env, src: append_lock_checks(src), ["pool: no two threads are ever inside the metrics file's write at once"]),
        ("the seeds are the old schedule again (base_seed + 7919 n)",
         [("card_stress_lib.py", "        return (self.seed_index << 40) | (n << 1) | 1\n", "        return self.base_seed + 7919 * n\n")],
         lambda env, src: seed_checks(src) + scn_seeds(env, src),
         ["seeds: over the 54 random items x 605 slice numbers", "seeds A: a fresh run draws both items"]),
        ("--earlier-runs is accepted and ignored",
         [("card_stress.py", "        if not self.a.earlier_runs:\n            return\n        try:\n", "        return\n        try:\n")],
         scn_seeds, ["seeds B: a new --out naming run A starts each item at A's highest n + 1"]),
        ("a slice may start the tool from a state another (item, n) already used",
         [("card_stress.py", "                if prior is not None and prior != (it.name, n):\n", "                if False:\n")],
         lambda env, src: pool_unit_checks(src), ["seeds: a slice whose tool state another (item, n) already started from is refused"]),
        ("the pool lets two workers take one item at once",
         [("card_stress.py", "            wave = self.plan_wave(self.cpu, remaining, 1, forced, L.HOST, set(self.pool_busy))\n",
           "            wave = self.plan_wave(self.cpu, remaining, 1, forced, L.HOST, set())\n")],
         lambda env, src: pool_unit_checks(src), ["pool: two workers never take one item at once"]),
        ("the seed guard refuses a slice served again after a failure",
         [("card_stress.py", "                if prior is not None and prior != (it.name, n):\n", "                if prior is not None:\n")],
         lambda env, src: pool_unit_checks(src), ["seeds: the same item and n again (a slice served again after a failure) is not refused"]),
        ("an item's seed index is its place in the catalog, not in the table",
         [("card_stress_lib.py", "            it.seed_index = RANDOM_SEED_INDEX[it.name]\n",
           "            it.seed_index = [x.kind for x in items[:items.index(it)]].count(\"random\")\n")],
         lambda env, src: seed_checks(src), ["seeds: an item's seeds do not depend on which other items exist"]),
        ("the driver does not record the tree it runs from",
         [("card_stress.py", "        self.tree.update(self.tree_facts())\n", "")],
         tree_record_checks, ["trees: run_start records the tree the driver runs from"]),
        ("the shared key counts every tile item under one tree (the report's and the resume's: card_stress_lib.tree_key)",
         [("card_stress_lib.py", "        return h + (\"+modified\" if tr.get(\"rtl_dirty\") is True else \"\"), None\n",
           "        return \"one\", None\n")],
         scn_trees, ["trees: a tile item's coverage is counted per RTL tree"]),
        ("the shared key counts a host item's coverage under the host/ tree alone, not the compiler",
         [("card_stress_lib.py", "        return (h + (\"+modified\" if tr.get(\"host_src_dirty\") is True else \"\") + \"|\" + (cc or \"compiler not recorded\"),\n",
           "        return (h + (\"+modified\" if tr.get(\"host_src_dirty\") is True else \"\"),\n")],
         scn_trees, ["trees: a host item's coverage is counted by what it is about"]),
        ("the report adds the images' coverage of a tree instead of taking its union",
         [("card_stress_report.py", "                cov = covered([iv for v in per.values() for iv in v[\"iv\"]])\n",
           "                cov = sum(covered(v[\"iv\"]) for v in per.values())\n")],
         scn_trees, ["trees: and the images are reported separately beneath the tree"]),
        # parcel DR3 (2026-10-21): the index-based items, the pass size, the signed records, four verifiers' notes
        ("an index-based hard-case item says nothing of what its slice covered",
         [("card_stress_lib.py", 'per_encoding=k, space=space, level="hard", whole=HARD_WHOLE[op]))',
           'per_encoding=None, space=space, level="hard", whole=HARD_WHOLE[op]))')],
         lambda env, src: index_item_checks(src), ["index items: each has the documents' space, k, reach, tool"]),
        ("cvtto64-class is held to k x E cases though it skips pairs",
         [("card_stress_lib.py", 'exact=op != "cvtto64-class", per_encoding=k', 'exact=True, per_encoding=k')],
         lambda env, src: index_item_checks(src), ["index cl-cvtto64-class.txt: made by cvtto64-class-rup's command line"]),
        ("the stand-in's skipped slots for div32-hard are one off the whole space's",
         [("card_stress_standin.py", '"div32-hard": (21235788, 4, 20596560)', '"div32-hard": (21235788, 4, 20596561)')],
         lambda env, src: index_item_checks(src), ["index items: the stand-in's tables"]),
        ("a hard-case item is marked as a host item",
         [("card_stress_lib.py", '"div32-hard": TILE, "div64-hard": TILE, "sqrt64-hard": TILE,', '"div32-hard": HOST, "div64-hard": TILE, "sqrt64-hard": TILE,')],
         lambda env, src: group_commands(src), ["reach: every item is marked as its operation's family is"]),
        ("the driver's gap is over 2^32 encodings, not the item's own space",
         [("card_stress.py", "gap = L.first_gap(have, it.space)", "gap = L.first_gap(have)")],
         lambda env, src: index_plan_checks(src),
         ["index plan: the last slice is short and ends exactly at the space's end", "index plan: rint64-class-rne's first slice is the WHOLE space"]),
        ("the status file counts every exhaustive item over 2^32",
         [("card_stress.py", "ex_total += it.space", "ex_total += L.EXH")],
         lambda env, src: scn_index_items(env, src), ["index items: status.txt counts the seven items' indices"]),
        ("the report counts every exhaustive item over 2^32",
         [("card_stress_report.py", "space = ITEM_SPACE.get(it, EXH)", "space = EXH")],
         lambda env, src: scn_index_items(env, src), ["index items: the report counts each item over its own space"]),
        ("the whole-space check never runs",
         [("card_stress.py", "                    ev += self.whole_space_events(it)\n", "")],
         lambda env, src: scn_index_items(env, src),
         ["index items: the whole-space check ran once for each of the seven items", "index short: sqrt64-hard-rmm, whose every slice is one skipped slot off"]),
        ("the driver does not hold an index item's slice to what it covered (the card's path)",
         [("card_stress.py", '            cover = job["cover"]\n', "            cover = None\n")],
         lambda env, src: scn_index_refusals(env, src), ["index short div32-hard-rne: the first 3 slice(s) came back short"]),
        ("the host pool does not hold an index item's slice to what it covered",
         [("card_stress.py", '        exp, cover = job["expected"], job["cover"]\n', '        exp, cover = job["expected"], None\n')],
         lambda env, src: scn_index_refusals(env, src), ["index short cvtto64-class-rne: the first 1 slice(s) came back short"]),
        # the pass size
        ("a pass-size line that disagrees with the request is accepted",
         [("card_stress_lib.py", "        if int(cl.group(1)) != chunk or int(cl.group(2)) != chunk:", "        if False:")],
         lambda env, src: chunk_unit_checks(src) + scn_chunk(env, src),
         ["asked at 8192, at 4096 or as the default tool it is refused", "chunk run: the two slices whose tool left out its line"]),
        ("a default job's log that carries a pass-size line is accepted",
         [("card_stress_lib.py", "    if chunk is None:\n        if cl:\n", "    if chunk is None:\n        if False:\n")],
         lambda env, src: chunk_unit_checks(src) + scn_chunk(env, src),
         ["asked at 8192, at 4096 or as the default tool it is refused", "no chunk: a default job whose tool says it ran at a pass size is refused"]),
        ("the pool's slices are not held to the pass size",
         [("card_stress.py", "cpu=True, chunk=self.chunk)), card=False)", "cpu=True)), card=False)")],
         lambda env, src: scn_chunk(env, src), ["chunk run: every slice that passed carries the batch and chunk its tool said"]),
        ("the card's slices are not held to the pass size",
         [("card_stress.py", "t, rc, it.op, it.verdict_mode, img.path, exp, cover, chunk=self.chunk)))", "t, rc, it.op, it.verdict_mode, img.path, exp, cover)))")],
         lambda env, src: scn_chunk(env, src), ["chunk run: every slice that passed carries the batch and chunk its tool said"]),
        ("the sweep runs the default tools whatever --sweep-chunk says",
         [("card_stress.py", 'f"{name}-c{self.chunk}" if self.chunk else name', "name")],
         lambda env, src: scn_chunk(env, src),
         ["chunk run: every slice that passed carries the batch and chunk its tool said", "chunk run: the tools the sweep ran are the -c16384 ones"]),
        ("random scaleB is not held to the cases its BATCH gives",
         [("card_stress.py", 'job["expected"] = it.random_cases(units, self.batch)\n', 'job["expected"] = None\n')],
         lambda env, src: scn_chunk(env, src), ["chunk run: a random scaleB slice is held to the cases its BATCH gives"]),
        # -- parcel P5 (2026-10-22): the plants of KL-39, KL-32, KL-23, KL-42 and KL-44 (CARD_STRESS_PLANT='P5:' runs just these)
        ("P5: the status file's telemetry line has no time (the kept record is the unstamped one)",
         [("card_stress_lib.py", "            os.close(fd)\n    return rec\n",
           "            os.close(fd)\n    return {k: v for k, v in rec.items() if k not in (\"ts\", \"epoch\")}\n")],
         lambda env, src: telemetry_status_checks(src), ["telemetry status: the line begins with the sample's own time"]),
        ("P5: the status file's telemetry line names six values again",
         [("card_stress_lib.py", "TELEMETRY_SHOWN = 12 ", "TELEMETRY_SHOWN = 6 ")],
         lambda env, src: telemetry_status_checks(src), ["telemetry status: it names more than six values"]),
        ("P5: the report leaves the HBM temperature's zeros in its range",
         [("card_stress_report.py", "                        zc[0] += 1\n                        continue\n", "                        zc[0] += 1\n")],
         lambda env, src: hbm_report_checks(src), ["hbm report: and left out of the label's range"]),
        ("P5: the report counts no zero as no reading",
         [("card_stress_lib.py", "    return (is_hbm_temperature(label) and isinstance(value, (int, float)) and not isinstance(value, bool) and value == 0)",
           "    return False")],
         lambda env, src: hbm_report_checks(src), ["hbm report: the zeros are counted by name"]),
        ("P5: a default run holds no random slice to its count",
         [("card_stress.py", 'job["expected"] = it.random_cases(units, self.batch)\n', 'job["expected"] = it.random_cases(units, self.batch) if self.chunk else None\n')],
         scn_random_short, ["random short div32-rne: the first slice came back one case short"]),
        ("P5: cvtfrom is held to three cases a count, not four",
         [("card_stress_lib.py", '"cvtfrom32": (4, 0), "cvtfrom64": (4, 0),', '"cvtfrom32": (3, 0), "cvtfrom64": (3, 0),')],
         lambda env, src: random_count_checks(src), ["random counts: for every random op but four"]),
        ("P5: the stand-in prints the count for every random op, as it did",
         [("card_stress_standin.py", "    per = RANDOM_PER.get(op)\n    return count if per is None else count * per[0] + per[1]\n", "    return count\n")],
         lambda env, src: random_count_checks(src), ["random counts: the stand-in's own table gives the library's figure"]),
        ("P5: a manifest whose commit has another rtl tree is accepted",
         [("card_stress_lib.py", "    if rtl != checkout_rtl:\n", "    if False:\n")],
         lambda env, src: manifest_judge_checks(src) + manifest_driver_checks(env, src) + scn_manifests(env, src),
         ["manifest: the judgement, case by case", "manifest driver: a real run judges", "manifests B: the quad's manifest names a commit"]),
        ("P5: a manifest that is another image's is accepted",
         [("card_stress_lib.py", "    if sha != image_sha:\n", "    if False:\n")],
         lambda env, src: manifest_judge_checks(src) + manifest_driver_checks(env, src),
         ["manifest: the judgement, case by case", "manifest driver: a real run judges"]),
        ("P5: a missing manifest stops the run (refused where it is flagged)",
         [("card_stress_lib.py", 'MANIFEST_REFUSED = ("sha256_mismatch", "rtl_modified", "rtl_differs")',
           'MANIFEST_REFUSED = ("sha256_mismatch", "rtl_modified", "rtl_differs", "missing")')],
         lambda env, src: manifest_driver_checks(env, src), ["manifest driver: a real run judges", "manifest driver: a DRY run with no manifest"]),
        ("P5: the manifest check is left out of the build step",
         [("card_stress.py", "            self.check_manifest(im, step)\n", "            pass\n")],
         lambda env, src: scn_manifests(env, src), ["manifests B: the quad's manifest names a commit", "manifests A: ... a build step"]),
        ("P5: the planner forgets the last interval of each item (a real-file resume plans the wrong gaps; needs CARD_STRESS_RESUME_RUN)",
         [("card_stress.py", "                have = self.intervals.get(it.name, []) + self.quarantine.get(it.name, []) + reserved.get(it.name, [])\n",
           "                have = self.intervals.get(it.name, [])[:-1] + self.quarantine.get(it.name, []) + reserved.get(it.name, [])\n")],
         lambda env, src: resume_real_checks(env, src),
         ["resume real: the planner over the WHOLE file's coverage", "resume real: a resume at 0b7c959 plans each of the 22"]),
        ("P5: the build step does not look at vectors/out",
         [("card_stress.py", "            problem = L.vectors_problem(self.root)\n", "            problem = None\n")],
         lambda env, src: vectors_checks(env, src), ["vectors: the build step looks at vectors/out only when"]),
        ("P5: a file of vectors/out that differs from SHA256SUMS passes",
         [("card_stress_lib.py", '        if got != want:\n            bad.append(f"{rel} (differs)")\n', '        if False:\n            bad.append(f"{rel} (differs)")\n')],
         lambda env, src: vectors_checks(env, src), ["vectors: a file that differs from SHA256SUMS is refused by name"]),
        ("the build step does not build the chunked tools",
         [("card_stress.py", "        if self.chunk:\n            # --sweep-chunk N: the sweep's slices run the tools built at pass size N",
           "        if False:\n            # --sweep-chunk N: the sweep's slices run the tools built at pass size N")],
         lambda env, src: scn_records_real(env, src), ["records real (B): the build step ran the default make and then"]),
        ("the chunked build leaves out the default build's XRT flags",
         [("card_stress.py", '            cargv = ["make", "-C", host, f"-j{a.build_jobs}"] + xrt_flags\n', '            cargv = ["make", "-C", host, f"-j{a.build_jobs}"]\n')],
         lambda env, src: scn_records_real(env, src), ["records real (B): the build step ran the default make and then"]),
        ("a cvtfrom slice's stream is keyed by its tool state alone, whatever the batch",
         [("card_stress_lib.py", "    return (seed | 1, batch) if op in LAYOUT_OPS else seed | 1", "    return seed | 1")],
         lambda env, src: chunk_unit_checks(src), ["a cvtfrom slice from a state a slice at the SAME batch used is refused"]),
        ("every random item's stream is keyed by its batch",
         [("card_stress_lib.py", "    return (seed | 1, batch) if op in LAYOUT_OPS else seed | 1", "    return (seed | 1, batch)")],
         lambda env, src: chunk_unit_checks(src), ["chunk streams: every other item is keyed by its state alone"]),
        ("--earlier-runs floors a cvtfrom item by slices of every batch",
         [("card_stress_lib.py", "        if batch is not None:\n            # a layout-dependent item's highest n", "        if False:\n            # a layout-dependent item's highest n")],
         lambda env, src: chunk_unit_checks(src), ["chunk streams: --earlier-runs:"]),
        ("the report keys a random item's coverage by item alone, chunked or not",
         [("card_stress_report.py", 'rk = item if bt == DEFAULT_BATCH else f"{item} @batch {bt}"', "rk = item")],
         lambda env, src: chunk_report_checks(env, src), ["chunk report: coverage by tree keeps a random item's chunked and default streams"]),
        ("the report says nothing of the pass size",
         [("card_stress_report.py", '    if W.get("batches"):', "    if False:")],
         lambda env, src: chunk_report_checks(env, src), ["chunk report: a run with chunked slices says the pass size"]),
        # the signed records
        ("--records is accepted with --dry-run",
         [("card_stress.py", '        if a.dry_run:\n            ap.error("--records: refused with --dry-run.', '        if False:\n            ap.error("--records: refused with --dry-run.')],
         lambda env, src: records_args_checks(env, src), ["records args: --records with --dry-run is refused by name"]),
        ("a key inside a git working tree is not refused at the command line",
         [("card_stress.py", "                    SR.load_seed(a.sign_key)\n                except SR.Refusal as e:", "                    pass\n                except SR.Refusal as e:")],
         lambda env, src: records_args_checks(env, src),
         ["records args: a key path inside this repository is refused by name (key-in-tree)", "records args: a real key file inside ANOTHER git working tree"]),
        ("the key's secret is read into a setting",
         [("card_stress.py", "                    SR.load_seed(a.sign_key)\n                except SR.Refusal as e:",
           "                    a.sign_seed = SR.load_seed(a.sign_key).hex()\n                except SR.Refusal as e:")],
         lambda env, src: records_args_checks(env, src) + scn_records_real(env, src),
         ["records args: a good key and --records", "records real (A): signed by the throwaway key"]),
        ("the exporter accepts a dry run's legs",
         [("sweep_record.py", '            if isinstance(rec.get("settings"), dict) and rec["settings"].get("dry_run"):', "            if False:")],
         lambda env, src: records_sink_checks(env, src),
         ["records sink: the dry run's records fed as they stand are REFUSED by the exporter", "records sink: and the exporter itself still refuses that run_start"]),
        ("a refusal escapes the record sink",
         [("card_stress.py", '            except self.SR.Refusal as e:\n                if typ == "run_start":', '            except KeyError as e:\n                if typ == "run_start":')],
         lambda env, src: records_sink_checks(env, src),
         ["records sink: the dry run's records fed as they stand are REFUSED by the exporter",
          "records sink: a leg whose counts the exporter refuses is a record_refused event"]),
        ("a resumed sink does not know the campaigns already in its file",
         [("card_stress.py", '                self.ex.seen.add(r["id"])', "                pass")],
         lambda env, src: records_sink_checks(env, src), ["records sink: a resumed run's sink adopts the file"]),
        ("a resumed sink appends another key's records to the file",
         [("card_stress.py", '                if r["run"]["device"] != self.ex.device:', "                if False:")],
         lambda env, src: records_sink_checks(env, src), ["records sink: a resume with ANOTHER key is refused by name"]),
        ("Driver.rec does not feed the record sink",
         [("card_stress.py", "        if self.sink is not None:\n            self.sink.feed(rec)", "        if False:\n            self.sink.feed(rec)")],
         lambda env, src: records_sink_checks(env, src), ["records sink: through Driver.rec the same stream"]),
        ("a campaign says 2^32 for an item whose space is smaller (the space forced back)",
         [("sweep_record.py", 'c["space"], c["exact"] = getattr(it, "space", L.EXH), bool(it.exact)', 'c["space"], c["exact"] = L.EXH, bool(it.exact)')],
         lambda env, src: campaign_space_checks(src),
         ["campaign space: counts_problem refuses an interval one past a new item's real space",
          "campaign space: each of the 35 new items' campaign says its own space"]),
        # what the brief says must not change without the flags, what the older campaigns' ids must stay, the attributes of an item, and
        # the case total `verify` prints on the driver's own file
        ("settings.json gains the coverage wave's flags when they are unset",
         [("card_stress.py", "if not (k in unset and v in (None, False))", "if not (k in () and v in (None, False))")],
         lambda env, src: records_args_checks(env, src), ["records args: without --records no records file is written"]),
        ("run_start names a pass size when --sweep-chunk is not given",
         [("card_stress.py", '            if self.chunk:\n                settings["sweep_chunk"] = self.chunk',
           '            if True:\n                settings["sweep_chunk"] = self.chunk')],
         lambda env, src: scn_chunk(env, src), ["no chunk: without the flag no sweep record has a batch or chunk"]),
        ("a campaign record of an older item gains a field",
         [("sweep_record.py", 'c["space"], c["exact"] = getattr(it, "space", L.EXH), bool(it.exact)',
           'c["space"], c["exact"] = getattr(it, "space", L.EXH), bool(it.exact)\n        c["level"] = getattr(it, "level", None)')],
         lambda env, src: campaign_space_checks(src),
         ["campaign space: the campaign records of the scripts' 90 items hash to what they did at 827c3cf"]),
        ("sqrt64-hard has four attributes, not five",
         [("card_stress_lib.py", '("sqrt64-hard", MODES5)):', '("sqrt64-hard", MODES4)):')],
         lambda env, src: index_item_checks(src), ["index items: the 35 follow the scripts' 90"]),
        ("the record sink writes only the first line of a leg's lines",
         [("card_stress.py", 'os.write(fd, b"".join(lines))', 'os.write(fd, b"".join(lines[:1]))')],
         lambda env, src: scn_records_real(env, src),
         ["records real (A): sweep_record.py verify of the file against its keyring says clean"]),
        # version 2 of the record: the host pool's slices, signed (parcel SR2). The sink's plants run through the records group's scenarios,
        # the format's through hw/test_sweep_record.py run from the plant's copy of the code (plant_sweep_record); each is red at the check written
        # for it, which `CARD_STRESS_PLANT_ALL=1` shows with every other failing check beside it
        ("the sink leaves a host-pool slice out of the file",
         [("card_stress.py", "                        lines = self.ex.leg(rec)\n                        if lines:",
           '                        lines = self.ex.leg(rec) if rec.get("image") != L.CPU else []\n                        if lines:')],
         lambda env, src: records_sink_checks(env, src) + scn_records_real(env, src),
         ["records sink: through Driver.rec the same stream", "records sink: the host-pool slices are in the file as version-2 records",
          "records real (A): sweep_record.py verify of the file against its keyring says clean"]),
        ("the sink counts every record it wrote as a card one",
         [("card_stress.py", "        row = self.kinds[self.SR.subject_kind(r)]", '        row = self.kinds["card"]')],
         lambda env, src: records_sink_checks(env, src), ["records sink: the totals by subject kind"]),
        ("the sink's summary says nothing by subject kind",
         [("card_stress.py", "device {self.ex.device}); by subject: {by}; {self.ex.findings} finding(s)", "device {self.ex.device}); {self.ex.findings} finding(s)")],
         lambda env, src: records_sink_checks(env, src), ["records sink: the totals by subject kind"]),
        ("a host record's cases are left out of the sink's clean total",
         [("card_stress.py", '            row[2] += r["cases"]', '            row[2] += r["cases"] if self.SR.subject_kind(r) == "card" else 0')],
         lambda env, src: records_sink_checks(env, src), ["records sink: the totals by subject kind"]),
        ("a resumed sink starts its totals by subject kind at zero",
         [("card_stress.py", "                self.written += 1\n                self.count(r)\n", "                self.written += 1\n")],
         lambda env, src: records_sink_checks(env, src), ["records sink: and the resumed sink's totals by subject kind are the whole file's"]),
        ("the retired records_host_slices event is said again",
         [("card_stress.py", "                            self.count(json.loads(lines[-1]))\n",
           '                            self.count(json.loads(lines[-1]))\n                            if rec.get("image") == L.CPU:\n'
           '                                events.append(("records_host_slices", "a host-pool slice finished"))\n')],
         lambda env, src: records_sink_checks(env, src), ["records sink: the host-pool slices are in the file as version-2 records"]),
        ("a host-pool slice of a run with no host/ tree is written anyway, with no tree",
         [("sweep_record.py", "        if not isinstance(src, str) or not COMMIT.fullmatch(src):", "        if False:")],
         lambda env, src: plant_sweep_record(env, src, "host") + records_sink_checks(env, src),
         ["host export: a host slice whose run recorded no host/ tree", "records sink: the host-pool slices of a run that recorded no host/ tree"]),
        ("a host-pool leg goes down the card's path",
         [("sweep_record.py", "        if rec.get(\"image\") == L.CPU:\n            version, subject = HOST_VERSION,", "        if False:\n            version, subject = HOST_VERSION,")],
         lambda env, src: plant_sweep_record(env, src, "host") + records_sink_checks(env, src),
         ["host: the run exports 8 finished legs", "records sink: through Driver.rec the same stream"]),
        ("a card slice dressed as a host one is exported (an image hash or a tile is not looked at)",
         [("sweep_record.py", '        if rec.get("image_sha256") is not None or sw.get("tile") is not None:', "        if False:")],
         lambda env, src: plant_sweep_record(env, src, "host"),
         ["host export: a card slice dressed as a host one: the image cpu with an image hash", "host export: a card slice dressed as a host one: the image cpu with a tile"]),
        ("a host slice dressed as a card one is exported (the pool's mark is not looked at)",
         [("sweep_record.py", '        if sw.get("pool") is not None:', "        if False:")],
         lambda env, src: plant_sweep_record(env, src, "host"), ["host export: a host slice dressed as a card one"]),
        ("a host-pool slice of a tile item is exported (its reach is not looked at)",
         [("sweep_record.py", "        if it.reach != L.HOST:", "        if False:")],
         lambda env, src: plant_sweep_record(env, src, "host"), ["host export: a host-pool slice of a tile item"]),
        ("the verifier does not hold a host-pool record to its campaign's reach",
         [("sweep_record.py", '    if subject_kind(rec) == "host" and camp["reach"] != "host":', "    if False:")],
         lambda env, src: plant_sweep_record(env, src, "host"), ["verify: a host-pool slice naming a campaign whose reach is the tile"]),
        ("a version this verifier does not know (3) is accepted",
         [("sweep_record.py", "VERSIONS = (VERSION, HOST_VERSION)", "VERSIONS = (VERSION, HOST_VERSION, 3)"),
          ("sweep_record.py", "    HOST_VERSION: _forms(HOST_VERSION, HOST_SUBJECT),\n}", "    HOST_VERSION: _forms(HOST_VERSION, HOST_SUBJECT),\n    3: _forms(3, HOST_SUBJECT),\n}")],
         lambda env, src: plant_sweep_record(env, src, "host,forms"), ["line: version 3", "host: an unknown version is refused by that name"]),
        ("the exporter writes `dirty` False where the run recorded none",
         [("sweep_record.py", '        if isinstance(tree.get("host_src_dirty"), bool):\n            sub["dirty"] = tree["host_src_dirty"]',
           '        sub["dirty"] = bool(tree.get("host_src_dirty"))')],
         lambda env, src: plant_sweep_record(env, src, "host"), ["host: after the resume, whose run_start recorded another host/ tree"]),
        ("the exporter writes a compiler where the run recorded none",
         [("sweep_record.py", '            sub["cc"] = cc\n        return sub', '            sub["cc"] = cc\n        else:\n            sub["cc"] = "unknown"\n        return sub')],
         lambda env, src: plant_sweep_record(env, src, "host"), ["host: after the resume, whose run_start recorded another host/ tree"]),
        ("verify counts a host-pool record as a card one in its totals by subject kind",
         [("sweep_record.py", '        row = rep["kinds"][subject_kind(rec)]', '        row = rep["kinds"]["card"]')],
         lambda env, src: plant_sweep_record(env, src, "host") + records_sink_checks(env, src),
         ["host: the mixed file verifies signed against the keyring", "records sink: through Driver.rec the same stream",
          "records sink: the case total `sweep_record.py verify` PRINTS"]),
        ("the exporter reads a host record's src from the RTL tree, not host/'s",
         [("sweep_record.py", '        src = tree.get("host_src")', '        src = tree.get("rtl")')],
         lambda env, src: plant_sweep_record(env, src, "host"), ["host: the first host slice's subject is run_start.tree's host_src"]),
        ("the exporter leaves the tile out of a card slice's subject",
         [("sweep_record.py", '        if sw.get("tile") is not None:\n            sub["tile"] = sw["tile"]\n        return sub',
           "        return sub")],
         lambda env, src: plant_sweep_record(env, src, "export"),
         ["version 1 is byte for byte what it was at 77c5dbca", "readback: every record equals its raw leg, field by field, each against the run_start in force for it"]),
        ("a version-2 record is refused as an unknown version",
         [("sweep_record.py", "VERSIONS = (VERSION, HOST_VERSION)", "VERSIONS = (VERSION,)")],
         lambda env, src: plant_sweep_record(env, src, "host"), ["host: version 2 is known"]),
        ("the oracle's kind in a campaign changes, and with it every campaign id",
         [("sweep_record.py", 'ORACLE = "host-fpu+glibc"', 'ORACLE = "host-fpu+musl"')],
         lambda env, src: plant_sweep_record(env, src, "host") + campaign_space_checks(src),
         ["host: the campaign ids of all 125 catalog items", "host: a host-pool slice and a card image's slice of the same item name one campaign",
          "campaign space: the campaign ids of all 125 items"]),
        ("a compiler line of any length is held",
         [("sweep_record.py", "CC_MAX = 256 ", "CC_MAX = 10 ** 6 ")],
         lambda env, src: plant_sweep_record(env, src, "host"),
         ["host export: a compiler line of 257 characters", "shape (version 2): a cc of 257 characters"]),
        ("a control character in the compiler line is held",
         [("sweep_record.py", "all(ord(ch) >= 32 and ord(ch) != 127 for ch in v)", "True")],
         lambda env, src: plant_sweep_record(env, src, "host"),
         ["host export: a compiler line with a control character", "shape (version 2): a cc with a control character"]),
        ("the host subject's src is not held to a tree hash",
         [("sweep_record.py", 'HOST_SUBJECT = ({"src": _rx(COMMIT)}', 'HOST_SUBJECT = ({"src": _rx(re.compile(r".+"))}')],
         lambda env, src: plant_sweep_record(env, src, "host"),
         ["shape (version 2): src in capitals", "shape (version 2): src of 39 characters"]),
        ("the host subject's dirty is not held to a boolean",
         [("sweep_record.py", '{"dirty": _bool, "cc": _text(CC_MAX)})', '{"dirty": lambda v: True, "cc": _text(CC_MAX)})')],
         lambda env, src: plant_sweep_record(env, src, "host"),
         ["shape (version 2): dirty that is 0"]),
        ("the exporter stamps every slice with the file's first run_start",
         [("sweep_record.py", "        self.start, self.built = rec, False", "        self.start, self.built = (self.start or rec), False")],
         lambda env, src: plant_sweep_record(env, src, "export"),
         ["readback: every record equals its raw leg, field by field, each against the run_start in force for it"]),
        # the verifiers' notes
        ("--quick with --sweep-items tries a second wave after an empty one",
         [("card_stress.py", "                if self.quick and not self.sweep_only and waves + 1 < self.quick_waves(img):",
           "                if self.quick and waves + 1 < self.quick_waves(img):")],
         lambda env, src: quick_empty_wave_checks(env, src), ["quick sweep: with --sweep-items an empty wave ends the image's sweep at once"]),
        ("standin_alive lets a PowerShell timeout escape",
         [("test_card_stress.py", "    except (subprocess.TimeoutExpired, OSError):\n        return True\n    if q.returncode != 0:",
           "    except OSError:\n        return True\n    if q.returncode != 0:")],
         plant_standin, ["standin_alive: a PowerShell call that times out does not raise"]),
        ("standin_alive counts an empty command line as dead",
         [("test_card_stress.py", '    if not q.stdout.strip():\n        return pid_alive(pid)\n    return "card_stress_standin" in q.stdout',
           '    return "card_stress_standin" in q.stdout')],
         plant_standin, ["standin_alive: an EMPTY command line of a pid that is still there"]),
        ("a job asked at the default pass size 4096 is recorded as having no pass size",
         [("card_stress_lib.py", '        pass_size = {"batch": DEFAULT_BATCH, "chunk": DEFAULT_BATCH}', "        pass_size = {}")],
         lambda env, src: chunk_unit_checks(src), ["chunk: a tool built at 4096 prints no pass-size line"]),
        ("a --sweep-chunk that is no multiple of 4096 up to 65536 is accepted",
         [("card_stress.py", "    if a.sweep_chunk is not None and not (4096 <= a.sweep_chunk <= 65536 and a.sweep_chunk % 4096 == 0):", "    if False:")],
         lambda env, src: scn_chunk(env, src), ["chunk args: a pass size that is not a positive multiple of 4096 up to 65536 is refused by name"]),
        ("a torn last line of the records file is not cut back on resume",
         [("card_stress.py", '            with open(self.path, "r+b") as fh:\n                fh.truncate(cut)', '            with open(self.path, "r+b") as fh:\n                pass')],
         lambda env, src: records_sink_checks(env, src), ["records sink: a torn last line (a write cut short) is cut back to the last whole record"]),
        ("figure_extracts counts a host-pool slice as sweep activity beside the card",
         [("figure_extracts.py", 'sweeps_run = [r for r in ran if r["kind"] == "sweep" and r["image"] != "cpu"]',
           'sweeps_run = [r for r in ran if r["kind"] == "sweep"]')],
         lambda env, src: fx_cpu_filter_checks(env, src), ["fx filter: the stress figure's power by activity"]),
        # parcel DR4 (2026-10-21): --resume counts coverage per tree class
        ("a host slice of another host/ tree is counted",
         [("card_stress_lib.py", "        if unknown is None and key == want[0]:\n            counted.append(r)\n", "        if unknown is None and (key == want[0] or reach == HOST):\n            counted.append(r)\n")],
         lambda env, src: resume_unit_checks(src), ["resume: a host slice of another host/ tree is not counted"]),
        ("a tile slice of another rtl/ tree is counted",
         [("card_stress_lib.py", "        if unknown is None and key == want[0]:\n            counted.append(r)\n", "        if unknown is None and (key == want[0] or reach == TILE):\n            counted.append(r)\n")],
         lambda env, src: resume_unit_checks(src), ["resume: a tile slice of another rtl/ tree is not counted"]),
        ("a slice of an unknown class is counted by a run whose own class is as unknown",
         [("card_stress_lib.py", "        if unknown is None and key == want[0]:\n            counted.append(r)\n", "        if key == want[0]:\n            counted.append(r)\n")],
         lambda env, src: resume_unit_checks(src),
         ["resume: a class that lacks a part is never counted", "resume: a run that recorded nothing, resumed by a run that can read nothing"]),
        ("a resume counts none of the slices of an earlier run, whatever its trees",
         [("card_stress_lib.py", "        if unknown is None and key == want[0]:\n            counted.append(r)\n", "        if unknown is None and key == want[0] and False:\n            counted.append(r)\n")],
         lambda env, src: resume_unit_checks(src) + scn_resume(env, src),
         ["resume: a resume on the trees of the file counts every slice", "resume run (the same trees): both items go on from the file's coverage"]),
        ("tree_changed is blind to host/: a host/ tree or a compiler that changed says nothing",
         [("card_stress.py", "        if b_host and n_host and (b_host != n_host or (b_cc and n_cc and b_cc != n_cc)):\n",
           "        if False and b_host and n_host and (b_host != n_host or (b_cc and n_cc and b_cc != n_cc)):\n")],
         lambda env, src: resume_unit_checks(src),
         ["resume: host_tree_changed names a host/ tree that changed", "resume: host_tree_changed also says the compiler changed"]),
        ("tree_changed is blind to rtl/: an rtl/ tree that changed says nothing",
         [("card_stress.py", "        if b_rtl and n_rtl and b_rtl != n_rtl:\n", "        if False and b_rtl and n_rtl and b_rtl != n_rtl:\n")],
         lambda env, src: resume_unit_checks(src), ["resume: tree_changed names an rtl/ tree that changed"]),
        ("an unknown class is not said: slices_not_counted speaks only of another class",
         [("card_stress.py", "        if other or unknown:\n", "        if other:\n")],
         lambda env, src: resume_unit_checks(src), ["resume: an old run whose commit this checkout does not hold is of an unknown class"]),
        ("an old run's trees are not derived from its commit",
         [("card_stress_lib.py", "        got = rev(commit, rel) if (rev is not None and commit) else None\n", "        got = None\n")],
         lambda env, src: resume_unit_checks(src) + resume_real_checks(env, src), ["resume: a run before 2026-10-20 recorded no tree"]),
        ("a tree is derived for an old run whose checkout was dirty",
         [("card_stress_lib.py", "        elif tr.get(\"dirty\") is not False:\n", "        elif False:\n")],
         lambda env, src: resume_unit_checks(src), ["resume: an old run recorded dirty is not derived"]),
        ("a recorded tree that git does not give for its commit is trusted",
         [("card_stress_lib.py", "            if got is not None and got != have:\n", "            if False:\n")],
         lambda env, src: resume_unit_checks(src), ["resume: where a run recorded its trees and git is asked about its commit"]),
        ("the planner keys a host class by the host/ tree alone, not by the report's key",
         [("card_stress.py", "        self.class_now = L.run_classes(self.tree)\n",
           "        self.class_now = {k: (v[0].split(\"|\")[0], v[1]) for k, v in L.run_classes(self.tree).items()}\n")],
         lambda env, src: resume_report_checks(env, src), ["resume: the planner counts what the report puts in this run's class"]),
        ("the driver never counts by class: --resume goes on from the whole file's coverage",
         [("card_stress.py", "            self.count_by_class()             # the tree is known now: this run's coverage is its own class's (parcel DR4)\n", "")],
         lambda env, src: scn_resume(env, src),
         ["resume run (host/ tree changed): the host item starts again at 0", "resume run (rtl/ tree changed): the tile item starts again at 0"]),
        ("status.txt says nothing of the slices a resume left out of its figures",
         [("card_stress.py", "            if any(self.not_counted):\n                lines.append(", "            if False:\n                lines.append(")],
         lambda env, src: scn_resume(env, src), ["resume run (host/ tree changed): status.txt says what the run left out of its figures"]),
        ("the whole-space sums keep the cases of another class's slices",
         [("card_stress.py", "        self.served = dict(served)\n        self.sums = {}\n        for r in counted:\n",
           "        self.served = dict(served)\n        for r in counted:\n")],
         lambda env, src: resume_unit_checks(src), ["resume: the cases an item's whole-space check adds up are this class's alone"]),
        ("the rotation counts keep the slices of another class",
         [("card_stress.py", "        self.served = dict(served)\n        self.sums = {}\n", "        self.sums = {}\n")],
         lambda env, src: resume_unit_checks(src), ["resume: the rotation counts are this class's"]),
        ("a junk value in a run_start's tree stops the resume (the events' reader trusts the record's types)",
         [("card_stress.py", "            return (tr[key], tr.get(key + \"_dirty\") is True) if isinstance(tr.get(key), str) and tr[key] else None\n",
           "            return (tr[key], tr.get(key + \"_dirty\") is True) if tr.get(key) else None\n")],
         lambda env, src: resume_unit_checks(src), ["resume: junk in a run_start's tree"]),
        ("a junk commit in a run_start's tree stops the resume (the tally keeps the commit as it was recorded)",
         [("card_stress_lib.py", " if isinstance((tr or {}).get(\"commit\"), str) else None}", "}")],
         lambda env, src: resume_unit_checks(src), ["resume: junk in a run_start's tree"]),
        ("the host event says the slices left out are of other classes or of one whose compiler was not recorded",
         [("card_stress.py", "finished host slice(s) of other classes or of an unknown class, which slices_not_counted names, stay in the file and the report, ",
           "finished host slice(s) of other classes, or of one whose compiler was not recorded, stay in the file and the report, ")],
         lambda env, src: resume_unit_checks(src), ["resume: host_tree_changed counts the host slices left out"]),
        ("the slices_not_counted event names only the first six unknown classes",
         [("card_stress.py", "                              for u in t[\"unknown\"])\n", "                              for u in t[\"unknown\"][:6])\n")],
         lambda env, src: resume_unit_checks(src), ["resume: EVERY unknown class is named"]),
        ("the slices_not_counted event has no structured list of the unknown classes",
         [("card_stress.py", "unknown_class=unknown, unknown_by_run=t[\"unknown\"])", "unknown_class=unknown)")],
         lambda env, src: resume_unit_checks(src), ["resume: EVERY unknown class is named"]),
        ("the file's own slice count becomes the class's (the records_partial event would say one slice of two)",
         [("card_stress.py", "        self.served = dict(served)\n        self.sums = {}\n",
           "        self.served = dict(served)\n        self.file_slices = sum(served.values())\n        self.sums = {}\n")],
         lambda env, src: resume_unit_checks(src), ["resume: the rotation counts are this class's"]),
        ("the seeds are counted by class too",
         [("card_stress.py", "        self.served = dict(served)\n        self.sums = {}\n",
           "        self.served = dict(served)\n        self.seed_n = {k: v + 1 for k, v in _seeds.items()}\n        self.sums = {}\n")],
         lambda env, src: resume_unit_checks(src), ["resume: the seeds and the rates stay the whole file's"]),
        # -- parcel HXc (2026-10-26): the wide-format items, --mpfr-prefix, the build line with MPFR (CARD_STRESS_PLANT='HXc:' runs just these)
        ("HXc: the catalog has the wide items without being asked for them",
         [("card_stress_lib.py", "    if mpfr:\n        for group, modes in ", "    if True:\n        for group, modes in ")],
         lambda env, src: wide_catalog_checks(src), ["wide catalog: without mpfr the catalog is the 125 items it was"]),
        ("HXc: a wide hard space's whole-space figure is one skipped slot off",
         [("card_stress_lib.py", '"sqrt128-hard": (1_745_011, 2_711_437)', '"sqrt128-hard": (1_745_011, 2_711_438)')],
         lambda env, src: wide_catalog_checks(src), ["wide catalog: `hard-count` of sqrt128-hard's whole space"]),
        ("HXc: the windows run under all five attributes",
         [("card_stress_lib.py", 'WIDE_WINDOW_MODES = ("rne", "rup")', "WIDE_WINDOW_MODES = MODES5")],
         lambda env, src: wide_catalog_checks(src), ["wide catalog: the 102 wide items follow"]),
        ("HXc: a wide mode is marked as a host item",
         [("card_stress_lib.py", "OP_REACH.update({op: TILE for op in WIDE_OPS})", 'OP_REACH.update({op: HOST if op == "recip64-f32" else TILE for op in WIDE_OPS})')],
         lambda env, src: wide_catalog_checks(src), ["wide catalog: OP_REACH says tile"]),
        ("HXc: a slice item's claim says swept, and names no space or level",
         [("card_stress_lib.py", 'return f"every fp32 input, widened exactly to {fmt}, through the {fmt} {what}, bits and flags (L1 over the fp32 slice)"',
           'return f"the fp32 slice at {fmt}, swept"')],
         lambda env, src: wide_catalog_checks(src), ["wide catalog: each item's claim names its space and its level"]),
        ("HXc: the stand-in leaves out the ladder's line",
         [("card_stress_standin.py", "        if ladder:\n            out(ladder)                         # the ladder's line",
           "        if False:\n            out(ladder)                         # the ladder's line")],
         lambda env, src: wide_catalog_checks(src), ["wide wx-sqrt128-f32.txt: the dry-run stand-in prints the real tool's oracle line"]),
        ("HXc: the stand-in's skipped slots for div128-hard are one off the whole space's",
         [("card_stress_standin.py", '"div128-hard": (289931696, 4, 346256596)', '"div128-hard": (289931696, 4, 346256597)')],
         lambda env, src: wide_catalog_checks(src), ["wide: the stand-in's tables are the library's"]),
        ("HXc: the page calls a wide item unknown to the catalog",
         [("card_stress_progress.py", "_CAT = {it.name: it for it in sweep_items(mpfr=True)}", "_CAT = {it.name: it for it in sweep_items()}")],
         lambda env, src: wide_catalog_checks(src), ["wide: the nightly page's catalog knows every wide item"]),
        ("HXc: --mpfr-prefix is accepted whatever it holds",
         [("card_stress.py", "        why = mpfr_prefix_problem(a.mpfr_prefix, mpfr_pin(a.root))\n", "        why = None\n")],
         lambda env, src: wide_driver_checks(env, src), ["wide driver: --mpfr-prefix is refused at the command line"]),
        ("HXc: every warning line counts as known",
         [("card_stress.py", "            if used[i] < n and rx.search(ln):", "            if True:")],
         lambda env, src: wide_driver_checks(env, src), ["wide driver: the build's warnings are sorted"]),
        ("HXc: a wide item named without --mpfr-prefix is not refused (no skipped leg)",
         [("card_stress.py", "        if self.mpfr_prefix:\n            return\n        wide = {it.name: it", "        if True:\n            return\n        wide = {it.name: it")],
         lambda env, src: scn_wide_refused(env, src), ["wide refused: each wide item named is ONE skipped sweep leg"]),
        ("HXc: the make lines gain no MPFR words",
         [("card_stress.py", '        return ["MPFR=1", f"MPFR_PREFIX={self.mpfr_prefix}"] if self.mpfr_prefix else []', "        return []")],
         lambda env, src: wide_driver_checks(env, src), ["wide driver: with it the make lines gain MPFR=1"]),
        ("HXc: the soak-chunk make line leaves out the MPFR words (POSIX)",
         [("card_stress.py", "            cargv += self.mpfr_flags()      # the same MPFR words", "            cargv += []      # the same MPFR words")],
         lambda env, src: scn_wide_build(env, src), ["wide build C: under --sweep-chunk the soak-chunk make line carries the same MPFR words"]),
        ("HXc: the build step makes no MPFR check (POSIX)",
         [("card_stress.py", "        if self.mpfr_prefix:\n            self.check_mpfr(step, host)", "        if False:\n            self.check_mpfr(step, host)")],
         lambda env, src: scn_wide_build(env, src), ["wide build A: the build step checks the tool", "wide build D:"]),
        ("HXc: the oracle's MPFR is not held to the pin (POSIX)",
         [("card_stress.py", "            if seen != self.mpfr_pin:", "            if False:")],
         lambda env, src: scn_wide_build(env, src), ["wide build D: a tool whose oracle line names MPFR 4.1.0"]),
        ("HXc: a tool without the wide modes passes the hard-space check (POSIX)",
         [("card_stress.py", "            if rc != 0:\n                step(f\"mpfr {name}\", False, f\"`{name} hard-space",
           "            if False:\n                step(f\"mpfr {name}\", False, f\"`{name} hard-space")],
         lambda env, src: scn_wide_build(env, src), ["wide build E: a tool built without MPFR=1"]),
        ("HXc: the report states no claim for the wide items",
         [("card_stress_report.py", "        if wide:\n            L.append(\"  a wide item (parcel HXc", "        if False:\n            L.append(\"  a wide item (parcel HXc")],
         lambda env, src: scn_wide_items(env, src), ["wide items: the report counts each over its own space"]),
        ("HXc: the report counts a wide item over 2^32 (its catalog without the wide items)",
         [("card_stress_report.py", "_CATALOG = {it.name: it for it in sweep_items(mpfr=True)}", "_CATALOG = {it.name: it for it in sweep_items()}")],
         lambda env, src: scn_wide_items(env, src), ["wide items: the report counts each over its own space"]),
        # -- parcel HXb (2026-10-27): the wide clause-5 items and the driver's check of clause5-soak (CARD_STRESS_PLANT='HXb:' runs just these)
        ("HXb: a wide clause-5 space is one index off the tool's",
         [("card_stress_lib.py", '"rint128-class": (137_344, 2)', '"rint128-class": (137_345, 2)')],
         lambda env, src: wide_c5_catalog_checks(src), ["wide c5 catalog: `dump <mode> size` of each of the twelve modes"]),
        ("HXb: k at fp128 is fp64's four lanes",
         [("card_stress_lib.py", '"rint128-class": (137_344, 2)', '"rint128-class": (137_344, 4)')],
         lambda env, src: wide_c5_catalog_checks(src), ["wide c5 catalog: k is the tile's lanes at each format"]),
        ("HXb: the wide conversions are marked as tile items",
         [("card_stress_lib.py", "OP_REACH.update({op: HOST for op in WIDE_C5_HOST})", "OP_REACH.update({op: TILE for op in WIDE_C5_HOST})")],
         lambda env, src: wide_c5_catalog_checks(src), ["wide c5 catalog: OP_REACH says tile of rint and scaleB's six modes"]),
        ("HXb: a wide class item's claim says swept",
         [("card_stress_lib.py", '        return (f"every class of dropped bits, with a walking one over the kept and dropped bits, at every rounding',
           '        return (f"swept: every class of dropped bits, with a walking one over the kept and dropped bits, at every rounding')],
         lambda env, src: wide_c5_catalog_checks(src), ["wide c5 catalog: each item's claim names its space, its level and its oracle"]),
        ("HXb: the stand-in's scaleb256-class space is one off the library's",
         [("card_stress_standin.py", '"scaleb256-class": (1370952, 1, 0)', '"scaleb256-class": (1370953, 1, 0)')],
         lambda env, src: wide_c5_catalog_checks(src), ["wide c5: the stand-in's tables are the library's"]),
        ("HXb: the stand-in names no oracle for the clause-5 soak's wide modes",
         [("card_stress_standin.py", "            err(wide_c5_oracle(op))             # so do the clause-5 soak's",
           "            pass             # so do the clause-5 soak's")],
         lambda env, src: wide_c5_catalog_checks(src), ["wide c5 wc-rint128-class.txt: the dry-run stand-in prints the real tool's verdict"]),
        ("HXb: the driver's table no longer knows clause5_soak.c's pragma line",
         [("card_stress.py", '(re.compile(r"tools/clause5_soak\\.c:\\d+: warning: ignoring .#pragma STDC FENV_ACCESS. \\[-Wunknown-pragmas\\]"), 1,',
           '(re.compile(r"tools/clause5_soak\\.c:\\d+: warning: ignoring .#pragma STDC FENV_ACCESS. \\[-Wunknown-pragmas\\]"), 0,')],
         lambda env, src: wide_c5_catalog_checks(src), ["wide c5: the warning lines of the driver's make line under MPFR=1"]),
        ("HXb: the build step checks no clause5-soak (POSIX)",
         [("card_stress.py", '        for name, chunk in [("clause5-soak", None)] + ([(f"clause5-soak-c{self.chunk}", self.chunk)] if self.chunk else []):',
           "        for name, chunk in []:")],
         lambda env, src: scn_wide_build(env, src), ["wide build A (clause5)", "wide build C (clause5)"]),
        ("HXb: the clause-5 oracle's MPFR is not held to the pin (POSIX)",
         [("card_stress.py", "            if self.mpfr_pin != seen:     # (written apart", "            if False:     # (written apart")],
         lambda env, src: scn_wide_build(env, src), ["wide build D (clause5)"]),
        ("HXb: a clause5-soak without the wide modes is not named so (POSIX)",
         [("card_stress.py", "                if rc != 0:\n                    bad.append(f\"`{name} dump {op5} size` exited {rc}",
           "                if False:\n                    bad.append(f\"`{name} dump {op5} size` exited {rc}")],
         lambda env, src: scn_wide_build(env, src), ["wide build E (clause5)"]),
        # -- parcel BC (2026-10-27): a cycle's battery is planned for its image and visit; what it leaves out is no skipped leg (CARD_STRESS_PLANT='BC: ' runs just these)
        ("BC: a cycle plans its whole battery, so an off-cadence selftest is a skipped leg again",
         [("card_stress.py", "battery, left_out = self.plan_battery(img, visit)", "battery, left_out = list(self.battery), {}")],
         lambda env, src: scn_cadence(env, src), ["cadence: each cycle_start plans acceptance", "cadence: a selftest leg and an acceptance leg only in a cycle that planned it"]),
        ("BC: the plan applies no rule, so acceptance-rev8 is planned for the single",
         [("card_stress.py", 'if leg == "acceptance-rev8" and not REV8_ENTRIES.get(img.target):', "if False:")],
         lambda env, src: group_commands(src), ["acceptance-rev8: the single has no entry", "quick: the deep's revision-8 leg"]),
        ("BC: the plan applies no rule, so the quick run records a leg of acceptance-rev8 for the single",
         [("card_stress.py", 'if leg == "acceptance-rev8" and not REV8_ENTRIES.get(img.target):', "if False:")],
         lambda env, src: scn_normal(env, src), ["normal: acceptance-rev8 cannot apply to the single", "normal: the one skip is acceptance-rev8 on the deep"]),
        ("BC: the cadence is counted from visit 0, so the selftest runs on the wrong visits",
         [("card_stress.py", "if every > 1 and (visit - 1) % every != 0:", "if every > 1 and visit % every != 0:")],
         lambda env, src: group_commands(src), ["selftest: every third visit of an image"]),
        ("BC: --every and the default cadence are ignored",
         [("card_stress.py", "        every = int(self.every.get(leg, 1))\n        if every > 1 and (visit - 1) % every != 0:",
           "        every = 1\n        if every > 1 and (visit - 1) % every != 0:")],
         lambda env, src: group_commands(src), ["selftest: every third visit of an image", "--every LEG=N sets a leg's cadence"]),
        ("BC: a leg left out is counted in the status file as a skipped leg",
         [("card_stress.py", "battery, left_out = self.plan_battery(img, visit)",
           'battery, left_out = self.plan_battery(img, visit); [self.tally(img.name, "skipped") for _k in left_out]')],
         lambda env, src: scn_cadence(env, src), ["cadence: status.txt counts the legs alone"]),
        ("BC: cycle_start writes 3 as the cadence of every leg, whatever --every says",
         [("card_stress.py", "{leg: int(self.every[leg]) for leg in self.battery", "{leg: 3 for leg in self.battery")],
         lambda env, src: scn_cadence(env, src), ["cadence: the rest of every battery is planned whole",
                                                  "cadence: the report states the cadence and the counts of these records for acceptance"]),
        ("BC: the report states every cadence as the 3rd visit",
         [("card_stress_report.py", "every {_ordinal(g['every'])} visit of an image", "every {_ordinal(3)} visit of an image")],
         plant_report, ["and each line states its own cadence: every 2nd visit, every 3rd visit"]),
        ("BC: the report takes every cadence's N as 3 when it reads the cycle's `every`",
         [("card_stress_report.py", "            n = _int(n)\n", "            n = 3 if _int(n) else None\n")],
         plant_report, ["two cadences in one run", "and each line states its own cadence: every 2nd visit, every 3rd visit"]),
        ("BC: a disabled leg is left out of the battery, so it is no skipped leg on the visits its cadence skips",
         [("card_stress.py", "        if leg in self.disabled_legs:\n            return None\n", "")],
         lambda env, src: group_commands(src), ["a disabled leg is never left out"]),
        ("BC: the deadline's estimate no longer skips a leg",
         [("card_stress.py", "if self.deadline is not None and time.time() + self.estimate(leg) > self.deadline + self.a.deadline_grace:", "if False:")],
         lambda env, src: scn_cadence(env, src), ["cadence: resident, due every visit and made to end past the deadline"]),
        ("BC: --quick's uncached long compile no longer skips the deep's revision-8 leg",
         [("card_stress.py", "                if q is None or q not in chosen:\n", "                if False:\n")],
         lambda env, src: group_commands(src), ["quick: the deep's revision-8 leg"]),
        ("BC: an all-uncached long-compile leg no longer skips",
         [("card_stress.py", "            if not chosen:\n                return Skip(", "            if False:\n                return Skip(")],
         lambda env, src: group_commands(src), ["acceptance-rev8: the deep's one entry is a 40-minute compile"]),
        ("BC: the cycle line says nothing of the legs left out",
         [("card_stress.py", '        out_txt = (", left out: " + "; ".join(f"{k} ({v})" for k, v in left_out.items())) if left_out else ""\n',
           '        out_txt = ""\n')],
         lambda env, src: scn_cadence(env, src), ["cadence: the cycle line of driver.log names each leg a visit left out"]),
        ("BC: cycle_start records no left_out",
         [("card_stress.py", '"battery": battery, "left_out": left_out, "every": every,', '"battery": battery, "every": every,')],
         lambda env, src: scn_cadence(env, src), ["cadence: each cycle_start plans acceptance"]),
        ("BC: the cadence's text is reworded",
         [("card_stress_lib.py", 'return f"every {every} visits of an image; this is visit {visit}"', 'return f"every {every} visits; visit {visit}"')],
         lambda env, src: group_commands(src), ["selftest: every third visit of an image"]),
        ("BC: the report counts a leg as run in every cycle that planned it",
         [("card_stress_report.py", "                if (leg, cyc) in ran:\n", "                if True:\n")],
         plant_report, ["the selftest: every 3rd visit, due in 6 cycles, ran in 5", "mixed: the cadence is counted"]),
        ("BC: the report counts a skipped leg as one that ran",
         [("card_stress_report.py", 'v["status"] not in (None, "skipped", "error")', 'v["status"] is not None')],
         plant_report, ["the selftest: every 3rd visit, due in 6 cycles, ran in 5"]),
        ("BC: the report says nothing of a leg left out by cadence",
         [("card_stress_report.py", '"cadence": [g for _k, g in sorted(cad.items()) if g["not_due"]],', '"cadence": [],')],
         plant_report, ["the selftest: every 3rd visit, due in 6 cycles, ran in 5", "the cadence line states the cadence and the counts"]),
        ("BC: the report takes any left-out entry for a cadence's",
         [("card_stress_report.py", "            elif visit is not None and out.get(leg) == cadence_reason(n, visit):", "            elif leg in out:")],
         plant_report, ["a left-out entry with another text than the cadence's"]),
        ("BC: the report does not count the cycles from before the field",
         [("card_stress_report.py", "        if not isinstance(out, dict):\n            old += 1\n            continue\n",
           "        if not isinstance(out, dict):\n            continue\n")],
         plant_report, ["mixed: 3 cycles say what they left out and 2 earlier ones do not", "a run none of whose cycle_start records says what it left out"]),
        ("BC: the report drops the skipped legs a run recorded before the field",
         [("card_stress_report.py", '        if st == "skipped":\n            g = groups.setdefault(',
           '        if st == "skipped" and (reason or "").startswith("every"):\n            continue\n        if st == "skipped":\n            g = groups.setdefault(')],
         plant_report, ["mixed: the old skipped leg is still grouped and counted"]),
        ("BC: the report gives a run from before the field a section of its own",
         [("card_stress_report.py", '    if not X["cycles"]:\n        return []\n', '    if False:\n        return []\n')],
         plant_report, ["and it has no such section", "the eight sections, in the spec's order"]),
        ("BC: the report cannot tell what a cycle left out from what it skipped",
         [("card_stress_report.py", '"cannot_apply": [{"leg": k[0], "image": k[1], "reason": k[2], "cycles": n} for k, n in sorted(cannot.items())],',
           '"cannot_apply": [],')],
         plant_report, ["acceptance-rev8 cannot apply to the single: 3 cycles", "the line for a leg that cannot apply names the image and the reason"]),
        # -- parcel HXd (2026-10-27): a format on every item and the wide items beside the others (CARD_STRESS_PLANT='HXd: ' runs just these)
        ("HXd: every op is given the format fp32",
         [("card_stress_lib.py", "def format_of(op: str) -> str:", 'OP_FORMAT.update({op: "fp32" for op in OP_FORMAT})\n\n\ndef format_of(op: str) -> str:')],
         lambda env, src: format_table_checks(src), ["format: each op's format is the one this file's own table gives for the 38 older ops (DOC_FORMAT, typed from the C tools' headers) "
                                                     "and the one the C tool's table of modes gives for the 30 wide ops"]),
        ("HXd: an item carries the format fp32 whatever its op",
         [("card_stress_lib.py", "        self.format = format_of(op)", '        self.format = "fp32"')],
         lambda env, src: format_table_checks(src), ["format: every item of the full catalog carries its op's format"]),
        ("HXd: an op with no format is given fp32 instead of being refused",
         [("card_stress_lib.py", '    except KeyError:\n        raise ValueError(f"op {op!r} has no format:', '    except KeyError:\n        return "fp32"\n        raise ValueError(f"op {op!r} has no format:')],
         lambda env, src: format_table_checks(src), ["format: an op with no format is refused BY NAME"]),
        ("HXd: the format table names an op the catalog does not use",
         [("card_stress_lib.py", '    "sqrt64-f32": "fp64", "recip64-f32": "fp64",\n}', '    "sqrt64-f32": "fp64", "recip64-f32": "fp64", "zzz-class": "fp64",\n}')],
         lambda env, src: format_table_checks(src), ["format: the table names every op of the full catalog (80 ops) and no other"]),
        ("HXd: a conversion names one end",
         [("card_stress_lib.py", '"cvtfrom64-all": "the integer sources -> fp64"', '"cvtfrom64-all": "fp64"')],
         lambda env, src: format_table_checks(src), ["format: each op's format is the one this file's own table gives for the 38 older ops (DOC_FORMAT, typed from the C tools' headers) "
                                                     "and the one the C tool's table of modes gives for the 30 wide ops"]),
        ("HXd: a format has the shape of a path",
         [("card_stress_lib.py", '"conv64to32": "fp64 -> fp32", "conv64to32-class"', '"conv64to32": "fp64 -> fp32 /srv/data/x", "conv64to32-class"')],
         lambda env, src: format_table_checks(src), ["format: none of the formats is matched by the screen the page's reducer holds a published string to"]),
        ("HXd: the report names every item fp32",
         [("card_stress_report.py", "    return ITEM_FORMAT.get(item) or (OP_FORMAT.get(op) if isinstance(op, str) else None)", '    return "fp32"')],
         plant_report, ["wide: each exhaustive item's coverage, its space, its format and its group", "summary sweep.exh[conv32to64-all].format",
                        "text sweep.exh[conv32to64-all].format"]),
        ("HXd: the report gives an item no catalog names no format, whatever its op",
         [("card_stress_report.py", "    return ITEM_FORMAT.get(item) or (OP_FORMAT.get(op) if isinstance(op, str) else None)", "    return ITEM_FORMAT.get(item)")],
         plant_report, ["wide: each exhaustive item's coverage, its space, its format and its group"]),
        ("HXd: the report puts every item in the base group",
         [("card_stress_report.py", 'ITEM_GROUP = {n: it.group for n, it in _CATALOG.items()}', 'ITEM_GROUP = {n: "base" for n, it in _CATALOG.items()}')],
         plant_report, ["wide: each exhaustive item's coverage, its space, its format and its group", "wide: the totals by group are the oracle's"]),
        ("HXd: the report puts every item in the base group (the dry run's wide items)",
         [("card_stress_report.py", 'ITEM_GROUP = {n: it.group for n, it in _CATALOG.items()}', 'ITEM_GROUP = {n: "base" for n, it in _CATALOG.items()}')],
         lambda env, src: scn_wide_items(env, src), ["wide items: the report names each item's format in the last column of its row"]),
        ("HXd: a class's totals by group count each item twice",
         [("card_stress_report.py", '"by_group": _by_group(exh, imgs)},', '"by_group": _by_group(exh + exh, imgs)},')],
         plant_report, ["totals by group are over that class's items alone"]),
        ("HXd: a run with no wide item prints the group lines",
         [("card_stress_report.py", '    if not (isinstance(groups, list) and any(g.get("group") != "base" for g in groups)):', "    if not isinstance(groups, list):")],
         plant_report, ["wide: and the text of a run with no wide item prints no group line at all"]),
        ("HXd: the coverage by tree leaves the format off its tables",
         [("card_stress_report.py", '+ [_format_text(e.get("format"))]\n                         for e in c["exhaustive"]])', '+ []\n                         for e in c["exhaustive"]])')],
         plant_report, ["wide: the tile class's table names each item's format"]),
        ("HXd: the sweep table prints the reach where it should print the format",
         [("card_stress_report.py", '_reach_text(e["reach"]), _format_text(e.get("format"))]\n                     for e in W["exhaustive"]])',
           '_reach_text(e["reach"]), _reach_text(e["reach"])]\n                     for e in W["exhaustive"]])')],
         plant_report, ["wide: the sweep table's last column names each item's format"]),
        ("HXd: an unknown format is printed as nothing",
         [("card_stress_report.py", '    return f if isinstance(f, str) and f else "unknown"', '    return f if isinstance(f, str) else ""')],
         plant_report, ["wide: the sweep table's last column names each item's format"]),
        ("HXd: the reducer puts every row in the base group",
         [("card_stress_progress.py", '"complete": e["complete"], "format": e["format"], "group": e["group"]}', '"complete": e["complete"], "format": e["format"], "group": "base"}')],
         plant_progress, ["its format and its group (the test's own table, not the catalog's)"]),
        ("HXd: the reducer gives a row at zero the format fp32",
         [("card_stress_progress.py", 'R.ITEM_FORMAT.get(name), "group"', '"fp32", "group"')],
         plant_progress, ["its format and its group (the test's own table, not the catalog's)"]),
        ("HXd: the reducer's totals by group leave the wide group out",
         [("card_stress_progress.py", '            "groups": by_group,\n', '            "groups": by_group[:1],\n')],
         plant_progress, ["its totals by group, base then wide"]),
        ("HXd: the reducer's base group counts the wide rows too",
         [("card_stress_progress.py", 'mine = [r for r in items if r["group"] == g]', 'mine = [r for r in items if r["group"] == g or g == "base"]')],
         plant_progress, ["its totals by group, base then wide"]),
        ("HXd: a night's state by group is written for every class",
         [("card_stress_progress.py", '            if any(e["group"] == "wide" for e in seen):\n', "            if True:\n")],
         plant_progress, ["the state after it by group, written for a class only once"]),
        ("HXd: the reducer lets a format with the shape of a path through",
         [("card_stress_progress.py", "        if _PATHY.search(s) or _IPV4.search(s):", "        if False:")],
         plant_progress, ["plant: an item whose format has the shape of a path fails the reduction by name"]),
        ("HXd: the page draws the base group's line over the class's whole space",
         [("nightly.html", "return { c: c, style: style, tag: tag, space: g ? g.space : c.total.space, at:", "return { c: c, style: style, tag: tag, space: c.total.space, at:")],
         plant_progress, ["an older group's history is not redrawn"]),
        ("HXd: the page starts the wide group's line on the class's first night",
         [("nightly.html", '            return g.group === "base" ? (s ? s.covered : 0) : null;', "            return 0;")],
         plant_progress, ["starts on the first night it had anything covered"]),
        ("HXd: the page lists the wide items among the others",
         [("nightly.html", 'var items = wide ? [base ? [head("Base items", base), part(false)] : null, head("Wide-format items", wide), part(true)] : open.concat(done).map(row);',
           "var items = open.concat(done).map(row);")],
         plant_progress, ["in the class's item list the base items come first"]),
        ("HXd: the page leaves the format off the item rows",
         [("nightly.html", "r.item, levelTag(r.level), formatTag(r.format),", "r.item, levelTag(r.level),")],
         plant_progress, ["every item row of every class shows the format"]),
        # re-anchored by parcel PD (2026-10-29) on the redesigned page, where a class's figures are the glance's rows (one a group, or one for the class
        # when it has no wide-format items) and the two pins are of the new page: the same defects, caught by the checks that hold those rows and pins now
        ("HXd: the page draws a heading the legacy shape did not have",
         [("nightly.html", ': [["all items", c.total, null]];', ': [["base items", c.total, null]];')],
         plant_progress, ["wide page: over a data file without the new fields (the run without wide items as 3ec0081c's reducer made it) the tree the page draws is "
                          "the one pinned for this design (parcel PD, 2026-10-29), node for node",
                          "night 7's file, as 3ec0081c committed it: the page draws the tree pinned for this design (parcel PD, 2026-10-29), node for node"]),
        ("HXd: the page takes a group's figures from the class's total",
         [("nightly.html", 'b ? ["base items", b, "base"] : null,', 'b ? ["base items", c.total, "base"] : null,')],
         plant_progress, ["wide page: the base group's row at a glance states"]),
        ("HXd: the total over every exhaustive item leaves the wide items out",
         [("card_stress_report.py", '    n_exh = len(exh)\n    tot_cov = sum(e["covered"] for e in exh)', '    n_exh = len(exh)\n    tot_cov = sum(e["covered"] for e in exh if e["group"] == "base")')],
         plant_report, ["wide: the total over every exhaustive item is what it was"]),
        ("HXd: the base group counts the wide items too",
         [("card_stress_report.py", 'mine = [e for e in rows if e["group"] == g]', 'mine = [e for e in rows if e["group"] == g or g == "base"]')],
         plant_report, ["wide: the totals by group are the oracle's"]),
        ("HXd: the format is put before the reach column",
         [("card_stress_report.py", '"first_uncovered", "incomplete", "reach", "format"],', '"first_uncovered", "incomplete", "format", "reach"],'),
          ("card_stress_report.py", '_reach_text(e["reach"]), _format_text(e.get("format"))]\n                     for e in W["exhaustive"]])',
           '_format_text(e.get("format")), _reach_text(e["reach"])]\n                     for e in W["exhaustive"]])')],
         plant_report, ["wide: reach is still the column before the last, the format is the last"]),
        ("HXd: the report cannot render a summary from before the format",
         [("card_stress_report.py", '_reach_text(e["reach"]), _format_text(e.get("format"))]\n                     for e in W["exhaustive"]])',
           '_reach_text(e["reach"]), _format_text(e["format"])]\n                     for e in W["exhaustive"]])')],
         plant_report, ["wide: a summary from before the fields renders"]),
        ("HXd: the reducer publishes no format for a row it served",
         [("card_stress_progress.py", '"complete": e["complete"], "format": e["format"], "group": e["group"]}', '"complete": e["complete"], "format": None, "group": e["group"]}')],
         lambda env, src: scn_wide_items(env, src), ["wide items: with the flag turned off in a copy, the reducer reads the driver's own wide records"]),
        ("HXd: the reducer reads a dry run",
         [("card_stress_progress.py", '        if isinstance(st, dict) and st.get("dry_run") is True:', "        if False:")],
         lambda env, src: scn_wide_items(env, src), ["wide items: the page's reducer refuses the dry run by design"]),
        ("HXd: the page reads a groups field of any shape",
         [("nightly.html", "need(c.groups === undefined || (", "need(true || (")],
         plant_progress, ["wide page: a groups field that is not a list"]),
        ("HXd: the page reads a format of any type",
         [("nightly.html", 'need(r.format === undefined || r.format === null || typeof r.format === "string",', "need(true,")],
         plant_progress, ["wide page: a format that is a number"]),
        # eleven more, added after the first WSL run of the others (CARD_STRESS_PLANT='HXd: [2]' runs just these): a plant for each new check that the first thirty-five left to another's
        ("HXd: [2] a group's share is over the wrong space",
         [("card_stress_report.py", '"covered": cov, "total": tot, "pct": 100.0 * cov / tot,', '"covered": cov, "total": tot, "pct": 100.0 * cov / (tot + 1),')],
         plant_report, ["wide: and each group's share is its covered over its own space"]),
        ("HXd: [2] the sweep table's item cell loses its [N indices]",
         [("card_stress_report.py", '[[e["item"] + (f" [{e[\'total\']:,} indices]" if e["total"] != EXH else ""), str(e["slices"]), str(e["cases"]),',
           '[[e["item"], str(e["slices"]), str(e["cases"]),')],
         plant_report, ["wide: and its item cells are what they were"]),
        ("HXd: [2] a group's line states its space as what it covers",
         [("card_stress_report.py", "{verb} {g['covered']} of {g['total']} encodings \"", "{verb} {g['total']} of {g['total']} encodings \"")],
         plant_report, ["wide: the sweep section has a total line of its own for each group"]),
        ("HXd: [2] the report does not say what a group is",
         [("card_stress_report.py", "\"  group wide is the wide-format sweeps' items (parcel HXc), which exist only in a tool built with MPFR=1; group base is every other \"",
           "\"  a group is one of the catalog's two kinds of item; \"")],
         plant_report, ["wide: and one line saying what a group is"]),
        ("HXd: [2] the coverage by tree leaves the format off its random items' tables",
         [("card_stress_report.py", '+ [str(e["by_image"][i]) if i in e["by_image"] else "-" for i in imgs] + [_format_text(e.get("format"))]\n                         for e in c["random"]])',
           '+ [str(e["by_image"][i]) if i in e["by_image"] else "-" for i in imgs] + []\n                         for e in c["random"]])')],
         plant_report, ["wide: and its random items' table"]),
        ("HXd: [2] the reducer's group share is over the class's whole space",
         [("card_stress_progress.py", '"pct": (100.0 * gc / gs) if gs else None})', '"pct": (100.0 * gc / space) if gs else None})')],
         plant_progress, ["its totals by group, base then wide"]),
        ("HXd: [2] the reducer's class total leaves the wide rows out",
         [("card_stress_progress.py", 'cov, space = sum(r["covered"] for r in items), sum(r["space"] for r in items)',
           'cov, space = sum(r["covered"] for r in items if r["group"] == "base"), sum(r["space"] for r in items if r["group"] == "base")')],
         plant_progress, ["and the class's total stays over both groups"]),
        ("HXd: [2] the page shows the wide group's block with the base group's figures",          # re-anchored by parcel PD on the glance's wide row
         [("nightly.html", '["wide-format items", w, "wide"]]', '["wide-format items", b || c.total, "wide"]]')],
         plant_progress, ["wide page: the wide group has a row of its own at a glance"]),
        ("HXd: [2] the page draws one line for a class with wide items",
         [("nightly.html", 'if (!wide) { lines.push(line(null, c.style, "")); return; }', 'if (true) { lines.push(line(null, c.style, "")); return; }')],
         plant_progress, ["wide page: the chart has a line for each of the four classes, and one more"]),
        ("HXd: [2] the page draws the wide group's line in the class's colour",
         [("nightly.html", '"stroke:var(--s3)"), "wide-format items"));', '"stroke:var(--s1)"), "wide-format items"));')],
         plant_progress, ["wide page: in its own colour"]),
        ("HXd: [2] the page lists an earlier tree with wide items by its total",
         [("nightly.html", '(wide ? (base ? line(base) + "; " : "") + "wide-format items: " + line(wide) : line(c.total))', "line(c.total)")],
         plant_progress, ["wide page: an earlier tree with wide items is listed with both groups' figures"]),
        ("HXd: [2] a wide op is given the wrong width in the table",
         [("card_stress_lib.py", '"div128-hard": "fp128", "sqrt128-hard": "fp128", "div128-f64hard": "fp128", "sqrt128-f64hard": "fp128",',
           '"div128-hard": "fp256", "sqrt128-hard": "fp128", "div128-f64hard": "fp128", "sqrt128-f64hard": "fp128",')],
         lambda env, src: format_table_checks(src), ["format: the wide items' formats follow their ops"]),
        # -- parcel TP (2026-10-28): the card's rates by op and format, the probe legs, the page's table and the tool (CARD_STRESS_PLANT='TP: ' runs just these)
        # the report's rows and text (hw/test_card_stress_report.py)
        ("TP: [001] a tile's median is its mean",
         [("card_stress_report.py", '"cases": sum(p[1] for p in pairs), "median": round(float(statistics.median(xs)), 3),', '"cases": sum(p[1] for p in pairs), "median": round(float(statistics.mean(xs)), 3),')],
         plant_report, ["every row's tiles (slices, cases, median, least, most)"]),
        ("TP: [002] a tile's least is its most",
         [("card_stress_report.py", '"min": round(float(min(xs)), 3), "max": round(float(max(xs)), 3)}', '"min": round(float(max(xs)), 3), "max": round(float(max(xs)), 3)}')],
         plant_report, ["every row's tiles (slices, cases, median, least, most)"]),
        ("TP: [003] a row's cases are its slices",
         [("card_stress_report.py", '"cases": sum(p[1] for p in pairs), "median"', '"cases": len(pairs), "median"')],
         plant_report, ["every row's tiles (slices, cases, median, least, most)"]),
        ("TP: [004] the image's pooled figure is its first tile's",
         [("card_stress_report.py", '        every = [p for ps in g["tiles"].values() for p in ps]', '        every = [p for ps in list(g["tiles"].values())[:1] for p in ps]')],
         plant_report, ["every row's tiles (slices, cases, median, least, most)"]),
        ("TP: [005] the sum adds the tiles' most",
         [("card_stress_report.py", '"sum": ({"tiles": len(tiles), "median": round(sum(t["median"] for t in tiles), 3)', '"sum": ({"tiles": len(tiles), "median": round(sum(t["max"] for t in tiles), 3)')],
         plant_report, ["every row's tiles (slices, cases, median, least, most)"]),
        ("TP: [006] one tile has a sum",
         [("card_stress_report.py", 'if len(tiles) >= 2 and named else None', 'if named else None')],
         plant_report, ["every row's tiles (slices, cases, median, least, most)", "every row of the text's table"]),
        ("TP: [007] the class level is not left out",
         [("card_stress_report.py", '    if it is not None and it.level == "class":\n        return "class", None', '    if False:\n        return "class", None')],
         plant_report, ["the left-out counts are the ones counted by hand"]),
        ("TP: [008] a host slice on a card image is not left out",
         [("card_stress_report.py", '    if v["image"] == CPU or reach == HOST:\n        return "host", None', '    if v["image"] == CPU:\n        return "host", None')],
         plant_report, ["the left-out counts are the ones counted by hand"]),
        ("TP: [009] random items are not left out",
         [("card_stress_report.py", '    if (it is not None and it.level == "random") or (it is None and ("seed_n" in sw or "seed" in sw or ("count" in sw and "lo" not in sw))):\n        return "random", None',
           '    if False:\n        return "random", None')],
         plant_report, ["the left-out counts are the ones counted by hand"]),
        ("TP: [010] a slice that did not pass is used",
         [("card_stress_report.py", '    if st != "pass":\n        return "not_pass", None', '    if False:\n        return "not_pass", None')],
         plant_report, ["the left-out counts are the ones counted by hand"]),
        ("TP: [011] a skipped leg is a slice that ran",
         [("card_stress_report.py", '    if st == "skipped":\n        return "skipped", None', '    if False:\n        return "skipped", None')],
         plant_report, ["the left-out counts are the ones counted by hand"]),
        ("TP: [012] a rate of zero is used",
         [("card_stress_report.py", 'val is None or val <= 0 or cases is None', 'val is None or cases is None')],
         plant_report, ["the left-out counts are the ones counted by hand"]),
        ("TP: [013] a rate in another unit is used",
         [("card_stress_report.py", 'if (rate.get("unit") != RATE_UNIT or val is None', 'if (False or val is None')],
         plant_report, ["the left-out counts are the ones counted by hand"]),
        ("TP: [014] a tile that is not a tile number is used",
         [("card_stress_report.py", '            or not (tile is None or (isinstance(tile, int) and not isinstance(tile, bool) and tile >= 1))):', '            or False):')],
         plant_report, ["the left-out counts are the ones counted by hand"]),
        ("TP: [015] the sweep legs seen are not counted",
         [("card_stress_report.py", '        seen += 1\n        bucket, data = _rate_class(v)', '        bucket, data = _rate_class(v)')],
         plant_report, ["the sweep legs seen are the used ones"]),
        ("TP: [016] a hard item's skipped slots are cases",
         [("card_stress_report.py", '    cases = _int(counts.get("cases"))\n', '    cases = (_int(counts.get("cases")) or 0) + (_int(counts.get("skipped")) or 0)\n')],
         plant_report, ["has the catalog's HARD_WHOLE cases", "and not k times its indices"]),
        ("TP: [017] an op word is given another rate op",
         [("card_stress_report.py", '"scaleb32-wide": "scaleb"', '"scaleb32-wide": "rint"')],
         plant_report, ["each op word's rate op is the operation it names"]),
        ("TP: [018] the reciprocal is a division",
         [("card_stress_report.py", 'RATE_OP.update({op: "recip" for op in ("recip64-f32", "recip128-f32", "recip256-f32")})', 'RATE_OP.update({op: "div" for op in ("recip64-f32", "recip128-f32", "recip256-f32")})')],
         plant_report, ["the ops a table lists are exactly the ones the rows can have", "each op word's rate op is the operation it names"]),
        ("TP: [019] the rate-op table keeps an op the catalog lacks",
         [("card_stress_report.py", 'RATE_OP = {"sqrt32": "sqrt",', 'RATE_OP = {"zzz-hard": "div", "sqrt32": "sqrt",')],
         plant_report, ["the rate-op table names every op word of the catalog's tile items"]),
        ("TP: [020] a class-level op has a rate op",
         [("card_stress_report.py", 'PROBE_OF = {"recip": "div"}', 'RATE_OP["rint64-class"] = "rint"\nPROBE_OF = {"recip": "div"}')],
         plant_report, ["no class-level, random or host item's op has a rate op", "the rate-op table names every op word of the catalog's tile items"]),
        ("TP: [021] the unit is not cases a second",
         [("card_stress_report.py", 'RATE_UNIT = "cases/s"', 'RATE_UNIT = "elements/s"')],
         plant_report, ["rates: the unit"]),
        ("TP: [022] the rates come first in the report",
         [("card_stress_report.py", 'for part in (_r_header, _r_totals, _r_rows, _r_left_out, _r_telemetry, _r_failures, _r_sweep, _r_trees, _r_uptime, _r_rates):',
           'for part in (_r_rates, _r_header, _r_totals, _r_rows, _r_left_out, _r_telemetry, _r_failures, _r_sweep, _r_trees, _r_uptime):')],
         plant_report, ["the section is the report's last", "the eight sections, in the spec's order"]),
        ("TP: [023] the text gives no reason for the class level",
         [("card_stress_report.py", 'class level: one case a call (a representative', 'class level: counted apart (a representative')],
         plant_report, ["the text names the class level or reach as left out"]),
        ("TP: [024] the text gives no reason for the host reach",
         [("card_stress_report.py", "libcft's host code against the CPU, which no tile computes", "libcft's host code against the CPU, which nobody computes")],
         plant_report, ["the text names the host level or reach as left out"]),
        ("TP: [025] the text gives no reason for the random items",
         [("card_stress_report.py", 'random items: a count of cases from a seed, not an exhaustive slice (the rates', 'random items: a count of cases from a seed (the rates')],
         plant_report, ["the text names the random level or reach as left out"]),
        ("TP: [026] the text does not say how a hard item's cases are counted",
         [("card_stress_report.py", 'and not to k times its indices.', 'and nothing more.')],
         plant_report, ["the text says what a case is and how a hard item's are counted"]),
        ("TP: [027] the text's median column shows the least",
         [("card_stress_report.py", '_g(f["median"]), _g(f["min"]), _g(f["max"])] + (cc if with_card else ["", ""])', '_g(f["min"]), _g(f["min"]), _g(f["max"])] + (cc if with_card else ["", ""])')],
         plant_report, ["every row of the text's table"]),
        ("TP: [028] the text does not name the pooled ops",
         [("card_stress_report.py", '+ [", ".join(e["from"]) if k == 0 else ""])', '+ [""])')],
         plant_report, ["the catalog ops pooled in a row are named once"]),
        ("TP: [029] a summary from before the field breaks the text",
         [("card_stress_report.py", '    X = S.get("rates")\n    if not isinstance(X, dict):\n        return []', '    X = S["rates"]')],
         plant_report, ["a summary from before the field renders, with no rates section"]),
        ("TP: [030] a run with no sweep leg has no words for it",
         [("card_stress_report.py", 'L.append("no rate row: no slice of this run qualifies")', 'L.append("no rows")')],
         plant_report, ["rates: and the text says so"]),
        ("TP: [031] the fixture's medians are alike",
         [("test_card_stress_report.py", 'cases=1000 * (40 + 9 * ii + 17 * o + 7 * j)', 'cases=1000 * 40')],
         plant_report, ["the fixture's per-tile medians are all different"]),
        # the probe legs in the report
        ("TP: [032] the probe's ratio is upside down",
         [("card_stress_report.py", '"ratio": round(rate / row["all"]["median"], 4)}', '"ratio": round(row["all"]["median"] / rate, 4)}')],
         plant_report, ["each row's card_alone is the median of the probe's checked rows"]),
        ("TP: [033] the probe's tiles together are not used",
         [("card_stress_report.py", 'phase = "together" if c["together"] else "alone"', 'phase = "alone"')],
         plant_report, ["each row's card_alone is the median of the probe's checked rows"]),
        ("TP: [034] a recip row has no probe beside it",
         [("card_stress_report.py", 'PROBE_OF = {"recip": "div"}', 'PROBE_OF = {}')],
         plant_report, ["a recip row is held beside the probe's div"]),
        ("TP: [035] a red probe row is not named",
         [("card_stress_report.py", '            elif row.get("check") == "red":\n                red.append(', '            elif False:\n                red.append(')],
         plant_report, ["the red row is named, with its phase and tile"]),
        ("TP: [036] a red probe row is in the median",
         [("card_stress_report.py", 'red.append({"image": key[0], "op": key[1], "format": key[2], "phase": phase, "tile": _str(row.get("tile"))})',
           'red.append({"image": key[0], "op": key[1], "format": key[2], "phase": phase, "tile": _str(row.get("tile"))})\n                cells.setdefault(key, {"alone": [], "together": []})[phase].append(float(row.get("rate") or 0))')],
         plant_report, ["each row's card_alone is the median of the probe's checked rows"]),
        ("TP: [037] a refused probe row is not named",
         [("card_stress_report.py", '            if isinstance(row.get("refused"), str):\n                refused[key] =', '            if False:\n                refused[key] =')],
         plant_report, ["the deep's seven fp256 rows are refused, by the library's name"]),
        ("TP: [038] the unplaced probe legs are not counted",
         [("card_stress_report.py", 'unplaced += 1\n            continue', 'unplaced += 0\n            continue')],
         plant_report, ["the legs of each image, the failed one, and the leg that named no phase"]),
        ("TP: [039] a probe image's failed legs are not counted",
         [("card_stress_report.py", 'im["failed"] += v["status"] != "pass"', 'im["failed"] += 0')],
         plant_report, ["the legs of each image, the failed one, and the leg that named no phase"]),
        ("TP: [040] a run with no probe has a probe of nothing",
         [("card_stress_report.py", '    legs = [v for v in views if v["kind"] == "probe"]\n    if not legs:\n        return None', '    legs = [v for v in views if v["kind"] == "probe"]\n    if not legs:\n        legs = []')],
         plant_report, ["a run with no probe leg has probe None, not zeros"]),
        ("TP: [041] a refused probe row is in a table",
         [("card_stress_report.py", '            if isinstance(row.get("refused"), str):\n                refused[key] = {', '            if isinstance(row.get("refused"), str):\n                cells.setdefault(key, {"alone": [], "together": []})[phase].append(1.0)\n                refused[key] = {')],
         plant_report, ["and a refused row is in no table, never a rate"]),
        ("TP: [042] a probe leg is a sweep leg",
         [("card_stress_report.py", 'sviews = [v for v in views if v["kind"] == "sweep"]', 'sviews = [v for v in views if v["kind"] in ("sweep", "probe")]')],
         plant_report, ["is the run without them's, field for field"]),
        ("TP: [043] a probe leg is a row of the sweep's",
         [("card_stress_report.py", '        if v["kind"] == "sweep":\n            key, label = (img, SWEEP_ROW, "sweep"), SWEEP_ROW', '        if v["kind"] in ("sweep", "probe"):\n            key, label = (img, SWEEP_ROW, "sweep"), SWEEP_ROW')],
         plant_report, ["the per-leg table's other rows are what they were", "and the probe has a row of its own for each image"]),
        ("TP: [044] the report leaves the probe legs out of its legs",
         [("card_stress_report.py", '    for i, r in by_type.get("leg", []):\n        se, ee = _num(r.get("start_epoch")), _num(r.get("end_epoch"))', '    for i, r in by_type.get("leg", []):\n        if r.get("kind") == "probe":\n            continue\n        se, ee = _num(r.get("start_epoch")), _num(r.get("end_epoch"))')],
         plant_report, ["the 8 probe legs are legs"]),
        ("TP: [045] a probe leg is not time on the card",
         [("card_stress_report.py", 'if v["kind"] in ("battery", "sweep", "probe") and v["status"] != "skipped"', 'if v["kind"] in ("battery", "sweep") and v["status"] != "skipped"')],
         plant_report, ["the time on the card counts a probe leg"]),
        ("TP: [046] the text does not name a refusal",
         [("card_stress_report.py", '"  REFUSED, never timed: ', '"  refused: ')],
         plant_report, ["the text names each refusal, the red check and the unplaced leg"]),
        ("TP: [047] the text does not name a red check",
         [("card_stress_report.py", '"  CHECK RED: ', '"  red check: ')],
         plant_report, ["the text names each refusal, the red check and the unplaced leg"]),
        ("TP: [048] the text leaves the card-alone cells out",
         [("card_stress_report.py", 'cc = [_g(card["rate"]), _g(card["ratio"]) + "x"] if card else ["-", "-"]', 'cc = ["-", "-"]')],
         plant_report, ["the text shows the card-alone rate and the ratio on the `all` row"]),
        ("TP: [049] the text does not say that no probe ran",
         [("card_stress_report.py", 'card alone (probe legs, the oracle off): no probe leg in this run, so', 'card alone (probe legs, the oracle off): nothing, so')],
         plant_report, ["the text says that no probe leg ran"]),
        # the data file and the page (hw/test_card_stress_progress.py)
        ("TP: [050] the file's rates lose their unit",
         [("card_stress_progress.py", '    return {"unit": R.RATE_UNIT, "columns": RATES_COLUMNS,', '    return {"unit": "x", "columns": RATES_COLUMNS,')],
         plant_progress, ["the file's rates have the unit"]),
        ("TP: [051] the file's figure lists come out reversed",
         [("card_stress_progress.py", '"all": [e["all"][c] for c in RATES_COLUMNS],', '"all": [e["all"][c] for c in reversed(RATES_COLUMNS)],')],
         plant_progress, ["each night's rows"]),
        ("TP: [052] the file leaves the sum out",
         [("card_stress_progress.py", '"sum": ([e["sum"][c] for c in RATES_SUM_COLUMNS] if e["sum"] else None),', '"sum": None,')],
         plant_progress, ["each night's rows"]),
        ("TP: [053] a night's rates are the whole run's so far",
         [("card_stress_progress.py", 'rates_of(owns, nights)', 'rates_of(cums, nights)')],
         plant_progress, ["each night's rows"]),
        ("TP: [054] a night's rates are the final run's",
         [("card_stress_progress.py", 'rates_of(owns, nights)', 'rates_of([final] * len(owns), nights)')],
         plant_progress, ["each night's rows", "the three-night file's rates are the four-night file's first three"]),
        ("TP: [055] the rates are a field of each night",
         [("card_stress_progress.py", '    return {"unit": R.RATE_UNIT, "columns": RATES_COLUMNS,', '    for k_, n_ in enumerate(nights):\n        n_["rates"] = out[k_]["rows"]\n    return {"unit": R.RATE_UNIT, "columns": RATES_COLUMNS,')],
         plant_progress, ["no night's entry carries a rates field"]),
        ("TP: [056] the rates are not the file's last field",
         [("card_stress_progress.py", '        "rates": rates_of(owns, nights),', '        "rates": rates_of(owns, nights), "zz": 0,')],
         plant_progress, ["no night's entry carries a rates field"]),
        ("TP: [057] the sweep legs a night saw are swapped",
         [("card_stress_progress.py", '"seen": X["seen"], "used": X["used"],', '"seen": X["used"], "used": X["seen"],')],
         plant_progress, ["the sweep legs each night saw and the ones that made rows"]),
        ("TP: [058] the left-out counts are dropped from the file",
         [("card_stress_progress.py", '"left_out": X["left_out"],', '"left_out": {},')],
         plant_progress, ["night 2's left-out counts"]),
        ("TP: [059] the probe is dropped from the file",
         [("card_stress_progress.py", '        probe = None\n        if P is not None:', '        probe = None\n        if False:')],
         plant_progress, ["only night 4 has a probe"]),
        ("TP: [060] the probe's images are dropped from the file",
         [("card_stress_progress.py", 'probe = {"images": P["images"],', 'probe = {"images": {},')],
         plant_progress, ["night 4's probe: the legs of each image"]),
        ("TP: [061] a probe-only row loses its together figure",
         [("card_stress_progress.py", '"together": [t["together"][c] for c in PROBE_COLUMNS] if t["together"] else None}) for t in P["table"]],', '"together": None}) for t in P["table"]],')],
         plant_progress, ["a probe-only row (fma at fp64) is kept"]),
        ("TP: [062] a row spreads over lines",
         [("card_stress_progress.py", '    if isinstance(x, OneLine):\n        return True', '    if False:\n        return True')],
         plant_progress, ["the file writes each rate row on one line"]),
        ("TP: [063] --check does not compare the rates",
         [("card_stress_progress.py", '            have["made"] = got["made"] = None', '            have["made"] = got["made"] = have["rates"] = got["rates"] = None')],
         plant_progress, ["an edited median in the file makes --check fail"]),
        ("TP: [064] the reducer cannot make rates",
         [("card_stress_progress.py", '        X = own["rates"]', '        X = own["ratez"]')],
         plant_progress, ["group_rates crashed"]),
        ("TP: [065] the fixture of the file's rates is alike",
         [("test_card_stress_progress.py", 'cases, dur = 1000 * (30 + 11 * night + 4 * j), RT_DURS[(night + j) % len(RT_DURS)]', 'cases, dur = 1000 * 30, RT_DURS[(night + j) % len(RT_DURS)]')],
         plant_progress, ["the fixture's per-tile medians are all different"]),
        ("TP: [066] the page shows the least in the cell",
         [("nightly.html", 'rate(r.all[2]), r.card ?', 'rate(r.all[3]), r.card ?')],
         plant_progress, ["each table has the formats down and the ops across"]),
        ("TP: [067] the page leaves the hover out",
         [("nightly.html", 'title: r.all[0] + " slices; least " + rate(r.all[3]) + ", most " + rate(r.all[4]) + "; from " + r.from.join(", ") },', 'title: "" },')],
         plant_progress, ["each table has the formats down and the ops across"]),
        ("TP: [068] the page leaves the card-alone figure out",
         [("nightly.html", 'r.card ? h("span", { "class": "card",', 'false ? h("span", { "class": "card",')],
         plant_progress, ["each table has the formats down and the ops across"]),
        ("TP: [069] the page gives thousands to two places",
         [("nightly.html", '(x / 1e3).toFixed(1) + " k"', '(x / 1e3).toFixed(2) + " k"')],
         plant_progress, ["each table has the formats down and the ops across"]),
        ("TP: [070] the page lists the ops in the other order",
         [("nightly.html", 'rank(RATE_OPS, a.op) - rank(RATE_OPS, b.op)', 'rank(RATE_OPS, b.op) - rank(RATE_OPS, a.op)')],
         plant_progress, ["each table has the formats down and the ops across"]),
        ("TP: [071] the page draws the quad's table only",
         [("nightly.html", 'if (images.indexOf(r.image) < 0) images.push(r.image);', 'if (images.indexOf(r.image) < 0 && r.image === "quad") images.push(r.image);')],
         plant_progress, ["a table for each image that has rows on the newest night"]),
        ("TP: [072] the page shows the last night even without rows",
         [("nightly.html", 'if (R.nights[i].rows.length) night = R.nights[i];', 'night = R.nights[i];')],
         plant_progress, ["when the newest night has no rows the newest one that has is shown"]),
        # TP: [073] "the page draws a section for no rows" is RETIRED by parcel PD (2026-10-29): its feature, no rates section for a file whose nights have no
        # rows, is gone by design - the glance has its block "How fast" for every file and says in words why it holds no table. PD: [006] plants the defect of
        # the new design in its place (the block says nothing).
        ("TP: [074] the page names its section otherwise",                                        # re-anchored by parcel PD on the glance's block
         [("nightly.html", 'h("h2", { text: "How fast" }));', 'h("h2", { text: "Rates" }));')],
         plant_progress, ["the file is shown, with the rates in the glance's block of their own, How fast"]),
        ("TP: [075] the page leaves the file's rule out",                                         # re-anchored by parcel PD: the rule is folded in the block
         [("nightly.html", 'h("details", { "class": "rule" }, h("summary", { text: "How these rates are made" }), h("p", { "class": "small dim", text: R.rule })));',
           'null);')],
         plant_progress, ["the section says which night it is and carries the file's rule"]),
        ("TP: [076] the page reads any rates",
         [("nightly.html", 'need(d.rates === undefined || (d.rates && typeof d.rates === "object"', 'need(true || (d.rates && typeof d.rates === "object"')],
         plant_progress, ["is named as not the shape this page reads, and no figure is shown"]),
        # TP: [077] "the page always draws a rates section" is RETIRED by parcel PD (2026-10-29): what it planted is now the design - the glance always has its
        # block "How fast", and a file without rates says so there. PD: [007] plants the defect of the new design in its place (the block says nothing).
        # the parser (card_stress_lib.py) and the stand-in
        ("TP: [078] the probe parser takes a grid with a row left out",
         [("card_stress_lib.py", '    if len(rows) != want:\n        raise VerdictError(f"rate-probe: {len(rows)} rows where the grid has', '    if False:\n        raise VerdictError(f"rate-probe: {len(rows)} rows where the grid has')],
         plant_parsers, ["a grid with a row left out is refused"]),
        ("TP: [079] the probe parser takes a row twice",
         [("card_stress_lib.py", '        if (op, fmt) in seen:', '        if False:')],
         plant_parsers, ["a row twice is refused"]),
        ("TP: [080] the probe parser takes any op or format",
         [("card_stress_lib.py", '        if op not in PROBE_OPS or fmt not in PROBE_FORMATS:', '        if False:')],
         plant_parsers, ["a row for an op or a format the probe does not have is refused"]),
        ("TP: [081] the probe parser takes any rate",
         [("card_stress_lib.py", '            if abs(rate - elements / seconds) > PROBE_RATE_SLACK * rate:', '            if False:')],
         plant_parsers, ["a rate that is not its elements over its seconds is refused"]),
        ("TP: [082] the probe parser takes a row that times nothing",
         [("card_stress_lib.py", '            if elements <= 0 or seconds <= 0 or rate <= 0:', '            if False:'),
          ("card_stress_lib.py", '            if abs(rate - elements / seconds) > PROBE_RATE_SLACK * rate:', '            if False:')],
         plant_parsers, ["a row that times nothing is refused"]),
        ("TP: [083] the probe parser takes a summary that does not count",
         [("card_stress_lib.py", '    if got != mine:', '    if False:')],
         plant_parsers, ["a summary that does not count the rows is refused"]),
        ("TP: [084] the probe parser takes two verdicts or none",
         [("card_stress_lib.py", '    if (good is None) == (bad is None):', '    if False:')],
         plant_parsers, ["a log with two verdict lines is refused", "a log with no verdict line is refused"]),
        ("TP: [085] the probe parser takes a verdict that contradicts the rows",
         [("card_stress_lib.py", '    if ok != (n_red == 0):', '    if False:')],
         plant_parsers, ["a verdict that says ok over a red row"]),
        ("TP: [086] the probe parser ignores the exit status",
         [("card_stress_lib.py", '    _rc_agrees(rc, ok, "rate-probe")\n    notes', '    notes')],
         plant_parsers, ["a nonzero exit status, and of the sabotaged one with 0, are both refused"]),
        ("TP: [087] the probe parser takes a run that timed nothing",
         [("card_stress_lib.py", '    if n_timed == 0:', '    if False:')],
         plant_parsers, ["a run that refused every row, and so measured nothing, is refused"]),
        ("TP: [088] the probe parser takes a row of another tile",
         [("card_stress_lib.py", '        if t != tile:', '        if False:')],
         plant_parsers, ["a row for another tile than the header's is refused"]),
        ("TP: [089] the probe parser takes another image",
         [("card_stress_lib.py", '    if artifact is not None and (not on_device or dev.group(1) != artifact):', '    if False:')],
         plant_parsers, ["a probe asked to open an image that says it opened the software backend"]),
        ("TP: [090] the probe parser takes a device where software was asked",
         [("card_stress_lib.py", '    if artifact is None and on_device:', '    if False:')],
         plant_parsers, ["a probe asked to open an image that says it opened the software backend"]),
        ("TP: [091] the probe parser takes a red check without its clause",
         [("card_stress_lib.py", '            if (mt.group(4) == "red") != (mt.group(5) is not None):', '            if False:')],
         plant_parsers, ["a red check without its mismatch clause is refused"]),
        ("TP: [092] the probe parser does not count a failed timed call",
         [("card_stress_lib.py", 'why=mf.group(3).strip()[:300], check="red")\n            n_red += 1', 'why=mf.group(3).strip()[:300], check="red")\n            n_red += 0')],
         plant_parsers, ["a timed call that failed is a red row"]),
        ("TP: [093] the probe parser does not say the sabotage",
         [("card_stress_lib.py", '    if sab:\n        notes.append(', '    if False:\n        notes.append(')],
         plant_parsers, ["the tool's own negative control"]),
        ("TP: [094] the probe parser forgets the mismatch count",
         [("card_stress_lib.py", 'row.update(mismatched=int(mt.group(5)),', 'row.update(mismatched=0,')],
         plant_parsers, ["the tool's own negative control"]),
        ("TP: [095] the probe parser reads the header's seconds as zero",
         [("card_stress_lib.py", 'secs_row = float(head.group(2))', 'secs_row = 0.0')],
         plant_parsers, ["the header's seconds and tile are read"]),
        ("TP: [096] the probe parser names no backend",
         [("card_stress_lib.py", '"backend": dev.group(1) if on_device else "software"}', '"backend": "x"}')],
         plant_parsers, ["the header's seconds and tile are read"]),
        ("TP: [097] the probe parser records a refusal without its name",
         [("card_stress_lib.py", 'row.update(refused=mr.group(1),', 'row.update(refused="x",')],
         plant_parsers, ["a library without fp256 refuses the seven fp256 rows BY NAME"]),
        ("TP: [098] the probe parser counts a refusal as timed",
         [("card_stress_lib.py", 'why=mr.group(2).strip()[:300])\n            n_refused += 1', 'why=mr.group(2).strip()[:300])\n            n_timed += 1')],
         plant_parsers, ["a library without fp256 refuses the seven fp256 rows BY NAME"]),
        ("TP: [099] the stand-in drops a format",
         [("card_stress_standin.py", 'PROBE_FORMATS = ("fp32", "fp64", "fp128", "fp256")', 'PROBE_FORMATS = ("fp32", "fp64", "fp128")')],
         plant_parsers, ["the stand-in's grid is the library's"]),
        ("TP: [100] the stand-in's rates are all alike",
         [("card_stress_standin.py", 'return float(8_000_000 // (1 + PROBE_FORMATS.index(fmt)) + 100_000 * PROBE_OPS.index(op) + 1_000 * first)', 'return float(8_000_000)')],
         plant_parsers, ["their rates are the stand-in's own"]),
        # the driver (card_stress.py), in the dry run
        ("TP: [101] the quad's tile 1 alone is not run on tile 1",
         [("card_stress.py", '[("alone", [1] if img.tiles > 1 else [None])]', '[("alone", [None])]')],
         lambda env, src: scn_rate_probe(env, src), ["the quad has five probe legs"]),
        ("TP: [102] the quad's four tiles are not run together",
         [("card_stress.py", '        if img.tiles > 1:\n            phases.append(("together", list(range(1, img.tiles + 1))))', '        if False:\n            phases.append(("together", list(range(1, img.tiles + 1))))')],
         lambda env, src: scn_rate_probe(env, src), ["the quad has five probe legs"]),
        ("TP: [103] the together phase comes first",
         [("card_stress.py", '            phases.append(("together", list(range(1, img.tiles + 1))))', '            phases.insert(0, ("together", list(range(1, img.tiles + 1))))')],
         lambda env, src: scn_rate_probe(env, src), ["the quad's alone leg ends before its together legs start"]),
        ("TP: [104] a probe leg has a sweep",
         [("card_stress.py", 'rec = self.finish_leg("rate-probe", img, "probe", 1, None, tile,', 'rec = self.finish_leg("rate-probe", img, "probe", 1, {"item": "sqrt32-rne"}, tile,')],
         lambda env, src: scn_rate_probe(env, src), ["a probe leg is named rate-probe, has no sweep field"]),
        ("TP: [105] a probe leg names no phase",
         [("card_stress.py", ',\n                      post=(lambda v, phase=phase: v.extra.update(phase=phase)))', ')')],
         lambda env, src: scn_rate_probe(env, src), ["the quad has five probe legs"]),
        ("TP: [106] a probe process is handed no tile",
         [("card_stress.py", '{"CFT_XRT_TILES": str(tile)} if tile else {}', '{}')],
         lambda env, src: scn_rate_probe(env, src), ["the quad's together legs ran at once, one process a tile"]),
        ("TP: [107] the probe processes start one after another",
         [("card_stress.py", "            self.say(f\"rate-probe on {img.name}{' tile ' + str(tile) if tile else ''} ({phase}) starts\")", "            time.sleep(1.2)\n            self.say(f\"rate-probe on {img.name}{' tile ' + str(tile) if tile else ''} ({phase}) starts\")")],
         lambda env, src: scn_rate_probe(env, src), ["the quad's together legs ran at once, one process a tile"]),
        ("TP: [108] the probe event counts the phases as processes",
         [("card_stress.py", 'processes=len(done),', 'processes=len(phases),')],
         lambda env, src: scn_rate_probe(env, src), ["an event rate_probe says each image's processes"]),
        ("TP: [109] the flag is not recorded in run_start",
         [("card_stress.py", '                settings["rate_probe"] = {"seconds_a_row": self.probe_seconds}', '                pass')],
         lambda env, src: scn_rate_probe(env, src), ["the run_start records the flag's setting"]),
        ("TP: [110] the cycle gives the sweep all its minutes",
         [("card_stress.py", 'self.sweep_phase(img, sweep_min - probe_s / 60.0 if probe_s > 0 else sweep_min)', 'self.sweep_phase(img, sweep_min)')],
         lambda env, src: scn_rate_probe(env, src), ["the cycle gives the sweep the visit's minutes less the probe's"]),
        ("TP: [111] the stand-in's report counts a probe image's legs twice",
         [("card_stress_report.py", 'im["legs"] += 1', 'im["legs"] += 2')],
         lambda env, src: scn_rate_probe(env, src), ["the report reads the probe legs"]),
        ("TP: [112] the stand-in's probe rates are all alike (the dry run)",
         [("card_stress_standin.py", 'return float(8_000_000 // (1 + PROBE_FORMATS.index(fmt)) + 100_000 * PROBE_OPS.index(op) + 1_000 * first)', 'return float(8_000_000)')],
         lambda env, src: scn_rate_probe(env, src), ["a probe-only row (mul at fp128 on the quad) has the stand-in's own rates"]),
        ("TP: [113] the pipeline rows get the probe's alone figure on the quad",
         [("card_stress_report.py", 'phase = "together" if c["together"] else "alone"', 'phase = "alone"')],
         lambda env, src: scn_rate_probe(env, src), ["have their card-alone rate and ratio"]),
        ("TP: [114] the argument checks accept seconds without the flag",
         [("card_stress.py", '    if a.rate_probe_seconds is not None and not a.rate_probe:', '    if False:')],
         lambda env, src: scn_rate_probe(env, src), ["is refused before anything starts"]),
        ("TP: [115] the argument checks accept any seconds",
         [("card_stress.py", '    if a.rate_probe_seconds is not None and not (0 < a.rate_probe_seconds <= PROBE_SECONDS_MAX):', '    if False:')],
         lambda env, src: scn_rate_probe(env, src), ["is refused before anything starts"]),
        ("TP: [116] the longest time a row is five seconds",
         [("card_stress.py", 'PROBE_SECONDS_MAX = 2.5', 'PROBE_SECONDS_MAX = 5.0')],
         lambda env, src: scn_rate_probe(env, src), ["is refused before anything starts"]),
        ("TP: [117] the flag off still records the setting",
         [("card_stress.py", '            if self.probing:\n                settings["rate_probe"] =', '            if True:\n                settings["rate_probe"] =')],
         lambda env, src: scn_rate_probe_off(env, src), ["without the flag the run exits 0 and there is no probe leg"]),
        ("TP: [118] the flag off still writes the setting to settings.json",
         [("card_stress.py", '"mpfr_prefix", "rate_probe", "rate_probe_seconds"}', '"mpfr_prefix"}')],
         lambda env, src: scn_rate_probe_off(env, src), ["without the flag the run exits 0 and there is no probe leg"]),
        ("TP: [119] the flag off still counts a probe as a slice",
         [("card_stress_report.py", 'sviews = [v for v in views if v["kind"] == "sweep"]', 'sviews = [v for v in views if v["kind"] in ("sweep", "probe")]')],
         lambda env, src: scn_rate_probe_off(env, src), ["the report's sweep section, and its skipped legs, are the same with the probe and without it"]),
        ("TP: [120] a probe leg is recorded as a sweep slice, which the coverage counts",
         [("card_stress.py", 'rec = self.finish_leg("rate-probe", img, "probe", 1, None, tile,', 'rec = self.finish_leg("rate-probe", img, "sweep", 1, {"item": "sqrt32-rne", "lo": 0, "hi": 1048576}, tile,')],
         lambda env, src: scn_rate_probe_off(env, src), ["a run with probe legs has exactly the coverage of the same run without them"]),
        ("TP: [121] a red check is not a failing leg",
         [("card_stress.py", 'post=(lambda v, phase=phase: v.extra.update(phase=phase)))', 'post=(lambda v, phase=phase: (v.extra.update(phase=phase), setattr(v, "ok", True))))')],
         lambda env, src: scn_rate_probe_failures(env, src), ["a check red on the quad's first process is a failing leg"]),
        ("TP: [122] the stand-in's sabotage is not red",
         [("card_stress_standin.py", 'out(line + " check=red mismatched=1 flags_device=0x00 flags_software=0x00")', 'out(line + " check=ok")')],
         lambda env, src: scn_rate_probe_failures(env, src), ["a check red on the quad's first process is a failing leg"]),
        ("TP: [123] the stand-in refuses no format",
         [("card_stress_standin.py", '                if fmt == nofmt:', '                if False:')],
         lambda env, src: scn_rate_probe_failures(env, src), ["a check red on the quad's first process is a failing leg"]),
        ("TP: [124] the stand-in's software fallback is a device",
         [("card_stress_standin.py", "out(f\"rate-probe: backend {'software' if do == 'software' else 'DEVICE ' + art}\")", "out(f\"rate-probe: backend DEVICE {art}\")")],
         lambda env, src: scn_rate_probe_failures(env, src), ["a probe that opened the software backend where the card was asked for is a parse_error"]),
        ("TP: [125] a probe that finds the card gone is a skipped leg",
         [("card_stress.py", 'rec = self.finish_leg("rate-probe", img, "probe", 1, None, tile, res, None, base, logpath, None, cmd, None)\n            recs.append(rec)', 'rec = self.finish_leg("rate-probe", img, "probe", 1, None, tile, res, None, base, logpath, None, cmd, None)\n            recs.append(rec)\n            if rec["status"] == "no_device":\n                self.skipped("rate-probe", img, "no device", kind="probe")')],
         lambda env, src: scn_rate_probe_failures(env, src), ["and no probe leg is ever a skipped leg, whatever happened to it"]),
        ("TP: [126] every visit probes",
         [("card_stress.py", '        if img.name in self.probed:\n            return 0.0\n        self.probed.add(img.name)', '        if False:\n            return 0.0\n        self.probed.add(img.name)')],
         lambda env, src: scn_rate_probe_once(env, src), ["a run of many cycles probes each image once"]),
        ("TP: [127] a resumed run does not probe",
         [("card_stress.py", '        if img.name in self.probed:\n            return 0.0', '        if img.name in self.probed or self.visits.get(img.name, 0) > 1:\n            return 0.0')],
         lambda env, src: scn_rate_probe_once(env, src), ["a resumed run is a new process, a night"]),
        ("TP: [128] the deadline's estimate is not asked",
         [("card_stress.py", '        if self.deadline is not None and time.time() + est > self.deadline + self.a.deadline_grace:', '        if False:')],
         lambda env, src: scn_rate_probe_deadline(env, src), ["with 12 s to the deadline and an estimate of 73 s the probe is not run"]),
        ("TP: [129] a probe past the deadline is a skipped leg",
         [("card_stress.py", '            self.event("rate_probe_not_run", f"{img.name}: its estimate', '            self.skipped("rate-probe", img, "late", kind="probe")\n            self.event("rate_probe_not_run", f"{img.name}: its estimate')],
         lambda env, src: scn_rate_probe_deadline(env, src), ["with 12 s to the deadline and an estimate of 73 s the probe is not run"]),
        ("TP: [130] the flag off still builds the tool",
         [("card_stress.py", '+ (["rate-probe"] if self.probing else [])', '+ ["rate-probe"]')],
         lambda env, src: scn_buildreal(env, src), ["without --rate-probe the make names no rate-probe"]),
        ("TP: [131] the build does not hold the probe to XRT",
         [("card_stress.py", '            exes.append("rate-probe")', '            pass')],
         lambda env, src: scn_buildreal(env, src), ["with --rate-probe the real make also makes rate-probe"]),
        # the tool (host/tools/rate_probe.c and its Makefile rule), built and run on the software backend: POSIX
        ("TP: [132] the tool's check is always ok",
         [("rate_probe.c", '            if (same) {', '            if (same || 1) {')],
         lambda env, src: group_probe_tool(env, src), ["under CFT_RATE_PROBE_SABOTAGE=1 (a data bit flipped) the check goes red"]),
        ("TP: [133] the tool does not compare the flags",
         [("rate_probe.c", '            same = eq == N && fd == fs;', '            same = eq == N;')],
         lambda env, src: group_probe_tool(env, src), ["under =2 (a flag bit flipped) it goes red"]),
        ("TP: [134] the tool's sabotage 1 flips nothing",
         [("rate_probe.c", '                d[0] ^= 1;', '                d[0] ^= 0;')],
         lambda env, src: group_probe_tool(env, src), ["under CFT_RATE_PROBE_SABOTAGE=1 (a data bit flipped) the check goes red"]),
        ("TP: [135] the tool's sabotage 2 flips nothing",
         [("rate_probe.c", '                fd ^= 1;', '                fd ^= 0;')],
         lambda env, src: group_probe_tool(env, src), ["under =2 (a flag bit flipped) it goes red"]),
        ("TP: [136] any value of the sabotage variable is a mode",
         [("rate_probe.c", '!strcmp(getenv("CFT_RATE_PROBE_SABOTAGE"), "2") ? 2 : 0) : 0;', '!strcmp(getenv("CFT_RATE_PROBE_SABOTAGE"), "2") ? 2 : 2) : 0;')],
         lambda env, src: group_probe_tool(env, src), ["a value of the variable that is neither mode flips nothing"]),
        ("TP: [137] the tool does not exit 1 on a red check",
         [("rate_probe.c", '    return red ? 1 : 0;', '    return 0;')],
         lambda env, src: group_probe_tool(env, src), ["under CFT_RATE_PROBE_SABOTAGE=1 (a data bit flipped) the check goes red"]),
        ("TP: [138] the tool times a row the device cannot run",
         [("rate_probe.c", 'if (st != CFT_OK) {                         /* the device cannot run it', 'if (0) {                         /* the device cannot run it')],
         lambda env, src: group_probe_tool(env, src), ["against a library with no fp256"]),
        ("TP: [139] the tool's rate is calls a second",
         [("rate_probe.c", '(double)calls * N / (t1 - t0));', '(double)calls / (t1 - t0));')],
         lambda env, src: group_probe_tool(env, src), ["on the software backend every one of its 28 rows is checked and timed"]),
        ("TP: [140] the tool takes no arguments",
         [("rate_probe.c", '    if (argc != 3) {', '    if (argc < 0) {')],
         lambda env, src: group_probe_tool(env, src), ["no arguments is refused (exit 2)"]),
        ("TP: [141] the tool takes any seconds",
         [("rate_probe.c", '    if (!(secs > 0.0) || secs > 600.0) {', '    if (0) {')],
         lambda env, src: group_probe_tool(env, src), ["- 0 is refused (exit 2)"]),
        ("TP: [142] the software backend is on all tiles",
         [("rate_probe.c", ': "none");', ': "all");')],
         lambda env, src: group_probe_tool(env, src), ["the software backend has no tiles"]),
        ("TP: [143] the tool has an unused variable",
         [("rate_probe.c", 'int fi, op, rows = 0, timed = 0, refused = 0, red = 0, sabotage;', 'int fi, op, rows = 0, timed = 0, refused = 0, red = 0, sabotage, unused_x;')],
         lambda env, src: group_probe_tool(env, src), ["it compiles with -Wall -Wextra -Wpedantic -Wshadow -Werror against the library"]),
        ("TP: [144] the Makefile's rule has no source",
         [("Makefile", 'rate-probe$(EXE): tools/rate_probe.c libcft.a', 'rate-probe$(EXE): tools/rate_probe_x.c libcft.a')],
         lambda env, src: group_probe_tool(env, src), ["host/Makefile's own rule makes it, with no warning"]),
        ("TP: [145] the tool is in all",
         [("Makefile", 'all: libcft.a $(SHLIB) $(TOOLS) $(EXAMPLES)', 'all: libcft.a $(SHLIB) $(TOOLS) $(EXAMPLES) rate-probe$(EXE)')],
         lambda env, src: group_probe_tool(env, src), ["host/Makefile's own rule makes it, with no warning"]),
        ("TP: [146] the progress fixture's rows are all short",
         [("test_card_stress_progress.py", '        tile = None if single else 1 + j % 4', '        tile = None if single else 1 + j % 2')],
         plant_progress, ["the fixture has a row longer than the reducer's 420-character line"]),
        ("TP: [147] the progress fixture's slices all run alike",
         [("test_card_stress_progress.py", 'cases, dur = 1000 * (30 + 11 * night + 4 * j), RT_DURS[(night + j) % len(RT_DURS)]', 'cases, dur = 1000, 2.0')],
         plant_progress, ["the fixture's night 1 row has five slices and a median, a least and a most that are three figures"]),
        ("TP: [148] the guard does not know the probe tool",
         [("card_stress.py", '                "run-c5-soak.sh", "rate-probe") + SOAK_TOOLS', '                "run-c5-soak.sh") + SOAK_TOOLS')],
         lambda env, src: group_commands(src), ["guard rules: rate-probe"]),
        # -- parcel PD (2026-10-29): the page's glance and its folds (hw/test_card_stress_progress.py, group_glance: each data file's glance held to the file;
        # CARD_STRESS_PLANT='PD: ' runs just these)
        ("PD: [001] a glance figure is read from the wrong night",
         [("nightly.html", "var nn = d.nights[N - 1], dis = T.disagreements;", "var nn = d.nights[N - 2] || d.nights[N - 1], dis = T.disagreements;")],
         plant_progress, ["glance, three nights: it comes first, and its health line states the file's newest night"]),
        ("PD: [002] the health line is clean while the file holds a disagreement",
         [("nightly.html", "var nn = d.nights[N - 1], dis = T.disagreements;", "var nn = d.nights[N - 1], dis = 0;")],
         plant_progress, ["glance, a disagreement: it comes first, and its health line states"]),
        ("PD: [003] a fold's summary counts the earlier trees' items as the current trees'",
         [("nightly.html", "cur.forEach(function (c) { nCur += c.total.items; nCurDone += c.total.complete; });",
           "d.now.classes.forEach(function (c) { nCur += c.total.items; nCurDone += c.total.complete; });")],
         plant_progress, ["is a fold, closed, whose summary counts what the file holds"]),
        ("PD: [004] the ESTIMATE label is dropped from a group's finish",
         [("nightly.html", 'return [h("span", { "class": "est", text: "ESTIMATE" }), " by " + (e.date || "-")', 'return [" by " + (e.date || "-")')],
         plant_progress, ["the items complete and the finish, an ESTIMATE, the latest of the open items' - are the file's"]),
        ("PD: [005] a fold is open by default",
         [("nightly.html", 'return h("details", { id: id, "class": "fold" }, h("summary", { text: summary }), body);',
           'return h("details", { id: id, "class": "fold", open: "" }, h("summary", { text: summary }), body);')],
         plant_progress, ["is a fold, closed, whose summary counts what the file holds"]),
        ("PD: [006] How fast says nothing when no night has rows",
         [("nightly.html", 'if (!night) return block(h("p", { "class": "small dim", text: "No night in this data file has a rate row yet: a row needs a passing exhaustive or hard slice on a tile of the card." }));',
           "if (!night) return block();")],
         plant_progress, ["a file whose nights have no rows and a file with no rates each say so in How fast",
                          "How fast names the newest night with rows, or says there is none"]),
        ("PD: [007] How fast says nothing for a file without rates",
         [("nightly.html", 'if (R === undefined) return block(h("p", { "class": "small dim", text: "This data file holds no rates: the tools that made it did not write them." }));',
           "if (R === undefined) return block();")],
         plant_progress, ["a file whose nights have no rows and a file with no rates each say so in How fast",
                          "How fast names the newest night with rows, or says there is none"]),
        ("PD: [008] the glance does not say what the probe did",
         [("nightly.html", 'h("p", { "class": "small dim probe", text: probeSay }),', "null,")],
         plant_progress, ["and says what the probe did"]),
        ("PD: [009] a group's finish is its first open item's estimate, not the latest",
         [("nightly.html", "else if (!last || r.estimate.nights_left > last.estimate.nights_left) last = r;", "else if (!last) last = r;")],
         plant_progress, ["glance, the estimates spread, the latest not the first: each current class's line and rows"]),
        ("PD: [010] the health word does not read the newest night's legs",
         [("nightly.html", "var bad = dis > 0 || badLegs.length > 0,", "var bad = dis > 0,")],
         plant_progress, ["glance, failed and timed-out legs on the newest night: it comes first, and its health line"]),
        ("PD: [011] a group's finish reads every open item of its class",
         [("nightly.html", "return !r.complete && (g === null || r.group === g); }), last = null, none = 0;", "return !r.complete; }), last = null, none = 0;")],
         plant_progress, ["each current class's line and rows"]),
        ("PD: [012] the glance leaves the disagreements' list out",
         [("nightly.html", 'T.disagreement_list && T.disagreement_list.length ? h("p", { "class": "small dislist" },', 'false ? h("p", { "class": "small dislist" },')],
         plant_progress, ["glance, a disagreement: it comes first, and its health line"]),
        ("PD: [013] the health line never calls the newest night stale",
         [("nightly.html", "stale = age !== null && age > 3 * 86400;", "stale = false;")],
         plant_progress, ["glance, wide items, five days on: it comes first, and its health line"]),
        # send-back 1 (2026-10-29): the rule c41609a9 shipped, which says the shown night ran no probe whenever a later night ran one
        ("PD: [014] How fast takes the newest probe for the shown night's",
         [("nightly.html", ': night.probe ? "Card alone: night "', ': probed === night ? "Card alone: night "')],
         plant_progress, ["glance, the probe on two nights, rows on the first only: How fast names the newest night with rows"]),
        # -- parcel M4X2 (2026-11-09): the routine items (CARD_STRESS_PLANT='M4X2: ' runs just these). Each puts one defect back; the scenario written for it must go red at the check named.
        ("M4X2: a routine item is in group base or wide, not routine",
         [("card_stress_lib.py", '        return ROUTINE_TOOL if self.tool == ROUTINE_TOOL else ("wide" if self.mpfr else "base")', '        return "wide" if self.mpfr else "base"')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: each item runs routine-sweep's"]),
        ("M4X2: the routine items are left out of the catalog",
         [("card_stress_lib.py", "        items += routine_items()\n", "        pass\n")],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: the 21 routine items"]),
        ("M4X2: exp's digest in the table is not the tool's",
         [("card_stress_lib.py", '    "exp": "043b3bb5", "exp2": "ce1e05a9", "expm1": "e63ada45", "log": "e84c29cb"', '    "exp": "043b3bb4", "exp2": "ce1e05a9", "expm1": "e63ada45", "log": "e84c29cb"')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_DIGESTS is the real tool's `list`"]),
        ("M4CAT: atan's digest in the table is not the tool's",
         [("card_stress_lib.py", '"atan": "d22abd22", "asin"', '"atan": "d22abd23", "asin"')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_DIGESTS is the real tool's `list`"]),
        ("M4CAT: atan2 is missing from the table",
         [("card_stress_lib.py", '"acos": "2f8ca421", "atan2": "a86a60d8",', '"acos": "2f8ca421",')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_DIGESTS holds atan2"]),
        ("M4CAT: the table has asin and acos in another order",
         [("card_stress_lib.py", '"asin": "005fc862", "acos": "2f8ca421"', '"acos": "2f8ca421", "asin": "005fc862"')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_DIGESTS is the real tool's `list`"]),
        ("M4X2: a routine claim says 'under' an attribute",
         [("card_stress_lib.py", '    tail = (f", each of the five attributes: an unmarked', '    tail = (f", under each of the five attributes: an unmarked')],       # re-anchored by parcel M3X2: the same defect in the claim's new text
         lambda env, src: routine_catalog_checks(src), ["routine catalog: each of the twelve claims"]),
        ("M4X2: an atan2 claim forgets that it is not the whole space of pairs",
         [("card_stress_lib.py", '                 f"not the whole space of (y, x) pairs")', '                 f"")')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: an atan2 claim says"]),
        ("M4X2: the marks parser does not count the MARK lines",
         [("card_stress_lib.py", "    if len(named) != min(total, ROUTINE_SHOW):", "    if False:")],
         lambda env, src: routine_parser_checks(src), ["routine marks damage: a MARK line gone", "routine marks damage: seventeen MARK lines"]),
        ("M4X2: the marks parser lets the attributes not sum to the total",
         [("card_stress_lib.py", "    if sum(n for n in by_attr.values() if n is not None) != total:", "    if False:")],
         lambda env, src: routine_parser_checks(src), ["routine marks damage: a total that is not the sum"]),
        ("M4X2: the marks parser lets an attribute that did not run have a number",
         [("card_stress_lib.py", "    if ran != want_ran:", "    if False:")],
         lambda env, src: routine_parser_checks(src), ["routine marks damage: a dash under all", "routine marks damage: a number where one attribute"]),
        ("M4X2: the marks parser lets the WRONG lines disagree with the count",
         [("card_stress_lib.py", '        if sum(n["wrong"] for n in named) != wrong:', "        if False:")],
         lambda env, src: routine_parser_checks(src), ["routine marks damage: a WRONG line"]),
        ("M4X2: the marks parser lets a MARK line be of an attribute whose count it exceeds",
         [("card_stress_lib.py", "            if k != by_attr[a]:", "            if False:")],
         lambda env, src: routine_parser_checks(src), ["routine marks damage: the MARK lines of another attribute"]),
        ("M4X2: the routine slice's parser does not read the marks",
         [("card_stress_lib.py", "    r = parse_routine_marks(text, op, verdict_mode)\n    v.counts.update(",
           '    r = {"by_attr": {}, "marked": 0, "off_list": 0, "wrong": 0, "named": [], "not_named": 0, "rule": None, "times": None}\n    v.counts.update(')],
         lambda env, src: routine_parser_checks(src), ["routine slice damage: a damaged marks line"]),
        ("M4X2: an off-list mark or a wrong guess fails the slice",
         [("card_stress_lib.py", '    v.counts.update(marked=r["marked"], off_list=r["off_list"], guesses_wrong=r["wrong"])\n',
           '    v.counts.update(marked=r["marked"], off_list=r["off_list"], guesses_wrong=r["wrong"])\n    if r["off_list"] or r["wrong"]:\n        v.ok = False\n')],
         lambda env, src: routine_parser_checks(src), ["routine: an off-list mark and a wrong guess leave the verdict ok"]),
        ("M4X2: the stand-in prints every attribute's image line under one attribute",
         [("card_stress_standin.py", "    for a in attrs:\n        ninsn, nwords = (ROUTINE_POW_SIZES", "    for a in ROUTINE_ATTRS:\n        ninsn, nwords = (ROUTINE_POW_SIZES")],       # re-anchored by parcel M3X2: the same defect
         lambda env, src: routine_parser_checks(src), ["routine stand-in: under one attribute (rtz)"]),
        ("M4X2: the stand-in's smoke marks are not the real tool's",
         [("card_stress_standin.py", '("rup", 0x3f800001))', '("rup", 0x3f800002))')],
         lambda env, src: routine_parser_checks(src), ["routine stand-in: for the box's slice"]),
        ("M4X2: --sweep-chunk gives a routine slice a -cN tool",
         [("card_stress.py", '        if it.tool == L.ROUTINE_TOOL:\n            return os.path.join(self.root, "host", "routine-sweep")', '        if False:\n            return os.path.join(self.root, "host", "routine-sweep")')],
         lambda env, src: routine_driver_checks(env, src), ["routine plan: under --sweep-chunk"]),
        ("M4X2: a routine slice's record does not say its group",
         [("card_stress.py", '                if it.tool == L.ROUTINE_TOOL:\n                    job["sweep"]["group"] = it.group', '                if False:\n                    job["sweep"]["group"] = it.group')],
         lambda env, src: routine_driver_checks(env, src), ["routine plan: the first slice"]),
        ("M4X2: the guard does not know routine-sweep",
         [("card_stress.py", '"clause5_soak", "routine-sweep", "routine_sweep")', '"clause5_soak")'),
          ("card_stress.py", 'b.startswith(("divsqrt-soak", "clause5-soak", "routine-sweep"))', 'b.startswith(("divsqrt-soak", "clause5-soak"))')],
         lambda env, src: routine_driver_checks(env, src), ["routine guard:"]),
        ("M4X2: a routine slice is parsed by the soak's parser alone (the marks are not read)",
         [("card_stress.py", "            if it.tool == L.ROUTINE_TOOL:\n                # the soak's verdict, then the marks", "            if False:\n                # the soak's verdict, then the marks")],
         lambda env, src: scn_routine_items(env, src), ["routine items: every routine slice's record carries the marks"]),
        ("M4X2: a routine job is not handed the images directory",
         [("card_stress.py", '                env["CFT_SWEEP_IMAGES"] = self.routine_images or ""', "                pass")],
         lambda env, src: scn_routine_items(env, src), ["routine items: a routine job was handed CFT_SWEEP_IMAGES"]),
        ("M4X2: a routine item named without --mpfr-prefix is refused as a wide item",
         [("card_stress.py", "            if it.tool == L.ROUTINE_TOOL:      # parcel M4X2: routine-sweep links", "            if False:      # parcel M4X2: routine-sweep links")],
         lambda env, src: scn_routine_items(env, src), ["routine refused:"]),
        ("M4X2: the reducer writes no state by group for a class with a routine row",
         [("card_stress_progress.py", '            elif any(e["group"] == "routine" for e in seen):', "            elif False:")],
         lambda env, src: scn_routine_items(env, src), ["routine items: with the flag turned off in a copy, the reducer reads"]),
        ("M4X2: routine-sweep is not a make target",
         [("card_stress.py", '(["routine-sweep"] if self.mpfr_prefix else [])', "[]")],
         lambda env, src: scn_routine_build(env, src), ["routine build A: with --mpfr-prefix routine-sweep is the LAST make target"]),
        ("M4X2: routine-sweep is not held to ldd",
         [("card_stress.py", '        if self.mpfr_prefix:\n            exes.append("routine-sweep")', '        if False:\n            exes.append("routine-sweep")')],
         lambda env, src: scn_routine_build(env, src), ["routine build A: the xrt step holds routine-sweep"]),
        ("M4X2: the build step does not hold the manifest's digests to the table",
         [("card_stress.py", "                    if got.get(name) != want:", "                    if False:")],
         lambda env, src: scn_routine_build(env, src), ["routine build red: a moved fragment", "routine build red: a routine whose digest line"]),
        ("M4X2: the build step does not hold the manifest's commit to HEAD",
         [("card_stress.py", "                if len(com) != 1 or (self.head and com[0] != self.head):", "                if False:")],
         lambda env, src: scn_routine_build(env, src), ["routine build red: a manifest made from another commit"]),
        ("M4X2: the build step does not read the smoke job's marks",
         [("card_stress.py", '            if r["by_attr"] != ROUTINE_ORACLE_MARKS or (r["marked"], r["off_list"], r["wrong"]) != (3, 0, 0):', "            if False:")],
         lambda env, src: scn_routine_build(env, src), ["routine build red: marks that are not the smoke's"]),
        ("M4X2: the build step does not hold the routine tool's MPFR to the pin",
         [("card_stress.py", '        if seen.strip() != (self.mpfr_pin or "").strip():', "        if False:")],
         lambda env, src: scn_routine_build(env, src), ["routine build red: an oracle line naming MPFR 4.1.0"]),
        ("M4X2: routine-sweep is not relinked every time under MPFR=1",
         [("Makefile", "libcft.a $(SOAK_MPFR_DEPS)\n\t$(CC) $(CSTD) $(CFLAGS) $(WARN) $(INC)$(if $(MPFR_PREFIX), -I$(MPFR_PREFIX)/include) -fno-math-errno \\\n\t  tools/routine_sweep.c",
           "libcft.a\n\t$(CC) $(CSTD) $(CFLAGS) $(WARN) $(INC)$(if $(MPFR_PREFIX), -I$(MPFR_PREFIX)/include) -fno-math-errno \\\n\t  tools/routine_sweep.c")],
         lambda env, src: routine_makefile_checks(src), ["routine makefile: under MPFR=1"]),
        ("M4X2: a routine op word is not a tile op to the figure extracts",
         [("figure_extracts.py", "    return op in STRESS_TILE_OPS or (isinstance(op, str) and ROUTINE_OP_RE.match(op) is not None)", "    return op in STRESS_TILE_OPS")],
         lambda env, src: routine_fe_checks(src), ["routine figure_extracts: the rule", "routine figure_extracts: the reach check"]),
        ("M4X2: the figure extracts' tile ops leave out the routine ops a run served",
         [("figure_extracts.py", " + sorted(op for op in served_ops if op not in STRESS_TILE_OPS and is_tile_op(op))", "")],
         lambda env, src: routine_fe_checks(src), ["routine figure_extracts: tile_ops_served"]),
        ("M4X2: the report puts a routine item in the wide group",
         [("card_stress_report.py", "ITEM_GROUP = {n: it.group for n, it in _CATALOG.items()}", 'ITEM_GROUP = {n: ("wide" if it.mpfr else "base") for n, it in _CATALOG.items()}')],
         plant_report, ["routine: the item is counted over 2^32 encodings in group routine"]),
        ("M4X2: the report forgets the group an unnamed item's records carry",
         [("card_stress_report.py", '    return ITEM_GROUP.get(item) or (g if g in GROUPS else None) or "base"', '    return ITEM_GROUP.get(item) or "base"')],
         plant_report, ["routine: an item the catalog does not name takes its records' group"]),
        ("M4X2: the report's routine block leaves out the lanes that were off the list or wrong",
         [("card_stress_report.py", '            if isinstance(n, dict) and (n.get("off_list") or n.get("wrong")):', "            if False:")],
         plant_report, ["routine: the named lanes are every one"]),
        ("M4X2: the rates count a routine slice as a rate",
         [("card_stress_report.py", '    if item and _group_of(item, sw) == "routine":\n        return "routine", None', '    if False:\n        return "routine", None')],
         plant_report, ["routine: the rates leave the three slices out"]),
        ("M4X2: the report prints the group lines for the wide group alone",
         [("card_stress_report.py", '    if not (isinstance(groups, list) and any(g.get("group") != "base" for g in groups)):', '    if not (isinstance(groups, list) and any(g.get("group") == "wide" for g in groups)):')],
         plant_report, ["routine: the text has a line for the group"]),
        ("M4X2: the page's glance has no row for the routine group",
         [("nightly.html", '      if (rt) rows = [baseRow,', '      if (false) rows = [baseRow,')],
         plant_progress, ["routine page: at a glance"]),
        ("M4X2: the page lists no routine group in the item list",
         [("nightly.html", "      if (rout) items = [wide ? items :", "      if (false) items = [wide ? items :")],
         plant_progress, ["routine page: the item list names the routine group", "routine page: the base items are listed before the routine heading"]),
        ("M4X2: the page's chart has no line for the routine group",
         [("nightly.html", "        if (rout && !wide) {", "        if (false) {")],
         plant_progress, ["routine page: the chart has a line for the routine group"]),
        ("M4X2: the page's earlier trees say nothing of the routine group",
         [("nightly.html", '        if (rout) core = (wide ? core + "; " :', '        if (false) core = (wide ? core + "; " :')],
         plant_progress, ["routine page: an earlier tree"]),
        ("M4X2: the page's legend does not mention the routine group's line",
         [("nightly.html", '(d.now.classes.some(function (c) { return group(c, "routine"); }) ? " A class with routine items', '(false ? " A class with routine items')],
         plant_progress, ["routine page: the chart's legend"]),
        ("M4X2: the page lists the wide items inside the base group again",
         [("nightly.html", '      function part(isWide) { return pick(isWide ? "wide" : "base"); }', '      function part(isWide) { return pick("base"); }')],
         plant_progress, ["routine page: a class with all three groups", "wide page:"]),
        # -- parcel M3X2 (2026-11-24): the pow family's items, the exact line, the n-keyed rows (CARD_STRESS_PLANT='M3X2: ' runs just these)
        ("M3X2: pow's digest in the table is not the tool's",
         [("card_stress_lib.py", '    "pow": "7043fd38", "powr": "8aefb175",', '    "pow": "7043fd39", "powr": "8aefb175",')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_DIGESTS is the real tool's `list` at parcel M3X2"]),
        ("M3X2: the pow items' x are not the study's order",
         [("card_stress_lib.py", "    (0x3f000000, \"0.5\"), (0x3f7fffff, \"1 - 2^-24, the float below 1\"), (0x3f800001, \"1 + 2^-23, one ulp above 1\"), (0x3fc00000, \"1.5\"),",
           "    (0x3f7fffff, \"1 - 2^-24, the float below 1\"), (0x3f000000, \"0.5\"), (0x3f800001, \"1 + 2^-23, one ulp above 1\"), (0x3fc00000, \"1.5\"),")],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: POW_X and POW_Y are the study's"]),
        ("M3X2: a pow claim forgets that it is not the whole space of pairs",
         [("card_stress_lib.py", '                 f"not the whole space of (x, y) pairs")\n    elif fixed[0] == "y":', '                 f"")\n    elif fixed[0] == "y":')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: a pow or powr claim says"]),
        # -- parcel M3Q (2026-12-02): whose timeout a routine slice's was, the retry at half the size down to the floor, the quarantine only at the floor; CARD_STRESS_PLANT='M3Q: ' runs just these
        ("M3Q: a slice that ran out of time in the oracle is counted as the card's failure to answer",
         [("card_stress.py", '(r.get("attribution") or {}).get("by") != "oracle"]', 'True]')],
         lambda env, src: scn_m3q_oracle(env, src), ["M3Q oracle timeout: neither counts toward the card's streak"]),
        ("M3Q: a device call stuck for a minute is called the oracle's",
         [("card_stress_lib.py", 'if m.group(1) == "in a device call" and info["phase_s"] > stale_s:', "if False:")],
         lambda env, src: m3q_attribution_checks(src), ["M3Q attribution: a stop line in a device call that has lasted 90 s"]),
        ("M3Q: a progress line of any age is believed (a stall before the stop reads as the oracle's)",
         [("card_stress_lib.py", 'if info["age_s"] > stale_s:', "if False:")],
         lambda env, src: m3q_attribution_checks(src), ["M3Q attribution: a progress line 420 s before the stop"]),
        ("M3Q: the retry is the size that timed out, not half of it",
         [("card_stress.py", "max(L.RETRY_FLOOR, size // 2 // L.ATOM * L.ATOM)", "max(L.RETRY_FLOOR, size)")],
         lambda env, src: m3q_planner_checks(env, src), ["M3Q retry: the cap on a slice over it is half"]),
        ("M3Q: the halving has no floor",
         [("card_stress.py", "max(L.RETRY_FLOOR, size // 2 // L.ATOM * L.ATOM)", "max(L.ATOM, size // 2 // L.ATOM * L.ATOM)")],
         lambda env, src: m3q_planner_checks(env, src), ["M3Q retry: from 128 x 2^20 each failure halves the slice down to the floor"]),
        ("M3Q: a timeout above the floor counts toward the quarantine",
         [("card_stress.py", "        if not L.counts_toward_quarantine(tool, status, size):\n            return False\n", "        if False:\n            return False\n")],
         lambda env, src: m3q_planner_checks(env, src), ["M3Q retry: a routine slice that timed out is not counted toward the quarantine above the floor"]),
        ("M3Q: a resume counts the timeouts as before and rebuilds no cap",
         [("card_stress.py", '                        self.slice_failed(sw["item"], sw.get("tool"), int(sw["lo"]), int(sw["hi"]), r["status"])\n',
           '                        k = (sw["item"], int(sw["lo"]), int(sw["hi"]))\n                        self.fail_slices[k] = self.fail_slices.get(k, 0) + 1\n')],
         lambda env, src: m3q_planner_checks(env, src), ["M3Q resume: two timeouts of 97 x 2^20 at the same lo leave no quarantine"]),
        ("M3Q: the planner does not cut a slice over a range that timed out",
         [("card_stress.py", "units = self.retry_cap(it.name, lo, units)", "units = units")],
         lambda env, src: m3q_planner_checks(env, src), ["M3Q resume: the planner's next slice of that item starts past the quarantined floor-sized range"]),
        ("M3Q: status.txt's sweep line does not count the quarantined ranges",
         [("card_stress.py", "quarantined ranges {nq} in {nqi} item(s);", "quarantined ranges 0 in 0 item(s);")],
         lambda env, src: scn_m3q_floor(env, src), ["M3Q floor: status.txt's sweep line counts it"]),
        ("M3Q: the report names no quarantined range",
         [("card_stress_report.py", '"timeouts": timeouts, "quarantined": _quarantined(objs, intervals),', '"timeouts": timeouts, "quarantined": [],')],
         lambda env, src: scn_m3q_floor(env, src), ["M3Q report: the quarantined range is named"]),
        ("M3Q: the report counts every timeout as unknown",
         [("card_stress_report.py", 'by = a.get("by") if isinstance(a, dict) else None', "by = None")],
         lambda env, src: scn_m3q_floor(env, src), ["M3Q report: the timeouts are counted by whose they were"]),
        ("M3Q: a CFT_SWEEP_STALL in the driver's environment reaches a routine job",
         [("card_stress.py", 'proc, logf, full = self.spawn(argv, env, logpath, self.root, job["timeout"], drop=SWEEP_JOB_DROPS)', 'proc, logf, full = self.spawn(argv, env, logpath, self.root, job["timeout"])')],
         lambda env, src: m3q_stall_drop_checks(env, src), ["M3Q stall drop: with CFT_SWEEP_STALL=oracle:600"]),
        ("M3Q: a CFT_SWEEP_TERM_HOLD in the driver's environment reaches a sweep job",
         [("card_stress.py", 'SWEEP_JOB_DROPS = ("CFT_SWEEP_STALL", "CFT_SWEEP_TERM_HOLD")', 'SWEEP_JOB_DROPS = ("CFT_SWEEP_STALL",)')],
         lambda env, src: m3q_term_hold_drop_checks(env, src), ["M3Q term hold drop: with CFT_SWEEP_TERM_HOLD=3"]),
        ("M3Q: the build step's tool runs are handed a CFT_SWEEP_STALL from the driver's environment",
         [("card_stress.py", "if k2 not in HOST_JOB_DROPS + SWEEP_JOB_DROPS}", "if k2 not in HOST_JOB_DROPS}")],
         lambda env, src: scn_routine_build(env, src), ["routine build stall: with CFT_SWEEP_STALL=oracle:600"]),
        ("M3Q: the report decides `released` by the set of statuses, not by the driver's rule",
         [("card_stress_report.py", '"released": counting < (n if n else 2)})',
           '"released": {st for _t, st in fails.get((item, lo, hi), [])} == {"timeout"} and hi - lo > 4 * (1 << 20)})')],
         lambda env, src: m3q_released_checks(env, src), ["M3Q released: exactly two lines say RELEASED"]),
        ("M3Q: the report holds a range the floor rule released as still quarantined",
         [("card_stress_report.py", '"released": counting < (n if n else 2)})', '"released": False})')],
         lambda env, src: m3q_released_checks(env, src), ["M3Q released: the header counts four quarantined ranges"]),
        ("M3Q: the stand-in's stop line is not the tool's words",
         [("card_stress_standin.py", "'in a device call' if kind == 'devicestall' else 'in the oracle'}", "'in the device' if kind == 'devicestall' else 'in the oracle'}")],
         lambda env, src: m3q_standin_checks(env, src), ["M3Q stand-in: its device-stall slice under TERM writes the stop line"]),
        ("M3Q: the stand-in's progress line is not the tool's words",
         [("card_stress_standin.py", 'err(f"routine-sweep progress: t=', 'err(f"routine-sweep progress t=')],
         lambda env, src: m3q_standin_checks(env, src), ["M3Q stand-in: a slow-oracle slice writes progress lines"]),
        # -- parcel M3NR (2026-11-26): the n-keyed rows of ROUTINE_N_DIGESTS (14 then, 21 since parcel M3CR); CARD_STRESS_PLANT='M3NR: ' runs just these, 'M3CR: ' parcel M3CR's
        ("M3NR: a row's digest is not the generator's (pown at n = 3, one digit)",
         [("card_stress_lib.py", '("pown", 3): "70850195"', '("pown", 3): "70850194"')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_N_DIGESTS is the 21 rows typed in this file"]),
        ("M3CR: a row of compound's digest is not the generator's (compound at n = 3, one digit)",
         [("card_stress_lib.py", '("compound", 3): "7bb31722"', '("compound", 3): "7bb31721"')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_N_DIGESTS is the 21 rows typed in this file"]),
        ("M3CR: a row of compound is dropped (compound at n = -2^63)",
         [("card_stress_lib.py", ', ("compound", -2 ** 63): "3c98597e",\n}', ',\n}')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_N_DIGESTS is the 21 rows typed in this file", "routine catalog: the 21 routine items"]),
        ("M3CR: a row is added at an n that ROUTINE_NS lacks (compound at n = 4)",
         [("card_stress_lib.py", '    ("compound", 2 ** 31 - 1): "2b45a536",', '    ("compound", 4): "0123abcd", ("compound", 2 ** 31 - 1): "2b45a536",')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_N_DIGESTS is the 21 rows typed in this file"]),
        ("M3NR: a row is dropped (rootn at n = -2^63)",
         [("card_stress_lib.py", ', ("rootn", -2 ** 63): "37a80323",\n    ("compound", 2): "30114732",', ',\n    ("compound", 2): "30114732",')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: ROUTINE_N_DIGESTS is the 21 rows typed in this file", "routine catalog: the 21 routine items"]),
        ("M3NR: the stand-in's digest of a row is not the table's (rootn at n = 17)",
         [("card_stress_standin.py", '("rootn", "17"): "5dc14439"', '("rootn", "17"): "5dc14438"')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: the stand-in's own table of the 21 n-keyed digests"]),
        ("M3CR: the stand-in's digest of a row of compound is not the table's (compound at n = 3)",
         [("card_stress_standin.py", '("compound", "3"): "7bb31722"', '("compound", "3"): "7bb31721"')],
         lambda env, src: routine_catalog_checks(src), ["routine catalog: the stand-in's own table of the 21 n-keyed digests"]),
        ("M3NR: the stand-in's `list` gives pown no rows (as before parcel M3F2)",
         [("card_stress_standin.py", "            nrows.setdefault(nm, []).append((tok, dg))\n        listed_by_env", "            pass\n        listed_by_env")],
         lambda env, src: routine_parser_checks(src), ["routine stand-in: `list` prints the real tool's 36 lines"]),
        ("M3CR: the stand-in's `list` lacks compound's rows (it says `no image` for compound, as before parcel M3F3)",
         [("card_stress_standin.py", "            elif n in nrows:\n", "            elif n in nrows and n != \"compound\":\n")],
         lambda env, src: routine_parser_checks(src), ["routine stand-in: `list` prints the real tool's 36 lines"]),
        ("M3CR: the stand-in has no row for compound at n = 3 (its run of compound is refused as a name with no image)",
         [("card_stress_standin.py", '("compound", "3"): "7bb31722", ', "")],
         lambda env, src: routine_pow_checks(src), ["routine stand-in (parcel M3CR): compound at n = 3 with its row's digest runs"]),
        ("M3X2: the marks parser does not need the exact line of a pow op",
         [("card_stress_lib.py", "    elif routine_has_exact(op):\n        raise VerdictError(", "    elif False:\n        raise VerdictError(")],
         lambda env, src: routine_pow_checks(src), ["routine exact damage: the exact line gone"]),
        ("M3X2: the marks parser lets the exact line be another op's or another mode's",
         [("card_stress_lib.py", "        if el.group(1) != op or el.group(2) != verdict_mode:\n", "        if False:\n")],
         lambda env, src: routine_pow_checks(src), ["routine exact damage: the exact line of another op", "routine exact damage: the exact line of another mode"]),
        ("M3X2: the marks parser lets exp have an exact line",
         [("card_stress_lib.py", "        if not routine_has_exact(op):\n            raise VerdictError(", "        if False:\n            raise VerdictError(")],
         lambda env, src: routine_pow_checks(src), ["routine exact damage: an exact line saying 0 in the log of exp"]),
        ("M3X2: the marks parser lets an exact-lane MARK line lose its suffix",
         [("card_stress_lib.py", "        n_ex = sum(1 for n in named if n[\"exact\"])\n        if n_ex != min(exact, ROUTINE_SHOW)", "        n_ex = min(exact, ROUTINE_SHOW)\n        if n_ex != min(exact, ROUTINE_SHOW)")],
         lambda env, src: routine_pow_checks(src), ["routine exact damage: an exact lane's MARK line without its suffix"]),
        ("M3X2: the stand-in leaves the exact line out of a pow slice",
         [("card_stress_standin.py", "        if fam and do != \"exactmissing\":", "        if False:")],
         lambda env, src: routine_pow_checks(src), ["routine stand-in: for the pow slice at y = 2"]),
        ("M3X2: the stand-in's exact marks share the other marks' sixteen",
         [("card_stress_standin.py", "        if shown[ex and fam] < 16:\n            shown[ex and fam] += 1", "        if shown[False] < 16:\n            shown[False] += 1")],
         lambda env, src: routine_pow_checks(src), ["routine stand-in (pow) `manymarks`"]),
        ("M3X2: the stand-in's pow smoke marks are not the real tool's",
         [("card_stress_standin.py", "POW_SMOKE_GUESS = {\"rne\": 0x41100000,", "POW_SMOKE_GUESS = {\"rne\": 0x41100001,")],
         lambda env, src: routine_pow_checks(src), ["routine stand-in: for the pow slice at y = 2"]),
        ("M3X2: the build step does not hold the n-keyed digests",
         [("card_stress.py", "                for (name, nn), want in L.ROUTINE_N_DIGESTS.items():       # parcel M3X2: the n-keyed names at each n a row names (21 rows: pown's and rootn's since parcel M3NR, compound's since parcel M3CR; all three are built at fp32)",
           "                for (name, nn), want in []:       # parcel M3X2")],
         lambda env, src: scn_routine_build(env, src), ["routine build red (n-keyed): the manifest has no digest line"]),
        ("M3X2: the build step does not hold the n-keyed rows of `list`",
         [("card_stress.py", "        for (name, nn), want in L.ROUTINE_N_DIGESTS.items():\n            lab = ", "        for (name, nn), want in []:\n            lab = ")],
         lambda env, src: scn_routine_build(env, src), ["routine build red (n-keyed): a `list` with no row"]),
        ("M3CR: the build step does not hold compound's rows of `list` (the other two names' it does)",
         [("card_stress.py", "        for (name, nn), want in L.ROUTINE_N_DIGESTS.items():\n            lab = ", "        for (name, nn), want in [kv for kv in L.ROUTINE_N_DIGESTS.items() if kv[0][0] != \"compound\"]:\n            lab = ")],
         lambda env, src: scn_routine_build(env, src), ["routine build red: a `list` that lacks compound's rows"]),
        ("M3X2: the build step runs no pow job",
         [("card_stress.py", "        rc, pout = runr([pop, plo, phi, pmode])", "        rc, pout = 0, \"\"\n        if False:\n            pass")],
         lambda env, src: scn_routine_build(env, src), ["routine build red: marks that are not the pow smoke's"]),
        ("M3X2: --sweep-items accepts an n-keyed op word with a message that names no table",
         [("card_stress.py", "            if n and n not in known and re.match(r\"^(?:pown|rootn|compound)-f32-n\", n):", "            if False and re.match(r\"^(?:pown|rootn|compound)-f32-n\", n):")],
         lambda env, src: scn_routine_build(env, src), ["routine items: --sweep-items compound-f32-n4-d00000000-all is refused by name"]),
        ("M3CR: --sweep-items refuses an item of compound (compound at n = 3 with its row's digest is left out of the known items)",
         [("card_stress.py", "        known = {it.name for it in L.sweep_items(mpfr=True)}", "        known = {it.name for it in L.sweep_items(mpfr=True) if not it.op.startswith(\"compound-\")}")],
         lambda env, src: scn_routine_build(env, src), ["routine items: ... and compound at n = 3 with its row's digest is ACCEPTED"]),
        ("M3NR: --sweep-items refuses an item of pown (pown at n = 3 with its row's digest is left out of the known items)",
         [("card_stress.py", "        known = {it.name for it in L.sweep_items(mpfr=True)}", "        known = {it.name for it in L.sweep_items(mpfr=True) if not it.op.startswith(\"pown-\")}")],
         lambda env, src: scn_routine_build(env, src), ["routine items: ... and pown at n = 3 with its row's digest is ACCEPTED"]),
        ("M3NR: --sweep-items gives a word with a row and another digest the n-keyed message (naming the table), not the wrong-digest refusal",
         [("card_stress.py", "                if not (parts and parts[1] and (parts[0], parts[1][1]) in L.ROUTINE_N_DIGESTS):", "                if True:")],
         lambda env, src: scn_routine_build(env, src), ["routine items: ... and pown at n = 3 with another digest is refused as any"]),
        ("M3NR: the figure extracts' rule has no n-keyed rule for rootn",
         [("figure_extracts.py", "r\"|(?:pown|rootn|compound)-f32-n(?:0|m?[1-9][0-9]*))\"", "r\"|(?:pown|compound)-f32-n(?:0|m?[1-9][0-9]*))\"")],
         lambda env, src: routine_fe_checks(src), ["routine figure_extracts: the rule"]),
        ("M3NR: --sweep-items does not refuse an n-keyed op word that has no row by the table's name (compound, pown at n = 4)",
         [("card_stress.py", "                if not (parts and parts[1] and (parts[0], parts[1][1]) in L.ROUTINE_N_DIGESTS):", "                if not (parts and parts[1]):")],
         lambda env, src: scn_routine_build(env, src), ["routine items: --sweep-items compound-f32-n4-d00000000-all is refused by name", "routine items: ... and pown at an n with no row"]),
        ("M3X2: the report leaves the exact class out of its marks sentence",
         [("card_stress_report.py", "+ (f\", {a['exact_marked']} of them on an exact lane (the routine's design: a lane whose result is exact, counted apart from off the list)\" if \"exact_marked\" in a else \"\")", "+ \"\"")],
         plant_report, ["routine pow: the text's marks sentence says the exact class"]),
        ("M3X2: the report gives an exp item the exact key",
         [("card_stress_report.py", "        if re.match(r\"^(?:pow|powr|pown|rootn|compound)-f32-\", item) and \"exact_marked\" not in a:", "        if \"exact_marked\" not in a:")],
         plant_report, ["routine pow: an exp item's block has no exact key"]),
        ("M3X2: the routine rule accepts a pow word with both -x and -y",
         [("figure_extracts.py", "r\"|powr?-f32-[xy][0-9a-f]{8}\"", "r\"|powr?-f32-(?:-?[xy][0-9a-f]{8})+\"")],
         lambda env, src: routine_fe_checks(src), ["routine figure_extracts: the rule"]),
    ]
    where = {"nightly.html": os.path.join(ROOT, "site", "nightly.html"), "rate_probe.c": os.path.join(ROOT, "host", "tools", "rate_probe.c"),
             "Makefile": os.path.join(ROOT, "host", "Makefile"), "figure_extracts.py": os.path.join(ROOT, "python", "figure_extracts.py")}
    for name, edits, fn, expects in P:
        if pick and pick not in name:
            continue
        if leave_out and leave_out in name:
            continue
        if apply_only:
            bad = []
            for fname, old, _new in edits:
                try:
                    with open(where.get(fname, os.path.join(HERE, fname)), "r", encoding="utf-8", newline="") as fh:
                        n_ = fh.read().count(old)
                except OSError as e:
                    n_ = f"unreadable: {e}"
                if n_ != 1:
                    bad.append((fname, n_, old[:60]))
            check(f"plant [{name}]: each of its {len(edits)} edit(s) matches exactly once", not bad, str(bad))
            continue
        try:
            d = make_plant_copy(env, re.sub(r"\W+", "-", name)[:28], edits)
        except SystemExit as e:
            check(f"plant [{name}]: applies", False, str(e))
            continue
        try:
            res = fn(env, d)
        except Exception as e:  # a plant that breaks the scenario outright is a failure the scenario saw
            res = [("the scenario crashed under the plant", False, repr(e))]
        if not res:
            skip(f"plant [{name}]", "its scenario was skipped on this host")
            continue
        caught = [(n, d2) for n, ok, d2 in res if not ok]
        intended = [n for n, _ in caught if any(e in n for e in expects)]
        check(f"plant [{name}]: its scenario FAILS, at the check written for it", bool(intended),
              "caught by: " + ("; ".join(n[:90] for n, _ in caught[:3]) if caught else "nothing - every check passed under the plant"))
        full = bool(os.environ.get("CARD_STRESS_PLANT_ALL"))      # a development aid: every failing check, with its detail, not the first two
        shown = caught if full else caught[:2]
        for n, d2 in shown:
            print(f"        caught by: {n[:110]}" + (f"  [{d2[:200]}]" if full or n.startswith("the scenario crashed") else ""))
        if len(caught) > len(shown):
            print(f"        ... and {len(caught) - len(shown)} more failing checks")


def scn_soak_software(env: Env, src: str = HERE) -> list:
    """A card soak whose job fell back to the software backend must not pass."""
    R = run_driver(env, "soaksw", ["--quick", "--legs", "api-test"],
                   [{"leg": "soak", "op": "sqrt32", "nth": [1], "do": "software"}], src=src, cap=120)
    sw = sorted([x for x in R.legs(kind="sweep") if x["sweep"]["op"] == "sqrt32"], key=lambda x: x["start_epoch"])
    first = sw[0] if sw else None
    return [("a card soak that says 'software backend' is parse_error, never pass",
             first is not None and first["status"] == "parse_error" and "DEVICE" in (first["reason"] or ""),
             str(first and (first["status"], first["reason"])))]


def group_pool(env: Env, src: str = HERE) -> list:
    """The host pool (parcel DR2): the in-process checks, then STOP and the deadline, a host job's failure, and --resume."""
    return (pool_unit_checks(src) + pool_tree_unit_checks(src) + cpu_parse_checks(src) + append_lock_checks(src) + scn_pool_stop(env, src)
            + scn_pool_tree(env, src) + scn_pool_failure(env, src) + scn_pool_resume(env, src) + scn_pool_survives(env, src)
            + scn_pool_nice(env, src))


def group_seeds(env: Env, src: str = HERE) -> list:
    """The seeds (parcel DR2): the schedule over the catalog, then across runs and over an old run."""
    return seed_checks(src) + scn_seeds(env, src)


# ---------------------------------------------------------------------------------------
# parcel TG (2026-10-23): the report's own test and the nightly page's, run by this suite
# ---------------------------------------------------------------------------------------

FILE_FAILS_SHOWN = 20          # the FAIL lines of a test file that become checks of their own; the count it printed is checked as a whole


def test_file_checks(label: str, script: str, prefix: str, timeout: int = 600, on_skip=skip, say=print) -> list:
    """A test file of its own, run as a process and turned into this suite's checks. `prefix` is the first words of its last line, which reads
    `<prefix>: N checks, F failed` and may end `, K skipped` ("report test", "progress test"). Each of these is a check that fails by name, the file and
    its message in it: that last line missing, unreadable or counting no check (a crash, a hang, a file that printed nothing); an exit status or a failed
    count that is not 0; a count of failures that is not the number of FAIL lines the file printed; a count of skips that is not the number of its SKIP
    lines; and each FAIL line is a failed check of its own. Each SKIP line the file printed is passed on as a SKIP of this suite (`on_skip`), by name and
    with the file's reason, so the runner counts it as an inner skip and --require-all fails it: a skip of the file is never a pass here. The check
    names are fixed text (the counts are in the detail), and a failure is only ever printed by check(), as the scheduler's dry-test parser reads it."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    name = "hw/" + os.path.basename(script)
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, "-B", "-I", script], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        c(f"{label}: {name} finishes within its time limit", False, f"it did not finish in {timeout} s and was stopped")
        return out
    except OSError as e:
        c(f"{label}: {name} can be started", False, f"{type(e).__name__}: {e}")
        return out
    lines = p.stdout.splitlines()
    last = next((ln.strip() for ln in reversed(lines) if ln.strip()), "")
    m = re.fullmatch(re.escape(prefix) + r": (\d+) checks, (\d+) failed(?:, (\d+) skipped)?", last)
    fails = [ln.strip() for ln in lines if re.match(r"\s*FAIL\b", ln)]
    skips = [re.sub(r"^\s*SKIP(?:PED)?\s+", "", ln) for ln in lines if re.match(r"\s*SKIP(?:PED)?\s", ln)]
    tail = f"exit status {p.returncode}; its last line is {last[:160]!r}; its stderr ends {p.stderr.strip()[-160:]!r}"
    c(f"{label}: {name} ends with its summary line '{prefix}: N checks, F failed' and ran checks (a crash, a hang or a silent exit has no such line)",
      m is not None and int(m.group(1)) > 0, tail)
    if m:
        say(f"  {last} ({name}, {time.time() - t0:.0f} s)")
        c(f"{label}: {name} passes: exit status 0 and no failed check", p.returncode == 0 and int(m.group(2)) == 0, f"{m.group(2)} failed counted; {tail}")
        c(f"{label}: {name} counted the failures it printed", len(fails) == int(m.group(2)), f"{len(fails)} FAIL lines printed, {m.group(2)} counted")
        if m.group(3) is not None:
            c(f"{label}: {name} counted the skips it printed", len(skips) == int(m.group(3)), f"{len(skips)} SKIP lines printed, {m.group(3)} counted")
    for ln in fails[:FILE_FAILS_SHOWN]:
        c(f"{label}: {name}: {ln}", False)
    if len(fails) > FILE_FAILS_SHOWN:
        c(f"{label}: {name}: more failures than are listed here", False, f"{len(fails) - FILE_FAILS_SHOWN} more FAIL lines; run the file for them")
    for s in skips:
        what, _, why = s.partition(" - ")
        on_skip(f"{label}: {what}", why or "the file printed no reason")
    return out


def test_file_controls() -> list:
    """The checks of test_file_checks, each shown able to fail. Stand-in test files that pass, fail, crash, hang, exit 0 in silence, exit 1 with a clean
    summary, count a failure with exit 0, print a failure they did not count, run no check, miscount their skips or print more failures than are listed
    are run through it, and its checks must come out as written, each red at the check named for it and at no other."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    d = tempfile.mkdtemp(prefix="card-stress-testfiles-")

    def go(body: str, timeout: int = 120, label: str = "demo"):
        path = os.path.join(d, f"stand_in_{len(os.listdir(d))}.py")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        kept: list = []
        res = test_file_checks(label, path, "demo test", timeout, on_skip=lambda n, w: kept.append((n, w)), say=lambda s: None)
        return [n for n, ok, _ in res if not ok], kept

    def red_at(red, *frags):
        return len(red) == len(frags) and all(any(f in n for n in red) for f in frags)
    try:
        red, kept = go('print("  SKIP  [g] a thing - for a reason")\nprint("g: 3 checks, 0 failed")\nprint("demo test: 3 checks, 0 failed, 1 skipped")\n')
        c("testfiles control: a file that passes, with one skip, has no failed check, and its SKIP is passed on by name with its reason",
          red == [] and kept == [("demo: [g] a thing", "for a reason")], str((red, kept)))
        red, _ = go('print("  FAIL [g] the thing: got 1, want 2")\nprint("demo test: 3 checks, 1 failed")\nraise SystemExit(1)\n')
        c("testfiles control: a file that fails is red at its pass check and at its own message, which the check names",
          red_at(red, "passes: exit status 0", "FAIL [g] the thing: got 1, want 2"), str(red))
        red, _ = go('raise RuntimeError("boom")\n')
        c("testfiles control: a file that crashes has no summary line, and is red there alone", red_at(red, "ends with its summary line"), str(red))
        red, _ = go('print("it ran")\n')
        c("testfiles control: a file that exits 0 and prints no summary line is red there, not passed", red_at(red, "ends with its summary line"), str(red))
        red, _ = go('print("demo test: 0 checks, 0 failed")\n')
        c("testfiles control: a file that ran no check is red at its summary line", red_at(red, "ends with its summary line"), str(red))
        red, _ = go('print("demo test: 3 checks, 0 failed")\nraise SystemExit(1)\n')
        c("testfiles control: a clean summary with exit status 1 is red at the pass check alone", red_at(red, "passes: exit status 0"), str(red))
        red, _ = go('print("demo test: 3 checks, 1 failed")\n')
        c("testfiles control: a failed count with exit status 0 is red at the pass check and at the failures it did not print",
          red_at(red, "passes: exit status 0", "counted the failures it printed"), str(red))
        red, _ = go('print("  FAIL [g] hidden: x")\nprint("demo test: 3 checks, 0 failed")\n')
        c("testfiles control: a failure printed and not counted is red at the failure count and at its own message, though the summary and the exit status are clean",
          red_at(red, "counted the failures it printed", "FAIL [g] hidden: x"), str(red))
        red, kept = go('print("  SKIP  x - y")\nprint("demo test: 1 checks, 0 failed, 0 skipped")\n')
        c("testfiles control: a skip printed and not counted is red at the skip count, and still passed on", red_at(red, "counted the skips it printed")
          and kept == [("demo: x", "y")], str((red, kept)))
        red, _ = go('import time\ntime.sleep(60)\n', timeout=2)
        c("testfiles control: a file that does not finish in its time is stopped and red by name", red_at(red, "finishes within its time limit"), str(red))
        red, _ = go('print("  FAIL x")\n' * (FILE_FAILS_SHOWN + 3) + f'print("demo test: 99 checks, {FILE_FAILS_SHOWN + 3} failed")\nraise SystemExit(1)\n')
        c("testfiles control: many failures are listed up to a limit, the rest named as a count, and the pass check is red",
          len(red) == FILE_FAILS_SHOWN + 2 and any("more failures than are listed" in n for n in red) and any("passes: exit status 0" in n for n in red), str(len(red)))
    finally:
        rmtree_force(d)
    return out


# ---------------------------------------------------------------------------------------
# parcel TP (2026-10-28): the card's rates - the probe leg (--rate-probe) in the dry run, and the tool on the software backend
# ---------------------------------------------------------------------------------------
PROBE_BASE = ["--quick", "--legs", "api-test", "--host-workers", "0"]          # a dry quick run: a battery of one leg, the sweep as quick plans it, no pool (so nothing is timing-dependent)


def probe_summary(R: "Run") -> dict:
    """What a run's probe legs say, by image: [(tile, phase, status, counts, rows, sweep, rate)] in the order written."""
    out: dict = {}
    for r in R.legs(kind="probe"):
        ex = r.get("extra") or {}
        out.setdefault(r["image"], []).append((r["tile"], ex.get("phase"), r["status"], r["counts"], len(ex.get("rows", [])), r["sweep"], r["rate"]))
    return out


def probe_run(env: Env, src: str, on: bool) -> "Run":
    """The dry quick run with the probe leg (`on`) or without it, made once for each tree under test (`src`: the real tree, or a plant's copy), so that the checks that
    read it and the plants that break it do not each start another."""
    cache = env.__dict__.setdefault("probe_cache", {})
    if (src, on) not in cache:
        cache[(src, on)] = run_driver(env, "probe-on" if on else "probe-off", PROBE_BASE + (["--rate-probe"] if on else []), src=src)
    return cache[(src, on)]


def report_of(env: Env, src: str, R_: "Run") -> tuple:
    """(summary, text) as the card_stress_report.py of `src` makes them from a run's records - the same as summarize(records, rev=None) and render() - in a process of its
    own, so that a plant's copy is the report under test (the suite's own import is the real tree's). Made once for each tree and run. Raises when the report fails."""
    cache = env.__dict__.setdefault("report_cache", {})
    key = (src, R_.out)
    if key not in cache:
        j = os.path.join(env.tmp, f"report-of-{len(cache)}.json")
        p = subprocess.run([sys.executable, "-B", "-I", os.path.join(src, "card_stress_report.py"), R_.out, "--json", j, "--no-git", "--no-write"],
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        if p.returncode != 0:
            raise RuntimeError(f"the report exited {p.returncode}: {p.stderr[-300:]}")
        with open(j, encoding="utf-8") as fh:
            cache[key] = (json.load(fh), p.stdout)
    return cache[key]


def scn_rate_probe(env: Env, src: str = HERE) -> list:
    """The probe leg in the driver's dry run. With --rate-probe, once an image: the quad's tile 1 alone and then its four tiles together, one process a tile; the
    single's and the deep's one. Each is a leg record of kind `probe` with its tile, its rows and its phase, no sweep and no rate; it is no skipped leg and no slice;
    the report reads it, and a flag that cannot mean what it says is refused before anything starts."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    on = probe_run(env, src, True)
    ps = probe_summary(on)
    ok28 = {"rows": 28, "timed": 28, "refused": 0, "red": 0}
    c("probe: the quad has five probe legs - tile 1 alone, then tiles 1 to 4 together - the single and the deep one each, no tile and alone; each passes with 28 rows timed",
      on.rc == 0 and ps.get("quad") == [(1, "alone", "pass", ok28, 28, None, None)] + [(t, "together", "pass", ok28, 28, None, None) for t in (1, 2, 3, 4)]
      and ps.get("single") == [(None, "alone", "pass", ok28, 28, None, None)] and ps.get("deep") == [(None, "alone", "pass", ok28, 28, None, None)], f"rc {on.rc}: {str(ps)[:400]}")
    pl = on.legs(kind="probe")
    c("probe: a probe leg is named rate-probe, has no sweep field and no rate, and is not a battery leg or a sweep leg",
      pl and all(r["leg"] == "rate-probe" and r["sweep"] is None and r["rate"] is None and r["kind"] == "probe" and r["leg"] not in on.recs[0]["settings"]["legs"] for r in pl))
    c("probe: each carries its rows in extra (op, format, tile, elements, seconds, rate, check) and the tool's tile",
      pl and all(len(r["extra"]["rows"]) == 28 and all(set(x) >= {"op", "format", "tile", "elements", "seconds", "rate", "check"} for x in r["extra"]["rows"])
                 and r["extra"]["tile"] == ("all" if r["tile"] is None else str(r["tile"])) for r in pl))
    ph = lambda r: (r.get("extra") or {}).get("phase")             # a leg that names no phase is a wrong leg, not a crash of this scenario
    # "At once" is judged on the unrounded times (send-back 2: round() to the second put four starts 0.03 s apart either side of a .5 about one run in thirty, and the night launcher's
    # preflight would have refused a night for it). The four together legs start within AT_ONCE_S of each other, and each starts before any of the others ends. Margin: the spread is
    # ~0.03 s on the desktop (MEASURED, VALIDATION), the limit 1.0 s is 30 times that; plant 107 waits 1.2 s between process starts, so 3.6 s across four, 3.6 times the limit.
    AT_ONCE_S = 1.0
    tg = [r for r in pl if ph(r) == "together"]
    at_once = (len(tg) == 4 and max(r["start_epoch"] for r in tg) - min(r["start_epoch"] for r in tg) <= AT_ONCE_S
               and max(r["start_epoch"] for r in tg) < min(r["end_epoch"] for r in tg))
    c("probe: the quad's together legs ran at once, one process a tile (each log says the CFT_XRT_TILES it was handed, and the single's and the deep's none), on the image asked for",
      pl and all((f"standin: env CFT_XRT_TILES={r['tile']}" if r["tile"] else "standin: env CFT_XRT_TILES=<unset>") in log_text(on, r)
                 and f"rate-probe: backend DEVICE {env.imgs[r['image']]}" in log_text(on, r) for r in pl)
      and at_once, f"{len(tg)} together legs, starts {[round(r['start_epoch'], 3) for r in tg]}, ends {[round(r['end_epoch'], 3) for r in tg]}; " + str([(r["tile"], r["start_epoch"]) for r in pl][:6]))
    q = sorted((r for r in pl if r["image"] == "quad"), key=lambda r: (ph(r) != "alone", r["tile"] or 0))
    battery = [r for r in on.legs(kind="battery") if r["image"] == "quad"]
    sweep_q = [r for r in on.legs(kind="sweep") if r["image"] == "quad"]
    c("probe: the quad's alone leg ends before its together legs start, after the battery and before the sweep",
      len(q) == 5 and q[0]["end_epoch"] <= min(r["start_epoch"] for r in q[1:]) + 0.01 and max(r["end_epoch"] for r in battery) <= q[0]["start_epoch"] + 0.01
      and max(r["end_epoch"] for r in q) <= min(r["start_epoch"] for r in sweep_q) + 0.01, str([(r["tile"], r["start_epoch"], r["end_epoch"]) for r in q][:2]))
    ev = [(e["image"], e["processes"], e["timed"], e["red"]) for e in on.events("rate_probe")]
    c("probe: an event rate_probe says each image's processes, rows timed and red, once an image", ev == [("quad", 5, 140, 0), ("single", 1, 28, 0), ("deep", 1, 28, 0)], str(ev))
    c("probe: the run_start records the flag's setting (the seconds a row) and settings.json has the flag; the build of the tool is scn_buildreal's (a dry run makes nothing)",
      on.recs[0]["settings"].get("rate_probe") == {"seconds_a_row": 2.0} and json.load(open(os.path.join(on.out, "settings.json"))).get("rate_probe") is True,
      str(on.recs[0]["settings"].get("rate_probe")))
    c("probe: the cycle gives the sweep the visit's minutes less the probe's (READ from the driver's source: a dry quick run's sweep takes its seconds from --quick-sweep-seconds and ignores its minutes)",
      "self.sweep_phase(img, sweep_min - probe_s / 60.0 if probe_s > 0 else sweep_min)" in open(os.path.join(src, "card_stress.py"), encoding="utf-8").read())
    # -- the report (the plant's own, in a process of its own): the probe's rows beside the pipeline's
    try:
        S, T = report_of(env, src, on)
        P = S["rates"]["probe"]
        done = len([r for r in on.legs(kind="sweep") if r["status"] in ("pass", "fail")])
        c("probe: the report reads the probe legs: the legs of each image, none red or refused, no skipped row of a probe, and the probe in no sweep figure (the slices completed are the sweep legs')",
          P is not None and {k: v["legs"] for k, v in P["images"].items()} == {"quad": 5, "single": 1, "deep": 1} and not P["red"] and not P["refused"]
          and not [g for g in S["failures"]["skipped"]["groups"] if "probe" in str(g["leg"])] and S["sweep"]["completed"] == done and done > 4, str(P and P["images"]))
        cell = [t for t in P["table"] if (t["image"], t["op"], t["format"]) == ("quad", "mul", "fp128")][0]
        c("probe: a probe-only row (mul at fp128 on the quad) has the stand-in's own rates, alone on tile 1 and the median of the four tiles together",
          abs(cell["alone"]["median"] - rp_standin_rate("mul", "fp128", "1")) < 0.001 * cell["alone"]["median"] and cell["together"]["rows"] == 4
          and abs(cell["together"]["median"] - (sorted(rp_standin_rate("mul", "fp128", str(t)) for t in (1, 2, 3, 4))[1] + sorted(rp_standin_rate("mul", "fp128", str(t)) for t in (1, 2, 3, 4))[2]) / 2)
          < 0.001 * cell["together"]["median"], str(cell))
        rows = S["rates"]["rows"]
        c("probe: and the pipeline rows of the sweep that ran beside it have their card-alone rate and ratio (the quad's from its tiles together, the others' alone)",
          rows and all(r["card"] is not None and r["card"]["phase"] == ("together" if r["image"] == "quad" else "alone") and r["card"]["ratio"] > 0 for r in rows), str(rows[:1]))
    except Exception as e:           # a report that cannot read the probe legs the run wrote fails here, by name, and the argument checks below still run
        c("probe: the report reads the run's probe legs, and gives its probe, its table and its card-alone cells, without failing", False, f"{type(e).__name__}: {e}")
    # -- argument checks: a flag that cannot mean what it says is refused before anything starts
    # --quick (send-back 1): the refusals are in parse_args, before main() does anything (READ: card_stress.py, the --rate-probe-seconds rules after --sweep-chunk's), so they come first with it as without it;
    # a flag that was NOT refused (a plant of these rules) then starts the quick smoke and not the full dry run, which outlasted the 60 s on amd-arc-box (box run C, plant 114)
    base_cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", os.path.join(env.tmp, "probe-args"), "--dry-run", "--quick"]
    for args, say in ((["--rate-probe-seconds", "1.5"], "give --rate-probe too"), (["--rate-probe", "--rate-probe-seconds", "3"], "at most 2.5"),
                      (["--rate-probe", "--rate-probe-seconds", "0"], "above 0"), (["--rate-probe", "--rate-probe-seconds", "-1"], "above 0")):
        name = f"probe: {' '.join(args)} is refused before anything starts, by name ({say})"
        try:
            p = subprocess.run(base_cmd + args, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:       # the flag was not refused and the run it started did not end in time: this check, red, and on to the next case (not a crash of the scenario)
            c(name, False, "the flag was not refused, and the run did not end in the 60 s given")
            continue
        c(name, p.returncode == 2 and say in p.stderr and not os.path.exists(os.path.join(env.tmp, "probe-args", "metrics.jsonl")),
          f"rc {p.returncode}: {p.stderr[-200:]}")
    return out


def scn_rate_probe_off(env: Env, src: str = HERE) -> list:
    """The flag off: the same quick run without --rate-probe records, builds and writes nothing of the probe, and its other legs and its sweep's coverage are the run
    with the probe's, one for one."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    on, off = probe_run(env, src, True), probe_run(env, src, False)
    c("probe off: without the flag the run exits 0 and there is no probe leg, no probe event, no probe step in the build, nothing in run_start's settings or settings.json",
      off.rc == 0 and not off.legs(kind="probe") and not [e for e in off.events() if "probe" in e["event"]] and "rate_probe" not in off.recs[0]["settings"]
      and "rate_probe" not in json.load(open(os.path.join(off.out, "settings.json"))) and "rate_probe_seconds" not in json.load(open(os.path.join(off.out, "settings.json")))
      and not [s for s in off.last("build")["steps"] if "rate-probe" in s["name"] or "rate-probe" in s["detail"]])
    sig = lambda R_: sorted((r["image"], r["leg"], r["kind"], r["status"], json.dumps(r["counts"], sort_keys=True), r["tile"]) for r in R_.legs() if r["kind"] != "probe")
    c("probe off: the other legs are the same with the probe and without it: image, leg, kind, status, counts and tile, one for one", sig(on) == sig(off) and len(sig(on)) > 8, f"{len(sig(on))} {len(sig(off))}")
    cov2 = lambda recs_: (lambda i, s_, ca, se, d: ({k: L.merge_intervals(v) for k, v in i.items()}, s_, ca, se, d))(*L.sweep_coverage(recs_))
    ci, co = cov2(on.recs), cov2(off.recs)
    c("probe off: a run with probe legs has exactly the coverage of the same run without them: the intervals, the slices and cases served, the seeds and the disagreements",
      ci[:4] == co[:4] and not ci[4] and not co[4] and len(ci[0]) >= 2, f"{sorted(ci[0])} {sorted(co[0])}")
    nop = [r for r in on.recs if not (r.get("type") == "leg" and r.get("kind") == "probe")]
    c("probe off: and the run's records with the probe legs taken out give that coverage again, field for field", cov2(nop) == ci and len(nop) == len(on.recs) - 7)
    So, Sf = report_of(env, src, on)[0], report_of(env, src, off)[0]
    c("probe off: the report's sweep section, and its skipped legs, are the same with the probe and without it",
      (lambda a, b: a == b)(*[(lambda s_: (s_["sweep"]["exhaustive"], s_["sweep"]["random"], s_["sweep"]["completed"], s_["failures"]["skipped"]))(s_) for s_ in (So, Sf)]))
    return out


def scn_rate_probe_failures(env: Env, src: str = HERE) -> list:
    """What the probe leg does when the card, or the tool, misbehaves: a check red on the quad's first process (a wrong answer: the leg fails and the report names the row),
    a card that does not answer for the single (no_device, as any leg), the software backend where the card was asked for (parse_error), and an image without fp256 (the
    rows refused by name, never timed, and no failure)."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    rules = [{"leg": "rate-probe", "image": "quad", "nth": [1], "do": "fail"}, {"leg": "rate-probe", "image": "single", "nth": [1], "do": "nodevice"},
             {"leg": "rate-probe", "image": "deep", "nth": [1], "do": "software"}]
    R_ = run_driver(env, "probe-bad", PROBE_BASE + ["--rate-probe"], rules, src=src, extra_env={"CFT_STANDIN_PROBE_NOFMT": "fp256"})
    pl = {(r["image"], r["tile"], (r.get("extra") or {}).get("phase")): r for r in R_.legs(kind="probe")}
    first = pl.get(("quad", 1, "alone"))
    c("probe fail: a check red on the quad's first process is a failing leg (a wrong answer), with its 21 red rows and the 7 fp256 rows refused, and its rows are kept",
      first is not None and first["status"] == "fail" and first["counts"] == {"rows": 28, "timed": 21, "refused": 7, "red": 21}
      and sum(x.get("check") == "red" for x in first["extra"]["rows"]) == 21, str(first and (first["status"], first["counts"])))
    c("probe fail: and the other quad processes (the four together) are not touched by it", all(pl.get(("quad", t, "together"), {}).get("status") == "pass" for t in (1, 2, 3, 4)))
    sg = pl.get(("single", None, None)) or [r for r in R_.legs(kind="probe") if r["image"] == "single"][0]
    c("probe fail: a card that does not answer is a no_device leg, with its reason, as any leg; the run goes on to the deep and the sweep",
      sg["status"] == "no_device" and sg["reason"] and sg["extra"] is None and bool(R_.legs(image="deep", kind="sweep")), str((sg["status"], sg["reason"])))
    dp = [r for r in R_.legs(kind="probe") if r["image"] == "deep"][0]
    c("probe fail: a probe that opened the software backend where the card was asked for is a parse_error naming it, and measured nothing",
      dp["status"] == "parse_error" and "software backend" in (dp["reason"] or "") and dp["extra"] is None, str((dp["status"], dp["reason"])))
    c("probe fail: and no probe leg is ever a skipped leg, whatever happened to it", not [r for r in R_.legs(status="skipped") if r["leg"] == "rate-probe" or r["kind"] == "probe"])
    S, T = report_of(env, src, R_)
    P = S["rates"]["probe"]
    c("probe fail: the report names the refusal of each fp256 row, never timed, and the red rows, and puts a rate of neither in a figure",
      P is not None and len(P["red"]) == 21 and {x["format"] for x in P["refused"]} == {"fp256"} and all(x["refused"] == "CFT_ERR_UNSUPPORTED" for x in P["refused"])
      and not [t for t in P["table"] if t["format"] == "fp256"], str((len(P["red"]), len(P["refused"]))))
    c("probe fail: and the text says REFUSED for them and CHECK RED for the others", "REFUSED, never timed: div at fp256 on quad" in T and "CHECK RED: div at fp32 on quad (alone, tile 1)" in T)
    c("probe fail: the failing leg is in the FAILURES section like any failing leg", any(x["leg"] == "rate-probe" and x["status"] == "fail" for x in S["failures"]["legs"]))
    return out


def scn_rate_probe_once(env: Env, src: str = HERE) -> list:
    """Once an image a night: a run that goes round the images many times probes each once, and a resumed run, which is a new process, probes each again."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    # The windows come from what the run does and not from a clock (send-back 2): a fixed 24 s and then 14 s held 4 cycles and not 3 images on a slow desktop (6 s a cycle, MEASURED under
    # load), and a check that fails with no defect present refuses a night at the launcher's preflight. The run goes on until its cycles are counted - 4 for the first (the three images
    # round robin, then the first again: the revisit "once" is about), 3 for the resumed (each image once) - and then the STOP file ends it at the next boundary. The only clock left is
    # a CAP of 300 s on each, 12 times the 24 s that 4 cycles took at 6 s a cycle. The probe's 73 s estimate cannot hold a probe back: the deadline grace is 900 s by default, so the
    # margin against it is (330 s deadline + 900 s) - 73 s = 1,157 s.
    base = ["--legs", "api-test", "--host-workers", "0", "--no-sweep", "--rate-probe", "--weights", "quad=1,single=1,deep=1"]

    def stop_after(R_, n, k):              # wait (to the cap) for n cycle_end records after R_'s k-th run_start, then ask for the stop
        def counted():
            recs = R_.recs
            at = [i for i, r in enumerate(recs) if r.get("type") == "run_start"]
            return len(at) > k and sum(1 for r in recs[at[k]:] if r.get("type") == "cycle_end") >= n
        wait_for(counted, 300)
        with open(os.path.join(R_.out, "STOP"), "w") as fh:
            fh.write("stop")
    R1 = start_driver(env, "probe-once", base + ["--until", until(330)], src=src, to_file=True)
    stop_after(R1, 4, 0)
    R1.finish(120)
    cs1 = [r for r in R1.recs if r.get("type") == "cycle_start"]
    ps1 = probe_summary(R1)
    c("probe once: a run of many cycles probes each image once: the quad's five legs, the single's and the deep's one",
      len(cs1) >= 4 and max(Counter(r["image"] for r in cs1).values()) >= 2 and {k: len(v) for k, v in ps1.items()} == {"quad": 5, "single": 1, "deep": 1} and len(R1.events("rate_probe")) == 3, f"{len(cs1)} cycles, {({k: len(v) for k, v in ps1.items()})}")
    first = {}
    for r in cs1:
        first.setdefault(r["image"], r)
    pl = R1.legs(kind="probe")
    c("probe once: at each image's first visit: the probe's legs lie inside the first cycle of their image",
      all(any(cs["cycle"] == r["cycle"] and cs is first[r["image"]] for cs in cs1) for r in pl), str([(r["image"], r["cycle"]) for r in pl][:7]))
    env.n += 1
    cmd = [sys.executable, "-B", "-I", os.path.join(src, "card_stress.py"), "--root", ROOT, "--out", R1.out, "--resume", "--dry-run", "--telemetry-seconds", "0", "--disk-extra", "",
           "--retry-pause", "1", "--kill-after", "2", "--guard-poll", "1", "--until", until(330)] + base
    for n, pth in env.imgs.items():
        cmd += ["--image", f"{n}={pth}"]
    e = dict(os.environ, CFT_STANDIN_STATE=R1.state)
    e.pop("CFT_STANDIN_SCENARIO", None)
    if os.path.exists(os.path.join(R1.out, "STOP")):       # the first run's: a stale STOP file is refused at the start
        os.remove(os.path.join(R1.out, "STOP"))
    sink = os.path.join(env.tmp, f"probe-once-resume-{env.n}.txt")
    with open(sink, "w", encoding="utf-8") as sk:
        pr = subprocess.Popen(cmd, stdout=sk, stderr=subprocess.STDOUT, text=True, env=e, cwd=ROOT)
    R2 = Run(R1.out)
    stop_after(R2, 3, 1)
    try:
        pr.wait(timeout=120)
    except subprocess.TimeoutExpired:
        pr.kill()
        pr.wait()
    q = subprocess.CompletedProcess(cmd, pr.returncode, open(sink, encoding="utf-8", errors="replace").read(), "")
    second = [i for i, r in enumerate(R2.recs) if r.get("type") == "run_start"][1:]
    after = [r for r in R2.recs[second[0]:] if r.get("type") == "leg" and r.get("kind") == "probe"] if second else []
    c("probe once: a resumed run is a new process, a night: it probes each image again, once, the same five, one and one",
      q.returncode == 0 and len(second) == 1 and sorted(Counter(r["image"] for r in after).items()) == [("deep", 1), ("quad", 5), ("single", 1)],
      f"rc {q.returncode}: {q.stdout[-200:]}; {sorted(Counter(r['image'] for r in after).items())}")
    return out


def scn_rate_probe_deadline(env: Env, src: str = HERE) -> list:
    """The deadline's estimate: a probe that would end past the deadline by more than the grace is not run, the run says so in an event, and nothing is recorded as a
    skipped leg."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    R_ = run_driver(env, "probe-late", ["--legs", "api-test", "--timeout", "api-test=9", "--host-workers", "0", "--no-sweep", "--rate-probe", "--deadline-grace", "0", "--until", until(12)], src=src, cap=120)
    ev = R_.events("rate_probe_not_run")
    c("probe late: with 12 s to the deadline and an estimate of 73 s the probe is not run, an event names the image and why, and it is no leg at all",
      len(ev) >= 1 and "would end past the deadline" in ev[0]["detail"] and not R_.legs(kind="probe") and not [r for r in R_.legs(status="skipped") if "probe" in r["leg"]]
      and not R_.events("rate_probe"), f"rc {R_.rc}: {[e['detail'][:80] for e in ev][:2]}; {R_.text[-200:]}")
    return out


_PROBE_BUILDS: dict = {}


def probe_lib(flavor: str) -> "str | None":
    """A directory with host/ copied from the tree under test and libcft.a built in it (the software backend: XRT=0), once a process for each flavor ('default', or
    'fp128': -DCFT_MAX_FORMAT=2 -DCFT_BN_LIMBS=64, the profile that has no fp256). None, with the reason in _PROBE_BUILDS, where there is no compiler or no make."""
    if flavor in _PROBE_BUILDS:
        return _PROBE_BUILDS[flavor]
    why = None
    cc, mk = shutil.which("cc") or shutil.which("gcc"), shutil.which("make")
    if not POSIX or not cc or not mk:
        why = "needs POSIX with a C compiler and make (the tool is built the way the soaks are)"
    if why is None:
        d = tempfile.mkdtemp(prefix=f"tp-probe-{flavor}-")
        host = os.path.join(d, "host")
        shutil.copytree(os.path.join(ROOT, "host"), host, ignore=shutil.ignore_patterns("*.o", "*.lo", "*.a", "*.so", "*.exe", "__pycache__", ".ipcache", "rate-probe"))
        flags = "-O2" + (" -DCFT_MAX_FORMAT=2 -DCFT_BN_LIMBS=64" if flavor == "fp128" else "")
        p = subprocess.run(["nice", "-n", "10", "make", "-s", "-j4", "libcft.a", f"CFLAGS={flags}"], cwd=host, capture_output=True, text=True, timeout=900)
        if p.returncode != 0:
            why = f"libcft.a did not build ({flavor}): {p.stderr[-200:]}"
        else:
            _PROBE_BUILDS[flavor + ":cflags"] = flags
            _PROBE_BUILDS[flavor] = host
            atexit.register(rmtree_force, d)
            return host
    _PROBE_BUILDS[flavor + ":why"] = why
    _PROBE_BUILDS[flavor] = None
    return None


def group_probe_tool(env: Env, src: str = HERE) -> list:
    """host/tools/rate_probe.c, built against a libcft.a of the software backend and run with "-" for the artifact: its check passes, goes red under both sabotage modes
    (a data bit; a flag bit), refuses by name what the library cannot run, and refuses a bad command line. `src` holds a copy of the C file when a plant has edited it."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    host = probe_lib("default")
    if host is None:
        skip("probe tool", _PROBE_BUILDS.get("default:why", "no build"))
        return []
    cfile = os.path.join(src, "rate_probe.c")
    if not os.path.exists(cfile):
        cfile = os.path.join(ROOT, "host", "tools", "rate_probe.c")
    wd = tempfile.mkdtemp(prefix="tp-probe-run-", dir=env.tmp)

    def build(hostdir: str, name: str):
        exe = os.path.join(wd, name)
        flags = _PROBE_BUILDS.get(("fp128" if "fp128" in hostdir or hostdir == _PROBE_BUILDS.get("fp128") else "default") + ":cflags", "-O2")
        p = subprocess.run(["cc", "-std=c99"] + flags.split() + ["-Wall", "-Wextra", "-Wpedantic", "-Wshadow", "-Werror", "-I" + os.path.join(hostdir, "include"), cfile,
                            os.path.join(hostdir, "libcft.a"), "-o", exe, "-lm"], capture_output=True, text=True, timeout=300)
        return exe, p

    exe, p = build(host, "rate-probe")
    c("probe tool: it compiles with -Wall -Wextra -Wpedantic -Wshadow -Werror against the library", p.returncode == 0, p.stderr[-400:])
    if p.returncode != 0:
        return out
    mkfile = os.path.join(src, "Makefile")
    if not os.path.exists(mkfile):
        mkfile = os.path.join(ROOT, "host", "Makefile")
    h2 = os.path.join(wd, "host-make")
    shutil.copytree(host, h2, ignore=shutil.ignore_patterns("rate-probe"))
    shutil.copy(mkfile, os.path.join(h2, "Makefile"))
    mk = subprocess.run(["nice", "-n", "10", "make", "rate-probe", "CFLAGS=-O2"], cwd=h2, capture_output=True, text=True, timeout=300)
    c("probe tool: host/Makefile's own rule makes it, with no warning, from the tree's rate_probe.c (the rule builds the tool the soaks' way: a target of its own, not in `all`)",
      mk.returncode == 0 and "warning" not in (mk.stdout + mk.stderr).lower() and os.path.exists(os.path.join(h2, "rate-probe"))
      and not re.search(r"^all:.*rate-probe", open(mkfile, encoding="utf-8").read(), re.M), mk.stderr[-300:])

    def run(args, e=None, exe_=exe, timeout=300):
        try:
            return subprocess.run([exe_] + args, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, **(e or {})))
        except subprocess.TimeoutExpired:      # a tool that does not refuse what it must and runs on: a result that fails its check, not a crash of the group
            return subprocess.CompletedProcess([exe_] + args, 124, "", f"timed out after {timeout} s")
    pr = run(["-", "0.02"])
    v, why = rp_parse_ok(lambda: L.parse_rate_probe(pr.stdout, pr.returncode))
    c("probe tool: on the software backend every one of its 28 rows is checked and timed, none refused or red, exit 0",
      v is not None and v.ok and v.counts == {"rows": 28, "timed": 28, "refused": 0, "red": 0} and pr.returncode == 0, why or pr.stdout[-200:])
    sb = run(["-", "0.01"], {"CFT_RATE_PROBE_SABOTAGE": "1"})
    v, why = rp_parse_ok(lambda: L.parse_rate_probe(sb.stdout, sb.returncode))
    c("probe tool: under CFT_RATE_PROBE_SABOTAGE=1 (a data bit flipped) the check goes red on every row - one element different, the flags the same - and the exit is 1",
      v is not None and not v.ok and sb.returncode == 1 and v.counts["red"] == 28 and all(r["mismatched"] == 1 and r["flags_device"] == r["flags_software"] for r in v.extra["rows"])
      and "SABOTAGE" in sb.stdout, why or sb.stdout[-200:])
    sf = run(["-", "0.01"], {"CFT_RATE_PROBE_SABOTAGE": "2"})
    v, why = rp_parse_ok(lambda: L.parse_rate_probe(sf.stdout, sf.returncode))
    c("probe tool: under =2 (a flag bit flipped) it goes red on every row by the flags alone - no element different - and the exit is 1",
      v is not None and not v.ok and sf.returncode == 1 and v.counts["red"] == 28 and all(r["mismatched"] == 0 and r["flags_device"] != r["flags_software"] for r in v.extra["rows"]), why or sf.stdout[-200:])
    ot = run(["-", "0.01"], {"CFT_RATE_PROBE_SABOTAGE": "3"})
    c("probe tool: and a value of the variable that is neither mode flips nothing", ot.returncode == 0 and "SABOTAGE" not in ot.stdout)
    tl = run(["-", "0.01"], {"CFT_XRT_TILES": "2"})
    c("probe tool: the software backend has no tiles, whatever CFT_XRT_TILES says, and says `tile none` (the device would name the ordinals it was handed)",
      tl.returncode == 0 and "tile none" in tl.stdout and all("tile=none" in ln for ln in tl.stdout.splitlines() if " row " in ln))
    for args, say in (([], "usage"), (["-"], "usage"), (["-", "0"], "must be above 0"), (["-", "-3"], "must be above 0"), (["-", "9999"], "at most 600"), (["/nonexistent.xclbin", "1"], "cannot open")):
        r = run(args, timeout=20)
        c(f"probe tool: {' '.join(args) or 'no arguments'} is refused (exit 2), by name, and prints no row", r.returncode == 2 and say in r.stderr and " row " not in r.stdout, f"rc {r.returncode}: {r.stderr[-150:]}")
    narrow = probe_lib("fp128")
    if narrow is None:
        skip("probe tool, the library without fp256", _PROBE_BUILDS.get("fp128:why", "no build"))
        return out
    exe2, p2 = build(narrow, "rate-probe-fp128")
    if p2.returncode != 0:
        c("probe tool: it compiles against a library built without fp256", False, p2.stderr[-300:])
        return out
    nr = run(["-", "0.01"], exe_=exe2)
    v, why = rp_parse_ok(lambda: L.parse_rate_probe(nr.stdout, nr.returncode))
    c("probe tool: against a library with no fp256 (-DCFT_MAX_FORMAT=2) the seven fp256 rows are REFUSED by the library's own name, CFT_ERR_UNSUPPORTED, never timed - and not a failure: exit 0, the other 21 timed",
      v is not None and v.ok and nr.returncode == 0 and v.counts == {"rows": 28, "timed": 21, "refused": 7, "red": 0}
      and [r["format"] for r in v.extra["rows"] if "refused" in r] == ["fp256"] * 7 and all(r["refused"] == "CFT_ERR_UNSUPPORTED" and "rate" not in r and "software backend" not in r["why"] for r in v.extra["rows"] if "refused" in r), why or nr.stdout[-200:])
    return out


def group_probe(env: Env, src: str = HERE) -> list:
    """Parcel TP: the probe leg in the dry run (the quad's five legs, the single's and the deep's, off and on), what it does when the card misbehaves, once an image a
    process, the deadline's estimate, and the tool itself on the software backend."""
    return (scn_rate_probe(env, src) + scn_rate_probe_off(env, src) + scn_rate_probe_failures(env, src) + scn_rate_probe_once(env, src) + scn_rate_probe_deadline(env, src) + group_probe_tool(env, src))


def group_testfiles(env: Env, src: str = HERE) -> list:
    """Parcel TG (2026-10-23): the report's own test (hw/test_card_stress_report.py) and the nightly page's (hw/test_card_stress_progress.py) are run
    as processes of their own and their results made this suite's checks, after the controls that show the checks able to fail. Their real-file checks
    read CARD_STRESS_RESUME_RUN (the report's) and CARD_STRESS_PROGRESS_RUNS (the page's), skip by name without them, and the skips are this suite's."""
    return (test_file_controls() + test_file_checks("report test", os.path.join(src, "test_card_stress_report.py"), "report test")
            + test_file_checks("progress test", os.path.join(src, "test_card_stress_progress.py"), "progress test"))


def run_group(name: str, results: list) -> None:
    bad = [(n, d) for n, ok, d in results if not ok]
    for n, ok, d in results:
        check(n, ok, d)
    print(f"{name}: {len(results)} checks, {len(bad)} failed")


# the groups of main()'s table (the scenarios), which --skip-groups may name; the groups that run in-process first (parsers, commands, standin), the
# report and the plants are not skippable
SKIPPABLE_GROUPS = ("normal", "cadence", "fail", "timeout", "deaf", "nodevice", "cardlost", "stopfile", "deadline", "rotation", "diskfloor", "guard", "sweep",
                    "disagree", "telemetry", "build", "buildreal", "internal", "signal", "torn", "disable", "sweepall", "pool", "seeds", "trees",
                    "items", "chunk", "records", "notes", "resume", "wide", "probe")


def skip_groups_checks(src: str = HERE) -> list:
    """--skip-groups (2026-10-22): the stage's way of skipping, by name, the groups that cannot be trusted on a loaded Windows desktop. Run as a process on a
    group that starts no driver: the skipped groups print a SKIP line with the reason and no group line, the exit status is 0, and a name that is not a group is
    refused with exit 2 before anything runs."""
    out: list = []

    def c(n, ok, d=""):
        out.append((n, bool(ok), d))

    why = "a reason of the caller's: it is printed beside each name"
    e = dict(os.environ, CARD_STRESS_TEST_ROOT=ROOT)
    base = [sys.executable, "-B", "-I", os.path.join(src, "test_card_stress.py")]
    p = subprocess.run(base + ["--only", "parsers,stopfile,guard,pool", "--skip-groups", "stopfile,guard,pool", "--skip-why", why, "--no-plants"],
                       capture_output=True, text=True, env=e, timeout=300)
    names = [ln.split("  SKIP  ", 1)[1].split(" - ", 1)[0] for ln in p.stdout.splitlines() if ln.startswith("  SKIP  ")]
    c("skip groups: the groups named are SKIPPED, each by name with the caller's reason, in the form the runner counts (a line whose first word is SKIP), "
      "and not run (no group line of theirs, no driver started); the group that was not named ran; the exit status is 0",
      p.returncode == 0 and names == ["stopfile", "guard", "pool"] and all(f"  SKIP  {g} - {why}" in p.stdout for g in names)
      and not re.search(r"^(stopfile|guard|pool): \d+ checks", p.stdout, re.M) and re.search(r"^parsers: \d+ checks, 0 failed", p.stdout, re.M)
      and "3 skipped" in p.stdout, f"rc {p.returncode}: {p.stdout[-300:]}")
    q = subprocess.run(base + ["--only", "parsers", "--skip-groups", "stopfile,nosuchgroup", "--no-plants"], capture_output=True, text=True, env=e, timeout=120)
    c("skip groups: a name that is not a group is refused by name (exit 2) and nothing runs, so a typo cannot skip or run the wrong group",
      q.returncode == 2 and "nosuchgroup" in q.stderr and "parsers:" not in q.stdout, f"rc {q.returncode}: {q.stderr[-200:]}")
    return out


def main() -> int:
    if os.environ.get("CARD_STRESS_NESTED_PROBE"):
        # stage_guard_checks asked the runner for the cardstress stage while a card user was alive: it must have skipped. If it did not, this
        # suite is the stage's, started inside a suite - it ends here, at once, and the probe goes red
        print("card-stress test: refusing to run inside a stage probe (CARD_STRESS_NESTED_PROBE)")
        return 3
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    want = lambda g: only is None or g in only
    # --skip-groups a,b --skip-why TEXT: groups that are SKIPPED, by name and with that reason, in the output the runner counts as inner skips. verify/run.sh's
    # cardstress stage passes the timing groups on Windows (stopfile, guard, pool: see SKIPPABLE_GROUPS). A name that is not a group is refused, so a typo
    # cannot leave a group running that was meant to be skipped, or skipped that was meant to run.
    skipped_groups: set = set()
    if "--skip-groups" in sys.argv:
        skipped_groups = {g for g in sys.argv[sys.argv.index("--skip-groups") + 1].split(",") if g}
        unknown = sorted(skipped_groups - set(SKIPPABLE_GROUPS))
        if unknown:
            print(f"card-stress test: --skip-groups names {', '.join(unknown)}, which is not one of {', '.join(SKIPPABLE_GROUPS)}", file=sys.stderr)
            return 2
    skip_why = sys.argv[sys.argv.index("--skip-why") + 1] if "--skip-why" in sys.argv else "named by --skip-groups"
    tmp = tempfile.mkdtemp(prefix="card-stress-test-")
    env = Env(tmp)
    t0 = time.time()
    try:
        if want("parsers"):
            run_group("parsers", group_parsers())
        if want("commands"):
            run_group("commands", group_commands() + skip_groups_checks())
        if want("standin"):
            run_group("standin", standin_alive_checks())
        for gname, fn, posix_only in (("normal", scn_normal, False), ("cadence", scn_cadence, False), ("fail", scn_fail_and_parse, False),
                                      ("timeout", scn_timeout, False), ("deaf", scn_deaf, True),
                                      ("nodevice", scn_nodevice, False), ("cardlost", scn_cardlost, False),
                                      ("stopfile", scn_stopfile, False), ("deadline", scn_deadline, False),
                                      ("rotation", scn_rotation, False), ("diskfloor", scn_diskfloor, False),
                                      ("guard", scn_guard, False), ("sweep", scn_sweep, False),
                                      ("disagree", scn_disagree, False), ("telemetry", scn_telemetry, False),
                                      ("build", scn_build_refusals, False), ("buildreal", scn_buildreal, False),
                                      ("internal", scn_internal_error, False), ("signal", scn_signal, True),
                                      ("torn", scn_torn_tail, False),
                                      ("disable", scn_item_disabled, False),
                                      ("sweepall", scn_sweep_all, False),
                                      ("pool", group_pool, False), ("seeds", group_seeds, False),
                                      ("trees", scn_trees, False),
                                      ("items", group_items, False), ("chunk", group_chunk, False),
                                      ("records", group_records, False), ("notes", group_notes, False),
                                      ("resume", group_resume, False), ("wide", group_wide, False), ("routine", group_routine, False), ("slowslice", scn_m3q, False), ("probe", group_probe, False),
                                      ("testfiles", group_testfiles, False)):
            if not want(gname):
                continue
            if gname in skipped_groups:
                skip(gname, skip_why)
                continue
            if posix_only and not POSIX:
                skip(gname, "needs POSIX (SIGTERM can be ignored; Windows has no such signal)")
                continue
            run_group(gname, fn(env))
        if want("report") and hasattr(env, "normal"):
            run_group("report", scn_report(env))
        if want("plants") and "--no-plants" not in sys.argv:
            plants(env)
    finally:
        rmtree_force(tmp)
    print(f"card-stress test: {CHECKS} checks, {len(FAILS)} failed, {len(SKIPS)} skipped, {time.time() - t0:.0f} s")
    for f in FAILS:
        print("  FAILED:", f[:300])
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
