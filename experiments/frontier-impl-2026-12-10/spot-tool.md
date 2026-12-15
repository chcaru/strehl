# Lane spot-tool: clear a dust dot on the black ground by hand

Brief: `briefs/spot-tool.md` (owner's yes of 2026-12-13). Worktree `C:\strehl-scratch\impl\wt\spot-tool`,
branch `impl/spot-tool`, base `ebebedd52` (main: candidate 7's code plus the brief).

## Design (written before building)

**What a spot is.** A small mask in the photograph's pixels, kept in the develop state. It has two parts:

- `lit`: the dust dot itself. These pixels are written as 0, pure black, and their light is left out of the
  ground key.
- `edge`: the dot's faint rim, the unlit pixels within the key's blur reach of it. Their light is left out
  of the key; their output is whatever the key makes of them without the dot. On bare ground that is black.
  Beside a bristle it is the faint kept ground the key leaves round the bristle, unchanged.

So a pixel outside `lit` changes only through the key, exactly as it would if the dot's light were not
there. No lit pixel of anything else is ever in a mask.

**Where the ground is keyed.** The desktop's develop keys the ground in `strehl-edit`'s neighbourhood stage
(`neighbourhood.rs`, `ground_band`, with the measured key `BackdropKey::Ground` seeded by
`measure_ground_key`). The export (`export.rs`, through `with_neighbourhood`), the export preview
(`export-preview.rs`), the Develop view's tiles (`display-region.rs`) and the overview raster all call
`Neighbourhood::region`. Lane p2-hits found the same (`p2-hits.md` on `impl/p2-hits`, round 3). A spot acts
inside that stage and nowhere else, so preview and export share one code path. Spots act only while the
measured ground key is on; with any other backdrop, or none, they are inert and kept.

**How a click finds the dot** (`find_ground_spot`). The key's own quantity is used, not a second notion of
ground: the master's healed luminance over the pedestal, blurred with the key's kernel (sigma 3/9504 of the
long edge). On a window round the click:

1. The seed is the pixel nearest the click whose blurred light is over the key's threshold, within the
   click's reach (6 screen points, in photograph pixels at the current zoom). None: "nothing lit here:
   already ground".
2. The lit area is the seed's 8-connected set over the threshold. If it grows past the size limit either
   way (48/9504 of the long edge: 48 px on the A7CR's 9504 px master), or reaches the window's cut edge,
   it is the subject or a part of it: "part of the subject (lit beyond 48 px): left as it is". Nothing is
   cleared.
3. Otherwise `lit` is that set, and `edge` the unlit pixels within the blur's reach (9 px at 9504) of it.

Lane p2-hits showed why the key's membership alone cannot find most dots: the key keeps a faint moat round
the subject, and most visible dots are joined to it through that moat (9 of 16 on its three beetles). The
blurred light over the threshold is what the key keeps *from*; the moat is the disc spread of it. Two
separate lit areas stay separate there even when their kept discs touch, so a dot 5 px from a bristle is
still its own area.

**Where it lives in the develop state.** A new field of `DevelopmentRecipe`:

```json
"ground_spots": [
  { "frame": [9504, 6336], "origin": [812, 2991], "lit": [[3, 9, 14], ...], "edge": [[0, 9, 12], ...] }
]
```

`frame` is the master's size when the spot was found; `origin` the mask's top-left pixel; runs are
`[row, first, end)` relative to `origin`; `enabled` (default true) is written only when false. The field
is omitted when the list is empty, so a photograph without spots saves exactly as before. At most 256
spots; each mask at most 1024 px each way (validation bounds only).

**How it reaches each path.**

- Export, full size and reduced, SDR and HDR, every format: the export stages the whole master
  (`with_neighbourhood`) before development, crop and resize. A reduced export resamples pixels that are
  already black.
- The Develop view at 100 % and the detail tiles: `render_display_region` stages the master's rows with
  their halo: the same function, the same pixels.
- The overview raster and any smaller raster: a mask maps onto a raster of another size by proportion; a
  raster pixel that holds any mask pixel, or whose centre falls on one, takes it (lit wins over edge).
- Inside the stage, `ground_blurred` (the key's first half, split out of `ground_key` with its arithmetic
  unchanged) zeroes the light of every mask pixel before the blur, and `ground_band` writes 0 over `lit`
  after the key. Both run only when a spot meets the band; with no spot the stage is the old code.
- Glints after the key leave 0 at 0. Nothing in the master changes.

**Old files and old builds.**

- A photograph file (`result.strehl-edits.json`) without `ground_spots` reads as before and gets an empty
  list. Saved again without spots, it is byte-identical.
- An old build reading a file with `ground_spots`: `DevelopmentRecipe` denies unknown fields, so the old
  build refuses that recipe and falls back to the master's baked recipe, as it already does for every
  finishing field newer than it (`uses_finishing` lists `ground_spots` now). The edits are not lost; the old
  build does not show them. This is the contract the earlier finishing fields (crop, heals, backdrop,
  glints) already follow; it is additive.

**The desktop.** No new panel and no new tool: the Heal tool ("Heal dust and fibres", key J) gains a mode
switch in its control strip, `Heal | Clear to ground`. In Clear to ground:

- The strip says, briefly, where it works and the size limit: "ground only, not the subject · up to 48
  px". Its hover says the rest: a click makes the dot the ground's black, a larger lit area is the subject
  and is left, Heal is for dust on the subject, a second click restores. Then the count, a "Restore all"
  link and what the last click did ("cleared 135 px", "restored", "nothing lit here", "part of the subject
  (over 48 px): left as it is", "needs the measured ground key"). The first wording was longer and ran
  under the view controls (screenshot of the first build); it was cut before the final build.
- On the photograph: a crosshair; every cleared dot ruled in a thin square (white, 70 %); the one under the
  pointer in accent, because a click there restores it.
- A click clears the dot under the pointer, restores a cleared one, or says why it did nothing. Each change
  is one undo step (the editor's journal, `replace`).
- The Layers tab gets a "Ground spots" row: "N dust dots cleared to black", with its eye (hide all) and
  Remove (restore all).

The search reads a window of the master round the click (about 120 px across at 100 %, about 230 px with
the photograph fitted, where 6 screen points reach about 50 master pixels), on the UI thread as
`SampleNeutral` does. ARGUED, not timed: well under a frame. Nothing runs per frame but the squares.

**Agent control.** `clear_ground_spot {at, reach_px?}` and `restore_ground_spots {}`, the same code as the
click. A launch flag `--clear-to-ground` opens Develop with the tool out (offscreen screenshots), and the
helper's `screenshot` forwards it and `--photo-scale`.

## What was built

Commit `823432a7d` (code, tests, docs) on `impl/spot-tool`; this record and its files in the next commit.

| File | What |
| --- | --- |
| `crates/strehl-edit/src/ground-spots.rs` | `GroundSpot` (the saved mask), `find_ground_spot` (the click), `PreparedSpots` (a mask on any raster), `ground_spot_limit_px`, `DevelopmentRecipe::ground_spot_at` and `ground_key_on` |
| `crates/strehl-edit/src/neighbourhood.rs` | `ground_key` split into `ground_blurred` (unchanged arithmetic) and the disc maximum; spots zero the key's light and write 0 over `lit`, only where a spot meets the band |
| `crates/strehl-edit/src/recipe.rs` | `ground_spots` field (omitted when empty), validation, `uses_finishing`, `without_neighbourhood` |
| `crates/strehl-ui/src/develop-station.rs`, `edit-workspace.rs`, `develop-layers.rs`, `app-develop.rs` | Heal tool `Heal | Clear to ground`, strip words, squares on the photograph, the click, Restore all, the Layers row, `spot_status` |
| `crates/strehl-ui/src/agent-interface.rs`, `app-agent.rs`, `agent-mcp.rs` | `clear_ground_spot`, `restore_ground_spots` |
| `crates/strehl-ui/src/main.rs`, `app.rs` | launch flag `--clear-to-ground` |
| `scripts/strehl-control.py` | `launch --open-run`; `screenshot --photo-scale`, `--clear-to-ground` |
| `scripts/check-smoothness.py` | `run --clear-to-ground` |
| `crates/strehl-edit/examples/spot-export.rs` | every export format of one master, for byte comparisons between builds (only old interfaces, so it builds at the base too) |
| `docs/desktop-control.md`, `crates/strehl-ui/README.md` | the new operations and flags; the tool in the owner's words |

New public interface for later lanes: `strehl_edit::{GroundSpot, SpotFinding, find_ground_spot,
ground_spot_limit_px, GROUND_SPOT_LIMIT_FRACTION, MAX_GROUND_SPOTS}`; `DevelopmentRecipe::ground_spots`,
`ground_spot_at`, `ground_key_on`. No environment switch: the tool does nothing until used, and a photograph
without spots runs the old code (proved below).

## Builds and checks

All with `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug, `--locked`, never `-q`.

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-edit` (every target) | exit 0; lib 115 passed (6 new), every integration test passed, export-freeze included; "Compiling strehl-edit" |
| `cargo test --locked -p strehl-ui` (on the committed code) | exit 0; 1831 passed, 58 ignored (2 new); "Compiling strehl-ui" |
| `cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 (two test lints fixed first) |
| `cargo fmt -p strehl-edit -p strehl-ui -- --check` | exit 0 |
| `cargo build --locked --release -p strehl-ui --bin strehl-ui` | exit 0; base `9c772faa648fbebf` (at `ebebedd52`), final `2e5c8deacc70d161` (the committed code) |
| `spot-export` example, release | base `8eb7680ab32654fd` (built from `git archive ebebedd52` with the example file copied in), this branch `83e73bb63e93cec1` |

## Off: a photograph without spots exports byte-identically (MEASURED)

`same.py` (in `spot-tool/`): on three owner masters, copied to scratch, each with its own sidecar and the
ground key seeded as the desktop seeds it on opening, both builds of `spot-export` wrote JPEG, PNG, 16-bit
TIFF, SDR AVIF, HDR AVIF (Rec.2020) and a TIFF reduced to 2400 px, plus the recipe they used. Masters: `a`
(the s650 stack, render `strehl-1796517716087-30520-0`), `b` (s2293, `-41072-0`), `c` (stack `-23913`,
`-97020-0`). All 21 files equal by SHA-256, base and this branch (`spot-tool/same.json`), the recipe files
included, so the serializer writes a recipe without spots as before. The export path is the library the
desktop's export calls.

## Tests that can fail (VERIFIED, `ground-spots-tests.rs`, `develop-station-tests.rs`)

A synthetic frame at a quarter of the A7CR master's long edge (2376 px: blur sigma 0.75, disc 2, limit 12):
a subject disc, a bristle one pixel wide from its edge, a dust dot 8 px past the bristle's tip, a lone dot,
squares inside and just over the limit, a detached dim leg segment.

| Acceptance line | Test | Result |
| --- | --- | --- |
| A spot clears exactly its island and nothing joined to the subject | noise-free ground: the cleared picture equals the picture made without the dot, every pixel outside `lit`; `lit` is black and is black without the dot too; no bristle or subject pixel in the mask. Control: the dot shows before and the pictures differ | pass |
| The same on a noisy ground | every pixel the key kept, more than 12 px from the dot (over 10 000, subject and bristle), is unchanged; the lone dot's 42 px square is pure black after and was not before | pass |
| The size limit | the 6 px square is cleared (its mask within the limit plus the rim); the 16 px square is refused | pass |
| A click on the subject | the subject, the bristle and the detached leg segment: "part of the subject"; bare ground: "nothing lit here"; key off or absent: refused | pass |
| Remove one, clear all | removing one restores its pixels and keeps the other cleared; an empty list equals the recipe without spots; a hidden spot or another key does nothing | pass |
| Undo and redo | the editor: two clears, a restore by clicking again, undo, redo, Restore all and its undo, each one step; refused clicks change nothing | pass |
| Preview and export agree | the full-resolution display region and the PNG export give the same 8-bit pixels round both dots, black at the dot; a band starting inside the dot equals a larger pass | pass |
| A reduced export clears the same place | a 4x coarser display region, a 4x smaller preview raster and a 4x reduced export are black where the lone dot was; each control shows it before | pass |
| Masks on other rasters | half size, double size, far away, disabled | pass |
| The canvas | in Clear to ground a click raises the intent with its reach (6 points at half size = 12 px); one ruled square per cleared dot | pass |
| Saved state | round trip through JSON; an empty list is not written; malformed runs and a mask outside its frame are refused | pass |

## On a real photograph (MEASURED)

`islands.py` found the islands that show on an 8-bit display in master `a`'s export without spots: 4025
besides the subject, almost all a few faint pixels inside the subject's box. The 70 brightest were sent as
clicks to a headless desktop of this branch (`desk.py`: scratch `LOCALAPPDATA`, catalog, output and a
dead-end `--capture-settings`; the owner's settings untouched; the instance shut down and its process gone).
Results (`spot-tool/clicks-a.json`): 19 cleared, 49 refused as part of the subject, 2 restored (a later
candidate fell within the click's reach of a dot already cleared). 17 spots were kept
(`spot-tool/ground-spots-a.json`), 1973 lit pixels in all, 13 to 295 px each.

`check-after.py`, base export against the export with the 17 spots (`spot-tool/check-after17.txt`):

- Full TIFF: 4194 pixels changed, none farther than the key's reach (17 px) from a mask; every lit pixel 0.
- The brightest 8-bit code in each dot's box, before and after: full TIFF 71 to 2 before, 0 after in 16 of
  17 boxes (1 in one box that holds a pixel of kept ground beside the subject); PNG and JPEG all 0 after;
  the 2400 px TIFF all 0 but two boxes (2 and 1: neighbours blend at that size); SDR AVIF all 0 but one (1).
- HDR AVIF: 80 to 18 before, 0 to 11 after: the lossy codec spreads nearby ground light into the box, and
  the HDR curve lifts small values. The dots are gone; the remaining codes are the codec's (UNVERIFIED that
  the base export holds the same residue there).

Crops (left before, right after; the default export's 16-bit codes reduced to 8 bits, same transform both
sides; native pixels, origins in export pixels): `crops/spot-tool-2272-2831-native.png` (origin 2122,
2681, 300 px: a faint dot between two hairs; the dot goes, the hairs stay) and its `-x4.png` (origin 2235,
2794, 75 px); `crops/spot-tool-2376-3004-native.png` (origin 2226, 2854) and `-x4.png` (origin 2339,
2967): a code-34 dot with a faint tail about 10 px long; both went, because the tail is lit and joined to
the dot within the limit. Whether that tail was dust or a seta is for the owner to judge.

Screenshots, this branch's final build, offscreen through the helper (`--clear-to-ground --photo-scale 3`,
1440 x 940): `crops/spot-tool-screen-before.png` (the tool out, three faint dots by the bristles) and
`crops/spot-tool-screen-after.png` (the same view with the 17 spots: three squares ruled where the dots
were, black inside; strip "ground only, not the subject · up to 48 px · 17 cleared · RESTORE ALL"). The
first build's longer wording ran under the view controls; it was cut.

## Smoothness (MEASURED, offscreen, `frames.py`)

`check-smoothness.py run` on master `a`, Develop, a zoom phase (24 notches in, 8 out) and a pan phase (240
moves), offscreen at 1680 x 1050, under the GPU lock. Arms in order then reversed: B0 base build; M0 this
build, no spots; M0t the tool out; M8t 8 spots, tool out; M50t 50 spots, tool out (the 17 real spots plus
33 copies placed on bare ground, for timing only). Host CPU load (Win32_Processor average) 0 to 17 % at
the start and end of each run; the owner was using the PC, so these are not idle-PC timings. Frame time (begin to GPU done), ms, the two runs of each
arm:

| Arm | zoom p50 | zoom p95 | pan p50 | pan p95 | over 16.7 ms |
| --- | --- | --- | --- | --- | --- |
| B0 | 0.87, 0.73 | 1.56, 1.48 | 0.79, 0.68 | 0.98, 0.92 | 0 |
| M0 | 0.82, 0.75 | 1.17, 1.85 | 0.75, 0.75 | 1.20, 1.02 | 0 |
| M0t | 0.73, 0.75 | 1.01, 1.02 | 0.85, 0.70 | 1.07, 0.93 | 0 |
| M8t | 0.78, 0.73 | 0.98, 0.97 | 0.87, 0.71 | 1.14, 0.96 | 0 |
| M50t | 0.82, 0.95 | 1.04, 1.17 | 0.83, 0.85 | 1.05, 1.08 | 0 |

`check-smoothness.py compare`: B0 against M50t, both pairs, PASS; M0t against M8t PASS; B0 against B0 PASS;
B0 (run 9) against M0 (run 8) PASS; B0 (run 0) against M0 (run 1) FAIL on the zoom phase's input latency
p95 alone, 17.49 to 20.60 ms against a limit of 20.24. M0 has no spots and runs the base code path; its
mirror pair passes, and the gate's tolerance is not calibrated with A/A runs here. I read it as noise in a
32-event phase. The spots and their squares cost nothing measurable.

## Acceptance

| Line (brief) | Status |
| --- | --- |
| Design written before building | done (above) |
| Click clears a dot to pure black, preview and every export, full and reduced, SDR and HDR | pass (tests; real exports above; HDR AVIF keeps codec residue at 0 to 11) |
| Kept in the develop state, undone with it, removable one by one and all at once; master untouched | pass |
| Says it does not repair dust on the subject | pass (strip and hover) |
| Cannot eat the subject: stated size, stops at the subject, a click on the subject does nothing and says so | pass (tests; 49 of 70 real candidates refused) |
| Looks like the desktop, no new panel | pass (a mode of Heal, ruled squares, strip words); owner to judge |
| No spots: byte-identical exports, three masters, each format | pass (21 of 21 files) |
| Exercised in the real desktop from my own build through the helper, screenshots | pass (headless clicks; offscreen screenshots) |
| Frame times before and after with 0, 8 and 50 spots | measured; no change beyond noise |
| Crop pairs of a dot beside a bristle | done (two pairs, native and x4) |
| GPU fold / CPU fold | not run: nothing here reaches the engine |

## Not done, risks

- A click within the reach (6 screen points) of a cleared dot restores it instead of clearing a dot next
  to it. On the fitted view that reach is about 50 master pixels; two of 70 scripted clicks hit this.
  Zoomed in it is a few pixels.
- The clear takes everything lit and joined to the dot within 48 px: a faint fibre or seta touching a dot
  goes with it (crop `2376-3004`). Undo or a second click brings it back.
- An old build reading a photograph with spots refuses its recipe and falls back to the baked recipe, as it
  does for every newer finishing field. Not exercised with an old build.
- The engine's `result.tiff` is not changed by spots (it has its own key); only Develop's exports are.
- The click's cost on the UI thread is argued, not timed.
- Not exercised in a native window with a real pointer (offscreen and headless only, by the contract).

## For the owner to decide

- Where it sits: a mode of the Heal tool (my choice), or its own tool on the strip.
- The size limit: 48 px on a 9504 px master. Larger would reach detached scale clusters; smaller would
  refuse the bigger dots (the largest real one cleared here was 26 px tall).
- The wording: "ground only, not the subject · up to 48 px".
- A click near a cleared dot: restore it (now), or only an exact hit restores and near clicks clear.

## Round 2, 2026-12-13 evening: the review's two changes

The review (`impl/review-spot` 26ac15e9c, `reviews/spot-tool.md`) accepted the lane and asked for two changes.

**1. Rollback safety.** Mechanism of the failure (VERIFIED in code, `edit-workspace.rs` loader):
`DevelopmentRecipe` is `#[serde(deny_unknown_fields)]`, so an older build's `serde_json::from_slice` refuses
a recipe file that holds `ground_spots`; the loader then says "The saved edit recipe could not be read" and
opens the master's baked recipe instead, and its next save writes that over the file. The same trap waits
for any later field added to a photograph's edits: `DevelopmentRecipe` and every struct inside it (`Adjustments`,
`Crop`, `Heal`, `Backdrop`, `ScaleBar`, `RegionAdjustment`, `HdrSettings`, ...) deny unknown fields, and so do
a saved version's payload (`SavedVersion`) and a recovery record (`Record`). The loader's strictness is not
changed here.

What changed (commit `ed7d4f96f`):

- `ground_spots` stays in the recipe in memory but is `skip_serializing`: no recipe file, version, recovery
  record, queued stack, agent snapshot or engine recipe ever holds it. It is still read, so a recipe saved by
  this lane's first head (`9958fb582`, dots inline) opens with its dots and moves them on the next save.
- The dots live in their own file, `<name>.strehl-ground-spots.json` beside `<name>.strehl-edits.json`
  (`GroundSpotsFile {format: 1, ground_spots}`, `ground_spots_path`). It ignores unknown fields, so a later
  field cannot make an older build refuse it. Beside a version payload or a recovery record the file is
  `<id>.ground-spots` (no `.json`, so a folder scanned for `*.json` records never meets it).
- Same life as the edits: written with every save (dots first, then the edits), removed when there are no
  dots, read when the photograph opens (a damaged file is a warning, the edits still open); written beside a
  saved version and read when it is restored; beside a recovery record and removed with it; copied with the
  edits into a re-stacked run and a repair carry; written beside an Archive export's recipe. Run folders are
  deleted whole, so the file goes with them. Not carried: a queued re-stack that survives a restart (the
  activity file stores the recipe without the dots).
- `SetDevelop` keeps the current dots (the wire recipe never carries them); snapshots count them
  (`ground_spots`).

Shown with the packaged candidate 7 (`C:\strehl-scratch\impl\integration\c7\package\Strehl.exe`, sha256
`0ca9c8cfa6ce96c4`, copied to scratch; scratch `LOCALAPPDATA`, catalog, output and capture settings; master
`a` copied), `spot-tool/oldbuild.py`, `rollback-report.json`, `rollback-check.txt` (MEASURED):

| Step | Result |
| --- | --- |
| This branch (`2408380ccdf4674c`): a crop, then the 17 dots | 17 cleared; edits `d10527c5bff24ca9`, dots file `89a4ac847bfd0f4f` |
| The edits file against candidate 7's writer | the base `spot-export` reads it and writes it back byte-identical |
| Candidate 7 opens it | its snapshot holds the crop and the ground key (the edits loaded); its export (TIFF, cropped 8554 x 5702) equals, pixel for pixel, the base library's export of the same edits without dots; all 14 dots inside the crop visible (codes 2 to 34) |
| Candidate 7 edits (exposure +0.25) and saves | the edits file differs from before only in `global.exposure` (0.0 to 0.25); the dots file unchanged (`89a4ac847bfd0f4f`) |
| This branch opens it again | 17 dots; exposure 0.25 and the crop kept; its export has all 14 dots at code 0, on the same master pixels |

Photographs saved with dots by `9958fb582`: only this lane's scratch libraries held any, and they were
deleted after round 1; the owner's library was never written. No migration is needed; the new build would
read such a file and move the dots to their own file on its next save.

**2. The test gap.** `a_dot_the_key_still_keeps_is_written_black`: a spot over pixels the key keeps whatever
their own light (inside the subject's disc). Control (VERIFIED): with the write of 0 over `lit` removed, this
test fails and the other six pass; restored, all seven pass.

Checks at `ed7d4f96f`: `cargo test --locked -p strehl-edit` exit 0 (lib 116 passed, every target passed;
"Compiling strehl-edit"); `cargo test --locked -p strehl-ui` exit 0 (1832 passed, 58 ignored; one new test of
the dots' file: written beside, the edits file byte-equal to one without dots, an older build's rewrite of
the edits keeps them, removed when empty, a copy never replaces, a damaged file is an error); clippy with
`-D warnings` on both crates exit 0; `cargo fmt --check` exit 0. Release builds: desktop `2408380ccdf4674c`,
`spot-export` `b2d96c14553ebdb6`, base `spot-export` `dc674ca6ba5cac54` (from `git archive ebebedd52`).

No-dot byte identity again (`same-r2.json`): masters `a`, `b`, `c`, base against this head, JPEG, PNG,
TIFF, SDR AVIF, HDR AVIF, reduced TIFF and the recipe written back: 21 of 21 files identical.

## Round 3, 2026-12-13 night: an unread dots file is kept

The re-read (`impl/review-spot` 097794a85) found the same trap one step along: a dots file this build cannot
read (damaged, or a later build's format) gave a warning, and the next edit deleted it.

- Failing tests first (VERIFIED, both failed before the change and pass after):
  `an_unread_ground_spots_file_is_never_deleted_or_replaced` (a damaged file and a format-2 file: an edit
  without dots saves the edits and leaves the file byte for byte; dots are never written over it, the save is
  refused) and `with_an_unread_dots_file_a_click_clears_nothing_and_says_why`.
- Now: `save_ground_spots` checks an existing file first; if it cannot be read it is never removed or
  replaced. The photograph opens with its other edits and no dots, with the warning "The cleared dust dots
  could not be read (a damaged file, or one from a newer build). The photograph opens with its other edits
  and without the dots; their file is kept as it was, and no dot can be cleared here until a build that
  reads it opens it." In that state a click with Clear to ground, or Restore all, changes nothing and the
  strip says "this photograph's dots file could not be read and is kept as it was: clearing is off".
- Checks: `cargo test --locked -p strehl-ui` exit 0 (1834 passed, 58 ignored); clippy `-D warnings` exit 0;
  `cargo fmt --check` exit 0 (strehl-edit untouched this round). No-dot byte identity on master `a`, base
  against this head: JPEG, PNG, TIFF, SDR AVIF, HDR AVIF, reduced TIFF and the recipe, 7 of 7 identical.

Open (not small, so left): a queued re-stack that survives a restart does not carry the dots. The activity
file's queued request is `deny_unknown_fields`, so the dots cannot go into it without the same trap for
older builds; a file of their own keyed by queue item would need care because an older build can reuse
queue ids. About 40 to 60 lines with the id question settled.

## Round 4, 2026-12-14: the review's three open defects

Base: main `58123f626` (candidate 10's code and the review's record). Code `a65afe25f`. Tests were written first
against main's interfaces; on main all three failed (`spot-tool/r4-tests-on-main.txt`, VERIFIED), and all
three pass with the fix.

**1. A queued re-stack across a restart.** The test (`activity-queue-tests.rs`,
`a_queued_requests_dust_dots_survive_a_restart`) saves a queue whose second request carries a dot and loads
it: on main the dot was gone. The activity file's queued request is `deny_unknown_fields`, so the dots cannot
go into it (an older build would refuse the file). They now go into `activities.ground-spots` beside it,
each entry matched by queue id and the SHA-256 of the stored request, so an id an older build reuses for a
different request never takes them. A queue without dots writes no such file. Found while fixing it
(VERIFIED in code): no queued stack carries a recipe today. `queue_stack` builds its request with
`recipe: None`, so a stack run from the queue gets neither the photograph's edits nor its dots, with or
without a restart. The persistence now keeps dots for any queued request that carries a recipe; giving
queued stacks the photograph's edits is a separate question for the architect.

**2. Dots whose edits file was deleted by hand.** Decision: the dots are the owner's work, so they are never
deleted, and they belong to the edits they were made with, so they are not applied to the baked recipe.
When the edits file is missing or unreadable and a dots file exists, the photograph opens without dots, the
warning says "Cleared dust dots were found beside this photograph without its edits file (removed, or
unreadable). They are kept on disk as they are and not applied, and no dot can be cleared here; put the
edits file back to use them.", and a click says "this photograph's dots have no edits file: they are kept
and not applied, so clearing is off". Saves leave the file alone. The test
(`dots_whose_edits_file_was_deleted_are_kept_and_not_applied`, through a real opening of a saved master)
failed on main (the dots were applied). Limit: once the owner saves new edits beside them, the next opening
finds edits and dots together and applies the dots again (same master pixels); the warning in the session
that made the new edits said they were there. Whether that is right is for the owner.

**3. A save never deletes a dots file it did not read.** Each edits file now has a basis kept for the
session: absent, read (the SHA-256 of the bytes read or last written), held (unreadable or orphaned at
opening) or unknown. Before a save removes or writes the dots file it reads the file on disk: it touches it
only when the file is the one the basis knows (or already holds what would be written); otherwise it keeps
it, and refuses to write dots over it. The test (`a_dots_file_unread_at_opening_is_not_deleted_when_it_becomes_readable`:
opened unreadable, made readable by another writer, then an edit saved) failed on main (the file was
deleted) and passes. The earlier round-2 and round-3 tests keep passing.

Checks at `a65afe25f`: `cargo test --locked -p strehl-ui` exit 0 (1843 passed, 58 ignored; "Compiling
strehl-ui"); clippy `-D warnings` exit 0 ("Checking strehl-ui"); `cargo fmt --check` exit 0. `strehl-edit`
untouched. Release desktop `023cb1b8a6d19fc7`; `spot-export` `e6c95a566612beb0`, base `cd83cc71ad070bb2`
(from `git archive ebebedd52`).

No dots, master `a`, base against this head (`spot-tool/same-r4.txt`): JPEG, PNG, TIFF, SDR and HDR AVIF,
reduced TIFF and the recipe written back: 7 of 7 identical (MEASURED).

Rollback round trip with the packaged candidate 7 (`0ca9c8cfa6ce96c4`), rerun with `oldbuild.py` on a
scratch copy, scratch settings and library (`spot-tool/rollback-report-r4.json`, `rollback-check-r4.txt`,
MEASURED): this head cleared the 17 dots and a crop (edits `d10527c5bff24ca9`, dots `89a4ac847bfd0f4f`, the
same bytes as round 2); candidate 7 opened it with the crop and the key, exported all 14 dots inside the
crop visible, saved an exposure edit (edits `a805526253932889`, dots unchanged); this head reopened it with
17 dots and exposure 0.25, and its export has all 14 at code 0. Every instance was shut down and its process
seen gone.

## Round 5, 2026-12-14: a queued Start carries the photograph's edits

Code `e6ea31e6f` on main `58123f626` plus round 4. Tests written first; on the previous head all five
failed (`spot-tool/r5-tests-on-previous-head.txt`, VERIFIED) and all pass now.

**What the idle Start does** (VERIFIED in code, `app.rs` `start_render`): it renders with the editor's
current recipe, unsaved edits and dots included, when the editor holds the stack's result
(`editor.path == result`, no session), read at the press, which is the moment its run begins. It then
resets the editor (`launch_render`), which saves those edits. A Start pressed while a stack renders went to
`queue_while_running`, then `queue_stack`, which built the request with `recipe: None`.

**What a queued Start does now.** One route: `start_edits()` is the idle Start's rule, used by both. At the
press a queued Start keeps the photograph that rule names (and a copy of its edits); when its run begins
(`launch_queued`) it reads that photograph's edits again: the editor's when it still holds the photograph
(as the idle Start does), else the edits and dots saved beside it (the running stack's end usually opens
another photograph, and opening saves the previous one first). The frozen copy stands in only when neither
can be read. Without an open photograph both Starts carry nothing, as before. `queue_stack` from the library
and the agent keep `recipe: None`.

**Across a restart.** The photograph's path and the request's dots go to the queue's extras file
(`activities.ground-spots`, matched by queue id and request hash); the activity file stores the frozen recipe
without dots, which older builds already read. Test: a queued Start saved, the queue loaded back paused, the
editor empty, the photograph's edits and dots on disk with one more edit made after the queueing: the run
carries exactly those (`a_queued_start_across_a_restart_keeps_the_photographs_edits_and_dots`).

Tests: `a_queued_start_carries_the_edits_an_idle_start_carries_read_when_it_begins` (crop, heal, look and a
dot; the render request of the idle Start and of the queued one compared; an edit made while it waits
included; no open photograph carries nothing in both), the restart test above,
`a_queue_save_without_dots_keeps_a_queue_dots_file_it_did_not_read`,
`dots_made_on_a_picture_of_another_size_are_kept_and_not_applied`,
`a_successful_save_clears_the_error_a_refused_one_left`.

**The review's three additions.** Dots whose recorded size differs from the photograph's are held exactly as
orphan dots are (kept, not applied, warning, clearing off). The queue's extras file follows the rule built for
the dots file: written, replaced or removed only when it holds what this session read or wrote. A successful
save clears a "Saving edits" error line.

**Rule 56, the queue** (MEASURED, `spot-tool/queue-old.py`, `queue-c7-r5.txt`, `queue-c10-r5.txt`): a
scratch library written by this build's ignored test `demo_write_a_library_with_a_queued_start` (two queued
Starts, the first with a crop, a heal, a look and a dot; scratch `LOCALAPPDATA`, capture settings, catalog and
output). Candidates 7 (`0ca9c8cfa6ce96c4`) and 10 (`04b27bf65330294e`) each opened it headless, listed the
queue (1 waiting shown, paused), moved the plain Start first (`move_queued_stack`, so they rewrote the
activity file) and shut down. The extras file was unchanged in both. This build then read each library
(`demo_check_the_queued_start`): both Starts, in the new order, and the first still names its photograph and
carries its crop, heal, look and dot.

**Rule 56, the photograph** (`rollback-report-r5-c7.json`, `-c10.json`): the round trip of round 2, rerun with
this head's desktop (`f6bb5224f6252237`): candidate 7 and candidate 10 each opened the edited photograph,
saved an exposure edit and left the dots file as it was; this head reopened it with 17 dots and the edit.
Candidate 7 showed the dots (it predates them); candidate 10 already clears them (it reads the dots file).

Checks at `e6ea31e6f`: `cargo test --locked -p strehl-ui` exit 0 (1848 passed, 60 ignored, two of them the
demonstration helpers); clippy `-D warnings` exit 0; `cargo fmt --check` exit 0. No dots, master `a`, base
against this head: 7 of 7 files identical (`same-r5.txt`).

Open (not this round): a same-named image that replaces a photograph is not caught (the frame check catches
only another size); the edits have the same gap; it needs its own design.

## Round 6, 2026-12-14: the engine gets the recipe only for a repair

Code `af4171ded` (plus the test changes of the record commit). Tests written first; on the previous head
the four new ones failed (`spot-tool/r6-tests-on-previous-head.txt`, VERIFIED) and pass now.

**The engine's side** (VERIFIED in code). `--region-recipe` is read by `merge_cmd/region-repair.rs`
`Repairs::load`; `Repairs::regions` keeps only enabled regions with a `source_range`, and `applied_recipe`
(what the master records) is `None` without one. Nothing else at stack time reads the recipe: crop, heals,
look, ground key and dots are applied when the photograph is developed, from the edits saved beside it. But
the argument's presence alone is what `merge_cmd/colour-carry.rs` `activate_if_requested` and
`merge_cmd/optical-restore.rs` `activate_if_requested` test ("region repair is on"), so on a pixel-shift
stack any recipe turned colour carry off, and the restoration with it (it needs the carry). The desktop's
own comment in `jobs.rs` said a development-only recipe was not sent; the code sent every recipe.

**The fix.** `jobs.rs` `render_command` sends `--region-recipe` only when the recipe has an enabled
source-range region (`has_source_repairs`). The recipe is still written beside the new run
(`region-recipe.json`, `result.strehl-edits.json`, the dots file), so the new photograph opens with the
owner's edits. On by default. Off value: `STREHL_REGION_RECIPE=always` restores the old sending; declared in
`scripts/check-defaults.py` (kind quality, verified code). Two older tests asserted the old sending
(`editing_master_and_recipe_are_explicit_arguments_in_the_reserved_run`,
`temporal_energy_keeps_photo_edits_without_entering_the_inert_repair_consumer`); they now assert the new one.

Tests: `the_engine_gets_the_recipe_only_for_a_source_range_repair` (crop, heal, look, ground key and a dot:
the engine arguments equal those with no recipe; a disabled repair region the same; an enabled one sends it;
`always` sends any) and `idle_and_queued_starts_with_edits_send_the_engine_what_a_start_without_a_photograph_sends`
(through the app: an idle Start and a queued Start with the edited photograph open produce engine arguments
equal to a Start with no photograph open at the same settings, while their requests carry the edits).

**The real thing** (MEASURED, `spot-tool/restack.py`, `restack-r6.json`, `restack-r6-always.json`): a headless
desktop of this head (`08052feb9737e629`), scratch `LOCALAPPDATA` (so the engine
cache too), catalog, output and capture settings, on the kept four-shot capture
`C:\strehl-scratch\frontier\caps\stack-1796900092655-8919` (31 planes), read only (listing hash
`b075ceef0e68e0c3` before and after), under the GPU lock. Start with no photograph open, then with its
photograph open and a look (contrast, vibrance) and a crop set, Start again:

| Session | Run | `--region-recipe` | Colour carry | Optical restore | `result.tiff` |
| --- | --- | --- | --- | --- | --- |
| default | no photograph | no | ON | ON by default, NOT APPLIED (1 usable tile of 8) | `94ba09ac6ffaf52a` |
| default | photograph open, edited | no (file written beside) | ON | ON by default, NOT APPLIED (member-1 plan reused) | `94ba09ac6ffaf52a` |
| `STREHL_REGION_RECIPE=always` | no photograph | no | ON | as above | `94ba09ac6ffaf52a` |
| `STREHL_REGION_RECIPE=always` | photograph open, edited | yes | off: "region repair is on" | off: "colour carry is off" | `96719fd4032dc53e` |

So an idle Start from Develop now renders the first stack's bytes; the old sending does not. A queued Start
could not be pressed through the control helper (`start_stack` is refused while a render runs, as
documented). Its request is the same as the idle one in its engine arguments (the app test above). An
in-process attempt to render it for real (an ignored test driving the app with the engine) hung waiting for
the photograph to load outside the Develop station's paint loop; I stopped it after 40 minutes, released the
GPU lock it held, and removed the test. Not measured for real: the queued Start.

**The activity file holds no recipe** (item 6, settled). An older build reads `activities.json` strictly;
a recipe field it does not know would make it refuse the whole file, and its next save would replace the
queue and the history. The recipe now lives only in the extras file (`activities.ground-spots`), as raw
JSON, so a recipe this build cannot read costs only itself (the run then reads the photograph's edits when it
begins). Test: `the_activity_file_holds_no_recipe_and_the_extras_file_tolerates_one_it_cannot_read`.

Rule 56 (MEASURED, `queue-old.py`, `queue-c7-r6.txt`, `queue-c10-r6.txt`): a scratch library written by this
head's demonstration test (one history entry, two queued Starts, the first with its photograph, a crop, a
heal, a look and a dot), the extras recipe then given a field no build knows (`later_field`). Candidates 7
(`0ca9c8cfa6ce96c4`) and 10 (`04b27bf65330294e`) each opened it, listed both queued Starts (paused), moved the
second first and saved: `activities.json` rewritten (order 2, 1; history 1 entry kept), the extras file
byte-identical. This head then read each: history 1, order [2, 1], the first Start still names its
photograph, and its unreadable recipe is left out (the run reads the photograph's edits).

**Discard held dots.** Held dots that could be read (orphans, another size) get a notice in Develop beside
the warnings, "N held dust dots are not applied here · Discard these dots"; a press asks once ("Discard N
held dust dots? Their file is moved aside under a dated name in the same folder; it is not deleted.", Move
aside / Keep), then renames the file to `<name>.strehl-ground-spots.discarded-<date-time>.json` and clearing
works again. Unread dots (count unknown) are not offered. Test:
`held_dots_are_moved_aside_under_a_dated_name_never_deleted`. Not exercised by screenshot.

Checks at the record commit: `cargo test --locked -p strehl-ui` exit 0 (1852 passed, 60 ignored);
clippy `-D warnings` exit 0 ("Checking strehl-ui"); `cargo fmt --check` exit 0. `strehl-edit` untouched
(no export path changed this round; the no-photograph render is the same bytes in both sessions above).
`scripts/check-defaults.py` lists `STREHL_REGION_RECIPE` as declared; the script still exits 1 for the 31
undeclared switches it already listed before this lane.

Open:
- A real source-range repair still turns colour carry and the restoration off: the engine says
  "region repair is on" (`colour-carry.rs`) and then "colour carry is off (single-shot colour cannot show
  the lens's cutoff)" (`optical-restore.rs`); the restoration needs the carry's full colour, and the carry
  is refused with the repair. Left alone, as asked.
- The queued Start's real render (above).
- A same-named, same-sized image that replaces a photograph is not caught; the edits have the same gap.
