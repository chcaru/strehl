# Audit of 2026-12-08: where does the picture still lose?

The owner asked what comes next, image quality or speed; the root proposed an audit of where
the finished picture still falls short of what the capture holds. Owner, 2026-12-08:
"yes. deep analysis into this."

The question is a **loss budget**, measured, not another list of ideas (two surveys already
hold about 490 items: [survey 1](../../docs/proposals/2026-11-improvement-opportunities.md),
[survey 2](../../docs/proposals/2026-12-improvement-opportunities-2.md)). For each stage from
the subject to the exported file: how much detail, tone, colour or cleanliness it loses on
real stacks, in comparable units, with the controls that make the number believable, so the
next round can go after the largest loss first.

| Lane | Stage | Record |
| --- | --- | --- |
| capture | What the RAWs carry and what limits it: focus sampling against depth of field, aperture and diffraction, the lens and converter, sway and drift inside and across four-shot groups, exposure and noise at the finest bands. What the best single aligned frame holds at each spot. | [capture.md](capture.md) |
| merge | From aligned frames to the linear master: placement residuals, resampling, pixel-shift assembly, demosaic, the fold's selection and averaging, depth edges and halos, the glint layer, highlight fusion, restoration. The master's detail at each spot against the best the frames hold there. | [merge.md](merge.md) |
| finish | From the master to what the owner sees and exports: develop (tone, ground, colour, gamut knee), any sharpening or restoration, the desktop's display path, export encoding; plus a defect census at native crops (halos, banding, zipper, fringes, ghosts, seams) across subjects. | [finish.md](finish.md) |

The root folds the three into one ranked loss budget here (section "Loss budget") and
names the next round's targets. Rig captures needed by a lane are requested from the root,
who runs them on rig nights; lanes do not touch the rig, the Pi or the camera.

Rules as in the software round of 2026-12-07 (locks in `C:\strehl-scratch\sw\locks\`,
render.lock for every render, host-quiet.lock honoured before builds, tests and renders, no
timings while the owner games, capture corpora read-only, scratch cleaned up).

## Loss budget (root, 2026-12-08)

Folded from [capture.md](capture.md), [merge.md](merge.md) and [finish.md](finish.md). Shared
unit (capture lane, adopted by merge): contrast power or amplitude in bands B1 0.06-0.15, B2
0.15-0.30, B3 0.30-0.50 cycles per photosite on 256 px tiles; finish uses its own b0 (2-6 px
periods) on display codes. Labels are the lanes'; every number is author-run and **no
independent review has been done** (owed before any of this becomes a default change).

Ranked by what it costs the finished picture and how directly a fix reaches it:

| # | Loss | Stage | Size | Label | Lever |
| --- | --- | --- | --- | --- | --- |
| 1 | Noise in the finest band and in dark tones: the body sits 6-8 stops under the clip because glints set the exposure | capture | one group keeps 0.77 of B3 at life size, 0.49 at closest focus; dark tiles 0.22-0.67; averaging every group in focus still leaves 0.73 / 0.48-0.55 | MEASURED / DERIVED | expose the base for the body and let the highlight tiers carry the glints; more light (R3) |
| 2 | The fold keeps less than the frames share | merge | amplitude 4-7 % lost (butterfly), 10-23 % (scarab), up to 18 % of B3 (close weevil), before restoration | MEASURED | local placement correction before the fold; find what the fold averages on the scarab |
| 3 | Placement residuals between adjacent planes, vertical about twice horizontal | merge | 0.11 / 0.42 / 0.21 px rms (butterfly / scarab / weevil); up to 14 % of B3 on the scarab | MEASURED residuals, DERIVED cost | as 2 |
| 4 | Fold seams: thin arcs on smooth curved surfaces, amplified by restoration | merge | U (extra B3 power in noise units) 1.69 weevil, 1.53 scarab, 0.41 butterfly; restored 2.47 / 4.49 / 0.61 | MEASURED, cause ARGUED | as 2 |
| 5 | Gather kernel (Catmull-Rom) | merge | about a quarter of B3 amplitude; Lanczos-3 would keep about 10 % more but is refused on four-shot stacks | DERIVED | a sharper gather for pixel-shift assembly |
| 6 | Sway at closest focus | capture | 12 % of B3 between members (22 % worst quarter); a 1 s group keeps 0.53 of B3 against 1/4 s | MEASURED | rigid frame; R2 measures what 1/4 s itself loses |
| 7 | Ground not pure black without a ground key | finish | desktop 13-18 % of ground at codes 1-2; engine photograph 63-83 % on three of four subjects | MEASURED | toe reaching 0 below black; key seeded whenever measured |
| 8 | 8-bit view banding in smooth defocused areas | finish | 11-41 % of smooth pixels on treads of 8 px or more; TPDF dither 2-7 % | MEASURED | dither before `as u8` |
| 9 | Restoration at depth edges (bead rims) | merge | B3 0.70 against fold only's 0.82 on straddling tiles; elsewhere restoration gains 1.08-1.74 at 1.3-3x ground noise | MEASURED | depth-aware restoration and noise budget |
| 10 | Tone curve compresses highlight and shadow fine detail; no-shoulder baselines blow glints | finish | highlight b0 0.29-0.66, shadows 0.63-0.91 | MEASURED | detail-preserving shoulder |
| 11 | Aperture: f/8 trades B3 for the 12-35 % mid-band gain survey 2 measured; lens or glints still open | capture | perfect lens passes 2.8 % of B3 power at f/5.6, 0.1 % at f/8; f/8 butterfly signal ends near 0.44 cy/px | DERIVED / MEASURED | R1 (matte target) decides |
| 12 | Smaller: HDR export clips negative BT.2020 (p95 hue 8-11 degrees); zoomed-out view aliased (b0 0.69-0.88); Lanczos 3 export dark rims; borrowed highlight companions every second plane | finish, merge | as stated | MEASURED / ARGUED | gamut blend, mipmaps, drop Lanczos 3, companion every plane |

**Not losses (MEASURED):** focus sampling (worst spot keeps 0.976 of B3), sway at life size
(1-7 % of B3), clipping outside glints, encoding (under 0.1 %), halos (none added), the four
finish-lane suspects (scene colour, a layer present in single planes, defocused glints, an
artefact of the statistic). Pixel-shift assembly is the merge's largest gain (member 1 alone
keeps B3 0.62-0.68 of fold only's level at 5-13x the noise).

**Open leads:** a vertical offset that grows with defocus on both sides of focus on every
subject (merge; optical or estimator); blue against green about 0.16 px in the butterfly's
glint layer (estimator unreliable); noise above the model in B2/B3 on high-contrast tiles
(misregistration or G1/G2 imbalance).

### Next round, proposed

1. **Cheap finish fixes**: black toe and ground key (7), dither (8), HDR gamut blend, drop or
   clamp Lanczos 3. Requirement failures first; small code.
2. **Placement before the fold** (2-4): local per-tile correction of adjacent-plane residuals,
   then re-measure the fold's loss, the seams and the scarab.
3. **Exposure strategy** (1): base exposed for the body, tiers for the glints; needs rig R3 and
   a stack to prove it.
4. **Sharper four-shot gather** (5) and **restoration at depth edges** (9).
5. **Independent review** of this budget's references and estimators before any default moves.

### Rig requests (merged)

| Request | From | What | Night |
| --- | --- | --- | --- |
| R1 | capture (+ survey 2 V1) | matte fine-texture target with a razor-blade edge in the field; four-shot through-focus sweeps (30 positions, 6 units apart) at f/5.6, 6.3, 7.1, 8, 11 and f/5.6 again; scarab framing, closest focus, then converter off | converter on at scarab framing first |
| M1 | merge | the same flat target stacked through focus (about 30 planes, f/8) for the defocus offset lead | with R1 |
| R2 | capture | weevil at closest focus, warmed 30 min; 10 alternating pairs of 1/4 s ISO 100 and 1/30 s ISO 800 groups at 3 focus positions | closest-focus night |
| R3 | capture | close-tile stack at 1/4 s with the lamps moved for +1 to +2 stops on the body | closest-focus night |
| F1 | finish | about 10 planes of the empty black ground at the usual exposure | any night, low priority |
| M2, M3 | merge | a highlight companion on every plane; the close weevil extended 10 planes past its first plane | low priority |
