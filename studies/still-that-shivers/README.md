# The still that shivers

![what comes out](preview.jpg)

A photograph is one draw of many: had the sensor's noise fallen otherwise, it would be a slightly
different picture. The study draws that noise anew on each plane, carries it through the same merge, and
shows the draws one after another. What stands still was seen. What shivers was guessed. The second
picture is the same as a map: how sure each pixel is.

## Make it of your photograph

```
python scripts/studies.py still-that-shivers --planes WINDOW --master MASTER
```

What each of these files is: `python scripts/studies.py still-that-shivers`, which prints the card, and
which animals it was made of so far. WINDOW is the folder of a kept window, of a stack with four shots a
plane. Without a master of the merge the colours are borrowed from another camera, and `colours` says
so. Was the camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `draws`: how many merges
- `x, y`: the middle of the film, in pixels of the upright picture; without them, dark skin beside
  something bright
- `side`: the film's side in pixels
- `zoom`: how many times each pixel is enlarged

## How it tests itself

The merge is done again in numpy, and `off the engine in sensor steps` says how far that lies from the
engine's own at 99 % of the pixels. Over half a step the study refuses to speak.

## Where it is weak

It knows the noise of the sensor and nothing else: no error of placement, and not that another draw
might have chosen another plane. It takes the most memory of all studies and by far the longest: each
draw merges the whole window once.

## Where it comes from

First tried on the black jewel beetle: [the record of that
round](../../experiments/agent-toolbox-4/wild-stars.md). It was written anew here, so that it asks for
files and holds no number of that animal.
