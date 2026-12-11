//! Rig settings in the Capture plan (owner feedback, 2026-11-21: "where do
//! I configure approach units, warmup time, etc.?"). The camera host's own
//! settings, in one place under the plan's Rig step: approach, settle,
//! exposure timeout, light warm-up, manage power and error correction, each
//! with what it does and its default.
//!
//! Values are the host's current ones (its plan and power state); a typed
//! value is checked against the host's own rules before anything is sent
//! (`Plan::validate`, `Schedule::set_warmup`'s 0-300 s), and sent through
//! the plan's intents as the host's `settings`, `set_warmup`, `power_plan`
//! and `error_correction` commands.
use eframe::egui::{self, Align2, Rect, Sense, Stroke, Ui};
use strehl_capture::model::Plan;
use strehl_capture::program::{ProgramSettings, WarmUpMode, WarmUpRule};

use crate::capture_client::host::minutes_words;

use super::plan::PlanIntent;
use super::style::{self, ButtonKind, CapturePalette};
use crate::capture_client::Snapshot;

/// A numeric rig setting.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Key {
    Approach,
    Settle,
    Timeout,
    Warmup,
    /// Error correction's retakes of one plane (h-retake).
    MaxRetakes,
}

/// Its range, default, unit, the values the steppers walk and its line.
pub(crate) struct Spec {
    pub key: Key,
    pub label: &'static str,
    pub unit: &'static str,
    pub min: u32,
    pub max: u32,
    pub default: u32,
    pub ladder: &'static [u32],
    pub help: &'static str,
}

/// The host's ranges: `Plan::validate` (approach 1-4096 units, settle
/// 100-30000 ms, exposure timeout 5-3600 s) and the light warm-up 0-300 s
/// (`Schedule::set_warmup`); defaults from `Plan::default` and the power
/// configuration's `default_warmup` (5 s).
pub(crate) const SPECS: [Spec; 5] = [
    Spec {
        key: Key::Approach,
        label: "Approach",
        unit: "units",
        min: 1,
        max: 4096,
        default: 128,
        ladder: &[16, 32, 64, 128, 256, 512, 1024, 2048, 4096],
        help: "Before the first plane (and a retake) the lens backs off this far and comes forward, so every plane is reached from the same side.",
    },
    Spec {
        key: Key::Settle,
        label: "Settle",
        unit: "ms",
        min: 100,
        max: 30000,
        default: 500,
        ladder: &[
            100, 250, 500, 750, 1000, 1500, 2000, 3000, 5000, 10000, 30000,
        ],
        help: "Wait after each focus move. Up to 500 ms is free: the lens moves while the last RAW is fetched. The plane after the approach always waits at least 2 s.",
    },
    Spec {
        key: Key::Timeout,
        label: "Exposure timeout",
        unit: "s",
        min: 5,
        max: 3600,
        default: 120,
        ladder: &[5, 10, 30, 60, 120, 300, 600, 1200, 3600],
        help: "How long the camera may take to deliver one exposure before the capture stops with a fault.",
    },
    Spec {
        key: Key::Warmup,
        label: "Light warm-up",
        unit: "s",
        min: 0,
        max: 300,
        default: 5,
        ladder: &[0, 5, 10, 15, 30, 60, 90, 120, 180, 300],
        help: "With Manage power, the light is on this long before the first plane. It dimmed 9 % over its first minute (measured).",
    },
    // The host's 0-5 (`strehl_capture::worker::MAX_RETAKES_LIMIT`, where the
    // range is argued); 2 as before it could be set.
    Spec {
        key: Key::MaxRetakes,
        label: "Retakes a plane",
        unit: "retakes",
        min: 0,
        max: strehl_capture::worker::MAX_RETAKES_LIMIT as u32,
        default: strehl_capture::worker::MAX_RETAKES as u32,
        ladder: &[0, 1, 2, 3, 4, 5],
        help: "With error correction, a failed plane is taken again up to this often; a later try passed about half the time (measured). 0 checks every plane and retakes none. Retake on a plane takes it again by hand.",
    },
];

pub(crate) fn spec(key: Key) -> &'static Spec {
    SPECS
        .iter()
        .find(|s| s.key == key)
        .expect("every key has a spec")
}

/// The next value of the ladder above (`up`) or below `value`, clamped.
pub(crate) fn step_value(spec: &Spec, value: u32, up: bool) -> u32 {
    let next = if up {
        spec.ladder.iter().copied().find(|&v| v > value)
    } else {
        spec.ladder.iter().rev().copied().find(|&v| v < value)
    };
    next.unwrap_or(if up { spec.max } else { spec.min })
        .clamp(spec.min, spec.max)
}

/// A typed value checked by the host's rules: digits (a unit after them
/// is allowed), the range, and for the approach the lens limit before the
/// marked start (`Plan::prestart`).
pub(crate) fn validate(key: Key, text: &str, plan: Option<&Plan>) -> Result<u32, String> {
    let spec = spec(key);
    let digits: String = text
        .trim()
        .chars()
        .take_while(char::is_ascii_digit)
        .collect();
    let rest = text.trim()[digits.len()..].trim();
    if digits.is_empty() || !(rest.is_empty() || spec.unit.starts_with(rest)) {
        return Err(format!("Type a whole number of {}", spec.unit));
    }
    let value: u32 = digits.parse().map_err(|_| {
        format!(
            "{} must be {}-{} {}",
            spec.label, spec.min, spec.max, spec.unit
        )
    })?;
    if !(spec.min..=spec.max).contains(&value) {
        return Err(format!(
            "{} must be {}-{} {}",
            spec.label, spec.min, spec.max, spec.unit
        ));
    }
    if key == Key::Approach
        && let Some(plan) = plan
    {
        let probe = Plan {
            approach: value as u16,
            ..plan.clone()
        };
        if probe.prestart().is_err() {
            return Err("The start mark is too close to the lens limit for this approach".into());
        }
    }
    Ok(value)
}

/// The rig settings as the host holds them now.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct RigValues {
    pub approach: Option<u32>,
    pub settle: Option<u32>,
    pub timeout: Option<u32>,
    /// `None` without studio outlets.
    pub warmup: Option<u32>,
    pub manage_power: Option<bool>,
    pub error_correction: Option<bool>,
    /// Error correction's retakes of a plane; `None` from a host that does
    /// not take the setting (it retakes twice).
    pub max_retakes: Option<u32>,
    /// Plan settings may be sent (a ready camera, nothing running).
    pub plan_editable: bool,
    /// Between sequences: power, warm-up and error correction may change.
    pub between: bool,
    /// Each plane is checked as it arrives (error correction needs it).
    pub checking: bool,
    /// C1: the camera's warm-up rule; `None` from a host without one.
    pub warm_up: Option<WarmUpRule>,
    /// C1, V3: sentinel planes; `None` from a host without them.
    pub sentinels: Option<bool>,
    /// What sentinels add to the marked plan: groups and seconds.
    pub sentinel_cost: Option<(u64, Option<f64>)>,
    /// The host stores RAWs on the camera's card (no sentinels there).
    pub card_storage: bool,
    /// V5, this desktop's setting: positions follow the aperture, and its
    /// line; `None` where the host cannot set the aperture.
    pub focus_offsets: Option<(bool, String)>,
    /// Frontier C5, this desktop's lamp settings; `None` hides them.
    pub lamp: Option<super::lamp::LampSetting>,
    /// The marked plan's planes and highlight groups, seconds (without the
    /// light's warm-up): the warm-up's walk during the stack is read over it.
    pub plan_seconds: Option<f64>,
}

impl RigValues {
    pub fn read(s: &Snapshot, settle_ms: u32, checking: bool) -> Self {
        let host = &s.host;
        let plan = host.plan.as_ref();
        let power = host.power.as_ref();
        let between = s.fresh() && !s.pending && !host.phase.active();
        Self {
            approach: plan.map(|p| u32::from(p.approach)),
            settle: plan.map(|_| settle_ms),
            timeout: plan.map(|p| p.capture_timeout_s),
            warmup: power.and_then(|p| p.warmup_seconds).map(|w| w as u32),
            manage_power: power.map(|p| p.manage_stack),
            error_correction: host.error_correction,
            max_retakes: host.capabilities.max_retakes.then(|| host.max_retakes()),
            plan_editable: s.fresh() && host.editable && !s.pending && plan.is_some(),
            between,
            checking,
            warm_up: host
                .capabilities
                .camera_warm_up
                .then(|| program_settings(s).map(|p| p.warm_up.clone()))
                .flatten(),
            sentinels: host
                .capabilities
                .sentinels
                .then(|| program_settings(s).map(|p| p.sentinels.enabled))
                .flatten(),
            sentinel_cost: host
                .program
                .as_ref()
                .and_then(|p| Some((p.sentinel_groups?, p.sentinel_seconds))),
            card_storage: host.storage.mode.as_deref() == Some("camera-sd"),
            focus_offsets: None,
            lamp: None,
            plan_seconds: host
                .planned
                .filter(|_| host.bounds_set())
                .and_then(|n| super::plan::stack_seconds(s, n as usize, settle_ms))
                .map(|t| t - super::plan::managed_warmup(s) as f64),
        }
    }
    pub fn value(&self, key: Key) -> Option<u32> {
        match key {
            Key::Approach => self.approach,
            Key::Settle => self.settle,
            Key::Timeout => self.timeout,
            Key::Warmup => self.warmup,
            Key::MaxRetakes => self.max_retakes,
        }
    }
    fn editable(&self, key: Key) -> bool {
        match key {
            Key::Warmup => self.between && self.warmup.is_some(),
            Key::MaxRetakes => self.between && self.max_retakes.is_some(),
            _ => self.plan_editable,
        }
    }
}

/// The host's program settings (C1), when it reports them.
fn program_settings(s: &Snapshot) -> Option<&ProgramSettings> {
    s.host.program.as_ref()?.settings.as_ref()
}

/// The warm-up slider's drifts, px a minute: its right end (the longest
/// wait) and its left (the shortest). The host takes 0.01 to 5.
pub(crate) const DRIFT_RANGE: (f64, f64) = (0.05, 1.0);
/// The by-hand slider's minutes on, left to right. The host takes 0 to 60.
pub(crate) const MINUTES_RANGE: (f64, f64) = (1.0, 45.0);

/// Where `rule`'s value sits on its slider, 0 (the shortest wait) to 1.
/// The drift is on a log scale: under the law that is linear in the wait
/// (`t = tau ln(rate0 / rate)`), so the slider reads as time either way.
pub(crate) fn slider_fraction(rule: &WarmUpRule) -> f32 {
    let f = match rule.mode {
        WarmUpMode::Rate => {
            let (lo, hi) = (DRIFT_RANGE.0.ln(), DRIFT_RANGE.1.ln());
            (hi - rule.max_rate_px_min.max(1e-6).ln()) / (hi - lo)
        }
        WarmUpMode::Minutes => {
            (rule.minutes - MINUTES_RANGE.0) / (MINUTES_RANGE.1 - MINUTES_RANGE.0)
        }
        WarmUpMode::Off => 0.0,
    };
    f.clamp(0.0, 1.0) as f32
}

/// `rule` with its value at slider fraction `f`: the drift to two
/// significant figures (0.2, 0.13, 0.051), the minutes to the half minute,
/// so the host's words ("drift under 0.13 px/min") stay short.
pub(crate) fn rule_at(rule: &WarmUpRule, f: f32) -> WarmUpRule {
    let f = f64::from(f.clamp(0.0, 1.0));
    let mut rule = rule.clone();
    match rule.mode {
        WarmUpMode::Rate => {
            let (lo, hi) = (DRIFT_RANGE.0.ln(), DRIFT_RANGE.1.ln());
            rule.max_rate_px_min =
                round_figures((hi - f * (hi - lo)).exp()).clamp(DRIFT_RANGE.0, DRIFT_RANGE.1);
        }
        WarmUpMode::Minutes => {
            let m = MINUTES_RANGE.0 + f * (MINUTES_RANGE.1 - MINUTES_RANGE.0);
            rule.minutes = ((m * 2.0).round() / 2.0).clamp(MINUTES_RANGE.0, MINUTES_RANGE.1);
        }
        WarmUpMode::Off => {}
    }
    rule
}

/// `x` to two significant figures.
fn round_figures(x: f64) -> f64 {
    if !(x.is_finite() && x > 0.0) {
        return x;
    }
    let scale = 10f64.powi(1 - x.log10().floor() as i32);
    (x * scale).round() / scale
}

/// What a warm-up rule costs and buys from a camera switched on cold, by
/// the rule's law (owner, 2026-12-07: "configurable with the tradeoff
/// (information) shown about the effect").
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct WarmUpEffect {
    /// Minutes from switch-on to the first plane (the rule's wait, capped).
    pub wait_min: f64,
    /// The rule's longest wait cut it short.
    pub capped: bool,
    /// The law's drift when the first plane is taken, px a minute.
    pub rate_px_min: f64,
    /// The walk still to come after the first plane, px.
    pub to_come_px: f64,
    /// Of that, the walk during a stack of the plan's length, px, and the
    /// length in seconds.
    pub during: Option<(f64, f64)>,
}

/// The effect of `rule`; `None` when it is off. `plan_seconds` is the
/// marked plan's time, when known.
pub(crate) fn warm_up_effect(rule: &WarmUpRule, plan_seconds: Option<f64>) -> Option<WarmUpEffect> {
    let required = rule.required_age()?.as_secs_f64() / 60.0;
    let wait_min = required.min(rule.max_wait_min);
    let law = &rule.law;
    let to_come_px = law.amplitude_px.abs() * (-wait_min / law.tau_min).exp();
    Some(WarmUpEffect {
        wait_min,
        capped: required > rule.max_wait_min + 1e-9,
        rate_px_min: law.rate(std::time::Duration::from_secs_f64(wait_min * 60.0)),
        to_come_px,
        during: plan_seconds
            .filter(|s| *s > 0.0)
            .map(|s| (to_come_px * (1.0 - (-(s / 60.0) / law.tau_min).exp()), s)),
    })
}

/// The effect's note under the slider's readout: the clock it reads, the
/// plan's share of the walk to come, and the cap when it binds.
pub(crate) fn warm_up_effect_note(e: &WarmUpEffect, rule: &WarmUpRule) -> String {
    let mut text = "From switch-on".to_owned();
    if let Some((px, seconds)) = e.during {
        text += &format!(
            "; {px:.1} px of the walk during this plan ({})",
            style::minutes(seconds)
        );
    }
    text += ".";
    if e.capped {
        text += &format!(
            " The longest wait, {}, stops it short of the setting.",
            minutes_words(rule.max_wait_min * 60.0)
        );
    }
    text
}

/// The warm-up rule's line: what it waits for and its longest wait, with
/// the law it reads.
pub(crate) fn warm_up_help(rule: &WarmUpRule) -> String {
    let law = &rule.law;
    let law_words = format!(
        "The picture walks about {:.1} px as the camera warms after switch-on, a time constant of {:.1} min ({})",
        law.amplitude_px.abs(),
        law.tau_min,
        if *law == strehl_capture::program::WarmUpLaw::default() {
            "measured on the butterfly, 2026-12-07: a camera only on warms too, and walks 8 px of it in about 6 min; taking pictures adds the rest. The focus creeps on, about 13 units in 40 min, which no wait removes"
        } else if law.source.is_empty() {
            "the host's law"
        } else {
            law.source.as_str()
        }
    );
    match rule.mode {
        WarmUpMode::Off => format!(
            "{law_words}. Off: the first plane is taken whatever the camera's time on; the strip shows its predicted drift."
        ),
        WarmUpMode::Rate => format!(
            "{law_words}. Before the first plane the stack waits until the predicted drift is under the setting, at most {}; a camera already on that long waits nothing. Further right: a longer wait, less walk left for the alignment. Start now skips it.",
            minutes_words(rule.max_wait_min * 60.0),
        ),
        WarmUpMode::Minutes => format!(
            "{law_words}. By hand: the stack waits until the camera has been on the minutes set, at most {}, whatever the law predicts. Start now skips it.",
            minutes_words(rule.max_wait_min * 60.0),
        ),
    }
}

/// The sentinels' line, with what they add to the marked plan.
pub(crate) fn sentinel_help(v: &RigValues) -> String {
    let mut text = "The first and middle planes taken again halfway through, and the first, middle and last at the end, at the base exposure: they measure how far the picture moved during the stack. Five extra groups, about 50 s at a 5.7 s plane; stacks under six planes take none.".to_owned();
    if v.card_storage {
        text += " Only with RAWs saved to this PC.";
    } else if v.sentinels == Some(true)
        && let Some((groups, seconds)) = v.sentinel_cost
        && groups > 0
    {
        text += &match seconds {
            Some(s) => format!(" This plan: {groups} groups, about {}.", style::minutes(s)),
            None => format!(" This plan: {groups} groups."),
        };
    }
    text
}

/// The value as the summary line writes it.
fn shown(key: Key, value: u32) -> String {
    match key {
        Key::Settle if value >= 1000 && value.is_multiple_of(100) => {
            format!("{} s", value as f64 / 1000.0)
        }
        _ => format!("{value} {}", spec(key).unit),
    }
}

/// The Rig step's second line: the settings at a glance.
pub(crate) fn summary(v: &RigValues) -> String {
    let mut parts = Vec::new();
    if let Some(a) = v.approach {
        parts.push(format!("approach {a}"));
    }
    if let Some(s) = v.settle {
        parts.push(format!("settle {}", shown(Key::Settle, s)));
    }
    if let Some(w) = v.warmup {
        parts.push(format!("warm-up {w} s"));
    }
    if let Some(rule) = v.warm_up.as_ref().filter(|r| r.on()) {
        parts.push(format!("camera until {}", rule.target()));
    }
    if v.sentinels == Some(true) {
        parts.push("sentinels".into());
    }
    let mut text = parts.join(" · ");
    if let Some(first) = text.get(..1) {
        text = first.to_uppercase() + &text[1..];
    }
    text
}

/// The intent that sends `value` for `key`.
pub(crate) fn intent(key: Key, value: u32) -> PlanIntent {
    match key {
        Key::Approach => PlanIntent::SetApproach(value as u16),
        Key::Settle => PlanIntent::SetSettle(value),
        Key::Timeout => PlanIntent::SetCaptureTimeout(value),
        Key::Warmup => PlanIntent::SetWarmup(value),
        Key::MaxRetakes => PlanIntent::SetMaxRetakes(value.min(u32::from(u8::MAX)) as u8),
    }
}

/// The editor's own state: the field being typed in and its last error.
#[derive(Default)]
pub(crate) struct RigEditor {
    typing: Option<(Key, String)>,
    error: Option<(Key, String)>,
    /// The warm-up slider's rule while it is dragged (sent on release).
    warm_drag: Option<WarmUpRule>,
    /// The warm-up rule last sent and when (`ui` time): the slider shows it
    /// until the host reports it, for at most [`SENT_HOLD_S`].
    warm_sent: Option<(WarmUpRule, f64)>,
}

/// How long the slider keeps a sent value the host has not reported yet.
const SENT_HOLD_S: f64 = 5.0;

impl RigEditor {
    /// Draws the settings (in the Rig step's column) and pushes what was
    /// chosen to `out`.
    pub fn show(
        &mut self,
        ui: &mut Ui,
        v: &RigValues,
        plan: Option<&Plan>,
        palette: &CapturePalette,
        out: &mut Vec<PlanIntent>,
    ) {
        ui.add_space(6.0);
        let left = ui.max_rect().left();
        let right = ui.max_rect().right();
        for spec in SPECS.iter().filter(|s| s.key != Key::MaxRetakes) {
            let top = ui.cursor().top();
            style::hairline(
                ui.painter(),
                egui::pos2(left, top + 0.5),
                egui::pos2(right, top + 0.5),
                palette.line,
            );
            ui.add_space(6.0);
            self.number_row(ui, spec, v, plan, palette, out);
            ui.add_space(6.0);
        }
        let switches = [
            (
                "Manage power",
                v.manage_power,
                v.between,
                "Light and camera on for a stack, off once its RAWs are saved.",
            ),
            (
                "Error correction",
                v.error_correction,
                v.between && (v.checking || v.error_correction == Some(true)),
                "Each plane waits for this PC's check; failed planes are retaken later, about 10 s each (measured). Needs Check each plane.",
            ),
        ];
        for (i, (label, value, enabled, help)) in switches.into_iter().enumerate() {
            let top = ui.cursor().top();
            style::hairline(
                ui.painter(),
                egui::pos2(left, top + 0.5),
                egui::pos2(right, top + 0.5),
                palette.line,
            );
            ui.add_space(6.0);
            ui.horizontal(|ui| {
                ui.set_min_height(22.0);
                style::text(ui, label, 12.5, palette.ink);
                ui.with_layout(
                    egui::Layout::right_to_left(egui::Align::Center),
                    |ui| match value {
                        Some(on) => {
                            if style::toggle(ui, on, enabled, palette).clicked() {
                                out.push(if i == 0 {
                                    PlanIntent::SetPowerDown(!on)
                                } else {
                                    PlanIntent::SetRetake(!on)
                                });
                            }
                        }
                        None => {
                            style::text(ui, "not on this host", 12.0, palette.ink3);
                        }
                    },
                );
            });
            help_line(ui, help, palette);
            ui.add_space(6.0);
            // Error correction's own setting, under its switch (h-retake).
            if i == 1 {
                let top = ui.cursor().top();
                style::hairline(
                    ui.painter(),
                    egui::pos2(left, top + 0.5),
                    egui::pos2(right, top + 0.5),
                    palette.line,
                );
                ui.add_space(6.0);
                self.number_row(ui, spec(Key::MaxRetakes), v, plan, palette, out);
                ui.add_space(6.0);
            }
        }
        self.program_rows(ui, v, palette, out);
        let top = ui.cursor().top();
        style::hairline(
            ui.painter(),
            egui::pos2(left, top + 0.5),
            egui::pos2(right, top + 0.5),
            palette.line,
        );
        ui.add_space(8.0);
        ui.horizontal_wrapped(|ui| {
            ui.spacing_mut().item_spacing.x = 14.0;
            if style::link(ui, "Light and camera power", true, palette).clicked() {
                out.push(PlanIntent::OpenRig);
            }
            if style::link(ui, "Connection and storage", true, palette).clicked() {
                out.push(PlanIntent::OpenSettings);
            }
        });
    }

    #[allow(clippy::too_many_arguments)]
    fn number_row(
        &mut self,
        ui: &mut Ui,
        spec: &Spec,
        v: &RigValues,
        plan: Option<&Plan>,
        palette: &CapturePalette,
        out: &mut Vec<PlanIntent>,
    ) {
        let value = v.value(spec.key);
        let enabled = value.is_some() && v.editable(spec.key);
        ui.horizontal(|ui| {
            ui.set_min_height(24.0);
            style::text(ui, spec.label, 12.5, palette.ink);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                ui.spacing_mut().item_spacing.x = 2.0;
                let Some(value) = value else {
                    style::text(
                        ui,
                        if spec.key == Key::Warmup {
                            "no studio outlets"
                        } else if spec.key == Key::MaxRetakes {
                            "2, fixed on this host"
                        } else {
                            "—"
                        },
                        12.0,
                        palette.ink3,
                    );
                    return;
                };
                if stepper(ui, true, enabled && value < spec.max, palette)
                    .on_hover_text(format!("Up to {}", step_value(spec, value, true)))
                    .clicked()
                {
                    self.send(spec.key, step_value(spec, value, true), plan, out);
                }
                self.value_field(ui, spec, value, enabled, plan, palette, out);
                if stepper(ui, false, enabled && value > spec.min, palette)
                    .on_hover_text(format!("Down to {}", step_value(spec, value, false)))
                    .clicked()
                {
                    self.send(spec.key, step_value(spec, value, false), plan, out);
                }
            });
        });
        if let Some((key, error)) = &self.error
            && *key == spec.key
        {
            let mut job = style::job(error, 11.5, palette.warn, 0.0);
            job.wrap.max_width = ui.available_width();
            ui.label(job);
        }
        help_line(ui, &help(spec), palette);
    }

    /// The value, typed into on a click: Enter or leaving the field sends a
    /// valid value, Escape puts the host's back.
    #[allow(clippy::too_many_arguments)]
    fn value_field(
        &mut self,
        ui: &mut Ui,
        spec: &Spec,
        value: u32,
        enabled: bool,
        plan: Option<&Plan>,
        palette: &CapturePalette,
        out: &mut Vec<PlanIntent>,
    ) {
        let size = egui::vec2(82.0, 22.0);
        let id = ui.id().with(("rig-setting", spec.label));
        let typing = matches!(&self.typing, Some((k, _)) if *k == spec.key);
        if typing && enabled {
            let mut text = self
                .typing
                .as_ref()
                .map(|(_, t)| t.clone())
                .unwrap_or_default();
            let edit = egui::TextEdit::singleline(&mut text)
                .id(id)
                .desired_width(size.x)
                .min_size(size)
                .horizontal_align(egui::Align::Max)
                .vertical_align(egui::Align::Center)
                .font(egui::FontId::proportional(12.5))
                .text_color(palette.ink)
                .background_color(palette.bg)
                .margin(egui::Margin::symmetric(6, 2));
            let r = ui.add_sized(size, edit);
            ui.painter().rect_stroke(
                r.rect,
                0.0,
                Stroke::new(1.0_f32, palette.accent),
                egui::StrokeKind::Inside,
            );
            self.typing = Some((spec.key, text.clone()));
            if !r.has_focus() && !r.lost_focus() {
                r.request_focus();
            }
            let escape = ui.input(|i| i.key_pressed(egui::Key::Escape));
            if escape {
                self.typing = None;
                self.error = None;
            } else if r.lost_focus() {
                // Enter here applies the value; it is not the station's Start.
                super::plan::consume_enter(ui);
                self.typing = None;
                self.send_text(spec.key, &text, value, plan, out);
            }
            return;
        }
        let (rect, response) = ui.allocate_exact_size(
            size,
            if enabled {
                Sense::click()
            } else {
                Sense::hover()
            },
        );
        let p = ui.painter();
        p.rect_filled(rect, 0.0, palette.bg);
        p.rect_stroke(
            rect,
            0.0,
            Stroke::new(
                1.0_f32,
                if enabled && response.hovered() {
                    palette.ink3
                } else {
                    palette.line2
                },
            ),
            egui::StrokeKind::Inside,
        );
        style::paint_job(
            p,
            rect.right_center() - egui::vec2(6.0, 0.0),
            Align2::RIGHT_CENTER,
            style::job(
                &format!("{value} {}", spec.unit),
                12.5,
                if enabled { palette.ink } else { palette.ink3 },
                0.1,
            ),
        );
        let response = if enabled {
            response
                .on_hover_cursor(egui::CursorIcon::Text)
                .on_hover_text(format!("Type {}-{} {}", spec.min, spec.max, spec.unit))
        } else {
            response
        };
        if response.clicked() {
            self.typing = Some((spec.key, value.to_string()));
            self.error = None;
        }
    }

    fn send_text(
        &mut self,
        key: Key,
        text: &str,
        now: u32,
        plan: Option<&Plan>,
        out: &mut Vec<PlanIntent>,
    ) {
        match validate(key, text, plan) {
            Ok(value) if value == now => self.error = None,
            Ok(value) => self.send(key, value, plan, out),
            Err(e) => self.error = Some((key, e)),
        }
    }

    fn send(&mut self, key: Key, value: u32, plan: Option<&Plan>, out: &mut Vec<PlanIntent>) {
        match validate(key, &value.to_string(), plan) {
            Ok(value) => {
                self.error = None;
                out.push(intent(key, value));
            }
            Err(e) => self.error = Some((key, e)),
        }
    }
}

impl RigEditor {
    /// C1: the camera's warm-up (Off, a drift, or minutes by hand) on a
    /// slider with what it costs and buys, and the sentinel planes, where
    /// the host takes them; changed between sequences.
    fn program_rows(
        &mut self,
        ui: &mut Ui,
        v: &RigValues,
        palette: &CapturePalette,
        out: &mut Vec<PlanIntent>,
    ) {
        let left = ui.max_rect().left();
        let right = ui.max_rect().right();
        let rule_line = |ui: &mut Ui| {
            let top = ui.cursor().top();
            style::hairline(
                ui.painter(),
                egui::pos2(left, top + 0.5),
                egui::pos2(right, top + 0.5),
                palette.line,
            );
            ui.add_space(6.0);
        };
        if let Some(host_rule) = &v.warm_up {
            rule_line(ui);
            self.warm_up_rows(ui, v, host_rule, palette, out);
            ui.add_space(6.0);
        } else {
            self.warm_drag = None;
            self.warm_sent = None;
        }
        if let Some(on) = v.sentinels {
            rule_line(ui);
            ui.horizontal(|ui| {
                ui.set_min_height(22.0);
                style::text(ui, "Sentinel planes", 12.5, palette.ink);
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    if style::toggle(ui, on, v.between, palette).clicked() {
                        out.push(PlanIntent::SetSentinels(!on));
                    }
                });
            });
            help_line(ui, &sentinel_help(v), palette);
            ui.add_space(6.0);
        }
        if let Some((on, help)) = &v.focus_offsets {
            rule_line(ui);
            ui.horizontal(|ui| {
                ui.set_min_height(22.0);
                style::text(ui, "Focus follows the aperture", 12.5, palette.ink);
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    // This desktop's setting: it may change at any time.
                    if style::toggle(ui, *on, true, palette).clicked() {
                        out.push(PlanIntent::SetFocusOffsets(!on));
                    }
                });
            });
            help_line(ui, help, palette);
            ui.add_space(6.0);
        }
        if let Some(lamp) = &v.lamp {
            rule_line(ui);
            lamp_rows(ui, lamp, palette, out);
        }
    }

    /// The camera warm-up's rows: the mode, the slider (owner, 2026-12-07:
    /// "continuous slider preferred"), and what the setting costs and buys,
    /// read live from the host's law as the slider moves.
    fn warm_up_rows(
        &mut self,
        ui: &mut Ui,
        v: &RigValues,
        host_rule: &WarmUpRule,
        palette: &CapturePalette,
        out: &mut Vec<PlanIntent>,
    ) {
        let now = ui.input(|i| i.time);
        // A sent rule shows until the host reports it (or for a moment).
        if self
            .warm_sent
            .as_ref()
            .is_some_and(|(r, at)| r == host_rule || now - at > SENT_HOLD_S)
        {
            self.warm_sent = None;
        }
        if !v.between {
            self.warm_drag = None;
        }
        let rule = self
            .warm_drag
            .clone()
            .or_else(|| self.warm_sent.as_ref().map(|(r, _)| r.clone()))
            .unwrap_or_else(|| host_rule.clone());
        let mut send = None;
        ui.horizontal(|ui| {
            ui.set_min_height(22.0);
            style::text(ui, "Camera warm-up", 12.5, palette.ink);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                ui.spacing_mut().item_spacing.x = 2.0;
                // Right to left: the last choice first.
                for (mode, label) in [
                    (WarmUpMode::Minutes, "By hand"),
                    (WarmUpMode::Rate, "Drift"),
                    (WarmUpMode::Off, "Off"),
                ] {
                    let on = rule.mode == mode;
                    if style::button(
                        ui,
                        label,
                        if on {
                            ButtonKind::On
                        } else {
                            ButtonKind::Quiet
                        },
                        22.0,
                        v.between && !on,
                        palette,
                    )
                    .clicked()
                    {
                        send = Some(WarmUpRule {
                            mode,
                            ..rule.clone()
                        });
                    }
                }
            });
        });
        if rule.mode != WarmUpMode::Off {
            ui.add_space(4.0);
            ui.horizontal(|ui| {
                ui.set_min_height(20.0);
                style::text(
                    ui,
                    if rule.mode == WarmUpMode::Rate {
                        "Until drift under"
                    } else {
                        "Until the camera is on"
                    },
                    12.5,
                    palette.ink2,
                );
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    style::text(
                        ui,
                        &setting_words(&rule),
                        12.5,
                        if !v.between {
                            palette.ink3
                        } else if self.warm_drag.is_some() {
                            palette.accent
                        } else {
                            palette.ink
                        },
                    );
                });
            });
            let slid = warm_slider(ui, &rule, v.between, palette);
            if let Some(f) = slid.fraction {
                let next = rule_at(&rule, f);
                if slid.dragging {
                    self.warm_drag = Some(next);
                } else if next != rule {
                    send = Some(next);
                }
            }
            if slid.released
                && let Some(next) = self.warm_drag.take()
                && next != *host_rule
            {
                send = Some(next);
            }
            if let Some(effect) = warm_up_effect(&rule, v.plan_seconds) {
                ui.add_space(6.0);
                effect_readout(ui, &effect, v.between, palette);
                let note = warm_up_effect_note(&effect, &rule);
                if !note.is_empty() {
                    ui.add_space(3.0);
                    let mut job = style::job(
                        &super::guide::unbreak(&note),
                        11.5,
                        if effect.capped {
                            palette.warn
                        } else {
                            palette.ink2
                        },
                        0.0,
                    );
                    job.wrap.max_width = ui.available_width();
                    ui.label(job);
                }
            }
            ui.add_space(4.0);
        }
        help_line(ui, &warm_up_help(&rule), palette);
        if let Some(next) = send {
            self.warm_sent = Some((next.clone(), now));
            out.push(PlanIntent::SetCameraWarmUp(next));
        }
    }
}

/// The warm-up's setting as the slider's header says it: "0.2 px/min",
/// "15 min".
pub(crate) fn setting_words(rule: &WarmUpRule) -> String {
    match rule.mode {
        WarmUpMode::Rate => format!("{} px/min", rule.max_rate_px_min),
        WarmUpMode::Minutes => format!("{} min", rule.minutes),
        WarmUpMode::Off => "off".into(),
    }
}

/// What the warm-up slider did this frame.
#[derive(Default)]
struct Slid {
    /// The fraction pointed at (a click, or a drag under way).
    fraction: Option<f32>,
    dragging: bool,
    released: bool,
}

/// The warm-up's slider: a hairline track in minutes from switch-on, the
/// wait as an accent run from the left, a tick at the default, the part
/// past the longest wait dimmed, minute marks under it, a thin square
/// handle. Click or drag sets; a double click puts the default back.
fn warm_slider(ui: &mut Ui, rule: &WarmUpRule, enabled: bool, palette: &CapturePalette) -> Slid {
    let width = ui.available_width();
    let (rect, response) = ui.allocate_exact_size(
        egui::vec2(width, 30.0),
        if enabled {
            Sense::click_and_drag()
        } else {
            Sense::hover()
        },
    );
    if enabled {
        // The smoothness harness's scrub drags along it (U63).
        crate::frame_trace::mark_target(ui.ctx(), crate::frame_trace::Target::Scrub, rect);
    }
    // Inset so the handle and the end labels stay inside the column.
    let track = Rect::from_min_max(
        egui::pos2(rect.left() + 6.0, rect.top()),
        egui::pos2(rect.right() - 6.0, rect.top() + 14.0),
    );
    let x_of = |f: f32| track.left() + f.clamp(0.0, 1.0) * track.width();
    let mid = track.center().y;
    let p = ui.painter();
    let law = &rule.law;
    // The longest wait on the slider's scale.
    let cap = slider_fraction(&match rule.mode {
        WarmUpMode::Rate => WarmUpRule {
            max_rate_px_min: law.rate(std::time::Duration::from_secs_f64(rule.max_wait_min * 60.0)),
            ..rule.clone()
        },
        _ => WarmUpRule {
            minutes: rule.max_wait_min,
            ..rule.clone()
        },
    });
    let value = slider_fraction(rule);
    let cx = x_of(cap);
    style::hairline(
        p,
        egui::pos2(track.left(), mid),
        egui::pos2(cx, mid),
        palette.line2,
    );
    if cx < track.right() {
        // Past the longest wait: dashed, it is not waited for from cold.
        let mut x = cx;
        while x < track.right() {
            let end = (x + 3.0).min(track.right());
            style::hairline(p, egui::pos2(x, mid), egui::pos2(end, mid), palette.line2);
            x += 6.0;
        }
    }
    let default = slider_fraction(&WarmUpRule {
        mode: rule.mode,
        ..WarmUpRule::default()
    });
    let dx = x_of(default);
    style::hairline(
        p,
        egui::pos2(dx, track.top() + 2.0),
        egui::pos2(dx, track.top() + 5.0),
        palette.ink3,
    );
    let vx = x_of(value);
    let ink = if enabled {
        palette.accent
    } else {
        palette.ink3
    };
    p.rect_filled(
        Rect::from_min_max(
            egui::pos2(track.left(), mid - 1.0),
            egui::pos2(vx, mid + 1.0),
        ),
        0.0,
        ink.gamma_multiply(0.7),
    );
    // Minute marks under the track, the last with its unit.
    let marks: Vec<(f32, u32)> = match rule.mode {
        WarmUpMode::Rate => [5u32, 10, 15, 20, 25]
            .into_iter()
            .map(|m| {
                let rate = law.rate(std::time::Duration::from_secs(u64::from(m) * 60));
                (
                    slider_fraction(&WarmUpRule {
                        max_rate_px_min: rate,
                        ..rule.clone()
                    }),
                    m,
                )
            })
            .collect(),
        _ => [10u32, 20, 30, 40]
            .into_iter()
            .map(|m| {
                (
                    slider_fraction(&WarmUpRule {
                        minutes: f64::from(m),
                        ..rule.clone()
                    }),
                    m,
                )
            })
            .collect(),
    };
    let inside: Vec<(f32, u32)> = marks
        .into_iter()
        .filter(|(f, _)| *f > 0.03 && *f < 0.97)
        .collect();
    for (i, &(f, m)) in inside.iter().enumerate() {
        let x = x_of(f);
        style::hairline(
            p,
            egui::pos2(x, mid + 3.0),
            egui::pos2(x, mid + 6.0),
            palette.line2,
        );
        let label = if i + 1 == inside.len() {
            format!("{m} min")
        } else {
            m.to_string()
        };
        let anchor = if i + 1 == inside.len() && x + 24.0 > rect.right() {
            Align2::RIGHT_TOP
        } else {
            Align2::CENTER_TOP
        };
        style::paint_job(
            p,
            egui::pos2(x, track.bottom() + 2.0),
            anchor,
            style::job(&label, 10.0, palette.ink3, 0.0),
        );
    }
    // The handle.
    p.rect_filled(
        Rect::from_min_max(
            egui::pos2(vx - 1.0, track.top()),
            egui::pos2(vx + 1.0, track.bottom()),
        ),
        0.0,
        if enabled { palette.ink } else { palette.ink3 },
    );
    let response = if enabled {
        response
            .on_hover_cursor(egui::CursorIcon::ResizeHorizontal)
            .on_hover_text("Drag to set; double-click for the default")
    } else {
        response
    };
    let mut slid = Slid {
        dragging: response.dragged(),
        released: response.drag_stopped(),
        ..Default::default()
    };
    if response.double_clicked() {
        slid.fraction = Some(default);
        slid.dragging = false;
    } else if (response.dragged() || response.clicked())
        && let Some(pointer) = response.interact_pointer_pos()
    {
        slid.fraction = Some(((pointer.x - track.left()) / track.width().max(1.0)).clamp(0.0, 1.0));
    }
    slid
}

/// The trade-off under the slider in three cells: the wait from switch-on,
/// the drift when the first plane is taken, and the walk still to come.
fn effect_readout(ui: &mut Ui, e: &WarmUpEffect, enabled: bool, palette: &CapturePalette) {
    let width = ui.available_width();
    let (rect, _) = ui.allocate_exact_size(egui::vec2(width, 32.0), Sense::hover());
    let p = ui.painter();
    let ink = if enabled { palette.ink } else { palette.ink3 };
    let cells = [
        ("Wait", format!("{:.1} min", e.wait_min)),
        ("Drift then", format!("{:.2} px/min", e.rate_px_min)),
        ("Walk to come", format!("{:.1} px", e.to_come_px)),
    ];
    // Shares of the column: the drift's figures are the widest.
    let shares = [0.3, 0.37, 0.33];
    let mut x = rect.left();
    for ((head, value), share) in cells.iter().zip(shares) {
        style::paint_job(
            p,
            egui::pos2(x, rect.top()),
            Align2::LEFT_TOP,
            style::caps_job(head, 9.5, palette.ink3),
        );
        style::paint_figures(
            p,
            egui::pos2(x, rect.top() + 27.0),
            false,
            value,
            13.0,
            ink,
            0.1,
        );
        x += width * share;
    }
}

/// A square 22 px button with a drawn plus or minus (the UI face draws
/// U+2212 on the baseline).
pub(crate) fn stepper(
    ui: &mut Ui,
    plus: bool,
    enabled: bool,
    palette: &CapturePalette,
) -> egui::Response {
    let r = style::button_sized(
        ui,
        "",
        ButtonKind::Plain,
        egui::vec2(22.0, 22.0),
        enabled,
        palette,
    );
    let c = r.rect.center();
    let color = if enabled {
        palette.ink
    } else {
        palette.ink3.gamma_multiply(0.6)
    };
    let stroke = Stroke::new(1.2_f32, color);
    ui.painter()
        .line_segment([c - egui::vec2(4.5, 0.0), c + egui::vec2(4.5, 0.0)], stroke);
    if plus {
        ui.painter()
            .line_segment([c - egui::vec2(0.0, 4.5), c + egui::vec2(0.0, 4.5)], stroke);
    }
    r
}

/// A setting's line with its default.
pub(crate) fn help(spec: &Spec) -> String {
    format!("{} Default {} {}.", spec.help, spec.default, spec.unit)
}

/// Frontier C5: the lamp check in each calibration, the rung rule and the
/// lamp's ripple frequency (this desktop's settings: they may change at
/// any time). The frequency is a choice of two, twice 50 or 60 Hz mains.
fn lamp_rows(
    ui: &mut Ui,
    lamp: &super::lamp::LampSetting,
    palette: &CapturePalette,
    out: &mut Vec<PlanIntent>,
) {
    let row = |ui: &mut Ui,
               label: &str,
               on: bool,
               out: &mut Vec<PlanIntent>,
               set: &dyn Fn(bool) -> super::lamp::LampSetting| {
        ui.horizontal(|ui| {
            ui.set_min_height(22.0);
            style::text(ui, label, 12.5, palette.ink);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if style::toggle(ui, on, true, palette).clicked() {
                    out.push(PlanIntent::SetLampSetting(set(!on)));
                }
            });
        });
    };
    row(
        ui,
        "Check the lamp in each calibration",
        lamp.check_in_calibration,
        out,
        &|on| super::lamp::LampSetting {
            check_in_calibration: on,
            ..lamp.clone()
        },
    );
    help_line(
        ui,
        "After each calibration, twenty identical frames where the lens stands (about 40 s): the lamp's level frame to frame, and a warning before a stack when it is not steady. Check lamp in the plan does the same at any time",
        palette,
    );
    ui.add_space(6.0);
    row(
        ui,
        "Short groups off the lamp's ripple",
        lamp.rung_rule,
        out,
        &|on| super::lamp::LampSetting {
            rung_rule: on,
            ..lamp.clone()
        },
    );
    ui.horizontal(|ui| {
        ui.set_min_height(22.0);
        style::text(ui, "Lamp ripple", 12.5, palette.ink);
        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
            ui.spacing_mut().item_spacing.x = 10.0;
            for hz in super::lamp::RIPPLES_HZ.iter().rev() {
                let chosen = (lamp.ripple_hz - hz).abs() < 0.5;
                let label = format!("{hz:.0} Hz");
                // The chosen one in ink, the other dimmer and clickable.
                let colour = if chosen { palette.ink } else { palette.ink3 };
                let r = ui.add(
                    egui::Label::new(style::job(&label, 12.5, colour, 0.0)).sense(Sense::click()),
                );
                let r = if chosen {
                    r
                } else {
                    r.on_hover_cursor(egui::CursorIcon::PointingHand)
                };
                if !chosen && r.clicked() {
                    out.push(PlanIntent::SetLampSetting(super::lamp::LampSetting {
                        ripple_hz: *hz,
                        ..lamp.clone()
                    }));
                }
            }
        });
    });
    help_line(ui, &lamp.rung_help(), palette);
    ui.add_space(6.0);
}

fn help_line(ui: &mut Ui, text: &str, palette: &CapturePalette) {
    let mut job = style::job(&super::guide::unbreak(text), 11.5, palette.ink3, 0.0);
    job.wrap.max_width = ui.available_width();
    ui.label(job);
}

#[cfg(test)]
#[path = "capture-rig-settings-tests.rs"]
mod tests;
