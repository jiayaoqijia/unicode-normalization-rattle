# What the proofs show

Rattle checks a proof about each program that it builds. This page says what the proofs here claim, what they rest on
and what they leave open. Rattle's own [threat
model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
has the details.

## What is proved

**Each function gives exactly what the definition says.** The contracts are in
[`unicode_normalization/src`](unicode_normalization/src), and the definition is in
[`unicode_normalization/specs/Lib.antt`](unicode_normalization/specs/Lib.antt): full decomposition, canonical ordering
and canonical composition, as UAX #15 and section 3.11 of the Unicode Standard define them, over the data of
[`specs/Data.antt`](unicode_normalization/specs/Data.antt).

- `is_nfc`, `is_nfd`, `is_nfkc` and `is_nfkd` say true exactly when the form of the text is the text.
- Each step of an iterator from `nfc()`, `nfd()`, `nfkc()` or `nfkd()` keeps the promise of
  [`specs/Iterating.antt`](unicode_normalization/specs/Iterating.antt): what it has given, and what it will still
  give, are together the form of what it has read. So a whole run gives the form of its whole source, and over a
  `&str`, the form of its characters (`run-form` and `chars-run` in
  [`specs/Laws/Runs.antt`](unicode_normalization/specs/Laws/Runs.antt)).
- The quick checks give `Yes` only for texts in the form, and `No` only for texts that aren't.
- `canonical_combining_class`, `compose`, `decompose_canonical` and `decompose_compatible` give the class, the primary
  composite and the decomposition of the definition, for every `char`.

**Laws that a reader can check without trusting the details of the definition**, in
[`specs/Laws.antt`](unicode_normalization/specs/Laws.antt): normalizing twice gives the same as once; texts are
canonically equivalent (have the same NFD) exactly when they have the same NFC; the form of valid UTF-8 encodes to valid
UTF-8. Some of these need facts of the data: that the characters of each decomposition don't decompose further and
are in canonical order, and that each primary composite decomposes into the decompositions of its two parts. The
checker computes those over the data, in
[`specs/Laws/Tables.antt`](unicode_normalization/specs/Laws/Tables.antt).

**The calls never panic.** The `&str` functions and the iterators over `&str` always end. Over another iterator, a
call ends if that iterator's `next` does and if it runs out, as the contracts say.

**Every program that Bazel builds here has no undefined behaviour, whatever its input.** Those are the ones in
`example`, `tests/vector_test` and `bench`. None reads or writes out of bounds, or uses freed or uninitialised memory.

- The proof covers a program with every crate below it, and with Rattle's standard library.
- It reaches down to the x86-64 executable.
- No crate has `unsafe` code, calls foreign code, sets `proved = False`, lists modules as `unproved` or adds an axiom.

A program of yours that uses the library needs its own build, and gets its own proof.

## What is not proved

| Question | What there is instead |
|:--|:--|
| Is the data that of Unicode 18.0.0? | It comes from the Rust crate's tables. The definition agrees with Node.js 26.15.1, which has Unicode 18.0, for every character and 200,000 random texts |
| Is the definition what UAX #15 says? | It is short enough to read beside the standard, and the laws above hold for it. The comparison with Node.js tests it too |
| Is it fast? | [Benchmarks](README.md#benchmarks), and nothing is proved |
| Does the time depend on the data? | Yes, on the text |
| Does it behave as the Rust crate does? | The answers are the same for 196,907 lines of cases. The contracts say nothing of the crate |
| Is `UNICODE_VERSION` right? | The test compares it with that of the Rust crate. It has no contract |
| How much memory does an iterator keep? | Nothing. It keeps one segment, which can be as long as the text |
| Can a program run out of memory or stack? | Nothing. Either one ends the program, and the theorem allows that |

## What the proofs rest on

- **The data.** It is data, and nothing proves it. If an entry is wrong, then the proof is of the wrong thing.
- **The definition and the contracts.** A proof shows that the code does what they say, not that they say what you
  want.
- **AnTT**, which checks the proofs. It is new.
- **Rattle's front end**, which turns the source into the form that the proofs are about. It isn't proved correct, and
  is known to compile some programs wrongly. Such a program still gets its proof, but of something other than what the
  source says. The tests run a program that was proved, so they would show a wrong result.
- **The definitions**: what that form means, the logic, and the contracts of the standard library.
- **The machine model**: an x86-64-v3 processor and Linux, as Rattle describes them.
- **The build**: Rattle's own executable, Bazel and its caches.

## Known problems

- Rattle is a research preview. Its authors list known holes, such as stale proof caches, and expect more.
- The proofs were checked with commit `3237c1496` of Rattle only, and on one kind of machine.
- The last check used Bazel's disk cache from earlier builds.

## Check it yourself

The [quickstart](README.md#quickstart) has the steps. Trust Bazel's exit status: `bazel build //...` ends with 0 only
if every proof was accepted. If any axiom was used, Rattle prints it and lists it in `NAME.verdict.axioms`. There
should be none.
