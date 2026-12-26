//! Lane qf-survey (2026-12-18): the calibration's survey at the close-up
//! finishes. Rig night 11's first calibration at the close-up planned 300
//! single RAWs (183 grid longs, 25 cluster longs, 92 shorts) at the default
//! 45-unit width against a measured 121 to 133, never recognised its own
//! cluster, and gave up after 893 s.
use super::super::measure::{self, Cluster, Stage, SurveyPlanned};
use super::super::own_run::{self, OwnRun};
use super::super::sweep;
use super::super::tools::Calibration;
use super::*;
use serde_json::{Value, json};
use strehl_cli::survey_cmd::{Shot, classify};

/// Sony codes: numerator << 16 | denominator.
fn code(n: u64, d: u64) -> u64 {
    (n << 16) | d
}

/// The shutters an A7CR offers from 1/250 s to 8 s (enough for these
/// plans; nothing here shortens a shutter unless the rule is on).
fn options() -> Vec<u64> {
    vec![
        code(1, 250),
        code(1, 125),
        code(1, 60),
        code(1, 25),
        code(1, 8),
        code(4, 10),
        code(1, 1),
        code(13, 10),
        code(25, 10),
        code(5, 1),
        code(8, 1),
    ]
}

/// The night-11 survey's shutters: 1.3 s and 1/25 s.
const LONG: u64 = 851_978;
const SHORT: u64 = 65_561;

/// The lens's travel as the host had it, and the survey's reach (the
/// approach held inside the near end).
const REACH: (u16, u16) = (1637, 63_487);

/// Night 11, block A5 (rig-night11.md part 3), read back from its survey's
/// manifest and journal (`grid_facts.py`): the grid's first position 53,947
/// is the range's start less 3 x 45, so the range starts at 54,082; its last,
/// 62,137, puts the range's end between 62,003 and 62,047; the cluster runs
/// 60,882 to 61,098 at 9 units, so the busiest position is 60,990.
const N11_RANGE: (f64, f64) = (54_082.0, 62_010.0);
const N11_BUSIEST: f64 = 60_990.0;

/// Rig day 10's A5 (`cal-A5.json`): range 56,304.46 to 62,005.14, busiest
/// 60,107, seeded at 45 units; the survey took 225 RAWs and passed.
const D10_RANGE: (f64, f64) = (56_304.459_560_980_66, 62_005.138_257_556_995);
const D10_BUSIEST: f64 = 60_107.0;

fn n11_positions() -> Vec<u16> {
    let text =
        include_str!("../../../experiments/quality-fixes-2026-12-18/qf-survey/n11-grid.json");
    let v: serde_json::Value = serde_json::from_str(text).unwrap();
    v["positions"]
        .as_array()
        .unwrap()
        .iter()
        .map(|p| p.as_u64().unwrap() as u16)
        .collect()
}

/// Control 1, the failing input: night 11's sweep through today's grid at
/// the 45-unit default gives the night's 300 frames, position for position.
#[test]
fn night11_grid_at_the_default_width_is_the_nights_300() {
    let (positions, codes) =
        measure::survey_grid(N11_RANGE, N11_BUSIEST, 45.0, (LONG, SHORT), REACH);
    assert_eq!(positions.len(), 300);
    assert_eq!(positions, n11_positions());
    assert_eq!(codes.iter().filter(|&&c| c == LONG).count(), 208);
    assert_eq!(codes.iter().filter(|&&c| c == SHORT).count(), 92);
    // By the host's own timing those 300 frames take more than the limit's
    // budget: the plan could have known before its Start.
    let t = measure::single_run_seconds(&codes, 500).unwrap();
    println!("QF_N11_DEFAULT raws=300 host_seconds={t:.1}");
    assert!(t > measure::RUN_BUDGET * measure::SURVEY_LIMIT_S, "{t}");
}

/// A plan's frames as shots `classify` reads (the journal's order).
fn as_shots(positions: &[u16], codes: &[u64]) -> Vec<Shot> {
    positions
        .iter()
        .zip(codes)
        .enumerate()
        .map(|(k, (&p, &c))| Shot {
            plane: k as u64 + 1,
            focus: u64::from(p),
            shutter: c,
            iso: Some(100),
            tier: "base".into(),
            path: std::path::PathBuf::from(format!("frame-{k}.ARW")),
            order: k,
        })
        .collect()
}

/// `classify`'s dense set: whether it is the cluster, its size and its
/// median spacing.
fn dense_of(positions: &[u16], codes: &[u64]) -> (bool, usize, u64) {
    let plan = classify(&as_shots(positions, codes)).unwrap();
    let mut gaps: Vec<u64> = plan
        .dense
        .windows(2)
        .map(|w| w[1].focus - w[0].focus)
        .collect();
    gaps.sort_unstable();
    (
        plan.dense_is_cluster,
        plan.dense.len(),
        gaps.get(gaps.len() / 2).copied().unwrap_or(0),
    )
}

fn fit(
    range: (f64, f64),
    busiest: f64,
    seed: (f64, Cluster),
    shorten: bool,
) -> (measure::SurveyPlan, f64) {
    measure::fit_survey(
        range,
        busiest,
        seed,
        (LONG, SHORT),
        REACH,
        &options(),
        500,
        (measure::SURVEY_LIMIT_S, shorten),
    )
}

/// Control 2: the same sweep at the close-up's measured width, 126 units
/// (day 10's survey; night 9 121): about 129 frames, its cluster found by
/// the survey's reader, and the whole survey's time inside its own
/// deadline. (Review follow-up: the widened cluster, 41 frames `w / 4`
/// apart, makes it about 145.)
#[test]
fn night11_at_its_width_fits_and_its_cluster_counts() {
    let (plan, spacing) = fit(N11_RANGE, N11_BUSIEST, (126.0, Cluster::spec(126.0)), false);
    let t = plan.seconds.unwrap();
    let deadline = measure::survey_deadline_s(Some(t), 0.0);
    let n = plan.codes.len();
    println!(
        "QF_N11_126 raws={n} long={} short={} host_seconds={t:.1} deadline_s={deadline:.1}",
        plan.codes.iter().filter(|&&c| c == LONG).count(),
        plan.codes.iter().filter(|&&c| c == SHORT).count()
    );
    assert_eq!(spacing, 126.0);
    assert_eq!(plan.left_out, None);
    assert!((141..=149).contains(&n), "{n}");
    assert!(t <= measure::RUN_BUDGET * measure::SURVEY_LIMIT_S, "{t}");
    assert!(
        deadline >= 1.5 * t && deadline <= measure::SURVEY_LIMIT_S,
        "{deadline}"
    );
    // Night 11 measured 2.96 s a frame (median) where the host's timing
    // says less: the deadline still holds the night's own pace.
    assert!(2.96 * n as f64 <= deadline, "{deadline}");
    let (cluster, dense, gap) = dense_of(&plan.positions, &plan.codes);
    assert!(cluster, "the cluster was not found");
    assert!((41..=49).contains(&dense), "{dense}");
    // The width is read from frames a quarter of a width apart.
    assert!((30..=32).contains(&gap), "{gap}");
}

/// Control 2, the seed: with nothing remembered at the close-up the sweep's
/// curve width seeds the survey. The simulated close-up sweep's 882 units
/// give about 126; the dragonfly's real 570 leaves the default as before.
/// The cluster is spaced for a width a factor of 1.5 under the seed (at
/// least four long frames a width down to there, five at the low end) and
/// spans 4.8 widths a factor of 1.5 over it.
#[test]
fn the_sweep_seeds_an_unknown_magnification() {
    assert_eq!(measure::sweep_seed(570.0), None);
    assert_eq!(measure::sweep_seed(431.0), None);
    let w = measure::sweep_seed(882.0).unwrap();
    assert!((w - 126.0).abs() < 1.0, "{w}");
    let (w0, cluster, source) = measure::survey_seed(None, Some(882.0));
    assert_eq!(source, "sweep");
    // Review (decision 2): three long frames a width at the band's top,
    // spanning 12 seeded widths.
    let top = w0 * measure::SEED_BAND;
    assert!(
        top / cluster.spacing >= measure::CLUSTER_SEEDED_PER_WIDTH - 1e-9,
        "{cluster:?}"
    );
    let span = cluster.spacing * (cluster.count - 1) as f64;
    assert!(span >= 12.0 * w0 - 1e-6, "{cluster:?}");
    // Remembered beats the sweep; nothing at all is the default.
    assert_eq!(
        measure::survey_seed(Some(48.0), Some(882.0)),
        (48.0, Cluster::spec(48.0), "lens memory")
    );
    assert_eq!(
        measure::survey_seed(None, None),
        (45.0, Cluster::spec(45.0), "default")
    );
    assert_eq!(Cluster::banded(126.0, 1.0), Cluster::spec(126.0));
    let (plan, _) = fit(N11_RANGE, N11_BUSIEST, (w0, cluster), false);
    let t = plan.seconds.unwrap();
    let n = plan.codes.len();
    println!(
        "QF_N11_SWEEP w0={w0:.1} cluster={}x{:.1} raws={n} host_seconds={t:.1} deadline_s={:.1}",
        cluster.count,
        cluster.spacing,
        measure::survey_deadline_s(Some(t), 0.0)
    );
    assert_eq!(plan.left_out, None);
    assert!(t <= measure::RUN_BUDGET * measure::SURVEY_LIMIT_S, "{t}");
    let (found, dense, gap) = dense_of(&plan.positions, &plan.codes);
    assert!(found && dense >= cluster.count, "{dense}");
    assert!(f64::from(gap as u32) <= 126.0 / 4.0, "{gap}");
}

/// (c): with no width known and no sweep seed, the night's plan at 45 units
/// is fitted to the limit whatever the exposure rule's switch: off, the
/// grid spaced wider, the cluster kept; on, its long shutter held shorter
/// first, as before (now against the real limit). Either is said.
#[test]
fn a_survey_that_cannot_fit_is_fitted_and_says_so() {
    for shorten in [false, true] {
        let (plan, spacing) = fit(N11_RANGE, N11_BUSIEST, (45.0, Cluster::spec(45.0)), shorten);
        let t = plan.seconds.unwrap();
        println!(
            "QF_N11_45_FIT shorten={shorten} raws={} spacing={spacing:.1} long={} host_seconds={t:.1} left_out={:?}",
            plan.codes.len(),
            seconds(plan.shutters.0),
            plan.left_out
        );
        assert!(t <= measure::RUN_BUDGET * measure::SURVEY_LIMIT_S, "{t}");
        let why = plan.left_out.unwrap();
        if shorten {
            assert!(why.starts_with("the survey's long frames held to"), "{why}");
        } else {
            assert!(why.starts_with("the survey's grid spaced"), "{why}");
            assert!(spacing > 45.0);
        }
        let (found, dense, _) = dense_of(&plan.positions, &plan.codes);
        assert!(found && dense >= 25, "{dense}");
    }
}

fn seconds(c: u64) -> f64 {
    strehl_capture::timing::shutter_seconds(c).unwrap_or(0.0)
}

/// Control 2, before or better: rig day 10's sweep (the same close-up,
/// seeded at 45 as it was) plans the 225 frames it took, position for
/// position, since they fit; seeded at its measured 126 it plans fewer. An
/// ordinary subject at the owner's 1x plan (23,850 to 25,206) plans as
/// before at the default and at a remembered width, whatever the switch.
#[test]
fn ordinary_and_day10_plans_are_as_before() {
    let v: Value = serde_json::from_str(include_str!(
        "../../../experiments/quality-fixes-2026-12-18/qf-survey/d10-grid.json"
    ))
    .unwrap();
    let recorded: Vec<u16> = v["positions"]
        .as_array()
        .unwrap()
        .iter()
        .map(|p| p.as_u64().unwrap() as u16)
        .collect();
    let (plan, spacing) = fit(D10_RANGE, D10_BUSIEST, (45.0, Cluster::before(45.0)), false);
    println!(
        "QF_D10_45 raws={} host_seconds={:.1} measured_first_to_last=610.5",
        plan.codes.len(),
        plan.seconds.unwrap()
    );
    assert_eq!((plan.positions.clone(), spacing), (recorded, 45.0));
    assert_eq!(plan.left_out, None);
    let (plan126, _) = fit(D10_RANGE, D10_BUSIEST, (126.0, Cluster::spec(126.0)), false);
    println!(
        "QF_D10_126 raws={} host_seconds={:.1}",
        plan126.codes.len(),
        plan126.seconds.unwrap()
    );
    assert!(plan126.codes.len() < 225);
    for shorten in [false, true] {
        for w in [45.0, 48.0] {
            let range = (23_850.0, 25_206.0);
            let (plan, spacing) = fit(range, 24_528.0, (w, Cluster::before(w)), shorten);
            let before = measure::survey_grid(range, 24_528.0, w, (LONG, SHORT), REACH);
            assert_eq!((plan.positions, plan.codes), before);
            assert_eq!(
                (spacing, plan.left_out, plan.shutters),
                (w, None, (LONG, SHORT))
            );
        }
    }
}

/// The running line and the price, in the owner's words.
#[test]
fn the_survey_says_its_count_and_time() {
    assert_eq!(
        measure::survey_progress_line(142, 300, Some(420.0)),
        "Survey: 142 of 300 RAWs, about 7 min left"
    );
    assert_eq!(
        measure::survey_progress_line(129, 129, Some(0.0)),
        "Survey: 129 RAWs taken, read on this PC"
    );
    assert_eq!(measure::about(40.0), "about 40 s");
    let price = measure::survey_price(
        N11_RANGE,
        Some(126.0),
        (LONG, SHORT),
        REACH,
        &options(),
        500,
        false,
    )
    .unwrap();
    println!("QF_PRICE {price}");
    assert!(
        price.starts_with("Survey at the plan's range: about 1"),
        "{price}"
    );
    assert!(
        price.ends_with("(sharp depth 126 units, remembered here)."),
        "{price}"
    );
    assert_eq!(
        measure::survey_price(
            (24_000.0, 24_000.0),
            None,
            (LONG, SHORT),
            REACH,
            &options(),
            500,
            false
        ),
        None
    );
}

fn snapshot(state: Value, fresh: bool) -> Snapshot {
    let mut s = Snapshot {
        online: true,
        observed: Some(if fresh {
            Instant::now()
        } else {
            Instant::now() - std::time::Duration::from_secs(20)
        }),
        receiver: json!({"ok":true,"free_bytes":1_000_000_000_000u64}),
        ..Default::default()
    };
    s.set_state(state);
    s
}

/// The host taking sequence 3, the survey: `completed` RAWs of 129.
fn capturing(completed: u64) -> Value {
    json!({"camera_revision":4,"plan_revision":3,"sequence_id":3,"phase":"capturing","connected":true,
        "busy":true,"editable":false,"position":60_990,"completed":completed,"total":129,
        "plan":{"start":56_169,"end":62_109,"step":17,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":true,"end_set":true,"shots_per_plane":1,"raw_max_bytes":80_000_000,
        "exposure":{"iso":100,"shutter":LONG,"mode":"M","writable":true,"iso_options":[100],
            "shutter_options":options()},
        "capabilities":{"test_shot":true,"exposure_check":true,"exposure_tiers":true,"survey_kind":true}})
}

/// A workspace whose pass is in its survey (129 RAWs, 320 s by the host's
/// timing), the host taking it as sequence 3, and the survey's folder on
/// this PC (a manifest and a journal, so the run is judged the one asked
/// for).
fn surveying(
    dir: &std::path::Path,
) -> (
    CaptureWorkspace,
    crate::capture_client::TestInbox,
    std::path::PathBuf,
) {
    let mut ws = CaptureWorkspace::new(Some(dir.join("capture.json")));
    let (connection, inbox) = Connection::detached(snapshot(capturing(10), true));
    ws.connection = Some(connection);
    ws.pass.stage = Stage::Survey {
        shutters: (LONG, SHORT),
        positions: 129,
    };
    ws.pass.facts.survey_plan = Some(SurveyPlanned {
        w0: 126.0,
        source: "lens memory",
        spacing: 126.0,
        cluster: Cluster::spec(126.0),
        raws: 129,
        seconds: Some(320.0),
        deadline_s: measure::survey_deadline_s(Some(320.0), 0.0),
    });
    let asked = own_run::Asked::new(own_run::SURVEY, None, Some(1));
    let run = dir.join("stack-1797590217326-115392");
    std::fs::create_dir_all(&run).unwrap();
    std::fs::write(
        run.join("manifest.json"),
        json!({"capture_kind":"survey","pixel_shift_shots":1}).to_string(),
    )
    .unwrap();
    std::fs::write(run.join("events.jsonl"), "{}\n").unwrap();
    ws.restore_four_after_calibration = true;
    ws.calibration = Calibration::Capturing {
        restore_four: true,
        run: OwnRun::at(3, asked),
        round: 1,
        spacing: 12,
        survey: true,
        arm: false,
        deadline: Instant::now() + std::time::Duration::from_secs(530),
    };
    (ws, inbox, run)
}

fn with_folder(mut s: Snapshot, run: &std::path::Path) -> Snapshot {
    s.in_progress = Some(crate::capture_client::InProgress {
        folder: run.to_path_buf(),
        idle: std::time::Duration::ZERO,
        test: false,
    });
    s
}

/// Control 3: the host stops taking RAWs (it answers, `completed` frozen):
/// the stall timer ends the survey with plain words, the survey is stopped
/// on the host as the owner's Stop stops it, and four-shot is set again
/// once the host is idle (the restore of before). The camera's power is
/// then as after any calibration: nothing here switches it.
#[test]
fn a_stalled_survey_ends_and_is_stopped_on_the_host() {
    let dir = tempfile::tempdir().unwrap();
    let (mut ws, inbox, run) = surveying(dir.path());
    let c = ws.connection.as_ref().unwrap();
    c.replace(with_folder(snapshot(capturing(10), true), &run));
    ws.poll_tools();
    assert_eq!(ws.calibration.stage(), "capturing");
    let line = ws.pass.doing(Instant::now(), None);
    assert!(line.starts_with("Survey: 10 of 129 RAWs, about "), "{line}");
    // 61 s with no new RAW and no lens move (the clock moved back instead of
    // waiting: the timer reads the watch's last progress).
    ws.survey_watch.as_mut().unwrap().since = Instant::now() - std::time::Duration::from_secs(61);
    ws.poll_tools();
    let Calibration::Failed(why) = &ws.calibration else {
        panic!("{}", ws.calibration.stage())
    };
    println!("QF_STALL {why}");
    assert!(
        why.starts_with(
            "The survey: no new RAW for 61 s (10 of 129 taken). The camera host is asked to stop it"
        ),
        "{why}"
    );
    assert_eq!(ws.stop_sequence.as_ref().map(|s| s.0), Some(3));
    assert_eq!(ws.unfollowed_sequence, Some(3));
    // The pass ends with the same words, where it stood.
    assert_eq!(
        (ws.pass.stage_name(), ws.pass.stopped_in),
        ("failed", Some("survey"))
    );
    assert!(
        ws.pass
            .doing(Instant::now(), None)
            .starts_with("The survey: no new RAW for 61 s")
    );
    // The next state: the Stop goes to the host.
    ws.connection
        .as_ref()
        .unwrap()
        .replace(with_folder(snapshot(capturing(10), true), &run));
    ws.poll_tools();
    let mut sent = Vec::new();
    while let Some(r) = inbox.command() {
        sent.push(format!("{:?}", r.command));
    }
    println!("QF_STALL_SENT {sent:?}");
    assert!(sent.iter().any(|c| c.starts_with("Stop")), "{sent:?}");
    // The failed calibration waits to set four-shot again (as before).
    assert_eq!(ws.calibration.stage(), "restoring");
}

/// Control 3, the host not answering: no fresh state for 61 s ends the
/// survey with plain words. The Stop waits for the host's answer (a minute,
/// as the owner's Stop); the camera's power is the host's own then: with
/// managed power its camera-safe rule cuts a camera that stops answering.
#[test]
fn a_host_that_stops_answering_ends_the_survey() {
    let dir = tempfile::tempdir().unwrap();
    let (mut ws, inbox, run) = surveying(dir.path());
    ws.connection
        .as_ref()
        .unwrap()
        .replace(with_folder(snapshot(capturing(10), true), &run));
    ws.poll_tools();
    ws.connection
        .as_ref()
        .unwrap()
        .replace(with_folder(snapshot(capturing(10), false), &run));
    ws.survey_watch.as_mut().unwrap().since = Instant::now() - std::time::Duration::from_secs(61);
    ws.poll_tools();
    let Calibration::Failed(why) = &ws.calibration else {
        panic!("{}", ws.calibration.stage())
    };
    println!("QF_SILENT {why}");
    assert!(
        why.starts_with("The survey: the camera host stopped answering (10 of 129 RAWs taken"),
        "{why}"
    );
    assert_eq!(ws.stop_sequence.as_ref().map(|s| s.0), Some(3));
    // The pass ends at once, though it reads nothing from a stale state
    // (on scratch its line stayed on the last count before this).
    assert_eq!(ws.pass.stage_name(), "failed");
    assert!(
        ws.pass
            .doing(Instant::now(), None)
            .starts_with("The survey: the camera host stopped answering")
    );
    // Nothing can be sent to a host that does not answer.
    assert!(inbox.command().is_none());
}

/// Progress holds the timer off, and the deadline is the plan's own: a
/// survey past it ends with its count and times.
#[test]
fn progress_holds_the_stall_and_the_deadline_is_the_plans() {
    let dir = tempfile::tempdir().unwrap();
    let (mut ws, _inbox, run) = surveying(dir.path());
    for done in [10, 11, 12] {
        ws.connection
            .as_ref()
            .unwrap()
            .replace(with_folder(snapshot(capturing(done), true), &run));
        if let Some(w) = ws.survey_watch.as_mut() {
            w.since = Instant::now() - std::time::Duration::from_secs(59);
        }
        ws.poll_tools();
        assert_eq!(ws.calibration.stage(), "capturing", "{done}");
    }
    if let Calibration::Capturing { deadline, .. } = &mut ws.calibration {
        *deadline = Instant::now() - std::time::Duration::from_secs(1);
    }
    ws.poll_tools();
    let Calibration::Failed(why) = &ws.calibration else {
        panic!("{}", ws.calibration.stage())
    };
    println!("QF_DEADLINE {why}");
    assert!(
        why.starts_with("The survey: not finished in time: 12 of 129 RAWs taken in about 9 min, against about 5 min planned"),
        "{why}"
    );
}

/// (d): the pass's survey is given its plan's own deadline at its Start;
/// every other calibration run keeps the limit of before.
#[test]
fn the_surveys_deadline_follows_its_plan() {
    let dir = tempfile::tempdir().unwrap();
    let (mut ws, inbox, _run) = surveying(dir.path());
    let mut ready = capturing(0);
    ready["phase"] = json!("ready");
    ready["busy"] = json!(false);
    ready["editable"] = json!(true);
    ready["sequence_id"] = json!(2);
    ws.connection
        .as_ref()
        .unwrap()
        .replace(snapshot(ready.clone(), true));
    ws.calibration = Calibration::Switching {
        restore_four: false,
        positions: vec![60_000, 60_000],
        shutters: Some(vec![LONG, SHORT]),
        round: 1,
        arm: false,
        deadline: Instant::now() + std::time::Duration::from_secs(45),
    };
    let start = Instant::now();
    ws.poll_tools();
    assert!(matches!(
        inbox.command().map(|r| r.command),
        Some(Command::CapturePositions { .. })
    ));
    let Calibration::Capturing { deadline, .. } = &ws.calibration else {
        panic!("{}", ws.calibration.stage())
    };
    let given = deadline.duration_since(start).as_secs_f64();
    assert!((given - (1.5 * 320.0 + 60.0)).abs() < 2.0, "{given}");
    // Not in a pass's survey: twice the limit of before.
    ws.pass.stage = Stage::Idle;
    ws.calibration = Calibration::Switching {
        restore_four: false,
        positions: vec![60_000, 60_000],
        shutters: Some(vec![LONG, SHORT]),
        round: 1,
        arm: false,
        deadline: Instant::now() + std::time::Duration::from_secs(45),
    };
    ws.connection
        .as_ref()
        .unwrap()
        .replace(snapshot(ready, true));
    let start = Instant::now();
    ws.poll_tools();
    let Calibration::Capturing { deadline, .. } = &ws.calibration else {
        panic!("{}", ws.calibration.stage())
    };
    let given = deadline.duration_since(start).as_secs_f64();
    assert!((given - 720.0).abs() < 2.0, "{given}");
}

/// The pass's own `start_survey` on night 11's sweep: seeded from the
/// sweep's curve width with nothing remembered, from the lens memory when
/// remembered, at the default when the sweep gives no width; each fitted,
/// its plan and deadline reported, and the survey asked of the host as
/// planned.
#[test]
fn start_survey_seeds_fits_and_reports() {
    type Case = (bool, f64, Option<(f64, usize)>, &'static str);
    let cases: [Case; 3] = [
        (false, 45.0, Some((882.0, 120)), "sweep"),
        (true, 126.0, Some((882.0, 120)), "lens memory"),
        (false, 45.0, None, "default"),
    ];
    for (remembered, w0, curve, source) in cases {
        let dir = tempfile::tempdir().unwrap();
        let mut ws = CaptureWorkspace::new(Some(dir.path().join("capture.json")));
        let mut ready = capturing(0);
        ready["phase"] = json!("ready");
        ready["busy"] = json!(false);
        ready["editable"] = json!(true);
        ready["lens_travel"] = json!({"near": 1509, "far": 63_487});
        let s = snapshot(ready, true);
        ws.pass.w0 = w0;
        ws.pass.w0_remembered = remembered;
        ws.pass.extend = true;
        ws.pass.facts.sweep_curve = curve;
        ws.pass.facts.peaks = Some(sweep::Peaks {
            cols: 20,
            rows: 12,
            focus: Vec::new(),
            range: Some(N11_RANGE),
            busiest: Some(N11_BUSIEST),
            kept: 200,
            at_first: 0,
            at_last: 0,
            prominent: 200,
            window: (51_487.0, 63_487.0),
            offset: 0.0,
        });
        let stage = ws.start_survey(&s, N11_BUSIEST as u16, (LONG, SHORT), Instant::now());
        let Stage::Survey { positions, .. } = stage else {
            panic!("{stage:?}")
        };
        let plan = ws.pass.facts.survey_plan.clone().unwrap();
        println!(
            "QF_START source={} w0={:.1} spacing={:.1} cluster={}x{:.1} raws={} seconds={:?} deadline_s={:.1} left_out={:?}",
            plan.source,
            plan.w0,
            plan.spacing,
            plan.cluster.count,
            plan.cluster.spacing,
            plan.raws,
            plan.seconds,
            plan.deadline_s,
            ws.pass.facts.survey_left_out
        );
        assert_eq!(plan.source, source);
        assert_eq!(positions, plan.raws);
        assert!(plan.seconds.unwrap() <= measure::RUN_BUDGET * measure::SURVEY_LIMIT_S);
        assert!(plan.deadline_s >= 1.5 * plan.seconds.unwrap());
        let Calibration::Switching {
            positions: asked, ..
        } = &ws.calibration
        else {
            panic!("{}", ws.calibration.stage())
        };
        assert_eq!(asked.len(), plan.raws);
        assert_eq!(ws.pass.survey_w0, Some(plan.w0));
        // The snapshot carries the plan.
        assert_eq!(ws.pass.public()["survey_plan"]["source"], source);
    }
}

/// Review of lane qf-survey after the architect's decision 2: old plans
/// (the cluster before, `Cluster::before`) against new (the widened
/// clusters) for night 11's close-up, day 10's, and the owner's ordinary 1x
/// plan (23,850 to 25,206) at a width of 45 and 58, remembered or not.
/// Prints frames and the host's seconds (the expected readings are the
/// review's simulation, in its record). Each new plan fits its limit, its
/// cluster is found by the survey's reader at its planned spacing with about
/// its planned count, spans 10 widths (12 seeded widths from the sweep) and
/// lies inside the 1x range.
#[test]
fn old_and_new_plans_side_by_side() {
    type Case = (&'static str, (f64, f64), f64, f64, &'static str);
    let cases: [Case; 8] = [
        (
            "night 11, memory 126",
            N11_RANGE,
            N11_BUSIEST,
            126.0,
            "memory",
        ),
        (
            "night 11, seeded 126",
            N11_RANGE,
            N11_BUSIEST,
            126.0,
            "seed",
        ),
        (
            "night 11, default 45",
            N11_RANGE,
            N11_BUSIEST,
            45.0,
            "memory",
        ),
        (
            "day 10, memory 126",
            D10_RANGE,
            D10_BUSIEST,
            126.0,
            "memory",
        ),
        ("day 10, default 45", D10_RANGE, D10_BUSIEST, 45.0, "memory"),
        (
            "1x, memory 45",
            (23_850.0, 25_206.0),
            24_528.0,
            45.0,
            "memory",
        ),
        (
            "1x, memory 58",
            (23_850.0, 25_206.0),
            24_528.0,
            58.0,
            "memory",
        ),
        (
            "1x, seeded 58",
            (23_850.0, 25_206.0),
            24_528.0,
            58.0,
            "seed",
        ),
    ];
    for (name, range, busiest, w, kind) in cases {
        let (old_cluster, new_cluster) = if kind == "seed" {
            // The lane's banded cluster: `w0 / 7.5` apart, 4.8 widths of 1.5 w0.
            let spacing = 0.2 * w / 1.5;
            let count = (4.8 * w * 1.5 / spacing - 1e-9).ceil() as usize + 1;
            (
                Cluster { count, spacing },
                Cluster::banded(w, measure::SEED_BAND),
            )
        } else {
            (Cluster::before(w), Cluster::spec(w))
        };
        let (old, _) = fit(range, busiest, (w, old_cluster), false);
        let (new, spacing) = fit(range, busiest, (w, new_cluster), false);
        let (found, dense, gap) = dense_of(&new.positions, &new.codes);
        let span = new_cluster.spacing * (new_cluster.count - 1) as f64;
        println!(
            "QFR_PLAN {name}: old {} RAWs {:.0} s (cluster {} x {:.1}); new {} RAWs {:.0} s (cluster {} x {:.1}, span {span:.0}), found {found} {dense} at {gap}, grid {spacing:.1}",
            old.codes.len(),
            old.seconds.unwrap(),
            old_cluster.count,
            old_cluster.spacing,
            new.codes.len(),
            new.seconds.unwrap(),
            new_cluster.count,
            new_cluster.spacing,
        );
        assert!(new.seconds.unwrap() <= measure::RUN_BUDGET * measure::SURVEY_LIMIT_S);
        assert!(found, "{name}: the cluster was not found");
        assert!(
            dense + 2 >= new_cluster.count && dense <= new_cluster.count + 8,
            "{name}: {dense}"
        );
        assert!(
            (gap as f64 - new_cluster.spacing).abs() <= 1.0,
            "{name}: {gap}"
        );
        let widths = if kind == "seed" { 12.0 } else { 10.0 };
        assert!(span >= widths * w - 1e-6, "{name}: {span}");
        if range.1 - range.0 < 2_000.0 {
            assert!(
                busiest - span / 2.0 >= range.0 - w && busiest + span / 2.0 <= range.1 + w,
                "{name}: the cluster runs past the range"
            );
        }
    }
}

/// Review of lane qf-survey (its mutation R2): the running line and the
/// stall timer count only the survey's own RAWs. While the host reports
/// another run (not ours), its count is not the survey's, though the host's
/// work still holds the stall timer off; once the run is ours, its count is.
#[test]
fn another_runs_raws_are_not_the_surveys() {
    let t0 = Instant::now();
    let mut w = super::super::tools::SurveyWatch::new(129, Some(327.0), t0);
    let s = snapshot(capturing(50), true);
    let later = |s: u64| t0 + std::time::Duration::from_secs(s);
    assert_eq!(w.observe(&s, false, later(1)), None);
    assert_eq!(w.done, 0);
    // The host busy with another run is not a stall, even past the limit.
    assert_eq!(w.observe(&s, false, later(90)), None);
    assert_eq!(w.done, 0);
    assert_eq!(w.observe(&s, true, later(91)), None);
    assert_eq!(w.done, 50);
}

/// Review of lane qf-survey (the architect's decision 4): a survey given up
/// on before the host named its run is watched within the Stop's wait; when
/// the host names it (here as sequence 5, not the guessed 3, which another
/// run took) and reports it capturing, the Stop goes to it.
#[test]
fn a_survey_named_after_its_give_up_is_still_stopped() {
    let dir = tempfile::tempdir().unwrap();
    let (mut ws, inbox, run) = surveying(dir.path());
    // The host names its runs; the survey's request is listed, not started:
    // another run (sequence 3) is still busy on the host.
    let mut waiting = capturing(0);
    waiting["sequence_id"] = json!(3);
    waiting["capabilities"]["run_request"] = json!(true);
    waiting["capture_requests"] = json!([{"id": "survey-req", "sequence_id": null}]);
    own_run::tests::dated_after_the_request(&run);
    let mut before = waiting.clone();
    before["sequence_id"] = json!(2);
    let asked = own_run::Asked::new(own_run::SURVEY, None, Some(1));
    let sent = OwnRun::sent(
        &snapshot(before, true),
        asked,
        "survey-req".into(),
        Instant::now(),
    );
    if let Calibration::Capturing { run, deadline, .. } = &mut ws.calibration {
        *run = sent;
        *deadline = Instant::now() - std::time::Duration::from_secs(1);
    }
    let c = ws.connection.as_ref().unwrap();
    c.replace(snapshot(waiting.clone(), true));
    ws.poll_tools();
    let Calibration::Failed(why) = &ws.calibration else {
        panic!("{}", ws.calibration.stage())
    };
    assert!(why.starts_with("The survey: not finished in time"), "{why}");
    assert!(
        ws.stop_unnamed.is_some(),
        "the unnamed survey is not watched"
    );
    // The host then starts it as sequence 5 and lists it under the request.
    let mut started = capturing(1);
    started["sequence_id"] = json!(5);
    started["capabilities"]["run_request"] = json!(true);
    started["capture_requests"] = json!([{"id": "survey-req", "sequence_id": 5,
        "run": run.file_name().unwrap().to_str().unwrap()}]);
    ws.connection
        .as_ref()
        .unwrap()
        .replace(with_folder(snapshot(started, true), &run));
    ws.poll_tools();
    let mut sent = Vec::new();
    while let Some(r) = inbox.command() {
        sent.push(format!("{:?}", r.command));
    }
    assert!(sent.iter().any(|c| c.starts_with("Stop")), "{sent:?}");
    assert!(ws.stop_unnamed.is_none());
}

/// Check of the follow-up: the owner's Stop (and a give-up) before a host
/// that names its runs has named the survey. The guessed number (the host's
/// at the send, plus one) is taken here by another survey with the same
/// manifest kind and positions, as the owner's next calibration's run can
/// be: before this check the Stop went to that run and its RAWs were marked
/// for deletion. Now nothing goes to it; the survey is stopped once the host
/// names it, and only its own RAWs are marked.
#[test]
fn a_stop_before_the_survey_is_named_waits_for_its_name() {
    for owner in [true, false] {
        let dir = tempfile::tempdir().unwrap();
        let (mut ws, inbox, run) = surveying(dir.path());
        own_run::tests::dated_after_the_request(&run);
        let mut before = capturing(0);
        before["sequence_id"] = json!(2);
        before["capabilities"]["run_request"] = json!(true);
        let sent = OwnRun::sent(
            &snapshot(before, true),
            own_run::Asked::new(own_run::SURVEY, None, Some(1)),
            "survey-req".into(),
            Instant::now(),
        );
        if let Calibration::Capturing { run, deadline, .. } = &mut ws.calibration {
            *run = sent;
            if !owner {
                *deadline = Instant::now() - std::time::Duration::from_secs(1);
            }
        }
        // Another run took sequence 3 (the guess) and is capturing; the
        // survey's request is listed, not started.
        let mut other = capturing(4);
        other["sequence_id"] = json!(3);
        other["capabilities"]["run_request"] = json!(true);
        other["capture_requests"] = json!([{"id": "other-req", "sequence_id": 3},
            {"id": "survey-req", "sequence_id": null}]);
        let other_state = with_folder(snapshot(other, true), &run);
        let c = ws.connection.as_ref().unwrap();
        c.replace(other_state.clone());
        if owner {
            ws.stop_calibration();
        }
        ws.poll_tools();
        ws.poll_tools();
        let mut sent = Vec::new();
        while let Some(r) = inbox.command() {
            sent.push(format!("{:?}", r.command));
        }
        assert!(
            !sent.iter().any(|c| c.starts_with("Stop")),
            "owner {owner}: the Stop went to another run: {sent:?}"
        );
        assert_eq!(
            ws.discard_sequence.as_ref().map(|d| d.0),
            None,
            "owner {owner}"
        );
        assert!(ws.stop_unnamed.is_some(), "owner {owner}");
        // The host names the survey as sequence 5 and takes it.
        let mut started = capturing(1);
        started["sequence_id"] = json!(5);
        started["capabilities"]["run_request"] = json!(true);
        started["capture_requests"] = json!([{"id": "other-req", "sequence_id": 3},
            {"id": "survey-req", "sequence_id": 5,
             "run": run.file_name().unwrap().to_str().unwrap()}]);
        ws.connection
            .as_ref()
            .unwrap()
            .replace(with_folder(snapshot(started, true), &run));
        ws.poll_tools();
        while let Some(r) = inbox.command() {
            sent.push(format!("{:?}", r.command));
        }
        assert!(
            sent.iter().any(|c| c.starts_with("Stop")),
            "owner {owner}: {sent:?}"
        );
        assert_eq!(
            ws.discard_sequence.as_ref().map(|d| d.0),
            owner.then_some(5),
            "owner {owner}"
        );
    }
}

/// Check of the follow-up: the watch of a survey the host has not named is
/// bounded by the Stop's wait after a give-up. A host that never names it:
/// the watch ends once the wait is over, and nothing is sent. Review of the
/// check: after the owner's Stop the watch goes on past the wait while the
/// host lists the request unstarted, and a survey the host names late is
/// still stopped, with a fresh wait, and its RAWs marked for deletion.
#[test]
fn the_watch_of_an_unnamed_survey_ends_with_its_wait() {
    let dir = tempfile::tempdir().unwrap();
    let (mut ws, inbox, run_dir) = surveying(dir.path());
    let mut waiting = capturing(0);
    waiting["sequence_id"] = json!(2);
    waiting["phase"] = json!("ready");
    waiting["busy"] = json!(false);
    waiting["capabilities"]["run_request"] = json!(true);
    waiting["capture_requests"] = json!([{"id": "survey-req", "sequence_id": null}]);
    let s = snapshot(waiting, true);
    let run = OwnRun::sent(
        &s,
        own_run::Asked::new(own_run::SURVEY, None, Some(1)),
        "survey-req".into(),
        Instant::now(),
    );
    ws.connection.as_ref().unwrap().replace(s);
    for owner in [false, true] {
        ws.stop_unnamed = Some((
            run.clone(),
            Instant::now() + std::time::Duration::from_secs(60),
            owner,
        ));
        ws.poll_tools();
        assert!(
            ws.stop_unnamed.is_some(),
            "owner {owner}: dropped inside its wait"
        );
        ws.stop_unnamed = Some((
            run.clone(),
            Instant::now() - std::time::Duration::from_secs(1),
            owner,
        ));
        ws.poll_tools();
        assert_eq!(
            ws.stop_unnamed.is_some(),
            owner,
            "owner {owner}: the give-up's watch ends with its wait, the owner's does not"
        );
        assert!(ws.stop_sequence.is_none() && ws.discard_sequence.is_none());
        while let Some(r) = inbox.command() {
            assert!(!format!("{:?}", r.command).starts_with("Stop"));
        }
    }
    // The owner's Stop, the wait long over: the host names the survey as
    // sequence 5 and takes it. The Stop goes to it.
    let mut started = capturing(1);
    started["sequence_id"] = json!(5);
    started["capabilities"]["run_request"] = json!(true);
    started["capture_requests"] = json!([{"id": "survey-req", "sequence_id": 5,
        "run": run_dir.file_name().unwrap().to_str().unwrap()}]);
    ws.connection
        .as_ref()
        .unwrap()
        .replace(with_folder(snapshot(started, true), &run_dir));
    ws.poll_tools();
    let mut sent = Vec::new();
    while let Some(r) = inbox.command() {
        sent.push(format!("{:?}", r.command));
    }
    assert!(sent.iter().any(|c| c.starts_with("Stop")), "{sent:?}");
    assert_eq!(ws.discard_sequence.as_ref().map(|d| d.0), Some(5));
    assert!(ws.stop_unnamed.is_none());
}

/// Review of lane qf-survey after rig day 12 (the ratchet): a width the
/// fall-back read from a sparse grid is held at the width the survey was
/// planned for, never coarser, and not remembered. Pass 2 read 146.3 from a
/// grid of about 1.3 frames a width against its remembered 114.1, and the
/// lens memory carried it into pass 3 (167.0). A grid of 2.8 frames a width
/// (night 11's 45-unit grid, 125.8) is trusted and remembered as before.
#[test]
fn a_sparse_fall_back_never_coarsens_the_step_nor_is_remembered() {
    let survey = |width: f64, fpw: Option<f64>| {
        let mut v = json!({"step": {"width": width, "suggested_step": 20},
            "summary": "Detail stays sharp over about 146 focus units."});
        if let Some(f) = fpw {
            v["step"]["fallback"] = json!({"grid_frames_per_width": f});
        }
        v
    };
    // Pass 2: held at its lens memory's 114.1.
    let mut v = survey(146.3, Some(1.28));
    assert!(measure::hold_sparse_fallback(&mut v, Some(114.1)));
    assert_eq!(v["step"]["width"], json!(114.1));
    assert_eq!(v["step"]["suggested_step"], json!(measure::step_for(114.1)));
    assert!(measure::step_for(114.1) < measure::step_for(146.3));
    assert_eq!(v["step"]["held"]["read"], json!(146.3));
    assert_eq!(measure::width_to_remember(&v), None);
    let summary = v["summary"].as_str().unwrap();
    assert!(
        summary.ends_with("The sharp depth is held at 114 units, the width this survey was planned for: it read 146 from too few frames to trust, so the step is not made coarser and the reading is not remembered."),
        "{summary}"
    );
    // A finer reading than planned is used, still not remembered.
    let mut v = survey(100.0, Some(1.5));
    assert!(measure::hold_sparse_fallback(&mut v, Some(114.1)));
    assert_eq!(v["step"]["width"], json!(100.0));
    assert_eq!(measure::width_to_remember(&v), None);
    // The default 45 caps nothing (no measurement); not remembered.
    let mut v = survey(138.8, Some(2.06));
    assert!(measure::hold_sparse_fallback(&mut v, None));
    assert_eq!(v["step"]["width"], json!(138.8));
    assert_eq!(measure::width_to_remember(&v), None);
    // A dense enough grid, and a cluster's own reading: as before.
    for (mut v, planned) in [
        (survey(125.8, Some(2.8)), Some(45.0)),
        (survey(123.5, None), Some(114.1)),
    ] {
        let before = v.clone();
        assert!(!measure::hold_sparse_fallback(&mut v, planned));
        assert_eq!(v, before);
        assert_eq!(measure::width_to_remember(&v), v["step"]["width"].as_f64());
    }
}

/// Check of the rig-day-12 fix: the cluster finder over every survey the
/// planner can produce. Widths 30 to 400 every 0.7 units; the known-width
/// cluster (41 at `w / 4`) and the sweep seed's (55 at `w0 / 4.5`); the grid
/// at 1, 1.25, 1.5 and 2 times `w0`; a 1,350- and a 6,000-unit range with the
/// busiest at three places and four fractional offsets; positions rounded and
/// clamped as the planner sends them. The reader must take every cluster
/// position that is a single long frame, and nothing but cluster positions and
/// grid frames inside the cluster or within one double gap of its ends.
#[test]
fn the_cluster_finder_takes_every_planned_cluster_whole() {
    let mut cases = 0usize;
    let mut failures: Vec<String> = Vec::new();
    let mut w = 30.0f64;
    while w <= 400.0 {
        for seeded in [false, true] {
            // A seed from the sweep is always over the default 45.
            if seeded && w <= measure::DEFAULT_DEPTH {
                continue;
            }
            let cluster = if seeded {
                Cluster::banded(w, measure::SEED_BAND)
            } else {
                Cluster::spec(w)
            };
            for k in [1.0, 1.25, 1.5, 2.0] {
                for (span, frac) in [
                    (1350.0f64, 0.2f64),
                    (1350.0, 0.5),
                    (6000.0, 0.5),
                    (6000.0, 0.8),
                ] {
                    for off in [0.0, 0.3, 0.5, 0.77] {
                        let range = (40_000.0, 40_000.0 + span);
                        let busiest = (range.0 + frac * span).round() + off;
                        let (positions, codes) = measure::survey_grid_with(
                            range,
                            busiest,
                            k * w,
                            cluster,
                            (LONG, SHORT),
                            REACH,
                        );
                        cases += 1;
                        let start = busiest - cluster.spacing * (cluster.count as f64 - 1.0) / 2.0;
                        let planned: std::collections::BTreeSet<u64> = (0..cluster.count)
                            .map(|i| (start + cluster.spacing * i as f64).round() as u64)
                            .collect();
                        let plan = classify(&as_shots(&positions, &codes)).unwrap();
                        let mut both = std::collections::BTreeSet::new();
                        for (p, c) in positions.iter().zip(&codes) {
                            if *c == SHORT {
                                both.insert(u64::from(*p));
                            }
                        }
                        let singles: Vec<u64> = planned
                            .iter()
                            .copied()
                            .filter(|p| !both.contains(p))
                            .collect();
                        let dense: std::collections::BTreeSet<u64> =
                            plan.dense.iter().map(|s| s.focus).collect();
                        let missing = singles.iter().filter(|p| !dense.contains(p)).count();
                        let reach = 2.0 * cluster.spacing.ceil() + 2.0;
                        let (lo, hi) = (
                            *planned.first().unwrap() as f64 - reach,
                            *planned.last().unwrap() as f64 + reach,
                        );
                        let extra = dense
                            .iter()
                            .filter(|f| {
                                !planned.contains(f) && !((lo..=hi).contains(&(**f as f64)))
                            })
                            .count();
                        if !plan.dense_is_cluster || missing > 0 || extra > 0 {
                            failures.push(format!(
                                "w {w:.1} {} grid x{k} span {span} at {frac} +{off}: cluster {} x {:.2}, singles {}, dense {}, missing {missing}, beyond {extra}",
                                if seeded { "seeded" } else { "known" },
                                cluster.count,
                                cluster.spacing,
                                singles.len(),
                                dense.len()
                            ));
                        }
                    }
                }
            }
        }
        w += 0.7;
    }
    let mut tally: std::collections::BTreeMap<String, usize> = Default::default();
    for f in &failures {
        let w: f64 = f[2..].split(' ').next().unwrap().parse().unwrap();
        let bucket = [30.0, 60.0, 120.0, 250.0, 401.0]
            .windows(2)
            .find(|b| w >= b[0] && w < b[1])
            .map_or("?".to_string(), |b| format!("{}-{}", b[0], b[1]));
        let kind = if f.contains("seeded") {
            "seeded"
        } else {
            "known"
        };
        let grid = f.split(" grid ").nth(1).unwrap().split(' ').next().unwrap();
        let beyond = !f.ends_with("beyond 0");
        *tally
            .entry(format!(
                "{kind} {grid} w {bucket}{}",
                if beyond { " BEYOND" } else { "" }
            ))
            .or_default() += 1;
    }
    println!(
        "QF_PROPERTY cases {cases}, failures {}; by kind, grid and width: {tally:?}",
        failures.len()
    );
    for f in failures.iter().step_by((failures.len() / 25).max(1)) {
        println!("QF_FAIL {f}");
    }
    assert!(failures.is_empty(), "{} of {cases} cases", failures.len());
}

/// The architect's decision after the check of the rig-day-12 fix: a first
/// calibration with nothing remembered and no sweep seed (the default 45)
/// whose width came from a sparse fall-back. When the dense cluster gave a
/// reading, it caps the width (the finer step) and the result says so; when
/// it gave none, the reading is used as before and the result says it came
/// from few frames. Neither is remembered.
#[test]
fn a_default_sparse_fall_back_is_capped_by_the_clusters_own_reading() {
    // Simulated on night 11: the default's grid thinned to 67.5 read 138.8;
    // its cluster (41 at 11.25, 4.0 of its widths) read 112.5.
    let mut v = json!({"step": {"width": 138.8, "suggested_step": 20,
            "fallback": {"grid_frames_per_width": 2.06,
                "cluster": {"width": 112.5, "positions": 41, "span_widths": 4.0}}},
        "summary": "Detail stays sharp over about 139 focus units."});
    assert!(measure::hold_sparse_fallback(&mut v, None));
    assert_eq!(v["step"]["width"], json!(112.5));
    assert_eq!(v["step"]["suggested_step"], json!(measure::step_for(112.5)));
    assert_eq!(v["step"]["held"]["cluster"], json!(112.5));
    assert_eq!(measure::width_to_remember(&v), None);
    let summary = v["summary"].as_str().unwrap();
    assert!(
        summary.ends_with(
            "The sharp depth is held at 112 units, what the survey's dense cluster read: every position together read 139 from too few frames to trust, so the step is not made coarser and the reading is not remembered."
        ),
        "{summary}"
    );
    // The cluster gave no width: the reading as before, said to come from
    // few frames, not remembered.
    let mut v = json!({"step": {"width": 138.8, "suggested_step": 20,
            "fallback": {"grid_frames_per_width": 2.06,
                "cluster": {"width": null, "positions": 41, "span_widths": null}}},
        "summary": "Detail stays sharp over about 139 focus units."});
    assert!(measure::hold_sparse_fallback(&mut v, None));
    assert_eq!(v["step"]["width"], json!(138.8));
    assert_eq!(measure::width_to_remember(&v), None);
    assert!(
        v["summary"].as_str().unwrap().ends_with(
            "The sharp depth 139 was read from too few frames to trust: it is used as it is and not remembered."
        )
    );
    // A planned width still caps first (lens memory or sweep): 114.1.
    let mut v = json!({"step": {"width": 146.3,
            "fallback": {"grid_frames_per_width": 1.28, "cluster": {"width": 90.0}}}});
    assert!(measure::hold_sparse_fallback(&mut v, Some(114.1)));
    assert_eq!(v["step"]["width"], json!(114.1));
}

/// Review of the check (452e5c033): the cluster finder on frames as a real
/// host returns them, which the property test above does not generate.
/// Widths 30 to 400 every 3.7 units, both cluster kinds, grids at 1 and 1.5
/// `w0`:
/// - a frame shot twice (a retake at a later order) changes nothing;
/// - a cluster at the end of the lens's travel (positions clamped there) and
///   a subject whose range is shorter than the cluster: found, nothing
///   beyond its ends but one double gap;
/// - one cluster frame missing (a group skipped): found, and nothing beyond
///   its ends, but a missing frame beside a grid pair leaves a triple gap
///   that splits it, and the reader keeps the larger piece. The losses are
///   printed (`QFR_DROP1`), not bounded: a piece too short falls back, and a
///   sparse fall-back is held.
#[test]
fn the_cluster_finder_on_frames_a_host_returns() {
    let mut cases = 0usize;
    let mut worst_drop = 0usize;
    let (mut drops, mut split, mut any) = (0usize, 0usize, 0usize);
    let mut w = 30.0f64;
    while w <= 400.0 {
        for seeded in [false, true] {
            if seeded && w <= measure::DEFAULT_DEPTH {
                continue;
            }
            let cluster = if seeded {
                Cluster::banded(w, measure::SEED_BAND)
            } else {
                Cluster::spec(w)
            };
            let half = cluster.spacing * (cluster.count as f64 - 1.0) / 2.0;
            let reach = 2.0 * cluster.spacing.ceil() + 2.0;
            for k in [1.0, 1.5] {
                // (range, busiest): ordinary; at the travel's far end, so the
                // cluster's upper part clamps; a range shorter than the cluster.
                let far = f64::from(REACH.1);
                let layouts = [
                    ((40_000.0, 41_350.0), 40_675.3),
                    ((far - 1_350.0, far - 10.0), far - 0.4 * half),
                    ((40_000.0, 40_300.0), 40_150.6),
                ];
                for (range, busiest) in layouts {
                    let (positions, codes) = measure::survey_grid_with(
                        range,
                        busiest,
                        k * w,
                        cluster,
                        (LONG, SHORT),
                        REACH,
                    );
                    let clamp = |x: f64| x.round().clamp(f64::from(REACH.0), far) as u64;
                    let planned: std::collections::BTreeSet<u64> = (0..cluster.count)
                        .map(|i| clamp(busiest - half + cluster.spacing * i as f64))
                        .collect();
                    let pairs: std::collections::BTreeSet<u64> = positions
                        .iter()
                        .zip(&codes)
                        .filter(|(_, c)| **c == SHORT)
                        .map(|(p, _)| u64::from(*p))
                        .collect();
                    let singles: Vec<u64> = planned
                        .iter()
                        .copied()
                        .filter(|p| !pairs.contains(p))
                        .collect();
                    let (lo, hi) = (
                        *planned.first().unwrap() as f64 - reach,
                        *planned.last().unwrap() as f64 + reach,
                    );
                    let read = |shots: Vec<Shot>| {
                        let plan = classify(&shots).unwrap();
                        let dense: std::collections::BTreeSet<u64> =
                            plan.dense.iter().map(|s| s.focus).collect();
                        let beyond = dense
                            .iter()
                            .filter(|f| !(lo..=hi).contains(&(**f as f64)))
                            .count();
                        (plan.dense_is_cluster, dense, beyond)
                    };
                    let shots = as_shots(&positions, &codes);
                    let (found, dense, beyond) = read(shots.clone());
                    cases += 1;
                    let missing = singles.iter().filter(|p| !dense.contains(p)).count();
                    assert!(
                        found && missing == 0 && beyond == 0,
                        "w {w:.1} {seeded} x{k} {range:?}: missing {missing}, beyond {beyond}"
                    );
                    // A retake: the cluster's middle frame shot again last.
                    let mid = singles[singles.len() / 2];
                    let mut again = shots.clone();
                    let mut r = again
                        .iter()
                        .find(|s| s.focus == mid && s.shutter == LONG)
                        .unwrap()
                        .clone();
                    r.order = again.len();
                    again.push(r);
                    let (_, dense2, beyond2) = read(again);
                    assert_eq!((dense2, beyond2), (dense.clone(), 0), "retake, w {w:.1}");
                    // One cluster frame missing, each in turn.
                    for &gone in &singles {
                        let fewer: Vec<Shot> = shots
                            .iter()
                            .filter(|s| !(s.focus == gone && s.shutter == LONG))
                            .cloned()
                            .collect();
                        let (found3, dense3, beyond3) = read(fewer);
                        let lost = singles
                            .iter()
                            .filter(|p| **p != gone && !dense3.contains(p))
                            .count();
                        worst_drop = worst_drop.max(lost);
                        if 2 * lost > singles.len() {
                            split += 1;
                        }
                        drops += 1;
                        any += usize::from(lost > 0);
                        assert!(
                            found3 && beyond3 == 0,
                            "drop {gone}, w {w:.1} {seeded} x{k}: lost {lost}, beyond {beyond3}"
                        );
                    }
                }
            }
        }
        w += 3.7;
    }
    println!(
        "QFR_DROP1 cases {cases}: one missing frame of {drops} cost more frames in {any}, at most {worst_drop}; over half the cluster lost in {split}"
    );
}

/// Check of the rig-day-12 fix, end to end: a pass's survey whose width came
/// from a fall-back on a sparse grid, read through the workspace as the
/// engine's result arrives and as the pass takes it. With a remembered width
/// (rig day 12, pass 2: memory 114.1, read 146.3 from 1.28 frames a width),
/// the step uses 114.1, the readout says it was held, and the lens memory
/// still seeds the next pass with 114.1. With nothing remembered and no seed
/// (the default 45), the reading is used as it is and nothing is remembered.
#[test]
fn a_held_width_reaches_the_plan_and_never_the_lens_memory() {
    for remembered in [Some(114.1), None] {
        let dir = tempfile::tempdir().unwrap();
        let (mut ws, _inbox, _run) = surveying(dir.path());
        let memory = dir.path().join("capture-lens-memory.json");
        if let Some(w) = remembered {
            let mut m = measure::LensMemory::default();
            m.record(60_990.0, Some(w), None, 1_797_590_000);
            m.save(&memory).unwrap();
        }
        // The default's grid is thinned to 67.5 at the close-up (2.06 frames a
        // width read); a remembered 114.1 plans its grid at 114.1 (1.28).
        let (read, planned_w0, grid, source) = match remembered {
            Some(w) => (146.3, w, w, "lens memory"),
            None => (138.8, 45.0, 67.5, "default"),
        };
        if let Some(p) = ws.pass.facts.survey_plan.as_mut() {
            p.w0 = planned_w0;
            p.source = source;
        }
        ws.pass.facts.busiest = Some(60_990);
        let survey = json!({"step": {"width": read, "suggested_step": 20,
                "source": "every long position (the dense cluster gave no width)",
                "fallback": {"reason": "every long position (the dense cluster gave no width)",
                    "grid_frames_per_width": read / grid}},
            "census": {"top": 1.0}, "summary": "Detail stays sharp over about 146 focus units."});
        let job = super::super::tools::EngineJob::finished(Ok(survey));
        ws.restore_four_after_calibration = false;
        ws.calibration = Calibration::Measuring {
            restore_four: false,
            run: dir.path().join("not-a-run"),
            job,
            round: 1,
            spacing: 12,
            deadline: Instant::now() + std::time::Duration::from_secs(300),
            ended: None,
        };
        let mut ready = capturing(0);
        ready["phase"] = json!("ready");
        ready["busy"] = json!(false);
        ready["editable"] = json!(true);
        ws.connection
            .as_ref()
            .unwrap()
            .replace(snapshot(ready, true));
        ws.poll_tools();
        let Calibration::Done(v) = &ws.calibration else {
            panic!("{}", ws.calibration.stage())
        };
        let want = remembered.unwrap_or(read);
        assert_eq!(v["survey"]["step"]["width"], json!(want), "{remembered:?}");
        assert_eq!(v["survey"]["step"]["held"]["read"], json!(read));
        assert_eq!(v["width"], json!(want));
        // Review of the check: the step the plan is offered is the held one.
        assert_eq!(v["suggested_step"], json!(measure::step_for(want)));
        // The pass takes it: the lens memory is not written with it.
        let s = ws.connection.as_ref().unwrap().snapshot();
        ws.poll_pass(&s, Instant::now());
        assert!(ws.pass.facts.survey.is_some(), "{}", ws.pass.stage_name());
        let seed = measure::LensMemory::load(&memory).seed(60_990.0).0;
        assert_eq!(seed, remembered, "the next pass's seed");
        let row = ws
            .pass
            .rows()
            .into_iter()
            .find(|r| r[0] == "Sharp depth")
            .unwrap();
        println!("QF_HELD {remembered:?}: {row:?}");
        match remembered {
            Some(_) => assert_eq!(
                row[1],
                "114 units, held: the survey read 146 from too few frames; not remembered"
            ),
            None => assert_eq!(row[1], "139 units, from too few frames; not remembered"),
        }
    }
}

/// A live view simulated from a run's long RAWs (the grounding's
/// `sim-live.py`, ported): each RAW's 2 x 2 quads averaged, reduced to the
/// camera's 1024 x 680 preview by box means, toned as a preview (0.4 of the
/// middle frame's 90th percentile at mid-grey, gamma 2.2), then read by the
/// sweep's own tile measure, peaks and curve width. Frames are taken
/// nearest a lattice of `QF_SPACING` units (default the sweep's 187.5).
/// Ignored by default: run with `QF_RAW_RUN` set to a run folder (read
/// only). Prints one line of results.
#[test]
#[ignore]
fn the_sweep_curve_width_simulated_from_raws() {
    let Ok(run) = std::env::var("QF_RAW_RUN") else {
        return;
    };
    let spacing: f64 = std::env::var("QF_SPACING")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(187.5);
    let (shots, _) = strehl_cli::survey_cmd::shots(std::path::Path::new(&run)).unwrap();
    let mut count: std::collections::BTreeMap<u64, usize> = Default::default();
    for s in &shots {
        *count.entry(s.shutter).or_default() += 1;
    }
    let long = *count.iter().max_by_key(|(_, n)| **n).unwrap().0;
    let mut longs: Vec<&strehl_cli::survey_cmd::Shot> = shots
        .iter()
        .filter(|s| s.shutter == long && s.tier == "base")
        .collect();
    longs.sort_by_key(|s| (s.focus, s.order));
    longs.dedup_by_key(|s| s.focus);
    let (lo, hi) = (longs[0].focus as f64, longs[longs.len() - 1].focus as f64);
    let mut picked: Vec<&strehl_cli::survey_cmd::Shot> = Vec::new();
    let mut at = lo;
    while at <= hi + 0.5 {
        let s = longs
            .iter()
            .min_by(|a, b| {
                (a.focus as f64 - at)
                    .abs()
                    .total_cmp(&(b.focus as f64 - at).abs())
            })
            .unwrap();
        if picked.last().is_none_or(|p| p.focus != s.focus) {
            picked.push(s);
        }
        at += spacing;
    }
    const W: usize = 1024;
    const H: usize = 680;
    let mut lumas: Vec<(f64, Vec<f32>)> = Vec::new();
    for s in &picked {
        let f = strehl_raw::decode(&s.path).unwrap();
        let (qw, qh) = (f.active.width / 2, f.active.height / 2);
        let black = f.levels.black;
        let quad = |i: usize, j: usize| -> f32 {
            let (x, y) = (f.active.x + 2 * i, f.active.y + 2 * j);
            let a = |x: usize, y: usize| f32::from(f.data[y * f.stride + x]) - black;
            0.25 * (a(x, y) + a(x + 1, y) + a(x, y + 1) + a(x + 1, y + 1))
        };
        let (sx, sy) = (qw as f64 / W as f64, qh as f64 / H as f64);
        let mut out = vec![0.0f32; W * H];
        for (y, row) in out.chunks_mut(W).enumerate() {
            let (y0, y1) = (
                (y as f64 * sy) as usize,
                (((y + 1) as f64 * sy) as usize).min(qh),
            );
            for (x, v) in row.iter_mut().enumerate() {
                let (x0, x1) = (
                    (x as f64 * sx) as usize,
                    (((x + 1) as f64 * sx) as usize).min(qw),
                );
                let mut sum = 0.0f64;
                for j in y0..y1.max(y0 + 1) {
                    for i in x0..x1.max(x0 + 1) {
                        sum += f64::from(quad(i, j));
                    }
                }
                *v = (sum / ((y1.max(y0 + 1) - y0) * (x1.max(x0 + 1) - x0)) as f64) as f32;
            }
        }
        lumas.push((s.focus as f64, out));
    }
    let mid = &lumas[lumas.len() / 2].1;
    let mut sorted = mid.clone();
    sorted.sort_by(f32::total_cmp);
    let k = sorted[(0.9 * (sorted.len() - 1) as f64) as usize].max(1.0);
    let frames: Vec<sweep::FrameTiles> = lumas
        .iter()
        .map(|(p, l)| {
            let toned: Vec<f32> = l
                .iter()
                .map(|v| (v / (2.5 * k)).clamp(0.0, 1.0).powf(1.0 / 2.2))
                .collect();
            sweep::frame_tiles(&toned, W, H, *p)
        })
        .collect();
    let peaks = sweep::peaks(&frames, measure::DEFAULT_DEPTH, 0.0).unwrap();
    let width = sweep::curve_width(&frames, &peaks);
    println!(
        "QF_RESULT run={run} spacing={spacing} frames={} first={} last={} kept={} range={:?} busiest={:?} curve_width={:?}",
        frames.len(),
        picked[0].focus,
        picked[picked.len() - 1].focus,
        peaks.kept,
        peaks.range,
        peaks.busiest,
        width
    );
}
