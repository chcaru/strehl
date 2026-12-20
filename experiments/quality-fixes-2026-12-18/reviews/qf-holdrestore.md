# Review of qf-holdrestore (2026-12-20): the heating hold that restores what it found

Independent review of lane qf-holdrestore at its head cc89efc90 (branch `impl/qf-review-holdrestore`). Under
review: [`qf-rigsessions/heating-hold.py`](../qf-rigsessions/heating-hold.py), its tests,
`old_failures.py`, and section 7 of [`qf-rigsessions.md`](../qf-rigsessions.md). Nothing here touched
the thermostat, a plug, the Pi, the camera or the lamp. The real thermostat script and the helper were
neither run nor imported. Every run below loads the program through the lane's own test loader, which
swaps `subprocess` for a guard that raises and points every outside path into a scratch folder. Each
script of this review asserts that swap before it runs anything (`guard_ok` in `mutate.py`, `load` in
`model.py` and `lockprobe.py`). Temperatures in this record are stand-in values (18, 13, 19.5 and so on)
or the old program's own 15 and 21. None is the house's setting.

## Verdict

**SAFE TO INSTALL AND PROVE.** No call of `hold`, `release` or `check` breaks any of the invariants (a) to (f),
whatever the order, wherever a crash or kill falls and whichever read or write fails, as long as no person and
nothing outside the program acts. VERIFIED: an exhaustive model of the program's own code (run R1 below)
reached 21 abstract states with no violation. Every break found needs one of four things. A person sets the
thermostat to exactly the hold target during a hold that lowered it. A person acts within the seconds between a
call's read and its write. The state file is lost while a hold is on. Or someone writes a state file by hand.
None of these leaves the house unheated. One of them, a hand change to exactly the hold target, can end with
the target raised over the hand's setting, back to the setting found. Four small changes are proposed
([`qf-holdrestore/proposed.patch`](qf-holdrestore/proposed.patch)). None blocks the install. One of them
corrects a wrong answer that was MEASURED: a `check` that waits more than 30 s for the lock exits 1, which the
product reads as "released". Three amendments to the install procedure are listed in section 7.

## What was run

All from `C:\strehl-scratch\impl\qf-review-holdrestore` with `HOLD_TEST_TMP` in that scratch folder. Python
3 with `-I`. Outputs beside the scripts in [`qf-holdrestore/`](qf-holdrestore/).

| Run | Command | Result |
| --- | --- | --- |
| Lane tests | `python -I test_heating_hold.py` | Ran 46, OK (skipped 3, expected failures 18), exit 0. MEASURED, matches the record |
| Mutations | `python -I mutate.py <qf-rigsessions> <scratch>\mut` | 20 mutants; 17 caught, 3 survive (section 6). MEASURED |
| Model | `python -I model.py <heating-hold.py> <test_heating_hold.py> <scratch>\model` | runs R1 to R7 (section 1, 2). MEASURED |
| Lock | `python -I lockprobe.py <heating-hold.py> <test_heating_hold.py> <scratch>\lock` | two real processes (section 3). MEASURED |
| Table | `python -I table.py <heating-hold.py> <test_heating_hold.py> <scratch>\table` | the state table below. MEASURED |
| Additions | `python -I test_review_additions.py <program> <test_heating_hold.py>` | lane program: 51 run, 3 fail; proposed patch: 51 run, OK. MEASURED |

## 1. The state machine

**Why calls can be taken one at a time.** Every command runs under one lock, and the operating system frees it
when a process dies. Two processes at once are therefore one call after the other, except when a waiting call
gives up after 30 s (section 3). A kill or power cut is a crash at one line. The model puts a crash
(a `BaseException` the program cannot catch) at each of 12 points, and covers every failure the outside calls
can return. The 12 points: at the read; in the temporary state file before the rename; after the rename; before
the helper's write; after the write took (killed); after the write took with the helper failing its read-back;
after the write took with the helper timing out; before the file's deletion. It explores every reachable
combination of (thermostat, state file, the person's setting, whether the thermostat reads what a hold wrote).
It starts from nine settings: Heat 12, 15, 15.2, 15.5, 18, 23 and 24; Off 18; and Heat with no target.

| Run | Events | States | Violations |
| --- | --- | --- | --- |
| R1 | the three commands, all tokens (none, empty, `1/21`), every fault and crash | 21 | **none** |
| R2 | R1 plus a person's change between calls (to 15, 19.5, Off 18, 13) | 78 | 8, all "person set exactly the hold target during a lowered hold" |
| R3 | from a record left by a hold never released, plus R2 | 36 | 4, the same class from an old record |
| R4 | R1 plus a person's change between a call's read and its write | 111 | 32 (mode change from Off, raise over a cooler setting, restore over a hand) |
| R5 | R1 plus the state file lost, and a late write of an uncontained killed hold | 44 | 11 (held at 15 with no record; `check` 1 while held) |
| R6 | R2 with the thermostat keeping 0.5 °C steps | 54 | 8, the class of R2 only |
| R7 | R2 with the thermostat keeping whole °F | 90 | 14, the class of R2 only, plus a model artefact (a hand value of 19.5 is not on the °F grid) |

**Table of single commands** (every pair, no fault; `table.py`, MEASURED on the program's code; "found 18 hold
15" is a record whose hold lowered Heat 18 to 15):

| State file | Thermostat reads | `hold` writes, exit, file after | `release` writes, exit, file after | `check` |
| --- | --- | --- | --- | --- |
| absent | Heat 18 | 15, 0, found 18 hold 15 | none, 0, absent | 1 |
| absent | Heat 13, Heat 15, Off 18 | none, 0, found as read, hold none | none, 0, absent | 1 |
| absent | unreadable | none, 3, absent | none, 0, absent (no read is made) | 2 |
| found 18 hold 15 | Heat 18 (found) | 15, 0, kept | none, 0, deleted | 1 |
| found 18 hold 15 | Heat 15 (what the hold left) | none, 0, kept | **18**, 0, deleted after the read-back | 0 |
| found 18 hold 15 | Heat 13, Heat 19.5, Off 18 (a hand) | none, 4, kept | none, 0, deleted | 1 |
| found 18 hold 15 | unreadable | none, 3, kept | none, 4, kept | 2 |
| found 13 hold none | Heat 13 (found) | none, 0, kept | none, 0, deleted | 0 |
| found 13 hold none | anything else | none, 4, kept | none, 0, deleted | 1 (unreadable: 2) |
| corrupt or empty | anything | none, 5, kept (copied aside once) | none, 5, kept | 2 |

The full 72-row output is [`run-table.txt`](qf-holdrestore/run-table.txt). Writes come from exactly two rows:
the hold lowering a Heat setting above 15.3 that it reads as found, and the release putting back the found
target when the thermostat reads what the hold left.

**Crash points, and what a crash leaves** (DERIVED from the code and the model's R1):

| Crash or power cut | Thermostat | State file | The next call |
| --- | --- | --- | --- |
| during the read | untouched | as before | as if not run |
| while the temporary file is written | untouched | absent (a stray `.tmp`, harmless) | as if not run |
| after the rename, before the write | untouched (found) | found, hold 15 | `release` deletes it, no write; `hold` lowers |
| after the write took | 15 | found, hold 15 | `release` restores the found target |
| release: after the restore took, before the deletion | found | kept | `release` sees found and deletes, no write |
| release: before the write | 15 | kept | `release` restores |
| the rename not yet on disk when the power goes, the write already made | 15 | **absent** | nothing restores: held at 15 until a person acts (ARGUED, section 2 (e)) |

## 2. The invariants

- **(a) No write raises the target.** Program alone: holds. The hold writes 15 only over a Heat target read
  above 15.3, and the release writes only the recorded found target over a reading of 15 (VERIFIED, R1). The
  rule is broken when a person sets exactly the hold target while a lowered hold is on. Sequence (R2): Heat 18;
  `hold` writes 15 (exit 0); the person sets Heat 15; `release` reads 15, which is "what the hold left", and
  writes 18 (exit 0). Final: Heat 18 against the hand's 15. The same with an old record (R3): a hold lowered
  Heat 18 and every release failed until all retries stopped. Later the person sets Heat 15, and the next
  capture's `hold` (exit 0, no write) and `release` write 18. The model also found a race. Between a call's read
  and its write (the helper's few seconds before its write) a person sets Heat 13, and the hold then writes 15
  over it (R4). With a found setting at or below 15.3 °C no write is ever made, so none of these can happen.
- **(b) No write changes the mode.** Program alone: holds. Both writes happen only over a reading in Heat
  (VERIFIED, R1; the helper always sends Heat with the target). Broken only by the race (R4): the person
  switches Off within the seconds between `hold`'s read and the helper's write, and the write sets Heat 15. A
  hand-made state file with found Off and hold 15 also makes `release` write Heat (`test_r4` of the additions,
  failing on the lane's program); the program itself never writes that shape.
- **(c) No valid state file, no write.** Holds in every run, R1 to R7 (no "c" violation). VERIFIED. Both write
  calls are reached only after `load_state` returned a valid record or `write_state` returned.
- **(d) Only the hold target and the exact found target are written.** Holds in every run (no "d" violation).
  VERIFIED. The found target written back is the float read at the hold, passed as `str()`; Python's `repr`
  round-trips exactly. A hand-made record with hold 23 makes `hold` write 23 (`test_r5`); the patch refuses
  such records.
- **(e) A found state is never overwritten by a held state.** Holds for the program: `write_state` runs only
  when no file exists, and a kept file is never rewritten (VERIFIED, R1 to R4). Broken only from outside (R5).
  If the file is lost while the thermostat reads 15, the next `hold` records 15 as found. The file can be lost
  by deletion by hand, or by a power cut that keeps the helper's write but loses the rename. The program
  fsyncs the temporary file but not the rename. On NTFS the rename sits in the log until it is flushed,
  normally within seconds. The helper's write needs several seconds after the rename, so this needs a cut in
  a narrow window (ARGUED). The patch fsyncs the file after the rename. Losing the file in this way leaves the
  house at 15, lower than found, never raised.
- **(f) After a successful release the thermostat reads the found setting or a person's.** Holds for the
  program (VERIFIED, R1: every `release` that exits 0 leaves the person's setting). The exception is the
  hold-target case of (a), where the release leaves the found setting and not the person's 15. Outside events
  break it the other way (R5): an uncontained killed `hold` whose helper lands after the release leaves 15 with
  no record, and `check` reads 1. The product runs every program inside a job that kills what it started at
  its time limit (`hold-sys.rs` 86-99, `hold.rs` 811-827). So this needs the job assignment to fail; ARGUED
  rare.

## 3. The lane's own doubts

1. **A hand change or schedule that lands exactly on the hold target.** Confirmed as the one real gap: the
   release cannot tell it from its own hold and writes the found target back (R2, R3). It is reachable only
   when the hold lowered (found above 15.3), the person (or a schedule) picks exactly the hold target, within
   0.3 °C, during the hold. The thermostat's HomeKit service has no schedule characteristic (`rig-day2.md`
   501-515). Whether the maker's app runs a schedule or another mode that a HomeKit write overrides is
   UNVERIFIED. If it does, restoring the mode and the target need not restore that state.
2. **A kill right after the helper's write.** Safe. The record stays; the next `release` reads 15 and restores,
   or reads the found setting and only deletes (R1: crash after write, helper read-back failing, helper time-out
   after the write took). The product kills by job, so the helper dies with the program.
3. **The lock across two processes.** MEASURED with two real processes (`run-lockprobe.txt`): a `check` waits
   4.1 s for a lock kept 4 s, and goes on 3.1 s after the holder is killed. When the lock is kept 40 s, the
   `check` gives up after 30.2 s with `PermissionError` and exits **1**, which the product reads as "released",
   with the thermostat held. At each call site this costs no wrong write (section 4), but it is a wrong answer.
   The patch returns 2 for `check` and 6 for the others. A call can keep the lock that long only when a read
   (time limit 50 s) or a write (60 s) is slow; the product kills at the record's own limit.
4. **Rounding and the 0.3 °C read-back tolerance.** Safe. The found target written back is a value the
   thermostat reported, so it reads back exactly; 15 is a whole °F (59). R6 (0.5 °C steps) and R7 (whole °F,
   largest rounding 0.28 °C) show no failure beyond the class of R2. Found targets between 15.3 and 15.6 can read
   as both found and held within the tolerance; the program tests found first, so the worst case is a record
   deleted with the thermostat at 15, under 0.6 °C below found. ARGUED.
5. **The 10 to 23 window.** Consistent with the repository's helper, which refuses outside 10 to 23
   (`owner-t6-heat-target.py` 64-66). A found target above 23 is never lowered, so its restore is never needed.
   The installed helper's window is taken as the same (section 5).

## 4. The product's call sites

Found independently first: `hold-desktop.rs` 1358, 1384, 1394, 1479 (`undo_read`, `hold.rs` 1198), 1471-1487,
1552, 1600 and 1608, and `undo_with` (`hold.rs` 1228) reached from `hold-desktop.rs` 727, 1159 and the sweep
(`hold.rs` 1437). The host-run sites `hold.rs` 3010-3033, 4516-4524 and 4650-4657 serve `on: host` holds only:
`hold.rs` 2961 sends an `on: desktop` command hold to the desktop. This agrees with the lane's eight rows in
7.2. VERIFIED by reading.

`reading()` (`hold.rs` 849-855) maps exit 0 to held, 1 to released, anything else to unknown. `ok()` is exit 0.

| Site | Command | With the new program |
| --- | --- | --- |
| Before `hold` (1356-1358) | `check`, empty token | 1 with no record: the new record keeps its check. With an old record and the thermostat at what it left: 0, "applied over another hold", record without check; correct |
| `hold` (1384) | `hold` | non-zero is "failed", the record kept and released later; a release then writes nothing or restores |
| After `hold` (1394-1399) | `check` | **found at or below 15.3: the hold wrote nothing, the record exists and the thermostat reads found, so 0, "held"**. Nothing-changed is not taken as failure |
| Release (1479, `undo_read`) | `release`, then `check` | release 0, then check 1 (file gone): "released, checked". Release 4 or 5: failing, retried every 24 s, no write each time |
| `release_unchecked` (1471-1487) | `release` | as above without the check |
| `confirm` (1552) | `check` | 0 held; 1 (hand change, or a lock time-out) leads to release then hold again: writes found then 15 at most; 2 unknown |
| `restore` (1600, 1608) | `release` empty, `check` empty | no record: no write, check 1 "released". With a record: restores |
| `undo_with` (727, 1159, sweep 1437) | `release`, then `check` | release must exit 0; then check 0 keeps the record for a retry, else it is removed |

No site refuses a capture, retries for ever or releases at once because a hold changed nothing. Repeated
failure is retried with the same `release`; nothing escalates to another write. With a corrupt record every
retry exits 5 with no write, and the desktop shows a failing release until a person looks. **No other route
writes the thermostat in the product**: a search of all crates for `t6`, `thermostat`, `homekit` and
`heat_target` finds only a word list in `stillness-hold-tests.rs` (VERIFIED). One limit stands from the
product's guide (`docs/pi-capture.md` 186-190): it asks an empty-token release to put back a normal setting.
The new program does nothing then. Its `check` reports that truthfully, and the lane's reading is right.
With a found setting at or below 15.3 °C the hold quiets nothing: the furnace keeps its own cycle during a
capture. That is a picture matter, not a safety one.

## 5. The interface to the outside, old against new

| Item | Old (`owner-heating-hold.py`) | New | Same? |
| --- | --- | --- | --- |
| `T6_DIR`, `T6_PY` | as in the file | identical strings | yes |
| Read argv | `[T6_PY, -I, -B, -u, .\t6_local.py, read]` | identical | yes |
| Read cwd, capture, text, timeout | `T6_DIR`, yes, yes, 50 s | identical | yes |
| Read parsing | last stdout line, `json.loads(...)['thermostat']`, any error is no reading | identical; also needs an integer mode (else unreadable, no write) | stricter only |
| Read exceptions | escape (exit 1) | caught: unreadable | safer |
| Helper path | `t6-heat-target.py` beside the program | identical | yes |
| Helper argv | `[T6_PY, -I, -B, HELPER, str(c)]`, no cwd | identical | yes |
| Helper argument text | `'15'`, `'21'` (integers) | `'15.0'`, and the found target as Python writes it (`'18.0'`, `'16.11'`) | **differs** |
| Helper timeout, parsing | 60 s, last stdout line as JSON | identical | yes |
| Helper success | exit 0, Heat, within 0.3 °C | identical | yes |

The one difference is the argument's text. The repository's helper parses it with `float(sys.argv[1])`
(line 64), so both forms behave the same. The installed helper is 3,747 bytes against the working copy's 3,814.
The repository blob is **3,747 bytes** (`git cat-file -s HEAD:.../owner-t6-heat-target.py`), and the working
copy has 67 lines with 67 carriage returns. The difference is exactly the line endings that `core.autocrlf`
adds on checkout. The installed `heating-hold.py` (3,986 bytes) likewise equals the size of the CRLF working
copy of the old program (blob 3,896 bytes, 90 lines). MEASURED (sizes only; no installed file was opened). That
the installed helper parses a decimal argument is therefore DERIVED, not VERIFIED. If it did not, every write
would fail with no write made: the hold exits 4 and the house stays as found.

## 6. The tests

They can fail: the old program fails 18 of the same scenarios (MEASURED, `run-lane-tests.txt`). No test can
reach the thermostat. The loader runs the module (which only defines things) and then replaces `subprocess`
with a guard and `T6_DIR`, `T6_PY`, `HELPER`, `LOG`, `STATE`, `LOCK`, `HERE` with scratch paths before any
function runs. `test_real_path_fails_loudly` exercises the guard. VERIFIED by reading, and asserted again by
each script here.

Mutants (MEASURED, [`run-mutate.txt`](qf-holdrestore/run-mutate.txt)):

| Mutant | Caught by |
| --- | --- |
| M1 never-raise guard removed | `test_found_below_hold_target` |
| M2 release restores from the token | `test_token_never_decides` |
| M3 state file deleted before the restore | 2 tests |
| M4 thermostat written before the state file | 3 tests |
| M5 mode test removed; M6 release ignores a hand; M7 hold ignores a hand; M8 file dropped after a failed restore; M9 kept file overwritten; M10 `check` held whenever a file exists; M11 no lock; M12 range test removed; M13 corrupt read as absent; M16 hand overwritten; M18 tolerance 3 °C; M19 file kept after found; M20 unreadable read as released | 1 to 12 tests each |
| **M14** release ignores the read-back value (exit code only) | **survives** |
| **M15** hold ignores the read-back value | **survives** |
| **M17** a lock time-out goes on without the lock | **survives** |

M14 and M15 survive because the stand-in never returns exit 0 with a different reading. The repository's
helper also checks its own read-back and returns 4 (line 56), so they are test gaps, not faults today. M17
survives because no test waits out the lock. `test_review_additions.py` adds five tests. R1 and R2 cover the
read-back. R3 covers the lock time-out: the program's clock is advanced so the wait passes at once. R4 and R5
cover hand-made records. They catch M14, M15 and M17 (`run-additions.txt`). On the lane's program R3, R4 and R5
fail. On the patched program all 51 pass, with the lane's 23 scenarios included.

## 7. The install and proof procedure (7.5)

Each step is safe in the order given, with three amendments.

- **(a) Compare.** Safe; sizes already agree with the repository's CRLF copy. The comparison hashes the
  installed `heating-hold.py`. The root's rule sheet forbids hashing anything under `hold-programs`, and the
  owner's word covers opening and replacing that one file. The root should record that it hashes under that
  word.
- **(b) Replace.** Amend: copy to a temporary name in the same folder, check its SHA-256, then rename it onto
  `heating-hold.py`. A plain copy that stops half-way leaves a truncated program. No prefix of this program
  can write, since both writes sit in functions called only from `main`. But a prefix that lacks `main` exits
  0 for every command, and the product would read `check` as held. If (b) stops before the rename, the old
  program is still installed and nothing has changed.
- **(c) Prove.** Correct in order. If it stops after step 3, the record is on disk, and any later `release` (the
  product's or the root's) restores. Amend the fall-back: after a manual write of R0's target, run `release`
  once more so that it sees the found setting and deletes the record; do not delete it by hand. Note for the
  record: if R0 is at or below Heat 15.3 °C (or not Heat), steps 3 to 6 make no write. The proof then shows the
  record and `check` but does not exercise the helper's write or the restore on the real thermostat. That is
  acceptable, since no write is needed while that holds, but the first real write is then still unproven.
- **(d) What the owner sees.** The thermostat at R0's mode and target; Heat 15 for about a minute only if R0
  was Heat above 15.3. Correction: steps 2, 3, 4, 6 and 7 are five calls of the program, so **five** new lines
  in the heating log, not four. The three reads go through the owner's script and add no line there.

## Proposed changes (none required for the install)

From [`proposed.patch`](qf-holdrestore/proposed.patch), checked by the lane's 23 scenarios, the five additions
and the model (R1 to R7 unchanged on the patched program):

1. A lock time-out returns 2 from `check` and 6 from `hold` and `release`, never Python's 1. It breaks today
   when a `release` is slow (thermostat slow to answer) and the host's `confirm` runs `check` beside it. The
   check waits 30 s and exits 1, the host takes the hold as changed by hand, and it releases and holds again:
   two needless writes (found, then 15). The exit 1 is MEASURED; that the product's timing brings the two
   calls together is ARGUED.
2. `load_state` trusts only the two record shapes `hold` writes. It breaks today when a hand-made or damaged
   record says found Off 18, hold 15, and the thermostat reads Heat 15: `release` writes Heat 18 where Off was
   found. Or the record says hold 23, and `hold` writes 23.
3. The state file is fsynced after the rename, before the thermostat is written. It breaks today only when the
   power is cut in the seconds after the hold's write and the rename is lost: Heat 15 stays with no record.
4. Tests R1 to R5 of `test_review_additions.py` join the lane's tests.

Not proposed: anything for the hold-target ambiguity. The program cannot tell a person's 15 from its own, and
any rule (for example, treating an old record as stale) would trade a rare raise to the person's own earlier
setting for a house left at 15. The owner should know of it.

## What could not be verified

- The installed helper's contents (sizes only); its decimal parsing is DERIVED from the blob size.
- Whether the maker's app has a schedule or another state that a HomeKit write overrides, and so is not
  put back by restoring the mode and target.
- NTFS durability of the rename (ARGUED).
- The product's behaviour end to end: no desktop, host or receiver was run. Call sites were read, not executed.
- The `timeout_s` of the owner's hold record (60 s per the lane): `holds.json` was not opened.

Head of the lane under review: cc89efc90.
