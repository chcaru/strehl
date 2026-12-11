//! N1, the proof picture: before a long capture, one frame stopped down so
//! the whole subject is sharp in it, framed as the stack will frame it, so
//! the owner sees composition, glare and outline before committing forty
//! minutes ("this is what you are about to shoot").
//!
//! The camera is set to one shot, f/22 (or the nearest the lens offers
//! below it) and a shutter that keeps the exposure, one test frame is taken
//! where the lens stands, and the camera's shot count, aperture and shutter
//! are put back, whatever happened in between. The frame is developed on a
//! worker for the canvas and its RAW deleted (a proof, not a stack).
use std::collections::VecDeque;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

use strehl_capture::session::{Command, PositionsKind};

use super::own_run::{self, Asked, OwnRun, Sight};
use super::test_shot;
use crate::capture_client::Snapshot;

/// f/22 as the camera writes FNumber (with the owner's 2x teleconverter
/// the camera reports the effective f-number, f/5.6 wide open).
pub(crate) const PROOF_F: u64 = 2200;
/// The longest shutter the proof takes; a longer one it would need is
/// reported as stops under.
const MAX_SECONDS: f64 = 30.0;
/// Each step's limit: a command applied, or the frame taken and saved.
const STEP_TIMEOUT: Duration = Duration::from_secs(120);
/// The preview's width (the canvas draws it fitted).
const PREVIEW_WIDTH: usize = 2400;

/// The camera's settings the proof changes, as the camera writes them.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Settings {
    pub iso: u64,
    pub shutter: u64,
    pub f_number: u64,
    pub shots: u64,
}

/// What the proof will set, what it puts back, and how far short of the
/// stack's exposure it falls when the shutter it needs is not offered.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct ProofPlan {
    pub proof: Settings,
    pub restore: Settings,
    pub under_stops: f64,
    pub position: u16,
}

fn seconds(code: u64) -> Option<f64> {
    strehl_capture::timing::shutter_seconds(code).filter(|s| s.is_finite() && *s > 0.0)
}

/// The proof's settings from the camera's state and lists.
pub(crate) fn plan(s: &Snapshot) -> anyhow::Result<ProofPlan> {
    let host = &s.host;
    anyhow::ensure!(
        host.capabilities.aperture,
        "The camera host cannot set the aperture: update it"
    );
    let e = host
        .exposure
        .as_ref()
        .ok_or_else(|| anyhow::anyhow!("The camera reports no exposure"))?;
    let (Some(iso), Some(shutter), Some(f_number)) = (e.iso, e.shutter, e.f_number) else {
        anyhow::bail!("The camera reports no ISO, shutter or aperture");
    };
    let position = host
        .position
        .ok_or_else(|| anyhow::anyhow!("The focus position is unknown"))?;
    let restore = Settings {
        iso,
        shutter,
        f_number,
        shots: host.shots(),
    };
    let f = e
        .f_number_options
        .iter()
        .copied()
        .filter(|&f| f <= PROOF_F)
        .max()
        .unwrap_or(f_number)
        .max(f_number);
    let base = seconds(shutter).ok_or_else(|| anyhow::anyhow!("Choose a timed shutter first"))?;
    let wanted = base * (f as f64 / f_number as f64).powi(2);
    let (code, chosen) = e
        .shutter_options
        .iter()
        .filter_map(|&c| seconds(c).map(|t| (c, t)))
        .filter(|&(_, t)| t <= MAX_SECONDS)
        .min_by(|a, b| {
            (a.1 / wanted)
                .log2()
                .abs()
                .total_cmp(&(b.1 / wanted).log2().abs())
        })
        .ok_or_else(|| anyhow::anyhow!("The camera lists no shutter for the proof"))?;
    Ok(ProofPlan {
        proof: Settings {
            iso,
            shutter: code,
            f_number: f,
            shots: 1,
        },
        restore,
        under_stops: (wanted / chosen).log2().max(0.0),
        position,
    })
}

/// One step: a command and what the host's state must show once it took.
#[derive(Clone, Debug)]
pub(crate) enum Step {
    Shots(u64),
    Aperture(u64),
    Exposure { iso: u64, shutter: u64 },
    Capture(u16),
}

impl Step {
    fn command(&self) -> Command {
        match *self {
            Self::Shots(shots) => Command::PixelShift { shots: shots as u8 },
            Self::Aperture(f_number) => Command::Aperture { f_number },
            Self::Exposure { iso, shutter } => Command::Exposure { iso, shutter },
            Self::Capture(at) => Command::CapturePositions {
                positions: vec![at],
                keep_power_on: true,
                kind: PositionsKind::Test,
                shutters: None,
            },
        }
    }
    /// The host shows the step done; `sight`: the capture's run.
    fn done(&self, s: &Snapshot, sight: Option<&Sight>) -> bool {
        let host = &s.host;
        let e = host.exposure.as_ref();
        let idle = !host.busy && !s.pending && host.editable;
        idle && match *self {
            Self::Shots(n) => host.shots() == n,
            Self::Aperture(f) => e.and_then(|e| e.f_number) == Some(f),
            Self::Exposure { iso, shutter } => {
                e.and_then(|e| e.iso) == Some(iso) && e.and_then(|e| e.shutter) == Some(shutter)
            }
            Self::Capture(_) => sight == Some(&Sight::Complete),
        }
    }
    /// What the capture asks for: one test frame at `at`, one RAW a plane.
    fn asked(&self) -> Option<Asked> {
        match *self {
            Self::Capture(at) => Some(Asked::new(own_run::TEST, Some(vec![at]), Some(1))),
            _ => None,
        }
    }
}

/// The proof's stages, advanced by the workspace once a frame.
#[derive(Default)]
pub(crate) enum ProofPicture {
    #[default]
    Idle,
    Running {
        steps: VecDeque<Step>,
        /// The steps that put the camera back; run even after a failure.
        restore: VecDeque<Step>,
        /// The current step was sent (at this time).
        sent: Option<Instant>,
        /// The capture's run, once sent (its folder once known to be it).
        run: Option<OwnRun>,
        failure: Option<String>,
        line: String,
    },
    Developing {
        folder: PathBuf,
        asked: Asked,
        task: crate::jobs::Task<([usize; 2], Vec<u8>)>,
        line: String,
    },
    Done {
        size: [usize; 2],
        rgb: std::sync::Arc<Vec<u8>>,
        line: String,
        /// The canvas took the picture.
        shown: bool,
    },
    Failed(String),
}

impl ProofPicture {
    pub fn running(&self) -> bool {
        matches!(self, Self::Running { .. } | Self::Developing { .. })
    }
    pub fn stage(&self) -> &'static str {
        match self {
            Self::Idle => "idle",
            Self::Running { .. } => "running",
            Self::Developing { .. } => "developing",
            Self::Done { .. } => "done",
            Self::Failed(_) => "failed",
        }
    }
    /// The line the plan column shows.
    pub fn line(&self) -> Option<String> {
        match self {
            Self::Idle => None,
            Self::Running {
                failure: Some(f), ..
            } => Some(format!("Putting the camera back after: {f}")),
            Self::Running { steps, .. } if steps.is_empty() => {
                Some("Putting the camera's settings back…".into())
            }
            Self::Running { .. } => Some("Taking the proof picture…".into()),
            Self::Developing { .. } => Some("Developing the proof picture…".into()),
            Self::Done { line, .. } => Some(line.clone()),
            Self::Failed(why) => Some(why.clone()),
        }
    }

    /// Starts the proof from `plan`.
    pub fn start(plan: &ProofPlan) -> Self {
        let (p, r) = (plan.proof, plan.restore);
        let mut steps = VecDeque::new();
        let mut restore = VecDeque::new();
        if r.shots != p.shots {
            steps.push_back(Step::Shots(p.shots));
        }
        if r.f_number != p.f_number {
            steps.push_back(Step::Aperture(p.f_number));
        }
        if r.shutter != p.shutter {
            steps.push_back(Step::Exposure {
                iso: p.iso,
                shutter: p.shutter,
            });
        }
        steps.push_back(Step::Capture(plan.position));
        // Back in the reverse order: the shutter before the aperture keeps
        // the camera's own checks satisfied at every step.
        if r.shutter != p.shutter {
            restore.push_back(Step::Exposure {
                iso: r.iso,
                shutter: r.shutter,
            });
        }
        if r.f_number != p.f_number {
            restore.push_back(Step::Aperture(r.f_number));
        }
        if r.shots != p.shots {
            restore.push_back(Step::Shots(r.shots));
        }
        let shutter = super::style::shutter_label(p.shutter);
        let mut line = format!(
            "Proof picture · f/{} · {shutter} · one shot at {}",
            p.f_number as f64 / 100.0,
            super::style::focus_units(plan.position)
        );
        if plan.under_stops >= 0.3 {
            line.push_str(&format!(
                " · {:.1} stops darker than the stack",
                plan.under_stops
            ));
        }
        Self::Running {
            steps,
            restore,
            sent: None,
            run: None,
            failure: None,
            line,
        }
    }

    /// Advances on a fresh state: sends the next command when the last one
    /// shows done, `send` returning an error that ends the proof (the
    /// settings are still put back). Returns a run folder the caller must
    /// remember as a test run.
    pub fn poll(
        &mut self,
        s: &Snapshot,
        now: Instant,
        send: &mut dyn FnMut(Command) -> anyhow::Result<String>,
    ) -> Option<PathBuf> {
        let mut mark = None;
        let state = std::mem::take(self);
        *self = match state {
            Self::Running {
                mut steps,
                mut restore,
                mut sent,
                mut run,
                mut failure,
                line,
            } => {
                // The capture's run: its folder as soon as it is written and
                // known to be this proof's (lane g1: never another run).
                let sight = run.as_mut().map(|r| {
                    let known = r.folder().is_some();
                    let sight = r.observe(s);
                    if !known {
                        mark = r.folder().map(Path::to_owned);
                    }
                    sight
                });
                let current = if failure.is_none() {
                    steps.front().cloned()
                } else {
                    None
                }
                .or_else(|| restore.front().cloned());
                let folder = run.as_ref().and_then(|r| r.folder().map(Path::to_owned));
                match current {
                    None => {
                        if let Some(f) = failure {
                            if let (Some(r), Some(folder)) = (&run, folder) {
                                own_run::remove(&folder, Some(&r.asked));
                            }
                            Self::Failed(f)
                        } else if let (Some(r), Some(folder)) = (run, folder) {
                            let worker = folder.clone();
                            Self::Developing {
                                folder,
                                asked: r.asked,
                                task: crate::jobs::spawn_task("strehl-proof-picture", move |_| {
                                    let raw = test_shot::first_raw(&worker)?;
                                    let frame = strehl_raw::decode(&raw)?;
                                    Ok(super::planes::preview_of(&frame, PREVIEW_WIDTH))
                                }),
                                line,
                            }
                        } else {
                            Self::Failed("The proof picture's RAW did not reach this PC".into())
                        }
                    }
                    Some(step) => {
                        let in_restore = failure.is_some() || steps.is_empty();
                        let capture = matches!(step, Step::Capture(_)) && !in_restore;
                        let lost = match &sight {
                            Some(Sight::Lost(why) | Sight::Ended(why)) if capture => {
                                Some(why.clone())
                            }
                            _ => None,
                        };
                        if let Some(at) = sent {
                            if step.done(s, sight.as_ref().filter(|_| capture)) {
                                if in_restore {
                                    restore.pop_front();
                                } else {
                                    steps.pop_front();
                                }
                                sent = None;
                            } else if let Some(why) = lost {
                                // Nothing at its place is read or removed.
                                failure.get_or_insert(format!(
                                    "The proof picture's frame did not arrive: {why}"
                                ));
                                sent = None;
                            } else if now.duration_since(at) > STEP_TIMEOUT {
                                let why =
                                    format!("the camera did not take {:?} in time", step.command());
                                if in_restore {
                                    // Nothing more can be done from here.
                                    return {
                                        *self = Self::Failed(format!(
                                            "The camera's settings may not be back: {why}"
                                        ));
                                        mark
                                    };
                                }
                                failure.get_or_insert(why);
                                sent = None;
                            }
                        } else if !s.host.busy && !s.pending && s.host.editable && s.fresh() {
                            match send(step.command()) {
                                Ok(request) => {
                                    sent = Some(now);
                                    if let Some(asked) = step.asked().filter(|_| capture) {
                                        run = Some(OwnRun::sent(s, asked, request, now));
                                    }
                                }
                                Err(e) if in_restore => {
                                    *self = Self::Failed(format!(
                                        "The camera's settings may not be back: {e:#}"
                                    ));
                                    return mark;
                                }
                                Err(e) => {
                                    failure.get_or_insert(format!("{e:#}"));
                                }
                            }
                        }
                        Self::Running {
                            steps,
                            restore,
                            sent,
                            run,
                            failure,
                            line,
                        }
                    }
                }
            }
            Self::Developing {
                folder,
                asked,
                task,
                line,
            } => match task.receiver.try_recv() {
                Ok(result) => {
                    own_run::remove(&folder, Some(&asked));
                    match result {
                        Ok((size, rgb)) => Self::Done {
                            size,
                            rgb: std::sync::Arc::new(rgb),
                            line,
                            shown: false,
                        },
                        Err(e) => {
                            Self::Failed(format!("The proof picture could not be read: {e:#}"))
                        }
                    }
                }
                Err(std::sync::mpsc::TryRecvError::Empty) => Self::Developing {
                    folder,
                    asked,
                    task,
                    line,
                },
                Err(std::sync::mpsc::TryRecvError::Disconnected) => {
                    Self::Failed("The proof picture's worker stopped".into())
                }
            },
            other => other,
        };
        mark
    }

    /// The picture for the canvas, once, when it is developed.
    pub fn take_picture(&mut self) -> Option<([usize; 2], std::sync::Arc<Vec<u8>>, String)> {
        match self {
            Self::Done {
                size,
                rgb,
                line,
                shown,
            } if !*shown => {
                *shown = true;
                Some((*size, rgb.clone(), line.clone()))
            }
            _ => None,
        }
    }
}

#[cfg(test)]
#[path = "capture-proof-picture-tests.rs"]
mod tests;
