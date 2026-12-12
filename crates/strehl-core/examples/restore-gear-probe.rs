//! Lane restore-gear (2026-12-11): the restoration's measurement re-made on
//! subsets of a render's usable tiles, with the engine's own functions
//! (`strehl_core::optical_restore`). Input: the JSON written under
//! `STREHL_RESTORE_GEAR_PROBE` (each usable tile's radial spectra). The sum
//! of tiles' spectra is linear, so a subset's spectra are the mean of its
//! tiles' records, as `SpectrumSum::radial` gives for their sum.
//!
//! What is copied from `merge_cmd/optical-restore.rs restore()`, not called:
//! the order of the cutoff choice without the store (joint fit below 0.88
//! with relative residual at most 0.05, else green's own fit below 0.88,
//! else unmeasurable: then `--cutoff g` stands in, as a stored fit would),
//! the noise halved for the model, the Safe budget 1.7, gain cap 8, a 128
//! grid. The `own` mode checks that copy against the render's own design.
//!
//! Modes (each prints one JSON object per line):
//!   own   <probe> [--cutoff g]
//!   thin  <probe> <sizes,..> <draws> <seed> [--cutoff g]
//!   swap  <probeA> <probeB> [--cutoff g]
//!   split <probe> <sizes,..> <draws> <seed> [--cutoff g]
//!   gear  <probe> --cutoff g --blend <r,g,b | file> (one design with both given)
use strehl_core::optical_restore as core;

const JOINT_CEILING: f64 = 0.88;
const JOINT_RESIDUAL_LIMIT: f64 = 0.05;
const MAX_GAIN: f64 = 8.0;
const BUDGET: f64 = 1.7;

struct TileRec {
    share: f64,
    spread: f64,
    own: [(Vec<f64>, Vec<f64>); 3],
    reference: [(Vec<f64>, Vec<f64>); 3],
}

struct Probe {
    tiles: Vec<TileRec>,
    result: Option<serde_json::Value>,
}

fn load(path: &str) -> Probe {
    let v: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(path).expect("probe file")).expect("json");
    let arr = |x: &serde_json::Value| -> Vec<f64> {
        x.as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_f64().unwrap())
            .collect()
    };
    let pair = |x: &serde_json::Value| (arr(&x["signal"]), arr(&x["noise"]));
    let tiles = v["tiles"]
        .as_array()
        .unwrap()
        .iter()
        .map(|t| {
            let f = t["focus_p10_p50_p90"].as_array();
            TileRec {
                share: t["share"].as_f64().unwrap_or(f64::NAN),
                spread: f
                    .map(|f| f[2].as_f64().unwrap() - f[0].as_f64().unwrap())
                    .unwrap_or(f64::NAN),
                own: std::array::from_fn(|c| pair(&t["own"][c])),
                reference: std::array::from_fn(|c| pair(&t["reference"][c])),
            }
        })
        .collect();
    Probe {
        tiles,
        result: v.get("result").cloned(),
    }
}

/// Spectra of a subset: the mean of its tiles' records.
fn spectra(tiles: &[&TileRec], reference: bool) -> [core::Spectrum; 3] {
    let count = core::SpectrumSum::new().radial().count;
    std::array::from_fn(|c| {
        let mut s = vec![0.0; core::BINS];
        let mut n = vec![0.0; core::BINS];
        for t in tiles {
            let (ts, tn) = if reference {
                &t.reference[c]
            } else {
                &t.own[c]
            };
            for b in 0..core::BINS {
                s[b] += ts[b];
                n[b] += tn[b];
            }
        }
        let k = tiles.len().max(1) as f64;
        core::Spectrum {
            signal: s.iter().map(|v| v / k).collect(),
            noise: n.iter().map(|v| v / k).collect(),
            count: count.clone(),
            tiles: tiles.len(),
        }
    })
}

struct Measured {
    cutoffs: Option<[f64; 3]>,
    source: &'static str,
    joint: (f64, f64),
    own_fit: [f64; 3],
    blend: [Vec<f64>; 3],
    so: [core::Spectrum; 3],
}

fn from_green(g: f64) -> [f64; 3] {
    std::array::from_fn(|c| g * core::WAVELENGTH_UM[1] / core::WAVELENGTH_UM[c])
}

fn measure(tiles: &[&TileRec], given: Option<f64>) -> Measured {
    let centres = core::centres();
    let so = spectra(tiles, false);
    let sr = spectra(tiles, true);
    let own_fit: [f64; 3] = std::array::from_fn(|c| core::fit_cutoff(&centres, &sr[c].signal).0);
    let joint = core::fit_cutoff_joint(&centres, [&sr[0].signal, &sr[1].signal, &sr[2].signal]);
    let (cutoffs, source) = if joint.0 < JOINT_CEILING && joint.1 <= JOINT_RESIDUAL_LIMIT {
        (Some(from_green(joint.0)), "joint")
    } else if joint.0 < JOINT_CEILING && own_fit[1] < JOINT_CEILING {
        (Some(from_green(own_fit[1])), "green")
    } else if let Some(g) = given {
        (Some(from_green(g)), "given")
    } else {
        (None, "unmeasurable")
    };
    let blend = std::array::from_fn(|c| core::blend_transfer(&centres, &so[c], &sr[c]));
    Measured {
        cutoffs,
        source,
        joint,
        own_fit,
        blend,
        so,
    }
}

struct Design {
    sigma: f64,
    rise: f64,
    within: bool,
    gain: [f64; 3],
    mtf: [f64; 2],
    alpha: f64,
}

/// The design as `restore` makes it for green, from a cutoff set, blend
/// transfers and the halves' spectra.
fn design(cutoffs: [f64; 3], blend: &[Vec<f64>; 3], so: &[core::Spectrum; 3]) -> Option<Design> {
    let centres = core::centres();
    let models: Vec<core::ChannelModel> = (0..3)
        .map(|c| {
            let noise: Vec<f64> = so[c].noise.iter().map(|n| n / 2.0).collect();
            core::ChannelModel::new_with_gather(
                &centres,
                &so[c].signal,
                noise,
                cutoffs[c],
                blend[c].clone(),
                None,
            )
        })
        .collect::<Option<_>>()?;
    let g = &models[1];
    let s = core::choose_sigma(g, 128, BUDGET, MAX_GAIN);
    Some(Design {
        sigma: s.sigma,
        rise: s.rise,
        within: s.within,
        gain: [0.2, 0.3, 0.4].map(|f| core::gain_at(g, f, 0.0, s.sigma, MAX_GAIN)),
        mtf: [0.2, 0.3].map(|f| core::system_mtf(g, f, 0.0)),
        alpha: g.alpha,
    })
}

fn at(v: &[f64], f: f64) -> f64 {
    v[((f / core::BIN_WIDTH) as usize).min(v.len() - 1)]
}

fn row(
    tag: &str,
    n: usize,
    mass: f64,
    spread: f64,
    m: &Measured,
    d: Option<&Design>,
) -> serde_json::Value {
    serde_json::json!({
        "tag": tag, "tiles": n, "mass": mass, "spread_frames": spread,
        "source": m.source, "cutoff_g": m.cutoffs.map(|c| c[1]),
        "joint_g": m.joint.0, "joint_rms": m.joint.1, "own_fit": m.own_fit,
        "blend_g": [at(&m.blend[1], 0.2), at(&m.blend[1], 0.3), at(&m.blend[1], 0.4)],
        "blend_r02": at(&m.blend[0], 0.2), "blend_b02": at(&m.blend[2], 0.2),
        "sigma": d.map(|d| d.sigma), "rise": d.map(|d| d.rise), "within": d.map(|d| d.within),
        "gain_g": d.map(|d| d.gain), "mtf_g": d.map(|d| d.mtf), "alpha_g": d.map(|d| d.alpha),
    })
}

fn summary(tiles: &[&TileRec]) -> (f64, f64) {
    let mass = tiles.iter().map(|t| t.share).sum();
    let mut s: Vec<f64> = tiles
        .iter()
        .map(|t| t.spread)
        .filter(|v| v.is_finite())
        .collect();
    s.sort_by(f64::total_cmp);
    (mass, s.get(s.len() / 2).copied().unwrap_or(f64::NAN))
}

/// splitmix64.
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ (z >> 31)
    }
    fn subset(&mut self, n: usize, k: usize) -> Vec<usize> {
        let mut idx: Vec<usize> = (0..n).collect();
        for i in 0..k {
            let j = i + (self.next() % (n - i) as u64) as usize;
            idx.swap(i, j);
        }
        idx.truncate(k);
        idx.sort_unstable();
        idx
    }
}

fn opt(args: &[String], name: &str) -> Option<String> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1).cloned())
}

fn full_design(m: &Measured) -> Option<Design> {
    m.cutoffs.and_then(|c| design(c, &m.blend, &m.so))
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let given: Option<f64> = opt(&args, "--cutoff").map(|v| v.parse().unwrap());
    let mode = args[0].as_str();
    match mode {
        "own" => {
            let p = load(&args[1]);
            let all: Vec<&TileRec> = p.tiles.iter().collect();
            let m = measure(&all, given);
            let d = full_design(&m);
            let (mass, spread) = summary(&all);
            println!("{}", row("own", all.len(), mass, spread, &m, d.as_ref()));
            if let Some(r) = &p.result {
                println!(
                    "{}",
                    serde_json::json!({"tag": "engine", "cutoffs": r["cutoffs"], "sigma": r["sigma"], "rise": r["rise"], "joint": r["joint"], "blend_g02": r["blend"][1][20]})
                );
            }
        }
        "thin" | "split" => {
            let p = load(&args[1]);
            let sizes: Vec<usize> = args[2].split(',').map(|s| s.parse().unwrap()).collect();
            let draws: usize = args[3].parse().unwrap();
            let mut rng = Rng(args[4].parse().unwrap());
            let all: Vec<&TileRec> = p.tiles.iter().collect();
            let full = measure(&all, given);
            let fd = full_design(&full);
            let (mass, spread) = summary(&all);
            println!(
                "{}",
                row("full", all.len(), mass, spread, &full, fd.as_ref())
            );
            for &k in &sizes {
                if k > all.len() {
                    continue;
                }
                for _ in 0..draws {
                    let pick = rng.subset(all.len(), k);
                    let sub: Vec<&TileRec> = pick.iter().map(|&i| all[i]).collect();
                    let m = measure(&sub, given);
                    let d = full_design(&m);
                    let (mass, spread) = summary(&sub);
                    let mut r = row("draw", k, mass, spread, &m, d.as_ref());
                    if mode == "split"
                        && let (Some(fc), Some(sc)) = (full.cutoffs, m.cutoffs)
                    {
                        // One measured quantity from the subset, the rest
                        // from the full set.
                        let only_cut = design(sc, &full.blend, &full.so);
                        let only_blend = design(fc, &m.blend, &full.so);
                        let only_spectra = design(fc, &full.blend, &m.so);
                        r["only_cutoff_sigma"] = only_cut.as_ref().map(|d| d.sigma).into();
                        r["only_blend_sigma"] = only_blend.as_ref().map(|d| d.sigma).into();
                        r["only_spectra_sigma"] = only_spectra.as_ref().map(|d| d.sigma).into();
                        r["only_cutoff_gain"] = only_cut.map(|d| d.gain[1]).into();
                        r["only_blend_gain"] = only_blend.map(|d| d.gain[1]).into();
                        r["only_spectra_gain"] = only_spectra.map(|d| d.gain[1]).into();
                    }
                    println!("{r}");
                }
            }
        }
        "swap" => {
            let a = load(&args[1]);
            let b = load(&args[2]);
            let ta: Vec<&TileRec> = a.tiles.iter().collect();
            let tb: Vec<&TileRec> = b.tiles.iter().collect();
            let ma = measure(&ta, given);
            let mb = measure(&tb, given);
            for (name, m, t) in [("A", &ma, &ta), ("B", &mb, &tb)] {
                let (mass, spread) = summary(t);
                println!(
                    "{}",
                    row(name, t.len(), mass, spread, m, full_design(m).as_ref())
                );
            }
            let (Some(ca), Some(cb)) = (ma.cutoffs, mb.cutoffs) else {
                println!(
                    "{}",
                    serde_json::json!({"tag": "swap", "error": "a cutoff is unmeasurable; pass --cutoff"})
                );
                return;
            };
            // Each combination: cutoff, blend, spectra from A (0) or B (1).
            for code in 0..8u8 {
                let c = if code & 4 == 0 { ca } else { cb };
                let bl = if code & 2 == 0 { &ma.blend } else { &mb.blend };
                let so = if code & 1 == 0 { &ma.so } else { &mb.so };
                let d = design(c, bl, so);
                let name = format!(
                    "cut{} blend{} spectra{}",
                    if code & 4 == 0 { 'A' } else { 'B' },
                    if code & 2 == 0 { 'A' } else { 'B' },
                    if code & 1 == 0 { 'A' } else { 'B' }
                );
                println!(
                    "{}",
                    serde_json::json!({"tag": "swap", "combo": name, "sigma": d.as_ref().map(|d| d.sigma), "rise": d.as_ref().map(|d| d.rise), "gain_g": d.as_ref().map(|d| d.gain)})
                );
            }
        }
        "gear" => {
            let p = load(&args[1]);
            let all: Vec<&TileRec> = p.tiles.iter().collect();
            let m = measure(&all, given);
            let g = given.expect("--cutoff");
            let bl = opt(&args, "--blend").expect("--blend");
            let parts: Vec<f64> = bl.split(',').map(|s| s.parse().unwrap()).collect();
            let blend: [Vec<f64>; 3] = std::array::from_fn(|c| vec![parts[c]; core::BINS]);
            let d = design(from_green(g), &blend, &m.so);
            let (mass, spread) = summary(&all);
            println!("{}", row("gear", all.len(), mass, spread, &m, d.as_ref()));
        }
        // Round 3: the stack's own tiles resampled with replacement, `draws`
        // times; each draw's green own fit and joint fit (an evidence measure
        // the stack can compute alone).
        "boot" => {
            let p = load(&args[1]);
            let draws: usize = args[2].parse().unwrap();
            let mut rng = Rng(args[3].parse().unwrap());
            let all: Vec<&TileRec> = p.tiles.iter().collect();
            let n = all.len();
            for _ in 0..draws {
                let sub: Vec<&TileRec> = (0..n)
                    .map(|_| all[(rng.next() % n as u64) as usize])
                    .collect();
                let m = measure(&sub, given);
                println!(
                    "{}",
                    serde_json::json!({"tag": "boot", "tiles": n, "joint_g": m.joint.0,
                        "joint_rms": m.joint.1, "own_g": m.own_fit[1]})
                );
            }
        }
        other => panic!("unknown mode {other}"),
    }
}
