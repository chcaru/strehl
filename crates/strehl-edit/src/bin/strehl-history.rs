//! A photograph's history from outside Rust: one JSON question on standard
//! input, one JSON answer on standard output. `--person` signs as a person.
use anyhow::{Context, Result, bail};
use std::io::Read;

fn answer() -> Result<serde_json::Value> {
    let mut person = false;
    for arg in std::env::args().skip(1) {
        match arg.as_str() {
            "--person" => person = true,
            other => bail!("{other} is not known here; there is only --person"),
        }
    }
    let mut ask = String::new();
    std::io::stdin().read_to_string(&mut ask)?;
    let ask = serde_json::from_str(&ask).context("the question is not JSON")?;
    strehl_edit::history::history_answer(&ask, person)
}

fn main() {
    let (value, code) = match answer() {
        Ok(value) => (value, 0),
        Err(error) => (serde_json::json!({"refused": format!("{error:#}")}), 3),
    };
    println!("{value}");
    std::process::exit(code);
}
