# Review of lane qf-gate (Q13, the gain term in the four-shot group check)

Status: done. Reviewer `qf-review-gate`, worktree `C:\strehl-scratch\impl\wt\qf-review-gate`, branch
`impl/qf-review-gate`, based on the lane's head `f55a7386b` (lane base main `f145d884d`). Scratch
`C:\strehl-scratch\impl\qf-review-gate\`. Tables and scripts under `reviews/qf-gate/` (`results/`, `scripts/`,
`crops/`).

## Recommendation

**Default on, with the bound this review adds (members within 0.870 to 1.15 of member 1's light, else refused as
"the light changed between exposures", retake).** The gain term does what the record says, with one exception below: no
move that today refuses is accepted at an unchanged light (714 planted cells per arm on three textures), the
assembly divides a member's light out exactly, and the one thing it cannot divide out (the light's colour shifts
by about a tenth of the dip) is woven at the photosite's period before the fold but does not reach the finished
picture in a measurable or visible way (below). On four whole captures other than set C (514 base groups), 2
groups change verdict, each right by its frames, and one refused group's rebuild gains a member. One claim of the
record does not hold: on dim, flat groups (set F, 1/30 s) the gain term moves structure both ways across 0.8, so a
group at the limit can now be refused (1 of 32; another passes instead). The bound refuses nothing seen in any
real capture (largest real change 13 %); it only stops a fault of the light far outside what was checked.

What the root must still do: rule 51 timings (both folds, on against off); decide the bound's value (decided:
1.15, see the follow-up); count highlight rungs' verdicts in both arms on one
ladder render before flipping (this review counted base groups); and know that the switch must reach the process
that decides retakes (`follow`, the desktop) for the bound's retake to happen there.

## Verdicts

| # | Attack | Verdict |
| --- | --- | --- |
| 1 | The estimator | **Corrected** (in wording): not the joint least-squares fit; a two-step fit (gain by the ratio of sums, then least squares for the shift). It equals the joint fit's shift to first order, and the free gain cannot absorb a move. |
| 2 | Movement still refused | **Confirmed**, with the lane's leniency note **confirmed** at its size: no move flips at gain 1.00; every arm difference is a refusal "unmeasurable" at gain 0.90 or 1.10 becoming the verdict the same move gets at gain 1.00; a dim member moves the local test's flip by at most about 0.05 photosite. |
| 3 | The assembly and unequal light | **Answered**: the assembly divides each member by its measured gain (exact for a change of brightness); the colour of a real lamp dip is left and woven at 0.3 to 0.5 % in red and blue before the fold; the fold's colour carry removes it from the finished picture (MEASURED). Bound added, at 1.2, then 1.15 on the architect's word. |
| 4 | The device mirror | **Confirmed**: 336 more measurements (120 new real groups and 48 scaled ones, both forms), every number equal to the CPU. |
| 5 | Records and caches | **Confirmed**, both directions, end to end through renders with one shared cache, including the base build. |
| 6 | Off is byte-identical | **Confirmed** on group 9 alone, GPU and CPU fold, this reviewer's build; the 16-plane CPU-fold proof **not run**: the base's render was stopped by the watchdog at 9.5 GB available, as for the lane. |
| 7 | Verdict changes on whole captures | **Confirmed** on the base groups (2 verdict changes in 514, each right; 1 rebuilt-path change); **one claim refuted**: on set F's dim 1/30 s groups the gain term moves structure both ways across 0.8 (1 pass -> refused, 1 refused -> pass). |
| 8 | The owner pairs | **Lowered**: one transform per pair (confirmed); the difference is the one shot's grain going, faint at native scale; the gain itself is not visible in a finished picture. |
| 9 | Highlight fusion's companion fit | View: worth a trial on ladder stacks, not to be bundled with Q13; the cap at 0.6 of full scale biases a gain from sums. |

## 1. The estimator (DERIVED; ARGUED where said)

Model at the converged read position: the member's block luma `kk = g (c + gx dx + gy dy) + n`. The joint
least-squares fit of `(g, g dx, g dy)` solves the 3 x 3 system with rows `[S cc, S c gx, S c gy | S c kk]`,
`[S c gx, S gx gx, S gx gy | S gx kk]`, `[S c gy, S gx gy, S gy gy | S gy kk]` (`S` a sum over positions). Its shift
satisfies `H (g d) = S g. kk - g S g. c` (`H` the 2 x 2 gradient matrix, `g.` each gradient), with `g` the gain
after the gradients are projected out: `(S c kk - ...) / (S cc - ...)`.

The lane's form (`gain_normal`): `g' = S kk / S c`, then `H d = S g. kk / g' - S g. c`, which is the same shift
equation with `g'` in place of the joint fit's gain. So it is not the joint fit: it is a two-step fit, the gain by
matching means, then the shift by least squares on `kk / g' - c`. The lane's "same algebra" is right about its
division-free sums (I checked `sum e e = S kk kk / g^2 - 2 S kk c / g + S cc` and the gradient sums term by term)
and imprecise in calling this the log's `e = kk / g - c` fitted jointly.

Does it matter? Two facts settle it:

- `S c gx = (1/2) S d(c^2)/dx` is a boundary term over the region of interest (the central half, its edges mostly
  dark ground), so the shift equations barely couple to the gain. A gain error `delta` biases the shift by
  `delta H^-1 S g. c`, which is a boundary term times a few per cent.
- `S kk` changes under a translation only by boundary terms too: a move of the whole member, or of a patch inside
  the region, leaves `g'` where it was. So the free gain cannot absorb a move's signal. The move stays in the
  residual, in `var_e`, and in the witness's local tiles, which the switch does not touch.

MEASURED support: the witness's local p99 is identical in both arms to four places in every one of the 714 planted
cells (`results/moves-*.txt.gz`); the gain the fit reports is the same sums' ratio in both arms. Precision: at the
A7CR's full scale (block luma about `3.6e6`, positions about `3.8e6`) the subtractions keep about 1e-6 relative
precision of `sum e e`, against the 1e-2 the structure needs (DERIVED from f64's 1e-16 and the sums' sizes).

## 2. Movement is still refused (MEASURED)

`qr_move_gain_map` (this branch, `pixel-shift-offsets.rs`): the lane's plant (four members resampled from a real
member 1 at set C group 2's measured places, member 3's subject patch, a ninth of the frame round the best window,
moved), on three textures: set C 8 s frame 5 (weevil scales), night 11 `product` frame 161 (the slab, plane 21), the
butterfly frame 397 (`D:`). Moves 0.2, 0.3, 0.4, 0.45, 0.5, 0.55, 0.6, 0.75, 1, 1.5, 2 photosites along x, y and the
diagonal; member 3 then scaled by 0.90, 0.95, 0.98, 1.00, 1.02, 1.05, 1.10; the default gate (witness, windows
first, judge); one process per arm. 714 cells an arm. Commands: `scripts/run-cpu.sh tests-1.exe moves`, exit 0
both arms (`results/cpu-exits.txt`); table `results/moves-table.txt` (`moves.py`, exit 0).

- **No move flips at an unchanged light:** at gain 1.00 no cell is refused off and passed on.
- **Every refusal of a moved patch at gain 1.00 stays refused at every gain in both arms**, as "local motion",
  except for the moves the local test itself passes. Where the arms differ (56 cells, all at gain 0.90 or 1.10),
  off says "unmeasurable" and on gives the verdict the same move gets at gain 1.00 (pass, local p99 under 0.51).
  The other 6 differing cells are refused in both arms with another reason (2 photosites: parity against
  misregistration; butterfly y 1.0 at 1.10: misregistration against local motion).
- **Where each arm flips** (smallest patch move refused, gain 1.00, both arms the same): weevil x 0.5, y 0.55,
  d 0.55; slab 0.45 on all three axes; butterfly x 0.5, y 0.4, d 0.4. At 0.95 to 1.05 the same. At 0.90 on: weevil
  x 0.55 (0.5079 against 0.51), slab x and d 0.5 (0.5086, 0.5099). So a 10 % dimmer member moves the flip up by
  at most 0.05 photosite, the lane's "slight leniency"; off, those cells were refused only because the fit failed
  first. The local test's limit, not the gain term, decides moves near half a photosite.
- **Real subject movement (the butterfly, `D:\StrehlCaptures\stack-1796648455445-2293`, `strehl pixel-shift`):** all
  33 local-motion refusals stay, with the same readings in both arms; nearest misses refused at 0.5115, 0.5172,
  0.5173 (planes 40, 49, 56); nearest passes 0.4953, 0.4902 (planes 64, 43); 0 verdict changes in 99 groups
  (`results/verdicts-butterfly.txt`).

Control first: the off arm fails the planted gain (control of the lane's record reproduced: weevil still at 0.90
passes off only because the windows place it; slab still at 0.90 and 1.10 refused "unmeasurable" off).

## 3. What the assembly does with unequal light (MEASURED unless said)

**The code.** A passing group is parked with the gate's gains (`c.gains`: the windows' flux ratios when they place
it, else the fit's `S kk / S c`), and `measured_rows` (`align_cmd.rs` near 4559) divides each member's
black-subtracted sample by its gain before weaving: the assembly does equalise, with one number a member for all
colours and the whole frame. N11's rebuild folds each member's fit gain into its coefficients too. Nothing treats a
clipped photosite apart in the default assembly: a member at gain `g` gives `white / g` there.

**The measurement** (`qr_gain_weave`, this branch): the gate in the arm, then over 256 px blocks of the active area,
per member and colour, the member's mean at its own photosites at the integer offsets over member 1's, over the
member's gain (the light left after the division); and the default assembly's weave at the integer offsets (no
residual shift), per block and channel the four site parities' means against the block mean, averaged with sign
over the blocks with signal (`coh`: a fixed pattern a member's light leaves at its parity) and their spread (`rms`:
detail and noise at that frequency, random sign). Pinned sites pooled apart. `results/weave-*.txt`, summary
`results/weave-summary.txt`.

| Set C 8 s group | Gains m2, m3, m4 | Light left after the gain, red / blue (%) | Weave coh R / G / B (%) | Pinned sites, largest parity departure G (%) |
| --- | --- | --- | --- | --- |
| 2, 8, 13 (clean) | 0.99 to 1.013 | within +-0.2 | 0.03-0.08 / 0.03 / 0.07-0.10 | 0.08-0.65 |
| 5, 11, 14, 15 (pass today) | 0.94 to 1.05 | +0.6 / -0.6 at 0.94; -0.56 / +0.52 at 1.05 | 0.14-0.27 / 0.03 / 0.11-0.23 | 0.67-1.91 |
| 9 (fall-back) | 0.960, 0.917, 0.921 | +0.89 / -0.74 at 0.917 | 0.36 / 0.03 / 0.32 | 1.30 |
| 10 (fall-back) | 0.897, 0.879, 0.946 | +1.30 / -1.19 at 0.879 | 0.52 / 0.03 / 0.44 | 1.61 |
| Detail and noise floor (rms) | | | 0.47-0.72 / 0.43-0.49 / 0.51-0.87 | |

- **A change of brightness alone is removed exactly.** Clean group 8 with member 3 scaled by 0.98, 0.95, 0.90,
  0.80, 1.02, 1.05, 1.10 (every colour alike): the gate's gain follows the plant (0.989 as shot; 0.969, 0.890, 0.791,
  1.088 at 0.98, 0.90, 0.80, 1.10), the light left stays the clean group's (red +0.06, blue -0.08 %) and
  the weave stays 0.064 / 0.027 / 0.085 % at every gain (`results/weave-plant-on.txt`). The control that the measure sees a colour change: the
  same member with red 0.99, 0.97, 0.95 and blue 1.01, 1.03, 1.05 weaves 0.40, 1.30, 2.22 % in red.
- **Night 11's dips change colour as well as brightness.** On all seven changed groups the member's red rises and
  its blue falls by about a tenth of the dip (red +1.30, blue -1.19 % at 0.879; red -0.56, blue +0.52 % at 1.051),
  green stays within 0.15 %, and the same everywhere in the frame (left, right, top and bottom halves within 0.1 %
  of each other): a dimmer lamp is warmer. The single gain cannot remove that, so the assembled plane carries a
  photosite-period pattern in red and blue of 0.36 to 0.52 % (groups 9 and 10), about twice what today's passing
  near misses carry (0.14 to 0.27 %), under the plane's own detail and noise at that frequency (0.4 to 0.9 %
  rms). Green carries none (0.03 %, the clean level).
- **Pinned sites** carry `1/g` of their member at its parity: in green 1.2, 1.9, 3.3, 6.5 % for the planted 0.98,
  0.95, 0.90, 0.80 and 2.8 % at 1.10; 1.3 and 1.6 % on groups 9 and 10, inside what group 14 already carries today
  (1.9 %).

**In the finished picture** (renders of each group alone at the desktop's four-shot defaults, GPU fold, with the
switch on; `nyq.py` over 64 px blocks, the energy at the half-photosite frequencies against a clean group's render
of the same scene, `results/nyq-masters.txt`, `results/renders.txt`):

| Master (on unless said) | Red E/E_ref p50 / p90 | Green | Blue | Highlight blocks, red E/E_ref p50 |
| --- | --- | --- | --- | --- |
| Group 13 (clean; the null) | 0.999 / 1.162 | 1.000 / 1.107 | 1.000 / 1.101 | 0.952 |
| Group 9 | 0.996 / 1.164 | 1.000 / 1.100 | 1.000 / 1.098 | 0.958 |
| Group 10 | 0.998 / 1.178 | 1.000 / 1.108 | 0.999 / 1.105 | 0.945 |
| Group 9 off (one shot) | 1.005 / 1.323 | 0.998 / 1.169 | 0.999 / 1.174 | 0.974 |

Reference group 8 on (`5f5488e4...`). The measure's control (`nyq-control.py`, `results/nyq-control.txt`): group
10's pre-fold weave planted on group 8's master reads 1.97 / 6.3 (red p50 / p90), at a quarter 1.08 / 1.99, at a
twentieth 1.004 / 1.14. Groups 9 and 10 read as the null, so at most about a twentieth of the woven pattern reaches
the master: the colour carry rebuilds red and blue as green plus a 1 px Gaussian of their difference, which takes a
half-photosite pattern in red and blue to under 1 %. Native and doubled crops (below) show no mesh, at the worst
highlight block either. What does reach the picture: the plane's colour, red/green +1.7 % and blue/green -1.5 % on
group 10 and +1.2 / -1.0 % on group 9 against the clean groups (`results/colour-masters.txt`), the warmer light of
three of its four exposures; the one-shot plane keeps member 1's colour. That is the light's own colour at that
moment, the same kind as the plane-to-plane lamp dips (qh-raw-01), and small.

**The bound: added (behind the switch).** The evidence says the assembly may take a change of light as large as
measured (13 % on the green scarab ladder, 12 % on set C, 11 % of flicker at 1/250 s on set F,
`results/flicker/gains.txt`): the brightness divides out, the colour's weave does not reach the picture, and the
alternative is a one-shot plane with 13 to 32 % less fine detail. It also says that the pinned sites' pattern
grows as `1 - g` and that nothing past 13 % has been looked at in a picture. So the bound is set past every real
change and refuses only a fault: **`GAIN_BOUND = 1.2`** as first built (0.833 to 1.2); **1.15** (0.870 to 1.15) after
the architect's decision (follow-up below).
Beyond it, with the switch on, the group is refused "members differ in light: a member's exposure reads g of member
1's (limit 0.870 to 1.150): the light changed between exposures", retake true; the measured assembly rebuilds it
as any refused group (with its members' gains). The applying of the gain in the assembly is already done; no
change there.

## 4. The device mirror (MEASURED)

Under a queue ticket and `gpu.lock`, the owner away (`scripts/device.sh`, `tests-2.exe`, exits 0 and 0,
`results/device-exits.txt`):

- `qf_device_matches_cpu_on_captures` (the lane's test) on 120 groups not in the lane's run: night 11 `product` (64),
  `F` (32), `E-R4` (12), `C2` (6), `G-R5-furnace` (6); 240 measurements, every number of the device equal to the CPU
  reference and to the command line's own CPU path, bit for bit (`results/device-captures.txt`). Refused
  among them: 84 of the 240 measurements (parities, unmeasurable, misregistered; witness alone).
- `qr_device_scaled` (this branch): set C groups 2, 8, 13, 9, 10, 14 with member 3 scaled 1, 0.98, 0.95, 0.92,
  0.90, 0.85, 1.05, 1.10, both forms: 96 measurements, every number equal, including the groups at and past the
  gain-blind fit's limit (structure 0.80, 0.80, 0.81 and the refusals; `results/device-scaled.txt`).

With the lane's 246, 582 measurements agree. The witness alone (no windows) changes verdict on 24 of the 120 new
groups, 22 towards passing or a relabelled refusal and 2 the other way (below, section 7).

## 5. Records and caches (VERIFIED, end to end)

One shared `STREHL_CACHE_DIR` for four renders of group 9 alone, in turn (`results/renders.txt`, logs in scratch):

| Render | Build | Journal line | Master |
| --- | --- | --- | --- |
| j1 on | this branch | 0 reused, 2 measured and kept | `111c768a...` (= the lane's on) |
| j2 base | candidate 19 (`461a76b2...`) | 0 reused, 2 measured and kept | `25dc361b...` (= base) |
| j3 off | this branch | 1 reused (the base's record), 1 measured (windows: build-keyed) | `25dc361b...` |
| j4 on | this branch | 2 reused (its own, 65540), 0 measured | `111c768a...` |

The journal then holds main records `[65540, 4]`, windows `[65540, 4, 4]`, fields `[4]`. The base read none of the
65540 records, measured again, failed nothing and produced its own master; off read only the base's; on only its
own. The base's source (`c19\package\source`, `pixel-shift-cmd.rs` 1040, 1089, 1115, 1420) skips any record whose
`v` is not 4. No journal is ever rewritten or compacted. The highlight plan journal and the CA refinement store key
on every `STREHL_*` variable, so the switch separates them; the edge and in-focus journals depend on member 1's
files only. Rule 56 holds.

## 6. Off is byte-identical (VERIFIED)

This branch's binary (`strehl 0.1.0-alpha.6 (f55a7386bf8f-dirty)`, SHA-256 `9805069c...`, release, the bound
included), group 9 alone: GPU fold `25dc361b...`, CPU fold `25dc361b...` (the base's, both). The 16-plane set C
CPU-fold proof was tried: the base's render was stopped by the watchdog at 9.5 GB available (as the lane's at 9.2),
so it was not run. Off never reads `GAIN_BOUND` (`demotion_in(.., false)`; unit test below).

## 7. Verdict changes on whole captures (MEASURED; `strehl pixel-shift`, CPU, both arms; `scripts/counts.sh`, every
run exit 0, `results/counts-exits.txt`; `compare.py`)

| Capture | Groups | Off | On | Changed |
| --- | --- | --- | --- | --- |
| Green scarab ladder `stack-1796555766941-2293` (lamp dips) | 135 | 132 pass, 1 parity, 2 local | 133 pass, 2 local | 1 |
| Night 11 `product` | 64 | 52 pass, 11 parity, 1 unmeasurable | 53 pass, 11 parity | 1 |
| Close-up scarab `stack-1795947971615-23060` (dips, many refusals) | 216 | 109 pass, 71 parity, 35 local, 1 misreg. | the same | 0 verdicts; 1 rebuilt path |
| Butterfly `stack-1796648455445-2293` (motion) | 99 | 63 pass, 3 parity, 33 local | the same | 0 |

- **Ladder plane 6** (gains 1.110, 1.133, 1.099: member 1 alone was dark): off misread the offsets as a slip
  ((0, -2), (1, -2), (1, -1)), unplaceable, one shot; on the windows place it at (0.06, -0.92), (1.03, -0.95),
  (0.97, -0.04), spreads under 0.02, the pattern of planes 5 and 7; local p99 0.257. **Right.**
- **Product plane 26** (gains 1.013, 1.064, 1.101): off unmeasurable (member 4's window fit failed); on placed at
  (0.25, -0.92), (1.33, -0.94), (1.41, 0.14), spreads under 0.02, a group-wide sway of +0.3 in x; local p99 0.238.
  **Right.**
- **Close-up plane 206** (a slip in both arms, gains 1.01): member 2's witness structure 0.786 off, 0.864 on, so
  the measured assembly now places it (members placed 011 -> 111). The windows put member 2 at (0.64, -1.25) with a
  spread of 0.087 photosite over its windows (over the 0.05 limit): it moved during the group. A 1 % light change
  alone was holding its structure under 0.8. Rendered alone,
  both arms (`results/cu206-render-lines.txt`; masters `703f4053...` off, `0804179b...` on): off rebuilds from 3
  shots (m2 not placed, green variance 1.50 times an assembled plane's); on from 4, m2 at (+0.72, -1.38) with
  robustness weight 0.93 (7 % of its tiles refused), variance 1.28. No doubling at the frame's sharpest blocks
  (`crops/cu206-sharp-*`), whose gradient energy reads 0.967 of off's, which less noise explains as well as a
  softer member; this frame has little in-focus detail to tell them apart. ARGUED right: the rebuild weighs the
  smeared member per tile, which is what it is for.
- Close-up planes 72 and 211: refused for the same reason in both arms, the same members placed.
- **Set F (flicker, 8 single-plane runs at 1/8 to 1/250 s, 32 groups;** `results/verdicts-flicker.txt`): 1/30 s
  plane 3 unmeasurable -> pass (structure 0.775, 0.772, 0.806 -> 0.813, 0.813, 0.807, gains 1.04); **1/30 s plane 4
  pass -> unmeasurable** (member 3, gain 0.978: structure 0.804 -> 0.795). On this dim, flat group the gain term
  lowered a member's structure across the 0.8 limit: the lane's "the gain term never lowers a member's structure"
  is refuted. Reading (ARGUED): `e = kk / g - c` puts the member's noise in reference units, `1/g` larger for a
  dimmer member, and a ratio of sums has no offset term, so at a few tens of DN a pedestal error enters both the gain
  and `sum e e`. Both groups sit at the limit in both arms (structure 0.77 to 0.82), so the verdict there is a
  coin toss either way; it changes nothing on the base groups of the four captures above. Not fixed here: a
  noise-balanced residual (`kk / sqrt(g) - sqrt(g) c`) or an offset term changes the pins and the device mirror,
  which is not a small change. The witness alone also turns night 11 `product` plane 60 from pass to a slip
  (member 3 at y -1.45 read as -1 instead of -2); the default gate refuses it as a slip in both arms.

No group of the four went from pass to refused. The bound refused nothing (largest real gain 1.133).

## 8. The owner pairs (VERIFIED, lowered)

The lane's `captions.txt` states one transform per pair from the off master; reproduced here with the same rule
(`crops.py`, black 0.000135, white 0.818 from off-g10; the lane's 0.000136 / 0.816 sampled differently). At native
scale the pairs differ faintly; doubled (`crops/g10-*-x2.png`, 192 px from the masters, pixel repetition), the one
shot's grain and coloured speckle on the scales are visible and the four-shot plane looks like the clean group 8 at
the same place. The gain itself is not visible: no mesh at the worst highlight block of group 10 (x 3730, y 5324,
chosen by the largest highlight E ratio) or on a bright smooth area (x 6738, y 1420); the difference panels
(`*-diff16-*`) show grain, not a pattern. So the pairs show what the record says (grain and false colour go), but
"cleaner" is a faint effect at native scale; the measured gain in fine detail (the hunt's 0.68 to 0.87) is the
stronger argument.

## 9. Highlight fusion's companion fit (ARGUED, from the code)

`measure_shift_noted` (`highlight-fusion.rs` 2160) registers the companion against the base after capping both at
0.6 of full scale and scaling the companion by `k`, the data ratio when the cells measure one (else the commanded).
A gain term would remove a residual error of `k` from the fit, but a gain from sums over capped data is pulled
towards 1 wherever both sides sit at the cap, and the fallback (`STREHL_HIGHLIGHT_SHIFT=fallback`, the desktop's)
already takes a shift of low structure when its error is small. Worth a measured trial on a ladder stack (count the
fallbacks and the shifts, both arms), excluding capped positions from the gain's sums; not part of Q13's default.

## Cost per group, critical path (ARGUED from the code; no timings)

Per member pass: one more product and sum per position. Per reference: one pass of three products over the kept
terms. Per solve: five divisions. Device: 13 values a row back instead of 9, and `self_test_gain` once per process
(on the device, at the first group check of a process with the switch on). The bound: three logarithms per judge.
Group checks run on the decoder threads (and on the device under the GPU fold, shared with the fold): the CPU part
is off the fold's critical path; the device part and the first group's self-test are on the device the fold uses.
The number of Gauss-Newton steps may change (the lane's note); the root's timings should count them.

## What I changed (branch `impl/qf-review-gate`)

- `crates/strehl-cli/src/pixel-shift-cmd.rs`: `GAIN_BOUND` (1.2, now 1.15) and `light_change`; `demotion` calls
  `demotion_in(m, residual, group_check_gain())`, which with the gain term refuses a group whose member's light lies
  outside the bound, retake true, after the structure checks; off unchanged. Test
  `a_change_of_light_beyond_the_bound_is_refused_with_the_gain_term_only` (0.88, 0.84, 1.19 pass; 0.83, 0.5, 1.21,
  0 refused; off never; a flat plane keeps its reason). Reason: section 3.
- `crates/strehl-cli/src/pixel-shift-report.rs`: the report's `kind` names the new reason ("members differ in
  light") instead of "other". The desktop's capture view (`capture-flight.rs`) still files it under Other: a UI
  change, not made here.
- `crates/strehl-cli/src/pixel-shift-offsets.rs` (tests only, ignored): `qr_move_gain_map`, `qr_gain_weave`,
  `qr_device_scaled` and helpers.

## Commands and checks

| Check | Command | Exit | Result |
| --- | --- | --- | --- |
| Release build | `cargo build --locked --release -p strehl-cli` (`scripts/build-2.sh`) | 0 | "Compiling strehl-cli" seen |
| Test harness | `cargo test --locked --release -p strehl-cli --lib --no-run` | 0 | `tests-2.exe` |
| Gate unit tests | `tests-2.exe pixel_shift_cmd::tests::` (no `STREHL_*`) | 0 | 33 passed, 5 ignored; the new test and the lane's pins pass |
| Clippy | `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | 101 | 37 findings, none in a file this branch touched (5 of mine fixed; the lane's count was 37) |
| Format | `rustfmt --edition 2024 --check` on the three touched files | 0 | `cargo fmt -p strehl-cli -- --check` exits 1 on files not touched here |
| Weave, moves | `scripts/run-cpu.sh` (`STREHL_GPU_FOLD=off`, private cache) | 0 each | sections 2, 3 |
| Counts | `scripts/counts.sh` | 0 each | section 7 |
| Renders | `scripts/render.py batch-1.txt`, `batch-2.txt` (ticket, lock, 33 GB, idle probe) | see `results/renders.txt` | sections 3, 5, 6, 7 |

The weave and move runs used `tests-1.exe` (before the bound; their gains never reach 1.2) and `tests-2.exe`; three
loops in the test code were rewritten after that for clippy only.

## Risks and what is left

- The bound's value is a judgement: past every real change measured, not a measured optimum. 1.15 would also pass
  every real group; below 1.13 it would refuse the ladder's plane 6.
- A refusal for light is worth a retake only where the retake decision runs with the switch on (`follow`, the
  desktop and the Pi's checker if it checks groups itself).
- The colour of a dipped plane (about 1.5 % in red and blue on group 10) reaches the picture where that plane wins;
  not new in kind.
- Dim groups (a few tens of DN, short rungs) sit near the structure limit in both arms, and the gain term can move
  them either way (set F). If highlight rungs matter here, count their verdicts in both arms on a ladder render
  before the default flips; this review counted base groups only (`strehl pixel-shift` reports those).
- Not checked: the gain-blind users of the fit (field tiles, stillness probe, subject check, highlight companion).

## Kept

In git: this record, `reviews/qf-gate/results/`, `scripts/`, `crops/`. On disk: the binaries in
`C:\strehl-scratch\impl\qf-review-gate\bin\`; renders, caches and arms deleted after their numbers were recorded.

## Follow-up after the architect's decisions

Decisions (root, 2026-12-18): the gain term goes on by default in the next candidate, after the root's timings and
the rung count below; the bound at 1.15; set F's dim groups at the limit recorded as a known limit (no noise-balanced
residual this round); no gain term for the highlight companion this round.

**1. The bound at 1.15** (commit `b5ef103d1`). `GAIN_BOUND = 1.15`: each member within `1/1.15 ..= 1.15` (0.870 to
1.15) of member 1's light, else "members differ in light: ... (limit 0.870 to 1.150): the light changed between
exposures", retake true; off never reads it. The test now passes 0.88, 0.871, 1.14 and the two largest real gains
(1.133, 0.879) and refuses 0.869, 0.5, 1.16, 0. Checks: release build and harness `cargo build --locked --release
-p strehl-cli`, `cargo test --locked --release -p strehl-cli --lib --no-run` (exit 0, 0; "Compiling strehl-cli");
`tests-3.exe pixel_shift_cmd::tests::` exit 0, 33 passed (`results/unit-3.txt`); clippy on strehl-cli exit 101 with
37 findings, none in a touched file ("Compiling strehl-cli" seen); `rustfmt --edition 2024 --check` on the three
touched files exit 0. No real group in the tables is refused by it (MEASURED over the 20 `--json` reports of section
7 and set F: largest |ln g| 0.125, the ladder's plane 6 at 1.133, against ln 1.15 = 0.140; set C's 0.879 is inside;
the ladder render below refused nothing for light). Binary `strehl 0.1.0-alpha.6 (1ca4c3c6a133-dirty)`, SHA-256
`2d48b6d8...`.

**2. The green scarab ladder, both arms** (`D:\StrehlCaptures\stack-1796555766941-2293`, 135 planes, 0.4 s base,
1/15 s and 1/125 s rungs; the desktop's four-shot defaults, GPU fold, ticket, lock, 33 GB and the owner away,
read-ahead 2048; `scripts/batch-3.txt`; both exit 0, input unchanged). Off master `19c3ea3d...`, the same identity as
the hunt's base render of this capture (`qh-atlas.md`, ggs-ladder, `19c3ea3d9743`), so off is the base here too (GPU
fold, 135 planes). On master `6816d8d2...`.

| Arm | Base groups (135) | Highlight companions | Highlight shifts |
| --- | --- | --- | --- |
| Off | 132 four-shot, 2 rebuilt, 1 one shot (plane 6); 3 refused | 8 planes with a refused companion group rebuilt from measured positions (4 groups: the first rung of planes 5, 19, 33, 57, frames 37, 149, 261, 453); 0 demoted to member 1 | 5 used by standard error, 9 at zero shift |
| On | 133 four-shot, 2 rebuilt, 0 one shot; 2 refused | 0 rebuilt: the 4 groups pass and are assembled; 0 demoted | 7 used by standard error, 9 at zero shift |

The per-plane highlight records (`results/ladder-compare.txt`) differ only on those 8 planes in kind (companion
rebuilt -> assembled; ratios move by 0.0005 to 0.009, shifts by up to 0.05 photosite) and elsewhere by a few
replaced sites. Each changed group, judged from its frames by the gate's own measurements in both arms
(`qr_gain_weave`, `results/ladder-rungs-*.txt`; the base gate's `judge`, which also reads the local test that the
render's highlight gate skips on a thin witness):

- Plane 6 base (gains 1.11, 1.13, 1.10): one shot -> four shots, as section 7. **Right.**
- Plane 5 rung, frames 37-40 (gains 1.01, 1.03, 1.03): off unmeasurable (structure 0.96, 0.71, 0.76) -> pass at
  the usual offsets, structure 0.98 to 0.995. **Right.**
- Plane 19 rung, frames 149-152 (gains 1.02 to 1.05): off misread member 4 as a slip ((1, -1)) -> pass at the usual
  offsets, structure 0.94 to 0.98. **Right.**
- Plane 33 rung, frames 261-264 (gains 1.00, 1.05, 1.04): off misread two offsets ((1, -2), (1, -1)) and so read
  1.16 px of local motion -> pass at the usual offsets, structure 0.94 to 0.998, passing the local test. **Right.**
- Plane 57 rung, frames 453-456 (gains 1.00, 0.996, 0.993: no change of light): off reads member 3 at (1, -2) and
  member 4 at (1, 0), a slip, rebuilt from measured positions; on reads member 4 at (1, -1) instead (structure 0.99
  in both arms, so its true place lies near half a photosite between), which covers the parities; the base gate
  then reads 1.39 px of local disagreement and would refuse it, but the render's highlight gate skips the local test
  on a thin witness and assembles it. **Doubtful**: the rebuild was the safer handling. This one is not a change of
  light: the gain term moved a half-photosite read by a whole photosite. It only matters where this companion
  replaces pinned sites (planes 57 and 58), and nothing showed there (below).

**Where the masters differ** (`ladder-diff.py`, `results/ladder-diff.txt`, `results/ladder-topblocks.txt`): 98.7 %
of pixels differ (the windows' block start moves every placed group's position slightly), 64 px blocks by
`|dL| / L` median 0.09 %, 99th percentile 0.34 %, largest 2.1 % (a row of small glints on a dark edge, x 5440,
y 1152). In the 12 most different blocks the fine-band energy (luminance Laplacian) reads 0.98 to 1.01 of off's,
except a near-black block at 0.87 (noise; L 0.0024). Doubled crops of the four largest (glints on the dark edge, the
bright green ridge at x 6848, y 2432, two dark areas) look the same in both arms; the difference panels at 16 times
show grain, not structure. **No place where on is worse was found**; no crops kept.

**Ready for integration:** yes, with the bound at 1.15, after the root's timings. Known limits to carry: set F's dim
groups at the structure limit, and plane 57's kind of rung (a half-photosite member assembled on a thin witness
where the rebuild would have taken it) as a candidate for the next round.
