//! Review of qf-lightwarn: a checker's journal replayed line by line, and the live line each time it changes: what the
//! capture view would have said, and when.
//!
//!     review-lightwarn-replay <journal.jsonl> [cut-gains]
//!
//! Built as an example of `strehl-cli` on the lane's commit (222f5b67b). The desktop computes the same words from the
//! same lines (`capture-follow.rs`, `JournalReader::take`).
use serde_json::Value;
use strehl_cli::light_check;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let text = std::fs::read_to_string(&args[1]).unwrap();
    let cut = args.get(2).is_some_and(|a| a == "cut-gains");
    let mut lines: Vec<Value> = Vec::new();
    let mut last = String::new();
    for l in text.lines() {
        let Ok(mut v) = serde_json::from_str::<Value>(l) else {
            continue;
        };
        if v["light"].is_null() {
            continue;
        }
        if cut {
            v.as_object_mut().unwrap().remove("gains");
        }
        let plane = v["plane"].clone();
        lines.push(v);
        let words = light_check::reading_of(lines.iter(), None)
            .live_words()
            .unwrap_or_else(|| "(nothing)".into());
        if words != last {
            println!("after plane {plane:>4}: {words}");
            last = words;
        }
    }
    let r = light_check::reading_of(lines.iter(), None);
    println!("end: {}", light_check::summary_line(&r));
    println!(
        "checks: {}",
        r.words()
            .or_else(|| light_check::steady_words(&r, None))
            .unwrap_or_default()
    );
}
