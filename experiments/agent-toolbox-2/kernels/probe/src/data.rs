//! One real placed plane (or many) from a lane's dump, read only.
use std::io::Read;
use strehl_core::pyramid::{LevelSize, Pyramid, Workspace, level_sizes};

pub struct Dump {
    pub dir: String,
    pub region: usize,
    pub w: usize,
    pub h: usize,
    pub beta: Vec<Vec<f32>>,
    pass: usize,
}
impl Dump {
    pub fn open(dir: &str, region: usize, w: usize, h: usize) -> Dump {
        let notes = std::fs::read_to_string(format!("{dir}/notes.txt")).unwrap();
        let frames = |p: usize| {
            notes
                .lines()
                .filter(|l| l.starts_with(&format!("frame pass {p} ")))
                .map(|l| {
                    let b = l.split("beta [").nth(1).unwrap().split(']').next().unwrap();
                    b.split(',').map(|v| v.trim().parse().unwrap()).collect::<Vec<f32>>()
                })
                .collect::<Vec<_>>()
        };
        let pass = if std::path::Path::new(&format!("{dir}/p2-f000-r{region}.f32")).exists() { 2 } else { 1 };
        Dump { dir: dir.into(), region, w, h, beta: frames(pass), pass }
    }
    pub fn planes(&self) -> usize {
        self.beta.len()
    }
    /// The twelve site planes and the luma's noise variance.
    pub fn read(&self, j: usize) -> Vec<Vec<f32>> {
        let name = format!("{}/p{}-f{j:03}-r{}.f32", self.dir, self.pass, self.region);
        let mut f = std::fs::File::open(name).unwrap();
        (0..13)
            .map(|_| {
                let mut o = vec![0.0f32; self.w * self.h];
                f.read_exact(bytemuck::cast_slice_mut(&mut o)).unwrap();
                o
            })
            .collect()
    }
    pub fn sizes(&self) -> Vec<LevelSize> {
        level_sizes(self.w, self.h, 7)
    }
}

/// `pyramid.rs: band_energy`, copied (it is private there).
pub fn band_energy(lv: &[f32], s: LevelSize) -> Vec<f32> {
    const K: [f32; 5] = [0.0625, 0.25, 0.375, 0.25, 0.0625];
    let (w, h) = (s.width, s.height);
    let tap = |c: usize, t: usize, n: usize| (c as isize + t as isize - 2).clamp(0, n as isize - 1) as usize;
    let sq: Vec<f32> = lv.iter().map(|l| l * l).collect();
    let mut col = vec![0.0f32; w * h];
    for y in 0..h {
        for x in 0..w {
            let mut a = 0.0f32;
            for (t, k) in K.iter().enumerate() {
                a += k * sq[y * w + tap(x, t, w)];
            }
            col[y * w + x] = a;
        }
    }
    let mut out = vec![0.0f32; w * h];
    for y in 0..h {
        for (t, k) in K.iter().enumerate() {
            let r = tap(y, t, h) * w;
            for x in 0..w {
                out[y * w + x] += k * col[r + x];
            }
        }
    }
    out
}

/// What the level kernel reads for one plane, at every band.
pub struct Bands {
    pub sizes: Vec<LevelSize>,
    pub energy: Vec<Vec<f32>>,
    pub variance: Pyramid,
    pub luma: Pyramid,
    pub light: Pyramid,
}
pub fn bands(luma: &[f32], variance: &[f32], sizes: &[LevelSize]) -> Bands {
    let mut ws = Workspace::new(sizes);
    let (mut l, mut v, mut g) = (Pyramid::zeros(sizes), Pyramid::zeros(sizes), Pyramid::zeros(sizes));
    l.build(luma, &mut ws);
    v.build_gaussian(variance, &mut ws);
    g.build_gaussian(luma, &mut ws);
    let energy = (0..sizes.len() - 1).map(|k| band_energy(l.level(k), sizes[k])).collect();
    Bands { sizes: sizes.to_vec(), energy, variance: v, luma: l, light: g }
}

/// Median of a few runs, milliseconds, after one that is thrown away.
pub fn time(runs: usize, mut f: impl FnMut()) -> f64 {
    f();
    let mut t: Vec<f64> = (0..runs)
        .map(|_| {
            let s = std::time::Instant::now();
            f();
            s.elapsed().as_secs_f64() * 1e3
        })
        .collect();
    t.sort_by(f64::total_cmp);
    t[runs / 2]
}
