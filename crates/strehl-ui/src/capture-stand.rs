//! What this rig has measured of its own stand (C1 and C3 of the
//! image-quality plan, `docs/proposals/2026-12-image-quality-frontier/capture.md`):
//! the stillness probes its calibrations took, kept with the calibration's
//! other results in the lens memory (`capture-lens-memory.json`, `stand`).
//!
//! How still a stand is, how long a shutter it has been measured at and how
//! much one probe scatters about the next are facts of one stand, not of a
//! camera body. The exposure rule takes them from here. A rig that has not
//! measured one gets a stated, conservative fallback: no shutter past the
//! calibration's own 1.3 s, no assumed stillness curve, and a probe error
//! without a stand floor (which can only shorten the shutter).
use serde::{Deserialize, Serialize};
use serde_json::Value;

/// Probes kept, newest last.
pub(crate) const KEPT: usize = 32;
/// Probes at the same shutters needed before their scatter measures the
/// stand's floor.
pub(crate) const FLOOR_REPEATS: usize = 3;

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
            })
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
    /// Keeps a conclusive probe (once: by its capture time). `false` when
    /// it is not kept.
    pub fn record(&mut self, v: &Value) -> bool {
        let Some(p) = StandProbe::from_json(v) else {
            return false;
        };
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
    /// The newest probe.
    pub fn newest(&self) -> Option<&StandProbe> {
        self.probes.last()
    }
    /// The longest shutter this stand's stillness was measured at.
    pub fn longest_s(&self) -> Option<f64> {
        self.probes.iter().map(|p| p.long_s).max_by(f64::total_cmp)
    }
    /// The probe's error floor on this stand (B2): what repeat probes at the
    /// same shutters scatter beyond their own errors, from the largest such
    /// set of at least [`FLOOR_REPEATS`] (`sqrt(max(0, var - mean own^2))`).
    /// `None`: not measured.
    pub fn floor(&self) -> Option<f64> {
        let mut best: Option<(usize, f64)> = None;
        for p in &self.probes {
            let set: Vec<&StandProbe> = self.probes.iter().filter(|q| q.same_shutters(p)).collect();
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
        assert!(m2.stand.record(&probe_json(4.0, 0.97, 7)));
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
        assert_eq!(m.stand.longest_s(), Some(4.0));
        for stand in ["5", "null", r#""x""#, r#"{"probes":7}"#] {
            let text = format!(
                r#"{{"entries":[{{"bin":2000,"width":5.0,"offset":null,"unix":1}}],"stand":{stand}}}"#
            );
            let m: M = serde_json::from_str(&text).unwrap();
            assert_eq!(m.entries.len(), 1, "{stand}");
            assert!(m.stand.is_empty(), "{stand}");
        }
    }

    #[test]
    fn the_stand_keeps_what_it_measured_and_nothing_else() {
        let mut s = StandData::default();
        assert!(s.is_empty() && s.longest_s().is_none() && s.floor().is_none());
        assert!(s.record(&probe_json(1.0, 0.98, 10)));
        assert!(!s.record(&probe_json(1.0, 0.98, 10)), "once");
        let mut bad = probe_json(4.0, 0.9, 20);
        bad["probe"]["inconclusive"] = json!(true);
        assert!(!s.record(&bad), "inconclusive is not a measurement");
        let mut old = probe_json(4.0, 0.9, 30);
        old["probe"].as_object_mut().unwrap().remove("kept_se");
        assert!(!s.record(&old), "no error of its own");
        assert!(s.record(&probe_json(4.0, 0.95, 40)));
        assert_eq!(s.longest_s(), Some(4.0));
        assert_eq!(s.newest().unwrap().captured_unix_ms, 40);
        let p = s.newest().unwrap();
        assert!((p.own_err - 0.005).abs() < 1e-12);
        assert_eq!(p.drift, Some([0.04, 0.1]));
        // Two at the same shutters do not measure a floor; three do.
        assert!(s.record(&probe_json(4.0, 0.91, 50)));
        assert_eq!(s.floor(), None);
        assert!(s.record(&probe_json(4.0, 0.99, 60)));
        // kept 0.95 / 0.91 / 0.99: sd 0.04, own 0.005: floor about 0.0397.
        let f = s.floor().unwrap();
        assert!((f - (0.0016f64 - 0.000_025).sqrt()).abs() < 1e-9, "{f}");
        // Repeats that agree within their own errors: no floor beyond them.
        let mut still = StandData::default();
        for (i, k) in [0.980, 0.981, 0.979].iter().enumerate() {
            still.record(&probe_json(2.0, *k, i as u64));
        }
        assert_eq!(still.floor(), Some(0.0));
        // At most KEPT, newest kept.
        for i in 0..(KEPT as u64 + 5) {
            still.record(&probe_json(2.0, 0.98, 100 + i));
        }
        assert_eq!(still.probes.len(), KEPT);
        assert_eq!(
            still.newest().unwrap().captured_unix_ms,
            100 + KEPT as u64 + 4
        );
    }
}
