# A stack from any arrays: the lines that say when it is done

First written before any stack was made from arrays. Then read by one who is not the author, whose words
([reviews/lines-read.md](reviews/lines-read.md)) were put in before any line was measured; until then
only trial stacks of plain noise had been folded, to see that the engine takes them. The reader then ruled
on five departures (the second part of that file), and that is in here as well. The lines are not changed
after that; a line that fails is reported as failed, with what was measured. The bold sentences are those of
the [design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15, row S7. The figures are
this lane's own.

**What was known beforehand.** `strehl window` folds a folder of placed planes, and the bench already
writes such a folder itself when it folds a part of the planes. So a stack from arrays is planned as
such a folder that holds the whole picture. Nothing was measured on one.

Every line has three parts: the measure with its reference, an input that must make it fail and is run
beside it, and a twin that asks that nothing is made worse. A line whose failing input passes counts as
not judged.

Every line that folds is held on the card and on the processor, each against its own reference: card
against card, processor against processor. Which of the two ran is read from the fold's own record, never
from what was asked for. Where the card could not run, the line is not judged there.

Before a measure judges a fold, it is shown on two pictures whose answer is known without any fold: for
line 1 the plain average itself and a picture with the noise of one plane, for line 2 the sharp plane
itself and the same plane blurred by 1.2 px.

## The drawn scene

All of it is drawn by a script in this folder, in floats, with a seed that is written down. 24 planes of
1400 x 1000 px, three colours. The ground is even: 1500 steps over black in green, 800 in red, 1000 in
blue. On it stand 24 tiles of 160 px, each with a fine texture that is sharp in one plane of its own and
softer by 1.2 px of blur for each plane away. The texture spreads by 12 parts in 100 of the light. A strip
of even ground 200 px high holds no tile. The noise is drawn apart for each plane and colour, as a
camera's: a gain of .404 and a read noise of 1.334 steps. White lies 14,848 steps over black. The truth
is known at each pixel: the same scene without noise.

Four tiles more: two whose texture lies in blue alone, one in red alone, one in green alone. What line 2
finds for them is told in each colour, passed or not. The page of the call and the stack's print say in
plain words that detail is looked for in green. A caller who gives planes whose fine detail lies mostly
in another colour is warned with the figure.

## 1. Flat ground has the noise of the average

**"From planes that a program wrote, flat ground comes back with the noise of the average of all
planes."** Measure: in the strip, 60 px or more from any tile, the spread of the merge less the truth,
over the spread of the plain average of all 24 planes less the truth. Green, before the finish.

| | Measure | Passed |
| --- | --- | --- |
| a | that ratio, with the true noise given | 1.15 or less |
| b | the same strip after a smoothing of 4 px, where coarse blotches would show | 1.25 or less |

a and b are measured in all three colours. The ratio must also be .90 or more: less noise than the average
of all planes means that something was smoothed, or that the truth leaked in, and counts as failed until
it is explained.

c. The mean of the strip less the truth, in each colour: no more than three standard errors, and no more
than 1 part in 1000 of the light. Must fail: the same planes with black given 5 steps wrong.

Must fail: the same planes with a noise whose spread is given ten times too low (a). Twin: line 2 on the
very same fold, for an average of everything would pass this line alone.

## 2. Detail is as sharp as in its sharpest plane

**"... and detail as sharp as in its sharpest plane."** Measure: in each tile, 20 px in from its edge, the
fine detail of the truth is what is left of the tile's sharp plane without noise when a blur of 3 px is
taken off. The slope of the merge's fine detail on it, by least squares, is the share of the detail that
the merge holds. Noise cannot raise a slope on a noiseless truth. The sharp plane alone gives 1.

| | Measure | Passed |
| --- | --- | --- |
| a | the middle slope of the 24 tiles, with the true noise | .95 or more |
| b | the least slope of the 24 tiles | .90 or more |

a and b: also 1.05 or less. In all three colours.

c. What is left of the merge's fine detail when slope times truth is taken off: its spread is no more than
1.1 times that of the same rest in the tile's own sharp plane, with its noise. Must fail: the sharp plane
with a second, foreign texture of 4 parts in 100 added.

d. A ring of 20 px on both sides of each tile's edge, against the truth: the mean of the difference, by
distance from the edge in steps of 2 px, is told, with the plain average and the sharp plane beside it.
Three tiles and their rings are looked at at native scale by somebody who is not the author.

Must fail: a noise whose spread is given ten times too high (a). Twin: line 1 on the same fold.

## 3. A window handed out and in again gives the same merge

**"A Strehl window, handed out with its noise at each size and its thresholds and in again, gives the
same merge."** The three stacks that `made_stack()` draws, as shots, each opened whole as a window. Its
planes, noise, share at each size and thresholds go through arrays into a new stack.

The files are `planes.bin` and `whole.f32`. Of `window.json` every field is compared, and those that
differ are listed by name: the mark, the stack's own names, the key, and nothing else. The reference is
`whole.f32` as the whole render of the shots left it, not a fold of the kept planes. The new stack
carries the pieces and the halves. One of the stacks of this line has more planes than one piece holds.

| | Measure | Passed |
| --- | --- | --- |
| a | values of `whole` that differ between the two, four-shot stack | 0, and the two files are the same bytes |
| b | the same for the stack with one shot a plane, whose planes are mosaics | 0 |
| c | the same for the planes of a piece of the picture, 512 px | 0 against a fold of that piece's own planes |

c is also held against the camera's window opened at that same place, `whole` against `whole` where both
are true, away from the cut edges.

Must fail: one plane with one value moved by 200 steps gives another merge; so does one with the share
left out. Twin: the window that was handed out is the same bytes afterwards.

Must fail as well: the thresholds left out; the same planes said to be one piece. If a thing left out
changes no byte on the drawn stacks, the line is not judged for that thing, and it says so.

## 4. The questions have the same answers

On the pair of stacks of line 3 a: `lost`, `why`, `along`, `by_size` and `replay` at five places each, of
which one is even ground and one lies at the picture's edge. Reference: the answer on the stack of files,
number by number and pixel by pixel, without the stack's name and the mark.

Passed: 25 of 25 are the same. Must fail: the same comparison with the planes handed in upside down in
order. Twin: on a camera's window the same calls give, byte for byte, what they gave before this lane.

The reference answers are taken on main `2e07d6ec9`, in another process, before the lane's code is there.
Asked besides: `fold` with `planes=`, `inside=` and `without=`, at two places each, on the same terms.

Every call that needs a shot (`peek`, `shots`, `remake` and what else the author finds by a search for
`.stack`) refuses in one plain sentence that this stack has none. Not one of them ends in an error of
Python about None.

## 5. The known winner

On the drawn scene, given as floats: `why` at the middle of each of the 24 tiles names the plane that the
tile was drawn sharp in.

Passed: 24 of 24, exactly that plane, and in the strip at six places of six it names no single winner. Must fail:
the planes in an order by lot, without telling the count: 6 of 24 or fewer. Twin: the same planes rounded
to whole steps and given as uint16 name the same.

## 6. What cannot be a stack is refused

Each of these ends in one plain sentence that says what is wrong, in which plane, and what to type
instead; nothing is left in the store; and the nearest right input beside it is taken.

One plane. No plane. Two planes of different sizes. NaN in one pixel of the last plane. Infinity. An odd
width. A picture smaller than the engine folds. Whole numbers of 8 bits, which carry a screen's curve, when
it was not said that they are in proportion to light. Complex, text, objects, true and false. Four
channels. Two planes with different channels. No noise. A noise of nought, below nought, or NaN. A
variance of another shape than the plane. No white level, or white that is not above black. Light far
above white, and light so dark that all of it lies under one step. A share or a gate for another number of
sizes. An iterator that gives nothing the second time it is needed.

Besides: a function that hands back the same buffer each time, filled anew. Either the planes come out
right, or it is refused. It must never make a stack of 24 copies of the last plane. The same plane twice in one
stack, value for value, is refused or named with both numbers: its noise is one and is counted as two. A picture whose axes
can be read in two ways, as 3 x 1000 x 3: refused, and the sentence says how to type the order. Too little
room on the disk: refused before the first byte, with what it needs and what there is. A program too old
for `strehl window`: refused before the first byte.

Among the neighbours that must be taken, with the same pixels as the plain array: float64; big-endian;
Fortran order; a view with steps; an array that may only be read; one mapped from a file.

Passed: every one refused with `ValueError` or `TypeError` before the engine starts, every neighbour
taken. Must fail: the neighbours, fed to the refusing half, are not refused.

## 7. The mark is never lost

The words that the stack is no camera's stand in: the stack's own print; the head that its fingerprint
covers; the same stack opened again by `window` in a new process, whole and as a piece; `fold` of it, of a
part of its planes and under switches; `finish`; the note beside every picture that `develop` and `look`
write from it; its master opened with `stack`; a recipe that is kept of it, and the picture that the kept
recipe makes.

Passed: every one. Must fail: the same reading of a camera's stack finds the mark nowhere. And a head
from which somebody took the words is refused when it is opened.

a. The mark is read from the window and stands first in `.marks`, on all three roads: `finish(w)`,
`finish(w, light=w.whole)`, `finish(w, light=an array)`.

b. Must be refused or named in every call: a head without the words whose hash is right again. So the
mark is also read from what the stack is: a head that names no shots, or names arrays, is no camera's,
whatever its words say. And the words without a hash that fits are refused, as on main. Somebody who also
writes false names of shots into it is not stopped by this.

c. Tried with main `2e07d6ec9` on a stack that this lane made: what it says is told. If it is taken in
silence, the form of an arrays' stack is one that the older ones refuse. The form of a camera's window does
not change for it (line 14).

d. Must be refused: the merge of one arrays' stack given as `light=` to another one of the same size.

Each of these roads is walked, and the mark is read at the end of it: a copy of the folder, opened by its
path from another place, in another store; `w.wide`, `w.inner`, `arms`, `through`, `replay`, a rule, and a
merge with `inside=`; `mix` of a master from arrays with a camera's master; the master with its record
taken away: the words stand in the picture's own description too; the master cut, turned or saved again by
`develop`; a sheet, a page, an offer, a card for the blind judge's key (not its face); a row of the shelf; a
study. A picture file without its record, from which another program also took the description, carries no
mark, and that limit stands on the page.

e. The kept recipe: nobody opens the door of `keep_recipe` for this lane, and no second writer of recipes
is made. If that makes the recipe NOT MET, then NOT MET is the right word, with what is missing.

f. A stack from arrays is refused, or named, where a call compares against a camera's own merge or writes a
row that others take as a reference.

## 8. Nothing is written elsewhere

A listener on every file that this Python opens to write, makes, renames or deletes, and a list of names,
sizes and times of the folders beside the store, before and after.

Passed: nothing outside `BENCH_STORE` and `BENCH_HOME`, for making the stack and for each call of lines 4
and 7. A store that is a capture folder, lies in one or holds one is refused before the first byte. Must
fail: a planted write into a folder beside the store is caught by the listener and by the list.

The list, taken before and after, covers: the folders beside the store, the working folder, `TEMP`,
`LOCALAPPDATA`, and the folder in which the caller's own arrays lie. Must fail as well: a write planted in a
child process, which the listener does not hear and the list does. The caller's arrays are the same bytes
afterwards, also when they are mapped from a file that may be written. No file that is written has a name
that a shot has.

Refused: the store is a capture folder, lies in one, holds one one level down, or is one by way of a link.
The look is repeated at the moment when the finished folder gets its name. With `BENCH_STORE` set, the call
never asks for `TEMP`. No folder that was there before is deleted by this call, not even its own half-made
ones of another process. Two limits of main's check remain and are said, not mended: a store two levels above
a capture, and a store between two captures, are taken.

## 9. The same arrays are the same stack

The same arrays given twice give the same folder, and the engine runs once. One value changed by one step
gives another folder; so do another noise, another white, another program. A writing that was cut off half
way, by a killed process, is never opened as a stack, and the same call after it gives the whole stack.
Nothing is ever written over. Must fail: a stack with one byte of its planes changed on the disk is refused
when that plane is read.

The process is killed at four moments: among the planes; after the planes and before the head; after the
head and before its hash; while the engine folds. Two processes that make the same stack at once both end
with the one whole stack, or one of them says that the other is at work. A full disk ends in one sentence and
leaves nothing that could be opened. Whether the same values in another number type are the same stack is
written on the page, and tried. The words for a damaged stack of arrays name `stack_from` and the arrays,
never `window(...)`, and never a render. The same for the refusal that `finish` gives where the finish's
numbers are missing. Another program makes a second copy of the planes: how large, and which folder may go,
is printed.

## 10. The noise may be measured

Where the maker can shoot or run the same plane twice, the call measures the noise from the two, in a way
that its page states. a is held on a plant of its own, a pair with steps of light at 200, 800, 1500, 4000 and 8000,
300 px square each, in three colours, with the drawn noise; b on the drawn scene with one plane drawn twice:

| | Measure | Passed |
| --- | --- | --- |
| a | the variance that it finds at each of the five steps, over the true one | .93 to 1.07 |
| b | planes whose noise was smoothed by .8 px, as after a demosaic: lines 1 and 2, with what was measured | as lines 1 and 2 |

Must fail: b with the noise's variance right and its share at each size left white, on line 1 a or b.
Without a noise and without a second shot the call refuses: it never guesses.

Refused, or named with the figure: a pair whose light differs by 2 parts in 100; one moved by .3 px; the same
plane given twice, whose noise would be nought. Twin: the sound pair is taken without a word.

Without a noise and without a pair: a refusal that names the two ways to go on, with the line to type for
each. With a noise given and no share at each size: it is taken, and the print, the head and every note
beside a picture say "noise counted as white" and "the gate's limits: at the finest sizes measured on made
noise of the noise that was given, at the coarser ones reckoned; none measured on this stack". The print says
how many sizes are which, and the head says it size by size. With a noise that the caller calls a guess:
"noise not measured". Must fail: the same reading of the stack of line 3, which brought
both, finds none of these words. b is held with bounds on both sides, as lines 1 and 2 now are.

The limits hang on the number of planes, the noise's share at each size, the placement and the size of the
picture, and on nothing else. Two stacks with the same of these and with different pictures have the same limits,
number for number, and so have two whose noise differs only in its amount. Must fail: another share, another
number of planes.

A plant, before line 1 is read: the four-shot stack of line 3, its noise and share handed in and its thresholds
left out. The limits that the call finds are told beside those that the engine measured for the same stack, size
by size, as ratios. A ratio outside .9 to 1.1 at one of the measured sizes is told as a finding, with what it
does to lines 1 and 2.

## 11. Planes that do not lie on each other

The drawn scene with each plane grown by .0004 and shifted by up to 6 px, and a placement given beside it.

Passed: line 2 with .85 in place of .95 and .80 in place of .90, for a resampling takes detail, and line 1
unchanged. Must fail: the same planes without the placement, and with its sign turned, on line 2. Twin: a
placement that moves nothing gives the same bytes as none.

Where a plane does not reach the picture's edge: the outermost 12 px of the merge less the truth, on even
ground: the mean is no more than 3 standard errors, in each colour. Must fail: the same with the missing
pixels taken as nought. The example on the page is run as it stands, and it is the one whose turned sign
fails.

Besides, in the same outermost 12 px on even ground: the ratios of 1 a and 1 b are told, in all three colours,
beside those of the strip. And one textured tile lies across the picture's edge: its rim outside of what all
planes reach is told against the truth, and looked at. The print, the head and the master's record give the
rectangle that all planes reach, and say that the picture outside it is not from all of them. The page gives the
line that crops to it. No variance is raised at such pixels to keep a plane from being chosen there: that would
be a noise that nobody gave.

## 12. The whole picture

The stack from arrays opens with `stack(...)` as a photograph, with a linear master that the engine's own
finish wrote, and `look`, `develop` and `measure` take it.

| | Measure | Passed |
| --- | --- | --- |
| a | the colour of the strip in the master: red over green and blue over green, against the drawn ones | within 1 part in 100 |
| b | lines 1 a and 2 a, measured in the master | 1.15 or less, .95 or more |

Must fail: a master of the same planes with red and blue changed over (a).

Each step that was made for a camera's light (lens fit, colour fit, white balance, colour matrix, glint
layer, restoration) is off, and the print and the master's record say so step by step. None is on with a
camera's figures.

c. With all of them off, the master is the merge over white, to within one step of the file's own numbers,
at every pixel. Must fail: a master with the restoration on. `stack(...)` takes the master, and the record
beside it says the mark and what the merge owes.

d. The first six planes of the drawn scene: the call makes the stack, and says before the merge, where the
number is known, that it will have no master and why, in one sentence with both numbers. `finish` and `stack`
refuse in one plain sentence that names seven; no name of a switch and no "depth map" stands in it. Line 7 holds
for this stack too. Twin: the first seven planes have a master, and `stack` opens it. Must fail: the same six
handed to the engine's finish without the call's own check.

e. Lines 1 a and 2 a on those six planes and the six tiles that are sharp in them are told, passed or not. The
page says what they were.

## 13. Large stacks do not fill the memory

24 planes of 3000 x 2000 px, given one by one by a function. Passed: this Python never holds more than
.5 GB over what it began with, which is about seven planes, and the forecast that the call prints of the
engine's memory is not passed by more than a quarter. The peak of the engine is told beside it. Must fail:
the same planes handed over as one array pass .5 GB.

One stack of the real size is asked for by a thing that would draw 131 planes of 9500 x 6300 px. Where the
disk or the memory lacks the room, the call says both figures before the first plane is asked for.

For a generator the call says at the first plane what each plane takes, and how many planes the disk and the
memory have room for. It looks again before each plane that it writes. Where the room ends it stops in one
sentence, with the count so far, and leaves nothing that could be opened. The page says: give a list, or a thing
with `.shape`, and it is told before the first plane. Tried with a room that is said to be too small, never with
a disk that is filled.

## 14. Nothing else is worse

Every test set of the bench that ran well before this lane runs well after it, with and without a
program. A camera's window folds to the same bytes. The first screen still has 45 lines at the most, and
no plain question of `asked.txt` that found its call on main has lost it. Ten new questions, written
before the page's words are chosen, are asked of the finished screen; how many find the call among the
first three is told, whatever it is.

For the three stacks of `made_stack()`, against main `2e07d6ec9` in another process: `window.json`,
`planes.bin`, `whole.f32`, the folder's name and the name of its note are the same bytes and the same names.
`fold` on the card and on the processor, `finish` and one picture of `develop` with its record are the same
bytes. A window that main filled is opened by the lane's code without the engine being started. Must fail:
one field more in a camera's head.

## Where these lines depart from the reader's words, and why

- Line 6, a `name=` with a slash and the like: the call has no `name=`. It names the folder itself, `arrays-`
  and 24 signs of the stack's key, so no such name can be given.
- Line 8, a store that falls back to `TEMP`: this call has no such road. Without `BENCH_STORE` or `store=` it
  refuses, as `window` does. The four refusals are held for `BENCH_STORE` and for `store=`.
- Line 11, a plane that does not reach the edge "has no say there": the engine has no way to leave one plane
  out at some pixels. There its outermost pixel goes on, and the lines above measure what that does.

The reader has ruled on these: they stand as they are written here.
