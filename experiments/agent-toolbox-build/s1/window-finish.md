# A kept window to the finished picture

Ledger row `agent-toolbox-build-window-finish-2026-12-25`. The plan, before code. VERIFIED: read in it.

**Between fold and master** (`merge_cmd.rs`), VERIFIED. Local, and a window has all they need:
- `glint_layer::add`: weights from each placed plane and its variance, about 40 merge samples round.
  No shorter exposure by itself is read, so no shot is missing;
- `glint_layer::prepare`, `layered`, `blend`; `colour_carry::smooth_chroma`;
- the second half of `optical_restore::restore`: filter, noise gate, glints carried.

Of the whole picture or the shot, so a window lacks them: the subject's level in `layered`; the three
kernels from the first half of `restore` (in-focus tiles, half-stacks, stored cutoffs); white balance,
matrix and the short exposures' ceiling in `write_rgb_full`; in older windows the camera's noise.
Tone, ground key and knee touch only the 16-bit photograph, never the master: not carried.

**What a render must leave behind** is that list. No record of today's masters has the kernels: the log
rounds them. **From now on a fill writes it**, `finish.json` with its SHA-256; no other byte changes.

**The three windows.** `window(...)` deleted their own fills' masters. Other lanes' masters lie at the
same placing (MEASURED: detail agrees with `whole.f32` at zero shift, 0.95 to 0.996). Their logs give
white balance (n/1024) and matrix (n/10,000) exactly. The kernels come in one of two ways, named apart:
1. **alone**: measured on the window's own tiles, cutoffs given. Under 8 tiles the engine refuses;
2. **recovered**: solved from `whole.f32` and a master without the layer on one half of the place, judged
   on the other half and on a master with the layer. Near at best, never "to the bit".

**Route.** `strehl window KEPT --finish --measured own|alone|FILE [--light FILE]`: folds, or takes an
array and marks it so, and calls `write_merged_observed` itself. The second half of `restore` becomes a
function for both callers. `--set` then also takes the glint layer's and the filter's switches. Not
cleared, not timed, like `strehl window`. Bench: `finish(w)`, page, card, search line; 45 lines stay.

**Tests, with the input that must fail.** A made stack with glints and a shorter exposure, one whole
render that fills a window: `whole.f32` finished equals the master there to the bit. It must differ with
`RADIUS=8`, with kernels swapped between colours, with another subject's level, and at the cut border,
which gives the halo. A render with and without a fill: same bytes. A changed or missing record: refused.
Then W1 and W2 on the three windows, in DN at 16 bits. Then the four arms on the scarab, all under one
measurement, today's, so that only the arm differs; a whole render of an arm would measure anew.

**Not done:** whole renders, fills and joins of real stacks, tone, timing. Refused: region repair, guide
tone, calibrated fusion, the measured chroma filter. Another build's window stays a look, marked.
