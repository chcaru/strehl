# Second reading of the recipe prototype

Read: `8ed1f9add` (program `ae9f4c8a7e4f`). No render was made. Scripts: `G:\strehl-work\tb3-review-recipe`.

## Verdict: not fit to merge yet. Four small changes, then fit once the owner has said yes
1. **Blocker:** the lens fit rule changes installed desktop renders that have nothing to do with a recipe.
2. **Blocker:** a record from the first stage is carried on as "no mark".
3. **Blocker:** the desktop exports a recipe's master with no mark and no word.
4. Region repairs escape the marks in two ways.

## (b) The lens fit, and what ships
- **The usual desktop render is not touched** (MEASURED: `trials()` given every setting the desktop sends by
  default returns nothing). Detail, exposure, ground key, cover and the CPU fold do not trip it either.
- **The record names three desktop choices that now store no fit. There are eleven** (MEASURED through the
  register's own functions): guide frames on; in-focus alignment off; rebuild refused groups off; fuse highlight
  groups off, even on a stack with none; carry glints off; fringing correction off; its refinement off; noise
  gate; scales, coarse power or fine ramp; a frame limit; another resampler. A typed value counts even when it
  equals the default. Only four-shot stacks restore, so only they are concerned (VERIFIED).
- **Are they on in the owner's ordinary renders?** Not by the source's defaults (`jobs.rs` 458). The settings he
  has saved were not opened, so that part cannot be judged.
- **What a later render pays:** no time and no extra reads (VERIFIED: the store is touched after the fit, and a
  stack that can measure its own cutoff never reads one back). So rule 51 is not the ground. **It pays in the
  picture.** A short stack (1 to 7 usable tiles) that finds no stored fit is written unrestored. And
  `pin_choice` is held back too, so a short stack rendered with one of the eleven no longer keeps its first
  value. `docs/ARCHITECTURE.md` 571 promises that later renders take the same one.
- Every `stack` run now parses the register once, recipe or not. Small, and not timed by anybody.
- **Smallest change:** a word `offered` in the register, with the values that the desktop's own controls send:
  five switches (`ALIGN_TILES`, `HIGHLIGHT_SHIFT`, `PIXEL_SHIFT_ASSEMBLY`, `RESTORE_GLINTS`, `GUIDE_ALIGN`), the
  two fringing switches, and the options `fix-ca`, `refine-ca`, `pyramid-gate`, `-bands`, `-exponent`,
  `-sharpen`, `limit`, `resampler`. `trials()` passes over them unless a recipe is in force. All other settings
  stay held back. Test: each of the eleven stores its fit without a recipe and not with one.

## (c) The desktop's own export
**Yes, it is a hole, and it can be reached today** (VERIFIED). The desktop cannot render by recipe, but
`Strehl.exe <master.tiff> --edit` opens any TIFF (`app.rs` 478), and Export then writes a picture with no record.
- **Smallest honest stop:** when a photograph is opened, look for `.made.toml` beside the file and beside its
  `master.tiff`. If `owed` is not empty, refuse the export in both places that write one (`edit-workspace.rs`
  1331, `export-station.rs` 1715) and name `strehl develop`, which carries the mark. About ten lines and a test.
- For later: the desktop renders to `master.partial.tiff` and renames it (`jobs.rs` 1628). The record would stay
  under the partial name. Whoever gives the desktop `--recipe` must move both files.

## (a) The ways round, again
- **The five ways past the marks are closed** (MEASURED, `checks3.py`; hand renders by `driver-check.py`, 20 of
  20): merge options, experiment and refused switches, `DEFECT_MAP`, hand renders, the census plant.
- **The eleven ways past the scan are still open** (MEASURED, `defeat.py`), as the record says. Not a blocker.
- **New 1, a first stage record** (MEASURED, `carried.py`): `strehl develop` reads the top line `marks`, which
  older records lack. It says "this picture carries: no mark" and writes `marks = []` above a full `owed` list.
  Such records lie beside real masters, the green scarab's among them. The marks must be read from `owed` and
  the rows, or a record without `marks` refused.
- **New 2, region repairs.** `--region-only-master` keeps another master's pixels and stands as a place, so
  `--recipe-check` does not name it (MEASURED), and without a recipe a repair of a marked master writes no
  record (VERIFIED). `--region-recipe` turns colour carry and the restoration off, yet stands as a look: a
  warning, no mark. The first should carry the old record on as `develop` does. The second changes the merge.

## The lane's other claims
- (1) HOLDS: its master hashes to `2880e8cc6074`, with the marks as said and no private path (VERIFIED).
- (2) HOLDS: 22 waiting switches, all NOT CLEARED, `timed` and `source` on each (VERIFIED by count).
- (3) HOLDS but for new 1 and new 2. (4) HOLDS: `[merges]`, a wrong key and a missing `format` stop by name
  (MEASURED). (5) HOLDS (MEASURED). (6) and (7) VERIFIED from its logs: 15 fail with the changes out; 804 pass,
  13 fail, the same names. (8) not repeated; the four-shot row stays open.

## (d) The seven proposals
1. The recipe's hash: sound with a change. Keep lines that equal the default; a default may change later. Add
   the hashes of the placement and of the hand files.
2. The stack's identity: sound with a change. Take it while frames are decoded anyway, never by an extra
   reading, and keep it outside a capture that is read only.
3. An unknown section or key: sound.
4. The options: sound with a change. Today a recipe that names `--region-recipe` is refused, because its
   options are parsed without the `--out` they need (MEASURED). Parse them with the command's places.
5. A home on main: sound with a change. No capture folder name in a label, and a size limit for hand files.
6. One register: sound.
7. Where the marks live: sound with a change. The master needs the line inside it too, or a rename loses it.
   That changes the master's bytes, so compare pixels, or settle this before more hashes are recorded.

## (e) Two tests, one glint layer
**Real, on main** (VERIFIED). `adding_prepared_weights_equals_adding_the_frame` fills the static `LAYER`
(`glint-layer.rs` 369) under `READY_TESTS`, which is private to its module.
`independent_actual_writer_layout_and_power` runs whole merges in the same process without that lock, and
`glint_layer_add` (`merge_cmd.rs` 8163) adds to whatever layer stands there. Neither file differs between the
base and main today. A render has a process of its own, so no picture is affected. Mend: one shared test lock.
