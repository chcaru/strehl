# Trial three: the lanternfly, by a fresh agent, from the document alone

**Summary.** The document's way works on a matt, patterned animal: a plain picture, two versions beside it, three
hard places and a labelled plate were made in about half of the forty minutes, with plain Python and `strehl
develop`. What did not carry over is the document's idea of the subject. This animal has no mirrors and almost
nothing burnt. It has two populations of skin, five stops apart, and a pattern that *is* its anatomy.
Three things broke. The example `skin()` of section 3 would halve the light of the black legs. Cover from near by
drew a wing vein that does not exist. The first gain on the legs also lit the ground round them. The design has no
word for a plate, a label, a frame that is turned by a few degrees, or a question of fact ("is this wax or dirt?").
The version to offer is "velvet"; "even" is the careful one. Nobody has chosen yet.

| | Plain | Even | Velvet |
| --- | --- | --- | --- |
| What it is | Strehl's Develop, the owner's own settings, black ground asked for | the same settings on a master of mine | "even", then own code after the curve |
| Lightness L*, 10 / 50 / 90 % of the animal | 3.6 / 27.6 / 58.1 | 3.9 / 28.7 / 56.8 | 3.2 / 23.6 / 53.5 |
| Brightest channel of the legs, median, of 255 | 28 | 50 | 50 |
| Share of the animal with a channel over 98 % | 0.010 % | 0.0005 % | 0.0004 % |
| Drawn | 0 | 0.21 % | 0.21 % |

All MEASURED on the full-size files. [Three versions](trial-lanternfly/three-versions.jpg), [hard places at full
size](trial-lanternfly/hard-places.jpg) (head, foot, net; plain, even, velvet), [the
plate](trial-lanternfly/plate.jpg). The large files lie in the lane's folder on G:, under `out/`.

**What was done.** Before the curve, as a float master: 14 foreign bits covered from near by; legs up by 1.6 stops,
head by 0.8; the wing evened from side to side by 0.7 of a fitted slope (0.58 stops over 2,400 px); the brightest
wax held. After the curve, for "velvet": the yellow of the leathery wing a third quieter, the red a tenth stronger,
the middle tones deeper, the blue taken out of the black spots, the gold of the net kept.

## What an honest eye says

- **Better than the plain picture:** the legs can be followed to every claw; the red leads, because the skin round it
  is grey again and not mustard; the head has a face. "Even" alone is a small step, hardly seen on a phone.
- **Not better:** the wax on the head is a little nearer to white in both. The side light may be the wing's own
  browning, not the lamp: one view cannot tell (ARGUED). The legs look more violet than a careful eye might like.
- **Left standing:** a stalk in the notch of the wings; a magenta ring round one white dot at x 961, y 4988, with a
  fine mesh in it. The master holds that dot at three equal colours over 1.0. The shots were not opened, so
  whether the merge made the ring is UNVERIFIED.

## The log: what did not fit, was untrue, or sent me the wrong way

1. **`skin()` in section 3 is a beetle's tool.** It divides by the median light of the animal. Here the median, 0.076,
   lies in the gap between black membrane (about 0.005) and grey wing (about 0.15), where hardly any skin is. The
   function would halve the light of the legs and of 36 % of the animal, all that is already black (DERIVED from
   the master). `p.once('usual', median)` is a safe *mechanism* with an unsafe *number* on any patterned animal.
2. **Section 8's table is for metal.** `pure`, `roll-off` and the glint tools had nothing to do. "What has fooled
   others" names no fault of this animal. The faults here: black limbs lost on black, a warm cast that swallows the
   grey, foreign scales, side light, a crust that may be the animal's own.
3. **"Skin from near by" is not harmless on a pattern.** A stalk lay over the net of veins. The cover matched its rim
   well, and [drew a cross-vein that is not there](trial-lanternfly/false-vein.jpg) (left as captured, right the
   cover, five times). It was thrown away and the stalk left. A smaller cover, in the third row of the hard places,
   still shows a faint false bar. On a net wing, a moth or a fern, the pattern is the evidence. The mark
   "0.21 % drawn" says nothing about that.
4. **The first cover copied a wax flock onto the shield,** since the best match for a rim beside wax holds wax. It
   took a second rule, "nothing brighter than the rim", for that place only. The same rule made other places worse.
5. **"No finder tells dirt from animal by itself" (section 14) is true, and here no person at the screen can either.**
   White flocks sit on the eyes, the head and the shield. Wax of its own, mould, or dust? They were left. Two toothed
   scales, which look like a moth's, are foreign in my reading (ARGUED), and were covered. The document knows a row
   "leave this one", and no row "ask what this is".
6. **A gain on a limb lights the ground.** 109,101 px outside the animal were no longer black after the first gain; the
   plain picture has 1,789. With the gain held inside the outline 79,621 remain, half of them within 2 px of the edge,
   99 in 100 under 3 codes of 255 (MEASURED). `ground` counts what it cuts. Nothing counts what a later layer lights.
7. **Masks by size failed for the legs.** Peeling the body off with a round brush left a dark step where each leg meets
   the wing; it showed only in the picture. An outline typed by hand mended it. "Give the part a name and it stays" is
   right, but the legs are "the animal, less the wings, less the head", and no line shows how to subtract.
8. **`turn = 1` is a quarter turn. This animal lies 13 degrees off.** The owner wants it head up with one even margin.
   The final text has no word for a small turn, a crop or a margin, yet `offer` promises "one frame for all of them".
   I wrote that frame by hand, and its table of numbers is what all three pictures, and the plate, share.
9. **`see.py` wants addresses of files on their side.** `tonight.md` says "in pixels of the files given", and its four
   traps say to stand *arrays* up. Given the upright address of the head it showed a piece of the wing, on its side,
   and ended without an error (MEASURED). The row needs "x and y as the file lies". I wrote a viewer of ten lines.
10. **A folder's name is not a stack.** The newer master handed to me as this animal lay in a folder called `lantern`.
    It holds the black beetle, merged with a rule of that name (VERIFIED in its log and by looking). So there was no
    depth file and no newer merge. `renders` must show the picture and the source, not trust the folder. `lantern`
    is also a tool's name on the draft shelf: a tool named after a thing will meet that thing.
11. **`lost`, `window`, `fold` and `peek` could not be tried,** as the shots were closed to me. The page has no route
    for an agent that holds a master and nothing else, which will be common: section 3 loses its first half.

## What was true and good

- **`--seed-ground-key` is all the `ground` that this animal needed.** One clean outline, every bristle of the wing's
  rim kept, no hole in the black spots or the net, 1,789 stray pixels (MEASURED). The three programs of the
  shelf were not needed. The table should say: try the switch first.
- **The float master as a `layer` works on the whole picture,** not only on the crop the reviewers tried: description
  line copied, on its side, strips of 9 rows; every setting of the owner's was taken (MEASURED).
- "Look at the plain picture first and write down what it does well" kept me from repairing burnt light that is not
  there. "A sheet of small pictures hides differences": the false vein was found at five times only.
- One address through master, versions, frame and plate: no place was ever typed twice.

## The plate: what I had to invent

The words *plate*, *label*, *leader* and *caption* are not in the final text; "a true scale bar" is one row of the
wishes (VERIFIED by a search). [The program](trial-lanternfly/plate.py) is three lists and one loop, about a
hundred lines. What it taught:

- **A label hangs on the animal, not on the sheet.** Every label and detail holds a place in the master. The figure
  was moved, turned and scaled, and each leader stayed on its part.
- **A detail names its version.** Detail *e* shows the foreign scale as captured, while the figure shows it covered. A
  plate mixes versions on purpose, and must say so beside the detail.
- **Magnification is always true, millimetres are not.** "2.3 times the figure" needs no record. No record that was
  read holds a scale, so the bar is 1,000 pixels of the master with the millimetres left open.
- **Every word needs a source.** Four kinds were enough: *a record*, *measured here*, *the agent's reading*, *the
  owner's to give*. The name of the species is the owner's word in his list. The names of parts are my reading.
- **Setting faults a program could catch:** two leaders crossed; captions ran past their frame; a letter lies on the
  head. All were found by looking. Sorting labels by the height of their targets cured the first.

## Exact changes

1. **Section 3, replace the example's sentence and number:** "`usual = p.once('usual', ...)`: choose a number that
   means something for *this* animal. A median is right for one kind of skin and wrong for black spots on a pale wing.
   Look at the spread of its light first. Two heaps want two masks."
2. **Section 8, `draw`, add:** "Near by is safe on plain skin. Where the pattern is the anatomy, veins, scales, a row
   of hairs, a cover invents anatomy. There Strehl shows the cover at five times beside the captured place, and
   leaving the fibre is a good answer. The mark says *drawn over pattern*."
3. **Section 8, `layer`, add:** "A gain stops at the animal's edge unless told otherwise, and the look counts the ground
   pixels it has lit." A table row for `ground`: "Try Strehl's own ground key first."
4. **Section 9, `ask`, add:** "`ask` also takes a question of fact: 'the white flocks: its wax, or dirt?' The answer goes
   to the history and binds every later clean-up, on this animal and the next of its kind."
5. **Section 4, one address, add:** "The recipe also holds the *frame*: a turn in degrees, the crop, the margin. All
   versions, `offer` and every plate use the same one. Addresses do not change with it."
6. **Section 4, masks, add:** "Masks add and subtract: `legs = animal - wings - head`."
7. **A new short section, a composition:** the three lists above are enough for a first form, `compose(S, [...])`: a
   figure, labels, details, a scale, notes, each with a place on the animal and a source for its words. To make room,
   cut from section 12 the sample answer of `shelf` or the paragraph on where the rows lie.
8. **Section 2, after "This is thin ground", add:** "A fourth, a matt and patterned one, needed none of the tools for
   metal. It needed its black legs, its grey, and care with its pattern."
9. **`tonight.md`:** the `see.py` row as in point 9 of the log; and a line "You hold only a master? Begin at `develop`."

## Doubts

One animal, one agent, one view. No person has chosen among the three. The taste of "velvet" was steered by what the
owner chose for the beetles, so it is no test of whether that taste holds. "Moth scale", "wax" and "base of the
antenna" are readings of a picture, not findings.
