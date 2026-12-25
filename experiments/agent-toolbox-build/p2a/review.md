# Review of build step P2, part one: the history

Reviewer `tb-review-p2a`, 2026-12-24, of `impl/tb-build-p2a` at 93c8d4cd0. Pass lines and ten orders were [written
and committed first](review/pass-lines.md). VERIFIED means read in the code.

## Verdict: fit after changes

**The heart of the model is right.** Lines that are only added, settings worked out from the steps that are on, an
undo that is a line: no order of events that I wrote down gave a wrong picture, and no undo of an agent's reached a
step of the person's. **What goes wrong lies at its edges:** the settings file that others write, a hand that has not
seen the other's last act, a damaged line, a build with one slider more, the photograph's identity. Seven changes
block the merge. All are small (ARGUED), and most touch the form of the file, so they are cheapest now.

| Pass line | | |
| --- | --- | --- |
| L1 undo, ten orders | nine as written, one short of a word | order 1: the person's undo changes nothing on screen, and the answer does not say that the agent's step now sets the slider |
| L2 file | FAIL | one bad line in the middle costs all after it; one hand-made line makes the program panic |
| L3 any step out | PASS | 14 of 14 mixed steps, each against a history that never had it |
| L4 holds | FAIL | an order of covers or of local treatments moves a held place |
| L5 rule 56 | half | every strange line is kept byte for byte and said. After one new slider no kept version opens |
| L6 tests bind | PASS | 4 of 5 faults caught |

MEASURED: [breaking-orders.rs](review/breaking-orders.rs) (14 pass, 16 fail, each failure a finding),
[breaking-bench.py](review/breaking-bench.py), [five-faults.py](review/five-faults.py). Debug builds, made files.

## The changes
**1. The settings file is read as "old" when a person has put a slider back. BLOCKS THE MERGE.** `found` ignores
settings that equal any earlier state. In today's desktop the person sets exposure 0.5, an agent's call finds it, the
person returns it to 0: the history keeps 0.5 and says nothing (MEASURED). Until part b that desktop is the only place
where the person works. *Change:* keep a fingerprint of the settings file as last seen, or last written by a build that
knows the history. Another fingerprint means that somebody changed it. That also ends the search through 400 states.

**2. "Yours wins" holds only against a step, not against an undo, and not after another call. BLOCKS.** The person
takes the agent's exposure back; the agent, not having seen it, sets 0.9: it stands, `unseen` is empty (MEASURED).
In the bench, after `keep`, `tried` or an undo of its own the agent counts as having seen a step that nobody told it
of, and writes over it (MEASURED, 3 of 3; without such a call it is set aside). *Change:* a person's undo after `seen`
counts as a word on what it took back; every answer lists `unseen`; `_seen` moves only when that was shown.

**3. One damaged line hides every line after it, and the rest is handed out as the photograph. BLOCKS.** A torn,
changed, doubled, missing or exchanged line 4 of 10 leaves 4 or 5 lines, "read only". `settings` then gives the state
before line 4; `offered(S)` gave contrast 2 for 5 with no word; with line 0 damaged the settings are Strehl's own first
ones (MEASURED). *Change, least:* a closed history gives no settings and no offer, and the settings file is shown.
*Better:* read on past the bad line and say which steps are not known. The write stop is right and stays.

**4. A build with one slider more refuses every kept version. BLOCKS.** `state` is a hash over all settings, neutral
sliders too. A build with one field more in `Adjustments`: *the version "deep" no longer gives the settings that were
kept* (MEASURED). Files written now carry this for good. *Change:* hash the pinned lines' own fingerprints, or only
what differs from neutral. Also write the rule that a step with a new field raises `needs`: without it the older
build fails on every call with a parser's sentence (MEASURED).

**5. Two ways to move a held place. BLOCKS (L4).** Covers that overlap, or local treatments whose regions overlap,
laid in another order: the reach comes out as *nowhere* and the step goes through. The treatments change the light
there from 0.169 to 0.176 (MEASURED); for covers the later one wins (VERIFIED, `neighbourhood.rs:218`). `reach` looks
at the order of regions only. Twelve other ways were refused: sliders, glints, relief, backdrop, HDR peak, a region or
polygon round it, its region moved or off, a cover, two treatments (MEASURED).

**6. A history does not say whose it is. BLOCKS.** Laid beside another photograph it is taken as its own, and the two
are mixed: settings of contrast 3 came out as contrast 3, exposure 0.9, tint 8 (MEASURED). Every render's photograph
is called `result`, so a copied file fits by name. *Change:* the first line names the master (size and hash) and a
copy to a new render says so in a line. A mismatch closes the history.

**7. A last line that was edited is never noticed. BLOCKS as a sentence; the cure can wait.** Claim 5 says "until
another line stands after it", but that line takes the edited one's fingerprint (MEASURED). Mend the record.

**CAN WAIT, most important first:**
8. A step and its *set aside* are two lines. A power cut between them leaves the agent's step on, over the person's
   (MEASURED). One field on the step itself would do.
9. A change found on disk is the person's. So a cover that an agent makes through today's desktop, in a held place and
   past a limit, is offered as the person's own (MEASURED). Say *whose is not known*; let limits bind it. Before b.
10. An agent's *undo* may not take away the region under the person's slider. Its *step* that deletes the region may,
    and neither hand is told (MEASURED). By the design it has seen it and may act; the answer should name the step.
11. A cover taken away and another made in one step reads as one cover that moved (MEASURED), so taking the old one out
    takes the new one with it (DERIVED). Pair two only if centre or size agree.
12. A `keep` whose pins point past the end makes the program panic (MEASURED). Check the numbers on reading.
13. F4 was missed: no test looks at `was`. From 1,000 to 10,000 lines opening costs 9 times as much, one more step 8
    times, `S.history()` 54 times (0.08 to 4.1 s, debug build): quadratic, from `taker` and `took`.
14. Cutting a line for good (part h) has no form: numbers are dense and each line holds the hash of the last, so this
    reader closes on a cut file. Let it know, from the start, a stub that keeps number and hash.

## The claims

| # | | |
| --- | --- | --- |
| 1 | holds for steps, not for lines | changes 3 and 14 |
| 2 | holds | 310 passed, 4 ignored; Python passes. My faults F1, F2, F3, F5 caught, F4 not (MEASURED). Clippy and the lane's seven not rerun |
| 3 | holds | three undos deep, two presses, redo after a new step, an undo of many with one already off |
| 4 | holds, but for holds | 2 programs, 500 steps each: 1,001 lines in order. A program killed with the lock: the next step went on at once. One that lives and holds it: 20 s, then a clear refusal (MEASURED). Holds: change 5 |
| 5 | the first half is wrong | change 7. The second (a value, not a nudge) is right, and is what a person means: the last word stands |
| 6 | not rerun | VERIFIED: no loader lists the folder |

**Claim 8.** *Holds bind agents, not the person:* right. The design's "no later step" would lock the person out of
their own global sliders; but say so when their step moves a held place. *`toned` leaves out cleared dots:* I would
change it. The design forbids "moved, added or drawn" and counts black by itself, and without the clearing the ground
that is offered is no longer black. One for the owner. *No limit for all photographs:* honestly owed. *`--person`:*
right for a stop against mistakes. An agent's word on its own reach and marks is believed too; say so beside it.

## Claim 7: a fault of today, and it should ship before all else
VERIFIED in the source; **I ran no desktop.** The script passes no capture settings of its own, and
`output-destination.rs:40` asks Windows for the Pictures folder, which no scratch variable moves. So I could not be
sure of every folder. `edit-workspace.rs:566` to 579 falls back to the baked settings and only warns;
`freeze_export_job` (271) does not ask; `save_recipe_checked` (2205) writes over the file. **It needs no number 2:**
a damaged file, one over 2 MiB, one that is locked for a moment, or one from a newer build after a roll-back does the
same. That breaks rule 56 ("never deleted or overwritten by its next save"). The four side files have the check, the
main one has not. A second path: `read_saved_edits` (1859) answers *none* for a file it cannot read, so a render
queued for a photograph that is not open starts without its edits; I saw no word of it.

*The smallest stop:* give the settings file the basis that the side files have. While it is there and was not read,
saving refuses (`recovered-edits` takes the work), exporting refuses with the reason, and `read_saved_edits` gives an
error. It needs nothing of the history. **Ship it alone, first:** no build older than it can be cured.

## The plan

- **a.** Right, with the changes above.
- **b.** Split it: the stop first, by itself; then the desktop on the history. Missing: who signs the ground key that
  opening a photograph seeds (`edit-workspace.rs:571`). Until b, desktop and export do not show an agent's steps.
- **c. Four places are not enough.** The fifth is `render_region_sdr8` (`image.rs:241`): it calls `Neighbourhood`
  itself (284, 322) and never passes `staged_for_finish`. **It draws the agent's own preview** (`app-agent.rs:1433`)
  and the thumbnails (`development-job.rs:121`). An agent would lay a layer and not see it. More: the archive preset
  (`export-station.rs:1564`) gives master and settings without the tiles; the plate's outline
  (`plate-outline.rs:106`), the gamut count (`gamut.rs:349`) and the region's figures (`app-agent.rs:1655`) read the
  light on their own. The gain map and the preview are covered by the export's call; the view bundle holds no
  developed picture. I found no print or clipboard path for a developed picture. *Put the hook inside the
  neighbourhood stage, where all but the figures come through.* And decide one thing: "after the heals and before
  Relief" leaves open whether the black key sees the layer. Before the key a layer moves the animal's outline; after
  it a layer can light the ground.
- **Pixels** stay out of the file, rightly. **Speed** (ARGUED): laying tiles is cheap beside the stage; reading them
  is not. The fitted view needs every tile of every layer, 0.36 to 0.7 GB each, so the tiles need smaller sizes too.
  To measure before c is built: pan and slider at fit and at 1:1 with 1, 5 and 20 layers, export time and peak
  memory. A pile kept below the moving step, keyed by its steps' fingerprints, is a cache and not "a saved pile".
- **d, e.** In order. **f** needs no layer and could come before c: with Relief on every cover is refused by any hold,
  as reaching everywhere (`history-place.rs:252`).
- **g** is needed sooner. `changes` holds every field of today's settings, but a region with `source_range` is baked
  into the master: its undo changes the settings, and the pixels stay until a new render. Say so from part b on.
- **h.** Right; its form belongs in a (14).

## What `S.history()` did not tell the fresh agent

None of the seven blocks: each is a missing word beside a right line. In the order of mending, by the root's numbers:

- **(5)** The refusal advises "a region that leaves the place out" and gives no place. Print its box in the upright
  picture's pixels, in the hold's line and in the refusal. Do this before the join with P1.
- **(4)** End with the settings as they stand: *Now on: 4, 8. Contrast 8, haze relative-contrast.*
- **(6)** *Kept "evening": steps 1, 4, 5; 5 is off now.* The pins are in the line already.
- **(2)** *A step, taken back at 13*, against *a try, dropped at 12*; `.tries` in the order in which they went.
- **(7)** "Refused before anything was drawn". What the person has looked at is a number that part b keeps: print it.
- **(1)** Under a day print the time of day, and "newest last" on top. **(3)** *Price not cleared* is its caller's word:
  the help of the call that writes it (S2) explains it.

**Not judged:** check 12 with real builds, the seconds of a release build, a network or synchronised folder.

## Second reading

Read: 0f475dda0, merged here. Pass lines first (`review/pass-lines-2.md`). **Verdict: fit to merge after two small
changes, A and B.** By my own line a wrong picture in silence stops, and each of them gives one.

**What I ran** (MEASURED, my own builds). My 30 tests in the lane's file: 30 pass. The crate: 356 passed, 0 failed, 5
ignored. My 11 new tests (`review/breaking-orders-2.rs`): 9 pass, 2 fail (A, B). `review/breaking-bench-2.py`: the
bench, the first round's build, and a build with one slider more. `test-history.py`: 22 pass. Not run: clippy, a desktop.

- **A. The newest line, spoilt after it was written, is lost in silence.** I took one quotation mark out of a person's
  newest line, a hold, a limit or an undo. `history-read.rs` calls it cut short: open, nothing in `noticed`. The next
  agent's step went into the held place and took the line's number. Only the foot of `S.history()` has a word, "as by
  a power cut". A line whose line end is there was written whole. *Change:* where no good line follows, count as cut
  short only what the file does **not** close with a line end. Tried in my copy: my test passes, and of the history's
  tests only `a_damaged_line_costs_itself...` fails, which cuts a line in half and puts a line end behind it.
- **B. Lines gone from the end, under an agent at work.** Three steps, the last two lines cut off, two steps by the
  person under the old numbers, then the agent's next step with `seen` 3: it wrote the person's exposure back from 0.5
  to 0 and whites from 4 to 0, and `unseen` was empty. *Change:* whoever gives `seen` or `from` gives that line's
  check too, and the model refuses when another line stands there ("look again"). The desktop needs the same.

**The questions.**

1. *My tests.* None is weaker (VERIFIED by a diff). The one that changed now asks for more: noticed at once and later.
2. *The seven.* All hold against orders the lane has not seen, but for A.
   (5) 4,800 steps and undos by an agent, most of them changing an order: covers, regions, layers, treatments, switches,
   made anew. 2,586 went through and the light at nine points of the held place never moved; 2,214 were held, and at
   least 992 of those would have moved it. (3) With a limit, a hold, an undo or a region's own line spoilt in the middle, nothing is
   offered and no step is taken; a version opens exactly or is refused. (4) Versions open both ways while the new slider
   is neutral. A history *begun* by the newer build is shut to the older one, as its settings file is today.
3. *The chain.* Changed: "line 4: changed by hand". Lost: "line 4 is gone". Spliced: one sentence, at the seam. Put in
   under a number in use: shut, since two lines claim it, which is right. A lost limit is said, and work beyond it is
   offered with that word: it follows from the ruling. **The end gone** does matter, but a power cut is not the way
   there: every line is flushed before its author is answered (VERIFIED in the code; the drive's word is UNVERIFIED). A
   hand, a restored copy or a synchronised folder is. The picture comes back from the settings file, as "changed in
   another Strehl" (MEASURED); who did it, holds and limits do not. **No count on disk:** it is a second file that can
   be wrong, and a restored folder takes it along. B closes the part that harms.
4. *Whose.* Renamed or copied with its photograph: goes on, right. The same name in another folder, another picture:
   refused, right. An export beside it: goes on. Photograph not there: goes on with a word. Rendered again in its
   place: shut until a person says `belongs`; right to ask, and the edits are safe in the settings file, but "the
   history of another photograph" is too sure: say "the photograph has changed since". The same comes after any program
   writes a tag into the file. Begun before the photograph lay there: shut as "begun in another place", which is false.
5. *The two new files.* They keep their promises but for A, and "None are made up" is true. 1,500 histories with my own
   damage, checks made to fit: no panic. Against my line M3: `History::settings` gives a partial answer as a plain
   `Ok`; the door says so beside it, and nothing else calls it today. **`S.steps()` says nothing** of a changed or
   damaged file, and after it `offered(S)` keeps quiet too, since the word counts as given (MEASURED). Mend with A and B.
6. *An older Strehl.* Nothing changed: the settings file is the same bytes, and only the history lies beside it. No
   released build knows the file. The first round's histories are read and gone on with, with a word.
7. *Cost.* `S.history()`: 112 ms at 1,000 lines, 894 ms at 10,000, 8 times (debug build, PC in use).

**Owed after the merge, for part b:** a way out of a damaged history (nothing writes the `cut` line, so one bad line
shuts it for good); a call for Strehl's own render in the same place, so that a person is not asked for each master;
the two sentences of 4; every caller of `settings()` asks `read_only()`; the time of a save.

**Part b can start from this model as it stands:** A and B change neither the file's form nor what a call means, and
part b must hand over the check of the line it saw from its first day.

## Third look

Read: 83c25344f, merged here. **Verdict: A and B do what I asked; two small edits still block, C and D.** My nine new
tests (`review/breaking-orders-3.rs`): 4 pass, 5 fail (C three, D two). With C and D, each tried in my copy, all pass.

**Runs** (MEASURED). My eleven and my thirty pass; the `allow` line only quiets clippy, nothing is weaker.
`test-history.py`: 25 pass. The crate: 367 passed, **1 failed**, 5 ignored: `two_hands_at_once_lose_nothing`, 201 lines
for 200. Alone 0 of 40; 24 copies at once, 4 of 288. The cause is C (DERIVED): one hand opens the file after the
other's first step, gives a bare number, is believed only up to line 0, and its honest step is set aside.

- **C. Refuse a bare number, always, and an agent's step through the door that gives none.** *Round the person:* the
  names that Strehl gives come again with the numbers. "Agent 1" writes three steps, the end goes, the person sets
  exposure 0.5, a new agent is named "agent 1" too and makes a step. The first one's bare 3 then counts up to that
  step: exposure is 0 again, `unseen` empty. *Against the honest:* a bare number after a person's step that was seen
  sets the agent's step aside, "after you last looked", which is false. *No number* means "all of them": the same
  setback. "More than one author" would not do as the rule: here two have one name. Refusing costs only tests: four of
  mine (not `again_8`, which passes) and five of the lane's have to give the check. The bench gives it: 25 pass with C.
- **D. The rest of A, one condition.** A newest line spoilt in an editor that saves without a last line end still
  counts as a power cut, and an agent writes into the hold: a text that ends in its check was written whole. And two
  power cuts in a row shut the history for good: what counts is the line end of the *file*. Right already: the last
  two lines spoilt, a line end in a string, two line ends, CR LF or zeros at the end.

**B, read.** With both checks it keeps its word: a check covers the one before it, so it stands for all that came
before. Six stale, half or wrong pairs were refused under the lock, no step written. The bench keeps number and check
as one, and only `S.history()` lets it go on. False is one promise: a bare number leaves the person's word standing.
