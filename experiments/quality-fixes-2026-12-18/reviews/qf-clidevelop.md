# Review of qf-clidevelop (hunt log Q53, Q21; the violet place)

Reviewer: an independent agent for the root, 2026-12-20. Lane head `7a4119aed` (commits `24c7a24ea`,
`1b2233955`, `7a4119aed` over main of 2026-12-20). Review worktree `impl/qf-review-clidevelop`; scratch
`C:\strehl-scratch\impl\qf-review-clidevelop\`. Scripts and tables in [qf-clidevelop/](qf-clidevelop/).

My own build of the head: `cargo build --locked --release -p strehl-cli --jobs 6` in the review worktree
(the log shows `Compiling strehl-cli ... (C:\strehl-scratch\impl\wt\qf-review-clidevelop\crates\strehl-cli)`,
exit 0), binary SHA-256 `175b4a1ae79be400...`. Reference for main: candidate 22's
`c22b\package\strehl-cli.exe` (`e7049bc23f287789...`), built from merge `5bbe6e093`.
`git diff 5bbe6e093 <base> -- crates/` and `git diff 0a8c6eb6e <base> -- crates/` are both empty, so
that program is main's code (VERIFIED; `<base>` is main of 2026-12-20).

## Verdicts

| Claim | Verdict |
| --- | --- |
| 1. `strehl develop` makes the desktop's finished files | CONFIRMED WITH LIMITS: byte for byte on two more published pictures and both presets, and identical to main without the new options; but dots and Relief are dropped silently without `--side-files`, and the gain-map marks and coverage masks are not followed |
| 2. `STREHL_GROUND_KEY_DISC=off`, inert when unset | CONFIRMED WITH LIMITS: inert when unset; it does reach the desktop's own Develop view and exports if set in its environment |
| 3. The violet place seen at native size; the heal mixed | CONFIRMED WITH LIMITS: the counts are one setting of a threshold; the oval's brightening comes from the heal's ring gain on this spot's trough, and at -2 stops I find the oval more visible than the fleck |
| 4. The collar in nits; nothing differs at normal brightness | CONFIRMED WITH LIMITS on the butterfly; on the scarab most of the light the lane calls collar is not ground; "nothing differs at normal brightness" is true by quantisation on an SDR screen, not a viewing result |

## Claim 1: the command line's export

### One code path or two (ARGUED, by reading the diff and the desktop's batch)

The pixel path is shared. The desktop's batch is `app-develop.rs` (start of a batch) ->
`export-station.rs` `plan_batch` (`ImagePreset::resolve`) -> `run_batch` -> `development-job.rs`
`export_with` -> `strehl_edit::export_image_with`. The command line calls the same `ImagePreset::resolve`
(moved to `strehl-edit`, body unchanged) and the same `export_image_with`; the seeded key is the same
`seed_ground_key` (moved, body unchanged; the desktop now re-exports it). No copy can drift in these.

Two parts are the command line's own and can drift:

- **The presets file.** `read_preset` walks the JSON itself: it takes `presets[*].output` of the one entry
  with the name, drops `kind` and parses an `ImagePreset`. The desktop parses the whole `Library`
  (`export-presets.rs`, `deny_unknown_fields` at every level, `version == 1`, ids, names, limits). So the
  command line accepts files the desktop refuses (an unknown key beside `output`, another version). It
  never reads a field of an accepted file differently, with one exception: `gain_map` (below).
- **The loading of the edits.** The desktop's loader (`edit-workspace.rs` lines 484-546) does more than
  `--recipe`: see the list below. The lane names four of these; I find six.

The lane's unit test `a_preset_gives_the_desktops_resolved_settings` repeats the command line's own
parsing steps (drop `kind`, parse `ImagePreset`) and compares with itself; it cannot catch a drift between
the two parsers. A test in `strehl-ui` (which already depends on `strehl-cli`) that loads a library through
`export_presets::load` and develops through the command line's parser would.

### Every field, and what the command line does with it

Export preset (`ExportSettings` and `ImagePreset`), all read from the presets file:

| Field | Command line | Silent difference from the desktop? |
| --- | --- | --- |
| `format`, `color_space`, `hdr`, `quality`, `speed`, `resize`, `sharpen`, `linear`, `embed_recipe` | the preset's | no |
| `metadata` | refused inside a preset, as the desktop | no |
| `copyright`, `description` switches | the preset's, with `--artist`, `--copyright`, `--description` | only if the words given differ from Preferences and the catalogue |
| `scale_bar` | the preset's; needs `--um-per-px` | no: without it the export fails (after the master is read) |
| `gain_map` | never in a desktop-written file (`skip_serializing`); the desktop keeps it in `export-presets.gain-map.json` and overrides the field from it | yes, both ways: a marked HDR preset gives the desktop one gain-map file and the command line a plain HDR file; a hand-edited `"gain_map": true` gives the command line a gain-map file (even with `STREHL_GAIN_MAP=off`) and the desktop a plain one. The owner has no marks file today (names listed only) |
| `id`, `name`, `enabled`; `template`, `destinations`, `names` | name selects; the rest unused | no (naming only) |

Saved edit and its surroundings:

| Desktop input | Command line | Silent difference? |
| --- | --- | --- |
| `result.strehl-edits.json` | `--recipe` | no |
| dust dots and Relief beside the edits | only with `--side-files` | **yes**: without the flag a picture with dots or Relief develops without them, with no warning, also in preset mode |
| no edits file: the master's baked recipe | default recipe | yes (the lane names it) |
| pending depth repair (`export_recipe`) | not baked | yes, rare (the lane names it) |
| coverage mask beside the photograph | ignored | yes: the desktop refuses AVIF and writes alpha into PNG/TIFF; the command line writes an opaque file (the lane names it) |
| "Find the ground in every pocket" (render settings) | `--ground-largest-only`, default robust | yes if the owner's setting is off and the flag is forgotten |
| export time and zone | `--date-time`, `--utc-offset-minutes` (default 0) | AVIF writes no zone, so none there; PNG, TIFF and JPEG carry XMP `CreateDate` with the zone, so the default writes `Z` where the desktop writes the local zone |
| subject's scale (`um_per_px`) | `--um-per-px` | no (refused without it) |

**Proposal (text only).** In preset mode, either read the side files by default or stop with a message
when a dots or Relief file exists beside `--recipe` and `--side-files` was not given; refuse `gain_map` in
a preset file, or read the marks file beside it; stop when a coverage mask exists beside the master. Each
keeps the default path's bytes.

### Nothing reads the owner's settings by default (VERIFIED by reading)

`develop_cmd.rs` opens only `--input`, `--recipe`, the side files beside `--recipe` under `--side-files`,
and `--export-presets`. No path under `%LOCALAPPDATA%` is built. The only environment it reads is through
`strehl-edit`'s switches, as before.

### Bad input (MEASURED; `bad-input.py`, `tables/bad-input.json`)

25 cases against a master that does not exist (a case whose own check does not fire fails at the master's
load instead, so nothing was developed). 21 stop with their own message before the master is read: a
missing preset name (`0 presets are named "NoSuch"`; names are case-sensitive), two of one name, an
archive preset, format against extension, an unknown field in `output` or in `settings`, metadata text in a
preset, a file that is not JSON or is missing, and every flag conflict (exit 2 from the parser). Four reach
the master's load: an unknown key beside `output` (accepted by design, refused by the desktop),
`"gain_map": true` (accepted, see above), a malformed date `2026-13-45T25:61:61` (parsed, refused later by
`ExportDateTime::validate`, after the 722 MB master is read), and a scale-bar preset without
`--um-per-px` (refused later by the scale bar's own check). None writes a file. A seed on a recipe that
already has a key is a no-op (MEASURED below).

### Default identity (MEASURED; `batch.py`, `make-jobs.py`, `tables/identity-runs.json`)

Under the lock at 12:01 (idle 15,633 s, `wow=0`, 46.2 GB available), develops without any new option, from
the lane's copies of the two run folders (`inputs\ggs`, `inputs\bfly`, read only):

| Picture (recipe) | Output | candidate 22 (main) | This build |
| --- | --- | --- | --- |
| scarab (saved key) | PNG | 90,659,905 bytes, `85d8d0d849a3289d...` | the same |
| scarab | `--hdr --speed 10` AVIF | 24,618,350, `6164f12af2da1264...` | the same |
| butterfly (no backdrop) | PNG | 318,512,785, `1d7f521ac74362d0...` | the same |
| butterfly | `--hdr --speed 10` AVIF | 83,025,636, `bb9cc587862a6588...` | the same |
| scarab, `--seed-ground-key` | PNG | | `85d8d0d8...`, equal to unseeded |

The scarab's hashes also equal the lane's base-build hashes. VERIFIED: byte identity of the default path on
two pictures, two formats, both recipe kinds; the seed is a no-op on a keyed recipe.

### The acceptance on pictures the lane did not use (MEASURED; `tables/acceptance-runs.json`, `tables/acceptance-cmp.json`)

Under the lock at 12:12 (idle 16,291 s, `wow=0`, 48.2 GB available, lowest 44.9 GB), this build, the owner's
presets from a scratch copy, the run folders read in place, artist and copyright read from each published
file's own Exif (`make-jobs.py`; the text is not in any record), the published file's ModifyDate as
`--date-time`, and `--seed-ground-key --side-files` (neither run folder has a dots or Relief file; both
recipes have a `dark` backdrop, so the seed is a no-op as in the desktop):

| Published file (written by candidate 20's desktop on 12-19) | Command line | Bytes | Pixels differing | Tags differing |
| --- | --- | --- | --- | --- |
| `dragonfly-result-Web (2).avif` (heal, `dark` backdrop) | `--preset Web` | equal (`98d0b2593657d4a8...`) | 0 | none |
| `dragonfly-result-HDR (2).avif` | `--preset HDR` | equal (`460c7544646a4a66...`) | 0 | none |
| `glitter-weevil-result-Web (5).avif` (two heals, a scale bar in the recipe) | `--preset Web` | equal (`a1edd36e04cad04b...`) | 0 | none |
| `glitter-weevil-result-HDR (4).avif` | `--preset HDR` | equal (`7909c2efcbf00fbd...`) | 0 | none |
| scarab, old options `--color-space display-p3` TIFF | `--preset Print` TIFF | differ | 0 | the old path's embedded recipe (138,112 characters) against the Strehl stamp (40); strip offsets |

Control: a file against itself reads 0 and no tags; the Print row shows the tag comparison finds a
difference where there is one (the lane's sharpening row is the pixel control). So "byte for byte" is not
an accident of one picture or of the scarab's preset run: it holds for two more pictures, both owner presets,
and recipes with heals, a `dark` backdrop and a scale bar in the recipe (not burnt in by these presets). It also shows that the export
path has not drifted between candidate 20 (which wrote these files) and this head. The third image preset
(Print, TIFF Display P3, both text switches off) gives the pixels of the old path with the same settings. Not
covered: no published file uses a resize other than 2546 px Mitchell, sharpening other than the Web
preset's, a scale bar, JPEG or PNG, so those rest on the shared code, not on a match.

## Claim 2: the research switch (commit `1b2233955`)

- Inert when unset (VERIFIED by reading and MEASURED by the lane): `ground_key_disc()` defaults to true
  and the `true` branch is the old call. My own build includes the commit, and every identity row above
  (keyed scarab and seeded scarab) is byte-equal to main with the variable unset (the batch removes every
  inherited `STREHL_*`).
- Its test: `cargo test --locked --jobs 6 -p strehl-edit --test ground-key-disc-off --test ground-key --
  --test-threads 6`: `Compiling strehl-edit`, 1 passed and 5 passed, exit 0 (MEASURED).
- **It can reach an installed desktop's picture (ARGUED, by reading; not run).** The desktop removes
  inherited `STREHL_*` variables only from the commands it starts (`jobs.rs`
  `remove_experimental_overrides`, called for the engine, the camera metadata tool, capture follow and
  capture tools). Develop's view and the export run inside `Strehl.exe` through `strehl-edit`, which reads
  the variable from the desktop's own environment (`finish-switches.rs`), and `main.rs` does not clear it.
  So a user or machine variable `STREHL_GROUND_KEY_DISC=off` would change the desktop's Develop view and
  every export, as `STREHL_HDR_GAMUT` and `STREHL_LANCZOS_CLAMP` already can. No `STREHL_*` variable is
  set for the user or the machine on this PC today (names only, MEASURED). The lane's "not offered in the
  desktop" is true of the interface, not of the environment.
- The declaration in `scripts/check-defaults.py` cites `tests/ground-key-disc.rs: unset equals full byte
  for byte; off changes the collar only`. That file does not exist; the test is `ground-key-disc-off.rs`,
  and it neither compares unset with `full` nor checks anything outside its ring, the leg and the seta.
- **Recommendation: drop it from the candidate.** It is a demonstration switch with no fix behind it, the
  pairs are made and kept, and it adds one more in-process variable that changes the owner's exports if
  set. If the root wants it for later lanes, keep it on a branch and correct the declaration's evidence.

## Claim 3: the violet place and its heal

Estimator (MEASURED; `violet-sweep.py`, `tables/violet-sweep.json`, on the lane's own exports, the lane's
window x 4304..4332, y 4668..4696). The lane's test is green under 0.8 of min(red, blue), min(red, blue) over
2 nits. The floor does not matter here (every candidate is far brighter); the ratio does:

| Green ratio | 0.6 | 0.7 | 0.8 | 0.9 | 0.95 |
| --- | --- | --- | --- | --- | --- |
| today | 22 | 35 | 60 | 118 | 150 |
| healed | 0 | 0 | 8 | 33 | 57 |

The direction holds at every setting (the heal removes 62 to 100 % of them), but "60 / 8" is one point on a
steep curve, and at 0.9 and above the count is mostly the edge's ordinary colour fringe, which the heal does
not touch. The count says nothing about visibility; only the crops do.

The heal's brightening is not a fault of the heal tool as such (DERIVED from `neighbourhood.rs`
`prepare_heal` and the numbers). The heal copies the source and multiplies it, per channel, by the ratio of
the destination's ring to the source's ring. Here the place sits in a dark trough of the bright edge: a
column through it (x 4315..4324, today) reads 626, 455, 388, 229, 196, 166, 202, 285, 437, 641 nits at rows
4650, 4656, 4662, 4668, 4674, 4677, 4680, 4686, 4689, 4692.
The source oval 20 px up lies on the brighter side (310 nits mean against the destination's 265; rings 270
and 287, so a gain of about 1.06), and the healed oval reads 352 nits. So the oval fills the trough with
light from the bright band, scaled up: a property of this spot and this source choice. A source along the
trough (left or right, not up) would be the test; the lane's arm c (up and left) is not that.

My viewing (ARGUED; SDR screen, the lane's transforms, `violet-hdr-...-z3-T1` and `-z3-T3`): at normal
brightness at 3x the fleck is a small magenta mark and the healed oval a soft pale disc; at -2 stops the
healed oval is a round, smooth, pale disc with a clear rim, and I find it **more** noticeable than the fleck
was, not "about as much". Several other magenta and cyan flecks stay in the same crop. I agree with "seen at
native size" and "barely at the Web size". I would not call the heal mixed; on this evidence it trades a
coloured fleck for a geometric one.

## Claim 4: the collar

Reference and windows. Distances are from an outline drawn at master luma over pedestal + 4 thresholds;
the outline is computed from the master, so it is the same in all three arms (VERIFIED by reading
`collar.py`). Far ground is exactly 0 nits in `today` on both pictures (share at zero 1.00 in the lane's
tables; my rerun agrees).

Where the outline is drawn matters (MEASURED; `collar-review.py`, `tables/collar-review-*.json`, mean nits
on open ground):

| Picture, arm | 8 px from outline at 1 threshold | at 2 | at 4 (the lane's) |
| --- | --- | --- | --- |
| butterfly today | 0.0182 | 0.0280 | 0.0318 |
| butterfly nodisc | 0.0000 | 0.0004 | 0.0028 |
| butterfly unkeyed | 0.0268 | 0.0292 | 0.0323 |
| scarab today | 0.0001 | 0.0010 | 0.0084 |
| scarab nodisc | 0.0000 | 0.0000 | 0.0036 |
| scarab unkeyed | 0.0085 | 0.0088 | 0.0143 |

- **Butterfly: the collar is real under every outline.** At 8 px from the 4-threshold outline, the pixels
  under the key's own threshold (95.7 % of the band) read 0.0292 nits today, 0.0297 unkeyed and 0.0000
  without the disc: the disc keeps the ground's own glow there.
- **Scarab: most of the "collar" is not keyed ground.** From the key's own threshold the scarab has none
  (0.0001 nits at 8 px today). At 4 thresholds, 8.4 % of the 8 px band lies above the key's own threshold
  (faint subject edge, or ground noise above it); those pixels read 0.057 nits today and 0.059 unkeyed, and
  carry about 57 % of the band's light. The pixels below the threshold read 0.0039 today, 0.0102 unkeyed,
  0.0001 without the disc. So the scarab's key keeps about 40 % of the ground's own glow just outside the
  outline, at 0.004 nits. A caveat on the 1-threshold column for the scarab: at that level ground noise
  counts as subject (its far band shrinks to 10,836 px), so that column is only a bound.
- **Visibility (DERIVED, then ARGUED).** In the pairs' transform at normal brightness, 0.0195, 0.030 and
  0.058 nits become 8-bit sRGB codes 0, 0 and 1 (PQ codes 30, 37, 50). On an SDR screen the three arms are
  equal at T1 by quantisation, so "nothing differs at normal brightness" is not a viewing result there. On
  an HDR display the file asks for 0.03 to 0.06 nits beside a subject averaging 13 to 18 nits with
  highlights in the hundreds: on most displays that is at or under the black level or blooming next to the
  subject, and under the eye's threshold beside such a bright neighbour. Possibly visible on an OLED in a
  dark room at the far edge of a dark hair field; not checked, and only the owner's display can settle it.
- My viewing of `collar-bfly-hair-...-z1-T2` and `collar-ggs-...-z1-T2` (+4 stops) agrees with the lane:
  grey halos round the butterfly's hair tips today, clean ends without the disc; on the scarab a faint
  lighter band along the elytron today. At T1 the wing pair's three arms are identical to me.

## Checks the lane left open (MEASURED; `lints.sh`, `tables/lint-exits.txt`)

Base side (main of 2026-12-20): `git archive` of `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml`, `crates`,
`third-party` and `experiments` (the CLI includes sources from `experiments`; without it base clippy fails
to resolve `experiments/native-gpu-gather`, a first attempt I discarded).

| Check | Head `7a4119aed` | Base (main of 2026-12-20) |
| --- | --- | --- |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | 101: lib 8 errors, lib test 33 | 101: the same, and the 374 lines of messages are identical after path normalisation |
| `cargo fmt -p strehl-cli -- --check` | 1: 327 hunks in 9 files | 1: identical output (5,741 lines) |
| clippy `strehl-edit` | 0 | 0 |
| fmt `strehl-edit` | 0 | 0 |

Files with clippy errors: `image_out.rs` (7), `merge_cmd.rs` (4), `merge_cmd\gatefloor.rs`,
`merge_cmd\sensor-master-tests.rs`, `measured-assembly.rs` (2 each), `focus-step-cmd.rs`,
`merge_cmd\fold-trace.rs`, `merge_cmd\known-scene-benchmark.rs` (1 each), and included experiment sources
(`native-sensor-transfer/source/native-adapter.rs` 12, three others 1 each). Files with fmt hunks:
`image_out.rs` (275), `session-align.rs` (16), `session-alpha-output.rs` (11), `merge_cmd.rs` (9), `lib.rs`
(6), `session-consumer.rs` (5), `merge-ui-observer-tests.rs` (3), `guide-tone.rs`, `session-sampling.rs`.
None is a file of the lane's. The clippy counts equal the integrator's record for candidate 22
(`integration.md` section 28: 8 + 33). The integrator records the fmt failure as "67 places"; I count 327
`Diff in` hunks with this toolchain on both sides, so the counts are measured differently, but head equals
base. VERIFIED: the lane adds no clippy or fmt failure. I did not run the `strehl-cli` test suite; the
integrator's record shows the same 13 failing names on candidate 22.

## Not verified

- No scratch desktop was run: the desktop side of the acceptance rests on the published files and on the
  lane's scratch-desktop comparison (scarab only).
- The `gain_map` and coverage-mask differences are from reading, not runs.
- The heal with a source along the trough was not rendered.
- The collar on an HDR display was not seen.
- `strehl-cli` and `strehl-ui` tests were not run by me.

## Fit for the next candidate

- **`24c7a24ea`: fit as it stands for the command line (ARGUED from the runs above).** Without the new
  options its bytes are main's; with them it reproduces four published files and two scratch-desktop files
  byte for byte. The desktop's side of the change is a move of two items with unchanged bodies. The
  limits are of use, not of correctness: before the root or a lane uses it to replace an owner's file, it
  must pass `--side-files` (or check that no dots or Relief file exists), must not be used on a photograph
  with a coverage mask or a gain-map mark, and should pass `--utc-offset-minutes` for PNG, TIFF or JPEG.
  The proposal above would make those mistakes impossible; it is not needed for the candidate.
- **`1b2233955`: drop** (reasons under claim 2). If kept anywhere, correct the test name and the
  "unset equals full" evidence in `scripts/check-defaults.py`.

## Delta review: `fb8c0703b` (after this review)

The lane's commits `c7238837a` (revert of `1b2233955`), `bdfb713e2` (side-file refusal, `gain_map` field
ignored, limits in `--help` and `docs/export-formats.md`) and `fb8c0703b` (record). My build of
`fb8c0703b`: a `git archive` of the commit into scratch, `cargo build --locked --release -p strehl-cli
--jobs 6` (`Compiling strehl-cli ... delta-src\crates\strehl-cli`, exit 0), SHA-256 `79975917a138f5d3...`.
Scripts `refusal-cases.py`, `make-jobs-delta.py`; tables `delta-refusal-cases.json`, `delta-runs.json`.

1. **The revert is clean (VERIFIED).** Outside `experiments/`, `git diff 24c7a24ea fb8c0703b` touches only
   `develop_cmd.rs`, `develop-cmd-tests.rs`, `strehl-cli/src/lib.rs` and `docs/export-formats.md`; nothing
   in `strehl-edit` or `scripts/`. `git grep` at `fb8c0703b` finds `GROUND_KEY_DISC` only in the hunt
   log's prose proposal. Inside `experiments/` only the lane's own record changed.
2. **The refusal (MEASURED, 16 cases against a master that does not exist).** It stops before the master
   is read for dots only, Relief only, both, a 0-byte dots file, an unreadable Relief file, dots with
   `--relief 1`, preset mode, a relative `--recipe`, and with the options before the input. It stays
   silent with nothing beside the recipe. `--relief 1` or `--relief 0` with a Relief file passes (stated:
   an explicit Relief is a choice). `--side-files` with `--without-side-files` is a parser error.
   `--side-files` with unreadable files still stops, but after the master is read (unchanged from
   `24c7a24ea`). Not caught, by construction: a recipe copied or renamed away from its side files (the
   check looks beside the path given), and the form without `--recipe` (no edits at all). Both are
   ARGUED to be acceptable; the first is worth one line in the docs, since the lane's own `inputs\` copies
   were made that way.
   `--without-side-files` with a dots and a Relief file beside a copy of the scarab's edits gives
   `85d8d0d8...`, main's PNG byte for byte (MEASURED).
3. **`gain_map` (ARGUED by reading, MEASURED for the command line).** With the desktop's switch on (the
   default) the desktop overwrites the field from its marks file, so the command line, which now drops it,
   does what the desktop does. With `STREHL_GAIN_MAP=off` the desktop skips `apply_to_presets`, so a
   hand-written `"gain_map": true` would survive into its batch and give a gain-map file: there the command
   line (plain HDR) differs from the desktop, which is the desktop's oddity, not the lane's. The
   dragonfly's Web preset with a hand-written `"gain_map": true` gives the published `dragonfly-result-Web
   (2).avif` byte for byte, the variable unset and `off`, with the stated warning on stderr. No published
   export changes: the owner's presets file has no `gain_map` field and there is no marks file.
4. **Published files (MEASURED, under the lock at 13:49, 46.2 GB available, `wow=0`).** The dragonfly's
   Web (2) and HDR (2) and the glitter weevil's Web (5) and HDR (4): byte for byte again (`98d0b259...`,
   `460c7544...`, `a1edd36e...`, `7909c2ef...`). Default identity holds: scarab PNG `85d8d0d8...`,
   butterfly HDR at speed 10 `bb9cc587...`, equal to main.
5. **Outside `develop` (VERIFIED by the diff).** `lib.rs` adds only `after_help` to the `Develop`
   subcommand; the revert restores `strehl-edit` and `scripts/check-defaults.py` to `24c7a24ea`.

**Verdict on the delta: fit for the next candidate.** Not run by me: the `strehl-cli` test suite.

## Head

Reviewed: lane head `7a4119aed`, then the delta to `fb8c0703b`. This review adds only files under
`reviews/`.
