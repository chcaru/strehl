//! C8: holds on the desktop. Something the user names (in this house, the
//! heating), put into a quiet state before a capture and put back after it
//! by a route the user supplies. The list is defined in settings files on
//! the machines that run it, never here: the desktop shows it, ticks it,
//! orders it, tests it and releases it by name.
//!
//! Read leniently from the host's `holds` (display only; a host without
//! `capabilities.holds` shows nothing). With no hold configured nothing is
//! shown anywhere but the rig settings' own empty list (step 10).
use eframe::egui::{self, Ui};
use serde_json::Value;
use strehl_capture::session::Command;

use super::style::{self, ButtonKind, CapturePalette};
use crate::capture_client::Snapshot;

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
    pub reminders: Vec<String>,
    pub confirmed: Vec<String>,
    /// "Heating will be released after plane 212 of 300".
    pub caps: Vec<String>,
    pub settle_s: u64,
    pub schedule_warnings: Vec<String>,
    pub test: Option<Value>,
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
                })
            })
            .collect();
        let active = h["active"]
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
                })
            })
            .collect();
        let alerts = h["alerts"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|a| Some((text(&a["name"])?, text(&a["message"]).unwrap_or_default())))
            .collect();
        Some(Self {
            entries,
            error: text(&h["error"]),
            settings_file: text(&h["settings_file"]),
            active,
            alerts,
            reminders: strings(&h["reminders"]),
            confirmed: strings(&h["confirmed"]),
            caps: h["plan"]["caps"]
                .as_array()
                .into_iter()
                .flatten()
                .filter_map(|c| text(&c["message"]))
                .collect(),
            settle_s: h["plan"]["settle_s"].as_u64().unwrap_or(0),
            schedule_warnings: strings(&h["schedule_warnings"]),
            test: h["test"].as_object().map(|_| h["test"].clone()),
        })
    }
    /// Anything to show outside the rig settings (step 10).
    pub fn shown(&self) -> bool {
        !self.entries.is_empty() || !self.alerts.is_empty() || !self.reminders.is_empty()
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

/// The words for a held hold while a capture runs: "Heating held until
/// 03:40".
pub(crate) fn held_line(a: &Active) -> String {
    match (a.state.as_str(), a.until_unix_ms) {
        ("held", Some(until)) => format!("{} held until {}", a.name, clock_at(until)),
        ("held", None) => format!("{} held", a.name),
        ("releasing", _) => format!("{}: releasing", a.name),
        ("released", _) => format!("{} released", a.name),
        ("failing", _) => format!("{}: release failed, retrying", a.name),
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

/// The rig settings' "Hold during capture" list: tick, order and test each
/// hold, and where they are defined. Empty by default.
pub(crate) fn rig_rows(
    ui: &mut Ui,
    s: &Snapshot,
    palette: &CapturePalette,
    out: &mut Vec<HoldIntent>,
) {
    let Some(view) = View::read(s) else {
        return;
    };
    let between = s.fresh() && !s.pending && !s.host.phase.active();
    rule(ui, palette);
    ui.horizontal(|ui| {
        ui.set_min_height(22.0);
        style::text(ui, "Hold during capture", 12.5, palette.ink);
    });
    if view.entries.is_empty() {
        wrapped(
            ui,
            "None. A hold is something that shakes the stand (a heating system, a fan, a pump), put into a quiet state before each capture and put back after it, by a command, an outlet or by hand.",
            11.5,
            palette.ink3,
        );
    }
    let last = view.entries.len();
    for (i, e) in view.entries.iter().enumerate() {
        ui.add_space(4.0);
        ui.horizontal(|ui| {
            ui.set_min_height(22.0);
            ui.spacing_mut().item_spacing.x = 8.0;
            if style::toggle(ui, e.enabled, between, palette)
                .on_hover_text(if e.enabled {
                    "Skip this hold for the next captures (it stays defined)"
                } else {
                    "Apply this hold before each capture"
                })
                .clicked()
            {
                out.push(HoldIntent::Enable(e.name.clone(), !e.enabled));
            }
            style::text(
                ui,
                &e.name,
                12.5,
                if e.enabled { palette.ink } else { palette.ink3 },
            );
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                ui.spacing_mut().item_spacing.x = 4.0;
                if e.route != "ask"
                    && style::button(ui, "Test", ButtonKind::Plain, 20.0, between, palette)
                        .on_hover_text("Apply it and release it now, to see both work")
                        .clicked()
                {
                    out.push(HoldIntent::Test(e.name.clone()));
                }
                if i > 0
                    && style::button(ui, "Earlier", ButtonKind::Quiet, 20.0, between, palette)
                        .on_hover_text("Applied in list order, released in reverse")
                        .clicked()
                {
                    out.push(HoldIntent::Earlier(e.name.clone()));
                }
                let _ = last;
            });
        });
        let mut words = route_words(e);
        if let Some(line) = &e.line {
            words = format!("\u{201c}{line}\u{201d} · {words}");
        }
        wrapped(ui, &words, 11.5, palette.ink3);
    }
    if let Some(test) = &view.test {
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
        "Holds are defined in a settings file on the machine that runs them, never over the network: ",
    );
    defined += &match &view.settings_file {
        Some(f) => format!("{f} on the capture host"),
        None => "the capture host's holds file".into(),
    };
    let desktop = &s.holds_desktop;
    if let Some(f) = desktop["settings_file"].as_str() {
        defined += &format!(", and {f} on this desktop for the commands it runs");
    }
    defined += ". A hold whose loss would matter should end by itself (a thermostat's own timed hold), with Strehl's release as the early exit. An outlet hold cuts power: not for anything that minds losing it.";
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
    if applies.is_empty() {
        return;
    }
    let between = s.fresh() && !s.pending && !s.host.phase.active();
    ui.add_space(6.0);
    style::text(ui, "Holds", 13.0, palette.ink);
    for e in view.asks() {
        let ticked = view.confirmed.contains(&e.name);
        let line = e
            .line
            .clone()
            .unwrap_or_else(|| format!("{} held?", e.name));
        let note = (!ticked && e.on_fail != "continue").then_some("tick before Start");
        if style::option(ui, ticked, &line, note, between, palette) {
            out.push(HoldIntent::Tick(e.name.clone(), !ticked));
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
        }
        wrapped(ui, &line, 12.0, palette.ink2);
    }
    for cap in &view.caps {
        wrapped(
            ui,
            &format!("{cap}: raise its cap or split the stack"),
            12.0,
            palette.warn,
        );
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
    let fresh = s.fresh() && !s.pending;
    let mut first = true;
    let mut gap = |ui: &mut Ui| {
        if first {
            ui.add_space(10.0);
            first = false;
        }
    };
    for a in view.active.iter().filter(|a| !a.test && a.route != "ask") {
        gap(ui);
        ui.horizontal(|ui| {
            ui.set_min_height(24.0);
            style::text(
                ui,
                &held_line(a),
                12.5,
                if a.state == "failing" { palette.warn } else { palette.ink },
            );
            if a.state == "held" {
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    if style::button(ui, "Release now", ButtonKind::Plain, 22.0, fresh, palette)
                        .on_hover_text("Put it back now; the capture carries on and its stack is marked from the next plane")
                        .clicked()
                    {
                        out.push(HoldIntent::ReleaseNow(a.name.clone()));
                    }
                });
            }
        });
    }
    for (name, message) in &view.alerts {
        gap(ui);
        // The message wraps on its own line; Retry under it, at the right.
        wrapped(ui, message, 12.5, palette.bad);
        ui.horizontal(|ui| {
            ui.set_min_height(26.0);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if style::button(ui, "Retry", ButtonKind::Plain, 22.0, fresh, palette)
                    .on_hover_text("Run its release again now")
                    .clicked()
                {
                    out.push(HoldIntent::Retry(name.clone()));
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
                if style::button(ui, "Done", ButtonKind::Quiet, 22.0, fresh, palette).clicked() {
                    out.push(HoldIntent::Dismiss(name.clone()));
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
