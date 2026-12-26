//! Frontier plan P4 step 2 (`STREHL_PIXEL_SHIFT_OFFSETS`): when the witness
//! measurement cannot place a group's members, measure them again from the
//! group's own structure ([`strehl_core::pixel_shift_windows`]) before the
//! gate refuses it.
//!
//! `windows-first` (unset, empty; the default since the owner's yes, lane
//! gate-windows) measures every group from its own windows first (see
//! [`OffsetsMode::WindowsFirst`]); `witness` is the explicit way back to the
//! witness measurement alone, as before. `windows`: a group
//! whose measurement failed ("offsets unmeasurable", or offsets that do not
//! cover the four CFA parities with no member measured off zero, which is
//! the sensor's fixed pattern read as the scene) is measured from ten
//! windows it chooses for itself. When every member's position is accepted
//! (spread under 0.05 photosite over at least five windows) the group's
//! measurement becomes: integer offsets the rounded positions, residuals
//! the remainders, structure 1, gains the windows' flux ratios, and the
//! green witness run again at those offsets. The gate then judges it as it
//! judges any group, and N11 rebuilds a refused one from those positions.
//! Otherwise the witness measurement stands and the windows are only
//! reported. A group the witness measured, passed or refused for what it
//! saw (a slip, misregistration, local motion), is never measured again.
//!
//! The windowed measurement is kept for the process ([`windowed`]), never in
//! the group journal: the journal keeps what the witness measured. It runs
//! where the group is measured, on the decoder thread that decoded it.
use super::*;
use strehl_core::pixel_shift_windows as windows;

/// The switch.
pub const OFFSETS_ENV: &str = "STREHL_PIXEL_SHIFT_OFFSETS";

/// Where a group's member offsets come from.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum OffsetsMode {
    /// The witness measurement alone (`witness`; the default until lane
    /// gate-windows' flip).
    Witness,
    /// The witness, and the group's own windows where the witness failed.
    Windows,
    /// Lane gate-windows (the default: unset or empty): every group
    /// measured from its own windows first; with every member placed, the gate judges those
    /// positions (integer offsets, residuals, gains) and its pair test reads
    /// the windows' pair differences instead of the witness's (whose scale
    /// reads 1.28 to 1.32 times the truth on real groups). The witness's
    /// local-tile test and every other test stand. A group the windows
    /// cannot place keeps the witness's measurement, as before.
    #[default]
    WindowsFirst,
}

impl OffsetsMode {
    /// Unset, empty or `windows-first`: [`OffsetsMode::WindowsFirst`] (the
    /// default); `witness` (the off value): [`OffsetsMode::Witness`];
    /// `windows`.
    pub fn parse(value: Option<&str>) -> Result<Self> {
        match value.map(str::trim) {
            None | Some("") | Some("windows-first") => Ok(Self::WindowsFirst),
            Some("witness") => Ok(Self::Witness),
            Some("windows") => Ok(Self::Windows),
            Some(other) => {
                anyhow::bail!(
                    "{OFFSETS_ENV}: expected witness, windows or windows-first, got {other:?}"
                )
            }
        }
    }

    pub fn from_env() -> Result<Self> {
        match std::env::var(OFFSETS_ENV) {
            Err(std::env::VarError::NotPresent) => Ok(Self::WindowsFirst),
            Err(e) => Err(e).context(OFFSETS_ENV),
            Ok(v) => Self::parse(Some(&v)),
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            Self::Witness => "witness",
            Self::Windows => "windows",
            Self::WindowsFirst => "windows-first",
        }
    }
}

/// The demotion reason of a group whose members the witness could not
/// measure.
pub(crate) const UNMEASURABLE: &str = "offsets unmeasurable (too little scene structure)";

/// Whether the witness measurement of `m` failed to place its members (as
/// opposed to measuring them and finding a fault): "offsets unmeasurable",
/// or offsets that do not cover the four parities without any member
/// measured off zero.
pub fn witness_failed(m: &GroupMeasurement, residual: ResidualMode) -> bool {
    match demotion(m, residual) {
        Some((reason, _)) => {
            reason == UNMEASURABLE || (!m.check.parities && !reason.ends_with(SLIP_WORDS))
        }
        None => false,
    }
}

impl OffsetsMode {
    /// Whether group measurement `m` is measured again from its windows:
    /// under `windows` when the witness failed to place it, under
    /// `windows-first` always, never under `witness`.
    pub fn remeasures(self, m: &GroupMeasurement, residual: ResidualMode) -> bool {
        match self {
            Self::Witness => false,
            Self::Windows => witness_failed(m, residual),
            Self::WindowsFirst => true,
        }
    }

    /// Whether this mode reads a windows replacement at all.
    pub fn reads_windows(self) -> bool {
        self != Self::Witness
    }
}

/// `windows-first`: the gate's pair test reads the windows. The replacement's
/// witness (run again at the windows' offsets) keeps its tiles and its
/// local-tile test; its pair shifts become the windows' pair differences,
/// which are the residuals' differences, so what compensation leaves of a
/// pair is the windows' own (zero to their stated sigma; their spread over
/// windows and sigma are the registration test, `windows::Settings`).
pub fn pairs_from_windows(m: &GroupMeasurement) -> GroupMeasurement {
    let mut m = m.clone();
    let r = m.check.residual;
    if let Some(w) = m.witness.as_mut() {
        for (d, &[a, b]) in w.pair_shift.iter_mut().zip(&w.pair_members) {
            *d = [r[b][0] - r[a][0], r[b][1] - r[a][1]];
        }
        if let Some(i) = w.inside.as_mut() {
            i.pair_shift = w.pair_shift;
        }
    }
    m
}

/// What the windows measured for one group.
#[derive(Clone, Debug)]
pub struct WindowRemeasure {
    pub placement: windows::Placement,
    /// The witness measurement's reason for refusing the group.
    pub witness_reason: String,
    /// Whether the windowed measurement replaced the witness's.
    pub used: bool,
    /// The measurement that replaces the witness's when `used`: kept here,
    /// beside what the windows measured, and read only by a run whose
    /// `STREHL_PIXEL_SHIFT_OFFSETS` is `windows`
    /// ([`StackGroups::measurement`]), never in the witness's own cache,
    /// which a run under `witness` reads.
    pub replacement: Option<std::sync::Arc<GroupMeasurement>>,
}

type Windowed = std::sync::Mutex<HashMap<MeasurementKey, std::sync::Arc<WindowRemeasure>>>;

/// Every group this process measured from its windows, by its files and
/// noise model (as [`measured_groups`]).
pub(crate) fn windowed() -> &'static Windowed {
    static W: std::sync::OnceLock<Windowed> = std::sync::OnceLock::new();
    W.get_or_init(Default::default)
}

/// The window measurement's settings under `noise`: the plan's, with the
/// level floor from the first green plane's model.
pub fn window_settings(noise: &strehl_core::noise::NoiseModel) -> windows::Settings {
    let g = noise.plane(strehl_core::CfaPlane::G1);
    windows::Settings {
        // Lane qf-gate: the block start with the group check's gain term.
        gain_term: super::group_check_gain(),
        ..windows::settings(windows::level_floor_dn(g.read_floor_dn(), g.gain_dn_per_e))
    }
}

/// Measure a group from its windows; with every member accepted, the
/// group's measurement from those positions (see the module).
pub fn measure_windows(
    frames: [&strehl_raw::Frame; 4],
    noise: &strehl_core::noise::NoiseModel,
    residual: ResidualMode,
    witness: &GroupMeasurement,
) -> (Option<GroupMeasurement>, WindowRemeasure) {
    let m = views_of(frames);
    use crate::merge_cmd::fold_trace::{Step, time};
    let placement = time(Step::WindowsMeasure, || {
        windows::measure(&m, &window_settings(noise))
    });
    let witness_reason = judge(witness, residual).unwrap_or_default();
    if !placement.accepted() {
        return (
            None,
            WindowRemeasure {
                placement,
                witness_reason,
                used: false,
                replacement: None,
            },
        );
    }
    let mut c = GroupCheck {
        offsets: [(0, 0); 4],
        precision: [1.0; 4],
        residual: [[0.0; 2]; 4],
        gains: [1.0; 4],
        parities: false,
    };
    for (k, p) in (1..4).zip(&placement.members) {
        let o = (
            p.position[0].round() as isize,
            p.position[1].round() as isize,
        );
        c.offsets[k] = o;
        c.residual[k] = [p.position[0] - o.0 as f64, p.position[1] - o.1 as f64];
        c.gains[k] = p.gain;
    }
    c.parities = pixel_shift::covers_all_parities(&c.offsets);
    let (measured, _) = time(Step::WitnessRerun, || {
        // On the device when the group checks run there, bit for bit.
        let w = c.parities.then(|| {
            device_witness(&m, &c.offsets, &c.gains, noise).unwrap_or_else(|| {
                pixel_shift::witness_without_ptc(
                    &m,
                    &c.offsets,
                    &c.gains,
                    |s| noise.variance(strehl_core::CfaPlane::G1, s),
                    CHECK_TILE,
                )
            })
        });
        finish_measurement(frames, noise, c, w)
    });
    let measured = std::sync::Arc::new(measured);
    (
        Some(measured.as_ref().clone()),
        WindowRemeasure {
            placement,
            witness_reason,
            used: true,
            replacement: Some(measured),
        },
    )
}

/// The estimator's reasons for not accepting a member
/// (`pixel_shift_windows`), so a journal record names one of them.
const WINDOW_REASONS: [&str; 6] = [
    "no window above the level floor and unclipped in every member",
    "fewer than five windows registered, and they disagree",
    "fewer than five windows registered",
    "spread over the windows above the limit",
    "no finite position or gain",
    "uncertainty above the limit",
];

/// A [`WindowRemeasure`] as a journal value: every float as its exact bits
/// (lane gate-windows, `GroupJournal`'s windows records).
pub(crate) fn remeasure_json(w: &WindowRemeasure) -> Value {
    let p = &w.placement;
    let pair = |v: [f64; 2]| v.map(bits);
    json!({
        "members": p.members.iter().map(|m| json!({
            "position": pair(m.position),
            "spread": pair(m.spread),
            "binned": pair(m.binned),
            "gain": bits(m.gain),
            "accepted": m.accepted,
            "reason": m.reason,
            "sigma": pair(m.sigma),
            "windows_used": m.windows_used,
        })).collect::<Vec<_>>(),
        "windows": p.windows,
        "level_dn": bits(p.level_dn),
        "fits": p.fits.iter().map(|row| row.iter().map(|f| f.map(|f| json!({
            "position": pair(f.position),
            "se": pair(f.se),
            "steps": f.steps,
            "used": f.used,
        }))).collect::<Vec<_>>()).collect::<Vec<_>>(),
        "witness_reason": w.witness_reason,
        "used": w.used,
        "replacement": w.replacement.as_deref().map(measurement_json),
    })
}

/// [`remeasure_json`] read back; `None` for a record this code cannot read
/// exactly (it is then measured again).
pub(crate) fn remeasure_from_json(v: &Value) -> Option<WindowRemeasure> {
    let pair = |v: &Value| -> Option<[f64; 2]> {
        let a = v.as_array()?;
        (a.len() == 2).then_some(())?;
        Some([unbits(&a[0])?, unbits(&a[1])?])
    };
    let members: Vec<windows::MemberPosition> = v["members"]
        .as_array()?
        .iter()
        .map(|m| {
            let reason = match &m["reason"] {
                Value::Null => None,
                r => {
                    let r = r.as_str()?;
                    Some(*WINDOW_REASONS.iter().find(|w| **w == r)?)
                }
            };
            Some(windows::MemberPosition {
                position: pair(&m["position"])?,
                spread: pair(&m["spread"])?,
                binned: pair(&m["binned"])?,
                gain: unbits(&m["gain"])?,
                accepted: m["accepted"].as_bool()?,
                reason,
                sigma: pair(&m["sigma"])?,
                windows_used: m["windows_used"].as_u64()? as usize,
            })
        })
        .collect::<Option<_>>()?;
    let wins: Vec<[usize; 2]> = v["windows"]
        .as_array()?
        .iter()
        .map(|w| Some([w[0].as_u64()? as usize, w[1].as_u64()? as usize]))
        .collect::<Option<_>>()?;
    let fits: Vec<[Option<windows::WindowFit>; 3]> = v["fits"]
        .as_array()?
        .iter()
        .map(|row| {
            let row: Vec<Option<windows::WindowFit>> = row
                .as_array()?
                .iter()
                .map(|f| match f {
                    Value::Null => Some(None),
                    f => Some(Some(windows::WindowFit {
                        position: pair(&f["position"])?,
                        se: pair(&f["se"])?,
                        steps: f["steps"].as_u64()? as usize,
                        used: f["used"].as_bool()?,
                    })),
                })
                .collect::<Option<_>>()?;
            row.try_into().ok()
        })
        .collect::<Option<_>>()?;
    let replacement = match &v["replacement"] {
        Value::Null => None,
        r => Some(std::sync::Arc::new(measurement_from_json(r)?)),
    };
    Some(WindowRemeasure {
        placement: windows::Placement {
            members: members.try_into().ok()?,
            windows: wins,
            level_dn: unbits(&v["level_dn"])?,
            fits,
        },
        witness_reason: v["witness_reason"].as_str()?.to_string(),
        used: v["used"].as_bool()?,
        replacement,
    })
}

/// The report's words for a group's windows (empty for none).
pub(crate) fn windows_note(w: &WindowRemeasure) -> String {
    let members: Vec<String> = w
        .placement
        .members
        .iter()
        .enumerate()
        .map(|(i, p)| {
            format!(
                "m{} ({:+.3}, {:+.3}) +- ({:.3}, {:.3}) sigma ({:.4}, {:.4}){}",
                i + 2,
                p.position[0],
                p.position[1],
                p.spread[0],
                p.spread[1],
                p.sigma[0],
                p.sigma[1],
                p.reason.map(|r| format!(" [{r}]")).unwrap_or_default()
            )
        })
        .collect();
    format!(
        "{} from {} windows at {:.0} DN: {} (witness: {})",
        if w.used {
            "placed"
        } else {
            "NOT placed (too few windows, a spread over 0.05 photosite or an uncertainty over the limit)"
        },
        w.placement.windows.len(),
        w.placement.level_dn,
        members.join(", "),
        w.witness_reason
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A journal record of what the windows measured reads back with every
    /// float's bits (NaN, negative zero, tiny values), every reason, the
    /// set-aside fits and the replacement measurement; a reason this code
    /// does not know makes the record unreadable, never a wrong one.
    #[test]
    fn a_journaled_windows_record_reads_back_bit_for_bit() {
        let member = |k: usize| windows::MemberPosition {
            position: [0.123_456_789 * k as f64, -0.0],
            spread: [f64::NAN, 1e-300],
            binned: [-(k as f64), 0.5],
            gain: 1.000_000_1,
            accepted: k != 2,
            reason: (k == 2).then_some(WINDOW_REASONS[3]),
            sigma: [0.0021, f64::NAN],
            windows_used: 7 + k,
        };
        let fit = |x: f64| windows::WindowFit {
            position: [x, -x],
            se: [1e-3, 2e-3],
            steps: 4,
            used: x > 0.0,
        };
        let mut m = measurement([(0, 0), (0, -1), (1, -1), (1, 0)], 0.95);
        m.check.residual = [[0.0; 2], [0.05, -0.1], [0.45, -0.12], [0.03, -0.2]];
        m.witness = Some(WitnessSummary {
            inside: None,
            pair_members: [[1, 3], [0, 2]],
            pair_shift: [[-0.02, -0.1], [0.45, -0.12]],
            tile_ratio: 1.2,
            local_px: 0.2,
            local_tiles: 5000,
        });
        let w = WindowRemeasure {
            placement: windows::Placement {
                members: [member(1), member(2), member(3)],
                windows: vec![[10, 20], [3000, 4000]],
                level_dn: 318.75,
                fits: vec![[Some(fit(0.25)), None, Some(fit(-0.5))], [None, None, None]],
            },
            witness_reason: "witness pairs misregistered".into(),
            used: true,
            replacement: Some(std::sync::Arc::new(m)),
        };
        let text = remeasure_json(&w).to_string();
        let back = remeasure_from_json(&serde_json::from_str(&text).unwrap()).expect("readable");
        assert_eq!(remeasure_json(&back).to_string(), text);
        assert_eq!(back.placement.members[1].reason, Some(WINDOW_REASONS[3]));
        assert!(back.placement.members[0].spread[0].is_nan());
        assert_eq!(
            back.placement.members[0].position[1].to_bits(),
            (-0.0f64).to_bits()
        );
        assert_eq!(back.placement.fits[0][1], None);
        let mut v: Value = serde_json::from_str(&text).unwrap();
        v["members"][1]["reason"] = json!("a reason this code does not know");
        assert!(remeasure_from_json(&v).is_none());
    }

    #[test]
    fn the_switch_parses_and_defaults_to_windows_first() {
        assert_eq!(OffsetsMode::parse(None).unwrap(), OffsetsMode::WindowsFirst);
        assert_eq!(OffsetsMode::default(), OffsetsMode::WindowsFirst);
        for v in ["", " ", "windows-first", " windows-first "] {
            assert_eq!(
                OffsetsMode::parse(Some(v)).unwrap(),
                OffsetsMode::WindowsFirst
            );
        }
        // The off value: the witness alone, as before the flip.
        for v in ["witness", " witness "] {
            assert_eq!(OffsetsMode::parse(Some(v)).unwrap(), OffsetsMode::Witness);
        }
        assert_eq!(
            OffsetsMode::parse(Some("windows")).unwrap(),
            OffsetsMode::Windows
        );
        assert_eq!(
            OffsetsMode::parse(Some("windows-first")).unwrap(),
            OffsetsMode::WindowsFirst
        );
        for bad in ["on", "Windows", "1", "window", "windows_first", "first"] {
            let e = OffsetsMode::parse(Some(bad)).unwrap_err().to_string();
            assert!(e.contains(OFFSETS_ENV), "{bad}: {e}");
        }
    }

    /// `windows-first` measures every group again, passing or refused;
    /// `windows` only a failed one; `witness` none. Under `windows-first`
    /// the gate's pair test reads the windows: a witness that reads the
    /// pair 1.3 times its true shift (lane p4a) no longer refuses a group
    /// the windows place, and every other test still reads the witness.
    #[test]
    fn windows_first_measures_every_group_and_its_pair_test_reads_the_windows() {
        let r = ResidualMode::Compensate;
        let mut m = measurement([(0, 0), (0, -1), (1, -1), (1, 0)], 0.95);
        m.check.residual = [[0.0; 2], [0.05, -0.1], [0.45, -0.12], [0.03, -0.2]];
        for (mode, failed, passing) in [
            (OffsetsMode::Witness, false, false),
            (OffsetsMode::Windows, true, false),
            (OffsetsMode::WindowsFirst, true, true),
        ] {
            let unmeasured = measurement([(0, 0), (0, -1), (1, -1), (1, 0)], 0.3);
            assert_eq!(mode.remeasures(&unmeasured, r), failed, "{mode:?}");
            assert_eq!(mode.remeasures(&m, r), passing, "{mode:?}");
        }
        // The witness reads both pairs at 1.32 times the residuals'
        // differences: pair 1-3 (members 0 and 2, (0.45, -0.12)) is then
        // 0.149 photosite off, under the 0.2 limit; at 1.6 times, 0.28 off,
        // refused, though the windows place the group.
        m.witness = Some(WitnessSummary {
            inside: None,
            pair_members: [[1, 3], [0, 2]],
            pair_shift: [[-0.02 * 1.32, -0.1 * 1.32], [0.45 * 1.32, -0.12 * 1.32]],
            tile_ratio: 1.2,
            local_px: 0.2,
            local_tiles: 5000,
        });
        assert_eq!(judge(&m, r), None);
        m.witness.as_mut().unwrap().pair_shift[1] = [0.45 * 1.6, -0.12 * 1.6];
        assert!(
            judge(&m, r)
                .unwrap()
                .starts_with("witness pairs misregistered")
        );
        let read = pairs_from_windows(&m);
        assert_eq!(judge(&read, r), None);
        let w = read.witness.as_ref().unwrap();
        assert_eq!(w.pair_shift[1], [0.45, -0.12]);
        assert!(
            (w.pair_shift[0][0] - -0.02).abs() < 1e-12 && (w.pair_shift[0][1] - -0.1).abs() < 1e-12
        );
        // Its local test still stands.
        let mut moved = m.clone();
        moved.witness.as_mut().unwrap().local_px = 0.9;
        assert!(
            judge(&pairs_from_windows(&moved), r)
                .unwrap()
                .starts_with("witness tiles disagree locally")
        );
    }

    fn measurement(offsets: [(isize, isize); 4], precision: f64) -> GroupMeasurement {
        GroupMeasurement {
            check: GroupCheck {
                offsets,
                precision: [1.0, precision, precision, precision],
                residual: [[0.0; 2]; 4],
                gains: [1.0; 4],
                parities: pixel_shift::covers_all_parities(&offsets),
            },
            witness: None,
            margins: [8; 4],
            levels_agree: true,
        }
    }

    /// Only a failed measurement is measured again: unmeasurable, or
    /// uncovered parities with nothing measured off zero. A slip the
    /// witness measured is a finding, not a failure.
    #[test]
    fn only_a_failed_measurement_is_measured_again() {
        let r = ResidualMode::Compensate;
        let unmeasured = measurement([(0, 0), (0, -1), (1, -1), (1, 0)], 0.3);
        assert!(witness_failed(&unmeasured, r));
        let zeros = measurement([(0, 0); 4], 0.95);
        assert!(witness_failed(&zeros, r));
        let slip = measurement([(0, 0), (0, -1), (1, -2), (1, 0)], 0.95);
        assert!(judge(&slip, r).unwrap().ends_with(SLIP_WORDS));
        assert!(!witness_failed(&slip, r));
    }

    /// A planted member: a band-limited scene (random cosines up to `fmax`
    /// cycles a photosite under the rig's 0.72-photosite Gaussian blur) at
    /// red / green / blue levels `0.6 L`, `L`, `0.4 L`, times `1 + t +
    /// c ct` (`ct` a second texture on red, minus it on blue, `c` the
    /// colour contrast), moved by `shift`, with photon (0.4 DN/e-) and read
    /// (1.3 DN) noise. As the review of lane p4a planted its groups.
    fn plant_member(
        waves: &[(f64, f64, f64, f64)],
        colour: &[(f64, f64, f64, f64)],
        level: f64,
        shift: [f64; 2],
        seed: u64,
    ) -> strehl_raw::Frame {
        const PAD: usize = 8;
        let (w, h) = (1536usize, 1024usize);
        let (stride, bh) = (w + 2 * PAD, h + 2 * PAD);
        let field = |ws: &[(f64, f64, f64, f64)], x: f64, y: f64| -> f64 {
            ws.iter()
                .map(|&(fx, fy, a, p)| a * (std::f64::consts::TAU * (fx * x + fy * y) + p).cos())
                .sum()
        };
        let mut data = vec![0u16; stride * bh];
        data.par_chunks_mut(stride)
            .enumerate()
            .for_each(|(by, row)| {
                let mut z = seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ (by as u64);
                let mut normal = || {
                    let mut u = || {
                        z = z.wrapping_add(0x9E37_79B9_7F4A_7C15);
                        let mut q = z;
                        q = (q ^ (q >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
                        q = (q ^ (q >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
                        ((q ^ (q >> 31)) >> 11) as f64 / (1u64 << 53) as f64
                    };
                    let (u1, u2) = (u().max(1e-300), u());
                    (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos()
                };
                for (bx, d) in row.iter_mut().enumerate() {
                    let (x, y) = (bx as isize - PAD as isize, by as isize - PAD as isize);
                    let c = pixel_shift::cfa_colour(x, y);
                    let (sx, sy) = (x as f64 - shift[0], y as f64 - shift[1]);
                    let sign = [1.0, 0.0, -1.0][c];
                    let lv = [0.6, 1.0, 0.4][c] * level;
                    let s = lv
                        * (1.0
                            + field(waves, sx, sy) / 1500.0
                            + sign * field(colour, sx, sy) / 1500.0);
                    let sigma = (0.4 * s.max(0.0) + 1.7).sqrt();
                    *d = (512.0 + s + sigma * normal()).round().clamp(0.0, 65535.0) as u16;
                }
            });
        strehl_raw::Frame {
            data,
            stride,
            buffer_height: bh,
            active: strehl_raw::Region {
                x: PAD,
                y: PAD,
                width: w,
                height: h,
            },
            levels: strehl_core::noise::Levels {
                black: 512.0,
                white: 15360.0,
            },
            iso: Some(100.0),
            wb_coeffs: [2.0, 1.0, 1.5, f32::NAN],
            xyz_to_cam_rgbe: [[0.0; 3]; 4],
            color_matrices: Vec::new(),
            camera: "synthetic".into(),
            path: std::path::PathBuf::from(format!("p4a-plant-{seed}")),
        }
    }

    /// Random cosines up to `fmax` cycles a photosite under the blur.
    fn plant_waves(seed: u64, fmax: f64, contrast: f64) -> Vec<(f64, f64, f64, f64)> {
        let mut z = seed;
        let mut u = || {
            z = z.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut q = z;
            q = (q ^ (q >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            q = (q ^ (q >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            ((q ^ (q >> 31)) >> 11) as f64 / (1u64 << 53) as f64
        };
        (0..64)
            .map(|_| {
                let f = fmax * u().sqrt();
                let a = std::f64::consts::TAU * u();
                let mtf = (-2.0 * std::f64::consts::PI.powi(2) * 0.72f64.powi(2) * f * f).exp();
                (
                    f * a.cos(),
                    f * a.sin(),
                    contrast * 600.0 / 8.0 * mtf,
                    std::f64::consts::TAU * u(),
                )
            })
            .collect()
    }

    /// Lane p4a's rework, item 6: the gate's green witness pair shift on
    /// planted groups, through the real group check (`measure_with_tiles`:
    /// the CPU measurement the stack journals, bit for bit the device's)
    /// and the real verdict (`judge`, residual compensation as in the
    /// stack). Every plant is a rigid, perfectly registered group, so a
    /// "witness pairs misregistered" refusal of one is false. Members 2-4
    /// sit at `(1 - D/2, 0)`, `(1, 1 + D/4)`, `(D/2, 1)`: witness pair 2-4
    /// reads `(D - 1, 1)` from whole photosites plus `D` across, pair 1-3
    /// `D/4` down. One row per group: content, `D`, the pair shifts
    /// against the truth, the gate's misregistration and its verdict.
    ///
    ///   cargo test --release -p strehl-cli --lib witness_scale_on_planted_groups -- --ignored --nocapture
    #[test]
    #[ignore = "planted witness sweep: minutes in release; run by hand"]
    fn witness_scale_on_planted_groups() {
        let noise = strehl_core::noise::NoiseModel::new(
            [strehl_core::noise::PlaneNoise {
                gain_dn_per_e: 0.4,
                read_noise_e: 1.7f32.sqrt() / 0.4,
                levels: strehl_core::noise::Levels {
                    black: 512.0,
                    white: 15360.0,
                },
            }; 4],
            100.0,
            strehl_core::noise::Provenance::Profile,
        );
        // (name, fmax, grey contrast, colour contrast)
        let contents = [
            ("fine", 0.4, 1.0, 0.0),
            ("mid", 0.2, 1.0, 0.0),
            ("coarse", 0.1, 1.0, 0.0),
            ("colour-fine", 0.4, 1.0, 1.0),
        ];
        let mut summary: Vec<(String, f64, f64)> = Vec::new();
        for (ci, &(name, fmax, amp, camp)) in contents.iter().enumerate() {
            for (di, &d) in [0.0, 0.2, 0.4, 0.5, 0.6, 0.7].iter().enumerate() {
                for seed in 0..2u64 {
                    let s0 = 100 * ci as u64 + 10 * di as u64 + seed;
                    let waves = plant_waves(s0 * 3 + 1, fmax, amp);
                    let colour = if camp > 0.0 {
                        plant_waves(s0 * 3 + 2, fmax, camp)
                    } else {
                        Vec::new()
                    };
                    let shifts = [
                        [0.0, 0.0],
                        [1.0 - d / 2.0, 0.0],
                        [1.0, 1.0 + d / 4.0],
                        [d / 2.0, 1.0],
                    ];
                    let frames: Vec<strehl_raw::Frame> = shifts
                        .iter()
                        .enumerate()
                        .map(|(k, &sh)| {
                            plant_member(&waves, &colour, 1500.0, sh, s0 * 7 + k as u64)
                        })
                        .collect();
                    let four = [&frames[0], &frames[1], &frames[2], &frames[3]];
                    let (m, _) = measure_with_tiles(four, &noise);
                    let verdict = judge(&m, ResidualMode::Compensate);
                    let Some(w) = m.witness else {
                        eprintln!("{name} D{d} s{seed}: no witness ({verdict:?})");
                        continue;
                    };
                    let c = &m.check;
                    let mut line = format!("{name} D{d} s{seed}:");
                    let mut worst = 0f64;
                    for (p, &[a, b]) in w.pair_members.iter().enumerate() {
                        let truth = [shifts[b][0] - shifts[a][0], shifts[b][1] - shifts[a][1]];
                        let truth = [
                            truth[0] - (c.offsets[b].0 - c.offsets[a].0) as f64,
                            truth[1] - (c.offsets[b].1 - c.offsets[a].1) as f64,
                        ];
                        let pred = [
                            c.residual[b][0] - c.residual[a][0],
                            c.residual[b][1] - c.residual[a][1],
                        ];
                        let ps = w.pair_shift[p];
                        let mis = (ps[0] - pred[0]).hypot(ps[1] - pred[1]);
                        worst = worst.max(mis);
                        line.push_str(&format!(
                            " pair {}-{} truth ({:+.3}, {:+.3}) witness ({:+.4}, {:+.4}) residuals predict ({:+.4}, {:+.4}) misregistration {:.3};",
                            a + 1,
                            b + 1,
                            truth[0],
                            truth[1],
                            ps[0],
                            ps[1],
                            pred[0],
                            pred[1],
                            mis
                        ));
                        for ax in 0..2 {
                            if truth[ax].abs() > 0.05 {
                                summary.push((name.to_string(), truth[ax], ps[ax]));
                            }
                        }
                    }
                    eprintln!(
                        "{line} gate misregistration {worst:.3} -> {}",
                        verdict.as_deref().unwrap_or("pass")
                    );
                }
            }
        }
        for &(name, ..) in &contents {
            let sel: Vec<_> = summary.iter().filter(|s| s.0 == name).collect();
            let (sxy, sxx) = sel
                .iter()
                .fold((0f64, 0f64), |(a, b), s| (a + s.1 * s.2, b + s.1 * s.1));
            eprintln!(
                "SUMMARY {name}: witness pair shift over the truth {:.3} ({} values)",
                sxy / sxx,
                sel.len()
            );
        }
    }
}

/// Second review of lane p4a: planted groups made from a real RAW, with its
/// real content, level and lateral colour left in.
#[cfg(test)]
mod review2 {
    use super::*;

    /// A windowed sinc (Blackman, half-width 12), normalised: the read of a
    /// plane at fraction `t` past an integer position, taps at
    /// `-11 ..= 12`. Independent of the estimator's own resampler.
    fn sinc_taps(t: f64) -> [f64; 24] {
        let mut w = [0f64; 24];
        for (i, wi) in w.iter_mut().enumerate() {
            let x = (i as f64 - 11.0) - t;
            let s = if x.abs() < 1e-12 {
                1.0
            } else {
                (std::f64::consts::PI * x).sin() / (std::f64::consts::PI * x)
            };
            let u = (x + 12.0) / 24.0;
            let win = 0.42 - 0.5 * (std::f64::consts::TAU * u).cos()
                + 0.08 * (2.0 * std::f64::consts::TAU * u).cos();
            *wi = if x.abs() < 12.0 { s * win } else { 0.0 };
        }
        let sum: f64 = w.iter().sum();
        w.map(|v| v / sum)
    }

    /// Bilinear demosaic of `f`'s active area into three planes (black
    /// subtracted), then a Gaussian of 0.7 photosite on each. `grey`: every
    /// plane is green's, scaled to its colour's mean (no colour detail, no
    /// lateral colour): the control.
    fn scene(f: &strehl_raw::Frame, grey: bool) -> (Vec<Vec<f32>>, usize, usize) {
        let (w, h) = (f.active.width, f.active.height);
        let at = |x: isize, y: isize| -> f32 {
            let (x, y) = (x.clamp(0, w as isize - 1), y.clamp(0, h as isize - 1));
            f32::from(f.data[(f.active.y + y as usize) * f.stride + f.active.x + x as usize])
                - f.levels.black
        };
        let mut planes: Vec<Vec<f32>> = (0..3)
            .map(|c| {
                let mut p = vec![0f32; w * h];
                p.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
                    for (x, o) in row.iter_mut().enumerate() {
                        let (mut num, mut den) = (0f32, 0f32);
                        for dy in -1isize..=1 {
                            for dx in -1isize..=1 {
                                let (xx, yy) = (x as isize + dx, y as isize + dy);
                                if pixel_shift::cfa_colour(xx, yy) == c {
                                    let k = ((2 - dx.abs()) * (2 - dy.abs())) as f32;
                                    num += k * at(xx, yy);
                                    den += k;
                                }
                            }
                        }
                        *o = num / den;
                    }
                });
                p
            })
            .collect();
        if grey {
            let mean = |p: &[f32]| p.iter().map(|v| f64::from(*v)).sum::<f64>() / p.len() as f64;
            let g = mean(&planes[1]);
            for c in [0, 2] {
                let s = (mean(&planes[c]) / g) as f32;
                planes[c] = planes[1].iter().map(|v| v * s).collect();
            }
        }
        let k: Vec<f32> = (-3..=3)
            .map(|i: i32| (-(i * i) as f32 / (2.0 * 0.49)).exp())
            .collect();
        let ks: f32 = k.iter().sum();
        for p in planes.iter_mut() {
            let mut t = vec![0f32; w * h];
            t.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
                for (x, o) in row.iter_mut().enumerate() {
                    *o = (0..7)
                        .map(|i| {
                            k[i] * p[y * w
                                + (x as isize + i as isize - 3).clamp(0, w as isize - 1) as usize]
                        })
                        .sum::<f32>()
                        / ks;
                }
            });
            p.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
                for (x, o) in row.iter_mut().enumerate() {
                    *o = (0..7)
                        .map(|i| {
                            k[i] * t[(y as isize + i as isize - 3).clamp(0, h as isize - 1)
                                as usize
                                * w
                                + x]
                        })
                        .sum::<f32>()
                        / ks;
                }
            });
        }
        (planes, w, h)
    }

    /// A member of the plant: `f` with its active area replaced by the
    /// scene seen at `shift` (photosite `q` sees the scene at `q - shift`,
    /// each photosite its own colour), plus the noise model's variance
    /// again as fresh noise.
    fn member(
        f: &strehl_raw::Frame,
        planes: &[Vec<f32>],
        (w, h): (usize, usize),
        shift: [f64; 2],
        noise: &strehl_core::noise::NoiseModel,
        seed: u64,
    ) -> strehl_raw::Frame {
        let (fx, fy) = ((-shift[0]).floor(), (-shift[1]).floor());
        let (wx, wy) = (sinc_taps(-shift[0] - fx), sinc_taps(-shift[1] - fy));
        let (ix, iy) = (fx as isize, fy as isize);
        let horiz: Vec<Vec<f32>> = planes
            .iter()
            .map(|p| {
                let mut o = vec![0f32; w * h];
                o.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
                    for (x, v) in row.iter_mut().enumerate() {
                        let mut s = 0f64;
                        for (t, wt) in wx.iter().enumerate() {
                            let xx = (x as isize + ix + t as isize - 11).clamp(0, w as isize - 1)
                                as usize;
                            s += wt * f64::from(p[y * w + xx]);
                        }
                        *v = s as f32;
                    }
                });
                o
            })
            .collect();
        let mut out = f.clone();
        let (ax, ay, stride) = (f.active.x, f.active.y, f.stride);
        let black = f.levels.black;
        out.data[ay * stride..(ay + h) * stride]
            .par_chunks_mut(stride)
            .enumerate()
            .for_each(|(y, row)| {
                let mut z = seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ (y as u64);
                let mut normal = || {
                    let mut u = || {
                        z = z.wrapping_add(0x9E37_79B9_7F4A_7C15);
                        let mut q = z;
                        q = (q ^ (q >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
                        q = (q ^ (q >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
                        ((q ^ (q >> 31)) >> 11) as f64 / (1u64 << 53) as f64
                    };
                    let (u1, u2) = (u().max(1e-300), u());
                    (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos()
                };
                for x in 0..w {
                    let c = pixel_shift::cfa_colour(x as isize, y as isize);
                    let mut s = 0f64;
                    for (t, wt) in wy.iter().enumerate() {
                        let yy =
                            (y as isize + iy + t as isize - 11).clamp(0, h as isize - 1) as usize;
                        s += wt * f64::from(horiz[c][yy * w + x]);
                    }
                    let var =
                        f64::from(noise.variance(strehl_core::CfaPlane::G1, s.max(0.0) as f32));
                    row[ax + x] = (f64::from(black) + s + var.max(0.0).sqrt() * normal())
                        .round()
                        .clamp(0.0, 65535.0) as u16;
                }
            });
        out.path = std::path::PathBuf::from(format!("p4a-review2-{seed}"));
        out
    }

    /// Planted groups from real RAWs (`P4AR_FRAMES`, `;`-separated paths):
    /// for each, two sets of member offsets, with the frame's colour and
    /// lateral colour left in and with a grey control, measured by the
    /// plan's windows (iterated), by the lane's first block estimator on
    /// lane c3c2's quarter-lit windows (a stand-in for `group_placement`:
    /// the same Lucas-Kanade fit per window and the median), and by the
    /// gate's own group check and witness (`measure_with_tiles`, `judge`).
    ///
    ///   P4AR_FRAMES=a.ARW.straw;b.ARW.straw cargo test --release -p strehl-cli --lib review2_real_frame_plant -- --ignored --nocapture
    #[test]
    #[ignore = "second review: needs real RAWs; minutes in release"]
    fn review2_real_frame_plant() {
        let paths = std::env::var("P4AR_FRAMES").expect("P4AR_FRAMES");
        let base = [0.31, 0.17];
        let sets: [[[f64; 2]; 3]; 2] = [
            [[0.03, -1.10], [1.04, -1.13], [1.02, -0.26]],
            [[0.05, -0.60], [0.62, -1.45], [1.45, 0.40]],
        ];
        for path in paths.split(';').filter(|p| !p.is_empty()) {
            let f = strehl_raw::decode(std::path::Path::new(path)).expect("decode");
            let noise = strehl_core::profile::noise_model_for(
                &f.camera,
                f.iso,
                strehl_core::noise::Levels {
                    black: f.levels.black,
                    white: f.levels.white,
                },
            );
            for grey in [false, true] {
                let (planes, w, h) = scene(&f, grey);
                for (si, set) in sets.iter().enumerate() {
                    let offs: Vec<[f64; 2]> = std::iter::once([0.0, 0.0])
                        .chain(set.iter().copied())
                        .collect();
                    let frames: Vec<strehl_raw::Frame> = offs
                        .iter()
                        .enumerate()
                        .map(|(k, o)| {
                            member(
                                &f,
                                &planes,
                                (w, h),
                                [base[0] + o[0], base[1] + o[1]],
                                &noise,
                                1000 * si as u64 + k as u64 + if grey { 77 } else { 0 },
                            )
                        })
                        .collect();
                    let four = [&frames[0], &frames[1], &frames[2], &frames[3]];
                    let v = views_of(four);
                    let tag = format!(
                        "{} {} set{si}",
                        std::path::Path::new(path)
                            .file_name()
                            .unwrap()
                            .to_string_lossy(),
                        if grey { "grey" } else { "colour" }
                    );
                    let s = window_settings(&noise);
                    let it = windows::measure(&v, &s);
                    let mut blk_s = windows::settings_before_review(s.level_floor_dn);
                    blk_s.quarters_lit = true;
                    let blk = windows::measure(&v, &blk_s);
                    let mut line = format!(
                        "{tag}: {} windows at {:.0} DN;",
                        it.windows.len(),
                        it.level_dn
                    );
                    for (k, &t) in set.iter().enumerate() {
                        let (a, b) = (&it.members[k], &blk.members[k]);
                        line.push_str(&format!(
                            " m{} truth ({:+.3}, {:+.3}) iterated err ({:+.4}, {:+.4}) sigma ({:.4}, {:.4}) {} | block err ({:+.4}, {:+.4});",
                            k + 2,
                            t[0],
                            t[1],
                            a.position[0] - t[0],
                            a.position[1] - t[1],
                            a.sigma[0],
                            a.sigma[1],
                            a.reason.unwrap_or("accepted"),
                            b.position[0] - t[0],
                            b.position[1] - t[1],
                        ));
                    }
                    // The gate's own measurement and witness.
                    let (m, _) = measure_with_tiles(four, &noise);
                    let verdict = judge(&m, ResidualMode::Compensate);
                    let c = &m.check;
                    line.push_str(&format!(
                        " gate fit offsets {:?} residuals {:?} structure {:?};",
                        &c.offsets[1..],
                        c.residual[1..]
                            .iter()
                            .map(|r| [(r[0] * 1e4).round() / 1e4, (r[1] * 1e4).round() / 1e4])
                            .collect::<Vec<_>>(),
                        c.precision[1..]
                            .iter()
                            .map(|p| (p * 1e3).round() / 1e3)
                            .collect::<Vec<_>>()
                    ));
                    if let Some(wt) = &m.witness {
                        for (p, &[a, b]) in wt.pair_members.iter().enumerate() {
                            let truth = [
                                offs[b][0] - offs[a][0] - (c.offsets[b].0 - c.offsets[a].0) as f64,
                                offs[b][1] - offs[a][1] - (c.offsets[b].1 - c.offsets[a].1) as f64,
                            ];
                            let ps = wt.pair_shift[p];
                            line.push_str(&format!(
                                " WITNESS pair {}-{} truth ({:+.4}, {:+.4}) pair shift ({:+.4}, {:+.4});",
                                a + 1,
                                b + 1,
                                truth[0],
                                truth[1],
                                ps[0],
                                ps[1]
                            ));
                        }
                    }
                    line.push_str(&format!(
                        " verdict: {}",
                        verdict.as_deref().unwrap_or("pass")
                    ));
                    eprintln!("{line}");
                }
            }
        }
    }

    /// Integration (round 3): which member offsets are right on stillD's
    /// own frames, the engine's (`pixel_shift_windows::measure`, the plan's
    /// settings, which `stillness::group_placement` now calls) or the
    /// calibration's before (`stillness::group_placement_in` on
    /// `placement_windows`: one block fit per window, the median)? Planted
    /// groups made from a real member 1 (`INTEG_FRAMES`, `;`-separated) as
    /// the second review of p4a made them (the real content, level and
    /// lateral colour, `scene`), at stillD's own member positions (median
    /// of its 30 groups) and at the review's two sets, colour and grey; each
    /// estimator's error against the truth and its stated error (the
    /// engine's `sigma`; the calibration's spread over the square root of its
    /// windows). Asserts the engine's within three sigmas (or 0.003) of the
    /// truth and the calibration's results equal to it; the control is the
    /// old fit, which must read member 3 low across with the frame's colour
    /// (lateral colour at an odd offset) and not without it.
    ///
    ///   INTEG_FRAMES=a.ARW.straw;b.ARW.straw cargo test --release -p strehl-cli --lib integ_stilld_plant -- --ignored --nocapture
    #[test]
    #[ignore = "integration round 3: needs real RAWs; minutes in release"]
    fn integ_stilld_plant() {
        let paths = std::env::var("INTEG_FRAMES").expect("INTEG_FRAMES");
        let base = [0.31, 0.17];
        let sets: [(&str, [[f64; 2]; 3]); 3] = [
            ("stillD", [[0.011, -0.959], [1.092, -0.840], [1.162, 0.215]]),
            ("review-a", [[0.03, -1.10], [1.04, -1.13], [1.02, -0.26]]),
            ("review-b", [[0.05, -0.60], [0.62, -1.45], [1.45, 0.40]]),
        ];
        for path in paths.split(';').filter(|p| !p.is_empty()) {
            let f = strehl_raw::decode(std::path::Path::new(path)).expect("decode");
            let noise = strehl_core::profile::noise_model_for(
                &f.camera,
                f.iso,
                strehl_core::noise::Levels {
                    black: f.levels.black,
                    white: f.levels.white,
                },
            );
            for grey in [false, true] {
                let (planes, w, h) = scene(&f, grey);
                for (si, (name, set)) in sets.iter().enumerate() {
                    let offs: Vec<[f64; 2]> = std::iter::once([0.0, 0.0])
                        .chain(set.iter().copied())
                        .collect();
                    let frames: Vec<strehl_raw::Frame> = offs
                        .iter()
                        .enumerate()
                        .map(|(k, o)| {
                            member(
                                &f,
                                &planes,
                                (w, h),
                                [base[0] + o[0], base[1] + o[1]],
                                &noise,
                                5000 + 1000 * si as u64 + k as u64 + if grey { 77 } else { 0 },
                            )
                        })
                        .collect();
                    let four = [&frames[0], &frames[1], &frames[2], &frames[3]];
                    let engine = windows::measure(&views_of(four), &window_settings(&noise));
                    let calib = crate::stillness::group_placement(&four);
                    let old = crate::stillness::group_placement_in(
                        &four,
                        &crate::stillness::placement_windows(&four),
                    );
                    for (k, &t) in set.iter().enumerate() {
                        let e = &engine.members[k];
                        // The calibration's placement is now the engine's.
                        assert_eq!(calib.members[k + 1].offset, e.position);
                        for (a, want) in t.iter().enumerate() {
                            let err = (e.position[a] - want).abs();
                            assert!(
                                err <= (3.0 * e.sigma[a]).max(0.003),
                                "{name} m{} axis {a}: engine err {err} sigma {}",
                                k + 2,
                                e.sigma[a]
                            );
                        }
                        let c = &old.members[k + 1];
                        if *name == "stillD" && k == 1 {
                            let err = c.offset[0] - t[0];
                            if grey {
                                assert!(err.abs() < 0.005, "grey control: the old fit {err}");
                            } else {
                                assert!(err < -0.005, "colour: the old fit reads low, {err}");
                            }
                        }
                        let c_se = [0, 1].map(|a| c.spread[a] / (c.windows.max(1) as f64).sqrt());
                        eprintln!(
                            "PLANT {} {} {name} m{} truth ({:+.3}, {:+.3}) | engine err ({:+.4}, {:+.4}) sigma ({:.4}, {:.4}) {} | calibration before err ({:+.4}, {:+.4}) stated ({:.4}, {:.4}) windows {}",
                            std::path::Path::new(path)
                                .file_name()
                                .unwrap()
                                .to_string_lossy(),
                            if grey { "grey" } else { "colour" },
                            k + 2,
                            t[0],
                            t[1],
                            e.position[0] - t[0],
                            e.position[1] - t[1],
                            e.sigma[0],
                            e.sigma[1],
                            e.reason.unwrap_or("accepted"),
                            c.offset[0] - t[0],
                            c.offset[1] - t[1],
                            c_se[0],
                            c_se[1],
                            c.windows,
                        );
                    }
                }
            }
        }
    }

    /// Lane gate-windows: the planted control. Groups made from real RAWs
    /// (`GW_FRAMES`, `;`-separated) as above, at real members' places
    /// (`base` plus the review's first set), then member 3 displaced by `d`
    /// = 0, 0.3, 0.5 and 1 photosite across: (whole) the member entire, and
    /// (middle, subject, small) only a patch of it, as a subject that moved
    /// while its ground did not: the middle ninth of the area, a ninth
    /// centred on the windows' best window, and that window alone (512
    /// photosites square, 2.7 % of the area). Each judged by the gate on today's witness
    /// (`measure_with_tiles`, `judge`) and on the windows (`measure_windows`,
    /// `pairs_from_windows`, `judge`: the `windows-first` arm). One line per
    /// group: the windows' positions, sigmas and spreads, and both verdicts.
    ///
    ///   GW_FRAMES=a.ARW.straw cargo test --release -p strehl-cli --lib gate_windows_planted_controls -- --ignored --nocapture
    #[test]
    #[ignore = "gate-windows planted control: needs real RAWs; minutes in release"]
    fn gate_windows_planted_controls() {
        let paths = std::env::var("GW_FRAMES").expect("GW_FRAMES");
        let base = [0.31, 0.17];
        let set = [[0.03, -1.10], [1.04, -1.13], [1.02, -0.26]];
        let r = ResidualMode::Compensate;
        for path in paths.split(';').filter(|p| !p.is_empty()) {
            let f = strehl_raw::decode(std::path::Path::new(path)).expect("decode");
            let noise = strehl_core::profile::noise_model_for(
                &f.camera,
                f.iso,
                strehl_core::noise::Levels {
                    black: f.levels.black,
                    white: f.levels.white,
                },
            );
            let (planes, w, h) = scene(&f, false);
            let name = std::path::Path::new(path)
                .file_name()
                .unwrap()
                .to_string_lossy()
                .to_string();
            let offs: Vec<[f64; 2]> = std::iter::once([0.0, 0.0]).chain(set).collect();
            let at = |k: usize, extra: f64| {
                member(
                    &f,
                    &planes,
                    (w, h),
                    [base[0] + offs[k][0] + extra, base[1] + offs[k][1]],
                    &noise,
                    k as u64 + 7,
                )
            };
            let fixed: Vec<strehl_raw::Frame> = (0..4).map(|k| at(k, 0.0)).collect();
            // The best window of the unmoved group: the subject's place.
            let best = {
                let four = [&fixed[0], &fixed[1], &fixed[2], &fixed[3]];
                let (gm, _) = measure_with_tiles(four, &noise);
                let (_, rec) = measure_windows(four, &noise, r, &gm);
                rec.placement.windows[0]
            };
            for d in [0.0, 0.3, 0.5, 1.0] {
                let moved = at(2, d);
                // whole: the member entire; middle: the middle ninth of the
                // area; subject: a ninth of the area centred on the best
                // window; small: a 512-photosite square there (2.7 %).
                for part in ["whole", "middle", "subject", "small"] {
                    if d == 0.0 && part != "whole" {
                        continue;
                    }
                    let (cx, cy) = (best[0] + 256, best[1] + 256);
                    let (x0, x1, y0, y1) = match part {
                        "whole" => (0, w, 0, h),
                        "middle" => (w / 3, 2 * w / 3, h / 3, 2 * h / 3),
                        "subject" => (
                            cx.saturating_sub(w / 6),
                            (cx + w / 6).min(w),
                            cy.saturating_sub(h / 6),
                            (cy + h / 6).min(h),
                        ),
                        _ => (best[0], best[0] + 512, best[1], best[1] + 512),
                    };
                    let m3 = {
                        // The patch from the moved member; the rest (same
                        // seed, same noise) not moved.
                        let mut m = fixed[2].clone();
                        let (ax, ay, st) = (f.active.x, f.active.y, f.stride);
                        for y in y0..y1 {
                            let o = (ay + y) * st + ax;
                            m.data[o + x0..o + x1].copy_from_slice(&moved.data[o + x0..o + x1]);
                        }
                        m
                    };
                    let four = [&fixed[0], &fixed[1], &m3, &fixed[3]];
                    let (gm, _) = measure_with_tiles(four, &noise);
                    let witness = judge(&gm, r);
                    let (wm, rec) = measure_windows(four, &noise, r, &gm);
                    let first = wm.as_ref().map(pairs_from_windows);
                    let windows_verdict = match &first {
                        Some(m) => judge(m, r).unwrap_or_else(|| "pass".into()),
                        None => format!(
                            "not placed by the windows; the witness's stands: {}",
                            witness.as_deref().unwrap_or("pass")
                        ),
                    };
                    let mut line = format!(
                        "{name} {part} d {d:.1}: witness offsets {:?} residual {:?} local {:.3} -> {} | windows",
                        &gm.check.offsets[1..],
                        gm.check.residual[1..]
                            .iter()
                            .map(|v| [(v[0] * 1e3).round() / 1e3, (v[1] * 1e3).round() / 1e3])
                            .collect::<Vec<_>>(),
                        gm.witness.as_ref().map_or(f64::NAN, |w| w.local_px),
                        witness.as_deref().unwrap_or("pass"),
                    );
                    for (k, p) in rec.placement.members.iter().enumerate() {
                        let t = [
                            offs[k + 1][0] + if k == 1 { d } else { 0.0 },
                            offs[k + 1][1],
                        ];
                        line.push_str(&format!(
                            " m{} at ({:+.3}, {:+.3}) truth ({:+.3}, {:+.3}) sigma ({:.4}, {:.4}) spread ({:.3}, {:.3}) {};",
                            k + 2,
                            p.position[0],
                            p.position[1],
                            t[0],
                            t[1],
                            p.sigma[0],
                            p.sigma[1],
                            p.spread[0],
                            p.spread[1],
                            p.reason.unwrap_or("accepted"),
                        ));
                    }
                    if let Some(m) = &first {
                        line.push_str(&format!(
                            " offsets {:?} local {:.3}",
                            &m.check.offsets[1..],
                            m.witness.as_ref().map_or(f64::NAN, |w| w.local_px)
                        ));
                    }
                    // A backstop the arm does not apply: the witness run
                    // at the windows' offsets, its pair shifts divided by
                    // the real stacks' scale (1.35, lane gate-windows'
                    // counts), against the windows' residual differences.
                    if let Some(rep) = &rec.replacement
                        && let Some(w) = &rep.witness
                    {
                        let res = rep.check.residual;
                        let worst = w
                            .pair_shift
                            .iter()
                            .zip(&w.pair_members)
                            .map(|(d, &[a, b])| {
                                (d[0] / 1.35 - (res[b][0] - res[a][0]))
                                    .hypot(d[1] / 1.35 - (res[b][1] - res[a][1]))
                            })
                            .fold(0.0, f64::max);
                        line.push_str(&format!(" backstop {worst:.3}"));
                    }
                    // What the move does to member 3's samples inside the
                    // patch (same seed, so the noise is identical and the
                    // difference is the content's alone): an accepted group
                    // puts these samples, a quarter of the assembled sites,
                    // where the unmoved ones belong. In DN and in the noise
                    // sigma of one sample at the patch's level.
                    let (ax, ay, st) = (f.active.x, f.active.y, f.stride);
                    let (mut d2, mut lv, mut n) = (0f64, 0f64, 0f64);
                    for y in y0..y1 {
                        let o = (ay + y) * st + ax;
                        for x in x0..x1 {
                            let (a, b) =
                                (f64::from(m3.data[o + x]), f64::from(fixed[2].data[o + x]));
                            d2 += (a - b) * (a - b);
                            lv += b - f64::from(f.levels.black);
                            n += 1.0;
                        }
                    }
                    let (rms, lv) = ((d2 / n).sqrt(), lv / n);
                    // Lane p4b's guard (the exact assembly's), at the windows'
                    // positions: would it send the group back?
                    let guard = {
                        use strehl_core::exact_assembly as ea;
                        let mut pos = [[0.0; 2]; 4];
                        let mut gains = [1.0; 4];
                        for (k, mp) in rec.placement.members.iter().enumerate() {
                            pos[k + 1] = mp.position;
                            gains[k + 1] = mp.gain;
                        }
                        let grid =
                            ea::KernelGrid::uniform(ea::design_group(&pos, &gains, &ea::SETTINGS));
                        let views = views_of(four);
                        let mv = ea::Members {
                            views: &views,
                            clip: f32::from(strehl_core::clip::CONTAINER_MAX_DN - 2)
                                - f.levels.black,
                        };
                        let g = ea::guard(&mv, &grid, &noise, 128);
                        let s = g.summary(ea::GUARD_MIN_SAMPLES);
                        format!(
                            "guard: {} (judged {}, measurable {}, disagree {} / {} measurable, largest cluster {})",
                            if s.falls_back() {
                                "falls back"
                            } else if s.judged() {
                                "passes"
                            } else {
                                "could not judge"
                            },
                            s.tiles,
                            s.measurable,
                            s.disagree,
                            s.disagree_measurable,
                            s.largest_cluster
                        )
                    };
                    let sigma =
                        f64::from(noise.variance(strehl_core::CfaPlane::G1, lv as f32)).sqrt();
                    line.push_str(&format!(
                        " | patch change rms {rms:.1} DN = {:.2} sigma at {lv:.0} DN | {guard}",
                        rms / sigma
                    ));
                    eprintln!("{line} -> {windows_verdict}");
                }
            }
        }
    }

    /// Lane qf-gate (quality fixes 2026-12-18, Q13): the review's
    /// `qhr_gain_fallback` (branch `impl/qh-review-raw`, 5ad8e0c77) made to
    /// run the fix itself, not its emulation. Every group is judged by the
    /// default gate (witness, then the windows first, `judge` with residual
    /// compensation) in this process's arm: run it once with
    /// `STREHL_GROUP_CHECK_GAIN` unset (today) and once with it `on`; each
    /// line says which. No member is divided by a measured gain here: the
    /// gain term inside the fit is what is tested.
    ///
    /// `qf_scaled`: the frame with every unpinned active sample's signal
    /// above black multiplied by `g` (a pinned sample stays pinned; the
    /// result is clamped to white), as the review scaled it.
    fn qf_scaled(f: &strehl_raw::Frame, g: f64) -> strehl_raw::Frame {
        let mut out = f.clone();
        let (black, white) = (f64::from(f.levels.black), f64::from(f.levels.white));
        let pin = black + f64::from(pixel_shift::CLIP_FRACTION) * (white - black);
        let (ax, ay, st, w, h) = (
            f.active.x,
            f.active.y,
            f.stride,
            f.active.width,
            f.active.height,
        );
        out.data[ay * st..(ay + h) * st]
            .par_chunks_mut(st)
            .for_each(|row| {
                for v in &mut row[ax..ax + w] {
                    let s = f64::from(*v);
                    if s < pin {
                        *v = (black + (s - black) * g).round().clamp(0.0, white) as u16;
                    }
                }
            });
        out
    }

    /// The default gate's verdict on a group (windows first, the witness's
    /// where the windows cannot place it), whether a retake would help, the
    /// witness's verdict alone, and a line of numbers.
    fn qf_judge(
        four: [&strehl_raw::Frame; 4],
        noise: &strehl_core::noise::NoiseModel,
    ) -> (String, bool, String, String) {
        let r = ResidualMode::Compensate;
        let (gm, _) = measure_with_tiles(four, noise);
        let witness = judge(&gm, r).unwrap_or_else(|| "pass".into());
        let (wm, rec) = measure_windows(four, noise, r, &gm);
        let first = wm.as_ref().map(pairs_from_windows);
        let (verdict, retake) = match &first {
            Some(m) => (
                format!(
                    "windows placed -> {}",
                    judge(m, r).unwrap_or_else(|| "pass".into())
                ),
                retake_helps(m, r),
            ),
            None => (
                format!("windows NOT placed -> witness: {witness}"),
                retake_helps(&gm, r),
            ),
        };
        let local = |m: &GroupMeasurement| m.witness.as_ref().map_or(f64::NAN, |w| w.local_px);
        let mut line = format!(
            "local p99 witness {:.4} windows {:.4}; witness structure {:?} gains {:?} offsets {:?};",
            local(&gm),
            first.as_ref().map_or(f64::NAN, local),
            gm.check.precision[1..]
                .iter()
                .map(|p| (p * 1e3).round() / 1e3)
                .collect::<Vec<_>>(),
            gm.check.gains[1..]
                .iter()
                .map(|p| (p * 1e4).round() / 1e4)
                .collect::<Vec<_>>(),
            &gm.check.offsets[1..],
        );
        for (k, p) in rec.placement.members.iter().enumerate() {
            line.push_str(&format!(
                " m{} ({:+.3}, {:+.3}) gain {:.4} used {} {};",
                k + 2,
                p.position[0],
                p.position[1],
                p.gain,
                p.windows_used,
                p.reason.unwrap_or("accepted")
            ));
        }
        (verdict, retake, witness, line)
    }

    ///   QF_GROUPS="a1,a2,a3,a4;b1,b2,b3,b4" QF_GAINS="1,0.98,0.95,0.9" QF_MEMBER=3
    ///   QF_PLANT=member1.ARW.straw QF_MOVES="0.5,1,2" [STREHL_GROUP_CHECK_GAIN=on]
    ///   cargo test --release -p strehl-cli --lib qf_gain_fallback -- --ignored --nocapture
    #[test]
    #[ignore = "lane qf-gate: needs real RAWs; minutes in release"]
    fn qf_gain_fallback() {
        let arm = if group_check_gain_setting().expect("the switch") {
            "ON"
        } else {
            "off"
        };
        let list = |key: &str, default: &str| -> Vec<f64> {
            std::env::var(key)
                .unwrap_or_else(|_| default.into())
                .split(',')
                .map(|s| s.trim().parse().expect("a number"))
                .collect()
        };
        let gains = list("QF_GAINS", "1");
        let moves = list("QF_MOVES", "0.5");
        let who: usize = std::env::var("QF_MEMBER")
            .ok()
            .and_then(|s| s.parse().ok())
            .unwrap_or(3);
        let noise_of = |f: &strehl_raw::Frame| {
            strehl_core::profile::noise_model_for(
                &f.camera,
                f.iso,
                strehl_core::noise::Levels {
                    black: f.levels.black,
                    white: f.levels.white,
                },
            )
        };
        let report =
            |tag: &str, frames: &[strehl_raw::Frame], noise: &strehl_core::noise::NoiseModel| {
                let four = [&frames[0], &frames[1], &frames[2], &frames[3]];
                let (v, retake, w, line) = qf_judge(four, noise);
                eprintln!("QF {arm} {tag} | {v} | retake {retake} | witness alone: {w} | {line}");
            };
        for group in std::env::var("QF_GROUPS")
            .unwrap_or_default()
            .split(';')
            .filter(|g| !g.trim().is_empty())
        {
            let paths: Vec<&str> = group.split(',').map(str::trim).collect();
            assert_eq!(paths.len(), 4, "four members");
            let real: Vec<strehl_raw::Frame> = paths
                .iter()
                .map(|p| strehl_raw::decode(std::path::Path::new(p)).expect("decode"))
                .collect();
            let noise = noise_of(&real[0]);
            let name = std::path::Path::new(paths[0])
                .file_name()
                .unwrap()
                .to_string_lossy()
                .to_string();
            for &g in &gains {
                let frames: Vec<strehl_raw::Frame> = real
                    .iter()
                    .enumerate()
                    .map(|(k, f)| {
                        if k + 1 == who && g != 1.0 {
                            qf_scaled(f, g)
                        } else {
                            f.clone()
                        }
                    })
                    .collect();
                report(&format!("{name} m{who} x{g:.3}"), &frames, &noise);
            }
        }
        // Planted: a group made from a real member 1 at measured places
        // (group 2 of the 8 s repeat set, as the windows placed it), still or
        // with a subject patch of member 3 (a ninth of the area round the
        // best window) moved by each of `QF_MOVES` photosites, at each gain.
        if let Ok(path) = std::env::var("QF_PLANT") {
            let f = strehl_raw::decode(std::path::Path::new(&path)).expect("decode");
            let noise = noise_of(&f);
            let (planes, w, h) = scene(&f, false);
            let base = [0.31, 0.17];
            let set = [[-0.091, -0.894], [0.924, -0.900], [0.572, 0.111]];
            let offs: Vec<[f64; 2]> = std::iter::once([0.0, 0.0]).chain(set).collect();
            let at = |k: usize, extra: f64| {
                member(
                    &f,
                    &planes,
                    (w, h),
                    [base[0] + offs[k][0] + extra, base[1] + offs[k][1]],
                    &noise,
                    k as u64 + 11,
                )
            };
            let fixed: Vec<strehl_raw::Frame> = (0..4).map(|k| at(k, 0.0)).collect();
            let best = {
                let four = [&fixed[0], &fixed[1], &fixed[2], &fixed[3]];
                let (gm, _) = measure_with_tiles(four, &noise);
                let (_, rec) = measure_windows(four, &noise, ResidualMode::Compensate, &gm);
                rec.placement.windows[0]
            };
            let (cx, cy) = (best[0] + 256, best[1] + 256);
            let (x0, x1, y0, y1) = (
                cx.saturating_sub(w / 6),
                (cx + w / 6).min(w),
                cy.saturating_sub(h / 6),
                (cy + h / 6).min(h),
            );
            let moved_by = |mv: f64| {
                let full = at(2, mv);
                let mut m = fixed[2].clone();
                let (ax, ay, st) = (f.active.x, f.active.y, f.stride);
                for y in y0..y1 {
                    let o = (ay + y) * st + ax;
                    m.data[o + x0..o + x1].copy_from_slice(&full.data[o + x0..o + x1]);
                }
                m
            };
            let mut arms: Vec<(String, strehl_raw::Frame)> =
                vec![("still".into(), fixed[2].clone())];
            for &mv in &moves {
                arms.push((format!("subject-moved-{mv}"), moved_by(mv)));
            }
            for (tag, m3) in arms {
                for &g in &gains {
                    let frames: Vec<strehl_raw::Frame> = vec![
                        fixed[0].clone(),
                        fixed[1].clone(),
                        if g != 1.0 {
                            qf_scaled(&m3, g)
                        } else {
                            m3.clone()
                        },
                        fixed[3].clone(),
                    ];
                    report(&format!("PLANT {tag} m3 x{g:.3}"), &frames, &noise);
                }
            }
        }
    }

    // Reviewer qf-review-gate (quality fixes 2026-12-18): attacks on the gain
    // term. Test-only; nothing here runs in a render.

    /// The noise model of `f`'s camera, ISO and levels.
    fn qr_noise(f: &strehl_raw::Frame) -> strehl_core::noise::NoiseModel {
        strehl_core::profile::noise_model_for(
            &f.camera,
            f.iso,
            strehl_core::noise::Levels {
                black: f.levels.black,
                white: f.levels.white,
            },
        )
    }

    /// `f` with its signal above black multiplied by `g[c]` at each
    /// photosite of colour `c` (red, green, blue): a change of light whose
    /// colour changed as well. As [`qf_scaled`]: a pinned sample stays
    /// pinned and the result is clamped to white.
    fn qr_scaled_rgb(f: &strehl_raw::Frame, g: [f64; 3]) -> strehl_raw::Frame {
        let mut out = f.clone();
        let (black, white) = (f64::from(f.levels.black), f64::from(f.levels.white));
        let pin = black + f64::from(pixel_shift::CLIP_FRACTION) * (white - black);
        let (ax, ay, st, w, h) = (
            f.active.x,
            f.active.y,
            f.stride,
            f.active.width,
            f.active.height,
        );
        out.data[ay * st..(ay + h) * st]
            .par_chunks_mut(st)
            .enumerate()
            .for_each(|(y, row)| {
                for x in 0..w {
                    let v = &mut row[ax + x];
                    let s = f64::from(*v);
                    if s < pin {
                        let c = pixel_shift::cfa_colour(x as isize, y as isize);
                        *v = (black + (s - black) * g[c]).round().clamp(0.0, white) as u16;
                    }
                }
            });
        out
    }

    /// Attack 2: planted subject moves crossed with changes of light, on
    /// each texture of `QR_PLANTS` (`;`-separated member-1 RAWs), moved
    /// along `x`, `y` or the diagonal `d` (that length along the diagonal),
    /// in this process's arm (`STREHL_GROUP_CHECK_GAIN`). The group is
    /// [`qf_gain_fallback`]'s plant: four members resampled from the
    /// texture at measured places, member 3's subject patch (a ninth of the
    /// frame round the best window) moved, member 3 then scaled.
    ///   QR_PLANTS="a;b" QR_MOVES="0.2,0.5" QR_AXES="x,y,d" QR_GAINS="1,0.9"
    ///   cargo test --release -p strehl-cli --lib qr_move_gain_map -- --ignored --nocapture
    #[test]
    #[ignore = "reviewer qf-review-gate: needs real RAWs; minutes in release"]
    fn qr_move_gain_map() {
        let arm = if group_check_gain_setting().expect("the switch") {
            "ON"
        } else {
            "off"
        };
        let list = |key: &str, default: &str| -> Vec<f64> {
            std::env::var(key)
                .unwrap_or_else(|_| default.into())
                .split(',')
                .map(|s| s.trim().parse().expect("a number"))
                .collect()
        };
        let gains = list("QR_GAINS", "1");
        let moves = list("QR_MOVES", "0.5");
        let axes: Vec<String> = std::env::var("QR_AXES")
            .unwrap_or_else(|_| "x".into())
            .split(',')
            .map(|s| s.trim().to_string())
            .collect();
        for path in std::env::var("QR_PLANTS")
            .expect("QR_PLANTS")
            .split(';')
            .filter(|p| !p.trim().is_empty())
        {
            let path = std::path::Path::new(path.trim());
            let f = strehl_raw::decode(path).expect("decode");
            let tex = format!(
                "{}/{}",
                path.parent()
                    .and_then(|p| p.file_name())
                    .map(|s| s.to_string_lossy().to_string())
                    .unwrap_or_default(),
                path.file_name().unwrap().to_string_lossy()
            );
            let noise = qr_noise(&f);
            let (planes, w, h) = scene(&f, false);
            let base = [0.31, 0.17];
            let set = [[-0.091, -0.894], [0.924, -0.900], [0.572, 0.111]];
            let offs: Vec<[f64; 2]> = std::iter::once([0.0, 0.0]).chain(set).collect();
            let at = |k: usize, d: [f64; 2]| {
                member(
                    &f,
                    &planes,
                    (w, h),
                    [base[0] + offs[k][0] + d[0], base[1] + offs[k][1] + d[1]],
                    &noise,
                    k as u64 + 11,
                )
            };
            let fixed: Vec<strehl_raw::Frame> = (0..4).map(|k| at(k, [0.0, 0.0])).collect();
            let best = {
                let four = [&fixed[0], &fixed[1], &fixed[2], &fixed[3]];
                let (gm, _) = measure_with_tiles(four, &noise);
                let (_, rec) = measure_windows(four, &noise, ResidualMode::Compensate, &gm);
                rec.placement.windows[0]
            };
            let (cx, cy) = (best[0] + 256, best[1] + 256);
            let (x0, x1, y0, y1) = (
                cx.saturating_sub(w / 6),
                (cx + w / 6).min(w),
                cy.saturating_sub(h / 6),
                (cy + h / 6).min(h),
            );
            let mut cases: Vec<(String, [f64; 2])> = vec![("still 0".into(), [0.0, 0.0])];
            for axis in &axes {
                for &mv in &moves {
                    let r = mv * std::f64::consts::FRAC_1_SQRT_2;
                    let d = match axis.as_str() {
                        "x" => [mv, 0.0],
                        "y" => [0.0, mv],
                        "d" => [r, r],
                        other => panic!("axis {other}"),
                    };
                    cases.push((format!("{axis} {mv}"), d));
                }
            }
            for (tag, d) in cases {
                let m3 = if d == [0.0, 0.0] {
                    fixed[2].clone()
                } else {
                    let full = at(2, d);
                    let mut m = fixed[2].clone();
                    let (ax, ay, st) = (f.active.x, f.active.y, f.stride);
                    for y in y0..y1 {
                        let o = (ay + y) * st + ax;
                        m.data[o + x0..o + x1].copy_from_slice(&full.data[o + x0..o + x1]);
                    }
                    m
                };
                for &g in &gains {
                    let scaled = if g != 1.0 {
                        qf_scaled(&m3, g)
                    } else {
                        m3.clone()
                    };
                    let four = [&fixed[0], &fixed[1], &scaled, &fixed[3]];
                    let (v, retake, wv, line) = qf_judge(four, &noise);
                    eprintln!(
                        "QR {arm} {tex} | {tag} | x{g:.3} | {v} | retake {retake} | witness alone: {wv} | {line}"
                    );
                }
            }
        }
    }

    /// Attack 3: how a group's members differ in light from member 1 once
    /// the one gain the gate measured is divided out, per colour and per
    /// place, and what an assembly at the group's integer offsets weaves of
    /// it. For each group of `QR_GROUPS` (`;`-separated, four `,`-separated
    /// RAWs) and each plant of `QR_SCALES` (`;`-separated `r,g,b` factors
    /// for member `QR_MEMBER`, default 3; `1,1,1` the group as shot): the
    /// gate in this process's arm (witness, windows first); the gains the
    /// assembly divides by (the windows' where they place the group, else
    /// the witness's); then over blocks of `QR_BLOCK` photosites (default
    /// 256) of the active area, per member and colour, the block's mean
    /// over member 1's at the integer offsets, over the member's gain.
    ///
    /// The weave: each output site takes red, two greens and blue from the
    /// members `site_members` names, divided by their gains, as the default
    /// assembly's `measured_rows` does (no residual shift, no flat). Per
    /// block and channel, the mean over each of the four site parities
    /// against the block's mean; `coh` is that pattern averaged over the
    /// blocks with signal (weight: the block's mean), a fixed pattern a
    /// member's light leaves at every site of its parity; `rms` is its
    /// spread over blocks (detail at the half-photosite frequency and noise
    /// read the same way, with random sign). Blocks with a sample at or
    /// over the pin (`CLIP_FRACTION`) in any member are left out of the
    /// weave and summed apart (`hl`: the sites with a pinned sample, all
    /// blocks pooled).
    ///   QR_GROUPS="a,b,c,d" QR_SCALES="1,1,1;0.9,0.9,0.9" [STREHL_GROUP_CHECK_GAIN=on]
    ///   cargo test --release -p strehl-cli --lib qr_gain_weave -- --ignored --nocapture
    #[test]
    #[ignore = "reviewer qf-review-gate: needs real RAWs; minutes in release"]
    fn qr_gain_weave() {
        let arm = if group_check_gain_setting().expect("the switch") {
            "ON"
        } else {
            "off"
        };
        let block: usize = std::env::var("QR_BLOCK")
            .ok()
            .and_then(|s| s.parse().ok())
            .unwrap_or(256);
        let who: usize = std::env::var("QR_MEMBER")
            .ok()
            .and_then(|s| s.parse().ok())
            .unwrap_or(3);
        let scales: Vec<[f64; 3]> = std::env::var("QR_SCALES")
            .unwrap_or_else(|_| "1,1,1".into())
            .split(';')
            .filter(|s| !s.trim().is_empty())
            .map(|s| {
                let v: Vec<f64> = s
                    .split(',')
                    .map(|t| t.trim().parse().expect("a number"))
                    .collect();
                [v[0], v[1], v[2]]
            })
            .collect();
        for group in std::env::var("QR_GROUPS")
            .expect("QR_GROUPS")
            .split(';')
            .filter(|g| !g.trim().is_empty())
        {
            let paths: Vec<&str> = group.split(',').map(str::trim).collect();
            assert_eq!(paths.len(), 4, "four members");
            let real: Vec<strehl_raw::Frame> = paths
                .par_iter()
                .map(|p| strehl_raw::decode(std::path::Path::new(p)).expect("decode"))
                .collect();
            let noise = qr_noise(&real[0]);
            let name = format!(
                "{}/{}",
                std::path::Path::new(paths[0])
                    .parent()
                    .and_then(|p| p.file_name())
                    .map(|s| s.to_string_lossy().to_string())
                    .unwrap_or_default(),
                std::path::Path::new(paths[0])
                    .file_name()
                    .unwrap()
                    .to_string_lossy()
            );
            for s in &scales {
                let frames: Vec<strehl_raw::Frame> = real
                    .iter()
                    .enumerate()
                    .map(|(k, f)| {
                        if k + 1 == who && *s != [1.0; 3] {
                            qr_scaled_rgb(f, *s)
                        } else {
                            f.clone()
                        }
                    })
                    .collect();
                let four = [&frames[0], &frames[1], &frames[2], &frames[3]];
                let r = ResidualMode::Compensate;
                let (gm, _) = measure_with_tiles(four, &noise);
                let (wm, _) = measure_windows(four, &noise, r, &gm);
                let used = wm
                    .as_ref()
                    .map(pairs_from_windows)
                    .unwrap_or_else(|| gm.clone());
                let verdict = judge(&used, r).unwrap_or_else(|| "pass".into());
                let c = &used.check;
                let head = format!(
                    "QRW {arm} {name} m{who} x[{:.3},{:.3},{:.3}] | {} | {verdict} | offsets {:?} gains {:?} witness gains {:?} structure {:?}",
                    s[0],
                    s[1],
                    s[2],
                    if wm.is_some() { "windows" } else { "witness" },
                    &c.offsets[1..],
                    c.gains[1..]
                        .iter()
                        .map(|g| (g * 1e4).round() / 1e4)
                        .collect::<Vec<_>>(),
                    gm.check.gains[1..]
                        .iter()
                        .map(|g| (g * 1e4).round() / 1e4)
                        .collect::<Vec<_>>(),
                    gm.check.precision[1..]
                        .iter()
                        .map(|g| (g * 1e3).round() / 1e3)
                        .collect::<Vec<_>>(),
                );
                if !c.parities {
                    eprintln!("{head} | no parities: not woven");
                    continue;
                }
                eprintln!("{head}");
                let stats = qr_weave_stats(four, &c.offsets, &c.gains, block);
                for line in stats {
                    eprintln!(
                        "QRW {arm} {name} m{who} x[{:.3},{:.3},{:.3}] | {line}",
                        s[0], s[1], s[2]
                    );
                }
            }
        }
    }

    /// [`qr_gain_weave`]'s numbers for a group at integer `offsets` with
    /// `gains`, as printable lines.
    fn qr_weave_stats(
        four: [&strehl_raw::Frame; 4],
        offsets: &[(isize, isize); 4],
        gains: &[f64; 4],
        block: usize,
    ) -> Vec<String> {
        let f0 = four[0];
        let (w, h) = (f0.active.width, f0.active.height);
        let black = f64::from(f0.levels.black);
        let pin = f64::from(pixel_shift::CLIP_FRACTION) * (f64::from(f0.levels.white) - black);
        let wb = crate::align_cmd::wb_gains(&f0.wb_coeffs).map(f64::from);
        let reach = offsets
            .iter()
            .map(|o| o.0.unsigned_abs().max(o.1.unsigned_abs()))
            .max()
            .unwrap_or(0)
            + 2;
        let at = |j: usize, x: isize, y: isize| -> f64 {
            let f = four[j];
            let (ox, oy) = offsets[j];
            let bx = (f.active.x as isize + x + ox) as usize;
            let by = (f.active.y as isize + y + oy) as usize;
            f64::from(f.data[by * f.stride + bx]) - black
        };
        let (nbx, nby) = ((w - 2 * reach) / block, (h - 2 * reach) / block);
        // Per block: per member j and colour c, the member's mean at its own
        // photosites of that colour (at the offsets) [sum, n]; the weave's
        // per-parity sums of the three channels; whether a sample is pinned.
        struct Block {
            colour: [[[f64; 2]; 3]; 4],
            weave: [[f64; 4]; 3],
            sites: [f64; 4],
            pinned: bool,
            hl: [[f64; 4]; 3],
            hl_sites: [f64; 4],
            left: bool,
            top: bool,
        }
        let blocks: Vec<Block> = (0..nbx * nby)
            .into_par_iter()
            .map(|b| {
                let (bx, by) = (b % nbx, b / nbx);
                let (x0, y0) = (reach + bx * block, reach + by * block);
                let mut out = Block {
                    colour: [[[0.0; 2]; 3]; 4],
                    weave: [[0.0; 4]; 3],
                    sites: [0.0; 4],
                    pinned: false,
                    hl: [[0.0; 4]; 3],
                    hl_sites: [0.0; 4],
                    left: x0 + block / 2 < w / 2,
                    top: y0 + block / 2 < h / 2,
                };
                for y in y0..y0 + block {
                    for x in x0..x0 + block {
                        let (xi, yi) = (x as isize, y as isize);
                        for (j, colour) in out.colour.iter_mut().enumerate() {
                            let (ox, oy) = offsets[j];
                            let c = pixel_shift::cfa_colour(xi + ox, yi + oy);
                            colour[c][0] += at(j, xi, yi);
                            colour[c][1] += 1.0;
                        }
                        let sm = pixel_shift::site_members(offsets, xi, yi);
                        let raw = [
                            at(sm[0], xi, yi),
                            at(sm[1], xi, yi),
                            at(sm[2], xi, yi),
                            at(sm[3], xi, yi),
                        ];
                        let clipped = raw.iter().any(|v| *v >= pin);
                        let v = [
                            raw[0] / gains[sm[0]] * wb[0],
                            0.5 * (raw[1] / gains[sm[1]] + raw[2] / gains[sm[2]]) * wb[1],
                            raw[3] / gains[sm[3]] * wb[2],
                        ];
                        let p = (x & 1) + 2 * (y & 1);
                        if clipped {
                            out.pinned = true;
                            for (acc, val) in out.hl.iter_mut().zip(v) {
                                acc[p] += val;
                            }
                            out.hl_sites[p] += 1.0;
                        } else {
                            for (acc, val) in out.weave.iter_mut().zip(v) {
                                acc[p] += val;
                            }
                            out.sites[p] += 1.0;
                        }
                    }
                }
                out
            })
            .collect();
        let mut lines = Vec::new();
        // Colour: per member j > 0 and colour, the ratio of means over the
        // blocks with signal, over the member's gain, minus 1, in per cent:
        // whole frame (sum over blocks), and the blocks' weighted 10th, 50th
        // and 90th percentiles; halves left/right and top/bottom.
        let floor = 20.0;
        for (j, gain) in gains.iter().enumerate().skip(1) {
            let mut line = format!("colour m{} gain {gain:.4}:", j + 1);
            for (c, cname) in ["R", "G", "B"].iter().enumerate() {
                let mut per: Vec<(f64, f64)> = Vec::new();
                let (mut s0, mut sj) = (0.0, 0.0);
                let mut halves = [[0.0f64; 2]; 4];
                for b in blocks.iter().filter(|b| !b.pinned) {
                    let m0 = b.colour[0][c][0] / b.colour[0][c][1].max(1.0);
                    let mj = b.colour[j][c][0] / b.colour[j][c][1].max(1.0);
                    if m0 < floor {
                        continue;
                    }
                    s0 += m0;
                    sj += mj;
                    per.push((mj / m0 / *gain - 1.0, m0));
                    for (k, on) in [b.left, !b.left, b.top, !b.top].iter().enumerate() {
                        if *on {
                            halves[k][0] += m0;
                            halves[k][1] += mj;
                        }
                    }
                }
                per.sort_by(|a, b| a.0.total_cmp(&b.0));
                let total: f64 = per.iter().map(|p| p.1).sum();
                let q = |f: f64| {
                    let mut acc = 0.0;
                    for p in &per {
                        acc += p.1;
                        if acc >= f * total {
                            return p.0;
                        }
                    }
                    f64::NAN
                };
                let half = |k: usize| (halves[k][1] / halves[k][0] / *gain - 1.0) * 100.0;
                line.push_str(&format!(
                    " {cname} {:+.2}% (blocks {} p10 {:+.2} p50 {:+.2} p90 {:+.2}; L {:+.2} R {:+.2} T {:+.2} B {:+.2})",
                    (sj / s0 / *gain - 1.0) * 100.0,
                    per.len(),
                    q(0.1) * 100.0,
                    q(0.5) * 100.0,
                    q(0.9) * 100.0,
                    half(0),
                    half(1),
                    half(2),
                    half(3),
                ));
            }
            lines.push(line);
        }
        // The weave.
        let mut line = String::from("weave (unpinned blocks with signal):");
        for (ch, cname) in ["R", "G", "B"].iter().enumerate() {
            let mut coh = [0.0f64; 4];
            let mut wsum = 0.0;
            let mut sq = 0.0;
            let mut n = 0usize;
            for b in blocks.iter().filter(|b| !b.pinned) {
                let total: f64 = b.weave[ch].iter().sum();
                let sites: f64 = b.sites.iter().sum();
                let mean = total / sites.max(1.0);
                if mean < floor || b.sites.iter().any(|s| *s < 1.0) {
                    continue;
                }
                let q: Vec<f64> = (0..4)
                    .map(|p| b.weave[ch][p] / b.sites[p] / mean - 1.0)
                    .collect();
                for p in 0..4 {
                    coh[p] += mean * q[p];
                }
                wsum += mean;
                sq += q.iter().map(|v| v * v).sum::<f64>() / 4.0;
                n += 1;
            }
            let coh = coh.map(|v| v / wsum.max(f64::MIN_POSITIVE) * 100.0);
            let amp = (coh.iter().map(|v| v * v).sum::<f64>() / 4.0).sqrt();
            line.push_str(&format!(
                " {cname} coh {:.3}% [{:+.3} {:+.3} {:+.3} {:+.3}] rms {:.3}% (blocks {n});",
                amp,
                coh[0],
                coh[1],
                coh[2],
                coh[3],
                (sq / n.max(1) as f64).sqrt() * 100.0
            ));
        }
        lines.push(line);
        let mut line = String::from("weave at pinned sites (all blocks pooled):");
        let hl_sites = blocks.iter().fold([0.0f64; 4], |mut a, b| {
            for (t, v) in a.iter_mut().zip(b.hl_sites) {
                *t += v;
            }
            a
        });
        for (ch, cname) in ["R", "G", "B"].iter().enumerate() {
            let sums = blocks.iter().fold([0.0f64; 4], |mut a, b| {
                for (t, v) in a.iter_mut().zip(b.hl[ch]) {
                    *t += v;
                }
                a
            });
            let mean = sums.iter().sum::<f64>() / hl_sites.iter().sum::<f64>().max(1.0);
            let q: Vec<f64> = (0..4)
                .map(|p| (sums[p] / hl_sites[p].max(1.0) / mean - 1.0) * 100.0)
                .collect();
            line.push_str(&format!(
                " {cname} [{:+.2} {:+.2} {:+.2} {:+.2}]%",
                q[0], q[1], q[2], q[3]
            ));
        }
        line.push_str(&format!(" sites {:?}", hl_sites.map(|v| v as u64)));
        lines.push(line);
        lines
    }

    /// Attack 4: the device's group check against the CPU's, every number
    /// bit for bit, without and with the gain term, on groups of
    /// `QR_GROUPS` with member `QR_MEMBER` (default 3) scaled by each of
    /// `QR_GAINS` (to bring the gain-blind fit to and past its limit).
    ///   QR_GROUPS="a,b,c,d;..." QR_GAINS="1,0.97,0.95,0.9,1.1"
    ///   cargo test --release -p strehl-cli --lib qr_device_scaled -- --ignored --nocapture
    #[cfg(feature = "gpu")]
    #[test]
    #[ignore = "reviewer qf-review-gate: needs real captures and a Vulkan GPU with f64"]
    fn qr_device_scaled() {
        let r = ResidualMode::Compensate;
        let who: usize = std::env::var("QR_MEMBER")
            .ok()
            .and_then(|s| s.parse().ok())
            .unwrap_or(3);
        let gains: Vec<f64> = std::env::var("QR_GAINS")
            .unwrap_or_else(|_| "1".into())
            .split(',')
            .map(|s| s.trim().parse().expect("a number"))
            .collect();
        let mut compared = 0usize;
        for group in std::env::var("QR_GROUPS")
            .expect("QR_GROUPS")
            .split(';')
            .filter(|g| !g.trim().is_empty())
        {
            let paths: Vec<&str> = group.split(',').map(str::trim).collect();
            let real: Vec<strehl_raw::Frame> = paths
                .par_iter()
                .map(|p| strehl_raw::decode(std::path::Path::new(p)).expect("decode"))
                .collect();
            let noise = qr_noise(&real[0]);
            let plane = noise.plane(strehl_core::CfaPlane::G1);
            for &g in &gains {
                let frames: Vec<strehl_raw::Frame> = real
                    .iter()
                    .enumerate()
                    .map(|(k, f)| {
                        if k + 1 == who && g != 1.0 {
                            qf_scaled(f, g)
                        } else {
                            f.clone()
                        }
                    })
                    .collect();
                let f = [&frames[0], &frames[1], &frames[2], &frames[3]];
                let m = views_of(f);
                let mut line = format!("QRDEV {} x{g:.3}", paths[0]);
                for gain in [false, true] {
                    let cpu = strehl_gpu::group_check::cpu_group_check_gain(
                        &m,
                        CHECK_SEARCH,
                        CHECK_STEP,
                        CHECK_TILE,
                        plane,
                        gain,
                    );
                    let dev = strehl_gpu::group_check::group_check_gain_term(
                        &m,
                        CHECK_SEARCH,
                        CHECK_STEP,
                        CHECK_TILE,
                        plane,
                        gain,
                    )
                    .expect("a device group check");
                    let (a, b) = (
                        strehl_gpu::group_check::check_bits(&cpu),
                        strehl_gpu::group_check::check_bits(&dev),
                    );
                    let differ = a.iter().zip(&b).filter(|(x, y)| x != y).count();
                    assert!(
                        a.len() == b.len() && differ == 0,
                        "{} x{g} gain {gain}: {differ} of {} numbers differ",
                        paths[0],
                        a.len()
                    );
                    let cm =
                        finish_measurement(f, &noise, check_from_fits(cpu.fits), cpu.witness).0;
                    let cli = measure_impl_with(f, &noise, false, gain).0;
                    // `Debug` prints every float round-trip exactly.
                    assert_eq!(
                        format!("{cli:?}"),
                        format!("{cm:?}"),
                        "{} x{g} gain {gain}",
                        paths[0]
                    );
                    line.push_str(&format!(
                        " | {} {} structure {:?} numbers {}",
                        if gain { "ON" } else { "off" },
                        judge(&cm, r).unwrap_or_else(|| "pass".into()),
                        cm.check.precision[1..]
                            .iter()
                            .map(|p| (p * 1e3).round() / 1e3)
                            .collect::<Vec<_>>(),
                        a.len()
                    ));
                    compared += 1;
                }
                eprintln!("{line}");
            }
        }
        eprintln!("QRDEV compared {compared} measurements, every number equal");
        assert!(compared > 0);
    }
}
