# Card day

The plan for the day the U50C goes in a slot. It is written down so
the day executes a script rather than improvises, and so the record it
produces is a census rather than a memory.

**The day was 2026-09-08, and this file is kept as the runbook that was
actually followed** - the steps below carry what most of them printed,
and the checklist above them carries the six image pairs staged since.
The run itself is in docs/VALIDATION.md ("card day: first light, and the
published sets match on silicon", and the five pairs after it);
docs/BRINGUP.md carries the gate verdicts and docs/BENCHMARKS.md the
throughput. Read this file as the procedure and those as the record.

The premise: **almost nothing here should be new on the day.** Both
images are built and hashed beforehand, the host library is written and
has already driven a four-tile image under emulation, and the vectors
have existed since before the hardware did. What genuinely cannot be
known until there is silicon is a short list, and the day is about
that list and nothing else.

## What can only be learned on the card

| unknown | why simulation cannot answer it |
|---|---|
| Does it work in real silicon at all | timing closure is a prediction until it is a measurement |
| Real HBM latency and bandwidth | the emulation models are explicitly approximate, and say so |
| Sustained throughput, and where the wall is | the shared-port bound is calculated, not measured |
| The XRT driver stack against a real device | emulation replaces exactly the layer under test |
| Thermals and long-run stability | no model |
| **Determinism across devices** | the claim needs a second machine to mean anything |

Everything else - correctness, flags, partitioning, the ABI, the
opcode set, the rounding attributes - is already checked and should
merely be re-confirmed.

**One near-exception, now retired.** The reduction path (`CFT_SUM`,
`CFT_DOT`) was the newest thing here, and this paragraph used to say
it had never been exercised through a real AXI stack. That is no
longer true: on 2026-08-30 hw_emu at contract 0x500 ran reductions
green on a single tile (64 checks, 0 failed) and on the quad -
including the five-ranges-across-four-tiles case (n=33) that
validates the wave-staging fix, the one bug class that only appears
with more canonical ranges than tiles. Steps 3 and 5 still call
reductions out separately, because they remain the only path where
the element count is an operand rather than a loop bound.

## Before the day

- [x] **DECISION 2026-09-01: the card-day clock is 135 MHz, both
      geometries - EXECUTED the same day.** The measured ceilings are
      ~148 single / ~139 quad (docs/VALIDATION.md, the bracket
      entry), so 135 carries real margin on both instead of the
      quad's nine-picosecond squeak at 130. High-speed testing (145+)
      stays deliberately deferred past first light.

- [x] **THE ROUND-2 PAIR: the single built 2026-09-15 from main
      5b7aa19 at 135 MHz and run on the card the same night; the quad
      closed on the second implementation, 2026-09-16, and ran its
      four-tile legs within two minutes of staging** (`~/cardday-round2`;
      docs/VALIDATION.md, "round 2's card day, second half" and the
      2026-09-16 entries). Sequencer revision 6 - an input block fetched
      through an index table, a per-run lane mask, the beat-wide
      reduction accumulator - VERSION 0xA00, CAPS2[9] and [10], and it
      needs a host at ABI 0.14. Single: kernel margin +0.266 ns, routed
      +0.032. Quad: +0.040 kernel, +0.031 routed, with
      `PLACE_DIRECTIVE=ExtraTimingOpt ROUTE_DIRECTIVE=AggressiveExplore`
      after the default-directive quad missed by 0.363 ns on the
      engine's oldest path (359 minutes wasted, 468 spent well; the
      README in the staging directory says which half used what). The
      single's first gate on the card failed and the RTL was not the
      reason: two host defects (a masked run's stale device copy;
      page-granular buffer capacities), fixed the same night with no
      rebuild. A quad that misses 135 MHz rebuilds at 130 on Logan's
      word (2026-09-16); this one did not need it.

- [x] **THE REVISION-4 PAIR: built 2026-09-12 into 09-13 from main
      f636cf3, both halves at 135 MHz, verified, staged and exercised on
      the card** (`~/cardday-rev4`; docs/VALIDATION.md, 2026-09-13).
      The read-ahead pair plus two capability bits and the guard that
      came with the second: CAPS2[6] SCRATCH_STRICT, so an indexed
      scratch access at or past SCRATCH_D is REPORTED in STATUS[5]
      rather than reduced modulo the depth; CAPS2[7] SCALAR, so
      MODE[18:16] make a, b or c stride-0 and the engine reads ONE BEAT
      instead of n; and a refusal on any non-zero bit in MODE[31:19].
      VERSION stays 0x800 - both bits live inside registers that already
      existed - and it needs a host at ABI 0.12 for cft_run_ex, while
      0.11 and earlier drive everything else on it. **Its quad is the
      thinnest margin in the lineage at +0.022 ns**, met with zero
      failing endpoints of 519,061; the single is +0.210. An image using
      neither flag computes exactly what revision 3 computed, so the
      pair is a superset rather than a different answer. 12,296 checks
      on the card, 0 failed.

- [x] **THE READ-AHEAD PAIR: built 2026-09-09 morning from main 49a9a1b,
      both halves at 135 MHz, verified, staged and measured as each
      landed** (`~/cardday-ra`; docs/VALIDATION.md, the read-ahead
      pair's entry). Revision 3 plus the streaming engine's deeper
      read-ahead: 107 million beats a second a tile with the bus taken
      out, 1.8x the pair below, the same bits; it needs a host at ABI
      0.11 or later, which the box has. Use it for anything that
      needs the rate; its worst path is the sequencer's instruction
      memory now, and thin on four tiles.

- [x] **THE REVISION-3 PAIR: built overnight 2026-09-08 into 09-09 from
      main 99d2700, both halves at 135 MHz, verified, staged and run on
      the card as each landed** (`~/cardday-rev3`; docs/VALIDATION.md,
      the integrator's revision-3 entry). A 256-slot per-lane scratch
      with its per-run block, 16,384 instructions, a 512-entry bank,
      VERSION 0x800, CAPS feature nibble 1111 and CAPS2 - it needs a
      host at ABI 0.10, which the box has. Use it for anything that
      needs revision 3; the two pairs below stay as they were.

- [x] **THE REVISION-2 PAIR: 2026-09-08, from 9c086d3, both halves at
      135 MHz, verified, staged and run on the card the same afternoon**
      (`~/cardday-rev2`; docs/VALIDATION.md, that entry). Thirty-two
      registers a lane, 4,096 instructions, the per-run constant bank,
      VERSION 0x700, CAPS feature nibble 0111 - it needs a host at ABI
      0.9, which the box has. Use it for anything that needs revision
      2; the pair below stays the proven 0x600 pair.

- [x] **THE PAIR FOR THE DAY: 2026-09-07, from ed752dd, both halves
      at 135 MHz, verified and staged** (built on amd-arc-box the
      evening before card day). main as of that evening: IMUL and the
      indexed constants, CAPS publishing the sequencer's capacities and
      both features (so cft-zoom and cft-orbits size themselves and the
      imul cases replay instead of being skipped), the leading-zero
      cone as its own stage (LATENCY 16), ABI 0.8 - the hardware the
      library expects. The 9f73107 recipe: RETIMING=1 + phys_opt, default
      directives. hw/verify-image.sh 8/8 on each; each staged copy
      re-hashed against its manifest's build-time sha256, byte-identical;
      the runner's `images` stage over both: PASS (run
      20260907-213830-ed752dd); `sha256sum -c SHA256SUMS` clean:

          ~/cardday-0907/cft_hw_single.xclbin   one tile,   kernel_wns +0.316  routed +0.055  136 min
          ~/cardday-0907/cft_hw_quad.xclbin     four tiles, kernel_wns +0.067  routed +0.031  267 min
          ~/cardday-0907/SHA256SUMS             (+ both manifests, README)

          single  3870fc4371e63b3390278442897c7d2b3c750d44646339768aa8ff42c0c981e0  35,783,663 bytes
          quad    496f8ac0881581f182b9d95d94b21933881cfd1783e8ea5d3e2fb340d1828307  51,422,147 bytes

      The quad closed with 0 failing endpoints of 984,222 and hold
      +0.009; its worst kernel path (+0.067) runs from the fp256 bank's
      read-delay register into a bank64 lane's s13_tiny, a cross-bank
      path the placer chose, where the 9f73107 quad had +0.143 on the
      LZC-plus-coarse-normalise path the cone stage since removed. The
      single's worst (+0.316, against +0.618 before) is the seedop
      bypass family out of the stream FIFO, 16 to 18 levels. The
      round's hardware cost margin on both halves and both still meet
      135 with room; 130 was not needed. Use this pair FIRST; the
      9f73107 pair in ~/cardday-tip is the fallback, and it lacks
      IMUL, kx and the published caps (the absences listed under step
      2 apply to it, not to this pair). The commits after ed752dd on
      main touch RTL this image does not elaborate (a multi-pass
      counter compare spelled for lint) and comments; `git diff
      ed752dd..HEAD -- rtl/ hw/` shows exactly that, and the manifests
      say `bitstream_sources: rtl/ and hw/ identical to ed752dd`.
      The library on the card host may be newer than the images: ABI
      0.9, the sequencer's revision 2 of 2026-09-08, still accepts
      VERSION 0x600 images and refuses by name any program that needs
      what they lack (thirty-two registers, the per-run bank), and the
      div/sqrt programs and every tool's kernel fit the old limits - so
      nothing on the day changes, and the revision-2 hardware gets its
      own pair after it.

- [x] **The PRIMARY pair until the 0907 pair lands: 135 MHz, staged
      and verified**
      (2026-09-01). Built at 39fc2c0, whose rtl/ and hw/ are
      byte-identical to the b1a014c general-purpose tree (the only
      diff is a soak script that never reaches a netlist) - seed
      opcodes (CAPS bit 14), one HBM pseudo-channel per master,
      reductions at 0x500, the bus-fault abort. hw/verify-image.sh
      8/8 on both; staged copies re-hashed against the manifests'
      build-time sha256, byte-identical:

          ~/cardday-135/cft_hw_single.xclbin   kernel_wns +0.255
          ~/cardday-135/cft_hw_quad.xclbin     kernel_wns +0.042
          ~/cardday-135/SHA256SUMS             (+ both manifests)

      Note the quad's margin: +0.042 ns at 135 against +0.009 at
      130 - the router given a realistic target closed HIGHER with
      MORE slack, which is the met-target-slack lesson from the
      ceiling bracket paying out in the right direction.

      The STATUS[3] precision-refusal and the sequencer post-date
      these images and are in main only.

      So does the sequencer's bank fix (40149b1, 2026-09-02): an image
      built between the sequencer's arrival and that commit fails
      every program on a banked device - all three operand reads left
      through one master bound to one HBM pseudo-channel. The staged
      135 and 130 pairs predate the sequencer entirely and are not
      affected. Candidates from the tip - seed ROM as case tables, the
      round stage precomputed - are building as quads at 135 on both
      hosts with 130 queued behind; a case-ROM single is routing.
      Whichever closes goes through hw/verify-image.sh and SHA256SUMS
      before it is called a pair, exactly as above.

      The single half is staged (2026-09-02, evening): built at
      0e7264e, 135 MHz, `RETIMING=1` (which retimed nothing:
      docs/VALIDATION.md, 2026-10-12), kernel WNS **+0.433** (where the
      same clock had +0.045 before the case-table ROM), verify-image
      8/8, copied and re-hashed against the manifest's build-time
      sha256, byte-identical:

          ~/cardday-tip/cft_hw_single.xclbin    kernel_wns +0.433
          ~/cardday-tip/SHA256SUMS              (+ manifest, README)
          sha256 6e6d878d129c746902ddb1a6f6df0067eecd6fb87f8c1c2b1828a894020d401c

      It carries the sequencer's bank fix and the seed ROM as case
      tables, not the round-stage precompute (9f73107). Its quad is
      the open half: the tip quads at 135 on both hosts, 130 behind.

      The quad half closed the same evening (2026-09-02, 19:13): 9f73107,
      135 MHz, RETIMING=1 + phys_opt, routed WNS +0.018 with 0 failing
      endpoints, kernel WNS **+0.143**, verify-image 8/8, re-hashed
      against its manifest after the copy, byte-identical:

          ~/cardday-tip/cft_hw_quad.xclbin      kernel_wns +0.143
          ~/cardday-tip/SHA256SUMS              (single + quad + manifests)
          ~/cardday-tip/REPRODUCED.txt          (the second host's copy, hashed)
          sha256 fef73969f505960908e92dd29521f4ef4783745499cd70f20aacf33ab49d1a55

      The box rebuilt the same image independently (2026-09-02, 19:39):
      sha256 86ef3739...b5e7d, 51,286,329 bytes, verify-image 8/8; its
      BITSTREAM section is byte-identical to the staged copy's after the
      .bit header's three timestamp bytes. Either copy is the quad;
      REPRODUCED.txt records both hashes and the section hash.

      The single half followed from the same tree (2026-09-02, 20:48,
      the desktop's WSL, 1h32m): 9f73107, 135 MHz, RETIMING=1 + phys_opt,
      routed WNS +0.055 with 0 failing endpoints of 572,783, kernel WNS
      **+0.618** (worst path the seedop bypass into s0_byp_d, 15 logic
      levels), verify-image 8/8, re-hashed after the copy:

          ~/cardday-tip/cft_hw_single.xclbin    kernel_wns +0.618
          sha256 afc483e2e78e09f870c0a1f95d270d7959b068f78e030b67950d0c70092dfda4

      It replaces the 0e7264e single (kernel +0.433), kept beside it in
      prev-0e7264e/; SHA256SUMS covers the pair and both manifests. The
      pair is one tree, and the first pair with the sequencer in both
      halves.

      FIRST fallback: the 130 MHz general-purpose pair at b1a014c in
      `~/cardday-ms` (single +0.220, quad +0.009, verified 8/8),
      identical hardware one notch slower.

      SECOND fallback: the 130 MHz pair at bac9f550 - one AXI master
      per stream, reductions at VERSION 0x500, the bus-fault abort,
      both closed with hbm_aclk clean at 450.0:

          ~/cardday-130b/cft_hw_single.xclbin   one tile,   kernel_wns +0.271
          ~/cardday-130b/cft_hw_quad.xclbin     four tiles, kernel_wns +0.019
          ~/cardday-130b/SHA256SUMS             (+ both manifests, README)

      The 53bbba7 pair stays in ~/cardday-130 as the THIRD fallback - shared
      port, no reductions, but the configuration hw_emu validated
      longest. If the new pair misbehaves on silicon, fall back and the
      day still produces first light. Neither set carries the shared
      shifter ladders or the BRAM FIFOs (2026-08-31 work, in-shell
      unproven); the single-channel link.cfg also postdates both.

      Each was checked against the sha256 its own manifest recorded at
      build time, and again after the copy. Re-check on arrival with
      `sha256sum -c SHA256SUMS`; a manifest whose hash does not match
      its file is worse than no manifest, because it would be believed.
- [ ] If the manifest's commit is not HEAD - and it usually will not
      be, because a link takes two hours and work continues - check
      whether that matters rather than assuming it does. The manifest
      now answers this itself, in `bitstream_sources:`, which reports
      whether `rtl/` and `hw/` differ from the named commit rather than
      whether the whole tree does. That distinction is not academic:
      `quad145` was flagged `tree: DIRTY` for host-side files while its
      RTL was byte-identical to its commit. To check by hand:

          git diff <manifest commit>..HEAD -- rtl/ hw/

      An empty diff means the image is HEAD's hardware. So does a diff
      that touches only `synthesis translate_off` regions, since
      nothing inside one reaches the netlist. Rebuilding a good image
      because a documentation commit landed afterwards costs two hours
      and buys nothing.
- [x] `sha256sum` of both xclbins recorded somewhere that is not the
      build box: the 0907 pair's hashes are in this file, above, and
      in docs/VALIDATION.md (2026-09-07 evening).
- [x] `make libcft-test` green on the machine that will host the card:
      amd-arc-box, main 6f100ff, 2026-09-07 18:14 - 1,071,635 cases,
      C and Python the same bits, 10 min, against sets the box
      generated itself (all 168 byte-identical to the desktop's after
      CR stripping). The box has no mpmath and cannot make a venv, so
      the desktop's mpmath 1.3.0 sits in ~/pylib with
      PYTHONPATH=$HOME/pylib; device-test and cft-bench are built there
      against /opt/xilinx/xrt.
- [ ] `bash hw/run-device-test.sh <quad hw_emu image> -q` green, so
      the multi-tile host path is known good before hardware is added
      as a variable. 2026-09-07 evening, on the desktop's WSL against
      a quad hw_emu image of ed752dd: the first run returned 0 after
      five minutes with NONE of device-test's own output and two
      protobuf parse errors at the first host-to-device copy - the
      driver's stale-emulation-state class, or a crash the runtime's
      handler turned into exit 0; not a pass. Not re-run: the single's
      own `-q -n 8` ran 221 min and was still inside fp32 (fma 22,
      sequencer programs 42, composed div/sqrt 50 checks, 0 failed)
      when it was stopped on the morning of card day, because quick
      mode is hundreds of invocations now and xsim charges one to
      three minutes each. The multi-tile host path IS proven another
      way: `-s -n 24` on the quad image passed 98 checks in all four
      formats overnight (docs/VALIDATION.md 2026-09-08). Step 2 with
      the single image and step 3's full matrix cover the rest on the
      card itself.
- [ ] `bash hw/run-device-test.sh <quad hw_emu image> -r` green. NOT
      a pre-day check after all: on 2026-09-07 the gate ran 133 min
      under xsim, about 95 single-element fp32 reductions each
      completing through the real XRT stack with err=000, and had not
      finished the first 16-case block, because every case splits
      into several one-element invocations at about 1.4 min each. The
      full gate is days of simulation; it was stopped, and the
      reductions are proven on the card at step 5 instead. What the
      run did establish: the four-tile image answers through XRT with
      contract 0x600, all four formats, and CAPS publishing 64
      deposits, 1,024 instructions, 256 constants and both feature
      bits, and the library refuses the over-size programs by name. The
      reduction path is the newest hardware and the only one where the
      element count is a real operand rather than a loop bound, so it
      is the one most worth having proven before the card is also a
      variable. NOTE: this needs an image at contract 0x500 or later -
      every emulation artifact built before 2026-08-30 reports 0x410
      and predates reductions entirely, so it will report the opcode
      group as absent rather than fail.
- [x] `xbutil examine` shows the card, and `Above 4G Decoding` is on
      in the host BIOS (BRINGUP.md gate 0). Done 2026-09-08: the card
      showed as the golden image first, was flashed to
      `xilinx_u50_gen3x16_xdma_base_5` (the base package needs
      `xilinx-cmc-u50` and `xilinx-sc-fw-u50` beside it; `xbmgmt` by
      its full path under sudo; cold boot), and both functions came
      up ready. The 4G setting is the Intel platform's "PCI 64-Bit
      Resource Allocation", enabled by default on this board and
      readable from efivarfs without touching the menu.

## The day, in order

Each step is a gate: if it fails, stop and diagnose rather than
continuing, because every later step assumes the earlier ones.

**1. The card is there.** `xbutil examine`, `xbutil validate`. (On
2026-09-08 `validate` died inside xrt-smi's device-info parser before
any test - "Mac address exceed IP4 maximum value" - a tool bug on this
card; steps 2 to 5 are the stronger check and ran instead.) Record
the shell version, the XRT version and the device BDF.

**2. The image loads.** Use `device-test` with the single-tile image and
`-q -n 8`. The first thing it prints is the tile count, the contract
version and the format mask read from the card's own registers. If
MAGIC is wrong, nothing after this matters.

This step used to justify that with "`cft-selftest` cannot do this (it
opens the software backend)", which was wrong, and wrong in this
document alone: the tool takes `[vector-directory] [artifact.xclbin]`,
its own header names this file as the run it keeps, and **step 4 below
invokes it against an image**. The real reason it is not the tool for
step 2 is cost, not capability - it replays the published sets, about
ten minutes an image (docs/VERIFICATION.md), where step 2 wants the
register identity in a second and wants it before spending anything.

VERSION is a narrower signal than it looks: it guards the REGISTER
MAP, not the feature set, so the host accepts a SET of known versions
and lets CAPS decide what the image can actually do. A version outside
that set means the host does not know how to talk to this image at
all; a known version with a CAPS bit clear means the image simply does
not carry that feature, which is a normal thing for an older
bitstream to say.

Every set staged before the 0907 pair predates 2026-09-07, and three
things landed in the library that day which such an image will show
as absences, all of them normal (docs/HOSTAPI.md, docs/SEQUENCER.md);
the 0907 pair carries all three, and on it none of this applies:

- **CAPS[27:16] reads zero**, so `cft_get_caps` reports the
  sequencer's capacities as unknown and enforces nothing against
  them. The tile still enforces its own 64 deposit slots a lane at
  the header, with STATUS[3] and no message - so a program that
  deposits once an iteration must be sized by hand on these images:
  `cft-zoom --steps-per-call 32`, `cft-orbits --periods 15` (at most
  15 samples a run). On an image that publishes its caps the tools
  do this themselves.
- **CAPS[4] and CAPS[28] read zero**: no indexed constants, no
  `IMUL`. `cft_program_load` refuses an image that uses either,
  naming the instruction, and `cft_supports` answers no for opcode
  30. `cft-enclose` probes and falls back to its chunked shape.
- **The published opcode sets carry 200 `imul` cases each** since
  the opcode was assigned. The replay skips them by name on a device
  that does not publish `IMUL` - one `imul skipped, not on this
  device` line per set, and the case count it prints excludes them -
  rather than failing the set. A run of `cft-selftest` on these
  images should therefore print twenty such lines and a smaller
  count than `make vectors` wrote; a `cft_run failed:
  unsupported` line instead is a library defect, not the card's.

**3. One tile is correct.**

    bash hw/run-device-test.sh ~/cardday-0907/cft_hw_single.xclbin -n 4096

(Run 2026-09-08: 2,258 checks, 0 failed at n=1120, 886 reductions
checks, 0 failed; the `-n 4096` form tripped the partition test's
own coverage check on the tree of the day and was fixed the same
afternoon - docs/VALIDATION.md.)

Full matrix: every format, ten opcodes, five rounding attributes,
against the software backend, plus the boundary sizes. This is the
step that says the arithmetic in silicon is the arithmetic in the
golden model.

Reductions are part of that matrix and run automatically, but they are
worth being able to run alone when something goes wrong, because they
are the only path where the element count is an operand:

    bash hw/run-device-test.sh ~/cardday-0907/cft_hw_single.xclbin -r

One tile means one canonical range and no fold, so a failure here is
the reduction datapath itself rather than the split.

**4. The conformance vectors, on the card.**

    ./host/cft-selftest vectors/out ~/cardday-0907/cft_hw_single.xclbin

(Run 2026-09-08: 168 sets, 1,071,635 cases, all matching, 584 s on
one tile and 587 s on four.)

Every published case replayed through the hardware (1,071,635 over
168 sets from `make vectors` at ABI 0.8, of which the 4,000 `imul`
cases are skipped by name on an image that predates the opcode; the
runner's own census draws larger pools and counts 1.2 million), each
one twice:
element at a time for exact flags, then as arrays (the sets were
regenerated when the seed opcodes joined the contract - regenerate
locally with `make vectors` before the day so the card replays the
current sets). This is the claim the project is for, so it is the
run whose output gets kept. Follow it with the composed divide and
square root - `bash hw/run-device-test.sh <image> -q` includes them -
because on silicon the ~30-invocation sequence costs microseconds,
and that run completes the general-purpose story emulation priced in
days.

Every case is a separate kernel launch in the element pass, so budget for
launch overhead rather than arithmetic - on the order of ten minutes an
image (584 s on 2026-09-08). If it is much slower than that, something is
wrong with the driver path rather than with the tile.

**5. Four tiles are correct, and identical to one.**

    bash hw/run-device-test.sh ~/cardday-0907/cft_hw_quad.xclbin -n 4096

Then the part that matters most: **run the same inputs through the
single-tile image and the quad image and compare the output buffers
byte for byte.** They must be identical. If they are not, the
determinism claim is false in the one way that would be hardest to
notice later.

Reductions carry the sharpest version of that test, and it is worth
doing explicitly rather than trusting the matrix:

    bash hw/run-device-test.sh ~/cardday-0907/cft_hw_quad.xclbin -r

An elementwise op splits across tiles trivially - element i does not
care which tile computed it. A reduction does not: the array is cut
into canonical ranges, one per tile, and the partials are folded on
the host. That fold is only correct if the tree shape is right in two
places at once, so a quad reduction that disagrees with a single-tile
reduction is the partitioning, not the arithmetic.

**6. Throughput.** Now, and not before, measure. Beats per second per
tile, and the four-tile total.

The prediction has moved, so measure against the current one: the
engine now has one AXI master per stream rather than one shared port,
and simulates at **1.25 cycles per beat against the shared port's
~4.4**. That 3.5x is a simulation number against a cooperative memory
model, which is exactly the kind of number a real HBM controller is
entitled to disagree with - so the interesting question is not whether
1.25 survives, but where it lands and whether four tiles scale or HBM
is already the wall. That is the number deciding whether the sequencer
is urgent or merely desirable.

*Measured 2026-09-09, the morning after the revision-3 pair
(docs/BENCHMARKS.md, "The engine, measured"): 59 to 60 M beats a
second a tile at every format against the 108 predicted - 2.25
cycles a beat - and four tiles exactly four times one, byte-identical
to each other and to software. HBM is not the wall; the read path's
own latency is, and a deeper read-ahead is the RTL item that closes
the gap. The staged path through `cft_run` sits a further factor of
three below that, which is the bus.*

**7. Soak.** The same run, repeated, for as long as the day allows.
Every repetition must produce the identical checksum. A determinism
claim that holds for one run and not for a thousand is not a
determinism claim.

## Round 2's additions to the day (2026-09-15)

The round that built the gather, the composed elementwise gather, the
lane mask and the beat-wide accumulator (docs/ROUND2.md) left these for
the card, each a claim a host cannot hold. The image is the round's
merged main at 135 MHz (`KERNEL_FREQ=135000000`, never the script's
default), built once at the end of wave 2.

- **`device-test` with the new legs**, both `-b` and not: the indexed
  program leg's third assertion (`compare_buffers_indexed`) fires only
  where the device reports resident buffers - on the software backend
  it is not counted - and says whether the second run BOUND the table
  rather than staging it again. The first run of that leg on a card is
  the first time that assertion has counted.
- **`host/tools/gathertime.py` at the gravity shape**: one HBM round
  trip a gathered element is the model's prediction (the read side
  keeps one burst in flight); the number goes into docs/ROADMAP.md's
  ask 1 and 4 entries and docs/SEQUENCER.md R16.
- **The composed elementwise run's `bus_out` and STATUS word.** On a
  device the composed route returns `cft_program_run_ex`'s STATUS where
  a dense elementwise run returns the engine's; both are zero on a
  host, so no gate compares them (V2). Run an indexed `cft_run_ex` and
  its dense twin on the tile and compare the words.
- **P3's half-masked probe** (`tb/probe_seq_cycles.py`'s masked rows
  have the model-memory numbers: dense plus four cycles and one read a
  block, all-masked equal to half-masked): on the card the extra read
  is one HBM round trip a block. Measure dense, half-masked and
  all-masked at each format; the mask buys bytes, flags and the early
  exit, never compute, and the card's number is the one docs/ROADMAP.md's
  ask 5 entry wants.
- **P4's segmented timing against the seq6 entry's table**
  (docs/SEQUENCER.md "What it measures"): fp32 `CFT_SUM` 11.3147 -> 1.4152
  cycles a beat marginal on the model; the per-segment flush (~100
  cycles) dominates a short segment, so measure `cft_reduce_seg` at the
  requester's segment lengths as well as whole-array sums.
- **The area column.** V3 measured the mask's logic at +59% of
  `cft_seq`'s own cells after a full yosys pass (before P3's rewrite of
  the block slice); the image's utilisation and WNS say what it cost
  in the shell, and that goes beside the cycle numbers.
- **The under-promising word**: a remote handle publishes its server's
  CAPS2[9] and [10] while both routes are the client's (docs/REMOTE.md);
  a card-backed `cft-serve` fronting a tile without a feature is the
  first place that sentence is reachable.

### Owed to the next card day (added 2026-09-18, after atlas-engine's handoff)

*Paid the same day, 09:11 to 09:16, on Logan's word that the card was
free - every item but the last, and every one as predicted
(docs/VALIDATION.md, "the card half"). Left as written, because the
list is also the recipe: `~/box_handoff_cardcheck.sh <commit>` on the
box runs it.*

Two host defects found on the card by a workload from outside this
project were fixed on 2026-09-18 without a card: the XRT backend is
compiled on the box and the tests run on the software backend, and the
patches themselves were verified on both images by atlas-engine before
they were handed over. What only a card can still say:

- **`device-test -q -n 8` on both round-2 images with the two new
  legs**: the scratch leg's section 2b (an index past the depth under
  `SCRATCH_STRICT`: +0, no store, and STATUS carrying bit 5 - the word
  the XRT backend used to drop) and the program run of 32,768 and
  32,769 lanes with no mask. Expect the round-2 count plus the legs'.
- **The second leg's negative control, which exists only on XRT**: with
  the mask buffer's sizing put back to one beat and `stage_mask`'s
  check left in, the leg must FAIL by name ("a sizing defect in this
  backend") and the process must exit cleanly - a named failure of one
  run where there used to be a corrupted heap. Then restored, green.
- **atlas-engine's program set with the STOCK runner**:
  `python3 run_set.py --runner host/positive-run --device <image>` from
  the handoff's `program-set/`; 140 of 140 on both images, where the
  patched runner and the unpatched library gave 139.
  - On a revision-7 image, whose scratch is 2,048 slots, the same set
    gives **138 of 140, by design**. The two exceptions are `r8-modulo`
    and `r8-strict`, which index slot 256 and beyond. A 256-slot tile
    wraps an index from 256 up or reports it; a 2,048-slot tile does
    that only from 2,048 up.
  - Their expectations were made at 256 slots. On the card each equals
    the software backend opened at the device's depth (`positive-run
    --scratch-depth 2048`), byte for byte, and the same runner gives
    140 of 140 on a round-2 image (docs/VALIDATION.md, 2026-09-29).
- **The photograph through MAIN's library**:
  `python3 host/tests/photograph_check.py --device <image>` on both
  images. atlas-engine's card run matched the GPU on every pass with
  their own patched library; main's fix is the same sizing change, and
  a pass is 1,048,576 lanes - thirty-two times past the boundary the
  old mask buffer overran - so this is also the fix at scale.
- **The reductions' overlap**, still first in docs/ROADMAP.md's debts.
  *Paid too, later the same morning: it was never the tiles. Found by
  reading, proved in a scratch build, fixed and re-measured
  (docs/VALIDATION.md, "the reductions' missing rate" and "the
  reductions' fix").*

### What the card said (2026-09-15, the round-2 single tile; docs/VALIDATION.md has the whole day)

- **The new legs**: green on both images once the tests were right
  for an older image (1ee9189) - and on the round-2 image only after
  TWO host defects the card found, neither in the RTL: a masked run's
  staged deposit window came back holding the previous run's output
  (the tile strobes a masked lane off; the device copy was never the
  caller's - be1ac1f/db085ab stage it first), and buffer-object
  capacities above ~300 lanes corrupted the heap (page-granular
  behaviour behind a beat-granular capacity - d40ad23). device-test
  -n 8 / 336 / 1000 / 4097: 2,248 checks, 0 failed; -b: 729, 0, the
  resident-binds assertion counting for the first time.
- **gathertime at the gravity shape**: 310-340 ns a gathered element
  at every format - one HBM round trip, as R16 predicted; 128 bodies
  fp64 one run 15.6 ms against 127 calls at 26.7 ms (x1.71, the host
  gathers removed as well).
- **The composed route's STATUS word**: compared with the dense run's
  in `compare_indexed_elem` (ce01e41) - equal on the card.
- **The mask's cost**: x1.013 of the unmasked run at 384 lanes, every
  format - one beat read a block and no compute saved, as R17 said.
- **P4's segmented timing**: fp64 E = 1000 x L = 192 sum 2,351 us in
  one call against 91,108 us in a thousand; fp32 1,739 us; fp128
  3,863 us; the whole-array flush dominates below E = 64 (220 us).
- **The area column**: kernel WNS +0.266 ns at 135 MHz for the single
  tile; the quad's is its own entry.
- **The instruments that tell a host defect from a tile defect**, added
  from 2026-09-18 to 2026-09-28
  - `CFT_XRT_REDUCE_BC` (2026-09-18): what the XRT reduction paths do
    with the `b` and `c` buffers a reduction never uses. Unset, they are
    allocated and never written; `poison` fills them with 0xFF - a NaN
    at every format - and uploads them, which is how to ask a NEW image
    whether its reductions still ignore them (`device-test` does it for
    you on an XRT device; by hand, `CFT_XRT_REDUCE_BC=poison
    device-test -r -q <image>`); `zero` is the behaviour before that
    date, for an A/B timing. Under `CFT_XRT_TRACE` each reduction launch
    says which it did.
  - `CFT_XRT_TILE_ORDER` and `CFT_XRT_PROGRAM_CUTS` (2026-09-25): the
    scheduler's placement fuzz (backend_xrt.cpp, run_job). `seed:<N>`
    on the first permutes which tile runs which task, for every kind
    of run; on the second it re-cuts a program's lanes anywhere - one
    lane, an odd offset, a slice left out - and `skew:<N>` plants a
    one-lane slip, the placement tests' negative control. A card day
    runs device-test's matrix under a few seeds of each and requires
    every leg green, and `skew` red. Both refuse a malformed value by
    name; unset is the default placement.
  - `CFT_XRT_WITNESS` (2026-09-25): the completion witness's planted
    fault (backend_xrt.cpp). `busy-before` makes the first task's tile
    read busy in CTRL before its wave is staged, `busy-after` busy for
    50 ms after XRT's completion (so a witness that did not wait is
    seen not to), `busy-open` (2026-09-26) busy when a handle opens the
    tile; each must be refused by name, with the caller's output
    untouched and the handle - or, for an open, the next open - right
    straight after. device-test asks exactly that on every XRT device
    (`check_completion_witness`, and the open before the handle under
    test exists). The defect the witness exists for cannot be planted
    from a test without poisoning the card for everyone: see "A tile a
    run was abandoned on", below.
  - `CFT_XRT_BIND` (2026-09-26): `decline-outputs` makes a resident
    OUTPUT bind that would allocate, fill or re-window a device copy
    decline and be staged, as one too large for its channel does, so the
    staged collects that write a resident buffer's mirror are reachable
    on a card - device-test's "stale copies" runs its sequences again
    under it, each into a fresh buffer. An output copy already live at
    the same window is reused, not declined (verifier-V9). A malformed
    value is refused by name.
  - `CFT_XRT_CAPS` (2026-09-28): the image identity's two refusals,
    planted at open (backend_xrt.cpp). `plant-differ` gives tile 1 a
    CAPS word one bit off tile 0's, so `cft_get_image_id` refuses the
    image as mixed; `plant-unreadable` makes tile 1's CAPS read throw,
    so it refuses it as unreadable. Each refusal's sentence names the
    plant. Only the identity's record sees the planted word: a planted
    handle computes exactly as an unplanted one, and `device-test -i`
    holds its decode equal. It needs two tiles; on one it does nothing.
    `device-test -i` plants both on handles of its own, and a value set
    from outside reaches the handle under test, whose identity leg must
    then FAIL, unless the run was told to expect that refusal
    (`--expect-refusal mixed|unreadable`). A malformed value is refused
    by name at open, before anything is loaded.
- **A tile a run was abandoned on** (found 2026-09-25): a run that
  outlives `CFT_TIMEOUT_MS`, or a process killed mid-run, leaves its
  tile running after XRT has aborted the command, and until the image
  is reloaded XRT can report LATER runs on that tile - any process's -
  complete early. Before 2026-09-25 those came back wrong with rc 0; the
  library now refuses them by name ("was still running it", "is running
  work this process did not start"). Two rules for a card day:
  - **size a leg's wait to its run.** `CFT_TIMEOUT_MS` is one minute by
    default; a leg that can run longer sets it (the scheduler gate's
    one-tile 4,000-step run needed about 110 s and poisoned the next leg
    - docs/VALIDATION.md).
  - **after any timeout, reload the image before trusting a result** -
    load another xclbin, then this one. A load of the same image is a
    no-op, and it cures nothing: after the round's orphan every load was
    logged "xclbin is already downloaded" until the reload at 12:05:26,
    and the program set run through those loads was still wrong in the
    same lanes (docs/VALIDATION.md, 2026-09-28; the journal excerpt is
    `Data/runs/2026-09-25-ode-round/card-witness/journal-probe3-probe4.txt`,
    gitignored).
    `journalctl -k` shows every abandonment as `kds_del_cu_context: 1
    outstanding command(s)`, and a real load as `Config end completed`.
  The witness's card leg makes one on purpose (an fp256 run on tile 1
  with `CFT_TIMEOUT_MS=5000`), requires the refusals while it runs and
  after it ends and no wrong answer anywhere, requires a witness-off
  build to hand back wrong bytes with rc 0 on the same poisoned tile,
  and reloads last.
  - `CFT_XRT_TRACE` (what the tile received, and a pattern in the
  count window's staging pad that the strobes must leave alone),
  `CFT_XRT_MASK_ADDR_OVERRIDE` (does the tile read the mask: a fault
  says yes), `host/tools/maskflags.py` (did the mask reach the lanes:
  FLAGS under poisoned masked lanes) - stay in the tree and belong to
  every card day after this one: read them in the order above, and
  the RTL last.

## Owed to the next card day (added 2026-09-28): identity in libcft

*Paid the same day at 09:59, on the U50 (XRT 2.19), at 082400d: the
script's sixteen checks over both round-2 images, the quick matrix 2,456 of
2,456 after the new load path, and both negative controls red by name.
The records are `Data/runs/2026-09-28-cert-round/card-p2/`, which is not
tracked. What came after it - step 2's two planted refusals, new with
verifier-C3's send-back - was paid at 11:26 the same day, at 4d5d8e4:
seventeen checks, 0 failed, the quad image refusing both plants by name
on its four tiles, and the single image, with one tile, NOT TESTED by
name (`card-p2b/`, beside `card-p2/`). Owed again after P2c, and paid
at 14:13 the same day, at 45898df: twenty-three checks, 0 failed. Step
2's two new per-image lines (the malformed CFT_XRT_CAPS values, the
planted handles' decode) held on both images, and step 3's controls c
and d on the quad: an unexpected refusal failed by name, an expected
one passed by name (`card-p2c/`). Left as written below, because the
list is also the recipe.*

The certificate round's step 2 (docs/ROADMAP.md) gave the library two
identity calls: `cft_build_id()` names the source tree a library was
built from, and `cft_get_image_id()` names the device image by the
SHA-256 of the bytes the XRT backend loaded and by its raw CAPS words
(docs/HOSTAPI.md, "Identity at ABI 0.15"). Everything but the XRT half
is held on the desktop. The XRT half is compiled against XRT 2.14, ran
in hw_emu there (the 0907 quad image), and ran on the card at 09:59:
- the file read once, hashed, and loaded from those bytes, where XRT
  used to read it by path;
- the per-tile CAPS words.

What only a card can say:

    make -C host XRT=1 XRT_ROOT=/opt/xilinx/xrt all device-test
    bash hw/card-identity.sh <image.xclbin> [<another image.xclbin>]

From the root of the branch's checkout, with nothing new written into
the tree since the build: the script takes the tree's build id when it
runs. In order, each step an `ok` or a `FAIL` line:

1. **The build.** device-test links XRT (CLAUDE.md's trap 2). Its build
   id - `device-test --build-id` - equals the tree's
   (`make -C host print-build-id`), and that id names HEAD. On a clean
   tree, equal ids mean the binary is not stale. On a dirty one they
   cannot mean that - two edits of one commit carry one id - so the
   script says so on a NOTE line rather than an `ok`.
2. **Each image.** `device-test <image> -i` exits 0. That is
   device-test's own checks:
   - the digest against its own SHA-256 of the file, the bytes, VERSION,
     and the raw words decoding to the handle's caps and opcode groups;
   - on an image with two tiles or more, both refusals planted through
     `CFT_XRT_CAPS` - a tile whose CAPS differs from tile 0's, and one
     whose CAPS cannot be read - each refused by its own sentence, which
     names the plant (NOT TESTED, by name, on a single tile). The script
     counts those lines;
   - five malformed `CFT_XRT_CAPS` values refused by name at open, and
     each planted handle decoding exactly as the unplanted one. The
     script requires both lines to be shown.
   The digest it prints must also equal `sha256sum` of the file, and its
   bytes `stat`'s, and a manifest beside the image, where there is one,
   must say the same sha256.
3. **The negative controls**, a to c each required to FAIL by name.
   - a. `CFT_DEVICE_TEST_HASH_FILE` makes device-test hash itself in
     place of the image, and its digest check must fail naming both
     digests.
   - b. The script's own comparison, fed another file's digest and two
     empty strings, must refuse both.
   - c. On the first image with two tiles or more, `CFT_XRT_CAPS=
     plant-unreadable` set from outside device-test imitates a CAPS read
     that failed at open, and the identity leg must FAIL it: a refusal
     nobody asked for is a fault, not an answer.
   - d, which must PASS by name: the same kind of refusal told to
     expect - `CFT_XRT_CAPS=plant-differ` from outside, with
     `--expect-refusal mixed`, as a genuinely mixed layout is run.
4. **Two images**, when given: two digests, each its own file's. So the
   digest follows the image loaded.
5. **The open the digest changed still runs**: `device-test <image> -q
   -n 8` exits 0.
6. **A remote handle to a card-backed server**: `cft-serve --artifact
   <image>` on loopback, and `device-test cft://... -i` must see the
   remote handle refuse by name, even though the server holds an image.
   The server is stopped by PID.

Steps 1 to 4 and 6 open images and read registers, and start no run on
a tile. Step 5 is the quick matrix, 2,456 checks on the quad image, and a
run there can time out like any other: if one does, reload the image
before trusting anything after it (a load of the image already loaded
is a no-op, and cures nothing). Keep the script's output with the day's
record: the digest it prints is the "xclbin sha256" below, measured by
the library itself.

## Owed to the next card day (added 2026-09-28): the segment runner

*Paid the same day, from 15:21 to 15:23, on the U50 (XRT 2.19), at
99f1b43: card-segrun.sh 8 checks of 8. The gate gave 295 of 295 with
the certificates made on the quad's four tiles and 295 of 295 on the
single, and the negative control failed the device lines by name. The
records are `Data/runs/2026-09-28-cert-round/card-p3/`, which is not
tracked. It ran again at 4eed552, eb2d1ae and d4abe2a, P3b's three
answers (not at ff7ff7b alone), 8 of 8 each time,
the gate on each image 373 of 373 at 4eed552, 382 of 382 at eb2d1ae,
and 384 of 384 at d4abe2a, nothing skipped (card-p3b/, card-p3b2/ and
card-p3b3/, beside card-p3/). Left as written below, because the list
is also the recipe.*

The certificate round's step 3 (docs/ROADMAP.md) is `cft-segrun`
(docs/CERTIFICATES.md, "The segment runner"). It is held on the
desktop's software backend and through a loopback server. It is built
with XRT=1 against XRT 2.14 in WSL. It had not run on a tile when this
was written. What only a card can say:

    make -C host XRT=1 XRT_ROOT=/opt/xilinx/xrt all device-test
    bash hw/card-segrun.sh <image.xclbin> [<another image.xclbin>]

From the root of the branch's checkout, with python3 on PATH (the golden
model needs the standard library only). In order, each step an `ok` or a
`FAIL` line:

1. **The build.** cft-segrun links XRT. Its build id is the tree's, and
   names HEAD, with a NOTE on a dirty tree for the reason step 1 of the
   identity leg above gives.
2. **Each image.** `device-test <image> -i` names the image: VERSION,
   CAPS, tiles and formats, with `sha256sum` of the file. Then
   `host/tests/segrun_check.py --device <image>`, with those as what
   every certificate's device lines must say:
   - the three ODE programs at fp64 and fp256, certified on the tile,
     keyed and open, each with a half-step run, and at fp64 a wider fp128
     run (left out, on a NOTE line, for an image without fp128);
   - `flagstep`, whose segments raise flags and a STATUS the ODE
     programs never do (a NOTE, NOT TESTED, if the image refuses it);
   - since P3b, `lorenz63-rk4` at fp64 once more, its half-step run
     entered from a state of its own;
   - each certificate accepted by the golden reader, byte for byte the
     golden writer's from the initial states, its boundary files the
     golden chain's, and accepted by the golden audit, in full and
     sampled - all but that last one, which the audit must refuse
     `aux-start`;
   - each made again on the software backend, every run block byte for
     byte the card's;
   - on the software backend, the gate's refusals, and since P3b's
     send-backs its memory checks: what a run beside the main run costs,
     and what the trial costs the runs, each the least `ulimit -v` found
     by bisection. At eb2d1ae the first alone took about 22 s on the
     box, the gate going from 54 and 51 s to 76 and 75 s (card-p3b/,
     card-p3b2/).
3. **The negative control.** Handed device-test's own SHA-256 as the
   image's, the gate must fail the device lines by name.

Every segment is a run on a tile. If one times out, reload the image
before trusting anything after it. `device-tiles` is held here and
nowhere else: the software backend and a software server have one tile,
so a writer that wrote 1 without asking the library passes every
desktop check (P3's plants, 2026-09-28).

## The long run (added 2026-10-16): `hw/card-stress.sh`

Logan's word, 2026-10-16: a long stress test of the card, cycling across all its capabilities
and keeping metrics, from the evening of the 16th until Monday morning, weighted toward the
four-tile quad and using the time for lengthy sweeps. Until then the card had short legs, one
image at a time, and two soaks that each drive one artifact. `hw/card-stress.sh` is the driver.
It is written and dry-run (docs/VALIDATION.md, the entry "the long-run stress driver, parcel
ST"); **it had not touched the card when this was written, and the lead's smoke below is its
first card run.** Agents never run it: it opens the card.

**What it does.** Rotates through revision 8's three images (default weights quad 4, single 1,
deep 1), and on each visit runs a battery of the card's own legs and then fills the rest of the
cycle with slices of the native-oracle soaks. Opening an image is switching to it: `cft_open`
loads the xclbin through XRT (`host/src/backend_xrt.cpp`, `cftx_open`), so there is no program
step. XRT treats loading the xclbin already there as a no-op, which is why a tile left running
by an abandoned run is cured by loading another image and then this one (docs/HOSTAPI.md, "A tile
a run was abandoned on") and why the failure policy does exactly that. **Since 2026-10-20** the
47 host items among the scripts' 90 sweep items (libcft's host code, which no tile computes) do not use the
card at all: a pool of CPU jobs runs them beside the whole run, and the card's sweep takes the 43
tile items only ("The host pool, the seeds, and coverage per tree" below). **Since 2026-10-21** the
catalog has 35 more, the coverage wave's hard-case and class-level items (125 in all: 65 tile and 60 host), and
the driver can write its finished slices as signed records and run its sweep at a larger pass size ("The
coverage wave in the driver", below, after "The soak at a larger pass size").

### Start, stop, read

```
# from a clean checkout at the commit under test, on amd-arc-box, in tmux (or: setsid nohup ... &)
bash hw/card-stress.sh --quick                              # the smoke
bash hw/card-stress.sh --until "2026-10-19 08:00" --out /data/card-stress-1016   # the long run
touch /data/card-stress-1016/STOP                           # stop: ends after the leg running
cat  /data/card-stress-1016/status.txt                      # now, any time
python3 hw/card_stress_report.py /data/card-stress-1016     # the report, any time (also report.txt)
```

- **Before the long run, `make vectors` in that checkout** (added 2026-10-16, after
  verifier-VST): the `selftest` leg replays `vectors/out`, which is gitignored, so a clean
  clone lacks it, and the leg would then end as a failed leg (status `fail`: cft-selftest prints
  '0 cases checked' and 'CONFORMANCE FAILED: ...' and exits 1) at every third visit of each
  image: a loud failure, never a false pass. `make vectors` writes only ignored paths, so the
  tree's build id stays clean; check it with `sha256sum -c SHA256SUMS` run in `vectors/`. The
  first long run's clone had it made by the lead before its first `selftest` leg. **Since
  2026-10-22 the driver checks it itself** (KL-44): when the selftest leg is in the battery and
  its tool was built, the build step refuses the run, by name, exit 3, before any leg - `vectors_out_missing`
  (no `vectors/out`), `vectors_out_mismatch` (a file `vectors/SHA256SUMS` lists is missing or differs; the files
  are named) or `vectors_out_unheld` (the tracked record `vectors/SHA256SUMS` cannot be read, is malformed or lists nothing, so there is
  nothing to hold it to). The first says `make vectors`, which regenerates `vectors/out` and writes nothing else (`make -n vectors` shows
  `--out vectors/out`). The second cannot tell a differing `vectors/out` from a tracked record that was changed (a well-formed line with a wrong
  hash), and `make vectors` cannot clear a changed record, so it names both remedies, each with its condition: `make vectors` if `vectors/out`
  is what differs, `git checkout -- vectors/SHA256SUMS` if `git status` shows the record changed. The third says the checkout alone, because
  `make vectors` writes `vectors/out/SHA256SUMS`, a different file, and would not restore the tracked one.
  It makes nothing (the driver never writes into the checkout), and it hashes what `sha256sum -c --quiet
  SHA256SUMS` does, in Python, so the same check runs on the Windows desktop. A battery without the leg (`--quick`,
  `--legs` without it), a build that disabled it, and a dry run say in the build step why they did not look.
- **Pre-flight, optional** (and, since 2026-10-22, a stage of the gate: `bash verify/run.sh --only cardstress`, in
  `--budget gate` and the full census, not in `quick`; it is SKIPPED by name, with the pids, while another process
  on the system uses the card, which is what the guard refuses on): `bash hw/test-card-stress.sh --no-plants` runs the driver's dry-run
  tests (the verdict parsers on real logs, the scheduler, the battery's cadence and the legs it leaves out (since 2026-10-27), the failure policy, the guard, the
  sweep's resume, the host pool, the seeds, the trees, the resume per tree class, the items, the pass size, the records, the report, the report's own test and the nightly page's (`hw/test_card_stress_report.py` and `hw/test_card_stress_progress.py`, the `testfiles` group since 2026-10-23: each file's skips are passed on by name, and their real-copy checks need `CARD_STRESS_RESUME_RUN` and `CARD_STRESS_PROGRESS_RUNS`), and under POSIX the real `make` in
  a scratch copy) on the box, with no card and no XRT: about 10 minutes under WSL and 11 under Git
  Bash (2026-10-21, with the coverage wave's groups: 644 s under Git Bash and about 600 s under WSL, read off the clock; 2026-10-20, before them: 448 s and 553 s, and a busier desktop made a Git
  Bash run 636 s; 2026-10-22, with parcel P5's checks, 929 checks in 583 s under WSL niced in a built clone (at `542adb53`), and 898 checks in 1,264 s
  under Git Bash on a loaded desktop (the stage's first run there, at `df20ba19`), 13 of them failed there, ten of those timing checks the PowerShell
  listing below stalled; with those three groups skipped, as the gate's stage does on Windows, 853 checks in 599 s and none failed (at `a8de4401`)), on a desktop other sessions share, and it must be run alone on the host (two drivers at once see each other's
  stand-ins as card users: the guard scans every process of the WSL distro, or of the Windows desktop, it runs in, so two suites in
  one distro make each other's drivers refuse to start, `guard_refused`, exit 2 - found by parcel SR2, 2026-10-21). **On Windows the
  guard's process listing is a PowerShell call (`list_processes`, which `find_card_users` and the scheduler's runner import), and on a
  loaded desktop it stalled for about two minutes at a time (MEASURED 2026-10-22, parcel P5: the suite's stopfile scenario failed in the
  same way with the base's driver code, its log's gap before the next leg 117 s; the stage's Windows run lost 10 timing checks of
  stopfile, guard and pool to it): a known limit of the driver on Windows, where the nights do not run it, and the reason the gate's
  `cardstress` stage skips those three groups there, by name (`--skip-groups`).** `--no-plants` leaves out the negative controls, which take about
  one and a half to two times as long as everything else together (the whole suite is 29 minutes under WSL: 1,761 s on 2026-10-21 with 130 plants, parcel DR4's; 27 minutes, 1,636 s, with 115; 22.5 minutes before). The runner and the pythons
  the suite itself starts run with `-B` (`-I` ignores `PYTHONDONTWRITEBYTECODE`); the report script
  the driver starts for itself does not, so a run in the tree under WSL still leaves one git-ignored
  card_stress_lib file in hw/__pycache__ unless that variable is set.
- **The smoke (`--quick`)**: every leg once on each image (quad, single, deep), short slices;
  exit 0 only if every leg passed (a leg skipped by name, with its reason, is not a failure).
  **Estimated** at 24 to 28 minutes on the card, from the 2026-10-06 card times where there are
  some (card-segrun 169-185 s an image, device-test's three matrices about 2, 11-14 and 2 s, the
  acceptance set 371-384 s for 20 entries so about 40 s for the two the smoke runs) and guesses
  where there are none (api-test, `dt-i`, `seq-check` at 60-120 s, the sweep's slices, an image
  load): COMPUTED and BELIEVED, not measured. If it runs past 30 minutes, those are the suspects.
  Outside the estimate: the host build (`make -C host XRT=1 ...`, once) and, if
  `--rev8-images` holds no cache, the revision-8 entry's 51 s compile on the quad. Since
  2026-10-20 the smoke's revision-8 leg on the quad also runs one routine entry, about 10 s
  (COMPUTED from the lead's 57 s for six), inside the estimate's margin. With `--sweep-items` the
  smoke sweeps the tile items named, not its own four (the sweep paragraph below). **Its four on
  the quad are now `sqrt32-rne`, `rint32-rne`, `div32-rne` and `rint64-rne`**: tile items only (the
  fourth was `nextup32`, a host item), so each soak tool is still shown once. **The host pool
  serves three host items once each in the smoke** - `nextup32`, `conv32to64-all` and `rem32`,
  2^18 each, or the host items named by `--sweep-items` - as CPU jobs beside the card's legs, and
  the run waits for them before it ends: seconds, not minutes (COMPUTED: `rem32`, the slowest of the
  three, runs 0.46 M/s in the study, so its 2^18 cases are 0.6 s), inside the estimate.
- **The long run** needs `--until` (the box's local time). Use a **new `--out`** (default
  `~/card-stress-out/<stamp>-<commit>`; put it on `/data`) **outside the checkout** - files in the
  tree make it untracked, which changes the build id `hw/card-segrun.sh` asserts, so the driver
  refuses an `--out` inside it that git does not ignore - and a checkout nobody else touches:
  the driver builds the tools from it once and `hw/card-segrun.sh` asserts at every run that
  the tools' build id names HEAD, and the driver stops (`tree_moved`) if HEAD moves.
  `--resume --out DIR` continues a run (the sweep's state is read back from `metrics.jsonl`, each slice
  counted in the tree class it ran in - a tile item's by the rtl/ tree, a host item's by the host/ tree and the
  compiler, as the report keys them: "The resume counts per tree class", below; a
  last line torn by a killed run is kept beside it as `metrics.torn-<time>.txt` and cut off, and
  the run records a `torn_tail` event).
- **Stop**: `touch $OUT/STOP`, or SIGTERM or SIGINT once. It ends **after the leg running**,
  never in the middle of one (an abandoned card run poisons its tile until an image reload);
  a sweep wave in flight finishes. A second signal terminates the legs running. Closing the
  terminal does not stop it (SIGHUP is ignored). A stale `STOP` at the start is refused.
- **Read**: `status.txt` (rewritten after every leg: time, cycle, image, totals by image,
  consecutive card failures, an `images` line (since 2026-10-22: what each image's manifest said, below), the last telemetry
  and the host's load, the sweep's coverage and
  rates, the host pool's line, a `resume` line when a resume left slices out of its counts, the deadline), `driver.log` (what the driver said), `metrics.jsonl` (the record),
  `logs/` (each leg's log: a passing leg's gzipped, a failing leg's whole), `STOPPED.txt` (why,
  when the policy stopped it), and the report. **What the smoke should print**: for each image
  `leg dt-i on <image>: pass`, and `build step image <name>: ok - ... equal to SHA256SUMS`; at the
  end `card-stress ends: quick_done (exit 0)`. Read `status.txt`'s `telemetry` line (values, or
  "no values parsed" with the error) and its `sweep` rates: those are the two things the
  dry run could not test against the real tools. **The telemetry line, since 2026-10-22** (KL-39; it printed `None`
  for the time and the first six values of the sample, which were the first report's rails): `telemetry  <the
  sample's time> (<what took it>[, <image>]): <up to twelve values>; N more value(s) in metrics.jsonl` - the
  temperatures first, then the power the card draws, then the rest in the record's order - and an HBM temperature of
  0 is marked `(no reading)` (below, "The report").

### The legs, the sweep, the records

| leg | command (all under `nice -n 10` and `timeout`) | verdict read | timeout (s) |
|---|---|---|---|
| `api-test` | `api-test` (built with XRT=1) | `api-test: all contract checks passed` | 300 |
| `dt-i` | `hw/run-device-test.sh IMAGE -i` | `N checks, F failed`, "identity holds", the image's SHA-256 and tiles held to the file's | 300 |
| `dt-q8`, `dt-full`, `dt-r`, `dt-b` | `... -q -n 8`; `-n 4096`; `-r`; `-b -n 4096` | `N checks, F failed`, the NOT-lines, "agree on every case that RAN" | 600, 900, 600, 600 |
| `card-segrun` | `hw/card-segrun.sh IMAGE` | `== card-segrun: N checks, F failed` | 1500 |
| `seq-check` | `host/tests/seq_check.py --trials 250 --formats fp32 fp64 fp128 fp256 --device IMAGE` | the device's "agree on every program" line, the program counts | 2400 |
| `acceptance` | `programs/acceptance.py --device IMAGE` | `acceptance: N of M PASS ...; K checks ok, F failed` | 2400 |
| `acceptance-rev8` | `... --set rev8 --legs set --device IMAGE --target T --images DIR --only ENTRIES` (+ `--lib`, naming this tree's host/libcft.so, when ENTRIES has a routine entry, as on the quad) | the same, as `acceptance rev8` | 2400 (+14400 until the workloads' images are cached) |
| `resident`, `selftest` | `cft-resident IMAGE`; `cft-selftest vectors/out IMAGE` (every 3rd visit of an image; the other visits leave it out of the battery, below) | `every row: status clean ...`; `N cases checked` | 600; 3600 |

The timeouts are several times the card times of 2026-10-06 (docs/VALIDATION.md), with a floor.
**A count in a record is a captured group of a line a pattern matched, or it is absent**; a log
no pattern reads is a `parse_error` leg, kept whole, and a log whose exit status contradicts its
verdict is refused the same way. `hw/card_stress_lib.py` holds every pattern, each citing the
printf it matches.

- **Legs left out, and legs skipped** (since 2026-10-27, parcel BC; Logan: "0 skips looks better"). A cycle's battery is **planned for its image
  and visit** (`Driver.plan_battery`), and a leg is **left out** of it - not planned, no leg record, no skip - when its **cadence** (`--every
  LEG=N`; the default is `selftest=3`: it is in the battery of visits 1, 4, 7 ... of an image) says it is not due on this visit, or it **cannot
  apply** to the image (`acceptance-rev8` on the single, where `REV8_ENTRIES` has no entry for its target). The selftest's cadence stays at 3 by
  Logan's word, asked with the lead's figure from the night of 2026-10-26: about 770 s a run, the battery's longest leg, so a run on every visit
  would add about an hour and a half of card time a night. **Nothing left out is silent:** `cycle_start` keeps `battery` (the legs planned) and
  gains `left_out` (each leg left out, with the reason: `every 3 visits of an image; this is visit 2`, or the revision-8 rule's text) and
  `every` (the cadences in force, leg to N); the cycle line of driver.log names them (`..., battery [...], left out: selftest (every 3 visits of
  an image; this is visit 2), sweep ...`); and the report has a section **LEGS LEFT OUT**, built from those records: per leg left out by cadence,
  `selftest: every 3rd visit of an image - ran in 5 cycles, not due in 7`, with the cycles it was due in and did not run in (the deadline's
  estimate skipped it, or the run ended first) said when there are any, and per leg that cannot apply, the image and the reason. "Ran" is read off
  the leg records of the cycles that planned the leg, not off the plan. **Every other skip stays a skipped leg**, named as before, in the legs,
  the totals, the rows and the report's skipped groups: a disabled leg (an optional tool not built or not XRT-linked: planned, and skipped by
  name on every visit), the deadline's estimate, `--quick`'s uncached compile (the deep's), and every entry of an image being an uncached long
  compile. The status file's leg counts are legs alone. A run's `metrics.jsonl` from before the change (a resumed run keeps it) has the old
  records: a `cycle_start` with no `left_out`, and the cadence's and the rule's skips as skipped legs, one group a visit number; the report
  reads them as it always did (MEASURED 2026-10-27: the same text, byte for byte, as 901d067d's report gives, on the lead's five run copies,
  resume-1020 to nightly-1024), says how many cycles did not say what they left out when a file has both kinds, and has no such section for a
  file that has only the old.
- **The revision-8 leg** runs the entries the image is (`--target`): programs/acceptance.py's
  rule puts twenty-one on the quad - nine workloads and the twelve routine entries (the six the math
  library added on 2026-10-19, the four of the radian case, parcel M2A, 2026-11-04, and the two of
  the inverse-trigonometric case, parcel M4A, 2026-11-11) - one on the deep and **none on the single** (where R21 alone keeps a
  workload off the quad, which none does), so the single's battery **leaves the leg out** (since 2026-10-27; before, it was recorded as a skipped
  leg on every visit): `cycle_start` names it in `left_out` with the rule's text, and the report's LEGS LEFT OUT section says so.
  Two entries compile for 40 minutes and 2.2 hours (Gray-Scott extended, the deep's only entry,
  and Riccati extended): **they are left out unless their image and bank are already in
  `--rev8-images`** (default `$OUT/rev8-images`), so by default the quad runs twenty (eight
  workloads and the twelve routine entries) and the deep's leg is skipped, by name, with that reason.
  The driver does not compile them in the background; seed that directory from the lead's W8
  images and it runs twenty-one on the quad and one on the deep. The eight workloads that compile in
  minutes compile once, on the first visit of the quad, and are read back after.
  **The twelve routine entries** (the Lotka-Volterra, diode and culture references of the six,
  the pendulum and the attitude of sin, cos and tan, and the phase follower of atan, asin, acos and
  atan2, each at fp64 and
  fp256: `REV8_ROUTINES` in programs/acceptance.py, the section "The math library's routine entries in the revision-8 set" below)
  have nothing to compile or to cache: their image and bank are committed files under
  programs/systems/compiled-tangent/, which `--images` does not touch, so they never add the
  compile allowance to the leg's timeout. They need libcft's shared library for the mark probe,
  and the leg names this tree's own, host/libcft.so, with `--lib`, rather than leave it to `$CFT_LIB`
  (acceptance.py's default); the build step has already asserted that library is XRT-linked. Of the
  box the twelve ask nothing the driver's build does not already make. They were missing from the
  driver from 2026-10-19 to 2026-10-20: `REV8_ENTRIES` is a table in hw/card_stress.py, and its test
  read `REV8` alone and counted its ten. The test now holds the table to `REV8` and
  `REV8_ROUTINES`, entry for entry and target for target, and goes red on any other `REV8` name in
  programs/acceptance.py that it has not been shown. The six took 57 s on the card (MEASURED, the
  lead's, below); the leg's 2400 s was 5.9 times the quad's fifteen, 353 s for the nine workloads
  (2026-10-12) and 57 s for the six, 410 s (COMPUTED). The four of parcel M2A (2026-11-04) join the
  quad's argv, so it held nineteen, and the 2400 s still covered all ten routine entries: the
  nightly's fifteen took 464.5 s at the median (397.5 to 470.4 s over 188 passes, READ in
  Data/runs/2026-10-12-math-round/box/nightly-1103/run/driver.log, the nights to 2026-11-04), and
  the four's set leg took 64 s on the software backend (MEASURED, 110 checks, unniced, one process;
  the desktop read 4 per cent by Win32_Processor after the next run), against 113 s for the six there (parcel MA); on the card the four are
  ESTIMATED at 40 to 70 s (the six's 57 s, scaled by the software times), so the nineteen at 505 to 540 s
  (ESTIMATE) and the 2400 s 4.4 to 4.8 times that. The four took 64 s on the card (MEASURED, the lead's
  card leg, rev8q, 2026-11-04, below). The first nightly after the merge has the nineteen's figure.
  **Parcel M4A (2026-11-11) adds the follower's two**, so the quad holds twenty-one: the follower's
  images are 7,997 and 8,605 instructions, past a tile's store of 4,096, and stream; their set leg took
  56.1 s (fp64) and 42.5 s (fp256) on the software backend (MEASURED, `--legs set,oracle --only` the two,
  unniced, one process, 118 s the run, the desktop at 100 per cent by `wmic` before it), against the four's
  64 s. The four's card leg took 64 s, the same as their software leg, so the two are ESTIMATED at their
  software 98.6 s on the card, and the twenty-one at 604 to 639 s (the nineteen's 505 to 540 s plus 98.6 s),
  so the 2400 s is 3.8 to 4.0 times that (COMPUTED from the estimate) and still covers all twelve routine
  entries; the card's own figure is the first nightly's
  after the merge. The smoke (`--quick`) runs one of them,
  `lotkavolterra-rk4-tangent-fp64`, beside `phi4_extended_fp64`: about 10 s more (COMPUTED, 57 s
  over six), the routine path on the card in the smoke instead of in the long run's first cycle.
- **The sweep** is hw/run-soak.sh's and hw/run-c5-soak.sh's campaigns - fp32 `sqrt32` under five
  attributes, fp32 `roundToIntegral` under five, `nextUp`, `nextDown`, `logB`, `class`, each over
  all 2^32 encodings; **the exhaustive conversion and scaleB items**, also over all 2^32
  encodings - `conv32to64-all`, `cvtto32-all` under five attributes, `cvtfrom32-all` and
  `cvtfrom64-all` (every 32-bit integer as an i32 and as a u32 source), `scaleb32-all` (every
  encoding against the directed exponent list) and `scaleb32-wide` (every encoding against the 556
  exponents, -278 to 277, that can change a result, and 12 past those edges that must land as
  the edges do), the last four under the four attributes the probes allow; and the random banded
  `div32`, `div64`, `sqrt64` and clause-5 jobs (the 90 items: 36 exhaustive and 54 random; the coverage
  wave's 35 more, since 2026-10-21, are the last section's) -
  run slice by slice: **the 43 tile items on the card, with `CFT_SOAK_ARTIFACT` naming the image,
  and the 47 host items as CPU jobs on the host pool** (below). A random slice's seed is no longer
  the scripts' (below). The
  scripts themselves cannot be sliced or resumed (each wipes its output directory and runs
  everything), so the driver runs the same binaries on the same job lines. Slices are sized from
  the rate it measures: the first slice of each op on an image is a probe of 2^20, later ones fill
  `--sweep-slice-seconds` (600) at the measured rate, in whole 2^20 steps. **On the quad the
  jobs are four processes at once, one a tile (`CFT_XRT_TILES=1..4`)**, the shape docs/HOSTAPI.md
  gives for independent jobs (a single process over four tiles pays to cut every small call);
  a single image gets one job. The card's sweep takes `--sweep-minutes` of each cycle (quad 45,
  single 20, deep 20); exhaustive items outweigh random ones 3 to 1 (`--sweep-weights`, for the
  pool as well).
  Coverage is **rebuilt from `metrics.jsonl` alone**: a slice is covered when its job finished
  with a verdict (a pass, or a disagreement, which is kept with its operands); a slice that timed
  out or lost the device is not covered and is run again, and one that fails to finish
  `--quarantine-after` (2) times is moved past and recorded (a routine slice that TIMED OUT only at the retry's floor, below:
  parcel M3Q). `--sweep-items sqrt32-rne,...`
  restricts the campaign (a wave runs one job a distinct item, so one tile per item named: name
  four tile items for four tiles; a host item named is the pool's, not the card's). **With
  `--quick` the smoke's waves are those tile items** (since 2026-10-20), in the order named and the least served first, skipping any that cannot run: the
  first four on the quad, one a wave (two waves) on a single image, so the single and then the deep
  take the next ones and not the same again, and with `--resume` a second smoke should go on again (read from
  `load_state`, which rebuilds the served counts; not run).
  Until then the smoke planned its own four items (`sqrt32-rne`, `rint32-rne`, `div32-rne`,
  `nextup32` on the quad; the fourth is `rint64-rne` since the pool took the host items) whatever was named: on 2026-10-19 `--quick --sweep-items` naming EX's 22
  exhaustive items named none of them, every wave was empty (the lead's account: the report said
  "slices: 0 completed") and the log said "sweep: nothing left to run in this campaign" on each
  image, which reads like a finished campaign. **A wave with nothing to run now says why**, in
  the log and as a `sweep_empty` event in `metrics.jsonl` (the report counts it in its events
  line): `nothing left to run in this campaign` (`nothing left to run for the items named by
  --sweep-items` when some are named) only when every item of the campaign is an exhaustive item
  already covered - decided over the campaign, never over the wave's own list. When only the
  wave's list is blocked it says `no job from this wave's list could start (...), but the campaign
  is NOT finished` and names what can still run; when nothing can run, `no sweep job could start,
  and the campaign is NOT finished`, with the items by cause (outside `--sweep-items`, disabled,
  covered, moved past by the quarantine, not in this run's catalog because a probe ruled it out; a
  host item named is said to be the pool's, not the card's, and is not counted among those that can
  still run).
  On a single image or the deep, if the smoke's first item cannot run (a covered `sqrt32-rne`, a
  resumed run's), it goes on to the second (`rint32-rne`) instead of ending that image's sweep.
  `nextup32` and `nextdown32` report 8 more cases than their range (the
  tool runs eight edge cases in every slice, clause5_soak.c `next_edges32`); the driver expects
  exactly that and refuses any other count.
  **The exhaustive conversion and scaleB items say what they covered**: their verdict line ends
  `, E encodings, S skipped`, and the driver holds each slice to it exactly - E is the slice's
  encodings, and cases + S is E times the checks an encoding takes (1, 4, 2, 2, 17 and 568 for
  the six modes in the order above). A slice short by one encoding or by one check is a
  `parse_error`, not covered, and served again, across a restart too. `cvtto32-all` compares
  in-range lanes only, so its cases are not a function of the slice (a slice of NaNs compares
  nothing and skips every pair, and is a pass): it is held to the encodings and that sum, and
  `S` is the pairs it left out. The other five skip nothing.
  **Which items reach the tile.** Each item is marked `tile` or `host`
  (hw/card_stress_lib.py, `OP_REACH`), from the library's own classification (the header of
  host/src/clause5.c, lines 13-25, and host/include/cft.h): `cft_rint`, `cft_scaleb`, `cft_div`
  and `cft_sqrt` are composed of tile passes (scaleB takes a host path below the subnormal floor,
  -149 for fp32); the conversions, `nextUp`/`nextDown`, `logB`, `class` and `remainder` are HOST
  operations - no floating-point arithmetic, "nothing for a device to accelerate", bit-identical
  on every backend by construction. **A card soak of a host item was libcft's host code run on
  the box against its CPU**: a full-space test of the library in which the tile computes nothing,
  which the software backend on any CPU repeats - and it took 52.5 per cent of the final stress
  run's sweep job-seconds (COMPUTED, docs/studies/SWP-A-coverage.md, 2.3). 43 of the 90 items reach
  the tile (25 of the 54 random, 18 of the 36 exhaustive) and 47 do not (the coverage wave's 35: 22 tile, 13 host). **Since 2026-10-20 the
  host items run on the host pool, beside the card, and the card's sweep takes tile items only.**
  Every sweep record carries `sweep.reach`, status.txt has a `reach` line (how much of the
  exhaustive space each kind has covered), and the report a `reach` column (its last until 2026-10-27, when the
  `format` column joined it at the table's end) and totals by reach.
- **Records.** `metrics.jsonl` is append-only: a `leg` record each (the cycle, the image and its
  SHA-256, the leg, its start and end, exit status and class - pass, fail, timeout, no_device,
  parse_error, skipped, error -, the counts its verdict line gave, cases or checks a second,
  the log), a `telemetry` record a sample, and `run_start`, `build`, `cycle_start` (the image, the visit, `battery`, the legs planned,
  and since 2026-10-27 `left_out` and `every`: "Legs left out, and legs skipped", above), `cycle_end`,
  `event` and `run_end` between. The report (`hw/card_stress_report.py`) reads it at any time:
  runs, passes, failures, cases and rates over time by image and leg, the telemetry's range and
  trend, every failure with its log, the sweep's coverage (and, since 2026-10-20, by tree) and
  every disagreement, the run's uptime and gaps. Since 2026-10-20 a host pool slice is a sweep
  `leg` of the image `cpu`; `run_start` carries the RTL and host/ trees and the compiler
  (`tree.rtl`, `tree.host_src`, `tree.cc`, each with a `_dirty` flag) and, with `--earlier-runs`,
  the runs named and the first n each item got; a random slice's `sweep` carries `seed_scheme`.
  New events: `host_pool`, `host_job_abandoned`, `host_pool_stopped`, `tree_changed`.

### The host pool, the seeds, and coverage per tree (added 2026-10-20)

Three changes to the sweep, from the study docs/studies/SWP-A-coverage.md (parcel SC, 2026-10-19) and Logan's
answers of 2026-10-20 to its questions 1 ("Yes"), 2 ("Stopgap now") and 4 ("Per tree"): parcel DR2. **The
box has not run this code** (docs/VALIDATION.md, the entry of 2026-10-20 for DR2, says what was run, and where).

**The host pool.**

- **What it runs.** The 47 host items (60 since 2026-10-21, with the 13 class-level ones) - the conversions, `nextUp`/`nextDown`,
  `logB`, `class` and `remainder`, every item `OP_REACH` marks `host`. host/src/clause5.c (lines 11 to 35) says they "contain NO floating-point
  arithmetic at all", are "bit-identical on every backend by construction", and take the device as "context",
  "not a participant". DR2 read that against the code and not only the comment (the greps are in
  docs/VALIDATION.md): no `cft_run` in the host operations' section, `cft_host_io` a no-op for the soaks' plain
  arrays, `cft_open(NULL)` a software device that never touches XRT. So a host item run without
  `CFT_SOAK_ARTIFACT` runs the code the card run ran, and its log says `soaking the software backend`.
- **How.** `--host-workers N` threads of the driver (default **8**; 0: the host items do not run at all, and
  the card does not take them), from the start of the run to its end. Each starts one soak process at a time:
  the same `clause5-soak` on the same job line, under `nice -n 10` and `timeout` like every leg, with
  `CFT_SOAK_ARTIFACT` and `CFT_XRT_TILES` **removed from its environment** (not merely left unset by the driver:
  an operator's shell that has them does not reach a host job). Its log must say `soaking the software backend`;
  one that names a DEVICE is refused as a `parse_error` ("a CPU job opened the card") and stops the pool. One slice
  of an item at a time. Slices are sized as the card's are (a probe of 2^20, then the measured rate times
  `--sweep-slice-seconds`, whole 2^20 steps, cut to the time before the deadline) but held at 2^36 counts and not
  2^28: at 2^28 a fast host item (about 37 M/s) would get 7-second slices, and the rotation, which equalises slices
  served, would give it 7 s a turn against a slow item's 600 s.
- **Why 8** (COMPUTED, and a starting figure: the box has not run it). The box has 36 threads. The card's sweep
  takes at most four of them (a soak process a tile on the quad) and the battery one, and the driver, the sampler
  and the report a little; the rest is the lead's other work (gates, links of 25 to 30 GB, other agents), which
  runs at `nice` 0 and outranks the pool's 10. Eight is a quarter of the threads, 12 of 36 with the card's four,
  and about 3.8 times the throughput the host items had on the card (52.5 per cent of four job slots is 2.1
  processes, if the four were full all the sweep time; the 52.5 per cent is section 2.3 of the study), while the
  card's four slots go wholly to the tile items (about twice their sweep time: section 5.7 of the study). Raise it
  with `--host-workers` on an idle box, lower it beside a gate.
- **Records.** A host slice is a `leg` record of kind `sweep` with `image: cpu`, no `image_sha256`, no tile, and
  `sweep.pool` = the worker, the machine and the tools' build id. status.txt has a `hostpool` line (the workers,
  the slices recorded, the slices in flight). The report lists `cpu / sweep (all items)` among its rows, and its
  "on the card" time no longer counts those legs.
- **The run's rules hold for it.** Before it plans each slice a worker asks the main loop's own test,
  `should_stop()`: the STOP file, a signal, the deadline, the disk floor and, in a real run, a moved tree - `git
  rev-parse HEAD` against the commit the run started from, one git call a slice start (20 ms, measured on
  Windows; a slice lasts from a fraction of a second, the first probe of an op, to `--sweep-slice-seconds`, so the
  pool needs no interval for it). A moved tree is latched: no worker plans another slice, and the main loop, at its
  next check between legs, ends the run as `tree_moved` (exit 3) and records it as it records any stop. **What is
  guaranteed is that no worker plans a slice after anyone has seen a stop**: a slice planned in the same few
  milliseconds still starts, and a slice running when HEAD moves runs on, as a card leg does. A `--dry-run` does
  not test the tree (its `--root` may be a checkout somebody is committing to) unless it is given
  `--check-tree-in-dry-run`, which the suite uses on a scratch repository. A slice already running when the run
  ends is given `--kill-after` (60 s) from the end of the last card leg to finish, and is then terminated by PID
  and recorded as the event `host_job_abandoned`, **not as a slice**: a CPU job needs none of a card leg's "never
  in the middle" (it poisons nothing), and a killed slice recorded as a failure would count toward disabling its
  item. It is not covered, so a resumed run serves it again. `--resume` rebuilds the pool's coverage (of its own
  tree class, below), seeds and rates from `metrics.jsonl` as the card's. `--quick` waits for its three slices.
- **A host job's failure is its item's, never the card's.** Its log is never read for "the card did not answer"
  (so no `no_device`); a failing job is a `fail` (a disagreement, kept with its operands) or a `parse_error` (the
  item is disabled after `--quarantine-after`, as on the card); and nothing it does touches the
  consecutive-failure count, the recovery ladder or the `card_lost` stop. A failure in the card's cycle
  (`driver_error`) does not end the pool's jobs either.
- **The estimates.** `--quick`'s 24 to 28 minutes are the card's legs; the pool's three slices run beside them
  (above). A long run's host slices are cut to the deadline like the card's; `--deadline-grace` is about card legs
  and is unchanged.

**The seeds.** The study (2.4) found the old schedule - `seed = base_seed + 7919 n`, n restarting at 0 in every new
`--out` - repeating the last run's draws and starting neighbouring items from one state (the tools do
`rng_state = seed | 1`): 96.2 per cent of the final run's random slices shared a state with another item's.

- **The seed** of an item's n-th random slice is now `(item index << 40) | (n << 1) | 1` (schedule A of
  docs/studies/swp-a/seed_audit.py): odd already, and different for every (item, n) with n below 2^39, by
  construction. The index is the item's place in `RANDOM_SEED_ORDER` (hw/card_stress_lib.py) **by name**, not its
  place in the catalog, which loses items when a probe fails; a new random item is appended there, and the
  catalog refuses, by name, one that is not. The suite shows it with seed_audit.py's method over the driver's own
  catalog: 54 items by 605 slice numbers (to 2^38) leave 32,670 different tool states, and the same method on the
  old schedule (54 items by 57 slice numbers) finds the study's 2,962 of 3,078 slices on a shared state, which is
  what shows the check can fail. Each random slice's record
  says `seed_scheme: 2`; a record without it is the old schedule.
- **n continues across runs: `--earlier-runs DIR[,DIR...]`**, named, never searched for. Each random item's first
  n in the new run is above the highest n of a completed slice (pass or fail) in any named run's `metrics.jsonl`
  (and above its own, when it is resumed); `run_start` records the runs named and the first n each item got. A
  name that is not a directory, a directory with no `metrics.jsonl`, and one whose `metrics.jsonl` has a line that
  does not parse (a floor that is too low repeats draws without a word) are refused **by name**, before anything
  starts. A torn last line, the mark of a killed run, is allowed and noted. **Name every earlier run**: the option
  does not find them.
- **A guard.** A planned slice whose tool state (seed `| 1`) a slice of another (item, n) in this file or in a
  named directory already started from is refused by name (a `driver_error`); the same item and n again (a slice
  served after a failure) is not.
- **An old run resumed** (`--resume` on a directory the old schedule wrote): n continues from the file's own
  highest completed n + 1, as it always did, and the new slices use the new formula. The two cannot meet: an old
  seed is `base_seed + 7919 n` (base_seed 1,353,449,473 and up for the divsqrt items, 3,305,111,553 and up for
  the clause-5 ones: below 2^32 for n up to about 125,000), and a new seed is at least 2^40 except item 0's, which
  is `2n + 1` and would have to reach n of 676,724,736 to meet the smallest old one. The guard checks it at run
  time, and the suite resumes a file made by a copy of the old code: the new slices continue each item's n, and
  their states meet none of the old ones, which collide among themselves.
- **What it does not do.** Exhaustive items still restart at encoding 0 in a new `--out` (carrying their
  coverage across runs is the study's ledger, rank 6), and the build-order-independent draw (two statements in
  each soak tool, study 2.4) is not here: the tools are other parcels'.

**Coverage per tree.** What a slice is evidence about depends on what it ran. Logan's answer to question 4 of the
study is per RTL tree, with the three images reported separately beneath it.

- **The run records its tree** in `run_start`: `tree.rtl` (`git rev-parse HEAD:rtl` of the checkout it runs from),
  `tree.host_src` (the same for host/), `tree.cc` (the C compiler's first version line), and `tree.rtl_dirty` and
  `tree.host_src_dirty` (git status of that directory, untracked files included: an untracked .sv is compiled
  into a bitstream all the same). A resume writes its own `run_start`, and records the events `tree_changed` (the
  rtl/ tree differs from the file's last `run_start`'s), `host_tree_changed` (the host/ tree or the compiler does) and
  `slices_not_counted` when it leaves slices out of its counts ("The resume counts per tree class", below).
- **The report** has a section "SWEEP COVERAGE BY TREE", after the sweep's. A tile item's coverage is counted
  **per RTL tree**, the images beneath it: the tree's figure is the union over the images, and an image's column
  is what it covered alone (the study found the quad serving 87.5 to 99.98 per cent of an exhaustive item and the
  single and deep 0 to 6). A host item's coverage is counted by **what it is about - the library's source,
  host/'s tree hash, and the compiler** (the same host/ tree under two compilers is two classes) - whether it ran
  on the pool or, in a run before 2026-10-20, on the card. The section says which key it uses. A tree with
  uncommitted changes is a class of its own ("modified"). A run that recorded no tree (every run before
  2026-10-20) has it **read from git** (parcel RG, 2026-10-22; Logan: "Resolve from git"), by the rule the resume
  counts by, `card_stress_lib.resolve_tree` through `run_classes`, not a second one: `git rev-parse COMMIT:rtl` and
  `COMMIT:host` in the checkout the report is in (the repository that holds its own `hw/`), for a commit that
  checkout holds and a run that recorded `dirty: false`. Its tile slices are then in the class of that rtl/ tree
  with the runs that recorded it (night 1 of the long run, 881bbcb, is in rtl 44b963dd's class: its four
  `scaleb32-all` items count as complete there), the class's label says "read from git at commit ...", and
  `--json` lists what was read in the class's `derived_from_git`: `{commit, dir, tree}` for each run whose tree in
  the class was read, sorted by commit, dir and tree, `[]` when none was (one entry for a commit and directory, however many
  `run_start`s name it); the label names the commits in the same sorted order, so nothing a class says depends on the order of its runs.
  A host item's class is the host/ tree read and "compiler not recorded", since **a compiler line is never read**
  (night 1's host slices stay in 276ed15a's class, which is not the current host/ tree). What git cannot say - a commit
  the checkout lacks (a shallow clone, a bundle without history: derived "in a checkout that holds the commit", and
  otherwise the commit's own class), a run not recorded clean, a recorded tree that git does not give for its
  commit, a place that is no repository, no git - is kept apart by its commit as before ("not recorded", or
  "unknown" for the contradicted tree, "not recorded or unknown" for a class that gathers both, whatever the order of its
  runs), with `resolve_tree`'s reason in the label. `--no-git` (or `summarize(rev=None)`) is the record-only view. A function
  given as `rev` to `summarize()` is used as given and is not called git: the label says "taken from the given rev, not git",
  `sweep.trees.git` is `{read: false, source: "given rev"}`, and `derived_from_git` lists what the function answered.
  git is asked once for each commit and directory, 10 s a lookup and 40 s in all (the driver
  refreshes the report after every cycle with a two-minute limit); a git that does not answer, is not there or finds
  no repository stops the rest and is named in `sweep.trees.git.problem` and the section's `git:` line. `summarize()`
  derives by default, so a reducer that calls it gets the classes the command line shows; `tree_class(kind, run_start, rev)` is the class a slice would fall in under a run_start, by the same rule and with the label `--json` gives (the nightly page's reducer names a class nothing was swept under with it). A slice is counted under the **last `run_start`
  before it** in its file, so a run resumed from another checkout counts what follows under that checkout's tree.
- **A format on every item, and the wide items as a group of their own** (since 2026-10-27, parcel HXd). Logan's "Per tree" stands: the split is
  *within* a class, and nothing is summed across classes. `card_stress_lib.OP_FORMAT` names, for each of the 80 ops of the full catalog (68 before parcel HXb's twelve wide clause-5 ops), the format it computes
  in, or both ends of a conversion (`fp32 -> fp64`, `fp32 -> the integer targets`, `the integer sources -> fp64`); a slice, f64hard or window item names the format
  it computes in, and its claim says the slice. Read from the C tools' headers, not from the names (which say it unevenly: `cvtfrom64-all` is 32-bit integers
  converted to fp64), it reaches the report as `Item.format`, an op with no entry is refused by name where the catalog is built, and the report and the page parse no
  op name. **The tables** (the sweep section's, and each class's in the coverage by tree) gain a LAST column, `format`, so every column that was is where it was;
  `--json` gains `format` on every item entry and `group` on every exhaustive one. **The groups** are the catalog's `mpfr` flag: `wide`, the wide-format sweeps' items
  (parcel HXc: those that exist only in a tool built with MPFR=1), and `base`, every other item, one the catalog does not name included. When a wide item is among
  the items, the sweep section and each class that has one print a line for each group (`group base:`, `group wide:`) beneath their total, which stays over every item,
  and `--json` has the same figures in `sweep.total_exhaustive.by_group` and in each class's `total.by_group` (with each image's figure); a run with no wide item prints
  no group line, and its text differs from the earlier report's in its table rows and headers alone. An item whose op neither the catalog nor the table names has
  the format `unknown`, as an unknown reach is.
- **The telemetry section's HBM temperature** (since 2026-10-22, KL-32): the card's FPGA HBM temperature reads 0 in most
  samples - 670 of the 865 of the 2026-10-19 run, in 23 runs of 14 to 45 consecutive samples between 23 runs of readings (the first one
  sample long, the others 7 to 11), the readings from 27 to 35 (MEASURED in that run's metrics.jsonl) - and the report's range for it was
  that mixture, 0 to 35. A 0 from an HBM temperature is now taken as no reading
  (BELIEVED: a powered card's HBM is not at 0 degrees C, the cause is not known and the reading is undocumented), counted by name
  (`NO READING: <label> read 0 in N of M samples`) and left out of the label's samples, range and mean; the summary has
  `telemetry.no_reading`. Only that label: the rails that read a flat 0 in every sample are not a mixture and are reported as they were.
- **Several runs:** `python3 hw/card_stress_report.py RUN_DIR --also DIR [--also DIR ...]` adds other runs'
  directories to that section **alone** (the sections before it are RUN_DIR's): coverage accumulated over runs,
  each slice under its own run's tree, so two trees are never summed. A directory with no `metrics.jsonl` is
  refused by name.
- **What it cannot know, and what it checks.** The tree is the one the driver RUNS FROM. It is the tree the images were built from
  only if they were: the three rev8 images were, from rtl 44b963dd (READ, docs/VALIDATION.md), and the stress
  run's commit f0693b2 has that rtl tree (MEASURED, `git rev-parse f0693b2:rtl`). Run from a checkout whose rtl/
  is the images' (the manifest's `commit:` line gives the images': `git rev-parse <commit>:rtl`); the images' own
  identity is their SHA-256, in every leg and in `run_start`. **Since 2026-10-22 the driver reads the manifests** (KL-42): at the
  start it reads `<name>.manifest.txt` beside each `<name>.xclbin` (what `hw/rebuild-2022.sh` writes; a staged pair keeps its
  pair of names; the manifest's `artifact:` line names the build's own file, `cft_hw.xclbin`, so the `sha256:` line is what ties the
  two) and records, in `run_start` beside each image's SHA-256, `manifest`: its `state`, the manifest's `sha256`, `commit`, `tree`
  and `bitstream_sources`, the file's name, and `rtl`, the rtl tree of that commit in this checkout (`git rev-parse <commit>:rtl`).
  **Refused**, by name, at the build step, exit 3, before any leg: `sha256_mismatch` (the manifest's `sha256:` is not the image's: it
  is another image's manifest, or has none), `rtl_differs` (the commit's rtl tree is not the checkout's: every tile slice would be
  filed under a tree the image is not) and `rtl_modified` (the manifest says rtl/ was modified when the image was built -
  `bitstream_sources: MODIFIED` naming a file under rtl/, or a DIRTY tree with no scoped line; MODIFIED naming only hw/ files
  leaves the rtl tree the commit's and is judged on the trees). **Flagged**, not refused - named in the build step (`NOT CHECKED`), in
  an event `image_manifest_unchecked`, in `status.txt`'s `images` line and in the report's header, and the run goes on:
  `missing` (no manifest beside the image), `commit_unknown` (a commit this checkout does not hold, or no whole commit: a shallow
  clone cannot show a difference, and a difference it cannot show is not one) and `unverified` (the manifest does not say whether rtl/
  was its commit's, its `bitstream_sources:` and `commit:` lines name different commits, this checkout's own tree cannot be read, or
  its rtl/ has uncommitted changes, so that HEAD's tree is not what runs from it - coverage from such a checkout is already kept apart
  as `+modified`). Why a flag and not a refusal: those are an absence, not a
  contradiction, and a night is not lost to a file left behind in a copy; the state before this check was the same absence. A dry run's
  stand-in images have none: state `dry_run`, no flag, no event. **What coverage is keyed by does not change**: `tree.rtl`, the
  checkout's, as before; the manifest is what says whether that is true of the images. The three rev8 manifests (copied from the
  build host by the lead, 2026-10-22; `hw/card_stress_fixtures/manifest-quad.txt` and its two siblings, which the suite reads) all say commit
  688b6530e3af, `tree: clean`, `bitstream_sources: rtl/ and hw/ identical to` it, and each `sha256:` is the hash the driver's table holds
  for that image (the suite holds them equal); that commit's rtl tree is 44b963dd, main's (READ by the lead, 2026-10-22). The tree hash covers rtl/ alone, and the three images
  were built with different generics (the quad's EN_AUGADD=0, the deep's SEQ_SCRATCH_D=8192), which the images
  beneath the tree keep apart. Until 2026-10-21 the driver did not track trees when it resumed (`--resume` went on
  from the whole file's coverage, so a resume on a new host/ tree planned no host item: night 2 of the stress run,
  2026-10-20/21, ran no host slice, MEASURED on its records); it does now, below.

**The resume counts per tree class** (parcel DR4, 2026-10-21; Logan, to the scheduler study's question 8: "Yes to
both" - the class-aware planner in the driver, and the coarse key, the whole host/ tree and the compiler, kept for now).

- **The rule.** Once the run has read the tree it starts from (`pre_check`, the tree `run_start` records),
  `Driver.count_by_class` keeps in the planner's `intervals`, `served` (the rotation's count) and `sums` (what the
  whole-space check adds up) only the finished sweep slices the report would put in **this run's class**: a tile
  item's by the rtl/ tree (`tree.rtl`; a modified tree is a class of its own), a host item's by the host/ tree and the
  compiler's version line (`tree.host_src`, `tree.cc`). The key is **one function**, `card_stress_lib.tree_key`, which
  the report's section by tree calls too, so the two cannot drift; a slice is under the last `run_start` before it, as
  in the report. A slice of another class stays in `metrics.jsonl` and in the report and is not counted: a resumed run
  on a tree the file has not covered plans that tree's items from the start, a tile item and a host item each by its own
  class. The seeds, the rates, the quarantine (a routine item's by the floor rule, below), the disabled items and the disagreements stay the whole file's (a random
  item draws operands no earlier slice drew, whatever its tree; a finding is never forgotten). A run that does not
  resume, and a resume whose file is all of this class, plan exactly as before.
- **An old run.** A run before 2026-10-20 recorded its commit and no tree. Where the checkout the driver runs from holds
  that commit and the run recorded `dirty: false`, its trees are derived (`git rev-parse COMMIT:rtl` and `COMMIT:host`; the
  study found the recorded and the derived trees equal where both exist, and a check holds that, with git's answer stood in
  and, when CARD_STRESS_RESUME_RUN names a directory holding a real file of the lead's stress run, on that file: since
  2026-10-22 the check derives what it expects from the file itself - the run_starts, the finished slices, the classes' counts and
  first gaps, the unknown-class tally - and holds the figures measured on his two nights' and three nights' files exactly only for
  those files, by sha256; until then it held the two-night file's own numbers and failed on every later night). A tree that was
  not clean is not the commit's, and a commit this checkout does not hold gives none: those slices are of an unknown class.
  A run that recorded a tree whose commit is here is held to it: a recorded hash that is not git's for its commit is
  unknown too. **A compiler line is never derived**: the host slices of an old run are of an unknown host class, so a
  resume re-covers its host items (the study: all 18 host exhaustive items are about 4.3 core-hours, 0.5 hours on eight
  workers, COMPUTED, the pool's own rates unmeasured) while its tile slices count by the derived rtl/ tree.
- **An unknown class is never counted**, not even by a run that lacks the same fact (neither recorded a compiler,
  neither a commit): two runs that lack the same part of the key are not known to have run the same thing. The report
  keeps such slices in a class of their own ("compiler not recorded", "not recorded (commit ...)"); the planner leaves
  them out.
- **What is said**, once, at the resume (information; nothing stops on it): `tree_changed` (before, now), `host_tree_changed`
  (before, now, cc_before, cc_now) and `slices_not_counted` (the slices counted, those of another class and those of an
  unknown one; EVERY unknown class is named in the text by its run, commit and reason, with no cap, and listed in the event's
  `unknown_by_run` field); `status.txt` has a `resume` line while slices are left out.
- **At 0b7c959** (MEASURED 2026-10-21, the driver's own `pick_item` over a copy of the lead's two-night file, 552
  finished sweep slices, with the second run's tree as the resuming run's): 320 tile slices counted (both runs: the first
  run's rtl/ tree derived from 881bbcb is 44b963dd, the second's recorded one) and 232 host slices not (the first run's,
  no compiler recorded), none of another class. It plans the four `scaleb32-wide` items at 821,035,008, 843,055,104,
  838,860,800 and 846,200,832 (the first gaps `docs/studies/sched-a/coverage_state.py` found), keeps the four
  `scaleb32-all` items covered and plans all 14 host items of the nightly's list from 0 again, which the whole file's
  coverage did not. Of the catalog's 71 exhaustive items it plans 36 tile and 31 host (the study's 18 host items and
  parcel DR3's 13; 17 before this change: the 4 never served in that file and DR3's 13).
- **What it does not do.** A quarantined range (a slice that did not finish `--quarantine-after` times) and a disabled
  item stay the whole file's, rebuilt from the records: a resume on a new tree still skips a range that hung the card on an
  old one - for every item but a routine one's TIMEOUT. A routine item's quarantine is rebuilt by the rule of "A routine slice
  that runs out of time" below: only a timeout AT the floor (2^22 encodings), or a no-device open or an unreadable log at any size, counts.
  So a routine range that timed out only at a larger size (night 1201's nine: twice at full size, never at the floor) is NOT
  skipped by a resume under this rule: it is served again, at half the size that timed out. A resumed run's status.txt counts it
  as not quarantined, and the report says `RELEASED by the floor rule` beside it. A disabled item is the whole file's for every
  item. A modified
  tree is one class per base hash, as the report keys it (the change itself is not recorded). The report derives an old
  run's trees as the planner does (since 2026-10-22, parcel RG; until then it kept such a run apart by its commit, and its
  class "not recorded" and the planner's derived rtl/ tree differed), so where git can say the report's class and the planner's
  are the same; `hw/test_card_stress_report.py` holds the report's per-class coverage to what `count_slices` counts from the
  same records with the same git - on a scratch repository always, and on a real file when CARD_STRESS_RESUME_RUN names
  one. A resume that cannot read its own tree or compiler counts nothing of that reach,
  said by name. The key is the whole host/ tree and the compiler (Logan kept it): any commit that touches host/
  re-covers the host items, 15 of the 88 commits between 881bbcb and 0b7c959 did and none of them touched the library's
  source (`host/src`, `host/include`; READ in the study).

**For the next run:** check that `git rev-parse HEAD:rtl` of the box's checkout is the images' tree (the rev8
images': 44b963dd6ba2fcf99e002c5face5ca94aad4515c); start it with every earlier run named - `bash hw/card-stress.sh
--until "..." --out /data/card-stress-NNNN --earlier-runs /data/card-stress-1016` - and read the pool in
status.txt's `hostpool` line and the report's section by tree; `bash hw/test-card-stress.sh` is the pre-flight.
The run of 2026-10-16 was made by the old schedule, so naming it is harmless and not what keeps the new draws
different from its own (its states cannot meet the new ones, above); it only starts each random item's n
above that run's highest (its highest were 55 for 40 items and 56 for 14: the report's table). What the option is for is the runs made from now on: name each of them,
or the next run's n restarts at 0 and draws what theirs drew.

### The exhaustive conversion and scaleB items: what to run, what it costs, what it must print

The six modes (host/tools/clause5_soak.c, "Exhaustive modes": `conv32to64-all`, `cvtto32-all`,
`cvtfrom32-all`, `cvtfrom64-all`, `scaleb32-all`, `scaleb32-wide`) take `<lo> <hi>` over the 32-bit
operand's encodings and, per attribute, are the random mode of the same operation with its operands
enumerated. `scaleb32-wide`'s exponent range, -278 to 277, is derived in the source above its
constants and **measured on the host's libm by `clause5-soak probe scalebrange`**: the lowest exponent
that changes a result is -277 under rne and -276 under rtz, rdn and rup, the highest is 276, and 12
witnesses past the edges (to the extremes of an int and of an int64) are checked on every operand
against the oracle at the edge they must equal.

| item (per attribute) | checks an encoding | one tile (COMPUTED) | four tiles on one item | software backend, one process (MEASURED, sampled) | reaches the tile |
|---|---|---|---|---|---|
| `conv32to64-all` (no attribute) | 1 | 12 min | 3.0 min | 9 min (run whole: 8.8) | no (host) |
| `cvtto32-all` (five) | 4 (some skipped) | 30 min | 7.5 min | 19 min (rne), 26 min (rup), 19 min (rmm) | no (host) |
| `cvtfrom32-all` (four) | 2 | at most 37 min | at most 9.3 min | 14 min (rne), 14 min (rup) | no (host) |
| `cvtfrom64-all` (four) | 2 | at most 38 min | at most 9.5 min | 12 min (rne), 16 min (rup) | no (host) |
| `scaleb32-all` (four) | 17 | 85 min | 21 min | 4.2 h (rne), 4.9 h (rdn) | yes |
| `scaleb32-wide` (four) | 568 | **47.5 h** | **11.9 h** | 5.8 days (rne), 6.6 days (rup) | yes |

The card figures are `2^32 / (the stress run's median rate a tile)` from the 2026-10-16 to 19 run's
`metrics.jsonl`, per job on a tile of the quad; the scaleB rates there are **checks** a second
(the random mode's count is decremented by the operands times the list's length), which is why
`scaleb32-all` is 17 times and `scaleb32-wide` 568 times an operand-rate figure. The cvtfrom
figures are upper bounds: the random mode makes four conversions a lane and these make two.
The `scaleb32-wide` figures carry a mix the rate was not measured on: the random mode's 17
exponents are 15 on the tile and 2 on the host, the wide item's 568 are 433 on the tile and 135
on the host, and the wide item's tile exponents take 1.43 tile passes a check against 1.27 for
the random list's (COMPUTED by verifier-VEX from the library's chunking rule, host/src/clause5.c),
so 47.5 h and 11.9 h are the right order, not a
prediction to the hour. The four tiles' column is four processes on four quarters of the space
(below). **The software
column is the whole item on one CPU core; `conv32to64-all`, `cvtto32-all`, `cvtfrom32-all` and
`cvtfrom64-all` are host operations, so any CPU's software backend is the same test as the
card's, and `scaleb32-wide` is hardware-only in practice.** The software figures are estimates,
not runs (`conv32to64-all` was run whole: 526.5 s): 2^32 times the mean time an encoding over 32
small slices, one in the middle of each of 32 equal cells of the space, on a WSL desktop other
sessions share (2026-10-19): good to about a quarter and no better - the same sampling gave
`conv32to64-all` 6.9 minutes against the 8.8 it took. A figure taken from the first slice of the
space runs high for scaleb32-all, whose start is subnormals: 169 K encodings a second there in
one run against 285 K to 310 K at three places in the normal range; verifier-VEX measured 225 to
238 K from the start against 248 to 314 K in the normal range, so the effect is real but smaller
than that one run suggests. `cvtfrom64-all` under rtz, rdn and rup computes the same exact
answers as under rne - a 32-bit integer converts to fp64 exactly - so three of its four
attributes repeat rne's results (3 x 38 min of a tile); it still tests that the library takes
each attribute's path.

Through the driver, on the box (one job a distinct item, so name four items for four tiles; the
driver builds the tools with XRT=1 itself):

    bash hw/card-stress.sh --until "YYYY-MM-DD HH:MM" --out ~/card-stress-exh \
         --legs api-test --weights quad=1,single=0,deep=0 --sweep-minutes quad=720,single=0,deep=0 \
         --sweep-items scaleb32-wide-rne,scaleb32-wide-rtz,scaleb32-wide-rdn,scaleb32-wide-rup

(four wide attributes in about 47.5 h; `scaleb32-all-*` and the older tile items are named the same
way. The host families are the pool's since 2026-10-20: name them in `--sweep-items` and they run on
CPUs, `--host-workers` of them at a time, not on a tile.) A finished item shows in `status.txt` and in
the report as 4,294,967,296 of 4,294,967,296 encodings, 100.000%, with its reach.

One item on all four tiles, without the driver - any of the six (the same binary and oracle;
`$IMG` the quad's xclbin built with XRT=1; `conv32to64-all` takes no attribute word):

    JOB=scaleb32-wide; ATTR=rne
    for k in 0 1 2 3; do
      CFT_SOAK_ARTIFACT=$IMG CFT_XRT_TILES=$((k + 1)) nice -n 10 host/clause5-soak $JOB \
          $((k << 30)) $(((k + 1) << 30)) $ATTR > $JOB-$ATTR-q$k.log 2>&1 &
    done; wait; grep -h " cases," $JOB-$ATTR-q?.log

The same on a CPU's software backend, for the four host families (and any other item; four cores
for four quarters): leave out the two variables of the loop's second line, so no
`CFT_SOAK_ARTIFACT` names an image and `cft_open(NULL)` selects the software backend. It needs
only `make -C host clause5-soak` (XRT=0 is the default) on a 64-bit Linux. (hw/run-c5-soak.sh's
no-argument form runs all of these, the wide item included: about 23 to 25 process-days, so
roughly 18 to 21 hours on 30 workers, nearly all of it `scaleb32-wide`; its header says so.)

    JOB=cvtto32-all; ATTR=rne
    for k in 0 1 2 3; do
      nice -n 10 host/clause5-soak $JOB $((k << 30)) $(((k + 1) << 30)) $ATTR > $JOB-$ATTR-q$k.log 2>&1 &
    done; wait; grep -h " cases," $JOB-$ATTR-q?.log

**What each must print.** The first line of each log is `soaking the DEVICE backend: <xclbin>`
(`soaking the software backend` when no artifact is named); the last is
`JOB ATTR: C cases, 0 value mismatches, 0 flag mismatches, E encodings, S skipped`, exit status 0,
with E the quarter's 1,073,741,824 and cases + S the checks an encoding takes times E:
`conv32to64-all rne` 1,073,741,824 cases, 0 skipped; `cvtfrom32-all` and `cvtfrom64-all`
2,147,483,648; `scaleb32-all` 18,253,611,008; `scaleb32-wide` 609,885,356,032; `cvtto32-all`
4,294,967,296 as cases plus skipped, the split being the attribute's (the software backend gives
the same split for the same quarter). Over the whole space the four lines' E add up to
4,294,967,296 and their value and flag mismatches are 0. A disagreement lists operands
(`MISMATCH ... a=0x...`, and for the scaleB items the exponent as `b=`); `scaleb32-beyond` names a
witness past the range's edge. Values are compared per lane; **flags per batch** (the library's
batch call returns one flags word, so the soak compares the OR over the batch and rechecks lanes
alone only where it differs): a flag the library drops on one lane among others that raise it is
not seen, e.g. one signalling NaN of many that fails to raise INVALID - the random modes share
this; it is seen when that lane is the only one in its batch to raise the flag.

The tool's side is tested by `python3 hw/test_c5_exhaustive.py` (POSIX with make and a C compiler,
about a minute): every mode and attribute over 37 slices of the special regions (zeros,
subnormals, the normal range's edges, infinities, quiet and signalling NaNs, the integer targets'
boundaries) and 96 slices across the whole space, the refusals, a sabotage control for each mode,
and plants - a library result changed for one operand, the oracle given the wrong attribute, the
exponent range wrong by one, the encodings miscounted, a skip filter too eager - each of which
must go red at its operand or exponent (`cvtto32-all`'s skipped pairs are also counted there
independently of the tool, which the driver cannot do: it holds that mode to E and
cases + S = 4E); `--baseline-tree DIR` also compares the random modes byte for byte with another
tree's (`git archive REV host | tar -x -C DIR`). The driver's side is `hw/test-card-stress.sh`
(group `sweepall`, and the plants).

### The class-level items for the 64-bit rounding operations: what to run, what it costs, what it must print

(Parcel CL, 2026-10-20. This section is CL's alone: the hard-case division and square-root items, parcel HC's, have the section after it,
"The hard-case division and square-root items", and the driver's side of both, parcel DR3's, is "The coverage wave in the driver", below.)

The 64-bit operand spaces (2^64 encodings, 2^128 pairs) are not swept; what a sweep can reach is every
**class** of operand, under the structure `docs/studies/SWP-A-coverage.md` section 4.3 calls the second
level: the rounding unit depends on the dropped bits only through guard and a sticky tree, on the kept
bits only through the lsb and the carry, and on the exponent only through a rebias and range checks. So
a representative of every class of dropped bits (zero, below half, half, above half), with the kept lsb
and the kept bits all ones, and a walking one over the kept and dropped bits, is run at every rounding
position and at the range edges. **A pass is a claim at the class level (L2), and it is PLAUSIBLE, not
proved**: it rests on that structural assumption about the tile (and, for the three host operations,
about libcft's own rounding code), which nothing here tests. It is not a claim at the value level (L1)
and not a sweep. The five modes (host/tools/clause5_soak.c, "Class-level (L2) modes"): `conv64to32-class`,
`rint64-class`, `cvtto64-class`, `cvtfrom64-class` and `scaleb64-class`, each `<lo> <hi> <attribute>`
over the operation's index space, calling the same batch kernels as the random mode of the operation
(so the oracle, the flag discipline, the probes and the sabotage are the random mode's) and printing
the exhaustive modes' verdict clause, `, E encodings, S skipped`, with E counting indices. The index maps are
written in `python/c5_class_enum.py`, which is the reference; `clause5-soak dump <job> size` and
`dump <job> <lo> <hi>` print the C side of them (no device opened), and the tool test holds all of it
equal to the Python, index for index.

**What an index is.** One operand (one operand-exponent pair for scaleB), numbered

    index = ((position * 2 + sign) * 4 + class) * (4 + W) + pattern

by an exponent or rounding position (the exponents at which the rounding position or the range class
changes, then 23 witnesses: the walking ones and zeros of the biased exponent field and the
subnormals), a sign, a class of the dropped bits, and a pattern (the kept lsb and whether the bits above
it are all ones, or a walking one at one fraction bit). **How each space was counted** (COMPUTED,
`python python/c5_class_enum.py --sizes`):

| mode | the space | N | k | distinct operands |
|---|---|---|---|---|
| `conv64to32-class` | (281 structural exponents, -152 to 128, + 23 witnesses) x 2 signs x 4 classes x 56 patterns | 136,192 | 1 | 124,984 |
| `rint64-class` | (57, exponents -3 to 53, + 23) x 448 | 35,840 | 4 | 26,032 |
| `cvtto64-class` | (68, exponents -3 to 64, + 23) x 448 | 40,768 | 4 | 27,242 |
| `cvtfrom64-class` | 190 cells (i64 positive, i64 negative, u64, by bit length) x 4 classes x 67 patterns + 3 (-2^63, 0 as i64, 0 as u64) | 50,923 | 1 | 11,557 |
| `scaleb64-class` | 3 routes x 54 strips x 448, + 36 overflow + 36 deeper than the last strip | 72,648 | 4 | 65,992 |

The study's 377,664 for conv64to32 is 281 x 4 x (2 x 2 + 52) x 2 x 3: three magnitude functions
(nearest, truncate, away from zero) with both signs each, a (function, sign) pair run once however
many (attribute, sign) pairs reach it (eight of them reach six). The soak runs one attribute a job, and each attribute covers its own mode code and sign path
(the study's own edge note, 4.3 (d)), so the figure per attribute is the same formula without the
three: 281 x 448 = 125,888, and 3 x 125,888 = 377,664 exactly. Mine is 136,192 = (281 + 23) x 448, the 23
being the exponent witnesses that make "the exponent matters only through a rebias and range checks"
testable at the 11-bit field's bits and not only across the 281 exponents where the result changes
class. **k** is the checks an index makes: one for `conv64to32-class` and `cvtfrom64-class` (host operations, one
result an index); a case a target for `cvtto64-class` (the four integer targets, each in-range lane as exact=0 and exact=1: **S, the
skipped, is the (operand, target) pairs whose rounded integer leaves the target's range, and only this
mode skips**); and a case a lane for the two that reach a tile (below). A space is regular by
construction, so a class or pattern that does not exist at a position repeats an operand: the last
column is the operands that differ, and a repeat costs cases and no coverage. Over the attributes the
soak runs (four, five, five, four, four): 22 items, 1,422,092 indices.

**How a class case is run.** Alone (`CLS_BATCH` = 1 operand a kernel call), and the two tile modes in
each of the tile's four fp64 lanes. The kernels compare values per lane but flags as the OR over a call, and look
at a lane by itself only where the ORs differ, so a flag a defect drops on one operand among others
that raise it is unseen in a batch: **MEASURED**, a library that drops INEXACT for the operands whose
dropped bits are exactly 0...01 and which do not overflow fp32 (the overflow path raises INEXACT itself) passes the whole `conv64to32-class` space in batches of 4,096 under all four
attributes and fails when the index 68,152 (0x3ff0000000000001) is run alone; under rtz a fault in the sticky tree can show
only in the flags (the planted one showed nothing under rtz), so the batch OR would hide all of rtz's evidence for it. And an element goes to the tile's
lane (its place in a pass) mod 4, the index space puts pattern t at index mod 4 = t mod 4, so a whole-space run
in batches meets each pattern in one lane: **MEASURED**, a fault planted in lane 2 of `cft_rint` that only the
operand with fraction field 0x20 meets passes a run that does not rotate and fails the default. So
each operand of `rint64-class` and `scaleb64-class` is run once in each lane, behind 0 to 3 benign
operands (1.0, +0: exact, no flags, not counted as cases), which is why k is 4 for them. The cost is calls,
not cases (the software backend has no lanes, so there it is only work). Build with
`-DCLS_BATCH=4092` for batches (flags per batch, lanes still rotated) or `-DCLS_LANES=1` for no rotation.

| item (per attribute) | cases a attribute | reaches the tile | software backend, one process, the whole item (MEASURED) | on the card, one tile (COMPUTED) |
|---|---|---|---|---|
| `conv64to32-class` (rne rtz rdn rup) | 136,192 | no (host) | 0.03 s | the stress run's rates, 5.6 to 6.2 M cases/s: 0.022 to 0.024 s |
| `rint64-class` (rne rtz rdn rup rmm) | 143,360 | yes | 0.5 s | lane-exact, 8 passes of about 260 microseconds a call and 4 calls an index: **about 5 min** was the estimate, and the card smoke below measured about 4 ms an index, so **about 2.5 min**; in batches (`-DCLS_BATCH=4092`) at 1.87 to 1.97 M cases/s: 0.073 to 0.077 s |
| `cvtto64-class` (rne rtz rdn rup rmm) | 91,005 / 91,484 / 85,141 / 91,478 / 90,986 compared, with 72,067 / 71,588 / 77,931 / 71,594 / 72,086 skipped | no (host) | 0.02 s | the stress run's rates, 4.7 to 5.0 M cases/s: 0.018 to 0.019 s |
| `cvtfrom64-class` (rne rtz rdn rup) | 50,923 | no (host) | 0.01 s | 7.4 to 7.6 M cases/s: 0.007 s |
| `scaleb64-class` (rne rtz rdn rup) | 290,592 | yes | 0.14 s | lane-exact, about one pass of 280 microseconds a call and 4 calls an index: **about 1.4 min** was the estimate, and the card smoke below measured 0.63 to 0.70 ms an index, so **45 to 51 s**; in batches at 13.5 to 13.8 M cases/s: 0.021 to 0.022 s |

The host rates are the 2026-10-16 to 19 run's per-job medians on the quad (`docs/studies/swp-a/stress-final-item-rates.txt`);
a host item is a CPU job, so the software column is the same test as the card's. The tile
items' lane-exact figures use the study's per-pass cost (`tile_counts.out` T5, BELIEVED: a pass is
dominated by the call, not the 1 to 4 elements) and were the right order, not a prediction: about twice what the card gave. The
lead's card smoke ran slices of both (docs/VALIDATION.md, 2026-10-20, "the coverage wave, closed": MEASURED, amd-arc-box, tile 1 of
the quad, rev8, main aa62f14): `rint64-class` [0, 2000) in 8.2 and 8.5 s and `scaleb64-class` [0, 4000) in 2.5 and 2.8 s, each with
0 value and 0 flag mismatches and the card's counts the software backend's. Scaled to the whole item (COMPUTED, linear in indices with
the start-up left in the per-index figure, so an UPPER BOUND; the scaling is done under "The coverage wave in the driver", below, with
the hard-case items') that is 4.1 to 4.25 ms an index for `rint64-class`, 147 to 152 s, **about 2.5 minutes an attribute and at most
12.7 for the five**, and 0.63 to 0.70 ms an index for `scaleb64-class`, 45 to 51 s an attribute and at most 3.4 minutes for the
four: no class item takes more than about 2.5 minutes of a tile, and the 25 and 6 minutes this paragraph gave were about twice
too high. What the record has of the card, up to docs/VALIDATION.md's entries of 2026-10-21 (READ), is those slices, run by hand; it holds no
whole class item on a card. `cvtto64-class`'s compared cases are
the tool's counts on the software backend, each equal to an independent count made in Python from the
rounding rule alone, so a driver can hold the whole item to them.

On a tile of the quad, one item (the same binary and oracle; `$IMG` the quad's xclbin built with XRT=1; the four
attributes of `scaleb64-class` shown; `cvtto64-class` and `rint64-class` also take `rmm`):

    for ATTR in rne rtz rdn rup; do
      CFT_SOAK_ARTIFACT=$IMG CFT_XRT_TILES=1 nice -n 10 host/clause5-soak scaleb64-class 0 72648 $ATTR \
          > scaleb64-class-$ATTR.log 2>&1
    done; grep -h " cases," scaleb64-class-*.log

and on a CPU's software backend, for any of them, with no `CFT_SOAK_ARTIFACT`. **What each must print**: the last line
`JOB ATTR: C cases, 0 value mismatches, 0 flag mismatches, E encodings, S skipped`, exit 0, E the
slice's indices (the whole space: 136,192, 35,840, 40,768, 50,923, 72,648) and cases + S = k x E (k as
in the table above); a slice's coverage is held by `parse_soak`'s cover rule as it is for the exhaustive
modes. A disagreement lists operands (`MISMATCH ... a=0x...`, the exponent as `b=` for scaleB), and in a tile
mode a mismatch on a benign operand names 1.0 or +0. A range outside the space is refused by name (exit 2).

**The coverage check, and p = 24 and 53.** At e4m3 and e5m6, the formats where the study's exhaustion works, the
same enumerator built at those widths reaches every key (sign, position, class, kept lsb, kept all ones) that any encoding
exhibits, and every carry out of the kept bits (a (key, attribute) pair whose kept bits are all ones and whose attribute rounds up),
for all five operations: 8 instances, from 46 to 416 keys each, 0 missing (`python python/c5_class_enum.py --check`,
`python/tests/test_c5_class_enum.py`); a plant that never produces one class fails it by name, for each of the four
classes of each instance, and the classification the keys read off the definitions equals python/cft_golden's results on every
enumerated case. At p = 24 and 53 exhaustion is out of reach, and the argument is that it is **the same enumerator, wider**:
one function of (exponent width, fraction width, target), built at 4, 5, 8 and 11 exponent bits; a key's validity (which
classes and patterns exist at a position) depends on whether the dropped width is 0, 1 or at least 2 and the kept width is below 0, 0,
1, 2 or at least 3, and the small formats hold every such regime; and, measured over the enumerator's own whole space at p = 24 and 53, for every
one of the 22,480 non-degenerate indices of nine instances the key of the operand it builds equals the key the index names. What this does not show
is that the rounding unit has the structure.

**What the assumption excludes** (the study's own list, and this parcel's): a defect keyed by a combination of dropped bits beyond the walking
set (a carry-chain fault that needs a pattern longer than the walk); a pattern-dependent timing fault; the subnormal-operand
normalization paths of scaleB beyond the one leading-bit position it uses, and of the other operations beyond the b = 0 witness; and everything the
class level does not name (the i32 and u32 sources of cvtfrom, which `cvtfrom64-all` sweeps in full). The lane count (4) is read from
`docs/ARCHITECTURE.md` and the lane an element takes from the staging order (BELIEVED); a build with another count takes `-DCLS_LANES`.

The tool's side is tested by `python3 hw/test_c5_class.py` (POSIX with make and a C compiler, a minute and a half)
and the enumerator's by `python -m pytest python/tests/test_c5_class_enum.py` (eight seconds): the dump equal to the reference
for every index; every mode and attribute over its whole space and over 968 slices of odd alignment; the refusals; a sabotage control
for each; and plants, each red at the check written for it - a slice counted one index short (the cover rule), a mode that skips every index
(the cover rule passes it; the rule that a class item compare something refuses it), a wrong class selector (the dump comparison), a skip
filter too eager (the independent count), a sticky tree without the lowest dropped bit (the class mode catches it under rne, rdn and rup, and
the random mode's draws, 100 times as many, do not), a defect only a flag shows and one only a lane shows (both caught by the default build and missed by the builds the knobs make). `--baseline-tree DIR` compares
the random and the exhaustive modes byte for byte with another tree's.

### The wide class modes (added 2026-10-27, parcel HXb): rint, scaleB and the conversions at fp128 and fp256 against MPFR

The same enumerator at fp128 and fp256 (the study's 3.5 and 6, row 3: docs/studies/HX-wide-sweeps.md), and the fp32 slice through
the wide rint (its 3.1). Twelve more modes of the clause-5 soak, which exist only in a tool built with **`make -C host clause5-soak
MPFR=1`** (and `MPFR_PREFIX=DIR` for the pinned MPFR, as for the divsqrt soak's wide modes below). Built without it, the tool is the
one it was (the object compiled with the Makefile's flags is 3ec0081c's byte for byte, MEASURED) and a wide mode word is refused
with the usage text, exit 2; `clause5-soak dump rint128-class size` exits 0 only from a build that has them.

**The oracle** of the ten class modes is MPFR, through `host/tools/mpfr_c5.h`: mpfr-check's own clause-5 rules, moved out of
`host/tools/mpfr_check.c` into a header both tools include (one copy; `mpfr-check 24 7` printed the same 156 lines, byte for byte,
before and after the move, MEASURED), over mpfr_ieee.h's emulation. rint by attribute, the named variant signalling only an sNaN's
invalid and the Exact one adding inexact iff the value moved, a zero keeping the operand's sign; scaleB the exact product rounded
once; convert the rounding of the exact operand at the destination; cvt_from the integer exactly through mpz; cvt_to a rint at
p + 2 bits, the range test in mpz and the contract's RISC-V FCVT table for the lanes a target cannot hold. All five attributes in
every mode: MPFR answers rmm. `rint128-f32` and `rint256-f32` are checked against **the CPU's fp32 rint** (rint32's oracle and flag
rule): the wide result must EQUAL the fp32 result widened, an exact identity, since the integer part of an fp32 value has at most
24 bits. Each run names its oracle on stderr (`oracle: MPFR <v> with GMP <v>, mpfr_ieee.h's emulation; mpfr_c5.h's clause-5 rules`,
or `oracle: the CPU's float, rint32's: ...`).

| mode | the space (python/c5_class_enum.py; = docs/studies/hx/hx_spaces.out) | indices | k | reach |
|---|---|---|---|---|
| `rint128-class`, `rint256-class` | (structural exponents -3 to p, + the 31 or 39 exponent witnesses) x 2 signs x 4 classes x (4 + W) patterns | 137,344; 537,600 | 2; 1 (a case a lane) | tile |
| `scaleb128-class`, `scaleb256-class` | 3 routes x (p + 1) subnormal strips x 2 x 4 x (4 + W), + 36 overflow + 36 deeper than the last strip | 317,448; 1,370,952 | 2; 1 | tile |
| `conv128to64-class`, `conv256to128-class` | the exponents emin - p - 2 to emax + 1 of the destination (below its last subnormal bit to an overflow) + the source's witnesses, x 2 x 4 x (4 + W) | 1,979,424; 63,208,320 | 1 | host |
| `cvtto128-class`, `cvtto256-class` | exponents -3 to 64 + the witnesses, x 2 x 4 x (4 + W); each operand against i32, u32, i64 and u64 | 91,872; 205,440 | 4 (a case a pair) | host |
| `cvtfrom128-class`, `cvtfrom256-class` | cvtfrom64-class's 190 cells x 4 x 67 + 3; no bit of a 64-bit source is dropped at p = 113 or 237 | 50,923 each | 1 | host |
| `rint128-f32`, `rint256-f32` | every fp32 encoding, widened exactly (an sNaN stays an sNaN), both variants, in batches as rint32 runs | 4,294,967,296 | 1 (an encoding, both variants in its case, as rint32 counts) | tile |

Each is `<lo> <hi> <attribute>` with the verdict clause `, E encodings, S skipped`, and **S is 0 in every one**: cases = k x E. The
tile modes run each case alone and in each lane of its format behind benign operands (1.0, +0), as the fp64 tile modes do: two fp128
lanes and one fp256 unit (docs/ARCHITECTURE.md), so k = 2 and 1 (`-DCLS_LANES_128=1` builds a tool that does not rotate;
`CLS_LANES_256` is the other knob). cvtto compares **every** lane-target pair, the ones a target cannot hold against the FCVT
table, so it skips nothing (cvtto64-class, whose native oracle cannot answer them, skips them). cvtfrom's class axis repeats operands at these formats: its claim is an exact
conversion of every bit length and pattern of the sources, not every class of dropped bits. `dump <mode> size | <lo> <hi>` prints
the operands (32 or 64 hex digits; a cvtfrom source's 16), held line for line to `python python/c5_class_enum.py --dump` (and the
-f32 modes' to python/hardcases.py's widening).

**A pass over a whole space claims** (`Item.claim`, the driver's catalog, under its attribute): for `rint128-class`, "every class of
dropped bits, with a walking one over the kept and dropped bits, at every rounding position of fp128 and its exponent witnesses
(rint128-class's 137,344 indices), each case in each of fp128's 2 lanes, through the fp128 roundToIntegral, both variants, bits and
flags against MPFR (mpfr-check's clause-5 rules), at the class level (L2, PLAUSIBLE)", and likewise by space for the others (scaleB:
"... landing in every one of fp128's 114 subnormal strips by three routes ..."; the conversions without lanes; cvtfrom "an exact
conversion"); for `rint128-f32`, "every fp32 input, widened exactly to fp128, through the fp128 roundToIntegral, both variants, bits
and flags equal to the CPU's fp32 rint widened (an exact identity; L1 over the fp32 slice)". The class-level claims are PLAUSIBLE, on
the structural assumption above.

**What it costs** (MEASURED, WSL cft2204 on the desktop, the software backend, one process, beside other parcels' work): the nine
smaller class spaces whole under five attributes in 97 s together; `conv256to128-class` whole, 63,208,320 cases an attribute, in
69 to 81 s an attribute, 370 s for the five (by hand, at 527f2777; 0 value and 0 flag mismatches, 0 skipped); the two -f32 modes'
2^22 encodings under five attributes each in 126 to 129 s, about 3 microseconds an encoding (two calls of the composed rint), so
about 3.7 hours of a CPU for a whole attribute (COMPUTED). On a tile the class modes are call-bound, a call a case and lane as the fp64 class modes are (the nearest record
is theirs, above: at most 4.1 to 4.25 ms an index of `rint64-class`, four lanes). The study's 5.3 gives 0.40 and 0.78 tile-hours for
the two rint modes over five attributes, 0.06 and 0.13 for the two scaleB modes over four (so about 0.08 and 0.16 over the five here),
and 3.29 and 6.60 for the two -f32 modes over five (ESTIMATE: the fp64 class modes' cases a second, and the probe's rint rates).
**On the card** (the lead's box run of 2026-10-27, the quad, one item a tile; COMPUTED from its slices' seconds): rint128-class
whole in 280 s (about 2.0 ms an index, as the study had it), scaleb128-class whole in 63 s, scaleb256-class whole in 130 s, and
rint256-f32 at 0.51 M encodings a second, so about 2.4 tile-hours an attribute, about 1.8 times the study's figure.

By hand (on the card with `CFT_SOAK_ARTIFACT` and `CFT_XRT_TILES`, as above):

    make -C host clause5-soak MPFR=1
    host/clause5-soak rint128-class 0 137344 rne

The tool's side is tested by `python3 hw/test_c5_wide.py --baseline-tree DIR` (POSIX with MPFR's headers; six to six and a half
minutes in WSL): the build's one warning line and its control, the dumps against the Python reference (6.5 million lines), every
class space whole under every attribute but conv256to128-class (32 slices of 65,536 of it under each; whole with `--thorough`, about
seven minutes more), the refusals, the sabotage control of every mode and attribute, seven plants each red at its check (a class
selector, the shared rule given the wrong attribute, a fault in one fp128 lane caught only by the rotating build, a sticky tree
without its lowest bit, the FCVT table's u32 maximum off by one, a widening that drops a bit, a slice one index short), and the
older modes of the MPFR=1 build byte for byte with another tree's default tool, over 55 invocations.

### The hard-case division and square-root items: what they are, what a skip is, how to run one

Three more modes of the divsqrt soak (host/tools/divsqrt_soak.c, the section "Hard cases":
`div32-hard`, `div64-hard`, `sqrt64-hard`) take `<lo> <hi> <attribute>` over a deterministic **index
space** of constructed operands and call the same batch kernel as the random modes of the
operation, so the oracle (the host CPU's own division and square root in the prevailing rounding
mode), the flag discipline and the sabotage control are theirs. They exist because a sampler cannot
reach what they hold: a quotient of two p-bit significands comes within 2^-p of an ulp of a rounding
boundary with probability about ln 2 / 2^(p-1) a draw, 8 x 10^-8 at fp32 and 1.5 x 10^-16 at fp64
(a stress-run item of 1.45 x 10^10 draws expects 2.2 x 10^-6 of them: docs/studies/SWP-A-coverage.md
section 4.2). One modular inverse builds one: for an odd divisor `my` the dividend with
`mx 2^k = +-1 (mod my)` is the closest a quotient can come to a midpoint (k = p) or to a
representable number (k = p - 1); square root has the same structure in the squares of odd integers.
A division that computes 40 guard bits and ignores the remainder fails on 25 per cent of the
closest-approach-to-a-midpoint cases the generator builds at fp64 and on none of as many random
draws; and a copy of the library
whose guard test is blind to a quotient that close to a midpoint fails 485,236 of the 1.9 million
cases of one slice of `div64-hard` under rne, while 2,000,000 of the random mode's draws pass it
(MEASURED, `hw/test_divsqrt_hard.py`, plants).

**The space.** A mode is a list of segments, smallest first (`divsqrt-soak hard-space MODE` prints
it). An index belongs to one segment and makes **k slots**: for division the four sign
combinations of one operand pair (slot s is the sign of a plus twice the sign of b), for square
root one. Inside a segment an index is 4j + v: j picks the base and v one of four variants of it.

| segment | what its indices build | div32-hard | div64-hard | sqrt64-hard |
|---|---|---|---|---|
| F3a | ties in the subnormal strip: b = 2^(s+3) and an a for which the exact quotient is an odd multiple of half the smallest subnormal, s = 1..p places below the smallest normal, in four bit patterns | 96 | 212 | - |
| F3b | powers of two across the quotient exponent's whole range (every strip, the core, overflow): b = 2^m with a = 2 - ulp or 1.5, and a = 2^m with b = 2 - ulp or 1.5 | 2,028 | 16,364 | - |
| F2 | b = 1 + k ulp and b = 1 - k ulp, k = 1..65,536, with a = 1.0 or 2 - ulp; j = 0, a = 1.0, b = 1 - ulp is the family that broke the Markstein finish | 262,144 | 262,144 | - |
| F1 | exact quotients a = ob oq, b = ob (odd parts below 2^((p-1)/2), keyed), in four exponent classes, one of them with an exact subnormal quotient | 4,194,304 | 4,194,304 | - |
| F0 | closest approach to a midpoint or a representable number, above or below, for odd divisors from the bottom of the binade (A), from the top (D) and, at fp64, keyed with the top 12 fraction bits taking every value once in 4,096 divisors (K) | 8,388,608 + 8,388,608 | 8,388,608 + 8,388,608 + 268,435,456 | - |
| S1 | sqrt(1 + k ulp) for odd k, and x = 4 - k ulp, 1 - k ulp, 4^255 (1 + k ulp) | - | - | 262,144 |
| S0 | the inputs nearest the squares of midpoints: the 2-adic square roots of rho = 8m + 1 (1, -7, 9, -15, ...) in both binade parities, at distance |rho| 2^-2p of the root's grid | - | - | 4,194,304 |
| **indices** (k) | | **21,235,788** (4) | **289,685,696** (4) | **4,456,448** (1) |

**What a skip is.** An index whose construction yields no operand pair; all k of its slots are
skipped. Only two families skip: F0, for a divisor that has no dividend at |N| = 1 for the index's
target and sign in either quotient binade (at fp64 30.7 per cent of the keyed stream, 1 - ln 2
for uniform divisors; 4 slots of 33.5 million within 2^22 ulps of 1.0 and exactly half within 2^22
ulps of 2.0), and S0, for a rho with no root in range for the index's parity (64.6 per cent). The whole spaces, counted by `hard-count` (the builders
alone; MEASURED): div32-hard 64,346,592 cases and 20,596,560 skipped slots, div64-hard
812,489,184 and 346,253,600, sqrt64-hard 1,745,752 and 2,710,696. (The prototype's window
mx >= my skips about 61 per cent of odd divisors; these modes use the sampler's convention, the
dividend doubled when it is below the divisor, which reaches both quotient binades.)

**What it must print.** The first line of the log is `soaking the DEVICE backend: <xclbin>` (or
`soaking the software backend`); the last is the exhaustive modes' line,

    div64-hard rne: 812489184 cases, 0 value mismatches, 0 flag mismatches, 289685696 encodings, 346253600 skipped

and exit status 0. E counts **indices** (the clause's word is the driver's), every (index, slot)
is compared, a case, or skipped, so cases + S = k x E; the cases are not a function of the slice's
bounds, and `divsqrt-soak hard-count MODE LO HI` prints a slice's cases and skipped slots by
segment, then the longest run of consecutive skipped indices, without the library (60 s for the
whole of div64-hard). A slice of 64 or more indices in which every index skipped is **refused by
name** (exit 2, no verdict line): unlike `cvtto32-all`'s all-NaN slices, which are a pass, a run
of skips that long here means the construction is broken - the longest run in the whole spaces is
2 (div32-hard and div64-hard) and 5 (sqrt64-hard; MEASURED by `hard-count`), so a correct tool
never meets the rule. Refused by name too: a range that is empty, reversed, past the space or not a number,
rmm under division (the ties of division are in the subnormal strip, which has no host rounding
mode), and a build whose compiler has no 128-bit integer. Every F0 case is checked in exact
128-bit integers as it is built (|N| = 1 and its sign) and every S0 case (u^2 = rho mod 2^s); a
failure refuses the run, by name. A disagreement lists operands (`MISMATCH ... a=0x... b=0x...`).

**What is proved about the cases, and what is not.** `python/hardcases.py verify` decodes the
operand bits and classifies each case in exact integers (Fractions and isqrt), sharing nothing with
the builders: F0 has |N| = 1 and the designed sign (and its skips are genuine, by a second
construction), S0 has its nearest input rho 2^-2p from the square of a midpoint, S1 has |D| = k^2,
F1's quotient is exact, F2's operands are the designed ones, F3a's quotient is a half-integer of the
subnormal grid s places down, F3b's operand exponents differ by the designed quotient exponent and
its binade is exact. F2 and F3b are structural: their distance to a boundary is computed and not
claimed small. ARGUED at fp64, MEASURED by exhaustion at small precision
(`python/tests/test_hardcases.py`: F0 over every odd divisor and dividend at p = 9 and 10, S0 over
every input of [1, 4) at p = 10, 12 and 14): that F0 builds every dividend at |N| = 1 and only
those, that S0 lists every input at a given distance (the roots of u^2 = rho mod 2^s are four, which
the construction takes whole), and that sqrt(1 + ulp) and the predecessor of 4 are the only inputs
at distance 1 (the next distances are 7, 9, 15, 17, 23, as at fp32 in the study).

| item (per attribute) | indices | k | cases | one quad (COMPUTED) | software backend, one process (MEASURED) |
|---|---|---|---|---|---|
| `div32-hard` (four) | 21,235,788 | 4 | 64,346,592 | 8.0 to 8.5 s | rne run whole: 259 s (0.25 M cases a second), 0 mismatches |
| `div64-hard` (four) | 289,685,696 | 4 | 812,489,184 | 132 to 137 s | slices: the four structural segments (4,473,024 indices) 72 s under rne; the first 2^20 indices of F0A, F0D and F0K 9 to 21 s each under all four; the whole item about an hour a process (COMPUTED from 0.20 to 0.25 M cases a second) |
| `sqrt64-hard` (five) | 4,456,448 | 1 | 1,745,752 | 0.3 s | whole: 9.7 to 11.7 s under each of the five |

The quad figures are cases over four times the median rate of a tile job on the quad in the
2026-10-16 to 19 run (docs/studies/swp-a/stress-final-item-rates.txt: div32 1.90 to 2.02, div64 1.49
to 1.54, sqrt64 1.52 to 1.54 M cases a second a tile; sqrt64 under rmm has no row there and takes rne's),
four tiles on four quarters of the space: all thirteen items in 9.6 minutes. The generator's cost is
not in them (60 s for the builders over the whole of div64-hard, against about 530 s of a tile).
All three reach the tile, as the random modes do: `cft_div` and `cft_sqrt` are composed of tile
passes.

By hand, on a CPU's software backend (it needs only `make -C host divsqrt-soak`, XRT=0, on a 64-bit
Linux) or on the card (the quad's xclbin built with XRT=1, one process a tile, as for the items above):

    host/divsqrt-soak hard-space div64-hard
    nice -n 10 host/divsqrt-soak div64-hard 0 289685696 rne
    N=289685696; JOB=div64-hard; ATTR=rne
    for k in 0 1 2 3; do
      CFT_SOAK_ARTIFACT=$IMG CFT_XRT_TILES=$((k + 1)) nice -n 10 host/divsqrt-soak $JOB \
          $((N * k / 4)) $((N * (k + 1) / 4)) $ATTR > $JOB-$ATTR-q$k.log 2>&1 &
    done; wait; grep -h " cases," $JOB-$ATTR-q?.log

The four lines' encodings add up to N and their skipped slots to the whole space's (346,253,600
for div64-hard). The stress driver names these items since 2026-10-21 (parcel DR3, "The coverage wave
in the driver" below): each is `tile`, with k above, a space that is not 2^32, and its cases held to
cases + S = k x E and, summed over a covered item, to the whole-space figures above.

Known limits. Flags are compared per batch, as in every mode here: a flag the library drops on one
lane among others that raise it is not seen. The families are contiguous segments, so a batch is
nearly always one family, and F1's batches are the one family whose flags are all clear (a spurious
inexact there is seen). Operands are positive normal magnitudes in the four sign combinations;
zeros, infinities, NaNs and subnormal operands stay with the random modes' bands. F0 is built at
one exponent pair (both operands in [1, 2)), F1 and F3 at others with their own significands: the
product of structure and exponent is not swept (the scale lemma of the study, 4.3, argued at
p = 24 and 53), and a closest approach to a midpoint of the subnormal grid that is not a tie is
not built. The fp64 keyed stream is 2^26 of 2^51 odd divisors. The oracle is the host's, so
division under rmm is not checked.

The tool's side is tested by `python3 hw/test_divsqrt_hard.py --baseline-tree DIR` (POSIX with
make and a C compiler; about four minutes when it was written, a minute of it the three whole spaces
counted, and on 2026-10-26 in WSL on the desktop about 6.5 minutes for these groups, 1 more for the
wide modes' groups below and 3.7 for `unchanged`, which since then compares two builds): the
segment tables and 53,104 operand lines against `python/hardcases.py`, the whole-space figures
above, every mode and attribute over 173 slices of the segments' starts, ends and boundaries and
312 across the spaces (each also accepted by the driver's own `parse_soak`), the refusals, a
sabotage control for each mode, the plants (a construction off by one, a slice one encoding or one
skipped slot short, a mode that skips every index, a library whose guard test is blind to the
closest approach to a midpoint, a build with no 128-bit integer, the 40-guard-bit division), and
the random and exhaustive modes of another tree's tool (`git archive REV host | tar -x -C DIR`)
compared byte for byte; `python/tests/test_hardcases.py` holds the generator and the golden
model's answers on its cases to an exact arbiter, and the builders to exhaustion at small precision.

### The wide division and square-root modes (added 2026-10-26, parcel HXa): fp64, fp128 and fp256 against MPFR

Thirty more modes of the divsqrt soak, the first build of the wide-format sweeps Logan approved on
2026-10-26 (docs/ROADMAP.md, "Decided 2026-10-26: the wide-format sweeps"; the design is
docs/studies/HX-wide-sweeps.md, section 6, row 1). They exist only in a tool built with
**`make -C host divsqrt-soak MPFR=1`** (and `MPFR_PREFIX=DIR` for the pinned MPFR 4.2.2 that
`verify/build-mpfr-oracle.sh` puts in `verify/_mpfr-prefix`; without it, the system's). Built without
`MPFR=1` the tool is the one it was, object for object (the object compiled with the Makefile's
flags is byte for byte 0192ab11's), and a wide mode word is refused by name as an unknown op, exit 2;
`divsqrt-soak hard-space div128-hard` exits 0 only from a build that has them. Under `MPFR=1` the
tool is relinked every time, so a binary built without MPFR is never taken for one built with it.

**The oracle.** At fp128 and fp256, MPFR, through `host/tools/mpfr_ieee.h`: mpfr-check's own IEEE
emulation, moved into a header both tools include, so there is one copy of it (the format's
precision; the unbounded result as the overflow and underflow authority, tininess after rounding;
the flags by the oracle's own arithmetic; RMM from a truncation to p + 1 bits). At fp64, the CPU's
double, as in every fp64 mode here, with rmm riding its rne result: neither a square root nor a
reciprocal of a widened fp32 value is ever a tie. A hard case is also its own: every F0 and S0 case
is checked exactly, in GMP, as it is built. The golden model stays the arbiter of a disagreement.

**The second check, by the ladder** (the study's 4.1, rule R1). Where the inputs are narrow values
widened exactly - the fp32 slice and the fp64 hard operands - the library's wide result is rounded
back to the narrow format under the same attribute (mpfr_ieee.h's rounding of an exact value) and
compared with the CPU's own narrow operation, the value and the flags: the rounding's inexact,
underflow and overflow, with the invalid and divideByZero the operand classes decide. A run prints

    sqrt128-f32 rne: 4096 cases, 0 value mismatches, 0 flag mismatches, 4096 encodings, 0 skipped

after the line `  ladder: 4096 of the 4096 cases rounded to fp32 and checked against the CPU's own,
0 value and 0 flag disagreements`; the verdict's mismatches count both checks, and a disagreement of
the second is named `MISMATCH <attribute> ladder a=0x... narrowed=... cpu=0x...`. What the ladder can
see is the top of the wide result only (about 56 of fp128's 113 bits and of fp256's 237 over the
whole slice: the study's 4.1); MPFR checks every bit. Under rmm the narrow CPU result is its rne
result for the square root and the reciprocal (no ties); division of the fp64 hard operands has real
ties at fp64 (F3a) and the CPU no rmm, so there the ladder is not run under rmm, and the stderr line
`oracle: ...` says so. That line names the oracle on every run (MPFR's and GMP's versions).

**The modes and their claims.** Every one is an exhaustive `<lo> <hi> <attribute>` job over its
indices under all five attributes, with the verdict clause ", E encodings, S skipped" (E counts
indices, cases + S = k x E). A pass over the whole space claims, per attribute, the bits and flags
of every case of it:

| modes | the space (indices, k) | a pass over the whole space claims (space, level) | checks |
|---|---|---|---|
| `sqrt64-f32`, `sqrt128-f32`, `sqrt256-f32` | the fp32 slice: every fp32 encoding, 4,294,967,296, k = 1 (zeros, subnormals, infinities and NaNs of both signs; an sNaN widens to an sNaN) | "fp64 (fp128, fp256) square root: every fp32 input, widened, bits and flags (L1 over the fp32 slice)" | the CPU's double (fp64) or MPFR, and the ladder to fp32 |
| `recip64-f32`, `recip128-f32`, `recip256-f32` | the same slice; the operation is 1 / x | "fp64 (fp128, fp256) reciprocal: every fp32 input, widened (L1 over the fp32 slice)" | the same |
| `{sqrt,recip}{128,256}-win-{ones,zeros,alt,key}` | a low-bit window: x = 1.H L in [1, 2), the low 32 fraction bits L every pattern (4,294,967,296, k = 1), the high ones H all ones, all zeros, alternating from the top (1.0101...) or keyed | "fp128 square root: every pattern of the low 32 fraction bits under H = all ones, x in [1, 2) (L1 over the window)" | MPFR |
| `div128-f64hard`, `div256-f64hard` | div64-hard's own indices and operands, widened: 289,685,696, k = 4 | "fp128 (fp256) division on the fp64 hard cases, widened (hard)" | MPFR, and the ladder to fp64 (not under rmm) |
| `sqrt128-f64hard`, `sqrt256-f64hard` | sqrt64-hard's: 4,456,448, k = 1 | "fp128 (fp256) square root on the fp64 hard cases, widened (hard)" | MPFR, and the ladder to fp64 |
| `div128-hard`, `div256-hard` | the families at p = 113 and 237: 289,931,696 and 293,864,352, k = 4 | "fp128 (fp256) division on its own hard cases (hard)" | MPFR |
| `sqrt128-hard`, `sqrt256-hard` | S1 and S0 at p = 113 and 237: 4,456,448 each, k = 1 | "fp128 (fp256) square root on its own hard cases (hard)" | MPFR |

The wide hard spaces are python/hardcases.py's families at p = 113 and 237 with the fp64 modes'
segment sizes (F3a 452 and 948, F3b 262,124 and 4,194,284, F2 262,144, F1 4,194,304, F0A and F0D
8,388,608 each, F0K 268,435,456; S1 262,144, S0 4,194,304), built in GMP. Three draws were one 64-bit
word and are as many as p needs now: F1's odd parts (one word stopped at p = 132), F0K's keyed low bits
(one word left bits 64 to p - 14 of every divisor zero past p = 77) and F3a's alternating tie pattern
(masked to 64 bits as well, found in this build). The next words are splitmix64's stream from the old
seed and the first word is the old draw, so div32-hard, div64-hard and sqrt64-hard are unchanged
operand for operand (`python/tests/test_hardcases.py`; the C tool's dumps compared with 0192ab11's).
python/hardcases.py builds the same spaces, refuses a p at which a family is not defined by name, and
holds the tool line for line (`hard-space`, `hard-dump` and `hard-count` take every new mode word: the
slice and window spaces as one segment, `fp32` and `L`, none skipped; the f64hard names as their fp64
spaces). The whole spaces, counted by `hard-count` (the builders alone; MEASURED in WSL): sqrt128-hard
1,745,011 cases and 2,711,437 skipped slots, sqrt256-hard 1,745,800 and 2,710,648, the longest run of
skipped indices 5 in each, as at fp64; div128-hard 813,470,188 cases and 346,256,596 skipped slots,
div256-hard 829,207,176 and 346,250,232, the longest run 2 in each, within the slices and across
their boundaries (MEASURED on amd-arc-box by the lead with the parcel's box script, its part
`counts`: 16 jobs at once, 99 s, at the parcel's first commit, whose builders are its last's; about
7.4 and 16 minutes of one core each, COMPUTED from 2^20-index slices of each family, F0K nearly all of
it). F0K skips 30.7 per cent of its slots at both precisions (1 - ln 2), F0D exactly half and F0A one
index of its 8,388,608, as the fp64 space's do.

**The controls.** `CFT_SOAK_SABOTAGE=1` flips the first library result of every batch, as in every
mode here: the primary oracle names it, and the batch's element-by-element re-check flips each
element's result again (each is the first of a call of one), so every case of the batch is named
and counted - `65536 value mismatches` for 65,536 cases. `CFT_SOAK_SABOTAGE=2` flips the first CPU
narrow result of every batch instead, and its re-check each element's: the ladder names them
(`MISMATCH <attribute> ladder ...`) and no primary `MISMATCH` line is printed, while the verdict's
value mismatches, which carry both checks, are the ladder's - on the card, `sqrt256-f32 rne: 65536
cases, 65536 value mismatches, ...` beside `ladder: ... 65536 value ... disagreements`. Refused by
name: a range that is empty, reversed, past the space or not a number; an F0 or S0 case that fails
its exact check (exit 2, no verdict).

By hand, on a CPU's software backend or on the card:

    make -C host divsqrt-soak MPFR=1 MPFR_PREFIX=$PWD/verify/_mpfr-prefix   # or the system's MPFR
    host/divsqrt-soak hard-space div128-hard
    nice -n 10 host/divsqrt-soak sqrt128-f32 0 4294967296 rne
    CFT_SOAK_ARTIFACT=$IMG CFT_XRT_TILES=1 host/divsqrt-soak div256-hard 0 293864352 rmm

**Tested** (hw/test_divsqrt_hard.py's groups `wide-agree`, `wide-run`, `wide-sabotage`, `wide-refuse`
and `wide-plants`, in a second copy of host/ built with `MPFR=1`; and its `unchanged` group, which
holds both builds' random, exhaustive and hard-case modes and the hard-case sub-commands to another
tree's tool byte for byte). **On the card** (MEASURED, the lead on amd-arc-box, the parcel's box
script, part `card`, tile 1 of the quad image 4f9921a2, 2026-10-26): all 30 modes under rne for two to
ten seconds each (2.00 to 9.88 s), sqrt128-f32 under the other four attributes and div256-hard's whole
F3b segment under all five, 0 value and 0 flag mismatches in all 39 runs, and the three sabotage runs
failed as they must. With the oracle in line the soak ran F3b, 16,777,136 cases, in 63 to 67 s an
attribute: 0.26 M cases a second, about half the bare call's 0.542 M at fp256 (the study's 5.1), where
the study's model gave about 0.7 of it (the fp64 hard modes' 0.78, less 9 to 20 per cent for the
oracle: ESTIMATE). The stress driver names the items from parcel HXc on ("The wide items in the driver", below).

Known limits. The ladder sees the top bits of the wide result only, and nothing of the windows or
the wide hard spaces, whose inputs are not narrow values. Flags are compared per batch, as
everywhere here. The windows are at one exponent (x in [1, 2), the even parity), sixteen H of the
2^80 and 2^204 there are. The wide hard cases are the fp64 families carried to p = 113 and 237 (F0
at one exponent pair, the keyed stream 2^26 divisors). The oracle runs in line, one case after
another, beside the call, so a soak waits for it: on the card the one long run measured, div256-hard's
F3b, went at about half the bare call's rate (above), so phase 1's hours, which the study COMPUTED from
the bare call (the hard modes at 0.78 of it) with a tenth more for the oracle, are likely too low
until the oracle runs beside the call (the study's phase-2 build item); the slice and window modes'
steady rates on the card are not measured (their clean runs were 2.00 to 4.12 s, the start-up in
them). A tool built without MPFR refuses the wide modes as an unknown op
rather than by a sentence of its own, because that build is the 0192ab11 object.

### The routine sweep (added 2026-11-09, parcel M4X): every argument of a routine, by name, against MPFR, slice by slice

`routine-sweep` runs a math-library routine at fp32 over a slice of its 2^32 arguments, on libcft as the **compiled program** (the
shape the compiler inlines: QUIET, the body, ENDQUIET, RAISE of the flag word, the result deposited), and compares every lane in
bits and flags with MPFR. It exists because fp32's bound has no budget (Logan's answer 3 on M4's study): its evidence is the box's
samples and an exhaustive sweep of the 2^32 arguments of each function, and nothing could run such a sweep. It is the soaks' form
(host/tools/divsqrt_soak.c) so that the card can run it slice by slice: a verdict line, the first sixteen disagreements, the
backend chosen by `CFT_SOAK_ARTIFACT` (unset: the software backend, which is the CPU fallback), `CFT_XRT_TILES` honoured by the
library, a run that keeps no state (resume is the driver's). Parcel M4X2 made it an item of the nightly catalog ("The routine items in the driver", below); the first card run
is the lead's, below.

**Build and images.** On the box: `make -C host XRT=1 XRT_ROOT=/opt/xilinx/xrt MPFR=1 MPFR_PREFIX=DIR routine-sweep`, then
`ldd routine-sweep | grep xrt` in host/ (without `XRT=1` the tool opens no artifact, and every image on the box fails at once: the
XRT=1 trap of CLAUDE.md). It is a target of its own, not in `all`, and always linked with MPFR and GMP. Its images are made by
`python3 -B host/tools/gen_sweep_images.py --out DIR [--names exp,sin] [--attrs rne,...] [--plant NAME] [--bound-shift S]` (DIR must
not exist), which writes for each name and attribute `<name>-fp32-<attr>.cftp` (the program), `.bank` (its constants) and `.marks`
(the lanes that must mark), and `manifest.txt` (name, attribute, instructions, words, the sha256 of each file, `dag_digest`, the
commit, and a `digest` line a name). The tool reads them from `CFT_SWEEP_IMAGES`, else from `sweep-images/` beside the binary
(a `sweep-images/` directory in host/ is ignored by git). atan, asin, acos and atan2 have an image only once parcels M4F1 and M4F2 are merged;
until then the generator skips and names them, and the tool says `no image`.

**Running.**

    routine-sweep <op> <lo> <hi> <rne|rtz|rdn|rup|rmm|all>
    routine-sweep oracle <op> <rne|rtz|rdn|rup|rmm>     hex lanes on stdin; "lane bits flags" a line out; no device, no image
    routine-sweep list                                  the eighteen, each with its digest or `no image` (a row for each n of pown, rootn, compound: 36 rows since M3F3)

`<op>` is `<name>-f32` (exp, exp2, expm1, log, log2, log1p, sin, cos, tan, atan, asin, acos) or `atan2-f32-x<8 hex digits>` (x
fixed, y swept: r0 the lanes' y, r1 the fixed x), and may end `-d<8 hex digits>`, the first 32 bits of the sha256 of the five
attributes' image and bank bytes (image then bank, rne to rmm); a digest that is not the images' is exit 2, which is how a slice is
tied to the fragment it ran. `[lo, hi)` is 0 <= lo < hi <= 2^32, decimal or 0x. A call is 16,384 lanes (`-DLANES=n` at build,
`CFT_SWEEP_LANES` at run): one `cft_program_run_ex` with `lane_flags`, `counts`, `flags_out` and `bus_out` asked for.

**What a lane is held to.** Unmarked: its bits are MPFR's (a NaN is the canonical quiet NaN, 0x7fc00000) and its byte's [4:0] are
MPFR's flags (`ieee_tfn_oracle`, host/tools/mpfr_tfn.h: mpfr-check's own transcendental oracle, moved there). Marked (byte bit 7: a
lane whose last bit the routine's own test could not decide): counted, and its guess compared; a wrong guess is counted and named and
**does not fail the slice**, because the replay decides a marked lane. A lane on the image's `.marks` list that is not marked is a
flag mismatch; a mark not on the list is counted as `off the list` and fails nothing. Each call is held as `check_r24` holds one:
the OR of the bytes is `flags_out`, STATUS[6] is set exactly when a byte's bit 7 is, no byte has bits 6 or 5, every count is 1, STATUS
has no other bit; a failure is a flag mismatch named by the call's range.

**The word `all`** runs the five attributes in one job: the images loaded once, each call run five times, each lane evaluated once
by MPFR. One MPFR evaluation for the five attributes is what keeps the oracle cheap: MEASURED on the software backend (WSL cft2204, `all` over 2^18 lanes, niced, one process) it took 0.28 to 0.78 s a routine for 1,310,720 cases, 0.2 to 0.6 us a case, against 110 to 313 s for the software tile. The fast
path: y = f(x) truncated to p + 1 bits by RNDZ with its ternary, at MPFR's widest exponents; where y is a number, the ternary is not
zero, MPFR's overflow and underflow are clear and 2^-125 <= |y| < 2^127, every attribute's answer follows from y's last kept bit and
its sign, the flags are exactly inexact, and no tie is possible. Every other lane (exact, special, subnormal, overflowing) takes
`ieee_tfn_oracle` under each attribute. `CFT_SWEEP_ORACLE_CHECK=N` runs that beside the fast path on every Nth encoding (4096 by
default, 1 for all; 0 for none); a difference is a value mismatch named `ORACLE`.

**What it prints.** stdout, the verdict `hw/card_stress_lib.py`'s `SOAK_LINE` matches and no other line does:

    exp-f32 all: 81920 cases, 0 value mismatches, 0 flag mismatches, 16384 encodings, 0 skipped
    exp-f32 all: 3 marked (rne 0, rtz 1, rdn 1, rup 1, rmm 0), 0 off the list, 0 guesses wrong
      MARK rtz a=0x33ffffff guess=0x3f800000 right

(cases = 5 E under `all`; an attribute not run is `-` in the second line; `  MISMATCH <mode> a=0x.. lib=0x.. mpfr=0x..`,
`  FLAGS <mode> a=0x.. lib=0x.. mpfr=0x..` and `  MARK ...` lines, sixteen of each at most); stderr, `soaking the software backend` (or
`DEVICE: <artifact>`) as the soaks print it, `oracle: MPFR <v> with GMP <v>, mpfr_ieee.h's emulation`, one
`image <name> <attr>: sha256 <image and bank>, I instructions, K words` an attribute, and
`<op> <mode>: device S s, oracle S s, L lanes a call`. Exit 0 when V and F are zero, 1 when not (and after `  library call failed`),
2 for a usage, image, open or load failure, with no verdict line. Negative controls (each must exit 1): `CFT_SOAK_SABOTAGE=1` flips
the low bit of the first unmarked lane's result of every call (a deliberate difference from the brief's "first result", approved by the lead: a marked first lane would only make a wrong guess, which fails nothing), `=2` a flag bit of its byte, `=3` clears bit 7 of every byte: the call's STATUS check sees that wherever a lane was marked,
and a cleared lane is then judged as unmarked, so one on the image's `.marks` list is also a flag mismatch and one whose guess was wrong a value mismatch (in a slice with no marked lane it sabotages nothing, and says so on stderr).

**What it does not claim.** No slice is "every argument": a run covers exactly [lo, hi). It is not a proof of the routine, only a
comparison with MPFR over the lanes that ran, and MPFR 4.1.0 and 4.2.2 are both correctly rounded, so the verdict does not depend on
which was linked (the `oracle:` line says which was). A marked lane is not decided here: the replay does that. The software
backend's rate is the software tile's; **nothing below is the card's**.

**The first card run (the lead's; a daytime slot ending by 17:50; rev8q, nothing else on the card).** What each step should print is
from the software runs of M4X, 2026-11-09; the card's figures are **not measured**.
1. Software on the box, then tile 1 alone (`CFT_SOAK_ARTIFACT=... CFT_XRT_TILES=1`), the same slices: `exp-f32` under `all` over the
   five 9-lane slices `[lane-4, lane+5)` of exp's marking lanes 0x33ffffff, 0x347ffffe, 0x34fffffc, 0xb4800001, 0xb5000002. Each
   should print `exp-f32 all: 45 cases, 0 value mismatches, 0 flag mismatches, 9 encodings, 0 skipped` and
   `exp-f32 all: 3 marked (rne 0, rtz 1, rdn 1, rup 1, rmm 0), 0 off the list, 0 guesses wrong`; the software and tile verdict and marks
   lines must be equal, 15 marks in all, none off the list.
2. `CFT_SOAK_SABOTAGE=1` once, on one of those slices: exit 1, a `MISMATCH` line for each of the five attributes (the slice's first lane is unmarked under all five, and sabotage flips each call's first unmarked lane).
3. `tan-f32` under `all` over 2^20 lanes (the largest program, 998 instructions): expect `5242880 cases ... 1048576 encodings`; read
   `device s` against `oracle s`. COMPUTED, not measured on the card: a tile runs a routine at about 1/(0.98 ns x instructions) per lane-attribute (BENCHMARKS.md's revision-6 figure, not measured on revision 8), 998 instructions for tan, so about 1.0M cases/s; the tool runs a call and then checks it, so device and oracle times add in one process, and the software run's tan oracle (0.44 s for 2^18 lanes, 0.34 us a case) would be about a third of it.
4. Four processes, one a tile (`CFT_XRT_TILES=1..4`), disjoint 2^24 slices of `exp-f32`: expect `83886080 cases ... 16777216 encodings`
   from each; read lanes a second a tile, with the oracle beside it. COMPUTED, not measured: exp's 387 instructions give about 2.6M cases/s a tile, and the software run's exp oracle (0.51 s for 2^18 lanes, 0.39 us a case) adds about as much time again in each process, so about 1.3M cases/s a process is what to compare the card's figure with.

### The soak at a larger pass size (added 2026-10-20): how to build it, what it prints, what it gives up

**Why.** `cft_div`, `cft_sqrt`, `cft_rint` and `cft_scaleb` are composed of `cft_run` passes over
chunks of at most `CFT_CHUNK` elements (host/include/cft_config.h, 4096), and each soak tool hands
the library `BATCH` operands a call (4096 too: host/tools/divsqrt_soak.c, host/tools/clause5_soak.c).
On the card a pass is a staged run, so the passes set the rate. Logan, 2026-10-20: "Build time
override for now with future plans to make adjustable more easily" (docs/ROADMAP.md, "Decided
2026-10-20"). This is the override; the adjustable form is not built. MEASURED, the lead's,
2026-10-20 (`Data/runs/2026-10-12-math-round/box/batch-chunk/`, which is not in the repository):
on one tile of the quad at revision 8, BATCH and CFT_CHUNK both 16384 ran rint32 2.81 times as
fast as at 4096, rint64 2.00, scaleb32 1.25 and division and square root 1.13 to 1.22, with 0
mismatches; BATCH alone at 16384 changed nothing, since each call was still four passes.

**Build it.**

    make -C host SOAK_CHUNK=16384 soak-chunk
    make -C host XRT=1 XRT_ROOT=/opt/xilinx/xrt SOAK_CHUNK=16384 soak-chunk   # to open an artifact

makes `divsqrt-soak-c16384` and `clause5-soak-c16384` (`.exe` where the platform has it). Each is
compiled `-DCFT_CHUNK=16384 -DBATCH=16384` and linked against `libcft-c16384.a`, a library of its
own: the library's sources compiled `-DCFT_CHUNK=16384` into the directory `soak-c16384/`. XRT=1,
XRT_ROOT and `C5DEFS` act as they do for `divsqrt-soak` and `clause5-soak`. **The default
`libcft.a`, `divsqrt-soak`, `clause5-soak` and every other tool are not touched**: nothing here is
a prerequisite of `all`, sizes sit side by side, and `make -C host clean` removes the products of
every size the build allows (the 16 values below), each by its exact name and only when it is the
right kind of thing: a binary or archive when it is a regular file and no symlink, an object
directory when it is a directory and no symlink. Anything else of those names stays: a symlink to
anything, a dangling symlink, a FIFO, a directory named like a binary, a file named like an object
directory (`soak-c8192`). A `divsqrt-soak-c16384.log` or a `soak-c16384-notes/` of yours stays too.
A regular file with a product's exact name is the build's to remove, which is what `clean` is for.
(The first version used globs, `divsqrt-soak-c[0-9]*`, which took the `.log`; the second removed
the file `soak-c8192` and stopped on a directory with a binary's name; the third excluded only
directories and took a symlink, a dangling symlink and a FIFO; verifier VCK found each.)
.gitignore ignores the binaries and the directory by SHAPE, the name and exactly four
or five digits and nothing after them, so a build leaves the next build id `untracked=none`. A
shape is wider than the list: a four- or five-digit name that is no allowed size
(`divsqrt-soak-c1234`, `divsqrt-soak-c12345`) is ignored by these patterns too, and `clean` leaves
it. A `.log` or an archive of that name is ignored all the same, by the older blanket `*.log` and
`host/*.a`, and not by these patterns. **Refused by name**,
at parse time, when one of these goals is asked
for: no `SOAK_CHUNK` or an empty one; a value that is not one plain decimal number that is a
positive multiple of 4096 up to 65536 (`4097`, `0x4000`, `016384`, `65537` and `16384 8192` are
refused, each message giving the value); and a goal that names another size than `SOAK_CHUNK`
does. The 65536 is a bound this build sets, not a limit found in the library (READ: the scratch is
`malloc` of `CFT_CHUNK` times the element size, host/src/divsqrt.c and host/src/clause5.c; no
index there is narrower than `size_t`; the only check on `CFT_CHUNK` is that it is at least 1,
host/include/cft_config.h; the remote frame cap is 1 GiB and the kernel's `n` argument is 64 bits).
Nothing above 16384 has been run on the card.

**What the tool says.** When BATCH or CFT_CHUNK is not 4096 a tool prints a second line on stderr
after its `soaking the ... backend` line: `soaking with BATCH 16384 and CFT_CHUNK 16384 (the
defaults are 4096)`. The backend line is untouched, because hw/card_stress_lib.py matches it with
anchors. A default build compiles the new line out and prints nothing more, and its object file
is byte for byte the one built before (MEASURED, gcc 11.4 with the Makefile's flags). Both numbers
are the TOOL's own compile-time values, so they are the library's pass size only when the two
match, which these targets guarantee; a hand build with `-DBATCH=16384` alone prints both and is
the lead's first experiment, the one that changed nothing.

**What it gives up.** Read before comparing a chunked run with a default one.

1. **Flags are compared per batch** (the OR over a call; the tools' headers), so a flag defect on
   one operand among many that raise the same flag is hidden, and a larger batch is more operands
   to hide among. With p the share of operands that raise a flag and independence assumed, a
   batch of n has another operand raising it with probability 1 - (1 - p)^(n - 1) (COMPUTED): for
   p = 1/10,000 that is 34% at 4096 and 81% at 16384, for p = 1/100,000 4% and 15%. Parcel CL
   measured the effect itself (docs/VALIDATION.md, its entry: a dropped INEXACT that passes in
   batches and fails alone). **The lane-exact class items stay as they are**: the `*-class` modes
   run an operand a call (`CLS_BATCH`, 1) whatever BATCH is. A chunked soak is for throughput over
   the value comparison, and the per-batch flag comparison is weaker in it.
2. **A random scaleB slice's number of cases follows BATCH.** In `scaleb32` and `scaleb64`
   `count` is cases and a batch takes n = min(count, BATCH) operands against the list's 17 or 27
   exponents, so the cases of a slice are `count` rounded up by whole batches: `scaleb32 100000
   5 rne` ran 139,264 cases at 4096 and 278,528 at 16384 (MEASURED). A count of 17 (or 27) times
   32,768 is the same at both. Every other random mode takes `count` as operands.
3. **The same seed can mean another operand set in `cvtfrom32` and `cvtfrom64`** (random: they draw
   a full batch for each of four source types, clause5_soak.c; READ, not run; the case counts do
   agree). The other modes draw the same sequence at any BATCH.
4. **A call of a few operands is slower.** MEASURED (200,000 calls, two repetitions): `cft_rint`
   at fp64 over 1 operand 767 and 837 ns at 4096, 4,320 and 5,620 ns at 16384; `cft_div` over 1
   operand 16.0 and 18.6 microseconds against 21.3 and 21.8; `strace -c` counts `brk` calls at
   4,003 against 21,001 over 4,000 rint and 1,000 div calls (each composed call mallocs its
   scratch; READ, clause5.c's rint takes three buffers of CHUNK x 8 bytes and one of CHUNK bytes
   at fp64, 410 KB a call at 16384 and 102 KB at 4096). On the card a call is several passes of
   about 260 microseconds (BELIEVED), so this is under 1% there; on the software backend CL's
   class modes took 4.5 s at the default and 11.6 s with the chunked tools.
5. **A sabotaged run's counts follow the calls.** `CFT_SOAK_SABOTAGE=1` flips the first result of
   every library call, so the value-mismatch count of a mode that checks a call whole is about 3.8
   times smaller at 16384 (median over 73 of the sweep's 90 items), and in the modes that re-run a
   failing batch an element at a time it is larger (11 items: a batch whose first result is a NaN
   is not seen to fail, and the larger batch loses fewer of them). **Both sizes FAIL in every
   one** (118 of 118), and the flag-mismatch count is 0 at both in every one: the sabotage touches
   no flag, so it cannot show item 1.

**Evidence** (MEASURED, software backend, WSL cft2204, niced): the driver's 90 sweep items at two
slices each, HC's three hard-case modes under every attribute at the start of every segment and
the end and middle of the long ones, and CL's five class modes over their whole spaces and a
third of them, 352 comparisons
of a default build and a `SOAK_CHUNK=16384` one: **352 of 352 verdict lines identical** (cases,
value and flag mismatches, encodings, skipped; all with 0 mismatches), stdout byte for byte, and
the chunked stderr the default's with the one line added; and 118 sabotaged comparisons that all
fail (above). `python3 host/tests/soak_chunk_check.py --baseline-tree DIR` holds the build: the
refusals by name, the dry run of every recipe, the real build at 16384 and 8192, a probe linked
against each archive with `--wrap=cft_run` that finds the pass size the library really has
(largest pass 16384, 8192 and 4096, for division, square root, rint and scaleB), the stderr
lines, `clean` (the products of all 16 sizes, a synthetic set beside the tree's own build, gone; names
that only begin like a product, a `.log`, a `.txt`, `-old`, `-notes/`, a four- or five-digit name of no
allowed size, a file named like an object directory, a directory named like a binary, and of the
allowed sizes a symlink to a file, a dangling symlink, a FIFO and a symlink to a directory, still
there),
`.gitignore` (every product ignored, and no pattern of this build taking a name that only begins like
one, except the shape itself: the tool's name and four or five digits, which is ignored whether or not
the size is allowed), the default tools' output and objects unchanged against a baseline, and
thirteen planted breakages each caught by the check written for it, the earlier globs, the unguarded
`rm -rf` and `rm -f`, the directories-only test `[ ! -d ]` and the missing symlink test put back
among them, in `clean` and in `.gitignore`. **Not done:** the pass size is not adjustable at run
time. (The stress driver uses these tools since 2026-10-21, with `--sweep-chunk`: "The coverage wave
in the driver", next.)

### The coverage wave in the driver (added 2026-10-21, parcel DR3): the new items, signed records, the pass size

Logan, 2026-10-20: "Class level and hard case to begin, others are long term goals"; on signing, "At the
moment only my device, though built to support a signing key would be good"; on the soak's pass size, "Build
time override for now with future plans to make adjustable more easily". Four parcels built the parts (HC, CL,
SG, CK); this is the driver using them. **The box has not run this code**; the card has run slices of the new
modes only through the lead's smoke (docs/VALIDATION.md, the entry for DR3, says what was run, and where).

**The 35 items.** `hw/card_stress_lib.py` appends them to the catalog, after the scripts' 90 (so no earlier item's
place in the rotation moves), as exhaustive items over a space of their own: `Item.space`, 2^32 for every older
item, the mode's indices for these.

| items (a mode word, then each attribute) | indices (space) | k | reaches | attributes |
|---|---|---|---|---|
| `div32-hard`, `div64-hard` | 21,235,788; 289,685,696 | 4 | tile | rne rtz rdn rup |
| `sqrt64-hard` | 4,456,448 | 1 | tile | those and rmm |
| `rint64-class`, `scaleb64-class` | 35,840; 72,648 | 4 | tile | rint64: five; scaleb64: the four the probe allows |
| `conv64to32-class`, `cvtfrom64-class`, `cvtto64-class` | 136,192; 50,923; 40,768 | 1, 1, 4 | host | four; the probe's; five |

13 hard-case items and 22 class-level ones; 22 tile (the card's rotation takes them with the other 43) and 13 host (the
pool takes them with the other 47). A slice is `<tool> <mode> <lo> <hi> <attribute>`, sliced as every exhaustive item
is (the probe of 2^20, then the measured rate times `--sweep-slice-seconds`, whole 2^20 atoms, at most 2^28 on the card and
2^36 on the pool) over the item's own space, so at the default probe size a class item's first slice is its whole space
and the last slice of a hard-case item is short and ends at the space's end. Each is held to what its verdict line says it covered
(`, E encodings, S skipped`, E counting indices): E the slice's indices and cases + S = k x E. The cases are a function
of the slice only for the class modes but `cvtto64-class` (exactly k x E, `expected_cases` recorded); a hard-case slice's
cases are not (an index with no construction skips all its slots), nor are `cvtto64-class`'s (it skips pairs). So each
item also carries its WHOLE-SPACE figures, and **when an item becomes wholly covered the driver adds up its slices' cases
and skipped slots once and compares them with it**: `whole_space_ok`, or `whole_space_mismatch` naming both. The hard-case
figures are `divsqrt-soak hard-count`'s totals (div32-hard 64,346,592 cases and 20,596,560 skipped, div64-hard
812,489,184 and 346,253,600, sqrt64-hard 1,745,752 and 2,710,696: MEASURED again by this parcel, WSL, one run of each, the
last about a minute), `cvtto64-class`'s the tool's own counts (91,005 / 91,484 / 85,141 / 91,478 / 90,986 compared and
72,067 / 71,588 / 77,931 / 71,594 / 72,086 skipped under rne rtz rdn rup rmm), and k x E and 0 for the other class modes. The
cover rule alone cannot see a tool that skips the wrong indices, and the sum can; the figures are the ones in the documents
above, held to the real tool's logs in the suite (hw/card_stress_fixtures).

**What a pass is.** A class item's is a claim at the class level (L2), PLAUSIBLE and not proved, and a hard-case item's is a
deterministic space of constructed operands, not the operand space: the report says both, under its sweep table, wherever
such an item appears, and shows a coverage of 100% as 100% of the item's own indices (`rint64-class-rne [35,840 indices]`).

**What they cost, and how the rotation treats it.** The rotation picks the item with the fewest slices served per unit of
weight (exhaustive 3, random 1; a tie goes to the catalog's order), a slice being a slice whatever its length, and an item that
is wholly covered leaves it. So a short item does not take more than its slices: the cost of a new item is once a RUN, not once
a cycle. The lane-exact class items run an operand a call and each operand in each of the tile's four lanes, so their cost
is calls. **From the lead's card smoke** (MEASURED, one tile of the quad, rev8, start-up included; docs/VALIDATION.md and the
lead's ledger, "card smoke"): rint64-class 2,000 indices in 8.2 and 8.5 s, scaleb64-class 4,000 in 2.5 and 2.8 s, div32-hard
the first 2^20 indices in 2.6 and 2.5 s, div64-hard 700,000 indices of its F0K segment in 2.3 and 2.4 s, sqrt64-hard
its whole space in 2.8 s each. **Scaled** (COMPUTED, linear in indices with the start-up left in the per-index figure, so
each is an UPPER BOUND on the whole item and a slice that amortises the start-up is faster): rint64-class 4.1 to 4.25 ms an
index, so 147 to 152 s, **about 2.5 minutes an attribute and at most 12.7 for the five**; scaleb64-class 0.63 to 0.70 ms, so 45 to
51 s an attribute and at most 3.4 minutes for the four; div32-hard 2.5 microseconds an index, so at most 53 s an attribute;
div64-hard 3.3 to 3.4 microseconds an index, so at most 16.6 minutes an attribute (15.9 at the shorter of the two times; HC's COMPUTED figure from the stress run's rates
is 132 to 137 s on a quad, 9 minutes of one tile: the segments differ in cost, and the F0K slice the smoke ran is not the
average); sqrt64-hard 2.8 s an attribute. All 22 tile items, once: **at most about 86 minutes of tile time (COMPUTED upper
bound, from the longer of each pair of smoke times: rint64-class 12.7, scaleb64-class 3.4, div32-hard 3.5, div64-hard 66.2, sqrt64-hard 0.2), about 21.5 minutes of the quad's
four**; HC's COMPUTED figure for the thirteen hard-case items is 9.6 minutes of a quad, 38 tile-minutes. The 13 host items run on the pool in
seconds (0.01 to 0.03 s each on the software backend, MEASURED by CL). **How a slow item fits:** its slice is its slice.
A wave of four runs its jobs together and waits for the slowest, so a short job leaves its tile idle for the rest of the
wave - at worst a class job of 150 s beside three 600-s slices idles 450 s, scaleb64-class 550 s - about 74 tile-minutes in
all if all nine class tile items were placed so, once (COMPUTED). The new items are served after every older tile item has
had a slice (ties go to the catalog's order, and they are last in it): on a 60-hour run they begin after the first pass over
the 43 older ones, about 11 waves (BELIEVED two to three hours of sweep time, a few of the quad's 45-minute cycles). To run
them first, name them: `--sweep-items` serves the named items only.

    bash hw/card-stress.sh --until "YYYY-MM-DD HH:MM" --out /data/card-stress-NNNN --earlier-runs /data/card-stress-1016 \
         --sweep-items div32-hard-rne,rint64-class-rne,scaleb64-class-rne,sqrt64-hard-rmm

**Signed records.** `--records` writes each finished sweep slice as a canonical record (docs/SWEEP-RECORDS.md) to
`OUT/sweep-records.jsonl` as the leg finishes, through `hw/sweep_record.py`'s `Exporter`: **version 1 for a card slice, version 2 for a
host-pool slice** (since 2026-10-21, parcel SR2; Logan's word, "10. Yes, change now for DR3's issue").
Every record has the device in it, so a key is needed: **`--sign-key KEYFILE`** signs with a `python/cft_sign.py` key
(Logan's, made once, by him, on the machine that signs, outside every git working tree: `keygen` writes where it is told, and
the driver REFUSES a key inside a working tree, by name `key-in-tree`, and a key file that cannot be read or that others may
read, `key-file`, at the command line, before anything starts), or **`--device-key HEX`** names the device of a public key and
writes the records unsigned, for `sweep_record.py sign` to sign later. `--records` alone is refused by name, as is
`--sign-key` without `--records`, and **`--records` with `--dry-run`** (the exporter refuses a run whose legs came from
stand-ins, and so does the driver, at the command line). A leg the exporter refuses is an event `record_refused` naming the
refusal and the leg, in the log and in metrics.jsonl, and the run goes on; a run the exporter refuses (a run id it cannot
spell) is one event, `records_disabled`. The secret is held in the signer for the run and is in no record, setting or log.
**What it costs:** a signed slice takes 3.0 ms to export (median) and 853 bytes of file on average, so a 60-hour run's 3,300 slices
are about 2.8 MB (READ, SG's measurements on the desktop, docs/SWEEP-RECORDS.md); the driver writes and syncs one line a slice.
Without the flags nothing is written or recorded that was not: no file, no `records` in `run_start`'s settings or in
settings.json, no line in status.txt. `--resume` continues the file (the campaigns it holds are known, so none is written
twice; a different key than the file's is refused, `device`; a torn last line is cut back and said). At the end:

    python -B hw/sweep_record.py verify /data/card-stress-NNNN/sweep-records.jsonl --keyring RING

says clean, with a case total equal to the driver's own coverage of ALL the clean slices it recorded, the card's and the host pool's
(the suite shows it on a real - not dry - run of the driver over test doubles), and a line `by subject: card N clean (CASES cases);
host N clean (CASES cases)`; the `records_summary` event says the same figures. **Host-pool slices are in the file** (they were not
in DR3's, which counted them and said so once, as `records_host_slices`: that event is RETIRED): a host-pool slice is a version-2
record whose subject is the `host/` tree hash, the dirty flag and the compiler's line `run_start` recorded
(`tree.host_src`, `host_src_dirty`, `cc`), signed like a card slice. **A host-pool slice of a run whose `run_start` recorded no
`host/` tree** (every run before 2026-10-20's driver, among them the 2026-10-19 run's first night) **is refused by name** (an event
`record_refused`, `metrics`: "a host-pool slice whose run recorded no host/ tree") and is in `metrics.jsonl` only. The record says
nothing of the machine that computed it (no CPU model, libm version or OS is recorded; docs/SWEEP-RECORDS.md, "Version 2"). The
campaign record of an item says its own space (hw/sweep_record.py, one line, changed at the lead's word on 2026-10-21: every
older campaign's record and id is what it was, held in the suite by one digest over all 125 items taken at 77c5dbca).

**The pass size.** `--sweep-chunk N` (N a positive multiple of 4096 up to 65536, the Makefile's rule, refused by name
otherwise) makes the build step also run `make -C host SOAK_CHUNK=N soak-chunk` with the XRT flags and `C5DEFS` of the
default build, assert the two tools XRT-linked like the others (the build took 2 s in WSL at `-j4`, MEASURED, XRT=0, after the
default build; the XRT=1 build on the box is not measured), and then run **every sweep slice - the card's and the pool's -
with `divsqrt-soak-cN` and `clause5-soak-cN`**; the battery's legs keep the default tools. Each sweep record carries the
`batch` and `chunk` its tool said on its stderr line (`soaking with BATCH n and CFT_CHUNK n (the defaults are 4096)`), parsed
and held to the request: a log without the line, with another number, or (for a default job) with a line at all, is a
`parse_error` naming it. A tool built at 4096 prints no line, so a run at 4096 records 4096 and 4096. Without the flag
nothing changes: no `batch` or `chunk` in any record, none in `run_start` or settings.json. **Parcel CK's findings, as the driver
holds them:** (i) random `scaleb32` and `scaleb64` round their cases up by whole batches (a batch of n operands makes n x 17 or
x 27 cases and takes that many off the count; 100,000 gives 139,264 at 4096 and 278,528 at 16384, MEASURED, the real tool, and
442,368 for scaleb64), so with `--sweep-chunk` a random scaleB slice is held to the cases its BATCH gives
(`expected_cases`, recorded; a default run did not hold any random slice to a count until 2026-10-22: "A random slice is held to its
count", below); (ii) random
`cvtfrom32` and `cvtfrom64` draw n operands for each of four source types in turn inside a batch, so the same draw goes to another
type at another BATCH (MEASURED by the sabotage control's operand list: 0xce824531 is an i32 operand at 4096 and a u32 operand at 16384);
CK's reading of every other random driver is CHECKED (READ, drv_*: each draws an element at a time in order, so its operand
sequence from a state is the same at any BATCH). **The rule:** a random stream is the tool state (seed | 1), and for the
two cvtfrom items the batch too. The seed guard refuses a slice whose stream another (item, n) already started, so a chunked
cvtfrom slice is not refused for a state a default slice used (another stream) and a chunked slice of any other item IS (the
same draws); `--earlier-runs` floors a cvtfrom item's first n only by earlier slices of the same batch and every other item's
by all of them, whatever their batch. The report counts random coverage by tree per batch (`cvtfrom64-rne @batch 16384` is a row
of its own) so streams that differ are not summed. (iii) The tools compare flags per batch, so a larger batch compares them over
more operands (a flag one operand drops among many that raise it is hidden, more likely the larger the batch): the report
says, per item, the slices that ran at each batch other than 4096 and each disagreement's batch; a class-level item compares
flags per operand call whatever the batch is (CLS_BATCH). A host item gains nothing from a larger chunk (the software backend
has no passes to amortise; CK measured CL's class modes at 4.5 s with the default tools and 11.6 s with the chunked ones) and
compares flags over more operands: `--sweep-chunk` is for the tile items, and applies to the pool's slices too, since the flag
names the tools of the sweep. The signed record has no field for the pass size (in either version): a stream of a
chunked run cannot be told from a default run's by its record, only by metrics.jsonl.

**A random slice is held to its count (since 2026-10-22, KL-23).** In a default run no random slice was held to the count it was
asked: a tool that stopped short counted as covered if it printed one case (only random scaleB under `--sweep-chunk` was held). Now
every random slice is, where the tool's counting is known (`Item.random_cases`, one rule for the card's slices and the host pool's;
`expected_cases` is recorded in the slice's `sweep` block, as for a chunked scaleB), and a slice with another number of cases is a
`parse_error` naming both, not covered, served again from the same seed. READ in host/tools/divsqrt_soak.c and clause5_soak.c and MEASURED
with the tools as built at f707fa3b on the software backend (counts 1, 4095, 4096, 4097, 10,000 and 20,000; a real log of each op, scaleB's two (`chunk-scaleb32-c16384.txt` and `chunk-scaleb64-c16384.txt`, at 100,000) included, is in hw/card_stress_fixtures - `rnd-*.txt`, at 10,000 (three batches at
4096) and the chunked tools' at 20,000, and for `div32` and `conv32to64` the older `soak-div32.txt` and `c5-conv32to64.txt`, at 200,000 - and the
suite holds the table to them and the stand-in's own table to the same):

| the tool's cases for a count | ops |
|---|---|
| the count | `div32 div64 sqrt64 rint64 conv64to32 conv32to64 rem32 rem64 logb64 class64` |
| four times the count (a batch draws it for each of four source types) | `cvtfrom32 cvtfrom64` |
| the count and eight (`next_edges64`'s eight cases, once a slice) | `nextup64 nextdown64` |
| the count rounded up by whole batches of 17 or 27 exponents each, which depends on BATCH (4096 in a default run) | `scaleb32 scaleb64` |
| **not held**: the in-range lanes of four targets, a function of the draws (about 2.3 a count for `cvtto32` and 2.0 for `cvtto64`) | `cvtto32 cvtto64` |

**A known limit:** the two `cvtto` ops keep the rule they had, more than zero cases. Their log also says `skipped N lane-target pairs
outside the target range`, and cases + skipped is four times the count (MEASURED: 22,865 + 17,135 and 20,150 + 19,850 at 10,000), which
would hold them; `parse_soak` does not read that line (it is an import of the scheduler's runner, and reading it takes a new parameter), so
it is left. Counts are independent of BATCH for every op but scaleB (a chunked `cvtfrom64` at 16384 and a `nextup64` and a `div64` were
run too). A new random op is red in the suite until it is given a figure or named as drawn.

**Known limits** (docs/VALIDATION.md, the entries for DR3 and SR2): a host-pool slice of a run that recorded no `host/` tree is not
signable (above), and the real 2026-10-19 file holds no host-pool slice at all; python/figure_extracts.py's
`STRESS_TILE_OPS` does not list the five new tile modes, so the stress figures' extractor refuses, loudly, a run that served them,
until FX's list gains them (its filter for cpu legs, which this parcel added, is the one change made there).

### The wide items in the driver (added 2026-10-26, parcel HXc): phase 1 of the wide-format sweeps

Logan, 2026-10-26, on the study's nine questions: "Approve all as recommended" (docs/ROADMAP.md, "Decided 2026-10-26: the
wide-format sweeps"). Parcel HXa built the modes (above); this is the driver running them. **The box has not run this code**: the
lead's box script for it is in the round's records (`box/hxc/`), and docs/VALIDATION.md's entry for HXc says what was run, and where.

**The items, and the claim each makes.** `hw/card_stress_lib.py` has 102 items for HXa's 30 mode words, phase 1 of the study
(docs/studies/HX-wide-sweeps.md, 5.4's ranks 1, 2, 4, 6 and 7, and section 7), **only when the catalog is asked for them**
(`sweep_items(mpfr=True)`; the driver asks when it is given `--mpfr-prefix`). They are appended after the 125 older items, so no
older item's place moves, in the study's rank order, so a run that starts them serves the wide hard cases first (a tie in the rotation
goes to the catalog's order); the rotation's weights are unchanged, exhaustive 3 to random 1, per item (Logan's answer 5). Each is
`tile` (every mode calls `cft_div` or `cft_sqrt`, the composed operations), exhaustive over a space of its own, and held to cases + S
= k x E on every slice and, once wholly covered, to the whole space's figures. A pass over an item's whole space claims, under its
attribute, the bits and flags of every case of it (`Item.claim`; the report says it under its sweep table):

| items | attributes | indices (k) | whole space (cases, skipped) | the claim, by space and level | oracle |
|---|---|---|---|---|---|
| `div128-hard`, `div256-hard` | all five | 289,931,696; 293,864,352 (4) | 813,470,188 and 346,256,596; 829,207,176 and 346,250,232 | "the fp128 (fp256) division's own hard cases (python/hardcases.py's families at p = 113 (237)), bits and flags (hard)" | MPFR |
| `sqrt128-hard`, `sqrt256-hard` | all five | 4,456,448 each (1) | 1,745,011 and 2,711,437; 1,745,800 and 2,710,648 | "the fp128 (fp256) square root's own hard cases ... (hard)" | MPFR |
| `div128-f64hard`, `div256-f64hard` | all five | 289,685,696 (4), div64-hard's | 812,489,184 and 346,253,600, div64-hard's | "the fp64 hard cases of the division (div64-hard's 289,685,696 indices), widened exactly to fp128 (fp256), through the fp128 (fp256) division, bits and flags (hard)" | MPFR, and the ladder to fp64 (not under rmm) |
| `sqrt128-f64hard`, `sqrt256-f64hard` | all five | 4,456,448 (1), sqrt64-hard's | 1,745,752 and 2,710,696, sqrt64-hard's | "the fp64 hard cases of the square root ..., widened exactly to fp128 (fp256) ... (hard)" | MPFR, and the ladder to fp64 |
| `sqrt128-f32`, `recip128-f32`, `sqrt256-f32`, `recip256-f32` | all five | 4,294,967,296 (1) | every index a case, none skipped | "every fp32 input, widened exactly to fp128 (fp256), through the fp128 (fp256) square root (reciprocal 1/x), bits and flags (L1 over the fp32 slice)" | MPFR, and the ladder to fp32 |
| `sqrt64-f32`, `recip64-f32` | all five | 4,294,967,296 (1) | the same | "every fp32 input, widened exactly to fp64, through the fp64 square root (reciprocal 1/x), bits and flags (L1 over the fp32 slice)" | the CPU's double, and the ladder to fp32 |
| `{sqrt,recip}{128,256}-win-{ones,zeros,alt,key}` (16) | rne, rup | 4,294,967,296 (1) | the same | "every pattern of the low 32 fraction bits of x = 1.H L in [1, 2) under H = all ones (all zeros, alternating from the top, a keyed draw), through the fp128 (fp256) square root (reciprocal), bits and flags (L1 over the window)" | MPFR |

That is 4 x 5 + 4 x 5 + 6 x 5 + 16 x 2 = 102 items. Every figure is the tool's own: `divsqrt-soak hard-space MODE` for the
indices and k, `hard-count MODE 0 N` for the whole spaces (MEASURED in WSL by this parcel; div128-hard's and div256-hard's on
amd-arc-box by the lead, eight slices each, summed and held to the box's sums), and the suite holds the catalog to those outputs
(`hw/card_stress_fixtures/wx-*`).

**The MPFR, by name.** `--mpfr-prefix DIR` names the pinned MPFR, the prefix `verify/build-mpfr-oracle.sh` builds. **On the box:
`--mpfr-prefix ~/cft-fp256/verify/_mpfr-prefix`** (MPFR 4.2.2 with GMP 6.3.0, static: HXa's box runs' oracle line). It is refused at
the command line, by name, when DIR is not a directory, has no `include/mpfr.h`, its `mpfr.h` is not the version the script pins (read
from its `MPFR_V`, as the runner's mpfr stage reads it, so the number exists once), or it lacks the static `lib/libmpfr.a` or
`lib/libgmp.a`. With it:
- the build step's make takes `MPFR=1 MPFR_PREFIX=DIR` after the XRT flags and C5DEFS (`make -C host XRT=1 XRT_ROOT=...
  [C5DEFS=...] MPFR=1 MPFR_PREFIX=DIR all device-test api-test remote-test divsqrt-soak clause5-soak`), and under `--sweep-chunk N`
  the `SOAK_CHUNK=N soak-chunk` make takes the same words (verifier VHXa: the chunked MPFR=1 tool's verdicts are the default size's);
- then the step `mpfr divsqrt-soak` (and `mpfr divsqrt-soak-cN`): `hard-space div128-hard` must exit 0 and print the catalog's space
  (only a build with the wide modes has the mode), and one case of `sqrt128-f32` on the software backend - its environment without
  `CFT_SOAK_ARTIFACT` and `CFT_XRT_TILES`, so it cannot open the card - must pass with an oracle line naming MPFR at the pin's
  version. That line is `mpfr_get_version()`, the library the tool LINKED, which a header cannot vouch for. A failure fails the
  step by name and **the run does not start** (`build_failed`, exit 3): a wide item never runs against an MPFR that is not the pin;
- run_start's settings gain `mpfr: {prefix, pin}` and settings.json `mpfr_prefix`;
- the older divsqrt items run on the MPFR=1 binary, whose older modes are the same code (HXa's `unchanged` group holds both builds'
  outputs to the baseline tool byte for byte).

**Without it, nothing changes**: the make lines, the catalog (the 125 items), the rotation, run_start, settings.json and every record
are what they were. A wide item named by `--sweep-items` is accepted at the command line and **refused by the run, by name**: at each
run start, one `skipped` sweep leg for it (`sweep-<item>`, image `-`, reason "a wide item, REFUSED: no --mpfr-prefix ...",
`sweep.refused: no-mpfr-prefix`), which the report lists under its skipped legs and no coverage counts; it is never served, and an
empty wave says why ("a wide item refused for want of --mpfr-prefix"). So a nightly list that names wide items, launched without the
prefix, loses them by name and runs the rest.

**The build's warnings.** The step counted every `warning:` line and said NOTE for any count but two (CLAUDE.md's two
`cft_resident.cpp` lines), so it said it every night: four on a fresh clone (the two soaks' `#pragma STDC FENV_ACCESS`, which gcc
ignores, printed whenever a soak is compiled; READ in the 2026-10-23 and 24 smokes' driver.log) and none when nothing was rebuilt.
Under MPFR=1 `divsqrt-soak` is relinked every time, so its pragma line would be printed every night. Now each make's warning lines
are sorted against the known ones (the two `read_register` lines, each soak's pragma line once): the step says how many, how many
known and how many new, and **a NOTE is said only for a new line**, naming it. The `soak-chunk` make's log is read the same way.

**What it costs.** The study COMPUTED phase 1 at about 133 tile-hours; HXa measured the soak at about half the bare call's rate
with the oracle in line (F3b of div256-hard, 0.26 M cases a second), so phase 1's hours are likely more (the study's phase-2 item,
the oracle beside the call, would recover it).

By hand, on the box (the long run; the smoke takes the same `--mpfr-prefix` when its `--sweep-items` names a wide item):

    bash hw/card-stress.sh --resume --until "YYYY-MM-DD HH:MM" --out /data/card-stress-NNNN \
         --mpfr-prefix ~/cft-fp256/verify/_mpfr-prefix --sweep-items div128-hard-rne,div128-hard-rtz,...

**Known limits.** The signed records (`--records`) do not cover the wide items yet: a wide slice is refused by the exporter by name
(`record_refused`, "not an item of this tree's catalog"), because a campaign record names its oracle as the host FPU and glibc
(hw/sweep_record.py) and the wide items' is MPFR, so no record of one is written until the format names it; every other slice's
record is written as before. The card scheduler (hw/sched/) does not pass `--mpfr-prefix`: its night spec has no field for it yet
(docs/VALIDATION.md, HXc's entry, says what it needs). The driver has not run these items on the card; HXa's box runs ran the modes by
hand. Phase 1's hours, above.

**In the report and on the page (added 2026-10-27, parcel HXd).** Every item line of the report names the item's format (the last column of its tables), and the
wide items are totalled as a group of their own beside the others, inside each tree class ("Coverage per tree", above); the nightly page shows them the same way
("The morning after", below), so that they join a class without moving the figures of the items that were in it.

### The wide clause-5 items in the driver (added 2026-10-27, parcel HXb): the study's ranks 3 and 5, and the host's conversions

Parcel HXb built the twelve wide clause-5 modes ("The wide class modes", above); this is the driver running them. The lead's box run
of 2026-10-27 (the parcel's script, at 527f2777) served seven of the items for twelve minutes, four on the quad's tiles and three on
the host pool, and every slice passed; docs/VALIDATION.md's entry for HXb says what was run, and where.

**The items.** With `--mpfr-prefix`, `sweep_items(mpfr=True)` appends **60 more items after HXc's 102** (287 in all, the 227 before
them in their places): the twelve modes under all five attributes, in the study's order (5.4's rank 3, the class modes of rint and
scaleB; rank 5, the fp32 slice through the wide rint; then the host's conversions, 5.5). Each is exhaustive over its own space, takes
no seed, skips nothing (cases = k x E on every slice, and a wholly covered item is held to k x the whole space, 0 skipped), and is a
`tile` item or a `host` item as its operation is: the rint and scaleB modes call the composed `cft_rint` and `cft_scaleb`, which reach
a tile, and the conversions are libcft's host code, so they run in the host pool (`--host-workers`, 8 by default) and never on the
card. A pass over an item's whole space claims, under its attribute (`Item.claim`; the quotation above gives rint128-class's):

| items | indices (k) | whole space (cases, skipped) | level | reach | oracle |
|---|---|---|---|---|---|
| `rint128-class`, `rint256-class` | 137,344 (2); 537,600 (1) | 274,688 and 0; 537,600 and 0 | class (L2, PLAUSIBLE) | tile | MPFR |
| `scaleb128-class`, `scaleb256-class` | 317,448 (2); 1,370,952 (1) | 634,896 and 0; 1,370,952 and 0 | class (L2, PLAUSIBLE) | tile | MPFR |
| `rint128-f32`, `rint256-f32` | 4,294,967,296 (1) | every index a case, none skipped | exhaustive (L1 over the fp32 slice) | tile | the CPU's fp32 rint, an exact identity |
| `conv128to64-class`, `conv256to128-class` | 1,979,424 (1); 63,208,320 (1) | the indices, 0 | class (L2, PLAUSIBLE) | host | MPFR |
| `cvtto128-class`, `cvtto256-class` | 91,872 (4); 205,440 (4) | 367,488 and 0; 821,760 and 0 | class (L2, PLAUSIBLE) | host | MPFR, and the FCVT table |
| `cvtfrom128-class`, `cvtfrom256-class` | 50,923 (1) | 50,923 and 0 | class (L2, PLAUSIBLE): an exact conversion | host | MPFR |

That is 12 x 5 = 60 items, named `<mode>-<attribute>` (`rint128-class-rne`, ..., `cvtfrom256-class-rmm`). Every figure is the tool's
own (`clause5-soak dump <mode> size`, = python/c5_class_enum.py's and the study's `hx_spaces.out`), and the suite holds the catalog to
those outputs (`hw/card_stress_fixtures/wc-*`, made by the real tool in WSL). `python/figure_extracts.py` counts the six tile modes
among the tile operations (`STRESS_TILE_OPS`, 51), so the extract's reach check agrees with `OP_REACH`.

**The check of the built tool.** `--mpfr-prefix` was already on the make line that builds `clause5-soak` (and on the `soak-chunk`
one under `--sweep-chunk`), so nothing new is built; after `mpfr divsqrt-soak` the build step runs **`mpfr clause5-soak`** (and
`mpfr clause5-soak-cN`): `dump <mode> size` of each of the twelve must exit 0 and print the catalog's space (a tool built without
MPFR=1 does not know the words: its usage, exit 2), and one index of `rint128-class` (`0 1 rne`: two cases, one a lane) on the
software backend - CFT_SOAK_ARTIFACT and CFT_XRT_TILES taken out of its environment - must pass `parse_soak`'s cover rule with an
oracle line naming MPFR at the pin's version. A failure fails the step by name and the run does not start (`build_failed`, exit 3),
as for the divsqrt soak. **The build's warnings** are unchanged: under MPFR=1 `clause5-soak` is relinked every time too, and its
pragma line was already one of the known ones (MEASURED in WSL with XRT=0: the driver's make line with MPFR=1 and its `soak-chunk`
make each print the two soaks' pragma lines and nothing else, both known, none new). Without `--mpfr-prefix` nothing changes, and a
wide clause-5 item named by `--sweep-items` is refused by name like HXc's (a skipped leg, `sweep.refused: no-mpfr-prefix`).

**The stand-ins** (`hw/card_stress_standin.py`) know the twelve modes, their spaces and oracle lines, and refuse them as a build
without MPFR does under `CFT_STANDIN_NO_WIDE`. The suite's dry runs serve one item of each kind to the end of its space (three on the
quad's tiles, three on the pool) and refuse two by name without the prefix. The report and the page know the 60 through the catalog
(`sweep_items(mpfr=True)`), and the report's sentence on the wide items names their oracles.

**What it costs.** The study's 5.3 (ESTIMATE): the four tile class modes about 1.4 tile-hours (rint's for five attributes, scaleB's
for four), the two -f32 modes 3.29 and 6.60 for five; the host items at most about a core-minute an attribute (5.5; MEASURED here on
WSL's software backend: conv256to128-class 69 to 81 s an attribute, whole, the others seconds). The box run's slices (COMPUTED from
their seconds; "The wide class modes", above) agree for the class modes, rint128-class 280 s an attribute, and put rint256-f32 at
about 2.4 tile-hours an attribute, 12 for its five, nearly twice the study's; the box's pool did conv128to64-class in 3 s.

By hand, on the box (the smoke; the host items need the pool, so `--host-workers` must not be 0):

    bash hw/card-stress.sh --until "YYYY-MM-DD HH:MM" --out /data/card-stress-NNNN \
         --mpfr-prefix ~/cft-fp256/verify/_mpfr-prefix \
         --sweep-items rint128-class-rne,scaleb256-class-rmm,rint256-f32-rup,conv128to64-class-rtz,cvtto256-class-rdn,cvtfrom128-class-rup

**Known limits.** As HXc's: the signed records refuse the wide items by name (the exporter's catalog is `sweep_items()`, without
them), and the scheduler does not pass `--mpfr-prefix` yet. The class-level claims rest on the structural assumption above, at fp128
and fp256 as at fp64; the -f32 claims are complete statements over their 2^32 inputs.

**Their formats** (parcel HXd's `OP_FORMAT`, given these twelve when HXb took HXd's merge): `rint128-class`, `scaleb128-class` and
`rint128-f32` "fp128"; `rint256-class`, `scaleb256-class` and `rint256-f32` "fp256"; `conv128to64-class` "fp128 -> fp64" and
`conv256to128-class` "fp256 -> fp128"; `cvtto128-class` and `cvtto256-class` "fp128 -> the integer targets" and "fp256 -> the integer
targets"; `cvtfrom128-class` and `cvtfrom256-class` "the integer sources -> fp128" and "the integer sources -> fp256" - read from
clause5_soak.c's table of its wide modes (`WJOBS`: each job's wide format, and a conversion's destination), and held to it by the suite
(`format_table_checks`). The 60 items are in the report's and the page's `wide` group, as HXc's are (the catalog's `mpfr` flag).

### The routine items in the driver (added 2026-11-09, parcel M4X2): the fp32 routine sweep as items of the nightly catalog

Parcel M4X's `routine-sweep` ("The routine sweep", above) runs a routine of the maths library as its compiled program over a slice of the 2^32 fp32
arguments, on the tile, against MPFR. This is the driver running it, slice by slice, with resume and coverage like every other exhaustive item. Logan's
answers of 2026-11-06 (plan.md): partial coverage is acceptable, the sweeps run on the card, and the M1 and M2 routines are included.

**The items.** With `--mpfr-prefix`, `sweep_items(mpfr=True)` appended **nine items after HXb's 60** (296 in all at M4X2; parcel M4CAT's twelve more, below, make 308; the 287 before them keep their places and every
field: `hw/test_card_stress.py`'s `routine_catalog_checks` hashes `vars()` of the first 125 and of the first 287 and holds them to the hashes taken at f0e301c8, the
base of this parcel, whose tree main's 69d97469 has: the branch was replayed onto main at its merge, each commit with its own tree). One item a routine, named `<op word>-all`, where the op word is `<name>-f32-d<digest>` and the digest is the first 32 bits of the sha256 of the
routine's five images and banks (routine_sweep.c's grammar; `ROUTINE_DIGESTS` in hw/card_stress_lib.py is the table):

| item | | item | |
|---|---|---|---|
| `exp-f32-d043b3bb5-all` | `exp2-f32-dce1e05a9-all` | `expm1-f32-de63ada45-all` | `log-f32-de84c29cb-all` |
| `log2-f32-dc274c957-all` | `log1p-f32-d38ea27d9-all` | `sin-f32-d05eb28b1-all` | `cos-f32-d98b93d46-all` |
| `tan-f32-ddbfd4a4e-all` | | | |

(These nine digests were the real tool's `routine-sweep list` of the lead's run at c99df121, `box/tool-m4x/list.out`; they are unchanged in the thirteen of parcel M4CAT, which the suite holds to the fixture `rs-list.txt` and to
the generator's manifest `rs-images-manifest.txt`, regenerated by that parcel.) Each is exhaustive over 2^32 encodings under `all` (the five attributes in one job: five checks an encoding,
E encodings and none skipped, so a slice's cases are 5 E and a wholly covered item's are 5 x 2^32 with 0 skipped, which the driver's whole-space check holds), reaches
the tile, computes in fp32, takes no seed, and is in the report's and the page's **`routine` group**. atan, asin, acos and atan2 had no item at M4X2 (no fp32 program); parcel M4CAT (2026-11-11, below) added theirs: atan2 is nine items a digest, one for each of `ATAN2_X`, the lead's nine
x (1, -1, one ulp above 1, 2^40, the largest and the smallest normal, a subnormal 3, 0x3fb504f3, 0xc0490fdb), 21 items in all (COMPUTED: 12 x 1 + 9).

**What a pass claims** (`Item.claim`, never "swept", never containing ", under "): *every fp32 x through `<name>` as the compiled program (its images' digest named), each of
the five attributes: an unmarked lane's bits and flags equal to MPFR's, a marked lane counted and its guess compared, not decided (L1 over the fp32 slice)*; for atan2, *every
fp32 y for x = 0x... (what x is), ..., not the whole space of (y, x) pairs*.

**Digests, and how one moves.** The digest is in the item's name, because coverage is keyed by the name: a moved fragment (the routine's source in python/cft_golden/mathlib.py,
its constants, or the compiler's output) gives the generator another digest, the tool refuses the old op word (exit 2: `... names digest X, the images' digest is Y`), and
the table must be changed - with the lead's approval, as python/tests/routine_digests.py is - which makes a NEW item whose coverage starts from nothing; the old item's slices stay in
the files that hold them (the report names an item the catalog no longer holds, in its records' group). The build step fails by name on a table that disagrees with the generator, and
hw/test_routine_sweep.py's `images` leg (in the `mpfr` stage since this parcel) fails the gate at the merge of the fragment, not a night.

**The marks.** `parse_soak` reads the verdict unedited; `parse_routine_marks` (hw/card_stress_lib.py) then reads the tool's marks line, its MARK lines and its timing line, and refuses what
disagrees: not one marks line, another op or mode, a dash where the attribute ran or a number where it did not, a total that is not the sum of the attributes, off the list or wrong above the
total, MARK lines not min(total, 16) (the tool shows sixteen of any kind, right ones included), a MARK line of an attribute that did not run, and - when every mark is shown - WRONG lines,
"(off the list)" lines or an attribute's lines that do not equal the counts. A refusal is a `parse_error`, named. **An off-list mark and a wrong guess are counted and named and leave the
slice `pass`** (decision 6 and 8 of plan.md; the tool exits 0). The record: `counts.marked`, `counts.off_list`, `counts.guesses_wrong`; `extra.marks` (`by_attr`, `named`, `not_named`: the
marks no MARK line named) and `extra.times` (device s, oracle s, lanes a call); `sweep.group: "routine"` (a routine slice's record only: no older item's record gains a field). The report's
**routine block**, under the sweep table, gives for each routine item its claim, its slices, the marks by attribute, those off the list, the guesses wrong, every lane the tool named that was off
the list or wrong (all slices; the first 200 an item in the text, all of them in `--json` under `sweep.routine`), the marks no line named, and the device and oracle seconds summed. The rates
leave routine slices out in a bucket of their own (`left_out.routine`, present only when a run has one): a compiled program with MPFR beside it in one process, whose seconds are in the block.
`status.txt` has a `routine` line (slices, marked, off the list, guesses wrong) once the catalog has the items.

**The page.** The reducer's `RULES["groups"]` names three groups; `after.groups` is written for a class once it has a row of a group other than base served, so every night already published keeps its
fields. The page draws the routine group wherever it draws the wide one: a row at a glance after the base and wide rows, a list of its own after them (never inside the base group), a line in
orange in the chart, the earlier trees' line, the legend and the notes. `SCHEMA` stays 1.

**The build step** (`--mpfr-prefix` only; a run without it builds, plans, runs and records what it did). `routine-sweep` is the last of the make line's targets (after the literal lists, as `rate-probe`
is) and is held to `ldd` for XRT; host/Makefile relinks it every time under `MPFR=1` (`$(SOAK_MPFR_DEPS)`), as the soaks are. Two steps follow `mpfr clause5-soak`:
- **`routine images`**: `python3 -B host/tools/gen_sweep_images.py --out <run>/sweep-images-<stamp>` into a directory that is new each run start, kept, and handed to every routine job as
  `CFT_SWEEP_IMAGES`; the manifest's `commit` must be this checkout's HEAD and its `digest` lines (thirteen since M4CAT) the table's (the step names the routine, both digests and what to update; a digest the table lacks
  is said and does not fail).
- **`mpfr routine-sweep`**: with no `CFT_SOAK_ARTIFACT` and no `CFT_XRT_TILES` in its environment, `routine-sweep list` names the routines of the table (thirteen since M4CAT) with five images and the table's digests, and one job,
  `exp-f32-d043b3bb5 0x33fffffb 0x34000004 all`, passes the soak's rules (45 cases, 9 encodings) and the marks' (3 marked: rne 0, rtz 1, rdn 1, rup 1, rmm 0; none off the list or wrong) with an oracle line
  naming MPFR at the pin. A failure fails the step by name and the run does not start (`build_failed`, exit 3). Without `--mpfr-prefix` a routine item named by `--sweep-items` is refused by name: one
  skipped leg, `refused: no-mpfr-prefix`, its reason saying "a routine item", not "a wide item".
The guard (`card_user`) knows `routine-sweep`: one that holds `CFT_SOAK_ARTIFACT` is a card user. Under `--sweep-chunk` a routine slice runs the one built `routine-sweep` in host/ (the tool has no pass size).

**What a night needs.** No new flag: `--mpfr-prefix <the pinned prefix>` and `--sweep-items` naming the items wanted (the first full-scale run was the nine under `all`, plan.md decision 10); the images are made by the
build step. From a clone that holds these literal texts (the build step reads them): `THE LEGS` in hw/card_stress.py, `THE ROUTINE CORPUS DID NOT REACH EVERY FORM` in host/tests/seq_check.py, `REV8_ORDER` in programs/acceptance.py,
`== card-segrun:` in hw/card-segrun.sh. The guard's process name is `routine-sweep`. The scheduler (hw/sched) builds its catalog without `mpfr` and has no `--mpfr-prefix`, and hw/sweep_record.py's exporter reads
`sweep_items()`: a routine item in a night's spec is refused there by name ("not in the sweep catalog"), as HXc's are. Known limits, as theirs.

**The first card run** is the lead's (rev8q, 2026-11-09 12:58 to 13:00, nothing else on the card; `box/card-m4x/` of the round's folder, three of its logs are the suite's fixtures `rs-card-*`): the five 9-lane
exp slices on tile 1 printed the software's verdict and marks lines, byte for byte; `CFT_SOAK_SABOTAGE=1` exit 1; tan under `all` over 2^20 encodings on tile 1: 5,242,880 cases, device 5.497 s, oracle 3.638 s; four
processes, one a tile, disjoint 2^24 slices of exp: 83,886,080 cases each, 0 mismatches, device 36.3 to 36.7 s, oracle 33.7 to 44.0 s, 82 s wall, about 818,000 encodings a second for the quad (COMPUTED by the lead:
4 x 2^24 / 82 s). Nothing in this section is the card's but those.

**The suite.** `bash hw/test-card-stress.sh --only routine` (group `routine`): the catalog, the marks' parser on the nine real logs (exp's, unchanged by M4CAT) (the box's two software logs, the card's three, four made in WSL) and each damage it must
refuse, the stand-in's lines held to the real ones, the driver's plans and guard, the 21 items served in a dry run (nine at M4X2) with exp covered whole and its whole-space event, the report, the reducer, the refusal, the build step over test
doubles with reds (nine at M4X2; M4CAT added two for atan and atan2), the figure extracts' rule and the Makefile rule; the report's and the page's tests have routine groups of their own. Its plants are `CARD_STRESS_PLANT='M4X2: '`.

### The four inverse routines as items (added 2026-11-11, parcel M4CAT): atan, asin, acos and atan2 in the catalog

Parcels M4F1 and M4F2 built the fp32 programs of atan, asin, acos and atan2 and `gen_sweep_images.py` builds all thirteen; this parcel put their digests into `ROUTINE_DIGESTS`
(hw/card_stress_lib.py), read from the generator's `digest` lines at its base: atan d22abd22, asin 005fc862, acos 2f8ca421, atan2 a86a60d8, which are the digests python/tests/test_mathlib_inv_tw2.py pins.
`sweep_items(mpfr=True)` is then **308 items** (COMPUTED by the suite: 287 + 21; 125 without `--mpfr-prefix`), the 21 routine items at places 288 to 308 in the tool's order, the first 287 and the 125
unchanged (the same hashes). The twelve new are `atan-f32-d...-all`, `asin-...`, `acos-...` and atan2's nine `atan2-f32-x<x>-d...-all` in `ATAN2_X`'s order, each in group `routine`. The fixtures
`rs-list.txt` (the real `routine-sweep list`: thirteen rows, none `no image`) and `rs-images-manifest.txt` (the generator's) were regenerated in WSL cft2204 from a build of 25e398c1, the last code commit before the fixtures' own commit (an earlier pair, from a build of 0b137ab2, was replaced).

**atan2's marks are a range, and the tool's list holds lanes.** The tool judges "must mark" by the images' `.marks` files, a list of lanes. For atan2 the lanes that must mark are a range (every y of the
tiny-quotient band against x = 1: 427,819,008 encodings a sign, COMPUTED by M4F2's drafter, docs/VALIDATION.md), which that list does not hold. So on the atan2 items the card marks those lanes and the tool
counts them **off the list**: the report will show millions of marks off the list and, since the driver keeps a count and at most 16 named MARK lines (`ROUTINE_SHOW`), "marks no MARK line named" as large counts for
them. This is a counted limit of the tool and not a failure. It fails nothing, READ at this commit: routine_sweep.c exits 1 only for `rc || vmis || fmis` (a driver error, a value mismatch or a flag mismatch), and an
off-list mark or a wrong guess is in none of them; `parse_routine` (hw/card_stress_lib.py) takes `parse_soak`'s verdict and adds the marks' counts to `counts` and `extra` ("An off-list mark and a wrong guess leave
it ok"), and `parse_routine_marks` refuses only a log whose lines disagree with each other (a total of more than 16 is checked against `min(total, 16)` MARK lines, so millions are accepted); the build step's
`check_routine` fails on marks only for its own exp smoke (3 marked, none off the list). A range rule in the tool is a later parcel's. What the count does mean: an atan2 slice that passes has its value and flag
mismatches at 0; a lane that the program marks is compared, not decided, as for every routine.

*Note, 2026-11-16 (parcel M4RR; the paragraph above stays as written, and holds for every atan2 record made before this note).* The "later parcel" has come: for an atan2 op
`routine-sweep` classes each lane from y and the fixed x by exact arithmetic as **must mark** (t = |y/x| below 2^-76 (1 - INV_EPS_T)), **band** (to 2^-76 / (1 - INV_EPS_T)) or neither,
the harness's `_tq_band_tw`. A marked lane in the rule is counted in the rule (the new line `<op> <mode>: R in the rule (must mark P, band B), Q must-mark lanes not marked`, and a
MARK line's suffix `(in the rule: must mark)` or `(in the rule: band)`), "off the list" then counts only a mark neither listed nor in the rule, and a must-mark lane left unmarked is a flag
mismatch, so the slice fails. A record made before the rule has no rule counts (the key is absent, never zero) and its atan2 "off the list" holds the rule's lanes, which cannot be told
apart afterwards; the report counts those slices apart. Every atan2 item was fully swept before the rule, so none has a record with it until the items are swept again (docs/VALIDATION.md,
the entry of 2026-11-16, has the accounting and the cost).

### The pow family's items (added 2026-11-24, parcel M3X2): fp32's pow and powr in the catalog, pown, rootn and compound held

Parcel M3F1 built fp32's pow and powr (the triple word); this parcel taught `routine-sweep` to sweep them and put them in the nightly catalog, as parcel M4X2 did the twelve and M4CAT the four.
What this section states about the card is the lead's runs' to make: nothing of this parcel ran on the card, and a pass of one of its slices will be "no disagreement on that slice", never "pow is correct".

**The op words** (host/tools/routine_sweep.c, `parse_op`; one grammar by the routine's kind, each refusal exit 2 with a message that names the rule, each shown by a real log, `rs3-refuse-*`):

| routine | op word | what is fixed, what is swept |
|---|---|---|
| exp ... acos | `<name>-f32[-d<8 hex>]` | every x |
| atan2 | `atan2-f32-x<8 hex>[-d..]` | x fixed (its second operand), every y: stream a the swept y, stream b the fixed x |
| pow, powr | `pow-f32-x<8 hex>[-d..]` | x fixed, **every y**: stream a holds the fixed x, stream b the swept lanes |
| pow, powr | `pow-f32-y<8 hex>[-d..]` | y fixed, **every x**: stream a the swept lanes, stream b the fixed y (atan2's own shape) |
| pown, rootn, compound | `pown-f32-n<token>[-d..]` | n fixed, every x; the token is decimal with an `m` for a minus: `n3`, `nm3`, `n17`, `n2147483647`, `nm9223372036854775808`; no leading zero, no `m0` |

Exactly one of `-x` and `-y` for pow and powr; `-x` keeps atan2's meaning (the fixed second operand of atan2(y, x)) and no other op takes it; `-y` is the pow family's alone; `-n` is the three's alone.
An n beyond int64 is exit 2 naming it, and so is an n beyond the host's `long` (MPFR's integer operand: 32 bits on Windows, where the tool builds and runs, 64 on Linux, where the sweeps run); rootn's n = 0 is refused by name.
**`a=` in every verdict line (MISMATCH, FLAGS, MARK) is the swept lane**, whichever stream it is in, so that `SOAK_DISAGREE` and `parse_routine_marks` read the new ops unedited.

**The images** are `<name>-fp32-<attr>.cftp|.bank|.marks` as before; pow and powr have one set of five each, serving both shapes. pown, rootn and compound are one set of five **for each n**, `<name>-n<token>-fp32-<attr>.*`,
built by `gen_sweep_images.py` at each n of `N_LIST` (2, -2, 3, -3, 17, 2^31 - 1, -2^63), in that order, and their manifest lines and `digest` lines carry the key `pown-n3`, `pown-nm3`. pown's and rootn's fragments are parcel M3F2's (merged at 99f8d079) and compound's is parcel M3F3's (merged at 0bf9f4d5, on the triple word): the generator builds all three at the seven n (21 `digest` lines, no `skipped` line; MEASURED at 1111d75f by parcel M3CR, 316 files). A name whose fragment is refused as "is not built" is still skipped by name once (`skipped <name> not built at fp32`), which is not an error, and `routine-sweep list` then prints `<name>-f32: no image` for it (before M3F2 it did so for all three; none does since M3F3). **How the tool knows which n to look for:** it holds a table of the same seven n
(`NLIST`), the generator's `N_LIST` is the other copy and the catalog's `ROUTINE_NS` a third; `hw/test_routine_sweep.py`'s `build` group reads the first two from their sources and holds all three equal. `list` prints one row for each n that has any
file (`pown-f32-n3: images rne rtz rdn rup rmm, digest ...`) and, for a name with none, the one row `pown-f32: no image`. The `.marks` files of all five names are empty (no lane that must mark is known; the marks are the exact family's, below).

**The exact family, and where it is shown.** At pow(3, 2) = 9 the routine marks by design (docs/studies/M3-pow.md 2.7, question 4 (a): only a power-of-two x at an integer exponent, y = 1, n = 0 and 1 are decided in-lane; every other exact case marks).
At y = 2 about 2^-13 of the x are such lanes (x with at most 12 significant bits: 2^11 mantissas x 127 exponents x 2 signs = 520,192 lanes a slice, COMPUTED), and counting them "off the list" would bury a real off-list mark. The lead's decision (2026-11-24, question 3 (a)):
a marked lane whose true result has at most p + 1 = 25 significant bits (MPFR's ternary 0 at 25 bits with the widest exponents: a point or a midpoint of the grid, which is what golden's `_pow_dyadic`, `_pown_dyadic` and `_rootn_dyadic` return an (m, e) for) is **the exact class**,
counted in the new line `<op> <mode>: X marked on an exact lane` (after the marks line; for pow, powr, pown, rootn and compound ops and no other), not in "off the list". A mark on a lane golden decides in-lane (the class `inlane`: x a power of two with y E an integer, y = 1,
n = 0 and 1, pown with a power-of-two x, rootn with a power-of-two x and |n| dividing its exponent) is a **fault** and stays "off the list". An unmarked exact lane is judged as any unmarked lane; nothing "must mark". The MARK lines of the exact class end ` (exact lane)` and have a
budget of sixteen of their own, so that a slice of thousands of them leaves room for the off-list ones. `routine-sweep exact <op>` (lanes on stdin) prints the class of each (`exact`, `inlane`, `none`) with no image, which `hw/test_routine_sweep.py` holds against golden's three predicates on the lanes of its structured lists.
`parse_routine_marks` requires the line for those ops, refuses it for any other, and the record's counts gain `exact_marked`; the report's routine block adds "N of them on an exact lane" to the marks sentence of those items only, and a run with none of them reports as it did.
compound has no golden predicate (transcend.py has no `_compound_dyadic`): its exact class is the 25-bit rule alone and its in-lane rule n = 0 and 1.

**The items.** `sweep_items(mpfr=True)` was **344** at parcel M3X2 (COMPUTED by the suite: 308 + 36; 125 without `--mpfr-prefix`) was **358** after parcel M3NR (+ the 14 n-keyed, below) and is **365** since parcel M3CR (+ compound's 7): the 308 keep their places, names and fields (their `vars()` hash is the base's: held), and pow's eighteen then powr's eighteen are appended to the routine items:
for each of the nine x of `POW_X` (0.5, 1 - 2^-24, 1 + 2^-23, 1.5, 2, 3, 10, 2^-126, the largest normal) `pow-f32-x<x>-d7043fd38-all` (every y), then for each of the nine y of `POW_Y` (-2, -1, -0.5, 0.5, 1.5, 2, 3, 2^-20, 2^20) `pow-f32-y<y>-d7043fd38-all` (every x), and the same with
powr's digest 8aefb175. The study's lists, typed, in the order of the lead's measured slices. Each is in group `routine`, `mpfr=True`, exact, five checks an encoding over 2^32 encodings, tile, fp32: no figure of the report, the reducer or the page moves for a run without one.
The claim says "every fp32 y for x = 0x... (what it is) through pow as the compiled program (its images' digest d), not the whole space of (x, y) pairs" (or the x for y), the five attributes, and that a mark on an exact lane is counted apart: **a pass is no disagreement on that slice, 2^32 of the 2^64 pairs' line**.
**The 21 n-keyed items (parcel M3NR, 2026-11-26: the 14 of pown and rootn; parcel M3CR, 2026-11-27: compound's 7).** `ROUTINE_N_DIGESTS` (keyed `(name, n)`) has 21 rows: pown's, rootn's and compound's at each of the seven n, in `ROUTINE_NS`' order. Each row makes an item `<name>-f32-n<token>-d<digest>-all` (`pown-f32-n3-d70850195-all`, `rootn-f32-nm9223372036854775808-d37a80323-all`), the digest the generator's `digest pown-n3 <8 hex>` line gives (MEASURED by `gen_sweep_images.py --names pown,rootn,compound`: the 14 of pown and rootn at 5fff2868, equal to parcel M3F2's report; compound's 7, `compound-n2` 30114732, `compound-nm2` e6d0ef97, `compound-n3` 7bb31722, `compound-nm3` 3a1bd1e8, `compound-n17` dea0925f, `compound-n2147483647` 2b45a536 and `compound-nm9223372036854775808` 3c98597e, at 1111d75f, equal to parcel M3F3's report; approved by the lead). **Any of the three at an n with no row is no item**: `--sweep-items compound-f32-n4-d00000000-all` (or pown's or rootn's) is refused by name, naming the table; a word at a row's n with another digest is refused as any routine item with a wrong digest is (not an item). Before parcel M3CR compound had no row (it was not built at fp32). The catalog is **365** items with `--mpfr-prefix` (344 + 21; 125 without) and the routine op words 78 (57 + 21), COMPUTED by the suite at the commit of parcel M3CR (358 and 71 before).

**The digests, and how one moves.** pow 7043fd38 and powr 8aefb175 (the generator's `digest` lines, READ at f7a1ce95 with this parcel's generator, recomputed and approved by the lead). They move as every row does ("HOW A DIGEST MOVES" in hw/card_stress_lib.py): a changed fragment changes the digest, the lead changes the table, the item is new and its coverage starts at nothing.
The build step (`check_routine`) holds the manifest's `digest` lines to both tables by key (`pown-n3`), says a digest the tables lack (and the names the generator skipped) in its detail without failing, reads `routine-sweep list` with a pattern that reads the n-keyed rows too (`pown-f32-n3: ...`) and **fails by name** on a row of either table that is missing or differs, and on an n-keyed name
that has neither a row of an n nor `no image`. A second smoke job runs pow (`pow-f32-y40000000-d7043fd38 0x40400000 0x40400100 all`: 5 marks, all on an exact lane, none off the list) beside exp's, because a step that listed the images and ran only exp would not see a broken pow path.

**The hours, COMPUTED, not run.** *Device.* A program runs a lane under each attribute: (instructions + 5) x 0.98 ns, the 0.98 ns READ from M3X's measured slice (docs/studies/m3/pw32_slice.out.txt). Pow's five images have 930, 925, 926, 926 and 930 instructions (MEASURED, the tool's image lines, rs3-pow-*): (4,637 + 25) x 0.98 ns = **4.57 us a lane under `all`**, so 2^32 lanes are 4.57 us x 2^32 = 19,624 s = **5.45 h of device time** a slice (COMPUTED; the brief's 4.544 us is from M3X's counts, the figure here from the five counts of the images built here).
*Oracle.* 1.2 to 7.7 us a lane (M3X's measured oracle, one call, READ), so 2^32 lanes are 1.43 h at 1.2 us and **9.19 h at 7.7 us** (COMPUTED). **The slice is oracle-bound at the oracle's slow end**: the larger of the two figures there is the oracle's 9.2 h, not the device's 5.45 h, and the device does not set the pace. M3X's lists' means give 9.0 to 9.4 h a slice (READ from the brief's figure, not recomputed here). *The 36.* 36 slices x 9.2 h / four tiles (one process a tile) = 82.8 h, **about 82 hours** on the quad (COMPUTED from the oracle-bound 9.2 h; the range of 9.0 to 9.4 h gives 81 to 85 h). One reading is not settled by this text: the tool runs a call's device time and its oracle time one after the other in its one process (READ, `run_slice`: `run_call`, then the oracle loop), so a slice may take their SUM, 5.45 h + 1.4 to 9.2 h = 6.9 to 14.6 h (an upper reading, ESTIMATE), where the larger-of reading above takes them as overlapped. A measured slice rate on the card, the lead's run, decides it.
pown and rootn now have images (their instruction counts, MEASURED in the generator's manifest at 5fff2868, are 863 to 894 for pown and 869 to 897 for rootn over the five attributes and seven n; pow's are 925 to 930); the hours below were COMPUTED before them and are not redone here: the lead's slice logs (step 4 below) give the rates. compound has an image since parcel M3F3 (its instruction counts, MEASURED in the generator's manifest at 1111d75f, are 1,061 to 1,080 over the five attributes and seven n: 1.14 to 1.17 times pow's, not the 0.89 to 0.94 that the double word's ratio to pow (study 5.1) gave, so the hours that follow, built on that ratio, understate compound's and are to be redone from its slice logs); the 21 slices of the three (**about 39 hours**, INFERRED: pown 6.5 h and rootn 6.6 h a slice, compound 9.3 h, 7 slices each, over four tiles) and the 57 together (about 121 hours, INFERRED: 82 + 39) are estimates (the 14 of pown and rootn about 23 hours of them: (7 x 6.5 h + 7 x 6.6 h) / 4, INFERRED).

**After parcel M3F2's merge** (the lead's procedure, in this order; steps 2 and 3 are done by parcel M3NR, 2026-11-26; the same procedure for compound after parcel M3F3's merge, below): (1) *the lead's, on the box* (MPFR 4.2.2) `python3 -B hw/test_routine_sweep.py --only build,images,oracle,agree,whole,refuse --names pown,rootn,compound`; the generator then builds pown and rootn at the seven n and skips compound by name, so
`routine-sweep list` has **14 rows** `pown-f32-n2 ... pown-f32-nm9223372036854775808` (and `rootn-`) with five images and a digest each, **no `no image` row for them** and `compound-f32: no image`, 15 + 14 + 1 = 30 rows in all (n = -2^63 only where `long` is 64 bits: a Windows build refuses it by name, "does not fit this host's long"); (2) *done (M3NR)* the 14 rows of `ROUTINE_N_DIGESTS`, from the manifest's `digest pown-n2 <8 hex>` lines, approved by the lead (the catalog is then 344 + 14 = 358, the routine op words 57 + 14 = 71);
(3) *done (M3NR)* `bash hw/test-card-stress.sh --only routine,testfiles --no-plants` (its pins `len(full) == 344` and 57 are 358 and 71, the rows are a literal typed in the test), and the report's and page's tests; (4) *the lead's, on the box* the n-keyed slice logs (`rs3-*` of pown and rootn, from the real tool).

**After parcel M3F3's merge, for compound** (parcel M3CR, 2026-11-27; the same four steps): (1) *the lead's, on the box* (MPFR 4.2.2) `python3 -B hw/test_routine_sweep.py --only build,images,oracle,agree,whole,refuse --names pown,rootn,compound` at the tip of m3cr, n = -2^63 and compound's oracle legs included; the generator then builds all three at the seven n and skips none, so `routine-sweep list` has **36 rows**: 15 with a digest and no `no image`, then the 21 `<name>-f32-n<token>` rows (n = -2^63 only where `long` is 64 bits: a Windows build refuses it by name); (2) *done (M3CR)* the 7 rows of compound in `ROUTINE_N_DIGESTS` (the catalog is 358 + 7 = 365, the routine op words 71 + 7 = 78), their digests from the manifest's `digest compound-n2 <8 hex>` lines regenerated at 1111d75f and equal to M3F3's report; (3) *done (M3CR)* `bash hw/test-card-stress.sh --only routine,testfiles --no-plants` and the report's and page's tests (their pins 358 and 71 are 365 and 78, the 21 rows a literal typed in the test, and the plants of M3NR that meant "compound is not built" replaced by M3CR's); (4) *the lead's, on the box* compound's slice logs from the real tool (`rs3-*` for compound's items), the night's item lists and the box gate.

**Known limits.** The sweeps run on Linux: on Windows the tool builds and runs (the desktop's mingw64, MPFR 4.2.2) but n = -2^63 is refused by name (a 32-bit `long`). MPFR below 4.2.0 (WSL cft2204's 4.1.0) refuses powr, rootn and compound at run time (exit 3, `tfn_needs_42`): the tests' legs on them are skipped by name there and run on
the box. `raw_tfn`'s compound branch is the text it was (mpfr_compound_si is off by one ulp for a negative n). The fast path's classification holds both operands for the two-operand routines, and the lanes where the result is exact take the slow path. An off-list mark and a wrong guess fail nothing, as for every routine item; the exact class is the tool's rule and golden's three predicates its test,
held in both directions on the structured lists and not on every lane.

### A routine slice that runs out of time (added 2026-12-02, parcel M3Q): whose timeout it was, the retry, the floor, the report

**Why.** Night 1201 (2026-12-01) had nine ranges of five routine items quarantined, each a slice that timed out twice at the same `(item, lo, hi)`
(`hw/card_stress_report.py` names them now; the figures are in docs/VALIDATION.md's M3Q entry). The slice's limit is `max(180, 3 x --sweep-slice-seconds + 120)`
= 1,920 s, and what ran out of it was INFERRED to be the oracle (MEASURED in the one slow slice that passed: device 292.0 s, oracle 1,603.5 s). The driver took
every timeout for the card's failure to answer (a pause, from the second an image switch, at the sixth `card_lost`), and a timeout taught the slice's size nothing:
the retry was the same size and timed out the same way, and then the range was never served again.

**The tool says what it was doing** (`host/tools/routine_sweep.c`, "what the tool was doing"). Two lines on stderr, which `hw/card_stress_lib.py`
(`ROUTINE_PROGRESS_LINE`, `ROUTINE_STOP_LINE`) reads and a log made before them does not have:

    routine-sweep progress: t=T s: D of N encodings, device S s, oracle S s       every CFT_SWEEP_PROGRESS_S (15; 0 for none) seconds, between calls
    routine-sweep stopped by TERM: in a device call|in the oracle|between calls at t=T s: D of N encodings, device S s, oracle S s, in this phase P s

The stop line comes from a SIGTERM handler that calls only `write`, `clock_gettime`, `poll` (the test hold `CFT_SWEEP_TERM_HOLD` only), `signal` and `raise` (the driver's `timeout` sends TERM on POSIX, twice: to the tool, then to its group; the handler is installed with `sigaction` with TERM masked, so the second TERM waits for the line, and the line is written under it) and adds the
phase in flight to its side's seconds, so the split is the tool's at the stop. The progress line is for where no handler can run (Windows, where the driver ends the
process) and for a TERM that cannot interrupt the call: its `t` counts from the process's start. `CFT_SWEEP_STALL=device:S` or `oracle:S` holds the first call in a phase
for the tests (`hw/test_routine_sweep.py --only lines`). Nothing else of the tool changes.

**The driver says whose timeout it was.** A routine sweep job that timed out keeps status `timeout` (the report, the page's reduce and the scheduler read the
statuses); its record gains `attribution`, from `L.attribute_timeout` (`--attribution-stale`, 60 s):

| the log holds | `by` | counts as the card's failure to answer |
|---|---|---|
| a stop line (or a progress line at most 60 s old at the stop) with the oracle's seconds the larger, and no device call in flight for more than 60 s | `oracle` | **no**: no streak, no pause, no image switch, no `card_lost`; the event `oracle_timeout` says device s, oracle s and the encodings done of the slice |
| the same with the device's seconds the larger | `card` (slow, answering) | yes, as before |
| a stop line `in a device call` that had lasted more than 60 s | `card` (stalled) | yes |
| a progress line older than 60 s at the stop, or no line (an old tool, a tool killed before its first) | `unknown` | yes, as before |

The record also carries `source` (`stop line` or `progress line`), the tool's `t_s`, `done`, `of`, `device_s`, `oracle_s` and, for a stop line, `phase` and `phase_s`
(a progress line: `age_s`). The battery legs, the probe, the host pool and the other sweep tools read nothing of this and are unchanged.

**The retry, the floor and the quarantine.** A routine slice that timed out is served again from the same `lo` at half the size that timed out (to a whole ATOM, 2^20),
down to the floor 2^22 = 4 x 2^20 encodings (`L.RETRY_FLOOR`). Why half: it needs nothing but the record (not the limit, which the record does not hold), and the
cost of a range that cannot finish is bounded: from 97 x 2^20 five halvings reach the floor. Why that floor: at the slowest oracle MEASURED on the box (32.6 k encodings a
second) the floor is 129 s of a 1,920 s limit; a slice that cannot do 2^22 encodings in the limit is slower than 2.2 k a second, 15 times the worst measured. The
cap is kept per item as the timed-out ranges: a later slice that overlaps one is cut to its cap, so the caps recede as the sweep leaves a slow region and the next
slice after the retry passes is sized by `note_rate` (a pass of 20 s or more replaces the op's rate) and by the caps it still overlaps. **Only a slice AT the floor
that fails `--quarantine-after` (2) times is quarantined**; every other failure (a no-device open, a log no parser reads) and every other tool counts as before, at any
size. The events are `slice_retry` (the next cap) and `quarantine` (now with `lo`, `hi` and `attempts`). A resume rebuilds all of it from `metrics.jsonl`
(`load_state` replays the records through the same `slice_failed`); there is no new state file.

**What a resume does with night 1201's nine ranges.** They failed twice at full size and never at the floor, so under this rule **none of them is quarantined** and each is
served again by itself, from its first uncovered `lo`, at half the size that timed out or less (docs/VALIDATION.md's M3Q entry lists each range's next `[lo, hi)` from the
planner's own code over a copy of the records, no card). No flag is needed. A range that really is too slow is quarantined at the floor after six more timeouts (halved from 97 x 2^20: 48, 24, 12, 6, 4, 4 x 2^20, the last two at the floor) of
up to 1,920 s each, in the worst case; to bound a night, name the item out with `--sweep-items`.

**The report and status name it.** `status.txt`'s sweep line counts `quarantined ranges N in M item(s)`. The report's SWEEP COVERAGE has, after the slices line,
`timeouts by whose they were: oracle a, card b, unknown c` (a record with no `attribution`, from before or of another tool, is unknown) and, when any range was
quarantined, one line each: the item, `[lo, hi)` in hex, for a routine item the swept operand's values (pow at a fixed x sweeps y; at a fixed y, x; atan2 at a fixed x,
y; the others x), the attempts, when, and how much of the range a slice has covered since. The header of the list says how many are still skipped by a resume and how
many are `released by the floor rule`: a range the run quarantined by the old rule (two timeouts at one size above the floor) that a driver of this rule serves again,
so that the report and status.txt agree on what is skipped (a range at or under the floor, or one a no-device open or an unreadable log quarantined, is still skipped).
The page (`site/nightly.json`) does not change.

**`CFT_SWEEP_STALL` and `CFT_SWEEP_TERM_HOLD` are test hooks of the tool and a night's tool never sees them.** `CFT_SWEEP_TERM_HOLD=S` (0 to 600, refused by name otherwise) makes the tool's TERM handler wait S seconds
before it writes its stop line, for the test of a second TERM. `CFT_SWEEP_STALL`, set to `device:S` or `oracle:S` in the tool's own environment, holds the first call in that
phase for S seconds, which is how `hw/test_routine_sweep.py --only lines` (it runs the tool directly) puts a TERM into each phase. The driver drops both from the environment of every
sweep job and from the environment of the build step's tool runs (`routine-sweep list`, the exp smoke job and the pow job: `SWEEP_JOB_DROPS`, as `HOST_JOB_DROPS` drops the card's variables), so a
shell that still has one set cannot make a night's slices time out in the oracle, be retried and be quarantined without a word, nor a build step hang. Only a run of the tool by hand, or a test that
starts it itself, can set it. (The tool refuses an S over 86400 by name; the dry suite's value is `oracle:600`.) The driver starts the real routine tool in those places only.

**`--sweep-job-limit S`** replaces the slice's limit by S seconds (0, the default: the rule above); it is the dry suite's way to a timeout in seconds. The dry suite
exercises the timeout in both hosts: under WSL `timeout` sends TERM and the stand-in (`oracleslow:N`, `devicestall`) prints the tool's stop line; under Git Bash the driver
ends the process, no handler runs, and the stand-in's progress lines are what the log holds (the stop-line checks are skipped by name there).

### The card's rates (added 2026-10-28, parcel TP): cases a second a tile by op and format, and the probe leg

On 2026-10-27 Logan asked whether the measurement metrics should also measure throughput at different precisions, "as now each of the formats gets
real work". The answer is two pieces that read the same records two ways: **the night's rates**, taken from the sweep slices the run already makes, and
**the probe leg**, a short run per image with the oracle off that reads the card alone. The page's redesign (Logan, 2026-10-27; parcel PD, 2026-10-29) shows
these figures in its glance, as "How fast"; this parcel made them.

**What a rate is.** A slice's own `rate.value`, the figure the driver records for every sweep leg (`finish_leg`): its cases over its WHOLE duration, the soak
process's start and the host's oracle in it, in cases a second. So it is the PIPELINE's pace on one tile, never the tile's alone; the probe's figure is that
(below), and the ratio of the two names what the oracle and the process cost a night. A case is one element through the op. A **hard** item's index holds k cases
(`HARD_SPACE`: 4 for the divisions, 1 for the square roots) of which the tool compares `counts.cases` and skips the rest (a skipped index skips all its k slots);
the rate counts the cases the tool compared and not the skipped slots, so over an item's whole space they add to the catalog's `HARD_WHOLE` first figure
(div32-hard: 64,346,592 cases, with 20,596,560 skipped, 84,943,152 = 4 x 21,235,788 together), never to k times its indices. The report's test holds that.

**The rows** (the report's last section, `RATES BY OP AND FORMAT`; `rates` in its `--json`, the last key, so that the old summary is the new one without it).
A row is an (image, op, format, level): the sweep slices that ran on a tile of the card (reach tile), at the exhaustive or hard level, with status pass and a
usable rate, and nothing else. `op` is the operation the tile computes - div, recip (cft_div with the dividend 1, kept apart), sqrt, rint, scaleb - from
`RATE_OP`, a table of the catalog's op words which the report's test holds to the catalog both ways; a row's `from` names the catalog ops pooled in it
(scaleb32-all and scaleb32-wide, division's hard cases and its widened fp64 ones, the reciprocal's fp32 slice and its low-bit windows). A row shows, for each tile
(1 to 4 on the quad; `only` for the single and the deep, whose records name no tile), the slices, the median cases a second, the least and the most; for the quad
also `all` (the four tiles' slices pooled, "the median a tile") and `sum of N` (the tiles' medians added, and their least and most, which are then bounds and not
measured quad rates). Every other sweep leg is counted in one of seven buckets, each named in the text with its reason, and the counts add to the legs seen:
**class** (one case a call: a slice times the soak's launch, not a rate), **host** (reach host or the CPU pool: the CPU computes it), **random** (a count of cases
from a seed, not an exhaustive slice), **skipped**, **unknown** (an item or op the catalog does not name), **not_pass** and **no_rate** (no rate in cases/s above 0, no
count of cases, or a tile that is not a tile number). A figure is never zero for want of data: a row with no slice does not exist.

**The data file.** `site/nightly.json` gains ONE top-level field, `rates` (the file's last key): for each night, from that night's own records, `rows` (one line a row:
`all`, the tiles and the sum as figure lists, named by `columns`), `seen`, `used` and `left_out`, and `probe` (null where no probe ran). It is not a field of `nights[i]`,
deliberately: the scheduler's publish step compares every field of the nights the published file holds, and its comparison is symmetric on keys, so a field added to an
earlier night would be refused as `earlier-night-changed`. A top-level field leaves every night the night it was (MEASURED, the base reducer's file and this reducer's, both
run outside any checkout, on each of the lead's seven copies, resume-1020 to nightly-1027: equal in every key and every night but for `rates`), and it gives the nights before
these tools their rows as well, derived from the slices their records hold. **Morning step 2 remakes the whole file, so the first file made by these tools has `rates` for
every night; step 3's `git diff --stat` shows one new block at the end of the file and the nights untouched.** On a file made before the field (MEASURED on night 8's, as
469df913 has it: 8 nights, made by the tools at 02a5f6aa): `--check` of it against nightly-1027's run with these tools, run where git is readable, exits 1 and its first
differences are one, `.rates: missing from the file`, which is the difference between the tools and not a defect of either; and the page of 02a5f6aa and this parcel's page drew
the same tree over it, node for node (digest equal at two clocks), with no rates section. Since the page's redesign (parcel PD, 2026-10-29) a file whose nights have no rows, and
a file without the field, each say so in the glance's block "How fast", in words of their own, and draw no table. The file grows by about
12 lines a night on nights of the base items (MEASURED on the 1026 copy: 442 lines to 524 over its seven nights) and by a line a row on nights of the whole catalog: at most 54
rows (COMPUTED from the catalog: 18 (rate op, format, level) combinations among its tile items at the exhaustive and hard levels, on three images; night 1027's real rows
are 17, MEASURED).

**The page** draws, in its glance at the top, a block "How fast" (since the redesign, parcel PD, 2026-10-29; until then a section "What a tile does a second" beside
the headline): for each image that has rows on the newest night that has any, a small table, the formats (fp32 to fp256) down and the ops (hard-case rows in their own
column) across, each cell the row's median a tile as the file gives it (millions to two places, thousands to one), with the slices, the least, the most and the ops pooled
on hover, and the probe's card-alone figure and ratio beside it on a night that had one. It computes nothing, and says in words where no probe has run yet, where no night
has a row and where the file has no rates; the file's rule is folded under it.

**The probe leg** (`--rate-probe`, off by default; `--rate-probe-seconds S`, 2 by default, at most 2.5). `host/tools/rate_probe.c` (parcel HX's probe made a tool, built the
way the soaks are: `make -C host XRT=1 XRT_ROOT=... rate-probe`, a target of its own, not in `all`) runs div, sqrt, rint, scaleb, fma, mul and add at fp32, fp64, fp128
and fp256 (28 rows), one call of 4,096 elements at a time on the tiles `CFT_XRT_TILES` names. For each row it first checks one call against the software backend, bytes
and flags, and only then times the device call back to back for the stated seconds with no reference computed: **the oracle off** is the timed part, and a probe that
timed wrong answers would be worth nothing, so a row whose check is red is a failing leg. A row the library cannot run on the image (anything but CFT_OK to the
checking call: CFT_ERR_UNSUPPORTED for a format the image lacks) is **refused by the library's own name and never timed**; a refusal is named and is not a failure. One line
a row, `rate-probe: row op=... format=... tile=... elements=... seconds=... rate=... check=ok`, then the counts and the verdict; its negative control is
`CFT_RATE_PROBE_SABOTAGE=1` (a data bit of the device's first result flipped: every row reads one element different, exit 1) and `=2` (a flag bit: every row reads the
flags different, exit 1). The driver runs it once an image a night, at the image's first visit of the process (a resumed run is a process a night), after the battery
and before the sweep: the quad's tile 1 alone (phase `alone`), then its four tiles at once, a process a tile as the sweep's waves run (phase `together`); the single and
the deep once. One leg record a process: kind `probe`, leg `rate-probe`, `tile`, the rows and the phase in `extra`, `counts` {rows, timed, refused, red}, no sweep and no
rate - it is never coverage, a slice, an interval or a skipped leg (a probe that cannot run, as when its estimate would end past the deadline by more than the grace, says
so in an event `rate_probe_not_run`) - and an event `rate_probe` an image. **Its time comes out of the visit's sweep minutes**, and counts as card time in the report. The
report puts the probe's checked rate per tile (the tiles together, else one alone) beside the pipeline's median for the same (image, op, format) and gives their ratio;
where no probe ran it says so and the cells are `-`.
**Card time, ESTIMATE** (from the HX study's 2 s a row, 28 rows a process): about 60 s a process, so about 2 minutes on the quad (two phases) and 1 on the others,
inside the 3 minutes an image that was the budget for it; the driver's estimate is `phases x (28 x (seconds + 0.25) + 10)`, 146 s on the quad at the default. Off,
nothing is recorded, built or written that was not before (the suite holds it).
**Turning it on, and what to read** (the lead's, on amd-arc-box; agents never touch it). First the tool alone, with nothing else on the card:

```
make -C host XRT=1 XRT_ROOT=/opt/xilinx/xrt rate-probe
ldd host/rate-probe | grep xrt          # one line; none means the build left XRT out
CFT_XRT_TILES=1 host/rate-probe $HOME/cardday-rev8q/cft_hw_quad.xclbin 2 > probe-tile1.txt
tail -3 probe-tile1.txt
```

It should end `28 rows, 28 timed, 0 refused, 0 red` and `every check ok`, exit 0; the fp64, fp128 and fp256 rows of div, sqrt, rint and scaleb should be of the
order of the HX study's per-tile figures (docs/studies/HX-wide-sweeps.md, 5.1: div 1.586, 0.947 and 0.542 M elements a second; sqrt 1.458, 0.901 and 0.505) -
BELIEVED the same loop, to be read, not assumed. Then the smoke: add `--rate-probe` to the launcher's driver line (the lead's launcher scripts, outside the tree)
for one `--quick` run, and read the three `rate_probe` events and the report's last section; then on for the night. The tool's real run on the card is not made by
this parcel (docs/VALIDATION.md, TP). A night with a probe leg that is not `pass` has a failing leg: a red row is a wrong answer from the card. The guard (`XCLBIN_TOOLS` in `hw/card_stress.py`) knows
`rate-probe`: one started by hand with an image is a card user to the driver's guard and the scheduler's, as `device-test` is; with `-` (the software backend) it is not.

### Failure policy, processes, and what it guarantees

- **A failing leg** keeps its whole log, says so in its record, and the run goes on. So does an
  unexpected exception in the driver itself: it is recorded as a `driver_error` event with its
  traceback, what the run started is terminated, and the next cycle begins; the fifth in a row
  stops the run, by name. `cft-resident` and `cft-selftest` serve optional legs: if either is not
  built or not XRT-linked, its leg is skipped by name with that reason, and the run goes on.
- **The card not answering** - a no-device open, a tile left running ("already running when this
  handle opens it"), or a hang past the leg's timeout - waits `--retry-pause` (120 s) and retries
  the leg once; the second consecutive time it waits twice as long, opens **another image and
  comes back** (two `dt-i` legs recorded as `recovery`) and goes on to the next leg; after
  `--max-card-failures` (6) in a row the
  driver stops, writes `STOPPED.txt` and leaves the card idle. A leg that reached a verdict on the
  card ends the run of failures; `api-test`, which needs no card, neither ends nor extends it.
- **Timeouts and processes.** Every leg runs under GNU `timeout --signal=TERM -k 60` and
  `nice -n 10` (POSIX), with a Python-side backstop; it signals only the process groups it
  started, by PID, never by a pattern, and ends with none of its children alive.
- **The guard** refuses to start, and waits between legs (up to `--guard-wait-max`), while another
  process uses the card: a tool that opens an xclbin (`device-test`, `hw/card-segrun.sh`, any
  `cft-*`, ...; not `hw/verify-image.sh`, which only reads an image) with an xclbin argument, `acceptance.py`, `seq_check.py` or `cft-segrun` with a
  `--device` that is not `sw`, a soak with `CFT_SOAK_ARTIFACT` in its environment, or `xbutil`
  or `xrt-smi` running `program`, `reset` or `validate`. It detects, never kills. `verify/run.sh`
  runs use no card and are allowed; the run records `beside` when it sees one.
- **The CPU share** is small by design: one battery leg at a time (its own host work, mostly
  single-process Python) and, in a sweep, at most one soak process a tile - four on the quad, one
  on a single image, so 4 of the box's 36 threads at most, about 11 per cent (`--soak-jobs N`
  lowers it) - and, since 2026-10-20, the host pool's `--host-workers` (8) CPU-only soak processes
  beside them, so 12 of the 36 threads at most, a third (`--host-workers N` lowers it) - all under
  `nice -n 10`; the one-time build uses `--build-jobs` (4). The box's other runs (a gate, census
  stages) are CPU-only and share what is left; at `nice` 0 they outrank every job here.
- **The disk**: passing legs' logs are gzipped; the driver checks the free space of its output
  directory and of `/data` before every leg and stops cleanly below `--disk-floor-gb` (5).
- **The deadline** is read between legs: nothing starts after it, and a leg whose estimate would
  end more than `--deadline-grace` (900 s) past it is skipped by name; sweep slices are sized to
  the time left. A leg already running ends on its own.
- **Telemetry**: `xrt-smi` or `xbutil examine -d 0000:02:00.1 -r electrical|thermal|mechanical`
  (each report tries one tool and then the other, and remembers which answered), as JSON where
  it will, else as text, on a timer (300 s) and between legs, with the host's load, memory and
  free disk. **A sample is taken one at a time** (since 2026-10-20): the timer's thread and the
  run's own calls (before a cycle, after its battery, at the end) hold one lock from the first
  examine call to the append, so the records are in the order the readings were taken. Before,
  two overlapping samples could append in the other order; the dry-run test's telemetry check saw
  one pair swapped, once, on a busy desktop (docs/VALIDATION.md, parcel EX). **What the lock can
  cost**: a call that arrives while a sample is in flight waits for it, then takes its own. Every
  examine call is killed at `--telemetry-timeout` (60 s), and a sample is at most 12 calls (three
  reports, two tools, JSON and text), so the wait is at most 720 s, and only if every call hangs;
  a sample that answers takes about a second (BELIEVED: the stand-in's, not timed on the card). A
  run that is stopping (STOP, a signal, the deadline) drops the timer's sample at its next
  examine call, so the run's `end` sample waits for at most one call more: stopping takes at most
  one sample and one timeout longer than before, worst alignment, all calls hung. MEASURED in the
  dry run, every examine call hung and
  `--telemetry-timeout 2`, STOP touched during the first sample: STOP to end 8.4 s without the
  lock (the first two samples overlapped), 11.9 s with the lock alone and 9.8 s with the lock and
  that rule; each hung call was killed at its timeout and none was left running
  (`hw/test_card_stress.py`, group `telemetry`). **The JSON's shape is BELIEVED, not read from a card**: numbers are kept
  under whatever labels their neighbours give them, and a sample with no readable number is
  recorded as such, with its raw text, never as a reading. Add `platform` to
  `--telemetry-reports` for the clocks; it has failed in `xrt-smi` before (docs/VALIDATION.md,
  2026-09-08).

**It guarantees**: the build is asserted (the tree's commit and content, every tool linked to XRT,
the build id, each image against its SHA256SUMS and the hash it was given) before the card is
touched; a stop never comes mid-leg; a leg that fails, hangs or loses the card is recorded and the
run goes on or stops by the policy above; and every count in a record is read from a line the
tool printed. **It does not guarantee**: that the run lasts to Monday (a card that stops
answering, a disk below the floor, a moved tree or a build failure end it, by design, with the
reason written); that a card the tools refuse is distinguishable from one that has failed (both
are `no_device`); that a leg killed at its timeout leaves its tile healthy (it may not; the
recovery is a reload, and the run records what happened); that the guard sees a card user it has
no name for; anything about the card's rate or temperature (neither had been measured when this
was written); or that a sweep disagrees only when the tile is wrong (the oracle is the host CPU;
a disagreement is kept with its operands, and re-running the slice on the software backend,
which the driver does not do, is the next step).

### The morning after: the nightly progress page (added 2026-10-22, parcel NP)

<https://loganw234.github.io/cft-fp256/nightly.html> shows how far the nightly run has come: per tree class the items fully covered
and the night each completed, every item's progress, first uncovered index and an ESTIMATE of its finish, the hours on the card and
the disagreements (none, with the count of completed slices it is none in). It reads `site/nightly.json`, which
`hw/card_stress_progress.py` makes from the run's `metrics.jsonl` by calling the report's `summarize()`; the page holds no figure of its
own. Each morning, once the night has ended (after the weekend's window, Friday 18:00 to Monday 08:00 by Logan's word of 2026-10-24,
that morning is Monday's; `COPY` is the copy's directory, the one holding `metrics.jsonl`):

1. **Copy the night, as now:** the run's directory and the box's sha256s, checked against them. Everything below reads the copy.
2. **Reduce it,** in a checkout with the whole history, the main checkout, **not a depth-1 clone**: `python -B hw/card_stress_progress.py COPY
   --out site/nightly.json` (seconds now, and growing with the square of the nights; the file's `made.commit` is the commit the checkout's tools are at, normally the commit before the data file's own since the routine makes the file before committing it, and the page says "made with the tools at commit"; `--commit SHA` records another, which may be the file's own). The report reads a run's tree from git when the run did not
   record it (parcel RG), which needs that run's commit in the checkout; in a shallow clone the run stays in a class of its own, with the reason.
   It writes nothing, and says why, for a `metrics.jsonl` with an unparsable line in the middle (the report
   goes on without it and says so; a public page must not), a dry-run night, a record before the first run_start, or a field that would
   carry a path, host name, user name or IP address (status 3). A torn last line is noted in the file, not refused.
3. **Check it,** in the same checkout: `python -B hw/card_stress_progress.py --check site/nightly.json COPY` must say the file is what the copy
   reduces to (status 0); a difference names the first fields that differ (status 1), and a file that is not a data file is status 2. Compare `source.metrics_sha256` in the file with the box's line for
   `metrics.jsonl`, and read `git diff --stat site/nightly.json`: one more night, the current classes moved, the earlier nights untouched.
4. **Commit the data file alone:** `git add site/nightly.json`, `git commit -m "nightly data: night N (DATE)"`. The `gates` workflow ignores
   a push that changes this file alone (`paths-ignore` in `.github/workflows/gates.yml`); `pages` redeploys on it.
5. **Push.** A push that changes the data file alone starts `pages` and not `gates` (seen on 2026-10-23: 39f98018, the first such push,
   started `pages` alone), so it cancels no gates run and need not wait for one; a push that changes anything else still waits until no CI
   run is in progress (`gh run list --workflow gates --limit 3`), since gates cancels a superseded run of its branch. Then see `pages` go
   green and the page's health line, the first line of its glance, name the new night and its date.
   **If `deploy-pages` times out, that commit cannot deploy again** (2026-11-06, 21eef8e9, run 42237436905). The step reached its ten-minute timeout, about two minutes
   at `deployment_queued` and eight at `updating_pages`, and cancelled its deployment, whose ID is the commit's SHA. `gh run rerun --failed` then reran the workflow's one
   job (it was one job until 2026-12-04), whose second upload left two `github-pages` artifacts, which deploy-pages refuses. `gh workflow run pages` at the same commit
   creates the same ID and reads "Deployment cancelled" at once (run 42240002676). So it takes a later commit, then `gh workflow run pages --ref main`, or the next
   night's data commit.
   **If `deploy-pages` finds no artifact** ("Found 0 artifact(s)", then "No artifacts named github-pages were found for this workflow run": 2026-11-25, 2026-11-30
   and four runs on 2026-12-04), the upload worked. On 2026-12-04 each failed run's artifact was there when listed afterwards (`gh api
   repos/<owner>/<repo>/actions/runs/<run>/artifacts`), and the deploy, then the step after the upload in the same job, had looked in the same second the upload made
   it. Since 2026-12-04 the workflow is two jobs, `build` (the upload) and `deploy` (`needs: build`), so the deploy starts after the build job has ended. A deploy that
   still finds none is rerun alone, `gh run rerun <run> --failed`, against the build's one artifact (BELIEVED: no deploy has failed since the split). Once, not in a
   loop; read githubstatus.com's incidents first.

A changed tree is a new class (a tile item is counted per RTL tree, a host item per host tree and compiler), so the page's current class
starts from nothing and the earlier one stays as history; a run that recorded no tree is read from git where it can be (the class's label says "read from git at commit X") and else is kept apart by its commit, the label giving the report's reason.
The page's "Skipped" column is the report's count of skipped legs: for the nights before 2026-10-27 it holds the selftest's off-visits and the single's revision-8 leg, which were skipped legs then; from that date a leg a cycle leaves out is no leg ("Legs left out, and legs skipped", above) and the column counts only legs that were due and did not run. The reducer reads nothing of `left_out`, and the data file has no field for it.
`hw/test_card_stress_progress.py` holds all of this (the page in node, against a stub DOM, in its three failure states; SKIP, by name,
without node), and, when `CARD_STRESS_PROGRESS_RUNS` names the copies' directories (separated as PATH is), every shared figure against
`hw/card_stress_report.py --json` on them. Since 2026-10-23 the gate's `cardstress` stage runs it too (the suite's `testfiles` group), and with it its checks of the committed `site/nightly.json` (well-formed, no path or host name, shown by the page); the page's derived note under the label is gone, and the class label alone says that a tree was read from git, wherever the label is shown.

**The wide items on the page (added 2026-10-27, parcel HXd).** Night 1027 is the first to serve the wide items (parcel HXc). Added to a tile class's campaign, they would
have made its card read "40 of 142, 22.4%" (COMPUTED from the data file's 40 items and 78,575,849,296 indices and the 102 items' 272,192,938,512) and redrawn every
earlier night's point at that share, since the chart divides each night's coverage by the class's current space. So **within a class the items are two groups, counted
apart**: the base items (the 71 of 2026-10-25: 40 tile items and 31 host items, as the data file stands; a group is a flag of the catalog, not a number) and the
wide-format items. Each class keeps the base group's figures as they read (`40 of 40`, `100.0% of the campaign's 78,575,849,296 encodings or indices`) and has the wide
group's beside them: since the page's redesign (parcel PD, 2026-10-29) as a row a group in the glance's "How far along" (the share, the items complete, the finish) and
in the class's head under **Item by item** (the covered of the space), where until then they were two blocks of the class's card; **Item by item** lists the wide items
after the base items under a heading of their own, and every item row, and the fully covered list, names the item's format in a tag; the **chart** has a line for each
class and group (the wide group's purple, over its own space, starting the first night it has anything), so an older group's line is the line it was. A class with no wide
item shows its total alone, one row, as it showed one card before the groups. The data file gains, with `SCHEMA` still 1: `format` and `group` on every row; a
class's `groups` (items, complete, covered, space and share of each group it has rows of), beside `total`, which stays over every row; `rules.groups`; and a night's
`after.groups`, written only for a class that has a wide row served, so **the earlier nights of the file are the nights they were** (the scheduler's publish step compares
every field of them). **A data file without the new fields rendered exactly as before until the page's redesign** (MEASURED then: the committed night-7 file, the whole
tree the page builds under its `#app` element in node, old page and new, byte for byte; the `#status` element, hidden when a file draws, is not in that digest;
`hw/test_card_stress_progress.py` keeps the check, since 2026-10-28 on a copy of that file, `hw/card_stress_fixtures/nightly-night7.json`, so
that the morning's data commit does not retire it). Since the redesign (parcel PD, 2026-10-29) such a file renders as the redesigned page draws it: the check's digest,
and the legacy shape's beside it, were moved on purpose to the new page's trees, and a check of meaning beside them holds what each file's glance says to the file
itself (docs/VALIDATION.md, PD). Morning step 2 remakes the whole file, so the first file made by these tools has the new
fields throughout; step 3's `git diff --stat` then shows `now` changed (rows and classes gain fields) and the nights untouched until a wide row is served, and `--check`
of night 7's committed file against its run with these tools names the new fields as missing from the file, which is the difference between the tools, not a defect of
either. Known limits: the status file's coverage lines (`hw/card_stress.py`) still sum the groups, so a morning that quotes them mixes the 71 with the wide items; an item
added to a class mid-life gets the estimate's rule over the class's last three nights, which understates its pace by that much until it has run three nights;
the soak's signed records do not cover the wide items (above).

**With the scheduler, steps 1 to 4 are prepared on the box (added 2026-10-23, parcel S4a; nothing of it has run on the box yet).** When a window job's driver has ended, whatever its outcome and as long as the job started it, the job closes the night out before it ends (`hw/sched/sched_closeout.py`), in five parts that each refuse by name without hiding the others and never change the night's outcome. `report`: the report tool of the clone that ran the night, run on the run directory, its text kept in the job's directory as `report-final.txt` (the run's own `report.txt` is written again by it, as the routine does). `summary`: the same run's `--json` as `window-summary.json`, with this night's disagreements and the run's failed legs read out of it. `sums`: the job's one `SHA256SUMS` lists the job's own records and logs, the smoke's five files (a directory down) and the run's five files by absolute path as the night ended; step 1's copy is checked against it (the run's lines hold for that night only: the next night resumes the directory). `publish`, which is steps 2 to 4: in the scheduler's own clone of the repository (`publish/repo` in the state root), fetched from `code.remote`'s main and checked out detached, so that the tools are main's, the reducer writes `site/nightly.json`, `--check` must be rc 0, `source.metrics_sha256` must equal the sums' line for `metrics.jsonl`, every night the published file holds must be unchanged, and the clone must differ in that file alone; then `nightly data: night N (DATE)` is committed on the local branch `nightly-data`, whose parent is the fetched main (a dry job prepares none). `retention`, below. Nothing pushes, adds a remote or writes to the remote, and no credential is on the box ("Box prepares, lead pushes", Logan, 2026-10-23). The lead reads `python3 hw/sched/cft_sched.py --root DIR status` (the close-out of the newest ended window job; `status JOB` for another), which gives the commit, its parent and the one command that fetches it, then, in the main checkout, `git fetch ssh://USER@HOST/DIR/publish/repo nightly-data` (the host is `publish.fetch_host` in the scheduler's `config.json`, else the box's own name, which the desktop may not resolve), reads `git diff --stat HEAD FETCH_HEAD`, and pushes it as step 5 says (`git push origin FETCH_HEAD:main`; if main has moved since the box fetched it, `git cherry-pick FETCH_HEAD` first, for the commit holds one file). A part that refused is in `status` with its name and the tool's message (`report-failed`, `summary-unreadable`, `sums-incomplete`; for the data commit `publish-no-remote`, `remote-unreachable`, `reducer-refused`, `check-differs`, `metrics-sha-differs`, `earlier-night-changed`, `nothing-to-publish`, `publish-touches-more`, `publish-failed`), and the lead does that step by hand as above. **The routine above stays the way the morning is done, and the box's script the way the night is launched, until the switch (parcel S5).**

### The nightly window in the scheduler (added 2026-10-23, parcel S3a)

The card scheduler (`hw/sched/`, docs/studies/SCHED-A-card-scheduler.md) can now run what `box_nightly2.sh` runs, as a job of kind `window`; **the script stays the way the nights are launched until the switch (parcel S5)**. On the box, as of 2026-10-23, its suite has passed, and its first dry window job and card smoke found the two defects the next paragraph's fixes answer; no window job has passed there yet. The lead writes the night as a spec (the window named in `when.window`, defined in the scheduler's `config.json` by its start, end and zone, with seconds and stated dates allowed, but no weekday and no window longer than a day, so the weekend's window, Friday 18:00 to Monday 08:00 (Logan, 2026-10-24), cannot yet be written there and the script runs it; the commit and its bundle in `code`; `driver.out`, the driver's run directory, `driver.sweep_items`, and `preflight` with the dry tests' `known_flakes` and `noted_failures`), submits it any time before the window opens with `python3 hw/sched/cft_sched.py --root DIR submit night.json`, and launches `serve` as he launched the script (no unit and no crontab). The job waits in the queue until the window is open, takes the card's lock, and does the script's work in the script's order: the clone and its assertions, `make vectors` and the dry tests (only when the commit differs from the last passed window's), the `--quick` smoke (every night), then the driver's long run, resumed, `--until` the window's end. A preflight that fails on a commit whose window never passed falls back, in the record and in `status`, to the last commit whose window did, so the card is not left idle; a failure on a commit that has passed is the night's failure, by name; a night in which the driver started no cycle (the window closed while the job waited for the card) is refused `window-closed` or ends failed, and is never a passed window. The driver ends itself at the window's end; if it runs on past `runner.window_grace_s` the scheduler asks it to stop through its STOP file (not by a signal, and never by a pattern: **the scheduler never signals the long run at all**, Logan's decision of 2026-10-23, "Warn only for now"; a driver still running about five hours past the end is named in the job's record, in `status` and in its end record as an overrun, and the card stays held until it ends or the lead acts, to be revisited when S3b adds the image reload after an unclean end, since a kill could leave the tile unusable), and a `cancel` of the job does the same. `python3 hw/sched/cft_sched.py --root DIR status` shows when the window opens and closes, what the night runs and the preflight's results. Docs/VALIDATION.md's S3a entry has the order the lead runs it in on the box, the spec for tonight's arguments, and the limits.

**The scheduler's environment on the box (added 2026-10-23, parcel S3c, after the scheduler's first runs there).** `serve` can be launched from any shell. For every job that is not dry the scheduler sources `runner.xrt_root`/setup.sh itself, in bash, once, before the clone, and gives what that sets (for example LD_LIBRARY_PATH, PATH and XILINX_XRT) to the build, its `ldd` and `cft-segrun --build-id` checks and every step but the long run, which `card-stress.sh` sources itself; the job's `xrt_env` record names the variables. A machine where it cannot is refused `xrt-setup-failed`; a built tool that cannot run is refused `tool-not-runnable`. Neither is a commit's preflight failure, so the night does not fall back. A dry job needs none of it. Every step runs with `PYTHONDONTWRITEBYTECODE=1`, so `make vectors` no longer leaves a Python bytecode cache under host/tools for the dry tests' `clone-built` check to refuse. Both were found on amd-arc-box: the first dry window job was refused `clone-built` after its own `vectors` step, and the first card smoke `build-id-mismatch` when cft-segrun could not load libxrt_coreutil. Docs/VALIDATION.md's S3c entry has the two findings, the fixes and their checks.

**The close-out and the retention (added 2026-10-23, parcel S4a).** A window job that started its driver ends with the close-out of "The morning after" (the final report, the summary, the sums, the page's data commit prepared), and every window job the runner runs (one refused at its start too; one refused when it was claimed never reaches the runner) ends with its retention, a part of the close-out recorded in the job and shown by `status`: what it would remove, what it removed, what it kept and why. Logan's answer 11, as the lead read it: every record is kept; the log of a PASSING step (a job's top-level `NN-STEP.log` only, not `build.log` and not the files of the smoke's directory) is kept 360 days (then it is replaced by a `.removed` note holding its sha256 and size, and the job's sums are written again) and a failed step's log for ever; a clone the scheduler made (`clones/<full SHA>`, a real directory with a `.git`, in the state root) that no job has used for 14 days (the age is counted from its last use, because the nightly reuses a clone as long as its commit is the same) and that no queued or running job names is removed by its exact path, after its `verify/state` has been copied to `archive/clones/<SHA>.<time>/verify-state` and counted, and is kept, with the reason, if that cannot be done. Anything else in the state root, and the disk floor (`floors`, read and reported, not acted on), is never touched, and a dry job's retention only plans. `publish.fetch_host` in `config.json` is how the desktop reaches the box (the fetch command is built with it).

## The math library's routine entries in the revision-8 set (added 2026-10-19; the card leg ran on rev8q on 2026-10-19)

M1's build, item 6 (docs/ROADMAP.md, "The math library: experiment E1, then M1's build and M2 to
M4"): STATUS[6] and the lane byte on a structured argument, and a routine case in the acceptance
sets. Parcel MA built the software side (docs/VALIDATION.md, 2026-10-19): `programs/acceptance.py
--set rev8` holds six routine entries after its ten workloads - the committed Lotka-Volterra
(exp), diode (expm1, log1p) and culture (exp2, log, log2) references at fp64 and fp256, each with
a structured lane on every tile that the routine marks. The driver's docstring ("The routine
entries") is the definition. **The card leg has run: on rev8q on amd-arc-box, 2026-10-19** (the
lead's; docs/VALIDATION.md, "M1's build, seventh wave, closed ... item 6's card leg passed on rev8q",
built at b665ca5): the set leg printed `acceptance rev8: 6 of 6 PASS ... 118 checks ok, 0 failed, 57
s`, the mark probe opened the card (`xrt, 4 tiles, 4096 slots a lane`), on every entry the structured
lanes carry bit 7 (byte 0x90) in segment 0 with STATUS 0x40 and no other lane or segment does, and with
`--golden all` it printed `6 of 6 PASS ... 124 checks ok, 0 failed, 530 s` (MEASURED, READ in that
entry). What follows is what ran and what it printed, kept so that it can be run again - on another
image, or after a change to the tile, the library or the six.

Four facts that shape the commands:
- **Quad only.** The rule puts all six on `u50-rev8-quad`, read from each image's own words
  (1,537 to 3,642 instructions, 256 scratch slots declared, no R21). `--target u50-rev8-deep`
  selects none of them: the driver prints `FAIL  the set: no entry of --only on u50-rev8-deep` and
  exits 1 (MEASURED on the software backend), and `--target u50-rev8` does the same (READ: the
  filter is the entry's target). rev8a and rev8d have no routine entry, and the set gives an entry
  one target.
- **The stress run runs them since 2026-10-20** (the revision-8 leg, above): `hw/card_stress.py`'s
  table and its test now hold the ten workloads and the six, and the leg names the tree's own libcft with `--lib` for them. Of the box that asks nothing the driver's build does not already
  make: host/libcft.so (XRT=1, ldd-checked), `cft-segrun` and `cft-audit`, and the six's committed
  files, which a checkout has.
- **The lane byte needs libcft's shared library.** A version-1 certificate carries no per-lane
  block: cft-segrun asks the library for R23's byte a lane at format version 2 only, which refuses
  a segment that marks a lane unless an image replays it. So the driver's *mark probe* re-runs
  each segment from its certified start through libcft by ctypes (`--lib`), on the same device and
  image at the same depth, and asks for the block. The library must be the XRT-linked one: built
  without `XRT=1`, `cft_open` of an xclbin answers `no such device`.
- **The record is the software backend's.** The card must reproduce it bit for bit: every
  boundary, the flag words [29, 24, 24, 24], STATUS [64, 0, 0, 0], which lanes carry bit 7 (the
  four structured ones, byte 0x90, segment 0 only) and each segment's block hash. A tile that does
  not mark, marks another lane, or raises another flag fails by name.

On amd-arc-box, from the root of the branch's checkout (no other card user: a manual run is a
card user, and the stress run's guard sees it):

    source /opt/xilinx/xrt/setup.sh
    make -C host XRT=1 XRT_ROOT=/opt/xilinx/xrt cft-segrun cft-audit libcft.so
    ldd host/cft-segrun | grep xrt        # libxrt_coreutil
    ldd host/libcft.so  | grep xrt        # the same; none means an XRT=0 build
    X=$HOME/cardday-rev8q/cft_hw_quad.xclbin
    sha256sum $X                          # 4f9921a25af65444abc5c267fff1117a8e14abbc16a75de643e43c9dbf6ef53b
    python3 programs/acceptance.py --set rev8 --legs set --device $X --target u50-rev8-quad \
        --segrun host/cft-segrun --audit host/cft-audit --lib host/libcft.so \
        --only lotkavolterra-rk4-tangent-fp64,lotkavolterra-rk4-tangent-fp256,diode-rk4-tangent-fp64,diode-rk4-tangent-fp256,culture-rk4-tangent-fp64,culture-rk4-tangent-fp256 \
        > routines-rev8q.log 2>&1; echo rc=$?

**What it must print** (the software backend's run, MEASURED; the card's differences are marked):
- exit 0, and last, `acceptance rev8: 6 of 6 PASS on $X as u50-rev8-quad (set); 118 checks ok, 0
  failed, N s`. The software backend counts 117: the marks' controls add one on a card, the
  planted image (COMPUTED from the code, not run on a card). `N` was BELIEVED 150 to 300 (below); on the
  card it was 57 (MEASURED, the lead's, rev8q, 2026-10-19: 118 checks, as predicted).
- six `PASS` lines, each `... on xrt, flags [29, 24, 24, 24], status [64, 0, 0, 0]; every digest
  the set's, cft-audit accepts in full, no golden audit here (seq.py's cost), the spot check holds,
  4 structured lanes mark (bit 7, STATUS[6])`, and per entry fourteen `ok` lines, among them (the
  software backend's wording, a card's `xrt` and `device-tiles 4`):
  - `the rule's image is u50-rev8-quad, read from the image's own words`
  - `the certificate reads; backend xrt, device-xclbin 4f9921a25af65444, device-tiles 4, scratch
    depth 4096` and `the device is u50-rev8-quad's tiles and depth`
  - `the mark probe opened the certificate's device: xrt, 4 tiles, 4096 slots a lane, image
    4f9921a25af65444`
  - `the probe's 4 segments, re-run from their certified starts, end where the certificate's
    boundaries do, bit for bit, with its flag words and STATUS`
  - `R23's identities hold on every segment's block`
  - `the structured lanes mark: lanes [3, 67, 131, 195] carry bit 7 of their byte (0x90) in segment
    0 and its STATUS 0x40 carries STATUS[6]; bit 7 is set on no other lane of any segment,
    STATUS[6] in no other segment` (lanes [3, 19, 35, 51] at fp256)
  - `every boundary hash, flag word and STATUS is the set's (5 boundaries, flags [29, 24, 24, 24]),
    and so are the marked lanes with their bytes and the 4 per-lane blocks' hashes`
  - `cft-audit accepts it in full`, `the golden spot check`, `the golden mark check - segment 0`
- then the controls, once: 16 `ok` lines (the set's), then the marks' controls, 17 (18 on a
  card), none `FAIL`.
- A failure names its check. A tile that does not mark is `the structured lanes mark: lane L (tile
  T ...) has byte 0x10 in segment 0, without bit 7`; a STATUS that disagrees with the
  certificate's, a flag word or an end state that does is under `the probe's 4 segments ... end
  where the certificate's boundaries do`, and one that disagrees with the blocks under `R23's
  identities`; a mark the record does not have is under `every boundary hash, flag word and
  STATUS is the set's`, by lane; a library built without XRT is `the mark probe could not open
  ...: no such device`.

**Time.** The software backend took 113 s for the six at the stage's arguments on the desktop
(niced, shared with other sessions; 67 s in a quieter hour; MEASURED). On the box: BELIEVED 150 to
300 s, COMPUTED from the desktop's 67 to 113 s scaled by the box's pace against the desktop's (535
s against 375 s for the acceptance stage, docs/VERIFICATION.md), plus the card's opens -
cft-segrun's and the probe's, one each an entry - against 353 s for nine workloads on the quad
(2026-10-12), 39 s an entry, the same host-side work. The card has since run them: 57 s for the six
(MEASURED, the lead's, rev8q, 2026-10-19, with the box's stage runs beside it); a card run of
a segment (256 lanes, ten steps) is BELIEVED well under a second.

**Optional, the same day:**
- `--golden all` on the same command adds the golden audit over every segment of every entry, on
  seq.py, and holds cft-audit's verdict to it line for line. It accepts the marked segment 0
  (MEASURED on the software backend, the desktop niced and shared, in three runs of under ten
  minutes each): the audit over the four segments took 113 s for Lotka-Volterra at fp64 and 47 s at
  fp256, 142 s and 44 s for the diodes, 156 s and 48 s for the culture, 550 s for the six - the same
  host-side work on the box, BELIEVED about as long, and 530 s on the card's run (MEASURED, the lead's,
  rev8q, 2026-10-19: "6 of 6 PASS ... 124 checks ok, 0 failed"). Not in the default run, by seq.py's cost.
- The remade record on the box, a determinism check of the record across platforms (Windows made
  it): `python3 programs/acceptance.py --set rev8 --write --images /data/card-stress-rev8images`
  on the software backend (no `--device`), then `git diff --stat programs/acceptance-rev8.json`
  must print nothing. All sixteen entries; the desktop took 558 s, the box BELIEVED 10 to 15 minutes.
- **Not run, and not runnable:** rev8d (the command above selects no entry there).

## The radian routine entries in the revision-8 set (added 2026-11-04; the card leg ran on rev8q on 2026-11-04)

M2's build, the study's section 10 item 7 (docs/studies/M2-trig.md): STATUS[6] and the lane byte on a
structured argument of sin, cos and tan, and the acceptance set with a radian routine case. Parcel M2A
built the software side (docs/VALIDATION.md, 2026-11-04): `programs/acceptance.py --set rev8` holds
**four routine entries more**, after the six of the section above - the committed pendulum
(`pendulum-rk4-tangent-fp64`, `-fp256`: sin in the step, cos in its tangent, round rne) and attitude
(`attitude-rk4-tangent-fp64`, `-fp256`: sin and cos of phi, tan of theta, round rdn) references of
`programs/systems/compiled-tangent/`. The driver's docstring ("The routine entries") is the definition.
**The card leg has run: on rev8q on amd-arc-box, 2026-11-04** (the lead's, at 23c2805d; docs/VALIDATION.md,
"the lead's: M2's wave 4 card leg on rev8q"). Its three runs printed, MEASURED:
- the set leg: `acceptance rev8: 4 of 4 PASS ... 111 checks ok, 0 failed, 64 s`, with each entry's flags and
  STATUS as below and the probe on the card (`xrt, 4 tiles, 4096 slots a lane`);
- with `--golden all`: `4 of 4 PASS ... 115 checks ok, 0 failed, 468 s`;
- the six again, the regression: `6 of 6 PASS ... 128 checks ok, 0 failed, 54 s`.

The ESTIMATEs below were written before the run, and the card's own figures are given beside them.

What is different from the six's section above:
- **Quad only, again.** The rule puts all four on `u50-rev8-quad` (MEASURED 2026-11-04: `rule_target`
  answered it from each image's own words; 1,849, 1,768, 3,619 and 3,455 instructions, 256 scratch
  slots declared, no R21). `--target u50-rev8-deep` and `--target u50-rev8` select none of them.
- **The structured lanes** are centres of `python/tests/mathlib_trig_family.py`'s TRIG_FAMILY at each
  entry's own attribute, one a tile, marking in segment 0: the attitude at fp64 (rdn) cos at 2^-26 -
  the study's card case's argument, at a directed attribute: no reference is rtz - then 2^-25, 3 2^-26
  and 3 2^-25; the attitude at fp256 (rdn) cos at 2^-70, tan at 3 2^-72, sin at 3 2^-71, tan at 3 2^-73;
  the pendulum at fp256 (rne) sin at 21 2^-116 and 27 2^-116, alternating. **The pendulum at fp64 has
  none, by name**: TRIG_FAMILY has no sin or cos centre at fp64 under rne. Its lanes run, and the probe
  holds that no lane of any segment marks (flags [29, 24, 24, 24], STATUS [0, 0, 0, 0]).
- **The range lane** (Logan's answer 2, docs/ROADMAP.md's M2 block). The recipe's overflow lane, tile 1's
  last (lane 31 at fp256), holds 2^131081, past 2^1024, where mathlib marks a lane whatever its test
  says. At the two fp256 entries it is **declared an expected mark in each segment it marks in**, held
  by name apart from the structured lanes. MEASURED on the software backend: byte 0x90 in segments 0 to
  3 of both, so STATUS is [64, 64, 64, 64] there (the attitude at fp64 is [64, 0, 0, 0], the six's
  shape). Its guess is wrong (the study); the card must reproduce it bit for bit. At fp64 the lane is
  lane 127 at 2^521 and unmarked (TRIG_RANGE is None).
- **The record** gained the keys `no_structured` (the pendulum at fp64's reason) and `range` (the
  declaration); the six's entries are unchanged, byte for byte.

On amd-arc-box, from the root of the branch's checkout (no other card user):

    source /opt/xilinx/xrt/setup.sh
    make -C host XRT=1 XRT_ROOT=/opt/xilinx/xrt cft-segrun cft-audit libcft.so
    ldd host/cft-segrun | grep xrt        # libxrt_coreutil
    ldd host/libcft.so  | grep xrt        # the same; none means an XRT=0 build
    X=$HOME/cardday-rev8q/cft_hw_quad.xclbin
    sha256sum $X                          # 4f9921a25af65444abc5c267fff1117a8e14abbc16a75de643e43c9dbf6ef53b
    FOUR=pendulum-rk4-tangent-fp64,pendulum-rk4-tangent-fp256,attitude-rk4-tangent-fp64,attitude-rk4-tangent-fp256
    python3 programs/acceptance.py --set rev8 --legs set --device $X --target u50-rev8-quad \
        --segrun host/cft-segrun --audit host/cft-audit --lib host/libcft.so \
        --only $FOUR > radian-rev8q.log 2>&1; echo rc=$?
    # then the same with --golden all, to radian-golden-rev8q.log
    # and the six again on the same tree, as the regression:
    python3 programs/acceptance.py --set rev8 --legs set --device $X --target u50-rev8-quad \
        --segrun host/cft-segrun --audit host/cft-audit --lib host/libcft.so \
        --only lotkavolterra-rk4-tangent-fp64,lotkavolterra-rk4-tangent-fp256,diode-rk4-tangent-fp64,diode-rk4-tangent-fp256,culture-rk4-tangent-fp64,culture-rk4-tangent-fp256 \
        > routines-rev8q.log 2>&1; echo rc=$?

**What it must print** (the software backend's run, MEASURED 2026-11-04 on the desktop; the card's
differences are marked):
- exit 0, and last, `acceptance rev8: 4 of 4 PASS on $X as u50-rev8-quad (set); N checks ok, 0 failed, S s`.
  The software backend counts 110 checks for `--legs set` (one run, 64 s); N on a card is BELIEVED 111,
  as the six's was the software count plus one (the probe-on-another-image control, which needs an
  image: COMPUTED from the code, not run on a card). On the card it was 111 (MEASURED, the lead's,
  rev8q, 2026-11-04), and the four PASS lines were the software backend's but for `xrt`.
- four `PASS` lines. The software backend's, which the card's must equal but for `xrt`:
  - `pendulum-rk4-tangent-fp64 ... flags [29, 24, 24, 24], status [0, 0, 0, 0]; every digest the set's,
    cft-audit accepts in full, ... the spot check holds, no lane marks (no structured lane, by name)`
  - `pendulum-rk4-tangent-fp256 ... status [64, 64, 64, 64]; ... 4 structured lanes mark (bit 7,
    STATUS[6]), range lane 31 marks in segments 0, 1, 2, 3`
  - `attitude-rk4-tangent-fp64 ... status [64, 0, 0, 0]; ... 4 structured lanes mark (bit 7, STATUS[6])`
  - `attitude-rk4-tangent-fp256 ... status [64, 64, 64, 64]; ... 4 structured lanes mark (bit 7,
    STATUS[6]), range lane 31 marks in segments 0, 1, 2, 3`
- **each mark named**, in the `the structured lanes mark` line: lanes [3, 67, 131, 195] at fp64 and
  [3, 19, 35, 51] at fp256 carry bit 7 (0x90) in segment 0, and at fp256 `so does the declared range lane
  31 (past 2^1024: 0x90) in segments 0, 1, 2, 3`; and one `the golden mark check` line a segment the
  probe saw a lane mark in (segments 0 to 3 at fp256, segment 0 at the attitude at fp64), then `the golden
  mark check re-ran every segment the probe saw a lane mark in`. The pendulum at fp64 prints `no lane
  marks: its recipe has no structured lane ...`.
- **the probe's backend line** on every entry: `the mark probe opened the certificate's device: xrt, 4
  tiles, 4096 slots a lane, image 4f9921a25af65444`. A library built without XRT is `the mark probe
  could not open ...: no such device`.
- the controls, once: the set's 16 `ok` lines on the first entry (the pendulum at fp64), then the
  marks' controls on the first entry that has a structured lane (the pendulum at fp256: 21), then the
  range lane's (8, on the same entry), and a `note  no mark control was possible on
  pendulum-rk4-tangent-fp64: its recipe has no structured lane`. None `FAIL`.
- the golden spot check of segment 3 prints `STATUS[6] set by the declared range lane` at the two fp256
  entries.
- a failure names its check: a range lane that does not mark is `range lane 31 (tile 1, components [0, 1]
  = 0x..., past 2^1024) has byte 0x10 in segment K, without bit 7`; a mark in a segment not declared is
  `segment K: lanes [31] carry bit 7, and the recipe marks none of them`.

**Time (ESTIMATE).** The software backend took 64 s for the four at `--legs set` (MEASURED, one process,
unniced, the desktop read 4 per cent by Win32_Processor after the next run), against 122 s for the ten
routine entries. On the card the six took 57 s; the four are ESTIMATED at 40 to 70 s (the six's card
time scaled by the software times), so 40 to 90 s with the build's 30 s apart. `--golden all`: the
golden audit over an entry's four segments took 95.3 s (the pendulum at fp64), 26.2 s (fp256), 193.2 s
(the attitude at fp64) and 52.9 s (fp256) on the software backend (MEASURED, runs of one to three entries, the
desktop's load not read); the card's run is ESTIMATED at 400 to 650 s for the four
(the six's 530 s on the card against 550 s of audit on the desktop; the host-side work is the same).
The six again: about 60 s. In all, about 15 to 20 minutes of card time (ESTIMATE). **On the card**
(MEASURED, the lead's, rev8q, 2026-11-04):
- the build took 29 s, with 0 warnings;
- the set leg took 64 s, the golden leg 468 s and the six 54 s;
- the whole run took 10 minutes 19 s, from the guards to the sums.

**What it proves, if it passes:** the device reproduces the software backend's guess, mark and lane byte
for sin, cos and tan, entry by entry, including the wrong guess past 2^1024 and marks in segments 1 to 3,
which the six's leg could not show. It does not run an rtz image (no reference is rtz; the nightly
seq-check's trig part is the fragment-level evidence) and it does not run the attitude's tan at fp64
(TRIG_FAMILY has no tan centre at fp64 under rdn).

## The inverse-trigonometric routine entries in the revision-8 set (added 2026-11-11; the card leg ran on rev8q on 2026-11-19)

M4's build, the study's section 10 item 7 (docs/studies/M4-invtrig.md): STATUS[6] and the lane byte on a
structured argument of atan, asin, acos and atan2, and the acceptance set with an inverse-trigonometric case.
Parcel M4A built the software side (docs/VALIDATION.md, 2026-11-11): `programs/acceptance.py --set rev8` holds
**two routine entries more**, after the ten of the sections above - the committed phase follower
(`phasefollower-rk4-tangent-fp64`, `-fp256`: atan2 of two state components in the step, and atan, asin and acos
each of one in its tangent system, **round rdn**) of `programs/systems/compiled-tangent/`. The driver's
docstring ("The routine entries") is the definition.
**The card leg has run: on rev8q on amd-arc-box, 2026-11-19** (the lead's, at a279ba59; docs/VALIDATION.md,
"the lead's: M4's card leg on rev8q"). Its three runs printed, MEASURED:
- on the two: `acceptance rev8: 2 of 2 PASS` as u50-rev8-quad, 54 checks ok, 0 failed, 65 s; at fp64 lanes 3, 67, 131
  and 195 and at fp256 lanes 3, 19, 35 and 51 mark in segment 0 (bit 7, STATUS[6]), on no other lane or segment;
- with `--golden all`: 2 of 2 PASS, 56 checks ok, 0 failed, 508 s, the golden audit accepting each entry with every
  segment re-run on seq.py (344.6 s at fp64, 105.8 s at fp256);
- the ten of REV8_ROUTINES[:10] again: 10 of 10 PASS, 201 checks ok, 0 failed, 130 s.

What is different from the sections above:
- **Quad only, again, and past the store.** The rule puts both on `u50-rev8-quad` (MEASURED 2026-11-11:
  `rule_target` answered it from each image's own words; 7,997 and 8,605 instructions, 256 scratch slots
  declared, no R21). They are past the 4,096 a tile holds in its store and **stream from the image**, as the
  workloads do - unlike the ten, which fit. `--target u50-rev8-deep` and `--target u50-rev8` select neither.
- **The structured lanes** are centres of `python/tests/mathlib_inv_family.py`'s INV_FAMILY **at rdn**, the
  follower's own attribute (its source says `round rdn`), one a tile, marking in segment 0. The follower's
  state is c, s, phi, q, v and its calls atan2(s, c), asin(q * 0.5), atan(q), acos(v * 0.5). At fp64: atan2 the
  ratio centre (s = 2^-63, c = 1 + 11 ulp), asin 3 2^-25 (q = 3 2^-24), acos and atan the pi/2 windows (the
  atan lane's q is near 2^52, where asin(q * 0.5) is outside its domain in the same lane, so that lane's byte
  is 0x91, the mark and INVALID). At fp256: atan2 3 2^-72 against c = 1, atan 3 2^-72 (asin(3 2^-73) of the
  same lane is a centre too), asin 9 2^-73, acos a window. **atan2's tile sets two components, a pair**: the
  record's descriptor has `components` [1, 0] (y, then x), `centres` and `arguments`.
- **The study's own case is not on this leg.** `atan(3 2^-26)` under rne at fp64 is a centre of INV_FAMILY
  under rne and of no rdn list; the follower is compiled rdn (the M4 contract's decision 5). Reaching it
  needs a second reference compiled under rne, or a hand-run `cft-segrun` of a small image: the lead's
  decision, not part of this leg. A pass here does not show it.
- **No range lane.** The inverse fragments have no range rule; no lane of any segment marks but the four
  structured lanes of segment 0 (MEASURED on the software backend, STATUS [64, 0, 0, 0] at both formats).
- **The record** gained entries only: the other twenty entries' records are unchanged byte for byte (the
  old file up to its last entry's closing brace is a prefix of the new one).

On amd-arc-box, from the root of the branch's checkout (no other card user), the build and the checks are
the radian section's:

    source /opt/xilinx/xrt/setup.sh
    make -C host XRT=1 XRT_ROOT=/opt/xilinx/xrt cft-segrun cft-audit libcft.so
    ldd host/cft-segrun | grep xrt        # libxrt_coreutil
    ldd host/libcft.so  | grep xrt        # the same; none means an XRT=0 build
    X=$HOME/cardday-rev8q/cft_hw_quad.xclbin
    sha256sum $X                          # 4f9921a25af65444abc5c267fff1117a8e14abbc16a75de643e43c9dbf6ef53b
    PF=phasefollower-rk4-tangent-fp64,phasefollower-rk4-tangent-fp256
    python3 programs/acceptance.py --set rev8 --legs set --device $X --target u50-rev8-quad \
        --segrun host/cft-segrun --audit host/cft-audit --lib host/libcft.so \
        --only $PF > invtrig-rev8q.log 2>&1; echo rc=$?
    # then the same with --golden all, to invtrig-golden-rev8q.log
    # and the ten again on the same tree, as the regression (the names of REV8_ROUTINES[:10]):
    python3 programs/acceptance.py --set rev8 --legs set --device $X --target u50-rev8-quad \
        --segrun host/cft-segrun --audit host/cft-audit --lib host/libcft.so \
        --only lotkavolterra-rk4-tangent-fp64,lotkavolterra-rk4-tangent-fp256,diode-rk4-tangent-fp64,diode-rk4-tangent-fp256,culture-rk4-tangent-fp64,culture-rk4-tangent-fp256,pendulum-rk4-tangent-fp64,pendulum-rk4-tangent-fp256,attitude-rk4-tangent-fp64,attitude-rk4-tangent-fp256 \
        > routines-rev8q.log 2>&1; echo rc=$?

**What it must print** (the software backend's run, MEASURED 2026-11-11 on the desktop; the card's
differences are marked):
- exit 0, and last, `acceptance rev8: 2 of 2 PASS on $X as u50-rev8-quad (set); N checks ok, 0 failed, S s`.
  The software backend counts 54 checks for `--legs set,oracle` on the two (one run, 118 s, the desktop at 100 per cent);
  N on a card is BELIEVED one more (the probe-on-another-image control, which needs an image), as at the radian four.
- two `PASS` lines. The software backend's, which the card's must equal but for `xrt`:
  - `phasefollower-rk4-tangent-fp64 ... flags [31, 30, 30, 30], status [64, 0, 0, 0]; every digest the set's,
    cft-audit accepts in full, ... the spot check holds, 4 structured lanes mark (bit 7, STATUS[6])`
  - `phasefollower-rk4-tangent-fp256 ... flags [31, 30, 30, 30], status [64, 0, 0, 0]; ...` the same
- **each mark named**, in the `the structured lanes mark` line: lanes [3, 67, 131, 195] at fp64 (bytes 0x90
  and 0x91) and [3, 19, 35, 51] at fp256 (0x90) carry bit 7 in segment 0, `bit 7 is set on no other lane of any
  segment, STATUS[6] in no other segment`; and one `the golden mark check` line for segment 0, then `the golden
  mark check re-ran every segment the probe saw a lane mark in: [0]`.
- **the probe's backend line** on each entry: `the mark probe opened the certificate's device: xrt, 4 tiles,
  4096 slots a lane, image 4f9921a25af65444`.
- the controls: with these two alone the set's own controls run on the first entry, no marks control runs
  (the first entry with a structured lane of one component is not among them), and the inverse routines'
  off-centre controls run on each (4 `ok` lines an entry: the lane's first component moved off its centre by a
  step and a dense tail no longer marks on seq.py). With the ten, the marks' controls run on Lotka-Volterra at fp64
  as before. None `FAIL`.
- a failure names its check: a structured lane that does not mark is `lane L (tile T, atan2 at components [1,
  0] = centres [...]) has byte 0x10 in segment 0, without bit 7`; an unexpected mark is `segment K: lanes [L]
  carry bit 7, and the recipe marks none of them`.

**Time (ESTIMATE).** The software backend took 56.1 s and 42.5 s for the two (118 s the run) at `--legs set,oracle`
(MEASURED, one process, unniced, the desktop at 100 per cent by `wmic` before the run, other sessions on it),
against 364 s for the twelve routine entries together. `--golden all`: the golden audit took 770.9 s for the fp64 entry (834.4 s the entry, 871 s and 36 checks the run, 14 min 33 s
by `time`, the desktop at 100 per cent by `wmic` with other sessions on it; MEASURED, 2026-11-11, one entry, `--legs set`).
**The fp256 entry's golden audit: the lead's, on amd-arc-box at the wave's gate (not run here).** The card's set leg for the two is ESTIMATED
at 50 to 90 s, and the whole run (the two, `--golden all`, the ten again) at about 15 to 25 minutes of card time,
with the build apart.

**What it proves, if it passes:** the device reproduces the software backend's guess, mark and lane byte for
atan, asin, acos and atan2 at fp64 and fp256 under rdn, entry by entry, including atan2's pair, the windows and
the ratio centre, and the inverse fragments streaming from an image past the store. It does not show the study's
case under rne (above), and nothing about the sweep's range rule for atan2's tiny-quotient band.

## What to record

The manifest format already exists; the run record should match it in
spirit - enough to replay, not enough to be a chore.

- host, OS, XRT version, shell version, card serial
- xclbin sha256 (not its filename). Since 2026-09-28 device-test prints
  it from the library (`image: sha256 ...`, `cft_get_image_id`), and
  `hw/card-identity.sh` holds that to `sha256sum`
- the libcft build device-test prints first (`libcft build ...`)
- the commit, from the manifest
- for each step: the command, the exit status, and the checksum or
  case count it printed
- `xbutil examine` before and after the soak, for thermals

## If it fails

- **Timing-related misbehaviour** looks like intermittent wrong
  results that vary run to run. The single most useful response is to
  rebuild at a lower clock: determinism is clock-independent by
  construction, so a slower image that is right is a complete answer
  to the question the day is asking.
- **All-zero output with clean flags** means a precision the bitstream
  does not carry. Check the format mask `device-test` printed in step
  2 against what is being issued.
- **A program refused with STATUS[3] and no library message** is a
  cap the image did not publish - 64 deposit slots a lane on every
  staged image - so the library could not refuse it first. Size the
  program down (the flags above) rather than suspect the arithmetic.
- **A bus fault** (`CFT_ERR_BUS_FAULT`) means the memory system did not
  vouch for the data - a bad pointer or alignment, not arithmetic.
  `cft_last_error()` carries what XRT said, and STATUS says which of
  the three faults it was: [0] a read response was not OKAY, [1] a
  write response was not OKAY, [2] a read burst delivered the wrong
  number of beats.

  A **wrong beat count** (STATUS bit 2) is worth separating from the
  other two. The other two are the memory refusing an address; this
  one is the memory breaking the AXI protocol, which on a working
  interconnect should not happen at all and points at the shell, the
  pseudo-channel mapping in `link.cfg`, or a pointer that made a burst
  cross a 4KB boundary.
- **A hang should no longer be how a bus fault presents.** It used to
  be: a short read burst starves compute, so the engine latched the
  error and never completed, and the host's timeout was the only
  recourse. Since 2026-08-30 a length error ENDS the run - the engine
  stops issuing new bursts, finishes any write burst it had already
  committed, lets outstanding reads land, and asserts `ap_done` with
  STATUS non-zero. So a length fault now arrives as a prompt
  `CFT_ERR_BUS_FAULT` rather than a twenty-minute wait. That was the
  elementwise engine's; a sequencer run kept the hang until revision 8's
  abort (docs/SEQUENCER.md, "Revision 8 in the tile"), and a tile
  without it - every image built before revision 8 - still hangs on a
  short read burst in a program run.

  A genuine `CFT_ERR_TIMEOUT` therefore means something the engine
  cannot see: a slave that stopped answering entirely, sending neither
  the remaining beats nor `RLAST`. Nothing in the kernel can tell that
  from a slow slave, which is why the timeout still exists. Read the
  STATUS bits the timeout path now reports alongside it - clean STATUS
  with a timeout is a stalled interconnect, not a kernel bug.

## The build trees, and what is kept when they go

A staged pair holds the image, its manifest and `SHA256SUMS`. That is
enough to load an image and prove it is the one the manifest describes. It
is **not** enough to answer a question about the design, and the difference
cost a real answer on 2026-09-12: asked whether revision 4's broadcast mux
had created a new critical path, the only honest reply was that the
read-ahead pair's build tree had already been cleaned, so the comparison
could be made between *margins* and not between *paths*.

A build tree is 1-3 GB, almost all of it the `_x_hw` intermediate. The part
worth keeping is under a megabyte. So `~/cardday-forensics/<build dir>/`
holds, per build:

- the manifest, which carries commit, flags, both WNS figures and the
  image's sha256;
- the routed timing summary, gzipped - the whole report, for when the
  distillation is not enough;
- `*.worst.txt`, the distilled part: the kernel clock's row in the
  intra-clock table and the worst path inside that clock group, with source
  cell, destination cell, requirement, data path delay and logic levels.

13,415 MB of build tree reduced to 9 MB that way.

**The distillation names the KERNEL clock on purpose.** A routed timing
summary prints its clock groups in its own order, and the first `Max Delay
Paths` entry in the file belongs to whichever group came first - on these
U50 images `io_clk_freerun_00`, a shell clock sitting around +7.3 ns. The
design's margin is `clk_out1_ulp_clk_wiz_0`, named by the manifest's
`kernel_clock:` line. A reader who takes the first number in the file gets
a figure that is correct about the wrong clock, which is worse than no
figure; the first attempt at this archive made exactly that mistake and had
to be redone.

What the archive makes possible, as an example - the limiting path of every
single-tile build that closed:

| build | commit | kernel WNS | limiting path |
|---|---|---|---|
| `build-135s` | `39fc2c04` | +0.255 | `u_fifo_a/mem_reg_2` -> `g_lane32[6].u_fma/s0_byp_d_reg[7]` |
| `build-ms-single` | `b1a014cb` | +0.220 | `u_fifo_a/mem_reg_2` -> `g_lane32[5].u_fma/s0_byp_d_reg[14]` |
| `build-rev4-hw` | `f636cf39` | +0.210 | `u_fifo_a/mem_reg_0` -> `g_bank64.g_lane64[1].u_fma/s0_byp_d_reg[26]` |

One structural path - operand FIFO A's block RAM output into an FMA's
stage-0 bypass register, eighteen logic levels, mostly DSP - has limited
this design across three revisions. That is a useful thing to know before
optimising somewhere else, and it is not recoverable from a staged pair.

A failed build is evidence too: `build-seq135s` is preserved at **-0.286**,
limited by `u_seq/prec_q_reg[1]_rep__1_replica` -> `u_seq/wr_addr_reg[56]`,
which is a record of what the sequencer could not do at 135 MHz.

**Extract before reclaiming, as two separate runs.** A script that extracts
and deletes in one pass, and fails in the middle, has deleted something it
did not copy. Reclamation additionally refuses to run while any `v++` or
`vivado` is alive, since a live link owns its build directory, and skips any
build whose forensics are not already on disk.
