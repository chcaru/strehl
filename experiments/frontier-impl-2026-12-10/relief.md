# Lane relief: Relief as an optional control in Develop (plan item D4)

Brief: [briefs/relief.md](briefs/relief.md). Allocation `frontier-impl-relief-2026-12-15`. Worktree
`C:\strehl-scratch\impl\wt\relief`, branch `impl/relief`, base main `f80dbdd37` (whose crates equal
candidate 14's: `git diff 0482bbfcc f80dbdd37 -- crates scripts` is empty). Scripts, results and
pictures are in [relief/](relief/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

## The picture

At 1.00, the strength the owner was shown, Relief does on the four photographs what the approved pair
showed: the dark pits, the brown cuticle between the scarab's ridges and the black velvet of the
harlequin open up, the bright tenth of the subject loses 0.09 to 0.16 stops, and the ground stays black.
The trade is the body's darks: tones that sit at 8-bit grey 7 to 16 today rise about one stop (to 13 to
28), and their fine noise rises with them. MEASURED on the build's own renditions (`relief-measure`,
`analyse.py`, `deciles.py`); look judged by eye, ARGUED.

Pairs for the owner, today against Relief 1.00, native 400 px crops, one display transform (the SDR
rendition's 16-bit sRGB codes rounded to 8 bits), origin and size in each name, in
[relief/pictures/owner/](relief/pictures/owner/):

| Photograph | Best place, full size | Worst place, full size | Web size (2546 px), best and worst |
| --- | --- | --- | --- |
| harlequin | `relief-harl-full-best-x6800-y3000-s400-...` (the approved crop: pits open, orange kept) | `...-worst-x5800-y600-...` (dark blue scale band: noise shows) | `relief-harl-web-best-x1675-y657-...`, `...-web-worst-x1407-y14-...` |
| scarab | `relief-scarab-full-best-x6400-y3000-...` (the approved crop: cuticle between ridges lighter) | `...-worst-x5200-y1600-...` (pitted dark field: pits and grain lifted) | `...-web-best-x1568-y657-...`, `...-web-worst-x1247-y282-...` |
| moth | `relief-moth-full-best-x7800-y5000-...` (hair: form opens) | `...-worst-x1200-y5000-...` | `...-web-best-x1943-y1193-...`, `...-web-worst-x175-y1193-...` |
| weevil | `relief-weevil-full-best-x6000-y2300-...` (pronotum scales) | `...-worst-x3400-y2800-...` (black band: grey scales and their noise lifted) | `...-web-best-x1461-y470-...`, `...-web-worst-x764-y604-...` |

The worst place is chosen by measure (the 400 px tile, half overlapping, with the largest rise of fine
noise in its darkest tenth). The best is the approved crop where one exists, the weevil's pronotum by
eye (the automatic pick was an edge) and the moth's automatic pick (largest gain of mid-tone form). Halo
and edge panels at 1.00 and at the maximum 1.25 are in [relief/pictures/](relief/pictures/)
(`relief-<tag>-full-edge-...`, `-glint-...`, `-reference-...`).

**Against the approved picture** (MEASURED, `refcmp.py`, the screen-rest panels cut back to their 400 px
crops; the build's "today" equals the panel's "today", 0 codes):

| Crop | Build 1.00 against approved, 8-bit codes mean / p95 | Change in stops p5 / p50 / p95, build | Approved |
| --- | --- | --- | --- |
| harlequin x6800 y3000 | 9.2 / 13 | -0.25 / -0.16 / +1.29 | -0.08 / 0.00 / +1.57 |
| scarab x6400 y3000 | 1.6 / 4 | -0.23 / +0.50 / +1.04 | -0.25 / +0.51 / +1.16 |

The scarab is the approved picture to within 2 codes. The harlequin's orange is 0.16 stops darker than
approved. The approved panel held the light of that crop alone (an orange crop), the product holds the
subject's brighter half over the whole beetle, whose black velvet rises a lot; and the pyramid runs over
the whole photograph, not a 1 600 px window. ARGUED: most of the
remaining gap is the whole-picture pyramid; of the two holds tried, neither brought it under 0.15.

## What was built

| File | What |
| --- | --- |
| `crates/strehl-edit/src/relief.rs` | The operator (`llf`, a port of the research round's `llf.py`), the field (`field`: matte, pivot, gain, hold, cache), `ReliefFile`, `relief_path`, constants |
| `crates/strehl-edit/src/neighbourhood.rs` | `staged_for_finish`: the neighbourhood stage, then Relief's gain; with Relief off it returns `with_neighbourhood` and nothing else runs |
| `export.rs`, `export-preview.rs`, `image.rs`, `display-region.rs` | Every renderer takes the gain: exports (all formats, SDR, HDR, gain map), the export preview, the whole SDR view, thumbnails, the Develop view's tiles and overview |
| `recipe.rs` | `DevelopmentRecipe::relief` (`#[serde(skip)]`: never read from or written to a recipe file), validated `0..=1.25` |
| `crates/strehl-ui/src/develop-station.rs` | The Relief row under Glints, `DevelopIntent::SetRelief` |
| `edit-workspace.rs`, `edit-recovery.rs`, `photo-history.rs`, `jobs.rs`, `export-station.rs`, `app-develop.rs` | Relief's own file beside the edits, a version, a recovery record, a re-stacked run, an Archive export's recipe and a repair carry |
| `agent-interface.rs`, `app-agent.rs`, `agent-mcp.rs` | `set_relief {strength}`; `set_develop` keeps Relief; snapshots report `relief`, `relief_held` |
| `crates/strehl-cli/src/develop_cmd.rs` | `develop --relief <0..1.25>` (default 0) |
| `examples/relief-exports.rs`, `relief-measure.rs`, `relief-llf.rs`, `relief-diag.rs` | Evidence tools |
| `docs/desktop-control.md` | `set_relief` |

New public interface: `strehl_edit::{RELIEF_RANGE, RELIEF_MAX, RELIEF_REFERENCE, MATTE_LIGHT,
HOLD_TOLERANCE, RELIEF_FORMAT, ReliefFile, ReliefReport, relief_beta, relief_path}` and, hidden,
`relief_gain`, `relief_llf`, `relief_builds`. No environment switch: Relief is off until a photograph
has it, and off runs the old code.

### How it works

1. The samples the finish develops (the master after heals, backdrop, glints and dots) give a log2 norm
   (the placement's: luminance floored at 0.0722 times the largest channel).
2. The matte: pixels whose shown light today (the SDR view's display-linear BT.709 luminance with Relief
   off) is over `MATTE_LIGHT` = 1e-3, the reference's threshold. Outside it the gain is exactly 1.
3. The operator, as `llf.py`: sigma 1 stop, alpha 1, beta = 1 - 0.4 x strength (0.6 at 1.00), sample
   levels every stop, levels to the coarsest (11 on a 9504 x 6336 master), pyramids normalised by the
   matte (the ground filled from the subject), the residual remapped about the matte's median.
4. The gain eases in over the matte's first two stops (smoothstep in log light from 1e-3 to 4e-3)
   instead of starting at once. This is one departure from the reference, below.
5. The hold: one exposure factor on the gain, found by a secant in log space (3 iterations, to 0.1 %),
   so that the mean shown light over the brighter half of the subject (lattice points at or over the
   subject's median today, a lattice of about a million points of the whole photograph) equals today's.
   The second departure, below.
6. The field (4 bytes a pixel) is built once per photograph, recipe and strength and remembered (three
   entries: the Develop overview, the photograph, a spare); concurrent requests wait for one builder; a
   superseded view build is cancelled through the tile worker's flag.

**Departure 1, the eased matte** (MEASURED, panels
`cmp-harl-velvet-x1850-y4620-s130-x3view-today-hardmatte1.00-final1.00-final1.25.png` and the weevil's
edge). The reference's hard matte multiplied a pixel just over 1e-3 by about 3.3 and left its neighbour
just under it alone. On the harlequin a quarter of the subject lies between 1e-3 and 4e-3 (3 % in the
approved crop). The hard matte cut blotches into the black velvet and a lifted 1 to 3 px rim round the
weevil's silhouette: the silhouette's edge band (0 to 4 px inside) rose 1.33 stops against 0.76 inside
(harlequin) and 1.25 against 0.46 (weevil). Eased, the edge band rises with the inside: 0.67 against
0.74, 0.51 against 0.49. The approved crops did not move (harlequin 11.0 codes from the approved picture
either way, scarab 1.8). The eased tone curve stays monotonic (its log-log slope is at most 2.3).

**Departure 2, the hold over the brighter half.** The reference held the mean light of its 400 px crop.
Holding the whole subject's mean left the harlequin's orange 0.20 stops under the approved picture (11.0
codes); the brighter half leaves it 0.16 under (9.2 codes), and the scarab moved from 1.8 to 1.6 codes.
Over the whole subject the mean shown light rises 2.5 to 3.1 % (the darks rise and the brights stay);
over the brighter half it is held to 0.1 % (MEASURED, `report-1.00.json` and `analyse.py`).

**The operator** (VERIFIED, `llfcheck.py`): on two real windows (harlequin 1600 px, scarab 1200 px) the
product's operator equals `llf.py` to 4e-6 stops at most. Its controls in `relief-tests.rs`: beta 1
returns the input to 1e-4 stops; the specification's synthetic step (5 stops, 0.1 stop texture, beta
0.5) keeps the texture at 0.97 or more on both sides, leaves a 3.00 stop step within 0.05, and its
profile 2 to 60 px beside the step spans no more than 0.1 stop; a global gamma 0.5 read by the same
measure gives 0.50 (the control).

## Off is candidate 14, byte for byte (MEASURED)

`same.py`: `relief-exports` built at the base (`git archive f80dbdd37`, the one `RELIEF` line removed,
sha256 `538be522...`) and on this branch with strength 0 (`b3c845db...`), `STREHL_GAIN_MAP=on`, on all
four photographs with the owner's recipes: JPEG, PNG, 16-bit TIFF, SDR AVIF, HDR AVIF, the gain-map AVIF
at full and at Web size, the owner's Web preset (HDR AVIF, 2546 px, sharpening 0.5 / 0.8 / 0.016), the
same as SDR TIFF, the recipe written back, and the Develop view's overview, a 2048 px native region and
the whole photograph at stride 4. **52 of 52 files identical** (`relief/results/same.json`). The code
path is not entered: `field` returns `None` before any work when the strength is 0 and
`staged_for_finish` returns `with_neighbourhood` (test `off_enters_nothing`); the per-sample check in
the view is one untaken branch. The recipe file of a photograph without Relief is byte-identical (test
`the_relief_file_round_trips_and_the_recipe_never_holds_it`).

## The ground (MEASURED)

At full size outside the matte the gain is exactly 1, so the ground cannot change. Counted on the SDR
rendition (8-bit) and the HDR rendition (light in nits), before any codec, on the four photographs, at
1.00 and 1.25:

| Photograph | Full SDR, pixels at code 0: off / 1.00 / 1.25 | Pixels at 0 today lit with Relief | Web-size ground at code 0, SDR: off / on | HDR ground at 0, Web: off / on |
| --- | --- | --- | --- | --- |
| harlequin | 2 662 895 / 2 662 895 / 2 662 895 | 0 / 0 | 146 630 / 146 630 | 0 / 0 (no key) |
| scarab | 41 280 334 / same / same | 0 / 0 | 2 912 976 / 2 912 976 | 2 906 902 / 2 906 902 |
| moth | 5 427 913 / same / same | 0 / 0 | 365 156 / 365 156 | 0 / 0 (no key) |
| weevil | 40 954 190 / same / same | 0 / 0 | 2 818 754 / 2 818 754 | 2 817 269 / 2 817 269 |

At the Web size, "ground" is every pixel farther than the resize kernel and the sharpening can reach (18
full-size pixels) from any subject pixel: not one of them changes, SDR or HDR, at 1.00 or 1.25
(`webground.py`). Nearer the subject, 63 to 276 Web pixels that are code 0 today become 1 to 31 codes:
they are the subject's own darkest edge (an undershoot of today's sharpening, or a dark rim) lifted with
the body, not ground. The HDR rendition at full size has the same counts of pixels at exactly 0 on and
off on three photographs; on the scarab 108 pixels at 0 today are lit with Relief, all inside the
subject: saturated reds of non-positive luminance that the SDR view shows and today's HDR rendition
renders black (`relief-diag`, raw e.g. [0.0105, -0.0085, -0.0162]). That is an HDR defect of today, not
a ground lift; Relief happens to reveal it. The desktop's 100 % view equals the export, 0 codes, over a
2048 px region of the harlequin at 1.00 (`relief/results/view-native-vs-export-relief1.txt`).

## The body's darks and their noise (MEASURED, `deciles.py`, 1.00)

Tenths of the subject by today's shown light; 8-bit grey (luma of the codes) today and with Relief;
change in stops; fine noise (grey less its 1 px Gaussian blur, rms codes):

| Tenth | harlequin | scarab | moth | weevil |
| --- | --- | --- | --- | --- |
| 1 (darkest) | 4 -> 5, +0.15, noise 0.99 -> 2.26 | 4 -> 5, +0.11, 0.67 -> 1.17 | 6 -> 7, +0.36, 0.80 -> 1.46 | 7 -> 10, +0.67, 1.38 -> 2.52 |
| 2 | 7 -> 13, +0.93, 1.57 -> 2.96 | 6 -> 9, +0.55, 0.81 -> 1.39 | 9 -> 14, +0.72, 1.06 -> 1.64 | 16 -> 27, +1.09, 2.03 -> 2.25 |
| 3 | 13 -> 28, +1.46, 2.44 -> 3.27 | 9 -> 16, +0.91, 0.95 -> 1.44 | 13 -> 21, +0.88, 1.47 -> 1.83 | 26 -> 35, +0.69, 2.34 -> 2.45 |
| 4 | 26 -> 38, +0.93 | 12 -> 21, +1.07 | 19 -> 27, +0.73 | 35 -> 43, +0.53 |
| 5 | 41 -> 53, +0.66 | 16 -> 26, +1.00 | 26 -> 32, +0.49 | 45 -> 54, +0.49 |
| 10 (brightest) | 168 -> 161, -0.16 | 145 -> 139, -0.10 | 143 -> 136, -0.09 | 175 -> 167, -0.15 |

So the darkest body tones rise up to about one and a half stops (the harlequin's third tenth, grey 13 to
28), and their fine noise rises by 1.1 to 2.3 times in the two darkest tenths: the lift shows noise that
was hidden. The very darkest tenth moves least, because the gain eases in there. At 1.25 the third tenth
of the harlequin rises 1.76 stops (13 to 31). Where: the black bands and velvet (harlequin, weevil), the
pitted dark field and the cuticle between the ridges (scarab), the dark wing base (moth); the worst
tiles are named above. At the worst tile the fine noise of the darkest tenth rises by 2.2 codes
(harlequin), 0.9 (scarab), 1.6 (moth), 1.5 (weevil).

## Halos and edges (MEASURED, panels at 1.00 and 1.25)

- The silhouette against the black ground: its edge band (subject pixels 0 to 4 px from the outer
  ground; holes in the body are not ground) rises no more than the subject 12 to 30 px inside: harlequin
  0.67 / 0.74 stops, scarab 0.17 / 0.60, moth 0.51 / 0.63, weevil 0.51 / 0.49 (1.25: 0.84 / 0.94 and
  alike). No rim is drawn (`relief-<tag>-full-edge-...`); the weevil's faint fringe setae are lifted
  with the body, as visible as their neighbours.
- Glints: the brightest 0.05 % of the subject lose 0.00 to 0.20 stops at 1.00 (0.26 at 1.25). A ring 2
  to 8 px round them changes about as the cores do (harlequin -0.19 against -0.20 in the core; scarab
  -0.01 against 0.00; moth -0.11 against -0.03; weevil +0.02 against 0.00), while 16 to 32 px away the
  subject rises (+0.26 to +0.60; the harlequin -0.05). The moth's ring is 0.08 stop under its cores: a
  faint darkening round its glints at most. No dark ring is seen in the glint panels
  (`relief-<tag>-full-glint-...`; ARGUED by eye).
- The maximum is 1.25 (beta 0.5), where the research round put the start of a processed look. At 1.25
  the panels above still show no rim and no ring; the darks rise a fifth more than at 1.00. The control
  cannot go further.

## Where it runs, and the preview at fit

The gain multiplies the samples before the per-pixel development in every export (full and reduced,
every format, SDR and HDR, the gain-map file) and in every Develop render: the 100 % view equals the
export (above). Zoomed out, the view's tiles average the gained samples of the full-size field, as they
average any samples. At fit the Develop view shows its 1 600 px overview, which builds its own field
from that reduced picture (its own hold: an exposure factor within 4 % of the full picture's). Against
the export reduced to the same 1 600 px (MEASURED, `analyse.py`, `preview_fit`): the view and the export
already differ today by 1.5 to 6.6 codes on average (the view develops averaged samples); Relief adds a
difference of 0.7 to 2.6 codes on average, p99 7 to 16 codes (1.25: 0.9 to 3.2, p99 8 to 20), largest on
the moth's fine bright scales. The export is the truth; the overview is a stand-in.

## Saved state and the rollback round trip (rule 56)

Relief never enters a recipe, a version payload, a recovery record, the activity file or a preset: older
builds read those strictly. It lives in `<name>.strehl-relief.json` beside `<name>.strehl-edits.json`
(`{"format": 1, "relief": 1.0}`; unknown fields ignored; written only while Relief is on), and beside a
version payload or a recovery record as `<id>.relief`. It is written and removed with the edits under
the dust tool's rule: only a file this session read or wrote is replaced or removed; a file this build
cannot read (damaged, or a later format) is kept byte for byte, Relief stays off and the control says
why; Relief found without its edits file is held and not applied. Tests:
`relief_lives_in_its_own_file_and_undoes_like_a_look_control`,
`an_unread_relief_file_is_kept_and_relief_stays_off`, `relief_without_its_edits_is_held`,
`relief_goes_with_every_copy_of_the_edits` (`edit-relief-tests.rs`).

**The round trip** (MEASURED, `rollback.py`, `relief/results/rollback-report.json`): a scratch copy of
the harlequin's run, each desktop headless with scratch `LOCALAPPDATA`, catalog, output and a dead-end
capture settings file. This branch's desktop (`80e94b7a...`) set Relief 1.00 and exposure 0.10; then
candidate 7 (`0ca9c8cf...`), this branch, candidate 10 (`04b27bf6...`), this branch, candidate 14
(`e55a9250...`), this branch. Each older candidate opened the photograph without a warning, exported a
TIFF, added 0.25 to exposure and saved; its edits file then differed from the one it opened only in that
exposure, and Relief's file was untouched (`f51c81bb...` throughout). Each time this branch reopened it
with Relief 1.00 and the older build's exposure (0.35, 0.60, 0.85). Every export's pixels equal an
offline render of the same edits: the older builds' without Relief, this branch's with Relief 1.00
(`rollback-exports-check.txt`). Every process was shut down through the helper and seen gone.

**When an older build exports**, Relief is absent from the picture, and the file says nothing false:
none of the older builds' exports above mentions Relief, and a TIFF that embeds the recipe holds the
recipe that build developed, without Relief. This build's TIFF with an embedded recipe adds a line
`Strehl Relief: 1.00` when Relief is on, so its recipe is not taken for the whole; off, the description
is unchanged (test `an_embedded_recipe_is_followed_by_relief_when_it_is_on`).

**Treated as the other look controls:** undo and redo (one step per drag or click; test above), reset by
double-click to 0, the Before view (always without Relief), versions, recovery, re-stack and repair
carry, Archive export, the agent's replacement (`set_develop` keeps Relief). **Not as the others:** a
saved look (preset) never carries Relief and applying one keeps the photograph's Relief (the owner:
never in a preset by default); a queued Start that survives a restart reads Relief from the photograph's
file when its run begins (as for the dust dots), but the frozen copy that stands in when neither the
editor nor the files can be read has no Relief (the queue's extras file was not extended). There is no
copy-edits-between-photographs command in the desktop today.

## Cost (rule 51)

- **Off:** nothing runs (above). OWED: the smoothness A/A and before/after cells.
- **On, indicative only, not a timing cell:** the full-size field took 2.1 to 3.1 s in `relief-measure`
  while other lanes worked (11 levels, 11 to 19 sample levels). It is built once per photograph, recipe
  and strength; an edit with Relief on rebuilds it, so the 100 % tiles wait that long after each edit
  while the overview (1 600 px, its own field) follows quickly. Memory: a field is 4 bytes a pixel (241
  MB on a 9504 x 6336 master); three are remembered; the build holds about 1.5 GB more while it runs
  (ARGUED from the buffers; not measured).
- **OWED, on the root's word** (owner away, machine quiet, `C:\strehl-scratch\impl\root\idle.ps1`).
  Export time and peak memory, full-size TIFF and the Web preset, off / on / on / off: `python -I
  C:\strehl-scratch\impl\wt\relief\experiments\frontier-impl-2026-12-10\relief\scripts\timing.py
  C:\strehl-scratch\impl\relief\bin\relief-exports-r2.exe C:\strehl-scratch\impl\relief\timing-1`.
  Develop smoothness, A/A first: `scripts/check-smoothness.py run --exe <exe> --run <harlequin run copy>
  --catalog <its catalog> --route develop --out <new dir>` for candidate 14 twice, then this build
  without and with `result.strehl-relief.json` (1.00) in the run copy, in the order A A B C C B, then
  `check-smoothness.py compare`. The run copy and catalog are made by `relief/scripts/rdesk.py`
  (`make_run`, `make_catalog`).

## The control and its screenshots (VERIFIED by screenshot)

One row in Develop's Light section, under Glints, as Glints is drawn: the square slider with its
hairline track, "Relief", the number, a tick at 0 (the reset) and a second tick at 1.00 (the shown
strength). Beside it, in small grey: "off" and a link "SET 1.00" (one click to the shown strength), "the
look you were shown" at 1.00, "darks lifted, light held" elsewhere, or the held file's words. Its hover
states the trade. No new panel. Offscreen screenshots of this build through the helper, 1680 x 1050, the
harlequin's run copy with and without a Relief file:
[relief/pictures/screens/](relief/pictures/screens/) (`develop-relief-on-1680x1050.png`, the zoomed
view, and the row off and on at 2x). Tests:
`relief_is_off_and_one_click_sets_the_strength_the_owner_was_shown` (the row is drawn, "off", the link
sets 1.00 and the words change, undo restores 0) and the agent's
`set_relief_is_one_undo_step_and_set_develop_keeps_it`.

One existing test changed: `adjust_exposure` in `app-station-develop-actions-tests.rs` pressed the
Exposure slider 150 px right of its label, at the track's end. With the new row the Develop panel
scrolls in that test's 1680 x 1050 frame and its sliders are 6 px narrower, so the press missed and six
tests failed; it now presses at 60 px, inside the track. The real 1680 x 1050 screenshot shows the whole
panel without scrolling.

## Tests and checks (MEASURED; env `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only)

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-edit` | exit 0, 249 passed in 22 targets (7 new); "Compiling strehl-edit". Then an eighth relief test (the embedded Relief line): `--lib relief` exit 0, 8 passed; clippy and fmt again exit 0 |
| `cargo test --locked -p strehl-ui` | exit 0, 1893 passed, 61 ignored (6 new); "Compiling strehl-ui" |
| `cargo test --locked -p strehl-cli --lib` | exit 101: 670 passed, 13 failed, the base line's count (`integration.md`, candidate 14) |
| `cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 ("Checking") |
| `cargo clippy ... -p strehl-cli` | exit 101 on the base line's lints only (`image_out.rs`, `merge_cmd`, experiments); none in `develop_cmd.rs` |
| `cargo fmt -p strehl-edit -p strehl-ui -- --check` | exit 0 |
| `cargo fmt -p strehl-cli -- --check` | exit 1 on the base line's files only (`image_out.rs`, `merge_cmd.rs`, ...); `develop_cmd.rs` clean |
| `cargo build --locked --release -p strehl-ui --bin strehl-ui` | exit 0, `80e94b7a264c6d2b...` (copied to `C:\strehl-scratch\impl\relief\bin\Strehl-relief-r2.exe`) |

## The specification's acceptance lines (finish.md D4)

| Line | Status |
| --- | --- |
| Synthetic step control: profile flat to 0.1 stop | pass (test; the reference reads the same) |
| Planted texture log gain at least 0.85 mid, 0.75 bright and glint at beta 0.6 | not run in the product; the operator equals `llf.py` to 4e-6 stops, on which the research round measured 0.88 / 0.78 / 0.76 (DERIVED) |
| The band beside the silhouette not above the picture's without Relief | pass: unchanged at full size (gain 1); at Web size no ground pixel changes |
| Ground exactly 0 | pass, four photographs, full and Web, SDR and HDR, 1.00 and 1.25 |
| Interactive preview through the cache | partly: the overview follows at once; the 100 % tiles wait for the field (2 to 3 s indicative) after each edit with Relief on; smoothness OWED |

## Not done, risks, questions

- **Timings owed** (above): export time and peak memory, Develop smoothness with its A/A noise.
- **The field is rebuilt after every edit with Relief on** (the matte and the hold read the recipe). If
  the owner drags other sliders with Relief on, the 100 % view lags by the field's build; the overview
  does not. A field keyed only on the photograph (a recipe-free matte) would avoid it, at the cost of
  the ground guarantee by construction.
- **The harlequin's orange is 0.16 stops under the approved picture.** Question for the architect: is
  that close enough to "that look", or should the hold read a higher share of the subject (the brightest
  third, say), which moves the scarab away from its match?
- **Two departures from the reference** (the eased matte, the brighter-half hold) change the picture the
  owner was shown only where it was weakest (rims, velvet) or not at all on the approved crops; both are
  measured above. They are my choices inside the item and are reported for the review.
- **The planted-texture acceptance** was not re-measured on the product's own field.
- **HDR defect found, not mine:** on the scarab 108 saturated red pixels of non-positive luminance are
  black in today's HDR rendition and coloured in the SDR view (`relief-diag`); worth its own item (D1's
  HDR side).
- The overview's own field differs from the export by 0.7 to 2.6 codes on average at fit (above).
- A queued Start across a restart whose photograph's files cannot be read carries no Relief (above).

## Files and scratch

- Scripts: [relief/scripts/](relief/scripts/) (`rdesk.py`, `rollback.py`, `shot.py`, `same.py`,
  `analyse.py`, `deciles.py`, `webground.py`, `refcmp.py`, `owner.py`, `llfcheck.py`, `timing.py`).
- Results: [relief/results/](relief/results/): `same.json`, `rollback-report.json`,
  `rollback-exports-check.txt`, `<tag>.json`, `deciles-*.json`, `webground-*.json`, `refcmp-*.json`,
  `llfcheck-*.json`, `measure-<tag>-report-<strength>.json`.
- Pictures: [relief/pictures/](relief/pictures/) (owner pairs, halo and edge panels, matte comparison,
  screens).
- Scratch `C:\strehl-scratch\impl\relief\` and the base tree in it are deleted at the end except
  `C:\strehl-scratch\impl\relief\bin\` (the desktop and the three example builds, 0.2 GB) and `photos\`
  (scratch copies of the four masters and recipes, 2.9 GB), kept for the review and the owed timings.
  The worktree's `target` is left for the root.
