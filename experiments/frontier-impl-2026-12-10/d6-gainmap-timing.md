# Lane d6-gainmap: rule 51 export timing of "Both in one file" (2026-12-15)

The timing lane ran the lane's round 5 timing script in the root's quiet window, 15:13 to 15:40. All 36 runs
completed. No product code was changed.

## What was timed

- **Build:** candidate 14 as packaged, `C:\strehl-scratch\impl\integration\c14\package\Strehl.exe`
  (`desktop-d8ec74bdbf584e08`). The script hashed the binary at start: SHA-256 `e55a9250...64c6c3`, the same as
  the package manifest. Not the owner's installed copy.
- **Path:** the desktop's export station, the path the owner uses. Each run is a fresh headless desktop through
  `scripts/strehl-control.py` with one ticked preset, driven by `export-ticked`. Every run had a scratch
  `LOCALAPPDATA`, catalog, presets and dead-end `--capture-settings`, all under `C:\strehl-scratch\impl\d6-timing\`.
- **Arms:**
  - `both`: the preset marked "Both in one file" (the gain-map AVIF);
  - `hdr`: the same preset unmarked, which writes today's HDR file;
  - `sdr`: the sRGB SDR twin of the same preset, unmarked (added by this lane; see the changes below).
  `STREHL_GAIN_MAP=on` for every arm. Other `STREHL_*` variables were stripped.
- **Sizes:** full (quality 100, speed 6, no resize) and Web (the owner's recorded Web preset: quality 100,
  speed 0, Mitchell to 2546 px, sharpening 0.5 / 0.8 / 0.016).
- **Photographs:** scratch copies of the harlequin (typical) and the moth (the largest export). The owner's two run
  folders were only read; nothing new appeared in them (checked after the run).
- **Runs:** three of each cell. Arms in a Latin square per photograph and size: run 1 both, hdr, sdr; run 2 hdr,
  sdr, both; run 3 sdr, both, hdr. Full size ran first.
- **Measures, per run:**
  - `wall_s`: from just before the request to the written file's last-modified time;
  - the desktop's private bytes and working set, sampled every 0.25 s from just before the request to the batch's
    end: maximum (`*_max`) and rise over the level before the request (`*_rise`);
  - output bytes and SHA-256.

## Command

```powershell
$t = 'C:\strehl-scratch\impl\wt\d6-timing\experiments\frontier-impl-2026-12-10\d6-gainmap-timing\timing.py'
python -I $t C:\strehl-scratch\impl\integration\c14\package\Strehl.exe C:\strehl-scratch\impl\d6-timing\work --runs 3 --until 16:08 *> C:\strehl-scratch\impl\d6-timing\run.log
# exit 0; 36 of 36 runs complete; no stop
python -I experiments\frontier-impl-2026-12-10\d6-gainmap-timing\summarise.py experiments\frontier-impl-2026-12-10\d6-gainmap-timing\timing.json
```

The raw results are `d6-gainmap-timing/timing.json` beside this file.

## Results (MEASURED)

Wall time is the median of three runs, with the range. Memory is the largest of the three runs. GB is 10^9 bytes.

| Size | Photograph | Arm | Wall median (s) | Range (s) | Private max (GB) | Private rise (GB) | Working set max (GB) | Working set rise (GB) | File bytes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full | harlequin | both | 27.33 | 27.23 to 31.46 | 6.27 | 4.81 | 5.89 | 4.49 | 49,767,371 |
| full | harlequin | hdr | 19.86 | 19.81 to 20.76 | 4.54 | 3.55 | 4.02 | 3.13 | 38,602,965 |
| full | harlequin | sdr | 16.51 | 16.36 to 16.54 | 4.71 | 3.78 | 4.16 | 3.30 | 40,756,917 |
| full | moth | both | 45.92 | 45.89 to 46.47 | 6.53 | 4.87 | 6.05 | 4.45 | 111,147,552 |
| full | moth | hdr | 28.54 | 28.52 to 28.64 | 4.62 | 2.97 | 4.12 | 2.51 | 75,616,940 |
| full | moth | sdr | 25.44 | 25.42 to 25.74 | 4.74 | 3.09 | 4.20 | 2.60 | 81,469,802 |
| Web | harlequin | both | 58.55 | 57.16 to 58.69 | 3.51 | 2.42 | 2.99 | 2.08 | 6,415,452 |
| Web | harlequin | hdr | 34.77 | 34.30 to 34.83 | 3.24 | 2.31 | 3.00 | 2.13 | 4,095,305 |
| Web | harlequin | sdr | 37.22 | 36.80 to 37.39 | 3.36 | 1.88 | 2.98 | 1.57 | 4,533,595 |
| Web | moth | both | 63.12 | 62.81 to 63.52 | 3.43 | 1.77 | 2.88 | 1.27 | 12,548,752 |
| Web | moth | hdr | 35.83 | 35.72 to 36.22 | 2.90 | 1.24 | 2.65 | 1.05 | 7,711,051 |
| Web | moth | sdr | 36.07 | 35.41 to 36.59 | 3.24 | 1.59 | 2.89 | 1.29 | 8,798,070 |

The cost of "Both in one file", from the medians:

| Size | Photograph | Against SDR | Against HDR | Against SDR and HDR exported separately |
| --- | --- | --- | --- | --- |
| full | harlequin | +10.82 s (1.66x) | +7.47 s (1.38x) | -9.04 s (0.75x) |
| full | moth | +20.48 s (1.81x) | +17.38 s (1.61x) | -8.06 s (0.85x) |
| Web | harlequin | +21.33 s (1.57x) | +23.78 s (1.68x) | -13.44 s (0.81x) |
| Web | moth | +27.05 s (1.75x) | +27.29 s (1.76x) | -8.78 s (0.88x) |

Plain reading:
- One "Both" file costs 1.6 to 1.8 times one SDR file. It is 12 to 25 % quicker than writing the SDR file and the
  HDR file one after the other (DERIVED: the separate sum is of two separate runs, not one two-preset batch).
- At full size, "Both" peaks about 1.5 to 1.8 GB higher in private bytes than either plain file (6.27 and 6.53 GB
  against 4.54 to 4.74 GB). At Web size the extra peak is small: 0.15 to 0.19 GB over SDR.
- The spread over three runs is under 1 s in every cell but one. The harlequin's first full-size "Both" run took
  31.46 s against 27.33 and 27.23 s. It was the first run of the session, just after the photograph was copied
  (host CPU 8.3 % before it); the median does not use it.

## Host load (MEASURED)

- The root's idle probe ran before every run. First line `idle_s=19,828 wow=0 cpu_load=3 time=15:13`, last
  `idle_s=21,372 wow=0 cpu_load=1 time=15:39`. `idle_s` never fell below 19,828; `wow` was 0 throughout.
  `cpu_load` before runs ranged 0 to 13 %, median 2 %.
- The script's own probe (CPU over 1 s before each run) read 0.0 to 8.3 %, the two highest (7.9 and 8.3 %) just
  after copying a photograph. Free memory was 34.7 to 35.8 GB.
- Before the run: no `cargo`, `rustc` or `link` process; no other lane was building, so no wait was needed. The
  heaviest current users were this session's PowerShell, the system and the Claude client, all a few percent. The
  owner's installed desktop (pid 78676) was running and used 0.00 CPU seconds over 5 s; it was not touched.
- No cell is untrustworthy for load.

## Limits

- The `hdr` and `sdr` arms ran with the switch on, with unmarked presets. They were not rerun with
  `STREHL_GAIN_MAP` off. The lane's test and reviews verified that an unmarked preset writes today's HDR file byte
  for byte with the switch on (VERIFIED there, not here). Off, the switch costs nothing by construction (ARGUED).
- Every repeat of a cell wrote the same number of bytes but a different SHA-256. Something in the file changes per
  export, probably a time stamp in the metadata (UNVERIFIED; not looked into).
- Peaks shorter than 0.25 s can be missed. Every run took at least 66 memory samples.
- One build, one machine, two photographs. The fold is not involved, so GPU and CPU fold arms do not apply.

## Changes made to the lane's script

The scripts were copied into `d6-gainmap-timing/` and changed there; the round 5 originals are untouched. The
measurement per run is unchanged.

- `batch.py`: `HELPER` pointed at `C:\strehl-scratch\impl\wt\d6-gainmap\scripts\strehl-control.py`. It now points at
  the same file in this lane's worktree (main f80dbdd37). The two files are identical apart from line endings.
- `timing.py`:
  - **Bug fix:** `B.Desk` opens `WORK\run`, but this script copies each photograph to `WORK\run-<photograph>`. The
    launch would have opened a folder that does not exist. Fix: `d.run = run` after constructing the desktop.
  - **SDR arm:** the root asked for "Both" against SDR as well as HDR. An `sdr` arm uses `B.sdr(settings)`, the
    sRGB SDR twin `batch.py` already defines, unmarked.
  - **Order:** three arms in a Latin square in place of ABBA; full size before Web, so a short window would keep
    the full-size cells.
  - **Stops:** before each run, the root's `idle.ps1` runs and its line is kept in the cell. The script stops
    before a run if `idle_s` < 300 or `wow` = 1, after the `--until` start deadline, or if `WORK\stop` exists. A
    stop is logged under `stops`. None fired.
- `summarise.py` (new) prints the tables above from `timing.json`.
- The full diff against the round 5 scripts is `d6-gainmap-timing/scripts.diff`.

## Clean-up

The scratch folder `C:\strehl-scratch\impl\d6-timing\` (1.9 GB: the two photograph copies, session folders,
scratch state) was deleted after the run.
