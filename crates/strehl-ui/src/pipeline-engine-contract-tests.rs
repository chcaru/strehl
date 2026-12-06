//! Survey 2, E13: the desktop reads the engine's log by key, phrase and
//! event name, so a wording change in the engine broke a check silently.
//! This pins every one the pipeline matches against the engine's own
//! source (its non-test files under `strehl-cli/src`): change a line there
//! and this names what the desktop will stop seeing.
use std::path::Path;

/// The engine's source text, test files and comment lines excluded.
fn engine_source() -> String {
    fn walk(dir: &Path, out: &mut String) {
        let mut entries: Vec<_> = std::fs::read_dir(dir)
            .unwrap_or_else(|e| panic!("{}: {e}", dir.display()))
            .flatten()
            .map(|e| e.path())
            .collect();
        entries.sort();
        for path in entries {
            let name = path.file_name().unwrap().to_string_lossy().to_string();
            if path.is_dir() {
                walk(&path, out);
            } else if name.ends_with(".rs") && !name.contains("tests") {
                // Code only: a phrase in a comment proves nothing is printed.
                for line in std::fs::read_to_string(&path).unwrap().lines() {
                    if !line.trim_start().starts_with("//") {
                        out.push_str(line);
                        out.push('\n');
                    }
                }
            }
        }
    }
    let mut text = String::new();
    walk(
        &Path::new(env!("CARGO_MANIFEST_DIR")).join("../strehl-cli/src"),
        &mut text,
    );
    assert!(text.len() > 1_000_000, "the engine source was not found");
    text
}

/// Whether some string literal in `source` starts (after spaces) with `key`,
/// then spaces, then `:` -- a summary or detail line the desktop keys on --
/// or is `key` alone padded to the column (`"averaged       "` printed by
/// `"{} : {}"`; the padding keeps a JSON field `"averaged":` from counting).
fn has_key_line(source: &str, key: &str) -> bool {
    source.match_indices(key).any(|(at, _)| {
        let before = source[..at].trim_end_matches(' ');
        let rest = &source[at + key.len()..];
        let after = rest.trim_start_matches(' ');
        before.ends_with('"')
            && (after.starts_with(':') || (after.starts_with('"') && rest.starts_with(' ')))
    })
}

/// The keys `PipelineTracker::line` matches, and the summary's.
const KEYS: &[&str] = &[
    "camera",
    "iso",
    "levels",
    "noise model",
    "lateral CA",
    "frames",
    "planes",
    "analysis domain",
    "bands",
    "selection",
    "noise gate",
    "per-band exp",
    "base band",
    "alignment",
    "held-out err",
    "pixel shift",
    "coverage",
    "memory plan",
    "folded",
    "averaged",
    "measured floor",
    "band noise gain",
    "colour",
    "tone",
    "output domain",
    "wrote",
];

/// Phrases inside values and line prefixes the desktop matches.
const PHRASES: &[&str] = &[
    " planes fused",
    "CA refinement",
    "PREVIEW",
    "NOT APPLIED -- beyond the bounds",
    "APPLIED on top of the profile",
    "align: track prior ",
    " demoted to member 1: ",
    " assembled from measured positions",
    " four-shot groups assembled",
    " Laplacian levels",
    "at full-plane origin (",
    "reference frame ",
    " frames in ",
    "field of view scaled to ",
    "CROPPED to the region EVERY frame covers -- ",
    "WARNING -- could not fit a fully covered grid",
    "every frame covers the whole grid",
    "every frame already covers the whole grid",
    "REUSED -- the earlier render applied none",
    "REUSED from the earlier render",
];

/// `STREHL_UI_PROGRESS event=` names the desktop reads.
const EVENTS: &[&str] = &[
    "alignment-census",
    "align-pair-start",
    "align-pair",
    "align-phase",
    "align-plane",
    "align-plane-start",
    "align-pyramid",
    "align-result",
    "confidence-frame",
    "confidence-pass",
    "cycle-check",
    "evidence-file",
    "frame-finished",
    "frame-started",
    "frame-unplaced",
    "fringe-preview",
    "gamut-knee",
    "highlights",
    "live-file",
    "optical-restore",
    "source-repair",
    "stage",
];

#[test]
fn every_line_the_desktop_reads_is_one_the_engine_writes() {
    let source = engine_source();
    let summary: Vec<&str> = super::SUMMARY_LINES.iter().map(|(k, _)| *k).collect();
    let missing_keys: Vec<&str> = KEYS
        .iter()
        .chain(&summary)
        .copied()
        .filter(|k| !has_key_line(&source, k))
        .collect();
    let missing_phrases: Vec<&str> = PHRASES
        .iter()
        .copied()
        .filter(|p| !source.contains(p))
        .collect();
    let missing_events: Vec<&str> = EVENTS
        .iter()
        .copied()
        .filter(|e| {
            !source.contains(&format!("event={e} "))
                && !source.contains(&format!("event={e}\""))
                && !source.contains(&format!("\"{e}\""))
        })
        .collect();
    assert!(
        missing_keys.is_empty() && missing_phrases.is_empty() && missing_events.is_empty(),
        "the desktop reads what the engine no longer writes:\n  keys {missing_keys:?}\n  \
         phrases {missing_phrases:?}\n  events {missing_events:?}"
    );
}

/// The checker itself: a key printed as the start of a line is found, one
/// that only appears inside a sentence is not.
#[test]
fn a_key_counts_only_at_the_start_of_a_line() {
    assert!(has_key_line(
        r#"eprintln!("  coverage      : {x}")"#,
        "coverage"
    ));
    assert!(has_key_line(
        r#"eprintln!("wrote           : {}")"#,
        "wrote"
    ));
    assert!(!has_key_line(
        r#"eprintln!("the coverage: {x}")"#,
        "coverage"
    ));
    assert!(!has_key_line(r#"let coverage: f64 = 1.0;"#, "coverage"));
    assert!(has_key_line(r#"else { "averaged       " },"#, "averaged"));
    assert!(!has_key_line(r#"json!({"averaged": x})"#, "averaged"));
}
