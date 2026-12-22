# Independent review: lane qf-glintsquares

Reviewer's branch `impl/qf-review-glintsquares`, from main 0caa3f5f1. The lane's head is 512975137, its base
58c083483, its record `experiments/quality-fixes-2026-12-18/qf-glintsquares.md` on `impl/qf-glintsquares`. This
review tries to break the lane's conclusions. Scripts, tables and crops are in
[`qf-glintsquares/`](qf-glintsquares/), captions in [`captions.txt`](qf-glintsquares/captions.txt).

## Verdict

**FIT WITH CHANGES** as a candidate default. The defect, its cause and the kind of fix all stand. One change is
asked for before the timing round: the zone in which red and blue keep their measured values is too wide.

- **The gain is real and small.** On night 11 a tiny pale ring goes from a few glints. It is plain enlarged and hard
  to find at 100 %. At Web size, and on the green scarab and the dragonfly at 100 %, nobody would see a change.
- **The fault.** On glints drawn at large the fix as built is a draw: 9 better, 8 worse, 1 mixed, 117 the same of 135.
  Each worse place has a purple or red edge or a pale edge where there was none.
- **The change.** Keep the measured colour to 1 px from a cut and return to the smoothed colour by 3 px, not 3 and 6.
  A prototype removes the ring as well, adds about half the purple, and scored 10 better and 2 worse of 90 drawn
  glints, where the fix scored 9 better, 8 worse and 1 mixed on the same 90.
- **What the change costs.** The glint's weak channel loses 3.5 to 7.5 % of its light over 31 px, against 1.4 to 1.6 %.

## Build identity and environment

- The lane's head, built here in release: `strehl.exe` sha256 `73705435eca97801...`, reports
  `strehl 0.1.0-alpha.6 (51297513726a)`, 255 "Compiling" lines, exit 0. VERIFIED (`tables/build.txt`).
- The switch unset is the base's path. The lane changes two files, `glint-layer.rs` and `check-defaults.py`.
  VERIFIED with `git diff 58c083483..512975137 -- crates scripts`.
- Renders: [`run.py`](qf-glintsquares/run.py) (the lane's runner with its paths moved), its `BASE` environment,
  the lane's pinned alignment maps where it used them, private caches, a queue ticket and the lock for each.
  Every render and its hash is in [`tables/ledger.txt`](qf-glintsquares/tables/ledger.txt).
- Finished pictures: `strehl develop` with the owner's recipes and his HDR (full size) and Web presets.
- Inputs: night 11 `stack-1797591159745-115392`, green scarab `stack-1796268703331-23913`, dragonfly
  `stack-1795713444768-14989`, butterfly `stack-1796648455445-2293`. All were read only.

## a. Before and after, in the finished pictures

**What a person sees.** MEASURED by eye on the owner's HDR (full size) and Web files, at 100 % and enlarged. SDR
crops of the HDR files at 203 and 1000 nits white. Nobody looked at an HDR display (UNVERIFIED).

- Web size: no difference on night 11, the green scarab or the dragonfly, even at 2 x (`crops/web-n11.png`,
  `crops/gs-web.png`).
- Full size, 100 %: on night 11 a few glints lose a tiny pale ring. It takes a side by side to see it
  (`crops/n11-1x.png`). No difference was seen on the green scarab or the dragonfly.
- Enlarged 5 to 8 x: on night 11 the ring is plain before and gone after.
- Nothing the fix adds was seen at 100 %. Enlarged, it adds a purple or red edge to some glints and a little
  colour speckle in the dark skirt.

**Blind pairs.** MEASURED, `blind.py`. Each glint is shown twice, 32 px at 5 x, sides drawn at random. The score was
written before the key was opened.

| Sample | Fix better | Worse | Mixed | Same |
| --- | --- | --- | --- | --- |
| night 11, 45 drawn by brightness and size | 5 | 5 | 1 | 34 |
| green scarab, 45 drawn the same way | 4 | 3 | 0 | 38 |
| dragonfly, 45 drawn the same way | 0 | 0 | 0 | 45 |
| **the 135 together** | **9** | **8** | **1** | **117** |
| night 11, 24 of the lane's 43 outlined | 15 | 1 | 6 | 2 |
| green scarab, 24 of the lane's 135 outlined | 2 | 0 | 0 | 22 |

- On glints that carry the ring the fix is a clear gain. On glints at large it is a draw: what it removes is a
  pale line, what it adds is a purple or red edge.
- "Worse" places on night 11: (3011, 4423), (1083, 4286), (3261, 5817), (3435, 4678), (3052, 5484).
  On the green scarab: (7475, 2931), (5311, 2735), (5639, 2810).

**In light.** MEASURED on the HDR files, `nits.py`, medians, only where the masters differ. dE is ITP, 1 is about
one just visible step. The 100 % figure uses a plain blur for the eye (ARGUED, an upper bound).

| | Night 11 | Green scarab | Dragonfly |
| --- | --- | --- | --- |
| Lane's outlined glints | 43 | 135 | 5 |
| Glint's own peak, nits | 535 | 319 | 492 |
| Rim, luminance, before and after | 267, 257 | 26.0, 26.0 | 345, 346 |
| Rim in the weak channel | 142, 115 | 6.6, 5.2 | 97, 82 |
| Core in that channel | 93, 101 | 1.6, 2.1 | 36, 63 |
| Largest dE on the rim, enlarged and at 100 % | 58, 20 | 44, 10 | 41, 31 |
| Purple px new, gone | 1370, 181 | 1675, 644 | 39893, 19902 |
| A new purple px: luminance, brightest px near it | 25, 504 | 7.9, 401 | 10, 182 |
| Colour speckle, dE, before and after | 14.9, 15.2 | 17.4, 17.8 | 15.3, 16.8 |

- The rim is a colour fault, not a light fault. Its luminance hardly moves.
- The purple edge is dark: about a twentieth of the glint beside it.
- Encoder control: 0.03 to 0.25 % of the pixels the fix does not touch are over dE 3.

## b. Is it the right fix?

**Most of the pale line is not in the scene.** MEASURED, `hollow.py`. Focal planes were rendered alone (every 4th of
night 11, planes 124 to 141 of the green scarab), with no restoration, no glint layer and no colour
smoothing. Each glint was matched
to its own plane on green, which the arms share. "Pale line" means the weak channel stands higher on the cut's edge
than in the core.

| Glints matched to their plane | Default | Fix | Zone (1, 3) | The plane alone |
| --- | --- | --- | --- | --- |
| Night 11, 27 of the lane's: pale line on | 21 | 14 | 14 | 1 |
| height over green, median | +0.115 | +0.018 | +0.018 | -0.228 |
| nearer the plane than the default | - | 25 | 25 | - |
| Green scarab, 40 of the lane's: pale line on | 38 | 33 | 33 | 24 |
| height over green, median | +0.148 | +0.062 | +0.062 | +0.041 |
| nearer the plane than the default | - | 35 | 35 | - |

- Matched means a correlation of 0.9 or better in green. 16 and 95 of the lane's places did not match and say nothing.
- On the green scarab a part of the line is real colour: the plane alone has it on 24 of 40, at under a third of the
  default's height. The fix comes down to nearly that height.

- So taking the outline down brings the picture nearer the raw planes on both pictures.

**Cures at the cause.** MEASURED on a planted glint with noise, `model.py`, `tables/model.txt` (sigma 2 px, red x1000).

| Rule | False red | Lost red | Noise in the skirt |
| --- | --- | --- | --- |
| the engine today | +382 | -294 | x1.0 |
| difference smoothed against the full green | +1227 | -220 | x1.1 |
| all three colours cut together | +353 | -357 | x1.0 |
| a soft cap | +305 | -151 | x1.0 |
| difference smoothed only among alike greens | +152 | -294 | x2.5 |
| **the lane's fix** | **+11** | **-9** | **x5.0** |
| **the lane's fix, zone 1 to 3 px** | **+16** | **-73** | **x3.4** |

- Two of the cures the root named do not work. Smoothing against the full green is worse: the step it lends from is
  larger. A common cut leaves the same edge in place.
- The third, not smoothing across the cut's edge, is what the lane built. It acts at the cause and is not masking.
- What it pays is noise. Without the smoothing, red and blue keep the raw noise out to 6 px, in the dark skirt.

**The purple edge.** The restored green dips just outside the cut. The smoothing used to pull red and blue down with
it. The fix leaves them up, so red and blue stand over green (DERIVED from the code, seen in
`crops/owner-2-purple-edge-8x.png`). More than half of it lies beyond the narrower zone below
(589 new purple pixels against 1370).

**A narrower zone.** Prototype outside the engine, `proto2.py`: measured red and blue wholly to 1 px from a cut
sample and not at all from 3 px, against 3 and 6 px. The zone found from the master covers 99.5 % (night 11) and
99.4 % (green scarab) of the pixels the fix changes.

| MEASURED with the lane's own instruments | Base | Fix (3, 6) | Zone (1, 3) |
| --- | --- | --- | --- |
| Night 11, outlined | 43 | 2 | 2 |
| Night 11, purple per million changed px | 3069 | 5281 | 4077 |
| Night 11, speckle R-G, B-G | 35.4, 32.1 | 32.5, 37.3 | 32.2, 33.5 |
| Night 11, red light in 31 px | 1 | 0.986 | 0.965 |
| Green scarab, outlined | 135 | 16 | 15 |
| Green scarab, purple per million | 916 | 1966 | 1420 |
| Green scarab, speckle R-G, B-G | 35.3, 53.2 | 42.5, 42.2 | 37.4, 44.5 |
| Green scarab, blue light in 31 px | 1 | 0.984 | 0.925 |

- A zone of 2 and 4 px lies between: purple 4755 and 1737, light 0.980 and 0.966, outlined 2 on night 11
  (`tables/zones.txt`). It keeps the light and most of the purple. Not judged by eye.
- In the finished night 11 (`nits.py`) the narrower zone changes 246,097 pixels, not 421,684, and makes 589 new purple
  ones, not 1370. The rim comes down the same: 142 to 115 nits in its weak channel.

| Blind pairs against the default (night 11 unless said) | Better | Worse | Mixed | Same |
| --- | --- | --- | --- | --- |
| 45 drawn: fix (3, 6) | 5 | 5 | 1 | 34 |
| 45 drawn: zone (1, 3) | 7 | 2 | 0 | 36 |
| Green scarab, 45 drawn: fix (3, 6) | 4 | 3 | 0 | 38 |
| Green scarab, 45 drawn: zone (1, 3) | 3 | 0 | 0 | 42 |
| 24 outlined: fix (3, 6) | 15 | 1 | 6 | 2 |
| 24 outlined: zone (1, 3) | 17 | 1 | 4 | 2 |

- The narrower zone removes the ring as well and adds about half the purple.
- It pays in the weak channel's light, which the smoothing had moved into the skirt and the narrow zone does not
  bring back: 3.5 % on night 11, 7.5 % on the green scarab, over 31 px. The wide zone loses 1.4 and 1.6 %.
- The second blind round is weaker than the first: the reviewer had learnt what a ring and a purple edge look like.
- Cost of the change: two constants, `RIM_KEEP` and `RIM_END`. The planted unit test must be widened with them.

## c. The cause on a second picture

MEASURED, green scarab, one switch at a time, the lane's detector. The cause stands.

| Arm | Outlined | Of the 135 still outlined | Master |
| --- | --- | --- | --- |
| default | 135 | 135 | `af2f8af5` |
| `STREHL_GLINT_LAYER=off` | 9 | 0 | `91ac7085` |
| `STREHL_GLINT_LAYER_RESTORE=on` (no split) | 6 | 1 | `4728fc7e` |
| `STREHL_GLINT_LAYER_SPLIT_CAP=32` | 28 | 4 | `cd109906` |
| `STREHL_CARRY_RGB=raw` (no colour smoothing) | 17 | 8 | `dfdaa610` |
| the fix | 16 | 8 | `24c601b0` |

**The butterfly's 92.** MEASURED. There is no second cause that a person sees.

| Butterfly arm | Outlined | Master |
| --- | --- | --- |
| default | 309 | `542524b1` |
| layer off | 38 | `76f68ad6` |
| no split | 27 | `0b746437` |
| no colour smoothing | 101 | `894afdd6` |
| the fix | 92 | the lane's |

- Of the 92, only 14 are among the default's 309. The other 78 are new to the count.
- 24 of those 78 were looked at (`crops/bfly-new.png`). None is a new outline. Before the fix the same glints have a
  ragged double line in blue, which the detector does not call a box. After it they have one plain dip.
- The dip is in BT.709 blue on orange and yellow scales. Blue is below zero there, so it is a colour outside
  BT.709, not a dark core. In the finished picture the scale is one even colour.
- With no colour smoothing at all the count is 101. So the 92 are what the detector says of the measured colour.
- The 309 and the 92 both come from builds that split. Only the owner's file of 12-07 (217) is from before the split.

## d. How far the counts can be trusted

MEASURED by eye on the weak channel of the default masters: 18 of the detector's places and 36 drawn from
the glints it passed over, on each picture (`deteye.py`).

| | Night 11 | Green scarab |
| --- | --- | --- |
| Detected, and ringed by eye | 14 of 18 | 18 of 18 |
| Not detected, but ringed by eye | 12 of 36 | 12 of 36 |
| Ringed glints in the picture, scaled up (DERIVED) | about 320 of 903 | about 4,400 of 12,925 |
| The detector's count | 43 | 135 |
| Ring left with the fix, same places | 3 of 26 | 4 of 30 |

- False alarms are few. Misses are many: it finds about 1 ring in 7 on night 11 and 1 in 33 on the green scarab.
- The direction is right: by eye about 9 rings in 10 go. The size is not. "43 to 2" is not how many rings there were.
- A ring by this test is often one the finished picture does not show, because the channel is out of gamut.
- Do not use the butterfly's count as a before and after. See c.

## e. What the split was for

The 12-08 gate was the fine green band against single planes ("rims", `round-2026-12-08/rims/anchor.py`): the
arm's in-focus detail must be at least 0.98 of the arm without the layer, and everything else (rimmed defocus
discs) at most 1.02. The failing input is the layer switched off.

MEASURED on the green scarab, 545 of the gate's 2337 tiles (own focus on planes 127 to 138), its scripts with the
frames read from arrays, `tables/gate-summary.txt`. Every figure is over the arm without the layer.

| Arm | Core: detail, the rest | Ring: detail, the rest | Gate |
| --- | --- | --- | --- |
| layer on (the default) | 2.22, 0.55 | 1.26, 0.72 | pass |
| layer on, the fix | 2.40, 0.60 | 1.33, 0.79 | pass |
| layer on, zone (1, 3) | 2.34, 0.59 | 1.30, 0.76 | pass |
| planted blur (off + 0.1) | 0.94, 0.92 | 0.97, 0.95 | fails, as it must |
| planted rims (off + rims) | 1.01, 1.08 | 1.00, 1.13 | fails, as it must |

- The fix does not bring back the defect the split was made for. "The rest" rises a little, 0.55 to 0.60 and 0.72 to
  0.79, far under the limit. The gate reads BT.709 green, which the fix moves only through the colour matrix.

- MEASURED: camera green, taken back through the matrix, is the same to 0.000002 with and without the fix on night 11,
  the green scarab and the dragonfly (`matcheck.py`).
- So the fix cannot bring back the discs, the dark holes or the larger glints. All three are green faults.

## f. Off identical, both folds

MEASURED, this review's build of 512975137. Masters by sha256.

| Render | Switch unset | Reference | Switch on | The lane's |
| --- | --- | --- | --- | --- |
| Night 11, GPU fold | `80ffc13c` | `80ffc13c` | `e38a123b` | `e38a123b` |
| Night 11, CPU fold | `80ffc13c` | `80ffc13c` | `e38a123b` | none |
| Green scarab, GPU fold | `af2f8af5` | `af2f8af5` | `24c601b0` | `24c601b0` |
| Dragonfly, GPU fold | `75458842` | `75458842` | - | - |
| Butterfly, GPU fold | `542524b1` | `542524b1` | - | - |

- PASS: off is byte-identical everywhere it was asked for.
- PASS: on the CPU fold the fix gives the GPU fold's bytes. The lane's "same result expected" is now MEASURED.
- The green scarab off and on were each rendered twice or more, with the same bytes.
- The two CPU-fold renders are the only two made. Lowest free memory 11.0 GB and 16.1 GB; 368 s and 345 s (not a timing).

## g. Code, tests and cost

- Size: 167 lines in `glint-layer.rs`, about 60 of them the step, the rest a switch, notes and a test. It sits in
  `smooth_chroma`, after the fold, once a render. Nothing runs per frame or on the thread that feeds the device.
  VERIFIED by reading.
- Work falls in rows within 6 px of a cut, over the whole width of each. On the green scarab that is nearly every
  row, not only the pixels near a cut.
- **Nit, memory.** `along` is a `Vec<usize>` over the layer's rows: 8 bytes a pixel, up to 480 MB for a 60 MP
  picture, where a byte would do (the value is at most 36). With `cut` and the kept list the step asks for up to
  about 650 MB (DERIVED). `u8` for `along` takes 420 MB off that.
- **Nit, declared.** `near_cut` treats a cut in any colour as a cut in all three. That is right: the difference is
  between colours.
- Tests, MEASURED: `strehl-cli` library, head 721 passed and 13 failed, base 719 passed and 14 failed; program
  tests hold no cases. The 13 fail on the base too. They ask for output folders and input files
  this run did not give them. The base's one more (`independent_candidate_layout_and_source_power`, "optical
  restoration has no measurement") passed on the head; it is not in the lane's file and looks like a test-order fault
  (ARGUED).
  The base was built from the base's `glint-layer.rs` in the reviewer's checkout.
- Clippy with `-D warnings` ends at 101 with 33 errors, and `cargo fmt --check` at 1. None is in `glint-layer.rs`,
  so all are older than the lane.

**Time.** MEASURED, green scarab (one of the two pictures with the most cuts), GPU fold, `timing.py`: off, on, on, off
in one hold, `idle_s` over 300 at each start, host CPU 35 to 39 % over each run.

| Arm | Render | The layer's colour smoothing (`STREHL_FOLD_TRACE=1`) |
| --- | --- | --- |
| off | 82 s, 89 s | 76 ms, 80 ms |
| on | 80 s, 82 s | 156 ms, 233 ms |

- The step costs about 0.1 to 0.15 s of an 80 s render. Off costs nothing.
- Owed for rule 51: the CPU fold with the trace, a typical stack, and peak memory.

## h. Finding B, clipped blue glints on single shots

**The lane's cause is refuted. Another step makes them.** MEASURED, `findb.py`, `tables/findb.txt`. The lane's
single-shot input was cut again and gives its master, `8bfc410b`.

| Arm | Places with a neutral core, of 8 | Largest camera blue |
| --- | --- | --- |
| default | 8 | 1.54 to 1.70 |
| `STREHL_HIGHLIGHT_KNEE=off` | 0 | 2.16 to 2.74 |

- The step is the colour roll-off, `highlight::desaturate`, not `clip_highlights`. It fades a glint's colour to grey
  as any channel goes from 0.60 to 0.94 of the sensor's ceiling.
- The fade is not monotonic. The core's grey is set by the pixel's luminance, and a deep blue has little. So blue
  rises, then falls to that grey.
- `hump.py` puts blue's top at 1.686 to 1.698 for this camera (blue's ceiling is 2.75). The rims measure 1.698,
  1.699, 1.698 and 1.694 on the four deepest blues. That is a prediction met, not a fit.
- `clip_highlights` does add a smaller hollow of its own. With the roll-off off, a few pixels at the middle of the
  larger glints are still darker in blue (`crops/findb.png`).
- What a person sees: at 100 %, full size, a small white dot in a deep blue scale, plain on a close look
  (`crops/findb-1x.png`). It can pass for a real reflection. At Web size nothing.
- It is a separate item, for single shots without highlight frames. Nothing to do in this lane.

## Faults, each with its failing input

1. **The zone is too wide (asked for).** Night 11, (3435, 4678) and (3011, 4423): a purple bar and arc appear with
   the fix. With the zone at 1 and 3 px the bar goes back to blue and the arc is faint. Red edge at (3052, 5484).
2. **The memory of `along` (nit).** Any 60 MP four-shot stack with cuts in most rows, for example the green scarab.
3. **Record, finding B's cause.** The arm `STREHL_HIGHLIGHT_KNEE=off` on the single-shot close-up.
4. **Record, the butterfly's 92.** 78 of them are new to the count; the text reads as if 92 of 309 were left.
5. **Record, the counts.** A floor is stated, but not that it is 1 in 7 and 1 in 33.
6. **Unit test.** `red_and_blue_as_measured_near_the_cut_draw_no_outline` holds no noise and no dip outside the cut,
   so it cannot fail for a purple edge or for speckle.

## Unverified

- The look on an HDR display. All judgements are from SDR crops of the HDR files, by one reader.
- The narrower zone inside the engine. The prototype works on the linear master after the write, so its hash means
  nothing, and its light figures may move a little.
- The butterfly, the glitter weevil, the green-gold scarab and the ladder were not judged blind.
- Timings on the CPU fold, on a typical stack, and peak memory.

## Kept on disk

`C:/strehl-scratch/impl/qf-review-glintsquares/`: the program `bin/strehl-head.exe`; `runs/` with the narrower zone's
prototype masters and HDR files (`n11-narrow`, `gs-narrow`), the single-shot master with the roll-off off
(`svpf-kneeoff`) and the green scarab's and dragonfly's Web files before and after; `owner/` with the three crops;
`work/` with the single planes' crops, samples, keys and scores. Every other arm's master, the single-shot cut
(`mkarm.py` makes it again), the build folder and the reviewer's source checkout are deleted.
