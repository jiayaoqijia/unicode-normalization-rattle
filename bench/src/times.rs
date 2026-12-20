// Copyright 2026 The unicode-normalization-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// Times the normalization forms and the checks on texts in several languages. This file also compiles against the Rust
// crate `unicode-normalization`, with which it compares: see README.md.

use std::hint::black_box;
use std::time::Instant;
use unicode_normalization::{UnicodeNormalization, is_nfc, is_nfd, is_nfkc, is_nfkd};

const RUNS: usize = 41;
const CHARS: usize = 20000;

const TEXTS: [(&str, &str); 8] = [
    ("English", "The library was quiet on Sunday, and nobody noticed that 3 of the 12 lamps had gone out. "),
    ("French", "L'été dernier, l'élève a rêvé d'une île où même les forêts étaient très étranges, là-bas. "),
    ("Vietnamese", "Buổi sáng hôm ấy trời mưa, những đứa trẻ vẫn chạy ra đường để đến trường thật sớm. "),
    ("Greek", "Το πρωί ο ήλιος έλαμπε πάνω από τη θάλασσα και οι ψαράδες γύριζαν στο λιμάνι. "),
    ("Hindi", "सुबह की धूप में बच्चे नदी के किनारे खेल रहे थे और उनकी माँ उन्हें देख रही थी। "),
    ("Korean", "아침에 비가 내렸지만 아이들은 우산을 쓰고 학교까지 걸어갔습니다. "),
    ("Japanese", "朝の雨はすぐに止み、子供たちは川のそばで遊んでいました。ガラスの窓が光る。 "),
    ("Arabic", "كانَ الصَّباحُ هادِئًا، وَجَلَسَ الأَوْلادُ قُرْبَ النَّهْرِ يَقْرَؤونَ كِتابًا. "),
];

fn repeated(part: &str) -> (String, usize) {
    let mut text = String::new();
    let mut count = 0;
    while count < CHARS {
        text.push_str(part);
        count += part.chars().count();
    }
    (text, count)
}

fn best(count: usize, mut run: impl FnMut() -> u64) -> u64 {
    let mut least = u64::MAX;
    for _ in 0..RUNS {
        let start = Instant::now();
        black_box(run());
        least = least.min(start.elapsed().as_nanos() as u64);
    }
    least * 1000 / count as u64
}

fn show(name: &str, input: &str, what: &str, time: u64) {
    println!("{:<11} {:<4} {:<8} {:>4}.{:03} ns a character", name, input, what, time / 1000, time % 1000);
}

macro_rules! sum {
    ($text:expr, $form:ident) => {{
        let mut sum = 0u64;
        for c in black_box($text).$form() {
            sum = sum.wrapping_add(c as u64);
        }
        sum
    }};
}

fn one(name: &str, input: &str, text: &str) {
    let count = text.chars().count();
    show(name, input, "nfc", best(count, || sum!(text, nfc)));
    show(name, input, "nfd", best(count, || sum!(text, nfd)));
    show(name, input, "nfkc", best(count, || sum!(text, nfkc)));
    show(name, input, "nfkd", best(count, || sum!(text, nfkd)));
    show(name, input, "is_nfc", best(count, || is_nfc(black_box(text)) as u64));
    show(name, input, "is_nfd", best(count, || is_nfd(black_box(text)) as u64));
    show(name, input, "is_nfkc", best(count, || is_nfkc(black_box(text)) as u64));
    show(name, input, "is_nfkd", best(count, || is_nfkd(black_box(text)) as u64));
    show(name, input, "collect", best(count, || black_box(text).nfc().collect::<String>().len() as u64));
}

pub fn all() {
    for (name, part) in TEXTS {
        let (text, _) = repeated(part);
        let composed: String = text.as_str().nfc().collect();
        let decomposed: String = text.as_str().nfd().collect();
        one(name, "NFC", &composed);
        if composed != decomposed {
            one(name, "NFD", &decomposed);
        }
    }
}
