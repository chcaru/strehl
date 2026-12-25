# The bench: open one place, merge it again

**Begin with `python scripts/bench`, typed in the repository's folder:** every call on one screen, a page for
each, and an answer to a wish in your own words. This page says how far a window is to be trusted.

A prototype: names and calls may still change. Once in each shell, `BENCH_PROGRAM` names a strehl built from
this source (`cargo build --locked --release -p strehl-cli --bin strehl` puts it in `target/release`; it needs NASM,
and in a sparse checkout first `git sparse-checkout add third-party experiments/native-gpu-gather`), and
`BENCH_STORE` a folder that exists, with about 7 GB of room a place. Nobody deletes windows.

**For a finished photograph** the way in is `S = stack('its name')`, or the path of a master; then `look`, `develop`,
`renders`, `field` and `offer`, each with its page. They need numpy, opencv-python, tifffile and psutil in Python.
On a PC with one queue for heavy jobs, `BENCH_LOCKS` names its folder. The rest of this page is about windows.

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
with room: a window of 800 pixels is some seven gigabytes for 131 planes. Whole renders and folds take
the card or many cores.

**The lock is yours to take.** No call about a window takes the PC's lock. `look`, `develop` and `offer` take it for a whole
picture, if `BENCH_LOCKS` is set, and inside your own hold, in the same thread, they do not wait for it again. A program
that you start inside a hold does wait, for you: let it take none. Nor wait inside a hold for threads of your own that
hold too: neither ever goes on. On a shared machine put every
call that folds into `render.held`, which writes the ticket: `fold`, `w.why`, the first asking of `written_by`, `moved` or `clamped_to`, and a `window`
that is not kept yet. Put several folds into one hold, and you wait once:

```python
from bench import render
with render.held('the pit, four ways'):              # waits for its turn, gives the lock back at the end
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

**`w.why` and the sharp plane.** It compares how much the light changes within 12 pixels, in the direction in
which it changes least, over each plane's own noise. The rim of something bright changes one way only, so
grain beside a mirror is found. A plane must stand out further the more planes there are; else it says "no
plane is clearly sharp here". If another plane has a hill of its own it names that too: look at both.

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

**What it cannot do**: name the winner on the card; stop before a stage and hand back the state; run a
stage after the merge; fill without a whole render.
