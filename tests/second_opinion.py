# Copyright 2026 The unicode-normalization-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only

"""Compares the definition in unicode_normalization/specs with the normalization of Node.js, Python and Perl.

It reads the data of specs/Data.antt, does what specs/Lib.antt says, line by line, and compares the four forms of each
character by itself and of many short texts with those that the other programs give. It uses those of the three that
are installed. If one has the definition's version of Unicode, all texts are compared. Otherwise it is only texts of
characters that it knows as assigned, since Unicode keeps their forms the same from one version to the next.

Run it as `python3 -I tests/second_opinion.py [COUNT]`, where COUNT is the number of random texts (200000 if not
given). It downloads nothing.
"""

import json
import pathlib
import random
import re
import shutil
import subprocess
import sys
import unicodedata

SPECS = pathlib.Path(__file__).parent.parent / "unicode_normalization" / "specs"
VERSION = "18.0"
COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
FORMS = ("NFD", "NFKD", "NFC", "NFKC")


def block(text, name):
    return re.search(rf"^{name} = \[(.*?)^  \]", text, re.S | re.M)[1]


DATA = (SPECS / "Data.antt").read_text(encoding="utf-8")
CLASSES = [tuple(int(x, 0) for x in t) for t in re.findall(r"\((0x[0-9A-F]+), (0x[0-9A-F]+), (\d+)\)", block(DATA, "classes"))]


def mapping(name):
    return {int(c, 16): [int(x, 16) for x in parts.split(", ")]
            for c, parts in re.findall(r"\(0x([0-9A-F]+), \[ ([0-9A-Fx, ]+) \]\)", block(DATA, name))}


CANONICAL, COMPATIBLE = mapping("canonical"), mapping("compatible")
COMPOSITIONS = {}
for second, firsts in re.findall(r"\((0x[0-9A-F]+), \[(.*?)\]\)", block(DATA, "compositions"), re.S):
    for first, composite in re.findall(r"\((0x[0-9A-F]+), (0x[0-9A-F]+)\)", firsts):
        COMPOSITIONS[(int(first, 16), int(second, 16))] = int(composite, 16)
CLASS = {}
for first, last, value in CLASSES:
    for c in range(first, last + 1):
        CLASS[c] = value


# ---- The definition of specs/Lib.antt

def ccc(c):
    return CLASS.get(c, 0)


def is_syllable(c):
    return 0xAC00 <= c < 0xD7A4


def jamo(c):
    s = c - 0xAC00
    return [0x1100 + s // 588, 0x1161 + s % 588 // 28] + ([] if s % 28 == 0 else [0x11A7 + s % 28])


def decomposition(compatibly, c):
    canonical = jamo(c) if is_syllable(c) else CANONICAL.get(c, [c])
    return COMPATIBLE.get(c, canonical) if compatibly else canonical


def decompose(compatibly, text):
    return [d for c in text for d in decomposition(compatibly, c)]


def is_reorderable(a, b):
    return 0 < ccc(b) < ccc(a)


def put(c, text):
    # put c (d ∷ text) = cond (is_reorderable c d) (d ∷ put c text) (c ∷ d ∷ text), written as a loop.
    i = 0
    while i < len(text) and is_reorderable(c, text[i]):
        i += 1
    return text[:i] + [c] + text[i:]


def order(text):
    result = []
    for c in reversed(text):
        result = put(c, result)
    return result


def hangul_composite(a, b):
    if 0x1100 <= a < 0x1113 and 0x1161 <= b < 0x1176:
        return 0xAC00 + ((a - 0x1100) * 21 + (b - 0x1161)) * 28
    if is_syllable(a) and (a - 0xAC00) % 28 == 0 and 0x11A7 < b < 0x11C3:
        return a + (b - 0x11A7)
    return None


def composite(a, b):
    p = hangul_composite(a, b)
    return p if p is not None else COMPOSITIONS.get((a, b))


def is_blocked(between, c):
    return any(ccc(b) == 0 or ccc(c) <= ccc(b) for b in between)


def compose_after(starter, between, text):
    # The recursion of compose_after, written as a loop: `done` is what is already given.
    done = []
    for c in text:
        p = None if is_blocked(between, c) else composite(starter, c)
        if p is not None:
            starter = p
        elif ccc(c) == 0:
            done += [starter] + between
            starter, between = c, []
        else:
            between = between + [c]
    return done + [starter] + between


def compose(text):
    for i, c in enumerate(text):
        if ccc(c) == 0:
            return text[:i] + compose_after(c, [], text[i + 1:])
    return list(text)


def form(name, text):
    compatibly = name in ("NFKD", "NFKC")
    decomposed = order(decompose(compatibly, text))
    return compose(decomposed) if name in ("NFC", "NFKC") else decomposed


# ---- The texts

SCALARS = [c for c in range(0x110000) if not 0xD800 <= c < 0xE000]
BUSY = sorted({c for c in CLASS} | set(CANONICAL) | set(COMPATIBLE) | {a for a, _ in COMPOSITIONS}
              | {b for _, b in COMPOSITIONS} | set(COMPOSITIONS.values())
              | {d for ds in list(CANONICAL.values()) + list(COMPATIBLE.values()) for d in ds}
              | {0x1100, 0x1112, 0x1161, 0x1175, 0x11A7, 0x11A8, 0x11C2, 0x11C3, 0xAC00, 0xAC01, 0xD7A3, 0xD7A4})
random.seed(15)
TEXTS = [[c] for c in SCALARS]
for _ in range(COUNT):
    TEXTS.append([random.choice(BUSY) if random.random() < 0.9 else random.choice(SCALARS)
                  for _ in range(random.randint(2, 9))])
OURS = {name: [form(name, text) for text in TEXTS] for name in FORMS}
print(f"the definition, Unicode {VERSION}: {len(TEXTS)} texts, {len(SCALARS)} of one character, {len(BUSY)} busy characters")


def compare(who, version, theirs, assigned):
    """`theirs` maps each form to its answers. `assigned` says whether a character is assigned in that version."""
    same_version = version.split(".")[:2] == VERSION.split(".")
    compared = differ = 0
    for i, text in enumerate(TEXTS):
        if not same_version and not all(assigned(c) for c in text):
            continue
        compared += 1
        for name in FORMS:
            if theirs[name][i] != OURS[name][i]:
                differ += 1
                if differ <= 20:
                    show = lambda t: " ".join(f"{c:04X}" for c in t)
                    print(f"  {name} of {show(text)}: {show(OURS[name][i])} here, {show(theirs[name][i])} in {who}")
    print(f"{who}, Unicode {version}: {compared} texts, {differ} differences")


compare("Python " + sys.version.split()[0], unicodedata.unidata_version,
        {name: [[ord(x) for x in unicodedata.normalize(name, "".join(map(chr, text)))] for text in TEXTS]
         for name in FORMS},
        lambda c: unicodedata.category(chr(c)) != "Cn")

NODE = r"""
const lines = require("fs").readFileSync(0, "utf8").split("\n").filter(l => l);
const out = [process.versions.unicode];
for (const line of lines) {
    const s = String.fromCodePoint(...line.split(" ").map(x => parseInt(x, 16)));
    out.push(["NFD", "NFKD", "NFC", "NFKC"].map(f => [...s.normalize(f)].map(x => x.codePointAt(0).toString(16)).join(" ")).join(","));
}
const assigned = [];
for (let c = 0; c < 0x110000; c++) {
    if (c >= 0xd800 && c < 0xe000) continue;
    assigned.push(/\p{Unassigned}/u.test(String.fromCodePoint(c)) ? 0 : 1);
}
out.push(assigned.join(""));
process.stdout.write(out.join("\n"));
"""
PERL = r"""
use strict; use warnings; no warnings 'utf8'; use Unicode::UCD; use Unicode::Normalize;
print Unicode::UCD::UnicodeVersion(), "\n";
while (my $line = <STDIN>) {
    chomp $line;
    my $s = join "", map { chr hex } split / /, $line;
    print join(",", map { join " ", map { sprintf "%x", ord } split //, $_ } (NFD($s), NFKD($s), NFC($s), NFKC($s))), "\n";
}
my @assigned;
for my $c (0 .. 0x10FFFF) {
    next if $c >= 0xD800 && $c < 0xE000;
    push @assigned, (chr($c) =~ /\p{Unassigned}/ ? 0 : 1);
}
print join("", @assigned), "\n";
"""
given = "\n".join(" ".join(f"{c:x}" for c in text) for text in TEXTS) + "\n"
for who, command in (("Node.js", ["node", "-e", NODE]), ("Perl", ["perl", "-e", PERL])):
    if not shutil.which(command[0]):
        print(f"{who} isn't installed")
        continue
    lines = subprocess.run(command, input=given, capture_output=True, text=True, check=True).stdout.split("\n")
    version, answers, flags = lines[0], lines[1:len(TEXTS) + 1], lines[len(TEXTS) + 1]
    assigned = dict(zip(SCALARS, (flag == "1" for flag in flags)))
    theirs = {name: [[int(x, 16) for x in a.split(",")[k].split()] for a in answers] for k, name in enumerate(FORMS)}
    compare(who, version, theirs, assigned.__getitem__)
