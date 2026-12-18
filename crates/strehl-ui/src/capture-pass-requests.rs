//! Lane no-drop (2026-12-17): a calibration pass knows what became of its
//! requests.
//!
//! With `STREHL_REQUEST_QUEUE` on, the pass's hold request (main's rule,
//! unchanged: every pass asks the host to stand its enabled holds at its
//! start, when the host can) and its lens moves go in line behind any
//! request still pending, and the pass reads each one's answer
//! ([`crate::capture_client::Snapshot::outcome`]):
//! - a move or a light switch the host refused, or one that was never sent,
//!   ends the pass at once with the reason (before, the pass waited 40 s for
//!   a lens that never moved: "The lens did not reach its position");
//! - a hold request that could not be made keeps the pass from starting;
//! - a hold request the host refused is treated as the host treats a hold
//!   that fails at a stack's start: with any enabled hold that says "if it
//!   fails: do not start", the pass stops with the host's reason; with every
//!   enabled hold saying "shoot and mark", it goes on unheld and says so.
//!
//! A hold request the host took is the host's from then on: its row shows
//! it held or failed, as before.
//!
//! What the pass still has waiting when it ends is not sent. Off, the pass
//! sends as before and reads no answers.
use strehl_capture::session::Command;

use super::{CaptureWorkspace, holds, measure};
use crate::capture_client::{Snapshot, outbox};

/// The running pass's number and the requests it waits on.
#[derive(Clone, Debug, Default)]
pub(crate) struct PassRequests {
    /// Each pass's requests carry its number; a new pass takes the next.
    pub epoch: u64,
    /// The pass's hold request, until its answer is read.
    pub stand: Option<String>,
    /// The pass's last move or switch, and its words, until its answer is
    /// read.
    pub last: Option<(String, String)>,
    /// Second review, finding A: the ids of the pass's own requests, so what
    /// else is taken out of the line at its end (the owner's, its tools') is
    /// said on the workspace's line.
    pub sent: Vec<String>,
}

/// The number a request made now carries (review finding 5): the pass's,
/// while a calibration pass or its tools run, so a Stop or the pass's end
/// takes it out of the line; `None` otherwise, or with the switch off.
pub(crate) fn owner(ws: &CaptureWorkspace) -> Option<u64> {
    (outbox::on() && (ws.pass.running() || ws.calibration.running()))
        .then_some(ws.pass_requests.epoch)
}

/// Second review, note D; third look, T1: what the owner can do when a hold
/// that says "if it fails: do not start" kept the calibration from going
/// on. Wherever a hold's programs run, its `on_fail` lives on the camera
/// host: a hold made on this desktop (`defined` "ui") has it on its row
/// ("If it fails, shoot and mark the stack"); any other is in the holds
/// file on the camera host (`defined` "file"; the desktop's own holds file
/// carries only programs, never `on_fail`), named as the file names it.
pub(crate) fn stand_next_step(view: Option<&holds::View>) -> String {
    let stopping: Vec<&holds::Entry> = view
        .map(|v| {
            v.entries
                .iter()
                .filter(|e| e.enabled && e.on_fail != "continue")
                .collect()
        })
        .unwrap_or_default();
    let here = stopping.iter().any(|e| e.defined == "ui");
    let file = stopping.iter().any(|e| e.defined != "ui") || stopping.is_empty();
    let now = stopping
        .iter()
        .find(|e| e.defined != "ui")
        .map_or("stop", |e| e.on_fail.as_str());
    let tick = "tick \u{201c}If it fails, shoot and mark the stack\u{201d} in its settings";
    let set = format!("set on_fail to continue (now {now}, in the holds file on the camera host)");
    match (here, file) {
        (true, false) => format!("Put the hold right, or {tick}, then calibrate again"),
        (false, _) => format!("Put the hold right, or {set}, then calibrate again"),
        (true, true) => format!(
            "Put the hold right, or for a hold made here {tick}, and for any other {set}, then calibrate again"
        ),
    }
}

/// The enabled holds a stand would apply, and whether any of them says
/// "if it fails: do not start" (the same test as `stand_for_calibration`'s
/// and the host's at a stack's start).
pub(crate) fn stand_holds(view: &holds::View) -> (Vec<String>, bool) {
    let enabled: Vec<&holds::Entry> = view.entries.iter().filter(|e| e.enabled).collect();
    let names = enabled.iter().map(|e| e.name.clone()).collect();
    let stop = enabled.iter().any(|e| e.on_fail != "continue");
    (names, stop)
}

impl CaptureWorkspace {
    /// A pass's start: its number, and its hold request (main's rule: the
    /// holds stand when the host can stand them and one is enabled). On:
    /// the request is followed; one that cannot be made is an error, and
    /// the pass does not start. Off: `stand_for_calibration` as before.
    pub(super) fn stand_for_pass(&mut self, s: &Snapshot) -> anyhow::Result<()> {
        if !outbox::on() {
            self.stand_for_calibration(s);
            return Ok(());
        }
        self.pass_requests = PassRequests {
            epoch: self.pass_requests.epoch + 1,
            ..Default::default()
        };
        // Review finding 4: the rule's "no stand" leaves a line too.
        let Some(view) = holds::View::read(s) else {
            outbox::log("pass started, no stand asked: the camera host has no holds");
            return Ok(());
        };
        if !view.can_stand {
            outbox::log("pass started, no stand asked: the camera host cannot keep holds standing");
            return Ok(());
        }
        if !view.entries.iter().any(|e| e.enabled) {
            outbox::log("pass started, no stand asked: no hold is enabled");
            return Ok(());
        }
        let (names, _) = stand_holds(&view);
        let id = s
            .request(Command::HoldStand { names: Vec::new() })
            .and_then(|r| {
                let id = r.id.clone();
                self.submit(r).map(|()| id)
            })
            .map_err(|e| {
                anyhow::anyhow!(
                    "{}: the hold request could not be made: {e:#}. The calibration did not start. Calibrate again once the camera host answers",
                    names.join(", ")
                )
            })?;
        self.pass_requests.stand = Some(id);
        Ok(())
    }

    /// One of the running pass's own requests (a lens move, the light). On:
    /// it carries the pass's number and its answer is read; an error is the
    /// request not made. Off: `command` as before (`Ok` whatever happened).
    pub(super) fn pass_command(&mut self, s: &Snapshot, command: Command) -> anyhow::Result<()> {
        if !outbox::on() {
            self.command(s, command);
            return Ok(());
        }
        let words = outbox::words(&command);
        let owner = self.pass_requests.epoch;
        let result = s.request(command).and_then(|r| {
            let id = r.id.clone();
            self.connection
                .as_ref()
                .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
                .command_owned(r, owner)
                .map(|()| id)
        });
        match result {
            // The error line is left as it is: a hold request's words stay.
            Ok(id) => {
                self.pass_requests.sent.push(id.clone());
                self.pass_requests.last = Some((id, words));
                Ok(())
            }
            Err(e) => {
                let why = format!("{e:#}");
                self.error = Some(why.clone());
                Err(anyhow::anyhow!("{words} was not sent: {why}"))
            }
        }
    }

    /// The answers to the running pass's requests, once a frame. `Some`:
    /// the words the pass stops with. Off: never.
    pub(super) fn pass_answers(&mut self, s: &Snapshot) -> Option<String> {
        if !outbox::on() {
            return None;
        }
        if let Some(id) = self.pass_requests.stand.clone()
            && let Some(answer) = s.outcome(&id)
        {
            self.pass_requests.stand = None;
            if let Some(why) = answer {
                let view = holds::View::read(s);
                let (names, stop) = view.as_ref().map(stand_holds).unwrap_or_default();
                let line = format!(
                    "{}: the hold request was not taken: {why}",
                    if names.is_empty() {
                        "The holds".to_owned()
                    } else {
                        names.join(", ")
                    }
                );
                outbox::log(&line);
                if stop {
                    return Some(format!(
                        "{line}. The calibration stopped, as a stack would not start (if it fails: do not start). {}",
                        stand_next_step(view.as_ref())
                    ));
                }
                self.error = Some(format!(
                    "{line}. The calibration goes on unheld (if it fails: shoot and mark)"
                ));
            }
        }
        if let Some((id, words)) = self.pass_requests.last.clone()
            && let Some(answer) = s.outcome(&id)
        {
            self.pass_requests.last = None;
            if let Some(why) = answer {
                return Some(format!("The camera host did not take {words}: {why}"));
            }
        }
        None
    }

    /// The pass ended or was stopped: what it still has waiting is not sent.
    pub(super) fn pass_ended(&mut self) {
        if !outbox::on() {
            return;
        }
        self.pass_requests.last = None;
        let Some(c) = &self.connection else {
            return;
        };
        // Second review, finding A: what was not the pass's own (the owner's,
        // the calibration's tools') is said where the owner sees it.
        let own = std::mem::take(&mut self.pass_requests.sent);
        let others: Vec<String> = c
            .drop_owned(self.pass_requests.epoch, "the calibration ended")
            .into_iter()
            .filter(|d| d.id.as_ref().is_none_or(|id| !own.contains(id)))
            .map(|d| d.words)
            .collect();
        if !others.is_empty() {
            self.error = Some(format!(
                "Not sent, as the calibration ended: {}",
                others.join("; ")
            ));
        }
    }

    /// The pass's stage after a request it could not make: it ends there.
    pub(super) fn pass_not_sent(e: anyhow::Error) -> measure::Stage {
        measure::Stage::Failed(format!("{e:#}"))
    }
}

#[cfg(test)]
#[path = "capture-pass-requests-tests.rs"]
mod tests;
