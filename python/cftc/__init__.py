# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
"""cftc: the compiler from the language's systems to segment images.

The language (docs/LANGUAGE.md; cft_golden.lang) is defined golden-first,
and its reference interpreter, lang.run, is the definition of correct.
This package compiles a system's step graph to a sequencer image that a
tile can run - and is held to that interpreter on seq.py, bit for bit,
FLAGS included, the way program.c is held to seq.py.

    import cftc
    c = cftc.compile_file("programs/systems/lorenz63-rk4-fp64.cftl",
                          steps=100)
    c.files()       # {name: bytes}: .cfta, .cftp, .bank, .half.bank,
                    # .manifest.json, .graph.json, and the intention-out
    c.write("out")

What it writes, for a stem (the source's name without .cftl):

  <stem>.cfta            the program as text; asm.py assembles it
  <stem>.cftp            the image: asm.assemble of the .cfta
  <stem>.bank            every param's default and every const an
                         instruction addresses, each rounded once, and the
                         sign-flipped slots of the one fold (lower.py)
  <stem>.half.bank       every h-scaled slot exactly halved, every other
                         the same - for a step-halving estimate; only
                         when some slot scales with h
  <stem>.manifest.json   names to slots, the h-slots, each constant's
                         exact value, encoding, flags and relative error,
                         the time shift, the capacities used, the counts
  <stem>.graph.json      the step graph's canonical bytes
  <stem>.canonical.cftl  the intention-out: the canonical form
  <stem>.math.txt        the intention-out: the mathematical form

Every refusal is the language's Refusal (cft_golden.lang), by name. An
InternalError is a defect in the compiler, never a property of a source.

VERSION is cftc's OUTPUT version (C4, 2026-10-02): bumped with any change
to the bytes cftc writes for some source, and recorded, version by
version, with the SHA-256 of every committed compiled file
(programs/systems/cftc-outputs.txt; outputs.py; the lang stage's leg F).
1 is every cftc from L2 (2026-10-01) until the record began, never
bumped; 2 is the manifest's cost note restated as measured (C4); 3 is
the routines: a source that divides or takes a root at run time, which
2 refused, compiles (C4); 4 is the call loop: a step whose routines,
inlined, would pass 32,768 instructions, which 3 inlined whole, runs
batches of them in loops (C4); 5 is revision 8's three targets built in
(TG, 2026-10-06): a manifest's accepted_by names those of u50-rev8,
u50-rev8-quad and u50-rev8-deep its image fits, and the cost note of an
image holding a routine no longer says that no tile has revision 8's
R24, which stopped being true when rev8a was built (2026-10-06). 5
writes the same images, banks and text files as 4; only manifests moved.
6 is the math library's six (M1's build, item 4, 2026-10-15): a source
that names exp, expm1, exp2, log, log1p or log2 - at run time, or folded
where its operand is a constant - which 5 refused `math-library`,
compiles, each run-time call an inlined routine, mathlib.py's fragment.
For a source 5 compiled, 6 writes the same images and banks as 5, and
the same text files but for the .cfta's note on a bank word with three
or more owners: 5 joined them with "and" throughout, and 6 writes a list
("a word of div, sqrt and the call loop"), which only a looped image
holding both division and root meets - no committed file is one. Its
manifests say version 6 and, for such an image, the .cfta's new hash;
nothing else in them moved. That is what parcel MC measured, by its
verifiers and the lead (docs/VALIDATION.md, 2026-10-16, "M1's build,
fifth wave, closed: cftc compiles the six"): the 31 committed sources
and the hard-workload pack's 21 at both trees, only each manifest's
version line moving, and two generated sets, 110 sources (272 compiles)
and 182 cases a tree, which differ by exactly that note; beyond those
sets it is believed, not shown. 7 is the math library's sin, cos and
tan (M2's build, 2026-11-02; the language at 1.2): a source that names sin,
cos or tan - at run time, or folded where its operand is the constant 0 -
which 6 refused, compiles, each run-time call an inlined routine,
mathlib.py's fragment. For a source 6 compiled, 7 writes the same
images, banks and text files as 6, and its manifests say version 7;
nothing else in them moved (a manifest's routines block carries the
three's own sentence only where its step holds one of the three). That
is what parcel M2C measured (docs/VALIDATION.md, 2026-11-02, "cftc
carries sin, cos and tan"), at both trees: the 43 committed sources
outside the hard-workload pack (42 images, only each manifest's version
line moving, and one refusal, identical) and 330 compiles of 110
generated sources without sin, cos or tan (256 images, 41 of them
looped, only that line moving, and 74 refusals, identical). The pack's
21 sources were not compiled at both trees, and for them, as for any
other source outside those sets, it is believed, not shown (2026-11-02).
8 is the math library's atan, asin, acos and atan2 (M4's build, 2026-11-11;
the language at 1.3): a source that names any of them - at run time, or
folded where its operands are the constants atan(0), asin(0), acos(1) and
atan2(0, c) for c >= 0 - which 7 refused, compiles, each run-time call an
inlined routine, mathlib.py's fragment; atan2 is the second routine of two
inputs, y then x, after division. For each source of the sets measured
below, 8 writes the same images, banks and text files as 7, and its
manifests say version 8; nothing else in them moved (a manifest's routines
block carries the four's own sentence only where its step holds one of the
four). That is what parcel M4C measured, at both trees (the base
21b98aec's and its tip, the language's 1.3 merged): the 51 .cftl files
committed at 21b98aec outside the hard-workload pack (55 at the tip, the
phase follower's sources and canonical forms added; 153 compiles on sw,
u50-rev8 and u50-rev7 at 3 steps: 122 images, only each manifest's version line moving, and 31 refusals,
identical) and 330 compiles of 110 generated sources without the four
(226 images, 20 of them on sw looped, only that line moving, and 104
refusals, identical; the generated sources are tools of the parcel's
scratch, not committed). The pack's 21 sources were not compiled at both
trees, and for them, as for any other source outside those sets, it is
believed, not shown (2026-11-11).
9 is the math library's pow, powr, pown, rootn and compound (M3's build,
2026-11-24; the language at 1.4): a source that names any of them - at run
time, or folded where its operands are constants that give an exact value -
which 8 refused, compiles, each run-time call an inlined routine,
mathlib.py's fragment; pow and powr are routines of two inputs, x then y;
pown, rootn and compound take an integer constant n, the second operand of
their node, which keys the fragment (an instance a distinct n: `pown(3)`)
and is in no bank slot; the exponents 2, 1 and -1 of pow, pown and rootn
are written as one multiplication or division before the lowering; and
compound at fp32 compiles as the other four do (the triple word, parcel
M3F3's). For
each source of the sets measured below, 9 writes the same images, banks and
text files as 8, and its manifests say version 9; nothing else in them moved
(a manifest's routines block carries the five's own sentence, and
instance-keyed entries, only where its step holds one of the five, and
`lowering.rewritten` only where a rewrite was made). That is what parcel M3C
measured at both trees (the base f7a1ce95's python and the tip's, the
language's 1.4 merged): the 55 .cftl files committed at f7a1ce95 outside
the hard-workload pack (165 compiles on sw, u50-rev8 and u50-rev7 at 3
steps: 124 images, only each manifest's version line moving, and 41
refusals, identical; the 26 committed manifests of programs/systems/compiled
and compiled-tangent change in that line alone, and the atmosphere
reference adds 16 files) and 440 compiles of 110 generated sources without
the five (330 on the three targets and 110 on sw with the call loop's
constant lowered to 400: 362 images, 25 of them looped, only that line
moving, and 78 refusals, identical; the generated sources are the
generators of programs/lang_check.py at fixed seeds - corpus_texts(40),
g_routine 25, g_six 20, g_three 13 and g_four 12 - and the script is a tool
of the parcel's scratch, not committed). The pack's 21 sources were not
compiled at both trees, and for them, as for any other source outside those
sets, it is believed, not shown (2026-11-24).

A format override: compile_text and compile_file take `fmt`, a format's
name, which replaces the value of the source's `format` statement
(lang.compile_text's `fmt`; `--format` on the command line). The system
is compiled at that format; the manifest's "source" says so, and an
override equal to the declared format changes no byte. Certificate
version 2's wider-source run compiles a source one format up with it
(docs/studies/CERT-V2.md, 8.4).

compiler_id() - `--compiler-id` on the command line - is the build id of
the repository cftc runs from, in libcft's grammar (cft_build_id(),
docs/HOSTAPI.md): host/tools/gen_build_id.sh's own answer, run on that
repository, or `unknown`. It is provenance, which varies with the
checkout, so no file cftc writes carries it.

A run-time division or square root - the language's div and sqrt (L4) -
is a ROUTINE (C4): a tile has no such instruction, so each node is
inlined where it stands as divfull's or sqrtfull's own instructions,
relocated and specialised at the program's attribute
(cft_golden/routines.py), run in a quiet region, then a RAISE of a word
holding exactly the operation's flags (revision 8's flag control,
docs/SEQUENCER.md R24). inline.py expands them for the allocator, which
gives their registers and spills around them; their raw words are bank
slots of their own (lower.py); the internal check holds each to its
fragment, taken from the golden model (check.py). Such an image needs
FLAG_CONTROL, CAPS2[14], which the software targets and revision 8's
three (u50-rev8, u50-rev8-quad and u50-rev8-deep, built in at version
5) publish: each compiles it, and libcft's software backend runs it.
Revision 7's targets refuse it `target-feature`, the sentence naming the
built-in targets that publish the bit. A bank the routines' words would
take past 512 is `bank-capacity`. Until C4 such a system was refused
`runtime-routine`, a name that went with it.

The math library's exp, expm1, exp2, log, log1p and log2 (M1's build,
items 3 and 4, 2026-10-15), its sin, cos and tan (M2's build), its
atan, asin, acos and atan2 (M4's build) and its pow, powr, pown, rootn and
compound (M3's build) are routines too: each run-time node is inlined as
its fragment, which the golden model's generator builds (cft_golden/mathlib.py; routines.fragment
hands it out by name), quiet, then a RAISE of its flag word - its
operation's IEEE flags in [4:0] and, where its in-lane test cannot decide
the last bit, the MARK in [7], which marks the lane (R23's [7],
STATUS[6]): the lane's value is then the routine's best guess, which the
definition replays (docs/LANGUAGE.md, "A marked lane"). The eighteen's
words are bank slots of the routine kind as division's are, after them in
the twenty's one order (routines.ROUTINES, the language's: div, sqrt, the
six, sin, cos, tan, atan, asin, acos, atan2, pow, powr, pown, rootn,
compound); the internal check holds
each instance to its fragment and each fragment to its routine's
statement (routines.invariants), division's and root's C4's, the six's
widened, and the three's, the four's and the five's the six's under live
caps of their own (routines.LIVE_CAP: 23, 26, 17 and 16 at fp32, fp64,
fp128 and fp256 for each of the three; 25, 15, 15 and 15 for atan, 25, 16,
16 and 16 for asin and acos, 31, 19, 19 and 19 for atan2; pow 32, 30, 30
and 30 and powr 29, 23, 22 and 22 at the same four formats, pown 21, rootn
19 and compound 22 at fp64, fp128 and fp256). atan2, pow and powr are the
routines of two inputs besides division: atan2's fragment's inputs are
(y, x) and pow's and powr's (x, y), bound in that order to the node's
operands, so a call loop's record is two slots for each.

pown, rootn and compound are keyed by an INTEGER n, the second operand of
their node in the language: a const entry of the step graph, read from
its EXACT value (ir.Graph.integer, an int in [-2^63, 2^63 - 1]; the
encoding at fp32 and fp64 does not carry it), dropped from the lowered
node's operands - so it is in no bank slot, unless the same entry is read as
a value elsewhere - and kept as the node's n (lower.LNode.n). A routine
instance is (op, n), spelt `pown(3)`: a distinct n is a distinct
fragment, hash-consing key, bank words, manifest entry and call loop
batch, and instances are in the routines' order and n signed within an op.
The exponents 2, 1 and -1 are REWRITTEN before the lowering (ir.REWRITE):
pow(x, 2) and pown(x, 2) are x * x, pow(x, 1), pown(x, 1) and rootn(x, 1)
x * 1, pow(x, -1), pown(x, -1) and rootn(x, -1) 1 / x, in the step's
nodes and in a tangent section's, bit for bit and flag for flag the
node's golden function (python/tests/test_cftc_pow.py), and the manifest's
graph_by_op stays the graph's, with `lowering.rewritten` saying what was
written. powr, rootn(x, 2), compound(x, 1) and pow(x, 1/2) are not
rewritten. All five are built at fp32 (the triple word, parcels M3F1's,
M3F2's and M3F3's; pow keeps 32 values live, past the allocator's 29, powr 29,
pown 28, rootn 27 and compound 32, so a caller spills at once beside a pow or
a compound call); NOT_BUILT_FP32 is empty, its mechanism kept
(refuse_unavailable) for a name the math library does not build at fp32, and a
test holds it to what mathlib builds. sin's and cos's fragments hold two MIN and two MAX (their
clamp), asin's and acos's one of each and atan's and atan2's one MIN,
against bank words (MEASURED at the four formats under rne), which no
other routine does: the emitter writes them, the assembler takes them and
the internal check holds them as any instruction (python/tests/
test_cftc_trig.py, test_cftc_invtrig.py). A
function of a constant folds in the language, exactly, or is refused there
by name, and so compiles as the constant it is. The generator derives its
constants through mpmath, so on a host without it a source whose graph
holds a run-time node of the eighteen is refused `routine-unavailable` - by
name, never an ImportError or an internal error - after the refusals that
depend on the arguments alone
(segment-steps, target-format, a run value's) and before anything builds
a fragment, so before `target-feature`, which reads the built image: on
a revision-7 target without mpmath that source is `routine-unavailable`,
and with mpmath `target-feature`. That is the one refusal that depends on
the host (refuse_unavailable, below). From M1's build, item 3, until
item 4 this compiler refused every source naming one of the six, at run
time or folded, by an interim name, `math-library`; it went with item 4,
as `runtime-routine` went with C4.

Known limit: a call keeps its fragment's values in registers, so the
values the step keeps live beside it compete for the allocator's 29
(r3 to r31, regalloc.REGS) with them. The first value spilled beside a
call comes at 30 less the routine's live cap, counted in other values
live: with 7, 4, 13 and 14 at fp32, fp64, fp128 and fp256 for each of
sin, cos and tan (live 23, 26, 17 and 16), where exp's come with 11 at
fp32 and 19 at the other formats (live 19 and 11, scheduled). MEASURED at
every k from 0 to 20 with the construction `next x = f(x) + y0 + ... +
y(k-1); next y(i) = y(i) * x` (program.spill_slots), 2026-11-02; at fp64
from k = 19 the allocator's chosen candidate pins no component and
spill_slots reads 0 again, the loads and stores of the homes being the
cost (python/tests/test_cftc_trig.py holds the thresholds). For the four
(M4's build) the same rule holds, MEASURED at every k from 0 to 20 in the
same way (atan2's construction adds a second operand's own state, `next x
= (x / w) + y0 + ... ; next w = w * x`, the division swapped for atan2):
the first spill comes at k = 15, 14, 14 and 11 at fp64, fp128 and fp256
for atan, asin, acos and atan2, and at k = 5 at fp32 for atan, asin and
acos (live 15, 16, 16 and 19 at fp64 to fp256, 25 at fp32 for those
three). atan2's fp32 fragment keeps 31 live, past the allocator's 29
registers, and the image spills at k = 0 (2 slots; MEASURED, it compiles,
passes the internal check and runs as the golden function), then one more
a value to k = 14, then 2 again from k = 15 (python/tests/
test_cftc_invtrig.py holds every vector).

A step whose routines, inlined, would pass 32,768 instructions - a
revision-7 tile's instruction memory, a constant of the compiler's that
no target is read for (callloop.CALL_LOOP_ABOVE; Logan's rule,
2026-10-02) - runs batches of them in CALL LOOPS instead: one copy of a
routine in a REPEAT over records in the scratch, the largest batch first,
until the step fits or none is left (callloop.py). A batch of one call
is never looped, since its loop would only add the loop's instructions to
its one copy; so a step whose routines sit one to a batch - a chain of
divisions, each reading the last - is compiled inlined past the
constant: the software targets, whose instruction memory is unbounded,
take it, and so do revision 8's, which hold 2^24 instructions
(verifier-VC4's 180 chained divisions: 34,201 instructions a step,
inlined); revision 7's targets refuse it
`target-feature` first, as they refuse every image with a routine; and
a target that publishes flag control and holds fewer instructions than
the image refuses it `program-capacity`, by name - revision 8's three
do, for an image past their 2^24 instructions. python/tests/
test_cftc.py holds that refusal at revision 8's targets' fields with
the instruction capacity one under an image's size, rather than by
compiling an image past 2^24 instructions. A loop keeps every call's operands and
results in the scratch across it, where inlining consumes each as it
goes, so it can need far more slots than the inlined step: verifier-
VC4's source of 32,769 instructions loops one batch of 170 calls into
653 slots and is refused `scratch-capacity` on sw's 256, where one
instruction shorter it compiles inlined in 171. That is the rule's
consequence, not a defect of it: such a source compiles for a deeper
scratch (sw:1024 or any deeper sw:N, or revision 8's targets at 4,096
and 8,192 slots, the image the same bytes), or under the
constant with fewer routine calls a step. Measured on planar N bodies
under rk4 at fp64 (C4's ledger, 2026-10-02): at N = 8 the step, 40,477
instructions inlined, loops the first two stages' 56 divisions and is
31,342 written and 41,957 run (+3.7%), 3.5% more of the model's cycles a
step at sixteen beats, in 243 scratch slots for 220. Where inlining fits
too (N = 6 and 7, the loop forced), one loop adds 3.5% to the cycles
(3.6% to the instructions run), two 6.4% to 6.6% (6.7% to 6.8%) and all
four 7.8% to 8.2% (8.4% to 8.7%), while the image shrinks by 22%, 45% and
89% to 90%.

A system with tangent vectors (docs/LANGUAGE.md, "The variational
equations") compiles the same way: its step graph is version 2, read by
ir.py into an extended state - the state, then each vector's components,
which is the lane block [state | v | w | lane params] - so the image
carries the tangent's operations beside the step's, every value homed or
pinned like a state component. The manifest names the vectors and their
slots; Compilation.scratch_block and run take `tangents`. The schedulers
gain one candidate for such a graph only, the interleaved walk
(schedule.py), which keeps the stage values a tangent reads in registers.

Known limit: the choice between candidates reads no capacity - fewest
instructions a step first, then one-beat cycles - so for Lorenz-96 at
N = 40 with two, three or four tangent vectors the older orders' fewer
instructions win at more scratch (450 slots at T = 2, which no 256-slot
target holds; 5,288 instructions and 490 slots at T = 3, where the
interleaved walk takes 6,286 and 300). Choosing by the
target's capacity would make the image depend on the target, which this
design rules out: one image, the same bytes, serves every target that
accepts it.

Known limit: compile time grows faster than the step does, roughly with
its square for a wide step - the list schedulers scan their ready set at
every pick, and six candidate orders are scheduled and allocated - and
it depends on the step's shape as well as its size. Measured on the
desktop, niced and in use (2026-10-01): rings of the Lorenz-96 kind
took 0.3 s at 760 nodes, 3.6 s at 3,800, 13.8 s at 7,980 and 58.2 s at
16,796 (verifier-VL2: 15.1 s and 60.5 s for the last two). Another shape
of about the same size, verifier-VL2's 8-component map of 1,050-term
sums, which spills 3,063 values, took about 100 s before the homed
stores were indexed by position and 97.4 s after (verifier-VL2's
figures): the index did not change it.
"""

import hashlib
import re
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

from cft_golden import asm, seq
from cft_golden import lang
from cft_golden.lang import constants as K

from . import callloop
from . import manifest as M
from . import targets as T
from .check import verify
from .emit import assemble, cfta, scratch_declared
from .ir import Graph
from .lower import halve, lower, names_and
from .refusals import NAMES, InternalError, refuse
from .regalloc import best_program
from .schedule import cycles
from .targets import BUILTIN, Target

VERSION = 9               # the output version: the module docstring, outputs.py
MAX_STEPS = (1 << 32) - 1
MAX_WORST = 1 << 40

__all__ = ["BUILTIN", "Compilation", "InternalError", "MAX_STEPS", "NAMES",
           "Target", "VERSION", "compile_file", "compile_graph",
           "compile_text", "compiler_id", "get_target", "lang"]

ROOT = Path(__file__).resolve().parents[2]
_ID = re.compile(r"commit=([0-9a-f]{40}|[0-9a-f]{64}) "
                 r"tracked=(clean|modified) untracked=(none|present)")


def compiler_id_detail():
    """(id, why): the repository cftc runs from, in cft_build_id()'s
    grammar, from host/tools/gen_build_id.sh --print - the one generator,
    run, not restated - or ("unknown", the reason). The repository is
    python/cftc's grandparent; the script says `unknown` itself where
    that is not the top of a work tree, where git is missing or warns."""
    script = ROOT / "host" / "tools" / "gen_build_id.sh"
    if not script.is_file():
        return "unknown", f"no {script.as_posix()} beside python/cftc"
    sh = shutil.which("sh")
    if sh is None:
        return ("unknown", "no POSIX shell (sh) on PATH to run "
                "host/tools/gen_build_id.sh")
    try:
        r = subprocess.run([sh, script.as_posix(), "--print", ROOT.as_posix()],
                           capture_output=True, text=True, timeout=120,
                           cwd=str(ROOT / "host"))
    except (OSError, subprocess.SubprocessError) as e:
        return "unknown", f"gen_build_id.sh did not run: {e}"
    lines = r.stdout.splitlines()
    line = lines[0].strip() if len(lines) == 1 else None
    if r.returncode != 0 or line is None:
        return ("unknown", f"gen_build_id.sh exited {r.returncode}, "
                f"answering {len(lines)} lines: "
                f"{(r.stderr or r.stdout).strip()[:200]}")
    if line == "unknown":
        return ("unknown", "gen_build_id.sh says unknown: `make -C host "
                "print-build-id`, or the header it writes, says why")
    if not _ID.fullmatch(line):
        return ("unknown", f"gen_build_id.sh answered out of grammar: "
                f"{line[:120]!r}")
    return line, None


def compiler_id():
    """The build id of the repository cftc runs from, or `unknown`."""
    return compiler_id_detail()[0]


def get_target(name):
    t = T.get(name)
    if t is None:
        raise ValueError(f"{name!r} is not a target here: "
                         f"{', '.join(T.names())}, or sw:N")
    return t


class Compilation:
    """One system compiled: every output, and what the gate asks of it."""

    version = VERSION

    def file_names(self):
        st = self.stem
        names = [("cfta", f"{st}.cfta"), ("image", f"{st}.cftp"),
                 ("bank", f"{st}.bank")]
        if self.half_bank is not None:
            names.append(("half_bank", f"{st}.half.bank"))
        names += [("manifest", f"{st}.manifest.json"),
                  ("graph", f"{st}.graph.json"),
                  ("canonical", f"{st}.canonical.cftl"),
                  ("math", f"{st}.math.txt")]
        return names

    _TEXT = {"cfta": ("cfta", "ascii"), "canonical": ("canonical", "utf-8"),
             "math": ("mathematical", "utf-8")}
    _DATA = {"image": "image", "bank": "bank", "half_bank": "half_bank",
             "manifest": "manifest_bytes", "graph": "graph_bytes"}

    def _bytes(self, what):
        if what in self._TEXT:
            attr, encoding = self._TEXT[what]
            return getattr(self, attr).encode(encoding)
        return getattr(self, self._DATA[what])

    def file_digests(self):
        return {what: {"name": name,
                       "sha256": hashlib.sha256(self._bytes(what))
                       .hexdigest()}
                for what, name in self.file_names() if what != "manifest"}

    def files(self):
        return {name: self._bytes(what) for what, name in self.file_names()}

    def write(self, out_dir):
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        written = []
        for name, data in self.files().items():
            (out / name).write_bytes(data)
            written.append(out / name)
        return written

    def scratch_block(self, states, lane_params=None, tangents=None):
        """The lane-major block a run takes: each lane's state, then its
        tangent vectors' values in declaration order (a system with
        tangent vectors: `tangents` as lang.run takes them, one list a
        lane of one list a vector), then its lane params (their defaults
        where none are given)."""
        g = self.ir
        if g.T and tangents is None:
            raise ValueError(f"a system with tangent vectors "
                             f"({', '.join(g.tangent)}) needs tangents")
        if not g.T and tangents is not None:
            raise ValueError("this system has no tangent vectors")
        out = []
        for k, st in enumerate(states):
            if lane_params is None:
                lp = [b for _n, _d, b in g.lane]
                if any(b is None for b in lp):
                    raise ValueError("a lane param without a default needs "
                                     "lane_params")
            else:
                lp = lane_params[k]
            tv = []
            if g.T:
                if len(tangents[k]) != g.T or \
                        any(len(t) != g.n_primal for t in tangents[k]):
                    raise ValueError(f"lane {k}'s tangents are not {g.T} "
                                     f"vectors of {g.n_primal} values")
                for t in tangents[k]:
                    tv += list(t)
            out += list(st) + tv + list(lp)
        return out

    def run(self, states, lane_params=None, bank=None, scratch_depth=None,
            streams=None, tangents=None):
        """The image on seq.py: streams +0 unless given, every lane
        active, its own bank unless one is given, at its declared depth
        unless another is given. -> seq.Result."""
        prog = seq.Program.from_bytes(
            self.image, scratch_depth=scratch_depth or self.depth)
        nlanes = len(states)
        a = b = c = [0] * nlanes
        if streams is not None:
            a, b, c = streams
        vals = self.lowered.bank_values() if bank is None else list(bank)
        return seq.run(prog, a, b, c, bank=vals,
                       scratch_in=self.scratch_block(states, lane_params,
                                                     tangents),
                       scratch_depth=scratch_depth or self.depth)


def _param_bits(graph, params, source):
    """{index: (bits, flags, exact)} for run values given by name. Each is
    read by the language itself, as the default of a param of a one-line
    system, so it is exactly what the same text written as a default
    would be - a decimal read exactly, a/b a constant division, never
    binary64 - and refused by the same names. A Python int or Fraction
    is written out exactly first, at any size; a float is refused, being
    binary64 already, and so is text of more than one line."""
    if not params:
        return None
    names = [p[0] for p in graph.param]
    out = {}
    for name, value in params.items():
        if name not in names:
            raise lang.Refusal("unknown-param", f"{name} is not a param of "
                               f"{graph.system}", source=source)
        if isinstance(value, float):
            raise lang.Refusal("param-value", f"{name}'s run value is a "
                               f"Python float, which is binary64 already: "
                               f"give it as text", source=source)
        if isinstance(value, (int, Fraction)) and \
                not isinstance(value, bool):
            value = K.frac_text(value)      # exact, at any size: str() is not
        if not isinstance(value, str):
            raise lang.Refusal("param-value", f"{name}'s run value is a "
                               f"{type(value).__name__}: give it as text",
                               source=source)
        if "\n" in value or "\r" in value:
            raise lang.Refusal("param-value", f"{name}'s run value is more "
                               f"than one line: give a constant",
                               source=source)
        # The one-line system names the param itself, so that a refusal's
        # sentence names it too (it said "v's default" once); its state is
        # a name the value does not use, so that a value naming one is
        # refused as naming something undeclared, not as naming the state
        # of a system the writer never wrote.
        taken = set(re.findall(r"[A-Za-z_]\w*", value)) | {name}
        state = next(s for s in ["x", "y", "z"] +
                     [f"x{k}" for k in range(len(taken) + 1)]
                     if s not in taken)
        system = "runvalue" if name != "runvalue" else "runvalues"
        text = (f"system {system}\nformat {graph.fmt.name}\n"
                f"round {graph.round_name}\nstate {state}\n"
                f"param {name} = {value}\nnext {state} = {state} * {name}\n"
                f"step map\n")
        try:
            g1 = lang.compile_text(text, f"--param {name}").graph
        except lang.Refusal as e:
            shown = value if len(value) <= 48 else \
                f"{value[:24]}...{value[-12:]} ({len(value):,} characters)"
            raise lang.Refusal(e.name, f"--param {name}={shown}: "
                               f"{e.sentence}", source=source) from None
        _n, exact, bits, flags = g1.param[0]
        out[names.index(name)] = (bits, flags, exact)
    return out


def _call_loops(g, pb, src, low0, prog0):
    """-> (lowered, program, looped batches, declined): the step's batches
    looped, the largest first, until it fits CALL_LOOP_ABOVE or none is
    left (callloop.py), lowered again with the loop's step word and, once
    the allocation is chosen, its record bases (callloop.finish). A batch
    is known by its operation and depth, which the fold - the one thing the
    words' room can change - leaves alone. A step with no batch of two
    calls or more has nothing a loop shortens, and stays inlined.

    A batch whose loop body needs more registers than the allocator has
    (callloop.declined: atan2 at fp32) is DECLINED when the loop reaches
    it: it stays inlined, where the allocator spills, the loop goes on to
    the next batch, and the manifest names it (`declined` is its entries).
    One the loop never reached, because the batches before it were enough,
    is no entry: the step is the one it was."""
    sizes = {b.key(): b for b in callloop.batches(low0)}
    keys = [b.key() for b in callloop.by_size(low0)]
    if not keys:
        return low0, prog0, [], []
    low = lower(g, pb, source=src, loop_words=callloop.WORDS)
    by = {b.key(): b for b in callloop.batches(low)}
    taken, declined, looped = [], [], []
    for key in keys:
        d = callloop.declined(low, by[key])
        if d is not None:
            declined.append(d)
            continue
        taken.append(key)
        looped = callloop.select(low, taken, sizes)
        prog = best_program(low, looped=looped)
        if len(prog.body) + 1 <= callloop.CALL_LOOP_ABOVE:
            break
    if not taken:
        return low0, prog0, [], declined
    callloop.finish(low, prog, src)
    return low, prog, looped, declined


# The math library's eighteen (the six, M1's build, item 4, 2026-10-15; sin,
# cos and tan, M2's build; atan, asin, acos and atan2, M4's; and pow, powr,
# pown, rootn and compound, M3's), in the language's order: each run-time node a
# routine whose fragment mathlib.py builds, through mpmath (the module
# docstring). It is cft_golden/routines.py's BUILT, which
# python/tests/test_cftc_trig.py pins it to: a routine left out of this
# tuple would be an ImportError on a host without mpmath, where the rule is
# `routine-unavailable`.
MATH = ("exp", "expm1", "exp2", "log", "log1p", "log2", "sin", "cos", "tan",
        "atan", "asin", "acos", "atan2", "pow", "powr", "pown", "rootn",
        "compound")

# The ones of MATH the math library has not built at fp32, which the compiler
# refuses by name at fp32 and no other format: NONE since parcel M3F3 (pow and
# powr are the triple word, parcel M3F1's, pown and rootn, parcel M3F2's, and
# compound, parcel M3F3's). The table and its mechanism stay, for the next name
# the library does not build at fp32: ONE table, and a test that fails by name
# when mathlib builds one of them at fp32 while this still says it does not,
# and when it is empty while mathlib refuses a name at fp32. A node the
# rewrites take (ir.REWRITE: pown(x, 2), pown(x, 1), pown(x, -1), rootn(x, 1),
# rootn(x, -1)) is a mul or a div by then and is not refused.
NOT_BUILT_FP32 = ()


def math_nodes(graph):
    """The eighteen a step graph holds as run-time nodes, in MATH's order - what
    a compilation of it needs mpmath for. A fold is a constant, and needs
    none."""
    found = set()
    for name in ("field", "step", "tangent_field", "tangent_step"):
        sec = graph.section(name)
        if sec is not None:
            found |= {op for op, _a, _l in sec.nodes if op in MATH}
    return [op for op in MATH if op in found]


def unbuilt_at_fp32(graph):
    """[(op, n)]: the routine instances of NOT_BUILT_FP32 the graph holds at
    fp32 that the rewrites do not take, in the order of the routines and n
    signed - what the compiler refuses there (refuse_unavailable). The graph
    is read through the compiler's own IR, which has the rewrites applied
    (ir.Graph), so that pown(x, 2) at fp32, a multiplication, is none of
    them. Empty at any other format."""
    fmt = getattr(graph, "fmt", None)       # a stand-in graph has none
    if fmt is None or fmt.name != "fp32" or \
            not set(math_nodes(graph)) & set(NOT_BUILT_FP32):
        return []
    g = Graph(graph.to_bytes())
    found = {(op, g.integer(refs[1], f"step node {k} ({op})"))
             for k, (op, refs, _l) in enumerate(g.nodes)
             if op in NOT_BUILT_FP32}
    return sorted(found, key=lambda e: (NOT_BUILT_FP32.index(e[0]), e[1]))


def refuse_unavailable(graph, source=None):
    """`routine-unavailable` where the graph holds a run-time node of
    NOT_BUILT_FP32 at fp32 that the rewrites do not take - FIRST, before the
    test below, which needs no import - or a run-time node of the eighteen
    and mpmath does not import here: the routine's fragment cannot be built
    on this host (the module docstring). Otherwise nothing. Line None: the
    cause is the host or the format, not a line of the source."""
    unbuilt = unbuilt_at_fp32(graph)
    if unbuilt:
        names = names_and(f"{op}({n})" for op, n in unbuilt)
        them = "it" if len(unbuilt) == 1 else "them"
        refuse("routine-unavailable",
               f"this system computes {names} at run time at fp32, where "
               f"the math library has not built {them} (the clause of "
               f"NOT_BUILT_FP32, kept for a name the library does not "
               f"build at fp32), and is refused by name. "
               f"At the other formats the same source compiles; at fp32 an "
               f"exponent the compiler rewrites (pown(x, 2), pown(x, 1), "
               f"pown(x, -1), rootn(x, 1) and rootn(x, -1)) compiles as the "
               f"one multiplication or division it is",
               source=source or "<graph>")
    ops = math_nodes(graph)
    if not ops:
        return
    try:
        import mpmath  # noqa: F401
    except ImportError:
        refuse("routine-unavailable",
               f"this system computes {', '.join(ops)} at run time, and the "
               f"compiler inlines each as its routine, whose fragment the "
               f"math library's generator builds (python/cft_golden/"
               f"mathlib.py), deriving every constant through mpmath - which "
               f"is not installed here; lang.run needs it for these nodes "
               f"too. On a host with mpmath the same source compiles, or is "
               f"refused by another name, such as target-feature",
               source=source or "<graph>")


def compile_graph(graph, steps, target="sw", stem="system", source=None,
                  source_bytes=None, params=None):
    """Compile a checked step graph (lang.StepGraph) into its outputs."""
    src = source or "<graph>"
    t = get_target(target)
    if isinstance(steps, bool) or not isinstance(steps, int) \
            or not 1 <= steps <= MAX_STEPS:
        refuse("segment-steps", f"a segment is one REPEAT of 1 to "
               f"{MAX_STEPS:,} steps, and {K.shown(steps)} was given",
               source=src)
    if graph.fmt.name not in t.formats:
        refuse("target-format", f"{graph.fmt.name} is not carried by "
               f"{t.name}, which carries {', '.join(t.formats)}",
               source=src)
    c = Compilation()
    c.stem, c.source, c.steps, c.target = stem, src, steps, t
    c.graph = graph
    # a format override, where the source declares another format: the
    # graph is at the override (lang.compile_text's fmt); the manifest and
    # the .cfta say so. One equal to the declared format is no override.
    own = getattr(graph, "source_format", None)
    c.format_override = (own, graph.fmt.name) \
        if own is not None and own != graph.fmt.name else None
    c.graph_bytes = graph.to_bytes()
    c.source_sha256 = (hashlib.sha256(source_bytes).hexdigest()
                       if source_bytes is not None else None)
    g = Graph(c.graph_bytes)
    c.ir = g
    pb = _param_bits(graph, params, src)
    # the one refusal that depends on the host, before anything builds a
    # fragment (the module docstring)
    refuse_unavailable(graph, src)
    low = lower(g, pb, source=src)
    half = halve(low, src) if low.h_slots else None
    prog = best_program(low)
    c.looped, c.declined = [], []
    if low.routines and len(prog.body) + 1 > callloop.CALL_LOOP_ABOVE:
        low, prog, c.looped, c.declined = _call_loops(g, pb, src, low, prog)
        half = halve(low, src) if low.h_slots else None
    c.lowered, c.program = low, prog
    # a step's instructions as it runs them: its call loops' bodies once a
    # call (equal to the step's length where it has none), as the loader
    # counts the worst case
    run_step = prog.executed()
    c.worst_case = (len(prog.prologue) + 1 + steps * run_step
                    + len(prog.epilogue) + 1)
    if c.worst_case > MAX_WORST:
        refuse("loader-bound", f"{steps:,} steps of {run_step:,} "
               f"instructions is {c.worst_case:,} instructions at worst, and "
               f"the loader's bound is 2^40 on every device", source=src)
    c.depth = scratch_declared(prog.slots_used)
    meta = {"stem": stem, "source": src, "target": t.name,
            "source_sha256": c.source_sha256 or "(none: a graph)",
            "format_override": c.format_override}
    c.cfta = cfta(low, prog, steps, meta)
    c.image_obj = assemble(c.cfta, stem)
    c.image = c.image_obj.to_bytes()
    c.bank = low.bank_bytes()
    c.half_bank = low.half_bank_bytes()
    feats = [T.ASM_FEATURE.get(f, f) for f in c.image_obj.features()]
    feats.append("SCRATCH_STRICT")
    c.features = [f for f in T.FEATURE_BITS if f in feats]
    missing = [f for f in c.features if f not in t.features()]
    if missing:
        why = ""
        if "FLAG_CONTROL" in missing:
            # the built-in targets that publish the bit, read from the
            # table, so that the sentence names where the image can go
            have = [n for n, b in T.BUILTIN.items()
                    if "FLAG_CONTROL" in b.features()]
            takers = have[0] if len(have) == 1 else \
                f"{', '.join(have[:-1])} and {have[-1]}"
            why = (f": it raises its routines' flags ("
                   f"{names_and(low.routines)}) through revision 8's "
                   f"flag control, QUIET, ENDQUIET and RAISE, which the "
                   f"built-in targets {takers} publish")
        refuse("target-feature", f"the image needs "
               f"{', '.join(f'{f} ({T.CAPS_PLACE[f]})' for f in missing)}, "
               f"which {t.name} does not publish{why}", source=src)
    if len(c.image_obj.insns) > t.max_insns:
        refuse("program-capacity", f"the image is "
               f"{len(c.image_obj.insns):,} instructions and {t.name} holds "
               f"{t.max_insns:,}", source=src)
    if prog.slots_used > t.scratch_depth:
        held = f"{g.n_primal} state"
        if g.T:
            held += (f", {g.T * g.n_primal} for {g.T} tangent "
                     f"vector{'s' if g.T > 1 else ''}")
        refuse("scratch-capacity", f"this program needs {prog.slots_used:,} "
               f"scratch slots a lane ({held}, {len(g.lane)} lane params, "
               f"{prog.spill_slots} spills) and {t.name} has "
               f"{t.scratch_depth:,}", source=src)
    verify(low, prog, c.image, steps, half)
    seq.Program.from_bytes(c.image, scratch_depth=c.depth)
    c.cycles_one_beat = cycles(prog.body, 1)
    c.cycles_sixteen_beats = cycles(prog.body, 16)
    c.accepted_by = M.accepted_by(g.fmt_name, c.features,
                                  len(c.image_obj.insns), prog.slots_used)
    # The intention-out, and its first check. A failure here is a defect -
    # in L1's renderers or in what the compiler handed them - and never a
    # property of the source the writer gave: so it is an InternalError,
    # even where reading the canonical form back raises the language's
    # Refusal (verifier-VL2 planted a renderer fault; it stopped the
    # compilation as a refusal, exit 3, until this was so).
    try:
        c.canonical = lang.render_canonical(graph)
        c.mathematical = lang.render_math(graph)
        back = lang.compile_text(c.canonical, f"{stem}.canonical.cftl")
    except Exception as e:                       # noqa: BLE001
        raise InternalError(f"the intention-out failed, rendering it or "
                            f"reading the canonical form back "
                            f"({type(e).__name__}: {e})") from None
    if back.graph.to_bytes() != c.graph_bytes:
        raise InternalError("the canonical form, read back, is not the same "
                            "step graph")
    c.manifest = M.build(c)
    c.manifest_bytes = M.dumps(c.manifest)
    return c


def compile_text(text, steps, target="sw", source="<text>", stem=None,
                 params=None, fmt=None):
    """Compile a system's text: a str, or a file's bytes - which is how a
    caller holding a file should pass it, as lang.compile_text takes it.
    A text-mode read turns a lone CR into a line end before the
    language's character rule could refuse it (D1's finding, the rule
    L1 adopted); bytes reach the rule whole, and the source's SHA-256 is
    of those bytes. `fmt`, a format's name, overrides the source's
    `format` statement (the module docstring)."""
    system = lang.compile_text(text, source, fmt)
    raw = bytes(text) if isinstance(text, (bytes, bytearray)) \
        else text.encode("utf-8")
    return compile_graph(system.graph, steps, target,
                         stem=stem or "system", source=source,
                         source_bytes=raw, params=params)


def compile_file(path, steps, target="sw", stem=None, params=None,
                 source=None, fmt=None):
    p = Path(path)
    data = p.read_bytes()
    system = lang.load(p, fmt)
    name = stem or (p.name[:-5] if p.name.endswith(".cftl") else p.stem)
    return compile_graph(system.graph, steps, target, stem=name,
                         source=source or p.as_posix(), source_bytes=data,
                         params=params)
