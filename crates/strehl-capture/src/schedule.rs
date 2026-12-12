//! One saved focus stack. A durable claim precedes every scheduled shutter.
use crate::{
    backend::property,
    model::{Phase, Plan},
    receiver::save_json,
    session::Session,
    worker::Action,
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    io::ErrorKind,
    path::PathBuf,
    sync::{Arc, Mutex, mpsc},
    thread,
    time::Duration,
};

#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct StackPower {
    pub wake_camera: bool,
    pub light_on: bool,
    pub light_off: bool,
    pub camera_off: bool,
}
impl StackPower {
    pub fn managed() -> Self {
        Self {
            wake_camera: true,
            light_on: true,
            light_off: true,
            camera_off: true,
        }
    }
    pub fn uses_plugs(self) -> bool {
        self != Self::default()
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Recipe {
    pub plan: Plan,
    pub model: String,
    pub shots: usize,
    pub iso: u64,
    pub shutter: u64,
    pub aperture: u64,
    pub power: StackPower,
    pub warmup_seconds: u32,
}
impl Recipe {
    pub fn from_live(
        plan: &Plan,
        status: &Value,
        power: StackPower,
        warmup_seconds: u32,
    ) -> Result<Self> {
        plan.validate()?;
        Ok(Self {
            plan: plan.clone(),
            model: status["model"]
                .as_str()
                .context("Camera model unavailable")?
                .into(),
            shots: status["pixel_shift_shots"].as_u64().unwrap_or(1) as usize,
            iso: property(status, "IsoSensitivity").context("ISO unavailable")?,
            shutter: property(status, "ShutterSpeed").context("Shutter speed unavailable")?,
            aperture: property(status, "FNumber").context("Aperture unavailable")?,
            power,
            warmup_seconds,
        })
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Stage {
    Armed,
    Running,
    Complete,
    Cancelled,
    Stopped,
    Failed,
    Missed,
    Interrupted,
}
impl Stage {
    pub fn active(self) -> bool {
        matches!(self, Self::Armed | Self::Running)
    }
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Job {
    pub id: String,
    pub start_at: u64,
    pub stage: Stage,
    pub message: String,
    pub recipe: Recipe,
}
#[derive(Clone, Serialize, Deserialize)]
struct Settings {
    warmup_seconds: u32,
    job: Option<Job>,
    /// C1: the camera's warm-up and the sentinel planes (absent in files
    /// written before them: both off).
    #[serde(default)]
    program: crate::program::ProgramSettings,
}
pub struct Store {
    path: PathBuf,
    settings: Settings,
    pub error: Option<String>,
    pending_result: Option<(Stage, String)>,
    /// Lane capture-fixes: the armed job, due, is waiting for its holds'
    /// admission (memory only: a restart finds it missed).
    admission_waiting: bool,
}
/// Lane capture-fixes (the root's ruling, 2026-12-11): how long a due
/// scheduled stack asks its holds again before it fails.
const ADMISSION_WAIT_S: u64 = 120;
pub fn now() -> u64 {
    (crate::journal::now_ms() / 1000) as u64
}
impl Store {
    pub fn open(path: PathBuf, default_warmup: u32, now: u64) -> Result<Self> {
        let mut settings: Settings = match std::fs::read(&path) {
            Ok(bytes) => serde_json::from_slice(&bytes).context("Read saved studio schedule")?,
            Err(e) if e.kind() == ErrorKind::NotFound => Settings {
                warmup_seconds: default_warmup,
                job: None,
                program: Default::default(),
            },
            Err(e) => return Err(e.into()),
        };
        ensure!(settings.warmup_seconds <= 300, "Invalid saved light warmup");
        // The program settings are checked as a command's are (review
        // 2026-12-07 section 5); a refused rule is replaced and said.
        let (program, refused) = settings.program.checked();
        settings.program = program;
        if let Some(reason) = &refused {
            eprintln!("strehl-capture: {}: {reason}", path.display());
        }
        let mut store = Self {
            path,
            settings,
            error: None,
            pending_result: None,
            admission_waiting: false,
        };
        if let Some(job) = store.job() {
            match job.stage {
                Stage::Running => store.finish(Stage::Interrupted,"Pi restarted during the scheduled stack. Inspect the capture before scheduling another.")?,
                Stage::Armed if job.start_at<=now => store.finish(Stage::Missed,"Pi was offline at the start time.")?,
                _ => (),
            }
        }
        store.error = store.error.take().or(refused);
        Ok(store)
    }
    pub fn warmup(&self) -> u32 {
        self.settings.warmup_seconds
    }
    pub fn job(&self) -> Option<&Job> {
        self.settings.job.as_ref()
    }
    /// C1: the program settings kept on the Pi.
    pub fn program(&self) -> crate::program::ProgramSettings {
        self.settings.program.clone()
    }
    pub fn set_program(&mut self, program: crate::program::ProgramSettings) -> Result<()> {
        program.validate()?;
        self.save(Settings {
            program,
            ..self.settings.clone()
        })
    }
    pub fn public(&self) -> Value {
        json!({"job":self.job(),"error":self.error})
    }
    fn save(&mut self, settings: Settings) -> Result<()> {
        save_json(&self.path, &settings).context("Save studio schedule to the Pi")?;
        self.settings = settings;
        self.error = None;
        Ok(())
    }
    pub fn set_warmup(&mut self, seconds: u32) -> Result<()> {
        ensure!(
            seconds <= 300,
            "Choose a light warmup from 0 to 300 seconds"
        );
        self.save(Settings {
            warmup_seconds: seconds,
            ..self.settings.clone()
        })
    }
    pub fn arm(&mut self, id: String, start_at: u64, recipe: Recipe, now: u64) -> Result<()> {
        ensure!(
            !self.job().is_some_and(|j| j.stage.active()),
            "Cancel the existing schedule first"
        );
        ensure!(start_at > now, "Choose a future local date and time");
        self.admission_waiting = false;
        let job = Job {
            id,
            start_at,
            stage: Stage::Armed,
            message: "Waiting for the scheduled start".into(),
            recipe,
        };
        self.save(Settings {
            job: Some(job),
            ..self.settings.clone()
        })
    }
    pub fn cancel(&mut self, id: &str) -> Result<()> {
        ensure!(
            self.job()
                .is_some_and(|j| j.id == id && j.stage == Stage::Armed),
            "That schedule is no longer waiting"
        );
        self.finish(Stage::Cancelled, "Schedule cancelled before start")
    }
    /// Lane capture-fixes: the armed job's message (what it waits for).
    fn note(&mut self, message: &str) -> Result<()> {
        let mut settings = self.settings.clone();
        let job = settings.job.as_mut().context("No scheduled stack")?;
        job.message = message.to_owned();
        self.save(settings)
    }
    fn finish(&mut self, stage: Stage, message: &str) -> Result<()> {
        let mut settings = self.settings.clone();
        let job = settings.job.as_mut().context("No scheduled stack")?;
        job.stage = stage;
        job.message = message.to_owned();
        self.save(settings)
    }
    fn flush_result(&mut self) -> Result<()> {
        if let Some((stage, message)) = self.pending_result.clone() {
            self.finish(stage, &message)?;
            self.pending_result = None;
        }
        Ok(())
    }
}

pub fn start_clock(session: &Arc<Session>) -> Result<()> {
    let weak = Arc::downgrade(session);
    thread::Builder::new()
        .name("capture-schedule".into())
        .spawn(move || {
            while let Some(session) = weak.upgrade() {
                if let Err(e) = tick(&session, now()) {
                    let error = format!("{e:#}");
                    if let Some(store) = &session.schedule {
                        store.lock().unwrap().error = Some(error);
                    }
                }
                drop(session);
                thread::sleep(Duration::from_millis(250));
            }
        })?;
    Ok(())
}

fn tick(session: &Session, now: u64) -> Result<()> {
    let Some(store) = &session.schedule else {
        return Ok(());
    };
    let rx = {
        // Same lock order as state/dispatch. Cancel and the durable claim cannot cross.
        let mut controls = session.controls.lock().unwrap();
        let mut store = store.lock().unwrap();
        if store.pending_result.is_some() {
            store.flush_result()?;
            controls.revision += 1;
            return Ok(());
        }
        let Some(job) = store
            .job()
            .filter(|j| j.stage == Stage::Armed && now >= j.start_at)
        else {
            return Ok(());
        };
        let job = job.clone();
        let s = session.worker.snapshot();
        // Lane capture-fixes: a stack that waited for its holds' admission
        // starts within that wait, not within the minute.
        let waited = store.admission_waiting;
        if s.command_pending
            || s.phase.active()
            || s.failure.is_some()
            || s.exposure_uncertain
            || (now - job.start_at > 60 && !waited)
        {
            store.admission_waiting = false;
            store.finish(Stage::Missed,"Start time passed or the camera was busy or needed recovery at the scheduled time.")?;
            controls.revision += 1;
            return Ok(());
        }
        let late = now - job.start_at;
        let recipe = job.recipe.clone();
        // Lane capture-fixes: a stack its holds would refuse after the
        // warm-ups is refused before the camera is woken or the light lit.
        // The root's ruling (2026-12-11): a schedule asks again for up to
        // `ADMISSION_WAIT_S` (a desktop restarting, a heartbeat missed),
        // touching nothing meanwhile, the wait said in the job's message,
        // then fails with the reason, where the phone page and the desktop
        // show the job.
        let longest = crate::hold::longest_shutter(
            std::iter::once(Some(recipe.shutter)).chain(
                recipe
                    .plan
                    .highlight
                    .iter()
                    .flat_map(|h| h.shutters())
                    .map(Some),
            ),
        );
        if let Some(holds) = session.worker.holds()
            && let Some(why) = holds.admit_start(longest, true)
        {
            let why = why.trim_end_matches("; the capture did not start");
            if late < ADMISSION_WAIT_S {
                store.admission_waiting = true;
                let note = format!(
                    "Waiting up to {} min for the holds: {why}",
                    ADMISSION_WAIT_S / 60
                );
                if job.message != note {
                    store.note(&note)?;
                    controls.revision += 1;
                }
                return Ok(());
            }
            store.admission_waiting = false;
            store.finish(
                Stage::Failed,
                &format!(
                    "Not started after waiting {} min for the holds · {why}",
                    ADMISSION_WAIT_S / 60
                ),
            )?;
            controls.revision += 1;
            return Ok(());
        }
        store.admission_waiting = false;
        let (tx, rx) = mpsc::channel();
        store.finish(Stage::Running, "Starting the saved stack")?;
        controls.revision += 1;
        if let Err(e) = session.worker.send(
            s.revision,
            Action::Scheduled {
                recipe: Box::new(recipe),
                root: controls.root.clone(),
                reply: tx,
            },
        ) {
            store.pending_result = Some((Stage::Failed, format!("{e:#}")));
            return store.flush_result();
        }
        rx
    };
    // Other controllers can read status and request a stop while the owner works.
    let (stage, message) = match rx.recv() {
        Ok(Ok(Phase::Complete)) => (Stage::Complete, "Stack saved".to_owned()),
        Ok(Ok(Phase::Stopped)) => (Stage::Stopped, "Stack stopped".to_owned()),
        Ok(Err(e)) => (Stage::Failed, e),
        _ => (
            Stage::Interrupted,
            "Camera worker ended before confirming the result".to_owned(),
        ),
    };
    let mut controls = session.controls.lock().unwrap();
    let mut store = store.lock().unwrap();
    store.pending_result = Some((stage, message));
    store.flush_result()?;
    controls.revision += 1;
    Ok(())
}

pub fn store(path: PathBuf, warmup: u32) -> Result<Mutex<Store>> {
    Ok(Mutex::new(Store::open(path, warmup, now())?))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        backend::{Camera, Demo},
        session::Controls,
        worker::Worker,
    };
    fn recipe() -> Recipe {
        let plan = Plan {
            start: 30000,
            end: 30001,
            ..Default::default()
        };
        Recipe::from_live(
            &plan,
            &Demo::default().status().unwrap(),
            StackPower::default(),
            5,
        )
        .unwrap()
    }
    #[test]
    fn cancellation_restart_and_claim_never_replay_a_shutter() {
        let tmp = tempfile::tempdir().unwrap();
        let path = tmp.path().join("schedule.json");
        let load = |now| Store::open(path.clone(), 5, now).unwrap();
        let mut s = load(100);
        assert!(s.arm("past".into(), 100, recipe(), 100).is_err());
        assert!(s.set_warmup(301).is_err());
        s.set_warmup(0).unwrap();
        s.arm("first".into(), 110, recipe(), 100).unwrap();
        assert!(s.arm("duplicate".into(), 120, recipe(), 100).is_err());
        assert!(s.cancel("stale").is_err());
        let mut s = load(101);
        assert_eq!(s.job().unwrap().stage, Stage::Armed);
        assert_eq!(s.warmup(), 0);
        s.cancel("first").unwrap();
        assert_eq!(load(115).job().unwrap().stage, Stage::Cancelled);
        s.arm("next".into(), 130, recipe(), 115).unwrap();
        let mut s = load(131);
        assert_eq!(s.job().unwrap().stage, Stage::Missed);
        s.arm("claimed".into(), 160, recipe(), 131).unwrap();
        s.finish(Stage::Running, "Claimed").unwrap();
        assert_eq!(load(159).job().unwrap().stage, Stage::Interrupted);
    }
    #[test]
    fn clock_uses_saved_bounds_and_mode_once_after_reopening() {
        let tmp = tempfile::tempdir().unwrap();
        let path = tmp.path().join("settings/schedule.json");
        let root = tmp.path().join("runs");
        let mut store = Store::open(path.clone(), 5, 100).unwrap();
        let mut saved = recipe();
        saved.shots = 4;
        store.arm("verify-shot".into(), 110, saved, 100).unwrap();
        let mut session = Session::new(
            Arc::new(Worker::new(PathBuf::new(), true)),
            Arc::new(Mutex::new(Controls::new(root.clone()))),
            true,
        );
        session.schedule = Some(Mutex::new(Store::open(path, 5, 109).unwrap()));
        tick(&session, 109).unwrap();
        assert!(!root.exists());
        tick(&session, 110).unwrap();
        assert_eq!(session.state()["schedule"]["job"]["stage"], "complete");
        tick(&session, 111).unwrap();
        let runs: Vec<_> = std::fs::read_dir(root)
            .unwrap()
            .map(|p| p.unwrap().path())
            .collect();
        assert_eq!(runs.len(), 1);
        let manifest: Value =
            serde_json::from_slice(&std::fs::read(runs[0].join("manifest.json")).unwrap()).unwrap();
        assert_eq!(manifest["focus_positions"], json!([30000, 30001]));
        assert_eq!(manifest["planned_raws"], 8);
        assert!(!session.state()["start_set"].as_bool().unwrap());
    }
    /// A session with a desktop-run `stop` hold and a stack armed for 110.
    fn held_schedule(tmp: &tempfile::TempDir) -> (Session, Arc<crate::hold::Holds>, PathBuf) {
        let settings = tmp.path().join("holds.json");
        std::fs::write(
            &settings,
            r#"{"watchdog":"timer","holds":[{"name":"Heating","route":"command","on":"desktop","timeout_s":1}]}"#,
        )
        .unwrap();
        let worker = Arc::new(Worker::new(PathBuf::new(), true));
        let holds =
            crate::hold::Holds::start(crate::hold::HoldsConfig::host(settings, tmp.path(), None));
        worker.attach_holds(holds.clone());
        let path = tmp.path().join("settings/schedule.json");
        let root = tmp.path().join("runs");
        let mut store = Store::open(path.clone(), 5, 100).unwrap();
        store.arm("held".into(), 110, recipe(), 100).unwrap();
        let mut session = Session::new(
            worker,
            Arc::new(Mutex::new(Controls::new(root.clone()))),
            true,
        );
        session.schedule = Some(Mutex::new(Store::open(path, 5, 109).unwrap()));
        (session, holds, root)
    }
    /// Lane capture-fixes, defect 2, and the root's ruling on the review: a
    /// scheduled stack whose desktop hold (`stop` if it fails) has no desktop
    /// connected when it is due asks again for two minutes, nothing touched
    /// (no run folder, the camera not woken), the wait said in the job's
    /// message; then it fails with the reason, where the phone page and the
    /// desktop show the job.
    #[test]
    fn a_scheduled_stack_waits_two_minutes_for_its_desktop_then_fails() {
        let tmp = tempfile::tempdir().unwrap();
        let (session, _holds, root) = held_schedule(&tmp);
        for now in [110, 150, 175, 229] {
            tick(&session, now).unwrap();
            let job = session.state()["schedule"]["job"].clone();
            assert_eq!(job["stage"], "armed", "at {now}: {job}");
            assert_eq!(
                job["message"],
                "Waiting up to 2 min for the holds: Heating: no desktop that runs this hold is connected"
            );
            assert!(!root.exists(), "no run folder");
            assert!(!session.worker.snapshot().connected, "the camera untouched");
        }
        tick(&session, 230).unwrap();
        let job = session.state()["schedule"]["job"].clone();
        assert_eq!(job["stage"], "failed", "{job}");
        assert_eq!(
            job["message"],
            "Not started after waiting 2 min for the holds · Heating: no desktop that runs this hold is connected"
        );
        assert!(!root.exists(), "no run folder");
        assert!(!session.worker.snapshot().connected, "the camera untouched");
    }
    /// The same, the desktop back 90 s after the due time (a restart): the
    /// stack starts then, past the minute a due stack otherwise has. (This
    /// test's desktop never answers the hold itself, which then fails after
    /// its 17 s, so the stack stops: what is shown is that it started.)
    #[test]
    fn a_scheduled_stack_starts_when_its_desktop_returns_within_the_wait() {
        let tmp = tempfile::tempdir().unwrap();
        let (session, holds, root) = held_schedule(&tmp);
        tick(&session, 110).unwrap();
        assert_eq!(session.state()["schedule"]["job"]["stage"], "armed");
        holds
            .desktop_seen("desktop-back", vec!["Heating".into()])
            .unwrap();
        let session = Arc::new(session);
        let ticking = {
            let session = session.clone();
            thread::spawn(move || tick(&session, 200).unwrap())
        };
        let end = std::time::Instant::now() + Duration::from_secs(10);
        while session.state()["schedule"]["job"]["stage"] != "running" {
            assert!(std::time::Instant::now() < end, "it did not start");
            thread::sleep(Duration::from_millis(10));
        }
        ticking.join().unwrap();
        assert_eq!(std::fs::read_dir(&root).unwrap().count(), 1, "one run");
    }
    /// Review 2026-12-07 section 5: the program settings kept in the file
    /// are checked when the store opens, as a command's are. A rule the
    /// commands would refuse (here `tau_min: 0`, which made every rate NaN)
    /// is replaced by the default, the reason kept as the store's error and
    /// logged; the job and the light's warm-up are untouched.
    #[test]
    fn a_stored_rule_the_commands_would_refuse_is_replaced_on_open() {
        let tmp = tempfile::tempdir().unwrap();
        let path = tmp.path().join("schedule.json");
        let mut s = Store::open(path.clone(), 5, 100).unwrap();
        s.set_warmup(7).unwrap();
        s.set_program(crate::program::ProgramSettings {
            sentinels: crate::program::Sentinels { enabled: true },
            ..Default::default()
        })
        .unwrap();
        let mut stored: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
        stored["program"]["warm_up"]["law"]["tau_min"] = json!(0.0);
        stored["program"]["warm_up"]["max_wait_min"] = json!(-3.0);
        std::fs::write(&path, serde_json::to_vec(&stored).unwrap()).unwrap();
        let s = Store::open(path.clone(), 5, 101).unwrap();
        let program = s.program();
        assert_eq!(program.warm_up, crate::program::WarmUpRule::default());
        assert!(program.sentinels.enabled, "the valid part is kept");
        assert_eq!(s.warmup(), 7);
        let error = s.error.clone().expect("the reason is kept");
        assert!(error.contains("warm-up"), "{error}");
        program.validate().unwrap();
        // A valid file opens with no error.
        let mut fresh = Store::open(tmp.path().join("other.json"), 5, 100).unwrap();
        fresh
            .set_program(crate::program::ProgramSettings::default())
            .unwrap();
        let reopened = Store::open(tmp.path().join("other.json"), 5, 101).unwrap();
        assert_eq!(reopened.error, None);
    }
}
