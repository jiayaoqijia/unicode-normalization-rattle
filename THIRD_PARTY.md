# Third-party sources

What is new here is under the [GNU General Public License, version 3](LICENSE). This page lists what comes from
elsewhere, and whose terms still hold for it.

## The Rust crate `unicode-normalization`

By kwantam, Manish Goregaokar and the other authors of [unicode-rs](https://github.com/unicode-rs/unicode-normalization),
copyright (c) 2015 The Rust Project Developers, under the [MIT](licenses/unicode-normalization/LICENSE-MIT) or
[Apache-2.0](licenses/unicode-normalization/LICENSE-APACHE) license, as you choose
([COPYRIGHT](licenses/unicode-normalization/COPYRIGHT)). Its data is under the Unicode License v3, as the next section
says.

| Files | Follow |
|:--|:--|
| `unicode_normalization/src/lib.rt`, `quick.rt`, `char.rt` | The interface of version 0.1.26. The code is new |
| `unicode_normalization/src/tables.rt` | The data of its `src/tables.rs`, packed in another way by `tools/from_crate.py` |
| `unicode_normalization/specs/Data.antt` | The same data, as plain lists, written by `tools/from_crate.py` |
| `bench/src/times.rs` | What is timed is close to its `benches/bench.rs`. The code and the texts are new |

`tests/oracle` and `bench/rust` depend on the crate, and `cargo` downloads it.

## The Unicode Character Database

Copyright (c) 1991-2023 Unicode, Inc., under the [Unicode License v3](licenses/unicode-normalization/LICENSE-UNICODE).
This is the text that comes with the Rust crate.

| Files | Have |
|:--|:--|
| `unicode_normalization/specs/Data.antt` | Of version 18.0.0: the canonical combining classes, the decompositions and the primary composites, as the crate's script read them from `UnicodeData.txt` and `DerivedNormalizationProps.txt` |
| `unicode_normalization/src/tables.rt` | The same data, packed |

The data came by way of the Rust crate, and no file of Unicode is in this repository. A program that contains the
tables contains that data. Unicode and the Unicode Logo are registered trademarks of Unicode, Inc.

The definition in `unicode_normalization/specs/Lib.antt` follows [UAX #15](https://www.unicode.org/reports/tr15/) and
section 3.11 of the Unicode Standard. It is written anew, and quotes neither.

## Normalization elsewhere in Rattle

The [README](README.md#related-work) names other projects. Nothing here comes from them.

## The random numbers of the test

`tests/vector_test/src/cases.rs` has a linear congruential generator with the multiplier and the increment that
Donald Knuth gives for MMIX.

## Needed to build

[Rattle](https://github.com/anthropics/rattle) and its standard library are under the Apache License 2.0. They aren't
part of this repository, but a program that you build contains parts of them.
