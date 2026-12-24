use std::collections::BTreeSet;
use std::path::Path;

use super::*;

/// The crates the engine is made of. The desktop (strehl-ui) sets switches; the names only it reads are its own.
const ENGINE: [&str; 8] = [
    "strehl-cli",
    "strehl-core",
    "strehl-gpu",
    "strehl-raw",
    "strehl-raw-codec",
    "strehl-edit",
    "strehl-plugin",
    "strehl-inference",
];

/// Every `STREHL_*` name in the code (not the comments) of Rust source text.
fn names_in(text: &str, into: &mut BTreeSet<String>) {
    for line in text.lines() {
        let code = line.trim_start();
        if code.starts_with("//") {
            continue;
        }
        for (at, _) in code.match_indices("STREHL_") {
            let name: String = code[at..]
                .chars()
                .take_while(|c| c.is_ascii_uppercase() || c.is_ascii_digit() || *c == '_')
                .collect();
            if name != "STREHL_" {
                into.insert(name);
            }
        }
    }
}

fn walk(dir: &Path, into: &mut BTreeSet<String>) {
    let Ok(entries) = std::fs::read_dir(dir) else {
        return;
    };
    for path in entries.map(|e| e.unwrap().path()) {
        if path.is_dir() {
            walk(&path, into);
        } else if path.extension().is_some_and(|e| e == "rs")
            && !path
                .file_name()
                .unwrap()
                .to_string_lossy()
                .starts_with("switches-tests")
        {
            names_in(&std::fs::read_to_string(&path).unwrap(), into);
        }
    }
}

fn unregistered(found: &BTreeSet<String>) -> Vec<String> {
    let held = held();
    found
        .iter()
        .filter(|n| !held.contains(*n))
        .cloned()
        .collect()
}

fn held() -> BTreeSet<String> {
    let r = register();
    r.switches
        .iter()
        .map(|s| s.name.clone())
        .chain(r.others.iter().map(|(n, _)| n.clone()))
        .collect()
}

#[test]
fn every_name_the_engine_reads_is_registered_and_no_entry_is_stale() {
    let crates = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
    let mut found = BTreeSet::new();
    for name in ENGINE {
        assert!(crates.join(name).is_dir(), "{name} has moved");
        walk(&crates.join(name), &mut found);
    }
    assert!(found.len() > 250, "the scan found only {}", found.len());
    let missing = unregistered(&found);
    assert!(
        missing.is_empty(),
        "not in crates/strehl-cli/src/switches.toml: {missing:?}. Give each a table there (what, stage, values, \
         default, rung, record), or a line under [not-switches] with the reason."
    );
    let stale: Vec<String> = held().into_iter().filter(|n| !found.contains(n)).collect();
    assert!(
        stale.is_empty(),
        "in switches.toml, but no longer in the sources: {stale:?}"
    );
}

#[test]
fn the_scan_sees_a_new_read_and_leaves_comments_alone() {
    let mut found = BTreeSet::new();
    names_in(
        "// STREHL_IN_A_COMMENT\nlet on = std::env::var(\"STREHL_NEW_IDEA\").is_ok();\nx.starts_with(\"STREHL_\");",
        &mut found,
    );
    assert_eq!(unregistered(&found), ["STREHL_NEW_IDEA"]);
}

#[test]
fn the_register_is_whole() {
    let r = parse(TEXT).unwrap();
    let mut words = BTreeSet::new();
    for s in &r.switches {
        assert!(words.insert(s.word.clone()), "{} is used twice", s.word);
        assert!(!s.what.is_empty() && !s.record.is_empty(), "{}", s.name);
        for v in &s.shipped {
            s.takes(v).unwrap();
        }
    }
}

#[test]
fn a_word_and_a_name_find_the_same_switch() {
    assert_eq!(find("haze").unwrap().name, "STREHL_PYRAMID_COARSE_EVIDENCE");
    assert_eq!(find("STREHL_PYRAMID_COARSE_EVIDENCE").unwrap().word, "haze");
}

#[test]
fn values_are_checked_and_marked() {
    let ring = check("glint_ring", "layer", Stage::Merge).unwrap();
    assert_eq!(ring.marks("layer"), ["NOT TIMED"]);
    assert_eq!(ring.marks("lowpass"), ["default"]);
    assert!(ring.debts("lowpass").is_empty() && !ring.debts("layer").is_empty());
    assert_eq!(
        find("haze").unwrap().marks("relative-contrast"),
        ["NOT CLEARED", "NOT TIMED"]
    );
    assert_eq!(find("pixel_shift").unwrap().marks("remosaic"), ["default"]);
    let core = find("glint_layer_core").unwrap();
    assert_eq!(core.marks("8.0"), ["default"]);
    core.takes("12").unwrap();
    for bad in ["1", "65", "eight", "", "NaN"] {
        assert!(core.takes(bad).is_err(), "{bad:?}");
    }
    let two = find("pyramid_coarse_evidence_contrast").unwrap();
    two.takes("0.04,0.08").unwrap();
    assert!(two.takes("0.04").is_err() && two.takes("0.04,x").is_err());
}

#[test]
fn a_refusal_says_what_to_do() {
    let said = |r: Result<&'static Switch>| format!("{:#}", r.unwrap_err());
    let typo = said(check("glint_rnig", "layer", Stage::Merge));
    assert!(
        typo.contains("no switch called glint_rnig") && typo.contains("glint_ring"),
        "{typo}"
    );
    let bad = said(check("glint_ring", "layers", Stage::Merge));
    assert!(bad.contains("lowpass, or layer, or min"), "{bad}");
    let late = said(check("tone_ground", "off", Stage::Merge));
    assert!(
        late.contains("after the merge") && late.contains("[engine.settings]"),
        "{late}"
    );
    let machine = said(check("decode_threads", "4", Stage::Merge));
    assert!(machine.contains("not a machine"), "{machine}");
    let test_only = said(check("STREHL_FREEZE_IDS", "1", Stage::Merge));
    assert!(test_only.contains("is no switch"), "{test_only}");
}
