# Root timings and checks, fix round 2026-12-09

- `quiet_slot_ground.py`: the finish lane's slot with the smoothness A/B on
  `STREHL_GROUND_REGION` (off vs robust); `results/quiet.jsonl` and `results/smooth-*.log`.
- `../edges/timing.py` (run as recorded in edges.md): `results/edges-results.jsonl`
  (rows from 04:41 on are this run; earlier rows are the discarded 02:22 attempt).
- `micro-hdr-gamut.rs.txt`, `micro-lanczos-clamp.rs.txt`: temporary `#[ignore]` tests appended
  to `strehl-edit/src/avif.rs` and `resample.rs`, run with
  `cargo test --release -p strehl-edit --lib root_timing_2026_12_09 -- --ignored --nocapture
  --test-threads 1`, then removed; output `results/micro.log`.
- `s650_identity.py`: one render of s650 under the slot's environment with the new build, used
  for the pixel identity of the ground flip (decoded pixels; the TIFF's build string differs).

Summary and numbers: [../README.md](../README.md#outcome-root-2026-12-09-0600).
