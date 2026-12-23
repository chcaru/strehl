//! What the camera host says is wrong now, or is waiting for (lane
//! qf-lightwarn, the "powerwords" item): a plug that did not answer a
//! switch-off (`power.error`: "The camera may still be on: ..."), a PC that
//! does not answer (`storage.message` in its waiting states) and a failure.
//! The host owns the words; they are shown unchanged, while they stand and no
//! longer. The capture view, the plan, glance mode and the top bar's rig all
//! read them here, so none of them says "On track" or "Nothing needs you"
//! while one stands. Nothing standing adds no line.
//!
//! Every field is optional: an older host sends no `failure.reason` and no
//! `power.camera_off_in_s`, and one without studio outlets no `power`.
use eframe::egui::{self, Ui};
use serde_json::Value;

use super::flight::{HealthLine, health_row};
use super::follow::Progress;
use super::style::{self, CapturePalette, Mark};
use crate::capture_client::{SILENT_AFTER, Snapshot};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Kind {
    /// The host itself does not answer this desktop.
    Silent,
    /// The checker's: the light changed between planes, or between the shots
    /// of one.
    Light,
    /// `power.error`: the studio's plugs.
    Power,
    /// `failure`: what needs recovery, and how long the camera stays on.
    Camera,
    /// The transfer waits for the receiver on the PC, or gave up.
    Pc {
        /// The run goes on, but takes no exposure meanwhile.
        waiting: bool,
    },
}

/// One message of the host's that stands.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Standing {
    pub kind: Kind,
    pub text: String,
    /// `failure.reason`: the failure alone. `text` changes while one failure
    /// stands (how long the camera stays on, the RAWs still on the host).
    pub reason: Option<String>,
    /// What this desktop adds to the host's words: the clock time the camera
    /// goes off, and when a silent host was last heard. Both count from the
    /// host's last answer, not from now.
    pub added: String,
}

impl Standing {
    fn new(kind: Kind, text: String) -> Self {
        Self {
            kind,
            text,
            reason: None,
            added: String::new(),
        }
    }
    pub fn title(&self) -> &'static str {
        match self.kind {
            Kind::Silent => "Camera host",
            Kind::Light => "Light",
            Kind::Power => "Power",
            Kind::Camera => "Camera",
            Kind::Pc { .. } => "PC receiver",
        }
    }
    pub fn mark(&self) -> Mark {
        match self.kind {
            Kind::Camera => Mark::Bad,
            _ => Mark::Warn,
        }
    }
    /// The host's words, then [`Self::added`].
    pub fn line(&self) -> String {
        if self.added.is_empty() {
            self.text.clone()
        } else {
            format!("{} {}", sentence(&self.text), self.added)
        }
    }
    fn add(&mut self, words: &str) {
        if !self.added.is_empty() {
            self.added.push(' ');
        }
        self.added.push_str(words);
    }
    /// The words for the top bar, which stay while the message stands.
    pub fn told(&self) -> &str {
        self.reason.as_deref().unwrap_or(&self.text)
    }
}

/// `text` ended with a full stop, to stand before another sentence.
pub(crate) fn sentence(text: &str) -> String {
    let text = text.trim_end();
    let stop = if text.ends_with(['.', '!', '?']) {
        ""
    } else {
        "."
    };
    format!("{text}{stop}")
}

/// The host's messages as a page shows them ([`read_at`] the age of its last
/// answer).
pub(crate) fn of(s: &Snapshot) -> Vec<Standing> {
    let age = s.observed.map_or(0.0, |t| t.elapsed().as_secs_f64());
    read_at(&s.state, age)
}

/// The messages in a state that was just answered.
pub(crate) fn read(state: &Value) -> Vec<Standing> {
    read_at(state, 0.0)
}

/// The messages standing in the host's state, its last answer `age` seconds
/// old. A host that is silent may have mended what it said, or be dead itself:
/// each message then says when the host was last heard.
pub(crate) fn read_at(state: &Value, age: f64) -> Vec<Standing> {
    let mut out = messages(state);
    // The time belongs to the words that say the camera stays on: the
    // failure's, or without one the plugs'.
    if let Some(off) = state["power"]["camera_off_in_s"].as_u64()
        && let Some(m) = out
            .iter_mut()
            .rfind(|m| matches!(m.kind, Kind::Power | Kind::Camera))
    {
        // Seconds left now; the host gave them with its last answer.
        let left = off as f64 - age;
        let at = style::local_time_in(left);
        // Past it, only the host knows whether the camera went off.
        m.add(&if left < 0.0 {
            format!("The camera was due to go off at {at}.")
        } else {
            format!("The camera goes off at {at}.")
        });
    }
    if age >= SILENT_AFTER.as_secs_f64() {
        let heard = format!("Last heard at {}.", style::local_time_in(-age));
        out.iter_mut().for_each(|m| m.add(&heard));
    }
    out
}

/// The host's own words, the plugs' first: a camera left on is the one that
/// cannot wait.
fn messages(state: &Value) -> Vec<Standing> {
    let words = |v: &Value| {
        v.as_str()
            .map(str::trim)
            .filter(|t| !t.is_empty())
            .map(str::to_owned)
    };
    let mut out = Vec::new();
    if let Some(text) = words(&state["power"]["error"]) {
        out.push(Standing::new(Kind::Power, text));
    }
    let failure = &state["failure"];
    if failure.is_object() {
        out.push(Standing {
            reason: words(&failure["reason"]),
            ..Standing::new(
                Kind::Camera,
                words(&failure["message"])
                    .or_else(|| words(&failure["reason"]))
                    .unwrap_or_else(|| "Capture needs attention".into()),
            )
        });
    }
    let storage = &state["storage"];
    let waiting = match storage["state"].as_str() {
        Some("waiting_for_pc" | "buffer_full") => true,
        Some("transfer_failed" | "journal_unsent") => false,
        _ => return out,
    };
    // A transfer given up ends the run: its words are in the failure's then.
    if let Some(text) = words(&storage["message"])
        && !out
            .iter()
            .any(|s| s.text.contains(text.trim_end_matches('.')))
    {
        out.push(Standing::new(Kind::Pc { waiting }, text));
    }
    out
}

/// Everything that stands during (and after) a capture: a host that stopped
/// answering while it ran, then the host's own messages, which are the last
/// it sent, then what the checker found in the light.
pub(crate) fn all(s: &Snapshot, progress: Option<&Progress>) -> Vec<Standing> {
    let mut out = Vec::new();
    if let Some(silent) = s.silent_for().filter(|_| s.host.phase.active()) {
        out.push(Standing::new(
            Kind::Silent,
            format!(
                "No answer since {}. The capture may still be running there: check the network, then \
                 the Pi.",
                style::local_time_in(-silent.as_secs_f64())
            ),
        ));
    }
    out.extend(of(s));
    // During the capture the short line, which says what to do now; after
    // it the sentence of the Checks.
    if let Some(light) = progress.and_then(|p| {
        if s.host.phase.active() {
            p.light_live.as_ref()
        } else {
            p.light_words.as_ref()
        }
    }) {
        out.push(Standing::new(Kind::Light, light.clone()));
    }
    out
}

/// The run takes no exposure until the PC takes RAWs again.
pub(crate) fn waits_for_pc(standing: &[Standing]) -> bool {
    standing
        .iter()
        .any(|s| s.kind == Kind::Pc { waiting: true })
}

/// What the headline says in place of "On track" while a message stands.
pub(crate) fn headline(standing: &[Standing]) -> Option<&'static str> {
    if standing.is_empty() {
        None
    } else if standing.iter().any(|s| s.kind == Kind::Silent) {
        Some("Host not answering")
    } else if waits_for_pc(standing) {
        Some("Waiting for the PC")
    } else if standing.iter().all(|s| s.kind == Kind::Light) {
        Some("Light changed")
    } else {
        Some("Needs a look")
    }
}

/// The messages' rows, above whatever scrolls: at most `height` tall, then
/// they scroll by themselves. Draws nothing (`false`) when there are none.
pub(crate) fn rows<'a>(
    ui: &mut Ui,
    standing: impl Iterator<Item = &'a Standing>,
    height: f32,
    palette: &CapturePalette,
) -> bool {
    let mut standing = standing.peekable();
    if standing.peek().is_none() {
        return false;
    }
    egui::ScrollArea::vertical()
        .id_salt("capture-standing")
        .max_height(height)
        .auto_shrink([false, true])
        .show(ui, |ui| {
            ui.spacing_mut().item_spacing.y = 0.0;
            for s in standing {
                let line = HealthLine {
                    title: s.title(),
                    mark: s.mark(),
                    text: s.line(),
                    fraction: None,
                };
                health_row(ui, &line, palette);
            }
        });
    true
}

/// `text` without what the host may change from one attempt to the next (the
/// reason in brackets, and counts): the top bar tells a message once, not at
/// each attempt.
pub(crate) fn gist(text: &str) -> String {
    let mut depth = 0u32;
    text.chars()
        .filter(|c| {
            match c {
                '(' => depth += 1,
                ')' => {
                    depth = depth.saturating_sub(1);
                    return false;
                }
                _ => {}
            }
            depth == 0 && !c.is_ascii_digit()
        })
        .collect()
}

#[cfg(test)]
#[path = "capture-standing-tests.rs"]
mod tests;
