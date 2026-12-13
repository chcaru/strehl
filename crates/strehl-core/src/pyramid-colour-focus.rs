//! F3 of the image-quality plan (`STREHL_COLOUR_FOCUS` in the CLI): a colour
//! folded with green's weights moved along the stack.
//!
//! The election is unchanged. A [`BandMerge`](super::BandMerge) given moved
//! colours ([`BandMerge::with_colour_planes`](super::BandMerge::with_colour_planes))
//! folds each such colour's planes with a weight of its own, a fixed linear
//! combination of the green weights of recent frames ([`ColourMix`]), into a
//! numerator and `usum` as today and a denominator of the colour's own. The
//! green weights are kept in a ring ([`WeightRing`]) of the last few frames.
//! The combination is summed left to right from zero in `f32`, the order the
//! GPU fold uses, so both folds give the same bits.
use super::LevelSize;

/// A frame's ring slot and, per colour, its `(slot, share)` terms
/// ([`ColourMix::resolve`]).
pub type ResolvedMix = (usize, Vec<Vec<(usize, f32)>>);

/// One frame's colour weights: the frame's position in fold order (its green
/// weights go to that ring slot), and per moved colour the positions of the
/// green weights it reads and their shares.
#[derive(Clone, Debug, PartialEq)]
pub struct ColourMix {
    pub write: usize,
    pub terms: Vec<Vec<(usize, f32)>>,
}

impl ColourMix {
    /// Record this frame's write in `tags` (per slot, the position it holds)
    /// and return its slot and, per colour, the `(slot, share)` terms whose
    /// slot still holds the position they name. A term whose frame was never
    /// written (planned but not folded) is dropped, so it reads as zero.
    pub fn resolve(&self, tags: &mut [Option<usize>]) -> ResolvedMix {
        let slots = tags.len();
        assert!(slots > 0, "a ring of no slots");
        let write = self.write % slots;
        tags[write] = Some(self.write);
        let terms = self
            .terms
            .iter()
            .map(|t| {
                t.iter()
                    .inspect(|&&(pos, _)| {
                        assert!(
                            pos <= self.write && self.write - pos < slots,
                            "a colour term outside the ring"
                        );
                    })
                    .filter(|&&(pos, _)| tags[pos % slots] == Some(pos))
                    .map(|&(pos, a)| (pos % slots, a))
                    .collect()
            })
            .collect();
        (write, terms)
    }
}

/// The CPU fold's ring of green weight pyramids, one per slot, with the
/// position each slot holds.
#[derive(Debug)]
pub struct WeightRing {
    sizes: Vec<LevelSize>,
    /// `[slot * levels + k]`.
    data: Vec<Vec<f32>>,
    tags: Vec<Option<usize>>,
}

impl WeightRing {
    pub fn new(sizes: &[LevelSize], slots: usize) -> Self {
        assert!(slots > 0, "a ring of no slots");
        let data = (0..slots * sizes.len())
            .map(|i| vec![0.0f32; sizes[i % sizes.len()].pixels()])
            .collect();
        Self {
            sizes: sizes.to_vec(),
            data,
            tags: vec![None; slots],
        }
    }

    pub fn slots(&self) -> usize {
        self.tags.len()
    }

    pub fn sizes(&self) -> &[LevelSize] {
        &self.sizes
    }

    pub(super) fn tags_mut(&mut self) -> &mut [Option<usize>] {
        &mut self.tags
    }

    pub(super) fn level_mut(&mut self, slot: usize, k: usize) -> &mut [f32] {
        let nl = self.sizes.len();
        &mut self.data[slot * nl + k]
    }

    pub(super) fn level(&self, slot: usize, k: usize) -> &[f32] {
        let nl = self.sizes.len();
        &self.data[slot * nl + k]
    }
}

/// `out = sum share * ring[slot]`, added left to right from zero in `f32`:
/// the arithmetic `fold.wgsl`'s `ring_mix` performs.
pub(super) fn mix_level(ring: &WeightRing, k: usize, terms: &[(usize, f32)], out: &mut [f32]) {
    use rayon::prelude::*;
    let sources: Vec<(&[f32], f32)> = terms.iter().map(|&(s, a)| (ring.level(s, k), a)).collect();
    out.par_iter_mut().enumerate().for_each(|(i, o)| {
        let mut acc = 0.0f32;
        for (src, a) in &sources {
            acc += *a * src[i];
        }
        *o = acc;
    });
}

/// The moved colours of a merge, their denominators, and what the CPU fold
/// needs to form their weights.
#[derive(Debug, Default, Clone)]
pub(super) struct ColourFold {
    /// Each moved colour's four planes.
    pub(super) planes: Vec<[usize; 4]>,
    /// Per plane, the moved colour it belongs to.
    pub(super) of_plane: Vec<Option<usize>>,
    /// `sum(w_c)`, indexed `[colour * levels + k]`; empty when released.
    pub(super) den: Vec<Vec<f32>>,
    pub(super) ring: Option<std::sync::Arc<std::sync::Mutex<WeightRing>>>,
    /// The next frame's mix ([`super::BandMerge::set_colour_mix`]), and its
    /// slots once resolved for this frame.
    pub(super) mix: Option<ColourMix>,
    pub(super) resolved: Option<ResolvedMix>,
    /// The colours' weights for the level being folded.
    pub(super) scratch: Vec<Vec<f32>>,
}
