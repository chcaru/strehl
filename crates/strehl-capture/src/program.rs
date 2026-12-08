//! C1 (survey 2, `docs/proposals/2026-12-improvement-opportunities-2.md`
//! section 10.1): one capture program the host runs. A stack's plan (its
//! focus positions, with the highlight groups at the planes they apply to)
//! is translated into a list of entries, and the worker takes the entries
//! in order. The camera's warm-up (survey 3.1, V2/V15) and the sentinel
//! planes (V3) are entries of that list rather than special cases of the
//! capture loop; later instruments (dark frames, a stopped-down sweep, an
//! aperture with its focus offset) are further entries.
//!
//! An existing plan with both options off translates to exactly its planes:
//! the program is the plan, entry for entry (tested below, and the worker's
//! existing tests run through it unchanged).
use crate::model::Highlight;
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::time::Duration;

/// The clock a warm-up law counts in.
#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum WarmClock {
    /// Time since the camera was switched on: with live view running it
    /// warms whether or not it is taking pictures.
    #[default]
    PowerOn,
}

/// How the picture walks while the camera warms: `amplitude_px *
/// exp(-t / tau_min)` px from where it settles, `t` in minutes on `clock`.
/// Its rate is `amplitude_px / tau_min * exp(-t / tau_min)` px a minute.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct WarmUpLaw {
    pub amplitude_px: f64,
    pub tau_min: f64,
    #[serde(default)]
    pub clock: WarmClock,
    /// Where the numbers come from.
    #[serde(default)]
    pub source: String,
}

impl Default for WarmUpLaw {
    /// The rig lane, night of 2026-12-07 (MEASURED on the butterfly, f/5.6,
    /// from a cold camera; experiments/night-2026-12-07/rig.md): with the
    /// camera capturing as in a stack, the picture's walk (down and across
    /// together) followed 10.4 exp(-t / 6.7 min) px from where it settled
    /// (residual 0.23 px; down alone -8.36 + 9.66 exp(-t / 6.3 min)). A
    /// camera only on, with live view running, walked 8.2 px with 2.2 min:
    /// being on is most of the warm-up, taking pictures adds to the walk, so
    /// the law is the capturing camera's on the switch-on clock. Survey 2
    /// section 3.1 had 7.3 px and 5.5 min on the scarab.
    fn default() -> Self {
        Self {
            amplitude_px: 10.4,
            tau_min: 6.7,
            clock: WarmClock::PowerOn,
            source: "rig 2026-12-07: walk 10.4 exp(-t / 6.7 min) px capturing, 8.2 px / 2.2 min only on; butterfly"
                .into(),
        }
    }
}

impl WarmUpLaw {
    /// The predicted walk rate, px a minute, `age` after the clock started.
    /// 0 for a law [`WarmUpRule::validate`] refuses (never NaN).
    pub fn rate(&self, age: Duration) -> f64 {
        if !(self.tau_min.is_finite() && self.tau_min > 0.0 && self.amplitude_px.is_finite()) {
            return 0.0;
        }
        let t = age.as_secs_f64() / 60.0;
        self.amplitude_px.abs() / self.tau_min * (-t / self.tau_min).exp()
    }
    /// The age at which the rate falls to `rate` px a minute (zero for a
    /// law or rate the rule's validation refuses).
    pub fn age_for_rate(&self, rate: f64) -> Duration {
        let start = self.rate(Duration::ZERO);
        if rate.is_nan() || rate <= 0.0 || start <= rate {
            return Duration::ZERO;
        }
        minutes(self.tau_min * (start / rate).ln())
    }
}

/// `m` minutes; zero for a negative or not finite `m` (a stored setting
/// the validation refuses must not panic before it is refused).
fn minutes(m: f64) -> Duration {
    Duration::try_from_secs_f64(m * 60.0).unwrap_or(Duration::ZERO)
}

/// What the warm-up waits for.
#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum WarmUpMode {
    /// No wait (every stack before 2026-12-07).
    #[default]
    Off,
    /// Until the law's predicted walk is under `max_rate_px_min`.
    Rate,
    /// By hand: until the camera has been on `minutes`.
    Minutes,
}

/// The warm-up rule before a stack's first plane (survey V2, V15; the
/// owner's 5.3 of 2026-12-07: "warm up is fine if needed. should show in the
/// UI/UX").
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct WarmUpRule {
    pub mode: WarmUpMode,
    /// `Rate`: px a minute the predicted walk must be under.
    pub max_rate_px_min: f64,
    /// `Minutes`: the camera's time on to wait for.
    pub minutes: f64,
    /// The longest the rule waits, whatever it predicts.
    pub max_wait_min: f64,
    #[serde(default)]
    pub law: WarmUpLaw,
}

/// Survey 15.2 item 3: "about 10 minutes for the walk to fall under 0.2 px a
/// minute" (13.7 minutes by the 2026-12-07 law).
pub const DEFAULT_MAX_RATE_PX_MIN: f64 = 0.2;

impl Default for WarmUpRule {
    /// On by default since 2026-12-07 (owner, 5.3: "warm up is fine if
    /// needed"): a stack waits until the predicted walk is under 0.2 px a
    /// minute, 13.7 minutes after switch-on, nothing once the camera has
    /// been on that long; never more than 20 minutes.
    fn default() -> Self {
        Self {
            mode: WarmUpMode::Rate,
            max_rate_px_min: DEFAULT_MAX_RATE_PX_MIN,
            minutes: 15.0,
            max_wait_min: 20.0,
            law: WarmUpLaw::default(),
        }
    }
}

impl WarmUpRule {
    /// No wait (every stack before 2026-12-07).
    pub fn off() -> Self {
        Self {
            mode: WarmUpMode::Off,
            ..Self::default()
        }
    }
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.max_rate_px_min.is_finite() && (0.01..=5.0).contains(&self.max_rate_px_min),
            "Choose a warm-up drift rate of 0.01 to 5 px a minute"
        );
        ensure!(
            self.minutes.is_finite() && (0.0..=60.0).contains(&self.minutes),
            "Choose a warm-up of 0 to 60 minutes"
        );
        ensure!(
            self.max_wait_min.is_finite() && (0.0..=60.0).contains(&self.max_wait_min),
            "Choose a longest warm-up wait of 0 to 60 minutes"
        );
        ensure!(
            self.law.amplitude_px.is_finite()
                && self.law.amplitude_px.abs() <= 100.0
                && self.law.tau_min.is_finite()
                && (0.1..=120.0).contains(&self.law.tau_min),
            "Invalid warm-up law"
        );
        Ok(())
    }
    pub fn on(&self) -> bool {
        self.mode != WarmUpMode::Off
    }
    /// The camera's time on the rule asks for; `None` when off.
    pub fn required_age(&self) -> Option<Duration> {
        match self.mode {
            WarmUpMode::Off => None,
            WarmUpMode::Rate => Some(self.law.age_for_rate(self.max_rate_px_min)),
            WarmUpMode::Minutes => Some(minutes(self.minutes)),
        }
    }
    /// How long to wait from a camera on for `age` (no longer than
    /// `max_wait_min`).
    pub fn wait(&self, age: Duration) -> Duration {
        self.required_age()
            .map_or(Duration::ZERO, |r| r.saturating_sub(age))
            .min(minutes(self.max_wait_min))
    }
    /// What the rule waits for, in words ("drift under 0.2 px/min").
    pub fn target(&self) -> String {
        match self.mode {
            WarmUpMode::Off => "off".into(),
            WarmUpMode::Rate => format!("drift under {} px/min", self.max_rate_px_min),
            WarmUpMode::Minutes => format!("{} min on", self.minutes),
        }
    }
}

/// Where the camera's time on comes from.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum AgeSource {
    /// The camera's plug, read by this controller: `known` once an off
    /// reading came first, otherwise a lower bound.
    Plug,
    /// No plug reading: since this controller connected the camera, a lower
    /// bound.
    Connected,
}

/// The camera's warmth as the rule sees it now.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Warmth {
    pub age_s: f64,
    /// The age is exact (else a lower bound).
    pub known: bool,
    pub source: AgeSource,
    /// The law's predicted walk now, px a minute.
    pub rate_px_min: f64,
    /// The rule's wait from now, seconds (0 when off or warm): what a stack
    /// started now waits. Only an exact age imposes it, or the owner's ask.
    pub wait_s: f64,
    /// The wait the rule would ask of a camera on exactly `age_s`: equal to
    /// `wait_s` when the age is known; offered, not imposed, when it is only
    /// a lower bound (review 2026-12-07 section 5: a camera already warm
    /// waited up to 13.7 minutes after a Pi restart, or with no plug).
    pub offered_wait_s: f64,
    /// The owner asked the next stack to wait out the offered wait (the
    /// desktop's "Wait"), treating the lower bound as the age.
    pub wait_requested: bool,
}

impl Warmth {
    pub fn new(rule: &WarmUpRule, age: Duration, known: bool, source: AgeSource) -> Self {
        let full = rule.wait(age).as_secs_f64();
        Self {
            age_s: age.as_secs_f64(),
            known,
            source,
            rate_px_min: rule.law.rate(age),
            wait_s: if known { full } else { 0.0 },
            offered_wait_s: full,
            wait_requested: false,
        }
    }
    /// With the owner's ask: the offered wait becomes the wait.
    pub fn requested(mut self, asked: bool) -> Self {
        self.wait_requested = asked;
        if asked {
            self.wait_s = self.offered_wait_s;
        }
        self
    }
    pub fn json(&self) -> Value {
        serde_json::to_value(self).unwrap_or(Value::Null)
    }
}

/// V3: sentinel planes. The stack's first and middle planes taken again at
/// the middle of the stack, and its first, middle and last at its end, each
/// through the approach move as a retake is, at the base exposure, recorded
/// under the plane's own number with tier `sentinel` (never a retake, never
/// the plane). With the planes themselves that is eight frames of the three
/// positions, five of them extra: the first and the middle seen at the
/// start (or the middle), the middle and the end of the run. The survey's
/// nine would visit the last plane at the middle, before it exists under
/// its number. The middle plane's visit at the middle, and the last plane's
/// at the end, land seconds after the plane they repeat: a built-in null for
/// any drift read from them.
#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Sentinels {
    pub enabled: bool,
}

/// Fewer planes than this take no sentinels (the three positions would not
/// be three).
pub const SENTINEL_MIN_PLANES: usize = 6;

/// The host's program settings, kept across restarts with the schedule.
#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct ProgramSettings {
    #[serde(default)]
    pub warm_up: WarmUpRule,
    #[serde(default)]
    pub sentinels: Sentinels,
}

impl ProgramSettings {
    /// Neither option: a program that is exactly its plan.
    pub fn off() -> Self {
        Self {
            warm_up: WarmUpRule::off(),
            sentinels: Sentinels { enabled: false },
        }
    }
    pub fn validate(&self) -> Result<()> {
        self.warm_up.validate()
    }
    /// Settings read back from the Pi's file, checked as a command's are
    /// (review 2026-12-07 section 5: `tau_min: 0` made every rate NaN, a
    /// negative duration panicked). A warm-up rule the commands would refuse
    /// is replaced by the default; the reason comes back to be logged.
    pub fn checked(self) -> (Self, Option<String>) {
        match self.warm_up.validate() {
            Ok(()) => (self, None),
            Err(e) => (
                Self {
                    warm_up: WarmUpRule::default(),
                    ..self
                },
                Some(format!(
                    "The saved warm-up rule was refused ({e}); the default is used"
                )),
            ),
        }
    }
}

/// When a sentinel visit is made.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Visit {
    Middle,
    End,
}

impl Visit {
    pub fn name(self) -> &'static str {
        match self {
            Self::Middle => "middle",
            Self::End => "end",
        }
    }
}

/// One entry of a program.
#[derive(Clone, Debug, PartialEq)]
pub enum Entry {
    /// Wait before the first plane until the camera is warm by the rule.
    WarmUp(WarmUpRule),
    /// A plane of the stack, with its highlight groups when the plan has
    /// them there.
    Plane {
        ordinal: usize,
        target: u16,
        highlight: bool,
    },
    /// Plane `ordinal` taken again (V3).
    Sentinel {
        ordinal: usize,
        target: u16,
        visit: Visit,
    },
}

/// What the host takes for one capture, in order.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Program {
    pub entries: Vec<Entry>,
}

impl Program {
    /// A stack: its positions (with the plan's highlight groups), and the
    /// settings' warm-up and sentinels.
    pub fn stack(
        positions: &[u16],
        highlight: Option<&Highlight>,
        settings: &ProgramSettings,
    ) -> Self {
        let mut entries = Vec::with_capacity(positions.len() + 8);
        if settings.warm_up.on() {
            entries.push(Entry::WarmUp(settings.warm_up.clone()));
        }
        let n = positions.len();
        let sentinels = settings.sentinels.enabled && n >= SENTINEL_MIN_PLANES;
        let middle = n.saturating_sub(1) / 2;
        // A sentinel is recorded under its plane's own number, so a visit
        // takes only planes already taken: the middle visit the first and
        // the middle, the end visit all three.
        let visit = |entries: &mut Vec<Entry>, visit: Visit| {
            let ordinals: &[usize] = match visit {
                Visit::Middle => &[0, middle],
                Visit::End => &[0, middle, n - 1],
            };
            for &ordinal in ordinals {
                entries.push(Entry::Sentinel {
                    ordinal,
                    target: positions[ordinal],
                    visit,
                });
            }
        };
        for (ordinal, &target) in positions.iter().enumerate() {
            entries.push(Entry::Plane {
                ordinal,
                target,
                highlight: highlight.is_some_and(|h| h.applies(ordinal as u64 + 1)),
            });
            if sentinels && ordinal == middle {
                visit(&mut entries, Visit::Middle);
            }
        }
        if sentinels {
            visit(&mut entries, Visit::End);
        }
        Self { entries }
    }
    /// Explicit positions (a burst, a test shot, a survey): their planes and
    /// nothing else.
    pub fn positions(positions: &[u16]) -> Self {
        Self::stack(positions, None, &ProgramSettings::off())
    }
    pub fn planes(&self) -> usize {
        self.entries
            .iter()
            .filter(|e| matches!(e, Entry::Plane { .. }))
            .count()
    }
    pub fn sentinel_groups(&self) -> usize {
        self.entries
            .iter()
            .filter(|e| matches!(e, Entry::Sentinel { .. }))
            .count()
    }
    pub fn warm_up(&self) -> Option<&WarmUpRule> {
        self.entries.iter().find_map(|e| match e {
            Entry::WarmUp(rule) => Some(rule),
            _ => None,
        })
    }
    /// Anything beyond the plan's own planes.
    pub fn extended(&self) -> bool {
        self.entries.len() != self.planes()
    }
    /// The next plane's position when the entry after `index` is a plane
    /// (the lens may go on to it as soon as a group is in the camera).
    pub fn next_plane(&self, index: usize) -> Option<u16> {
        match self.entries.get(index + 1) {
            Some(Entry::Plane { target, .. }) => Some(*target),
            _ => None,
        }
    }
    /// The journal's `program` event: what was added to the plan.
    pub fn summary(&self) -> Value {
        let mut visits: Vec<Value> = Vec::new();
        let mut after = None;
        for e in &self.entries {
            match e {
                Entry::Plane { ordinal, .. } => after = Some(*ordinal),
                Entry::Sentinel {
                    ordinal,
                    target,
                    visit,
                } => visits.push(json!({"visit":visit.name(),"after_ordinal":after,
                    "ordinal":ordinal,"target":target})),
                Entry::WarmUp(_) => {}
            }
        }
        json!({"planes":self.planes(),"warm_up":self.warm_up(),"sentinels":visits})
    }
}

/// What one sentinel visit adds to a capture: its group (`plane`, the
/// stack's own plane time) and the approach and settle around it. DERIVED
/// from the retakes MEASURED in the owner's run of 2026-11-21 (49 retakes
/// through the approach, about 10.2 s each at a 5.65 s four-shot plane):
/// 4.5 s beyond the plane.
pub fn sentinel_visit(plane: Duration) -> Duration {
    plane + Duration::from_millis(4500)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::model::Plan;

    fn plan(n: u16) -> Plan {
        Plan {
            start: 30000,
            end: 30000 + 7 * (n - 1),
            step: 7,
            ..Plan::default()
        }
    }

    /// C1's bar: an existing plan translates to an equivalent program, its
    /// planes in order with the highlight groups where the plan has them,
    /// and nothing else.
    #[test]
    fn an_existing_plan_is_exactly_its_planes() {
        let highlight = Highlight::single(393226, 2, 3, 9, 4);
        let mut p = plan(12);
        p.highlight = Some(highlight);
        let positions = p.positions().unwrap();
        let program = Program::stack(&positions, p.highlight.as_ref(), &ProgramSettings::off());
        assert!(!program.extended());
        let planes: Vec<(usize, u16, bool)> = program
            .entries
            .iter()
            .map(|e| match e {
                Entry::Plane {
                    ordinal,
                    target,
                    highlight,
                } => (*ordinal, *target, *highlight),
                other => panic!("not a plane: {other:?}"),
            })
            .collect();
        let expected: Vec<(usize, u16, bool)> = positions
            .iter()
            .enumerate()
            .map(|(o, &t)| (o, t, highlight.applies(o as u64 + 1)))
            .collect();
        assert_eq!(planes, expected);
        assert_eq!(
            planes
                .iter()
                .filter(|p| p.2)
                .map(|p| p.0)
                .collect::<Vec<_>>(),
            [2, 4, 6, 8]
        );
        assert_eq!(program.next_plane(0), Some(positions[1]));
        assert_eq!(program.next_plane(11), None);
    }

    #[test]
    fn sentinels_visit_first_middle_and_last_at_the_middle_and_the_end() {
        let positions = plan(11).positions().unwrap();
        let settings = ProgramSettings {
            sentinels: Sentinels { enabled: true },
            ..ProgramSettings::off()
        };
        let program = Program::stack(&positions, None, &settings);
        assert_eq!(program.planes(), 11);
        assert_eq!(program.sentinel_groups(), 5);
        let order: Vec<String> = program
            .entries
            .iter()
            .map(|e| match e {
                Entry::Plane { ordinal, .. } => format!("p{ordinal}"),
                Entry::Sentinel { ordinal, visit, .. } => format!("{}{ordinal}", visit.name()),
                Entry::WarmUp(_) => "warm".into(),
            })
            .collect();
        assert_eq!(
            order.join(" "),
            "p0 p1 p2 p3 p4 p5 middle0 middle5 p6 p7 p8 p9 p10 end0 end5 end10"
        );
        // Every sentinel follows its own plane.
        for (i, e) in program.entries.iter().enumerate() {
            if let Entry::Sentinel { ordinal, .. } = e {
                assert!(
                    program.entries[..i]
                        .iter()
                        .any(|p| matches!(p, Entry::Plane { ordinal: o, .. } if o == ordinal))
                );
            }
        }
        // The plane before a visit does not send the lens on.
        assert_eq!(program.next_plane(5), None);
        assert_eq!(program.next_plane(4), Some(positions[5]));
        let s = program.summary();
        assert_eq!(s["sentinels"].as_array().unwrap().len(), 5);
        assert_eq!(s["sentinels"][0]["after_ordinal"], 5);
        assert_eq!(s["sentinels"][2]["visit"], "end");
        assert_eq!(s["sentinels"][2]["after_ordinal"], 10);
        // Too few planes for three positions: none.
        let short = Program::stack(&positions[..5], None, &settings);
        assert!(!short.extended());
        // A positions run never takes them.
        assert!(!Program::positions(&positions).extended());
    }

    #[test]
    fn the_warm_up_is_the_first_entry_and_waits_by_the_law() {
        let rule = WarmUpRule {
            mode: WarmUpMode::Rate,
            ..WarmUpRule::default()
        };
        rule.validate().unwrap();
        // On by default.
        assert_eq!(rule, WarmUpRule::default());
        // 10.4 / 6.7 = 1.55 px/min at switch-on; 0.2 px/min after
        // 6.7 ln(7.76) = 13.7 min (the rig, 2026-12-07).
        assert!((rule.law.rate(Duration::ZERO) - 1.552).abs() < 1e-3);
        let required = rule.required_age().unwrap().as_secs_f64() / 60.0;
        assert!((required - 13.73).abs() < 0.01, "{required}");
        assert!((rule.law.rate(rule.required_age().unwrap()) - 0.2).abs() < 1e-9);
        // A camera on for 4 minutes waits the rest; one on for an hour none.
        let wait = rule.wait(Duration::from_secs(240)).as_secs_f64();
        assert!((wait - (required * 60.0 - 240.0)).abs() < 1e-6);
        assert_eq!(rule.wait(Duration::from_secs(3600)), Duration::ZERO);
        // Never longer than the cap.
        let capped = WarmUpRule {
            max_wait_min: 3.0,
            ..rule.clone()
        };
        assert_eq!(capped.wait(Duration::ZERO), Duration::from_secs(180));
        // By hand: a time on.
        let by_hand = WarmUpRule {
            mode: WarmUpMode::Minutes,
            minutes: 4.0,
            ..rule.clone()
        };
        assert_eq!(
            by_hand.wait(Duration::from_secs(60)),
            Duration::from_secs(180)
        );
        // Off: nothing.
        assert_eq!(WarmUpRule::off().wait(Duration::ZERO), Duration::ZERO);
        let settings = ProgramSettings {
            warm_up: rule.clone(),
            ..ProgramSettings::default()
        };
        let positions = plan(3).positions().unwrap();
        let program = Program::stack(&positions, None, &settings);
        assert_eq!(program.entries[0], Entry::WarmUp(rule));
        assert_eq!(program.planes(), 3);
        // Validation refuses nonsense.
        for bad in [
            WarmUpRule {
                max_rate_px_min: 0.0,
                ..WarmUpRule::default()
            },
            WarmUpRule {
                minutes: 90.0,
                ..WarmUpRule::default()
            },
            WarmUpRule {
                law: WarmUpLaw {
                    tau_min: 0.0,
                    ..WarmUpLaw::default()
                },
                ..WarmUpRule::default()
            },
        ] {
            assert!(bad.validate().is_err());
        }
        // A saved setting without the newer fields still reads, as the
        // defaults (a Pi updated from before them takes them).
        let old: ProgramSettings = serde_json::from_value(json!({})).unwrap();
        assert_eq!(old, ProgramSettings::default());
        assert!(old.warm_up.on());
        assert!(!ProgramSettings::off().warm_up.on() && !ProgramSettings::off().sentinels.enabled);
    }

    /// Review 2026-12-07 section 5: an age that is only a lower bound (the
    /// plug found on after a restart, or no plug: counted from the connect)
    /// does not impose the wait; it offers it. A camera already warm would
    /// otherwise wait up to 13.7 minutes. Asked for, the wait is the rule's.
    #[test]
    fn a_lower_bound_age_offers_the_wait_and_does_not_impose_it() {
        let rule = WarmUpRule::default();
        let age = Duration::from_secs(60);
        let full = rule.wait(age).as_secs_f64();
        assert!(full > 700.0, "{full}");
        // Exact: the rule's wait, imposed.
        let known = Warmth::new(&rule, age, true, AgeSource::Plug);
        assert_eq!((known.wait_s, known.offered_wait_s), (full, full));
        // A lower bound, either source: nothing imposed, the wait offered.
        for source in [AgeSource::Plug, AgeSource::Connected] {
            let bound = Warmth::new(&rule, age, false, source);
            assert_eq!(bound.wait_s, 0.0, "{source:?}");
            assert_eq!(bound.offered_wait_s, full);
            assert!(!bound.wait_requested);
            // The owner asks for it: the rule's wait.
            let asked = bound.clone().requested(true);
            assert_eq!((asked.wait_s, asked.wait_requested), (full, true));
            // Asking changes nothing for a known age.
            assert_eq!(known.clone().requested(true).wait_s, full);
        }
        // The predicted drift is the law's at the bound either way.
        assert_eq!(
            Warmth::new(&rule, age, false, AgeSource::Connected).rate_px_min,
            rule.law.rate(age)
        );
        // Off: nothing offered.
        let off = Warmth::new(&WarmUpRule::off(), age, false, AgeSource::Connected);
        assert_eq!((off.wait_s, off.offered_wait_s), (0.0, 0.0));
    }

    /// Review 2026-12-07 section 5: settings read back from the Pi's file
    /// are checked as a command's are. `tau_min: 0` made every rate NaN and
    /// a negative duration panicked in `wait`; such a rule is replaced by
    /// the default with the reason, and the arithmetic itself no longer
    /// panics on one.
    #[test]
    fn stored_settings_are_checked_on_load() {
        let good = ProgramSettings {
            sentinels: Sentinels { enabled: true },
            ..ProgramSettings::default()
        };
        assert_eq!(good.clone().checked(), (good.clone(), None));
        for (bad, words) in [
            (json!({"tau_min": 0.0}), "Invalid warm-up law"),
            (json!({"max_wait_min": -5.0}), "longest warm-up wait"),
            (json!({"minutes": -1.0}), "warm-up of 0 to 60 minutes"),
        ] {
            let mut stored = serde_json::to_value(&good).unwrap();
            for (k, v) in bad.as_object().unwrap() {
                if k == "tau_min" {
                    stored["warm_up"]["law"][k] = v.clone();
                } else {
                    stored["warm_up"][k] = v.clone();
                }
            }
            let read: ProgramSettings = serde_json::from_value(stored).unwrap();
            assert!(read.validate().is_err());
            // Nothing in the rule panics on it, whatever it holds.
            let _ = read.warm_up.wait(Duration::from_secs(10));
            let _ = read.warm_up.law.rate(Duration::from_secs(10));
            let (kept, reason) = read.checked();
            let reason = reason.expect("a reason");
            assert!(reason.contains(words), "{reason}");
            assert_eq!(kept.warm_up, WarmUpRule::default(), "{reason}");
            // The sentinels are kept.
            assert!(kept.sentinels.enabled);
            kept.validate().unwrap();
        }
    }
}
