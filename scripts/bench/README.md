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
neighbourhood), `haze` (the haze rule, if the recipe has it on), `noise` (each plane's own noise;
white noise stands in).

**What it costs.** The first call for a place is one whole render of the stack; the window is then found
again at once by program, stack, place, switches and map. A new build of the program fills again; a
window another build filled is refused, unless `fold(w, filled_by=w.build)` asks for it by name, for a
look only: `a.same_build` is then False. A plane that changed on disk is refused. Give `store=` a disk
with room: a window of 800 pixels is some seven gigabytes for 131 planes. Whole renders and folds take
the card or many cores: follow the machine's own rules about sharing it.

**What it cannot do**: name the winner on the card; stop before a stage and hand back the state; run a
stage after the merge; fill without a whole render.
