# The bench: open one place, merge it again

**Begin with `python scripts/bench`, typed in the repository's folder:** every call on one screen, a page for
each, and an answer to a wish in your own words. This page says how far a window is to be trusted.

A prototype: names and calls may still change. Once in each shell, `BENCH_PROGRAM` names a strehl built
from this source (`cargo build --locked --release -p strehl-cli --bin strehl` puts it in
`target/release`; it needs NASM, and in a sparse checkout first `git sparse-checkout add third-party
experiments/native-gpu-gather`), and `BENCH_STORE` a folder that exists, with about 7 GB of room a
place. Nobody deletes windows.

**For a finished photograph** the way in is `S = stack('its name')`, or the path of a master; then
`look`, `develop`, `renders`, `field` and `offer`, each with its page. `offer(..., out='page.html')`
makes one file that a telephone opens; `asks(S)[-1].read(text)` takes what comes back through the chat.
Before a long capture: `peek`, and `ask`. What to install in Python stands in `requirements.txt` beside this
file, and `python scripts/bench python` says what of it is here.
A picture that was finished by hand and chosen can be made again from its merge by one call, `remake`;
`finishes/` holds what that takes. So far there is one, of one animal.
`BENCH_SHELF` names a folder that exists, for tools of your own: what an earlier session `put` there,
`shelf` finds. On a PC with a queue for heavy jobs, `BENCH_LOCKS` names its folder:
`python scripts/bench queue`. The rest of this page is about windows.

What you ask the bench in your own words is kept, one line a question, in `asked-questions.txt` in the
folder that `BENCH_STORE` names, and nowhere else. One that finds nothing goes into
`help-found-nothing.txt` there too. `BENCH_ASKED_LOG=off` stops both. What looks like a path or like the
name of a folder is left out. A name that is a plain word stays, as in "kestrel looks soft at the eye",
and so do most that begin a question: read the file before you give it to anybody.

Whoever brings a call, and ways of asking for it, runs `python scripts/asked.py taken` before handing
back: it names each kept question that the new words took from another call, and the line that did it.

Hunting a fault in the merge used to mean a whole render for each question. Here one whole render
is made once, one place of it is kept, and that place is merged again in seconds, by the engine's own
code, under any set of switches.

```python
from bench import window, fold                       # with scripts/ on sys.path

w = window(stack, at=(x, y), size=800, store=S, program=P, map=M)
a = fold(w)                                          # as the window was filled
w.worst                                              # DN from the whole render there, measured once
b = fold(w, w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, on='processor')
c = fold(w, without='gate')                          # one stage out
d = fold(w, on='both');  d.equal                     # card and processor, the same bits?

print(w.why(x, y))                                   # this pixel in words, from the planes to the clamp
print(lost(w, (x, y), size=60))                      # the sharpest shot beside the merge: caught, or lost?
many = lost(w, at='grid')                            # the same asked of the whole window: places
e = fold(w, inside=(x, y, 40))                       # a torn glint: there a merge of its own sharp planes, or inside=many
along(w.planes, [(x - 60, y), (x + 60, y)]).save('cut.png')      # every plane under one line
```

**The address** is `x, y` in pixels of the full-size picture as you look at it, upright. The file on
disk lies on its side; the tool turns it, you never do. `turn=1` (a quarter to the left) is right for
the rig's camera; use `turn=0` for a camera held level. Every array is upright, and `w.where(i, j)`
gives the address of row `i`, column `j` back. A picture that was scaled, cropped or straightened on
export has other addresses: read yours off the full-size master.

**What you get**

| Name | What it is |
| --- | --- |
| `w.planes[k]` | placed plane `k` as the merge takes it: `[i, j, colour]`, DN; `w.numbers[k]` is its number in the stack |
| `w.variance[k]`, `w.noise[k]` | the noise reckoned with: variance a pixel; share of it left at each size of detail |
| `w.whole` | the whole render's merge there |
| `a.light` | this fold's merge |
| `a.winner[s]`, `a.sure[s]` | the plane with the most weight at size `s`, and its share of the weight (processor only). Where no plane had any weight: -1, and not a number |
| `a.chosen[s]` | 1 where the merge chooses among planes, 0 where it averages them all |
| `a.written_by` | who wrote each value, an index into `a.WRITERS`: the weights, the average of all, the lower clamp, the upper clamp. It folds once more, without the clamp |
| `a.moved` | how far the clamp moved each value, in DN. Look at it before you blame a clamp, and compare with skin that is good: at one place of a beetle the lower one wrote half of all values, 46 DN at the median |
| `a.clamped_to` | the plane whose value the clamp wrote, the darkest or the brightest there, the first where several hold it; -1 where no clamp acted |
| `w.sizes[s]` | size `s` in pixels: 2, 4, 8 ... 256 |
| `w.wide` | the same window with its border, for looking further out |

**How far to trust it.** What lies beyond the cut is missing, and the light there matters most. Trust a
place 896 px from a cut edge to 0.13 DN; at 384 px it can be 9 DN off. `window` keeps 896 px round the
place, so this concerns `w.wide`. After a fill the place is folded once and compared with the whole
render: `w.worst` is the largest distance, and over 1 DN it says so.

`light` and `whole` are the merge itself, in the camera's own colours and counts (DN above black, no
white balance): before the glint layer, the restoration, the colour smoothing and the tone. Compare
them with each other, not with a finished picture.

**A place as the photograph will show it.** `a = finish(w, recipe)` merges the place again and takes the merge on to
the linear master by the engine's own steps: glint layer, restoration, colour. `finish(w, light=mine)` does it with a
merge of yours, such as `replay(w, vote=...).light`. `look([S, a], at=(x, y))` then shows it beside the photograph,
both through the same Develop, and `develop(a, name='...')` keeps it. The numbers that only the whole picture tells,
such as how blurred the lens drew it, come from the render that filled the window; it leaves them there in
`finish.json`. A window that an older build filled has none: hand a file over with `measured=`. Where a window's
`finish.json` was lost, the same call of `window` with `again=True` renders the whole stack once more and writes it.
`alone=True` takes the rest from that file and measures only the blur anew, on the window alone, which is no whole
render's measure. The place is
the whole render's master to the bit on two conditions: that render's own merge (`light=w.whole`) and its own numbers.
Then it holds from 256 px off a cut edge on. A merge folded anew was within 0.3 of 65535 of it on made stacks, from
896 px on (`.edge` says which; nearer, it warns). With numbers recovered by a fit, as for the three windows of an
older build, it is a preview: within 23, 213 and 11 of 65535 at the places judged there. How that was found, and what
it is not good for: `experiments/agent-toolbox-build/s1/window-finish.md`.

**The recipe** is the whole list of the merge's switches that differ from the engine's defaults;
`w.recipe` is the list the window was filled under. Nothing is taken from your shell. A switch that a window cannot honour is refused with the
reason; so is one that changes how planes are placed, because that needs a new fill.

**Stages that can be taken out**: `gate`, `clamp`, `lift`, `pooled` (evidence pooled over the
neighbourhood; `lift` is then out too), `haze` (the haze rule, if the recipe has it on), `noise` (each plane's own noise;
white noise stands in).

**What it costs.** The first call for a place is one whole render of the stack; the window is then found
again at once by program, stack, place, switches and map. A new build of the program fills
again, and so does any other switch, even one the engine does not know: a new render and a new folder. A
window another build filled is refused, unless `fold(w, filled_by=w.build)` asks for it by name, for a
look only: `a.same_build` is then False. Give `store=` a disk
with room: a window of 800 pixels is some eight gigabytes for 131 planes. Whole renders and folds take
the card or many cores.

**The lock is yours to take.** Of the calls about a window only `window` waits by itself, when the place
is new: it reads the whole stack then, and waits until it has the PC to itself. Without `BENCH_LOCKS`
the bench takes no lock at all and looks at no lock folder; only two new places never fill at once. Where `BENCH_LOCKS` is set, `look`,
`develop`, `offer`, `compose`, `ask` and `field` wait for one by themselves when they make a file or a
whole of a photograph of more than 8 million pixels, and inside your own hold, in the same thread, they
do not wait again. Start no program inside a hold that takes one too, and wait there for no thread of
your own that does. Where no other lock is free, or too little memory, it waits for you, and if you wait
for it, neither ever goes on. On a shared machine, where `BENCH_LOCKS` names the lock's folder, put
every call that folds into `render.held`, which writes the ticket: `fold`, `w.why`, the first asking of
`written_by`, `moved` or `clamped_to`. A `window` for a new place refuses inside it: open it before, or
take `render.whole(what, the folder of the shots)` for both. `python scripts/bench queue` says who waits
and runs now. Put several folds into one hold, and you wait once:

```python
from bench import render
with render.held('the pit, four ways'):              # waits for its turn, if BENCH_LOCKS is set
    folds = [fold(w, without=stage) for stage in (None, 'gate', 'pooled', 'clamp')]
```

**What went another way.** If the engine refused four-shot groups, could not place planes, found no crop that
every plane covers, gave up short exposures, did not correct the lens's colour, lost the card or folded on
the processor, the window says so when it is opened, in `print(w)`, in `w.refused` and in `w.why`. It reads
what the engine says of the merge, not of the small pass before it. It cannot know what the check of a
capture found (planes that moved, steps of the light), how far off the planes are placed (the engine does
not measure it when it solves on what is in focus), or what a later step did, unless that step says that it
was not applied, as the restoration does where too little is sharp. The window ends before the restoration. `w.worst` is None where the
window is the whole picture: then nothing was cut off, and nothing is shown.

**What the engine warns of** is printed by the bench and kept, in the engine's words, in `.warnings` of what `window`,
`fold` and `finish` return. For a window it is what was said in the fill.

**`w.why` and the sharp plane.** It compares how much the light changes within 12 pixels, in the direction in
which it changes least, over each plane's own noise. The rim of something bright changes one way only, so
grain beside a mirror is found. A plane must stand out further the more planes there are; else it says "no
plane is clearly sharp here". If another plane has a hill of its own it names that too: look at both.
`w.why(x, y, recipe)` tells the merge under other switches, and says which they are; `filled_by=w.build` tells a
window that another build filled, for a look. The last recipe asked for is kept, so ask one after another of
many pixels under one recipe, not of one pixel under many.

**The clamp under other switches.** `written_by`, `moved` and `clamped_to` are refused when `STREHL_HULL` is not
`input-range`: the clamp is then no last step, and nobody can say afterwards who wrote a value.

**A damaged window** is refused: a list of planes, noise and thresholds that was edited, a plane that
changed on disk, a file cut short or too long. The same call of `window` then fills it again, and the new one takes
the damaged one's place. The list and the lengths are looked at whenever a window is opened, a plane when
it is read. A window of an older form is named as that. It is never opened again and never deleted: after a
fill the bench names each one left in the store, with its size.

**`lost` compares fine detail**, about 3 to 8 pixels across, in light bent so that noise is the same in the
bright and the dark. Beside something very bright it can still take a blurred rim for detail: use
`.save('file.png')` and look. Ask about a small place; a large one is judged by its strongest detail, and
the spots that the master may have lost stand in `.holes`. It needs `tifffile` only for a finished master.
Its answer is reckoned from the plane with the most fine detail; where another plane has a hill too, `print` names
both and calls neither sharp.

`lost(w, (x, y), shots=False)` asks the window alone, where the shots are not at hand: the placed planes stand in for
them, and no program runs. What was lost in putting four shots together, or in laying the planes on each other, it
cannot see. A window of single shots is refused there.

**A piece, taken apart.** `by_size(w, (x, y), 32, plane=84)` prints a table: at each size of detail the light that it
adds, the planes with the greatest part of that light and what those hold together, how far planes were
chosen and not averaged, and plane 84's own light beside it; then the sum before the clamp. Take the piece no larger
than the patch: a larger one tells of the skin round it. A size whose first
planes are far from the sharp one, and whose light is far from the sharp plane's, is where a dark patch began.

**Your own rule in the merge.** `replay` merges the window in numpy, with functions of yours in the place of a step:

```python
def near(h):                                         # sizes 0 to 3 from planes within 4 of the best at size 4
    best = h.weights[4].argmax(0)
    k = np.arange(len(h.numbers))[:, None, None]
    return {s: h.weights[s] * (h.to((abs(k - best) <= 4) * 1.0, 4, s) > .5) for s in range(4)}

r = replay(w, vote=near, inside=mask)                # .light, .total before the clamp, .today
by_size(r, (x, y), 32)                               # what your rule made there, size by size
```

Before it gives anything out it folds the window with the engine, with the clamp and without, and measures how far
its own merge is from both. It prints that at every use, and over 0.02 DN at 99 % of the values, or 0.5 DN at any,
it refuses. **That is about the merge as it stands. Nobody has checked yours**: no engine holds it. A copy of all
planes' weights at the finest size is nearly a gigabyte at size 800, so for a real place a vote may give a
function of `k` for each size in place of an array.

**From "it looks soft there" to an answer.** Four calls, in this order:

```python
a = fold(w)
d = drawing(w, a);  print(d);  d.save('map.png')     # where the planes hold drawing that the merge lost
b = fold(w, planes=range(90, 116))                   # these planes alone: is it back? then far planes spoiled it
print(drawing(w, b).at(x, y))                        # read it there: what is sharp in other planes is lost now
c = fold(w, w.recipe | {name: value})                # a cure for the whole stack
print(price(w, a, c))                                # and what that costs elsewhere, each cost apart
sheet('for-the-phone.png', {'today': a, 'the cure': c}, [('The wing', (x, y))], w=w)
```

`drawing` weighs detail by the root of the light there, as the review of the lost drawing did. In a cell with a glint the
glint weighs most: such a cell is lost where the glint is torn, whatever became of the hair beside it. `price` never sums new
faults and mended ones: a cure that takes 33 veils away and brings 18 has a balance that looks good and 18 new veils.

**A rule of yours in the engine's own merge.** `replay` is numpy; `fold(w, rule=...)` puts a few lines of WGSL into
the engine's merge of the window, on the graphics card:

```python
pit = """fn bounds(h: Here) -> vec2f {
    let off = abs(h.plane - field(NEAR, h));         // how far this plane is from the leading one here
    return vec2f(step(off, 4.0), 1.0);               // may it set the lowest value? and the highest?
}"""
a = fold(w, w.recipe | haze, rule=pit, fields={'near': near})      # near: a plane's number for each pixel
b = fold(w, w.recipe | haze, rule=pit, fields={'near': near}, placebo=24)
print(a)                                             # its mark: whose text, which arrays, how much it did
```

`bounds` is the one function that is built. It is asked once for every plane at every pixel and says by whose values the last
clamp goes: 0.5 or more is a yes, less is a no, and so is what is no number. Where it lets no plane, the clamp goes by all, as
without a rule; so no value ever leaves what the planes hold there. `h.plane`, `h.x`, `h.y` and `h.size` are all plain numbers
(`f32`); `h.size` is 0 for `bounds`. `field(NEAR, h)` reads the array `near` at the pixel of `h`; to read beside it, change a
copy: `var g = h; g.x += 3.0;`. Helpers, tables of up to 64 numbers, `if` and `switch` are fine. Loops, `fma`, and anything
that would be kept from one pixel to the next are refused, and so is a text that asks for more than 4000 steps a pixel: work
that out in numpy and hand it in. A read of an array counts 64 steps, and a table counts with all its numbers each time it is
read. A table's length is written as a number, all variables together have 1024 bytes at the most, and a struct holds no other
struct. A wrong text is refused with its line before any plane is read.

Windows resets the graphics driver when one piece of work holds the card for two seconds, and ends every program's work on
it, a person's render too. So your text is first tried on a few rows, and refused if a plane would take more than 4 s at that
rate. The trial takes every branch of the text, whatever your arrays and planes would lead to: a branch that begins at
`h.plane > 100` is seen too, and so is one that no pixel of yours ever takes. But only a part of the pixels takes each side
there, so lines that read much memory can be told too cheap behind a branch: six times was seen, 32 times is the worst. The
time that is printed is no promise. A text with more than 30 `else if` in one chain, or with more than 31 cases of one
`switch` beside its `default` or 31 branches inside one another, is refused for that. Then the rule is sent in small pieces,
each waited for, and the next is larger only where the last was quick. Three slow ones in a row, or more than 60 s for one
plane, and the merge stops and says so. The time is read from the card's own clock, so a wait for other programs is not held
against your rule. That clock was checked on one card with one driver, and the program does not check it itself: after an
update of the driver run `cargo test -p strehl-gpu --lib the_cards_clock -- --ignored`. The whole has an end too, waits
counted: 20 minutes after its trial began, a merge with a rule stops, done or not; `minutes=` gives it another end, 180 at
most. The worst that a stranger's rule can do is a bad picture of this one window, and that much time on the card.

**Hold a rule against its placebo.** With `placebo=24` the same text and the same arrays are asked about the plane 24 kept
planes further on. At every pixel it lets as many planes as the rule itself, only the wrong ones. What it mends as well as
the rule does is not the rule's doing.

A merge by a rule is *not timed* and *not cleared*, and says so. It is for one photograph. The processor does not run it.
`finish(w, light=a)` carries it on to the finished picture: give it the merge, not its `.light`. Then `.marks` names the rule,
and every file that `develop` makes of it has a record beside it, `<file>.made.toml`, whose line `handed` says the same. Of a
bare array nobody knows how it was made, so it is marked "a merge handed in, not timed, not cleared".

**Measures**, each beside the same figure of the merge before your change. None says that a picture is good:

| Call | What it says | What fools it |
| --- | --- | --- |
| `texture(w, light)` | how much of the sharp plane's detail is there, and whether it is the same | a crisp glint that adds less than half of the skin's own light: it is taken for the skin's detail, and a merge that shows it gets full marks. `plane=` names one. A smooth veil: `foreign` finds it |
| `foreign(w, light)` | light that no plane near the sharp one has | a glint blurred in one of the planes near the sharp one; light under a fifth of what is at home; a flat patch no brighter than the planes, which `texture` sees |
| `noise_in(r)` | the noise that the weights let through; detail that came back is not counted | a rule that chooses another plane in every other pixel: the weights stand still while the noise is drawn. Where the clamp writes, nothing of it reaches the picture |
| `seam(light, mask, reference)` | whether the light steps at the edge of a change | glints beside the edge, whose pieces it leaves out and counts; black ground, which it leaves out uncounted; an edge soft over more than 3 px; a step brighter and darker by turns |

`blind(w, {'today': a, 'mine': r})` lays both beside each other at places drawn by lot, sides by lot, and keeps the key in
another folder until `score` has every answer. Whoever made the change should not be the judge.

`judge(out, {'today': a, 'mine': b}, shots=w)` is the read of a whole render, or of two merges, beside the single shots: places by
lot and the largest changes, hidden checks without which nothing is counted, a page for a telephone, a record that anybody can
count again, and a sheet for your person. Its figure by numbers is withheld where a slight blur would read as a gain, and a
grainier picture can read as nearer: the counts say what is known of both. Before a cure is called better, let somebody who did not make it read such a deck.

**A whole render** has four calls. `first_look(master)` holds it against its record: how its run ended, its switches, px that are no number. `lies_on(master, w)` asks
its light at a kept place whether it is the merge that the record names, and tells another restoration, which is no fault, from a switch that is missing, a shift or
another merge. `mix(under, over, mask, out)` lays parts of one render over another of the same stack, and `pieces(mask, {...}, out)` puts every part of the mask on sheets.
How each was tried, and what fools it, stands in `experiments/agent-toolbox-build/masters`.

**A finished picture** has no planes to hold it against. `stripes(picture, out)` finds in it, or in a master, the fine grid that a
merge can write beside glints: lines two px apart. It names the cells, draws sheets and a map, and `.mask()` gives `mix` the
places where another render goes in. A second picture of the same frame is asked by the same call: `s.also(t)`. Its record is
`experiments/quality-fixes-2026-12-18/qf-stripes`.

**Is one patch mended?** The print of `texture` cannot tell. Look at the planes, name the one that shows its skin, `plane=`,
take `cell=` smaller than the patch, and read `.strength` and `.alike` in its cells before and after: both near 1 is
mended. For the whole place add the two counts of weak cells, before and after: they say better or worse, not how much.
The print of `noise_in` is for the whole place: take `n.now / n.today` inside your mask.

These five move to the shelf when a shelf tool can take a window.

**What it cannot do**: name the winner on the card; stop before a stage and hand back the state; run a
stage after the merge; fill without a whole render.

## Memory that a waiting tool holds

numpy and scipy each reserve memory for as many threads as the machine has, 1.5 GB in all on 32, even in a tool that
only waits; so `import bench` and the programs in `scripts/` ask for 4 threads (0.24 GB) before numpy is loaded. Set
`OPENBLAS_NUM_THREADS` and `OMP_NUM_THREADS` yourself before Python starts, and yours stand: 1 for a tool that mostly
waits, more for heavy matrix work. A script of your own that loads numpy before `bench` has to set them itself.
