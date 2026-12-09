#!/usr/bin/env bash
# Copyright 2026 Logan W.
# SPDX-License-Identifier: Apache-2.0
#
# verify/run.sh's `hip` stage held to what it must not call a pass (the GPU
# backend's gate, parcel G1C, 2026-11-12). Run by hand and recorded, as
# hw/test-rebuild-argv.sh is for `buildargs`; no stage runs it.
#
#     bash verify/test-hip-stage.sh          # the skips and hip_named: any
#                                            # host, no GPU, seconds
#     bash verify/test-hip-stage.sh --gpu    # and the five failures, on a host
#                                            # where the stage runs: five real
#                                            # builds, minutes each
#
# Each case runs a copy of the runner with every `need` line outside the
# GPU block taken out, so that `--only hip` asks nothing of the other
# stages' tools (`docker version` stalled for minutes on the Windows desktop
# while Docker Desktop was busy, 2026-11-12), and ROOT is a scratch tree.
# The stage's own block, its `need` and its `stage` line are the runner's
# text. The skips, each held to its row, word for word, and its verdict:
#   1. a HIP_ROOT with no hipcc: SKIP "no hipcc at <root>/bin/hipcc (set
#      HIP_ROOT; ...)", rc 0; the same run under --require-all FAILS, rc 1;
#   2. hipcc there (HIP_ROOT where it has one, else a stub), and listers
#      first on PATH that list nothing: SKIP "no GPU: nvidia-smi -L lists
#      no device for HIP_PLATFORM=nvidia", the platform read from a stub
#      hipconfig that prints a line on stderr first, as HIP 7.2.4's does on
#      a host without its clang; and the same for amd-smi and amd;
#   3. HIP_DEVICE=9 beside a lister that lists one GPU: SKIP naming the one;
#   4. no lister on PATH: SKIP "no GPU: neither nvidia-smi nor amd-smi on
#      PATH" (NOT RUN, named, where a lister lives in a directory the runner
#      needs, as amd-smi in /usr/bin does);
#  10. the stage's hip_named (round 2's G2D), its text taken from the
#      runner, fed three logs: a plant build's, whose `cft hip:
#      CFT_HIP_CHUNK=<n>` line names no device, passes; one with a second
#      device fails, naming it; one with no device line fails. Since
#      round 3's G3G the first log carries `cft hip: CFT_HIP_PROG_CHUNK=`
#      lines too (kmax and a number), which name no device either.
# Round 3's G3D-1 (the unset fix and the stage `hip-tier`), no GPU:
#  11. the GPU block's unset line names the eleven variables the stage
#      must not inherit (round 3's G3G's CFT_HIP_PROG_CHUNK the eleventh),
#      CFT_HIP_TIER and CFT_TRANSCEND_MINPREC among them, each one of
#      cert2.ENVIRONMENT_NAMES; a copy with the tier, MINPREC or
#      CFT_HIP_PROG_CHUNK taken out is red, naming it;
#  12. hip-tier's skips, exactly as hip's: no hipcc (and --require-all
#      FAILS it), no GPU, and HIP_DEVICE past the GPUs listed;
#  13. HIP_TIER_CEILINGS, the number hip-tier prints its seconds against,
#      equal to docs/VERIFICATION.md's hip-tier row; a copy with one
#      changed is red;
#  14. the unset held by a run: with stub tools that let the stage start
#      (hipcc, and a lister that lists one GPU) and CFT_TRANSCEND_MINPREC,
#      XCL_EMULATION_MODE, CFT_SEGRUN_PLANT, CFT_HIP_TIER and (round 3's
#      G3G) CFT_HIP_PROG_CHUNK exported, the
#      stage gets past its environment check and stops where a scratch
#      tree must (no host/ to copy); with CFT_TRANSCEND_MINPREC taken out
#      of a copy's unset it FAILS at the environment check, naming it, in
#      hip and in hip-tier, which share it.
# Round 3's G3E (the default tier fixed, `hip` naming generic), no GPU:
#  20. hip_grammar, hip-tier's reading of hip-test's (a), its text taken
#      from the runner, fed made logs: the three opens as wanted pass and
#      print what they read; "" opening generic, a marked open with no
#      device line, the words out of order, and two marks alone each fail;
#  21. the words the stages hold their tiers by, each on its marked line
#      of the runner: the probe's CFT_HIP_TIER=generic (HIP-OPEN-PROBE),
#      hip's export of generic (HIP-TIER-GENERIC), the corpus leg's --tier
#      generic (HIP-CORPUS-TIER), the default leg's env -u CFT_HIP_TIER
#      (HIP-TIER-DEFAULT) and the plant's two rows in HIP_TIER_PLANTS; a
#      copy without each is red, naming it.
# Round 3's G3F (hip:N's scratch cap 8,192), no GPU:
#  24. the depths the stages run, each on its marked line: hip's
#      device-test at --scratch-depth 8192 (HIP-DEVTEST-DEPTH), its
#      seq_check depths (HIP-SEQ-DEPTH), its reading of the depth leg's
#      lines to the cap (HIP-DEPTH-TOP), hip-tier's depth leg under
#      CFT_HIP_TIER=fixed (HIP-TIER-DEPTH) and that leg's tier read; a copy
#      without each is red, naming it;
#  25. hip_depth_top, its text taken from the runner, fed made logs: the
#      depth leg's six lines to 8,192 pass; a leg stopping at 2,048, a top
#      line at slot 4,095 and one told from 8,192 rather than 4,096 each
#      fail.
# With --gpu, on a host where the stage runs - HIP_ROOT, HIP_PLATFORM and
# HIP_DEVICE as for the stage, and ROOT's own top-level entries linked into
# the scratch tree - each a real build in a run of its own:
#   5. the stage's device probe (HIP-OPEN-PROBE) given a stub hip-test that
#      prints what the runtime says when it sees no GPU: the stage FAILS,
#      naming the lister's count and the runtime's sentence, and nothing
#      after the probe runs;
#   6. one plant's run (HIP-PLANT-RUN) made without its plant for the plant
#      HIP_TEST_BYPASS names, which only this copy reads (default drop-flag):
#      its check stays green, the stage FAILS naming that plant, and no leg
#      runs after the plants;
#   7. the same for full-refuse, the plant whose red is the route proof
#      alone (G2C's): the stage FAILS naming it, so its two-sided check
#      fails where the plant is absent;
#   8. the same for aug-flags, a plant judged by hip-test's count of failed
#      checks (G2A's), read by the stage's one reader of those counts;
#   9. the plants' build (HIP-PLANTS-BUILD) cut back to its two tools, so
#      the library in the plants' copy is the default build's: a Python
#      check run under bank-mode through it is green, and the stage FAILS
#      on that run's missing device line, CFT_HIP_PLANT=bank-mode.
# Round 3's G3D-1, with --gpu:
#  15. hip-tier given plants whose runs are made without them (the bypass
#      of 6, for a list): fixed-rmm, a lane plant, and fixed-refuse, a route
#      plant (and since G3E tier-old-default, on its two rows) - the stage
#      FAILS naming each, and nothing runs after the plants;
#  16. the tier word at the device probe (G3E's form): a copy whose probe
#      (HIP-OPEN-PROBE) leaves out CFT_HIP_TIER=generic, so that it opens
#      the default, fixed - hip FAILS at the probe, naming it and quoting
#      its line, and nothing runs after (until G3E this case took the tier
#      out of the unset and exported fixed: the probe named no tier then);
#  17. the tier word on a leg: every plant run of hip made under
#      CFT_HIP_TIER=fixed by its own command (HIP-PLANT-RUN) - the stage
#      FAILS naming the plant logs whose device lines say fixed;
#  18. the same tier and CFT_TRANSCEND_MINPREC exported to the real runner,
#      cut at the plants by 6's bypass of drop-flag: the only failures are
#      that plant's, and every device line of the stage's log says tier
#      generic - the unset holds where the legs run (and since G3E hip's
#      own export of generic follows it);
#  19. a first chunk that is not the recorded one: hip-tier with its
#      hip-fmadiff seed changed in a copy (HIP_TIER_FMADIFF_SEED) FAILS
#      naming each stream whose sums moved, and nothing runs after the
#      streams.
# Round 3's G3E, with --gpu:
#  22. hip without its export of generic (HIP-TIER-GENERIC made a no-op in
#      a copy): every plant run opens the default, fixed, and the stage
#      FAILS naming the plant logs whose device lines say fixed, nothing
#      after the plants;
#  23. hip-tier's default leg given CFT_HIP_TIER=generic on its line
#      (HIP-TIER-DEFAULT, in a copy): the stage FAILS at the default,
#      quoting a device line that says generic, and nothing runs after.
# HIP_TEST_ONLY="<n> <n> ..." runs only those of the --gpu cases (each a
# real build); unset, every one.
set -uo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
RUNSH="$ROOT/verify/run.sh"
GPU=0
[ "${1:-}" = --gpu ] && GPU=1
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
FAILS=0
CASES=0

for m in '^# ---- the GPU backend' '^# ---- report' 'HIP-OPEN-PROBE' 'HIP-PLANT-RUN' 'HIP-PLANTS-BUILD' '^stage hip '          'HIP-TIER-GENERIC' 'HIP-CORPUS-TIER' 'HIP-TIER-DEFAULT' '^hip_grammar() {' \
         'HIP-DEVTEST-DEPTH' 'HIP-SEQ-DEPTH' 'HIP-DEPTH-TOP' 'HIP-TIER-DEPTH' '^hip_depth_top() {'; do
  grep -q "$m" "$RUNSH" || { echo "FAIL  $RUNSH has lost '$m', which this test reads"; exit 1; }
done

# mkhip <dir> [<marker> <replacement line>]...: <dir>/verify/run.sh, the
# runner with the other stages' `need` lines taken out and each marked line
# replaced (each marker on exactly one line)
mkhip() {
  local d=$1 m
  shift
  mkdir -p "$d/verify"
  awk '/^# ---- the GPU backend/ { hip = 1 } /^# ---- report/ { hip = 0 }
       /^need / && !hip { next } { print }' "$RUNSH" > "$d/verify/run.sh"
  while [ $# -ge 2 ]; do
    m=$1
    REPL=$2 awk -v m="$m" 'index($0, m) { print ENVIRON["REPL"]; n++; next } { print }
      END { exit n == 1 ? 0 : 3 }' "$d/verify/run.sh" > "$d/verify/run.new" \
      || { echo "  FAIL  the marker $m is not on exactly one line of the runner"; return 1; }
    mv "$d/verify/run.new" "$d/verify/run.sh"
    shift 2
  done
  bash -n "$d/verify/run.sh" || { echo "  FAIL  the runner's copy in $d does not parse"; return 1; }
}

# go <dir> <tag> [VAR=value ...] [-- runner arguments]: run that copy with
# --only hip and the variables set; OUT, RC, ROW (the stage's row) and VERDICT
go() {
  local d=$1 tag=$2
  local -a vars=() args=()
  shift 2
  while [ $# -gt 0 ] && [ "$1" != -- ]; do vars+=("$1"); shift; done
  [ "${1:-}" = -- ] && shift
  args=("$@")
  OUT="$T/$tag.out"
  env "${vars[@]}" bash "$d/verify/run.sh" --only hip "${args[@]}" > "$OUT" 2>&1
  RC=$?
  ROW=$(grep -m1 '^hip  ' "$OUT")
  VERDICT=$(grep -m1 '^VERDICT:' "$OUT")
}

# expect <name> <rc> <row> <verdict>: one case, held to its exit code, its
# row exactly and its verdict exactly
expect() {
  CASES=$((CASES + 1))
  if [ "$RC" = "$2" ] && [ "$ROW" = "$3" ] && [ "$VERDICT" = "$4" ]; then
    echo "  ok    $1"
    echo "          $ROW"
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  $1"
    echo "          rc $RC, wanted $2"
    echo "          row     '$ROW'"
    echo "          wanted  '$3'"
    echo "          verdict '$VERDICT'"
    echo "          wanted  '$4'"
    tail -n 15 "$OUT" | sed 's/^/          | /'
  fi
}
row() { printf '%-14s %-7s %s' hip SKIP "$1"; }
PASS1="VERDICT: PASS with 1 skip(s) - see reasons above"
FAIL1="VERDICT: FAIL (1 stage(s))"

# Stubs: a HIP installation (hipcc, and a hipconfig that says nvidia after a
# line on stderr), listers that list nothing, and listers that list one GPU
mkdir -p "$T/stubroot/bin" "$T/none" "$T/one"
printf '#!/bin/sh\necho "stub hipcc: not a compiler" >&2\nexit 1\n' > "$T/stubroot/bin/hipcc"
printf '#!/bin/sh\necho "sh: 1: clang++: not found" >&2\necho nvidia\n' > "$T/stubroot/bin/hipconfig"
printf '#!/bin/sh\necho "No devices were found"\nexit 6\n' > "$T/none/nvidia-smi"
printf '#!/bin/sh\nexit 0\n' > "$T/none/amd-smi"
printf '#!/bin/sh\necho "GPU 0: NVIDIA Stub (UUID: GPU-00000000-0000-0000-0000-000000000000)"\n' > "$T/one/nvidia-smi"
printf '#!/bin/sh\nprintf "GPU: 0\\n    BDF: 0000:03:00.0\\n"\n' > "$T/one/amd-smi"
chmod +x "$T/stubroot/bin/hipcc" "$T/stubroot/bin/hipconfig" "$T"/none/* "$T"/one/*
HR=${HIP_ROOT:-}
if [ -z "$HR" ] || [ ! -x "$HR/bin/hipcc" ]; then HR="$T/stubroot"; fi

echo "== the skips (a copy of the runner; ROOT is a scratch tree with nothing in it)"
mkhip "$T/skip" || exit 1

# 1. no hipcc
nowhere="$T/nowhere"
want="no hipcc at $nowhere/bin/hipcc (set HIP_ROOT; HIP_PLATFORM=nvidia for HIP 7.2.4's NVIDIA layer, HIP_ROOT=/opt/rocm-7.2.4)"
go "$T/skip" nohipcc HIP_ROOT="$nowhere"
expect "1. a HIP_ROOT with no hipcc: skipped by name, rc 0" 0 "$(row "$want")" "$PASS1"
go "$T/skip" nohipcc-all HIP_ROOT="$nowhere" -- --require-all
expect "1. the same under --require-all: FAIL, rc 1" 1 "$(row "$want")" "$FAIL1"

# 2. hipcc, and listers that list nothing; the platform from hipconfig
go "$T/skip" nogpu-nv HIP_ROOT="$T/stubroot" HIP_PLATFORM= PATH="$T/none:$PATH"
expect "2. hipconfig says nvidia (after a line on stderr), nvidia-smi lists nothing: skipped by name" \
  0 "$(row "no GPU: nvidia-smi -L lists no device for HIP_PLATFORM=nvidia")" "$PASS1"
go "$T/skip" nogpu-amd HIP_ROOT="$HR" HIP_PLATFORM=amd PATH="$T/none:$PATH"
expect "2. HIP_PLATFORM=amd ($HR), amd-smi lists nothing: skipped by name" \
  0 "$(row "no GPU: amd-smi list lists no device for HIP_PLATFORM=amd")" "$PASS1"
if [ "$HR" != "$T/stubroot" ]; then
  go "$T/skip" nogpu-real HIP_ROOT="$HR" HIP_PLATFORM=nvidia PATH="$T/none:$PATH"
  expect "2. HIP_ROOT=$HR, this host's own, nvidia-smi lists nothing: skipped by name" \
    0 "$(row "no GPU: nvidia-smi -L lists no device for HIP_PLATFORM=nvidia")" "$PASS1"
fi

# 3. HIP_DEVICE past the count
go "$T/skip" past HIP_ROOT="$T/stubroot" HIP_PLATFORM=nvidia HIP_DEVICE=9 PATH="$T/one:$PATH"
expect "3. HIP_DEVICE=9 beside one GPU: skipped by name, the count named" \
  0 "$(row "no GPU: nvidia-smi -L lists 1 device for HIP_PLATFORM=nvidia, and HIP_DEVICE=9 is past the 1 it lists")" "$PASS1"
go "$T/skip" past-amd HIP_ROOT="$T/stubroot" HIP_PLATFORM=amd HIP_DEVICE=1 PATH="$T/one:$PATH"
expect "3. HIP_DEVICE=1 beside one GPU on amd: skipped by name" \
  0 "$(row "no GPU: amd-smi list lists 1 device for HIP_PLATFORM=amd, and HIP_DEVICE=1 is past the 1 it lists")" "$PASS1"

# 4. no lister on PATH: PATH without the directories that hold one
p="" blocked=""
IFS=: read -r -a dirs <<< "$PATH"
for d in "${dirs[@]}"; do
  if [ -n "$d" ] && { [ -e "$d/nvidia-smi" ] || [ -e "$d/nvidia-smi.exe" ] || [ -e "$d/amd-smi" ] \
       || [ -e "$d/rocminfo" ]; }; then
    case "$d" in /bin|/usr/bin|/usr/local/bin) blocked="$blocked $d";; esac
    continue
  fi
  p="$p${p:+:}$d"
done
if [ -n "$blocked" ]; then
  echo "  NOT RUN  4. no lister on PATH: a lister lives in$blocked, which the runner needs"
else
  go "$T/skip" nolister HIP_ROOT="$T/stubroot" HIP_PLATFORM=nvidia PATH="$p"
  expect "4. no lister on PATH: skipped by name" 0 "$(row "no GPU: neither nvidia-smi nor amd-smi on PATH")" "$PASS1"
fi

# 10. hip_named, the runner's own text, fed three logs (no GPU: the logs are
# made here): a plant build's at CFT_HIP_CHUNK=64 passes, a second device
# fails naming it, no device line fails
sed -n '/^hip_devpart() /p; /^hip_devlines() /p; /^hip_named() {/,/^}/p' "$RUNSH" > "$T/named.sh"
dev='NVIDIA Stub (sm_120, 36 multiprocessors, bus 0000:05:00.0, 16283 MiB), HIP platform nvidia, runtime 12090, driver 13040; of 1 visible, CUDA_VISIBLE_DEVICES=1'
two='NVIDIA Stub Two (sm_89, 46 multiprocessors, bus 0000:01:00.0, 12282 MiB), HIP platform nvidia, runtime 12090, driver 13040; of 1 visible, CUDA_VISIBLE_DEVICES=0'
lib='; this libcft: HIP_ARCH 120, stage 64 MiB, page 256 bytes, kernels 40/40/64/40 registers and 0/0/16864/4160 bytes local a thread (run/level/seq/aug), PLANTS COMPILED IN, CFT_HIP_PLANT=none'
printf 'libcft build x\ncft hip: hip:0 = %s%s\ncft hip: CFT_HIP_CHUNK=64\ncft hip: hip:0 = %s%s\ncft hip: CFT_HIP_PROG_CHUNK=kmax\ncft hip: hip:0 = %s%s\ncft hip: CFT_HIP_PROG_CHUNK=24\n12720 checks, 0 failed, 0 NOT RUN\n' "$dev" "$lib" "$dev" "$lib" "$dev" "$lib" > "$T/named-chunk.txt"
printf 'cft hip: hip:0 = %s%s\ncft hip: CFT_HIP_CHUNK=64\ncft hip: hip:0 = %s%s\n' "$dev" "$lib" "$two" "$lib" > "$T/named-two.txt"
printf 'libcft build x\n12720 checks, 0 failed, 0 NOT RUN\n' > "$T/named-none.txt"
named() { HIP_DEV="$dev" bash -c '. "$1"; hip_named "$2" probe' _ "$T/named.sh" "$T/named-$1.txt"; }
o1=$(named chunk); r1=$?
o2=$(named two); r2=$?
o3=$(named none); r3=$?
CASES=$((CASES + 1))
if [ "$r1" = 0 ] && [ -z "$o1" ] && [ "$r2" = 1 ] \
   && [[ $o2 == "  FAIL  probe: 1 of its 2 device lines name another device than the stage's"*"NVIDIA Stub Two"* ]] \
   && [ "$r3" = 1 ] && [[ $o3 == "  FAIL  probe: no CFT_HIP_INFO line"* ]]; then
  echo "  ok    10. hip_named: a plant build's CFT_HIP_CHUNK line and the CFT_HIP_PROG_CHUNK lines are no device lines; a second device and no device line still fail"
else
  FAILS=$((FAILS + 1))
  echo "  FAIL  10. hip_named: the CHUNK log rc $r1 '${o1}'; the second device rc $r2 '${o2:0:160}'; no device line rc $r3 '${o3:0:160}'"
fi

# 11. the unset (round 3's G3D-1): the names the GPU block's unset line must
# hold, each one of cert2.ENVIRONMENT_NAMES (python/cft_golden/cert2.py),
# and a copy with the tier or CFT_TRANSCEND_MINPREC taken out red by name
unset_want="CFT_DIVSQRT_FULL CFT_DIVSQRT_SEQ CFT_HIP_PLANT CFT_HIP_CHUNK CFT_HIP_PAGE CFT_HIP_UPLOAD CFT_HIP_PROG_CHUNK CFT_HIP_TIER CFT_TRANSCEND_MINPREC XCL_EMULATION_MODE CFT_SEGRUN_PLANT"
unset_line() { awk '/^# ---- the GPU backend/ { hip = 1 } /^# ---- report/ { hip = 0 } hip && /^  unset CFT_DIVSQRT_FULL /' "$1"; }
unset_missing() {  # <runner>: the names of unset_want its unset line does not name
  local line nm out=""
  line=$(unset_line "$1")
  for nm in $unset_want; do
    case " $line " in *" $nm "*) ;; *) out="$out $nm";; esac
  done
  echo "${out# }"
}
cert2=$(sed -n '/^ENVIRONMENT_NAMES = (/,/)/p' "$ROOT/python/cft_golden/cert2.py" | grep -oE '"[A-Z0-9_]+"' | tr -d '"' | tr '\n' ' ')
notcert=""
for nm in $(unset_line "$RUNSH" | sed 's/^ *unset //'); do
  case " $cert2 " in *" $nm "*) ;; *) notcert="$notcert $nm";; esac
done
m0=$(unset_missing "$RUNSH")
sed '/^  unset CFT_DIVSQRT_FULL /s/ CFT_HIP_TIER / /' "$RUNSH" > "$T/unset-tier.sh"
sed '/^  unset CFT_DIVSQRT_FULL /s/ CFT_TRANSCEND_MINPREC / /' "$RUNSH" > "$T/unset-minprec.sh"
sed '/^  unset CFT_DIVSQRT_FULL /s/ CFT_HIP_PROG_CHUNK / /' "$RUNSH" > "$T/unset-progchunk.sh"
m1=$(unset_missing "$T/unset-tier.sh")
m2=$(unset_missing "$T/unset-minprec.sh")
m3=$(unset_missing "$T/unset-progchunk.sh")
CASES=$((CASES + 1))
if [ -n "$(unset_line "$RUNSH")" ] && [ -z "$m0" ] && [ -z "$notcert" ] && [ "$(echo $cert2 | wc -w)" = 25 ] \
   && [ "$m1" = CFT_HIP_TIER ] && [ "$m2" = CFT_TRANSCEND_MINPREC ] && [ "$m3" = CFT_HIP_PROG_CHUNK ]; then
  echo "  ok    11. the unset line names the eleven, each of cert2's 25; a copy without CFT_HIP_TIER is red naming it, and one without CFT_TRANSCEND_MINPREC, and one without CFT_HIP_PROG_CHUNK"
else
  FAILS=$((FAILS + 1))
  echo "  FAIL  11. the unset: the runner's line misses '$m0', names '${notcert# }' outside cert2's $(echo $cert2 | wc -w) names; the copies without the tier, MINPREC and CFT_HIP_PROG_CHUNK miss '$m1', '$m2' and '$m3' (each its one name wanted)"
fi

# 12. hip-tier's skips, exactly as hip's (its own row, the same reasons)
gotier() {  # as go, for --only hip-tier
  local d=$1 tag=$2
  local -a vars=() args=()
  shift 2
  while [ $# -gt 0 ] && [ "$1" != -- ]; do vars+=("$1"); shift; done
  [ "${1:-}" = -- ] && shift
  args=("$@")
  OUT="$T/$tag.out"
  env "${vars[@]}" bash "$d/verify/run.sh" --only hip-tier "${args[@]}" > "$OUT" 2>&1
  RC=$?
  ROW=$(grep -m1 '^hip-tier  ' "$OUT")
  VERDICT=$(grep -m1 '^VERDICT:' "$OUT")
}
rowt() { printf '%-14s %-7s %s' hip-tier SKIP "$1"; }
want="no hipcc at $nowhere/bin/hipcc (set HIP_ROOT; HIP_PLATFORM=nvidia for HIP 7.2.4's NVIDIA layer, HIP_ROOT=/opt/rocm-7.2.4)"
gotier "$T/skip" t-nohipcc HIP_ROOT="$nowhere"
expect "12. hip-tier: a HIP_ROOT with no hipcc: skipped by name, rc 0" 0 "$(rowt "$want")" "$PASS1"
gotier "$T/skip" t-nohipcc-all HIP_ROOT="$nowhere" -- --require-all
expect "12. hip-tier: the same under --require-all: FAIL, rc 1" 1 "$(rowt "$want")" "$FAIL1"
gotier "$T/skip" t-nogpu-nv HIP_ROOT="$T/stubroot" HIP_PLATFORM= PATH="$T/none:$PATH"
expect "12. hip-tier: hipconfig says nvidia, nvidia-smi lists nothing: skipped by name" \
  0 "$(rowt "no GPU: nvidia-smi -L lists no device for HIP_PLATFORM=nvidia")" "$PASS1"
gotier "$T/skip" t-past HIP_ROOT="$T/stubroot" HIP_PLATFORM=nvidia HIP_DEVICE=9 PATH="$T/one:$PATH"
expect "12. hip-tier: HIP_DEVICE=9 beside one GPU: skipped by name, the count named" \
  0 "$(rowt "no GPU: nvidia-smi -L lists 1 device for HIP_PLATFORM=nvidia, and HIP_DEVICE=9 is past the 1 it lists")" "$PASS1"

# 13. HIP_TIER_CEILINGS and docs/VERIFICATION.md's hip-tier row: the same
# seconds a device, and a copy of the runner with one changed red
ceil_runner() { sed -n 's/^HIP_TIER_CEILINGS="NVIDIA GeForce RTX 5060 Ti=\([0-9]*\);AMD Radeon RX 7600=\([0-9]*\)"$/\1 \2/p' "$1"; }
ceil_docs=$(grep -m1 '^| `hip-tier`' "$ROOT/docs/VERIFICATION.md" \
  | sed -n 's/.*its ceilings are \([0-9,]*\) s on the RTX 5060 Ti and \([0-9,]*\) s on the RX 7600.*/\1 \2/p' | tr -d ',')
sed 's/^\(HIP_TIER_CEILINGS="NVIDIA GeForce RTX 5060 Ti=\)\([0-9]*\)/\11\2/' "$RUNSH" > "$T/ceil-moved.sh"
c0=$(ceil_runner "$RUNSH"); c1=$(ceil_runner "$T/ceil-moved.sh")
CASES=$((CASES + 1))
if [ -n "$c0" ] && [ "$c0" = "$ceil_docs" ] && [ -n "$c1" ] && [ "$c1" != "$ceil_docs" ]; then
  echo "  ok    13. HIP_TIER_CEILINGS is docs/VERIFICATION.md's row ($c0 s on the 5060 Ti and the RX 7600); a copy with one moved ($c1) is red"
else
  FAILS=$((FAILS + 1))
  echo "  FAIL  13. the ceilings: the runner's '${c0}', the row's '${ceil_docs}', the moved copy's '${c1}' (the first two equal and the third not, wanted)"
fi

# 14. the unset held by a run, no GPU: stub tools let the stage start, and
# a scratch tree with no host/ stops it at the copy; with
# CFT_TRANSCEND_MINPREC out of a copy's unset it stops at the environment
# check instead, naming the variable - in hip and in hip-tier, which share
# hip_setup (HIP_DEVICE=0 on each run: the stub lists one GPU, and a host's
# own HIP_DEVICE, the 5060 Ti's 1 in cft-gpu, would skip the stage)
envvars=(CFT_TRANSCEND_MINPREC=4000 XCL_EMULATION_MODE=hw_emu CFT_SEGRUN_PLANT=x CFT_HIP_TIER=fixed CFT_HIP_PROG_CHUNK=kmax)
repl=$(grep '^  unset CFT_DIVSQRT_FULL ' "$RUNSH" | sed 's/ CFT_TRANSCEND_MINPREC / /')
mkhip "$T/env0" || exit 1
mkhip "$T/env1" 'unset CFT_DIVSQRT_FULL' "$repl" || exit 1
stagelog() { ls -d "$1"/verify/state/*/"$2".log 2>/dev/null | tail -n 1; }
go "$T/env0" env0 HIP_ROOT="$T/stubroot" HIP_PLATFORM=nvidia HIP_DEVICE=0 PATH="$T/one:$PATH" "${envvars[@]}"
l0=$(stagelog "$T/env0" hip); r0=$RC
go "$T/env1" env1 HIP_ROOT="$T/stubroot" HIP_PLATFORM=nvidia HIP_DEVICE=0 PATH="$T/one:$PATH" "${envvars[@]}"
l1=$(stagelog "$T/env1" hip); r1=$RC
gotier "$T/env1" env1t HIP_ROOT="$T/stubroot" HIP_PLATFORM=nvidia HIP_DEVICE=0 PATH="$T/one:$PATH" "${envvars[@]}"
l2=$(stagelog "$T/env1" hip-tier); r2=$RC
CASES=$((CASES + 1))
if [ "${ROW:-}" != "" ] && [[ $ROW == *SKIP* ]]; then
  echo "  NOT RUN  14. the stage was skipped here, so the stubs did not let it start: $ROW"
  CASES=$((CASES - 1))
elif [ "$r0" = 1 ] && [ -n "$l0" ] && ! grep -q '^FAIL  the environment' "$l0" && grep -q '^FAIL  the copy of host/' "$l0" \
     && [ "$r1" = 1 ] && [ -n "$l1" ] && grep -q '^FAIL  the environment: the stage.s runs would inherit CFT_TRANSCEND_MINPREC - ' "$l1" \
     && [ "$r2" = 1 ] && [ -n "$l2" ] && grep -q '^FAIL  the environment: the stage.s runs would inherit CFT_TRANSCEND_MINPREC - ' "$l2"; then
  echo "  ok    14. with ${envvars[*]} exported the stage passes its environment check (it stops at the copy of host/); without CFT_TRANSCEND_MINPREC in the unset, hip and hip-tier FAIL at it, naming it"
  grep -m1 '^FAIL  the environment' "$l1" | cut -c1-160 | sed 's/^/          /'
else
  FAILS=$((FAILS + 1))
  echo "  FAIL  14. the unset by a run: the real runner rc $r0 ($(grep -m1 '^FAIL' "${l0:-/dev/null}" | cut -c1-120)); the copy rc $r1 ($(grep -m1 '^FAIL' "${l1:-/dev/null}" | cut -c1-120)) and hip-tier rc $r2 ($(grep -m1 '^FAIL' "${l2:-/dev/null}" | cut -c1-120))"
fi

# 20. hip_grammar (round 3's G3E), the runner's own text, fed made logs of
# hip-test -l fixed: (a)'s mark on stderr before each open, the open's
# device line next; the main handle's line before them is not (a)'s
sed -n '/^hip_grammar() {/,/^}/p' "$RUNSH" > "$T/grammar.sh"
gdev() { printf 'cft hip: hip:0 = %s; this libcft: HIP_ARCH 120, stage 64 MiB; tier %s, fixed kernels 40/40 registers%s\n' "$dev" "$1" "${2:-}"; }
gmark() { printf 'hip-test: (a) CFT_HIP_TIER="%s": its open'"'"'s CFT_HIP_INFO line next, tier %s wanted\n' "$1" "$2"; }
{ echo 'libcft build x'; gdev generic; echo fixed; echo '  a plant build; the route probe present; CFT_HIP_PLANT none; CFT_HIP_TIER of the caller unset'
  gmark "" fixed; gdev fixed ', PLANTS COMPILED IN, CFT_HIP_PLANT=none'; echo 'cft hip: CFT_HIP_CHUNK=64'
  gmark generic generic; gdev generic; gmark fixed fixed; gdev fixed; echo '12720 checks, 0 failed, 0 NOT RUN'; } > "$T/grammar-good.txt"
sed 's/; tier fixed, \(fixed kernels 40\/40 registers, PLANTS\)/; tier generic, \1/' "$T/grammar-good.txt" > "$T/grammar-old.txt"
awk '/CFT_HIP_TIER="generic"/ { print; getline; next } { print }' "$T/grammar-good.txt" > "$T/grammar-noline.txt"
{ gmark generic generic; gdev generic; gmark "" fixed; gdev fixed; gmark fixed fixed; gdev fixed; } > "$T/grammar-order.txt"
{ gmark "" fixed; gdev fixed; gmark generic generic; gdev generic; } > "$T/grammar-two.txt"
grammar() { bash -c '. "$1"; hip_grammar "$2"' _ "$T/grammar.sh" "$T/grammar-$1.txt"; }
g0=$(grammar good); q0=$?
g1=$(grammar old); q1=$?
g2=$(grammar noline); q2=$?
g3=$(grammar order); q3=$?
g4=$(grammar two); q4=$?
CASES=$((CASES + 1))
if [ "$q0" = 0 ] && [ "$g0" = '(a), its three opens read by their device lines: "" fixed, "generic" generic, "fixed" fixed' ] \
   && [ "$q1" = 1 ] && [[ $g1 == *'read "" generic, "generic" generic, "fixed" fixed' ]] \
   && [ "$q2" = 1 ] && [[ $g2 == *'"generic" no device line'* ]] \
   && [ "$q3" = 1 ] && [[ $g3 == *'read "generic" generic, "" fixed, "fixed" fixed' ]] \
   && [ "$q4" = 1 ] && [[ $g4 == '(a): 2 open(s) marked, '* ]]; then
  echo "  ok    20. hip_grammar: the three opens as wanted pass ($g0); \"\" opening generic, a mark with no device line, the words out of order and two marks alone each fail"
  echo "          $g1"
else
  FAILS=$((FAILS + 1))
  echo "  FAIL  20. hip_grammar: good rc $q0 '$g0'; \"\" generic rc $q1 '$g1'; no line rc $q2 '$g2'; out of order rc $q3 '$g3'; two rc $q4 '$g4'"
fi

# 21. the words the stages hold their tiers by (round 3's G3E), each on its
# marked line, and a copy without each red, naming it
tierwords() {  # <runner>: the words it lacks, by their markers
  local out=""
  grep 'HIP-OPEN-PROBE' "$1" | grep -q ' CFT_HIP_TIER=generic "\$H/hip-test" hip:0 -l open;' || out="$out HIP-OPEN-PROBE"
  grep 'HIP-TIER-GENERIC' "$1" | grep -qx '  export CFT_HIP_TIER=generic    # HIP-TIER-GENERIC' || out="$out HIP-TIER-GENERIC"
  grep 'HIP-CORPUS-TIER' "$1" | grep -q -- '--device hip:0 --tier generic); rc=' || out="$out HIP-CORPUS-TIER"
  grep 'HIP-TIER-DEFAULT' "$1" | grep -q ' env -u CFT_HIP_TIER CFT_HIP_INFO=1 "\$H/hip-test" hip:0 -l open;' || out="$out HIP-TIER-DEFAULT"
  sed -n '/^HIP_TIER_PLANTS="$/,/^"$/p' "$1" | grep -qx 'tier-old-default default open' || out="$out default-row"
  sed -n '/^HIP_TIER_PLANTS="$/,/^"$/p' "$1" | grep -qx 'tier-old-default leg-fixed-default fp256' || out="$out leg-row"
  echo "${out# }"
}
w0=$(tierwords "$RUNSH")
sed '/HIP-OPEN-PROBE/s/ CFT_HIP_TIER=generic / /' "$RUNSH" > "$T/tw-probe.sh"
sed '/HIP-TIER-GENERIC/s/^  export CFT_HIP_TIER=generic /  : /' "$RUNSH" > "$T/tw-export.sh"
sed '/HIP-CORPUS-TIER/s/ --tier generic)/)/' "$RUNSH" > "$T/tw-corpus.sh"
sed '/HIP-TIER-DEFAULT/s/ env -u CFT_HIP_TIER / env CFT_HIP_TIER=generic /' "$RUNSH" > "$T/tw-default.sh"
sed '/^tier-old-default default open$/d' "$RUNSH" > "$T/tw-row1.sh"
sed '/^tier-old-default leg-fixed-default fp256$/d' "$RUNSH" > "$T/tw-row2.sh"
w1=$(tierwords "$T/tw-probe.sh"); w2=$(tierwords "$T/tw-export.sh"); w3=$(tierwords "$T/tw-corpus.sh")
w4=$(tierwords "$T/tw-default.sh"); w5=$(tierwords "$T/tw-row1.sh"); w6=$(tierwords "$T/tw-row2.sh")
CASES=$((CASES + 1))
if [ -z "$w0" ] && [ "$w1" = HIP-OPEN-PROBE ] && [ "$w2" = HIP-TIER-GENERIC ] && [ "$w3" = HIP-CORPUS-TIER ] \
   && [ "$w4" = HIP-TIER-DEFAULT ] && [ "$w5" = default-row ] && [ "$w6" = leg-row ]; then
  echo "  ok    21. the probe names generic, hip exports it, the corpus leg names it, the default leg unsets the variable, the plant's two rows are in the table; a copy without each is red, naming it"
else
  FAILS=$((FAILS + 1))
  echo "  FAIL  21. the tier words: the runner lacks '$w0' (none wanted); the copies lack '$w1', '$w2', '$w3', '$w4', '$w5', '$w6' (each its own marker wanted)"
fi

# 24. the depths the stages run (round 3's G3F), each on its marked line:
# hip's device-test row at --scratch-depth 8192 (HIP-DEVTEST-DEPTH), its
# seq_check depths (HIP-SEQ-DEPTH), its reading of the depth leg's lines
# (HIP-DEPTH-TOP), and hip-tier's depth leg under CFT_HIP_TIER=fixed read
# the same way (HIP-TIER-DEPTH); a copy with each moved back - 2,048, the
# reading made a no-op, the tier generic - red, naming it
SEQD=2048    # the deep run stays at 2,048 (run.sh, section d: 8,192 cost the 5060 Ti past the 120 s G3F allowed)
depthwords() {  # <runner>: the words it lacks, by their markers
  local out=""
  grep 'HIP-DEVTEST-DEPTH' "$1" | grep -q '"--scratch-depth 8192:[0-9]*:[0-9]*"; do' || out="$out HIP-DEVTEST-DEPTH"
  grep 'HIP-SEQ-DEPTH' "$1" | grep -q "^  for dp in \"\" $SEQD; do" || out="$out HIP-SEQ-DEPTH"
  grep 'HIP-DEPTH-TOP' "$1" | grep -q '^  if r=$(hip_depth_top "$L/hiptest-depth.txt"); then ' || out="$out HIP-DEPTH-TOP"
  grep 'HIP-TIER-DEPTH' "$1" | grep -q ' env CFT_HIP_INFO=1 CFT_HIP_TIER=fixed "$H/hip-test" hip:0 -l depth -s small; rc=' || out="$out HIP-TIER-DEPTH"
  awk '/^  # ---- hip-test.s depth leg under the tier/ { on = 1 } on && /^  hip_tier "\$g" "hip-test depth, fixed" fixed / { n++ } END { exit n == 1 ? 0 : 1 }' "$1" || out="$out tier-read"
  echo "${out# }"
}
v0=$(depthwords "$RUNSH")
sed '/HIP-DEVTEST-DEPTH/s/"--scratch-depth 8192:/"--scratch-depth 2048:/' "$RUNSH" > "$T/dw-devtest.sh"
sed "/HIP-SEQ-DEPTH/s/ $SEQD; do/ 2048X; do/" "$RUNSH" > "$T/dw-seq.sh"
sed '/HIP-DEPTH-TOP/s/^  if r=.*/  :    # HIP-DEPTH-TOP/' "$RUNSH" > "$T/dw-top.sh"
sed '/HIP-TIER-DEPTH/s/ CFT_HIP_TIER=fixed / CFT_HIP_TIER=generic /' "$RUNSH" > "$T/dw-tier.sh"
sed '/^  hip_tier "\$g" "hip-test depth, fixed" fixed /d' "$RUNSH" > "$T/dw-read.sh"
v1=$(depthwords "$T/dw-devtest.sh"); v2=$(depthwords "$T/dw-seq.sh"); v3=$(depthwords "$T/dw-top.sh")
v4=$(depthwords "$T/dw-tier.sh"); v5=$(depthwords "$T/dw-read.sh")
CASES=$((CASES + 1))
if [ -z "$v0" ] && [ "$v1" = HIP-DEVTEST-DEPTH ] && [ "$v2" = HIP-SEQ-DEPTH ] && [ "$v3" = HIP-DEPTH-TOP ] \
   && [ "$v4" = HIP-TIER-DEPTH ] && [ "$v5" = tier-read ]; then
  echo "  ok    24. device-test at 8,192, seq_check at \"\" and $SEQD, the depth leg read to the cap in hip, and hip-tier's depth leg under fixed with its tier read; a copy without each is red, naming it"
else
  FAILS=$((FAILS + 1))
  echo "  FAIL  24. the depths: the runner lacks '$v0' (none wanted); the copies lack '$v1', '$v2', '$v3', '$v4', '$v5' (each its own marker wanted)"
fi

# 25. hip_depth_top (round 3's G3F), the runner's own text, fed made logs of
# hip-test -l depth: its six depths to the cap pass; a leg that stops at
# 2,048 (G2B's cap), one whose top line runs slot 4,095, and one whose top
# line tells the walk from 8,192 rather than 4,096 each fail
sed -n '/^hip_depth_top() {/,/^}/p' "$RUNSH" > "$T/depthtop.sh"
dline() { printf '  depth %d: the walk, plain and strict, and slot %d held to the software handle at %d; the plain walk told from one at %d\n' "$1" "$2" "$1" "$3"; }
{ echo 'depth'; for d in 256 512 1024 2048 4096 8192; do dline $d $((d - 1)) $((d / 2)); done; echo '  depth: 0 failed'; } > "$T/depth-good.txt"
head -n 5 "$T/depth-good.txt" > "$T/depth-short.txt"
sed 's/ slot 8191 held / slot 4095 held /' "$T/depth-good.txt" > "$T/depth-slot.txt"
sed 's/ told from one at 4096$/ told from one at 8192/' "$T/depth-good.txt" > "$T/depth-half.txt"
dtop() { bash -c '. "$1"; hip_depth_top "$2"' _ "$T/depthtop.sh" "$T/depth-$1.txt"; }
d0=$(dtop good); e0=$?
d1=$(dtop short); e1=$?
d2=$(dtop slot); e2=$?
d3=$(dtop half); e3=$?
CASES=$((CASES + 1))
if [ "$e0" = 0 ] && [[ $d0 == "the depth leg's lines: 256 512 1024 2048 4096 8192, "* ]] \
   && [ "$e1" = 1 ] && [[ $d1 == "the depth leg's lines read '256 512 1024 2048', "* ]] \
   && [ "$e2" = 1 ] && [[ $d2 == "the depth leg's lines read '256 512 1024 2048 4096', "* ]] \
   && [ "$e3" = 1 ] && [[ $d3 == "the depth leg's lines read '256 512 1024 2048 4096', "* ]]; then
  echo "  ok    25. hip_depth_top: the six depths to 8,192 pass; a leg stopping at 2,048, a top line at slot 4,095 and one told from 8,192 each fail"
  echo "          $d1"
else
  FAILS=$((FAILS + 1))
  echo "  FAIL  25. hip_depth_top: good rc $e0 '$d0'; to 2,048 rc $e1 '$d1'; slot rc $e2 '$d2'; half rc $e3 '$d3'"
fi

if [ "$GPU" = 1 ]; then
  echo "== the failures (a copy of the runner; ROOT links this tree's own entries; real builds)"
  # A tree whose entries are this one's, but for verify/, which holds the copy.
  # The stage copies host/ (no git here) into its run's own directory.
  link_tree() {
    local d=$1 e
    mkdir -p "$d"
    for e in "$ROOT"/* "$ROOT"/.[!.]*; do
      [ -e "$e" ] || continue
      case "$(basename "$e")" in verify|.git) continue;; esac
      ln -s "$e" "$d/$(basename "$e")"
    done
  }
  cat > "$T/stub-hip-test" << 'EOF'
#!/bin/sh
echo "libcft build unknown"
echo 'cft_open("hip:0"): no such device - cft_open: hip:0 names GPU 0, and the HIP runtime sees 0 (hip:0 to hip:-1) - none at all'
exit 2
EOF
  chmod +x "$T/stub-hip-test"
  # sel <n>: whether the case runs - every one, or those HIP_TEST_ONLY names
  # (round 3's G3E: each case is a real build, minutes on a GPU); a case
  # left out is named NOT RUN, and counted in no total
  sel() {
    [ -z "${HIP_TEST_ONLY:-}" ] && return 0
    case " $HIP_TEST_ONLY " in *" $1 "*) return 0;; esac
    echo "  NOT RUN  $1. (HIP_TEST_ONLY=\"$HIP_TEST_ONLY\")"
    return 1
  }

  # 5. the lister shows the GPU, the runtime (a stub) sees none
  if sel 5; then
  link_tree "$T/zero"
  mkhip "$T/zero" HIP-OPEN-PROBE \
    '  hip_cmd "$L/open.txt" env CFT_HIP_INFO=1 "$HIP_TEST_STUB" hip:0 -l open; rc=$?    # the control: the probe is a stub' || exit 1
  t0=$(date +%s)
  go "$T/zero" zero HIP_TEST_STUB="$T/stub-hip-test"
  log=$(ls -d "$T"/zero/verify/state/*/hip.log 2>/dev/null | head -n 1)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q 'but the HIP runtime of this build sees none: cft_open("hip:0"): no such device - cft_open: hip:0 names GPU 0, and the HIP runtime sees 0' "$log" \
     && grep -qE '^FAIL  .* lists [1-9][0-9]* GPU\(s\) for HIP_PLATFORM=[a-z]+ and HIP_DEVICE=[0-9]+ among them' "$log" \
     && ! grep -q '^== plants' "$log"; then
    echo "  ok    5. a runtime that sees no GPU where the lister shows one: FAIL naming both, nothing after the probe ($(( $(date +%s) - t0 )) s)"
    grep -m1 '^FAIL  ' "$log" | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  5. a runtime that sees no GPU where the lister shows one: rc $RC, $VERDICT"
    [ -n "$log" ] && tail -n 20 "$log" | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi

  # 6. a plant whose run is made without it
  pl=${HIP_TEST_BYPASS:-drop-flag}
  if sel 6; then
  link_tree "$T/bypass"
  mkhip "$T/bypass" HIP-PLANT-RUN \
    '  if [ "$pl" = "$HIP_TEST_BYPASS" ]; then "$@" > "$out" 2>&1; rc=$?; else CFT_HIP_PLANT=$pl "$@" > "$out" 2>&1; rc=$?; fi    # the control: one plant not set' || exit 1
  t0=$(date +%s)
  go "$T/bypass" bypass HIP_TEST_BYPASS="$pl"
  log=$(ls -d "$T"/bypass/verify/state/*/hip.log 2>/dev/null | head -n 1)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q "^FAIL  plant $pl did not turn its check red" "$log" \
     && grep -q '^FAIL  the plants: a check a plant cannot turn red proves nothing' "$log" \
     && ! grep -q '^== corpora' "$log"; then
    echo "  ok    6. plant $pl run without its plant: FAIL naming it, no leg after the plants ($(( $(date +%s) - t0 )) s)"
    grep '^FAIL  \|^  RED ' "$log" | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  6. plant $pl run without its plant: rc $RC, $VERDICT"
    [ -n "$log" ] && tail -n 25 "$log" | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi

  # 7 and 8: the same, for one of round 2's plants each, a run each
  bypass() {  # <case> <plant> <how its check is judged>
    local c=$1 bp=$2 w=$3 d="$T/bypass-$2" log
    link_tree "$d"
    mkhip "$d" HIP-PLANT-RUN \
      '  if [ "$pl" = "$HIP_TEST_BYPASS" ]; then "$@" > "$out" 2>&1; rc=$?; else CFT_HIP_PLANT=$pl "$@" > "$out" 2>&1; rc=$?; fi    # the control: one plant not set' || return 1
    t0=$(date +%s)
    go "$d" "bypass-$bp" HIP_TEST_BYPASS="$bp"
    log=$(ls -d "$d"/verify/state/*/hip.log 2>/dev/null | head -n 1)
    CASES=$((CASES + 1))
    if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
       && grep -q "^FAIL  plant $bp did not turn its check red" "$log" \
       && grep -q '^FAIL  the plants: a check a plant cannot turn red proves nothing' "$log" \
       && ! grep -q '^== corpora' "$log"; then
      echo "  ok    $c. plant $bp ($w) run without its plant: FAIL naming it, no leg after the plants ($(( $(date +%s) - t0 )) s)"
      grep "^FAIL  plant $bp " "$log" | sed 's/^/          /'
    else
      FAILS=$((FAILS + 1))
      echo "  FAIL  $c. plant $bp run without its plant: rc $RC, $VERDICT"
      [ -n "$log" ] && tail -n 25 "$log" | sed 's/^/          | /'
      [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
    fi
  }
  if sel 7; then bypass 7 full-refuse "the route proof alone, on both sides" || exit 1; fi
  if sel 8; then bypass 8 aug-flags "hip-test's count of failed checks" || exit 1; fi

  # 9. the plants' build cut back to its two tools: the plants' copy keeps
  # the default build's library, through which a Python check under a plant
  # is green - the stage must FAIL on the device line that does not name it
  if sel 9; then
  link_tree "$T/nolib"
  mkhip "$T/nolib" HIP-PLANTS-BUILD \
    '  pt=(hip-corpus hip-test)    # the control: the plants build their two tools alone' || exit 1
  t0=$(date +%s)
  go "$T/nolib" nolib
  log=$(ls -d "$T"/nolib/verify/state/*/hip.log 2>/dev/null | head -n 1)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q '^FAIL  plant bank-mode did not turn its check red: .* exited 0, .*and no device line names the plant' "$log" \
     && grep -q '^FAIL  the plants: a check a plant cannot turn red proves nothing' "$log" \
     && ! grep -q '^== corpora' "$log"; then
    echo "  ok    9. the plants' library left the default build's: the Python check under bank-mode green, the stage FAILS on its device line ($(( $(date +%s) - t0 )) s)"
    grep '^FAIL  plant ' "$log" | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  9. the plants' library left the default build's: rc $RC, $VERDICT"
    [ -n "$log" ] && tail -n 25 "$log" | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi

  # round 3's G3D-1: 15 to 19
  # the bypass of 6 for a list of plants, by name (HIP_TEST_BYPASS)
  bplist='  case " $HIP_TEST_BYPASS " in *" $pl "*) "$@" > "$out" 2>&1; rc=$?;; *) CFT_HIP_PLANT=$pl "$@" > "$out" 2>&1; rc=$?;; esac    # the control: the named plants not set'
  # 15. hip-tier: a lane plant and a route plant, each run made without it,
  # and (round 3's G3E) tier-old-default on its two rows: the default leg's
  # command, read by its device lines, and the fixed leg's (a)
  if sel 15; then
  link_tree "$T/tbypass"
  mkhip "$T/tbypass" HIP-PLANT-RUN "$bplist" || exit 1
  t0=$(date +%s)
  gotier "$T/tbypass" tbypass HIP_TEST_BYPASS="fixed-rmm fixed-refuse tier-old-default"
  log=$(stagelog "$T/tbypass" hip-tier)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q '^FAIL  plant fixed-rmm did not turn its check red' "$log" \
     && grep -q '^FAIL  plant fixed-refuse did not turn its check red' "$log" \
     && grep -q '^FAIL  plant tier-old-default did not turn its check red: hip-test hip:0 -l open, CFT_HIP_TIER unset - 0 of its [1-9][0-9]* device lines say another tier than fixed' "$log" \
     && grep -q '^FAIL  plant tier-old-default did not turn its check red: hip-test hip:0 -l fixed -f fp256 - .*, and 0 of its 0 printed failures are (a).s tier line for "".*, and the stage reads (a).s opens as wanted' "$log" \
     && grep -q '^FAIL  the plants: a check a plant cannot turn red proves nothing' "$log" \
     && ! grep -q '^== the differential streams' "$log"; then
    echo "  ok    15. hip-tier: fixed-rmm (a lane plant), fixed-refuse (a route plant) and tier-old-default (G3E's, on its two rows) run without their plants: FAIL naming each, no leg after the plants ($(( $(date +%s) - t0 )) s)"
    grep '^FAIL  plant fixed-r\|^FAIL  plant tier-old-default' "$log" | cut -c1-220 | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  15. hip-tier's plants run without them: rc $RC, $VERDICT"
    [ -n "$log" ] && tail -n 25 "$log" | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi

  # 16. the device probe's tier word: the probe without CFT_HIP_TIER=generic
  # opens the default, fixed (round 3's G3E; until then the probe named no
  # tier, and this case took the tier out of the unset and exported fixed)
  if sel 16; then
  link_tree "$T/notier"
  mkhip "$T/notier" HIP-OPEN-PROBE "$(grep 'HIP-OPEN-PROBE' "$RUNSH" | sed 's/ CFT_HIP_TIER=generic / /')" || exit 1
  t0=$(date +%s)
  go "$T/notier" notier
  log=$(stagelog "$T/notier" hip)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q '^FAIL  the device probe (hip-test hip:0 -l open, CFT_HIP_TIER=generic on its line) does not say tier generic: cft hip: hip:0 = .*; tier fixed, ' "$log" \
     && ! grep -q '^== plants' "$log"; then
    echo "  ok    16. the probe without CFT_HIP_TIER=generic, which opens the default: FAIL at the device probe, naming it and quoting its line, nothing after it ($(( $(date +%s) - t0 )) s)"
    grep -m1 '^FAIL  the device probe' "$log" | cut -c1-200 | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  16. the device probe's tier word: rc $RC, $VERDICT"
    [ -n "$log" ] && tail -n 20 "$log" | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi

  # 17. a leg's own command setting the tier: every plant run of hip under it
  if sel 17; then
  link_tree "$T/legtier"
  mkhip "$T/legtier" HIP-PLANT-RUN \
    '  CFT_HIP_TIER=fixed CFT_HIP_PLANT=$pl "$@" > "$out" 2>&1; rc=$?    # the control: each plant run made under the fixed tier' || exit 1
  t0=$(date +%s)
  go "$T/legtier" legtier
  log=$(stagelog "$T/legtier" hip)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q '^  FAIL  plants, plant-flip: 1 of its 1 device lines say another tier than generic, which this leg runs: cft hip: hip:0 = .*; tier fixed, ' "$log" \
     && grep -q '^FAIL  plant-flip: a device line says another tier than generic' "$log" \
     && ! grep -q '^== corpora' "$log"; then
    echo "  ok    17. every plant run of hip made under CFT_HIP_TIER=fixed by its command: FAIL naming the plant logs whose lines say fixed ($(grep -c '^FAIL  plant-.*: a device line says another tier than generic' "$log") of them; $(( $(date +%s) - t0 )) s)"
    grep -m1 '^  FAIL  plants, plant-flip: ' "$log" | cut -c1-200 | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  17. a leg's tier word: rc $RC, $VERDICT"
    [ -n "$log" ] && tail -n 20 "$log" | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi

  # 18. the real runner under an exported tier and CFT_TRANSCEND_MINPREC, cut at the plants
  if sel 18; then
  link_tree "$T/heldtier"
  mkhip "$T/heldtier" HIP-PLANT-RUN \
    '  if [ "$pl" = "$HIP_TEST_BYPASS" ]; then "$@" > "$out" 2>&1; rc=$?; else CFT_HIP_PLANT=$pl "$@" > "$out" 2>&1; rc=$?; fi    # the control: one plant not set' || exit 1
  t0=$(date +%s)
  go "$T/heldtier" heldtier HIP_TEST_BYPASS=drop-flag CFT_HIP_TIER=fixed CFT_TRANSCEND_MINPREC=4000
  log=$(stagelog "$T/heldtier" hip)
  nd=$(grep -a '^cft hip: hip:0 = ' "${log:-/dev/null}" | grep -c .)
  ng=$(grep -a '^cft hip: hip:0 = ' "${log:-/dev/null}" | grep -cF '; tier generic, ')
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] && [ "$nd" -gt 0 ] && [ "$ng" = "$nd" ] \
     && [ "$(grep -c '^FAIL  ' "$log")" = 2 ] && grep -q '^FAIL  plant drop-flag did not turn its check red' "$log" \
     && grep -q '^FAIL  the plants: a check a plant cannot turn red proves nothing' "$log"; then
    echo "  ok    18. CFT_HIP_TIER=fixed and CFT_TRANSCEND_MINPREC=4000 exported to the real runner: the only FAIL lines drop-flag's, bypassed; $nd device lines, every one tier generic ($(( $(date +%s) - t0 )) s)"
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  18. the unset under an exported tier: rc $RC, $VERDICT; $ng of $nd device lines say tier generic; FAIL lines: $(grep -c '^FAIL  ' "${log:-/dev/null}") (2 wanted)"
    [ -n "$log" ] && grep '^FAIL  ' "$log" | head -n 8 | sed 's/^/          | /'
  fi
  fi

  # 19. a stream that is not the recorded one: hip-tier's hip-fmadiff seed moved
  if sel 19; then
  link_tree "$T/seed"
  mkhip "$T/seed" 'HIP_TIER_FMADIFF_SEED=' 'HIP_TIER_FMADIFF_SEED=20261111' || exit 1
  t0=$(date +%s)
  gotier "$T/seed" seed
  log=$(stagelog "$T/seed" hip-tier)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q "^FAIL  the stream hip-fmadiff --format fp256 --stream study --op fma; the first chunk's inputs [0-9a-f]*, not the recorded b07642724a9ebae3" "$log" \
     && [ "$(grep -c '^FAIL  the stream hip-fmadiff ' "$log")" = 16 ] && ! grep -q '^FAIL  the stream hip-progdiff ' "$log" \
     && grep -q '^FAIL  the streams: ' "$log" && ! grep -q '^== corpora' "$log"; then
    echo "  ok    19. hip-tier's hip-fmadiff seed moved: FAIL naming each of its 16 streams by its first chunk, hip-progdiff's held, nothing after the streams ($(( $(date +%s) - t0 )) s)"
    grep -m1 '^FAIL  the stream hip-fmadiff ' "$log" | cut -c1-200 | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  19. a stream off the record: rc $RC, $VERDICT; $(grep -c '^FAIL  the stream hip-fmadiff ' "${log:-/dev/null}") of 16 fmadiff streams named"
    [ -n "$log" ] && grep '^FAIL  ' "$log" | head -n 6 | cut -c1-200 | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi

  # round 3's G3E: 22 and 23
  # 22. hip without its export of generic: its runs open the default, fixed
  if sel 22; then
  link_tree "$T/noexport"
  mkhip "$T/noexport" HIP-TIER-GENERIC '  :    # the control: no tier exported, so every run opens the default' || exit 1
  t0=$(date +%s)
  go "$T/noexport" noexport
  log=$(stagelog "$T/noexport" hip)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q '^  FAIL  plants, plant-flip: 1 of its 1 device lines say another tier than generic, which this leg runs: cft hip: hip:0 = .*; tier fixed, ' "$log" \
     && grep -q '^FAIL  plant-flip: a device line says another tier than generic' "$log" \
     && grep -q '^FAIL  the plants: a check a plant cannot turn red proves nothing' "$log" \
     && ! grep -q '^== corpora' "$log"; then
    echo "  ok    22. hip without its export of generic: FAIL naming the plant logs whose lines say fixed, the default ($(grep -c '^FAIL  plant-.*: a device line says another tier than generic' "$log") of them; $(( $(date +%s) - t0 )) s)"
    grep -m1 '^  FAIL  plants, plant-flip: ' "$log" | cut -c1-200 | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  22. hip without its export of generic: rc $RC, $VERDICT"
    [ -n "$log" ] && grep '^FAIL  ' "$log" | head -n 6 | cut -c1-200 | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi

  # 23. hip-tier's default leg made to name generic: red at the default
  if sel 23; then
  link_tree "$T/notdefault"
  mkhip "$T/notdefault" HIP-TIER-DEFAULT "$(grep 'HIP-TIER-DEFAULT' "$RUNSH" | sed 's/ env -u CFT_HIP_TIER / env CFT_HIP_TIER=generic /')" || exit 1
  t0=$(date +%s)
  gotier "$T/notdefault" notdefault
  log=$(stagelog "$T/notdefault" hip-tier)
  CASES=$((CASES + 1))
  if [ "$RC" = 1 ] && [ "$VERDICT" = "$FAIL1" ] && [ -n "$log" ] \
     && grep -q '^FAIL  the default: hip-test hip:0 -l open with CFT_HIP_TIER unset exited 0, and 0 of its [1-9][0-9]* device lines say tier fixed, the default since round 3.s G3E.*: cft hip: hip:0 = .*; tier generic, ' "$log" \
     && ! grep -q '^== plants' "$log"; then
    echo "  ok    23. hip-tier's default leg given CFT_HIP_TIER=generic: FAIL at the default, quoting a line that says generic, nothing after it ($(( $(date +%s) - t0 )) s)"
    grep -m1 '^FAIL  the default' "$log" | cut -c1-200 | sed 's/^/          /'
  else
    FAILS=$((FAILS + 1))
    echo "  FAIL  23. hip-tier's default leg: rc $RC, $VERDICT"
    [ -n "$log" ] && tail -n 20 "$log" | sed 's/^/          | /'
    [ -z "$log" ] && tail -n 20 "$OUT" | sed 's/^/          | /'
  fi
  fi
fi

echo
echo "test-hip-stage: $CASES cases, $FAILS failed$([ "$GPU" = 1 ] || echo "; the failures (5 to 9, 15 to 19, 22 and 23) need --gpu on a host where the stage runs")"
[ "$FAILS" -eq 0 ]
