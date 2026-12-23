//! Probe for `docs/proposals/agent-toolbox-2/ledger.md`. Reads a master and a
//! recipe, changes nothing on disk but its own output folder.
//!
//!   reach  <master> <recipe>            how far one local edit reaches
//!   pin    <master> <recipe>            where Relief's reach comes from
//!   replay <master> <recipe>            cost of a region with N entries, and of one left out
//!   places <old> <new> <recipe> <csv>   how two engines differ at N places
//!   class  <master> <recipe> <out>      class map of the finished picture
use anyhow::{Result, bail};
use rayon::prelude::*;
use sha2::{Digest, Sha256};
use std::{path::Path, time::Instant};
use strehl_edit::{
    Adjustments, DevelopmentRecipe, Heal, LinearImage, RegionAdjustment, RegionShape, load_tiff,
};

const TILE: usize = 64;

fn recipe(path: &str) -> Result<DevelopmentRecipe> {
    Ok(serde_json::from_slice(&std::fs::read(path)?)?)
}

/// Pixels that differ between two renders: inside the box, outside it, the
/// largest difference outside in 16-bit codes, and the farthest one.
fn compare(a: &[u16], b: &[u16], w: usize, bx: [i64; 4]) -> (usize, usize, u32, i64) {
    a.par_chunks(w * 3)
        .zip(b.par_chunks(w * 3))
        .enumerate()
        .map(|(y, (ra, rb))| {
            let (mut inside, mut outside, mut max, mut far) = (0, 0, 0u32, 0i64);
            for x in 0..w {
                let d = (0..3)
                    .map(|c| u32::from(ra[x * 3 + c].abs_diff(rb[x * 3 + c])))
                    .max()
                    .unwrap();
                if d == 0 {
                    continue;
                }
                let (xi, yi) = (x as i64, y as i64);
                let dx = (bx[0] - xi).max(xi - bx[2]).max(0);
                let dy = (bx[1] - yi).max(yi - bx[3]).max(0);
                if dx == 0 && dy == 0 {
                    inside += 1;
                } else {
                    outside += 1;
                    max = max.max(d);
                    far = far.max(dx.max(dy));
                }
            }
            (inside, outside, max, far)
        })
        .reduce(
            || (0, 0, 0, 0),
            |p, q| (p.0 + q.0, p.1 + q.1, p.2.max(q.2), p.3.max(q.3)),
        )
}

fn heal_box(h: &Heal, w: u32, height: u32) -> [i64; 4] {
    let (w, hh) = (f64::from(w), f64::from(height));
    [
        ((f64::from(h.center[0]) - f64::from(h.radius[0])) * w).floor() as i64,
        ((f64::from(h.center[1]) - f64::from(h.radius[1])) * hh).floor() as i64,
        ((f64::from(h.center[0]) + f64::from(h.radius[0])) * w).ceil() as i64,
        ((f64::from(h.center[1]) + f64::from(h.radius[1])) * hh).ceil() as i64,
    ]
}

fn say(name: &str, r: (usize, usize, u32, i64), px: usize) {
    println!(
        "{name:<46} inside {:>9}  outside {:>9} ({:>6.2} %)  max outside {:>6} of 65535  farthest {:>5} px",
        r.0,
        r.1,
        100.0 * r.1 as f64 / px as f64,
        r.2,
        r.3
    );
}

/// The brightest 64 px tile of the subject's middle: where the dye goes.
fn dye_place(image: &LinearImage) -> [usize; 2] {
    let (w, h) = (image.width as usize, image.height as usize);
    let mut best = (0.0f32, [w / 2, h / 2]);
    for ty in (h / 4..3 * h / 4).step_by(TILE) {
        for tx in (w / 4..3 * w / 4).step_by(TILE) {
            let mut sum = 0.0;
            for y in ty..ty + TILE {
                for x in tx..tx + TILE {
                    sum += image.pixels[(y * w + x) * 3 + 1].min(1.0);
                }
            }
            if sum > best.0 {
                best = (sum, [tx, ty]);
            }
        }
    }
    best.1
}

fn reach(master: &str, recipe_path: &str) -> Result<()> {
    let mut image = load_tiff(Path::new(master))?;
    let (w, h) = (image.width, image.height);
    let px = w as usize * h as usize;
    let mut base = recipe(recipe_path)?;
    base.relief = 0.0;
    println!("master {w} x {h}, heals in the recipe {}", base.heals.len());

    // Control: the same recipe twice is the same picture.
    let a = image.render_sdr16(&base)?;
    let b = image.render_sdr16(&base)?;
    say("control: same recipe twice", compare(&a, &b, w as usize, [0, 0, -1, -1]), px);

    // 1. One heal taken out of the list, without and with Relief.
    let place = dye_place(&image);
    let heal = base.heals.first().cloned().unwrap_or(Heal {
        center: [
            (place[0] as f32 + 32.0) / w as f32,
            (place[1] as f32 + 32.0) / h as f32,
        ],
        radius: [40.0 / w as f32, 40.0 / h as f32],
        source_offset: [100.0 / w as f32, 0.0],
        enabled: true,
    });
    let own = !base.heals.is_empty();
    for relief in [0.0f32, 1.0] {
        let mut on = base.clone();
        on.relief = relief;
        if !own {
            on.heals.push(heal.clone());
        }
        let mut off = on.clone();
        off.heals.remove(0);
        let x = image.render_sdr16(&on)?;
        let y = image.render_sdr16(&off)?;
        say(
            &format!("one heal on/off, Relief {relief}"),
            compare(&x, &y, w as usize, heal_box(&heal, w, h)),
            px,
        );
        if relief == 1.0 {
            std::fs::write("reach-heal-relief.txt", field_text(&x, &y, w as usize, h as usize))?;
        }
    }

    // 2. A region's tone, without and with Relief.
    let shape = RegionShape::Rectangle {
        min: [place[0] as f32 / w as f32, place[1] as f32 / h as f32],
        max: [(place[0] + 256) as f32 / w as f32, (place[1] + 256) as f32 / h as f32],
    };
    let rb = [
        place[0] as i64 - 1,
        place[1] as i64 - 1,
        place[0] as i64 + 257,
        place[1] as i64 + 257,
    ];
    for relief in [0.0f32, 1.0] {
        let mut off = base.clone();
        off.relief = relief;
        let mut on = off.clone();
        on.regions.push(RegionAdjustment {
            id: "probe".into(),
            name: "probe".into(),
            note: String::new(),
            shape: shape.clone(),
            feather: 0.2,
            enabled: true,
            adjustments: Adjustments { exposure: 0.5, ..Default::default() },
            source_range: None,
        });
        let x = image.render_sdr16(&on)?;
        let y = image.render_sdr16(&off)?;
        say(
            &format!("one region +0.5 stop, Relief {relief}"),
            compare(&x, &y, w as usize, rb),
            px,
        );
    }

    // 3. The dye: change the samples under a 64 px patch, as a generated or
    // retouched patch would, and see which finished pixels move.
    let dyed = |image: &LinearImage| -> Result<LinearImage> {
        let mut d = image.clone();
        for y in place[1]..place[1] + TILE {
            for x in place[0]..place[0] + TILE {
                let i = (y * w as usize + x) * 3;
                for c in 0..3 {
                    d.pixels[i + c] = d.pixels[i + c] * 1.5 + 0.05;
                }
            }
        }
        Ok(d)
    };
    let db = [
        place[0] as i64,
        place[1] as i64,
        (place[0] + TILE - 1) as i64,
        (place[1] + TILE - 1) as i64,
    ];
    let undyed: Vec<(String, Vec<u16>)> = {
        let mut arms = Vec::new();
        for (name, glints, relief) in [
            ("dye, the recipe as it is", 1.0f32, 0.0f32),
            ("dye, glints 0.8", 0.8, 0.0),
            ("dye, Relief 1", 1.0, 1.0),
        ] {
            let mut r = base.clone();
            if glints != 1.0 {
                r.glints = Some(glints);
            }
            r.relief = relief;
            arms.push((name.to_string(), image.render_sdr16(&r)?));
        }
        arms
    };
    let d = dyed(&image)?;
    image.pixels = Vec::new();
    for (name, before) in undyed {
        let mut r = base.clone();
        if name.contains("glints") {
            r.glints = Some(0.8);
        }
        r.relief = if name.contains("Relief") { 1.0 } else { 0.0 };
        let after = d.render_sdr16(&r)?;
        say(&name, compare(&before, &after, w as usize, db), px);
    }
    Ok(())
}

/// Largest change per 64 px tile, a small map for the record.
fn field_text(a: &[u16], b: &[u16], w: usize, h: usize) -> String {
    let (tw, th) = (w.div_ceil(TILE), h.div_ceil(TILE));
    let mut hist = std::collections::BTreeMap::new();
    for ty in 0..th {
        for tx in 0..tw {
            let mut m = 0u16;
            for y in ty * TILE..((ty + 1) * TILE).min(h) {
                for x in tx * TILE..((tx + 1) * TILE).min(w) {
                    for c in 0..3 {
                        let i = (y * w + x) * 3 + c;
                        m = m.max(a[i].abs_diff(b[i]));
                    }
                }
            }
            *hist.entry(m).or_insert(0usize) += 1;
        }
    }
    let mut s = String::from("largest change in a tile (16-bit codes), tiles\n");
    for (k, v) in hist {
        s += &format!("{k}\t{v}\n");
    }
    s
}

fn replay(master: &str, recipe_path: &str) -> Result<()> {
    let image = load_tiff(Path::new(master))?;
    let (w, h) = (image.width as f32, image.height as f32);
    let mut base = recipe(recipe_path)?;
    base.relief = 0.0;
    let place = dye_place(&image);
    let half = [512.0 / w, 512.0 / h];
    let min = [place[0] as f32 / w, place[1] as f32 / h];
    let max = [min[0] + half[0], min[1] + half[1]];
    let time = |r: &DevelopmentRecipe| -> Result<f64> {
        let mut best = f64::MAX;
        for _ in 0..7 {
            let t = Instant::now();
            std::hint::black_box(image.render_region_sdr8(r, min, max, 512)?);
            best = best.min(t.elapsed().as_secs_f64() * 1e3);
        }
        Ok(best)
    };
    time(&base)?;
    for n in [0usize, 1, 10, 32, 64, 125] {
        // Half the entries cover the region, half are elsewhere.
        let mut r = base.clone();
        r.regions.clear();
        r.spatial.retain(|s| s.target_region.is_none());
        for i in 0..n {
            let c = if i % 2 == 0 {
                [min[0] + half[0] * 0.5, min[1] + half[1] * 0.5]
            } else {
                [0.05, 0.05]
            };
            r.regions.push(RegionAdjustment {
                id: format!("e{i}"),
                name: String::new(),
                note: String::new(),
                shape: RegionShape::Ellipse { center: c, radius: [half[0] * 0.4, half[1] * 0.4] },
                feather: 0.4,
                enabled: true,
                adjustments: Adjustments { exposure: 0.02, ..Default::default() },
                source_range: None,
            });
        }
        println!("512 px region, {n:>3} region entries: {:>7.2} ms", time(&r)?);
    }
    // The whole picture, and the hash of its tiles (what a receipt needs).
    let t = Instant::now();
    let full = image.render_sdr16(&base)?;
    println!("whole picture, 16 bit: {:.2} s", t.elapsed().as_secs_f64());
    let t = Instant::now();
    let hashes = tile_hashes(&full, image.width as usize, image.height as usize);
    println!(
        "SHA-256 of {} tiles of {TILE} px: {:.0} ms",
        hashes.len(),
        t.elapsed().as_secs_f64() * 1e3
    );
    // Contracts on every tile, then on one tile.
    let t = Instant::now();
    let black = black_tiles(&full, image.width as usize, image.height as usize);
    println!(
        "ground contract over the whole picture: {} tiles all black, {:.0} ms",
        black,
        t.elapsed().as_secs_f64() * 1e3
    );
    Ok(())
}

fn tiles(w: usize, h: usize) -> Vec<(usize, usize)> {
    (0..h.div_ceil(TILE))
        .flat_map(|y| (0..w.div_ceil(TILE)).map(move |x| (x, y)))
        .collect()
}

fn tile_hashes(p: &[u16], w: usize, h: usize) -> Vec<[u8; 32]> {
    tiles(w, h)
        .into_par_iter()
        .map(|(tx, ty)| {
            let mut s = Sha256::new();
            let mut row = Vec::with_capacity(TILE * 6);
            for y in ty * TILE..((ty + 1) * TILE).min(h) {
                row.clear();
                let x1 = ((tx + 1) * TILE).min(w);
                for v in &p[(y * w + tx * TILE) * 3..(y * w + x1) * 3] {
                    row.extend_from_slice(&v.to_le_bytes());
                }
                s.update(&row);
            }
            s.finalize().into()
        })
        .collect()
}

fn black_tiles(p: &[u16], w: usize, h: usize) -> usize {
    tiles(w, h)
        .into_par_iter()
        .filter(|&(tx, ty)| {
            (ty * TILE..((ty + 1) * TILE).min(h)).all(|y| {
                let x1 = ((tx + 1) * TILE).min(w);
                p[(y * w + tx * TILE) * 3..(y * w + x1) * 3].iter().all(|v| *v == 0)
            })
        })
        .count()
}

/// Two masters of one capture by two engines, one recipe: the finished
/// picture at places on a grid. Box means over 4 px first, so that a change
/// of the finest noise does not count as a change of the picture.
fn places(old: &str, new: &str, recipe_path: &str, csv: &str) -> Result<()> {
    let mut base = recipe(recipe_path)?;
    base.relief = 0.0;
    const SIDE: u32 = 256;
    let render = |path: &str| -> Result<(u32, u32, Vec<Vec<u8>>)> {
        let image = load_tiff(Path::new(path))?;
        let (w, h) = (image.width, image.height);
        let mut out = Vec::new();
        for y in (0..h / SIDE).step_by(2) {
            for x in (0..w / SIDE).step_by(2) {
                let min = [(x * SIDE) as f32 / w as f32, (y * SIDE) as f32 / h as f32];
                let max = [
                    ((x + 1) * SIDE) as f32 / w as f32,
                    ((y + 1) * SIDE) as f32 / h as f32,
                ];
                let (rw, rh, mut p) = image.render_region_sdr8(&base, min, max, 4096)?;
                p.extend_from_slice(&rw.to_le_bytes());
                p.extend_from_slice(&rh.to_le_bytes());
                out.push(p);
            }
        }
        Ok((w, h, out))
    };
    let (w, h, a) = render(old)?;
    let (w2, h2, b) = render(new)?;
    if (w, h) != (w2, h2) {
        bail!("sizes differ: {w} x {h}, {w2} x {h2}");
    }
    let mut text = String::from("x,y,mean_light,p50,p95,p99,max4\n");
    let mut i = 0;
    for y in (0..h / SIDE).step_by(2) {
        for x in (0..w / SIDE).step_by(2) {
            let (pa, pb) = (&a[i], &b[i]);
            i += 1;
            let n = pa.len() - 8;
            let rw = u32::from_le_bytes(pa[n..n + 4].try_into()?) as usize;
            let rh = u32::from_le_bytes(pa[n + 4..n + 8].try_into()?) as usize;
            if pa.len() != pb.len() {
                bail!("patch sizes differ");
            }
            let mut d = Vec::new();
            let mut light = 0.0;
            for by in 0..rh / 4 {
                for bx in 0..rw / 4 {
                    let mut m = 0.0f64;
                    for c in 0..3 {
                        let (mut sa, mut sb) = (0i32, 0i32);
                        for yy in by * 4..by * 4 + 4 {
                            for xx in bx * 4..bx * 4 + 4 {
                                let k = (yy * rw + xx) * 3 + c;
                                sa += i32::from(pa[k]);
                                sb += i32::from(pb[k]);
                            }
                        }
                        m = m.max(f64::from((sa - sb).abs()) / 16.0);
                        light += f64::from(sa) / 48.0;
                    }
                    d.push(m);
                }
            }
            let mean = light / d.len() as f64;
            d.sort_by(f64::total_cmp);
            let q = |p: f64| d[((d.len() - 1) as f64 * p) as usize];
            text += &format!(
                "{},{},{:.2},{:.3},{:.3},{:.3},{:.3}\n",
                x * SIDE,
                y * SIDE,
                mean,
                q(0.5),
                q(0.95),
                q(0.99),
                q(1.0)
            );
        }
    }
    std::fs::write(csv, text)?;
    Ok(())
}

/// Class map of the finished picture, by the stage that last decided a pixel:
/// 0 captured, 1 healed from elsewhere, 2 set to black by the key. Forty
/// heals of the size of the recipe's own are planted on a grid.
fn class(master: &str, recipe_path: &str, out: &str) -> Result<()> {
    let image = load_tiff(Path::new(master))?;
    let (w, h) = (image.width as usize, image.height as usize);
    let mut r = recipe(recipe_path)?;
    r.relief = 0.0;
    let own = r.heals.first().cloned();
    let radius = own.map_or([0.0042, 0.0063], |x| x.radius);
    for i in 0..40 {
        let c = [0.25 + 0.5 * ((i * 7 % 40) as f32 / 40.0), 0.25 + 0.5 * (i as f32 / 40.0)];
        r.heals.push(Heal {
            center: c,
            radius,
            source_offset: [radius[0] * 2.5, 0.0],
            enabled: true,
        });
    }
    let p = image.render_sdr16(&r)?;
    let mut map = vec![0u8; w * h];
    map.par_chunks_mut(w).enumerate().for_each(|(y, line)| {
        for (x, m) in line.iter_mut().enumerate() {
            let i = (y * w + x) * 3;
            let black = p[i] == 0 && p[i + 1] == 0 && p[i + 2] == 0;
            let healed = r.heals.iter().any(|q| {
                let dx = ((x as f32 + 0.5) / w as f32 - q.center[0]) / q.radius[0];
                let dy = ((y as f32 + 0.5) / h as f32 - q.center[1]) / q.radius[1];
                dx.hypot(dy) < 1.0
            });
            *m = if black { 2 } else { u8::from(healed) };
        }
    });
    std::fs::write(format!("{out}/class.raw"), &map)?;
    let bytes: Vec<u8> = p.iter().flat_map(|v| v.to_le_bytes()).collect();
    std::fs::write(format!("{out}/finished16.raw"), bytes)?;
    // The captured pixels under the heals: the same finish without them.
    let mut under = r.clone();
    under.heals.clear();
    let q = image.render_sdr16(&under)?;
    let bytes: Vec<u8> = q.iter().flat_map(|v| v.to_le_bytes()).collect();
    std::fs::write(format!("{out}/captured16.raw"), bytes)?;
    println!("{w} {h}");
    Ok(())
}

/// Where does Relief's reach come from: its two whole-picture numbers (the
/// pivot and the hold), or the filter itself? One heal on and off; the filter
/// is then run on both with the same pivot, which is what a pinned
/// measurement would do.
fn pin(master: &str, recipe_path: &str) -> Result<()> {
    let image = load_tiff(Path::new(master))?;
    let (w, h) = (image.width, image.height);
    let mut on = recipe(recipe_path)?;
    on.relief = 1.0;
    let place = dye_place(&image);
    let heal = on.heals.first().cloned().unwrap_or(Heal {
        center: [(place[0] as f32 + 32.0) / w as f32, (place[1] as f32 + 32.0) / h as f32],
        radius: [40.0 / w as f32, 40.0 / h as f32],
        source_offset: [100.0 / w as f32, 0.0],
        enabled: true,
    });
    if on.heals.is_empty() {
        on.heals.push(heal.clone());
    }
    let mut off = on.clone();
    off.heals.remove(0);
    let (ra, ga) = strehl_edit::relief_gain(&image, &on)?.unwrap();
    let (rb, gb) = strehl_edit::relief_gain(&image, &off)?.unwrap();
    println!(
        "pivot with the heal {:.6}, without {:.6}; hold {:.8}, without {:.8}",
        ra.pivot_log2, rb.pivot_log2, ra.exposure, rb.exposure
    );
    let bx = heal_box(&heal, w, h);
    let far = |i: usize| {
        let (x, y) = ((i % w as usize) as i64, (i / w as usize) as i64);
        (bx[0] - x).max(x - bx[2]).max(bx[1] - y).max(y - bx[3]).max(0)
    };
    let tell = |name: &str, a: &[f32], b: &[f32]| {
        let (mut n, mut f) = (0usize, 0i64);
        let mut worst = [0f64; 5];
        for (i, (x, y)) in a.iter().zip(b).enumerate() {
            let d = far(i);
            if x != y && d > 0 {
                n += 1;
                f = f.max(d);
                let e = 100.0 * (f64::from(*x) / f64::from(*y) - 1.0).abs();
                let k = [64, 256, 1024, 2048].iter().position(|m| d <= *m).unwrap_or(4);
                worst[k] = worst[k].max(e);
            }
        }
        println!(
            "{name:<34} gain moved at {:.2} % of pixels, farthest {f} px; most, in % of light, to 64 / 256 / 1024 / 2048 px and beyond: {:.3} {:.3} {:.3} {:.4} {:.4}",
            100.0 * n as f64 / a.len() as f64, worst[0], worst[1], worst[2], worst[3], worst[4]
        );
    };
    tell("Relief as it is", &ga, &gb);
    let light = |r: &DevelopmentRecipe| -> Vec<f32> {
        strehl_edit::Neighbourhood::new(&image, r)
            .region([0, 0, w, h])
            .chunks(3)
            .map(|v| (0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]).max(1e-6))
            .collect()
    };
    let (a, b) = (light(&on), light(&off));
    let matte: Vec<bool> = b.iter().map(|v| *v > 2e-3).collect();
    let run = |l: &[f32]| -> Result<Vec<f32>> {
        let l: Vec<f32> = l.iter().map(|v| v.log2()).collect();
        let f = strehl_edit::relief_llf(w as usize, h as usize, l.clone(), &matte, ra.beta, rb.pivot_log2)?;
        Ok(f.iter().zip(&l).map(|(f, l)| (f - l).exp2()).collect())
    };
    tell("the filter alone, pivot pinned", &run(&a)?, &run(&b)?);
    Ok(())
}

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let a: Vec<&str> = args.iter().map(String::as_str).collect();
    let t = Instant::now();
    match a[..] {
        ["reach", m, r] => reach(m, r)?,
        ["pin", m, r] => pin(m, r)?,
        ["replay", m, r] => replay(m, r)?,
        ["places", o, n, r, c] => places(o, n, r, c)?,
        ["class", m, r, o] => class(m, r, o)?,
        _ => bail!("reach | pin | replay | places | class"),
    }
    eprintln!("{:.1} s", t.elapsed().as_secs_f64());
    Ok(())
}
