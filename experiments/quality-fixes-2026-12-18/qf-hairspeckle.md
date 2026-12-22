# qf-hairspeckle: coloured speckle on fine hairs

> **Status, 2026-12-22: closed, no fix.** Not independently reviewed. Nothing was built.

Ledger row `quality-fixes-qf-hairspeckle-2026-12-21`, main f39f06b7c. Branch `impl/qf-hairspeckle`.
Author-run; independent review is owed. Evidence in [qf-hairspeckle/](qf-hairspeckle/).

## In short

- **No stage of the engine draws it.** The colour is in the light from the hairs. It is in every single
  plane, decoded without the engine, and again in another capture of the same animal.
- **What a person sees.** At 100 % in the full-size butterfly: a fine coloured shimmer on pale and dark
  hair, in grains of 2 to 3 px. At Web size: no speckle at 100 %; enlarged, coloured points on the hairs.
- **The count.** Hair pixels whose colour stands alone: 0.006 per 1000 on the butterfly, about 0.12 on the
  weevil and the dragonfly. The strongest are glints and scales, not hairs.
- **Nothing was built and nothing is proposed.** One open point: the engine's colour smoothing hides part
  of the hairs' real colour (section 5).

It is neither the outlines round glints (`qf-glintsquares`) nor the particle specks (`qf-specks`).

## 1. What was looked at

- Butterfly, `stack-1796648455445-2293`, f/8, 99 four-shot planes. Program: candidate 23,
  `strehl-cli.exe` sha256 54092a1e55f27006, GPU fold. Master 542524b15043f69c (VERIFIED: the hash
  `qf-chroma.md` lists for the base build). Runner and environment: [run.py](qf-hairspeckle/run.py), `BASE`.
- Finished pictures: the owner's recipe (sha256 2528063f77e83550) and his presets HDR (full size) and Web.
  The full-size file was read from the glint-squares lane: same program, same master bytes.
- Glitter weevil and dragonfly: the masters and full-size files of the 2026-12-19 re-stack (candidate 20).
- Unit: OKLab a and b x 100, over the picture's own display white (a master) or 203 nits (a finished
  picture). About 2 is one just noticeable difference.
- `Fine colour`: a and b less their 5 x 5 mean, rms over hair pixels.

## 2. The count

Detector: [detect.py](qf-hairspeckle/detect.py). MEASURED, [tables/](qf-hairspeckle/tables/).

| Control | Result |
| --- | --- |
| Synthetic hairs, clean and with the injected model's noise of 1, 2 and 4 planes | 0 flagged |
| One colour raised at one pixel, by 2 x, 1 x, 0.5 x the hair's level | 100, 98, 44 % found |
| Points of light as wide as the restoration's target or wider (1.6 to 2.6 px) | 0 lone |
| Flat ground beside the hairs | no hair pixels, black |
| Gold scales, 400 px box | 0.22 lone per 1000: **not a clean zero** (6 pixels) |

A weak one-pixel fault, under about half the hair's own level, can be missed.

| Master | Hair px | Over 4, per 1000 | Lone, per 1000 | Worst three |
| --- | --- | --- | --- | --- |
| Butterfly | 625,577 | 0.11 | 0.006 | 11.3, 8.1, 6.9: scales |
| Glitter weevil | 56,505 | 1.17 | 0.124 | 14.4, 13.6, 13.4: glints on scales |
| Dragonfly | 41,876 | 1.12 | 0.119 | 10.9, 6.5, 5.8: a bright bristle, bristles, a glint |

`Over 4`: the pixel is 4 or more off its 3 x 3 median. `Lone`: its neighbours do not share the colour.
Crops: `crops/worst-*.png`. The boxes hold some scales. In the full-size butterfly the fine colour on the
pale hair is 0.91 against the master's 0.53; the two have different whites, so this is no measure of what
Develop adds. The audit measured that: x1.32 with the owner's recipe.

## 3. Is it in single planes?

The test C12 names. [rawplane.py](qf-hairspeckle/rawplane.py) decodes with rawpy and puts the four shots
together itself. Its places agree with the engine's within about 0.3 px. Three hair places of 200 px:
dark (4640, 4240), pale (1060, 4500), brown (2840, 4400). MEASURED.

| | Dark | Pale | Brown |
| --- | --- | --- | --- |
| Neighbouring planes agree, 1 px colour smoothing on both | 0.93, 0.94 | 0.91, 0.94 | 0.91, 0.88 |
| What the noise model alone would allow | 0.98 | 0.98 | 0.96 |
| Another capture agrees | 0.72 | 0.71 | 0.78 |
| The same, shifted by 9 px (null) | -0.09 to +0.06 | -0.13 to +0.02 | -0.10 to -0.01 |
| One shot alone against another shot of the group | 0.63 to 0.86 | 0.75 to 0.83 | 0.59 to 0.81 |

The other capture is `stack-1796590004308-2293`: the same animal and pose, half a day earlier, f/5.6.
To the eye the same coloured points stand on the same hairs (`crops/two-captures.png`).

### Could the lens or the sensor draw it?

That would also repeat between planes, and between captures, since the picture moved by only 15 to 30 px.
So the second capture alone does not rule it out.

- **Lateral colour, or one colour blurrier than another: ruled out as the main cause.** Such a fault makes
  red and blue from green through one fixed kernel. The best 7 x 7 kernel, with the place's slow colour,
  leaves 81, 72 and 60 % of the variance (dark, pale, brown). On a planted picture made only that way it
  leaves 7 to 11 % ([lens.py](qf-hairspeckle/lens.py)). What it leaves in each capture on its own still
  agrees between the captures: 0.71, 0.72, 0.71, null -0.15 to +0.03. The rest, up to 19 to 40 % at the
  kernel's best, may be the lens.
- **The colour filter's sampling: ruled out for the four-shot planes.** Each group measures red, green and
  blue at every site, so no colour is guessed (VERIFIED: `sites` in `rawplane.py` asserts it). The second
  capture's sites fall elsewhere on the hairs.
- **One shot against the group.** Shots alone carry 0.85 to 0.93 of the group's fine colour and agree with
  it at 0.85 to 0.90. Part of that is built in, since the group is made of those shots. The fair figure is
  shot against shot, in the table: two shots with the filter on different sites show mostly the same colour.
- **Movement between the shots** is there. The two greens of a group differ by 1.4 to 5.9 x what noise
  allows. It adds colour that does not repeat; it is part of why planes agree at 0.93 and not at 0.98.

Not ruled out: a lens fault that is no fixed kernel, for example one that depends on the angle at which a
hair sends its light. That would still be light on the sensor, not the engine.

**Why hairs have it** (ARGUED, not tested): fine ridges and thin layers split white light by angle, so
neighbouring points of one hair send different colours. A larger or softer light would even them out.

## 4. The arms

MEASURED, the same three places, 17,590 hair pixels, one switch at a time
([arms.py](qf-hairspeckle/arms.py)). "Agrees" is with the mean of three planes decoded without the engine.

| Arm | Fine colour, rms | Agrees | Lone, per 1000 | To the eye (`crops/arms.png`) |
| --- | --- | --- | --- | --- |
| Default | 0.555 | 0.905 | 0 | coloured points on the hairs |
| Restoration off | 0.475 | 0.919 | 0 | the same points, softer |
| Colour smoothing off | 1.433 | 0.745 | 0 | the same points, stronger, some noise |
| Site lift off (the unrelated control) | 0.556 | 0.903 | 0 | the same |
| Glint layer off (note 1) | 0.553 | 0.907 | 0 | not looked at |
| Shot 1 of each group only | 0.618 | 0.514 | 0.17 | the same points, plus dark purple dots: false colour |
| Plane 50 alone (note 2) | 0.592 (default 0.650) | 0.977 (0.936) | 0 | not looked at |

Note 1: read from a master of the glint-squares review (its own build, whose default gives the same
bytes). That file has since been deleted; the arm was not rendered here. Note 2: the dark and brown places
only, where plane 50 is in focus.

- No arm removes the points. No stage meets the test of a cause: gone when that stage is off.
- **The fold does not make them.** One plane alone has nine tenths of the default's fine colour.
- **The restoration sharpens them**, by x1.17, as it does all fine detail.
- **Single shots do draw false colour here.** Four-shot assembly is what makes these hairs' colour right.

**Noise.** The merge was split into two halves, every second plane each, before restoration and smoothing
([halves.py](qf-hairspeckle/halves.py)). After the smoothing the halves agree at 0.97, 0.98 and 0.96. What
they do not share is 1 to 2 % of the variance of the stack's fine colour, and that is an upper figure. More
light or more shots would hardly change it.

## 5. Open point: what the colour smoothing costs

At the write, red and blue become green plus a 1 px blur of their difference from green
(`merge_cmd/colour-carry.rs`, `smooth_chroma`, called at `merge_cmd.rs` 14153). On these hairs it takes the
fine colour from 1.43 to 0.56, about 60 % of the amplitude of the colour finer than about 5 px. Only 4 to
7 % of the variance before the smoothing is noise, so nearly all of what goes repeats from plane to plane.
Some of the loss is useful: up to 19 to 40 % of the variance may be the lens's colour error (section 3).
So yes, at full size the hairs' real colour is duller than the sensor saw it. How much a person loses is
small: at 100 % the two masters are hard to tell apart (`crops/smoothing-off-native.png`); at 3 x the
unsmoothed hairs are a little more colourful and crisper (`crops/smoothing-off.png`). The finished pictures
were not compared. This is an open point, not a proposal: Q14 tried to keep more of this colour, paid for
it in colour noise, and is closed.

## 6. Unverified

- The single-plane test was run on the butterfly only. On the weevil and the dragonfly there is a count
  and crops, no trace.
- Web size was looked at on the butterfly only.
- Only an SDR rendering of the HDR files was seen, not an HDR display.
- The other capture's plane was matched by correlation, and its red and blue were each shifted to fit.
- The strong points were compared by eye on three places of 80 px; the numbers cover three of 200 px.
- No timing was taken and no code was changed.
