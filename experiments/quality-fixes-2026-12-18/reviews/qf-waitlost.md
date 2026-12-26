# Review of qf-waitlost: a wait on the card that ended is no lost device

Independent review of `impl/qf-waitlost` at fc2ed0bad against main e7aa61d6a. The author's record is
`qf-waitlost.md`. Labels as in AGENTS.md. The reviewer proposed the point X(a) that the branch builds,
so section 1 looks for its faults first.

## Verdict

**MAY MERGE.** Pixels are main's, the false alarm is gone, and a real loss is still seen. One thing is
worth a small later lane (W1): in two of the four places the mark costs more than the lost word.

## 1. Can a healthy device be marked lost?

- **Not by a slow card (DERIVED).** The 2 s start once the copy itself was waited for, and that wait has
  no limit. A card at 100 % for minutes only makes that wait longer.
- Two things must both be true: the callback has not run 2 s after its copy ended, and wgpu stopped a
  poll since it was asked for. Then the callback was either thrown away, or another thread holds it.
- **Which of the two was measured.** A guard inside the callback tells "dropped without being run" from
  "only late". In four stress runs on the merged head (106,294 read-backs, 37 stopped polls) one
  callback went, and it was dropped, not late (MEASURED). None was late.
- Where the word is missing without a stopped poll, the old error stays.
- For the upload buffer the mark can only replace an error that would stop the render. For the maps the
  earlier look adds one new case: a callback that another thread holds for 2 s, with a stopped poll
  since, was picked up a frame later before, and is a loss now. Not met.

**What a "lost" costs.** 10 s, then the pass from its start, with the same pixels. The solved alignment
and the journals are used again. It cannot loop (VERIFIED in `gpu-lost.rs`): the first loss of a render
goes to a fresh device, the second to the processor for the rest of it, and there is no third. On a
whole heavy stack the price is therefore up to one whole pass, and after a second loss a slow one.

**W1 (not blocking; it is main's behaviour today).** The mark is needed for the upload buffer only.

- The admission maps are for the desktop's live view. The code says there: "an observer never fails
  a render". Now one missing map repeats a whole pass.
- The group check answers any error by going on with the processor for the rest of the process. Now it
  does that AND the pass begins again.
- Better there: go on as with the first patch, without the mark, or ask the buffer itself, which is
  mapped all the same. The maps would skip the one that is missing.

## 2. Can a truly lost device go unmarked?

No (DERIVED). Only the one assertion is let pass, by the beginning of its text. The loop then looks at
the flag and polls again, and wgpu reports a real loss there with its own callback and other words. An
assertion on a destroyed device leaves the lost callback in place for that next poll. A mapping that
waits looks at the flag every 0.1 ms and ends at once.

The count cannot miss a guilty poll. The word is thrown away before the poll's stop is counted, and the
number is read before the mapping is asked for. It can only count one too many.

## 3. The earlier look at the oldest map

- It changes neither order nor content (VERIFIED by reading): the maps still leave from the front of the
  same queue, by the same function. It does nothing while no poll was stopped since the oldest was asked
  for.
- The maps go to the desktop's evidence file only. No pixel is made from them.
- MEASURED on the made stack with shorter exposures, with the desktop watching and the switches of the
  chosen pictures: main's program and this one give the same picture, linear master, evidence file and
  live file, on the card and on the processor.

## 4. Who was right about the admission maps

**The author.** My record of qf-testsgreen says that a missing word stops the render "in the first two"
places, the upload buffer and the admission maps. For the maps that is wrong. `emit_gpu_support` in
`merge_cmd.rs` turns the maps off, says so, and the render goes on. Only the upload buffer stops it.
My run below shows both.

He is right as well that the lost word is less rare than my first number (1 of 184,671). In my four runs
it was 1 of 106,294, and in his, beside renders, 8 of 10 runs lost one. All of them are loads made for
it. How often a real render meets it is UNVERIFIED.

## 5. His gap 6, closed on the merged head (MEASURED)

The programs `strehl-base`, `strehl-new` and `strehl-planted` are the author's (SHA-256 42d90257b107,
a2b915e4f5bc, 260404e185e3); the last two were built after the merge. The test programs are my own
build of fc2ed0bad with his `plant.py`.

| Render, desktop watching | Result |
| --- | --- |
| main's and the new program, card and processor | all four the same pixels |
| a map's word thrown away | pass again on a fresh device; the same pixels |
| the same without the mark (first patch) | maps stopped, render went on; the same pixels |
| an upload's word thrown away | pass again; the same pixels |
| the same without the mark | STOPPED: "GPU upload buffer was not re-mapped" |

| Test | Without the mend or the mark | Now |
| --- | --- | --- |
| 32 short waits beside polls | false loss after 94 rounds | (author: 8 of 8 pass) |
| upload buffer's word | fails, "was not re-mapped" | passes |
| admission maps' word | fails, "a copy did not finish" | passes |
| group check's word | fails, "never mapped it" | passes |

One run each. Other lanes' jobs were on the card.

## 6. Rule 51, by reading

Nothing is counted per poll: the counter is written only when wgpu stops one. A frame reads it once per
upload and once per map, and once more when the maps are collected. That is one atomic load each, with
no list, no lock and no allocation. The 2 s wait is reached only where a word is missing. No timing was
taken, by the author or by me.

## 7. Not checked

No whole real stack, no suite again, clippy not again. T1, T2 and T4 were read and do what they say.
