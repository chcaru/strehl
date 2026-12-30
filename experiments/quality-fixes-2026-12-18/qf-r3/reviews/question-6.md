# Question 6: small lights in window three, by number alone

These are the reviewer's lines. They are complete: nothing else has to be read to run them. They were fixed before any light of window three was measured for this question. No place, figure or outcome of another window is told here, and none may be asked for before question 6 is counted.

**The question.** Some small lights stand in both sharp shots of window three and are gone in the finished file. At how many of them is the light gone already in the merge before the glint layer?

It is a question about these lights. It is not about how many lights the picture lacks, nor about what an eye sees.

## What may be read

- This page, and `probes/ruler6.py` beside it: the ruler, the finder, the finish's last row, the address rules, the names of the files.
- `experiments/quality-fixes-2026-12-18/qf-mends/setup.py`, for the windows, the card call and its numbers. Nothing else of that folder.
- The finish's own programs in `finishes/green-scarab-a2`, and the bench.

`probes/before.py`, `after.py` and `held.py`, the paper beside this page, and all other pages, programs, lists and logs of `qf-r3`, `qf-n7` and `qf-mends` stay closed until the count is told.

## The states

All are read after the finish's last row, in steps of 255, with that row's blur at dark skin ON as in the file. `light` below is in the camera's colours: times `MATRIX` it is in the master's.

| State | Where it is |
| --- | --- |
| shot 1, shot 2 | the sharp pair of the window's planes, one after the other: `light` |
| beside | the mean of the plane before the pair and the plane after it: `light` |
| **bare merge** | `base-three.npy`: the merge as the file has it, before the glint layer: `light`. It begins at `opened('three').where(0, 0)` of `setup.py`, which gives column, row |
| restored merge | the whole render's merge with glint layer and restoration: `restored` in the ruler, in the master's colours |
| file | the finished picture: `in_file` in the ruler. It has been through the last row already |

The bare merge is the first state. No fold is needed, and none belongs to this question.

## A light, and its height

1. *Tiles* of 40 px, laid from the bare merge's corner, each with 18 px round it for the ring and the 43 px more that the last row reads. Taken where everything within 34 px of the tile's middle is animal and the bare merge reaches all of it.
2. *The sharp pair* of a tile: `pair` in the ruler. A tile without one is passed over and counted.
3. *Finding* is done with the last row's blur OFF, or a light that the blur weakens would never be found. A light has a top of **30 steps** or more in both shots, at most 1.5 px apart, in one and the same colour. **Each of the three colours is asked by itself.** Tops of several colours within 3 px are one light. All this is `lights` in the ruler. A light belongs to the tile that its top in shot 1 lies in.
4. *Its height in a state* is read in **every** colour: `at`, the highest of 3 x 3 px at its place. Shot 2 is read at its own top, every other state at the place in shot 1.
5. *What it is measured against:* in each colour the weaker of the two shots, with the blur on. A colour counts where that is 20 steps or more.
6. *The words,* `word` in the ruler. **Gone:** under a quarter in every colour that counts. **Held:** four fifths or more in every colour that counts. All else is **between**. A light in which no colour counts falls out and is counted.

"Between" is told with its number. It is never added to "gone" or to "held". A light that keeps one of its colours and loses another is "between": it has changed colour and is not lost.

## Which lights are asked

A light is *clean* when both hold in the 20 px box round it, after the last row:

- the restored merge and the file are the same to .01 step, so no repair by hand has a part;
- the kept folds, with nothing but the glint layer and the restoration laid on, give the restored merge again within 1 step. This is what makes the bare merge the merge that the file came from.

**Asked:** all clean lights that are gone in the file and lie outside windows one and two. Of asked lights within 30 px of each other the highest alone stays. Those that fall out are counted by reason, in this order: another window, the file, the kept folds, a neighbour.

**The one card job.** For the second point the glint layer and the restoration are laid on the kept bare merge of window three, once: the call `finished` of `setup.py`, with the lane's own name, store and folders in the place of that lane's. Nothing is folded. If the job does not run, or if fewer than half of the lights that are gone in the file and the same as the restored merge pass, the question closes: "not known".

## The controls

They are run and told before the count. **One that misses closes the question: "not known".**

1. **Lights that the file holds.** For each asked light five clean ones that are held in the file, by lot (seed 606), none twice, outside windows one and two, 30 px or more from each other. Each stands within a fifth of the asked one in height, and within a fifth in its distance to the next glint, or both lie more than 100 px from one. A glint is a piece of 9 px or more, touching by side or corner, where the restored merge's strongest colour is over 1. If there are no five, as many as there are. *Bar: at most 1 in 20 of them gone in the bare merge.* Fewer than 40 in all: the control has not been met.
2. **The planes beside the pair.** The asked lights and those of control 1, together, in the state *beside*. *Bar: at most 1 in 20 gone.* Told for each group by itself as well. More would say that the lights stand in two shots alone, and a merge may rightly drop such a thing.
3. **The ruler.** Twenty calm places by lot (seed 607) out of every fourth px of every tile with a pair, 30 px or more from each other: no height over 10 steps, either way, in any colour, within 3 px, in both shots and the bare merge. A round spot of the skin's own colour there (`spot`, 1 px wide, the light of shot 1 after a blur of 3 px times one number) is made so strong that its best colour stands 35 steps in shot 1, and once more 60. *Laid into both shots and the bare merge alike,* it must read "held". *Laid into both shots alone,* it must read "gone". *Bar: at least 19 of 20 for each size and each half.* Fewer than twenty calm places: not met.

Two inputs that must fail are shown first, or no figure counts: the file with one px of the box changed by 2 steps is not clean; and the kept folds of the bare merge moved by 1 px are not within 1 step at more than half of the clean lights.

## The count, and what may be said

One run. No other bar, window, floor or colour rule afterwards. Peak memory and the program's hash go with it.

- *Fewer than 10 asked lights:* "too few to say", and the bare list.
- *Otherwise* the three numbers for the bare merge (gone, between, held), beside the same three for control 1.

**The best sentence that may follow:**

> "In a third window, at n of m small lights that both sharp shots have and the file lacks, the light is already gone in the merge before the glint layer. Of j like lights that the file holds, k are gone there."

With it always:

> "The lights were chosen because the file lacks them. This does not say which rule of the merge does it, nor that the merge is wrong to do so, nor how many lights the picture lacks, nor what an eye sees."

If most of the asked lights are held in the bare merge, the same sentence is told with that number, and the merge is not the step at these.
