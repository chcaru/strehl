# Quality hunt of 2026-12-18: what is on main and what stayed on the branches

The round's deliverable is the log,
[docs/proposals/2026-12-quality-hunt-log.md](../../docs/proposals/2026-12-quality-hunt-log.md). The
brief is [README.md](README.md). This folder holds the lanes' and the reviews' records, brought in by
lane `qh-log` from each branch's head (lane files from the lane's branch, `reviews/` from the reviewer's
branch). Every branch is pushed to the public remote as `frontier-impl/<lane>`.

## On main (this folder)

| Record | From branch at head | What came in |
| --- | --- | --- |
| [qh-ground.md](qh-ground.md), `qh-ground/` | `impl/qh-ground` 5e434d258 | the known-ground map and its seven source maps |
| [qh-atlas.md](qh-atlas.md), `qh-atlas/` | `impl/qh-atlas` bbd9f8ffa | record, scripts, tables, owner pairs |
| [qh-raw.md](qh-raw.md), `qh-raw/` | `impl/qh-raw` aafb59bad | record, scripts, tables, owner pair |
| [qh-code.md](qh-code.md), `qh-code/` | `impl/qh-code` 1a57b0bde | record (three passes), scripts, tables |
| [qh-export.md](qh-export.md), `qh-export/` | `impl/qh-export` e1a2c15dc | record, scripts, results, presets used |
| [qh-compute.md](qh-compute.md), `qh-compute/` | `impl/qh-compute` b26f5b6cc | record, scripts, results |
| [qh-capture.md](qh-capture.md), `qh-capture/` | `impl/qh-capture` 6010b3569 | record (three passes), scripts, tables, owner pairs |
| [qh-ux.md](qh-ux.md), `qh-ux/` | `impl/qh-ux` 9430fc233 | record (two passes), scripts, tables |
| [qh-depth.md](qh-depth.md), `qh-depth/` | `impl/qh-depth` 31c279efe | record, scripts, results, products (stereo pairs, wiggles) |
| [qh-shadow.md](qh-shadow.md), `qh-shadow/` | `impl/qh-shadow` cfa6b28fd | record, scripts, results, owner pairs |
| [rig-night11.md](rig-night11.md), `rig-night11/` | `impl/rig-night11` 338cd8535 | record, capture index, logs, live views |
| [reviews/qh-atlas.md](reviews/qh-atlas.md), `reviews/qh-atlas/` | `impl/qh-review-atlas` b7fa7a7bc | review, scripts, tables, owner pairs |
| [reviews/qh-raw.md](reviews/qh-raw.md), `reviews/qh-raw/` | `impl/qh-review-raw` 5ad8e0c77 | review, scripts, outputs |
| [reviews/qh-code.md](reviews/qh-code.md), `reviews/qh-code/` | `impl/qh-review-code` 5c4ef91d8 | review (two looks), scripts, outputs, owner pairs |
| [reviews/qh-export.md](reviews/qh-export.md), `reviews/qh-export/` | `impl/qh-review-export` 4ca1e3895 | review, scripts, results, owner pairs |
| [reviews/qh-compute.md](reviews/qh-compute.md), `reviews/qh-compute/` | `impl/qh-review-compute` bad988424 | review, scripts, results, owner pairs |
| [reviews/qh-capture.md](reviews/qh-capture.md), `reviews/qh-capture/` | `impl/qh-review-capture` 49fb31238 | review (three looks), scripts, outputs, owner pairs |
| [reviews/qh-ux.md](reviews/qh-ux.md), `reviews/qh-ux/` | `impl/qh-review-ux` 03006e1a5 | review (two looks), scripts, tables |
| [reviews/qh-depth.md](reviews/qh-depth.md), `reviews/qh-depth/` | `impl/qh-review-depth` e7ca59543 | review, scripts, results, products |
| [reviews/qh-shadow.md](reviews/qh-shadow.md), `reviews/qh-shadow/` | `impl/qh-review-shadow` 7521e8964 | review, scripts, results, owner pairs |

The rule used: Markdown records, `captions.txt`, every `owner-pairs/` and `products/` folder, and
scripts and text tables of 300 KB or less; nothing over 2 MB. About 35 MB in 908 files.

## Left on the branches

- **Crops and images outside `owner-pairs/` and `products/`** (about 59 MB in all): `crops/` of
  qh-atlas, qh-compute, qh-depth, qh-export and qh-shadow (and PNGs in `qh-shadow/results/`); qh-code's
  PNGs in `qh-code/`; the c19
  screenshot crops of qh-ux; and the reviews' crops (`reviews/qh-code/c2/`, `c5/`, `ladder/`, `second/`;
  `reviews/qh-export/crops/`; `reviews/qh-compute/crops/`; `reviews/qh-depth/crops/`;
  `reviews/qh-shadow/crops/`; `reviews/qh-raw/*.png`; `reviews/qh-atlas/crops/`;
  `reviews/qh-capture/out/*.png`; `reviews/qh-ux/*.png`). Links to them inside the records resolve on
  their branches, not here.
- **Binary arrays:** `qh-depth/*.npy` (two) and `reviews/qh-compute/results/*.npz` (two).
- **Product code, never merged:** `impl/qh-code` (ignored failing-input tests in
  `crates/strehl-edit/src/qh-code-tests.rs` and `colour-carry.rs`; the default-off
  `STREHL_GLINT_LAYER_SCALE_LOG2` in `glint-layer.rs`); `impl/qh-review-code` (the review harness
  `crates/strehl-edit/src/qh-review-code-tests.rs`); `impl/qh-review-raw` (`qhr_gain_fallback` in
  `crates/strehl-cli/src/pixel-shift-offsets.rs`); `impl/qh-export` and `impl/qh-review-export`
  (`crates/strehl-edit/examples/qh-export-probe.rs`); `impl/qh-shadow` and `impl/qh-review-shadow` (the
  default-off experiment switch `STREHL_RESTORE_DOMAIN` in
  `crates/strehl-cli/src/merge_cmd/optical-restore.rs`).
- **Rig scripts:** `impl/rig-night11` keeps the night's scripts under
  `experiments/frontier-impl-2026-12-10/rig-night/` (`d11deadman.py`, `d11sets.py`, `d11chain.py`,
  `d11watch.py`).

Captures and renders were never in git: night 11's captures are in
`C:\strehl-scratch\impl\rig\caps\night11\` and each lane's "Kept on disk" section says what its scratch
still holds.
