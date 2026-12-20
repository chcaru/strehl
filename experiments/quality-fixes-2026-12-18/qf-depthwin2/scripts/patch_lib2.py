"""qf-depthwin2: the windowed ensemble decision, device side (lib.rs and fold.wgsl; run once)."""
import sys

root = sys.argv[1]


def edit(path, pairs):
    s = open(path, encoding='utf-8').read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:80])
        s = s.replace(old, new)
    open(path, 'w', encoding='utf-8', newline='\n').write(s)


edit(root + '/crates/strehl-gpu/src/lib.rs', [
    # Before the level kernel: the admissions into the scratch (the windowed mean and ensemble read them).
    ("""            let ens = if self.ensemble {
                [l.zmax[k], l.zsum[k], l.lsum[k], l.esum[k]]
            } else {
                [0; 4]
            };
            rec.push(
                Kernel::Level,
                Params {
                    a: [l.sq, l.var_lv[k], l.luma_lv[k], l.ev_a],
                    b: [l.ev_b, l.weight, px as u32, flags],
                    c: ens,""",
     """            let ens = if self.ensemble {
                [l.zmax[k], l.zsum[k], l.lsum[k], l.esum[k]]
            } else {
                [0; 4]
            };
            // Lane qf-depthwin2: with the windowed mean, the frame's admissions
            // go to the scratch first (free once this level's energies are
            // made), and the ensemble's sums weigh each frame by them (flag 8).
            let mut flags = flags;
            let mut gat = [0u32; 4];
            if let Some(win) = &self.depth_window
                && win.wsum.is_some()
            {
                let j = k.min(win.levels - 1);
                rec.push(
                    Kernel::QfWindow,
                    Params {
                        a: [l.weight, s.width as u32, s.height as u32, k as u32],
                        b: [win.lo[j], win.hi[j], win.cells.0, win.cells.1],
                        c: [win.lo2[j], win.hi2[j], l.scratch, 2],
                        f: [self.window_frame as f32, win.taper, win.mean_widen, 0.0],
                        ..Default::default()
                    },
                    px,
                );
                if self.ensemble {
                    flags |= 8;
                    gat = [l.scratch, 0, 0, 0];
                }
            }
            rec.push(
                Kernel::Level,
                Params {
                    a: [l.sq, l.var_lv[k], l.luma_lv[k], l.ev_a],
                    b: [l.ev_b, l.weight, px as u32, flags],
                    c: ens,
                    d: gat,"""),
    # After the level kernel: multiply only (the admissions are written already).
    ("""            let mode = self.depth_window.as_ref().map_or(0, |win| {
                u32::from(!sc.averaged) | if win.wsum.is_some() { 2 } else { 0 }
            });""",
     """            let mode = self
                .depth_window
                .as_ref()
                .map_or(0, |_| u32::from(!sc.averaged));"""),
    # The counts read back for the host's ensemble decision.
    ("""    /// Lane qf-depthwin2: level `k`'s admissions (in the scratch) and its sum""",
     """    /// Lane qf-depthwin2: the selected accumulator's sums of admissions for
    /// every Laplacian level (the ensemble's frame counts,
    /// [`BandMerge::set_ensemble_counts`]); `None` without the windowed mean.
    /// Waits for the device.
    pub fn window_counts(&mut self) -> Result<Option<Vec<Vec<f32>>>, String> {
        let Some(wsum) = self.depth_window.as_ref().and_then(|w| w.wsum) else {
            return Ok(None);
        };
        let nb = self.layout.sizes.len() - 1;
        let mut out = Vec::with_capacity(nb);
        for k in 0..nb {
            let n = self.layout.sizes[k].pixels();
            let (bank, start) = acc_bank(wsum[k]);
            let readback = self.device.create_buffer(&wgpu::BufferDescriptor {
                label: Some("fold-window-counts"),
                size: (n as u64 * 4).max(16),
                usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            });
            let mut encoder = self
                .device
                .create_command_encoder(&wgpu::CommandEncoderDescriptor {
                    label: Some("fold-window-counts"),
                });
            encoder.copy_buffer_to_buffer(
                &self.acc[self.target][bank],
                start as u64 * 4,
                &readback,
                0,
                n as u64 * 4,
            );
            let index = self.queue.submit([encoder.finish()]);
            readback.slice(..).map_async(wgpu::MapMode::Read, |_| ());
            lost::wait(&self.device, Some(index), "GPU window counts wait")?;
            {
                let view = readback
                    .slice(..)
                    .get_mapped_range()
                    .map_err(|e| format!("mapped window counts: {e:?}"))?;
                out.push(bytemuck::cast_slice::<u8, f32>(&view[..n * 4]).to_vec());
            }
            readback.unmap();
        }
        Ok(Some(out))
    }

    /// Lane qf-depthwin2: level `k`'s admissions (in the scratch) and its sum"""),
])

edit(root + '/crates/strehl-gpu/src/fold.wgsl', [
    ("""    work[p.a.w + i] = ev;
    let eff = div(u * ev, p.g.x);
    let fl = gate * beta * max(v, 0.0);
    let excess = max(eff - fl, 0.0);
    work[p.b.y + i] = select_weight(excess, fl, pw);
    if ((flags & 2u) != 0u) {""",
     """    work[p.a.w + i] = ev;
    let eff = div(u * ev, p.g.x);
    let fl = gate * beta * max(v, 0.0);
    let excess = max(eff - fl, 0.0);
    work[p.b.y + i] = select_weight(excess, fl, pw);
    if ((flags & 10u) == 10u) {
        // Lane qf-depthwin2: the ensemble's sums over the admitted frames,
        // each frame weighted by its admission (in work at d.x).
        let g = work[p.d.x + i];
        let z = g * div(e, max(beta * max(v, 0.0), p.g.y));
        acc_st(p.c.x + i, max(acc_ld(p.c.x + i), z));
        acc_st(p.c.y + i, acc_ld(p.c.y + i) + z);
        acc_st(p.c.z + i, acc_ld(p.c.z + i) + g * work[p.a.z + i]);
        acc_st(p.c.w + i, acc_ld(p.c.w + i) + g * e);
        return;
    }
    if ((flags & 2u) != 0u) {"""),
])
print('ok')
