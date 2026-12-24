//! The same plan on the graphics card. Point steps are printed as one shader a cluster; numbers and
//! handles are data, so turning a handle builds nothing. The gathers are fixed shaders.
use crate::cpu::{Inputs, value};
use crate::graph::{Bin, Cluster, Graph, Op, Plan, Rect, Un, Unit, dims};
use anyhow::{Context, Result};
use serde_json::{Value, json};
use std::collections::HashMap;
use std::fmt::Write;
use std::rc::Rc;
use std::time::Instant;
use wgpu::util::DeviceExt;

type Held = Rc<wgpu::Buffer>;

pub struct Device {
    device: wgpu::Device,
    queue: wgpu::Queue,
    pipes: HashMap<String, Rc<wgpu::ComputePipeline>>,
    /// Pictures and planes stay on the card between questions.
    sources: HashMap<(u64, usize, usize), Held>,
    pool: HashMap<u64, Vec<Held>>,
    stamps: wgpu::QuerySet,
    stamp_out: wgpu::Buffer,
}

const HEAD: &str = "
fn hold(i: i32, n: i32) -> i32 { return clamp(i, 0, n - 1); }
fn lb2(x: f32) -> f32 { return log2(max(x, 1.17549435e-38)); }
fn power(x: f32, y: f32) -> f32 { if (x > 0.0) { return exp2(y * log2(x)); } return 0.0; }
";
const TAPS: &str = "const K = array<f32, 5>(0.0625, 0.25, 0.375, 0.25, 0.0625);\n";

fn shader(loads: usize, outs: usize, inout: bool, body: &str) -> String {
    let mut s = String::from(HEAD);
    s.push_str("@group(0) @binding(0) var<storage, read> k: array<f32>;\n@group(0) @binding(1) var<storage, read> m: array<i32>;\n");
    for i in 0..loads { let _ = writeln!(s, "@group(0) @binding({}) var<storage, read> f{i}: array<f32>;", 2 + i); }
    for i in 0..outs { let _ = writeln!(s, "@group(0) @binding({}) var<storage, read_write> o{i}: array<f32>;", 2 + loads + i); }
    let _ = inout;
    let _ = write!(s, "@compute @workgroup_size(16, 16)\nfn main(@builtin(global_invocation_id) id: vec3<u32>) {{\nlet x = i32(id.x); let y = i32(id.y);\nif (x >= m[0] || y >= m[1]) {{ return; }}\nlet i = y * m[0] + x;\n{body}}}\n");
    s
}

struct Job { text: String, k: Vec<f32>, m: Vec<i32>, loads: Vec<Held>, outs: Vec<Held>, w: usize, h: usize }

impl Device {
    pub fn new() -> Result<Device> {
        let mut desc = wgpu::InstanceDescriptor::new_without_display_handle();
        desc.backends = wgpu::Backends::VULKAN;
        let instance = wgpu::Instance::new(desc);
        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions { power_preference: wgpu::PowerPreference::HighPerformance, ..Default::default() }))?;
        let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            label: None,
            required_features: wgpu::Features::TIMESTAMP_QUERY,
            required_limits: adapter.limits(),
            experimental_features: wgpu::ExperimentalFeatures::disabled(),
            memory_hints: wgpu::MemoryHints::Performance,
            trace: wgpu::Trace::Off,
        }))?;
        let stamps = device.create_query_set(&wgpu::QuerySetDescriptor { label: None, ty: wgpu::QueryType::Timestamp, count: 2 });
        let stamp_out = device.create_buffer(&wgpu::BufferDescriptor { label: None, size: 16, usage: wgpu::BufferUsages::QUERY_RESOLVE | wgpu::BufferUsages::COPY_SRC, mapped_at_creation: false });
        Ok(Device { device, queue, pipes: HashMap::new(), sources: HashMap::new(), pool: HashMap::new(), stamps, stamp_out })
    }

    fn take(&mut self, n: usize) -> Held {
        let bytes = (n.max(4) * 4) as u64;
        self.pool.get_mut(&bytes).and_then(Vec::pop).unwrap_or_else(|| Rc::new(self.device.create_buffer(&wgpu::BufferDescriptor {
            label: None, size: bytes, usage: wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::COPY_SRC | wgpu::BufferUsages::COPY_DST, mapped_at_creation: false,
        })))
    }
    fn source(&mut self, key: (u64, usize, usize), v: &[f32]) -> Held {
        self.sources.entry(key).or_insert_with(|| Rc::new(self.device.create_buffer_init(&wgpu::util::BufferInitDescriptor { label: None, contents: bytemuck::cast_slice(v), usage: wgpu::BufferUsages::STORAGE }))).clone()
    }

    pub fn run(&mut self, g: &Graph, p: &Plan, inp: &Inputs, ids: &[u64]) -> Result<(Vec<(Rect, Vec<f32>)>, Value)> {
        let t0 = Instant::now();
        let built_before = self.pipes.len();
        let mut vals: Vec<Option<(Rect, Held)>> = vec![None; g.nodes.len()];
        let mut jobs: Vec<Job> = vec![];
        for (k, (before, each)) in p.passes.iter().enumerate() {
            for u in before { let j = self.job(u, g, p, inp, ids, 0, &mut vals); jobs.push(j); }
            if each.is_empty() { continue; }
            for z in 0..inp.planes.len() {
                for u in each { let j = self.job(u, g, p, inp, ids, z, &mut vals); jobs.push(j); }
                for &i in &p.over[k + 1] {
                    let r = p.rects[i as usize].unwrap();
                    let node = g.nodes[i as usize].op;
                    if z == 0 { let b = self.take(r.n()); vals[i as usize] = Some((r, b)); }
                    let (q, b) = vals[node.args().0[0] as usize].clone().context("nothing to sum")?;
                    let how = if matches!(node, Op::OverMax(_)) { "max(o0[i], v)" } else { "o0[i] + v" };
                    jobs.push(Job {
                        text: shader(1, 1, true, &format!("let v = f0[(y + m[4]) * m[2] + x + m[3]];\nif (m[5] == 0) {{ o0[i] = v; }} else {{ o0[i] = {how}; }}\n")),
                        k: vec![0.0], m: vec![r.w() as i32, r.h() as i32, q.w() as i32, r.x0 - q.x0, r.y0 - q.y0, z as i32],
                        loads: vec![b], outs: vec![vals[i as usize].as_ref().unwrap().1.clone()], w: r.w(), h: r.h(),
                    });
                }
            }
        }
        // Texts to pipelines: only those not seen before.
        for j in &jobs {
            if !self.pipes.contains_key(&j.text) {
                let module = self.device.create_shader_module(wgpu::ShaderModuleDescriptor { label: None, source: wgpu::ShaderSource::Wgsl(j.text.as_str().into()) });
                let pipe = self.device.create_compute_pipeline(&wgpu::ComputePipelineDescriptor { label: None, layout: None, module: &module, entry_point: Some("main"), compilation_options: Default::default(), cache: None });
                self.pipes.insert(j.text.clone(), Rc::new(pipe));
            }
        }
        let ready = t0.elapsed().as_secs_f64() * 1e3;
        let mut e = self.device.create_command_encoder(&Default::default());
        {
            let mut pass = e.begin_compute_pass(&wgpu::ComputePassDescriptor { label: None, timestamp_writes: Some(wgpu::ComputePassTimestampWrites { query_set: &self.stamps, beginning_of_pass_write_index: Some(0), end_of_pass_write_index: Some(1) }) });
            for j in &jobs {
                let pipe = &self.pipes[&j.text];
                let data = |v: &[u8]| self.device.create_buffer_init(&wgpu::util::BufferInitDescriptor { label: None, contents: v, usage: wgpu::BufferUsages::STORAGE });
                let (kb, mb) = (data(bytemuck::cast_slice(&j.k)), data(bytemuck::cast_slice(&j.m)));
                let all: Vec<&wgpu::Buffer> = [&kb, &mb].into_iter().chain(j.loads.iter().map(|b| &**b)).chain(j.outs.iter().map(|b| &**b)).collect();
                // A shader that leaves its numbers unread has no such binding.
                let used = |i: usize| (i != 0 || j.text.contains("k[")) && (i != 1 || j.text.contains("m["));
                let bind = self.device.create_bind_group(&wgpu::BindGroupDescriptor {
                    label: None, layout: &pipe.get_bind_group_layout(0),
                    entries: &all.iter().enumerate().filter(|(i, _)| used(*i)).map(|(i, b)| wgpu::BindGroupEntry { binding: i as u32, resource: b.as_entire_binding() }).collect::<Vec<_>>(),
                });
                pass.set_pipeline(pipe);
                pass.set_bind_group(0, &bind, &[]);
                pass.dispatch_workgroups(j.w.div_ceil(16) as u32, j.h.div_ceil(16) as u32, 1);
            }
        }
        e.resolve_query_set(&self.stamps, 0..2, &self.stamp_out, 0);
        let outs: Vec<(Rect, Held)> = g.outs.iter().map(|&o| vals[o as usize].clone().expect("an output was not made")).collect();
        let total: u64 = outs.iter().map(|(r, _)| r.n() as u64 * 4).sum();
        let back = self.device.create_buffer(&wgpu::BufferDescriptor { label: None, size: total + 16, usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST, mapped_at_creation: false });
        let mut at = 0;
        for (r, b) in &outs { let n = r.n() as u64 * 4; e.copy_buffer_to_buffer(b, 0, &back, at, n); at += n; }
        e.copy_buffer_to_buffer(&self.stamp_out, 0, &back, total, 16);
        self.queue.submit([e.finish()]);
        back.slice(..).map_async(wgpu::MapMode::Read, |_| ());
        self.device.poll(wgpu::PollType::wait_indefinitely())?;
        let seen = back.slice(..).get_mapped_range().map_err(|e| anyhow::anyhow!("{e:?}"))?.to_vec();
        let mut at = 0;
        let fields = outs.iter().map(|(r, _)| { let n = r.n() * 4; let v = bytemuck::cast_slice(&seen[at..at + n]).to_vec(); at += n; (*r, v) }).collect();
        let t: Vec<u64> = seen[at..].chunks_exact(8).map(|c| u64::from_le_bytes(c.try_into().unwrap())).collect();
        let ms = t[1].saturating_sub(t[0]) as f64 * f64::from(self.queue.get_timestamp_period()) / 1e6;
        drop(outs);
        let count = jobs.len();
        drop(jobs);
        // A sum's buffer is held at one step; buffers no step holds go back to be used again.
        for b in vals.into_iter().flatten().map(|v| v.1) {
            if !self.sources.values().any(|s| Rc::ptr_eq(s, &b)) { let n = b.size(); self.pool.entry(n).or_default().push(b); }
        }
        Ok((fields, json!({"shaders_built": self.pipes.len() - built_before, "dispatches": count, "ready_ms": ready, "device_ms": ms, "all_ms": t0.elapsed().as_secs_f64() * 1e3})))
    }

    fn job(&mut self, u: &Unit, g: &Graph, p: &Plan, inp: &Inputs, ids: &[u64], z: usize, vals: &mut [Option<(Rect, Held)>]) -> Job {
        match u {
            Unit::Points(c) => self.points(c, g, inp, ids, z, vals),
            Unit::Gather(i) => {
                let r = p.rects[*i as usize].unwrap();
                let node = &g.nodes[*i as usize];
                let [a, dx, dy] = node.op.args().0;
                let whole = |i: u32| dims(inp.w, inp.h, inp.base + g.nodes[i as usize].grid as usize);
                let (q, f) = vals[a as usize].clone().expect("a gather's field is missing");
                let d = if matches!(node.op, Op::Grow(_)) { whole(*i) } else { whole(a) };
                let mut m = vec![r.w() as i32, r.h() as i32, r.x0, r.y0, q.x0, q.y0, q.w() as i32, d[0] as i32, d[1] as i32];
                let mut k = vec![0.0];
                let mut loads = vec![f];
                let read = "f0[(sy - m[5]) * m[6] + sx - m[4]]";
                let body = match node.op {
                    Op::Shrink(_) | Op::Soften(_) => {
                        let s = if matches!(node.op, Op::Shrink(_)) { 2 } else { 1 };
                        format!("var acc = 0.0;\nfor (var v = 0; v < 5; v++) {{ let sy = hold({s} * (m[3] + y) + v - 2, m[8]); for (var u = 0; u < 5; u++) {{ let sx = hold({s} * (m[2] + x) + u - 2, m[7]); acc += K[v] * K[u] * {read}; }} }}\no0[i] = acc;\n")
                    }
                    Op::Grow(_) => format!("var acc = 0.0; var sum = 0.0;\nfor (var v = 0; v < 5; v++) {{ let ty = hold(m[3] + y + v - 2, m[8]); if (ty % 2 != 0) {{ continue; }} let sy = ty / 2; for (var u = 0; u < 5; u++) {{ let tx = hold(m[2] + x + u - 2, m[7]); if (tx % 2 != 0) {{ continue; }} let sx = tx / 2; let w = K[v] * K[u]; acc += w * {read}; sum += w; }} }}\no0[i] = acc / sum;\n"),
                    Op::Most(_, n) | Op::Least(_, n) => {
                        m.push(i32::from(n));
                        let (start, f) = if matches!(node.op, Op::Most(..)) { ("-3e38", "max") } else { ("3e38", "min") };
                        format!("var acc = {start};\nfor (var v = -m[9]; v <= m[9]; v++) {{ let sy = hold(m[3] + y + v, m[8]); for (var u = -m[9]; u <= m[9]; u++) {{ let sx = hold(m[2] + x + u, m[7]); acc = {f}(acc, {read}); }} }}\no0[i] = acc;\n")
                    }
                    Op::At(.., reach) => {
                        k = vec![f32::from(reach)];
                        let mut by = String::new();
                        for (n, x) in [("bx", dx), ("by", dy)] {
                            if g.nodes[x as usize].constant {
                                let _ = writeln!(by, "let {n} = clamp(k[{}], -k[0], k[0]);", k.len());
                                k.push(value(g, x, inp.handles, false));
                            } else {
                                let (q, b) = vals[x as usize].clone().expect("a move's field is missing");
                                let (j, o) = (loads.len(), m.len());
                                m.extend([q.w() as i32, r.x0 - q.x0, r.y0 - q.y0]);
                                loads.push(b);
                                let _ = writeln!(by, "let {n} = clamp(f{j}[(y + m[{}]) * m[{o}] + x + m[{}]], -k[0], k[0]);", o + 2, o + 1);
                            }
                        }
                        format!("{by}let px = f32(m[2] + x) + bx; let py = f32(m[3] + y) + by;\nlet fx = floor(px); let fy = floor(py); let wx = cubic(px - fx); let wy = cubic(py - fy);\nvar acc = 0.0;\nfor (var v = 0; v < 4; v++) {{ let sy = hold(i32(fy) + v - 1, m[8]); for (var u = 0; u < 4; u++) {{ let sx = hold(i32(fx) + u - 1, m[7]); acc += wx[u] * wy[v] * {read}; }} }}\no0[i] = acc;\n")
                    }
                    _ => unreachable!(),
                };
                let extra = if matches!(node.op, Op::At(..)) { "fn cubic(t: f32) -> vec4<f32> { let a = t * t; let b = a * t; return 0.5 * vec4<f32>(-t + 2.0 * a - b, 2.0 - 5.0 * a + 3.0 * b, t + 4.0 * a - 3.0 * b, b - a); }\n" } else { TAPS };
                let out = vals[*i as usize].take().filter(|(have, _)| *have == r).map_or_else(|| self.take(r.n()), |v| v.1);
                vals[*i as usize] = Some((r, out.clone()));
                Job { text: format!("{extra}{}", shader(loads.len(), 1, false, &body)), k, m, loads, outs: vec![out], w: r.w(), h: r.h() }
            }
        }
    }

    fn points(&mut self, c: &Cluster, g: &Graph, inp: &Inputs, ids: &[u64], z: usize, vals: &mut [Option<(Rect, Held)>]) -> Job {
        let r = c.rect;
        let mut m = vec![r.w() as i32, r.h() as i32, r.x0, r.y0];
        let mut k = vec![(1usize << (inp.base + c.grid as usize)) as f32, z as f32];
        let mut loads: Vec<Held> = vec![];
        let mut name: HashMap<u32, String> = HashMap::new();
        let mut body = String::new();
        let load = |body: &mut String, m: &mut Vec<i32>, loads: &mut Vec<Held>, i: u32, b: Held, wide: usize, dx: i32, dy: i32| {
            let _ = writeln!(body, "let v{i} = f{}[(y + m[{}]) * m[{}] + x + m[{}]];", loads.len(), m.len() + 2, m.len(), m.len() + 1);
            m.extend([wide as i32, dx, dy]);
            loads.push(b);
        };
        for &i in &c.steps {
            let node = &g.nodes[i as usize];
            let (a, n) = node.op.args();
            for &x in &a[..n] {
                if name.contains_key(&x) { continue; }
                if g.nodes[x as usize].constant {
                    let _ = writeln!(body, "let v{x} = k[{}];", k.len());
                    k.push(value(g, x, inp.handles, false));
                } else {
                    let (q, b) = vals[x as usize].clone().expect("a field is missing");
                    load(&mut body, &mut m, &mut loads, x, b, q.w(), r.x0 - q.x0, r.y0 - q.y0);
                }
                name.insert(x, format!("v{x}"));
            }
            let v = |j: usize| format!("v{}", a[j]);
            let e = match node.op {
                Op::S(s) => {
                    let (data, d) = inp.sources[s as usize];
                    let b = self.source((ids[s as usize], inp.base, 0), data);
                    load(&mut body, &mut m, &mut loads, i, b, d[0], r.x0, r.y0);
                    name.insert(i, format!("v{i}"));
                    continue;
                }
                Op::P(s) => {
                    let data = inp.planes[z][s as usize];
                    let b = self.source((data.as_ptr() as u64, z, 1 + s as usize), data);
                    load(&mut body, &mut m, &mut loads, i, b, inp.w, r.x0, r.y0);
                    name.insert(i, format!("v{i}"));
                    continue;
                }
                Op::Z => "k[1]".into(),
                Op::X => "(f32(m[2] + x) + 0.5) * k[0]".into(),
                Op::Y => "(f32(m[3] + y) + 0.5) * k[0]".into(),
                Op::Un(o, _) => match o {
                    Un::Neg => format!("-{}", v(0)),
                    Un::Abs => format!("abs({})", v(0)),
                    Un::Exp2 => format!("exp2(clamp({}, -126.0, 127.0))", v(0)),
                    Un::Log2 => format!("lb2({})", v(0)),
                    Un::Sqrt => format!("sqrt(max({}, 0.0))", v(0)),
                    Un::Exp => format!("exp({})", v(0)),
                    Un::Not => format!("1.0 - {}", v(0)),
                    Un::Floor => format!("floor({})", v(0)),
                },
                Op::Bin(o, ..) => match o {
                    Bin::Add => format!("{} + {}", v(0), v(1)),
                    Bin::Sub => format!("{} - {}", v(0), v(1)),
                    Bin::Mul | Bin::And => format!("{} * {}", v(0), v(1)),
                    Bin::Div => format!("{} / {}", v(0), v(1)),
                    Bin::Min => format!("min({}, {})", v(0), v(1)),
                    Bin::Max => format!("max({}, {})", v(0), v(1)),
                    Bin::Pow => format!("power({}, {})", v(0), v(1)),
                    Bin::Gt => format!("select(0.0, 1.0, {} > {})", v(0), v(1)),
                    Bin::Ge => format!("select(0.0, 1.0, {} >= {})", v(0), v(1)),
                },
                Op::Sel(..) => format!("select({}, {}, {} != 0.0)", v(2), v(1), v(0)),
                _ => unreachable!(),
            };
            let _ = writeln!(body, "let v{i} = {e};");
            name.insert(i, format!("v{i}"));
        }
        let mut outs = vec![];
        for (j, &o) in c.outs.iter().enumerate() {
            let _ = writeln!(body, "o{j}[i] = v{o};");
            // The next plane writes over the last one's.
            let b = vals[o as usize].take().filter(|(have, _)| *have == r).map_or_else(|| self.take(r.n()), |v| v.1);
            vals[o as usize] = Some((r, b.clone()));
            outs.push(b);
        }
        Job { text: shader(loads.len(), outs.len(), false, &body), k, m, loads, outs, w: r.w(), h: r.h() }
    }
}
