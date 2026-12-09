#!/usr/bin/env python3
"""check_error_slots.py - every error sentence a fixed buffer can cut either
fits or is cut visibly, and a sentence that would not fit fails this check.

    python host/tools/check_error_slots.py --check     # what verify/run.sh runs
    python host/tools/check_error_slots.py --list      # every site, tightest first

Why: a refusal says what is wrong by name, and a sentence cut by its buffer
loses its LAST clause, usually the one that says what to do. Study ERRLEN
(2026-12-09) found four backend sentences cut at cft-serve and six of
libcft's cut by a long artifact string. Nothing read the tails.

What it reads (text only: a few seconds, no compiler):
  libcft     host/src/device.c, program.c: cft_set_error and CFT_SAY, into
             the error slot (CFT_ERRMSG_MAX - 1 characters).
  remote     host/src/backend_remote.c: set_err into g_err (CFTR_MSG_MAX - 1)
             and snprintf into g_sock_err.
  serve      host/tools/cft-serve.c: snprintf into answer.why/msg and the
             connection's open_why (CFTR_MSG_MAX - 1), and fail_with's own
             wrapper, "what: strerror - detail".
  hip, xrt   the GPU's and the card's sentences (std::string, never cut in
             their own process; HIP's fmt_str holds 1,023). They meet a slot
             where cft-serve's fail_with puts the wrapper in front of them,
             so each is held to CFTR_MSG_MAX - 1 - the wrapper's worst case.

The rule: each site's worst case is its format's literal text, plus
 - for each %s, the DECLARED bound of the argument as written (STR below: the
   argument, its bound, and the code that makes it true; a string literal or
   a ternary of literals needs none);
 - for each number, its type's widest text, LP64 (NUM below refines a few).
An argument with no declared bound FAILS, naming the site, so a new sentence
must declare its strings. A site whose worst case does not fit must be on
EXCEPTIONS with its reason; an entry that is no longer needed fails too.
Every run also shows the check can fail: five mutants (a sentence
lengthened, a %s undeclared, an exception removed, CFTR_MSG_MAX back to 512,
a #define'd format's lines after its first literal moved to column 0 and
lengthened) are applied in memory and each must produce a failure.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOST = os.path.dirname(HERE)

# ---------------------------------------------------------------- tables
# STR[(group, argument as written)] = (bound in characters, why it holds).
# group: libcft, remote, serve, hip, xrt.  (None, arg) answers every group.
def A(path, rx):                     # the longest literal in a table's initialiser
    return ('arr', path, rx)


def CALLS(*fi):                      # every literal a function is called with
    return ('calls', list(fi))


def AS(path, var):                   # every literal a variable is assigned
    return ('assign', path, var)


def INT(path, rx, delta=0):          # a size read from the code
    return ('int', path, rx, delta)


OPN = ('max', A('src/device.c', r'(?s)cft_op_name\(cft_op op\)\s*\{.*?names\[\]\s*=\s*'), 8)
RFM = ('fn', lambda: max(4 * spec_value(A('src/softfloat.c', r'cft_sf_formats\[[^\]]*\]\s*=\s*'), None) + 3, 16))
FMN = ('max', A('src/softfloat.c', r'cft_sf_formats\[[^\]]*\]\s*=\s*'), 7)
PROG = 'src/program.c'
REM = 'src/backend_remote.c'
XRT = 'src/backend_xrt.cpp'
HIP = 'src/backend_hip.cpp'

def FMTSITE(path, prefix):           # the worst case of one fmt_str sentence
    return ('fn', lambda: fmtsite_value(path, prefix))


def fmtsite_value(path, prefix):
    for line, a in calls(CTX['text'][path], 'fmt_str'):
        f = lits(a[0])
        if f is not None and unesc(f).startswith(prefix):
            return fmt_worst('hip', f, a[1:], None)
    raise Undeclared('no fmt_str sentence starting ' + prefix)


# STR[(group, argument as written)] = (bound, why it holds): a bound is a
# number, the name of a number derived from the code, or a recipe that reads
# the code that makes it true (A, CALLS, AS, INT above).
STR = {
    (None, 'who'): ('who', "a public function's name: the longest in cft.h (derived)"),
    ('libcft', 'entry'): (CALLS(('cft_device_format_refusal', 2), ('cft_op_group_refusal', 1),
                                ('cft_composed_refusal', 0)), 'every literal the three refusals are called with'),
    ('libcft', 'needs'): (CALLS(('cft_composed_refusal', 1)), 'every literal it is called with'),
    ('libcft', 'field'): (CALLS(('cft_seq_cap_refusal', 0)), 'every literal it is called with'),
    ('libcft', 'units'): (CALLS(('cft_seq_cap_refusal', 3)), 'every literal it is called with'),
    ('libcft', 'caps_field'): (CALLS(('cft_seq_cap_refusal', 4)), 'every literal it is called with'),
    ('libcft', 'group_names[g]'): (A('src/device.c', r'group_names\[8\]\s*=\s*'), 'the table'),
    ('libcft', 'group_names[group]'): (A('src/device.c', r'group_names\[8\]\s*=\s*'), 'the table'),
    ('libcft', 'render_format_mask(CFT_FORMAT_MASK_BUILD, have, sizeof have)'): (RFM, 'four names and three spaces'),
    ('libcft', 'render_format_mask(mask, have, sizeof have)'): (RFM, 'four names and three spaces'),
    ('libcft', 'name'): (('max', OPN, A(PROG, r'seq_ctrl\[\]\s*=\s*')), 'cft_op_name or seq_ctrl[].name'),
    ('libcft', 'seq_ctrl[SEQ_NCTRL - 1].name'): (A(PROG, r'seq_ctrl\[\]\s*=\s*'), 'the table'),
    ('libcft', 'least'): (AS(PROG, 'least'), 'its one assignment'),
    ('libcft', 'regname[f]'): (A(PROG, r'regname\[4\]\s*=\s*'), 'the table'),
    ('libcft', 'flagname[f]'): (A(PROG, r'flagname\[4\]\s*=\s*'), 'the table'),
    ('libcft', 'opnd[which]'): (A(PROG, r'opnd\[3\]\s*=\s*'), 'the table'),
    ('libcft', 'nm[d.op - SEQ_STL]'): (A(PROG, r'nm\[4\]\s*=\s*'), 'the table'),
    ('libcft', 'side[which].name'): (A(PROG, r'side\[2\]\s*=\s*'), "the two literals in side[]'s initialiser"),
    ('libcft', 'cft_seq_flag_names(SEQ_FLAGS_KNOWN, known, sizeof known)'):
        (INT('include/cft_seq_flags.h', r'CFT_SEQ_FLAG_NAMES_MAX\s+(\d+)u', -1), 'what the buffer it fills is sized for'),
    # the remote client
    ('remote', 'R->url'): (INT(REM, r'char\s+url\[(\d+)\]', -1), 'rdev.url, filled by a bounded snprintf'),
    ('remote', 'host'): (INT(REM, r'char host\[(\d+)\]', -1), 'host[], filled by parse_url with its size'),
    ('remote', 'port'): (INT(REM, r'char host\[\d+\], port\[(\d+)\]', -1), 'port[], filled by parse_url with its size'),
    ('remote', 'what'): (CALLS(('w_fail', 0), ('p_fail', 0)), 'every literal it is called with'),
    ('hip', 'D->prop.name'): (255, "hipDeviceProp_t::name is a char[256] in HIP's header"),
    ('hip', 'arch_of(D->prop)'): (255, "gcnArchName is a char[256] in HIP's header; the other branch is \"sm_%d%d\""),
    ('hip', 'D.poison_why'): (FMTSITE(HIP, '%s failed: %s ('), 'the sentence fail_device builds and keeps'),
    ('hip', 'why'): (FMTSITE(HIP, '%s failed: %s ('), 'the sentence fail_device builds'),
    ('xrt', 'how'): (CALLS(('lose_outputs', 1)), 'every literal it is called with'),
    ('xrt', 'why'): (('max', INT(XRT, r'char why\[(\d+)\]', -1), AS(XRT, 'why')),
                     "tile_select's why[320], or every sentence read_image assigns"),
    ('hip', 'fk[q]'): (A(HIP, r'fk\[4\]\s*=\s*'), 'the table'),
    ('remote', 'g_sock_err'): ('sock', 'the slot itself, whole'),
    ('remote', 'msg'): (INT(REM, r'char why\[(\d+)\]', -1), 'poison() gets literals or a why[] buffer, none larger than the first one'),
    ('remote', '(const char *)p'): ('msg', "the server's message, whole: cft-serve keeps CFTR_MSG_MAX - 1 of it; "
                                    "another server's longer payload is cut here (the protocol bounds it only at CFTR_MAX_PAYLOAD)"),
    ('remote', '#name'): (('fn', lambda: max(len(a[0]) for t in [CTX['text'][REM]] for _, a in calls(t, 'W_SYM'))),
                          "the argument of a W_SYM(...) use: a ws2_32 function's name"),
    # cft-serve
    ('serve', 'opname'): (AS('tools/cft-serve.c', 'opname'), 'its one assignment'),
    ('serve', 'what'): ('what', 'every literal the answer functions are called with (derived)'),
    ('serve', 'detail'): ('detail', "a sentence behind the wrapper: libcft's slot, or a backend's, each held to this by its own row"),
    ('serve', 'cft_last_error()'): ('detail', 'as detail'),
    ('serve', 'cft_strerror(st)'): ('strerror', 'the longest cft_strerror text (derived)'),
    # the GPU backend (std::string, never cut in its own process)
    ('hip', 'platform_name()'): (6, '"amd" or "nvidia"'),
    ('hip', 'names'): (200, 'the plant names, a short fixed list'),
    ('hip', 'what'): (CALLS(('fail_device', 2)), 'every literal (or "launching " + kernel) it is called with'),
    ('hip', 'kernel'): (CALLS(('check_launch', 2)), 'every literal it is called with'),
    ('hip', 'grammar'): (AS(HIP, 'grammar'), 'its one initialiser'),
    ('hip', 'tnm'): (AS(HIP, 'tnm'), 'its one assignment'),
    # the card's backend
    ('xrt', 'J.what'): (AS(XRT, 'J.what'), 'every literal the job is given'),
    ('xrt', 'what'): (AS(XRT, 'J.what'), 'the job\'s words'),
    ('xrt', 'J.oom_words'): (AS(XRT, 'J.oom_words'), 'every literal the job is given'),
    ('xrt', 'D->caps_refusal'): (AS(XRT, 'D->caps_refusal'), 'its assignments'),
    ('xrt', 'buf'): (('intmax', XRT, r'char buf\[(\d+)\]', -1), 'a char buf[] filled by a bounded snprintf (each is its own row)'),
    ('xrt', 'one'): (15, 'char one[16], one "0x%x"'),
    ('xrt', 'known'): (100, 'the KNOWN_VERSIONS, six of them, ", 0x%x" each'),
    ('xrt', 'hexv'): (10, 'a hex32 and its 0x'),
    ('xrt', 'words(c, c2)'): (40, '"CAPS 0x" + 8 digits + " CAPS2 0x" + 8 digits'),
    ('xrt', 'words(D->caps_words[0], D->caps_words[1])'): (40, 'as words(c, c2)'),
    ('xrt', 'B.lost_why'): (('max', AS(XRT, 'B.lost_why'), AS(XRT, 'B->lost_why')), 'every sentence it is given'),
    ('xrt', 'name'): (CALLS(('instrument_seed', 0)), 'every literal it is called with'),
}
# Arguments that are a caller's or an operator's string, carried whole, which
# no code bounds: left out of the worst case, each named once with its class.
E_WHY = 'external text our code does not bound'
ARG_EXC = {
    ('remote', 'gai_strerror(rc)'): ('E', E_WHY + ': the C library text (backend_remote.c:675, :712)'),
    ('remote', 'strerror(errno)'): ('E', E_WHY + ': the C library text (backend_remote.c:618)'),
    ('remote', 'addr'): ('U', "the server operator bind address (backend_remote.c:712)"),
    ('hip', 'CFT_HIP_ARCH'): ('E', E_WHY + ": the build architecture tokens, from the make line"),
    ('hip', 'g_err'): ('R', 'a sentence already held at its own row, quoted inside another (backend_hip.cpp:1568)'),
    ('xrt', 'std::strerror(err)'): ('E', E_WHY + ': the C library text (read_image)'),
    ('xrt', 'std::strerror(errno)'): ('E', E_WHY + ': the C library text (read_image)'),
    ('xrt', 'path'): ('U', "the caller artifact path, in read_image's sentences"),
    ('xrt', 'e.what()'): ('E', E_WHY + ": XRT exception text (about ten XRT sentences)"),
    ('xrt', 'w'): ('E', E_WHY + ": XRT exception text, copied from e.what()"),
    ('xrt', 'declared'): ('E', E_WHY + ': the xclbin compute-unit names, space separated'),
    ('xrt', 'not_tiles'): ('E', E_WHY + ': the xclbin compute-unit names, space separated'),
    ('xrt', 'also'): ('E', E_WHY + ': the xclbin compute-unit names'),
    ('xrt', 'hit'): ('E', E_WHY + ": a compute unit name from the xclbin"),
    ('xrt', 'compute unit inside tile_name(...)'): ('E', E_WHY + ': the cu name in every "tile N (cu)"'),
    ('xrt', 'faulty tiles after the first in at_where(J)'): ('E', E_WHY + ": one more \"(tile N (cu) STATUS 0x...)\" per faulty tile, up to 64 by code (backend_xrt.cpp:1861)"),
    ('hip', 'D.label'): ('U', 'the caller artifact string, carried whole by fmt_str("%s (%s)") at '
                              'backend_hip.cpp:2847; cut only at cft-serve, past about 600 characters. '
                              'Follow-up: cap it where the label is built'),
    ('hip', 'D->label'): ('U', 'as D.label'),
    ('hip', 'hipGetErrorString(e)'): ('E', E_WHY + ": the HIP runtime's text"),
    ('hip', 'hipGetErrorName(e)'): ('E', E_WHY + ": the HIP runtime's text"),
    ('hip', 'hipGetErrorString(eb)'): ('E', E_WHY + ": the HIP runtime's text"),
    ('hip', 'hipGetErrorName(eb)'): ('E', E_WHY + ": the HIP runtime's text"),
    ('hip', 'artifact'): ('U', "the caller's artifact string, passed whole"),
    ('xrt', 'artifact'): ('U', "the caller's artifact (the server operator's xclbin path), passed whole"),
}
for _g, _names in (('hip', ('cv', 'iv', 'pv', 'tv', 'u', 'v')), ('xrt', ('b', 'cp', 'u', 'v', 'nm'))):
    for _n in _names:
        ARG_EXC[(_g, _n)] = ('U', "an environment variable's value (or a token of one), set by the operator")

STR_RE = [
    (re.compile(r'cft_op_name\(.*\)'), OPN, 'the table in cft_op_name'),
    (re.compile(r'cft_format_name\(.*\)'), FMN, 'the format table'),
    (re.compile(r'cft_strerror\(.*\)'), 'strerror', 'the longest cft_strerror text (derived)'),
    (re.compile(r'CFT_CUT\(.*,\s*(\d+)\)'), 'cut', 'CFT_CUT keeps that many characters and "..."'),
    (re.compile(r'hex32\(.*\)'), 8, 'eight hex digits'),
    (re.compile(r'tile_name\(.*\)'), 'tilename', 'tile N and its compute unit'),
    (re.compile(r'at_where\(.*\)'), 'atwhere', 'one faulty tile'),
]
# NUM[(group, argument as written)] = widest text in characters, where the
# argument's type is narrower than its conversion (default: the conversion's).
NUM = {
    # constants, by what they are
    ('libcft', '(unsigned long)sizeof(cft_run_args)'): 3,
    ('libcft', '(unsigned long)sizeof(cft_bn)'): 3,
    ('libcft', '(unsigned long)CFT_HIP_SCRATCH_MAX'): 4,       # 8192u (backend.h)
    ('libcft', '(unsigned long)CFT_OPEN_SCRATCH_MAX'): 5,      # 32768u
    ('libcft', 'SEQ_HEADER_BYTES'): 3,
    ('libcft', 'SEQ_INSN_BYTES'): 2,
    # by the code before the sentence, keyed "first 30 characters of the format|argument"
    ('libcft', 'cft_open_ex: scratch_depth %lu|(unsigned long)depth'): 5,   # a power of two, refused above 32768
    ("libcft", "this image's header flags carr|(unsigned long)n_consts"): 3,  # refused above 512 at program.c:1468
    ('libcft', 'this image is %llu bytes and i|(unsigned long)n_stored'): 10,  # uint32
    ('libcft', 'this image is %llu bytes and i|(unsigned long)n_insns'): 10,   # uint32
    ('libcft', 'this image is %llu bytes and i|(unsigned long)esz'): 3,        # an element size, at most 64
}
# EXCEPTIONS[(file, first 48 characters of the format)] = (class, reason).
EXCEPTIONS = {
    ('src/device.c', 'cft_run_ex: d overlaps operand %c, and a run wit'):
        ('N', 'cut only when the two element counts total 25 or more digits: about 10^12 elements each, on buffers of '
              'about 4 TB (ERRLEN, 2026-12-09); the sentence is 295 characters and the cut would lose its last words'),
}

# --------------------------------------------------------------- scanning
CONV = re.compile(r'%([-+ #0]*)(\*|\d+)?(?:\.(\*|\d+))?(hh|h|ll|l|z|j|t)?([a-zA-Z%])')
NUMW = {'d': 11, 'i': 11, 'u': 10, 'x': 8, 'X': 8, 'o': 11, 'c': 1}
LONGW = {'d': 20, 'i': 20, 'u': 20, 'x': 16, 'X': 16, 'o': 22}


def strip_comments(s):
    out = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == '"' or c == "'":
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if s[j] == '\\' else 1
            out.append(s[i:j + 1])
            i = j + 1
        elif s.startswith('//', i):
            j = s.find('\n', i)
            j = n if j < 0 else j
            i = j
        elif s.startswith('/*', i):
            j = s.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r'[^\n]', ' ', s[i:j]))
            i = j
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def split_top(a, seps=','):
    """Split at top-level separators, outside strings, chars and brackets."""
    parts, cur, d, i = [], '', 0, 0
    while i < len(a):
        c = a[i]
        if c in '"\'':
            j = i + 1
            while j < len(a) and a[j] != c:
                j += 2 if a[j] == '\\' else 1
            cur += a[i:j + 1]
            i = j + 1
            continue
        if c in '([{':
            d += 1
        elif c in ')]}':
            d -= 1
        if d == 0 and c in seps:
            parts.append(cur.strip())
            cur = ''
        else:
            cur += c
        i += 1
    parts.append(cur.strip())
    return parts


def calls(text, name):
    """(line, [args]) for each call of `name(`, comments already stripped."""
    out = []
    for m in re.finditer(r'(?<![\w.>])' + re.escape(name) + r'\s*\(', text):
        line_start = text.rfind('\n', 0, m.start()) + 1
        if re.search(r'(\bvoid|\bstring|\bchar|\bint|#\s*define)\s+\*?$',
                     text[line_start:m.start()]):
            continue                                   # a definition
        i, d, j = m.end(), 1, m.end()
        while d and j < len(text):
            c = text[j]
            if c in '"\'':
                k = j + 1
                while k < len(text) and text[k] != c:
                    k += 2 if text[k] == '\\' else 1
                j = k
            elif c == '(':
                d += 1
            elif c == ')':
                d -= 1
            j += 1
        out.append((text.count('\n', 0, m.start()) + 1,
                    split_top(text[i:j - 1])))
    return out


def lits(expr):
    """The concatenated string literals of expr, or None if it has other
    tokens besides literals."""
    e = expr.strip()
    if not e or e[0] != '"':
        return None
    m = re.fullmatch(r'(?:\s*"(?:[^"\\]|\\.)*")+\s*', e)
    if not m:
        return None
    return ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', e))


def macro_lits(text, name):
    """The literals of a format named by a #define in the same file, or None
    if any #define of that name holds anything else, or there is none: an
    undeclared format still fails. load() marks each backslash-newline with
    CONT, so the body runs on while a line ends in CONT, wherever the next
    line starts, and stops at a line that does not, a trailing space or not.
    Of several definitions (#if branches) the longest counts."""
    best = None
    for m in re.finditer(r'#[ \t]*define[ \t]+' + re.escape(name) + r'(?![\w(])', text):
        i, parts = m.end(), []
        while True:
            j = text.find('\n', i)
            line = text[i:] if j < 0 else text[i:j]
            parts.append(line)
            if j < 0 or not line.endswith(CONT):
                break
            i = j + 1
        f = lits(' '.join(parts))
        if f is None:
            return None
        if best is None or len(unesc(f)) > len(unesc(best)):
            best = f
    return best


def unesc(f):
    return re.sub(r'\\(x[0-9a-fA-F]{2}|[0-7]{1,3}|.)',
                  lambda m: {'n': '\n', 't': '\t'}.get(m.group(1), 'x'), f)


def norm(e):
    return re.sub(r'\s+', ' ', e.strip())


# ------------------------------------------------------------ evaluation
class Undeclared(Exception):
    pass


def strip_parens(e):
    e = e.strip()
    while e.startswith('(') and e.endswith(')'):
        d = 0
        for k, c in enumerate(e):
            d += c == '('
            d -= c == ')'
            if d == 0 and k < len(e) - 1:
                return e                  # the first ( closes before the end
        e = e[1:-1].strip()
    return e


def ternary(e):
    """(cond, a, b) for a top-level  c ? a : b, else None."""
    d, q, i = 0, -1, 0
    nest = 0
    while i < len(e):
        c = e[i]
        if c == '"' or c == "'":
            j = i + 1
            while j < len(e) and e[j] != c:
                j += 2 if e[j] == '\\' else 1
            i = j + 1
            continue
        if c in '([{':
            d += 1
        elif c in ')]}':
            d -= 1
        elif d == 0 and c == '?':
            if q < 0:
                q = i
            else:
                nest += 1
        elif d == 0 and c == ':' and e[i + 1:i + 2] == ':':
            i += 1                                 # std::string is not a ternary's colon
        elif d == 0 and c == ':' and q >= 0:
            if nest:
                nest -= 1
            else:
                return e[:q].strip(), e[q + 1:i].strip(), e[i + 1:].strip()
        i += 1
    return None


CTX = {}        # srcs, derived numbers and the text being scanned, set by evaluate()


def spec_value(spec, group):
    """A declared bound: an int, a derived number's name, or a recipe that
    reads the code that makes it true."""
    if isinstance(spec, int):
        return spec
    if isinstance(spec, str):
        return CTX['d'][spec]
    kind = spec[0]
    srcs = CTX['srcs']
    active = CTX.setdefault('active', set())
    if kind in ('calls', 'assign'):          # a literal passed through adds nothing new
        key = repr(spec)
        if key in active:
            return 0
        active.add(key)
        try:
            return spec_value_inner(spec, group, kind)
        finally:
            active.discard(key)
    return spec_value_inner(spec, group, kind)


def spec_value_inner(spec, group, kind):
    srcs = CTX['srcs']
    if kind == 'max':
        return max(spec_value(x, group) for x in spec[1:])
    if kind == 'calls':                      # every literal passed as argument idx of fn
        best = 0
        for fn, idx in spec[1]:
            for path, t in CTX['text'].items():
                if (path.startswith('src/') and path.endswith(('.c', '.cpp'))) or path == 'tools/cft-serve.c':
                    for line, a in calls(t, fn):
                        if len(a) > idx:
                            best = max(best, bound(group, a[idx]))
        return best
    if kind == 'assign':                     # every  var = <literal or ternary>;
        t = CTX['text'][spec[1]]
        best, found = 0, 0
        for m in re.finditer(r'(?<![\w.])' + re.escape(spec[2]) + r'(?:\[\])?\s*=(?!=)\s*', t):
            e = t[m.end():stmt_end(t, m.end())]
            best, found = max(best, bound(group, e)), found + 1
        if not found:
            raise Undeclared('no assignment of ' + spec[2] + ' in ' + spec[1])
        return best
    if kind == 'arr':                        # the longest literal in an initialiser
        t = CTX['text'][spec[1]]
        m = re.search(spec[2], t)
        if not m:
            raise Undeclared('no table ' + spec[2] + ' in ' + spec[1])
        body = t[m.end():stmt_end(t, m.end())]
        return max(len(unesc(x)) for x in re.findall(r'"((?:[^"\\]|\\.)*)"', body))
    if kind == 'fn':
        return spec[1]()
    if kind in ('int', 'intmax'):            # a size read from the code, plus delta
        got = [int(x) for x in re.findall(spec[2], CTX['text'][spec[1]])]
        if not got:
            raise Undeclared('no size ' + spec[2] + ' in ' + spec[1])
        return (got[0] if kind == 'int' else max(got)) + spec[3]
    raise Undeclared('bad spec %r' % (spec,))


def spec_special(spec):
    if spec == 'tilename':                   # "tile " + index + " (" + cu + ")"
        CTX['argexc_used'].add(('xrt', 'compute unit inside tile_name(...)'))
        return 5 + 20 + 3
    if spec == 'atwhere':                    # " (" + one faulty tile + ")", the rest external
        CTX['argexc_used'].add(('xrt', 'faulty tiles after the first in at_where(J)'))
        return 2 + 5 + 20 + 3 + len(' STATUS 0x') + 8 + 1
    return None


def stmt_end(t, i):
    """Index of the first top-level ; at or after i (strings respected)."""
    d = 0
    while i < len(t):
        c = t[i]
        if c in '"\'':
            j = i + 1
            while j < len(t) and t[j] != c:
                j += 2 if t[j] == '\\' else 1
            i = j + 1
            continue
        if c in '([{':
            d += 1
        elif c in ')]}':
            d -= 1
            if d < 0:
                return i
        elif c == ';' and d == 0:
            return i
        i += 1
    return i


def lookup(group, e):
    for k in ((group, e), (None, e)):
        if k in STR:
            return spec_value(STR[k][0], group)
        if k in ARG_EXC:
            CTX.setdefault('argexc_used', set()).add(k)
            return 0
    for rx, spec, why in STR_RE:
        m = rx.fullmatch(e)
        if m:
            if spec == 'cut':                # CFT_CUT(s, keep): keep characters and "..."
                return int(m.group(1)) + 3
            sp = spec_special(spec) if isinstance(spec, str) else None
            return sp if sp is not None else spec_value(spec, group)
    return None


def resolve(group, ident, depth):
    """Worst case of a local std::string, as the sum of every statement that
    builds it between its declaration and the use (alternatives are counted
    together: the worst case is allowed to be pessimistic, never optimistic)."""
    t, pos = CTX['scan_text'], CTX['scan_pos']
    if depth > 3 or t is None:
        return None
    win = t[max(0, pos - 9000):pos]
    decl = None
    for m in re.finditer(r'(?:std::string|auto)\s+' + ident + r'\b', win):
        decl = m
    if decl is None:
        return None
    region = win[decl.start():]
    total, found, best = 0, 0, 0
    for m in re.finditer(r'(?<![\w.])' + ident + r'\s*(\+?=)(?!=)\s*', region):
        e = region[m.end():stmt_end(region, m.end())]
        if m.group(1) == '=':                # alternatives: the longest one counts
            best = max(best, bound(group, e, depth + 1))
        else:                                # appended: all of them count
            total += bound(group, e, depth + 1)
        found += 1
    total += best
    m = re.match(r'(?:std::string|auto)\s+' + ident + r'\s*\((.*?)\)\s*;', region, re.S)
    if m:
        total += bound(group, m.group(1), depth + 1)
        found += 1
    return total if found else None


def bound(group, expr, depth=0):
    """Characters a string-valued expression can be."""
    e = strip_parens(norm(expr))
    if not e:
        return 0
    f = lits(e)
    if f is not None:
        return len(unesc(f))
    t = ternary(e)
    if t:
        return max(bound(group, t[1], depth), bound(group, t[2], depth))
    parts = split_top(e, '+')
    if len(parts) > 1:
        tot, miss = 0, []
        for p in parts:
            try:
                tot += bound(group, p, depth)
            except Undeclared as x:
                miss.append(str(x))
        if miss:
            raise Undeclared('; '.join(miss))
        return tot
    v = lookup(group, e)
    if v is not None:
        return v
    m = re.fullmatch(r'std::(?:string|move)\((.*)\)', e)
    if m:
        return bound(group, m.group(1), depth)
    if e == 'std::string()':
        return 0
    if re.fullmatch(r'std::to_string\(.*\)', e):
        return 20
    m = re.fullmatch(r'(.*)\.c_str\(\)', e)
    if m:
        return bound(group, m.group(1), depth)
    if re.fullmatch(r'\w+', e) and group in ('xrt', 'hip'):
        v = resolve(group, e, depth)
        if v is not None:
            return v
    raise Undeclared(e)




str_bound = bound


def num_width(group, conv, arg):
    flags, width, prec, lenmod, ch = conv
    key = norm(arg) if arg is not None else None
    if (group, key) in NUM or (group, CTX.get('fmt30', '') + '|' + str(key)) in NUM:
        w = NUM.get((group, key), NUM.get((group, CTX.get('fmt30', '') + '|' + str(key))))
    elif ch in 'dioxXuc':
        w = (LONGW if lenmod in ('l', 'll', 'z', 'j', 't') else NUMW).get(ch, 11)
        if ch in 'di' and '+' in flags:
            w += 1
        if ch in 'xX' and '#' in flags:
            w += 2
    elif ch == 'p':
        w = 18
    else:
        raise Undeclared('conversion %%%s' % (lenmod or '') + ch)
    for x in (width, prec):
        if x and x.isdigit():
            w = max(w, int(x))
    return w


def fmt_worst(group, fmt, args, notes):
    """Worst-case length of printf format fmt with the argument list args."""
    f = unesc(fmt)
    CTX['fmt30'] = f[:30]
    n, k, pos = 0, 0, 0
    missing = []
    for m in CONV.finditer(f):
        n += m.start() - pos
        pos = m.end()
        flags, width, prec, lenmod, ch = m.groups()
        if ch == '%':
            n += 1
            continue
        if width == '*':
            k += 1
        if prec == '*':
            k += 1
        arg = args[k] if k < len(args) else None
        k += 1
        if ch == 's':
            if arg is None:
                raise Undeclared('missing argument')
            try:
                b = str_bound(group, arg)
            except Undeclared as e:
                if prec and prec.isdigit():
                    b = int(prec)           # %.Ns declares its own bound
                else:
                    missing.append(str(e))
                    continue
            if prec and prec.isdigit():
                b = min(b, int(prec))
            n += b
        else:
            n += num_width(group, m.groups(), arg)
    n += len(f) - pos
    if missing:
        raise Undeclared('; '.join(missing))
    return n


# ----------------------------------------------------------------- sources
FILES = ['include/cft_config.h', 'include/cft.h', 'include/cft_seq_flags.h',
         'src/remote.h', 'tools/cft-serve.c']


CONT = '\x0b'    # load()'s mark for a backslash-newline: a vertical tab, which re's \s,
                  # str.strip() and str.split() read as whitespace


def load(host=HOST):
    s = {}
    import glob
    here = [os.path.relpath(x, host).replace(os.sep, '/') for x in
            glob.glob(os.path.join(host, 'src', '*.c')) + glob.glob(os.path.join(host, 'src', '*.cpp'))]
    for f in FILES + sorted(here):
        with open(os.path.join(host, f), encoding='utf-8', newline='') as fh:
            # a backslash-newline becomes CONT and a newline: whitespace to
            # every reader, lengths and line numbers kept, and a mark that
            # macro_lits can tell from a line that only ends in a space
            s[f] = fh.read().replace('\r\n', '\n').replace('\\\n', CONT + '\n')
    return s


NOSLOT = 10 ** 9                  # a std::string: no buffer of its own


class Site:
    def __init__(self, group, path, line, key, worst, slot, extra=0, msg=0):
        self.group, self.path, self.line, self.key = group, path, line, key
        self.worst, self.slot, self.extra = worst, slot, extra   # extra: wrapper
        self.margin = slot - worst          # the sentence's own buffer
        self.limit, self.wrapped = slot, False   # the bound that sets the margin
        if extra and msg - extra - worst < self.margin:   # cft-serve's, behind the wrapper
            self.margin, self.limit, self.wrapped = msg - extra - worst, msg, True


def define(src, name):
    m = re.search(r'#\s*define\s+' + name + r'\s+\(?(\d+)', src)
    if not m:
        raise SystemExit('check_error_slots: cannot read ' + name)
    return int(m.group(1))


def derive(srcs):
    """Numbers read from the code, never typed here."""
    d = {}
    CTX['srcs'] = srcs
    CTX['text'] = {f: strip_comments(t) for f, t in srcs.items()}
    CTX['scan_text'], CTX['scan_pos'] = None, 0
    cfg = srcs['include/cft_config.h']
    # the default CFT_ERRMSG_MAX is the last `#define CFT_ERRMSG_MAX n` that
    # is not the tiny profile's 1
    d['errmsg'] = max(int(x) for x in re.findall(r'#\s*define\s+CFT_ERRMSG_MAX\s+(\d+)', cfg)) - 1
    d['msg'] = define(srcs['src/remote.h'], 'CFTR_MSG_MAX') - 1
    d['sock'] = int(re.search(r'static char g_sock_err\[(\d+)\]', srcs['src/backend_remote.c']).group(1)) - 1
    d['fmtstr'] = int(re.search(r'std::string fmt_str\(const char \*f, \.\.\.\)\s*\{\s*char buf\[(\d+)\]',
                                srcs['src/backend_hip.cpp']).group(1)) - 1
    dev = strip_comments(srcs['src/device.c'])
    m = re.search(r'cft_strerror\(cft_status s\)\s*\{(.*?)\n\}', dev, re.S)
    CTX['d'] = d
    d['strerror'] = max(
        len(unesc(lits(r)))
        for r in re.findall(r'return\s+((?:\s*"(?:[^"\\]|\\.)*")+)', m.group(1)))
    serve = CTX['text']['tools/cft-serve.c']
    what = [0]
    for fn in ('fail', 'fail_open', 'no_device'):     # their third argument
        for line, a in calls(serve, fn):
            if len(a) >= 3 and a[2] != 'what':
                what.append(str_bound('serve', a[2]))
    d['what'] = max(what)
    d['wrap_calc'] = d['what'] + 2 + d['strerror'] + 3   # "what: strerror - "
    d['wrap'] = define(srcs['src/remote.h'], 'CFTR_WRAP_MAX')
    d['detail'] = d['msg'] - d['wrap']      # most a sentence may be behind it
    d['who'] = max(len(x) for x in re.findall(r'\b(cft_[a-z0-9_]+)\s*\(', srcs['include/cft.h']))
    return d


def offset(t, line):
    return sum(len(x) + 1 for x in t.split('\n')[:line - 1])


def sites(srcs, d):
    out = []
    text = CTX['text']

    def scan(path, line):
        CTX['scan_text'], CTX['scan_pos'] = text[path], offset(text[path], line)

    def fmt_sites(group, path, name, fi, slot, extra=0, first=None):
        for line, a in calls(text[path], name):
            if len(a) <= fi:
                continue
            if first and not re.match(first, a[0]):
                continue
            if a[fi] in ('__VA_ARGS__', 'fmt', '...') or a[fi].endswith('...'):
                continue                                       # the wrapper itself
            CTX['scan_text'], CTX['scan_pos'] = text[path], offset(text[path], line)
            f = lits(a[fi])
            if f is None and re.fullmatch(r'[A-Za-z_]\w*', a[fi].strip()):
                f = macro_lits(text[path], a[fi].strip())    # a #define of literals
            if f is None:
                out.append((group, path, line, a[fi][:48], Undeclared('format is not a literal: ' + a[fi][:60]), slot, extra))
                continue
            try:
                w = fmt_worst(group, f, a[fi + 1:], None)
            except Undeclared as e:
                w = e
            out.append((group, path, line, unesc(f)[:48], w, slot, extra))

    for p in ('src/device.c', 'src/program.c'):
        for nm in ('cft_set_error', 'CFT_SAY'):
            fmt_sites('libcft', p, nm, 0, d['errmsg'])
    p = 'src/backend_remote.c'
    fmt_sites('remote', p, 'set_err', 0, d['msg'])
    fmt_sites('remote', p, 'snprintf', 2, d['sock'], first=r'g_sock_err$')
    p = 'tools/cft-serve.c'
    fmt_sites('serve', p, 'snprintf', 2, d['msg'], first=r'(A->|A\.)(why|msg)$')
    fmt_sites('serve', p, 'snprintf', 2, d['detail'], first=r'C->open_why$')
    # the backends' sentences, as they reach fail_with's wrapper
    fmt_sites('hip', 'src/backend_hip.cpp', 'fmt_str', 0, d['fmtstr'], d['wrap'])
    for line, a in calls(text['src/backend_hip.cpp'], 'set_err'):
        if len(a) == 1 and not a[0].startswith('fmt_str(') and a[0] != 'build()':
            scan('src/backend_hip.cpp', line)
            try:
                w = bound('hip', a[0])
            except Undeclared as e:
                w = e
            out.append(('hip', 'src/backend_hip.cpp', line, norm(a[0])[:48], w, NOSLOT, d['wrap']))
    # XRT: set_err(expr), set_err_or([&] { return expr; }, ...), snprintf(buf...)
    xt = text['src/backend_xrt.cpp']
    for line, a in calls(xt, 'set_err'):
        if len(a) != 1 or a[0] == 'build()':
            continue
        ex = a[0]
        key = norm(ex)
        scan('src/backend_xrt.cpp', line)
        try:
            w = bound('xrt', ex)
        except Undeclared as e:
            w = e
        out.append(('xrt', 'src/backend_xrt.cpp', line, key[:48], w, NOSLOT, d['wrap']))
    for line, a in calls(xt, 'set_err_or'):
        m = re.search(r'return\s+(.*?);\s*\}\s*$', a[0], re.S)
        scan('src/backend_xrt.cpp', line + (a[0][:a[0].rfind('return')].count('\n') if m else 0))
        if not m:
            out.append(('xrt', 'src/backend_xrt.cpp', line, norm(a[0])[:48], Undeclared('lambda without a return'), NOSLOT, d['wrap']))
            continue
        try:
            w = bound('xrt', m.group(1))
        except Undeclared as e:
            w = e
        out.append(('xrt', 'src/backend_xrt.cpp', line, norm(m.group(1))[:48], w, NOSLOT, d['wrap']))
    for line, a in calls(xt, 'std::snprintf'):
        if len(a) >= 3 and a[0] == 'buf':
            f = lits(a[2])
            if f is None:
                continue
            bm = list(re.finditer(r'char buf\[(\d+)\]', xt[:offset(xt, line)]))
            scan('src/backend_xrt.cpp', line)
            cap = int(bm[-1].group(1)) - 1 if bm else NOSLOT
            try:
                w = fmt_worst('xrt', f, a[3:], None)
            except Undeclared as e:
                w = e
            out.append(('xrt', 'src/backend_xrt.cpp', line, unesc(f)[:48], w, cap, d['wrap']))
    return out


def evaluate(srcs, exceptions=None):
    exceptions = EXCEPTIONS if exceptions is None else exceptions
    d = derive(srcs)
    CTX['d'] = d
    CTX['argexc_used'] = set()
    problems, used, rows = [], set(), []
    for group, path, line, key, w, slot, extra in sites(srcs, d):
        where = '%s:%d' % (path, line)
        if isinstance(w, Undeclared):
            problems.append('%s: UNDECLARED %s in: %s' % (where, w, key))
            continue
        s = Site(group, path, line, key, w, slot, extra, d['msg'])
        rows.append(s)
        ek = (path, key)
        if s.margin < 0:
            if ek in exceptions:
                used.add(ek)
            else:
                problems.append('%s: worst case %d%s does not fit %d (over by %d): %s' % (
                    where, w, ' + wrapper %d' % extra if s.wrapped else '', s.limit, -s.margin, key))
        elif ek in exceptions:
            used.add(ek)
            problems.append('%s: on EXCEPTIONS but it fits (margin %d): remove the entry: %s' % (where, s.margin, key))
    for k in ARG_EXC:
        if k not in CTX['argexc_used']:
            problems.append('ARG_EXC entry matches no argument: %s' % (k,))
    for ek in exceptions:
        if ek not in used:
            problems.append('EXCEPTIONS entry matches no site: %s' % (ek,))
    # the buffers the rows above assume are all CFTR_MSG_MAX
    for path, rx in (('tools/cft-serve.c', r'char\s+(?:open_why|msg|why)\[([^\]]*)\]'),
                     ('src/backend_remote.c', r'static char g_err\[([^\]]*)\]')):
        for m in re.finditer(rx, CTX['text'][path]):
            want = 'CFTR_MSG_MAX - CFTR_WRAP_MAX' if 'open_why' in m.group(0) else 'CFTR_MSG_MAX'
            if m.group(1).strip() != want:
                problems.append('%s:%d: a message buffer sized %s, not %s' % (
                    path, CTX['text'][path].count('\n', 0, m.start()) + 1, m.group(1), want))
    if d['wrap_calc'] > d['wrap']:
        problems.append("remote.h: CFTR_WRAP_MAX %d is below fail_with's longest prefix, %d"
                        % (d['wrap'], d['wrap_calc']))
    # the wrapper itself: libcft's slot plus fail_with's text fits an answer
    if d['errmsg'] + d['wrap'] > d['msg']:
        problems.append('cft-serve.c: fail_with puts %d characters before libcft\'s %d, past %d'
                        % (d['wrap'], d['errmsg'], d['msg']))
    return problems, rows, d


def mutants(srcs):
    """Each mutant is applied in memory and must make the check fail."""
    results = []

    def mut(name, fn, exc=None):
        s = dict(srcs)
        fn(s)
        pr, _, _ = evaluate(s, exc)
        results.append((name, pr))

    def lengthen(s):
        old = '"cft_open_ex: scratch_depth %lu is a SOFTWARE "'
        assert old in s['src/device.c'], 'mutant 1 needs its anchor'
        s['src/device.c'] = s['src/device.c'].replace(old, '"' + 'x' * 400 + '" ' + old, 1)

    def undeclared(s):
        s['src/device.c'] += '\nvoid zz(void) { cft_set_error("a %s", zz_new_string); }\n'

    def lower(s):
        old = re.search(r'(#\s*define\s+CFTR_MSG_MAX\s+)1024', s['src/remote.h'])
        assert old, 'mutant 4 needs CFTR_MSG_MAX'
        s['src/remote.h'] = s['src/remote.h'].replace(old.group(0), old.group(1) + '512')

    def column0(s):
        # PROG_HOLD_OVER as load() leaves it: each continued line ends in
        # CONT; its lines after the first literal moved to column 0, then
        # lengthened (verifier VG3GM's plant: f53aee7e's reading stopped at
        # the first column-0 line, and the rest went unread and passed)
        t = s['src/backend_hip.cpp']
        m = re.search(r'#[ \t]*define[ \t]+PROG_HOLD_OVER(?:[^\n]*\x0b\n)+[^\n]*\n', t)
        assert m and m.group(0).count('"') >= 4, 'mutant 5 needs PROG_HOLD_OVER'
        ls = m.group(0).split('\n')         # the #define line, the first literal, the rest
        b = '\n'.join(ls[:2] + [x.lstrip(' \t') for x in ls[2:]])
        q = b.rindex('"')
        s['src/backend_hip.cpp'] = t[:m.start()] + b[:q] + 'x' * 800 + b[q:] + t[m.end():]

    mut('a sentence lengthened past its slot', lengthen)
    mut('a %s left undeclared', undeclared)
    first = sorted(EXCEPTIONS)[0]
    mut('the exception entry %s removed' % (first,), lambda s: None,
        {k: v for k, v in EXCEPTIONS.items() if k != first})
    mut('CFTR_MSG_MAX back to 512', lower)
    mut("a #define'd format at column 0, lengthened past its slot", column0)
    return results


def main(argv):
    # verify/run.sh calls a failing --check STALE, and tells the reader to
    # regenerate, when its output matches stale|differs from a fresh|has
    # drifted from host/. Running this script fixes nothing, so no line it
    # prints may match (a sentence quoted in a failure could).
    import builtins

    def print(*a):
        builtins.print(*[re.sub(r'(?i)(stale|differs from a fresh|has drifted from host/)',
                                lambda m: m.group(0)[0] + '_' + m.group(0)[1:], str(x)) for x in a])
    srcs = load(argv[argv.index('--host') + 1] if '--host' in argv else HOST)
    problems, rows, d = evaluate(srcs)
    if '--list' in argv:
        for s in sorted(rows, key=lambda r: r.margin):
            print('%-9s %-24s %4d  worst %4d + wrap %2d  slot %4d  margin %4d  %s' % (
                s.group, '%s:%d' % (os.path.basename(s.path), s.line), s.line, s.worst,
                s.extra, s.slot, s.margin, s.key))
        print(d)
    for p in problems:
        print('FAIL  ' + p)
    if '--no-mutants' not in argv:
        for name, pr in mutants(srcs):
            if pr:
                print('  mutant caught: %s (%d failure(s))' % (name, len(pr)))
            else:
                problems.append('mutant NOT caught: ' + name)
                print('FAIL  mutant NOT caught: ' + name)
    if problems:
        print('check_error_slots: %d problem(s)' % len(problems))
        return 1
    by = {}
    for k, v in list(ARG_EXC.items()) + list(EXCEPTIONS.items()):
        by[v[0]] = by.get(v[0], 0) + 1
    print('check_error_slots: %d sentences, every one fits its slot or is a named exception '
          '(by class: %s; U a caller or operator string, E external text, R a sentence quoted '
          'from its own row, N a number out of reach)'
          % (len(rows), ', '.join('%s %d' % kv for kv in sorted(by.items()))))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
