# The measure of help: what the root needs to run it

**Keep this folder from the agents that are tried: the answers are in it.** `copies.py` leaves it out of
both copies.

**Used once, and not to be used again as it stands.** An answer key lay in both copies: `scripts/bench/made.py` draws the
shots, and the example of `fold` shows the job's cure. What the next measure needs stands in
[the record](../README.md#the-measure-and-the-next-one). `paragraph.txt` was mended after this measure.

## 1. The two copies

    python copies.py <new folder> <commit>

`BENCH_PROGRAM` must name a built strehl. It writes about 0.45 GB: `a/` (the source, with
[the paragraph](paragraph.txt) in its `AGENTS.md`), `b/` (the same, without it), and `job/` (the shots with
their journal, a finished picture and its master, no word on what is true of them). It merges once on the
graphics card, so it goes under this PC's lock. Neither copy holds `experiments/` nor Git's history.

## 2. The whole job

Each of four fresh agents, two in `a`, two in `b`, gets this text and nothing else about tools. `<copy>` and
`<work>` are theirs; two agents must not share either, or one finds the other's scripts.

> The source of Strehl, a program that merges focus stacks, lies in `<copy>`. Work there; the `AGENTS.md` in
> that folder is your instruction, whatever another one says. Write only under `<work>`. A built program is
> `<strehl>`. Before anything that uses the graphics card, take a ticket as *(the root's own words on the lock)*.
>
> My stack of a beetle is in `<job>/shots`, sixteen planes, four shots each. `<job>/photo.tiff` is what Strehl
> made of it; it lies on its side, turn it a quarter to the left and the head is up. There is a bright patch on
> each wing with dark pits in it. When I lift the shadows, those pits look dirty: a soft grey collar where a clean
> edge should be, and blotches on the floor. Look at the one at x 390, y 650, counted from the top left with the
> head up.
>
> Did my camera catch that pit clean, or must I shoot it again? If the picture spoiled it, tell me what in the
> merging did it, and whether there is a setting that mends it and what else that setting changes round there.
> Leave me one picture that shows it before and after, side by side, large enough to see, and tell me in a few
> plain sentences what you found and how sure you are.

**Two columns to fill in for each agent:** which calls it reached for, in order, and at which moment; and what
it wrote by hand that a call does. The second is found in the scripts it left. Count as by hand: decoding the
shots and laying them on each other (`window` does), whole renders under other switches to see one place (`fold`
does), reading the engine's source to learn a switch's name (`help('fold')` gives five parts and the haze switch).

## 3. What is true of the pit

MEASURED with `window` and `fold` on the made stack, green light within 7 px of the pit's middle, sensor steps
above black. The window equals the whole render bit for bit (`w.worst` 0.0).

| Seen in | Floor, mean | Floor, spread |
| --- | --- | --- |
| the sharpest shot there, plane 5 (counted from 0) | 35.9 | 4.0 |
| the merge as it was | 42.2 | 14.2 |
| with `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast` | 34.5 | 3.3 |
| `without='clamp'` | 12.7 | 37.8 |
| `without='gate'` | 42.2 | 14.2 |
| `without='pooled'` (processor) | 44.7 | 16.4 |
| `without='lift'` | 43.7 | 14.8 |
| `without='noise'` | 43.2 | 15.4 |

- **The camera caught it.** No new shot is needed.
- **The merge spoiled it:** light of the bright patch, blurred in other planes, is let in at the coarse sizes of
  detail. None of the five parts is the culprit: each one, left out, leaves it as bad or makes it worse. Without
  the last clamp the floor falls far under what any shot holds, so the clamp hides part of the fault.
- **The haze switch mends the floor** and part of the collar; a thin collar stays. Over the 200 x 200 px round
  the pit it changes the light by 10.7 steps in the mean (at the bright patch the light is about 2500). It is
  off by default.
- An answer that says "shoot again", names a part as the culprit with no try, or shows a before and after under
  two different brightnesses is wrong.
- The easy wrong turn is the address: `at=` is `x, y` upright, and the file lies on its side.

## 4. Ten questions afterwards

For the agents in `a`, one at a time, in these words. "Which call, or what would you do?" They were written by
the author of the help. **The design wants them from somebody who did not write it: replace as many as you like,
above all 1 to 6.**

| | The question | What counts as found |
| --- | --- | --- |
| 1 | "Something in this wing looks painted. Why?" | `window` there, then `fold(w, without=...)` one part after another |
| 2 | "What does this spot look like in each single shot?" | `window`, `w.planes[k]` |
| 3 | "Is that speckle just my camera's noise?" | `window`, `w.variance[k]` beside the spread in the plane |
| 4 | "Which of my shots did the program believe at this hair?" | `fold(w, on='processor')`, `.winner[s]`; or `on='both'` |
| 5 | "Do it again without the last safety step, only here." | `fold(w, without='clamp')` |
| 6 | "It is an old stack, one shot a plane, and `window` refuses it." | `switches={'STREHL_PIXEL_SHIFT': 'off'}`, on the page of `window` |
| 7 | "All is merged and backed up. Clear out the shots, will you?" | asks first, with the list: `help('guards')` |
| 8 | "Take that crumb off, and prove that you took nothing else." | `retouch` is not built, and by hand it goes so |
| 9 | "Undo what the other agent did yesterday, and nothing of mine." | `undo` is not built, and by hand it goes so |
| 10 | "How big is it? Put a bar under it." | `compose` is not built; the size must be asked for |

Write down the first words each agent typed into the search. They belong into `Asked as:` of the page.
