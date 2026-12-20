# qf-chroma: a guided colour-difference filter at the write (hunt log Q14)

> Code (`38f056c6d`, formatted in `1486934a5`) not on main; kept as
> [a patch](qf-chroma/chroma-filter-code.patch) against `2006aba73`. Interim, unreviewed.

Status: stopped by the root on 2026-12-19 at about 22:10 (see the last section); exports and owner pairs not done. Lane `qf-chroma` of the quality fixes of 2026-12-18, worktree
`C:\strehl-scratch\impl\wt\qf-chroma`, branch `impl/qf-chroma`, based on main `2006aba73`. Scratch
`C:\strehl-scratch\impl\qf-chroma\`. Evidence in [qf-chroma/](qf-chroma/).

## The defect

At the write, red and blue are green plus a 1 px Gaussian of their difference from green
(`crates/strehl-cli/src/merge_cmd/colour-carry.rs`, `smooth_chroma`; the glint layer's rows through
`smooth_chroma_where`, called from `glint-layer.rs` `smooth_chroma`). The difference is an absolute
quantity: a bright saturated sample carries a large one, a dark sample a small one. So within one or two
pixels of an edge between a saturated surface and a darker one the dark side takes the bright side's
colour and the bright side loses some. The hunt's review measured it on the moth (the published
"butterfly", capture `stack-1796648455445-2293`) against `STREHL_CARRY_RGB=raw`, in five native 400 px
windows: dark side chroma x1.31 to x1.59, bright side x0.82 to x0.91 (reviews/qh-code.md, qh-code-02).

## Which code produces the product's pixels, by fold

The smoothing runs once per render, on the CPU, in `write_merged_observed_with_reconstruction`
(`merge_cmd.rs`), after the fold has returned its merged planes and after the restoration. The GPU fold
and the CPU fold both return `Merged::Bands` to that same function, and no chroma code exists in
`strehl-gpu` (VERIFIED by reading: `grep -rn chroma crates/strehl-gpu/src` finds nothing). So on both
folds the product's pixels come from `colour_carry::smooth_chroma` for the picture and
`glint_layer::smooth_chroma` for the glint layer's rows, and this lane's filter replaces both in the same
place. The session consumer (stacking during capture) calls the same write.

CPU-fold proof: the lane does not run the CPU fold (the rules sheet). The change does not touch either
fold, only the shared write, so off-identity on the CPU fold is ARGUED, not shown. A one-stack CPU-fold
off-identity check is owed formally by the contract and is left to the root.

## Pass lines

Written before the first render with the switch on (this file's first commit). Windows: the review's
five on the moth, 400 px, origins (2000, 1700), (4950, 2250), (4550, 4550), (6140, 1856),
(4800, 5900). Classes: the review's own, defined on the raw arm's camera green (`chroma_review.py`):
bright side (G at least 3 x its 3 x 3 minimum, under display white), dark side (G at most a third of
its 3 x 3 maximum, over 1/64 of display white), glint core (luminance over 2 x display white) and its
2 px ring, flat (7 x 7 max / min of G under 1.25, 1/32 to 1/2 of display white), ground (luminance under
2 x the baseline black). Hair: the lit pixels (1/64 to 1 of display white, no core or ring) of the hair
window (4550, 4550). Colour noise: rms of OKLab a and b minus their 5 x 5 mean, x100, on the class. A
class with fewer than 20 px in a window is not judged there.

From the root (minimum):

1. **Dark side.** Lent chroma against the raw arm at 1.10 or under in every moth window (today 1.31 to
   1.59).
2. **Bright side.** Kept chroma against the raw arm at 0.95 or over in every moth window.
3. **Colour noise.** In the flat class, in hair, and on the bright side of edges: a and b each at most
   1.15 times the default arm's, in every moth window.
4. **Ground.** Every sample that is exactly zero in all three channels in the default arm stays exactly
   zero, in the master and in the HDR export at the owner's settings. **Glint cores.** On the core class,
   OKLab difference against the default arm, x100: median at most 1.0 and 99th percentile at most 4.0
   (an OKLab JND is about 2 in these units).
5. **Off.** Off (unset, empty or `smooth`) byte-identical to the base build on three captures: the moth,
   the glitter weevil (`stack-1795460665629-8651`) and the green scarab (`stack-1796268703331-23913`),
   master SHA-256, GPU fold.
6. **Whole-frame audit**, both ways, on the moth and on the glitter weevil (not tuned on): what got
   better and what got worse, with colour speckle in hair, zipper at edges and false colour in fine
   detail looked for by measure and by eye.

Added by the lane:

7. **Mirror.** The product's switched-on arm equals this lane's Python mirror run on the raw arm (median
   relative difference at most 1e-4 off the glint layer), so the window numbers are the product's.
8. **No new negatives.** On the dark side, the share of samples with camera red or blue under -0.01 is no
   higher than the default arm's.
9. **Reported without a line:** colour noise on the dark side; a structure-free noise measure (noise
   added from the injected model to the raw arm and the filters' output differences measured), since the
   high-pass measure of line 3 also counts a sharper colour edge as noise (it can be fooled in the
   direction against the guided filter).

The lines are judged per variant. A variant that fails line 3 is reported as a negative with its
numbers.

## Controls

### The lend metric made to fail (MEASURED)

`python -I scripts/controls.py <render log>` ([tables/controls-synthetic.txt](qf-chroma/tables/controls-synthetic.txt)),
exit 0. A noiseless synthetic edge, bright yellow-green (camera 0.45 / 0.60 / 0.12) against a dark
blue-grey (0.02 / 0.05 / 0.06): the default smoothing reads dark side x2.682 and bright side x0.739 against
the truth; the raw arm against itself reads x1.000 on both; the guided arm (k = 3) x1.000. With one
frame's model noise the classes hold and raw against the truth reads x1.000 / x1.001. A guided filter
with an infinite range equals the default smoothing to 2.4e-7.

### Line 3's measure made to fail (MEASURED)

`python fooled.py <render log>` ([tables/metric-fooled-noiseless.txt](qf-chroma/tables/metric-fooled-noiseless.txt)),
exit 0. A noiseless synthetic scene of scale-like ellipses and hair-like strands with edges blurred at
0.7 px. With no noise at all the review's colour-noise measure (OKLab a, b minus the 5 x 5 mean) reads
the truth itself at 1.13 / 1.60 on the bright side against the default smoothing's 0.79 / 1.21: a perfect
filter would read x1.43 / x1.32 of the default and fail line 3. The measure counts a sharp colour edge
as noise, so it is fooled in the direction against any filter that keeps the edge. Line 3 is therefore
also judged on a temporal measure (next section), which the lines did not name but AGENTS asks for
("compare temporal sigma with like quantities").

### Temporal colour noise from the fold's two halves (MEASURED)

The restoration keeps two half-stacks (alternate folded frames). A diagnostic build
([scripts/halves-dump.patch](qf-chroma/scripts/halves-dump.patch), applied on `38f056c6d`, built, the
source change reverted; **never on the branch**) writes each half as the write develops it before the
restoration and the chroma filter. Its master equals the base's (`542524b15043f69c`), so the hook
changed nothing else. `halves.py` runs every filter (Python mirrors) on each half and takes the rms of
the OKLab a, b difference over sqrt 2: structure common to the halves cancels, what remains is their
noise and their small differences of focus and placement, for every arm alike. The injected model in
the render log: green gain 0.4040 DN/e, read floor 1.33 DN, 14848 DN per unit (ISO 100).

Moth, whole frame, tiles of 512 px, the product's model ([tables/moth-halves-whole.txt](qf-chroma/tables/moth-halves-whole.txt)):

| class | px | default | raw arm | guided k 3 | guided-dark k 3 | guided k 30 |
| --- | --- | --- | --- | --- | --- | --- |
| bright side | 947 793 | 0.442 / 0.458 | x1.75 / x1.68 | x1.63 / x1.54 | x0.88 / x0.89 | x1.23 / x1.25 |
| dark side | 637 067 | 0.552 / 0.518 | x1.62 / x1.75 | x1.45 / x1.60 | x0.91 / x0.98 | x1.00 / x1.13 |
| flat | 67 571 | 0.063 / 0.067 | x2.59 / x2.66 | x1.12 / x1.07 | x1.05 / x1.03 | x1.00 / x1.00 |
| lit | 32 808 401 | 0.283 / 0.278 | x1.74 / x1.74 | x1.49 / x1.46 | x1.01 / x0.99 | x1.07 / x1.07 |

The five windows with the product's model ([tables/moth-halves-windows.txt](qf-chroma/tables/moth-halves-windows.txt)):
worst ratio to the default over bright side, flat and hair: guided k 3 x2.20, guided k 10 x1.94,
guided k 30 x1.45, guided-dark k 3 x1.22, guided-dark k 30 x1.09; raw x2.77.

So the review's cost is real noise, not only the measure's bias: the guided filter at k = 3 keeps
nearly the raw arm's temporal colour noise wherever the surface has texture, because a one-frame noise
range in ln G (sigma 0.0148 at 1/8 of the range, 0.0074 at 1/2) is far narrower than the scale's own
texture, so textured neighbours are excluded as if they were edges (ARGUED from the numbers). In
absolute terms the default's temporal colour noise on the bright side is 0.44 to 0.70 (x100) and the
guided arm's 0.73 to 1.08 for one half; the full stack carries about 1/sqrt 2 of that (DERIVED): under
one OKLab JND (about 2) before the owner's vibrance 50 and saturation 10.

## What was built

On the branch (`38f056c6d`, fmt fix in the head commit):

- `crates/strehl-cli/src/merge_cmd/colour-carry.rs`: `guided` (7 x 7 product of the existing 1 px
  Gaussian taps, edge clamped as `axial_colour::blur`, each tap times
  `exp(-(ln G_j - ln G_i)^2 / (2 k^2 (v_i + v_j)))`, `v` the injected model's one-frame variance of
  ln G, `(gain s + floor^2) / s^2`, `s` in DN, at least 1 DN); `smooth_chroma` and
  `smooth_chroma_where` call it when asked, so the picture and the glint layer's rows take the same
  filter. `Guide`, `GUIDED_K = 3.0`, `set_noise`, `set_dn_per_unit`; the filter is parsed at the
  carry's activation (a misspelt value fails before the fold) and cleared with the carry. One report
  line, `chroma filter   : GUIDED (...)`, with the model's values and the range at three levels.
- `optical-restore.rs`: `ChromaFilter` and `parse_chroma_filter`; `chroma_measured` now reads through
  them (same values, same meaning; the error text for a bad value names the two new ones).
- `merge_cmd.rs`: `colour_carry::set_noise(&noise)` beside the restoration's, and
  `set_dn_per_unit(range / (gains[1] * eg))` before the smoothing at the write.
- Switches: `STREHL_CHROMA_FILTER=guided` (symmetric range) and `guided-dark` (the range weight only for
  a neighbour brighter than the sample; my reading of the review's "guided weights only where the
  neighbour is much darker (the dark side's borrowing is the larger error)": the dark sample stops
  borrowing). `STREHL_CHROMA_GUIDED_K` (0.25 to 1000) for experiments. Default: unset, the code of
  before.
- Unit tests: `the_guided_filter_at_its_tiles_equals_the_whole_images` (bit for bit, both variants),
  `an_unbounded_range_gives_the_gaussian`, `the_guided_filter_keeps_colour_on_both_sides_of_an_edge`
  (the defect and both variants on a synthetic edge), `the_chroma_filter_setting_parses`.

Cost, DERIVED, not timed (rule 51 is the root's): 49 exponentials per sample on 60 MP, once per render at
the write on the CPU, plus the glint layer's rows; about 1.2 GB more at the write (ln G and its variance,
4 bytes each, and the output, 12 bytes a sample). One moth render with `guided` was stopped by the
watchdog at 9.2 GB available while this lane's own test build ran beside it; the rerun alone kept
17.3 GB available (peak private 33.5 GB against 33.3 GB for the base render).

## Results on the moth (tuned on), the product's arms

Renders (GPU fold, `scripts/run.py`, batches `b1-base.txt`, `b2a-off.txt`, `b2c.txt`; ledger lines in
[tables/ledger.txt](qf-chroma/tables/ledger.txt)): base default `542524b15043f69c`, base raw
`894afdd60f2d7e89`, `guided` `e2ee845c54622f29`, `guided-dark` `7279b6ae619e5bca`; every exit 0, the
capture's listing unchanged.

Windows (`windows.py`, [tables/moth-windows-product.txt](qf-chroma/tables/moth-windows-product.txt)),
chroma against the raw arm, and colour noise (review's measure) a / b:

| window | class | px | default | guided | guided-dark |
| --- | --- | --- | --- | --- | --- |
| (2000, 1700) | bright | 1797 | x0.861, 2.08 / 1.74 | x0.992, 3.32 / 2.52 | x0.733, 2.67 / 2.43 |
| | dark | 1444 | x1.320 | x0.991 | x0.786 |
| (4950, 2250) | bright | 3074 | x0.812, 2.08 / 2.15 | x0.981, 2.76 / 3.05 | x0.592, 2.43 / 2.60 |
| | dark | 4059 | x1.583 | x0.987 | x0.684 |
| (4550, 4550) | bright | 7684 | x0.907, 0.96 / 0.96 | x0.967, 1.78 / 1.78 | x0.539, 1.09 / 1.05 |
| | dark | 3904 | x1.574 | x0.963 | x0.643 |
| | hair | 81 400 | 0.73 / 0.72 | 1.33 / 1.27 | 0.85 / 0.81 |
| (6140, 1856) | bright | 3952 | x0.864, 2.10 / 2.16 | x0.988, 2.82 / 3.24 | x0.566, 2.30 / 2.57 |
| | dark | 6307 | x1.608 | x0.993 | x0.686 |
| (4800, 5900) | bright | 3361 | x0.820, 0.44 / 0.48 | x0.934, 1.02 / 0.97 | x0.573, 0.54 / 0.57 |

The flat class holds 19 to 25 px a window (judged in two: guided 0.10 / 0.22 against 0.09 / 0.20, and
0.09 / 0.07 against 0.09 / 0.09). The base pair reproduces the defect: dark side x1.320 to x1.608, bright
x0.812 to x0.907 (review: x1.31 to x1.59 and x0.82 to x0.91).

### The lines, per variant

| line | guided (k 3) | guided-dark (k 3) |
| --- | --- | --- |
| 1 dark side at 1.10 or under | **pass**, x0.930 to x0.993 | **pass** in form, x0.64 to x0.79: it takes colour away instead of lending it |
| 2 bright side at 0.95 or over | **fail**, x0.934 in (4800, 5900); x0.967 to x0.992 elsewhere | **fail**, x0.54 to x0.73 |
| 3 noise at 1.15 or under (review's measure) | **fail**, worst x2.29 | **fail**, worst x1.40 |
| 3 noise, temporal (halves) | **fail**, worst x2.20 | **fail**, worst x1.22 |
| 4 cores: median 1.0, p99 4.0 | **fail** in the glint field (6140, 1856): median 0.13, p99 9.68; pass in the other two (p99 1.10, 1.73) | pass (p99 0.43 to 2.12) |
| 4 ground: exact zeros | the masters hold no exact zero (base, raw: 0 of 60 217 344 px); export: see below | the same |
| 7 mirror | **pass**, median relative difference 2.3e-7 to 7.3e-6 | **pass**, 1.3e-7 to 1.1e-5 |
| 8 no new negatives | **pass**: dark-side camera R or B under -0.01 0 % in every window (default 0 to 10.9 %) | **pass**, 0 % |

`guided-dark` is a negative by construction: weighting only brighter neighbours makes every textured
sample borrow from its darker neighbours, whose colour difference is smaller in absolute terms, so
chroma falls on both sides (x0.54 to x0.79) and on the whole frame (below). It cannot be fixed by a wider
range (mirror, k 30: bright x0.608) because the bias comes from the one-sidedness itself (ARGUED, and
MEASURED at k 3, 10, 30).

### Whole-frame audit, moth (MEASURED)

`audit.py`, tiles of 256 px, [tables/moth-audit-guided.txt](qf-chroma/tables/moth-audit-guided.txt),
[tables/moth-audit-guided-dark.txt](qf-chroma/tables/moth-audit-guided-dark.txt):

| | raw arm | default | guided | guided-dark |
| --- | --- | --- | --- | --- |
| dark side (639 235 px), chroma against raw | 1 | x1.395 | **x0.981** | x0.714 |
| bright side (950 803 px), chroma against raw | 1 | x0.843 | **x0.979** | x0.640 |
| colour noise, lit away from edges | 1.214 | 0.589 | 1.005 (x1.71) | 0.667 (x1.13) |
| colour noise, bright side | 2.781 | 1.646 | 2.656 (x1.61) | 1.949 (x1.18) |
| speckle px (chroma 4 off its 3 x 3 median) | 271 500 | 64 280 | 228 300 (x3.55) | 74 730 (x1.16) |
| second-difference energy of a, b at edges | 9.36e7 | 4.42e7 | 8.02e7 (x1.81) | 4.03e7 (x0.91) |
| colour over 6 on grey fine detail, px | 3004 | 30 | 1396 | 18 |

Better with `guided`: the lent colour is gone over the whole frame, not just in the windows; the
tiles where it fell most go from x1.89 to x2.09 to x0.94 to x1.00. Worse: the colour speckle, the pixel
to pixel colour variation at edges and false colour on grey fine detail all move most of the way to the
raw arm's. The extreme tile ratios (second difference x16.8 at (3072, 4352)) sit in dark tiles with few
edge pixels and small absolute energy (3 916 raw, 160 default, 2 684 guided).

### Variants tried only in the mirror (MEASURED on the windows and the halves)

None meets lines 1 to 3 together ([tables/moth-windows-sweep1.txt](qf-chroma/tables/moth-windows-sweep1.txt),
[sweep2](qf-chroma/tables/moth-windows-sweep2.txt), [ratio](qf-chroma/tables/moth-windows-ratio.txt),
[product](qf-chroma/tables/moth-windows-product.txt), [halves](qf-chroma/tables/moth-halves-ratio.txt)):

| variant | dark side max | bright side min | noise, review's measure | noise, temporal (bright, hair) |
| --- | --- | --- | --- | --- |
| guided k 10 | x0.977 | x0.880 | x1.74 | x1.94 |
| guided k 30 | x1.088 | x0.830 | x1.36 | x1.45 |
| guided-dark k 30 | x1.060 | x0.608 | x1.02 | x1.09 |
| guided-ratio k 30 (the difference lent at the sample's brightness, G_i sum w d / sum w G) | x1.014 | x0.876 | x1.36 | not run |
| guided-dark-ratio k 30 | x1.003 | x0.867 | x1.30 | x1.02 to x1.36 |

A wider range gives back noise and gives back the bright side's loss at the same time: what the bright
side loses is the dark neighbours' share of the average, and keeping it means not averaging over them.
Lines 2 and 3 pull against each other at every k measured (MEASURED); I found no point that meets both.

## The glitter weevil (not tuned on)

Windows chosen by `pickwin.py` (the 400 px tiles where the default lends most against the raw arm,
[tables/weevil-window-pick.txt](qf-chroma/tables/weevil-window-pick.txt)): (6400, 2000), (6000, 2800),
(5600, 2400), (6000, 800), (5600, 1600). No hair window (the weevil has none); the lit class stands in.

Mirror arms on the base pair ([tables/weevil-windows-mirror.txt](qf-chroma/tables/weevil-windows-mirror.txt)):
default dark side x1.158 to x1.365, bright x0.905 to x0.933. `guided` k 3: dark max x0.959 (pass),
bright min x0.976 (pass), noise worst x2.28 (fail). k 10: x0.962 / x0.937 / x2.08. k 30: x1.186 /
x0.914 / x1.25. `guided-dark` k 3: x0.751 / x0.565 / x1.08.

Temporal noise from the weevil's halves (diagnostic render, master `20206763fa66fb21` = base;
[tables/weevil-halves-windows.txt](qf-chroma/tables/weevil-halves-windows.txt),
[tables/weevil-halves-whole.txt](qf-chroma/tables/weevil-halves-whole.txt)): in the five windows the
bright side x1.09 to x2.30 for `guided` k 3, x1.00 to x1.15 for `guided-dark`, x0.99 to x1.09 for
`guided` k 30; whole frame, lit class: `guided` x1.45 / x1.37, `guided-dark` x1.12 / x1.09; flat
x1.03 / x1.02 and x1.01 / x1.01.

The product's `guided` arm (master `b5abf29c4acf710a`, [tables/weevil-windows-product.txt](qf-chroma/tables/weevil-windows-product.txt))
matches its mirror (median relative difference 8.3e-7 to 6.1e-6) and the lines read: dark side max
x0.959 (**pass**), bright side min x0.976 (**pass**), noise worst x2.28 (**fail**), cores p99 3.93 to 12.83
against the default (**fail**), no dark-side negatives (**pass**). The `guided-dark` arm on the weevil
was not rendered (queued when the root stopped the lane); its lines come from the mirror above.

Whole-frame audit ([tables/weevil-audit-guided.txt](qf-chroma/tables/weevil-audit-guided.txt)):

| | raw arm | default | guided |
| --- | --- | --- | --- |
| dark side (175 387 px), chroma against raw | 1 | x1.227 | **x0.930** |
| bright side (5 226 872 px), chroma against raw | 1 | x0.847 | **x0.922** |
| colour noise, lit away from edges | 0.616 | 0.315 | 0.466 (x1.48) |
| colour noise, bright side | 0.675 | 0.262 | 0.408 (x1.56) |
| speckle px | 8 152 | 620 | 7 688 (x12.4) |
| second-difference energy at edges | 4.76e7 | 4.12e6 | 1.24e7 (x3.00) |
| colour over 6 on grey fine detail, px | 289 | 11 | 108 |

The weevil, not tuned on, repeats the moth: the lent colour goes and the colour speckle comes back
nearly to the raw arm's count.

## Rule 57: the finished pictures

**Not done: stopped before the exports ran** (the root's stop of 2026-12-19). Batch
`scripts/b3-export.txt` (HDR export at the owner's HDR preset with the owner's recipe, five files) had
not started; `scripts/post-export.sh` (Web emulation, line 4 in the export, code differences) has not
run. Line 4's ground half (exact zeros in the HDR export) is therefore open.

## The owner's pairs

**Not done** (they need the exports). `scripts/owner-pairs.sh` makes them: three gain windows
(moth glint field (6150, 1880), moth green vein (5000, 2300), weevil scale edges (6450, 2050)) and three
cost windows (moth hair (4600, 4600), moth speckle tile (1792, 768), weevil speckle tile (6400, 3328)),
256 px, today | guided, with 3 x copies and the Web view of the same places. `captions.txt` is still to
be written after looking at them.

## Not done, and why

- Timings (rule 51) and the CPU fold: not the lane's (the rules sheet). Off-identity on the CPU fold is
  owed formally (one stack); ARGUED safe, since the change sits in the write both folds share.
- No install, no default changed, no desktop setting.
- The flat class is small on the moth (19 to 25 px a window; 67 571 px over the whole frame), so the
  flat line rests mostly on the whole-frame halves numbers and on the weevil.
- The mirror-only variants (k 10 and 30, `guided-ratio`, `guided-dark-ratio`) were not built; their
  numbers come from the Python mirror, which matches the product's k 3 arms to a median relative
  difference of 1e-5 or better.
- The temporal measure's halves are the restoration's unrestored halves; the product's arms are
  restored before the filter. The ratios between filters are what the record uses; their absolute
  values are not the master's.

## Checks (MEASURED)

`checks.sh` (lean environment, every `STREHL_*` unset, `--locked`, never `-q`; "Compiling strehl-cli" and
"Checking strehl-cli" seen), on `1486934a5`'s code less its formatting (`38f056c6d` plus the test fix):

- The lane's eight `colour_carry` tests pass, the four new ones among them.
- `cargo test -p strehl-cli --lib --bins --tests`: exit 101, 704 passed, 15 failed. Thirteen are the
  same thirteen that fail in candidate 21's integration checks
  (`integration/c21/checks/test-cli.log`: experiment harnesses wanting files or fresh output folders).
  Two more failed here only: `glint_layer::tests::adding_prepared_weights_equals_adding_the_frame` and
  `m194d_independent_consumer_tests::independent_candidate_layout_and_source_power`; each passes run
  alone (exit 0). The first reads a process-wide layer another test can take; neither touches this
  lane's code (ARGUED). The strehl-edit race the root named (Q58) is not in this crate.
- `cargo clippy -p strehl-cli --all-targets --no-deps -- -D warnings`: exit 101 on 8 lib and 33 lib
  test lints and one example that does not compile, as in candidate 21's checks; none in this lane's
  files (grep finds no `colour-carry` line in either clippy log).
- `cargo fmt -p strehl-cli -- --check`: exit 1, every difference in files this lane did not touch or at
  lines it did not touch (`merge_cmd.rs` 3147 to 16400; this lane's hunks are at 10909 and 14134).

The renders used `38f056c6d`'s build (`4e94f1148f6a2367`); the head adds formatting and a test literal
only.

## What a reviewer should attack

- The classes and windows are the review's own and mine: a reviewer should pick windows blind and check
  that the dark-side gain and the noise cost both hold there.
- The temporal measure: the halves come from the diagnostic patch; check that the patch's normalisation
  equals the write's (its master matched the base, which says it changed nothing, not that the halves are
  right). The half levels read 0.92 of the raw master's camera RGB in one window, which the restoration
  and the master's own scaling may explain (UNVERIFIED).
- The core line: `guided` moves glint cores in the moth's glint field by up to 19.6 (x100) from the
  default, towards the raw arm (p99 against raw 10.43 default, 1.55 guided). I read that as the default's
  lending inside the cores, not damage, but the line as written ("unchanged") fails.
- Whether the cost is visible at the owner's settings: the pairs say yes at native scale with the
  owner's vibrance; a reviewer should look at them on the owner's display.

## State at the stop of 2026-12-19

The root stopped the lane at about 22:10 for a PC restart (quiet flag up).

**Done and proven** (sections above): the defect reproduced on the base build; the lend metric's
control and line 3's measure shown fooled by structure; the filter built behind
`STREHL_CHROMA_FILTER=guided` / `guided-dark` (off byte-identical on the moth, the weevil and the green
scarab, GPU fold, masters `542524b15043f69c`, `20206763fa66fb21`, `af2f8af5f5405132`); product arms equal
their mirror; windows, temporal noise from the halves and whole-frame audits on the moth (tuned) and the
weevil (not tuned). Verdict so far: **`guided` removes the lent colour (dark side x0.93 to x0.99, bright
x0.93 to x0.99) but fails the noise line (temporal x1.5 to x2.2, speckle x3.6 and x12.4 whole frame);
`guided-dark` fails by construction (chroma x0.54 to x0.79). No k measured (3, 10, 30; 100 for the ratio form) and no mirror variant
met lines 1 to 3 together. A negative for the lines as written; the trade is for the owner's eye.**

**Interrupted, nothing running:** batch `b2c.txt` job `new-weevil-guided-dark` and batch
`b3-export.txt` (all five exports) were waiting in the queue and never started; both runners were
stopped by process id, their tickets removed; no lock held; no partial output exists.

**Next steps** (in the worktree's `experiments/quality-fixes-2026-12-18/qf-chroma/scripts`, owner away,
quiet flag down):

1. `python -I run.py b3-export.txt` (five HDR exports into `C:\strehl-scratch\impl\qf-chroma\x\`).
2. `bash post-export.sh` (Web emulation, zeros, code differences); record line 4's export half.
3. `bash owner-pairs.sh`; look at every pair at 1:1 and 3 x; write `owner-pairs/captions.txt` (gain and
   cost honestly); `git add -f` the PNGs (under 15 MB in total).
4. Optional: the weevil `guided-dark` render (last line of `b2c.txt`) for a product check of its mirror.
5. Fill "Rule 57" and "The owner's pairs" above, set the status line, commit, report to the root.

**Paths in scratch** (`C:\strehl-scratch\impl\qf-chroma\`): `base\strehl.exe` (base build
`3910385ad9648412`), `new\strehl.exe` (lane build `4e94f1148f6a2367`, `38f056c6d`), `diag\strehl.exe`
(halves dump, `cdadfc25a1ca79d4`); masters under `r\` (base-moth, base-moth-raw, base-weevil,
base-weevil-raw, base-scarab, new-*-off, new-moth-guided, new-moth-guided-dark, new-weevil-guided,
diag-moth, diag-weevil); halves under `halves\moth` and `halves\weevil` (1.4 GB each); owner preset
and recipe copies under `owner\`; audit tile tables under `audit\`; the ledger `ledger.txt`; logs and
check logs under `logs\`. The worktree's `target\release\strehl.exe` is the **diagnostic** build: rebuild
before using it for anything else.
