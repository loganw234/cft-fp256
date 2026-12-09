# The host API

`host/include/cft.h` is the contract between this project and the
people using it. The header was published before the implementation,
deliberately - an ABI is far cheaper to argue with before anything
depends on it than after.

**Both backends are implemented** in `host/src/`: the software
backend (C99, no dependencies, no configure step, no generated
bindings) and the XRT device backend (`backend_xrt.cpp`, compiled in
with `XRT=1`, driving up to 64 compute units with the tree-aware
reduction split). `make -C host` builds a static library, a shared
library, and the tools below; without `XRT=1`, `cft_open()` with an
artifact path reports `CFT_ERR_NO_DEVICE`. Nothing above the API
changed when the device backend landed - which was the point of
having written the API first.

## The shape of the thing

One call does the work:

```c
cft_run(dev, CFT_FMA, CFT_FP256, CFT_RNE, a, b, c, d, n, &flags, NULL);
```

with one sibling for the case that call cannot express, where the
output is one element rather than n:

```c
cft_reduce(dev, CFT_SUM, CFT_FP256, CFT_RNE, a, NULL, d, n, &flags, NULL);
```

and one call decides what "dev" means:

```c
cft_open(NULL,             0, &dev);   /* software - runs anywhere */
cft_open("cft_hw.xclbin",  0, &dev);   /* the tile */
```

Those two backends return **byte-identical output buffers and
identical flags**. That is the whole product expressed as a function
signature: adopt the library with no hardware, add the card later, and
nothing above the API changes except how long the call takes.

## Why a C ABI rather than a Python package

The fields that need reproducible arithmetic do not write their
numerics in one language, and several of them do not write it in
Python at all.

| language | how it calls this | glue needed |
|---|---|---|
| Fortran | `iso_c_binding` | none - direct |
| Julia | `ccall` | none |
| Python | `ctypes` / `cffi` | none; no build step, no pyxrt |
| Rust | `extern "C"` / bindgen | none |
| C | include `cft.h` | none |
| C++ | include `cft.hpp`, header-only over `cft.h` (RAII, typed byte encodings, span batches, context-bound operators) | none |
| MATLAB, R, Go, C#, Java | each has a standard C FFI | a thin shim |

Fortran matters more here than its reputation suggests: an enormous
amount of working numerical code is Fortran, it is where
reproducibility complaints actually originate, and `iso_c_binding`
makes this header callable without a wrapper generator.

The deeper reason is that **a port must be a shim, never a
reimplementation.** Semantics reimplemented per language is exactly
how "identical bits" quietly stops being true - and it stops being
true silently, in the edge cases, months later. One implementation
behind one ABI keeps the guarantee checkable.

It also closes a hole we already have: pyxrt exposes no way to read a
kernel's status registers in either XRT version this project has
tested (2.14 and 2.19), so `FLAGS` and `STATUS` are unreadable from
Python. XRT's C++ API does expose them, so the device backend does
close that hole as a side effect rather than as a special effort - a
Python caller reaching the card through `libcft` gets flags that a
Python caller reaching it through pyxrt cannot.

## What the library absorbs so callers never see it

Every one of these is a place the hardware contract is sharper than a
user should have to care about. All of them are now built and
exercised against a four-tile hw_emu image; the *(device backend)*
tags are kept because they say which properties are the device's
rather than the software backend's, which is still useful when reading
a failure.

- **Beat padding** *(device backend)*. The tile works in whole 256-bit
  beats. `cft_run` takes an arbitrary `n`, pads the tail internally,
  and makes sure padding contributes nothing to the flags. The
  software backend has no beats, so `n` is already arbitrary there.
- **Multi-tile partitioning** *(device backend)*. A four-CU bitstream
  has four sets of FLAGS and STATUS registers. The library splits the
  work, ORs the sticky words, and reports one result. Callers never
  learn tiles exist; `cft_get_caps` reports the count for the curious.
  This is what drives `hw/link_quad.cfg`, and it now scales to 64 -
  see docs/SCALING.md.

  **A reduction splits differently, and that difference is the whole
  determinism argument.** An elementwise op can be cut anywhere,
  because element i does not care which tile produced it. A reduction
  can only be cut at canonical NODES of its tree, or the answer
  changes - so the library computes the node boundaries, hands one
  range to each tile, and folds the partials with the same tree. A sum
  over four tiles returns exactly what one tile returns, bit for bit.

  **A program's lanes are cut too** (2026-09-25). One scheduler core
  (`run_job` in backend_xrt.cpp - docs/ROADMAP.md, "Programs across
  tiles", the plan of record's step 2) now places every kind of run: it
  owns the waves (at most one task a tile), the launch discipline
  (stage all, then start; wait on every started run; the handle finished
  after a failure while a unit may still run) and the sticky words, and
  each kind keeps its own cut. A program's lanes are cut at beat
  boundaries, every per-lane block goes with its lanes - the three
  streams, the deposit window, the counts, both scratch blocks, the
  index tables' rows - an indexed SOURCE, the image and the bank go to
  every tile whole, and the lane mask is repacked from each slice's
  first lane. Each tile is told its slice's lane count, so its early
  exit is its own lanes'; SEQUENCER.md's P3 (the early exit is
  invisible) is what makes the cut unobservable, and the card gate
  fuzzes the cut points and the tile order rather than assuming it
  (`CFT_XRT_PROGRAM_CUTS`, `CFT_XRT_TILE_ORDER`, docs/CARDDAY.md).
- **Buffer staging** *(device backend)*. `cft_run` takes host pointers
  and does the device round trip itself. `cft_alloc` exists for when
  that round trip is the bottleneck: allocate with it, fill through
  `cft_buffer_data`, publish with `cft_buffer_to_device`, and the
  library recognises its own pointers in `cft_run`, `cft_reduce` and
  `cft_program_run_ex` and does not stage those operands again. On a
  backend with no device memory - software, and a remote handle,
  whose buffers stay on the client - the same calls are a plain
  allocation and two no-ops, which is what keeps code written that
  way portable rather than dual-path. `cft_caps.buffers_resident`
  says which kind of device you have; `cft_buffer_get_info` says what
  actually happened to one buffer. **How it works, and what a port
  must do to get the rate, is the section below.**
- **A per-run size ceiling** *(device backend, 2026-08-31)*. Each
  master owns exactly one HBM pseudo-channel (hw/link.cfg - done for
  response ordering, see there), so each argument buffer is capped at
  that channel's **256 MB per tile**: 64M fp32 elements, 8M fp256, per
  tile per run. The library does NOT split by capacity - slice.h
  divides by tile count only - so an oversized run fails loudly at
  buffer allocation rather than being quietly serialised. Callers with
  more data than that split across runs; if a real workload makes that
  painful, the fix is capacity splitting in `cft_plan_slices`, not
  widening the channel group back.
- **Bus faults** *(device backend)*. A bad pointer or a fabric error
  becomes `CFT_ERR_BUS_FAULT`, distinct from a wrong answer, because
  "the memory never delivered this" and "the arithmetic is wrong" want
  different responses. The software backend cannot produce one.

## The device backend

`host/src/backend_xrt.cpp` implements all five of those bullets. It is
the only C++ in the library, because XRT's API is C++, and it exports
nothing but the C functions in `src/backend.h` - so the library still
builds with no dependencies at all when XRT is absent, which is the
whole reason the software backend exists.

    make -C host XRT=1                        # XRT under /opt/xilinx/xrt
    make -C host XRT=1 XRT_ROOT=/path/to/xrt  # if it lives elsewhere

**`XRT=1` is not the default, and a default build cannot open a card.**
`make -C host` on its own produces a software-and-remote-only library:
`cft_open()` with an artifact path returns `CFT_ERR_NO_DEVICE` and
`cft_open("cft://host:port")` still works, because the remote client is
plain sockets. That is deliberate - a library whose point is that it
compiles anywhere must not need a vendor runtime to compile - but it
means a caller who wants the card has to ask for it at build time, and
the symptom of forgetting is a device that reports it is not there
rather than a build error.

### Linking against an XRT-enabled `libcft.a`

An XRT build folds `src/backend_xrt.o` into the archive, and that
object needs XRT's runtime and the C++ one at the final link. A program
that links `libcft.a` must therefore add what `host/Makefile` adds
(`XRTLIBS`):

    -L$(XRT_ROOT)/lib -lxrt_coreutil -lstdc++ -lpthread -luuid

Without them the link fails with a page of undefined references to
`xrt::bo`, `xrt::device` and friends, which names neither the cause nor
the fix. A build without `XRT=1` needs none of it: the archive is C99
objects and nothing else, and that is the case the "no dependencies"
claim above is about.

**The static archive cannot go into a shared object.** `libcft.a`'s
objects are compiled without `-fPIC` (`%.o` in `host/Makefile`; only
the `%.lo` rule adds `$(PIC)`), and `backend_xrt.o` is C++ besides, so
linking the archive into a `.so` fails on relocations - the one seen
downstream is `R_X86_64_PC32 against symbol _ZSt7nothrow@@GLIBCXX_3.4`.
That is not a defect to work around: the shared library is already a
build product of the same `make`. `make -C host` builds **both**, from
two sets of objects - `libcft.a` from the `.o` files and
`libcft.so` / `libcft.dylib` / `cft.dll` from the PIC `.lo` files, with
`XRTLIBS` already on its link line. A caller who needs a shared object
links the shared library rather than repackaging the archive.

Multi-tile is the substance of it. A four-CU bitstream is not four
times one CU from the host's side: each CU's AXI master is wired to
its own group of HBM pseudo-channels, so a buffer allocated for tile 1
is not reachable by tile 2. There is no "the input array" to share.
Each tile gets its own buffers in its own memory group holding its own
slice, and `cft_run` still takes one pointer per operand.

Two things about it are worth stating because they are unusual:

**A failed run poisons the handle.** If a launch or a wait throws,
compute units are still running - XRT's run destructor frees a command
slot, it does not stop a CU, and this RTL has no abort. `cft_csr.sv`
gates the start pulse on `!busy` and answers every write with BRESP
OKAY, so a start issued to a busy CU is dropped *silently*, and the
next poll of CTRL sees the previous run's done bit and reports
success. A caller who retried would receive the aborted attempt's
output. There is no way to make the device safe again from inside the
library, so every later call on that handle refuses until it is closed
and reopened.

**It refuses to open a device whose status registers it cannot read.**
`FLAGS` carries the IEEE exceptions, which are half of what this
library promises to reproduce, and `STATUS` carries the bus faults,
which are how a caller learns its results were computed on bits the
memory system never delivered. Without them every run would return
`CFT_OK` with unverifiable data, and `CAPS` would have to be guessed -
which on a trimmed bitstream means issuing a precision it does not
carry and receiving a buffer of zeros with clean flags. A library
whose product is exception-exact reproducibility cannot run in that
mode, so it says so and stops.

### One process per tile: `CFT_XRT_TILES` (2026-09-25)

By default a device opens every tile the image declares, each with
exclusive access, and is one device of that many tiles. Work that is
many independent jobs wants the other shape: one process per compute
unit, so four jobs run on a quad at once, a small call is not
partitioned across tiles it does not need (round 2 measured a thousand
small segmented sums, issued one at a time, at 431 ms on the quad
against 91 ms on the single-tile image, docs/VALIDATION.md 2026-09-16),
and a timeout finishes one process's handle rather than every tile's
work - though the tile it happened on then wants a reload (below, "A
tile a run was abandoned on").

`CFT_XRT_TILES` names the tiles a process opens, as the 1-based
ordinals their compute units end in (`cft_krnl_1` is 1):

    CFT_XRT_TILES=2      tile 2 alone
    CFT_XRT_TILES=3,1    tiles 3 and 1, in that order, as a two-tile device

It **refuses rather than shrinks**, naming the tile each time: a
malformed list, and a tile the image does not declare, are
`CFT_ERR_INVALID_ARGUMENT` with a sentence - the selection is the
caller's (digits only, 1..64, no empty item, no duplicate, and an empty
variable is not "every tile"); two compute units ending in the same
number, a tile that will not open and one that opens without answering
MAGIC are `CFT_ERR_ARTIFACT`. The commonest reason a
declared tile will not open is that another process holds it. XRT 2.19
reports that as `failed to open cu context: Invalid argument`, and a
unit the image lacks as `No compute units matching` (both on the card),
so the sentence names the tile and says what XRT said. An XRT without
the listing API (2.14's build takes that path) cannot tell the two
apart for a selection, and the sentence says so rather than guessing -
which is why, on that path, a tile the image does not declare is
`CFT_ERR_ARTIFACT` and not `CFT_ERR_INVALID_ARGUMENT`: the backend only
knows it would not open (verifier-V4, 2026-09-25).
The status code is still the generic `CFT_ERR_ARTIFACT` ("artifact
missing, unreadable, or not a tile"), because the contract has no
"busy" status. That is a gap in the contract, not a detail; Logan's
word (2026-09-25) puts a busy status with per-tile failure, in the
plan of record's step 3.

**Without it, a held tile is skipped and the device is smaller.**
Measured on round 2's quad with tile 2 held by another process: the
default open succeeded with three tiles and passed device-test. Nothing
is wrong in the answers - partition invariance holds at any tile count -
but a caller who assumed four has three, and only `cft_get_caps`'s
`tiles` says so. On an XRT without the listing API the default open
probes `cft_krnl_1`, `cft_krnl_2`, ... and stops at the first that will
not open, so the same held tile 2 leaves ONE tile (verifier-V2's model
of that path, 2026-09-25; not seen on a card, whose XRT lists). A caller
that needs a particular shape names it.

On the card (docs/VALIDATION.md, 2026-09-25): each selection opened
as many tiles as it named and passed device-test's quick matrix (the
order written is kept - shown by verifier-V2's model, not the card); four
processes on tiles 1-4 at once all passed; four independent orbit
integrations, one per tile at once, each matched the software loop
engine byte for byte; tile 9, `1;2`, an empty value and a tile another
process held were each refused with their sentence, while tile 3 opened
beside the held tile 2. The parse is `host/src/tile_select.h`, held on
any machine by api-test with an atoi-style parse as its control.

### A tile a run was abandoned on (2026-09-25)

A run is abandoned when its wait outlives `CFT_TIMEOUT_MS` (the handle
is then finished, as above) or when its process ends mid-run. The tile
cannot be stopped - the kernel is `ap_ctrl_hs` - so it runs on after XRT
has aborted the command, and on the card that leaves XRT's scheduler
(ERT) reporting LATER runs on that tile complete early, in any process,
until the image is reloaded. Before this date those runs came back wrong
with `CFT_OK`: rule30 at 1,001 lanes on one tile in 0.38 s with every
lane wrong, where a healthy run takes 9.5 s, and on the quad the
program set's slowest slices with their last block unwritten
(docs/VALIDATION.md). A start that arrives while the tile is still
busy is dropped by the tile, and XRT then completes it with the
abandoned run's end.

The library now reads each tile's CTRL register - the completion
witness - when a handle opens the tile, and in the scheduler every run
goes through at the two moments no command of this handle is
outstanding on it, and refuses by name:

- **when a handle opens it**, a tile that is not idle is running a run
  abandoned there by a handle that is gone - access is exclusive, so no
  open handle can be running it; the run was left by a process that
  ended, or by a handle closed after a run failed in a way that can
  leave the tile running (a timeout, a thrown wait, an ERROR state, a
  completion refused because the tile was still busy after the whole
  wait, an unreadable CTRL), in this process or another (verifier-V9: the
  sentence blamed an ended process for both) -
  and its writes may land in the memory this handle's
  buffers would be given (on the card an abandoned run's output landed
  in a later process's buffers at the same addresses): the open is
  refused, `CFT_ERR_INTERNAL`, "tile N (...) is already running when
  this handle opens it", naming the cure - reload the image, or leave
  the tile out with `CFT_XRT_TILES` (2026-09-26, verifier-V8).
- **before a wave is staged**, a tile that is not idle is running work
  this process did not start, and nothing is staged or started:
  `CFT_ERR_INTERNAL`, "tile N (cft_krnl:{cft_krnl_M}) is running work
  this process did not start (CTRL 0x..., not idle)", naming the reload.
  Until 2026-09-26 the check came after staging, so a busy tile's copies
  filled by the refused wave stayed current with whatever the abandoned
  run wrote over them, and the sentence advised a retry
  (verifier-V8).
- **after XRT reports a run complete**, a tile still busy was completed
  early: the call waits until the tile is idle, for as long as a run may
  take (`CFT_TIMEOUT_MS`), collects nothing, and returns
  `CFT_ERR_INTERNAL`, "XRT reported ... complete while tile N (...) was
  still running it", naming the cure - reload the image: load another
  xclbin, then this one. When the tile went idle within the wait the
  sentence says each such tile "has since finished it", and no write of
  the run lands after the call returns; when it did NOT, the handle is
  finished as a timeout's is - the sentence says so - and the tile may
  still write its windows after the call returns. Loading the same
  image again is a no-op to XRT and cures nothing: on the card after
  the orphan of 2026-09-25, every load until the reload was logged by
  the driver as "xclbin is already downloaded", and the program set run
  through those loads was still wrong in the same lanes
  (docs/VALIDATION.md, 2026-09-28; the journal excerpt is
  `Data/runs/2026-09-25-ode-round/card-witness/journal-probe3-probe4.txt`,
  gitignored).

What the witness reads, and so what it can say, is CTRL's `ap_start`
and `ap_idle` as `rtl/cft_csr.sv` defines them; it was measured with
XRT 2.19 on the card. XRT 2.14 at run time and hardware emulation have
not been run with it.

The contract has no busy status yet; `CFT_ERR_BUSY` comes with per-tile
failure in the plan of record's step 3 (docs/ROADMAP.md). An output
check could not do this job: an early-completed run came back byte for
byte right on the card when an identical earlier run had left the same
bytes at the same addresses, while CTRL read busy at once. The witness
costs two register reads a tile a call. Measured on the quad with one
run each before and after (`cft-bench --resident`, fp32, its 23 ops):
the mean rose 6.2 us a call at 64 elements (+7%, every op slower) and
8.8 us at 4,096 (+10%, 20 of 23 slower). iadd alone moved +2.3 us and
-0.4 us, and run-to-run variance was not measured (docs/VALIDATION.md,
2026-09-28; verifier-V10 found the one-op figure this sentence used to
quote as if for all). The open's check is one read a tile at open. device-test holds the refusals on
every XRT device through `CFT_XRT_WITNESS` - `busy-open`, `busy-before`
and `busy-after`, the last held 50 ms and the refusal timed
(docs/CARDDAY.md); the defect itself is a card-day leg, because planting
it poisons the card for every process after the test.

### Device-resident buffers, and what a port must do to get the rate

**Which buffers can be resident.** The operand-shaped ones, and the
tables that index them: a `cft_run`'s three inputs and its output, and a
program run's three streams, its deposit window and - since 2026-09-12 -
its two scratch blocks, and its four index tables (ABI 0.14). Those all
grow with `n`, which is what makes a device copy worth keeping.

The rest of a program run is staged on every call, and the reasons are
structural rather than unfinished: the image and the constant bank do not
grow with `n` at all, the per-lane deposit counts are four bytes an
element whatever the format, and the lane mask is repacked for the
tile's own lanes on every launch. `cft_buffer_get_info` says what actually
happened to one buffer, and its `staged_why` says why, when a number
looks wrong.


The measured gap is the whole reason this exists. On the card at 135
MHz, through `cft_run` staging every operand on every call, one tile
does **141.8 / 81.4 / 40.3 / 20.0** M fma elements a second at
fp32/64/128/256. With the operands already on the device the same tile
does **462.6 / 235.1 / 118.7 / 59.6**, and four tiles do **1,833.9 /
937.2 / 474.0 / 238.4** (docs/BENCHMARKS.md). Everything below is the
machinery that lets `libcft` reach the second set, and none of it
changes an answer: the same call over the same bytes returns the same
bits and the same flags either way, which is what `device-test -b`
checks and what makes this an optimisation rather than a second
contract.

**What a port must do.** Four lines, and no second code path
(docs/INTEGRATION.md says when to take them, and when a program or a
reduction is the better path):

```c
cft_alloc(dev, bytes, &buf);                 /* instead of malloc  */
memcpy(cft_buffer_data(buf), src, bytes);    /* fill the mirror    */
cft_buffer_to_device(buf);                   /* publish it, once   */
/* ... many cft_run / cft_reduce calls on cft_buffer_data(buf) ... */
cft_buffer_from_device(out);                 /* collect the result */
```

That is the entire difference, and it is the difference `cft-bench
--resident` makes to its own numbers. On the software backend the same
four lines are an allocation and two no-ops, so the port stays one
program. Two rules complete it: **fill once, publish once, run many** -
a `cft_buffer_to_device` inside the loop asks for the transfer back -
and **read the output back before you read its memory**, because a run
that wrote a buffer leaves the device copy authoritative until
`cft_buffer_from_device`.

**Recognition** is a registry. `cft_alloc` records the buffer on its
device, and each of a call's operand pointers is resolved against that
list before dispatch: a pointer inside a live buffer becomes "this
buffer, at this byte offset", and anything else stays a plain pointer
and is staged. Interior pointers work, which is what lets a caller run
over a window of a larger allocation. The lookup is a linear scan
because the thing being counted is how many buffers one program holds
at once, and it lives in `host/src/device.c` rather than in the
backend, so it is C and testable without a card.

**A device copy is per (tile, role), not per buffer.** Each compute
unit's four AXI masters own one HBM pseudo-channel each
(`hw/link.cfg`, `hw/link_quad.cfg`), so memory reachable by tile 1's
`a` port is reachable by nothing else - not by tile 2's `a` port and
not by tile 1's `b` port. A buffer feeding a four-tile run as `a`
therefore has four copies, created lazily on first use as that role,
each in the group `kernel.group_id()` names for that argument. The
256 MB per-channel ceiling above applies to each of them: a buffer
larger than a channel simply is not made resident, and is staged in
slices exactly as a plain pointer is.

**Each copy holds that tile's window** - its slice of the run, padded
up to a whole 256-bit beat with zeros, which is byte for byte what
staging puts in a staging buffer. So the kernel argument is the copy
itself, at its own base address, and **no XRT sub-buffer is involved.**
That was a decision, and the alternative was measured before it was
rejected: a sub-buffer's offset must satisfy the device's base-address
alignment, which is **4096 bytes** on the XRT this project builds
against (`xrt_core::bo::alignment()`, XRT 2.14.354, measured on
cft2204), while `slice.h` cuts at 32-byte beats. Binding a window at
an offset the runtime is entitled to round is the one failure this
mechanism must not have; holding the cuts to 4096 instead would mean a
different partition for resident runs than for staged ones, which is
two answers where the contract promises one. Per-tile slice copies
avoid the question and cost less HBM as well, since each tile holds
its quarter rather than the whole array.

A copy is reused only when the window is the same one again - which is
the common case by construction, since the same call in a loop asks
for the same `n`, format and tile count - and nothing has changed the
mirror under that window since the copy was filled; otherwise it
refills, which costs exactly what staging costs and never more. **There
is no case in which residency is slower than the staged path it
replaces.** A change to the mirror stales only the copies over the
bytes it changed - a copy brought home, a result the library wrote on
the host (below) - so a buffer carved into windows (streams, a deposit
window, a program's counts) keeps the rest resident; only
`cft_buffer_to_device`, after which the caller may have written any of
it, stales every copy.

**Authority.** One mirror, several copies, and exactly one of them is
authoritative:

| after | authoritative | what a run reads |
|---|---|---|
| `cft_alloc`, `cft_buffer_to_device` | the host mirror | the mirror, copied into each window on first use |
| a run that wrote the buffer as `d` | the device copies that wrote | those copies; `cft_buffer_to_device` is refused until a read-back |
| `cft_buffer_from_device` | the host mirror again | the mirror |
| a run that FAILED once the device may have started it | nothing: the buffer is lost | nothing - refused by name until `cft_buffer_to_device` |

`cft_buffer_to_device` pushes nothing: every copy is marked stale and
refills at its next binding, for the window that binding needs. Pushing
eagerly would mean pushing the whole buffer into every tile's channel
and then pushing the right windows again at the first run.

**A publish over unread run results is refused** (Logan's rule,
2026-09-26). While a buffer holds a run's results nobody has read back,
`cft_buffer_to_device` returns `CFT_ERR_INVALID_ARGUMENT` with a
sentence and changes nothing. The library cannot tell whether the
caller wrote the mirror since the run - a store of the same bytes looks
like none, so no test of the contents can say - and each guess has
returned wrong bytes with `CFT_OK`: dropping the device's bytes lost the
results of a publish nobody wrote before (verifier-V7), and bringing
them home first put them over a caller's rewrite of the whole buffer
(verifier-V8). Read the buffer back first (which keeps the run's
results), then write and publish. The software backend has no device
copy to disagree with its mirror, and accepts every publish; a LOST
buffer's publish is accepted too, and drops what the device held.

**Breaking the read rule costs time, never correctness.** A buffer that
is device-authoritative and is fed in as an input is read back by the
library first, before the tile or the host layer can see the stale
mirror - so 9.4's infinity scan in `cft_reduce`, the software backend's
own loop, the entry points computed on the host (the transcendentals,
clause 5, the conversions, the augmented and formatOf arithmetic, the
payload and character operations and their strings, the scaled
products), a program's image at `cft_program_load` and its constant bank
at a run or a digest, an index table's bound check (`cft_run_ex`,
`cft_program_run_ex`), a scalar operand on `cft_run_ex`'s composed route,
and the next run all see the bytes the last run wrote. Until 2026-09-25
the entry points computed on the host read the stale mirror
(verifier-V7: `cft_exp` after a device ADD into the same buffer, 64 of 64
wrong with `CFT_OK`); until 2026-09-26 the image, the bank and the
strings did (verifier-V8); until 2026-09-27 the tables and that scalar
did - an out-of-range index a device run wrote was accepted, and a
scalar it wrote was taken from before (verifier-V9).

**The library's own writes keep the rule too.** An entry point that
writes a resident buffer's elements on the host - those above,
`cft_reduce`'s and `cft_reduce_seg`'s results, a program run's counts,
`cft_program_digest`'s digest, `cft_conformance`'s report, an output
whose binding was declined and staged - first brings home a run's bytes
over what it writes, and stales every device copy over it, so the next
run reads the new bytes. Until 2026-09-25 none did, and a run after such
a write read the bytes from before it, with `CFT_OK` (verifier-V7: nine
sequences, one to four tiles); the digest and the report were written
unannounced until 2026-09-27 (verifier-V9). `device-test -b`'s "stale
copies" holds every such entry point both ways - a run's bytes read on
the host, the host's bytes read by a run, and in place - against the
software backend, transcript for transcript, and holds the declined
outputs by running its sequences again with every output bind of a
fresh buffer declined (`CFT_XRT_BIND=decline-outputs`, a card
instrument; an output copy already live at the same window would be
reused, and a fresh buffer has none). Its "resident windows stay
resident" holds the other side: that a change to one window does not
refill another. **Out-parameters** - a flags word, a bus word, a
string's length, a bad index, `cft_conformance`'s count of cases - are
stores made FOR the caller, like any variable of the caller's: one that
lies in a resident buffer is the caller's own store into its mirror,
under the rules below. They are status words - most of them zeroed as
the call starts, and written as it ends when it runs, the device
backends' after the run; a call refused before it runs may leave them as
they were (verifier-V10) - so the library states the rule for them
rather than announce each one. An out-parameter must share no bytes
with any array the same call reads or writes: nothing checks it, and
what the call reads or leaves there then differs between backends
(verifier-V9: `bus_out` on an element of `cft_run`'s input read -2 on
the software backend and 479 on a device, `CFT_OK` both).

**Two stores the caller makes into a mirror.** One into a buffer a run
has written and nobody has read back: the publish after it is refused,
above, and `cft_buffer_from_device` then brings the run's bytes home over
the store, where on the software backend the store would stand - read a
buffer back before writing into it. And one with no
`cft_buffer_to_device` after it, which is the one thing the library
cannot see, because a plain store leaves no trace: the run then uses the
bytes the buffer last published, which is why the sync calls exist, and
`device-test -b`'s publish check is what proves publishing takes
effect.

**A lane mask reads the output it writes.** Under a lane mask a program
leaves a masked lane's deposit slots and scratch-out slots as they
were, so its resident deposit window and scratch-out block are made
current before the run, like an input: a device copy is kept only if it
already holds the newest bytes, and is otherwise filled from the mirror.
Until 2026-09-25 an output copy was never refreshed, and a masked lane
came back with whatever the device copy held - after an unmasked run and
a republish, the unmasked run's deposit in every masked lane (verifier-
V4). `device-test`'s "seq lane mask into resident outputs" holds both
shapes at every format.

**A failed run loses what it would have written.** A run that fails once
the device may have started it - a timeout, a fault the tile reported,
a run refused after it ran (the completion witness, above) - may have
written part of a resident window over bytes an earlier run left there
that never came home. Nothing can vouch for that buffer any more, so
`cft_buffer_from_device` on it, and any call that reads or writes its
elements - a run, an entry point computed on the host, a lane mask, a
bank, an image, an index table or a composed run's scalar read from it,
a digest or a report written into it - is refused with
`CFT_ERR_INTERNAL` and a
sentence, until `cft_buffer_to_device` publishes the mirror as the truth
again (which drops what the device held rather than bringing it home);
out-parameters are the caller's stores, above, and are not refused.
`cft_buffer_get_info` reports it with `device_authority` 0 and a
`staged_why` beginning "LOST:". Until 2026-09-25 the device copy kept
the earlier run's "written" mark and the failed run's bytes came back
with `CFT_OK` (verifier-V4). device-test plants the refusal with
`CFT_XRT_WITNESS=busy-after` over a window an earlier run left unflushed
and holds every one of those refusals, the report, and the recovery -
read back before anything runs over it, so a publish that kept the
failed run's bytes could not hide.

**A fill that failed is not a fill.** A device copy is current only once
its upload has succeeded. Until 2026-09-26 it was marked current before
the upload, so a fill whose upload threw - a staging failure, which the
caller may retry - left the copy "current" with the bytes it held before,
and the retry bound it resident: 64 of 64 results wrong with `CFT_OK`
(verifier-V8, N1). `CFT_XRT_UPLOAD=fail-fill`, a card instrument read at
the start of each run like `CFT_XRT_BIND` and `CFT_XRT_WITNESS`, makes
every fill of a resident copy in that run throw where XRT's upload would;
the run is refused with a sentence naming the instrument, nothing
started, the caller's output untouched and the handle usable. Unset or
empty plants nothing; any other value is refused by name
(`CFT_ERR_INVALID_ARGUMENT`). `device-test -b`'s "a failed fill's retry"
runs the sequence on every XRT device: a run fills a copy, the mirror is
rewritten and published, the run is repeated with the fill planted to
fail, and the run after that must give the software backend's bytes for
the rewritten operand. A build with the fix reverted gives other bytes
on the retry - on a one-tile image the old operand's, on the quad
bytes the leg reports as differing from the software backend's - which
is what the leg is written to catch; docs/VALIDATION.md records where it
has run. A software or remote handle keeps no device
copies, ignores the instrument, and the leg reports NOT TESTED there.

**What is not resident.** `cft_reduce`'s partials are the library's
own array; the composed reductions (`CFT_DOT`, `CFT_SUMSQ`,
`CFT_SUMABS`) pass through an internal scratch array, so those spend
one staged pass whatever their operands are; and
`cft_program_run_ex` binds `a`, `b`, `c`, `deposits`, the two
scratch blocks and the four index tables but stages the image, the
constant bank, the counts and the lane mask, none of which is
operand-shaped and two of which do not grow with `n` at all.

**Asking rather than assuming**, as everywhere else here:
`cft_caps.buffers_resident` says whether this device keeps device
copies, and `cft_buffer_get_info` says what one buffer actually got -
whether copies are live, whether a run has written it, and how many
operand bindings were served without a transfer against how many had
to copy, with the reason for the last copy in words. A residency
mechanism that quietly staged everything would return every right
answer and do nothing, so both the test leg and `cft-bench --resident`
print those counters beside their results rather than leaving a reader
to infer them from a rate.

### How it is tested without a card

`host/tests/device_test.c` opens the device backend and the software
backend at once, feeds them identical data, and compares - bits and
flags, every supported format, opcode and attribute. Anything that
differs is a device-path bug by definition, because the software
backend is the one replayed against the golden model.

    bash hw/run-device-test.sh cardday/quad_emu/cft_hw_emu.xclbin -n 64

It runs against a **hw_emu image with no card present**, which is the
point: four-CU partitioning gets exercised, and its bugs found, before
any hardware exists. Beyond agreement it checks partition invariance -
one call over n against a sequence of calls over slices of it, which
is what the library does internally across tiles - at sizes chosen to
straddle beat and tile boundaries (1, 2, 3, 7, 8, 9, 31, 32, 33, 37).

The same binary is what to run on the card. Only the xclbin changes.

`-b` is the device-resident leg: the same elementwise matrix and the
same reductions, run through `cft_alloc`'d operands, and every byte
and every flag compared against the same calls on plain host pointers
AND against the software backend. It adds four claims the pointer path
cannot make - back-to-back runs on resident operands do not drift, an
output buffer used as an input without being read back gives the run
that just happened rather than the one before it, `cft_buffer_to_device`
takes effect, and at least one binding on a device that reports
resident buffers was actually served without a transfer. It runs
against `sw` too, which is how the leg itself is proven able to fail
before an hour of emulation is spent on it:

    ./device-test sw -b -n 256          # the contract, no card
    bash hw/run-device-test.sh <image> -b -n 4096

## What has been on silicon, and what has not

Everything above was written and exercised in emulation first, and the
paragraph here used to say nothing had touched silicon. That stopped
being true on 2026-09-08 (docs/CARDDAY.md is the runbook, docs/VALIDATION.md
the record):

- **The device backend, on a card.** Both card-day images - one tile
  and four - replayed the published sets through this API on an Alveo
  U50: 168 sets, 1,071,635 cases, all matching, once through each,
  with `device-test`'s full matrix and its partition and reduction legs
  clean beside them.
- **Programs, on a card.** The sequencer's revisions 2 and 3 and the
  deeper read-ahead each got their own pair, built, verified and run
  (docs/CARDDAY.md's "Before the day" list carries the dates).
- **The resident buffer path, on a card.** `device-test -b` holds every
  byte and every flag of the `cft_alloc` path to the staged path on the
  card, and `cft-bench --resident` measures what it buys
  (docs/BENCHMARKS.md).

What has NOT been on silicon is the multi-card and multi-host case: the
determinism claim across two different devices in two different
machines still rests on one card, on emulation, and on the software
backend. docs/VALIDATION.md is where that gets recorded when it exists.

## Reductions, and why they are a second entry point

`cft_reduce` landed in VERSION 0x500. It is separate from `cft_run`
rather than another opcode through it, and the reason is a promise
`cft_run` makes: element i of the output depends on element i of the
inputs. A reduction cannot keep that promise - it returns ONE element
however large n is - so issuing `CFT_SUM` through `cft_run` is
`CFT_ERR_INVALID_ARGUMENT` rather than a plausible-looking array.

The tree shape is part of the contract, not an implementation detail:
each node splits so its left child is the largest power of two
strictly below the range, evaluated with the caller's rounding
attribute at every node. Never a sequential accumulation, never
reassociated, never padded. That is what lets two conforming
implementations agree bit for bit, and what lets four tiles agree with
one. `python/cft_golden/reduce.py` is the definition.

Two consequences that surprise people, so they are written into the
header: n = 0 gives +0.0 and raises nothing, and n = 1 gives a[0]
verbatim - one leaf means zero additions, so not even a signalling NaN
is quieted.

`CFT_DOT` is advertised and is not separate hardware. The contract
makes `dot(a,b) == sum(mul(a,b))` exact, flags included, so the
library issues an elementwise MUL and then a SUM. The alternative was
a multiply pass sharing the accumulator's pipe with tagged results and
arbitration between muls and adds - the most schedule-sensitive logic
in the engine, for one saved round trip. The composition property went
into the contract partly so this choice would exist.

That choice paid twice: `CFT_SUMSQ` and `CFT_SUMABS` are the same
composition over a different leaf, and the other three of clause 9.4 -
the scaled products, which return a pair - are named host entry points.
See "The rest of clause 9.4's reductions" below.

## Division and square root: composed, not opcodes

`cft_div` and `cft_sqrt` landed with CAPS opcode-group bit 14. They
are correctly rounded per 754-2019 5.4.1 in the caller's attribute,
with the full flag set - and they are not opcodes, because the tile's
divide hardware is deliberately two small seed tables
(`CFT_RECIP_SEED`/`CFT_RSQRT_SEED`, exposed through `cft_run` like any
opcode) and the FMA it already had. The library composes them:
prenormalise, centre, seed, Newton, a truncating Markstein finish
driven to floor by a restore step, the guard MEASURED from an exact
residual, one rounding.

The composition is the same fixed sequence on every backend. Floating
steps are `cft_run` calls - on a device they run on the tile - and
the integer bookkeeping between them (classify, the ulp steps, the
final pack) is exact host arithmetic, the same division of labour the
reduction fold draws. `python/cft_golden/sequences.py` is the
sequence's specification, held bit-identical to the contract `div`
and `sqrt` by its own test matrix; `host/tests/divsqrt_check.py`
re-proves the C port over the same operand families, flags compared
per element.

Flags follow the per-run granularity rule: every step is its own run,
so the scaffolding's flags are discarded, and what the caller sees is
derived the way the contract derives it - invalid and divideByZero
from operand classes, inexact/underflow/overflow from the single real
rounding. A device whose bitstream predates the seed group answers
`CFT_ERR_UNSUPPORTED` rather than running a sequence it cannot start.

The cost is honest: roughly 25-30 elementwise passes per call. That
is the price of correct rounding built from an FMA - on any
implementation of this route - and it buys the property the project
exists for: the same bits from the laptop and the card.

**On a device the passes are one program; since 2026-09-14 the WHOLE
operation can be.** The program route folds the passes into a
sequencer program with the classify/centre and the final rounding still
on the host (three deposits a lane, two host loops); cft-rebound
measured that shape at 1.6 us an element at binary128 on the card
against 4.3 ns for an FMA on the same tile. `python/cft_golden/divfull.py`
puts the prep and `round_pack` into the instruction stream too: the
raw operands go in, the correctly rounded result and its five flags
come out as two deposits, and libcft computes nothing per element - it
copies one deposit and ORs the other. One image a format (BANK_EXT: the
rounding mode is the run's data, the bank's last five words), generated
from the model into `host/src/divfull_images.h` by
`python/gen_divfull.py` and held to it by the `generated` gate; the same
images are `programs/divfull-*.cfta` and `sqrtfull-*.cfta` as text.

It is OPT-IN (`CFT_DIVSQRT_FULL=1`), because measured on the card the
same afternoon it is slower: 2.33 us an element against the older
route's 1.70 at binary128, n = 768. The host work it removes is about
0.3 us an element; the 167 instructions it adds cost 1.1 ms at 384
beats, because on this tile a sequencer instruction costs ~2.2 cycles
a beat and a program run carries a fixed cost per LANE of 0.07-0.18 us
before any instruction runs (docs/ROADMAP.md, workload ask 8, has the
breakdown). What the whole program buys is the contract's bits inside
a resident program, where the alternative is a round trip. With the
switch set, `cft_div` and `cft_sqrt` take it first on any
program-capable device and fall back by `CFT_ERR_UNSUPPORTED` - a tile
whose caps lack `BANK_PTR`, `REGS32` or `kx` refuses the image by name,
d untouched - to the older program route and then to the chunk route;
the software backend keeps the chunk route, which remains the
definition. The bits are the contract's on every route:
`host/tests/divsqrt_check.py` runs the same matrix over all three,
34,384 cases each, flags per element as well as per batch.

## The clause-5 completion set (ABI 0.2)

Everything clause 5 still asked for after div/sqrt landed on
2026-09-01, in one additive ABI bump: `cft_rint`, `cft_scaleb`,
`cft_cmp_sig`, `cft_convert`, `cft_cvt_from_/to_{i32,u32,i64,u64}`,
`cft_logb`, `cft_next_up`/`_down`, `cft_class`, `cft_total_order`
(`_mag`), `cft_rem`. The full semantics live in cft.h's own doc
comments and docs/DETERMINISM.md; what belongs HERE is the design
split, because it explains every signature:

**Three are composed**, exactly as cft_div is. `cft_rint` is the
magic-constant addition - `(x + copysign(2^(p-1), x)) -
copysign(2^(p-1), x)` under the caller's attribute, two adds whose
rounding at integer weight IS the operation - with host bookkeeping
substituting the already-integral, infinite and NaN lanes and
synthesising the contract flags (the named variants signal nothing;
only `Exact` reports inexact). `cft_scaleb` multiplies by the exact
float `2^n` whenever it exists, so the multiply's own flags are the
contract flags; above emax it stages in chunks whose saturation is
proven consistent, and beyond the subnormal floor - where no exact
factor exists and uniform staging would round twice - it packs each
lane once on the host instead. `cft_cmp_sig` takes the quiet
predicate's value from the tile and synthesises invalid-for-any-NaN.
`python/cft_golden/sequences.py` specifies the first two routes and
holds them bit-identical to the contract.

**The rest are host operations**, and the reason is worth stating
plainly: they contain no floating-point arithmetic AT ALL. A format
conversion is one `round_pack` of an exactly-known value; nextUp is
an increment on the encoding; totalOrder is an unsigned compare of a
key transform; remainder is exact integer reduction. There is nothing
for a device to accelerate, so no backend pass is issued and the
device argument is context. They are bit-identical across backends by
construction rather than by testing - and tested anyway.

Two contract choices a porter must not miss: `cft_cvt_to_*` pins the
invalid-case delivered values (which 754 leaves open) to RISC-V's
FCVT table, and `cft_class` pins its ten values to RISC-V's fclass
bit indices - both because this project already speaks RISC-V for
rounding encodings and tininess, and one table beats two.

`cft_rem` is the one entry point with a cost note: the C walks the
exponent gap a quotient bit at a time in p-bit integer work (the
model does one unbounded divmod; `clause5_check.py` holds the two
identical, true full-gap fp256 case included - "true" because a
power-of-two divisor exits the walk early, which is exactly how the
first version of that directed case fooled itself). Typical calls
are a handful of steps; the walk tops out at emax - emin + p - 2,
~524.5k steps at fp256 - about ten milliseconds on the host, PER
adversarial lane, so an array full of such pairs pays it per
element.

## The phase-1 transcendentals (ABI 0.3)

`cft_exp`, `cft_expm1`, `cft_exp2`, `cft_log`, `cft_log1p`, `cft_log2`,
`cft_log10`, `cft_pow` and `cft_hypot`, added 2026-09-02 in one
additive bump. **Correctly rounded** at every format under every
attribute, with IEEE 754-2019 clause 9.2.1's special values and the
contract's exact flags - not "accurate to an ulp", not "faithful".

That distinction is the reason they are here at all. A correctly
rounded result is defined by the mathematics, so every correct
implementation returns the same bits and this library's answer can be
scored against any of them - which is what the whole project is for. An
*accurate* exponential is a different thing: two of them disagree in
the last bit on a percentage of inputs, neither can be scored, and
"the same bits everywhere" quietly stops being true in exactly the
places nobody looks. A determinism contract that stopped at the
arithmetic and shipped an approximate `exp` would have a hole in it the
size of every application that uses one.

**They are HOST operations, and that is a design decision with a
reason.** No `cft_run` pass is issued, so there is no bus word and no
`bus_out` argument, and the device argument is context - the same shape
the clause-5 operations take when they contain no floating-point
arithmetic. But the reason is different, and worth stating because it
is what a phase-2 optimisation would have to work around:

`cft_div` composes from the tile's opcodes because division has an
exactly measurable residual. Given a candidate quotient q, `a - q*b` is
one fused multiply away and is EXACT, so its sign says which side of
the rounding boundary the true quotient falls on. `exp` has no such
residual. Nothing an FMA can compute tells you which side of a boundary
`e^x` lies on; only more precision does, and more precision means a
multiprecision evaluator, which is integer work. A tile-assisted fast
path for the narrow formats is a plausible later optimisation - the
tile's FMA could carry a polynomial, with the host deciding only the
cases it cannot - but it would have to reproduce these bits exactly,
which makes it an optimisation and not a different answer.

*Note of 2026-10-21.* For six of these (exp, expm1, exp2, log, log1p
and log2) a tile path exists now, but not behind these calls: they stay
host operations, and the tile runs the six as routines of a program the
language compiles (M1's build, 2026-10-13 to 2026-10-19;
docs/TRANSCENDENTALS.md, "The six on the tile").

The signatures follow the clause-5 host operations exactly:

```c
cft_exp  (dev, fmt, rnd, a,    d, n, &flags);
cft_pow  (dev, fmt, rnd, a, b, d, n, &flags);
cft_hypot(dev, fmt, rnd, a, b, d, n, &flags);
```

`d` may alias `a` or `b`; `n` is arbitrary; `b` is not optional for the
two binary functions. A batch is one C call and the flag word is the OR
across it, as everywhere else.

**inexact is raised for every result except the exact ones, and those
are decided by exact arithmetic rather than by a tolerance**: exp and
expm1 only at zero, log and log1p only at 1 and 0, exp2 at an integer
argument, log2 at a power of two, log10 at a power of ten the format
represents, pow when the true value is a dyadic rational, hypot when
x^2 + y^2 is a perfect square. `hypot(3, 4)` is 5 and raises nothing at
all, which is the observable difference between a correctly rounded
implementation and an accurate one.

**If an input cannot be shown correctly rounded, the call returns
`CFT_ERR_INTERNAL`** rather than a plausible number. The library
evaluates at a working precision and raises it until both ends of an
enclosure round the same way; the cap on that escalation is sized so
that no input the formats can express should reach it, and reaching it
is a refusal. docs/TRANSCENDENTALS.md carries the arithmetic behind
that sizing, the exact-case decision procedures, the error bounds and
the Table Maker's Dilemma stated honestly.

Two contract choices a porter must not miss. `pow(+-0, -inf)` is +inf
and signals NOTHING - it is the |x| < 1 row, and the divideByZero is
the pole at a FINITE negative exponent rather than the limit. And a
signaling NaN is not covered by 9.2.1's "even a quiet NaN" rows, so
`pow(sNaN, 0)` raises invalid and delivers the canonical quiet NaN
where C returns 1; that deviation is deliberate and documented rather
than accidental.

The vectors carry them: `<fmt>-transcend[-<rnd>].jsonl`, twenty new
sets in the published directory, replayed by `cft_conformance` like
everything else. They are separate files because these are library
entry points rather than opcodes - a case names a FUNCTION, and there
is no opcode field to put that in - which also means a consumer that
predates ABI 0.3 reads exactly the files it always read.

## The phase-2 trigonometrics (ABI 0.4)

`cft_sinpi`, `cft_cospi`, `cft_tanpi`, `cft_asin`, `cft_acos`,
`cft_atan`, `cft_atan2`, `cft_asinpi`, `cft_acospi`, `cft_atanpi` and
`cft_atan2pi`, added 2026-09-03 in one additive bump. **Correctly
rounded** at every format under every attribute, with clause 9.2.1's
special values and exact flags, on exactly the terms the nine above
are.

**What these eleven have in common is what they do NOT need.** The
phase-1 note said the rest of clause 9 wanted an argument reduction
against pi carried to hundreds of thousands of bits at fp256. These are
the functions that want no such thing:

- `sinPi`'s reduction is `x mod 2`, and every operand is a dyadic
  rational, so that reduction is a MASK on the encoding and is exact at
  every magnitude. `sinPi` of the largest finite binary256 is a zero
  decided by integer arithmetic.
- The inverse functions take an argument in [-1, 1] or a ratio, so
  there is nothing to reduce; pi enters only as a factor of the answer.

`sin`, `cos` and `tan` of a RADIAN argument were a different problem
and arrived in phase 3, below.

The signatures follow the nine exactly, and `atan2` takes y first as C
does:

```c
cft_sinpi  (dev, fmt, rnd, a,    d, n, &flags);
cft_atan2  (dev, fmt, rnd, y, x, d, n, &flags);
cft_atan2pi(dev, fmt, rnd, y, x, d, n, &flags);
```

**The exact cases are a much larger table than phase 1's, and every one
of them raises nothing.** Niven's theorem bounds the forward set:
`sin(pi r)` is rational for a rational r only at 0, +-1/2 and +-1, and
a dyadic r cannot reach +-1/2, so `sinPi` and `cosPi` are exact exactly
at the half-integers and `tanPi` exactly at the quarter-integers (with
the half-integers a pole). Hermite-Lindemann bounds the inverse set:
`asin`, `atan` and `atan2` of a nonzero dyadic rational are
transcendental, so they are exact only where the answer is a zero, and
`acos` only at `acos(1)`. The Pi-forms get Niven's larger table -
`asinPi(+-1) = +-1/2`, `acosPi(+-0) = 1/2`, `acosPi(-1) = 1`,
`atanPi(+-1) = +-1/4`, `atanPi(+-inf) = +-1/2`, and `atan2Pi` exact on
every axis and every diagonal. `asinPi(1/2)` is exactly 1/6, which is
rational but NOT dyadic, so it is inexact and still decidable - the
distinction is the whole reason the enumeration is finite.

Rows a porter should not have to infer, each confirmed against MPFR
4.2.2 before it was written down:

- `sinPi` of an integer is a zero with the sign of the ARGUMENT, not of
  `(-1)^n`: `sinPi(1) = +0`, `sinPi(-1) = -0`.
- `cosPi(n + 1/2) = +0` for every n and both signs, because cosPi is
  even and that zero has no sign to carry.
- `tanPi` is `sinPi/cosPi` in every respect, signs included, so
  `tanPi(1) = -0`. At a half-integer it is `+-infinity` with
  **divideByZero** - 7.3's rule for an exact infinity from finite
  operands.
- **`tanPi` cannot overflow at any format here.** A representable
  argument is at least `2^-p` from a pole, so `|tanPi| < 2^p`, far
  inside emax at all four rungs. Overflow cannot occur anywhere in this
  set; underflow can, and comes through the same `round_pack` as
  everything else.
- `sinPi`, `cosPi` and `tanPi` of an infinity are invalid - there is no
  limit there - and `asin`/`acos` and their Pi forms are invalid for
  `|x| > 1`.
- **`atan2(+-0, -0) = +-pi` and `atan2Pi(+-0, -0) = +-1`**: a minus
  zero denominator names the negative real axis. It is the row
  implementations most often miss, and the Pi form is EXACT where the
  radian form is an inexact rounding of pi - which is, in one line, why
  atan2Pi exists as a separate function.
- A quiet NaN does NOT outrank atan2's table the way it outranks pow's.

The vectors carry them in the same `<fmt>-transcend[-<rnd>].jsonl`
files, which now name twenty functions rather than nine. A consumer
built against ABI 0.3 and handed a 0.4 set fails on the NAME of a
function it does not know, which is the refusal it should give.

## The phase-3 radian trigonometry and the hyperbolics (ABI 0.5)

`cft_sin`, `cft_cos`, `cft_tan`, `cft_sinh`, `cft_cosh`, `cft_tanh`,
`cft_asinh`, `cft_acosh` and `cft_atanh`, added 2026-09-03 in one
additive bump. **Correctly rounded** at every format under every
attribute, with clause 9.2.1's special values and exact flags, on
exactly the terms the twenty above are. `sin`, `cos` and `tan` take
their argument in RADIANS; `cft_sinpi` and friends are the same
functions of a half-turn and are a different, cheaper problem.

**What these needed that the twenty did not.** One thing, and only
the first three need it: `x mod (pi/2)` for an argument as large as
2^262143. That is a Payne-Hanek reduction against a stored 2/pi of
270,336 bits (`host/src/mp_2opi.h`, generated, never transcribed,
derived twice), and the cancellation it has to survive is a
MEASUREMENT rather than a theorem - the irrationality measure of pi is
far too weak to bound it at this exponent range. The reduction
measures the cancellation from the bits it has and widens its window
until the working precision is covered; past what the stored constant
covers it REFUSES with `CFT_ERR_INTERNAL`, as everything else in this
contract does rather than return a plausible number.
docs/TRANSCENDENTALS.md has the design, the error bound and the
measured cancellation per format. The six hyperbolics need no
reduction and no new constant: they are exp and log in different
clothes, in the cancellation-free forms phase 1 already justifies.

The signatures follow the twenty exactly - unary, host operations, no
bus word:

```c
cft_sin  (dev, fmt, rnd, a, d, n, &flags);
cft_atanh(dev, fmt, rnd, a, d, n, &flags);
```

**The exact cases are the zeros, and that is a theorem.**
Hermite-Lindemann: `e^z` is transcendental for every nonzero algebraic
z; `sin(x) = a` algebraic makes `e^(ix)` a root of `z^2 - 2iaz - 1`,
and `sinh(x) = a` makes `e^x` a root of `z^2 - 2az - 1`, so both force
x = 0. So sin, tan, sinh, tanh, asinh and atanh are exact only at +-0,
cos and cosh only at 0 (giving 1), acosh only at 1 (giving +0) - and
every other result is inexact. There is no half-integer table here the
way there is for sinPi: an odd multiple of pi/2 is irrational, so no
representable argument is a zero of cos or a pole of tan.

Rows a porter should not have to infer, each confirmed against MPFR
4.2.2 before it was written down:

- sin, cos and tan of an INFINITY are invalid: no limit exists.
- `tanh(+-inf) = +-1` EXACTLY, raising nothing - a limit that happens
  to be representable.
- `atanh(+-1) = +-infinity` with **divideByZero**, 7.3's rule for an
  exact infinity from finite operands; `|x| > 1` is invalid,
  infinities included.
- `acosh(x)` for any x below 1 is invalid - zeros, every negative
  value, and -infinity. `acosh(+inf)` is +infinity.
- sinh and cosh OVERFLOW for a large argument, through round_pack, so
  roundTowardZero delivers maxfinite. tan can overflow too, near a
  pole - how close a representable argument comes to one is measured,
  not bounded; sin, cos, tanh, asinh, acosh and atanh cannot.
- UNDERFLOW happens for sin, tan, sinh, asinh, atanh and tanh of a
  tiny argument and follows clause 7 through the same round_pack.
- A signaling NaN raises invalid and delivers the canonical quiet NaN,
  as everywhere else in this contract.

The vectors carry them in the same `<fmt>-transcend[-<rnd>].jsonl`
files, which now name twenty-nine functions: 242,915
transcendental cases of 478,915 at `make vectors`'
arguments. A consumer built against ABI 0.4 and handed a 0.5 set fails
on the NAME of a function it does not know, which is the refusal it
should give.

## The augmented arithmetic operations (754-2019 clause 9.5)

`cft_augmented_add`, `cft_augmented_sub` and `cft_augmented_mul`,
added 2026-09-03 as part of the 0.6 step. They are unlike everything
above them in two visible ways, and both are the standard's doing
rather than this library's.

**They return a PAIR.** Each writes two arrays: `r`, the operation
rounded, and `e`, the error that rounding made. Together they carry
the exact result the format cannot hold.

```c
cft_augmented_add(dev, fmt, a, b, r, e, n, &flags);
cft_augmented_mul(dev, fmt, a, b, r, e, n, &flags);
```

That is the primitive under compensated summation, exactly rounded dot
products, and double-double arithmetic. Every one of those is written
today out of TwoSum and Dekker splitting - sequences of ordinary
operations that reconstruct the residual by hand, correctly only under
assumptions about association, contraction and intermediate precision
that a compiler is free to break and routinely does. Here it is a
library call with a standard behind it and a vector set scoring it.

**They take NO rounding attribute.** 9.5 fixes the rounding itself:

> This standard specifies a single rounding direction to be used in the
> operations in this subclause, defined as roundTiesTowardZero: the
> floating-point number nearest to the infinitely precise result shall
> be delivered; if the two nearest floating-point numbers bracketing an
> unrepresentable infinitely precise result are equally near, the one
> with smaller magnitude shall be delivered.

That direction is not one of clause 4.3's five attributes, and this
library does not add a sixth attribute for it. There is no `cft_round`
parameter in the signature because there is nothing to pass. Inside,
`round_pack` learns it as an internal rounding DIRECTION
(`CFT_SF_RTTZ`, value 16 - outside the three-bit MODE field the five
attributes encode into), reachable from `host/src/augmented.c` and from
nowhere a caller can steer; the API layer's own attribute range check
is 0..4 and always was.

The tie rule differs from roundTiesToEven **only at an exact midpoint,
and only where the lower neighbour's last bit is odd**. An
implementation that quietly used roundTiesToEven would pass every test
that did not aim at exactly that case, so the vector pools aim at it at
every binade edge the format has.

**HOST operations**, like the clause-5 set and the transcendentals: no
`cft_run` pass is issued, no bus word is produced, `dev` is context. A
tile-composed route - a TwoSum, or an FMA residual for the product -
is a plausible later fast path and would have to reproduce these bits
exactly; it is not what runs today, and the rounding is a reason as
well as the arithmetic, since the tile's five attributes do not include
this one.

`r` and `e` must be different buffers - two writes to one buffer have
no well-defined ordering, so that call is `CFT_ERR_INVALID_ARGUMENT`
rather than a plausible answer. Either may alias `a` or `b`: each
element is read before either output is written.

### The rows a porter should not have to infer

- **Any NaN operand gives the canonical quiet NaN as BOTH results**
  ("propagates a NaN as both results"), invalid raised only for a
  signaling one. An invalid operation - `inf + (-inf)` for the sum,
  `inf * 0` for the product - "produces the same quiet NaN for both
  outputs" with invalid raised.
- **An infinite r gives that infinity as both results.** From an
  infinite OPERAND it signals nothing; from overflow it signals
  overflow and inexact.
- **The overflow threshold is a midpoint, and landing ON it is
  silent.** 9.5: a magnitude "greater than b^emax x (b - 1/2 b^(1-p))
  shall round to infinity with no change in sign", and one "equal to
  b^emax x (b - 1/2 b^(1-p)) shall round to b^emax x (b - b^(1-p))".
  At binary32 that midpoint is `maxfinite + 2^103`: it delivers
  maxfinite and raises **nothing**, because inexact is signalled "only
  when roundTiesTowardZero(x + y) overflows". One ulp higher overflows
  to an infinity in both outputs. Note that overflow here always
  delivers an infinity, in both directions - "roundTiesTowardZero
  carries all overflows to infinity with the sign of the intermediate
  result" - unlike roundTowardZero, which never does.
- **UNDERFLOW is a statement about the ERROR TERM.** It is raised when
  e is "non-zero and lies strictly between +-b^emin". Since e is exact,
  that is **underflow without inexact** - the one place in this
  contract where those two part company, and the one flag combination
  no other operation here can produce. A subnormal `r` with an exactly
  representable residual raises nothing at all: "the operation's
  subnormal and zero results are exact".
- **The sign of a zero e is r's sign**, when the residual is exactly
  zero: `augmentedAddition(-3, 0)` is `(-3, -0)`. r's own zero sign is
  6.3's - `+0` for an exact cancellation (roundTiesTowardZero is not
  roundTowardNegative), the operands' sign for like-signed zeros, the
  XOR of the signs for a product. A residual that is non-zero and
  merely ROUNDS to zero keeps the sign of the exact residual instead,
  by 6.3's rule for a result "that is zero because of rounding".
- **e is always representable for the sum and the difference.** Both
  operands are integer multiples of the format's smallest quantum, so
  the exact sum is one too; the residual is at most half an ulp of r,
  which needs at most p significant bits on a grid the format has. 9.5
  gives augmentedAddition no non-representable case at all, and the
  model and the library both ASSERT it rather than trusting it - the
  model raises, the library returns `CFT_ERR_INTERNAL`.
- **`cft_augmented_mul` has the one exception 9.5 names**: a product
  residual with "non-zero digits ... strictly between
  +-b^(emin-p+1)". It delivers that residual ROUNDED the same way, with
  underflow and inexact raised. That is the only case in which
  `r + e` is not exactly `x op y`, and the only case in which either
  operation raises inexact without overflowing.

### How they are scored

`python/cft_golden/augmented.py` defines every bit and flag. The
vectors get a third schema and a third family of files -
`<fmt>-augmented.jsonl`, one per format, with `"r"` and `"e"` per case
and **no `"rnd"` field**, whose absence is normative: there is no
attribute to record. `cft_conformance` replays them the same two ways
as everything else, one element at a time for exact flags and then as
arrays for the batch loop.

`host/tests/augmented_check.py` is the C-against-model sweep, and it
checks one thing the vectors cannot: the pair identity `r + e == x op
y`, in exact Python integers, **on the library's own output**, over the
whole pool with the two documented exclusions named rather than
tolerated. `host/tools/mpfr_check.c` arbitrates the values against
MPFR - which has no roundTiesTowardZero, so the harness takes the exact
value from MPFR at a precision that provably holds it, proves it did
by requiring a zero ternary, and applies 9.5's tie rule itself; the
banner above `check_augmented` says exactly which half of that is an
independent oracle and which is a restatement.

## The rest of clause 9.4's reductions (part of the 0.6 step)

`cft_reduce` shipped with two of the seven reductions 754-2019 9.4 asks
a language to define. The other five landed 2026-09-03:
**sumSquare, sumAbs, scaledProd, scaledProdSum and scaledProdDiff.**
docs/DETERMINISM.md holds the contract - the tree, the scaling rule,
the exception rules; what belongs HERE is the API shape and why it is
that shape, because the five did not all arrive through the same door.

**Two are new `cft_reduce` opcodes, and they are COMPOSITIONS.**
`CFT_SUMSQ` (28) and `CFT_SUMABS` (29) append to the enum after the
divide/sqrt seeds. Neither is separate hardware and neither needs to
be, for exactly the reason `CFT_DOT` is not: they are the same tree
over a different leaf, so the library issues

    CFT_SUMSQ  ->  cft_reduce(CFT_DOT, a, a)
    CFT_SUMABS ->  cft_run(CFT_ABS, a), then cft_reduce(CFT_SUM)

and the device and software backends agree by construction rather than
by testing. The cost is one scratch buffer for sumAbs - the same trade
`CFT_DOT` already makes for its multiply pass - and one dot for
sumSquare, which costs nothing extra at all.

9.4's one divergent row is applied above both backends, and lazily.
The standard puts an infinity ahead of a NaN for these two, where sum
and dot put NaN first, so a vector holding both returns `+inf`. That
cannot come out of a tree, so the library overrides it - but only after
checking, because no term of either operation is negative, that the
tree's answer is a NaN at all. The scan for an infinity therefore runs
only on a vector that produced one, instead of on every call, which on
a device backend is the host reading the whole input array.

`cft_supports()` accounts for the composition: `CFT_SUMSQ` also needs
the arithmetic group and `CFT_SUMABS` the sign group, so asking about
the opcode itself is the right question and a device missing one says
`CFT_ERR_UNSUPPORTED` before the sequence starts.

### maxall (2026-09-12), the third composition and the only one with no tree

`CFT_MAXALL` (31) is a maximum over the array - 754-2019 9.6 `maximum`,
reduced. It is **not** one of 9.4's seven; it exists because a real
workload asked for it (`cft-rebound/docs/HARDWARE.md`: the convergence
test of an N-body integrator reads `3N x E` deposits per corrector pass,
and a maximum on the device keeps it there).

It is a composition like the two above, but not the same kind. Those are
the sum tree over a different leaf; a maximum cannot be written as a sum
at all. What makes it cheap is the opposite property:

    CFT_MAXALL  ->  ceil(log2 n) x cft_run(CFT_MAX, first half, second half)

**It has no tree contract, and that is the whole design.** 754-2019
`maximum` is exactly associative and commutative *including its flags*:
any NaN yields a canonical quiet NaN rather than a propagated payload,
`invalid` is raised exactly when some operand is signalling and every
element is an operand of one comparison whatever the shape, and
`max(+0, -0)` is `+0`, which is also the maximum among zeros. So every
shape agrees. Three consequences follow, and they are the reason this
reduction is simpler than the other four rather than harder:

- the halving above, a left fold, and the sum tree's own shape all
  return the same bits, so none of them had to be named the contract;
- four tiles fold their partials with a maximum, with nothing to get
  right twice - the failure mode docs/DETERMINISM.md describes for a
  sum's fold cannot arise;
- a hardware maxall, added later behind CAPS2[8] (2026-09-14), returns
  these same bits. The composition is therefore a complete answer and
  not a staging post.

The published sets score it: 1,280 cases across the reduction families,
and `host/tests/reduce_check.py` compares the library's halving against
the model's left fold, which TESTS the associativity above instead of
assuming it.

Two edges, both inherited and both already true of `CFT_SUM`: a single
element is returned verbatim with no flags, so maxall of one signalling
NaN is that pattern rather than a quiet one; and the rounding attribute
is accepted and unused, because a maximum selects an operand instead of
computing one.

The empty array is **-infinity** - the identity that loses to every
other value. 754 says nothing about an empty reduction, so this is
chosen, and chosen so that folding an empty range into a non-empty one
cannot change it. A `+0` there, the additive identity the other four
use, would win against every negative element.

`cft_supports()` answers for it through the reduction group and also the
**min/max** group, since that is what it composes from. And `cft_run`
refuses it, as it refuses every reduction: opcode 31 reaching a tile
would be decoded as elementwise - `cfg_is_reduce` is `(cfg_op ==
8'd24)` - and would write `n` elements where the caller sized one, which
is memory corruption rather than a wrong number - on every tile before
VERSION 0x900. Since it (2026-09-14, ABI 0.13) opcode 31 is a streaming
maximum behind CAPS2[8], so `cft_reduce(CFT_MAXALL)` is one pass on such
a tile; the software definition below is unchanged and `cft_run` still
refuses the opcode as it refuses every reduction. The composition
therefore sits above the backend dispatch, and no tile without CAPS2[8]
ever sees the opcode.

**Three are named host entry points**, because they return a PAIR:

```c
cft_scaled_prod     (dev, fmt, rnd, a,    pr, &scale, n, &flags);
cft_scaled_prod_sum (dev, fmt, rnd, a, b, pr, &scale, n, &flags);
cft_scaled_prod_diff(dev, fmt, rnd, a, b, pr, &scale, n, &flags);
```

A pair does not fit through `cft_reduce`, which delivers one element.
Three names rather than one call with a `kind` argument, and the reason
is the same one docs/DETERMINISM.md's reassignment hazard records:
these issue no device pass, so a `kind` enum would be a second opcode
space living beside `cft_op` with none of an opcode's meaning and all
of its stale-number risk. The arities differ too - one vector, then
two - so three functions check at compile time what one would check at
run time. Every other pair-free host operation in the header is named
this way (`cft_div`, `cft_pow`, `cft_atan2`), and these follow it.

`scale` is an `int64_t` out-parameter; neither it nor `pr` may be NULL.
`pr` receives ONE element. **These are HOST operations** - no `cft_run`
pass, no bus word, `dev` is context - for the plainest possible reason:
there is no tile accumulator for a scaled product. The accumulator
streams ADDs. So there is nothing here for a device to carry, and the
results are bit-identical across backends by construction, the same
shape the transcendentals take.

The cost note is short. `cft_scaled_prod` allocates nothing at all -
its factors are the caller's own array - and the other two allocate one
scratch buffer of `n` elements for the rounded leaf sums. Every node is
one multiply and an exact binade extraction, so a scaled product is
about the price of a dot.

**The vectors carry all seven**, in a THIRD set type:
`<fmt>-reduce[-<rnd>].jsonl`, 512 cases and 10,872 elements per file
(448 and 9,513 until maxall's 64 cases a file joined them on
2026-09-12), 20 files. It had to be a new type - a reduction's operand
is a whole vector whose length is part of the case, and both existing
schemas are one line per case with a fixed number of single-element
operands. The scaled products' cases carry `pr` and `sf` where the
others carry `d`, because a set that recorded only the significand would
score half the operation. Before this the published sets carried no
reductions at all, not even `sum`.

## The rest of table 9.1 (part of the 0.6 step)

`cft_exp2m1`, `cft_exp10`, `cft_exp10m1`, `cft_log2p1`, `cft_log10p1`,
`cft_rsqrt`, `cft_powr`, `cft_pown`, `cft_compound` and `cft_rootn`,
added 2026-09-03. **Correctly rounded** at every format under every
attribute, with clause 9.2.1's special values and exact flags, on
exactly the terms the twenty-nine above are. With these ten the library
implements every operation IEEE 754-2019 table 9.1 lists for the binary
formats.

**What these needed that the twenty-nine did not: nothing but
exactness.** No reduction, no constant beyond the ln 10 and log10 e
phase 1 generates, no new series. Each of the ten has a LARGER
exact-case table than the function it is built from, and each table is
proved closed in docs/TRANSCENDENTALS.md before the Ziv loop under it
is allowed to run - a true value on a rounding boundary being precisely
where that loop does not terminate. exp2m1 is exact at every integer
argument; exp10 and exp10m1 at the non-negative integers their format
can hold; log2p1 and log10p1 wherever 1 + x is a power of two or of
ten, with 1 + x formed EXACTLY on the encoding and never as a rounded
sum; rSqrt at the even powers of two; rootn wherever the odd
significand is a perfect |n|-th power and |n| divides the exponent.

Seven of the ten follow the shapes above:

```c
cft_exp2m1(dev, fmt, rnd, a, d, n, &flags);       /* unary */
cft_powr  (dev, fmt, rnd, a, b, d, n, &flags);    /* two encodings */
```

**The other three do not, and 9.2.1 is why.** `pown`, `compound` and
`rootn` read an INTEGER second operand - "n is a finite integral value
in integralFormat" - so they take an `int64_t` array beside the
encoding array rather than a second encoding that would have to be
interrogated about whether it is integral. That is the question `pow`
has to ask and the reason `pow` and `pown` are different functions at
all. The element count moves to `count`, which is the one place in this
header where those two names are not the same argument:

```c
const int64_t ns[3] = { 2, -3, 5 };
cft_pown(dev, CFT_FP64, CFT_RNE, a, ns, d, 3, &flags);
```

`n` is read PER ELEMENT and must not be NULL; a NULL is
`CFT_ERR_INVALID_ARGUMENT`, like the missing second operand of a binary
entry point.

Rows a porter should not have to infer, each confirmed against MPFR
4.2.2 before it was written down - and **three of them are rows where
this contract follows the standard and MPFR does not**:

- **`rSqrt(+-0)` is `+-infinity`** with divideByZero: the sign
  SURVIVES. `mpfr_rec_sqrt` returns +infinity for both zeros, which
  predates 754-2019's rSqrt row. `rSqrt(+inf)` is +0; `x < 0` is
  invalid. rSqrt can neither overflow nor underflow at any rung.
- **`powr` is not `pow`.** `powr(x, y)` for x < 0 is invalid for EVERY
  y, a NaN included; `powr(+-0, +-0)`, `powr(+inf, +-0)` and
  `powr(+1, +-inf)` are invalid; and `powr(qNaN, y)` is a quiet NaN
  where `pow(qNaN, 0)` is 1. **`powr(+1, qNaN)` is a quiet NaN** - the
  standard's row is "powr(+1, y) is 1 for FINITE y" and it lists
  `powr(x, qNaN)` for x >= 0 separately - where `mpfr_powr` returns 1.
  `powr(+-0, y)` is +infinity with divideByZero for a finite y < 0 and
  +infinity SILENTLY for y = -infinity, the same pole-versus-limit
  distinction pow's table makes.
- **`compound(x, 0)` for an x below -1 is invalid**, not 1: the row
  reads "compound(x, 0) is 1 for x >= -1 or quiet NaN", which makes
  that case rather than states it. `compound(qNaN, 0)` IS 1.
  `compound(-1, n)` is +infinity with divideByZero for n < 0 and +0 for
  n > 0; `compound(+-0, n)` is 1.
- `pown(x, 0)` is 1 for any x that is not a signaling NaN, an infinity
  and a quiet NaN included. `pown(+-0, n)` is `+-infinity` with
  divideByZero for an odd n < 0 and `+infinity` for an even one.
- **`rootn(x, 0)` is invalid for every x**, a quiet NaN included: zero
  is outside the domain. `rootn(x, 1)` is x, exactly and silently. A
  negative operand with an EVEN n is invalid. `rootn(x, 2)` is
  `cft_sqrt(x)` on every input except `x = -0`, where the standard's
  own NOTE says they differ: `rootn(-0, 2)` is +0 by the even-n row and
  `squareRoot(-0)` is -0.
- `log2p1(-1)` and `log10p1(-1)` are -infinity with **divideByZero**;
  an operand below -1 is invalid, -infinity included.
- A signaling NaN raises invalid and delivers the canonical quiet NaN,
  as everywhere else in this contract.

The vectors carry them in the same `<fmt>-transcend[-<rnd>].jsonl`
files, which now name thirty-nine functions and carry one new field:
`"n"`, a SIGNED DECIMAL rather than an encoding, present only for the
three that read an integer exponent. A consumer that knows the names
but not that field fails on a missing key, which is the refusal it
should give.

`rSqrt` is host work like the other thirty-eight - the evaluator's own
square root and one division. The tile's RSQRT_SEED opcode is a
plausible later fast path for the narrow formats, exactly as one is for
exp; it would have to reproduce these bits exactly, which makes it an
optimisation rather than a different answer, and nothing here reads it.

## Character sequences and NaN payloads (part of the 0.6 step)

`cft_from_decimal_char`, `cft_to_decimal_char`, `cft_from_hex_char`,
`cft_to_hex_char`, `cft_format_decimal_digits`, `cft_get_payload`,
`cft_set_payload` and `cft_set_payload_signaling`, added 2026-09-03.
The last REQUIRED part of clause 5 this library lacked, and clause
9.7's three payload operations alongside it.

754-2019 5.12 opens with a **shall**: an implementation "shall provide
conversions between each supported binary format and external decimal
character sequences such that, under roundTiesToEven, conversion from
the supported format to external decimal character sequence and back
recovers the original floating-point representation". Until now this
library provided none of them, which meant every caller who reached it
from a text format - a config file, a CSV, a REPL - was reaching some
other library's rounding on the way in, and some other library's
opinion of "enough digits" on the way out. That is precisely the hole
this project exists to close, and it was open at the edge of the API.

**Correctly rounded in both directions, in the caller's attribute,
with exact flags - and the standard's H is UNBOUNDED here.** 5.12.2
lets an implementation cap the digit count it will round correctly at
some H >= M + 3, and NOTE 1 spells out what a capped implementation
then costs its users: "conversions of greater than H significant
digits might incur additional rounding of the order of 10^(M-H)".
This library incurs none of it, at any length, because the arithmetic
is exact: a decimal sequence's value is a RATIONAL, an encoding's
value is a dyadic rational, and both are held exactly in integers.

### The exactness argument, in one paragraph

A decimal sequence denotes `(-1)^s * D * 10^K` exactly - write it as
`num/den`, with `den` either 1 or `10^-K`. The binary window is ONE
integer division: with `q = bitlen(num) - bitlen(den) - (p + 3)`,
`m = floor(num / (den * 2^q))` lands with `p+3` or `p+4` bits and the
remainder says whether anything is left below it. The value is then
exactly `(m + eps) * 2^q` with `eps` in [0, 1), non-zero exactly when
the remainder is - which is `round_pack`'s own precondition. So the
rounding and every flag come from the library's single rounding
authority, on an exactly derived operand, at any length. The other
direction needs no rounding authority at all in the exact mode:
`m * 2^e` is `m * 5^-e * 10^e` for `e < 0` and `m << e` otherwise, both
integers, and their decimal digits ARE the answer.

`host/src/chars.c` carries its own growable natural number to do it,
and that is not a preference. `bigint.h` is FIXED at 2048 bits, which
is exactly right for what it was written for - softfloat.c bounds its
alignment and needs about 1200. Decimal conversion cannot be bounded
that way: the exact decimal of the smallest binary256 subnormal is
`5^262378 * 10^-262378`, about 183,000 significant digits and 609,000
bits, and reading that same sequence back needs `10^262378`, another
872,000. Those lengths come from the FORMAT, not from a design choice.

### The two shapes, and why they differ

The `from_` calls are BATCHES - an array of C strings in, a dense
array of encodings out, `n` arbitrary, the flag word the OR across it,
the same shape as every other entry point in the header. The `to_`
calls are PER ELEMENT, and have to be: an output sequence's length is
not known until the conversion has run, and it is wildly non-uniform -
three bytes for `inf`, about 183,000 for the exact decimal of the
smallest binary256 subnormal. No dense output array can hold that, and
a batch would need three parallel arrays (buffers, capacities,
lengths) that a caller could not size in advance anyway, so it would
degenerate into the per-element two-call protocol with extra ceremony.

Sizing is that protocol and `*len` is ALWAYS set - on success and on
refusal alike - to the bytes required including the NUL. Pass `cap = 0`
with `out = NULL` to ask, then call again. A buffer too small is
`CFT_ERR_INVALID_ARGUMENT` with `*len` set and NOTHING written: a
truncated number is a wrong answer that looks like a right one.

```c
size_t need = 0;
cft_to_decimal_char(dev, CFT_FP256, CFT_RNE, x, 0, NULL, 0, &need, &f);
char *s = malloc(need);
cft_to_decimal_char(dev, CFT_FP256, CFT_RNE, x, 0, s, need, &need, &f);
```

`digits == 0` is 5.12.2's EXACT conversion; `digits >= 1` is that many
significant digits correctly rounded, trailing zeros kept so a caller
who asked for H can count H. `cft_format_decimal_digits` returns
Pmin - 9, 17, 36 and 73 - derived from `1 + ceiling(p * log10 2)`
rather than tabulated, and that is the count at which the round trip is
guaranteed.

**The one cost note this set carries**, in the tradition of `cft_rem`'s:
the H-digit mode derives the FULL exact expansion and then rounds the
digit string, so writing a value near either end of fp128's or fp256's
exponent range costs the same whether a caller asks for 5 digits or for
all 183,000 - about 0.7 s for the widest fp256 case on the host these
numbers come from, against about 5 microseconds for pi at binary64
whether exact or at seventeen digits. Ordinary magnitudes are
microseconds; the extremes are the price of the format. That
keeps one code path and one correctness argument for both modes, which
is the trade this library makes everywhere; a second, shorter route for
small H would have to reproduce these digits exactly.

### The syntax accepted, and the refusal

```
decimal   sign? ( digit* "." digit* | digit+ )  ( [eE] sign? digit+ )?
hex       sign? "0" [xX] ( hexDigit* "." hexDigit* | hexDigit+ )
                         [pP] sign? digit+
either    sign? ( "inf" | "infinity" | "nan" | "snan" ) payload?
payload   "(" ( digit+ | "0" [xX] hexDigit+ ) ")"
```

At least one digit in the significand, the words case-insensitive, and
the hexadecimal form's binary exponent REQUIRED - 5.12.3's grammar
writes `{decExponent}`, not `{decExponent}?`. No leading or trailing
whitespace, no digit separators, no locale, no hexadecimal in the
decimal parser or decimal in the hexadecimal one. Anything else is
`CFT_ERR_INVALID_ARGUMENT` with nothing written, and `bad_index`
reports WHICH element of the batch was at fault - a caller reading a
file of numbers needs the line and not just the verdict. What this
library writes, this library reads back.

### Two contract choices a porter must not miss

**A signaling NaN is written `snan`, not `nan`, and no conversion here
raises invalid.** 6.2 exempts "the conversions described in 5.12" from
the rule that a signaling NaN signals invalid, and 5.12.1 offers two
spellings: write `snan`, or write `nan` and signal invalid. This
contract takes the first, because the second loses the distinction the
round trip is required to keep. NaNs carry their payload and their sign
through both directions - these are ENCODING operations, like
abs/negate/copySign/select, and docs/DETERMINISM.md's canonical-NaN
rule governs arithmetic.

**9.7's admissible payload set is the format's payload field**, bits
d2..d(p-1) of the trailing significand (6.2.1): `0 .. 2^(man_w-1) - 1`,
and `1` upward for the signaling form, because payload 0 with the quiet
bit clear is an INFINITY encoding rather than a NaN. The test is on the
VALUE, so `-0` passes it as the integer zero - 754 settles that `-0`
equals `0`, and every other value-based operation in this contract
reads it the same way. Anything outside the set gives `+0`, which is
9.7's own answer, and `getPayload` of a non-NaN is `-1`, which is also
9.7's. All three signal nothing, so none of them has a flags argument.

### What has been run

| check | cases | result |
|---|---|---|
| `cft_conformance` replay (60 sets: 20 opcode, 20 transcendental, 20 character) | 648,731 at the generator's defaults, 492,731 at `make vectors`' | every case, bits, flags and refusals |
| `character_check.py`, both directions vs the model | 20,819 | zero disagreements, per-element flags |
| MPFR parity, the four conversions, five attributes, four rungs | 20,172 of 298,904 | zero value AND zero flag mismatches |
| `cft.hpp` vs `cft.h`, every entry point twice | 210,511 at C++17 and again at C++20 | identical encodings, flags and characters |
| `test_cftmpfr.py` | 640 | pass |

## The status word, the predicates, and 9.6's magnitude four (ABI 0.7)

Three things clause 5 asked of the library and one clause 9 recommends.
They arrived together because they share a seam.

### The status word (7.1, 5.7.4)

```c
#define CFT_FLAGS_ALL /* the five cft_exception bits, as one mask */

void     cft_lower_flags(cft_device *dev, uint32_t mask);
void     cft_raise_flags(cft_device *dev, uint32_t mask);
int      cft_test_flags(cft_device *dev, uint32_t mask);
uint32_t cft_save_all_flags(cft_device *dev);
void     cft_restore_flags(cft_device *dev, uint32_t saved, uint32_t mask);
int      cft_test_saved_flags(uint32_t saved, uint32_t mask);
```

`flags_out` is unchanged and still answers "what did THIS call raise".
The word answers the other question 7.1 asks - "what has been raised
since the caller last lowered anything" - and it is the caller who
lowers it, nobody else. A fresh device opens with every flag down.

Reading the six against 5.7.4, in case a porter is holding the
standard: `mask` is 5.7.4's exceptionGroup, "any subset of the
exceptions", so every one of the six takes one; `cft_test_flags` is
"whether ANY of the flags ... are raised" and so returns 1 or 0 rather
than the intersection, which a caller could mistake for a flag word;
`cft_restore_flags` RESTORES rather than ORs, so a flag inside the mask
that is low in `saved` comes back low - that is the only reading under
which `cft_restore_flags(dev, cft_save_all_flags(dev), CFT_FLAGS_ALL)`
is the identity 5.7.4 wants it to be, and it is the one an OR-only
implementation gets wrong while still passing a round-trip test;
`cft_test_saved_flags` takes no device, because 5.7.4 puts the saved
word in the first operand and there is nothing else involved.

A NULL device is accepted by all of them and behaves as a handle whose
word is permanently zero: the mutators do nothing and the tests answer
0. That matches `cft_close()` and `cft_buffer_free()`, which have
always tolerated NULL.

**Rows a porter should not have to infer.** All of these are tested,
and each of them is a way a plausible implementation goes wrong:

| situation | the word after |
|---|---|
| a call that raises nothing | exactly what it was - ORing zero is the identity |
| `cft_class`, `cft_total_order*`, the 9.7 payload three | unchanged; they are non-computational and have no flag word at all |
| `cft_div(1, 0)` | divideByZero alone. The Newton scaffolding is inexact on almost every step and contributes nothing |
| a batch call | one OR of every element's flags, in one step, the same word `flags_out` receives |
| `cft_reduce(CFT_SUMABS)` over a vector holding an infinity and a signalling NaN | 9.4's override REPLACES the tree's flags, and the word gets the override's, not both |
| two contexts (C++ or Python) over one device | one word between them, which is what 7.1 describes |

Internally every producing entry point ends with one call,
`cft_flags_emit(dev, acc, flags_out)`, and that is the only thing in
the library that can raise the word. A new entry point therefore costs
one line, and a composed one brackets its internal passes with
`cft_flags_mute` so that scaffolding never reaches the word. Both are
internal (`host/src/softfloat.h`); they are described here because the
next entry point somebody adds needs to know about exactly two of
them.

**The word never influences a result.** Nothing reads it back - not a
rounding, not a special case, not a branch - so determinism is exactly
what it was. See docs/DETERMINISM.md.

### The conformance predicates (5.7.1)

```c
int cft_is754version1985(void);   /* 0 */
int cft_is754version2008(void);   /* 0 */
int cft_is754version2019(void);   /* 1 */
```

Constants, no device, no format, safe before `cft_open`. What each
rests on is in `cft.h` and in docs/COMPLIANCE.md; the one that is
easily misread is 2008, which is false not because something is
missing but because 754-2008 required `minNum`/`maxNum`/`minNumMag`/
`maxNumMag` in its 5.3.1 and 2019 replaced them with 9.6's, whose
signaling-NaN rule differs. This library implements the 2019
semantics.

### 9.6's magnitude forms

```c
cft_status cft_min_mag   (cft_device *dev, cft_format fmt,
                          const void *a, const void *b, void *d,
                          size_t n, uint32_t *flags_out);
cft_status cft_max_mag   (...);   /* same signature */
cft_status cft_minnum_mag(...);
cft_status cft_maxnum_mag(...);
```

HOST entry points of the `nextUp` kind: no rounding argument, because
there is no rounding - 9.6 selects one of the operands rather than
computing a value. No opcode either, so they do not gate on the
device's opcode groups and are available on a bitstream that does not
carry the min/max group at all. `d` may alias `a` or `b`.

The definitions, the NaN rule each inherits, and the equal-magnitude
tie are in docs/DETERMINISM.md and quoted in `cft.h`. The two things a
caller most often wants stated plainly:

- `cft_min_mag(-3, +2)` is `+2`, where `CFT_MIN(-3, +2)` is `-3`. The
  magnitude decides and the sign has no vote.
- `cft_max_mag(+3, -3)` is `+3` and `cft_min_mag(+3, -3)` is `-3`,
  both orders of the operands, because equal magnitudes fall through
  to `maximum`/`minimum`. The same rule gives `-0` for the minima and
  `+0` for the maxima of the two zeros.

### How they are scored

| check | cases | result |
|---|---|---|
| `minmax_mag_check.py`: the four vs the golden model at all four formats - scalar, batch, every equal-magnitude pair, aliasing and refusals; plus the status word against 7.1's own sentences and the three predicates | 53,517 | zero disagreements |
| `python/tests/test_minmax_mag.py`: the model against an independent reading of the encoding, and against CPython's binary64 at fp64 | 94 | pass |
| `cft_conformance` replay of the four new `-minmaxmag` sets, one element at a time and then as arrays | 2,432 per format | every case, bits and flags |
| MPFR parity: `mpfr_cmpabs` for the magnitude ordering and `mpfr_min`/`mpfr_max` for the equal-magnitude tie, with 9.6's NaN rules restated | see docs/VALIDATION.md | zero value AND zero flag mismatches |
| `api_test.c`, `cpp_api_test.cpp`, `test_cftmpfr.py` | the C, C++ and Python surfaces | pass |

One line about the MPFR row, because it is the only place in this
package where an oracle and a restatement sit in the same function.
The ORACLE half is MPFR's and it is the whole numeric content:
`mpfr_cmpabs` decides `|x|` against `|y|` in MPFR's own arithmetic, and
`mpfr_min`/`mpfr_max` decide the equal-magnitude case - the MPFR manual
defines them exactly as 754 defines minimum and maximum on numbers,
signed zeros included. The RESTATEMENT half is the NaN handling, and it
has to be: MPFR has no signaling NaN, and `mpfr_min` implements only
the `...Number` NaN rule, so the plain forms' rule has no counterpart
to compare against. Those rows are two readings of 9.6 scored against
each other, not two oracles, and `host/tools/mpfr_check.c` says so at
the top of the block.
## The formatOf arithmetic across the formats (754-2019 5.4.1, the 0.7 step)

`cft_formatof_add`, `_sub`, `_mul`, `_div`, `_sqrt` and `_fma`: the six
arithmetic operations with the **operands in one binary format and the
result in another**, rounded once. Every arithmetic entry point above
this section takes one `cft_format` and uses it for the operands and
the result both; these take two.

```c
/* a and b are binary64 encodings; d receives binary32 ones. */
cft_formatof_mul(dev, CFT_FP64, CFT_FP32, CFT_RNE, a, b, d, n,
                 &flags, &bus);
```

5.4.1 requires this for every ordered pair of supported arithmetic
formats, which is sixteen pairs on this ladder, so it is a conformance
item rather than a convenience - the first of the items
docs/COMPLIANCE.md listed at 0.6, closed here.

### Six entry points, not one dispatcher

The choice a reader will ask about. A dispatcher would need a first
argument naming the operation, and the only such namespace this library
has is `cft_op` - an OPCODE space that is on the wire, in the device's
opcode field, and in every published vector set. **Two of these six
have no opcode and never will**: division and square root are
compositions here, not tile instructions, so a dispatcher keyed on
`cft_op` could not express half the clause without inventing opcode
numbers for things the hardware does not do. The arities differ too -
one, two and three operands - so one signature would carry three
pointers whose meaning changed per operation. That is `cft_run`'s
shape, and it pays for it with the steering table, which exists only
because ADD, SUB, MUL and FMA really are one hardware opcode. These six
are not.

### Which direction does what, and why a caller should care

**Destination at least as wide as the source.** The operands are
widened exactly with `cft_convert` and the existing same-format
operation is issued. The ladder nests, so the widening rounds nothing
and the operation's own rounding is still the only one. The point of
going this way rather than computing on the host is that the arithmetic
still runs where it would have run: on a device backend the `cft_run` /
`cft_div` / `cft_sqrt` underneath is a tile pass, and `bus_out` carries
its fault word.

**Destination narrower.** The exact result is formed on the host and
rounded ONCE against the destination's descriptor, through the same
`cft_sf_round_pack` seam every other operation in this library rounds
through. No tile pass; `bus_out` reads 0.

### The rows a porter should not have to infer

- **Every exception belongs to the destination.** `2^100 * 2^100` is an
  unremarkable binary64 multiply and an overflow into binary32 -
  infinity under roundTiesToEven, the largest finite under
  roundTowardZero, `overflow | inexact` either way. `2^-150` is an
  ordinary binary64 normal and exactly half of binary32's least
  subnormal, so it is a tie between zero and that subnormal, and 7.5's
  underflow rises with inexact whichever side the attribute takes.
- **The wider destination has the wider range.** The square of
  binary32's least subnormal vanishes in binary32 and is an exact
  binary64 normal, `2^-298`.
- **Square root crosses ranges in both directions**, which the
  same-format square root cannot: the root of binary256's largest
  finite is about `2^131071`, far above binary32's emax, and the root of
  its least subnormal is about `2^-131189`, far below binary32's floor.
- **`x + 0` still rounds.** It is x exactly, but x is a source value and
  the destination may not hold it, so the single rounding still happens
  and still reports its flags. Returning the operand's encoding is right
  in the same-format case and wrong here.
- **Specials are built in the destination.** A signaling NaN operand
  raises invalid (6.2.1) and delivers the destination's canonical quiet
  NaN; `divideByZero`, `inf - inf` and `0/0` likewise deliver the
  destination's encodings.
- **`d` must not overlap `a`, `b` or `c`.** The elements change size, so
  an in-place call would overwrite operand i+1 while writing result i.
  That is `cft_convert`'s rule, for `cft_convert`'s reason, and it is
  not policed.
- **The same-format pairs are the operations that were already here**,
  bit for bit and flag for flag.

### Why division and square root are not double rounded

Because the shortcut gives the wrong answer, and this is worth stating
plainly since docs/COMPLIANCE.md proposed it at 0.6. Rounding in the
source format and converting down is innocuous for the basic operations
when the intermediate carries at least 2p + 2 bits - and 53 >= 2x24 + 2,
113 >= 2x53 + 2, 237 >= 2x113 + 2 all hold on this ladder. **The rule
does not apply**: its hypothesis is that the OPERANDS carry the
destination's precision, and here they carry the source's. A quotient
or a root of two wide values can sit as close as it likes to a narrow
midpoint, so the first rounding lands exactly on it, the second ties to
even, and the answer is one ulp low with the same flag word.

`python/cft_golden/formatof.py`'s `double_rounding_witness()` builds the
counterexample from the format descriptors for division, square root and
fused multiply-add on every one of the six narrowing pairs;
docs/DETERMINISM.md carries the constructions. A porter's first
temptation here is the composition, so the published sets carry all
eighteen witnesses and a port that took it fails on them by name.

### Comparison across formats (5.11) needs no entry point

Widen the narrower operand with `cft_convert` - exact - and use the
comparison you already have. A signaling NaN raises invalid on the way
through, exactly as it would have in the comparison, so the signal is
neither lost nor doubled. `python/cft_golden/formatof.py`'s `compare()`
states the composition and the C++ test exercises it.

### The other surfaces

`cft.hpp` puts the six on `cft::device` and adds free function
templates `cft::formatof_add<SF, DF>` and friends - free rather than
members of `basic_context<F>`, because a context is bound to one format
and these have two; the typed form makes a mismatched operand a compile
error. `cftmpfr` puts them on the DESTINATION `Context`
(`lo.formatof_add(x, y)`), which is MPFR's own shape - `mpfr_add(rop,
op1, op2, rnd)` already rounds into rop's precision whatever the
operands' is - with `batch.formatof_*` taking the source context
explicitly, since a bytes buffer carries no format of its own.

### How they are scored

| layer | what it settles |
|---|---|
| `python/tests/test_formatof.py` | the model against exact rationals rounded by a reference written from 4.3, square root by squaring rather than by rooting, the widening identity, bit-identity with the single-format functions, the destination's boundaries, and the eighteen witnesses (plus the FMA family against intermediates from 30 to 1000 bits) |
| `host/tests/formatof_check.py` | the C against the model over all sixteen ordered pairs, six operations, five attributes, per element and as arrays, plus the witnesses, the same-format alias against `cft_run`/`cft_div`/`cft_sqrt`, and the refusals |
| `host/tools/mpfr_check.c` | both against GNU MPFR, which is a FULL oracle here: 5.4.1's definition is a literal description of `mpfr_add` and friends with the operand variables at the source precision and the result variable at the destination's |
| `vectors/out/<sfmt>-to-<dfmt>-formatof[-<rnd>].jsonl` | anyone else's implementation, 80 sets |
| `host/tests/api_test.c`, `cpp_api_test.cpp`, `test_cftmpfr.py` | the refusals, the aliasing, and the rows an independent reading of 5.4.1 decides |

## What is deliberately not in the first version

- **Asynchronous submission.** Everything blocks today. A future
  `cft_run_async` returning a handle is additive.

New capability gets new functions. That keeps `cft_run` positional and
FFI-friendly rather than hiding behind an extensible descriptor struct
that every binding then has to lay out by hand.

## The one place the C is not a transliteration

Everything in `host/src/softfloat.c` follows
`python/cft_golden/softfloat.py` line for line, on purpose, so the two
can be read side by side and a divergence shows up as a structural
difference rather than as a subtle one. There is exactly one exception,
and it is worth stating plainly because it is where a bug would hide.

The model computes the fused multiply-add's sum **exactly**: it shifts
both terms to a common exponent and adds, in unbounded integers. For
fp256 that alignment can span the entire exponent range - the product
of two large normals against the smallest subnormal addend is about
790,000 bits wide. Correct, and unusable: a hundred kilobytes of
shifting per element.

So `libcft` bounds the alignment. When the two terms' leading bits are
more than `2p+4` apart, the smaller one lies entirely below the
larger's last bit and cannot influence anything except a sticky bit, so
it becomes one. When they are closer than that, the intermediate is
provably narrow - at most about `5p+3` bits, 1188 for fp256 - and the
sum is computed exactly, as the model does. The derivation, including
why `2p+4` and not something smaller, is written out in the comment
above `sf_fma()`.

That argument is checked rather than trusted, three ways:

- `host/tests/diff_check.py` builds operand triples whose exponent
  separation lands **on and around the cutoff**, in both directions,
  and compares against the model at every precision under every
  rounding attribute. Random operands essentially never land near that
  line, and never land beyond it with the addend dominating, so those
  cases have to be constructed deliberately.
- `--coverage` on the same script reports which path the cases
  actually took. A boundary test that never reaches the boundary passes
  for the wrong reason, and passing for the wrong reason is
  indistinguishable from passing until the day it matters.
- Every width bound is enforced at runtime. The bignum operations
  return an overflow indication rather than truncating, and
  `cft_run()` turns one into `CFT_ERR_INTERNAL`. If the derivation
  above were wrong, the library would refuse to answer rather than
  answer incorrectly.

## Verifying a port

`cft_conformance()` replays the vector sets under `vectors/out`
through whichever backend is open and reports the first disagreement.
`cft-selftest` is that function with a `main()` around it.

This is the acceptance test for a new language binding, a new backend,
a new device generation, or somebody else's independent
implementation. The guarantee at the top of this document is not
something to take on trust - it is machine-checkable, and the vectors
have existed since before the hardware did.

On success it reports what it checked, not just that it passed: a run
that quietly skipped every set would otherwise be indistinguishable
from a clean one.

## What has actually been run

    make vectors            # 20 sets: 4 formats x 5 rounding attributes
    make libcft             # build
    make libcft-test        # contract tests, replay, C-vs-Python
    make libcft-diff        # against the golden model, boundary-targeted
    make libcft-docker      # the same tests on a second platform

As of the commit that added the library, on x86-64 Windows with GCC
16.1 (MinGW, msvcrt):

| check | cases | result |
|---|---|---|
| `cft_conformance` replay | 228,000 | every case, bits and flags |
| differential vs the golden model | 213,000 | every case, bits and flags |
| contract tests (`api-test`) | every check | pass |
| C example vs Python example | 4 checksums | identical |

Reductions were added later and are checked the same two ways - the
tree against the golden model, and the multi-tile split against the
whole-array answer:

| check | cases | result |
|---|---|---|
| `reduce_check.py`, libcft vs the golden model | 7,640 reductions across 4 formats | tree, bits and flags agree |
| `reduce-parts`, every canonical partition vs the whole | 4,060 partitions (4 formats x 29 sizes x 7 part counts x 5 attributes) | every partition reproduces the whole |

And the divide/sqrt era (2026-08-31 onward), same discipline, more
oracles - numbers as first recorded (2026-08-31 and 2026-09-01), with
docs/VALIDATION.md as the ledger:

| check | cases | result |
|---|---|---|
| `cft_conformance` replay (regenerated sets incl. the seed opcodes) | 392,000 | every case, bits and flags |
| `divsqrt_check.py`, cft_div/cft_sqrt vs the model | 29,124 + a chunk-boundary batch | zero disagreements, per-element flags |
| `clause5_check.py`, the completion set vs the model | 112,372 (all entry points, 16 conversion pairs, chunk-crossing batches, the fp256 full-gap remainder) | zero disagreements, per-element flags |
| native-oracle soak vs the host CPU's IEEE hardware | 23.875 billion (exhaustive fp32 sqrt, all five attributes) | zero value or flag disagreements |
| MPFR parity, all four formats, all five attributes | 999,000 | zero disagreements |

And the transcendental era (2026-09-02), where MPFR is not the third
oracle but the only one - libm is neither correctly rounded nor
reproducible, so there is no CPU campaign to calibrate against even at
fp32:

| check | cases | result |
|---|---|---|
| `cft_conformance` replay (40 sets: 20 opcode, 20 transcendental) | 456,325 | every case, bits and flags |
| `transcend_check.py`, the nine vs the model | 77,315 | zero disagreements, per-element flags |
| the same, with the library forced to start below the precision it needs | 72,275 | identical through the escalation path |
| MPFR parity, the nine functions | 95,680 | zero value AND zero flag mismatches |
| `cft.hpp` vs `cft.h`, every entry point twice | 3,267 at C++17 and again at C++20 | identical encodings and flags |

And the clause-9.5 augmented operations (2026-09-03), where the oracle
question has its own answer - MPFR has no roundTiesTowardZero, so the
harness takes the exact value from MPFR and applies the tie rule
itself:

| check | cases | result |
|---|---|---|
| `cft_conformance` replay (44 sets: 20 opcode, 20 transcendental, 4 augmented) | 724,531, of which 89,616 augmented | every case, BOTH outputs and flags, replayed twice |
| `augmented_check.py`, the three vs the model | 149,112 comparisons at `--trials 400` | zero disagreements, per-element flags |
| the pair identity `r + e == x op y`, exact integers, on the library's output | 80,209 pairs | exact, plus 8,316 residuals delivered rounded per 9.5's one non-representable case |
| the FAR/NEAR alignment split, walked across its decision | 70,200 comparisons | C == model on every one |
| MPFR parity, the three operations | 21,492 (5,373 per format) | zero value AND zero flag mismatches |
| `cft.hpp` vs `cft.h`, every entry point twice | 4,311 at C++17 and again at C++20 | identical encodings and flags |

The second table is the one that matters for tiles. It is the software
statement of the property the hardware has to keep: cutting a
reduction into k canonical ranges and folding the partials gives the
same bits as not cutting it, for every k the library would ever
choose.

And the part that is actually the product. The same source built by
**GCC 13.3 on Ubuntu 24.04 against glibc**, running in the project's
own simulation container, prints:

    fp32   n=4096 rne  checksum 0x9af9d3973816adcf  flags 0x10
    fp64   n=4096 rne  checksum 0x04110a4c30c6df4d  flags 0x10
    fp128  n=4096 rne  checksum 0xb815aa4a3a3eb024  flags 0x10
    fp256  n=4096 rne  checksum 0x0eea048c14040a4e  flags 0x10

character for character what the Windows build prints. Two operating
systems, two C libraries, two compiler major versions, 16,384 fused
multiply-adds per line at four precisions - and one set of bits. That
is the claim this project exists to make, made on the cheapest
hardware in the building, with no card involved.

Running it on a second platform is also what found the two portability
bugs worth having: `make clean` removed only the current platform's
shared library, and the Python loader took the first library it found
rather than the one for the platform it was running on. Both are the
same mistake - assuming one machine - which is the mistake this
library is supposed to be immune to.

The differential run reached the far path 1,146 times at fp256 with
the product dominating and 885 times with the addend dominating,
roughly evenly split between like and unlike operand signs, and the
widest exact intermediate it produced was 952 bits against a container
sized for 2048. Those numbers come from `make -C host coverage`, so
they are re-derivable rather than remembered.

## Calling it from somewhere else

`host/examples/` has the same program in nine languages - C, C++,
Python, Fortran, Rust, Julia, Go, C# and R. Eight of them print the same
four checksum lines and the seven besides C are diffed against the C
example's bytes - Python by `make -C host test`, the other six by their
own `make -C host lang-*` leg; the Fortran example prints decimals
instead, so its `lang-fortran` leg builds and runs it through
`iso_c_binding` and compares nothing - its expected output sits in its
own header and is compared by eye rather than against the C bytes
(docs/COMPATIBILITY.md has the per-language platforms and dates). Three
of them carry the argument this document makes:

- `vector_fma.c` - C, linked against the static library.
- `vector_fma_ctypes.py` - Python, via `ctypes.CDLL` and seven
  `argtypes` lines. No build step, no binding generator, no pyxrt.
- `vector_fma.f90` - Fortran, via `iso_c_binding`, verified with
  gfortran 13.3. A native `real(c_double)` array goes straight to
  `c_loc()` and is used in place: no conversion step, because the
  buffers are specified as dense little-endian interchange encodings
  rather than as a struct. That is the argument at the top of this
  document - that Fortran is the language this contract most needs to
  reach, and that reaching it should cost an interface block and
  nothing else - demonstrated rather than asserted. `make -C host
  fortran` runs it, and the simulation container carries gfortran so
  CI can too.

The C and Python versions print a checksum of the output buffer, and
`make libcft-test` diffs them. Identical output from two languages
through one library is the cross-language claim reduced to something
that either passes or fails.

## Weak links this exposes in the hardware contract

Writing the header surfaced two places where the device side was not
future-proof enough to sit behind a stable ABI. **Both are now
fixed** - which is the argument for writing a header before an
implementation: neither gap was visible until something had to be
promised to a caller.

1. **`CAPS` reported precisions but not operations.** A host could ask
   which formats a bitstream carried and not which opcodes it
   implemented - fine while every build has every op, actively wrong the
   moment one does not, and `cft_supports()` would have had to guess
   from the version number. CAPS[15:8] is now an opcode-group bitmask:
   arithmetic, sign, min/max, predicate, integer, reduction, divide/sqrt
   and the sequencer, on bit 15, which was reserved for conversion. Groups
   rather than 256 individual bits, because opcodes arrive in groups and
   a bit per opcode is a register nobody keeps current.

2. **Unassigned opcodes silently did arithmetic.** Opcode 15 and
   everything from 24 up fell through to the FMA datapath with
   unsteered operands - deterministic, so the contract held, but the
   wrong failure: a host issuing an opcode its bitstream predates got
   a plausible number rather than an error. They now return the
   canonical quiet NaN with **invalid** raised, in hardware and in the
   golden model alike, which is what `CFT_ERR_UNSUPPORTED` reports
   against.

## What the workloads asked of the host API (2026-09-04)

The five workload tools (docs/BENCHMARKS.md) and their browser demos
(docs/DEMOS.md) surfaced three asks of this API, recorded rather than
built; docs/SEQUENCER.md holds the program-model ones.

1. **A per-element flag output on `cft_run` and `cft_program_run`**,
   optional, beside the union `flags_out` returns. The Collatz tool
   certifies exactness per element with a witness FMA because the
   union cannot say which element raised inexact; the ask would remove
   the witness and the cost of computing it.
2. ~~**A scalar (stride-0) operand for `cft_run`.**~~ **DONE,
   2026-09-12**, as `cft_run_ex` with `cft_elem_args.scalar_mask` -
   MODE[18:16] on the tile, behind CAPS2[7]. Every workload that applies
   one value to a batch - the zoom's reference point against every pixel,
   the Mersenne carry base, an interval coefficient - filled an array with
   copies first; in the demos that was 7,168 JavaScript stores per pixel
   iteration, and in C the same loop.

   This entry said it "would need the model and the tile to agree on it
   first", and that turned out to be half right. The TILE needed real work
   - one beat read instead of n, and element 0 replicated across the
   beat's lanes, since a beat is eight elements at fp32 and handing it to
   the array unchanged would give lane *i* element *i*. The MODEL needed
   nothing: a scalar operand computes exactly what an array of copies
   computes, the same `op()` on the same values, so there is no new
   rounding rule to define. What the contract needed was a sentence, and
   it is in cft.h beside the struct.

   The saving is NOT portable and the call is. On a tile the value crosses
   once; the software backend indexes element 0 (it saves the caller the
   copies, and there is no bus to save); the remote backend expands
   locally, because its frames chunk and element 0 would have to ride
   every chunk. `CFT_SEQ_FEAT_SCALAR` says which handles TAKE the call,
   not where it saves: a tile publishing CAPS2[7], the software backend
   (which publishes the bit since 2026-09-24 - it computed scalar
   operands with the bit clear before that), and a remote handle whatever
   its server's bit says, since the client expands. A tile without the
   bit refuses it by name. The saving is the bit AND a device backend.
3. **The program API in the wasm surface.** `cftw_*` carries every
   library operation but not `cft_program_load/run`, so the demos run
   the tools' loop engines; the program engines were measured native at
   1.3 to 2.1 times the loop on the panels that can be programs and
   nothing on the zoom's pixel phase. Wrapping them is small, and it is
   a module rebuild, so it waits for the next step that rebuilds the
   module anyway. **DONE** - the program calls at ABI 0.8 (2026-09-07)
   and the last missing elementwise one, `cft_run_ex`, at 0.14
   (2026-09-15): it had been unwrapped since 0.12, so neither a scalar
   operand nor an index table was reachable from JavaScript.
   `cftw_run_ex`, its entry point `Context.mapEx(op, {a, b, c, scalar,
   idxA, idxB, idxC})` and the rebuilt module landed in ONE commit,
   because `cwrap` of an export the module lacks returns `undefined`
   rather than throwing - a call table and a module that disagree give a
   package whose entry point silently does not exist. `lib.mjs`'
   `audit()` now CALLS `cftw_idx_none` at load and `verify.mjs` names
   both exports, so that disagreement fails at import and by name
   instead.

## The remote backend: a device behind a socket (2026-09-06)

Step 1 of docs/ROADMAP.md's third tier, and docs/PLATFORMS.md section
6's Windows answer. docs/REMOTE.md is the protocol and the measured
numbers; this section is the API's view of it.

```c
cft_open("cft://host:port", 0, &dev);     /* a remote device */
```

One additive spelling of `cft_open`'s artifact argument, and nothing
else in the ABI moved. The handle is a `cft_device` like any other:
`cft_get_caps` reports backend `remote` and the server's device for the
format mask, tile count, contract version and `flags_readable`;
`cft_supports` answers from those and from the server's opcode groups,
which the handshake carries and `cft_caps` has no field for; every entry
point takes the handle. What is different is where the arithmetic
happens, and the rule for that is the one `host/src/device.c` already
draws for the XRT backend: **only the calls that touch a device cross
the wire** - `cft_run`, `cft_reduce` for `CFT_SUM` and `CFT_DOT`,
`cft_reduce_seg` (ABI 0.13), and `cft_program_run` - and every host
operation runs in the caller's own process on the caller's own copy of
the library, which is bit-identical to the server's by contract. The
clause-5 host operations, the transcendentals, the character
conversions, the augmented operations, the scaled products, the
magnitude forms and `cft_convert` never make a round trip; the composed
operations (`cft_div`, `cft_sqrt`, `cft_rint`, `cft_scaleb`,
`cft_cmp_sig`, the formatOf widening route) issue their passes through
the backend and make one round trip per pass, or one per chunk on the
program route, which a remote device takes by default as a tile does.

**The status word stays on the handle.** A remote call returns its flag
word in the response and `device.c` ORs it in through `cft_flags_emit`,
the seam every backend uses, so the six operations of 5.7.4 cost no
round trip and a composed operation's internal passes are muted exactly
as they are locally. The server's device has a word too, since it is a
library device; nothing reads it and it dies with the connection.
**Buffers stay on the client** for the same reason they are host memory
on the software backend: `cft_run` copies from whatever pointers it is
given on every backend but XRT, whose `cft_alloc` buffers are
device-resident.

The server, `host/tools/cft-serve.c`, opens one library device per
connection - the software backend, or `--artifact` for a card on a
Linux box - binds to `127.0.0.1` unless told otherwise, multiplexes its
connections with `select()` and serves their requests one at a time,
and is stopped by its PID. No authentication, no encryption: a
transport, not a security boundary. The socket API is the operating
system's and adds no link flag anywhere; on Windows `ws2_32.dll` is
loaded at first use, so `libcft.a` links exactly as it did and the
Fortran, Go and Rust examples build unchanged. An emscripten build
compiles the backend to a stub that answers `CFT_ERR_NO_DEVICE`.

Outcomes a caller can see: a malformed URL is
`CFT_ERR_INVALID_ARGUMENT`; an unreachable server is
`CFT_ERR_NO_DEVICE` with the socket's reason in `cft_last_error()`; a
server built from a library with a different ABI version is
`CFT_ERR_UNSUPPORTED` (a mismatch is refused, not warned about); and a
corrupted, truncated or out-of-step frame poisons the handle so that
every later call is `CFT_ERR_INTERNAL` with "close it and open it
again" in `cft_last_error()` - the XRT backend's discipline for a
handle whose compute units may still be running. A receive that
outlasts `CFT_TIMEOUT_MS` (default twenty minutes) is
`CFT_ERR_TIMEOUT`.

How it is held to the contract: `host/tests/device_test.c` takes a
`cft://` URL as its artifact and holds the remote backend against the
software one over its full matrix, exactly as it holds the XRT one;
`host/tests/remote_test.c` speaks the frames badly on purpose and
checks each refusal, exercises the operations libcft's client never
issues, and reads the composed operations' round-trip counts from the
server's own counters; `host/tests/remote_check.py` owns a loopback
server's lifecycle (started, PID recorded, terminated by that PID) and
runs the replay and one workload chain both ways; and `verify/run.sh`'s
`remote` stage runs that in the quick budget. The full-set replay, the
five workloads' chains across a Windows-to-WSL boundary, and the rates
are in docs/REMOTE.md.

## The GPU backend: a HIP device as a libcft device (2026-11-11)

The GPU backend's round 1, its two parts (docs/VALIDATION.md, G1B1's and
G1B2's entries, has the measurements; docs/studies/GPU-A-hip.md is the
study it rests on).

```c
cft_open("hip:0", 0, &dev);    /* the first GPU the HIP runtime sees */
```

One more spelling of `cft_open`'s artifact, in a build made with
`make -C host HIP=1` - on ROCm as it stands, or on HIP 7.2.4's NVIDIA
layer with `HIP_PLATFORM=nvidia HIP_ROOT=/opt/rocm-7.2.4`, and `HIP_ARCH`
naming the GPUs the build carries code for (default `89 120`, the RTX
4070 and the RTX 5060 Ti, on nvidia; `gfx1102`, the RX 7600, on amd). The
artifact is `hip:` and the device's number in decimal, nothing else:
`hip`, `hip:`, `hip:x`, `hip:0x1`, `hip:1 ` and `hip:-1` are
`CFT_ERR_INVALID_ARGUMENT` with the grammar in `cft_last_error()`; a
number at or past the runtime's count is `CFT_ERR_NO_DEVICE`, naming the
count; `index` is 0, since `hip:N` names the device. A device whose
architecture the build carries no code for is refused at open by name -
its kernels do not load there - and so is a runtime that finds no GPU. A
build without the backend answers `hip:0` with `CFT_ERR_NO_DEVICE` and a
sentence saying `HIP=1` builds it.

**What runs on the GPU is this library.** `backend_hip.cpp` is a device
translation unit (since round 3's G3B one of two: `backend_hip_fx.cpp`
holds the fixed tier's program kernels, at the end of this section) that
includes the tree's own `bigint.c`, `softfloat.c`
and `seq_exec.h` (G1A made them compile for a GPU as they are), and since
round 2 `augmented.c`'s lane functions (G2A, below): an
element is `cft_sf_compute`, as the software loop runs it (on the generic
tier, `CFT_HIP_TIER=generic`, the default until round 3's G3E; the fixed
tier, the default since, at the end of this section, runs fp256's and
fp128's FMA, ADD, SUB and MUL on a second implementation, in `cft_run` and,
since G3B, inside programs); a reduction is
softfloat.c's tree run one level a launch - neighbours paired, a trailing
odd element carried up unchanged, the result `cft_reduce`'s bit for bit
because every left child of that tree is a perfect aligned subtree - and
a range too long for one launch's memory is cut only at nodes of its
tree; a program lane is seq_exec.h's four per-lane functions around
`seq_run_block`, one thread a lane, run on the program `cft_program_load`
validated (`cft_seq_run_io.prog`, which program.c sets), never a second
parse of the image. Flags are an OR over lanes, a block's word first and
then one atomic; no value is ever added atomically. The software handle is
the definition the backend's tests hold it to, element by element and
flag by flag.

**What it publishes**: every format (mask 15) and the seven opcode groups,
`tiles` 1, `device_version` 0, flags readable, backend `"hip"`, and the
software executor's capacities with all its features -
`seq_features` 0x7ff1f, the software handle's own (since round 2:
`CFT_SEQ_FEAT_AUGADD` by G2A, `CFT_SEQ_FEAT_INDEXED` by G2B).

**What it refuses, by name:**
- a scratch depth past 8,192 (`cft_open_ex`, `CFT_ERR_UNSUPPORTED`; the
  sentence gives the cap's reason, the deepest U50 image built, the cost,
  260 bytes a slot a lane of device memory and the whole depth for a
  program that indexes, and a software handle, which takes 32,768 - whole
  since round 3's G3F: before it the sentence ran past the 319 characters
  an error holds and lost its end);
- `cft_get_image_id`: a GPU loads no device image, and what determines its
  bits is this library (`cft_build_id()`) and the device's compiler.

Augmented addition, the index tables and scratch depths to 2,048 came with
round 2 (parcels G2A and G2B, 2026-11-17); depths to 8,192 with round 3's
G3F (2026-12-08).

**Staging.** An operand that is not a resident buffer's - and every
operand of the part before buffers - is STAGED: copied into the handle's
own pinned block, uploaded with one copy, and copied back with one more.
The block is an eighth of the device's free memory at open, at most 64
MiB, and a run longer than it holds goes in chunks (an element and a lane
depend on their own index alone, so a chunk cannot reach an answer); a
program's chunk starts at a multiple of 8 lanes, doubles after a launch
under 62 ms and halves after one over 250 ms, so no launch runs for
seconds unless the caller holds the chunk (`CFT_HIP_PROG_CHUNK`, below)
- and a resident run keeps the staged run's chunks, so no launch is
longer than it. An output a lane mask leaves to the caller - deposits,
counts, lane bytes, scratch-out - is uploaded first, so the masked lanes
come back as the caller left them. A scalar operand is read once a call,
as on a tile: a `d` that aliases it does not feed a later element the
value an earlier one wrote, where the software loop re-reads element 0
(both measured by hip-test).

**Index tables (round 2, G2B).** A program's four tables (`idx_a`, `idx_b`,
`idx_c`, `idx_scratch_in`) run on the device through the executor's own
`seq_lanes_in`, and so does `cft_run_ex` with a table, which device.c
composes as a three-instruction program. The lanes are cut into chunks as
above and the SOURCES are not: a stream with a table is its whole source,
`idx_*_src` elements (the scratch pool, `scratch_in_bytes`), any element of
which a lane may read. A staged source goes up whole, once a call, through
the stage into a device buffer of the handle's own, grown on demand and
freed at close (so a handle keeps the largest sources a call has needed); a
resident one (`cft_alloc`) is read in place at its whole window. Each
chunk's kernel gets the whole source and its own window of each table -
entries from lane `first`, `first * n_scratch_in` for the block's - riding
the stage at four bytes an entry, or read at a bound table's window. A
source the device cannot hold is `CFT_ERR_OUT_OF_MEMORY` naming each
source's bytes, before anything runs; never cut short. A gathered pool that
is also the run's scratch-out is staged: any lane may read any slot of it.
A gather (`DEPOSIT r0` with a table, 2^20 lanes into a source of 2^20) ran
1.9 (fp256) to 2.8 (fp64) times as fast as gathering on the host and running
the dense block, staged, and 8.7 to 10 times resident, on the RX 7600;
1.7 to 2.0 and 10 to 11.5 times on the RTX 5060 Ti (docs/VALIDATION.md,
G2B's entry).

**Scratch depth.** `cft_open_ex` opens a GPU at a power of two up to 8,192
(`CFT_HIP_SCRATCH_MAX`, backend.h): the deepest U50 image built, revision
8's deep single (rev8d), so a program compiled for any U50 image opens on a
GPU at that image's depth - revision 7's images are 2,048 deep and revision
8's single and quad 4,096 (2,048 was the cap from round 2's G2B to round
3's G3F, and the sentences called it the card's depth, which it was only of
revision 7). 0, and 256, are the software executor's 256 as before, and
deeper is refused (above). The depth is the handle's `max_scratch`, which
the loader holds each program to and a non-strict STX or LDX reduces by -
a software handle opened at the same depth is the reference. It costs
device memory, not the thread's frame: a lane's scratch is `reach` slots
of 260 bytes in the handle's pool, `reach` the whole depth for a program
that indexes and its highest static slot + 1 otherwise, so a launch
carries at most pool / (reach x 260) lanes, rounded down to 8 (and at
most what the 64 MiB stage holds of a lane's staged bytes, the bound for
a shallow program). The pool is at most min(free / 8, 256 MiB) for the
adaptive rule, as before round 3's G3G, so a caller who holds nothing
launches and allocates exactly what it did: 4,032 lanes at 256, 2,016 at
512, 504 at 2,048, 248 at 4,096 and 120 at 8,192 when it indexes, and 440
with 2,313 static slots. Since G3G a HELD chunk (`CFT_HIP_PROG_CHUNK`,
below) has min(free / 8, 1 GiB): on the RTX 5060 Ti, whose eighth of free
memory is past 1 GiB, 16,128 at 256, 8,064 at 512, 2,016 at 2,048, 1,008
at 4,096 and 504 at 8,192 when it indexes, and 1,784 with 2,313 static
slots; on the RX 7600 an eighth of its free memory at open sets it, so
its kmax moves with what else holds the device's memory: 7,696 to 7,832
at 512 and 480 to 488 at 8,192 in G3G's runs (MEASURED by the probe).
The room is the holder's alone because a launch's lanes set its rate, and
more lanes are not always faster: the table below. Measured on a fresh
handle at the 256 MiB pool (a plant build's probe; round 3's G3F), a launch
carries 2,048 lanes at 256 and with 273 static slots at 512 - the first
chunk, which doubles only while twice it fits - and kmax from 1,024 on:
1,008, 504 at 2,048, 248 at 4,096, 120 at 8,192 and 440 with 2,313 static
slots, each as computed. A 64-iteration STX/LDX program then runs, at fp64,
736,739 lanes a second at 256, 91,922 at 2,048 and 14,037 at 8,192 on the
RX 7600 (65,536 lanes a call), and 87,207, 2,789 and 516 on the RTX 5060 Ti
(8,192). Most of a deep call is a cost each lane pays once, not the loop:
at REPEAT 1 the call at 8,192 takes 88 per cent of REPEAT 64's time on the
RX 7600 and 99.8 per cent on the 5060 Ti (97 at 256) - believed to be the clear of a lane's
whole reach (seq_exec.h's memset) and the launches it forces, not separated
by a measurement. That cliff is a known limit for round 4's tuning.

cft-debris's case - degree 8 by Horner's rule through STX/LDX at reach
the depth, fp64, 65,536 lanes a call on a fresh handle - in lanes a
second, the median of 5 calls (at 8,192 on the RTX 5060 Ti of 2, base
and unset there from one interleaved run: base, unset, base, unset);
"base" is the library before G3G, "unset" sets nothing, "held" sets
`CFT_HIP_PROG_CHUNK` (round 3's G3G, MEASURED; docs/VALIDATION.md):

| | RX 7600, 512 | RX 7600, 8,192 | RTX 5060 Ti, 512 | RTX 5060 Ti, 8,192 |
|---|---|---|---|---|
| base | 582,169 | 15,887 | 44,115 | 462 |
| unset | 585,725 | 15,870 | 44,457 | 461 |
| held `kmax` (lanes a launch) | 279,204 (7,832) | 25,842 (488) | 127,827 (8,064) | 667 (504) |
| held 2016 | 579,635 | refused: past kmax | 44,306 | refused: past kmax |
| held 1024 | | | 22,840 | |
| held 4096 | | | 91,338 | |

Unset launches what the base did - 2,016 lanes at 512, and at 8,192 120
on the RX 7600 and the rule's 56 on the RTX 5060 Ti - and runs at the
base's rate. **For a deep program, hold `kmax`** where the table shows it
faster, which depends on the GPU: at 8,192 it is 1.63 times the rule's
rate on the RX 7600 and 1.38 to 1.44 times on the RTX 5060 Ti (against
the base measured before it and after it); at 512 it is 2.90 times on
the RTX 5060 Ti, whose launch took 44.5 to 44.9 ms from 1,024 lanes to
4,096, so that its rate follows the lanes a launch, and 0.48 times on
the RX 7600, whose time a lane rose past 2,016 lanes a launch.
Measure a held chunk on the GPU it is for. The rule is the base's: tuning
it (it doubles on a launch's time, not on its time a lane) is round 4's.

**A held program chunk (round 3, G3G, 2026-12-09).** `CFT_HIP_PROG_CHUNK`,
read at open in every build, holds a program's chunk for the handle - for
cft-debris's round P, whose deep programs' launches pass 250 ms at every
chunk size, so that the adaptive rule halves them toward 8 lanes. `kmax`:
every launch of a program carries that program's kmax (above: what the
stage and the 1 GiB pool hold for that call), so a call of at most kmax
lanes is one launch. A decimal multiple of 8 from 8 to 1,073,741,824: every
launch carries that many lanes, the last the rest; a number above a
call's kmax refuses that CALL, `CFT_ERR_INVALID_ARGUMENT` before any
launch of it and nothing written, its sentence naming the variable and
its value, the device by its ordinal (`hip:N`; a label could be any
length, since hip:N takes leading zeros), the call's kmax, the bound that
sets it - the stage or the scratch pool - with that bound's bytes and a
lane's, and that `CFT_HIP_PROG_CHUNK=kmax` holds each program at its
own. It is never clamped: `kmax` is the clamp, by its own name. Unset or
empty: the adaptive rule, as before. Anything else is refused at open,
`CFT_ERR_INVALID_ARGUMENT`, naming the variable, the value and the forms.
While it is held the rule is off - no halving, no doubling, and the
handle's adaptive chunk is left as it was - and it holds programs alone:
runs, reductions and the segmented path keep their chunks. In a plant
build `CFT_HIP_CHUNK`, the instrument that fixes every chunk, programs'
too, beside it is refused at open by name. `CFT_HIP_INFO=1` prints `cft
hip: CFT_HIP_PROG_CHUNK=kmax` (or the number) after each open's device
line. A held chunk changes no answer, as no chunk does (an element and a
lane depend on their own index alone); the stage `hip-tier` holds that
on both tiers (hip-test's `prog-chunk` leg, docs/VERIFICATION.md). The
name is the 25th of cert2.ENVIRONMENT_NAMES, so a certificate records it
where it is set (docs/CERTIFICATES.md). **Once the chunk is held, the
time a launch takes is the caller's.** The adaptive rule exists for the
GPU driver's timeout, and a held chunk deep enough can meet it: on this
project's Windows desktop the display driver's timeout is `TdrDelay` =
60 and `TdrDdiDelay` = 60 seconds (GraphicsDrivers; TdrLevel,
TdrLimitTime and TdrLimitCount not set; READ from the registry by the
lead, 2026-12-08), and WSL2's CUDA is BELIEVED held to it, not shown;
on the RX 7600 machine (Linux 7.0) amdgpu's `lockup_timeout` is not set
(its module parameter reads empty), and the module's own description gives
the default as 2,000 ms (READ, 2026-12-09). The longest launch at `kmax`
measured, cft-debris's case at fp64: 764 ms at 8,192 (504 lanes) and 58
ms at 512 (8,064) on the RTX 5060 Ti; 21 ms at 8,192 (488) and 29 ms at
512 (7,832) on the RX 7600 (G3G, MEASURED).

**Buffers, and the authority rule.** `buffers_resident` is 1 (the
round's second part, G1B2). A `cft_alloc`'d buffer gets ONE device
allocation, the size of its mirror and at the mirror's own offsets, made
the first time a call binds it and never resized: a GPU has one memory,
so where the XRT backend keeps a copy per tile and role, this keeps one.
Its state is kept a PAGE at a time, 256 bytes (eight fp256 elements):
STALE, the mirror is the truth; FRESH, the two agree; DIRTY, a run wrote
it and the device is the truth. A binding uploads the STALE pages its call
reads - an input's whole window, an output's whole window under a lane
mask, an unmasked output's edge pages alone (the run writes the rest) -
each contiguous run of them in one copy, marked FRESH only once that copy
has completed; a good run leaves its outputs' pages DIRTY. Then cft.h's
rule, page by page: `cft_buffer_from_device` brings the DIRTY pages home
(a no-op when there are none); `cft_buffer_to_device` moves nothing and
stales every page, and is REFUSED, `CFT_ERR_INVALID_ARGUMENT` with the
XRT backend's sentence and nothing changed, while any page is DIRTY; a
write the library makes on the host brings home the DIRTY pages it
touches, whole, and stales them, and after it a DIRTY page it only partly
covered comes home around it; a run that fails once a launch may have
started leaves every resident buffer it writes LOST - reading it back, or
any call that reads or writes it, is `CFT_ERR_INTERNAL` with a sentence
saying so, `cft_buffer_get_info`'s `staged_why` begins "LOST:", and a
publish clears it. A binding that moved bytes counts as staged in
`cft_buffer_get_info`, with the reason; one that moved none, as resident.
The page is 256 bytes, not a larger one, because of device-test's
"resident windows stay resident": over a buffer carved [a | counts |
deposits] with n = 64, a 64 KiB page puts the counts, which the library
writes on the host every run, on a's page, so a refills every run - which
the check counts as a failure. A coarser page can make an unneeded refill
and never a missed one, so the size is a residency-economy choice, not a
correctness one; its cost is one byte of state for every 256 bytes of a
bound buffer, with a run of STALE pages still one copy. (`CFT_HIP_PAGE`,
in a plant build, sets 32 bytes to 1 MiB; the buffer legs pass at 32 and
65,536.)

**Two roles, one copy.** One allocation means two roles of one call can
share bytes on the device, which the XRT backend's per-role copies never
do, and lanes run in no fixed order. So an input that overlaps an output
of the same call in the same buffer is staged - read from the mirror,
which device.c brings home before any input is read - except where each
lane reads its own input before it writes its own output and no other
lane touches either: `cft_run`'s `d == a` (the same window), and a
program's scratch-in identical to its scratch-out (an integrator's state
carried in place). A program's deposits are zero-filled before a lane
reads its inputs, so no input may share them. Two outputs that overlap -
a program's deposits and scratch-out - are both staged, written into the
mirror in turn as plain host pointers are. No lane reads what another
writes, so no answer depends on the order lanes run in. A buffer the
device has no memory for is staged too, with the allocation's failure in
`staged_why`.

**The API's augmented calls (round 2, G2A).** On a GPU handle
`cft_augmented_add`, `_sub` and `_mul` compute on the device. augmented.c
validates the call as it always has - the handle, the format, n = 0 (the
flag word cleared, nothing run), the NULLs, `r == e` refused - and then,
where the handle is a GPU's, hands it to device.c, which brings a and b
home if a run left them on the device, binds the four windows (a as
`CFT_ROLE_A`, b as `CFT_ROLE_B`, r as `CFT_ROLE_D`, and e in
`CFT_ROLE_C`'s slot, which the call has no third input for) and calls
the backend's one entry no card has, `cfth_augmented`. Its kernel runs
augmented.c's own lane functions, a thread an element: `cft_aug_add_lane`,
the same after b's sign bit is flipped on its encoding for a subtraction
(as `cft_augmented_sub` flips it), `cft_aug_mul_lane` - the bits and the
flags the software handle's, element by element. A software or remote
handle keeps the host loop, and so does a card's (an `XRT=1` build
compiles none of this). Both outputs are the call's outputs under the
authority rule above: in a resident buffer their pages are DIRTY after a
good call and LOST after one that fails once a launch may have started,
and a call whose four windows are all resident moves no page - where the
host loop brought a's and b's DIRTY pages home and wrote r and e on the
host every call. r or e may share a's or b's window exactly, since each
lane reads both inputs before it writes either output: a third case of
"two roles, one copy". There is no threshold and no host fallback: a
call is a launch, 109 to 126 microseconds at n = 1 on the RTX 5060 Ti and
200 to 234 on the RX 7600 against under one on the host (measured; fp64
and fp256, staged and resident), so a small call is slower on the GPU
than the host loop it replaced; the GPU's call overtook the host's
between n = 256 and n = 1,024 in all eight of those cases (docs/
VALIDATION.md, G2A's entry). hip-test's `aug` leg, `augmented_check.py --device hip:N` and the
augmented vector sets replayed by `cft-selftest` hold the calls to the
software handle; the executor's AUGADD and AUGERR are held by
`seq_check.py --device hip:N` and the leg's directed program.

**Failure.** A device allocation refused before anything ran is
`CFT_ERR_OUT_OF_MEMORY`, named, and the handle stays usable; so is a
launch the runtime refuses at the launch for its local memory, with the
bytes a thread and the resident threads in the sentence; and so is an
upload at a binding that fails, which happens before any launch of the
call: the call is `CFT_ERR_INTERNAL` with the failure named, nothing ran,
and the pages stay STALE, so the next binding uploads them again. Any
other HIP failure once a launch may have started poisons the handle:
every later call is `CFT_ERR_INTERNAL` with "close it and open it again"
in `cft_last_error()`, the remote and XRT backends' discipline - and the
resident buffers that call wrote are LOST, as above.

**Which GPU ran.** `cft_caps` says `hip`, not which device. Set
`CFT_HIP_INFO=1` and each open prints one line to stderr: the device's
name and architecture, its multiprocessors, PCI bus and memory, the HIP
platform, runtime and driver versions, how many devices are visible (and
`CUDA_VISIBLE_DEVICES` or `HIP_VISIBLE_DEVICES` when set), and this
library's `HIP_ARCH`, stage size, page size and kernel resources. A
malformed value is refused at open by name.

**One library, one device kind.** The GPU backend implements the XRT
backend's seam under its own prefix (backend.h renames the `cftx_`
functions to `cfth_` under `CFT_ENABLE_HIP`), so device.c's device code
serves both, and a build holds a card or a GPU: `HIP=1 XRT=1` is refused
by the Makefile. Because the unit compiles `softfloat.c` again, as C++,
`make HIP=1` holds the objects to having no defined symbol in common
(`hip-symcheck`, which `libcft.a` and the shared library wait for, with
`hip-symcheck-plant` showing it can fail).

How it is held to the contract: `host/tests/hip_test.c` (the open's
grammar and caps, the reduction tree against the software handle at every
n from 1 to 130 and every power of two with its neighbours to 2^18, every
format, attribute and kind of data, the segmented and composed forms,
aliasing, two handles, the resident buffers' scenarios, the plants);
`host/tests/hip_corpus.c` (study GPU-A's corpora through the public API,
at GPU-A's and G1A's sums, staged or with every operand in a buffer from
`cft_alloc`, `--resident`); `device-test hip:N` and `device-test hip:N
-b`, which take a GPU as they take a card; and the plants, compiled in
only by `HIP_PLANTS=1` and chosen by `CFT_HIP_PLANT` - among them
`stale-publish`, `no-readback` and `fresh-early` for the buffers, with
`CFT_HIP_UPLOAD=fail-fill` failing an upload on purpose - each of which
turns one of those red.

**The gate (2026-11-12, parcel G1C).** `verify/run.sh`'s stage `hip`, in
the gate budget, builds this backend from the tree in a copy of host/
(`HIP=1`, the device's own `HIP_ARCH`) on a host with hipcc and a GPU, and
runs those checks as one stage: the plants first (flip, drop-flag, seq-mask
and reduce-carry, each red and green without it), study GPU-A's corpora on
`sw`, on the GPU and on the GPU resident with one sha256, a bounded vector
replay, `seq_check.py --device hip:0`, the certificate corpus's conformance
test (`certificates/corpus.py check --device hip:0`), device-test and
hip-test. Since round 2 (2026-11-17, parcel G2D) it holds round 2's
classes too: round 2's twelve plants first, each red on its own check and
green without it (G2D's chunk-tail red only where an augmented call
crosses a chunk boundary), then hip-test's aug, indexed, depth and
divsqrt legs, `augmented_check.py` and `divsqrt_check.py --device hip:0`
(each held to the software handle's count), seq_check opened at 2,048
slots and device-test at 8,192 (2,048 until round 3's G3F, whose depth leg
reaches 8,192 too), and the formatOf vector sets; `HIP_FULL=1` adds
the divide's chunk route. `bash verify/run.sh --only hip` runs it; `HIP_ROOT`,
`HIP_PLATFORM`, `HIP_DEVICE` and `HIP_CUDA` choose; without hipcc or a GPU
it is skipped by name. On NVIDIA two stages of the full census build it the
two other ways: `hip-nvcc`, plain nvcc and no HIP (`HIP_PLATFORM=cuda`,
through study GPU-A's header), and `hip-source`, HIP built from ROCm's own
sources (`HIPSRC_ROOT`, made by verify/build-hip-nvidia.sh). Every GPU
process of the stage runs with `CFT_HIP_INFO=1`, every device line must be
the first one's, and the stage log's last line is the device that ran
(docs/VERIFICATION.md).

**The divide and the square root (round 2, G2C).** `cft_div` and
`cft_sqrt` on a GPU handle take divsqrt.c's routes as on any device, and
by default the PROGRAM route: per 4,096-element chunk the host classifies
and centres every element, one program of 43 to 59 instructions runs the
Newton core on the GPU, and the host finishes every element from three
deposits. `CFT_DIVSQRT_SEQ=0` forces the chunk route (about 25 to 30
elementwise runs a call) and `CFT_DIVSQRT_FULL=1` the WHOLE-OPERATION
images, divfull and sqrtfull (`host/src/divfull_images.h`, generated from
`python/cft_golden/divfull.py`), which put the prep, the core and the
rounding in the instruction stream - 210 to 216 instructions for the
divide and 186 to 195 for the root, 42 and 49 bank words, two deposits a
lane (the result and its flag word), nothing per element on the host.
All eight images load on hip:N (its loader answers `CFT_OK` for each: the
GPU's executor carries `BANK_PTR`, `REGS32`, `WIDE_CONST` and `KX9`) and
run there with the software handle's bits and flags, lane for lane, at
every format and attribute; a signalling NaN in either operand comes back
quiet with INVALID in its flag word. The ladder is unchanged - the whole
operation first when asked, the program route on `CFT_ERR_UNSUPPORTED`,
then the chunk route - so a refused image falls through to the same bits:
only the plant build's probe of the last program run says which route ran
(its head: 12,800 bytes for a whole divide, 14,336 or 14,592 for a whole
root, 2,304 and 3,072 for the program route's, and no run at all for the
chunk route), and hip-test's `divsqrt` leg reads it (its plants:
`bank-mode`, `full-flag`, and `full-refuse`, which the bits cannot see).

**Which route is faster, and the default.** Measured through the API with
host arrays, the two routes alternated in one process (docs/VALIDATION.md,
G2C's entry): from n = 4,096 up the whole operation is 1.7 to 2.6 times as
fast on both GPUs, at every format, divide and root (RTX 5060 Ti, fp64
divide: 1.12 against 0.48 ms at 4,096, 302 against 129 ms at 2^20); but a
call is at least one launch, and at n = 1 one lane's latency - at fp64
212 interpreted instructions against the program route's 45, and a launch
of one thread runs the whole divide in 0.25 ms on the 5060 Ti - makes it
slower: 0.39 against 0.23 ms on the 5060 Ti and 1.05 against 0.69 on the
RX 7600, beyond the series' spreads up to n = 256 in every case and 512 or
1,024 in some, crossing over between 512 and 3,072. So the default is
unchanged: the whole operation was to become hip:N's default only if it
was faster in all sixteen cases (two GPUs, four formats, the divide and
the root) by a rule fixed before the measurement, at n = 4,096 and above
and slower at no smaller n, and it is slower at small n in all sixteen.
`CFT_DIVSQRT_FULL=1` still asks for it. With a, b and d in `cft_alloc`
buffers neither route keeps d on the device: `cft_div` brings them home
first (`cft_host_io`) and writes d on the host; the whole operation's
runs then bind a and b at their device copies, the program route's never
bind them. A whole run's own rate, the image run by `cft_program_run_bank`
with a, b and its deposits resident: 5.0e7 divides a second at fp64,
3.2e7 at fp128 and 1.4e7 at fp256 on the 5060 Ti, 2.6e7, 1.7e7 and 8.5e6
on the RX 7600 - about six times the staged call's rate at fp64, the
4,096-element chunk holding each staged run to one launch of 4,096 lanes.

**The fixed tier (round 3, G3A, 2026-11-20).** A handle opened with
`CFT_HIP_TIER=fixed` runs `cft_run`'s fp256 FMA, ADD, SUB and MUL - and,
since G3A2 (below), fp128's: those four at those two formats, and nothing
else - through a SECOND IMPLEMENTATION
of the FMA, `host/src/fma256_fixed.h` (study GPU-A's second kernel, moved
into the tree with its names prefixed): fixed-size limbs that stay in
registers, sf_fma's unpacking and special cases in its order, a 512-bit
window with a sticky bit, and sf_round_pack's rounding step for step. It is
not libcft's arithmetic, and its agreement with it is evidence by test, not
a proof. ADD, SUB and MUL are the FMA with steered operands, libcft's own
identities (softfloat.c's `sf_steer`) written on the encodings
(`fx256_steer`). The tier is chosen at open: unset or empty is the default -
`generic`, libcft's own code on every call, as above, until G3E; `fixed`
since (below) - and the exact strings `generic` and `fixed` choose; any
other value (`Fixed`, `" fixed"`,
`1`, `both`) is `CFT_ERR_INVALID_ARGUMENT` at open, naming the variable, and
leaves no handle. Two handles of one process may run the two tiers side by
side. One predicate in one place (backend_hip.cpp's `fixed_covers`) decides
which calls take a fixed kernel; every other format and opcode on a
fixed-tier handle runs the generic kernel, and so do the reduction's ADD
nodes and the augmented calls - a composition takes the fixed path only for
its own `cft_run` calls (the multiply pass of `cft_reduce`'s `CFT_DOT` and
`CFT_SUMSQ` is a `cft_run` MUL) and, since G3B (below), for its programs at
fp256 and fp128 without an augmented half; until G3B, programs (the
executor's lane ALU), and with them the divide and the root, ran the generic
code on a fixed-tier handle too. A call the fixed kernels do not cover
reaching its branch is refused by name, `CFT_ERR_INTERNAL` ("the fixed tier
was handed ..."), and a lane whose construction invariant fails is an
internal error naming the tier. Staging, chunks, resident windows, the
pages and the flag OR are the generic kernel's code path: only the launch
differs. Nothing published changes: `cft_get_caps` says nothing of the
tier, since both honour one contract; no ABI moves. A certificate records
the tier where `CFT_HIP_TIER` is set (its `env` line: the variable is on
cert2's writer's list), and `cft_build_id()` names the source that fixes
what unset means - generic until the overnight proof of round 3 had passed
on both vendors and the default moved, fixed from G3E's commit on (below). `CFT_HIP_INFO=1`'s line names
the handle's tier and the fixed kernels' registers and local bytes
(`; tier fixed, fixed kernels 134/59 registers and 0/0 bytes local a thread
(fp256/fp128)` on the RTX 5060 Ti; 71/56 and 272/112 on the RX 7600). It is
held to the generic tier
by `hip-fmadiff` (the two lanes on a counter-based stream, GPU-A's nine
families and five edge classes after them; GPU-A's first-chunk sums
reproduced), by `fma256test` on any host with no GPU, by a golden-checked
corpus of the edge classes (`host/tests/fma_edge_corpus.py`, through
`hip-corpus`), by hip-test's `fixed` leg, and by seven plants
(`fixed-rmm` to `fixed-refuse`), of which `fixed-refuse` - the tier honoured
at open and never taken - only the plant build's route probe can see.
**Its rates** (through the API, docs/VALIDATION.md, G3A's entry: a
generic-tier and a fixed-tier handle of one device alternated call by call
in one process, 5 rounds of 10 calls, each figure the median of the round
medians beside their range): resident, the fixed tier's fp256 FMA is 2.70
times the generic tier's at 2^20 elements and 2.87 at 2^22 on the RTX 5060
Ti (1.72 against 4.65 ms, 6.09 against 17.50 ms) and 2.74 and 2.89 at 2^20
and 2^21 on the RX 7600, and ADD, SUB and MUL 1.84 to 5.28 times; staged,
where the copies set the time, 1.06 to 1.28 times. Resident at 2^22 on the
5060 Ti that is 6.9e8 FMAs a second: 1.6 times the quad's 427 M, about 230
one-core libcft FMAs and 54 MPFR ones. By the rule fixed before the
measurement the fixed tier at fp256 was faster in all eight cases (two
GPUs, four operations): the speed leg of the acceptance Logan set for round
3 is met at fp256, and the default still waited for the overnight proof
(it moved at G3E, below).

**The fixed tier at fp128 (round 3, G3A2, 2026-11-20).** The same switch,
`CFT_HIP_TIER=fixed`, also runs `cft_run`'s fp128 FMA, ADD, SUB and MUL on a
second implementation, through a second header, `host/src/fma128_fixed.h`:
fma256_fixed.h's method at binary128's size - a 256-bit window with the
larger term's top at bit 253, 4-limb inputs, an exact product of at most 226
bits, sf_round_pack's rounding at p = 113 - whose lane is G3A's scratch
prototype of the construction (the one that measured fp128's lever) moved in
token for token and laid out as fma256_fixed.h; a header of its own, not
fma256_fixed.h generalised, which is unchanged. Its kernel, `k_run128`, is
k_run256's sibling at 16 bytes with a frame of its own; run_impl's branch
picks the format's kernel once, so neither kernel is ever handed the other's
elements, and its literal test refuses anything else by name ("... (fp256 and
fp128 FMA, ADD, SUB and MUL only) ..."). ADD, SUB and MUL are steered on the
16-byte encodings (`fx128_steer`), and the open holds the header's typed-in
constants to the library's descriptor (`fx128_matches`), refusing the tier
by name where they differ. What stays generic at fp128 is what stays generic
at fp256: fp32 and fp64, every other opcode, the reduction's ADD nodes and
the augmented calls (and, until G3B below, programs, and with them the
divide and the root). One switch for the
class means one record: a certificate's `env CFT_HIP_TIER fixed` line is the
same text for G3A's coverage (fp256) and this one's (fp256 and fp128), and
`cft_build_id()` dates which. It is held to the generic tier by
`hip-fmadiff --format fp128` (the prototype's generator moved in as
`tools/fx128_stream.h`, GPU-A's nine families at fp128's constants and the
five edge classes scaled, the prototype's first-chunk sums reproduced on
both GPUs; with no `--format` the run is fp256's, as before), by `fma128test`
on any host with no GPU, by a golden-checked corpus (`fma_edge_corpus.py
--format fp128`, whose file does not depend on `--jobs`), by hip-test's
`fixed` leg at fp128, and by seven plants (`fixed128-rmm` to
`fixed128-refuse`, on a plant word 64 bits wide from G3A2 on). **Its rates**
(G3A2's entry in docs/VALIDATION.md, the method of G3A's above): resident,
the fixed tier's fp128 FMA is 3.64 times the generic tier's at 2^20 elements
and 3.92 at 2^22 on the RTX 5060 Ti (0.61 against 2.21 ms, 2.09 against
8.18 ms) and 3.82 and 3.93 on the RX 7600, ADD, SUB and MUL 2.55 to 6.38
times; staged at 2^20 and 2^22, where the copies set the time, 1.06 to 1.21
times. The kernel-only ratio of the prototype
(14.6 to 18.2) does not reach the API: the library's own generic kernel is
faster than the prototype's generic arm, and a call's chunks, launches and
copies are the same for both tiers. Resident at 2^22 on the 5060 Ti that is
2.0e9 FMAs a second: 2.4 times the quad's 845.5 M, about 600 one-core libcft
fp128 FMAs and 150 MPFR ones. By the rule fixed before the measurement the
fixed tier at fp128 was faster in all eight cases (two GPUs, four
operations): the speed leg is met at fp128 too, and the default still
waited for the overnight proof (G3E, below).

**The fixed tier inside programs (round 3, G3B, 2026-11-23).** The same
switch, `CFT_HIP_TIER=fixed`, also reaches programs: on a fixed-tier handle
a program at fp256 or fp128 with no AUGADD or AUGERR in it runs on a kernel
of its own, `k_seq_fx` or `k_seq_fx128`, whose lane ALU sends FMA, ADD, SUB
and MUL at that format to the second implementations above
(`fma256_fixed.h`, `fma128_fixed.h`) through a wrapper with
`cft_sf_compute`'s signature (`host/src/seq_alu_fixed.h`: `fxalu_compute`
and `fxalu128_compute`), and every other instruction - the other opcodes,
the controls, anything outside the width or the five attributes - to
`cft_sf_compute`, unchanged. The executor is libcft's own `seq_exec.h`,
unedited, compiled again inside a namespace with its one ALU hook naming
the wrapper; `k_seq` is not edited. A lane the second implementation
refuses is an internal error, as any ALU refusal is. What stays generic:
fp32 and fp64 programs, every program with an augmented half, and every
program on a generic-tier handle, which run `k_seq` as before - the generic
route is the base's. The divide and the root take the fixed tier at fp256
and fp128 where they run as programs, which have no augmented half. One
predicate in one place (backend_hip.cpp's `seq_route`, read once a run)
chooses the kernel, and before anything is staged a literal test of the
program's own words refuses by name, `CFT_ERR_INTERNAL` ("... the fixed
tier's executor (k_seq_fx) was handed fp128, which it does not cover (fp256
and fp128 programs without augmentedAddition only, each on its own
kernel) - a defect in libcft, not in the call"), anything else reaching a
fixed kernel. The two kernels are a SECOND DEVICE UNIT,
`host/src/backend_hip_fx.cpp`, on its own copy of bigint.c and softfloat.c:
compiled into backend_hip.cpp's unit they moved `k_seq`'s code, its text
unchanged (ptxas's spills 80/76 to 88/88 bytes on sm_120, and 9 of 16
programs 1.6 % to 3.6 % slower on the RTX 5060 Ti), so that unit keeps its
device code as it was - built so, its six kernels' SASS and gfx1102 code are
the base's line for line - and calls the other's two host entries; no device
function crosses them and neither uses relocatable device code.
`CFT_HIP_INFO=1`'s line adds the program kernels' frames after the fixed
kernels': `; program kernels: fixed 80/64 registers and 14192/12672 bytes
local a thread (fp256/fp128)` on the RTX 5060 Ti, 94/71 and 13860/13764 on
the RX 7600. Nothing published changes, and a certificate's `env
CFT_HIP_TIER fixed` line is the same text as G3A's: one switch, so a
certificate cannot say whether the fixed tier ran programs too; only
`cft_build_id()` dates it. It is held to the generic tier by `hip-progdiff`
(one instruction and a sixteen-instruction chain on hip-fmadiff's streams,
lane by lane on two handles of one device, staged and resident, a prefix on
the software handle and the one-instruction lanes on the host's fixed
lane), by `fma256test` and `fma128test` (the wrappers against
`cft_sf_compute` on any host), by every corpus under both tiers, seq_check,
hip-test's `progtier` leg, and thirteen plants (`seqfx-rmm` to
`seqfx128-refuse`, bits 39 to 51), of which the two refuse plants only the
plant build's route probe can see. **Its rates** (G3B's entry in
docs/VALIDATION.md: a generic-tier and a fixed-tier handle of one device
alternated call by call in one process, five rounds of ten calls after a
warm-up, each figure the median of the rounds' medians beside their range;
exp's six at rne, the stand-alone shape, on typical arguments, every call
held to the software handle): resident, the fixed tier runs exp at fp256 at
2.1e7 lane-programs a second on the RTX 5060 Ti, 5.69 times the generic
tier (12.33 against 70.18 ms at 262,144 lanes), and the six 5.6 to 6.5
times at 262,144 and 1,048,576; 3.0 to 3.3 times on the RX 7600 (exp 6.2e6
a second); at fp128 6.9 to 9.0 times on the 5060 Ti (exp 6.6e7 a second)
and 3.0 to 3.6 times on the RX 7600 (exp 1.4e7 a second); staged, where the
copies take their share, 3.0 to 6.3 times on the 5060 Ti and 2.3 to 4.6 on
the RX 7600 at either format. The 5060 Ti's fixed exp at fp256 is about 790
one-core libcft lanes (2.7e4 a second on this desktop) and 33 one-core MPFR
elements at 237 bits (6.5e5), at fp128 about 1,800 and 68 (MPFR at 113
bits). By the rule fixed before the measurement the fixed tier was faster
in all twelve cells at fp256 and all twelve at fp128 (six routines, two
GPUs: faster beyond the spread resident at 262,144 and 1,048,576, nowhere
slower staged or at small n), on the typical arguments and on the corpus's
own lanes alike: the speed leg of plan answer 3 is met for programs at both
formats, and the default still waited for the overnight proof (G3E,
below).

**The trig and inverse routines on the fixed tier (round 3, G3C,
2026-11-25).** The programs of sin, cos and tan (M2's) and of atan, asin,
acos and atan2 (M4's) at fp256 and fp128, every attribute and both shapes,
hold no AUGADD or AUGERR (0 of 140 by the decoder and by the raw words), so
on a fixed-tier handle each runs `k_seq_fx` or `k_seq_fx128`; nothing in the
tree changed for it. Accepted family by family, on both GPUs: each family's
corpus (the trig part's 30 cases and the inverse part's 40, at each format)
gives the software handle's output sha256 under both tiers, staged and
resident, the three parts' outputs concatenated with the six's being the
whole corpus's; seq_check under the tier compared every trig, inverse and
pow program with 0 mismatch; and the route was read case by case on a plant
build (`cfth_plant_tier_probe` after each case): 130 of 130 cases of the
corpus at each format read the fixed kernel, 60 of exp's six, 30 of trig and
40 of inverse, and 130 of 130 read `k_seq` on the generic handle, while
`seqfx-refuse` and `seqfx128-refuse` turn the probe red with the sums still
equal to the software handle's. A limit: the rmm plants (`seqfx-rmm`,
`seqfx128-rmm`) are green on the trig and inverse files, which hold no exact
tie; a fixed-tier rmm defect is caught on the six and on the whole corpus,
not by a per-family run, and these families' route claim rests on the probe.
**Rates** (docs/VALIDATION.md's G3C entry; the method of the paragraph above:
a generic and a fixed handle alternated call by call, five rounds of ten
calls, the median of the rounds beside their range, rne, stand-alone, typical
arguments (sin, cos, tan in [-100, 100], atan and atan2's operands in
[-20, 20], asin and acos in [-1, 1]), every call held to the software
handle; at 1,048,576 lanes sin, cos and tan on the RX 7600 took 6 calls a
round). Resident at 262,144 lanes the fixed tier ran at 9.9 to 10.5 M
lane-programs a second for sin, cos and tan and 15.3 to 19.4 M for the
inverse four at fp256 on the RTX 5060 Ti (5.4 to 6.3 times the generic
tier), 30.9 to 62.9 M at fp128 (6.8 to 8.2 times); on the RX 7600 2.7 to
2.9 M and 4.4 to 5.7 M at fp256 (2.8 to 3.0 times), 6.3 to 6.6 M and 10.4 to
13.4 M at fp128 (2.9 to 3.2 times); staged 2.2 to 6.2 times. On the 5060 Ti
that is about 670 to 880 one-core libcft lanes at fp256 and 15 to 140
one-core MPFR elements at 237 bits (1,550 to 1,840 and 33 to 185 at fp128);
the card has no measured trig or inverse program rate to set beside it. By
the rule fixed before the measurement the fixed tier was faster in all 14
cells at fp256 and all 14 at fp128 (seven routines, two GPUs), on typical
arguments and on the corpus's own lanes alike: the speed leg of plan answer 3
is met for these seven at both formats. Not claimed: the default still
waited for the overnight proof (G3E, below); G3B's `__noinline__` lever was measured on
these families in scratch (faster only at fp256 on the 5060 Ti, +35 to +38 %
at 262,144; slower at fp128 there, and on the RX 7600 slower at fp128 in all seven cells and at fp256 in six of the seven, tan within) and is
not adopted.

**The fixed tier as the default (round 3, G3E, 2026-12-07).** After the
overnight proof (the fixed tier's whole plan, 8,930 chunks and
3,032,785,723,476 cases, every chunk green on the RX 7600 and on the RTX
5060 Ti and the two vendors' sums equal chunk by chunk: docs/VALIDATION.md),
`CFT_HIP_TIER` unset or empty opens the FIXED tier. The grammar is
otherwise the same: exactly `generic` or `fixed` chooses, anything else is
refused at open by name (`... expected generic (libcft's own arithmetic)
or fixed (...; the default); unset it, or set it empty, for the default,
fixed`), and the generic tier - libcft's own code on every call - is one
switch away, `CFT_HIP_TIER=generic`. What the fixed tier covers is
unchanged (fp256 and fp128 FMA, ADD, SUB and MUL in `cft_run`, and
programs at those formats without an augmented half); everything else on
a default handle runs the generic code, as on any fixed-tier handle. The
open's checks of the fixed headers' typed-in constants against the
library's format table (`fx256_matches`, `fx128_matches`) now run at every
default open, not only under `CFT_HIP_TIER=fixed`; a mismatch - a defect in
libcft, never a property of the call - refuses the open by name,
`CFT_ERR_INTERNAL` ("the fixed tier (CFT_HIP_TIER unset or empty, the
default), and fma256_fixed.h's binary256 constants are not this libcft's
format table's ... CFT_HIP_TIER=generic opens it with libcft's own
arithmetic"), naming the way round. `CFT_HIP_INFO=1`'s line says `; tier
fixed, ` for a default handle. Nothing published moves: no ABI, no
capability, no certificate version and no change to cert2's list of
variables. A certificate records `CFT_HIP_TIER` where it is set, as
before; where it is unset, the build id the certificate records fixes
which source - and so which default - made it: the generic tier before
G3E's commit, the fixed tier from it on (docs/CERTIFICATES.md).
verify/run.sh's `hip` stage keeps its meaning by naming the generic tier
(`CFT_HIP_TIER=generic`, exported after the set-up, and its probe and its
certificate-corpus leg name it on their lines), and `hip-tier` reads the
default once (hip-test's `open` leg with the variable unset, every device
line `; tier fixed, `), with a plant, `tier-old-default`, that brings the
old default back; the overnight harness's probe names generic, so that a
state's device line stays comparable with the proof's (docs/VERIFICATION.md).

## The device's on-chip capacities, published (2026-09-07)

Item 3 of docs/studies/OPT-D-contract.md, and the defect its section
0.1 found: **the tile refused a program it could not hold, with a
status bit and no explanation, and no host could ask which tile it
had.** `rtl/cft_krnl.sv` instantiates the sequencer with 64 deposit
slots a lane and refuses a bigger header at its own header check;
`host/src/program.c` accepted 2^20; and `cft-zoom`'s default of
`--steps-per-call 1024` is 2,048 slots a lane - thirty-two times the
tile's - so the tool was green on every machine that has no card and
would have been refused by the first one that does.

`cft_caps` grows by four fields, which is what its `struct_size`
handshake exists for; a caller compiled against the older struct
passes the older size and never sees them.

    uint32_t max_deposits;   /* deposit slots a lane */
    uint32_t max_insns;      /* instructions in one image */
    uint32_t max_consts;     /* constants an instruction can ADDRESS */
    uint32_t seq_features;   /* CAPS[7:4] in bits 3:0, CAPS[31:28] in 7:4 */

**Zero means unknown, not zero capacity**, and nothing is enforced
against an unknown. One thing produces it: a remote server whose
`HELLO` caps block predates the fields (docs/REMOTE.md), and a device
whose `VERSION` predates them, which is every card-day 0x410 image.

`max_consts` is the number of constants an instruction can *address*,
not the `n_consts` a header may declare, which may be more - up to 512,
the most any instruction addresses. Since 2026-10-01 `cft_program_load`
refuses an `n_consts` above 512 on every device, by name and as
`CFT_ERR_UNSUPPORTED`, as the golden model does: a tile refuses that
image as well, but at its header check, after it has crossed, with
`STATUS[3]` and no explanation. The 512 is the loader's, and every
tile's since revision 3. A tile built before revision 3 has a
256-entry bank (`KMEM_D`), so a header of 257 to 512 constants still
loads for it and is refused there, at its header, after crossing: a
known limit, since no such tile is in use. The `ka`/`kb`/`kc` bits
redirect four-bit operand fields at the constant bank, so the answer was
16 on the tile and 16 here until 2026-09-07, when `kx`
(docs/SEQUENCER.md) gave an instruction 8-bit indices in its immediate:
it was 256 on both until revision 3's ninth bit (`CFT_SEQ_FEAT_KX9`)
made it 512, and `seq_features` says which a device is. Bit 0
(`CFT_SEQ_FEAT_WIDE_CONST`, from CAPS[4]) is `kx`; bit 4
(`CFT_ALU_EXT_IMUL`, from CAPS[28]) is opcode 30, `IMUL`. **A feature
bit that is clear is absent, not unknown**: `cft_program_load` refuses
an image that uses `kx` or `IMUL` on a device that does not publish
them, naming the instruction, and `cft_supports(dev, CFT_IMUL, fmt)`
answers no - so a card-day image that predates both is never handed a
program its operand mux would misread. Where the bit IS published -
a CAPS[28] tile, and the software backend - it answers yes, since
2026-09-24; before that it answered no on every device, because
`cft_sf_op_assigned` had left opcode 30 off the list `cft_supports`
consults first, and the CAPS[28] branch behind it never ran.

**Each backend reports what it enforces and enforces what it reports.**
The XRT backend decodes `CAPS[7:4]`, `CAPS[27:16]`, `CAPS[31:28]` and
`CAPS2`, three four-bit exponents and the feature bits, and does not
transcribe a 64 into C. The
remote backend takes them from the handshake. The software backend
reports its own - 2^20 deposit slots a lane, the header field's own
2^32-1 instructions, 512 addressable constants, and every feature bit
`cft.h` defines (`seq_features` 0x7ff1f since ABI 0.17 added revision
8's R23 and R24 bits, 0x1ff1f at 0.16 with its first two, 0x7f1f
before) - the capacities and the
sequencer's bits from `host/src/program.c`, which is the file that
enforces them, so the number a host is told and the number a program
is held to are one declaration. `CFT_SEQ_FEAT_SCALAR` and
`CFT_FEAT_REDUCE_SEG` come from `host/src/device.c` instead, for the
same reason: they are features of its elementwise path and of
`cft_reduce_seg`, which a `-DCFT_NO_PROGRAM` build keeps and
`program.c` does not, and the refusals that read them are there. Both
were computed but unpublished until 2026-09-24 (0x671f), so a caller
that asked first was told no by a handle that would have said yes.

**The software backend was not narrowed to the tile's 64**, and that
is a decision rather than an omission. It models the program model,
not one implementation of it; a smaller tile is meant to be a
conforming tile (docs/ROADMAP.md's third tier); and every recorded
workload chain - docs/REMOTE.md's table, `bindings/wasm/demos_chains.json` -
was produced through its accepted set, so narrowing it would change
what those hashes cover in order to make a statement a host can now
simply ask for. "It ran on software" therefore still does not mean
"it fits a tile". What changed is that finding out costs one call
instead of a card.

**`cft_program_load` refuses, not `cft_program_run`.** It already
takes the device, and already refuses a precision the device does not
carry; a program is built once and run many times, so a tool that
will not fit should learn before it stages operands; and a handle
that loaded and cannot run is a worse contract than a load that
failed. The status is `CFT_ERR_UNSUPPORTED` - the same answer as a
format the device lacks, for the same reason - and `cft_last_error()`
carries the cap, both numbers and the field that would have answered
in advance:

    this program's max_deposits is 2048; this device's is 64 (deposit
    slots a lane). Ask cft_get_caps - cft_caps.max_deposits - before
    building one: a device refuses an image past its capacities
    itself, with a status bit and no explanation

That message is the library's own, not a backend's: `cft_last_error()`
has three sources, this one and the two device backends'.

**The sentence belongs to the call that just returned (2026-10-22).**
Every public entry point that returns a status empties all three
sources before it does anything else, and a refusal then writes its own
sentence. So after such a call `cft_last_error()` is that call's
sentence, or `""` when it has none to add: never an older call's, never
one backend's older sentence in front of another's newer, and `""` after
a call that succeeded. Until then only `cft_program_load` cleared on
entry (below), and a refusal that added no sentence - a bare argument
error, a format out of range, `cft_conformance` over a directory with no
sets - showed whatever had failed before it, and a remote handle's older
sentence came before an XRT handle's newer one (verifier-V2, V9, V10).
The calls that return no status or answer in their return value - the
`*_free` calls, the flag operations, `cft_supports`, `cft_buffer_data`,
the name and size queries - do not empty it, so they may sit between a
failure and the read; `cft_close` is the one to watch, since closing a
remote handle that has lost its server can leave a sentence of its own.
Read it straight after the call.

It is one slot for the whole process: not per handle and not per thread,
and not thread-safe, like `cft_device`. Two handles' calls interleaved -
a server's connections - empty it in turn, so a caller that needs the
sentence later keeps it with its call: `cft-serve` copies a failed
open's into the connection, which a later request on that connection
would otherwise read after another connection's call had emptied it.

The dense path's refusals that had no sentence now say what they refuse,
and name the call: a format, attribute or opcode that is no value, a
reduction opcode through `cft_run` or an elementwise one through
`cft_reduce`, a NULL output or operand, an `n` whose bytes overflow, in
`cft_run`, `cft_reduce` and `cft_reduce_seg`; and likewise
`cft_run_ex`'s, `cft_open`'s, `cft_get_caps`', `cft_get_image_id`'s,
`cft_alloc`'s and the buffer calls'. So do their out-of-memory and
internal-error returns, which no test reaches. The other modules'
refusals of an argument (the clause-5 operations, the conversions, the
transcendentals, the formatOf and augmented operations and the rest)
still add none: their `cft_last_error()` is `""`, and the status says
what kind. A build with `CFT_ERRMSG_MAX` 1 keeps none of the library's
sentences, new or old.

**`cft_program_load` cleared on entry first, since 2026-09-30.**
It clears the library's slot on entry, and every refusal it makes
writes a sentence of its own:
- the header's, `CFT_ERR_ARTIFACT`: a short image, the magic, the
  version, `scratch_io` without its flag, an unknown flag bit, a
  precision code off the ladder, a length other than the header
  describes;
- the instruction stream's, `CFT_ERR_INVALID_ARGUMENT`, each naming
  the instruction and what it breaks: its opcode or control code, the
  field and its value, or the loop or the bound it passes;
- the library's own deposit ceiling, and a NULL argument.
Until then 33 of those refusals wrote nothing, so each showed whatever
an earlier call had left. P2 of the revision-7 round measured one
printing a `cft_run_ex` index refusal's words. Run against the library
before the change, every refusal `api-test` now holds did the same. So
after a refused load `cft_last_error()` is that load's reason, in the
meaning of the golden model's `ProgramError` for the same image - and
for an image with two faults, the same fault, since 2026-10-22. libcft
checks in the model's order, `seq.py`'s `from_bytes` and then
`validate()`: the header's flags before its scratch word, its length
before the capacities, an instruction's operands rule by rule, a control
instruction's unread fields, its static scratch slot and its loop or
region, and the bound on the worst case after those. The two name the
same rule at the same instruction, each in its own words, and for an
operand that names a constant through `kx` the same constant, its
nine-bit index. What only a device can refuse (its format and its
instruction capacity, the features an image's flags or instructions
need, a constant index past the reach of its bank) comes after all of
the model's; a capacity a device publishes for a quantity the model
also bounds, the deposit budget and the scratch block, is refused at
the device's number where the model's bound comes.
`host/tests/loader_order_check.py` holds it, image by image, over every
fault alone, every ordered pair of them, and up to four field faults in
one instruction word. (Before that date the two could each name a
different fault, their checks having run in different orders, and the
model's sentence for such an operand gave the low byte of its index.) A
sentence names the instruction and what it breaks:

    instruction 3 is DEPOSIT, which reads only imm & 0x02000000, so
    imm = 0x01000000 sets a bit it does not read

After a load that succeeds, every slot is empty: the clear covers the
device backends' too since 2026-10-22, so a backend's older message no
longer shows through an empty library slot, and `seq_check.py` still
holds a refusal on a `cft://` handle after the remote backend's own
failure. The loader's four allocation failures carry no sentence, and
ten of the remote and XRT backends' fourteen carry none either. One
exception remains: a build with `CFT_ERRMSG_MAX` 1 drops the library's
sentences by design, and a device backend in it keeps its own.

No status changed on a 64-bit host. On a 32-bit one (wasm32, the
32-bit boards), an image whose header describes more bytes than a
`size_t` holds could wrap the length check, and where the wrapped
length matched the image's size it came back `CFT_ERR_OUT_OF_MEMORY`
from the allocation. The length is computed in
64 bits now, so that image is `CFT_ERR_ARTIFACT` there too, and the
committed WebAssembly module carries the change since its rebuild of
2026-09-30. `api-test` holds every one of these
refusals but the deposit ceiling, which no software handle reaches and
`seq_check.py` holds through a `cft://` handle. It also holds the slot
after a good load.

**Every `CFT_ERR_UNSUPPORTED` carries a sentence (2026-09-14)** - on
every profile but `CFT_TINY`, whose one-byte `CFT_ERRMSG_MAX` keeps
the status and drops every sentence (docs/EMBEDDED.md). It did
not: `cft_run`, `cft_reduce` and `cft_program_load` refused a format the
device lacked, or an opcode group it did not implement, with
`cft_last_error()` empty - or, worse, still holding the previous
failure's text. cft-rebound found this on its trimmed binary128 image
and worked around it at open (`cft-rebound/docs/BITSTREAM.md`, ask 3).
Now a format the device lacks says what it does carry:

    cft_run: this device carries fp32 fp64 fp128; fp256 is not among
    them. cft_supports(dev, op, fmt), or cft_get_caps -
    cft_caps.format_mask - says so before a run; a device refuses a
    precision it lacks itself, with STATUS[3] and no explanation

a format above the *build's* ceiling (`CFT_MAX_FORMAT` in
`cft_config.h`) says so and names the widest rung compiled in; an
opcode names its CAPS group and bit; and an entry point composed from
primitives - `cft_rint`, `cft_scaleb`, `cft_cmp_sig`, `cft_div`,
`cft_sqrt` - names the primitive it needed. `device-test` holds the
first two entry points to this on every image and reports NOT TESTED
on an image that carries all four formats, since there is then nothing
to refuse.

**The two workload tools size themselves from the answer.** `cft-zoom`
took `--steps-per-call` from a `#define TILE_MAX_DEPOSITS 64` copied
out of the RTL; it now reads `cft_caps.max_deposits`, and when the
device's budget cannot hold its default - 1,024 trips of two deposits,
2,048 slots a lane - it uses `cap / 2` and says so on stderr, because
the trip count changes
only how many calls a run takes and not what it computes. A value the
user typed is refused instead, naming the cap - running something
other than the command line says is how a measurement stops meaning
what it claims. `cft-orbits` refuses either way: its sample count is
part of what is recorded, so there is nothing to resize.

How it is held: `host/tests/device_test.c` gained "the caps a backend
reports are the caps it enforces" - a program at each cap loads and
one past it is refused - run against both handles, and through
`cft-serve` on loopback for the remote one; `host/tests/remote_test.c`
checks the caps block end to end and that the client enforces what the
block told it; `tb/test_krnl.py` parses `rtl/cft_krnl.sv`'s
localparams and checks the `CAPS` readback against them rather than
against a copied literal. What is NOT tested, and says so in its own
output rather than skipping quietly: an image past the software
backend's instruction cap, which would be 32 GiB, and a constant index
past 15, which does not fit the instruction's four-bit field.

*The last of those was closed on 2026-09-08. The probe wrote the
four-bit form, so it could not NAME an index past 15 and was checking
a cap of 256 at 16; it now writes the `kx` form where the device
publishes `kx`, and tests the cap at `max_consts - 1` - `k[255]` on the
software backend. The half that remains unrepresentable is a different
one, and still says so: an index past 256 does not fit the immediate's
byte.*

## Programs at ABI 0.9: registers, a bank, a digest (2026-09-08)

Revision 2 of docs/SEQUENCER.md, host side. Three features, two of
them behind a CAPS bit and each refused BY NAME where a device lacks
it. Nothing already written changes: every entry point keeps its
signature, every image built before this loads and runs exactly as it
did, and the card-day 0x410 images are untouched.

**Thirty-two registers a lane.** A register field is five bits: the
low four stay in the operand fields and the fifth of each lives in
`imm[27:24]` - `rd`, `ra`, `rb`, `rc` in that order - which every ALU
form reserved. `imm[31:28]` stays reserved-must-be-zero.
`CFT_SEQ_FEAT_REGS32` (bit 1 of `seq_features`, CAPS[5]) publishes it,
and a program naming a register above 15 on a device without it is
`CFT_ERR_UNSUPPORTED`, with the instruction, the register and the
register an old operand mux would have addressed instead:

    instruction 3 names r31 and this device has 16 registers a lane
    (CAPS[5] clear, cft_caps.seq_features bit 1 - CFT_SEQ_FEAT_REGS32);
    its operand mux would read the low four bits and address r15 instead

That is the same reasoning `kx` needed a CAPS bit for, and the same
shape of refusal: the reserved-bit rule protects a NEW host from an
OLD image, and a CAPS bit protects an OLD bitstream from a NEW one.

**The constant bank as per-run data.** The header's `reserved[0]` is
now `flags`. Bit 0 is `CFT_PROG_FLAG_BANK_EXT`: the image carries no
constant section at all - it is exactly `32 + 8 * n_insns` bytes -
`n_consts` still says how many constants the program addresses and
still bounds every index, and every run supplies exactly that many
format-width values. Every bit above the defined flags, and
`reserved[1]`, are `CFT_ERR_ARTIFACT` - which is the version guard for
every flag there will ever be: a bit this library cannot read is an
image it cannot read, and the honest answer to a sentence you cannot
parse is not to guess. At revision 2 that range was `flags[31:1]`,
since bit 0 was the only flag; revision 3 took bit 1 for `SCRATCH_IO`
and revision 4 bit 2 for `SCRATCH_STRICT`, so it is `flags[31:3]`
today. The RULE is what has not moved, and the numbering lives in
`python/cft_golden/seqflags.py` with `cft.h` gated against it. `CFT_SEQ_FEAT_BANK_PTR` (bit 2, CAPS[6]) publishes the feature,
and `cft_program_load` refuses a `BANK_EXT` image without it, before
the map is touched - a 0x600 tile's fetch would read `n_consts`
constants from an image that has none and then run whatever followed,
which is not a fault the tile can raise.

Two entry points, and each refuses the other's programs by name:

    cft_status cft_program_run_bank(cft_program *prog,
                                    const void *bank, size_t bank_bytes,
                                    const void *a, const void *b,
                                    const void *c,
                                    void *deposits, uint32_t *counts,
                                    size_t n,
                                    uint32_t *flags_out, uint32_t *bus_out);

`bank_bytes` must equal `n_consts` times the format's element size.
`cft_program_run` on a `BANK_EXT` program is
`CFT_ERR_INVALID_ARGUMENT` naming `cft_program_run_bank`; a non-NULL
bank on a program that carries its own constants is the same, naming
`cft_program_run`. A program has ONE source of constants, and a bank
that was silently ignored is two machines computing on different
numbers while agreeing about the image. A NULL bank of zero bytes on
an ordinary program is accepted and is exactly `cft_program_run`, so a
caller that always uses `run_bank` needs no branch.

`cft_program_info` gains `uint32_t flags`, struct-size-gated: a caller
built against the 0.8 header passes the 0.8 `struct_size` and the
field is not written past it - which `api-test` checks with a sentinel
rather than trusting.

**The digest.**

    cft_status cft_program_digest(cft_program *prog,
                                  const void *bank, size_t bank_bytes,
                                  uint8_t out[32]);

SHA-256 over the image bytes followed by the bank bytes, so what ran
is one hash of program and data together. It holds the bank to exactly
the rule the run does, including refusing a `BANK_EXT` program with no
bank: a digest over a bank the program could not have run names
nothing, and a program with two ways to be digested has no name at
all. For a program that carries its own constants the digest is the
hash of the image, which `cft_sha256` gives independently - and
`api-test` checks the two agree.

**The library therefore carries a SHA-256**, exported as `cft_sha256`
because every tool that attests a run wants the same hash over its own
outputs. There were four private copies in `host/tools` -
`collatz.c`, `enclose.c`, `mersenne.c`, `orbits.c`, all byte-identical
- and they now share `host/src/sha256.c`. Its round constants are
DERIVED, from the cube roots of the first sixty-four primes by integer
search, as the standing rule asks; FIPS 180-4's own two worked
examples in `api-test` are what prove the derivation landed on
SHA-256, and each tool's own check recomputes its whole chain with
Python's `hashlib`.

**What the loader refuses, as of revision 2.** Complete when it was
written and not since: revision 3 added `SCRATCH_IO`'s refusals and
revision 4 `SCRATCH_STRICT`'s, including the one this list could not
have anticipated - a strict image on a device that does not publish
CAPS2[6] is `CFT_ERR_UNSUPPORTED`, by name, rather than
`CFT_ERR_ARTIFACT`. docs/SEQUENCER.md carries the current list.
Everything it lists, plus: a set bit above the defined flags
(`flags[31:1]` when this was written, `flags[31:3]` now) or a
non-zero `reserved[1]` (`CFT_ERR_ARTIFACT`); a `BANK_EXT` image whose
length still includes a constant section (`CFT_ERR_ARTIFACT`, because
a program is exactly its header, its constants and its instructions);
`imm[31:28]` non-zero on an ALU instruction; the register high bit of
an operand whose `k` bit is set, under `kx` as well, since a constant
index is four bits or a byte of `imm` and never five; any bit but
`imm[25]` on a `DEPOSIT` or a `SETACT`; any bit of `imm` at all on a
`HALT`, an `ENDREP` or an `ACTALL`.

**One reading of the contract, recorded because it is a choice.**
`REPEAT` reads its whole immediate as the trip count and always has,
so the canonicity rule - "any field an instruction does not read being
non-zero" - reaches none of it, and `imm[27:24]` on a `REPEAT` is
count bits rather than register high bits. Constraining them would
refuse every trip count at or above 2^24, including the `repeat
0xffffffff` docs/SEQUENCER.md's own worst-case paragraph relies on
being loadable and refused by the 2^40 bound instead. The contract's
sentence "on the other four none" is read as being about the four
codes that do not read `imm`; `REPEAT` is the one that does.

**On the wire and on the tile.** The remote protocol gains
`PROG_RUN_BANK` (docs/REMOTE.md); the XRT backend accepts VERSION
`0x700`, writes `BANK_PTR` at 0x64/0x68 by passing the bank as kernel
argument 8 on the A master, and sends the image whole - a `BANK_EXT`
image has no constant section to strip, which is the same reason the
image is kept whole in the first place.

## Programs at ABI 0.10: a scratch, a block, and one entry point (2026-09-08)

Revision 3 of docs/SEQUENCER.md, host side. Three features, each
behind a CAPS bit and each refused BY NAME where a device lacks it,
and one entry point that stops the positional signatures growing.
Nothing already written changes: every call keeps its signature, every
image built before this loads and runs exactly as it did.

### `cft_run_args` and `cft_program_run_ex`

`cft_program_run` took nine arguments, `cft_program_run_bank` eleven,
and this round would have made it thirteen. So one entry point takes
everything a run can carry, and the two calls above are WRAPPERS that
fill the struct - the same executor, the same checks, the same
answers, so nothing that used them has to move and the three cannot
drift:

    typedef struct cft_run_args {
        size_t      struct_size;          /* in: sizeof(cft_run_args) */
        const void *a, *b, *c;            /* the streams; b and c may be NULL */
        size_t      n;
        const void *bank;        size_t bank_bytes;
        const void *scratch_in;  size_t scratch_in_bytes;
        void       *scratch_out; size_t scratch_out_bytes;
        void       *deposits;    uint32_t *counts;
        uint32_t   *flags_out;   uint32_t *bus_out;
    } cft_run_args;

    cft_status cft_program_run_ex(cft_program *prog, const cft_run_args *args);

**The size handshake runs the other way from `cft_caps`', and that is
the one thing a porter must not miss.** An OUTPUT struct is truncated
to what the caller can hold; truncating an INPUT would mean silently
ignoring a field a newer caller set, and a run that quietly dropped a
scratch buffer is precisely what every byte-count rule here exists to
prevent. So a `struct_size` this library does not recognise is
`CFT_ERR_INVALID_ARGUMENT` in BOTH directions, with a different
message for each - too short is a caller missing a field this call
reads, too long is a caller whose extra fields would be ignored.

**Byte counts must match exactly**, all three of them. A buffer that
is merely large enough would let the library and the caller disagree
about the shape of the block while both believed they agreed; and
because the scratch blocks are lane-major, a wrong `n_scratch_in`
overruns nothing at all - it silently gives every lane somebody else's
slots, which is the failure mode a length check is worth having for.

### The per-lane scratch (R4), and its per-run block (R5)

Four control codes reach a lane's own scratch memory: `STL ra, imm`
and `LDL rd, imm` by static slot, `STX ra, rb` and `LDX rd, rb` by a
slot taken from the low `log2(SCRATCH_D)` bits of `rb`'s BIT PATTERN,
**reduced modulo the depth** - the reduction is part of the contract
rather than an accident, so an indexed access is never out of range
and is never refused. A store is a register write for P3's purposes
and is masked by the active bit, so an all-inactive loop body stays a
no-op; a load writes `rd` and is masked the same way. Neither is
arithmetic: no rounding attribute, no flags.

`CFT_SEQ_FEAT_SCRATCH` (bit 8 of `seq_features`, CAPS2[4]) publishes
the memory and `cft_caps.max_scratch` its depth - 256 here and on the
tile when this was written; since revision 7 a tile's is its build's
(2,048 on the U50's revision-7 images) and a software handle's is 256
unless it was opened at another with `cft_open_ex` (below, "A software
handle at a tile's depth"). The two are asked SEPARATELY and follow
different rules: a clear feature bit is ABSENT, a zero capacity is
UNKNOWN.

The header's second reserved word becomes `scratch_io` -
`[15:0] = n_scratch_in`, `[31:16] = n_scratch_out` - meaningful only
under `CFT_PROG_FLAG_SCRATCH_IO` (bit 1 of `flags`), and zero without
it as the reserved word it was. Every run then preloads the first
`n_scratch_in` slots of every lane from `scratch_in` and reads the
first `n_scratch_out` back into `scratch_out`, both **lane-major and
dense**: lane *i*'s slot *s* is element `i * n_scratch_in + s`, the
whole block `n * n_scratch_in` elements. Padding lanes receive nothing
and write nothing. That is what makes a run RESUMABLE - the state that
came out is the state that goes back in - and what the init block and
the "load registers from a per-lane block" asks became once the
scratch existed.

`CFT_SEQ_FEAT_SCRATCH_IO` (bit 9, CAPS2[5]) publishes it. A program
that declares a block refuses `cft_program_run` and
`cft_program_run_bank` by name and takes `run_ex`; a program that
declares none refuses a non-NULL scratch buffer, for the reason a
program with its own constants refuses a bank.

`cft_program_info` gains `n_scratch_in`, `n_scratch_out` and
`scratch_used` - one past the highest STATIC slot any `STL` or `LDL`
names, or the device's whole depth when an indexed form is present,
because an `STX`'s slot is not known until the run. All three
struct-size-gated, as `flags` is.

### What a program run's `bus_out` carries

Three REPORTS on a run that returned `CFT_OK`, and none invalidates
the output:

| bit | name | what happened |
|---|---|---|
| 4 | `CFT_STATUS_DEPOSIT_OVERFLOW` | a lane deposited more than `max_deposits`; the excess was dropped, what fit is correct |
| 5 | `CFT_STATUS_SCRATCH_RANGE` | a `SCRATCH_STRICT` image indexed the scratch at or past the device's depth; the store was suppressed, the load read +0, and the run went on (docs/SEQUENCER.md R8) |
| 6 | `CFT_STATUS_MARKED` | a `raise` marked a lane: its routine could not decide that lane's last bit, and the lane is to be replayed before its answer is used (ABI 0.17; docs/SEQUENCER.md R24) |

Bits 0 to 2 are the engine's bus faults and arrive only with
`CFT_ERR_BUS_FAULT`; bit 3 is the trimmed-build precision refusal.
Every backend hands back all three reports - the software backend, a
tile and the remote route. A tile on a card sets bit 6 since rev8a,
revision 8's first hardware image (markstep's certificates,
2026-10-06), and the XRT backend passes it since 2026-10-02, the day it
was defined. On a tile that was true of bit 4 only until
2026-09-18: the XRT backend dropped bit 5 on the way out, so a strict
image was computed correctly on a card and its caller was told
nothing, which is the one thing strict exists to prevent
(docs/VALIDATION.md, that date). A caller that relies on strict should
run against libcft at or after that commit.

### The ninth constant-index bit (R7)

Under `kx`, `imm[28]`, `imm[29]` and `imm[30]` are the ninth bits of
`ka`'s, `kb`'s and `kc`'s constant indices - the same construction as
the fifth register bits one nibble down - so the addressable bank is
**512**. `imm[31]` STAYS reserved-must-be-zero: it is the cheap
version guard for whatever comes after this. A ninth bit is read only
under `kx` and only for an operand whose `k` flag is set, so anywhere
else it is a field nothing reads and the program is refused.

`CFT_SEQ_FEAT_KX9` (bit 3, CAPS[7]) publishes it, and what the loader
refuses on a device without it is not the bit but the INDEX: an index
at or past 256, naming the instruction and the constant a
revision-2 operand mux would have read instead. The two are the same
refusal, since the bit cannot be set without changing the index.

### What the loader refuses, added at revision 3

Everything docs/SEQUENCER.md lists, plus: a `scratch_io` word that is
non-zero with `SCRATCH_IO` clear (`CFT_ERR_ARTIFACT`); an
`n_scratch_in` or `n_scratch_out` past the device's `max_scratch`
(`CFT_ERR_UNSUPPORTED`, naming the field and both numbers); a static
`STL`/`LDL` slot at or past `max_scratch` (the same, naming the cap);
any of the four scratch codes on a device without
`CFT_SEQ_FEAT_SCRATCH`, or a `SCRATCH_IO` image on one without
`CFT_SEQ_FEAT_SCRATCH_IO`, or a constant index at or past 256 on one
without `CFT_SEQ_FEAT_KX9`, each by name; `imm[31]` non-zero on an ALU
instruction; a ninth index bit set without `kx`, or for an operand
that names a register; and, on the four scratch codes, every field
none of them reads - `rd` on an `STL`, `ra` on an `LDL`, `imm[23:0]`
on an `STX` or an `LDX`, and `rnd` or any `k` flag on all four.

### On the wire and on the tile

The remote protocol gains `PROG_RUN_EX` (docs/REMOTE.md), a third
opcode for the reason the second was a second. **Which of the three a
run becomes is read from the IMAGE's header flags and never from a
buffer's length** - a `BANK_EXT` program whose `n_consts` is zero has
a legitimately empty bank and still needs the bank opcode, and a
`SCRATCH_IO` program with two empty blocks is in the same position one
call further along.

The XRT backend accepts VERSION `0x800`, reads `CAPS2` at 0x6C for the
depth and the two feature bits, and binds `scratch_in` (kernel
argument 9, on the A master) and `scratch_out` (argument 10, on the D
master) on every 0x800 run - with a minimum one-beat buffer when the
program declares none, because the kernel has the arguments either way
and XRT will not submit a run with one unbound. A 0x700 tile keeps its
nine-argument call and a 0x600 its eight: the ARGUMENT COUNT is what
the contract version guards, and XRT throws rather than adapts.


## Reductions per segment at ABI 0.13: `cft_reduce_seg` (2026-09-14)

    cft_status cft_reduce_seg(cft_device *dev, cft_op op, cft_format fmt,
                              cft_round rnd, const void *a, const void *b,
                              void *d, size_t n, size_t seg,
                              uint32_t *flags_out, uint32_t *bus_out);

    d[s] == cft_reduce(op, a + s*seg, b + s*seg, seg)   for s in [0, n/seg)

`n / seg` results, contiguous in `d`; `flags_out` the OR over them, which
is also what one call's flags are over its tree. That one line is the
contract, and it is why nothing new had to be defined: a segment's tree
depends only on its length, so the software backend computes each slice
with the call that already exists, and a tile handed a segment computes
the same tree the whole-array call would over those elements. Every
reduction opcode is accepted - the composed ones (`CFT_DOT`, `CFT_SUMSQ`,
`CFT_SUMABS`) are their pass and their tree per slice, `CFT_MAXALL` its
maximum per slice, 9.4's infinity rule applied per slice as it is per
call. `n` must be a whole number of segments and `seg` at least one, or
`CFT_ERR_INVALID_ARGUMENT` with a sentence saying which; `n == 0`
writes nothing and raises nothing; `seg == n` is exactly `cft_reduce`.

**Where it runs.** On a device that publishes `CFT_FEAT_REDUCE_SEG`
(`cft_caps.seq_features`, CAPS2[8]) it is ONE run: the tile has a
SEG/NRES register pair (0x80/0x84, kernel argument 11, the map's
VERSION 0x900) and its accumulator restarts every `seg` elements,
packing the results into beats as the sequencer's drain packs deposits.
Whole segments are split across tiles, each tile's results landing in
its own slice of `d`, so there is nothing to combine. On a device WITHOUT
the bit the call is refused with `CFT_ERR_UNSUPPORTED` and a sentence
naming the bit and the count of round trips it would have cost: it
never loops the segments over the bus for you, because a caller who
wants that can write it in three lines and a caller who does not must
not be given it silently. The software backend carries it always and
publishes the bit to say so (since 2026-09-24; it computed the call
with the bit clear before that), reading the same bit before it
computes. A remote handle reports its server device's bit and sends one
frame (`REDUCE_SEG`, docs/REMOTE.md), the server's own library doing
the work - or refusing it by name, where the server's device lacks the
bit, so the word and the call agree there too. The bit says nothing
about `CFT_MAXALL` off a tile: the software backend and a remote handle
halve, whatever it says.

**Why it exists** is cft-rebound's seventh ask (docs/ROADMAP.md): the
corrector's convergence test is a maximum per SYSTEM over its `L`
coordinates, every pass, and `CFT_MAXALL` over the whole array expresses
neither the segments nor the "normal values only" - the second is the
five-instruction mask that already exists as a program
(`programs/normalabs-<fmt>.cfta`), and the first is this call. A call
per segment was estimated at about 35 ms a pass at a thousand systems
against the 0.2 ms the host loop costs; one run is the shape that can
compete, and the next image measured it: one run 4.15 ms against 86.4 ms
for the thousand calls at fp64 maxall, and still not faster than the
host loop (docs/VALIDATION.md, 2026-09-14).

**And `maxall` on the tile.** The same bit says opcode 31 is a REDUCTION
on this tile - the accumulator issuing the elementwise maximum in place
of the add - so `cft_reduce(CFT_MAXALL)` runs as one pass there instead
of `ceil(log2 n)` halvings. The bits are the halving's: 754 maximum is
exactly associative and commutative, flags included, which is the
argument the opcode's own block in `cft.h` makes and the reason a
hardware maxall could be added without a tree contract. A tile without
the bit decodes 31 as elementwise and libcft never sends it there.

## ABI 0.14: the seam of a parcel round (2026-09-15)

Declared first, built by parcels (docs/ROUND2.md). Three fields on
`cft_run_args`, one on `cft_elem_args`, two feature bits and one
sentinel:

    cft_run_args   idx_a, idx_b, idx_c        n uint32 indices each, or NULL
                   idx_a_src, idx_b_src,      the indexed source's length in elements
                   idx_c_src
                   idx_scratch_in             n * n_scratch_in indices, lane-major, or NULL
                   idx_scratch_src            the scratch pool's length in elements
                   lane_mask, lane_mask_bytes (n + 7) / 8 bytes, bit i lane i, or NULL
    cft_elem_args  idx_a, idx_b, idx_c, idx_a_src, idx_b_src, idx_c_src
    CFT_IDX_NONE   0xFFFFFFFF, the index that reads as +0
    CFT_SEQ_FEAT_INDEXED (CAPS2[9]), CFT_SEQ_FEAT_LANE_MASK (CAPS2[10])

**The contract** is docs/SEQUENCER.md revision 6: with a table, element
`i` of a block is `source[idx[i]]`, `CFT_IDX_NONE` reading as +0, and
the run is exactly the dense run over the gathered block; a masked lane
runs nothing and writes nothing, its outputs left as the caller had
them. Both are one line in the software backend, which is the
definition.

**The shape rules are checked first and are final** - a table on a NULL
operand, a table on an operand that is also scalar, a source length of
zero beside a table or a length beside no table, a scratch table on a
program that declares no scratch input, a mask whose byte count is not
`(n + 7) / 8` - each `CFT_ERR_INVALID_ARGUMENT` with a sentence naming
the field. A well-formed field on a tile that does not publish its
feature bit is `CFT_ERR_UNSUPPORTED` with a sentence naming what the
tile lacks. A caller built against 0.14 gets a refusal it can read
rather than a run with a field silently dropped, and every existing call
runs exactly as it did.

**`cft_program_run_ex`'s four tables are built (P1, 2026-09-15).**
Pass `idx_a` and `a` is the SOURCE the table indexes rather than the
run's `n` elements: it may hold any number of them, and `idx_a_src`
states how many. Element `i` of the stream is `a[idx_a[i]]`, and
`CFT_IDX_NONE` is `+0` - the format's positive zero, in a lane that
issues no read for it at all. `idx_scratch_in` is the same for the
scratch block: `n * n_scratch_in` entries, lane-major as the block is,
into the pool passed as `scratch_in`, whose length `idx_scratch_src`
states and whose `scratch_in_bytes` must agree with it. Three things
follow, and each is a refusal rather than a surprise:

* **An index at or past `idx_*_src` is refused BEFORE the run**, on
  every backend, `CFT_ERR_INVALID_ARGUMENT` naming the table, the
  entry and the value. A device must never read past a buffer for a
  caller, and a bound checked on the host is one every backend
  inherits without any of them having to agree on what a bad index
  would have computed.
* **A device that does not publish `CFT_SEQ_FEAT_INDEXED` is refused
  by name.** Ask `cft_get_caps` first. The software backend always
  carries it; a tile carries it from CAPS2[9]; a REMOTE handle
  publishes what its server's HELLO publishes and gathers on the
  client before the frame (P2), so the protocol has no field for a
  table and needs none.
* **An identity table is bit-identical to the dense run**, by
  construction and not by luck: the run is defined as the dense run
  over the gathered block, so there is no new rounding rule and
  nothing new for the model to define.

**`cft_run_ex`'s three tables are built (P2, 2026-09-15).** They mean
on an elementwise operand exactly what P1's mean on a stream - `a` is
the SOURCE, `idx_a_src` says how long it is, element `i` is
`a[idx_a[i]]` and `CFT_IDX_NONE` is `+0` - and the answer is the dense
`cft_run` over the gathered operands, every bit and every flag. The
shape rules above are unchanged, the bound is checked the same way and
on every backend, and three more rules are this call's:

* **A table on an operand the OPCODE does not read is refused by
  name** (`CFT_ERR_INVALID_ARGUMENT`). `cft_run(CFT_ADD, a, b, c)`
  ignores `b`, because ADD reads `a` and `c`; `idx_b` on an ADD is not
  ignored in the same way, because a table is a buffer you built for a
  fetch this call would then not make. Give the table to the operand
  the opcode reads, or pass the opcode whose operand it is. An
  UNASSIGNED opcode reads nothing at all, so every table on one is
  refused: its result is the canonical quiet NaN whatever any operand
  holds.
* **With a table, `d` may not overlap ANY operand.** Dense, `d` may
  alias `a`, `b` or `c` and still does: the run loads element `i`
  before it stores element `i`, so the two never disagree. Through a
  table lane `i` reads `source[idx[i]]`, which is any element of the
  source - read after write - and the dense operands beside it are
  refused for a second reason: a table makes the run a PROGRAM on a
  device, and a program's deposit window is a separate buffer role
  with its own write discipline, so `d` overlapping an operand would
  mean something different on each backend. Refused on every backend
  rather than only where it bites, and refused before a single index is
  read - it is checked behind every argument rule the dense run has,
  so an `n` the dense path rejects is rejected the same way here. The
  rule looks at all three operand pointers and not only the ones the
  opcode reads, so `d` overlapping `b` on an `ADD` is refused as well:
  over-broad by a pointer the run would never have fetched, which is
  the direction to be wrong in. A caller who wants an in-place update
  runs into their own buffer and copies.
* **A SCALAR operand beside an indexed one is legal and works.**
  `scalar_mask` and a table on the SAME operand remain
  `CFT_ERR_INVALID_ARGUMENT` (a stride of zero and a table are two
  answers to one question); on different operands they compose. On a
  tile the scalar becomes one of the composed program's own
  CONSTANTS - zero bytes a lane, no stride-0 stream needed - and the
  streams pack down past it.

**How it runs, per backend**, which is a performance statement and not
a contract one - the bits are the same on all three. On an XRT device
the library composes the run as a three-instruction program over P1's
mechanism (`op r3, <streams>; DEPOSIT r3; HALT`, `max_deposits` 1, one
deposit a lane landing dense in `d`), so the TILE gathers and the
elements the caller did not ask for never cross the bus; a device
without a sequencer, and then a device without CAPS2[9], is refused by
name in that order. A scalar operand on that route needs no
`CFT_SEQ_FEAT_SCALAR`: it becomes one of the composed program's
constants rather than `MODE[18:16]`, so CAPS2[7] gates the DENSE
scalar-mask run and nothing else. On the software backend the operands are gathered
and the dense path runs over them, which is the definition rather than
an approximation of it. On the remote backend the client gathers and
sends a dense `RUN`: the call is portable and the saving is not, which
is what `cft_get_caps` is for and is the same division the scalar
operand shipped with.

**`cft_program_run_ex`'s lane mask is built (P3, 2026-09-15).** Pass
`lane_mask` with `lane_mask_bytes` of exactly `(n + 7) / 8` and bit `i`
is lane `i`: a lane whose bit is SET runs, and a lane whose bit is
clear runs no instruction at all. What that means for the caller's
memory is the whole of it, and it is a promise about bytes rather than
about values:

* **A masked lane's outputs are NOT WRITTEN.** Its deposit slots, its
  deposit count and its scratch-out slots come back holding exactly
  what the caller put there. The normative "+0 in a slot nobody
  deposited into" is about the lanes the run OWNS, and a masked lane is
  not one of them - so a caller can mask a lane precisely in order to
  keep the value already in its slot, and a caller who wants +0 there
  must write it. On a tile that promise is kept in TWO places: the
  tile strobes a masked lane's bytes off, and the library stages the
  caller's deposit window, counts and scratch-out block to the device
  BEFORE a masked launch, because what a staged device copy "keeps" is
  whatever it held when the run began - and until 2026-09-15 it held
  the previous run's output (the card day found every masked lane
  holding exactly the value it would have deposited unmasked; the fix
  is `be1ac1f` and the sentence after it, `host/src/backend_xrt.cpp`).
  A RESIDENT window needs no upload: its device copy is the authority.
* **A masked lane contributes no flag and no status bit.** It cannot
  raise `inexact` any more than it can raise deposit overflow, and a
  run whose every lane is masked completes with nothing written and
  `flags` of zero. `ACTALL` reactivates every lane the CALLER has,
  which a masked lane is not.
* **An all-ones mask is bit-identical to no mask**, by construction:
  the mask is the floor under the active bit that `n_active` already
  was for the padding lanes.
* **A tile that does not publish `CFT_SEQ_FEAT_LANE_MASK` is refused
  by name.** Ask `cft_get_caps` first. The software backend always
  carries it; a tile carries it from CAPS2[10]; the REMOTE route
  carries it by running only the lanes the mask keeps - the server
  never sees a mask, which is why it works against a server of any
  age and why the flags are the kept lanes' and nobody else's. A
  remote handle publishes the bit its server's HELLO carries, so
  against a server without it the bit under-promises: the run is
  never refused there.

The mask is also the one field here that costs the tile a read: the
sequencer fetches a block's bits at block setup, one beat a block at
every format (a beat is 256 lanes' bits), and saves whatever the masked
lanes would have computed. docs/SEQUENCER.md R17 has the cycles.

**What lands with the parcels**, and where this section grew: P1
(the four tables of a program run), P2 (`cft_run_ex`'s three tables,
composed on a tile as a three-instruction program over P1's mechanism,
gathered on the client for the remote backend) and P3 (the mask, with
the tile publishing `CFT_SEQ_FEAT_LANE_MASK` and the remote backend
running only the lanes the mask keeps) are all in, above. The saving is
the tile's and the call is portable, as with the scalar operand: a
caller asks `cft_get_caps` to learn which it has.

## Identity at ABI 0.15: which library, which image (2026-09-28)

A certificate (docs/ROADMAP.md, "Segments, certificates and the audit
tool") records what ran. Until this step nothing in the library could
say it. `cft_abi_version` names which calls exist, and did not move
with the 2026-09-25 round's fixes. `cft_caps.device_version` is the
register map's VERSION, the same for every build of it. And the
xclbin's UUID stayed inside the XRT backend, where two builds can share
one. Two calls, both additive:

    const char *cft_build_id(void);
    cft_status  cft_get_image_id(cft_device *dev, cft_image_id *out);

**`cft_build_id()`: the library.** One line, in exactly one of two forms:

    commit=<40 lowercase hex> tracked=<clean|modified> untracked=<none|present>
    unknown

- `commit` is the full name of the commit checked out when the library
  was compiled (64 hex digits in a SHA-256 repository).
- `tracked` is `modified` when any tracked file differed from it.
- `untracked` is `present` when any file git does not ignore was
  untracked. A new source nobody added compiles in as easily as an
  edited one: the lesson `hw/rebuild-2022.sh` wrote down for
  bitstreams. It holds here twice over, since
  `bindings/arduino/sync.py` vendors every file in `host/src` and
  `host/include`, tracked or not.

Only `tracked=clean untracked=none` says "this library IS that commit".
Any other id says the build corresponds to no commit and cannot be
reproduced from one. It does not tell two such builds apart: two trees
modified differently at one commit carry the same id. It names the
source, not the compiler, the flags or the build profile.

The id is `unknown`, whole, wherever it was not measured.
`host/Makefile`'s own rule for `src/build_id.o` and `.lo` is the one
build that computes it:
- every other build of that file compiles `unknown`: the Arduino
  library's vendored copy, anything compiled by hand, and two of
  `host/Makefile`'s own targets, `profiles-check` and the fuzz
  harnesses, which compile the sources without the id. (The WebAssembly
  module compiles it too, and exports no call that reaches it: there it
  answers nothing at all.)
- the rule itself says `unknown` with no repository (a source tarball,
  a copy), with no git, and with a directory above `host/` that is not
  the top of its repository: a copy vendored inside another project,
  whose commit is not this tree's;
- and it says `unknown` when any git call answers with an error or a
  warning. git says "could not open directory" with exit 0 about a
  directory whose untracked files it then leaves out of its answer, so a
  warning means a count nobody can vouch for.

Never a guess, and never partly known. The commit is that of the
repository the tree is in, whichever it is: a copy of this tree
committed at the top of another project's repository carries that
project's commit - a true name for the source it was built from, and
not a commit of this project's.

**git's stderr is kept inside the generator's own shell** (2026-09-28).
The first version wrote git status's stderr to
`${TMPDIR:-/tmp}/gen_build_id.<pid>.err`. On the Windows desktop that
was blind under make: MSYS2's make hands a recipe no TMPDIR, the shell
running the generator (make's `/bin/sh`, MSYS2's) wrote the file into
its `/tmp`, `C:/msys64/tmp`, and the `cat` and `rm` it found on PATH -
Git for Windows' - looked in theirs. A warning was never read; the id
came out whole where it had to be `unknown`, `make test` passed it, and
one empty file leaked per build (verifier-C3 found it; 143 were removed,
the last 16 of them left by the runs that reproduced it and watched its
gate fail). Now git's stdout, stderr and status are taken apart with
the shell's own redirections and parameter expansions, and no second
runtime can look somewhere else.

**How it is made.** `host/tools/gen_build_id.sh` asks git on every make
that builds the library or anything linking it: the header's only
prerequisite is phony. It rewrites the header
`src/build_id.c` includes only when the id changes. make re-reads the
header's time after the recipe, so an unchanged tree rebuilds nothing.
A changed one recompiles that one file, re-archives `libcft.a` and
relinks what links it.
- The header is `host/gen/cft_build_id.h`, outside `host/src` and
  `host/include`. `sync.py` vendors both whole, so a generated file in
  either would fail `sync.py --check` on every commit.
- `.gitignore` ignores it. The id counts untracked files, so a header
  git could see would mark the next build dirty.
- Only `src/build_id.o` and `.lo` are handed it (`-DCFT_BUILD_ID_H`).
  Every other build of that file compiles the `unknown` it holds.
- `make -C host print-build-id` prints the tree's id as of now, and
  writes nothing.

**A static test binary carries the id it was linked with.** The id is
compiled in. A program that links `libcft.a` - every test binary in
`host/` does - carries the id of the archive it was linked against,
which is exactly the library code inside it. A binary not relinked
after the library was rebuilt runs the OLD library and reports the OLD
id. That is the stale test binary CLAUDE.md warns of ("`make -C host
all` does not build the test executables"), made visible:
- api-test prints its id first;
- `make -C host test` hands api-test the tree's id in
  `CFT_EXPECT_BUILD_ID`, and api-test fails if the two differ;
- device-test prints its id first too, and `device-test --build-id`
  prints it and exits. That is how `hw/card-identity.sh` holds a card
  run's binary to the tree before trusting it.

Through a remote handle the id is still the CLIENT's library: HELLO
does not carry the server's.

**`cft_get_image_id()`: the device.** A struct with the size handshake
`cft_caps` uses: zero it, set `struct_size`, call. On return
`struct_size` is how many bytes were filled.

    sha256[32]    SHA-256 over the exact bytes of the xclbin the backend loaded
    image_bytes   how many
    version       VERSION (0x48), as cft_caps.device_version
    n_caps        1 below VERSION 0x800 (CAPS alone), 2 from it (CAPS, CAPS2)
    caps[4]       CAPS (0x4C) and CAPS2 (0x6C), RAW; zero past n_caps

- **The digest is over what was LOADED.** `cft_open` reads the file
  once, hashes those bytes, and builds the `xrt::xclbin` it loads from
  the same bytes. So the digest cannot be of a file replaced after the
  load, and the compute-unit listing reads that object instead of the
  file a second time. It is not the xclbin's UUID, which two builds can
  share. Compare it with `sha256sum` of the file, as the card leg does.
- **The raw words carry every bit**, CAPS[15:8]'s opcode groups
  included, which no `cft_caps` field holds. Every opened tile's words
  are read at open and held equal to tile 0's, the ones the library
  decodes.

**Refused BY NAME where there is no image to name**, never answered
with a digest of zeros that reads as one. The refusal is
`CFT_ERR_UNSUPPORTED`, a sentence in `cft_last_error()`, `struct_size`
set to 0, and nothing else written.

* **The software backend** has no bitstream to hash and no CAPS
  register to read. What determines its bits is the library, whose
  identity is `cft_build_id()`, and the sentence says so.
* **A remote handle** cannot know its server's image. HELLO carries the
  server's DECODED device fields, the ones `cft_get_caps` reports. It
  carries no xclbin digest, no raw CAPS words and no server build
  (docs/REMOTE.md). A certificate made through one records the server's
  `cft_caps`, the client's `cft_build_id()`, and the server's image and
  build as not known.
* **An XRT image whose tiles publish different CAPS words** - a mixed
  layout (docs/LAYOUTS.md) - has no single set of words to name. The
  sentence names the tile and both words. The open itself is unchanged:
  this library has always decoded tile 0's CAPS for every tile, and
  whether a mixed image should open at all is not this call's question.
* **An XRT image one of whose tiles' CAPS could not be read at open**
  has no words to name for that tile. The sentence names the tile, and
  says so when the failure was planted by
  `CFT_XRT_CAPS=plant-unreadable`.

A NULL `dev` or `out`, or a `struct_size` below `sizeof(size_t)`, is
`CFT_ERR_INVALID_ARGUMENT` first, on every backend. The answer comes
from what `cft_open` recorded. So it reaches no device, and it answers
on a handle a failed run has poisoned: the image is still the one
loaded.

**The ABI version.** Both calls are additive: code written against 0.14
gets the same bits from the same calls. `CFT_ABI_VERSION_MINOR` moved
to 15 for them at the merge (2026-09-28). The integrator bumped it
together with the WebAssembly module's rebuild, as every step's is:
`verify.mjs` holds the committed page's `cftw_abi_version()` to the
macro, so a bump without the rebuild fails the `wasm` stage. A caller
that needs either call asks for 0.15.

**How it is held.**

* **api-test.**
  - The id's grammar, exactly. The check's own fourteen controls run
    first: four good ids and ten near-misses, among them a short
    commit, `tracked=dirty` and a trailing space.
  - The id printed. Under `make test`, the id equal to the tree's.
  - The software backend's refusal - status, sentence, `struct_size` 0
    and no other byte written - after the argument refusals.
* **`make -C host buildidtest`**, run by `make test`. The Makefile, the
  generator, `src/build_id.c`, `cft.h` and `.gitignore` are copied into
  scratch repositories and built there with make's own recipe, and both
  objects are linked into a program that prints the id. Twenty-nine
  checks:
  - a clean commit, then the same tree again (nothing rewritten or
    recompiled), and the build's own output ignored;
  - a tracked edit (the header rewritten, both objects recompiled), the
    edit reverted, an untracked source, both at once, a new commit;
  - a git whose status warns "could not open directory" and exits 0:
    `unknown` from the header and from `print-build-id`, with git's own
    words in the header's reason. It is red on the Windows desktop
    against the generator as first committed (e598b8f, 2026-09-28), the
    one that lost stderr;
  - a git whose status fails and says nothing;
  - a warning on either rev-parse call, exit 0: `unknown`, with git's
    words in the reason. Without this step, the two calls taken out of
    `git_run` with their stderr thrown away passed every other step, on
    both hosts (verifier-C3); with it that plant is red on both;
  - a linked worktree at one commit beside the main worktree at
    another: its own commit and its own status;
  - no repository, a copy inside another repository, and no git.
* **device-test**, every run and every mode: the software handle's
  refusal, and the handle under test answering for what it is.
  - Through a loopback server (verify/run.sh's `remote` stage), that is
    the remote refusal.
  - On an xclbin, the digest is held to device-test's own SHA-256 of
    the file, `image_bytes` to its length, VERSION to `cft_get_caps`
    and `n_caps` to VERSION. The raw words must decode to the handle's
    format mask, opcode groups (`cft_supports`, one opcode a group),
    feature nibbles and scratch depth.
  - A refusal the library gives by design - tiles that publish
    different words, or a tile whose words could not be read at open -
    FAILS this leg, in every mode, unless the run was told to expect
    it: `--expect-refusal mixed` or `--expect-refusal unreadable`, for
    an image that genuinely is so (a mixed layout, docs/LAYOUTS.md).
    Expected, it is held to its sentence and `struct_size` 0, and the
    digest and words are NOT TESTED, by name; an expectation the image
    does not meet fails too. (4d5d8e4 passed any such refusal, and
    verifier-C3 showed a real read failure, a comparison that refuses
    everything and a tile read from CAPS2 all going through; each is
    red since.)
  - `device-test <image> -i` runs that leg alone, and on an xclbin, on
    handles of its own opened before the handle under test, it also
    holds `CFT_XRT_CAPS` from both sides:
    - five malformed values (`plant-diff`, `PLANT-DIFFER`, a trailing
      space, `1`, `yes`), each refused by name at open, before anything
      is loaded; until 2026-09-28 each was quietly read as no plant;
    - both refusals planted (`plant-differ` gives tile 1 a word one bit
      off tile 0's, `plant-unreadable` makes its read throw), each by
      its own sentence, and each sentence naming the plant, so a plant
      set by accident cannot tell anyone their image is mixed. The
      plant acts on the backend's comparison, so a backend that stopped
      comparing, or named the wrong failure, fails. It needs two tiles;
      with one it is NOT TESTED, by name;
    - each planted handle's decode - every `cft_caps` field but
      `struct_size` and `abi_version`, and
      `cft_supports` for one opcode of each of the seven groups at every
      format - held equal to the unplanted handle under test: a plant
      changes the identity and nothing the library computes with.
  - A `CFT_XRT_CAPS` set from outside device-test reaches the handle
    under test: that is how a CAPS read failure at open is imitated
    from outside, and the leg must fail it.
* **`sync.py --check`**, with a built tree: 33 vendored files, the new
  `src/build_id.c` among them, and the generated header in none.
* **On the card**: `hw/card-identity.sh`, for whoever holds the card,
  with its own negative controls (docs/CARDDAY.md, "Owed to the next
  card day (added 2026-09-28)"). Measured so far:
  - in hw_emu on the 0907 quad image (XRT 2.14): `device-test -i` gave
    the digest `sha256sum` and the image's manifest give, the four
    tiles' CAPS equal, 15 checks; with the hash file planted, its
    digest check FAILED by name;
  - on the U50 at 09:59 on 2026-09-28 (XRT 2.19, both round-2 images,
    at 082400d): 16 of 16, the quick matrix 2,456 of 2,456 after the
    new load path, and both negative controls red by name. The records
    are `Data/runs/2026-09-28-cert-round/card-p2/`, which is not
    tracked;
  - the planted refusals came after that card run, and were paid by
    the next, at 11:26 the same day at 4d5d8e4: 17 of 17, the quad image
    refusing both by name on its four tiles, and the single image, with
    one tile, NOT TESTED by name (`card-p2b/`, beside `card-p2/`);
  - the unexpected-refusal rule, `--expect-refusal`, the malformed
    values and the planted handles' decode came after both card runs.
    They ran in hw_emu on the 0907 quad image, green, and each of their
    plants red there; on the card they were paid at 14:13 the same day,
    at 45898df: 23 of 23 (`card-p2c/`).
* **Held by reading alone**: that the file is read ONCE, so the bytes
  hashed are the bytes loaded. A second read that returned other bytes
  would pass every gate here; verifier-C3 showed it on a mock of XRT,
  and no cheap instrument can see a read that XRT would make itself.

## A software handle at a tile's depth: `cft_open_ex` (revision 7, 2026-09-29)

Revision 7 made the tile's program limits a build's parameters
(docs/SEQUENCER.md, "Revision 7, the program limits per build"): the
U50's revision-7 images hold 1,024 deposit slots a lane, 32,768
instructions and 2,048 scratch slots, the round-2 images and the
open-core builds 64, 16,384 and 256. Two of the three need nothing here:
`max_deposits` and `max_insns` are capacities, read from CAPS as they
always were, and a program that fits gets the same answers anywhere.
The scratch depth is not only a capacity - a non-strict `STX`/`LDX`
reduces its index modulo it - so a software handle has to be able to
stand for a deeper tile, and a comparison against one has to be able to
ask for that:

    typedef struct cft_open_args {
        size_t      struct_size;     /* in: sizeof(cft_open_args) */
        const char *artifact;        /* as cft_open's: NULL, a path, cft:// */
        int         index;           /* as cft_open's */
        uint32_t    scratch_depth;   /* 0, or a software handle's depth */
    } cft_open_args;

    cft_status cft_open_ex(const cft_open_args *args, cft_device **out);

- `scratch_depth` 0 is `cft_open` exactly. Otherwise, on the SOFTWARE
  backend only, the handle has that many scratch slots a lane: a power
  of two in 1..32,768, the most CAPS2[3:0] can publish. It publishes the
  depth in `cft_caps.max_scratch` and holds every program to it - a
  static slot or a scratch-I/O count past it is refused at load, by
  name, as on any backend - and its executor reduces a non-strict index
  modulo it and reports a strict one past it, which is what a tile of
  that depth computes.
- A plain `cft_open(NULL, ...)` is 256, so every result a software
  handle has ever given is the one it still gives.
- Refused, each with a sentence: a `struct_size` other than this
  library's (`CFT_ERR_INVALID_ARGUMENT`, as for every input struct); a
  depth that is not a power of two in range (`CFT_ERR_INVALID_ARGUMENT`);
  a non-zero depth with an xclbin or a `cft://` artifact
  (`CFT_ERR_UNSUPPORTED` - a device's depth is its image's, and a remote
  handle's its server's); and a depth in a `-DCFT_NO_PROGRAM` build
  (`CFT_ERR_UNSUPPORTED`), which has no scratch.
- Memory: a run of a program that uses the scratch holds a lane block of
  it, 64 lanes x depth x 260 bytes - 4.3 MB at 256, 34 MB at 2,048, 545
  MB at 32,768 - and clears per block only the slots the program can
  reach.

What takes it:
- `device-test` opens its software reference at the DEVICE's
  `max_scratch`, so a 2,048-slot tile is compared against a 2,048-slot
  reference; `--scratch-depth N` opens the software device under test
  ("sw") at N, which is how the whole matrix runs at the U50's depth
  without a card. Its sequencer leg walks a program 300 slots deep,
  plain and strict, and where the device is deeper than 256 holds the
  reference to having been deeper too: a plain 256-slot handle must
  compute another sum and report the strict walk past slot 255. And it
  runs a scratch block as deep as the device on the device itself -
  300 slots in and out, in alone and out alone, and the whole depth both
  ways - held to its own bytes rather than to the reference, with one
  slot past the depth refused by name.

The block leg exists because the loader had a defect this section's
first version did not see (verifier-R5, 2026-09-29): a test of the
library's own 256-slot ceiling on a scratch block ran whatever depth
the device published, so every handle - software at 2,048, the U50's
revision-7 tile, a `cft://` client - refused a block of 257 to 2,048
slots as `CFT_ERR_INVALID_ARGUMENT`, with no sentence. A block is now
held to the handle's own `max_scratch` and nothing else; the library's
ceiling applies only where a device published no depth, and says so.
- `positive-run --scratch-depth N` makes a plate for a deeper tile on
  the software backend; it prints a `scratch-depth` line only when
  asked, so every other plate prints what it always did.

Not built, and named: `cft-serve` has no flag to serve a deeper software
device, so a remote handle to a software server is 256; `cft-segrun`
opens the software backend plainly, so a certificate made on software is
made at 256 (its `device-caps` reads `none`, and the audit re-runs it
at 256); the WebAssembly module exports no `cft_open_ex`.

**The ABI version.** An additive entry point and struct:
`CFT_ABI_VERSION_MINOR` moved to 16 for them at the merge
(2026-09-29), with revision 8's two feature bits and the WebAssembly
module's rebuild, as every step's is (docs/COMPATIBILITY.md, "ABI
0.16"). A caller that needs `cft_open_ex` asks for 0.16.

## Per-lane flags and flag control at ABI 0.17 (revision 8's R23 and R24, 2026-10-02)

Revision 8 (docs/SEQUENCER.md) adds two things a program run reports,
built golden-first: the model defines them, the software backend
computes them, and a tile on a card carries both since rev8a, revision
8's first hardware image (2026-10-06, docs/VALIDATION.md). The step-6
round's R8 built them, at Logan's choices "Flag control in rev 8
(Recommended)" and "Per-lane flags (R23)".

    cft_run_args   lane_flags, lane_flags_bytes   n bytes, byte i lane i, or NULL and 0
    CFT_SEQ_FEAT_LANE_FLAGS   (1u << 17)   CAPS2[13]: the block
    CFT_SEQ_FEAT_FLAG_CONTROL (1u << 18)   CAPS2[14]: quiet, endquiet, raise
    CFT_STATUS_MARKED         (1u << 6)    STATUS[6], a run's mark
    CFT_LANE_DEPOSIT_OVERFLOW (1u << 5)    a lane's byte, bit 5
    CFT_LANE_SCRATCH_RANGE    (1u << 6)    a lane's byte, bit 6
    CFT_LANE_MARKED           (1u << 7)    a lane's byte, bit 7

**The block (R23).** Pass `lane_flags` with `lane_flags_bytes` of
exactly `n`, and byte `i` is lane `i`'s:

| bit | meaning |
|---|---|
| [4:0] | the five IEEE flags, in FLAGS's order, as this lane raised them outside every quiet region |
| [5] | this lane's deposit overflowed, its share of STATUS[4] |
| [6] | this lane's strict access fell past the depth, its share of STATUS[5] |
| [7] | a `raise` marked this lane, its share of STATUS[6] |

Over the lanes the run owns - every lane below `n`, and of those the ones
a mask keeps - the OR of the bytes' [4:0] is the run's FLAGS, of their
[6:5] STATUS[5:4], and of their [7] STATUS[6]. A masked lane's byte is
NOT written, as its count is not: the caller keeps what it put there. A
lane SETACT dropped is the caller's, and its byte holds what it raised
while it was active. Each byte is sticky within the run and starts it at
zero. A run that does not ask writes nothing and costs nothing.

**Its refusals, by name and before the run:** a `lane_flags_bytes` with
no `lane_flags`, and a buffer whose count is not `n` - a mask's
`(n + 7) / 8` is the count a caller who sized one by the other would
pass - are `CFT_ERR_INVALID_ARGUMENT`. A device that does not publish
`CFT_SEQ_FEAT_LANE_FLAGS` is `CFT_ERR_UNSUPPORTED`, with a sentence
naming the bit. The software backend publishes it, and so does rev8a,
revision 8's first hardware image (2026-10-06); no revision-7 tile does. A
remote handle publishes its server's bit and refuses the block where its
server lacks it: unlike the mask, which a client compacts away, the
block can only be made where the run is. `cft_run_args` grows, so a
caller built against 0.16 is refused at its old `struct_size`, as every
input struct's caller is.

**Flag control (R24).** Three control codes a program may use wherever
the device publishes `CFT_SEQ_FEAT_FLAG_CONTROL`: `quiet` (12) opens a
region in which no instruction's IEEE flags reach FLAGS or a lane's
byte, `endquiet` (13) closes the innermost, and `raise rA` (14) ORs
`rA[4:0]` into both outside a region and marks the lane where `rA[7]`
is set, anywhere. A region never silences STATUS[4], STATUS[5] or a
mark. `cft_program_load` refuses, by name: a region closed out of turn
with a loop, a fifth nested region, a HALT inside one or a program that
ends with one open, and any field the three do not read
(`CFT_ERR_INVALID_ARGUMENT`); and an image holding any of the three on a
device without the bit, naming the instruction and the bit
(`CFT_ERR_UNSUPPORTED`) - a tile decodes the codes as HALT. Code 15 is
the first unknown control code now.

**What a run's STATUS says.** A run with any lane marked sets
`CFT_STATUS_MARKED`, whether or not it asked for the block. Every path
from a backend to its caller carries the whole word: the software
backend, `device.c`, the remote client and server, and the XRT backend,
whose report mask passes bit 6 since 2026-10-02. `cft-segrun` and
`cft-orbits` write the word whole into a certificate's segment lines,
and `cft-audit` re-derives it, bit 6 with the rest.

**The software handle's word.** `seq_features` is 0x7ff1f, where it was
0x1ff1f at 0.16: every bit `cft.h` defines.

**The remote protocol.** `PROG_RUN_EX`'s third payload word is `want`:
bit 0 asks for the counts, as `want_counts` did before 0.17, and bit 1
for the block, whose `n` bytes follow the scratch-out block in the
response. A server refuses any other bit by name; `PROG_RUN` and
`PROG_RUN_BANK` take bit 0 only. A run that asks for the block travels
as `PROG_RUN_EX` whatever its image's flags; a run that does not travels
as it did, so a server's counts of every earlier call are unchanged.

**Who takes it.** `cft-segrun` asks for the block when it writes
version 2, with `--lane-flags` and wherever its image needs flag
control (parcel CV2CW); a version-1 certificate has no line for it
(docs/CERTIFICATES.md), and a marked run there is certified as its
STATUS says. `cft-audit` asks for it since version 2's C half (parcel
CV2CA, 2026-10-02), in each re-run of a version-2 run that says
`lane-flags yes`, and holds it to the segment line's hash; its re-runs of
version 1 ask for none. The WebAssembly module's calls ask for no block;
the module is rebuilt at 0.17 at the merge, as every step's is.

**The ABI version.** An additive pair of fields and three bits:
`CFT_ABI_VERSION_MINOR` moved to 17 for them (2026-10-02). A caller that
needs the block or flag control asks for 0.17, and then asks
`cft_get_caps` whether the device has them.

## A revision-8 tile's map: VERSION 0xB00 (revision 8's seam, 2026-10-02)

Revision 8's RTL (docs/ROADMAP.md, "Revision 8") begins with a seam:
the registers and ports every item needs, every new bit zero. The tile's
side is docs/ARCHITECTURE.md's map - LFLAGS_PTR at 0xB0 as kernel
argument 17, MODE[24] refused where CAPS2[13] is clear, STATUS[6], and
CAPS2 widened to carry [14:11] and [20:16] - and VERSION moves from 0xA00
to 0xB00 for the register. This is libcft's side. No ABI step: ABI
0.17's fields and bits are every one it needs.

- **Open.** libcft accepts 0xB00 beside every older version.
- **The decode** (host/src/caps_decode.h, which the XRT backend calls
  and `api-test` holds on any machine): CAPS2[11] to [14] land on
  `seq_features` bits 15 to 18 - `CFT_SEQ_FEAT_AUGADD`,
  `CFT_SEQ_FEAT_SCRATCH_STEP`, `CFT_SEQ_FEAT_LANE_FLAGS` and
  `CFT_SEQ_FEAT_FLAG_CONTROL` - and CAPS2[20:16], where it is not zero,
  sets `max_insns` to two to its power: a five-bit log2 of a streamed
  instruction capacity, zero meaning CAPS[23:20] is the capacity. Both
  only from 0xB00: a word below it claiming either is not believed.
- **What a seam tile reports.** At the U50's capacities it reads CAPS
  0x19faffff and CAPS2 0x000007fb, revision 7's words, so `seq_features`
  is 0x7f1f and `max_insns` 32,768, as on revision 7. Every revision-8
  form is refused there by name as on revision 7: an image holding
  augadd, augerr, a stepped STX or LDX, quiet, endquiet or raise at
  `cft_program_load`, naming the instruction and the bit, and a run
  asking for the lane-flags block at `cft_program_run_ex`, naming
  `CFT_SEQ_FEAT_LANE_FLAGS`.
- **A tile with revision 8's fetch** (rtl/cft_ifetch.sv, wired 2026-10-05)
  reports CAPS2[20:16] 24 at the U50's capacities - its whole word below - so
  `max_insns` 2^24, and CAPS unchanged at 0x19faffff (CAPS[23:20] 15, the
  most it says). A program past its 4,096-word store streams from the
  image buffer during the run: **the image buffer is read throughout the
  run, not only at its start, so it must not change between start and
  done.** libcft already stages it before the start and waits for done.
- **What a revision-8 U50 tile reports** (the plan's words, computed
  from rtl/cft_krnl.sv's assembly): CAPS2 0x00187ffb at 2,048 scratch
  slots, so `seq_features` 0x7ff1f - the software handle's word at 0.17,
  which `api-test` holds equal to it - and `max_insns` 2^24; 0x77f1f
  without R21. CAPS2[3:0] is log2 of the build's depth, so rev8a, the
  first hardware image, a single at 4,096 slots, read CAPS2 0x00187ffc
  on the card (device-test -i, 2026-10-06), with `seq_features`
  0x7ff1f, `max_insns` 16,777,216 and `max_scratch` 4,096.
- **Argument 17.** Every program launch on a 0xB00 tile passes all
  eighteen arguments. At the seam the eighteenth was a one-beat buffer
  bound and never asked for; since the lane-flags item (below, 2026-10-05)
  it is the run's block where the run asks for one on a tile publishing
  CAPS2[13], and that one-beat stand-in otherwise. Elementwise runs and
  reductions pass what they passed, and argument 17 goes out as zero
  there, which the tile never reads without MODE[24].
- **An older libcft and a 0xB00 tile.** A library built before this map
  refuses such a tile at `cft_open`, by name: `CFT_ERR_UNSUPPORTED`,
  "hardware contract 0x00000b00 is not one this library knows (...) - the
  register map may differ", before it reads CAPS2. It refuses rather than
  misreads, as at every VERSION step before. That corrects the streaming
  study's compatibility table (docs/studies/R8S-streaming.md, section 6),
  whose first row - a revision-7 host on a streaming tile reads 32,768
  and runs - assumed no VERSION step; R23's register moves it, and no
  host built on libcft before this map opens a revision-8 tile. (The
  resident probe, host/tools/cft_resident.cpp, drives XRT itself and
  reads only STATUS and FLAGS, so it would run its elementwise passes,
  which revision 8 leaves unchanged.)

## The lane-flags block on XRT (revision 8's lane-flags item, 2026-10-05)

R23's block (ABI 0.17, above) on a tile, the host's side of revision 8's
round 2 (docs/ROADMAP.md, "Revision 8", part 5, item E). The tile's side
is SEQUENCER.md's R23 and the plan: MODE[24] asks; the tile keeps a byte
a lane, 128 slots at every format, and drains it after the counts, 32
lanes a beat, lane j's byte at byte j of LFLAGS_PTR's buffer - so a
block of 16 fp256 lanes starts on a 16-byte boundary and goes as half a
beat with byte strobes - strobed by the caller's mask as the counts are.
No ABI step: 0.17 has every field.

**A run that asks** (`lane_flags` non-NULL), on an XRT device:
- `device.c` holds it to `CFT_SEQ_FEAT_LANE_FLAGS` first, as before and
  in the same words: a device without the bit - every tile before
  revision 8's, and a 0xB00 map with CAPS2[13] clear, the seam's - is
  `CFT_ERR_UNSUPPORTED`, naming the bit, before any run.
- On a tile that publishes it, the XRT backend sets MODE[24] on every
  tile of the run and binds, as argument 17, a buffer on the tile's D
  master the size of its slice's lanes, a byte each, beat-rounded - never
  the caller's own memory, for the counts' reason: a byte a lane is
  never worth a device copy. Each tile's block lands at its slice's first
  lane in the caller's buffer, as the counts do, across any cut of the
  run's lanes over tiles: `host/src/lane_cut.h`'s window, `[first, first
  + lanes)`. Nothing is merged; FLAGS and STATUS stay the OR over tiles.
- Under a lane mask the caller's bytes are staged into the tile's buffer
  first: the tile strobes a masked lane off, so the bytes it leaves are
  the caller's, as R17 says. With no mask nothing goes up, since every
  lane below a tile's N is written.
- A resident buffer the block lands in (one carved from `cft_alloc`) is
  told so on both sides of the run, as for the counts: its copies over
  the block brought home and staled before, staled again after.
- A tile that publishes CAPS2[13] and still refuses MODE[24] (STATUS[3])
  disagrees with its own CAPS2; the refusal's sentence names MODE[24]
  beside the image and precision causes it always named.

**A run that does not ask** binds the one-beat stand-in, with MODE[24]
clear, so every program launch on 0xB00 still passes eighteen arguments
(0x900's lesson). **A map below 0xB00** has no LFLAGS_PTR, and a block
meant for one is refused in `device.c`, before the backend, by name, for
CFT_SEQ_FEAT_LANE_FLAGS: `caps_decode.h` believes CAPS2[13] only from
0xB00, so the feature is never set below it, whatever CAPS2 says
(api-test holds that: an 0xA00 map claiming revision 8's bits decodes
without them). The backend's own refusal, "this bitstream's contract is
0x..., which has no LFLAGS_PTR - the per-lane flags block arrived at
0x00000b00", the same second line every pointer since 0x700 has, stands
behind that and is not reached through the library's entry points (READ,
2026-10-21: the decode and the backend's `D.version` are the one VERSION
word, read at open). `CFT_XRT_TRACE` prints argument 17 as the tile holds
it beside the buffer bound, and patterns the block's last beat past each
tile's N with 0xCC before the run and reads it back after, the WSTRB test
the counts have had since 2026-09-15.

**How it is held, and what is not yet:**
- `api-test`: the window over 4,000 random runs of both planners, the
  block in half of them, covered exactly once lane for lane; and a
  negative control that copies every tile's block to the caller's lane 0
  - right on a single tile, wrong across a cut - caught (1,741 of 4,000,
  measured 2026-10-05).
- `device-test`'s lane-flags leg, on any device that publishes the bit,
  against the software backend: under a mask with holes and with none;
  the flag-control image's identities, its quiet region and control; and
  an image whose lanes overflow their deposit slot and make a strict
  access past the depth, so that [5] and [6] are each set in some lanes
  and clear in others. The capacity legs add a page of the block a tile
  (4,096 lanes) and one beat past it, with and without a mask. Run on the
  software backend and through a loopback `cft-serve` (2026-10-05); two
  plants in the software executor - a masked lane's byte written, [5]
  dropped - each fail it by name.
- `host/tests/seq_check.py --device <image>` runs the eight corpora
  through the device's handle against the model, at the device's scratch
  depth; its flag-control corpus asks for the block on every run, so on a
  revision-8 tile it holds the tile's bytes to `seq.run`'s, lane by lane
  - device-test holds them to the software backend's. A program needing a
  bit the device does not publish is held refused by name instead: on a
  revision-7 card, the revision-8 and flag-control corpora and, from the
  eighth corpus (M1's routines, parcel MP, 2026-10-14), its compiled
  programs and its runs that ask for the block; on the quad without R21,
  the augmented-addition programs. Measured on the software
  backend, through a loopback `cft-serve`, at `sw:2048` and `sw:4096`,
  and through a proxy that showed the client a revision-7 tile's word
  (0x7f1f) and the quad's (0x77f1f) while the server computed (2026-10-05,
  parcel E's ledger).
- The XRT backend compiles with `XRT=1` against XRT 2.14 in cft2204 with
  no warning, as at 6fe4a4a. Under hw_emu (probe E, 2026-10-05) it read
  the single's words and carried a run's block for two segments, equal
  byte for byte to the software backend's; device-test's revision-8 legs
  did not finish there. On the card, on rev8a, revision 8's first
  hardware image (2026-10-06), they ran and passed - the lane-flags legs
  at every format, device == software - and card-segrun's leg (h) wrote
  the block, byte for byte the software backend's (docs/VALIDATION.md).
  The backend compiles there against XRT 2.19.194, the build's only
  warnings the two known ones in `cft_resident.cpp`.

## The definition the library implements (certificate version 2, 2026-10-02)

A version-2 certificate names the definition its bits are claimed under,
on its `profile` and `language` lines (docs/CERTIFICATES.md, "The
definition"), and an auditor compares them with its own. `cft.h` states
the library's, in one block below `cft_abi_version`:

    CFT_PROFILE_MAJOR   3    the conformance profile (CONFORMANCE.md,
    CFT_PROFILE_MINOR   1    "Versioning"): python/cft_golden/profile.py
    CFT_LANGUAGE_MAJOR  1    the language's version: python/cft_golden/
    CFT_LANGUAGE_MINOR  4    lang/version.py (1.4 since 2026-11-24)

- **Integers, not strings.** A version is spelt `2`, or `2.1` once a
  minor step is taken (cert2.version_text). A definition covers a
  certificate's when each major is equal and each minor at least the
  certificate's; the language is compared only where a run names a
  source, and `unknown` is never covered.
- **Who reads them.** `cft-audit` compares them with every version-2
  certificate's, and where they do not cover it, a re-derivation that
  fails is refused `definition-differs` (exit 78), the auditor's own
  limit, exactly where the golden auditor refuses it. `cft-segrun` writes
  them on a version-2 certificate's two lines.
- **The language's is the golden model's.** The library evaluates no
  language; `CFT_LANGUAGE_*` is the version the golden model of this tree
  states, which the C tools are held to.
- **Held equal** to the two Python files by `host/tests/audit_check.py`'s
  first section, in the `audit` stage (the lead's names and choice,
  2026-10-02, with parcel CV2CA). A step of either file without the macro
  fails it by name.
- **Not the ABI version.** `CFT_ABI_VERSION` versions the calls; these
  version the bits and the sources. Adding them changed no call, so the
  ABI did not move for them. Nor did it for profile 3 (2026-10-05, the
  macro from 2 to 3): `cft_exp2` at its tie under roundTiesToAway now
  returns what its definition, correctly rounded, always said, and no
  call gained or lost a meaning (docs/COMPATIBILITY.md). Nor for profile
  3.1 (2026-10-13, the minor from 0 to 1): 3,500 cases joined the
  transcendental vector sets, no library code changed, and no call
  changed at all.

## Certificate version 2's device lines at ABI 0.18 (2026-10-02)

Certificate format version 2 records four facts about the device beside
its image (docs/CERTIFICATES.md, "Provenance"): `device-platform`,
`device-xrt`, `device-clock` and `device-serial`. They come from the
library's image identity, which grows by them at this step, built with
the writer's half of version 2's C half (parcel CV2CW):

    char     platform[256];    the card's platform name; "" not known
    char     xrt_version[64];  XRT's version, as built; "" not known
    uint64_t clock_hz;         the kernel clock in Hz; 0 not known
    char     serial[256];      the card's serial; "" not known

appended to `cft_image_id` after its 72 bytes, under the size handshake it
already had: a caller built against 0.17 passes its old `struct_size` and
is filled exactly as before. Each text is NUL-terminated inside its field,
and a value that would not fit is "" - never cut short. "" and 0 are "not
known", which a certificate writes `unknown`.

**What fills them, on an XRT handle,** each recorded at `cft_open` with
the image's digest and words, so that `cft_get_image_id` still reaches no
device:
- `platform`: XRT's device name, `xrt::device::get_info<
  xrt::info::device::name>()` - the platform (shell) name as XRT reports
  it.
- `xrt_version`: the version header's `XRT_DRIVER_VERSION` up to its
  comma, from `<xrt/detail/version.h>` where the XRT has it and
  `<version.h>` otherwise (XRT 2.14 has the latter, giving `2.14.354`).
  It is the XRT the library was BUILT against; a library links to that
  XRT, so it is the one that runs unless the XRT was changed under a built
  library. Where neither header, or the macro, is there it is "", and the
  build is unchanged.
- `clock_hz`: the kernel clock as the image's own record of its link
  states it - the `--clock.freqHz` constraint on the v++ command line its
  BUILD_METADATA section carries (`host/src/xclbin_clock.h`), only where
  there is exactly one and it names `<instance>.ap_clk` for every compute
  unit opened. XRT does not report this clock: on the U50's shell the
  constraint is realised by a clocking wizard inside the bitstream, and
  CLOCK_FREQ_TOPOLOGY, which XRT programs and reports, lists the shell's
  own clocks (hbm_aclk 450, KERNEL_CLK 500, DATA_CLK 300 MHz on every image
  measured; `hw/verify-image.sh`, its checks 5b and 6). An image linked
  without the constraint - an hw_emu image - says 0.
- `serial`: the first non-empty `serial_number` string in XRT's platform
  report (`xrt::info::device::platform`), not XRT's "N/A".
Neither the platform nor the serial can fail an open: where XRT throws or
answers nothing the field is "".

**Unchanged:** the software backend and a remote handle REFUSE
`cft_get_image_id` by name, as they did at 0.15 to 0.17, and fill none of
the four. A certificate writes the device lines `none` on the software
backend, which has no card, and `unknown` through a remote handle, whose
protocol carries none of them - as it writes version 1's xclbin digest
(docs/CERTIFICATES.md, "The segment runner"). An XRT image whose tiles
disagree is refused as before, and so its four lines are `unknown` too.

**How it is held.**
- **api-test:** the layout (`platform` at 72, `xrt_version` at 328,
  `clock_hz` at 392, `serial` at 400, 656 bytes in all); a 0.17-sized
  call on the software backend refused with nothing written; and
  `xclbin_clock.h` on fifteen synthetic axlf images and two malformed
  ones - one unit and four named, a unit left at the default, a longer
  name not its prefix, another port, two constraints, none, a leading
  zero, zero hertz, twenty digits, no colon, no BUILD_METADATA, two, a
  section past the file, no unit opened - a planted wrong expectation
  failing both named cases (measured, 2026-10-02).
- **The real images** in the cft2204 distro, read only: fifteen, four hw
  and eleven hw_emu, and verifier-VCV2CW ran `xclbin_clock.h` on every one
  (2026-10-03). The hw single and quad of `/root/cft-fp256/build-r8-hw`
  and `build-r8-quad` read 10,000,000 Hz, on `cft_krnl_1` and on the
  quad's four (bring-up builds of 2026-09-11 and 12, linked at
  `rebuild-2022.sh`'s default, CLAUDE.md's trap 1); `/root/cft-quad-tip/`'s
  `build-single-tip-135` and `build-quad-tip-135` read 135,000,000 Hz, on
  one unit and on four; the eleven hw_emu images - four in
  `/root/cft-fp256`, five in `/root/wsl-untracked-20260902`, two in
  `/root/cft-red` - read not known, none naming `--clock.freqHz`; and a
  fifth unit asked of a quad is not known. This step's own reads, on
  2026-10-02, were three of them (the two 10 MHz images and
  `/root/cft-fp256/build/cft_hw_emu.xclbin`). The XRT backend compiles
  against XRT 2.14's headers there with the host build's warnings and
  none.
- **device-test** prints the four fields on an xclbin, reported and not
  checked - the serial withheld, as a certificate's is, and only its
  length printed unless `--show-serial` (2026-10-03: a card run's log is
  quoted into the record); the card runs are the lead's. On q135b
  (2026-10-03) and on rev8a (2026-10-06) it printed platform
  `xilinx_u50_gen3x16_xdma_base_5`, XRT 2.19.194 and a kernel clock of
  135,000,000 Hz, the serial none reported.
- **cft-segrun's gate** (segrun_check's section 14): the software
  backend's four lines `none`, a remote handle's `unknown`, and on a card
  each filled from the tile, the serial `withheld` until published.

**The ABI version.** An additive growth of an output struct:
`CFT_ABI_VERSION_MINOR` moved to 18 for it (2026-10-02). The remote
protocol's frames are unchanged; its HELLO carries `cft_abi_version()`,
so a 0.17 peer and a 0.18 peer refuse each other by name, as every step's
do. The WebAssembly module's sources need nothing new - no export reaches
`cft_get_image_id` - and it is rebuilt at 0.18 by the integrator, as
every step's is; `verify.mjs` and node's `test.mjs` read the version from
`cft.h`, so they fail against the 0.17 module until it is. A caller that
needs the four fields asks for 0.18.
