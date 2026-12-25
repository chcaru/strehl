# Review of the kept window, second reading

Lane `tb3-review-window`, of `impl/tb3-window` at `7ffa9899b`, the six changes asked for in
[review.md](review.md). The lane's program was run as built (`strehl-r2.exe`, SHA-256 `08326249...`); no
build was made. Scripts are on the lane's G: folder, `py/q2_*.py`. The expected exit code of every case
was written down before its run.

## Verdict

**Fit to merge as the provisional prototype it says it is.** The six changes are made and hold: 1 the
distance and `w.worst`, 2 the record, 3 the border, 4 another build's window (no way round but naming
the build), 5 the hashes (of the samples; `window.json` has none), 6 the estimator and the region-only
repair. The two findings are for the next piece of work, not for this merge.

## (a) The refusals

A window of this review's own cutting, form 2, folded on the processor. MEASURED, `q2_faults.py`,
`q2_flags.py`, `q2_face.py`. "Other build" is the lane's program with one byte more at its end.

| Case | Expected | Got |
| --- | --- | --- |
| Sound, own build; own build named as well | 0, 0 | 0, 0, `same_build` true |
| Other build: not named; wrong name; 7 figures; capitals; the running build named | 1 each | 1 each |
| Other build, named by 8 figures | 0 | 0, "FOR A LOOK ONLY", `same_build` false |
| No build in `window.json`; form 1 | 1, 1 | 1, 1 |
| One bit changed: a colour plane, the variance, a listed value, the file's last byte | 1 each | 1 each, the right plane named |
| `planes.bin` one byte short; cut at the half | 1, 1 | 1, 1, but only "failed to fill whole buffer": no plane, no file named |
| One bit in `whole.f32` | 0, the engine does not read it | 0; Python refuses it |
| `--keep-window` with `--merge estimator`; `STREHL_MERGE=estimator`; `--gate`; `--index-map`; region-only repair | 1, 1, 1, 1, 2 | 1, 1, 1, 1, 2 |
| `window.json` edited: two planes changed over; a noise list times 16; a plane dropped; thresholds times 3 | 0 each | 0 each, `same_build` true: 203, 26, 9,006 and 111 DN off. The last gave 1 at first: my edit had broken the list |

The Python face refuses the same: another build unless named, a changed plane, a changed `whole.f32`.

**Finding 1. "Fill the window again" does not work.** A damaged plane's refusal says so, but a fill
finds the damaged folder under its own name, says "kept already" and keeps nothing (VERIFIED by reading
`begin`); `bench.window` hands the same folder back without a run (MEASURED on the lane's made window,
its stand-in for the engine). It is loud, so no wrong picture comes of it. Either the fill replaces a
folder that fails its hashes, or the message says "delete this folder, then fill again".

**Finding 2. `window.json` has no hash.** The noise lists, the thresholds and the list of planes stand
there alone and can change unseen. It takes a hand's edit or an unlucky bit: a cut file no longer
parses. One hash over the document closes it.

## (b) The two renders

Both on the beetle, the lane's new program, `job.py render`. The captures' names, sizes and dates were
the same after as before.

- **Flag unset**: expected the base's master, `c4ca359d1c438c9f...`; got the same bytes. PASS.
- **One fill**, place [5248, 3968, 800, 800] lying: the same bytes again. PASS. Committed 32.4 GB, unset 31.8.

The place was chosen to be hard: the new rule puts its left cut exactly 896 px away, through the
brightest light of the beetle (157,000 DN at most, 99 % at 28,900). The window folded again on the
processor against that render, MEASURED, `q2_near.py`:

| At least, from a cut edge | 384 px | 640 px | 768 px | 832 px | 896 px |
| --- | --- | --- | --- | --- | --- |
| Worst, DN | 8.8 | 2.5 | 0.86 | 0.38 | 0.125 |

On the place: worst 0.125 DN, 99 % 0.05. Beside the bright cut 0.125, its upper corner 0.015, its lower
0.103; the middle and the far strip 0.000; part of the lane's old place 0.008. The old border would have
failed here with 8.8. The stated 0.13 DN holds with nothing to spare, and it came from this same stack:
the scarab, brighter over all, has never been read at 896 px. `w.worst` is the guard for that. The first
program had kept the same bytes there (cut out of the first reading's window).

## (c) The tests

**Stands**, from the logs. VERIFIED by reading: the same 13 names fail on the base, on the first form
and on this one, for want of a private folder, file or switch. The full run shows 789 passed and 15
failed, because its capture folder existed and was empty; the freeze test, run again with a folder that
does not exist, passes: 790 and 14. The unsteady one failed here with "optical restoration has no
measurement". That state belongs to the whole process and other tests reset it; no test of this lane
touches it. On the base it was seen to fail with another message only, so that it is old is ARGUED,
strongly, not shown.

## Owed before any package

The lane's own six. To them: findings 1 and 2; a clear word for a file cut short; `w.worst` read on the
scarab with the new border.
