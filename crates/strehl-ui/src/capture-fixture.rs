//! Offscreen fixtures for the Capture station (`--capture-fixture`): a
//! planned stack, a capture in flight and glance mode, from a fabricated
//! host state and synthetic pictures. A fixture connection sends nothing; no
//! camera, light or Pi is reached. For checking the screens against the
//! mockups and for tests.
use std::sync::Arc;
use std::time::{Duration, Instant, SystemTime};

use eframe::egui::{Color32, ColorImage};
use serde_json::{Value, json};

use super::follow::{self, Progress};
use super::test_shot::RawLevels;
use crate::capture_aids::{Peaking, PreviewLevels};
use crate::capture_client::{Snapshot, StoredRaws};

/// Which screen a fixture shows.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Fixture {
    Plan,
    Flight,
    Glance,
}

impl Fixture {
    pub fn parse(name: &str) -> Option<Self> {
        match name {
            "plan" => Some(Self::Plan),
            "flight" => Some(Self::Flight),
            "glance" => Some(Self::Glance),
            _ => None,
        }
    }
}

/// The calibration pass's facts for the fixtures (spec 9, S2): a sweep
/// over the fixture's subject (the oval of [`subject_image`] at 960 x 640,
/// in focus from 37,100 at its left to 37,764 at its right), and, once
/// `surveyed`, a survey read from RAW.
pub(crate) fn pass_facts(surveyed: bool) -> super::measure::Facts {
    let (w, h) = (960usize, 640usize);
    let (cols, rows) = (w / super::sweep::TILE, h / super::sweep::TILE);
    let inside = |fx: f64, fy: f64| {
        let (dx, dy) = ((fx - 0.5) / 0.34, (fy - 0.52) / 0.30);
        dx * dx + dy * dy <= 0.92
    };
    let focus_at = |fx: f64| 37_100.0 + 664.0 * ((fx - 0.16) / 0.68).clamp(0.0, 1.0);
    let focus: Vec<Option<f64>> = (0..cols * rows)
        .map(|t| {
            let (fx, fy) = (
                (t % cols) as f64 / cols as f64 + 0.5 / cols as f64,
                (t / cols) as f64 / rows as f64 + 0.5 / rows as f64,
            );
            // A few tiles with no peak, as a real sweep leaves.
            (inside(fx, fy) && (t * 7919) % 23 != 0).then(|| focus_at(fx).round())
        })
        .collect();
    let kept = focus.iter().flatten().count();
    let peaks = super::sweep::Peaks {
        cols,
        rows,
        focus,
        range: Some((37_100.0, 37_764.0)),
        busiest: Some(37_430.0),
        kept,
        at_first: 0,
        at_last: 0,
        prominent: kept + 12,
        window: (34_430.0, 40_430.0),
        offset: 22.5,
    };
    let survey = surveyed.then(|| {
        // 64 px tiles of the 9,504 x 6,336 sensor.
        let (c, r) = (148usize, 99usize);
        let focus: Vec<Value> = (0..c * r)
            .map(|t| {
                let (fx, fy) = (
                    (t % c) as f64 / c as f64 + 0.5 / c as f64,
                    (t / c) as f64 / r as f64 + 0.5 / r as f64,
                );
                if inside(fx, fy) && (t * 104_729) % 31 != 0 {
                    json!(focus_at(fx).round())
                } else {
                    Value::Null
                }
            })
            .collect();
        json!({
            "subject":{"area_share":0.287},
            "depth":{"in_focus_first":37_112.0,"in_focus_last":37_758.0,"reaches_first":false,"reaches_last":false,
                "suggested_start":37_087.0,"suggested_end":37_783.0,
                "per_position":(0..24).map(|i| {
                    let at = 36_980.0 + 45.0 * f64::from(i);
                    // Tiles in focus: none outside the range, a band of the
                    // oval's width inside it.
                    let n = if (37_112.0..=37_758.0).contains(&at) {
                        (420.0 * (1.0 - ((at - 37_435.0) / 400.0).powi(2))).round()
                    } else {
                        0.0
                    };
                    json!([at, n])
                }).collect::<Vec<_>>()},
            "maps":{"cols":c,"rows":r,"tile_px":64,"focus":focus,
                "subject":(0..c * r).map(|t| inside((t % c) as f64 / c as f64 + 0.5 / c as f64,
                    (t / c) as f64 / r as f64 + 0.5 / r as f64)).collect::<Vec<_>>(),
                // The body's level: brighter to the right; a few glints.
                "level":(0..c * r).map(|t| 0.004 + 0.5 * ((t % c) as f64 / c as f64).powi(3)).collect::<Vec<_>>(),
                "glint":(0..c * r).map(|t| if (t * 7919) % 53 == 0 { 2.0 + 40.0 * ((t % 97) as f64 / 97.0) } else { 0.3 }).collect::<Vec<_>>(),
                "long_s":1.0},
            "step":{"width":45.0,"width_p10":35.0,"width_p90":59.0,"suggested_step":6,"positions":25,"spacing":9.0,"width_low":false,
                // C2's measurement (the dense f/8 stack's figures).
                "coherent":{"positions":25,"step":9.0,"tiles":24,"tiles_considered":61,
                    "bands":[{"lo":0.06,"hi":0.12,"width":70.0,"width_planes":7.8,"snr":40.0,"signal":true},
                             {"lo":0.12,"hi":0.18,"width":52.0,"width_planes":5.8,"snr":9.0,"signal":true},
                             {"lo":0.18,"hi":0.26,"width":44.0,"width_planes":4.9,"snr":2.6,"signal":true}],
                    "finest_band":2,"width":44.0,"step_offered":19,"no_signal":[],"kappa_median":3.1,"notes":[]}},
            "body":{"top":0.62,"g":{"p50":0.008}},
            "census":{"top":30.1},
            "shutters":{"long_effective_s":1.0,"short_effective_s":0.03125},
            "positions":{"pairs":13}
        })
    });
    super::measure::Facts {
        peaks: Some(peaks),
        sweep_seconds: Some(36.2),
        sweep_positions: 33,
        // Where the fixture's lens stands: every tile at full colour.
        busiest: Some(37_556),
        test_top: Some(0.48),
        shutters: Some((65_537, 65_568)),
        light_on_seconds: Some(240.0),
        f_number: Some(560),
        aperture_check: None,
        aperture_note: None,
        compare_plan: None,
        survey,
        preview_size: Some([w, h]),
        revision: 1 + u64::from(surveyed),
        proofs: if surveyed {
            vec![super::measure::ProofResult {
                verdict: "pass".into(),
                reason: None,
                retake: false,
                local_px: Some(0.31),
                limit_px: Some(0.51),
                residual_px: Some(0.09),
                seconds: 20.8,
                map: Some((
                    148,
                    99,
                    64.0,
                    (0..148 * 99)
                        .map(|t| 0.2 + 0.25 * (((t * 7919) % 97) as f32 / 97.0))
                        .collect(),
                )),
            }]
        } else {
            Vec::new()
        },
        proofs_wanted: usize::from(surveyed),
        survey_run: None,
        lens_cut: (None, None),
        // C3's probe, as `strehl stillness probe` writes it.
        stillness: surveyed.then(|| {
            json!({"kind":"stillness-probe","measured_unix_ms":1_796_906_514_061u64,
                "long_s":3.2,"short_s":0.4,
                "probe":{"tiles":32,"tiles_total":888,"members":4,"kept":[0.992,0.981],
                    "kept_se":[0.002,0.005],"kept_err":[0.009,0.025],
                    "blur_px":0.12,"blur_px_se":0.02,"inconclusive":false,"reasons":[]},
                "long_placement":{"drift_rms":[0.06,0.15],"past_half":[]}})
        }),
        stillness_wanted: false,
        survey_left_out: None,
        exposure_rule: None,
        sweep_curve: None,
        survey_plan: None,
        survey_progress: None,
    }
}

/// Lane step-offer (`plan+step-offer`): a survey's `step.coherent` whose
/// finest band is 23.1 units wide (as measured on a weevil, rig night 7), so
/// the planner offers a coarser step over the fixture's range.
pub(crate) fn measured_width() -> Value {
    json!({"positions":25,"step":9.0,"tiles":24,"tiles_considered":61,
        "bands":[{"lo":0.06,"hi":0.12,"width":41.0,"width_planes":4.6,"snr":40.0,"signal":true},
                 {"lo":0.12,"hi":0.18,"width":29.5,"width_planes":3.3,"snr":9.0,"signal":true},
                 {"lo":0.18,"hi":0.26,"width":23.1,"width_planes":2.6,"snr":2.6,"signal":true}],
        "finest_band":2,"width":23.1,"step_offered":10,"no_signal":[],"notes":[]})
}

/// A textured oval on black, as a camera preview of a small subject.
pub(crate) fn subject_image(width: usize, height: usize, sharp: f32) -> ColorImage {
    let mut image = ColorImage::filled([width, height], Color32::BLACK);
    let (cx, cy) = (width as f32 * 0.5, height as f32 * 0.52);
    let (rx, ry) = (width as f32 * 0.34, height as f32 * 0.30);
    for y in 0..height {
        for x in 0..width {
            let (dx, dy) = ((x as f32 - cx) / rx, (y as f32 - cy) / ry);
            let r = dx * dx + dy * dy;
            if r > 1.0 {
                continue;
            }
            let band = ((dx * 9.0).sin() * 0.5 + 0.5) * sharp + 0.5 * (1.0 - sharp);
            let speckle = (((x * 7919 + y * 104_729) % 97) as f32 / 97.0 - 0.5) * 0.25 * sharp;
            let v = (0.25 + 0.55 * band + speckle).clamp(0.0, 1.0) * (1.0 - r * 0.35);
            image.pixels[y * width + x] = Color32::from_rgb(
                (40.0 + 60.0 * v) as u8,
                (90.0 + 150.0 * v) as u8,
                (110.0 + 120.0 * v) as u8,
            );
        }
    }
    image
}

fn plan_state() -> Value {
    let samples: Vec<Value> = (0..33)
        .map(|i| {
            let position = 36_980 + i * 28;
            let inside = (37_100..=37_764).contains(&position);
            let peak = if inside {
                0.45 + 0.4 * ((f64::from(position - 37_100) / 664.0) * 3.0).sin().abs()
            } else {
                0.04
            };
            json!({"position":position,"scores":vec![peak; 24]})
        })
        .collect();
    json!({"camera_revision":4,"plan_revision":3,"sequence_id":2,"phase":"ready","connected":true,
        "busy":false,"editable":true,"message":"Connected · A7CR four-shot pixel shift saves to the PC",
        "demo":false,"camera_model":"ILCE-7CR","usb_speed_mbps":5000,"position":37556,
        "plan":{"start":37100,"end":37764,"step":7,"settle_ms":500,"approach":128,"capture_timeout_s":120},
        "start_set":true,"end_set":true,"planned":96,"initial_seconds":540.0,"shots_per_plane":4,
        "pixel_shift_options":[1,4],"raw_max_bytes":130_000_000u64,"storage_required_bytes":23_966_836_736u64,
        "storage_frame_bytes":60_950_000u64,"storage_frame_basis":"iso_history",
        "storage":{"mode":"host-pc","free_bytes":371_000_000_000u64},
        "power":{"light":{"on":true,"watts":41.0},"camera":{"on":true,"watts":2.1,"on_for_s":240,"on_for_known":true},"available":true,
            "can_start_camera":false,"can_stop_camera":true,"can_manage":true,"manage_stack":true,"warmup_seconds":5},
        "exposure":{"iso":100,"shutter":65544,"f_number":560,"f_number_options":[560,630,710,800,900,1000,1100,1300,1400,1600,1800,2000,2200],"iso_options":[100,200,400,800,1600,3200],
            "shutter_options":[65561,65556,65551,65549,65546,65544,65542,65541,65540,65539,262154,65538,393226,524298,65537],"writable":true,"mode":"M","problem":null},
        "preview":{"available":true,"fresh":true,"generation":7,"age_seconds":0.2,"width":960,"height":640},
        "samples":samples,"magnifier_ratios":[0,59,117],"magnifier_current":59,
        "suggestion":{"start":37100,"end":37764,"supported_tiles":20,"clipped":false,"explanation":"Sharp detail from 37,100 to 37,764"},
        "capabilities":{"test_shot":true,"exposure_check":true,"max_retakes":true,"queue_retakes":true,"new_plan":true,"aperture":true},
        "retakes":{"max":2,"limit":5,"accepted":false,"queued":[],"run":null,"followup":null},
        "error_correction":false,
        "schedule":{"job":null,"error":null},"pending_control":0,"completed":0,"total":0})
}

/// `plan+survey`: a host that takes a shutter per position and holds a
/// subject outline (plans X1, S1), for the rows and tools they bring.
pub(crate) fn survey_snapshot() -> Snapshot {
    let mut state = plan_state();
    state["capabilities"]["exposure_tiers"] = json!(true);
    state["capabilities"]["subject"] = json!(true);
    state["plan"]["subject"] = json!({"rings":[[[0.18,0.22],[0.62,0.14],[0.83,0.4],[0.74,0.78],
        [0.34,0.86],[0.12,0.6]]],"reference_focus":37500,"rate_ppm":null,
        "provenance":{"kind":"auto"}});
    snapshot_from(Fixture::Plan, state)
}

/// What Calibrate step reports from a two-shutter survey (`strehl survey`
/// on the pronotum, 2026-11-24, the fields the desktop reads).
pub(crate) fn survey_result() -> Value {
    json!({"width":72.3,"suggested_step":10,
        "summary":"Subject found (28.7 % of the frame), sharp from focus 37,100 to 37,764. Suggested: the highlight pass.",
        "survey":{"advice":{"suggested":"highlight_pass",
            "highlight_pass":{"base_code":1310730,"short_code":65561},
            "protect":{"code":65561},
            "accept":{"code":1310730,"pinned_sites_per_plane":9341.7},
            "body_first":{"code":2_097_162,"s":3.17,"stops":0.67,"rungs":[1310730,65561],
                "every":1,"body_share":0.006,"body_pinned_share":0.001,
                "seconds_per_plane":5.21,"suggested_seconds_per_plane":2.02}},
            "census":{"top":2.55}}})
}

/// `plan+program`, `flight+warming` (C1): a host with the program's
/// settings (the warm-up by drift, sentinels on) and the camera's warmth,
/// four minutes after switch-on; `warming`: a capture waiting for it.
pub(crate) fn add_program(s: &mut Snapshot, warming: bool) {
    use strehl_capture::program::{AgeSource, ProgramSettings, WarmUpMode, Warmth};
    let mut settings = ProgramSettings::off();
    settings.warm_up.mode = WarmUpMode::Rate;
    settings.sentinels.enabled = true;
    let age = std::time::Duration::from_secs(240);
    let warmth = Warmth::new(&settings.warm_up, age, true, AgeSource::Plug);
    let mut state = s.state.clone();
    for key in ["program", "camera_warm_up", "sentinels"] {
        state["capabilities"][key] = json!(true);
    }
    state["program"] = json!({"settings":settings,"sentinel_groups":5,"sentinel_seconds":51.0,
        "warm_up_wait_s":warmth.wait_s});
    state["camera_warmth"] = warmth.json();
    if warming {
        let mut camera = warmth.json();
        camera["target"] = json!(settings.warm_up.target());
        for (key, value) in [
            ("completed", json!(0)),
            ("position", json!(36_972)),
            ("message", json!("Warming the camera")),
            (
                "timer",
                json!({"elapsed":95.0,"remaining":warmth.wait_s + 600.0,"finished":false,"paused":false}),
            ),
            (
                "starting",
                json!({"stage":"camera","elapsed":95.0,"seconds":warmth.wait_s,"camera":camera}),
            ),
        ] {
            state[key] = value;
        }
        state["storage"]["captured_frames"] = json!(0);
        state["storage"]["saved_frames"] = json!(0);
        state["storage"]["pending_frames"] = json!(0);
    }
    s.set_state(state);
}

/// C8: holds on the host (`plan+holds`, `plan+holds-schedule`,
/// `flight+holds`): a command on the host, a command on this desktop and an
/// `ask` hold; in flight one held, one failed release and a reminder.
pub(crate) fn add_holds(s: &mut Snapshot, flight: bool) {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis() as u64;
    let mut state = s.state.clone();
    state["capabilities"]["holds"] = json!(true);
    let mut holds = json!({
        "entries": [
            {"name":"Heating","route":"command","on":"host","enabled":true,"settle_s":120,"max_minutes":30,"on_fail":"stop","when":"always","has_check":true},
            {"name":"Fan","route":"command","on":"desktop","enabled":true,"settle_s":0,"max_minutes":90,"on_fail":"continue","when":"always","desktop_connected":true},
            {"name":"Pump","route":"outlet","enabled":false,"settle_s":10,"max_minutes":90,"on_fail":"stop","when":"always"},
            {"name":"Fridge","route":"ask","line":"Fridge off?","enabled":true,"settle_s":0,"max_minutes":90,"on_fail":"stop","when":"always"},
        ],
        "settings_file": "/etc/strehl-capture/holds.json",
        "active": [], "alerts": [], "reminders": [], "confirmed": [],
        "plan": {"names":["Heating","Fan","Fridge"],"settle_s":120,
            "caps":[{"name":"Heating","after_plane":212,"planned":300,"message":"Heating will be released after plane 212 of 300"}]},
        "schedule_warnings": [
            "Fan is run by a desktop: if none is connected at the start, it fails (the stack is shot and marked)",
            "Fridge is by hand: the scheduled stack lists the reminder and proceeds",
        ],
        "test": {"name":"Heating","state":"done","hold":"held","released":true},
    });
    if flight {
        holds["active"] = json!([
            {"name":"Heating","route":"command","state":"held","test":false,"until_unix_ms": now + 38 * 60_000},
            {"name":"Fan","route":"command","state":"failing","test":false},
        ]);
        holds["alerts"] =
            json!([{"name":"Fan","message":"Fan could not be released: `release` exited with 4"}]);
        holds["reminders"] = json!(["Fridge"]);
        holds["test"] = Value::Null;
    }
    state["holds"] = holds;
    s.holds_desktop = json!({"settings_file":"C:\\Users\\you\\AppData\\Local\\Strehl\\holds.json","names":["Fan"]});
    s.set_state(state);
}

/// C8, lane c8b (`plan+holds-c8b`, `flight+holds-c8b`): the holds above
/// with two made in the UI (an outlet and an `ask`), the watchdog's standing
/// notice from the host and this desktop, and Heating kept standing for the
/// calibration's review, still settling.
pub(crate) fn add_holds_c8b(s: &mut Snapshot, flight: bool) {
    add_holds(s, flight);
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis() as u64;
    let mut state = s.state.clone();
    state["capabilities"]["hold_define"] = json!(true);
    state["capabilities"]["hold_stand"] = json!(true);
    let h = &mut state["holds"];
    for e in h["entries"].as_array_mut().unwrap() {
        let ui = e["name"] == "Pump" || e["name"] == "Fridge";
        e["defined"] = json!(if ui { "ui" } else { "file" });
        if e["name"] == "Pump" {
            e["outlet"] = json!({"id": "shellyplugusg4-001122334455"});
        }
    }
    h["watchdog_warning"] = json!(strehl_capture::hold::WATCHDOG_IN_JOB);
    if !flight {
        h["active"] = json!([{"name":"Heating","route":"command","state":"held","test":false,
            "standing":true,"outcome":"held","held_at_unix_ms": now - 30_000,
            "settle_until_unix_ms": now + 90_000, "until_unix_ms": now + 29 * 60_000}]);
    }
    s.holds_desktop["watchdog_warning"] = json!(strehl_capture::hold::WATCHDOG_IN_JOB);
    s.set_state(state);
}

/// Lane session-hold (`plan+holds-kept`): the holds above before a Start,
/// Heating kept after the last stack for the next one (12 min left, its cap
/// counted from its first hold-on 38 min ago), so no settle, and a plan that
/// runs past that cap.
pub(crate) fn add_holds_kept(s: &mut Snapshot) {
    add_holds(s, false);
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis() as u64;
    let mut state = s.state.clone();
    state["capabilities"]["hold_stand"] = json!(true);
    let h = &mut state["holds"];
    h["active"] = json!([{"name":"Heating","route":"command","state":"held","test":false,
        "standing":true,"outcome":"held","held_at_unix_ms": now - 38 * 60_000,
        "settle_until_unix_ms": now - 36 * 60_000, "until_unix_ms": now - 38 * 60_000 + 90 * 60_000,
        "kept_until_unix_ms": now + 12 * 60_000}]);
    h["entries"][0]["max_minutes"] = json!(90);
    h["plan"]["settle_s"] = json!(0);
    h["plan"]["caps"] = json!([{"name":"Heating","after_plane":212,"planned":300,"kept":true,"held_min":38,
        "message":"Heating will be released after plane 212 of 300: it has been held 38 of its 90 minutes"}]);
    h["test"] = Value::Null;
    s.set_state(state);
}

/// Lane cap-words: rig day 10's fifth stack (B5) as the plan view saw it
/// before its Start (13:39:54): 70 planes from 58000 to 59173 at step 17,
/// 2.5 s four-shot, a highlight ladder every second plane (1/8 s and 1/80
/// s, four shots), managed power off; Heating (`on: desktop`, settle 900 s,
/// cap 90 min) kept from the stack before, held since 74 min, its cap 948.6
/// s ahead (13:55:42.6). `inside`: the same with the cap 40 min ahead (the
/// plan ends inside it).
pub(crate) fn add_cap_kept(s: &mut Snapshot, inside: bool) {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis() as u64;
    let mut state = s.state.clone();
    b5_plan(&mut state);
    let cap_in: u64 = if inside { 40 * 60_000 } else { 948_600 };
    let until = now + cap_in;
    let held_at = until - 90 * 60_000;
    state["capabilities"]["holds"] = json!(true);
    state["capabilities"]["hold_stand"] = json!(true);
    state["holds"] = json!({
        "entries": [heating_entry()],
        "settings_file": "/etc/strehl-capture/holds.json",
        "active": [{"name":"Heating","route":"command","state":"held","test":false,
            "standing":true,"outcome":"held","held_at_unix_ms": held_at,
            "settle_until_unix_ms": held_at + 900_000, "until_unix_ms": until,
            "kept_until_unix_ms": now + 299_000, "desktop": "fixture"}],
        "alerts": [], "reminders": [], "confirmed": [],
        // As the host said on day 10: the plan takes Heating with no settle
        // left, and no cap line.
        "plan": {"names":["Heating"],"settle_s":0,"caps":[],"ask":[],"desktop":["Heating"]},
        "schedule_warnings": [],
    });
    s.holds_desktop = json!({"settings_file":"C:\\Users\\you\\AppData\\Local\\Strehl\\holds.json","names":["Heating"]});
    s.set_state(state);
}

/// Lane cap-words: a fresh Heating hold (settle 900 s, cap 90 min) and a
/// plan whose settle plus stack runs past its cap: B5's exposure over 300
/// planes (about 87 min of planes after the 15 min settle).
pub(crate) fn add_cap_fresh(s: &mut Snapshot) {
    let mut state = s.state.clone();
    b5_plan(&mut state);
    state["plan"]["end"] = json!(58000 + 299 * 17);
    state["planned"] = json!(300);
    state["capabilities"]["holds"] = json!(true);
    state["holds"] = json!({
        "entries": [heating_entry()],
        "settings_file": "/etc/strehl-capture/holds.json",
        "active": [], "alerts": [], "reminders": [], "confirmed": [],
        "plan": {"names":["Heating"],"settle_s":900,"caps":[],"ask":[],"desktop":["Heating"]},
        "schedule_warnings": [],
    });
    s.holds_desktop = json!({"settings_file":"C:\\Users\\you\\AppData\\Local\\Strehl\\holds.json","names":["Heating"]});
    s.set_state(state);
}

/// Lane cap-words (`flight+capped`): B5 at plane 56 of 70, its Heating
/// released by its cap 30 s ago, the run's journal marking the stack from
/// plane 54.
pub(crate) fn add_capped(s: &mut Snapshot) {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis() as u64;
    let mut state = s.state.clone();
    b5_plan(&mut state);
    let until = now - 30_000;
    state["completed"] = json!(55);
    state["total"] = json!(70);
    state["message"] = json!("Plane 56 of 70 · focus 58935");
    state["capabilities"]["holds"] = json!(true);
    state["holds"] = json!({
        "entries": [heating_entry()],
        "settings_file": "/etc/strehl-capture/holds.json",
        "active": [{"name":"Heating","route":"command","state":"released","test":false,
            "standing":false,"outcome":"held","ended":"cap","held_at_unix_ms": until - 90 * 60_000,
            "until_unix_ms": until, "released_at_unix_ms": until + 10_300, "desktop": "fixture"}],
        "alerts": [], "reminders": [], "confirmed": [],
        "plan": {"names":["Heating"],"settle_s":0,"caps":[]},
        "schedule_warnings": [],
    });
    s.holds_desktop = json!({"settings_file":"C:\\Users\\you\\AppData\\Local\\Strehl\\holds.json","names":["Heating"]});
    s.cap_marks = vec![crate::capture_client::CapMark {
        name: "Heating".into(),
        from_plane: 54,
        unix_ms: until + 15_400,
    }];
    s.set_state(state);
}

/// The owner's Heating hold as day 10 had it.
fn heating_entry() -> Value {
    json!({"name":"Heating","route":"command","on":"desktop","enabled":true,"settle_s":900,
        "max_minutes":90,"on_fail":"stop","when":"always","has_check":true,"desktop_connected":true})
}

/// B5's plan and exposure (`rig-night/results/day10/B5.log`).
fn b5_plan(state: &mut Value) {
    state["plan"]["start"] = json!(58000);
    state["plan"]["end"] = json!(59173);
    state["plan"]["step"] = json!(17);
    state["plan"]["settle_ms"] = json!(500);
    state["plan"]["highlight"] = json!({"shutter":65544,"every":2,"first_plane":1,
        "last_plane":4_294_967_295u64,"shots":4,"shorter":65616,"react":true});
    state["planned"] = json!(70);
    state["exposure"]["shutter"] = json!(1_638_410);
    state["exposure"]["f_number"] = json!(800);
    state["power"]["manage_stack"] = json!(false);
}

/// Every lane's additions to the Capture step at once, for layout checks
/// (`plan+all`, `flight+all`): the holds above, the lamp on for 12 min by
/// the host's count, and 20 GB free on the PC, less than the plan needs.
pub(crate) fn add_crowd(s: &mut Snapshot, flight: bool) {
    add_holds(s, flight);
    let mut state = s.state.clone();
    state["power"]["light"]["on_for_s"] = json!(720);
    s.receiver["free_bytes"] = json!(20_000_000_000u64);
    s.set_state(state);
}

/// The host's state, the receiver and the pictures for `fixture`.
pub(crate) fn snapshot(fixture: Fixture) -> Snapshot {
    snapshot_from(fixture, plan_state())
}

fn snapshot_from(fixture: Fixture, mut state: Value) -> Snapshot {
    if fixture != Fixture::Plan {
        let captured = flight_groups() * 4;
        for (key, value) in [
            ("phase", json!("capturing")),
            ("editable", json!(false)),
            ("completed", json!(61)),
            ("total", json!(96)),
            ("position", json!(37520)),
            ("message", json!("Plane 61 of 96 · focus 37520")),
            ("error_correction", json!(true)),
            (
                "timer",
                json!({"elapsed":341.6,"remaining":198.0,"finished":false,"paused":false}),
            ),
            (
                "storage",
                json!({"mode":"host-pc","free_bytes":355_000_000_000u64,"pipelined":true,
                    "captured_frames":captured,"saved_frames":captured - 2,"pending_frames":2,
                    "receipt":{"wire_MB_per_second":38.2}}),
            ),
        ] {
            state[key] = value;
        }
    }
    let image = Arc::new(subject_image(960, 640, 1.0));
    let mut s = Snapshot {
        online: true,
        observed: Some(Instant::now()),
        receiver: json!({"ok":true,"free_bytes":371_000_000_000u64,"compress_raw":true,"archive_format":2,
            "folder":"D:\\Captures"}),
        stored: vec![StoredRaws {
            folder: "stack-fixture".into(),
            model: "ILCE-7CR".into(),
            raw_format: "sony-uncompressed".into(),
            raws: 784,
            original: 125_600_000,
            stored: 65_000_000,
            encoding: "strehl-archive-v2".into(),
            by_shutter: None,
            iso: None,
        }],
        peaking: Some((7, Arc::new(Peaking::analyze(&image)))),
        levels: Some((7, Arc::new(PreviewLevels::analyze(&image)))),
        preview: Some((7, image)),
        ..Default::default()
    };
    s.set_state(state);
    s
}

/// The engine's reasons as `strehl follow` writes them (`pixel-shift-cmd.rs`
/// `demotion`), for fabricated journals.
pub(crate) const MOTION: &str = "witness tiles disagree locally by 0.86 px at p99 (limit 0.51): motion, a focus slip or a wrong member";
pub(crate) const PATTERN: &str =
    "offsets [(0, -1), (1, -1), (1, 1)] do not cover the four CFA parities";
#[cfg(test)]
pub(crate) const SLIP: &str = "offsets [(0, -1), (1, -2), (1, 0)] do not cover the four CFA parities: a shot slipped by a whole photosite";
pub(crate) const RESIDUAL: &str =
    "witness pairs misregistered by 0.204 photosite after residual compensation";
pub(crate) const MISREGISTERED: &str =
    "witness pairs misregistered by 0.228 photosite after residual compensation";

/// What one fabricated group's check says.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Check {
    Pass,
    /// Demoted, with the engine's reason and whether a retake could help.
    Demote(&'static str, bool),
}

/// A journal line as `strehl follow` writes it (the fields the desktop
/// reads), for a stack starting at focus `start` with a step of 7.
pub(crate) fn journal_line(
    start: u64,
    plane: u64,
    attempt: u32,
    frame: u64,
    check: Check,
) -> Value {
    let target = start + (plane - 1) * 7;
    let group = if attempt == 1 {
        format!("g{plane}")
    } else {
        format!("g{plane}-{attempt}")
    };
    let names: Vec<String> = (0..4)
        .map(|k| format!("frame-{:06}.ARW", frame + k))
        .collect();
    let seconds = 0.26 + (plane % 3) as f64 * 0.01;
    match check {
        Check::Pass => json!({"plane":plane,"target":target,"group_id":group,"verdict":"pass",
            "reason":null,"retake":false,"members":4,"names":names,"seconds":seconds}),
        Check::Demote(reason, retake) => json!({"plane":plane,"target":target,"group_id":group,
            "verdict":"demote","reason":reason,"retake":retake,"members":4,"names":names,
            "seconds":seconds}),
    }
}

/// A fabricated run's journal in the order the checker writes it: a retake
/// is taken after the next plane (the host's deferred retake), so its line
/// follows that plane's. `checks(plane)` gives each try's check, first try
/// first. Returns the lines and the groups captured.
pub(crate) fn journal(
    start: u64,
    planes: u64,
    checks: impl Fn(u64) -> Vec<Check>,
) -> (Vec<Value>, u64) {
    let mut lines = Vec::new();
    let mut frame = 1;
    // Retakes owed: (plane, its remaining tries, the try number).
    let mut owed: Vec<(u64, Vec<Check>, u32)> = Vec::new();
    for plane in 1..=planes {
        let mut tries = checks(plane);
        let first = tries.remove(0);
        lines.push(journal_line(start, plane, 1, frame, first));
        frame += 4;
        for (p, rest, attempt) in std::mem::take(&mut owed) {
            let mut rest = rest;
            let check = rest.remove(0);
            lines.push(journal_line(start, p, attempt, frame, check));
            frame += 4;
            if !rest.is_empty() {
                owed.push((p, rest, attempt + 1));
            }
        }
        if !tries.is_empty() {
            owed.push((plane, tries, 2));
        }
    }
    (lines, (frame - 1) / 4)
}

fn progress_of(lines: &[Value]) -> Progress {
    let text: Vec<String> = lines.iter().map(Value::to_string).collect();
    follow::progress(&text.join("\n"))
}

/// The flight fixture's checks, modelled on the owner's run of 2026-11-21
/// (`stack-1795300522964-6430`): planes retaken and passing, one still
/// failing after two retakes, and failures the checker does not retake.
pub(crate) fn flight_checks(plane: u64) -> Vec<Check> {
    use Check::*;
    match plane {
        3 => vec![Demote(MISREGISTERED, true), Pass],
        24 => vec![Demote(PATTERN, false)],
        27 => vec![Demote(RESIDUAL, false)],
        39 => vec![Demote(MOTION, true), Pass],
        52 => vec![
            Demote(MOTION, true),
            Demote(MOTION, true),
            Demote(MOTION, true),
        ],
        55 => vec![Demote(MOTION, true), Demote(MOTION, true), Pass],
        59 => vec![Demote(PATTERN, false)],
        // Its retake is taken after plane 61 and not checked yet.
        60 => vec![Demote(MOTION, true), Pass],
        _ => vec![Pass],
    }
}

/// The checker's journal for the flight fixture: 61 planes (see
/// [`flight_checks`]); the retake of plane 60 is still being checked.
pub(crate) fn progress() -> Progress {
    let (lines, _) = journal(37_100, 61, flight_checks);
    let lines: Vec<Value> = lines
        .into_iter()
        .filter(|l| !(l["plane"] == 60 && l["verdict"] == "pass"))
        .collect();
    progress_of(&lines)
}

/// The groups the flight fixture's camera has captured: 61 planes and their
/// retakes so far (plane 60's included).
pub(crate) fn flight_groups() -> u64 {
    journal(37_100, 61, flight_checks).1
}

/// The flight fixture's capture once ended (`--capture-fixture
/// flight+done`): all 96 planes and every retake checked; and its groups.
pub(crate) fn finished_progress() -> (Progress, u64) {
    let (lines, groups) = journal(37_100, 96, flight_checks);
    (progress_of(&lines), groups)
}

/// The light fixture (`--capture-fixture flight+light`, `flight+light-done`;
/// lane qf-lightwarn): the flight fixture's checks, with the light measured
/// as the checker writes it: a 10 % drop between planes 23 and 24 (blue
/// 13 %), a drift up of 0.6 % a plane over planes 60 to 80, and a member of
/// plane 30 at 0.79 of member 1's light. In flight: planes 1 to 61 (the step
/// and the member, not yet the drift); `done`: all 96 planes.
pub(crate) fn light_progress(done: bool) -> Progress {
    let planes = if done { 96 } else { 61 };
    let (mut lines, _) = journal(37_100, planes, flight_checks);
    if !done {
        lines.retain(|l| !(l["plane"] == 60 && l["verdict"] == "pass"));
    }
    light_lines(&mut lines);
    progress_of(&lines)
}

/// Adds the checker's light links to fabricated journal lines (see
/// [`light_progress`]): each line links to the last group of the planes 1,
/// 2, 4, 8 and 16 below it.
pub(crate) fn light_lines(lines: &mut [Value]) {
    let level = |p: u64, site: usize| -> f64 {
        let step = if p >= 24 {
            if site == 3 { 0.87f64.ln() } else { 0.9f64.ln() }
        } else {
            0.0
        };
        step + 1.006f64.ln() * (p as f64 - 60.0).clamp(0.0, 20.0)
    };
    let mut last: std::collections::BTreeMap<u64, String> = Default::default();
    for l in lines.iter_mut() {
        let plane = l["plane"].as_u64().unwrap_or(0);
        let mut links = Vec::new();
        for d in [1u64, 2, 4, 8, 16] {
            let Some(q) = plane.checked_sub(d) else {
                continue;
            };
            let Some(g) = last.get(&q) else { continue };
            let sites: Vec<f64> = (0..4).map(|s| level(plane, s) - level(q, s)).collect();
            let mut v = sites.clone();
            v.sort_by(f64::total_cmp);
            let joint = 0.5 * (v[1] + v[2]);
            links.push(json!([q, g, joint, sites, 9000]));
        }
        l["light"] = json!({"v": 1, "links": links});
        l["gains"] = if plane == 30 {
            json!([1.0, 0.79, 1.0, 1.0])
        } else {
            json!([1.0, 1.003, 0.998, 1.001])
        };
        last.insert(plane, l["group_id"].as_str().unwrap_or("").to_owned());
    }
}

/// The flight fixture's host state once the capture completed.
pub(crate) fn finish(s: &mut Snapshot) {
    let mut state = s.state.clone();
    let groups = finished_progress().1;
    state["phase"] = json!("complete");
    state["editable"] = json!(true);
    state["completed"] = json!(96);
    state["message"] = json!("Capture complete");
    state["timer"] = json!({"elapsed":602.4,"remaining":0.0,"finished":true,"paused":false});
    state["storage"]["captured_frames"] = json!(groups * 4);
    state["storage"]["saved_frames"] = json!(groups * 4);
    state["storage"]["pending_frames"] = json!(0);
    s.set_state(state);
}

/// What stands in the host's state (`+power`, `+pc-wait`, `+fault`,
/// `+silent`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Stands {
    Power,
    PcWait,
    Fault,
    /// The host stopped answering 45 seconds ago.
    Silent,
}
impl Stands {
    pub fn parse(open: &str) -> Option<Self> {
        match open {
            "power" | "power-done" | "power-light" => Some(Self::Power),
            "pc-wait" => Some(Self::PcWait),
            "fault" => Some(Self::Fault),
            "silent" => Some(Self::Silent),
            _ => None,
        }
    }
}

/// The host's words for a camera whose plug did not answer its switch-off
/// (`worker.rs` `owed_words`; the address is one kept for examples).
pub(crate) const CAMERA_MAY_BE_ON: &str = "The camera may still be on: its plug did not answer the switch-off; trying again every 15 s (Camera plug did not answer: 6 tries over 23 s: Could not verify the configured Camera Shelly on the LAN: error sending request for url (http://192.0.2.7/rpc/Shelly.GetDeviceInfo): operation timed out)";
/// The host's words while the PC does not answer (`transfer.rs`).
pub(crate) const PC_WAIT: &str = "Waiting for PC receiver: it did not say how much space is free (operation timed out). No new exposure until it answers. Keep the Pi powered; pending RAWs stay in RAM.";
/// A failure's reason, and what the host adds while it stands.
pub(crate) const FAULT_REASON: &str = "The PC receiver has not answered for 180 s: its free space is not known, so no new exposure. RAWs not yet saved stay in Pi RAM. Restore the receiver and use Reconnect camera";
pub(crate) const FAULT_ADDED: &str = "The camera stays on for 10 minutes so that you can reconnect; then Strehl switches it off. 7 RAWs that are not on the PC yet are kept on the Pi: do not switch the Pi off.";

/// Sets one of the host's messages standing.
pub(crate) fn add_standing(s: &mut Snapshot, what: Stands) {
    let mut state = s.state.clone();
    match what {
        Stands::Silent => {
            s.online = false;
            s.observed = Instant::now().checked_sub(Duration::from_secs(45));
        }
        Stands::Power => state["power"]["error"] = json!(CAMERA_MAY_BE_ON),
        Stands::PcWait => {
            state["storage"]["state"] = json!("waiting_for_pc");
            state["storage"]["message"] = json!(PC_WAIT);
        }
        Stands::Fault => {
            state["phase"] = json!("fault");
            state["editable"] = json!(false);
            state["message"] = json!(FAULT_REASON);
            state["failure"] = json!({"message":format!("{FAULT_REASON}. {FAULT_ADDED}"),
                "reason":FAULT_REASON,"exposure_uncertain":false,"can_reconnect":true});
            state["power"]["camera_off_in_s"] = json!(540);
            state["storage"]["held_raws"] = json!(7);
        }
    }
    s.set_state(state);
}

/// The retake fixture's checks (`--capture-fixture flight+retakes`,
/// h-retake): the flight fixture's, and a run of four planes left to one
/// shot (44-47: two the checker does not retake, one that failed every
/// try, one whose shots were out of line after compensation), too long for
/// the calibrated overlap (width 50, step 7).
pub(crate) fn retake_checks(plane: u64) -> Vec<Check> {
    use Check::*;
    match plane {
        44 | 46 => vec![Demote(PATTERN, false)],
        45 => vec![
            Demote(MOTION, true),
            Demote(MOTION, true),
            Demote(MOTION, true),
        ],
        47 => vec![Demote(RESIDUAL, false)],
        _ => flight_checks(plane),
    }
}

/// The retake fixture's journal in flight (as [`progress`]: plane 60's
/// retake still being checked) or, `done`, once all 96 planes ended; and
/// its groups.
pub(crate) fn retake_progress(done: bool) -> (Progress, u64) {
    let planes = if done { 96 } else { 61 };
    let (lines, groups) = journal(37_100, planes, retake_checks);
    let lines: Vec<Value> = lines
        .into_iter()
        .filter(|l| done || !(l["plane"] == 60 && l["verdict"] == "pass"))
        .collect();
    (progress_of(&lines), groups)
}

/// The host's retake state for the retake fixture: the setting, and plane
/// 59 (a shift-pattern failure) asked to be retaken by hand, while it runs.
pub(crate) fn add_retakes(s: &mut Snapshot, done: bool) {
    let mut state = s.state.clone();
    state["capabilities"]["max_retakes"] = json!(true);
    state["capabilities"]["queue_retakes"] = json!(true);
    state["retakes"] = json!({"max":2,"limit":5,"accepted":true,
        "queued": if done { json!([]) } else { json!([59]) },
        "run":"stack-fixture","followup":null});
    s.set_state(state);
}

/// A long run's checks (`--capture-fixture flight+long`): about one plane
/// in 23 retaken once, one in 211 failing after two retakes, one in 97 and
/// one in 151 failing checks the checker does not retake.
pub(crate) fn long_checks(plane: u64) -> Vec<Check> {
    use Check::*;
    if plane % 211 == 7 {
        vec![
            Demote(MOTION, true),
            Demote(MOTION, true),
            Demote(MOTION, true),
        ]
    } else if plane % 97 == 5 {
        vec![Demote(PATTERN, false)]
    } else if plane % 151 == 11 {
        vec![Demote(RESIDUAL, false)]
    } else if plane.is_multiple_of(23) {
        vec![Demote(MOTION, true), Pass]
    } else {
        vec![Pass]
    }
}

/// The long fixture's planes taken so far, and planned, from focus 20,000
/// every 7 units.
pub(crate) const LONG_DONE: u64 = 5_400;
pub(crate) const LONG_TOTAL: u64 = 6_000;
pub(crate) const LONG_START: u64 = 20_000;

/// The long fixture's journal ([`LONG_DONE`] planes) and its groups.
pub(crate) fn long_progress() -> (Progress, u64) {
    let (lines, groups) = journal(LONG_START, LONG_DONE, long_checks);
    (progress_of(&lines), groups)
}

/// The flight fixture's host state for the long run: [`LONG_DONE`] of
/// [`LONG_TOTAL`] planes and `groups` groups captured.
pub(crate) fn lengthen(s: &mut Snapshot, groups: u64) {
    let mut state = s.state.clone();
    let end = LONG_START + (LONG_TOTAL - 1) * 7;
    state["plan"]["start"] = json!(LONG_START);
    state["plan"]["end"] = json!(end);
    state["planned"] = json!(LONG_TOTAL);
    state["completed"] = json!(LONG_DONE);
    state["total"] = json!(LONG_TOTAL);
    state["position"] = json!(LONG_START + (LONG_DONE - 1) * 7);
    state["message"] = json!(format!("Plane {LONG_DONE} of {LONG_TOTAL}"));
    state["timer"] =
        json!({"elapsed":31_150.0,"remaining":3_400.0,"finished":false,"paused":false});
    state["storage"]["captured_frames"] = json!(groups * 4);
    state["storage"]["saved_frames"] = json!(groups * 4 - 2);
    s.set_state(state);
}

/// The test shot the plan fixture shows.
pub(crate) fn test_levels() -> RawLevels {
    RawLevels {
        path: "frame-000001.ARW".into(),
        camera: "ILCE-7CR".into(),
        iso: Some(100.0),
        black: 512.0,
        white: 15360.0,
        samples: 61_000_000,
        clipped_share: 0.0,
        shadow_level: 0.012,
        median_level: 0.21,
        highlight_level: 0.24,
        colours: [crate::capture_workspace::test_shot::ColourLevels {
            highlight_level: 0.24,
            ..Default::default()
        }; 3],
        brightest: 1,
        in_subject: false,
    }
}

/// When the fixture's test shot and calibration happened.
pub(crate) fn earlier(minutes: u64) -> SystemTime {
    SystemTime::now() - std::time::Duration::from_secs(minutes * 60)
}

/// The plan fixture's focus trace before its preview: the lens stepped by
/// 4 from 37,468 through a peak at 37,540, scaled so the fixture's own
/// preview (at 37,556) reads as it would on that curve. Fabricated, like
/// the rest of the fixture.
pub(crate) fn focus_trace(s: &Snapshot) -> Vec<super::live::FocusSample> {
    let curve = |p: f32| 0.25 + 0.75 * (-((p - 37_540.0) / 26.0).powi(2)).exp();
    let roi = s
        .host
        .roi
        .unwrap_or_else(strehl_capture::model::Roi::subject);
    let Some(now) = s
        .peaking
        .as_ref()
        .and_then(|(_, peaks)| peaks.focus.focus_in(roi.x, roi.y, roi.width, roi.height))
    else {
        return Vec::new();
    };
    (37_468..37_556u16)
        .step_by(4)
        .map(|lens| super::live::FocusSample {
            lens: Some(lens),
            value: now / curve(37_556.0) * curve(f32::from(lens)),
        })
        .collect()
}
