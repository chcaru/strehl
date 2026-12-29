# A stack from any arrays: the lines that say when it is done

Written before any stack was made from arrays, and before any fold of one. They are not changed after
that; a line that fails is reported as failed, with what was measured. The bold sentences are those of
the [design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15, row S7. The figures are
this lane's own.

**What was known beforehand.** `strehl window` folds a folder of placed planes, and the bench already
writes such a folder itself when it folds a part of the planes. So a stack from arrays is planned as
such a folder that holds the whole picture. Nothing was measured on one.

Every line has three parts: the measure with its reference, an input that must make it fail and is run
beside it, and a twin that asks that nothing is made worse. A line whose failing input passes counts as
not judged.

## The drawn scene

All of it is drawn by a script in this folder, in floats, with a seed that is written down. 24 planes of
1400 x 1000 px, three colours. The ground is even: 1500 steps over black in green, 800 in red, 1000 in
blue. On it stand 24 tiles of 160 px, each with a fine texture that is sharp in one plane of its own and
softer by 1.2 px of blur for each plane away. The texture spreads by 12 parts in 100 of the light. A strip
of even ground 200 px high holds no tile. The noise is drawn apart for each plane and colour, as a
camera's: a gain of .404 and a read noise of 1.334 steps. White lies 14,848 steps over black. The truth
is known at each pixel: the same scene without noise.

## 1. Flat ground has the noise of the average

**"From planes that a program wrote, flat ground comes back with the noise of the average of all
planes."** Measure: in the strip, 60 px or more from any tile, the spread of the merge less the truth,
over the spread of the plain average of all 24 planes less the truth. Green, before the finish.

| | Measure | Passed |
| --- | --- | --- |
| a | that ratio, with the true noise given | 1.15 or less |
| b | the same strip after a smoothing of 4 px, where coarse blotches would show | 1.25 or less |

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

Must fail: a noise whose spread is given ten times too high (a). Twin: line 1 on the same fold.

## 3. A window handed out and in again gives the same merge

**"A Strehl window, handed out with its noise at each size and its thresholds and in again, gives the
same merge."** The three stacks that `made_stack()` draws, as shots, each opened whole as a window. Its
planes, noise, share at each size and thresholds go through arrays into a new stack.

| | Measure | Passed |
| --- | --- | --- |
| a | values of `whole` that differ between the two, four-shot stack | 0, and the two files are the same bytes |
| b | the same for the stack with one shot a plane, whose planes are mosaics | 0 |
| c | the same for the planes of a piece of the picture, 512 px | 0 against a fold of that piece's own planes |

Must fail: one plane with one value moved by 200 steps gives another merge; so does one with the share
left out. Twin: the window that was handed out is the same bytes afterwards.

## 4. The questions have the same answers

On the pair of stacks of line 3 a: `lost`, `why`, `along`, `by_size` and `replay` at five places each, of
which one is even ground and one lies at the picture's edge. Reference: the answer on the stack of files,
number by number and pixel by pixel, without the stack's name and the mark.

Passed: 25 of 25 are the same. Must fail: the same comparison with the planes handed in upside down in
order. Twin: on a camera's window the same calls give, byte for byte, what they gave before this lane.

## 5. The known winner

On the drawn scene, given as floats: `why` at the middle of each of the 24 tiles names the plane that the
tile was drawn sharp in.

Passed: 24 of 24, exactly that plane, and in the strip at six places it names no single winner. Must fail:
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

## 8. Nothing is written elsewhere

A listener on every file that this Python opens to write, makes, renames or deletes, and a list of names,
sizes and times of the folders beside the store, before and after.

Passed: nothing outside `BENCH_STORE` and `BENCH_HOME`, for making the stack and for each call of lines 4
and 7. A store that is a capture folder, lies in one or holds one is refused before the first byte. Must
fail: a planted write into a folder beside the store is caught by the listener and by the list.

## 9. The same arrays are the same stack

The same arrays given twice give the same folder, and the engine runs once. One value changed by one step
gives another folder; so do another noise, another white, another program. A writing that was cut off half
way, by a killed process, is never opened as a stack, and the same call after it gives the whole stack.
Nothing is ever written over. Must fail: a stack with one byte of its planes changed on the disk is refused
when that plane is read.

## 10. The noise may be measured

Where the maker can shoot or run the same plane twice, the call measures the noise from the two, in a way
that its page states. On the drawn scene with one plane drawn twice:

| | Measure | Passed |
| --- | --- | --- |
| a | the variance that it finds at 200, 1500 and 8000 steps, over the true one | .93 to 1.07 |
| b | planes whose noise was smoothed by .8 px, as after a demosaic: lines 1 and 2, with what was measured | as lines 1 and 2 |

Must fail: b with the noise's variance right and its share at each size left white, on line 1 a or b.
Without a noise and without a second shot the call refuses: it never guesses.

## 11. Planes that do not lie on each other

The drawn scene with each plane grown by .0004 and shifted by up to 6 px, and a placement given beside it.

Passed: line 2 with .85 in place of .95 and .80 in place of .90, for a resampling takes detail, and line 1
unchanged. Must fail: the same planes without the placement, and with its sign turned, on line 2. Twin: a
placement that moves nothing gives the same bytes as none.

## 12. The whole picture

The stack from arrays opens with `stack(...)` as a photograph, with a linear master that the engine's own
finish wrote, and `look`, `develop` and `measure` take it.

| | Measure | Passed |
| --- | --- | --- |
| a | the colour of the strip in the master: red over green and blue over green, against the drawn ones | within 1 part in 100 |
| b | lines 1 a and 2 a, measured in the master | 1.15 or less, .95 or more |

Must fail: a master of the same planes with red and blue changed over (a).

## 13. Large stacks do not fill the memory

24 planes of 3000 x 2000 px, given one by one by a function. Passed: this Python never holds more than
1.5 GB over what it began with, and the forecast that the call prints of the engine's memory is not
passed by more than a quarter. Must fail: the same planes handed over as one array pass 1.5 GB.

## 14. Nothing else is worse

Every test set of the bench that ran well before this lane runs well after it, with and without a
program. A camera's window folds to the same bytes. The first screen still has 45 lines at the most, and
no plain question of `asked.txt` that found its call on main has lost it. Ten new questions, written
before the page's words are chosen, are asked of the finished screen; how many find the call among the
first three is told, whatever it is.
