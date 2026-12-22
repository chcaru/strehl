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

/// Lane p4c: the frontier product stack's render log, in the order the
/// engine wrote it before 2026-12-11. The lateral-colour preview took every
/// 8th plane and reported the demotion and rebuild of its 3 refused groups
/// (frames 0, 24, 32); the engine then said each group once per process, so
/// the render pass was silent about those 3 and the desktop, which skips the
/// preview's lines, counted 19 rebuilt where the render rebuilt 22.
fn product_stack_log(render_repeats_preview_groups: bool) -> String {
    const SLIP: &str = "offsets [(0, -1), (1, 0), (1, 0)] do not cover the four CFA parities: a shot slipped by a whole photosite";
    let banner = "pixel shift     : REMOSAIC (STREHL_PIXEL_SHIFT) -- 52 focal planes: 52 four-shot groups assembled from measured channels at the gather, 0 single-shot, 0 incomplete (first durable member as an ordinary frame).\n";
    let refused = |frames: &[usize]| -> String {
        frames
            .iter()
            .map(|f| {
                format!(
                    "pixel shift     : frame {f} demoted to member 1: {SLIP}\n\
                     pixel shift     : frame {f} assembled from measured positions (STREHL_PIXEL_SHIFT_ASSEMBLY, refused by the gate): m2 (+0.02, -0.98)\n"
                )
            })
            .collect()
    };
    let preview = [0, 24, 32];
    let render = [
        1, 2, 4, 20, 21, 22, 23, 25, 27, 28, 30, 34, 35, 36, 42, 43, 44, 46, 49,
    ];
    let mut log = String::new();
    log.push_str("CA refinement   : PREVIEW pass over every 8th of 312 frames, measuring the lateral CA the profile leaves (default; --refine-ca=off skips it)\n");
    log.push_str(banner);
    log.push_str(&refused(&preview));
    log.push_str("four-shot groups: 7 groups: 4 assembled from four shots (4 with residuals compensated to first order), 3 rebuilt from measured positions (1 from 4 shots, 1 from 3 shots, 1 from 2 shots), 0 folded as one shot; refused: 1 offsets do not cover the four CFA parities, 1 witness pairs misregistered, 1 witness tiles disagree locally; members' residuals 0.219 / 0.150 photosite rms down / across over 5 groups\n");
    log.push_str("CA refinement   : measured red t (-0.127, -0.179) px, scale +112.6 ppm (166 of 166 tiles, rms 1.197 px)\n");
    log.push_str(banner);
    if render_repeats_preview_groups {
        log.push_str(&refused(&preview));
    }
    log.push_str(&refused(&render));
    log.push_str("four-shot groups: 52 groups: 30 assembled from four shots (30 with residuals compensated to first order), 22 rebuilt from measured positions (18 from 4 shots, 3 from 3 shots, 1 from 2 shots), 0 folded as one shot; refused: 15 offsets do not cover the four CFA parities, 4 witness pairs misregistered, 2 witness tiles disagree locally, 1 offsets unmeasurable; members' residuals 0.269 / 0.122 photosite rms down / across over 48 groups\n");
    log
}

fn four_shot_row(log: &str) -> StackCheck {
    let mut p = PipelineProgress::default();
    p.ingest(log);
    checks_of(&p, 52, &DepthRail::default())
        .into_iter()
        .find(|c| c.title == "Four-shot planes")
        .expect("a four-shot row")
}

/// Lane p4c: the Checks tab's four-shot row counts what the render did,
/// from the engine's per-group record (its four-shot line), and says what a
/// rebuilt plane carries. Before, it counted the per-plane lines: "52 of 52
/// planes from four shots · 19 of them rebuilt" on the product stack,
/// where the render assembled 30, rebuilt 22 and 4 of those from fewer than
/// four shots.
#[test]
fn the_four_shot_row_counts_every_group_the_render_did() {
    const WANT: &str = "30 of 52 planes assembled from four shots \u{b7} 22 rebuilt from where their \
                        shots landed (18 from 4 shots, 3 from 3 shots, 1 from 2 shots)";
    for repeats in [false, true] {
        let row = four_shot_row(&product_stack_log(repeats));
        assert_eq!(
            row.fact, WANT,
            "render repeats the preview's groups: {repeats}"
        );
        assert_eq!(row.mark, Some(w::Mark::Fine));
    }
    // The failing input: the row the desktop built until 2026-12-11 (from
    // the per-plane lines, as `checks_of` called it) on the log as the
    // engine wrote it then.
    let mut old = PipelineProgress::default();
    old.ingest(&product_stack_log(false));
    assert_eq!(
        four_shot_check(52, &old.demoted, &old.rebuilt).fact,
        "52 of 52 planes from four shots \u{b7} 19 of them rebuilt from where their shots landed"
    );
    // The per-plane lines alone (a render before the four-shot line): the
    // engine now says each group in the render pass, so they count 22 too.
    let mut p = PipelineProgress::default();
    p.ingest(&product_stack_log(true));
    assert_eq!(p.rebuilt.len(), 22);
    assert_eq!(p.demoted.len(), 22);
}

#[test]
fn the_four_shot_line_is_read_or_left_alone() {
    let c = four_shot_counts("52 groups: 31 assembled from four shots (31 with residuals compensated to first order), 21 rebuilt from measured positions (17 from 4 shots, 3 from 3 shots, 1 from 2 shots), 0 folded as one shot; refused: 15 offsets do not cover the four CFA parities; 1 of 1 the witness could not place placed from their own windows (STREHL_PIXEL_SHIFT_OFFSETS=windows)").unwrap();
    assert_eq!(
        c,
        FourShotCounts {
            groups: 52,
            assembled: 31,
            rebuilt: 21,
            rebuilt_by_shots: vec![(4, 17), (3, 3), (2, 1)],
            one_shot: 0
        }
    );
    let c = four_shot_counts("10 groups: 7 assembled from four shots, 0 rebuilt from measured positions, 3 folded as one shot; refused: 3 witness tiles disagree locally").unwrap();
    assert_eq!((c.assembled, c.rebuilt, c.one_shot), (7, 0, 3));
    let mut demoted = std::collections::BTreeMap::new();
    demoted.insert(4, "witness tiles disagree locally by 0.87 px".to_owned());
    let row = four_shot_check_counted(&c, &demoted, &Default::default());
    assert_eq!(
        row.fact,
        "7 of 10 planes assembled from four shots \u{b7} 3 from one shot: plane 5: witness tiles \
         disagree locally by 0.87 px"
    );
    assert_eq!(row.mark, Some(w::Mark::Look));
    // Counts that do not add up, or words moved: not read (the per-plane
    // lines are counted instead).
    assert_eq!(
        four_shot_counts(
            "52 groups: 30 assembled from four shots, 21 rebuilt from measured positions, 0 folded as one shot"
        ),
        None
    );
    assert_eq!(
        four_shot_counts("52 groups: 30 assembled, 22 rebuilt, 0 folded"),
        None
    );
}

/// Lane p4c, by hand: the four-shot row a real render log gives
/// (`P4C_LOG=<log.txt>`).
#[test]
#[ignore = "reads a render log named by P4C_LOG"]
fn the_four_shot_row_of_a_render_log() {
    let log = std::fs::read_to_string(std::env::var("P4C_LOG").expect("P4C_LOG")).unwrap();
    let mut p = PipelineProgress::default();
    p.ingest(&log);
    let row = four_shot_row(&log);
    eprintln!(
        "per-plane lines: {} demoted, {} rebuilt; row: {}\nthe row before lane p4c: {}",
        p.demoted.len(),
        p.rebuilt.len(),
        row.fact,
        four_shot_check(p.four_shot_groups.unwrap_or(0), &p.demoted, &p.rebuilt).fact
    );
}

/// Round 7: the render carries the capture checker's verdict from the
/// capture's check record into its own Checks (and so into the record kept
/// with the render, shown when the capture is opened later); a render of a
/// capture checked before this change, or with the switch off, has no such
/// line and shows no such row.
#[test]
fn the_moved_row_comes_from_the_render_log_and_is_absent_without_it() {
    let line = "moved           : Moved while shooting: 29 of 32 planes have a frame smeared along one direction. Fine detail is likely reduced.\n";
    let mut p = PipelineProgress::default();
    p.ingest(line);
    let rows = checks_of(&p, 32, &DepthRail::default());
    let row = rows
        .iter()
        .find(|c| c.title == "Moved while shooting")
        .expect("the row");
    assert_eq!(
        row.fact,
        "29 of 32 planes have a frame smeared along one direction. Fine detail is likely reduced."
    );
    assert_eq!(row.mark, Some(w::Mark::Look));
    // Round 12: a short stack's line states smeared frames; the row shows
    // it as the render printed it.
    let mut short = PipelineProgress::default();
    short.ingest("moved           : Moved while shooting: 9 of the 32 frames in 8 planes are smeared along one direction. Fine detail is likely reduced.\n");
    let rows = checks_of(&short, 8, &DepthRail::default());
    assert_eq!(
        rows.iter()
            .find(|c| c.title == "Moved while shooting")
            .expect("the row")
            .fact,
        "9 of the 32 frames in 8 planes are smeared along one direction. Fine detail is likely reduced."
    );
    let old = PipelineProgress::default();
    assert!(
        checks_of(&old, 32, &DepthRail::default())
            .iter()
            .all(|c| c.title != "Moved while shooting")
    );
}

/// Lane qf-lightwarn: the "Light" row reads the render's `light`
/// line (from the capture checker's journal): changed is a look, a quiet
/// reading is a plain fact with no mark, and a render without the line (a
/// capture checked before the measure) keeps "Not measured".
#[test]
fn the_light_row_comes_from_the_render_log() {
    let row = |line: &str| {
        let mut p = PipelineProgress::default();
        p.ingest(line);
        checks_of(&p, 96, &DepthRail::default())
            .into_iter()
            .find(|c| c.title == "Light")
            .expect("the row")
    };
    let changed = row(
        "light           : During this capture the light fell 10 % between planes 23 and 24. If the \
         picture shows it, let the light settle and capture again.\n",
    );
    assert_eq!(
        changed.fact,
        "Fell 10 % between planes 23 and 24. If the picture shows it, let the light settle and capture \
         again."
    );
    assert_eq!(changed.mark, Some(w::Mark::Look));
    let steady = row(
        "light           : No sudden change: 96 planes compared, steps up to 1.0 % between neighbours\n",
    );
    assert_eq!(
        steady.fact,
        "No sudden change: 96 planes compared, steps up to 1.0 % between neighbours"
    );
    assert_eq!(steady.mark, None);
    let old = row("");
    assert_eq!(old.fact, "Not measured (four-shot gains only)");
    assert_eq!(old.mark, None);
}

/// Candidate 21: the Highlight groups row is marked for a look when its
/// sentence says highlights stayed clipped in the shortest exposure, and
/// stays fine without it, as the capture panel's line does.
#[test]
fn the_highlight_row_looks_when_highlights_stay_clipped() {
    let row = |line: &str| {
        let mut p = PipelineProgress::default();
        p.ingest(line);
        checks_of(&p, 135, &DepthRail::default())
            .into_iter()
            .find(|c| c.title == "Highlight groups")
            .expect("the row")
    };
    let clean = row("STREHL_UI_PROGRESS event=highlights planes=135 used=135\n");
    assert_eq!(clean.fact, "Used on 135 of 135 planes");
    assert_eq!(clean.mark, Some(w::Mark::Fine));
    let clipped = row(
        "STREHL_UI_PROGRESS event=highlights planes=135 used=135 clipped_planes=135 \
         clipped_first=1 clipped_last=135\n",
    );
    assert!(
        clipped.fact.ends_with("colour there is not true"),
        "{}",
        clipped.fact
    );
    assert_eq!(clipped.mark, Some(w::Mark::Look));
    let lifted = row(
        "STREHL_UI_PROGRESS event=highlights planes=135 used=135 clipped_planes=1 \
         clipped_first=40 clipped_last=40 clipped_hue=lift\n",
    );
    assert_eq!(lifted.mark, Some(w::Mark::Look));
    // Not every plane used: a look, as before.
    let partial = row("STREHL_UI_PROGRESS event=highlights planes=135 used=120\n");
    assert_eq!(partial.mark, Some(w::Mark::Look));
}

/// Hunt log Q25: the close-up measured its own cutoff, but its designed rise
/// (x4.15) exceeded the noise budget (x1.70), and the row said Fine. It is a
/// look now, and says why; a rise within its budget stays fine.
#[test]
fn the_restoration_row_looks_when_the_rise_exceeds_its_budget() {
    let row = |line: &str| {
        let mut p = PipelineProgress::default();
        p.ingest(line);
        checks_of(&p, 32, &DepthRail::default())
            .into_iter()
            .find(|c| c.title == "Optical restoration")
            .expect("the row")
    };
    let over = row(
        "STREHL_UI_PROGRESS event=optical-restore state=measured cutoff=0.740 tiles=9 \
         planned=12 hot=66 glints=carried rise=4.15 budget=1.70 rise_within=no\n",
    );
    assert_eq!(over.mark, Some(w::Mark::Look));
    assert!(
        over.fact
            .contains("designed rise x4.15 exceeds its noise budget x1.70"),
        "{}",
        over.fact
    );
    let within = row(
        "STREHL_UI_PROGRESS event=optical-restore state=measured cutoff=0.740 tiles=9 \
         planned=12 hot=0 glints=carried rise=1.20 budget=1.70 rise_within=yes\n",
    );
    assert_eq!(within.mark, Some(w::Mark::Fine));
}

/// Hunt log Q60: the record keeps which stored fit the picture used; a record
/// without it (an older build's, or a render that measured its own) reads as
/// before and writes no new field.
#[test]
fn the_record_keeps_which_stored_fit_was_used() {
    let mut p = PipelineProgress::default();
    p.ingest(
        "STREHL_UI_PROGRESS event=optical-restore state=stored cutoff=0.776 \
         from=stack-1795433406862-8651 from_focus=31239 focus=25175 fitted=0.900 \
         why=own-fit-at-limit fit_origin=measured fit_build=0.1.0-alpha.6 \
         fit_recorded=1796000000000\n",
    );
    let f = figures_of(&p);
    assert_eq!(f.restore_from.as_deref(), Some("stack-1795433406862-8651"));
    assert_eq!(
        f.restore_fit.as_deref(),
        Some("measured 0.1.0-alpha.6 1796000000000")
    );
    let text = serde_json::to_string(&f).unwrap();
    assert_eq!(serde_json::from_str::<RunFigures>(&text).unwrap(), f);
    let own = RunFigures {
        restore_cutoff: Some(0.74),
        restore_own: Some(true),
        ..RunFigures::default()
    };
    let text = serde_json::to_string(&own).unwrap();
    assert!(
        !text.contains("restore_from") && !text.contains("restore_fit"),
        "{text}"
    );
    let older: RunFigures =
        serde_json::from_str(r#"{"restore_cutoff":0.776,"restore_own":false}"#).unwrap();
    assert_eq!((older.restore_from, older.restore_fit), (None, None));
}
