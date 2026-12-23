import pathlib,re
r=pathlib.Path('C:/strehl-scratch/impl/qf-review-agenttools/src/crates')
f=r/'strehl-core/src/pyramid.rs'; s=f.read_text(encoding='utf-8')
s=s.replace('''        if next.width < MIN_LEVEL_EXTENT || next.height < MIN_LEVEL_EXTENT {
            break;''','''        if next.width < rv_min_extent() || next.height < rv_min_extent() {
            break;''')
i=s.index('/// Feather width at level `k`')
s=s[:i]+'''
/// RV_MIN_EXTENT: the smallest level side, 8 in the product.
pub fn rv_min_extent() -> usize {
    static F: std::sync::OnceLock<usize> = std::sync::OnceLock::new();
    *F.get_or_init(|| std::env::var("RV_MIN_EXTENT").map_or(MIN_LEVEL_EXTENT, |v| v.parse().unwrap()))
}
pub fn probe_feather(_k: usize) -> f32 { 0.0 }
/// One arm of the review probe: rule 0 none, 1 contrast floor, 2 dark planes, 3 leave a plane out.
#[derive(Clone, Copy, Default, Debug)]
pub struct RvArm { pub rule: u32, pub levels: (usize, usize), pub mode: u32, pub feather: f32, pub rect: [u32; 4], pub planes: (usize, usize), pub now: usize, pub value: f32 }
pub static RV: std::sync::Mutex<Option<RvArm>> = std::sync::Mutex::new(None);
impl RvArm {
    /// The ramp's width at level k in that level's px. Mode 0: `feather` level-0 px, inwards, 2 at least. Mode 1: `feather`
    /// px of every level, centred on the line.
    pub fn width(&self, k: usize) -> f32 {
        if self.feather <= 0.0 { 0.0 } else if self.mode == 0 { (self.feather / (1u32 << k) as f32).max(2.0) } else { self.feather }
    }
}
'''
f.write_text(s,encoding='utf-8',newline='\n')
f=r/'strehl-gpu/src/fold.wgsl'; s=f.read_text(encoding='utf-8')
i=s.index('// ---- PROBE: a region-scoped')
s=s[:i]+'''// ---- REVIEW PROBE (scratch only) ----
// a = (sq, vv, level width, ev), b = (weight, height, k, rule), c = (mode, 0, 0, 0), e = rect in level-0 px, f = (beta, gate, p, levels), g = (unit min, value, read2, ramp)
//HOOK-BEGIN
//HOOK-END
@compute @workgroup_size(256)
fn hook_level(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let i = gid(id, nwg);
    if (i >= p.a.z * p.b.y) { return; }
    let sc = 1.0 / f32(1u << p.b.z);
    let x = f32(i % p.a.z) + 0.5; let y = f32(i / p.a.z) + 0.5;
    let x0 = f32(p.e.x) * sc; let y0 = f32(p.e.y) * sc;
    let d = min(min(x - x0, x0 + f32(p.e.z) * sc - x), min(y - y0, y0 + f32(p.e.w) * sc - y));
    var t = select(0.0, 1.0, d > 0.0);
    if (p.g.w > 0.0) {
        if (p.c.x == 0u) { t = clamp(d / p.g.w, 0.0, 1.0); } else { t = clamp((d + p.g.w) / (2.0 * p.g.w), 0.0, 1.0); }
        t = t * t * (3.0 - 2.0 * t);
    }
    if (t <= 0.0) { return; }
    let v = work[p.a.y + i];
    let light = max(v - p.g.z, 0.0) / 0.202;
    let u = max(p.f.x * max(v, 0.0), p.g.x);
    if (p.b.w == 3u) { work[p.b.x + i] = work[p.b.x + i] * (1.0 - t); return; }
    var m = 1.0;
    if (p.b.w == 1u) { let s = light + 8.0; m = min(max(work[p.a.x + i] - u, 0.0) / (s * s) / p.g.y, 1.0); m = m * m; }
    else { let s = 1.0 + 0.02 * light; m = 1.0 / (s * s * s); }
    m = 1.0 - t * (1.0 - m);
    let ev = work[p.a.w + i] * m;
    work[p.a.w + i] = ev;
    let eff = u * ev / p.f.w;
    let fl = p.f.y * p.f.x * max(v, 0.0);
    work[p.b.x + i] = select_weight(max(eff - fl, 0.0), fl, p.f.z);
}
'''
f.write_text(s,encoding='utf-8',newline='\n')
f=r/'strehl-gpu/src/lib.rs'; s=f.read_text(encoding='utf-8')
i=s.index('            if let Some(h) = strehl_core::pyramid::PROBE_HOOK.get()'); j=s.index('            rec.accum(l, l.weight, k, self.support_target(k));',i)
s=s[:i]+'''            let arm = strehl_core::pyramid::RV.lock().unwrap().filter(|a| a.rule > 0 && k >= a.levels.0 && k < a.levels.1 && !sc.averaged && (a.rule != 3 || (a.now >= a.planes.0 && a.now <= a.planes.1)));
            if let Some(h) = arm {
                rec.push(
                    Kernel::HookLevel,
                    Params {
                        a: [l.sq, l.var_lv[k], s.width as u32, l.ev_a],
                        b: [l.weight, s.height as u32, k as u32, h.rule],
                        c: [h.mode, 0, 0, 0],
                        e: h.rect,
                        f: [sc.beta, sc.gate, sc.p, sc.levels],
                        g: [strehl_core::pyramid::noise_unit_min(), h.value, 0.8898, h.width(k)],
                        ..Default::default()
                    },
                    px,
                );
            }
'''+s[j:]
f.write_text(s,encoding='utf-8',newline='\n')
(r/'strehl-gpu/examples/rv.rs').write_text('''//! Review lane, scratch only: many arms of one region's fold from one reading of the dumped planes.
//!   rv <dump dir> <r> W H N x y w h <out prefix> <arm>...
//!   arm: name;rule;lev0-lev1;mode;feather;x,y,w,h;p0-p1;value     (rect in the crop's own px)
use std::io::{Read, Seek, SeekFrom};
use std::time::Instant;
use strehl_core::pyramid::{BandMerge, MergeConfig, RV, RvArm, level_sizes};
use strehl_gpu::GpuFold;
fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let (dir, ri) = (&a[0], &a[1]);
    let v: Vec<usize> = a[2..9].iter().map(|s| s.parse().unwrap()).collect();
    let (fw, fh, n, c) = (v[0], v[1], v[2], [v[3], v[4], v[5], v[6]]);
    let (w, h) = (c[2], c[3]);
    let pair = |s: &str| -> (usize, usize) { let q: Vec<usize> = s.split('-').map(|v| v.parse().unwrap()).collect(); (q[0], q[1]) };
    let arms: Vec<(String, RvArm)> = a[10..].iter().map(|s| {
        let f: Vec<&str> = s.split(';').collect();
        let r: Vec<u32> = f[5].split(',').map(|v| v.parse().unwrap()).collect();
        (f[0].to_string(), RvArm { rule: f[1].parse().unwrap(), levels: pair(f[2]), mode: f[3].parse().unwrap(), feather: f[4].parse().unwrap(), rect: r.try_into().unwrap(), planes: pair(f[6]), now: 0, value: f[7].parse().unwrap() })
    }).collect();
    let notes = std::fs::read_to_string(format!("{dir}/notes.txt")).unwrap();
    let last = notes.lines().filter(|l| l.starts_with("frame pass ")).filter_map(|l| l.split(' ').nth(2)?.parse::<usize>().ok()).max().unwrap();
    let beta: Vec<Vec<f32>> = notes.lines().filter(|l| l.starts_with(&format!("frame pass {last} "))).map(|l| l.split("beta [").nth(1).unwrap().split(']').next().unwrap().split(',').map(|v| v.trim().parse().unwrap()).collect()).collect();
    let cfg = MergeConfig { bands: 7, ..Default::default() };
    let sizes = level_sizes(w, h, cfg.bands);
    println!("{} levels and a base, {} arms, {} betas", sizes.len() - 1, arms.len(), beta.len());
    let t0 = Instant::now();
    let mut st: Vec<_> = arms.iter().map(|_| {
        let mut counter = [BandMerge::new(w, h, 12, cfg), BandMerge::new(w, h, 12, cfg)];
        let mut gpu = GpuFold::new(&counter[0]).expect("GPU fold");
        gpu.add_second_accumulator().unwrap();
        for m in &mut counter { m.release_external_totals(); }
        (counter, gpu)
    }).collect();
    println!("set up {:.2} s", t0.elapsed().as_secs_f64());
    let (mut read, t) = (0.0, Instant::now());
    for j in 0..n {
        let t = Instant::now();
        let mut f = std::fs::File::open(format!("{dir}/p{last}-f{j:03}-r{ri}.f32")).unwrap();
        let mut row = vec![0.0f32; fw];
        let planes: Vec<Vec<f32>> = (0..13).map(|p| {
            let mut o = Vec::with_capacity(w * h);
            if w == fw { o.resize(w * h, 0.0); f.seek(SeekFrom::Start(4 * (p * fw * fh + c[1] * fw) as u64)).unwrap(); f.read_exact(bytemuck::cast_slice_mut(&mut o)).unwrap(); return o; }
            f.seek(SeekFrom::Start(4 * (p * fw * fh + c[1] * fw) as u64)).unwrap();
            let mut all = vec![0u8; 4 * fw * h];
            f.read_exact(&mut all).unwrap();
            for y in 0..h { bytemuck::cast_slice_mut::<f32, u8>(&mut row).copy_from_slice(&all[4 * y * fw..4 * (y + 1) * fw]); o.extend_from_slice(&row[c[0]..c[0] + w]); }
            o
        }).collect();
        read += t.elapsed().as_secs_f64();
        let refs: Vec<&[f32]> = planes[..12].iter().map(Vec::as_slice).collect();
        for ((_, arm), (counter, gpu)) in arms.iter().zip(&mut st) {
            *RV.lock().unwrap() = Some(RvArm { now: j, ..*arm });
            gpu.select_accumulator(j % 2);
            gpu.add_frame(&mut counter[j % 2], &refs, &planes[12], Some(&beta[j]));
        }
    }
    for ((name, _), (counter, gpu)) in arms.iter().zip(&mut st) {
        let mut halves = Vec::new();
        for half in 0..2 {
            let mut m = BandMerge::new_device_finish(w, h, 12, cfg, true);
            gpu.select_accumulator(half);
            gpu.finish_chunk_partial(&mut m).unwrap();
            m.absorb_external_remainder(&counter[half], &gpu.null_levels(), true);
            halves.push(m);
        }
        let odd = halves.pop().unwrap();
        let mut even = halves.pop().unwrap();
        gpu.absorb_second_accumulator().unwrap();
        even.absorb_device_finish(&odd);
        let mut plan = even.finish_plan();
        if std::env::var_os("RV_OWN_GATE").is_none() {
            for (k, b) in plan.blends.iter_mut().enumerate() {
                let Ok(bytes) = std::fs::read(format!("{dir}/finish3-blend{k}-r{ri}.f32")) else { continue };
                let all: Vec<f32> = bytemuck::pod_collect_to_vec(&bytes);
                let bw = fw.div_ceil(1 << k);
                let (x0, y0) = (c[0] >> k, c[1] >> k);
                let s = sizes[k.min(sizes.len() - 1)];
                if k < sizes.len() && (y0 + s.height) * bw <= all.len() && x0 + s.width <= bw { *b = Some((0..s.height).flat_map(|y| all[(y0 + y) * bw + x0..][..s.width].to_vec()).collect()); }
                else { println!("level {k}: own gate kept"); }
            }
        }
        let out = gpu.finish_planes(&plan).unwrap();
        let b: Vec<u8> = out.iter().flat_map(|p| bytemuck::cast_slice::<f32, u8>(p).to_vec()).collect();
        std::fs::write(format!("{}-{name}.f32", a[9]), b).unwrap();
    }
    println!("{w} x {h}: {:.2} s of which reading {read:.2} s", t.elapsed().as_secs_f64());
}
''',encoding='utf-8',newline='\n')
(r/'strehl-gpu/examples/probe.rs').unlink()
