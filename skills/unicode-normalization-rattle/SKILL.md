---
name: unicode-normalization-rattle
description: "Use unicode-normalization-rattle, proved Unicode normalization (UAX #15) for Rattle. Use when Rattle code (.rt files) has to put text in NFC, NFD, NFKC or NFKD, check whether it is normalized, compare texts that may be written in different ways, or decompose and compose characters, when porting Rust code that uses the `unicode-normalization` crate, or when a proof has to say what a normalized text is."
license: GPL-3.0-only
---

# unicode-normalization-rattle

The four normalization forms of Unicode 18.0.0, the checks whether a text is in one, and the combining class, the
decomposition and the composition of characters. The contracts are proved, so your own proofs can build on them.

## Set up

Rattle builds on x86-64 Linux only. On another system, work in a Linux machine that has a built checkout of
[Rattle](https://github.com/anthropics/rattle). This library is proved with Rattle's commit `3237c1496`.

1. Look for a checkout of `unicode-normalization-rattle`. If there is none, clone
   `https://github.com/jiayaoqijia/unicode-normalization-rattle.git` beside the project.
2. Add this to the project's `MODULE.bazel`, with the real paths. Every module has to use the same `rattle`.

   ```starlark
   bazel_dep(name = "rattle")
   local_path_override(module_name = "rattle", path = "../rattle/rattle")

   bazel_dep(name = "unicode_normalization_rattle")
   local_path_override(module_name = "unicode_normalization_rattle", path = "../unicode-normalization-rattle")
   ```

3. Add `"@unicode_normalization_rattle//unicode_normalization"` to the `deps` of the target in `BUILD.bazel`, beside
   `"@rattle//library/std"`.

[`example`](../../example) is a whole program with a contract and its proof. Copy from it, since every build of the
library checks it.

## Call it

```rattle
use unicode_normalization::{UnicodeNormalization, is_nfc, is_nfc_quick, IsNormalized};
use unicode_normalization::char::{canonical_combining_class, compose};

let composed: String = "A\u{30A}".nfc().collect();    // "\u{C5}"
let decomposed: String = "\u{C5}".nfd().collect();    // "A\u{30A}"
is_nfc("\u{C5}")                                       // true
is_nfc_quick("A\u{30A}".chars())                       // IsNormalized::Maybe
canonical_combining_class('\u{301}')                   // 230
compose('A', '\u{30A}')                                // Some('\u{C5}')
```

- **`nfc()` and the others are iterators** of `char`, over a `&str` or over any iterator of `char` that is `Drop`.
- **NFKC and NFKD lose information**: `"\u{FB01}"` (the ligature fi) becomes `"fi"`. Use NFC to compare texts, and
  NFKC only for matching, such as of identifiers.
- **A quick check can say `Maybe`.** `is_nfc` and the others always give the answer, and use the quick check first.
- **Not here**: `stream_safe`, `cjk_compat_variants`, `is_*_stream_safe`, `char::is_combining_mark` and
  `char::is_public_assigned` of the Rust crate.
- `UNICODE_VERSION` is `(18, 0, 0)`.

## Prove with it

`Rattle.unicode_normalization.specs` has the definition, on lists of character numbers: `ccc c`, `decomposition k c`,
`order`, `compose`, and `nfd`, `nfkd`, `nfc`, `nfkc`. `form k composed` is one of the four: `k` is true for the
compatibility forms, and `composed` for NFC and NFKC. Most callers need only these facts:

| After | The fact |
|:--|:--|
| `let b = is_nfc(s)` | `(result ≡ true) ↔ (nfc (characters_of s.now) ≡ characters_of s.now)` |
| `let it = s.nfc()` | `result ≡ started false s.now`, the iterator before its first step |
| `canonical_combining_class(c)` | `result ≡ ccc c` |
| `compose(a, b)` | `result ≡ composite a b` |

`characters_of` is in `Rattle.core.specs.Text.Characters`. To learn what a whole run of an iterator gave, use
`Rattle.unicode_normalization.specs.Laws.Runs`: `chars-run` says that what a drained run over `s.chars()` gave is
`form k composed (characters_of s)`, and `chars-prefix` says that what it gave so far begins that. `equates-lists`
turns the result of `Iterator::eq` on two such iterators into an equation of lists. The
[example's proof](../../example/proofs/Lib.antt) uses all three for `a.nfc().eq(b.nfc())`, and shows how to answer the
goal that such a call ends.

`Rattle.unicode_normalization.specs.Laws` has the laws, for any list:

| Lemma | Says |
|:--|:--|
| `nfc-nfc`, `nfd-nfd`, `nfkc-nfkc`, `nfkd-nfkd` | Normalizing twice gives the same as once |
| `nfd-nfc`, `nfc-nfd`, `nfkd-nfkc`, `nfkc-nfkd` | A form of the other form |
| `equivalent-nfc a b` | `CanonicallyEquivalent a b ↔ (nfc a ≡ nfc b)`, and `equivalent-nfkc` for the other |
| `form-utf8`, `str-form-utf8` | The form of scalar values, or of the characters of valid UTF-8, encodes to valid UTF-8 |
| `quick-yes-form`, `quick-no-form` | What the quick check's `Yes` and `No` mean |
| `ascii-stays` | ASCII text is in all four forms |

Don't let the proof checker unfold the data for an unknown character: the lists have thousands of entries. For a fixed
text, `refl` under `unfolding` of the definitions works, but is slow for long ones.

## Check your work

- `bazel run //PACKAGE:NAME.dev` lists open goals in seconds to minutes, but gives no verdict. Only `bazel build` with
  exit status 0 does.
- The first build also checks Rattle's standard library, which takes about half an hour on 8 cores.
- If a goal stays open, strengthen an invariant or add a lemma. Don't weaken a contract, and don't use `unproved`,
  `proved = False` or an axiom, because then the proof says nothing.
- Rattle's own `rattle` and `antt` skills explain contracts, invariants and tactics.

## License

The library is under GPL-3.0. Tell the user if their project isn't under a compatible license, because a program that
contains the library can then not be distributed.
