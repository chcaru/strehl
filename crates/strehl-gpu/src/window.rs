//! One rectangle of the placed planes, copied out of the fold: the card's part
//! of the bench's kept window (`strehl stack --keep-window`; the record is
//! `experiments/agent-toolbox-3/window/README.md`).
//!
//! The copy is taken where the fold has everything of a plane and has changed
//! nothing yet: after the gather, the highlight fusion and the noise variance,
//! before the hull, the site lift and the pyramids, which work in place. A fold
//! that was not asked for a window has no room for one and records no copy.

use super::{GpuFold, Kernel, Layout, Params, Recorder};

/// Where the rectangle's copies lie in the work arena: every plane, then the
/// luma's noise variance, each `rect[2] * rect[3]` floats.
#[derive(Clone, Copy)]
pub(super) struct Window {
    at: u32,
    /// `[x, y, w, h]` in level-0 samples.
    rect: [usize; 4],
}

impl Layout {
    /// Room for the copies, behind everything else.
    pub(super) fn add_window(&mut self, rect: [usize; 4]) -> Result<(), String> {
        let [x, y, w, h] = rect;
        let s0 = self.sizes[0];
        if w == 0 || h == 0 || x + w > s0.width || y + h > s0.height {
            return Err(format!(
                "the kept window {x},{y} {w}x{h} does not fit the fold's {}x{}",
                s0.width, s0.height
            ));
        }
        self.window = Some(Window {
            at: self.work_len as u32,
            rect,
        });
        self.work_len += (w * h * (self.planes + 1)) as u64;
        Ok(())
    }
}

impl Recorder {
    /// Copy the rectangle, when the fold keeps one.
    pub(super) fn window(&mut self, l: &Layout) {
        let Some(Window { at, rect }) = l.window else {
            return;
        };
        let [x, y, w, h] = rect.map(|v| v as u32);
        let planes = l.plane_lv.iter().map(|p| p[0]);
        for (i, from) in planes.chain([l.var_lv[0]]).enumerate() {
            self.push(
                Kernel::Pack,
                Params {
                    a: [from, l.sizes[0].width as u32, x, w],
                    b: [y, h, at + i as u32 * w * h, 0],
                    ..Default::default()
                },
                (w * h) as usize,
            );
        }
    }
}

impl GpuFold {
    /// The rectangle of the frame folded last: each plane as supplied, then the
    /// luma's noise variance, row by row. Waits for the device. An error in a
    /// fold that keeps no window ([`Self::with_window`]).
    pub fn read_window(&mut self) -> Result<Vec<Vec<f32>>, String> {
        let Window { at, rect } = self
            .layout
            .window
            .ok_or("GPU fold: this fold keeps no window")?;
        let each = rect[2] * rect[3];
        let regions: Vec<(u32, usize)> = (0..=self.layout.planes)
            .map(|i| (at + (i * each) as u32, each))
            .collect();
        self.read_work(&regions)
    }
}
