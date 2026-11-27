# The language

A small text language for dynamical systems - ordinary differential
equations and maps - whose every rounding is fixed by the text. A
system file declares a format and a rounding attribute, its state,
constants and parameters, its equations, and an integrator from a
library of three; the step it denotes is checked into a **step graph**,
and the step graph is what a run computes, bit for bit. A system may
also ask for its **variational equations** - the derivative of its step
along tangent vectors, stepped beside the state, every rounding fixed
by rules written in the language (see "The variational equations").

This document is the language's definition. Its executable form is
`python/cft_golden/lang/`, in the golden model, which is the authority:
a parser, a checker, the exact constants, the step graph, and a
reference interpreter that is the definition of correct for every
compiled image. The compiler that turns a step graph into a tile image
is `python/cftc`, the step-3 plan's parcel L2, held to this definition
by the runner's `lang` stage (docs/VERIFICATION.md); ROADMAP.md's
"Step 3: the language and its compiler (plan of record, 2026-10-01)" is
the plan, and this document is its parcel L1.

**This is the language at 1.4** (`python/cft_golden/lang/version.py`;
CONFORMANCE.md, "The language's version"). It was 1 from 2026-10-02,
when certificate format version 2 first named it, became 1.1 on
2026-10-15, when M1's build, item 3, added the math library's exp, expm1,
exp2, log, log1p and log2 ("The operations"), became 1.2 on 2026-11-02,
when M2's build added its sin, cos and tan, became 1.3 on 2026-11-11,
when M4's build added its atan, asin, acos and atan2, and became 1.4 on
2026-11-24, when M3's build added its pow, powr, pown, rootn and
compound: functions it had refused only for not having them, so a minor
step each time - every source accepted at 1 is accepted at 1.4 and
computes the same, **with one exception: `compound`**, which no earlier
version reserved, is a built-in from 1.4, and a source naming a value
`compound` is refused `reserved-name`. No committed source does
(`git grep -w -l compound -- '*.cftl'` finds none of the 76 at
f7a1ce95, M3L's base).
`cft.h`'s `CFT_LANGUAGE_MAJOR` and `_MINOR` carry the version to the C
tools that write and audit certificates.

Files are `*.cftl` (a working name). The three references are written in
it, at fp64 and fp256, in `programs/systems/`, each beside the image
`programs/gen_odes.py` wrote by hand for the same system; the reference
interpreter reproduces each image's run on seq.py bit for bit, FLAGS
included (`python/tests/test_lang_refs.py`).

## A system, by example

`programs/systems/lorenz63-rk4-fp64.cftl`:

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

`programs/systems/lorenz96-rk4-fp64.cftl`:

```
system lorenz96
format fp64
round  rne
state  x[40] cyclic
param  F = 8
d/dt x[i] = fma(x[i+1] - x[i-2], x[i-1], F - x[i])
step   rk4, h = 1/100
```

`programs/systems/henonheiles-lf-fp64.cftl`:

```
system henonheiles
format fp64
round  rne
state  x, y, px, py
d/dt x  = px
d/dt y  = py
d/dt px = -(x * fma(2, y, 1))
d/dt py = fma(y, y - 1, -(x * x))
step   stormer-verlet, h = 1/100, q = (x, y), p = (px, py)
```

Each fp256 file differs from its fp64 one in the `format` line only, and
the gate holds that.

## The text

- One statement a line. `;` starts a comment that runs to the end of
  the line, as in `.cfta`. A newline inside `( )` or `[ ]` continues
  the statement.
- **The characters** follow `.cfta`'s rule (`docs/PROGRAMS.md`, "The
  text form's characters"), and `python/cft_golden/lang/syntax.py`
  holds it in `asm.py`'s words, so that no reader (the parser, cft-asm,
  an LF-only tool, `str.splitlines()`) sees a line another does not:
  - a source is UTF-8;
  - a line ends at LF, and a CR immediately before the LF is part of
    that end, so a CRLF file reads as its LF twin;
  - every other line boundary `str.splitlines()` knows (a CR that ends
    no line, VT, FF, 0x1c to 0x1e, NEL, U+2028, U+2029), and NUL and
    Ctrl-Z, are refused anywhere, comments included, naming the
    character and its line (`character`);
  - outside a comment a line holds only printable ASCII, spaces and
    tabs, and a comment may hold any other character. A byte-order
    mark is no exception: at the start of a file it is a character
    outside a comment, and refused.

  The whole source is held to the rule before a line of it is parsed,
  UTF-8 first, so of several faults the first is named. A caller with a
  file passes its bytes (`lang.load` does): a text-mode read would turn
  a lone CR into a line end before the rule could refuse it. Until
  2026-10-01 a lone CR ended a line here and in no LF-only reader, so
  `; rounding: the default`, a CR and `round rdn` compiled as rdn while
  grep showed one comment; a form feed or U+2028 in a comment hid a line
  from the parser that `splitlines()` showed; and `lang.load` dropped a
  byte-order mark (verifier-VL1).
- Parentheses and brackets nest at most 100 deep (`too-deep`).
- **Chains may be any length, with the same verdict on every machine and
  every Python.** A chain such as `a + b + c`, an index such as
  `x[i + 1 + 1 ...]`, a run of minuses, and a chain of lets, labels or
  consts, each reading the next, have no bound:
  - the checker and the renderers walk chains and runs in loops;
  - the checker evaluates a definition where it is first read, and one
    read with Python's stack already a fixed budget deep is set aside,
    evaluated first from the top with the path that led to it kept, and
    the expression that read it evaluated again. What it evaluates again
    is only a prefix it had evaluated without fault, whose effects repeat
    nothing, so the graph's operations are the recursion's, in its order,
    the first refusal is the recursion's, and a cycle is named at the same
    reference. `python/tests/test_lang_readback.py` holds it to the
    recursion run with no limit in reach, and parcel D2 measured the two
    equal on Python 3.10, 3.12 and 3.13.

  Until 2026-10-01 a chain of lets was held to Python's own recursion
  limit, so the verdict hung on the Python version and on the caller's
  stack: a chain of 150 lets through a call was accepted on Python 3.12
  and refused on 3.10, a 230-let map accepted from the command line and
  refused 100 frames down, and rk4 with 81 to 246 lets accepted while
  its canonical form, whose expansion block chains the stages through
  labels, did not read back (verifier-VD2). What is left to recurse is
  nesting, which the 100 bounds: only a caller whose own stack is
  already hundreds of frames deep can meet Python's recursion limit,
  which the package keeps rather than raises, and the refusal there is
  `too-deep` too.
- **The canonical form is held to the same 100**, so that, with chains of
  any length, it always reads back ("The intention-out"). It writes its
  own parentheses - around every operation nested in another but a left
  operand of its kind, around a compound constant used as an operand,
  `x * (1/3)`, and around a negation used as an operand of a binary
  operation, `(-a) * b` - and writes out what the source need not: the
  expansion block, the tangent's lines. So it can nest deeper than its
  source: for example, `-(-(x) * y) * y` is written `(-((-x) * y)) * y`,
  two levels a level, and the tangent of an unnamed product of n terms
  nests n - 1 deep from a source 0 deep. A source whose canonical form
  would nest past 100 is refused `too-deep` at the line of the equation
  or let whose line would be too deep - primal or tangent, a written
  tangent equation or tangent let at its own line - and the sentence
  names that line and its depth. The depth is the canonical form's own,
  measured as the parser counts nesting:
  `python/cft_golden/lang/nesting.py` follows the renderer's rules
  without writing the text, and `python/tests/test_lang_readback.py`
  holds it to the lexer's own count of the renderer's text, line by
  line, so nothing is refused whose canonical form reads back. Lets
  bound the depth: the canonical form writes a let by its name. Until
  2026-10-01 such a source was accepted, and the compiler stopped at its
  own check of the canonical form, exit 70, "a defect in the compiler"
  (verifier-VL3; parcel D2).
- A name is a letter or `_` followed by letters, digits and `_`, and
  names are case-sensitive: `Y` and `y` are two names.
- A dotted name such as `k1.x` or `Y2.x[3]` is a **label**: it names a
  node of an expanded step, and is defined only inside an `expansion`
  block (see "The step"). A dotted name whose first part is a tangent
  vector, such as `v.x` or `v.k1.x`, names a tangent's component, let or
  label (see "The variational equations").
- Keywords: `system format round state cyclic tangent const param lane
  let next step for in expansion end`, and `d/dt`, which is one token
  where a statement starts.
- Reserved: no value may be named after one of these, and the check is
  `reserved-name`.
  - the keywords;
  - the built-ins `fma abs min max minnum maxnum copysign select sqrt`,
    and the math library's `exp expm1 exp2 log log1p log2` (M1's build,
    item 3), `sin cos tan` (M2's build) and `atan asin acos atan2` (M4's
    build);
  - the transcendental names the language does not have yet (`sinh`,
    `pow`, `hypot`, `log10` and the rest of the list in
    `python/cft_golden/lang/check.py`, 22 names), which the later
    rounds will take;
  - `h`, the step's own name;
  - `inf infinity nan snan`.
- `tangent` became a keyword with the variational equations (part
  two, 2026-10-02). A source written before them that names a value
  `tangent` is refused now: `syntax` wherever it reads it, since the
  parser meets the read first, and `reserved-name` where it only
  declares it (verifier-VI2).
- `t` is not reserved: a source names a value `t` to carry time in its
  state ("Time").

### Statements

```
file       = { [ statement ] [ ";" comment ] NEWLINE }
statement  = "system" NAME
           | "format" ( "fp32" | "fp64" | "fp128" | "fp256" )
           | "round" ( "rne" | "rtz" | "rdn" | "rup" | "rmm" )      ; absent: rne
           | "state" svar { "," svar }
           | "tangent" NAME { "," NAME }                     ; the variational equations
           | "const" NAME "=" expr { "," NAME "=" expr }
           | "param" NAME "=" expr { "," NAME "=" expr }
           | "lane" "param" NAME [ "=" expr ] { "," NAME [ "=" expr ] }
           | "let" target "=" expr [ range ]
           | ( "d/dt" | "next" ) target "=" expr [ range ]
           | "step" integrator { "," option }
           | "expansion" NEWLINE { stepline NEWLINE } "end"
svar       = NAME [ "[" INTEGER "]" [ "cyclic" ] ]
target     = NAME [ "[" index "]" ]
range      = "for" NAME "in" index ".." index             ; inclusive at both ends
integrator = "rk4" | "euler" | "stormer-verlet" | "map"
option     = "h" "=" expr
           | ( "q" | "p" ) "=" "(" NAME { "," NAME } ")"   ; stormer-verlet only
stepline   = "let" LABEL [ "[" INTEGER "]" ] "=" expr | "next" target "=" expr
```

With tangent vectors declared, a `target` or a `LABEL` may be one of a
vector's - `d/dt v.x`, `next v.x`, `let v.r`, and in an expansion block
`let v.k1.x` and `next v.x` - which writes out the derivation the
language makes anyway, and is held to it ("The variational equations",
"Writing them out").

- Statements may come in any order, and a name may be used above its
  definition. A definition that reaches itself is `cycle`.
- A system is a **flow** (every equation `d/dt`) or a **map** (every
  equation `next`), never both (`mixed-equations`).
- Every state component has exactly one equation: `missing-equation` if
  it has none, `duplicate-equation` if it has two.
- **A format override** (parcel C4). A caller may check a source at
  another format - `lang.compile_text(text, source, fmt)` and
  `lang.load(path, fmt)`, and the compiler's `--format` - and certificate
  version 2's wider-source run compiles a source one format up so
  (docs/studies/CERT-V2.md, 8.4). The source must still declare a format,
  and its own line is checked (`missing-format`, `unknown-format`); the
  override replaces that line's value, so the system is checked, its
  constants rounded and its step graph built at the override, and the
  canonical form declares the override. An override that names no
  format is `unknown-format`, with no line, since no line holds it. One
  equal to the declared format changes nothing. The graph keeps what the
  text declared beside it, never in its bytes.

### Literals

A literal is an exact rational, and carries no sign: minus is an
operator.

- **integer:** `0`, or digits without a leading zero. `05` is refused,
  as `syntax`, because in C it is octal.
- **decimal:** IEEE 754-2019 5.12.2's syntax, exactly as `chars.lex_decimal`
  reads it: digits with an optional point, at least one digit, and an
  optional `e` exponent. `0.01`, `1e-2`, `.5` and `2.` are all decimals,
  and each is exactly D x 10^k. A decimal may lead with zeros, as
  lex_decimal reads it and as C does: `05.5` is 5.5 and `007e-3` is
  0.007. Only an integer, digits alone, may not.
- **hexadecimal significand:** 5.12.3's syntax, as `chars.lex_hex` reads
  it, with the binary exponent required: `0x1.8p+1` is 3. `0x10` with no
  `p` is refused, as `syntax`, because an encoding is not a literal.
- **a/b** is not a separate token. It is a division: between constants
  it is folded exactly, so `8/3` is the rational 8/3; with an operand that
  is not a constant it is the run-time operation `div` ("The
  operations"). So `x * 8/3` is `(x * 8) / 3`, a product and then a
  quotient, each rounded, by the rule that binary operators associate
  left; `x * (8/3)` is one product by RN(8/3). The canonical form writes
  them apart: `x * 8 / 3` and `x * (8/3)`.
- **The bound.** A literal, or a constant expression's exact value,
  beyond 2^+-1048576 is `constant-range`. It lies outside every format by
  far, and the evaluator refuses it rather than build the integer.
  - Inside that bound a constant is held exactly at any size.
  - The step graph and the canonical form write a constant of thousands
    of digits in full, reading it back the same, and Python's own
    4,300-digit limit on printing an integer is no bound here. Writing
    one out takes time linear in its size: `1e-78900` is written in
    0.2 s, where finding a decimal's powers of 2 and 5 a factor at a
    time took about a minute (verifier-VL1).
  - A refusal's sentence names a long constant by its canonical
    spelling when that is at most forty characters (`-1e5000 overflows
    binary64 under rne`), and otherwise by its value to five
    significant digits (`3.3333e+4999 (to five digits)`).

### Arrays and indices

- Arrays are one-dimensional: `state x[40]`. An array's length is written
  as a whole number (`x[4]`, not `x[4.0]`), from 1 to 32,768
  (`array-length`).
- A lane holds its state, its tangent vectors and its lane params, at
  most 32,768 values in all (`lane-capacity`). A range covers at most
  32,768 indices
  (`index-range`). No tile publishes a deeper scratch than that (seq.py's
  `SCRATCH_D_MAX`), and the bound keeps a source like `state x[1000000000]`
  from taking the machine's memory before it is refused.
- `cyclic` makes an index wrap modulo the length, so `x[-1]` is `x[39]`.
  On any other array an index outside 0..N-1 is `index-range`.
- `d/dt x[i] = ...`, where `i` is bound by nothing else, runs over the
  whole array; `... for i in 1..38` runs over that range. The range
  includes both ends.
- An index is integer arithmetic (`+ - *`, unary minus, parentheses) on
  literals and the statement's index variable. Anything else is
  `index-not-integer`, and a free name is `unbound-index`.
- An index variable used as a value is that integer, a constant.
- A let may be indexed the same way: `let d[i] = x[i+1] - x[i-2] for i
  in 0..39`. A let array has the components it defines and no others.
- An equation's arrays are unrolled into the step graph, one component
  at a time.

## Expressions and operations

Precedence, lowest first:

1. one comparison: `<`, `<=`, `>`, `>=`, `==`. `a < b < c` is
   `chained-comparison`; `!=` is `not-equal`, since there is no such
   operation (`select(a == b, 0, 1)` is one).
2. `+` and `-`, binary, associating left.
3. `*` and `/`, associating left: `a * b / c` is `(a * b) / c`.
4. unary `-`, which binds tighter than `*`, as in C and Python.
5. a literal, a name, `name[index]`, a label, a call, or `( expr )`.

**Unary minus and the attribute.** `-a*b` is `(-a)*b`. Under rdn and rup
that rounding differs from `-(a*b)`:
- rdn rounds the negative product down, away from zero;
- the negation of a product rounded down is the positive product rounded
  toward zero, negated.

Under rne, rtz and rmm the two agree, since those attributes are
symmetric in sign. The difference also shows in the sign of a NaN. The
canonical form therefore always prints the parentheses, `(-x) * y` or
`-(x * y)`, so the intention-out shows which was meant. The gate holds
one such pair under rdn and rup, and the same pair under the other
three.

**Literal evaluation** (754-2019 10.4). Every operator or built-in
written is one node of the step graph and one operation of the run, so
the language takes 754's clauses 4.1, 10 and 11 at their strictest:
- `a + b + c` is `(a + b) + c`, two roundings, and parentheses are kept.
- `a*b + c` is a mul and an add. Nothing is contracted.
- `fma(a, b, c)` is one rounding.
- `x + 0` is an add: under every attribute but rdn it turns -0 into +0.
- Nothing is reassociated, distributed, folded as an identity or
  widened.
- A value defined and never used is `unused`. Every operation written is
  performed, so no dead-code elimination ever has to decide whether a
  dropped operation's flags were part of the answer. h is used where a
  constant of the step scales with it ("The step's constants"): every
  flow's template has one, and a map that names its step but reads h
  only where it folds to a constant that does not scale - `h - h`,
  `h/h`, `copysign(1, h)` - is `unused` at the step line, its sentence
  naming the uses that folded, by line, each with its value - the first
  three, and how many more: `h - h at line 5 is 0`.

The compiler (L2) may commute the operands of `+` and `*`, share
identical subexpressions, schedule and allocate freely, and (parcel C4)
carry a division or a square root as a routine inlined where its node
stands - or, in a step that would otherwise pass 32,768 instructions,
called in a loop. None of these changes a value or the run's FLAGS:
verifier-P1 measured the commutations bit for bit, NaN payloads
included; FLAGS is a sticky OR; and a routine, inlined or called, runs
quiet and raises exactly its operation's flags, held bit for bit, and
flag for flag a lane at a time, to the golden function at every format
and attribute ("The operations").

### The operations

Every node of a step graph is one of these. Its name is softfloat.py's
OP_NAMES spelling, and its operands are in the golden function's order,
which is asm.py's OP_FIELDS order - but for `div` and `sqrt`, which no
tile instruction is: their names are the golden functions' own, and
their operands in those functions' order; and for the math library's
eighteen, named as `python/cft_golden/transcend.py` names the functions.

| written | node | golden function | 754-2019 | rounds | flags it can raise |
|---|---|---|---|---|---|
| `a + b` | `add(a, b)` | `sf.add` | 5.4.1 addition | once | all but divideByZero |
| `a - b` | `sub(a, b)` | `sf.sub` | 5.4.1 subtraction | once | the same |
| `a * b` | `mul(a, b)` | `sf.mul` | 5.4.1 multiplication | once | the same |
| `fma(a, b, c)` | `fma(a, b, c)`, a*b + c | `sf.fma` | 5.4.1 fusedMultiplyAdd | once | the same |
| `a / b` | `div(a, b)`, with an operand not a constant | `sf.div` | 5.4.1 division | once | all five: invalid (0/0, an infinity over an infinity, a signaling NaN), divideByZero (a finite nonzero over a zero), overflow, underflow, inexact |
| `sqrt(a)` | `sqrt(a)`, of an operand not a constant | `sf.sqrt` | 5.4.1 squareRoot | once | invalid (a negative nonzero, -infinity included, or a signaling NaN) and inexact |
| `exp(a)` | `exp(a)`, of an operand not a constant | `transcend.compute(fmt, "exp", a)` | 9.2 exp | once | invalid (a signaling NaN), overflow, underflow, inexact |
| `expm1(a)` | `expm1(a)`, the same | `transcend.compute(fmt, "expm1", a)` | 9.2 expm1 | once | the same |
| `exp2(a)` | `exp2(a)`, the same | `transcend.compute(fmt, "exp2", a)` | 9.2 exp2 | once | the same |
| `log(a)` | `log(a)`, the same | `transcend.compute(fmt, "log", a)` | 9.2 log | once | invalid (a negative nonzero, -infinity included, or a signaling NaN), divideByZero (a zero), inexact |
| `log2(a)` | `log2(a)`, the same | `transcend.compute(fmt, "log2", a)` | 9.2 log2 | once | the same |
| `log1p(a)` | `log1p(a)`, the same | `transcend.compute(fmt, "log1p", a)` | 9.2 logp1 | once | invalid (below -1, -infinity included, or a signaling NaN), divideByZero (-1), underflow, inexact |
| `sin(a)` | `sin(a)`, of an operand not a constant | `transcend.compute(fmt, "sin", a)` | 9.2 sin | once | invalid (an infinity or a signaling NaN), underflow, inexact |
| `cos(a)` | `cos(a)`, the same | `transcend.compute(fmt, "cos", a)` | 9.2 cos | once | invalid (an infinity or a signaling NaN), inexact |
| `tan(a)` | `tan(a)`, the same | `transcend.compute(fmt, "tan", a)` | 9.2 tan | once | the same as sin |
| `atan(a)` | `atan(a)`, of an operand not a constant | `transcend.compute(fmt, "atan", a)` | 9.2 atan | once | invalid (a signaling NaN), underflow, inexact |
| `asin(a)` | `asin(a)`, the same | `transcend.compute(fmt, "asin", a)` | 9.2 asin | once | invalid (outside [-1, 1], an infinity or a signaling NaN), underflow, inexact |
| `acos(a)` | `acos(a)`, the same | `transcend.compute(fmt, "acos", a)` | 9.2 acos | once | invalid (as asin), inexact |
| `atan2(y, x)` | `atan2(y, x)`, of operands not both constants | `transcend.compute(fmt, "atan2", y, x)` | 9.2 atan2 | once | invalid (a signaling NaN), underflow, inexact |
| `pow(a, b)` | `pow(a, b)`, of operands not both constants | `transcend.compute(fmt, "pow", a, b)` | 9.2 pow | once | invalid (a negative base and a non-integer power, a signaling NaN), divideByZero (a zero base, a negative power), overflow, underflow, inexact |
| `powr(a, b)` | `powr(a, b)`, the same | `transcend.compute(fmt, "powr", a, b)` | 9.2 powr | once | invalid (a base below 0, powr(0, 0), powr(+inf, 0), powr(1, +-inf), a signaling NaN), divideByZero, overflow, underflow, inexact |
| `pown(a, n)` | `pown(a, n)`, n an integer constant: operand 2 is a const entry whose exact value is n | `transcend.compute(fmt, "pown", a, 0, rnd, n)` | 9.2 pown | once | invalid (a signaling NaN), divideByZero (a zero base, n < 0), overflow, underflow, inexact |
| `rootn(a, n)` | `rootn(a, n)`, the same | `transcend.compute(fmt, "rootn", a, 0, rnd, n)` | 9.2 rootn | once | invalid (a negative base, n even; a signaling NaN), divideByZero (a zero base, n < 0), underflow, inexact |
| `compound(a, n)` | `compound(a, n)`, the same | `transcend.compute(fmt, "compound", a, 0, rnd, n)` | 9.2 compound | once | invalid (a base below -1, a signaling NaN), divideByZero (a = -1, n < 0), overflow, underflow, inexact |
| `-a` | `neg(a)` | `sf.neg` | 5.5.1 negate | no: exact | none, not even on a signaling NaN |
| `abs(a)` | `abs(a)` | `sf.fabs` | 5.5.1 abs | no | none |
| `copysign(a, b)` | `copysign(a, b)` | `sf.copysign` | 5.5.1 copySign | no | none |
| `min(a, b)` | `min(a, b)` | `sf.fmin` | 9.6 minimum | no | invalid on a signaling NaN |
| `max(a, b)` | `max(a, b)` | `sf.fmax` | 9.6 maximum | no | the same |
| `minnum(a, b)` | `minnum(a, b)` | `sf.fminnum` | 9.6 minimumNumber | no | the same |
| `maxnum(a, b)` | `maxnum(a, b)` | `sf.fmaxnum` | 9.6 maximumNumber | no | the same |
| `a < b` | `cmplt(a, b)` | `sf.cmplt`: 1.0 or +0.0 | 5.6.1 compareQuietLess | no | the same |
| `a <= b` | `cmple(a, b)` | `sf.cmple` | 5.6.1 compareQuietLessEqual | no | the same |
| `a > b` | `cmplt(b, a)` | `sf.cmplt`, swapped | 5.6.1 compareQuietGreater (5.11: Less, swapped) | no | the same |
| `a >= b` | `cmple(b, a)` | `sf.cmple`, swapped | 5.6.1 compareQuietGreaterEqual | no | the same |
| `a == b` | `cmpeq(a, b)` | `sf.cmpeq` | 5.6.1 compareQuietEqual | no | the same |
| `select(c, a, b)` | `select(a, b, c)` | `sf.select`: a if c's magnitude is not zero, else b | none: the tile's SELECT; quiet like 5.5.1 | no | none |

- The twenty-four that round take the program's one attribute; the rest
  ignore it, as `softfloat.compute` does.
- **The math library's six** (M1's build, item 3, 2026-10-15) are each
  one correctly rounded operation, under the program's attribute, with
  exactly the flags its golden function raises: transcend.py's, called
  through the interpreter's operation table by the node's own name
  (`transcend.compute(fmt, name, a, 0, rnd)`), the same functions the
  conformance profile's transcendental vector sets are generated from
  (CONFORMANCE.md). Their special values are 754-2019's 9.2: a quiet NaN
  in gives the canonical NaN and no flag; exp(+-0) and exp2(+-0) are 1 and
  expm1(+-0) and log1p(+-0) keep the zero's sign; log, log2 and log1p are
  -infinity with divideByZero at their pole (a zero; log1p's -1) and a NaN
  with invalid below it. IEEE 754-2019 calls log1p `logp1`; the language
  writes transcend.py's name.
  - **mpmath.** transcend.py decides each rounding through mpmath's
    rigorous enclosures, so `lang.run` of a graph holding one of the six
    needs mpmath. Without it the run raises transcend.ZivEscalation,
    naming mpmath and the functions, before any lane runs (the
    interpreter's need_mpmath), so whether a run needs it is a property
    of its graph, never of its lanes; a graph without the six never
    imports it, and checking, rendering and reading back a source that
    uses them never need it (Logan's answer to M1's question 10: accept
    mpmath in the language's checks). The certificate auditor maps the
    same failure to `definition-unavailable` (docs/CERTIFICATES.md).
  - **The compiler** carries them since M1's build, item 4 (2026-10-15,
    cftc's output version 6), as division and the root are carried: each
    run-time call a ROUTINE inlined where its node stands - the math
    library's generator's fragment (`python/cft_golden/mathlib.py`,
    handed out by name by `routines.py`), built at the program's format
    and attribute - run in a quiet region, then a raise of its flag word
    (R24). Such an image needs flag control, so revision 7's targets
    refuse it `target-feature`, and the software targets and revision
    8's compile it. A function of a constant is folded here, by the
    language, and compiles as the constant it is. The generator derives
    its constants through mpmath, so on a host without mpmath a source
    holding one of the six at run time is refused `routine-unavailable`
    - the one refusal that depends on the host ("Every refusal, by
    name"). From item 3 until item 4 the compiler refused every source
    naming one, at run time or folded, by an interim name,
    `math-library`; that name went with item 4. The interpreter runs
    both.
  - **sin, cos and tan in the compiler** (M2's build, 2026-11-02,
    cftc's output version 7) are carried the same way, nine routines in
    all, in `routines.py`'s one order, the step graph's `OPS` (div, sqrt,
    exp, expm1, exp2, log, log1p, log2, sin, cos, tan): the same
    quiet region and raise of a flag word that may carry the mark, the
    same refusals - `target-feature` on revision 7's four targets, which
    publish no flag control, `routine-unavailable` without mpmath - and
    the same images for `sw` and revision 8's three. Four things differ.
    Their fragments keep 23, 26, 17 and 16 values live at fp32, fp64,
    fp128 and fp256, past the six's 21 and 13, so the internal check
    holds them to caps of their own (`routines.LIVE_CAP`, one row each),
    and the allocator's 29 registers (r3 to r31) leave less beside a
    call: the first value spilled comes with 7, 4, 13 and 14 other values
    live (30 less the cap; exp's are 11 at fp32 and 19 elsewhere),
    measured at every k from 0 to 20 for each of the three. They are
    long: sin 939, 406, 382 and 389 instructions at fp32, fp64, fp128 and
    fp256, cos 936, 402, 378 and 385, tan 993, 419, 397 and 406. sin's
    and cos's hold MIN and MAX against bank words, a clamp no other
    routine has, which the emitter, the assembler and the internal check
    take as any instruction. And the three of one operand share their
    reduction and their polynomials - the compiler hash-conses a
    routine's instructions across the instances of a step - so sin(y) and
    cos(y) together cost 988, 434, 411 and 418 instructions and all three
    1,088, 475, 455 and 464 at the four formats, where apart they would
    cost the sums (measured, the study's figures at the double word's
    three). That is what makes the derivative rules cheap: sin's tangent
    reads cos(a), cos's reads sin(a) and tan's reads its own result, each
    one call a call and not one a vector, whatever the tangent vectors
    ("The rules"); the pendulum and a rigid body's attitude are committed
    at fp64 and fp256 with their compiled bytes
    (`programs/systems/compiled-tangent/`). A function of a constant is
    folded by the language, `sin(0)` and `tan(0)` to 0 and `cos(0)` to 1,
    and compiles as the constant it is, with no mpmath.
  - **atan, asin, acos and atan2 in the compiler** (M4's build,
    2026-11-11, cftc's output version 8) are carried the same way, thirteen
    routines in all, in `routines.py`'s one order, the step graph's `OPS`
    (div, sqrt, exp, expm1, exp2, log, log1p, log2, sin, cos, tan, atan,
    asin, acos, atan2): the same quiet region and raise of a flag word that
    may carry the mark, the same refusals - `target-feature` on revision
    7's four targets, `routine-unavailable` without mpmath - and the same
    images for `sw` and revision 8's three. Five things differ. atan2 is
    the first built routine of TWO inputs: its fragment's inputs are (y,
    x), bound in that order to the node's operands, and a call loop's
    record is two slots for it. Their fragments keep 15, 16, 16 and 19
    values live at fp64, fp128 and fp256 for atan, asin, acos and atan2
    (25, 25, 25 and 31 at fp32), so the internal check holds each to a cap
    of its own (`routines.LIVE_CAP`, one row each, which
    `mathlib.INV_LIVE_CAP` views), and the first value spilled beside a
    call comes with 15, 14, 14 and 11 other values live at fp64, fp128 and
    fp256 (30 less the cap) and with 5 for atan, asin and acos at fp32,
    measured at every k from 0 to 20; atan2's fp32 fragment keeps 31 live,
    past the allocator's 29 registers, and the image spills at k = 0 and
    still passes the internal check and runs as the golden function. They
    are 176, 186, 203 and 472 instructions (atan), 221, 235, 256 and 637
    (asin), 217, 231, 252 and 633 (acos) and 218, 228, 245 and 518 (atan2)
    at fp64, fp128, fp256 and fp32, and hold MIN against a bank word (atan
    and atan2 one; asin and acos one MIN and one MAX), which the emitter,
    the assembler and the internal check take as any instruction. asin(y)
    and acos(y) of one operand share their front: 255 instructions
    together against 438 apart at fp64 (measured, the study's question 1).
    And their rules write no routine node of their own: each costs a
    vector one run-time division after a primal-only denominator the
    compiler shares. A compiled image's tangent step can still hold calls
    of the four, as copies of primal calls: the step graph gives an
    unlabelled node one use, so a rule that reads a call a second time (a
    product or a quotient of the call by another value does) is given the
    call written again. `next x = atan(y) * x` with a tangent vector holds
    one atan in its primal step and a second in its tangent step, and in
    "atan and atan2, a map" at fp64 under rne the copies are 394 of the
    image body's 2,383 instructions (computed, M4SL's entry of 2026-11-11
    in VALIDATION.md). The follower of a phase (atan2 of two state
    components and the unary three of one) holds none of the four in its
    tangent step (python/tests/test_cftc_invtrig.py), and is committed at
    fp64 and fp256 with its compiled bytes
    (`programs/systems/compiled-tangent/`). A function of a constant is
    folded by the language - `atan(0)`, `asin(0)` and `acos(1)` to their
    values, `atan2(0, c)` for a constant c >= 0 - and compiles as the
    constant it is, with no mpmath.
  - **pow, powr, pown, rootn and compound in the compiler** (M3's build,
    2026-11-24, cftc's output version 9) are carried the same way, eighteen
    routines in all, in `routines.py`'s one order, the step graph's `OPS`
    (div, sqrt, exp, expm1, exp2, log, log1p, log2, sin, cos, tan, atan,
    asin, acos, atan2, pow, powr, pown, rootn, compound): the same quiet
    region and raise of a flag word that may carry the mark, the same
    refusals - `target-feature` on revision 7's four targets,
    `routine-unavailable` without mpmath - and the same images for `sw`
    and revision 8's three. Several things differ. pow and powr are routines
    of TWO inputs, x then y, bound in that order to the node's operands,
    and a call loop's record is two slots for each. pown, rootn and
    compound take ONE input and an INTEGER n, the second operand of their
    node, a constant of the step graph read from its exact value alone
    (never its encoding, which at fp32 and fp64 does not carry n): n keys
    the fragment, so pown(x, 3) and pown(x, 5) are two instances,
    `pown(3)` and `pown(5)`, two fragments, two keys in the manifest and
    two call-loop batches, and a const read as an n alone is in no bank
    slot. The exponents 2, 1 and -1 are rewritten before the lowering, in
    the step and in a tangent section alike: pow(x, 2) and pown(x, 2) as
    x * x, pow(x, 1), pown(x, 1) and rootn(x, 1) as x * 1, pow(x, -1),
    pown(x, -1) and rootn(x, -1) as 1 / x, each bit for bit and flag for
    flag the node's value at every format where the node compiles; powr,
    rootn(x, 2), compound(x, 1) and pow(x, 1/2) are not rewritten, and the
    manifest says what was written (`lowering.rewritten`, only where
    there is one; `graph_by_op` stays the graph's). Their fragments keep
    30, 23, 21, 19 and 22 values live at fp64 (30, 22, 21, 19 and 22 at
    fp128 and fp256) for pow, powr, pown, rootn and compound, and pow 32
    and powr 29 at fp32, so the internal check holds each to a cap of its
    own (`routines.LIVE_CAP`, which `mathlib.POW_LIVE_CAP` views); the
    first value spilled beside a call comes with 0, 7, 9, 11 and 8 other
    values live at fp64 (30 less the cap; pown at n = -2^63, 10 at fp128
    and fp256 for n = 3 whose fragment keeps 20), -2 for pow at fp32
    (spilling 3 slots at k = 0) and +1 for powr, measured at every k from
    0 to 20. All five are built at fp32, the triple word: pown keeps 28 values
    live and rootn 27 (2 and 3 other values beside a call, 30 less the cap),
    in 877 and 892 instructions at n = 3 under rne (python/cft_golden/mathlib.py:
    `fragment("pown", FP32, RNE, 3)` and `("rootn", ...)`), and compound
    (parcel M3F3's, the model's fixB) 32 values live, -2 beside a call (30 less
    the cap: a call spills at once, as pow's does), in 1,063 instructions at
    n = 3 under rne (`fragment("compound", FP32, RNE, 3)`); no node is
    refused for want of an fp32 fragment, and the compiler's table of the
    names not built at fp32 (`NOT_BUILT_FP32`) is empty.
    The fragments are 434, 489, 540 and 925 instructions (pow), 413, 468,
    519 and 903 (powr) at fp64, fp128, fp256 and fp32, and 386, 442 and
    493 (pown at n = 3), 387, 443 and 494 (rootn), 410, 469 and 520
    (compound) at the first three. pow(x, y) and powr(x, y) of the same
    operands share their front: 329, 384, 435 and 800 instructions at
    fp64, fp128, fp256 and fp32, and two powers of one base share the
    logarithm, 173, 217, 255 and 434 (measured, python/tests/
    test_cftc_pow.py). The atmosphere - a body falling through a power-law
    atmosphere, pow with a non-integer constant exponent and pown with n =
    3, with a tangent vector - is committed at fp64 and fp256 with its
    compiled bytes (`programs/systems/compiled-tangent/`); the rule of
    pown writes pown(v, 2), which the compiler writes as v * v. A function
    of constants is folded by the language and compiles as the constant it
    is, with no mpmath.
  - **A marked lane** (the structured families; M1's question 4). A
    compiled routine of the six, since M2's build of sin, cos and tan,
    and since M4's build of atan, asin, acos and atan2, decides its last
    bit in the lane, and
    where its in-lane test cannot decide it - where the true value lies
    within the routine's error bound of a rounding boundary - it marks
    the lane (bit 7 of its raised word; R24 and R23's lane byte, and
    STATUS[6]). The three also mark, at fp128 and fp256, every lane at or
    past 2^1024 whatever the test says, and there the guess is wrong in
    some lanes (the study, docs/studies/M2-trig.md; the stages' T legs
    hold such lanes). atan2 also marks, at every format fp32 included,
    every lane whose exact |y / x| (y not zero, x positive, |y| < x) is
    below the lower edge of its tiny-quotient range, whatever the test
    says. It marks on its computed quotient, so in the narrow band above
    that edge, where the seed's error decides, a lane may be marked or not,
    and above the band the test decides. The edge and the band are the
    double word's at fp64, fp128 and fp256 (`_tq_band` in
    python/tests/mathlib_inv_harness.py, which `atan2_status` in
    python/tests/mathlib_inv_family.py uses) and the triple word's at fp32,
    2^-76 (`_tq_band_tw`; mathlib.py's `_build_atan2_tw`). The stages' U
    legs hold lanes below the edge, and exact-quotient lanes above it (not
    marked at fp64, fp128 and fp256; at fp32 those under the image's 2^-76
    are marked without being demanded), and none in the band at any format (MEASURED over
    the pairs and lanes the legs draw: docs/studies/M4-invtrig.md and
    docs/VALIDATION.md, the entry of M4SL); at fp32 their edge is the double
    word's, 2^-100, which `atan2_status` demands from, not the image's. The
    language's definition is unchanged by a mark: a
    marked lane is replayed by the definition, `lang.run`, and the
    image's guess is compared only as a guess. Next to an exact case -
    exp near 0, log near 1, the arguments x = c 2^-e and 1 + c ulp the
    study counts (docs/studies/M1-exp-log.md, 3.5) - that holds for
    whole windows of arguments, not for a few rare bits: a workload that
    lives in such a window marks there on purpose.
  - **The stages replay a marked lane** (M1's build, item 5,
    2026-10-19). The `lang`, `lang-routines` and `tangent` stages compare
    every image with `lang.run` under one rule (`programs/lang_check.py`,
    "the marked-lane rule", which `programs/tangent_check.py` shares),
    after `python/cft_golden/cert2.py`'s `replay_segment`, which replays a
    certificate version 2's marked lanes. The interpreter is run lane by
    lane, so that each lane's own flags are known, and each checkpoint
    - the image run for 1, 2, 5 and its own steps, each a run from the
    initial states with nothing carried from one checkpoint's replay to
    the next, since a lane's value after s steps is `lang.run` of that
    lane for s steps - is held to this:
    - a lane whose byte carries the mark is replayed by the definition:
      its values - states and tangents - and its flags stand in for the
      image's, whose guess is counted, reported where it is wrong in its
      values or its flags, and never required;
    - every other lane equals the definition bit for bit - states,
      tangents, lane params - and its byte is exactly the definition's
      five flags for that lane, [7:5] clear;
    - FLAGS after the replay, the OR of the corrected bytes, is
      `lang.run`'s, and FLAGS as the run reports it is the OR of the raw
      bytes; STATUS is zero but for STATUS[6], which is set exactly when
      some lane's byte is marked; and a lane marked at one checkpoint is
      marked at every later one.

    An image that marks no lane is held as it was before the rule, and by
    its bytes besides. The structured families' arguments are put in the
    lanes on purpose (`python/tests/mathlib_family.py`), every one of
    those lanes that the study's theory demands marked is asserted
    marked, and the rule has
    controls of its own - a hand-written image that marks lanes, run with
    a fault planted in a copy of its runs - so that a stage that never saw
    a mark cannot pass for one that replayed it. A certificate from
    cft-segrun does not replay a lane of the six: its version-1
    certificate holds what the machine ran, a marked lane's guess
    included (STATUS[6] on the segment), and its version-2 writer
    replays only by an image of the source that decides the lane
    (`replay-missing` without one, `replay-undecided` where the replay
    image marks the lane too; docs/CERTIFICATES.md, "A marked lane"),
    which no image of the six or of the three is. So a segment that marks
    a lane still fails the `tangent` stage's certificate leg by name.

    **Which half of the replay a check reads** (M2's build, wave 4). A
    marked lane's replay has two halves, and "replayed" is a statement of
    the rule's bookkeeping, not of a computation every check holds:
    - *the flags half is held by a check:* the definition's flags enter
      FLAGS after the replay and the run's FLAGS must be `lang.run`'s. Its
      proof is the rule's own controls (leg O's markstep, whose guess
      raises invalid where the definition raises inexact). In the legs of
      sin, cos and tan as drawn, a guess's [4:0] differ from the
      definition's in two lanes in all of T1 to T3 (counted there: one each in sin's
      and cos's T1; leg T does not count them): an Euler step at fp128 under rup from the largest finite state, where
      the definition raises overflow too; everywhere else in T1 to T3 they
      are equal,
      so the `lang-routines` legs of the three hold this half only through those
      two lanes. In the legs of atan, asin, acos and atan2 (U1 to U3) the
      guess's [4:0] differ from the definition's in some lanes of atan2 and
      in none of the other three, as drawn (counted in the legs' own lines:
      `guesses wrong in value ..., in flags ...`; the tally of I2 prints
      the totals), so those legs hold this half through atan2's lanes
      only, and `tangent`'s leg U does not count them;
    - *the values half is a count:* a marked lane's differing values add to
      the stage's counts of wrong guesses and to nothing else, and a guess
      is never required. For sin, cos and tan one check reads that count:
      the `lang-routines` stage's leg T1, on a one-call image
      (`next x = f(x)`, at the first checkpoint, where the image's state is
      the guess itself), asserts that the rule's count of wrong guesses is
      the count of marked lanes whose guess differs from the golden
      function of the lane's own argument (`routines.GOLDEN`, transcend.py,
      not the rule's definition), and that the count is nonzero at fp128
      and at fp256, where lanes far past 2^1024 hold wrong guesses. Which
      lanes are wrong is not asserted, and the check cannot cover an
      image where a sum can absorb a wrong guess (Runge-Kutta, Euler,
      Stormer-Verlet, a map with h), only the one-call image. The
      `tangent` stage's leg T counts wrong guesses in tangents as well,
      and asserts that count nonzero at fp128 and fp256 and its controls
      with a tangent vector, among them a lane that only the tangent's
      cos(a) marks, whose mark excuses the lane's primal state too.
      For atan, asin, acos and atan2 the same check is the `lang-routines`
      stage's leg U1 on the map configurations (`next x = f(x)`, and for
      atan2 `next y = atan2(y, x)` with x carried): the rule's count of
      wrong guesses equals the count against `routines.GOLDEN` of each
      marked lane's own argument, at every format, and is asserted
      nonzero at exactly the (function, format) cells where the harness
      pins a wrong guess (`python/tests/mathlib_inv_harness.py`,
      `STRUCT_GUESS_WRONG`) and a pinned attribute ran as a map, each
      pinned lane being wrong by that count. At every other cell - asin
      everywhere, atan at fp128 and fp256, atan2 at fp256, every function
      at fp32 - no committed lane has a wrong guess, the leg prints that
      the values half has nothing to count there, and no nonzero count is
      asserted. The `tangent` stage's leg U counts wrong guesses in tangents
      and states what it measured in its controls (the study's atan(3 2^-26)
      under rne at fp64, an atan2 range pair at fp64 and at fp32, a lane of
      the harness's pin), and shows that a flip in a marked lane's tangent
      is replayed, not red.
- **sin, cos and tan** (M2's build, 2026-11-02; the language at 1.2) are
  three more of the math library's, each one correctly rounded operation
  of a radian argument, under the program's attribute, with exactly the
  flags its golden function raises, called as the six are
  (`transcend.compute(fmt, name, a, 0, rnd)`). Their nodes stand directly
  after `log2` and before `neg` in `OPS` (lang/graph.py), which is the
  order the canonical form's operations line counts them in. Their special
  values are 754-2019's 9.2: sin(+-0) and tan(+-0) are +-0 and cos(+-0) is
  1, none raising a flag; an infinity gives the canonical NaN with
  invalid, a quiet NaN in the canonical NaN and no flag, a signaling NaN
  in invalid; a subnormal argument gives sin and tan underflow and
  inexact, cos inexact alone, and sin of the least normal gives inexact
  under some attributes and underflow with inexact under others; the
  other arguments measured give inexact alone (MEASURED over the golden
  functions at the four formats under the five attributes, at +-0, the
  least and greatest subnormals, the least normal, 1, the greatest
  normal, both infinities and a quiet and a signaling NaN: no other flag
  appeared, overflow included - this set is not every argument, and
  the binades just above the least normal are not in it). A graph
  holding one needs mpmath exactly
  as the six do, the one `need_mpmath` for all eighteen. Their derivative
  rules are in "The variational equations". The mathematical form prints
  them as `sin(a)`, `cos(a)` and `tan(a)`.
- **atan, asin, acos and atan2** (M4's build, 2026-11-11; the language at
  1.3) are four more of the math library's, each one correctly rounded
  operation, in radians, under the program's attribute, with exactly the
  flags its golden function raises, called as the nine are
  (`transcend.compute(fmt, name, a, b, rnd)`). **atan2(y, x) is the
  language's first node of two operands from the math library, y first**,
  as C and transcend.py have it: `atan2(1, 0)` is pi/2 and `atan2(0, 1)`
  is 0, and a call with another number of arguments is refused `arity`
  ("atan2 takes 2 arguments, and 1 is given"). Their nodes stand directly
  after `tan` and before `neg` in `OPS`, in the order atan, asin, acos,
  atan2, which is the order the canonical form's operations line counts
  them in. Their special values, MEASURED over the golden functions at
  the four formats under the five attributes (python/tests/
  test_lang_invtrig.py, the specials test; this set is not every
  argument): atan(+-0) and asin(+-0) are +-0, none raising a flag;
  acos(1) is +0 with no flag; atan(+-infinity) is +-pi/2 rounded, inexact
  alone; asin and acos of an argument outside [-1, 1], of an infinity and
  of the greatest normal are the canonical NaN with invalid, a quiet NaN
  in the canonical NaN and no flag, a signaling NaN in invalid; asin(+-1),
  acos(-1), acos(+-0) and every ordinary argument measured give inexact
  alone; a subnormal argument gives atan and asin underflow and inexact
  and acos inexact alone (atan of the least subnormal rounds to a zero
  under some attributes, with underflow and inexact); atan of the least
  normal gives inexact under some attributes and underflow with inexact
  under others. atan2(+-0, +0) and atan2(+-0, 1) are +-0, no flag, the
  sign y's; atan2(+-0, -0) and atan2(+-0, -1) are nonzero results,
  inexact alone (so atan2(+0, -0) is not 0, where the language's constant
  atan2(0, 0) is the fold's +0: a constant zero is +0); atan2(1, +-0) and
  atan2(-1, +0) are inexact alone; atan2(1, +infinity) is +0 with no flag
  and atan2(1, -infinity) inexact alone; atan2 of an infinite y over 1 or
  over an infinity is inexact alone; a NaN operand gives the canonical
  NaN, invalid only for a signaling NaN; a subnormal y over 1 or over the
  greatest normal, and the least normal over the greatest normal, give
  underflow and inexact (some of them, under some attributes, a zero).
  No other flag appeared in these arguments: no overflow, no
  divideByZero. A graph holding one needs mpmath exactly as the nine do.
  Their derivative rules are in "The variational equations". The
  mathematical form prints them as `arctan(a)`, `arcsin(a)`, `arccos(a)`
  and `atan2(y, x)`.
- **pow, powr, pown, rootn and compound** (M3's build, 2026-11-24; the
  language at 1.4) are five more of the math library's, each one
  correctly rounded operation under the program's attribute with exactly
  the flags its golden function raises, called as the thirteen are:
  `transcend.compute(fmt, name, a, b, rnd)` for pow and powr, whose
  operand order is **x first, then y** (`pow(2, 3)` is 8, and a call with
  another number of arguments is `arity`), and
  `transcend.compute(fmt, name, a, 0, rnd, n)` for pown, rootn and
  compound, whose second operand is the **integer n**. Their nodes stand
  directly after `atan2` and before `neg` in `OPS`, in the order pow,
  powr, pown, rootn, compound, which is the order the canonical form's
  operations line counts them in; **all five have two operands in the
  graph.**
  - **n is a constant of the graph.** The second operand of pown, rootn
    and compound is an integer constant of degree 0 in [-2^63, 2^63 - 1]:
    a literal, a `const` holding an integer, or any constant expression
    that folds to one (`pown(x, 2 + 1)`, `rootn(x, sqrt(4))`). The node's
    operand 2 is then the const entry whose **exact value is n**, and the
    interpreter takes n from it as an exact integer, **never from the
    constant's encoding**: at fp32 n = 2^31 - 1 rounds to 2^31 and at fp64
    n = 2^63 - 1 to 2^63, so an encoding does not hold every int64 (the
    gate holds both). Every other second operand is refused
    `integer-operand` ("n must be an integer constant within int64: pown,
    rootn and compound take an integer, which a lane does not hold"): a
    state, a param, a lane param or a let of one; `h`, a multiple of `h`
    (also one whose value is an integer, `8 * h` at h = 1/8) or a const
    that scales with h; a constant that is no integer, `5/2` or `0.5`; one
    outside int64, 2^63 (written out: `^` is `power`) or `-2^63 - 1`, and
    `1e30`. `-0` is `constant-negative-zero` before this check. **`rootn(x,
    0)` is `irrational-constant`** ("not a real number: rootn of order 0
    has no value") for every first operand. Measured over the shapes of
    python/tests/test_lang_pow.py's `N_SHAPES` for each of the three:
    `2 + 1`, `6/2`, `2.0`, `1e1`, `sqrt(4)`, `exp(0)` and a const holding 3
    are accepted; `h / h` is `unused` (the fold leaves h used by nothing).
  - Their special values, MEASURED over the golden functions at the four
    formats under the five attributes (this set is not every
    argument - it is the arguments named, with n in 0, 1, 2, 3, -1, -2,
    -3 for the three; python/tests/test_lang_pow.py's golden test holds
    the node to transcend.compute over its own pool): `pow(+-0, +-0)` and
    `pow(x, +-0)` for any x, a quiet NaN included, are 1 with no flag;
    `pow(1, y)` is 1 for y = +inf and a quiet NaN; `pow(+0, 1)` and
    `pow(+0, 2)` are +0, `pow(-0, 3)` is -0 and `pow(-0, 2)` is +0, none
    raising a flag; `pow(+0, -1)` and `pow(+0, -1/2)` are +inf with
    divideByZero and `pow(-0, -1)` is -inf with divideByZero; `pow(+0,
    -inf)` is +inf and `pow(+0, +inf)` is +0, with no flag; `pow(-8, 1/2)` is
    the canonical NaN with invalid; `pow(-inf, 3)` is -inf, `pow(-inf, 2)`
    +inf, `pow(-inf, -3)` -0 and `pow(-inf, 1/2)` +inf; `pow(-1, +-inf)` is
    1; a signaling NaN in either operand is the canonical NaN with invalid;
    `pow(2, 1/2)` and `pow(3, 1/3)` are inexact alone; the greatest normal
    squared is overflow with inexact (+inf, or the greatest normal under
    some attributes) and the least subnormal squared underflow with
    inexact. `powr(+0, +0)`, `powr(+inf, +0)`, `powr(1, +inf)`, `powr(-1,
    +-inf)` and powr of any base below 0 (of -inf too) are the canonical NaN
    with invalid; `powr(-0, 3)` is +0 and `powr(-0, -1)` +inf with
    divideByZero (powr reads -0 as +0); otherwise as pow. `pown(a, 0)` is 1
    with no flag for every a, a quiet NaN and an infinity included, and
    `pown(sNaN, 0)` is the canonical NaN with invalid; `pown(+-0, 1)` and `pown(+-0, 3)` are +-0, `pown(+-0, 2)`
    is +0, `pown(+-0, -1)` is +-inf and `pown(+-0, -2)` is +inf, with
    divideByZero; `pown(+-inf, n)` is the infinity or zero its sign and n's
    parity give, no flag; a quiet NaN is the canonical NaN, no flag.
    `rootn(+-0, n)` is +-0 for odd n > 0 and +0 for even n > 0, and for n
    < 0 an infinity with divideByZero; `rootn(a < 0, 2)`, `rootn(-8, -2)`
    and `rootn(-inf, +-2)` are the canonical NaN with invalid; `rootn(-inf,
    3)` is -inf. `compound(a, 0)` is 1 with no flag for a >= -1 and a quiet NaN, `compound(-1, n)` is +0 for n > 0 and +inf with
    divideByZero for n < 0; `compound(a < -1, n)` and
    `compound(-inf, n)` are the canonical NaN with invalid, `compound(+inf,
    n)` the infinity or zero n's sign gives. No other flag appeared in these
    arguments (the measuring script is named in docs/VALIDATION.md's M3L entry).
  - **The constants** are folded where the value is rational, in exact
    rationals ("Constants"), so `pow(8, 1/3)` is the exact constant 2.
    At run time `pow(8, y)` with y the constant 1/3 rounded under the
    program's attribute is 2 under rne and rmm and is **not 2** under rtz,
    rdn and rup, at all four formats (20 cells measured): the constant
    expression is the exact one, the run-time operation sees the rounded
    y.
  - Their derivative rules are in "The variational equations". The
    mathematical form prints them as the generic call, `pow(a, b)`,
    `powr(a, b)`, `pown(a, n)`, `rootn(a, n)` and `compound(a, n)`, as
    atan2's is: no conventional notation tells pow, powr and pown apart,
    and `a^n` would also be read for rootn's inverse. `^` and `**` stay
    refused, as `power`, the sentence now saying "or pow(x, y)".
  - **The compiler does not carry the five on this branch's tree**
    (M3C's parcel); a node `pow` reaches `cftc` as an `InternalError`
    until that parcel merges.
- **Division and the square root** (L4, 2026-10-02) are each one
  correctly rounded operation, with exactly the flags the golden function
  raises: a quiet NaN in gives the canonical NaN and no flag, as every
  arithmetic node does; `sqrt(-0)` is -0 and the root of +infinity is
  +infinity, neither raising anything; underflow is detected after
  rounding, as everywhere here. A tile has no divide or square-root
  instruction, so the compiler (parcel C4) carries each as a routine
  inlined where its node stands: divfull's or sqrtfull's own
  instructions, relocated and specialised at the program's attribute
  (python/cft_golden/routines.py) - 177 to 191 for a division and 155
  to 171 for a root, by format and attribute - run in a quiet region,
  then a raise of a word holding exactly the operation's flags (revision
  8's flag control, docs/SEQUENCER.md, R24). The routine's internal
  attributes, such as the division's one truncating fma, are its own,
  and the source never sees them. An image holding one needs that
  feature, so revision 7's targets refuse it, `target-feature`; the
  software targets and revision 8's (`u50-rev8`, `u50-rev8-quad` and
  `u50-rev8-deep`) compile it, and libcft's software backend runs it.
- **A call loop.** A step whose routines, inlined, would pass 32,768
  instructions - a revision-7 tile's instruction memory - runs
  batches of them in loops instead: one copy of the routine in a
  `repeat`, called once a record in the scratch, the record's operands
  stored before the loop and its result read back after
  (python/cftc/callloop.py). A batch is the calls of one operation at
  one routine depth, so none reads another's result; the largest is
  looped first, then the next, until the step fits or none is left. Its
  size is its calls times its routine's fragment; ties go to the
  shallower, then by the routines' one order, that of the step graph's
  `OPS` (lang/graph.py) - div, sqrt, exp, expm1, exp2, log, log1p, log2,
  sin, cos, tan, atan, asin, acos, atan2, pow, powr, pown, rootn,
  compound, also that of the routines'
  words in the bank - so a step of division and root alone loops as it
  did before the six (M1's build, item 4), a step without sin, cos or tan
  as it did before them (M2's build), a step without atan, asin, acos
  or atan2 as it did before them (M4's build), and a step without the five
  as it did before them (M3's build), a batch of pown, rootn or compound
  being the calls of one n (and then by n, signed). A
  batch of the six loops as a root's does, one slot a record (with the
  constant at 32,768, 72 components each calling expm1, exp, exp2 and
  log1p loop the log1p and the exp batches, the records taking 398
  scratch slots, past sw's 256; measured for sw:1024, M1's build, item
  4), and so does a batch of sin, cos or tan: at fp64 a step of n sin
  calls is 31,237, 31,648, 32,059 and 32,470 instructions inlined at n =
  76, 77, 78 and 79 and loops all of them in one batch at n = 80 - 736
  instructions written, 33,363 run a step, in 160 scratch slots, inside
  sw's 256 (measured at every n from 76 to 80, M2's build). With the
  constant lowered, a step with three sin, three cos and three tan calls
  at one depth loops the tan batch first, then sin's, then cos's - the
  largest first, calls times the fragment's 419, 406 and 402
  instructions at fp64. A batch of atan, asin or acos loops as a root's
  does, one slot a record, and atan2's records are TWO slots a call (y,
  then x; with the constant lowered, a step with three atan, three asin,
  three acos and six atan2 calls at one depth loops atan2's batch first,
  then asin's, acos's and atan's, calls times the fragment's instructions
  at fp64); an atan2 operand every call takes from one bank slot, as the
  1.5 of `atan2(x, 1.5)`, is read from the bank and kept out of the
  records, which are then one slot a call. A batch whose loop body would
  need more registers than the allocator has (atan2 at fp32: 32, or 31
  with one input from a bank slot, against 29) is declined when the loop
  reaches it: it stays inlined, where the allocator spills, the loop goes
  on to the next batch, and the manifest's `routines.call_loop_declined`
  lists it (op, depth, calls, registers, room); a step that no loop could
  shorten enough is then held to the target's own capacities (M4's
  build, parcel M4LF). pow and powr are records of two slots (x, then y)
  and, MEASURED over every attribute, a batch of them is declined at fp32
  (pow: 33 registers, or 32 with y one constant; powr: 30, and 29 with one
  input fixed, which loops), and pow's also at fp64, fp128 and fp256 under
  rne and rmm (31, or 30 with y fixed); pown, rootn and compound, one slot
  a call and at most 23 registers, always loop (M3's build). A batch of one call is never looped - its loop would only add the
  loop's instructions to its one copy - so a step whose routines sit one
  to a batch, a chain of divisions each reading the last, is compiled
  inlined past the constant: the software targets, whose instruction
  memory is unbounded, take it, and so do revision 8's, which hold 2^24
  instructions (verifier-VC4's 180 chained divisions: 34,201
  instructions a step, inlined). Revision 7's targets refuse it
  `target-feature` first, as they refuse every image with a routine;
  a target that publishes flag control and holds fewer instructions
  than the image refuses it `program-capacity`, by name, as revision
  8's targets refuse an image past their 2^24 instructions. An operand every call takes from one bank slot - the 1 of a
  reciprocal, the constant of `x / 3` - is read from the bank and kept
  out of the records. The constant is the compiler's own and no
  target's number, so one image still serves every target that takes
  it. That is
  Logan's rule (2026-10-02): asked whether to build the loop with the
  routines or when a program first needs it, he chose "Build it now,
  last in C4 (Recommended)", inline unless the step would pass 32,768.
  Planar N bodies under rk4 at fp64 need it from N = 8: the step is
  40,477 instructions inlined and 31,342 with the first two stages' 56
  divisions looped, 41,957 run, 3.5% more of the cost model's cycles a
  step, in 243 scratch slots for 220. Where inlining fits too (N = 6 and
  7, the loop forced), one loop adds 3.5% to the cycles, two 6.4% to
  6.6% and all four 7.8% to 8.2%, and the image shrinks by 22%, 45% and
  89% to 90% (measured, C4). A looped batch keeps every call's operands
  in its records, and its results until they are read, where inlining
  consumes each as it goes - so a loop can need far more scratch than
  the inlined step it replaces, and the step that first passes the
  constant can be the one that no longer fits: verifier-VC4's source of
  32,769 instructions loops one batch of 170 calls into 653 slots,
  refused `scratch-capacity` on the software backend's default 256,
  where one instruction shorter it compiles inlined in 171 (and N = 8
  bodies with two loops would take 272). The constant is Logan's rule,
  so that is its consequence, and a writer has two ways through: compile
  for a deeper scratch - `--target sw:1024`, or any deeper `sw:N` up
  to 32,768 slots, or one of revision 8's targets at 4,096 and 8,192
  slots, the image the same bytes - or write a step that
  stays under 32,768 instructions, with fewer routine calls a step.
  The loop's design departs from the step-6 plan's in four ways, each
  recorded in parcel C4's ledger and stated here or in
  `python/cftc/callloop.py`:
  the records are placed where the loop stands, in the lowest slots free
  there, rather than in a region fixed before allocation, so their first
  slot is a bank word written once the allocation is chosen; an operand
  every call takes from one bank slot is kept out of the records; a
  batch of one call is never looped; and cftc's output version went to
  4 for the loop (python/cftc's docstring).
- **Revision 8's targets** (parcel E, 2026-10-05; built in at cftc's
  output version 5, parcel TG, 2026-10-06). Revision 8's three images
  publish flag control: the single (`u50-rev8`, the image rev8a, with
  R21's augmented addition), the streaming quad (`u50-rev8-quad`, rev8q,
  without it - probe L measured R21's lanes at +10,595 LUTs a tile, so
  the quad is built without them) and the deep single (`u50-rev8-deep`,
  rev8d). python/cftc/targets.py states each as its image's words
  decode (docs/ROADMAP.md, "Revision 8"): 2^24 instructions a program,
  streamed; 512 constants and 1,024 deposit slots a lane; the feature
  words 0x7ff1f for the single and the deep single, the software
  handle's, and 0x77f1f for the quad; and 4,096 scratch slots a lane for
  the single and the quad, 8,192 for the deep single. The depths follow
  probe K (2026-10-05): the quad fits at 4,096 slots, the single is
  built "at the slots the quad will have", and a deep single at 16,384
  would cross both SLRs. Each target's words are the ones device-test
  -i read from its image on the card (2026-10-06): rev8a's, and the
  quad's and the deep single's, which are the plan's as computed. So
  a routine image compiles for each, the same bytes as for the
  software targets, where revision 7's refuse it `target-feature`; a
  step past 32,768 instructions compiles for them too, as for the
  software targets; and one slot past each depth is refused
  `scratch-capacity`, by name. Each is a `--target`, listed by
  `--targets`, and named in the `accepted_by` of every manifest whose
  image it fits. Until their depths were final the three were
  provisional (the lead's decision, 2026-10-05): no name, list or
  manifest saw them, so that "cftc 4 u50-rev8" never meant two images
  over time. They joined the built-in table together, as one output
  version step, 4 to 5, with the committed manifests, the output record
  and the certificate corpus remade.
- **A division by a constant** divides by the constant rounded once:
  `x / 3` is RN(x / RN(3)), the correctly rounded x/3 wherever the
  constant is exact in the format, and never a product by a rounded
  reciprocal - `x * (1/3)` is that, one rounding of 1/3 and then one of
  the product, and the two differ for about a third of all x at every
  format (measured, L4). A division by the constant 0 is a division like
  any other, as `x * 0` is a product, and gives what 754 gives: `x / 0`
  is an infinity with divideByZero for a finite nonzero x, a NaN with
  invalid for a zero x, an infinity with no flag for an infinite x, and
  the canonical NaN for a NaN x, invalid only for a signaling one. A
  constant over a constant is folded exactly ("Constants").
- `select` takes its arguments in C's conditional order, `c ? a : b`,
  not OpenCL's select. Both arms are operands, so both are computed:
  there is no branch.
- A comparison's value is 1.0 or +0.0, and may be used arithmetically.

### Refused in v1

| written | refusal | why |
|---|---|---|
| `sqrt(c)` of a constant that is no rational's square, `sqrt(2)` or `sqrt(-4)` | `irrational-constant` | a constant is an exact rational; `sqrt(9/4)` is folded to 3/2 ("Constants"), and the root of a param is taken at run time |
| one of the six of a constant whose value is irrational or not real, `exp(1)`, `log(2)`, `log(-4)` | `irrational-constant`; at a logarithm's pole, `log(0)`, `log2(0)`, `log1p(-1)`, `constant-division-by-zero` | a constant is an exact rational; `exp(0)`, `exp2(3)` and `log2(1/8)` are folded ("Constants"), and the function of a param is taken at run time |
| `sin`, `cos` or `tan` of a nonzero constant, `sin(1)`, `cos(1/2)`, `tan(-3)` | `irrational-constant`, never `constant-division-by-zero` | the sine, cosine and tangent of a nonzero rational are transcendental; `sin(0)`, `cos(0)` and `tan(0)` are folded ("Constants"), no constant is a pole of `tan` (pi/2 is irrational), and the function of a param is taken at run time |
| `atan`, `asin` or `acos` of a constant other than the fold's, `atan(1)`, `asin(1/2)`, `acos(0)`; `atan2` of constants other than the fold's, `atan2(1, 1)`, `atan2(0, -1)` | `irrational-constant`, never `constant-division-by-zero`; `asin(2)` and `acos(-3/2)`, outside [-1, 1], the same name, the sentence saying "not a real number" | the arcsine, arccosine, arctangent and angle of such rationals are transcendental (Hermite-Lindemann); `atan(0)`, `asin(0)`, `acos(1)` and `atan2(0, c)` for a constant c >= 0 are folded ("Constants"), and the function of a param is taken at run time |
| `pow`, `powr`, `pown`, `rootn` or `compound` of constants whose value is irrational or not real, `pow(2, 1/2)`, `pow(-8, 1/2)`, `powr(-1, 1)`, `rootn(2, 2)`, `rootn(-8, 2)`, `compound(-2, 3)` | `irrational-constant`, the sentence saying which; at a pole, `pow(0, -1)`, `pown(0, -1)`, `rootn(0, -3)`, `compound(-1, -1)`, `constant-division-by-zero`; past 2^+-2^20, `pow(10, 400000)`, `constant-range` | a constant is an exact rational; `pow(8, 1/3)`, `pown(3, 4)` and `rootn(8, 3)` are folded ("Constants"), and the function of a param is taken at run time |
| `pown(x, n)`, `rootn(x, n)` or `compound(x, n)` with n that is no integer constant within int64, `pown(x, y)`, `pown(x, 2.5)` | `integer-operand`; `rootn(x, 0)` is `irrational-constant` | the three take an integer, which a lane does not hold |
| `sinh` and the rest of the reserved transcendentals | `transcendental` at run time, `irrational-constant` on a constant | the rest of the correctly rounded math library is the later rounds' |
| `^` or `**` | `power` | write `x * x` (or `pow(x, y)`), and a longer product in the order meant |
| `t`, declared nowhere | `time-dependence` | carry time in the state, `state t` and `d/dt t = 1`, or count steps ("Time") |
| `h` in a flow's equations | `h-scope` | a step-halving run halves h; the right-hand side must not move with it |

Until 2026-10-02 a division with an operand that is not a constant was
refused here, `runtime-division`, and a square root, `runtime-sqrt` at
run time and `irrational-constant` of any constant, `sqrt(4)` included.
Both are operations now ("The operations"; parcel L4), and both names
are gone. The compiler refused them by a name of its own,
`runtime-routine`, until parcel C4 carried them as inlined routines;
that name went with it.

Until 2026-10-15 exp, expm1, exp2, log, log1p and log2 were refused here
too, `transcendental` at run time and `irrational-constant` of any
constant, `exp(0)` and `log(0)` included. They are operations now ("The
operations"; M1's build, item 3), folded of a constant where the value is
rational, and of a constant refused by name elsewhere ("Constants").
Three kinds of source are refused still, by another name: `log(0)`,
`log2(0)` and `log1p(-1)` are `constant-division-by-zero`, a function of
h is `h-nonlinear`, and a folded power past a format is the constant
refusals' (`exp2(2000)` at fp64 is `constant-overflow`). The compiler
refused the six by an interim name, `math-library`, until M1's build,
item 4, carried them (the same day, at cftc's output version 6); every
source it refused that way compiles now, its run-time six refused
`target-feature` on revision 7's targets and `routine-unavailable` on a
host without mpmath.

Until 2026-11-02 sin, cos and tan were refused here too, `transcendental`
at run time and `irrational-constant` of any constant, `sin(0)` included.
They are operations now ("The operations"; M2's build), folded of a
constant exactly 0 and refused of any other, `irrational-constant`, with
the reason in the sentence. Three kinds of source are refused still, by
another name: `sin(h)` is `h-nonlinear` (it was `irrational-constant`),
`sin(0 * h)` is `unused` (the fold leaves h used by nothing; it was
`irrational-constant`), and `sin(x, x)` or `cos()` is `arity` (it was
`transcendental`). The others keep their names. test_lang_trig.py's two
tables hold each source with the name it had at 19de866c.

Until 2026-11-11 atan, asin, acos and atan2 were refused here too,
`transcendental` at run time and `irrational-constant` of any constant,
`atan(0)` included. They are operations now ("The operations"; M4's
build), folded of constants where the value is 0 and refused of any other,
`irrational-constant`, with the reason in the sentence. Kinds of source
refused by another name: `atan(h)` is `h-nonlinear` (it was
`irrational-constant`), `atan(0 * h)` is `unused` (the fold leaves h used
by nothing; it was `irrational-constant`), and `atan(x, x)` or `atan2(x)`
is `arity` (it was `transcendental`). The others keep their names.
test_lang_invtrig.py's table holds each source with the name it had at
21b98aec (the commit before M4's build), 91 sources, among them `asin(2)`
(`irrational-constant` before and after, the sentence now "not a real
number"), `atan2(0, -1)` (`irrational-constant` before and after),
`atan2(-0, 1)` (`constant-negative-zero` before and after, read before
any fold) and `atan2(0, 0)` (`irrational-constant` before, folded to 0
now).

Until 2026-11-24 pow, powr, pown and rootn were refused here too,
`transcendental` at run time and `irrational-constant` of any constant,
`pow(2, 3)` included, and `compound` was not a name the language knew:
`unknown-function` for a call, and a valid name for a value. They are
operations now ("The operations"; M3's build), folded of constants where
the value is rational and refused of any other by name. What changed,
MEASURED against a copy of the base's `python/` (f7a1ce95), each source
written as `x * <call>` or `<call>` in a one-state map at fp64
(python/tests/test_lang_pow.py's `FOLDS` and `N_SHAPES` hold each row with
its name after; the name before is the base's):

| source | before | after |
|---|---|---|
| `pow(x, 2)`, `pown(x, 3)`, `rootn(x, 3)`, `powr(x, 1/2)`, `pow(x, y)` | `transcendental` | a node |
| `compound(x, 2)` | `unknown-function` | a node |
| `x * pow(2, 3)`, `x * pow(0, 0)`, `x * pown(3, 4)`, `x * pown(0, 0)`, `x * rootn(8, 3)`, `x * pow(8, 1/3)` | `irrational-constant` | the exact constant (8, 1, 81, 1, 2, 2) |
| `x * compound(-1, 0)` | `unknown-function` | the constant 1 |
| `x * pow(0, -1)`, `x * pown(0, -1)`, `x * rootn(0, -1)` | `irrational-constant` | `constant-division-by-zero` |
| `x * compound(-1, -1)` | `unknown-function` | `constant-division-by-zero` |
| `x * pow(10, 400000)`, `x * pown(2, 2000000)` | `irrational-constant` | `constant-range` |
| `x * compound(-2, 3)` | `unknown-function` | `irrational-constant`, "not a real number" |
| `rootn(x, 0)` | `transcendental` | `irrational-constant`, "not a real number: rootn of order 0 has no value" |
| `pown(x, y)`, `pown(x, 2.5)`, `pown(x, 9223372036854775808)` | `transcendental` | `integer-operand` |
| `pown(x)` | `transcendental` | `arity` |
| `pown(x, -9223372036854775808)`, `pown(x, 2 + 1)` | `transcendental` | a node |
| `pow(-8, 1/2)`, `pow(2, 1/2)`, `powr(-1, 1)`, `powr(0, 0)`, `rootn(-8, 2)`, `rootn(2, 2)` | `irrational-constant` | `irrational-constant`, the sentence now saying why (not a real number, or irrational) |
| `pown(x, -0)` | `constant-negative-zero` | `constant-negative-zero` |
| a value or param named `compound` | accepted | `reserved-name` |

`pown(x, 2 + 1)` and `rootn(x, sqrt(4))` are accepted: the checker folds
n. The tangent of `pown(x, n)` and `compound(x, n)` at n = -2^63, and of
`rootn(x, n)` at n = -2^63 and -2^63 + 1, is refused `integer-operand` by
the derivation (n - 1 or 1 - n leaves int64): the primal stands.

## Constants

**A constant is an exact rational.**
- A literal, a `const`, `h`, and any operator or built-in whose operands
  are all constants make a constant. It is evaluated exactly, as a
  Fraction, and is not an operation.
- So `x * 2 * 3` is `(x * 2) * 3`, two multiplies, while `x * (2 * 3)`
  is `x * 6`, one.
- The square root of a constant is folded where it is exact, where the
  constant is a rational's square: `sqrt(4)` is 2 and `sqrt(9/4)` is 3/2
  (L4, 2026-10-02; they were `irrational-constant` before). Where no
  rational carries the root it is refused (below). Folding is the
  constant rule itself; a node would round twice - the constant once
  where it meets the run, then the root - and spend a run-time routine on
  a value fixed when compiled. The root of a fixed value taken at run
  time is the root of a param: `param two = 2`, `sqrt(two)`.
- **The math library's six of a constant** fold by the same rule, exactly
  where the value is rational and nowhere else (Logan's answer to M1's
  question 8, 2026-10-12): `exp(0)` is 1, `expm1(0)` is 0, `exp2(n)` is
  2^n for an integer n, `log(1)` is 0, `log1p(0)` is 0, and `log2(2^k)` is
  k. Every other value is irrational or not real, and is refused
  `irrational-constant`, the sentence saying why: e to a nonzero rational
  power is transcendental, and so is the logarithm of a positive
  rational other than 1 (Lindemann-Weierstrass); 2 to a power that is no
  integer is irrational, and log2 of a rational is rational only at a
  power of two; the logarithm of a negative constant, log1p's below -1,
  has no real value, as `sqrt(-4)` has none. The poles, `log(0)`,
  `log2(0)` and `log1p(-1)`, are `constant-division-by-zero`, which IEEE
  754 calls divideByZero and the operation raises. A folded value is a
  constant like any other, rounded once where it meets the run:
  `exp2(2000)` at fp64 is `constant-overflow`, `exp2(-2000)`
  `constant-rounds-to-zero`, and `exp2(-1075)` there, the tie half the
  smallest subnormal (2^(emin - p) at every format), rounds to that
  subnormal under rmm and rup, as the run-time operation does since the
  conformance profile's step to 3 (parcel XT; M1's question 5), and to
  zero, refused, under rne, rtz and rdn, where the operation gives +0 with
  underflow and inexact - the gate holds both at the four formats. An
  integer n past 2^20, whose power lies beyond every format by far, is
  `constant-range`. The function of a param is taken at run time.
- **sin, cos and tan of a constant** fold by the same rule (Logan's answer
  8 to the M2 study, 2026-10-14): `sin(0)` and `tan(0)` are 0 and `cos(0)`
  is 1, of a constant exactly 0 (`1 - 1` and `0 * h` are), and no other
  value is rational. A minus written on a zero literal, `sin(-0)`, is
  refused `constant-negative-zero` where it is read, before any fold ("What
  a rational cannot carry is refused", below). Every other constant is
  refused `irrational-constant`, the sentence saying why: the sine, cosine and
  tangent of a nonzero rational are transcendental (Hermite-Lindemann: for
  a nonzero algebraic c, e^(ic) is transcendental; were sin(c) or cos(c)
  algebraic, so would e^(ic) be, and were tan(c) an algebraic a,
  e^(2ic) = (1 + ia)/(1 - ia) would be). No constant is a pole of `tan`
  (pi/2 is irrational), so none of the three is ever
  `constant-division-by-zero`. A constant that changes with h's size is
  `h-nonlinear`, as for every function: `sin(h)`. The function of a param
  is taken at run time.
- **pow, powr, pown, rootn and compound of constants** (Logan's answer 7
  to the M3 study, 2026-11-19) fold exactly in rationals, wherever the
  value is rational: `constants.power_fold`, the one function the checker's
  folds and the exact evaluation of a graph share. `pow(c, d)` is 1 at d =
  0 (c = 0 included) and at c = 1, 0 at c = 0 for d > 0, and c^d for an
  integer d (c < 0 too, the sign by d's parity); for c > 0 and d = r/s in
  lowest terms with s > 1 it is c^(r/s) where c is a rational's s-th power
  (numerator and denominator both perfect s-th powers: `pow(4, 1/2)` is 2,
  `pow(8, 2/3)` is 4, `pow(8, 1/3)` is 2 - the exact constant, where the
  run-time `pow(8, y)` is not always 2, and which cells depend on how y
  is made, MEASURED at all four formats and five attributes: with y =
  RN(1/3), the one lane, it is 2 under rne, rtz, rdn and rmm and not 2
  under rup at fp32 (RN(1/3) lies above 1/3 there), and 2 under rne, rup
  and rmm and not 2 under rtz and rdn at fp64, fp128 and fp256 (RN(1/3)
  lies below 1/3 there); with y the constant 1/3 rounded under the
  program's own attribute, it is 2 under rne and rmm and not 2 under rtz,
  rdn and rup at every format) and otherwise `irrational-constant`: `pow(2, 1/2)`
  (were c^(r/s) rational, c would be a rational's s-th power); `pow(c < 0,
  d)` for a d that is no integer is `irrational-constant` "not a real
  number". `powr` is the same for c > 0, `powr(0, d > 0)` is 0, and `powr(c
  < 0, d)` and `powr(0, 0)` are "not a real number", as at run time
  (invalid). `pown(c, n)` is c^n (1 at n = 0, c = 0 included); `rootn(c, n)`
  is the |n|-th root where it is rational, the sign of c for an odd n, c at
  n = 1; `compound(c, n)` is (1 + c)^n, 1 at n = 0 for c >= -1. A zero base
  at a negative power - `pow(0, -1)`, `pown(0, -1)`, `rootn(0, -3)`,
  `compound(-1, -1)` - is `constant-division-by-zero`; a power past
  2^+-2^20 is `constant-range`, and **so is one whose exact numerator or
  denominator would need more than 2^22 bits** (|n| times the larger bit
  length of the base's numerator and denominator, for a base other than
  1 and -1: `pown(1 + 1e-30, 9223372036854775807)` has a small value and is
  refused `constant-range`, the sentence saying so, as is n = 2^62; n =
  2^63 is outside int64 and `integer-operand`). A minus on a zero literal is
  `constant-negative-zero` before any fold; a constant that changes with h
  in operand 2 of the three is `integer-operand`; in any other operand,
  `h-nonlinear`. A call of one constant and one operand that is not is a
  node, the constant a bank constant rounded once, except that n (operand
  2 of the three) is a const entry of exact value n and no bank constant
  of the compiler's.
- **atan, asin, acos and atan2 of constants** fold by the same rule
  (Logan's answer 8 to the M4 study, 2026-10-23): `atan(0)` and `asin(0)`
  are 0, `acos(1)` is 0, and `atan2(0, c)` is 0 for a constant c >= 0,
  `atan2(0, 0)` included (a constant 0 is +0, and atan2(+0, +0) is +0);
  of constants that are exactly so only (`1 - 1`, `0 * h` and `acos(cos(0))`
  are). Every other all-constant call is refused `irrational-constant`, the
  sentence saying why: the arctangent, arcsine and arccosine of a rational
  other than the folded one, and the angle atan2(y, x) of a rational point
  not on the positive x axis (`atan2(0, -1)` is pi), are transcendental
  (Hermite-Lindemann: were the angle t algebraic and nonzero, e^(it) would
  be); `asin(2)` and `acos(-3/2)`, outside [-1, 1], have no real value, and
  the sentence says "not a real number", as `log(-4)` does; none is ever
  `constant-division-by-zero`, `atan2(0, 0)` included, since none has a
  pole at a rational. A minus on a zero literal is
  `constant-negative-zero` before any fold (`atan2(-0, -1)`). A call of
  one constant and one operand that is not is a node, the constant a bank
  constant rounded once: `atan2(x, 1)`, and `atan2(0, x)`, which folds
  nothing. A constant that changes with h's size is `h-nonlinear`.
- The same holds inside the integrators' templates.

**Rounded once.** A constant is rounded ONCE, under the program's
attribute, where it meets a run-time operation or the bank:
- through `chars._round_rational`, one integer division and one
  `softfloat.round_pack`;
- never through binary64, and never twice: `h/6` is RN(1/600), not
  RN(RN(1/100)/6). No float can reach a constant at all: every constant
  path is Fractions and integers, and the code that holds a constant
  refuses a float outright (the gate sweeps abs and copysign over every
  power of h from -3 to 3, both signs of h, to hold it).

Its rounding's flags are the compiler's report, written into the
intention-out, and not the run's FLAGS.

**Zero is +0.** A constant whose exact value is zero is +0 under every
attribute. That covers `0`, `1 - 1` and `-1 * 0`, and a negated zero
the text did not write as one: `-(1 - 1)`, and `-i` where an index
variable i is 0. This is a choice: the exact rational has no sign of
zero, so the language does not invent one.

**What a rational cannot carry is refused.** In v1 a constant cannot be
any of these:
- `-0`, a minus written on a zero literal (`-0`, `-0.0`, `-(0)`,
  `- -0`, `-0x0p+0`): the writer asked for a sign the rational cannot
  keep, `constant-negative-zero`;
- `inf` or `infinity`: `constant-infinity`;
- `nan` or `snan`: `constant-nan`;
- a constant divided by a constant zero, or a logarithm of a constant at
  its pole, `log(0)`, `log2(0)`, `log1p(-1)`: `constant-division-by-zero`;
- the square root of a constant that is no rational's square - an
  irrational one, `sqrt(2)`, or none at all, `sqrt(-4)` - or one of the
  math library's eighteen of constants whose value is irrational, `exp(1)`
  or `sin(1)`, or not real, `log(-4)` or `asin(2)`: `irrational-constant`, its
  sentence saying which.

All of them can still arise at run time. A lane may start at -0, an
infinity or a NaN, and the operations make them.

**Rounding refusals.** A constant whose one rounding overflows is
`constant-overflow`, under every attribute, rtz included. A nonzero
constant that rounds to zero is `constant-rounds-to-zero`. A subnormal
constant is allowed and reported with its flags.

### const, param, lane param

- **`const NAME = expr`** is a name for a constant expression. Every use
  is the constant itself, folded into whatever constant expression
  contains it. A const cannot change per run: one value, one image.
- **`param NAME = expr`** is a bank slot that belongs to the run.
  - Its default is the expression's exact value rounded once. The
    expression must be constant (`not-constant`), and may not read h
    (`h-scope`).
  - Every use is a run-time leaf: `-beta` is a run-time neg of the
    bank's value.
  - A run may give another value (BANK_EXT), so one image serves every
    value.
- **`lane param NAME [= expr]`** is one value per lane, held after the
  state in the lane's scratch. It is a run-time leaf, and its optional
  default is what a run uses when it gives none.

Under rdn and rup the negation of a const is the attribute's rounding of
the negated exact value, so RN(-8/3) is not -RN(8/3). The negation of a
param is a run-time neg of its rounded value. For an exact constant
(`2`, `1/2`) the two agree. The gate holds 8/3, where they differ, and
2, where they agree, under both attributes.

### The step's constants

- **h** is the step's constant, declared by the `step` line.
- **h-scaled constants** are a template's multiples of h (h/2, h/6),
  each a constant expression evaluated exactly and rounded once. The
  step graph records each one's factor, so the compiler's manifest can
  list them and write the halved bank. Halving RN(c h) is exact for
  these magnitudes; the gate holds that, and verifier-P1 measured it.
- A constant is either independent of h or a rational multiple of it.
  `h*h`, `1/h` and `h + 1` do not halve with h, and are `h-nonlinear`.
  - The rule holds a constant's value, not the products and quotients
    that make it: the checker carries every constant as c x h^d,
    exactly, so `(h*h)/h` is h, and `(h*h)/(h*h)` is 1 - in a map, a
    use of h that folds away (below).
  - Folding constants, a sum of different powers of h, and a min, max,
    minnum, maxnum, comparison, select, square root or one of the math
    library's eighteen whose operands are all constants, one of them changing
    with h's size, are refused where they are folded, whatever surrounds
    them: `(h + 1) - 1` at its sum although its value is h, `min(h, 2*h)`
    although at h's sign it is a multiple of h, `sqrt(h)` and `sqrt(h*h)`
    (L4) although the second is |h|, and `exp(h)` and `log2(2*h)` (M1's
    build, item 3) and `sin(h)` (M2's). h's sign enters a constant only through copysign and
    abs. A run-time operation on an h-scaled constant is an operation like
    any other: `min(x, h)` in a map is a min of the state and the
    constant h, and `x / h` (L4) a division of the state by it, which a
    step-halving bank halves with the slot. `x * (1/h)` stays
    `h-nonlinear`: the constant that meets the run there is 1/h, which
    doubles when h halves, so a step-halving bank, which halves each
    h-scaled slot, would hold the wrong value.
- A flow's equations and their lets cannot read h, whatever it folds to,
  nor a const whose value changes with h's size (`h-scope`): a
  step-halving run halves h, and a right-hand side must not move with
  it. The rule refuses h read directly even where the value would not
  move, `(h/h) * x`, and a const that changes with h's size even where
  it is read so that it would not, `c/c`. A const whose value does not
  change with h's size is a plain rational wherever it is used, however
  it was written: `const c = h/h` is 1, and `copysign(1, h)` and
  `abs(h)/h` are h's sign, 1 or -1.
- **h's sign is fixed when a graph is compiled.** Every constant is
  c x h^d with c fixed by h's sign alone: `copysign(1, h)`, `abs(h)/h`
  and, in a map, `abs(h)` (h times h's sign) are folded at the graph's
  h. So a run may give h another value of the same sign, and that run
  is the system compiled at that h, bit for bit, its h-scaled constants
  recomputed; a run at an h of the other sign is refused
  (`step-size-sign`), since compiling there gives other constants. A
  step-halving run keeps the sign. Until 2026-10-01 such a run was
  accepted: `d/dt x = s * x` with `s = copysign(1, h)`, compiled at 1/8
  and run at -1/8, stepped 1 to 0.875 where compiling at -1/8 gives
  1.125 (verifier-VL1).
- A map may name a step, `step map, h = ...`. Its equations may then use
  h, and its h-scaled constants are listed like a template's.
- **A map that names h must use it in a constant that scales with it**,
  or it is `unused`: h is used only there. `h - h`, `h/h`,
  `(h*h)/(h*h)`, `copysign(1, h)`, `abs(h)/h` and `0*h` each fold to a
  constant that does not scale, and a map that reads h only so would
  declare an h its step never reads - a param's or lane param's default
  that reads such a const (`const c = h/h`, `param p = c`) included.
  Write the constant, or leave h out of the step line. In a map `abs(h)`
  is h times its sign, a scaled constant, and `h - h + h` is h; a flow
  always uses h, in its template.
  Until 2026-10-01 such a map was accepted, and its canonical form,
  declaring h and reading it nowhere, did not read back: the compiler
  stopped with exit 70 (the challenge suite's finding 1; parcel D2).

The references' constants at fp64 under rne. At fp256 every one equals
its classic bank slot as well; the gate holds both.

| constant | exact | encoding | hex significand | relative error | h-scaled |
|---|---|---|---|---|---|
| h | 1/100 | 0x3f847ae147ae147b | 0x1.47ae147ae147bp-7 | +2.0817e-17 | x 1 |
| h/2 | 1/200 | 0x3f747ae147ae147b | 0x1.47ae147ae147bp-8 | +2.0817e-17 | x 1/2 |
| h/6 | 1/600 | 0x3f5b4e81b4e81b4f | 0x1.b4e81b4e81b4fp-10 | +6.4185e-17 | x 1/6 |
| 2, 1 | 2, 1 | 0x4000000000000000, 0x3ff0000000000000 | 0x1p+1, 0x1p+0 | 0 | no |
| sigma, rho, F (params) | 10, 28, 8 | 0x4024..., 0x403c..., 0x4020... | 0x1.4p+3, 0x1.cp+4, 0x1p+3 | 0 | - |
| beta (param) | 8/3 | 0x4005555555555555 | 0x1.5555555555555p+1 | -5.5511e-17 | - |

**fp32.** At fp32 the language's h/6 is RN(1/600) = 0x3ada740e. The
classic bank's route, RN(RN(1/100)/6), gives 0x3ada740d, one ulp below:
- the relative errors are +2.4214e-08 for the language's value and
  -4.5635e-08 for the bank's route;
- there is no fp32 image, so the gate states the value and the
  difference.

**The time shift.** The time shift a template's constants carry, for
example 6 RN(h/6) / RN(h) - 1 for rk4, is no rounding rule's to remove.
The compiler's manifest states it, and the step graph carries everything
it needs. What it does to a t carried in the state is measured in
"Time".

## The step

**Flows and maps.** A flow steps with a template from the library,
expanded into one step. A map's equations are its step: `step map`.

**Step options.**
- The flow integrators take `h`, which they require
  (`missing-step-size`).
- stormer-verlet also takes `q = (...)` and `p = (...)`, the positions
  and the momenta.
- An option an integrator does not take is `step-option`.
- `h` that is exactly zero is `step-size-zero`.

### The integrators, written in the language

`python/cft_golden/lang/templates.py` holds this text, and the
language's own parser reads it. The gate holds this copy equal to it.

```
integrator euler
  next Y = fma(h, f(Y), Y)
end

integrator rk4
  let k1 = f(Y)
  let Y2 = fma(h/2, k1, Y)
  let k2 = f(Y2)
  let Y3 = fma(h/2, k2, Y)
  let k3 = f(Y3)
  let Y4 = fma(h, k3, Y)
  let k4 = f(Y4)
  let S2 = fma(2, k2, k1)
  let S3 = fma(2, k3, S2)
  let S4 = S3 + k4
  next Y = fma(h/6, S4, Y)
end

integrator stormer-verlet
  let Q1 = fma(h/2, v(P), Q)
  let P1 = fma(h, a(Q1), P)
  next Q = fma(h/2, v(P1), Q1)
  next P = P1
end
```

**The templates' names.**
- In a template, `Y` is the whole state. `Q` and `P` are stormer-verlet's
  positions and momenta.
- `f` is the whole right-hand side. `v` is the positions' right-hand
  sides, a function of P; `a` is the momenta's, a function of Q.
- `h` is the step.
- Every operation acts component by component, and a constant
  broadcasts.

**Labels.**
- A let's components are labelled `<let>.<component>`: `k1.x`,
  `Y2.x[3]`.
- A field let evaluated inside a template call is labelled
  `<let>.<name>` when the call is bound by a let (`k1.r`), and
  `<function><ordinal>.<name>` when the call is inline (`a1.r`).

**The orders, from programs/gen_odes.py, line by line.**
- **rk4.**
  - The stage inputs are fma(H2, k1, Y) (lorenz63 :331-332, lorenz96
    :464), fma(H2, k2, Y) (:337-338, :468) and fma(H, k3, Y) (:343-344,
    :475-476).
  - The sum is fma(TWO, k2, k1) (:335-336, :471), then fma(TWO, k3, S2)
    (:341-342, :479), then S3 + k4 (:347-348, :483).
  - The update is fma(H6, S4, Y) (:349-350, :485).
  - The right-hand sides (:279-287, :456-459) are as the references
    write them.
- **stormer-verlet**, drift-kick-drift.
  - Each drift is fma(H2, p, q) (henonheiles :566-567, :577-578).
  - The kicks are fma(MH, t0, px) (:570) and fma(H, t2, py) (:576), with
    t0 = x * fma(TWO, y, ONE) (:568-569) and t2 = fma(y, y - ONE,
    -(x * x)) (:572-575).
- **euler** has no image in the tree. fma(h, f, Y) is rk4's update with
  one stage: one rounding a component.

**The kick.** The kick is `P1 = fma(h, a(Q1), P)` for every system: the
force is the writer's right-hand side, as written. Henon-Heiles's px
kick is therefore fma(h, -(x * fma(2, y, 1)), px). The image writes
fma(MH, t0, px), moving the force's sign into a -h slot. Why the
language does not:
1. **One template serves every system.** The force is the writer's
   expression, and the template does not reach into it to move a sign.
2. **The image's form needs a -h constant.** Under the constant rule
   that is RN(-h), which under rdn and rup is not -RN(h), so the two
   kicks would part under the directed attributes.
3. **The h-scaled constants stay h and h/2.**
4. **It is the image's bits.** The exact product h * (-t0) equals
   (-h) * t0, and there is one rounding. A NaN result is the canonical
   NaN, and neg raises nothing (5.5.1). So the value and the FLAGS are
   equal, and the gate holds it on states and FLAGS, its overflow,
   signaling-NaN and subnormal lanes included.

The price is one neg more a step: 13 nodes against the image's 12.
Folding that neg into a slot holding -RN(h), the sign-flipped h slot, is
the compiler's to prove, not this definition's.

**Stormer-verlet's rules.** stormer-verlet needs a separable system:
- q and p split the state, each component in exactly one
  (`verlet-partition`);
- a position's right-hand side reads no position, and a momentum's reads
  no momentum (`verlet-not-separable`).

### A written-out step

**The block.** After `step`, a flow may write its expanded step out:
```
expansion
  let LABEL = ...
  next COMPONENT = ...
end
```
**What the checker does with it.**
- It parses the block as a map over the system's names: the state,
  params, lane params, consts, h and the block's own labels, but not the
  equations' lets.
- It builds the block's step graph and requires it to be the template's
  expansion, byte for byte. Anything else is `expansion-mismatch`, named
  at the first node that differs.
- A block on a map is `integrator-mismatch`.

So a writer can pin an expansion in a source, and a later compiler that
expands differently is refused by name. The canonical form writes the
block, and that is what makes its round trip a check of the expansion.

## Time

The language has no clock and no reserved `t`. A system that reads time
carries it in its state, and one that needs it exactly counts its
steps; both are written with what the language already has. Every
figure here was measured on the reference interpreter, `lang.run` - a
stage's values read from the step graph's labelled nodes, evaluated as
it evaluates them - from t = 0 and k = 0, under rne unless an attribute
is named, and `python/tests/test_lang_time.py` holds each one (parcel
T1, 2026-10-02). An ulp count is the number of floats between t and
RN(n h), the time after n steps rounded once to nearest, signed: +3 is
three floats above it.

### t in the state

```
state t, x
d/dt t = 1
d/dt x = fma(-t, x, 1)
```

- `t` is a name like any other: a source may declare it as state, a
  const or a param. A `t` that an equation reads and nothing declares
  is refused, `time-dependence`, and its sentence gives this advice.
- **It is not reserved.** A reserved `t` would refuse every source that
  follows that advice, `reserved-name` where it declares t, as making
  `tangent` a keyword refused every value named `tangent` ("The text").
- **What the templates make of it.** `d/dt t = 1` makes t's right-hand
  side the constant 1, and the canonical form shows each template's
  step on it:
  - euler: `next t = fma(h, 1, t)`;
  - rk4: `let Y2.t = fma(h/2, 1, t)`, Y3.t the same, `let Y4.t =
    fma(h, 1, t)` and `next t = fma(h/6, 6, t)`. Each stage reads its
    own time, rounded once, and the step adds 6 RN(h/6), which is not
    RN(h): the time shift of "The step's constants";
  - stormer-verlet, t among the positions: `let Q1.t = fma(h/2, 1, t)`
    and `next t = fma(h/2, 1, Q1.t)`, and the kick's force reads Q1.t,
    the midpoint time. Among the momenta t is kicked once by RN(h), and
    no force can read it.

### A dyadic step keeps t exact

With h = 1/64, t stayed exactly n h at every step to 10^4, under every
integrator and at every format. Under the other attributes, at fp64:
- euler and stormer-verlet stayed exact under every one. Each
  increment, h or h/2, is exact, and so is each sum while n h fits the
  format;
- rk4 stayed exact under rmm only. Its increment 6 RN(h/6) is not h,
  since h/6 = 1/384 is not dyadic: the nearest attributes round each
  sum back onto n h, and a directed one does not. From the first step t
  falls behind under rtz and rdn, -57, -658 and -4,538 ulps after 10^2,
  10^3 and 10^4 steps at fp64, and runs ahead under rup, +58, +659 and
  +4,539. With h = 3/64, whose half and sixth are dyadic, rk4 keeps t
  exact under every attribute.

### Drift otherwise

With h = 1/100 every sum rounds, and t wanders from n h. Ulps after n
steps:

| format | rk4 and euler, n = 10^2 | 10^3 | 10^4 | stormer-verlet, n = 10^2 | 10^3 | 10^4 |
|---|---|---|---|---|---|---|
| fp32 | -11 | +140 | +387 | -13 | +190 | -2,007 |
| fp64 | +3 | -95 | +1,003 | +3 | +92 | -1,299 |
| fp128 | +3 | -95 | +1,003 | +3 | +92 | -1,299 |
| fp256 | +4 | +60 | -1,602 | -32 | +70 | -2,001 |

- rk4 and euler agree at these marks but not at every step between.
  rk4 adds 6 RN(h/6) where euler adds RN(h), and the two sums round
  apart at 46 of the 10^4 steps at fp32, at one (the third) at fp64 and
  fp128, and at none at fp256, meeting again each time.
- fp128's rows are fp64's, at every step. Where every quantity a step
  rounds repeats in binary with a period dividing the bits one format
  carries beyond another, each sum rounds the same way relative to an
  ulp in both (verifier-VT1's theorem). fp128 carries 60 bits beyond
  fp64; euler rounds t + RN(h), stormer-verlet t + RN(h/2) and rk4
  t + 6 RN(h/6), and 1/100, 1/200 and 1/600 all repeat every 20 bits.
  At h = 1/99, which repeats every 30, euler and stormer-verlet agree
  between fp64 and fp128 at every step, but rk4, whose h/6 = 1/594
  repeats every 90, parts at 12 steps; at h = 1/19, every 18, the two
  formats differ.
- Under a directed attribute every rounding falls one way: after 10^4
  steps at fp64, rk4 and euler are -2,999 ulps off under rtz and rdn
  and +2,735 under rup. rmm's figures at fp64 are rne's.

### The step counter

```
state k, x
const dt = 1/100
d/dt k = 100              ; h's reciprocal, written as a number
let t = k * dt            ; the time, rounded once
d/dt x = fma(-t, x, 1)
step rk4, h = 1/100
```

- **A flow's equations cannot reach h.** `d/dt k = 1/h` is refused,
  `h-scope`: "a flow's equations cannot read h, whatever it folds to".
  So is `fma(k, h, t0)`, and so is a const read there whose value
  changes with h, `const dt = h` or `const c = 1/h`. h's reciprocal is
  written as a number and the step as a const, and k counts the
  declared step. A step-halving run halves k's increment, so k counts
  halves and k dt stays the time: k = n/2 at every step of 2 x 10^4 at
  h = 1/200, under rk4, euler and stormer-verlet, at fp64. At any other
  run value of h, k is not a count of steps.
- **Exact under the nearest attributes.** k = n at every step to 10^4,
  for h = 1/100, 1/10, 1/3 and 1/64 (rates 100, 10, 3 and 64), under
  rk4, euler and stormer-verlet with k among the positions or the
  momenta, at every format, and at fp64 under rmm too. Each step adds
  the template's increment - c RN(h) under euler and as a momentum,
  c RN(h/2) twice as a position, RN(6c) RN(h/6) under rk4 - which is
  1 + e for a small fixed e, and a nearest attribute rounds k + 1 + e
  back to k + 1 while e is under half an ulp of the count.
- **Not under the directed ones.** Under rtz, rdn and rup the count was
  wrong after the first step, for each of those h under each integrator
  at every format, except h = 1/64 under euler and stormer-verlet,
  whose increments are exact: at fp64 it stayed exact at every step.
  Under rk4 a step whose sixth is dyadic counts exactly under every
  attribute at fp64: h = 3/64, rate 64/3.
- **Its limit is 2^p, or 2^(p-1) among the positions.** k + 1 must be a
  float, so the count holds to 2^p steps under euler and rk4 and with k
  among stormer-verlet's momenta: 2^24 = 16,777,216 at fp32, 2^53 at
  fp64. Among the positions the first drift makes Q1.k = k + 1/2, which
  must be a float too, so the count holds to 2^(p-1): 2^23 = 8,388,608
  at fp32, 2^52 at fp64. rk4's stage counts n + 1/2, which give a stage
  its time, hold to 2^(p-1) as well. Started two below the limit with
  h = 1/100: at fp32 euler's counter and stormer-verlet's among the
  momenta stopped at 2^24, rk4's counted by twos, and stormer-verlet's
  among the positions stopped at 2^23; at fp64 each counted by twos
  past its limit. A segment may run 2^32 - 1 steps (`segment-steps`),
  so at fp32 one segment can outrun its counter.

**t from the counter.**
- `let t = k * dt` rounds n RN(1/100) once, and `fma(k, dt, t0)`, with
  t0 a param or a lane param, rounds n RN(dt) + t0 once. Nothing
  accumulates: at fp64 t equalled RN(n h) at 8,674 of the 10,001 counts
  from 0 to 10^4 and was one ulp off at the rest (fp32 7,332 equal,
  fp128 8,674, fp256 9,105; never two off).
- **A stage's time.** The field reads each stage's own counter, and
  rk4's are exact: Y2.k = Y3.k = n + 1/2 and Y4.k = n + 1, at every
  step and format. So the same let gives each stage its own time in one
  rounding: k2.t is RN((n + 1/2) RN(1/100)). Under stormer-verlet, k
  among the positions, the kick's force reads Q1.k = n + 1/2, the
  midpoint time.
- **The correctly rounded time**, RN(n h). Since run-time division
  (parcel L4), the language writes it as one division, `let t = k / 100`,
  which is the attribute's rounding of n/100 at every count (measured to
  10^4 by verifier-VI2: rne and rup at all four formats, and all five
  attributes at fp64). The compiler refused that division as
  `runtime-routine` until parcel C4, which carries it as a routine of
  177 to 191 instructions (186 at fp64 under rne); four operations are
  still the cheaper route to the same time: the exact residual and the
  one correction that the golden model's divide ends with
  (`python/cft_golden/sequences.py`), q = fma(r, y, q0):
  ```
  let q = k * dt
  let r = fma(-q, 100, k)   ; k - 100 q, exactly
  let t = fma(r, dt, q)
  ```
  It equalled RN(n/100) at every count from 0 to 10^4 - from the count
  of a map that counts with `next k = k + 1`, at every format under rne
  and at fp64 under rmm, and at fp64 from the flow's count under both.
  In that map, at every format, it gave rup's rounding of n/100 at
  every count; under rtz and rdn it missed at exactly the 400 counts
  n = 25j, where n/100 is itself a float, giving the float below it;
  and under rdn t at n = 0 is -0, the value right and the sign
  roundTowardNegative's for an exact zero sum.
  Past 10^4 it rests on Markstein's theorem for a quotient corrected by
  its residual, whose hypotheses hold here: dt is within 0.375 u of
  1/100 (u = 2^-p: -0.375 u at fp32, +0.1875 u at fp64 and fp128,
  -0.125 u at fp256), so q is within an ulp of n/100 at every count and
  its residual r is a float. verifier-VT1 measured it under rne and rmm
  with no miss at every count from 0 to 2^24 at fp32, and at 30,000,
  15,000 and 8,000 random counts at fp64, fp128 and fp256; the gate
  holds a seeded 4,000, 4,000, 2,000 and 1,000 counts past 10^4 through
  the language. At counts no one has run it is believed.

**What the counter cannot give:** an exact t at every count when h is
not dyadic, since n h is a float only at some counts - for h = 1/100
every 25th, where t = k * dt is exact - and at the rest t is at best
its rounding; h itself, since the rate and dt are written for the
declared step; a count under a directed attribute, unless the
template's increment is exact; a count past its limit, 2^p or 2^(p-1).
A map counts with `next k = k + 1`, exactly under every attribute, and
may read h: `let t = fma(k, h, t0)`.

### Forcing

`sin` and `cos` of t are operations since the language's 1.2 (M2's
build, 2026-11-02): with t in the state, `sin(w * t)` is one node of the
step, a correctly rounded sine of the product like any other node.
Before it `sin(w * t)` was refused, `transcendental` ("sin is not
computed by a program in v1"), and a rotation carried in the state
forced a system - which still does, without a routine. A reserved
function of t that no round has taken yet, `sinh(w * t)`, is refused
`transcendental` ("sinh is not computed by a program in v1") as `sin`
was:

```
state c, s          ; c = cos(w t), s = sin(w t), started by the host
param w = 1
d/dt c = -(w * s)
d/dt s = w * c
```

**Its own rounding.** c and s are state, stepped and rounded like any
other component: each right-hand side is one product, exact here with
w = 1, and each stage rounds. Nothing holds c^2 + s^2 to 1. Measured
exactly from the encodings, with h = 1/100, from c = 1 and s = 0, and
stormer-verlet's c a position and s a momentum; the rounding's share is
the measured value less the same step evaluated without rounding, its
constants as rounded and every operation exact:

| integrator, format | n = 10^2 | 10^3 | 10^4 | the rounding's, at 10^4 |
|---|---|---|---|---|
| rk4, fp32 | -1.1465e-07 | -2.4863e-07 | -2.2401e-06 | -2.2865e-06 |
| rk4, fp64 | -1.3880e-12 | -1.3888e-11 | -1.3889e-10 | -1.1986e-15 |
| rk4, fp256 | -1.3889e-12 | -1.3889e-11 | -1.3889e-10 | -1.9992e-70 |
| stormer-verlet, fp32 | +1.7645e-05 | +9.5304e-06 | +1.0495e-05 | +4.0936e-06 |
| stormer-verlet, fp64 and fp256 | +1.7702e-05 | +7.4001e-06 | +6.4012e-06 | +8.3061e-15 and -7.4655e-70 |

- From fp64 up the drift is the integrator's own. In exact arithmetic
  rk4's step multiplies c^2 + s^2 by 1 - (wh)^6/72 + (wh)^8/576, which
  comes to -1.3889e-10 after 10^4 steps; at fp32 the rounding's share
  is the larger. stormer-verlet keeps a nearby quadratic form, not
  c^2 + s^2, so its c^2 + s^2 oscillates without drifting. euler
  multiplies it by 1 + (wh)^2 a step: +1.7181e+00 after 10^4 steps at
  fp64.
- The phase is the integrator's too: after 10^4 steps at fp64,
  atan2(s, c) is 8.3330e-09 rad behind w t under rk4, about (wh)^5/120
  a step, and 4.1122e-04 rad ahead under stormer-verlet.
- With w = 3/10 the products round: at fp64 rk4's drift after 10^3
  steps is -1.2395e-14, of which -2.2705e-15 is the rounding's.

A forced, damped oscillator at resonance, x'' + gamma x' + x =
F cos(w t) with w = 1:

```
system forced
format fp64
round  rne
state  c, s, x, v
param  w = 1, F = 1/2, gamma = 1/10
d/dt c = -(w * s)
d/dt s = w * c
d/dt x = v
d/dt v = fma(F, c, -fma(gamma, v, x))
step   rk4, h = 1/100
```

From c = 1, s = 0 and rest, its c and s are the rotation's above, bit
for bit, and x stayed within 4.0276e-08 of the exact solution,
(F/gamma) (sin t - e^(-gamma t/2) sin(wd t)/wd) with
wd = sqrt(1 - gamma^2/4), at every step to t = 100. The rotation's lag
accounts for about 3.2e-08 of it and x's own rk4 error for about
0.8e-08: a twin of x and v forced by the exact cos t at rk4's stage
times stays within 0.8e-08 of the exact solution, and the example
within 3.2e-08 of the twin (verifier-VT1).

## The step graph

The checked form of one step. The checker builds it; the interpreter,
the renderers and the compiler read it. `python/cft_golden/lang/graph.py`
holds it, as canonical JSON, version 1 - or version 2 for a system with
tangent vectors, which adds three keys after `step` and changes nothing
before them (see "The variational equations").

| key | content |
|---|---|
| `cftl_graph` | 1, or 2 when the system declares tangent vectors |
| `system`, `format`, `round` | the name, the format, the one attribute |
| `state` | [[name, length or null]], declaration order. The flat component order s0, s1, ... is this order with an array's components by index: the lane layout |
| `lane` | [[name, default exact or null, encoding or null]] |
| `param` | [[name, default exact, encoding, flags]] |
| `integrator` | [name, h exact or null, options or null]; options are {"q": [...], "p": [...]} for stormer-verlet |
| `const` | [[exact, h-factor or null, encoding, flags]]: one entry per distinct (exact value, h-factor). The h-scaled come first by factor descending, then the rest by value ascending |
| `field` | a flow's right-hand sides once, over the state inputs: {"out": [ref], "nodes": [node]}. null for a map |
| `step` | one step with the template expanded: {"out", "nodes"}. What the interpreter runs and the compiler compiles |
| `tangent` | version 2 only: the tangent vectors' names, declaration order |
| `tangent_field` | version 2 only: the derivative of `field` along a tangent vector, {"out", "nodes"}; null for a map |
| `tangent_step` | version 2 only: the derivative of `step`, {"out", "nodes"}: what the interpreter runs once a vector, after the step |

**Nodes and refs.**
- A node is `[op, [ref, ...], label or null]`.
- A ref is `sN` (a state input), `lN` (a lane param), `pN` (a param),
  `cN` (a const) or `nN` (an earlier node of the same section). In a
  tangent section `nN` is a labelled node of the section it
  differentiates, `dN` an earlier node of the tangent section itself,
  and `tN` the tangent input N.
- Exact values are written `p/q` or `p`; encodings are `0x` and the
  format's width in hex digits.

**What makes the bytes canonical.**
- **One node per operator written**, after expansion. The graph does no
  sharing of identical subexpressions; the compiler may share. So an
  unlabelled node has exactly one use, which the builder asserts.
- **Constant subexpressions are folded exactly** as nodes are built.
- **Nodes are ordered by an iterative post-order walk** from the outputs,
  in state order, operands in order. The order of equations and lets,
  and spelling (`0.01` against `1/100`, `h/2` against `0.5*h`), do not
  reach the bytes. The order of declarations does where it is a layout:
  the state's is the lane layout, and the params' and lane params' are
  the bank's and the lane's.
- **ASCII, the key order above, no spaces, one node a line, a final
  newline.**
- **No set or hash order anywhere.** The gate builds each reference
  under two other PYTHONHASHSEEDs and compares the bytes.
- **Reading back.** `StepGraph.from_bytes` takes only the bytes the
  language would make. It refuses (`graph-format`) four kinds of input:
  - bytes not in this layout;
  - a ref that points forward;
  - an encoding that is not its exact value rounded once;
  - a graph that is not canonical.

  A graph is canonical when it is the graph of its own canonical form:
  rendered, parsed and checked again, it gives the same bytes. That
  refuses, among others, a dead node, a node order that is not the
  walk's, a shared unlabelled node, a const nothing reads, options on
  the wrong integrator, and a step that is not its field's expansion.
  JSON nested too deep is refused by name too.
- **The constants' report.** `StepGraph.constant_report()` lists every
  constant and default the step reads, as the compiler's manifest wants
  them: its spelling, exact value, h-factor, encoding, flags and exact
  relative error.

Each reference's step, against the image's ALU instructions a step
(counted from the image itself by the gate):

| system | equations | a step | the image's ALU a step | difference |
|---|---|---|---|---|
| lorenz63 | 8: 2 fma, 2 sub, 2 mul, 2 neg | 53: 26 fma, 3 add, 8 sub, 8 mul, 8 neg | 53, the same split | none |
| lorenz96 | 120: 40 fma, 80 sub | 760: 400 fma, 40 add, 320 sub | 760, the same split | none |
| henonheiles | 7: 2 fma, 1 sub, 2 mul, 2 neg | 13: 8 fma, 1 sub, 2 mul, 2 neg | 12: 8 fma, 1 sub, 2 mul, 1 neg | one neg: the kick, above |

Lorenz-96's 692 scratch accesses, and the REPEAT, ENDREP and HALT, are
the image's control codes, not nodes. Where the state lives is the
compiler's business.

## The reference interpreter

`python/cft_golden/lang/interp.py`:

```
run = lang.run(graph, states, steps,
               lane_params=None,   # one list a lane, declaration order; None takes the defaults
               params=None,        # {name: int, Fraction or a constant as text}: run values, each rounded once
               param_bits=None,    # {name: encoding}: run values as a bank carries them
               h=None,             # an exact step in place of h, of h's sign: every h-scaled constant recomputed
               at=(),              # step counts at which to record (states, FLAGS)
               tangents=None)      # with tangent vectors only: one list a lane, one list a vector of n encodings
run.states    # one list a lane: the state's encodings after `steps` steps
run.flags     # the five IEEE flags, a sticky OR over every node, lane and step
run.at        # {s: (states, flags)}
run.tangents      # with tangent vectors: one list a lane, one list a vector
run.primal_flags  # the primal nodes' FLAGS alone: the run without the tangents
run.at_tangents   # {s: tangents}
```

A system with tangent vectors is run as "The variational equations,
Running them" says: each step the primal nodes first, then each vector's
tangent nodes, which only read them.

**What a run does.** Each step, for each lane, every node of the step
section, in order, is evaluated by its golden function under the
program's attribute. A graph holding one of the math library's eighteen needs
mpmath for theirs; without it the run raises transcend.ZivEscalation,
naming mpmath and the functions, before any lane runs ("The
operations").
- **FLAGS** ORs every node's flags over every lane and step, exactly as
  seq.py ORs every ALU instruction's over its active lanes.
- **Constants' flags** are not FLAGS.
- **Lanes do not interact**: the language has no cross-lane condition,
  so running lane by lane is the lockstep run.

**The lane layout is seq.py's scratch block.** Lane k's values are its
state components then its lane params: m = n_state + n_lane values. That
is seq.py's `scratch_in[k*m:(k+1)*m]`, and after S steps
`Result.scratch_out[k*m : k*m + n_state]` is `run.states[k]`. For the
references m is 3, 40 and 4: exactly their images' `.scratch in` and
`.scratch out`.

**Run values.** A run value is an int, a Fraction, or a constant written
as text, which is read by the language's own rules:
- its literals, so `0x1p-3` and `8/3` are exact;
- exact arithmetic;
- a minus written on a zero refused;
- the bound of 2^+-1048576.

Each is rounded once under the program's attribute, and refused by the
same constant refusals as a source's constant.

**Refusals of a run.**
- A lane of the wrong length, or a list of lanes, a lane or a tangent
  vector that is not a list, is `lane-shape`.
- A value that is not an encoding is `lane-value`.
- A run value for no param is `unknown-param`.
- `param-value`: a Python float as a run value (it is binary64 already),
  text that is not a constant, or one param given both as a value and as
  an encoding.
- A step count that is not a whole number is `step-count`.
- An h of the other sign from the graph's is `step-size-sign` (see "The
  step's constants"): a run at an h of the same sign is the graph
  compiled at that h, and the gate holds that on every reference at h/2
  and 3h/7.

## The intention-out

Every compilation can write the program back out as the language
understood it, regenerated from the step graph and never from the
source, two ways. `python/cft_golden/lang/render.py` writes both.

**The canonical form** is the program in the language itself, in ASCII.
- **Lets and inlining.** Every labelled node is a `let`, and every
  unlabelled node, which has one use, is written in place.
- **Parentheses.** No reading depends on precedence.
  - A binary operation inside another is parenthesised, except a left
    operand of the same kind. `a + b - c` and `a * b * c` are written
    so: they are `(a + b) - c` and `(a * b) * c` by the language's own
    rule that binary operators associate left, and a long sum written
    out stays one level deep.
  - A binary operation under a unary minus is parenthesised, and so is
    a unary minus that is an operand of a binary operation: `(-x) * y`,
    `-(x * y)`.
  - A run of minuses is written flat, one minus a negation: `- -x`,
    `- - -(x * y)`. The parser reads a run in a loop, so the canonical
    form of any run reads back, however long.
- **Constants.** A constant is written as its h-multiple (`h`, `h/2`,
  `2*h`) or as its exact value, at any size:
  - a decimal when it terminates within 24 significant digits, an
    integer among them (`2`, `0.01`, `1e4400`);
  - a hexadecimal significand when it is dyadic and longer;
  - otherwise `p` or `p/q`, in full.
- **The step.** A flow keeps its equations and writes its step out in an
  `expansion` block. The block's lets come in the template's statement
  order, components in state order.
- **Comments.** They give the graph's sha256, the attribute and the
  format, the operation counts, each constant's exact value, encoding
  and relative error, the h-scaled constants, and each param's and lane
  param's default the same way (or that a lane param has none).

**The mathematical form** gives the equations in conventional notation,
in UTF-8 plain text.
- **fma.** Each fma is shown as the a*b + c it computes. When a is a
  constant it reads c + a·b, as textbooks write a stage. A negated
  addend reads as a subtraction.
- **Division and the square root** (L4). A quotient reads a/b, its
  numerator in parentheses where a product's operand would be (a sum, a
  quotient, a negation) and its denominator unless it is a name, a
  number or a call: x·y/z, (x/y)/z, x/(y·z). A root reads √(a). So
  `x * 8 / 3` reads x·8/3 and `x * (8/3)` x·(8/3).
- **The math library's six** (M1's build, item 3), each one operation, as
  a call: exp(a), expm1(a), 2^(a), ln(a), log1p(a) and log₂(a) - the
  conventional notation where there is one, and for expm1 and log1p the
  names numerical libraries give them, since e^a − 1 and ln(1 + a) would
  print two operations where the program performs one, rounded once. L,
  the rounded ln 2 in exp2's and log2's tangent rules, prints as the
  exact rational it is (6243314768165359/9007199254740992 at fp64 under
  rne), as every constant does.
- **sin, cos and tan** (M2's build), each one operation, as a call, in
  conventional notation already: sin(a), cos(a) and tan(a), in radians.
  A negated call keeps its sign outside the call and inside a product's
  parentheses, `(−sin(a))·da`, as every negation does.
- **atan, asin, acos and atan2** (M4's build), each one operation, as a
  call: arctan(a), arcsin(a) and arccos(a) in ISO 80000-2's conventional
  notation, in radians, and atan2(y, x), which has none, by the name
  numerical libraries give it, y first.
- **pow, powr, pown, rootn and compound** (M3's build), each one
  operation, as the generic call, pow(a, b), powr(a, b), pown(a, n),
  rootn(a, n) and compound(a, n), a first and n the integer: no
  conventional notation tells pow, powr and pown apart.
- **Parentheses** appear only where exact arithmetic needs them.
- **Constants.** Each constant is its exact value, and h-multiples print
  as `h/2` with h's value stated.
- **The step** is the template's own scheme: each let used once and not
  a call of the right-hand side is written in place.
- **Greek letters.** A name that spells a Greek letter prints as the
  letter: `sigma` as σ, `Delta` as Δ, all twenty-four, lower and capital.
  The mapping is cosmetic. The exact-evaluation check binds every value
  by its position in the step graph's own declarations, never by the
  glyph, and the third check holds every glyph printed.
- **No LaTeX.** There is no LaTeX rendering in this parcel. Every
  rendering needs its own exact-evaluation check before it can be
  trusted, and a LaTeX one would be a third renderer with its own check.

**The three checks**, held in the gate (`python/tests/test_lang.py`), on
the six references, on six written systems whose names are Greek
letters wherever a name is printed (params, lane params with and
without defaults, lets and an indexed let, state components, q and p,
each integrator, an h-scaled constant in a map, a quotient and a root),
and on sixty seeded random systems that cover every operation, division
and the square root among them, constants folded, lets, arrays, lane
params, every format and attribute, and each integrator and maps - every
operation but the math library's six, which have four written systems
and thirty seeded random systems of their own, a third of them with a
tangent vector, so that the sixty draws are what they were before M1's
build, item 3 - and sin, cos and tan (M2's build), which have the same,
four written systems and thirty seeded random ones of their own:
1. **The canonical form is itself a valid source.** Parsed again it gives
   the same step graph, byte for byte, and written out again it gives
   the same text, byte for byte, comments included. A canonical form
   that parses back to a different graph is a defect, not a style
   choice.
2. **The mathematical form, evaluated exactly at random rational points,
   gives what the step graph gives evaluated exactly.**
   - `python/tests/lang_mathform.py` is the test's own reader of the
     notation, sharing no code with the renderer.
   - For a flow it checks each right-hand side, and the whole step
     through the template's scheme. For rk4 that holds the expansion to
     the textbook scheme, exactly.
   - A quotient is exact in rationals; a square root in general is not.
     Both evaluations take the same convention for it (L4): the exact
     root where the argument is a rational's square, and otherwise the
     root rounded down to a multiple of 2^-256 - a fixed function of the
     exact argument (`graph.exact_root`; the reader computes its own). So
     the same root of the same value agrees exactly, while a root printed
     around another expression, or missing, does not. A point at which
     the step graph's evaluation divides by zero or takes the root of a
     negative number - in a select's discarded arm too, which the reader
     never evaluates - decides nothing and is drawn again; the gate holds
     that most points decide.
   - The math library's eighteen are exact in rationals only where their
     value is rational. Both evaluations take the same convention for them, as
     for the root (M1's build, item 3, and M2's;
     `graph.exact_transcendental`, the reader computing its own): exact
     there - exp(0) = 1, exp2(n) = 2^n, log(1) = 0, log2(2^k) = k,
     sin(0) = tan(0) = 0, cos(0) = 1, atan(0) = asin(0) = acos(1) = 0 and
     atan2(0, c) = 0 for c >= 0 (M4's build), and pow, powr, pown, rootn and
     compound wherever the value is rational (M3's build: a perfect power,
     `constants.power_fold`, the reader computing its own by bisection) -
     and otherwise mpmath's value
     at 1,024 bits, the argument (atan2's two) rounded to nearest at 1,024
     bits first; asin and acos are undefined outside [-1, 1]; expm1(a)
     is exp(a) - 1 and log1p(a) is log(1 + a) of the same fixed exp and
     log, so that expm1's tangent rule, (1 + r)·da, evaluates to exp's own
     derivative. A logarithm at its pole or below its domain is undefined
     there, as a division by zero is, and so is a value past 2^±1048576;
     sin, cos and tan are defined for every argument, whatever its size
     (mpmath reduces it itself: 0.12 s at 2^1,000,000 + 1, measured). The
     gate holds the two evaluations one function, and each within
     2^-1000 of the function, relatively (of the function of the
     argument rounded to nearest at 1,024 bits, which is the convention).
3. **What the intention-out says besides its code is read back and held
   to the graph and to the test's own arithmetic and tables.** Every
   line of both forms is read, in order, and a line the reader does not
   expect fails. The test's tables are
   its own: IEEE 754-2019's names for the attributes and the formats,
   each integrator's name, Unicode's own Greek letters.
   - The canonical form's comments: the system's name; the sha256
     line, against the test's own sha256 of the graph's bytes; the
     attribute and the format each time they are named; the operation
     counts; each constant's spelling (an h-multiple read with h as 1
     is its factor, and its value that factor times the graph's h), its
     exact value, its encoding in hex and as a hexadecimal significand,
     its flags and its relative error, and its one rounding; the
     h-scaled list, each item's factor in the table's order; each
     param's and each lane param's default the same way, or a lane
     param's "no default"; and no comment on any other line. The fixed
     sentences are held word for word. The code between them is held
     by the first check.
   - The mathematical form's lines: its title, and its header's format
     and attribute; the fixed sentences, word for word; each param's
     and lane param's name and printed default, or a lane param's
     name alone; each let's name, in the graph's order; each state
     component's name wherever it is printed (the equations, Y, Q and
     P, a map's lines); the integrator's name; h's value. Each name is
     held against Unicode's own Greek letters. The expressions are the
     second check's, which holds them at the points it samples, so only
     at points that take them: a select's arm, the operand a min or max
     discards, a comparison's threshold or its strictness (`<` against
     `<=`), an absolute value where the sampled operand is already
     non-negative. Exact arithmetic cannot tell minNum from min, or
     maxNum from max, where no NaN is sampled, so a name swapped between
     them goes unseen.
   - Each integrator's scheme lines are held word for word, against the
     test's own copy of each scheme, as the titles are; the second check
     evaluates them too. So a printed stage that no output reads is
     caught: verifier-VL1 printed an unused fifth rk4 stage,
     `k5 = f(Y + h·k4)`, and every check passed until L3 held the
     schemes word for word (2026-10-01). The gate plants that stage.
   - A system with tangent vectors prints more, each line read the same
     way, and is held by a fourth check besides ("The variational
     equations, What the gate holds").
   - The check is held itself: a test plants a wrong sha256 digit,
     attribute, format, title, h-scaled list, lane default and its
     encoding, a comment on an equation, a lane param's and a let's
     glyph, the integrator's name and an unused fifth rk4 stage, and
     each must be caught. Before
     2026-10-01 the check held params' defaults and names and the
     state's names only, and VL1's map, its lane param `rho = 1/3`
     printed as `ρ = 2/3`, passed (verifier-VL1). Of 32 such plants,
     one printed thing each, 29 passed on every system they changed,
     and none passes on any now (measured on the six references, the
     five written systems and the sixty random ones).

### Lorenz-63, as the renderers write it

The canonical form:

```
; lorenz63 - the canonical form, regenerated from the step graph
; sha256 e3153e4d526117574089681d5539012b16fc7d493015315656ceda6c5e93e80c
;
; Read back, this text gives the same step graph, byte for byte. Every
; operation is written once, in the order it is performed; each one
; that rounds rounds once, under rne (roundTiesToEven), in binary64.
;
; operations: the equations 8 (2 fma, 2 sub, 2 mul, 2 neg);
;             a step 53 (26 fma, 3 add, 8 sub, 8 mul, 8 neg)
;
; constants, exact value -> binary64 under rne:
;   h    0.01   0x3f847ae147ae147b  0x1.47ae147ae147bp-7   inexact, relative error +2.0817e-17
;   h/2  0.005  0x3f747ae147ae147b  0x1.47ae147ae147bp-8   inexact, relative error +2.0817e-17
;   h/6  1/600  0x3f5b4e81b4e81b4f  0x1.b4e81b4e81b4fp-10  inexact, relative error +6.4185e-17
;   2    2      0x4000000000000000  0x1p+1                 exact
; h-scaled, halved by a step-halving bank: h, h/2, h/6

system lorenz63
format fp64
round  rne
state  x, y, z
param  sigma = 10   ; 0x4024000000000000  0x1.4p+3  exact
param  rho = 28     ; 0x403c000000000000  0x1.cp+4  exact
param  beta = 8/3   ; 0x4005555555555555  0x1.5555555555555p+1  inexact, relative error -5.5511e-17

d/dt x = sigma * (y - x)
d/dt y = fma(x, rho - z, -y)
d/dt z = fma(x, y, -(beta * z))

step rk4, h = 0.01
expansion
  let k1.x = sigma * (y - x)
  let k1.y = fma(x, rho - z, -y)
  let k1.z = fma(x, y, -(beta * z))
  let Y2.x = fma(h/2, k1.x, x)
  let Y2.y = fma(h/2, k1.y, y)
  let Y2.z = fma(h/2, k1.z, z)
  let k2.x = sigma * (Y2.y - Y2.x)
  let k2.y = fma(Y2.x, rho - Y2.z, -Y2.y)
  let k2.z = fma(Y2.x, Y2.y, -(beta * Y2.z))
  let Y3.x = fma(h/2, k2.x, x)
  let Y3.y = fma(h/2, k2.y, y)
  let Y3.z = fma(h/2, k2.z, z)
  let k3.x = sigma * (Y3.y - Y3.x)
  let k3.y = fma(Y3.x, rho - Y3.z, -Y3.y)
  let k3.z = fma(Y3.x, Y3.y, -(beta * Y3.z))
  let Y4.x = fma(h, k3.x, x)
  let Y4.y = fma(h, k3.y, y)
  let Y4.z = fma(h, k3.z, z)
  let k4.x = sigma * (Y4.y - Y4.x)
  let k4.y = fma(Y4.x, rho - Y4.z, -Y4.y)
  let k4.z = fma(Y4.x, Y4.y, -(beta * Y4.z))
  let S2.x = fma(2, k2.x, k1.x)
  let S2.y = fma(2, k2.y, k1.y)
  let S2.z = fma(2, k2.z, k1.z)
  let S3.x = fma(2, k3.x, S2.x)
  let S3.y = fma(2, k3.y, S2.y)
  let S3.z = fma(2, k3.z, S2.z)
  let S4.x = S3.x + k4.x
  let S4.y = S3.y + k4.y
  let S4.z = S3.z + k4.z
  next x = fma(h/6, S4.x, x)
  next y = fma(h/6, S4.y, y)
  next z = fma(h/6, S4.z, z)
end
```

The mathematical form:

```
lorenz63 - the mathematical form, regenerated from the step graph
binary64 (fp64), roundTiesToEven

Each operation here is exact. The program performs the same
operations, each rounded once, in the order the canonical form
writes them.

parameters, the run's (defaults)
  σ = 10
  ρ = 28
  β = 8/3

the equations
  dx/dt = σ·(y − x)
  dy/dt = x·(ρ − z) − y
  dz/dt = x·y − β·z

one step: the classical Runge-Kutta method (rk4), with f the right-hand sides above
  h = 0.01
  Y = (x, y, z)
  k1 = f(Y)
  k2 = f(Y + (h/2)·k1)
  k3 = f(Y + (h/2)·k2)
  k4 = f(Y + h·k3)
  Y ↦ Y + (h/6)·(k1 + 2·k2 + 2·k3 + k4)
```

The gate holds both blocks to the renderers' output.

## The variational equations

A system may ask for its **variational equations**: the derivative of
its step along one or more **tangent vectors**, each a vector over the
whole state, stepped beside the state by the same program. They are
what a largest Lyapunov exponent, a sensitivity to initial conditions or
a linear stability analysis reads. What is differentiated is the step
itself, node by node, so a map has them as a flow does, and every
rounding of the tangent is fixed by rules written in the language.
`python/cft_golden/lang/tangent.py` is the derivation; the rest of this
definition carries it (the checker, the step graph, the interpreter, the
intention-out); the compiler compiles it (`python/cftc`), and the
`tangent` stage holds the compiled images to it (docs/VERIFICATION.md).

### Asking for them

`programs/systems/lorenz63-rk4-tangent-fp64.cftl`:

```
system lorenz63
format fp64
round  rne
state  x, y, z
tangent v
param  sigma = 10, rho = 28, beta = 8/3
d/dt x = sigma * (y - x)
d/dt y = fma(x, rho - z, -y)
d/dt z = fma(x, y, -(beta * z))
step   rk4, h = 1/100
```

- `tangent NAME {, NAME}` declares tangent vectors, one a name, in
  order; another `tangent` line adds more, as `state` does.
- A vector's components are `<vector>.<component>`: `v.x`, `v.x[3]` -
  the language's way to name a vector's component, as `k1.x` names one
  of a stage.
- A vector's name is a plain name. It is refused `duplicate-name` when
  it names anything else, `syntax` when dotted, and `reserved-name` when
  reserved or a label prefix of an expanded step (k1 to k4, Y2 to Y4, S2
  to S4, Q1, P1, and the call prefixes f1, v1, v2, a1): a vector named
  Y2 would make `Y2.x` both rk4's stage and a tangent.
- Nothing else is written: the tangent equations are derived. A source
  may write them out too, and they are then held to the derivation
  ("Writing them out"). Lorenz-96, its tangent equation written out:

```
system lorenz96
format fp64
round  rne
state  x[40] cyclic
tangent v
param  F = 8
d/dt x[i] = fma(x[i+1] - x[i-2], x[i-1], F - x[i])
d/dt v.x[i] = fma(v.x[i+1] - v.x[i-2], x[i-1], fma(x[i+1] - x[i-2], v.x[i-1], -v.x[i]))
step   rk4, h = 1/100
```

**A run's tangents** are given per lane, like the state: lang.run takes
`tangents=`, one list a lane holding one list a vector of the state's
n encodings in its flat order. A compiled image's lane block is the
state, then each vector's components in declaration order, then the
lane params: `[state | v | w | lane params]`, n(1 + T) + n_lane values
(`lane-capacity` holds them to 32,768).

### What is differentiated: the step

The tangent of a system is the derivative of its **step**: each node of
the step graph differentiated by its operation's rule (below), along a
tangent vector, at the values the step computes. It is the step map's
own tangent-linear model, and that is a choice between two
constructions:
- (A) differentiate the right-hand side f into the tangent field
  Df(y)·v, and apply the same integrator to the extended system (y, v);
- (B) differentiate the step the integrator makes, node by node.

**In exact arithmetic they agree.** An explicit Runge-Kutta step is
y1 = y0 + h Σ b_i k_i with k_i = f(Y_i) and Y_i = y0 + h Σ a_ij k_j; its
derivative along v is v1 = v + h Σ b_i δk_i with δk_i = Df(Y_i)·V_i and
V_i = v + h Σ a_ij δk_j - the same method on the extended system, with
the same coefficients and stages. euler is its one-stage case.
stormer-verlet's derivative is stormer-verlet on the extended system
with positions (Q, δQ) and momenta (P, δP), which stays separable,
since Dv(P)·δP reads momenta only and Da(Q)·δQ positions only. The
rounded constants (RN(h/2), RN(h/6), 2) are coefficients, the same in
both. The gate holds A and B equal, exactly, at sampled points.

**In floating point they agree node for node** wherever no tangent of
the right-hand side is identically zero: the rules give each template
operation the template's own form on the tangent (`fma(h/2, v.k1.x,
v.x)`, `fma(2, v.k2.x, v.k1.x)`), and A, as the checker expands it from
a source written with the tangent as more state, equals B node for node
after sharing (the gate holds it). They part where a component is
identically zero - a right-hand side that reads no state, such as
`d/dt t = 1`, the language's way to carry time ("Time"). There A
computes `fma(h/2, 0, v.t)`, one rounding of an exact value, which
turns -0 into +0 and a signalling NaN into the canonical NaN. B leaves
the term out: `next v.t = v.t`.

**The language's is B.**
- It is the only construction a map has: a map's step is its equations.
- It is local: one rule an operation, so the tangent's rounding order is
  fixed by the step graph's order, the rules' written forms and the
  canonical walk; no template needs a tangent version, and a later one
  gets its tangent from the rules.
- It is the derivative of what the program computes, which is what a
  Lyapunov exponent of the system the tile runs reads.
- It never rounds an exact zero.
- For v1's three templates it is A, node for node, wherever A rounds no
  zero, so the mathematical form may print the textbook scheme (the
  same method on δY), and its exact check holds it.

### The rules

`a`, `b`, `c` are an operation's operands, `da`, `db`, `dc` their
tangents and `r` its own result. A tangent is **identically zero** when
its value reads no state component - a constant, h, a param, a lane
param - or reads one only through a comparison, a select's condition or
copysign's sign operand, whose tangents no rule reads.
An identically-zero tangent is never an operand: each term it would
make is left out, exactly, and where a select needs an arm it is the
constant 0. Each rule is an expression in the language, so its
roundings are fixed like any other's; every point where an operation is
not differentiable is given its fixed value in the last column.

| operation | its tangent | where a tangent is zero | where it is not differentiable |
|---|---|---|---|
| `a + b` | `da + db` | the other's tangent, as it is | - |
| `a - b` | `da - db` | `da`; or `-db` | - |
| `-a` | `-da` | zero | - |
| `a * b` | `fma(da, b, a * db)` | `da * b`; or `a * db` | - |
| `fma(a, b, c)` | `fma(da, b, fma(a, db, dc))` | each zero term left out: `fma(da, b, dc)`, `fma(a, db, dc)`, `fma(da, b, a * db)`, `da * b`, `a * db`, or `dc` | - |
| `a / b` | `fma(-r, db, da) / b` | `da / b`; or `(-r) * db / b` | at b = ±0 the quotient has no derivative: the rule's own operations give what IEEE 754 gives there, an infinity or a NaN |
| `sqrt(a)` | `da / (2 * r)` | zero | at a = ±0, da / ±0: an infinity with divideByZero, or a NaN with invalid where da is ±0 too; below zero r is a NaN, and so is the tangent |
| `abs(a)` | `copysign(1, a) * da` | zero | at a = +0, da; at a = -0, -da: the side the zero's sign bit names; at a NaN, its sign bit decides |
| `copysign(a, b)` | `copysign(1, b) * (copysign(1, a) * da)` | zero when da is | at a = ±0 as abs; at b = ±0 the jump in b is not differentiated: db is never read |
| `min(a, b)`, `max`, `minnum`, `maxnum` | `select(r == a, da, db)` | `0` for the zero side | at a tie, ±0 included, r == a: the first operand's tangent; where the result is a NaN, r == a is false: the second's |
| `a < b`, `<=`, `>`, `>=`, `==` | zero | | the jump at a = b is not differentiated |
| `select(c, a, b)` | `select(c, da, db)` | `0` for the zero side | the jump at c = 0 is not differentiated: c's tangent is never read |
| `exp(a)` | `r * da` | zero | - |
| `expm1(a)` | `(1 + r) * da` | zero | - |
| `exp2(a)` | `(L * r) * da` | zero | - |
| `log(a)` | `select(r == r, da / a, r)` | zero | at a = ±0, da / ±0: an infinity with divideByZero, or a NaN with invalid where da is ±0 too, the quotient's convention; below zero r is a NaN, and so is the tangent |
| `log2(a)` | `select(r == r, da / (L * a), r)` | zero | as log |
| `log1p(a)` | `select(r == r, da / (1 + a), r)` | zero | at a = -1 as log at 0; below -1 as log below 0 |
| `sin(a)` | `cos(a) * da` | zero | - (at ±infinity cos(a) is a NaN, as the primal is) |
| `cos(a)` | `(-sin(a)) * da` | zero | - (at ±infinity sin(a) is a NaN, as the primal is) |
| `tan(a)` | `fma(r, r, 1) * da` | zero | - (no representable argument is a pole) |
| `atan(a)` | `da / fma(a, a, 1)` | zero | - (at ±infinity the denominator is an infinity and the tangent a zero) |
| `asin(a)` | `da / sqrt(fma(-a, a, 1))` | zero | at a = ±1 the denominator is the root of an exact zero, +0 (-0 under rdn: IEEE 754 6.3's exact zero sum), and the tangent is an infinity with divideByZero, +inf for da > 0 (-inf under rdn); past ±1, and at ±infinity, r and the tangent are NaNs |
| `acos(a)` | `da / (-sqrt(fma(-a, a, 1)))` | zero | as asin, the infinity's sign the other way: -inf for da > 0 at a = ±1 (+inf under rdn) |
| `atan2(a, b)` | `fma(b, da, -(a * db)) / fma(b, b, a * a)` | `b * da / fma(b, b, a * a)` where db is zero; `(-(a * db)) / fma(b, b, a * a)` where da is | at the origin (a, b = ±0) the numerator and the denominator are zeros and the tangent is the NaN with invalid, in each of the three cases; at an infinite operand the rule's own operations give what IEEE 754 gives there, an infinity over an infinity being a NaN with invalid |
| `pow(a, b)` | `(b * pow(a, b - 1)) * da + select(a == 0, 0, pow(a, b) * log(a)) * db` | the first term alone where db is zero (b a constant: `(K * pow(a, K - 1)) * da`, K - 1 folded); the second alone where da is zero | at a = 0, MEASURED with da = 3 and db = 5 at the four formats under the five attributes (this is not every argument): b = 2 the tangent is +0, b = 1 it is da, b = 1/2 it is +inf, b = -1 it is -inf, and b = 0 it is the NaN (0 times pow(0, -1) = +inf), the rule's one NaN where a derivative exists (the constant 1's is 0); the db term is +0 at a = 0 for every b, and the discarded arm still raises its flags (log(0) is divideByZero, 0 times -inf invalid) |
| `powr(a, b)` | the same with `powr` | the same | as pow, but powr(0, 1 - 1) = powr(0, 0) is a NaN: at a = 0 and b = 1 the tangent is the NaN (pow's is da) |
| `pown(a, n)` | `(n * pown(a, n - 1)) * da`, n - 1 an exact integer constant | no tangent where n = 0 (identically zero); n = -2^63: `integer-operand` (n - 1 leaves int64, the primal stands) | at a = 0, MEASURED the same way: n = 1 the tangent is da, n = 2 it is +0, n = -1 it is -inf with divideByZero |
| `rootn(a, n)` | `(pown(rootn(a, n), 1 - n) * da) / n` | n = -2^63 and -2^63 + 1: `integer-operand` (1 - n leaves int64) | at a = 0, n = 3 the tangent is +inf with divideByZero, n = 1 it is da |
| `compound(a, n)` | `(n * compound(a, n - 1)) * da` | no tangent where n = 0; n = -2^63: `integer-operand` | at a = -1: n = 2 the tangent is +0, n = 1 it is da, n = -1 it is -inf with divideByZero |
| a constant, h, a param, a lane param | zero | | |
| a state component x | the tangent input `v.x` | | |

**pow, powr, pown, rootn and compound** (M3's build, 2026-11-24; the
design is docs/studies/M3-pow.md, section 7, which Logan approved as
recommended on 2026-11-19, answer 9). Each rule makes routine nodes of its
own that the primal need not hold, as sin's `cos(a)` is: `pow(a, b - 1)`
and `log(a)` in pow's and powr's, `pown(a, n - 1)` in pown's,
`pown(rootn(a, n), 1 - n)` in rootn's (the rootn node is read by name or
written again) and `compound(a, n - 1)` in compound's; n - 1 and 1 - n are
exact integer constants, and a rule that needs one outside int64 is refused
`integer-operand` by the derivation, the primal standing (tested at n = -2^63
and, for rootn, 1 - 2^63). **The log is never folded:** `log(a)` in pow's
and powr's rules is a node even where a is a constant, because the
logarithm of a constant other than 1 is irrational and the language refuses
to fold it (`irrational-constant`): without this, `pow(2, x)` could not have
a tangent, a refusal of an ordinary program. So the tangent of `pow(2, x)`
holds `log` of the const 2, run at run time, and so does `pow(1, x)`'s of
the const 1 (the rule's one shape, not folded to 0 either); the canonical
form writes it as the call `log(2)`, which the tangent equations read back
as the same node (a written tangent equation's `log` of a constant is a
node; a primal `log(2)` is `irrational-constant` still), so the derived
graph reads back byte for byte (python/tests/test_lang_pow.py).
- **pow, powr:** `(b * pow(a, b - 1)) * da + select(a == 0, 0, pow(a, b) *
  log(a)) * db`: the first term rounds b - 1, the routine, two products
  (b * pow first, then the tangent), the second rounds the routine, the
  log, a product, and a product with db, and the sum rounds once. A term of
  an identically-zero tangent is left out. The select is the form that
  keeps the NaN of 0 times log(0) out of the db term at a = 0; without it
  (`pow(a, b) * log(a) * db`) the term at a = 0 is the NaN where the
  select's is +0, and the first term is as above (MEASURED, leg M's
  specials). For a < 0 with an integer b, log(a) is a NaN: pow of a
  negative base has no derivative in b.
- **Grouped otherwise,** each rule's other rounding is another rule. MEASURED
  by programs/tangent_check.py's leg M, over 12 lanes a cell at fp32, fp64
  and fp256 under each attribute (pow and powr's three cases, n in 2, 3,
  -2), each rule's second form differs from its first in bits under rne,
  rtz, rdn, rup and rmm alike, so none is a form the attribute hides:
  `b * (pow(a, b - 1) * da)` for pow's and powr's first term, `n * (pown(a,
  n - 1) * da)` for pown's, `pown(r, 1 - n) * (da / n)` for rootn's and the
  same as pown's for compound's. The exact checks (the dual numbers and the
  central difference) are green on every one: the forms are equal in
  rationals and differ in their roundings.

**atan, asin, acos and atan2** (M4's build, 2026-11-11; the design is
docs/studies/M4-invtrig.md, section 7, which Logan approved as recommended
on 2026-10-23, answer 10). Each rule is a division of da (or of a numerator
that reads the tangents) by a denominator that reads no tangent, so each
rule costs a vector one run-time division, the denominator shared across
vectors, and no rule writes a routine node of its own. A compiled image
can still hold copies of the four's primal calls in its tangent step,
where a rule reads a call a second time: "atan, asin, acos and atan2 in
the compiler", under "The operations" above, says when, and what the
copies cost.
- **atan:** `da / fma(a, a, 1)`. The denominator is 1 + a·a, one fma
  rounding, primal-only; then the division: two roundings.
- **asin:** `da / sqrt(fma(-a, a, 1))`. 1 - a·a is one fma (the negation of
  a exact, inside the fma), then a square root, then the division: three
  roundings. `(1 - a) * (1 + a)` for the fma is the same value in
  rationals and another rounding, differing from the table's on some
  lanes under every attribute (measured, test_lang_invtrig.py, over its
  40 seeded lanes at each of fp32, fp64, fp128 and fp256).
- **acos:** `da / (-sqrt(fma(-a, a, 1)))`. The negation is exact and sits
  inside the denominator, shared across vectors. The form matters:
  `-(da / sqrt(fma(-a, a, 1)))` rounds the quotient before it negates. On
  a finite result the two are the same bits under rne, rtz and rmm and
  differ under rdn and rup; at a NaN the second form's sign bit is the
  negation's, under every attribute (measured at fp32, fp64, fp128 and
  fp256: test_lang_invtrig.py, over its 40 seeded lanes a format).
- **atan2(a, b):** the angle of the point (b, a), its tangent (b·da -
  a·db) / (b² + a²). With both tangents nonzero, `fma(b, da, -(a * db)) /
  fma(b, b, a * a)`: the product a·db rounds once, the negation is exact,
  the fma rounds once, the division once; the denominator fma(b, b, a * a)
  (two roundings) is primal-only and shared. With db identically zero,
  `b * da / fma(b, b, a * a)`; with da identically zero, `(-(a * db)) /
  fma(b, b, a * a)`, the negation exact and outside the product. Where
  both are zero there is no tangent, as for every rule. `(-a) * db` for
  `-(a * db)` is a rounding of its own: the same bits on finite results
  under rne, rtz and rmm, different under rdn and rup (measured, the
  case with both tangents nonzero, test_lang_invtrig.py); at a NaN the
  two products differ in the NaN's sign bit, but the fma or the division
  that follows gives the same NaN either way, so a NaN lane does not tell
  them apart.
- **Where it is not differentiable.** asin and acos at a = ±1: the
  denominator is the square root of an exact zero, +0 (-0 under rdn), so
  the tangent is an infinity with divideByZero, not a NaN; past ±1 they
  are NaNs, as the primal is. atan2 at the origin: 0/0, the NaN with
  invalid. atan at ±infinity: da over an infinity, a zero. Each is
  asserted by python/tests/test_lang_invtrig.py at the four formats under
  the five attributes.
- **What the gate holds.** The rule table is held to the code, each rule
  rendered on a one-operation system (atan2's three cases among them); the
  derivative by exact dual numbers (the `tangent` stage's leg D) and by a
  central difference in high precision (its leg M): at 2^-256 within 2^-300
  for atan and atan2, and at 2^-64 within 2^-100, on arguments at most
  7/8, for asin and acos, whose rules hold a square root that the exact
  evaluation rounds down to 2^-256 (a difference at 2^-256 would measure
  that rounding); each rule's rounding bit for bit at every format and
  attribute; the specials. The compiled forms are not this paragraph's.

**Where a rule follows a published convention.**
- A product's tangent is a sum of two products, and IEEE 754-2019's
  fusedMultiplyAdd (5.4.1) rounds one of them with the sum: two
  roundings, the fewest such a sum takes.
- abs and copysign read the derivative's sign from the sign bit, as IEEE
  754-2019 reads a sign: copySign (5.5.1) takes it, and isSignMinus
  (5.7.2) counts -0 and a NaN with its sign bit set as negative. So at a
  zero the tangent is the one-sided derivative on the side the zero's
  sign names. For every tangent that is not a NaN, `copysign(1, a) * da`
  is RISC-V's FSGNJX(da, a), the F extension's sign-injection XOR (da
  with its sign bit XORed with a's, the instruction fabs is written
  with): a product by ±1 is exact and raises nothing at any format,
  subnormals included (measured at fp32, fp64 and fp256). A signalling
  NaN tangent raises invalid and gives the canonical NaN, where FSGNJX
  would keep its payload.
- min, max, minNum and maxNum are IEEE 754-2019's 9.6 operations, which
  each choose an operand; the tangent is the chosen one's, read as the
  operand the result equals, so a minNum that returns its number takes
  the number's tangent. The compare raises invalid only on a signalling
  NaN, as the primal's own operation already did. Where the operands
  tie the language takes the first operand's tangent; that is its own
  convention, no published one.
- At the quotient's and the root's singular points the tangent is what
  IEEE 754-2019's own operations give: a division by zero is an infinity
  with divideByZero, or a NaN with invalid (7.2, 7.3), and the root of a
  negative number a NaN with invalid. A logarithm's pole is the same
  division by zero; below its domain the logarithm is a NaN, and so is
  its tangent, as the root's is.
- No standard fixes a derivative's rounding; the rest are the
  language's.

**The product.** `fma(da, b, a * db)` takes two roundings: its error is
at most u|a·db| + u|d(ab)| + O(u²), against u(|da·b| + |a·db|) +
u|d(ab)| for the three of `da*b + a*db`. It reads the primal's operands
a and b, already computed, and never the primal's own product, so
Lorenz-63's image computes 53 + 61 = 114 operations a step: the
tangent's own, and nothing of the step twice. It is **not symmetric**:
`a * b` and `b * a` have the same primal and tangents rounded
differently, each fixed by the order written. The compiler may commute
the primal's multiplicands, and that never reaches the tangent, which is
derived from the graph as written.

**The quotient and the root** (L4, 2026-10-02). Each rule reads r, the
operation's own result, as the min family's rule does - by name where it
has one, written again where it has none.
- The quotient's tangent is (da - r·db)/b. Reading r spares the form
  (da·b - a·db)/b², whose b² overflows and underflows sooner and rounds
  more. da - r·db is a sum with one product, so one fma rounds it, as the
  product's tangent rounds its sum with one of its products; then one
  division: two roundings. The fma's -r negates a primal value, exactly,
  and the compiler shares it across tangent vectors, as it shares the
  min family's primal-only compare; a negated db would be one a vector.
  Where db is identically zero - b a constant, a param or a lane param -
  the tangent is `da / b`, one rounding, the same correctly rounded
  division the operation is; where da is, the fma loses its zero addend,
  as fma's own rule does, and the tangent is `(-r) * db / b`.
- The root's tangent is da/(2·r), the textbook's da/(2√a). The doubling
  is exact and raises nothing under every attribute - r is never
  subnormal unless it is zero, and 2·r never overflows (measured at every
  format) - so the rule rounds once, at its division. `r + r` gives the
  same bits; `2 * r` is the textbook's form.
- **What a tangent costs.** Each division or root of the step whose
  tangent the step's tangent reads - not zero, and reaching an output
  through operands the rules differentiate - costs each tangent vector
  one run-time division (by b, or by 2·r) and no root; any other costs a
  vector nothing. The quotient or root written again where it has no
  name is the primal's own operation on the same values, which the
  compiler shares. So nothing is paid for one whose tangent is
  identically zero (the rules, above) - one that reads no state, as a
  quotient of params or the root of a param, or reads it only through a
  comparison, a select's condition or copysign's sign, as
  `select(x < 0, p, q) / p`, `sqrt(select(x < 0, p, q))` or
  `copysign(p, x) / q` - nor for one whose tangent is not zero but which
  reaches the outputs only through those operands, as the quotient in
  `select(x / y < 1, x, y)`, `x + (x / y < 1)` or `copysign(x, x / y)`,
  whose tangent the derivation never forms (it forms a node's tangent
  only where an output's tangent reads it). With params p and q,
  `next x = x * (p / q)` and `next y = y / p + sqrt(q)` perform three
  divisions and roots a step, and each vector adds one, `y / p`'s. So T
  vectors add T divisions for every division or root of the step whose
  tangent the step's tangent reads - rk4 with one such division in its
  right-hand side performs four a step, and each vector adds four. The
  compiler carries a division as an inlined routine (parcel C4) of 177
  to 191 instructions by format and attribute, 186 at fp64 under rne, so
  there each vector adds about 720 instructions a step: rk4 with
  `x / fma(x, x, 1)` takes 768 instructions a step, and 1,489 with one
  vector (measured, C4).

**The math library's six** (M1's build, item 3, 2026-10-15; the design is
docs/studies/M1-exp-log.md, section 7, with Logan's answers to its
questions 6 and 7 and two decisions of the lead's). Each rule reads r,
the function's own result, as the quotient's does, by name where it has
one and written again where it has none, and L, ln 2 rounded once at the
program's format under its attribute: transcend.log of 2, a constant like
any other, its exact value the rational the rounded encoding is (Logan's
answer to question 6: "the exact ln 2, rounded once at the program's
format under its attribute"; no new name, so the step stays minor). The
checker computes L by an integer series, so that checking a source never
needs mpmath, and the gate holds it equal to transcend.log of 2 at every
format and attribute; the canonical form writes it like any constant - a
hexadecimal significand at fp64, fp128 and fp256 (`0x1.62e42fefa39efp-1`
at fp64 under rne), a decimal at fp32 - which reads back to itself, and
it joins the const table only where exp2's or log2's rule reads it.
- **exp:** `r * da`, the textbook's e^a·da with r = e^a: one rounding,
  the product.
- **expm1:** `(1 + r) * da`, two roundings: 1 + r, the textbook's e^a =
  1 + expm1(a), is primal-only, shared across vectors, and then one
  product a vector. The study proposed `fma(r, da, da)`, (1 + r)·da in
  one rounding, which reads da twice; the step graph gives an unlabelled
  node one use (`graph.canonical`; the canonical form writes such a node
  where it is used, so a second use would read back as a second node),
  and writing da again where it has no name would double the tangent at
  each nested expm1, 2^k nodes at k levels. So the lead decided `(1 + r) *
  da` (2026-10-15), not the fma where da has a name: a let must never
  change the bits. Its error is dominated by r's own rounding where a is
  very negative and r near -1, as the fma's would be.
- **exp2:** `(L * r) * da`, two roundings: L·r is primal-only, shared,
  then one product a vector.
- **log:** `select(r == r, da / a, r)`: one rounding, the division, the
  same correctly rounded division as the operation `/` - and where log is
  a NaN, below zero, `r == r` is false and the tangent is r, the NaN, as
  the root's is (Logan's answer to question 7, the select form; `da / a`
  alone would give a finite tangent there, the derivative of log|a|). The
  compare is primal-only and shared; the select is one a vector beside the
  division.
- **log2:** `select(r == r, da / (L * a), r)`, two roundings: L·a is
  primal-only, shared, then the division.
- **log1p:** `select(r == r, da / (1 + a), r)`, two roundings: 1 + a is
  primal-only, shared, and rounded - the textbook's form, so the rule is
  the derivative of what the program computes, as L3 asks. log2 and log1p
  take the select form too, so that each is a NaN below its domain "as
  log" (question 7's own text names log1p below -1; the lead's decision,
  2026-10-15).
- **What a tangent costs.** Each call of the six whose tangent the step's
  tangent reads costs each vector one product (exp, expm1, exp2) or one
  division and its select (the logarithms); its primal-only values, the
  copies of r and the compare are shared (the gate holds each rule's
  count after sharing, and leaves the sharing itself to the compiler).
  The compiler shares them (M1's build, item 4): with two vectors each
  primal-only value - 1 + r, L·r, r == r, L·a, 1 + a - is one node of
  the lowered step and one instruction of the image a call, and the
  routine itself runs once a call, its result read by the primal and
  every vector (python/tests/test_cftc.py). A logarithm's division is a
  division routine a vector a call, as the study counted (section 7:
  about 190 instructions).

**sin, cos and tan** (M2's build, 2026-11-02; the design is
docs/studies/M2-trig.md, section 7, which Logan approved as recommended on
2026-10-14, answer 10). Each rule is a factor that reads no tangent, then
one product with da, so each call costs a vector one product and the
factor is shared across vectors.
- **sin:** `cos(a) * da`. cos(a) is its own correctly rounded routine, a
  node of the tangent that the primal need not hold - written again where
  a has no name - and then one product: two roundings, the first the
  routine's.
- **cos:** `(-sin(a)) * da`. sin(a) is written again, its negation exact
  and primal-only, shared across vectors as the quotient's -r is, and one
  product a vector. Unary minus binds tighter than `*` ("Expressions and
  operations"), so `-sin(a) * da` reads the same; the canonical form
  writes the brackets. The form matters: `-(sin(a) * da)` rounds the
  product before it negates. On a finite result the two forms are the
  same bits under rne, rtz and rmm and differ under rdn and rup, where
  rounding down of the negated product is rounding up of the product; at
  a NaN they differ in the NaN's sign bit under every attribute, the
  first form's being the canonical positive NaN (measured at fp32, fp64,
  fp128 and fp256: test_lang_trig.py). The study (section 7) said they
  differ "under rdn and rup", which holds for finite results only.
- **tan:** `fma(r, r, 1) * da`. 1 + r·r, the textbook's 1 + tan² = sec²,
  is one fma rounding, primal-only and shared; then one product a vector:
  two roundings. `da / cos(a)^2` would spend a division routine a vector
  (the study counted 177 to 191 instructions for C4's), and `fma(r, r *
  da, da)` rounds twice a vector with nothing shared and reads da twice,
  which the step graph forbids of an unnamed node (as for expm1 above).
- **Where a tangent is zero** the term is left out, as for every rule.
  **Where it is not differentiable:** nowhere - at +-infinity cos(a) and
  sin(a) are NaNs and so is the tangent, as the primal is, and no
  representable argument is a pole of tan.
- **Reading r.** tan's rule reads r twice and sin's and cos's read a, so
  an unnamed chain writes its operands again: 99 nested calls make 5,049
  nodes of tangent for sin, 5,148 for cos and 10,098 for tan, against
  198, 297 and 198 named by lets, and 100 nested cos or tan are refused
  `too-deep` (MEASURED, python/tests/test_lang_trig.py).
- **What the gate holds.** The rule table is held to the code, each rule
  rendered on a one-operation system; the derivative by exact dual
  numbers (the `tangent` stage's leg D) and by a central difference at
  2^-256 of 1,024-bit values (its leg M); each rule's rounding bit for
  bit at every format and attribute, so that a rule rounded otherwise is
  red there - tan's `fma(r, r * da, da)` under every attribute, cos's
  `-(sin(a) * da)` at finite lanes under rdn and rup only and at a NaN
  lane under all five. The compiled forms are not this paragraph's.

**Reading a primal value.** A rule reads a primal value by name where it
has one - a state component, a param, a lane param, a constant, a let, a
label of the expanded step - and otherwise **writes it again**:
Lorenz-63's `rho - z` in `fma(v.x, rho - z, fma(x, -v.z, -v.y))`. A
value written again is an operation of the tangent, performed again: the
same operation on the same values, so the same bits and the same flags
(FLAGS is an OR). The compiler shares it with the primal's own, as it
shares any repeated subexpression. So the canonical form's promise holds
of the tangent too: every operation written is performed, once, in the
order written.

**Roundings, every operand's tangent nonzero** (the primal's in
brackets): `+` and `-` 1 [1]; unary minus none [none]; `*` 2 [1]; fma 2
[1]; `/` 2 [1], the fused numerator and the division; sqrt 1 [1], the
division, its doubling exact; abs one exact product by ±1 [none];
copysign two [none]; the min family and select none, a quiet compare and
a select [none]; exp 1 [1]; expm1, exp2, log2 and log1p 2 [1], a
primal-only value and the product or division; log 1 [1], the division;
sin, cos and tan 2 [1], a primal-only factor (the routine's cos(a) or
sin(a), negated exactly, or fma(r, r, 1)) and the product; atan 2 [1], the
primal-only fma and the division; asin and acos 3 [1], the fma, the square
root and the division, the negations exact; atan2 5 [1], the products a·a
and a·db, the two fmas and the division.

**Nothing is refused for not being differentiable.** Every operation is
differentiable almost everywhere, and each point where one is not has
the value the table fixes; refusing abs, min or select would refuse
working systems. A run could not refuse one either: there is no branch,
and what a run reports is which flags were raised, never a refusal. The
language's FLAGS is the run's OR, over every lane; revision 8's per-lane
flags (docs/SEQUENCER.md, R23), which a run on the machine may ask for,
split that OR by lane and add no verdict of their own.

### Writing them out

The canonical form writes every vector's tangent as code, and a source
may write any of it, to pin it as an expansion block pins a template:
- a flow's tangent equations, `d/dt v.x = ...`, with their lets,
  `let v.r = ...` (the tangent of the let r); a map's, `next v.x = ...`;
- in an expansion block, the tangent's lines: `let v.k1.x = ...` and
  `next v.x = ...`, after the step's own.

What is written is evaluated in that vector's own context - its
components are the tangent inputs, a name of the state or a let is the
primal's value, a primal expression written out is written again - and
held to the derivation byte for byte. A difference is `tangent-mismatch`,
named at the first label or component, in the canonical form's order,
whose definition differs. Of a vector's equations a source writes all
or none (`missing-equation`), and of its lines in a block all or none.
A name in a tangent vector - a component, a tangent let or a label -
read where it cannot be - by the state's equations, lets or constants,
or by another vector's equations - is `tangent-scope`, and so is a
vector read whole (`v` for `v.x`).

### The step graph, version 2

A graph with tangent vectors is version 2: version 1's keys byte for
byte, then `tangent`, `tangent_field` and `tangent_step` ("The step
graph"). The tangent sections are **generic**, one for every vector, and
canonical by the same walk; a tangent node is labelled with the primal
label it is the tangent of (v.k1.x is written for the node labelled
k1.x), and an unlabelled one has one use, since a primal value is read
across sections only where it has a name.
- **The primal is unchanged.** `field`, `step` and the const table are
  the primal graph's, byte for byte, unless a rule adds a constant the
  table lacks - only 0, 1, -1, 2 and L can be added (1 by abs and
  copysign, and by expm1's and log1p's rules; 0 by a min or a select
  with one side zero, and by an output whose tangent is zero; -1 where
  copysign's b is a negative constant, so that `copysign(1, b)` folds, as
  any constant expression does; 2 by the square root's rule, L4; L, ln 2
  rounded once, by exp2's and log2's, M1's build, item 3) - and then
  only the const refs are renumbered by the table's value order. No
  reference adds one, and the gate holds both cases.
- **A graph without tangents is version 1, byte for byte**, so nothing
  written before L3 moves: the gate holds the six references' graphs
  and the 48 committed compiled files. A version-1 reader - cftc's,
  before L3 - refuses a version-2 graph rather than drop its tangents.

### Running them

Each step, for each lane: the primal nodes first, in order, as without
tangents; then, for each vector, the tangent nodes, which read the
step's primal values - the state the step began from and its nodes - and
never write them; then the state and every vector move together. So the
states, and the primal nodes' FLAGS (`run.primal_flags`), are a run of
the same system without its tangents, bit for bit; `run.flags` ORs
every node's, primal and tangent, which is what a tile's FLAGS hold.
`lane-shape` refuses tangents missing, given where the graph has none,
or of the wrong shape, and `lane-value` a value that is not an encoding.

### Lorenz-63's variational equations, as the renderers write them

The canonical form of `lorenz63-rk4-tangent-fp64.cftl` is Lorenz-63's
("Lorenz-63, as the renderers write it") with these lines more - its
operation counts:

```
; operations: the equations 8 (2 fma, 2 sub, 2 mul, 2 neg);
;             a step 53 (26 fma, 3 add, 8 sub, 8 mul, 8 neg);
;             each tangent vector's equations 11 (4 fma, 2 sub, 2 mul, 3 neg)
;             and its step 65 (34 fma, 3 add, 8 sub, 8 mul, 12 neg)
```

the tangent equations, after the state's:

```
d/dt v.x = sigma * (v.y - v.x)
d/dt v.y = fma(v.x, rho - z, fma(x, -v.z, -v.y))
d/dt v.z = fma(v.x, y, fma(x, v.y, -(beta * v.z)))
```

and, at the end of the expansion block, the tangent's step:

```
  let v.k1.x = sigma * (v.y - v.x)
  let v.k1.y = fma(v.x, rho - z, fma(x, -v.z, -v.y))
  let v.k1.z = fma(v.x, y, fma(x, v.y, -(beta * v.z)))
  let v.Y2.x = fma(h/2, v.k1.x, v.x)
  let v.Y2.y = fma(h/2, v.k1.y, v.y)
  let v.Y2.z = fma(h/2, v.k1.z, v.z)
  let v.k2.x = sigma * (v.Y2.y - v.Y2.x)
  let v.k2.y = fma(v.Y2.x, rho - Y2.z, fma(Y2.x, -v.Y2.z, -v.Y2.y))
  let v.k2.z = fma(v.Y2.x, Y2.y, fma(Y2.x, v.Y2.y, -(beta * v.Y2.z)))
  let v.Y3.x = fma(h/2, v.k2.x, v.x)
  let v.Y3.y = fma(h/2, v.k2.y, v.y)
  let v.Y3.z = fma(h/2, v.k2.z, v.z)
  let v.k3.x = sigma * (v.Y3.y - v.Y3.x)
  let v.k3.y = fma(v.Y3.x, rho - Y3.z, fma(Y3.x, -v.Y3.z, -v.Y3.y))
  let v.k3.z = fma(v.Y3.x, Y3.y, fma(Y3.x, v.Y3.y, -(beta * v.Y3.z)))
  let v.Y4.x = fma(h, v.k3.x, v.x)
  let v.Y4.y = fma(h, v.k3.y, v.y)
  let v.Y4.z = fma(h, v.k3.z, v.z)
  let v.k4.x = sigma * (v.Y4.y - v.Y4.x)
  let v.k4.y = fma(v.Y4.x, rho - Y4.z, fma(Y4.x, -v.Y4.z, -v.Y4.y))
  let v.k4.z = fma(v.Y4.x, Y4.y, fma(Y4.x, v.Y4.y, -(beta * v.Y4.z)))
  let v.S2.x = fma(2, v.k2.x, v.k1.x)
  let v.S2.y = fma(2, v.k2.y, v.k1.y)
  let v.S2.z = fma(2, v.k2.z, v.k1.z)
  let v.S3.x = fma(2, v.k3.x, v.S2.x)
  let v.S3.y = fma(2, v.k3.y, v.S2.y)
  let v.S3.z = fma(2, v.k3.z, v.S2.z)
  let v.S4.x = v.S3.x + v.k4.x
  let v.S4.y = v.S3.y + v.k4.y
  let v.S4.z = v.S3.z + v.k4.z
  next v.x = fma(h/6, v.S4.x, v.x)
  next v.y = fma(h/6, v.S4.y, v.y)
  next v.z = fma(h/6, v.S4.z, v.z)
```

A writer holds the tangent equations against the textbook's: dδx/dt =
σ(δy − δx), dδy/dt = (ρ − z)δx − xδz − δy, dδz/dt = yδx + xδy − βδz.
The mathematical form adds the variational equations after the state's:

```
the variational equations of the tangent vector v
  d(v.x)/dt = σ·(v.y − v.x)
  d(v.y)/dt = v.x·(ρ − z) + x·(−v.z) − v.y
  d(v.z)/dt = v.x·y + x·v.y − β·v.z
```

and the tangent's step after the scheme:

```
the tangent v's step: the same method on δY, with Df·δY the right-hand sides of v above
  δY = (v.x, v.y, v.z)
  δk1 = Df(Y)·δY
  δk2 = Df(Y + (h/2)·k1)·(δY + (h/2)·δk1)
  δk3 = Df(Y + (h/2)·k2)·(δY + (h/2)·δk2)
  δk4 = Df(Y + h·k3)·(δY + h·δk3)
  δY ↦ δY + (h/6)·(δk1 + 2·δk2 + 2·δk3 + δk4)
```

The gate holds each of these blocks to the renderers' output.

### What the gate holds, and what it cannot see

The intention-out's checks extend to a variational system, each line it
prints read by one of them (VL1's lesson: a printed line no check reads
is a defect in the sentence that says everything is checked):
1. **The round trip** reads the tangent's code - the declaration, the
   tangent equations and lets, the block's tangent lines - back through
   the derivation (`tangent-mismatch`), so the same graph comes back,
   and the same text: it holds the tangent's rounding order, byte for
   byte.
2. **Exact evaluation** holds the variational equations, a map's tangent
   lines and each tangent step's scheme to the tangent sections
   evaluated exactly, at random rational states and tangents
   (`python/tests/lang_mathform.py` reads `d(v.x)/dt`, `Df(Z)·W` and δ).
3. **Every line read**: the operation counts against the test's own;
   the section headers word for word; each tangent component's and
   tangent let's name against Unicode's Greek; δY, δQ and δP; each
   tangent scheme word for word against the test's own copy.
4. **The derivative is right.** The tangent sections, evaluated exactly,
   must EQUAL the test's own derivative of the primal sections: dual
   numbers in exact rationals, (value, derivative) pairs carried through
   every node, the conventions at measure-zero points written again
   from the rule table above. The points are random rationals, about
   half of them placed (one component set equal to another, or to
   zero), and the ties and zeros the conventions decide, placed with
   operands equal in value and different in tangent: min, max, minnum
   and maxnum of x and z at x = z with v.x different from v.z, alone
   and inside expressions, and abs and copysign's two sources at
   x - z. There the check also asserts that a tie given its second
   operand's tangent, or a zero's sign taken as -, gives another
   answer, so that a convention other than the table's fails it
   (measured: each, planted, red on the test and on the stage). So the
   printed variational equations are the derivative of the printed
   equations, and not merely what the graph says. A quotient's derivative
   there is the textbook's (da·b - a·db)/b², not the rule's form, so the
   two meet only where the rule is right; a root's is da/(2·r), r the
   root as the second check takes it (L4); and each of the math
   library's six takes its value as the second check takes it, its
   derivative the textbook's with ln 2 as L, the test's own - transcend.log
   of 2, not the checker's - so that the check holds L as well as the
   rules (M1's build, item 3); sin, cos and tan (M2's build) take theirs
   so too, their derivatives cos, -sin and 1 + tan², the last with tan as
   the second check takes it, so that the rule's exact value is the
   derivative itself - the identity sec² = 1 + tan² is assumed here and
   tested by the central difference below. A point at which the test's own evaluation
   is undefined - a zero divisor, a negative root's argument, the root's
   derivative at zero, a logarithm at or below its pole - decides nothing.

**Why exact dual numbers, not mpmath.** Every operation but the square
root and the math library's thirteen is piecewise rational, so the exact
derivative exists, and equality needs no tolerance to argue about; a
central difference in mpmath would carry one, and a dependency besides.
The plan of record said "an exact derivative in mpmath"; exact rationals
are stronger, and the stage stayed stdlib-only until the six. The square
root (L4) is the first exception, and is held twice: exactly, with each
root the fixed function of its argument that both sides take, which holds
the rule's form; and by a central difference in exact rationals, which
holds the derivative itself whatever the convention ("What the fourth
check cannot see"). The thirteen (the six, M1's build, item 3, sin, cos
and tan, M2's, and atan, asin, acos and atan2, M4's) are held so too:
exactly,
each the fixed function of its argument that both sides take; and by a
central difference in high precision, eps = 2^-256 of the 1,024-bit
values, each tangent component within 2^-300·max(1, |t|), with ln 2 to
1,100 bits in the place of the const that is the test's own L - so the
difference sees the rules as derivatives and sees an L rounded another
way, by its 2^-p and more. That needs mpmath, which the golden stage
already requires, and Logan accepted it in the language's checks (M1's
question 10).

**What the fourth check cannot see**, and what holds it instead:
- **rounding order**: a rule replaced by one equal in exact arithmetic
  and rounded otherwise - `da*b + a*db` for `fma(da, b, a * db)` - is
  invisible to exact evaluation (measured: it passed every point). It is
  held by this document's rule table held to the code - each rule
  rendered on a one-operation system - by the blocks above, held to the
  renderers, and by the committed compiled variational references' graph
  bytes (`programs/systems/compiled-tangent/`). Until parcel C4 none of
  those divided or took a root, and the rule table was the quotient's
  and the root's rules' only holder (L4; verifier-VL4 planted the
  quotient's rule rounded otherwise and the root's halved first, each
  green on the fourth check and the central difference and red on the
  rule-table test, the root's on the cost test as well). Since C4 the
  bytes hold those two rules as well, through Kepler's references, which
  divide and take a root: the quotient's rule rounded otherwise (its
  numerator a product and then a sum) and the root's halved first each
  move both of Kepler's committed graphs and no other (measured
  2026-10-05). The math library's six are held the same two ways. By the
  rule table and a check of the interpreter's bits: on y = f(a) at every
  format and attribute, each tangent is the table's last operation
  rounded once on the primal's own values and the primal-only value the
  table rounds first, and that operation's exact value is the derivative
  within its operands' roundings, by the central difference in high
  precision (`python/tests/test_lang_tangent.py`, the `tangent` stage's
  leg M); the study's own example, log's rule rounded otherwise as
  `da * (1 / a)`, is green on the fourth check and on the difference's
  value, and red there, and on the rule table. And, since M1's build,
  item 4, by committed bytes: three variational references hold the six
  between them at fp64 and fp256 - Lotka-Volterra in logarithmic
  variables (exp, the study's section 7), two diodes and a source (expm1
  and log1p) and a culture that heats itself (exp2, log and log2;
  `programs/systems/*-rk4-tangent-*.cftl`) - and each rule changed,
  rounded otherwise where it rounds twice (and log's `da * (1 / a)`) or
  made wrong where it rounds once, moves both committed graphs of the
  reference that holds it and no other (test_lang_tangent.py). sin, cos
  and tan (M2's build) are held by the rule table and the same check of
  the interpreter's bits, on y = f(a) at every format and attribute (the
  `tangent` stage's leg M, python/tests/test_lang_trig.py): tan's
  `fma(r, r * da, da)` is red there under every attribute, and cos's
  `-(sin(a) * da)` is red at finite lanes under rdn and rup only - the
  two forms are the same bits under rne, rtz and rmm - so a check made
  under rne alone cannot see it; at a NaN lane it is red under all five;
- **special values**: NaNs, infinities and the sign of zero do not exist
  in exact arithmetic. They are held by the interpreter against seq.py
  bit for bit, with tangents holding signalling NaNs, infinities, -0 and
  subnormals, and by unit tests of each rule's specials;
- **a convention at a measure-zero point** that differs from the table:
  only at a point placed on one whose operands differ in tangent - at a
  tie of two operands with the same tangent, or a zero whose tangent is
  zero, every convention gives the same answer. The gate places such
  points for the min family's ties and for abs's and copysign's zeros
  (check 4); a tie or a zero anywhere else, such as a select whose
  comparison flips, is seen only where a placed point falls on it. The
  conventions themselves are held bit for bit by the unit tests of each
  rule's measure-zero values and specials, and by the rule table's
  text, which the rules are rendered against - all but one: copysign's
  sign source at -0 or a NaN, which no unit test places, is held by the
  rule table's text alone (verifier-VL3);
- **the root's derivative itself** (L4): with each root the fixed
  function of its exact argument that both sides take, the fourth check
  holds the root's rule to its form, and would call a right derivative
  written through r·r = a - `da * r / (2 * a)` - wrong. The derivative
  itself, whatever the convention, is held by a central difference in
  exact rationals: (S(x + εv) - S(x - εv))/(2ε) at ε = 2^-64, each
  tangent component t within 2^-100·max(1, |t|) of it, at unplaced
  random points (a difference is no derivative at a kink). Both
  are measured with plants: a root without its 2 and a quotient's wrong
  sign red on both, the root through r·r = a green on the difference and
  red on the exact check (`python/tests/test_lang_tangent.py`, the
  `tangent` stage's leg L);
- **the logarithms below their domain** (M1's build, item 3): exact
  arithmetic has no NaN, so the select form - the tangent the NaN r where
  log, log2 or log1p is one - is held by unit tests below each domain, at
  each pole and at a NaN, bit for bit; the select dropped, `da / a`
  alone, is green on every exact check and red there.

**The Lyapunov smoke test** (the `tangent` stage): Lorenz-63's largest
exponent, from `lorenz63-rk4-tangent-fp64.cftl` compiled, run on
libcft's software backend through cft-segrun one segment at a time, the
tangent scaled on the host between segments by an exact power of two.
The run length and tolerance were set from a measurement, and the stage
prints its figure each time (docs/VERIFICATION.md gives them). Such a run
is not certified as a chain: the host changes each segment's scratch-out
before the next. But an exact power-of-two scaling is invisible to the
arithmetic - every rule is linear in the tangents, and rounding commutes
with exact scaling away from overflow and underflow - so the renormalised
tangent is the unrenormalised one times 2^-K, bit for bit (measured, and
held by the stage). Within the format's range, a certified chain with
no renormalisation therefore gives the same exponent: at fp256 the
stage certifies one, both auditors accepting.

### Known limits

- **A long chain of unnamed operations** makes each one's tangent
  write its unnamed operands again wherever its rule reads an operand
  or its own result (a product, fma, a quotient, a root, abs, copysign,
  the min family, the math library's six), so the tangent grows with
  the square of the chain's length: 5,049 tangent nodes for an unnamed
  100-term product, against 198 if read across; 5,247 for an unnamed
  chain of 99 quotients, against 297 with each named by a let, and
  5,148 for 99 roots nested unnamed (measured by L4 and verifier-VL4);
  8,099 for an unnamed min chain of 90 terms (measured by verifier-VL3);
  and for 99 calls of one of the six nested unnamed, 5,049 (exp) or
  5,148 (expm1, exp2), against 99 or 198 with each named by a let, and
  about four times as many for a logarithm, whose rule reads r three
  times and a once: 19,998 (log) or 20,097 (log1p, log2), against 297
  or 396 (parcel ML, held by
  `test_m1_unnamed_chains_of_the_six_grow_with_the_square`); and for 99
  calls of sin, cos or tan nested unnamed, 5,049 (sin), 5,148 (cos) or
  10,098 (tan, whose rule reads r twice), against 198, 297 and 198 with
  each named by a let (parcel M2L, held by
  `test_unnamed_chains_of_the_three_grow_with_the_square`; 100 nested cos
  or tan print one level too deep and are refused `too-deep`, 100 nested
  sin print 100 deep and compile). A sum chain stays
  linear, and so does a chain through a select's condition, which takes
  no tangent (198 nodes at 100 terms, verifier-VI2). Naming parts of
  the chain with lets keeps it linear, since a let is read by name.
  From 102 terms an unnamed product's tangent would print past the
  parser's 100 levels - from 101 under euler and stormer-verlet, whose
  step writes the field one level deeper - and the source is refused
  `too-deep` (D2); lets keep it within reach as well. So it is with 100
  nested logarithms, whose tangent would print 101 deep, as 100 nested
  roots' would; 100 nested exps print 100 deep and compile.
- **The compiler's choice between its orders reads no capacity.** It
  takes the fewest instructions a step, then the fewest one-beat cycles;
  the interleaved walk, offered only for a graph with tangents, wins for
  Lorenz-96 with one vector (2,509 instructions and 139 slots, against
  2,568 and 389), but for two, three or four vectors at N = 40 the six
  older orders' fewer instructions win at more scratch (5,288
  instructions and 490 slots, against 6,286 and 300, at T = 3). At
  T = 2 the chosen order takes 450 slots (3,934 instructions a step),
  so Lorenz-96 at N = 40 with two vectors is refused `scratch-capacity`
  on every 256-slot target (verifier-VL3, measured). Choosing by the
  target's capacity would make the image depend on the target, which
  the compiler's design rules out (python/cftc).
- **Capacity.** Lorenz-96 with one tangent vector needs 2N + 59 slots a
  lane from N = 14 (measured). Just below that the count departs from
  it by a slot or a few either way: N = 9 takes 78, an older order's;
  N = 10 takes 75 and N = 12 takes 84, the interleaved walk's. The
  smallest rings take far fewer: N = 4 takes 21 (against 67) and N = 7
  takes 63 (against 73) (verifier-VI2, verifier-VL3).
  N = 40 takes 139 and fits every target;
  a 256-slot target holds it up to N = 98 (255 slots) and refuses it
  (`scratch-capacity`) from N = 99 (257); the U50's revision 7 (2,048)
  accepts N = 100 (259).

## Every refusal, by name

One exception, `lang.Refusal`, carries:
- the name;
- the source and its line (None for a refusal about the file, the run or
  the bytes as a whole);
- a sentence.

Nothing else escapes the parser or the checker, and the gate fuzzes the
references to hold that. `python/cft_golden/lang/refusals.py` is the one
list: the checker's and the interpreter's names, each made by a test in
this definition's gate, and the compiler's eight at the end, reserved
for it (the eighth, `routine-unavailable`, since M1's build, item 4).
The compiler raises them through the same class, and its own
gate makes each one; it raises one of the checker's besides,
`bank-capacity`, for the cause the checker cannot see (below).

The text and its declarations:

| name | what it refuses |
|---|---|
| `character` | a byte or character the text does not hold: not UTF-8; a line end other than LF or CR LF, or a NUL or Ctrl-Z, anywhere; outside a comment, anything but printable ASCII, space and tab |
| `syntax` | text that is not a statement of the language |
| `too-deep` | parentheses nested more than 100 deep, in the source or in the canonical form it would have (its own parentheses, as the parser counts them); or a system the checker cannot evaluate from a caller whose own stack is already deep (Python's recursion limit) - never a chain, which may be any length |
| `constant-range` | a constant whose exact value lies beyond 2^+-1048576 |
| `missing-system` | no `system` line |
| `missing-format` | no `format` line |
| `missing-state` | no `state` line |
| `missing-step` | no `step` line |
| `duplicate-declaration` | system, format, round, step or an expansion block declared twice |
| `unknown-format` | a format other than fp32, fp64, fp128 and fp256 |
| `unknown-rounding` | an attribute other than rne, rtz, rdn, rup and rmm |
| `unknown-integrator` | an integrator other than rk4, euler, stormer-verlet and map |
| `duplicate-name` | a name declared twice |
| `reserved-name` | a reserved word used to name a value |
| `undefined-name` | a name used and never declared |
| `array-length` | an array whose length is not written as a whole number from 1 to 32,768 |
| `lane-capacity` | a lane of more than 32,768 values (its state, its tangent vectors and its lane params), the deepest scratch any tile publishes |
| `unused` | a const, param, lane param, let or h that nothing uses; h is used only where a constant of the step scales with it, so a map whose every use of h folds away is `unused` |
| `cycle` | a definition that depends on itself |
| `not-constant` | a value needed when the program is compiled that reads the state, a param, a lane param or a let |
| `bank-capacity` | more than 512 params and constants: the bank holds 512 on every device. The compiler raises it too where the words of the routines it inlines for a division, a root (C4) or one of the math library's eighteen (M1's six, M2's sin, cos and tan, M4's atan, asin, acos and atan2, M3's pow, powr, pown, rootn and compound, one instance a distinct n of the last three) take the bank past 512 |

Equations, indices and the step:

| name | what it refuses |
|---|---|
| `missing-equation` | a state component with no equation |
| `duplicate-equation` | a state component with two equations |
| `mixed-equations` | a system with both d/dt and next equations |
| `not-state` | an equation whose target is not a state component |
| `integrator-mismatch` | a flow's integrator on a map, map on a flow, or an expansion block on a map |
| `index-range` | an index outside a non-cyclic array, an undefined let component, or an empty range |
| `index-not-integer` | an index that is not integer arithmetic on literals and the statement's index variable |
| `array-index` | a scalar indexed, or an array named without its index |
| `unbound-index` | an index variable bound by nothing |
| `missing-step-size` | rk4, euler or stormer-verlet without h |
| `step-size-zero` | an h whose exact value is zero |
| `h-nonlinear` | a constant in which h appears other than as a rational multiple of it |
| `h-scope` | h read by a flow's equations or by a default |
| `step-option` | an option the integrator does not take |
| `verlet-partition` | q and p that do not split the state, each component in exactly one |
| `verlet-not-separable` | a position's right-hand side reading a position, or a momentum's a momentum |
| `expansion-mismatch` | a written-out step that is not the integrator's expansion |

The variational equations:

| name | what it refuses |
|---|---|
| `tangent-mismatch` | a written tangent equation, tangent let or expansion line that is not the derivation's |
| `tangent-scope` | a name in a tangent vector read by the state's equations, lets or constants, or by another tangent vector's equations; or a tangent vector read whole |

Operations v1 does not have:

| name | what it refuses |
|---|---|
| `transcendental` | a transcendental function the language does not have (`sinh` and the rest of the reserved list, the later rounds'), at run time |
| `irrational-constant` | a square root of a constant that is no rational's square (`sqrt(2)`, `sqrt(-4)`); exp, expm1, exp2, log, log1p, log2, sin, cos, tan, atan, asin, acos, atan2, pow, powr, pown, rootn or compound of constants whose value is irrational or not real (`exp(1)`, `log(2)`, `log(-4)`, `sin(1)`, `atan(1)`, `asin(2)`, `atan2(1, 1)`, `pow(2, 1/2)`, `pow(-8, 1/2)`, `rootn(2, 2)`, `rootn(x, 0)`); or any other transcendental of a constant, which the language does not have yet |
| `integer-operand` | the second operand of `pown`, `rootn` or `compound` that is not an integer constant within int64 (a state, a param, a lane param, a let of one, `h` or a multiple of `h`, `5/2`, `2^63`): the three take an integer, which a lane does not hold |
| `power` | `^` or `**` |
| `not-equal` | `!=` |
| `chained-comparison` | a comparison of a comparison, unparenthesised |
| `time-dependence` | `t` used in an equation and declared nowhere |
| `unknown-function` | a call of a name that is not a built-in |
| `arity` | a built-in given the wrong number of arguments |

The values a rational cannot carry, and the one rounding:

| name | what it refuses |
|---|---|
| `constant-negative-zero` | a minus written on a zero literal (`-0`, `-0.0`, `-(0)`) |
| `constant-infinity` | `inf` or `infinity` |
| `constant-nan` | `nan` or `snan` |
| `constant-division-by-zero` | a constant divided by a constant zero, or a logarithm or a power of a constant at its pole: `log(0)`, `log2(0)`, `log1p(-1)` (M1's build, item 3; they were `irrational-constant` before), `pow(0, -1)`, `pown(0, -1)` |
| `constant-overflow` | a constant whose one rounding overflows |
| `constant-rounds-to-zero` | a nonzero constant whose one rounding is zero |

A run, and a step graph's bytes:

| name | what it refuses |
|---|---|
| `lane-shape` | a lane with the wrong number of values, or a list of lanes, a lane or a tangent vector that is not a list |
| `lane-value` | a lane value that does not fit the format |
| `unknown-param` | a run value for a name that is not a param, or an h for a system without one |
| `param-value` | a run value that is not an exact rational (a float, or text that is not a constant), an encoding that does not fit, or a param given both ways |
| `step-count` | a step count that is not a whole number of at least 0 |
| `step-size-sign` | a run's h of the other sign from the graph's: a constant may hold h's sign, fixed when the graph was compiled |
| `graph-format` | bytes that are not a step graph of version 1 (or 2, with tangent vectors) |

The compiler's, reserved for it (L2).
- The first five are a target's stated capacities (the plan's item 10).
  They depend on the lowering and on the device, so the compiler raises
  them. The bank's 512 is the same on every device, and the checker
  raises that one itself as `bank-capacity` - for params and constants.
  The words of the routines the compiler inlines for a division or a
  root (C4), for the math library's six (M1's build, item 4), for its
  sin, cos and tan (M2's build), for its atan, asin, acos and atan2
  (M4's build) and for its pow, powr, pown, rootn and compound (M3's
  build; a const read only as the integer n of the last three is in no
  slot), live in the bank too, which the checker
  cannot see, so the compiler raises the same name where they take the
  bank past 512, its sentence counting the params, the constants and the
  words and naming the routines in their one order: one limit, one
  name.
- The next two are the compiled image's own.
- **The eighth, `routine-unavailable`** (M1's build, item 4,
  2026-10-15), is the one that depends on the HOST. The math library's
  routines are built by the golden model's generator
  (`python/cft_golden/mathlib.py`), which derives every constant through
  mpmath, so on a host where mpmath does not import, a source whose
  graph holds one of the eighteen at run time - the six, since M2's
  build (cftc's output version 7) sin, cos and tan, since M4's
  (version 8) atan, asin, acos and atan2, and since M3's (version 9) pow,
  powr, pown, rootn and compound - is refused by this
  name - never an ImportError, never an internal error - with no line,
  the cause being the host. A fold of the thirteen is a constant, built by
  nothing, and compiles there. The same source and target on a host
  with mpmath compile, or are refused by another name, such as
  `target-feature` on revision 7's targets. It is raised after the
  refusals that depend on the arguments alone (`segment-steps`,
  `target-format`, a run value's) and before anything builds a fragment,
  so before `target-feature`, which reads the built image: on a
  revision-7 target without mpmath such a source is
  `routine-unavailable`, with it `target-feature`. lang.run needs mpmath
  for the same nodes (the interpreter's need_mpmath).
- Until parcel C4 an eighth, `runtime-routine` (L4, 2026-10-02), refused
  a run-time division or square root on every target, first, at the
  first source line holding one, whatever the statement, so that no
  source the language accepted reached an internal error before the
  compiler carried them (D2's rule). C4 carries them as inlined routines
  ("The operations"), and the name went with it: an image holding a
  routine needs revision 8's flag control, so revision 7's targets
  refuse it `target-feature`, by name, and the software targets and
  revision 8's compile it. Every source the language accepts compiles
  or is refused by name, and exit 70 stays a defect in the compiler.
- From M1's build, item 3, to item 4 (both 2026-10-15) an interim
  eighth, `math-library`, refused every source naming one of the math
  library's six - at run time, or folded where its operand is a
  constant, since a fold-only source that compiled would have been a
  source that compiles where it was refused, which steps the output
  version (python/cftc/outputs.py) - first, at the first source line
  holding one (the checker's lines, `StepGraph.math_lines`, never in the
  bytes; they went with it). Item 4 carries the six as routines at
  cftc's output version 6 (Logan's answer to M1's question 9), and the
  name went: every source it refused compiles - its run-time six refused
  `target-feature` on revision 7's targets, and `routine-unavailable` on
  a host without mpmath - and a fold, in the source or in a run value
  (`--param p=exp(0)`), compiles as the constant it is.

The checker never raises any of the eight. The sentences below are their
form; the compiler words each one for the case at hand.

| name | what it refuses | its sentence |
|---|---|---|
| `scratch-capacity` | registers plus scratch past the target's: 4,096 slots on the U50's revision-8 single and quad and 8,192 on its deep single ("The operations"), 2,048 on revision 7, 256 elsewhere, N on `sw:N` | "this step keeps more values a lane than the target's registers and scratch slots hold" |
| `program-capacity` | more instructions than the target's image holds | "this step lowers to more instructions than the target's image holds" |
| `loader-bound` | more than 2^40 worst-case instructions, the loader's bound on every device | "this segment's worst case is past 2^40 instructions, the loader's bound on every device" |
| `target-format` | a format the target does not carry | "this format is not one the target carries" |
| `target-feature` | a feature whose CAPS bit the target does not publish | "this image needs a feature the target's CAPS bits do not publish" |
| `segment-steps` | a step count outside 1 to 2^32-1, the range of the REPEAT immediate a segment's steps are | "a segment is one REPEAT of 1 to 4,294,967,295 steps; this count is not one" |
| `halving-underflow` | an h-scaled constant whose exact halving underflows, so the step-halving bank cannot hold it exactly | "this h-scaled constant underflows when halved, so the step-halving bank would not be this bank halved exactly" |
| `routine-unavailable` | a run-time exp, expm1, exp2, log, log1p, log2, sin, cos, tan, atan, asin, acos, atan2, pow, powr, pown, rootn or compound on a host without mpmath, through which its routine's fragment is built: it depends on the host (M1's build, item 4; M2's for sin, cos and tan; M4's for atan, asin, acos and atan2; M3's for the five) - or a routine the math library has not built at the program's format (none at present: all five are built at fp32, parcels M3F1's, M3F2's and M3F3's, and the compiler's table of the unbuilt is empty) | "this system computes log at run time, and the compiler inlines each as its routine, whose fragment the math library's generator builds ..., deriving every constant through mpmath - which is not installed here" |

## The gate

The five files run in the golden stage (`pytest python/tests`) and
under `make golden`, with no change to either.

**`python/tests/test_lang_refs.py`: the interpreter against seq.py.**
- **The comparison.** For each reference at fp64 and fp256:
  - the committed `.cfta` is assembled by asm.py, and its bytes are held
    to `programs/MANIFEST`;
  - its REPEAT is patched to 1, 2, 5 and its own count;
  - seq.py runs it on the committed classic bank;
  - every lane's state and the run's FLAGS must equal the interpreter's
    at every count.
- **The lanes.** Random full-significand lanes, plus one that overflows,
  one holding a signaling NaN, and one holding subnormals. Each is
  asserted to raise what it is there for. Lorenz-96 at F = 8 does not
  underflow even from all-subnormal state, measured; at F = 0 it does,
  and a run value is held to seq.py on that bank.
- **The halved step.** It is the bank with each h-scaled slot halved
  exactly.
- **Four plants.** Each is a wrong semantics built by the test as a
  modified copy of Lorenz-63's step graph, run by the shipped
  interpreter, and each must disagree with seq.py at some count the
  gate compares at (a lane can differ at one count and agree again at a
  later one, so no single count is the test):
  - a reassociated rk4 sum;
  - a contraction (a*b + c made one fma);
  - the contraction undone, verifier-P1's plant;
  - every constant rounded through a narrower format.

**`python/tests/test_lang.py`: the definition.**
- the references and their node counts against the images;
- each bank slot against the once-rounded rule;
- the fp32 statement;
- negation and unary minus under the directed attributes;
- every refusal, by name and line;
- the mutation fuzz;
- verifier-VL1's cases: constants through a power of h exact, with no
  float able to reach one; constants of thousands of digits; runs of
  minuses; non-canonical graphs refused; the bounds on arrays, ranges
  and lanes; run values as text;
- its re-check's: the character rule, each character in a comment and
  between tokens, from a str and from bytes, with every committed
  `.cftl` held to it; a run's h of the graph's sign equal to the
  system compiled at that h, and of the other sign refused; a long
  constant named in a sentence to five digits, written out in time
  linear in its size, and read back by the test's reader past 4,300
  digits;
- determinism across hash seeds;
- the intention-out's three checks, each integrator's scheme word for
  word and the unused fifth stage planted;
- run-time division and square root (L4): each a node in the golden
  function's order, a division by a constant never a product by a
  rounded reciprocal (`x / 3` against `x * (1/3)` at a measured x);
  every flag of both through the interpreter at every format, a lane a
  case, each lane's result and FLAGS softfloat's; exact and inexact
  quotients and roots under every attribute; the roots of constants
  folded or refused by name, with both sentences; h in a quotient or a
  root, each case by its name, and a run at another h the system
  compiled there; a division by a constant zero run; a chain of 3,000
  products and quotients flat and read back; the exact root one
  function in the graph's evaluation and the test's reader;
- the math library's six (M1's build, item 3): each a node of one
  operand, named as transcend.py names it, listed after sqrt, a
  built-in held to one argument, and `transcendental` still the later
  rounds' for every other reserved name; each lane's result and flags
  transcend.compute's for the node's own name, at every format under
  every attribute, the specials, poles, overflow and underflow among the
  lanes; the six folds exact and rounded once at every format and
  attribute, in an equation, a const and a default; a folded power at
  each format's edges, and exp2(2000) and exp2(-2000) at fp64; the tie
  exp2(emin - p) folded and at run time, under every attribute; every
  refusal of a function of a constant by name and line, each with the
  name it had before; the renderers' notation and the three checks on
  written systems and thirty random ones; the exact transcendental one
  function in the graph's evaluation and the test's reader, and within
  2^-1000 of the function; mpmath needed by a run of the six alone, its
  absence named; the language at 1.2 (1.1 until M2's build, 2026-11-02),
  with cft.h's macros;
- this document's refusal tables (the names, and for `scratch-capacity`
  the depth of every built-in target in python/cftc/targets.py, in the
  table's row and in the catalogue's string, with plants), template text
  and Lorenz-63 blocks against the code.

**`python/tests/test_lang_tangent.py`: the variational equations.**
- each rule of the table above, rendered on a one-operation system for
  every pattern of zero tangents, against the table's text; the
  measure-zero values (a tie, ±0, a NaN result) and a product by ±1 at
  the specials, bit for bit;
- the fourth check - the tangent evaluated exactly against the test's
  own dual numbers - on the references with tangent vectors and on
  generated systems that cover every operation, at random points,
  about half of them placed, and at ties and zeros placed where a
  convention decides (operands equal in value, different in tangent),
  where the other conventions are asserted to give another answer;
  three plants, each red on it: a wrong product rule, a dropped tangent
  term, a tangent reading the wrong primal value; the
  rounding-order plant `da*b + a*db`, green on it and red on the
  committed bytes and the rule table;
- construction A against B: equal exactly at sampled points on every
  flow, node for node after sharing where no tangent is identically
  zero, and parting, in bits, at `d/dt t = 1`;
- the primal unchanged: the primal sections byte for byte (const refs
  mapped where a rule adds a constant), and a run's states and
  `primal_flags` the run without tangents';
- every version-1 graph unchanged: the six references' bytes are the
  committed compiled `.graph.json` files';
- the interpreter's tangents, their refusals, T = 1 and 2, maps,
  stormer-verlet, euler, lets and lane params;
- writing the tangent out: accepted where it is the derivation's,
  `tangent-mismatch` at the first difference, `tangent-scope`, all or
  none; the intention-out's four checks on references, written
  systems and random ones, and plants of the tangent's printed lines;
- the quotient's and the root's rules (L4): their specials bit for bit
  (the root at ±0, below zero, at +infinity and at a square; the
  quotient at a zero divisor, exact, inexact, by a param that is zero);
  one division a vector for each division or root of the step whose
  tangent the step's tangent reads, after sharing, and none for any
  other - one whose tangent is identically zero, reading no state or
  reading it only through a comparison, a select's condition or
  copysign's sign, and one whose tangent is not zero but reaches the
  outputs only through those operands; their unnamed chains' growth, as
  the known limit states; the fourth check and the central difference
  on written systems under every integrator and on generated ones; and
  three plants - the root without its 2 and the quotient's wrong sign
  red on both, the root through r·r = a red on the exact check alone;
- the math library's six rules (M1's build, item 3): each rendered on a
  one-operation system against the table's text; the fourth check and a
  central difference in high precision on written systems under every
  integrator and on generated ones; each rule's rounding on y = f(a), bit
  for bit at every format and attribute, its exact value before its
  last rounding the derivative within its operands' roundings; the
  specials below each domain, at each pole and at a NaN; one product or
  one division a vector a call, its primal-only values none; the primal
  unchanged, L the only new constant beside 1; L transcend.log of 2 at
  every format and attribute; and three plants - log's rule rounded
  otherwise red on the rounding and the rule table alone, log's select
  form dropped red below the domain alone, L rounded the wrong way red
  on the fourth check, the difference and the rounding;
- sin, cos and tan are `python/tests/test_lang_trig.py`'s, and atan,
  asin, acos and atan2 `python/tests/test_lang_invtrig.py`'s (below);
- determinism across hash seeds; this document's variational blocks and
  sources against the renderers and the committed files.

**`python/tests/test_lang_trig.py`: sin, cos and tan** (parcel M2L, M2's
build, 2026-11-02). The three, golden-first, as the six were:
- the nodes directly after `log2` and before `neg` in `lang.OPS`, each of
  one operand, in `graph.TRANSCEND`, `ROUNDED` and the interpreter's
  table; the IR form `[op, [ref], label or null]`; the canonical form's
  operations line counting them in that place; `transcendental` still
  refused for the other 22 reserved names, and `irrational-constant` of
  a constant for them;
- each lane's result and flags transcend.compute's for the node's own
  name, at every format under every attribute, the specials among the
  lanes (+-0, infinities, NaNs, the greatest finite);
- the folds at exactly 0, in an equation, a const and a default, at every
  format and attribute, equal to the golden function at +0; every other
  constant refused `irrational-constant` with its sentence (the function's
  word and the theorem), never `constant-division-by-zero`; a function
  of h `h-nonlinear`; every refusal of the three by name and line, each
  with the name it had at 19de866c, and what was refused and is accepted;
- the exact evaluation one function in the graph and the test's reader,
  within 2^-1000 of the function of the argument rounded to 1,024 bits,
  needing no argument limit; the renderers' notation and the three
  checks on written systems and thirty random ones;
- each rule rendered on a one-operation system against the table's text,
  its node shapes (the contract between parcels M2L and M2C), and the
  table's three rows held to this document; the fourth check and the
  central difference in high precision on written and generated systems;
  each rule's rounding on y = f(a), bit for bit at every format and
  attribute; the specials; one product a vector a call; the primal
  unchanged, 1 the only new constant, tan's; the unnamed chains' growth;
- mpmath needed by a run of the thirteen alone, its absence named, and
  cert2's list of the nodes that need it the language's own;
- the plants, each red where it must be: each rule made wrong (red on the
  fourth check, the difference and the rounding), tan's rounded otherwise
  (red on the rounding alone, under every attribute), cos's rounded
  otherwise (red on the rounding at finite lanes under rdn and rup only,
  and at a NaN lane under every attribute), sin's golden function swapped
  for cos's (red on the golden check and on cos's rounding).

**`python/tests/test_lang_invtrig.py`: atan, asin, acos and atan2**
(parcel M4L, M4's build, 2026-11-11). The four, golden-first, as the
three were:
- the nodes directly after `tan` and before `neg` in `lang.OPS`, which a
  test holds to the contract's literal; atan2 of two operands, y first, the
  others of one; the IR form; the canonical form's operations line;
  `transcendental` still refused for the other 22 reserved names; a graph
  whose atan2 has one ref, or three, refused `graph-format` where it is
  read;
- each lane's result and flags transcend.compute's for the node's own
  name, atan2's over every pair of the specials, y first, at every format
  under every attribute;
- the folds at their zeros, equal to the golden function there, and a
  table of 91 sources each with the name it had at 21b98aec and the name it
  has; every other constant refused `irrational-constant` with its
  sentence, asin and acos outside [-1, 1] as "not a real number";
- the exact evaluation one function in the graph and the test's reader,
  and Undefined outside [-1, 1]; the renderers' notation and the three
  checks on written and random systems;
- each rule against the table's text and this document's, its node shapes
  (the contract between parcels M4L and M4C), the derivative by exact dual
  numbers and by a central difference at two named steps, each rule's
  rounding at every format and attribute (atan2's three cases), the
  specials, one division a vector, the primal unchanged, and mpmath needed
  by a run alone;
- the plants, each red where it must be: each rule made wrong, each
  rounded otherwise (atan's and asin's on the rounding under every
  attribute, acos's and atan2's under rdn and rup only), atan2's operands
  swapped in the interpreter, atan's golden function swapped for asin's,
  `OPS` giving atan2 one operand, a fold left inexact, a refusal's name
  swapped, `transcendental` raised for asin again.

**`python/tests/test_lang_pow.py`: pow, powr, pown, rootn and compound**
(parcel M3L, M3's build, 2026-11-24). The five, golden-first:
- the nodes directly after `atan2` and before `neg` in `lang.OPS`, as the
  contract's literal, two operands each, in `graph.TRANSCEND` (18),
  `check.MATH`, `check.BUILTINS` and cert2's list, `check.TRANSCENDENTAL`
  holding 18 names; `compound` reserved;
- n a const entry of the graph read exactly (2^31 - 1 at fp32, 2^63 - 1 at
  fp64, -2^63 at fp128), every shape of operand 2 by its name, `rootn(x, 0)`
  `irrational-constant`;
- the folds of constants, each exact or refused by name, and the exact
  evaluation the same function; `lang.run` equal to `transcend.compute`
  lane by lane at the four formats under the five attributes, n the exact
  integer, and refused `ZivEscalation` without mpmath before a lane runs;
- the renderers, read back at the four formats and five attributes, and the
  tangent sections' node shapes (programs/tangent_check.py's leg M holds the
  rules' values and roundings: "The variational equations");
- the rewrites' proof (docs/studies/M3-pow.md, section 6): the eight
  equal their nodes bit for bit and flag for flag on every lane of a pool
  of 78, at each of the four formats and five attributes (pow, powr's
  none), the three "not proposed" differ on their named lanes, and each of
  the eleven is shown red by a doctored form: `a * a` and `1 / a` under
  another attribute, `a * 1` as `a + 0` (which differs at -0 under rne,
  rtz, rup and rmm, and not under rdn);
- the plants, red here: `OPS` giving the five arity 1, `integer-operand`
  removed, a fold left inexact, a refusal's name swapped, `transcendental`
  raised for pow again, pow's operands swapped in the interpreter, pow's
  golden function swapped for powr's, n read from the encoding, n off by
  one, the rule's log left out.

**`python/tests/test_lang_readback.py`: every accepted source reads
back** (parcel D2, 2026-10-01).
- a map whose every use of h folds away, in each form the challenge
  suite and D2 found, refused `unused` at the step line, the uses that
  folded named by line with their values; the controls accepted and
  read back;
- a source whose canonical form would nest past 100 - a negation
  used as a multiplicand, the tangent of an unnamed product or of a
  min chain, euler's and stormer-verlet's step around an inline
  right-hand side - refused `too-deep` at its line, naming the depth;
  each boundary's accepted neighbour read back;
- chains of lets of any length - under every integrator, with and
  without tangents, and through calls, at the old boundaries and far
  past them - accepted and read back; a cycle of any length refused
  `cycle`; the evaluation of a definition met deep held to the
  recursion itself, run with no limit in reach, and at a budget
  forced to 3 frames;
- the measure of nesting (lang/nesting.py) equal, line by line, to
  the test's own count of what render_canonical writes, and the depth
  rule refusing exactly the sources whose canonical form would not
  read back; neither rule a read-back;
- the challenge suite's four investigation sources, verbatim; the
  restated `h-nonlinear` and `h-scope` sentences on the inputs that
  made the old ones false.

**`python/tests/test_lang_time.py`: time** (parcel T1, 2026-10-02).
Every figure of "Time", computed by the interpreter through the
templates and compared, its tables parsed and its sentences matched, so
that the section and the measurement cannot part:
- t a name, `time-dependence` its refusal, and what each template makes
  of `d/dt t = 1`, from the canonical form;
- h = 1/64 exact at every step to 10^4, and at fp64 under the other
  attributes, with rk4's directed figures and h = 3/64;
- the drift table, rk4 against euler at every step, fp128 against fp64
  at every step and at h = 1/99 and 1/19, the directed attributes;
- the counter: the `h-scope` refusals, an exact count at every step,
  the directed attributes after one step, the limit for each placement
  started two below it, at fp32 and fp64, with rk4's stage counts, a
  step-halving run;
- t from the counter: one rounding, exact at every 25th count, and each
  stage's count and time inside rk4 and the midpoint under
  stormer-verlet, read from the step graph's labelled nodes by an
  evaluator held to lang.run; the exact residual in a map and in a
  flow, under each attribute, and past 10^4: dt's relative error and a
  seeded sample of counts, each a lane;
- forcing: sin(w * t) a node since 1.2 and sinh(w * t) refused; the
  rotation's table, and its rounding's share
  against the same step evaluated exactly; rk4's and euler's exact
  factors and stormer-verlet's quadratic form; the phase; w = 3/10; the
  forced oscillator against its exact solution and against a twin
  forced by the exact cos t; every source the section shows, compiled.

It takes about 50 s on one core of the desktop, nearly all of it the
interpreter's own arithmetic.

The compiled images are held to the interpreter by the `lang`,
`lang-routines` and `tangent` stages (`programs/lang_check.py`, whose
two groups of legs are the first two, and `programs/tangent_check.py`;
docs/VERIFICATION.md). Images with routines (parcel C4) are held there
as any image is: the `lang-routines` stage's leg K compiles generated
sources that divide or take a root - in equations and lets, with and
without tangent vectors, under every integrator, format and attribute -
for the software backend, runs each on seq.py against `lang.run`, bit
for bit with FLAGS and tangents at several step counts, and holds each
refused `target-feature` on revision 7's targets and through the
command line (exit 3, never 70); its leg L holds the call loop - eight
bodies under rk4, which the constant itself loops, and Kepler under rk4
with the constant lowered; the `tangent` stage's leg L compiles the
quotient's and the root's rules the same way, and its leg M holds the
math library's eighteen rules in the golden model - the six, since M2's
build sin, cos and tan, since M4's build atan, asin, acos and atan2, and
since M3's build pow, powr, pown, rootn and compound (n held to 2, 1, 0,
-1, -2, 3, -3 and 5, and to 2^31 - 1, 2^63 - 1 and 2 - 2^63 in the
rounding and golden checks; its central difference at 2^-64 within 2^-100,
the rules holding powers and roots) - with plants (since item 4
its legs G, H and J read the three committed references that hold the
six, and leg G fails by name a certified segment that marks a lane); and
the `lang` stage certifies Kepler's routine images and holds the
routines' four plants and the loop's three in its leg H. The math
library's six are held there too since M1's build, item 5 (2026-10-19),
with marked lanes replayed ("A marked lane" above): the `lang-routines`
stage's leg N1 compiles and runs each of the six alone at every format
and attribute, with the structured families' arguments in the lanes and
each integrator among them, and refuses each on revision 7's targets;
N2 compiles generated sources that call them beside division and the
root, with and without tangent vectors; N3 loops batches of them with
the constant lowered; and its leg O holds the rule itself with controls,
on a hand-written image that marks lanes on purpose. The `tangent`
stage's leg N compiles generated systems that call the six with one
tangent vector or two and runs them the same way, tangents replayed
whole. Since M2's build, wave 4, sin, cos and tan have legs of their own
beside those: the `lang-routines` stage's T1 (each alone, with the
families' centres, the minimisers' neighbours and the lanes past the
range, and the guess tally above), T2 (generated sources) and T3 (the call
loop), and the `tangent` stage's leg T, with one tangent vector and two;
since M4's build, wave 5, atan, asin, acos and atan2 have legs of their
own the same way: the `lang-routines` stage's U1 (each alone, with the
inverse family's centres, atan2's tiny-quotient range pairs at every
format, the harness's committed lanes and the guess tally), U2 (generated
sources) and U3 (the call loop), and the `tangent` stage's leg U. fp32 has
no inverse family and its theory has no threshold, so of the four only
atan2's range lanes below the double word's edge, 2^-100, are demanded
marked at fp32 (the image marks below the triple word's 2^-76), and the
legs say so. A
looped batch of two atan2 calls at fp32 stops cftc with an internal error
(exit 70), which U3 does not exercise (its fp32 source calls atan2 once);
each is skipped by name without mpmath. The routines themselves are held to softfloat by
python/tests/test_routines.py and the `lang-routines` stage's leg K2,
and their inlining and their loops by `python/tests/test_cftc.py`.

## What v1 does not do

- **The compiler** is not this definition: it is `python/cftc` (L2),
  with the lowering, allocation and spilling, scheduling, emission,
  the manifest, the halved-bank file, and the target-dependent
  refusals above.
- **Of the variational equations** (L3): whole Jacobians as a construct
  (a system has the tangent vectors it declares, and nothing builds an
  n by n matrix); Lyapunov spectra beyond the largest exponent, and QR
  on the tile or the host; certified renormalisation; tangents with
  respect to params or lane params; reverse mode, second derivatives;
  a tangent the state reads.
- **Run-time division and square root on revision 7's tiles.** The
  compiler carries both from parcel C4, as routines inlined from divfull
  and sqrtfull ("The operations"). Spilling the registers around one was
  the least of it - at most 16 of a specialised routine's values are
  live at once, and the allocator spills around it as around any value
  (measured, C4). The rest, and where each stands:
  - **flags**: a routine's own FLAGS are its scaffolding (6/3 raises
    inexact), and no instruction raises divideByZero. Revision 8's flag
    control (R24) runs a routine quiet and raises exactly its
    operation's flags; no revision-7 tile has it (rev8a, revision 8's
    first hardware image, has since 2026-10-06), so revision 7's targets
    refuse such an image, `target-feature`;
  - **the compiler's one instruction a node**: a routine's raw words (an
    infinity, NaNs, -0, integers) are a bank slot kind of their own, its
    internal attributes ride in its instructions, and the compiler's
    internal check holds each routine to its fragment, instruction for
    instruction, with its quiet region and its raise;
  - **format**: a routine's words differ by format, which ends the
    compiler's rule that a system's instruction words are the same at
    every format, and with it certificate version 1's wider run, which
    is refused by name for an image holding a routine; certificate
    version 2's wider-source run compiles the source one format up
    instead;
  - **size**: a routine is 155 to 191 instructions (division and root),
    175 to 433 (the math library's six, fp32's longest), 378 to 993
    (sin, cos and tan, fp32's triple word the longest) or 176 to 637
    (atan, asin, acos and atan2, fp32's asin the longest), so a step with
    many is long; past 32,768 instructions a step runs batches of them in
    call loops, Logan's rule ("The operations"), at a few percent of
    its cycles - and a wide batch, looped, can need more scratch than
    the inlined step did; a step whose routines sit one to a batch
    stays inlined past the constant.
- **The rest of the math library.** The language has exp, expm1, exp2,
  log, log1p and log2 (M1's build, item 3), sin, cos and tan (M2's build)
  atan, asin, acos and atan2 (M4's build), and pow, powr, pown, rootn and
  compound (M3's build); the rest of the reserved list (sinh, cbrt and the
  others) is the later rounds', refused `transcendental` until then. The compiler carries the six since item 4, sin, cos and tan
  since M2's build, atan, asin, acos and atan2 since M4's, and pow, powr, pown, rootn and compound since M3's, as routines.
- **A built-in time, adaptive steps and events.** There is no reserved
  `t`: a system carries time in its state or counts its steps, and sin
  and cos of t are operations of it ("Time").
- **Per-operation attributes.** v1 has one attribute a program.
- **User-defined integrators**, beyond rk4, euler, stormer-verlet and
  map.
- **Two-dimensional arrays.**
- **A Python front end.** If one follows, it refuses a Python float as a
  constant by name, since Python's 0.01 is binary64 already.
- **A LaTeX rendering of the intention-out.**
