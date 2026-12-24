//! A session that stays open: pictures and planes are read once, then programs are sent as lines of
//! JSON and answered with pixels. Design probe of round 3, scratch only; no product file is touched.
//!
//! In: one JSON object a line on standard input. Out: one JSON object a line on standard output,
//! followed by `bytes` bytes of f32 values, one output after the other.
mod cpu;
mod gpu;
mod graph;

use anyhow::{Context, Result, anyhow, bail, ensure};
use cpu::{Inputs, Store};
use graph::{Bin, Graph, Op, Rect, Un, dims};
use rayon::prelude::*;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::io::{BufRead, Read, Seek, SeekFrom, Write};
use std::path::Path;
use std::time::Instant;

/// A picture at every size: channel values by halving, each the mean of four.
struct Picture {
    w: usize,
    h: usize,
    levels: Vec<Vec<Vec<f32>>>,
    id: u64,
    kept: Option<strehl_edit::LinearImage>,
}
/// One channel on a grid some halvings below the picture's.
struct Small { data: Vec<f32>, level: usize, d: [usize; 2], id: u64 }
struct Planes { w: usize, h: usize, data: Vec<Vec<Vec<f32>>>, id: u64 }

fn halve(a: &[f32], w: usize, h: usize) -> Vec<f32> {
    let [w2, h2] = dims(w, h, 1);
    let mut o = vec![0.0f32; w2 * h2];
    o.par_chunks_mut(w2).enumerate().for_each(|(y, row)| {
        let (p, q) = (2 * y * w, (2 * y + 1).min(h - 1) * w);
        for (x, v) in row.iter_mut().enumerate() {
            let (i, j) = (2 * x, (2 * x + 1).min(w - 1));
            *v = 0.25 * (a[p + i] + a[p + j] + a[q + i] + a[q + j]);
        }
    });
    o
}

fn text<'a>(q: &'a Value, k: &str) -> Result<&'a str> { q[k].as_str().ok_or_else(|| anyhow!("{k} is missing")) }
fn whole(q: &Value, k: &str) -> usize { q[k].as_u64().unwrap_or(0) as usize }
fn rect(v: &Value) -> Result<Rect> {
    let a: Vec<i32> = v.as_array().context("a rectangle is missing")?.iter().map(|x| x.as_i64().unwrap_or(0) as i32).collect();
    ensure!(a.len() == 4 && a[2] > a[0] && a[3] > a[1] && a[0] >= 0 && a[1] >= 0, "a rectangle is [x0, y0, x1, y1]");
    Ok(Rect { x0: a[0], y0: a[1], x1: a[2], y1: a[3] })
}

fn step(v: &Value) -> Result<Op> {
    let a = v.as_array().context("a step is a list")?;
    let n = |i: usize| a.get(i).and_then(Value::as_u64).unwrap_or(0) as u32;
    let name = a[0].as_str().context("a step starts with its name")?;
    Ok(match name {
        "c" => Op::C(a[1].as_f64().context("a number")? as f32),
        "handle" => Op::H(n(1) as u16),
        "source" => Op::S(n(1) as u16),
        "plane" => Op::P(n(1) as u16),
        "z" => Op::Z,
        "x" => Op::X,
        "y" => Op::Y,
        "neg" => Op::Un(Un::Neg, n(1)),
        "abs" => Op::Un(Un::Abs, n(1)),
        "exp2" => Op::Un(Un::Exp2, n(1)),
        "log2" => Op::Un(Un::Log2, n(1)),
        "sqrt" => Op::Un(Un::Sqrt, n(1)),
        "exp" => Op::Un(Un::Exp, n(1)),
        "not" => Op::Un(Un::Not, n(1)),
        "floor" => Op::Un(Un::Floor, n(1)),
        "add" => Op::Bin(Bin::Add, n(1), n(2)),
        "sub" => Op::Bin(Bin::Sub, n(1), n(2)),
        "mul" => Op::Bin(Bin::Mul, n(1), n(2)),
        "div" => Op::Bin(Bin::Div, n(1), n(2)),
        "min" => Op::Bin(Bin::Min, n(1), n(2)),
        "max" => Op::Bin(Bin::Max, n(1), n(2)),
        "pow" => Op::Bin(Bin::Pow, n(1), n(2)),
        "gt" => Op::Bin(Bin::Gt, n(1), n(2)),
        "ge" => Op::Bin(Bin::Ge, n(1), n(2)),
        "and" => Op::Bin(Bin::And, n(1), n(2)),
        "sel" => Op::Sel(n(1), n(2), n(3)),
        "shrink" => Op::Shrink(n(1)),
        "grow" => Op::Grow(n(1)),
        "soften" => Op::Soften(n(1)),
        "most" => Op::Most(n(1), n(2) as u16),
        "least" => Op::Least(n(1), n(2) as u16),
        "at" => Op::At(n(1), n(2), n(3), n(4) as u16),
        "over_sum" => Op::OverSum(n(1)),
        "over_max" => Op::OverMax(n(1)),
        _ => bail!("no step is called {name}"),
    })
}

#[derive(Default)]
struct Session {
    pictures: HashMap<String, Picture>,
    small: HashMap<String, Small>,
    planes: HashMap<String, Planes>,
    store: Store,
    device: Option<gpu::Device>,
    next: u64,
}

fn floats(b: &[u8]) -> Vec<f32> { b.chunks_exact(4).map(|c| f32::from_le_bytes(c.try_into().unwrap())).collect() }

impl Session {
    fn id(&mut self) -> u64 { self.next += 1; self.next.wrapping_mul(0x9e37_79b9_7f4a_7c15) }

    fn open(&mut self, q: &Value) -> Result<Value> {
        let t = Instant::now();
        let image = strehl_edit::load_tiff(Path::new(text(q, "path")?))?;
        let read = t.elapsed().as_secs_f64();
        let (w, h) = (image.width as usize, image.height as usize);
        let full: Vec<Vec<f32>> = (0..3).into_par_iter().map(|c| image.pixels.iter().skip(c).step_by(3).copied().collect()).collect();
        let mut levels = vec![full];
        for l in 1..=whole(q, "levels") {
            let [a, b] = dims(w, h, l - 1);
            let next = levels[l - 1].iter().map(|c| halve(c, a, b)).collect();
            levels.push(next);
        }
        let baseline = serde_json::to_value(image.baseline)?;
        let kept = q["keep"].as_bool().unwrap_or(false).then_some(image);
        let id = self.id();
        self.pictures.insert(text(q, "name")?.into(), Picture { w, h, levels, id, kept });
        Ok(json!({"w": w, "h": h, "baseline": baseline, "read_s": read, "ready_s": t.elapsed().as_secs_f64()}))
    }

    /// A single channel from a file of f32 values, on the grid `level` halvings below a w x h picture.
    fn field(&mut self, q: &Value) -> Result<Value> {
        let (w, h, level) = (whole(q, "w"), whole(q, "h"), whole(q, "level"));
        let d = dims(w, h, level);
        let data = floats(&std::fs::read(text(q, "path")?)?);
        ensure!(data.len() == d[0] * d[1], "the file holds {} values, the grid {d:?}", data.len());
        let id = self.id();
        self.small.insert(text(q, "name")?.into(), Small { data, level, d, id });
        Ok(json!({"d": d}))
    }

    /// Placed planes: each file holds channels one after the other, each `w` x `h`; `crop` keeps a part.
    fn stack(&mut self, q: &Value) -> Result<Value> {
        let (w, h) = (whole(q, "w"), whole(q, "h"));
        let c = rect(&q["crop"])?;
        let channels: Vec<usize> = q["channels"].as_array().context("channels")?.iter().map(|v| v.as_u64().unwrap_or(0) as usize).collect();
        let paths: Vec<&str> = q["paths"].as_array().context("paths")?.iter().filter_map(Value::as_str).collect();
        let data = paths.iter().map(|p| -> Result<Vec<Vec<f32>>> {
            let mut f = std::fs::File::open(p).with_context(|| p.to_string())?;
            channels.iter().map(|&k| {
                let mut out = Vec::with_capacity(c.n());
                f.seek(SeekFrom::Start(((k * h + c.y0 as usize) * w * 4) as u64))?;
                let mut b = vec![0u8; c.h() * w * 4];
                f.read_exact(&mut b)?;
                for row in b.chunks_exact(w * 4) { out.extend(floats(&row[c.x0 as usize * 4..c.x1 as usize * 4])); }
                Ok(out)
            }).collect()
        }).collect::<Result<Vec<_>>>()?;
        let id = self.id();
        let n = data.len();
        self.planes.insert(text(q, "name")?.into(), Planes { w: c.w(), h: c.h(), data, id });
        Ok(json!({"planes": n, "w": c.w(), "h": c.h()}))
    }

    fn run(&mut self, q: &Value) -> Result<(Value, Vec<u8>)> {
        let t0 = Instant::now();
        let ops = q["ops"].as_array().context("ops")?.iter().map(step).collect::<Result<Vec<_>>>()?;
        let outs: Vec<u32> = q["outs"].as_array().context("outs")?.iter().map(|v| v.as_u64().unwrap_or(0) as u32).collect();
        let handles: Vec<f32> = q["handles"].as_array().map(|a| a.iter().map(|v| v.as_f64().unwrap_or(0.0) as f32).collect()).unwrap_or_default();
        let base = whole(q, "zoom");
        if q["fresh"].as_bool().unwrap_or(false) { self.store.clear(); }
        let (mut w, mut h) = (whole(q, "w"), whole(q, "h"));
        let stack = match q["planes"].as_str() { Some(n) => Some(self.planes.get(n).with_context(|| format!("no planes called {n}"))?), None => None };
        if let Some(s) = stack { (w, h) = (s.w, s.h); ensure!(base == 0, "planes are read at their own size"); }
        let mut sources: Vec<(&[f32], [usize; 2])> = vec![];
        let (mut grids, mut ids) = (vec![], vec![]);
        for s in q["sources"].as_array().into_iter().flatten() {
            let name = s[0].as_str().context("a source has a name")?;
            let c = s[1].as_u64().unwrap_or(0) as usize;
            if let Some(p) = self.pictures.get(name) {
                let down = s[2].as_u64().unwrap_or(0) as usize;
                ensure!(base + down < p.levels.len(), "{name} was opened with {} sizes", p.levels.len());
                (w, h) = (p.w, p.h);
                sources.push((&p.levels[base + down][c], dims(p.w, p.h, base + down)));
                grids.push(down as u8);
                ids.push(p.id ^ (c + 4 * down) as u64);
            } else if let Some(f) = self.small.get(name) {
                ensure!(f.level >= base, "{name} is coarser than this size and has to be grown");
                sources.push((&f.data, f.d));
                grids.push((f.level - base) as u8);
                ids.push(f.id);
            } else {
                bail!("nothing is called {name}")
            }
        }
        ensure!(w > 0 && h > 0, "no picture gives this program its size");
        let whole_size = dims(w, h, base);
        let want = match &q["rect"] { Value::Null => Rect { x0: 0, y0: 0, x1: whole_size[0] as i32, y1: whole_size[1] as i32 }, r => rect(r)? };
        ensure!(want.x1 as usize <= whole_size[0] && want.y1 as usize <= whole_size[1], "the rectangle leaves the picture ({whole_size:?})");
        let on_device = q["device"].as_bool().unwrap_or(false);
        let g = Graph::new(ops, outs, &handles, &grids, &ids, stack.map_or(0, |s| s.id), base).map_err(|e| anyhow!(e))?;
        let store = &mut self.store;
        let p = graph::plan(&g, w, h, base, want, |k, r| !on_device && store.get(k, r).is_some());
        let planned = t0.elapsed().as_secs_f64();
        let touched: usize = p.rects.iter().flatten().map(Rect::n).sum();
        let empty = vec![];
        let inp = Inputs {
            w, h, base, sources,
            planes: stack.map_or(&empty, |s| &s.data).iter().map(|c| c.iter().map(|v| &v[..]).collect()).collect(),
            handles: &handles,
            exact: q["exact"].as_bool().unwrap_or(false),
        };
        let mut extra = json!({});
        let fields: Vec<(Rect, Vec<f32>)> = if on_device {
            if self.device.is_none() { self.device = Some(gpu::Device::new()?); }
            let (f, e) = self.device.as_mut().unwrap().run(&g, &p, &inp, &ids)?;
            extra = e;
            f
        } else {
            cpu::run(&g, &p, &inp, store).into_iter().map(|(r, b)| (r, b.0.clone())).collect()
        };
        let ran = t0.elapsed().as_secs_f64();
        let mut bytes = Vec::with_capacity(fields.len() * want.n() * 4);
        for (r, b) in &fields {
            for y in want.y0..want.y1 {
                let at = (y - r.y0) as usize * r.w() + (want.x0 - r.x0) as usize;
                bytes.extend_from_slice(bytemuck::cast_slice(&b[at..at + want.w()]));
            }
        }
        Ok((json!({"w": want.w(), "h": want.h(), "outs": fields.len(), "steps": g.nodes.len(), "found": p.found.len(), "places": touched,
            "plan_ms": planned * 1e3, "run_ms": (ran - planned) * 1e3, "all_ms": t0.elapsed().as_secs_f64() * 1e3, "kept_mb": self.store.bytes() >> 20, "device": extra}), bytes))
    }

    /// The same rectangle by the product's own Develop, for comparison.
    fn develop(&mut self, q: &Value) -> Result<(Value, Vec<u8>)> {
        let p = self.pictures.get(text(q, "name")?).context("no such picture")?;
        let image = p.kept.as_ref().context("open the picture with keep")?;
        let mut recipe: strehl_edit::DevelopmentRecipe = if q["recipe"].is_null() { Default::default() } else { serde_json::from_value(q["recipe"].clone())? };
        recipe.relief = q["relief"].as_f64().unwrap_or(0.0) as f32;
        recipe.validate()?;
        let r = rect(&q["rect"])?;
        let knee = image.srgb_knee();
        let t = Instant::now();
        let mut out = vec![0.0f32; r.n() * 3];
        let n = r.n();
        let gain = strehl_edit::relief_gain(image, &recipe)?;
        let made = t.elapsed().as_secs_f64();
        let prepared = recipe.prepare();
        let staged;
        let source = match &gain {
            None => image,
            Some((_, g)) => {
                let mut s = image.clone();
                s.pixels.par_chunks_mut(3).zip(g.par_iter()).for_each(|(p, g)| for v in p { *v *= g });
                staged = s;
                &staged
            }
        };
        let t = Instant::now();
        let rows: Vec<Vec<[f32; 3]>> = (r.y0..r.y1).into_par_iter().map(|y| (r.x0..r.x1).map(|x| source.display_pixel_prepared(y as usize * p.w + x as usize, &prepared, &knee)).collect()).collect();
        let ms = t.elapsed().as_secs_f64() * 1e3;
        for (i, v) in rows.iter().flatten().enumerate() { for c in 0..3 { out[c * n + i] = v[c]; } }
        let relief = gain.map(|(r, _)| json!({"beta": r.beta, "pivot": r.pivot_log2, "exposure": r.exposure}));
        Ok((json!({"w": r.w(), "h": r.h(), "outs": 3, "run_ms": ms, "limit": knee.limit, "relief": relief, "relief_s": made}), bytemuck::cast_slice(&out).to_vec()))
    }
}

fn main() -> Result<()> {
    let threads = std::env::var("LOOK_THREADS").ok().and_then(|v| v.parse().ok()).unwrap_or(16);
    rayon::ThreadPoolBuilder::new().num_threads(threads).build_global()?;
    let mut s = Session { store: Store::new(1 << 30), ..Default::default() };
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let line = line?;
        if line.trim().is_empty() { continue; }
        let answer = (|| -> Result<(Value, Vec<u8>)> {
            let q: Value = serde_json::from_str(&line)?;
            match text(&q, "cmd")? {
                "open" => Ok((s.open(&q)?, vec![])),
                "field" => Ok((s.field(&q)?, vec![])),
                "stack" => Ok((s.stack(&q)?, vec![])),
                "run" => s.run(&q),
                "develop" => s.develop(&q),
                "drop" => { let n = text(&q, "name")?; s.pictures.remove(n); s.small.remove(n); s.planes.remove(n); Ok((json!({}), vec![])) }
                c => bail!("no command is called {c}"),
            }
        })();
        let (mut head, body) = answer.unwrap_or_else(|e| (json!({"error": format!("{e:#}")}), vec![]));
        head["bytes"] = json!(body.len());
        writeln!(out, "{head}")?;
        out.write_all(&body)?;
        out.flush()?;
    }
    Ok(())
}
