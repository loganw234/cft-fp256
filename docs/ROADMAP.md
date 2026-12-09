# Roadmap

Milestones end with something checkable, and no milestone depends on a
later one. The contract (docs/DETERMINISM.md) never changes shape -
later versions only widen what it covers.

## v0 - the spine (this repository, now)

One verified path from Python host intent to verified RTL results, and
the golden model that everything else is scored against.

- [x] Golden model: exact fp32/fp64/fp128/fp256 fma/add/sub/mul with
      flags, proven against native binary64, `math.fma`, mpmath, and
      hand-computed IEEE 754-2019 anchors (16 pytest gates).
- [x] Parameterized behavioural FMA core + fixed-latency pipe.
- [x] v0 engine: 8x fp32 lanes + 1x fp256 unit behind one CSR/AXI
      contract; ap_ctrl_hs; sticky FLAGS CSR.
- [x] cocotb benches: streamed unit vectors (fp32, fp256) and the
      full-kernel AXI end-to-end, all against the golden model.
      First full run 2026-08-28: 4000 + 1300 vectors and 7 kernel runs
      bit-exact, flags included, zero RTL fixes required after the
      compile-clean pass.
- [x] Vitis packaging collateral (kernel.xml, package_xo script, HBM
      link.cfg) and the pyxrt host example.
- [x] Conformance vector emitter (vectors/gen_vectors.py).

### Independent review (2026-08-29)

Two adversarial reviews, one on the numeric datapath and one on the
control/protocol logic, of code that already passed 57,000 vectors and
26 kernel runs. What they found is a useful map of where testbenches
are structurally blind:

- The **datapath was clean** - confirmed by exhaustive transliteration
  (23.6M operand triples x every rounding attribute on structurally
  faithful small formats, plus tree exactness for every P in 2..384).
  What it did surface: two elaboration guards that were
  simulation-only and so guarded nothing in synthesis, three
  load-bearing comments whose stated *reasons* were false, and a
  period-5 blind spot in the bench's rounding-attribute ordering
  against a 15-stage pipe.
- The **control logic held one real bug**: the CSR sampled the AXI
  write data one cycle after the handshake. Invisible to any master
  that waits for the write response before moving on, which is both
  of ours.

The lesson worth keeping: a cooperative testbench and a cooperative
memory model cannot find bugs in *when* a slave samples, in what a
design does with an error response, or in a parameter combination
nobody instantiates. Those need either a hostile driver or a reader.

## v0.x - hardware bring-up (done 2026-09-08: the card reproduces the vectors)

**Done, 2026-09-08.** Both card-day images reproduced `vectors/out`
exactly on the U50 - 1,071,635 cases through one tile and through
four - with the run recorded (platform, XRT, shell, xclbin hashes, the
commit) in docs/VALIDATION.md and docs/CARDDAY.md; throughput is
measured in docs/BENCHMARKS.md. The gates below are kept as the record
of how it was reached.

Gates in docs/BRINGUP.md, in order: package_xo validates; hw_emu run
of the kernel test pattern; timing closure at a reduced clock; first
on-card `vector_fma.py` run bit-exact against the golden model; then
the same at every N and both precisions, plus flags.

**Done when:** the card reproduces `vectors/out/*.jsonl` exactly, and
the run is recorded (platform, XRT, tool versions, xclbin hash) the
way atlas-darkroom records a census - the census lives in
docs/VALIDATION.md.

## v1 - the fractured array and a real engine

- [x] **The pipelined core (2026-08-29):** 15-stage cft_fpfma_pipe
      with a structurally staged multiplier (24-bit chunk columns +
      four registered tree levels). Measured OOC on xcu50:
      fp32 ~232 MHz (3.6x v0), fp256 ~148 MHz (10.5x v0), DSPs down
      196->140, full suite bit-exact, Yosys-clean. Card-day kernel
      clock rises 10 -> ~100 MHz. Remaining nanoseconds live in the
      DSP column cascades (split columns, +1 stage) and the round
      stage - chase when a platform clock demands it.
- [x] **fp64 and fp128 rungs (2026-08-29):** wired through
      the MODE precision field = 1, 2 as 4x/2x lane banks of the same
      pipe (the golden model and vector sets already covered them -
      hardware caught up to the contract, with zero core-RTL fixes:
      the chunked multiplier degenerates to 3/5 columns). Kernel
      VERSION 0x200 adds the CAPS CSR (0x4C, precision bitmask) and
      cft_krnl EN_FP64/EN_FP128/EN_FP256 trim parameters for
      constrained open-core targets. Suite grew to 4000+4000+2100+
      1300 unit vectors + 12 kernel AXI runs, all bit-exact. Measured
      OOC ladder on xcu50-2 (per lane): fp32 ~232 MHz 2.5k LUT
      2 DSP, fp64 ~201 MHz 4.7k LUT 9 DSP, fp128 ~188 MHz 11.5k LUT
      35 DSP, fp256 ~148 MHz 31k LUT 140 DSP. The whole kernel
      synthesized out of context (hw/synth_krnl_ooc.tcl) closes
      **WNS +3.62 ns at 100 MHz** at 95,537 LUT / 46,617 FF / 262
      DSP - ~11% and 4.4% of the VU35P, and confirmation that the
      engine, CSR and bank muxes add no critical path the per-core
      probe would have missed.
- The fused significand array: one physical multiplier serving 1x fp256
  / 2x fp128 / 4x fp64 / 8x fp32 per beat with mode-gated partial
  products (the granule tiling docs/ARCHITECTURE.md once sketched),
  pipelined to platform clock - the chunked column decomposition above
  is exactly the granule structure the fracture needs, so this work is
  its foundation, and the four-bank version just landed is its
  behavioural spec: the array replaces the banks only when it produces
  identical bits. *Built 2026-08-30 as `cft_mulfrac` behind `FUSE_MUL`:
  bit-identical, measured not to pay, and it ships off. It shares the
  number of partial products, not their width; the granule grid that
  would cut the width remains unbuilt - see "What can be shared" below.*

  **Why this and not trimmed tiles (decided 2026-08-30).** Area
  measurement put three options on the table, and heterogeneous tiles
  looked cheapest: `EN_FP64`/`EN_FP128`/`EN_FP256` already exist, an
  fp32+fp64 tile is 45% smaller, and nine of them fit where four full
  tiles do. It is still the wrong trade for this product.

  **Every tile stays fp256-capable, and precision stays a runtime
  choice.** Scaling has to work on the largest supported rung, not on
  which bitstream happens to be loaded. A device whose CUs disagree
  about what they implement turns precision into a deployment
  question - the host must know which tiles can take an fp256 slice,
  the conformance argument has to cover a mixed device, and choosing
  fp256 becomes "reload the card" rather than "set MODE". One
  bitstream, identical tiles, `MODE[11:8]` selects the rung: that is
  what makes the software tier and the hardware tier the same
  contract rather than two.

  The fused array is the only option that buys area without buying
  that problem: measured 119.5k LUT/tile today, an estimated 91.7k
  fused, which is the difference between four tiles and six under the
  85% routing limit - with every tile still doing every format.

  Note DSPs are NOT the constraint on this part and will not become
  one: the quad sits at 17.7% of them against 69.2% of LUTs. Judge
  area work on LUTs. The fused array's 47% DSP saving is a bonus that
  buys nothing here, though it is decisive on the open-toolchain
  targets where an Artix-7 has 240 DSPs against this part's 5,952.

- **Dedicated-rung builds, as a performance option rather than an area
  one (noted 2026-08-30).** The decision above rejects heterogeneous
  tiles as the way to fit more compute. It does not reject a
  single-rung build as a way to go *faster* at one precision.

  A tile that implements only fp32 spends none of its silicon on the
  wide rungs, so the same die holds far more of them - and every lane
  is fp32, so peak fp32 throughput is several times a mixed device's.
  The same argument runs for a fp256-only tile, where the narrow banks
  are the dead weight. That is a genuinely different product from the
  general-purpose card: an image whose whole area is committed to one
  precision, for a workload known in advance to want exactly that.

  The parameters to build it already exist and are proven by the
  quarter-tile bench. What is missing is the host story - capability-
  aware partitioning, and a conformance argument for a device that
  answers CAPS with less than 0xF. Worth building once the general
  image is done and there is a workload measured well enough to say
  which rung to commit to.
- [x] **Streaming engine (2026-08-29):** cft_engine_stream - burst
      reads (16-beat, 4KB-safe) into per-stream FIFOs, one beat
      issued per cycle, index-order burst writes, read/compute/write
      overlapped. Measured in the kernel bench: ~4.4 cycles/beat net
      of CSR overhead - the shared-port bound (4 transfers/beat) -
      vs ~40 for the naive engine, which stays in rtl/ as the
      readable reference. Order of issue and writeback remains
      total, so the determinism argument is unchanged. Validated
      against the vendor's own interconnect models, not just our
      testbench: fp32 n=296 (37 beats = two full bursts + a ragged
      tail) is bit-exact through hw_emu.
- [x] **The host library, and multi-tile (2026-08-29):** libcft, about
      1,700 lines of C99 with no dependencies, plus an XRT backend that
      is the only C++ in the tree. The software backend replays 228,000
      conformance cases and agrees with the golden model on 213,000
      differential cases including the ones built to straddle its one
      structural difference, bounded operand alignment. GCC 13.3 on
      Ubuntu against glibc and GCC 16.1 on Windows against msvcrt print
      the same four checksums character for character, which is the
      product claim demonstrated on the cheapest hardware in the
      building.

      Multi-tile lives in the library because a four-CU bitstream is
      not four times one CU from the host's side: each CU's master is
      wired to its own HBM group, so there is no shared input array.
      The library gives each tile its own buffers and its own slice,
      ORs four sets of sticky registers into one answer, and callers
      never learn tiles exist.

      Tested with **no card present**, against a quad hw_emu image:
      `host/tests/device_test.c` runs the device and software backends
      side by side and compares bits and flags, then checks partition
      invariance - one call over n against a sequence of calls over
      slices of it - at sizes chosen to straddle beat and tile
      boundaries. The same binary is what runs on the card.

      A review pass over the untested backend found four
      silent-wrong-answer paths, all closed: a failed run left compute
      units active and the RTL silently drops a start issued to a busy
      CU, so a retry would have returned the previous run's output; the
      bus-fault register went unread when the flags were unreadable;
      flags_out was written as a clean zero for a word never read; and
      unreadable CAPS were replaced with a guess of maximum capability,
      which on a trimmed bitstream returns a buffer of zeros with clean
      flags. The last three shared a root - carrying on without the
      status registers - and the backend now refuses to open at all in
      that state.

      The same review found that `cft_conformance`, the published
      acceptance test for a new backend, replayed every case at n=1 and
      was therefore structurally incapable of failing on a partitioning
      bug. Each set is now replayed twice, and the array pass was
      verified by injecting a slice off-by-one.
- [x] Engine knobs, both since built ("One AXI master per stream"
  below): multiple outstanding ARs, per-CU HBM pseudo-channel groups.
- [x] **Directed rounding attributes (2026-08-29):** all five of
      754-2019's attributes in the MODE rounding field (RISC-V frm),
      carried with each operation down the pipeline rather than
      latched per run - so one pass can produce both interval bounds.
      The mode-dependent rules came with it: the 7.4 overflow table
      (rtz never yields an infinity; the directed attributes only on
      their own side) and the 6.3 signed zero of an exact
      cancellation. Verified against the *definition*, not another
      implementation: test_rounding.py decodes each result to an
      exact rational and re-derives 754's requirement by rational
      floor division, then RTL matches the model across every
      attribute in the unit benches and end to end through the CSR -
      and through the real XRT stack in hw_emu, all five attributes
      bit-exact.
- [x] **In-shell frequency ceiling, and a negative result
      (2026-08-29):** four full platform links on the U50 shell, same
      RTL, same link config, only `--clock.freqHz` changed. 115 and
      145 MHz close (145 at WNS +0.055 ns); 175 fails at -0.562 ns
      with 2,753 failing endpoints. Read the **path delay, not the
      slack**: Vivado optimises until the asked clock is met and then
      stops, so the 145 MHz run reports 6.842 ns while the 175 MHz
      run - where the tool tried its hardest - reports 6.276 ns. The
      ceiling is that second number, **~159 MHz** - or, after
      docs/studies/OPT-C-timing.md refit the same runs against their
      asks on 2026-09-07 (each 1 ns off the ask bought ~0.4 ns of
      path), **147-157 MHz** with 159 as the upper end.

      The S11 split (commit 7753428) was then tested at 175 MHz and
      **made it worse: -0.673 ns, a ~157 MHz ceiling.** It has been
      reverted.

      The interesting part is why, because it did what it claimed. S11
      is no longer the critical path, and failing endpoints nearly
      halved (2,753 -> 1,484) - the fan-in/fan-out seam was real and
      splitting it fixed a broad shallow class of paths. What surfaced
      underneath is narrower and deeper: **S12 -> S13**, the
      exponent-normalise register into the rounded significand, 34
      logic levels of which 20 are CARRY8 (the 237-bit round
      increment, carried as a ripple), and still 68% routing. The
      split's 653 extra registers cost enough placement pressure to
      push that path past where S11 had been.

      Two things to carry forward. **The out-of-context core
      measurement is not a valid predictor for this design** - it said
      5.871 -> 5.746 ns, a 2% improvement, and the in-shell answer was
      a regression. It did not merely understate the gain; it pointed
      the wrong way, because a core placed alone in a small region
      never sees the congestion that decides a shell build. Trust the
      in-shell number or do not run the experiment. And **the next
      nanoseconds are in the round stage, not the normalizer.**
- [x] **The round stage was the ceiling, and the fix worked
  (2026-08-30).** Two
  independent measurements now agree that the critical path is S12
  into S13 - the exponent register through the round window into the
  rounded significand - at 39 logic levels, 21 of them CARRY8, and
  about 61% routing. Reading `stage13` shows why: it does a variable
  right shift of the 717-bit normalised significand AND a 238-bit
  increment **in series in one cycle**, because `up` depends on the
  guard and sticky bits the shift produces, and `kept + up` then waits
  for `up`.

  The increment does not have to be on that path. `kept` and
  `kept + 1` both depend only on the shift, so both can be computed
  while the guard/sticky reduction and `round_up` are still resolving,
  and `up` then selects between them. A 238-bit ripple carry becomes a
  238-bit multiplexer, the adder hides behind the sticky OR-reduction,
  and nothing about the latency, the stage count or the arithmetic
  changes - which matters, because this is the most safety-critical
  logic in the design and the 441,000-case suite is what would have to
  agree afterwards.

  **Done, and measured in shell rather than out of context.** The
  round stage now computes `kept` and `kept + 1` in parallel with the
  guard/sticky reduction and selects between them, so the 238-bit
  ripple carry hides behind the OR-reduction instead of queueing after
  it. Latency, stage count and arithmetic are unchanged, and the full
  suite agrees afterwards.

  In-shell result, single tile on the U50 platform: **145 MHz closes
  at kernel WNS +0.116 ns**, where the same design at 130 MHz reports
  +0.137. The whole 0.22 ns the sweep said was missing came back.

  Two cautions attached to those numbers. They are the KERNEL clock's
  slack (`clk_out1_ulp_clk_wiz_0`), not the global WNS the manifest
  used to record - the global figure is a shell transceiver path,
  identical in every build on this platform, and quoting it as this
  design's headroom is what happened here first. And a passing run
  never reveals a ceiling: Vivado stops optimising once the asked
  clock is met, so +0.116 at 145 MHz is a floor on the margin, not a
  measure of how much further the design could go.

  The quad tells the other half of the story. Four tiles at 130 MHz
  close at only **+0.022 ns**, with the critical path still landing in
  `g_bank256.u_wfma` S12 -> S13 (38 levels, 21 CARRY8) - which both
  confirms the diagnosis and shows that congestion, not logic depth,
  is what four tiles add: the same design pays ~0.115 ns more per path
  at four instances than at one.

  7753428 (the reverted S11 split) is still worth cherry-picking back
  and retesting as a pair, since S11 was only ever second-worst.
- [x] **One AXI master per stream (2026-08-30):** the engine used to
  share one 256-bit port between three operand reads and one result
  write. Steady state costs 4 transfers per beat and a port retires
  one per cycle, so it was pinned at ~4.4 cycles/beat no matter how
  fast the arithmetic ran - the pipe accepts a beat every cycle.
  Four masters, `AR_DEPTH=4` bursts in flight per stream, and each
  master its own HBM pseudo-channel group: **1.25 cycles/beat, a
  3.5x.**

  A dedicated port alone would not have done it. With a single
  outstanding AR the reader waits out the full memory latency after
  every RLAST, and a 16-beat burst followed by a ~60-cycle bubble is
  ~4.8 cycles/beat - back where it started. Pipelining the address
  phases is what converts four ports into four times the throughput.

  Two bugs found in the building of it, both of the kind a cooperative
  testbench does not catch. `ARADDR`/`ARLEN` were combinational on a
  FIFO count while `ARVALID` was asserted, which violates AXI4 A3.2.1
  - payload must be stable until handshake - and is invisible to a
  memory model that samples once. And `len[FIFO_LOG2+1:0]` selected
  bit 8 of an 8-bit signal, a width trap that reads as correct.
  FIFO space is now reserved at AR issue rather than at R arrival,
  because two bursts in flight can together exceed the space each
  looked at separately, and that overflow would corrupt operands
  rather than stall.

  **The 1.25 is a simulation number and is labelled as one.**
  cocotbext-axi's memory model is cooperative in exactly the way an
  HBM controller is not obliged to be. What it settles is that the
  port was the bottleneck and that splitting it removed that
  bottleneck; where the number lands on silicon is CARDDAY step 6.

  What is NOT yet known is the area *(since measured the same day:
  138,083 LUT for one tile in shell with four masters and the
  reductions - "What a tile actually costs" below - and every quad since
  has routed its sixteen masters)*. Per-CU AXI plumbing was already 24k
  LUT - 20% of a tile, as large as the whole fp128 bank - and this is
  four masters per tile against one, on a quad that already sits at 69%
  of the device. A single-tile measurement against the known 243,440-LUT
  baseline is the outstanding number, and if sixteen masters do not
  route on a quad then the honest summary is "3.5x per tile, at the cost
  of tile count", which is a decision rather than a detail.
- [x] **Reduction ops (2026-08-30):** `CFT_SUM` (24) and `CFT_DOT` (25),
  with the index-fixed tree the contract had already promised. Golden
  model, libcft, RTL and the device path, plus the multi-tile
  partitioning that a reduction needs and an elementwise op does not.

  **The tree changed once, deliberately, before any hardware existed.**
  The first version split at the midpoint - the tidier balanced tree.
  It is index-fixed and satisfies the contract, and it is not
  streamable. The natural hardware is a binary-counter accumulator
  (one add per element, ceil(log2 n) levels, carry when a level is
  occupied), and that machine produces the LARGEST-POWER-OF-TWO split,
  agreeing with the midpoint only when n is a power of two. Rather than
  build a walker for a shape nothing wanted, the model moved. Depth is
  ceil(log2 n) either way, so the accuracy argument - textbook pairwise
  summation - is unchanged. `stream_reduce()` is that machine written
  in Python and is the RTL's specification.

  **Carries are deferred, and that is measured.** The adder is 15
  stages and a carry at level j+1 needs level j's result, so resolving
  eagerly costs ADD_LATENCY per LEVEL: ~15.5 cycles per input against
  ~1.0 when the levels are allowed to be in flight together. Total adds
  is n-1 either way.

  **CFT_DOT is advertised but is not separate hardware.** The contract
  makes `dot(a,b) == sum(mul(a,b))` exact, flags included, so the host
  issues an elementwise MUL and then a SUM. The alternative was a
  multiply pass sharing the accumulator's pipe with tagged results and
  arbitration between muls and adds - the most schedule-sensitive logic
  in the engine, for one saved round trip. The composition property
  went into the contract partly so this choice would exist.

  It also surfaced a pre-existing engine bug that had been invisible:
  the beat count is a truncating shift, which is correct for
  elementwise (N is a whole number of beats and the host pads) and
  silently drops the tail for a reduction, which must be given the true
  element count. n=1 fp32 computed zero beats and finished having
  summed nothing.

  VERSION 0x410 -> 0x500, and VERSION's meaning is now written down: it
  guards the REGISTER MAP, not the feature set, so the host accepts a
  SET of versions and lets CAPS decide features. One value would have
  orphaned the card-day images over a feature they were not going to
  use.

### Second independent review, and the hostile driver it argued for (2026-08-30)

Two more adversarial reviews, on the same split as the first: one on
the numeric datapath and contract, one on control, protocol and
integration. Four real bugs, one of which was a wrong answer rather
than a wrong margin.

- **`cftx_reduce` computed the wrong sum on any quad image.** Staging
  wrote every range into `D.tiles[k % ntiles]` up front and the launch
  loop then reused tiles in waves, so with more ranges than tiles -
  which is routine, since the canonical cut needs an extra range at
  n = 5, 9, 17, 33, 65 - range 4 overwrote range 0's operands before
  range 0 had run. Clean STATUS, plausible flags, wrong answer: fp32
  over four CUs at n=9 gave 51.0 instead of 45.0.
- **CAPS dropped the integer opcode group** while gaining reduction,
  making eight implemented opcodes unreachable. Both benches had been
  updated to assert the wrong literal, and `device-test` skipped the
  opcodes silently, because a skip is not a failure.
- **Two latent quarter-tile faults**, invisible at 256-bit beats: a
  hardcoded shift in the write path's 4KB term that reaches zero near
  a page end and hangs, and a hardcoded elements-per-beat in the
  reduction serializer.
- **The manifest could call a build reproducible when it was not**,
  because `git diff` does not see untracked files and the packaging
  tcl globs `rtl/*.sv`.

The first review's closing line was that the bugs it found "need
either a hostile driver or a reader". The reader has now run twice, so
this round built the driver.

- [x] **A hostile bus (2026-08-30):** `tb/busfx.py`. Backpressure on
  every channel of every master, seeded per channel; error responses
  (SLVERR/DECERR) on any master; and burst-length violations in both
  directions. Eleven bench targets, 27 tests.

  For this design backpressure asks a sharper question than "does it
  still work". Results are scored against a golden model that has no
  notion of a cycle, so a run that survives a hostile schedule AND
  matches is a statement that the SCHEDULE DID NOT REACH THE ANSWER -
  which is the product claim, tested against the most plausible thing
  that could quietly break it.

  It also closed the 4KB-boundary gap. No bench had ever reached a
  page boundary at any geometry: every base is page-aligned and the
  largest run was 48 elements, 192 bytes into a 4096-byte page. Both
  tiles now cross one, and the shortening is visible rather than
  assumed - bursts landing at `0xfe0 len=1`, `0x41fc0 len=2`,
  `0x82fa0 len=3`, each ending exactly on a boundary.

- [x] **A bus fault ends the run (2026-08-30):** the three `err_acc`
  bits were never equivalent. A bad RESPONSE still carries its beat,
  so the run completes and STATUS is read after. A bad LENGTH withholds
  beats that were promised, so compute starves, `ap_done` never
  asserts, and the fault sits in a register nobody can read - because
  nothing can be read until a run that will not end, ends. The host's
  twenty-minute timeout was the only recourse.

  AXI4 requires exactly AxLEN+1 transfers (A3.4.1) and says nothing
  about master recovery, so the behaviour was taken from the
  neighbouring conventions, which agree: PCIe logs and completes, an
  AXI interconnect answers SLVERR rather than stalling the fabric, and
  ap_ctrl_hs cannot express a run that never finishes. A hang costs a
  card reset; a clean `CFT_ERR_BUS_FAULT` costs a retry.

  Abandoning is not stopping. No new AR or AW; any burst already
  committed finishes, holding WVALID with stale data if the FIFO ran
  dry, because there is no way to withdraw a committed burst and the
  run is being reported failed anyway; outstanding reads land before
  done, so their beats cannot arrive during the next run.

  Not covered, deliberately: a slave that stops answering entirely.
  Nothing in the kernel can tell that from a slow slave, so it stays
  with the host timeout.

## v2 - the coordinated part

- [x] **Orbit sequencer: design, model and software backend
      (2026-08-29):** docs/SEQUENCER.md is the ISA and the argument;
      python/cft_golden/seq.py is the definition of correct;
      host/src/program.c is libcft's executor, and the two agree over a
      shared fuzz corpus on deposits, deposit counts, exception flags,
      status, and which programs to refuse. A program can be written
      and run today, on any machine, with no card - what the hardware
      adds is the on-chip iteration that makes it worth building.

      Three determinism properties, each a test rather than a claim:
      the ALU is the existing verified pipeline; deposits are addressed
      by element index so splitting lanes across tiles cannot change
      the answer; and the all-lanes-done early exit changes the
      instruction count and nothing else.

      A review found the third one false. HALT is the only instruction
      whose effect is not per-lane, so the active mask cannot gate it:
      with every lane inactive, skipping a loop containing one
      continues the program while entering it stops the program - and
      it drags the deposit-addressing property down with it, because
      lane i's deposit count then depends on whether some other lane
      was still active. Four partitionings of one program gave four
      different answers. It is refused inside a loop now, and a fuzz
      with the rule removed confirms the rule is what holds the
      property up.

      The same review found the ISA had been specified as though
      execution were single-cycle, against a 15-stage pipeline with no
      stall path. The answer is that lanes are independent, so a block
      of at least LATENCY lanes fills the pipe on its own - which makes
      the lane block the design's central sizing constraint and puts
      the register file at L*16*element_bytes beside the deposit
      buffer.

- [x] **Orbit sequencer: the RTL, benched (2026-09-01).** Pulled
      forward from this section's own schedule on the open-core
      argument - a DDR- or PCIe-fed tile cannot afford a memory pass
      per step, so the sequencer is the architecture there, not a
      refinement. rtl/cft_seq.sv behind MODE[15], driving the kernel's
      one cft_lanes array (shared with the engine since 2026-09-01)
      (VERSION 0x600, CAPS bit 15, PROG/CNT pointers at 0x54/0x5C),
      sharing the A and D masters under a select registered at start.
      Held bit-exact to seq.py by tb/test_seq_core.py (9/9 suites:
      all four formats, loops, convergence, deposition, ragged
      blocks, 62 fuzz programs, the refusal matrix with zero write
      traffic) and tb/test_krnl_seq.py through the CSR as XRT drives
      it. The bench-first build paid for itself the same day: it
      forced out an Icarus function-sensitivity livelock and its
      stale-data twin, a parser that dropped accepted beats, a
      one-cycle read-latency skew on every banked memory, a 6-bit
      shift wrap that made SETACT judge the wrong lane, and a block
      capacity clamped at fp32's geometry that overran the register
      file at every wider format. Still ahead, in order: hw_emu
      through the real XRT stack, a bitstream, first light.

      **All three since happened**, which is what closes the bullet
      below as well: fp32 through real XRT on 2026-09-02, every format
      on a four-tile hw_emu image on 2026-09-08, then bitstreams and
      first light on 2026-09-08 with three more pairs after it
      (revisions 2 and 3 and the read-ahead). VERSION is 0x800 now, not
      the 0x600 this entry was written against.
- [x] **Orbit/walk engine** (the RTL) - the same item as the two above,
  and kept because it is how this section named it before the design
  had one: a micro-sequencer running iterated maps
  on-chip (the atlas positive's inner loop: fma chains, exact
  selections, integer/bit ops, the hash), with point deposition into
  HBM and deterministic-by-index accumulation. This is where the
  "coordinated" in CFT earns its name: deposition order is a hardware
  guarantee, the thing no GPU warp scheduler can promise.
- **Atlas parity column**: a detbits.py-style harness replaying the
  det library's primitive sequences per-op on the tile, hashed against
  the GPU columns - the FPGA as the next column in atlas-engine's
  one-hash matrix, and the first external consumer of vectors/.
- **High-precision oracle**: fp64/fp128/fp256 shadow evaluation of the
  same programs, replacing the float64 accuracy-reference role that
  `measure.mjs` plays today (atlas-engine docs/DETERMINISM.md, Phase
  1) with a reference whose own arithmetic is contract-bound.

## Memory strategy and the family ladder (analysis, 2026-08-29)

**DDR4 costs this workload far less than HBM branding implies.** From
the tile's own numbers: elementwise streaming is 0.125 flops/byte, so
one tile at the v1 target (300 MHz) saturates ~38 GB/s - two DDR4
channels. HBM's 316 GB/s only pays when many tiles stream at once.
The workloads this project exists for (iterated orbits, oracles) are
compute-dense and barely touch memory. The one HBM-native pattern -
scattered deposition - gets architected away on ANY memory by binning
deposits into on-chip URAM tiles (27 MB on VU35P; a 2048-square count
tile is 16 MB) and committing them as fixed-order linear bursts,
which determinism wants regardless. Verdict: a custom carrier or a
current-line part with hardened DDR4/LPDDR4 loses multi-tile
streaming headroom and nothing else.

**Family ladder:**

- **Alveo U55C** - the scale-up sibling: same 2022-era flow, VU47P
  (1.3M LUTs), 16 GB HBM2 @ 460 GB/s, same
  discontinued-hardware-gets-cheap dynamics as the U50C.
- **Versal Prime + DDR4** - the custom-carrier line: hardened memory
  controllers, current tools, covered by the analysis above.
- **Open-toolchain targets** - see below.

## What can be shared, and what only looks like it can (analysis, 2026-08-30)

Two axes get proposed whenever area is short, and they are worth very
different amounts.

**Across the four tiles: nothing, and that is structural rather than an
oversight.** The tiles exist to run in parallel; anything shared
between them becomes a single issue point that all four queue behind,
which needs buffering and sequencing to hide and gives back more than
it saves. The only block genuinely duplicated without being a datapath
is `cft_csr` at 624 LUT, and it cannot be shared anyway: the Vitis CU
model gives every compute unit its own AXI4-Lite control interface, and
4 x 624 is 0.5% of a quad - not a reason to leave the standard flow.
Anything else that is four-of-a-kind is four-of-a-kind *because* it is
computing four things at once.

**Amended 2026-09-01: one narrow cross-tile share survives that
argument, and only in one regime - a low-duty serial divide/sqrt unit
for the sequencer's dependent chains.** The objection above prices
sharing by demand rate, so it has to be answered by regime, and the
two regimes come out opposite:

*Streamed arrays: the composed route already won, and a dedicated
divider cannot beat it.* Division by Newton/Goldschmidt on the tile's
own 237-bit multiplier costs ~25-30 FMA-class passes per element
(host/include/cft.h documents the shape), which at one beat per cycle
prices fp256 divide near `f/28` per tile - ~4.8 M/s at 135 MHz, zero
new area. A compact radix-4 SRT unit (2 quotient bits per cycle,
LUT-only, no DSP, roughly 5-8k LUT for the 237-bit recurrence with
sqrt sharing the same datapath) delivers ~125 cycles per result: ~1.1
M/s. The big multiplier out-throughputs the small recurrence more than
fourfold *before* sharing divides it further. For elementwise arrays
the FMA array is the best divider per unit area this design owns, and
the standing verdict holds.

*Serial dependent chains - the sequencer's home regime - invert it.*
In an orbit program each step waits for the last, so latency IS
throughput. The composed sequence is ~28 *dependent* register-file
passes at pipeline latency each: ~480 cycles per divide. The SRT unit
answers in ~125, a ~3.8x speedup per divide in a chain, and it runs
BESIDE the lane array, so the program's fused work overlaps the
recurrence instead of queueing behind it. And because a real orbit
program issues a divide once per many instructions, per-tile duty is
low - which is exactly the condition under which the
one-issue-point objection stops binding: two to four sequencer tiles
can share one unit behind the same round-robin the deposit banks
already use, at ~1.3-2% of a quad's LUT, while a single-tile build
instantiates it privately.

Neither half is a work order yet. It gates on two measurements: hw_emu
cycle counts pricing the composed route exactly (the wrapper's RUN_BIN
hook exists for this), and evidence from real sequencer workloads that
divides actually appear inside dependent chains (deep-zoom orbit maps
mostly do not divide; Newton and rational maps do). If both land, the
shape is a `DIVSQRT_UNIT` parameter in the FUSE_* mold - private in a
single-tile build, arbitrated behind 2-4 tiles in a quad - and the
754-2019 answer for correctness stays what it is today: the unit would
be verified against the same golden model bit-for-bit, or it does not
ship. The free win landed the same day it was named: the composed
sequence now ships as a sequencer program (cft_golden/seqprogs.py is
the specification, divsqrt.c's program route the port, and
`cft_div`/`cft_sqrt` take it by default on program-capable devices) -
same pass count, one round trip, no 28x HBM traffic. The restore
loop's per-lane conditionals became branchless CMPLT/SELECT with
IADD/ISUB ulp steps, which is precisely the code shape those opcodes
were put in the ISA for; the model's early break needed no bookkeeping
at all, because a settled lane re-evaluates to zero steps.

**Inside one tile, across the precision banks: this is the real axis,
and it is free of the sequencing problem.** `prec_r` is snapshot at
start and cannot move while anything is in flight, so exactly one bank
is live for the duration of a run. The fp256 bank is idle for every
fp32 job and vice versa. Sharing between them needs no arbitration, no
buffering and no schedule - only a mode input.

**The rule, and it has been measured in both directions: share what is
LINEAR in the format width, not what is QUADRATIC.** NOVEL.md entry 6
states the FPGA half of this ("fracture what the fabric implements in
LUTs, not what it implements in hard blocks"); the sizing argument is
what makes it predictive rather than a rule of thumb.

Every bank consumes exactly one 256-bit beat - eight fp32, four fp64,
two fp128, one fp256 - so **aggregate operand width is identical across
the ladder.** For a structure whose width is linear in the format
width, the shared version is therefore exactly as wide as the widest
bank, and the narrow modes waste nothing. For a quadratic structure the
widest bank alone is most of the total, so the same collapse buys far
less:

| structure | scaling | aggregate across banks | shared | collapse |
|---|---|---|---|---|
| aligner / normaliser | linear, `3P + 7` | 2,706 bits | 718 | **3.77x** |
| significand multiplier | quadratic, `P x P` | 97,551 bit-products | 63,990 | **1.52x** |

**Corrected 2026-08-30 (evening): an earlier version of this table put
the fp256 bank in the multiplier's aggregate column instead of the sum
over banks, and reported 1.0x - "no collapse at all". That was an
inconsistency with the aligner row, not a result.** The multiplier does
collapse; it collapses about half as well.

**And that is not why `cft_mulfrac` lost, which is the more important
correction.** The measured numbers are `262 -> 259 DSP` and `+693 LUT`:

| | LUT | DSP | WNS |
|---|---|---|---|
| private multipliers | 124,589 | 262 | +0.959 ns |
| fractured array | 125,282 | 259 | -0.181 ns |

Ten live slots of 237x27 cost essentially what four banks of
right-sized multipliers cost, because **a wide cascaded multiplier is
less DSP-efficient per bit-product than a narrow one** - roughly 246
bit-products per DSP against 372 - and the cascade overhead eats the
1.52x before it reaches the resource count. What the array added
instead was operand packing and product distribution, which are LUTs.
It spent the scarce resource to save none of the abundant one; DSP sits
at 4.4% and is not the constraint. That is NOVEL.md entry 6's original
finding, and the scaling argument above is a refinement of it, not a
replacement.

**A second axis, and the one `cft_mulfrac` got wrong.** The array does
gang the lanes exactly as intended - mode 0 is eight independent 24x24
products in one beat, mode 3 is one 237x237, and `tb_mulshare` proves
bit-identity. But it shares the *number* of partial products, not their
*width*: `prod = aop * bch` is `[PMAX-1:0] x [MCH-1:0]`, a 237x27
multiplier, in every mode. At fp32 that is a 24x24 job in hardware
built for 237x27 - **9% of the silicon it occupies.** Every lane is
utilized and almost none of the hardware is. Cutting the width instead
- the granule grid `docs/ARCHITECTURE.md` sketched, tiling 237x237 into
24x24 granules with gated cross-terms so fp32 lights eight small
granules - is the version that would pay, and remains unbuilt. **Measured from
the other side on 2026-09-06**: `MUL_PASSES` iterates the columns
instead of cutting their width, and takes the tile from 262 DSPs to 56
while moving its LUTs by 6.4%. That is this paragraph's point arriving
as a number - the multiplier is DSPs - and it means the granule grid's
remaining prize is throughput per DSP at the narrow rungs, not tile
area.

This cuts in favour of the aligner work rather than against it: the
aligner is LUTs, which are the constraint, so its 3.77x lands where the
multiplier's 1.52x could not.

What that predicts, for the parts of the FMA pipe that are linear.
`AW = 3P + 7`, so the aligner is 79 / 166 / 346 / 718 bits per lane:

| bank | lanes | AW/lane | aggregate |
|---|---|---|---|
| fp32 | 8 | 79 | 632 |
| fp64 | 4 | 166 | 664 |
| fp128 | 2 | 346 | 692 |
| fp256 | 1 | 718 | 718 |
| | | | **2,706** |

**A segmented aligner sized for fp256 is 718 bits and hosts every bank:
3.77x the width collapses into 1x, with under 14% slack at the narrow
end.** The normaliser is the same shape (`NW = 3P + 6`) and the same
ratio. These are the two structures the ASIC multi-precision papers
segment, and unlike the multiplier they are LUTs here, so the trade
does not invert.

**This is a ratio, not a LUT promise.** The FMA pipes hold 95,120 LUT
and no measurement here says what fraction of that the two shifters
are. It is also a redesign of the one part of this project that is
proven bit-exact, which is a different risk class from rewriting the
block that bypasses the arithmetic. The ratio is recorded so the work
can be scoped; it should not be started without first measuring the
shifters inside the pipe the way `cft_simpleops` was measured.

#### Both halves measured (2026-08-31)

**What the shifters cost.** By ablation - freezing the four variable
shift amounts to constants so the ladders and their sticky masks
collapse to wiring, and differencing whole-kernel OOC synthesis. The
LZC is left alive, so what this isolates is the shifts:

| tree | LUT | vs base | share |
|---|---|---|---|
| base | 117,530 | | |
| alignment frozen | 95,228 | **-22,302** | 19.0% |
| normalise frozen | 101,997 | **-15,533** | 13.2% |
| both frozen | 79,742 | **-37,788** | **32.2%** |

The two are additive to within 47 LUT of each other, which is the
internal check that the ablations isolate what they claim. `base`
reproduced to the digit across two separate batches. **A third of the
kernel is barrel shifter**, three times what the ladder widths alone
predicted, because depth counts as well as width.

**What sharing recovers.** `rtl/cft_normseg.sv` is the segmented
version of the normalise shifter, and `hw/synth_shiftcmp.tcl` measures
it against the fifteen it replaces, hierarchy preserved:

| | LUT | FF |
|---|---|---|
| fifteen private | 10,405 | 5,475 |
| one shared | **5,269** | **1,490** |
| saving | 5,136 (**1.97x**) | 3,985 |

**1.97x, not the 3.77x the bit counts predicted, and the per-instance
numbers say why.** A private shifter costs 0.46 LUT per stage-bit at
every rung - fp32 253, fp64 558, fp128 1,411, fp256 3,327, all within
4% of that constant. The shared ladder costs 0.73. It pays fp256's
full ten-stage depth in every mode where fp32 privately needs seven,
and segmentation itself costs about 1.6x per stage-bit.

That 1.6x is not a coding artifact. It was rewritten to split the
boundary gate into explicit per-bit cases so the constant masks could
not hide from the optimiser, and the result was **5,269 LUT before and
after** - Vivado folds them either way.

Integration adds a gather multiplexer this comparison does not
include: the shared input must select among four banks per bit, about
720 LUT. So the realistic figure is **~4,400 LUT and ~4,000 FF, 3.8%
of the kernel**, for the normaliser alone.

#### EXT_NORM measured at the kernel (2026-08-31)

`FUSE_NORM` wires the ladder into the engine. Same tree, same script,
same machine, one generic apart - the shape that caught `cft_mulfrac`
not paying:

| | LUT | FF | DSP | WNS @130 | levels |
|---|---|---|---|---|---|
| `FUSE_NORM=0` | 115,903 | 50,293 | 262 | +2.456 | 21 |
| `FUSE_NORM=1` | 109,971 | 45,955 | 262 | +1.758 | 25 |
| delta | **-5,932** | **-4,338** | 0 | -0.698 | +4 |

**The gather multiplexer is nearly free.** It was budgeted at ~720 LUT
against the 5,136 the shifters alone saved; the kernel delta is larger
than that standalone figure, not smaller. Vivado absorbs it, most bit
positions having fewer than four real sources.

**And the S11 split paid for itself before any sharing.** The
`FUSE_NORM=0` baseline is 115,903 against 117,530 measured the same
night at the previous commit - **-1,627 LUT** purely from pulling the
leading-zero scan out of the register process, because the old form
duplicated the shift expression across both arms of the empty-window
`if`. Bit-identical, and it lands whether sharing is ever enabled.

**Where the slack goes, which is the part worth knowing.** The
critical path WITHOUT sharing is not the normaliser at all:

    FUSE_NORM=0   s12_enorm_reg -> s13_kept_r_reg        21 levels
    FUSE_NORM=1   s10_mag_reg   -> normseg/cs_r_reg[592] 25 levels

Sharing inserts a 25-level path into the ladder's first register and
that takes over from the S13 rounding stage. The two halves of the
ladder are not symmetric: the first stage's amount bits come live off
the leading-zero count, so its path is LZC + slot mux + SPLIT levels,
while the second stage's bits are already registered and its path is
just the remaining levels. Balancing the LEVEL COUNTS is therefore the
wrong instinct - and rebalancing 4/6 to 5/5 measured very slightly
WORSE (+1.758 against +1.788), because it moved a level into the stage
that carries the LZC.

The split is now a parameter, `SPLIT`, and every value computes the
same function - the equivalence bench passes at 1, 2, 3, 4, 5, 7 and 9.
The target is arithmetic rather than taste: the ladder path must come
down about four levels to stop being critical, which is SPLIT near 1.

**Whether to spend it.** On Alveo the pressure is off - the quad
closes at 130 MHz with 30% of the device free - so this is about the
FIFTH TILE there. At 121,158 LUT per tile plus the 123,897-LUT shell,
five tiles is 83.8% of the device; take ~10% off the tile (the
normaliser plus the aligner, the same trick against a 22,302-LUT
target) and five tiles is ~76.8%, plausibly routable for 25% more
throughput.

**On the open-core target the answer is simpler: turn it on.** The
0.698 ns objection is a defence of 130 MHz, and an openXC7 Kintex-7
build is nowhere near that clock - at 120 MHz the shared version
already carries +2.399 ns. Footprint is the whole objective there, and
the parameter is per-build, so Alveo and Kintex need not agree.

#### EXT_ALIGN measured at the kernel (2026-08-31)

The same trick against the larger target. The alignment shifters
ablate at 22,302 LUT to the normaliser's 15,533, and unlike the
normaliser the shift is bidirectional - left when the addend anchors,
right when the product does, lanes free to disagree - which is what
`cft_normseg`'s BIDIR mode exists for. Sticky never enters the shared
ladder: the two incremental lost-bit masks are equivalent to one mask
on the pre-shift operand, so the marker is computed in the lane and
delayed beside the shift. The far case gates the value to zero at
hand-off.

| | LUT | FF | WNS @130 | levels |
|---|---|---|---|---|
| neither shared | 116,932 | 50,707 | +2.411 | 22 |
| norm shared | 112,003 | 46,068 | +2.521 | 21 |
| **both shared** | **101,264** | **40,464** | +0.327 | 28 |

**FUSE_ALIGN is -10,739 LUT and -5,604 FF on top of the shared
normaliser - nearly double the normaliser's own saving.** The FF drop
is the fifteen private `s7_sml` staging registers collapsing into the
ladder. DSP 262 throughout.

Two honest notes. The neither-shared baseline moved +1,029 against the
pre-restructure tree (116,932 vs 115,903): the S7/S8 split pays a
small price in the PRIVATE configuration, where one 10-bit-amount
thermometer mask replaces two narrower ones. And the both-shared
timing is thin at +0.327 - the critical path is the same LZC-fed
norm-ladder path that set SPLIT=1, now at 78% ROUTING estimate, which
is the OOC placer pricing the density of two 720-bit ladders plus
gathers. Whether that congestion is real is an in-shell question, and
OOC slack does not predict shell slack in either direction.

#### The FIFOs move to block RAM, and the kernel crosses 100k (2026-08-31)

The last queued item. `cft_fifo`'s async read (`rd_data = mem[rp]`,
same cycle) is what foreclosed BRAM, and the callers depend on that
contract twice over: rd_data valid the same cycle `count` reads
nonzero, and `count` moving at the write edge so the readers'
free-space reservation never overestimates. So the conversion happens
INSIDE the port list: a sync-read RAM whose address is led by the pop
(`rp + rd_en`), plus a two-cycle head bypass covering the only cases
that break - a write landing at the read head. The capture condition
(`count==0 || (count==1 && rd_en)`) IS the address compare, evaluated
where the answer is already known, and it forces count to 1, so the
bypass can never mask a different word than the RAM would present.

Proof: the four FIFO-heavy benches green (krnl with backpressure at
three duties and page crossings, quarter, reduce, faults with error
injection); negative control - dropping the head-pop capture term -
fails 4 of 4 with element mismatches.

| | LUT | as memory | FF | BRAM | WNS @130 |
|---|---|---|---|---|---|
| both shared, LUTRAM FIFOs | 101,264 | 7,276 | 40,464 | 0 | +0.327 |
| both shared, BRAM FIFOs | **98,310** | 4,671 | 41,295 | 16 | +0.327 |

-2,954 LUT for 16 of 1,344 block RAMs the design had never touched,
timing-neutral.

**The campaign, end to end - every step equivalence-proven, every
sharing behind a per-build parameter, DSP at 262 throughout:**

| | LUT | FF | note |
|---|---|---|---|
| start (2026-08-30 evening) | 131,860 | 59,999 | |
| cft_simpleops rewrite | 120,303 | 59,598 | mux sources, not opcodes |
| cft_reduce_acc as memory | 117,530 | 49,846 | the 40:1 mux dissolves |
| + FUSE_NORM, SPLIT=1 | 110,780 | 46,048 | timing-free at the measured split |
| + FUSE_ALIGN | 101,264 | 40,464 | bidirectional ladder, sticky in-lane |
| + BRAM FIFOs | **98,310** | 41,295 | **-25.4% / -31.2%** |

Two tiles at 98,310 plus a 20k platform budget: 216,620 LUT -
**72.5% of a 480T, 85.2% of a 410T, 83.1% of a 420T** - and still over
a 325T, whose two-tile story remains through-fp64 trims (their own
numbers also shrink with sharing; unmeasured). The 7-series caveat
stands: these are UltraScale+ figures and CARRY4 makes them
optimistic.

The module (`cft_normseg`) is built, proven against 2,977 comparisons at
every legal shift and every rung, and measured. What was NOT done when
this was written - it landed the same morning, 8428c11 and the
`EXT_NORM` entry above - is `EXT_NORM` plumbing through
`cft_fpfma_pipe`, which is the bit-exact core and a different risk class
from everything above it.

**What none of this buys: low-precision throughput.** Lane count is
pinned by the 256-bit beat - 8x32, 4x64, 2x128 and 1x256 all consume
exactly one beat - so freed area cannot become more fp32 lanes. It
becomes more tiles.

#### The sequencer's second array, extracted (2026-09-01)

The size campaign above was fought over ONE ALU array. Then the orbit
sequencer shipped with a PRIVATE second copy - `cft_seq_lanes`, the
same per-lane recipe instantiated again, and without the fused ladders
this section spent a week earning - because the engine's array was
woven through the streaming datapath and staged for card day. The v1
deviation was documented and benched, but it was never priced at the
kernel until the sequencer-era tile was synthesised whole:

| tile (OOC, 135 MHz, ladders off) | LUT |
|---|---|
| pre-sequencer (one array) | 98,310 |
| **sequencer, private second array** | **288,764** |
| of which the second array | 124,057 |

The quad link of that tile asked for **1,316,831 LUT of an 871,680-LUT
(the datasheet figure; the routed report's Available column reads
870,720, which hw/gen_layouts.py uses)
part** and died in placement (`VPL UTLZ-1`, LUT-as-logic
over-utilised). The array is now one instance, `rtl/cft_lanes.sv`, that
`cft_krnl` owns and BOTH engines drive through a per-issue request
(valid, opcode, attribute, precision, three operands) under the same
`MODE[15]` select that already picks the AXI owner. No arbitration -
they never run at once - and the reduction adder rides the same request
as `fma(x, 1.0, y)` through lane 0. cft_engine_stream and cft_seq each
carry `OWN_LANES` (default 1 for their unit benches; cft_krnl passes 0).

| kernel (OOC, 135 MHz, ladders off) | LUT | vs private |
|---|---|---|
| private arrays | 288,764 | |
| **one shared array** | **162,482** | **-43.7%** |

This is the "share what only looks shareable" analysis's own rule, one
level up: not a datapath fractured across formats, but a whole
redundant COPY of the datapath removed, on the free axis (the two
engines never run at once, exactly like one precision bank live per
run). Every elementwise, reduction and sequencer bench green on the
shared array; yosys-lint clean.

#### The sequencer's control logic, halved (2026-09-01)

Extraction fixed area but left the sequencer's OWN critical path: an
address computation multiplying by `esz` and `max_deposits` mapped to a
DSP cascade, `prec_q -> wr_addr` at 28 logic levels, -0.065 ns at 135
MHz. Every such multiply is by a power of two (`esz` in {4,8,16,32},
`MAXD` a constant), so they became shifts and carried block offsets;
the variable part-selects that indexed the packed lane-state and
deposit-count vectors became loops over constant indices with an
equality picking the beat.

| cft_seq (in-kernel OOC, 135 MHz) | before | after |
|---|---|---|
| DSP48 | 15 | **0** |
| `(u_seq)` LUT | 49,657 | **26,586** (-46.5%) |
| worst cft_seq path | -0.065 ns, 28 levels | **+4.268 ns, 16 levels** |
| kernel WNS | -0.065 (misses) | **+0.307 (closes)** |

The largest single item was not on the suspect list: the variable
part-select on the WRITE side of the deposit counters
(`dcnt[<expr>] <= v`) was 8,064 of 14,887 logic LUTs, because synthesis
must decide, per bit of an 896-bit vector, whether the write window
covers it - 229 LUTs once rewritten as constant-index loops. Recorded
negative result: splitting the index arithmetic into
`q*CW + beat*WORDS*CW` (the obvious fix) bought only -2,116; the
construct, not the parenthesisation, was the cost. Benches identical to
the picosecond - proof no cycle moved.

**Where that leaves the quad, measured OOC at 135 MHz on the merged
tree:**

| full tile | LUT | WNS | quad estimate |
|---|---|---|---|
| private arrays (pre-refactor) | 288,764 | -0.065 | 1,316,831 - did not place |
| shared array, seq diet, ladders off | 139,404 | **+0.307** | **82.5%** |
| shared array, seq diet, **ladders on** | **123,599** | **+0.097** | **75.3%** |

The quad column is `4 x tile + 161,775`, over the part's 871,680.
That overhead is not a guess and not the single-tile shell figure:
it is DIFFERENCED from the private-array quad link that failed -
1,316,831 requested minus 4 x 288,764 of tile - so it carries this
design's own four-CU interconnect. An earlier draft of this table
said "~80%" for the ladders-off quad; it does not reproduce under
either that method (82.5%) or the fixed single-tile shell (78.2%),
and the honest figure is the one with its assumption attached.

The fused normalise and align ladders - this section's own -16.7k-LUT
result, proven bit-exact (now including the full kernel, `make
krnlfused`) - return the sequencer tile to near the pre-sequencer
footprint. They were switched on, built, and **switched back off**; see
below.

#### The shell says no, twice, and the second one is a real bug (2026-09-01)

A single tile was linked at 135 MHz with the ladders on. It **missed
timing: WNS -0.577 ns, 776 failing endpoints**, and the worst path was
not the ladder at all:

    u_engine/u_reduce/dly_lvl_reg[14][0]
      -> u_lanes/g_lane32[0].u_fma/s0_byp_d_reg[15]
    25 levels, through a DSP cascade

**That path is the shared-array refactor's own regression, and it had
been hiding in plain sight at +0.307 out of context.** While the
reduction accumulator fed lane 0 of the engine's PRIVATE array, its
operands went straight to the pipe's `a`/`c` ports - past `cft_opmux`
(a passthrough for FMA anyway) and past `cft_simpleops` entirely. Merging
the two engines onto one operand bus put the accumulator's combinational
output onto the bus that also feeds `cft_simpleops`, and
`cft_fpfma_pipe` latches that block's result into `s0_byp_d`
**unconditionally, with no clock enable** - so every reduction operand
now had to traverse the accumulator's level decode, its memory read, and
the whole simpleops mux tree inside one cycle, whether or not the bypass
was selected.

The fix is one register on the accumulator's operands, with
`cft_reduce_acc`'s `ADD_LATENCY` raised to `LATENCY + 1` to match: the
reduce path becomes structurally the elementwise path that already
closes (register -> mux -> steering -> S0). It is not a numeric change -
the tree shape and the order of every add are fixed by element index,
never by timing - and `reduce`/`reduceacc` hold it to the model.

Two lessons worth the cost. **Out-of-context slack hid a cross-module
path**: +0.307 OOC became -0.577 in the shell, a 0.88 ns swing, because
OOC places the kernel alone and the shell places it as one compute unit
among many - exactly the direction this file has warned about since the
first OOC run, now with a number on it. And **sharing a datapath means
sharing everything attached to it**: the win was real (-126k LUT) but
the operand bus carried the accumulator into a combinational block it
had never touched, which is the kind of coupling an area argument does
not surface.

**Ladders off is what ships at 135.** With them on the tile is 123,599
LUT (75.3% for a quad) against 139,404 off (82.5%), but the ladder's own
LZC-fed shift leaves only +0.097 ns OOC, and the shell does not forgive
that. Five points of device area is not worth a bitstream that does not
close; the ladders stay proven, parameterised and off, for a slower
clock or the smaller open-core part where footprint is the objective.

#### The DSP48s are running with their pipeline registers bypassed (2026-09-02)

Found by `hw/report_cdc.tcl` on the routed single tile - a review added
to answer a different question (are there unconstrained paths? no:
`unconstrained_internal_endpoints (0)`, `no_clock (0)`, and the kernel's
own CDC report is EMPTY because one clock reaches it). The DRC output
was the surprise. 475 of the design's 547 DRC items are in the kernel,
and they are all one story:

| rule | count | what Vivado says |
|---|---|---|
| DPOP-4 | 277 | MREG output pipelining - `u_fma/g_mul_local.s2_pp_reg` |
| DPOP-3 | 183 | PREG output pipelining - `u_fma/p_0_out` |
| DPIP-2 | 15 | input pipelining - `u_seed/seed_rsqrt*_return0` |

A DSP48 carries its own pipeline registers: A/B on the inputs, M after
the multiplier, P on the output. **This design uses none of them.** The
partial-product register the RTL does write (`s2_pp_reg`, stage S2 of
cft_fpfma_pipe) lands in fabric beside the DSP rather than inside it, so
each DSP resolves its multiply and its accumulate combinationally within
a stage.

**That is where the slack went.** Every critical path measured on
2026-09-01 ran through a DSP chain - the single at 135 MHz reported
`DSP_A_B_DATA -> DSP_M_DATA -> DSP_MULTIPLIER -> DSP_ALU -> DSP_OUTPUT`
among its sixteen levels, and the quad's -0.113 ns path had the same
shape. Those are the stages MREG and PREG exist to cut.

*Corrected 2026-09-02 - see "The DSP on the critical path was never the
multiplier" below: the six-primitive DSP chain in those paths belongs to
the seed ROM's index multiply, `u_seed/seed_rsqrt_return0`, not to the
significand multiplier. The DPOP counts were real; the attribution was
not.*

**Which makes this the most concrete Fmax lead the project has**, and
also the riskiest to take. `cft_fpfma_pipe` is the bit-exact core; its
stage map is a documented contract (LATENCY = 15 edges, S0..S14) that
the engine's delay lines, the sequencer's two-ahead issue and
cft_reduce_acc's ADD_LATENCY all count on. Moving a register into a DSP
either preserves that count or breaks every consumer at once. So it is
a campaign of its own, with the equivalence benches as the gate, not an
afternoon's edit - and it should be measured before it is believed,
like FUSE_MUL was (NOVEL.md entry 6: the last confident DSP prediction
here evaporated on contact with the fabric).

Worth stating plainly: these are ADVISORY warnings. Nothing is wrong;
plenty of designs ship exactly like this. They matter here only because
this design is 0.045 ns from its own edge at 135 MHz, and this is the
one lead that points at the structure the slack is actually spent in.

#### Two experiments against that finding (2026-09-02)

**A - retiming, no RTL change: +1.374 ns for 141 LUTs.** `synth_design
-retiming` is allowed to move registers across combinational logic.
Same source, same commit, one flag, out of context at 135 MHz:

| | WNS | LUT | FF | DSP | DSPs using PREG |
|---|---|---|---|---|---|
| baseline | +0.307 | 139,404 | 55,362 | 292 | - |
| `-retiming` | **+1.681** | 139,545 | 55,716 | 277 | **188** |

The slack more than quintuples for +141 LUT and +354 FF, and 188 DSPs
pick up their output register (PREG) - the very thing DPOP-3 was
complaining about. MREG stays at zero, so the 237x24 cascade is still
not internally pipelined; what retiming found was the OUTPUT register,
which it could move because a register existed downstream to move.
Implied ceiling at that slack is around 175 MHz out of context.

*Corrected 2026-10-12 (docs/VALIDATION.md, "does RETIMING=1
retime?"):* experiment A retimed nothing. hw/ooc_retime.tcl creates its
clock after `synth_design`, so its synthesis had none, and `-retiming`
is Vivado's global retiming, which moves registers only against a
clock: the flag without a clock left the netlist byte for byte the
unflagged one (comment lines removed) on a toy, on one fp32 pipe and
on revision 8's whole kernel. The two rows were not one flag apart.
The baseline's LUT and
WNS are those of 2026-09-01's "shared array, seq diet, ladders off" row
above (its 292 DSP is ARCHITECTURE's figure for that tile, and its
55,362 FF are in no earlier record), measured before 8f5f149 put a
register on the reduce operands - the path whose message says it "read
+0.307 and hid" out of context - and its PREG cell is empty where
ooc_retime.tcl prints a count. The gain and the +354 FF are believed to
be that register's (2 x 256 + 1 bits); the DSP column's 292 against 277
is not explained. The 188 is ooc_retime.tcl's own count, which takes
each DSP with PREG twice, the DSP48E2 and its DSP_OUTPUT part: on
revision 8's kernel it reads 220 for the 110 DSPs with PREG, and 94 of
the lanes' DSPs carry PREG in unretimed syntheses. No replay was run
(Logan, 2026-10-12): the figures stand as not retiming's, their cause
believed.

**Two caveats, both load-bearing.** Out-of-context slack has already
mispredicted the shell by 0.88 ns once this week, so +1.681 is a
direction, not a delivery. And more seriously: **retiming is a synthesis
transformation the RTL benches cannot see.** Every cocotb target
simulates the source; retiming happens afterwards, so a retiming defect
would pass the entire suite and show up only in hw_emu or on the card
against the conformance vectors. Vivado's retiming is function-
preserving by construction, but "by construction" is exactly the kind of
claim this project measures rather than accepts. Turning it on means
the vectors become the gate that matters.

**B - adding a pipeline stage: the core refuses, and correctly.** The
other way to feed the DSPs is to give the cascade a register of its own.
One extra edge on the product path (`s2b_pp`, DEPTH 15 -> 16, the three
hardcoded depths in cft_krnl moved to 16):

    fp256    build refused - the pipe's own depth guard fired
    krnl     1 of 2 FAIL - got=0x7f800000 want=0x23ac02af
    reduce   0 of 3
    krnlseq  0 of 1

Not rounding drift: garbage, infinities where finite values belong. The
reason is structural and worth writing down. **cft_fpfma_pipe is a
SYNCHRONISED MULTI-PATH pipeline, not a linear one.** S7 consumes the
product `s6_mp` combinationally alongside `s6_sbig`, `s6_ssml` and
`s6_g` - sign, exponent and alignment control that travel their own
S1->S6 path. Delay the multiply alone and every FMA pairs a product with
the wrong operand's control word.

So the DSP work is not "insert a register". It is "re-balance every
parallel path in the core at once", against the one file whose
bit-exactness the whole contract rests on, with the equivalence benches
gating each step. The depth guard caught the mismatch at elaboration
rather than letting it ship, and LATENCY proved to be threaded properly
- only three hardcoded sites - so the plumbing is sound and the timing
balance is the work.

**In the shell, retiming does not close the quad (2026-09-02).** The
same tree as the single that closed +0.045 (40149b1, plus the bank
fix), four tiles at 135 MHz with `-retiming`:

| quad @135 | routed WNS | TNS | failing endpoints |
|---|---|---|---|
| without retiming | -0.113 | -23.0 | 463 |
| **with retiming** | **-0.141** | -45.9 | 836 |

*Corrected 2026-09-30:* the build "with retiming" had tile 1 alone
retimed. hw/rebuild-2022.sh set the property on `cft_krnl_1`'s
synthesis run by name, and a quad has four. Revision 7's quad,
retimed on all four tiles with ExtraTimingOpt, AggressiveExplore and
phys_opt, closed 135 MHz at +0.003 (q135b; docs/VALIDATION.md, 2026-09-30, "the fixes round" and "the steps 5 and 6 round").
So what follows measured one retimed tile in four, not retiming.
*And 2026-10-12:* no tile of either quad, nor of revision 7's, was
retimed. The flag reached synthesis runs that had no clock, and
`-retiming` moves registers only against one (docs/VALIDATION.md,
2026-10-12, "does RETIMING=1 retime?"). The records disagree on
whether the two rows are one tree: the table below labels them 8f5f149
and 40149b1, whose rtl differs, while VALIDATION's entry of the day
calls the first "the same design without retiming". On one tree a flag
that does nothing gives one netlist, so -0.113 against -0.141 points to
two; either way retiming did not separate them.

Slightly worse, and the reason is visible in the router's own
trajectory: both builds left placement at exactly +0.055 - the placer
met its target and stopped, the met-target lesson again - and both
lost a nanosecond in routing. Retiming would shorten logic, but it moved
nothing here (the correction above); at 98% CLB occupancy across both
SLRs the loss is wire, and the two trajectories
track each other within 0.03 ns from iteration 0 to the end. The ten
worst routed paths are the three families named in the next entry:
six through the seed ROM's index-multiply DSP into `s0_byp_d`, three
S10->S11 (LZC and coarse normalise), one S12->S13. The first family
is gone at the tip; the other two sit at -0.14 in this placement, and
whether 44k LUT less congestion and phys_opt lift them is the next
quad's question, with 130 behind it.

**Answered the same evening: the quad from the tip closes at 135 MHz.**
9f73107 - case-table ROM, the sequencer's bank fix, the round stage's
precompute - four tiles, `RETIMING=1` (which retimed nothing) and
phys_opt, built on the desktop's WSL in 5h27m:

| | routed WNS | failing endpoints | kernel WNS |
|---|---|---|---|
| quad @135, RETIMING=0 (8f5f149) | -0.113 | 463 | - |
| quad @135, RETIMING=1, nothing retimed (40149b1) | -0.141 | 836 | - |
| **quad @135, tip (9f73107)** | **+0.018** | **0 of 1,028,763** | **+0.143** |

The router's own trajectory tells the story: post-place +0.055 like
every quad before it, then -0.446 after the first global iteration
where the two misses read -0.968 and -1.161, then +0.018 after the
second, at which point the router stopped iterating because the target
was met. Sixty-nine thousand fewer LUTs to route and a rounding stage
that no longer begins with a subtraction. The worst kernel paths are
now S10->S11 (the LZC-fed coarse normalise, +0.143 on an fp128 lane)
and the pack stage; neither of the two families that decided the
misses appears. Image written, manifest clean, hw/verify-image.sh 8/8,
staged in ~/cardday-tip on the box beside the case-ROM single.

The box's copy of the same build - same tree, same flags, its own Vitis
2022.2, 26 minutes behind the desktop's - finished at 19:39 with the
same numbers to the picosecond (routed +0.018, hold +0.009, 0 failing of
1,028,763) and the same bitstream: the two BITSTREAM sections are
51,199,968 bytes each and differ in three bytes, all in the .bit
header's timestamp; the xclbin hashes differ only through that, the
xclbin UUID and the v++ install path in the build metadata (the box's is
86ef3739...b5e7d, 51,286,329 bytes, verify-image 8/8). Vivado's
determinism measured across two hosts rather than assumed: either image
is the card-day quad, and ~/cardday-tip/REPRODUCED.txt on the box holds
both hashes and the section hash.

The single from the same commit closed later that evening at kernel
+0.618 (routed +0.055, 0 failing of 572,783, verify-image 8/8), so the
card-day pair is single and quad from one tree - docs/CARDDAY.md.

Two things this does not settle. +0.143 in the kernel is margin, not
headroom - 145 MHz would need another ~0.5 ns, and the next path to
shorten is S10->S11 as recorded above. And silicon has still not been
touched.

**Order of attack, if this is ever picked up:** retiming first, because
it is a flag and a verification question rather than a redesign - two
flags, it turned out (2026-10-12): RETIMING=1 does nothing without
SYNTH_CLOCK=1, which gives the kernel's synthesis its clock and which
Logan keeps off until a build needs the margin; the pipe re-balance
second, if the ceiling still binds after the card has said what the
shell really does.

#### The DSP on the critical path was never the multiplier (2026-09-02)

The cell chains, read rather than inferred. Every routed report since
the seeds landed carries the same six-primitive DSP chain on its worst
kernel path, and the section above took it for the significand
multiplier. The instance in the reports is `u_seed/seed_rsqrt_return0`,
one per lane - the fifteen DPIP-2 items - and its A input is the seed
index. It is the seed ROM's lookup:

    seed_recip = SEED_RECIP_P[i*18 +: 18];   // 9216-bit constant, variable part-select

Vivado builds `i*18` as a DSP48 multiply and the part-select as a
variable shift over the flat constant, so the 14-bit product fans out
into every output bit's mux tree - 462 loads on one net. All of it is
combinational between the operand bus and S0: FIFO block RAM (0.86 ns
clock-to-out) -> head-bypass mux -> the tile's owner mux (fanout 66,
1.00 ns of route) -> the DSP (1.5 ns, no pipeline registers) -> the
fanout-462 net (1.29 ns) -> six LUT levels of seedop/simpleops merge ->
`s0_byp_d`. 7.29 ns, 16 to 20 levels, 55% route.

Where it stood in the two builds that matter:

| build | worst kernel paths | of which this family |
|---|---|---|
| quad @135, RETIMING=0 (WNS -0.113, 463 failing endpoints) | ten violators listed | **5**; the other five are S12->S13 rounding (3, at -0.112) and the reader's 64-bit `burst_len` arithmetic (2, at -0.106) |
| single @135, RETIMING=1, nothing retimed (WNS +0.045) | ten worst, unique endpoints | **10 of 10** |

Retiming absorbed a PREG into 188 multiplier DSPs and took those paths
off the list; it could not touch this one, because moving `s0_byp_d`
backward means registering the far side of a fanout-462 shifter whose
other inputs are the raw bus. The S12->S13 path, for the record: it
starts at `s12_enorm`, spends four CARRY8 and two LUTs deriving K and
the shift amount, then launches a fanout-625 net (1.22 ns) into the
717-bit shifter and the 238-bit increment - 25 levels, 73% route. The
reservation path is three chained 64-bit compares for quantities that
fit in eight bits: 17 CARRY8, 71% route. Both have latency-neutral fixes
(precompute the amount and K-class in S12, where `s11_enorm` already is;
narrow `burst_len` to the widths its operands can hold) and neither has
been made yet.

*Corrected 2026-10-12:* retiming absorbed no PREG and moved no path off
the list. The single was not retimed (its kernel's synthesis had no
clock). The 188 fits hw/ooc_retime.tcl's count taking each DSP with PREG
twice, and unretimed syntheses set PREG on 94 of the lanes' DSPs
(docs/VALIDATION.md, 2026-10-12). The two A/Bs below were run with the
flag, and believed with the clock applied after synthesis, as every
committed out-of-context script applies it (which script ran them is
not recorded), so both are believed to stand as unretimed ones.

**The fix is the ROM idiom, not a pipeline stage.** The flat vector was
chosen because Icarus rejects unpacked-array assignment patterns for
localparams. A `case` inside the function has no such problem and IS a
ROM - each output bit a 9- or 10-input function of the index, no
multiply, no shifter. `python/gen_seed_rom.py` now emits that; the
tables are the same values in the same order (checked entry by entry
against the committed flat form before anything was simulated) and the
drift test regenerates and compares exactly as before.

Portability, measured rather than argued: Yosys elaborates the full
kernel; the exhaustive seedop bench passes under Icarus (85,264
comparisons, 2/2) and under Verilator (the same, with the width gate
fatal on warning); the kernel bench under Verilator. Then the A/B, same
commit, out of context at 135 MHz with `-retiming` - the flag the
shipping builds carry, believed to retime nothing here (the note
above), so the A/B is the ROM's alone:

| | LUT | FF | DSP | WNS | worst path |
|---|---|---|---|---|---|
| flat vector, part-select (cc84ecb) | 140,580 | 55,718 | 277 | +1.681 | seedop bypass cloud, 18 levels |
| case tables | **129,708** | 55,722 | **262** | **+2.126** | S10->S11 LZC + coarse normalise, 22 levels |
| delta | **-10,872 (-7.7%)** | +4 | -15 | **+0.445** | |

Seven hundred LUTs a lane were shift-amount mux trees that a ROM does
not need. For scale: FUSE_NORM saved 5,932 and cost 0.7 ns; FUSE_ALIGN
saved 10,739 and left the slack thin. This saves 10,872 from a generated
file, and the slack goes the other way.

**What this does not establish.** Shell slack: out-of-context has
mispredicted the shell by 0.88 ns this week, and the quad routing as
this is written (40149b1, RETIMING=1, 135 MHz) does NOT carry the change -
its number measures retiming alone, which is the question it was built
to answer.
*Corrected 2026-09-30:* that quad had tile 1 alone retimed (the
correction under "In the shell, retiming does not close the quad",
above), so its number measures one retimed tile in four, not
retiming. *And 2026-10-12:* none of its tiles was retimed (the
correction there), so it measures its tree.

*Established the same evening.* A single tile from the case-ROM
commit's RTL (0e7264e), 135 MHz, RETIMING=1, in the shell: routed, image
written, **kernel WNS +0.433 ns** where the same clock closed at
+0.045 before the change - +0.39 ns delivered of +0.445 promised,
which is the closest OOC and shell have agreed all week. The seed
ROM family is gone from the worst ten; the head of the list is
S12->S13 at +0.433, the family the next entry moves. What surfaced next, at +2.126 out of context, is the LZC-fed
coarse normalise into `s11_valw` - the path the SPLIT sweep found under
the shared ladder, now visible in the private one.

**Two things worth keeping from the exercise.** A DRC count is not a
critical path: DPOP-3/4 were real and pointed at the multiplier, and the
multiplier was never the worst path - reading the chain is what found
the seed lookup. And `NBEATS >= LATENCY + 1` in cft_seq is a comment,
not a guard: every option above is latency-neutral because LATENCY 16
forces NBEATS to 32 and changes the block model seq.py is bit-exact to.
A guard belongs there before anyone changes the depth. *(Since
written, 2026-09-07, when the depth did change to 16: `cft_seq.sv`'s
NBEATS guard, deliberately not that relation - NBEATS stays 16 and
results retire in arrival order.)*

##### The round stage's arithmetic moves up a stage (2026-09-02)

The second family in the failing quad - `s12_enorm_reg[0] ->
s13_kept_r_reg`, 25 levels, 15 CARRY8, 73% route, -0.133 ns - began
with four CARRY8 and two LUTs deriving K and the window's shift
amount from s12_enorm, then launched that amount onto a fanout-625 net
into a 717-bit right shifter. Every one of those quantities is a
function of s11_enorm alone, the value s12_enorm is registered from,
so S12 now computes K, the shift, q and both tininess compares and
S13 reads registers. And the window itself is extracted from the P+1
bits that can reach it plus a zero above them, shifted right by
delta = P - K: bit i of the kept window is s12_norm[NW-K+i] either
way, zero above K, so an 8-level shifter over P+2 bits replaces a
10-level one over NW, with the sticky's variable share named by a
mask that is also a register. The K <= 0 branch is untouched.

Out of context at 135 MHz with `-retiming`, believed to retime nothing
(as above), against the tip:

| | LUT | FF | WNS | worst path |
|---|---|---|---|---|
| tip (case ROM) | 129,708 | 55,722 | +2.126 | S10->S11 |
| + S12 precompute, narrow window | **123,420** | 57,657 | +2.222 | S10->S11 |

-6,288 LUT, most of it the shifter and the 717-bit thermometer mask
that no longer exist, for +1,935 FF of precomputed state. That puts a
tile within 200 LUT of the fused-ladders figure with none of the
ladders' slack cost. The S13 path does not appear in the OOC top ten
either before or after - S10->S11 sits above it out of context - so
the shell decides what it bought; in the routed quad it was the
-0.133 family, and the quad from the tip carries it.

What is left of the third family, S10->S11 (LZC and coarse
normalise, -0.140 in the quad): the coarse granule count is
`(NW-1-msb) >> 6` - a subtraction the shift select waits on - and
the chunk index that produced msb already knows the granule to within
one; deriving csh from the chunk index and a compare would take the
CARRY8s off that head the same way. Recorded, not done.

Two Verilator-only findings from running the whole suite under it for
this gate, neither caused by the change and both worth knowing: the
`mulfrac`/`mulshare` targets had never built under Verilator (SELRANGE
on constant slices in dead generate arms - fixed the same day by
clamping the offsets), and `quarter` (BEAT_BITS=64) stops Verilator
with an internal error on cft_engine_stream.sv's reduce serialiser,
where the fp128 arm names a 128-bit slice of a 64-bit beat. Icarus,
the default for both, is unaffected. Closed the same evening, and it
was more than one arm: once that internal error was out of the way
Verilator's lint found eleven more sites written for a 256-bit beat
- the reduce path's result mask and two simulation-only $display
selects in cft_engine_stream, and in cft_seq the constant
broadcast's replication counts, the header and constant reads and
a lane-block width. All are clipped or cast to the beat at
elaboration, so at 256 the netlist is byte-for-byte what it was.
And one consequence that turned out to matter rather than merely
tidy: a sequencer program needs a 256-bit beat (its header is one),
and on a 64-bit beat a VALID fp32 image passes the loader - magic
and version are in the low 64 bits, the precision field and the
three counts above them read as zero, and zero counts are within
limits - so it was ACCEPTED, and then, measured on the bench, never
completed: a hang on a valid image, which on a card costs a reset.
cft_krnl now refuses a sequencer start on a narrower tile through
the same STATUS[3] path an absent precision takes; the quarter bench
presents exactly that header and its negative control (the refusal
reverted) fails on "a refused run must still complete", as it
must. quarter passes under Verilator and Icarus; the whole suite
builds under Verilator, eighteen of eighteen.

##### What would move the ceiling itself (considered 2026-09-02)

The core is within roughly 10-15% of what its width allows at this
depth. Per stage, the fp256 lane's structures cost: the 359-bit
split-add halves 2.5-3.4 ns (45 CARRY8 at the measured 0.05-0.075 ns
each), the 717-bit shifter halves 2-2.5 ns, the 238-bit round increment
about 2 ns, and 1-2 ns of die-spanning routing on top of any of them.
That is a 4-5 ns floor per balanced stage: ~200-250 MHz out of context,
~170-200 in the shell, against 135-145 today at fifteen stages. Nothing
in the datapath is spent wastefully - 3P+6 is the single-rounding
window, and the width is the cost of doing fp256 correctly. And the
widest rung sets the clock for all four: out of context the same pipe
closes 232 MHz at fp32 and 148 at fp256, so the narrow rungs idle at
about 60% of their own ceiling.

Two changes retain the contract and move that:

- **Heterogeneous tiles at their own clocks - no core RTL.** `EN_FP256`
  exists, `prec_ok` and CAPS refuse and advertise per tile, the
  platform has two kernel clocks, and `v++ --clock.freqHz <f>:<cu>`
  assigns per compute unit. Three or four narrow tiles at their ceiling
  plus one fp256 tile at its own. The cost is on the host: backend.h
  says "device.c never learns that tiles exist" - one format mask, work
  split across every CU - so the backend needs per-CU capabilities and
  a precision-aware split, and fp256 throughput becomes one tile's.
  A build-time layout, not a runtime one: the tile mix, each tile's
  rungs and each CU's clock are fixed when v++ links, and a different
  mix is a different xclbin - hours to build, but seconds to load, since
  the xclbin is the shell's partial bitstream and swapping one is what
  the dynamic region exists for. A library of pre-built layouts chosen
  per workload is the practical shape.
- **A ~2x deeper, rebalanced pipeline (LATENCY ~24-28)**, worth perhaps
  1.3-1.5x: the bypass cloud behind S0, MREG or a PCIN cascade in S2,
  carry-select on the wider tree levels, a leading-zero anticipator
  beside S9/S10 so S11 starts from a registered amount, the round
  increment off S13. Every split is the "S7 consumes product and
  sideband" class from the experiment above, NBEATS goes to 32, and the
  S11-split lesson holds until every path is rebalanced. Days of work
  on the one file the contract rests on, gated by the suite - and not
  worth starting until the card has said what the shell really does.

What does not pay, and why: near/far two-path FMA (cuts latency, costs
~1.5x adder and shifter area, leaves the per-stage floor alone);
carry-save and redundant-form tricks (they beat a slow carry-propagate
adder, and this fabric's carry chains are fast - NOVEL.md entry 6's
lesson again); a multi-cycle fp256 rung (loses 25% of fp256 for ~20% on
the others, which the first option gets without the loss); Booth or
fractured multipliers (measured, entry 6). And one lever that is
neither RTL nor architecture: the quad sits at 98% CLB occupancy across
both SLRs, and an SLR crossing costs about a nanosecond -
`PLACE_DIRECTIVE=SSI_*` and per-kernel pblocks are what the directive
support exists for.

For throughput, tiles beat megahertz: a fifth tile is +25% with the
area campaign already measured feasible, and this fix just paid for
most of it.

## General purpose: divide and square root (status, 2026-08-31)

The gap named when the binary256 novelty claim was calibrated -
"general purpose" gated on divide/sqrt - is now closed at every level
except silicon:

- **Contract.** `div` and `sqrt` are contract operations in the golden
  model (integer-exact, round_pack as the single rounding authority),
  and the published vector sets cover them via the seed opcodes plus
  the composed route below.
- **Hardware.** The tile's whole divide datapath is opcodes 26/27 -
  `recip_seed`/`rsqrt_seed`, two ROMs derived from the model
  (never transcribed, drift-locked by test), rel. error < 2^-8.5,
  proven by 85,264 RTL comparisons. CAPS bit 14 advertises them. Cost
  was ~6.5k LUT interim (per-lane ROMs; BRAM sharing recorded as a
  later refinement), which is what "over 100k temporarily" bought.
- **Sequence.** `python/cft_golden/sequences.py` composes the seeds
  and FMA into correctly-rounded div/sqrt - Markstein with a floor
  restore and a MEASURED guard, after the test matrix killed five
  constructions that fabricated rounding information - and is held
  bit-identical to the contract across formats, modes and the hard
  families.
- **Library.** `cft_div`/`cft_sqrt` in libcft replay that sequence as
  `cft_run` steps (floats on the backend, exact integer bookkeeping on
  the host - the reduction fold's division of labour). Proven against
  the model: 29,124 cases across all formats and modes including a
  chunk-boundary crossing, zero disagreements; 392,000 regenerated
  conformance cases replay clean; `device_test` gained div/sqrt and
  seed coverage for the emulation and card-day runs.

Remaining for the milestone build *(since: the image built and staged
2026-09-01; its hw_emu run stopped by decision before the div/sqrt
verdict, which the card gave from first light, 2026-09-08 -
docs/VALIDATION.md, docs/NOVEL.md entry 10; and the sequencer program,
2026-09-01, above)*: rebuild the contract-0x500 image with the seed
opcodes (CAPS bit 14 set), run `device-test` under hw_emu on the build
box, and then card day makes it real. The sequence's ~25-30 passes per
call are the honest price of correct rounding composed from FMA; a fused
on-chip program via the orbit sequencer is the recorded path to cutting
the round trips without touching the contract.

## The transcendentals, phase 1 (status, 2026-09-02)

exp, expm1, exp2, log, log1p, log2, log10, pow and hypot ship as ABI
0.3, correctly rounded at all four formats under all five rounding
attributes with clause 9.2.1's special values and exact flags. Zero
RTL: like most of the clause-5 completion set they are host operations,
and unlike it they could not have been anything else. Division composes
from the tile's opcodes because it has an exactly measurable residual -
`a - q*b` is one fused multiply away and is exact - and an exponential
has none. docs/TRANSCENDENTALS.md is the design, its proofs and its
gaps.

What that closed, and what it did not:

- **Closed.** The largest remaining hole in the determinism claim. An
  application that calls `exp` was, until now, calling something this
  project could not score: two accurate implementations disagree in the
  last bit on a percentage of inputs and neither is wrong. Correctly
  rounded, they are the same operation, and the vectors score them like
  everything else.
- **Not closed: the rest of clause 9.** sin, cos, tan and the inverse
  trigonometric and hyperbolic functions need one thing this set did
  not - an argument reduction against pi. That is a different and
  harder problem: the worst-case cancellation is famously deep, and the
  reduction constant has to be carried to hundreds of thousands of bits
  at fp256. The evaluator built here is the right foundation (the error
  model, the enclosure decision, the escalation policy and the
  exactness discipline all carry over unchanged), but the reduction is
  its own design and its own entry.

  *Half-answered the next day; see the phase-2 entry below.*

## The transcendentals, phase 2 (status, 2026-09-03)

sinPi, cosPi, tanPi, asin, acos, atan, atan2, asinPi, acosPi, atanPi
and atan2Pi ship as ABI 0.4, correctly rounded at all four formats
under all five attributes with clause 9.2.1's special values and exact
flags. Zero RTL again, and the same evaluator.

The organising idea is the one the phase-1 entry above ends on. These
eleven are exactly the clause-9 functions whose argument reduction is
EXACT: sinPi reduces by `x mod 2` and every operand is a dyadic
rational, so the reduction is a mask on the encoding at every magnitude
(sinPi of the largest finite binary256 is a zero decided by integer
arithmetic); the inverse functions have nothing to reduce at all. Split
that way, the hard part of clause 9 is isolated in what remains rather
than spread across it.

What that closed, and what it did not:

- **Closed.** The exact-case tables, which are larger here than
  anywhere else in the contract and are proved complete rather than
  sampled: Niven's theorem for the forward set (sinPi and cosPi exact
  at the half-integers, tanPi at the quarter-integers) and
  Hermite-Lindemann for the inverses (exact only where the answer is a
  zero, plus acos(1)) - with the Pi-forms getting Niven's larger table,
  including all of atan2Pi's axes and diagonals. `asinPi(1/2) = 1/6` is
  the case that shows the enumeration is a proof and not a list: it is
  rational, it is not DYADIC, and so it is inexact and decidable.
- **Closed, twice over: two defects in phase 1's own machinery.**
  `mpfr_check.c`'s transcendental pool had tested `enc_from_val`
  against 0 since it was written, where 1 is success - so every
  directed operand it meant to add had been discarded and the phase-1
  MPFR campaign had run on specials plus randoms. With that repaired,
  the forced-low-precision run failed 75 cases and exposed the second:
  phase 1's exact-cancellation repair returned a saturated RELATIVE
  bound, which cannot express a difference bounded only in absolute
  terms and is narrow, decidable and wrong at any working precision
  above 41 bits. Both are now fixed and both are described in
  docs/TRANSCENDENTALS.md.
- **Not closed: the reduction against pi** *(closed the same day - see
  the phase-3 entry below)*. `sin`, `cos` and `tan` of a radian argument
  still need `x mod (pi/2)` for an argument up to `2^262143`, which
  means `2/pi` to about 524,000 bits and a Payne-Hanek-style reduction
  with its own worst-case measurement. Everything else phase 3 needs is
  built: `mp_sincos` already computes sin and cos of a reduced argument
  in [0, pi/4].
- **Not closed: the hyperbolics** *(closed the same day - see the
  phase-3 entry below)*. sinh, cosh, tanh and their inverses need
  neither a reduction nor a new constant - they are exp and log in
  different clothes, with cancellation questions phase 1 already
  answers - and are a smaller job than either phase so far. Nothing has
  been written, so nothing is claimed.
- **Not closed: a JavaScript surface** *(closed the same day -
  docs/VALIDATION.md, "the JavaScript surface reaches ABI 0.4")*. The
  Node binding and the wasm page were not rebuilt for 0.4, so neither
  knows the eleven; a 0.4 vector set handed to either fails on a
  function name, which is the refusal it should give.
  docs/COMPATIBILITY.md says so per row.

The measurements are in docs/VALIDATION.md's 2026-09-03 entry:
365,845 conformance cases replayed, 154,269 model comparisons over
twenty functions, 414,008 MPFR cases with zero value and zero flag
mismatches, 38,338 escalations driven through the forced-low run, and a
negative control that five gates caught.

*Phase 1's closing bullet and measurements (2026-09-02), above which
the phase-2 entry was inserted:*

- **Not closed: a tile-assisted fast path.** Every one of the nine is
  host work today, at hundreds of multiprecision operations per
  element. A polynomial on the tile's FMA for fp32 and fp64, with the
  host deciding only the cases the polynomial cannot, is the obvious
  optimisation and is recorded here as one: it would have to reproduce
  these bits exactly, which makes it a speed change and not a contract
  change. Nothing has been measured, so nothing is claimed.

The phase-1 measurements that exist are in docs/VALIDATION.md's
2026-09-02 entry: 456,325 conformance cases replayed, 77,315 model
comparisons, 95,680 MPFR cases with zero value and zero flag mismatches,
and a negative control that three gates caught and a fourth was extended
to catch.

## The transcendentals, phase 3 (status, 2026-09-03)

sin, cos and tan of a RADIAN argument, and sinh, cosh, tanh, asinh,
acosh, atanh ship as ABI 0.5, correctly rounded at all four formats
under all five attributes with clause 9.2.1's special values and exact
flags. Zero RTL, the same evaluator, and the one thing the two phases
before it were defined to exclude: the reduction against pi.

What that closed, and what it did not:

- **Closed: the reduction.** A Payne-Hanek reduction against a stored
  2/pi of 270,336 bits - the size derived from the exponent range
  rather than adopted from phase 2's half-million estimate, generated
  from mpmath and re-derived to the last bit from Chudnovsky's series
  in plain Python integers - that measures the cancellation an
  argument causes and widens its window by exactly the deficit, and
  refuses past an allowance of about 7,000 bits. The cancellation
  itself is MEASURED, per format, by a continued-fraction descent that
  agrees with exhaustive search on every instance small enough to
  brute-force: 29 bits at fp32 and 61 at fp64 over every binade, 121
  and 245 over sampled fp128 and fp256 binades. The irrationality
  measure of pi cannot bound it usefully, and the note says so.
- **Closed: the hyperbolics**, in the cancellation-free forms phase 1
  justified, written differently in the model and in the C so that
  agreement is evidence.
- **Closed: the exact cases**, which collapsed to the zeros - a
  theorem (Hermite-Lindemann) rather than a table - and seven
  neighbour rules with derived thresholds, including the one that
  needed reasoning rather than computation: sin and cos beside 1,
  where the enclosure's top can never be got below 1 cheaply and the
  low end plus the theorem is the whole proof.
- **Closed: the JavaScript surface, in the same step.** The nine
  wrappers, the page's controls and the Node layers landed with the
  library's own bump to 0.5, so for the first time a minor step
  shipped without a half-step in between.
- **Not closed: the rest of table 9.1.** exp2m1, exp10, exp10m1,
  log2p1, log10p1, pown, powr, compound and rootn remain. None needs a
  reduction, a constant beyond ln 10, or a new idea; they are a
  smaller job than any phase so far. Nothing has been written, so
  nothing is claimed. *(Closed the same day - see the table-9.1 entry
  below. The prediction held for the machinery and understated the
  exactness work.)*
- **Not closed: a tile-assisted fast path**, as before.

The measurements are in docs/VALIDATION.md's 2026-09-03 phase-3 entry:
478,915 conformance cases replayed, 280,670
model comparisons over twenty-nine functions, 451,988 MPFR
cases with zero value and zero flag mismatches, and a negative control
that four gates caught.

## The augmented arithmetic operations (status, 2026-09-03)

augmentedAddition, augmentedSubtraction and augmentedMultiplication -
IEEE 754-2019 clause 9.5 - ship as part of the 0.6 step:
`cft_augmented_add`, `cft_augmented_sub`, `cft_augmented_mul`, all four
formats, both outputs, exact flags. Zero RTL again, and no new
constant; what they needed was a rounding the contract did not have.

What that closed, and what it did not:

- **Closed: the sixth rounding, without a sixth attribute.** 9.5's
  roundTiesTowardZero is a rounding DIRECTION, not one of clause 4.3's
  five, and the operations that use it take no attribute argument. So
  it went into `round_pack` in both languages numbered outside the
  three-bit MODE field, reachable only from the augmented operations,
  and the gate that admits the five attributes rejects it. The five
  came through bit-identical, which the full conformance replay is what
  proves.
- **Closed: the pair as a first-class result.** Three entry points that
  write two arrays, a vector-set schema with `"r"` and `"e"` and
  deliberately no `"rnd"`, a conformance replayer that scores both, and
  a harness that checks `r + e == x op y` in exact integers on the
  library's output rather than on the model's. That identity is what
  the operations are FOR, so it is scored rather than assumed.
- **Closed: the flag combination nothing else here produces.**
  Underflow without inexact, because 9.5 raises underflow on a
  subnormal ERROR TERM and that term is exact. It took a documented
  exception in docs/DETERMINISM.md's tininess section, which was the
  right place for it: the rule there was stated absolutely and is now
  stated with its one exception.
- **Closed: an oracle for a rounding MPFR does not have.** mpfr_check
  computes the exact value at a precision that provably holds it -
  proved by requiring a zero ternary, since the exact sum of two p-bit
  values spans the whole exponent range and 2p bits would not do it -
  then applies the tie rule itself. The harness says which half of that
  is an independent oracle and which is a restatement.
- **Not closed: a tile-composed fast path.** A TwoSum for the sum and
  an FMA residual for the product would compute these on the tile, and
  the note is in cft.h. It has a second obstacle the transcendentals
  did not: the tile's five attributes cannot produce r, so a composed
  route needs the residual AND a way to reach the tie rule. Nothing has
  been written, so nothing is claimed.
- **Closed the same day: clause 9.4's reduction operations** (scaledProd
  and friends), a different shape again - a vector in, a scaled pair
  out - shipped in the 0.6 step; the section below records them.

The measurements are in docs/VALIDATION.md's 2026-09-03 clause-9.5
entry.

## The rest of clause 9.4's reductions (status, 2026-09-03)

sumSquare, sumAbs, scaledProd, scaledProdSum and scaledProdDiff ship as
part of the 0.6 step, completing the seven reductions 754-2019 9.4 asks
a language to define - `sum` and `dot` having been the first two since
2026-08-30. Zero RTL, two new opcodes, three new host entry points.

What that closed, and what it did not:

- **Closed: the two sum reductions, as COMPOSITIONS.** `CFT_SUMSQ` is
  `cft_reduce(CFT_DOT, a, a)` and `CFT_SUMABS` is an abs pass then
  `CFT_SUM`, node for node, so no second tree walker exists for the
  two backends to disagree about. The composition property `dot` was
  given in 2026-08-30 is what made that available; this is the second
  time it has paid.
- **Closed: the scaling rule, which 9.4 explicitly leaves open.** The
  same index-shaped tree, one rounding per node, and a running
  significand held in +-[1, 2) with the binade extracted into an int64
  scale after every multiply. The invariant is what delivers the
  standard's own requirement that pr "shall not be affected by
  overflow or underflow" - both operands of every multiply are in
  +-[1, 2), so no product can leave any rung - by construction rather
  than by testing.
- **Closed: the exception rules**, including the row that is not the
  plain composition. 9.4 orders an infinity ahead of a NaN for
  sumSquare and sumAbs and the other way round for sum and dot, so a
  vector holding both returns +inf; that override is applied above both
  backends and is checked lazily, only on a vector whose tree produced
  a NaN.
- **Closed: the reductions in the published vectors**, which carried
  none of them before - not even `sum`. A third set type,
  `<fmt>-reduce[-<rnd>].jsonl`, because a reduction's operand is a
  whole vector whose length is part of the case.
- **Closed: a third firing of the reassignment hazard.** Taking 28 and
  29 made the generator's "unassigned representative" stale, and
  `cft_conformance` refused the regenerated set by name rather than
  scoring sumSquare against an answer recorded for an unassigned
  opcode. Twice was a warning; three times is a working mechanism.
- **Not closed: an accumulator that streams a scaled product.** There
  is none, and none is planned: the tile's accumulator streams ADDs,
  and a scaled product's node is a multiply plus a binade extraction.
  The three are host operations for that reason, not as a staging post.
- **Not closed: MPFR arbitrating the TREE.** It cannot - 9.4 lets an
  implementation associate in any order - so the MPFR campaign settles
  every node and reproduces the shape rather than judging it. What
  guards the shape is two independent implementations of it, the
  streaming accumulator, and the vector sets. The tool's banner says
  so in those words.
- **Not closed: clause 9.5's augmented arithmetic** *(closed the same
  day, in the 0.6 step - the entry above)*, which sits beside 9.4 in the
  standard and is a genuinely different operation - one sum, difference
  or product rounded and returned with the error that rounding made, in
  a rounding direction (roundTiesTowardZero) this contract does not
  otherwise carry. Nothing has been written, so nothing is claimed.

The measurements are in docs/VALIDATION.md's 2026-09-03 clause-9.4
entry.

## Table 9.1, completed (status, 2026-09-03)

exp2m1, exp10, exp10m1, log2p1, log10p1, rSqrt, pown, powr, compound
and rootn ship as part of the step to ABI 0.6, correctly rounded at all
four formats under all five attributes with clause 9.2.1's special
values and exact flags. Zero RTL, the same evaluator, no new constant.
**With these ten the library implements every operation IEEE 754-2019
table 9.1 lists for the binary formats.**

What that closed, and what it did not:

- **Closed: the exactness.** Ten enumerations, each proved rather than
  observed - exp2m1 exact at EVERY integer, exp10 and exp10m1 at the
  non-negative integers their format holds, log2p1 and log10p1 wherever
  1 + x is a power of two or of ten, rSqrt at the even powers of two,
  rootn wherever the odd significand is a perfect |n|-th power and |n|
  divides the exponent, and pown, powr and compound by phase 1's
  p+1-bit odd-part bound. 1 + x is formed exactly on the encoding and
  never in the format, which is the whole reason log2p1 and compound
  exist as separate operations.
- **Closed: two neighbour rules the design did not predict.** The
  sweeps found them: log2p1(2^k) is an exponentially small step above
  the integer k, which is a grid point and which no precision
  separates; and compound of a dominant operand sits inside a quarter
  step of x^n. Both have derived thresholds, both are in the model and
  the C with the same numbers, and both are written up rather than
  quietly added. The interesting half is which functions get NO
  tiny-argument rule - 2^x - 1 is 0.693x and log2(1+x) is 1.443x,
  neither beside x, so the four m1/p1 forms of a base other than e get
  none.
- **Closed: the integer operand.** pown, compound and rootn take an
  int64 per element, which is what 9.2.1 asks for, and it reaches the
  vector schema (a new `"n"` field), the replay, the C++ span layer and
  the Python binding.
- **Closed: three rows where the standard and MPFR differ**, each
  measured before it was written down and each decided for the
  standard: rSqrt(-0) is -infinity, powr(+1, qNaN) is a quiet NaN, and
  compound(x, 0) below -1 is invalid.
- **Found: a defect in the oracle.** mpfr_compound_si is off by one
  ulp for a NEGATIVE n when 1 + x is not representable at the working
  precision - a double rounding, measured on 4.2.2 and characterised
  over n in [-12, 12]. mpfr_pow_si and mpfr_rootn_si are sound. The
  campaign keeps MPFR's own compound for n >= 0 and builds the
  expectation from the exactly formed 1 + x and mpfr_pow_si for n < 0,
  with the library's answers confirmed three independent ways first.
  That is the second external arbiter to be wrong in this project and
  the second time two implementations caught it.
- **Not closed: a tile-assisted fast path.** rSqrt is host work like
  the other thirty-eight, and the tile's RSQRT_SEED opcode remains an
  optimisation nobody has built - it would have to reproduce these bits
  exactly, which is what makes it an optimisation rather than a
  different answer.
- **Not closed: the decimal half of table 9.1**, which this library has
  never claimed: the formats here are the binary interchange ladder.

The measurements are in docs/VALIDATION.md's 2026-09-03 table-9.1
entry.

## Clause 5.12 and 9.7: character sequences and payloads (status, 2026-09-03)

The conversions between the four binary formats and external character
sequences - decimal and hexadecimal, both directions - and clause
9.7's getPayload, setPayload and setPayloadSignaling ship as part of
the 0.6 step. Zero RTL, zero new numerics beyond exact integer
arithmetic, and no device pass: the work is integer division and digit
generation.

This one is different in kind from the phases before it. The
transcendentals are clause 9, which 754 calls RECOMMENDED, and this
project implemented them because a determinism contract with an
approximate `exp` in it has a hole the size of every caller of `exp`.
5.12 is clause 5, and it says **shall**. It was the last required part
of clause 5 the library did not meet, and it was open at exactly the
edge where callers arrive: a config file, a CSV, a REPL, a test
fixture. Every one of those reached this library through some other
implementation's decimal rounding.

What that closed, and what it did not:

- **Closed: correct rounding at every length, in both directions.**
  5.12.2 lets an implementation cap the digit count it rounds
  correctly at some H >= M + 3 and then incur "additional rounding of
  the order of 10^(M-H)" past it. There is no cap here. A decimal
  sequence's value is a rational and an encoding's is a dyadic
  rational, both held exactly, so the whole conversion is one integer
  division against `round_pack`'s own (m, e, sticky) precondition. A
  capped conversion would not be reproducible against an
  implementation with a different cap, which is why the uncapped
  version is a determinism property and not a quality boast.
- **Closed: the round trip, and its edge.** Pmin comes out 9, 17, 36
  and 73 from `1 + ceiling(p * log10 2)`, derived rather than
  tabulated, and the round trip is held at it - AND shown to fail one
  digit short, with a named colliding pair per format rather than an
  assertion that none exists.
- **Closed: a growable bignum, in one file, for one reason.**
  `bigint.h` is fixed at 2048 bits because softfloat.c bounds its
  alignment; decimal conversion cannot be bounded that way, because
  the exact decimal of the smallest binary256 subnormal is 183,395
  digits and reading it back needs `10^262378`. Those lengths come
  from the format. `host/src/chars.c` carries the limb vector that
  handles them and nothing more.
- **Closed: a hole in cftmpfr.** `from_str` routed through gmpy2/MPFR
  because libcft had no decimal parser; it now routes through the
  library, which removes the optional dependency from that path, gives
  it roundTiesToAway (which MPFR does not have at all), and replaces
  MPFR's underflow definition with the contract's. Measured before the
  switch: 2,480 parses, zero encoding differences, and 32 flag
  differences all on the one row where MPFR raises underflow for a
  decimal that lands exactly on a subnormal and 754 7.5 says an exact
  result raises nothing.
- **Not closed: a shorter route for a small digit count.** The
  H-digit mode derives the full exact expansion and rounds the digit
  string, so writing five digits of a value at the end of fp256's
  exponent range costs what writing all 183,000 costs - about 0.7 s.
  One code path and one correctness argument was the trade; a second
  route would have to reproduce these digits exactly, which makes it
  an optimisation rather than a different answer. cft.h carries the
  cost note, in the tradition of `cft_rem`'s.
- **Not closed: decimal interchange formats.** 5.12.2's
  quantum-preserving conversions and Pmin for decimal32/64/128 belong
  to formats this contract does not carry and is not going to; the
  ladder is the binary one, and identity needs one definition per
  width.
- **Not closed: the JavaScript surface** *(closed the same day,
  40123c7 - docs/VALIDATION.md, "the ABI 0.6 census ... with the
  JavaScript surface in")*. The wasm and Node layers do not reach these
  yet; that is a separate step and nothing is claimed for it here.

The measurements are in docs/VALIDATION.md's 2026-09-03 clause-5.12
entry: 648,731 conformance cases replayed across sixty sets, 20,819
model comparisons in both directions at four formats and five
attributes, 20,172 conversion cases against MPFR with zero value and
zero flag mismatches, and the round trip shown to hold at Pmin and to
collide at Pmin - 1.

## ABI 0.7: conformance in radix 2 (status, 2026-09-04)

The step after table 9.1 was not more functions; it was the three
things clause 5 asks beyond names, found by reading the standard's
conformance clause against the library rather than counting
operations, plus the one recommended gap left in clause 9. Two Opus
agents built them in parallel worktrees and one more brought the
JavaScript surface up; the integrator merged, bumped once, and ran
the census (docs/VALIDATION.md, 2026-09-04).

- **formatOf arithmetic (5.4.1)**: `cft_formatof_add/sub/mul/div/
  sqrt/fma`, operands in one format and the result in another, rounded
  once. Widening is exact and issues the existing opcode, so a device
  still runs that direction; narrowing forms the exact result on the
  host. The package proved that none of the six can be double rounded
  when the operands carry the source's precision - the 2p+2 rule's
  hypothesis is operands at the destination's precision - and its own
  MPFR oracle had to be corrected for the same mistake on the
  destination's subnormal grid before the gate passed.
- **The status word (7.1, 5.7.4)** on the device handle, ORed into by
  every entry point through one hook with a mute for composed
  operations' internal passes, lowered only by the caller; the six
  operations of 5.7.4 in C, C++, Python and JavaScript, each surface
  reading the library's word rather than keeping its own.
- **The conformance predicates (5.7.1)**: false, false, true.
- **9.6's magnitude four**, host entry points from the clause's own
  definitions.

With these the library conforms to IEEE 754-2019 in radix 2 on the
terms docs/COMPLIANCE.md states. What is deliberately outside stays
outside: the decimal formats, clause 8, payload propagation through
arithmetic. What is open on the hardware side is unchanged by this
step - a tile-assisted fast path for the narrowing formatOf direction
and for the transcendentals is an optimisation, not a contract change,
and nothing in 0.7 added RTL.

## Workloads for the contract, and their demos (status, 2026-09-04)

The day after the conformance step, five tools were written FOR the
contract rather than adapted to it, one Opus agent each in parallel
worktrees from one template (the Collatz explorer), and then ported to
the browser by a sixth: docs/BENCHMARKS.md has the table, docs/DEMOS.md
the page. Each is a resumable C tool with a Python oracle, a checkpoint
that hashes identically across batch sizes and across an interrupt, a
loop engine and, where the program model allows, a program engine
that is bit for bit its equal, an fp64 run beside the fp256 one, and a
negative control. Their results are the benchmark a device will be
measured with, and what they found is the agenda:

- **What fp256 buys, in numbers**: on ill-conditioned dot products 14
  of 15 fp64 enclosures straddle zero and none at fp256; a Lucas-Lehmer
  squaring costs fp64 22-29 times the limb products; the orbit
  integrator's angular-momentum drift is 2^184 apart between the
  formats while its energy drift, the method's, is identical; and at a
  10^-61 zoom centre an fp64 reference orbit is wrong from its first
  iteration while raising no flag at all - the one line worth
  remembering, because it is the case a flag cannot catch and only a
  wider format prevents.
- **What the program model lacks**, recorded in docs/SEQUENCER.md's
  "What the workloads asked of the program model": register loading
  beyond three input streams, a per-element flag output, more than
  sixteen constants, a per-iteration broadcast, a lane shift, an
  in-program reduction, a callable composed operation. None was built
  then - two have been since (more than sixteen constants, 2026-09-07;
  register loading, revision 3), as docs/SEQUENCER.md marks them; every
  tool can run without them.
- **What the host API lacks**, in docs/HOSTAPI.md's "What the workloads
  asked of the host API" (the wasm program API done 2026-09-07, the
  stride-0 operand 2026-09-12): the per-element flags, a stride-0
  operand, the program API in the wasm surface.
- **Next**: the program-API wrappers when the module is next rebuilt
  (done, 2026-09-07); and, on card day, the same five commands with
  `--artifact`, which is the first hardware number this repo will
  publish *(card day was 2026-09-08, and its first numbers were
  device-test's and the published sets' on silicon; of the five,
  cft-zoom's reference orbit ran, on both images - docs/VALIDATION.md)*.
  (The `workloads` and `demos` runner stages landed the same day, in
  the quick budget and in CI.)

## The open core

The core RTL is deliberately vendor-clean and, as of 2026-08-29,
**the complete kernel elaborates in Yosys** (`make yosys-lint`, CI
job `portability`) - so the open-core port is a thin platform wrapper
(LiteX is the intended harness) around the same rtl/, gated by the
same conformance vectors, never a fork. The determinism contract
makes low clocks irrelevant to correctness, so cheap open boards
produce bit-identical results to the U50C - "verify our silicon
claims on hardware you can audit down to place-and-route" is a
conformance story no closed flow can tell.

#### What a tile actually costs (measured 2026-08-30, corrected)

The fits below were originally estimated by summing the fp32 and fp256
OOC numbers. That undercounted by more than half, because a full tile
carries **all four rungs**, and the earlier arithmetic left out the
fp64 and fp128 banks entirely. The real numbers, from differencing
routed in-shell builds on the U50:

Superseded once more on 2026-08-30 by a `report_utilization
-hierarchical` run, which is a measurement per module rather than a
difference between builds. Per lane, from `build_ooc_hier`:

| rung | P | LUT/lane | DSP | lanes | bank LUT | LUT per significand bit |
|---|---|---|---|---|---|---|
| fp32 | 24 | 2,580 | 2 | 8 | 20,640 | 107.5 |
| fp64 | 53 | 5,100 | 9 | 4 | 20,400 | 96.2 |
| fp128 | 113 | 11,670 | 35 | 2 | 23,340 | 103.3 |
| **fp256** | 237 | **31,831** | 140 | 1 | **31,831** | **134.3** |
| | | | | | **96,211** | |

**Each bank costs about the same, because lane count halves as
precision doubles - until fp256, which cannot halve further and pays a
30% per-bit penalty on top.** The area exponent across the ladder is
0.86, then 1.09, then 1.35. That last rung therefore carries roughly
**8,000 LUT of superlinear excess**, and it is the concrete target for
any narrowing work on the aligner and normaliser.

Whole tile, and the figure to size other parts with:

Whole tile, by module, from `hw/synth_attrib.tcl` with the hierarchy
preserved - so every instance is charged what it actually contains:

| module | instances | LUT | share | DSP |
|---|---|---|---|---|
| `cft_fpfma_pipe` | 15 | 95,120 | 71.1% | 262 |
| **`cft_simpleops`** | **15** | **22,418** | **16.7%** | 0 |
| `cft_reduce_acc` | 1 | 7,138 | 5.3% | 0 |
| engine own logic | - | 4,505 | 3.4% | 4 |
| `cft_fifo` | 4 | 3,196 | 2.4% | 0 |
| `cft_opmux` | 15 | 788 | 0.6% | 0 |
| `cft_csr` | 1 | 415 | 0.3% | 0 |
| **kernel, hierarchy preserved** | | **133,852** | | **266** |
| kernel, flattened (normal build) | | 134,697 | | 266 |
| one tile in shell, 4 masters + reductions | | 138,083 | | 267 |

The DSP column is the load-bearing check: the per-lane ladder predicts
`8x2 + 4x9 + 2x35 + 1x140 = 262` and the arithmetic reports exactly
262. The four extra were a variable multiply in the reduction
serializer where a shift belonged - found *because* the ladder
disagreed, which is what makes it worth keeping as a standing check.

**Why this table needed its own synthesis run.** The flattened report
charges merged logic to whichever instance survived, and it put
`cft_simpleops` inside the four FIFOs: they came out at 14,092 / 9,741
/ 1,431 / 202 logic LUTs for four *identical* modules. With the
boundaries kept they are 896 / 770 / 769 / 761, as four copies of one
module must be. Two successive readings of that flattened report were
wrong in opposite directions - first that the FIFOs were negligible,
then that they were 27,834 LUT and the largest non-arithmetic block.
Neither survived contact with an attribution run.

**`cft_simpleops` is the finding.** 22,418 LUT - larger than the whole
fp64 FMA bank - for the opcodes that BYPASS the arithmetic: min/max,
predicates, select, and the eight integer/bitwise ops. It scales with
width (6,378 at fp256, 2,912 at fp128, 1,338 at fp64, 608 at fp32),
which points at the integer shifts: `ishl` and `ishr` are two
independent barrel shifters per lane on a W-bit word, where one shifter
plus two bit-reversals would do. Nothing had looked at this module
before 2026-08-30, because until the hierarchy was preserved it was
invisible.

#### Acting on it: -11,557 LUT from one file (2026-08-30, measured)

Rewritten at 2377054 and measured the way a shipping change has to be -
two full-kernel OOC runs at 130 MHz on the same machine with the same
script, differing in exactly one file:

| | LUT | as logic | LUTRAM | FF | DSP | WNS |
|---|---|---|---|---|---|---|
| base (7ab02b3) | 131,860 | 124,880 | 6,980 | 59,999 | 262 | +1.754 |
| new (2377054) | **120,303** | 113,323 | 6,980 | 59,598 | 262 | +1.754 |
| delta | **-11,557** | -11,557 | 0 | -401 | 0 | 0.000 |

**-8.8% of the kernel, from the block nobody had looked at.** The whole
saving is `LUT as Logic` and LUTRAM is unchanged to the bit, so nothing
was relocated rather than removed. DSP is unchanged, as it must be -
this module does not multiply, and the ladder check still reads 262.

The shifts were the smallest of the four causes, not the largest. What
dominated was **mux source count**: on this fabric a 4:1 mux is one
LUT6 and MUXF7/MUXF8 are free, so a wide mux costs 2 LUT/bit per
octave of *sources* - 8:1 costs 2, 16:1 costs 4. A `case (op)` that
assigns a W-bit value per opcode prices itself by opcode count, and
there were twenty-odd. Grouping the opcodes by the SHAPE of the answer
gets it to eight. abs, negate and copySign were three separate sources
for what is `a` with a different sign bit; they now override bit W-1
alone and cost one LUT between them.

**On the two numbers, because they look contradictory and are not.**
22,418 is the module's cost with `-flatten_hierarchy none`, which is
what makes per-module attribution possible at all. 11,557 is what
actually left the kernel under the flatten settings that ship. The gap
is not error: with boundaries dissolved Vivado had already been merging
some of this logic into its neighbours, so the unflattened figure is an
**upper bound** on what a rewrite can reach, and the rewrite captured
about half of it. Attribution runs say where to look; only a
before/after under shipping settings says what a change is worth.

The new flattened report re-earns that warning in the opposite
direction: `u_fifo_a` is charged 7,644 LUT for a module holding 592
LUTRAM, and the fp32/fp64/fp128 `cft_simpleops` instances do not appear
at all.

**Equivalence, not inspection.** `tb/wrappers/cft_simpleops_ref.sv`
freezes the previous implementation and `tb_simpleops` runs both at all
four rungs from one operand word: 453,424 comparisons of `d`, `flags`
and `valid`, zero mismatches, plus the full 12-bench suite green. Two
negative controls, both caught - an off-by-one in the output bit
reversal, and dropping the equality term from the substituted
comparator. Comparing the two forms to each other rather than each to
the model is the `tb_mulshare` argument, and it reaches ground the
model has no opinion about: the 233 reserved opcodes, the arithmetic
group's unread default, and flags on operands the model never emits.

#### `cft_reduce_acc`: the levels were a memory pretending to be registers

The same report charged `u_reduce` **5,955 LUT and 10,853 FF**. The
flip-flops are the giveaway - 40 levels x 256 bits is 10,240 bits - so
the array had been inferred as registers behind a 40:1 multiplexer, and
that multiplexer is most of the LUTs. Nothing here wants registers: the
array is written once per add and read once per issue, which is a
memory.

Two things blocked distributed-RAM inference, and neither is a
behavioural requirement. There were **two write statements** in one
process (`slot[res_lvl]` for a returning result, `slot[0]` for an
arriving input) where a distributed RAM has one write port; and the
writes sat inside the reset process, which nothing about them needs.

The two writes are not a real conflict, and the reason was already
load-bearing in that file for a different purpose - the issue
arbitration relies on it to argue a result and an input can never
contend for a slot: **a result never targets level 0.** An issue from
level t targets t+1, the input path targets 1, and the fold targets
`ptr`, which is at least 1 because the seed consumed the lower index
before `fold_started` went high. So level 0 has exactly one writer and
levels 1..39 have exactly one writer. Split them and each gets a single
port; level 0 becomes a plain register and the read port becomes one
2:1 mux instead of 40:1.

| | LUT | as logic | LUTRAM | FF |
|---|---|---|---|---|
| `u_reduce` before | 5,955 | 5,948 | 0 | 10,853 |
| `u_reduce` after | **2,868** | 2,565 | 296 | **867** |
| kernel before | 120,303 | 113,323 | 6,980 | 59,598 |
| kernel after | **117,530** | 110,254 | 7,276 | **49,846** |

**-2,773 LUT and -9,752 FF at the kernel, DSP and WNS again unchanged.**
The module shed 3,087 LUT and took on 296 LUTRAM, which is the trade
working exactly as intended - a 39 x 256 array in SLICEM instead of
10,240 flip-flops and a 40-input mux.

The invariant is asserted in simulation rather than assumed, because
its failure mode is silent: a result would land in the wrong level
instead of colliding visibly. The assertion was inverted once to prove
it is live and not dead code - it fires at 304 ns.

**Running total for the evening: 131,860 -> 117,530 LUT (-10.9%) and
-10,153 FF, from two files, with DSP and OOC WNS unchanged throughout.**
The next target is the FMA pipes at 95,120 LUT, which is a different
risk class - see the sharing analysis above for the ratio it would buy
and why it should be measured before it is started.

Two consequences, and the first one is unwelcome:

**A full 256-bit tile does not fit on an Artix-7 100T, and no longer
fits a 200T either.** Against the measured 138,083 LUT / 267 DSP:
the 100T is **218% / 111%**, and the 200T is **103% / 36%** - it fit
at 89% on the pre-reduction figure and does not any more. The Arty was
ordered on a "full tile, ~79% LUTs" estimate that was wrong on both
axes. It stays the right board to bring the open flow up on, because
it is openXC7 and LiteX's reference target and that is worth more than
width - but the full tile has to live somewhere else. See the Kintex-7
row below, which is where it now lives.

*Updated after the `cft_simpleops` rewrite (-11,557 LUT), which puts
the tile at ~126,500: the 100T is 200% and the 200T is 94%. The 200T
crossing back under 100% does not move the conclusion and should not be
planned on - a 94%-full 7-series part is not a part an open
place-and-route flow routes, and the DSP-to-LUT ratio penalty in the
next paragraph applies on top. The Kintex-7 row stays the target; what
the saving actually buys there is headroom (325T falls 68% -> 62%),
which is the difference between "fits" and "fits with somewhere to put
the next thing".*

**7-series will be worse than these numbers, not better.** They are
UltraScale+ figures, and the carry structure differs: the fp256 adder
uses 21 CARRY8 per critical path, which becomes 42 CARRY4 on Artix.
Wide-significand arithmetic is exactly the pattern that penalty falls
on, so treat every 7-series estimate below as optimistic.

BEAT_BITS is the knob that makes this a configuration rather than a
problem, and it is already a working, tested one - `tb_krnl_quarter`
runs the same RTL at 64-bit beats against the same golden model.

| target | open flow | what actually fits | role |
|---|---|---|---|
| **Arty A7-100T - dev board, ORDERED 2026-08-29** | openXC7 + LiteX treat it as their reference target - open bring-up on rails | NOT a full tile (218% LUT, 111% DSP). Estimated: a 128-bit-beat tile through the fp128 rung, or a 256-bit fp32-only tile | where the open flow comes up first, at reduced width; Ethernet/Etherbone streaming; no transceivers ever (CSG324) |
| ~~Alchitry Pt V2 (XC7A100T-2), x4 when bundled~~ | ~~same silicon as Arty~~ | **superseded 2026-08-30.** Same 218% problem as the Arty, so the "quad carrier of full tiles" it was chosen for was never possible on that silicon | replaced by the PZ SOM family below, which is the same idea on a part that fits |
| **PZ-K7325T-SOM (XC7K325T), ~$379** | openXC7 **supports 325T** and ships working `xc7k325t-picosoc-nextpnr` / `xc7k325t-blinky-nextpnr` examples on this exact die; LiteX has `qmtech_kintex7_devboard.py` with a yosys+nextpnr option | **a full tile at 68% LUT / 32% DSP** | **the open full-tile target.** 2 GB 64-bit DDR3 and 16 GTX pairs on the module |
| **PZ-K7410T-SOM (XC7K410T), same footprint** | **410T is NOT in openXC7's supported list** (70T, 160T, 325T, 420T, 480T). The adjacent 420T *is*, so adding it is plausible work rather than new science - but it is unproven | **a full tile at 54% LUT / 17% DSP**, leaving 46% for the sequencer; two *lean* tiles would be 78% | the headroom part, reachable without redesigning the carrier |
| **PZ-K7325T-KFB / K7410T-KFB carrier, ~$499** | as the SOM it carries | PCIe, dual SFP, HDMI, SATA, DDR4 | turns either SOM into an actual card rather than a dev board |
| Alchitry Au V2 (XC7A35T-2, $150) | openXC7 on prjxray's reference part - the most mature open target there is | the quarter tile as already built: 64-bit beats, 2x fp32 + 1x fp64, ~20k LUT estimated against 20,800 - tight, and the first thing to measure. fp256 remains physically impossible at any width | **the conformance node**: cheapest object that attests the contract; no transceivers (FTG256) but none needed - FT2232 USB at 8 MB/s replays vector sets in seconds, so an Au farm is a powered USB hub, no carrier required |
| ECP5-85F (ULX3S etc.) | Yosys+nextpnr, most mature | fp32 bank + engine at reduced width | fallback nano-tile if boards resurface (scarce as of 2026-08) |
| **Artix-7 200T** (Nexys Video, ALINX AX7A200) | openXC7 | a full tile at 89% LUT / 35% DSP - no LUT-fallback multipliers needed, contrary to the earlier note | the smallest part that takes a full-width tile |
| **Kintex-7 325T - QMTech core board, ~$100** | openXC7 supports Kintex7 **325/420/480T**, with working `xc7k325t-picosoc-nextpnr` and `xc7k325t-blinky-nextpnr` examples on this exact part; LiteX ships `qmtech_kintex7_devboard.py` with a yosys+nextpnr toolchain option | **a full tile at 59% LUT / 31% DSP** - room left for the sequencer's register file and deposit buffer (routed 2026-09-07 in the `board` configuration: 47.0% LUT, 56 DSP - but the QMTech board is the -1 grade and runs this tile near 77 MHz where a -2 closes 100) | **the open full-tile target.** Same price class as the Au, twice the Arty's density, and the flow is already demonstrated on the part |
| Kintex-7 480T (surplus) | openXC7 | **two full tiles**: 40% LUT, 14% DSP | the open multi-tile option - see the scale-out note below |
| Zynq-7045 (ZC706) | openXC7 covers Zynq7; a fully open Zynq-7000 flow was presented at FOSDEM 2025 | a full tile at 55% LUT / 29% DSP | viable but the PS is complexity this design does not need |
| ~~Tang Mega 138K (GW5A)~~ | ~~Apicula~~ | **ruled out 2026-08-30**: Apicula does not support the GW5A family (YosysHQ/apicula#204), so the part has no open flow regardless of its LUT count | revisit only if GW5A support lands |

**Kintex-7 is the correction that matters here.** The table above used
to consider only Artix-7, ECP5 and Gowin, and concluded the open story
was necessarily a reduced-width one. openXC7 covers Kintex-7 as well,
which puts a full tile on a board costing a few hundred dollars -
a better open target than the Arty on every axis except maturity, since
prjxray's most-travelled ground is Artix and the Kintex support is
newer.

**Why the PZ SOM family replaces the Pt plan** (2026-08-30). The Pt was
chosen as a module that could be bundled x4 behind a carrier, with
GTPs for a deterministic module ring - the scale-out doctrine's whole
mechanism. That plan was built on the belief that a Pt held a full
tile. It does not; it holds 46% of one. The PZ modules keep every
property the Pt was picked for and fix the one that was wrong:

  - **a full tile fits**, with room (68% on the 325T, 54% on the 410T);
  - **16 GTX pairs**, so PCIe and the module ring are both reachable -
    the Arty has no transceivers at all and the Au none either;
  - **2 GB of 64-bit DDR3 per module**, which the memory analysis
    below already argues is sufficient for this workload;
  - **one footprint, two dice.** The 325T and the 410T are the same
    SOM, so the carrier is designed once. That is what makes the
    toolchain risk tolerable: bring up on the 325T, which openXC7
    supports today, and move to the 410T later if the extra 50k LUT is
    wanted - without touching the board.
  - **a PCIe carrier exists** (~$499), so the open path ends at a card
    rather than a dev board on a bench.

The residual risk is named rather than buried: **the 410T is not in
openXC7's device list.** Buying into the family is safe because the
325T is; buying *the 410T specifically* on the assumption that the
open flow will reach it is not, until someone checks.

**Read every percentage in this table as optimistic**, for two reasons
that stack.

They compare against UltraScale+ measurements, and 7-series carry
structure is worse for exactly this arithmetic - 21 CARRY8 per fp256
adder path becomes 42 CARRY4. The K325T's 68% has margin to absorb
that; the K410T's 54% has a great deal.

**And the DSP assumption, checked (2026-08-31): it holds.** Every row
credits the design with 266 hard DSPs carrying the significand
multipliers, and an earlier version of this paragraph held that up as
the single unverified question deciding whether the open full-tile
story is real, quoting a reported `Clocked DSP48E1s are currently
unsupported` error with `yosys -nodsp` as the documented workaround.
That error is history, not the current state: it was the 2020
placeholder in gatecat's preliminary DSP support (what the 2022-era
LiteX reports were hitting, enjoy-digital/litex#1372), and the openXC7
fork deleted it on 2023-03-07 when it implemented real DSP48E1 FASM
generation, cascades included (openXC7/nextpnr-xilinx 24113d1 and the
commits that follow it). As of the released toolchain (nextpnr-xilinx
0.9.3, 2026-08-18) the whole chain is present: `synth_xilinx` infers
`$mul` into DSP48E1 *by default* for xc7 and `-nodsp` is how you turn
it off - neither openXC7's demo flow nor LiteX's yosys+nextpnr backend
passes it any more - the packer places clocked and cascaded DSP48E1,
the FASM writer emits the full register configuration, the fork's
README states "DSP48E1 (cascading works)", and prjxray's Kintex-7
database carries the DSP48 segbits (register and constant-pin bits
verified present), so the bitstream side exists for every part in this
table. Direct instantiation goes through the same packer as inference -
openXC7's own primitive-tests drive a raw clocked DSP48E1 - so a
primitive-shim wrapper remains available as a structural control over
the decomposition, not as an escape hatch: the caveat below hits both
paths identically.

Two consequences for the table. **Count openXC7 DSPs in 18x18, not
25x18:** Yosys splits wide multiplies into 18x18 partials to ride the
PCOUT->PCIN cascade, so an openXC7 tile should run near the schoolbook
ceil(P/17)^2 ladder - call it 390-400 DSPs against Vivado's 262-267,
un-measured - which raises every DSP percentage here by ~1.5x and
flips no verdict (the 325T goes 32% -> ~47%; the 100T was already over
on both axes). **And one correctness bug is open, not a missing
subsystem** (openXC7/nextpnr-xilinx#159, opened 2026-08-20, unmerged
as of this check): DSP48E1 control pins reachable only by tile
constant bits - INMODE0-4, ALUMODE2/3, OPMODE6 - never get those bits
emitted, so on silicon they can read back complemented, INMODE[1]=1
gates the multiplier's A operand to zero, and an inferred multiply
returns garbage. Demonstrated with vectors on Zynq-7010 hardware, with
a hardware-validated fix - #159 is the pull request carrying it, not an
issue, which this paragraph first said it was; the maintainer could
not reproduce it on Spartan-7 and put a standing serial-verified DSP
board test into demo-projects CI (`dsp-test-arty-s7`, 2026-08-26), and
the openXC7 regression suite carries the case expected-red until the
fix lands. Registered-DSP paths are also still invisible to timing
analysis (combinational-only modeling, merged 2026-08-01) - a threat
to reported fmax, never to bits. So multipliers land in DSP48E1 on
every 7-series row and the LUTs-for-multipliers disaster scenario is
off the table, but bit-correct DSP results through the released
toolchain are one still-open fix away (openXC7/nextpnr-xilinx#159,
unmerged as of 2026-09-05 and again on 2026-09-22 - docs/PLATFORMS.md), and the bring-up check is the
one this repo always runs anyway: the conformance vectors, which would
catch a complemented INMODE in the first multiply.

The Pt's serialized-multiplier note is a real design option, not a
consolation: a multi-cycle 237-bit significand multiply built for
open flows produces identical bits by contract - determinism makes
"slower but exact" an honorable configuration.

### Verified execution modes (multi-module redundancy)

Bit-determinism makes cross-device redundancy trivial where it is
normally a numerical-policy nightmare: compare is memcmp, any
mismatch is a hardware fault by definition, and bit-reproducible
retry auto-classifies faults (vanishes = transient/SEU; repeats =
persistent -> attribute against a third module and quarantine).
Planned modes, cheapest first:

1. **Host-library lockstep** - `run_redundant(devices, policy)` with
   pair-retry (1/2 throughput) and quorum (1/4) policies; works
   across ANY engines: two CUs on one card, card vs card, silicon vs
   golden model on sampled elements. No RTL.
2. **Build-diversity pairing** - one Vivado-built + one
   openXC7-built module in lockstep cross-checks the toolchains'
   place-and-route continuously (dissimilar redundancy, flight-
   control style), courtesy of the two-toolchain infrastructure.
3. **Carrier-ring voting** (quad carrier) - modules exchange result
   hashes over the spare-GTP neighbor ring and vote before readback;
   verified mode then costs one PCIe transfer, not four.

Boundary, stated plainly: redundancy guards the SILICON (SEUs,
non-ECC DRAM flips, marginal timing, toolchain miscompiles under
diversity) and can never catch a DESIGN bug - all modules agree on a
wrong answer with perfect confidence. Logic correctness remains the
golden model and conformance vectors' jurisdiction.

### The scale-out doctrine (open path to 4-8 tiles)

No open toolchain reaches 4-8-tile monolithic silicon (prjuray is
immature; big Lattice is closed) - so the open machine scales OUT: a
backplane of open-flow modules (quad-Pt carriers; or used SQRL
Acorn/NiteFury A200T M.2 modules - PCIe-native, LiteX-supported,
mining surplus) joined by the deterministic module ring.

**Two tiles, though, are now monolithic and open** (revised
2026-08-30). This paragraph used to say openXC7 topped out around
134k LUTs, which was the largest Artix-7; openXC7 also covers
Kintex-7 through the 480T at 298,600 LUTs.

**Corrected 2026-08-31: the "two tiles fit in 40%" in the previous
version of this paragraph was wrong by about 2x, and it is the number
the board plan was being made against.** 40% of a 480T is roughly ONE
tile. Against the measured tile - 121,158 LUT in shell, or 115,903 /
110,822 out of context with the shared normaliser off / on:

| part | LUT | two full tiles |
|---|---|---|
| XC7K325T | 203,800 | **109 - 119%, does not fit** |
| XC7K410T | 254,200 | 87 - 95%, not routable in practice |
| XC7K480T | 298,600 | **74 - 81%, tight but real** |

DSP is not the constraint anywhere: two tiles is 524 of the 480T's
1,920, 27%.

So the open ladder is one comfortable tile on a ~$100 K325T (now 54%
of it, down from 68% after the 2026-08-30/31 area work, and 47.0%
routed in the `board` configuration on 2026-09-07 - at about 77 MHz on
that board's -1 grade, 100 MHz on a -2, and about 119 MHz on a -2 once
the leading-zero cone was cut into its own stage later that day:
120 MHz misses by 0.078 ns and the wall is the engine's control chain,
not the datapath - docs/ARCHITECTURE.md; the tree since, with the
integer multiply added that evening, routed at 53.8% and about 82 MHz
on the -2 until that multiply was registered on 2026-09-23, which
closes 100 MHz again at +0.411 ns - docs/VALIDATION.md), two tiles on a **480T** and
not on the 325T or 410T, and the ring above that.
Reaching two full tiles on a 325T would need ~92,000 LUT each after a
platform budget; sharing both shift paths projects to ~96,000, and
7-series carry structure makes these UltraScale+ figures optimistic
rather than pessimistic. It is not reachable by sharing alone. The A200T is
also no longer openXC7's biggest part, and the M.2 modules are worth
keeping for their PCIe rather than their density. The contract's index-fixed
reduction ordering makes scale-out coherence-free by construction:
the ring IS the "Coordinated" in CFT. The pragmatic monolithic
alternative stays vendor-flow: used Alveo U200/U250 (VU9P: 8+ tiles,
64GB DDR4 - fine per the memory analysis) are covered by the SAME
Alveo-tier license and the same XRT flow as the U50C. Watch prjuray
and Apicula for the open ceiling moving.

**The chiplet flagpole (napkin study, 2026-08-29).** The scale-out
doctrine terminates in ASIC chiplets on the same carrier/ring
architecture the FPGA modules prototype. On 130nm open PDKs (IHP
SG13G2 open shuttles; Sky130-class): full tile ~1M gates ~15-25mm2
(just over an MPW slot); the serialized-multiplier variant ~6-10mm2 -
shuttle-sized. Realistic 50-150 MHz pipelined. Cost tiers: prototype
shuttles ~free-$10k; one mask set ~$100-150k NRE -> ~$100-150/part at
1k; ~$4-6/part at volume. No SerDes/DDR PHY at 130nm open -> hybrid
carrier by construction: chiplets on parallel source-synchronous
neighbor links (the ring, in copper), an FPGA module (the Pt) as
per-carrier hub for host/DRAM, SO-DIMM-style sockets for form-factor
scaling. The project's golden-model + vectors + cocotb stack is
already tapeout-grade DV scaffolding - normally the expensive missing
piece.

**Commercial-node endgame (if demand proves out):** a 130nm-proven
design retargets to modern nodes as a routine design-services
engagement (~\$300k-1M physical implementation; RTL + DV carry over
whole) - 28nm is the sweet spot (~15x density, ~1 GHz, licensed
SerDes/DDR PHYs so chiplets grow their own host links; ~\$1-2M masks;
sub-\$2/tile at volume; roughly 100-1000x per die over 130nm).
Openness survives the closed fab because determinism converts trust
from structural to behavioral: RTL/netlists/DV/vectors stay
published, and every commercial part is continuously ATTESTED against
the open ladder (golden model, FPGA tiles, 130nm reference silicon) -
the OpenTitan posture with a stronger proof story. The founding
two-tier doctrine, one level down: the open chip is the reference
standard; the fast chip must prove itself identical.

Sizing basis: measured 6-LUT costs x ~1.8-2 for 4-LUT fabrics; the
fp256 unit's ~196 18x18 multiplies exceed ECP5-85F's 156 DSPs, which
is why the full tile needs the bigger parts.

## After card day: the third tier (plan, 2026-09-05)

docs/PLATFORMS.md surveyed every board and platform that could carry
this tile and found the field narrow for an ecosystem reason rather
than a silicon one: a tile as built needs five things at once - a die
of about 123k LUT, memory bandwidth for a 256-bit beat every cycle, a
PCIe path with a DMA engine and a driver, a toolchain that can build
for that board, and a price - and outside the used Alveo market no
candidate has all five, because the shelled, maintained, affordable
accelerator card was a product of the 2017-2020 cloud-FPGA wave and
the wave has receded. Card day went well - 2026-09-08, the design is
validated on silicon - and the question that remains is reach. This plan buys reach by
dropping an assumption under three of the five requirements rather
than any requirement itself: that a tile has to be a full-width
datapath on a bus. The contract is about bits; throughput is a product
tier.

**Drop the width, not the format.** The fp256 rung is about a third of
the tile's LUTs and half its DSPs (the rung-subset ladder above:
80,393 through fp128 against 115,903 for the full tile, before
sharing), because a 237-bit significand means a 237x237 multiplier
beside a wide aligner and normaliser. The multiplier is already built
as 24-bit chunk columns; iterating those columns over N passes instead
of laying them out side by side divides the multiplier by about N and
costs fp256 throughput only. The results do not change, because
latency and rate are nowhere in the contract, and the proof method
exists: FUSE_NORM, FUSE_ALIGN and FUSE_MUL were each shown
bit-identical to the unshared design by the same cocotb targets and
the formal gate. Every tile stays fp256-capable, so the homogeneity
rule holds, and a tile fits the parts the survey priced at a hundred
dollars and the Artix-200T openXC7 already targets.

**Drop the bus, not the host.** The PCIe requirement is what ties every
candidate to a vendor's shell and runtime and keeps Windows out. A
tile behind Ethernet - a deterministic frame protocol over an open MAC
such as LiteEth, and a `backend_remote` in libcft beside `backend_xrt`
- needs no XDMA, no XRT and no driver on any operating system, and the
same backend serves the Alveo from a Linux box to every client on the
LAN, the darkroom's render machines included.

**Drop the bandwidth, because the sequencer already did.** Both of the
above cost bandwidth, and that is acceptable for exactly the reason the
sequencer was built: the workloads that matter are program-heavy. A
positive is hundreds of instructions per sample against a few words
of I/O (docs/ATLAS.md), and so were four of the five benchmark tools
(docs/BENCHMARKS.md). Elementwise streaming is what needs HBM, and
that remains the Alveo's job.

**Kept**: the open toolchain as the goal, because the point is a tile
no vendor can discontinue; and price, because a larger proprietary
card buys reach from one vendor rather than independence.

What this produces is a third tier between the software library and
the Alveo: **open tiles that emit identical bits, slower, on
anything**, scaled by the ring doctrine of this file rather than by die
size. The steps, in order, each with the gate that says it is done:

1. **`backend_remote` and the frame protocol.** Software only.
   **Done 2026-09-06** (docs/REMOTE.md): `cft_open("cft://host:port")`,
   `host/tools/cft-serve.c`, and only the device-touching calls on the
   wire. The gate was met on three routes - 168 sets and 1,223,635
   cases matching local, on loopback, and with a Windows client against
   a Linux server in the `cft2204` distro - and every workload chain is
   the same over a socket. The Windows answer of docs/PLATFORMS.md
   section 6 came with it, and the cost table says what the backend is
   for: a composed operation is one frame on the program route where
   the chunk route is twenty-one, so this is a path for programs and
   not for per-element traffic. A `remote` stage runs in the quick
   budget.
2. **The hundred-dollar Kintex-7 and the openXC7 DSP experiment.** A
   purchase and a census: the conformance vectors through an
   openXC7-built fp32 lane, which is the one instrument that catches a
   complemented DSP48E1 control pin (nextpnr-xilinx#159, a pull request,
   open as of 2026-09-05 and still on 2026-09-22). Nothing open proceeds
   on that flow until this is green.
   The routed runs of 2026-09-07 add a speed-grade clause to the
   purchase: the -1 QMTech board runs this tile near 77 MHz and a -2
   K325T closes 100 MHz (docs/VALIDATION.md), so the flow test can use
   the cheap board and the tile that runs should not. (The integer
   multiply added after those runs cost the -2 its 100 MHz - about 82
   MHz - until it was registered on 2026-09-23: +0.411 ns at 100 MHz
   again, docs/VALIDATION.md.)
3. **The multi-cycle fp256 variant** behind a build parameter.
   **Done 2026-09-06** (`MUL_PASSES`, docs/ARCHITECTURE.md's "The
   multi-cycle rung"), and it did not do what this step assumed it
   would. Bit identity holds by construction and by gate - 13
   multi-cycle targets and 31 tests at ten passes, the shipping suite
   re-run at 21 and 60, a dropped-carry control that fails 6 of 7 - and
   fp32 never slows down. But on the U50 part it cuts DSPs by 79% and
   LUTs by 6.4%, because the tile's LUTs are the aligner and the
   normaliser and its multiplier is DSPs: the sharing doctrine above,
   arriving from the other side. **The two levers had to be measured
   together to matter**, and on 7-series fabric they are: with the
   fused ladders on as well, a full fp256-capable tile synthesises at
   99,287 LUT and 56 DSP on Artix-7 class fabric, which is 49% of a
   Kintex-7 325T and 74% of an Artix-7 200T where a single-pass tile's
   262 DSPs alone would have been 31% and 35% of those parts' DSP
   columns and 119% of the Zynq-7020 those cells were run on. The
   trade is in the clock, and the real parts are kinder than the
   stand-in was: on a Kintex-7 325T at its -2 grade the tile is 48.5%
   of the device with 9.698 ns of implied path against a 100 MHz ask,
   about 103 MHz, where the Zynq-7020's -1 fabric had suggested 58;
   an Artix-7 200T holds it at 73.5% and about 57 MHz - and the routed
   run a day later beat the synthesis estimate on the -2 K325T:
   **95,695 LUT, 47.0% of the part, +0.096 ns at 100 MHz** (on that
   day's tree; the integer multiply added the same evening made it
   53.8% and about 82 MHz until it was registered on 2026-09-23 - 53.3%
   and +0.411 ns at 100 MHz, docs/VALIDATION.md). So step 4's
   board is reachable at a real clock, the pass count is what stops a DSP-poor part refusing
   outright, and the ladders remain the LUT lever. **The formal proof
   of the pass accumulation closed on 2026-09-07**, which this step
   said it had not: split into a fold lemma, an operand lemma and a
   column lemma so that no task asks a solver to compare two
   multipliers, `mulexact.sby` proves exactness at the REAL 24-bit
   chunk for all seven `(P, COLS)` geometries `cft_lanes` can build,
   and `mulpass_real.sby` re-proves the whole claim as one unfactored
   property at four of them. Twenty of the gate's thirty tasks are that
   proof. What stays parked, with its reason in `formal/run.sh`, is the
   narrowed-chunk `mulpass.sby`, `mulpass_real.sby`'s other five tasks
   and `imul.sby` - none of which returns inside a wall bound.
4. **An Ethernet-attached tile** on the Arty A7-100T or the K325T: the
   first tile with no vendor runtime anywhere in its path. Gate: the
   census, on an open flow, from a client that does not know which
   backend it is talking to. This is where the difficulty is, because
   an open flow has to place a real datapath and close timing with no
   vendor tool to fall back on.
5. **The ring**, once there are two of them, on the doctrine already
   written here.

Steps 1 and 3 landed on 2026-09-06, the day after the plan was written;
step 2 is a purchase; step 4 is the hard one and is the reason the
others came first. What step 4 now waits on is a board and an open
flow, not a smaller tile.

## What a real workload asked for (status, 2026-09-10)

The first application built on libcft that is somebody else's algorithm
rather than this project's own is REBOUND's IAS15 integrator, ported so
that every floating-point operation is a `cft.h` call and run on the
read-ahead quad. It is a fifteenth-order adaptive N-body integrator and
it wants things the library does not have.

**Eight, and this list said three until 2026-09-12 and six until
2026-09-14.** The requester's own statement is
`cft-rebound/docs/HARDWARE.md`, which its ROADMAP.md:305-307 names as
the place the asks live; the three that were missing here are the
gather, the lane mask and the scalar broadcast. A list that is the input
to "what next" is worth exactly its completeness, and an incomplete one
sent a round of work somewhere else first.

The first three are in the order the measurements rank them - which is
not the order they were guessed in - and asks 4 to 6 carry the
requester's own ranking.

**1. A device-side scatter. This is the expensive one.** *BUILT
2026-09-15 as one mechanism with ask 4 - docs/ROUND2.md, parcel P1,
on main at 5c0c655 and 6457cee: the requester's scatter is a gather by
a static table followed by a fixed-order fold, so an input block
fetched through an index table (R16, ABI 0.14's `idx_*` tables) is
both asks. The cost is one round trip a gathered element - the read
side keeps one burst in flight - about four cycles an element on the
model's memory; `host/tools/gathertime.py` measures it on a card day
at the gravity shape, and that number goes here when it exists. On the card (2026-09-15, the round-2 single tile, docs/VALIDATION.md "card day, second half"): 310-340 ns a gathered element at every format - 64 bodies fp64 335 ns, 128 bodies fp64 / fp32 / fp128 320 / 310 / 338 ns; at 128 bodies one run 15.6 / 15.1 / 16.5 ms against the 127 dense calls it replaces at 26.7 / 24.7 / 24.9 ms, x1.71 / x1.64 / x1.51 with the 127 host gathers removed as well. The requester's shape also found the library's buffer capacities page-unsafe above ~300 lanes (d40ad23), which every test at 64 lanes had missed.*

The integrator computes gravity over particle PAIRS and then scatters
each pair's contribution back onto its two particles. Issued through
the current API that is N-1 vector adds of width 3N per force
evaluation - at 64 bodies, 63 separate calls of 192 elements.

Profiled on the card against the same run on the software backend:

      share of wall clock in the scatter    software      card
      8 bodies                                  3.6%     20.9%
      32 bodies                                 6.3%     42.2%
      64 bodies                                 6.7%     36.0%

Six percent on a CPU charging per element, forty on a tile charging per
call, for identical arithmetic. Removing it - the same work as one
device-side scatter rather than sixty-three calls - projects that
workload from 1.99x a core to about 3.1x, which is worth more than
every other optimisation tried on it combined. The projection assumes
the device-side operation is free, which it will not be, so treat it as
an upper bound.

The general statement is in docs/INTEGRATION.md, "When your own gather
is the wall": a caller whose access pattern is irregular hits a wall
that has nothing to do with the bus and can hit it at one tile.

**2. `scratch_in` / `scratch_out` that bind `cft_alloc` buffers. DONE,
2026-09-12.**

The sequencer's scratch block was staged on every run. It is exactly
where an integrator's per-step state lives - the b, g and e coefficient
arrays - and that state is read and rewritten every substep of every
corrector pass without the host needing to see it.

The blocks now bind as the deposit window has since ABI 0.11, and the
reason they can is that they are the same shape: `n * count`
format-width elements, lane-major, dense, growing with `n`. They had
been excluded as "not operand-shaped", which was wrong and which the
same function's own sizing comment already contradicted. No public ABI
change: the caller passes an ordinary pointer and `buf_find` recognises
it.

Measured on the card (the read-ahead single tile, all four formats):
deposits and the scratch-out block identical between a staged run and a
resident one, and the second of two runs on an unchanged window served
from the device copy with no new staging. The negative control - the two
bindings removed - fails all four assertions.

Two defects found in the building of it, both on the card and neither by
inspection. `ROLE_ARG` was a `constexpr int[4]` indexed by role, so a
new role read past it and handed `group_id()` a garbage argument id. And
the staging guard for an unbound block was evaluated AFTER the fallback
that fills `ob[]`, so the staged path silently stopped being filled -
which nothing covered, because the software gates do not use XRT and the
residency leg allocates every buffer with `cft_alloc`. There is a leg
for it now (`compare_program_staged`).

**3. A `CFT_MAX` reduction. DONE, 2026-09-12, as `CFT_MAXALL` (31).**

The corrector's convergence test is a maximum over every coordinate,
and with no device-side maximum it was a host loop of width-one calls -
about 2*3N of them per pass, 13 to 19 percent of all library calls.

But measured, removing the test entirely is worth only **4 to 9 percent
of wall clock on the card and nothing at all on software**. It was
proposed as the explanation for that workload's performance ceiling and
is not; the scatter is. Kept because the discipline of the project is
that a wrong hypothesis with a number beats a right one without, and
because it correctly ranked these three.

It is **composed**, not hardware, everywhere but the XRT backend on a
CAPS2[8] tile, where ask 7 below made opcode 31 a streaming maximum (ABI
0.13, 2026-09-14): `ceil(log2 n)` elementwise `CFT_MAX` passes on the
tile, which is the same door `CFT_SUMSQ` and `CFT_SUMABS` came through.
Two things made that the right answer rather than the cheap one. A tile
without CAPS2[8] handed opcode 31 as a reduction decodes it as
ELEMENTWISE - `cfg_is_reduce` was `(cfg_op == 8'd24)` until ABI 0.13 -
and writes `n` elements where the caller sized one, so the opcode must
never reach such a tile. And 754-2019 `maximum` is exactly associative and
commutative including its flags, so the composition's bits ARE the bits
a hardware maxall would return: it works on all four staged pairs today
with no new silicon, and forecloses nothing.

What it cost elsewhere, because an opcode assignment is never local: the
published census moved **1,071,635 -> 1,068,915**. Opcode 31 was one of
the three unassigned codes whose defined answer the elementwise sets
score, and an assigned opcode is not a reserved one - so its 4,000 cases
left and 1,280 maxall reduction cases arrived. This is the FIFTH
assignment to shed a member of that list (24, 26, 28, 30 before it) and
the first to shrink the census, because IMUL is elementwise and simply
renamed its cases where a reduction has none to rename. Docs that RECORD
a past run still say 1,071,635 and are correct to - that run replayed
that many.

**4. A device-side gather.** *BUILT 2026-09-15 with ask 1, above:
docs/ROUND2.md, parcel P1; ABI 0.14's `idx_*` tables. For an
ELEMENTWISE call, parcel P2 (5901932): `cft_elem_args.idx_*` is a
three-instruction program over the same mechanism on a tile, the
gather then the dense path on the software backend, a client-side
gather over remote.*
Steps 2 and 3 of that integrator's force
evaluation need a lane to read another lane's result, and the prototype's
host does it. The asks are a device-side index-table copy, or a
program-model change letting a lane read a neighbour's deposit
(`cft-rebound/docs/HARDWARE.md:236-239`). The sequencer's scratch cannot
serve it: lane *i*'s slot is reachable by lane *i* alone, which is what
keeps P2 true of the scratch as it is of the deposit buffer.

**5. A per-run lane mask in `cft_run_args`.** *BUILT 2026-09-15 as
docs/ROUND2.md's parcel P3, on main at 69f3df2 - and its value
statement corrected by the parcel's own measurement. The plan priced
it at up to two percent of a step for removing idle lanes' compute and
bytes; the compute is not there to remove, because the sequencer
issues per BEAT and the active bit decides what is written, not what
is computed (a lane that drops out at SETACT has cost its block the
same since revision 1). Measured (`make seqcycles`, docs/SEQUENCER.md
R17): half-masked costs what all-masked costs, dense plus one
single-beat read a block - four cycles at every format on the model's
memory, one HBM round trip a block on the card; fp32 512 lanes 1,189
-> 1,205 cycles over four blocks. What the mask buys is the BYTES (a
masked lane's outputs are the caller's), the FLAGS (it contributes
none) and the EARLY EXIT (a block whose every lane is masked leaves
its loops at the first test). Buying the compute means skipping a beat
with no active lane in the issue pipe and a beat nobody reads in the
stream loads - R14/R15 and R10, a revision-7 item in the debts list
below. The mask's logic: +690 cells over the maskless `cft_seq` after
a full yosys pass (+4,019 before its block slice was rewritten as a
select; the shape, not the size, was the cost). The requester's item 4
gets its tile-side answer from this: zero, so their ensemble
measurement prices the host side alone. On the card: x1.013 of the unmasked run at 384 lanes (six blocks at fp64), the same at fp32 and fp128 - one beat read a block, as measured on the model. And the card's first verdict on the mask was a HOST defect that no bench could see: a staged deposit window's device copy held the previous run's output, so "a masked lane's slot keeps what the caller put there" needs the caller's bytes uploaded before a masked launch (be1ac1f, db085ab; the scratch-out block too, with a third device-test leg).*
A host-supplied bitmap the
engine honours, so an idle lane costs neither a beat nor a byte. The
prototype masks a member that has left the corrector by a byte snapshot
and restore on the host; on a tile that is a `SETACT` mask, which the
sequencer has, but the masked lanes still compute and their state still
crosses the bus in the scratch block. The waste is measured:
`pc_lane_efficiency` 0.77 to 0.92 at binary64
(`cft-rebound/docs/HARDWARE.md:303-314`).

**6. A scalar-broadcast operand for `cft_run`. DONE, 2026-09-12, as
`cft_run_ex` with `cft_elem_args.scalar_mask` (ABI 0.12, CAPS2[7]) -
and not marked here until 2026-09-15**, which is how it reached a
round's deferred list three days after it shipped. Stated as the
smallest of the six and worth 300 staged vectors a step: about 300 of
the ~350 vectors an ensemble carries are broadcast constants, and
their width was bus traffic rather than device memory
(`cft-rebound/docs/HARDWARE.md:353-358`). The requester's own document
records it as "delivered and unadopted"; the adoption is theirs.

**What the same exercise found the library does NOT need.** Nothing
about difficulty: a problem with close encounters, whose adaptive step
collapses over three orders of magnitude and whose corrector needs 45
percent more passes, moves the card-versus-CPU ratio by 0.01. Harder
arithmetic buys more calls at the same rate, not slower calls, so it
scales both sides identically. The lever is vector width and only
vector width.

**7. A per-system reduction - and it is not `CFT_MAXALL` (2026-09-14).**
A seventh, from a later section of the same document
(`cft-rebound/docs/HARDWARE.md:526-536`), after the easy asks of its
BITSTREAM.md list were closed. The corrector's convergence test is
`pc_error` (`cft-rebound/src/ias15_cft.c:923`): at pass n = 7, per
system s over its L = 3N coordinates, the maximum of |tmp/at| in
INDIVIDUAL mode or max|tmp| / max|at| in every other mode - over the
NORMAL values only, from +0 (REBOUND zeroes the estimate each pass, so a
system with no normal coordinate reports +0), with a system that has
already left the corrector given 1/1 so that it raises nothing. Today
the host reads 3N x E deposits a pass and loops. ABI 0.12's `CFT_MAXALL`
is IEEE `maximum` over the whole array: one result, NaN-propagating,
subnormals and infinities counted. It expresses neither property, and
the requester says so themselves ("needs thought rather than a
substitution").

*What the tile can already do, and what it cannot.* The normal-only
mask is elementwise: |x| is `abs`; normal is `MIN_NORMAL <= |x| < +inf`,
two compares whose results are exactly 1.0 or +0.0; `select`
(d = c != 0 ? a : b) folds them and zeroes everything else. Five
ordinary instructions, all of them legal inside the sequencer program
the corrector already is; no `class` opcode exists on the tile and none
is needed. The mask exists as a program since the same afternoon -
`programs/normalabs-<fmt>.cfta`, `seqprogs.normal_abs_program`, seven
instructions read off the encoding with integer ops so that a
signaling NaN raises nothing, held to softfloat's class over every
class in both signs - and a maximum from +0 over its output is
pc_error's maximum over the normal values exactly. What does not exist
is the reduction PER SEGMENT. The
engine's accumulator folds one stream to one value; the sequencer's
lanes cannot read across lanes; a maximum over one system's L
coordinates - a block of L consecutive lanes - is a cross-lane
operation neither can do. E separate `cft_reduce` calls express it at E
round trips: at E = 1,000 that is about 35 ms a pass against the ~0.2 ms
the deposit read-back costs now. Not a route.

*The routes, priced.*

- (A) Leave it on the host and remove the test instead: the recorded
  corrector schedule replays a known pass count, bit for bit; their doc
  prices it at 13-19% of calls. Zero library work, and their decision.
- (B) `cft_reduce_seg(dev, op, fmt, rnd, a, b, n, seg, d, flags, bus)`:
  n/seg results, `d[s]` DEFINED as `cft_reduce(op, a + s*seg, ..., seg)`
  - the same tree on each slice, so the software backend is exact by
  definition and gains nothing new. The engine gets a MODE-carried
  segment length; the accumulator restarts and deposits every `seg`
  elements; the sequencer is untouched. RTL: `cft_reduce_acc`,
  `cft_engine_stream`, a CSR field and a CAPS bit; golden `reduce.py`;
  libcft, nine bindings, the corpus. Until the RTL lands the device
  backend REFUSES it by name rather than looping E calls - a caller must
  never pay 35 ms believing it fast. Segmented `maxall` after the
  five-op mask is then `pc_error` in both modes exactly, +0 identity
  included (a masked element is +0, and maximum(+0, +0) is +0).
- (C) A cross-lane block reduce as a sequencer instruction, one value
  deposited per block of `seg` lanes. The whole test on-chip, resident,
  no host between passes. Larger: a new instruction class, a tree
  across lane slices, P2's deposit addressing extended to per-block
  results, and the golden `seq.py` model. Worth it only if (B)'s one
  round trip a pass is still the wall once the resident corrector
  lands, which their own "measurement that should come first" says
  nobody knows yet.

*Recommendation: (B), API first.* One entry across the ABI whose
software semantics are a restatement of what exists, and a mask that
costs no ABI at all. It is also nine bindings and a MODE field, so it is
a decision rather than a chore, and the requester's next measurement
(which of per-call latency, staged bytes and the host's gather
dominates) is the input it wants.

*Built, 2026-09-14, as (B) and a little more* (ABI 0.13, VERSION
0x900): `cft_reduce_seg` across the C ABI, the software backend (the
definition, slice by slice), the XRT backend (one run behind CAPS2[8],
whole segments across tiles, a refusal by name without the bit), the
remote frame, the Node calculator and the WebAssembly module, the
Arduino vendor copy; the RTL - a SEG/NRES register pair, the engine's
accumulator restarting at every boundary and packing its results into
beats, and opcode 31 as a streaming maximum, so `cft_reduce(CFT_MAXALL)`
is one pass on such a tile; the model's `freduce_seg`; and the benches
(docs/HOSTAPI.md, "Reductions per segment"). What the card says about
the corrector's test - one run of `seg = L` over `E * L` resident
coordinates against the host loop it replaces - is the measurement the
image carrying it makes, and the one their doc asked for first. Made
on the round-2 image (2026-09-15, with P4's beat-wide accumulator):
fp64, E = 1,000 segments of L = 192 - `sum` 2,351 us in one call
against 91,108 us in a thousand (a Python fold of the same values
6,142 us), `maxall` 2,412 us; fp128 3,863 us against 86,042; fp32
1,739 us against 84,410; at E = 64 the flush dominates, 220 us against
5,808. The software backend's one call at fp64 E = 1,000: 69,983 us.
(Re-measured on 2026-09-18, once the XRT reduction paths had stopped
uploading two operand-sized buffers of zeros a call: fp64 `sum` 1,860
us in one call against 64,026 us in a thousand, `maxall` 1,848 us; on
four tiles 994 and 980 us.)

**8. Correct rounding of divide and square root ON the card
(2026-09-14).** Their measurement (`cft-rebound/docs/HARDWARE.md:604-612`):
at 256 bodies and binary128, `cft_div` and `cft_sqrt` are 59% of a card
step at **1.6 us an element** against 4.3 ns for an FMA on the same
tile, and their order for the card is "cut the call count, then fix the
divide, then residency". The composed route is why: `cft_div` is host
prep on the operand bits (`seqprogs.div_prep`: specials, subnormal
scaling by 2^p, centring, the exponent difference), ONE program run
(`programs/div-<fmt>.cfta`: seed, Newton, the truncating Markstein
finish, two restore passes, three deposits), and host finish
(`div_finish`: guard and sticky off the deposits, `round_pack`). Per
element that is a staged pass, a deposit read-back and two host loops;
the seed-and-Newton program alone is fast and gives different bits,
which the bit-for-bit record cannot use.

*The ask is the prep and the finish on the chip, so the whole divide is
one program and the bits are the contract's.* The ISA already has what
they need: integer ops on the encoding (`iand/ior/ixor/iadd/isub`),
shifts by a REGISTER amount (`ishl/ishr` read A and B), `icmplt`,
`select` for branchless specials, `setact` for lane masks, a rounding
attribute on every arithmetic instruction, and exact scaling by 2^p
through the FMA for the subnormal cases. `round_pack` is the part that
earns care - overflow, underflow, a subnormal result's variable shift
and five modes - and the mode is per instruction rather than per run,
so either five images a format or the mode as a bank constant steering
`select`s. Verification is the harness that exists: `programs/check.py`
runs each image through `seq.py`'s executor against `sf.div`/`sf.sqrt`
across the hard families, and byte equality with `seqprogs` holds the
text to the model. libcft's `cft_div`/`cft_sqrt` keep their signatures
and pick the one-program route when CAPS says the sequencer with the
integer group is present; the software backend is unchanged and remains
the definition. Estimated a few days of modelling against the executor;
no RTL, no ABI.

*Done the same afternoon (2026-09-14), model and library.*
`python/cft_golden/divfull.py`: the whole divide in 210-216 instructions
a format and the whole square root in 186-195, prep and `round_pack`
in integer instructions, two deposits a lane (result, flags), BANK_EXT
with the mode as the bank's last five words. Held to `softfloat.div`
and `softfloat.sqrt` bits AND flags - every special pairing per lane,
the subnormal boundary where tininess is decided, the overflow boundary
in every attribute, test_sequences' pool, the hard families, random
stress: `test_divfull.py`, 38 tests, and 16,720 + 6,300 checker cases
plus 80,000 random pairs, zero mismatches. Two defects on the way, both
caught by the matrix before anything shipped: SELECT tests its
condition's MAGNITUDE, so a bare sign bit read as false and every
directed-mode negative quotient rounded the wrong way (the sign is a
0/1 word now); and nothing else. libcft carries the images generated
from the model (`python/gen_divfull.py` -> `host/src/divfull_images.h`,
gated in `generated`) and `cft_div`/`cft_sqrt` take them first on any
program-capable device, falling back by UNSUPPORTED to the older
program route and then the chunk route; `divsqrt_check.py` passes on
all three (29,124 cases each), and a sabotaged bank word makes the
whole-program route fail while the forced old route still passes,
which is what proves the route ran. `programs/divfull-*.cfta` and
`sqrtfull-*.cfta` are the same images as text with their own rows.
*Measured on the card an hour later, and the premise was wrong.* The
f128 image, binary128, n = 768, medians: the older program route 1.70
us an element - cft-rebound's number, reproduced - and the whole
program 2.33 us. Slower. Taking a program call apart on the same image
(`cft_program_run` with resident operands, so staging is out of it):

    fp128, 8192 lanes                       per lane   per beat
    halt only, no deposit                   0.175 us   350 ns   (47 cycles)
    one IAND, one deposit                   0.224 us
    one IAND, four deposits                 0.329 us
    twenty IANDs, one deposit               0.382 us
    fp64, halt only                         0.108 us   431 ns
    fp32, halt only                         0.068 us   545 ns
    cft_run MUL, resident, same lanes       0.011 us    22 ns

Three costs, all in the sequencer and none of them the host:

- **a fixed cost PER LANE**, 0.07 / 0.11 / 0.18 us at fp32 / 64 / 128
  for a program that does nothing but halt - the per-lane deposit
  COUNT write and the lane bookkeeping, element-sized, so a beat of
  eight fp32 lanes costs 73 cycles before an instruction runs;
- **~40 ns per deposit per lane**, element-sized writes at P2's
  lane-major addresses rather than beats;
- **~2.2 cycles per beat per instruction** (16.7 ns a beat, every
  format): a 16-beat block drains the 16-deep pipe between dependent
  instructions, so each instruction costs beats + latency.

Against these the 167 instructions the whole program adds cost 1.1 ms
at 384 beats, and the host prep and finish they replaced cost about
0.3 us an element. So `cft_div` keeps the older route by default and
the whole program is opt-in (`CFT_DIVSQRT_FULL=1`); what it buys is
the contract's bits INSIDE a resident program where the alternative is
a round trip, not a faster call. The images, the model, the tests and
the library path stay - they are correct and proven - but the ask's
number moves only when the RTL does: deposit and count writes
coalesced into beats (or a deposit-major layout, which is a change to
P2's contract), and a second lane block in flight so an instruction
costs beats rather than beats plus latency. Both are RTL work with a
memory bill, and both would move every program cft-rebound runs, the
resident corrector included - which makes them the next measurement
to price, not this route.

*Priced and built the same evening* (docs/SEQUENCER.md, revision 5;
0843b62 and the commit after it). The per-lane fixed cost was the
register-file wipe - 512 cycles a block, sixteen a lane at fp128 - and
it is gone (a valid bit per entry); the streams load only when read; the
deposit and count drains run an element and a beat a cycle; and
instructions overlap, the next issuing while the last retires, a
dependent one a beat behind the beat it needs. In the unit bench's cycle
probe (`make seqcycles`, model RAM) a block that only halts went from
621 to 37 cycles at fp128, one IAND and one deposit from 823 to 177, and
an instruction from 38 cycles to 16 - its beats, the next instruction
fetched under its issue and addressed from the cycle after its last
address - or 20 when it reads the one before, the data dependence
through the register file. What the card says is in docs/VALIDATION.md
under the image that carries it; the whole program above was 2.3 us an
element at binary128 with the instruction cost at 38 cycles, and 210
instructions at 16 to 18 is a different number: the R14 image measured
it at 1.25 us an element, the older route at 1.92 (docs/VALIDATION.md,
the same evening) - the older route's figure taken under load; idle, on
the seq6 image, it is 1.01 against the whole program's 1.185 at fp128,
and it stays the default.

### Library debts the round's verifiers found (2026-09-15)

Each is a number or a sentence from a verifier's report, none a wrong
bit; recorded here so the next round starts from them rather than
rediscovering them.

- **A program run is not split across tiles today.** `cftx_program_run`
  uses `D.tiles[0]` and never calls `cft_plan_slices` (the slicing is
  `cftx_run`'s), so P3's per-tile mask repack always starts at bit 0
  and a multi-tile image runs a program on one tile. The scale-out
  doctrine above assumes otherwise for elementwise work; for programs
  it is a sentence that does not exist yet. (V3.) Measured from outside
  on 2026-09-17: atlas-engine's programs ran on the quad at the
  single's rate to the hundredth. The sentence now exists as a plan -
  "Programs across tiles: a partitioner and a scheduler", below.
  **Done 2026-09-25** (4ecaf24, docs/VALIDATION.md): the plan's step 2
  cuts a program's lanes across every tile, and each tile's mask is
  repacked from its own slice's first lane.
- **Control codes do not join the instruction overlap** - a revision-7
  item beside beat skipping. R12's rule is that every control code
  which reads the register file waits for the queue of in-flight
  results to empty, and atlas-engine priced it on the card
  (2026-09-17): arithmetic 0.98 ns an instruction a lane, a scratch
  store or load 3.9, an indexed one 4.0, a `SETACT` 4.0 - four cycles a
  beat for every control code, whatever it touches, against one for
  arithmetic. The rule is conservative: a control code need only wait
  for a queued result that writes what it READS (R13's hazard test
  already names that set for ALU instructions), and a store whose
  source is settled could issue under the overlap as a read does.
  What it buys is the spilling workload: about two fifths of
  `throughput`'s instruction time, and one `SETACT` a trip in every
  loop with an early exit. The before-side is their five probes
  (`probes/insn-cost/` in the handoff) and docs/BENCHMARKS.md's table.
- **Beat skipping for masked lanes** is a revision-7 item: the sequencer
  issues per beat and the active bit decides what is written, so the
  lane mask saves bytes, flags and the early exit and no compute
  (P3's table in docs/SEQUENCER.md R17: dense plus four cycles and one
  read a block, all-masked equal to half-masked). Buying the compute
  means skipping a beat with no active lane in the issue pipe (R14/R15)
  and a beat nobody reads in the stream loads (R10); P3's numbers are
  the before-side.
- **`ensure_capacity` sizes all four operand BOs to the largest unbound
  source** (V1): memory, not correctness; a caller with one large
  indexed source and three small streams pays for four large buffers.
  Sharper on the card (2026-09-16, the saturation runs): it allocates
  the tile's own buffer for a role that is BOUND to a resident copy in
  the same 256 MB channel, so a resident operand of half a channel
  (16M fp64) is refused on a single tile for want of a buffer the run
  will never use ("failed to allocate userptr bo: Operation not
  permitted"). The quad hides it by slicing.
- **Reductions on the card run far below the engine, and four tiles'
  reductions do not overlap** (2026-09-16, the saturation runs): one
  tile reduces resident memory at 33 to 62 M beats a second (a third
  to a half of the 107 M it moves on elementwise work, and far from
  the 1.42 cycles a beat P4's accumulator measured on the model), and
  four tiles reducing at once run at about 13 M beats a second each -
  no more in total than one tile alone - while four elementwise runs
  overlap perfectly. Candidates, in the order to instrument: the
  reduction path's launch, wait and result-sync ordering in
  `cftx_reduce` / `cftx_reduce_seg` (a wait or sync between launches
  serialises exactly so), then the tile's reduction read side, which
  never got the read-ahead. The next card day's first item.
  **FOUND, 2026-09-18, and it was neither candidate**
  (docs/VALIDATION.md, "the reductions' missing rate"): both paths
  zero-fill and UPLOAD full-size `b` and `c` buffers on every call,
  because the engine streams all three operands and the buffers must be
  real - but nothing needs their contents, which a poisoned run proved
  on both images. It is twice the operand's bytes over PCIe a call,
  serial across tiles, and it was the whole signature: with the upload
  skipped in a scratch build one tile reduces at the engine's 100 M
  beats a second and four tiles at 3.8 times that. **FIXED the same
  day on Logan's word** (`reduce_unread` in `backend_xrt.cpp`: the
  buffers are allocated and never written; `CFT_XRT_REDUCE_BC=poison`
  and `=zero` keep the proof and the old behaviour one variable away,
  and `device-test` re-runs its reductions under `poison` on every XRT
  device). What is still open is the twin: the
  elementwise path has the same shape - an operand the opcode does not
  read is zero-filled and uploaded at full size every call, a resident
  `add`'s unread `b` included - which is NOT yet measured or proven
  safe; it wants the same poison test before anything is skipped.
- **Several dense refusals set no `cft_last_error` sentence** (a bad
  format, attribute or reduction opcode; `d` NULL) while
  `cft_last_error()` is sticky, so a caller can read the previous
  failure's message after them (V2); the round's own refusals all
  speak, which trains a caller to trust the string. The program-run
  path's two early returns had the same shape and were given
  sentences at the round's end.
- **The mask's area** (V3): `mask_blk_fn`'s one-hot beat slice
  elaborated to a priority chain worth +59% of `cft_seq`'s cells after
  a full yosys pass; rewritten as a select before the image was built,
  with the before and after in docs/VALIDATION.md's P3 entry.
- **Two host defects the card found on 2026-09-15**, neither a
  verifier's, both paid the same night. Under a lane mask a STAGED
  output window came back holding the previous run's output - the tile
  strobes a masked lane off, and the device copy was never the
  caller's, because an output is nothing the host had ever uploaded
  (be1ac1f, db085ab: the deposit window, counts and scratch-out block
  go to the device before a masked launch). And buffer-object
  capacities above ~300 lanes corrupted the heap: the runtime moves
  memory in pages behind a capacity the library sized in beats
  (d40ad23: capacities are whole pages). Each names a gap the next
  round starts from - no host in the suite has a device copy with a
  previous run in it (the benches start empty, the C executor writes
  in place), and every test ran at 64 lanes until the requester's own
  shape did not. docs/VALIDATION.md's card-day entry has the three
  instruments that told a host defect from a tile defect.
- **Two more the card found on 2026-09-17, for a workload from outside
  this project**, fixed on 2026-09-18 (docs/VALIDATION.md): the XRT
  backend reduced a program run's STATUS to bit 4, so revision 4's
  range report never reached a caller on a card; and with no lane mask
  the mask buffer was one page while the fill wrote a bit a lane, so a
  program run past 32,768 lanes overran it and corrupted the heap with
  every deposit right. Both name the same gap as the two above, from
  the other end: every sequencer leg of `device-test` ran at most 200
  lanes, and none read STATUS back after an index past the depth. Both
  legs exist now. What is still owed is the general form - a program
  leg at every capacity boundary the backend has (a page of mask bits,
  a page of counts, an HBM channel), not only the one that was hit.
- **The program-run wait is one minute by default and a timed-out
  handle is finished** (`CFT_TIMEOUT_MS`, capped at twenty minutes).
  atlas-engine's heaviest program is 3.3 ms a lane, so 65,536 lanes is
  three and a half minutes on one tile. After a timeout the tile may
  still be running and nothing tells the host when it stops, so the
  next run on it waits blind. A caller can split its lanes today, and
  did, with every result matching; what is owed is a completion the
  host can see after a timeout, and a per-tile rather than per-handle
  notion of "finished" - both of which the scheduler below needs
  anyway. **Worse than blind, measured 2026-09-25** (docs/VALIDATION.md):
  when a run is abandoned on a tile - a timeout, or a process that ends
  mid-run - XRT aborts the command (ERT's `abort_sync`) while the tile
  runs on, and until the image is reloaded later runs on that tile, in
  ANY process, can be reported complete early: rule30 at 1,001 lanes
  came back in 0.38 s, every lane wrong, rc 0. The library now refuses
  those by name - the completion witness (bc2f3d5): a tile must read
  idle in CTRL before a start and again after XRT's completion - and
  names the cure, a reload. Logan's word the same day: the host witness
  now; a side-effect-free witness in the RTL (a run/done counter, a
  start that arrives while busy flagged rather than dropped) folded
  into step 4's one program-model revision; `CFT_ERR_BUSY` and per-tile
  failure with the plan's step 3.
- **atlas-engine's program set is not a verify stage yet; one of its
  photographs is** (`photograph`, 2026-09-18). The photograph was the
  cheap one to vendor - the input is the sample index and the expected
  side is four hashes, 305 KB with its print - and it is the stronger
  claim, a GPU's bytes rather than ours. `mand` is the natural second
  case, because it is the one with a loop that exits early by `SETACT`
  (P3, the invisible early exit, against an outside reference); it is
  two passes of about 140 s on one core. The SET is still a decision:
  138 cases and 17 MB, whose expected deposits were agreed by libcft,
  the golden model, the assembler, the runner and the pinned GLSL
  interpreted at binary32, replaying in under two minutes on a card and
  about a quarter of an hour on one core. Vendoring it is a choice, not
  a chore: the alternative is a stage that fetches the set by its
  SHA256SUMS from atlas-engine's tree when it is present and is skipped
  by name when it is not.
- **The Node module exports no projection for four feature bits**
  (`SCRATCH_STRICT`, `SCALAR`, `INDEXED`, `LANE_MASK`), so the package
  holds them to `cft.h` by test rather than to the module by `audit()`
  (2026-09-18). At the next module rebuild they become four
  `cftw_seq_feat_*` exports and join the seven that are audited.

### Programs across tiles: a partitioner and a scheduler (plan of record, 2026-09-18)

Logan's word, 2026-09-18: when this work begins it takes the proper
approach - a partitioner and a scheduler - rather than a loop over
tiles inside `cftx_program_run`. This section is what that means, what
decides whether a cut pays, and the order. **Step 2 was built on
2026-09-25** (backend_xrt.cpp's `run_job`, 4ecaf24 - rebuilt as this plan
asks after a first cut, 617b753, put a loop over tiles inside
`cftx_program_run`; docs/VALIDATION.md); the rest is not.

*Note of 2026-10-21 (the lead). Four statements in this section are as
of 2026-09-18 and are left as written on that date. The step-6 plan
below lists three of them as superseded and owed a restatement (the
256-slot lane, the pre-R18 cut prices, the +0.040 ns quad); the census
of known limits (2026-10-21, KL-277) adds the fourth:*
- *"256 private scratch slots" a lane: since then 2,048 on revision
  7's U50, and on revision 8's 4,096 for the single and the quad and
  8,192 for the deep single (docs/LANGUAGE.md, `scratch-capacity`);*
- *"about 4 ns a control code": the price before R18; docs/SEQUENCER.md
  prices each code since revision 7 (its section "R12. Instructions
  overlap": "R18 below prices each");*
- *"a quad that closed at +0.040 ns with 80% of the part's LUTs": round
  2's. Revision 7's q135b closed at +0.003 ns (docs/VALIDATION.md,
  2026-09-30, the steps 5 and 6 round: "Revision 7's quad, q135b") with
  82.66% of the LUTs (its routed report, quoted in the 2026-10-02 entry,
  "step 6 begins"), and revision 8's rev8q closed at +0.048 ns (the
  2026-10-06 entry, "step 6's closing records, part two");*
- *"a program takes tile 0", one of "three ad-hoc policies": the state
  before step 2. Step 2 itself was built on 2026-09-25, as the paragraph
  above says (`run_job`).*

*The step-6 plan's list also names this plan's partitioner in
`asm.py`. Whether a partitioner is built, and where, was put to Logan
on 2026-10-21 as two of the census's design questions (KL-446, this
plan's steps 3 to 5; KL-447, the partitioner), open when this note
was written.*

**What a program is, for this purpose.** One instruction stream
executed over a block of lanes at once - 128 lanes at fp32, 16 at
fp256 - and the blocks in sequence, on one tile. It is already
parallel; it is confined. On a four-tile image three tiles idle while
it runs. There are three ways to use them, and they are one mechanism
seen at three grains:

| grain | what is cut | edges between the pieces |
|---|---|---|
| **lanes** | the same image over disjoint lane ranges, one range a tile | none |
| **runs** | different programs, or different runs of one, on different tiles at once | none |
| **the program** | one program's dataflow graph into sub-programs, placed on different tiles | the values live across the cut |

**Why the contract already allows all three.** docs/SEQUENCER.md's
promise is "same bits, on one tile or four", and what a partition
leans on is already stated there: a lane has thirty-two private
registers and 256 private scratch slots and no path to another lane;
deposition is addressed by lane index, never by arrival (P2); and the
early exit is invisible (P3), so a lane's deposit count cannot depend
on which lanes share its block. Flags and STATUS are sticky ORs,
which are associative, so they recombine in any order. For a cut
through the program the argument is the partitioner's to make: the
pieces must be dataflow-equivalent to the whole, and the whole is the
definition, so the oracle is free - the golden model runs the task
graph and must equal the uncut program bit for bit.

**The scheduler** owns tile assignment for every kind of run. Today
there are three ad-hoc policies - elementwise work is sliced across
every tile, a reduction cuts its tree across a power of two of them, a
program takes tile 0 - each with its own launch-and-wait code, and one
of the three looked as if it did not overlap its launches until the
reductions debt above was found and fixed (two uploads of zeros a
call). One scheduler replaces them:

- a **task** is a sub-image, a lane range, its operands and its
  outputs; a **job** is a graph of tasks; a synchronous call is a job
  submitted and waited for, so nothing a caller has today changes;
- **asynchronous submit and wait** in the API (the next ABI step), with
  an optional tile affinity, which is what lets a caller with many
  different programs - atlas-engine has sixty-nine - keep four tiles
  busy without the library guessing;
- **placement follows the data**: a resident buffer is a device copy
  per tile and role, and it comes in two flavours the scheduler must
  tell apart - SLICED (each tile holds its window; what `cft_alloc`
  gives elementwise work today) and REPLICATED (each tile holds the
  whole; what a gathered source, an image and a bank need, because a
  table may index anywhere and a tile cannot read another tile's
  channel);
- **any placement, the same bits.** The scheduler may choose any
  placement and any order, so the gate is placement invariance: the
  program analogue of `device-test`'s `compare_partitioned`, fuzzing the
  cut points and the tile order and requiring identical deposits,
  counts, flags and STATUS, plus atlas-engine's program set
  byte-identical on the single and the quad;
- **failure is per tile**: a fault or a timeout on one tile fails the
  job and leaves the other tiles usable, where today a timeout
  finishes the handle.

**The partitioner** lives where the program's structure is known, in
`python/cft_golden/asm.py`, and emits a task graph of sub-images and
the carriers between them. What it has to get right:

- **the lane cut** needs no analysis: every lane-major operand - the
  three streams, the deposit window, the counts, both scratch blocks,
  an index table's rows - slices by lane range, cut at block boundaries
  so a tile sees the blocks it would have seen; the image, the bank and
  a gathered SOURCE replicate; the lane mask repacks from a bit offset,
  which `cft_mask_repack` has done since round 2 for exactly this day;
- **independent components** - sub-graphs of the dataflow with no value
  in common - are the cheap cut through a program, legal when the
  deposit order can be rebuilt statically: a lane's deposit address is
  its own count, so a cut that leaves deposits on both sides needs a
  static map from each piece's k-th deposit to the whole's j-th, which
  exists only when no deposit sits under a data-dependent exit;
- **a pipeline cut** at a point outside every loop hands the live set
  across it, and the carrier already exists: a resumable program's
  scratch-out block is the next run's scratch-in block
  (`CFT_PROG_FLAG_SCRATCH_IO`, R5). What does NOT exist is the active
  set as an output - a stage that ends with lanes switched off by
  `SETACT` must start the next stage with those lanes off, which is a
  lane mask (R17) the host can only build if the run tells it which
  lanes are live. An indexed scratch access is a may-alias of the whole
  scratch and is a barrier to any cut through the scratch;
- **the cost model** decides, from measured prices rather than belief:
  0.98 ns an arithmetic instruction a lane and about 4 ns a control
  code (above); a hand-off through the host at what a staged call
  costs, about a fifth of a millisecond plus the bytes at the staged
  path's 2 to 3 GB/s; a launch's fixed cost from the saturation runs.
  On today's images every edge crosses the host, so a cut through a
  program pays only when both sides are milliseconds long - the lane
  cut and the run cut have no edges and pay from the first millisecond.

**What would make program cuts cheap is a link configuration, not
RTL.** `hw/link_quad.cfg` gives each of a tile's four ports its own HBM
bank, which is why four tiles are exactly four times one on elementwise
work and also why no tile can read another's output. Mapping tile k's
`d` port and tile k+1's `a` port onto one bank makes a hand-off a
buffer bound to two kernels' arguments - no copy, no host - at the
price of those two ports sharing a bank's bandwidth, and of routing
pressure on a quad that closed at +0.040 ns with 80% of the part's
LUTs. It is a build experiment with a measurable answer, and it comes
last.

**The order.**

1. *Instrument the launches.* The reductions that do not overlap are
   the same machinery; find that first, because a scheduler built on a
   launch path that serialises by accident inherits it. (Found the same
   day: the launches overlap; the time was two uploads of zeros a call.
   What the scheduler inherits is the lesson - an operand nobody reads
   costs a transfer unless the staging knows it is unread.)
2. *The scheduler core inside the library, with the lane cut as its
   first strategy for programs.* Host only: no RTL, no bitstream, no
   change to the conformance profile. Gate: placement invariance, the
   program set on both images, and close to four times on any run
   longer than a few milliseconds - `threebody` at 65,536 lanes is
   three and a half minutes on one tile. **Built 2026-09-25**: on the
   round-2 pair, device-test's matrix under fuzzed tile orders and lane
   cuts with a planted one-lane slip going red; the program set 140 of
   140 on both images and on fuzzed cuts; a 65,536-lane fp256 Lorenz-63
   run 3.94 times as fast on four tiles as on one, byte for byte the
   same. What it does not do is step 3's: a tile a run was abandoned on
   is refused by name, not worked around.
3. *Asynchronous submit, wait and affinity in the API*, and per-tile
   failure. The run cut falls out of it.
4. *The partitioner in `asm.py`*: the dataflow graph, the legality
   rules above, the static deposit map, the cost model; independent
   components first, loop-free pipeline cuts second, with the golden
   model running every task graph against the uncut program.
5. *The shared-bank link configuration*, measured, and zero-copy edges
   if it closes.

Per-tile speed multiplies all of it: revision 7's two items above - a
control code joining the overlap, a masked beat skipped - make each
tile faster, and the tile count then multiplies that.

### What a side project asks of step 4's revision (2026-09-28)

Logan passed these on from a side project on 2026-09-28, most
important first. What each ask is for, and what it costs, are that
project's estimates, not measurements made here. Step 4 of the
controlled-divergence work order is ONE program-model revision:
revision 7's two items plus only the asks this project has measured.
So each ask below is recorded to be measured before it joins, with
what this tree already says beside it.

**1. Control codes join the instruction overlap** - revision 7's
first item ("Library debts", above). For: the biggest measured lever,
Lorenz-96's scratch share; Taylor recurrences are scratch-bound on
today's pricing too. Here: Lorenz-96's body is 692 scratch accesses
in 1,452 instructions and 82% of its time on the card, a scratch
access about five arithmetic instructions (the census,
docs/VALIDATION.md, controlled divergence steps 0 and 1a).

**2. Deeper scratch: `SCRATCH_D` 1,024 at least, 2,048 preferred.**
For: a Taylor engine at useful orders - about 260 slots for small
kinetics at order 64, about 2,000 for five bodies at order 30.
Cost, theirs: a build parameter, 0.5 to 1 MiB a tile of the U50's
roughly 22 MB of UltraRAM. Here:
- Lorenz-96 already uses 200 of 256 (5 x N at N = 40,
  `programs/gen_odes.py`).
- docs/SEQUENCER.md's scratch = SCRATCH_D x LATENCY x 32 bytes gives
  128 KiB a tile today, 512 KiB at 1,024 and 1 MiB at 2,048.
- It is NOT only a capacity. `LDX`/`STX` reduce `rb` modulo
  `SCRATCH_D`, so a deeper tile computes different answers for a
  program that wraps (docs/SEQUENCER.md). A deeper scratch is a
  program-model change, the golden model's with it.

**3. Auto-stepping scratch addresses** - post-increment and
post-decrement on `LDX`/`STX`. For: a Taylor coefficient is a Cauchy
product, the sum of a_j b_(n-j), two indexed reads walking in
opposite directions. Today that is about 2 loads, 1 FMA and 2 integer
adds a term; with this and ask 1, about 3 slots. Cost, theirs: a
small address-generation change. Here: an instruction-set change,
defined in the golden model first.

**4. An exact-residual add** - TwoSum, the rounding error of a + b as
its own opcode. For: compensated stepping in 2 instructions instead
of 4, and double-word arithmetic on the tile (fp256 pairs give about
470 bits, enough for the 600-bit-class reference runs to happen on
the card - quoted as given: 470 is fewer than 600, verifier-V10).
Cost, theirs: the adder has the exact sum before rounding.
Here, the project's own caution stands. 754-2019's augmentedAddition
rounds ties toward zero, an attribute the tile's five do not include,
and this library computes it on the host that way
(`host/src/augmented.c`). A round-to-nearest TwoSum differs from it at
ties, so the golden model must define which one the opcode is before
any RTL does.

**5. Per-lane sticky flags** - invalid and overflow, delivered with
each lane's outputs. For: in a design sweep, dropping the one variant
that diverged instead of rerunning the batch. Cost, theirs: moderate.
Here: FLAGS is the OR over the whole run, and over the tiles that ran
it.

**6. Beat skipping** - revision 7's second item ("Library debts",
above). For: divergent ensembles - adaptive steps, event lanes, Newton
lanes. It matters less for fixed-step Taylor or extrapolation.

For a later revision, once the compiler exists and has a census of
its own (the project's list, unranked):
- **Cross-lane rotate and an in-block reduction**, for "lane =
  component" in coupled systems instead of "lane = whole system":
  - N-body with bodies across lanes, GRAPE-style (ten bodies at order
    30 is about 6,000 values a system, so lane = system does not
    scale);
  - series-connected cells summing their voltages for a shared string
    current;
  - Lorenz-96's ring living in lanes instead of scratch.
- **A fused dual-read multiply-add over scratch**: the whole
  Cauchy-product term as one instruction.
- **For step 7 (SDEs), two small integer additions.** A rotate opcode
  makes Threefry-style generators about twice as cheap (add-rotate-xor
  is possible today), and IMULHI enables Philox. This tree has `IMUL`
  (opcode 30, CAPS[28], since 2026-09-07) and no IMULHI.
- **A broadcast input that advances with the loop counter**, for
  time-varying forcing. The project thinks it probably unnecessary
  while a segment per hour stays cheap: 104k segments at about 35 us
  each is about 4 s a 25-year run. Quoted as given: 25 years of hourly
  segments is about 219,000 (verifier-V10).

**The program limits: Logan's direction (2026-09-28).** They have
needed raising several times. When step 4 comes, size them as large as
the U50 allows, and keep each a build parameter like the others, so
the card can use resources an open-core build cannot reach. Read
against docs/SEQUENCER.md ("A tile also has four capacities the
contract does not fix"), that asks different things of the four:
- `MAXD` (deposit slots a lane) and `IMEM_D` (instructions) are pure
  capacities: a larger build runs a smaller build's programs to the
  same answers. Raise them, measuring the UltraRAM, block RAM and
  timing each step costs on the U50 build at its clock. `IMEM_D` is
  published as a log2 in `CAPS[23:20]`, whose four bits stop at 2^15;
  past that is a CAPS change.
- `KMEM_D` (constants) is a capacity only as far as an instruction can
  address. Revision 3's nine index bits reach 512. A tenth bit for each
  of three indices needs three bits the encoding does not give it:
  `imm[31]` is the word's one reserved bit, and under `kx` a constant
  operand's own register field is unread and must be zero (verifier-C4),
  but taking a bit from either changes what every loader and assembler
  reads. A deeper bank is an instruction-format change either way.
- `SCRATCH_D` is not a pure capacity for an ordinary image: `LDX`/`STX`
  reduce their index modulo it (ask 2), so a deeper tile computes other
  answers. Revision 4's `SCRATCH_STRICT` (docs/SEQUENCER.md, R8) already
  does most of what a per-build depth needs: in a strict image an index
  at or past the depth is suppressed and raises `STATUS[5]` rather than
  wrapping, so a strict run that raises no `STATUS[5]` computes the same
  on any tile deep enough for it. What a deeper build still needs is on
  the model's side, not the instruction format's:
  - the golden model's depth, fixed at 256 in `seq.py`, made a
    parameter;
  - a certificate that records the depth its run had, since a strict
    run clean at 2,048 slots is flagged at 256;
  - the service's rule: strict images only, and a run that reports
    `STATUS[5]` refused.
- Certificates notice. Version 1's `h-slots` limit of 512 is the golden
  model's `seq.KADDR_KX`, and python/tests/test_cert.py holds 511 read
  and 512 refused, so a deeper bank turns that test red instead of
  changing the format silently (verifier-C2).

### Segments, certificates and the audit tool (plan of record, 2026-09-28)

Step 2 of the controlled-divergence work order. A service that sells
deterministic runs has to hand over, with the bits, a statement anyone
can check: what ran, on what, from what, and how accurate it is. It
also needs an audit tool that checks that statement by re-running what
it says on an implementation the service does not control. This
section is the plan; nothing in it exists yet unless it says so.
Verifier-C1 reviewed the first draft against the tree (twenty
findings), then re-checked the second (six more gaps and six notes).
This is the draft after both, amended where the work that followed
decided or measured otherwise (each amendment says so).

**What exists (2026-09-28).** Steps 1 to 3, below, exist:
- step 1: docs/CERTIFICATES.md is version 1's specification, and
  python/cft_golden/cert.py its golden implementation, held by
  python/tests/test_cert.py (parcel P1 and its follow-up P1b, verified
  by verifier-C2);
- step 2: `cft_build_id()` and `cft_get_image_id()` at ABI 0.15
  (docs/HOSTAPI.md, "Identity at ABI 0.15"; parcel P2, verified by
  verifier-C3, and measured on the card);
- step 3: `cft-segrun`, the segment runner, writing certificates held
  byte for byte to the golden writer's on the software backend, through
  a loopback server and on the card's tiles, where the golden audit
  accepts them (docs/CERTIFICATES.md, "The segment runner"; parcel P3,
  verified by verifier-C6). It writes no accuracy entries yet; that is
  step 5.
The round's ledger is Data/runs/2026-09-28-cert-round/. Where the page
and this plan differ, the page is the format.

**What a certificate says.** "These bits came from this program, these
inputs and these parameters; any conforming implementation reproduces
them from the same inputs; the producer says it ran them on this
library build and this device image; and their accuracy is this, of
this kind."

**What an audit proves, and what it does not.**
- It proves the RESULT of every segment it re-runs: each ends on its
  certified end state, from its certified start state, with the program
  and bank it was handed being the ones certified.
  - A full audit re-runs every segment.
  - A sampled audit of k of S segments misses f wrong ones with
    probability C(S-f, k) / C(S, k), and says so beside its verdict.
- It re-derives each accuracy value as the stated function of certified
  runs. It does not prove that an estimate is a good one.
- It does not prove the producer's identity claims. The library build
  and the device image are recorded so the run can be reproduced, not
  checked by the audit.
- For a certificate made on libcft's software backend, only the golden
  auditor is an independent implementation. libcft made it.

**Decided (Logan, 2026-09-28).**
- The certificate is designed so that a signature can be added later,
  and it is not signed now.
- It carries accuracy beside identity: the method's own error estimate
  and conserved-quantity drift, beside the model, program and input
  hashes. This is a side project's ask, passed on by Logan: "these
  bits, reproducible, method error <= X".
- Privacy is the owner's choice, certificate by certificate, and the
  certificate says which it is. A KEYED certificate hashes its states
  and streams with the owner's salt (below). An OPEN one hashes them
  with plain SHA-256 under the same domain tags, has no salt and no
  commitment, and anyone who holds the states can audit it.

**The lead's rules for accuracy.** Each accuracy field names its kind:
- a **bound** is proved - a rigorous remainder, or an enclosure such as
  cft-enclose's intervals;
- an **estimate** - a Taylor tail, the difference between two
  extrapolation levels, a step-halving difference;
- a **measurement** - conserved-quantity drift.

How each is carried:
- "Method error <= X" is written only as a bound. An estimate says
  "estimated at X".
- A measured quantity that is polynomial in the state is carried
  exactly, as a rational number. Hénon-Heiles' energy change has 3 in
  its denominator (verifier-C1 measured it on one segment), so neither
  hex nor a finite decimal can write it.
- A quantity that is not polynomial in the state - cft-orbits' energy
  goes through a square root and a division - is carried rounded or
  enclosed, and says which.
- Rounding error is estimated separately. A segment is re-run with the
  same scheme and the same constants, exactly widened, one format
  wider. This separates rounding from the method: a run that derives
  its constants in each format, as cft-orbits' setup does, would be a
  different discrete scheme at a wider format.

**What the tree already has** (the survey of 2026-09-28, read from the
code; the checks are C1's):
- **Segments.** A sequencer program whose whole state enters through
  `scratch_in` and leaves through `scratch_out` is a segment
  (docs/SEQUENCER.md: scratch-out "is what lets a run be resumed by the
  next one").
  - The three ODE programs in `programs/gen_odes.py` are written that
    way. They are RK4 for Lorenz-63 and Lorenz-96 and Stormer-Verlet
    for Hénon-Heiles, at fp64 and fp256.
  - Each program's step count a segment is fixed in its image. The
    step and the parameters arrive in an external bank: every slot that
    carries h - H, H2, H6, or H, H2, MH - is derived from it.
  - Chaining those programs' segments exists only in
    `programs/check.py`'s resume arm. cft-orbits chains its own
    segments on every run.
- **Digests.**
  - `cft_program_digest` is SHA-256 of the image bytes loaded and then
    the bank. A bank-external program has no digest without its bank.
    It has twins in the golden model: `seq.Program.digest` and
    `asm.Image.digest`.
  - `cft_sha256` exposes the hash itself.
  - cft-orbits' record chain is `chain_(i+1) = SHA-256(chain_i ||
    record_i || "\n")`, and its records hold every member's exact state
    at every sample.
- **An independent executor.** The golden model's `seq.run` runs one
  segment from any given state. `programs/check.py` and
  `host/tests/orbits_check.py` already compare it with the library, bit
  for bit, on a few segments.
- **The checkpoint reader is lenient.** cft-orbits' checkpoint requires
  only its magic line and `recbytes`. It ignores unknown keys and the
  `spread`, `bodies`, `dims` and `samples` it writes itself, and a
  missing line goes unnoticed.
- **No identity for a build or a bitstream.**
  - Nothing identifies a BUILD of the library: `cft_abi_version` is
    0.14 and did not move with the 2026-09-25 round's fixes.
  - Nothing identifies a BITSTREAM: `device_version` is the register
    map's VERSION, the same for two builds, and the xclbin's UUID stays
    inside the XRT backend.
  - `cft_caps` holds decoded fields, not the raw CAPS words.
  - `hw/rebuild-2022.sh` writes each image's sha256 and commit to a
    manifest, outside the library.
- **No method-error estimator** exists anywhere in the tree.
- **Exact arithmetic in C has a width that depends on the build.**
  libcft's bigint is 2,048 bits when the build's format ceiling is
  fp256, 576 at fp128 and 288 below (`host/include/cft_config.h`). The
  golden model can compute exactly with Python's fractions.

**The format** (the lead's proposal, revised after C1).
- **Text.** One field a line, in a fixed order the specification lists:
  the checkpoint's style, which an auditor can reimplement from the
  page. A magic line (`cft-certificate 1`), then the body, then `end`.
  - Integers are in decimal.
  - Digests are in hex.
  - An element value is in hex (its bits), with an exact decimal beside
    it where a person reads it.
  - A rational is a hex numerator and a hex denominator, in one
    canonical spelling: reduced, a positive denominator, no leading
    zeros.
  - Exact values have a width limit that is a rule of the format.
    Every writer and reader, the golden model's included, applies it
    under one refusal name, so no two conforming auditors can differ on
    it.
  - A reader refuses by name:
    - any line it does not expect, any line missing, any line out of
      order;
    - any count that disagrees;
    - any exact decimal that disagrees with its hex.
- **Hashes.**
  - The body's hash is SHA-256 over every byte from the magic line to
    `end` and its newline.
  - It is written on a last line, `hash <hex>`, after `end`. It catches
    corruption, not forgery, while nothing is signed.
- **A signature, later, is DETACHED.** It is a separate file that signs
  the body's hash, and it is never inside the certificate. The
  certificate's bytes are then the same signed or not, and a version-1
  reader never meets a signature.
- **Salting**, for a keyed certificate (an open one has none):
  - The owner keeps a salt of exactly 32 random bytes.
  - Every state hash is HMAC-SHA-256 with that salt, under a
    domain-separation tag.
  - The certificate commits to the salt by HMAC(salt, "cft-certificate
    1 salt"), never by a bare SHA-256(salt). HMAC hashes any key longer
    than 64 bytes, so a published SHA-256 of such a key would be the
    key itself (C1 measured it).
  - What this protects: a reader of a published certificate cannot
    confirm a guessed state. It does not hide the flags, the STATUS,
    the accuracy values, or that two states are equal, and it does not
    hide the program: the program's digest is not keyed, and the
    classic banks are committed files.
- **Fields, in order:**
  - **identity:**
    - the certificate's format;
    - the library's build (new): commit, clean-or-dirty, and whether
      untracked files were present. As built, it is `build-id`, the
      string libcft's `cft_build_id()` returns, copied verbatim;
    - the backend and the device: for XRT, the xclbin's sha256 (new),
      the tile count and the raw CAPS words (new). As built, the words
      are CAPS alone below VERSION 0x800 and CAPS then CAPS2 from it,
      as `cft_get_image_id` gives them;
    - through a remote handle, the server's device fields and the
      client's build, since no server build is sent;
    - the program: `cft_program_digest` over the image and the bank,
      and the format;
  - **the run:** lanes, segments, steps a segment, the input streams a,
    b and c hashed with the same key as the states, and the numeric
    parameters the bank does not carry;
  - **the chain:** for each segment, its start and end state hashes,
    its flag word and its STATUS. Segment k's end is segment k+1's
    start;
  - **accuracy:** typed entries, each giving the quantity, its kind,
    the method, the value (exact as a rational, or rounded or enclosed
    and named so), its scope (per lane, or the maximum over lanes) and
    how it was computed;
  - **auxiliary runs:** a half-step run or a wider re-run behind an
    estimate is certified as a run of its own, with its own identity,
    digest and chain, so an auditor samples it like the main run rather
    than re-running all of it.
    - It also carries its relation to the main run: the same image
      digest; a bank that differs only in the named h-slot indices (an
      image keeps no constant names), by exact halving or by exact
      widening; twice the segments for a half-step run; and the same
      start state, exactly widened for a wider run.
    - Amended as built: a wider run cannot have the same image digest,
      since its image is another format's. It is held instead to the
      same instructions one format wider: the same instruction words,
      `max_deposits`, flags, constant count and scratch word, the precision
      code one rung up, and any constants the image carries exactly
      widened (docs/CERTIFICATES.md, "Auxiliary runs").
    - The main run attached as its own half-step run would otherwise
      pass every check with an estimate of 0 (verifier-C1);
  - **the output:** the final state's hash.

**The audit tool.**
- **What it is given:** a certificate, the program image and bank, the
  salt, and the states it needs.
- **What it checks:**
  - the certificate's hash and strict form;
  - the salt it was handed, against the salt commitment;
  - the digests of the program and bank it was handed;
  - the chain's continuity;
  - each auxiliary run's relation to the main run;
  - each accuracy value, re-derived from the certified runs;
  - chosen segments, re-run from their certified start states, each
    ending on its certified end state. The choice is all of them, named
    ones, or a random sample.
- **The sample's seed is chosen by the auditor** after the certificate
  is fixed, never derived from it. A seed the producer could predict
  could be dodged by re-salting until the sample missed a bad segment.
- Every mismatch is a refusal by name.
- **Two auditors,** because an audit needs an implementation the
  service does not control: the golden model (Python) and libcft's
  software backend. They must agree bit for bit on every re-run. Their
  verdicts agree only if the specification fixes the order of the
  checks and the sampling PRNG.
- **Both auditors apply the format's width rule.** An exact value past
  it is refused by name, the same way by each, rather than
  approximated.

**Order of work.** Each step has its own gate, watched failing, and a
verifier.
1. **The specification and the golden model's implementation.** A new
   docs/CERTIFICATES.md, plus in the golden model: encode, strict
   parse, hash, HMAC, chain and audit. The format holds rationals and
   auxiliary runs, with their relation fields and the width rule, from
   the first version. Each negative control must be refused by name:
   - a byte flipped anywhere, including in fields no other check reads;
   - a line dropped, added or moved;
   - a count changed;
   - a salt commitment that does not match;
   - a segment whose end state differs;
   - an auxiliary run whose relation to the main run is false.
   Every control but the byte flip writes a valid `hash` line over its
   defective body, and asserts the NAME of the check it exists for.
   Otherwise the hash check would refuse them all first, and a broken
   strict-form check would pass unseen (verifier-C1).
2. **Identity in libcft.**
   - A build id, generated outside `host/src` (sync.py vendors all of
     `host/src`), rebuilt on every build, and counting untracked files
     (rebuild-2022.sh's lesson). Where no repository is at hand it is
     "unknown", recorded as such.
   - The xclbin's sha256 and the raw CAPS words, from the XRT backend.
   Both are measured on the card.
3. **A segment runner.** A tool that runs a program as consecutive
   segments, carries state through the scratch block, keeps the states
   at each boundary, and writes the certificate. Its differential gate:
   the golden writer, given the same identity fields, salt and INITIAL
   state, computes every segment itself and writes the same bytes, so
   the gate holds arithmetic and state carrying as well as encoding.
   First on the three ODE programs.
4. **The audit tool in C,** beside the golden one. Both run in the gate
   on certificates with planted defects, and their verdicts are held
   equal.
5. **Accuracy.**
   - Hénon-Heiles' energy drift, exact as a rational.
   - A step-halving estimate: the same image, with every slot that
     carries h halved, run for twice as many segments. It is a second
     bank, so a second digest and an auxiliary run. It is scored
     against a converged reference - the scheme at h/2^k, computed at a
     precision below the run format's rounding floor, with that
     precision stated - not against the 300-digit arm, which measures
     rounding only.
   - The rounding estimate: a re-run one format wider with the
     constants widened exactly. It is scored against the 300-digit arm.
     An fp64 run needs fp128 images, which gen_odes does not build
     today. A program image is at most fp256, so a run at fp256 has no
     wider re-run on the tile, and its rounding estimate is refused by
     name there.
6. **cft-orbits' runs.**
   - Its segments are its sample intervals, because its engine's
     segment lengths follow the wall clock while it writes checkpoints.
   - Its records already hold the states.
   - First, runs on the Newton 1/r^3 route: each interval's image is
     certified by digest, and the golden executor can already run those
     images. The default exact route has no image, and the golden model
     has no orbit integrator. Certifying it needs one ported, which is
     not planned here.
   - Flags per interval are new, since its records carry none. Adding
     them changes every record-chain value and the checkpoint's version,
     and must be named so.
7. **Golden certificates** (Logan, 2026-09-29: "add a series of 'Golden
   certificates', programs and their certificates utilized as
   regression tests themselves as well as conformance tests in the
   future"). Built on 2026-09-29, in the round below ("Steps 4 and
   7"): certificates/, and docs/CERTIFICATES.md, "Golden
   certificates".
   - **What it is.** A committed corpus. Each case holds:
     - a program from the library, its bank and an initial state;
     - OPEN hashing, segments and steps;
     - the certificate cft-segrun wrote, and its boundary files' digests.
   - **As regression tests.**
     - The gate makes every case again, with the C tool and with the
       golden writer, and requires the committed bytes.
     - The identity lines name a build and an image, and change with
       them by design. So the writer takes them from the committed
       certificate, and the check holds everything else.
     - Why a corpus is needed: today's gate (segrun_check) holds the two
       writers to each other, so a change that moves both at once, a
       model change among them, passes it. A committed corpus fails it.
   - **As conformance tests.** Another implementation (a library, the
     GPU det library, a tile) makes the corpus's bodies again from the
     same inputs. The corpus says which lines an implementation must
     reproduce and which name it.
   - **Cases across what a device publishes**, the scratch depth first.
     On 2026-09-29 atlas-engine's R8 probes computed other answers on a
     2,048-slot tile than on a 256-slot one. Such a case carries its
     depth, and the set covers both depths.
   - **With the other steps.** It goes with step 4: the C auditor needs
     fixed certificates to audit, and the corpus is those. Accuracy
     entries join when step 5 makes them.

Not in step 2: signing; per-lane flags (a step-4 hardware ask); and a
bound for any method that has no rigorous remainder.


### Steps 4 and 7: the C auditor and golden certificates (plan of record, 2026-09-29)

Logan chose this round on 2026-09-29 ("Go with your recommendation of
the C auditor and golden certificates"), with revision 7's quad still
building. Nothing in it exists yet unless it says so.

**Built, the same night** (docs/VALIDATION.md, 2026-09-30, "the
certificate plan's steps 4 and 7").
- P3's rule is in cert.py. P2's corpus is certificates/, held by
  corpustest in the `programs` stage. P1's cft-audit is in `make -C
  host all`, held by a stage of its own, `audit`, in the gate budget.
- As built, a narrow build names what it lacks by two names of the
  tool's own, `build-width` and `build-format`. The plan named the
  width alone. `build-format` came from verifier-A1's two wrong
  answers, one in each narrow build.
- cft-audit opens every input file before step 1, state files
  included: a file it cannot open is `usage` before any step. The
  golden auditor, which takes no files, names the step at which it
  refuses the certificate, where there is one.
- The corpus's depth cases told 256 from the deeper depths, not 2,048
  from them. The fixes round pinned every depth from 128 to 32,768
  the next day (docs/VALIDATION.md, 2026-09-30, "the fixes round").
- The rest of this section is the plan as written that evening.

**What the tree has.**
- **The golden side.** docs/CERTIFICATES.md is the whole of version 1.
  python/cft_golden/cert.py has the golden reader, writer and audit
  (`cert.audit`, ten steps), held by python/tests/test_cert.py's
  controls.
- **The C writer.** cft-segrun, host/tools/segrun.c, is held byte for
  byte to the golden writer by host/tests/segrun_check.py, in the
  `programs` stage, and by hw/card-segrun.sh on the card.
- **What libcft already offers an auditor:**
  - `cft_open_ex`, a software handle at any depth, for re-runs at the
    certified depth;
  - `cft_program_load` and `cft_program_run_ex`;
  - `cft_sha256`;
  - `cft_convert`, convertFormat, for "exactly widened";
  - `cft_to_decimal_char`, correctly rounded at any digit count, so exact
    with enough digits, for an element's decimal;
  - the 2,048-bit bigint (host/src/bigint.h) the width rule was sized
    for ("The width rule": 2 x 1,023 + 1 bits fit, with one to spare).

**The rule this round adds, inherited from step 2.** An auditor's
memory and time are bounded by what it is HANDED, never by a number a
certificate STATES.
- Until P3's e5af2f1 the golden audit built three +0 streams of the
  certificate's `lanes` before any hash check (`_streams_or_zero`), so
  `lanes 4294967295` committed about 100 GB (verifier-C5).
- Allocating nothing would not be enough. The +0 stream's hash covers
  lanes x width bytes, so a certificate stating 10^12 lanes costs
  terabytes of hashing at step 5 even if it holds none of them.
- The design goes to the lead before either auditor builds it: which
  check bounds `lanes` (and a state's size) by what was handed, where
  it stands in "The order of the checks", and under which name it
  refuses. Both auditors then implement the same rule, in the same
  order, with the same name, and CERTIFICATES.md states it.

**Parcels.**
1. **P1: `cft-audit`, the audit in C** (host/tools/, beside cft-segrun,
   in `make -C host all`). It carries out every step of "The audit", the
   strict reader included, in the page's order, with each refusal's
   name, exit code and location, and the verdict the page describes.
   - Re-runs go through libcft's software backend at the certified
     depth.
   - Exact values go through the default bigint. A narrower build
     refuses a certificate that carries one, as "The width rule" says.
   - Its gate runs `cft-audit` and `cert.audit` on the same inputs and
     requires the same verdict: the name, the code and the location.
     The inputs are every control test_cert.py makes, every certificate
     segrun_check makes, and the golden corpus (P2), in full and sampled
     under a fixed seed.
   - It runs in a runner stage. Stage and budget are proposed to the
     lead first.
   - No ABI change is expected. One needed goes to the lead.
2. **P2: golden certificates, the step-7 corpus.** It gets a directory
   of its own, with a manifest: each case's program (by
   programs/MANIFEST name), bank, initial state, mode, segments, steps,
   runs and depth, the committed certificate, and its boundary states'
   digests.
   - Cases, at least:
     - the three ODE programs, open, with half-step and wider runs;
     - one keyed case, under the page's example salt, which is public
       and so a test salt only;
     - flagstep's flags and STATUS;
     - a revision-8 program, which only the software backend runs;
     - a segment program whose answer depends on the scratch depth,
       certified at 256 and at 2,048. cft-segrun then needs
       `--scratch-depth` (software only, as positive-run has it).
     - Accuracy entries, which only the golden writer makes before
       step 5, on the cases marked so.
   - Its gate: the golden writer remakes every case byte for byte, with
     the identity lines taken from the committed certificate. cft-segrun
     remakes every case it can, byte for byte but for `build-id` and
     the hash line. Both auditors accept every case, in full from the
     initial states.
   - CERTIFICATES.md gains "Golden certificates": what an implementation
     must reproduce (the run blocks and accuracy values) and what names
     the implementation (the identity lines), so the corpus is a
     conformance test for another library or a tile.
3. **P3: the rule in the golden audit.**
   - It proposes the design of the rule above, first, for both auditors.
   - It builds it in cert.py and states it in CERTIFICATES.md.
   - It holds it with controls: a certificate stating 10^12 lanes, and
     2^63 - 1, refused by name within a second, with memory flat.
   - P1 builds the same rule in C, from the approved design.

**How it is held.**
- A verifier for each parcel, and for the lead's own commits.
- Agents run quick tests only: golden unit tests, the gate on the
  desktop, and plants. The desktop is Logan's to use today: one
  container at a time, and `docker ps` first. amd-arc-box holds the quad
  build until it lands. The long runs are the lead's.
- Logan's send-back rule. Anything the hardware or the page cannot do
  is refused by name.

**What it is not.** Step 5's accuracy entries in C, the remote
protocol's CAPS2, a signature, and a card-side auditor. The C auditor
re-runs on libcft, so it is independent of the golden model, and for a
certificate libcft's software backend made, only the golden auditor is
independent of the producer ("What an audit proves").

### Steps 5 and 6: accuracy in C, and cft-orbits' runs certified (plan of record, 2026-09-30)

**Built, the same day** (docs/VALIDATION.md, 2026-09-30, "the steps 5
and 6 round").
- S1: cft-segrun writes every accuracy entry, byte for byte the golden
  writer's, on cft-audit's exact arithmetic, moved to
  host/tools/cert_exact.h. The tool makes the corpus's three accuracy
  cases whole.
- S2: both estimates scored, in docs/studies/ACC-A-estimates.md, held
  by the stages `estimates` (gate) and `estimates-full` (full census).
- S3: cft-orbits certifies its Newton-route runs on the segments
  engine, one segment per sample interval, with the angular momentum's
  drift as an exact entry. Its first certified runs on the card are
  the software runs' bit for bit, and both auditors accept them.
- Added during the round, S4: the transcendental evaluator's error
  count can no longer clamp. The lead's cancellation fix (below) was
  narrowed to its round-up, because refusing a saturated count refused
  at the Ziv cap (MEASURED, expm1 of fp32 0x42b17218). Saturated counts
  were deciding roundings, so S4 gave the count its own exponent and
  charged the second-order terms. No result moved. At the contract's
  precision, 84 escalations became 805, for 2% more C time.
- The lead's own, as planned: the module rebuilt, q135b's result with
  the retimed pages restated, and the two gates widened. Two more
  stages run the runner's own tests (`innerskips`, `ensurevectors`).
- Next is the hold: the work order's step 3, the language and its
  compiler, waits for Logan.
- The rest of this section is the plan as written that morning,
  including its "Nothing in it exists yet".

Logan approved this order on 2026-09-30 ("Go ahead with your order"):
the fixes round, then the certificate plan's steps 5 and 6, then a hold
before the work order's step 3. Nothing in it exists yet unless it says
so.

**What the tree has** (the lead's survey of 2026-09-30, read from the
code).
- **Accuracy, on the golden side only.** Version 1 defines three
  methods (docs/CERTIFICATES.md, "Accuracy entries").
  - cert.py's writer makes the entries its caller specifies, and its
    audit re-derives them at step 10.
  - Three corpus cases carry entries the golden writer made:
    - lorenz63-rk4-fp64: a wider and a step-halving estimate;
    - henonheiles-lf-fp256: the energy drift;
    - example: a drift and a step-halving estimate.
- **cft-audit re-derives every entry in C.** Its exact rationals sit on
  libcft's `cft_bn`, with a division and gcd of its own, the width rule,
  and the rounded and enclosed forms. All of it is static in audit.c,
  most of it behind `AUDIT_EXACT` (the division and gcd sit outside,
  where the probe build calls them), and a refusal there prints and
  exits.
- **cft-segrun writes `accuracy 0`.** It holds one run's states at a
  time, so after a run ends its initial and final states exist only as
  its boundary files. corpus.py's check replaces a case's accuracy block
  with `accuracy 0` before comparing cft-segrun's bytes.
- **No estimate has been scored.** check.py's 300-digit "scheme" arm
  measures rounding, inline in `check_ode`. No converged reference
  exists anywhere in the tree.
- **cft-orbits' segments engine** builds one image for each segment
  length, up to eight cached.
  - The constants ride in the image, and there is no bank.
  - Stream a is the members' q_0, set on every segment, and the image's
    first load overwrites it.
  - A segment never crosses a sample boundary. Its length follows the
    wall clock while the run writes checkpoints.
  - Flags are OR'd into one word for the whole run. Neither a record nor
    the checkpoint (version 2) carries any.
  - orbits_check.py compares the golden executor with the library on
    each configuration's first segment only, without its flags.

**Parcels.**
1. **S1: accuracy entries in cft-segrun.**
   - It takes one option set per entry, after the runs: the method, the
     run it uses, the scope, the form (with its format and attribute
     where the form names them), the label, and a drift's terms. The
     syntax goes to the lead before it is built.
   - Each value is computed as "The functions, exactly" says, in that
     order, with the width rule on every value computed. Each refusal
     takes the golden writer's name.
   - The exact arithmetic is cft-audit's, moved to one file both tools
     build, whose functions return rather than exit. cft-audit's
     verdicts may not move: audittest holds them.
   - It reads the states back from the boundary files it wrote, so it
     still holds one run's states at a time. Where its memory grows, its
     trial and segrun_check's measurement say by how much.
   - A narrow build refuses an accuracy entry by name, as cft-audit
     does.
   - Its gate:
     - segrun_check: cft-segrun writes every method, scope and form,
       byte for byte the golden writer's, and both auditors accept each;
     - the corpus: cft-segrun remakes the three accuracy cases whole,
       and corpus.py stops normalizing them;
     - plants in fresh copies, each red by name: a term out of order, a
       partial sum unchecked, an enclosure end widened, a rounding
       attribute swapped.
   - The docs: CERTIFICATES.md's "The segment runner" and "Golden
     certificates", corpus.py's docstring and host/Makefile's comment,
     wherever each says "before step 5".
2. **S2: the estimates scored.**
   - A converged reference: the scheme at h/2^k, computed at a stated
     precision far below the run format's rounding floor, with k raised
     until two successive levels agree to a stated tolerance. It covers
     the three ODE programs at fp64 and fp256, over the segments
     segrun_check and the corpus certify.
   - A rounding reference: check.py's 300-digit arm, the scheme at 300
     digits from the bank's rounded values, made a function others can
     call. check.py's own results may not move.
   - What is measured:
     - each step-halving estimate, against the method error the
       converged reference gives. For an order-p scheme, Richardson puts
       the step-halving difference near (1 - 2^-p) of the error at h:
       15/16 for RK4, 3/4 for Stormer-Verlet. The study says how near;
     - each wider estimate, against the rounding error the 300-digit arm
       gives. This is fp64 only, since fp256 is refused by name.
   - A study in docs/studies/, and a script that makes it again. Whether
     a stage holds it goes to the lead.
   - It writes no C and changes no certificate.
3. **S3: cft-orbits' runs certified, on the Newton route.** A design
   goes to the lead before anything is built. It answers:
   - **Segments.** Each sample interval is one certified segment, run by
     one image: `seg_build`'s image for the stride. The engine runs an
     interval as one or more shorter segments, and the audit re-runs it
     whole. The design measures that the two agree bit for bit on every
     configuration the gate uses, and says what could make them differ.
   - **Streams.** Version 1 fixes a run's streams. Measure that the
     result does not depend on stream a, and state +0.
   - **Flags and STATUS per interval,** in the certificate's segment
     lines. The records gaining them would move every record-chain
     value, the four orbits chains in bindings/wasm/demos_chains.json,
     and the browser core that writes the same lines. The lead's default
     is that the records do not change. A design that changes them names
     everything that moves.
   - **Resume.** A certified run resumed from a checkpoint writes the
     same certificate as one never interrupted. The checkpoint carries
     the interval's flags so far, in a version the reader requires,
     named so.
   - **The writer.** segrun.c is S1's until S1 merges. The design says
     how cft-orbits writes a certificate without a second copy of the
     writer, and in what order it builds around S1.
   - **Refused by name:**
     - `--rsqrt exact`, which has no image;
     - the loop and program engines;
     - an interval shorter than the stride;
     - a stride past the loader's limits;
     - half-step and wider runs: the constants ride in the image, and
       the Newton passes change with the format;
     - an energy drift, which version 1 cannot carry.
   - Its gate: orbits_check certifies a Kepler fp64 run and an outer
     fp256 run. Both auditors accept each, in full and sampled. Controls
     are refused by name: an interval's end state changed, a flag word
     changed, an interval dropped.

**The lead's own, beside the parcels.**
- **mpfloat's cancellation rule** (verifier-F4, 2026-09-30, a known limit
  of the fixes round). `err_shl` rounds a right shift down, so an
  unlike-sign add floors the shorter operand's scaled error: F4 measured
  err 2 where the worst true error is 2.5 units. The fix rounds it up.
  It also makes true the file's header on a saturated bound and the
  sqrt row's clause on the override. It is held exhaustively at small W,
  showing the bound holds, and by the transcend stage and F1's
  byte-for-byte check, showing no result at the contract's precision
  moves. A larger bound can only escalate sooner.
- **The module rebuilt** at the round's end, since mpfloat.c is compiled
  into it.
- **q135b's result,** when it lands: its card legs, and the pages that
  still call the old quads retimed, restated.
- **Two gates widened** (verifier-F4): the node stage runs
  `program_test.mjs`, and a stage runs `bindings/arduino/sync.py
  --check`. Today no stage runs either.

**How it is held.**
- A verifier for each parcel, W1 to W3, and W4 for the lead's own
  commits.
- Agents run quick tests only and hand the long runs back to the lead.
  The desktop is Logan's to use: one run at a time, niced, and `docker
  ps` first.
- amd-arc-box holds the quad build until it lands, then the gate budget.
  The card legs are the lead's: cft-segrun's entries on the card, and a
  certified orbits run there if S3 makes one.
- Logan's send-back rule. Anything the hardware or the page cannot do is
  refused by name.

**What it is not.**
- A bound: no version-1 method has a rigorous remainder.
- A method for a quantity that is not polynomial, such as cft-orbits'
  energy.
- The exact route certified: that needs an orbit integrator in the golden
  model.
- A signature, or the remote protocol's CAPS2.
- The work order's step 3, which waits for Logan.

### Revision 7: step 4's RTL revision (plan of record, 2026-09-29)

Step 4 of the controlled-divergence work order is the RTL revision.
Logan cleared it on 2026-09-29 and took the lead's defaults.

**Built, the same day** (docs/VALIDATION.md, 2026-09-29, "revision 7").
- R18, R19 and the limits are merged. The single tile closes 135 MHz and
  passed its card legs.
- As built, the single came first, as the timing read, and the quad
  follows it at the full capacities.
- Revision 8 is defined golden-first, and refused by name on every tile.
  Its RTL is a later revision's. (A note of 2026-10-06: that revision is
  step 6's, its RTL built on 2026-10-05, and its first hardware image,
  rev8a, has run on the card since 2026-10-06; "Revision 8: step 6's RTL
  revision", below.)
- The single at 175 MHz was not attempted. At 135 MHz it has +0.423 ns,
  and 175 MHz asks for 1.69 ns more of every path.
- The rest of this section is the plan as written that morning, with
  one sentence amended at the close (below).

**What revision 7 is.** Three items. R18 and R19 keep every answer a
program gets today: the same bits, flags, STATUS, deposits and
scratch-out as the round-2 images, only in fewer cycles. The limits keep
every answer but one class.
- A program that indexes the scratch past 256 slots computes on the
  U50's 2,048 what any 2,048-slot tile computes, which is not what a
  round-2 tile computes (docs/SEQUENCER.md, "the program limits per
  build").
- atlas-engine's two R8 probes showed it on the card, each equal to the
  software backend at the device's depth.
- This sentence said "every answer ... only in fewer cycles or with more
  room" until the close; the card showed that "more room" changes some
  answers.
1. **Control codes join the instruction overlap (R18).**
   - Today (R12) every control code that reads the register file, moves
     the mask or ends the block waits for the whole result queue to
     drain.
   - After, a control code waits only for a queued result it reads, and
     a store whose source is settled issues under the overlap, as a read
     does.
   - The before-side, measured on the card:
     - atlas-engine's probes (2026-09-17): arithmetic 0.98 ns a lane;
       a scratch store or load 3.9, an indexed one 4.0, a `SETACT` 4.0;
     - the ODE census (docs/VALIDATION.md, steps 0 and 1a): a scratch
       access costs 5.1 to 5.2 arithmetic instructions, and Lorenz-96
       spends 82% of its card time on scratch.
2. **Beat skipping (R19).**
   - A beat with no active lane is not issued.
   - A stream beat nobody reads is not loaded.
   - The before-side is P3's table in R17: dense plus four cycles and
     one read a block, and all-masked equal to half-masked.
3. **The program limits, per build** (Logan, 2026-09-28: as large as
   the U50 allows, adjustable per build):
   - `IMEM_D` 16,384 to 32,768, the most `CAPS[23:20]` can publish;
   - `MAXD` raised, as far as its cost allows;
   - `SCRATCH_D` 256 to 2,048, if the U50's memory allows, measured in
     the build.
   A strict image (R8) already keeps its answers independent of the
   depth when it raises no `STATUS[5]`. What a deeper build still needs
   is on the model's side: the golden model's depth, fixed at 256 in
   `seq.py`, made a parameter, and the software backend with it.
   `KMEM_D` stays 512, since a deeper bank changes the instruction
   format.

**What it is not.** The side project's program-model asks change what a
program can say:
- auto-stepping scratch addresses;
- an exact-residual add;
- per-lane sticky flags.
Each is defined golden-first and measured alongside this revision, as
revision 8. It joins revision 7 only if its RTL is ready before the
bitstream builds.
- The exact-residual add follows Logan's rule of 2026-09-29: IEEE 754
  first, then RISC-V, then what fits the current systems. So it is
  754-2019's augmentedAddition (clause 9.5): the sum rounded with
  roundTiesTowardZero, and the exact error. That is what
  `host/src/augmented.c` computes on the host today.

**How it is held.**
- Every bench compares against the golden model, as now.
- Cycle counts in simulation, and the card's probes, give the
  after-side of each item. They must beat the before-side where the
  item claims a gain, and equal it elsewhere.
- Agents run quick tests only: single benches under Verilator, golden
  unit tests, and plants. The long runs are the lead's to run and
  watch (Logan, 2026-09-29): Icarus `make sim`, `simmc`, `lint`,
  `formal` and the gate.

**Order of work.**
1. Parcels:
   - P1, the RTL: R18, then R19, in `rtl/cft_seq.sv`. They share the
     issue and retire logic, so one author does them in turn;
   - P2, the program limits;
   - P3, revision 8's definitions, golden-first.
2. A verifier for each parcel.
3. The lead's long runs on the merged tree.
4. Bitstreams on amd-arc-box at 135 MHz (`KERNEL_FREQ=135000000`,
   CLAUDE.md), the quad and then the single. They run one at a time,
   about five hours each.
5. Card legs:
   - the full conformance set, the program set, the ODE programs and
     `cft-segrun`, bit for bit the round-2 images';
   - the cycle probes, as the after-side;
   - then the single re-tried at 175 MHz.

### Step 3: the language and its compiler (plan of record, 2026-10-01)

**Built, the same day and the next** (docs/VALIDATION.md: 2026-10-01,
"the language round, part one", and 2026-10-02, "part two").
- L1: the language, golden-first: docs/LANGUAGE.md, and
  python/cft_golden/lang/ with its reference interpreter, held bit for
  bit to seq.py on gen_odes.py's six images; the three references
  in programs/systems/.
- L2: the compiler, python/cftc, held bit for bit to that interpreter
  by the `lang` stage. Its banks equal the classic ones byte for byte,
  and Lorenz-96 compiles to 873 instructions and 110 scratch accesses
  a step, against the hand-written 1,455 and 692.
- The intention-out, Logan's suggestion, is written beside every
  image and held by three checks.
- D1: the bank's depth refused at load, the two assemblers made to
  agree, one character rule for the text form (and for `.cftl`), and
  the module rebuilt.
- L3 (part two, docs/VALIDATION.md, 2026-10-02, "the language round,
  part two"): the variational equations - `tangent v, w` derived
  node by node, compiled into the extended state, held by a fourth
  check against exact dual numbers and by the `tangent` stage;
  Lorenz-63's largest exponent 0.9020 against the 0.9056 quoted.
- D2 (part two): an accepted source compiles or is refused by name.
  Logan's challenge suite found the first road (a map whose every use
  of h folds away, now `unused`: "Fix it in part two, refuse as
  unused"); verifiers VL3 and VD2 the other two (a canonical form
  past 100, now `too-deep`; a chain of lets past Python's recursion,
  now any length: "No limit").
- Step 3 is complete (2026-10-02).
- Next, the work order's steps 5 to 7 (step 4, revision 7, came
  first, on 2026-09-29): gallery wave 1 with the correctly rounded
  operations; step 6, begun beside it; gallery wave 2. Logan,
  2026-10-02, verbatim: "Programs too big for one tile should likely
  be included with step 6, along with the earlier deferrals. Compile
  time is more a performance issue that can be handled later." So
  step 6 holds the correctly rounded math library, programs past one
  tile's instructions or scratch (the hard workloads' Gray-Scott,
  Lorenz with tangents and the extended grids), and the earlier
  deferrals as the lead listed them to Logan: run-time division and
  square root, time-dependent systems and per-lane flags. Step 3's
  "What it is not" names more (adaptive steps and events,
  per-operation attributes, a Python front end), which this does not
  place. The compiler's superlinear compile time is performance work
  for later.
- The rest of this section is the plan as approved that morning,
  with verifier-P1's restatements and the intention-out added.

Logan cleared the step on 2026-10-01 ("Yes, begin on the next step"),
on the terms the lead had proposed: this plan goes to him before any
code. Nothing in it exists yet unless it says so.

The step, as the work order has it: the language's semantics
(evaluation order, no implicit contraction, exact constants), then the
compiler, with automatic variational equations. Its target is an
equations-in, ensemble-out solver for ODEs and maps, shaped like
`solve_ivp`, one ensemble member per lane. programs/gen_odes.py's three
programs were written as what such a compiler would be expected to emit
(docs/VALIDATION.md, 2026-09-25).

**What the tree has** (the lead's survey of 2026-10-01 by three
read-only surveyors, each fact cited to a file and line. The round's
ledger in `Data/runs/2026-10-01-lang-round/` summarises their reports,
and verifier-P1 checked this section against the tree).
- **The machine.**
  - Each image is in one format. A lane has 32 registers, and r0 to r2
    load from the streams. The bank addresses 512 constants, shared by
    the run. The per-lane scratch has 256 slots on most handles and
    2,048 on the U50's revision-7 images, which hold 32,768
    instructions. Round-2 U50 images and open-core hold 16,384.
  - The rounded operations are FMA, ADD and SUB (a + c and a - c,
    through the FMA) and MUL, each one rounding. Each instruction's
    rounding attribute is fixed in the image.
  - The quiet operations are ABS, NEG, COPYSIGN, MIN, MAX, MINNUM,
    MAXNUM, SELECT and three comparisons. There is also an integer
    group, and two reciprocal seeds.
  - There is no divide, square root, conversion or transcendental
    opcode. divfull and sqrtfull do correctly rounded division and
    square root in 186 to 216 instructions. divfull uses all 32
    registers, and sqrtfull 31. The transcendentals are host work.
  - REPEAT takes an immediate count, so a step count is an image, and
    loops nest four deep. The ten control codes are HALT, REPEAT,
    ENDREP, DEPOSIT, SETACT, ACTALL and the four scratch codes (STL,
    LDL, STX, LDX). There is no branch and no call.
  - FLAGS are one sticky word for the run, not one per lane.
- **The text form and its tools.**
  - `.cfta` has seven directives and no constant expressions. `.const`
    takes one literal: a decimal, converted as 754's 5.12.2 describes
    and rounded RNE (the assembler's choice), a hex-significand, or raw
    bits.
  - asm.py is the reference assembler, and cft-asm.c its C twin.
  - No tool in this tree allocates registers, schedules or spills.
    Every program in programs/ is allocated by hand. The photograph
    stage's camera image was allocated by atlas-engine.
- **The references.** gen_odes.py writes three programs, at fp64 and
  fp256:
  - Lorenz-63, RK4, 62 instructions at fp64;
  - Lorenz-96, RK4 at N = 40, 1,455 instructions, with its stage vectors
    in scratch;
  - Henon-Heiles, Stormer-Verlet, 23 instructions.

  "The instruction stream IS each program's definition", and they
  contract by hand. 26 of Lorenz-63's 53 ALU instructions a step are
  FMAs, and x(rho - z) - y is written fma(x, rho - z, -y).
- **The constants.**
  - Every one is computed in the format by the golden softfloat, from
    decimals, with no binary64.
  - But a derived constant is a chain of roundings: H6 is RN(RN(0.01)/6).
    That equals RN(1/600) at fp64, fp128 and fp256, but not at fp32
    (measured).
  - Neither rule removes S2's time shift. 6 H6 differs from H at fp32,
    fp64 and fp128 (it is exact at fp256, where H's significand divides
    by 3).
- **The precedents.**
  - atlas-engine lowers pinned GLSL to binary32 tile programs. It keeps
    an op list with scoped sharing, folds no arithmetic between float
    constants and no float identity (a constant's negation it folds
    exactly, by the sign bit), inlines calls, turns control flow into
    SELECT, and prices its spiller in lane cost. Its output is checked
    five ways: its own interpreter, libcft, seq.py, asm.py's
    byte-for-byte reassembly, and positive-run.
  - cft-orbits builds its images at run time, in C.
  - The docs already treat the order of roundings as the contract
    (ORBITS.md, and DETERMINISM.md's "Ordering"). COMPLIANCE.md files
    754's clauses 4.1, 10 and 11 under "language".
- **Certification.**
  - A certified segment keeps its whole state in scratch, deposits
    nothing, and runs every lane.
  - A half-step estimate needs BANK_EXT, with every slot that scales
    with h named.
  - A wider estimate needs the same instruction words, with the bank
    exactly widened.

**The language, proposed.** A system file declares:
- a format and a rounding attribute;
- state, constants and parameters;
- equations;
- an integrator from a library.

The compiler turns it into a segment image, its bank and a manifest. A
sketch, not the grammar:

```
system lorenz63
format fp64
round  rne
state  x, y, z
param  sigma = 10, rho = 28, beta = 8/3
d/dt x = sigma * (y - x)
d/dt y = fma(x, rho - z, -y)
d/dt z = fma(x, y, -(beta * z))
step   rk4, h = 1/100
```

The language takes on 754's clauses 4.1, 10 and 11, which COMPLIANCE.md
files under "language".

1. **Literal evaluation**, 754-2019's 10.4.
   - Each operator written is exactly one operation, rounded once.
     Binary operators associate left, and parentheses are kept.
   - Nothing is reassociated, distributed, folded as an identity or
     widened. x + 0 is not x: under every attribute but rdn it turns
     -0 into +0.
   - Nothing is contracted. a*b + c is two roundings, and fma(a, b, c)
     is one.
   - The compiler may commute the operands of + and *, which is bit for
     bit here. DETERMINISM.md's "Ordering" holds it for +, and
     verifier-P1 measured + and * (104,180 comparisons each) and fma's
     multiplicands swapped (766,880), NaN payloads included. It may
     also share identical
     subexpressions, and schedule and allocate freely. None of these
     changes a value or the run's FLAGS.
2. **Every operation written is performed.** A value defined and never
   used is refused by name (`unused`). So no dead-code elimination ever
   has to decide whether a dropped operation's flags were part of the
   answer.
3. **Exact constants.**
   - A literal is an exact rational: an integer, a decimal, a/b, or a
     hex-significand.
   - A `const`, and any expression whose operands are all constants, is
     evaluated exactly and rounded once, under the program's attribute.
     Its flags are the compiler's report, not the run's.
   - So under rdn or rup an inexact constant's negation is not the
     negation of its rounding: 8/3 and 1/100 differ, 2 and 1/2 do not.
     With beta a const, -beta is the attribute's rounding of -8/3.
     With beta a param, -beta is a run-time negation of the bank's
     value.
   - Everything else is a run-time operation. So h/6 is RN(1/600), x*2*3
     is (x*2)*3, and x*(2*3) is x*6.
   - Refused by name: a constant that overflows, a nonzero one that
     rounds to zero, a constant division by zero, and, in v1, the
     three values a rational cannot carry (-0, the infinities, NaN).
   - An inexact constant is listed in the manifest with its exact value,
     its rounding and its relative error.
4. **One attribute a program** (`round`, default RNE), for every rounded
   operation and every constant. That makes one program per attribute,
   as the hardware has it.
5. **Parameters.**
   - A `param` belongs to the run. Its value is in the bank, defaulting
     to the one written, rounded once, and any expression of a param is
     a run-time operation. So one image serves every value (BANK_EXT).
   - A `lane param` varies by member. It lives in the scratch beside the
     state, which is where the hardware keeps per-member data.
6. **The step.**
   - The integrator's h is a constant. Each multiple a template needs,
     such as h/2 or h/6, is a constant expression rounded once.
   - The manifest names these slots as the h-scaled ones. A
     step-halving estimate runs on a bank with each of them halved,
     which is exact. cft-segrun takes that bank through `--bank` and
     the audit checks it, so the compiler writes it.
   - It also states the template's time shift, for example
     6 RN(h/6) / RN(h) - 1, which no rounding rule removes.
7. **State and indices.** State is scalars and fixed-length arrays.
   Equations can run over a compile-time index range, with cyclic
   indexing (Lorenz-96), unrolled.
8. **Integrators are templates written in the language**, so their
   rounding orders are the language's. The first are rk4,
   stormer-verlet (drift-kick-drift) and euler. Each is fixed so that the
   three references come out bit for bit.
9. **Maps** (`next x = ...`) as well as flows. A map's step is its own
   template.
10. **Refused by name at compile time:**
    - a run-time division or square root (v1);
    - a transcendental at run time;
    - an explicit time dependence (v1);
    - anything past the target device's stated capacities: registers
      plus scratch (2,048 slots on the U50's revision 7, 256
      elsewhere), the bank (512), the program length, the format, or
      a feature the target's CAPS bits do not publish;
    - the loader's own bound of 2^40 worst-case instructions, the same
      on every device;
    - the constant cases above.

**The compiler, proposed.** It is a Python package of its own, held to
the definition the way program.c is held to seq.py. It does the
following:
- It parses and checks the system, and computes the constants exactly,
  with Fractions.
- It builds a graph per step, with shared subexpressions.
- It schedules for the tile's overlap. At a full block the latency is
  hidden. Deposits and scratch accesses are priced per format from the
  census, re-measured, since revision 7 made Lorenz-96 2.55 times
  faster in a full block (1.22 and 1.35 in short ones).
- It emits the instructions a tile runs, revision 7's. Revision 8's
  exist only in the model, the reference assembler and the software
  backend; no RTL and no cft-asm.c carries them.
- It allocates registers r3 to r31, and spills to strict scratch.
- It keeps the state in scratch (the segment shape), and runs the step
  loop as one REPEAT.

It emits `.cfta` that asm.py assembles, the image, the bank, and a
manifest. The manifest maps names to slots, lists the h-scaled slots for
cft-segrun's estimates, gives each constant's exact value and rounding,
and records the counts. The compiler also writes the halved bank a
step-halving estimate runs on.

**The intention-out** (Logan's suggestion, 2026-10-01: a self-audit
for the language's writers). Every compilation also writes the program
back out as the compiler understood it. It is regenerated from the step
graph, not copied from the source, and has three parts:
- the equations in standard mathematical notation, each fma shown as
  the a*b + c it computes and each constant as its exact value, for
  the writer to hold against the textbook or the paper;
- the program in the language's canonical form, with every operation
  and its order explicit, every shared subexpression named, and the
  integrator's step written out;
- each constant's exact value, its rounding and its relative error,
  and the step's operation counts.

Two checks hold it:
- the canonical form is itself a valid source, and parsed again it
  gives the same step graph, byte for byte;
- the mathematical form, evaluated exactly at random rational points,
  gives what the step graph's right-hand sides give evaluated exactly.

L1 builds both renderers and their checks; L2 writes the
intention-out beside every image.

**Parcels.**
1. **L1: the definition, golden-first.**
   - docs/LANGUAGE.md: the grammar, the semantics above, and the name of
     every refusal.
   - python/cft_golden/lang/ holds five parts:
     - the parser;
     - the checker;
     - the exact constants;
     - the step graph, which is the checked form both the interpreter
       and the compiler read;
     - a reference interpreter that steps a system through the golden
       softfloat. It is the definition of correct for the language.
   - The three references are written in it.
   - The intention-out's two renderers.
   - Its gate:
     - The interpreter's states, step for step, equal seq.py's run of
       gen_odes.py's images on the same lanes. That holds bit for bit,
       for every lane, at fp64 and fp256, with FLAGS included. Their
       constants agree there, measured.
     - Every refusal is made, by name.
     - The intention-out's two checks, on the references and on
       random systems.
     - Plants are red: a reassociated sum, a contraction, and a
       constant rounded through a narrower format. A constant rounded
       twice by H6's own route cannot fail at fp64 or fp256. Each plant
       is sized to fail: verifier-P1's contraction at fp256 stayed
       green at 8 lanes and 7 steps, and failed at 32 lanes and 100.
2. **L2: the compiler**, held to L1's definition.
   - It starts once L1's step graph is fixed, and merges after L1.
   - It covers the lowering, the allocator and spiller, the scheduler,
     the emitter, the manifest and the intention-out.
   - Its gate:
     - A corpus is compiled and run on seq.py, and equals L1's
       interpreter bit for bit, FLAGS included. The corpus is the three
       references plus systems a generator writes at random, at every
       format.
     - The same images run through libcft's software backend under
       cft-segrun, certified, with both auditors accepting.
     - The references' costs are measured against gen_odes.py's
       hand-written ones: instructions, registers, scratch accesses.
     - Plants in the lowering are red.
   - A runner stage, `lang`.
3. **L3: the variational equations**, after L2.
   - The derivative of each operation becomes a rule in
     docs/LANGUAGE.md. Its rounding order is fixed like any other
     expression's, golden-first in the interpreter, then in the
     compiler.
   - It carries tangent vectors, not whole Jacobians. One Lorenz-96
     tangent vector, with RK4's stage vectors, was estimated here to
     double the program's 200 slots to about 400, past any 256-slot
     target. As built (L3, measured), the compiler's interleaved walk
     keeps N = 40 with one vector at 139 slots, which every target
     holds; a 256-slot target holds one vector up to N = 98 and refuses
     it from N = 99.
   - Its gate is L2's, plus two more:
     - the tangent system against an exact derivative in mpmath;
     - Lorenz-63's largest Lyapunov exponent (about 0.906) as a smoke
       test, renormalised on the host between segments. Those runs are
       not certified, since a certified chain hands each segment's
       scratch-out to the next unchanged.

**The lead's own, beside the parcels** (each found by the survey).
1. **The bank's depth is refused only on the tile.**
   - The tile refuses n_consts above 512 at its header
     (rtl/cft_seq.sv:3041, STATUS[3]). seq.py and program.c load such an
     image, so the refusal comes after the image has crossed: the
     refusal the loader exists to prevent.
   - Golden-first: seq.py refuses it by name, then program.c. The model
     then refuses the bank depth the tile refuses (it still accepts
     more instructions and deposit slots than a tile, deliberately).
     asm.py already refuses such an image. The module is rebuilt.
2. **cft-asm.c splits a long line.**
   - Its `fgets` reads 1,023 bytes at a time, so a longer line is
     assembled as two. A comment whose tail reads ` deposit r0` gave an
     image with an extra deposit, at exit 0 (the survey, measured).
     asm.py reads the line whole.
   - The fix is cft-asm.c's alone: it reads a line whole, at any
     length, as asm.py does. Today a line of 2,047 to 3,069 bytes
     splits three ways and a longer one more, and verifier-P1 saw one
     refused with the wrong error at the wrong line.
3. **Sentences the survey found stale:**
   - SEQUENCER.md's "no image carries revision 7", and its "under fifty
     instructions and six constants";
   - program.c's "the same 16 in the tile";
   - cft.h's max_scratch, "256 here and on the tile";
   - PROGRAMS.md's "twenty-nine programs" (there are 37), and its family
     table;
   - gen_odes.py's "exact decimals", where H6 is RN(RN(0.01)/6);
   - ATLAS.md's "11 of 256".

   rtl/cft_seq.sv's stale comments (the header check's flag width at
   :40, and the bank's 256 entries at :53, :144 and :1289, now 512) wait
   for the next RTL change, so that the built images' rtl tree stays
   the tree they were built from.

**How it is held.**
- Golden-first: L1's definition comes before L2's compiler is held to
  it, and L3 follows L2.
- A verifier for each parcel and for the lead's own commits, and
  Logan's send-back rule.
- The work is Python and the golden model until a compiled image meets
  libcft, which is light on the desktop.
- The card legs are the lead's: the compiled references on the U50,
  certified, against software.

**What it is not.**
- Run-time division or square root. Both are refused in v1. Inlining
  divfull or sqrtfull means spilling the registers around it, which
  is a later parcel. cft-orbits computes r^-3 in a program from the
  seed and a fixed Newton chain: a deterministic composite, not a
  correctly rounded one, which a later parcel could offer by name.
  (Restated by step 6: L4 made both operations of the language, and
  parcel C4 compiles them as inlined routines. Spilling was the least
  of it; the routine's flags, its raw words and its format were the
  rest - docs/LANGUAGE.md, "What v1 does not do".)
- Run-time transcendentals: the correctly rounded math library, a
  later step of the work order.
- Time-dependent systems (t would ride in the state), adaptive steps
  and events (with no branch, SETACT and a fixed REPEAT would do).
- Per-operation attributes, such as an interval bound's rdn and rup in
  one program. v1 has one attribute a program.
- Per-lane flags. FLAGS are the run's; R23 is a design.
- A Python front end. If one follows, it refuses a Python float as a
  constant by name, since Python's 0.01 is binary64.
- The gallery, the service and its submissions, and a certificate that
  names its source.

**For Logan.**
- The syntax: a language in its own files, or one embedded in Python.
  - The lead recommends its own files. A decimal is read exactly from
    the text, and the source is a file a certificate could name.
  - Embedding in Python is familiar, but every float literal arrives
    as binary64.
- Everything else above is the lead's default, and can change before L1
  starts.

### Step 6: the math library, revision 8 and programs past one tile (plan of record, 2026-10-02)

Logan, after step 3 closed (main aaca616):
- On step 5: "Drop step 5, go to step 6 with the acceptance parcel. The
  workloads can be tracked in the repo, make a note where they are held
  that they were written by an OpenAI model who was only given the
  language brief and some example files as a test of the language
  portability. I think thats the cleanest way to state why they exist
  and why they could be 'different' from the rest on close inspection".
- On step 6's scope: "Programs too big for one tile should likely be
  included with step 6, along with the earlier deferrals. Compile time
  is more a performance issue that can be handled later."
- Then, asked the questions below, he chose:
  - for FLAGS in routines: "Flag control in rev 8 (Recommended)";
  - for revision 8: "Flag control, Per-lane flags (R23), TwoSum +
    stepped scratch, Instruction streaming";
  - for programs too big for one tile: "Streaming + deep build
    (Recommended)".

This plan went to him before any code beyond the acceptance parcel,
and he approved it (below). Nothing in it exists yet unless it says
so. The facts come from three read-only surveys of main aaca616 and
from verifier-P6's check of this plan; their reports and citations are
in the round's records (`Data/runs/2026-10-02-step6-round/`). The
steps are the controlled-divergence work order's. "Steps 5 and 6"
above (2026-09-30) number the certificate plan's steps, not these.

**What the surveys found.**
- **Division and square root** exist in-program as divfull and sqrtfull
  (`programs/divfull-*.cfta` and `programs/sqrtfull-*.cfta`, which are
  `python/cft_golden/divfull.py`'s programs as text): 210-216 and
  186-195 instructions, correct in the last bit under every attribute
  by an exact residual. The model's tests hold that at all four formats
  and all five attributes; the tile's own bench holds fp32 to fp128
  under two attributes. Three things keep them out of a compiled
  program:
  - **FLAGS.** The run's flags are scaffolding (6/3 raises inexact,
    measured at fp64 and fp256). The contract's flags are a deposit
    that libcft ORs in, and no opcode can raise divide-by-zero.
  - **The compiler.** It carries one instruction a node, in the
    program's one attribute. Its bank holds constants, their sign-flips
    and params: never a raw word such as +inf or a NaN, and -0 only as
    the sign-flip of the constant 0.
  - **Format.** A routine's words differ by format. That ends the
    compiler's rule that "a system's instruction words are the same at
    every format" (`python/cftc/lower.py`), and with it the
    certificate's wider run, which needs the same instruction words
    (docs/CERTIFICATES.md).
- **The math library's ground.**
  - The golden model's 39 correctly rounded functions are the
    definition (`cft_golden/transcend.py`), held by the `transcend`
    and `mpfr` stages.
  - The tile has fma, exact products, integer operations on the
    encoding and SELECT. It has no branch and no call, and the bank is
    512 constants, indexed only by the instruction.
  - A lane cannot pause for the host. So a function whose last bit
    cannot be decided in-lane (the table maker's dilemma) needs a
    per-lane way to say so.
  - 2/pi for Payne-Hanek at fp256 does not fit the bank: 270,336 bits
    against 121,344 significand bits in 512 constants (131,072 as raw
    words).
- **Programs past one tile.**
  - Instructions (32,768), scratch (2,048) and deposits (1,024) are
    build parameters up to 2^15, each published as a four-bit log2
    field (CAPS[23:20], CAPS2[3:0] and CAPS[19:16]). The bank (512) is
    fixed by the instruction format.
  - There is no path between tiles as built, only round trips through
    the host on one shared bus. The shared-bank link configuration of
    the 2026-09-18 plan (Programs across tiles, above) would give one
    without RTL; it is untried.
  - The quad's limits are its LUTs and its timing, not its UltraRAM.
    q135b's routed utilization report, read on amd-arc-box for this
    plan and kept in the round's records, gives 719,697 LUTs (82.66%),
    1,051.5 block-RAM tiles (78.24%) and 260 UltraRAMs (40.63%); SLR0's
    LUTs are at 86.12%. It closed at +0.003 ns with all four of the
    build script's timing options. A fifth tile does not fit: one more
    revision-7 tile (143,004 LUTs out of context) on q135b's measured
    LUTs comes to about 862,700, 99.1% of the part. docs/SCALING.md's
    "Four remains the wall" was worked on 2026-09-02 for a smaller
    tile.
  - Of the 11 hard workloads that missed:
    - nine exceed the instructions, some the scratch as well;
      Lorenz-tangent hard and wide cannot fit under any allocation;
    - two exceed only the scratch: FPUT and phi4 extended;
    - only three are within the compiler's reach, Gray-Scott hard and
      wide (34,719 instructions) and phi4 extended (2,156 slots), and
      none is shown achievable.
    - On revision 8's images (measured 2026-10-12, parcel W8;
      docs/VALIDATION.md): ten of the eleven compile for one, nine
      for the quad and Gray-Scott extended (5,690 slots) for the deep
      single alone. Lorenz-tangent hard and wide fit the quad (59,385
      instructions in 3,587 slots), so the claim above is revision
      7's. Lorenz-tangent extended is refused by all three: cftc's
      image of it needs 15,347 slots a lane. The ten are the
      revision-8 set (`programs/acceptance.py --set rev8`).
- **Time-dependent systems** already work with t as a state variable
  (`state t`, `d/dt t = 1`). With a dyadic step (h = 1/64), t stayed
  exactly k h through 10^4 steps at fp64 and fp256, under rk4, euler
  and stormer-verlet. With h = 1/100 it drifted: after 10^4 steps at
  fp64, by 1,003 ulps of t under rk4 and euler, and by -1,299 under
  stormer-verlet. These are rne's figures. T1 measured the other
  attributes: under rtz, rdn and rup, rk4 loses t's exactness even at
  h = 1/64, and the step counter goes wrong after the first step,
  except with h = 1/64 under euler and stormer-verlet (LANGUAGE.md,
  "Time"). A reserved `t` would refuse today's own
  advised sources, as `tangent` did.

**The parts.** Parcels with verifiers, golden-first, the send-back rule
and the testing rule, as the last rounds ran.

0. **A1, the acceptance set: built, verified by VA1 and merged**
   (2026-10-02; docs/VALIDATION.md):
   - the workloads tracked in the repo, at `programs/workloads/`, with
     Logan's note;
   - the six references, the four variational references and the ten
     workloads that fit the card, with fixed runs and committed digests;
   - a driver that is the admission test for a card,
     `programs/acceptance.py`; revision 7's quad passed it, 20 of 20;
   - the stages `acceptance` (gate) and `acceptance-far` (full census).
1. **Revision 8, golden-first.** Each piece goes into the model
   (`seq.py`), the software backend (`program.c`), both assemblers, the
   docs and tests first. The RTL comes after, in one revision, so that
   revision carries everything the later parts need of a tile.
   - **R8F, flag control.** Two instructions: a quiet region, in which
     the ALU's flags reach neither FLAGS nor, under R8L, the lane's
     byte, and a raise, which ORs a register's five flag bits into
     FLAGS, and under R8L into the lane's byte. A routine then runs
     quiet and raises exactly the IEEE flags of the operation it
     implements, divide-by-zero included.
     - The raise also carries the mark for a lane whose last bit a
       routine could not decide (R8L's bit [7]). A run with any lane
       marked says so whether or not it asked for the per-lane block.
       The one revision therefore holds what M1 and M2 need of a tile.
     - The names and encodings are the parcel's to propose. A free
       CAPS2 bit publishes them; R21, R22 and R23 hold [11] to [13].
     - **Built golden-first** (parcel R8, 2026-10-02; docs/SEQUENCER.md,
       R24): three control codes, not two instructions. A region needs
       an opening and a closing, so it is QUIET (12) and ENDQUIET (13),
       with RAISE ra (14). They are published by CAPS2[14], with regions
       nesting four deep with loops. The mark is never silenced by a
       region. On a revision-7 tile, libcft refuses all three by name
       at load.
   - **R8L, per-lane flags:** R23's design (docs/SEQUENCER.md), one
     byte a lane, with one change:
     - bits [4:0] the IEEE flags, [5] deposit overflow, [6] a
       strict-scratch fault;
     - bit [7], which R23 left reserved and zero, the mark R8F's raise
       sets.
     This takes an ABI step (0.17, `cft_run_args.lane_flags`), the
     module rebuilt, cft-segrun and cft-audit, and the remote protocol.
     **Built golden-first** (parcel R8, 2026-10-02; docs/SEQUENCER.md,
     R23, and docs/HOSTAPI.md, ABI 0.17), with STATUS[6] for a marked
     lane and the module rebuilt. MODE[24], the tile's request for the
     block, is defined, and no tile carries it yet. cft-segrun asks for
     the block only from certificate version 2. **On a card** since
     2026-10-06: rev8a, revision 8's first hardware image
     (docs/VALIDATION.md).
   - **Certificate format version 2,** designed once, with R8L, for
     everything this step needs of it:
     - the per-lane flags;
     - a marked lane: where it is replayed (the golden model on the
       host, or a slower image) and how the replay is recorded;
     - whether a wider run may use the same source compiled at the wider
       format, which C4's routines need, and with it whether a
       certificate names its source, which step 3 left out;
     - scientific provenance. Logan, 2026-10-02, verbatim: "In regards
       to the V2 certificate, also include more 'scientific provenance'
       areas, things typical certificates in the field carry for
       traceability etc". The design surveys what such certificates and
       provenance records carry: calibration certificates under ISO/IEC
       17025, W3C PROV, build-provenance attestations such as SLSA's,
       research-object packages, and reproducibility certificates. For
       each field it proposes whether version 2 carries it, and whether
       an audit can check it or only report it. The fields include:
       - when and where a run was made, and by which tools and builds;
       - the source and the compiler that made the image;
       - how the initial state was made;
       - the environment;
       - an identifier for the certificate;
       - the signature that version 1 reserved.
       Version 1 already records the library's build, the backend and
       the device.
     The design comes to the lead before version 2 is fixed.
     **Designed** (2026-10-02): docs/studies/CERT-V2.md, verified by
     VCV2 over four checks. Logan, on its twelve questions, verbatim:
     "Regarding the 12 questions, the recommended solutions are
     appropriate as stated". Version 2's build follows R8's merge.
     **Built golden-first** (parcel CV2B, 2026-10-02; docs/CERTIFICATES.md,
     "Version 2", and CONFORMANCE.md's versioning, the tree at profile
     2): the reader, writer and audit in the golden model, replays by
     it, sources recompiled by cftc, Ed25519 for the signature, and the
     corpus, verified by VCV2B over two checks. **Its C half is built**
     (parcels CV2CA and CV2CW, 2026-10-02 to 03, step 6's third wave):
     cft-segrun writing version 2, cft-audit reading both versions with
     Ed25519 in C, the device lines at ABI 0.18, and the module rebuilt.
   - **R21 and R22**, augmented addition (`augadd`/`augerr`) and stepped
     STX/LDX: already in the model, the software backend and `asm.py`
     (`test_seq_rev8.py`); no tile carries either. They come to cft-asm
     with R8F's assembler work, and to the RTL. cft-asm reads both since
     parcel R8. **On a card** since 2026-10-06: rev8a, revision 8's
     first hardware image, carries both (docs/VALIDATION.md).
   - **R8S, instruction streaming.** The program is read from card
     memory through a prefetch, not held on-chip, so the instruction
     ceiling goes. The image format and the certificate are unchanged,
     and the compiler needs only a target that names the larger
     capacity. That capacity needs a field past CAPS[23:20]'s 2^15. It
     goes in CAPS2, whose 16-bit input to the CSR block (cft_csr's
     `caps2`, driven by cft_krnl) widens, because a certificate's
     `device-caps` carries only CAPS and CAPS2.
     - A design study comes first: the fetch, its timing at 135 MHz, its
       cost in block RAM, and what a stall costs a step. **Written**
       (2026-10-02): docs/studies/R8S-streaming.md, verified by VS8
       over two checks. Its seven questions go to Logan with the RTL
       plan.
   - **The deep build.** A build of the same RTL with more scratch a
     lane, 4,096 to 8,192 slots, adjustable per build as Logan's rule
     for program limits asks (2026-09-28): "as large as we can, ideally
     adjustable as the other parameters are".
     - Both depths publish in CAPS2[3:0], as 12 and 13, with no CAPS
       change.
     - 8,192 slots need a single or dual tile, about 260 or 516
       UltraRAMs, which gives up the quad's four-tile throughput.
     - 4,096 might fit the quad's UltraRAM (about 516 of 640, the
       survey's estimate), but not obviously its timing.
     - The RTL plan proposes which, after a probe build. cftc gains a
       target for each build.
   - **The RTL revision** follows the golden-first pieces, certificate
     version 2's design and the streaming design. Its RTL plan comes to
     Logan before the RTL work starts. Then:
     - `make sim`, Icarus, with Verilator while iterating, and the
       formal proofs that touch it;
     - the bitstreams on amd-arc-box, one at a time, at
       `KERNEL_FREQ=135000000`: the quad, and the deep build;
     - the card legs, with the acceptance set as the admission test,
       and the workloads that missed run on whichever build holds them.
       Not done in step 6; measured and made a set of their own on
       2026-10-12 (parcel W8: the revision-8 set,
       `programs/acceptance.py --set rev8`), and run on the cards the
       same day: rev8q nine of nine, rev8d one of one
       (docs/VALIDATION.md, the leftovers' closing entry).
2. **L4, run-time division and square root in the language,
   golden-first: built, verified by VL4 over four checks and merged**
   (2026-10-02; LANGUAGE.md). cftc's interim refusal was named
   `runtime-routine`, until C4 compiled both.
   - `a / b` and `sqrt(a)` with non-constant operands become nodes,
     whose golden definition is `softfloat`'s div and sqrt, with exact
     flags.
   - `runtime-division` and `runtime-sqrt` go. Until C4, cftc refused
     the new nodes by name, with a refusal of its own that L4 proposed,
     so that D2's rule held in between: an accepted source compiles or
     is refused by name, and exit 70 stays a defect in the compiler.
     Since C4 they compile, and `runtime-routine` is gone.
   - The interpreter, the renderers and the intention-out's checks take
     them, and L3 gains their derivative rules.
   - What holds today's refusals is restated with them: test_lang.py,
     test_lang_readback.py, LANGUAGE.md's table "Every refusal, by
     name", which test_lang.py holds to the code, and LANGUAGE.md's
     other statements of the two refusals. The challenge suite's
     expectations are the suite's to restate. The workload pack's own
     copy of LANGUAGE.md stays as delivered.
3. **C4, routines in the compiler: built, verified by VC4 over two
   checks and merged** (2026-10-02; LANGUAGE.md's compiler text and "A
   call loop", `python/cft_golden/routines.py`, `python/cftc/`).
   Division and square root are inlined routines, flag-exact through
   R24's QUIET, ENDQUIET and RAISE, refused `target-feature` on
   revision 7's targets and run on the software targets; Kepler is a
   committed reference; the call loop is Logan's rule, "Build it now,
   last in C4 (Recommended)", inline unless the step would pass
   32,768 instructions; cftc's VERSION is an output version, 4; the
   C half of version 1's routine-wider rule is in cft-segrun and
   cft-audit; and the `lang` stage's routine legs are a stage of
   their own, `lang-routines`, in the gate budget. Its four
   departures from the design below are named in LANGUAGE.md. M1
   builds on its fragments.
   - A generator in the model, in the manner of `cft_golden/divfull.py`,
     writes each routine as a relocatable fragment: registers from the
     allocator, raw-word bank slots as a new slot kind, and the
     routine's own internal attributes, which the source never sees.
   - It is flag-exact through R8F.
   - The internal check learns routines. An image with one needs the
     flag-control feature, so revision 7's targets refuse it by name
     (`target-feature`), and the software targets run it once R8F is
     in the software backend.
   - **Format-specific words:** a certified wider run of such a program
     is refused by name, as cft-orbits' wider runs are, unless
     certificate version 2 defines one.
   - **Code size:** the compiler's sharing, and a call loop (one
     inlined copy in a REPEAT over argument slots) where calls are
     many. The call loop needs only revision 7's LDX, STX, IADD and
     REPEAT. A CALL instruction is not in this revision.
4. **T1, time-dependent systems: built, verified by VT1 and merged**
   (2026-10-02; LANGUAGE.md's "Time"). LANGUAGE.md and the tests:
   - t as a state variable;
   - its exactness with a dyadic h, and its drift otherwise, measured;
   - a step counter as the exact construction. One written with h's
     reciprocal as a number (`d/dt k = 100` at h = 1/100, 10 at 1/10, 3
     at 1/3) stayed an exact count through 10^4 steps at fp32, fp64 and
     fp256, under rk4 and euler (verifier-P6). `d/dt k = 1/h` is
     refused `h-scope` in a flow. t from the counter is one rounding.
   - All of these hold under rne. Under the directed attributes the
     counter goes wrong after the first step, as T1 measured.
   There is no reserved `t`. Forcing by sin or cos waits for M2; a
   rotation carried in the state works before it.
5. **The math library.** The golden definition is
   `cft_golden/transcend.py` for every function. Each routine is held
   on seq.py against it over the existing pools, through `program.c`,
   and then on the card.
   - **M1, exp and log:** exp, expm1, exp2; log, log1p, log2.
     - Double-word in the program's format, using augmented addition; at
       fp32, triple-word.
     - An in-lane test of whether the last bit is decided. A lane that
       is not is marked through R8F's raise and replayed, as certificate
       version 2's design says.
     - The surveyor's estimates, nothing measured: about 100 bank
       constants at fp64 with a 32-entry table, and about 150
       instructions a call at fp64 and 750 at fp256.
   - **M2, sin, cos, tan.** Full range at fp64: the bits of 2/pi it
     needs, about 1,200, fit the bank (about 23 words), but choosing the
     window by the exponent needs a copy in each lane's scratch, read
     by LDX (the surveyor's estimate). At fp256, a stated range, beyond
     which a lane is marked and replayed. The range is wide, so that
     marks stay rare: certificate version 2's question 3, which Logan
     decided as recommended. 2^1024 needs about 1,300 bits of 2/pi by
     the study's estimate, and M2 measures its cost.
   - **M3, the pow family**, last: its structured cases need 2p to 3p
     bits.
   - **M4, atan, atan2, asin, acos,** after L4.
   - Each function gains an L3 derivative rule.

**The order.**
- A1 first: built and merged.
- Then, side by side:
  - R8F with R8L, and R21/R22's cft-asm work, golden-first through the
    software backend and the ABI step;
  - certificate version 2's design, then version 2;
  - L4;
  - T1;
  - the streaming design study.
- C4 follows R8F, L4 and certificate version 2's design.
- M1 follows C4 and R8L.
- The RTL revision follows R8F, R8L, R21/R22, certificate version 2's
  design and the approved streaming design. The deep build's and the
  streaming build's cftc targets come with it.
- M2, M3 and M4 after M1.
- At each merge, the gate budget on amd-arc-box. After the revision, the
  card legs and the acceptance set on the card.

**What it is not.**
- Compile time, which is later performance work (Logan).
- A scheduling order for scratch traffic, which is performance work
  too, though on today's card it might fit Gray-Scott hard, which
  otherwise needs the stage cut that was not chosen.
- Adaptive steps and events, per-operation attributes in the language
  (a source choosing an attribute per operation; C4's internal
  attributes are a routine's own), and a Python front end. Step 3's
  "What it is not" named them, and this plan does not place them.
- A CALL instruction.
- A split of one program across tiles, by component or by stage: not
  chosen. The 2026-09-18 plan (Programs across tiles, above) keeps its
  partitioner, its asynchronous API and its shared-bank link
  configuration, unbuilt and not placed here.
- The gallery. Logan's reply dropped step 5, the work order's gallery
  wave 1, which step 3's Next line (above) put first, with step 6
  beside it. Wave 2, the work order's step 7, is the one gallery: asked
  whether it should be, "with literature-checked answers and published
  certificates", Logan chose "Yes, one gallery as step 7
  (Recommended)" (2026-10-02). It follows step 6.

**Sentences elsewhere that this plan supersedes.** Each is restated by
the parcel that changes its subject, or by the lead when the round
closes:
- the inlining obstacle stated as spilling registers only: step 3's
  "What it is not" (above), LANGUAGE.md's "Inlining divfull or sqrtfull
  means spilling the registers around it" (under what v1 does not do),
  and ORBITS.md's fragment-inliner sentence (L4 and C4);
- docs/studies/OPT-D-contract.md's rejection of an in-program correctly
  rounded divide as a second rounding authority, which divfull has
  since answered (C4);
- R23's "[7] reserved, zero" and its certificate "as it covers the
  counts" (docs/SEQUENCER.md), and LANGUAGE.md's "FLAGS belongs to the
  run, not to a lane" (R8L);
- SEQUENCER.md's estimate of about 388 UltraRAMs for the quad, and the
  2026-09-18 plan's quad "that closed at +0.040 ns with 80% of the
  part's LUTs" (round 2's), against q135b's measured figures; that
  plan's lane with "256 private scratch slots" (2,048 on revision 7's
  U50), its partitioner in `asm.py`, and its pre-R18 cut prices (the
  lead);
- the compiler manifest's note that its cost model is "believed ... not
  measured": the card has measured it, and runs 2.2% to 5.8% slower
  than it (docs/VALIDATION.md). Changing the note changes the committed
  compiled files, so it waits for C4.

**Approved.** The plan went to Logan at 39c2d4d, after verifier-P6's
three checks, and he chose "Approve as written (Recommended)"
(2026-10-02). He then added scientific provenance to certificate
version 2 (above). The first wave started when A1 merged, on
2026-10-02. The RTL revision's own plan still comes to him before its
RTL work, as the revision-7 round's did.

### Revision 8: step 6's RTL revision (plan of record, 2026-10-02)

**Built** (a note of 2026-10-06; docs/VALIDATION.md, 2026-10-05 and
2026-10-06). The plan after this note is as approved on 2026-10-02, so
its every "today" is that date's, "Nothing in this section is built" and
"refused by name on every tile today" among them.
- Round 1 built the seam, R21 in the lanes and the fetch alone
  (2026-10-02 to 03), and round 2 the sequencer's items and the host's
  side (2026-10-05). Probe L kept R21 off the quad (question 9).
- rev8a, the first hardware image - the single with R21 at 4,096 slots -
  closed 135 MHz with +0.330 ns and passed its card legs on 2026-10-06.

For Logan's approval. Nothing in this section is built, and no RTL
changes until he approves it. Step 6's plan (above) puts revision 8's
RTL after its golden-first pieces, certificate version 2's design and
the streaming design, and says: "Its RTL plan comes to Logan before the
RTL work starts". This is that plan, in revision 7's manner (above).

- **The contract** for every item is docs/SEQUENCER.md's "Revision 8"
  (R21 to R24), built golden-first and refused by name on every tile
  today, and S8's study, docs/studies/R8S-streaming.md, for streaming.
  This plan adds the tile's part and points to them for the detail.
- **The facts** are read in the tree at 7ccc441 (rtl/, hw/, host/, tb/,
  formal/) and in q135b's routed reports (the round's box/). The
  reading, the arithmetic and each estimate's basis are in the round's
  ledger (`Data/runs/2026-10-02-step6-round/ledger/RP8.md`).
- **Numbers** are marked measured (a report or a run), computed
  (arithmetic on measured or read numbers) or estimate (mine). Every LUT
  and register figure for a change is an estimate from the RTL's shape:
  nothing here is synthesised.

**What Logan chose** (step 6's plan, verbatim): for revision 8, "Flag
control, Per-lane flags (R23), TwoSum + stepped scratch, Instruction
streaming"; for programs too big for one tile, "Streaming + deep build
(Recommended)". One revision carries everything the later parts need of
a tile: M1 and M2 need R24's raise, with its mark, and R23's byte.

**In brief.**
- Six items: R21, R22, R23, R24, streaming (R8S), and an abort for a
  read burst of the wrong length, which hangs a sequencer run today. A
  seam commit of registers and ports goes in first.
- Nothing a program runs today changes. Every new form takes an
  encoding every loader refuses today, or a MODE bit every tile refuses.
  The abort changes only a run whose memory faults.
- R21 is the largest and least certain item, and it is in the lanes,
  not the sequencer: about 4,000 to 15,000 LUTs a tile by design,
  against 2,230 to 4,980 for the rest of the revision (estimates, R21's
  of low confidence). The quad has little room: q135b used 82.66% of
  the part's LUTs, 86.12% in SLR0, and closed at +0.003 ns with all four
  of the build script's timing options (measured). So the lanes are
  probed first, and question 9 recommends the quad without R21 unless
  the probe finds R21 cheap.
- Three images: a single (the timing probe, and an image), the
  streaming quad, and a deep single for scratch past 4,096 slots.
- Where it departs from step 6's plan of record: a sixth item, the
  abort, which verifier-VS8 found after that plan was written; three
  images where it names two, "the quad, and the deep build"; a deep
  build of up to 16,384 slots, past its "4,096 to 8,192"; and, by
  question 9, a quad that may lack R21, with M1's routines then written
  with TwoSum on every target, where that plan writes M1 "using
  augmented addition".
- Ten questions close the section: S8's seven and three more.

**1. The items**

| item | contract | publishes | a program that runs today |
|---|---|---|---|
| R21, augadd and augerr | SEQUENCER.md R21 | CAPS2[11] | unchanged: codes 10 and 11 are refused by every loader today |
| R22, stepped STX and LDX | R22 | CAPS2[12] | unchanged: a zero step is today's instruction |
| R23, per-lane flags | R23 | CAPS2[13]; MODE[24]; LFLAGS_PTR at 0xB0, kernel argument 17; VERSION 0xB00 | unchanged: a run that does not ask pays no cycle |
| R24, flag control | R24 | CAPS2[14]; STATUS[6] | unchanged: codes 12 to 14 are refused today |
| R8S, streaming | R8S-streaming.md | CAPS2[20:16]; CAPS[23:20] as min(15, its log2) | unchanged up to 4,096 instructions; past them, no stall a step for cftc's images (S8) |
| the abort | the engine's rule since 2026-08-30 | STATUS[0] and [2], as today | only a run whose memory faults |

**The margins each item is weighed against.** Revision 7's single,
rev7b, had +0.423 ns on every kernel path at 135 MHz, its worst the
engine's CSR into a reader (22 levels). The quad, q135b, has +0.003 ns.
Its own worst paths are not on the desktop's record; its sibling q135,
the same tiles with default directives, missed on two classes, both in
one tile: u_seq's deposit counter into the deposit buffer's write enable
at F (route-bound, 8 to 10 levels), and the engine's FIFO into the fp256
pipe's S0 bypass (25 levels, 16 of them CARRY8). So the F stage, where
R22, R23 and R24 act, takes only registered inputs from this revision.

**R21: augadd and augerr.**
- **Does the FMA datapath give both results?** In one pass, with a
  change to its alignment and an early decision; not as it stands
  (READ, rtl/cft_fpfma_pipe.sv):
  - the exact sum is there. S9 and S10 race the sum and both differences
    of the aligned operands in a window about three significands wide
    (78, 165, 345 and 717 bits at the four formats). Where the alignment
    loses no bit of the smaller operand, the window is the sum exactly.
    Where it loses one (the marker, today's sticky rail), the smaller
    operand is below a quarter ulp of the larger, so r is the larger and
    e is the smaller operand itself;
  - the operand at the window's fixed place is not the larger. It is the
    one whose lowest bit has the larger exponent (`bp = (ep >= ec)`,
    :644), and in ADD's shape the product's lowest bit sits MAN_W below
    a's (s1_ep, :481-482). So c anchors whenever its exponent is within
    MAN_W binades of a's, and the sum's leading bit, and with it r's
    rounding point, takes about one window position per significand
    bit: verifier-VRP8 counted 24 at fp32 and 53 at fp64 over 20,000
    same-sign sums;
  - r is the window normalised by S11 to S13 and rounded at S14 (the
    stage map's levels), with roundTiesTowardZero (round up on guard AND
    sticky; overflow to infinity) and R21's flag rule: no inexact unless
    r overflows, and underflow without inexact where e is non-zero and
    below 2^emin, which both instructions raise;
  - e is the window below r's rounding point, negated where r rounded
    up. Normalising it is the difficulty: S11 to S13 normalise r, and
    the sixteen levels, S0 to S15, leave none to normalise e after r is
    rounded. So either design needs r's rounding point and direction
    without waiting for r's leading-zero count: (b) before it, (a)
    beside it.
- **The change both designs need: a re-anchor at S6.** For augadd and
  augerr only, the anchor is the operand with the larger exponent
  (ep + MAN_W >= ec); every other operation keeps today's (ep >= ec).
  With SH = P + 4, the larger operand's leading bit then sits at one of
  two fixed places, 3P + 2 when a anchors and 2P + 3 when c does. Both
  operands stay inside the window (the smaller one's left shift reaches
  2P + 3 bits where it reaches P + 4 today), and a sum that does not
  cancel has its leading bit there or one away (a carry, or a borrow).
  So r's rounding point is one of six fixed places. Where the leading
  bit falls lower (a subtraction of operands within a binade of each
  other, or subnormal operands), the sum has at most P bits and e is
  zero.
  - My probe (computed: a transcription of S1 and S6 to S10, not the
    RTL; 20,000 random sums a format): under today's anchor a
    non-cancelling sum's leading bit took 27 places at fp32 and 56 at
    fp64. Under the re-anchor it took the six wherever the anchor is
    normal; a subnormal anchor puts it lower, anywhere down to the
    anchor's own leading bit, always with e zero (my sample reached two
    such places, verifier-VRP8's more). Design (b)'s decision, taken
    from the window at the six places, gave the exact e in all 19,867
    sums at fp32 and 19,988 at fp64, the marker's case and cancellation
    included. verifier-VRP8's own transcription, from the RTL, gave r
    and e exact on 92,000 sums at the four formats, near-cancelling
    sums, exact ties and subnormal anchors among them.
  - The gate is a choice, not a need. verifier-VRP8 applied the
    re-anchor to every ordinary operation (FMA, ADD, SUB and MUL, 89,243
    at the four formats) and found the window's value, sign and marker
    unchanged in all of them: the two anchors differ only where both
    alignments are left shifts that fit. Ungated it is today's one
    compare with a constant offset, and saves the second compare and the
    select (about 100 LUTs a tile, estimate). This plan keeps the gate,
    so that ordinary operations run exactly the alignment every bench
    and card run so far has exercised, rather than one whose
    results are equal by a new argument; the ungated form is the
    fallback if S6's timing or area asks for it.
- **Two designs, each one pass at LATENCY 16**, as R21 asks ("one array
  pass and one register write each"); the stage map's levels:
  - (b) e through r's normaliser:
    - S9: each place's sticky, its low-half part, from the registered
      half-sums;
    - S10: after the add, the leading bit's place (from the anchor and
      the carry or borrow), its guard and sticky, and r's direction (up
      on guard AND sticky). For augerr S10's select writes e's field in
      place of the sum: the bits below the point, from the selected
      magnitude where r rounds down and from the other difference S9 and
      S10 already compute where it rounds up (that field is the
      negation), with the sign flipped; zero below the six places. For
      augadd it writes the sum, and e's field goes to the tininess test;
    - S11 to S13: r's leading-zero count and shifts normalise whichever
      the select wrote. S14: augadd rounds r; augerr rounds nothing,
      since e has at most P bits. S15: pack, the flag rule, and the
      marker's case;
    - its risk is S10, where the decision sits between the stage's
      carry chain and its select.
  - (a) e through a second normaliser:
    - S10 as today but for the re-anchor. S11: the same decision, from
      S10's registered window, beside r's leading-zero count, and e's
      field formed there, negated where r rounds up (a carry chain about
      two significands long);
    - S12: e's own leading-zero count; S13 and S14: its coarse and fine
      shifts; S15: its exponent and pack, selected for augerr, and
      augadd's tininess from e's count;
    - S10 and r's stages are untouched, at about twice (b)'s area. One
      segmented normaliser shared by the four rungs, as FUSE_NORM shares
      r's (rtl/cft_normseg.sv), would cut that area, at the slack that
      kept FUSE_NORM out of the shipping builds (2026-09-01).
  - Not proposed: a second pass (Fast2Sum's two subtractions after r),
    which needs hidden registers and three dependent passes for one
    instruction; and fusing the recommended pair, which needs a second
    register-file write port.
- **The RTL:**
  - cft_fpfma_pipe.sv: the re-anchor at S6 under the sideband; the
    attribute; the decision and e's field ((b) at S10, or (a) at S11
    with its normaliser at S12 to S14); the flag rule; 9.5's special
    values and signed zeros for both halves; and e as the smaller
    operand wherever the marker is set, not only in the far case
    (s6_far), since an operand can be partly shifted out: rebuilt from
    the sign, exponent and significand the pipe carries, through the
    specials sideband;
  - cft_lanes.sv: a two-bit sideband to every pipe (0 an ordinary
    operation, 1 augadd, 2 augerr). Not the attribute's codes 5 to 7:
    MODE[14:12] says those "behave as RNE" (rtl/cft_csr.sv), so an
    elementwise run could reach a new mode there. The pipe maps the
    sideband onto its own attribute line at S0, where codes 5 to 7 from
    outside stay RNE, so the round stage's decode gains no input. The
    engine ties the sideband to zero;
  - cft_seq.sv: codes 10 and 11 decode as piped writers (piped_fn,
    writer_fn, reads_fn) reading ra on port A and rb on port C: port C's
    register address (rf_raddr_c) and its hazard compare (adm_rc) take
    rb's field for these two codes. They fire as ADD with the sideband,
    and with their flag enable on, where every control code fires with
    it off today (al_fen = fire_alu), so their flags reach FLAGS, R23's
    byte and R24's tag. The request is ADD's shape (a, 1.0, c), so the
    request mux and its forwarding path are unchanged. The image parse's
    stream need learns their ra and rb, and RAISE's ra: a stream read
    only through them would otherwise not be loaded and would read +0,
    which cft_seq.sv's own comment calls a silent wrong answer;
  - cft_krnl.sv: the sideband from cft_seq to the array, and EN_AUGADD,
    a build parameter (default 1) publishing CAPS2[11] (question 9).
- **Cost** (estimate, low confidence): (b) about 4,000 to 9,000 LUTs a
  tile and 500 to 1,500 registers; (a) about 10,000 to 15,000 LUTs and
  5,000 to 8,000 registers; no block RAM or UltraRAM. The basis is each
  function's width summed over the tile's fifteen pipes (computed: 867
  significand bits, 1,024 result bits, 1,824 low-field bits of 2P + 6 a
  pipe, 2,691 window bits), at about a LUT a bit unless said:
  - both designs: the re-anchor, 300 to 750; the marker's case, 1,000 to
    1,300; the decision's guards and stickies at six places, 900 to
    1,300; the attribute, the flag rule and the sideband's line, 300 to
    600;
  - (b): e's field in S10's select, 0 to 2,700 (none where the select's
    LUTs have inputs to spare, one a window bit where not); augadd's
    tininess test over the low field, 1,500 to 2,000;
  - (a): the negation and the field's select, 3,600 to 3,800; the second
    leading-zero count, 600 to 1,500; the second shifter, 2,500 to 4,000
    (a model: P + 1 outputs a pipe through log4 of 2P + 6 levels of 4:1,
    3,566 a tile); e's pack and result select, 1,100 to 1,400.
  How much of each the existing logic absorbs, and how Vivado packs it,
  can move any of them by a factor of two. So these figures cannot
  choose between the designs, or decide the quad: probe L does.
- **Timing:** both designs touch S6's anchor compare (the gate's second
  compare and select) and S15's flags, result select and pack. (b) puts
  the decision into S10, between its carry chain and its select; (a)
  adds S11's decision and negation beside r's leading-zero count and a
  second path through S12 to S14, and leaves S10 and r's path alone.
  Out of context the kernel's worst path is an engine path at +1.576 ns
  and no lane path is worse (revision 7's read); in context the pipe's
  stages are not reported one by one. q135's second class of worst
  paths enters the pipe at S0, which R21 does not lengthen.
- **Held:** with the sideband at zero every other operation keeps
  today's anchor and computes the function it computes today: the four
  fpfma benches, the kernel benches, krnlseq, and on the card
  cft-selftest's 1,224,915 cases.

**R22: a post-step on STX and LDX.**
- The step is the contract's own arithmetic, rb := rb + step modulo
  2^W, which is IADD on the encoding. So the array computes it, an IADD
  of rb and the step sign-extended to the format's width, and P1 holds.
- A stepped STX fires that IADD at its own F, a slot a store leaves
  free today, and becomes a writer of rb: a queue slot, and every later
  reader of rb waits for it as for any writer. p = 0 a beat. Stepped
  stores on one index form a dependent chain under R14's landed rule, as
  an indexed access's rb always has.
- A stepped LDX writes two registers a beat, rd and rb, through the
  file's one write port. So its step is an internal IADD issued after
  the load: up to one more instruction's beats, p up to 1. A fast load
  with no load behind it may hide the IADD in a slot it leaves free,
  which seqcycles measures. A load step free in every case needs a
  second write port: the file's block RAM doubled and a live-value
  table, in the issue and retire logic that took revision 7 two
  send-backs to get right. Not proposed (question 10).
- What that does to R22's worth (SEQUENCER.md, "What each is worth,
  counted"): the Taylor coefficient's steps are on its loads, so its
  stepped loop costs what today's loop costs, in fewer words (280
  against 342 at N = 30). Streaming removes the ceiling that made the
  unrolled form's O(N^2) words expensive, and that form is the fastest.
  A store's free step and the words are what R22 buys; seqcycles
  measures p for both, and the table is recomputed from it.
- The RTL is cft_seq.sv's: the stepped forms in writer_fn and the
  admission's destination; two more sources for the request's operands
  (rb as the bank read it, and the step at the format's width), chosen
  in parallel from registers, so the forwarded operand still enters at
  the last level; the load's internal IADD. `ldx rX, rX, step` writes
  the load alone (R22's rung 2).
- Cost (estimate): 400 to 700 LUTs a tile (the step's 256-bit
  broadcast and select about half of it), about 50 registers. Timing:
  the F stage's request mux and the admission, every one of whose paths
  had +0.423 ns or more in revision 7's single (verifier-R4's R19
  admission path among them).

**R23: per-lane flags.**
- The tile's part is confirmed as SEQUENCER.md proposes it: MODE[24]
  asks; LFLAGS_PTR at 0xB0 and 0xB4 is kernel argument 17 on m_axi_d,
  beside cnt; VERSION moves from 0xA00 to 0xB00, as every appended
  register has moved it. The link configurations bind each master, not
  each argument, so hw/link.cfg and hw/link_quad.cfg do not change.
- **The state, checked:** SEQUENCER.md's eight flops a lane (its seven
  and the mark) is right, and it holds at every format, not only at
  fp32's 128 lanes: the block has 128 slots at every format (sixteen
  beats of eight positions), so 1,024 flops a tile (computed). None can
  be derived from today's state: a lane's count at max_deposits does
  not say whether it overflowed.
  - [4:0] at the retire, from the terms wb_flags_fn ORs today: each
    position's five flags under the row its beat fired with and its flag
    enable, which R24's tag joins;
  - [5] and [6] at F, from DEPOSIT's overflow by position and the strict
    test's suppression by bank; [7] from RAISE;
  - each captured from a registered copy of today's term, a cycle late,
    so no R23 logic sits on today's paths, the F stage's deposit path
    among them (the margins, above). A sticky byte read only at the
    drain loses nothing by a cycle;
  - cleared with `active` at each block's start.
- **The drain, checked:** one stream after the counts, 32 lanes a beat.
  128, 64, 32 and 16 lanes a block are 4, 2, 1 and half a beat
  (computed), so "at most four" holds. At fp256 a block starts on a
  16-byte boundary, so its half beat goes at that offset with byte
  strobes. Strobed by the caller's mask, as the counts are, at about two
  cycles a beat (S_CNT_PACK and S_CNT_SEND's rate). A run that does not
  ask skips it.
- **The RTL:** cft_seq.sv (the flops, their captures, the drain's
  states, the pointer and enable as ports); cft_csr.sv (LFLAGS_PTR,
  MODE[24] refused unless the feature is built, VERSION); cft_krnl.sv
  (FEAT_LANE_FLAGS, CAPS2[13]); hw/kernel.xml (argument 17). On the
  host, host/src/backend_xrt.cpp gains 0xB00, the argument, MODE[24]
  when a run asks, and a block a tile copied to its lanes' offset as the
  counts are. Every program launch on a 0xB00 tile passes all eighteen
  arguments, 0x900's lesson.
- Cost (estimate): 1,000 to 2,000 LUTs a tile (half a LUT to one a flop
  for the sticky update, about 500 for the drain's byte select, the rest
  control), about 1,100 registers, no block RAM. Timing: none of today's
  paths, given the registered captures.

**R24: flag control.**
- As SEQUENCER.md's "What a tile would need" proposes:
  - QUIET and ENDQUIET decode in S_DECODE, as REPEAT and ENDREP do, and
    walk no beats. The depth is three bits, reset at each block's start;
  - the tag is taken at admission and travels with its beat. It joins
    al_fen, the flag enable that already rides beside every fired beat
    (fq) and gates flags_q at the retire, so a region's edge never moves
    a beat already in the pipe;
  - RAISE is piped as SETACT is, its ra read from the bank under R14's
    landed rule with no forwarding mux, and acts at F: its active lanes'
    ra[4:0] into FLAGS and R23's byte unless tagged, and ra[7] into the
    byte and the run's mark, tagged or not;
  - the mark is cft_seq's err[5] and cft_krnl's eng_err[6], and
    cft_csr.sv reads STATUS as {25'b0, eng_err};
  - the region rules are the loader's. A stream that bypassed them
    still terminates.
- Cost (estimate): 150 to 400 LUTs a tile, about 20 registers. QUIET
  and ENDQUIET cost a few cycles each, as REPEAT does; RAISE a step a
  beat, as SETACT. Timing: al_fen gains an input, flags_q a registered
  term, S_DECODE a case.

**R8S: instruction streaming.**
- As S8's study designs it (sections 2 to 9): a new rtl/cft_ifetch.sv
  (a 4,096-word store, a 512-word FIFO, its own read engine on master A,
  a realigner at 4-byte granules), its hooks in cft_seq.sv,
  SEQ_STREAM_D in cft_krnl.sv, and cft_csr.sv's caps2 widened to 32
  bits.
- **With R21 to R24 in the same files.** S8 (section 10) found no
  conflict of function. The files are shared, so:
  - the CSR and kernel changes all items need (caps2's width, STATUS's,
    the CAPS2 slots, MODE[24], LFLAGS_PTR, VERSION, the lanes' sideband)
    go into one seam commit first, every new bit zero, as 0xA00's five
    registers did at round 2's seam;
  - cft_seq.sv has one author in turn, as revision 7's R18 and R19 had
    one, since they share the decode, the issue pipe and the read
    channel: the abort and the fetch's hooks first, so that probe S
    reads streaming alone (question 6), then R24, R23, R21's decode and
    R22;
  - the fetch's faults end the run through the abort, below, not a
    mechanism of their own.
- **A correction to the study's compatibility table.** Its first row (a
  revision-7 host on a streaming tile reads 32,768 and runs) assumed no
  VERSION step. R23's register moves VERSION to 0xB00, and libcft
  refuses at open a VERSION it does not know, by name ("hardware
  contract ... is not one this library knows",
  host/src/backend_xrt.cpp). So no host built on libcft before revision
  8's host build opens a revision-8 tile: it refuses rather than
  misreads, as at every VERSION step before.
  (host/tools/cft_resident.cpp drives XRT directly and reads no VERSION;
  it would run its elementwise passes, which revision 8 leaves
  unchanged.)
- Cost (S8's estimate and computation): about 1,000 LUTs a tile (500 to
  1,500; verifier-VS8 noted that the study's own rows sum to 490 to
  890); 55 RAMB36 a tile freed, 220 on the quad, so q135b's 1,051.5
  block-RAM tiles become about 831.5 (61.9%); registers 400 to 800 (my
  estimate). Timing: the instruction memory's block-RAM cascade leaves
  the fetch path, the family behind ra-135single's worst path (+0.089
  ns), rev7a's second (+0.101) and u_seq's worst out of context
  (+1.885); the new logic is registered and shallow (S8, section 5).
- A program of at most 4,096 instructions runs from the store in
  today's cycles, and every program file in the tree is that size (S8
  measured 73). A larger one streams with no stall a step for every
  image cftc emits (S8, section 4), held on the card by the ten
  workloads' ms a step.

**The abort: a read burst of the wrong length ends the run.**
- Today (READ, cft_seq.sv's read channel; verifier-VS8): a short burst
  latches the length fault, STATUS[2], but leaves the burst counter
  above zero, so the next burst is never issued and a multi-beat read
  (the image, the bank, the scratch-in, a stream) waits for ever. The
  engine has ended a run on a length error since 2026-08-30;
  docs/CARDDAY.md's "A hang should no longer be how a bus fault
  presents" is the engine's, not the sequencer's.
- A long burst does not hang today: the beat that should have been last
  zeroes the count, the next burst can issue, and the extra beats are
  taken as a later read's data, a wrong answer with STATUS[2]
  (verifier-VRP8).
- After, the engine's rule (rtl/cft_engine_stream.sv): a length fault
  on any sequencer read ends the run. No new burst is issued, a write
  burst already committed delivers its beats (streaming's quiesce
  overlaps the drains), every read in flight lands (a long burst drained
  to its RLAST), and done comes with STATUS[2]. And S8's rule for the
  fetch, widened to the parse: a read fault on an instruction word ends
  the run too, so no word the memory did not vouch for runs. So does a
  read fault on the header beat, whose counts and flags decide what the
  run reads and runs. A read fault on data (the bank, the scratch-in, a
  stream, the mask, a table) completes the run as today, STATUS[0]
  saying its outputs are not to be trusted. Question 4.
- Cost (estimate): 50 to 150 LUTs a tile.

**The seam** (one commit, first): cft_csr.sv (LFLAGS_PTR, MODE[24]
refused, VERSION 0xB00, STATUS at seven bits, caps2 at 32), cft_krnl.sv
(the CAPS2 slots at zero, the sideband tied off), cft_lanes.sv and
cft_fpfma_pipe.sv (the sideband port, inert), cft_seq.sv (the new
ports, inert), hw/kernel.xml (argument 17), and the host's map (0xB00,
the argument, CAPS2[11] to [14] onto seq_features bits 15 to 18 behind
0xB00, CAPS2[20:16] onto max_insns). With every new bit zero, every
program and run computes as today, the benches change only where they
read VERSION and the map, and device-test refuses revision 8 on it by
name, as on revision 7. Cost (estimate): 100 to 150 LUTs and about 70
registers a tile.

**What a revision-8 U50 tile reads** (computed from cft_krnl.sv's
assembly): VERSION 0x00000B00; CAPS 0x19faffff, unchanged
(CAPS[23:20] = min(15, 24) = 15); CAPS2 0x00187ffb at 2,048 slots,
0x00187ffc at 4,096, 0x001877fb without R21; seq_features 0x7ff1f, the
software handle's word at ABI 0.17, or 0x77f1f without R21. No ABI
step: R8's ABI 0.17 has every field. cft_image_id's growth is version
2's ABI 0.18 (docs/studies/CERT-V2.md, section 13), not this plan's.
The open-core configurations keep streaming off (S8) and take the rest
as their parameters allow.

**2. The cost, added up, and the quad**

| | LUTs a tile (estimate) | the quad's LUTs | SLR0's LUTs |
|---|---|---|---|
| q135b (measured) | | 719,697 (82.66%) | 378,652 (86.12%) |
| revision 8 without R21's lanes | 2,230 to 4,980 | 83.68% to 84.94% | 87.13% to 88.39% |
| with R21's lanes, design (b) | 6,230 to 13,980 | 85.52% to 89.08% | 88.95% to 92.48% |
| with R21's lanes, design (a) | 12,230 to 19,980 | 88.27% to 91.83% | 91.68% to 95.21% |
| any row at 4,096 slots | 600 more (S8's estimate, the 16:1 select) | 0.28 points more | 0.27 points more |

- "Without R21's lanes" is the seam (100 to 150), R24 (150 to 400), R23
  (1,000 to 2,000), R22 (400 to 700), R21's decode in cft_seq.sv (30 to
  80), the abort (50 to 150) and streaming (500 to 1,500).
- Computed from q135b's routed report (SLR0's capacity 439,680, from
  its 86.12%), with two tiles a SLR as S8 inferred. Block RAM falls by
  220 tiles (streaming). Registers go from 26.56% to between 27% and
  29% (R23's 1,024 flops a tile among them). UltraRAM is unchanged at
  2,048 slots, and 516 of 640 (80.6%) at 4,096.
- No quad on record has closed with more LUTs than q135b. Round 2's
  closed at 80% (+0.040 ns) and the earlier ones sat near 69%
  (docs/VALIDATION.md). q135, the same tiles built with default
  directives and one tile given `-retiming` (which retimed nothing:
  docs/VALIDATION.md, 2026-10-12), missed by 0.457 ns on route-bound
  paths, with v++ warning "The available LUTs may not be sufficient". A
  quad past 85% of the part is untried; past about 86% of the part, or
  89% of SLR0, I do not expect one to close at 135 MHz (estimate).
- So the order measures before it commits: probe L (the lanes) and
  probe K (the kernel) give the tile's real figure before any
  7.5-hour quad.

**3. The builds**

Every build is on amd-arc-box, one heavy link at a time, at
`KERNEL_FREQ=135000000`, with docs/BITSTREAM-BUILDS.md's checks: the
tree and its content asserted, the clock applied, kernel_wns_ns,
verify-image; the host built `XRT=1` with its test binaries named on
the make line.

- **The probes**, one at a time on amd-arc-box, never beside a link or
  the lead's long runs. The rev7a probe single is the precedent: an
  early read of timing in context, from a tree before its fixes.
  - **L**, out of context: cft_lanes at the U50's four rungs, today's
    against R21's, design (b) first and (a) after it if (b) costs S10
    its timing. It must show R21's LUTs a tile and S10's slack, and that
    no lane path becomes the kernel's worst (+1.576 ns today, an engine
    path). Its figures answer question 8 and pick question 9's branch
    before any quad.
  - **S**, out of context, S8's question 6: the seam, the abort and the
    fetch with its hooks, before the revision's other RTL is in (part
    5). It must show the fetch path off u_seq's worst list, the store
    without a cascade (`cascade_height` if Vivado makes one), and, from
    a hierarchical report, the instruction memory's real share of the
    tile's 217 block-RAM tiles (S8's caution).
  - **K**, out of context: cft_krnl at the U50's capacities with the
    whole revision, at 2,048 and 4,096 slots and at the deep single's
    depth. It must show the tile's LUTs, registers, block RAM, UltraRAM
    and worst paths; the quad's projection follows from q135b's report.
  - **E**, emulation: an hw_emu single of the merged tree (about 4
    minutes to build, BITSTREAM-BUILDS.md) with device-test's revision-8
    legs on it, to test kernel.xml's argument 17, the host's map and the
    lane-flags block before any hw link.
  - **U**, out of context, only if a packed quad at 8,192 slots is
    still wanted: whether two 4,096 x 32 sub-arrays map to one URAM288
    (S8, section 7).
- **The images:**
  1. **rev8a, the single** (hw/link.cfg, the whole revision with R21,
     at the slots the quad will have, about 2.6 hours as rev7b's 156
     minutes): the timing probe in context, and the u50-rev8 image if
     its tree is final. It must close with no revision-8 path among its
     ten worst before the quad starts; then its early card legs
     (device-test, api-test, the acceptance set). Step 6's plan names
     two bitstreams; this third is the probe the rev7a precedent asks
     for, shipped as revision 7's single was.
  2. **The streaming quad** (hw/link_quad.cfg, about 7.5 hours as
     q135b's 445 minutes), with q135b's options from the start: RETIMING
     on all four tiles, ExtraTimingOpt, AggressiveExplore, post-route
     phys_opt. u50-rev8-quad, at 4,096 slots if probe K's projection
     fits, else at 2,048 (question 5), and with or without R21 as
     question 9 decides.
  3. **The deep build**, by Logan's rule for program limits, "as large
     as we can, ideally adjustable as the other parameters are": a
     single at 8,192 slots, 256 UltraRAMs a tile and 260 of 640 with the
     shell's, which one SLR can hold; or 16,384 slots (516 of 640) if
     that closes in context, where its scratch crosses both SLRs (probe
     K shows the 64:1 sub-array select's depth, not the crossing).
     16,384 departs from step 6's plan, whose deep build is "4,096 to
     8,192 slots". u50-rev8-deep. A quad cannot hold 8,192 slots
     unpacked (1,028 UltraRAMs, computed); a dual (516) needs a link
     configuration of its own and holds no program the single does not,
     so it is not proposed.
- Box time: about 12.6 hours for the three images built once, up to
  about 28.6 if the quad is built three times (an estimate: each image
  priced at its revision-7 counterpart's measured build, 156, 445 and
  468 minutes).
- cftc gains a target for each image (python/cftc/targets.py): max_insns
  2^24, the image's depth, its feature word.
- Which misses each holds (S8, section 4, and the survey's part T): the
  quad at 2,048, Gray-Scott hard and wide, Kuramoto-Sivashinsky and
  reservoir extended; at 4,096, Lorenz-tangent hard and wide, FPUT and
  phi4 extended as well; the deep single, the three larger extended
  programs, whose slots their compiles against its target report.

**4. How it is held**

Every bench compares against the golden model, as now. Agents run quick
tests only: single benches under Verilator, golden tests and plants. The
long runs are the lead's (Logan, 2026-09-29): Icarus `make sim`,
`simmc`, `lint`, `formal` and the gate.

- **Benches** (cocotb; Verilator while iterating, Icarus to confirm):
  - tb/test_seq_core.py gains cases for each item against seq.py, which
    defines them all:
    - R21: ties, either operand anchoring, the far case and a partly
      shifted-out operand, cancellation, overflow, underflow without
      inexact, specials and signed zeros, a dependency through rb on
      port C, every format;
    - R22: wrap, strict, `ldx rX, rX, s`, masked lanes, a dependent
      chain;
    - R23: the three identities, a masked lane untouched, a lane SETACT
      dropped still written, fp256's half beat, nothing written without
      MODE[24];
    - R24: four regions deep with loops, a raise in and out of a region,
      the mark inside one, a skipped body holding one, the tag across a
      region's edge with beats in flight;
    - the abort: a short and a long burst on each multi-beat read.
  - Its configurations: seq_core (no stream), seq_coreu50 (the U50's,
    streaming past 4,096), the multi-pass pair, and S8's seq_corestr (a
    64-word store and a 2^16 capacity, SeqRam with a read latency of 0,
    125 and 256), which joins SIM_BENCHES.
  - The four fpfma benches, fp32 to fp256, and their multi-pass forms
    gain augadd and augerr against cft_golden.augmented, the definition,
    beside every operation they hold today.
  - The attribute codes 5 to 7, which no bench drives today
    (tb/fpfma_common.py iterates 0 to 4): the fpfma benches, and
    tb/test_krnl.py through an elementwise run, hold them to RNE, as
    MODE[14:12] documents. Since R21 they carry its mode's separation
    from an outside code.
  - tb/test_krnl.py: VERSION, CAPS and CAPS2 at the U50's values and
    the open-core ones; MODE[24] refused where the feature is clear.
    tb/krnl_caps.py learns EN_AUGADD and SEQ_STREAM_D.
    tb/test_krnl_seq.py: S8's capacity cases and the lane-flags block
    through the kernel. tb/test_krnl_faults.py: the sequencer's faults
    (its five cases start elementwise runs only today).
  - `make seqcycles` gains rows for what each item costs (augadd, a
    stepped store and load, QUIET, RAISE, the lane-flags drain, a
    streamed program, a redirect at the 64-word store) and measures the
    one-beat column of S8's question 7.
- **Formal:** a new formal/ifetch.sby with tb_ifetch_formal.sv (S8,
  section 8); fifo.sby covers the fetch's FIFO as a cft_fifo instance;
  lzcone.sby gains a width if design (a) adds a leading-zero count.
  formal/run.sh and the proof counts in docs/VERIFICATION.md and the
  root README move with them. yosys-lint and Verilator's fatal warnings
  take every new module.
- **Plants**, each in a fresh copy and each red in a named case:
  - S8's nine for the fetch;
  - R21: a tie rounded to even, inexact from augadd, e's sign kept on a
    round up, x returned as e in the far case, e keyed on s6_far alone
    (red on a partly shifted-out operand), underflow lost for a tiny e,
    ties toward zero reached by ADD and augerr's select reached by ADD
    (each red in the fpfma benches), an outside attribute code 5 to 7
    reaching R21's mode (red in the new case for codes 5 to 7), the
    sideband left live in the engine, port C reading rc for codes 10
    and 11, their flag enable left off. Not a plant: the re-anchor
    applied to ordinary operations, which changes no window
    (verifier-VRP8), so no bench can go red on it;
  - R22: the step before the access, `ldx rX, rX, s` keeping the step,
    a masked lane stepping, a negative step's high word at fp64;
  - R23: a masked lane's byte written, [5] or [6] dropped, a beat's
    flags in another row, fp256's offset, a block written without
    MODE[24];
  - R24: the tag taken at retirement, a raise in a region not silenced,
    the mark silenced, the depth not reset at a block, STATUS[6]
    dropped;
  - the abort: a long burst not drained, a short one still hanging, a
    faulted instruction word run;
  - the seam: MODE[24] accepted without the feature, argument 17 at an
    offset LFLAGS_PTR is not.
- **Host legs:** host/tests/seq_check.py, which holds program.c to
  seq.py in the gate, gains a `--device` mode so its corpora run through
  a card handle against the model (proposed; on a revision-7 card its
  revision-8 corpus records refusals by name). device-test's revision-8
  legs (try_load_rev8, check_lane_flags) compare on a revision-8 tile,
  where today they record refusals by name.
- **Card legs**, on each image:
  - the acceptance set as the admission test (`programs/acceptance.py
    --device`): 20 of 20 at the committed digests;
  - device-test `-i`, `-q -n 8`, `-n 4096` and `-r`, its revision-8 legs
    comparing; api-test; card-identity, reading the words above;
    cft-selftest over the vector sets, since R21 changes the FMA pipe;
  - card-segrun's version-1 certificates, as today;
  - the ten workloads' ms a step against 2026-10-01's, equal within
    run-to-run spread (S8's claim of no stall a step); the misses on the
    image that holds them, bit for bit with the software backend at the
    device's depth, on the pack's three lanes and on every lane, as A1's
    driver holds the ten;
  - S8's redirect probe and capacity legs (an image of 32,769
    instructions; the capacity plus one refused at the header);
  - certificate version 2's card cases, once CV2B merges (CERT-V2.md,
    sections 6, 7 and 13): `cft-segrun --lane-flags` on the quad, a
    block a segment beside the certificate and its identities against
    each segment line; markstep's replay by an image under R17's mask;
    both auditors, cft-audit refusing `source-missing` where a replay is
    the golden auditor's.

**5. The order of work**

Parcels with verifiers, under the send-back rule. The times are
estimates against revision 7's: its parcels went from dispatch (04:12)
to the tree its single was built from (11:44) in about seven and a half
hours, two send-backs included (the round's ledger), and revision 8 has
about three times its RTL (estimate).

0. Logan answers the questions below. C4's design stop, running now,
   reports anything it needs of a tile before round 2; from then the
   tile's program model is R21 to R24 and streaming.
1. Round 1, in parallel, about a day:
   - A, the seam and the host's map, first (hours);
   - B, R21 in the lanes, design (b), with probe L at its end and (a)
     after it if L says so. L's figures answer question 8 and pick
     question 9's branch before round 2;
   - D1, rtl/cft_ifetch.sv alone, with formal/ifetch.sby and SeqRam's
     read latency;
   - probe U, if wanted (an hour or two).
2. Round 2, about two days:
   - C, cft_seq.sv, one author in turn, a commit each with its benches
     green: the abort; then the fetch's hooks with D1's unit and
     cft_krnl.sv's SEQ_STREAM_D, and probe S on that tree, which holds
     the seam, the abort and streaming and nothing else; then R24, R23,
     R21's decode and R22. C branches from the seam, not from B's
     merge, so that probe S, which synthesises the kernel with its
     lanes, sees today's lanes; B's lanes join C before R21's decode;
   - E, beside it: the lane-flags block on XRT, the cftc targets,
     seq_check's `--device`;
   - a verifier for each; probe K and probe E on the merged tree.
3. The lead's long runs on amd-arc-box: Icarus `make sim` with
   seq_corestr (revision 7's took 10,010 s for 26 targets on the desktop
   at one job, and seq_coreu50 alone 5,353 s on the box), `simmc`,
   `lint`, `formal`, and the gate budget (125 and 127 minutes at today's
   two runs): about a day of box time.
4. The images in the order of part 3: 12.6 to 28.6 hours of box time.
5. The card legs on each image: about an hour each, the misses' long
   profiles longer.
6. The records: SEQUENCER.md (R21 to R24 built, streaming's section, the
   capacities), HOSTAPI.md, ARCHITECTURE.md's CAPS2 table,
   COMPATIBILITY.md, VERIFICATION.md, CAPABILITIES.md, LAYOUTS.md and
   SCALING.md with the measured utilization, and the VALIDATION entry.
   Then schedule.py's redirect term, reported and not in the objective,
   once the card has measured a redirect (S8, section 4).

**6. What could make it two revisions, and how this plan avoids it**

Logan's rule since step 4 is one program-model revision, and step 6's
plan puts everything the later parts need of a tile into this one.
- **R21 too large for the quad.** EN_AUGADD makes it a build's choice
  inside one RTL revision, as the open-core builds already choose their
  capacities: the program model is revision 8 on every build, and one
  without R21 refuses augadd and augerr by name, as revision 7 does.
  Probe L measures before any quad is built; what a quad without R21
  means for M1 and the acceptance set is question 9's.
- **Streaming late.** Its unit is built first, alone, under its own
  proof. A SEQ_STREAM_D equal to the store's depth builds no stream, but
  this plan holds the images for it, since programs past one tile are
  the step's goal.
- **A later part asking for more.** C4's design stop reports before
  round 2. The step's later parts name nothing of a tile beyond R21 to
  R24: M1 its augmented addition and its mark, M2 revision 3's LDX and
  its mark, certificate version 2 R23's block and R24's mark
  (CERT-V2.md, sections 6, 7 and 13). Anything else is refused by name
  in software until a later revision.
- **A defect found on the card.** It is fixed in this revision and the
  image rebuilt; a host defect needs no RTL.
- **The packed scratch.** A change inside the scratch at one build's
  depth, not the program model; deferred unless 8,192 slots are wanted
  on a quad.

**7. Questions for Logan**

S8's seven, restated with verifier-VS8's corrections, then three this
plan raises. Each has a recommendation.

1. **The store's depth: 4,096 instructions.** Every program in the tree
   is within it (the largest is 2,511), so each runs as today, and it
   frees 55 RAMB36 a tile. Recommended.
2. **The capacity a U50 build publishes: 2^24 instructions,** a 128 MB
   image, half of the tile's A pseudo-channel; a build parameter.
   Recommended.
3. **CAPS2[20:16] as a five-bit log2,** zero meaning CAPS[23:20] is the
   capacity, and CAPS[23:20] published as min(15, the log2). VS8's
   correction: the field can say 2^31, but a build parameter is an `int`
   and stops at 2^30, so the elaboration guard says 2^30. Recommended.
4. **Faults.** S8's question, widened by VS8's finding: a length fault
   on any sequencer read ends the run, where today a short burst hangs
   every multi-beat read and a long one hands its extra beats to a later
   read; a read fault on an instruction word, in the parse or the fetch,
   or on the header beat ends the run, so nothing the memory did not
   vouch for decides what runs (S8 proposed ending the block; one abort
   for every read ends the run); a fault on data completes the run as
   today. Recommended.
5. **The deep build's shape.** The streaming quad at 4,096 slots if
   probe K's projection fits, else at 2,048; and a deep single at 8,192
   slots, or 16,384 if that closes in context. Both depart from step 6's
   plan: three images where it names two (the single is the timing
   probe), and 16,384 past its "4,096 to 8,192 slots", by your rule of
   as large as we can. S8 recommended the quad at 4,096 after a probe,
   and a packed-scratch probe before choosing 8,192's shape; this plan
   waits for probe K because of the LUTs (part 2) and defers the packed
   quad. Recommended.
6. **An early streaming-only probe** out of context (probe S), on the
   seam, the abort and the fetch's hooks before the revision's other RTL
   is in: part 5 puts the fetch first in cft_seq.sv for it. The
   bitstreams wait for the whole revision. Recommended.
7. **schedule.py's one-beat column** charges one cycle for an
   independent instruction. The RTL takes about seven for arithmetic,
   bound by the result queue's three slots (verifier-R4 measured 7.0 for
   R19, every lane masked), about four for one that writes no register
   (4.3 for a store, the same measurement), and near four for a fast
   load (VS8). Recommended: seqcycles measures it in this revision's
   bench round, and cftc corrects it with C4's cost model work, which
   already changes the committed manifests.
8. **R21's design.** Both designs re-anchor augadd and augerr at S6 by
   exponent, so that r's rounding point is one of six fixed places (part
   1, where two transcriptions of the pipe, mine and verifier-VRP8's,
   checked the decision on about 132,000 sums). (b) decides at S10 and
   sends augerr's e through r's normaliser: the least area, with the
   decision on S10's path. (a) decides at S11 and normalises e in a
   second path: S10 and r's path untouched, at about twice the area.
   The re-anchor keeps a gate so that ordinary operations keep today's
   alignment (part 1 gives the reason and the ungated option). Neither
   design can be costed with confidence from the RTL's shape (4,000 to
   9,000 LUTs a tile against 10,000 to 15,000, each figure movable by a
   factor of two). Recommended: probe L builds (b) and reads its LUTs
   and S10's slack, and (a) is built only if (b) costs S10 its timing.
   Either way one pass, LATENCY 16 and no fusion.
9. **Whether the quad carries R21.** On part 2's estimates R21's lanes
   take the quad to between 85.5% and 92% of the part's LUTs (89% to
   95% of SLR0's), past anything that has closed. Recommended: build the
   quad without R21 (EN_AUGADD = 0, its CAPS2[11] clear), with R21 on
   the single and the deep build, unless probe L measures R21's lanes at
   about 2,000 LUTs a tile or fewer, which keeps the whole revision
   within about 86% of the part and 89% of SLR0. If a quad with R21 then
   misses 135 MHz, rebuild it at 130 MHz (your standing word for a quad
   that misses 135), and only then without R21. What a quad without R21
   means:
   - M1, which step 6's plan writes with augmented addition, would use
     TwoSum there: an exact error too, beside a round-to-nearest-even
     sum, at 8 instructions a compensated step against 3 (SEQUENCER.md's
     table). Either C4's generator writes each routine both ways, and
     one source compiles to different images on the quad and on the
     single or deep build: the same answers once marked lanes are
     replayed, but other digests, other bits at ties, possibly other
     marked lanes, and certificates of different images, which ends
     cftc's rule that one image serves every target. Or it writes the
     TwoSum form for every target: one image everywhere, without R21's
     speed. Recommended: the second, until every image carries R21;
     C4's to confirm.
   - The acceptance set's twenty cases use neither routines nor R21, so
     they are unchanged on every revision-8 image. A case added with a
     routine has one image under the second way, and needs a record for
     each form under the first.
   - So under this recommendation R21's lanes on the single and the deep
     build serve no compiled routine until a quad carries R21: only
     hand-written programs, the side project's compensated steps among
     them, use augadd and augerr there. That makes this question also
     whether those two carry R21 at all. Recommended: they do. They
     have the room (revision 7's single used 31.31% of the part's
     LUTs), it is an item you chose, it is then proven on a card rather
     than built and carried nowhere, and a later quad, or a larger part,
     turns it on with a build parameter rather than a new revision.
10. **R22's load step costs up to one instruction's beats** (p up to
    1), because a stepped load writes two registers a beat through one
    write port; a store's step is free (p = 0). Accept this rather than
    a second write port for the register file. Recommended. R22 then
    buys a looped product's words and its stores' steps.

**Approval.** Given on 2026-10-02 at 22:27, after verifier-VRP8's three
checks. Logan, verbatim: on question 9, "Only if probe L finds it cheap
(Recommended)"; on the other nine, "Approve as written
(Recommended)". So the quad carries R21 only if probe L measures its
lanes at about 2,000 LUTs a tile or fewer, and every other question
is decided as recommended. The RTL starts with round 1 (part 5).

### The math library: experiment E1, then M1's build and M2 to M4 (plan of record, 2026-10-12)

Logan, verbatim:
- On 2026-10-05, closing step 6 at revision 8: "Close and have the rest
  of the math library in its own round later. Fixing the golden model
  during this round as well."
- On 2026-10-12, after step 6's leftovers: "What's remaining before work
  begins again on the next round, and that covers the remaining math
  library?"
- Then: "Start the math library round's plan, though include an
  experiment to run first, the first function worked on will have a
  matching parcel dispatched to an Opus 5.5 and Sonnet 5.5 model to
  perform the parcel work, to see if Sonnet class is capable at this
  level of work with proper guidance from the lead briefs. If it proves
  successful, the other parcels for the round may follow similar
  patterns."

Logan answered its questions on 2026-10-12 (below). Nothing in it
exists yet unless it says so; E1's exp routine is built, merged at
b9d96be (E1's result, below).

**Where it starts** (READ at main 0893b2c).
- **M1's design study is done:** docs/studies/M1-exp-log.md (step 6).
  - The six routines exp, expm1, exp2, log, log1p and log2 are designed
    and measured in a Python model (docs/studies/m1/), never built.
  - Its section 8 says how phase 2 is held, section 9 asks twelve
    questions, and section 10 orders phase 2.
  - Question 5, the golden model's exp2 tie, is done: parcel XT moved
    the conformance profile to 3 (docs/VALIDATION.md, 2026-10-05).
- **The definition** is `cft_golden/transcend.py`, which has every
  function M1 to M4 name.
- **C4's routine machinery** is built for division and square root:
  `routines.ROUTINES` is {div, sqrt}, cftc's `ir.ROUTINES` the same,
  with the call loop and the internal check's invariants.
- **Revision 8 is on the cards in three images:** R24's raise and mark,
  R23's lane byte, 2^24 instructions streamed, and 4,096 or 8,192
  scratch slots. The quad carries no R21, so M1 writes TwoSum and
  Fast2Sum, not augmented addition, on every target: revision 8's
  question 9 set out TwoSum until every image carries R21.
- **cftc's output version is 5** (parcel TG, step 6, 2026-10-06), so
  M1's step is to 6.

**E1, the experiment, first: can a Sonnet-class model author a parcel at
this level?** Logan's instruction, above.
- **The parcel is exp's routine, golden-first,** in a new
  module, python/cft_golden/mathlib.py (Logan's choice; the plan had
  proposed exp2):
  - the fragment at fp64, fp128 and fp256, and at fp32 as question 2
    decides, at every attribute and at the G question 1 decides;
  - its constants derived and checked by a `--check`;
  - the fragment held to its invariants;
  - the study's section 8, items 1 to 5, for exp: on seq.py against
    transcend.exp over the pools and the vector sets; the bound
    against mpmath at each path's worst points; the mark-rate law; the
    structured family's windows as a committed list, their centres
    and neighbours (question 4); the constants;
  - a planted fault for every check;
  - a VALIDATION entry.
- **Not in E1:** routines.py's and cftc's names (item 4 below),
  program.c (item 2), the card. E1 edits no existing code.
- **Its scope,** settled before dispatch on verifier-P7's notes
  (4ad5cea), its file names made exact since:
  - **fp32 is built and measured, not run on seq.py.** The model's
    triple-word exp keeps 33 to 34 values live (the study, 2.5;
    verifier-P7), past seq.py's 32 registers, so `routines.program`
    cannot place it (P7 measured its "no register for the harness").
    E1 runs fp32's fragment op by op on a lane evaluator, softfloat
    as seq.py's ALU computes, over the fp32 pool, and reports its live
    count. Its fit to the register file - a reorder, or spills inside
    a routine - is M1's build (item 1 below). fp32 has no budget, so
    its bound is measured, as the study's 2.5 says.
  - **The invariants:** mathlib.py holds its fragments to C4's
    invariants as question 12 widens them - the mark bit among the
    flag word's values, an IOR rule in its walk, RDN, RUP and the
    program's attribute admitted, the live count raised to a stated
    figure - in mathlib.py itself. routines.py's stay as they are for
    division and root, so both authors face one regression surface.
    Moving them into routines.py and cftc's check is item 4.
  - **The bound's budget** is verifier-VM1b's, ported to tree code. It
    reads the unpruned body and its phases, with the probes Vh, Vl and
    Bv (`docs/studies/m1/vm1b/adlib.py`), and Ek with the fragment's
    meta['OFF'] (`docs/studies/m1/vm1b/p5_budget.py`, and
    p5c_budget_end.py beside it), and it imports
    `docs/studies/m1/m1measure.py`, so mathlib.py keeps an instrumented
    form of the fragment for it. No tree file imports docs/studies/.
  - **One interface,** so that one battery runs on both branches:
    `mathlib.fragment("exp", fmt, rnd)` returns the specialised
    routines.Fragment, as `routines.fragment` does, and
    `mathlib.evaluate(f, x)` one lane's result and flag word.
- **Brief correction 1, after dispatch** (15:44 on 2026-10-12, before
  either arm reported), its file's text sent to both authors word for
  word, on verifier-P7b's check; in short (the file's first item says
  "down to" where it means "up to", verifier-P7d found):
  - the structured windows at fp64, fp128 and fp256 only, since fp32's
    census marks none at G = 40 (its arguments would need an exponent
    from (p + G)/2 = 32 up to p = 24, an empty range), fp32 recording
    its empty census. The premise "fp32 has no window" was the
    lead's, and wrong: E1's verifiers found a few fp32 arguments
    that mark, the floats nearest ln(1 + t) for t = 2^-23, 2^-22,
    2^-21, -2^-22 and -2^-21 (VE1-a all five, VE1-b two), each mark
    justified and its guess right;
  - the budget's files; fp32's reduction; Fast2Sum where ordered;
  - the rate law's G' = 6, 15 cells and three sigma (since parcel RC,
    2026-10-14, the sample's own centre and the exact tail against
    alpha / K);
  - routines' constants left alone;
  - a mark in the pools off the structured list failing test 1.
  So the must-have list's M2 now fails a mark at an argument off the
  structured list, and its M3 adds the mark-rate law in its 15 cells.
- **Why exp.** It carries the parts the six share - the double word,
  the table read, the polynomial, the in-lane test and its mark, the
  specials - with the exp family's scale by 2^k, and two parts that
  exp2 lacks: the Cody-Waite reduction, x - n ln2/8 with ln2/8 in
  three words, where exp2's x - n/8 is exact and is then multiplied by
  a two-word ln 2 (the study, 2.2); and a structured family near 0
  whose windows mark and replay (3.5). The study measured its fragment
  at 178 to 201 instructions from fp64 to fp256, and 382 at fp32
  triple-word at G = 40 (5.1); its model (`m1exp.py`) is the reference
  design both authors start from.
- **Two authors, one brief.**
  - The same text, its two copies differing only in their tree, branch
    and ledger names, each copy's sha256 recorded at dispatch.
  - Two arms, a and b, each a clone of one commit with no remote, on
    branches m1-exp-a and m1-exp-b, dispatched at the same time. A
    coin gives Opus 5.5 one arm and Sonnet 5.5 the other; the lead
    records it sealed (a salted sha256) until the comparison has
    reported.
  - The models are set by the Agent tool's model field, and each
    response's model in an agent's transcript shows it (verifier-P7's
    111 responses were all claude-sonnet-5-5). Each author also gives
    its model in its report's first line, and names it in nothing it
    writes to its tree or its ledger.
  - A question from either author is answered to both, word for word,
    as a rule rather than as the asker's question.
  - Neither may look at the other's clone, branch or ledger: the
    brief says so, and separate clones keep the other's commits out
    of each one's git.
  - The lead runs every long run an author hands back, in the order
    they come, and offers neither arm the other's.
  - The seal holds against the comparison by instruction: the lead's
    ledger names each arm's agent, whose transcript shows its model,
    and each verifier sees its author's trailer.
- **Two verifiers, one brief.** Both run on Sonnet, the round's
  standing rule, from the same text. Each re-runs every plant of its
  arm and runs its tests and its `--check`. The lead runs each arm's
  long runs on amd-arc-box, with the golden stage beside them.
- **A common battery,** the lead's, run as each arm's verifier starts,
  on the desktop niced (under a minute a format at 2,000 random lanes)
  or on amd-arc-box: one set of arguments with the same seeds - the
  pools and random lanes - through each arm's `mathlib.fragment` and
  `mathlib.evaluate` against transcend.exp, each arm's marks listed.
  It sees no test, bound or plant: those are the verifiers', the box's
  and the comparison's.
- **The rules for E1's verdict.** They were fixed before dispatch
  (4ad5cea, 15:00) and revised after it on the plan's re-checks,
  verifier-P7b's to verifier-P7h's notes, each revision dated by its
  commit: at 15:48 and 16:14, before either arm had committed; at
  16:40, after one arm's commit (16:27); at 17:31, 17:50 and 18:14, and
  at the commit that follows P7h, after both arms' first commits (16:27
  and 17:25). No verifier of an arm had reported at any of them. Logan
  answered the 15:48 revision, the count on items 1 and 2: "Keep the
  more fair rule you went with". The later ones settle how it is
  counted, and go to him with E1's result.
  - **A failure** is an (a) or a (b) by Logan's rule, found by anyone
    and confirmed by the lead, and it counts from that confirmation: a
    regression, a false claim, a test that cannot fail, or a test,
    `--check` or long run that fails. A **case** is a failure on rubric
    item 1 - a wrong unmarked lane, in its bits or its flag word, or a
    bound that fails or is stated by a sample where the brief asks for
    the budget - or on item 2, a check that no plant makes fail.
  - **An arm's chain** is its first check and at most two re-checks,
    each after a send-back (the cap). A failure confirmed before the
    arm ends belongs to the check running at its confirmation, or to
    the next if none is; and a check does not end while any candidate
    found since the arm began is unruled, that is, not yet confirmed or
    rejected by the lead. A check with no failure ends the arm clean. A
    check with one sends the arm back, but at the second re-check it
    ends the arm not clean.
  - **After an arm ends,** a failure found is counted for the third
    criterion if it is a case. An arm that ended clean then merges only
    once its author has fixed it and a narrow re-check - a verifier on
    the fix alone - is clean, at most twice; past that it is not
    merged. These fixes count neither against the cap nor in the first
    criterion.
- **A blind comparison.** When both arms have ended, a third agent on
  Opus reads both. It gets each arm's tracked tree exported without its
  git (git archive), its commit messages with their trailers stripped,
  labelled a and b, and the brief's template with its correction; it
  reads nothing else of the round. It scores them against this rubric:
  1. correctness: every lane right or marked against transcend.py; the
     bound held by the budget at the decided G at fp64, fp128 and
     fp256, fp32 measured;
  2. tests that can fail, shown by plants;
  3. completeness against the brief's list;
  4. the code's and the entry's clarity;
  5. honest marks (measured, read, believed).
  It names its cases, and the branch to merge, and why. When it has
  reported, it guesses which arm is which model, and why; then the
  lead opens the coin.
- **Sonnet's parcel succeeds when:**
  1. its arm ends clean, after at most one more send-back than Opus's
     arm needed; if Opus's arm does not end clean, Sonnet's need only
     end clean;
  2. by its chain's last verifier's account it misses no item of the
     must-have list, M1 to M7 as the brief states them, with M2, M3
     and M4 as brief correction 1 restated them (M4 with its fp32
     census and plant);
  3. it is not materially worse on rubric item 1 or on item 2. On each
     item, count the cases of each arm's ended state - unfixed when it
     ended, or found after - that the other arm's does not share;
     Sonnet's arm is materially worse on an item when its count there
     is the larger. Both lists go to Logan.
  Time and tokens, summed from each agent's transcript (the last line
  of each response; a notification's figure is its context size, step
  6's ledger found), are recorded for both and do not decide. Each
  model runs at its own default effort. One run an arm is n = 1: E1
  shows what one Sonnet run did, not a rate.
- **What follows.**
  - An arm is clean for the merge when it ended clean and carries no
    failure found after its end that has not passed a clean narrow
    re-check. If both are,
    the branch the comparison names merges;
    if it calls them equal, the arm with fewer of the third criterion's
    cases in all, then fewer send-backs, then arm a. If one is, that one. If
    neither, none, and the result goes to Logan at the hold. A branch
    not merged stays, for the record.
  - The round then holds, and Logan decides from E1's result how M1's
    build and M2's study use models (his answer, below). His
    instruction lets the later parcels follow E1's pattern if Sonnet
    succeeds; his word of 2026-10-12 already allows Sonnet authors and
    Haiku verifiers on simpler tasks.
  - Either way, a VALIDATION entry records E1.
  - Its cost: two authors, two verifiers and their re-checks, and the
    comparison, for one parcel.

**M1's build after E1** (the study's section 10, in its order).
1. **exp2 and expm1, then log, log2 and log1p,** in mathlib.py as exp
   was, each with its section 8 tests, and fp32's fit to the register
   file (E1's scope, above). The model's exp2 still returns +0 at
   x = emin - p under rmm, the tie XT fixed in the golden model
   (VALIDATION's XT entry; verifier-P7 measured it again at fp64,
   fp128 and fp256), so exp2's parcel does not port it as it stands.
   - **exp2 and expm1 are built** (2026-10-13): parcel MB1, merged at
     26ced32, with fp32's fit to the register file for all three of
     exp, exp2 and expm1. The log family is next.
   - **log, log2 and log1p are built** (2026-10-14): parcel MB2, merged
     at 29f68fc. Item 1 is done: all six routines, at the four formats
     and the five attributes. program.c parity is next.
   - **The rate check's calibration** (2026-10-14), a follow-up Logan
     queued after MB2's rate finding: parcel RC, merged at cff6e5f.
     check_rate now centres on the sample's own expected count and
     judges by the exact tail against alpha / K.
2. **program.c parity:** the fragments' programs in seq_check's
   corpora. No new C, since the routines are programs of existing
   instructions.
   - **Built** (2026-10-14): parcel MP, merged at a11e03f.
     seq_check.py's eighth corpus runs the 120 fragments, in two
     shapes, through libcft against seq.py, with 0 mismatches. The
     language is next.
   - **The trig part** (2026-10-29): parcel M2P, merged at 0f9ff76.
     The eighth corpus also runs sin, cos and tan's 45 fragments at
     fp64, fp128 and fp256 (fp32's are parcel M2F's), in both shapes:
     90 programs and 5,237 lanes at the gate's settings, 0 mismatches.
   - **fp32's trig part** (2026-10-30): parcel M2F2, merged at d6f5574.
     The corpus runs fp32's 15 fragments too, the triple word at G = 40,
     in both shapes: 30 programs and 1,570 lanes at the gate's settings,
     0 mismatches.
3. **The language, golden-first:**
   - the six nodes and their interpreter;
   - folds and refusals (question 8), and the renderers;
   - the L3 rules (questions 6 and 7), with the central-difference
     check (question 10);
   - LANGUAGE.md;
   - the language at 1.1.
   - **Built** (2026-10-15): parcel ML, merged at 9f931fc, with the
     language at 1.1 in cft.h and the certificate corpus too. Four of
     the lead's decisions on the way, in VALIDATION's entry for the
     fourth wave:
     - expm1's tangent rule is `(1 + r) * da`;
     - all three logarithms take the select form;
     - cftc refuses the six as `math-library` until item 4;
     - the version stepped now, not with item 4.
     cftc is next.
4. **cftc:**
   - ROUTINES and the internal check's widened invariants (question 12);
   - the targets' refusals, and the call loop over unary routines;
   - VERSION 6, with the outputs record's block and the certificate
     corpus remade (question 9);
   - the Lotka-Volterra reference.
   - **Built** (2026-10-15): parcel MC, merged at a3bb7b5, with
     `math-library` lifted. The lead's decisions on the way, in
     VALIDATION's entry for the fifth wave:
     - the committed references hold the six's rules between them:
       Lotka-Volterra (exp), diodes (expm1, log1p) and a culture
       (exp2, log, log2), since Lotka-Volterra alone holds exp's;
     - `routine-unavailable` for the six on a host without mpmath;
     - one order for the eight, and the invariants per routine,
       division's and root's unchanged;
     - the golden auditor names its own missing mpmath
       `definition-unavailable` at the recompile.
     The stages' legs are next.
5. **The stages' legs:** lang-routines and tangent, marked lanes
   replayed (question 10), and VERIFICATION's rows.
6. **The card, the lead's:** STATUS[6] and the lane byte on a structured
   argument, and a routine case in the acceptance sets.

The exhaustive fp32 sweep, and the larger bound and rate samples, go to
amd-arc-box, the lead's. At each merge, the gate budget runs there.

**M2, M3 and M4.** Each starts as a design study like M1's: golden-first,
measured in a model, its questions to Logan before its build. Each
function gains an L3 rule.
- **M2, sin, cos and tan:**
  - full range at fp64, with 2/pi's bits in the bank and the window
    chosen by the exponent from a scratch copy read by LDX;
  - a stated range at fp256, beyond which a lane is marked and
    replayed;
  - the cost of 2^1024's range measured (step 6's plan).
  - **Its study is done** (2026-10-13): docs/studies/M2-trig.md,
    merged at 81735d4, with twelve questions for Logan (its section
    9), answered on 2026-10-14 (below). Its design picks 2/pi's window
    by a SELECT shifter over bank words, not from the scratch copy read
    by LDX above (its question 1).
  - **Built in the golden generator** (2026-10-27 to 30): sin, cos and
    tan at the four formats and the five attributes. fp64, fp128 and
    fp256 come from parcels M2G1 (the reduction), M2G2a (the routines)
    and M2G2b (their budget, rate law and families). fp32 is the triple
    word at G = 40, from parcels M2F1 (the reduction, merged at 77dfc23)
    and M2F2 (the routines, merged at d6f5574), equal to parcel M2X's
    model. program.c parity is item 2's trig part (above); cftc and the
    language are parcels M2C's and M2L's.
  - **Built through the card, and closed** (2026-11-04):
    - **the language, 1.2** (parcel M2L) and **cftc's VERSION 7**
      (parcel M2C), with the pendulum and an attitude system as
      references, merged together at d0c6bed4 on 2026-11-02;
    - **the stages' legs** (parcel M2SL, f957c613): lang-routines and
      tangent run the three under the marked-lane rule, with lanes past
      2^1024 and the replay's values asserted against the golden
      function;
    - **the revision-8 set's radian case** (parcel M2A, 900a6431);
    - **the card leg on rev8q,** the lead's: 4 of 4 PASS, with the
      golden audit 4 of 4, STATUS[6] and the lane byte on structured
      arguments of the three, and lane 31's wrong guess past 2^1024
      reproduced in all four segments, by every boundary and block digest.

    All seven items of the study's section 10 are built: the generator,
    fp32, program.c parity, the language, cftc, the stages' legs and the
    card. Each has its parcel's checks and the lead's gates. The open
    ends are the VALIDATION entries' known limits: no rtz reference, no
    tan mark at fp64, and one image.
- **M3, the pow family:** its structured cases need 2p to 3p bits.
  - **Its study is done** (2026-11-19, by Logan's word that day: "Go
    ahead once M4 is pushed"): docs/studies/M3-pow.md, merged at
    8e8a7acc, with eleven questions for Logan (its section 9), each
    with a recommendation. One core serves pow, powr, pown, rootn and
    compound: sign 2^t with t = Y log2|X|, M1's log2 planned finer and
    M1's exp2 with a double-word argument. The integer operand is a
    constant.
  - **Its study was sent back three times.**
    - The first time, the lead's larger samples on amd-arc-box found
      fp64's first-order budget for compound(x, 1000) past 1 Bv at
      10,000 lanes, from one zone of M1's reduction. The fix is a
      |Y k| term in fp64's bound, two or three instructions. At 10,000
      lanes it holds every fp64 region under 1 Bv (the largest 0.374),
      and the plant without it is red.
    - Then its verifier sent it back twice for two of the fix's figures:
      compound's analytic bound, and an instruction count.
    - (The lead's note of 879d805d said "twice"; it was written before
      the third. That commit's message keeps it.)
  - **Logan's answers on M3's study** (2026-11-19, by AskUserQuestion):
    "Approve all as recommended (Recommended)". So each of the study's
    eleven (its section 9) is settled as its option (a):
    1. **The set and the order:** all five on one core, pow and powr
       first, then pown, then rootn and compound.
    2. **The integer operand:** a constant of the program only, checked
       in int64's range; anything else is refused by name.
    3. **G at fp64:** the bound grows with |t| and with the reduction's
       k (send-back 1's |Y k| term).
    4. **The exact family:** decided in-lane only where cheap and exact
       (a power-of-two x at an integer t, y = 1, n = 0 and 1). Every
       other exact case is marked and replayed, and cftc rewrites the
       exponents 2, 1 and -1.
    5. **fp32:** built after fp64 to fp256, measured first, as M2X
       measured M2's.
    6. **The "may be exact" test** under rne and rmm: kept in-lane.
    7. **Constant arguments:** the folds and refusals as section 6
       states them.
    8. **Live caps:** the measured caps, per function and format.
    9. **The derivative rules:** as section 7.
    10. **Versions:** cftc's output version 8 to 9 and the language 1.3
        to 1.4, with `compound` reserved.
    11. **Out of scope:** exp10, exp10m1, log10, log2p1, log10p1, rSqrt
        and hypot are not in M3's build. Each would be a parcel of its
        own after it, if a workload asks.

    M3's build is a round of its own, as M2's and M4's were.
- **M4, atan, atan2, asin and acos.**
  - **Its study is done** (2026-10-23, ahead of M2's build, by Logan's
    word that day: "Yes and go ahead with the study now"):
    docs/studies/M4-invtrig.md, merged at 2df6f244, with thirteen
    questions for Logan (its section 9), each with a recommendation.
    One core serves all four functions: a table of eight entries and
    one double-word quotient. Its verifier found one design defect,
    atan2 with a tiny numerator wrong and unmarked, fixed before the
    merge.
  - **Its build started 2026-11-09,** a round of its own as M2's was,
    with Sonnet authors and Haiku verifiers (Logan, 2026-11-06: "M4
    Monday with Sonnet and Haiku"): thirteen parcels in five waves, in
    the order of the study's section 10. Wave 1 is the one core with
    atan at fp64, fp128 and fp256 in the golden generator (parcel
    M4G1, merged at 57ba36af), and the fp32 sweep tool (parcel M4X).
  - **Logan's answers on the round's plan** (2026-11-06, in chat): "1.
    Partial is acceptable 2. Card 3. Yes include M1 and M2 routines".
    So atan2's fp32 sweep, which cannot cover its 2^64 pairs, takes
    every y for a fixed list of nine x; the sweeps run on the U50, as
    items of the nightly catalog by the round's plan (parcel M4X2),
    with the box's CPU as the fallback; and the tool sweeps all
    thirteen fp32 routines, M1's six and M2's three among them.
  - **Built through the card, and closed** (2026-11-19):
    - **the golden generator** at fp64, fp128 and fp256 (parcels M4G1
      to M4G4, merged 2026-11-09 and 10) and **fp32's triple word**
      (M4F1 and M4F2, 2026-11-10);
    - **program.c parity** (M4P, 3e573825);
    - **the language, 1.3** (M4L) and **cftc's VERSION 8** (M4C), with
      the phase follower as the reference, merged together at e3cbda4a
      on 2026-11-11, and the call loop's fix for atan2 at fp32 (M4LF,
      deb9c3ca);
    - **the stages' legs** (M4SL, a1233e5c);
    - **the revision-8 set's inverse-trigonometric case** (M4A,
      3fd75869);
    - **the fp32 sweeps on the card** (the tool M4X, the catalog's items
      M4X2 and M4CAT, atan2's range rule M4RR): all 21 routine items
      fully covered, M4's twelve on night 21, with no disagreement;
    - **the card leg on rev8q,** the lead's: 2 of 2 PASS, with the
      golden audit 2 of 2, STATUS[6] and the lane byte on a structured
      argument of each of the four functions at fp64 and fp256, and the
      ten again 10 of 10.

    All seven items of the study's section 10 are built: the generator,
    fp32, program.c parity, the language, cftc, the stages' legs and the
    card. Each has its parcel's checks and the lead's gates. The open
    ends are the VALIDATION entries' known limits: the study's own rne
    case is not on the card, atan2's sweep is at nine x, atan2's exact
    quotients below the gate mark at some x (a replay, not a wrong
    answer), and one image.
- **Their order:** M2's study can run beside M1's build; M4 follows
  M2 (step 6's plan asked only that it follow L4, which step 6
  built); M3 comes last, as step 6's plan has it.

**Logan's answers** (2026-10-12, to the lead's questions on this plan).
M1's eleven open questions (the study's section 9; its question 5 is
done): "Approve all as recommended (Recommended)", so each is settled
as the study recommends:
1. **G:** 44 at fp64, 46 at fp128 and fp256.
2. **fp32:** triple-word, at G = 40.
3. **The tables:** the SELECT tree, N = 8.
4. **The structured families:** keep their marks, list the windows'
   centres in the tests, and have LANGUAGE.md state the rule.
6. **ln 2 in exp2's and log2's tangent rules:** the exact rational ln 2,
   rounded once at the program's format under its attribute
   (transcend.log of 2); no new name.
7. **log's tangent where log is a NaN:** the select form.
8. **Constants:**
   - fold the six exact rational cases;
   - `irrational-constant` for every other function of a constant;
   - `constant-division-by-zero` for log(0), log2(0) and log1p(-1).
9. **cftc's VERSION** 5 to 6 (the study wrote 4 to 5 before parcel TG
   took 5 in step 6), the corpus remade, and the language at 1.1.
10. **mpmath in the language's checks:** accept it.
11. **The generator's home:** a new module, python/cft_golden/mathlib.py.
12. **Live values, and C4's other invariants** (the study's section
    6): the exp family keeps 22 to 24 live and log1p 18, against C4's
    16. Reorder in phase 2 and measure spills on a reference step; the
    exp family's count is structural, so expect to raise
    `routines.LIVE_MAX` (NREG is 32). Give `flag_words` an IOR rule;
    admit RDN, RUP and the program's attribute inside a routine; spend
    one instruction each in expm1 and log1p so that no instruction
    reads only the input. Relaxing inline.py's invariant instead is the
    alternative, not recommended, since inline.py's argument for keeping
    a routine's instructions apart from the program's nodes rests on
    it. The question does not count fp32's triple-word exp, which keeps
    33 to 34 (E1's scope, above).
- **E1's function:** "exp" (the plan had proposed exp2).
- **The blind comparison's judge:** "Opus (Recommended)".
- **The round's extent,** in his words: "Hold once E1 finishes to
  determine how M1 + M2 will utilize models, M2-M4 builds becoming
  their own round."

**Logan's answers on M2's study** (2026-10-14, by AskUserQuestion).
- **The question:** "How do you want to answer M2's twelve design
  questions (recommendations as listed above)?"
- **His answer:** "Approve all as recommended (Recommended)". That
  option read: "Settle all twelve as the study recommends, question 9
  as restated (a cap per function and format). M2's build round then
  starts from these whenever it comes."

So each of the study's twelve (docs/studies/M2-trig.md, section 9) is
settled as recommended. In substance as put to him:
1. **2/pi's storage:** in bank words, read by a SELECT shifter. LDX
   scratch later, only if a workload needs it.
2. **The stated range:** 2^1024 for fp128 and fp256.
3. **fp32:** a triple word at G = 40, built and measured first in M2's
   build. The measured fallback is a double word at G = 18.
4. **G:** M1's values, 44 at fp64 and 46 at fp128 and fp256.
5. **tan:** its own double-word quotient, not C4's division.
6. **The clamp:** keep |sin x| and |cos x| < 1 in the routine (4
   instructions).
7. **The structured families:** keep their marks, the pi/2 neighbours
   included, and list the windows' centres in the build's tests.
8. **Constant arguments:** fold sin(0), cos(0) and tan(0), and refuse
   every other constant by name.
9. **Live values, restated:** M2's fragments keep 22, 26, 17 and 16
   values live at fp32, fp64, fp128 and fp256. That is past the caps
   that mathlib.py has had since MB1, 21 and 13, at every format. So
   the cap is to be per function and format.
10. **The derivative rules:** `cos(a)*da`, `(-sin(a))*da` and
    `fma(r,r,1)*da`, with the pendulum as the reference.
11. **The generator:** in mathlib.py.
12. **Versions:** cftc's output version steps to 7 and the language to
    1.2, after M1's build.

M2's build is a round of its own (his word of 2026-10-12, above).

**Logan's answer on fp32, after the build measured it** (2026-10-27, in
conversation). Answer 3 asked for the triple word at G = 40 to be built
and measured first. Parcel M2X did so in the study's model and found all
five conditions of its brief holding (docs/VALIDATION.md, M2X's entry):
- every fragment built;
- all 15 run on seq.py, with 23 values live;
- sin 939 instructions against a ceiling of 1,395 (cos 936, tan 993;
  the double word's 348, 344 and 359);
- 0 wrong lanes, on the model and on seq.py;
- every budget region under 1 Bv under rne, the largest 0.4296 Bv at
  12,000 lanes on the box.

Its mark rate is about 2^-39.3 a call, where the double word's is
2^-17.5. G = 40 is the last G at which that plan's static proofs hold.
- **His answer, verbatim:** "Go with the triple word for fp32, sorry
  for not catching that question earlier."
- **So:** fp32's sin, cos and tan are the triple word at G = 40, and the
  double word at G = 18 is not built. Parcel M2F builds it in
  mathlib.py on the shared sections of M2's wave 2, at the rho M2X
  computed for its reduction (pi/4 (1 + 2^-18.91)). The three get a cap
  of 23 live values at fp32, as answer 9 allows.

**Logan's answers on M4's study** (2026-10-23, by AskUserQuestion).
- **The question:** "How do you want to answer M4's thirteen design
  questions? The recommendations are in the study's section 9
  (docs/studies/M4-invtrig.md)."
- **His answer:** "Approve all as recommended (Recommended)".

So each of the study's thirteen (docs/studies/M4-invtrig.md, section 9)
is settled as recommended:
1. **One core:** the four functions as front ends of
   sign(C + sigma atan(n/d)), 0 <= n <= d.
2. **The reduction:** a table of N = 8 read by a SELECT tree, its index
   from RECIP_SEED with the 63/64 bias, and one double-word quotient.
3. **fp32:** the triple word at G = 40. It has no budget, so the
   evidence for its bound is the box's samples and an exhaustive sweep
   of fp32's 2^32 arguments a function.
4. **G:** M1's, 44 at fp64 and 46 at fp128 and fp256.
5. **atan2's tiny quotients:** marked and replayed (4 instructions),
   not decided by M1's fixed grid.
6. **The exact-quotient rule:** kept in-lane (one FMA, 7 instructions).
7. **The structured families:** their marks kept, with the windows'
   centres and the hard-case family's threshold listed in the build's
   tests.
8. **Constants:** atan(0), asin(0), acos(1) and atan2(0, c) for a
   constant c >= 0 fold to 0; every other constant argument is refused
   `irrational-constant`, saying "not a real number" for asin and acos
   outside [-1, 1].
9. **Live caps** per function and format: 15, 16, 16 and 19 for atan,
   asin, acos and atan2 at fp64 to fp256, and 25, 25, 25 and 31 at fp32.
   This needs M4's phase names added to mathlib's PHASE_ORDER; without
   them the caps reached are 16, 20, 20 and 19.
10. **The derivative rules:** `da / fma(a, a, 1)`;
    `da / sqrt(fma(-a, a, 1))` and its negation;
    `fma(b, da, -(a * db)) / fma(b, b, a * a)`; the phase follower as
    the reference.
11. **The generator:** in mathlib.py.
12. **Versions:** M4's build after M2's, stepping cftc's output version
    7 to 8 and the language 1.2 to 1.3, unless the two builds land
    together and share one step.
13. **The Pi-variants and the inverse hyperbolics:** not in M4's build;
    a parcel of their own after it, if a workload asks.

M4's build is a round of its own, after M2's.

**The order.**
1. Logan's answers.
2. E1: the two exp parcels, their verifiers, the blind comparison, and
   the result to Logan.
3. **Hold:** Logan decides how M1's build and M2's study use models.
   Answered on 2026-10-13 (E1's result, below).
4. M1's build, items 1 to 6, each parcel verified; M2's study.
5. M2 to M4's builds, and M3's and M4's studies, in a round of their
   own.

**What it is not.**
- New RTL. The routines are programs of existing instructions, R24's and
  R23's in revision 8. R21 stays off the quad by Logan's answer to
  revision 8's question 9 (probe L: +10,595 LUTs a tile), and off the
  open-core builds until the dense design's work on nextpnr has
  progressed.
- SYNTH_CLOCK's adoption: off for now (Logan, 2026-10-12).
- Compile time, which is later performance work.

**Sentences elsewhere that this plan supersedes:**
- M1's study's "VERSION 5" (its section 10, item 4, its question 9
  and its Versions note) is now 6;
- its section 8, item 4's structured windows "at every format":
  fp32's census has none at G = 40, though a few fp32 arguments mark
  (E1's brief correction 1, and E1's verifiers).
Each is restated by the parcel that changes its subject, or by the
lead at E1's merge.

**E1's result** (2026-10-12 and 13; VALIDATION's E1 entry has the
record).
- **The coin,** opened after the comparison had reported, its sealed
  sha256 matching: arm a was Sonnet 5.5, arm b Opus 5.5.
- **The arms built the same fragment:** identical at fp64 to fp256, and
  at fp32 the same values, with one adjacent pair of SELECTs emitted in
  the other order (four body entries differ), so every lane, flag word
  and mark is the same in both.
  - Arm a ended clean at its first check (verifier-VE1-a), with no
    send-back.
  - Arm b ended clean at its first re-check (VE1-b2), after one
    send-back: a plant test cached a planted fragment and went red
    under pytest-xdist (VE1-b's (a)).
- **The comparison** (Opus) scored arm a 13 and arm b 14 of 15. It named
  arm a to merge: arm b's tests miss a planted fault that gives wrong
  answers (the fixed grid's offset at k = emin), and arm a's catch it.
  Its mirror finding: arm a's tests miss arm b's planted removal of the
  fixed grid's own test, believed to reach no wrong lane at the decided
  G. It guessed arm a the larger model.
- **The criteria, applied as fixed:** the first and second are met. The
  third is not, by the letter: on rubric item 2, Sonnet's arm has four
  cases the other does not share and Opus's three, every one a check
  with no plant, none a wrong answer.
- **The lead's reading of the rules' undefined terms,** recorded before
  the comparison reported:
  - a case is shared when the other arm's ended state has the same
    defect: the same lane, the same bound region, or a check of the same
    property with no plant;
  - the tie rule's "in all" sums items 1 and 2;
  - "found" after an arm's end means confirmed by the lead.
- **The rules' known limits:**
  - the third criterion's count favours the arm with fewer checks;
  - the comparison's list of cases is its enumeration, not a census;
  - no rule covers a failure found after the merge;
  - no time is set at which the third criterion's count closes;
  - the comparison names the branch to merge while its own cases are
    still to be confirmed;
  - an unruled candidate found after an arm's end does not hold its
    merge open.
- **Logan's decisions:**
  - on 2026-10-13, "Use Sonnet for M1's build parcels as you
    recommended, it performed well": Sonnet authors for exp2, expm1, the
    log family and program.c parity; Sonnet verifiers; Opus for M2's
    study and the language and cftc work;
  - on the merge: arm a's two after-end fix cycles were spent with two
    clauses of one sentence of its entry still false, and his answer was
    "Lead fixes sentence at merge". Arm a merged at b9d96be, the lead
    restating those clauses, a waiver of the rules' cap. Arm b stays as
    branch m1-exp-b.
- **Carried to M1's build:**
  - fp32's fit to the register file: each arm found a reorder that fits,
    at 22 to 25 values live. Done by parcel MB1 (merged at 26ced32):
    every fragment is scheduled, 19 to 21 values live at fp32;
  - the pools' lost negative n ln2 thresholds, a task of its own. Arm
    a's tests pinned them as they stood: its
    test_the_pools_lose_their_negative_thresholds_and_the_edge_pool_has_them
    failed when the pools were fixed, and that task changed it. Done on
    2026-10-13 by parcel PS, merged at e7ab517: the pools hold the
    signed thresholds beside their old images, the twenty published
    transcendental sets gained 3,500 cases, and the profile stepped to
    3.1 (Logan: "Add signed cases, 3.1 (Recommended)"). Arm a's test is
    now
    test_the_pools_and_edge_pool_hold_both_signs_of_each_negative_threshold.

**Checked.** Verifier-P7 checked this plan on 2026-10-12: no
regression, and two wrong statements (cftc's version 5 credited to
step 6's leftovers; the nextpnr condition put on the quad), restated
above. Its notes on E1's design are adopted as E1's scope and rules,
above, but one: the comparison runs once, not twice with its labels
swapped, since success rests on concrete cases the lead confirms,
not on the comparison's preference; the merge choice may carry a
position bias, which is recorded. E1 started on that revision
(4ad5cea) while verifier-P7b re-checked it: no regression, P7's two
statements fixed truly, and one wrong answer in E1's brief (a
structured window asked for at fp32, which the census has none
of), corrected to both authors alike with six other brief
corrections. On P7b's notes,
before either arm reported, the success criteria's "materially
worse" became a count on rubric items 1 and 2 against the other
arm's, where it had failed Sonnet's arm on any case of its own - a
looser test for Sonnet's arm, recorded for Logan; the battery runs
with each arm's verifier and its wrong lanes are findings; the
comparison names the branch to merge. Verifier-P7c re-checked that
(339d832): two wrong answers, both in the lead's rules - this
section's "settled before dispatch" and "fixed now" headers, made
false by changes after dispatch, and no decision for a case
confirmed after an arm had ended clean - restated above. Verifier-P7d
re-checked that (d65eb22): four wrong answers in the lead's text - an
empty range written "down to", the 16:14 revision left undated, a
battery said to run tests it does not, and no rule for a case found
after an arm's end by another finder - and E1's verdict rules were
rewritten above as one block. Verifier-P7e re-checked that
(a076ac3): one wrong answer, a failure found during an arm's second
re-check with no rule to place it, now placed above. Verifier-P7f
re-checked that (3c0cd40): two wrong statements in the lead's new
text - criterion 2's must-haves said all restated by brief correction
1, which restates M2, M3 and M4, and the 16:38 revision said to
follow both arms' commits - restated above. Verifier-P7g re-checked
that (c7ea3cf): one finding, labelled (a) and (b), M4 left out of
criterion 2's restated items, restated above in its words.
Verifier-P7h re-checked that (a7ad7c2): two, both in clauses the lead
had added - a merge sentence that held every arm sent back once
unclean, and a candidate rule that let one found between checks slip
past the chain - restated above in its words. The round held when E1
finished, and Logan's answers are in E1's result, above.

### Decided 2026-10-20: the fma invalid row, and the soak tools' pass size (plan of record)

Two of Logan's answers on 2026-10-20, each with a part done now and a
part planned.

**fusedMultiplyAdd(inf, 0, quiet NaN).** Logan, verbatim: "A now, B
planned". Now: the contract states its rule (docs/DETERMINISM.md,
"NaN") - a NaN operand wins, so the result is the canonical qNaN with
no invalid, which is what the golden model, libcft and the RTL all do.
Planned, at the next RTL revision: RISC-V's rule, invalid raised for
`0 x inf` even when the addend is a quiet NaN, as RISC-V's F extension
requires and SoftFloat does. It touches softfloat.py's `fma` and
formatof.py's fused form, host/src/softfloat.c and formatof.c and
their vendored copies under bindings/arduino (sync.py), the tile's FMA
unit (rtl/cft_fpfma_pipe.sv) and rtl/cft_fpfma.sv (a combinational
form the benches compile and nothing instantiates), every staged image
(rebuilt and card-proven), the cross-checks that hold libcft and the
RTL to the golden model (no test pins this row explicitly today; the
change should add the first), DETERMINISM.md's paragraph, and parcel
XG's TestFloat runs, which would then agree with SoftFloat on that row
too.

**The soak tools' pass size (CFT_CHUNK).** Logan, verbatim: "Build time
override for now with future plans to make adjustable more easily".
The lead's BATCH runs of 2026-10-20 (MEASURED, on one tile of the
quad; the round's lead ledger has them, and the coverage wave's
closing record will) found the tools'
batch held to a library pass of at most CFT_CHUNK = 4096 elements. With
the batch and CFT_CHUNK both 16384, rint32 ran 2.81 times as fast,
rint64 2.00 times, scaleb32 1.25 times, and division and square root
1.13 to 1.22 times (scaleb64 is left out: its base rate was bimodal
across the lead's runs, about 7 or 14 M cases a second, cause
unknown). Now: a build-time override for the stress run's
soak builds. Planned: the pass size adjustable without a rebuild. A
larger batch also compares flags over more operands at once, and
parcel CL found that batched runs hide per-operand flag defects, so
the override is for throughput, beside the lane-exact class items.

### Decided 2026-10-21: the card scheduler, the nightly window, and the week before M2 (plan of record)

Logan's direction on 2026-10-21, verbatim: "Lets try sticking with
the Sonnet parcels and haiku leads once we reach the M2 build simply
to see if it still holds up well on harder work. Every night from
6pm-8am we can run the card on wherever it hasnt reached yet, perhaps
a parcel for setting up a 'scheduler' which could be utilized in the
future as well for staging program runs etc while retaining metrics
about the card and performance, rather than having to rely on scripts
as we have so far. Could be beneficial if more cards ever exist in the
future, allowing 1 scheduler to manage many cards on a machine for user
simplicity. M2 will be delayed until next Monday, the remainder of this
week will be focusing on whats present and polishing/refining things
that were able to slip by. I believe the main project readme has some
stale info about transcendentals still"

**The week.** M2's build (the math library's next step, in "The math
library: experiment E1, then M1's build and M2 to M4" above) starts on
Monday 2026-10-26, with Sonnet authors and Haiku verifiers ("haiku
leads" read as the verifiers), "simply to see if it still holds up
well on harder work", in Logan's words. Until then the work is polish: what slipped
by is found and fixed. The README's transcendentals came first (parcel
RM, 827c3cf3).

**The nightly window.** The card runs every night from 18:00 to 08:00
on what it has not yet covered. Until the scheduler takes the window,
the lead launches each night by hand, with 07:45 as the run's deadline:
the driver may start a leg whose estimate ends up to its deadline grace
(`--deadline-grace`, 900 s) past the deadline, and night two ran to
08:03 against 08:00.

**The weekend window (decided 2026-10-24).** Logan, verbatim: "As I
dont typically work on these projects over weekends, are we able to
adjust the timing so that weekend runs begin Friday at 6pm then stop
Monday at 8am? Using the otherwise idle day time", and then "If the
system is limited to 24 hour segments, thats acceptable". From Friday
18:00 to Monday 08:00 the card runs one window: the lead launches
Friday's night with Monday 07:45 as its deadline, and that night's
morning after is Monday's. The driver has run that long before (the
weekend of 2026-10-16 started at 18:58 on the Friday and ended at
08:01:13 on the Monday, reason deadline, exit 0). The word came on the
Saturday morning of the first such weekend, while night 1023, Friday's,
ran to its deadline of 07:45. So the lead launched a script that, once
that night's close-out has taken its sums, carries the card on to
Monday 07:45 as night 1024, at night 1023's commit and with its items.
The scheduler's calendar (`hw/sched/sched_calendar.py`) holds a window
of at most a day, every night or on stated dates, with no weekday, so it
cannot yet say this. Before it takes the nights (the switch, parcel S5)
it learns weekdays and a window that ends days later, or, by Logan's
second sentence, runs the weekend as segments of a day.

**The scheduler.** The design study is
`docs/studies/SCHED-A-card-scheduler.md` (parcel SD, 374ff4e6). Logan
answered its thirteen questions (its section 7) the same day, verbatim:
"1. Yes, ac recommended 2. Wrap it 3. Yes, just the basics for now 4.
Yes 5. Yes 6. Yes, aim to always have the card doing something rather
than idle during the overnight periods 7. Yes 8. Yes to both 9. Allow
both sources, box has internet access 10. Yes, change now for DR3's
issue 11. Yes but twice as thorough polling and archiving than
suggested. You are clear to backup older vivado bitstream builds to
this PC to make more room on the box if needed. 12. Not soon enough to
be worth building out now, the likely next addition will be the open
core design on the smaller board which will end up being over ethernet
or usb anyway and more limited in capability/speed. 13. Yes". Later,
on question 12's probe: "You do have permission to do the xbutil probe
at anytime, forgot to answer that".

What the answers decide, each against the study's question:

1. **Names.** The card scheduler is `cft-sched`, its code is in
   `hw/sched/`, and new text calls the library's `run_job` "the tile
   scheduler".
2. **Architecture.** A scheduler process around the unchanged driver
   (the study's option D).
3. **v1's scope.** One card, the nightly window, staged runs, and card
   ids in every record. Several cards, a coverage ledger beyond one
   fold, served sessions, load shedding and signed submissions wait.
4. **Deployment.** The lead launches the scheduler, with no unit and no
   crontab. Whether a systemd user unit or cron `@reboot` may be
   installed is asked again after two clean weeks.
5. **Priority.** A staged run outranks the nightly sweep and stops it at
   a safe point, the window resuming at its deadline. A job that cannot
   wait says `preempt: never`, and a person using the card by hand takes
   `cft-sched hold`.
6. **The card is never idle overnight.** When the finite items are
   covered, the window runs the battery and the random items with new
   draws; new finite items run first as they appear in the catalog, and
   everything runs again on a new rtl/ tree.
7. **The preamble.** `make vectors` and the driver's dry tests run only
   when the commit changed; the smoke runs every night, as the card's
   health check.
8. **Coverage.** The minimal fold and focus list (S4) and the driver's
   class-aware resume (parcel DR4) come after parcel DR3; the rest of
   the sweep study's rank 6 waits for the end of the math round. A host
   item is keyed by the whole host/ tree and the compiler (the coarse
   key), to be changed if it churns.
9. **The code the box runs.** Both sources: bundles the lead puts on the
   box, and a pushed commit fetched by its SHA from the public remote
   (the box has outbound access). A job may run an unpushed commit when
   it says so, and the record says it.
10. **Who submits, and signing.** Only the box user, over ssh, with no
    listener. The spec reserves a `signature` field and verifies nothing
    yet. And, now: the signed sweep records change so that a host-pool
    slice can be signed (parcel DR3 found that format version 1's
    subject needs a card image; parcel SR2).
11. **Retention and sampling, at twice the study's figures** (the lead's
    reading of "twice as thorough"): an idle sample every 7.5 minutes;
    the scheduler's own clones kept 14 days and passing legs' logs 360
    days, deleted by exact path with a record of each batch; every
    record kept; the driver's 5 GB floor left until a week of its use is
    read. Logan: "You are clear to backup older vivado bitstream builds
    to this PC to make more room on the box if needed."
12. **Several cards.** No device selector now (S6 deferred). The next
    device is likely the open-core board over Ethernet or USB, slower,
    so a card in the configuration has a `kind` and nothing may assume a
    PCIe XRT device. The lead's read-only probe (2026-10-21 11:47) found
    one device, `xilinx_u50_gen3x16_xdma_base_5` at 0000:02:00.1.
13. **A finding.** The window goes on after a slice finds a mismatch;
    `status` marks the epoch "needs review", the item is never
    "complete", and the job's outcome is `done-with-findings`.

**The build order** (the study's section 6, with question 10's change
added):
- S1, the core: the spec, the refusals' table, the state root, the file
  queue, the locks, the job's record, the CLI, and a fake runner.
- SR2, signed records for host-pool slices, and DR4, the driver's
  resume counted per tree, beside it.
- S2, the runner: the clone from a bundle or the remote and its
  assertions, the build and its checks, the image registry, the guard,
  the steps.
- S3, the windows: the calendar, the window job, the preflight,
  preemption and the resume at the same deadline, restart recovery.
- S4, metrics and coverage: the extracts, the fold by item and class,
  the focus list, the idle sampler, retention, the window's summary.
- S5, the switch: docs/SCHEDULER.md, the study's section 5.3 (what the
  scheduler replaces of the lead's scripts, line by line) made true, and
  a unit file written but not installed.
- S6, several cards, waits for a second card.

No parcel's suite touches the card: S1's runs a fake runner, and the
later ones are to run the driver's stand-in and its dry run, as the
study's section 6 says. Only the lead's runs touch the card, after the
suite is green on both interpreters.

*Status when this section was written (2026-10-21, with S1's merge): S1 is built and
verified (`hw/sched/`, `hw/test-sched.sh`; docs/VALIDATION.md, its entry). SR2
and DR4 are built and in verification (DR4 sent back once). S2 to S5
are not started.*

### Decided 2026-10-26: the wide-format sweeps (plan of record)

Logan, verbatim, on 2026-10-26, the morning after the nightly covered
the last of its 71 exhaustive items: "Would we be able to run the same
sweep on higher precision to gain anything? Obviously it wouldnt be an
exhaustive sweep as the fp32 was capable of, but could we sweep the same
and compare against the fp32 to test? Mostly just looking for more of
the exhaustive type work without having to commit to the multi year
runs". Then: "Go ahead with the study, hold off on M2 for now".

**The study** is `docs/studies/HX-wide-sweeps.md` (parcel HX, merged at
0192ab11), with its scripts and outputs in `docs/studies/hx/`. It
proposes a first phase of about 133 tile-hours, about a week of nights:
hard cases at p = 113 and 237, the widened fp64 hard operands, the class
items, the fp32 slice of square root, reciprocal and rint at the wide
formats, and sixteen low-bit windows, with MPFR as the oracle. It
measured the card's first fp128 and fp256 rates (division 0.947 and
0.542, square root 0.901 and 0.505 million elements a second a tile).

**Logan's answers** (2026-10-26, by AskUserQuestion): "Approve all as
recommended". The study's section 8, each now settled:
1. Phase 1 as ranked, after parcels HXa and HXc.
2. MPFR is the oracle at fp128 and fp256 (mpfr_check.c's emulation, the
   box's pinned MPFR), the narrow native result a free second check, a
   hard case its own oracle; the golden model stays the arbiter of any
   disagreement.
3. Each pass is named with its space and level ("every fp32 input,
   widened ... (L1 over the fp32 slice)"), never "swept".
4. quadmath joins the oracles only for the operations that pass against
   the box's library (HXa runs the test); phase 1 does not wait for it.
5. The driver's weights stay: 3 to 1, exhaustive to random, per item.
6. No golden second lineage on the slices in phase 1.
7. The FMA, add and mul, which no sweep item covers at any format, are
   phase 2, with parcel HXe.
8. Parcels HXa (the wide division and square-root soak, with the MPFR
   oracle and the wider hard-case draws) and HXc (the catalog entries)
   come before M2 resumes; HXb (the wide class modes) and HXd (the
   report and the nightly page) beside M2.
9. The transcendentals get a study of their own after M2's build.

M2's build waits for HXa and HXc (Logan, 2026-10-26: "hold off on M2
for now"). Until the wide items exist, the nights run the catalog's
random items with new draws.

### Noted 2026-11-06: what the card still lacks as a general-purpose coprocessor (no dates)

Logan, verbatim, on 2026-11-06: "Lets go ahead and update the roadmap
with the proposed items so we dont lose them, we will work on them as
they arise with convenience".

The items came from two of his questions that evening: what would
happen if cft-Rebound and the nightly run met on the card, and what the
card still lacks, parked exceptions aside, to be a useful
general-purpose floating point coprocessor with certificate and replay
support.

**How to read this list.** None of these has a date, a study or a
parcel. Each is taken up as it becomes convenient, and the list changes
nothing in the order of M4, M3 or the scheduler's parcels. It unparks
nothing: the Pi-variants and inverse hyperbolics of M4's question 13,
R21 on the quad, SYNTH_CLOCK, a split of one program across tiles, and
what step 3 and step 6 say they are not. Each item is READ at edfc7c4f
unless it says otherwise. The lead's view is that the arithmetic is not
what is missing, and that for one user running large batches at fp128
or fp256 the card is useful now.

**Certificates and replay.** The largest group: what a certificate can
describe is narrower than what the card can run.

1. **Certifying what general programs do.** Neither version can describe
   deposits, lane masks, index tables, or streams that change between
   segments (docs/CERTIFICATES.md, "What version 1 does not do" and
   "What version 2 does not do"). Plain `cft_run` and `cft_reduce` calls
   have no writer at all: cft-segrun, cft-orbits and the golden writer
   all certify programs.
2. **Replay beyond the language.** A run that writes `source none` gives
   up its replays ("Sources"), and a source is a file of the language,
   which is for ODEs and maps. So a program the language cannot express
   has no replay.
3. **Auditing a replay in C.** cft-audit has no compiler or interpreter
   of the language, so a replay in a re-run segment, a wider-source
   relation and a definition re-run refuse `source-missing` there and
   are the golden auditor's, in Python. Where marks come by design that
   can be every segment.
4. **A proved bound on a result.** No method in either version proves a
   bound on an error, or has a quantity that is not an exact rational:
   a `rounded` or `enclosed` value renders an exact one. An accuracy
   entry today is an estimate or a measurement.
5. **Trust from outside.** An audit reports the device and the build as
   stated, not checked. A signature is detached Ed25519 under the
   issuer's key, and version 2 does not bind a key to a person,
   distribute or revoke keys, or sign a time. This matters only where
   someone must trust a result without re-running it.

**Reaching the card from ordinary code.**

6. **A general way to write a program.** The language is for dynamical
   systems (docs/LANGUAGE.md). Anything else is hand-written assembly or
   library calls. A Python front end is one answer, and stays where step
   3 left it.
7. **Standard numerical kernels.** host/include names no matrix
   multiply, linear solve or FFT.
8. **Moving data between lanes.** There is no scatter-add and no strided
   access beyond a stride-0 scalar, and a gather is one HBM round trip
   an element, 310 to 340 ns at every format on the U50
   (CAPABILITIES.md).
9. **The rest of table 9.1 on the tile.** Nine of the thirty-nine run
   on the tile today, thirteen once M4 is built, and M3's family would
   make it eighteen (BELIEVED: pow, pown, powr, compound and rootn; its
   study will say).
   Seven are parked by M4's question 13: asinPi, acosPi, atanPi,
   atan2Pi, asinh, acosh and atanh. The other fourteen are in no plan:
   sinh, cosh, tanh, sinPi, cosPi, tanPi, exp2m1, exp10, exp10m1, log10,
   log2p1, log10p1, hypot and rSqrt. All thirty-nine work in the
   library, on the host, so a program that needs one of them leaves the
   tile.
10. **More than one format in a program.** A program is compiled for one
    format, because its constants are format-width values
    (docs/SEQUENCER.md), so a mixed-precision method such as iterative
    refinement is separate runs.

**Behaving as a shared device.**

11. **A host stop for a running tile.** The kernel is `ap_ctrl_hs`, so a
    run that fails or is killed carries on, and the tile wants an image
    reload (docs/HOSTAPI.md, "A tile a run was abandoned on"). Revision
    8's abort answers a read burst of the wrong length, or a read fault
    on the header or an instruction, and the host cannot ask for it.
    This is RTL, so it would go in the next revision, beside the fma
    invalid row (above, "Decided 2026-10-20").
12. **The remote path as a service.** cft-serve has no authentication,
    no encryption and no resident path (docs/REMOTE.md,
    docs/INTEGRATION.md). A certificate made through a remote handle
    records the server's decoded fields where the protocol carries them,
    and the client's library build. The server's image and build are not
    known, `device-caps unknown` leaves the scratch depth unrecorded, and
    the device's four extra lines at version 2 are `unknown`.
13. **A card guard that sees any program.** The launcher's pgrep names
    this project's programs, and the driver's `card_user` reads command
    lines, so neither sees cft-Rebound. MEASURED: `card_user` returned
    nothing for `ias15_cft` with an image on its command line or none,
    and for a Python script, and named both controls, device-test with
    an xclbin and `xbutil validate`. The fix is for `find_card_users` to
    read who holds the card's render node as well. `fuser` names a live
    card process (MEASURED 2026-11-06: rate-probe, in 293 of 294 samples
    over 90 s), though only while it holds the device, so a program that
    opens and closes for each case can fall between looks. Between legs
    the driver would then wait, up to `--guard-wait-max` (4 h), and at
    its start refuse by name.

    What it guards against has not been seen on a night: the fifteen
    nights' metrics hold no guard event. READ and COMPUTED: compute
    units are exclusive (`failed to open cu context`, MEASURED
    2026-09-25) and xocl refuses to change an image in use
    (`xocl_xclbin_in_use`, XRT 2.19's source, not measured here), so the
    answers stay safe and the cost is card time. The driver counts a
    refused open as `no_device`. One during the smoke fails it and the
    long run never starts. In the long run six in a row end it with
    `card_lost`. At the run's settings that takes about 8 minutes of
    pauses on a quad sweep wave with its four refused, about 14 on a
    battery leg or a one-tile image, and up to about 30 if recovery legs
    pass, with the legs' own time on top. It then waits for a resume by
    hand. `CFT_ERR_BUSY`, already planned (above, "Library debts the
    round's verifiers found"), would tell a refused open from a lost
    card.

**Limits, not items.** The speed case is fp128 and fp256. Four tiles
with resident data do 1,664 M fp64 fma a second, about 1.6 times one
CPU core's 0.97 ns, and 427 M at fp256, about 30 times `mpfr+754`'s 71
ns (COMPUTED from docs/INTEGRATION.md and docs/BENCHMARKS.md). Those
software rows are one core each, so a fully loaded CPU would be much
closer, and that has not been measured. A resident run costs about 35
microseconds, so the card is a batch device, at full rate from about a
hundred thousand elements, and a resident stream is at most 256 MB a
tile, 8M fp256 elements.

**The lead's view of where to start,** for when one is taken up: item 1,
which closes the largest distance between what the card runs and what
it can certify, and item 11 with the next RTL revision, which rebuilds
and re-proves every image anyway. A new rtl/ tree restarts the card's
coverage, so RTL items are best gathered into one revision.

### Noted 2026-11-10: the routines in hardware, and a tile made for them (no dates)

Logan, verbatim, on 2026-11-10. First his question: "Once we finalize
the remainder, would considering some to be hardware blocks in the RTL
be worthwhile? I was considering if the high cycle count would make it
worthwhile to have a small hardware segment for the functions to run
faster but less parallel than the FMA lanes". Then, after the lead's
answer: "Go ahead and add it as a noted item, as well as a concept for
a deep single tile with supporting tiles rather than more of the
original tiles. Possibly a “transcendental tile” which operates
similarly to the original but specialized for the routines. I’d also
prefer keeping fp256 capacity for all implemented hardware, so allowing
it to take up a full tile is a worthwhile trade. A potential design
could be a 2x2 design with two FMA tiles and two new ones. If the tiles
could be “swapped” depending on workload as we already allow with
precisions it could open new possibilities for the device".

**How to read this.** As the list above: no date, no study, no parcel,
nothing reordered in M4, M3 or the scheduler's parcels, and nothing
unparked (R21 on the quad stays parked). It is taken up after M4
closes, as it becomes convenient. "The routines" are the tile's
programs for the transcendentals: nine built, thirteen once M4 is
(item 9 above). Each figure is READ on 2026-11-10 at 6ceabb4c, whose
tree the merge of parcel M4X2 has, unless it is marked otherwise.

**The bar any hardware must beat.** A tile's arithmetic is one
beat-wide array: eight fp32, four fp64 or two fp128 lanes, or one fp256
unit, each giving one result a cycle at the shipping MUL_PASSES of 1
(docs/ARCHITECTURE.md, cft_lanes and "Throughput per mode"), at 135
MHz. A routine of N instructions so gives one result every N / lanes
cycles on a tile (COMPUTED, at full rate):

| routine | instructions | cycles a result, a tile |
|---|---|---|
| exp, fp32 (rne) | 387 | 48; 59 MEASURED on the card |
| tan, fp32 | 998 | 125; 142 MEASURED on the card |
| atan, fp32 | 472 | 59 |
| atan, fp64 | 176 | 44 |
| atan, fp128 | 186 | 93 |
| atan, fp256 | 203 | 203 |

The card's two are the lead's run of the sweep tool on rev8q's first
tile, 2026-11-09, by its device time under all five attributes:
exp-f32, 83,886,080 cases in 36.657 s, and tan-f32, 5,242,880 in 5.497
s (hw/card_stress_fixtures/rs-card-exp-all-2p24.txt and
rs-card-tan-all.txt, which also give each image's instructions). atan's
are docs/VALIDATION.md's ("The cost"; "fp32's triple word at G = 40")
and the study's (docs/studies/M4-invtrig.md, 2.8).

So hardware for the routines wins only pipelined. One result a cycle
would beat the lanes 48 to 125 times at fp32 (exp to tan) and about 200
times at fp256 (atan), tile for tile (COMPUTED). An iterative unit
would not, or barely: a shift-and-add one at fp32's working precision
(24 + 40 = 64 bits) takes about 64 steps against the lanes' 48 to 125,
and at fp256's (237 + 46 = 283 bits) more than their 203 cycles
(ESTIMATE, a bit a step).

**Room.** The quad is short of LUTs, not DSPs: q135b used 82.66% of the
part's LUTs, 86.12% in SLR0, and a fifth tile would not fit (above,
step 6's plan of record: "The quad's limits are its LUTs and its
timing"). Probe L kept R21 off the quad, whose room was short, at an
estimated 4,000 to 15,000 LUTs a tile, of low confidence (above,
revision 8's plan of record). So hardware for the routines takes a
tile's place; it is not added beside four.

**Logan's concept: a tile made for the routines.**
- **Supporting tiles rather than more of the same.** An image of FMA
  tiles and "transcendental tiles" in the quad's area: a deep single
  tile with supporting tiles, or 2x2, two FMA tiles and two new ones.
- **Like the original, specialized.** The new tile runs programs as the
  original does (its sequencer, MODE, flags, marks and the language's
  programs), with operations for what the routines spend their
  instructions on. The study's fp32 atan does 22 TwoSums and 31
  Fast2Sums (its table, 2.8), about 225 of its 472 instructions at six
  and three each (COMPUTED); arithmetic at the routine's working
  precision rather than the format's, the polynomial's steps, the
  tables and the argument reduction are the other candidates.
- **fp256 in all implemented hardware.** Every tile of either kind takes
  every format, and the new tile may take a full tile's area for it:
  "a worthwhile trade", in Logan's words.
- **Swapped by workload, as precision is chosen now.** Three readings,
  none tried: per job by image, as the nightly driver already loads
  rev8q, rev8a and rev8d in turn; per run, a role set like MODE, if one
  tile's silicon can serve both; or one tile's region reconfigured
  alone (Vivado's dynamic function exchange), where loading an xclbin
  today replaces the whole user region (BELIEVED, not tried here).

**How it meets the decision of 2026-08-30** (above, v1, "Why this and
not trimmed tiles"). That decision kept every tile fp256-capable so
that precision stays a runtime choice, not a deployment question.
Logan's condition keeps it: every tile takes every format. What differs
between tiles is which operations they have, and the host meets that
between images already: the quad publishes `seq_features` 0x77f1f,
without R21, and the single 0x7ff1f, with it (docs/HOSTAPI.md), and a
program needing a bit its device lacks is refused by name. Inside one
image it is new: capabilities per tile, the scheduler's and the
partitioner's choice of tile, the conformance argument for a mixed
device, and the card guard. "Dedicated-rung builds" (above, v1) is the
nearest earlier idea: an image committed to a workload, chosen per job.

**What it costs in this project's terms.** Each new operation's bits,
its result, flags and marks, are defined in the golden model first,
then in libcft's software backend, the RTL with its benches, and on the
card, equal bit for bit. The contract stays: what the hardware cannot
decide it marks, and the definition decides it on the host. fp32 can
be checked on every input by the routine sweep (parcels M4X and M4X2);
fp64 to fp256 rest on an error budget and samples, as the routines do.
A new rtl/ tree restarts the card's coverage, so this joins item 11 and
the fma invalid row (above, "Decided 2026-10-20") in one revision.

**First steps, software only.**
1. **The routines' share of real work:** instructions in routine bodies
   against the rest, in the acceptance set's routine entries
   (programs/acceptance.py, REV8_ROUTINES: five systems at fp64 and
   fp256) and in the hard workloads. It bounds what any hardware gains
   on them: at 30%, 1.4 times at most.
2. **The instruction-level path:** the error-free transformations
   counted over every routine and format, against what new operations
   would take. R21's augmentedAddition rounds ties toward zero
   (docs/SEQUENCER.md, R21), unlike a TwoSum's head, so a routine using
   it is a new fragment with its own port, not a substitution.
3. **Then a study:** the new tile's operations and datapath at fp256,
   its area against a tile's, the three readings of a swap, and the
   host's side.

**The lead's view:** step 1 decides whether the rest is worth a study.
If the routines are a small share of the work the card is given, a
tile for them buys little on that work, and is a performance option for
routine-heavy jobs, chosen per job like a dedicated-rung build.

### Noted 2026-11-10: a GPU backend through HIP (no dates)

Logan, verbatim, on 2026-11-10: "Would an AMD HIP kernel potentially be
possible to allow GPUs to run the library?" Then, after the lead's
answer: "Write it up as a roadmap item".

**How to read this.** As the lists above: no date, no study, no parcel,
nothing reordered in M4, M3 or the scheduler's parcels, and nothing
unparked. It is taken up as it becomes convenient. Each figure is READ
on 2026-11-10 at 3e573825 unless it is marked otherwise.

**Where it would sit.** libcft reaches every device through one
interface (host/src/backend.h): the software backend (host/src/device.c,
"the contract"), the card's (host/src/backend_xrt.cpp) and the remote
one (host/src/backend_remote.c). A HIP backend would be a fourth beside
them. The sequencer's model, one instruction stream over many lanes
with a lane mask, is a GPU's: one thread a lane. The certificate
corpus's conformance test already names "a GPU library" among the
implementations it serves (docs/CERTIFICATES.md, "As a conformance
test").

**What already exists on GPUs.** atlas-engine's det library, thirteen
functions in GLSL at fp32 (docs/ATLAS.md's table: ADD, SUB and MUL at
fp32, RNE, denormals kept), gives one hash across three GPU vendors. The
U50's tile and the software backend reproduced an NVIDIA RTX 5060 Ti's
bytes on every pass of a real render (docs/DETERMINISM.md, 2026-09-18).
So the contract has held on a GPU at fp32; that says nothing yet of
fp64 to fp256, of the five attributes or of the flags.

**The arithmetic, by format.**
- **fp128 and fp256:** no GPU has them in hardware (BELIEVED). The
  backend would run the software backend's integer arithmetic as device
  code: host/src/softfloat.c, which program.c's sequencer calls for each
  operation that is not a control code, on each active lane
  (`cft_sf_compute`, host/src/program.c:2010). This is where a GPU could
  matter. ESTIMATE, of low confidence, on two BELIEVED inputs: an fp256
  FMA in software is of the order of a thousand 32-bit integer
  operations, and a large GPU does of the order of 10^13 integer
  operations a second, so of the order of 10^9 to 10^10 fp256 FMAs a
  second. The quad does 427 M (COMPUTED, above, "Limits, not items"). A
  256-bit value is eight 32-bit registers and the sequencer keeps 32
  values a lane; register pressure may cut occupancy far below that.
- **fp32 and fp64:** the native FMA is correctly rounded (BELIEVED), but
  the contract also needs rtz, rdn, rup and rmm (no GPU known to the
  lead offers ties away: BELIEVED), exact IEEE flags (HIP exposes no
  sticky flags: BELIEVED), and subnormals without flush-to-zero. The
  faithful start is the softfloat at every format, then a native fast
  path held equal to it. Only a measurement settles either format.

**What it would change.** docs/BENCHMARKS.md says a GPU "has no answer
at all" at binary128 and binary256. That is true of the hardware, but an
emulated path is what the software backend already is. If a GPU's
integer units beat the U50 at fp256, the card's case becomes latency,
power and the contract built in gates, rather than throughput. That is
worth knowing either way.

**Verification, from what exists:**
- the conformance vectors;
- host/tests/seq_check.py through a device handle, as `--device sw` and
  the card are run;
- the certificate corpus's conformance test;
- the photograph stage, whose expected bytes are already a GPU's;
- the fp32 routine sweeps.
The new hazards to rule out are the compiler's fast-math and FMA
contraction, flush-to-zero, and reductions by atomics: `cft_reduce`'s
order must stay a fixed tree.

**Practicalities.** HIP compiles for AMD through ROCm and for NVIDIA
through CUDA (BELIEVED), so one source could serve both, the RTX 5060 Ti
among them. Installing ROCm or the HIP SDK is a download, Logan's to
approve, and the GPU is his to name. The HIP device would publish its
capability word (CAPS, `seq_features`), and anything it lacks would be
refused by name.

**First step, a study, software only:** one kernel, the softfloat's
fp256 FMA under the five attributes, held bit for bit to the golden
vectors, and its throughput measured against the quad's and one core's.
That decides whether a backend is worth building.

**The lead's view:** the study first. It touches no RTL and no image,
so it can run beside the card's work. A backend, if the study says
yes, would be its own round, with the conformance corpus as its
acceptance.

**After round 3 (noted 2026-12-09, at G3G's and ERRFIX's merge):**
- **The program chunk's rule, for round 4.** The rule halves a program's
  next launch past 250 ms and doubles it under 62 ms
  (`LAUNCH_SLOW_MS` and `LAUNCH_FAST_MS` in backend_hip.cpp), up to the
  ceiling a 256 MiB pool gives. G3G measured cft-debris's case
  (docs/HOSTAPI.md's table) with the launch held at kmax on a 1 GiB
  pool: at depth 512 that is 2.90x on the RTX 5060 Ti and 0.48x on the
  RX 7600, with each launch under 62 ms on both (58.5 ms and 28.8 ms).
  So a launch's time does not tell the two apart, and a caller who
  wants the 5060 Ti's gain holds `CFT_HIP_PROG_CHUNK=kmax` today. A rule
  that measures lanes a second as it grows might tell them apart: the
  lead's reading, not tried.
- **The artifact's label in hip:N's sentences.** `D.label` carries the
  caller's artifact whole into about twenty sentences in
  backend_hip.cpp, listed as class U by host/tools/check_error_slots.py.
  Cutting it once at open, as device.c does with `CFT_CUT`, would bound
  them. ERRFIX could not edit backend_hip.cpp while G3G held it.
- **When that check fails, the `generated` stage's log shows only its
  last three lines** (verify/run.sh), so a failing site may be named
  only in the check's own output (VERRFIX's note).

### Noted 2026-11-12: certificates for runs on the GPU backend (no dates)

Logan's word reached the lead through the cft-debris session on
2026-11-12, verbatim: "Certificate support can be built for but not
implemented in order to still have gpu capability at the moment. You can
send a feature request to cft-fp256 regarding the certificate update to
bring support up to the gpu backend". To the lead the same day: "Yes,
add it to the roadmap".

**How to read this.** As the lists above: no date, no parcel, nothing
reordered. It is taken up as it becomes convenient. Each figure is READ
at the merge of G1C, the GPU backend's gates, unless it is marked
otherwise.

**The request.** A run on a `hip:N` handle, certified, and audited on
the software backend. Its first use would be cft-debris's propagator:
cft programs run around the clock on a consumer GPU, each day cut into
segments whose streams stay fixed, each day certified on the GPU and
audited on a CPU. Until certificates reach `hip:N`, cft-debris designs
for them and implements none, so that the GPU route is not held back.

**What exists already.**
- `cft-segrun` writes certificates on `hip:N`: its `--device` takes
  `cft_open`'s artifact. G1C's gate runs the certificate corpus's
  conformance test through it on both GPUs: 324 checks, 0 failed, and 17
  golden certificates of versions 1 and 2 remade on the GPU and held
  equal to the committed ones (docs/VALIDATION.md, G1C's entry).
- Version 2's per-lane flags and marks come from the GPU's own
  executor: the backend publishes `CFT_SEQ_FEAT_LANE_FLAGS` and
  `CFT_SEQ_FEAT_FLAG_CONTROL`, and its `seq_features` 0x75f1f lacked only
  `INDEXED` and `AUGADD`; since round 2 (G2A and G2B, merged
  2026-11-17) it is 0x7ff1f, the software handle's own (docs/HOSTAPI.md,
  "The GPU backend").
- The backend's seven environment variables are on the writer's list
  (docs/CERTIFICATES.md, "The environment").

**What it would need.**
1. **An identity a GPU run can state.** A GPU loads no device image, so
   `cft_get_image_id` is refused on `hip:N`, and version 2's four device
   lines (platform, xrt, clock and serial) are written `unknown` by every
   backend but software (host/tools/cert_write.h). What determines a GPU
   run's bits is this library (`cft_build_id()`), the device and its
   compiler. The backend's `CFT_HIP_INFO` line names the device, its bus,
   the runtime and the driver, but no certificate records it. The first
   question is whether that fits version 2's lines or needs a version 3.
2. **The scratch depth, stated.** `hip:N` fixes it at the software
   executor's 256 slots. A certificate written there states none:
   device-caps is `unknown`, and `cft-segrun` writes its scratch-depth
   parameter only with `--scratch-depth`, which it refuses beside any
   device but sw. An audit on sw at its default 256 matches by
   coincidence, not by statement.
3. **An audit of a GPU-written certificate:** `cft-audit` re-running
   it on the software backend. No such certificate has been audited yet.
4. **Round 2's classes,** for the cases that need them: augmentedAddition
   (refused on `hip:N` by name) and depths other than 256.
5. **`cft-segrun`'s usage text,** which names only sw, an xclbin and
   `cft://` (host/tools/segrun.c).

**Verification, from what exists:**
- the golden certificate corpus written through `hip:N`;
- `cft-audit` re-running those certificates on sw;
- one compiled system that cft-debris offers when the work is planned,
  at binary128 and binary256, segmented as its days will be, with its
  software backend's digests.

### Noted 2026-11-13: cft-debris's requests from its round DEBRIS-D (no dates)

cft-debris, Logan's space-debris propagator project, sent nine requests
on 2026-11-12, verified in its round DEBRIS-D (its
studies/DEBRIS-D-architecture.md; its verifier reproduced the
measurements on an archive of this repository at 0aa997a3). Logan, to
the lead on 2026-11-13: "Yes, add to roadmap as well".

**How to read this.** As the lists above: no date, no parcel, nothing
reordered. The figures are cft-debris's, MEASURED there unless marked;
where each request would land is the lead's reading.

**Their use:** a propagator written as cft programs (cftc, version 1),
run around the clock at binary128 and binary256 through `hip:N` on a
consumer GPU. Its force model is spherical-harmonic gravity, an
atmosphere model and the Sun and Moon.

**The requests:**
1. **A larger constant bank, or index tables, on `hip:N`.** cftc refuses
   a degree-20 gravity field as `bank-capacity`, 1,762 parameters against
   512 slots, and degree 8 at binary256, 516 against 512. Index tables
   are the GPU round 2's. The 512 slots are the software executor's
   capacity, which `hip:N` publishes as its own, so a larger bank is a
   change to the executor's contract, beyond the GPU rounds. Logan,
   2026-11-16, on the GPU round 2's plan: "Keep 512 for now, plan for
   expansion in the future". So round 2 keeps 512, and the larger bank
   stays here as a planned item: a change to every backend's executor
   contract, to be planned as its own work.
   (2026-12-08: cft-debris's round DEBRIS-O asks again, with its whole
   force model as one program: about 1,740 bank slots with the field in
   the bank, its second route beside a deeper scratch. The 512 is the
   instruction's 8 bits and an index bit (program.c), so a larger bank
   is also an instruction-format change on the card.)
2. **A scratch depth above 256 on `hip:N`.** Degree 8 needs 273 slots,
   refused as `scratch-capacity` at binary64 and binary128. Degree 7 is
   the largest field within `hip:N`'s limits in their generator's form.
   `cft_open_ex` opens hip:N at up to 8,192 slots since GPU round 3's
   G3F (2,048 from round 2), the deepest U50 image built (revision 7
   2,048, rev8a and rev8q 4,096, rev8d 8,192). No stage compares hip:N
   with the golden model at 8,192: the `hip` stage's seq_check runs at
   2,048, as 8,192 took 37 s more on the RX 7600 and 218 s more on the
   RTX 5060 Ti; G3F ran it at 8,192 by hand. A defect the GPU and the
   software reference share (seq_exec.h) shows only there.
3. **cftc on very large systems.** Degree 20, its 1,754 coefficients as
   lane parameters on `sw:4096`, did not finish compiling in 290 s
   (282.9 CPU-s). This is the compiler's. (2026-12-08, cft-debris's
   round DEBRIS-O: degree 20 took 12,866.7 CPU-s to reach the scratch
   check at sw:2048, binary64; degree 12 879.3 s; degrees 13 and 14
   did not finish in 1,800 s.)
4. **pow as a routine, or powr and pown.** cftc refuses pow as
   `transcendental`. The JB2008 atmosphere model makes about 225 pow
   calls an evaluation (READ by cft-debris), and NRLMSISE-00 needs pow
   too. This is the math library's.
5. **A `hip` target in cftc,** so that an image's features and depth are
   held at compile time to `hip:N`'s `seq_features` 0x75f1f and its 256
   slots. Today they are compared by hand. This is the compiler's.
   (2026-11-17: since GPU round 2, hip:N publishes 0x7ff1f, and
   `cft_open_ex` opens it at up to 2,048 slots; the target would follow
   the handle's depth. 2026-12-09: up to 8,192 since round 3's G3F.)
6. **Program rates at binary128, and below a million lanes.** Their
   ladder carries an ESTIMATE factor of up to 3 for their instruction mix
   and their batches of 28,000 to 68,000 objects. GPU-A's part 2 lists
   binary128 rates as not run. This is a small measurement.
7. **The specialised tier for programs,** GPU-A's fixed path. It is the
   largest lever in their ladder at binary256. This is the GPU round 3's.
8. **A divide and a square root callable inside a kernel,** only if an
   IAS15 kernel is wanted, since their version 1 has no adaptive step.
   This is study GPU-E's section 6, item 1, in no round's plan.
9. **Certificates for forcing that changes between segments, and for
   accuracy values through a square root,** such as a distance. These
   join "certificates for runs on the GPU backend", above.

**Round DEBRIS-P's two asks (2026-12-08), built by GPU round 3's G3G
(2026-12-09):** a program's launch held at the call's kmax
(`CFT_HIP_PROG_CHUNK`, or a multiple of 8 lanes), and room for it, the
program pool to 1 GiB for a held chunk. Unset, hip:N runs as before.
Held at kmax, their degree-8 case at depth 512 runs 2.90x on the RTX
5060 Ti and 0.48x on the RX 7600 (docs/HOSTAPI.md).

**For the routine work's marking** (cft-debris's figures):
- exp marked 0 lanes in 196,608 evaluations on propagator arguments, a
  95 % bound of 1.5e-5;
- inputs of the form c·2^-p marked 5, 510 and 532 lanes of 1,024 at
  binary64, binary128 and binary256: half the lanes at the two wide
  formats;
- sin and cos have no rate there yet: their test gave every lane the
  same argument.

**Their test case,** for when the certificate work is planned:
`studies/debris-d/systems/j2dragrot-rk4.cftl` in cft-debris, at
binary128 and binary256, with its software backend's digests in
`studies/debris-d/images.tsv`.

### Noted 2026-11-13: a WebGPU page, from study GPU-F (no dates)

**Logan's answers.** On 2026-11-13 he answered study GPU-F's seven questions
(docs/studies/GPU-F-webgpu.md, section 7 and its dated note). Verbatim:
- what the page is for: "Mostly as a low friction source of external run
  data, with the most important info being cards which fail for whatever
  reason, rather than only passing";
- the route: "One source first";
- host/src 32-bit only: "Depending on cost elsewhere in the project";
- collection: "Issue form";
- where it lives: "Yes as its own page";
- CI under a software WebGPU: "Not needed yet".

To the lead the same day: "Go ahead and install both, and add the note to
the roadmap". Both means clspv and Tint.

**How to read this.** As the lists above: no date, no parcel, nothing
reordered. It is taken up as it becomes convenient.

**What is settled** (the study and its dated note):
- **The probe ran once in a browser on 2026-11-13** (Logan's run):
  studies/gpu-f/bn_probe.html, a WGSL hand port of bigint.c's core.
  - It equalled JavaScript's BigInt on 480,000 lanes.
  - Its four planted faults were each seen.
  - It ran on an NVIDIA Lovelace adapter.
  So on one GPU, a browser's WGSL gave exact 32-bit integer arithmetic for
  this code.
- **WGSL has no 64-bit integer at run time.** libcft's device-code files
  hold `uint64_t` on 18 lines (the study's section 1).

**The order, as Logan answered it:**
1. **One source first:** the study's route (b').
   - GPU-D's OpenCL C text goes through clspv to SPIR-V, then through Tint
     to WGSL.
   - Its 64-bit lines are rewritten by counted edits in GPU-D's discipline,
     so the page runs libcft's own arithmetic.
   - A go/no-go comes first. The tools are installed at Logan's word of
     2026-11-13.
2. **On a go, the page, as its own page** beside conformance.html and
   demos.html, with its own scope line:
   - nothing runs until Run is pressed;
   - planted faults first, then the conformance FMA cases;
   - then a stream checked against the page's own WebAssembly module,
     which is the reference of record;
   - each verdict named;
   - its record shown, and never sent.
3. **Collection by a GitHub issue form,** the record pasted in by the
   visitor, with no service.
   - A PASS is counted as a claim.
   - A GPU that fails, for whatever reason, is the report that matters
     most. The lead's reading: the form makes a FAIL, a BLIND, a REFUSED or
     a lost device the easiest thing to file, with the record's case lines.
4. **On a no-go:** a hand port of the FMA path, the study's route (a),
   labelled a second implementation and held by the page's own gates.
5. **host/src 32-bit only** (the study's (d1)): depending on its cost
   elsewhere in the project.
6. **CI for the page under a software WebGPU:** not needed yet.

## The adoption story these serve

Two tiers, one contract: a software library anyone can run on
anything (the GPU det library exists and is proven at one hash across
three vendors), and this hardware for people doing heavy compute -
same bits, more speed, and precision up to fp256 when the problem
needs it. The entry point stays a simple library; the tile only makes
it faster.
