"""patch-map.py: a trial of part two's 'map door' in my scratch copy: a number for each place read from memory, on both folds."""
import pathlib
r=pathlib.Path('C:/strehl-scratch/impl/qf-review-agenttools/src/crates')
def sub(f,*ab):
    s=f.read_text(encoding='utf-8')
    for a,b in ab: assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
    f.write_text(s,encoding='utf-8',newline='\n')
sub(r/'strehl-core/src/pyramid.rs',('''                    if let Some(h) = PROBE_HOOK.get() {''','''                    if let Some(m) = RV_MAP.lock().unwrap().as_ref().filter(|m| k < m.len()) {
                        let levels = pooled_levels(self.cfg.pooled_evidence_ratio, k);
                        let umin = noise_unit_min();
                        ws.ev[..px].par_iter_mut().zip(w.par_iter_mut()).zip(vv.par_iter()).zip(m[k].par_iter()).for_each(|(((e, w), v), m)| {
                            *e *= *m;
                            let eff = (beta * v.max(0.0)).max(umin) * *e / levels;
                            let fl = gate * beta * v.max(0.0);
                            *w = select_weight((eff - fl).max(0.0), fl, p, 0.0);
                        });
                    }
                    if let Some(h) = PROBE_HOOK.get() {'''),
 ('pub static RV: std','pub static RV_MAP: std::sync::Mutex<Option<std::sync::Arc<Vec<Vec<f32>>>>> = std::sync::Mutex::new(None);\npub static RV: std'))
sub(r/'strehl-gpu/src/fold.wgsl',('''    if (p.b.w == 3u) {''','''    if (p.b.w == 4u) {
        let ev = work[p.a.w + i] * work[p.c.y + i];
        work[p.a.w + i] = ev;
        let vm = work[p.a.y + i];
        let fm = p.f.y * p.f.x * max(vm, 0.0);
        work[p.b.x + i] = select_weight(max(div(max(p.f.x * max(vm, 0.0), p.g.x) * ev, p.f.w) - fm, 0.0), fm, p.f.z);
        return;
    }
    if (p.b.w == 3u) {'''))
sub(r/'strehl-gpu/src/lib.rs',('    coarse: u32,\n    /// Three','    coarse: u32,\n    map_lv: Vec<u32>,\n    /// Three'),
 ('        let coarse = take(sizes[nl - 1].pixels());\n','        let coarse = take(sizes[nl - 1].pixels());\n        let map_lv = pyramid(&mut take);\n'),
 ('            probe_lv,\n','            probe_lv,\n            map_lv,\n'),
 ('            let arm = strehl_core::pyramid::RV.lock()','''            let map = strehl_core::pyramid::RV_MAP.lock().unwrap().clone().filter(|m| k < m.len());
            if let Some(m) = &map {
                self.upload(l.map_lv[k], &m[k]);
                rec.push(
                    Kernel::HookLevel,
                    Params {
                        a: [l.sq, l.var_lv[k], s.width as u32, l.ev_a],
                        b: [l.weight, s.height as u32, k as u32, 4],
                        c: [0, l.map_lv[k], 0, 0],
                        e: [0, 0, s.width as u32 * (1u32 << k), s.height as u32 * (1u32 << k)],
                        f: [sc.beta, sc.gate, sc.p, sc.levels],
                        g: [strehl_core::pyramid::noise_unit_min(), 0.0, 0.0, 0.0],
                        ..Default::default()
                    },
                    px,
                );
            }
            let arm = strehl_core::pyramid::RV.lock()'''))
(r/'strehl-gpu/examples/mapdoor.rs').write_text('''//! Review lane, scratch only: the map door tried. mapdoor <dump> <r> W H N <out> <arm>...
//!   arm: none | tool:C:FADE:x,y,w,h (a contrast floor worked out from the placed plane alone, levels 0 and 1) | zero:a-b (planes at nothing, every level) | absent:a-b (never folded) ; a leading '=' also runs the CPU fold and compares bits
use rayon::prelude::*;
use std::{io::Read, sync::Arc, time::Instant};
use strehl_core::pyramid::{BandMerge, FrameWorkspace, MergeConfig, RV_MAP, Workspace, level_sizes};
use strehl_gpu::GpuFold;
fn blur(a: &[f32], w: usize, h: usize, r: usize) -> Vec<f32> {
    let mut o = vec![0.0f32; w * h];
    o.par_chunks_mut(w).enumerate().for_each(|(y, o)| for (x, o) in o.iter_mut().enumerate() {
        let (x0, x1, y0, y1) = (x.saturating_sub(r), (x + r + 1).min(w), y.saturating_sub(r), (y + r + 1).min(h));
        let mut s = 0.0; for yy in y0..y1 { s += a[yy * w + x0..yy * w + x1].iter().sum::<f32>(); }
        *o = s / ((x1 - x0) * (y1 - y0)) as f32;
    });
    o
}
fn half(a: &[f32], w: usize, h: usize) -> (Vec<f32>, usize, usize) {
    let (n, m) = (w.div_ceil(2), h.div_ceil(2));
    ((0..n * m).map(|i| { let (x, y) = (2 * (i % n), 2 * (i / n)); let (x1, y1) = ((x + 1).min(w - 1), (y + 1).min(h - 1)); 0.25 * (a[y * w + x] + a[y * w + x1] + a[y1 * w + x] + a[y1 * w + x1]) }).collect(), n, m)
}
fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let v: Vec<usize> = a[1..5].iter().map(|s| s.parse().unwrap()).collect();
    let (ri, w, h, n) = (v[0], v[1], v[2], v[3]);
    let notes = std::fs::read_to_string(format!("{}/notes.txt", a[0])).unwrap();
    let last = notes.lines().filter(|l| l.starts_with("frame pass ")).filter_map(|l| l.split(' ').nth(2)?.parse::<usize>().ok()).max().unwrap();
    let beta: Vec<Vec<f32>> = notes.lines().filter(|l| l.starts_with(&format!("frame pass {last} "))).map(|l| l.split("beta [").nth(1).unwrap().split(']').next().unwrap().split(',').map(|v| v.trim().parse().unwrap()).collect()).collect();
    let cfg = MergeConfig { bands: 7, ..Default::default() };
    let sizes = level_sizes(w, h, cfg.bands);
    let read = |j: usize| -> Vec<Vec<f32>> {
        let mut f = std::fs::File::open(format!("{}/p{last}-f{j:03}-r{ri}.f32", a[0])).unwrap();
        (0..13).map(|_| { let mut o = vec![0.0f32; w * h]; f.read_exact(bytemuck::cast_slice_mut(&mut o)).unwrap(); o }).collect()
    };
    let mut ws = Workspace::new(&sizes);
    for arm in &a[6..] {
        let cpu_too = arm.starts_with('=');
        let f: Vec<&str> = arm.trim_start_matches('=').split(':').collect();
        let pair = |s: &str| -> (usize, usize) { let q: Vec<usize> = s.split('-').map(|v| v.parse().unwrap()).collect(); (q[0], q[1]) };
        let mut counter = BandMerge::new(w, h, 12, cfg);
        let mut gpu = GpuFold::new(&counter).expect("GPU fold");
        let mut cpu = cpu_too.then(|| (BandMerge::new(w, h, 12, cfg), FrameWorkspace::new(&sizes, 12)));
        let (mut t_tool, mut t_gpu, mut t_cpu, mut used) = (0.0, 0.0, 0.0, 0);
        for j in 0..n {
            if f[0] == "absent" { let (p, q) = pair(f[1]); if j >= p && j <= q { continue; } }
            used += 1;
            let p = read(j);
            let luma: Vec<f32> = p[1].iter().zip(&p[2]).map(|(a, b)| 0.5 * (a + b)).collect();
            let t = Instant::now();
            let map = match f[0] {
                "tool" => {
                    let (c, fade): (f32, f32) = (f[1].parse().unwrap(), f[2].parse().unwrap());
                    let r: Vec<f32> = f[3].split(',').map(|v| v.parse().unwrap()).collect();
                    let (mut l, mut lw, mut lh, mut noise) = (luma.clone(), w, h, p[12].clone());
                    Some(Arc::new((0..2).map(|k| {
                        if k > 0 { let q = half(&noise, lw, lh).0; let g = half(&l, lw, lh); (l, lw, lh) = g; noise = q.iter().map(|v| 0.25 * v).collect(); }
                        let b = blur(&l, lw, lh, 1);
                        let d: Vec<f32> = l.iter().zip(&b).map(|(a, b)| (a - b) * (a - b)).collect();
                        let (e, s) = (blur(&d, lw, lh, 2), 1.0 / (1u32 << k) as f32);
                        (0..lw * lh).into_par_iter().map(|i| {
                            let (x, y) = ((i % lw) as f32 + 0.5, (i / lw) as f32 + 0.5);
                            let q = (x - r[0] * s).min((r[0] + r[2]) * s - x).min((y - r[1] * s).min((r[1] + r[3]) * s - y));
                            let t = if fade > 0.0 { (q / (fade * s)).clamp(0.0, 1.0) } else { f32::from(u8::from(q > 0.0)) };
                            let z = l[i].max(0.0) + 8.0;
                            let m = ((e[i] - 0.6 * noise[i]).max(0.0) / (z * z) / c).min(1.0);
                            1.0 - t * t * (3.0 - 2.0 * t) * (1.0 - m * m)
                        }).collect::<Vec<f32>>()
                    }).collect::<Vec<_>>()))
                }
                "zero" => { let (p, q) = pair(f[1]); (j >= p && j <= q).then(|| Arc::new(sizes[..sizes.len() - 1].iter().map(|s| vec![0.0f32; s.width * s.height]).collect::<Vec<_>>())) }
                _ => None,
            };
            t_tool += t.elapsed().as_secs_f64();
            *RV_MAP.lock().unwrap() = map;
            let refs: Vec<&[f32]> = p[..12].iter().map(Vec::as_slice).collect();
            let t = Instant::now();
            gpu.add_frame(&mut counter, &refs, &p[12], Some(&beta[j]));
            gpu.wait_idle();
            t_gpu += t.elapsed().as_secs_f64();
            if let Some((c, fw)) = &mut cpu { let t = Instant::now(); fw.next_frame(); c.add_frame_with_gain(&refs, &luma, &p[12], Some(&beta[j]), fw); t_cpu += t.elapsed().as_secs_f64(); }
        }
        gpu.finish_chunk(&mut counter).unwrap();
        let dev = counter.finish(&mut ws);
        let mut line = format!("{arm}: {used} planes, a plane: device {:.2} ms, tool {:.2} ms", 1e3 * t_gpu / used as f64, 1e3 * t_tool / used as f64);
        if let Some((c, _)) = cpu { let host = c.finish(&mut ws); let d = host.iter().flatten().zip(dev.iter().flatten()).filter(|(a, b)| a.to_bits() != b.to_bits()).count(); line += &format!(", CPU {:.1} ms; {d} of {} values differ in bits", 1e3 * t_cpu / used as f64, 12 * w * h); }
        println!("{line}");
        let b: Vec<u8> = dev.iter().flat_map(|p| bytemuck::cast_slice::<f32, u8>(p).to_vec()).collect();
        std::fs::write(format!("{}-{}.f32", a[5], arm.trim_start_matches('=').replace([':', ','], "_")), b).unwrap();
    }
}
''',encoding='utf-8',newline='\n')
