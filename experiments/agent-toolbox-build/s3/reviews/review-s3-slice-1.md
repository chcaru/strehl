# Review of step S3, slice 1: a rule in the card's fold

Head ae15337f0, base fdcdeafa3, by an independent reader.
**Verdict: do NOT merge as it stands. It may merge after mends 1 to 3 and a second read of mend 1.**

**1. First rank: a rule that the door let through lost the graphics card (MEASURED, once).** The text is
`lost-the-device.wgsl`: eight local tables of 1024 numbers, one write and one read in each. The door
counted 120 steps of its 4000. Window 625 x 500, 16 planes; time a plane, rough: no rule 19 ms, four
tables (68 steps) 44 ms, eight tables "device lost", exit 1, time not known: over the driver's 2 s
(DERIVED). Windows logged three driver errors, with two other lanes on the card.
- Why (by reading): a table is set to zero at every pixel and counts as no step. The limit of 4096 bytes
  is for one array type, not for the sum or a struct. A near and a far read both count one. So "3.2
  times at the worst" is the worst of the author's texts only. And a plane is one dispatch at any size:
  his worst text adds 25 ms at 1.7 million pixels, so about 0.9 s at 61 million (DERIVED), too near the
  limit.
- **Mend 1: bound the TIME on the card.** Candidates: (a) a cost model by table bytes and by size and
  stride of reads; (b) a trial on a tiny tile, refused over a limit a plane; (c) the plane in strips,
  each its own submission; (d) a cap on all local bytes together, structs and helpers too. I would take
  d, then b, then c with each strip timed, so that a dear region stops the fold. Not a alone: from four
  tables to eight the time rose some 45 times (DERIVED). The test shows this text refused by its bytes,
  and a harmless text refused with the time limit set low.

**2. The mark can be lost.** The engine refuses `--finish` with `--rule`, and `finish` has no `rule=`.
But `finish(w, light=a.light)` takes a rule's light and names no rule (MEASURED); `develop` takes that
on to a file (by reading). **Mend 2:** `finish` carries the mark, or says "a merge handed in, not timed,
not cleared", and `develop` writes it beside the picture.

**3. The rest of the door holds (MEASURED, 80 texts).** Loops, self-calls, the engine's names and
buffers, comment and field-name tricks and 100 kB are refused. `field(NEAR + 1u, h)` reads only an array
handed in. After a refused rule, and after the lost card, the next fold ended well. **Mend 3:**
`-array<f32, 100000000>()` is refused only after it took 0.39 GB, and more for a larger number: bound
the length before the parse. Small: a placebo is taken for a rule whose own struct has a `plane`; the
refusal by steps names no line.

**4. Off is base (MEASURED, made stack):** whole render, and a window's fold and finish, card and
processor. Controls differ. `fold.wgsl` is unchanged; no rule, no kernel, no dispatch (by reading).
Restoration: open.
**5. The twin is sound (MEASURED):** against my own, 0 of 270,000 values differ in eight folds, placebo
too. Another constant moves both alike.
**6. The pit claim holds, merge only (MEASURED, 12 scarab places, chosen before this step):** 7 of 12 up
by 0.05, none down, and the same with the judging plane left out. Placebos 24, -24, 12, -12: 1, 2, 0, 1
up. The rule lifts 37 % of green pixels and lowers none; harm elsewhere was not looked at. Slice 5 must
show it: the finished picture at native scale, foreign light, clumps, hairs, ground, a two-sided
placebo, blind places.
**7. Before a rule is more than a marked experiment (rule 51):** two whole stacks, both passes, card and
processor, traced, off against base and on against off, peak memory on and off the card, host load.

## Second read: the three mends, head 011bc1249

**Verdict: slice 1 with the mends may merge after one small mend, A. It needs no third read.** Read by
the code; no fold was run, and nothing that can hold the card.

- **Bytes and steps: sound (by reading).** Variables count at each call of a helper, a table with all
  its numbers at each read. So no thread holds over 16 KB (DERIVED), and the lost text is refused before
  the parse.
- **Strips: sound.** Every branch is in the count, so a rule that is dear only at some places, planes or
  array values passes the trial but not the strips: 2e9 steps in one at most. That is 3 ms at the
  dearest rate seen for texts now allowed, 0.2 s at the lost text's. To reach 2 s, a step must be some
  600 times dearer than seen. That lost text's rate is a least one, for its time was never known.
- **A, the trial: not bound by the same figure.** `tried` grows to the whole grid in one submission. A
  dear band that its first rows miss then comes all at once (DERIVED, `trial.py`, no card). At the lost
  text's rate: 0.17 s on the largest kept window, 1.2 s on a whole frame; at the rates seen, 0.02 s.
  **Mend: hold its rows to `Hold`'s most**, with a test in numbers alone.
- **4 s a plane** is no danger to the card, but 200 planes may take 13 minutes, and nothing says so. Say
  the trial's estimate for all planes before the first one. A card 20 times slower was not thought of:
  say so.
- **The mark: holds.** A merge, a placebo and a bare array each keep their words through `finish`
  (MEASURED on the bench's own function) and `develop`, also by way of a cached picture (by reading).
  Two gaps, neither blocks: `_say_handed` called twice on one record writes `handed` twice, and the
  record can no longer be read (MEASURED; no usual road leads there); a page of `compose` prints the
  mark but writes no record beside it.
- **Mend 3: sound (by reading).** Lengths are read from the words, in aliases, structs and helpers too.
- **Off:** without a rule a frame goes as one submission as before, and `fold.wgsl` is the same file (by
  reading). My own byte comparison was not run: ten tickets waited. The author's says the same bytes.

## Third read: head 87b20428a, with main 44cb57f46

**Verdict: slice 1 may merge.** Two small lines are worth adding, D and E; neither holds it up. Read by
the code; no build, no card, no Strehl program. The suites and three real windows still running are not
judged.

- **A is my mend (by reading).** The trial's rows stop at `Hold`'s own `most`, and its test works in
  numbers alone, on a whole frame with a dear band. **B** is there: the time for all planes, before the
  first one.
- **C: written once (MEASURED).** But the new line replaces the old one: a record that named a rule then
  says only "a merge handed in". No usual road leads there. **D: join the two lists.**
- **The wait: the author is right (by reading).** A strip asks for no callback. A stopped poll is asked
  again by the same submission number, inside the timed span, so a rule can only look slower. That stop
  marks nothing lost. A real loss is looked for before and after each poll, and it stops the rule. A
  card that hangs without a word is waited for as in the fold. No-rule path: still one submission, same
  `fold.wgsl`.
- **Studies: every guard stands.** `studies.py` differs from main's in the start alone, so the scratch
  `LOCALAPPDATA`, the folder rule and the 20 MB rule are untouched. "The same box" is the job object
  only, not the render's lock or limits. It ends more than before: a grandchild whose parent had gone
  was gone within 10 ms, after a stop and after a normal end (MEASURED, five times each, `third.py`).
- **The count is a weaker claim.** It is right today: three users of one start. But a new
  `pace.Started(...)` in any file is not counted, where a new `subprocess.Popen` was (MEASURED). **E:
  count `Started(` too.**
- **56222079a: sound.** Without a rule `_run` gets its three arguments as before, and waits the same
  way.

## Fourth read: head 34eae0fd2, with main 0ae8cc8cd

**Verdict: MAY MERGE.** Read by the code only; nothing was run. Three small lines are owed, F to H. None
of them holds the merge up.

- **1. The merge be4b48332: sound.** The conflicts are resolved as the author says. But the answer on
  turns is not "both". A fold by a rule is always in the box, and takes no turn of its own, like every
  fold. Its page says so, and says how to hold one. Where there is a turn, the box lies inside it: the
  programs end first, then the lock is given back. So a child that the box ends leaves no slot held.
  `keep` refuses as on main: both refusals come before anything is made, and `turn` is in the note.
- **2. 03ba2c161: sound.** A `window` that has to render still takes its turn first. That part is main's
  own text; only the start below it changed. A program ended by force ends its box, so no Strehl works
  on. The lock folder of a `look`, `develop`, `offer` or `window` stays behind, as the page `queue`
  says. What `render.held` took is given back by its watcher. Both sentences are still true.
- **3. f6a88e213: it can fail.** Hand the card the array `lead` plus 3, and clamp by hand with `lead`:
  the bytes differ. A rule that is not run fails too, as does `untied` folded as `on`. **F:** one of its
  checks proves less than it says. "The join did nothing" compares `on` with a fold of other noise: the
  patch of the short exposure is laid only where a join is asked. So it passes for `on` even if the join
  is ignored. Give the fold before it the same noise. That a rule works beside the join does not hang on
  this check.
- **4. A rule and the join: the reading is right.** The join changes the noise of the brightness, and so
  the weights. The rule reads the planes as they came in, and moves only the last clamp. **G:** the page
  of `fold` should say that nobody has looked at such a picture. Today only the author's record says it.
- **The glint guard:** refused both ways, and the record is true. **H:** the program's own words are out
  of date. It says "add --finish", and then that a rule "is not carried on to the finished picture yet".
  It is now, by `finish(w, light=a)`: name that way there.
- **5. The crates: confirmed.** Against main, the ten other files hold the same added and removed lines
  as at my third read. Only `tests/rule.rs` grew, by 63 lines. `fold.wgsl` is main's own, and
  `third-party` is untouched.
- D and E of the third read are in, each as asked.
