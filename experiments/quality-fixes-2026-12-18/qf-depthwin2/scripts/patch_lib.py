"""qf-depthwin2: stage one's edits to crates/strehl-gpu/src/lib.rs (run once)."""
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep("""    /// Also scale the glint layer's cell weights by level 0's window.
    pub glint: bool,
}

#[derive(Clone, Copy, Debug)]
struct DepthWindowPlan {
    /// `consts` offsets of each level's `lo` and `hi`.
    lo: [u32; 16],
    hi: [u32; 16],
    levels: usize,
    cells: (u32, u32),
    taper: f32,
    glint: bool,
}""", """    /// Also scale the glint layer's cell weights by level 0's window.
    pub glint: bool,
    /// Stage one (lane qf-depthwin2): a second interval per level (`lo2`,
    /// `hi2`; an empty one is `lo2 > hi2`), admitted besides the first. Empty
    /// `second`: none (the prototype's one interval).
    pub second: Vec<(Vec<f32>, Vec<f32>)>,
    /// Stage one: the ensemble's mean over the admitted frames only (each
    /// frame's admission, the intervals widened by `mean_widen` frames,
    /// weighting its coefficient in the mean, and the mean divided by the sum
    /// of admissions) instead of every frame's plain mean.
    pub mean: bool,
    pub mean_widen: f32,
}

#[derive(Clone, Copy, Debug)]
struct DepthWindowPlan {
    /// `consts` offsets of each level's `lo` and `hi`, then of the second
    /// interval's (an empty interval when the window has none).
    lo: [u32; 16],
    hi: [u32; 16],
    lo2: [u32; 16],
    hi2: [u32; 16],
    levels: usize,
    cells: (u32, u32),
    taper: f32,
    glint: bool,
    /// The windowed mean: per level, the accumulator offset of the sum of
    /// admissions (`wsum`); `None` when off.
    wsum: Option<[u32; 16]>,
    mean_widen: f32,
}""")

rep("""        let n = cw * ch;
        if window.levels.is_empty()
            || window.levels.len() > 16
            || window
                .levels
                .iter()
                .any(|(lo, hi)| lo.len() != n || hi.len() != n)
            || !(window.taper > 0.0 && window.taper.is_finite())
        {
            return Err("the depth window's levels, cells or taper are malformed".into());
        }
        let mut consts = base_consts();
        let mut plan = DepthWindowPlan {
            lo: [0; 16],
            hi: [0; 16],
            levels: window.levels.len(),
            cells: (cw as u32, ch as u32),
            taper: window.taper,
            glint: window.glint,
        };
        for (k, (lo, hi)) in window.levels.iter().enumerate() {
            plan.lo[k] = consts.len() as u32;
            consts.extend(lo.iter().map(|&v| f64::from(v)));
            plan.hi[k] = consts.len() as u32;
            consts.extend(hi.iter().map(|&v| f64::from(v)));
        }""", """        let n = cw * ch;
        if window.levels.is_empty()
            || window.levels.len() > 16
            || window
                .levels
                .iter()
                .chain(&window.second)
                .any(|(lo, hi)| lo.len() != n || hi.len() != n)
            || !(window.second.is_empty() || window.second.len() == window.levels.len())
            || !(window.taper > 0.0 && window.taper.is_finite())
            || !(window.mean_widen >= 0.0 && window.mean_widen.is_finite())
        {
            return Err("the depth window's levels, cells or taper are malformed".into());
        }
        let mut consts = base_consts();
        let mut plan = DepthWindowPlan {
            lo: [0; 16],
            hi: [0; 16],
            lo2: [0; 16],
            hi2: [0; 16],
            levels: window.levels.len(),
            cells: (cw as u32, ch as u32),
            taper: window.taper,
            glint: window.glint,
            wsum: None,
            mean_widen: window.mean_widen,
        };
        for (k, (lo, hi)) in window.levels.iter().enumerate() {
            plan.lo[k] = consts.len() as u32;
            consts.extend(lo.iter().map(|&v| f64::from(v)));
            plan.hi[k] = consts.len() as u32;
            consts.extend(hi.iter().map(|&v| f64::from(v)));
        }
        // The second interval; one empty interval shared by every level when
        // the window has none.
        if window.second.is_empty() {
            let at = consts.len() as u32;
            consts.extend(std::iter::repeat_n(1.0e9, n));
            consts.extend(std::iter::repeat_n(-1.0e9, n));
            plan.lo2 = [at; 16];
            plan.hi2 = [at + n as u32; 16];
        } else {
            for (k, (lo, hi)) in window.second.iter().enumerate() {
                plan.lo2[k] = consts.len() as u32;
                consts.extend(lo.iter().map(|&v| f64::from(v)));
                plan.hi2[k] = consts.len() as u32;
                consts.extend(hi.iter().map(|&v| f64::from(v)));
            }
        }
        if window.mean {
            // The sums of admissions, one per level (the base included), at
            // the end of the accumulator arena: the arena is made again
            // (nothing is folded yet) and every later one (the second
            // accumulator) takes the new length.
            let bank_elems = (self.binding / 4).min(u64::from(ACC_BANK) / 2);
            let mut lens = self.layout.acc_len.clone();
            let mut wsum = [0u32; 16];
            for (k, size) in self.layout.sizes.iter().enumerate() {
                let px = size.pixels() as u64;
                let mut bank = lens.len() - 1;
                if lens[bank] + px > bank_elems {
                    if lens.len() == 2 {
                        return Err("the windowed mean's sums do not fit the accumulators".into());
                    }
                    lens.push(0);
                    bank = 1;
                }
                wsum[k] = lens[bank] as u32 | if bank > 0 { ACC_BANK } else { 0 };
                lens[bank] += px;
            }
            if self.acc.len() != 1 {
                return Err("the depth window must be enabled before a second accumulator".into());
            }
            self.layout.acc_len = lens;
            self.acc[0] = accumulator_banks(&self.device, &self.layout.acc_len, "fold-acc");
            self.pending_reset[0] = true;
            plan.wsum = Some(wsum);
        }""")

# The level loop: the window's dispatch, and the accumulation with the admissions.
rep("""            if let Some(win) = &self.depth_window
                && !sc.averaged
            {
                let j = k.min(win.levels - 1);
                rec.push(
                    Kernel::QfWindow,
                    Params {
                        a: [l.weight, s.width as u32, s.height as u32, k as u32],
                        b: [win.lo[j], win.hi[j], win.cells.0, win.cells.1],
                        f: [self.window_frame as f32, win.taper, 0.0, 0.0],
                        ..Default::default()
                    },
                    px,
                );
            }
            rec.accum(l, l.weight, k, self.support_target(k));""", """            if let Some(win) = &self.depth_window
                && !sc.averaged
            {
                let j = k.min(win.levels - 1);
                // Mode: bit 0 multiplies the weights; bit 1 (the windowed
                // mean) writes each coefficient's admission to the scratch,
                // free from here to the next level's energies.
                let mode = 1 | if win.wsum.is_some() { 2 } else { 0 };
                rec.push(
                    Kernel::QfWindow,
                    Params {
                        a: [l.weight, s.width as u32, s.height as u32, k as u32],
                        b: [win.lo[j], win.hi[j], win.cells.0, win.cells.1],
                        c: [win.lo2[j], win.hi2[j], l.scratch, mode],
                        f: [self.window_frame as f32, win.taper, win.mean_widen, 0.0],
                        ..Default::default()
                    },
                    px,
                );
            }
            rec.accum_mean(l, l.weight, k, self.support_target(k), self.window_mean(k));""")
rep("""            rec.fill(l.coarse, base.pixels(), 0.0, false);
        }
        rec.accum(l, l.coarse, nb, self.support_target(nb));""", """            rec.fill(l.coarse, base.pixels(), 0.0, false);
        }
        // The windowed mean at the base: its admissions only (the base's
        // weight is already the windowed coarsest band's, reduced).
        if let Some(win) = &self.depth_window
            && win.wsum.is_some()
        {
            let j = nb.min(win.levels - 1);
            rec.push(
                Kernel::QfWindow,
                Params {
                    a: [l.coarse, base.width as u32, base.height as u32, nb as u32],
                    b: [win.lo[j], win.hi[j], win.cells.0, win.cells.1],
                    c: [win.lo2[j], win.hi2[j], l.scratch, 2],
                    f: [self.window_frame as f32, win.taper, win.mean_widen, 0.0],
                    ..Default::default()
                },
                base.pixels(),
            );
        }
        rec.accum_mean(l, l.coarse, nb, self.support_target(nb), self.window_mean(nb));""")

# accum_mean helper on the Recorder.
rep("""    fn accum(&mut self, l: &Layout, weight: u32, k: usize, support: Option<(u32, u32, u32)>) {
        for first in (0..l.planes).step_by(4) {""", """    fn accum(&mut self, l: &Layout, weight: u32, k: usize, support: Option<(u32, u32, u32)>) {
        self.accum_mean(l, weight, k, support, None);
    }

    /// [`Self::accum`]; with `mean` (lane qf-depthwin2's windowed mean: the
    /// admissions' work offset and the level's `wsum` accumulator offset),
    /// `usum` sums each coefficient times its admission and `wsum` the
    /// admissions.
    fn accum_mean(
        &mut self,
        l: &Layout,
        weight: u32,
        k: usize,
        support: Option<(u32, u32, u32)>,
        mean: Option<(u32, u32)>,
    ) {
        let g = match mean {
            Some((at, wsum)) => [f32::from_bits(at), f32::from_bits(wsum), 1.0, 0.0],
            None => [0.0; 4],
        };
        for first in (0..l.planes).step_by(4) {""")
rep("""                    b,
                    c,
                    d,
                    e,
                    ..Default::default()
                },
                l.sizes[k].pixels(),
            );
        }
    }
}""", """                    b,
                    c,
                    d,
                    e,
                    g,
                    ..Default::default()
                },
                l.sizes[k].pixels(),
            );
        }
    }
}""")

# The window's mean offsets for a level.
rep("""    /// Where level `k`'s admission map goes and its lattice, when enabled""", """    /// Lane qf-depthwin2: level `k`'s admissions (in the scratch) and its sum
    /// of admissions, when the windowed mean is on.
    fn window_mean(&self, k: usize) -> Option<(u32, u32)> {
        let wsum = self.depth_window.as_ref()?.wsum?;
        Some((self.layout.scratch, wsum[k]))
    }

    /// Where level `k`'s admission map goes and its lattice, when enabled""")

# The finish: the windowed mean in `resolve`.
rep("""                rec.push(
                    Kernel::Resolve,
                    Params {
                        a: [l.num[i], l.den[k], l.usum[i], size.pixels() as u32],
                        b: [lv[k], l.var_lv[k], plan.blends[k].is_some() as u32, 0],
                        f: [plan.inv_n, 0.0, 0.0, 0.0],
                        ..Default::default()
                    },
                    size.pixels(),
                );""", """                // Lane qf-depthwin2: the windowed mean divides by the level's
                // sum of admissions.
                let wsum = self
                    .depth_window
                    .as_ref()
                    .and_then(|w| w.wsum)
                    .map_or([0; 4], |w| [w[k], 1, 0, 0]);
                rec.push(
                    Kernel::Resolve,
                    Params {
                        a: [l.num[i], l.den[k], l.usum[i], size.pixels() as u32],
                        b: [lv[k], l.var_lv[k], plan.blends[k].is_some() as u32, 0],
                        c: wsum,
                        f: [plan.inv_n, 0.0, 0.0, 0.0],
                        ..Default::default()
                    },
                    size.pixels(),
                );""")

# The absorb of the second half-stack: the sums of admissions add too.
rep("""            regions.push((l.den[k], size.pixels(), code(ops.den)));
        }
        let n0 = l.sizes[0].pixels();""", """            regions.push((l.den[k], size.pixels(), code(ops.den)));
            if let Some(wsum) = self.depth_window.as_ref().and_then(|w| w.wsum) {
                regions.push((wsum[k], size.pixels(), 0));
            }
        }
        let n0 = l.sizes[0].pixels();""")

# A host finish cannot form the windowed mean.
rep("""    pub fn finish_chunk(&mut self, merge: &mut BandMerge) -> Result<(), String> {
        self.read_chunk(merge, None)""", """    pub fn finish_chunk(&mut self, merge: &mut BandMerge) -> Result<(), String> {
        if self.depth_window.as_ref().is_some_and(|w| w.wsum.is_some()) {
            return Err("the depth window's windowed mean is finished on the device only".into());
        }
        self.read_chunk(merge, None)""")
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok')
