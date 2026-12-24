# The kept window: the seven checks, as they came out

The record is [README.md](README.md).

Beetle: the black jewel beetle, 131 planes of four shots, dark. Scarab: the green scarab, 182 planes,
bright metal, short exposures blended in. **These figures are of the first form, with 384 px round the
place**; this lane has filled no window with 896 px yet. Windows of a place of 800 x 800 master pixels:
beetle round (4768, 3695), scarab round (4600, 4700), upright. All on one build of `4a4f8f8e2`.
**After it came the review's six changes.** They touch only what runs when a window is asked for, and
the fold gives the same bits (README.md); no whole render has been made since, so checks 1 and 6 stand
for the earlier build (that they still hold is ARGUED).

| # | Check | Result |
| --- | --- | --- |
| 1 | Unset: base build against this one, release, beetle, master's hash | **PASS** (MEASURED). Both `c4ca359d1c438c9f...`. The finished file's pixels are equal too; its 12 other bytes are the program's stamp. With a window kept the master and the finished file are the same bytes again |
| 2 | Window against the whole render, 384 px or more from a cut edge, 99 % of values | Inside the reading fixed for it, 0.03 to 5.1 (MEASURED): beetle 3.49 DN (worst 8.1); scarab 0.77 (worst 2.2). **But 384 px was too little**: see README.md |
| 3 | Card against processor, the same window | **PASS** (MEASURED). Beetle 0 of 11,725,344 values differ; scarab 0 of 10,821,600 |
| 4 | Each check fails on an input made to fail it | **FAIL for check 2's own reading**, which is dropped; the second reading holds (below) |
| 5 | The first question, the beetle's two flat patches | **PASS** (MEASURED, below) |
| 6 | Cost, no timings | Below |
| 7 | Tests, clippy, format | **PASS with one test left out**, and clippy as on main (below) |

## Check 4: what each kept thing is worth

One thing left out on purpose (`--leave-out`, for checks only), the fold on the card, DN:

| Left out | Middle, 99 % (beetle) | On the place, 99 % | Over 1 DN on the place | Worst on the place |
| --- | --- | --- | --- | --- |
| nothing | 3.49 | 0.035, scarab 0.083 | none, none | 0.1, 0.2 |
| corner (two samples cut off) | not read | 32, scarab 156 | 12.8 %, 26.0 % | 2,228, 6,307 |
| two of the eight sizes | 50.5 | 20, scarab 31 | 25.5 %, 26.7 % | 292, 225 |
| each plane's noise | 11.6 | 4.9, scarab 29 | 4.2 %, 8.3 % | 1,960, 4,093 |
| the gate's thresholds | 3.85 | 0.31, scarab 0.17 | 0.52 %, 0.38 % | 35, 55 |
| pieces and halves | 3.49 | 0.035, scarab 0.083 | none, none | 0.1, 0.2 |

**The reading fixed for check 2 (99 % within 5.1 DN) is dropped.** It cannot catch a missing gate, which
shows at the finest size and in one value in two hundred. The review made more faults, MEASURED: it also
misses a lost plane, a plane shifted, a plane 1 % too bright, two planes or two noise lists changed
over, and the thresholds one size off (3.4 to 4.3 DN each). **The reading in force: on the place itself,
no value over 1 DN.** It was chosen after the first had failed on the beetle, and then held on the
scarab. It caught all of those (17 to 1,471 DN). Its two weaknesses: it misses an even error under 1 DN
(every plane 0.8 DN too high reads 0.92), and near a bright cut it raises false alarms (with 384 px, 8.5
% of values at the beetle's bright side). With 896 px it can be tightened to 0.2 DN, says the review.
Neither reading catches missing pieces: those serve equal bytes, not a true picture. The placement
cannot be left out, since the planes are kept placed. The middle's column is from build `80e9e3d00`,
whose folds gave the same figures as the later build's wherever both were run.

Check 1's failing input: another lane's master of the same stack with two switches on has another hash
(`0adb9f024449e539...`). Check 3's: on the place, card against processor 0 of 1,920,000 values differ;
against the processor without halves 1,132,758 do, by at most 0.03 DN.

## Check 5: the first question

The pit-floor lane had asked which plane wins on two flat patches, and what the haze rule
(`STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`) changes there. P1 is (4950, 3580), P2 (4587, 3810),
48 pixels a side. `beetle.py` and `winner.py`, MEASURED. Three of the four grain figures agree to two
decimals. In the fourth, 0.477 against 0.49, the review's whole render under the rule gives 0.477: the
other lane's replay is the one that is off.

| | P1 | that lane | P2 | that lane |
| --- | --- | --- | --- | --- |
| Right plane, found again from the kept planes | 83 | 83 | 95 | 95 |
| Grain kept, as rendered | 0.379 | 0.38 | 0.627 | 0.63 |
| Grain kept, haze rule on | 0.477 | 0.49 | 0.687 | 0.69 |
| Plane with most weight, finest size | 84 | 84 | 96 | 96 |
| Plane with most weight, second size | 47 | 47 | 96 | 95 |
| Same winner as the card's in the whole render, two finest sizes | 0.998, 1.000 | | 0.998, 1.000 | |

The last row reads the winners that lane copied out of a whole render on the card; over all the samples
both hold it is 0.997 and 0.991, and why the rest differ is UNVERIFIED. Not a blind test: that lane's
code and figures were known here. Independent are the merge's arithmetic (theirs is a replay in Python)
and the kept planes: the review compared 14, 97,649,552 values, and none differs. **"The plane that won"
has two meanings**, most samples and most weight: at P1's second size 41 or 44 wins most samples, 47 has
most weight.

## Check 6: what it costs

MEASURED, one run each, the owner's other programs at work. **No timings.** "Load" is the whole PC's.

| | Beetle, 131 planes | Scarab, 182 planes |
| --- | --- | --- |
| Whole render that also fills | 93 s, load 60 % | 105 s, load 66 % |
| The same without a window | 101 and 121 s, load 63 and 67 % | not run |
| One fold on the card | 2.1 and 8.9 s, of it 1.5 and 8.1 s reading the disk | 11.6 s, 10.7 s reading |
| One fold on the processor | 5.5 s, 1.6 to 1.8 s reading | 7.1 s, 2.2 s reading |
| Peak memory of a fold with its Python, committed | 3.4 GB | 3.4 GB |
| Peak memory of the filling render, committed (working set) | 32.6 GB (15.9) | 33.5 GB (14.8) |
| On disk | 3.7 GB | 4.8 GB |

Without a window the beetle's render committed 32.0 to 32.6 GB, and the base's 31.9: the size is old
behaviour, most of it probably the driver's backing of card memory (ARGUED). With 896 px round the place
the beetle's window is 1.93 times the area, some 7 GB (DERIVED). Under the haze rule the processor folds
twice to name winners.

## Check 7

MEASURED, each program run from its crate's folder, `--test-threads 6`:
- `strehl-core`, `strehl-gpu` (unchanged since): 1,222 passed, none failed, 49 ignored. Of the ignored
  ones the card's `fold` (7) and the new `window` (2) were run and passed.
- `strehl-cli`, after the six changes: 790 passed, 14 failed. One is the unsteady test named below. The
  other 13 are those known to fail on main, the same names on the base (2 in `gatefloor`, 5 in
  `joint_pupil_bridge`, 6 in `noise_pupil_bridge`).
- `byte-freeze`'s renders were skipped (the rest of it passes); check 1 stands in for them.
- The examples of `strehl-cli` do not compile on main (`StillClipped` in `ui-progress.rs`), so the tests
  were built with `--lib --bins --tests`.
- `cargo clippy` names 21 places in `strehl-cli` and some in `strehl-core`, none on a line of this lane,
  so `-D warnings` ends with 101 as on main; `strehl-gpu` is clean. `cargo fmt -- --check`: 412 places
  on main's lines, none on this lane's.

**Two findings for every lane.** The full `strehl-cli` test suite starts whole processor folds: its
`byte-freeze` test renders stacks of the owner's capture library unless `STREHL_CAPTURES` and
`STREHL_FOURSHOT_CAPTURES` name a folder that **does not exist**. An empty folder that exists is a hard
failure of that test, on purpose. This lane started it unread and stopped it in the fifth row; nothing
was written beside the captures. Tests leave folders in TEMP: point it at your own.

One test of that suite fails now and then beside others: `independent_actual_writer_layout_and_power`
renders in the test process while other tests set or clear the same process-wide state. Here it failed
once in a full run. On the base, beside the tests of `optical_restore`, it failed 2 times in 20
(MEASURED, with another message than here); alone 0 in 10, and beside this lane's tests 0 in 10.
