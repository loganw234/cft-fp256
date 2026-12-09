/* Copyright 2026 Logan W.
 * SPDX-License-Identifier: Apache-2.0
 *
 * What a hardware backend owes the rest of libcft. Internal.
 *
 * The public API takes host pointers and an arbitrary element count.
 * Everything between that and a compute unit - buffer staging, beat
 * padding, splitting the work across tiles, OR-ing four sets of sticky
 * registers back into one answer - lives behind this interface, so
 * device.c never learns that tiles exist and neither does a caller.
 *
 * Status values are cft_status passed as int, which keeps this header
 * independent of the public one and lets the C++ side include it
 * without dragging in anything else.
 */

#ifndef CFT_BACKEND_H
#define CFT_BACKEND_H

#include <stddef.h>
#include <stdint.h>

#include "../include/cft_config.h"   /* CFT_ERRMSG_MAX, CFT_NO_REMOTE */

/* ==== the GPU backend (backend_hip.cpp, host/Makefile's HIP=1) =========
 * HIP is the second implementer of this header's device seam, under a
 * prefix of its own. In a build with CFT_ENABLE_HIP every cftx_ name
 * below is the cfth_ function backend_hip.cpp defines, so device.c's
 * XRT branches - the buffer registry and bindings, the dot and maxall
 * compositions, the segmented reduction, the caps word - drive a GPU
 * without a line of them changed, where a backend kind of its own would
 * have repeated each of them. The cost, accepted for the GPU backend's
 * round 1: one libcft holds a card or a GPU, never both, and the
 * Makefile defines CFT_ENABLE_XRT with CFT_ENABLE_HIP and refuses
 * HIP=1 with XRT=1. CFT_ENABLE_HIP alone is a hand-made build that
 * would compile device.c with no backend behind the names, so it is
 * refused here. */
#ifdef CFT_ENABLE_HIP
#  ifndef CFT_ENABLE_XRT
#    error "CFT_ENABLE_HIP implements backend.h's cftx_ seam and needs CFT_ENABLE_XRT beside it - host/Makefile's HIP=1 defines both"
#  endif
#  define cftx_open               cfth_open
#  define cftx_close              cfth_close
#  define cftx_image_id           cfth_image_id
#  define cftx_buffer_create      cfth_buffer_create
#  define cftx_buffer_destroy     cfth_buffer_destroy
#  define cftx_buffer_to_device   cfth_buffer_to_device
#  define cftx_buffer_from_device cfth_buffer_from_device
#  define cftx_buffer_will_write  cfth_buffer_will_write
#  define cftx_buffer_host_wrote  cfth_buffer_host_wrote
#  define cftx_buffer_stat        cfth_buffer_stat
#  define cftx_run                cfth_run
#  define cftx_reduce             cfth_reduce
#  define cftx_reduce_seg         cfth_reduce_seg
#  define cftx_program_run        cfth_program_run
#  define cftx_last_error         cfth_last_error
#  define cftx_clear_error        cfth_clear_error
/* Whether the GPU backend keeps device copies of a cft_alloc'd buffer,
 * for cft_get_caps's buffers_resident, which says what THIS device does.
 * 1: cfth_buffer_create makes the buffer's object, and a call that binds
 * it gives it one device allocation, a page-at-a-time state, and the
 * authority rule cft.h states (backend_hip.cpp's head). 0 would be a
 * build whose create declines every buffer, which device.c then keeps
 * as host memory, as the buffer seam below allows. */
#  define CFT_HIP_BUFFERS_RESIDENT 1
/* The deepest scratch cft_open_ex opens a GPU at (scratch_depth; 0 is
 * the software executor's 256, as before). It is 8,192, the deepest U50
 * image built: revision 8's deep single, rev8d (revision 7's images are
 * 2,048 deep, revision 8's single and quad, rev8a and rev8q, 4,096), so
 * a program compiled for any U50 image opens on a GPU at that image's
 * depth (round 3's G3F; 2,048 until then). Past it the reason is the
 * cost: a GPU's scratch is device memory, `reach` slots of
 * sizeof(cft_bn) = 260 bytes a lane in the handle's pool
 * (backend_hip.cpp), the whole depth for a program that indexes - so a
 * depth of D costs D x 260 bytes a lane, and the pool's cap, not the
 * thread's frame, sets how many lanes a launch carries: pool / (reach x
 * 260), rounded down to 8 - 120 at 8,192 and 248 at 4,096 under its
 * 256 MiB, against 504 at 2,048 and 4,032 at 256. device.c refuses a
 * deeper one by name. */
#  define CFT_HIP_SCRATCH_MAX 8192u
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* The sequencer capacities a backend publishes AND enforces.
 *
 * One struct rather than four more out-parameters, because both
 * backends fill all four from one place (a CAPS register read, a HELLO
 * caps block) and device.c copies them straight into cft_caps.
 *
 * The units are the program header's, so a comparison against a
 * header field needs no conversion; CAPS carries log2 of the first
 * three and the decode happens in the XRT backend, at the register.
 *
 * ZERO IS UNKNOWN in every field, and program.c enforces nothing
 * against an unknown - see cft_caps in the public header. */
typedef struct cft_seq_caps {
    uint32_t max_deposits;
    uint32_t max_insns;
    uint32_t max_consts;   /* addressable, not the header's n_consts */
    uint32_t features;     /* CAPS[7:4] in bits 3:0, CAPS[31:28] in 7:4,
                            * CAPS2[7:4] in 11:8 */
    uint32_t max_scratch;  /* scratch slots a lane, CAPS2[3:0] as log2
                            * (revision 3, R4). Zero is unknown here as
                            * everywhere else in this struct */
} cft_seq_caps;

/* Open an artifact. On success fills every out-parameter:
 *
 *   format_mask     CAPS[3:0]  - precisions this bitstream carries
 *   op_groups       CAPS[15:8] - opcode groups it implements
 *   tiles           compute units found
 *   version         the VERSION register, the hardware contract level
 *   flags_readable  0 if the runtime cannot read the status registers,
 *                   in which case exception flags from this device are
 *                   not to be trusted and cft_get_caps says so
 *   seq             CAPS[7:4] and CAPS[27:16] decoded - the sequencer
 *                   capacities this device will accept a program
 *                   against, which the loader then holds it to
 */
int  cftx_open(const char *artifact, int index, void **out,
               uint32_t *format_mask, uint32_t *op_groups,
               uint32_t *tiles, uint32_t *version, int *flags_readable,
               cft_seq_caps *seq);

void cftx_close(void *hw);

/* The identity of the image a handle opened, for cft_get_image_id.
 *
 * sha256 is over the EXACT bytes cftx_open read from the artifact and
 * then handed to XRT: read once, hashed, loaded - never the file read a
 * second time - and bytes is how many there were. version is VERSION;
 * caps[0] is CAPS and caps[1] CAPS2, raw, and n_caps says how many of
 * the four slots are registers this image has (CAPS2 exists from
 * 0x800). Every opened tile's words were read at open and held equal to
 * tile 0's.
 *
 * Returns ST_OK, or ST_UNSUPPORTED with the backend's sentence when the
 * tiles disagree - a single set of words would then name tile 0 and call
 * it the image - or when a tile's words could not be read at open; the
 * sentence says which, and names the tile. CFT_XRT_CAPS plants either
 * for device-test (backend_xrt.cpp). Recorded at open, so it touches no
 * device and answers on a poisoned handle.
 *
 * ABI 0.18 appends the device lines of certificate format version 2,
 * each recorded at open too (cft.h, cft_image_id): the platform's name
 * as XRT reports it, the XRT version the library was built against, the
 * kernel clock the image's BUILD_METADATA states (xclbin_clock.h) and
 * the card's serial from XRT's platform report. "" or 0 where it is not
 * known; a text that would not fit is "" rather than cut short. */
typedef struct cft_image_raw {
    uint8_t  sha256[32];
    uint64_t bytes;
    uint32_t version;
    uint32_t n_caps;
    uint32_t caps[4];
    char     platform[256];
    char     xrt_version[64];
    uint64_t clock_hz;
    char     serial[256];
} cft_image_raw;

int cftx_image_id(void *hw, cft_image_raw *out);

/* ====================================================================
 * Device-resident buffers (cft.h's cft_alloc; docs/HOSTAPI.md)
 *
 * The public API takes host pointers, and a backend that always
 * copied them would be simple and would spend its life on the bus.
 * cft_alloc gives a caller a pointer the library RECOGNISES, and this
 * block is how the recognition reaches a backend.
 *
 * device.c owns the registry - it is a linear scan of the live
 * buffers a device holds, which is pure C and testable without a card
 * - and resolves each of a call's operand pointers into "this backend
 * buffer object, at this byte offset". The backend owns the device
 * memory, because only it knows what a memory group is.
 * ==================================================================== */

/* The four operand slots, in the kernel's own argument order. A role
 * is not decoration: each compute unit's four AXI masters own one HBM
 * pseudo-channel each (hw/link.cfg), so the same host buffer used as
 * `a` and as `b` needs two device copies in two different channels,
 * and "the device copy of this buffer" is not a thing that exists. */
/* The operand roles a resident buffer can be bound as. A..D are the
 * elementwise call's three inputs and its output, which a program run
 * reuses for its three streams and its deposit window. SI and SO are a
 * program's two scratch blocks (docs/SEQUENCER.md R5): they are
 * operand-shaped in the same sense D is - n * count format-width
 * elements, lane-major and dense, growing with n - which is why they
 * can be bound at all.
 *
 * CFT_ROLE_COUNT is the stride of every per-(tile, role) array.
 * Derive it; do not write the number. It was written out six times
 * before the scratch roles existed, and the one that would have gone
 * wrong silently was bind_clear's loop bound - two roles left holding
 * whatever the stack held, read by a backend as a resident binding to
 * an arbitrary pointer. */
/* And the five of ABI 0.14 (docs/ROUND2.md): the four index tables of
 * a program run and its lane mask, each a buffer of its own that a run
 * split across tiles slices by lane exactly as the streams and the
 * scratch block are sliced - which is why they are roles and not one
 * concatenated table. All five are READ by the sequencer through the A
 * master (kernel arguments 12..16, hw/kernel.xml). */
enum { CFT_ROLE_A = 0, CFT_ROLE_B = 1, CFT_ROLE_C = 2, CFT_ROLE_D = 3,
       CFT_ROLE_SI = 4, CFT_ROLE_SO = 5,
       CFT_ROLE_IA = 6, CFT_ROLE_IB = 7, CFT_ROLE_IC = 8, CFT_ROLE_ISI = 9,
       CFT_ROLE_MASK = 10, CFT_ROLE_COUNT = 11 };

/* Which of a call's operands live in a resident buffer, and where in
 * it they start. A NULL `buf[r]` is an operand that is ordinary host
 * memory and will be staged, which is every operand on a backend
 * without resident buffers - so a NULL `cft_bindings *` means "none of
 * them", and a backend that ignores this argument entirely behaves
 * exactly as it did before the field existed. */
typedef struct cft_bindings {
    void  *buf[CFT_ROLE_COUNT]; /* cftx_buffer_create's object, or NULL */
    size_t off[CFT_ROLE_COUNT]; /* byte offset of the pointer inside it */
} cft_bindings;

/* Create the backend's side of one cft_buffer.
 *
 * `host` is the buffer's host mirror, which device.c allocates and
 * owns for the buffer's whole life, and `bytes` is its length. No
 * device memory is taken here: the copies are per (tile, role) and are
 * made on first use as that role, when the window they must hold is
 * finally known. A backend that cannot make device copies at all does
 * not implement this seam, and device.c leaves the buffer as plain
 * host memory.
 *
 * The object holds `hw` and is invalidated by cftx_buffer_destroy,
 * which device.c calls for every live buffer before cftx_close - so a
 * cft_buffer outliving its device stays valid as host memory, which is
 * the tolerance cft_close() has always promised. */
int  cftx_buffer_create(void *hw, void *host, size_t bytes, void **out);
void cftx_buffer_destroy(void *buf);

/* The mirror is the truth from here: the caller may have written any
 * of it, so every device copy is stale and refills from the mirror the
 * next time it is bound; nothing moves. REFUSED (ST_INVALID_ARGUMENT,
 * changing nothing) while a copy holds a run's results nobody has read
 * back: whether the mirror was written since cannot be known, and both
 * guesses have returned wrong bytes with CFT_OK (dropping them -
 * verifier-V7; bringing them home over a rewrite - verifier-V8; Logan's
 * rule of 2026-09-26). A buffer a failed run LOST is accepted: the
 * caller is supplying its contents, so the device's are dropped and the
 * loss cleared. */
int  cftx_buffer_to_device(void *buf);

/* The device is the truth: copy back everything a run wrote into this
 * buffer's copies and has not yet returned, into the mirror, and
 * leave the mirror authoritative. A no-op when no run has written it.
 *
 * device.c calls this ITSELF, before any operation that reads the
 * mirror or feeds the buffer in as an input, so that a caller who
 * skips it gets the round trip rather than the previous run's bytes.
 * See cft.h: breaking the rule costs time, never correctness. */
int  cftx_buffer_from_device(void *buf);

/* The library is about to write [off, off + len) of this buffer's
 * mirror ON THE HOST - an entry point computed on the host, a
 * reduction's result, a program's counts. A run's bytes over the range
 * come home first, whole, and every copy over it stops being current. A
 * LOST buffer is refused by name, as it is for a read. device.c calls
 * this through softfloat.h's cft_host_out. */
int  cftx_buffer_will_write(void *buf, size_t off, size_t len);

/* The library HAS written [off, off + len) of the mirror on the host,
 * inside a call that may have filled a copy over it since
 * cftx_buffer_will_write: every copy over the range stops being
 * current. Cannot fail. (A copy a run left dirty over the range is
 * dropped, and the buffer is LOST if that copy reached past the range -
 * only outputs that alias get there.) */
int  cftx_buffer_host_wrote(void *buf, size_t off, size_t len);

/* What happened to this buffer, for cft_buffer_get_info. `why` takes
 * the reason the most recent staged binding staged, truncated to
 * `why_bytes` and always NUL-terminated. */
void cftx_buffer_stat(void *buf, int *resident, int *device_authority,
                      uint64_t *resident_binds, uint64_t *staged_binds,
                      char *why, size_t why_bytes);

/* Elementwise over n elements, partitioned across every tile. flags is
 * the OR of all tiles' sticky words; bus is the OR of their fault
 * registers and is only meaningful when the return is
 * CFT_ERR_BUS_FAULT.
 *
 * `bind` names the operands that live in resident buffers, or is NULL
 * when none do. The host pointers are still passed and are still what
 * a staged operand is copied from - a binding is an OPTIMISATION and
 * never the only description of an operand, so a backend that fails
 * to bind one falls back to the pointer and returns the same bits. */
/* scalar_mask: bit 0 a, bit 1 b, bit 2 c - MODE[18:16]. A set bit makes
 * that operand one element the tile reads once and broadcasts, which is
 * where the saving is; the caller has already been refused if this device
 * does not publish CFT_SEQ_FEAT_SCALAR. */
int  cftx_run(void *hw, int op, int fmt, int rnd,
              const void *a, const void *b, const void *c, void *d,
              size_t n, uint32_t scalar_mask, const cft_bindings *bind,
              uint32_t *flags, uint32_t *bus);

/* Reduce index ranges of `a`, writing ONE element per range into
 * `partials`.
 *
 * `nranges` MAY EXCEED THE TILE COUNT, and routinely does - the tree's
 * canonical cut of [0, n) into at most `parts` nodes needs one extra
 * range whenever n is a power of two plus a remainder, so four tiles
 * get five ranges at n = 5, 9, 17, 33, 65 and so on. The backend runs
 * them in waves and must re-stage a tile's operands before each wave
 * rather than staging every range up front, or a later range silently
 * overwrites an earlier one's data before it has been computed.
 *
 * The caller folds the partials with the reduction tree, and the ranges
 * must be canonical NODES of that tree for the fold to be valid - which
 * is why the caller computes them (cft_sf_canonical_ranges) rather than
 * this function inventing a split. The division of labour is the same
 * one the rest of this header draws: the tree lives in C where the
 * contract is defined, and the backend only knows how to make tiles
 * run.
 *
 * A range's SHAPE depends only on its length, so a tile handed
 * [lo, hi) computes exactly the subtree the whole-array reduction would
 * have, without being told where the range sits.
 *
 * flags is the OR across every tile used; bus likewise, and only
 * meaningful on CFT_ERR_BUS_FAULT. */
/* `bind` names `a` when it is resident, in slot CFT_ROLE_A, and is
 * NULL otherwise; the other three slots are unused, because a
 * reduction reads one stream and writes one element per range into
 * the caller's own `partials`. */
int  cftx_reduce(void *hw, int op, int fmt, int rnd, const void *a,
                 const size_t *lo, const size_t *hi, size_t nranges,
                 void *partials, const cft_bindings *bind,
                 uint32_t *flags, uint32_t *bus);

/* The segmented form (ABI 0.13): n / seg results into `d`, contiguous,
 * op 24 (sum) or 31 (maxall) - the two the tile streams - over `a`.
 * The caller has already refused a device without CFT_FEAT_REDUCE_SEG
 * and a length that is not a whole number of segments. Whole segments
 * are split across tiles, each tile's results landing in its own slice
 * of `d`, so there is nothing to combine. seg == n is one segment. */
int  cftx_reduce_seg(void *hw, int op, int fmt, int rnd, const void *a,
                     size_t n, size_t seg, void *d,
                     const cft_bindings *bind,
                     uint32_t *flags, uint32_t *bus);

/* The per-run DATA a sequencer program carries beside its operands.
 *
 * One struct rather than six more positional arguments, for the reason
 * cft_run_args exists in the public header: revision 2 added two of
 * them, revision 3 added four, and a backend signature that grows by
 * an argument a round is one every backend has to be edited to ignore.
 * Everything here has already been held to the program's own header by
 * program.c, so a backend may take the byte counts as given.
 *
 * bank         NULL for a program that carries its own constants, and
 *              the caller's dense array of `n_consts` format-width
 *              values for a BANK_EXT one (revision 2, R3) whose image
 *              has no constant section at all
 * scratch_in   NULL, or n * n_scratch_in format-width values,
 *              LANE-MAJOR and dense - lane i's slot s is element
 *              i * n_scratch_in + s (revision 3, R5) - preloaded into
 *              the first slots of each lane's scratch before its first
 *              instruction
 * scratch_out  NULL, or n * n_scratch_out likewise, written after each
 *              lane's last deposit
 * n_scratch_*  the per-lane slot counts the two blocks are shaped by,
 *              which a backend that CHUNKS the run needs: a chunk of k
 *              lanes starting at lane `off` carries the elements
 *              [off * n_scratch_in, (off + k) * n_scratch_in), and a
 *              transport that sliced the block by bytes alone would
 *              hand every chunk the first lanes' slots
 * idx_*        ABI 0.14 (docs/ROUND2.md): the index tables of the
 *              three streams and the scratch block, n (or n *
 *              n_scratch_in) uint32 entries each, lane-major, NULL when
 *              the block is dense; and each indexed source's length in
 *              elements. A chunk of k lanes from `off` carries entries
 *              [off, off + k) of a stream's table and [off *
 *              n_scratch_in, (off + k) * n_scratch_in) of the block's,
 *              and the WHOLE source - an index reaches anywhere in it
 * lane_mask    (n + 7) / 8 bytes, bit i lane i, or NULL; a chunk from
 *              `off` starts at BIT off, which is not a byte boundary at
 *              every format, so a backend repacks rather than points
 *
 * The 0.14 fields are live, not refused (docs/SEQUENCER.md revision
 * 6): program.c holds them to their shapes, and on an XRT device
 * device.c refuses a table or a mask the device's CAPS2 does not
 * publish. The XRT backend binds or stages the tables for the tile to
 * gather and repacks the mask. A remote device is refused neither:
 * its backend never sees a table, because device.c gathers the blocks
 * dense on the client before calling it, and it compacts a masked run
 * to its kept lanes itself.
 *
 * prog         the loaded program the image was parsed into, set by
 *              program.c: cft_program_load's own validated form, for a
 *              backend that executes the parsed form (the GPU backend),
 *              so that no backend parses the image a second time. The
 *              XRT and remote backends ignore it.
 */
struct cft_program;
typedef struct cft_seq_run_io {
    const void *bank;        size_t bank_bytes;
    const void *scratch_in;  size_t scratch_in_bytes;
    void       *scratch_out; size_t scratch_out_bytes;
    uint32_t    n_scratch_in, n_scratch_out;
    /* ABI 0.14, appended */
    const uint32_t *idx_a, *idx_b, *idx_c, *idx_scratch_in;
    size_t idx_a_src, idx_b_src, idx_c_src, idx_scratch_src;
    const uint8_t *lane_mask; size_t lane_mask_bytes;
    /* ABI 0.17, appended (docs/SEQUENCER.md R23): the per-lane flags
     * block, n bytes, or NULL. device.c refuses it by name on a device
     * that does not publish CFT_SEQ_FEAT_LANE_FLAGS - every tile before
     * revision 8's - so a backend that sees one writes a byte a lane the
     * caller has: the XRT backend from each tile's block, copied to its
     * slice's first lane as the counts are (lane_cut.h), never bound */
    uint8_t *lane_flags; size_t lane_flags_bytes;
    /* appended for the GPU backend (2026-11-11): see `prog` above */
    const struct cft_program *prog;
} cft_seq_run_io;

/* Run a sequencer program (docs/SEQUENCER.md). A backend with several
 * compute units may split the LANES across them - the XRT backend does,
 * since 2026-09-25, cutting every per-lane block above by lane_cut.h -
 * and whatever the split, the results are one run's, bit for bit.
 *
 * `image` is the exact byte image cft_program_load validated, DMA'd
 * into the tile whole rather than reassembled from the parsed form -
 * so what executes is what was loaded, and a readback can attest it.
 * `io` is the per-run data above.
 * `max_deposits` comes from the image's header and shapes `deposits`
 * at n * max_deposits elements; `counts` may be NULL, though the tile
 * writes the counts regardless and the backend supplies a buffer for
 * them either way.
 *
 * flags is the run's sticky IEEE word. bus carries STATUS: bits 0..2
 * only on CFT_ERR_BUS_FAULT, as everywhere else in this header, and
 * on success the REPORTS, CFT_STATUS_DEPOSIT_OVERFLOW (bit 4),
 * CFT_STATUS_SCRATCH_RANGE (bit 5) and, since ABI 0.17,
 * CFT_STATUS_MARKED (bit 6) - reports rather than errors, because what
 * fit is correct, what was in range is correct, and a marked lane's
 * outputs are what the program computed. A backend hands back ALL THREE
 * or it is not this contract: one that stopped at bit 4 computed a
 * strict image correctly and told the caller nothing, which is the one
 * thing strict exists to prevent, and one that stopped at bit 5 would
 * hand back an undecided last bit as though it were decided.
 *
 * Every tile the device has, since 2026-09-25 (backend_xrt.cpp's
 * run_job): a sequencer lane depends on its own index alone, as an
 * elementwise element does, and the early exit - a cross-lane
 * condition inside a block - is invisible by SEQUENCER.md's P3, which
 * is what lets a backend cut the lanes across tiles. The card gate
 * fuzzes the cut and the tile order rather than assuming it
 * (docs/CARDDAY.md, CFT_XRT_PROGRAM_CUTS). */
/* `bind` names a, b, c and `deposits` when they are resident, in the
 * four role slots - deposits being the D master's buffer, which is
 * what CFT_ROLE_D means here - and the two scratch blocks and the four
 * index tables in theirs (CFT_ROLE_SI .. CFT_ROLE_ISI). The image, the
 * constant bank and the counts are staged always: the image and bank
 * do not grow with n at all, and the counts are four bytes an element
 * whatever the format. The lane mask is never bound: the backend
 * repacks it into the tile's own buffer on every launch (device.c). */
int  cftx_program_run(void *hw, int fmt, const void *image,
                      size_t image_bytes,
                      const cft_seq_run_io *io,
                      uint32_t max_deposits,
                      const void *a, const void *b, const void *c,
                      void *deposits, uint32_t *counts, size_t n,
                      const cft_bindings *bind,
                      uint32_t *flags, uint32_t *bus);

/* The backend handle behind a device, or NULL if it was opened without
 * an artifact and is therefore the software one.
 *
 * The other direction to everything above: device.c owns struct
 * cft_device, and program.c has to ask it which executor a program
 * belongs to. Declared here because here is where the two sides
 * already meet, and a bare extern in a .c file is how a signature
 * drifts out of step with its definition. */
struct cft_device;
void *cft_device_backend(const struct cft_device *dev);

#ifdef CFT_ENABLE_HIP
/* The API's augmented calls on a GPU (cft_augmented_add, _sub and _mul;
 * augmented.c): the one seam entry of the GPU backend that has no cftx_
 * name, because no card implements it - a card's handle computes them on
 * the host, as every handle did before the GPU backend's round 2. `op` is
 * one of the three below; a, b, r and e are n elements each; flags is the
 * OR of the elements' flags.
 *
 * cft_device_augmented is device.c's half, since device.c owns the handle
 * and the buffer registry: 0 for a handle that is not a GPU (the software
 * and remote ones), whose call stays on the host; otherwise 1, with the
 * call's status in *st, once it has brought a and b home where a run left
 * them on the device, bound the four windows - a in CFT_ROLE_A, b in
 * CFT_ROLE_B, r in CFT_ROLE_D and e in CFT_ROLE_C's slot, which the call
 * has no third input for - run the call and emitted its flags. */
enum { CFT_AUG_ADD = 0, CFT_AUG_SUB = 1, CFT_AUG_MUL = 2 };
int cfth_augmented(void *hw, int op, int fmt, const void *a, const void *b,
                   void *r, void *e, size_t n, const cft_bindings *bind,
                   uint32_t *flags);
int cft_device_augmented(struct cft_device *dev, int op, int fmt,
                         const void *a, const void *b, void *r, void *e,
                         size_t n, uint32_t *flags_out, int *st);
#endif

/* The same seam again, for the capacities rather than the handle.
 *
 * device.c owns struct cft_device and fills these at open - from the
 * CAPS register, from the HELLO caps block, or from cft_sw_seq_caps()
 * below for a software handle. program.c reads them back to hold a
 * program image to the device it was loaded for, so that the caps a
 * backend REPORTS and the caps it ENFORCES are the same four numbers
 * by construction and not by agreement.
 *
 * cft_sw_seq_caps lives in program.c, which is where the software
 * backend's limits are enforced. */
void cft_device_seq_caps(const struct cft_device *dev, cft_seq_caps *out);
void cft_sw_seq_caps(cft_seq_caps *out);

/* This library's own last-error slot, behind cft_last_error(). For
 * refusals libcft makes WITHOUT reaching a device backend, so that a
 * caller is told which cap, which format or which opcode group, and
 * what would have answered in advance, rather than only that
 * something was unsupported. Cleared the moment anything reaches a
 * backend, so it never explains someone else's failure.
 *
 * cft_clear_error empties EVERY slot cft_last_error() reads - this one,
 * the remote backend's (cftr_clear_error) and the XRT backend's
 * (cftx_clear_error) - and it is the first statement of every public
 * entry point that returns a status, in every source file (2026-10-22,
 * KL-490; cft_program_load alone did from 2026-09-30). So what
 * cft_last_error() holds after such a call is that call's sentence or
 * nothing. Its own function rather than cft_set_error(""), which is
 * -Wformat-zero-length, and rather than device.c's backend_call(), which
 * is static and compiled only where a device backend is.
 *
 * Entry points that return no status, and queries that answer in the
 * return value (cft_supports, cft_buffer_data, ...), do NOT clear: they
 * cannot fail with a status, so a caller may ask one between a failure
 * and cft_last_error().
 *
 * Every CFT_ERR_UNSUPPORTED this library returns goes through one of
 * these, because a refusal without a sentence leaves cft_last_error()
 * empty - or worse, still holding the previous failure's - at exactly
 * the moment a caller wants to be told "this device carries fp32 fp64
 * fp128". That is what cft-rebound found on 2026-09-13 (its
 * docs/BITSTREAM.md, ask 3) and worked around at open. Each returns
 * the status to return (CFT_ERR_UNSUPPORTED as int, since this header
 * stays independent of the public one); they are implemented in
 * device.c, which has the names.
 *
 *   cft_seq_cap_refusal      a program past a device's published
 *                            capacity: `field` is the program's,
 *                            `units` what the device's number counts,
 *                            `caps_field` the cft_caps member that
 *                            would have answered
 *   cft_absent_format_refusal
 *                            a format above this BUILD's ceiling
 *                            (CFT_MAX_FORMAT, cft_config.h), which no
 *                            backend of this library can carry
 *   cft_device_format_refusal
 *                            a format THIS device does not carry:
 *                            `mask` is its format_mask, and the
 *                            sentence lists what it does carry
 *   cft_op_group_refusal     an opcode whose CAPS group this device
 *                            does not implement
 *   cft_composed_refusal     an entry point composed from a primitive
 *                            (`needs`, named as its CFT_ opcode) that
 *                            this device lacks at `fmt` */
void cft_set_error(const char *fmt, ...);
/* Where no slot can hold a sentence - CFT_ERRMSG_MAX 1, no remote backend,
 * no XRT: CFT_TINY's profile - there is nothing to empty, and a call here
 * at the top of every entry point would cost a tail call and about 700
 * bytes of an 8-bit part's flash (measured on i386). It is then nothing;
 * device.c does not define the function (CFT_CLEAR_ERROR_IS_NOP). */
#if CFT_ERRMSG_MAX <= 1 && defined(CFT_NO_REMOTE) && !defined(CFT_ENABLE_XRT)
#  define CFT_CLEAR_ERROR_IS_NOP 1
#  define cft_clear_error() ((void)0)
#else
void cft_clear_error(void);
#endif
int  cft_seq_cap_refusal(const char *field, unsigned long asked,
                         unsigned long cap, const char *units,
                         const char *caps_field);
int  cft_absent_format_refusal(int fmt);
int  cft_device_format_refusal(uint32_t mask, int fmt, const char *entry);
int  cft_op_group_refusal(int op, const char *entry);
int  cft_composed_refusal(const char *entry, const char *needs, int fmt);

/* The message from the most recent failure, or "". Static storage,
 * overwritten by the next one. XRT's exceptions carry the only
 * explanation of most device failures that anybody will ever get, and
 * throwing that away to return a bare enum would make a bad night on
 * the bench considerably worse. */
const char *cftx_last_error(void);

/* Empties it (device.c's cft_clear_error calls this). Open, a run, a
 * program run and the image's identity cleared it themselves; a
 * reduction, a read-back and a publish never did. device.c clears it
 * before each call into this backend that can write a sentence (the
 * buffer create, destroy, stat and host-wrote seams and the close cannot)
 * and at the top of every public entry point, so that no longer depends
 * on which call is which. */
void cftx_clear_error(void);

/* ====================================================================
 * The remote backend (docs/REMOTE.md), beside the XRT one.
 *
 * Its cftr_ functions have the same shapes as the cftx_ ones above and
 * are declared in remote.h, together with the wire protocol they
 * speak. What this block adds is the two questions the rest of the
 * library asks of "the backend" without caring which one it is:
 * program.c needs to hand a program run to whichever device backend
 * the handle has, and divsqrt.c needs to know whether there is one.
 * cft_device_backend() above answers the second for both; this
 * dispatcher answers the first, so that neither file names a backend.
 *
 * Returns the backend's status, or CFT_ERR_INTERNAL (as int) for a
 * handle that has no device backend - which program.c never asks
 * about, since it checks cft_device_backend() first.
 * ==================================================================== */
int cft_backend_program_run(struct cft_device *dev, int fmt,
                            const void *image, size_t image_bytes,
                            const cft_seq_run_io *io,
                            uint32_t max_deposits,
                            const void *a, const void *b, const void *c,
                            void *deposits, uint32_t *counts, size_t n,
                            uint32_t *flags, uint32_t *bus);
/* ============================ end of the remote block ============== */

#ifdef __cplusplus
}  /* extern "C" */
#endif

#endif /* CFT_BACKEND_H */
