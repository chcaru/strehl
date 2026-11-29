# U63 smoothness harness (2026-11-28)

Survey item U63 ([improvement opportunities](../../docs/proposals/2026-11-improvement-opportunities.md)):
smoothness had no end-to-end measure. The existing `frame_performance` snapshot (CPU time of
`App::update` and eframe's previous-frame CPU, used by `scripts/check-display-performance.py`
and `experiments/desktop-studio-2-impl/p2-desktop-measure.py`) excludes input, presentation and
the renderer's stages. This harness adds scripted input and per-frame stage times from input to
frame out, and a gate. Usage is in
[docs/desktop-control.md](../../docs/desktop-control.md#measure-smoothness-input-to-frame-out-traces-u63).

## What was built

- `crates/strehl-ui/src/frame-trace.rs` (tests in `frame-trace-tests.rs`). The launch options
  `--input-script SCRIPT.json --frame-trace OUT.json`, beside `--screenshot` or
  `--offscreen-screenshot`. Once the screenshot's readiness holds, the desktop plays the script
  into its own egui raw input. The script is pointer moves, presses and wheel notches on a fixed
  time grid, aimed at named targets (`scrub`, `photo`) that the Stack station (depth rail,
  photograph) and Capture's plane view (plane strip, plane picture) report each frame. The
  desktop records every frame, writes the JSON, then takes the screenshot and exits. Without the
  options the app holds `None`; target marks cost one relaxed atomic load; the painter observer
  is not installed.
- `third-party/egui-wgpu`: an opt-in `WgpuConfiguration::paint_observer` reports a native
  paint's stage instants after `present()` (paint start, upload written, swapchain acquired,
  submit returned, present returned, texture bytes) and the surface. `strehl.patch` was
  regenerated (round trip against the published 0.33.3 package checked) and
  `STREHL-PATCH.md` updated.
- On Windows DX12 the observer reads the swapchain's `GetLastPresentCount` and
  `GetFrameStatistics`. It maps the statistics' `SyncQPCTime` (the vblank DXGI reports for a
  present count) to the trace clock and attaches it to the frame with that present count
  (`scanout_ms`).
- Offscreen (`app-offscreen.rs`): a traced run paints on a fixed 60 Hz grid and waits for the
  GPU to finish each frame's submission (`gpu_done_ms`); the deadline is 240 s.
- `STREHL_FRAME_TRACE_DELAY_MS` (test only, declared in `scripts/check-defaults.py`): a
  per-update sleep while a trace runs, the input made to fail the gate.
- `scripts/check-smoothness.py` (`run`, `summarize`, `compare`) with
  `scripts/test-check-smoothness.py`. `scripts/strehl-control.py screenshot` forwards
  `--input-script`/`--frame-trace` and allows 250 s for a traced render. `run` reuses
  `check-display-performance.py`'s isolated copy of a saved render, after normalising the
  catalog's `\\?\` paths.

## What "input-to-photon" means here, and what it does not cover

- `latency`: the scheduled time of the oldest scripted event a frame consumed, to **frame out**.
  In a native window frame out is `present()` returning. Offscreen it is the GPU finishing the
  frame's submission (there is no surface).
- `latency_scanout` (native window, DX12, when Windows reports it): to the vblank in DXGI's frame
  statistics for that present. This is the closest the code gets to photons.
- Not covered: the mouse, driver and OS input path before an event exists (the script's events
  are made in-process); the compositor, monitor processing and pixel response after the vblank;
  photograph detail tiles that arrive in later frames (the frame reflecting an input may show a
  coarser tier); GPU execution time in a window (the CPU does not wait for it there).
- Stage attribution per frame: `wait` (input to frame begin), `poll` (worker results taken in
  `update`: decodes, textures, engine events), `update` (layout and the app's paint), `tessellate`,
  `upload` (egui texture deltas and buffers; bytes recorded), `acquire` (swapchain/vsync wait),
  `submit`, `present` or `gpu`, `scanout`. A spike (frame time over 16.7 ms or latency over
  33 ms) is charged to its longest stage. Decode work on worker threads shows only through
  `poll` and `upload`. The photograph presenter's off-thread uploads are not timed.

## Gate

`compare BASE NEW` fails (exit 1) when any phase's p95 or p99 of `latency`, `frame_time` or
`interval` exceeds `base * (1 + 0.10) + 1.0 ms`, and on `latency_scanout` when both runs cover
at least 90 % of input frames. It refuses (exit 2) a different mode, script or canvas size, or
an invalid phase (missed target, unplayed events, fewer than 5 input frames). The 10 % + 1 ms
tolerance is a starting value, not a calibrated one.

## Tests (VERIFIED)

- `cargo test --locked -p strehl-ui`: 1620 passed, 0 failed, 57 ignored (run three times, same
  result). The trace tests cover schedule expansion, refusal of bad scripts and delay values,
  pressed scrubs, injection at targets, missing targets, poll and update times, the join of paint
  reports by frame and of DXGI scanout by present count, draining, a single write and a refused
  overwrite.
- `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`: clean (it was
  clean before). `cargo fmt -p strehl-ui -- --check`: clean.
- `python scripts/test-check-smoothness.py`: 13 tests OK. They cover percentiles, per-phase
  metrics in both modes, scanout coverage, spike charging, invalid phases, the gate passing on
  identical and within-tolerance runs, failing on a 10 ms per-frame delay, scanout gating, refusing
  incomparable results, and the command line's exit 1.
- `python scripts/check-defaults.py`: 0 undeclared switches. It still fails only on the
  pre-existing `STREHL_RESTORE` quality row.

## Smoke run: plumbing only, NOT evidence

The owner was gaming on this PC throughout. These numbers show that the plumbing works and the
gate trips. They say nothing about the desktop's smoothness.

Build: release `strehl-ui.exe` of the working tree (this commit's parent plus this change, and
another lane's uncommitted `strehl-cli`/`strehl-core` edits), sha256 `773be5ae...`. Offscreen,
Dx12, 1680x1050, `--capture-fixture flight` (Capture's synthetic in-flight state), default
capture script: drag-scrub 240 moves 8 ms apart, 16 wheel notches in and 8 out 40 ms apart,
pan loop 240 moves 8 ms apart, 600 ms settle each. Every phase hit its target (242, 25, 243
events played). The end screenshot shows the plane view zoomed.

```text
python scripts/check-smoothness.py run --exe C:\strehl-scratch\u63\bin\Strehl.exe --capture-fixture flight --out C:\strehl-scratch\u63\smoke-base
mode offscreen (frame out = gpu_done_ms), build development, test delay 0.0 ms
phase    metric               n      p50      p95      p99      max  >16.7   >33
scrub    latency            116    15.47    20.03    21.76    28.30     40     0
scrub    frame_time         151     2.56     5.83     7.64    14.89      0     0
scrub    interval           115    16.80    19.12    20.82    30.07     61     0
zoom     latency             25    10.56    19.28    23.06    23.06      5     0
zoom     frame_time          94     2.62     6.32     9.77     9.77      0     0
pan      latency            117    15.96    19.81    20.39    22.58     46     0
pan      frame_time         152     2.57     6.35     7.22     8.03      0     0
pan      interval           116    16.67    20.20    21.47    22.21     59     0
```

Offscreen latency is dominated by the wait for the next 60 Hz grid tick (an event waits up to
one frame), as it would be in a vsync-paced window.

Gate on the same build:

- A second baseline run, `compare smoke-base smoke-base2`: PASS, exit 0 (all 16 p95/p99 rows
  within the limits).
- `--delay-ms 30`: FAIL, exit 1. Every row regressed; for example scrub latency p95
  20.03 -> 83.28 ms (limit 23.03), with spikes charged to `wait` and `update`.
- `--delay-ms 3`: FAIL, exit 1. Frame time p95 regressed in every phase, for example scrub
  5.83 -> 8.84 ms (limit 7.41).

## Not done here, and a finding

- **Stack station on a saved render did not become ready offscreen.** `run --run
  outputs\strehl-1792352467252-48388-0 --catalog <owner catalog, read only>` copied the render
  to scratch and launched. The screenshot's readiness then waited 240 s on the process contacts
  (`contacts=[0, 8, ..., 129]`), and nothing was written under the scratch `source-previews`. A
  plain `strehl-control.py screenshot --open-run ... --route stack` of the same copy, with no
  trace, failed the same way in 60 s. So this predates the harness: with a fresh `LOCALAPPDATA`,
  the reopened run's source contacts never load. The sources exist on `D:` and were only read.
  The trace never started there. The saved-render path of the harness was exercised up to the
  launch, and the Capture fixture stands in until this is fixed.
- The three known spike classes are not yet reproduced: start of a long render, the zoomed
  plane view on real RAWs, and after a large export. The harness scripts scrub, zoom and pan.
  A render or export running during the script would need another phase kind or a control
  call before the run.

## Owed (on an idle PC)

1. Offscreen baseline and A/A runs on the fixture, to calibrate the tolerance (ABBA, record host
   load):
   `python scripts/check-smoothness.py run --exe <Strehl.exe> --capture-fixture flight --out C:\scratch\u63-a1`
   (then `-b1`, `-b2`, `-a2`), followed by `compare` on each pair.
2. The real-window run. It opens a visible window; do not move the mouse over it:
   `python scripts/check-smoothness.py run --exe <Strehl.exe> --capture-fixture flight --window --out C:\scratch\u63-window-a1`.
   Check in `trace.json` that `presented_ms`, `acquired_ms` and `present_count` are filled. Check
   whether `scanout_ms` is (DXGI frame statistics on a flip-model windowed swapchain), and its
   coverage in the summary.
3. The Stack station on a saved render once its offscreen readiness with a fresh
   `LOCALAPPDATA` is fixed:
   `python scripts/check-smoothness.py run --exe <Strehl.exe> --run <saved run> --catalog <catalog> [--window] --out C:\scratch\u63-stack-a1`.
