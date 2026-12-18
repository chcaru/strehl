# Review of qh-atlas (quality hunt, 2026-12-18)

Independent review of `qh-atlas.md` at the lane's head bbd9f8ffa. Reviewer's branch `impl/qh-review-atlas`.
Evidence in `reviews/qh-atlas/` (scripts written for this review, tables, crops, owner pairs). The reviewer read
the lane's text, tables, crops and kept renders, re-measured with indicators of its own, rendered once, and
looked at native crops of three fresh renders. Build for everything: candidate 19
(`C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe`, `desktop-ba170de2daa14c26`).

## Verdicts

| Entry | Verdict | In one line |
| --- | --- | --- |
| 08 fold never ends at 512 MB | CONFIRMED, lowered in reach | A latent deadlock in the file read-ahead (`preload.rs`), reachable by setting `STREHL_READ_AHEAD_MB` low; the desktop's fixed 3072 MB keeps it out of reach today |
| 06 magenta at specular rims | CONFIRMED, cause narrowed | The hue is already wrong in the linear master; the ladder capture shows the true highlight is green-white; a clip-boundary artefact, not the develop |
| 02 period-2 zipper | CONFIRMED | A blur-proof indicator agrees: the peak falls from 1.6-26 to 0.8-1.4 after a re-stack; no regression found on six subjects |
| 01 black pits in published files | CONFIRMED | The review's own counter: published 79 and 934 pits, restacked 0 and 0 |
| 04 grey collar at the key | CONFIRMED (visibility, frequency) | At every keyed edge; seen only at +4 stops; not at T1, not at the Web size |
| 03 ground not black | CONFIRMED | Corners of the published harlequin 0.016-0.022 nits, green-gold scarab 0.007-0.008; keyed files 0 |
| 05 nothing exported since 12-07 | CONFIRMED as a fact | Newest export 2026-12-07 08:53; no stale-export mark found in the desktop; the mark is an owner decision |
| 07 coloured halo, axial colour | LOWERED | The lane's measure reads 1.23 on a neutral blur of a blue-rimmed bar; where tested, the halo is a lateral-colour residual at the frame's edges, not axial colour |

## qh-atlas-08: the fold that never ends

### What sets the read-ahead

VERIFIED by reading the code. The budget is `strehl_raw_codec::preload::limit()`
(`crates/strehl-raw-codec/src/preload.rs`): `STREHL_READ_AHEAD_MB` when set and positive, otherwise a fixed 3072
MB, raised to the size of the file being fetched. It is not derived from memory. The desktop removes every
inherited `STREHL_*` (`crates/strehl-ui/src/jobs.rs`, `configure_render_environment` and the log line at 763)
and sets no read-ahead, so every desktop render runs at 3072 MB. The plain CLI runs at 3072 MB unless the
caller sets the variable. The lane's renders set 512; the round's own render rule sets 1024.

### Where it waits (ARGUED from the code; one discriminating render MEASURED)

The fold's `std::thread::scope` (`merge_cmd.rs` 11469-11686) spawns the decoders and four prefetchers (a
four-shot source has four, `prefetchers()` at 6225). When the fold body returns, the main thread calls
`ahead.stop()`, `highlight_fusion::end_pass()` and `preload::clear()`, and the scope then joins every thread.
`fold_trace::report` never printed in the stalled runs, so the join did not return.

The shelf in `preload.rs` holds files read and not yet decoded. `fetch` waits while the shelf is at its budget;
room comes back only from `take` (a decode collecting its file) or `clear`. Two properties make it lose room and
then wait for room that never comes:

1. **Files read twice leak.** `take` removes the entry (line 337) instead of marking it, so a `fetch` of the same
   file after its decode reads it again and keeps it; no decode will ever take it. This happens when two readers
   fetch the same frame: after the lateral-colour preview pass, a detached hand-off thread fetches the first 12
   planes' files for the main pass (`merge_cmd.rs` 11714-11727, `MAIN_READ_AHEAD_PLANES`), and the main pass's
   prefetchers start at plan position 0 and fetch the same files. A prefetcher that is waiting for room inside
   `fetch` when a decoder takes the hand-off copy then re-reads the file the moment room appears. With a small
   budget the shelf is full from the first plane, so this race is likely. Leaked files hold the shelf full; the
   prefetchers then wait for the rest of the fold (decoders read their own files: slower, not stuck).
2. **Nothing closes the shelf at the end.** `clear` bumps a generation and empties the shelf, which wakes the
   waiting prefetchers, but a woken prefetcher finishes its current frame (`prefetch` loops over member 1 and
   three members, `merge_cmd.rs` 6210-6216) and the detached hand-off thread finishes its list; both fetch into
   the emptied shelf. Nobody will take those files. When the files fetched after `clear` exceed the budget,
   the last fetch waits on `CHANGED` forever, and the scope's join waits on that prefetcher.

The smallest condition, as far as the code shows: the shelf has leaked to within one file of its budget, and the
files fetched after the final `clear` (up to 4 prefetchers x 3 members, plus the hand-off thread's remainder)
exceed the budget. With the night11 and butterfly base files at about 46 MB (11.4 GB over 247 reads in the lane's
n11-ra2048 log), 12 member files are 0.55 GB, more than 512 MB; a full hand-off remainder is up to 48 files,
2.2 GB. At 3072 MB the worst case after `clear` is about 2.8 GB, under the budget (DERIVED), so the desktop's
default cannot reach this end, with little margin. Why only the two reactive captures stalled is not shown; their
decoders spend about 2.2 s a frame on highlight planning (n11 fold trace), which keeps prefetchers waiting longer
and widens the race window (ARGUED).

Discriminating render (MEASURED, once; `reviews/qh-atlas/tables/n11-ra512-caoff-render.txt`): the night11 product
stack at the lane's lean settings, `STREHL_READ_AHEAD_MB=512`, with `--refine-ca=off` (no preview pass, so no
hand-off thread): exit 0 in 73.7 s, all 64 frames folded, fold trace printed. The lane's two 512 MB runs of the
same capture with the preview stalled after frame 64. This supports the hand-off thread's part; it does not
prove the exact wait (no stack could be taken: no debugger on this PC). Gate for that render: ticket, lock taken
with no older ticket waiting, idle 11,648 s, `wow=0`, 32.9 GB available at start, least 15.2 GB.

### Fix (code change, `crates/strehl-raw-codec/src/preload.rs` and the fold's end)

- `take` leaves a `Gone` mark instead of removing the entry, so no file is read twice in one pass; the `None`
  branch also notifies `CHANGED`.
- `clear` closes the shelf for the rest of the pass: a `fetch` that starts after it returns at once (a closed
  state reopened by the next pass, or a pass generation passed to `fetch`).
- The prefetcher checks `stop` before each file, not each frame; the preview's hand-off thread carries the pass
  generation (or is joined) so it cannot fill a shelf after its pass.
- Tests: a two-file budget, fetch-take-fetch of one path reads it once; `clear` then three fetches from another
  thread all return. Integration: night11 product at `STREHL_READ_AHEAD_MB=512` with the preview on.
- Expected gain: no picture change (scheduling only); a render can no longer hang on a small budget. Confidence:
  high that it hangs (six lane runs); medium on the mechanism (code plus one discriminating run).

## qh-atlas-06: magenta at the specular rims

- **The hue is wrong before the develop** (MEASURED, `scripts/patchvals.py`, `tables/pits-and-patch.txt`). In the
  fresh linear master of the 12-05 capture, the 49 x 49 box at (4849,4809) holds a neutral plateau of 836 px at
  6.725 and 196 px whose green is under 0.85 of the mean of red and blue (median R 3.82, G 2.84, B 5.09). The
  green there is spread from 1.9 to 4.2, not held at one value. So neither the develop's tone curve nor its gamut
  handling makes the patch; it is in the stack.
- **The true colour is green-white** (MEASURED). The owner's ladder capture of the same subject, rendered today,
  has no plateau at that place (peak 39.8) and holds green above red and blue across it (x 4851: R 8.58,
  G 15.49, B 13.25, against R 4.19, G 2.68, B 5.61 in the 12-05 render). The highlight is 2 to 4 times the 12-05
  render's ceiling.
- **Which stage first goes wrong** (ARGUED from the lane's arms, whose masters were deleted): with highlight
  fusion off the stripe is a flat plateau with violet rims along all of it, so the base exposure's own clip
  boundary already turns violet; fusion repairs most of it and leaves the rims where its companion is itself
  pinned. The defect is a clipping artefact of the capture (the highlight group's range is too short for this
  specular), expressed by the engine at sites only partly pinned. The per-channel RAW values at the patch were
  NOT checked: the captures are `.ARW.straw` archives, no Python reader exists outside the engine, and no CLI
  subcommand prints site values.
- **Visibility.** Native HDR at T3: a pink-violet patch inside the white (`owner-pairs/r6-*`). At the Web size the
  lane's emulated crop shows a 2-3 px pale pink dot, seen only enlarged at T3. Not visible at T1 1x.
- **Fix and gain.** Capture change shown: the ladder rung removes the largest patch (the lane's 142 px one) and
  leaves small lavender edges. Engine change (`STREHL_HIGHLIGHT_PINNED_CHROMA`) untested. Confidence high for the
  defect, medium for the cause.

## qh-atlas-02: the period-2 zipper

- **Fresh arm equals the desktop** (VERIFIED by reading `jobs.rs` and the owner's recorded settings in a scratch
  copy of `projects.json`): the owner's six runs of these subjects recorded every `RenderSettings` field at the
  value the lane used (Catmull-Rom, safe detail, lateral colour on and refined, rebuild refused, in-focus
  alignment, highlight fallback, carry glints, ground key; no exposure, no gate, no confidence map), their recipes hold
  no source-range repairs (`regions` empty), so the desktop would pass no `--region-recipe`. The desktop's
  32 workers against the lane's 1 are scheduling only (the night11 master was byte-identical at 3 and 8 decode
  threads). The smear switch the desktop adds reports only.
- **The lane's box power can be fooled by softness**: a softer render lowers the power at 0.5 cycles/px against
  the spectrum's median without any zipper being removed. The review's indicator (`scripts/zippeak.py`) compares
  the 0.5 cycles/px power with its neighbours at 0.38-0.47 cycles/px. Controls: a texture reads 0.64 / 0.51; with
  a 1 % column alternation x 8.60; the same blurred (sigma 0.6) x 8.64 (still read); the texture blurred alone
  0.54 (a blur makes no peak). Old master against fresh, same boxes (`tables/zippeak.txt`): green-gold scarab x
  9.76 -> 0.95; green scarab y 3.06 -> 1.21; weevil 3.75 / 3.38 -> 0.85 / 0.83; dragonfly 25.8 / 15.7 -> 1.39 /
  1.34. The residual on the green scarab's glint box reads 1.96 / 3.96 (real, small). Its own blind spot: the
  harlequin's diagonal hair reads y 2.02 fresh against 0.96 old; the high-pass view shows the same hair, no grid.
- **Hunt for a regression** (`scripts/regress.py`, `tables/regress-all.txt`; controls: a blurred tile is flagged
  at 0.19x, added blue noise at 6.43x). Six subjects, old master against fresh, per 256 px tile: no lit tile got
  softer. The flagged dark tiles on the dragonfly (fine band up to 12x) and green scarab (about 2x) are gains, seen
  in crops: the dragonfly's clipped white glow became cyan with structure and its grid went
  (`crops/dfly-old-vs-fresh-master-5888-2560-256-T1z1.png`); the green scarab's edge glow narrowed and the
  sprinkled red pixels in the glints went (`crops/gs-old-vs-fresh-master-4608-4096-256-T2z1.png`). The harlequin's
  median chroma speckle rose 8.5 % with its fine band up 10 % (crisper hair), nothing flagged. The butterfly
  (stacked after site lift) reads 1.00. No regression found; the indicator is fooled upward by recovered
  highlights, so a regression hidden inside a highlight tile would also be missed.
- **Visibility.** Native T1 on the dragonfly, plainly (`owner-pairs/r2-*`); not at the Web size. Fix: re-stack
  (engine fix already shipped). Confidence high.

## qh-atlas-01: black pits

The review's counter (`scripts/pits.py`) requires every ring pixel to be bright (stricter than the lane's ring
mean). Controls: a planted 9 px pit is found; a dark line open to the ground is not; a real dark pore inside a
glint is counted (its blind spot). Published butterfly HDR-2: 79 pits (230 px); published green scarab HDR-2:
934 (1122 px); the fresh exports of both: 0. The lane's null (a develop of the unchanged old master removes them)
stands, so a re-export is enough. Seen by eye: `owner-pairs/r1-*`. Visible at T1 native; the lane's Web crop shows
the largest as a dark dot. Confidence high.

## qh-atlas-04, -03, -05

- **04** CONFIRMED for visibility and frequency only (the code location is another reviewer's). Every keyed edge
  carries it; seen in the lane's pairs and on the fresh weevil's elytral edge at +4 stops as a featureless band
  of 30-40 px cut hard to black (`crops/gw-elytra-edge-2000-4900-256-T2z2.png`). Not visible at T1; at the Web
  size a 1-2 px band (lane). Low visibility.
- **03** CONFIRMED (`scripts/ground-exports.py`): the published harlequin's corners 0.016-0.022 nits, the green-gold
  scarab's 0.007-0.008 nits, the keyed green scarab 0.000 (control). The recipes of the harlequin, green-gold scarab
  and butterfly hold no `backdrop`; those of the green scarab, weevil and dragonfly do. Visible only at +4 stops.
- **05** CONFIRMED as a fact: the newest of 32 dated exports is 2026-12-07 08:53; a search of `crates/strehl-ui`
  found no mark for an export older than a fix. It is the route by which 01-03 reach the owner, not a picture
  defect; whether to mark stale exports is the owner's call.

## qh-atlas-07: the coloured halo

- **The lane's indicator fails its own job.** Its construction (light 4-8 px outside over 1-3 px inside, relative
  to green) reads blue/green 1.23 on a neutral blur of a bar whose outer two pixels are bluer: real rim colour
  alone gives the lane's range (1.2-1.5). Its mask (over 1 nit) also counts dim parts of the subject as
  "outside". The four subjects' numbers are not evidence of a colour error.
- **Split by side** (`scripts/edgeside.py`, `tables/edgeside.txt`; controls: axial blur gives the same excess on
  both sides, a lateral shift opposite signs). The harlequin femur near the left edge: blue on the side facing the
  centre 1.55 (1-3 px) and 2.46 (4-8 px), on the side facing out 0.87 and 0.82. The butterfly's thin leg near the
  right edge: inward 1.39 / 1.71, outward 0.87 / 0.83. Opposite signs on opposite sides: a lateral-colour
  residual, blue displaced toward the centre at both edges, not axial colour (MEASURED on two structures; ARGUED
  as the cause). Red is near 1 on both sides. Colour carry's chroma smoothing (sigma 1 px, `colour-carry.rs`
  98-110) holds 3e-5 of its weight beyond 4 px, so it cannot make a 4-8 px halo.
- **Width and visibility.** Blue spill reaches about 10 px; at +4 stops a violet edge under a green one on thin
  legs (`crops/bfly-thin-leg-8990-3560-64-T2z6.png`); at T1 x6 barely (`...-T1z6.png`); at T1 1x and at the Web size
  not visible. Fix: measure lateral colour per focal plane near the edges (the global profile plus refinement may
  leave a through-focus part); nothing to build yet. Confidence low.

## What the atlas missed

Seen in native crops of the fresh renders (T-transforms as in `scripts/rv.py`; origin and size in each name):

- **The hang's mechanism** (above): read twice and never collected; nothing closes the shelf.
- **Onion-ring bokeh where the close-up's subject leaves the planned range.** At the bottom border of the night11
  close-up a defocused part of the beetle shows concentric rings
  (`crops/n11-bottom-border-2000-6176-160-T1z3.png`), visible at T1 native. A capture-plan matter (the range),
  with a lens signature; not a render defect.
- **The close-up's range misses more than the right half.** The femur's middle, (3400-5600, 1000-2000), is far
  out of focus (`crops/n11-femur-scales-4400-1500-256-T1z2.png`); the depth map's confident cells sit only in the
  left third (focus index 0.7 to 61.3 of 64, so the subject reaches past both ends of the range).
- **Colour speckle on the unkeyed ground** of the close-up at +4 stops: single-pixel red and green dots
  (`crops/n11-ground-corner-tr-9248-0-256-T2z2.png`). The default recipe has no key; a keyed develop would hide it.
  Low.
- **Coloured point glints on fine hairs** (the butterfly's fur, `crops/bfly-fur-hair-2560-4430-96-T1z5.png`):
  single green or red points along dark hairs. The lane lists this as untested; seen, cause not tested.
- **Every render resamples the whole picture by about 1.3 %** to keep its size after the coverage crop (the
  log's `coverage: field of view scaled to 0.9872 ... then upsampled`). `--cover=crop` exists and is off. Not
  measured; an idea for a sharpness test (flat-field control first).

Looked at and clean: the butterfly's abdomen and wing scales (striations resolved), its fur (hairs resolved),
its ground corner at +2 stops (black); the weevil's tarsus scales, its dark band at +2 stops, its antenna; the
close-up's smooth dark gradients at +2 stops (no banding, low noise) and its in-focus scales (no grid, no pits).

## What limits the close-up (night11 product, 64 planes at 2.8x)

1. **Depth coverage, by far.** Most of the subject lies outside the stack's range: the femur's middle, the far legs
   and a foreground part with ring bokeh. The render is not the limit there; the plan's range is.
2. **Softness at native scale inside the range.** The pronotum's scales (about 45 px across) are resolved with
   their inner sparkle, but no edge is crisp at 1:1 (`crops/n11-scales-best-1800-4700-160-T1z3.png`). DERIVED, not
   measured: at 2.8x the working aperture is about N(1 + m) = 8 x 3.8, near f/30 if f/8 is the marked aperture
   and the pupil ratio is near 1, an Airy disc of about 40 um, some ten photosites. Diffraction, not the stack, sets
   the 1:1 sharpness here; the gain of the close-up is more subject per pixel, not crisper pixels.
3. **Not noise.** The gaps between scales are smooth at +2 stops (`...-T4z3.png`).
4. **Colour: nothing clear.** A violet edge on the brightest blue scales was seen; whether it is real colour or a
   fringe was not tested.

## Indicators made to fail

- The lane's `rimspill` construction: fooled by real rim colour (1.23 on a neutral blur). Not trusted.
- The lane's period-2 box power: fooled by softness (by construction). Replaced by `zippeak.py`, which a blur
  does not fool (control) and which still confirms the entry.
- The review's own `regress.py`: fooled upward by recovered highlights (dragonfly), said above.
- The review's own `pits.py`: counts a real dark pore inside a glint (control).

## What was not checked

The per-channel RAW values at the magenta patch (no reader for the archives outside the engine); the exact wait
of the hang by a stack; whether the 1024 MB of the round's own render rule can stall (not run); the desktop end to
end; the Web-size emulation (the lane's, not redone); fresh-eye crops of the green scarab, green-gold scarab,
harlequin and dragonfly beyond the targeted ones; entry 04's code cause.

## Kept and deleted

In git: the scripts, tables, crops and owner pairs under `reviews/qh-atlas/` (about 1.5 MB). Scratch
`C:\strehl-scratch\impl\qh-review-atlas\` deleted after the commit (the discriminating render's 0.9 GB, decoded
arrays, crops, the scratch copies of the three settings files). The lane's kept folder
`C:\strehl-scratch\impl\qh-atlas\` was read only. No key-holding file under `%LOCALAPPDATA%\strehl` or the
receiver's folder was opened; only `projects.json`, `develop-presets.json` and `export-presets.json` were copied
to scratch and read there.
