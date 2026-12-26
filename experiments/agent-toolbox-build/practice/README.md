# The toolbox in practice: five first uses

*Five agents got the paragraph of `AGENTS.md` that opens the toolbox, one task each in an owner's words
([tasks.md](tasks.md)), kept windows and finished masters, and nothing else: no hint which call to use.
Each kept a diary. This page ranks what they met and says what was mended. All of it is author-run, but
for the reading of the changed pages.*

**In short.** Each found the right calls within minutes, mostly by the owner's own words, and each
came to an answer that its evidence bears. The card's queue cost them most. Of the toolbox, three
met a door first that no page showed: how to open a window that is kept already. The dearest silence
was that no call says how dark a picture came out: it cost some 40 minutes. After that came three
answers that were true and sent one the wrong way.

## The tasks

Minutes are since the start, as each agent wrote them. Most of the waiting was for the graphics card,
which other jobs wanted too. They are no timings.

| Task | Done | First right result | Picture |
| --- | --- | --- | --- |
| [1](diary-1.md): a torn gold glint, why, and mend it | yes | the hole seen at 5, why at 9, mended at 16, finished at 38 | [before, after](result-1.jpg) |
| [2](diary-2.md): where the dragonfly loses most, at three places | yes | where at 16, why at 39 | [shots, picture, cure](result-2.jpg) |
| [3](diary-3.md): pale metal, and one small tool of its own | yes | tool put and found at 4, fault known at 38, cure seen at 81 | [as it is, two tools](result-3.jpg) |
| [4](diary-4.md): three versions, one darker, all taken back | yes | a page at 45 that was far too dark; a right one at 87; all taken back at 112 | [A, B, B darker](result-4.jpg) |
| [5](diary-5.md): which master, may the capture begin, what may go | yes | how made at 2, which at 11, disk at 21, capture at 37 | [four masters, one shot](result-5.jpg) |

What the owner would have from it:

- **The torn glint can be made whole from the shots.** Plane 140 holds the gold drop. The merge has a
  hole there, filled with the darkest plane. The mean of planes 139 to 141, laid in with a soft mask,
  brings it back, and nothing is drawn.
- **The dragonfly need not be shot again** for the three places. One cause at all three: beside
  something very bright the sum falls too low, and the last clamp lifts it to the darkest plane.
  With the haze rule 105 weak cells of 1,770 become 27, for slightly more stray light (0.69 to 0.82
  %). That is one window, about a twelfth of the picture, in the merge before the glint layer and
  the restoration, and the rule is not cleared.
- **It is hardly the scarab's metal that goes pale:** 0.6 % of the bright pixels are pale. What
  looks like plaster are the grey, matt floors of the pits. The tool on the shelf for pale metal
  does nothing there. The agent's own tool of 16 lines, [chalk](chalk/chalk.py), takes the floors
  down by 2 to 3 stops at the two places looked at, and leaves the metal. The price: some pits look
  like dark holes, and pale hairs sink too. Nobody has judged it yet.
- **Of the four dragonfly masters `both` is the one to work on**, but at two places `off` keeps a ridge
  and a hair that the glint layer flattens.

Tasks 1 and 2 met the same fault by different ways. It is known: `qf-pitdiscs.md` in
`experiments/quality-fixes-2026-12-18`. These are two more animals, or places, to try its cure on.

## What they met, the worst first

*Misleads: a true or false sentence that sends one wrong. Silent: nothing says it.*

| | What | Who | Kind | Now |
| --- | --- | --- | --- | --- |
| 1 | No page says how to open a kept window by its folder. Up to three searches, then the source | 1, 2, 3 | silent | mended: `window(folder)` |
| 2 | `lost` said "IN BOTH ... a new light" over bare skin, for a glint beside it had the most detail | 2 | misleads | mended: words, and `plane=` |
| 3 | Three versions came out nearly black, and no line of `offer` or `develop` said so | 4 | silent | mended: a line on each picture |
| 4 | `peek` missed a dark foot, and asked three times about ends "0.1 stops off the ground" that are plain to see | 5 | wrong | its page says so; the call is as it was |
| 5 | `renders`: a tie went to the newer file unsaid; "Nobody says whether that was cleared", though the list of switches does | 5 | misleads | mended |
| 6 | No page says what of the toolbox's files may be deleted | 5 | silent | mended: page `disk` |
| 7 | Which calls wait for the card, and which start the engine without waiting | 1, 3, 4, 5 | silent | mended: page `queue` |
| 8 | "torn glint" led nowhere; `texture` as a search of a whole window stood on no page | 1, 2 | silent | mended: words, and the page of `lost` |
| 9 | `field(S, 'body', points)`: "body is handed out", which it is not | 3 | wrong | mended |
| 10 | `put` of a function left its `small()` and `harm()` behind without a word | 3 | misleads | mended: it says so |
| 11 | `replay`, `by_size`: memory "at size 800", though it follows what the window kept | 1, 2 | misleads | mended |
| 12 | `ask` wants a photograph with a master, and takes one question | 5 | missing | its pages and the refusal say so |
| 13 | `undo`, `keep` and the history are written in `history.py`, and no page leads there | 4 | missing | open, see below |
| 14 | `develop(S, version=..., out=...)` refused a picture that a function had made: "is a file already" | 4 | wrong | mended |
| 15 | A deleted question gave its number to the next one, so an old page could answer the new question | 4 | wrong | mended |
| 16 | A hit on `pure` did not say that it leaves grey alone | 3 | silent | mended on its card |

## What was mended

On the branch `impl/tb-practice`, in `scripts/bench`, no code of the engine. Each has a test
that fails on the code before, some only because the call or argument was not there, and passes
after. Of twelve searches after their diaries 5 led to the right page before, and 12 do now.

- `window(folder of a kept window)` opens it. It reads, writes nothing there, needs no shot, and refuses
  what it cannot do.
- `lost(..., plane=)` reckons from the plane that you name. On the dragonfly, with `plane=106`, it
  turns the wrong "IN BOTH" at 3144, 3436 into "IN THE SHOTS ONLY", with 0.24 of the detail kept
  (MEASURED). A blurred plane reads so too: the eye must choose the plane.
- `develop`, `look` at a whole and `offer` say how bright the animal came out: "half of it at 2 of
  255 or darker". Under 5 they say that this is as good as black. That figure is a choice (ARGUED).
  Of the black beetle's plain picture, which misled practitioner 4, it now says "half of it at 1 of
  255 or darker" (MEASURED).
- `renders` reads the list of switches and tells how it breaks a tie.
- `field`, `put` and `stack` refuse, or warn, with a way on.
- A picture that a function made and that was kept under a name is written to a file by that name.
- The number of a question is not given out twice while `last.json` stands. It lies beside the
  questions of the photograph and holds the number of the last one.
- Two pages, `python scripts/bench queue` and `python scripts/bench disk`. The first screen is as
  long as it was, 45 lines.
- The toolbox names no folder of one PC any more. `render.held` had one written in for the lock. Now
  `BENCH_LOCKS` alone names the lock's folder, for all calls. Without it no lock is taken, and
  `render.held` says so. A PC that carries several jobs at once writes how many into `slots.txt` there.
  Since the guards were merged, a window that has to render waits for its turn there too. Without the
  name it looks at the free memory once. A study takes no turn.
- One test waited three seconds for a program to start, and failed on a busy PC. It waits for the event
  now, and still fails where a lock is given back that is no longer one's own.

## What the reader said

An agent who wrote nothing read each changed page against the code and ran what needs no engine. It
called the pages of `texture`, `by_size`, `why`, `undo`, `help`, `field`, `put` and the guards true.
On the others it found some twenty sentences that were not so, or so only sometimes, and nine
faults. The worst: a blurred plane that one names in `lost` also read "the merge lost it", and
`how_bright` counted the ground as the animal where no ground was found. All were mended but one,
which is older: a changed picture's scratch copy is gone if `tmp` is deleted while the session
lives. The page `disk` now says when `tmp` may go. The same reader read them once more, with the two
mends that came from practitioner 4 (rows 14 and 15) and this record, and named 18 points more. All
were taken.

A second agent who wrote nothing then read every sentence that had changed since, the pages `queue`
and `disk` whole, and the code of the queue, which it tried with over a thousand holds. No two jobs
met in one slot. It named eleven faults of the code and fourteen of the words. The worst: where
several jobs may run, a big job lost its place again and again to small ones. All were taken but two
of form and one of the code, which the page now tells: jobs that start in the same second count the
same free memory. It read the answer once more and named four faults of the code and seven of the
words. The worst: a lock left by a killed job, and two jobs short of memory, stopped the whole
queue. Those were taken too, and nobody else has read these last words. The renderer and `look` now
go one way to a lock, so that they cannot differ. What needs the engine is tested by the author
only.

## What is open

- **Several questions on one page, before there is a master.** Practitioner 5 wrote the page by hand.
- **Many planes beside the merge.** Practitioners 1 and 2 wrote such a sheet by hand. Practitioner 5
  laid four masters beside one shot by hand.
- **The numbers of a function are kept nowhere.** A kept picture says "own code 'lacquer'" and not with
  what values, so the next session cannot make it again. Who made a picture, and when, stands in the
  notes and is never printed.
- **The history.** `history.py` holds `undo` and `keep` and wants the program `strehl-history`. Another
  lane works on it.
- **`BENCH_SHELF` does not stand in `AGENTS.md`.** The first screen and the README of the bench name it
  now. A session that reads neither does not find a tool that an earlier one put there.
- **Older scripts name folders of one PC, most as their defaults:** `check-defaults.py`,
  `gallery.ps1`, `gallery-ab.ps1`, `finalpass.ps1`, `render_all.ps1`, `render_table.ps1`,
  `trend.py`, `hotpixels.py`, `halo_rank.py`, `crop_set.py`, `check-potency.py` and
  `measure-refusal-flags.ps1`. They are no part of the toolbox.
- **`t.used`** counts light far above white, which nobody sees: it said "4.5 % moved" of a tool that
  changed next to nothing in the finished picture.
- **`white=` of `pure`:** no call gives the light that the curve shows as white. By hand it was 8 lines.
- **`peek`:** the end of a leg is compared with the ground at its tip, and the outline runs some pixels
  outside the skin. That is what seems to make the "0.1 stops" (ARGUED).
