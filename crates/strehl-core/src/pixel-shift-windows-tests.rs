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
    // Lit on the left half of the frame.
    let lit = |x: f64, _y: f64| x < SIZE.0 as f64 / 2.0;
    let g = group(&tex, SHIFTS, SIZE, &lit, 4.0, &fixed, 21);
    let v = views(&g, SIZE);

    // Four windows: as many as the dark half holds apart.
    let failing = Settings {
        windows: 4,
        level_floor_dn: 0.0,
        score: Score::OverMeanSquared,
        ..SETTINGS
    };
    let bad = measure(&v, &failing);
    eprintln!("over the squared mean, no floor: {bad:?}");
    // It chose the dark ground (right half) ...
    assert!(
        bad.windows.iter().all(|w| w[0] >= SIZE.0 / 2),
        "{:?}",
        bad.windows
    );
    // ... and read the fixed pattern: every member at zero, far from the
    // plant.
    for m in &bad.members {
        assert!(m.position.iter().all(|v| v.abs() < 0.05), "{m:?}");
    }

    let good = measure(&v, &SETTINGS);
    eprintln!("over the mean, above the floor: {good:?}");
    // No window wholly on the dark ground.
    assert!(good.windows.iter().all(|w| w[0] < SIZE.0 / 2));
    for (k, m) in good.members.iter().enumerate() {
        for (a, want) in SHIFTS[k].iter().enumerate() {
            assert!((m.position[a] - want).abs() < 0.03, "{m:?}");
        }
        assert!(m.accepted);
    }

    // A frame of dark ground alone: no window clears the floor, so nothing
    // is accepted (refused by its level).
    let dark = group(&tex, SHIFTS, SIZE, &|_, _| false, 4.0, &fixed, 31);
    let none = measure(&views(&dark, SIZE), &SETTINGS);
    assert!(none.windows.is_empty() && !none.accepted(), "{none:?}");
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
