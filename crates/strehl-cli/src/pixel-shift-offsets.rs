//! Frontier plan P4 step 2 (`STREHL_PIXEL_SHIFT_OFFSETS`): when the witness
//! measurement cannot place a group's members, measure them again from the
//! group's own structure ([`strehl_core::pixel_shift_windows`]) before the
//! gate refuses it.
//!
//! `witness` (unset, empty; the default) changes nothing. `windows`: a group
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
    /// The witness measurement alone (the default).
    #[default]
    Witness,
    /// The witness, and the group's own windows where the witness failed.
    Windows,
}

impl OffsetsMode {
    /// Unset, empty or `witness`: [`OffsetsMode::Witness`]; `windows`.
    pub fn parse(value: Option<&str>) -> Result<Self> {
        match value.map(str::trim) {
            None | Some("") | Some("witness") => Ok(Self::Witness),
            Some("windows") => Ok(Self::Windows),
            Some(other) => {
                anyhow::bail!("{OFFSETS_ENV}: expected witness or windows, got {other:?}")
            }
        }
    }

    pub fn from_env() -> Result<Self> {
        match std::env::var(OFFSETS_ENV) {
            Err(std::env::VarError::NotPresent) => Ok(Self::Witness),
            Err(e) => Err(e).context(OFFSETS_ENV),
            Ok(v) => Self::parse(Some(&v)),
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            Self::Witness => "witness",
            Self::Windows => "windows",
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
    windows::settings(windows::level_floor_dn(g.read_floor_dn(), g.gain_dn_per_e))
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
    let placement = windows::measure(&m, &window_settings(noise));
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
    let w = c.parities.then(|| {
        pixel_shift::witness_without_ptc(
            &m,
            &c.offsets,
            &c.gains,
            |s| noise.variance(strehl_core::CfaPlane::G1, s),
            CHECK_TILE,
        )
    });
    let (measured, _) = finish_measurement(frames, c, w);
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

    #[test]
    fn the_switch_parses_and_defaults_to_witness() {
        assert_eq!(OffsetsMode::parse(None).unwrap(), OffsetsMode::Witness);
        for v in ["", " ", "witness", " witness "] {
            assert_eq!(OffsetsMode::parse(Some(v)).unwrap(), OffsetsMode::Witness);
        }
        assert_eq!(
            OffsetsMode::parse(Some("windows")).unwrap(),
            OffsetsMode::Windows
        );
        for bad in ["on", "Windows", "1", "window"] {
            let e = OffsetsMode::parse(Some(bad)).unwrap_err().to_string();
            assert!(e.contains(OFFSETS_ENV), "{bad}: {e}");
        }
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
}
