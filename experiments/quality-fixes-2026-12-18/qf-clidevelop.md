# qf-clidevelop: the command line makes the desktop's finished files (Q53), and two stage zeros

Lane `impl/qf-clidevelop`, based on main of 2026-12-20; ledger row
`quality-fixes-qf-clidevelop-2026-12-20`. Scripts and tables are in [qf-clidevelop/](qf-clidevelop/).
Reviewed independently on 2026-12-20 (`reviews/qf-clidevelop.md` on branch `impl/qf-review-clidevelop`,
head `9811256d2`); the corrections it asked for are folded in below and listed in
[After the review](#after-the-review).

## In short

- **The violet place (Part 2A): seen at native size, barely at the Web size; the heal trades a
  coloured fleck for a geometric one.** At normal brightness the fleck shows as a magenta mark at
  native size. The heal removes 62 to 100 % of the violet pixels near the place, whatever the
  threshold (MEASURED by the review: 22 to 150 pixels today, 0 to 57 healed, as the green ratio goes
  from 0.6 to 0.95; this lane's 60 / 8 is the 0.8 point). The healed oval shows less than the fleck at
  normal brightness; at -2 stops this lane saw it "about as much", the reviewer more (ARGUED, both).
  Pairs: `qf-clidevelop/pairs/violet-*`.
- **The collar (Part 2B): plain on the butterfly at +4 stops, slight on the scarab; removing the disc
  keeps hair and wing edge, all but the faintest hair segments.** At 8 px from the outline the butterfly
  keeps 0.032 nits (the unkeyed ground's own level) and 0.003 without the disc; the scarab keeps 0.008
  and 0.004 (MEASURED). Without the disc, 0.09 % (butterfly) and 0.54 % (scarab) of the lit thin pixels
  keep under half their light. Those pixels averaged 0.19 nits on the butterfly (at most 0.32) and 0.14
  on the scarab: 10 to 18 times the unkeyed ground, about 1 % of the subject's mean (MEASURED). On the
  butterfly they are the faintest hair segments, which go dim without the disc at +4 stops (ARGUED). At
  normal brightness on an SDR screen the arms cannot differ: the transform maps 0.02 to 0.06 nits to
  8-bit codes 0 and 1 (DERIVED by the review), so that is not a viewing result. Pairs:
  `qf-clidevelop/pairs/collar-*`, made with a research switch (`1b2233955`) that was then removed
  (`c7238837a`). A demonstration, not a fix.
- **Part 1 passes (MEASURED).** `strehl develop` with the owner's export preset, the saved edits and
  the seeded ground key writes the scratch desktop's Web and HDR files of the green-gold scarab byte for
  byte, and the butterfly's published HDR file byte for byte. A different sharpening amount is reported
  as 595,105 differing pixels. Without the new options the command writes the bytes it wrote before.
  The review reproduced four more published files byte for byte (dragonfly, glitter weevil; Web and
  HDR). Since the review the command refuses to leave a dots' or Relief's file out without a word, and
  ignores a `gain_map` field in a presets file as the desktop does (see
  [After the review](#after-the-review)).

## Part 1: the tool (hunt log Q53)

### What was built (commit `24c7a24ea`)

`strehl develop` gains the export's own steps. Every step is the desktop's code:

| Option | What it does | Shared code |
| --- | --- | --- |
| `--export-presets FILE --preset NAME` | the settings of one image preset of a copy of the desktop's `export-presets.json` | `strehl_edit::ImagePreset` (moved from `strehl-ui` `export-presets.rs`) and its `resolve` |
| `--artist`, `--copyright`, `--description` | the tags; with a preset only under its text switches, as the desktop's batch | `ImagePreset::resolve` |
| `--date-time`, `--utc-offset-minutes` | the file's DateTime; without it no date (the desktop writes its export time) | `ExportExtras::date_time` |
| `--long-edge`, `--resize-filter` | the resize, or replace the preset's | `ExportSettings::resize` |
| `--sharpen-amount`, `--sharpen-radius`, `--sharpen-threshold` | output sharpening, or replace the preset's values | `ExportSettings::sharpen` |
| `--um-per-px` | the scale for a preset's burnt-in scale bar | `ExportExtras::um_per_px` |
| `--seed-ground-key`, `--ground-largest-only` | the ground key as Develop seeds it on opening | `strehl_edit::seed_ground_key` (moved from `strehl-ui` `edit-workspace.rs`, body unchanged) |
| `--side-files` | the dots' and Relief's files beside `--recipe`, as Develop reads them | `GroundSpotsFile`, `ReliefFile` (an unreadable file stops the command) |

The export itself is `strehl_edit::export_image_with`, the call the desktop's batch makes
(`development-job.rs` `export_with`). The desktop now calls the moved `ImagePreset` and
`seed_ground_key` from `strehl-edit`. Documented in `docs/export-formats.md`.

Not carried over (ARGUED, by reading `edit-workspace.rs` and `app-develop.rs`): the desktop's
fallback to the master's baked recipe when no edits file exists (the command line uses the default
recipe, as before); the desktop's `export_recipe` baking of pending depth repairs; a coverage mask
(the desktop refuses AVIF with one); the gain-map marks (`--gain-map` stays a plain option, refused
with a preset). None applies to the published pictures checked here.

### Without the new options: the bytes of before (VERIFIED, MEASURED)

- Unit test `without_the_new_options_the_bytes_are_those_of_before` (PNG and TIFF of a plant against
  the old settings through `export_image`), and five more in `crates/strehl-cli/src/develop-cmd-tests.rs`:
  a preset equals the desktop's resolved settings and a sharper preset differs; resize and sharpening;
  the seeded key equals `seed_ground_key`'s recipe, differs from no key, and is not seeded again once
  removed; side files; dates. `cargo test --locked -p strehl-cli --lib develop_cmd`: 7 passed.
- One real develop, the green-gold scarab's master and saved edits, by the base build (main of 2026-12-20,
  binary `ba7da1c7...`) and by this build (`b832592f...`), `scripts/batch.py`:

| Output | Base | This build |
| --- | --- | --- |
| `develop --recipe ... x.png` | 90,659,905 bytes, `85d8d0d849a3289d...` | the same |
| `develop --recipe ... --hdr --speed 10 x.avif` | 24,618,350 bytes, `6164f12af2da1264...` | the same |

  The scarab's saved edits hold its ground key, so this develop runs the keyed path. The build with the
  Part 2 switch (unset) is checked the same way below.

### The acceptance (MEASURED; `tables/part1-runs.json`, `tables/acceptance-cmp.json`)

Reference: a headless scratch desktop of candidate 22's package (`c22b\package\Strehl.exe`, never the
installed one; `scripts/dref.py`), with a scratch `LOCALAPPDATA`, dead-end capture settings, a scratch
catalogue holding only the scarab's current run (copied in, every file equal by SHA-256), the owner's
export presets copied with every destination moved to scratch, and a scratch `studio.json` holding the
artist and copyright lines read from the published file's Exif. `select_stack 78` opened the
photograph (backdrop: ground, pedestal 0.0000689, threshold 0.000183, from the saved edits), then
`export_ticked_presets` wrote Web and HDR in 116 s. Candidate 22 and this branch's base have the same
crate sources (`git diff` from candidate 22's `0a8c6eb6e` to the base, `-- crates/`, is empty).

Command line (`strehl-p1.exe`): `develop master.tiff --recipe result.strehl-edits.json
--seed-ground-key --export-presets <copy> --preset Web|HDR --artist ... --copyright ...
--date-time 2026-12-20T10:37:25` (the desktop file's ModifyDate). Decoded with imagecodecs, tags read
with ExifTool run as a program (`scripts/cmp.py`; control: a file against itself reads 0, the 12-05
Web file against the 12-20 one reads 4.2 million differing pixels and the date).

| A | B | Bytes | Pixels differing | Tags differing |
| --- | --- | --- | --- | --- |
| desktop Web | command line Web | equal (`e19d7da4...`, 1,963,193) | 0 | none |
| desktop HDR | command line HDR | equal (`40e49acf...`, 23,211,161) | 0 | none |
| desktop Web | command line Web, `--sharpen-amount 1.0` (failing input) | differ | 595,105 (max 471 codes) | MediaDataSize only |
| published `-Web (2).avif` | command line Web | differ | 0 | ModifyDate (04:00:27 against 10:37:25) |
| published `-HDR (2).avif` | command line HDR | differ | 0 | ModifyDate |
| published butterfly `-HDR (2).avif` | command line, `--seed-ground-key`, date 2026-12-19T14:33:19 | equal (`2fe58217...`) | 0 | none |

The butterfly's saved edits have no backdrop, so the command line seeded it: "background 10.0 % of the
frame, pedestal 0.000562, threshold 0.001085". The output equals the published file byte for byte, so
the seed is the one the desktop made on 12-19 (DERIVED; the desktop's own log of that day was not read).

The one difference left between the tool and the desktop is the date, by design: the desktop writes the
time of its export, the command line writes `--date-time` or nothing.

### Checks (MEASURED)

- strehl-edit: fmt, clippy `-D warnings` (all targets), tests: 256 passed, 0 failed.
- strehl-ui: clippy `-D warnings` (all targets) passes after the import fix; tests 2,043 passed, 0
  failed. That test run (6 threads) ran outside the render lock at about 10:45, before the root's rule
  of 11:00; it was this lane's.
- strehl-cli: `develop_cmd` tests 7 passed. The whole crate's tests: 712 passed, 13 failed, all in
  `merge_cmd` experiment tests that ask for inputs a root provides (`STREHL_GREEN_PROBE_OUTPUT`,
  `STREHL_M194G_BRIDGE_PRIVATE_OUTPUT`, `STREHL_DEFECT=off`, missing files); `--examples` fails to build
  in `build-demosaic-truth` (`StillClipped` missing). Clippy `-D warnings` and `fmt --check` fail on
  files this lane did not touch (`image_out.rs`, `merge_cmd.rs`, `session-*.rs` and others); none in
  `develop_cmd.rs` or its tests. Not compared against a base run (that needs the lock): UNVERIFIED that
  each is identical on base, ARGUED from the files named.
- A first `cargo fmt` (not `--check`) reformatted nine strehl-cli files outside this lane; they were
  restored to the base before the commit (`git checkout --`) and never committed. `strehl-p1.exe` was
  built while they were reformatted (rustfmt-only changes).

## Part 2A: the green-gold scarab's violet place, healed

### Method

- The place: a violet fleck on the bright edge of the elytron's lower right, about (4318, 4682) in the
  current master. MEASURED: a violet counter (`scripts/look.py`) finds 33 master pixels at x 4315..4324,
  y 4678..4689. In the HDR export, 60 pixels near the place pass the stricter test of `scripts/vnum.py`
  (blue and red both above 2 nits, green under 0.8 of the lesser).
- The heal: four arms rendered fast (speed 10) and looked at 6x, T1 and T3 (`scripts/heal-arms.py`,
  crops in `pairs/heal-arms/`):
  - a: source 20 px up, 8 x 9 px.
  - b: 28 px up, 8 x 9.
  - c: up and left, 8 x 9.
  - d: 20 px up, 7 x 8.

  All leave a smooth oval at -2 stops; c leaves a cyan dot; d is the faintest. Arm d was taken. In the
  edits only `heals` differs from the saved file (VERIFIED by a JSON comparison).
- Exports: the owner's Web and HDR presets through the command line (`strehl-p2.exe`, batch E
  11:19-11:23), against today's acceptance files (the desktop's, byte for byte).
- Pairs: `qf-clidevelop/pairs/violet-*` (captions in `pairs/captions.txt`).

### Result (numbers MEASURED; the visibility calls ARGUED, my own viewing on an SDR screen)

| Size | Pixels changed by the heal | Inside the oval: luma today / healed | 3 px ring outside | Violet pixels near the place, today / healed |
| --- | --- | --- | --- | --- |
| HDR, 9504 px (native) | 223 inside the oval (177 by more than 5 nits); outside it only the encoder's ripple (p99 2.2 nits) | 265 / 352 nits | 287 / 287 nits | 60 / 8 |
| Web, 2546 px | 28 inside (24 by more than 5 nits); outside p99 3.0 nits | 289 / 340 nits | 244 / 244 nits | 5 / 0 |

- **Seen at native size: yes.** At normal brightness the fleck is a small magenta mark on the white edge.
  It is plain at 3x and visible at 1x (`violet-hdr-...-z1-T1`, `-z3-T1`).
- **Seen at the Web size: barely.** At 1x I could not pick it out; at 4x a few pink pixels remain
  (`violet-web-...-z4-T1`).
- **The heal's oval:**
  - At normal brightness it shows less than the violet: a slightly paler patch inside the white edge.
  - At -2 stops it is a smooth pale disc, as easy to see as the violet was (`violet-hdr-...-z3-T3`).
  - Its light rises 33 % and ends 23 % above its ring; the place had sat 8 % below the ring.
- **Verdict:**
  - Not a negative by the first test: the place can be seen at native size.
  - By the second test: the oval does not show more than the violet at the owner's normal
    brightness. At -2 stops this lane saw it about as much; the review saw it **more**, a round smooth
    disc with a clear rim, and called the heal a trade of a coloured fleck for a geometric one
    (ARGUED, both). On that reading the heal is a negative at -2 stops.
  - Why it brightens (DERIVED by the review from `neighbourhood.rs` `prepare_heal`): the heal scales
    its source by the ratio of the rings, and the place sits in a dark trough of the bright edge; a
    source 20 px up lies on the bright side, so the oval fills the trough. A source along the trough
    was not rendered.
  - The violet count depends on the threshold: 22 to 150 pixels today and 0 to 57 healed as the green
    ratio goes from 0.6 to 0.95 (MEASURED by the review,
    `reviews/qf-clidevelop/tables/violet-sweep.json`);
    60 / 8 is the 0.8 point. At 0.9 and above most of the count is the edge's ordinary fringe.
  - At the Web size the heal is worth little either way.

## Part 2B: the ground key's collar (hunt log Q21)

### Which pictures carry a seeded key (VERIFIED by reading the copies of the edits)

- Green-gold scarab: its saved edits hold the key. The backdrop is ground, pedestal 0.0000689, threshold
  0.000183, and `ground_key_seeded` is true. The desktop and the command line both use the saved key.
- Butterfly: its saved edits hold no backdrop and no `ground_key_seeded`. Develop seeds the key on opening
  (pedestal 0.000562, threshold 0.001085), and the published HDR file carries it.

### Method

- The switch: `STREHL_GROUND_KEY_DISC=off` (commit `1b2233955`, research only, declared in
  `scripts/check-defaults.py`), **removed again by `c7238837a`** after the review: Develop and the
  exports run inside the desktop, so the variable in its environment would have reached an installed
  desktop's pictures, and the declaration named a test file that did not exist. The pairs below were
  made with `bin/strehl-p2.exe`, built at `1b2233955`.
  - Off, the key uses the blurred light without the disc's maximum. The key's measurement is unchanged.
  - Unset, it writes the same bytes. MEASURED: `strehl-p2.exe` with the switch unset gives the scarab's
    `85d8d0d8...` PNG and `6164f12a...` HDR again, and the butterfly's published HDR file
    (`2fe58217...`) with `--seed-ground-key`.
  - Its test, `crates/strehl-edit/tests/ground-key-disc-off.rs`, passes. With `full` the same test fails
    (the 10-14 px ring keeps 1.15e-4 of 1.15e-4), so it can fail.
- Three HDR exports per picture, with the owner's HDR preset:
  - today: the key with its disc;
  - nodisc: the key without its disc;
  - unkeyed: no key, so the ground is as the master has it.
- `scripts/collar.py` measures each export:
  - The subject is the master's luma over pedestal + 4 thresholds (hunt lane qh-code-06's definition).
  - Distance is the Euclidean distance to the subject. Open ground is ground joined to ground 96 px or
    more away.
  - Nits are the BT.2020 luminance of the decoded PQ codes.
  - Thin structures are the subject pixels that a two-step opening removes: setae, hair and membrane
    edges about 4 px wide or less.
  - Tables: `tables/collar-ggs.json`, `tables/collar-bfly.json`.
- Control of the instrument: unkeyed reads the ground's own light everywhere (scarab far ground 0.0078
  nits, share at zero 0.01), and today reads exact black on far ground (share at zero 1.00). So the
  measurement can see ground light where there is some.

### Result (MEASURED)

Mean nits on open ground at each distance from the outline. In brackets: the 95th percentile, then the
share at exact zero.

| Picture | Arm | 3 px | 8 px | 16 px | 3-6 px | 6-10 px | 10-16 px | far (96+) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| scarab | today | 0.0336 (0.102; 0.41) | 0.0084 (0.048; 0.68) | 0.0008 (0.000; 0.96) | 0.0216 | 0.0086 | 0.0023 | 0 (1.00) |
| scarab | nodisc | 0.0327 (0.102; 0.42) | 0.0036 (0.027; 0.90) | 0.0004 (0.000; 0.99) | 0.0186 | 0.0040 | 0.0009 | 0 (1.00) |
| scarab | unkeyed | 0.0371 (0.102; 0.00) | 0.0143 (0.049; 0.00) | 0.0090 (0.019; 0.00) | 0.0263 | 0.0146 | 0.0100 | 0.0078 (0.01) |
| butterfly | today | 0.0585 (0.113; 0.00) | 0.0318 (0.057; 0.00) | 0.0018 (0.000; 0.93) | 0.0478 | 0.0329 | 0.0130 | 0 (1.00) |
| butterfly | nodisc | 0.0556 (0.112; 0.02) | 0.0028 (0.001; 0.92) | 0.0007 (0.000; 0.98) | 0.0347 | 0.0037 | 0.0013 | 0 (1.00) |
| butterfly | unkeyed | 0.0587 (0.113; 0.00) | 0.0323 (0.057; 0.00) | 0.0264 (0.044; 0.00) | 0.0480 | 0.0336 | 0.0282 | 0.0195 (0.00) |

Open ground is 11.8 % of the butterfly's frame and 75.8 % of the scarab's; band sizes are in the tables.

- On the butterfly the collar is plain in numbers:
  - At 8 px today keeps the full ground glow: 0.0318 nits against 0.0323 unkeyed, no pixel at zero.
  - Without the disc it falls to 0.0028 (-91 %), and the 6-10 px band falls 89 %.
  - At 16 px today is already black at 93 % of the pixels: the collar on the butterfly is about 8 to
    12 px wide, about the disc's 8 px radius plus the blur (ARGUED from the code's radii).
- On the scarab the collar is small:
  - At 8 px today keeps 0.0084 nits, about the unkeyed ground's own level far out (0.0078).
  - Without the disc it falls to 0.0036 (-57 %), and the 10-16 px band falls 61 %.
  - At 3 px the three arms agree within 13 %. That light is the subject's own soft edge, not the key's
    (ARGUED).
- The hunt measured 0.111 / 0.081 / 0.043 nits (3-6 / 6-10 / 10-16 px) on another photograph. The
  scarab's are 5 to 19 times lower.
- Seen (ARGUED, my own viewing of `collar-ggs-6900-3300-400-z1-T2-...`):
  - At normal brightness on an SDR screen the three arms cannot differ (the transform gives 8-bit
    codes 0 and 1 to these levels; DERIVED by the review), so this is not a viewing result. An HDR
    display was not used.
  - At +4 stops, today shows a faint lighter band along the elytron's edge. Nodisc is darker there.
    Unkeyed shows the grey ground everywhere.

### What removing the disc does to faint hair and wing membrane (MEASURED; the reading is ARGUED)

| Picture | Lit thin pixels | Keeping under half their light without the disc | Their mean today | Thin light kept, nodisc / today |
| --- | --- | --- | --- | --- |
| scarab | 40,649 | 220 (0.54 %) | 0.14 nits | 0.995 |
| butterfly | 115,204 | 100 (0.09 %) | 0.19 nits (median 0.21, max 0.32) | 0.999 |

On the butterfly no thin pixel is twice as bright without the disc as with it (MEASURED); the scarab
was not checked for that, and its thin light changes by 0.5 %.

- On the scarab, the free seta of the pair stays whole without the disc (`collar-ggs-...-T2`; ARGUED,
  my viewing).
- What goes is the faintest 0.5 % of the thin pixels: 0.14 nits on average, about 18 times the
  unkeyed ground far out (0.0078) and 0.8 % of the subject's mean (18 nits).
- On the butterfly the losses gather on the abdomen's hair tips: 34 of the 100 fall in the 400 px tile
  of the `collar-bfly-hair` pair. There, at +4 stops (ARGUED, my viewing), today's hair tips sit in grey
  halos. Without the disc they end clean on black, and the faint long hairs crossing the ground are
  still there to their ends. The wing's outer edge and its scales are kept, and the halo along the edge
  goes (`collar-bfly-wing`). The leg and antenna setae are kept, and their halos go (`collar-bfly-setae`).
- At normal brightness the three arms of every pair are alike on an SDR screen by quantisation, not by
  viewing (see above).
- The review's correction on the scarab (MEASURED there): drawn from the key's own threshold instead of
  4 thresholds, the scarab's collar at 8 px is 0.0001 nits; most of the light this lane counts at 4
  thresholds is faint subject edge or ground noise above the key's threshold. Below the threshold the
  scarab's key keeps about 40 % of the ground's own glow just outside the outline, at 0.004 nits. The
  butterfly's collar holds under every outline.
- **What removing the disc costs: the faintest hair segments.** The 100 losing pixels average 0.19
  nits (about 10 times the unkeyed ground far out, 0.0195; 1.4 % of the subject's mean of 13 nits).
  `scripts/losers.py` finds the 128 px window holding most of them, origin (3484, 5216), with 26 losers.
  Their light falls from 0.170 to 0.043 nits on average (MEASURED). In
  `pairs/losers-bfly-3484-5216-128-z3-T2-today-vs-nodisc-vs-losers.png` (3x, +4 stops; the right panel
  marks the losers in magenta), they lie along one faint diagonal hair in a dark gap between brighter
  hairs. Today that hair shows as a dim line; without the disc it all but goes (ARGUED, my viewing).
  So the disc does carry a little real hair: the dimmest tips, under the key's threshold, which the
  disc's maximum lifts with the collar. This is seen only at +4 stops, and on 0.09 % of the thin pixels.

## After the review

The review (`reviews/qf-clidevelop.md`, branch `impl/qf-review-clidevelop`, `9811256d2`) confirmed the
tool with limits and asked for three follow-ups and two corrections (the corrections are folded into
Part 2A and 2B above).

1. **The disc switch is gone.** `c7238837a` reverts `1b2233955` (a new commit; history kept). After it
   `git diff 24c7a24ea HEAD -- crates scripts docs` was empty (VERIFIED): the code was `24c7a24ea`'s,
   and the branch held only the record besides.
2. **No silent drop of side files (`bdfb713e2`).** With `--recipe`, the command now stops before
   reading the master when a dust dots' or Relief's file lies beside the recipe and neither
   `--side-files` nor the new `--without-side-files` is given; `--relief` counts as a choice about
   Relief's file only. The message names both ways out. Test
   `side_files_left_out_silently_are_refused` (`crates/strehl-cli/src/develop-cmd-tests.rs`): it
   refuses with a dots' file, refuses with `--relief` and a dots' file, writes nothing when it refuses,
   gives the bytes of before with `--without-side-files`, refuses with Relief's file alone, accepts
   `--relief` there and accepts a recipe with no side file. Seen to fail first (MEASURED, under the lock
   at 13:16): the test binary built before the fix fails it at its first assertion, the refusal
   (`develop-cmd-tests.rs:440`), and fails the gain-map test at its byte comparison; 6 passed, 3 failed
   (the third is the older side-files test, which now names `--without-side-files`). The binary built
   after the fix passes all 9 `develop_cmd` tests.
3. **The limits are stated where a user sees them**: at the end of `strehl develop --help`
   (`develop_cmd::LIMITS`, shown by the subcommand's `after_help`) and in `docs/export-formats.md`.
   They are the gain-map marks (not read), the coverage mask (ignored), the default recipe without an
   edits file and the unbaked depth repairs, and the UTC default of `--date-time` for PNG, TIFF and
   JPEG. One was fixed because it was a few lines: a `"gain_map": true` written into a presets file
   is now ignored with a note on stderr, as the desktop ignores the field (it decides from its marks
   file alone, `gain-map-marks.rs` `apply_to_presets`, and never writes the field). Test
   `a_presets_own_gain_map_field_is_not_followed`: the same preset with and without the field gives
   the same bytes.

Identities re-checked with the follow-up's release build `bin/strehl-p3.exe` (`75287bf4d89f53f5...`),
under the lock (`scripts/recheck-jobs.py`, `scripts/batch.py`; `tables/recheck-runs.json`):

| Picture | Output | Expected (source) | `strehl-p3.exe` |
| --- | --- | --- | --- |
| scarab, saved key | `develop --recipe` PNG | `85d8d0d849a3289d...` (base build) | equal |
| scarab | `--hdr --speed 10` AVIF | `6164f12af2da1264...` (base build) | equal |
| scarab | preset Web | `e19d7da4...` (scratch candidate 22 desktop) | equal |
| scarab | preset HDR | `40e49acf...` (scratch candidate 22 desktop) | equal |
| butterfly, seeded | preset HDR | `2fe582178b843e6c...` (published file) | equal |
| dragonfly | preset Web | `98d0b2593657d4a8...` (published file, the review) | equal |
| dragonfly | preset HDR | `460c7544646a4a66...` (published file, the review) | equal |
| glitter weevil | preset Web | `a1edd36e04cad04b...` (published file, the review) | equal |
| glitter weevil | preset HDR | `7909c2efcbf00fbd...` (published file, the review) | equal |

All nine are byte-identical (MEASURED, batches at 13:16 and 13:26). The four reviewer pictures ran with
the review's own arguments, `--side-files` included; neither run folder has a side file.

Checks: `cargo clippy --locked -p strehl-cli --lib --tests --no-deps -- -D warnings` fails only in files
this lane did not touch (the review found the same list on the base); `rustfmt --check` passes on
`develop_cmd.rs` and its tests. The `lib.rs` change is one attribute line.

## Not checked

- The pairs were judged on an SDR screen through the transforms above, not on the owner's HDR display.
  The lossless crop AVIFs are there for that.
- The heal was judged at one place on one picture, with one arm. The other arms were seen only at
  speed 10.
- The collar was measured on two pictures only.
- The thin-structure measure is a proxy (a two-step opening). It does not tell hair from membrane from
  noise.
- No fix is proposed or tested. The disc switch was a research switch for these pairs; it was removed by
  `c7238837a` (the tree's code equals `24c7a24ea`'s again, VERIFIED with `git diff 24c7a24ea HEAD --
  crates scripts docs` before the follow-up below).
- strehl-cli's failing tests, clippy and fmt were read as pre-existing; they were not re-run on the base.
- `strehl-p1.exe` (the acceptance build) was built while nine strehl-cli files carried rustfmt-only
  changes that were never committed. `strehl-p2.exe` was built from the committed tree plus the switch.
  It gives the same bytes on the identity develops and on the butterfly's HDR file (`2fe58217...`, equal
  to the published one). Its SHA-256 is `19a7bc94324e3b60...` (`tables/part2-runs.json`).

## Files

- Scripts in `qf-clidevelop/scripts/`:
  - `dref.py`: the scratch desktop reference;
  - `batch.py`: the lock and the queue;
  - `cmp.py`, `look.py`, `vnum.py`, `heal-arms.py`;
  - `pairs.py` and `pairs_lib.py`;
  - `collar.py`, `losers.py`, `capped.py`, `overview.py`;
  - `recheck-jobs.py` and `recheck-table.py`: the re-checks after the review.
- Tables in `qf-clidevelop/tables/`: `part1-runs.json`, `acceptance-cmp.json`, `part2-runs.json`,
  `collar-ggs.json`, `collar-bfly.json`, `recheck-runs.json`.
- Pairs in `qf-clidevelop/pairs/`, with `captions.txt`; the arm previews are in `pairs/heal-arms/`.
- Kept in scratch (`C:\strehl-scratch\impl\qf-clidevelop\`) until the root decides:
  - the exports the crops come from (`acc/`, `p2/`, `dref/exports/`);
  - the binaries (`bin/`);
  - the copies of the inputs.
- Deleted once recorded: the scratch desktop's library copy, state and cache; the identity renders; the
  speed-10 previews; `target\debug\incremental` and `target\debug\examples`.
