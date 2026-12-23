//! The one source on the device against `fold.wgsl`'s own `level`, `accum` and
//! `rel_resolve`: bits, and time by the device's own clock.
use crate::cpu::{RATIO, GATE, differ, engine_level, tape_of};
use crate::data::{Dump, bands};
use crate::kernels::{self, AtEvidence, ContrastFloor, Empty};
use crate::lang::{self, Op, QDIV, T, TapeMem, Val, wgsl};
use strehl_core::evidence_slots as es;
use strehl_core::portable_math as pm;
use strehl_core::pyramid::noise_unit_min;
use wgpu::util::DeviceExt;

const FOLD: &str = include_str!("../../../../../crates/strehl-gpu/src/fold.wgsl");

#[repr(C)]
#[derive(Clone, Copy, Default, bytemuck::Pod, bytemuck::Zeroable)]
struct Params { a: [u32; 4], b: [u32; 4], c: [u32; 4], d: [u32; 4], e: [u32; 4], f: [f32; 4], g: [f32; 4] }

/// `lib.rs: weight_screen_tables`, copied (private there).
fn tables() -> Vec<f32> {
    let ln = |x: f64| { let s = (x - 1.0) / (x + 1.0); let s2 = s * s; let (mut t, mut u) = (s, 0.0); for k in 0..40 { u += t / f64::from(2 * k + 1); t *= s2 } 2.0 * u };
    let ex = |x: f64| { let (mut t, mut u) = (1.0, 1.0); for k in 1..30 { t *= x / f64::from(k); u += t } u };
    let pair = |v: f64| { let hi = v as f32; [hi, (v - f64::from(hi)) as f32] };
    let mut t = Vec::new();
    for j in 0..128u32 {
        let (r, l) = match j {
            0 => (1.0f32, [0.0, 0.0]),
            127 => (0.5, [0.0, 0.0]),
            _ => { let c = 1.0 + (f64::from(j) + 0.5) / 128.0; let r = (1.0 / c) as f32; (r, pair(-ln(f64::from(r)) - if j >= 64 { std::f64::consts::LN_2 } else { 0.0 })) }
        };
        t.extend_from_slice(&[r, l[0], l[1]]);
    }
    for j in 0..64u32 { t.extend_from_slice(&pair(ex(f64::from(j) * std::f64::consts::LN_2 / 64.0))) }
    t
}
fn entry(name: &str, count: &str, body: &str) -> String {
    format!("\n@compute @workgroup_size(256)\nfn {name}(@builtin(global_invocation_id) id: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {{\nlet i = gid(id, nwg);\nif (i >= {count}) {{ return; }}\n{body}}}\n")
}
/// The level kernel, reading and writing where the engine's `level` does.
fn level_text(name: &str, patch: &impl AtEvidence, fast: bool) -> String {
    let tape = tape_of(true, 1.0, patch);
    let body = wgsl(&tape, fast,
        |k| match k { 0 => "work[p.a.x + i]".into(), 1 => "work[p.a.y + i]".into(), 2 => "work[p.a.z + i]".into(), 3 => "work[p.b.x + i]".into(), 4 => "work[p.d.x + i]".into(), h => format!("acc_ld(p.c[{}] + i)", h - 5) },
        |k| if k == 0 { "p.f.x".into() } else { "p.f.z".into() },
        |k, v| match k { 0 => format!("work[p.a.w + i] = {v};"), 1 => format!("work[p.b.y + i] = {v};"), h => format!("acc_st(p.c[{}] + i, {v});", h - 2) },
        |_, _| unreachable!());
    entry(name, "p.b.z", &body)
}
/// Four planes into their sums, and the weight into its own, as `accum`.
fn accum_text(name: &str) -> String {
    let tape = lang::record(|| {
        let w = lang::input(0);
        lang::output(8, lang::input(9).add(w));
        for c in 0..4u8 {
            let [n, s] = kernels::accumulate(w, lang::input(1 + c), lang::input(10 + c), lang::input(20 + c));
            lang::output(c, n);
            lang::output(4 + c, s);
        }
    });
    let body = wgsl(&tape, true,
        |k| match k { 0 => "work[p.a.x + i]".into(), 9 => "acc_ld(p.a.y + i)".into(), 1..=4 => format!("work[p.b[{}] + i]", k - 1), 10..=13 => format!("acc_ld(p.c[{}] + i)", k - 10), _ => format!("acc_ld(p.d[{}] + i)", k - 20) },
        |_| unreachable!(),
        |k, v| match k { 8 => format!("acc_st(p.a.y + i, {v});"), 0..=3 => format!("acc_st(p.c[{k}] + i, {v});"), _ => format!("acc_st(p.d[{}] + i, {v});", k - 4) },
        |_, _| unreachable!());
    entry(name, "p.a.z", &body)
}
fn weigh_tape(rule: [f32; 4]) -> Vec<Op> {
    lang::record(|| {
        let i = lang::input;
        let r = kernels::relative_weigh(&TapeMem, 1, i(0), T::k(GATE), rule, [i(1), i(2)]);
        lang::output(0, r[0]);
        lang::output(1, r[1]);
    })
}
/// The rule's finish into two plain arrays: work[p.a.x..], work[p.a.y..].
fn weigh_text(name: &str, rule: [f32; 4]) -> String {
    let body = wgsl(&weigh_tape(rule), true,
        |k| match k { 0 => "rel[i]".into(), 1 => "acc_ld(p.b.x + i)".into(), _ => "acc_ld(p.b.y + i)".into() },
        |_| unreachable!(),
        |k, v| format!("work[p.a[{k}] + i] = {v};"),
        |slot, t| format!("rel[(1u + {slot} * p.c.y + {t}u) * p.a.w + i]"));
    entry(name, "p.a.w", &body)
}
/// The engine's rule of `rel_resolve`, its two sums written out in place of the
/// quotient, so that both kernels write the same things.
const ENGINE_WEIGH: &str = "
    let at = 0u; let n = p.a.w; let terms = p.c.y;
    var den = acc_ld(p.b.x + i); var num = acc_ld(p.b.y + i);
    let greatest = max(rel[at + i], REL_LEAST);
    let ramp = clamp(div(div(greatest, p.f.y) - p.f.z, p.f.w), 0.0, 1.0);
    let power = p.g.y * ramp;
    if (power > 0.0) {
        var scale = p.g.w;
        for (var slot = 0u; slot < REL_SLOTS; slot = slot + 1u) { scale = max(scale, rel[rel_sum(at, n, terms, slot, 0u, i)]); }
        let top = rel_top(greatest);
        den = 0.0; num = 0.0;
        for (var slot = 0u; slot < REL_SLOTS; slot = slot + 1u) {
            var ratio = REL_TAIL_RATIO;
            if (slot < REL_LIVE) { ratio = div(rel_node(rel_node_in(slot, top)), greatest); }
            let gain = rel_gain(ratio, power, p.g.x, p.g.z);
            den = den + gain * div(rel[rel_sum(at, n, terms, slot, 0u, i)], scale);
            num = num + gain * div(rel[rel_sum(at, n, terms, slot, 1u, i)], scale);
        }
    }
    work[p.a.x + i] = den; work[p.a.y + i] = num;
";
/// Exact sums: a weight of fifteen bits times a coefficient in 1/256 DN, shifted by the
/// weight's exponent into eight words of 32 bits. acc: num words, then den words.
const EXACT: &str = "
fn big_add(o: u32, n: u32, i: u32, hi: u32, lo: u32, ext: u32, shift: u32) {
    let word = shift / 32u; let s = shift % 32u;
    var x0 = lo << s; var x1 = hi << s; var x2 = ext;
    if (s != 0u) { x1 = x1 | (lo >> (32u - s)); x2 = (ext << s) | (hi >> (32u - s)); }
    var carry = 0u;
    for (var q = word; q < 8u; q = q + 1u) {
        var x = ext;
        if (q == word) { x = x0; } else if (q == word + 1u) { x = x1; } else if (q == word + 2u) { x = x2; }
        let k = q - word;
        if (k > 2u && carry == (ext & 1u)) { return; }
        let at = o + q * n + i;
        let had = bitcast<u32>(acc[at]);
        let a = had + x;
        let b = a + carry;
        carry = u32(a < had) + u32(b < a);
        acc[at] = bitcast<f32>(b);
    }
}
";
fn exact_text(name: &str) -> String {
    entry(name, "p.a.z", "
    let w = work[p.a.x + i];
    let l = i32(round(work[p.b.x + i] * 256.0));
    acc[p.d.x + i] = bitcast<f32>(bitcast<i32>(acc[p.d.x + i]) + l);
    if (w > 0.0) {
        let bits = bitcast<u32>(w);
        let m = (((bits & 0x7fffffu) | 0x800000u) + 0x100u) >> 9u;
        let at = (bits >> 23u) - 40u;
        // m * l as 64 bits: l has at most 25 bits, m fifteen or is 2^15.
        let mag = u32(abs(l));
        let lo0 = (mag & 0xffffu) * m; let hi0 = (mag >> 16u) * m;
        var lo = lo0 + (hi0 << 16u);
        var hi = (hi0 >> 16u) + u32(lo < lo0);
        var ext = 0u;
        if (l < 0) { lo = ~lo + 1u; hi = ~hi + u32(lo == 0u); ext = 0xffffffffu; }
        big_add(p.c.x, p.a.z, i, hi, lo, ext, at);
        big_add(p.a.y, p.a.z, i, 0u, m, 0u, at);
    }
")
}

pub fn main(a: &[String]) {
    let (w, h): (usize, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let d = Dump::open(&a[0], a[1].parse().unwrap(), w, h);
    let j: usize = a[4].parse().unwrap();
    let floor = ContrastFloor { least: 0.04, full: 0.08 };
    let rule = es::Rule::reviewed().numbers();
    // The engine's module, and behind it the printed kernels.
    let mine = [
        QDIV.to_string(),
        level_text("one_level_f64", &Empty, false),
        level_text("one_level", &Empty, true),
        level_text("one_level_floor", &floor, true),
        accum_text("one_accum"),
        weigh_text("one_weigh", rule),
        entry("engine_weigh", "p.a.w", ENGINE_WEIGH),
        EXACT.to_string(),
        exact_text("exact_accum"),
        entry("census", "p.a.x", "
    // quotients of made pairs: the f32 road against f64
    var s = (i + 1u) * 2654435761u + p.a.y; s = s ^ (s >> 15u); s = s * 2246822519u; s = s ^ (s >> 13u);
    var u = s * 3266489917u; u = u ^ (u >> 16u);
    let x = bitcast<f32>((s & 0x007fffffu) | ((87u + (u >> 27u) * 2u) << 23u));
    let y = bitcast<f32>((u & 0x007fffffu) | ((90u + (s >> 27u) * 2u) << 23u));
    let e = bitcast<u32>(div(x, y)); let q = bitcast<u32>(qdiv(x, y)); let raw = bitcast<u32>(x / y);
    let bad = u32(e != q); let off = u32(raw != e);
    if (bad != 0u) { atomicAdd(&stats[0], 1u); }
    if (off != 0u) { atomicAdd(&stats[1], 1u); }
"),
    ].concat();
    if let Some(path) = a.get(5) { std::fs::write(path, &mine).unwrap() }
    let source = format!("{FOLD}{mine}");
    let t = std::time::Instant::now();
    let (words, _) = strehl_gpu::strict::compile(&source).unwrap();
    println!("whole module through naga and the strict pass: {:.0} ms", t.elapsed().as_secs_f64() * 1e3);

    let mut desc = wgpu::InstanceDescriptor::new_without_display_handle();
    desc.backends = wgpu::Backends::VULKAN;
    let instance = wgpu::Instance::new(desc);
    let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions { power_preference: wgpu::PowerPreference::HighPerformance, ..Default::default() })).unwrap();
    println!("device: {}", adapter.get_info().name);
    let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        label: None,
        required_features: wgpu::Features::PASSTHROUGH_SHADERS | wgpu::Features::SHADER_F64 | wgpu::Features::TIMESTAMP_QUERY,
        required_limits: adapter.limits(),
        experimental_features: wgpu::ExperimentalFeatures::disabled(),
        memory_hints: wgpu::MemoryHints::Performance,
        trace: wgpu::Trace::Off,
    })).unwrap();
    let ro = [3u32, 5, 9];
    let bgl = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor { label: None, entries: &(0..13u32).map(|b| wgpu::BindGroupLayoutEntry {
        binding: b, visibility: wgpu::ShaderStages::COMPUTE, count: None,
        ty: wgpu::BindingType::Buffer { ty: if b == 0 { wgpu::BufferBindingType::Uniform } else { wgpu::BufferBindingType::Storage { read_only: ro.contains(&b) } }, has_dynamic_offset: false, min_binding_size: None },
    }).collect::<Vec<_>>() });
    let layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor { label: None, bind_group_layouts: &[Some(&bgl)], immediate_size: 0 });
    let build = |words: &[u32], names: &[&str]| -> Vec<wgpu::ComputePipeline> {
        // SAFETY: words made by naga from this probe's own text and only decorated after it.
        let module = unsafe { device.create_shader_module_passthrough(wgpu::ShaderModuleDescriptorPassthrough {
            label: None, spirv: Some(std::borrow::Cow::Borrowed(words)),
            entry_points: names.iter().map(|n| wgpu::PassthroughShaderEntryPoint { name: std::borrow::Cow::Owned(n.to_string()), workgroup_size: (256, 1, 1) }).collect::<Vec<_>>().into(),
            ..Default::default() }) };
        names.iter().map(|n| device.create_compute_pipeline(&wgpu::ComputePipelineDescriptor { label: Some(n), layout: Some(&layout), module: &module, entry_point: Some(n), compilation_options: Default::default(), cache: None })).collect()
    };
    // A try: one changed kernel from source text to a pipeline, in a module of its own.
    let prelude = &FOLD[..FOLD.find("// a = (dst, n, value_bits").unwrap()];
    for (q, least) in [0.031f32, 0.052, 0.067].into_iter().enumerate() {
        let t = std::time::Instant::now();
        let text = format!("{prelude}{QDIV}{}", level_text("one_try", &ContrastFloor { least, full: 0.09 + least }, true));
        let (words, _) = strehl_gpu::strict::compile(&text).unwrap();
        let t1 = t.elapsed().as_secs_f64() * 1e3;
        let _p = build(&words, &["one_try"]);
        println!("try {q}: a changed kernel to words {t1:.1} ms, to a pipeline {:.1} ms", t.elapsed().as_secs_f64() * 1e3);
    }
    let names = ["level", "one_level_f64", "one_level", "one_level_floor", "accum", "one_accum", "engine_weigh", "one_weigh", "exact_accum", "census"];
    let t = std::time::Instant::now();
    let pipes = build(&words, &names);
    println!("{} pipelines from the whole module: {:.0} ms", names.len(), t.elapsed().as_secs_f64() * 1e3);

    // Data: one real plane repeated to a whole merge grid.
    let n = 4752usize * 3168;
    let p = d.read(j);
    let luma: Vec<f32> = p[1].iter().zip(&p[2]).map(|(a, b)| 0.5 * (a + b)).collect();
    let b = bands(&luma, &p[12], &d.sizes());
    let fill = |v: &[f32]| v.iter().copied().cycle().take(n).collect::<Vec<f32>>();
    let (sq, vv, lv, light) = (fill(&b.energy[0]), fill(b.variance.level(0)), fill(b.luma.level(0)), fill(b.light.level(0)));
    let zero = vec![0.0f32; n];
    let sets: Vec<Vec<f32>> = (0..4).map(|c| fill(&p[c])).collect();
    let mut work = tables();
    let mut at = Vec::new();
    for v in [&sq, &vv, &lv, &zero, &zero, &light, &sets[0], &sets[1], &sets[2], &sets[3]] { at.push(work.len() as u32); work.extend_from_slice(v) }
    let [i_sq, i_vv, i_lv, i_ev, i_w, i_light, s0, s1, s2, s3] = at[..] else { unreachable!() };
    // The rule's slots for a grid of level 2, from the CPU's own `add` over twelve planes.
    let n2 = n / 16;
    let (mut great, mut slots) = (vec![es::LEAST_EVIDENCE; n2], vec![0.0f32; n2 * es::SLOTS * 2]);
    let mut plain = vec![0.0f32; 2 * n2];
    let e2 = |i: usize| sq[(i * 7) % n] / (d.beta[j][0] * vv[(i * 7) % n].max(0.0)).max(noise_unit_min());
    for q in 0..12 { for i in 0..n2 {
        let e = e2(i + 977 * q); let w = 0.001 + 0.01 * e; let x = [w, w * (light[(i + 31 * q) % n] / 65536.0)];
        plain[i] += x[0]; plain[n2 + i] += x[1];
        es::add(&mut great[i], &mut slots[i * es::SLOTS * 2..(i + 1) * es::SLOTS * 2], e, &x);
    } }
    let mut rel = great.clone();
    for s in 0..es::SLOTS { for t in 0..2 { rel.extend((0..n2).map(|i| slots[i * es::SLOTS * 2 + s * 2 + t])) } }

    let mut consts: Vec<f64> = Vec::new();
    consts.extend(pm::LN_SERIES); consts.extend(pm::EXP_SERIES);
    consts.extend([std::f64::consts::LN_2, std::f64::consts::LOG2_E, std::f64::consts::SQRT_2]);
    consts.resize(4096, 0.0);
    let st = wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::COPY_SRC;
    let buf = |v: &[u8]| device.create_buffer_init(&wgpu::util::BufferInitDescriptor { label: None, contents: v, usage: st });
    let empty = |bytes: u64| device.create_buffer(&wgpu::BufferDescriptor { label: None, size: bytes, usage: st, mapped_at_creation: false });
    let (b_work, b_consts, b_rel) = (buf(bytemuck::cast_slice(&work)), buf(bytemuck::cast_slice(&consts)), buf(bytemuck::cast_slice(&rel)));
    let b_acc = empty(n as u64 * 4 * 17);
    let (small, b_stats) = ([4u32, 5, 6, 7, 8, 9, 11].map(|_| empty(64)), empty(64));
    let uniform = device.create_buffer(&wgpu::BufferDescriptor { label: None, size: 112, usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST, mapped_at_creation: false });
    let mut s = small.iter();
    let bind = device.create_bind_group(&wgpu::BindGroupDescriptor { label: None, layout: &bgl, entries: &(0..13u32).map(|q| wgpu::BindGroupEntry { binding: q, resource: match q { 0 => &uniform, 1 => &b_work, 2 => &b_acc, 3 => &b_consts, 10 => &b_stats, 12 => &b_rel, _ => s.next().unwrap() }.as_entire_binding() }).collect::<Vec<_>>() });
    let set = device.create_query_set(&wgpu::QuerySetDescriptor { label: None, ty: wgpu::QueryType::Timestamp, count: 2 });
    let q_buf = device.create_buffer(&wgpu::BufferDescriptor { label: None, size: 16, usage: wgpu::BufferUsages::QUERY_RESOLVE | wgpu::BufferUsages::COPY_SRC, mapped_at_creation: false });
    let read = |b: &wgpu::Buffer, off: u64, len: usize| -> Vec<u8> {
        let r = device.create_buffer(&wgpu::BufferDescriptor { label: None, size: len as u64, usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST, mapped_at_creation: false });
        let mut e = device.create_command_encoder(&Default::default());
        e.copy_buffer_to_buffer(b, off, &r, 0, len as u64);
        queue.submit([e.finish()]);
        r.slice(..).map_async(wgpu::MapMode::Read, |_| ());
        device.poll(wgpu::PollType::wait_indefinitely()).unwrap();
        r.slice(..).get_mapped_range().unwrap().to_vec()
    };
    let go = |k: usize, p: Params, n: usize, runs: usize, clear: bool| -> f64 {
        queue.write_buffer(&uniform, 0, bytemuck::bytes_of(&p));
        let mut ms = Vec::new();
        for _ in 0..runs {
            let mut e = device.create_command_encoder(&Default::default());
            if clear { e.clear_buffer(&b_acc, 0, None) }
            {
                let mut pass = e.begin_compute_pass(&wgpu::ComputePassDescriptor { label: None, timestamp_writes: Some(wgpu::ComputePassTimestampWrites { query_set: &set, beginning_of_pass_write_index: Some(0), end_of_pass_write_index: Some(1) }) });
                pass.set_pipeline(&pipes[k]);
                pass.set_bind_group(0, &bind, &[]);
                let g = n.div_ceil(256);
                let (x, y) = if g <= 65535 { (g, 1) } else { (65535, g.div_ceil(65535)) };
                pass.dispatch_workgroups(x as u32, y as u32, 1);
            }
            e.resolve_query_set(&set, 0..2, &q_buf, 0);
            queue.submit([e.finish()]);
            let t: Vec<u64> = bytemuck::cast_slice(&read(&q_buf, 0, 16)).to_vec();
            ms.push((t[1] - t[0]) as f64 * f64::from(queue.get_timestamp_period()) / 1e6);
        }
        ms.sort_by(f64::total_cmp);
        ms[runs / 2]
    };
    let floats = |b: Vec<u8>| -> Vec<f32> { bytemuck::cast_slice(&b).to_vec() };
    let nn = n as u32;
    let beta = d.beta[j][0];
    let mp = n as f64 / 1e6;
    // level
    let lp = Params { a: [i_sq, i_vv, i_lv, i_ev], b: [i_ev, i_w, nn, 3], c: [0, nn, 2 * nn, 3 * nn], d: [i_light, 0, 0, 0], f: [beta, GATE, 8.0, RATIO], g: [1.0, noise_unit_min(), 0.0, 0.0], ..Default::default() };
    let mut host: [Vec<f32>; 6] = std::array::from_fn(|_| vec![0.0f32; n]);
    for (k, patch) in [(0usize, None), (1, None), (2, None), (3, Some(&floor))] {
        let t = go(k, lp, n, 15, true);
        for v in &mut host { v.fill(0.0) }
        let [ev, wt, h0, h1, h2, h3] = &mut host;
        match patch {
            None => engine_level(true, beta, 8.0, 1.0, &sq, &vv, &lv, &[], ev, wt, [h0, h1, h2, h3]),
            Some(f) => crate::cpu::wide_level(true, beta, 8.0, 1.0, f, &sq, &vv, &lv, &[], &light, [ev, wt, h0, h1, h2, h3]),
        }
        let dev = [floats(read(&b_work, u64::from(i_ev) * 4, n * 4)), floats(read(&b_work, u64::from(i_w) * 4, n * 4)), floats(read(&b_acc, 0, n * 4)), floats(read(&b_acc, n as u64 * 4, n * 4)), floats(read(&b_acc, n as u64 * 8, n * 4)), floats(read(&b_acc, n as u64 * 12, n * 4))];
        let bad: usize = dev.iter().zip(&host).map(|(a, b)| differ(a, b)).sum();
        println!("{:16} {t:.3} ms, {:.4} ms a megaplace; {bad} of {} values differ from the CPU's in bits", names[k], t / mp, 6 * n);
    }
    // accum
    let ap = Params { a: [i_w, 0, nn, 0x104], b: [s0, s1, s2, s3], c: [nn, 2 * nn, 3 * nn, 4 * nn], d: [5 * nn, 6 * nn, 7 * nn, 8 * nn], ..Default::default() };
    let mut both = Vec::new();
    for k in [4usize, 5] {
        let t = go(k, ap, n, 15, true);
        both.push(floats(read(&b_acc, 0, 9 * n * 4)));
        println!("{:16} {t:.3} ms, {:.4} ms a megaplace (weight and four planes)", names[k], t / mp);
    }
    println!("  the two differ in {} of {} values", differ(&both[0], &both[1]), 9 * n);
    // exact sums of one plane: num words at 0, den words at 8 n, plain sum at 16 n
    let xp = Params { a: [i_w, 8 * nn, nn, 0], b: [s0, 0, 0, 0], c: [0, 0, 0, 0], d: [16 * nn, 0, 0, 0], ..Default::default() };
    let t = go(8, xp, n, 9, true);
    println!("{:16} {t:.3} ms, {:.4} ms a megaplace (weight and one plane)", names[8], t / mp);
    // Its words against the CPU's exact sums, after three rounds of the same plane.
    let mut e = device.create_command_encoder(&Default::default());
    e.clear_buffer(&b_acc, 0, None);
    queue.submit([e.finish()]);
    go(8, xp, n, 3, false);
    let dev: Vec<u32> = bytemuck::cast_slice(&read(&b_acc, 0, 17 * n * 4)).to_vec();
    let wd = floats(read(&b_work, u64::from(i_w) * 4, n * 4));
    let mut bad = 0;
    for i in (0..n).step_by(7) {
        let (mut num, mut den, mut sum) = ([0u64; 4], [0u64; 4], 0i64);
        for _ in 0..3 { crate::fold::exact_put(&mut num, &mut den, &mut sum, wd[i], sets[0][i]) }
        let word = |b: &[u64; 4], q: usize| (b[q / 2] >> (32 * (q % 2))) as u32;
        bad += (0..8).filter(|q| dev[q * n + i] != word(&num, *q) || dev[(8 + q) * n + i] != word(&den, *q)).count() + usize::from(dev[16 * n + i] as i32 as i64 != sum);
    }
    println!("  exact words against the CPU's: {bad} differ at every seventh place of {n}");
    // the rule's finish
    let rp = Params { a: [i_ev, i_w, 0, n2 as u32], b: [0, n2 as u32, 0, 1], c: [0, 2, 0, 0], f: [0.0, GATE, rule[2], rule[3]], g: [rule[0], rule[1], strehl_core::pyramid::WEIGHT_LN_MIN, es::LEAST_SCALE], ..Default::default() };
    queue.write_buffer(&b_acc, 0, bytemuck::cast_slice(&plain));
    let mut both = Vec::new();
    for k in [6usize, 7] {
        let t = go(k, rp, n2, 15, false);
        let mut v = floats(read(&b_work, u64::from(i_ev) * 4, n2 * 4));
        v.extend(floats(read(&b_work, u64::from(i_w) * 4, n2 * 4)));
        both.push(v);
        println!("{:16} {t:.3} ms, {:.4} ms a megaplace", names[k], t / (n2 as f64 / 1e6));
    }
    let r = es::Rule::reviewed();
    let mut host = vec![0.0f32; 2 * n2];
    let mut on = 0;
    for i in 0..n2 {
        let mut o = [plain[i], plain[n2 + i]];
        if let Some(g) = r.gains(great[i], GATE) { es::weigh(&slots[i * es::SLOTS * 2..(i + 1) * es::SLOTS * 2], &g, &mut o); on += 1 }
        (host[i], host[n2 + i]) = (o[0], o[1]);
    }
    println!("  against the CPU's own `gains` and `weigh`: engine's kernel {} and the one source {} of {} values differ; the rule acts at {:.0} % of places", differ(&both[0], &host), differ(&both[1], &host), 2 * n2, 100.0 * on as f64 / n2 as f64);
    // quotients
    let mut total = [0u64; 2];
    let rounds = 64u32;
    for q in 0..rounds {
        queue.write_buffer(&b_stats, 0, &[0u8; 64]);
        go(9, Params { a: [16_000_000, q.wrapping_mul(0x9E37_79B9), 0, 0], ..Default::default() }, 16_000_000, 1, false);
        let s: Vec<u32> = bytemuck::cast_slice(&read(&b_stats, 0, 8)).to_vec();
        total[0] += u64::from(s[0]);
        total[1] += u64::from(s[1]);
    }
    println!("quotients of {} million made pairs: the f32 road differs from f64 at {}; the driver's own quotient at {}", 16 * rounds, total[0], total[1]);
}
