# The green scarab, replayed in the toolbox's calls

Lens E of the final polish, by the agent who made the pictures of this folder without the toolbox. Read: both
parts of proposal 3. Labels as in `AGENTS.md`. "P1" and "P2" are the two parts; places are `x, y`, as P2 asks.

## Summary

The design fits what I did, once I am inside it. It is thinnest at the two ends: before the first look, where I had to find
out *which render I was holding*, and after the last, where one of three pictures had to be *chosen*. The largest gain
came from changing the master, not from any tone (ARGUED). The largest loss of work was a computed lamp that the owner did not
take. Of my 1,055 lines about 340 only looked at or compared pictures (DERIVED, by file).

## The session, as I would have typed it

```python
renders('green-scarab')                                   # 1  NOT IN THE DESIGN: all renders, their switches
look(ring, at=GLINTS, zoom=3, beside=[bare, off, rim])    # 2  took five scripts; `beside` must take many
m = fold('green-scarab', recipe)                          # 3  the ring; later the haze floor; later the strikes
light, depth = field('light'), field('depth')             # 4  as I did
a = subject(by='light')                                   # 5  not good enough: matte.py and rim.py, 138 lines of numpy
look(light, at=EIGHT, over=a, beside=picture)             # 6  outline.py
c = things(light, size=..., over=1.2); c = like(yes, no)  # 7  dust.py: took 6.9 % of the animal first, 0.14 % at last
clean = fill(light, c - HAND.leave_15)                    # 8  my first fill left dark rings; the look at all ten found it
picture = tone(clean) * a                                 # 9  light.py: own code between `field` out and in; no word helps
lamp = form(depth).toward(...)                            # 10 picture B: ran well, was not chosen
a3 = gain(clean, HAND.dodge)                              # 11 picture A3: one line, was not chosen
look([a1, a2, a3], at=FIVE); export(a2)                   # 12 one frame for all; `export` IS NOT IN THE DESIGN
```

## Where I could not have done what I did

1. **Say what I hold** (1). No call lists the renders of a stack or tells how one was made when it has no recipe.
2. **Mend an outline** (5). `trace` takes typed points and `subject` gives a mask. I walked inwards from each outline point and
   moved it. Only arrays allow that, so they must stay the floor. P2 lists an outline with movable points as asked for: build it.
3. **Finish at full size.** My tone needs 90 px of surroundings, so I cut 60 million px into strips with borders (4.2 GB at
   most). `field` hands out one array and says nothing of strips, frame, margin, 16 bit, colour profile or the final file.
4. **Say "not this one".** A recipe's hands are things done. Fifteen of mine are places to leave alone.
5. **Name what I did.** P1 calls "a thing beside it, taken away" *drawn*. Read strictly, every black ground is *drawn*, and
   so are my cut stain and the rim's skirt. "Ground set to black" needs a word of its own.

## What I wanted and never had

**What would have told me that the first master was soft.** The first picture of this animal was made from a render with
the glint layer off, and its folder did not say so (VERIFIED by comparing pixels, see README). A line "glint layer: off" alone
would not have saved it: a fresh agent does not know that this matters. What would have: on opening, **the same three
glints in every render that exists, side by side, each with its switches**, and "made how: UNKNOWN" in capitals when
nobody knows. `renders-3x.png` is that sheet, and it settled the choice at one look. P2's `look` names both sides, but only
when somebody already suspects something and has a second side to give it.

Also: the planes behind one crumb, since a crumb stands on the skin and a pit's light lies in it (ARGUED, not tried); a true
view at the size a person will see, small screens included, since a fault at 100 % and a choice at 2,400 px are different questions;
and somebody else's outline tool. Each of the three developing agents wrote its own outline, crumb cleaner and crop
sheet (VERIFIED by the files in the three folders). From the program before mine I took four ideas and no code.

## Which guards would have stopped something good

- **"Call a picture finished that carries a debt": never alone (P2, 5).** A2 is such a picture, and it was chosen. Make it a mark.
- **"Light that nobody declared counts as *drawn*" (P1, 8).** My tone is my own code, so the whole picture would read 100 %
  *drawn*. Let the machine say what it can see: "own code; up to so many stops from the master; no place changed shape".
- **A recipe with own fold code and the haze rule is refused.** My last two masters carry that rule.
- **"A test comes first" for the words (P1, 12)** is process, but right. Keep it off the arrays, the eye and the window.
- **Good, keep:** never overwrite; "show what you take before you take it"; the plain picture as the bar; hands that say
  whether they hang on the animal or the master. The last cost me one judgement on a new master, and would have named it.

## Five most wanted, ranked by what they would do for the picture

1. **`renders(stack)`**: every render with its switches, and the same places from all of them on one sheet. The master decides
   the glints, and no tone brings them back.
2. **`look` that is true, on any array of mine, with many sides at one place, one scale, any lift**, and the size it will be seen at.
3. **The animal's outline as a file beside the stack**, soft hairs kept, points that can be moved, black legs included.
4. **`window` from the picture I am developing**: click a crumb, a mesh, a stain, and see the planes there. I found five faults of
   the master and could only write their places down.
5. **My whole program kept as one thing that runs again**: order, frame, hands, leave-alones, full-size export, and steps that
   can be switched. Versions should differ by *one* step in *one* frame. A1, A2 and A3 did, and got one clear answer; A, B
   and C did not. This is also what the shared shelf should hold.

**The sentence for the top:** *Do whatever you can write to this picture; the tools are here so that you see truly what you
did, know what it was made from, and can take any step of it back.*

**Doubts.** One animal, one agent, and the calls above were never run. That a planes view tells a crumb from a pit is a hope.
