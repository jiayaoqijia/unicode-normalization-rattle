#!/usr/bin/env python3
# Copyright 2026 The unicode-normalization-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only
"""Makes the lists of the definition and the packed tables of the code from the tables of the Rust crate.

    python3 -I tools/from_crate.py PATH/TO/unicode-normalization-0.1.26/src/tables.rs

It writes unicode_normalization/specs/Data.antt and unicode_normalization/src/tables.rt. Nothing has to trust it: the
proof checker compares the two files, and tests compare the results with the Rust crate.
"""

import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "unicode_normalization")

S_BASE, L_BASE, V_BASE, T_BASE, S_COUNT = 0xAC00, 0x1100, 0x1161, 0x11A7, 11172

# The rows of the code's tables. A block has 64 characters, and no character past HIGHEST has a row.
BLOCK = 64
HIGHEST = 0x30000
LEN, HANGUL, JOINS, NO, MAYBE, MARK_FIRST, OFFSET = 8, 1 << 13, 1 << 14, 1 << 15, 1 << 16, 1 << 17, 18

SLOTS = 1024
KEY, FIRST, SECOND = 0x9E3779B1, 0x9E3779B9, 0x85EBCA6B


# ---- Reading the crate's tables


def read(text):
    def const(name):
        return re.search(r"const %s: [^=]*= &\[(.*?)\n\];" % name, text, re.S).group(1)

    def decompositions(name):
        pool = [int(x, 16) for x in re.findall(r"\\u\{([0-9A-Fa-f]+)\}", const(name + "_CHARS"))]
        row = r"\((0x[0-9A-Fa-f]+), \((0x[0-9A-Fa-f]+|\d+), (0x[0-9A-Fa-f]+|\d+)\)\)"
        found = {}
        for key, start, count in re.findall(row, const(name + "_KV")):
            start, count = int(start, 0), int(count, 0)
            found[int(key, 16)] = pool[start : start + count]
        return dict(sorted(found.items()))

    classes = {}
    for word in re.findall(r"0x[0-9A-Fa-f]+", const("CANONICAL_COMBINING_CLASS_KV")):
        classes[int(word, 16) >> 8] = int(word, 16) & 0xFF
    pairs = {}
    for key, composite in re.findall(r"\((0x[0-9A-Fa-f]+), '\\u\{([0-9A-Fa-f]+)\}'\)", const("COMPOSITION_TABLE_KV")):
        pairs[int(key, 16) >> 16, int(key, 16) & 0xFFFF] = int(composite, 16)
    start = text.index("fn composition_table_astral")
    astral = text[start : text.index("\n}\n", start)]
    char = r"'\\u\{([0-9A-Fa-f]+)\}'"
    for a, b, composite in re.findall(r"\(%s, %s\) => Some\(%s\)" % (char, char, char), astral):
        pairs[int(a, 16), int(b, 16)] = int(composite, 16)
    version = re.search(r"UNICODE_VERSION: \(u8, u8, u8\) = \((\d+), (\d+), (\d+)\)", text).groups()
    canonical = decompositions("CANONICAL_DECOMPOSED")
    compatible = decompositions("COMPATIBILITY_DECOMPOSED")
    assert all(canonical.get(c) != d for c, d in compatible.items())
    return version, dict(sorted(classes.items())), canonical, compatible, pairs


# ---- The definition, for what the rows need


class Unicode:
    def __init__(self, classes, canonical, compatible, pairs):
        self.classes, self.canonical, self.compatible, self.pairs = classes, canonical, compatible, pairs
        self.seconds = {b for _, b in pairs} | set(range(V_BASE, V_BASE + 21)) | set(range(T_BASE + 1, T_BASE + 28))

    def ccc(self, c):
        return self.classes.get(c, 0)

    def decomposition(self, k, c):
        if S_BASE <= c < S_BASE + S_COUNT:
            s = c - S_BASE
            return [L_BASE + s // 588, V_BASE + s % 588 // 28] + ([T_BASE + s % 28] if s % 28 else [])
        return self.compatible.get(c) if k and c in self.compatible else self.canonical.get(c, [c])

    def pair(self, a, b):
        if L_BASE <= a < L_BASE + 19 and V_BASE <= b < V_BASE + 21:
            return S_BASE + ((a - L_BASE) * 21 + b - V_BASE) * 28
        if S_BASE <= a < S_BASE + S_COUNT and (a - S_BASE) % 28 == 0 and T_BASE < b < T_BASE + 28:
            return a + b - T_BASE
        return self.pairs.get((a, b))

    def compose(self, text):
        out, last, starter = [], 0, None
        for c in text:
            k = self.ccc(c)
            if starter is not None and (len(out) == starter + 1 or last < k):
                composite = self.pair(out[starter], c)
                if composite is not None:
                    out[starter] = composite
                    continue
            if k == 0:
                starter = len(out)
            out.append(c)
            last = k
        return out


# ---- Writing


def wrapped(items, indent, width=120):
    line, lines = indent, []
    for item in items:
        if len(line) + len(item) + 2 > width and line != indent:
            lines.append(line.rstrip())
            line = indent
        line += item + ", "
    return "\n".join(lines + [line.rstrip()])


def antt_list(items):
    body = wrapped(items, "    ")
    return "[\n" + body[:-1] + "\n  ]"


def number(c):
    return "0x%04X" % c


def runs(classes):
    found = []
    for c, k in classes.items():
        if found and found[-1][1] + 1 == c and found[-1][2] == k:
            found[-1][1] = c
        else:
            found.append([c, c, k])
    return found


HEAD = """%s Copyright 2026 The unicode-normalization-rattle Authors
%s SPDX-License-Identifier: GPL-3.0-only AND (MIT OR Apache-2.0) AND Unicode-3.0

"""


def data(version, unicode):
    def mapping(table):
        return antt_list("(%s, [ %s ])" % (number(c), ", ".join(map(number, d))) for c, d in table.items())

    by_second = {}
    for (a, b), composite in sorted(unicode.pairs.items(), key=lambda it: (it[0][1], it[0][0])):
        by_second.setdefault(b, []).append("(%s, %s)" % (number(a), number(composite)))
    groups = []
    for b, firsts in by_second.items():
        groups.append("    (%s, [\n%s\n    ])" % (number(b), wrapped(firsts, "      ")[:-1]))
    return (
        HEAD % ("--", "--")
        + """-- The data of Unicode %s.%s.%s that the definition needs, taken from the tables of the Rust crate
-- unicode-normalization 0.1.26 by `tools/from_crate.py`. Each list is in order.

from Prim.Native.Nat use ℕ
from std.List use List, [], ◌∷◌

-- Canonical_Combining_Class. All characters from the first to the second have this class, and those in no range have 0.
unfoldable pub classes : List (ℕ × ℕ × ℕ)
classes = %s

-- The canonical decomposition of a character, as far as it goes. A character that isn't here has none.
unfoldable pub canonical : List (ℕ × List ℕ)
canonical = %s

-- The compatibility decomposition, as far as it goes. Here are only those that differ from the canonical one.
unfoldable pub compatible : List (ℕ × List ℕ)
compatible = %s

-- The primary composites. After each second character are the first ones that it composes with, and what they give.
unfoldable pub compositions : List (ℕ × List (ℕ × ℕ))
compositions = [
%s
  ]
"""
        % (
            *version,
            antt_list("(%s, %s, %d)" % (number(a), number(b), k) for a, b, k in runs(unicode.classes)),
            mapping(unicode.canonical),
            mapping(unicode.compatible),
            ",\n".join(groups),
        )
    )


def rows(unicode, k):
    """The index, the blocks and the pool for one kind of decomposition."""
    pool, index, blocks = [], [], []

    def row(c):
        d = unicode.decomposition(k, c)
        is_syllable = S_BASE <= c < S_BASE + S_COUNT
        word = unicode.ccc(c)
        normal = unicode.compose(d)
        word |= JOINS * (unicode.ccc(d[0]) != 0 or d[0] in unicode.seconds)
        word |= MARK_FIRST * (unicode.ccc(d[0]) != 0)
        word |= NO * (normal != [c])
        word |= MAYBE * (normal == [c] and d[0] in unicode.seconds)
        if is_syllable:
            word |= HANGUL
        elif d != [c]:
            word |= len(d) << LEN | len(pool) << OFFSET
            pool.extend(d)
        return word

    for base in range(0, HIGHEST, BLOCK):
        block = [row(c) for c in range(base, base + BLOCK)]
        if block not in blocks:
            blocks.append(block)
        index.append(blocks.index(block))
    assert all(row(c) == 0 for c in range(HIGHEST, 0x110000)) and len(pool) < 1 << (32 - OFFSET)
    return index, blocks, pool


def hashed(pairs):
    """Two steps find a pair: the first slot gives a multiplier, and with it the key gives the second slot."""
    word = 0xFFFFFFFF
    key = lambda a, b: (a * KEY + b) & word
    assert len({key(a, b) for a, b in pairs}) == len(pairs)
    buckets = {}
    for (a, b), composite in pairs.items():
        buckets.setdefault((key(a, b) * FIRST & word) >> 22, []).append((a, b, composite))
    salts, slots = [0] * SLOTS, [None] * SLOTS
    for at, bucket in sorted(buckets.items(), key=lambda it: (-len(it[1]), it[0])):
        for salt in range(1 << 16):
            places = [(key(a, b) * ((SECOND + 2 * salt) & word) & word) >> 22 for a, b, _ in bucket]
            if len(set(places)) == len(places) and all(slots[p] is None for p in places):
                break
        else:
            raise SystemExit("no salt found")
        salts[at] = salt
        for place, entry in zip(places, bucket):
            slots[place] = entry
    # An empty slot gets a pair that is in another slot too. So whatever a slot says is true.
    filler = min((a, b, composite) for (a, b), composite in pairs.items())
    return salts, [entry or filler for entry in slots]


def tables(version, unicode):
    def char(c):
        return "'\\u{%X}'" % c

    def kind(name, what, k):
        index, blocks, pool = rows(unicode, k)
        rows_in_order = [row for block in blocks for row in block]
        pairs = [low | high << 32 for low, high in zip(rows_in_order[::2], rows_in_order[1::2])]
        assert max(len(index), len(pairs), len(pool)) <= 10000, "the proof checker sees no static that is longer"
        return """
/// The %s: the block of each 64 characters.
pub(crate) static %s_INDEX: [u16; %d] = [
%s
];

/// The rows of one block after the other, two in each number. The first one has the lower bits.
pub(crate) static %s_ROWS: [u64; %d] = [
%s
];

/// The decompositions, one after the other.
pub(crate) static %s_POOL: [char; %d] = [
%s
];
""" % (
            what,
            name,
            len(index),
            wrapped(map(str, index), "    "),
            name,
            len(pairs),
            wrapped(("0x%X" % w if w > 9 else "%d" % w for w in pairs), "    "),
            name,
            len(pool),
            wrapped(map(char, pool), "    "),
        )

    salts, slots = hashed(unicode.pairs)
    return (
        HEAD % ("//", "//")
        + """//! The tables for Unicode %s.%s.%s, made by `tools/from_crate.py`. The proof checker compares them with `specs/Data.antt`.

/// The version of Unicode whose data this is.
pub const UNICODE_VERSION: (u8, u8, u8) = (%s, %s, %s);
"""
        % (*version, *version)
        + kind("CANONICAL", "canonical decompositions", False)
        + kind("COMPATIBLE", "compatibility decompositions", True)
        + """
/// For each slot of a pair's first hash, what its second hash needs.
pub(crate) static SALTS: [u16; %d] = [
%s
];

/// Pairs of characters and what they compose to.
pub(crate) static PAIRS: [(char, char, char); %d] = [
%s
];
"""
        % (
            SLOTS,
            wrapped(map(str, salts), "    "),
            SLOTS,
            wrapped(("(%s, %s, %s)" % tuple(map(char, entry)) for entry in slots), "    "),
        )
    )


def main():
    version, classes, canonical, compatible, pairs = read(open(sys.argv[1], encoding="utf-8").read())
    unicode = Unicode(classes, canonical, compatible, pairs)
    with open(os.path.join(ROOT, "specs", "Data.antt"), "w", encoding="utf-8") as out:
        out.write(data(version, unicode))
    with open(os.path.join(ROOT, "src", "tables.rt"), "w", encoding="utf-8") as out:
        out.write(tables(version, unicode))


if __name__ == "__main__":
    main()
