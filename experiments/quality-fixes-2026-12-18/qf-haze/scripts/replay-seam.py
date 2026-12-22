"""Diagnostic seam in strehl-core for haze-replay.rs and the synthetic harness. Not part of the program; run on a clean source, undo with
git checkout. It adds
  - HAZE_BLEND: the device's ensemble maps of the whole picture, given to a crop's finish;
  - arm iii, HAZE_REL=<levels>,<r0>,<k>[,<lo>,<hi>[,<from>[,<stride>[,<to>]]]]: at the named levels (digits; 7 is the base) a plane's weight is multiplied by
    min(1, r/r0)^(k t). r: the plane's evidence at levels <from> (0) to <to> (2), over the greatest of all planes there. t: 0 to 1 as that greatest goes from
    <lo> (2) to <hi> (6) times the noise floor. <stride>: the greatest is taken over every n-th plane only, as the program's preview does;
    With <hi> 0 no reference is needed: the weight is multiplied by max(e, <lo> x floor)^k, e the plane's own fine evidence. The replay still divides by the
    greatest, to stay in f32's range; that divisor is the same for every plane of a place, so it leaves the result as it is (r0 is not used);
  - arm iv, STREHL_HULL=per-level with HAZE_JOINT=shift|part and HAZE_LAMBDA=<k>: the running sums of all planes of a place pulled by one common shift, or each to
    its own range by one common part, when any leaves its range by over k noise sigma.
"""
import pathlib
R = pathlib.Path('C:/strehl-scratch/impl/wt/qf-haze/crates/strehl-core')
p = R / 'src/pyramid.rs'
s = p.read_text(encoding='utf-8')


def sub(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a)
    s = s.replace(a, b)


sub('''/// Whether the reconstruction is confined to the range of values the input
/// frames''', '''/// Diagnostic (lane qf-haze): the ensemble maps to use in place of the computed ones.
pub static HAZE_BLEND: std::sync::OnceLock<Vec<Option<Vec<f32>>>> = std::sync::OnceLock::new();
/// Diagnostic (lane qf-haze): arm iii's setting and its reference, the greatest fine evidence of all planes.
pub static HAZE_REF: std::sync::OnceLock<HazeRel> = std::sync::OnceLock::new();

#[derive(Clone, Debug)]
pub struct HazeRel {
    pub levels: Vec<usize>,
    pub r0: f32,
    pub k: f32,
    pub lo: f32,
    pub hi: f32,
    pub from: usize,
    pub stride: usize,
    pub to: usize,
    pub most: Vec<Vec<f32>>,
}

impl HazeRel {
    pub fn from_env() -> Option<Self> {
        let v = std::env::var("HAZE_REL").ok()?;
        let mut q = v.split(',');
        let levels = q.next()?.chars().map(|c| c.to_digit(10).unwrap() as usize).collect();
        let f: Vec<f32> = q.map(|x| x.trim().parse().unwrap()).collect();
        let at = |i: usize, d: f32| f.get(i).copied().unwrap_or(d);
        Some(Self {
            levels,
            r0: f[0],
            k: f[1],
            lo: at(2, 2.0),
            hi: at(3, 6.0),
            from: at(4, 0.0) as usize,
            stride: at(5, 1.0) as usize,
            to: at(6, 2.0) as usize,
            most: Vec::new(),
        })
    }

    /// Take one plane's evidence into the greatest.
    pub fn take(&mut self, ev: &[Vec<f32>]) {
        if self.most.is_empty() {
            self.most = ev.to_vec();
        } else {
            for (m, e) in self.most.iter_mut().zip(ev) {
                m.iter_mut().zip(e).for_each(|(m, e)| *m = m.max(*e));
            }
        }
    }

    fn weigh(&self, k: usize, gate: f32, ev: &[Vec<f32>], w: &mut [f32]) {
        if !self.levels.contains(&k) {
            return;
        }
        w.par_iter_mut()
            .zip(&ev[k])
            .zip(&self.most[k])
            .for_each(|((w, e), m)| {
                if self.hi <= 0.0 {
                    let low = self.lo * gate;
                    *w *= (e.max(low) / m.max(low)).clamp(1e-4, 1.0).powf(self.k);
                    return;
                }
                let t = ((m / gate - self.lo) / (self.hi - self.lo)).clamp(0.0, 1.0);
                if t > 0.0 {
                    *w *= (e / m / self.r0).clamp(1e-4, 1.0).powf(self.k * t);
                }
            });
    }
}

/// Whether the reconstruction is confined to the range of values the input
/// frames''')
sub('''            blends[nb] = Some(base);
        }
''', '''            blends[nb] = Some(base);
        }
        if let Some(b) = HAZE_BLEND.get() {
            blends.clone_from(b);
        }
''')
sub('''    fn build_guide_fields(&self, luma''', '''    /// Diagnostic: a plane's mean evidence at levels `from` to `to`, in noise units, at level 2 and every coarser grid.
    pub fn haze_fine(
        &self,
        luma: &[f32],
        variance: &[f32],
        frame_beta: Option<&[f32]>,
        from: usize,
        to: usize,
        ws: &mut FrameWorkspace,
    ) -> Vec<Vec<f32>> {
        self.build_guide_fields(luma, variance, ws);
        self.haze_fine_built(frame_beta, from, to, ws)
    }

    fn haze_fine_built(&self, frame_beta: Option<&[f32]>, from: usize, to: usize, ws: &FrameWorkspace) -> Vec<Vec<f32>> {
        let mut out: Vec<Vec<f32>> = vec![Vec::new(); self.sizes.len()];
        let mut scratch = vec![0.0f32; self.sizes[0].pixels() + self.sizes[0].width];
        let ratio = self.cfg.pooled_evidence_ratio;
        let mut run: Vec<f32> = Vec::new();
        for k in 0..self.sizes.len() {
            let sz = self.sizes[k];
            let mut next = vec![0.0f32; sz.pixels()];
            if !run.is_empty() {
                reduce(&run, self.sizes[k - 1], &mut next, &mut scratch);
            }
            if k <= to && k >= from {
                let mut sq = vec![0.0f32; sz.pixels()];
                band_energy(ws.luma.level(k), sz, &mut sq, &mut scratch);
                let beta = Self::beta_for(&self.gain, frame_beta, k);
                next.par_iter_mut().zip(&sq).zip(ws.var.level(k)).for_each(|((n, e), v)| {
                    *n = ratio * *n + e / (beta * v.max(0.0)).max(noise_unit_min());
                });
            }
            if k == to {
                let all: f32 = (from..=to).map(|j| ratio.powi((to - j) as i32)).sum();
                next.iter_mut().for_each(|v| *v /= all);
            }
            run = next;
            if k >= 2 {
                out[k] = run.clone();
            }
        }
        out
    }

    /// Diagnostic, arm iv: every plane collapsed together, each level bounded by one decision for all planes.
    fn haze_joint(&self, pyrs: &[Pyramid], part: bool, ws: &mut Workspace) -> Vec<Vec<f32>> {
        let n = self.sizes.len();
        let lam = self.cfg.hull_lambda;
        let mut acc: Vec<Vec<f32>> = pyrs.iter().map(|p| p.level(n - 1).to_vec()).collect();
        for k in (0..n).rev() {
            if k < n - 1 {
                for (a, p) in acc.iter_mut().zip(pyrs) {
                    let mut up = vec![0.0f32; self.sizes[k].pixels()];
                    expand(a, self.sizes[k + 1], &mut up, self.sizes[k], &mut ws.scratch);
                    up.iter_mut().zip(p.level(k)).for_each(|(u, l)| *u += l);
                    *a = up;
                }
            }
            if k == 0 {
                break;
            }
            let at = (k - 1) * self.planes;
            for i in 0..self.sizes[k].pixels() {
                let (mut under, mut over, mut most) = (0.0f32, 0.0f32, 0.0f32);
                for c in 0..self.planes {
                    let (v, m) = (acc[c][i], lam * self.sig_lv[at + c][i]);
                    let (u, o) = (self.lo_lv[at + c][i] - v, v - self.hi_lv[at + c][i]);
                    under = under.max(u - m);
                    over = over.max(o - m);
                    let out = u.max(o);
                    if out > m {
                        most = most.max((out - m) / out);
                    }
                }
                if part {
                    if most > 0.0 {
                        for c in 0..self.planes {
                            let v = acc[c][i];
                            let q = v.clamp(self.lo_lv[at + c][i], self.hi_lv[at + c][i]);
                            acc[c][i] = v + most * (q - v);
                        }
                    }
                } else {
                    let by = if under >= over { under } else { -over };
                    if by != 0.0 {
                        for a in &mut acc {
                            a[i] += by;
                        }
                    }
                }
            }
        }
        acc
    }

    fn build_guide_fields(&self, luma''')
sub('''        self.build_guide_fields(luma, variance, ws);
        #[cfg(all(''', '''        self.build_guide_fields(luma, variance, ws);
        let haze = HAZE_REF.get().map(|h| (h, self.haze_fine_built(frame_beta, h.from, h.to, ws)));
        #[cfg(all(''')
sub('''            self.accumulate_level(k, planes, &mut ws.plane, w);
            if let Some(observer) = observer {
                observer.phase(FoldPhase::FoldFinished(k));''', '''            if let Some((h, ev)) = &haze {
                h.weigh(k, self.cfg.gate, ev, w);
            }
            self.accumulate_level(k, planes, &mut ws.plane, w);
            if let Some(observer) = observer {
                observer.phase(FoldPhase::FoldFinished(k));''')
sub('''                    &mut ws.coarse[..szb.pixels()],
                    &mut ws.smooth_scratch,
                );
            }
        }
''', '''                    &mut ws.coarse[..szb.pixels()],
                    &mut ws.smooth_scratch,
                );
            }
        }
        if let Some((h, ev)) = &haze {
            h.weigh(kb, self.cfg.gate, ev, &mut ws.coarse[..szb.pixels()]);
        }
''')
sub('''        let lift = self.site_lift != Lift::Off;
        let planes: Vec<Vec<f32>> = (0..self.planes)''', '''        let lift = self.site_lift != Lift::Off;
        let joint = std::env::var("HAZE_JOINT").ok().filter(|_| self.cfg.hull.bounds_each_level());
        let mut pyrs: Vec<Pyramid> = Vec::new();
        let planes: Vec<Vec<f32>> = (0..self.planes)''')
sub('''                let mut img = if self.cfg.hull.bounds_each_level() {''', '''                let mut img = if joint.is_some() {
                    pyrs.push(pyr);
                    Vec::new()
                } else if self.cfg.hull.bounds_each_level() {''')
sub('''        let mut planes = planes;
        if lift {''', '''        let mut planes = planes;
        if let Some(j) = &joint {
            assert!(j == "shift" || j == "part", "HAZE_JOINT={j}");
            planes = self.haze_joint(&pyrs, j == "part", ws);
            for (c, img) in planes.iter_mut().enumerate() {
                self.clamp_hull(c, img);
            }
        }
        if lift {''')
p.write_text(s, encoding='utf-8', newline='\n')
p = R / 'Cargo.toml'
s = p.read_text(encoding='utf-8')
s += '''
# Diagnostic of lane qf-haze.
[[example]]
name = "haze-replay"
path = "../../experiments/quality-fixes-2026-12-18/qf-haze/scripts/haze-replay.rs"
'''
p.write_text(s, encoding='utf-8', newline='\n')
print('ok')
