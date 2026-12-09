use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};

/// Normalized camera commands, not lens encoder counts or metric distances.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct Plan {
    pub start: u16,
    pub end: u16,
    pub step: u16,
    pub settle_ms: u32,
    pub approach: u16,
    pub capture_timeout_s: u32,
    /// The subject's outline (plan S1), written into each capture's
    /// manifest with the plan. Omitted when none was given, so older
    /// desktops and manifests read as before.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub subject: Option<Subject>,
    /// Highlight groups (plan X3): a shorter group after the base group at
    /// chosen planes, for the highlights the base exposure pins. Omitted
    /// when off.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub highlight: Option<Highlight>,
}

/// The lens's travel as found: the ends it stopped at when sent past them,
/// widened when it later lands beyond one (another lens, or a stall taken
/// for an end). `None` where an end has not been met; the camera's own
/// property admits 0 to 65535 whatever the lens (MEASURED 2026-11-24: the
/// owner's lens travels 1509 to 63487).
#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize, PartialEq, Eq)]
pub struct LensTravel {
    /// The lowest focus number the lens reaches (the rail's Near end).
    pub near: Option<u16>,
    /// The highest (the rail's Far end).
    pub far: Option<u16>,
}

impl LensTravel {
    /// A manual move stopped short at `at` going towards Far (or Near):
    /// that end. True when it changed.
    pub fn stopped(&mut self, towards_far: bool, at: u16) -> bool {
        let end = if towards_far {
            &mut self.far
        } else {
            &mut self.near
        };
        let changed = *end != Some(at);
        *end = Some(at);
        changed
    }
    /// The lens landed at `p`: an end it is beyond moves out to it. True
    /// when it changed.
    pub fn landed(&mut self, p: u16) -> bool {
        let mut changed = false;
        if self.far.is_some_and(|f| p > f) {
            self.far = Some(p);
            changed = true;
        }
        if self.near.is_some_and(|n| p < n) {
            self.near = Some(p);
            changed = true;
        }
        changed
    }
    /// A manual move's target from `from`: kept at an end it would cross
    /// from inside the travel. From the end itself the move goes to the lens
    /// as asked, so a lens that travels further (another one) is found.
    pub fn keep_inside(&self, from: u16, target: u16) -> u16 {
        match (self.near, self.far) {
            (_, Some(far)) if from < far && target > far => far,
            (Some(near), _) if from > near && target < near => near,
            _ => target,
        }
    }
    /// The first position past an end, if any, with that end's name.
    pub fn outside(
        &self,
        positions: impl IntoIterator<Item = u16>,
    ) -> Option<(u16, &'static str, u16)> {
        positions
            .into_iter()
            .find_map(|p| match (self.near, self.far) {
                (_, Some(far)) if p > far => Some((p, "far", far)),
                (Some(near), _) if p < near => Some((p, "near", near)),
                _ => None,
            })
    }
    /// From a file the controller keeps (`lens-travel.json`); none when it
    /// is missing or unreadable.
    pub fn load(path: &std::path::Path) -> Self {
        std::fs::read(path)
            .ok()
            .and_then(|b| serde_json::from_slice(&b).ok())
            .unwrap_or_default()
    }
    pub fn save(&self, path: &std::path::Path) -> Result<()> {
        let temp = path.with_extension("json.tmp");
        std::fs::write(&temp, serde_json::to_vec_pretty(self)?)?;
        std::fs::rename(&temp, path)?;
        Ok(())
    }
}

/// Where and how highlight groups are taken (plan X3; the format in
/// `experiments/subject-highlights-detail-2026-11-23/impl/tiers.md`).
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Highlight {
    /// The camera's ShutterSpeed property value for the highlight groups.
    pub shutter: u64,
    /// A highlight group at every plane (1) or every second (2), and so on,
    /// counted from `first_plane`.
    pub every: u16,
    /// Plane numbers (as files carry them, 1-based) the groups span.
    pub first_plane: u32,
    pub last_plane: u32,
    /// RAWs a highlight group: 4 (the owner's decision) or 1.
    pub shots: u8,
    /// An exposure ladder (survey N13): up to two more highlight groups,
    /// each shorter than the one before, taken in the same visit after the
    /// first. Omitted when there are none, so older hosts and manifests read
    /// as before; a host takes them only with `highlight_ladder`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub shorter: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub shortest: Option<u64>,
    /// Survey N16: when the PC's checker finds a plane's shortest highlight
    /// group still pinned, take one more group at a shorter shutter (two
    /// stops, from the camera's list), between planes, through the approach
    /// as a retake is. Needs error correction (the checker's answers).
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub react: bool,
}

impl Highlight {
    /// A ladder's first rung only: `shutter`, every `every` planes.
    pub fn single(shutter: u64, every: u16, first_plane: u32, last_plane: u32, shots: u8) -> Self {
        Self {
            shutter,
            every,
            first_plane,
            last_plane,
            shots,
            shorter: None,
            shortest: None,
            react: false,
        }
    }
    /// The highlight groups' shutters in the order they are taken (the
    /// first, then the shorter ones).
    pub fn shutters(&self) -> impl Iterator<Item = u64> + '_ {
        std::iter::once(self.shutter)
            .chain(self.shorter)
            .chain(self.shortest)
    }
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.shortest.is_none() || self.shorter.is_some(),
            "The shortest highlight group needs a shorter one before it"
        );
        ensure!(
            (1..=16).contains(&self.every),
            "Highlight groups come every 1 to 16 planes"
        );
        ensure!(
            self.first_plane >= 1 && self.last_plane >= self.first_plane,
            "Highlight groups need a first and last plane"
        );
        ensure!(
            matches!(self.shots, 1 | 4),
            "A highlight group is one or four RAWs"
        );
        ensure!(self.shutter != 0, "Choose the highlight groups' shutter");
        let seconds: Vec<Option<f64>> = self
            .shutters()
            .map(crate::timing::shutter_seconds)
            .collect();
        ensure!(
            seconds.len() == 1 || seconds.iter().all(Option::is_some),
            "A ladder's highlight groups need timed shutters"
        );
        ensure!(
            seconds.windows(2).all(|w| w[1] < w[0]),
            "Each highlight group of a ladder is shorter than the one before"
        );
        Ok(())
    }
    /// Whether plane `plane` (1-based) takes a highlight group.
    pub fn applies(&self, plane: u64) -> bool {
        let (first, last) = (u64::from(self.first_plane), u64::from(self.last_plane));
        (first..=last).contains(&plane) && (plane - first).is_multiple_of(u64::from(self.every))
    }
}

/// Focus units a subject outline's reference focus may lie outside the
/// planes of the run that records it (`strehl_core::subject::
/// OUTLINE_FOCUS_MARGIN`, the engine's and desktop's side; the reasons are
/// there): 22 outlines drawn for their own framing lay 0 to 698 units
/// outside, three from an earlier session 24 306 to 39 988.
pub const SUBJECT_FOCUS_MARGIN: u16 = 2000;

/// The subject outline a capture's `manifest.json` records (`plan.subject`)
/// for the readers on the PC: `Ok(None)` when it records none (or one that
/// does not parse or validate), `Err` with the reason when the outline was
/// drawn for another framing ([`Subject::fits_positions`] against the
/// manifest's `focus_positions`, else the plan's start and end). Manifests
/// written before the host checked carry such outlines (M1, E1).
pub fn manifest_subject(
    manifest: &serde_json::Value,
) -> std::result::Result<Option<Subject>, String> {
    let Ok(subject) = serde_json::from_value::<Subject>(manifest["plan"]["subject"].clone()) else {
        return Ok(None);
    };
    if subject.validate().is_err() {
        return Ok(None);
    }
    let as_focus = |v: &serde_json::Value| v.as_u64().and_then(|p| u16::try_from(p).ok());
    let mut positions: Vec<u16> = manifest["focus_positions"]
        .as_array()
        .map(|a| a.iter().filter_map(as_focus).collect())
        .unwrap_or_default();
    if positions.is_empty() {
        positions.extend(as_focus(&manifest["plan"]["start"]));
        positions.extend(as_focus(&manifest["plan"]["end"]));
        // Both 0: marks never set, which say nothing about the planes.
        positions.retain(|&p| p != 0);
    }
    subject.fits_positions(&positions)?;
    Ok(Some(subject))
}

/// The subject: outer rings and holes (even-odd), normalised to the
/// sensor's active area (live view shows that same area), at most
/// [`Subject::MAX_POINTS`] points a ring (`strehl_edit`'s polygon limit),
/// with where it was drawn and how it was made.
#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct Subject {
    pub rings: Vec<Vec<[f32; 2]>>,
    /// The focus position the outline was drawn or found at.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub reference_focus: Option<u16>,
    /// Magnification change per focus unit, in parts per million, to map
    /// the outline to other planes (the weevil reads about -13).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub rate_ppm: Option<f32>,
    /// "manual", "box" or "auto", with the automatic settings and strokes.
    #[serde(default)]
    pub provenance: serde_json::Value,
}

impl Subject {
    pub const MAX_RINGS: usize = 64;
    pub const MAX_POINTS: usize = 256;

    pub fn validate(&self) -> Result<()> {
        ensure!(
            (1..=Self::MAX_RINGS).contains(&self.rings.len()),
            "A subject has 1 to {} rings",
            Self::MAX_RINGS
        );
        for ring in &self.rings {
            ensure!(
                (3..=Self::MAX_POINTS).contains(&ring.len()),
                "A subject's ring has 3 to {} points",
                Self::MAX_POINTS
            );
            ensure!(
                ring.iter()
                    .flatten()
                    .all(|v| v.is_finite() && (-0.001..=1.001).contains(v)),
                "A subject's points lie within the frame"
            );
        }
        if let Some(rate) = self.rate_ppm {
            ensure!(
                rate.is_finite() && rate.abs() <= 10_000.0,
                "Invalid magnification rate"
            );
        }
        Ok(())
    }

    /// Whether this outline can belong to a run whose planes are
    /// `positions`: `Err` with the reason when it was drawn more than
    /// [`SUBJECT_FOCUS_MARGIN`] units outside them (another framing's
    /// outline left in the plan: fix round 2 of 2026-12-09, M1 and E1
    /// carried the butterfly's from 46 hours before). An outline without a
    /// reference focus, or a run without positions, cannot be judged.
    pub fn fits_positions(&self, positions: &[u16]) -> std::result::Result<(), String> {
        let (Some(at), Some(&lo), Some(&hi)) = (
            self.reference_focus,
            positions.iter().min(),
            positions.iter().max(),
        ) else {
            return Ok(());
        };
        let outside = lo.saturating_sub(at).max(at.saturating_sub(hi));
        if outside > SUBJECT_FOCUS_MARGIN {
            Err(format!(
                "the subject outline was drawn at focus {at}, {outside} units outside this run's planes ({lo} to {hi}; at most {SUBJECT_FOCUS_MARGIN}): it belongs to another framing"
            ))
        } else {
            Ok(())
        }
    }

    /// The rectangle around every ring, at least 5 % a side: the subject
    /// box older clients and the camera's magnifier use.
    pub fn bounding_box(&self) -> Roi {
        let (mut x0, mut y0, mut x1, mut y1) = (1.0f32, 1.0f32, 0.0f32, 0.0f32);
        for [x, y] in self.rings.iter().flatten() {
            x0 = x0.min(*x);
            y0 = y0.min(*y);
            x1 = x1.max(*x);
            y1 = y1.max(*y);
        }
        let (x0, y0) = (x0.clamp(0.0, 0.95), y0.clamp(0.0, 0.95));
        let width = (x1.clamp(0.0, 1.0) - x0).max(0.05).min(1.0 - x0);
        let height = (y1.clamp(0.0, 1.0) - y0).max(0.05).min(1.0 - y0);
        Roi {
            x: x0,
            y: y0,
            width,
            height,
        }
    }
}

impl Default for Plan {
    fn default() -> Self {
        Self {
            start: 0,
            end: 0,
            step: 1,
            settle_ms: 500,
            approach: 128,
            capture_timeout_s: 120,
            subject: None,
            highlight: None,
        }
    }
}

impl Plan {
    pub fn validate(&self) -> Result<()> {
        if let Some(subject) = &self.subject {
            subject.validate()?;
        }
        if let Some(highlight) = &self.highlight {
            highlight.validate()?;
        }
        ensure!(
            self.step > 0,
            "Step must be at least one camera command unit"
        );
        ensure!(
            (100..=30000).contains(&self.settle_ms),
            "Settle time must be 100–30000 ms"
        );
        ensure!(
            (5..=3600).contains(&self.capture_timeout_s),
            "Exposure timeout must be 5–3600 seconds"
        );
        ensure!(
            (1..=4096).contains(&self.approach),
            "Approach must be 1–4096 units"
        );
        self.prestart()?;
        Ok(())
    }
    pub fn direction(&self) -> i32 {
        if self.end >= self.start { 1 } else { -1 }
    }
    pub fn prestart(&self) -> Result<u16> {
        let target = i32::from(self.start) - self.direction() * i32::from(self.approach);
        ensure!(
            (0..=65535).contains(&target),
            "Start is too close to the lens limit for the approach distance; shorten Approach or move the start mark"
        );
        Ok(target as u16)
    }
    pub fn positions(&self) -> Result<Vec<u16>> {
        self.validate()?;
        let distance = self.start.abs_diff(self.end) as u32;
        let mut positions = Vec::with_capacity((distance / u32::from(self.step) + 2) as usize);
        let mut offset = 0u32;
        while offset < distance {
            positions.push((i32::from(self.start) + self.direction() * offset as i32) as u16);
            offset += u32::from(self.step);
        }
        positions.push(self.end);
        Ok(positions)
    }
}

#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct Roi {
    pub x: f32,
    pub y: f32,
    pub width: f32,
    pub height: f32,
}
impl Roi {
    pub fn subject() -> Self {
        Self {
            x: 0.1,
            y: 0.1,
            width: 0.8,
            height: 0.8,
        }
    }
    pub fn valid(self) -> bool {
        [self.x, self.y, self.width, self.height]
            .iter()
            .all(|v| v.is_finite())
            && self.x >= 0.0
            && self.y >= 0.0
            && self.width >= 0.05
            && self.height >= 0.05
            && self.x + self.width <= 1.001
            && self.y + self.height <= 1.001
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Phase {
    Disconnected,
    Connecting,
    Ready,
    Moving,
    Scanning,
    Capturing,
    Paused,
    Complete,
    Stopped,
    Fault,
    Recovering,
    Disconnecting,
}
impl Phase {
    pub fn active(&self) -> bool {
        matches!(
            self,
            Self::Connecting
                | Self::Moving
                | Self::Scanning
                | Self::Capturing
                | Self::Paused
                | Self::Disconnecting
                | Self::Recovering
        )
    }
    pub fn can_edit(&self) -> bool {
        matches!(self, Self::Ready | Self::Complete | Self::Stopped)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn outline(reference: Option<u16>) -> Subject {
        Subject {
            rings: vec![vec![[0.1, 0.1], [0.9, 0.1], [0.5, 0.9]]],
            reference_focus: reference,
            rate_ppm: Some(-12.0),
            provenance: serde_json::Value::Null,
        }
    }

    /// Fix round 2 of 2026-12-09: the butterfly's outline (drawn at 22642)
    /// does not belong to M1's planes (62505 to 62895); one drawn among or
    /// beside a run's planes does; one without a reference cannot be judged.
    #[test]
    fn an_outline_from_another_framing_does_not_fit() {
        let m1: Vec<u16> = (0..31).map(|i| 62505 + 13 * i).collect();
        let why = outline(Some(22642)).fits_positions(&m1).unwrap_err();
        assert!(why.contains("22642") && why.contains("39863"), "{why}");
        assert!(outline(Some(62700)).fits_positions(&m1).is_ok());
        assert!(
            outline(Some(60505)).fits_positions(&m1).is_ok(),
            "at the margin"
        );
        assert!(outline(Some(60504)).fits_positions(&m1).is_err());
        assert!(outline(Some(64895)).fits_positions(&m1).is_ok());
        assert!(outline(Some(64896)).fits_positions(&m1).is_err());
        assert!(outline(None).fits_positions(&m1).is_ok());
        assert!(outline(Some(1)).fits_positions(&[]).is_ok());
    }

    /// The manifest reader: M1's shape refused, the butterfly's own capture
    /// read, a manifest without a subject or positions as before.
    #[test]
    fn a_manifest_subject_is_read_only_for_its_own_planes() {
        let manifest = |subject: &Subject, positions: serde_json::Value| {
            serde_json::json!({"plan":{"start":62505,"end":62895,"step":13,"subject":subject},
                "focus_positions":positions})
        };
        let butterfly = outline(Some(22642));
        let m1 = manifest(&butterfly, serde_json::json!([62505, 62700, 62895]));
        assert!(manifest_subject(&m1).is_err());
        let own = manifest(&butterfly, serde_json::json!([22265, 22642, 23045]));
        assert_eq!(manifest_subject(&own), Ok(Some(butterfly.clone())));
        // No positions: the plan's start and end (here M1's) decide.
        let bare = manifest(&butterfly, serde_json::Value::Null);
        assert!(manifest_subject(&bare).is_err());
        // Unset marks (0, 0) and no positions: nothing to judge by.
        let mut unset = bare.clone();
        unset["plan"]["start"] = serde_json::json!(0);
        unset["plan"]["end"] = serde_json::json!(0);
        assert_eq!(manifest_subject(&unset), Ok(Some(butterfly.clone())));
        assert_eq!(
            manifest_subject(&serde_json::json!({"plan":{"start":1,"end":2,"step":1}})),
            Ok(None)
        );
        let mut broken = m1.clone();
        broken["plan"]["subject"]["rings"] = serde_json::json!([[[0.1, 0.1]]]);
        assert_eq!(manifest_subject(&broken), Ok(None));
    }

    #[test]
    fn directional_endpoints_and_short_last_interval() {
        let mut p = Plan {
            start: 60000,
            end: 60010,
            step: 3,
            ..Plan::default()
        };
        assert_eq!(p.positions().unwrap(), [60000, 60003, 60006, 60009, 60010]);
        p.start = 60010;
        p.end = 60000;
        assert_eq!(p.positions().unwrap(), [60010, 60007, 60004, 60001, 60000]);
        assert_eq!(p.prestart().unwrap(), 60138);
    }
    #[test]
    fn no_clamping_overflow_or_zero_steps() {
        let mut p = Plan {
            start: 300,
            end: 300,
            ..Plan::default()
        };
        assert_eq!(p.positions().unwrap(), [300]);
        p.step = 0;
        assert!(p.positions().is_err());
        p.step = 1;
        p.start = 0;
        assert!(p.positions().is_err());
        p.start = 65535;
        p.end = 65530;
        assert!(p.positions().is_err());
        p.approach = 0;
        assert!(p.positions().is_err());
    }
}
