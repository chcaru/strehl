# Strehl on the A7CR: where the product stands

**Date:** 2026-11-28. **Written against:** `main` at `beb1009df`. The owner's installed
desktop is `desktop-f88d128f907bcfba`; the Pi runs a test build of `beb1009df`'s controller
([improvements log](../experiments/improvements-impl-2026-11-28/README.md), "Identities").
**What this is:** one page in place of reading `STATUS.md`, `OWNER-ACTIONS.md` and the
September scorecard, which describe the A7C II era and stop in September. Every line
points at the document or code it comes from. Labels as in `AGENTS.md`. Nearly every
A7CR quality number rests on one subject (the white scarab, 196 four-shot planes), is
author-run, and has had no independent review
([docs inventory](../experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md),
"Conventions").

(2026-12-13: this page stands as of 2026-11-28. What changed from 2026-12-10 to 2026-12-13, including
two new four-shot defaults and the capture holds, is in the
[frontier implementation's README](../experiments/frontier-impl-2026-12-10/README.md), "State of the
machine and the rig on 2026-12-13".)

## The rig

- Sony A7CR (firmware 2.01), FE 100mm F2.8 Macro GM OSS with a 2x converter at f/5.6,
  which is wide open with the converter; Schott KL 1500 LCD halogen lamp; camera and lamp
  on two Shelly Plug US Gen4 outlets; a Raspberry Pi 5 controls the camera over USB 3
  (5000 Mbit/s) and sends RAWs over Wi-Fi to a receiver on the PC (Ryzen 9 9950X3D,
  RTX 5090)
  ([survey](proposals/2026-11-improvement-opportunities.md) section 3;
  [capture review](../experiments/improvement-opportunities-2026-11-28/reviews/capture-review.md) A5, A6).
- Effective aperture: N_eff 13.1, MEASURED on capture 3
  ([milestone ledger](agents/milestone-ledger.md), row `a7cr-full-potential-2026-11-14`).
- The subjects are dead specimens in an indoor studio. Sway from the house still moves
  the members of a group: with the owner walking about, 7 of 16 groups failed the
  four-shot gate; with the house quiet, none (MEASURED, survey 3.7).

## The capture path

| Part | What it does now | Source |
| --- | --- | --- |
| Pi controller and bridge | `strehl-capture-headless` owns the sequence; the Rust bridge `strehl-sony-ptp` speaks Sony PTP 3. One half press fires the camera's own Pixel Shift Multi Shooting; each member is fetched as it arrives. The product bridge sets 1, 4 or 16 shots (16 refused at capture until the engine assembles it), the aperture and the pixel-shift interval from the camera's lists, and reports the lens's name and the body's firmware ([Pi capture](pi-capture.md)) | [capture review](../experiments/improvement-opportunities-2026-11-28/reviews/capture-review.md) A1, A2 |
| Focus | Absolute 16-bit lens positions, approached from one side (128 units). The lens leaves for the next plane once the group's last exposure is in the camera; the settle counts from the camera's focus-result event; the first plane after the approach settles 2000 ms | [Pi capture](pi-capture.md); `crates/strehl-capture/src/ptp.rs`, `worker.rs` |
| Transfer | 2 GiB RAM spool, at most 8 RAWs awaiting the PC, 2 uploads at once, each RAW hashed on the Pi and checked by the receiver; stored as lossless `.ARW.straw`, archive format 2 by default | [Pi capture](pi-capture.md); [native Capture](native-capture.md) |
| Capture station | The desktop's **Capture** plans and runs the stack on the host: pre-flight, live view, focus rail and marks, plan, schedule, per-plane checks | [desktop guide](../crates/strehl-ui/README.md); [native Capture](native-capture.md) |
| Calibration pass | One button: live sweep, light wait (to 150 s after the light came on), test pair, survey, read; then review and confirm. Since `beb1009df` it looks at the lens's own position before trusting a remembered plan, searches the whole travel when it finds nothing, sends its measured range to the host, and stops the host's survey on Stop | [calibration log](../experiments/capture-calibration-impl-2026-11-27/README.md); [improvements log](../experiments/improvements-impl-2026-11-28/README.md) W1, W13, W2, W3 |
| Error correction | The PC checks each four-shot group; a group that slipped is retaken later in the run, not on the spot. Off on the host until the desktop's Rig step turns it on (not persisted on the Pi) | [Pi capture](pi-capture.md); `worker.rs` (`error_correction: false`); [capture review](../experiments/improvement-opportunities-2026-11-28/reviews/capture-review.md) A7 |
| Highlight groups | A second group at a shorter shutter at chosen planes (every second plane when the Exposure step picks them) for the glints. Since `beb1009df` a shutter change does not wait for the upload queue and a highlight group pre-moves the lens | [docs inventory](../experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md) List 1; [improvements log](../experiments/improvements-impl-2026-11-28/README.md) H1, H2 |
| Managed power | Wake camera, light on, light off, camera off around each capture. Since `beb1009df` the host returns the lens to where it stood after a camera power cycle | [capture review](../experiments/improvement-opportunities-2026-11-28/reviews/capture-review.md) A7; [improvements log](../experiments/improvements-impl-2026-11-28/README.md) H10 |

## The render path

The desktop removes every inherited `STREHL_*` variable, then sets
`STREHL_PIXEL_SHIFT=remosaic` for four-shot captures and `STREHL_GPU_FOLD=auto`
(`crates/strehl-ui/src/jobs.rs`). A bare `strehl stack` on a four-shot folder does not
assemble groups: it stacks every RAW as an ordinary frame
([docs inventory](../experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md),
"Unwritten gaps" 6). The stages, as the code runs them
([engine review](../experiments/improvement-opportunities-2026-11-28/reviews/engine-review.md) section 1):

1. **Alignment** on member 1 of each group at half resolution; one similarity per pair,
   solved globally; cached as a warp map.
2. **Four-shot assembly.** Each group's members are measured (offset plus sub-photosite
   residual), compensated to first order and either assembled into measured R, G and B
   at every site or demoted to member 1 alone.
3. **Lateral color** from the `a7cr-fe100gm-2xtc` profile plus a per-capture refinement
   measured on a preview pass ([architecture](ARCHITECTURE.md), "A7CR profile").
4. **Highlight fusion** blends each plane's highlight companion near pinned sites
   ([calibration log](../experiments/capture-calibration-impl-2026-11-27/README.md) F1).
5. **The fold**: a seven-band pyramid elected on green with a measured noise gate, the
   weights shared by twelve color planes (color carry), on the GPU by default since
   2026-11-18 and bit-identical to the CPU fold ([architecture](ARCHITECTURE.md), "The GPU fold").
6. **Optical restoration** against a fitted diffraction cutoff at Detail = Safe, chroma
   smoothed at 1 px, tone placed on the subject; a 16-bit sRGB TIFF and a float linear
   master are written.

## Default-on, and built behind a switch

**On by default for four-shot stacks:** assembly with residual compensation, the group
journal, color carry, optical restoration (Safe), the lateral-color profile and its
per-capture refinement, highlight fusion when companions exist, the ensemble gate,
pooled evidence, the measured gate floor, the GPU fold, GPU frame preparation and the
device finish ([engine review](../experiments/improvement-opportunities-2026-11-28/reviews/engine-review.md) section 1).

**Built, off by default, reachable only from the command line** (the desktop strips the
variables). The table gives each one's best measurement on record, all on the scarab:

| Switch | What it does | Why it is off | Source |
| --- | --- | --- | --- |
| `STREHL_SELF_FLAT` | Flat field from the stack's own frames | Pattern share 0.485 to 0.134 (MEASURED); one subject, forces CPU preparation | [four-shot results](../experiments/a7cr-fourshot-impl-2026-11-17/results.md) item 1 |
| `STREHL_CA_COMPONENTS` | Red and blue registered by component | Fine red/blue 1.026/0.428 px to 0.077/0.048 (MEASURED); red mid band misses its bar | the same, item 8 |
| `STREHL_CHROMA_FILTER=measured` | Wiener filter of color differences | Red error 82 % to 12 % of signal (MEASURED); needs CA components, streaks unexplained | the same, item 3 |
| `STREHL_FUSION=calibrated` | Depth-guided fusion, two folds | Blue and dark-level bars missed; CPU fold only | the same, item 2 |
| `STREHL_OPTICAL_RESTORE_GATHER` | Gather kernel in the restoration model | Near null (MEASURED) | the same, item 5 |
| `STREHL_DETAIL=crisp` | Stronger restoration | Safe is the owner's default; Crisp misses on two stacks | [docs inventory](../experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md) List 1 |
| `STREHL_AXIAL_CA`, `STREHL_DEFECT` | Axial color; dust and hot pixels | Refused with assembly | the same |
| `--confidence-map`, `--focus-evidence` | Second-pass maps | A second decode of every frame | the same |
| `strehl compact` | Calibrated lossy archive | Explicit and irreversible; qualified on one stack | the same |

Under [rule 51](agents/engineering-ledger.md#rule-51) none of these can ship until it has
a fast route and timings against the GPU default; the only timings on record predate it
(341 s default, 495 s with four switches, 847 s with fusion) (survey P1). The full
switch table is in the
[engine review](../experiments/improvement-opportunities-2026-11-28/reviews/engine-review.md)
section 4.

## Measured figures

| Figure | Value | Label | Source |
| --- | --- | --- | --- |
| Later render, scarab, 196 planes, default route | 17.6-18.0 s | MEASURED | [round-3 results](../experiments/a7cr-stacking-performance-2026-11-19/implementation.md) |
| First render, same stack | 41-45 s; CPU route about 180 s; peak 30 GB private, 14 GB on the device | MEASURED earlier | [survey](proposals/2026-11-improvement-opportunities.md) section 11 |
| Capture end to photograph in the desktop | 27.7 s, empty engine cache (19 November) | MEASURED | [round-3 plan](proposals/2026-11-a7cr-stacking-performance-plan-3.md) section 5 |
| Four-shot plane at 0.6 s, error correction off | 7.3 s before pipelining, 5.65-5.69 s after (11 runs) | MEASURED | [capture results](../experiments/capture-implementation-2026-11-20/results.md) |
| Full capture, dragonfly wing, 216 planes at 1 s with highlight groups | 47 min 34 s (13.2 s a plane), 63 retakes, 1,548 RAWs, 47 GB | MEASURED | survey 3.6 |
| Its render, followed during capture | 13.5 s preview pass + 43.8 s main pass | MEASURED | survey 3.6 |
| Shutter change after H1 | 0.18-0.35 s against 0.83 s before | MEASURED, provisional (host load not controlled) | [improvements log](../experiments/improvements-impl-2026-11-28/README.md) |
| Four-shot assembly against one shot, green fine-detail SNR | 1.8x | MEASURED, one subject | [milestone ledger](agents/milestone-ledger.md), row `a7cr-full-potential-2026-11-14` |
| Residual compensation | 13 of 14 demoted groups assembled, 1.43x fine-detail SNR | MEASURED, one subject | [architecture](ARCHITECTURE.md), "Depth-guided fusion" |
| Highlight fusion on the dragonfly | 151 of 151 planes fused (0 on the build before) | MEASURED | [calibration log](../experiments/capture-calibration-impl-2026-11-27/README.md) F1 |

## Open problems

From the survey's short list unless another source is named. Each is author-run.

- **Four-shot yield on a moving rig.** The engine measures each member's offset to about
  0.01 px and still refuses groups whose offsets are not the ideal four. In the
  216-plane stack 10 planes were stacked from one shot; every retake was for a
  whole-photosite slip (MEASURED, survey 1.2 item 6 and 3.6).
- **The default tone hides the picture.** On the dragonfly the product's tone gives
  stripes of glare on black; the linear master lifted 24 times shows the whole wing
  (MEASURED, survey 3.6). A body placement is built behind `STREHL_TONE_BODY` with crops
  for the owner to judge ([record](../experiments/q47-body-tone-2026-11-28/README.md)).
- **Single-shot planes and ground noise.** Folding a demoted group's members
  (`STREHL_DEMOTED_MEMBERS=fold`) halved plain-ground noise across the whole 2026-11-28
  wing, not just near its 10 demoted planes (MEASURED, one subject;
  [record](../experiments/q26-demoted-members-2026-11-28/README.md)).
- **Alignment.** Held-out error "NOT MEASURED" on today's stack; on the 2026-11-26 stack
  6.5 plane px with a rotation of unexplained cause (MEASURED, survey 3.6, 3.8).
  Constraining the rotation does not fix it: the V is in the pair measurements
  themselves ([Q2 record](../experiments/q2-rotation-2026-11-28/README.md)). A placement
  check against the merged result moves with the frame it checks, so it cannot replace
  the corner figure as built ([Q6 record](../experiments/q6-placement-2026-11-28/README.md)).
- **Color detail measured and then blurred** by the 1 px chroma smoothing; the fix is
  built behind two switches (survey 1.2 item 10).
- **Highlight fusion cost.** Its timer reads 39.7 s of a 49.3 s main pass on the
  dragonfly; what the timer measures is not yet established (indicative, survey P3b).
- **The render hides what it gave up.** Largely closed: the Checks tab shows four-shot
  yield, alignment against the engine's usable line, restoration from a stand-in fit,
  highlight groups, the lateral-color refinement and the field of view, for a live
  render and a reopened one, and agents read the same rows as `diagnostics.checks`
  ([improvements log](../experiments/improvements-impl-2026-11-28/README.md) Q29, Q2,
  Q40). The command line writes no receipt file beside the output; the saved
  `render.log` is the record.
- **Dropped commands.** Two host commands were answered 200 and not carried out
  (OBSERVED twice); the host's revision check was ruled out and the cause is open
  ([improvements log](../experiments/improvements-impl-2026-11-28/README.md) H22b).
- **The light.** The host's default warm-up is 5 s; the lamp needs about 150-167 s to
  settle ([Pi capture](pi-capture.md); [setup-page results](../experiments/setup-page-2026-11-27/results.md)).
- **Optics identity.** The Pi's lens travel and lens position are kept by lens name
  (H29); the desktop's lens memory and the engine's cutoff store still carry no lens,
  converter, aperture or body key (survey S3).
- **Four-shot yield drifts within a session.** On 2026-11-28 the share of groups passing
  the check fell from 8 of 24 to 0 of 24 over about 25 minutes at one lens position,
  whatever the pixel-shift interval (MEASURED, one subject; cause not found).
- **Tests.** CI runs the core and capture suites (T1). The switch ratchet declares all
  219 switches and fails only on `STREHL_RESTORE`, which its own note keeps open (T4).
- **Owed from today:** the H1/H2 timings on an idle PC, installing the desktop and the
  Pi controller ([improvements log](../experiments/improvements-impl-2026-11-28/README.md), "Owed").

## Not built

- Sixteen-shot assembly in the engine: the bridge can select sixteen shots and the
  aperture (`54b03cae7`, rig-checked), but a sixteen-shot capture is refused until the
  engine can stack one (survey 3.3, 5.4).
- The Setup page for other cameras and rigs: specified with eleven mockups, nothing
  built, seven owner decisions open ([setup spec](proposals/2026-11-setup-page-spec.md)).
- Tiled capture (deferred by the owner) and multi-stack sessions (paused, built behind
  the `multi-stack` feature) ([docs inventory](../experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md) J8, J9).
- A current list of captures needed: [captures needed](captures-needed.md) is mostly
  September-era; the outstanding A7CR captures are listed in the docs inventory, I13.

## Where the detail lives

| Question | Read |
| --- | --- |
| Everything open, ranked, with today's rig numbers | [Improvement opportunities](proposals/2026-11-improvement-opportunities.md) |
| What the project's documents record as open, decided or rejected | [Docs inventory](../experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md) |
| The engine as the code runs it; every switch | [Engine review](../experiments/improvement-opportunities-2026-11-28/reviews/engine-review.md) |
| The camera host, bridge and transfer as the code runs them | [Capture review](../experiments/improvement-opportunities-2026-11-28/reviews/capture-review.md) |
| What changed on 2026-11-28 | [Improvements log](../experiments/improvements-impl-2026-11-28/README.md) |
| The desktop's stations and keys | [Desktop guide](../crates/strehl-ui/README.md); [build guide](desktop-build.md) |
| The Pi service and receiver | [Pi capture](pi-capture.md); [native Capture](native-capture.md) |
| Structure and the GPU fold | [Architecture](ARCHITECTURE.md) |
| Decisions and rejected approaches | [Decision record](research/SYNTHESIS.md); [engineering ledger](agents/engineering-ledger.md) |
| Who did what, and its state | [Milestone ledger](agents/milestone-ledger.md) |
