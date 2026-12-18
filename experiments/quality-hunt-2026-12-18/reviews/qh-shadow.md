# Review of qh-shadow (quality hunt, 2026-12-18)

Independent review of lane `qh-shadow` ([../qh-shadow.md](../qh-shadow.md), branch head cfa6b28fd), on branch
`impl/qh-review-shadow`. Evidence under [qh-shadow/](qh-shadow/): scripts, result tables, crops, owner pairs with
[captions.txt](qh-shadow/owner-pairs/captions.txt). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.
Reference build candidate 19 (`C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe`) for every render.
Masters read: the lane's kept renders, qh-compute's `cu-def` / `cu-off`, qh-capture's `n11-*`, and 16 renders of my
own ([results/renders.txt](qh-shadow/results/renders.txt): SHA-256, memory, wall time, `input-unchanged True` for
every one). Analysis in Python on crops and tiles, one process at a time under about 1 GB.

## Verdicts

| Test | Lane's verdict | Review | My numbers beside the lane's |
| --- | --- | --- | --- |
| 1 Dark-tone noise, told denoiser | negative | **confirmed** | My own darkest in-focus windows (depth contrast and level, not the lane's list): the told Wiener filter changes them by 0.18-0.30 codes rms at the fixed sRGB transform and 0.32-0.67 codes with a 4x (2-stop) lift; not seen at native or 2x under either. The restoration multiplies the past-cutoff grain by 1.5-2.6 in these windows, which the lane's derived 0.2-0.35 codes leaves out; still under a code |
| 2 Repeats against a finer step; the averaging contradiction | negative; "glints fool the review's measure" | **conclusion confirmed, explanation refuted** | In focus at the repeat set's plane, six groups keep 0.99-1.02 of two (the other reviewer's own quantity) and 0.96-1.03 of a locally registered average of the same six at 0.30-0.40. The review's 0.35 is real but comes from tiles that do not move with the specimen; leaving glints out makes it worse (0.46 / 0.42), not better. Settlement below |
| 3 Veil beside hairs | negative, "no veil past 4 to 8 px" | **refuted** | Against a baseline 100-150 px into the eye, today's eye side carries +37 to +41 % of the eye's level at 32-48 px from its edge and +79 to +108 % at 16-24 px; the single plane where the eye is sharp carries +3 to +7 % and +21 to +29 %. Visible at native scale with the picture's own transform, faintly at the Web size. The lane's baseline (40-60 px in) sat inside the glow |
| 4 Red's own focus | negative | **confirmed**, for the ceiling alone | Red keeps 0.94 of its fine amplitude at green's plane (engine log 1.061; the lane's own power figure 0.86 is 0.93 in amplitude), so the most any colour-focus build can return is about 6 % of red's finest band, about 1.3 % of luminance there. "Not worth it" holds whatever the prototype does |
| 5 Restoration in linear light | negative as built | **confirmed**, cause refined | Reproduced 8.1 % against 0.64 % of samples 3-8 px from glints under half their unrestored level. About 2 % of the samples 4-7 px out go below black in linear light (0.16-0.24 % today, 0.14-0.30 % unrestored): a true artefact; multi-ring ripples seen at 4x. A hybrid emulated by compositing keeps the level fix (rich-tile green 1.0065 against 1.029 today) but inherits linear's dark surround beyond its switch (2.5-2.9 % at 18-20 px) |
| 6 Motion and the fall-backs | observation | **lowered** (cost larger), cause reconciled | One-shot fall-back planes cost more than the lane said: on tiles in focus at the plane, group 9 against its four-shot neighbour 0.81 / 0.73 / 0.68 and group 10 0.87 / 0.82 / 0.86 at 0.15-0.25 / 0.25-0.30 / 0.30-0.35 (lane 0.92 / 0.84). The "windows disagreed" is the symptom of a member gain (qh-raw review); dividing by the measured gain keeps all four members, so a three-member assembly is not the fix |

## The averaging contradiction, settled

Three lines. The other reviewer's 0.35 to 0.43 is reproduced exactly on its own rebuilt arms, and on its own
tiles it is real; it does not come from glints (excluding them lowers it further) but from tiles whose content
stays put while the specimen drifts 3.3 px, which today's in-focus map (registered on the specimen) smears and the
ordinary map does not (0.82 / 0.98 with it). On tiles in focus at the plane, six groups through today's engine keep
the detail: 0.99-1.02 of two groups, and 0.96-1.03 of the same six groups averaged with local registration.

**Reproduction** (MEASURED). The four arms rebuilt from `C` with the reference build are byte-identical to the other
reviewer's (`109303dd`, `6a584b92`, `62707f7b`; groups 11-16 is the lane's kept `p6b-def`, `f04c5c33`). Its own
script on them reads green 0.30-0.40 signal 0.352 (red 0.592, blue 0.775), and 0.818 already at 0.15-0.30
([results/xspec-repro.json](qh-shadow/results/xspec-repro.json)).

**My estimator** (`scripts/xs_tiles.py`, `xs_read2.py`). Green, 128 px tiles; every master registered onto group 8 by
a local shift field fitted on 0.02-0.15 cycles/px (never a reported band) in two rounds and smoothed over 5 x 5
tiles, applied as a phase ramp. The fit was first made to fail on planted shifts (a windowed fit pulls towards zero
on low-texture tiles; the second round removes it) and a first version, which fitted each tile alone, cost the fine
band by its own jitter and was discarded. Cross-spectra with references from the other end of the 8.8-minute
series (groups 11-16 for the early arms, 1-6 for the late ones), sums over tiles. Tiles in focus at the repeat set's
plane are chosen by the product stack's depth map (plane 41 +- 4), never by the quantity reported.

| Tiles (count) | Q = six over two, 0.15-0.25 / 0.25-0.30 / 0.30-0.35 / 0.35-0.40 | engine six over local average of the same six: groups 1-6; 11-16 (0.30-0.35 / 0.35-0.40) |
| --- | --- | --- |
| In focus at the plane, glints in (95) | 0.99 / 1.01 / 1.02 / 1.00 | 0.98 / 0.96; 1.03 / 0.99 |
| Textured by the anchor, glints in (815) | 1.00 / 1.03 / 1.08 / 1.09 | 0.96 / 0.88; 1.10 / 1.10 |
| Textured by the anchor, glint-free at 0.5 (533) | 0.88 / 0.61 / 0.46 / 0.42 | 0.48 / 0.39; 0.73 / 0.60 |
| The same 533, six-group arms on the ordinary map | 0.93 / 0.78 / 0.82 / 0.98 | not read |
| Controls: the engine's two groups over their local average, glint-free (533) | 3-4: 0.98 / 0.92 / 0.90 / 0.88; 13-14: 1.00 / 1.00 / 0.99 / 0.99 | |

(The in-focus glint-free subset holds 30 tiles and its sums swing past 1 and below 0: not used. A first reading,
`xs_read.py` / `xs_cause.py` with references one to two minutes away and anchor-textured tiles only, is kept in
`results/xs-read.json` and `xs-cause.json` as superseded: its large losses are the region below. `sub_read.py` is a
superseded subset reading on the per-tile fit that was discarded.)

**Where the loss sits.** The tiles that lose most lie in one region (x 6270-7420, y 1150-1920), bright (0.28-0.41
linear) and smooth: defocused, with no texture at 2x ([crops/rep-engine-vs-local-2x-x6850-y1450-192.png](qh-shadow/crops/rep-engine-vs-local-2x-x6850-y1450-192.png);
the textured eye region beside it, x600 y4000, reads 1.01). There the scene moves 0.0-0.4 px between groups 1 and
16, while the in-focus pronotum moves (-1.0, +3.2) px over the same 8 minutes, and windows 8 minutes apart still
cross at 0.08-0.25 in 0.25-0.40 cycles/px ([results/pattern-test.json](qh-shadow/results/pattern-test.json)). A
defocused region cannot pass optical detail at 0.30-0.40; what lines up there is tied to the sensor or to something
that does not move with the specimen (ARGUED; a pixel-tied pattern was already measured at 0.03-0.16 of one RAW's
noise by the other reviewer). Today's in-focus map places each group by the specimen, so it moves that region by up
to 3 px between groups and averages its coherent content away; the ordinary map, fitted on the whole frame, keeps
it (Q 0.82 / 0.98). The other reviewer's tile choice (the 2-group pair's own S/N in 0.15-0.30, tiles with any
sample over half the frame's maximum dropped) favours exactly these tiles and drops the in-focus scales.

**The lane's account.** Its figures on the late six (0.99-1.01 with glints clipped) agree with mine on in-focus tiles
(0.99-1.03); its cause does not: glints are not what lowered the review's figure. Its "sets minutes apart lose
coherence (0.82 to 0.87)" is consistent with the specimen's drift of about 0.4 px a minute measured here.

**The whole stack against its best group (0.91-0.97).** Not settled here. On 34 in-focus tiles with glints in, the
whole base stack reads 0.94 / 0.84 / 0.68 / 0.51 of plane 41's group alone at 0.15-0.25 to 0.30-0.35 (the lane's
unclipped 0.55-0.63 reproduced), and the engine's three-plane mean keeps 0.97-1.00 of a local average of the
same three planes ([results/stack-read-tol3.json](qh-shadow/results/stack-read-tol3.json)); glint-free tiles in focus
are too few (11). What I can say about time: the specimen drifts about 0.4 px a minute; the fold blends 2.7 to 4.2
planes' worth (lane, test 2), 1.5 to 2.5 minutes of capture, so the placement must follow about 1 px of drift
between planes it blends. Over six groups spanning 3 minutes the engine kept 0.98 / 0.96 (early, most motion) and
1.03 / 0.99 (late) of a local average at 0.30-0.35 / 0.35-0.40 on in-focus tiles (0.92 for the early six at
0.40-0.43): a loss of a few per cent at the top of the band, smaller than the lane's shortfall. Planes 45
minutes apart do not blend at one pixel; their drift becomes a geometry question at depth seams, not blur (not
checked). Not an entry on this evidence: nothing was shown at 2x.

## The every-2nd subset and its alignment

The question: the self-aligned step-34 subset (`n11-every2b`) looked softer at the antenna club than the pinned
step-34 renders. **Finding: not an alignment-map defect shown in the picture; the visible gap to the pinned renders is
mostly the restoration's strength.** MEASURED unless marked.

- The maps differ as the note suspected. Today's in-focus map holds rotation 0 for every frame and a degree-3 scale
  in focus position; both ordinary maps (the full stack's, and the subset's with `STREHL_ALIGN_TILES=ladder`, render
  `e2-ladder`) measure a per-frame rotation from +6.6e-4 rad at frame 0 towards 0 at the reference and a scale step
  about 15 % larger in the first third. Against the full stack's map, over the subset planes that carry the club, the
  in-focus subset map moves planes 0.18-0.30 plane px rms relative to each other (0.36-0.60 master px; scale part
  0.33, rotation 0.14, translation 0.23); the forced ordinary subset map 0.03-0.06 ([results/sub-align.json](qh-shadow/results/sub-align.json)).
- In the picture it does not show as a club defect. Restoration off, against the odd planes inside the full stack's
  alignment (independent RAWs), per 96 px tile and relative to the pinned even planes: at the club the in-focus
  subset reads 0.95 / 0.87 / 0.64 and the ordinary subset 0.95 / 0.90 / 0.75 at 0.30-0.35 / 0.35-0.40 / 0.40-0.45
  (48 tiles); on the in-focus pronotum the order reverses, 0.98 / 0.95 against 0.92 / 0.84 (25 tiles)
  ([results/club-xfer.json](qh-shadow/results/club-xfer.json), [club-xfer-ctrl-pronotum.json](qh-shadow/results/club-xfer-ctrl-pronotum.json)).
  Two subsets whose maps agree with the full stack's to 0.05 px differ by this much, so the method's floor is about
  +-10 % in those bands. With the restoration on (as the owner sees it), the two subsets read the same at the club,
  0.74 / 0.62 and 0.75 / 0.66 ([club-xfer-restored.json](qh-shadow/results/club-xfer-restored.json)).
- The pinned renders restore harder: the restoration's fine-band gain at the club is 2.19-2.25 at 0.30-0.40 for
  `n11-p34e` / `n11-p34o`, 1.79-1.94 for the full stack and both self-aligned subsets (pronotum 2.22-2.48 against
  1.73-1.90) ([results/restore-gain.txt](qh-shadow/results/restore-gain.txt)). The pinned even render fitted green's
  cutoff at 0.424, the others at 0.452-0.460. The gain ratio, 0.81-0.89, accounts for most of the restored gap;
  the placement for the rest (0.95 at 0.30-0.35).
- My eyes: at 3x the in-focus subset first looked softer than the other two; with the panels in another order the
  call reversed. I do not claim a visible difference between the two maps.
- Cause, as far as shown: qh-capture's pinned arms restore 15 to 25 % harder in the finest band than the full
  stack and the self-aligned subsets, which restore alike (the per-render cutoff fit the qh-capture review already
  called unstable). The self-aligned step-34 render against the full step-17 render was not compared here
  independently (the full stack shares RAWs with both halves). Fix: none for the alignment on this evidence. For
  the doubled-step decision, compare self-aligned step 34 with step 17 at matched restoration (restoration off, or
  one pinned cutoff for both); and the census may still deserve a far-field term, since in the full stack's own
  census the in-focus map's first third reaches p90 3.67 px at span 8 against 3.28 for the ordinary map (from its
  log; not tied to a picture). A doubled step is not ruled out by alignment.

## Test by test

**1. Dark tones** (`scripts/dark_pick.py`, [results/t1-dark.json](qh-shadow/results/t1-dark.json)). Cells: subject
cells whose depth contrast is in the top half, then the lowest 10 % by level (under 0.020 linear luminance, 2 230
cells); three 256 px windows with the most such cells: (336, 3792), (4640, 5568), (864, 1776) (the third overlaps the
lane's). The lane's told Wiener filter (its code, kappa 3, n_eff 1.9) on today's master changes them by 1.2-2.2e-4
linear rms. Display: A, the lane's fixed transform (the develop's slope is close); B, the same with a 4x lift, a
deliberately generous stand-in for an HDR display showing shadows brighter (the owner's Web and HDR presets are
Rec. 2020 HDR). Change 0.18-0.30 codes rms (A), 0.32-0.67 (B), largest single pixels 2-4 (A) and 7-12 codes
(B), beside glints. Seen with my eyes at native and 2x under both: the difference panels are flat grain; I could not tell today
from denoised ([crops/t1-dark-*](qh-shadow/crops/)). The finest band of today's master in these windows carries 1.5,
1.9 and 2.6 times the unrestored master's amplitude past the cutoff: the restoration raises the grain the lane's
display figure was derived without. Worth an entry as a default-off option: no. If dark grain ever shows, the place
is the restoration's own noise gate in dark tones, not a separate denoiser.

**3. The veil** (`scripts/veil_profile.py`, `veil_crops.py`; renders `pp47-off`, `pp30-off`, `pp12-off`: single
planes, restoration off). Profiles across the eye's edge over the pronotum, rows 4100-4250, the edge per row found in
each master, the baseline 100-150 px into the eye. Excess over the baseline at 48 / 32 / 24 / 16 px from the edge:
today +0.37 / +0.41 / +0.79 / +1.08; unrestored +0.37 / +0.48 / +0.79 / +1.14; plane 47 (the eye sharp)
+0.03 / +0.07 / +0.29 / +0.21; plane 30 +0.27 / +0.21 / +0.18 / +0.29; plane 12 (the pronotum sharp) +0.17 / +0.37 / +0.85 / +1.36. The depth map
assigns planes 23-41 to the cells 30-60 px from the edge. A first profile of mine placed the edge on the fringe
behind it (the coverage scale moves the single planes by up to 70 px); that reading was discarded. Seen with my eyes
([owner-pairs/t3-eye-edge-veil-*](qh-shadow/owner-pairs/)): a light grey band 20-30 px wide on the eye's side of
the edge in today's picture at native scale and its own transform, absent from plane 47; faint at the Web size.
Cause, ARGUED: the fold takes the band from planes where the eye is out of focus and the pronotum spills over it.
This meets the reopen line of known ground E16 ("a subject with a visible rim") and F5; the lane's "no veil" came
from a baseline inside the glow. Entry-worthy as a defect for a later round, with E16 / F5 as the fix route.

**4. Red's focus.** Not re-measured; the ceiling settles it (table).

**5. Linear restoration** (`scripts/ring_profile.py`, [results/ring-profile.json](qh-shadow/results/ring-profile.json)).
Profiles from the glint cores outward (the lane's core rule): linear sits under today at every distance from 1 to
20 px. Part of that is the glint's blur halo removed (a correct deconvolution darkens it), part is overshoot:
below-black samples at 4-7 px are 1.7-2.4 % (linear) against 0.16-0.24 % (today) and 0.14-0.30 % (unrestored,
noise). At 4x the linear arm shows two
dark ripples round strong glints ([crops/t5-glint-4x-x1740-y4170-96.png](qh-shadow/crops/t5-glint-4x-x1740-y4170-96.png)).
The hybrid emulation (today's output within 10 px of a glint core, linear beyond 18 px, a blend between; DERIVED)
keeps most of the level fix on rich tiles (green 1.0065, red 1.0032; today 1.029 / 1.021; linear 1.0047 / 1.002) and
today's ring readings within 10 px, but inherits linear's dark surround past the switch, because the kernel (radius
32) reaches beyond it. (The 11-20 px darkening against the unrestored master: linear 6 to 11 %, today 2.5 to
4.5 %.) A real hybrid needs a switch wider than the kernel, or the glint's excess taken out before
the filter in linear light. Worth an entry: not now; the level shift is 1-2 display codes on texture (confirmed
elsewhere), and qh-compute-02's level-keeping correction in today's domain is the cheaper route.

**6. Fall-backs.** Reconciled: the qh-raw review measured member gains of 0.92 (group 9, members 3-4) and 0.88-0.95
(group 10); the gain-blind window fit then registers in fewer than five windows (the lane's "windows disagreed",
read in `g9-off`'s log), the witness reads too little structure, and the group falls to member 1. Same event, two
layers: the lane names the symptom, qh-raw the cause, and qh-raw's planted test passes both real groups with all four
members once the measured gain is divided out. A three-member assembly would keep three of four only where a member
truly moved; for these two the gain fix is the better rule. The cost, re-read on in-focus tiles against the
neighbouring four-shot group with references from both ends of the series ([results/xs-read2.json](qh-shadow/results/xs-read2.json)):
group 9 0.81 / 0.73 / 0.68, group 10 0.87 / 0.82 / 0.86 at 0.15-0.25 / 0.25-0.30 / 0.30-0.35 (glints in; the
glint-free in-focus tiles are too few). The lane's 1.6x noise and its motion figures were not re-measured.

**Idea 9** (window-local restoration near glints): not reached.

## What I saw with my own eyes

- The eye's edge over the pronotum: a light band on the eye side in today's picture at native scale, absent from the
  eye's own sharp plane; faint at the Web size (owner pairs).
- The linear restoration: dark ripples round strong glints at 4x; today clean.
- Dark tones: today and the told denoiser indistinguishable at native and 2x, also with a 2-stop lift.
- The every-2nd subset at the club: no stable call between the in-focus and the ordinary map (order-dependent).
- The repeat set's worst-loss region: a smooth defocused field with nothing to resolve.

## Not checked

The lane's swap experiment and policy arithmetic (test 2's 2.7-4.2 groups' worth); the whole stack against its best
group (inconclusive above); the 1.6x noise of a one-shot plane; test 6's motion figures; red's offsets; idea 9; the
Web view of the dark tones on a real HDR display (emulated by a lift only); the veil's cause beyond the plane
comparison; the self-aligned step-34 render against step 17 at matched restoration; red and blue in the averaging
question.

## Kept, deleted, rules

- In git: scripts, result tables, crops and owner pairs (about 3.7 MB). Scratch `C:\strehl-scratch\impl\qh-review-shadow\`
  deleted at the end (renders, arms of hard links, tile tables, the scratch copies of `export-presets.json` and
  `develop-presets.json`).
- Under `%LOCALAPPDATA%\strehl` only `export-presets.json` and `develop-presets.json` were copied to scratch and read;
  no key-holding file was opened, copied, printed or hashed. Captures and the other lanes' folders were only read
  (every render's input listing unchanged). One slip: a PowerShell variable clash briefly created seven arm folders
  of hard links in the main checkout; they were moved to scratch within minutes, the checkout's status is as before,
  and no capture file was touched.
