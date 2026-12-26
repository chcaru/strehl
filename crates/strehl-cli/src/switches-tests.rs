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
    assert_eq!(ring.marks("layer"), ["NOT CLEARED", "NOT TIMED"]);
    assert_eq!(ring.marks("lowpass"), ["default"]);
    assert!(ring.debts("lowpass").is_empty() && !ring.debts("layer").is_empty());
    assert_eq!(
        find("haze").unwrap().marks("relative-contrast"),
        ["NOT CLEARED", "NOT TIMED"]
    );
    let from = check("haze_from", "1", Stage::Merge).unwrap();
    assert_eq!(from.name, strehl_core::pyramid::COARSE_EVIDENCE_FINEST_ENV);
    assert_eq!(from.marks("1"), ["NOT CLEARED", "NOT TIMED"]);
    assert_eq!(from.marks("2"), ["default"]);
    assert!(from.takes("3").is_err() && from.takes("0").is_err());
    let pits = check("pits", "two-reads", Stage::Merge).unwrap();
    assert_eq!(pits.name, strehl_core::pyramid::PITS_ENV);
    assert_eq!(pits.marks("two-reads"), ["NOT CLEARED", "NOT TIMED"]);
    assert_eq!(pits.marks("off"), ["default"]);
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

/// The six rungs that the first review found wrong, and two that this lane found after it.
#[test]
fn the_reviewed_rungs_hold() {
    for word in ["strikes", "hot_sites"] {
        let s = find(word).unwrap();
        assert_eq!(
            s.marks(&s.values[1]),
            ["NOT CLEARED"],
            "{word} has been timed"
        );
        assert!(s.source.as_ref().unwrap().contains("integration.md 46"));
        assert!(!s.debts(&s.values[1]).iter().any(|d| d.contains("rule 51")));
    }
    for word in ["glint_ring", "glint_layer_rim"] {
        let s = find(word).unwrap();
        assert_eq!((s.rung, s.timed), (Rung::NotCleared, false), "{word}");
    }
    assert_eq!(find("fix_halo").unwrap().rung, Rung::Refused);
    for word in [
        "align_census_plant",
        "lighting_from_dump",
        "lighting_dump_groups",
    ] {
        assert_eq!(find(word).unwrap().rung, Rung::Experiment, "{word}");
    }
    assert!(
        find("defect_map")
            .unwrap()
            .marks("d.json")
            .contains(&"NOT CLEARED")
    );
}

/// A switch that waits says whether it was timed and where that was read, and one rule separates the two rungs.
#[test]
fn a_waiting_switch_must_say_all_of_it() {
    let one = |lines: &str| {
        let text = format!(
            "[STREHL_X]\nwhat = \"x\"\nstage = \"merge\"\nvalues = [\"off\", \"on\"]\ndefault = \"off\"\nrecord = \"r\"\n{lines}"
        );
        parse(&text).map(|r| r.switches[0].clone())
    };
    let said = |lines: &str| format!("{:#}", one(lines).unwrap_err());
    assert!(
        said("rung = \"not-cleared\"\nowed = [\"a\"]\nsource = \"s\"")
            .contains("say whether it was timed")
    );
    assert!(
        said("rung = \"not-cleared\"\nowed = [\"a\"]\ntimed = false")
            .contains("where its rung was read")
    );
    assert!(
        said("rung = \"not-timed\"\nowed = [\"a\"]\ntimed = false\nsource = \"s\"")
            .contains("exactly when")
    );
    assert!(said("rung = \"not-cleared\"\ntimed = false\nsource = \"s\"").contains("exactly when"));
    assert!(said("rung = \"not-timed\"\ntimed = true\nsource = \"s\"").contains("that is cleared"));
    // Where nobody says, it was not timed.
    assert_eq!(
        one("rung = \"refused\"").unwrap().marks("on"),
        ["REFUSED AS A DEFAULT", "NOT CLEARED", "NOT TIMED"]
    );
    let timings = one("rung = \"not-timed\"\ntimed = false\nsource = \"s\"").unwrap();
    assert_eq!(timings.marks("on"), ["NOT TIMED"]);
    assert_eq!(timings.debts("on"), ["timings with peak memory (rule 51)"]);
}

/// A mark in capitals and a debt always stand together, for every switch of the register.
#[test]
fn every_value_that_does_not_ship_has_a_debt() {
    for s in &register().switches {
        let odd = if s.values.is_empty() {
            vec!["17.31".to_string()]
        } else {
            s.values.clone()
        };
        for v in &odd {
            let marked = s.marks(v).iter().any(|m| m.starts_with("NOT"));
            assert_eq!(marked, !s.debts(v).is_empty(), "{} = {v}", s.name);
            assert!(
                marked || s.is_plain(v) || matches!(s.rung, Rung::Machine | Rung::Cleared),
                "{} = {v}",
                s.name
            );
        }
    }
}

/// Every word that the desktop's render sends is accepted here (jobs.rs, `render_command`).
#[test]
fn the_desktops_own_words_are_accepted() {
    for (name, value) in [
        ("ALIGN_TILES", "infocus"),
        ("ALIGN_TILES", "ladder"),
        ("HIGHLIGHT_SHIFT", "fallback"),
        ("HIGHLIGHT_SHIFT", "refuse"),
        ("TONE_GROUND", "key"),
        ("TONE_GROUND", "off"),
        ("GROUND_REGION", "robust"),
        ("GROUND_REGION", "off"),
        ("GUIDE_ALIGN", "on"),
        ("PIXEL_SHIFT", "remosaic"),
        ("PIXEL_SHIFT_ASSEMBLY", "refused"),
        ("PIXEL_SHIFT_ASSEMBLY", "gated"),
        ("RESTORE_GLINTS", "carry"),
        ("RESTORE_GLINTS", "guard"),
        ("TEMPORAL_ENERGY", "on"),
        ("TEMPORAL_ENERGY", "off"),
    ] {
        let s = find(&format!("STREHL_{name}")).unwrap();
        s.takes(value).unwrap();
        // Else a render of the desktop would be marked, and could not be exported from there.
        assert!(
            s.is_offered(value) || s.debts(value).is_empty(),
            "{name}={value}"
        );
    }
}

/// The numbers that count as the ordinary value of an option are what the merge has without the option.
#[test]
fn a_default_that_is_spelled_out_is_the_default() {
    let d = strehl_core::pyramid::MergeConfig::default();
    for (name, value) in [
        ("pyramid-bands", d.bands as f32),
        ("pyramid-gate", d.gate),
        ("pyramid-exponent", d.exponent),
        ("pyramid-sharpen", d.sharpen_per_octave),
    ] {
        let o = option(name).unwrap();
        assert!(!o.plain.is_empty(), "{name}");
        for v in &o.plain {
            assert_eq!(v.parse::<f32>().unwrap(), value, "{name}={v}");
        }
        assert!(o.marks(&[value.to_string()]).is_empty(), "{name}={value}");
        assert!(!o.marks(&["3".into()]).is_empty(), "{name}=3");
    }
}

/// `[options]` names every option of `strehl stack`, and nothing else.
#[test]
fn every_option_of_the_command_is_registered() {
    use clap::CommandFactory;
    let command = crate::Cli::command();
    let stack = command.find_subcommand("stack").unwrap();
    let there: BTreeSet<&str> = stack
        .get_arguments()
        .filter_map(|a| a.get_long())
        .filter(|n| *n != "help")
        .collect();
    let held: BTreeSet<&str> = register().options.iter().map(|o| o.name.as_str()).collect();
    assert_eq!(there, held);
    let marks = |n: &str, v: &str| option_marks(&(n.into(), vec![v.into()])).len();
    assert_eq!(
        (marks("merge", "pyramid"), marks("merge", "estimator")),
        (0, 3)
    );
    assert_eq!(
        (
            marks("pyramid-gate", "1.2"),
            marks("exposure", "1.2"),
            marks("no-such", "x")
        ),
        (3, 0, 3)
    );
}

/// A stored lens fit is read by other photographs, so no render with a setting off its default may store one.
#[test]
fn every_setting_off_its_default_holds_the_lens_fit_back() {
    let trials = |pairs: &[(&str, &str)]| {
        let set: Vec<(String, String)> = pairs
            .iter()
            .map(|(n, v)| (format!("STREHL_{n}"), v.to_string()))
            .collect();
        trials(&set)
    };
    // What the desktop sends for an ordinary four-shot stack, and the driver's machine settings, hold nothing back.
    assert!(
        trials(&[
            ("TEMPORAL_ENERGY", "off"),
            ("ALIGN_TILES", "infocus"),
            ("HIGHLIGHT_SHIFT", "fallback"),
            ("TONE_GROUND", "off"),
            ("GROUND_REGION", "robust"),
            ("PIXEL_SHIFT", "remosaic"),
            ("PIXEL_SHIFT_ASSEMBLY", "refused"),
            ("RESTORE_GLINTS", "carry"),
            ("DETAIL", "crisp"),
            ("GPU_FOLD", "auto"),
            ("DECODE_THREADS", "4"),
            ("SELF_FLAT", ""),
            ("SELF_FLAT", "0"),
        ])
        .is_empty()
    );
    for (name, value) in [
        ("SELF_FLAT", "on"),
        ("CA_COMPONENTS", "on"),
        ("FILLED_SITES", "noise"),
        ("DEFECT", "on"),
        ("DEMOTED_MEMBERS", "fold"),
        ("AXIAL_CA", "on"),
        ("HULL", "unclamped"),
        ("GLINT_LAYER_RING", "layer"),
        ("DEFECT_MAP", "d.json"),
        ("SITE_HITS", "reject"),
    ] {
        assert_eq!(trials(&[(name, value)]), [format!("STREHL_{name}")]);
    }
}

/// Every merge option and switch value that the desktop's render command can send is `offered`, `plain` or shipped.
#[test]
fn what_the_desktop_sends_is_offered() {
    let jobs = Path::new(env!("CARGO_MANIFEST_DIR")).join("../strehl-ui/src/jobs.rs");
    let text = std::fs::read_to_string(jobs).unwrap();
    let from = text.find("fn region_only_arguments(").unwrap();
    let to = text.find("fn records_four_shot(").unwrap();
    let sent = &text[from..to];
    let mut seen = 0;
    for part in sent.split("\"--").skip(1) {
        let word: String = part
            .chars()
            .take_while(|c| c.is_ascii_lowercase() || *c == '-')
            .collect();
        let o = option(&word).unwrap_or_else(|| panic!("--{word} is not registered"));
        if o.acts == Acts::Merge {
            seen += 1;
            assert!(!o.offered.is_empty() || word == "merge", "--{word}");
        }
    }
    assert_eq!(seen, 12, "the reader of jobs.rs has lost its place");
}

/// The kept window has its own two lists of switches; the register must agree with both.
#[test]
fn the_windows_lists_agree_with_the_register() {
    use crate::merge_cmd::window::{FOLDABLE, QUIET};
    for name in QUIET {
        assert_eq!(find(name).unwrap().stage, Stage::Machine, "{name}");
    }
    for name in FOLDABLE {
        assert_eq!(find(name).unwrap().stage, Stage::Merge, "{name}");
    }
    // Where a window goes and which place it holds changes no pixel: no mark, and the lens fit is stored.
    let kept = |name: &str, v: &str| (name.to_string(), vec![v.to_string()]);
    let place = kept("keep-window", "0,0,800,800");
    let store = kept("window-store", "D:/a/private/place/windows");
    assert!(option_marks(&place).is_empty() && option_marks(&store).is_empty());
    assert_eq!(option_word(&place), "--keep-window=0,0,800,800");
    assert_eq!(option_word(&store), "--window-store=windows");
}
