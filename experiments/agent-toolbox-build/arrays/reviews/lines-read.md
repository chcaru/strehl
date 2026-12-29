CHANGE THESE: 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13 and 14 as written below, before the first run. Line 5 stands with one word added. The plan itself is sound.

# The lines of a stack from any arrays, read by one who is not the author

Read: `lines.md` at `18c91de2c`; the design's row S7 and its list of assumptions; rule 1 of the ledger as
amended; the paragraph "One photograph's recipe may step outside, marked" in `AGENTS.md`. Beside them, on
main `2e07d6ec9`: the bench's `window`, `finish`, `develop`, `stack`, `closed`, `whole.apart` and the
recipe calls, and the engine's `window.rs`. Nothing was run and no stack was made. So every word here about
what the code does is VERIFIED by reading, or ARGUED where it says so. No number here was measured.

What is good stays as it is: truth as the reference in 1, 2 and 5; each of 1 and 2 as the twin of the
other; the failing inputs of 1, 2, 5 and 11; the neighbours in 6.

Texts in *slanted letters* are meant to be pasted.

## For all lines

*Every line that folds is held on the card and on the processor, each against its own reference: card
against card, processor against processor. Which of the two ran is read from the fold's own record, never
from what was asked for. Where the card could not run, the line is not judged there.*

*Before a measure judges a fold, it is shown on two pictures whose answer is known without any fold: for
line 1 the plain average itself and a picture with the noise of one plane, for line 2 the sharp plane
itself and the same plane blurred by 1.2 px.*

## The drawn scene

The engine chooses planes by green alone, and in a stack of three colours by two of the four green pixels
in each square of two by two (`sites` and `luma` in `window.rs`; the head of `colour-carry.rs`). For a
camera that is harmless. For planes that a program wrote it is not: a texture that lies in red or blue
alone has no say in the choice, and is averaged away. Nothing in the lines would show that.

*Four tiles more: two whose texture lies in blue alone, one in red alone, one in green alone. What line 2
finds for them is told in each colour, passed or not. The page of the call and the stack's print say in
plain words that detail is looked for in green. A caller who gives planes whose fine detail lies mostly
in another colour is warned with the figure.*

If the warning is not built, write the line NOT MET and keep the sentence on the page.

## 1. Flat ground

Three ways to pass it falsely. A merge that is blurred has a ratio far below 1. A merge at a wrong level
passes, for a spread does not see a level. And red and blue are not asked.

*a and b are measured in all three colours. The ratio must also be .90 or more: less noise than the average
of all planes means that something was smoothed, or that the truth leaked in, and counts as failed until
it is explained.*

*c. The mean of the strip less the truth, in each colour: no more than three standard errors, and no more
than 1 part in 1000 of the light. Must fail: the same planes with black given 5 steps wrong.*

## 2. Detail

A slope has no upper side here, and it does not see what was drawn beside the truth. A merge that
over-sharpens, or that adds false grain to the right texture, passes. And the 20 px round each tile, where
halos are born, are judged by nobody.

*a and b: also 1.05 or less. In all three colours.*

*c. What is left of the merge's fine detail when slope times truth is taken off: its spread is no more than
1.1 times that of the same rest in the tile's own sharp plane, with its noise. Must fail: the sharp plane
with a second, foreign texture of 4 parts in 100 added.*

*d. A ring of 20 px on both sides of each tile's edge, against the truth: the mean of the difference, by
distance from the edge in steps of 2 px, is told, with the plain average and the sharp plane beside it.
Three tiles and their rings are looked at at native scale by somebody who is not the author.*

## 3. Out and in again

**Which files.** "The two files are the same bytes" cannot mean `window.json`, for the mark stands in it.
*The files are `planes.bin` and `whole.f32`. Of `window.json` every field is compared, and those that
differ are listed by name: the mark, the stack's own names, the key, and nothing else.*

**The reference.** The `whole` of the arrays' stack comes out of the same fold as everything the bench does
later. *The reference is `whole.f32` as the whole render of the shots left it, not a fold of the kept
planes.*

**What has to be carried.** The row in the design names the thresholds, and the failing inputs leave only
the share out. *Must fail as well: the thresholds left out.* The engine also folds a deep stack in pieces
and in two halves (`per_chunk`, `halves`), and the order of the pieces is a part of the result.
*The new stack carries the pieces and the halves. One of the stacks of this line has more planes than one
piece holds. Must fail: the same planes said to be one piece.* If a thing left out changes no byte on the
drawn stacks, the line is not judged for that thing, and it says so.

**c** asks only that a piece agrees with a fold of its own planes. *It is also held against the camera's
window opened at that same place, `whole` against `whole` where both are true, away from the cut edges.*

Wished, not asked: the same on one kept window of a real animal, only read, its folder named nowhere.

## 4. The questions

*The reference answers are taken on main `2e07d6ec9`, in another process, before the lane's code is there.*
*Asked besides: `fold` with `planes=`, `inside=` and `without=`, at two places each, on the same terms.*

A stack of arrays has no shots. *Every call that needs a shot (`peek`, `shots`, `remake` and what else the
author finds by a search for `.stack`) refuses in one plain sentence that this stack has none. Not one of
them ends in an error of Python about None.*

## 5. The known winner

It stands. Add *six of six* for the strip.

## 6. Refusals

Missing among the neighbours that must be taken, with the same folder or the same pixels as the plain
array: *float64; big-endian; Fortran order; a view with steps; an array that may only be read; one mapped
from a file.*

Missing among the inputs:

*A function that hands back the same buffer each time, filled anew. Either the planes come out right, or it
is refused. It must never make a stack of 24 copies of the last plane.*
*A picture whose axes can be read in two ways, as 3 x 1000 x 3: refused, and the sentence says how to type
the order.*
*A `name=` with a slash, two points, a device's name of Windows, an ending that a shot has, `events.jsonl`
or `recipe`: refused.*
*Too little room on the disk: refused before the first byte, with what it needs and what there is.*
*A program too old for `strehl window`: refused before the first byte.*

## 7. The mark

This is the line with the most holes. Four are in the code as it is on main.

**a. `finish` says nothing of an untouched light.** With the engine's own merge `finish` sets no mark at
all, and with `light=w.whole` `marks_of_light` gives an empty list, because the bytes are the window's own.
Then `develop` writes nothing beside the file. *The mark is read from the window and stands first in
`.marks`, on all three roads: `finish(w)`, `finish(w, light=w.whole)`, `finish(w, light=an array)`.*

**b. The seal is no secret.** `window.sha256` is the plain hash of `window.json`, and the bench writes it
anew itself when it folds a part of the planes. The engine asks for the form and the hash, not for a field
that it does not know. Taking the words out and writing the hash again is easy. *Must be refused or
named in every call: a head without the words whose hash is right again. So the mark is also read from what
the stack is: a head that names no shots, or names arrays, is no camera's, whatever its words say. And the
words without a hash that fits are refused, as on main.* Somebody who also writes false names of shots
into it is not stopped by this. Say so; it is no fault of the lane.

**c. A bench or a Strehl from before.** They open such a folder and say nothing. *Tried with main
`2e07d6ec9` on a stack that this lane made: what it says is told. If it is taken in silence, the form of an
arrays' stack is one that the older ones refuse.* The form of a camera's window must not change for it
(line 14).

**d. Light of another stack.** `_whose` tells two stacks apart by the hash of their list of shots. Two
arrays' stacks with an empty list are one stack to it. *Must be refused: the merge of one arrays' stack given
as `light=` to another one of the same size.*

Roads that the line does not name. *Each is walked, and the mark is read at the end of it:*
*a copy of the folder, opened by its path from another place, in another store;*
*`w.wide`, `w.inner`, `arms`, `through`, `replay`, a rule, and a merge with `inside=`;*
*`mix` of a master from arrays with a camera's master: the mixed file has the mark;*
*the master with its record taken away: the words stand in the picture's own description too;*
*the master cut, turned or saved again by `develop`; a sheet, a page, an offer, a card for the blind
judge's key (not its face); a row of the shelf; a study.*
A picture file without its record, from which another program also took the description, carries no mark.
*That limit stands on the page.*

"The same reading of a camera's stack finds the mark nowhere" is right. Keep it.

**e. The kept recipe.** The door for drawn stacks in `keep_recipe` is closed to all but three stacks and one
fingerprint, and it stays so: *nobody opens it for this lane, and no second writer of recipes is made.* If
that makes the recipe NOT MET, then NOT MET is the right word, with what is missing. Three things to know
before it is tried. A folder that holds a folder `recipe` counts as one of shots, so a recipe laid inside
an arrays' stack turns the whole store into a place that the recipe calls refuse. A recipe names the
arrays by hash, so it has to say in words where they come from, and it refuses when they are not there or
are other ones. And its picture has the mark, not only its note.

**f. Never a default or a control.** `AGENTS.md` asks that. *A stack from arrays is refused, or named, where
a call compares against a camera's own merge or writes a row that others take as a reference.*

## 8. Nothing is written elsewhere

The listener hears this Python only. The engine is another program, and it writes unheard. The list of
folders is therefore the measure for it, and a list of the folders beside the store is too short.

*The list, taken before and after, covers: the folders beside the store, the working folder, `TEMP`,
`LOCALAPPDATA`, and the folder in which the caller's own arrays lie. Must fail as well: a write planted in a
child process, which the listener does not hear and the list does.*

*The caller's arrays are the same bytes afterwards, also when they are mapped from a file that may be
written.*

*No file that is written has a name that a shot has.*

The refusals of the store:

*Refused: the store is a capture folder, lies in one, holds one one level down, or is one by way of a link.
The same four with no `BENCH_STORE` set, where the store falls back to `TEMP`. The look is repeated at the
moment when the finished folder gets its name.*

Two limits of main's check remain, and the lane should say them and not mend them on the side: a store two
levels above a capture, and a store between two captures, are taken. And Python's own search for a
temporary folder writes one small file into `TEMP` and takes it away again, before any check of the bench
can speak. *With `BENCH_STORE` set, the call never asks for `TEMP`.*

*No folder that was there before is deleted by this call, not even its own half-made ones of another
process.*

## 9. Same arrays, same stack

*The process is killed at four moments: among the planes; after the planes and before the head; after the
head and before its hash; while the engine folds. Two processes that make the same stack at once both end
with the one whole stack, or one of them says that the other is at work. A full disk ends in one sentence and
leaves nothing that could be opened.*

*Whether the same values in another number type are the same stack is written on the page, and tried.*

On main a damaged window says that the same call of `window(...)` fills it again. For arrays that is false.
*The words for a damaged stack of arrays name `stack_from` and the arrays, never `window(...)`, and never a
render. The same for the refusal that `finish` gives where the finish's numbers are missing.*

*Another program makes a second copy of the planes: how large, and which folder may go, is printed.*

## 10. The noise

**a cannot be measured on the drawn scene:** no ground of 200 or of 8000 steps is in it. *A plant of its own:
a pair with steps of light at 200, 800, 1500, 4000 and 8000, 300 px square each, in three colours, with the
drawn noise. .93 to 1.07 at each.* It is also the plant that the measure needs before it is believed.

**The pair that is not one.** Two shots that differ in light or in place give a noise that is far too high,
and line 2 shows what that costs: everything is averaged. *Refused, or named with the figure: a pair whose
light differs by 2 parts in 100; one moved by .3 px; the same plane given twice, whose noise would be
nought. Twin: the sound pair is taken without a word.*

**What a caller without a noise gets.** The assumptions of the design say more than the line does. *Without
a noise and without a pair: a refusal that names the two ways to go on, with the line to type for each.
With a noise given and no share at each size: it is taken, and the print, the head and every note beside a
picture say "noise counted as white" and "thresholds reckoned, not measured". With a noise that the caller
calls a guess: "noise not measured".* Must fail: the same reading of the stack of line 3, which brought
both, finds none of these words.

*b is held with bounds on both sides, as lines 1 and 2 now are.*

## 11. Placement

*Where a plane does not reach the picture's edge, that plane has no say there. The outermost 12 px of the
merge less the truth: the mean is no more than 3 standard errors, in each colour. Must fail: the same with
the missing pixels taken as nought.*

*The example on the page is run as it stands, and it is the one whose turned sign fails.*

"The same bytes as none" for a placement that moves nothing is right. Keep it.

## 12. The whole picture

The engine's finish refuses a window without the numbers of a whole render, and those of a camera are colour
matrix, white balance, lens blur and noise. An arrays' stack has none of them. *Each step that was made for
a camera's light (lens fit, colour fit, white balance, colour matrix, glint layer, restoration) is off, and
the print and the master's record say so step by step. None is on with a camera's figures.*

*c. With all of them off, the master is the merge over white, to within one step of the file's own numbers,
at every pixel. Must fail: a master with the restoration on.*

*`stack(...)` takes the master, and `S.master`'s record beside it says the mark and what the merge owes.*

## 13. Memory

24 planes of 3000 x 2000 px in three colours are 1.73 GB as floats. A call that holds nearly all of them
could pass 1.5 GB. *The limit is .5 GB over what it began with, which is about seven planes. The peak of
the engine is told beside it.*

*One stack of the real size is asked for by a function that would draw 131 planes of 9500 x 6300 px. Where
the disk or the memory lacks the room, the call says both figures before the first plane is asked for.*
No plane has to be drawn for this one.

## 14. Nothing else is worse

"A camera's window folds to the same bytes" is not enough. A window that is kept is found again by its key.
If the key, the form or the name of its note changes, every window that anybody kept is filled anew, and
one fill is a whole render that needs about 30 GB of memory. The pixels would be the same, and the line would pass.

*For the three stacks of `made_stack()`, against main `2e07d6ec9` in another process: `window.json`,
`planes.bin`, `whole.f32`, the folder's name and the name of its note are the same bytes and the same names.
`fold` on the card and on the processor, `finish` and one picture of `develop` with its record are the same
bytes. A window that main filled is opened by the lane's code without the engine being started. Must fail:
one field more in a camera's head.*

## What cannot be asked of this lane

A camera's stack stays the reference for quality. These lines say that arrays go through the engine
unharmed. They do not say that a merge of placed planes is as good as one that gathers from the shots: for
planes that had to be moved, line 11 already gives away 15 parts in 100 of the detail. The page should say
that in one sentence.

# Second reading: the five departures, and stacks of few planes

Read: `lines.md` at `391f90593`. The words of the first reading are in it as they were asked. Beside it the
lane's unfinished `scripts/bench/arrays.py`, which is in no commit and was changing while it was read, and the
engine's gate (`pyramid.rs`, `gatefloor.rs`) and finish (`window-finish.rs`, `depth-guide.rs`) on main
`2e07d6ec9`. Nothing was run. What the code does is VERIFIED by reading.

- **6, no `name=`: STANDS.** What the caller writes in `what=` stands in the mark alone and names no file.
- **8, no fallback to `TEMP`: STANDS.** `needs` refuses where neither `store=` nor `BENCH_STORE` is a folder.
- **10, thresholds: CHANGE**, the words only. The way is right.
- **11, the outermost pixel goes on: CHANGE**, one measure more.
- **13, a `.shape`: STANDS for a thing that has one. CHANGE** what is said of a generator.

With these words pasted, the lines may stand. No third reading is needed.

## 10. Is it a second noise model?

No. The gate's three limits are ratios without a unit: the strongest plane over the others, the sum over its
parts. The amount of noise falls out of them. What goes in is the number of planes and the noise's share at each
size, and both come from the one noise that was given or measured from the pair. The engine does the same for a
camera: it folds made noise through each plane's own path and reads the same percentiles. So nothing is estimated
from the stack, and nothing beside the injected model is used. That holds as long as the picture never goes in,
and a line should hold it.

"Measured on made noise" is true of the first four sizes only. The coarser ones are reckoned, in the engine too.

*The words are: "the gate's limits: at the finest sizes measured on made noise of the noise that was given, at
the coarser ones reckoned; none measured on this stack". The print says how many sizes are which, and the head
says it size by size.*

*The limits hang on the number of planes, the noise's share at each size, the placement and the size of the
picture, and on nothing else. Two stacks with the same of these and with different pictures have the same limits,
number for number, and so have two whose noise differs only in its amount. Must fail: another share, another
number of planes.*

*A plant, before line 1 is read: the four-shot stack of line 3, its noise and share handed in and its thresholds
left out. The limits that the call finds are told beside those that the engine measured for the same stack, size
by size, as ratios. A ratio outside .9 to 1.1 at one of the measured sizes is told as a finding, with what it does
to lines 1 and 2.*

One small thing to look at: the engine measures at four sizes or at one fewer than the picture has, whichever is
less. The draft takes four, or all. They differ only in the smallest pictures.

## 11. The outermost pixel that goes on

The reason is right: where the gate averages, the engine takes all planes alike. But the measure that was asked
for cannot see this way of doing it fail. On even ground a pixel that goes on has the right mean. What it does
wrong is to draw lines: the noise, or the detail, of the last row is pulled out over up to 6 px.

*The mean at the edge stays. Besides, in the same outermost 12 px on even ground: the ratios of 1 a and 1 b are
told, in all three colours, beside those of the strip. And one textured tile lies across the picture's edge: its
rim outside of what all planes reach is told against the truth, and looked at.*

*The print, the head and the master's record give the rectangle that all planes reach, and say that the picture
outside it is not from all of them. The page gives the line that crops to it. No variance is raised at such pixels to keep a plane
from being chosen there: that would be a noise that nobody gave.*

## 13. A generator

It has no size, and it has no number of planes either. The draft looks for room for two planes then. So "the
figures are said at its first plane" cannot be kept as it is written.

*For a generator the call says at the first plane what each plane takes, and how many planes the disk and the
memory have room for. It looks again before each plane that it writes. Where the room ends it stops in one
sentence, with the count so far, and leaves nothing that could be opened. The page says: give a list, or a thing
with `.shape`, and it is told before the first plane.*

*Tried with a room that is said to be too small, never with a disk that is filled.*

## Fewer than seven planes

The cause: the engine's finish always starts its measurement of depth, also where the glint layer and the
restoration are off, and that measurement refuses fewer than seven planes. It is the finish alone; the merge takes
two. `finish(w, light=...)` goes the same way and is refused too.

A caller with two to six planes must be told before the merge runs, and in what words he goes on. The page:

*Two planes make a stack. Seven make a photograph. With two to six, `window`, `fold`, `lost`, `why`, `along`,
`by_size` and `replay` work, and `w.whole` is the merge as linear light in steps over black. There is no master,
so `finish`, `stack`, and with them `develop`, `look` on a photograph and `measure`, do not take it. Do not give a plane twice, or an empty one, to reach
seven: the merge counts each as a new look with noise of its own.*

A line has to hold it, for it is a hole in "the whole picture":

*12 d. The first six planes of the drawn scene: the call makes the stack, and says before the merge, where the
number is known, that it will have no master and why, in one sentence with both numbers. `finish` and `stack`
refuse in one plain sentence that names seven; no name of a switch and no "depth map" stands in it. Line 7 holds
for this stack too. Twin: the first seven planes have a master, and `stack` opens it. Must fail: the same six
handed to the engine's finish without the call's own check.*

*12 e. Lines 1 a and 2 a on those six planes and the six tiles that are sharp in them are told, passed or not. The
page says what they were.*

*6, besides: the same plane twice in one stack, value for value, is refused or named with both numbers. Its noise
is one and is counted as two.*

If the engine is ever changed so that a finish without restoration and glint layer measures no depth, 12 d is
written anew. That is not asked of this lane.
