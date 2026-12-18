use super::*;

/// SplitMix64, the same on every platform.
struct Rng(u64);
impl Rng {
    fn u(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
    fn normal(&mut self) -> f64 {
        let u1 = self.u().max(1e-300);
        let u2 = self.u();
        (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos()
    }
}

const BLACK: f32 = 512.0;
const WHITE: f32 = 15360.0;
/// Buffer margin around the active area, photosites.
const PAD: usize = 8;

/// A band-limited grey texture: random cosines, uniform over the disc of
/// frequencies up to `fmax` cycles a photosite, under a Gaussian blur of
/// 0.72 photosite (the rig's 1.7 px full width at half maximum), evaluated
/// separably (each wave's phase is a sum of an x term and a y term).
struct Texture {
    waves: Vec<(f64, f64, f64, f64)>,
}

impl Texture {
    fn new(seed: u64) -> Self {
        Self::band(seed, 0.2)
    }

    fn band(seed: u64, fmax: f64) -> Self {
        let mut r = Rng(seed);
        let n = 64;
        let waves = (0..n)
            .map(|_| {
                let f = fmax * r.u().sqrt();
                let a = std::f64::consts::TAU * r.u();
                let mtf = (-2.0 * std::f64::consts::PI.powi(2) * 0.72f64.powi(2) * f * f).exp();
                (
                    f * a.cos(),
                    f * a.sin(),
                    600.0 / (n as f64).sqrt() * mtf,
                    std::f64::consts::TAU * r.u(),
                )
            })
            .collect();
        Self { waves }
    }
}

/// One member's buffer: photosite `q` (active coordinates) sees
/// `level(q - shift) * (1 + texture(q - shift) / 1500)` where `lit` says the
/// scene is lit there (else `dark` DN), plus the fixed pattern `fixed` at
/// the photosite itself (it does not move with the scene), plus noise.
#[allow(clippy::too_many_arguments)]
fn member(
    tex: &Texture,
    shift: [f64; 2],
    (w, h): (usize, usize),
    lit: &dyn Fn(f64, f64) -> bool,
    dark: f64,
    fixed: &[f32],
    seed: u64,
) -> Vec<u16> {
    let (stride, bh) = (w + 2 * PAD, h + 2 * PAD);
    // Separable tables: for wave j, cos(ax + by + p) = cos(ax + p) cos(by) -
    // sin(ax + p) sin(by), at x - shift_x and y - shift_y.
    let tx: Vec<Vec<(f64, f64)>> = tex
        .waves
        .iter()
        .map(|&(fx, _, _, p)| {
            (0..stride)
                .map(|bx| {
                    let x = bx as f64 - PAD as f64 - shift[0];
                    let t = std::f64::consts::TAU * fx * x + p;
                    (t.cos(), t.sin())
                })
                .collect()
        })
        .collect();
    let ty: Vec<Vec<(f64, f64)>> = tex
        .waves
        .iter()
        .map(|&(_, fy, _, _)| {
            (0..bh)
                .map(|by| {
                    let y = by as f64 - PAD as f64 - shift[1];
                    let t = std::f64::consts::TAU * fy * y;
                    (t.cos(), t.sin())
                })
                .collect()
        })
        .collect();
    let mut rng = Rng(seed);
    let mut data = vec![0u16; stride * bh];
    for by in 0..bh {
        for bx in 0..stride {
            let (x, y) = (
                bx as f64 - PAD as f64 - shift[0],
                by as f64 - PAD as f64 - shift[1],
            );
            let s = if lit(x, y) {
                let mut v = 1500.0;
                for (j, &(_, _, a, _)) in tex.waves.iter().enumerate() {
                    let (cx, sx) = tx[j][bx];
                    let (cy, sy) = ty[j][by];
                    v += a * (cx * cy - sx * sy);
                }
                v
            } else {
                dark
            };
            // Photon noise at 0.4 DN/e-, read noise 1.3 DN.
            let sigma = (0.4 * s.max(0.0) + 1.7).sqrt();
            let v =
                f64::from(BLACK) + s + f64::from(fixed[by * stride + bx]) + sigma * rng.normal();
            data[by * stride + bx] = v.round().clamp(0.0, 65535.0) as u16;
        }
    }
    data
}

fn view(data: &[u16], (w, h): (usize, usize)) -> MemberView<'_> {
    MemberView {
        data,
        stride: w + 2 * PAD,
        buffer_height: h + 2 * PAD,
        active: [PAD, PAD, w, h],
        black: BLACK,
        white: WHITE,
    }
}

/// A group of four members of `tex` at `shifts` (member 1 at zero).
fn group(
    tex: &Texture,
    shifts: [[f64; 2]; 3],
    size: (usize, usize),
    lit: &dyn Fn(f64, f64) -> bool,
    dark: f64,
    fixed: &[f32],
    seed: u64,
) -> Vec<Vec<u16>> {
    std::iter::once([0.0, 0.0])
        .chain(shifts)
        .enumerate()
        .map(|(k, s)| member(tex, s, size, lit, dark, fixed, seed + k as u64))
        .collect()
}

fn views<'a>(g: &'a [Vec<u16>], size: (usize, usize)) -> [MemberView<'a>; 4] {
    std::array::from_fn(|k| view(&g[k], size))
}

/// Two rows of six windows: 1792 x 704 cells.
const SIZE: (usize, usize) = (3584, 1408);

/// Settings for the synthetic frames: the plan's, at a 40 DN floor.
const SETTINGS: Settings = settings(40.0);

const SHIFTS: [[f64; 2]; 3] = [[0.13, -0.93], [1.08, -1.21], [0.87, 0.06]];

#[test]
fn the_level_floor_follows_the_noise_model() {
    // A7CR at ISO 100: read floor 1.334 DN (1.78 DN^2), 0.405 DN/e-.
    let f = level_floor_dn(1.78f32.sqrt(), 0.405);
    assert!((f - 43.95).abs() < 0.1, "{f}");
    assert!(level_floor_dn(1.0, 0.0).is_infinite());
}

/// The planted control: a band-limited scene sampled at known
/// sub-photosite positions, with photon and read noise, is measured back
/// within 0.02 photosite, each member accepted.
#[test]
fn planted_positions_are_measured_back() {
    let tex = Texture::new(5);
    let fixed = vec![0f32; (SIZE.0 + 2 * PAD) * (SIZE.1 + 2 * PAD)];
    let g = group(&tex, SHIFTS, SIZE, &|_, _| true, 0.0, &fixed, 11);
    let p = measure(&views(&g, SIZE), &SETTINGS);
    eprintln!("planted: {p:?}");
    assert!(p.windows.len() >= MIN_WINDOWS, "{p:?}");
    for (k, m) in p.members.iter().enumerate() {
        for (a, want) in SHIFTS[k].iter().enumerate() {
            assert!(
                (m.position[a] - want).abs() < 0.02,
                "member {}: {:?} against {:?}",
                k + 2,
                m.position,
                SHIFTS[k]
            );
        }
        assert!(m.accepted, "{m:?}");
        assert!((m.gain - 1.0).abs() < 0.01, "{m:?}");
    }
    assert!(p.accepted());
}

/// The binned cells sample at two photosites, so detail above a quarter
/// cycle a photosite aliases there and biases the binned position (the
/// round's "good to about 0.1 photosite"). A plant with detail to 0.4
/// cycles a photosite (the optics' cutoff is 0.41-0.46) under the rig's
/// blur: the binned estimate alone is off by more than a tenth (the failing
/// input for binning), the photosite-resolution refinement reads the plant
/// within 0.02.
#[test]
fn detail_above_the_binned_nyquist_needs_the_refinement() {
    let tex = Texture::band(15, 0.4);
    let fixed = vec![0f32; (SIZE.0 + 2 * PAD) * (SIZE.1 + 2 * PAD)];
    let g = group(&tex, SHIFTS, SIZE, &|_, _| true, 0.0, &fixed, 61);
    let fine = Settings {
        estimator: Estimator::Luma,
        ..SETTINGS
    };
    let p = measure(&views(&g, SIZE), &fine);
    let worst = |f: &dyn Fn(&MemberPosition) -> [f64; 2]| {
        p.members
            .iter()
            .zip(SHIFTS)
            .flat_map(|(m, s)| {
                let v = f(m);
                [(v[0] - s[0]).abs(), (v[1] - s[1]).abs()]
            })
            .fold(0f64, f64::max)
    };
    let (refined, binned) = (worst(&|m| m.position), worst(&|m| m.binned));
    eprintln!("detail to 0.4 cycles: worst error refined {refined:.4}, binned {binned:.4}; {p:?}");
    assert!(binned > 0.1, "{binned}");
    assert!(refined < 0.02, "{refined}");
    // The plan's estimator, the group check's block registration.
    let block = measure(&views(&g, SIZE), &SETTINGS);
    let bw = block
        .members
        .iter()
        .zip(SHIFTS)
        .flat_map(|(m, s)| [(m.position[0] - s[0]).abs(), (m.position[1] - s[1]).abs()])
        .fold(0f64, f64::max);
    eprintln!("detail to 0.4 cycles: block estimator worst error {bw:.4}; {block:?}");
    // MEASURED 0.0226 here (0.014 on detail to 0.2 cycles): the one
    // linear step from the nearest whole offset leaves a little; under
    // the binned 0.29 by a factor of ten.
    assert!(bw < 0.03 && block.accepted(), "{bw}");
    assert!(p.accepted());
    // The binned planes alone: the position is the binned estimate.
    let off = measure(
        &views(&g, SIZE),
        &Settings {
            estimator: Estimator::Binned,
            ..SETTINGS
        },
    );
    for (a, b) in off.members.iter().zip(&p.members) {
        assert_eq!(a.position, b.binned);
    }
}

/// Dark ground carrying the sensor's fixed pattern (the same at every
/// photosite of every member: it does not move with the scene) beside a lit
/// textured subject. The failing input: windows scored by variance over the
/// squared mean, with no level floor, choose the dark ground and read every
/// member at zero. Variance over the mean above the floor reads the plant.
#[test]
fn windows_on_the_dark_ground_read_the_fixed_pattern_and_are_refused() {
    let tex = Texture::new(9);
    let n = (SIZE.0 + 2 * PAD) * (SIZE.1 + 2 * PAD);
    let mut r = Rng(77);
    let fixed: Vec<f32> = (0..n).map(|_| (3.0 * r.normal()) as f32).collect();
    // Lit left of x = 2176 (on the windows' quarter grid): eight windows
    // wholly lit, four wholly dark. (Lit on the left half only, five
    // windows qualified and the one straddling the edge, which reads part
    // fixed pattern, was set aside by the rework's outlier rule, leaving
    // four: refused for too few windows.)
    const EDGE: usize = 2176;
    let lit = |x: f64, _y: f64| x < EDGE as f64;
    let g = group(&tex, SHIFTS, SIZE, &lit, 4.0, &fixed, 21);
    let v = views(&g, SIZE);

    // Four windows: as many as the dark half holds apart.
    let failing = Settings {
        windows: 4,
        level_floor_dn: 0.0,
        score: Score::OverMeanSquared,
        ..settings_before_review(40.0)
    };
    let bad = measure(&v, &failing);
    // The same windows under the iterated estimator: nothing accepted
    // there (the fit does not hold on the fixed pattern; MEASURED,
    // uncertainties of 0.08 to 0.3 photosite).
    let iterated = measure(
        &v,
        &Settings {
            estimator: Estimator::Iterated,
            accept_sigma: ACCEPT_SIGMA,
            ..failing
        },
    );
    assert!(iterated.members.iter().all(|m| !m.accepted), "{iterated:?}");
    eprintln!("over the squared mean, no floor: {bad:?}");
    // It chose the dark ground ...
    assert!(
        bad.windows.iter().all(|w| w[0] >= EDGE),
        "{:?}",
        bad.windows
    );
    // ... and read the fixed pattern: every member at zero, far from the
    // plant (the binned cross-correlation; the block fit there wanders,
    // windows apart by up to 1.5 photosite, and is refused).
    for m in &bad.members {
        assert!(m.binned.iter().all(|v| v.abs() < 0.05), "{m:?}");
        assert!(!m.accepted, "{m:?}");
    }

    let good = measure(&v, &SETTINGS);
    eprintln!("over the mean, above the floor: {good:?}");
    // No window wholly on the dark ground.
    assert!(good.windows.iter().all(|w| w[0] < EDGE));
    for (k, m) in good.members.iter().enumerate() {
        for (a, want) in SHIFTS[k].iter().enumerate() {
            assert!((m.position[a] - want).abs() < 0.02, "{m:?}");
        }
        assert!(m.accepted, "{m:?}");
    }

    // A frame of dark ground alone: no window clears the floor, so nothing
    // is accepted (refused by its level).
    let dark = group(&tex, SHIFTS, SIZE, &|_, _| false, 4.0, &fixed, 31);
    let none = measure(&views(&dark, SIZE), &SETTINGS);
    assert!(none.windows.is_empty() && !none.accepted(), "{none:?}");
}

/// The review of lane p4a, finding 5: a ground *above* the level floor
/// (60 DN, the floor is 40 here) carrying a strong fixed pattern (6 DN, the
/// same at every photosite of every member) beside a lit textured subject.
/// Variance over the mean ranks the subject's windows first, but there are
/// only six of them and ten are asked for, so windows on the ground are
/// chosen too. There the members register at zero. The measurement must not
/// return that: every accepted member is within 0.02 photosite of the
/// plant, and a refused one says why.
#[test]
fn a_fixed_pattern_on_a_ground_above_the_floor_is_not_read_as_the_scene() {
    let tex = Texture::new(19);
    let n = (SIZE.0 + 2 * PAD) * (SIZE.1 + 2 * PAD);
    let mut r = Rng(78);
    let fixed: Vec<f32> = (0..n).map(|_| (6.0 * r.normal()) as f32).collect();
    const EDGE: usize = 1664;
    let lit = |x: f64, _y: f64| x < EDGE as f64;
    let g = group(&tex, SHIFTS, SIZE, &lit, 60.0, &fixed, 23);
    let v = views(&g, SIZE);
    let p = measure(&v, &SETTINGS);
    eprintln!("fixed pattern above the floor: {:?}", p.windows);
    for (k, m) in p.members.iter().enumerate() {
        eprintln!(
            "  m{}: {:?} sigma {:?} used {} accepted {} {:?}",
            k + 2,
            m.position,
            m.sigma,
            m.windows_used,
            m.accepted,
            m.reason
        );
    }
    // Windows on the ground were chosen: the input is the one asked for.
    assert!(p.windows.iter().any(|w| w[0] >= EDGE), "{:?}", p.windows);
    for (k, m) in p.members.iter().enumerate() {
        if m.accepted {
            for (a, want) in SHIFTS[k].iter().enumerate() {
                assert!((m.position[a] - want).abs() < 0.02, "{m:?}");
            }
        } else {
            assert!(m.reason.is_some());
        }
    }
    let before = measure(&v, &settings_before_review(40.0));
    for (k, m) in before.members.iter().enumerate() {
        eprintln!(
            "  before m{}: {:?} spread {:?} accepted {}",
            k + 2,
            m.position,
            m.spread,
            m.accepted
        );
    }
}

/// Windows on noise alone (a flat lit frame, no texture): the positions
/// scatter and the spread refuses them.
#[test]
fn a_flat_frame_is_refused_by_its_spread() {
    let mut tex = Texture::new(3);
    for w in &mut tex.waves {
        w.2 = 0.0;
    }
    let fixed = vec![0f32; (SIZE.0 + 2 * PAD) * (SIZE.1 + 2 * PAD)];
    let g = group(&tex, SHIFTS, SIZE, &|_, _| true, 0.0, &fixed, 41);
    let p = measure(&views(&g, SIZE), &SETTINGS);
    eprintln!("flat: {p:?}");
    assert!(!p.accepted(), "{p:?}");
}

/// A photosite near white in any member sets its window aside.
#[test]
fn a_window_clipped_in_any_member_is_set_aside() {
    let tex = Texture::new(5);
    let fixed = vec![0f32; (SIZE.0 + 2 * PAD) * (SIZE.1 + 2 * PAD)];
    let mut g = group(&tex, SHIFTS, SIZE, &|_, _| true, 0.0, &fixed, 51);
    let clean = measure(&views(&g, SIZE), &SETTINGS);
    let first = clean.windows[0];
    // Clip one photosite of member 3 inside the best window.
    let stride = SIZE.0 + 2 * PAD;
    let (x, y) = (PAD + first[0] + 100, PAD + first[1] + 100);
    g[2][y * stride + x] = WHITE as u16;
    let p = measure(&views(&g, SIZE), &SETTINGS);
    assert!(!p.windows.contains(&first), "{:?}", p.windows);
    assert!(p.accepted());
}

/// One planted member axis of the review sweep: case, residual magnitude,
/// error, spread, binned error, accepted, windows.
type ReviewRow = (String, f64, [f64; 2], [f64; 2], [f64; 2], bool, usize);

/// The texture of `tex` (DN about a level of 1500, as [`member`] adds it)
/// over a buffer of `size` plus the margins, the scene moved by `shift`.
fn review_field(tex: &Texture, shift: [f64; 2], (w, h): (usize, usize)) -> Vec<f64> {
    let (stride, bh) = (w + 2 * PAD, h + 2 * PAD);
    let tx: Vec<Vec<(f64, f64)>> = tex
        .waves
        .iter()
        .map(|&(fx, _, _, p)| {
            (0..stride)
                .map(|bx| {
                    let t = std::f64::consts::TAU * fx * (bx as f64 - PAD as f64 - shift[0]) + p;
                    (t.cos(), t.sin())
                })
                .collect()
        })
        .collect();
    let ty: Vec<Vec<(f64, f64)>> = tex
        .waves
        .iter()
        .map(|&(_, fy, _, _)| {
            (0..bh)
                .map(|by| {
                    let t = std::f64::consts::TAU * fy * (by as f64 - PAD as f64 - shift[1]);
                    (t.cos(), t.sin())
                })
                .collect()
        })
        .collect();
    let mut out = vec![0f64; stride * bh];
    out.par_chunks_mut(stride)
        .enumerate()
        .for_each(|(by, row)| {
            for (bx, o) in row.iter_mut().enumerate() {
                let mut v = 0.0;
                for (j, &(_, _, a, _)) in tex.waves.iter().enumerate() {
                    let (cx, sx) = tx[j][bx];
                    let (cy, sy) = ty[j][by];
                    v += a * (cx * cy - sx * sy);
                }
                *o = v;
            }
        });
    out
}

/// Review of lane p4a: one member of a scene at `level` (DN a photosite,
/// black subtracted, red / green / blue as a raw frame has them, not
/// balanced) times `1 + amp t + c ct`, where `t` and `ct` are the grey and
/// colour textures over 1500 and `c` is +`camp` on red, 0 on green, -`camp`
/// on blue; photon (0.4 DN/e-) and read noise (1.3 DN) times `noise`.
#[allow(clippy::too_many_arguments)]
fn review_member(
    grey: &[f64],
    colour: Option<&[f64]>,
    amp: f64,
    camp: f64,
    level: [f64; 3],
    size: (usize, usize),
    noise: f64,
    seed: u64,
) -> Vec<u16> {
    let (stride, bh) = (size.0 + 2 * PAD, size.1 + 2 * PAD);
    let mut data = vec![0u16; stride * bh];
    data.par_chunks_mut(stride)
        .enumerate()
        .for_each(|(by, row)| {
            let mut rng = Rng(seed.wrapping_mul(1_000_003).wrapping_add(by as u64));
            for (bx, d) in row.iter_mut().enumerate() {
                let c = crate::pixel_shift::cfa_colour(
                    bx as isize - PAD as isize,
                    by as isize - PAD as isize,
                );
                let i = by * stride + bx;
                let sign = [1.0, 0.0, -1.0][c];
                let ct = colour.map_or(0.0, |f| f[i] / 1500.0);
                let s = level[c] * (1.0 + amp * grey[i] / 1500.0 + sign * camp * ct);
                let sigma = noise * (0.4 * s.max(0.0) + 1.7).sqrt();
                let v = f64::from(BLACK) + s + sigma * rng.normal();
                *d = v.round().clamp(0.0, 65535.0) as u16;
            }
        });
    data
}

/// Review of lane p4a (independent): is the stated spread an honest error,
/// and where is the block estimator biased? Planted groups over content
/// (fine, coarse, low contrast, colour detail), level, noise and the
/// members' distance from whole photosites; every member's error against
/// its spread (per-window scatter) and against the spread of a median of
/// that many windows. The green witness's pair shift on the same plants
/// calibrates it as an independent instrument for real groups.
///
/// Results and the reading: `experiments/frontier-impl-2026-12-10/reviews/p4a.md`.
///
///   cargo test --release -p strehl-core --lib review_calibration_sweep -- --ignored --nocapture
#[test]
#[ignore = "review sweep: minutes in release; run by hand"]
fn review_calibration_sweep() {
    // (name, fmax cycles a photosite, grey contrast, colour contrast)
    let contents = [
        ("fine", 0.4, 1.0, 0.0),
        ("coarse", 0.1, 1.0, 0.0),
        ("mid", 0.2, 1.0, 0.0),
        ("lowc-fine", 0.4, 0.2, 0.0),
        ("colour-fine", 0.4, 1.0, 1.0),
        ("colour-mid", 0.2, 1.0, 1.0),
    ];
    // (green level DN, noise scale)
    let exposures = [(1500.0, 1.0), (300.0, 1.0), (300.0, 3.0), (80.0, 1.0)];
    let residuals = [0.0, 0.25, 0.4, 0.5];
    let size = SIZE;
    let mut rows: Vec<ReviewRow> = Vec::new();
    let mut pair_rows: Vec<(String, f64, f64)> = Vec::new();
    for (ci, &(name, fmax, amp, camp)) in contents.iter().enumerate() {
        for &(level, noise) in &exposures {
            for &r in &residuals {
                for seed in 0..2u64 {
                    let s0 = 1000 * ci as u64 + 100 * seed + (r * 10.0) as u64 + level as u64;
                    let tex = Texture::band(s0 + 7, fmax);
                    let ctex = (camp > 0.0).then(|| Texture::band(s0 + 8, fmax));
                    let shifts = [[0.03, -1.0 + r], [1.0 - 0.3 * r, -1.0 - r], [1.1, 0.8 * r]];
                    let lv = [0.6 * level, level, 0.4 * level];
                    let g: Vec<Vec<u16>> = std::iter::once([0.0, 0.0])
                        .chain(shifts)
                        .enumerate()
                        .map(|(k, sh)| {
                            let grey = review_field(&tex, sh, size);
                            let colour = ctex.as_ref().map(|t| review_field(t, sh, size));
                            review_member(
                                &grey,
                                colour.as_deref(),
                                amp,
                                camp,
                                lv,
                                size,
                                noise,
                                s0 * 7 + k as u64,
                            )
                        })
                        .collect();
                    let v = views(&g, size);
                    let p = measure(&v, &SETTINGS);
                    let tag = format!("{name} L{level} n{noise} r{r} s{seed}");
                    let mut line = format!("{tag}: {} windows;", p.windows.len());
                    for (k, m) in p.members.iter().enumerate() {
                        let e = [m.position[0] - shifts[k][0], m.position[1] - shifts[k][1]];
                        let eb = [m.binned[0] - shifts[k][0], m.binned[1] - shifts[k][1]];
                        line.push_str(&format!(
                            " m{} err ({:+.4}, {:+.4}) spread ({:.4}, {:.4}) binned err ({:+.3}, {:+.3}){};",
                            k + 2,
                            e[0],
                            e[1],
                            m.spread[0],
                            m.spread[1],
                            eb[0],
                            eb[1],
                            if m.accepted { "" } else { " NOT" }
                        ));
                        rows.push((tag.clone(), r, e, m.spread, eb, m.accepted, p.windows.len()));
                    }
                    // The green witness at the true whole-photosite places.
                    let offsets: [(isize, isize); 4] = std::array::from_fn(|k| {
                        if k == 0 {
                            (0, 0)
                        } else {
                            (
                                shifts[k - 1][0].round() as isize,
                                shifts[k - 1][1].round() as isize,
                            )
                        }
                    });
                    if crate::pixel_shift::covers_all_parities(&offsets) {
                        let w = crate::pixel_shift::witness_without_ptc(
                            &v,
                            &offsets,
                            &[1.0; 4],
                            |s| 0.4 * s.max(0.0) + 1.7,
                            64,
                        );
                        let truth = |k: usize| -> [f64; 2] {
                            if k == 0 {
                                [0.0, 0.0]
                            } else {
                                [
                                    shifts[k - 1][0] - offsets[k].0 as f64,
                                    shifts[k - 1][1] - offsets[k].1 as f64,
                                ]
                            }
                        };
                        for class in 0..2 {
                            let [a, b] = w.pair_members[class];
                            let (ta, tb) = (truth(a), truth(b));
                            let d = w.pair_shift[class];
                            let e = [d[0] - (tb[0] - ta[0]), d[1] - (tb[1] - ta[1])];
                            line.push_str(&format!(
                                " pair {}-{} truth ({:+.3}, {:+.3}) err ({:+.4}, {:+.4});",
                                a + 1,
                                b + 1,
                                tb[0] - ta[0],
                                tb[1] - ta[1],
                                e[0],
                                e[1]
                            ));
                            for (ax, ev) in e.iter().enumerate() {
                                let t = [tb[0] - ta[0], tb[1] - ta[1]][ax];
                                pair_rows.push((tag.clone(), t, *ev));
                            }
                        }
                    }
                    eprintln!("{line}");
                }
            }
        }
    }
    // Summaries: by content and by residual.
    let summarize = |label: &str, f: &dyn Fn(&str, f64) -> bool| {
        let sel: Vec<_> = rows.iter().filter(|r| f(&r.0, r.1)).collect();
        let (mut n, mut in2, mut in2m, mut sq, mut worst, mut acc, mut sqb) =
            (0usize, 0usize, 0usize, 0f64, 0f64, 0usize, 0f64);
        let mut signed = [0f64; 2];
        for r in &sel {
            if r.5 {
                acc += 1;
            }
            for (a, total) in signed.iter_mut().enumerate() {
                let (e, s) = (r.2[a], r.3[a]);
                if !e.is_finite() {
                    continue;
                }
                n += 1;
                sq += e * e;
                sqb += r.4[a] * r.4[a];
                *total += e;
                worst = worst.max(e.abs());
                if e.abs() <= 2.0 * s {
                    in2 += 1;
                }
                // The median of n windows: about 1.2533 s / sqrt(n).
                let sm = 1.2533 * s / (r.6.max(1) as f64).sqrt();
                if e.abs() <= 2.0 * sm {
                    in2m += 1;
                }
            }
        }
        let nf = n.max(1) as f64;
        eprintln!(
            "SUMMARY {label}: {} members ({acc} accepted), {n} values: rms {:.4} worst {:.4} mean (x {:+.4}, y {:+.4}) | within 2 spreads {:.1} % | within 2 x median's error {:.1} % | binned rms {:.4}",
            sel.len(),
            (sq / nf).sqrt(),
            worst,
            signed[0] / (nf / 2.0),
            signed[1] / (nf / 2.0),
            100.0 * in2 as f64 / nf,
            100.0 * in2m as f64 / nf,
            (sqb / nf).sqrt()
        );
    };
    summarize("all", &|_, _| true);
    for &(name, ..) in &contents {
        summarize(name, &|t, _| t.starts_with(&format!("{name} ")));
    }
    for &(level, noise) in &exposures {
        summarize(&format!("L{level} n{noise}"), &|t, _| {
            t.contains(&format!(" L{level} n{noise} "))
        });
    }
    for &r in &residuals {
        summarize(&format!("r{r}"), &|_, rr| rr == r);
    }
    let (mut sq, mut worst) = (0f64, 0f64);
    for (_, _, e) in &pair_rows {
        if e.is_finite() {
            sq += e * e;
            worst = worst.max(e.abs());
        }
    }
    eprintln!(
        "SUMMARY witness pair shift: {} values, rms {:.4}, worst {:.4}",
        pair_rows.len(),
        (sq / pair_rows.len().max(1) as f64).sqrt(),
        worst
    );
    for &(name, ..) in &contents {
        let sel: Vec<_> = pair_rows
            .iter()
            .filter(|p| p.0.starts_with(&format!("{name} ")) && p.2.is_finite())
            .collect();
        let rms = (sel.iter().map(|p| p.2 * p.2).sum::<f64>() / sel.len().max(1) as f64).sqrt();
        // The slope of the error on the true difference: a scale bias.
        let (sxy, sxx) = sel
            .iter()
            .fold((0f64, 0f64), |(a, b), p| (a + p.1 * p.2, b + p.1 * p.1));
        eprintln!(
            "SUMMARY witness pair shift {name}: {} values, rms {:.4}, error slope on truth {:+.3}",
            sel.len(),
            rms,
            sxy / sxx.max(1e-12)
        );
    }
}

/// The review's planted contents: (name, fmax cycles a photosite, grey
/// contrast, colour contrast).
const PLANT_CONTENTS: [(&str, f64, f64, f64); 6] = [
    ("fine", 0.4, 1.0, 0.0),
    ("coarse", 0.1, 1.0, 0.0),
    ("mid", 0.2, 1.0, 0.0),
    ("lowc-fine", 0.4, 0.2, 0.0),
    ("colour-fine", 0.4, 1.0, 1.0),
    ("colour-mid", 0.2, 1.0, 1.0),
];
/// The review's exposures: (green level DN, noise scale).
const PLANT_EXPOSURES: [(f64, f64); 4] = [(1500.0, 1.0), (300.0, 1.0), (300.0, 3.0), (80.0, 1.0)];

/// The review's planted group (`review_calibration_sweep`): content `ci` of
/// [`PLANT_CONTENTS`] at `level` and `noise`, members 2-4 at
/// `[0.03, -1 + r]`, `[1 - 0.3 r, -1 - r]`, `[1.1, 0.8 r]`; seeds 0 and 1
/// are the review's 96 groups at its residuals.
fn planted_group(
    ci: usize,
    level: f64,
    noise: f64,
    r: f64,
    seed: u64,
) -> (Vec<Vec<u16>>, [[f64; 2]; 3]) {
    let (_, fmax, amp, camp) = PLANT_CONTENTS[ci];
    let s0 = 1000 * ci as u64 + 100 * seed + (r * 10.0) as u64 + level as u64;
    let tex = Texture::band(s0 + 7, fmax);
    let ctex = (camp > 0.0).then(|| Texture::band(s0 + 8, fmax));
    let shifts = [[0.03, -1.0 + r], [1.0 - 0.3 * r, -1.0 - r], [1.1, 0.8 * r]];
    let lv = [0.6 * level, level, 0.4 * level];
    let g = std::iter::once([0.0, 0.0])
        .chain(shifts)
        .enumerate()
        .map(|(k, sh)| {
            let grey = review_field(&tex, sh, SIZE);
            let colour = ctex.as_ref().map(|t| review_field(t, sh, SIZE));
            review_member(
                &grey,
                colour.as_deref(),
                amp,
                camp,
                lv,
                SIZE,
                noise,
                s0 * 7 + k as u64,
            )
        })
        .collect();
    (g, shifts)
}

/// Lane p4a's rework (item 1): fine detail at good light with members
/// about half a photosite off their lattice. The one-step block estimator
/// over-read this by 0.04-0.06 photosite (the review's finding 1); the
/// iterated estimator reads it within 0.02.
#[test]
fn half_a_photosite_on_fine_detail_is_read_without_bias() {
    let (g, shifts) = planted_group(0, 1500.0, 1.0, 0.45, 2);
    let v = views(&g, SIZE);
    let worst = |p: &Placement| {
        p.members
            .iter()
            .zip(shifts)
            .flat_map(|(m, s)| [(m.position[0] - s[0]).abs(), (m.position[1] - s[1]).abs()])
            .fold(0f64, f64::max)
    };
    let before = measure(&v, &settings_before_review(40.0));
    let now = measure(&v, &SETTINGS);
    eprintln!(
        "fine, 0.45: before {:.4}, now {:.4}; {now:?}",
        worst(&before),
        worst(&now)
    );
    // The failing input: the lane's estimator before the review.
    assert!(
        before.accepted() && worst(&before) > 0.03,
        "{}",
        worst(&before)
    );
    assert!(now.accepted() && worst(&now) < 0.02, "{}", worst(&now));
    // The stated uncertainty covers the error at two sigmas.
    for (m, s) in now.members.iter().zip(shifts) {
        for a in 0..2 {
            assert!(
                (m.position[a] - s[a]).abs() < 2.0 * m.sigma[a] + 1e-9
                    || (m.position[a] - s[a]).abs() < 0.005,
                "{m:?} {s:?}"
            );
        }
    }
}

/// Lane p4a's rework (item 3): weak, dim texture (fine detail at 20 %
/// contrast, 80 DN). The lane's estimator accepted members of these groups
/// up to 0.47 photosite off with spreads of 0.02-0.04 (the review's
/// finding 3; this is its group `lowc-fine L80 n1 r0.5 s0`). Every member
/// the measurement now accepts is within 0.02, and the others say why.
#[test]
fn weak_dim_texture_is_refused_not_misread() {
    let (g, shifts) = planted_group(3, 80.0, 1.0, 0.5, 0);
    let v = views(&g, SIZE);
    let err = |m: &MemberPosition, s: [f64; 2]| {
        (m.position[0] - s[0])
            .abs()
            .max((m.position[1] - s[1]).abs())
    };
    let before = measure(&v, &settings_before_review(40.0));
    let now = measure(&v, &SETTINGS);
    eprintln!("weak dim: before {before:?}\nnow {now:?}");
    // The failing input: accepted and far off.
    assert!(
        before
            .members
            .iter()
            .zip(shifts)
            .any(|(m, s)| m.accepted && err(m, s) > 0.1),
        "{before:?}"
    );
    for (m, s) in now.members.iter().zip(shifts) {
        if m.accepted {
            assert!(err(m, s) < 0.02, "{m:?} against {s:?}");
        } else {
            assert!(m.reason.is_some(), "{m:?}");
        }
    }
}

/// Lane c3c2's rule (item 4): with `quarters_lit`, a window whose quarter
/// is dark ground is not chosen even when its whole mean clears the floor.
#[test]
fn a_window_with_a_dark_quarter_is_not_chosen_when_quarters_must_be_lit() {
    let tex = Texture::new(9);
    let fixed = vec![0f32; (SIZE.0 + 2 * PAD) * (SIZE.1 + 2 * PAD)];
    // Lit except a dark band exactly one quarter of a window wide, on the
    // quarters' grid (windows start 128 photosites in, every 256): the
    // windows at 1408 and 1664 have one quarter wholly dark.
    let band = (1664.0, 1920.0);
    let lit = move |x: f64, _y: f64| !(x >= band.0 && x < band.1);
    let g = group(&tex, SHIFTS, SIZE, &lit, 2.0, &fixed, 91);
    let v = views(&g, SIZE);
    let touches = |w: &[usize; 2]| w[0] == 1408 || w[0] == 1664;
    let whole = measure(
        &v,
        &Settings {
            quarters_lit: false,
            windows: 20,
            ..SETTINGS
        },
    );
    let quarters = measure(
        &v,
        &Settings {
            windows: 20,
            ..SETTINGS
        },
    );
    eprintln!(
        "whole: {:?}\nquarters: {:?}",
        whole.windows, quarters.windows
    );
    // The failing input: floored on the whole window, a window touching
    // the dark band is chosen.
    assert!(whole.windows.iter().any(touches), "{:?}", whole.windows);
    assert!(
        !quarters.windows.iter().any(touches),
        "{:?}",
        quarters.windows
    );
    assert!(quarters.accepted(), "{quarters:?}");
}

/// Lane p4a's rework sweep (items 1-3): the review's planted groups
/// ([`planted_group`]) at residuals 0 to 0.6 in steps of 0.1 and seeds 0
/// to 3, measured with the lane's estimator before the review
/// ([`settings_before_review`]) and with the plan's settings now. One row
/// per member and axis to `P4A_SWEEP_OUT` (tab-separated), for
/// `experiments/frontier-impl-2026-12-10/p4a/rework-sweep.py`.
/// `P4A_SWEEP_SEEDS` (`0,1`), `P4A_SWEEP_CONTENTS` (indices) and
/// `P4A_SWEEP_RESIDUALS` narrow it.
///
///   cargo test --release -p strehl-core --lib rework_sweep -- --ignored --nocapture
#[test]
#[ignore = "rework sweep: tens of minutes in release; run by hand"]
fn rework_sweep() {
    use std::io::Write;
    let list = |key: &str, default: &str| -> Vec<f64> {
        std::env::var(key)
            .unwrap_or_else(|_| default.into())
            .split(',')
            .filter(|s| !s.trim().is_empty())
            .map(|s| s.trim().parse().expect("a number"))
            .collect()
    };
    let seeds = list("P4A_SWEEP_SEEDS", "0,1,2,3");
    let contents = list("P4A_SWEEP_CONTENTS", "0,1,2,3,4,5");
    let residuals = list("P4A_SWEEP_RESIDUALS", "0,0.1,0.2,0.3,0.4,0.5,0.6");
    let exposures = list("P4A_SWEEP_EXPOSURES", "0,1,2,3");
    let out = std::env::var("P4A_SWEEP_OUT").expect("P4A_SWEEP_OUT");
    let mut f = std::io::BufWriter::new(std::fs::File::create(&out).expect("create"));
    writeln!(
        f,
        "content\tlevel\tnoise\tr\tseed\tarm\tmember\taxis\ttruth\test\terr\tspread\tsigma\taccepted\treason\twindows\tused"
    )
    .unwrap();
    for &ci in &contents {
        let ci = ci as usize;
        for &ei in &exposures {
            let (level, noise) = PLANT_EXPOSURES[ei as usize];
            for &r in &residuals {
                for &seed in &seeds {
                    let (g, shifts) = planted_group(ci, level, noise, r, seed as u64);
                    let v = views(&g, SIZE);
                    for (arm, s) in [("before", settings_before_review(40.0)), ("now", SETTINGS)] {
                        let p = measure(&v, &s);
                        for (k, m) in p.members.iter().enumerate() {
                            for a in 0..2 {
                                writeln!(
                                    f,
                                    "{}\t{level}\t{noise}\t{r}\t{seed}\t{arm}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
                                    PLANT_CONTENTS[ci].0,
                                    k + 2,
                                    ["x", "y"][a],
                                    shifts[k][a],
                                    m.position[a],
                                    m.position[a] - shifts[k][a],
                                    m.spread[a],
                                    m.sigma[a],
                                    m.accepted,
                                    m.reason.unwrap_or(""),
                                    p.windows.len(),
                                    m.windows_used
                                )
                                .unwrap();
                            }
                        }
                    }
                    // The group check's whole-frame fit (`check_group`:
                    // central half, search 2, every second position), for
                    // the witness-measured uncertainty: `accepted` is the
                    // gate's "measurable" (structure over 0.8); `sigma` is
                    // the fit's own `se`.
                    let reference = crate::pixel_shift::Reference::new(&v[0], 2);
                    for k in 1..4 {
                        let fit = reference.register(&v[k], 2);
                        for a in 0..2 {
                            let est = [fit.offset.0, fit.offset.1][a] as f64 + fit.residual[a];
                            writeln!(
                                f,
                                "{}\t{level}\t{noise}\t{r}\t{seed}\twitness\t{}\t{}\t{}\t{}\t{}\tNaN\t{}\t{}\t\t\t",
                                PLANT_CONTENTS[ci].0,
                                k + 1,
                                ["x", "y"][a],
                                shifts[k - 1][a],
                                est,
                                est - shifts[k - 1][a],
                                fit.se,
                                fit.structure > 0.8,
                            )
                            .unwrap();
                        }
                    }
                    f.flush().unwrap();
                    eprintln!("{} L{level} n{noise} r{r} s{seed}", PLANT_CONTENTS[ci].0);
                }
            }
        }
    }
}

/// Lane p4a's rework: on the real product and dense stacks the iterated
/// estimator (green alone) and the block estimator (white-balanced luma of
/// every colour) differ by +0.015 photosite across for members at an odd
/// offset across, 0.003 for the others, on the same windows. Which sensor
/// effect moves which? Planted groups with lateral colour (red's image
/// `ca` photosites across from green's, blue's `-ca`; the optics', so the
/// same in every member) and with the second green's gain `g2` times the
/// first's (the sensor's, so tied to the photosite): mean error across for
/// members at odd and even offsets across, per estimator.
///
///   cargo test --release -p strehl-core --lib sensor_effects_sweep -- --ignored --nocapture
#[test]
#[ignore = "diagnostic sweep: a minute in release; run by hand"]
fn sensor_effects_sweep() {
    let size = SIZE;
    let (stride, bh) = (size.0 + 2 * PAD, size.1 + 2 * PAD);
    for (label, ca, g2) in [
        ("none", 0.0, 1.0),
        ("lateral colour 0.3", 0.3, 1.0),
        ("green split 2 %", 0.0, 1.02),
    ] {
        for (ci, fmax) in [(0usize, 0.4), (2, 0.2)] {
            // [arm][odd across?] -> errors across
            let mut acc: Vec<[Vec<f64>; 2]> = vec![
                [Vec::new(), Vec::new()],
                [Vec::new(), Vec::new()],
                [Vec::new(), Vec::new()],
            ];
            for seed in 0..4u64 {
                for &r in &[0.1, 0.3, 0.5] {
                    let s0 = 7000 + 100 * seed + (r * 10.0) as u64 + ci as u64;
                    let tex = Texture::band(s0, fmax);
                    let shifts = [[0.03, -1.0 + r], [1.0 - 0.3 * r, -1.0 - r], [1.1, 0.8 * r]];
                    let level = [900.0, 1500.0, 600.0];
                    let g: Vec<Vec<u16>> = std::iter::once([0.0, 0.0])
                        .chain(shifts)
                        .enumerate()
                        .map(|(k, sh)| {
                            let fields: Vec<Vec<f64>> = [ca, 0.0, -ca]
                                .iter()
                                .map(|d| review_field(&tex, [sh[0] + d, sh[1]], size))
                                .collect();
                            let mut data = vec![0u16; stride * bh];
                            let mut rng = Rng(s0 * 13 + k as u64);
                            for by in 0..bh {
                                for bx in 0..stride {
                                    let (x, y) =
                                        (bx as isize - PAD as isize, by as isize - PAD as isize);
                                    let c = crate::pixel_shift::cfa_colour(x, y);
                                    let i = by * stride + bx;
                                    let gain = if c == 1 && y.rem_euclid(2) == 1 {
                                        g2
                                    } else {
                                        1.0
                                    };
                                    let s = gain * level[c] * (1.0 + fields[c][i] / 1500.0);
                                    let sigma = (0.4 * s.max(0.0) + 1.7).sqrt();
                                    data[i] = (f64::from(BLACK) + s + sigma * rng.normal())
                                        .round()
                                        .clamp(0.0, 65535.0)
                                        as u16;
                                }
                            }
                            data
                        })
                        .collect();
                    let v = views(&g, size);
                    let arms = [
                        settings_before_review(40.0),
                        SETTINGS,
                        Settings {
                            green_only: false,
                            ..SETTINGS
                        },
                    ];
                    for (a, st) in arms.iter().enumerate() {
                        let p = measure(&v, st);
                        for (k, m) in p.members.iter().enumerate() {
                            if !m.position[0].is_finite() {
                                continue;
                            }
                            // Take the one-step estimator's gain out: the
                            // question is the offset.
                            let odd = (shifts[k][0].round() as i64).rem_euclid(2) as usize;
                            acc[a][odd].push(m.position[0] - shifts[k][0]);
                        }
                    }
                }
            }
            let mean = |v: &Vec<f64>| v.iter().sum::<f64>() / v.len().max(1) as f64;
            eprintln!(
                "{label}, detail to {fmax}: mean error across, even / odd offset across: block {:+.4} / {:+.4}; iterated green {:+.4} / {:+.4}; iterated all colours {:+.4} / {:+.4}",
                mean(&acc[0][0]),
                mean(&acc[0][1]),
                mean(&acc[1][0]),
                mean(&acc[1][1]),
                mean(&acc[2][0]),
                mean(&acc[2][1])
            );
        }
    }
}

/// Second review of lane p4a: the normal distribution function (Abramowitz
/// and Stegun 7.1.26 erf, error under 1.5e-7).
fn review2_phi(x: f64) -> f64 {
    let z = x / std::f64::consts::SQRT_2;
    let t = 1.0 / (1.0 + 0.327_591_1 * z.abs());
    let y = 1.0
        - (((((1.061_405_429 * t - 1.453_152_027) * t) + 1.421_413_741) * t - 0.284_496_736) * t
            + 0.254_829_592)
            * t
            * (-z * z).exp();
    0.5 * (1.0 + if z >= 0.0 { y } else { -y })
}

/// A scene for the second review: signal DN (black subtracted) of colour
/// `c` at scene point `(x, y)`.
type Review2Scene = dyn Fn(usize, f64, f64) -> f64 + Sync;
/// Where a member's photosite `(x, y)` looks: `(x, y) - shift(x, y)`.
type Review2Shift = dyn Fn(f64, f64) -> [f64; 2] + Sync;

/// One member of a second-review plant: photosite `q` sees
/// `scene(colour(q), q - shift(q))`, plus `fixed` at the photosite itself,
/// plus photon (0.4 DN/e-) and read (1.3 DN) noise.
fn review2_member(
    scene: &Review2Scene,
    shift: &Review2Shift,
    (w, h): (usize, usize),
    fixed: Option<&[f32]>,
    seed: u64,
) -> Vec<u16> {
    let (stride, bh) = (w + 2 * PAD, h + 2 * PAD);
    let mut data = vec![0u16; stride * bh];
    data.par_chunks_mut(stride)
        .enumerate()
        .for_each(|(by, row)| {
            let mut rng = Rng(seed.wrapping_mul(1_000_003).wrapping_add(by as u64));
            for (bx, d) in row.iter_mut().enumerate() {
                let (x, y) = (bx as f64 - PAD as f64, by as f64 - PAD as f64);
                let c = crate::pixel_shift::cfa_colour(
                    bx as isize - PAD as isize,
                    by as isize - PAD as isize,
                );
                let s = shift(x, y);
                let v = scene(c, x - s[0], y - s[1]).max(0.0);
                let sigma = (0.4 * v + 1.7).sqrt();
                let f = fixed.map_or(0.0, |f| f64::from(f[by * stride + bx]));
                *d = (f64::from(BLACK) + v + f + sigma * rng.normal())
                    .round()
                    .clamp(0.0, 65535.0) as u16;
            }
        });
    data
}

/// The value of a band-limited texture (`Texture`'s waves, about a mean of
/// zero; 1500 is the generator's reference level) at a scene point.
fn review2_tex(t: &Texture, x: f64, y: f64) -> f64 {
    t.waves
        .iter()
        .map(|&(fx, fy, a, p)| a * (std::f64::consts::TAU * (fx * x + fy * y) + p).cos())
        .sum::<f64>()
}

/// Second review of lane p4a: content and conditions the rework's sweep
/// did not use, through the plan's settings (`Estimator::Iterated`):
/// blurred step edges, two gratings (insect scales, ommatidia), bright
/// fine detail near white, strong texture near the level floor, a deep red
/// subject (little green), a dark subject on black ground with a fixed
/// pattern (this owner's normal picture) at three levels, and a non-rigid
/// shear down the frame. Members sit at `[r, -0.8]`, `[1 - r, -1 - r / 2]`,
/// `[1 + r / 2, -r]` (residuals across as well as down) for r = 0.1, 0.3,
/// 0.5, two seeds. Per member: the error against the truth, the stated
/// sigma, the verdict and its reason, and per window whether the iterated
/// fit converged and in how many steps.
///
/// Results and the reading: `experiments/frontier-impl-2026-12-10/reviews/p4a.md`, second review.
///
///   cargo test --release -p strehl-core --lib review2_controls -- --ignored --nocapture
#[test]
#[ignore = "second review sweep: minutes in release; run by hand"]
fn review2_controls() {
    let size = SIZE;
    let (w, h) = (size.0 as f64, size.1 as f64);
    let blur = 0.72f64;
    let mtf = |f: f64| (-2.0 * std::f64::consts::PI.powi(2) * blur * blur * f * f).exp();
    let n = (size.0 + 2 * PAD) * (size.1 + 2 * PAD);
    let mut frng = Rng(4242);
    let fixed: Vec<f32> = (0..n).map(|_| (1.5 * frng.normal()) as f32).collect();
    let mut rows: Vec<(String, f64, f64, f64, bool, &'static str)> = Vec::new();
    let mut fit_stats = (0usize, 0usize, 0usize, 0usize); // windows tried, fitted, no start, max steps
    let mut steps_hist = [0usize; 21];
    for case in [
        "edges",
        "grating-3.2",
        "grating-2.2",
        "bright",
        "nearfloor",
        "deep-red",
        "dark-40",
        "dark-80",
        "dark-160",
        "shear",
    ] {
        for &r in &[0.1, 0.3, 0.5] {
            for seed in 0..2u64 {
                let s0 = 7919 * (case.len() as u64) + 31 * seed + (r * 100.0) as u64;
                let tex = Texture::band(s0 + 1, 0.4);
                let mid = Texture::band(s0 + 2, 0.2);
                let mut er = Rng(s0 + 3);
                // 40 blurred half-planes, amplitudes of 10 % of the level.
                let edges: Vec<(f64, f64, f64, f64)> = (0..40)
                    .map(|_| {
                        let a = std::f64::consts::TAU * er.u();
                        (
                            a.cos(),
                            a.sin(),
                            er.u() * (w.max(h)),
                            0.1 * (2.0 * er.u() - 1.0),
                        )
                    })
                    .collect();
                let theta: f64 = 20f64.to_radians() + 0.3 * seed as f64;
                let level = [0.6, 1.0, 0.4];
                let subject = move |x: f64, y: f64| {
                    // A disk of radius 650 at the frame's centre, edge blurred.
                    let d = ((x - w / 2.0).powi(2) + (y - h / 2.0).powi(2)).sqrt();
                    review2_phi((650.0 - d) / 3.0)
                };
                let scene: Box<Review2Scene> = match case {
                    "edges" => Box::new(move |c, x, y| {
                        let e: f64 = edges
                            .iter()
                            .map(|&(nx, ny, d, a)| a * review2_phi((nx * x + ny * y - d) / blur))
                            .sum();
                        level[c] * 600.0 * (1.0 + e)
                    }),
                    "grating-3.2" | "grating-2.2" => {
                        let f = if case == "grating-3.2" {
                            1.0 / 3.2
                        } else {
                            1.0 / 2.2
                        };
                        let amp = 0.3 * mtf(f);
                        Box::new(move |c, x, y| {
                            let g =
                                (std::f64::consts::TAU * f * (x * theta.cos() + y * theta.sin()))
                                    .cos();
                            level[c]
                                * 600.0
                                * (1.0 + amp * g + 0.2 * review2_tex(&tex, x, y) / 1500.0)
                        })
                    }
                    "bright" => Box::new(move |c, x, y| {
                        level[c] * 8000.0 * (1.0 + review2_tex(&tex, x, y) / 1500.0)
                    }),
                    "nearfloor" => Box::new(move |c, x, y| {
                        level[c] * 55.0 * (1.0 + 2.0 * review2_tex(&mid, x, y) / 1500.0)
                    }),
                    "deep-red" => Box::new(move |c, x, y| {
                        [600.0, 72.0, 30.0][c] * (1.0 + review2_tex(&tex, x, y) / 1500.0)
                    }),
                    "dark-40" | "dark-80" | "dark-160" => {
                        let lv: f64 = case[5..].parse().unwrap();
                        Box::new(move |c, x, y| {
                            2.0 + subject(x, y)
                                * level[c]
                                * lv
                                * (1.0 + 2.0 * review2_tex(&mid, x, y) / 1500.0)
                        })
                    }
                    _ => Box::new(move |c, x, y| {
                        level[c] * 300.0 * (1.0 + review2_tex(&mid, x, y) / 1500.0)
                    }),
                };
                let shifts = [[r, -0.8], [1.0 - r, -1.0 - r / 2.0], [1.0 + r / 2.0, -r]];
                let dark = case.starts_with("dark");
                let g: Vec<Vec<u16>> = std::iter::once([0.0, 0.0])
                    .chain(shifts)
                    .enumerate()
                    .map(|(k, sh)| {
                        // Shear: member k's y shift grows down the frame by
                        // 0.04 per member over the frame's height.
                        let sh_fn: Box<Review2Shift> = if case == "shear" {
                            Box::new(move |_, y| [sh[0], sh[1] + 0.04 * k as f64 * (y / h - 0.5)])
                        } else {
                            Box::new(move |_, _| sh)
                        };
                        review2_member(
                            scene.as_ref(),
                            sh_fn.as_ref(),
                            size,
                            dark.then_some(fixed.as_slice()),
                            s0 * 11 + k as u64,
                        )
                    })
                    .collect();
                let p = measure(&views(&g, size), &SETTINGS);
                let mut line = format!(
                    "{case} r{r} s{seed}: {} windows at {:.0} DN;",
                    p.windows.len(),
                    p.level_dn
                );
                for f in &p.fits {
                    for m in f.iter() {
                        fit_stats.0 += 1;
                        if let Some(m) = m {
                            fit_stats.1 += 1;
                            fit_stats.3 = fit_stats.3.max(m.steps);
                            steps_hist[m.steps.min(20)] += 1;
                        }
                    }
                }
                for (k, m) in p.members.iter().enumerate() {
                    // The shear's truth: the shift at the mean row of the
                    // windows used (reported against the frame's centre too).
                    let truth = shifts[k];
                    let e = [m.position[0] - truth[0], m.position[1] - truth[1]];
                    line.push_str(&format!(
                        " m{} err ({:+.4}, {:+.4}) sigma ({:.4}, {:.4}) {};",
                        k + 2,
                        e[0],
                        e[1],
                        m.sigma[0],
                        m.sigma[1],
                        m.reason.unwrap_or("accepted")
                    ));
                    for (a, &ea) in e.iter().enumerate() {
                        rows.push((
                            case.to_string(),
                            r,
                            ea,
                            m.sigma[a],
                            m.accepted,
                            m.reason.unwrap_or("accepted"),
                        ));
                    }
                }
                eprintln!("{line}");
            }
        }
    }
    eprintln!(
        "FITS: {} member-windows with a window, {} with an iterated fit, most steps {}",
        fit_stats.0, fit_stats.1, fit_stats.3
    );
    eprintln!("STEPS: fits by Gauss-Newton steps (index = steps): {steps_hist:?}");
    let mut cases: Vec<String> = rows.iter().map(|r| r.0.clone()).collect();
    cases.dedup();
    for c in cases {
        let sel: Vec<_> = rows.iter().filter(|r| r.0 == c).collect();
        let acc: Vec<_> = sel.iter().filter(|r| r.4 && r.2.is_finite()).collect();
        let rms = (acc.iter().map(|r| r.2 * r.2).sum::<f64>() / acc.len().max(1) as f64).sqrt();
        let worst = acc.iter().map(|r| r.2.abs()).fold(0f64, f64::max);
        let cover = acc.iter().filter(|r| r.2.abs() <= 2.0 * r.3).count();
        let mut reasons: Vec<&str> = sel.iter().filter(|r| !r.4).map(|r| r.5).collect();
        reasons.sort();
        reasons.dedup();
        eprintln!(
            "SUMMARY {c}: {} of {} values accepted, rms {rms:.4}, worst {worst:.4}, within two sigmas {} | refused: {:?}",
            acc.len(),
            sel.len(),
            cover,
            reasons
        );
    }
}

/// Second review of lane p4a: where the green witness's scale comes from.
/// A scene of two gratings of one frequency `f` (one across, one down),
/// members at known positions; the witness (`witness_without_ptc`, the
/// function the gate's group check calls) at the true whole-photosite
/// offsets. Its pair shift over the truth is printed beside
/// `2 pi f / sin(2 pi f)`: the over-read of a gradient taken as the
/// difference of the diagonal greens one photosite either side.
///
///   cargo test --release -p strehl-core --lib review2_witness_scale_by_frequency -- --ignored --nocapture
#[test]
#[ignore = "second review: the witness's scale by frequency; run by hand"]
fn review2_witness_scale_by_frequency() {
    let size = (1536usize, 1024usize);
    for &f in &[0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35] {
        let amp = 300.0;
        let scene = move |_c: usize, x: f64, y: f64| {
            1500.0
                + amp * (std::f64::consts::TAU * f * x + 0.3).cos()
                + amp * (std::f64::consts::TAU * f * y + 1.1).cos()
        };
        // Pair 2-4 differs by 0.3 across and 0.15 down, pair 1-3 by -0.2
        // across and 0.25 down (members at whole places (0,-1), (1,-1), (1,0)).
        let shifts = [[0.0, 0.0], [0.05, -0.9], [0.8, -0.75], [0.35, 0.05]];
        let g: Vec<Vec<u16>> = shifts
            .iter()
            .enumerate()
            .map(|(k, &sh)| review2_member(&scene, &move |_, _| sh, size, None, 900 + k as u64))
            .collect();
        let v = views(&g, size);
        let offsets = [(0, 0), (0, -1), (1, -1), (1, 0)];
        let w = crate::pixel_shift::witness_without_ptc(
            &v,
            &offsets,
            &[1.0; 4],
            |s| 0.4 * s.max(0.0) + 1.7,
            64,
        );
        let mut ratios = Vec::new();
        for (p, &[a, b]) in w.pair_members.iter().enumerate() {
            for ax in 0..2 {
                let o = [offsets[a], offsets[b]];
                let t = (shifts[b][ax] - [o[1].0, o[1].1][ax] as f64)
                    - (shifts[a][ax] - [o[0].0, o[0].1][ax] as f64);
                ratios.push(w.pair_shift[p][ax] / t);
            }
        }
        let omega = std::f64::consts::TAU * f;
        eprintln!(
            "f {f:.2}: witness over truth {:?}; 2 pi f / sin(2 pi f) = {:.3}",
            ratios
                .iter()
                .map(|r| (r * 1000.0).round() / 1000.0)
                .collect::<Vec<_>>(),
            omega / omega.sin()
        );
    }
}

/// Lane p4b, after the second review of lane p4a: this owner's normal
/// picture, a small dark subject on a black ground with a fixed pattern
/// (the review's `dark-80` / `dark-160` plant, one group each), leaves
/// only a few windows inside the subject. When those windows agree within
/// their own errors the members are placed, with a sigma widened for how
/// few there were; when one part of the subject moved, so that the windows
/// disagree, they are refused. The review measured these members good to
/// 0.003 photosite and refused for "fewer than five windows".
fn dark_subject_group(level: f64, moved: f64, seed: u64) -> (Vec<Vec<u16>>, [[f64; 2]; 3]) {
    let size = SIZE;
    let (w, h) = (size.0 as f64, size.1 as f64);
    let n = (size.0 + 2 * PAD) * (size.1 + 2 * PAD);
    let mut frng = Rng(4242);
    let fixed: Vec<f32> = (0..n).map(|_| (1.5 * frng.normal()) as f32).collect();
    let mid = Texture::band(seed + 2, 0.2);
    let rgb = [0.6, 1.0, 0.4];
    let subject = move |x: f64, y: f64| {
        let d = ((x - w / 2.0).powi(2) + (y - h / 2.0).powi(2)).sqrt();
        review2_phi((650.0 - d) / 3.0)
    };
    let scene = move |c: usize, x: f64, y: f64| {
        2.0 + subject(x, y) * rgb[c] * level * (1.0 + 2.0 * review2_tex(&mid, x, y) / 1500.0)
    };
    let r = 0.3;
    let shifts = [[r, -0.8], [1.0 - r, -1.0 - r / 2.0], [1.0 + r / 2.0, -r]];
    let g = std::iter::once([0.0, 0.0])
        .chain(shifts)
        .enumerate()
        .map(|(k, sh)| {
            // `moved`: member 3's left half of the subject a further
            // `moved` photosite down (motion that is not one shift).
            let f = move |x: f64, _y: f64| {
                if k == 2 && x < w / 2.0 {
                    [sh[0], sh[1] + moved]
                } else {
                    sh
                }
            };
            review2_member(
                &scene,
                &f,
                size,
                Some(fixed.as_slice()),
                seed * 11 + k as u64,
            )
        })
        .collect();
    (g, shifts)
}

#[test]
fn a_dark_subject_with_few_windows_is_placed_when_they_agree() {
    for (level, seed) in [(160.0, 3u64), (80.0, 5)] {
        let (g, shifts) = dark_subject_group(level, 0.0, seed);
        let p = measure(&views(&g, SIZE), &SETTINGS);
        eprintln!("dark {level}: {} windows; {:?}", p.windows.len(), p.members);
        assert!(
            p.windows.len() < MIN_WINDOWS,
            "the plant must give few windows"
        );
        for (k, m) in p.members.iter().enumerate() {
            assert!(m.accepted, "level {level} member {}: {m:?}", k + 2);
            assert!(m.windows_used >= MIN_FEW_WINDOWS && m.windows_used < MIN_WINDOWS);
            for (a, want) in shifts[k].iter().enumerate() {
                let e = (m.position[a] - want).abs();
                assert!(
                    e < 0.016 && e <= 3.0 * m.sigma[a],
                    "member {}: {e} sigma {:?}",
                    k + 2,
                    m.sigma
                );
            }
        }
    }
    // Member 3's left half moved 0.3 photosite: its windows disagree and it
    // is refused; the others are still placed.
    let (g, _) = dark_subject_group(160.0, 0.3, 3);
    let p = measure(&views(&g, SIZE), &SETTINGS);
    eprintln!("dark 160, member 3 moved in part: {:?}", p.members);
    assert!(!p.members[1].accepted, "{:?}", p.members[1]);
    assert!(
        p.members[0].accepted && p.members[2].accepted,
        "{:?}",
        p.members
    );
}

/// Lane qf-gate (Q13): a 10 % step of light between members, planted. Member
/// 3's signal above black times 0.9 (noise and all, as a dimmer exposure is
/// not; the fit sees the same shape). Each window's block start registers
/// without a gain term today, so the change of light reaches every residual;
/// with [`Settings::gain_term`] the start divides it out. Both arms are
/// reported; the gain-term arm must place every member within 0.02
/// photosite on all its windows, and the moved control below must still be
/// refused with the gain term on.
#[test]
fn a_ten_per_cent_step_of_light_keeps_the_windows_with_the_gain_term() {
    let tex = Texture::new(5);
    let fixed = vec![0f32; (SIZE.0 + 2 * PAD) * (SIZE.1 + 2 * PAD)];
    let mut g = group(&tex, SHIFTS, SIZE, &|_, _| true, 0.0, &fixed, 11);
    let member3 = g[2].clone();
    let scale = |d: &mut Vec<u16>, s: f64| {
        for v in d.iter_mut() {
            let x = f64::from(*v) - f64::from(BLACK);
            *v = (f64::from(BLACK) + x * s).round().clamp(0.0, 65535.0) as u16;
        }
    };
    scale(&mut g[2], 0.9);
    let on = Settings {
        gain_term: true,
        ..SETTINGS
    };
    let off = measure(&views(&g, SIZE), &SETTINGS);
    let with = measure(&views(&g, SIZE), &on);
    eprintln!("10 % step, off: {:?}", off.members);
    eprintln!("10 % step, on: {:?}", with.members);
    // The failing input: today's start loses member 3's windows (MEASURED
    // 2026-12-18: none of 8 registered, "fewer than five windows").
    assert!(!off.members[1].accepted, "{:?}", off.members[1]);
    assert!(with.accepted(), "{:?}", with.members);
    for (k, m) in with.members.iter().enumerate() {
        assert_eq!(
            m.windows_used,
            with.windows.len(),
            "member {}: {m:?}",
            k + 2
        );
        for (a, want) in SHIFTS[k].iter().enumerate() {
            assert!(
                (m.position[a] - want).abs() < 0.02,
                "member {}: {:?} against {:?}",
                k + 2,
                m.position,
                SHIFTS[k]
            );
        }
    }
    assert!(
        (with.members[1].gain - 0.9).abs() < 0.01,
        "{:?}",
        with.members[1]
    );
    // The control: the same group with member 3's left half moved by 0.3
    // photosite (`dark_subject_group`'s move, on a lit scene) is still
    // refused for that member with the gain term on.
    let moved = member(
        &tex,
        [SHIFTS[1][0] + 0.3, SHIFTS[1][1]],
        SIZE,
        &|_, _| true,
        0.0,
        &fixed,
        13,
    );
    let stride = SIZE.0 + 2 * PAD;
    let mut m3 = member3;
    for row in 0..SIZE.1 + 2 * PAD {
        let o = row * stride;
        m3[o..o + stride / 2].copy_from_slice(&moved[o..o + stride / 2]);
    }
    scale(&mut m3, 0.9);
    g[2] = m3;
    let moved_on = measure(&views(&g, SIZE), &on);
    eprintln!("10 % step and a move, on: {:?}", moved_on.members);
    assert!(!moved_on.members[1].accepted, "{:?}", moved_on.members[1]);
}
