# Lane screen-rest: which of the remaining items would show in a picture

Brief: [briefs/screen-rest.md](briefs/screen-rest.md). Branch `impl/screen-rest`, base main 28e5c599d. No engine
code was built or changed. Scripts, small results and pictures are in [screen-rest/](screen-rest/). Engineering
rule 57 applied to every item of the plan's section 14.5 that is not built, or built and off.

## The answer

**Corrected in part on 2026-12-14** by the independent review and this lane's follow-up (the last section). The
first answer stands below as handed back; where it differs, the follow-up holds.

- **Nothing left in the engine shows in a finished picture.** Twenty items were looked at. Five engine or
  capture items were measured, or planted at their claimed size, and could not be seen: P3, F5, P4's exact
  assembly, D9 and C2's loss. Four do nothing to the picture on candidate 10: P1, P6, P5 at the owner's tone, and
  the restoration's refusal near clipping. The rest are capture, report or format items with no pixel to show.
- **Two finish items show, and both are looks, not repairs.** D3 (hue held through the finish) and D4 (Relief)
  are plainly visible at native scale; D3 also at the Web size. Whether either is better is the owner's eye; this
  lane cannot settle it. The cheap next step for both is to send the owner the pairs, not to build.
- **One item needs a capture:** D8, the camera colour. Without a reference in the frame the pictures cannot say
  whether the colour is right, and D3's "held hue" is only as right as that colour.
- Counts: visible 2 (D3, D4); measurable, not visible 5 (P3, F5, P4 exact, D9, C2); absent 12 (P1, P5, P6, (R),
  R2, R4, R5, C3, C4, C7, D6, D7); needs a capture 1 (D8).

## Method

**The owner's finished pictures (MEASURED: hashes in `screen-rest/results/identities.txt`).** Five photographs
from the owner's library (`C:\Users\chris\Pictures\Strehl`, read only), each developed at full size with its own
saved recipe (`result.strehl-edits.json`, copied to scratch) by the installed build's command line, copied to
scratch: `strehl-cli.exe` SHA-256 `8cb96750...f2f9f3` (equal to
`C:\strehl-scratch\impl\integration\c10\package\strehl-cli.exe`, candidate 10), `strehl-cli develop --recipe
<recipe> --out full.tiff <library master>` (16-bit sRGB TIFF, exit 0 all five; `scripts/develop.py`).

| Tag | Photograph | Subject | The owner's recipe |
| --- | --- | --- | --- |
| scarab | `strehl-1796501579584-8236-0` | green-gold scarab, whole animal | ground key; no global edits |
| weevil | `strehl-1796502948836-8236-1` | blue weevil, whole animal | dark backdrop key; contrast +20, highlights -30, vibrance +50, saturation +10 |
| moth | `strehl-1796662060204-26336-0` | sunset moth, wing and body | contrast +20, highlights +30, vibrance +50, saturation +10 |
| harl | `strehl-1795373067952-16708-0` | harlequin beetle | highlights -50, blacks -100, vibrance +25, saturation +25 |
| striped | `strehl-1796517716087-30520-0` | striped green scarab | contrast +20, vibrance +50, saturation +10 |
| prod | product stack `stack-1796903300319-8919`, master `dbbd6f27...` | green scarab head (the plan's product stack) | default recipe (the owner never edited it) |

The library masters were rendered by the builds of 2026-12-05 to 07 (their `render.log`); the two from photograph
8236 had colour carry off and no restoration. So the engine items were judged on the product stack's master as
candidate 10 renders it as well: `dbbd6f27...` is candidate 10's default master on both folds (`integration.md`,
candidate 10, "masters as before"), copied read only from lane gate-windows' kept render
(`gate-windows/timing-tip-cold/out/product-cpu-B-1`, SHA-256 checked here: VERIFIED).

**The Web preset (DERIVED, an emulation).** The owner's only reduced preset is an HDR AVIF 2546 px wide with
sharpening 0.5 / 0.8 / 0.016 (`finish-export.md`). The command line has no reduced export, so `scripts/webcopy.py`
repeats the product's order on the developed picture (`finish-export.md`, "Where reduced pictures are written
today"): decode sRGB to display-linear, Mitchell (B = C = 1/3) to 2546 x 1697, the product's sharpening as
`crates/strehl-edit/src/sharpen.rs` writes it, encode. It is the SDR rendition of the preset, not the HDR file.

**Crops.** At most 400 px, native, no resampling; one display transform, the developed picture's own sRGB values
rounded to 8 bits (`scripts/sr.py`); origins in every file name (full-size picture coordinates; `web` crops in the
Web copy's). No gain anywhere. Proxies for an item (a correction worked outside the engine) are named as such on the
picture and labelled DERIVED.

**Controls.** For each item about contrast or a pattern: a plant of the claimed size and of larger sizes on the same
crop (`scripts/plant.py`), and, where the plant is not seen, a plant the eye does see, so that "not seen" is a
statement about the defect and not about the viewer. Visibility verdicts are this lane's eye (ARGUED), on crops
saved for the owner.

## The items

One row per item. "Visible" means seen at native scale in a finished picture at the owner's settings.

| Item | Defect it claims to remove; where it would show | Where looked | What was seen | Best case | Verdict | Label | Size of work |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **D3** hue held through the finish | golds turn redder in the mid tones and yellower in the highlights; glint cores stick at a saturated plateau | hue of every subject pixel against its master, six pictures; crops on moth, harlequin, scarab; Web regions on harlequin and moth | orange-gold drifts from -5 deg (mid tones) to +7 to +12 deg (highlights) on the moth and the harlequin; greens and blues within 3 deg on every subject | held-hue proxy: the harlequin's orange band turns salmon at full size and at Web size; the moth changes a little; the scarab's yellow ridges turn cream with pink points in the cores (a proxy fault, or the risk the specification names) | ~~visible; which is better is the owner's eye~~ **corrected 2026-12-14: visible only as a small change.** The lane's proxy took the master's hue, which strips the owner's recipe and clips negative channels (the review, VERIFIED). The review's specification-stage proxy keeps the harlequin golden, with paler brightest hairs; fit to show the owner on the SDR path, with limits (follow-up, section 3) | drift MEASURED; proxy DERIVED; eye ARGUED | per-pixel OKLab finish and a shader twin; about a week with review and the preview timing; small speed risk |
| **D4** relief (a local Laplacian step) | form in the elytra, cuticle between glints; a look, not a defect | proxy on scarab, striped, harlequin, moth | dark pits and hair roots lifted, glints a little less brilliant; the ground untouched (0 pixels changed) | proxy on display values at beta 0.6 | ~~visible as a look; taste, not a defect~~ **corrected 2026-12-14:** at the specification's stage with the exposure matched on the subject, Relief lifts the darkest tenth by 1.2 to 1.6 stops at the same mean brightness; a modest look, visible side by side (follow-up, section 3) | DERIVED; eye ARGUED | large: a device pyramid operator, a cached gain texture, an interactive-speed risk (the numpy reference is 8.3 s a megapixel) |
| **P4** exact assembly (`STREHL_PIXEL_SHIFT_ASSEMBLY=exact`) | grain and colour detail where groups are rebuilt or folded as one shot | candidate 10 renders, exact against default: the product stack (2 s, 52 planes; today 36 assembled, 16 rebuilt) and night 5's A1 (1 s, 32 planes; today 32 assembled) | product: mean difference 0.59 codes over lit pixels, 0.7 % over 5 codes; the worst 400 px tile (3.1 codes rms) shows no difference to the eye at full size or at Web size. A1: worst tile 0.7 codes rms | the switch exists | **measurable, not visible**: windows-first (on since 2026-12-12) already took the one-shot and most rebuilt groups that made P4's case | renders and differences MEASURED; eye ARGUED | built; leave off |
| **P3** the gather | finest band 7 % lower in amplitude in patches 150 px apart | moth, harlequin, weevil, full size | nothing; plants of 7, 21 and 50 % not seen; the band removed everywhere is seen (softer) | none cheap (an engine kernel) | **measurable, not visible**; at Web size the band is past the copy's Nyquist (0.25 to 0.5 cycles a full-size pixel is 0.93 to 1.87 a Web pixel). Stands (the review); **note 2026-12-14:** the "7 %" plant was under half the claimed size (the review measured 0.94 of B3 power against 0.857 claimed); the 21 % plant is about the claim | plants MEASURED; eye ARGUED; Web DERIVED | +3 % GPU, +5 % CPU estimated by the plan; not worth it |
| **F5** veil behind a defocused foreground | a layer behind a hair 3 % lower in contrast (6 % of the hair's, the master keeps half) | harlequin, moth, weevil | plants of 3 % and 10 % in a 24 px band not seen; 40 % faintly seen | none | ~~measurable, not visible~~ **corrected 2026-12-14:** the plant removed detail; the defect adds light. Planted as specified by the review: at the edge of visibility at its claimed size, seen at 12 %. Still no lane (needs F4) | plants MEASURED; eye ARGUED | per tile after F4 (not built) |
| **P5** the shared dark pattern | a grain floor in the deepest shadows | darkest 30 % of scarab, weevil, moth crops | the record's 0.36 DN rms adds 0.01 to 0.10 of an 8-bit code rms at the owner's tone; the 8-bit file's own rounding is 0.29; five times the pattern not seen | none | **absent** at the owner's tone (keyed or dark ground is 0 anyway) | DERIVED (assumes 1.0 of the master is 15 871 DN, white less black of a 14-bit RAW) | 61 MB a map, a dark-frame procedure |
| **P6** filled blue rows (`STREHL_FILLED_SITES=noise`) | blue noise and hit detection on one row pair in six | product master, `p6.md` | `noise` changes no byte of the master (GPU and CPU fold); the row pattern reads 0.0 to 0.6 % in the master (se 1 %) | the switch exists | **absent** | MEASURED (`p6.md`) | built; nothing to show |
| **P1** one level per plane | tone that follows depth from the lamp's wander | product master, `matched-fusion.md` | the stack's own wander (0.144 % rms) moves the master 0.018 % rms | the switch exists on its branch | **absent** | MEASURED (`matched-fusion.md`) | needed only under F2 or a flash, both stopped |
| **(R)** refusal near clipping | an unrestored, softer picture when a well-exposed short stack has too few clean tiles | candidate 10's renders of night 5's ten arms (1 s, 3.2 s and 5 s, 8 to 32 planes; lane expose-long's logs, read only) | every finished arm reads "optically restored" (8 of 8; D1 and D3 were still rendering) | none needed | ~~absent on candidate 10~~ **overturned 2026-12-14 (the review):** candidate 10 writes night 5's 5 s, 8-plane stacks (D1, D3 and the product-path D1) unrestored; the lane's "8 of 8" missed the two logs that fail. Left to the exposure lane | VERIFIED from logs (`screen-rest/results/r-refusal-night5-c10.txt`) | none |
| **R2** the lens's measured transfer | delivered sharpness about 0.6 of the restoration's own target | records | nothing alone (the specification); its gain arrives with R3, which the owner declined ("i prefer today's in both crops") | none | **absent** alone; close with R3 | ARGUED from the specification and the owner's decision | a calibration ladder |
| **R4** a field map | corners restored differently from the centre | records (`restoration.md`, R4) | f/7.1 : f/8 power flat to 0.86 to 0.91 across the field | none | **absent** | MEASURED by the research round | none |
| **R5** two gauges | none in pixels (two report lines) | specification | no pixel changes by design | none | **absent** (not a picture item) | ARGUED | small |
| **C2** the measured step | none at the owner's step; saves planes | `step-gap.md` | step 20 loses at most 3.4 % on thin structures (null up to 1.9 %) | none | ~~measurable, not visible (its loss at a coarser step); no picture gain, a capture-time saving~~ **screened 2026-12-14 for its near-end red:** not found. The moth's span already passes its nearest surface by 34 units or more (the claim asks 25); on the product scarab red's fine detail falls towards the near end, but blue's falls more, so the fall is the surface, not red's focus (follow-up, section 2) | MEASURED (`step-gap.md`) | built, off |
| **C3** stillness from RAWs | none in pixels (a figure before a stack) | `c3c2.md`, `frame-blur.md` | the picture's gain is a still stand, which the hold already buys | none | **absent** as a picture gain | ARGUED | built, off |
| **C4** aperture | f/7.1 detail 10 to 12 % finer, only after a rebuilt restoration | records | f/8 already wins as a finished picture (rig-verified 2026-12-07); R3 declined | none | **absent** now | MEASURED by the records | rig time |
| **C7** the time between shots | none in pixels (capture time) | specification | 3.1 s of a group is camera overhead | none | **absent** (not a picture item) | MEASURED by the records | an hour in the lab |
| **D6** gain-map export | none in pixels (one file for SDR and HDR) | specification | a file format | none | ~~absent (not a picture item)~~ **overturned 2026-12-14: visible.** The owner's Web file is an HDR AVIF with no gain map. Firefox (bug 1793091, open) shows it at about 2 % of the SDR picture's light, near black; a reference-white path clips the brightest scales (moth: 2.2 % of the picture at white against 1.2 % in the SDR export) (follow-up, section 1) | ARGUED | export work |
| **D7** a noise map | none directly | specification | inputs for guards | none | **absent** (not a picture item) | ARGUED | fold work |
| **D8** camera colour | a white balance and a colour matrix that are not measured | the pictures cannot judge colour without a reference | nothing to compare against | none | **needs a capture**: one frame of a colour chart under the lamp at f/8, ISO 100, the owner's shutter | ARGUED | a chart frame and a fit |
| **D9** learned restoration | 23 to 35 % of fine noise power | records (`finish.md`, D9) | invisible at native scale | none | **measurable, not visible** | MEASURED by the records | kept on file |

## D3 in detail

**The drift (MEASURED, `scripts/d3hue.py survey`, `screen-rest/results/d3-survey-<tag>.json`).** Every sixth pixel of
the subject (master chroma over 0.08 of its lightness, picture chroma over 0.02), OKLab hue of the developed picture
less the master's hue, median per band of picture lightness, bands with at least 2 000 pixels:

| Picture | Orange-gold (hue 45 to 100 deg) | Yellow-green | Green | Cyan-blue |
| --- | --- | --- | --- | --- |
| moth | -5.2 (L 0.35) to +6.9 (L 0.85) | -2.4 to +1.1 | -2.0 to +0.9 | -1.9 to +2.1 |
| harl | -2.7 (L 0.35) to +7.3 (L 0.75); +11.6 at L 0.85 (551 px) | | | |
| scarab | -3.8 to +2.1 | -0.6 to +0.4 | -1.6 to -0.6 | |
| weevil | | | -2.6 to +0.2 | -1.8 to +3.3 |
| striped | | -0.1 to +1.4 | -1.6 to -0.4 | |
| prod | -8.1 (L 0.25) to +1.6 | -1.2 to +0.9 | -1.5 to 0.0 | |

This is what the specification describes (golds -9 to +8 deg on its prototype), on the owner's own pictures with
the owner's vibrance and saturation in them. It is large only on orange and gold.

**The proxy (DERIVED, `scripts/d3hue.py crop`, `scripts/webab.py`).** The picture's OKLab lightness and chroma, the
master's hue, chroma cut at constant lightness and hue into sRGB. It is not the specification's OKLab finish (it
keeps the product's chroma exactly), only an answer to "what would held hue look like here". Pictures:

- `screen-rest/pictures/d3-harl-full-x6800-y3000-s400-today-vs-heldhue.png`: the orange hair turns from golden to
  salmon. Plain at a glance. The cream hairs beside it barely change (the control: near-neutral colour must not move).
- `d3-harl-web-region-x6300-y2500-s1494-to400-today-vs-proxy.png`: the same at Web size; still plain.
- `d3-moth-full-x1600-y1400-s400-today-vs-heldhue.png` and `d3-moth-web-region-x1200-y1000-...`: a small change.
- `d3-scarab-full-x6400-y3000-s400-today-vs-heldhue.png`: the yellow ridges go cream, and pink points appear in the
  brightest cores, where the master's hue is set by fused or clipped samples. That is the risk to look for in a build.

So D3 is the one engine-side item in this list that a viewer sees. Whether held hue is better is not settled by
seeing it: the master's hue is only as right as the camera colour (D8, not measured), and the owner may prefer the
golden turn. The cheap next step is to send the owner the harlequin pair, full and Web.

## D4 in detail

`scripts/d4relief.py` runs the research round's operator (`experiments/frontier-2026-12-10/rendering/llf.py`, sigma 1
stop, beta 0.6, residual about the subject's median) on the display-linear luminance of the developed picture, a
1 600 px window around each crop, and applies its gain to the three channels; pixels at or under 1e-3 (about 3 sRGB
codes) keep their value, so the ground is untouched (0 changed pixels in every crop, MEASURED). The specification
runs it on the master before the finish, so this is a proxy for the look (DERIVED). The first run took near-black
ground into the subject's median and darkened the striped beetle; the threshold fixed it (kept in the record as a
trap). Pictures: `d4-harl-...-relief0.6.png` (the dark pits and the hair roots open up, the orange flattens),
`d4-scarab-...`, `d4-striped-...`, `d4-moth-...`. Visible on every crop, and a matter of taste; the owner has said
no to a body lift and wants a pure black ground, which this keeps.

## Controls for the contrast items (P3, F5, P5)

- **P3** (`p3-plant-<tag>-full-...-s300.png`, moth, harlequin, weevil): the finest band (`lin - blur(0.9 px)`) lowered
  by 7, 21 and 50 % at the gather's half phase on both axes, falling to 0 at phase 0, period 150 px. Not seen at
  any depth by this lane's eye. Control the eye can see: the band removed everywhere
  (`p3-control-<tag>-...-finestband-removed.png`): the scales go soft. MEASURED plants; ARGUED eye.
- **F5** (`f5-plant-<tag>-full-...-s300.png`, harlequin, moth, weevil): detail under 0.25 cycles/px lowered by 3, 10
  and 40 % in a diagonal band 24 px wide. 3 and 10 % not seen; 40 % seen faintly as a soft diagonal on the moth.
- **P5** (`p5-plant-<tag>-full-...-s300.png`, scarab, weevil, moth): a fixed white pattern of 0.36 DN rms, carried
  through the local slope of the picture's tone against its master (0.27 to 1.71 display-linear per master unit),
  adds 0.013 to 0.104 of an 8-bit code rms in the darkest 30 % of each crop (MEASURED on the plant; `results/plants.jsonl`).
  The 8-bit file's own rounding is 0.29 code rms. Five times the pattern is not seen.

## P4 in detail

**Renders (MEASURED, `results/p4-renders.txt`, `results/p4-log-<arm>.txt`).** `scripts/render.py` (lane
expose-long's script: the desktop's render environment, every inherited `STREHL_*` removed, a fresh private
`STREHL_CACHE_DIR` per arm holding a copy of the owner's cutoff store
`C:\Users\chris\AppData\Local\strehl\warpmaps\optical-cutoffs.json`, SHA-256 `e5fb8436...`; the GPU queue and
`gpu.lock`; 35 GB of free memory first; below-normal priority). Alignment was isolated by the private cache per
arm, not by `STREHL_WARPMAP`: a named map must already exist (`f4-proto.md`, "What was run"). Candidate 10's CLI,
GPU fold, all exit 0, capture listings unchanged:

| Arm | Capture | Switch | Master SHA-256 |
| --- | --- | --- | --- |
| prod-default | `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919` | none | `dbbd6f27...` (candidate 10's expected default: VERIFIED) |
| prod-exact | the same | `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | `b203a0e6...` |
| a1-default | `C:\strehl-scratch\impl\rig\caps\night5\stack-1797245186087-52011` | none | `4a6aeac4...` (equal to lane expose-long's A1: VERIFIED) |
| a1-exact | the same | `exact` | `58b30fd1...` |

Under `exact` every group was assembled exactly (52 of 52, 32 of 32); the worst product groups carry noise factors
up to 1.80 / 1.20 / 1.80 in the log. Both arms of both stacks restored.

**The pictures (MEASURED, `scripts/p4cmp.py`, `results/p4-prod-default-vs-prod-exact.json`,
`results/p4-a1-default-vs-a1-exact.json`).** Both masters developed with the default recipe and given the Web
emulation. Difference over lit pixels, the largest channel, 8-bit codes:

| Stack | Full size: mean / p99 / share over 5 codes | Web: mean / p99 / share over 5 codes | Worst 400 px tile, rms |
| --- | --- | --- | --- |
| product, 2 s | 0.59 / 4.07 / 0.67 % | 0.46 / 1.47 / 0.04 % | 3.1 codes at (7800, 3200) |
| A1, 1 s | 0.39 / 1.82 / 0.05 % | 0.21 / 0.85 / 0 | 0.7 codes at (9000, 5800) |

The measure sees the change; the eye does not. `pictures/p4-prod-default-vs-exact-full-x7800-y3200-s400.png`, the
worst tile of the product stack, is the same picture twice to this lane's eye, and so is its Web crop. The
difference is grain-sized and spread out. On A1, the kind of dim stack where P4's case was strongest under the
old gate (planes folded as one shot), windows-first already assembles every group, so exact has almost nothing
left to change. The open question in `p4b.md` (on stack D the restoration measured exact planes as sharper and
restored them less) is not reached by this result. Not done: a placed control of a visible P4 difference; the
measure's zero on a master against itself is its only control here.

## The three items most worth building next

Only two items show at all, so the third place goes to the capture that decides whether the first is right.

1. **D3, hue held through the finish.** What the owner would see: the harlequin's orange hair stays the colour it
   has in the master (salmon) instead of turning golden in its highlights; golds on the moth shift a little; greens
   and blues do not move. First step, no build: send the owner
   `pictures/d3-harl-full-x6800-y3000-s400-today-vs-heldhue.png` and the Web pair, and ask which the owner prefers.
   Build only on a yes: about a week with review and the preview timing; per pixel, small speed risk; watch the
   glint cores (the proxy's pink points on the scarab).
2. **D4, Relief.** What the owner would see: dark pits and hair roots opened, glints a little less brilliant, the
   ground still black. A taste; send `pictures/d4-harl-full-x6800-y3000-s400-today-vs-relief0.6.png` and the
   scarab pair. Build only on a clear yes: large (a device pyramid operator and a cached gain texture), with a real
   risk to interactive speed.
3. **D8, camera colour: one chart frame.** Not a build but a capture: one frame of a colour chart under the lamp at
   f/8, ISO 100 and the owner's shutter. What the owner would see after it: possibly nothing, or a small change of
   colour everywhere; it is also what tells D3 whether the master's hue is the right target.

## Items to close, with their evidence

- **P3** (the gather): planted at 7, 21 and 50 % on three subjects and not seen; past the Web copy's Nyquist.
- **F5** (the veil): planted at 3 and 10 % on three subjects and not seen.
- **P4's exact assembly**: rendered on two stacks; the worst tile differs by 3.1 codes rms and is not seen. Keep it
  off; windows-first took its gain.
- **P5** (the dark pattern): adds a tenth of a code or less at the owner's tone, under the file's own rounding.
- **P6** (`noise`): the master's bytes do not change (`p6.md`).
- **P1**: the lamp's own wander moves the master 0.018 % rms (`matched-fusion.md`).
- **(R)** the refusal near clipping: every finished night-5 arm on candidate 10 is restored.
- **R2, R4, R5, C4**: no pixel change alone; R2 and C4 wait on a restoration change the owner declined (R3).
- **C2, C3, C7, D6, D7**: capture-time, report or format items; nothing to show in a picture.
- **D9**: invisible at native scale in its own record.

## Files

- Scripts (`screen-rest/scripts/`): `develop.py`, `webcopy.py`, `sr.py`, `thumbs.py`, `d3hue.py`, `d3find.py`,
  `webab.py`, `d4relief.py`, `plant.py`, `render.py` (lane expose-long's render script with this lane's paths),
  `batch.sh`.
- Results (`screen-rest/results/`): identities, the D3 surveys, the plants, the restoration lines of night 5, the P4
  render records.
- Pictures (`screen-rest/pictures/`, added with `git add -f`).
- Scratch: `C:\strehl-scratch\impl\screen-rest\` (7.1 GB: developed pictures, Web copies, four renders) was
  deleted at the end, one `Remove-Item -LiteralPath` per subfolder. Under rule 58 the renders are replaced by their
  commands (`scripts/batch.sh`, `scripts/develop.py`, `scripts/webcopy.py`, `scripts/p4cmp.py`), the build identity
  and the SHA-256 of every master, developed picture and Web copy (`results/identities.txt`, `results/p4-renders.txt`).
  No review of them is scheduled. The captures and the owner's library were read only and are untouched.

## Follow-up of 2026-12-14, after the independent review

The review (`reviews/screen-rest.md`, branch `impl/review-screen`, d25d877cf) was read in full. Its corrections to
D3, D4, F5, (R) and P3's plant sizes are accepted. The table above is corrected in place, with the old verdicts
struck. The coordinator asked for three follow-ups. New scripts are in `screen-rest/scripts/` (`d6.py`, `c2red.py`,
`c2blue.py`, `d4match.py`), results in `screen-rest/results/`, and pictures in `screen-rest/pictures/`. The same
build was used: candidate 10's CLI, SHA-256 `8cb96750...`, copied to scratch. No GPU render was needed.

**Corrected answer.** Nothing in the engine shows. Two items do show:
- D6: the owner's Web file is broken for Firefox viewers on SDR screens, and changed for others.
- D4: Relief is visible as a look.

D3, as specified, is a small change. Counts now: visible 3 (D6, D3 small, D4); measurable, not visible 4 (P3, F5 at
the edge, P4 exact, D9); occurs 1 ((R), with the exposure lane); absent or not found 11 (C2 near-end red not found,
P1, P5, P6, R2, R4, R5, C3, C4, C7, D7); needs a capture 1 (D8).

### 1. D6: the owner's Web file on an SDR screen

**What the file is (VERIFIED by reading the bytes).** The owner's one real Web export in the library
(`strehl-1794242079224-12992-0\green-gold-scarab-result-Web.avif`, 2546 x 1697) carries `colr nclx` 9 / 16 / 9,
full range. That is Rec.2020, PQ. It has a `clli` box and no gain map (no `tmap`, `altr` or `grpl` box). The
installed build's `develop --hdr` writes the same kind of file. The library folder's master is a different subject
(the white beetle), so the real file has no SDR twin made from the same edits. It enters below only for its levels:
peak 225 nits, 99.9th percentile of luminance 110 nits.

**What was made (DERIVED).** For harlequin, moth and scarab, the owner's recipe went through candidate 10's
`develop` twice: once as an SDR 16-bit TIFF, once as an HDR AVIF (`--hdr --quality 100 --speed 10`). Both were
reduced to 2546 px the product's way. For the HDR file that means Mitchell in linear light, then the product's
sharpening on PQ-coded luminance (`d6.py make`). AVIF was decoded with `imagecodecs.avif_decode` (libavif,
10-bit), then PQ to nits, then Rec.2020 to BT.709.

**How an SDR screen shows it.** A browser's path could not be reproduced here. Chrome's tone-mapping curve for
PQ stills is not documented in what I could read, so three arms bracket it:
- **A, reference white, clip.** 203 nits maps to SDR white and every channel clips there. Chromium maps PQ
  0.581 (203 nits) to SDR white where it does no tone mapping (commit 4ec54d51, VERIFIED from the commit text).
- **B, reference white with a roll-off.** The BT.2390 EETF on max(R, G, B), from 1000 nits down to 203. This
  stands in for a browser's tone mapper; whether Chrome's curve looks like it is UNVERIFIED.
- **C, Firefox.** Mozilla bug 1793091 is open as of December 2026, with no fix version marked. Per the bug,
  qcms takes PQ 1.0 (10 000 nits) as full output, so content with a 203-nit reference white lands near 0.02 of
  white and looks almost black (VERIFIED from the bug page; not run in Firefox).

**What a viewer sees (MEASURED on the arms; `results/d6-<tag>.json`).** Mean light of the whole Web picture against
the SDR export of the same edits, and the share of the picture at white:

| Picture | HDR peak, p99.9 (nits) | A: light, share at white | B: light, share at white | C: light | SDR export: share at white |
| --- | --- | --- | --- | --- | --- |
| harlequin | 221, 127 | 1.00, 0.06 % | 0.97, 0 | 0.020 | 0.10 % |
| scarab (ground key) | 1064, 230 | 1.02, 0.23 % | 0.96, 0.01 % | 0.022 | 0.11 % |
| moth | 1199, 420 | 1.08, 2.2 % | 0.99, 0.14 % | 0.024 | 1.2 % |

The ground stays at code 0 in every arm, wherever the SDR export's ground is 0 (MEASURED).

Pictures: `pictures/d6-<tag>-web-<region>-...-sdr-vs-A-B-C.png`, at native Web pixels with one sRGB encode. Each
shows the SDR export, then A, B and C, for highlights, saturated colour, shadows and the ground.

- On the moth's bright scales, A turns more scales flat yellow-white than the SDR export does. B is close to the
  SDR export and a little darker. C is near black. All visible side by side (ARGUED).
- On the harlequin, which the recipe keeps under 221 nits, A and B are the SDR picture to the eye.

**Verdict: visible; the most visible defect this lane found.** A Firefox viewer sees the owner's Web picture almost
black, today. A Chrome viewer sees something close to the SDR picture. On a bright subject its highlights may clip
harder or sit a little darker than the owner's SDR rendition, depending on the curve, which the file does not
control.

D6 (a gain map with an SDR base) is the specified cure. It needs encoder work, and its size is not measured here.
A cheaper decision comes first, and it is the owner's: export the Web copy as SDR, or as SDR beside the HDR file.
The one-file convenience is what D6 then adds. The real file's levels (225-nit peak) show that the owner's older
picture would be no brighter than reference white under A or B. Under C it would be just as dark.

### 2. C2: the near-end red

The claim (capture.md, C2 step 4): red is sharp at larger lens units than green, and larger units focus closer.
So where the span ends at the nearest surface, red is soft there. The span should run past that surface by red's
offset plus one coherent width: about 25 units near focus 22 600, and 76 to 104 units near 56 500.

**How far the owner's spans already run (MEASURED, depth maps, confident cells only).**
- Moth: stack `...2293`, 99 planes, step 8 ascending from 22 265, so the near end is the last plane. Its nearest
  confident surface is 4.2 planes (34 units) from the end at the 0.1st percentile, and 6.4 planes at the 1st.
  That already exceeds the claimed 25 units.
- Product scarab: 52 planes, step 20, 55 760 to 56 780. 1.7 % of its confident cells lie within 4 planes
  (80 units) of the end, and 5.2 % within 6. This is the only place where the claim can act.

**Red against green there (MEASURED, `c2red.py`, 32 px tiles, depth from the render's map).** On the product
master `dbbd6f27`, fine-band (0.15 to 0.35 cycles/px) rms of red over green, each over its own mean, median by
planes to the near end:

| Planes to the end | 2-3 | 3-5 | 5-8 | 8-15 | 15+ |
| --- | --- | --- | --- | --- | --- |
| Tiles | 49 | 262 | 212 | 402 | 4 149 |
| Red / green | 1.43 | 1.63 | 1.44 | 1.87 | 2.20 |
| Control, blue / green (`c2blue.py`) | 1.28 | 1.37 | 1.33 | 1.48 | 2.39 |
| Plant: red blurred 1.2 px within 6 planes | 0.51 | 0.59 | 1.07 | 1.87 | 2.20 |

- The measure sees a planted near-end red blur (control).
- Red does fall towards the near end, but blue falls further. Blue's best focus lies inside the span there, so
  the fall is the surface (the head's front against the elytra), not red's focus.
- Red over blue is higher near the end (1.09 to 1.19) than in the middle (0.92).

The native crop at the near end (`pictures/c2-prod-full-nearend-x7720-y3768-s400-vs-mid-...png`) shows sharp green
scales and no red softness to the eye. The subject carries little red.

**Verdict: not found.** The moth's span covers the claim. On the scarab the measure cannot tell red's focus from
the surface, and nothing is seen (MEASURED, ARGUED). A red subject near its span's end is the place to look again,
for example the harlequin if a depth map is kept.

### 3. D3: the review's proxy, checked as an adversary; D4 at the specification's stage

**D3, `reviews/screen-rest/scripts/d3spec.py`.**
- **Stage: faithful.** I read the product's code (`crates/strehl-edit/src/image.rs`, VERIFIED):
  - `display_linear` applies the owner's recipe, then today's shoulder;
  - `display_finish` applies the knee, then `gamut_map` (the grey blend), then per channel the sRGB code and
    `x + (3x^2 - 2x^3 - x) c`, with the baseline's c;
  - nothing in the full-size sRGB export runs after the finish (`export-pipeline.rs`, `sdr_value`, `run_stages`).

  So inverting T per channel recovers the colour as it stood after the recipe, the shoulder, the knee and the
  grey blend. The owner's recipe is kept.
- **Operation and colour space: faithful.** It runs on OKLab from linear BT.709. It applies steps 2 to 5 as
  specified, with kappa 1, on the luminance curve. Its controls pass.
- **One fault: it starts one step late.** D3 replaces the grey blend ("Where": `display_finish`, replacing the
  grey blend and the per-channel encode and contrast). The proxy starts after the blend. Wherever the knee left
  a colour outside sRGB, the proxy inherits the blend's hue turn instead of D3's chroma cut at constant hue.
- **How much (MEASURED, `results/d3-review-boundary.json`).** These are the reconstructed colours sitting on the
  sRGB boundary, the blend's mark:

  | Crop | Share of lit pixels | Share of saturated pixels | Proxy's hue change, boundary / inside |
  | --- | --- | --- | --- |
  | harlequin | 8.2 % | 12.9 % | -8.4 / -0.3 deg |
  | scarab | 1.5 % | 8.7 % | |
  | moth | 1.3 % | 5.3 % | |
  | harlequin Web region | 3.2 % | 12.0 % | |

  On those pixels the proxy shows the blend's residue, not D3.
- **It shows only the SDR path.** The owner exports HDR Rec.2020 for the Web, and D3 changes the HDR finish too.
  Given section 1, what most viewers see of the owner's Web file is a browser's mapping of the HDR file, which
  this proxy does not show.

**Fit to show the owner?** Yes, as "D3 on the SDR path, approximately", with two labels:
- the most saturated tenth of the orange is approximate;
- the Web file is HDR, and its look in browsers is a separate question (D6).

It must not be shown as the Web picture. My own proxy should not be shown at all (the review is right).

**D4 at the specification's stage, exposure matched (`d4match.py`, DERIVED).**
- Method: the review's operator and stage (master luminance, whole-picture subject pivot, the owner's recipe,
  candidate 10's `develop`). Then one global exposure factor on the relief gain, found by a secant over at most
  four develops, so that the crop's subject mean display-linear luminance equals today's to 1 %.
- Results, display luminance change against today, p5 / p50 / p95 of the subject, in stops:

  | Subject | Factor | Unmatched | Matched | Ground |
  | --- | --- | --- | --- | --- |
  | harlequin | 1.38 | -0.62 / -0.50 / +0.98 | -0.08 / -0.01 / +1.57 | unchanged (0 of 239 px) |
  | scarab | 1.78 | -1.53 / -0.25 / +0.27 | -0.25 / +0.51 / +1.16 | not in the crop |

- Pictures: `pictures/d4-harl-full-x6800-y3000-s400-today-vs-specstage-relief0.6-unmatched-vs-matched.png` and the
  scarab's.
- What I see (ARGUED). Once matched, the harlequin is today's picture with the pits and hair roots opened. On the
  scarab, the brown cuticle between the yellow ridges is lighter and the ridges are unchanged. Both are visible
  side by side; both are modest; neither looks processed at beta 0.6.

**Verdict.** Relief shows as a look worth one question to the owner: the matched pair, nothing built. Two risks
go with the question:
- It lifts the body's darks by up to 1.6 stops, close to what the owner has refused as a body lift (Q47).
- Its cost is large (a device operator), and that cost is not measured.
