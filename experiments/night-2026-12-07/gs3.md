# GS3 lane: the glints as their own layer (night of 2026-12-07)

Status: built behind `STREHL_GLINT_LAYER` (default off); measurement in progress. This record is
completed as the gates are read.

## What was built

`crates/strehl-cli/src/merge_cmd/glint-layer.rs` (`STREHL_GLINT_LAYER=depth`), on both folds:

- During the fold every placed frame is also accumulated into a layer `G = sum w x / sum w` per
  folded plane at level 0. The weight is the frame's measured focus there: the band-0 cell energies
  the fold already measures for the optical restoration (`depth_guide`'s tap), summed over each
  8 px cell's 3 x 3 neighbourhood, over 1024, to a power, read bilinearly between cell centres. On
  the GPU fold two kernels (`gl_cells`, `gl_accum`) do the same arithmetic in the same order into a
  new storage binding; the host reads the totals back once.
- After the fold, a soft mask from the data: a core where the election or the layer is at least
  `STREHL_GLINT_LAYER_CORE` (8) times the local body level, grown by `STREHL_GLINT_LAYER_RADIUS`
  plane px and feathered by half that.
- The election's planes go through the restoration and the chroma smoothing untouched; the layer is
  blended into the finished full-resolution picture where the mask is positive. Every sample
  outside the mask keeps its bits.
