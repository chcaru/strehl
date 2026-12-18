# Rig night 11 (2026-12-18): captures for the quality hunt

Camera A7CR, FE 100mm F2.8 Macro GM OSS + 2X teleconverter, **f/8**, four-shot pixel shift unless stated; the
weevil at the close-up (day 10's stage and framing, unchanged). Lamp about 170 to 200 W at its plug when on.
`captures.json` lists every set (block, focus, ISO with its read-back, exposure, groups, frames, folders, journals,
time, whether the heating hold was held, thermostat before and after). `capture-register.json` is the scripts' own
register. The record is `experiments/quality-hunt-2026-12-18/rig-night11.md` on branch `impl/rig-night11`.

Heating holds: **hold 1** 02:30:20 to 03:38:29 (A5 and B); **hold 2** 03:58:48 to 04:57:10 (C, C2, E, E-R4, F).
Each began with at least 15 min of settle before the first frame that matters.

| Folder | What | Hold |
| --- | --- | --- |
| `product\` | **B**: the product close-up stack, 60,000 to 61,071 at step 17, 64 planes; 8 s base, highlight groups every 2nd plane at 1.3 s plus a reactive 1/8 s; ISO 100; 512 RAWs, 19.7 GB, 02:52:38 to 03:37:30. Clean (no alert, no retake). The slab is the sweep's densest detail. | held |
| `C\` | **C** and qh-raw R1: at **60,680** (a B plane), 16 groups at 8 s, then 8 groups at 1 s; ISO 100 | held |
| `C2\` | **C2**: 6 single-group runs at 60,680, 8 s, each after a lens move of +17 units and back | held |
| `E\` | **E**: at 60,680, interleaved over 4 rounds: ISO 100 2.5 s, ISO 320 2.5 s, ISO 400 2 s, ISO 800 1 s (8 groups each), ISO 100 2 s (4 groups, qh-capture R4) | held |
| `E-R4\` | qh-capture R4: at 60,680, interleaved A B C over 4 rounds: ISO 100 8 s, ISO 400 2 s, ISO 100 2 s (4 groups each) | held |
| `F\` | **F**, flicker: ISO 100 at 60,680, 4 groups each at 1/8, 1/25, 1/30, 1/50, 1/60, 1/100, 1/125, 1/250 s | held |
| `D\` | **D**, darks after B (camera warm, on since 01:36): lamp plug 0 W; at 60,544: ISO 100 8 s x8, 2.5 s x4, 1.3 s x4, 1/8 s x4, 1 s x4, 1/100 s x4; ISO 320 2.5 s x4 (groups) | none |
| `D-early\` | Darks early (camera on 16 min): lamp plug 0 W; at 59,523: ISO 100 8 s x4, 1 s x4, 1/100 s x4, 2.5 s x2, 4 s x2, 5 s x2 | none |
| `D-early-LIT-not-dark\` | **NOT darks**: the first try, lit by managed power although the plug had been cut; lit repeats at 59,523 at the same times | none |
| `G-R5-furnace\` | qh-capture R5: 6 single-group runs at 60,680, 8 s, ISO 100, **furnace running** throughout (thermostat state 1 before and after each), 04:57:38 to 05:03 | none |
| `calibration\` | A5's survey of the failed pass (300 single RAWs: 1.3 s and 1/25 s alternating across the travel) and A2's stopped pass folder | stand |

Notes for the hunters:
- Survey runs each begin with the host's approach and first-plane settle, so the first group of every run in `C`,
  `E`, `F` serves qh-capture R2 (the ring-down after an approach).
- No hair or seta was seen standing in front of a deeper surface at 60,680 (qh-compute R1); in-focus scales fill
  the lower left of the frame, the antenna and its club are defocused in front.
- Level check: the early 8 s darks read 0.25 to 0.48 DN above black (512), lit 8 s frames at the same plane 858 to
  916 DN (`strehl-cli lamp-check`).
- Not shot: qh-capture R1 (withdrawn); the settle test (withdrawn, replaced by R2 above).
