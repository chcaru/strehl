# A star chart of its glints

![what comes out](preview.jpg)

The glints of the animal and nothing else, drawn as an atlas draws stars: the brighter, the larger, and
each in its own colour. After a moment the animal is there, as a constellation is.

## Make it of your photograph

```
python scripts/studies.py star-chart --master PICTURE
```

What each of these files is: `python scripts/studies.py star-chart`, which prints the card, and which
animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the camera
level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `stars`: how many are drawn at the most, the brightest first
- `body`: from 0 to 1: how much of the photograph shines through

## How it tests itself

A star must be a peak of light that stands out of what lies round it, so a broad shine is no star.
`faintest` says how many magnitudes below the brightest the last one is, by the astronomer's scale.

## Where it is weak

A finished picture has its brightest lights held under white, so the largest stars are nearer to each
other than the real glints were. A master of the merge is brought under white in the same way before it
is counted. An animal of matt skin is refused.

## Where it comes from

First tried on Cyphogastra: [the record of that round](../../experiments/agent-toolbox-4/compose.md). It
was written anew here, so that it asks for files and holds no number of that animal.
