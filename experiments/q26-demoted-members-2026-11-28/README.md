# Q26, first step: a demoted four-shot group keeps its light

Survey item Q26 (`docs/proposals/2026-11-improvement-opportunities.md`, section 4.4):
a group the gate demotes is folded as member 1 demosaiced, and members 2-4 are not
decoded. This record covers the **first** of Q26's three steps only: fold all four
members as single-shot light at their measured offsets. Not built: per-tile demotion
from the witness's tile map, three-member assembly. Ledger row:
`q26-demoted-members-2026-11-28` in `docs/agents/milestone-ledger.md`.

## What was built

Switch `STREHL_DEMOTED_MEMBERS` (default off; declared in `scripts/check-defaults.py`):

- `off` (unset, empty, `0`): nothing changes. `StackGroups::prepare_with` returns
  for a demoted group exactly as before, and `fold_demoted` returns at once.
- `fold`: a demoted group's members 2-4 are decoded (also when the journal already
  knew the verdict) and combined into member 1's mosaic **before** the gather
  (`crates/strehl-cli/src/demoted-members.rs`). At every active site of member 1,
  of colour `c`, member `k` contributes its Malvar estimate of `c` at
  `x + o_k + r_k` (bilinear between its photosites; `o_k` and `r_k` are the group
  measurement's integer offset and residual), divided by its exposure gain. It is
  admitted only within 4 sigma of member 1's sample, sigma being the injected
  model's temporal noise of the difference of two samples at member 1's signal.
  Clipped sites, the margin outside the active area, and members that cannot be
  placed (structure factor at most 0.8, a non-finite residual or gain, other levels
  or geometry) are left alone. Each folded group prints one line (members' shifts,
  admitted fraction, samples per site).
- `negate`: placebo, the residuals applied reversed.
- The `member1` comparison arm ignores the switch.

Route, and why it is the least invasive: the fold stays one frame per focal plane.
The combined mosaic replaces member 1's samples in `RawPyramidSource::decode_with`
(`merge_cmd.rs`, one call after `prepare_with`), so the warp map, the preview, the
depth pass, the half-stacks, highlight fusion and both folds (CPU and GPU, which
stages raw CFA) see an ordinary demoted frame with more light. The plane's warp then
places member `k` at the warp composed with its measured offset plus residual. A
row-partial decode of such a frame (the restoration's reference tiles) is redirected
to a whole decode (`StackGroups::folds_members_of`), so the restoration reads what
the fold read. Price: members 2-4 are interpolated twice (here, then by the gather),
where four separate fold frames would be interpolated once; and the fold's noise
model still treats the plane as one exposure (conservative: its gate thinks the
plane noisier than it is).

Not touched: highlight companions (a demoted *companion* group is still its member
1), `STREHL_SELF_FLAT` (default off; it would flatten the combined samples with
member 1's pattern), the assembled path, anything under `crates/strehl-ui`,
`crates/strehl-capture`, alignment or tone code.

## Relation to N11

N11 ("place every member where it was measured": kernel regression per colour onto
the output grid with a robustness weight, one assembly for any burst) is the
general form. This step is its degenerate case: one colour per site (member 1's),
one whole-frame placement per member (no tile map), member 1 as the robustness
reference, an intermediate grid (member 1's mosaic) instead of the output grid.
Left for N11: assemble every colour from every member at measured positions (which
also covers Q27's slipped members and Q26's three-member step), local placement from
the witness's tile map, a consensus robustness weight instead of member 1 as
reference, one interpolation by gathering each member through its composed
placement in the fold itself (CPU gather and GPU kernels), carrying each site's
real variance into the fold's gate, and N12's extra members weighted by blur.

## Evidence

Builds: old `strehl.exe` from `9cc086829` (sha256 `a7c1eb49...077c`), new from
`9cc086829` plus this change (`ecc5c333...8124`), release, built in a separate
worktree and target directory; then two lint-only edits (a type alias, a module
`allow` for `!(x < limit)`, a test loop), re-tested, and ported onto `b46ac58bb`,
where the 23 pixel-shift and demoted-member tests pass again (debug).

### Unit tests (VERIFIED, `cargo test --locked --release -p strehl-cli --lib`)

11 new tests, all pass: 8 in `demoted_members::tests`, 3 in `pixel_shift_cmd::tests`.

- `the_planted_members_measure_where_they_were_put`: the fixture's convention is the
  measurement's (`measure` reads the planted offsets, residuals within 0.08).
- `a_still_group_keeps_its_light`: error against the truth 1439.4 -> 477.9 DN^2
  (0.33x), 3.918 samples a site.
- `a_member_that_moved_in_places_is_refused_there` (the failing input): one member
  displaced 3 photosites over a textured patch. Member 1 alone 1612.9 DN^2 there;
  an ungated mean 13904.7 (8.6x, the input makes the plain mean fail); gated 1063.7.
  The moved member admitted at 18055 of 20480 sites against 19963 and 19956.
- `the_reversed_residual_placebo_does_worse`: measured placement 571.3 DN^2
  (3.917 a site), residuals reversed 1522.9 (3.743), member 1 alone 1435.3.
- `members_that_cannot_be_placed_change_nothing`, `clipped_sites_and_the_margin_are_left_alone`,
  `a_brighter_member_is_scaled_to_member_1`, `the_switch_parses_and_defaults_off`.
- `with_the_switch_off_a_demoted_group_is_member_1_alone`: off, a demoted group known
  to the process decodes no member (their files do not exist, and nothing fails),
  keeps nothing, leaves the frame untouched, redirects no row decode, and the banner
  is unchanged. `with_the_switch_on_a_demoted_groups_members_are_decoded`: on, the
  same group's members are decoded (the decode fails naming a member file).
  `fold_demoted_folds_the_kept_members_once`.

Whole `strehl-cli` lib suite: 357 passed, 13 failed, 21 ignored. The 13 are the
M194f/M194g/native-green-probe private and independent controls, which fail on
fixtures the root supplies ("root provides a fresh output directory", files not
found); none is in a module this change touches (ARGUED, not rerun on the old
build). Clippy (`--lib --tests --no-deps`) has no finding in the changed code;
rustfmt clean on the two files it formats whole; `check-defaults.py` 0 undeclared
(fails only on `STREHL_RESTORE`, as before).

### Default path byte-identical (VERIFIED, render comparison)

The new build's default render (the harness's `gpu-default` arm) against the old
build's (`render-one.py`, the harness's command and environment, fresh cache, plus
`STREHL_DEPTH_MAP=on` for the depth map used below): linear master and 16-bit sRGB
TIFF are file-identical, sha256 `1ea84c2f...6975` and `372b46d9...274d`
(`results/demoted-tiles.json`, `default_path_identity`). A by-product: the depth map
switch did not move a byte on this stack.

### The real stack (MEASURED, GPU fold, one subject)

`D:\StrehlCaptures\stack-1795860804269-14989` (2026-11-28 dragonfly wing, 216 planes),
`python scripts/second-subject.py STACK --switch STREHL_DEMOTED_MEMBERS=fold --out
C:\strehl-scratch\q26\harness --fold gpu --cli <new> --keep`. Ten planes demoted,
the same in both arms: 7, 23, 26, 27, 74, 78, 134 (witness tiles disagree locally,
0.52-0.65 px at p99 against 0.51) and 76, 80, 92 (a shot slipped a whole photosite).
Each folded group: three members placed, 99.4-99.7 % of sites admitted per member,
3.98-3.99 samples a site (`results/gpu-switch.log`).

Harness (`results/harness-report.md`): the flat-ground control passed in every band
and channel. Switch over default, medians:

| Band, cycles/px | Ground noise R/G/B | Subject noise R/G/B | Subject signal R/G/B |
| --- | --- | --- | --- |
| 0.03-0.08 | 0.064 / 0.109 / 0.075 | 1.266 / 0.889 / 0.936 | 1.026 / 1.030 / 1.000 |
| 0.08-0.16 | 0.119 / 0.227 / 0.153 | 1.061 / 0.946 / 1.014 | 1.010 / 1.057 / 1.011 |
| 0.16-0.24 | 0.188 / 0.276 / 0.189 | 0.979 / 1.060 / 1.076 | 1.019 / 1.070 / 1.029 |
| 0.24-0.32 | 0.272 / 0.280 / 0.234 | 1.044 / 1.124 / 1.118 | 1.049 / 1.082 / 1.058 |
| 0.32-0.45 | 0.313 / 0.309 / 0.294 | 1.189 / 1.193 / 1.186 | 1.118 / 1.125 / 1.114 |

Red and blue against green: unchanged (median 0.070 -> 0.069 px red, 0.072 -> 0.072
blue).

**The change is not confined to the demoted planes.** 99.99998 % of output pixels
differ, in every depth cell, at every distance from a demoted plane
(`results/demoted-tiles.json`, `where_the_switch_changed_the_picture`). Two global
couplings, both reacting to ten frames' content:

1. The fold. Plain ground's high-passed standard deviation, switch over default,
   median over the darkest fifth of 256 px tiles: 0.511 (restoration on), 0.525 with
   `STREHL_OPTICAL_RESTORE=off` in both arms; the same on the 137 ground tiles at
   least 6 planes from any demoted plane (0.511, 0.527); the like quantity, the
   half-stacks' `(odd - even) / 2`, 0.506 (`results/ground-restore-*.json`,
   `ground-noise.py`). The fold's own account moves with it: coefficients where no
   frame cleared the noise floor, final pass, band 1 0.0 % -> 2.3 %; ensemble
   averaging band 1 3.9 % -> 14.2 %, band 2 1.1 % -> 3.6 % (`results/gpu-nr-*.log`).
   DERIVED from the setup (only the ten demoted frames' samples differ between arms,
   VERIFIED by the off-path test and the code): in the default render the ten
   single-shot frames' noise wins the selection on plain ground across the whole
   picture, roughly doubling its noise; with their members folded in they no longer
   clear the gate there, and the ground is averaged. Not established which frames win
   where (no per-coefficient winner dump was taken).
2. The optical restoration's global fit moves: R kernel radius 21 -> 32, target
   0.55 -> 0.56 px, half-stack cutoffs 0.371/0.389 -> 0.367/0.396 cycles/px. That
   plausibly explains subject noise and signal both rising about 12-19 % in the
   finest band everywhere, far tiles included (ARGUED from the logs, not isolated).

Demoted planes locally, the harness's instrument restricted to the 90 tiles whose
median in-focus index is within one plane of a demoted plane, against the 555 tiles
at least 6 planes away as a reference (not a null: see above). Finest band
0.32-0.45 cycles/px, S/N default -> switch: demoted tiles 2.20 -> 2.29 red, 2.08 ->
2.26 green, 2.20 -> 2.41 blue; far tiles 4.82 -> 4.77, 4.62 -> 4.63, 4.84 -> 4.75.
A 4-10 % local fine-detail S/N gain on the tiles the demoted planes dominate, against
none elsewhere (MEASURED, one subject, confounded by the restoration's refit; the
half-stack instrument also dilutes it, since each demoted plane is in one half
only). Four native 384 px crops at the demoted planes' highest-contrast in-focus
cells (`crops.py`; planes 134, 92, 80, 78; origins in its output) showed no ghosting
or doubled edges by eye at the same display transform; the default's dark areas
carry a fine grid the switch's do not (UNVERIFIED beyond that inspection).

Timings: none reported as evidence (the harness's wall times ran beside a test build
and are not comparable).

## Not done, and what it would take to ship

- CPU fold arm, the `negate` placebo through the harness, a second subject.
- Rule 51 timings: the switch decodes three more RAWs and runs three banded Malvar
  passes per demoted plane on the decoder thread (and a whole decode for the
  restoration's reference rows of such a plane).
- The ground-noise finding deserves its own look independent of Q26: if single-shot
  frames in an otherwise four-shot stack win the selection on plain ground, any
  stack with demoted planes pays for it everywhere, and so would a mixed stack.

## Files

`demoted-tiles.py` (identity, where the change lands, the instrument by tile class),
`ground-noise.py`, `crops.py`, `render-one.py` (one render as the harness runs an
arm); `results/` holds the reports and the full-render logs. Renders, TIFFs, caches
and the worktree were deleted.
