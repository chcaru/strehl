# Fix round 2: Pi deploy and an overexposed second capture (2026-12-09 afternoon)

**Status:** done, author-run; no independent review. Owner, 14:10: "yes, please update the Pi now.
work on the not done yet. can you over expose the current subject?"

## 1. Pi deploy (VERIFIED)

Source `git archive badd93649` (crates, tools, third-party, the workspace files), cross-built in WSL
as root (aarch64-unknown-linux-gnu, private target dir; exit 0, **Compiling strehl-capture**, readelf
ELF64 AArch64). The outline lane's `cargo test --locked -p strehl-capture` on main passed
([outline.md](outline.md)). Installed with [pi-deploy/deploy.py](pi-deploy/deploy.py) at 14:15:

| Binary | sha256 installed |
| --- | --- |
| `strehl-capture-headless` | `26ec5d13c81ab12df8f03ae5365d4352216129d2454bb6908bc40be81887ce19` |
| `strehl-sony-ptp` | `adfa3d529ab92e69a7107149e9000762fc4f38de1bc8a1b91c5c0d4da2d8e898` (unchanged) |

Backup `/root/strehl-before-night-capture-1796854532`. The controller state as found (14:14,
[pi-deploy/found.json](pi-deploy/found.json)) was put back: error correction at once
(`restore.py ec`), the rest with the camera on after the capture (`overexpose/night.py restore`, then
`safe`). `restore.py check` after the camera was off: every row OK (step 8, highlight groups, subject
outline, box, error correction on with 2 retakes, managed power on, marks unset). Camera and lamp off
(read from the plugs, 14:35:47). The heater was not touched.

## 2. Desktop: the host's `subject_left_out` event (VERIFIED)

`68e3b4919`: the Stack station's capture events list "The subject outline (drawn at focus N) belongs
to another framing and was left out; the stack finds the subject itself" as a note. Test
`a_left_out_outline_is_noted_once` (`cargo test --locked -p strehl-ui run_events`: 6 passed,
**Compiling strehl-ui**); clippy `-D warnings` exit 0; fmt clean. Installed as
`desktop-ea130a7a71713bb2` (receiver restarted from the install, listening on 8789); backup
`Strehl-backup-20261209-pre-runevents` (the oldest backup, pre-ground-ui, deleted).

## 3. The overexposed capture (MEASURED)

The subject on the stage was still the PLA print and razor blade (E1's), so this is a second exposure
condition, not a second subject. Scripts: [overexpose/](overexpose/) (the rig lane's `night.py`,
`rigx.py` with scratch `C:\strehl-scratch\sw\rig2`, an `e2` op that takes the base code; the
highlights lane's `render.py`, `summarise.py`, `make_arm_a.py` with this capture's codes).

- Meter (one test RAW at 62740, 0.4 s ISO 800 f/8; deleted): green p50 0.06, p99 0.48, p99.9 0.97 of
  the clip; at x4, 4.2 % of green photosites over the clip.
- **Capture** `D:\StrehlCaptures\stack-1796854665711-8919` (kept, 15 GB): f/8 ISO 800, 62630..62855
  step 15, 16 planes, four-shot; per plane a 1.6 s base, then 0.4 s and 1/40 s groups (48 groups,
  192 RAWs). The host waited 10.4 min for warm-up first (0.94 -> 0.2 px/min, rule of 2026-12-07);
  the stack itself took 5 min. Error correction switched itself off at the first group, "no check from
  the PC within 15 s", as in M1 and E1: the checks come from a desktop Capture window and none was
  open (ARGUED from `strehl-capture/src/worker.rs` and `receiver.rs`).
- **Arm A** is an isolated copy with the 0.4 s group as base and 1/40 s its tier (`make_arm_a.py`).
- **Renders:** the installed CLI (desktop-39abbbac2b1bdffb, which carries `STREHL_RESTORE_CLIP=step`),
  the desktop's settings, `--master`, about 35 s each. No timings taken.

| arm | master sha256 | fusion | tiles near clipping | restoration | tone (linear) |
| --- | --- | --- | --- | --- | --- |
| B, 1.6 s base, `step` (default) | `6497e5a6...` | 11 planes fused, **5 refused** | 200/200 | **NOT applied** | black 0.0164, white 4.649 |
| B, `STREHL_RESTORE_CLIP=base` | `6497e5a6...` (same bytes) | same | 200/200 | not applied | same |
| A, 0.4 s base, `step` | `6ce54aa8...` | all fused | 127/200 | applied: G MTF at 0.3 cy/px 0.12 -> 0.39 (target 0.42) | black 0.00385, white 1.277 |
| A, `base` | `6ce54aa8...` (same bytes) | same | 127/200 | same | same |

Summaries: [overexpose/results/summaries.txt](overexpose/results/summaries.txt).

**Why the fix did not fire (VERIFIED by reading).** Planes 1, 4, 6, 7 and 8 failed the hand-over gate:
the 1.6 s base and the 0.4 s group read 1.032-1.039 (planes 1, 4, 6, 8) and 0.931 (plane 7) after the
measured ratio (limit 1 +- 0.03), so those planes are the base exposure alone. `fused_ceilings()`
(`highlight-fusion.rs` `ceilings_of`) returns only the base's ceiling when **any** plane was refused,
so `step` has nothing to step to and every tile is near clipping at the base's range. E1 (0.4 s base,
ISO 3200) had no refused plane (hand-over 0.985-1.000), so the fix fired there.

**What it means.**
- Tone holds: B's white is 4.65 against A's x 4 = 5.11 (0.14 stop lower); the tone fix of the
  morning is not needed for this.
- Raising the base exposure is still not safe to ship: at a 1.6 s base on this rig a third of the
  planes disagree with their 0.4 s group by 3-7 %, and then the overexposed stack loses restoration
  entirely (A's G transfer at 0.3 cy/px 0.39 restored against B's 0.12 unrestored; B's system MTF not
  measured since no tile was usable).
- Why 1.6 s and 0.4 s disagree is not known (UNVERIFIED: sway beyond the 1 s measured by R2, lamp
  drift, sensor response near the clip).
- Two candidate fixes, neither built: (1) test each plane's tiles at that plane's own ceiling, so one
  refused plane does not block the rest; (2) find why long bases fail the gate (a sway or flicker
  check at 1.6 s against 0.4 s, single shots, same plane).

Scratch: the arm A copy and render outputs deleted after the summaries were taken; the capture kept
on D: for the next step.

## Fix 1: a refused plane holds only its own tiles (evening, owner "yeah, sounds good")

**Change.** `highlight_fusion::fused_ceilings_by_frame` returns the fused ceilings computed as if no
plane were refused, plus the stack frames whose plane was refused (`CompanionRef::base_index`). The
restoration's clipping test (`optical-restore.rs` `near_clip` / `tile_levels`) holds a tile at the
base's range only when a refused frame lies within its two reference frames widened by one frame
either side (`BLOCK_RADIUS`, ARGUED: the merged samples of an in-focus tile come mostly from the
frames in focus there). Every other tile takes `step` as before. A held tile still counts towards
`MIN_TILES` if it is cool at the base's range. Nothing else reads the new function: tone and the
develop ceiling keep `fused_ceilings` / `ceiling_factor` unchanged.

**Checks (MEASURED).** Release CLI built from f6cdfe02d plus this change, the lane's `render.py`
with the desktop's settings, `--master`:

| arm | master sha256 | tiles near clipping | restoration |
| --- | --- | --- | --- |
| B, 1.6 s base, fixed CLI | `ad7f9171...` | 114/200 (82 held at the base's range beside planes 1, 4, 6, 7, 8) | **applied**, 86 tiles: G MTF at 0.3 cy/px 0.11 -> 0.39 (target 0.42); R 0.06 -> 0.25, B 0.17 -> 0.38 |
| B, `STREHL_OPTICAL_RESTORE=off`, fixed CLI | `394afd46...` | - | off |
| B, `STREHL_OPTICAL_RESTORE=off`, installed CLI | `394afd46...` (same) | - | off |
| E1 (no refused plane), installed CLI | `d53c9a0f...` | 125/200 | applied, 75 tiles |
| E1, fixed CLI | `d53c9a0f...` (same bytes) | 125/200 | same |

- With no refused plane the change is byte-neutral (E1 master identical; the sRGB results differ only
  in the TIFF `Software` tag, pixels compared equal with tifffile, also for B off).
- B's restored G transfer (0.11 -> 0.39) matches arm A's (0.4 s base, 0.12 -> 0.39).
- **Caveat (later that evening, `handover.md`):** on this capture the restoration's one-aperture
  cutoff fit did not fit its reference spectra in any arm (relative residual B 0.119, A 0.176; every
  other fit on record 0.0003-0.028). The 0.400 green cutoff above was accepted only because the check
  then ignored the residual; it happened to sit near green's own fit (0.428). Since `handover.md` a
  fit over 0.05 is not used and green's own fit is.
- Native 400 px crops, off against restored, same transform (`C:/strehl-scratch/sw/rig2-render/crops`,
  deleted after viewing): detail crop at (5272, 1048) sharper speckle texture and razor edge; the
  brightest ridge at (3544, 1048) shows no ringing, halo or colour fringe.
- Unit test `a_refused_plane_holds_only_its_own_tiles_at_the_base` (held tiles exactly those whose
  window holds the refused frame; nothing refused = `clip_level` bit for bit; all refused = the last
  ceiling for the rest; `base` holds every tile). `cargo test -p strehl-cli --lib`: 517 passed,
  8 failed, all 8 private-corpus / experiment-environment tests untouched by this change; clippy's
  `-D warnings` errors are all in files this change does not touch.
- Cost (ARGUED, not timed): one extra clipping scan of the held tiles at the base's range, and a
  look-up of at most 16 frame indices per tile. On a stack with nothing refused the path is the old one.

**Still open.** Why a 1.6 s base disagrees with its 0.4 s group on a third of the planes (candidate 2),
for a rig night.
