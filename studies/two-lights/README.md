# Turn the polariser afterwards

![what comes out](preview.jpg)

Two passes of one pose, one in plain light and one crossed, hold everything that a polariser does in
between. The study parts them into shine and skin, and turns the dial after the capture: all shine, the
photograph, all skin.

## Make it of your photograph

```
python scripts/studies.py two-lights --master PLAIN --crossed CROSSED
```

What each of these files is: `python scripts/studies.py two-lights`, which prints the card, and which
animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the camera
level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `film`: False leaves the film out

## How it tests itself

`the passes agree` compares their fine detail after they were laid on each other, and `moved by pixels`
says how far one had to go. The same pass given twice is refused, for nothing differs; so are two
animals.

## Where it is weak

How dark a crossed pass is on matt skin is taken from the animal itself. Metal keeps some colour under
crossed light, so its skin is not grey. A mirror that was above white in the plain pass is too dark in
the shine.

## Where it comes from

First tried on Cyphogastra: [the record of that
round](../../experiments/agent-toolbox-4/invent-physics.md). It was written anew here, so that it asks
for files and holds no number of that animal.
