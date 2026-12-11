//! Tests of the exact assembly's design and application.
//!
//! The plants here are exact: a band-limited scene is a sum of cosines, so
//! a member's sample at any sub-photosite position is computed, not
//! resampled, and a ring of frequencies can be planted alone.
// Colour loops index several per-colour arrays at once.
#![allow(clippy::needless_range_loop)]
use super::*;

/// Member positions of real `stillD` groups (`rig/results-memberstack-
/// stillD.json`, scene displacement `d` (y, x) converted to the engine's
/// convention `[-d_x, -d_y]`).
fn real(d: [[f64; 2]; 3]) -> [[f64; 2]; 4] {
    let mut p = [[0.0; 2]; 4];
    for k in 0..3 {
        p[k + 1] = [-d[k][1], -d[k][0]];
    }
    p
}

/// g10: member 3 a whole photosite off its place (the prototype's best case).
fn g10() -> [[f64; 2]; 4] {
    real([[0.92, -0.08], [1.98, -1.16], [0.92, -1.13]])
}
/// g29: every member 0.7 px late in y (red bound 2.35, the series' worst).
fn g29() -> [[f64; 2]; 4] {
    real([[1.66, -0.14], [1.72, -1.14], [0.86, -1.11]])
}
/// g18 and g26: where the flat prior's green noise was 1.5 to 3.8 times
/// the nominal's.
fn g18() -> [[f64; 2]; 4] {
    real([[0.82, 0.12], [1.02, -0.92], [-0.12, -0.84]])
}
fn g26() -> [[f64; 2]; 4] {
    real([[1.12, -0.08], [1.06, -1.09], [0.14, -1.0]])
}
fn g00() -> [[f64; 2]; 4] {
    real([[0.93, 0.0], [0.81, -1.1], [-0.18, -1.2]])
}

const ONES: [f64; 4] = [1.0; 4];

/// The rings of the round's score, cycles a photosite.
const RINGS: [(f64, f64); 5] = [
    (0.05, 0.15),
    (0.15, 0.20),
    (0.20, 0.25),
    (0.25, 0.30),
    (0.30, 0.35),
];

/// Parity `p`'s response to a sinusoid of frequency `f` (cycles a
/// photosite, member 1's frame): `sum w exp(2 pi i f . rel)` with `rel` the
/// sample's scene point less the output site.
fn response(d: &Design, pos: &[[f64; 2]; 4], f: [f64; 2]) -> (f64, f64) {
    let (mut re, mut im) = (0.0, 0.0);
    for t in &d.taps {
        // Member k's photosite anchor + (dx, dy) sees anchor + (dx, dy) - pos.
        let rel = [
            t.dx as f64 - pos[t.member][0],
            t.dy as f64 - pos[t.member][1],
        ];
        let a = 2.0 * std::f64::consts::PI * (f[0] * rel[0] + f[1] * rel[1]);
        re += t.w * a.cos();
        im += t.w * a.sin();
    }
    (re, im)
}

/// Frequencies covering a ring evenly in radius and angle.
fn ring_freqs(lo: f64, hi: f64) -> Vec<[f64; 2]> {
    let mut v = Vec::new();
    for i in 0..6 {
        let r = lo + (hi - lo) * (i as f64 + 0.5) / 6.0;
        for a in 0..48 {
            let t = std::f64::consts::PI * 2.0 * (a as f64 + 0.25) / 48.0;
            v.push([r * t.cos(), r * t.sin()]);
        }
    }
    v
}

/// The noise-free error over signal of a colour's kernels on a ring of
/// frequencies: `mean over parities and the ring of |H_p(f) - 1|^2`, which
/// is what an exact plant of uniformly spread cosines reads.
fn ring_error(k: &ColourKernels, pos: &[[f64; 2]; 4], ring: (f64, f64)) -> f64 {
    let fs = ring_freqs(ring.0, ring.1);
    let mut s = 0.0;
    for f in &fs {
        for d in &k.parity {
            let (re, im) = response(d, pos, *f);
            s += (re - 1.0).powi(2) + im * im;
        }
    }
    s / (4 * fs.len()) as f64
}

#[test]
fn bessel_j0_matches_known_values() {
    // Abramowitz and Stegun / Cephes values.
    let cases = [
        (0.0, 1.0),
        (1.0, 0.765_197_686_557_966_6),
        (2.404_825_557_695_773, 0.0),
        (5.0, -0.177_596_771_314_338_3),
        (10.0, -0.245_935_764_451_348_3),
        (15.0, -0.014_224_472_826_780_597),
        (20.0, 0.167_024_664_340_583_1),
        (30.0, -0.086_367_983_581_040_23),
        (47.0, -0.071_248_789_901_806_43),
    ];
    for (x, want) in cases {
        let got = bessel_j0(x);
        assert!((got - want).abs() < 2e-10, "J0({x}) = {got}, want {want}");
    }
    // The seam between the series and the asymptotic expansion.
    let below = bessel_j0(16.0 - 1e-12);
    let above = bessel_j0(16.0);
    assert!((below - above).abs() < 1e-10, "{below} {above}");
}

#[test]
fn the_autocorrelation_is_the_prototypes_table() {
    // `kernel.py`'s `kfun` (scipy's j0, numpy's trapezoid) at these
    // distances: the scene prior as tabulated, the flat one over its value
    // at zero (the prototype normalises it in the design).
    let scene = [
        (0.0, 367.620_816_829_435_34),
        (1.0, 311.803_902_342_489_15),
        (2.5, 170.061_690_876_859_42),
        (5.0, 109.729_233_759_781_95),
        (10.0, 56.994_711_229_002_9),
    ];
    for (r, want) in scene {
        let got = autocorrelation(Prior::Scene, r);
        assert!(
            ((got - want) / want).abs() < 1e-12,
            "k({r}) = {got}, want {want}"
        );
    }
    let k0 = 0.693_977_817_177_985_1;
    let flat = [
        (1.0, 0.167_487_694_187_868_3),
        (2.5, 0.019_749_728_929_933_513),
        (10.0, -0.003_211_363_313_301_274),
    ];
    assert!((autocorrelation(Prior::Flat, 0.0) - 1.0).abs() < 1e-15);
    for (r, want) in flat {
        let got = autocorrelation(Prior::Flat, r);
        assert!((got - want / k0).abs() < 1e-12, "flat k({r}) = {got}");
    }
}

/// The control the specification asks first: at the nominal places the
/// design passes every frequency to 0.35 cycles a photosite unchanged (the
/// identity within the band), and its noise gain is the nominal one by
/// definition (factor 1.000).
#[test]
fn at_the_nominal_places_the_design_is_the_identity_within_the_band() {
    let k = design_group(&NOMINAL, &ONES, &SETTINGS);
    for c in 0..3 {
        assert!((k.noise_factor(c) - 1.0).abs() < 1e-12);
        assert_eq!(k.colour[c].s2, SETTINGS.s2);
        for d in &k.colour[c].parity {
            for ring in RINGS {
                let fs = ring_freqs(ring.0, ring.1);
                let mut mean = 0.0;
                for f in &fs {
                    let (re, im) = response(d, &NOMINAL, *f);
                    assert!(
                        (re - 1.0).abs() < 0.02 && im.abs() < 1e-9,
                        "colour {c} f {f:?}: {re} {im}"
                    );
                    mean += re / fs.len() as f64;
                }
                // The review's rule for s2: at least 0.99 to 0.35 cycles.
                assert!(mean >= 0.99, "colour {c} ring {ring:?}: {mean}");
            }
            // The weights sum to one (a level passes unchanged).
            let s: f64 = d.taps.iter().map(|t| t.w).sum();
            assert!((s - 1.0).abs() < 1e-9);
        }
        // The kernel removes the noise above the cut and keeps the rest:
        // under one sample (red, blue) or half a sample (green).
        let unit = if c == 1 { 0.5 } else { 1.0 };
        let g = k.colour[c].gain;
        assert!(g < unit && g > 0.7 * unit, "colour {c}: gain {g}");
    }
}

/// Bar 1's numbers on exact ring plants at real positions: the noise-free
/// error over signal at 0.30-0.35 cycles a photosite stays at the size the
/// prototype's record states for its plant (red at most 1.1e-3, green at
/// most 1.6e-5, for R 2.5 and s2 0.01, largest over ten groups), and the
/// three controls that must fail it do.
#[test]
fn a_planted_scene_at_real_positions_is_recovered_and_the_controls_fail() {
    let sets = [g00(), g10(), g18(), g26(), g29()];
    let top = RINGS[4];
    let mut worst = [0f64; 3];
    for pos in &sets {
        let k = design_group(pos, &ONES, &SETTINGS);
        for c in 0..3 {
            eprintln!(
                "plant {pos:?} colour {c}: {:?}",
                RINGS.map(|r| ring_error(&k.colour[c], pos, r))
            );
            for ring in RINGS {
                let e = ring_error(&k.colour[c], pos, ring);
                if ring == top {
                    worst[c] = worst[c].max(e);
                }
                assert!(e < 1.1e-3, "colour {c} ring {ring:?}: {e}");
            }
        }
    }
    // An even ring of sinusoids weighs the ring's top as much as its foot,
    // where a scene spectrum puts most of its power; green is over the
    // prototype scene figure on it (3.5e-5 at g29).
    assert!(worst[0] < 1.1e-3 && worst[2] < 1.1e-3, "red/blue {worst:?}");
    assert!(worst[1] < 4e-5, "green {worst:?}");

    // Control 1: one member's position wrong by 0.1 photosite (its samples
    // where they really are, the design told otherwise): the error rises by
    // more than ten times somewhere in the band.
    let pos = g29();
    let mut told = pos;
    told[2][1] += 0.1;
    let right = design_group(&pos, &ONES, &SETTINGS);
    let wrong = design_group(&told, &ONES, &SETTINGS);
    let rise = (0..3)
        .flat_map(|c| RINGS.map(|r| (c, r)))
        .map(|(c, r)| {
            // The wrong design's taps read the samples at their true places.
            ring_error(&wrong.colour[c], &pos, r) / ring_error(&right.colour[c], &pos, r)
        })
        .fold(0.0, f64::max);
    assert!(
        rise > 10.0,
        "a 0.1 photosite error rose the error only {rise} times"
    );

    // Control 2: members 2 and 3 swapped: gross.
    let mut swapped = pos;
    swapped.swap(1, 2);
    let s = design_group(&swapped, &ONES, &SETTINGS);
    let e = ring_error(&s.colour[1], &pos, RINGS[1]);
    assert!(e > 1e-2, "swapped members read {e}");

    // Control 3: the flat prior passes the plant but is noisy where real
    // members sit (green over its own nominal gain), against the scene
    // prior's at the same positions.
    let flat = Settings {
        prior: Prior::Flat,
        s2: 1e-4,
        ..SETTINGS
    };
    let mut flat_worst = 0f64;
    let mut scene_worst = 0f64;
    for pos in [g18(), g26()] {
        let f = design_group(&pos, &ONES, &flat);
        let s = design_group(&pos, &ONES, &SETTINGS);
        flat_worst = flat_worst.max(f.colour[1].worst_gain / f.colour[1].nominal_gain);
        scene_worst = scene_worst.max(s.colour[1].worst_gain / s.colour[1].nominal_gain);
    }
    assert!(
        flat_worst > 1.3 && scene_worst < flat_worst,
        "flat {flat_worst}, scene {scene_worst}"
    );
}

/// A whole-photosite slip (g10's member 3 near (1.16, -1.98)) reassigns the
/// member's lattice: the design takes the position as it is, and the group
/// is recovered as well as one at its places.
#[test]
fn a_member_a_whole_photosite_off_is_assembled_on_its_own_lattice() {
    let pos = g10();
    let k = design_group(&pos, &ONES, &SETTINGS);
    assert!(!k.singular() && !k.raised(&SETTINGS));
    for c in 0..3 {
        assert!(ring_error(&k.colour[c], &pos, RINGS[4]) < 1.1e-3);
        assert!(k.noise_factor(c) < 1.5, "colour {c}: {}", k.noise_factor(c));
    }
}

/// Near-coincident members, by the kernel's noise gain: red member 2 moved
/// towards member 1's parity. Far from it nothing is raised; close to it the
/// ladder raises s2 until the gain is under the limit (the prior fills);
/// exactly on it s2 at its own value already fills the parity.
#[test]
fn near_coincident_members_raise_the_regulariser_and_say_so() {
    let at = |d: f64| -> GroupKernels {
        // Member 2 at (d, 0): d = 0 is member 1's parity, 1 its own.
        let pos = [[0.0, 0.0], [d, 0.0], [1.0, 1.0], [0.0, 1.0]];
        design_group(&pos, &ONES, &SETTINGS)
    };
    let far = at(1.0);
    assert!(!far.raised(&SETTINGS));
    for d in [0.02, 0.1] {
        let k = at(d);
        let red = &k.colour[0];
        assert!(red.s2 > SETTINGS.s2, "d {d}: s2 {}", red.s2);
        assert!(!red.singular, "d {d}");
        assert!(red.worst_gain <= SETTINGS.gain_limit * red.nominal_gain + 1e-12);
        // Without the ladder the gain would be many times the limit.
        let raw = design(
            &[[0.0, 0.0], [d, 0.0], [1.0, 1.0], [0.0, 1.0]],
            0,
            (1, 0),
            SETTINGS.radius[0],
            SETTINGS.s2,
            Prior::Scene,
        )
        .unwrap();
        assert!(
            raw.gain > SETTINGS.gain_limit * red.nominal_gain,
            "d {d}: unraised {}",
            raw.gain
        );
    }
    // A ladder that cannot reach the limit leaves the group singular: the
    // caller falls back.
    let strict = Settings {
        gain_limit: 1.5,
        s2_ladder: [0.031, 0.032, 0.033],
        ..SETTINGS
    };
    let pos = [[0.0, 0.0], [0.05, 0.0], [1.0, 1.0], [0.0, 1.0]];
    assert!(design_group(&pos, &ONES, &strict).singular());
}

// ------------------------------------------------------------------ frames

/// A band-limited scene: cosines with power spectral density `psd(|f|)`
/// (per unit frequency area, in units of a white noise's variance), drawn
/// uniformly over the disc to `fmax`.
struct Scene {
    c: Vec<([f64; 2], f64, f64)>,
    mean: f64,
}

impl Scene {
    fn new(seed: u64, n: usize, fmax: f64, mean: f64, psd: &dyn Fn(f64) -> f64) -> Self {
        let mut rng = Lcg(seed);
        let area = std::f64::consts::PI * fmax * fmax;
        let c = (0..n)
            .map(|_| {
                let (r, t) = loop {
                    let (x, y) = (rng.uniform() * 2.0 - 1.0, rng.uniform() * 2.0 - 1.0);
                    if x * x + y * y <= 1.0 {
                        break (fmax * x.hypot(y), y.atan2(x));
                    }
                };
                let f = [r * t.cos(), r * t.sin()];
                let a = (2.0 * psd(r) * area / n as f64).sqrt();
                (f, a, rng.uniform() * std::f64::consts::TAU)
            })
            .collect();
        Self { c, mean }
    }

    fn at(&self, x: f64, y: f64) -> f64 {
        self.mean
            + self
                .c
                .iter()
                .map(|(f, a, ph)| a * (std::f64::consts::TAU * (f[0] * x + f[1] * y) + ph).cos())
                .sum::<f64>()
    }
}

/// A small deterministic generator (no dependency).
struct Lcg(u64);

impl Lcg {
    fn uniform(&mut self) -> f64 {
        self.0 = self
            .0
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963_407);
        ((self.0 >> 11) as f64 + 0.5) / (1u64 << 53) as f64
    }

    fn gauss(&mut self) -> f64 {
        let (u, v) = (self.uniform(), self.uniform());
        (-2.0 * u.ln()).sqrt() * (std::f64::consts::TAU * v).cos()
    }
}

/// Four members' buffers (`w x h` active at origin (8, 8) of a buffer with
/// 8 photosites of margin), each sampling `scene` where it sits, times its
/// gain, plus Gaussian noise of `sigma`, on a black of 512, rounded.
struct Frames {
    data: Vec<Vec<u16>>,
    w: usize,
    h: usize,
}

const MARGIN: usize = 8;
const BLACK: f32 = 512.0;

impl Frames {
    fn new(
        scene: &Scene,
        pos: &[[f64; 2]; 4],
        gains: &[f64; 4],
        (w, h): (usize, usize),
        sigma: f64,
        seed: u64,
    ) -> Self {
        let (bw, bh) = (w + 2 * MARGIN, h + 2 * MARGIN);
        let mut rng = Lcg(seed);
        let data = (0..4)
            .map(|k| {
                let mut v = vec![0u16; bw * bh];
                for y in 0..h {
                    for x in 0..w {
                        // Member k's photosite q sees member 1's q - pos.
                        let s = scene.at(x as f64 - pos[k][0], y as f64 - pos[k][1]) * gains[k]
                            + sigma * rng.gauss();
                        v[(y + MARGIN) * bw + x + MARGIN] =
                            (f64::from(BLACK) + s).round().clamp(0.0, 65535.0) as u16;
                    }
                }
                v
            })
            .collect();
        Self { data, w, h }
    }

    fn views(&self) -> [MemberView<'_>; 4] {
        std::array::from_fn(|k| MemberView {
            data: &self.data[k],
            stride: self.w + 2 * MARGIN,
            buffer_height: self.h + 2 * MARGIN,
            active: [MARGIN, MARGIN, self.w, self.h],
            black: BLACK,
            white: 16383.0,
        })
    }
}

/// The whole frame assembled.
fn assemble_all(f: &Frames, grid: &KernelGrid, clip: f32) -> ([Vec<f32>; 3], BandStats) {
    let views = f.views();
    let m = Members {
        views: &views,
        clip,
    };
    assemble_band(&m, grid, 0, f.h)
}

/// The application reads what the design says: on an exact plant the
/// assembled frame (u16 members, the fast interior path and the folded
/// edges) matches the design applied in `f64` to the true samples within
/// the members' rounding, and the scene within the design's error; the
/// members' exposure gains are divided out.
#[test]
fn the_application_reads_the_design() {
    let pos = g29();
    let gains = [1.0, 0.97, 1.03, 1.01];
    let scene = Scene::new(3, 400, 0.44, 3000.0, &|f| 2000.0 * (-f / 0.1).exp() + 5.0);
    let f = Frames::new(&scene, &pos, &gains, (96, 80), 0.0, 1);
    let k = design_group(&pos, &gains, &SETTINGS);
    let grid = KernelGrid::uniform(k.clone());
    let (rgb, stats) = assemble_all(&f, &grid, 60000.0);
    assert_eq!(stats.nearest, 0);
    assert_eq!(stats.sites, (3 * 96 * 80) as u64);
    let mut worst = [0f64; 3];
    for y in 0..f.h {
        for x in 0..f.w {
            for c in 0..3 {
                let got = f64::from(rgb[c][y * f.w + x]);
                let p = (y % 2) * 2 + x % 2;
                let mut want = 0.0;
                for t in &k.colour[c].parity[p].taps {
                    let (qx, qy) = (x as isize + t.dx, y as isize + t.dy);
                    let (qx, qy) = (reflect(qx, f.w), reflect(qy, f.h));
                    let s = scene.at(qx as f64 - pos[t.member][0], qy as f64 - pos[t.member][1]);
                    want += t.w * s;
                }
                // Rounding of the members to whole DN: at most half a DN a
                // tap times sum |w|.
                let tol = 0.5
                    * k.colour[c].parity[p]
                        .taps
                        .iter()
                        .map(|t| t.w.abs())
                        .sum::<f64>()
                    + 0.05;
                assert!(
                    (got - want).abs() <= tol,
                    "({x}, {y}) colour {c}: {got} {want}"
                );
                // Interior: against the scene itself.
                if x >= 8 && y >= 8 && x + 8 < f.w && y + 8 < f.h {
                    worst[c] = worst[c].max((got - scene.at(x as f64, y as f64)).abs());
                }
            }
        }
    }
    eprintln!("application: largest error against the scene {worst:?}");
    assert!(worst.iter().all(|w| *w < 8.0), "{worst:?}");
}

/// Bar 3 on a plant: flat-field noise through the kernel matches the
/// design's prediction (`sum w^2` times the samples' variance, averaged over
/// the parities) within 1 %, for every colour, at real positions.
#[test]
fn flat_tile_noise_is_the_designs_prediction() {
    for (seed, pos) in [(11u64, g29()), (12, g18())] {
        let scene = Scene::new(1, 1, 0.01, 2000.0, &|_| 0.0);
        let sigma = 20.0;
        let f = Frames::new(&scene, &pos, &ONES, (800, 800), sigma, seed);
        let k = design_group(&pos, &ONES, &SETTINGS);
        let grid = KernelGrid::uniform(k.clone());
        let (rgb, _) = assemble_all(&f, &grid, 60000.0);
        for c in 0..3 {
            let mut s = 0.0;
            let mut s2 = 0.0;
            let mut n = 0.0;
            for y in 16..f.h - 16 {
                for x in 16..f.w - 16 {
                    let v = f64::from(rgb[c][y * f.w + x]);
                    s += v;
                    s2 += v * v;
                    n += 1.0;
                }
            }
            let var = s2 / n - (s / n).powi(2);
            // Rounding to whole DN adds 1/12 DN^2 a sample.
            let want = k.colour[c].gain * (sigma * sigma + 1.0 / 12.0);
            let r = var / want;
            assert!((r - 1.0).abs() < 0.01, "seed {seed} colour {c}: {r}");
        }
    }
}

/// A clipped sample is not spread into its neighbours: sites whose support
/// reads it take their nearest samples (the nominal assembly's), and only
/// a site whose nearest sample is clipped is pinned.
#[test]
fn a_clipped_sample_is_not_spread_into_its_neighbours() {
    let pos = g29();
    let scene = Scene::new(1, 1, 0.01, 1000.0, &|_| 0.0);
    let mut f = Frames::new(&scene, &pos, &ONES, (64, 64), 0.0, 1);
    // One member's red photosite at (30, 30) clipped.
    let bw = f.w + 2 * MARGIN;
    f.data[1][(30 + MARGIN) * bw + 30 + MARGIN] = 16000;
    let grid = KernelGrid::uniform(design_group(&pos, &ONES, &SETTINGS));
    let clip = 15000.0;
    let (rgb, stats) = assemble_all(&f, &grid, clip);
    assert!(stats.nearest > 0 && stats.nearest < 40, "{stats:?}");
    // Every value, red included, stays at the flat level or is pinned; none
    // carries the clipped value spread by the kernel.
    let mut pinned = 0;
    for c in 0..3 {
        for v in &rgb[c] {
            if v.is_nan() {
                pinned += 1;
            } else {
                assert!((v - 1000.0).abs() < 1.0, "colour {c}: {v}");
            }
        }
    }
    assert!(
        pinned as u64 == stats.pinned && pinned <= 2,
        "{pinned} {stats:?}"
    );
}

/// Bar 4: at the nominal tolerance (every member 0.01 photosite from its
/// place) the kernel and the nominal assembly agree to under a tenth of the
/// sensor's noise in every ring to 0.35 cycles a photosite, on a plant at
/// the series' signal-to-noise (the prior's spectrum); at 0.03 they do not
/// in green (the review's `near_nominal.py`: the failing input).
#[test]
fn kernel_and_nominal_assembly_agree_at_the_nominal_tolerance() {
    let reading = |delta: f64, seed: u64| -> [[f64; 5]; 3] {
        let mut rng = Lcg(seed);
        let mut pos = NOMINAL;
        for p in pos.iter_mut().skip(1) {
            let t = rng.uniform() * std::f64::consts::TAU;
            p[0] += delta * t.cos();
            p[1] += delta * t.sin();
        }
        let sigma = 1.0;
        // Signal over one sample's noise by frequency: the prior.
        let scene = Scene::new(seed, 1500, FCUT, 5000.0, &|f| spectrum(Prior::Scene, f));
        let (w, h) = (96, 96);
        let fr = Frames::new(&scene, &pos, &ONES, (w, h), sigma, seed + 7);
        let grid = KernelGrid::uniform(design_group(&pos, &ONES, &SETTINGS));
        let (rgb, _) = assemble_all(&fr, &grid, 60000.0);
        // The nominal assembly of the same samples: each site's colour from
        // the member whose whole offset gives it (green the mean of two).
        let views = fr.views();
        let m = Members {
            views: &views,
            clip: 60000.0,
        };
        let nominal = |c: usize, x: usize, y: usize| -> f64 {
            let mut s = 0.0;
            let mut n = 0.0;
            for (k, p) in NOMINAL.iter().enumerate() {
                let (qx, qy) = (x as isize + p[0] as isize, y as isize + p[1] as isize);
                if cfa_colour(qx, qy) == c {
                    s += f64::from(m.at(k, qx, qy));
                    n += 1.0;
                }
            }
            s / n
        };
        // Difference power in each ring over one nominal plane's noise
        // power there (white, sigma^2 a site for red and blue, sigma^2 / 2
        // for green), on the central 64 x 64 by a direct DFT.
        let n = 64usize;
        let o = 16usize;
        std::array::from_fn(|c| {
            let diff: Vec<f64> = (0..n * n)
                .map(|i| {
                    let (x, y) = (o + i % n, o + i / n);
                    f64::from(rgb[c][y * w + x]) - nominal(c, x, y)
                })
                .collect();
            let unit = if c == 1 { 0.5 } else { 1.0 } * sigma * sigma;
            RINGS.map(|(lo, hi)| {
                let (mut p, mut bins) = (0.0, 0.0);
                for v in 0..n {
                    for u in 0..n {
                        let fx = if u < n / 2 {
                            u as f64
                        } else {
                            u as f64 - n as f64
                        } / n as f64;
                        let fy = if v < n / 2 {
                            v as f64
                        } else {
                            v as f64 - n as f64
                        } / n as f64;
                        let r = fx.hypot(fy);
                        if !(r >= lo && r < hi) {
                            continue;
                        }
                        let (mut re, mut im) = (0.0, 0.0);
                        for (i, d) in diff.iter().enumerate() {
                            let a =
                                std::f64::consts::TAU * (fx * (i % n) as f64 + fy * (i / n) as f64);
                            re += d * a.cos();
                            im -= d * a.sin();
                        }
                        p += (re * re + im * im) / (n * n) as f64;
                        bins += 1.0;
                    }
                }
                p / bins / unit
            })
        })
    };
    let mut held = 0f64;
    for seed in [21, 22] {
        let r = reading(NOMINAL_TOLERANCE, seed);
        for c in 0..3 {
            for v in r[c] {
                held = held.max(v);
            }
        }
    }
    eprintln!(
        "continuity: kernel less nominal over one plane's noise, largest over rings, colours and two seeds: {held:.4} at 0.01"
    );
    assert!(held < 0.1, "at 0.01: {held}");
    let far = reading(0.03, 21);
    let green_far = far[1].iter().copied().fold(0.0, f64::max);
    eprintln!(
        "continuity: green at 0.03 reads {green_far:.4} (rings {:?})",
        far[1]
    );
    assert!(
        green_far > held,
        "at 0.03 green reads {green_far}, at 0.01 {held}"
    );
}

/// The guard: on a group whose members are where the design says, every
/// member's leave-one-out residual reads about one sample's noise in every
/// tile; a member that moved in part of the frame reads several times its
/// siblings in the tiles where it moved.
#[test]
fn the_guard_reads_noise_and_finds_a_member_that_moved_in_part() {
    let pos = g29();
    let scene = Scene::new(5, 600, 0.40, 3000.0, &|f| 5e6 * (-f / 0.1).exp());
    let (w, h) = (256, 256);
    let noise = crate::profile::noise_model_for(
        "ILCE-7CR",
        Some(100.0),
        crate::noise::Levels {
            black: BLACK,
            white: 16383.0,
        },
    );
    let sigma = f64::from(noise.sigma(CfaPlane::G1, 3000.0));
    let f = Frames::new(&scene, &pos, &ONES, (w, h), sigma, 9);
    let grid = KernelGrid::uniform(design_group(&pos, &ONES, &SETTINGS));
    let views = f.views();
    let m = Members {
        views: &views,
        clip: 60000.0,
    };
    let g = guard(&m, &grid, &noise, 64);
    assert_eq!(g.summary(GUARD_MIN_SAMPLES).disagree, 0);
    for (t, chi) in g.chi.iter().enumerate() {
        for (k, v) in chi.iter().enumerate() {
            if g.n[t][k] > 20 {
                assert!(*v > 0.5 && *v < 1.6, "tile {t} member {k}: {v}");
            }
        }
    }
    // Member 3 moved 0.5 photosite in its lower half only.
    let mut moved = pos;
    moved[2][1] += 0.5;
    let lower = Frames::new(&scene, &moved, &ONES, (w, h), sigma, 9);
    let mut f2 = Frames::new(&scene, &pos, &ONES, (w, h), sigma, 9);
    let bw = w + 2 * MARGIN;
    for y in h / 2..h {
        let r = (y + MARGIN) * bw;
        f2.data[2][r..r + bw].copy_from_slice(&lower.data[2][r..r + bw]);
    }
    let views = f2.views();
    let m = Members {
        views: &views,
        clip: 60000.0,
    };
    let g = guard(&m, &grid, &noise, 64);
    for ty in 0..g.ty {
        for tx in 0..g.tx {
            let t = ty * g.tx + tx;
            if g.n[t][2] < 20 {
                continue;
            }
            let chi = g.chi[t];
            let top = chi.iter().copied().fold(0.0, f32::max);
            if ty * 64 >= h / 2 + 16 {
                // The moved member reads the most, over the guard's limit.
                assert!(
                    chi[2] == top && top > GUARD_CHI,
                    "moved tile {tx},{ty}: {chi:?}"
                );
            } else if (ty + 1) * 64 <= h / 2 - 16 {
                assert!(top < 1.6, "still tile {tx},{ty}: {chi:?}");
            }
        }
    }
    let s = g.summary(GUARD_MIN_SAMPLES);
    // Two of four tile rows moved, the boundary row's tiles included.
    assert!(
        s.disagree * 4 >= s.tiles && s.disagree * 2 <= s.tiles + s.tx,
        "{s:?}"
    );
    assert_eq!(s.culprit, [0, 0, s.disagree, 0], "{s:?}");
}

/// A field (a member's position varying across the frame) gives each block
/// its own design, and blocks at the same positions share one.
#[test]
fn a_field_designs_each_block_at_its_own_positions() {
    let base = g29();
    let at = |x: f64, _y: f64| -> [[f64; 2]; 4] {
        let mut p = base;
        p[3][0] += 1e-4 * (x - 1000.0);
        p
    };
    let grid = KernelGrid::by_blocks(2048, 1024, &at, &ONES, &SETTINGS);
    assert_eq!((grid.cols, grid.rows), (4, 2));
    // Four distinct columns of positions, shared down each column.
    assert_eq!(grid.sets.len(), 4);
    let a = grid.at(10, 10);
    let b = grid.at(10, 900);
    assert_eq!(a.positions, b.positions);
    let c = grid.at(1600, 10);
    assert!((c.positions[3][0] - a.positions[3][0] - 0.1536).abs() < 2e-3);
}

// ------------------------------------------------------------------ the guard on a small subject

/// The rule the review found diluted: a group falls back when more than 2 %
/// of every judged tile of the frame disagrees (a member over
/// [`GUARD_CHI`]).
const OLD_GUARD_SHARE: f64 = 0.02;

/// A plant for the guard: a black ground (2 DN, a 1.5 DN fixed pattern,
/// noise) with one subject, a disk covering `share` of the frame at about
/// 300 DN whose in-focus core (the disk's inner 0.63 of radius, 40 % of its
/// area) carries texture and whose rim is smooth; member 3's subject moved
/// a further `moved` photosite down (the ground did not move). The design
/// is at the members' true places, as the windows would read them from the
/// static frame.
fn guard_plant(
    share: f64,
    moved: f64,
    size: (usize, usize),
    seed: u64,
) -> (Vec<Vec<u16>>, [[f64; 2]; 4]) {
    guard_plant_at(share, moved, size, seed, 4e5)
}

/// [`guard_plant`] with the core's texture power `strength` (its spectral
/// density at zero frequency, DN^2 per unit frequency area).
fn guard_plant_at(
    share: f64,
    moved: f64,
    (w, h): (usize, usize),
    seed: u64,
    strength: f64,
) -> (Vec<Vec<u16>>, [[f64; 2]; 4]) {
    use rayon::prelude::*;
    let pos = g29();
    let radius = (share * (w * h) as f64 / std::f64::consts::PI).sqrt();
    let core = 0.63 * radius;
    let (cx, cy) = (w as f64 * 0.5, h as f64 * 0.5);
    let tex = Scene::new(seed, 14, 0.30, 0.0, &|f| strength * (-f / 0.12).exp());
    let mut frng = Lcg(4242);
    let (bw, bh) = (w + 2 * MARGIN, h + 2 * MARGIN);
    let fixed: Vec<f32> = (0..bw * bh).map(|_| (1.5 * frng.gauss()) as f32).collect();
    let data = (0..4)
        .map(|k| {
            let mut v = vec![0u16; bw * bh];
            v.par_chunks_mut(bw).enumerate().for_each(|(by, row)| {
                let mut rng = Lcg(seed * 1_000_003 + (k * 100_000 + by) as u64);
                for (bx, d) in row.iter_mut().enumerate() {
                    let (x, y) = (bx as f64 - MARGIN as f64, by as f64 - MARGIN as f64);
                    // Member k's photosite q sees member 1's q - pos; member
                    // 3's subject a further `moved` down.
                    let (sx, mut sy) = (x - pos[k][0], y - pos[k][1]);
                    let rr = ((sx - cx).powi(2) + (sy - cy).powi(2)).sqrt();
                    if k == 2 && rr < radius + 4.0 {
                        sy -= moved;
                    }
                    let r = ((sx - cx).powi(2) + (sy - cy).powi(2)).sqrt();
                    let inside = 0.5 * (1.0 - ((r - radius) / 3.0).tanh());
                    let focus = 0.5 * (1.0 - ((r - core) / 6.0).tanh());
                    let s = 2.0 + inside * (300.0 + focus * tex.at(sx, sy));
                    let sigma = (0.4 * s.max(0.0) + 1.7).sqrt();
                    let f = f64::from(fixed[by * bw + bx]);
                    *d = (f64::from(BLACK) + s + f + sigma * rng.gauss())
                        .round()
                        .clamp(0.0, 65535.0) as u16;
                }
            });
            v
        })
        .collect();
    (data, pos)
}

fn guard_on(data: &[Vec<u16>], pos: &[[f64; 2]; 4], (w, h): (usize, usize)) -> GuardSummary {
    let f = Frames {
        data: data.to_vec(),
        w,
        h,
    };
    let views = f.views();
    let m = Members {
        views: &views,
        clip: 60000.0,
    };
    let noise = crate::profile::noise_model_for(
        "ILCE-7CR",
        Some(100.0),
        crate::noise::Levels {
            black: BLACK,
            white: 16383.0,
        },
    );
    let grid = KernelGrid::uniform(design_group(pos, &ONES, &SETTINGS));
    let g = guard(&m, &grid, &noise, 128);
    if std::env::var("P4B_GUARD_PRINT").is_ok() {
        let mut d: Vec<f32> = g.detail.iter().copied().filter(|v| v.is_finite()).collect();
        d.sort_by(f32::total_cmp);
        let top: Vec<f32> = g
            .chi
            .iter()
            .map(|c| c.iter().copied().fold(0.0, f32::max))
            .collect();
        let mut t = top.clone();
        t.sort_by(f32::total_cmp);
        eprintln!(
            "detail p50 {} p99 {} max {}; chi max p99 {} max {}",
            d[d.len() / 2],
            d[d.len() * 99 / 100],
            d[d.len() - 1],
            t[t.len() * 99 / 100],
            t[t.len() - 1]
        );
    }
    g.summary(GUARD_MIN_SAMPLES)
}

/// The failing input of the guard the review found (B2): a subject on a
/// black ground covering 3 % of the frame, its in-focus core moved 0.3
/// photosite in one member. Counted over every tile of the frame, the
/// disagreeing tiles stay under 2 % and the group passes; judged against
/// the tiles that can show a misplacement, and as a cluster, it falls back.
/// The same plant unmoved does not.
#[test]
fn the_guard_catches_a_small_subject_that_moved_in_one_member() {
    let size = (4096, 3072);
    let (data, pos) = guard_plant(0.03, 0.3, size, 7);
    let s = guard_on(&data, &pos, size);
    eprintln!("3 % moved 0.3: {s:?}");
    // The old rule: disagreeing tiles over every judged tile of the frame.
    let old = s.disagree as f64 > OLD_GUARD_SHARE * s.tiles as f64;
    assert!(!old, "the plant must pass the old guard: {s:?}");
    assert!(s.falls_back(), "{s:?}");
    let (still, pos) = guard_plant(0.03, 0.0, size, 7);
    let s = guard_on(&still, &pos, size);
    eprintln!("3 % unmoved: {s:?}");
    assert!(!s.falls_back(), "{s:?}");
}

/// The guard's sweep (lane p4b, the root's third item): subjects covering
/// 1, 3 and 10 % of a 9504 x 6336 frame, their cores moved 0.1, 0.2, 0.3
/// and 0.5 photosite in member 3 (and unmoved), at two texture strengths,
/// three seeds; the old rule (2 % of every judged tile) and the new one.
/// With `P4B_GUARD_CROPS=dir`, the assembled plane over the subject's
/// centre (512 x 512, red, green, blue `f32`, black subtracted) for every
/// case of seed 0, and the unmoved one, as raw files.
///
///   cargo test --release -p strehl-core --lib guard_sweep -- --ignored --nocapture
#[test]
#[ignore = "guard sweep: minutes in release; run by hand"]
fn guard_sweep() {
    let size = (9504, 6336);
    let crops = std::env::var("P4B_GUARD_CROPS").ok();
    for strength in [4e5, 1e5] {
        for share in [0.01, 0.03, 0.10] {
            for moved in [0.0, 0.1, 0.2, 0.3, 0.5] {
                for seed in 0..3u64 {
                    let (data, pos) = guard_plant_at(share, moved, size, 11 + seed, strength);
                    let s = guard_on(&data, &pos, size);
                    let old = s.tiles > 0 && s.disagree as f64 > OLD_GUARD_SHARE * s.tiles as f64;
                    eprintln!(
                        "SWEEP strength {strength:.0e} share {share} moved {moved} seed {seed}: old {} new {} | measurable {} disagree {} ({} measurable) cluster {}",
                        if old { "FALLS BACK" } else { "passes" },
                        if s.falls_back() {
                            "FALLS BACK"
                        } else {
                            "passes"
                        },
                        s.measurable,
                        s.disagree,
                        s.disagree_measurable,
                        s.largest_cluster
                    );
                    if let (Some(dir), 0) = (&crops, seed) {
                        let f = Frames {
                            data: data.clone(),
                            w: size.0,
                            h: size.1,
                        };
                        let views = f.views();
                        let m = Members {
                            views: &views,
                            clip: 60000.0,
                        };
                        let grid = KernelGrid::uniform(design_group(&pos, &ONES, &SETTINGS));
                        let (y0, x0) = (size.1 / 2 - 256, size.0 / 2 - 256);
                        let (rgb, _) = assemble_band(&m, &grid, y0, 512);
                        let mut out = Vec::with_capacity(3 * 512 * 512 * 4);
                        for c in &rgb {
                            for y in 0..512 {
                                for v in &c[y * size.0 + x0..y * size.0 + x0 + 512] {
                                    out.extend_from_slice(&v.to_le_bytes());
                                }
                            }
                        }
                        std::fs::write(
                            format!("{dir}/plant-{strength:.0e}-{share}-{moved}.f32"),
                            out,
                        )
                        .unwrap();
                    }
                }
            }
        }
    }
}

// ------------------------------------------------------------ review plants

/// A plant on a black ground (as [`guard_plant_at`]): `scene(k, x, y)` is the
/// signal member `k` sees at member 1's scene point `(x, y)` (the caller moves
/// what moves).
fn review_frames(
    (w, h): (usize, usize),
    seed: u64,
    scene: &(dyn Fn(usize, f64, f64) -> f64 + Sync),
) -> (Vec<Vec<u16>>, [[f64; 2]; 4]) {
    use rayon::prelude::*;
    let pos = g29();
    let mut frng = Lcg(4242);
    let (bw, bh) = (w + 2 * MARGIN, h + 2 * MARGIN);
    let fixed: Vec<f32> = (0..bw * bh).map(|_| (1.5 * frng.gauss()) as f32).collect();
    let data = (0..4)
        .map(|k| {
            let mut v = vec![0u16; bw * bh];
            v.par_chunks_mut(bw).enumerate().for_each(|(by, row)| {
                let mut rng = Lcg(seed * 1_000_003 + (k * 100_000 + by) as u64);
                for (bx, d) in row.iter_mut().enumerate() {
                    let (x, y) = (bx as f64 - MARGIN as f64, by as f64 - MARGIN as f64);
                    let s = 2.0 + scene(k, x - pos[k][0], y - pos[k][1]);
                    let sigma = (0.4 * s.max(0.0) + 1.7).sqrt();
                    let f = f64::from(fixed[by * bw + bx]);
                    *d = (f64::from(BLACK) + s + f + sigma * rng.gauss())
                        .round()
                        .clamp(0.0, 65535.0) as u16;
                }
            });
            v
        })
        .collect();
    (data, pos)
}

/// Review of lane p4b's guard (root's questions after the rework): confined
/// movements the lane's sweep did not plant. Each case prints whether the
/// group falls back, the tiles with detail, the disagreeing ones, the largest
/// cluster and the largest chi on any tile (detail or not).
///
///   cargo test --release -p strehl-core --lib review_guard_plants -- --ignored --nocapture
#[test]
#[ignore = "review plants: minutes in release; run by hand"]
fn review_guard_plants() {
    let size = (4096usize, 3072usize);
    let (w, h) = (size.0 as f64, size.1 as f64);
    let strong = Scene::new(21, 14, 0.30, 0.0, &|f| 4e5 * (-f / 0.12).exp());
    let weak = Scene::new(21, 14, 0.30, 0.0, &|f| 1e5 * (-f / 0.12).exp());
    let (sr, wr) = (&strong, &weak);
    // A disk of `share` of the frame centred at (cx, cy), textured core, moved
    // `dy` down / `dx` across in the members of `moved`.
    let disk = |share: f64,
                cx: f64,
                cy: f64,
                tex: &Scene,
                moved: &[usize],
                dx: f64,
                dy: f64,
                k: usize,
                x: f64,
                y: f64| {
        let radius = (share * w * h / std::f64::consts::PI).sqrt();
        let core = 0.63 * radius;
        let (mut sx, mut sy) = (x, y);
        if moved.contains(&k) && ((x - cx).powi(2) + (y - cy).powi(2)).sqrt() < radius + 4.0 {
            sx -= dx;
            sy -= dy;
        }
        let r = ((sx - cx).powi(2) + (sy - cy).powi(2)).sqrt();
        let inside = 0.5 * (1.0 - ((r - radius) / 3.0).tanh());
        let focus = 0.5 * (1.0 - ((r - core) / 6.0).tanh());
        inside * (300.0 + focus * tex.at(sx, sy))
    };
    // A bar (an antenna, a leg): `half` photosites half-width, from (x0, y0)
    // to (x1, y1), bright and textured along its length, moved in `moved`.
    let bar = |x0: f64,
               y0: f64,
               x1: f64,
               y1: f64,
               half: f64,
               edge: f64,
               moved: &[usize],
               dx: f64,
               dy: f64,
               k: usize,
               x: f64,
               y: f64| {
        let (mut sx, mut sy) = (x, y);
        let near = |px: f64, py: f64| {
            let (vx, vy) = (x1 - x0, y1 - y0);
            let t = (((px - x0) * vx + (py - y0) * vy) / (vx * vx + vy * vy)).clamp(0.0, 1.0);
            ((px - x0 - t * vx).powi(2) + (py - y0 - t * vy).powi(2)).sqrt()
        };
        if moved.contains(&k) && near(x, y) < half + 6.0 {
            sx -= dx;
            sy -= dy;
        }
        let d = near(sx, sy);
        let inside = 0.5 * (1.0 - ((d - half) / edge).tanh());
        inside * (600.0 + strong.at(sx, sy))
    };
    let body =
        |k: usize, x: f64, y: f64| disk(0.02, 0.35 * w, 0.5 * h, &strong, &[], 0.0, 0.0, k, x, y);
    type Case<'a> = (&'a str, Box<dyn Fn(usize, f64, f64) -> f64 + Sync + 'a>);
    let mut cases: Vec<Case> = Vec::new();
    for &m in &[0.0, 0.1, 0.3] {
        cases.push((
            Box::leak(format!("disk 0.3 % strong, member 3 moved {m}").into_boxed_str()),
            Box::new(move |k, x, y| disk(0.003, 0.5 * w, 0.5 * h, sr, &[2], 0.0, m, k, x, y)),
        ));
        cases.push((
            Box::leak(format!("disk 30 % strong, member 3 moved {m}").into_boxed_str()),
            Box::new(move |k, x, y| disk(0.30, 0.5 * w, 0.5 * h, sr, &[2], 0.0, m, k, x, y)),
        ));
        cases.push((
            Box::leak(
                format!("disk 3 % at the frame's left edge, member 3 moved {m}").into_boxed_str(),
            ),
            Box::new(move |k, x, y| disk(0.03, 0.0, 0.5 * h, sr, &[2], 0.0, m, k, x, y)),
        ));
        cases.push((
            Box::leak(format!("disk 3 % strong, members 2 AND 3 moved {m}").into_boxed_str()),
            Box::new(move |k, x, y| disk(0.03, 0.5 * w, 0.5 * h, sr, &[1, 2], 0.0, m, k, x, y)),
        ));
    }
    for &m in &[0.0, 1.0] {
        cases.push((
            Box::leak(format!("disk 3 % weak, member 3 moved {m}").into_boxed_str()),
            Box::new(move |k, x, y| disk(0.03, 0.5 * w, 0.5 * h, wr, &[2], 0.0, m, k, x, y)),
        ));
    }
    for &m in &[0.0, 0.3, 0.5, 1.0, 2.0] {
        cases.push((Box::leak(format!("vertical antenna 4 px wide, 1500 px long, member 3 moved across {m} (body still)").into_boxed_str()),
            Box::new(move |k, x, y| body(k, x, y) + bar(0.6 * w, 0.2 * h, 0.62 * w, 0.2 * h + 1500.0, 2.0, 0.8, &[2], m, 0.0, k, x, y))));
        cases.push((
            Box::leak(
                format!(
                    "horizontal leg 6 px wide, 1500 px long, member 3 moved down {m} (body still)"
                )
                .into_boxed_str(),
            ),
            Box::new(move |k, x, y| {
                body(k, x, y)
                    + bar(
                        0.5 * w,
                        0.75 * h,
                        0.5 * w + 1500.0,
                        0.75 * h + 40.0,
                        3.0,
                        0.8,
                        &[2],
                        0.0,
                        m,
                        k,
                        x,
                        y,
                    )
            }),
        ));
    }
    for &e in &[1.5, 2.5] {
        for &m in &[0.0, 0.3] {
            cases.push((Box::leak(format!("horizontal leg 6 px wide, edge {e} px, member 3 moved down {m} (body still)").into_boxed_str()),
                Box::new(move |k, x, y| body(k, x, y) + bar(0.5 * w, 0.75 * h, 0.5 * w + 1500.0, 0.75 * h + 40.0, 3.0, e, &[2], 0.0, m, k, x, y))));
        }
    }
    for &m in &[0.0, 0.5, 1.0] {
        cases.push((
            Box::leak(format!("disk 0.1 % strong, member 3 moved {m}").into_boxed_str()),
            Box::new(move |k, x, y| disk(0.001, 0.5 * w, 0.5 * h, sr, &[2], 0.0, m, k, x, y)),
        ));
    }
    for (name, f) in &cases {
        let (data, pos) = review_frames(size, 3, f.as_ref());
        let fr = Frames {
            data: data.clone(),
            w: size.0,
            h: size.1,
        };
        let views = fr.views();
        let m = Members {
            views: &views,
            clip: 60000.0,
        };
        let noise = crate::profile::noise_model_for(
            "ILCE-7CR",
            Some(100.0),
            crate::noise::Levels {
                black: BLACK,
                white: 16383.0,
            },
        );
        let grid = KernelGrid::uniform(design_group(&pos, &ONES, &SETTINGS));
        let g = guard(&m, &grid, &noise, 128);
        let s = g.summary(GUARD_MIN_SAMPLES);
        let (mut top, mut top_detail) = (0f32, 0f32);
        for (c, d) in g.chi.iter().zip(&g.detail) {
            let v = c.iter().copied().fold(0.0, f32::max);
            if v > top {
                top = v;
                top_detail = *d;
            }
        }
        eprintln!(
            "REVIEW {name}: {} | measurable {} disagree {} cluster {} | any tile: disagree {} of {}, largest chi {top:.2} (its detail {top_detail:.2})",
            if s.falls_back() {
                "FALLS BACK"
            } else {
                "passes"
            },
            s.measurable,
            s.disagree_measurable,
            s.largest_cluster,
            s.disagree,
            s.tiles
        );
    }
}

/// The review of the reworked guard: a subject with fewer tiles of detail
/// than a cluster could never fall back (the cluster rule needs four, the
/// share rule four). A subject of 0.1 % of the frame (one or two tiles with
/// detail), moved a whole photosite in one member, passed. Now a disagreeing
/// tile falls it back when there are too few for a cluster; the same subject
/// unmoved passes; a group with no tile of detail is recorded as not judged.
#[test]
fn a_subject_too_small_for_a_cluster_is_still_judged() {
    let size = (4096, 3072);
    let (moved, pos) = guard_plant_at(0.001, 1.0, size, 7, 4e5);
    let s = guard_on(&moved, &pos, size);
    eprintln!("0.1 % moved 1.0: {s:?}");
    assert!(s.measurable >= 1 && s.too_small_for_a_cluster(), "{s:?}");
    assert!(
        s.largest_cluster < GUARD_CLUSTER,
        "the old rules cannot speak: {s:?}"
    );
    assert!(s.falls_back(), "{s:?}");
    let (still, pos) = guard_plant_at(0.001, 0.0, size, 7, 4e5);
    let s = guard_on(&still, &pos, size);
    eprintln!("0.1 % unmoved: {s:?}");
    assert!(!s.falls_back(), "{s:?}");
    // Arithmetic of the rule.
    let none = GuardSummary::default();
    assert!(!none.judged() && !none.falls_back());
    let big = GuardSummary {
        measurable: 40,
        disagree_measurable: 1,
        largest_cluster: 1,
        ..Default::default()
    };
    assert!(
        big.judged() && !big.falls_back(),
        "a single tile of many does not"
    );
}
