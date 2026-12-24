//! Three questions asked of the kept stack, at the level where the false patches of the beetle come in
//! (level 2, cells of 8 picture px):
//!   fan      the range of light that any monotone rule could give a place: from the darkest to the
//!            brightest plane that no other plane beats in both evidence and contrast;
//!   hunt     does a wide fan point to places where the finished light is wrong?
//!   example  "this place should come from that plane": the smallest contrast floor that does it, and
//!            what the same floor would do everywhere else.
use super::*;

const K: usize = 2;

struct Cell {
    lo: f32,
    hi: f32,
    all: f32,   // brightest over darkest of all planes over the gate, the naive measure
    sharp: f32, // light of the plane of greatest contrast
    at: usize,
    firm: bool,
    out: f32,
}

pub fn run(ctx: &Ctx, a: &[String]) {
    let sizes = &ctx.sizes;
    let (s, count) = (sizes[K], ctx.betas.len());
    let px = s.pixels();
    let nb = sizes.len() - 1;
    let p = ctx.cfg.exponent_at(K, nb);
    let mut ws = Workspace::new(sizes);
    let mut at = vec![[0f32; 3]; px * count];
    for j in 0..count {
        let f = ctx.frame(j, &mut ws);
        at.par_chunks_mut(count)
            .enumerate()
            .for_each(|(i, e)| e[j] = [f.r[K][i], f.c[K][i], f.g[K][i]]);
    }
    // The finished light of the default, on this level's grid.
    let dir = Path::new(&a[0]);
    let n = sizes[0].pixels();
    let dev = planes_of(
        &dir.join(format!("finish3-r{}.f32", a[1])),
        n,
        &SITE_LIFT_SLOTS[1],
    );
    let green: Vec<f32> = (0..n)
        .map(|i| 0.25 * dev.iter().map(|d| d[i]).sum::<f32>())
        .collect();
    let mut gp = Pyramid::zeros(sizes);
    gp.build_gaussian(&green, &mut ws);
    let cells: Vec<Cell> = at
        .par_chunks(count)
        .enumerate()
        .map(|(i, e)| {
            let front = |x: &[f32; 3]| {
                x[0] > 0.0
                    && !e
                        .iter()
                        .any(|y| (y[0] > x[0] && y[1] >= x[1]) || (y[0] >= x[0] && y[1] > x[1]))
            };
            let range = |it: &mut dyn Iterator<Item = f32>| {
                it.fold((f32::MAX, 0f32), |b, g| (b.0.min(g), b.1.max(g)))
            };
            let (lo, hi) = range(&mut e.iter().filter(|x| front(x)).map(|x| x[2]));
            let (l, h) = range(&mut e.iter().filter(|x| x[0] > 0.0).map(|x| x[2]));
            let best = |c: usize| {
                (0..count)
                    .max_by(|a, b| e[*a][c].total_cmp(&e[*b][c]))
                    .unwrap()
            };
            let j = best(1);
            // Firm: contrast is plain, and evidence and contrast point to the same planes.
            let firm = e[j][1] > 0.10 && best(0).abs_diff(j) <= 4;
            Cell {
                lo,
                hi,
                all: h / l.max(1.0),
                sharp: e[j][2],
                at: j,
                firm,
                out: gp.level(K)[i],
            }
        })
        .collect();
    let m = 192 >> K;
    let inner: Vec<usize> = (0..px)
        .filter(|i| {
            i % s.width >= m
                && i % s.width < s.width - m
                && i / s.width >= m
                && i / s.width < s.height - m
        })
        .collect();
    let fan = |c: &Cell| {
        if c.hi > 0.0 {
            (c.hi.max(4.0) / c.lo.max(4.0)).ln()
        } else {
            0.0
        }
    };
    let share = |f: &dyn Fn(&Cell) -> bool| {
        100.0 * inner.iter().filter(|i| f(&cells[**i])).count() as f64 / inner.len() as f64
    };
    println!(
        "level {K}, {} cells inside: fan under 5 % {:.1} %, under 10 % {:.1} %, over 50 % {:.1} %, over 3 times {:.1} %; firm {:.1} %",
        inner.len(),
        share(&|c| fan(c) < 1.05f32.ln()),
        share(&|c| fan(c) < 1.1f32.ln()),
        share(&|c| fan(c) > 1.5f32.ln()),
        share(&|c| fan(c) > 3f32.ln()),
        share(&|c| c.firm)
    );
    // The finished light can leave the fan only through the clamp, the finer levels and the mean.
    println!(
        "   finished light inside the fan, 10 % allowed: {:.1} %",
        share(&|c| c.out.max(4.0) > 0.9 * c.lo.max(4.0) && c.out.max(4.0) < 1.1 * c.hi.max(4.0))
    );
    // Hunt: rank cells by a score, and see how well the wrong ones stand in front.
    let wrong = |c: &Cell| (c.out.max(4.0) / c.sharp.max(4.0)).ln().abs() > 1.5f32.ln();
    let auc = |score: &dyn Fn(usize) -> f32, set: &[usize]| {
        let mut v: Vec<(f32, bool)> = set.iter().map(|i| (score(*i), wrong(&cells[*i]))).collect();
        v.sort_by(|a, b| b.0.total_cmp(&a.0));
        let bad = v.iter().filter(|x| x.1).count() as f64;
        let (mut seen, mut area) = (0f64, 0f64);
        for x in &v {
            if x.1 { seen += 1.0 } else { area += seen }
        }
        let first = v[..v.len() / 100].iter().filter(|x| x.1).count() as f64;
        (
            area / (bad * (v.len() as f64 - bad)),
            bad,
            100.0 * first / (v.len() / 100) as f64,
        )
    };
    // The sharp plane is drawn from the same planes as the fan, so the score is also tried with the cells
    // of a place far away.
    let set: Vec<usize> = inner.iter().copied().filter(|i| cells[*i].firm).collect();
    let far = |i: usize| (i + 61 * s.width + 97) % px;
    for (name, f) in [
        (
            "the fan",
            &(|i: usize| fan(&cells[i])) as &dyn Fn(usize) -> f32,
        ),
        ("brightest over darkest plane", &|i| cells[i].all),
        ("darkness of the finished place", &|i| -cells[i].out),
        ("the fan of another place (control)", &|i| {
            fan(&cells[far(i)])
        }),
    ] {
        let (v, bad, top) = auc(f, &set);
        println!(
            "   wrong by over half in light, firm cells ({bad:.0} of {}): ranked by {name}: area {v:.3}, share wrong in the first 1 % {top:.1} %",
            set.len()
        );
    }
    // Example: the smallest floor that gives a place to its sharp plane.
    let floors = [
        0.01f32, 0.015, 0.02, 0.03, 0.04, 0.06, 0.08, 0.12, 0.16, 0.24,
    ];
    let decide = |i: usize, t: f32| {
        let e = &at[i * count..(i + 1) * count];
        let (mut d, mut g) = (0f32, 0f32);
        for x in e.iter().filter(|x| x[0] > 0.0) {
            let w = power(
                if t > 0.0 {
                    x[0] * ((x[1] - t) / t).clamp(0.0, 1.0)
                } else {
                    x[0]
                },
                p,
            );
            d += w;
            g += w * x[2];
        }
        if d > 0.0 { g / d } else { -1.0 }
    };
    let t0 = Instant::now();
    let now: Vec<f32> = (0..px).into_par_iter().map(|i| decide(i, 0.0)).collect();
    println!(
        "one rule over {px} cells of {count} planes: {:.0} ms on 8 threads, all planes held",
        1000.0 * t0.elapsed().as_secs_f64()
    );
    for pl in a[8..].iter().map(|p| p.split_once(',').unwrap()) {
        let o = |s: &str, i: usize| {
            (s.parse::<usize>().unwrap() / 2 - a[i].parse::<usize>().unwrap()) >> K
        };
        let i = o(pl.1, 5) * s.width + o(pl.0, 4);
        let c = &cells[i];
        let mut line = format!(
            "{},{}: level light now {:.0}, finished {:.0}, plane {} has {:.0}, fan {:.0} to {:.0};",
            pl.0, pl.1, now[i], c.out, c.at, c.sharp, c.lo, c.hi
        );
        match floors
            .iter()
            .find(|t| (decide(i, **t).max(4.0) / c.sharp.max(4.0)).ln().abs() < 1.1f32.ln())
        {
            None => line += " no floor gives it",
            Some(t) => {
                let new: Vec<f32> = inner.par_iter().map(|i| decide(*i, *t)).collect();
                let (mut moved, mut firm, mut near) = (0, 0, 0);
                for (i, n) in inner.iter().zip(&new) {
                    let c = &cells[*i];
                    let off = |v: f32| (v.max(4.0) / c.sharp.max(4.0)).ln().abs();
                    if (n.max(4.0) / now[*i].max(4.0)).ln().abs() > 1.1f32.ln() {
                        moved += 1;
                        if c.firm {
                            firm += 1;
                            near += usize::from(off(*n) < off(now[*i]));
                        }
                    }
                }
                line += &format!(
                    " floor {:.1} % gives {:.0}; it moves {:.1} % of the cells by over 10 %, {firm} of them firm, {near} of those nearer their sharp plane",
                    100.0 * t,
                    decide(i, *t),
                    100.0 * f64::from(moved) / inner.len() as f64
                );
            }
        }
        println!("{line}");
    }
}
