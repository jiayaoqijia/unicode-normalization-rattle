<p align="center">
  <img src="docs/logo.svg" width="112" alt="" />
</p>

<h1 align="center">unicode-normalization-rattle</h1>

<p align="center">
  <strong>Unicode normalization, proved to be what UAX #15 defines</strong>
  <br />
  The Rust crate <a href="https://github.com/unicode-rs/unicode-normalization"><code>unicode-normalization</code></a>, rewritten in <a href="https://github.com/anthropics/rattle">Rattle</a>
</p>

<p align="center">
  <a href="#formal-verification"><img src="https://img.shields.io/badge/proofs-machine--checked-brightgreen" alt="proofs: machine-checked" /></a>
  <img src="https://img.shields.io/badge/unsafe-none-brightgreen" alt="unsafe: none" />
  <img src="https://img.shields.io/badge/axioms-none-brightgreen" alt="axioms: none" />
  <a href="#tests"><img src="https://img.shields.io/badge/tested%20against%20unicode--normalization%200.1.26-every%20character-blue" alt="tested against unicode-normalization 0.1.26: every character" /></a>
  <a href="#security"><img src="https://img.shields.io/badge/status-research%2C%20unaudited-orange" alt="status: research, unaudited" /></a>
</p>

<p align="center">
  <a href="https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56"><img src="https://img.shields.io/badge/Rattle-3237c1496-blue?logo=anthropic&amp;logoColor=white" alt="Rattle: 3237c1496" /></a>
  <a href="https://github.com/unicode-rs/unicode-normalization"><img src="https://img.shields.io/badge/port%20of-unicode--normalization-dea584?logo=rust&amp;logoColor=white" alt="port of: unicode-normalization" /></a>
  <img src="https://img.shields.io/badge/platform-x86--64%20Linux-555555?logo=linux&amp;logoColor=white" alt="platform: x86-64 Linux" />
  <a href="#use-it-with-an-ai-model"><img src="https://img.shields.io/badge/AI%20skill-included-d97757?logo=claude&amp;logoColor=white" alt="AI skill: included" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-a42e2b?logo=gnu&amp;logoColor=white" alt="license: GPL-3.0" /></a>
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> &middot;
  <a href="#formal-verification">Formal verification</a> &middot;
  <a href="#what-it-took">What it took</a> &middot;
  <a href="#design">Design</a> &middot;
  <a href="#api">API</a> &middot;
  <a href="#tests">Tests</a> &middot;
  <a href="#benchmarks">Benchmarks</a> &middot;
  <a href="#use-it-with-an-ai-model">AI skill</a> &middot;
  <a href="#faq">FAQ</a>
</p>

---

> [!WARNING]
> **This is a research project, and it isn't ready for production.** Rattle is itself a research preview, and
> nobody has audited this code for security. The interface may change without notice.

The same text can be written with different characters. `Å` is one character, U+00C5, or the letter A followed by a
ring above, U+0041 U+030A, and the two look the same. Before two texts are compared, hashed or used as a key, both are
put in one normal form. Unicode defines four of them in [UAX #15](https://www.unicode.org/reports/tr15/): NFD takes
every character apart and puts the marks in order, NFC then puts the parts together again, and NFKD and NFKC do the
same while they also fold away differences such as ligatures. This library does all four, and the proof checker shows
that each result is the one that the standard's definition gives, over the data of Unicode 18.0.0.

```rust
use unicode_normalization::{UnicodeNormalization, is_nfc, is_nfc_quick, IsNormalized};
use unicode_normalization::char::{canonical_combining_class, compose};

let composed: String = "A\u{30A}".nfc().collect();    // "\u{C5}"
let decomposed: String = "\u{C5}".nfd().collect();    // "A\u{30A}"
is_nfc("\u{C5}")                                       // true
is_nfc_quick("A\u{30A}".chars())                       // IsNormalized::Maybe
canonical_combining_class('\u{301}')                   // 230
compose('A', '\u{30A}')                                // Some('\u{C5}')
```

| Claim | Basis |
|:--|:--|
| Each of the four forms, over a `&str` or any iterator of `char`, gives exactly what the [definition](#formal-verification) says: full decomposition, canonical ordering, and canonical composition for NFC and NFKC | **Proved** |
| `is_nfc` and its three siblings say yes exactly for texts that the form leaves the same, and the quick checks never give a wrong `Yes` or `No` | **Proved** |
| Normalizing twice gives the same as once, canonically equivalent texts have the same NFC, and the form of valid UTF-8 is valid UTF-8 | **Proved**, as laws of the definition |
| The data in the definition is that of Unicode 18.0.0 | [**Compared**](#the-definition-is-data) with Node.js, and not proved |
| All give the same results as the Rust crate | **Tested**: every character, 50 million texts of two characters and 170,000 longer ones |
| The four forms take 0.18 to 0.79 of the Rust crate's time, and `is_nfc` and the others 0.01 to 0.51 | **Measured**, on one machine |

### Related work

[johnpyp/rattle-libs](https://github.com/johnpyp/rattle-libs/tree/e5e4f1ad5a638eefd3b581063ae24d91573d05be) has
[`lib/normalization`](https://github.com/johnpyp/rattle-libs/tree/e5e4f1ad5a638eefd3b581063ae24d91573d05be/lib/normalization),
the four forms in Rattle for Unicode 17.0.0, with an interface of its own that returns strings and can take text in
chunks. It is built with `proved = False`, so its contracts aren't checked, and it is tested with Unicode's
`NormalizationTest.txt`. [gersh/hognose](https://github.com/gersh/hognose/blob/1d0f576e2f90d90718b3347a956bc02f32a80dbb/web/src/idna.rt)
has NFC as one step of IDNA, with contracts on the ranges of numbers but none that says what the result is. Rattle's
standard library and [rattle-seeds](https://github.com/apenugon/rattle-seeds/tree/7caadf243449ec2e9c767d60260f0e91f4419f04) have no normalization. This port has the
interface of the Rust crate, and contracts that say what each result is.

## Features

- **Proved against a short definition** that follows the standard step by step, in about 100 lines.
- **Laws for callers**: normalizing twice, equivalence, the forms of each other, valid UTF-8, and what a quick check
  means.
- **Iterators, as in the Rust crate**: `"text".nfc()` and the others give characters one at a time, over a `&str` or
  any iterator of `char`, and keep only one segment in memory.
- **No `unsafe`.** The tables are read with plain indexing, and the proof shows that each index is in its table, so no
  check is left in the program.
- **Fast paths that are proved too**: ASCII and other characters below U+00A0 go through without a table lookup.

## Quickstart

You need x86-64 Linux with AVX2, gcc, Python 3 and [Bazelisk](https://bazel.build/install/bazelisk), installed as
`bazel`. Rattle has no package manager and no binary release, so build its compiler from source first. That takes four
to six hours, needs [rustup](https://rustup.rs) and 32 GiB of memory, and has to be done once. Rattle's
[README](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source)
says more.

```bash
# Rattle, at the commit that this repository is proved with
git clone https://github.com/anthropics/rattle.git
git -C rattle checkout 3237c1496
(cd rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle/rattle && ./bootstrap.sh)
```

Then get this repository beside it, check every proof, and run the tests:

```bash
git clone https://github.com/jiayaoqijia/unicode-normalization-rattle.git
cd unicode-normalization-rattle
bazel build //...
bazel run //example

# Write the Rust crate's answers, and compare them with those of the proved program
cargo run --release --manifest-path tests/oracle/Cargo.toml -- tests/vectors/all.txt
bazel run //tests/vector_test -- $PWD/tests/vectors/all.txt

# Compare the definition with the normalization of Node.js, Python and Perl, as far as they are installed
python3 -I tests/second_opinion.py
```

The first build also checks the proofs of Rattle's standard library, which took about half an hour on 8 cores. This
library's own proofs take about two minutes more on 32 cores.

### In your own project

Add both modules to your `MODULE.bazel`, with the paths of your checkouts:

```starlark
bazel_dep(name = "rattle")
local_path_override(module_name = "rattle", path = "../rattle/rattle")

bazel_dep(name = "unicode_normalization_rattle")
local_path_override(module_name = "unicode_normalization_rattle", path = "../unicode-normalization-rattle")
```

and depend on the library in your `BUILD.bazel`:

```starlark
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "app",
    deps = [
        "@rattle//library/std",
        "@unicode_normalization_rattle//unicode_normalization",
    ],
)
```

## Formal verification

`bazel build` checks the proof of every contract, and makes no executable if one fails. This is the definition that the
contracts rest on, from [`unicode_normalization/specs/Lib.antt`](unicode_normalization/specs/Lib.antt), with the
numbers of the definitions in section 3.11 of the Unicode Standard. A character is its number, a text is a list of
them, and `∷` puts one in front of a list. `classes`, `canonical`, `compatible` and `compositions` are the data:

```
ccc = class_in classes                                                    -- D104: the combining class

decomposition false c = cond (is_syllable c) (jamo c) (mapped canonical c [ c ])            -- D68, and Hangul
decomposition true c = mapped compatible c (decomposition false c)                           -- D65
decompose k [] = []
decompose k (c ∷ text) = decomposition k c ++ decompose k text

is_reorderable a b = ltb 0 (ccc b) && ltb (ccc b) (ccc a)                -- D108: canonical ordering
put c [] = [ c ]
put c (d ∷ text) = cond (is_reorderable c d) (d ∷ put c text) (c ∷ d ∷ text)
order [] = []
order (c ∷ text) = put c (order text)

composite a b = elim (hangul_composite a b) [                              -- D114: the primary composite
  some p ↦ some p | none ↦ listed_composite compositions a b ]
is_blocked [] _ = false                                                    -- D115
is_blocked (b ∷ between) c = eqb (ccc b) 0 || leb (ccc c) (ccc b) || is_blocked between c
compose_after starter between [] = starter ∷ between                       -- D117: the algorithm
compose_after starter between (c ∷ text) =
    elim (cond (is_blocked between c) none (composite starter c)) [
      some p ↦ compose_after p between text
    | none ↦ cond (eqb (ccc c) 0) (starter ∷ between ++ compose_after c [] text)
               (compose_after starter (between ++ [ c ]) text) ]
compose [] = []
compose (c ∷ text) = cond (eqb (ccc c) 0) (compose_after c [] text) (c ∷ compose text)

nfd text = order (decompose false text)                                    -- D118 to D121
nfkd text = order (decompose true text)
nfc text = compose (nfd text)
nfkc text = compose (nfkd text)
```

Written out in the file are also the arithmetic of Hangul syllables from section 3.12, and the lookups in the lists.
The quick check of section 9 of UAX #15 is defined there too.

```mermaid
flowchart LR
    src["<b>unicode_normalization/src</b><br/>code with contracts"] --> rattle["<b>rattle</b><br/>the compiler"]
    specs["<b>unicode_normalization/specs</b><br/>the definition and the data"] --> rattle
    rattle --> goals["proof goals"]
    goals --> antt{"<b>AnTT</b><br/>the proof checker"}
    proofs["<b>unicode_normalization/proofs</b><br/>answers to the goals"] --> antt
    antt -- "each goal is proved" --> exe["x86-64 executable"]
    antt -- "a goal is open" --> stop["no executable"]
    classDef good fill:#d3f9d8,stroke:#2b8a3e,color:#1b1b1b
    classDef bad fill:#ffe3e3,stroke:#c92a2a,color:#1b1b1b
    class exe good
    class stop bad
```

### What is proved

| Function | Promise |
|:--|:--|
| `s.nfd()`, `s.nfkd()`, `s.nfc()`, `s.nfkc()` | An iterator whose characters are `nfd`, `nfkd`, `nfc` or `nfkc` of the characters of `s`. The same over any iterator of `char`: then they are the form of what it gives |
| `is_nfc(s)` and the three others | True exactly when `nfc (characters_of s) ≡ characters_of s`, or the same with the other form |
| `is_nfc_quick(chars)` and the three others | `Yes` only if the text is in the form, `No` only if it isn't, else `Maybe`. The result is that of the quick check of UAX #15 |
| `char::canonical_combining_class(c)` | `ccc c` |
| `char::decompose_canonical(c, f)`, `char::decompose_compatible(c, f)` | Calls `f` with each character of `decomposition false c`, or `decomposition true c`, in order |
| `char::compose(a, b)` | `composite a b`: the primary composite of the two, if there is one |

An iterator's contract is a promise about each step: what it has given and what it will still give are, together, the
form of what it has read. [`specs/Laws/Runs.antt`](unicode_normalization/specs/Laws/Runs.antt) proves from it that a
whole run gives the form of the whole text (`chars-run`), and that what a run has given so far is the start of that
(`chars-prefix`). Nothing panics. Over a `&str`, every call ends. Over another iterator, a call ends when that
iterator's `next` does.

[`unicode_normalization/specs/Laws.antt`](unicode_normalization/specs/Laws.antt) has laws for callers. They are
proved for every list of numbers, and can be read without the details of the definition:

| Lemma | Says |
|:--|:--|
| `nfc-nfc`, `nfd-nfd`, `nfkc-nfkc`, `nfkd-nfkd` | Normalizing twice gives the same as once |
| `nfd-nfc`, `nfc-nfd`, `nfkd-nfkc`, `nfkc-nfkd` | NFD of NFC is NFD, NFC of NFD is NFC, and the same for the compatibility forms |
| `equivalent-nfc`, `equivalent-nfkc` | Two texts have the same NFD exactly when they have the same NFC, and the same NFKD exactly when they have the same NFKC |
| `form-utf8`, `str-form-utf8` | The form of a text of Unicode scalar values, or of the characters of valid UTF-8, encodes to valid UTF-8 |
| `quick-yes-form`, `quick-no-form` | A quick check's `Yes` means that the text is in the form, and `No` that it isn't |
| `ascii-stays` | ASCII text is in all four forms |

With `is_nfc`, the third line says that `is_nfc` is true exactly for texts that stay the same. Stability, the first
line, needs facts of the data: that the characters of each decomposition don't decompose further and are in canonical
order, and that each primary composite decomposes into the decompositions of its two parts. The proof checker computes
these over the data, in [`specs/Laws/Tables.antt`](unicode_normalization/specs/Laws/Tables.antt).

[`example`](example) has a function that tells whether two texts are canonically equivalent, with its contract and
proof.

### The definition is data

> [!IMPORTANT]
> Nothing can prove that the data is the right one. If an entry in it is wrong, then the proof is of the wrong thing,
> and the functions are wrong in the same way.

The data was taken from the tables of the Rust crate 0.1.26, where its script had written them from the files of
Unicode 18.0.0. [`tools/from_crate.py`](tools/from_crate.py) writes both the lists of the definition and the packed
tables of the code from the crate's `src/tables.rs`, and the proof checker compares the two. Nothing was downloaded for
this port, so the data has not been compared with Unicode's own files. As a second opinion,
[`tests/second_opinion.py`](tests/second_opinion.py) does what the definition says, in Python, and compares the four
forms with the normalization of other programs: of each character alone, and of 200,000 random texts of 2 to 9
characters, most of them with marks or with characters that compose.

| Program | Unicode | Compared | Differences |
|:--|:--|--:|--:|
| Node.js 26.15.1 | 18.0 | all 1,312,064 texts | **0** |
| Python 3.9.6 | 13.0.0 | the 387,200 texts of characters that it has assigned | **0** |
| Perl, Unicode::Normalize 1.28 | 13.0.0 | the same 387,200 | **0** |

Unicode keeps the forms of assigned characters the same from one version to the next, so an older version can be
compared on those.

### What the proofs rest on

> [!NOTE]
> Formal verification is never absolute. It moves the trust from the code to a smaller set of things.

- **The definition and the contracts.** A proof shows that the code does what they say, not that they say what you
  want. They are the part to review: the contracts in [`unicode_normalization/src`](unicode_normalization/src), the
  definition above, and [the data](#the-definition-is-data).
- **Rattle.** The proof is as good as AnTT's checker, the front end that reads the source, the contracts of the
  standard library, and the model of the processor and of Linux. Rattle's [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
  lists these, with the holes that are known.
- **The whole program.** Rattle gives its guarantee to an executable, and the contracts of a library hold in one that
  it has verified. [`tests/vector_test`](tests/vector_test) is such a program.

The proofs say nothing about how long a call takes, how much memory it uses or what can be learnt from its timing. A
program can still end because it has no stack or heap left.

[SOUNDNESS.md](SOUNDNESS.md) has the whole list.

## What it took

Lines, without comments and blank ones:

| | Code | Contracts and specification | Proofs |
|:--|--:|--:|--:|
| Tables and data | 3,095 | 1,996 | |
| The rest | 651 | 392 | 5,309 |

Most of the proofs are about the iterators. Their contract can't speak of the whole text, which an iterator never
sees, so it speaks of each step, and the laws of `Runs.antt` add the steps up. The other large part is the work of the
proof checker over the data: it walks the packed tables and the lists of the definition together, block by block, so
that no character is tried one at a time.

## Design

The design follows the Rust crate in what it does, and not in its tables. An iterator reads one segment at a time: a
starter and the marks after it, up to the next character that can't change what is before it. It decomposes the
segment into a buffer, puts the marks in order, composes the buffer for NFC and NFKC, and then gives it out.

```mermaid
flowchart LR
    src["source<br/>of char"] --> fast{"below U+00A0,<br/>or never changes?"}
    fast -- "yes" --> out["give it"]
    fast -- "no" --> seg["<b>read a segment</b><br/>decompose each character"]
    seg --> ord["<b>order</b><br/>sort runs of marks by class"]
    ord --> comp{"NFC or NFKC?"}
    comp -- "yes" --> cmp["<b>compose</b><br/>in the buffer"]
    comp -- "no" --> out
    cmp --> out
    classDef look fill:#d0ebff,stroke:#1971c2,color:#1b1b1b
    classDef done fill:#d3f9d8,stroke:#2b8a3e,color:#1b1b1b
    class seg,ord,cmp look
    class out done
```

What the Rust crate keeps in several tables, this one keeps in one number of 32 bits for each character, one table of
them for the canonical forms and one for the compatibility forms: the class, the length and place of the
decomposition, and bits for the quick checks and the fast paths. Blocks of 64 characters that are the same are there
only once. Pairs for composing are in a hash table of 1,024 entries that is found through a table of salts, as in the
crate. Hangul syllables are computed, not looked up.

Some details:

- In NFC and NFKC, a character that never changes, followed by one that can't compose with anything before it, goes
  out without the buffer. So the iterator looks one character ahead.
- Sorting a run of marks takes one pass for each class in the run, and happens only if the run isn't in order yet.
- `is_nfc` and the others use the quick check first, and compare the text with its form only for `Maybe`, as the
  crate does. ASCII text is answered before that.

## API

| Part | What it is |
|:--|:--|
| `trait UnicodeNormalization` | `nfd`, `nfkd`, `nfc`, `nfkc`, for `&str` and for every iterator of `char` |
| `Decompositions<I>`, `Recompositions<I>` | The iterators, with `new_canonical` and `new_compatible` |
| `is_nfc`, `is_nfd`, `is_nfkc`, `is_nfkd` | Whether a `&str` is in the form |
| `is_nfc_quick`, `is_nfd_quick`, `is_nfkc_quick`, `is_nfkd_quick` | The quick check, over an iterator of `char` |
| `IsNormalized` | `Yes`, `No` or `Maybe` |
| `char::canonical_combining_class`, `char::compose`, `char::decompose_canonical`, `char::decompose_compatible` | For single characters |
| `UNICODE_VERSION: (u8, u8, u8)` | `(18, 0, 0)` |

### What is missing

These parts of the Rust crate are not here:

- `stream_safe` and `StreamSafe`, `is_nfc_stream_safe`, `is_nfd_stream_safe` and their quick forms (section 13 of
  UAX #15).
- `cjk_compat_variants`, `Replacements` and `char::decompose_cjk_compat_variants`.
- `char::is_combining_mark` and `char::is_public_assigned`.
- `UnicodeNormalization` for a single `char`. Use `"…".chars()` or an iterator of one character.
- `Display`, `Clone`, `Debug` and `FusedIterator` for the iterators, and a `size_hint`.
- A `no_std` build, and other systems than x86-64 Linux.

## Use it with an AI model

[`skills/unicode-normalization-rattle`](skills/unicode-normalization-rattle/SKILL.md) is a skill for Claude Code and
other tools that read [Agent Skills](https://agentskills.io). It tells the model how to add the library to a project,
what each function promises, and how to use that in a proof. In Claude Code:

```
/plugin marketplace add jiayaoqijia/unicode-normalization-rattle
/plugin install unicode-normalization-rattle@unicode-normalization-rattle
```

Or copy the folder into your tool's folder of skills:

```bash
cp -r skills/unicode-normalization-rattle ~/.claude/skills/
```

Then ask for what you need, for example:

> Keep a map from user names to accounts, with the names in NFC, and prove that two names that are canonically
> equivalent find the same account.

Rattle's own [two skills](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills)
help with the language and its proofs, so install them too.

## Layout

| Folder | Contents |
|:--|:--|
| [`unicode_normalization/src`](unicode_normalization/src) | The code with its contracts, and the tables |
| [`unicode_normalization/specs`](unicode_normalization/specs) | The definition, the data, and laws for callers |
| [`unicode_normalization/proofs`](unicode_normalization/proofs) | The proofs |
| [`example`](example) | A small program with a contract and its proof, to start from |
| [`skills`](skills) | The [skill for AI models](#use-it-with-an-ai-model) |
| [`tests/oracle`](tests/oracle) | A Rust program that writes the Rust crate's answers |
| [`tests/vector_test`](tests/vector_test) | The proved program that compares its own answers with them |
| [`tests/second_opinion.py`](tests/second_opinion.py) | Compares the definition with Node.js, Python and Perl |
| [`tools/from_crate.py`](tools/from_crate.py) | Writes the data and the tables from the Rust crate's tables |
| [`bench`](bench) | The benchmarks, here and in Rust |

## Tests

[`tests/vector_test/src/cases.rs`](tests/vector_test/src/cases.rs) is compiled twice: with the Rust crate 0.1.26 in
`tests/oracle`, which writes its answers, and with this library in the proved test, which compares its own with them.
All 196,907 lines agree. They hold, with all four forms, all four quick checks, all four `is_` functions, the class
and both decompositions:

- each of the 1,112,064 characters by itself, with a line for each of the 18,233 that are not the same in every form;
- `compose` of every character with each of the 142 characters that are the last part of a decomposition, and of each
  of the 874 first parts with every character: 24,266 pairs compose;
- every text of two of the 7,117 characters that have a line above, summed into one checksum for each first one: 50.7
  million texts;
- every text of three of 48 characters that are often at the edge of a case: 110,592;
- 60,000 random texts of 4 to 203 characters, some with long runs of marks.

The [quickstart](#quickstart) has the commands.

<details>
<summary><b>Eleven planted bugs, and the build refused each of them</b></summary>

A contract can be proved and still say too little. As a check on that, these bugs were planted one at a time. Each one
changes a single value, and each made the test above fail, so each does harm:

- `canonical_combining_class` takes the class modulo 128 and not 256
- `compose` hashes a pair with a multiplier that is 2 more
- the Hangul syllables have 27 trailing parts and not 28, which changes `compose` and the decompositions
- a decomposition is at most 15 characters long and not 31, which cuts longer ones, such as that of U+FDFA in NFKD
- sorting a run of marks starts at class 2 and not 1, so a run with a mark of class 1 is never done
- composing in the buffer counts a starter as next to the one before it only if 2 places are between them
- the fast path of NFC lets a character through before U+0301 and not before U+0300
- after a segment is read, the decompositions start giving it from its second character
- the quick check says `Yes` where it should say `Maybe`
- `is_nfc` and the others say true when the quick check says `No`
- the table of pairs says that A and U+0300 compose to U+00C1, and not to U+00C0

Some proofs name the steps of the code after the numbers in a condition, so changing such a number also renames a
step. For the fast path of NFC, the proofs were given the new name, and a harmless twin, before U+02FF, was built and
proved with the same change of name. For the first character that `compose` looks up, the same twin was refused, so
that bug isn't counted. Two bugs in the other fast paths only renamed steps, so they were replaced by the two that
change where the decompositions start and what the quick check says.

</details>

## Benchmarks

Each form over a text of 20,000 characters in one language, repeated from one sentence, and each check of the same
text: the time for one character, and the lower the better. `In` says whether the text was in NFC or in NFD
before. `Rust` is `unicode-normalization` 0.1.26, compiled by rustc 1.97 with LTO. Rattle always assumes a processor
with AVX2, and the last column lets rustc assume it too.

| Text | In | Call | This crate | Rust | Rust with AVX2 |
|:--|:--|:--|--:|--:|--:|
| English | NFC | `nfc` | **5.19 ns** | 22.52 ns | 23.07 ns |
| English | NFC | `nfd` | **2.59 ns** | 14.45 ns | 13.34 ns |
| English | NFC | `is_nfc` | **0.011 ns** | 1.11 ns | 1.11 ns |
| French | NFC | `nfc` | **7.09 ns** | 29.14 ns | 29.71 ns |
| French | NFC | `nfd` | **6.25 ns** | 19.66 ns | 19.72 ns |
| French | NFC | `is_nfc` | **1.47 ns** | 3.21 ns | 3.10 ns |
| French | NFD | `nfc` | **10.26 ns** | 24.98 ns | 24.97 ns |
| French | NFD | `nfd` | **4.64 ns** | 16.45 ns | 16.30 ns |
| French | NFD | `is_nfc` | **1.42 ns** | 2.88 ns | 2.77 ns |
| Vietnamese | NFC | `nfc` | **6.72 ns** | 36.86 ns | 38.33 ns |
| Vietnamese | NFC | `nfd` | **8.92 ns** | 24.52 ns | 24.80 ns |
| Vietnamese | NFC | `is_nfc` | **2.04 ns** | 5.06 ns | 4.94 ns |
| Vietnamese | NFD | `nfc` | **12.41 ns** | 26.62 ns | 28.27 ns |
| Vietnamese | NFD | `nfd` | **6.11 ns** | 17.27 ns | 17.57 ns |
| Vietnamese | NFD | `is_nfc` | **1.90 ns** | 4.37 ns | 4.24 ns |
| Greek | NFC | `nfc` | **9.78 ns** | 33.64 ns | 34.77 ns |
| Greek | NFC | `nfd` | **7.79 ns** | 21.31 ns | 20.79 ns |
| Greek | NFC | `is_nfc` | **3.39 ns** | 11.52 ns | 10.89 ns |
| Greek | NFD | `nfc` | **11.76 ns** | 30.56 ns | 31.52 ns |
| Greek | NFD | `nfd` | **6.89 ns** | 20.49 ns | 19.75 ns |
| Greek | NFD | `is_nfc` | **3.48 ns** | 11.63 ns | 10.93 ns |
| Hindi | NFC | `nfc` | **11.14 ns** | 29.36 ns | 28.54 ns |
| Hindi | NFC | `nfd` | **6.32 ns** | 19.59 ns | 18.89 ns |
| Hindi | NFC | `is_nfc` | **4.16 ns** | 11.68 ns | 11.44 ns |
| Korean | NFC | `nfc` | **9.71 ns** | 48.65 ns | 49.94 ns |
| Korean | NFC | `nfd` | **21.51 ns** | 34.64 ns | 35.77 ns |
| Korean | NFC | `is_nfc` | **4.11 ns** | 13.26 ns | 13.21 ns |
| Korean | NFD | `nfc` | **20.39 ns** | 27.10 ns | 26.57 ns |
| Korean | NFD | `nfd` | **6.58 ns** | 19.03 ns | 18.16 ns |
| Korean | NFD | `is_nfc` | **4.66 ns** | 14.13 ns | 13.70 ns |
| Japanese | NFC | `nfc` | **10.53 ns** | 34.26 ns | 33.88 ns |
| Japanese | NFC | `nfd` | **10.03 ns** | 23.62 ns | 23.06 ns |
| Japanese | NFC | `is_nfc` | **5.33 ns** | 16.27 ns | 16.49 ns |
| Japanese | NFD | `nfc` | **14.76 ns** | 30.17 ns | 29.17 ns |
| Japanese | NFD | `nfd` | **8.50 ns** | 20.43 ns | 19.46 ns |
| Japanese | NFD | `is_nfc` | **5.09 ns** | 17.19 ns | 17.68 ns |
| Arabic | NFC | `nfc` | **18.64 ns** | 31.77 ns | 33.57 ns |
| Arabic | NFC | `nfd` | **10.86 ns** | 20.13 ns | 19.52 ns |
| Arabic | NFC | `is_nfc` | **3.67 ns** | 12.97 ns | 12.20 ns |
| Arabic | NFD | `nfc` | **17.38 ns** | 30.62 ns | 32.65 ns |
| Arabic | NFD | `nfd` | **9.85 ns** | 19.39 ns | 18.78 ns |
| Arabic | NFD | `is_nfc` | **3.70 ns** | 12.72 ns | 12.02 ns |

The four forms take 0.18 to 0.79 of the time of the Rust crate, and the checks 0.01 to 0.51. This crate is faster in
every row, and slower in none. The checks of a text that isn't in the form stop at the first character that shows it,
so they are short for both. For text in ASCII, `is_nfc` and the others don't look at single characters at all.

<details>
<summary><b>The other calls</b></summary>

| Text | In | Call | This crate | Rust | Rust with AVX2 |
|:--|:--|:--|--:|--:|--:|
| English | NFC | `nfkc` | **5.19 ns** | 22.83 ns | 22.83 ns |
| English | NFC | `nfkd` | **2.59 ns** | 14.45 ns | 13.34 ns |
| English | NFC | `is_nfd` | **0.011 ns** | 0.56 ns | 0.56 ns |
| English | NFC | `is_nfkc` | **0.011 ns** | 1.11 ns | 1.11 ns |
| English | NFC | `is_nfkd` | **0.011 ns** | 0.56 ns | 0.56 ns |
| English | NFC | `collect` | **4.88 ns** | 24.28 ns | 24.88 ns |
| French | NFC | `nfkc` | **7.23 ns** | 29.30 ns | 29.73 ns |
| French | NFC | `nfkd` | **6.63 ns** | 20.05 ns | 19.44 ns |
| French | NFC | `is_nfd` | **0.001 ns** | 0.002 ns | 0.002 ns |
| French | NFC | `is_nfkc` | **1.47 ns** | 7.29 ns | 5.08 ns |
| French | NFC | `is_nfkd` | **0.001 ns** | 0.004 ns | 0.003 ns |
| French | NFC | `collect` | **5.81 ns** | 30.74 ns | 33.05 ns |
| French | NFD | `nfkc` | **10.22 ns** | 24.34 ns | 24.57 ns |
| French | NFD | `nfkd` | **4.70 ns** | 16.59 ns | 16.12 ns |
| French | NFD | `is_nfd` | **1.24 ns** | 4.29 ns | 3.74 ns |
| French | NFD | `is_nfkc` | **1.42 ns** | 7.31 ns | 4.42 ns |
| French | NFD | `is_nfkd` | **1.16 ns** | 10.56 ns | 5.29 ns |
| French | NFD | `collect` | **9.62 ns** | 25.92 ns | 28.01 ns |
| Vietnamese | NFC | `nfkc` | **6.86 ns** | 36.89 ns | 38.15 ns |
| Vietnamese | NFC | `nfkd` | **8.78 ns** | 25.08 ns | 24.31 ns |
| Vietnamese | NFC | `is_nfd` | **0.001 ns** | 0.003 ns | 0.002 ns |
| Vietnamese | NFC | `is_nfkc` | **2.04 ns** | 14.05 ns | 8.40 ns |
| Vietnamese | NFC | `is_nfkd` | **0.001 ns** | 0.004 ns | 0.003 ns |
| Vietnamese | NFC | `collect` | **7.20 ns** | 38.50 ns | 40.70 ns |
| Vietnamese | NFD | `nfkc` | **12.36 ns** | 27.36 ns | 28.09 ns |
| Vietnamese | NFD | `nfkd` | **5.95 ns** | 17.35 ns | 17.21 ns |
| Vietnamese | NFD | `is_nfd` | **1.84 ns** | 9.00 ns | 7.90 ns |
| Vietnamese | NFD | `is_nfkc` | **1.90 ns** | 10.20 ns | 7.30 ns |
| Vietnamese | NFD | `is_nfkd` | **1.71 ns** | 23.45 ns | 11.41 ns |
| Vietnamese | NFD | `collect` | **12.52 ns** | 27.24 ns | 29.76 ns |
| Greek | NFC | `nfkc` | **9.66 ns** | 34.40 ns | 34.91 ns |
| Greek | NFC | `nfkd` | **7.43 ns** | 23.02 ns | 21.15 ns |
| Greek | NFC | `is_nfd` | **0.002 ns** | 0.009 ns | 0.009 ns |
| Greek | NFC | `is_nfkc` | **3.39 ns** | 36.21 ns | 23.32 ns |
| Greek | NFC | `is_nfkd` | **0.002 ns** | 0.023 ns | 0.012 ns |
| Greek | NFC | `collect` | **11.93 ns** | 34.56 ns | 36.43 ns |
| Greek | NFD | `nfkc` | **11.65 ns** | 31.13 ns | 31.65 ns |
| Greek | NFD | `nfkd` | **6.39 ns** | 21.42 ns | 20.32 ns |
| Greek | NFD | `is_nfd` | **3.53 ns** | 23.49 ns | 21.19 ns |
| Greek | NFD | `is_nfkc` | **3.48 ns** | 35.11 ns | 23.06 ns |
| Greek | NFD | `is_nfkd` | **3.43 ns** | 62.89 ns | 30.37 ns |
| Greek | NFD | `collect` | **14.08 ns** | 32.42 ns | 33.99 ns |
| Hindi | NFC | `nfkc` | **11.45 ns** | 29.75 ns | 29.72 ns |
| Hindi | NFC | `nfkd` | **6.00 ns** | 20.71 ns | 19.66 ns |
| Hindi | NFC | `is_nfd` | **3.96 ns** | 22.73 ns | 19.67 ns |
| Hindi | NFC | `is_nfkc` | **4.16 ns** | 39.51 ns | 22.70 ns |
| Hindi | NFC | `is_nfkd` | **3.58 ns** | 60.01 ns | 29.54 ns |
| Hindi | NFC | `collect` | **14.49 ns** | 31.44 ns | 32.47 ns |
| Korean | NFC | `nfkc` | **9.74 ns** | 48.48 ns | 49.33 ns |
| Korean | NFC | `nfkd` | **21.16 ns** | 35.25 ns | 35.10 ns |
| Korean | NFC | `is_nfd` | **0.001 ns** | 0.002 ns | 0.002 ns |
| Korean | NFC | `is_nfkc` | **4.11 ns** | 32.45 ns | 23.27 ns |
| Korean | NFC | `is_nfkd` | **0.001 ns** | 0.004 ns | 0.003 ns |
| Korean | NFC | `collect` | **12.84 ns** | 52.09 ns | 54.04 ns |
| Korean | NFD | `nfkc` | **20.15 ns** | 28.10 ns | 27.85 ns |
| Korean | NFD | `nfkd` | **6.35 ns** | 20.41 ns | 19.38 ns |
| Korean | NFD | `is_nfd` | **4.37 ns** | 28.48 ns | 23.33 ns |
| Korean | NFD | `is_nfkc` | **4.66 ns** | 44.16 ns | 26.80 ns |
| Korean | NFD | `is_nfkd` | **4.01 ns** | 68.65 ns | 33.90 ns |
| Korean | NFD | `collect` | **22.22 ns** | 28.17 ns | 28.30 ns |
| Japanese | NFC | `nfkc` | **10.54 ns** | 35.39 ns | 35.48 ns |
| Japanese | NFC | `nfkd` | **9.57 ns** | 25.23 ns | 24.09 ns |
| Japanese | NFC | `is_nfd` | **0.002 ns** | 0.009 ns | 0.008 ns |
| Japanese | NFC | `is_nfkc` | **5.34 ns** | 43.05 ns | 28.74 ns |
| Japanese | NFC | `is_nfkd` | **0.002 ns** | 0.020 ns | 0.011 ns |
| Japanese | NFC | `collect` | **14.63 ns** | 37.01 ns | 38.22 ns |
| Japanese | NFD | `nfkc` | **14.76 ns** | 30.39 ns | 30.96 ns |
| Japanese | NFD | `nfkd` | **7.97 ns** | 22.54 ns | 21.50 ns |
| Japanese | NFD | `is_nfd` | **4.73 ns** | 28.41 ns | 24.80 ns |
| Japanese | NFD | `is_nfkc` | **5.09 ns** | 42.86 ns | 28.99 ns |
| Japanese | NFD | `is_nfkd` | **4.31 ns** | 75.05 ns | 36.40 ns |
| Japanese | NFD | `collect` | **18.53 ns** | 32.28 ns | 32.89 ns |
| Arabic | NFC | `nfkc` | **18.94 ns** | 33.07 ns | 34.14 ns |
| Arabic | NFC | `nfkd` | **10.21 ns** | 21.11 ns | 20.50 ns |
| Arabic | NFC | `is_nfd` | **0.005 ns** | 0.026 ns | 0.025 ns |
| Arabic | NFC | `is_nfkc` | **3.70 ns** | 45.00 ns | 25.27 ns |
| Arabic | NFC | `is_nfkd` | **0.004 ns** | 0.070 ns | 0.036 ns |
| Arabic | NFC | `collect` | **21.10 ns** | 34.20 ns | 35.81 ns |
| Arabic | NFD | `nfkc` | **17.60 ns** | 32.04 ns | 33.08 ns |
| Arabic | NFD | `nfkd` | **9.19 ns** | 19.97 ns | 19.76 ns |
| Arabic | NFD | `is_nfd` | **3.72 ns** | 25.51 ns | 23.19 ns |
| Arabic | NFD | `is_nfkc` | **3.72 ns** | 40.28 ns | 25.24 ns |
| Arabic | NFD | `is_nfkd` | **3.60 ns** | 69.15 ns | 34.26 ns |
| Arabic | NFD | `collect` | **19.91 ns** | 33.09 ns | 34.48 ns |

`collect` is `text.nfc().collect::<String>()`.

</details>

These are the best of 15 runs, each the best of 41 calls, on a shared cloud machine (Intel Xeon at 2.2 GHz). `bazel
run //bench` and `cargo run --release` in `bench/rust` time the same source.

## FAQ

### What happens if Unicode gets a new version?

The answers stay those of 18.0.0 until somebody changes the data and the tables. [CONTRIBUTING.md](CONTRIBUTING.md)
says how. If only one of the two is changed, then the build fails.

### Which form do I want?

NFC, to store and compare text. NFD, if you work on the marks. NFKC and NFKD lose information, such as the difference
between `ﬁ` and `fi`, or `²` and `2`. They are for matching, and not for storing.

### Is it ready for production?

No. Rattle is a research preview, and this code has had no security audit and has no users yet.

### Can I use it from Rust or C?

No. Rattle looks like Rust, but it's a language of its own, and there is no C interface. Use
`unicode-normalization` there.

### Do I have to read the proofs?

No. Each build checks them, and refuses a proof with a hole or with an axiom that the build file doesn't list. None
is listed here. Read the contracts in `src` and the definition in `specs/Lib.antt`.

### What happens if I change the code?

The build fails until the proofs fit again. `bazel run //unicode_normalization:unicode_normalization.dev` is faster
than a build and lists the goals that are open, but it gives no verdict.

### Why is there no CI badge?

There is no CI. Checking the proofs needs a large machine, so each version is built and tested on a Linux machine
before it is pushed.

## Security

Nobody has audited this code. If you think that you have found a security bug, please report it
[privately](https://github.com/jiayaoqijia/unicode-normalization-rattle/security/advisories/new), and not in a public
issue. [SECURITY.md](SECURITY.md) says what counts as one. A contract that is proved but says the wrong thing does, and
so does a wrong entry in the data. [RustSec](https://rustsec.org) has no advisory for the Rust crate.

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says what a change needs.

## License and credits

unicode-normalization-rattle is free software under the [GNU General Public License, version 3](LICENSE). You may use,
study, change and share it. If you distribute a program that contains it, that program has to be under a compatible
license, with its source.

The interface and the data are those of
[`unicode-normalization`](https://github.com/unicode-rs/unicode-normalization) by kwantam, Manish Goregaokar and the
other authors of unicode-rs, which is under the MIT or Apache-2.0 license, as you choose. The data in the tables and in
the definition is from the Unicode Character Database, copyright (c) Unicode, Inc., under the [Unicode License
v3](licenses/unicode-normalization/LICENSE-UNICODE). That notice has to go along with the data. Neither the authors of
the crate nor Unicode have a part in this port. [THIRD_PARTY.md](THIRD_PARTY.md) says what comes from where.

The layout of this page follows [mlkem-native](https://github.com/pq-code-package/mlkem-native) and
[ETH2030](https://github.com/alt-research/eth2030).
