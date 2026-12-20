// Copyright 2026 The unicode-normalization-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// The cases of the test. Both programs compile this file: the oracle with the Rust crate, whose answers it writes, and
// the test with this library, whose answers it compares with the file.

use unicode_normalization::char::{
    canonical_combining_class, compose, decompose_canonical, decompose_compatible,
};
use unicode_normalization::{
    IsNormalized, UNICODE_VERSION, UnicodeNormalization, is_nfc, is_nfc_quick, is_nfd, is_nfd_quick, is_nfkc,
    is_nfkc_quick, is_nfkd, is_nfkd_quick,
};

const DIGITS: &[u8; 16] = b"0123456789ABCDEF";

fn hex(line: &mut String, c: char) {
    let code = c as u32;
    let mut shift = 24;
    while shift > 4 && code >> (shift - 4) == 0 {
        shift -= 4;
    }
    while shift > 0 {
        shift -= 4;
        line.push(DIGITS[(code >> shift & 15) as usize] as char);
    }
}

fn joined(line: &mut String, chars: impl Iterator<Item = char>) {
    line.push(' ');
    let mut is_first = true;
    for c in chars {
        if !is_first {
            line.push('+');
        }
        is_first = false;
        hex(line, c);
    }
}

fn letter(check: IsNormalized) -> char {
    match check {
        IsNormalized::Yes => 'y',
        IsNormalized::No => 'n',
        IsNormalized::Maybe => 'm',
    }
}

fn flag(is: bool) -> char {
    if is { 'y' } else { 'n' }
}

/// All that the library says of a text.
fn text(kind: &str, chars: &[char]) -> String {
    let mut line = String::from(kind);
    joined(&mut line, chars.iter().copied());
    let mut s = String::new();
    for &c in chars {
        s.push(c);
    }
    let s = s.as_str();
    joined(&mut line, s.nfc());
    joined(&mut line, s.nfd());
    joined(&mut line, s.nfkc());
    joined(&mut line, s.nfkd());
    line.push(' ');
    line.push(letter(is_nfc_quick(s.chars())));
    line.push(letter(is_nfd_quick(s.chars())));
    line.push(letter(is_nfkc_quick(s.chars())));
    line.push(letter(is_nfkd_quick(s.chars())));
    line.push(flag(is_nfc(s)));
    line.push(flag(is_nfd(s)));
    line.push(flag(is_nfkc(s)));
    line.push(flag(is_nfkd(s)));
    line
}

struct Sum(u64);

impl Sum {
    fn add(&mut self, n: u32) {
        self.0 = (self.0 ^ n as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15).rotate_left(23);
    }
}

struct Random(u64);

impl Random {
    fn below(&mut self, end: usize) -> usize {
        self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        ((self.0 >> 33) as usize) % end
    }
}

/// Characters that are often at the edge of a case: of each class, starters that compose with what is before them,
/// characters whose decomposition is long or starts with a mark, and Hangul.
const EDGES: [char; 48] = [
    'a', 'A', '\u{E0}', '\u{C5}', '\u{212B}', '\u{1EA5}', '\u{1E69}', '\u{300}', '\u{301}', '\u{302}', '\u{307}',
    '\u{323}', '\u{327}', '\u{31B}', '\u{338}', '\u{345}', '\u{315}', '\u{5B0}', '\u{64B}', '\u{344}', '\u{340}',
    '\u{F71}', '\u{F72}', '\u{F73}', '\u{F81}', '\u{915}', '\u{93C}', '\u{958}', '\u{9C7}', '\u{9BE}', '\u{9CB}',
    '\u{DD9}', '\u{DCF}', '\u{DCA}', '\u{1100}', '\u{1161}', '\u{11A7}', '\u{11A8}', '\u{AC00}', '\u{AC01}',
    '\u{FB01}', '\u{FF9E}', '\u{FF76}', '\u{FDFA}', '\u{3099}', '\u{304B}', '\u{1D15E}', '\u{113C5}',
];

pub fn all(answer: &mut dyn FnMut(String)) {
    let (major, minor, patch) = UNICODE_VERSION;
    answer(format!("version {} {} {}", major, minor, patch));

    // Every character by itself. A line only for those of which there is something to say, so the number of the others
    // is a line too.
    let mut busy: Vec<char> = Vec::new();
    let mut plain = 0;
    for code in 0..0x110000 {
        let Some(c) = char::from_u32(code) else { continue };
        let class = canonical_combining_class(c);
        let (mut canonical, mut compatible) = (Vec::new(), Vec::new());
        decompose_canonical(c, |d| canonical.push(d));
        decompose_compatible(c, |d| compatible.push(d));
        let mut line = text("char", &[c]);
        line.push_str(&format!(" {}", class));
        joined(&mut line, canonical.iter().copied());
        joined(&mut line, compatible.iter().copied());
        let mut same = String::from("char");
        for _ in 0..5 {
            joined(&mut same, [c].into_iter());
        }
        same.push_str(" yyyyyyyy 0");
        joined(&mut same, [c].into_iter());
        joined(&mut same, [c].into_iter());
        if line == same {
            plain += 1;
        } else {
            // One syllable of many is enough for the pairs below.
            if !('\u{AC00}'..='\u{D7A3}').contains(&c) || (code - 0xAC00) % 399 < 2 {
                busy.push(c);
            }
            answer(line);
        }
    }
    answer(format!("plain {}", plain));

    // Every character before each that is the second of some pair, and after each that is the first of one.
    let (mut firsts, mut seconds): (Vec<char>, Vec<char>) = (Vec::new(), Vec::new());
    for code in 0..0x110000 {
        let Some(c) = char::from_u32(code) else { continue };
        let mut parts = Vec::new();
        decompose_canonical(c, |d| parts.push(d));
        let Some(&last) = parts.last() else { continue };
        if parts.len() < 2 {
            continue;
        }
        if !seconds.contains(&last) {
            seconds.push(last);
        }
        parts.pop();
        let mut before: String = String::new();
        for &part in &parts {
            before.push(part);
        }
        for first in before.as_str().nfc() {
            if firsts.last() != Some(&first) && !firsts.contains(&first) {
                firsts.push(first);
            }
        }
    }
    let mut found = 0;
    for code in 0..0x110000 {
        let Some(c) = char::from_u32(code) else { continue };
        for &second in &seconds {
            if let Some(composite) = compose(c, second) {
                found += 1;
                if !('\u{AC00}'..='\u{D7A3}').contains(&composite) {
                    let mut line = String::from("pair");
                    joined(&mut line, [c, second, composite].into_iter());
                    answer(line);
                }
            }
        }
        for &first in &firsts {
            if let Some(composite) = compose(first, c) {
                found += 1;
                if !seconds.contains(&c) {
                    let mut line = String::from("other pair");
                    joined(&mut line, [first, c, composite].into_iter());
                    answer(line);
                }
            }
        }
    }
    answer(format!("pairs {} of {} and {}", found, firsts.len(), seconds.len()));

    // All texts of two of the characters that have a line above, with a checksum for each first character.
    for &a in &busy {
        let mut sum = Sum(0);
        for &b in &busy {
            let mut buffer = String::new();
            buffer.push(a);
            buffer.push(b);
            let s = buffer.as_str();
            for c in s.nfc() {
                sum.add(c as u32);
            }
            for c in s.nfd() {
                sum.add(c as u32);
            }
            for c in s.nfkc() {
                sum.add(c as u32);
            }
            for c in s.nfkd() {
                sum.add(c as u32);
            }
            sum.add(letter(is_nfc_quick(s.chars())) as u32);
            sum.add(letter(is_nfkc_quick(s.chars())) as u32);
            sum.add(is_nfc(s) as u32 + 2 * is_nfd(s) as u32 + 4 * is_nfkc(s) as u32 + 8 * is_nfkd(s) as u32);
        }
        let mut line = String::from("with all");
        joined(&mut line, [a].into_iter());
        line.push_str(&format!(" {}", sum.0));
        answer(line);
    }

    // All texts of three of the edge cases.
    for a in EDGES {
        for b in EDGES {
            for c in EDGES {
                answer(text("three", &[a, b, c]));
            }
        }
    }

    // Longer texts: of edge cases, of all busy characters, and with long runs of marks.
    let mut random = Random(20261220);
    for round in 0..60000 {
        let len = 4 + random.below(if round % 50 == 0 { 200 } else { 12 });
        let mut chars: Vec<char> = Vec::new();
        for _ in 0..len {
            chars.push(match round % 3 {
                0 => EDGES[random.below(48)],
                1 => busy[random.below(busy.len())],
                _ => if random.below(8) == 0 { EDGES[random.below(48)] } else { EDGES[7 + random.below(16)] },
            });
        }
        answer(text("long", &chars));
    }
    answer(text("empty", &[]));
}
