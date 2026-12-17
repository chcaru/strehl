# Lane gain-map-on: "Both in one file" offered by default

2026-12-16. Ledger row `frontier-impl-gain-map-on-2026-12-16`. Branch `impl/gain-map-on` from main be667efa2,
worktree `C:\strehl-scratch\impl\wt\gain-map-on`. Scripts, results and pictures are in
[gain-map-on/](gain-map-on/). Nothing was installed and no installed build was switched on.

## The commits

| Commit | What | Take it |
| --- | --- | --- |
| **202c5c944** | **The switch-on.** `gain_map_offered()` defaults to true. `STREHL_GAIN_MAP=off` restores the build before. The refusal messages name `=off`. Comments, `scripts/check-defaults.py`, `docs/export-formats.md` and `docs/desktop-control.md` follow. One test keeps its switch off to its last line | alone |
| 329237be0 | The words at the choice (below) | with dfc80195b |
| dfc80195b | rustfmt of that line | with 329237be0 |

The switch is read by the desktop and by the command line, so on by default also lets `strehl develop
--gain-map` run without the switch. The desktop strips `STREHL_*` only from the render processes it starts, not
from itself: an installed desktop started with `STREHL_GAIN_MAP=off` in its environment is today's desktop
(VERIFIED by reading `jobs.rs`, `capture-follow.rs`; the off arms below ran so).

## The words at the choice

Before: "One AVIF: SDR screens show the SDR picture, HDR screens the HDR one. Larger than the HDR file, and slower
to write."

After (329237be0): "One AVIF: SDR screens show the SDR picture, HDR screens the HDR one. Takes about 1.6 to 1.8 times
as long to write as one SDR file, less than writing the SDR and HDR files separately. Up to 1.7 times the size of the
HDR file."

The numbers are the rule 51 timing of 2026-12-15 (1.57 to 1.81 times one SDR export; 0.75 to 0.88 of the two
written one after the other; `d6-gainmap-timing.md`) and the sizes of `d6-gainmap.md` (1.2 to 1.7 times the HDR
file). It is a line of text under the existing three-way control; no widget was added. Drawn whole, offscreen:
[crop](gain-map-on/pictures/station-on-marked-x1340-y560-s340x400.png).

## The builds

- **Candidate 16**, the installed build, from its package (`C:\strehl-scratch\impl\integration\c16\package\`),
  copied to scratch. `Strehl.exe` `86dd48a3...`, `strehl-cli.exe` `1c788863...`, equal to the package manifest
  (VERIFIED, `Get-FileHash`).
- Main's crates differ from candidate 16's source (08840c436) by one example only,
  `crates/strehl-edit/examples/step-pair-develop.rs` (VERIFIED, `git diff --stat 08840c436 be667efa2 -- crates
  Cargo.lock Cargo.toml`). So candidate 16 stands for main's desktop and command line.
- **This branch** at dfc80195b: `cargo build --locked --release -p strehl-ui -p strehl-cli`, exit 0, "Compiling
  strehl-cli" and "Compiling strehl-ui" seen (`CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`). Desktop `7781b528...`,
  command line `ef1c334a...`, copied to scratch.

Every desktop was headless, started through `scripts/strehl-control.py`, one at a time, with:
- a scratch `LOCALAPPDATA` (state and engine cache), catalog and presets made by the scripts;
- a dead-end `--capture-settings` (controller 127.0.0.1:9);
- every `STREHL_*` variable stripped, and `STREHL_GAIN_MAP` set only where an arm names it;
- scratch copies of the owner's harlequin and scarab runs (the earlier lane's pictures).

The owner's presets file was read once and copied without its folders and per-photograph names. Nothing touched the
installed desktop, its receiver, the Pi, the camera, the owner's library or `D:\StrehlCaptures`. Every desktop shut
down through the helper and its process was gone.

## 1. Every preset that does not choose it writes the same file (MEASURED)

`scripts/ident.py`; `results/ident.txt`, `results/ident-<arm>.json`. The owner's presets, copied: Web (AVIF HDR
Rec.2020, 2546 px, quality 100, speed 0, sharpening), HDR (AVIF HDR, full size, quality 100, speed 2) and Print
(TIFF 16-bit Display P3, full size), all ticked, plus an sRGB SDR twin of Web. Each arm ran the station's batch
(`export-ticked`), which wrote four files.

| Arm | Build | `STREHL_GAIN_MAP` | Marks file | Photographs |
| --- | --- | --- | --- | --- |
| A | candidate 16 | unset | none | harlequin, scarab |
| B | this branch | unset (on) | none | harlequin, scarab |
| C | candidate 16 | unset | Web marked "Both in one file" | harlequin |
| D | this branch | off | the same | harlequin |

Results, all `export-ticked` exit 0, all shut down cleanly:
- **B against A**, both photographs, and **D against C** and **D against A**: 16 pairs of files, same names, same
  sizes, equal byte for byte except the time of writing. Each AVIF differs in 3 bytes, all inside its Exif DateTime.
  Each TIFF differs in 9, inside its Exif DateTime and its XMP CreateDate and ModifyDate. Sizes: harlequin HDR
  40,123,378, Print 361,310,458, Web SDR 4,533,595, Web 4,095,305 bytes; scarab 30,411,297, 361,310,458,
  2,550,523, 2,572,689.
- **The station showed the same thing:** the ticked presets' summaries and the result line are equal in each pair.
  `one_file` is `hidden` in candidate 16 and `offered` in B.
- **Nothing new on disk in B:** no marks file was made, neither the catalog nor the presets file names
  `gain_map`, and the run copies are unchanged (SHA-256 of the six run files before and after).
- **D is C:** the marked Web preset wrote today's HDR file in both, and both result lines end "The Web preset
  asks for both in one file, which is switched off in this build; its HDR file was written". The marks file was
  not changed in either.

How the comparison was checked:
- The first comparison masked Exif dates only and **failed** on the four TIFF pairs: 6 bytes outside the Exif
  date (`results/ident-first-mask.txt`). `scripts/tiffdiff.py` showed them to be the XMP `xmp:CreateDate` and
  `xmp:ModifyDate`, the same second as the Exif date. The mask was widened to that form and the kept files compared
  again (`ident.py --compare-only`): all 16 pairs pass.
- **Control** (`scripts/control.py`, `results/control.txt`): one byte flipped outside the dates fails; one date
  digit changed passes; a file against itself passes.
- The time of writing in batch exports predates this lane: the station has stamped it since before d6-gainmap
  (the review's final read, "Claim 3").

## 2. The command line (MEASURED)

`scripts/cli.py`, `results/cli.txt`. The harlequin's master and recipe (scratch copies), full size:
- HDR AVIF (quality 90, speed 10), SDR AVIF (quality 90, speed 10) and TIFF: candidate 16 and this branch, exit 0
  each, identical SHA-256 (`b0c73861...`, `860a8aad...`, `4e786803...`). The command line writes no time.
- `--gain-map` (quality 50, speed 10): candidate 16 exits 1 ("--gain-map is behind STREHL_GAIN_MAP=on"), no file;
  this branch, unset, exits 0 and writes a file with the `tmap` brand; this branch with `STREHL_GAIN_MAP=off` exits
  1 ("--gain-map is switched off here (STREHL_GAIN_MAP=off; lane d6-gainmap)"), no file.

## 3. The off value restores today's desktop (MEASURED)

`scripts/shots.py`, `results/shots.txt`. The Export station drawn offscreen at 1680 x 1050 (the helper's
`screenshot`, route `export`), the same scratch workspace each time:

| Pair | Inspector pixels that differ |
| --- | --- |
| candidate 16 against this branch with `off`, Web marked | 0 |
| candidate 16 without marks against this branch with `off`, Web marked | 0 |
| candidate 16 against this branch unset, no marks | 2,575, all in the Range row (x 1465 to 1641, y 659 to 682): the third choice |
| this branch unset, no marks against Web marked | 28,472: the Web preset's summary, the selected choice and its line |

- The first comparison took the whole window and found differences in the canvas picture and the top bar's
  status line ("Rig offline" against a folder message; `results/shots-first.txt`). Both are timing, not the
  choice: candidate 16's own two screenshots differ there too (26,092 pixels, x 1086 to 1539, y 0 to 463) and not
  at all in the inspector. The inspector column (x from 1332, below the top bar) is what the choice reaches, so it
  is compared alone.
- Crops, native, 340 x 400 from (1340, 560): [candidate 16](gain-map-on/pictures/station-c16-marked-x1340-y560-s340x400.png),
  [off](gain-map-on/pictures/station-off-marked-x1340-y560-s340x400.png),
  [on, marked](gain-map-on/pictures/station-on-marked-x1340-y560-s340x400.png),
  [on, not marked](gain-map-on/pictures/station-on-plain-x1340-y560-s340x400.png).
- No screenshot changed a marks file.
- The stored choice with `off`: the marks files are read only to say a marked preset wrote HDR, never written
  (section 1, arm D; section 4, step 4). This is the reviewed rule 56 design (`d6-gainmap.md`, round 5, 3).

## 4. Rule 56 round trip with candidate 16 (MEASURED)

`scripts/rt.py`; `results/rt.json`, `results/rt-checks.txt`. One scratch workspace, the harlequin and the scarab,
the owner's presets copied with only Web ticked. Before step 1 the presets' marks file held Web and an id with no
preset, so the branch's first presets save rewrites it.

| Step | Build | What it did |
| --- | --- | --- |
| 1 | this branch, unset | opened the harlequin, exported Web as one file (6,415,452 bytes, brands `avif mif1 miaf tmap`; the size the earlier lane and its review measured), remembered the folder |
| 2 | candidate 16 | opened the scarab, exported Web (an HDR file, no `tmap`, with the note), remembered a second folder |
| 3 | this branch, unset | opened the harlequin again |
| 4 | this branch, `off` | opened the harlequin |

All 16 checks pass:
- Step 1: the branch wrote the presets' marks file (`{"format": 1, "ids": [Web]}`, the stale id dropped), the
  presets file (no `gain_map`, every preset as before) and the catalog (one export, no `gain_map`), with its marks
  file naming that export.
- Step 2: candidate 16 opened with no error, the photograph ready, the choice hidden, and Web shown as "AVIF ·
  Rec.2020 PQ". It saved the presets (two folders, every preset as before) and the catalog (two exports, the first
  equal field for field). Both marks files are byte-unchanged.
- Step 3: the branch shows the choice again with Web as "AVIF · HDR + SDR", the harlequin's history whole, the
  catalog's marks file still naming the one-file export.
- Step 4: with `off`, the choice is hidden, Web reads as candidate 16 showed it, and nothing is written.

The first run of the checks had two **failures**, both from checks too strict (`results/rt.json`,
`first_checks`). Opening the harlequin in step 3 rewrote the catalog, and step 4 was compared with step 2. The only
field step 3 changed is `selected`, the stack opened (`scripts/jsondiff.py`). Candidate 16 changed the same field
on opening in step 2. The checks were corrected to allow that field and to compare step 4 with step 3, and the kept
state was judged again (`rt.py --check-only`). Step 4 wrote nothing.

## 5. The "Not done" and "Not verified" lists of d6-gainmap.md

| Item | Blocks offering the choice? |
| --- | --- |
| Any HDR screen | No longer open in that form: the owner looked and said it looked good; a recheck tonight is promised. The root's question |
| Safari, Firefox, Android, Windows Photos not run | No (ARGUED): a viewer that ignores the map shows the base, which is the SDR export's picture; a malformed `tmap` makes libavif and Edge refuse the image, and the strict checker guards every payload the export writes |
| Gamma 4 and the identity-matrix map in other viewers | No: gamma is 1 since round 3. The 10-bit identity-matrix map in other viewers stays UNVERIFIED; the fallback is the SDR base |
| Timings, desktop | Done: rule 51 timing 2026-12-15; the desktop built and reviewed |
| The closed loop | No: ruled, only if the owner sees a shadow defect |
| The rule 56 sidecars | Done (round 4), round trip above |
| The station's batch never clicked by hand | No: `export-ticked` runs the button's path (round 5 and the review's final read) |
| Timing limits: arms not rerun with the switch off; a different SHA-256 per export | Done here: section 1 ran with `off`; the difference is the time of writing |
| The site drops the map; libraries that re-encode drop it | No: the owner's site pipeline is out of scope; the download keeps the file |
| The desktop's SDR export differs from the command line's (review, up to 83 codes) | No: before this lane; each path's one-file base equals its own SDR export |

Found here, not a blocker: the station's time estimate counts a one-file export as an SDR plus an HDR export.
That is 14 to 33 % above the measured time (ARGUED from the timing's ratios: the one file takes 0.75 to
0.88 of the pair; corrected by candidate 17's integration, which first read 12 to 25 % here); it errs long.
Not changed.

## 6. Checks

| Command | Result |
| --- | --- |
| `python scripts/check-defaults.py` | exit 1 on the branch, and exit 1 for main's script on the same crates; the outputs differ only in the `STREHL_GAIN_MAP` line (`results/check-defaults.txt`). The 14 undeclared switches and the partition failure were there before |
| `cargo fmt -p strehl-edit -- --check` | exit 0 |
| `cargo fmt -p strehl-ui -- --check` | exit 1 at 329237be0 (one call over six lines), exit 0 at dfc80195b |
| `rustfmt --edition 2024 --check crates/strehl-cli/src/develop_cmd.rs` | exit 0 |
| `cargo test --locked -p strehl-edit` | exit 0; 255 passed, 0 failed, 4 ignored; "Compiling strehl-edit" seen |
| `cargo test --locked -p strehl-ui` | exit 0; 1903 passed, 0 failed, 61 ignored; "Compiling strehl-ui" seen |
| `cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings` | exit 0; "Checking strehl-edit" seen |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0; "Compiling strehl-ui" seen (its build script; the lint pass runs under that line) |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | exit 101: 8 errors in the library, 33 with the test targets, none in `develop_cmd.rs` (they are in `image_out.rs`, `merge_cmd.rs` and others). The d6-gainmap record found the same counts on the untouched crate |

All ran with `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-tables-only debug information and every `STREHL_*`
unset, so the tests ran at the new default.

## Not done

- No installed build was changed; the switch-on waits for the owner's yes to the cost.
- No timing was run (the timings exist).
- `README.md` and `crates/strehl-ui/README.md` list no export switch, so they were not changed. The frontier
  proposal's table (row 50, "`STREHL_GAIN_MAP` (off)") and the README of this folder are the root's records and were
  not edited.

## Scratch

`C:\strehl-scratch\impl\gain-map-on\` held the copied builds, the run copies (about 2 GB), the workspaces, the
exports and the screenshots. Under rule 58 the exports are replaced by their commands (the scripts), the build
identities above and the files' SHA-256 (`results/ident-<arm>.json`). The scratch folder and the worktree's
`target` were deleted at the end.
