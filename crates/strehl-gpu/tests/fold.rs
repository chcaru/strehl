//! The GPU fold against the CPU fold, bit for bit. Needs a Vulkan GPU with f64,
//! so it is ignored by default: `cargo test -p strehl-gpu -- --ignored`.
use strehl_core::evidence_slots::{ContrastFloor, NODES_PER_OCTAVE, SLOTS, node_under};
use strehl_core::pyramid::{
    BandMerge, FrameWorkspace, MergeConfig, OneExposure, OneExposureForm, RelativeEvidence,
    Workspace, level_sizes,
};
use strehl_gpu::GpuFold;

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> f32 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 40) as f32 / (1u64 << 24) as f32
    }
}

/// How a merge lifts its site planes, for a test's arms.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Lift {
    Off,
    On,
    /// The differences not split into sizes (`STREHL_SITE_LIFT_DETAIL=whole`).
    Whole,
}

trait Lifted {
    fn lifted(self, lift: Lift) -> Self;
}

impl Lifted for BandMerge {
    fn lifted(self, lift: Lift) -> Self {
        match lift {
            Lift::Off => self.with_site_lift(false),
            Lift::On => self.with_site_lift(true),
            Lift::Whole => self.with_site_lift(true).with_site_detail_whole(true),
        }
    }
}

/// `planes` integer-valued planes, as `(u16 - black).max(0)` gives: a scene
/// whose sharp region moves with `f`, plus noise, clipped at zero like real data.
fn frame_of(planes: usize, w: usize, h: usize, f: usize, rng: &mut Rng) -> Vec<Vec<f32>> {
    // The left third is flat ground: weights there sit at the exp(-80) clamp,
    // so the soft-power numerator is subnormal -- the case a flushing device
    // gets wrong.
    (0..planes)
        .map(|c| {
            (0..w * h)
                .map(|i| {
                    let (x, y) = ((i % w) as f32, (i / w) as f32);
                    let sharp = if (x as usize * 6 / w + f).is_multiple_of(6) {
                        1.0
                    } else {
                        0.15
                    };
                    let flat = x < w as f32 / 3.0;
                    let detail = if flat { 0.0 } else { 1.0 }
                        * 900.0
                        * sharp
                        * ((x * 0.71 + c as f32).sin() * (y * 0.43).cos());
                    let base = 300.0 + 40.0 * c as f32 + 200.0 * (x / w as f32);
                    let noise = (rng.next() - 0.5) * if flat { 60.0 } else { 30.0 };
                    (base + detail + noise).round().max(0.0)
                })
                .collect()
        })
        .collect()
}

fn frame(w: usize, h: usize, f: usize, rng: &mut Rng) -> Vec<Vec<f32>> {
    frame_of(4, w, h, f, rng)
}

fn bits(v: &[Vec<f32>]) -> Vec<Vec<u32>> {
    v.iter()
        .map(|l| l.iter().map(|x| x.to_bits()).collect())
        .collect()
}

fn snapshot(m: &mut BandMerge) -> Vec<Vec<Vec<u32>>> {
    let t = m.totals_mut();
    vec![
        bits(t.num),
        bits(t.usum),
        bits(t.den),
        bits(t.zmax),
        bits(t.zsum),
        bits(t.lsum),
        bits(t.esum),
        bits(t.lo),
        bits(t.hi),
    ]
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_gpu_fold_is_bit_identical_to_the_cpu_fold() {
    for (w, h, bands, frames) in [(193usize, 131usize, 5usize, 5usize), (640, 427, 7, 6)] {
        let cfg = MergeConfig {
            bands,
            ..Default::default()
        };
        let sizes = level_sizes(w, h, cfg.bands);
        let mut rng = Rng(0x9E37_79B9_7F4A_7C15 ^ w as u64);
        let data: Vec<Vec<Vec<f32>>> = (0..2 * frames).map(|f| frame(w, h, f, &mut rng)).collect();
        let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];

        let mut cpu = BandMerge::new(w, h, 4, cfg);
        let mut gpu_merge = BandMerge::new(w, h, 4, cfg);
        let mut gpu = GpuFold::new(&gpu_merge).expect("GPU fold");
        let mut fws = FrameWorkspace::new(&sizes, 4);
        for chunk in 0..2 {
            if chunk > 0 {
                cpu.reset_for_reuse();
                gpu_merge.reset_for_reuse();
            }
            for planes in &data[chunk * frames..(chunk + 1) * frames] {
                let luma: Vec<f32> = planes[1]
                    .iter()
                    .zip(&planes[2])
                    .map(|(a, b)| 0.5 * (a + b))
                    .collect();
                let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
                let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
                fws.next_frame();
                cpu.add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
                gpu.add_frame(&mut gpu_merge, &refs, &var, Some(&beta));
            }
            gpu.finish_chunk(&mut gpu_merge)
                .expect("read the chunk back");
            assert_eq!(cpu.frames(), gpu_merge.frames());
            let (a, b) = (snapshot(&mut cpu), snapshot(&mut gpu_merge));
            let names = [
                "num", "usum", "den", "zmax", "zsum", "lsum", "esum", "lo", "hi",
            ];
            for ((x, y), name) in a.iter().zip(&b).zip(names) {
                for (k, (lx, ly)) in x.iter().zip(y).enumerate() {
                    let diff = lx.iter().zip(ly).filter(|(p, q)| p != q).count();
                    assert_eq!(
                        diff,
                        0,
                        "{w}x{h} chunk {chunk}: {name}[{k}] differs at {diff} of {}",
                        lx.len()
                    );
                }
            }
            let mut ws = Workspace::new(&sizes);
            let (oa, ob) = (cpu.finish(&mut ws), gpu_merge.finish(&mut ws));
            assert_eq!(
                bits(&oa),
                bits(&ob),
                "{w}x{h} chunk {chunk}: collapsed output differs"
            );
        }
    }
}

/// Three chunks absorbed on the host straight from the device
/// (`absorb_chunk`), counted by a merge whose totals were released, against
/// the CPU's chunk-by-chunk `absorb`: every total, the frame count and the
/// collapsed output identical.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn absorbing_device_chunks_is_the_cpu_absorb() {
    let (w, h, frames) = (640usize, 427usize, 4usize);
    let cfg = MergeConfig {
        bands: 7,
        ..Default::default()
    };
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x0DDB_1A5E_5BAD_5EED);
    let data: Vec<Vec<Vec<f32>>> = (0..3 * frames).map(|f| frame(w, h, f, &mut rng)).collect();
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];

    let mut chunk = BandMerge::new(w, h, 4, cfg);
    let mut fws = FrameWorkspace::new(&sizes, 4);
    let mut cpu: Option<BandMerge> = None;
    let mut counter = BandMerge::new(w, h, 4, cfg);
    let mut gpu = GpuFold::new(&counter).expect("GPU fold");
    counter.release_external_totals();
    let mut device: Option<BandMerge> = None;
    for c in 0..3 {
        if c > 0 {
            chunk.reset_for_reuse();
            counter.reset_for_reuse();
        }
        for planes in &data[c * frames..(c + 1) * frames] {
            let luma: Vec<f32> = planes[1]
                .iter()
                .zip(&planes[2])
                .map(|(a, b)| 0.5 * (a + b))
                .collect();
            let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
            let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
            fws.next_frame();
            chunk.add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
            gpu.add_frame(&mut counter, &refs, &var, Some(&beta));
        }
        match cpu.as_mut() {
            None => cpu = Some(chunk.clone()),
            Some(total) => total.absorb(&chunk),
        }
        match device.as_mut() {
            None => {
                let mut total = BandMerge::new(w, h, 4, cfg);
                gpu.finish_chunk(&mut total).expect("read the chunk back");
                total.absorb_external_remainder(&counter, &gpu.null_levels(), true);
                device = Some(total);
            }
            Some(total) => {
                gpu.absorb_chunk(total).expect("read the chunk back");
                total.absorb_external_remainder(&counter, &gpu.null_levels(), false);
            }
        }
    }
    let (mut cpu, mut device) = (cpu.unwrap(), device.unwrap());
    assert_eq!(cpu.frames(), device.frames());
    let names = [
        "num", "usum", "den", "zmax", "zsum", "lsum", "esum", "lo", "hi",
    ];
    for ((x, y), name) in snapshot(&mut cpu)
        .iter()
        .zip(&snapshot(&mut device))
        .zip(names)
    {
        assert!(x == y, "{name} differs after absorbing three chunks");
    }
    let mut ws = Workspace::new(&sizes);
    assert_eq!(
        bits(&cpu.finish(&mut ws)),
        bits(&device.finish(&mut ws)),
        "collapsed output differs"
    );
}

const NAMES: [&str; 9] = [
    "num", "usum", "den", "zmax", "zsum", "lsum", "esum", "lo", "hi",
];

fn assert_same(a: &mut BandMerge, b: &mut BandMerge, what: &str) {
    assert_eq!(a.frames(), b.frames(), "{what}: frame counts");
    for ((x, y), name) in snapshot(a).iter().zip(&snapshot(b)).zip(NAMES) {
        for (k, (lx, ly)) in x.iter().zip(y).enumerate() {
            let diff = lx.iter().zip(ly).filter(|(p, q)| p != q).count();
            assert_eq!(
                diff,
                0,
                "{what}: {name}[{k}] differs at {diff} of {}",
                lx.len()
            );
        }
    }
}

/// Colour carry folds twelve planes: `accum` then runs three dispatches per
/// level, the first adding the shared weight to `den`. Every total and the
/// collapsed planes must equal the CPU's, with the site lift off and on; and
/// four planes with the green-pair lift on (the kernels' pair mode).
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn twelve_planes_fold_bit_identically() {
    for (planes, lift) in [
        (12, Lift::Off),
        (12, Lift::On),
        (12, Lift::Whole),
        (4, Lift::On),
    ] {
        twelve_planes(planes, None, lift);
        // About half the totals per bank: both of `fold.wgsl`'s accumulator
        // bindings in use, as at 61 MP (four planes' totals, 1.74 M values
        // here, split at 1.2 M).
        let limit = if planes == 12 { 2_500_000 } else { 1_200_000 };
        twelve_planes(planes, Some(limit), lift);
    }
}

fn twelve_planes(planes: usize, bank_limit: Option<u64>, lift: Lift) {
    let (w, h, frames) = (321usize, 214usize, 5usize);
    let cfg = MergeConfig {
        bands: 6,
        ..Default::default()
    };
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x5EED_0012_F00D_CAFE);
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];
    let mut cpu = BandMerge::new(w, h, planes, cfg).lifted(lift);
    let mut gpu_merge = BandMerge::new(w, h, planes, cfg).lifted(lift);
    let mut gpu = match bank_limit {
        None => GpuFold::new(&gpu_merge),
        Some(n) => GpuFold::with_bank_limit(&gpu_merge, n),
    }
    .expect("GPU fold");
    assert_eq!(
        gpu.accumulator_bank_count(),
        1 + usize::from(bank_limit.is_some())
    );
    let mut fws = FrameWorkspace::new(&sizes, planes);
    for f in 0..frames {
        let data = frame_of(planes, w, h, f, &mut rng);
        let luma: Vec<f32> = data[1]
            .iter()
            .zip(&data[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
        let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
        fws.next_frame();
        cpu.add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
        gpu.add_frame(&mut gpu_merge, &refs, &var, Some(&beta));
    }
    gpu.finish_chunk(&mut gpu_merge)
        .expect("read the chunk back");
    assert_same(
        &mut cpu,
        &mut gpu_merge,
        &format!("{planes} planes, lift {lift:?}"),
    );
    let mut ws = Workspace::new(&sizes);
    assert_eq!(
        bits(&cpu.finish(&mut ws)),
        bits(&gpu_merge.finish(&mut ws)),
        "{planes} planes, lift {lift:?}: collapsed output differs"
    );
}

/// The rule of one exposure (`STREHL_PYRAMID_ONE_EXPOSURE`), `on` and `untied`: every
/// total and the collapsed planes are the CPU's. In a patch of each frame a shorter
/// exposure's noise stands, and the coarse detail is strong enough that planes tie at
/// the weights' ceiling under `on`: so each form gives another picture than the one
/// before it, or the test would not reach the rule or its room.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn one_exposure_folds_bit_identically() {
    for (planes, lift) in [(12, true), (12, false), (4, true)] {
        let forms = [
            None,
            Some(OneExposureForm::On),
            Some(OneExposureForm::Untied),
        ];
        let [off, on, untied] = forms.map(|form| one_exposure(planes, lift, form));
        assert!(off != on, "{planes} planes: the rule changed nothing");
        assert!(on != untied, "{planes} planes: no planes tied");
    }
}

fn one_exposure(planes: usize, lift: bool, form: Option<OneExposureForm>) -> Vec<Vec<u32>> {
    let what = format!("{planes} planes, lift {lift}, {form:?}");
    let (w, h, frames) = (321usize, 214usize, 5usize);
    let (dark, gain) = (7.0f32, 0.3f32);
    let cfg = MergeConfig {
        bands: 6,
        one_exposure: form.map(|form| OneExposure { dark, gain, form }),
        ..Default::default()
    };
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x0E0E_0024_F00D_CAFE);
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];
    let mut cpu = BandMerge::new(w, h, planes, cfg).with_site_lift(lift);
    let mut device = BandMerge::new(w, h, planes, cfg).with_site_lift(lift);
    let mut gpu = GpuFold::new(&device).expect("GPU fold");
    let mut fws = FrameWorkspace::new(&sizes, planes);
    for f in 0..frames {
        let mut data = frame_of(planes, w, h, f, &mut rng);
        // Coarse detail of thousands of DN in the right half, half as strong or less
        // in the later frames.
        let strong = 14_000.0 / (1.0 + f as f32);
        for v in &mut data {
            for (i, v) in v.iter_mut().enumerate() {
                let (x, y) = ((i % w) as f32, (i / w) as f32);
                if x > w as f32 / 2.0 {
                    *v += (strong * (1.0 + (x * 0.31).sin() * (y * 0.27).cos())).round();
                }
            }
        }
        let luma: Vec<f32> = data[1]
            .iter()
            .zip(&data[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        let var: Vec<f32> = luma
            .iter()
            .enumerate()
            .map(|(i, l)| {
                let (x, y) = (i % w, i / w);
                let short = x > 200 && x < 260 && y > 40 + 10 * f && y < 120 + 10 * f;
                (gain * l.max(0.0) + dark) * if short { 40.0 } else { 1.0 }
            })
            .collect();
        let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
        fws.next_frame();
        cpu.add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
        gpu.add_frame(&mut device, &refs, &var, Some(&beta));
    }
    gpu.finish_chunk(&mut device).expect("read the chunk back");
    assert_same(&mut cpu, &mut device, &what);
    let mut ws = Workspace::new(&sizes);
    let out = bits(&cpu.finish(&mut ws));
    assert_eq!(
        out,
        bits(&device.finish(&mut ws)),
        "{what}: collapsed output differs"
    );
    out
}

/// Two half-stacks (`STREHL_OPTICAL_RESTORE`): frames alternate between two
/// device accumulators, counted by two merges whose totals were released,
/// against two CPU merges folding the same frames. Each half, read back
/// after both were folded, equals its CPU merge; then a second chunk on the
/// same accumulators (lazily reset) does too.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn two_accumulators_fold_two_half_stacks() {
    for (planes, lift) in [
        (12, Lift::Off),
        (12, Lift::On),
        (12, Lift::Whole),
        (4, Lift::On),
    ] {
        two_half_stacks(planes, lift);
    }
}

fn two_half_stacks(planes: usize, lift: Lift) {
    let (w, h, frames) = (257usize, 190usize, 7usize);
    let cfg = MergeConfig {
        bands: 6,
        ..Default::default()
    };
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x0BAD_C0DE_1234_5678);
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];
    let new = || BandMerge::new(w, h, planes, cfg).lifted(lift);
    let mut cpu = [new(), new()];
    let mut counter = [new(), new()];
    let limit = 2_000_000 * planes as u64 / 12;
    let mut gpu = GpuFold::with_bank_limit(&counter[0], limit).expect("GPU fold");
    gpu.add_second_accumulator().expect("second accumulator");
    assert_eq!(gpu.accumulator_bank_count(), 2);
    assert_eq!(gpu.accumulators(), 2);
    for c in &mut counter {
        c.release_external_totals();
    }
    let mut fws = FrameWorkspace::new(&sizes, planes);
    for chunk in 0..2 {
        if chunk > 0 {
            for m in cpu.iter_mut().chain(counter.iter_mut()) {
                m.reset_for_reuse();
            }
        }
        for f in 0..frames {
            let data = frame_of(planes, w, h, 10 * chunk + f, &mut rng);
            let luma: Vec<f32> = data[1]
                .iter()
                .zip(&data[2])
                .map(|(a, b)| 0.5 * (a + b))
                .collect();
            let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
            let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
            let half = f % 2;
            fws.next_frame();
            cpu[half].add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
            gpu.select_accumulator(half);
            gpu.add_frame(&mut counter[half], &refs, &var, Some(&beta));
        }
        for half in 0..2 {
            let mut total = new();
            gpu.select_accumulator(half);
            gpu.finish_chunk(&mut total).expect("read the chunk back");
            total.absorb_external_remainder(&counter[half], &gpu.null_levels(), true);
            assert_same(
                &mut cpu[half],
                &mut total,
                &format!("{planes} planes, lift {lift:?}, chunk {chunk} half {half}"),
            );
            let mut ws = Workspace::new(&sizes);
            assert_eq!(
                bits(&cpu[half].clone().finish(&mut ws)),
                bits(&total.finish(&mut ws)),
                "{planes} planes, lift {lift:?}, chunk {chunk} half {half}: collapsed output differs"
            );
        }
    }
}

/// Round-3 plan R2: the finish on the device. Two half-stacks folded on the
/// device and read back only partly (`finish_chunk_partial` into
/// `new_device_finish` merges) finish on the device (`finish_planes`) to the
/// CPU merges' `finish_with_report` planes, bit for bit, with the same
/// ensemble report and averaged fractions; then the halves absorbed on the
/// device (`absorb_second_accumulator`) and on the host
/// (`absorb_device_finish`) finish to the CPU's `absorb` then `finish`, and
/// the green view's totals equal the CPU's. With the site lift off and on,
/// the hull on and off; and four planes with the green-pair lift on.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_device_finish_is_finish_with_report() {
    for (planes, lift) in [
        (12, Lift::Off),
        (12, Lift::On),
        (12, Lift::Whole),
        (4, Lift::On),
    ] {
        for hull in [true, false] {
            device_finish(planes, lift, hull);
        }
    }
}

fn device_finish(planes: usize, lift: Lift, hull: bool) {
    let (w, h, frames) = (257usize, 190usize, 7usize);
    let defaults = MergeConfig::default();
    let cfg = MergeConfig {
        bands: 6,
        hull: if hull {
            defaults.hull
        } else {
            strehl_core::pyramid::Hull::Unclamped
        },
        ..defaults
    };
    let what = format!("{planes} planes, lift {lift:?}, hull {hull}");
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x5EED_F1A1_2026_1119);
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];
    let new = || BandMerge::new(w, h, planes, cfg).lifted(lift);
    let mut cpu = [new(), new()];
    let mut counter = [new(), new()];
    let mut gpu = GpuFold::with_bank_limit(&counter[0], 2_000_000).expect("GPU fold");
    gpu.add_second_accumulator().expect("second accumulator");
    for c in &mut counter {
        c.release_external_totals();
    }
    let mut fws = FrameWorkspace::new(&sizes, planes);
    for f in 0..frames {
        let data = frame_of(planes, w, h, f, &mut rng);
        let luma: Vec<f32> = data[1]
            .iter()
            .zip(&data[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        let var: Vec<f32> = luma.iter().map(|l| 0.3 * l.max(0.0) + 7.0).collect();
        let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
        let half = f % 2;
        fws.next_frame();
        cpu[half].add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
        gpu.select_accumulator(half);
        gpu.add_frame(&mut counter[half], &refs, &var, Some(&beta));
    }
    let mut partial: Vec<BandMerge> = Vec::new();
    let mut ws = Workspace::new(&sizes);
    for half in 0..2 {
        let mut m = BandMerge::new_device_finish(w, h, planes, cfg, true).lifted(lift);
        gpu.select_accumulator(half);
        gpu.finish_chunk_partial(&mut m)
            .expect("read the chunk back");
        m.absorb_external_remainder(&counter[half], &gpu.null_levels(), true);
        // The green view's totals read back are the CPU merge's.
        let view = m.green_view_planes();
        let want = match (planes, lift) {
            (_, Lift::Off) => 1..3,
            (4, _) => 1..2,
            _ => 4..5,
        };
        assert_eq!(view, want);
        {
            let (cpu_t, dev_t) = (cpu[half].totals_mut(), m.totals_mut());
            for k in 0..sizes.len() {
                for c in view.clone() {
                    let i = k * planes + c;
                    assert!(
                        bits(&cpu_t.num[i..i + 1]) == bits(&dev_t.num[i..i + 1])
                            && bits(&cpu_t.usum[i..i + 1]) == bits(&dev_t.usum[i..i + 1]),
                        "{what}, half {half}: green view total {i} differs"
                    );
                }
            }
        }
        let plan = m.finish_plan();
        let device = gpu.finish_planes(&plan).expect("device finish");
        let (host, report) = cpu[half].clone().finish_with_report(&mut ws);
        assert_eq!(
            bits(&host),
            bits(&device),
            "{what}, half {half}: finished planes differ"
        );
        assert_eq!(
            report, plan.report,
            "{what}, half {half}: ensemble report differs"
        );
        assert_eq!(
            cpu[half].averaged_fraction(),
            m.averaged_fraction(),
            "{what}, half {half}: averaged fraction differs"
        );
        partial.push(m);
    }
    let odd = partial.pop().expect("odd half");
    let mut even = partial.pop().expect("even half");
    gpu.absorb_second_accumulator().expect("device absorb");
    even.absorb_device_finish(&odd);
    let [mut a, b] = cpu;
    a.absorb(&b);
    let plan = even.finish_plan();
    let device = gpu
        .finish_planes(&plan)
        .expect("device finish of the whole");
    let (host, report) = a.clone().finish_with_report(&mut ws);
    assert_eq!(
        bits(&host),
        bits(&device),
        "absorbed: finished planes differ"
    );
    assert_eq!(report, plan.report, "absorbed: ensemble report differs");
    assert_eq!(a.averaged_fraction(), even.averaged_fraction());
    assert_eq!(a.frames(), even.frames());
}

/// Frames whose fine detail grows, so that the greatest evidence passes several
/// nodes after sums stand in them, and one last frame without any. A third of
/// the picture is flat: there the rule has not come in, and between the two it
/// is on its ramp.
fn growing_frame(
    planes: usize,
    w: usize,
    h: usize,
    f: usize,
    half: usize,
    rng: &mut Rng,
) -> Vec<Vec<f32>> {
    let height = [2.0f32, 40.0, 7.0, 90.0, 300.0, 20.0, 1500.0, 700.0, 0.0][f % 9];
    // Each half-stack is the stronger one in its own half of the picture.
    let weak = |y: usize| if (y < h / 2) == (half == 0) { 1.0 } else { 0.1 };
    (0..planes)
        .map(|c| {
            (0..w * h)
                .map(|i| {
                    let (x, y) = ((i % w) as f32, (i / w) as f32);
                    let into = (x / w as f32 - 0.3).max(0.0);
                    let fine = (x * 2.1 + c as f32).sin() * (y * 1.7).cos();
                    let coarse = ((x + 9.0 * f as f32) * 0.11).sin() * (y * 0.13).cos();
                    let noise = (rng.next() - 0.5) * 30.0 * (0.3 + into);
                    let v = 900.0 + 120.0 * coarse + weak(i / w) * height * into * fine + noise;
                    v.round().max(0.0)
                })
                .collect()
        })
        .collect()
}

fn kept_bits(m: &BandMerge) -> Vec<Vec<Vec<u32>>> {
    m.relative_evidence_kept()
        .iter()
        .map(|l| {
            l.iter()
                .map(|v| v.iter().map(|x| x.to_bits()).collect())
                .collect()
        })
        .collect()
}

/// The rule of relative evidence (`strehl_core::evidence_slots`): two half-stacks
/// folded on the device and on the CPU. Every slot and every greatest evidence
/// read back, for a first chunk and a second one joined to it; each half
/// finished under one greatest evidence; the two joined; all bit for bit.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn relative_evidence_folds_and_finishes_bit_identically() {
    for (planes, lift) in [
        (12, Lift::On),
        (12, Lift::Off),
        (12, Lift::Whole),
        (4, Lift::On),
    ] {
        for coarsest in [6, 2, 3] {
            relative_evidence(planes, lift, 2..=coarsest, true, None);
        }
        relative_evidence(planes, lift, 1..=6, true, None);
    }
    // Joined without the halves' own finishes, so not shared before: only then
    // does the join have to move the second half's nodes into its tail.
    relative_evidence(12, Lift::On, 2..=6, false, None);
    relative_evidence(12, Lift::On, 1..=6, false, None);
}

/// The same with a contrast floor. The growing frames are faint, up to about a
/// hundredth of their light, so the floor lies under that; the product's own
/// numbers are the self-test's.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn relative_evidence_with_a_contrast_floor_is_bit_identical() {
    let floor = Some(ContrastFloor::new(0.002, 0.006));
    for (planes, lift, levels) in [
        (12, Lift::On, 2..=6),
        (12, Lift::Off, 2..=3),
        (4, Lift::On, 2..=2),
        (12, Lift::On, 1..=6),
        (12, Lift::Whole, 2..=6),
        (12, Lift::Off, 1..=1),
        (4, Lift::On, 1..=6),
    ] {
        relative_evidence(planes, lift, levels, true, floor);
    }
    let floor = Some(ContrastFloor::new(0.001, 0.02));
    relative_evidence(12, Lift::On, 2..=6, false, floor);
    relative_evidence(12, Lift::On, 1..=6, false, floor);
}

fn relative_evidence(
    planes: usize,
    lift: Lift,
    levels: std::ops::RangeInclusive<usize>,
    share: bool,
    contrast: Option<ContrastFloor>,
) {
    let (w, h, frames) = (321usize, 214usize, 18usize);
    let what =
        format!("{planes} planes, lift {lift:?}, levels {levels:?}, share {share}, {contrast:?}");
    let cfg = MergeConfig {
        bands: 6,
        relative_evidence: Some(RelativeEvidence {
            finest: *levels.start(),
            // The base, of 6 bands, is the base however it is asked for.
            coarsest: Some(*levels.end()).filter(|k| *k < 6),
            contrast,
            ..RelativeEvidence::reviewed()
        }),
        ..Default::default()
    };
    let sizes = level_sizes(w, h, cfg.bands);
    let mut rng = Rng(0x5EED_2026_1222_0C0A);
    let beta: Vec<f32> = vec![0.41, 0.093, 0.021, 0.006];
    let new = || BandMerge::new(w, h, planes, cfg).lifted(lift);
    let mut cpu = [new(), new()];
    let mut counter = [new(), new()];
    let mut gpu = GpuFold::new(&counter[0]).expect("GPU fold");
    let one = gpu.device_bytes();
    gpu.add_second_accumulator().expect("second accumulator");
    let without = MergeConfig {
        relative_evidence: None,
        ..cfg
    };
    let plain = GpuFold::new(&BandMerge::new(w, h, planes, without)).expect("GPU fold");
    let floats = 4 * counter[0].relative_evidence_floats() as u64;
    let levels = counter[0].relative_evidence_levels();
    let chain: u64 = (levels.start..levels.start + 2)
        .filter_map(|k| sizes.get(k))
        .map(|s| 4 * s.pixels() as u64)
        .sum();
    // The floor keeps the plane's light of each level the rule acts on.
    let light: u64 = levels.map(|k| 4 * sizes[k].pixels() as u64).sum();
    let light = if contrast.is_some() { light } else { 0 };
    assert_eq!(one, plain.device_bytes() + floats + chain + light, "{what}");
    assert_eq!(
        one,
        GpuFold::estimate_bytes(&new(), None).unwrap(),
        "{what}"
    );
    // Both half-stacks, the slots of each among them.
    let both = GpuFold::estimate_bytes_of(&new(), None, 2).unwrap();
    assert_eq!(gpu.device_bytes(), both, "{what}");
    drop(plain);
    for c in &mut counter {
        c.release_external_totals();
    }
    let mut fws = FrameWorkspace::new(&sizes, planes);
    let mut ws = Workspace::new(&sizes);
    let mut read: Vec<BandMerge> = Vec::new();
    // Two chunks: the second is folded after a lazy reset, then joined on the
    // host to the first (`absorb_chunk`); the CPU folds both in one merge each.
    let mut chunk_cpu = [new(), new()];
    for chunk in 0..2 {
        for m in chunk_cpu.iter_mut().chain(counter.iter_mut()) {
            m.reset_for_reuse();
        }
        for f in chunk * frames / 2..(chunk + 1) * frames / 2 {
            let data = growing_frame(planes, w, h, f / 2 + 4 * chunk, f % 2, &mut rng);
            let luma: Vec<f32> = data[1]
                .iter()
                .zip(&data[2])
                .map(|(a, b)| 0.5 * (a + b))
                .collect();
            let var: Vec<f32> = luma.iter().map(|l| 0.05 * l.max(0.0) + 7.0).collect();
            let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
            let half = f % 2;
            fws.next_frame();
            chunk_cpu[half].add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
            gpu.select_accumulator(half);
            gpu.add_frame(&mut counter[half], &refs, &var, Some(&beta));
        }
        for half in 0..2 {
            gpu.select_accumulator(half);
            if chunk == 0 {
                cpu[half].absorb(&chunk_cpu[half]);
                let mut total = new();
                gpu.finish_chunk(&mut total).expect("read the chunk back");
                total.absorb_external_remainder(&counter[half], &gpu.null_levels(), true);
                // A copy, so the CPU's is the chunk's own.
                assert!(
                    kept_bits(&chunk_cpu[half]) == kept_bits(&total),
                    "{what}, half {half}: the slots differ"
                );
                read.push(total);
            } else {
                cpu[half].absorb(&chunk_cpu[half]);
                gpu.absorb_chunk(&mut read[half])
                    .expect("read the chunk back");
                read[half].absorb_external_remainder(&counter[half], &gpu.null_levels(), false);
            }
        }
    }
    for half in 0..2 {
        assert_same(
            &mut cpu[half],
            &mut read[half],
            &format!("{what}, half {half}"),
        );
        assert!(
            kept_bits(&cpu[half]) == kept_bits(&read[half]),
            "{what}, half {half}: the joined slots differ"
        );
        assert_eq!(
            bits(&cpu[half].finish(&mut ws)),
            bits(&read[half].finish(&mut ws)),
            "{what}, half {half}: finished on the host"
        );
    }
    // The input reaches what it is made for: places before, on and past the
    // ramp, and sums that were moved into the tail.
    let kept = chunk_cpu[1].relative_evidence_kept();
    let floor = cfg.gate;
    let mut ramp = [0usize; 3];
    let mut in_tail = 0usize;
    for [greatest, sums] in &kept {
        let each = sums.len() / greatest.len();
        for (j, g) in greatest.iter().enumerate() {
            let at = g / floor;
            ramp[if at <= 0.7 {
                0
            } else {
                1 + usize::from(at >= 1.4)
            }] += 1;
            let tail = j * each + (SLOTS - 1) * (1 + planes);
            in_tail += usize::from(sums[tail] > 0.0 && node_under(*g) > node_under(2.0));
        }
    }
    println!("{what}: under, on and past the ramp {ramp:?}; tail in use {in_tail}");
    assert!(
        ramp.iter().all(|n| *n > 20) && in_tail > 100,
        "{ramp:?} {in_tail}"
    );
    const { assert!(NODES_PER_OCTAVE == 2) };

    // The second chunk alone, still on the device, finished there.
    let mut cpu = chunk_cpu;
    let mut partial: Vec<BandMerge> = Vec::new();
    for (half, counter) in counter.iter().enumerate() {
        let mut m = BandMerge::new_device_finish(w, h, planes, cfg, true).lifted(lift);
        gpu.select_accumulator(half);
        gpu.finish_chunk_partial(&mut m)
            .expect("read the chunk back");
        m.absorb_external_remainder(counter, &gpu.null_levels(), true);
        partial.push(m);
    }
    let alone = bits(&cpu[0].finish(&mut ws));
    let finish = |gpu: &mut GpuFold, half: usize, m: &BandMerge| {
        gpu.select_accumulator(half);
        bits(&gpu.finish_planes(&m.finish_plan()).expect("device finish"))
    };
    assert_eq!(
        alone,
        finish(&mut gpu, 0, &partial[0]),
        "{what}: a half alone"
    );
    if share {
        let [a, b] = &mut cpu;
        a.share_relative_evidence(b);
        gpu.share_relative_evidence()
            .expect("one greatest evidence");
        for half in 0..2 {
            let host = bits(&cpu[half].finish(&mut ws));
            assert_eq!(
                host,
                finish(&mut gpu, half, &partial[half]),
                "{what}, half {half}: finished planes differ"
            );
            // Sharing is seen by this comparison, or it could not fail without it.
            assert!(
                half == 1 || host != alone,
                "{what}: sharing changed nothing"
            );
        }
    }
    let odd = partial.pop().expect("odd half");
    let mut even = partial.pop().expect("even half");
    gpu.absorb_second_accumulator().expect("device absorb");
    even.absorb_device_finish(&odd);
    let [mut a, b] = cpu;
    a.absorb(&b);
    let host = bits(&a.finish(&mut ws));
    assert_eq!(host, finish(&mut gpu, 0, &even), "{what}: the whole");
    let mut joined = new();
    gpu.select_accumulator(0);
    gpu.finish_chunk(&mut joined).expect("read the chunk back");
    assert!(
        kept_bits(&a) == kept_bits(&joined),
        "{what}: the whole's slots"
    );
    // And the rule is in the picture at all.
    let mut off = BandMerge::new(w, h, planes, without).lifted(lift);
    let (from, to) = (a.totals_mut(), off.totals_mut());
    for (d, s) in [
        (to.num, &*from.num),
        (to.usum, &*from.usum),
        (to.den, &*from.den),
        (to.zmax, &*from.zmax),
        (to.zsum, &*from.zsum),
        (to.lsum, &*from.lsum),
        (to.esum, &*from.esum),
        (to.lo, &*from.lo),
        (to.hi, &*from.hi),
    ] {
        d.clone_from_slice(s);
    }
    for _ in 0..a.frames() {
        off.note_external_frame();
    }
    assert_ne!(
        host,
        bits(&off.finish(&mut ws)),
        "{what}: the rule changed nothing"
    );
}
