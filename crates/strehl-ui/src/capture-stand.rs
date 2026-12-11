//! What this rig has measured of its own stand (C1 and C3 of the
//! image-quality plan, `docs/proposals/2026-12-image-quality-frontier/capture.md`):
//! the stillness probes its calibrations took, kept with the calibration's
//! other results in the lens memory (`capture-lens-memory.json`, `stand`).
//!
//! How still a stand is, how long a shutter it has been measured at and how
//! much one probe scatters about the next are facts of one stand, not of a
//! camera body. The exposure rule takes them from here. A rig that has not
//! measured one gets a stated, conservative fallback: no shutter past the
//! calibration's own 1.3 s and no assumed stillness curve.
//!
//! A probe holds only for the conditions it was taken in (second rework,
//! point 4): the lens, the aperture and the magnification. The desktop
//! knows no magnification; on a focus-by-wire macro lens the focus position
//! sets it, so a probe counts within [`FOCUS_TOLERANCE`] lens units of
//! where it was taken. A record that names none of these (from before they
//! were kept) counts for nothing.
use serde::{Deserialize, Serialize};
use serde_json::Value;

/// Probes kept, newest last.
pub(crate) const KEPT: usize = 32;
/// Probes at the same shutters needed before their scatter measures the
/// stand's floor.
pub(crate) const FLOOR_REPEATS: usize = 3;
/// A probe counts within this many lens units of the focus position it was
/// taken at (half the lens memory's bin): further, the magnification is
/// another.
pub(crate) const FOCUS_TOLERANCE: u16 = 1000;

/// The conditions a probe is taken in, and a plan is made in.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub(crate) struct Conditions {
    /// The lens as the camera names it.
    pub lens: Option<String>,
    /// The focus position (lens units): the magnification's stand-in.
    pub focus: Option<u16>,
    /// The f-number x 100, as the camera reports it.
    pub f_number: Option<u64>,
}

impl Conditions {
    /// Why a probe taken in `self` does not hold for a plan in `now`;
    /// `None` when it does.
    pub fn mismatch(&self, now: &Conditions) -> Option<String> {
        let (Some(lens), Some(focus), Some(f)) = (&self.lens, self.focus, self.f_number) else {
            return Some("the record names no lens, aperture or focus".into());
        };
        let (Some(lens_now), Some(focus_now), Some(f_now)) = (&now.lens, now.focus, now.f_number)
        else {
            return Some("this calibration's lens, aperture or focus is not known".into());
        };
        if lens != lens_now {
            return Some(format!("it was taken with another lens ({lens})"));
        }
        if f != f_now {
            return Some(format!(
                "it was taken at f/{} and the plan is at f/{}",
                f_words(f),
                f_words(f_now)
            ));
        }
        let away = focus.abs_diff(focus_now);
        (away > FOCUS_TOLERANCE).then(|| {
            format!(
                "it was taken {away} lens units from here (more than {FOCUS_TOLERANCE}: another magnification)"
            )
        })
    }
}

fn f_words(f: u64) -> String {
    let v = f as f64 / 100.0;
    if (v - v.round()).abs() < 0.05 {
        format!("{v:.0}")
    } else {
        format!("{v:.1}")
    }
}

/// One conclusive stillness probe on this stand (`strehl stillness probe`).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub(crate) struct StandProbe {
    pub long_s: f64,
    pub short_s: f64,
    /// B2 (0.15-0.30 cycles/px) kept, long over short.
    pub kept: f64,
    /// The probe's own error of `kept`: its tiles (`kept_se`) and its
    /// members' scatter (`kept_members_se`), without any stand floor.
    pub own_err: f64,
    /// When its RAWs were taken (Unix ms).
    pub captured_unix_ms: u64,
    /// The long group's member drift (x, y; rms about the group's mean,
    /// photosites), when its members were placed.
    #[serde(default)]
    pub drift: Option<[f64; 2]>,
    /// The error the probe states for `kept` (`kept_err`: tiles, members
    /// and its default floor), the honest error while this stand's own
    /// floor is not measured.
    #[serde(default)]
    pub stated_err: Option<f64>,
    /// Where it was taken (absent in older records: they count for nothing).
    #[serde(default)]
    pub lens: Option<String>,
    #[serde(default)]
    pub focus: Option<u16>,
    #[serde(default)]
    pub f_number: Option<u64>,
}

impl StandProbe {
    /// From a probe's JSON: `None` when it is inconclusive, does not read or
    /// states no error of its own.
    pub fn from_json(v: &Value) -> Option<Self> {
        if v["probe"]["inconclusive"].as_bool() == Some(true) {
            return None;
        }
        let (long_s, short_s) = (v["long_s"].as_f64()?, v["short_s"].as_f64()?);
        let kept = v["probe"]["kept"][1].as_f64()?;
        let se = v["probe"]["kept_se"][1].as_f64()?;
        let members = v["probe"]["kept_members_se"][1].as_f64().unwrap_or(0.0);
        let own_err = se.hypot(members);
        let drift = match (
            v["long_placement"]["drift_rms"][0].as_f64(),
            v["long_placement"]["drift_rms"][1].as_f64(),
        ) {
            (Some(x), Some(y)) if v["long_placement"]["unmeasured"].as_bool() != Some(true) => {
                Some([x, y])
            }
            _ => None,
        };
        (long_s > short_s && short_s > 0.0 && kept.is_finite() && kept > 0.0 && own_err.is_finite())
            .then_some(Self {
                long_s,
                short_s,
                kept,
                own_err,
                captured_unix_ms: super::measure::probe_unix_ms(v)?,
                drift,
                stated_err: v["probe"]["kept_err"][1]
                    .as_f64()
                    .filter(|e| e.is_finite() && *e >= 0.0),
                lens: None,
                focus: None,
                f_number: None,
            })
    }
    /// The conditions it was taken in.
    pub fn conditions(&self) -> Conditions {
        Conditions {
            lens: self.lens.clone(),
            focus: self.focus,
            f_number: self.f_number,
        }
    }
    fn same_shutters(&self, other: &Self) -> bool {
        let close = |a: f64, b: f64| (a / b - 1.0).abs() < 0.02;
        close(self.long_s, other.long_s) && close(self.short_s, other.short_s)
    }
}

/// The stand's measured record.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub(crate) struct StandData {
    #[serde(default)]
    pub probes: Vec<StandProbe>,
}

/// The lens memory's `stand` as read: the probes that read, and nothing
/// measured when it does not read at all (edited by hand, or another
/// build's shape). The rest of the lens memory then still loads; it is
/// loaded and saved again whole, so a stand that failed the whole file
/// would empty the focus memory at the next save.
pub(crate) fn lenient<'de, D: serde::Deserializer<'de>>(d: D) -> Result<StandData, D::Error> {
    let v = Value::deserialize(d)?;
    let probes = v["probes"]
        .as_array()
        .map(|a| {
            a.iter()
                .filter_map(|p| serde_json::from_value(p.clone()).ok())
                .collect()
        })
        .unwrap_or_default();
    Ok(StandData { probes })
}

impl StandData {
    pub fn is_empty(&self) -> bool {
        self.probes.is_empty()
    }
    /// Keeps a conclusive probe taken in `at` (once: by its capture time).
    /// `false` when it is not kept.
    pub fn record(&mut self, v: &Value, at: &Conditions) -> bool {
        let Some(mut p) = StandProbe::from_json(v) else {
            return false;
        };
        p.lens = at.lens.clone();
        p.focus = at.focus;
        p.f_number = at.f_number;
        if self
            .probes
            .iter()
            .any(|q| q.captured_unix_ms == p.captured_unix_ms)
        {
            return false;
        }
        self.probes.push(p);
        self.probes.sort_by_key(|p| p.captured_unix_ms);
        if self.probes.len() > KEPT {
            self.probes.drain(..self.probes.len() - KEPT);
        }
        true
    }
    /// The probes that hold for a plan in `at`.
    pub fn matching<'a>(&'a self, at: &'a Conditions) -> impl Iterator<Item = &'a StandProbe> + 'a {
        self.probes
            .iter()
            .filter(move |p| p.conditions().mismatch(at).is_none())
    }
    /// The newest probe that holds for `at`.
    pub fn newest(&self, at: &Conditions) -> Option<&StandProbe> {
        self.probes
            .iter()
            .rev()
            .find(|p| p.conditions().mismatch(at).is_none())
    }
    /// Why the newest probe on record does not hold for `at` (when none
    /// does).
    pub fn why_none(&self, at: &Conditions) -> Option<String> {
        if self.newest(at).is_some() {
            return None;
        }
        self.probes.last()?.conditions().mismatch(at)
    }
    /// The longest shutter this stand's stillness was measured at, for `at`
    /// (any record with `None`: an upper bound).
    pub fn longest_s(&self, at: Option<&Conditions>) -> Option<f64> {
        self.probes
            .iter()
            .filter(|p| at.is_none_or(|a| p.conditions().mismatch(a).is_none()))
            .map(|p| p.long_s)
            .max_by(f64::total_cmp)
    }
    /// The probe's error floor on this stand (B2) for `at`: what repeat
    /// probes at the same shutters scatter beyond their own errors, from the
    /// largest such set of at least [`FLOOR_REPEATS`]
    /// (`sqrt(max(0, var - mean own^2))`). `None`: not measured.
    pub fn floor(&self, at: &Conditions) -> Option<f64> {
        let mine: Vec<&StandProbe> = self.matching(at).collect();
        let mut best: Option<(usize, f64)> = None;
        for p in &mine {
            let set: Vec<&StandProbe> = mine
                .iter()
                .copied()
                .filter(|q| q.same_shutters(p))
                .collect();
            let n = set.len();
            if n < FLOOR_REPEATS || best.is_some_and(|(m, _)| m >= n) {
                continue;
            }
            let mean = set.iter().map(|q| q.kept).sum::<f64>() / n as f64;
            let var = set.iter().map(|q| (q.kept - mean).powi(2)).sum::<f64>() / (n - 1) as f64;
            let own = set.iter().map(|q| q.own_err.powi(2)).sum::<f64>() / n as f64;
            best = Some((n, (var - own).max(0.0).sqrt()));
        }
        best.map(|(_, f)| f)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    pub(crate) fn here() -> Conditions {
        Conditions {
            lens: Some("Test macro lens".into()),
            focus: Some(30_000),
            f_number: Some(800),
        }
    }

    pub(crate) fn probe_json(long_s: f64, kept: f64, at: u64) -> Value {
        json!({"long_s": long_s, "short_s": long_s / 8.0, "captured_unix_ms": at,
               "measured_unix_ms": at + 1000,
               "probe": {"kept": [kept.sqrt(), kept], "kept_se": [0.002, 0.004],
                         "kept_members_se": [0.002, 0.003], "kept_err": [0.01, 0.025],
                         "inconclusive": false, "reasons": []},
               "long_placement": {"drift_rms": [0.04, 0.1], "unmeasured": false}})
    }

    /// The lens memory carries the stand only once something is measured:
    /// a file saved with nothing measured is as before.
    #[test]
    fn the_lens_memory_holds_the_stand_only_when_measured() {
        let m = crate::capture_workspace::measure::LensMemory::default();
        assert!(!serde_json::to_string(&m).unwrap().contains("stand"));
        let mut m2 = m.clone();
        assert!(m2.stand.record(&probe_json(4.0, 0.97, 7), &here()));
        let text = serde_json::to_string(&m2).unwrap();
        assert!(text.contains("\"stand\""));
        let back: crate::capture_workspace::measure::LensMemory =
            serde_json::from_str(&text).unwrap();
        assert_eq!(back, m2);
        // A file from before the stand reads as nothing measured.
        let old: crate::capture_workspace::measure::LensMemory =
            serde_json::from_str(r#"{"entries":[]}"#).unwrap();
        assert!(old.stand.is_empty());
    }

    /// Review of the rework: a `stand` that does not read (edited by hand,
    /// or in another build's shape) costs only itself. The lens memory is
    /// loaded and saved again whole, so a stand that failed the whole file
    /// would empty the focus memory at the next save.
    #[test]
    fn a_stand_that_does_not_read_costs_only_itself() {
        type M = crate::capture_workspace::measure::LensMemory;
        let good =
            r#"{"long_s":4.0,"short_s":0.5,"kept":0.97,"own_err":0.01,"captured_unix_ms":7}"#;
        let text = format!(
            r#"{{"entries":[{{"bin":2000,"width":5.0,"offset":null,"unix":1}}],
                "stand":{{"probes":[{{"long_s":"4 s"}},{good}]}}}}"#
        );
        let m: M = serde_json::from_str(&text).unwrap();
        assert_eq!(m.entries.len(), 1);
        assert_eq!(m.stand.probes.len(), 1, "the probe that reads is kept");
        assert_eq!(m.stand.longest_s(None), Some(4.0));
        for stand in ["5", "null", r#""x""#, r#"{"probes":7}"#] {
            let text = format!(
                r#"{{"entries":[{{"bin":2000,"width":5.0,"offset":null,"unix":1}}],"stand":{stand}}}"#
            );
            let m: M = serde_json::from_str(&text).unwrap();
            assert_eq!(m.entries.len(), 1, "{stand}");
            assert!(m.stand.is_empty(), "{stand}");
        }
    }

    /// Second rework, point 4: a probe holds only for its lens, aperture
    /// and focus (the magnification's stand-in); a record that names none
    /// counts for nothing.
    #[test]
    fn a_probe_holds_only_where_it_was_taken() {
        let mut s = StandData::default();
        assert!(s.record(&probe_json(4.0, 0.95, 10), &here()));
        assert!(s.newest(&here()).is_some());
        let near = Conditions {
            focus: Some(30_000 + FOCUS_TOLERANCE),
            ..here()
        };
        assert!(s.newest(&near).is_some(), "within the tolerance");
        for (other, why) in [
            (
                Conditions {
                    lens: Some("Another lens".into()),
                    ..here()
                },
                "another lens",
            ),
            (
                Conditions {
                    f_number: Some(560),
                    ..here()
                },
                "f/8 and the plan is at f/5.6",
            ),
            (
                Conditions {
                    focus: Some(30_000 + FOCUS_TOLERANCE + 1),
                    ..here()
                },
                "another magnification",
            ),
            (Conditions::default(), "is not known"),
        ] {
            assert!(s.newest(&other).is_none(), "{other:?}");
            assert_eq!(s.longest_s(Some(&other)), None);
            assert_eq!(s.floor(&other), None);
            let w = s.why_none(&other).unwrap();
            assert!(w.contains(why), "{w}");
        }
        assert_eq!(s.longest_s(None), Some(4.0), "the upper bound over any");
        // An older record names none: it counts for nothing, and reads.
        let old: StandData = serde_json::from_str(
            r#"{"probes":[{"long_s":4.0,"short_s":0.5,"kept":0.97,"own_err":0.01,"captured_unix_ms":7}]}"#,
        )
        .unwrap();
        assert_eq!(old.probes.len(), 1);
        assert!(old.newest(&here()).is_none());
        assert!(old.why_none(&here()).unwrap().contains("names no lens"));
    }

    #[test]
    fn the_stand_keeps_what_it_measured_and_nothing_else() {
        let mut s = StandData::default();
        assert!(s.is_empty() && s.longest_s(None).is_none() && s.floor(&here()).is_none());
        assert!(s.record(&probe_json(1.0, 0.98, 10), &here()));
        assert!(!s.record(&probe_json(1.0, 0.98, 10), &here()), "once");
        let mut bad = probe_json(4.0, 0.9, 20);
        bad["probe"]["inconclusive"] = json!(true);
        assert!(
            !s.record(&bad, &here()),
            "inconclusive is not a measurement"
        );
        let mut old = probe_json(4.0, 0.9, 30);
        old["probe"].as_object_mut().unwrap().remove("kept_se");
        assert!(!s.record(&old, &here()), "no error of its own");
        assert!(s.record(&probe_json(4.0, 0.95, 40), &here()));
        assert_eq!(s.longest_s(Some(&here())), Some(4.0));
        assert_eq!(s.newest(&here()).unwrap().captured_unix_ms, 40);
        let p = s.newest(&here()).unwrap();
        assert!((p.own_err - 0.005).abs() < 1e-12);
        assert_eq!(p.drift, Some([0.04, 0.1]));
        // Two at the same shutters do not measure a floor; three do.
        assert!(s.record(&probe_json(4.0, 0.91, 50), &here()));
        assert_eq!(s.floor(&here()), None);
        assert!(s.record(&probe_json(4.0, 0.99, 60), &here()));
        // kept 0.95 / 0.91 / 0.99: sd 0.04, own 0.005: floor about 0.0397.
        let f = s.floor(&here()).unwrap();
        assert!((f - (0.0016f64 - 0.000_025).sqrt()).abs() < 1e-9, "{f}");
        // Repeats that agree within their own errors: no floor beyond them.
        let mut still = StandData::default();
        for (i, k) in [0.980, 0.981, 0.979].iter().enumerate() {
            still.record(&probe_json(2.0, *k, i as u64), &here());
        }
        assert_eq!(still.floor(&here()), Some(0.0));
        // At most KEPT, newest kept.
        for i in 0..(KEPT as u64 + 5) {
            still.record(&probe_json(2.0, 0.98, 100 + i), &here());
        }
        assert_eq!(still.probes.len(), KEPT);
        assert_eq!(
            still.newest(&here()).unwrap().captured_unix_ms,
            100 + KEPT as u64 + 4
        );
    }
}
