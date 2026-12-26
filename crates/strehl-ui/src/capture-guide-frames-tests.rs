use super::*;
use crate::capture_workspace::fixture::{self, Fixture};
use serde_json::{Value, json};

/// The plan fixture's camera (ISO 100, 1/8 s, f/5.6, four shots) with the
/// lens's apertures, a host that sets them and takes survey runs, the
/// owner's range and step, and the rig's power managed.
fn camera(power_down: bool) -> Snapshot {
    let mut s = fixture::snapshot(Fixture::Plan);
    let mut state = s.state.clone();
    state["capabilities"]["aperture"] = json!(true);
    state["capabilities"]["survey_kind"] = json!(true);
    state["capabilities"]["start_keep_power"] = json!(true);
    state["exposure"]["f_number_options"] =
        json!([560, 630, 710, 800, 1100, 1600, 2000, 2200, 2500, 3200, 4500]);
    state["exposure"]["shutter_options"] = json!([
        65544, 65540, 65538, 65537, 131073, 262145, 524289, 1048577, 1966081, 2621441
    ]);
    state["start_set"] = json!(true);
    state["end_set"] = json!(true);
    state["plan"]["start"] = json!(56870);
    state["plan"]["end"] = json!(59880);
    state["plan"]["step"] = json!(14);
    state["power"]["manage_stack"] = json!(power_down);
    state["power"]["camera"]["on"] = json!(true);
    state["power"]["light"]["on"] = json!(true);
    s.set_state(state);
    s
}

fn with(s: &Snapshot, f: impl FnOnce(&mut Value)) -> Snapshot {
    let mut s = s.clone();
    let mut state = s.state.clone();
    f(&mut state);
    s.set_state(state);
    s
}

#[test]
fn positions_cover_the_range_no_further_apart_than_the_spacing() {
    let p = positions(56870, 59880, 14);
    assert_eq!(p.len(), 7, "{p:?}");
    assert_eq!((p[0], p[6]), (56870, 59880));
    assert!(
        p.windows(2).all(|w| w[1] > w[0] && w[1] - w[0] <= 36 * 14),
        "{p:?}"
    );
    assert_eq!(positions(59880, 56870, 14), p, "either direction");
    assert_eq!(
        positions(1000, 1100, 14),
        vec![1000, 1100],
        "a short range: both ends"
    );
    assert_eq!(positions(500, 500, 14), vec![500]);
    assert_eq!(positions(0, 65000, 14).len(), MAX_FRAMES);
}

#[test]
fn the_plan_keeps_the_exposure_and_needs_a_host_that_can() {
    let s = camera(true);
    let p = plan(&s).unwrap();
    assert_eq!((p.guide.f_number, p.guide.shots), (2200, 1));
    assert_eq!(p.restore.shots, 4);
    assert!(p.power_down);
    assert_eq!(p.positions.len(), 7);
    let old = with(&s, |v| v["capabilities"]["start_keep_power"] = json!(false));
    assert!(
        plan(&old).is_err(),
        "a powered-down rig cannot take the second sweep"
    );
    let kept_on = with(&old, |v| v["power"]["manage_stack"] = json!(false));
    assert!(!plan(&kept_on).unwrap().power_down);
    let unmarked = with(&s, |v| v["end_set"] = json!(false));
    assert!(plan(&unmarked).is_err());
}

/// A fake host: settings take effect at once; a sweep or a stack becomes
/// a run folder with one file per frame, completed.
struct Host {
    state: Snapshot,
    root: tempfile::TempDir,
    runs: usize,
    sent: Vec<Command>,
    /// The stack ends this way.
    stack_phase: &'static str,
}

impl Host {
    fn apply(&mut self, c: &Command) {
        self.sent.push(c.clone());
        let next = self.state.host.sequence_id.unwrap_or(0) + 1;
        let run = |frames: usize, root: &std::path::Path, runs: &mut usize, manifest: Value| {
            *runs += 1;
            let folder = root.join(format!("run-{runs}"));
            std::fs::create_dir_all(&folder).unwrap();
            for i in 1..=frames {
                std::fs::write(folder.join(format!("frame-{i:06}.ARW.straw")), b"raw").unwrap();
            }
            std::fs::write(folder.join("manifest.json"), manifest.to_string()).unwrap();
            std::fs::write(folder.join("events.jsonl"), b"{}\n").unwrap();
            folder.join(format!("frame-{frames:06}.ARW.straw"))
        };
        let shots = self.state.host.shots();
        let state = match c {
            Command::PixelShift { shots } => {
                with(&self.state, |v| v["shots_per_plane"] = json!(shots))
            }
            Command::Aperture { f_number } => {
                with(&self.state, |v| v["exposure"]["f_number"] = json!(f_number))
            }
            Command::Exposure { iso, shutter } => with(&self.state, |v| {
                v["exposure"]["shutter"] = json!(shutter);
                v["exposure"]["iso"] = json!(iso);
            }),
            Command::CapturePositions {
                positions, kind, ..
            } => {
                let manifest = json!({"capture_kind":kind.manifest_kind(),
                    "focus_positions":positions,"pixel_shift_shots":shots});
                let last = run(positions.len(), self.root.path(), &mut self.runs, manifest);
                with(&self.state, |v| {
                    v["sequence_id"] = json!(next);
                    v["phase"] = json!("complete");
                    v["storage"]["receipt"]["path"] = json!(last.to_string_lossy());
                })
            }
            Command::Start { .. } => {
                let manifest = json!({"capture_kind":"plan","focus_positions":[1,2,3],
                    "pixel_shift_shots":shots});
                let last = run(3, self.root.path(), &mut self.runs, manifest);
                let phase = self.stack_phase;
                with(&self.state, |v| {
                    v["sequence_id"] = json!(next);
                    v["phase"] = json!(phase);
                    v["storage"]["receipt"]["path"] = json!(last.to_string_lossy());
                })
            }
            Command::Power { device, on } => with(&self.state, |v| {
                let key = match device {
                    Outlet::Camera => "camera",
                    Outlet::Light => "light",
                };
                v["power"][key]["on"] = json!(on);
            }),
            _ => self.state.clone(),
        };
        self.state = state;
    }

    fn run(&mut self, guide: &mut GuideFrames) {
        let now = Instant::now();
        for _ in 0..200 {
            // The rig answers: a state older than 5 s is not acted on.
            self.state.observed = Some(Instant::now());
            let mut out = None;
            guide.poll(&self.state, now, &mut |c| {
                out = Some(c);
                Ok(String::new())
            });
            if let Some(c) = out {
                self.apply(&c);
            }
            if !guide.running() {
                return;
            }
        }
        panic!("the guide frames did not finish: {}", guide.stage());
    }
}

fn host(power_down: bool, stack_phase: &'static str) -> Host {
    Host {
        state: camera(power_down),
        root: tempfile::tempdir().unwrap(),
        runs: 0,
        sent: Vec::new(),
        stack_phase,
    }
}

/// Before, the stack, after: the camera put back after each sweep, the
/// stack started with the power kept on, the rig powered down after the
/// second sweep, and fourteen frames listed in the stack's guide folder.
#[test]
fn both_sweeps_go_into_the_stacks_guide_folder_and_the_rig_powers_down_after() {
    let mut h = host(true, "complete");
    let p = plan(&h.state).unwrap();
    let mut guide = GuideFrames::start(p.clone());
    h.run(&mut guide);
    assert_eq!(guide.stage(), "done", "{:?}", guide.line());
    let kinds: Vec<String> = h
        .sent
        .iter()
        .map(|c| {
            serde_json::to_value(c).unwrap()["op"]
                .as_str()
                .unwrap()
                .to_string()
        })
        .collect();
    assert_eq!(
        kinds,
        [
            "pixel_shift",
            "aperture",
            "exposure",
            "capture_positions",
            "exposure",
            "aperture",
            "pixel_shift",
            "start",
            "pixel_shift",
            "aperture",
            "exposure",
            "capture_positions",
            "exposure",
            "aperture",
            "pixel_shift",
            "power",
            "power"
        ],
        "{:?}",
        h.sent
    );
    assert!(matches!(
        h.sent[7],
        Command::Start {
            keep_power_on: true
        }
    ));
    assert!(matches!(
        &h.sent[3],
        Command::CapturePositions { kind: PositionsKind::Survey, keep_power_on: true, positions, .. } if positions == &p.positions
    ));
    assert_eq!(h.state.host.shots(), 4);
    assert!(matches!(
        h.sent[16],
        Command::Power {
            device: Outlet::Camera,
            on: false
        }
    ));
    // The stack is the second run; its guide folder holds both sweeps.
    let guide_dir = h.root.path().join("run-2").join(GUIDE_DIR);
    let index: Value =
        serde_json::from_slice(&std::fs::read(guide_dir.join(GUIDE_INDEX)).unwrap()).unwrap();
    let frames = index["frames"].as_array().unwrap();
    assert_eq!(frames.len(), 14);
    assert_eq!(frames[0]["file"], "before-56870.ARW.straw");
    assert_eq!(frames[13]["file"], "after-59880.ARW.straw");
    assert_eq!(frames[0]["f_number"], 22.0);
    for f in frames {
        assert!(guide_dir.join(f["file"].as_str().unwrap()).exists());
    }
    assert!(guide_dir.join("before-events.jsonl").exists());
    // The sweeps' own run folders are gone; the stack's is untouched.
    assert!(!h.root.path().join("run-1").exists());
    assert!(!h.root.path().join("run-3").exists());
    assert!(
        h.root
            .path()
            .join("run-2")
            .join("frame-000003.ARW.straw")
            .exists()
    );
}

/// V5: the frames are taken where their planes are in focus at f/22 (an
/// f/5.6 stack: 13.6 units lower on the measured table), and `guide.json`
/// keeps the plane each matches as `position` with the lens's own.
#[test]
fn the_frames_follow_best_focus_to_their_aperture() {
    let mut h = host(false, "complete");
    let offsets = super::super::focus_offsets::FocusOffsetSetting::default();
    let p = plan(&h.state).unwrap().with_focus_offset(&offsets, None);
    assert!((p.focus_offset + 13.6).abs() < 1e-9, "{}", p.focus_offset);
    let lens = p.lens_positions();
    assert_eq!(lens[0], 56856);
    assert_eq!(lens[6], 59866);
    assert!(
        GuideFrames::start(p.clone())
            .line()
            .unwrap()
            .contains("focus -14 units for the aperture")
    );
    let mut guide = GuideFrames::start(p.clone());
    h.run(&mut guide);
    assert_eq!(guide.stage(), "done", "{:?}", guide.line());
    let sweeps: Vec<&Vec<u16>> = h
        .sent
        .iter()
        .filter_map(|c| match c {
            Command::CapturePositions { positions, .. } => Some(positions),
            _ => None,
        })
        .collect();
    assert_eq!(sweeps, [&lens, &lens]);
    let index: Value = serde_json::from_slice(
        &std::fs::read(
            h.root
                .path()
                .join("run-2")
                .join(GUIDE_DIR)
                .join(GUIDE_INDEX),
        )
        .unwrap(),
    )
    .unwrap();
    let first = &index["frames"][0];
    assert_eq!(first["position"], 56870, "the plane it matches");
    assert_eq!(first["lens_position"], 56856);
    assert_eq!(first["focus_offset_units"], -13.6);
    assert_eq!(first["stack_f_number"], 5.6);
    assert_eq!(first["file"], "before-56870.ARW.straw");
    // Off, or one aperture: the planes themselves.
    let off = super::super::focus_offsets::FocusOffsetSetting {
        on: false,
        by_hand: None,
    };
    let p = plan(&h.state).unwrap().with_focus_offset(&off, None);
    assert_eq!(p.lens_positions(), p.positions);
}

/// A stack that stops: no second sweep, the first kept, the rig (kept on
/// for the sweep) powered down; with power not managed nothing is sent.
#[test]
fn a_stopped_stack_keeps_the_first_sweep_and_still_powers_down() {
    let mut h = host(true, "stopped");
    let mut guide = GuideFrames::start(plan(&h.state).unwrap());
    h.run(&mut guide);
    assert_eq!(guide.stage(), "done");
    assert!(guide.line().unwrap().contains("before the stack only"));
    assert_eq!(
        h.sent
            .iter()
            .filter(|c| matches!(c, Command::CapturePositions { .. }))
            .count(),
        1
    );
    assert!(matches!(
        h.sent.last(),
        Some(Command::Power {
            device: Outlet::Camera,
            on: false
        })
    ));
    assert!(
        h.root
            .path()
            .join("run-2")
            .join(GUIDE_DIR)
            .join(GUIDE_INDEX)
            .exists()
    );

    let mut h = host(false, "stopped");
    let mut guide = GuideFrames::start(plan(&h.state).unwrap());
    h.run(&mut guide);
    assert!(matches!(
        h.sent.last(),
        Some(Command::Start {
            keep_power_on: false
        })
    ));
}

/// A refusal in the first sweep puts the camera back and starts no stack.
#[test]
fn a_failed_first_sweep_starts_no_stack() {
    let mut h = host(true, "complete");
    let mut guide = GuideFrames::start(plan(&h.state).unwrap());
    let now = Instant::now();
    for _ in 0..60 {
        let mut out = None;
        guide.poll(&h.state, now, &mut |c| {
            if matches!(c, Command::CapturePositions { .. }) {
                anyhow::bail!("The camera is busy")
            }
            out = Some(c);
            Ok(String::new())
        });
        if let Some(c) = out {
            h.apply(&c);
        }
        if !guide.running() {
            break;
        }
    }
    assert_eq!(guide.stage(), "failed");
    assert!(
        guide.line().unwrap().contains("the stack was not started"),
        "{:?}",
        guide.line()
    );
    assert!(!h.sent.iter().any(|c| matches!(c, Command::Start { .. })));
    assert_eq!(h.state.host.shots(), 4);
    assert_eq!(h.state.host.exposure.as_ref().unwrap().f_number, Some(560));
}
