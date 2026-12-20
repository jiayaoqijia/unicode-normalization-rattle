// Copyright 2026 The unicode-normalization-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// Compares this library's answers with the file named on the command line, which tests/oracle wrote with the Rust crate.

mod cases;

fn main() {
    let path = match std::env::args().nth(1) {
        Some(path) => path,
        None => {
            println!("name the file that tests/oracle wrote");
            std::process::exit(2);
        }
    };
    let data = match std::fs::read_to_string(&path) {
        Ok(data) => data,
        Err(error) => {
            println!("can't read {}: {}", path, error);
            std::process::exit(2);
        }
    };
    let mut lines = data.as_str().lines();
    let (mut count, mut failed) = (0u64, 0u64);
    cases::all(&mut |line| {
        count += 1;
        let expected = lines.next().unwrap_or("(nothing)");
        if line.as_str() != expected {
            failed += 1;
            if failed <= 20 {
                println!("here: {}\nRust: {}", line, expected);
            }
        }
    });
    while let Some(line) = lines.next() {
        failed += 1;
        println!("only in the file: {}", line);
    }
    println!("{} answers compared, {} differ from the Rust crate", count, failed);
    if failed > 0 {
        std::process::exit(1);
    }
}
