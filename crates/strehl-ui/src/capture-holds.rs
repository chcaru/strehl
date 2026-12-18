//! C8: holds on the desktop. Something the user names (in this house, the
//! heating), put into a quiet state before a capture and put back after it
//! by a route the user supplies. The list is defined in settings files on
//! the machines that run it, never here: the desktop shows it, ticks it,
//! orders it, tests it and releases it by name.
//!
//! Read leniently from the host's `holds` (display only; a host without
//! `capabilities.holds` shows nothing). With no hold configured nothing is
//! shown anywhere but the rig settings' own empty list (step 10).
//!
//! Lane c8b: `ask` and `outlet` holds can be made, changed and removed here
//! (the host keeps them apart from its commands file); a `command` hold is
//! still defined only in the settings file of the machine that runs it, and
//! here it can be ticked, ordered, tested and measured, nothing else.
//! "Measure this hold" (step 6) is shown under its hold; a watchdog that
//! could not be started outside its starter's process group is a standing
//! notice; holds kept through a calibration's review (step 8) show their
//! time left.
use eframe::egui::{self, Ui};
use serde_json::Value;
use strehl_capture::session::Command;

use super::style::{self, ButtonKind, CapturePalette};
use crate::capture_client::Snapshot;
use strehl_capture::hold::{OnFail, Plug, RouteKind, UiHold, When};

/// Lane cap-words: a hold's cap in words, before Start and when it acts.
#[path = "capture-hold-cap.rs"]
pub(crate) mod cap;

/// What the user asked of a hold.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum HoldIntent {
    Enable(String, bool),
    /// Move this hold one place earlier in the list.
    Earlier(String),
    Test(String),
    ReleaseNow(String),
    Retry(String),
    Dismiss(String),
    /// The `ask` hold's tick box ("Heating off?").
    Tick(String, bool),
    /// Lane c8b: add or change (its name before) a hold made here.
    Define(Draft, Option<String>),
    /// Lane c8b: remove a hold made here.
    Remove(String),
    /// Lane c8b: "Measure this hold": open its explanation.
    Measure(String),
    /// ... start it (the first probes are taken released).
    MeasureStart,
    /// ... the `ask` hold was put in its quiet state by hand.
    MeasureHeld,
    /// ... stop it (whatever it applied is released).
    MeasureStop,
    /// ... close its result.
    MeasureClose,
    /// Lane c8b: the settle time a measure offered, for a hold made here.
    UseSettle(String, u32),
    /// Lane c8b: release the holds kept for a calibration's review.
    ReleaseStanding,
    /// Lane hold-state (rig re-test): a hold whose desktop was lost: a
    /// connected desktop that runs it runs its release program.
    ReleaseLost(String),
}

/// A hold being made or changed here (lane c8b): `ask` or `outlet` only.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub(crate) struct Draft {
    pub name: String,
    /// `ask` or `outlet`.
    pub route: String,
    pub line: Option<String>,
    pub outlet: Option<String>,
    pub settle_s: u32,
    pub max_minutes: u32,
    /// Only for plans whose shutter is at least this long (ms); `None`:
    /// always.
    pub shutter_at_least_ms: Option<u32>,
    pub on_fail_continue: bool,
    pub enabled: bool,
}
impl Draft {
    /// The host's form of it.
    pub fn ui_hold(&self) -> Result<UiHold, String> {
        let route = match self.route.as_str() {
            "ask" => RouteKind::Ask,
            "outlet" => RouteKind::Outlet,
            _ => return Err("Only by-hand and outlet holds are made here".into()),
        };
        let hold = UiHold {
            name: self.name.trim().to_owned(),
            route,
            outlet: (route == RouteKind::Outlet).then(|| Plug {
                id: self.outlet.clone().unwrap_or_default().trim().to_owned(),
                ip: None,
            }),
            line: (route == RouteKind::Ask).then(|| {
                self.line
                    .clone()
                    .filter(|l| !l.trim().is_empty())
                    .unwrap_or_else(|| format!("{}?", self.name.trim()))
            }),
            settle_s: self.settle_s,
            max_minutes: self.max_minutes,
            when: match self.shutter_at_least_ms {
                Some(ms) => When::Shutter {
                    shutter_at_least_s: f64::from(ms) / 1000.0,
                },
                None => When::default(),
            },
            on_fail: if self.on_fail_continue {
                OnFail::Continue
            } else {
                OnFail::Stop
            },
            enabled: self.enabled,
        };
        hold.validate().map_err(|e| format!("{e:#}"))?;
        Ok(hold)
    }
    /// A hold made here, as the host lists it, to change.
    pub fn of(e: &Entry) -> Self {
        Self {
            name: e.name.clone(),
            route: e.route.clone(),
            line: e.line.clone(),
            outlet: e.outlet_id.clone(),
            settle_s: e.settle_s as u32,
            max_minutes: e.max_minutes as u32,
            shutter_at_least_ms: e.shutter_at_least_s.map(|s| (s * 1000.0).round() as u32),
            on_fail_continue: e.on_fail == "continue",
            enabled: e.enabled,
        }
    }
}

/// What the desktop itself knows about holds (lane c8b): "Measure this
/// hold", for the rig rows.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Local {
    /// Why a measure cannot start now, or `None` when it can.
    pub measure_blocked: Option<String>,
    pub measure: Option<MeasureView>,
    /// Fixtures only (`plan+holds-c8b-form`, review of c8b): the hold whose
    /// form is shown open, so the form can be rendered without a click.
    pub form_fixture: Option<String>,
}
/// A measure as the rig rows show it.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct MeasureView {
    pub name: String,
    /// Before its start: the explanation and Start.
    pub explain: bool,
    pub running: bool,
    /// An `ask` hold to be put in its quiet state by hand now: its line.
    pub by_hand: Option<String>,
    /// Where it is ("Released: probe 3, 2:10 of 5:00").
    pub status: String,
    /// The result's lines, or why it failed.
    pub lines: Vec<String>,
    pub failed: bool,
    /// The settle time it offers (a hold that helps).
    pub offered_settle: Option<u32>,
}

/// One hold as the host shows it: never a program or an argument.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Entry {
    pub name: String,
    pub route: String,
    /// `host` or `desktop` for a `command`.
    pub on: Option<String>,
    pub enabled: bool,
    pub line: Option<String>,
    pub settle_s: u64,
    pub max_minutes: u64,
    pub on_fail: String,
    pub desktop_connected: Option<bool>,
    /// Lane c8b: `file` (its settings file) or `ui` (made here).
    pub defined: String,
    /// A hold made here: its outlet's device id.
    pub outlet_id: Option<String>,
    /// `when`: only for shutters at least this long (s).
    pub shutter_at_least_s: Option<f64>,
}
/// A hold applied for a capture or a test.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Active {
    pub name: String,
    pub route: String,
    /// `held`, `releasing`, `released` or `failing`.
    pub state: String,
    pub test: bool,
    pub until_unix_ms: Option<u64>,
    pub ended: Option<String>,
    /// Lane c8b: kept for a calibration's review or a measure.
    pub standing: bool,
    pub settle_until_unix_ms: Option<u64>,
    pub held_at_unix_ms: Option<u64>,
    pub outcome: Option<String>,
    pub failure: Option<String>,
    /// Lane hold-state: its notice was dismissed by the owner.
    pub dismissed: bool,
    /// Lane session-hold: kept after a stack for the next Start until then;
    /// the host releases it at that time.
    pub kept_until_unix_ms: Option<u64>,
    /// Session-hold round 2: a Start pressed has taken the kept hold; it
    /// stays through that Start's warm-ups.
    pub taken_by_start: bool,
    /// Its programs run on a desktop (`on: desktop`): a PC that loses power
    /// or sleeps before its release gets out leaves it held until that PC
    /// next starts.
    pub on_desktop: bool,
}
/// The host's holds.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct View {
    pub entries: Vec<Entry>,
    pub error: Option<String>,
    pub settings_file: Option<String>,
    pub active: Vec<Active>,
    /// (name, message): releases that failed through their retries.
    pub alerts: Vec<(String, String)>,
    /// Lane hold-state: the names among `alerts` whose state is unknown (a
    /// desktop hold whose desktop was lost): dismissed, not retried.
    pub unknown: Vec<String>,
    /// The kind of each of `alerts`, in order: "unknown", "info" or
    /// "failed".
    pub alert_kinds: Vec<&'static str>,
    pub reminders: Vec<String>,
    pub confirmed: Vec<String>,
    /// "Heating will be released after plane 212 of 300".
    pub caps: Vec<String>,
    /// Lane session-hold: for each of `caps`, whether the hold is kept from
    /// the stack before (its cap counts from when it first went on).
    pub caps_kept: Vec<bool>,
    /// Lane cap-words: the holds the host's plan takes (enabled, their
    /// `when` met), in its order; empty from a host that does not say.
    pub plan_names: Vec<String>,
    pub settle_s: u64,
    pub schedule_warnings: Vec<String>,
    pub test: Option<Value>,
    /// Lane c8b: the host's watchdog runs inside its process group, and
    /// this desktop's: standing notices.
    pub watchdog_warning: Option<String>,
    pub desktop_watchdog_warning: Option<String>,
    /// The host makes `ask` and `outlet` holds from here, and keeps holds
    /// standing.
    pub can_define: bool,
    pub can_stand: bool,
    pub standing_applying: bool,
}
fn strings(v: &Value) -> Vec<String> {
    v.as_array()
        .into_iter()
        .flatten()
        .filter_map(|x| x.as_str().map(str::to_owned))
        .collect()
}
fn text(v: &Value) -> Option<String> {
    v.as_str().map(str::to_owned)
}
impl View {
    /// The host's holds, or `None` from a host without them.
    pub fn read(s: &Snapshot) -> Option<Self> {
        if s.state["capabilities"]["holds"] != true {
            return None;
        }
        let h = &s.state["holds"];
        let entries = h["entries"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|e| {
                Some(Entry {
                    name: text(&e["name"])?,
                    route: text(&e["route"]).unwrap_or_default(),
                    on: text(&e["on"]),
                    enabled: e["enabled"] != false,
                    line: text(&e["line"]),
                    settle_s: e["settle_s"].as_u64().unwrap_or(0),
                    max_minutes: e["max_minutes"].as_u64().unwrap_or(0),
                    on_fail: text(&e["on_fail"]).unwrap_or_else(|| "stop".into()),
                    desktop_connected: e["desktop_connected"].as_bool(),
                    defined: text(&e["defined"]).unwrap_or_else(|| "file".into()),
                    outlet_id: text(&e["outlet"]["id"]),
                    shutter_at_least_s: e["when"]["shutter_at_least_s"].as_f64(),
                })
            })
            .collect();
        let active: Vec<Active> = h["active"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|a| {
                Some(Active {
                    name: text(&a["name"])?,
                    route: text(&a["route"]).unwrap_or_default(),
                    state: text(&a["state"]).unwrap_or_default(),
                    test: a["test"] == true,
                    until_unix_ms: a["until_unix_ms"].as_u64(),
                    ended: text(&a["ended"]),
                    standing: a["standing"] == true,
                    dismissed: a["dismissed"] == true,
                    settle_until_unix_ms: a["settle_until_unix_ms"].as_u64(),
                    held_at_unix_ms: a["held_at_unix_ms"].as_u64(),
                    outcome: text(&a["outcome"]),
                    failure: text(&a["failure"]),
                    kept_until_unix_ms: a["kept_until_unix_ms"].as_u64(),
                    taken_by_start: a["taken_by_start"] == true,
                    on_desktop: h["entries"].as_array().into_iter().flatten().any(|e| {
                        e["name"] == a["name"] && e["route"] == "command" && e["on"] == "desktop"
                    }),
                })
            })
            .collect();
        let unknown: Vec<String> = h["alerts"]
            .as_array()
            .into_iter()
            .flatten()
            .filter(|a| a["unknown"] == true)
            .filter_map(|a| text(&a["name"]))
            .collect();
        let alerts = h["alerts"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|a| Some((text(&a["name"])?, text(&a["message"]).unwrap_or_default())))
            .collect();
        // Twelfth and thirteenth readings: each notice's kind, by notice and
        // not by hold name (two notices for one hold each keep their own
        // button): "unknown" (a lost row), "info" (Dismiss), else "failed"
        // (Retry).
        let alert_kinds: Vec<&'static str> = h["alerts"]
            .as_array()
            .into_iter()
            .flatten()
            .filter(|a| text(&a["name"]).is_some())
            .map(|a| {
                if a["info"] == true {
                    "info"
                } else if a["unknown"] == true {
                    "unknown"
                } else {
                    "failed"
                }
            })
            .collect();
        // Never "put it back" for a hold that is held now: the screen does
        // not ask for two opposite things (acceptance lane).
        let reminders: Vec<String> = strings(&h["reminders"])
            .into_iter()
            .filter(|n| {
                !active.iter().any(|a: &Active| {
                    a.name == *n && matches!(a.state.as_str(), "held" | "releasing")
                })
            })
            .collect();
        Some(Self {
            entries,
            error: text(&h["error"]),
            settings_file: text(&h["settings_file"]),
            active,
            alerts,
            unknown,
            alert_kinds,
            reminders,
            confirmed: strings(&h["confirmed"]),
            caps: h["plan"]["caps"]
                .as_array()
                .into_iter()
                .flatten()
                .filter_map(|c| text(&c["message"]))
                .collect(),
            caps_kept: h["plan"]["caps"]
                .as_array()
                .into_iter()
                .flatten()
                .filter(|c| c["message"].is_string())
                .map(|c| c["kept"] == true)
                .collect(),
            plan_names: strings(&h["plan"]["names"]),
            settle_s: h["plan"]["settle_s"].as_u64().unwrap_or(0),
            schedule_warnings: strings(&h["schedule_warnings"]),
            test: h["test"].as_object().map(|_| h["test"].clone()),
            watchdog_warning: text(&h["watchdog_warning"]),
            desktop_watchdog_warning: text(&s.holds_desktop["watchdog_warning"]),
            can_define: s.state["capabilities"]["hold_define"] == true,
            can_stand: s.state["capabilities"]["hold_stand"] == true,
            standing_applying: h["standing_applying"] == true,
        })
    }
    /// The holds kept standing now (a calibration's review, a measure, or
    /// kept after a stack for the next Start).
    pub fn standing(&self) -> impl Iterator<Item = &Active> {
        self.active
            .iter()
            .filter(|a| a.standing && a.state == "held")
    }
    /// Lane session-hold: the holds kept after a stack for the next Start.
    pub fn kept(&self) -> impl Iterator<Item = &Active> {
        self.standing().filter(|a| a.kept_until_unix_ms.is_some())
    }
    /// The standing holds a calibration or a measure keeps (leaving the
    /// Capture station releases these, not the kept ones).
    pub fn stood(&self) -> impl Iterator<Item = &Active> {
        self.standing().filter(|a| a.kept_until_unix_ms.is_none())
    }
    /// The words for a plan's cap: what the owner can do about it.
    pub fn cap_lines(&self) -> Vec<String> {
        self.caps
            .iter()
            .enumerate()
            .map(|(i, c)| {
                if self.caps_kept.get(i) == Some(&true) {
                    // Its cap was set when it went on: raising it now does
                    // not move it (the review's words).
                    format!(
                        "{c}: release it now and Start holds it afresh after its settle, or split the stack"
                    )
                } else {
                    format!("{c}: raise its cap or split the stack")
                }
            })
            .collect()
    }
    /// Lane cap-words: the cap lines before Start as shown: this desktop's
    /// own (when a hold reaches its cap before the plan's end, by the plan's
    /// own time estimate), or the host's with `STREHL_CAP_WORDS=off`.
    pub fn plan_cap_words(&self, s: &Snapshot) -> Vec<String> {
        if !cap::cap_words_on() {
            return self.cap_lines();
        }
        cap::plan_cap_lines(self, s, now_unix_ms())
    }
    /// A standing hold still settling, or holds still being applied: a
    /// probe now would not read the state the stack is shot in (step 8).
    pub fn settling(&self, now_ms: u64) -> bool {
        self.standing_applying
            || self
                .standing()
                .any(|a| a.settle_until_unix_ms.is_some_and(|u| u > now_ms))
    }
    /// Lane hold-state: a hold shown "unknown" (its desktop lost) whose
    /// notice is not dismissed, or an unknown notice.
    pub fn lost(&self, name: &str) -> bool {
        self.active
            .iter()
            .any(|a| a.name == name && a.state == "unknown" && !a.dismissed)
            || self.unknown.iter().any(|n| n == name)
    }
    /// The names `lost` holds for, in order, once each.
    pub fn lost_names(&self) -> Vec<String> {
        let mut names: Vec<String> = self
            .active
            .iter()
            .filter(|a| a.state == "unknown" && !a.dismissed)
            .map(|a| a.name.clone())
            .chain(self.unknown.iter().cloned())
            .collect();
        names.dedup();
        let mut seen = Vec::new();
        names.retain(|n| {
            let new = !seen.contains(n);
            seen.push(n.clone());
            new
        });
        names
    }
    /// The notices that stand while their cause does.
    pub fn notices(&self) -> Vec<String> {
        let mut v: Vec<String> = self.watchdog_warning.iter().cloned().collect();
        if let Some(w) = &self.desktop_watchdog_warning {
            v.push(if v.is_empty() {
                format!("On this desktop: {w}")
            } else {
                "The same holds on this desktop, for the holds it runs.".to_owned()
            });
        }
        v
    }
    /// Anything to show outside the rig settings (step 10).
    /// Whether a notice of `kind` stands for hold `name`.
    pub fn has_alert(&self, name: &str, kind: &str) -> bool {
        self.alerts
            .iter()
            .zip(&self.alert_kinds)
            .any(|((n, _), k)| n == name && *k == kind)
    }
    pub fn shown(&self) -> bool {
        !self.entries.is_empty()
            || !self.alerts.is_empty()
            || !self.reminders.is_empty()
            || !self.notices().is_empty()
    }
    /// The `ask` holds the next start applies, with their lines.
    pub fn asks(&self) -> impl Iterator<Item = &Entry> {
        self.entries
            .iter()
            .filter(|e| e.enabled && e.route == "ask")
    }
}

/// The command an intent sends; `None` when it has nothing to send.
pub(crate) fn command(view: &View, intent: HoldIntent) -> Option<Command> {
    Some(match intent {
        HoldIntent::Enable(name, enabled) => Command::HoldEnable { name, enabled },
        HoldIntent::Earlier(name) => {
            let mut names: Vec<String> = view.entries.iter().map(|e| e.name.clone()).collect();
            let i = names.iter().position(|n| *n == name)?;
            if i == 0 {
                return None;
            }
            names.swap(i - 1, i);
            Command::HoldOrder { names }
        }
        HoldIntent::Test(name) => Command::HoldTest { name },
        HoldIntent::ReleaseNow(name) => Command::HoldReleaseNow { name },
        HoldIntent::Retry(name) => Command::HoldRetry { name },
        HoldIntent::Dismiss(name) => Command::HoldDismiss { name },
        HoldIntent::Tick(name, on) => {
            let mut names = view.confirmed.clone();
            names.retain(|n| *n != name);
            if on {
                names.push(name);
            }
            Command::HoldConfirm { names }
        }
        HoldIntent::Define(draft, previous) => Command::HoldDefine {
            entry: draft.ui_hold().ok()?,
            previous,
        },
        HoldIntent::Remove(name) => Command::HoldRemove { name },
        HoldIntent::UseSettle(name, settle_s) => {
            let e = view
                .entries
                .iter()
                .find(|e| e.name == name && e.defined == "ui")?;
            let mut draft = Draft::of(e);
            draft.settle_s = settle_s;
            Command::HoldDefine {
                entry: draft.ui_hold().ok()?,
                previous: None,
            }
        }
        HoldIntent::ReleaseStanding => Command::HoldReleaseStanding {},
        HoldIntent::ReleaseLost(name) => Command::HoldReleaseLost { name },
        // The desktop's own: "Measure this hold" runs here.
        HoldIntent::Measure(_)
        | HoldIntent::MeasureStart
        | HoldIntent::MeasureHeld
        | HoldIntent::MeasureStop
        | HoldIntent::MeasureClose => return None,
    })
}

/// Words for a route, never its programs.
pub(crate) fn route_words(e: &Entry) -> String {
    let route = match (e.route.as_str(), e.on.as_deref()) {
        ("command", Some("desktop")) => match e.desktop_connected {
            Some(true) => "command on this desktop".to_owned(),
            _ => "command on a desktop (none connected)".to_owned(),
        },
        ("command", _) => "command on the capture host".to_owned(),
        ("outlet", _) => "outlet switched off".to_owned(),
        ("ask", _) => "by hand".to_owned(),
        (other, _) => other.to_owned(),
    };
    let mut words = vec![route];
    if e.settle_s > 0 {
        words.push(format!("settle {} s", e.settle_s));
    }
    if e.route != "ask" {
        words.push(format!("at most {} min", e.max_minutes));
    }
    words.push(if e.on_fail == "continue" {
        "if it fails: shoot and mark".to_owned()
    } else {
        "if it fails: do not start".to_owned()
    });
    words.join(" · ")
}

/// A local time "03:40" for a unix time in milliseconds.
pub(crate) fn clock_at(unix_ms: u64) -> String {
    use chrono::TimeZone;
    chrono::Local
        .timestamp_millis_opt(unix_ms as i64)
        .single()
        .map(|t| t.format("%H:%M").to_string())
        .unwrap_or_default()
}

/// The clock now, in milliseconds since the epoch.
fn now_unix_ms() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_millis() as u64)
}

/// Lane cap-words: [`held_line`], with a hold its cap released said so,
/// and from which plane the stack is shot after the release ("Heating released by
/// its 90-minute cap at 13:55: planes from 54 on were shot after the release"). `STREHL_CAP_WORDS=off`: [`held_line`].
pub(crate) fn held_words(s: &Snapshot, a: &Active) -> String {
    if a.state == "released" && a.ended.as_deref() == Some("cap") && cap::cap_words_on() {
        return cap::capped_line(a, None, cap::cap_plane(s, a));
    }
    held_line(a)
}

/// The words for a held hold while a capture runs: "Heating held until
/// 03:40".
pub(crate) fn held_line(a: &Active) -> String {
    match (a.state.as_str(), a.until_unix_ms) {
        // Sixteenth reading: its check could not say whether it held.
        ("held", _) if a.outcome.as_deref() == Some("unknown") => {
            format!("{}: its check could not say whether it held", a.name)
        }
        // Lane session-hold: kept after the stack for the next Start.
        ("held", _) if a.kept_until_unix_ms.is_some() => kept_line(a),
        ("held", Some(until)) => format!("{} held until {}", a.name, clock_at(until)),
        ("held", None) => format!("{} held", a.name),
        ("releasing", _) => format!("{}: releasing", a.name),
        ("released", _) => format!("{} released", a.name),
        // "Release now" ran its release program; no check read it back.
        ("release_run", _) => format!("{}: release run, not confirmed", a.name),
        ("failing", _) => format!("{}: release failed, retrying", a.name),
        // Lane hold-state: the desktop that applied it was lost.
        ("unknown", _) if a.dismissed => {
            format!(
                "{}: its desktop was lost, state unknown (dismissed)",
                a.name
            )
        }
        ("unknown", _) => format!("{}: its desktop was lost, state unknown", a.name),
        ("dismissed", _) => format!("{}: state unknown, dismissed", a.name),
        _ => a.name.clone(),
    }
}

const RULE_PAD: f32 = 6.0;
fn rule(ui: &mut Ui, palette: &CapturePalette) {
    let left = ui.max_rect().left();
    let right = ui.max_rect().right();
    let top = ui.cursor().top();
    style::hairline(
        ui.painter(),
        egui::pos2(left, top + 0.5),
        egui::pos2(right, top + 0.5),
        palette.line,
    );
    ui.add_space(RULE_PAD);
}
fn wrapped(ui: &mut Ui, text: &str, size: f32, color: egui::Color32) {
    let mut job = style::job(text, size, color, 0.0);
    job.wrap.max_width = ui.available_width();
    ui.label(job);
}

/// The draft of a hold being made or changed here, kept in egui's memory
/// while the rig settings are open (lane c8b).
#[derive(Clone, Debug, Default)]
struct Form {
    open: bool,
    previous: Option<String>,
    name: String,
    route: String,
    line: String,
    outlet: String,
    settle: String,
    cap: String,
    shutter: String,
    on_fail_continue: bool,
    enabled: bool,
    error: Option<String>,
}
impl Form {
    fn new() -> Self {
        Self {
            open: true,
            route: "ask".into(),
            settle: "0".into(),
            cap: "90".into(),
            enabled: true,
            ..Self::default()
        }
    }
    fn of(e: &Entry) -> Self {
        Self {
            open: true,
            previous: Some(e.name.clone()),
            name: e.name.clone(),
            route: e.route.clone(),
            line: e.line.clone().unwrap_or_default(),
            outlet: e.outlet_id.clone().unwrap_or_default(),
            settle: e.settle_s.to_string(),
            cap: e.max_minutes.to_string(),
            shutter: e
                .shutter_at_least_s
                .map(|s| format!("{s}"))
                .unwrap_or_default(),
            on_fail_continue: e.on_fail == "continue",
            enabled: e.enabled,
            error: None,
        }
    }
    /// The draft, or what is wrong with it in words.
    fn draft(&self) -> Result<Draft, String> {
        let number = |text: &str, what: &str| -> Result<u32, String> {
            text.trim()
                .parse::<u32>()
                .map_err(|_| format!("{what} is a whole number"))
        };
        let shutter_at_least_ms = match self.shutter.trim() {
            "" => None,
            t => {
                let s: f64 = t
                    .parse()
                    .map_err(|_| "The shutter is a number of seconds".to_owned())?;
                Some(shutter_ms(s)?)
            }
        };
        let draft = Draft {
            name: self.name.trim().to_owned(),
            route: self.route.clone(),
            line: Some(self.line.trim().to_owned()).filter(|l| !l.is_empty()),
            outlet: Some(self.outlet.trim().to_owned()).filter(|o| !o.is_empty()),
            settle_s: number(&self.settle, "The settle")?,
            max_minutes: number(&self.cap, "The time limit")?,
            shutter_at_least_ms,
            on_fail_continue: self.on_fail_continue,
            enabled: self.enabled,
        };
        draft.ui_hold()?;
        Ok(draft)
    }
}

/// One labelled text entry of the form: square, ruled, as the rig values.
fn entry(ui: &mut Ui, label: &str, value: &mut String, width: f32, palette: &CapturePalette) {
    ui.horizontal(|ui| {
        ui.set_min_height(24.0);
        ui.spacing_mut().item_spacing.x = 8.0;
        let (rect, _) = ui.allocate_exact_size(egui::vec2(118.0, 22.0), egui::Sense::hover());
        style::paint_job(
            ui.painter(),
            rect.left_center(),
            egui::Align2::LEFT_CENTER,
            style::job(label, 12.0, palette.ink2, 0.0),
        );
        let edit = egui::TextEdit::singleline(value)
            .desired_width(width)
            .font(egui::FontId::proportional(12.5))
            .text_color(palette.ink)
            .background_color(palette.bg)
            .margin(egui::Margin::symmetric(6, 2));
        let r = ui.add_sized(egui::vec2(width, 22.0), edit);
        ui.painter().rect_stroke(
            r.rect,
            0.0,
            egui::Stroke::new(
                1.0_f32,
                if r.has_focus() {
                    palette.accent
                } else {
                    palette.line2
                },
            ),
            egui::StrokeKind::Inside,
        );
    });
}

/// The form to make or change a hold here: `ask` or `outlet` (lane c8b).
fn form_rows(ui: &mut Ui, form: &mut Form, palette: &CapturePalette, out: &mut Vec<HoldIntent>) {
    ui.add_space(4.0);
    rule(ui, palette);
    style::text(
        ui,
        if form.previous.is_some() {
            "Change the hold"
        } else {
            "A new hold"
        },
        12.5,
        palette.ink,
    );
    let width = (ui.available_width() - 126.0).clamp(80.0, 320.0);
    entry(ui, "Name", &mut form.name, width, palette);
    // One route a line: side by side, "Outlet" broke over two lines in the
    // rig settings' column at 1440 and 1060 px (review of c8b).
    for (route, label) in [("ask", "By hand"), ("outlet", "Outlet")] {
        ui.horizontal(|ui| {
            ui.set_min_height(24.0);
            ui.add_space(126.0);
            if style::option(ui, form.route == route, label, None, true, palette) {
                form.route = route.into();
            }
        });
    }
    if form.route == "outlet" {
        entry(ui, "Outlet's device id", &mut form.outlet, width, palette);
        wrapped(
            ui,
            "A plug of the kind the capture host drives, switched off for the hold and returned as it was found. It cuts power: not for anything that minds losing it. The rig's own light and camera outlets are refused.",
            11.5,
            palette.ink3,
        );
    } else {
        entry(ui, "Line before Start", &mut form.line, width, palette);
        wrapped(
            ui,
            "Shown with a tick box before each capture; at its end, \u{201c}you can put it back now\u{201d}.",
            11.5,
            palette.ink3,
        );
    }
    entry(ui, "Settle, s", &mut form.settle, 70.0, palette);
    if form.route != "ask" {
        entry(ui, "At most, min", &mut form.cap, 70.0, palette);
    }
    entry(ui, "Shutter at least, s", &mut form.shutter, 70.0, palette);
    wrapped(
        ui,
        "Leave the shutter empty to hold for every capture.",
        11.5,
        palette.ink3,
    );
    ui.horizontal(|ui| {
        ui.set_min_height(24.0);
        ui.add_space(126.0);
        if style::option(
            ui,
            form.on_fail_continue,
            "If it fails, shoot and mark the stack",
            None,
            true,
            palette,
        ) {
            form.on_fail_continue = !form.on_fail_continue;
        }
    });
    if let Some(e) = &form.error {
        wrapped(ui, e, 11.5, palette.warn);
    }
    ui.horizontal(|ui| {
        ui.set_min_height(26.0);
        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
            ui.spacing_mut().item_spacing.x = 4.0;
            if style::button(ui, "Save", ButtonKind::Plain, 22.0, true, palette).clicked() {
                match form.draft() {
                    Ok(draft) => {
                        out.push(HoldIntent::Define(draft, form.previous.clone()));
                        form.open = false;
                    }
                    Err(e) => form.error = Some(e),
                }
            }
            if style::button(ui, "Cancel", ButtonKind::Quiet, 22.0, true, palette).clicked() {
                form.open = false;
            }
        });
    });
    rule(ui, palette);
}

/// "Measure this hold" under its hold (lane c8b, step 6).
fn measure_rows(
    ui: &mut Ui,
    m: &MeasureView,
    view: &View,
    local: &Local,
    palette: &CapturePalette,
    out: &mut Vec<HoldIntent>,
) {
    ui.add_space(2.0);
    if m.explain {
        wrapped(
            ui,
            &format!(
                "Measure {name}: {name} is applied and, after its settle wait, frames are taken at the plan's shutter for five minutes; then it is released for five minutes (whatever {name} quiets should be running then), then applied again for five. About fifteen minutes and two settle waits. The detail kept is compared between the phases.",
                name = m.name
            ),
            11.5,
            palette.ink2,
        );
    } else if !m.status.is_empty() {
        wrapped(ui, &m.status, 11.5, palette.ink2);
    }
    if let Some(line) = &m.by_hand {
        wrapped(ui, line, 12.0, palette.ink);
    }
    for line in &m.lines {
        wrapped(
            ui,
            line,
            11.5,
            if m.failed { palette.warn } else { palette.ink },
        );
    }
    let entry = view.entries.iter().find(|e| e.name == m.name);
    if let (Some(settle), Some(e)) = (m.offered_settle, entry)
        && !m.running
    {
        if e.defined == "ui" {
            let use_settle = HoldIntent::UseSettle(m.name.clone(), settle);
            if shown(view, local, &use_settle).is_ok() {
                ui.horizontal(|ui| {
                    ui.set_min_height(24.0);
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        if style::button(
                            ui,
                            &format!("Use {settle} s as its settle"),
                            ButtonKind::Plain,
                            20.0,
                            true,
                            palette,
                        )
                        .clicked()
                        {
                            out.push(use_settle.clone());
                        }
                    });
                });
            }
        } else {
            wrapped(
                ui,
                &format!(
                    "To use it, set its settle_s to {settle} in the settings file that defines it."
                ),
                11.5,
                palette.ink3,
            );
        }
    }
    ui.horizontal(|ui| {
        ui.set_min_height(24.0);
        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
            ui.spacing_mut().item_spacing.x = 4.0;
            if m.explain {
                if style::button(ui, "Start", ButtonKind::Plain, 20.0, true, palette).clicked() {
                    out.push(HoldIntent::MeasureStart);
                }
                if style::button(ui, "Cancel", ButtonKind::Quiet, 20.0, true, palette).clicked() {
                    out.push(HoldIntent::MeasureClose);
                }
            } else if m.running {
                if m.by_hand.is_some()
                    && style::button(ui, "Done", ButtonKind::Plain, 20.0, true, palette).clicked()
                {
                    out.push(HoldIntent::MeasureHeld);
                }
                if style::button(ui, "Stop", ButtonKind::Quiet, 20.0, true, palette).clicked() {
                    out.push(HoldIntent::MeasureStop);
                }
            } else if style::button(ui, "Close", ButtonKind::Quiet, 20.0, true, palette).clicked() {
                out.push(HoldIntent::MeasureClose);
            }
        });
    });
}

/// The standing notices (lane c8b): a watchdog left in its starter's
/// process group.
fn notice_rows(ui: &mut Ui, view: &View, palette: &CapturePalette) {
    for n in view.notices() {
        wrapped(ui, &n, 11.5, palette.warn);
    }
}

/// Lane hold-state (rig re-test): each hold whose desktop was lost, with
/// what can be done from here: Release now (a connected desktop that runs
/// it runs its release program) and Dismiss (nothing is run; the real state
/// stays unknown). A button is drawn only where it would be taken.
fn lost_rows(
    ui: &mut Ui,
    view: &View,
    palette: &CapturePalette,
    offered: &dyn Fn(&HoldIntent) -> bool,
    out: &mut Vec<HoldIntent>,
) {
    for name in view.lost_names() {
        let line = view
            .alerts
            .iter()
            .find(|(n, _)| *n == name && view.unknown.contains(n))
            .map(|(_, m)| m.clone())
            .unwrap_or_else(|| {
                format!(
                    "{name}: the desktop that applied it was lost, so its state is unknown. That desktop puts it back on its own; check it by hand."
                )
            });
        wrapped(ui, &line, 12.5, palette.warn);
        ui.horizontal(|ui| {
            ui.set_min_height(26.0);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                ui.spacing_mut().item_spacing.x = 4.0;
                let dismiss = HoldIntent::Dismiss(name.clone());
                if offered(&dismiss)
                    && style::button(ui, "Dismiss", ButtonKind::Quiet, 22.0, true, palette)
                        .on_hover_text(
                            "Clear this notice; nothing is run, and its real state stays unknown",
                        )
                        .clicked()
                {
                    out.push(dismiss);
                }
                let release = HoldIntent::ReleaseLost(name.clone());
                if offered(&release)
                    && style::button(ui, "Release now", ButtonKind::Plain, 22.0, true, palette)
                        .on_hover_text(
                            "This desktop runs its release program now (safe to run twice)",
                        )
                        .clicked()
                {
                    out.push(release);
                }
            });
        });
    }
}

/// Why a hold's "Measure" button is not offered now, or `None` when it is
/// (lane ctl: the button and the control interface's `hold_measure_open`
/// read this one test). The button is shown only where the host keeps holds
/// standing (`View::can_stand`).
pub(crate) fn measure_refusal(s: &Snapshot, local: &Local) -> Option<String> {
    if !(s.fresh() && !s.pending && !s.host.phase.active()) {
        return Some("Wait until the camera host is idle between captures".into());
    }
    if local
        .measure
        .as_ref()
        .is_some_and(|m| m.running || m.explain)
    {
        return Some("A hold's measure is open; stop or close it first".into());
    }
    local.measure_blocked.clone()
}

/// Where the rows show the button that sends `intent` (lane ctl: the rows
/// and the control interface's `capture_hold` read this one test); why
/// not, in words. "Measure this hold"'s own buttons are not judged here.
pub(crate) fn shown(view: &View, local: &Local, intent: &HoldIntent) -> Result<(), String> {
    let entry = |name: &str| -> Result<(usize, &Entry), String> {
        view.entries
            .iter()
            .enumerate()
            .find(|(_, e)| e.name == name)
            .ok_or_else(|| format!("The camera host has no hold named {name:?}"))
    };
    let made_here = |name: &str| -> Result<&Entry, String> {
        let (_, e) = entry(name)?;
        if e.defined == "ui" {
            Ok(e)
        } else {
            Err(format!(
                "{name} is defined in a settings file on the machine that runs it; it is changed there, never here"
            ))
        }
    };
    let ok = |yes: bool, why: &str| if yes { Ok(()) } else { Err(why.to_owned()) };
    match intent {
        HoldIntent::Enable(name, _) => entry(name).map(|_| ()),
        HoldIntent::Earlier(name) => ok(entry(name)?.0 > 0, "It is first in the list already"),
        HoldIntent::Test(name) => ok(
            entry(name)?.1.route != "ask",
            "A by-hand hold has no test: nothing applies it",
        ),
        HoldIntent::Remove(name) => made_here(name).map(|_| ()),
        HoldIntent::Define(_, None) => ok(
            view.can_define,
            "This camera host cannot make holds here; update it",
        ),
        HoldIntent::Define(_, Some(previous)) => made_here(previous).map(|_| ()),
        HoldIntent::Tick(name, _) => ok(
            view.asks().any(|e| e.name == *name),
            "Only an enabled by-hand hold has a tick box",
        ),
        HoldIntent::ReleaseStanding => {
            ok(view.standing().next().is_some(), "No hold is kept standing")
        }
        HoldIntent::ReleaseNow(name) => ok(
            view.active
                .iter()
                .any(|a| a.name == *name && !a.test && a.route != "ask" && a.state == "held"),
            "That hold is not held for a capture now",
        ),
        HoldIntent::Retry(name) => ok(
            view.has_alert(name, "failed"),
            "That hold has no failed release to retry",
        ),
        // Rig re-test: Dismiss also clears what a lost desktop left (its
        // state unknown); Release now runs its release on a desktop.
        HoldIntent::Dismiss(name) => ok(
            view.reminders.iter().any(|n| n == name)
                || view.lost(name)
                || view.has_alert(name, "info"),
            "That hold has no reminder or unknown state to dismiss",
        ),
        HoldIntent::ReleaseLost(name) => {
            ok(
                view.lost(name) || view.unknown.contains(name),
                "That hold's state is not unknown",
            )?;
            ok(
                view.entries
                    .iter()
                    .any(|e| e.name == *name && e.desktop_connected == Some(true)),
                "No desktop that runs that hold is connected; release it by hand and dismiss it",
            )
        }
        HoldIntent::UseSettle(name, settle) => {
            let e = made_here(name)?;
            ok(
                local.measure.as_ref().is_some_and(|m| {
                    m.name == *name && !m.running && m.offered_settle == Some(*settle)
                }) && u64::from(*settle) != e.settle_s,
                "No finished measure of that hold offers a new settle time",
            )
        }
        HoldIntent::Measure(_)
        | HoldIntent::MeasureStart
        | HoldIntent::MeasureHeld
        | HoldIntent::MeasureStop
        | HoldIntent::MeasureClose => Err("Use the hold_measure operations".into()),
    }
}

/// Why the button for `intent` is not offered now, or `None` when it is:
/// [`shown`], and the host in a state that takes it (idle between
/// captures for the list's changes and ticks; answering for releases).
pub(crate) fn refusal(
    s: &Snapshot,
    view: &View,
    local: &Local,
    intent: &HoldIntent,
) -> Option<String> {
    if let Err(why) = shown(view, local, intent) {
        return Some(why);
    }
    let answering = s.fresh() && !s.pending;
    let between = answering && !s.host.phase.active();
    // Lane no-drop (review finding 2): releases go ahead of requests waiting.
    let first = s.takes_first();
    match intent {
        HoldIntent::UseSettle(..) => None,
        HoldIntent::ReleaseStanding
        | HoldIntent::ReleaseNow(_)
        | HoldIntent::Retry(_)
        | HoldIntent::Dismiss(_)
        | HoldIntent::ReleaseLost(_) => {
            (!first).then(|| "Wait until the camera host answers".to_owned())
        }
        _ => (!between).then(|| "Wait until the camera host is idle between captures".to_owned()),
    }
}

/// A shutter in seconds as the form takes it ("Shutter at least"), in ms.
pub(crate) fn shutter_ms(seconds: f64) -> Result<u32, String> {
    if !(seconds.is_finite() && seconds > 0.0 && seconds <= 3600.0) {
        return Err("The shutter is a number of seconds".into());
    }
    Ok((seconds * 1000.0).round() as u32)
}

/// The test's line under the list, and whether it went well.
pub(crate) fn test_line(test: &Value) -> (String, bool) {
    let name = test["name"].as_str().unwrap_or("");
    let line = if test["state"] == "testing" {
        format!("Testing {name}…")
    } else {
        let hold = test["hold"].as_str().unwrap_or("?");
        let released = test["released"] == true;
        let mut line = format!(
            "Test of {name}: {}; {}",
            match hold {
                "held" => "held",
                "unknown" => "held, its check could not say",
                _ => "the hold failed",
            },
            if released { "released" } else { "not released" }
        );
        if let Some(f) = test["hold_failure"].as_str() {
            line += &format!(" ({f})");
        }
        if let Some(f) = test["release_failure"].as_str() {
            line += &format!(" ({f})");
        }
        line
    };
    let ok = test["state"] != "done" || (test["hold"] == "held" && test["released"] == true);
    (line, ok)
}

/// The words the holds' rows show, for the control interface (lane ctl,
/// `capture.plan_view.holds`): the standing notices, each hold with its
/// route's words, what is kept standing, the ticks before Start, what is
/// held during a capture, the alerts and reminders, the test's line and
/// the errors. `None` from a host without holds.
pub(crate) fn public(s: &Snapshot, local: &Local) -> Option<Value> {
    let view = View::read(s)?;
    let entries: Vec<Value> = view
        .entries
        .iter()
        .map(|e| {
            let mut words = route_words(e);
            if let Some(line) = &e.line {
                words = format!("\u{201c}{line}\u{201d} · {words}");
            }
            if let Some(id) = &e.outlet_id {
                words = format!("{words} · {id}");
            }
            serde_json::json!({"name": e.name, "route": e.route, "enabled": e.enabled,
                "defined": e.defined, "words": words})
        })
        .collect();
    let asks: Vec<Value> = view
        .asks()
        .map(|e| {
            serde_json::json!({"name": e.name,
                "line": e.line.clone().unwrap_or_else(|| format!("{} held?", e.name)),
                "ticked": view.confirmed.contains(&e.name),
                "needed_for_start": e.on_fail != "continue"})
        })
        .collect();
    Some(serde_json::json!({
        "notices": view.notices(),
        "entries": entries,
        "standing": view.standing().map(standing_line).collect::<Vec<_>>(),
        "asks": asks,
        "caps": view.plan_cap_words(s),
        "held": view.active.iter().filter(|a| !a.test && a.route != "ask").map(|a| held_words(s, a)).collect::<Vec<_>>(),
        "alerts": view.alerts.iter().map(|(n, m)| serde_json::json!({"name": n, "message": m})).collect::<Vec<_>>(),
        "reminders": view.reminders.iter().map(|n| format!("{n}: you can put it back now")).collect::<Vec<_>>(),
        "test": view.test.as_ref().map(|t| { let (line, ok) = test_line(t); serde_json::json!({"line": line, "ok": ok}) }),
        "error": view.error,
        "desktop_error": s.holds_desktop["error"].as_str(),
        "can_define": view.can_define,
        "can_stand": view.can_stand,
        "measure_refused": measure_refusal(s, local),
    }))
}

/// The rig settings' "Hold during capture" list: tick, order, test and
/// measure each hold, make and change `ask` and `outlet` holds here, and
/// where the rest are defined. Empty by default.
pub(crate) fn rig_rows(
    ui: &mut Ui,
    s: &Snapshot,
    local: &Local,
    palette: &CapturePalette,
    out: &mut Vec<HoldIntent>,
) {
    let Some(view) = View::read(s) else {
        return;
    };
    // Lane ctl: what each button offers is the control interface's test too.
    let offered = |intent: &HoldIntent| refusal(s, &view, local, intent).is_none();
    let shows = |intent: &HoldIntent| shown(&view, local, intent).is_ok();
    let form_id = ui.id().with("c8b-hold-form");
    let mut form: Form = ui.data_mut(|d| d.get_temp::<Form>(form_id).unwrap_or_default());
    if let Some(name) = &local.form_fixture
        && !form.open
        && let Some(e) = view.entries.iter().find(|e| e.name == *name)
    {
        form = Form::of(e);
    }
    rule(ui, palette);
    ui.horizontal(|ui| {
        ui.set_min_height(22.0);
        style::text(ui, "Hold during capture", 12.5, palette.ink);
        let add = HoldIntent::Define(Draft::default(), None);
        if shows(&add) && !form.open {
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if style::button(
                    ui,
                    "Add a hold",
                    ButtonKind::Quiet,
                    20.0,
                    offered(&add),
                    palette,
                )
                .on_hover_text("By hand or an outlet; command holds are defined in a settings file")
                .clicked()
                {
                    form = Form::new();
                }
            });
        }
    });
    notice_rows(ui, &view, palette);
    if view.entries.is_empty() {
        wrapped(
            ui,
            "None. A hold is something that shakes the stand, put into a quiet state before each capture and put back after it, by a command, an outlet or by hand.",
            11.5,
            palette.ink3,
        );
    }
    let measure_refused = measure_refusal(s, local);
    for e in &view.entries {
        ui.add_space(4.0);
        ui.horizontal(|ui| {
            ui.set_min_height(22.0);
            ui.spacing_mut().item_spacing.x = 8.0;
            let enable = HoldIntent::Enable(e.name.clone(), !e.enabled);
            if style::toggle(ui, e.enabled, offered(&enable), palette)
                .on_hover_text(if e.enabled {
                    "Skip this hold for the next captures (it stays defined)"
                } else {
                    "Apply this hold before each capture"
                })
                .clicked()
            {
                out.push(enable);
            }
            style::text(
                ui,
                &e.name,
                12.5,
                if e.enabled { palette.ink } else { palette.ink3 },
            );
        });
        // Lane c8b: the hold's actions on a ruled line of their own, so a
        // long name and five buttons never overlap in a narrow column.
        ui.horizontal(|ui| {
            ui.set_min_height(22.0);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                ui.spacing_mut().item_spacing.x = 4.0;
                let remove = HoldIntent::Remove(e.name.clone());
                if shows(&remove) {
                    if style::button(
                        ui,
                        "Remove",
                        ButtonKind::Quiet,
                        20.0,
                        offered(&remove),
                        palette,
                    )
                    .clicked()
                    {
                        out.push(remove);
                    }
                    let change = HoldIntent::Define(Draft::default(), Some(e.name.clone()));
                    if style::button(
                        ui,
                        "Change",
                        ButtonKind::Quiet,
                        20.0,
                        offered(&change),
                        palette,
                    )
                    .clicked()
                    {
                        form = Form::of(e);
                    }
                }
                let can_measure = measure_refused.is_none();
                if view.can_stand
                    && style::button(ui, "Measure", ButtonKind::Plain, 20.0, can_measure, palette)
                        .on_hover_text(
                            local
                                .measure_blocked
                                .as_deref()
                                .unwrap_or("Measure what this hold is worth on this rig"),
                        )
                        .clicked()
                {
                    out.push(HoldIntent::Measure(e.name.clone()));
                }
                let test = HoldIntent::Test(e.name.clone());
                if shows(&test)
                    && style::button(ui, "Test", ButtonKind::Plain, 20.0, offered(&test), palette)
                        .on_hover_text("Apply it and release it now, to see both work")
                        .clicked()
                {
                    out.push(test);
                }
                let earlier = HoldIntent::Earlier(e.name.clone());
                if shows(&earlier)
                    && style::button(
                        ui,
                        "Earlier",
                        ButtonKind::Quiet,
                        20.0,
                        offered(&earlier),
                        palette,
                    )
                    .on_hover_text("Applied in list order, released in reverse")
                    .clicked()
                {
                    out.push(earlier);
                }
            });
        });
        let mut words = route_words(e);
        if let Some(line) = &e.line {
            words = format!("\u{201c}{line}\u{201d} · {words}");
        }
        if let Some(id) = &e.outlet_id {
            words = format!("{words} · {id}");
        }
        if e.defined == "ui" {
            words += " · made here";
        } else if e.route == "command" {
            words += " · defined in its settings file";
        }
        wrapped(ui, &words, 11.5, palette.ink3);
        for a in view.standing().filter(|a| a.name == e.name) {
            wrapped(ui, &standing_line(a), 11.5, palette.ink2);
        }
        if let Some(m) = local.measure.as_ref().filter(|m| m.name == e.name) {
            measure_rows(ui, m, &view, local, palette, out);
        }
    }
    if form.open {
        form_rows(ui, &mut form, palette, out);
    }
    ui.data_mut(|d| d.insert_temp(form_id, form));
    if let Some(test) = &view.test {
        let (line, ok) = test_line(test);
        ui.add_space(4.0);
        wrapped(
            ui,
            &line,
            11.5,
            if ok { palette.ink2 } else { palette.warn },
        );
    }
    if let Some(error) = &view.error {
        ui.add_space(4.0);
        wrapped(ui, error, 11.5, palette.warn);
    }
    ui.add_space(4.0);
    let mut defined = String::from(
        "Command holds are defined in a settings file on the machine that runs them, never over the network: ",
    );
    defined += &match &view.settings_file {
        Some(f) => format!("{f} on the capture host"),
        None => "the capture host's holds file".into(),
    };
    let desktop = &s.holds_desktop;
    if let Some(f) = desktop["settings_file"].as_str() {
        defined += &format!(", and {f} on this desktop for the commands it runs");
    }
    defined += if view.can_define {
        ". By-hand and outlet holds can be made here."
    } else {
        "."
    };
    defined += " A hold whose loss would matter should end by itself (a timed hold the appliance keeps itself), with Strehl's release as the early exit. An outlet hold cuts power: not for anything that minds losing it.";
    wrapped(ui, &defined, 11.5, palette.ink3);
    if let Some(e) = desktop["error"].as_str() {
        wrapped(
            ui,
            &format!("This desktop's holds: {e}"),
            11.5,
            palette.warn,
        );
    }
    ui.add_space(4.0);
}

/// Lane session-hold: "Heating held for the next stack until 22:15 (12 min
/// left): a Start before then begins without its settle; after that it is
/// released".
///
/// Session-hold round 2: taken by a Start that was pressed, "Heating held
/// for the Start under way: it goes into the stack without its settle"; and
/// for a hold run on a desktop, what a shut-down, a sleep and a power cut do
/// and what to do (round 3: a sleep may finish the release only on waking).
pub(crate) fn kept_line(a: &Active) -> String {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_millis() as u64);
    let until = a.kept_until_unix_ms.unwrap_or(now);
    let mut line = if a.taken_by_start {
        format!(
            "{} held for the Start under way: it goes into the stack without its settle",
            a.name
        )
    } else {
        format!(
            "{} held for the next stack until {} ({} min left): a Start before then begins without its settle; after that it is released",
            a.name,
            clock_at(until),
            until.saturating_sub(now).div_ceil(60_000)
        )
    };
    if a.on_desktop {
        line += &format!(
            ". A shut-down waits (up to its time limit) until it is given back; a sleep starts giving it back and, if Windows does not leave it the time, finishes when the PC wakes; a power cut leaves {} held until the PC starts again and Strehl or its receiver runs: press Release now and wait until it reads released before you switch off",
            a.name
        );
    }
    line
}

/// "Heating held for the calibration until 03:40 (52 min left)".
pub(crate) fn standing_line(a: &Active) -> String {
    if a.kept_until_unix_ms.is_some() {
        return kept_line(a);
    }
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_millis() as u64);
    let mut line = format!("{} held", a.name);
    if let Some(until) = a.until_unix_ms {
        line += &format!(
            " until {} ({} min left)",
            clock_at(until),
            until.saturating_sub(now).div_ceil(60_000)
        );
    }
    line += "; the next capture keeps it, and leaving Capture releases it";
    if let Some(settle) = a.settle_until_unix_ms.filter(|u| *u > now) {
        line += &format!("; settling for {} s more", (settle - now).div_ceil(1000));
    }
    line
}

/// Before Start: the `ask` holds' tick boxes, where caps fall and the
/// settle. Nothing with no holds.
pub(crate) fn plan_rows(
    ui: &mut Ui,
    s: &Snapshot,
    palette: &CapturePalette,
    out: &mut Vec<HoldIntent>,
) {
    let Some(view) = View::read(s) else {
        return;
    };
    let applies: Vec<&Entry> = view.entries.iter().filter(|e| e.enabled).collect();
    if applies.is_empty()
        && view.notices().is_empty()
        && view.standing().next().is_none()
        && view.lost_names().is_empty()
    {
        return;
    }
    let local = Local::default();
    let offered = |intent: &HoldIntent| refusal(s, &view, &local, intent).is_none();
    ui.add_space(6.0);
    style::text(ui, "Holds", 13.0, palette.ink);
    notice_rows(ui, &view, palette);
    lost_rows(ui, &view, palette, &offered, out);
    // Lane session-hold: kept after the stack for the next Start, until
    // when, and a release now for each.
    for a in view.kept() {
        wrapped(ui, &kept_line(a), 12.0, palette.ink2);
        let release = HoldIntent::ReleaseNow(a.name.clone());
        ui.horizontal(|ui| {
            ui.set_min_height(24.0);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if style::button(
                    ui,
                    "Release now",
                    ButtonKind::Plain,
                    20.0,
                    offered(&release),
                    palette,
                )
                .on_hover_text("Put it back now; the next Start holds it afresh, after its settle")
                .clicked()
                {
                    out.push(release.clone());
                }
            });
        });
    }
    // Lane c8b (step 8): held since the calibration, kept through its
    // review; the time left, and a release now.
    let standing: Vec<&Active> = view.stood().collect();
    for a in &standing {
        wrapped(ui, &standing_line(a), 12.0, palette.ink2);
    }
    if !standing.is_empty() {
        ui.horizontal(|ui| {
            ui.set_min_height(24.0);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if style::button(
                    ui,
                    "Release now",
                    ButtonKind::Plain,
                    20.0,
                    offered(&HoldIntent::ReleaseStanding),
                    palette,
                )
                .on_hover_text("Put them back now; Start applies them again")
                .clicked()
                {
                    out.push(HoldIntent::ReleaseStanding);
                }
            });
        });
    }
    for e in view.asks() {
        let ticked = view.confirmed.contains(&e.name);
        let line = e
            .line
            .clone()
            .unwrap_or_else(|| format!("{} held?", e.name));
        let note = (!ticked && e.on_fail != "continue").then_some("tick before Start");
        let tick = HoldIntent::Tick(e.name.clone(), !ticked);
        if style::option(ui, ticked, &line, note, offered(&tick), palette) {
            out.push(tick);
        }
    }
    let others: Vec<&str> = applies
        .iter()
        .filter(|e| e.route != "ask")
        .map(|e| e.name.as_str())
        .collect();
    if !others.is_empty() {
        let mut line = format!("{} held for the capture", others.join(", "));
        if view.settle_s > 0 {
            line += &format!("; first exposure after {} s", view.settle_s);
        } else if view.kept().next().is_some() {
            // Lane session-hold: taken over from the stack before.
            let kept: Vec<&str> = view.kept().map(|a| a.name.as_str()).collect();
            line += &format!(
                "; {} kept from the stack before, so no settle",
                kept.join(", ")
            );
        }
        wrapped(ui, &line, 12.0, palette.ink2);
    }
    for cap in view.plan_cap_words(s) {
        wrapped(ui, &cap, 12.0, palette.warn);
    }
    for e in &applies {
        if e.route == "command"
            && e.on.as_deref() == Some("desktop")
            && e.desktop_connected != Some(true)
        {
            wrapped(
                ui,
                &format!(
                    "{}: this desktop does not define it, or is not connected to the host",
                    e.name
                ),
                12.0,
                palette.warn,
            );
        }
    }
}

/// During and after a capture: what is held and until when, Release now,
/// the standing alerts with Retry, and "You can put it back now".
pub(crate) fn flight_rows(
    ui: &mut Ui,
    s: &Snapshot,
    palette: &CapturePalette,
    out: &mut Vec<HoldIntent>,
) {
    let Some(view) = View::read(s) else {
        return;
    };
    if !view.shown() {
        return;
    }
    let local = Local::default();
    let offered = |intent: &HoldIntent| refusal(s, &view, &local, intent).is_none();
    let mut first = true;
    let mut gap = |ui: &mut Ui| {
        if first {
            ui.add_space(10.0);
            first = false;
        }
    };
    if !view.notices().is_empty() {
        gap(ui);
        notice_rows(ui, &view, palette);
    }
    if !view.lost_names().is_empty() {
        gap(ui);
        lost_rows(ui, &view, palette, &offered, out);
    }
    for a in view
        .active
        .iter()
        .filter(|a| !a.test && a.route != "ask" && !view.lost(&a.name))
    {
        gap(ui);
        // Lane cap-words: a hold its cap released says why, on lines of its
        // own (it has no button).
        let words = held_words(s, a);
        if words != held_line(a) {
            wrapped(ui, &words, 12.5, palette.ink);
            continue;
        }
        ui.horizontal(|ui| {
            ui.set_min_height(24.0);
            style::text(
                ui,
                &words,
                12.5,
                if a.state == "failing" { palette.warn } else { palette.ink },
            );
            let release = HoldIntent::ReleaseNow(a.name.clone());
            if a.state == "held" {
                // Lane session-hold: kept between stacks, no capture to mark.
                let hover = if a.kept_until_unix_ms.is_some() {
                    "Put it back now; the next Start holds it afresh, after its settle"
                } else {
                    "Put it back now; the capture carries on and its stack is marked from the next plane"
                };
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    if style::button(ui, "Release now", ButtonKind::Plain, 22.0, offered(&release), palette)
                        .on_hover_text(hover)
                        .clicked()
                    {
                        out.push(release);
                    }
                });
            }
        });
    }
    for (i, (name, message)) in view
        .alerts
        .iter()
        .enumerate()
        .filter(|(i, _)| view.alert_kinds.get(*i) != Some(&"unknown"))
    {
        gap(ui);
        // The message wraps on its own line; Retry under it, at the right.
        // Lane hold-state: a state unknown (its desktop lost) is dismissed,
        // not retried: there is nothing here to run again.
        let unknown = view.alert_kinds.get(i) == Some(&"info");
        wrapped(
            ui,
            message,
            12.5,
            if unknown { palette.warn } else { palette.bad },
        );
        ui.horizontal(|ui| {
            ui.set_min_height(26.0);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                let (label, intent, hover) = if unknown {
                    (
                        "Dismiss",
                        HoldIntent::Dismiss(name.clone()),
                        "You have checked it by hand",
                    )
                } else {
                    (
                        "Retry",
                        HoldIntent::Retry(name.clone()),
                        "Run its release again now",
                    )
                };
                if style::button(
                    ui,
                    label,
                    ButtonKind::Plain,
                    22.0,
                    offered(&intent),
                    palette,
                )
                .on_hover_text(hover)
                .clicked()
                {
                    out.push(intent);
                }
            });
        });
    }
    for name in &view.reminders {
        gap(ui);
        ui.horizontal(|ui| {
            ui.set_min_height(24.0);
            style::text(
                ui,
                &format!("{name}: you can put it back now"),
                12.5,
                palette.ink,
            );
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                let dismiss = HoldIntent::Dismiss(name.clone());
                if style::button(
                    ui,
                    "Done",
                    ButtonKind::Quiet,
                    22.0,
                    offered(&dismiss),
                    palette,
                )
                .clicked()
                {
                    out.push(dismiss);
                }
            });
        });
    }
}

/// The Schedule dialog's lines: holds a scheduled stack cannot rely on.
pub(crate) fn schedule_warnings(s: &Snapshot) -> Vec<String> {
    View::read(s).map_or_else(Vec::new, |v| v.schedule_warnings)
}

#[cfg(test)]
#[path = "capture-holds-tests.rs"]
mod tests;
