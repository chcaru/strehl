//! Frontier plan P4 step 1: what was done with each four-shot group, said
//! in one line at the end of the render and kept per group beside its
//! outputs (no change to pixels).
//!
//! The line (`four-shot groups :`, after the stillness line): groups
//! assembled from four shots, rebuilt from measured positions (by members
//! used) and folded as one shot; the refusals by kind; how many were placed
//! from their own windows ([`super::OFFSETS_ENV`]); and the rms of the
//! members' sub-photosite residuals down and across over the measured
//! groups.
//!
//! The record (`<output stem>.four-shot-groups.json` beside the render's
//! `--out`, schema [`RECORD_VERSION`]): one entry per group, in frame order.
//! Version 2 (lane p4a's rework) adds, for a stillness trace: each member's
//! `sigma` (stated uncertainty of its position) and `captured_unix_ms`, the
//! witness's `pair_members`, and the windows' `sigma`, `reason`,
//! `windows_used` and per-window `fits`; nothing of version 1 changed.
//! Every field is documented on [`GroupRecord`]; positions are photosites
//! in the group check's convention (member `k`'s photosite `p + position`
//! sees what member 1's `p` sees: `x` across, `y` down).
use super::*;
use strehl_core::pixel_shift_windows as windows;

/// The record file's schema version. Fields are only ever added.
pub const RECORD_VERSION: u32 = 2;

/// What the stack did with a group.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Verdict {
    /// The gate passed it: assembled from four shots at the gather.
    Assembled,
    /// Taken by N11 (refused by the gate, or every group under
    /// `measured`), between the decode and the assembly; a finished render
    /// has none left.
    Pending,
    /// Refused and rebuilt from measured positions (N11).
    Rebuilt,
    /// Folded as member 1 alone (one shot).
    OneShot,
}

impl Verdict {
    pub fn name(self) -> &'static str {
        match self {
            Self::Assembled => "assembled",
            Self::Pending => "pending",
            Self::Rebuilt => "rebuilt",
            Self::OneShot => "one shot",
        }
    }
}

/// One member's measured placement against member 1.
#[derive(Clone, Copy, Debug)]
pub struct MemberRecord {
    /// Integer offset `[x, y]`.
    pub offset: (isize, isize),
    /// Sub-photosite residual `[x, y]` (`NaN` when not measured).
    pub residual: [f64; 2],
    /// Structure factor of the witness's fit (1 for a windowed position).
    pub structure: f64,
    /// Spread over the windows `[x, y]`, when placed from windows.
    pub spread: Option<[f64; 2]>,
    /// Flux over member 1's.
    pub gain: f64,
    /// Stated uncertainty (one standard deviation) of `offset + residual`,
    /// `[x, y]`: the windows' own ([`windows::MemberPosition::sigma`]) for a
    /// windowed position, else [`windows::witness_sigma`] (none when the
    /// fit is not measurable). Added in version 2.
    pub sigma: Option<[f64; 2]>,
    /// When the host had this member's file: the binding event's `unix_ms`
    /// less the camera's seconds after it (`camera_reply` per-file `seconds`
    /// against `camera_seconds`; DERIVED, to the millisecond), or the
    /// event's time where the reply lacks them. Differences between
    /// members give the intervals within a group. Added in version 2.
    pub captured_unix_ms: Option<u64>,
}

/// One group's record.
#[derive(Clone, Debug)]
pub struct GroupRecord {
    /// The frame index the stack folds the group as.
    pub frame: usize,
    /// The capture's plane number, group id and focus target.
    pub plane: Option<u64>,
    pub group_id: Option<String>,
    pub target: Option<u64>,
    /// When the capture recorded member 1 (`events.jsonl` `unix_ms`).
    pub captured_unix_ms: Option<u64>,
    /// When the host had each member's file, 1-4 ([`file_times`]); empty
    /// when the group's files are unknown.
    pub members_unix_ms: Vec<Option<u64>>,
    /// Member 1's file.
    pub member1: PathBuf,
    /// `witness` or `windows`: which measurement the gate judged.
    pub measured_by: &'static str,
    /// Members 2-4 (empty for a group never measured).
    pub members: Vec<MemberRecord>,
    /// The green witness: each pair's whole-group shift `[x, y]` and its
    /// local disagreement at p99, photosites.
    pub witness_pair_shift: Option<[[f64; 2]; 2]>,
    pub witness_local_px: Option<f64>,
    /// The members (0-based) of each witness pair, in `pair_shift`'s order:
    /// pair `[a, b]`'s shift reads `position_b - position_a`. Added in
    /// version 2.
    pub witness_pair_members: Option<[[usize; 2]; 2]>,
    /// What the windows measured, when they were asked.
    pub windows: Option<std::sync::Arc<WindowRemeasure>>,
    pub verdict: Verdict,
    /// The gate's reason (none for an assembled group).
    pub reason: Option<String>,
    /// Assembled with the members' residuals compensated to first order.
    pub compensated: bool,
    /// Shots whose light the plane carries.
    pub members_used: usize,
    /// A rebuilt plane's variance over an assembled plane's (an exactly
    /// assembled plane's: its green noise over the nominal places').
    pub variance_scale: Option<f32>,
    /// P4 steps 3-5, under `STREHL_PIXEL_SHIFT_ASSEMBLY=exact`: what the
    /// exact assembly did, or why it did not take the group.
    pub exact: Option<super::exact::ExactRecord>,
}

impl GroupRecord {
    pub(crate) fn new(frame: usize, member1: &Path, info: Option<&GroupInfo>) -> Self {
        Self {
            frame,
            plane: info.map(|i| i.plane),
            group_id: info.map(|i| i.group_id.clone()),
            target: info.and_then(|i| i.target),
            captured_unix_ms: info.and_then(|i| i.captured_unix_ms),
            members_unix_ms: info.map(|i| i.members_unix_ms.clone()).unwrap_or_default(),
            member1: member1.to_path_buf(),
            measured_by: "witness",
            members: Vec::new(),
            witness_pair_shift: None,
            witness_local_px: None,
            witness_pair_members: None,
            windows: None,
            verdict: Verdict::OneShot,
            reason: None,
            compensated: false,
            members_used: 1,
            variance_scale: None,
            exact: None,
        }
    }

    /// Fill the measurement the gate judged.
    pub(crate) fn measured(
        &mut self,
        m: &GroupMeasurement,
        windows: Option<std::sync::Arc<WindowRemeasure>>,
    ) {
        let used = windows.as_ref().is_some_and(|w| w.used);
        self.measured_by = if used { "windows" } else { "witness" };
        let c = &m.check;
        let times = self.members_unix_ms.clone();
        self.members = (1..4)
            .map(|k| {
                let placed = windows
                    .as_ref()
                    .filter(|w| w.used)
                    .map(|w| &w.placement.members[k - 1]);
                MemberRecord {
                    offset: c.offsets[k],
                    residual: c.residual[k],
                    structure: c.precision[k],
                    spread: placed.map(|p| p.spread),
                    gain: c.gains[k],
                    sigma: match placed {
                        Some(p) => Some(p.sigma).filter(|s| s.iter().all(|v| v.is_finite())),
                        None => windows::witness_sigma(c.residual[k], c.precision[k]),
                    },
                    captured_unix_ms: times.get(k).copied().flatten(),
                }
            })
            .collect();
        self.witness_pair_shift = m.witness.as_ref().map(|w| w.pair_shift);
        self.witness_local_px = m.witness.as_ref().map(|w| w.local_px);
        self.witness_pair_members = m.witness.as_ref().map(|w| w.pair_members);
        self.windows = windows;
    }

    fn json(&self) -> Value {
        let finite = |v: f64| v.is_finite().then_some(v);
        json!({
            "frame": self.frame,
            "plane": self.plane,
            "group_id": self.group_id,
            "target": self.target,
            "captured_unix_ms": self.captured_unix_ms,
            // Member 1's own time on the members' clock (version 2, added
            // in review): `captured_unix_ms` above is the binding event's,
            // which on a four-shot group is when the last member arrived,
            // so members 2-4's times fall before it.
            "member1_captured_unix_ms": self.members_unix_ms.first().copied().flatten(),
            "member1": self.member1,
            "measured_by": self.measured_by,
            "members": self.members.iter().enumerate().map(|(i, m)| json!({
                "member": i + 2,
                "offset": [m.offset.0, m.offset.1],
                "residual": m.residual.map(finite),
                "position": [
                    finite(m.offset.0 as f64 + m.residual[0]),
                    finite(m.offset.1 as f64 + m.residual[1]),
                ],
                "structure": finite(m.structure),
                "spread": m.spread.map(|s| s.map(finite)),
                "gain": finite(m.gain),
                "sigma": m.sigma.map(|s| s.map(finite)),
                "captured_unix_ms": m.captured_unix_ms,
            })).collect::<Vec<_>>(),
            "witness": self.witness_pair_shift.map(|p| json!({
                "pair_shift": p.map(|s| s.map(finite)),
                "local_px": self.witness_local_px.and_then(finite),
                "pair_members": self.witness_pair_members,
            })),
            "windows": self.windows.as_ref().map(|w| json!({
                "used": w.used,
                "witness_reason": w.witness_reason,
                // The witness run again at the windows' offsets, as measured
                // (the gate's pair test reads these under `windows`; under
                // `windows-first` it reads the windows' pair differences).
                "witness_pair_shift_at_windows_offsets": w.replacement.as_ref()
                    .and_then(|r| r.witness.as_ref())
                    .map(|x| x.pair_shift.map(|s| s.map(finite))),
                "windows": w.placement.windows,
                "level_dn": finite(w.placement.level_dn),
                "members": w.placement.members.iter().map(|p| json!({
                    "position": p.position.map(finite),
                    "spread": p.spread.map(finite),
                    "gain": finite(p.gain),
                    "accepted": p.accepted,
                    "sigma": p.sigma.map(finite),
                    "reason": p.reason,
                    "windows_used": p.windows_used,
                })).collect::<Vec<_>>(),
                // Per window (the order of `windows`), members 2-4.
                "fits": w.placement.fits.iter().map(|f| f.iter().map(|m| m.map(|m| json!({
                    "position": m.position.map(finite),
                    "se": m.se.map(finite),
                    "used": m.used,
                }))).collect::<Vec<_>>()).collect::<Vec<_>>(),
            })),
            "verdict": self.verdict.name(),
            "reason": self.reason,
            "compensated": self.compensated,
            "members_used": self.members_used,
            "variance_scale": self.variance_scale,
            "exact": self.exact.as_ref().map(super::exact::ExactRecord::json),
        })
    }
}

/// A recorded group's place in the capture.
#[derive(Clone, Debug)]
pub(crate) struct GroupInfo {
    pub plane: u64,
    pub group_id: String,
    pub target: Option<u64>,
    pub captured_unix_ms: Option<u64>,
    /// When the host had each member's file ([`file_times`]), in member
    /// order.
    pub members_unix_ms: Vec<Option<u64>>,
}

/// Per file name (`response.files[].name`) in the capture journal's
/// events: the binding event's `unix_ms`, and when the host had the file
/// (that time less the camera's seconds after the file: `camera_reply`'s
/// per-file `seconds` from the capture command against the group's
/// `camera_seconds`; the event's time where the reply lacks them).
fn file_times(events: &[Value]) -> (HashMap<String, u64>, HashMap<String, u64>) {
    let mut at: HashMap<String, u64> = HashMap::new();
    let mut ready: HashMap<String, u64> = HashMap::new();
    for e in events {
        let Some(ms) = e["unix_ms"].as_u64() else {
            continue;
        };
        let response = &e["data"]["response"];
        let total = response["camera_seconds"].as_f64();
        let seconds: HashMap<&str, f64> = response["camera_reply"]["files"]
            .as_array()
            .map(|a| {
                a.iter()
                    .filter_map(|f| Some((f["path"].as_str()?, f["seconds"].as_f64()?)))
                    .collect()
            })
            .unwrap_or_default();
        let Some(files) = response["files"].as_array() else {
            continue;
        };
        for f in files {
            let Some(name) = f["name"].as_str() else {
                continue;
            };
            at.entry(name.to_string()).or_insert(ms);
            let after = f["path"]
                .as_str()
                .and_then(|p| seconds.get(p))
                .zip(total)
                .map(|(s, t)| t - s)
                .filter(|d| (0.0..3600.0).contains(d));
            let t = match after {
                Some(d) => ms.saturating_sub((d * 1000.0).round() as u64),
                None => ms,
            };
            ready.entry(name.to_string()).or_insert(t);
        }
    }
    (at, ready)
}

/// Each base group's [`GroupInfo`] by the path the stack folds it as.
pub(crate) fn group_info(dir: &Path, base: &[RecordedGroup]) -> HashMap<PathBuf, GroupInfo> {
    // When the capture recorded each file (the event's `unix_ms`).
    let (at, ready) = jsonl(&dir.join("events.jsonl"))
        .map(|e| file_times(&e))
        .unwrap_or_default();
    base.iter()
        .filter_map(|g| {
            let f = g.files.iter().find(|f| f.durable).or(g.files.first())?;
            let first = g.files.first()?;
            Some((
                f.path.clone(),
                GroupInfo {
                    plane: g.plane,
                    group_id: g.group_id.clone(),
                    target: g.target,
                    captured_unix_ms: at.get(&first.name).copied(),
                    members_unix_ms: g
                        .files
                        .iter()
                        .map(|f| ready.get(&f.name).copied())
                        .collect(),
                },
            ))
        })
        .collect()
}

/// The kind of a gate reason, as the line counts it.
pub(crate) fn kind(reason: &str) -> &'static str {
    if reason.contains("do not cover the four CFA parities") {
        "offsets do not cover the four CFA parities"
    } else if reason.contains("misregistered") {
        "witness pairs misregistered"
    } else if reason.contains("disagree locally") {
        "witness tiles disagree locally"
    } else if reason.contains("unmeasurable") {
        "offsets unmeasurable"
    } else if reason.contains("leave the sensor") {
        "shifted photosites leave the sensor"
    } else if reason.contains("black or white level") {
        "members disagree in level"
    } else if reason.contains("members differ in light") {
        // `pixel_shift_cmd::GAIN_BOUND`, with the gain term on.
        "members differ in light"
    } else if reason.contains("comparison arm") {
        "comparison arm"
    } else {
        "other"
    }
}

/// The record path for a render whose output is `out`.
pub fn record_path(out: &Path) -> PathBuf {
    out.with_extension("four-shot-groups.json")
}

impl StackGroups {
    /// Update frame `index`'s record (made on first use).
    pub(crate) fn record(&self, index: usize, path: &Path, f: impl FnOnce(&mut GroupRecord)) {
        let mut records = self.records.lock().unwrap();
        let r = records
            .entry(index)
            .or_insert_with(|| GroupRecord::new(index, path, self.info.get(path)));
        f(r);
    }

    /// Every group's record, in frame order.
    pub fn records(&self) -> Vec<GroupRecord> {
        self.records.lock().unwrap().values().cloned().collect()
    }

    /// The render's four-shot line (`None` when no group was recorded).
    pub fn groups_line(&self) -> Option<String> {
        let records = self.records();
        if records.is_empty() {
            return None;
        }
        let count = |v: Verdict| records.iter().filter(|r| r.verdict == v).count();
        let mut rebuilt: BTreeMap<std::cmp::Reverse<usize>, usize> = BTreeMap::new();
        for r in records.iter().filter(|r| r.verdict == Verdict::Rebuilt) {
            *rebuilt
                .entry(std::cmp::Reverse(r.members_used))
                .or_default() += 1;
        }
        let mut kinds: BTreeMap<&str, usize> = BTreeMap::new();
        for r in &records {
            if let Some(reason) = &r.reason {
                *kinds.entry(kind(reason)).or_default() += 1;
            }
        }
        let mut kinds: Vec<(&str, usize)> = kinds.into_iter().collect();
        kinds.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
        // Members' residuals over the groups measured on a covering lattice.
        let (mut sx, mut sy, mut n, mut groups) = (0f64, 0f64, 0usize, 0usize);
        for r in &records {
            let usable = r.members.len() == 3
                && r.members.iter().all(|m| {
                    m.structure > crate::measured_assembly::MEASURED
                        && m.residual.iter().all(|v| v.is_finite())
                });
            if !usable {
                continue;
            }
            groups += 1;
            for m in &r.members {
                sx += m.residual[0] * m.residual[0];
                sy += m.residual[1] * m.residual[1];
                n += 1;
            }
        }
        let compensated = records
            .iter()
            .filter(|r| r.verdict == Verdict::Assembled && r.compensated)
            .count();
        let exactly = records
            .iter()
            .filter(|r| r.verdict == Verdict::Assembled && r.exact.as_ref().is_some_and(|e| e.used))
            .count();
        let windows = records
            .iter()
            .filter(|r| r.measured_by == "windows")
            .count();
        let tried = records.iter().filter(|r| r.windows.is_some()).count();
        let mut line = format!(
            "four-shot groups: {} groups: {} assembled from four shots{}, {} rebuilt from measured positions{}, {} folded as one shot",
            records.len(),
            count(Verdict::Assembled),
            match (compensated, exactly) {
                (0, 0) => String::new(),
                (c, 0) => format!(" ({c} with residuals compensated to first order)"),
                (0, e) => format!(" ({e} exactly from where the shots landed)"),
                (c, e) => format!(
                    " ({e} exactly from where the shots landed, {c} with residuals compensated to first order)"
                ),
            },
            count(Verdict::Rebuilt),
            if rebuilt.is_empty() {
                String::new()
            } else {
                format!(
                    " ({})",
                    rebuilt
                        .iter()
                        .map(|(k, v)| format!("{v} from {} shots", k.0))
                        .collect::<Vec<_>>()
                        .join(", ")
                )
            },
            count(Verdict::OneShot) + count(Verdict::Pending),
        );
        if !kinds.is_empty() {
            line.push_str(&format!(
                "; refused: {}",
                kinds
                    .iter()
                    .map(|(k, v)| format!("{v} {k}"))
                    .collect::<Vec<_>>()
                    .join(", ")
            ));
        }
        // P4: why the exact assembly did not take a group, by kind.
        let mut fell: BTreeMap<&str, usize> = BTreeMap::new();
        for r in &records {
            if let Some(why) = r.exact.as_ref().and_then(|e| e.fallback.as_deref()) {
                *fell.entry(super::exact::fallback_kind(why)).or_default() += 1;
            }
        }
        let measured = records
            .iter()
            .filter(|r| r.exact.as_ref().is_some_and(|e| e.windows_measured))
            .count();
        if measured > 0 {
            line.push_str(&format!(
                "; {measured} groups measured from their windows for the exact assembly"
            ));
        }
        if !fell.is_empty() {
            let mut fell: Vec<(&str, usize)> = fell.into_iter().collect();
            fell.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
            line.push_str(&format!(
                "; not assembled exactly ({}=exact): {}",
                crate::measured_assembly::ENV,
                fell.iter()
                    .map(|(k, v)| format!("{v} {k}"))
                    .collect::<Vec<_>>()
                    .join(", ")
            ));
        }
        if tried > 0 {
            line.push_str(&format!(
                "; {windows} of {tried} the witness could not place placed from their own windows ({OFFSETS_ENV}=windows)"
            ));
        }
        if n > 0 {
            line.push_str(&format!(
                "; members' residuals {:.3} / {:.3} photosite rms down / across over {groups} groups",
                (sy / n as f64).sqrt(),
                (sx / n as f64).sqrt()
            ));
        }
        Some(line)
    }

    /// Write the per-group record (see the module) for a render whose
    /// output is `out`; returns its path.
    pub fn write_records(&self, dir: &Path, out: &Path) -> Result<PathBuf> {
        let path = record_path(out);
        let mut doc = json!({
            "version": RECORD_VERSION,
            "capture": dir,
            "offsets_mode": self.offsets.name(),
            "residual_mode": format!("{:?}", self.residual),
            "assembly_mode": self.assembly.name(),
            "groups": self.records().iter().map(GroupRecord::json).collect::<Vec<_>>(),
        });
        name_repairs(&mut doc);
        crate::merge_cmd::coarse_evidence::name_in_record(&mut doc);
        crate::merge_cmd::pits::name_in_record(&mut doc);
        std::fs::write(&path, serde_json::to_string_pretty(&doc)? + "\n")
            .with_context(|| path.display().to_string())?;
        Ok(path)
    }
}

/// Which repairs of the frames' own samples this render was asked for: one
/// field for each of `STREHL_SITE_HITS` and `STREHL_HOT_SITES`, only when it
/// is on, so that every other record is unchanged. The setting, not what
/// came of it: the log says that.
fn name_repairs(doc: &mut Value) {
    if matches!(crate::site_hits::active(), Ok(true)) {
        doc["site_hits"] = json!("reject");
    }
    if crate::hot_sites::requested() {
        doc["hot_sites"] = json!("stack");
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The record names each repair of the samples only when it is on.
    #[test]
    fn the_record_names_the_repairs_that_are_on_and_no_others() {
        let named = || {
            let mut doc = json!({"version": RECORD_VERSION});
            name_repairs(&mut doc);
            doc
        };
        let hot = |f: &dyn Fn() -> Value| crate::hot_sites::with_identity("map", f);
        assert_eq!(named(), json!({"version": 2}));
        assert_eq!(
            crate::site_hits::with_reject_keys(named),
            json!({"version": 2, "site_hits": "reject"})
        );
        assert_eq!(hot(&named), json!({"version": 2, "hot_sites": "stack"}));
        assert_eq!(
            hot(&|| crate::site_hits::with_reject_keys(named)),
            json!({"version": 2, "site_hits": "reject", "hot_sites": "stack"})
        );
    }

    /// The file a render writes names all three trial settings, those of the
    /// samples and that of the merge.
    #[test]
    fn the_written_record_names_all_three_trial_settings() {
        let dir = std::env::temp_dir().join(format!("strehl-record-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let groups = crate::pixel_shift_cmd::tests::passing_stack_of(&std::array::from_fn(|k| {
            dir.join(format!("f{k}.ARW"))
        }));
        let written = || -> Value {
            let path = groups.write_records(&dir, &dir.join("out.tiff")).unwrap();
            serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap()
        };
        let named = |doc: &Value| {
            ["site_hits", "hot_sites", "coarse_evidence"].map(|k| doc.get(k).is_some())
        };
        assert_eq!(named(&written()), [false; 3]);
        let all = crate::hot_sites::with_identity("map", || {
            crate::site_hits::with_reject_keys(|| {
                crate::merge_cmd::coarse_evidence::with_rule(written)
            })
        });
        assert_eq!(named(&all), [true; 3]);
        let _ = std::fs::remove_dir_all(&dir);
    }

    /// Per-member capture times from the journal's shape (as the frontier
    /// round's product stack records it): the event's time less the
    /// camera's seconds after each file; the event's time without them.
    #[test]
    fn member_times_come_from_the_cameras_seconds() {
        let e = json!({"unix_ms": 10_000u64, "data": {"response": {
            "camera_seconds": 11.0,
            "camera_reply": {"files": [
                {"path": "/r/g-01.ARW", "seconds": 3.25},
                {"path": "/r/g-02.ARW", "seconds": 5.75},
                {"path": "/r/g-03.ARW", "seconds": 8.25},
                {"path": "/r/g-04.ARW", "seconds": 11.0},
            ]},
            "files": [
                {"name": "f1.ARW", "path": "/r/g-01.ARW"},
                {"name": "f2.ARW", "path": "/r/g-02.ARW"},
                {"name": "f3.ARW", "path": "/r/g-03.ARW"},
                {"name": "f4.ARW", "path": "/r/g-04.ARW"},
                {"name": "f5.ARW", "path": "/r/unknown.ARW"},
            ],
        }}});
        let (at, ready) = file_times(&[e]);
        assert_eq!(at["f1.ARW"], 10_000);
        assert_eq!(at["f4.ARW"], 10_000);
        assert_eq!(ready["f1.ARW"], 2_250);
        assert_eq!(ready["f2.ARW"], 4_750);
        assert_eq!(ready["f3.ARW"], 7_250);
        assert_eq!(ready["f4.ARW"], 10_000);
        assert_eq!(ready["f5.ARW"], 10_000);
    }

    /// Lane p4a's rework, item 5: what a stillness trace needs is in the
    /// record (version 2): every member's capture time and stated
    /// uncertainty (the witness model for a witness-measured group, none
    /// where the fit is unmeasurable), and the witness's pair members.
    /// Version 1's fields are unchanged.
    #[test]
    fn the_record_carries_what_a_stillness_trace_needs() {
        let info = GroupInfo {
            plane: 7,
            group_id: "g7".into(),
            target: Some(1234),
            // The binding event's time: when the last member arrived.
            captured_unix_ms: Some(2200),
            members_unix_ms: vec![Some(1000), Some(1400), Some(1800), Some(2200)],
        };
        let mut r = GroupRecord::new(3, Path::new("m1.ARW"), Some(&info));
        let m = GroupMeasurement {
            check: GroupCheck {
                offsets: [(0, 0), (1, 0), (1, 1), (0, 1)],
                precision: [1.0, 0.95, 0.95, 0.5],
                residual: [[0.0; 2], [0.2, -0.1], [0.0, 0.3], [0.1, 0.1]],
                gains: [1.0; 4],
                parities: true,
            },
            witness: Some(WitnessSummary {
                inside: None,
                pair_shift: [[0.01, 0.02], [0.03, 0.04]],
                pair_members: [[1, 3], [0, 2]],
                tile_ratio: 1.2,
                local_px: 0.1,
                local_tiles: 3000,
            }),
            margins: [8; 4],
            levels_agree: true,
        };
        r.measured(&m, None);
        let j = r.json();
        assert_eq!(RECORD_VERSION, 2);
        let members = j["members"].as_array().unwrap();
        // Version 1's fields.
        for k in [
            "member",
            "offset",
            "residual",
            "position",
            "structure",
            "spread",
            "gain",
        ] {
            assert!(members[0].get(k).is_some(), "{k}");
        }
        assert_eq!(j["captured_unix_ms"], 2200);
        let times: Vec<u64> = members
            .iter()
            .map(|m| m["captured_unix_ms"].as_u64().unwrap())
            .collect();
        assert_eq!(times, [1400, 1800, 2200]);
        // Member 1's own time, on the same clock as members 2-4.
        assert_eq!(j["member1_captured_unix_ms"], 1000);
        // Members 2 and 3 measurable: the witness model; member 4 not.
        let s2 = members[0]["sigma"].as_array().unwrap();
        let want = windows::witness_sigma([0.2, -0.1], 0.95).unwrap();
        assert_eq!(s2[0].as_f64().unwrap(), want[0]);
        assert!(want[0] > want[1] && want[1] >= windows::WITNESS_SIGMA_FLOOR);
        assert!(members[2]["sigma"].is_null());
        assert_eq!(j["witness"]["pair_members"], json!([[1, 3], [0, 2]]));
        assert_eq!(j["measured_by"], "witness");
    }
}
