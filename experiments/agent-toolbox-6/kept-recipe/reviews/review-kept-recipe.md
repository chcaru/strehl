# Independent review of the design "a kept recipe" (commit 0907c9e53)

## A. What the first 25 lines tell the owner, written before anything after them was read

**He is told:**

- The toolbox can end in something that the engine runs by itself, with no Python and no compiler. The
  answer is a flat "Yes".
- The thing is a small folder: settings, masks and other data, and a short shader text where needed.
  The graphics driver compiles the text in about a second.
- Much of it exists: a merge from a recipe file, and kept pixels laid through a mask in develop.
- A trial at one place of 2,048 px worked to the eye and missed the author's own line by number: 106 of
  41,954 mixed px, the worst a seventh of an 8-bit step. The cause and the cure are "known".
- Five gains in order. With 1 and 2 the glint mix runs without Python; with 5, so does the chosen look
  of the green scarab.
- Python stays for finding and judging. A port is some 25,000 lines and is advised against.

**He is asked:** nothing in these 25 lines. A reader who stops here does not know that there are
questions, what they are, what a gain costs in work or time, or what he gets when.

**What a first reader cannot tell from these lines:** whether "with 1 and 2 the glint mix runs without
Python" counts the restoration (gain 3 is about it); what "no compiler" means beside "the graphics
driver compiles"; whether the PC needs a strong card; how much of a chosen look would be stored pixels
and not steps; what happens to the folder when the engine changes.

## B. Verdict

**NOT YET. The mends are to the text, not to the idea.** The core claim holds: today's Strehl, with no
Python and no installed compiler, made the author's picture again from a file of data, byte for byte.
But the design tells the owner less than he needs in four places: what becomes of the look he chose,
what happens when the engine changes, that a card is needed, and that the picture was built from two
finished merges. And three points of the form would do harm if built as written.

Mends, shortest first:

1. **The format number.** Under `format = 1` today's Strehl takes the new recipe, drops all its renders
   and steps, and says that it may run. Keep the number at 0, where unknown sections stop.
2. **The placement map holds the capture's folder name.** Strip it, or say that recipes stay private.
3. **Data on one merge must name that merge.** Add its hash to the step. Today nothing notices.
4. **Question 1 in two halves.** Build K1 now; K2 after the owner has seen the mix (rule 57).
5. **Question 3 as it is.** For the look he chose, "finished pixels" is the whole animal.
6. **Say what an engine change does**, and that the look as shader text needs a card.
7. **Gain 1 again, with its real shape:** a process for each render, side files, the record.

## C. The nine points

### 1. The summary

| Statement | Read |
| --- | --- |
| No Python and no compiler: yes | VERIFIED for merges and layers today. Gains 1 to 5, and any new *kind* of step later, are Rust that is built once |
| The driver compiles a text in about a second | MEASURED by the sockets study, for merge functions. A text for the look was not tried |
| It missed the strict line | said plainly, with the right figures (MEASURED again) |
| "Python wrote one data file, then Strehl made the picture alone" | **incomplete.** Strehl began from a finished merge, and the file held finished light of a second one. No shot was read |
| "With 1 and 2 the glint mix runs without Python" | **half.** It gives the mixed master in Strehl's plain look. The trial wears the look A2, which waits for gain 5 |
| "with 5, so does the chosen look" | ARGUED, and the design says so only in its last section |

It does not say: that a card is needed for text; what a changed engine does; that gains 1 and 2 leave
the chosen look a stored picture; how large the work is. The four questions stand under the summary in
one paragraph; a reader on a phone can answer them, but not weigh them.

### 2. The stock

Nine rows of the chosen finish (`finish.toml`) held against `prep.py`, `matte.py`, `rim.py`, `hairs.py`,
`dust.py`, `make.py`, `light.py`, VERIFIED:

| Rows | The design's sorting | Read |
| --- | --- | --- |
| upright; the frame | today, Plate | right. But `develop` reads the plate from a side file, only with `--side-files`; gain 1 must carry it |
| outline, rim, hairs, hold | data, one mask | right. The look also *reads* the outline inside its blurs (`nblur`, `aw`), so gain 5 needs it as a map, not only as black on top |
| level | data | right, 1,188 x 792 numbers. It hangs on this merge and on the outline before the hairs |
| crumbs, fill | data, a layer before the curve | right. 0.14 % drawn |
| look | text later, frozen until then | right that it is sums and blurs of 1 to 10 px |

**How much would be frozen.** By steps: after gains 1 and 2 the engine works out one row of nine, the
turn and frame. Four rows are one mask, three are data on this merge, one is frozen. By picture: the
look is a value for every lit pixel, so **the whole animal is frozen: 18.2 million px, 30 % of the
frame, and the rest is black** (MEASURED, `share.py`). The other data then have no effect, nor has
the merge: I froze the look A2 of the cut as one layer after the curve and laid it on two masters of
different places, which differ in 100.0 % of their values. The two pictures came out **the same: 0 of 12,582,912
values differ** (MEASURED, `a2.py`, `run4.sh`, `hold4.py`). That is a picture and not a recipe. With
gain 5 it is a recipe: 0.14 % drawn.

**The glint mix.** Every step is sorted rightly. With gain 2 only the mask is data: 1.56 % of the
picture, 5.0 % of the animal (MEASURED). The prototype itself is "frozen pixels" by the design's own
table, for its file holds the second merge's light. The wall between the two cures is real: both are
switches that are read once in a process, and the refusal stands in `pyramid-pit-floors.rs` (VERIFIED).

The example leaves out `STREHL_GLINT_LAYER_CONSERVE = 3`, which both merges had. It is marked as
shortened, but a reader who copies it gets another picture.

### 3. The form

Today's format exists as said: `recipe.rs`, `format = 0` (VERIFIED). Plants, with the program of main
on a made-up stack of three small dummy files, `--recipe-check` only (`run3.sh`), and with `develop`
(`run1.sh`, `run2.sh`):

| Plant | Today | By the design |
| --- | --- | --- |
| one byte of data changed, or gone, or for another size | refused, no picture (MEASURED) | refused |
| another stack | refused (MEASURED) | refused |
| another placement | a warning (VERIFIED) | stop |
| another program | a warning, exit 0 (MEASURED) | **not refused**: a difference is printed, nothing stops or marks |
| a changed text | no code yet | refused by its hash |
| the same data on **another merge** of the same size, and on another place | **taken, exit 0, no word** (MEASURED) | promised, but no field names the merge |
| **the design's own recipe, `format = 1`** | **"it may run here", exit 0; `needs`, `[render]` and `[step]` "not understood, kept"; no switch in force** (MEASURED) | the design says it stops |
| the same text with `format = 0` | refused by name (MEASURED) | |
| `recipe.toml` itself edited | nobody can tell | nobody can tell |

- **The number is the trap.** `recipe.rs` refuses unknown sections of its own format only, and keeps
  those of another. So `needs` protects from no program that exists. The sockets review counted on that
  refusal, too.
- **Old recipes.** Raising the number turns today's refusal of a misspelt section in every format 0
  recipe into a warning (VERIFIED by reading). The design does not speak of it. Rule 56 is met only if
  format 0 keeps its own strict reading.
- **A folder name.** The map's text has a line `stack-name` (`warpmap.rs`, `to_text`), the directory
  of the capture. The design puts the map itself into `data/`, under the hash of that very text. A
  committed recipe would publish it (VERIFIED by reading; no map was opened).
- **Compacting a capture** gives it another identity (VERIFIED, `recipe-run.rs`). A kept recipe then
  refuses its own photograph. The design does not say so.
- The proof's crops have no places in the example, so nobody could compare them.

### 4. The prototype

Run again in my scratch, same place, same program (MEASURED): line 0 holds, the data file has the same
hash, and six of six pictures compared have the author's bytes. Every figure of the author's tables that
I made again is the same, `why.py` included.

- **Fixed before, left alone after:** VERIFIED. `pass-lines.md` was committed seconds before the first
  picture was written, and is unchanged since. `why.py` came later and says so.
- **The cause is right, and I showed it in the engine itself,** not by an imitation of the rounding.
  The same light and mask, laid as several layers sorted by brightness, each with its own range:

| Layers | Most | Px over 16 | File |
| --- | --- | --- | --- |
| one, as tried | 36 | 106 | 6.3 MB |
| two | 18 | 3 | 12.1 MB |
| **three** | **15** | **0** | 17.8 MB |

  **So today's Strehl meets the failed line with no build at all** (`mine.py`, `run2.sh`). I chose the
  splits after seeing the failure, so it shows the cause and does not undo the verdict. It weakens
  "exactness" as the reason for gain 2. The reason that stays: a mask lasts, copied light does not.
- **It is not quite the right line.** It was read in Strehl's plain look. The look A2 lifts the dark by
  about four stops, and there the same file misses by more: **most 138, 4,689 px over 16**; as 8 bits
  1,669 px by one step (MEASURED, `a2.py`; the pit cure alone: 49,840). That run took the whole cut as
  animal and its level map from the cut, so it is near A2 and not A2 itself. By eye, native and doubled, I
  see no difference at the worst place. A line belongs to the look the recipe ends in.
- **One claim is wrong.** Where the master has a record, the developed picture's record does name the
  colour limit, as a debt (MEASURED). It is missing only for a master without one, as here.

### 5. The gains, in order

| # | Read |
| --- | --- |
| 1 | **Too small a guess (ARGUED), and not only "joins what exists".** Today's half of it is 1,268 lines without tests. The merge's switches are read once and kept for the life of the process: `one_exposure_default` and `pits_default`, the two that tell the glint mix's renders apart, both are (VERIFIED). Two renders in one command need a process each. Then side files, `needs`, the measured numbers, the record, the proof. I would say twice the lines |
| 2 | The size is fair. K2 cannot run as written: the pit cure's master has no `.made.toml` beside it, only a `run.json` (VERIFIED), so its placement cannot be asked |
| 3 | **Possible as described** (VERIFIED). `restore` takes ready kernels in place of measuring, and the glint layer goes the same way. Missing: a way in for a whole render, and the kernels are noted only while a window waits |
| 4 | Fair. Main has since gained a strict compiler and a rule door, which help |
| 5 | A guess of 600 to 900 beside a rule door that is 1,371 lines for one function. Its memory is no wall: `light.py` works in strips with 42 px of margin |

**Off costs nothing:** believable for all five by reading, shown for none.

**The glint mix through gains 1 to 3:** yes, one recipe, run alone, restoration shared. But (a) it gives
the master in the plain look; (b) sharing the restoration changes the second merge, so it is not the
trial's picture and has to be looked at again; (c) the program that made the pit cure is gone, and
today's gives it nearly and not to the bit (its record, three windows); (d) two whole renders.

The order is right. Gain 3 after a look is right.

### 6. Shader text, not modules

It shuts out finding: joined regions, distances, outlines followed point by point, medians along them.
Four of the nine rows are that (outline, rim, hairs, crumbs), and so is the search for a source in the
fill. The design keeps them as data. Sound. It costs three things:

- **A card for the look.** Develop runs on the processor today, on any PC (VERIFIED: `strehl-edit` has
  no card code). With gain 5 the look needs one. The body says so, the summary does not.
- **No second fold to check by.** Unpatched, card and processor give the same bytes (MEASURED by the
  sockets review on two windows). Patched, they do not, for nothing changes the processor's twin.
- **Another card** is UNVERIFIED, and the design says so.

A recipe *without* text should run without a card, as a merge does today. The design's "Strehl and a
graphics card" is stricter than need be.

### 7. "About 25,000 lines"

MEASURED: 24,845 lines in 55 files. Of these 17,890 are code, 3,724 help text, 201 comments and 3,030
empty. The five libraries are all used. For the owner's question the fairer pair is: 18,000 lines of
code for everything, against 605 lines for the programs of the finish he chose.

### 8. What is missing

1. **The engine changes.** A switch may be settled or renamed, and the recipe is then refused. A
   function that a text replaces may change, and the text must not run. Either way the recipe is dead
   until somebody mends it. One cheap answer is not weighed: keep the program (38 MB) beside the recipe. The
   pit cure shows the need: its program is already gone.
2. **"Same" for another program.** The proposed line asks for *no* difference outside the pixels a step
   names. A newer engine may move pixels anywhere. That line suits a mix, not a new engine. And three
   crops of 400 px are 0.8 % of the picture (DERIVED).
3. **What a failed proof does:** stop, mark, or only print.
4. **Where recipes live:** public or private. They hold crops, outlines and the placement.
5. **The desktop:** it refuses to export a marked master today, and all three recipes in the repository
   carry debts. So it first needs to write marks. That is the first thing in gain 7, and it is not named.
6. **Two whole renders** for one glint picture, about 30 GB of memory each while they run.

### 9. The four questions

| # | Right question? | Default |
| --- | --- | --- |
| 1 | two in one | K1 yes. K2 **after he has seen the mix**: rule 57 asks it, and the design's own table says "half" |
| 2 | a builder's choice, not the owner's | sound; tell him, do not ask |
| 3 | yes, but it hides its size | yes for small places. For a whole look: only as a stopgap, called a picture |
| 4 | yes | later, sound |

Not asked, and his: may a recipe need a strong card; when the engine changes, keep the old program or
take the new picture; are recipes public.

## D. Sentences ready for the summary

1. "The trial began from two merges that were already finished. No shot was read."
2. "With 1 and 2 the glint mix comes out in Strehl's plain look. The look you chose needs 5. Until then
   it can only be stored as a finished picture of the whole animal, which no better merge can improve."
3. "In your chosen look the miss is larger, about half an 8-bit step, and it still cannot be seen.
   In Strehl's plain look, three layers in place of one meet the line." (The reviewer's runs.)
4. "A recipe with shader text needs a graphics card. One without does not."
5. "When Strehl changes, a kept recipe may stop, or give a slightly other picture. It must say so. To
   have the same picture for good, the old program has to be kept with it."
6. "Build 1 now? Build 2 once you have seen the mix?"
7. "May the chosen look be stored as finished pixels until step 5 exists, marked as a picture?"

## E. What was not judged

A whole picture; a run from the shots; the look as text; another card; any time. The refusal of the
two cures together was read and not provoked. Gain sizes are judgement.

## F. Commands

In `G:\strehl-work\tb-review-kept-recipe\probe`, with `strehl-main-6fb285dc6.exe`. Each run of the
engine had a card turn (`bash turn.sh bash <script>`). `make.py`, `hold.py`, `why.py`, `engine.sh` and
`turn.sh` are the author's with my paths.

```
python -B make.py                      run1.sh     python -B hold.py own | given
python -B why.py make                  WHY=1 engine.sh given     python -B why.py hold
python -B mine.py make                 run2.sh     python -B mine.py hold
python -B a2.py                        run4.sh     python -B hold4.py
python -B share.py                     run3.sh
```

The larger pictures were deleted afterwards; the scripts make them again. Nothing was built,
merged, committed or pushed. No action was refused.

**By hand, because no call of the bench did it:** a place cut out of a master; a layer outside a
history (`_write_layer`, private); the engine started with an empty environment; two pictures held by a
line, inside and outside a mask; a finish's look on a cut; a recipe checked on a made-up stack; lines
counted by kind.

The bench was searched for four of these at the end and named nothing that does them (MEASURED).

**Two numbers.** 166 lines by hand, besides the author's scripts, against no public call of the bench
and one private one. About four minutes from the start of the record to the first result that one
command repeats.

## G. The look at the mends

Head `9fcff3136`, read whole against section B. No new measuring, but for counts in two files.

**Verdict: SOUND TO PUT BEFORE THE OWNER, with the three sentences below changed.**

| Mend | In? |
| --- | --- |
| 1. Format number | yes. It stays 0, and gain 0 closes the door for later numbers |
| 2. Folder name | yes: private, the name line left out, every file searched. But see "one contradiction" |
| 3. Data names its merge | yes, `made_on`, and another merge stops it or marks it |
| 4. Question 1 split | yes. K2 waits for the owner's judgement |
| 5. Sentences | yes, all in |
| 6. Gain 1 | yes, 600 to 800 lines and a process for each render |

**The summary.** True, but for "only keeping the old program prevents that": the body says rightly that
even then bytes are not promised, for the card's driver is not kept. The absolute wording was mine. It
leaves out one thing: the owner is now asked about step 1 alone, and is not told what step 1 alone gives
him. "36 off, 16 allowed, a step is 257" is hard to read on a phone. The questions stand below line 25.

**One contradiction in the body.** `settle` writes nothing if any file of the folder holds a drive path,
and by question 3 the old program lies in that folder. Main's program holds such paths: 1,058 matches
of a drive path (VERIFIED, counted, not printed). So with the default "yes" `settle` would always
refuse. The program should lie outside the recipe folders, once, named by its hash.

**Smaller, for the builder, none for the owner:**

- "Under `format = 1` it ... sets no switch" holds for switches under `[[render]]`. One under the old
  `[merge]` would still be set (by reading `recipe.rs`).
- A layer in Develop's settings refuses unknown fields (`layers.rs`). Naming its merge there needs a new
  settings number, or an older Strehl refuses all edits of the photograph (rule 56).
- A recipe that starts a kept program starts whatever file lies there. Its hash is to be checked first,
  and against a list outside the folder.

**The four questions** are the right ones. The defaults are sound.
