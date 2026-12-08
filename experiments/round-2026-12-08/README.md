# Round of 2026-12-08: highlight planning speed, plan journal, glint gate check

Owner, 2026-12-08 (after the software round of 2026-12-07 closed): "yeah, proceed with the
suggested next steps." The three steps, from the software round's outcome
([README](../software-round-2026-12-07/README.md#outcome-root-2026-12-08-0215)):

| Lane | Item | Record |
| --- | --- | --- |
| plan | Profile inside highlight planning on the decoder threads (butterfly 3.24 s a plane, 321 of 496 decoder-seconds) and speed it up keeping pixels; measure what a per-capture highlight-plan journal would hold, weigh on disk and save, and build it behind a default-off switch so the owner can decide with numbers | [plan.md](plan.md) |
| rims | Independent check of the glint layer's display fine-band gate: is the 0.96-0.97 ring and core reading lost detail or the election's disc rims going? Reads code and data, not the gs3b/gs3c conclusions | [rims.md](rims.md) |

Rules as before (software round 2026-12-07 protocols, locks in `C:\strehl-scratch\sw\locks\`,
no timings while the owner games, render.lock, host-quiet.lock before builds/tests/renders too).
