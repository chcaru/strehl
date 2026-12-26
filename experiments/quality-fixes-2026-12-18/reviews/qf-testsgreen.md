# Review of qf-testsgreen: the red tests made green

Independent review of branch `impl/qf-testsgreen`, head bcb71968d, against main e9fb5bd77 (merged in).
The author's record is `qf-testsgreen.md`, his unapplied patch `qf-testsgreen-wait.patch`. Labels as in
AGENTS.md. "I ran" means: a worktree of my own at that head, a build of my own, scratch folders, the
card hidden unless said.

## Verdict

**The branch MAY MERGE.** No engine line changed, no test that I read got weaker in what it asserts, and
my own runs give the author's counts. Four small findings (T1 to T4) can follow.

**The patch for the wait: APPLY AFTER one addition (X, section 6).** Its reading of wgpu is right. As it
stands it can, very rarely, turn a render that today goes on slowly into one that stops.

## 1. "No engine behaviour changed": holds

- VERIFIED by program (`prod.py`): every changed `.rs` file under `src/` that is not a test file by name
  was read at both commits, every item under `#[cfg(test)]` was taken out, and the rest compared. 15 of
  19 are the same outside such items. The other four:
  - `merge_cmd/joint-pupil-bridge.rs` and `merge_cmd/noise-pupil-bridge.rs` are included only by
    `merge_cmd/known-scene-benchmark.rs`, which `merge_cmd.rs` declares under `#[cfg(test)]`;
  - `capture-control-harness.rs` (strehl-ui) is declared under `#[cfg(test)]` in `capture-workspace.rs`;
  - `test-alone.rs` is declared under `#[cfg(test)]` in `lib.rs`.
- So nothing of the runner is in a shipped program. The other files are tests, examples, made arrays,
  sources under `experiments/` that only tests include, and one comment in `.gitignore`.

## 2. Did a test get weaker?

**The sample.** Rule, fixed before I read any: list every added line with a limit of 60 s in the order
of `git diff` (121 lines), and take number (k + 0.5) x 121 / 20 for k = 0 to 19. Then six more that
looked like limits on speed.

- 20 of 20 wait for an event and then assert its content: a reply, a settled editor, a finished scan, a
  closed job. The limit only ends a wait that would never end. None asserts a duration.
- Could the product be 30 times slower there without a test noticing? **Yes, in nearly all of them.** It
  was so before as well: the old limits were 3 to 30 s for things that take milliseconds. No timing
  guard was lost, because none of these was one.
- The tests that do guard speed were not touched: no frame over 500 ms while another program holds the
  history's lock (`app-edit-history-waits-tests.rs`, twice), and the 20 ms limit in
  `capture-planes-tests.rs`. The resident and viewport benches stay as they were, ignored.

**T1 (small).** A raised limit can hide something where the product itself gives up between the old
limit and the new one. I looked for such times in the desktop's sources and followed those that lie
between. One matters: a dragged bound that is never reached is given up after 20 s (`MARK_AT_TIMEOUT`), with an
error in the window. The helpers `settle` of `capture-step-offer-tests.rs` and of its three review files
end when no mark is on its way, and the give-up looks the same. With 20 s they failed on it; with 60 s
they go on. Most callers then compare the plan's ends and would still fail (ARGUED). Mend: `settle` also
asserts that the workspace has no error. The bridge's times (20 s for a request, 40 s for an old reply)
lie between too, but there the request itself has expired by then, so those tests still fail (DERIVED).

**The other changes to tests.** The made runs are dated an hour ahead, and the test "written before the
request" moved to two hours: it still tests that. The guide frames' made rig now always answers "just
now": right for that test, which is about the frames. The test of equal recent time stamps begins again
if its stamp is no longer recent: honest, but on a PC that is slow for ever it would never end (T2,
small: give it a number of tries).

**Ignored tests.** strehl-cli: none was marked by this branch (39 before and after). strehl-ui: exactly
one (67 before, 68 after), `an_export_waits_for_the_master_that_was_asked_for`.

**T3: is that mark right?** For this merge, yes: a test that is red in some runs teaches everybody to
look away, and the mark names the fault and the record. But it hides the fault from every later run, and
the test is a poor witness, since it needs a loaded PC. Section 5 gives two tests that show the fault
every time on a quiet one. They should replace the mark when the fault is mended, and that should be
soon. The mark must not outlive P2b's round 5.

## 3. The runner for tests that need a process of their own

- **Same test, same code path.** The child is the same program with `--exact <name>`. It inherits the
  parent's environment. Only the controls that a research harness used to pin (`harness_or_alone` with
  settings) lose every `STREHL_` name and get the harness's five settings. Under a real harness nothing
  changes: the variable is set, and the test runs in place.
- **A failure comes through.** The child's whole output is printed by the parent, and the parent fails
  unless the child ended well AND said "1 passed; 0 failed". So a wrong or renamed test name fails too.
  Its own test plants both cases. I ran the library: they pass.
- T4 (small): a failing child leaves its scratch folder behind, since the parent panics before it
  removes it. Useful for a look, but it should then print where it is.

## 4. The 55 arrays

- 50 `.npy` and 5 `.cfa`, 1,265,920 bytes in all; the largest is 24,704 bytes. All are 48 x 64 samples:
  float64 for the arrays, 16 bit for the frames.
- VERIFIED: the SHA-256 of each of the 55 committed files is in records that main tracked already, and
  beside the file's own name, 2 to 10 times each. None is missing.
- Made data, not captures: a computed scene of 48 x 64 with its five blurred frames. No text of a path,
  a name or a camera is in them. The added lines of the branch name no folder of the owner's.

## 5. The desktop's fault (section 4 of the author's record)

**The diagnosis is right, at both places, and it needs no loaded PC (MEASURED).** I wrote three tests
beside the author's:

| Test | What happens before the window's next frame | Result |
| --- | --- | --- |
| the window sees the change first | nothing; then "merged again" is written | follows, 3 of 3 |
| the window sees the change late | the thread closes; "merged again" is written | stuck, 3 of 3 |
| the word comes during the opening | it is read; "merged again" is written | stuck, 3 of 3 |

"Stuck" is 15 s of frames with "is not the file that this history was written for" still said.

What a person would see (DERIVED): the photograph is shown without its history, and what they then
change is saved without a step. Their way out is blocked as well: when they say "this is the same
photograph", the model refuses, because the history knows it already, and the window takes that refusal
for another file and stamps it again. Only leaving the photograph and opening it helps.

**It bears on switching the setting on.** Off, there is no history and no such state. On, the usual way
of working (the bench merges again while the desktop has the photograph open) runs into exactly this
moment, most of all with a window that is minimised or loading a large master. I add it to my conditions
as the tenth: **mended before `STREHL_EDIT_HISTORY` is on by default.** The author of P2b's round 5
should take it: it is his file, and small. (a) The thread takes the stamp before it reads, and sends it
with `Told::Closed` and `Opened::AnotherFile`; the window keeps that one. (b) "It is this history's
picture already" is no refusal when a person says so. (c) My two tests go in, and the mark goes off. It
does not hold up this branch, nor round 5 with the setting off.

## 6. The patch for the wait (engine)

**The reading of wgpu is right (VERIFIED in wgpu-core 30.0.1).** `Device::maintain` reads the fence,
then asks the queue, and asserts that an empty queue means a fence past the index. Another thread's poll
between the two breaks that. The device is well.

**If the device IS lost during a timed wait, the patch does not hide it.** A loss comes back from the
wait or from the fence as an error, and wgpu then calls the lost callback before it stops with another
text. The loop also asks for the flag at its top. On a destroyed device with an empty queue the callback
is not used up by the assertion, so the next look reports it.

**The author's three open points.**

1. *Asked for ever?* No. A submission leaves the queue only after some thread read a fence at or past
   it. The next look reads the fence anew and finds it so. Only a fence that goes backwards could loop.
2. *Dropped callbacks:* **this is the one that needs work.** The poll that stops throws away the
   mappings it had collected. Most read-backs do not care, since the buffer is mapped all the same. Four
   places wait for the callback itself, for 2 s (`settled`): the upload buffer (`lib.rs`), the admission
   maps, and the group check's upload and read-back. They then return an error that is NOT a lost
   device. `surviving` in `merge_cmd/gpu-lost.rs` gives such an error back as it is, so in the first two
   the render STOPS. Today the same moment is a false loss, and the render goes on with a fresh device.
   It happens (MEASURED). With the patch in, one more thread asked for read-backs beside the author's 32
   short waits for 40 s: of 184,671 callbacks **one was not told within 2 s**, on a well device and with
   no loss marked. The assertion was contained 120 times in the two tests together. That the callback
   was thrown away and not only late is DERIVED from the source. The load is made for it; in a render
   it will be far rarer.
3. *The line on stderr* would be untrue ("the wait returns an error") and alarming in a good render.

**X, before it is applied:** (a) count the contained assertions in the process. When the 2 s of
`settled` end and there has been one since the mapping was asked for, mark the device lost, as today. The
rare double case then behaves as now, and the common one is mended. (b) No line, or a true one, for this
panic. (c) My probe goes in beside the author's test. The match by text is safe: if a later wgpu words
it differently, the behaviour is today's.

## 7. What I ran (MEASURED)

| What | Result | Author |
| --- | --- | --- |
| strehl-cli library, card hidden | 855 passed, 0 failed, 39 ignored | the same |
| strehl-edit, all 26 programs | 424 passed, 0 failed, 5 ignored | the same |
| my three tests of section 5, three times | 1 passes, 2 fail, each time | - |
| the marked test, alone | passes | the same |
| the patch's own test, on the card, once | passes | the same |
| my read-back probe with the patch, on the card, 40 s | 1 of 184,671 untold | - |

One run of each suite. Beside them two other builds and one card job of other lanes were at work. After
the runs the worktree held no new file. I did not run the whole desktop suite: its head has five clean
runs of the author's, and he says plainly that it is not yet sure on a loaded PC. The four tests that he
names in his section 7 are not mended and not marked, which is right: they stay visible.

The probes are in the review's scratch: `prod.py` (section 1), `waits.py` and `sample.py` (section 2),
`arrays.py` (section 4), and the tests of sections 5 and 6 as `review-tests.diff` beside this record.
