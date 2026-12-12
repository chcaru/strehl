# Lane hold-picture: what a heating hold is worth in a finished picture

A measurement lane: no product code changed. Scripts, logs and result files are in [hold-picture/](hold-picture/):
`scripts/`, `results/`, and the owner's pictures in `crops/`. Worktree `C:\strehl-scratch\impl\wt\hold-picture`, branch
`impl/hold-picture`, started at `696f7c774`.

## The answer

On this subject and this stand, a stack taken in the furnace's first two and a half minutes of running keeps **96 %
of the held stack's mid-band detail and 91 % of its finest detail**. It has the same noise. MEASURED.

| Furnace (A) over held (B), finished picture | B1 0.06-0.15 | B2 0.15-0.30 | B3 0.30-0.38 |
| --- | --- | --- | --- |
| Detail amplitude, textured tiles (69) | 0.982 | **0.958** | **0.909** |
| Null spread on the same estimator (three nulls, below) | 0.981 to 1.005 | 0.982 to 1.011 | 0.964 to 1.041 |
| Noise power, dark tiles (228) | 0.996 | 0.991 | 0.979 |
| Noise power, smooth tiles (228) | 0.992 | 0.998 | 0.985 |
| Null spread, noise (dark and smooth) | 0.995 to 1.009 | 0.988 to 1.020 | 0.986 to 1.040 |

- **Detail.** B2 sits about 2 % below the lowest null and B3 about 5 % below. B1 is inside the null. So the furnace
  cost is real in B2 and B3, and small: about 4 % of amplitude in B2 and 9 % in B3. MEASURED.
- **Noise.** No change beyond the null. The shake blurs; it does not add noise. MEASURED.
- **Fold-free, per frame**, the same picture appears without any fold. The furnace stack's frames carry 0.94 (one
  exposure) and 0.92 (four shots assembled) of the held stack's B2 signal power: 0.97 and 0.96 in amplitude. Another
  held capture at the same twenty positions reads 1.00 to 1.01. MEASURED.
- **Groups.** Held: 19 assembled, 1 rebuilt, 0 one shot. Furnace: 18 assembled, 2 rebuilt, 0 one shot. The furnace's
  extra refusal is its first plane, taken 5 s after the furnace started: "witness tiles disagree locally by 0.61 px at
  p99 (limit 0.51): motion". Both stacks have one actuator slip by a whole photosite. MEASURED.
- **What the owner will see.** In the side-by-side crops I cannot tell A from B at native size. ARGUED (my viewing).

The furnace stack is short and early in the furnace's run. The morning's settle curve found the stand far worse later
in a run (0.12 of B2 kept in its last three minutes). So this pair bounds the cost of a stack taken just after the
furnace starts. It does not bound a stack taken while the furnace has been running for several minutes. See
"What this cannot show".

## Inputs and identities

| Tag | Capture folder (`C:\strehl-scratch\impl\rig\caps\day2\`) | Taken | Heater |
| --- | --- | --- | --- |
| H (held, B) | `stack-1797021511920-643` (`D2-b-held`) | 12:38:31 to 12:41:02 | held off since 12:08:35, furnace idle at every read |
| F (furnace, A) | `stack-1797021674712-643` (`D2-b-furnace`) | 12:41:14 to 12:43:44 | released 12:41:04, furnace running from 12:41:09 to 12:43:44 |
| D (null only) | the dense stack, four runs `stack-1797018102476-643` to `stack-1797018940501-643` | 11:41:42 to 12:00:12 | held off since 11:28:23 |

Both stacks: 59624..60004 at step 20, 20 planes, 1 s, ISO 100, f/8, four-shot, no ladder, 80 RAWs, no error
correction. From the rig record (`rig-day2.md`, part 3 b). D's twenty groups at the same targets were used only in the
fold-free null.

- **Build.** `C:\strehl-scratch\impl\wt\integration\target\release\strehl.exe`, copied to this lane's scratch so its
  identity could not change during the run. It reports `strehl 0.1.0-alpha.6 (625fc01b419f)`, SHA-256
  `9e6a268cf26da1fd03419d67fcf6b450f106a40e1acb80fc0e817bbe0f99d87f`. That is not the integration head `696f7c774`:
  the binary was built at `625fc01b4`. The commits between them change only `crates/strehl-capture` (`git diff --stat
  625fc01b4 696f7c774 -- crates`). VERIFIED. No build was run.
- **Archive tool** for the fold-free decodes: the rig lane's build
  `C:\strehl-scratch\impl\wt\rig-day2\target\release\strehl-raw-archive.exe` (worktree head `60984a640`), copied,
  SHA-256 `1d10f8e3b9a1e801...`. The owner's installed copy was not used.
- **Isolation.** Each stack was copied once into scratch (`scripts/prep.py copy`). The halves are hard links to
  those copies, with an `events.jsonl` that keeps only their planes' events (`prep.py halves`). Every render read a
  copy, never a capture folder. Every file of both capture folders had the same name, size and mtime before and after
  (`results/caps-before.txt`, `caps-after.txt`, byte-identical). VERIFIED.
- **Renders** (`scripts/render.py` through `scripts/queue.sh`, one at a time through the GPU queue). The environment is
  the desktop's for a four-shot capture with every setting at its default, as the pair lane used it:
  - `STREHL_GPU_FOLD=auto`, `STREHL_TEMPORAL_ENERGY=off`, `STREHL_DEPTH_MAP=on`, `STREHL_ALIGN_TILES=infocus`;
  - `STREHL_HIGHLIGHT_SHIFT=fallback`, `STREHL_TONE_GROUND=key`, `STREHL_GROUND_REGION=robust`;
  - `STREHL_PIXEL_SHIFT=remosaic`, `STREHL_PIXEL_SHIFT_ASSEMBLY=refused`, `STREHL_RESTORE_GLINTS=carry`;
  - `stack <copy> --merge pyramid --srgb --out ... --linear-master ...`.

  Each render had a fresh private `STREHL_CACHE_DIR`, so its warp map, group journal and cutoff store were its own.
  Every render was on the GPU fold (RTX 5090), with 20 execution threads (the engine's default). The CPU fold was not
  rendered: this lane changes no engine code and takes no timings.

| Render | Planes | Exit | Master SHA-256 (first 16) | Groups: assembled / rebuilt / one shot |
| --- | --- | --- | --- | --- |
| H | 20 | 0 | `ef2a9e2ba774348f` | 19 / 1 / 0 |
| F | 20 | 0 | `2b26fc4ac908a42d` | 18 / 2 / 0 |
| Ho (odd planes of H) | 10 | 0 | `1be6d4f059c68637` | 9 / 1 / 0 |
| He (even planes of H) | 10 | 0 | `872c791604024a78` | 10 / 0 / 0 |
| Fo (odd planes of F) | 10 | 0 | `885fa0df2af5a773` | 9 / 1 / 0 |
| Fe (even planes of F) | 10 | 0 | `58fcb5391bca4eb7` | 9 / 1 / 0 |

Full hashes, exit codes, the engine's own lines and every group's verdict are in `results/summary.json`; each render's
log and group report are in `results/render/<tag>/`. The first attempt at the four halves failed at once (exit 1, "no
complete four-shot group is recorded"): the half folders lacked `transfer-receipts.jsonl`, which the engine uses to
bind each RAW to its hash. `prep.py` now copies it; the reruns are the ones above (`results/queue1.log`, `queue2.log`).

What else the engine reported, H against F (MEASURED, from the logs):

- **Refused groups.** H: plane 13, an actuator slip by a whole photosite. F: plane 1, witness motion (0.61 px at p99
  against a limit of 0.51), and plane 8, an actuator slip. Both were rebuilt from measured positions; none fell back
  to one shot.
- **Stillness line** (each member against its mean placement): H 0.098 / 0.182 px rms across / down; F 0.129 / 0.185.
- **Alignment census**, span 4: H 0.23 px, F 0.20 px.
- **Optical restoration** ran on both, with the same cutoffs (R / G / B 0.389 / 0.436 / 0.502 cycles/px). So it does
  not confound the comparison.

## Method

All of this is in `scripts/hp.py`, with its rules in the docstring.

- **Geometry.** Every render is mapped onto H by an affine field fitted to per-tile phase correlation (150 of 150
  tiles kept; residual rms 0.03 px for F, 0.08 to 0.10 px for the halves). Each render is divided per channel by its
  exposure scale against H, so powers are at matched tone. Each pair of tiles is then registered again, sub-pixel.
- **Tiles.** 256 px on H's grid: 770 in all, 685 on the subject, 56 on the ground. The classes were set once, on the
  mean of all six renders, before any ratio was read. Shared detail is the cross power of the furnace halves' mean
  with the held halves' mean in B2, so it favours neither stack.
  - dark: the darkest third of subject tiles (228);
  - smooth: the lowest third of shared detail (228);
  - textured: the top tenth (69).
- **Bands.** The audit's: B1 0.06-0.15, B2 0.15-0.30. B3 is read below the diffraction cutoff only, 0.30-0.38 (f/8
  near closest focus, section 7.2 rule 5; the restoration's red cutoff here is 0.389). The full 0.30-0.50 reads
  the same within 0.01 (`results/measure.log`).
- **Signal** is the cross-spectrum of independent halves, the audit's unit:
  - Halves arm: detail = sqrt(C(Fo, Fe) / C(Ho, He)); noise = N(Fo, Fe) / N(Ho, He), where N is half the power of
    the halves' difference.
  - Finished picture: each full render is read against the other stack's halves, which share none of its RAWs:
    S_F = C(F, Ho) C(F, He) / C(Ho, He) and S_H = C(H, Fo) C(H, Fe) / C(Fo, Fe). Detail = sqrt(S_F / S_H).
  - Noise at matched transfer: O(X) - S_X, each render's own power less the signal it carries.
  - R, G and B powers summed. Median of per-tile ratios, with a 95 % bootstrap over tiles.
- **The two arms agree.** Halves: detail 0.986 / 0.968 / 0.910 (B1 / B2 / B3) and noise 0.99 to 1.00. Finished
  picture: 0.982 / 0.958 / 0.909. MEASURED.

## Controls, run first

| Control | What must happen | Reads | Verdict |
| --- | --- | --- | --- |
| Noise operator: white noise added to Fo | N rises as planted; C does not move | smooth tiles: N 1.113 / 1.305 / 1.501 against 1.112 / 1.302 / 1.498 expected; C 0.995 / 0.993 / 0.991 | pass. MEASURED |
| Detail operator, failing input: a [1 2 1] blur on Fo and Fe | C and the detail reading must fall | C 0.798 / 0.402 / 0.083 against a band-mean squared transfer of 0.773 / 0.329 / 0.069; the halves' reading falls from 0.986 / 0.968 / 0.910 to 0.881 / 0.616 / 0.262 | pass. MEASURED. As in the pair lane, signal power sits at each band's low edge |
| Flat ROI: cross over own power on the ground (56) and smooth tiles (228), held halves | near zero where there is no detail | ground 0.197 / 0.064 / -0.006; smooth 0.114 / 0.034 / 0.009; textured 0.996 / 0.994 / 0.944 | pass in B3 and B2. In B1, 11 to 20 % of the flat tiles' power is shared: faint defocused structure and shading on a 256 px tile. MEASURED |
| Fold-free flat ROI (darkest tenth, 89 tiles): summed signal over noise | near zero | 0.16 / 0.06 (one exposure, B1 / B2); 0.16 / 0.04 / -0.07 (assembled) against 70 / 7 and 383 / 134 on textured tiles | pass. MEASURED |
| Fold-free wrong plane: H's positions moved by one step | peak shift +20 units, height 1 | +20.000, 1.000 | pass. MEASURED |

**Nulls** (the same estimators where no difference between the stacks can enter):

| Null | B1 | B2 | B3 0.30-0.38 |
| --- | --- | --- | --- |
| Ho over He (two halves of the held stack; references Fo, Fe): detail | 0.981 | 0.982 | 0.964 |
| Fo over Fe (two halves of the furnace stack; references Ho, He): detail | 0.996 | 1.006 | 1.041 |
| Placebo arms (Fo, He) over (Ho, Fe): detail | 1.005 | 1.011 | 1.041 |
| Noise, dark and smooth, all three nulls | 0.995 to 1.009 | 0.988 to 1.020 | 0.986 to 1.040 |

- The bootstrap intervals are narrow (often ±0.5 %), but the nulls stray by 2 % in B1 and B2 and by 4 % in B3. So the
  nulls, not the bootstrap, set what can be decided: **about 2 % in B1 and B2, about 4 % in B3.** DERIVED.
- The halves' nulls move because odd and even planes sit 20 units apart in focus, so each half is sharpest on
  different tiles. The placebo also holds the registration between the two captures.
- None of these nulls covers a second capture of the same condition; only the fold-free null below does.

**Fold-free** (`scripts/ff.py`, the audit's `measure_stack.work` unchanged; `scripts/ffa.py`): 73 tiles with no
clipping, a through-focus peak inside the span and a signal over 8 times one plane's noise, chosen on H. Summed signal
over the planes, X over H (power):

| Unit | F over H | D over H (null, held, about 45 min earlier) | H odd over even | F odd over even |
| --- | --- | --- | --- | --- |
| One exposure, B1 | 0.981 | 0.998 | 0.995 | 0.996 |
| One exposure, B2 | **0.937** | 1.008 | 0.990 | 0.995 |
| Four shots assembled, B1 | 0.977 | 0.998 | 0.994 | 0.991 |
| Four shots assembled, B2 | **0.920** | 1.006 | 0.984 | 0.975 |
| Four shots assembled, B3 | 0.869 [0.81, 0.93] | 1.035 | 0.715 | 1.163 |

- In power, B2 is 0.92 to 0.94 against a null of 0.98 to 1.01. In amplitude that is 0.96 to 0.97. It matches the
  finished picture's 0.958. MEASURED.
- The B3 row cannot be read: its odd-over-even null ranges from 0.72 to 1.16. Only the rendered B3 above is used.
- The one-exposure row is blur inside a single 1 s frame. The assembled row adds the members' misplacement. The two
  differ by 2 % of power, so most of the loss is blur within each exposure, not misregistration between the four
  shots. ARGUED from the two rows.
- Per plane, in capture order (assembled, B2, F over H): 0.75 for plane 1 (the refused group, 5 s after the furnace
  started), then 0.88 to 0.99 with no trend to the end of the stack (`results/ff.log`). One exposure, B1: 0.96 to
  1.01, flat. MEASURED.
- The fold-free "noise" (auto minus cross) reads 0.89 to 0.95 for F over H on these textured tiles. That is not
  noise: the term also holds signal that differs between the two green lattices, and blur lowers it. Here it can be
  fooled toward "less noise". The masters' noise on flat tiles (above, 0.98 to 1.00) is the reading to use.

## What else differed between the two stacks

They were taken 12 s apart, held first. Each item below is checked where it could be.

- **Lamp.** Its power read 161.1 to 161.7 W in H and 160.9 to 161.6 W in F. It had been on for 70 to 75 min. The
  masters' level, F over H, is 0.998 / 0.998 / 0.999 (R / G / B); fold-free it is 0.997. A 0.2 to 0.3 % dimmer
  furnace stack; it is removed by the tone matching and is far too small to matter. MEASURED.
- **Focus creep.** Through-focus peak, F minus H: -0.5 units [-1.0, -0.1] in B1, against a step of 20. It is
  negligible. The morning's dense stack sits 4.3 units from H, 40 to 60 minutes earlier, and still reads 1.00 in
  signal at the same positions. So creep of this size does not move the measure. MEASURED.
- **The subject or the stand moved between captures**, by 0.9 px across and 0.1 px down, with scale terms of about
  3e-5 (0.2 to 0.3 px across the frame). After the affine fit the residual is 0.03 px rms. That is registered out
  before measuring. MEASURED.
- **Camera warmth.** The camera had been on for 4202 s (H) and 4364 s (F). Both are past the warm-up rule ("warm",
  drift under 0.2 px/min). VERIFIED from the journals.
- **Order.** Held came first. A slow drift could favour one stack, but the fold-free null (D over H, about 45 min
  apart, both held) reads 1.00 to 1.01. So the time between captures does not produce a difference of this size here.
  ARGUED.
- **Restoration and alignment** behaved alike (same cutoffs; census 0.23 against 0.20 px). MEASURED.

## Pictures for the owner

`hold-picture/crops/`: `fine.png`, `edge.png`, `dark.png`, and `overview.png`.

- **Places.** Chosen by rule (`scripts/places.py`, `results/places.json`) from `tiles.json` and the two full renders'
  mean luma. No furnace-over-held ratio had been read; `places.py` and `crops.py` ran before `hp.py measure`.
  - fine: the subject tile with the most shared B2 detail;
  - edge: among the top tenth of shared B1 detail, the tile with the most coherent single orientation (the
    pronotum's edge);
  - dark: among dark and smooth subject tiles, the median-level one.
- **Crops.** Each is 384 x 384 px, native and unresized. A (left) is the furnace render F and B (right) is the held
  render H, with a 6 px white gap. Each picture carries the letters A and B in a corner and no other text.
- **Display transform**, one for every crop: linear value / 0.1766 (H's 99.9th-percentile luma), clipped, the sRGB
  curve. F is divided by its exposure scale. F is cut at H's origin moved by F's affine shift, rounded to whole pixels;
  up to 0.24 px of sub-pixel shift is left in place.

| Place | Centre (y, x) in H | B (held) origin | A (furnace) origin |
| --- | --- | --- | --- |
| 1 fine | 1152, 2688 | 960, 2496 | 960, 2495 |
| 2 edge | 5760, 2176 | 5568, 1984 | 5568, 1983 |
| 3 dark | 2688, 8064 | 2496, 7872 | 2496, 7871 |

- `overview.png` is H reduced 8 x 8 (box mean), 1188 x 792 px, under the same transform. Each place's square is
  outlined and numbered 1 to 3. Orientation only.
- The rule's "dark" place is a mid-green, defocused area: on this framing the subject fills the frame. The darkest
  third of subject tiles is not dark, and the ground (56 tiles) has no subject on it. So the third crop shows smooth
  tone, not shadow noise.
- At native size I see no difference between A and B in any of the three. ARGUED. The measured loss is 4 % of B2
  amplitude and 9 % of B3; the pair lane also found differences of about 10 % in the fine bands hard to see.

## What this cannot show

- **One pair, one subject, one furnace start.** There is no second furnace capture, so the furnace's own
  capture-to-capture spread is not measured. The held side has one (D, fold-free only).
- **Early in the furnace's run.** The furnace stack covers its first 2.5 min. The settle curve's furnace run lost much
  more after about 2 min (0.12 of B2 kept, single frames at the pronotum's edge). This stack shows no such fall by its
  end (per plane 0.88 to 0.99). Whether a stack taken later in a run, or during a longer run, loses more is
  UNVERIFIED. The difference may be the furnace's state, or the curve's unit (single frames, one position).
- **No visibility test.** Whether a 4 % B2 and 9 % B3 amplitude loss shows on a phone is the owner's judgement.
  ARGUED that it is hard to see at native size.
- **Rendered B3 rests on 69 textured tiles and one pair**; its null is 4 %. B1 cannot be decided at all (inside the
  null).
- **Group refusals.** The furnace stack's one extra refusal was rebuilt, not dropped, so it costs little at today's
  default. Under a gate that falls back to one shot it would cost a plane's noise (the pair lane's finding).
- **No CPU-fold render, no timings.** This was a measurement only; the engine states the folds are bit-identical.

## Labels

| Claim | Label |
| --- | --- |
| Finished picture, furnace over held: detail 0.982 / 0.958 / 0.909, noise 0.98 to 1.00 | MEASURED |
| Nulls stray by about 2 % (B1, B2) and 4 % (B3); what can be decided | MEASURED / DERIVED |
| Fold-free B2 signal 0.92 to 0.94 of held in power; held null 1.00 to 1.01 | MEASURED |
| Most of the loss is blur within an exposure, not misplacement between shots | ARGUED |
| Group counts 19/1/0 against 18/2/0; the extra refusal is witness motion on plane 1 | MEASURED |
| Lamp, focus, shift and camera warmth do not explain the difference | MEASURED / VERIFIED (each item above) |
| Capture folders unchanged | VERIFIED |
| Build identity `625fc01b4`; engine crates equal to `696f7c774` | VERIFIED |
| Crops look the same at native size | ARGUED |
| A longer furnace run costs more | UNVERIFIED |

## Scratch and processes

Scratch was `C:\strehl-scratch\impl\hold-picture\` (copies 7.3 GB, renders, tiles, reductions). It was deleted at the
end with one `Remove-Item -LiteralPath`. No process of mine is left running. Other lanes' renders interleaved through
the queue; my fold-free decodes ran on the CPU meanwhile. No timings were taken.
