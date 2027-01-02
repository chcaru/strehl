//! A photograph's history from outside Rust: one JSON question on standard
//! input, one JSON answer on standard output. `--person` signs as a person.
//! `--serves` asks nothing of a history: it says what the program answers.
use anyhow::{Context, Result, bail};
use std::io::Read;

fn answer() -> Result<serde_json::Value> {
    let mut person = false;
    for arg in std::env::args().skip(1) {
        match arg.as_str() {
            "--person" => person = true,
            "--serves" => return Ok(strehl_edit::history::history_serves()),
            other => bail!("{other} is not known here; there are --person and --serves"),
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
        Err(error) => (strehl_edit::history::history_refusal(&error), 3),
    };
    println!("{value}");
    std::process::exit(code);
}
