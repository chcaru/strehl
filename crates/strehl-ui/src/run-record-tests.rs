use super::*;

const LINE: &str = "base members 0.057 / 0.083 px rms across / down over 13 groups; \
                    highlight members 0.079 / 0.122 px rms across / down over 22 groups \
                    (I6: members 2-4 against their mean placement)";

#[test]
fn both_tiers_of_the_stillness_line_are_read() {
    let (base, highlight) = parse_stillness(LINE);
    assert_eq!(
        base,
        Some(Stillness {
            across: 0.057,
            down: 0.083,
            groups: 13
        })
    );
    assert_eq!(
        highlight,
        Some(Stillness {
            across: 0.079,
            down: 0.122,
            groups: 22
        })
    );
}

#[test]
fn a_tier_left_out_or_malformed_is_absent_not_zero() {
    let (base, highlight) =
        parse_stillness("base members 0.050 / 0.060 px rms across / down over 9 groups");
    assert_eq!(base.map(|s| s.groups), Some(9));
    assert_eq!(highlight, None);
    // The failing control: words moved, numbers unreadable.
    assert_eq!(
        parse_stillness("base members 0.05 px rms over 9 groups"),
        (None, None)
    );
    assert_eq!(
        parse_stillness("base members NaN / 0.06 px rms across / down over 9 groups"),
        (None, None)
    );
    assert_eq!(parse_stillness("not measured"), (None, None));
}

fn row(title: &str, mark: RowMark) -> CheckRow {
    CheckRow {
        title: title.into(),
        fact: String::new(),
        mark,
    }
}

#[test]
fn the_tally_counts_marked_rows_only() {
    let mut record = RunRecord {
        version: RECORD_VERSION,
        rows: vec![
            row("Placement", RowMark::Fine),
            row("Coverage", RowMark::Fine),
            row("Colour outside sRGB", RowMark::Fact),
        ],
        figures: RunFigures::default(),
    };
    assert_eq!(record.tally().as_deref(), Some("2 checks fine"));
    record.rows.push(row("Four-shot planes", RowMark::Look));
    assert_eq!(
        record.tally().as_deref(),
        Some("1 of 3 checks needs a look")
    );
    record.rows.push(row("Highlight groups", RowMark::Failed));
    assert_eq!(record.tally().as_deref(), Some("2 of 4 checks need a look"));
    assert_eq!(
        record.looks().map(|r| r.title.as_str()).collect::<Vec<_>>(),
        ["Four-shot planes", "Highlight groups"]
    );
    let facts = RunRecord {
        rows: vec![row("Activity", RowMark::Fact)],
        ..RunRecord::default()
    };
    assert_eq!(facts.tally(), None);
}

#[test]
fn a_record_round_trips_and_an_older_one_reads_with_defaults() {
    let record = RunRecord {
        version: RECORD_VERSION,
        rows: vec![row("Placement", RowMark::Look)],
        figures: RunFigures {
            planes: Some(135),
            census_px: Some(0.21),
            base_stillness: parse_stillness(LINE).0,
            ..RunFigures::default()
        },
    };
    let text = serde_json::to_string(&record).unwrap();
    assert_eq!(serde_json::from_str::<RunRecord>(&text).unwrap(), record);
    let older: RunRecord = serde_json::from_str(r#"{"rows":[]}"#).unwrap();
    assert_eq!(older.version, 0);
    assert_eq!(older.figures, RunFigures::default());
}

#[test]
fn figures_are_read_from_the_summary_and_absent_when_not_reported() {
    let mut progress = PipelineProgress::default();
    assert_eq!(figures_of(&progress), RunFigures::default());
    progress.summary.push(("Stillness", LINE.to_owned()));
    progress.summary.push(("Total", "23.1 s".to_owned()));
    progress.alignment_error = Some("0.12 px (held-out corners)".to_owned());
    let f = figures_of(&progress);
    assert_eq!(f.base_stillness.map(|s| s.groups), Some(13));
    assert_eq!(f.highlight_stillness.map(|s| s.groups), Some(22));
    assert_eq!(f.seconds, Some(23.1));
    assert_eq!(f.held_out_px, Some(0.12));
    progress.alignment_error = Some("NOT MEASURED".to_owned());
    assert_eq!(figures_of(&progress).held_out_px, None);
}
