# Through its own kind's eye

![what comes out](preview.jpg)

A compound eye sees in some hundreds of points. The study shows one animal as another of its kind would
see it while it comes nearer: a smudge, then a shape, then a beetle, and beside that what a person sees.

## Make it of your photograph

```
python scripts/studies.py through-its-eye --master PICTURE
```

What each of these files is: `python scripts/studies.py through-its-eye`, which prints the card, and
which animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the
camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `degrees`: the angle between two facets; give that of its own kind if you find it in print
- `long_mm`: the length of the animal's body in mm, without legs and feelers: measure it
- `acceptance`: how much more than its own angle a facet sees

## How it tests itself

The number of points follows from the angle, the distance and the length, and stands under each picture.
`body px` is the length of the body as the program found it in the picture: what is thin, as legs and
feelers, is left out, and it may lie any way.

## Where it is weak

The angle and the length are given and not measured here: the first setting is a guess for a day beetle
of 40 mm. An animal that the frame cuts is counted as if the part in the picture were all of it. It
shows sharpness and not colour: many insects see ultraviolet, and the camera does not.

## Where it comes from

First tried on the black jewel beetle: [the record of that
round](../../experiments/agent-toolbox-4/wild-form.md). It was written anew here, so that it asks for
files and holds no number of that animal.
