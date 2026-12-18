//! Lane no-drop, second commit (2026-12-17): the desktop's link to the host
//! for its holds, wrapped round the holds agent's poster.
//!
//! - With `STREHL_REQUEST_QUEUE` on, each hold answer the desktop posts, and
//!   once its own hold id, go to the log (a failed heartbeat too).
//! - With `STREHL_HOLD_LEAVING` on (the default, a bug fix; only `off` turns
//!   it off), a clean close ends with one `hold_desktop` heartbeat that lists
//!   no holds, posted after the close's give-back has confirmed or given up.
//!   The host then no longer picks this desktop for a hold request
//!   (`Holds::desktop_for` takes only a desktop that lists the hold). Without
//!   it, a desktop closed and opened again within 15 s had its first pass's
//!   hold request sent to the closed one, which failed 41 s later: "the
//!   desktop did not answer in time" (rig day 10's A3a; this lane's
//!   `handover` cell). After that heartbeat the agent's own heartbeats are not
//!   posted, so it cannot list its holds again; if the desktop is still
//!   running [`REVOKE_AFTER`] later (its close was cancelled), they are
//!   posted again.
//!
//! A desktop killed, crashed or switched off sends nothing: the host's 15 s
//! still apply to it, and only a host change can help there.
use std::sync::{
    Arc, Mutex,
    atomic::{AtomicBool, Ordering},
};
use std::time::{Duration, Instant};

use anyhow::Result;
use strehl_capture::hold::desktop::{Observed, Poster};
use strehl_capture::session::Command;

use super::outbox;

/// `STREHL_HOLD_LEAVING`: only `off` (any case) turns it off.
pub(crate) fn leaving_off(value: Option<&str>) -> bool {
    value.is_some_and(|v| v.trim().eq_ignore_ascii_case("off"))
}
pub(crate) fn leaving_on() -> bool {
    !leaving_off(std::env::var("STREHL_HOLD_LEAVING").ok().as_deref())
}

/// How long a close waits at most for the leaving heartbeat to be posted.
pub(crate) const LEAVE_WAIT: Duration = Duration::from_secs(3);
/// A desktop still running this long after its leaving heartbeat (its close
/// was cancelled) posts its holds again.
pub(crate) const REVOKE_AFTER: Duration = Duration::from_secs(10);

/// The agent's poster, wrapped.
pub(crate) struct HoldLink {
    inner: Poster,
    log: bool,
    leave: bool,
    /// This desktop's hold id and the state its last heartbeat was posted
    /// against, from the agent's own heartbeats.
    last: Mutex<Option<(String, Observed)>>,
    /// Heartbeats and the leaving heartbeat go one at a time, so none of the
    /// agent's can land after the leaving one.
    order: Mutex<Option<Instant>>,
    named: AtomicBool,
}

impl HoldLink {
    /// `log`: the request queue's log lines; `leave`: the leaving heartbeat.
    pub fn new(inner: Poster, log: bool, leave: bool) -> Arc<Self> {
        Arc::new(Self {
            inner,
            log,
            leave,
            last: Mutex::new(None),
            order: Mutex::new(None),
            named: AtomicBool::new(false),
        })
    }
    /// The poster the agent is given.
    pub fn poster(self: &Arc<Self>) -> Poster {
        let me = self.clone();
        Arc::new(move |seen: &Observed, command: Command| me.post(seen, command))
    }
    fn post(&self, seen: &Observed, command: Command) -> Result<()> {
        let answer = matches!(command, Command::HoldResult { .. });
        let me = match &command {
            Command::HoldDesktop {
                desktop: Some(id), ..
            } => Some(id.clone()),
            _ => None,
        };
        let words = outbox::words(&command);
        // A heartbeat: kept in order with the leaving one, and not posted
        // once this desktop has said it is leaving (until that is revoked).
        let order = me.as_ref().map(|_| self.order.lock().unwrap());
        if let (Some(id), Some(left)) = (&me, &order) {
            *self.last.lock().unwrap() = Some((id.clone(), seen.clone()));
            if left.is_some_and(|t| t.elapsed() < REVOKE_AFTER) {
                return Ok(());
            }
        }
        let result = (self.inner)(seen, command);
        // Posted while a leaving mark stood: the close was cancelled, the
        // mark goes (taken whether or not it is logged).
        if let Some(mut left) = order
            && left.take().is_some()
            && self.log
        {
            outbox::log("still running after its leaving heartbeat: its holds are listed again");
        }
        if self.log {
            match (&result, me) {
                (Ok(()), _) if answer => outbox::log(&format!("hold answer posted: {words}")),
                (Ok(()), Some(id)) if !self.named.swap(true, Ordering::Relaxed) => {
                    outbox::log(&format!(
                        "this desktop runs its holds as desktop {}",
                        outbox::short(&id)
                    ));
                }
                (Ok(()), _) => {}
                (Err(e), _) => outbox::log(&format!("hold answer not posted: {words}: {e:#}")),
            }
        }
        result
    }
    /// The close's last step: posts, on a thread of its own, a heartbeat that
    /// lists no holds. `None`: nothing to post (the switch off, or no
    /// heartbeat posted yet, so the host does not know this desktop). Else
    /// the flag set when it has been posted (or failed).
    pub fn begin_leaving(self: &Arc<Self>) -> Option<Arc<AtomicBool>> {
        if !self.leave {
            return None;
        }
        let (id, seen) = self.last.lock().unwrap().clone()?;
        let done = Arc::new(AtomicBool::new(false));
        let flag = done.clone();
        let me = self.clone();
        let started = std::thread::Builder::new()
            .name("capture-hold-leaving".into())
            .spawn(move || {
                let mut order = me.order.lock().unwrap();
                *order = Some(Instant::now());
                let result = (me.inner)(
                    &seen,
                    Command::HoldDesktop {
                        names: Vec::new(),
                        desktop: Some(id.clone()),
                    },
                );
                drop(order);
                if me.log {
                    match result {
                        Ok(()) => outbox::log(&format!(
                            "leaving: desktop {} lists no holds now",
                            outbox::short(&id)
                        )),
                        Err(e) => outbox::log(&format!(
                            "leaving: desktop {} could not tell the host: {e:#}",
                            outbox::short(&id)
                        )),
                    }
                }
                flag.store(true, Ordering::Release);
            });
        if started.is_err() {
            return None;
        }
        Some(done)
    }
}

#[cfg(test)]
#[path = "capture-hold-link-tests.rs"]
mod tests;
