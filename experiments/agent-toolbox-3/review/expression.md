# Review of agent toolbox 3, part X: expression

**Verdict: fit for the owner after the changes listed.** The idea is right, and it answers his "more
expressive, less process". Two gallery pictures claim more than they earned, and the words promise more
than they find.

**The three changes that matter most.**
1. **Picture 2: show the arm that was left out.** Three Develop sliders already bring the beetle out of
   its black (finding 1). Picture 8: do not credit it to words that did not make it (finding 2).
2. **Mark every hand.** In seven of nine retold programs a traced outline or a typed number is written
   as a word that finds the thing by itself (finding 3). Say "would" on the front page until it runs,
   and open with pictures 8 and 11 (finding 6).
3. **Answer three asks of the owner that the text passes over**, sharing upwards above all (finding 5),
   and mend the honesty claim for `move` and *chosen* (finding 4).

Reviewed: `docs/proposals/2026-12-agent-toolbox-3.md` at 591de4e02. Bare numbers in brackets are its
lines. Read whole: the proposal, the nine notes, the scripts behind all twelve pictures. Scripts and
pictures of this review lie beside it.

**What was tried that could have shown the opposite.** A fresh agent with the document alone, which
could have made its picture *by* the words. Ten intents, any of which could have gone in whole. Cheats
put to the prototype's rule, with six honest controls first. Each picture at four times. For the main
idea it came out well: programs, own code and the list of failures all helped a stranger within minutes.

## The fresh agent

One agent (Opus, high effort) got the proposal, its gallery, one finished master as an array, the depth
file and Python. No note, no brief. 64 tool calls, about eight minutes. One agent on one animal proves
little; its log is worth more than its picture.

![Left: the master with three stops of exposure. Right: the fresh agent's picture](expression-fresh.jpg)

**The picture** (looked at whole and at four times). It is good: exact black ground in the array, the
eyes back from yellow blanks, the fibre and flakes gone, 0.79 % marked as drawn. The tones of the shell
are close to three stops of exposure. The agent says so itself: twice it had evened too much, and "a
plain +3 stops looks better than my first". At native size the middle of the shield is coloured grain.
That is finding 1 again, on another beetle.

**What helped it:** picture 2's program, "the most useful thing in the document"; the failures of
section 8 ("show the pick" saved the seam and the rims; "no mend is a reconstruction" threw out a copied
pit); *toned* against *drawn*, which made it dim most dirt and fill little. **What did not:** "the 24
words themselves added nothing to the picture". It used none of the eight as something that exists. This
bears on the document's own open question (637), and on the side of its fallback: *build the eye, the
fields and the ports, and leave the words as examples.*

**Where the document misled it** (each checked against the text; VERIFIED):
- `fold` is bold as a first-day word (303, 319) and its own row says that it needs the port. "First day"
  is not defined.
- No word has a signature. `long=3` and `long=2.5` (120, 190): a floor or a ceiling? `gain`: in stops?
  `h.plane == back - 12`: nearer or further? Places are cells in 172 and pixels in 207.
- 326 calls `sizes` *toned*; 423 calls sharpening *mixed*; 434 makes the same step *toned* again.
- 129 calls an empty ground *drawn*; 422 calls black ground *toned*.
- 440 makes any light handed in *added*. So everything an agent makes tonight starts as *added*, while
  picture 8, which is exactly that, is *toned*.
- 316: `subject` "with the depth file" gives wide false rims, since its cells are 16 px. It built the
  outline from light and texture.
- 527: "'Only the hairs' failed too": six words and no cause, for the very intent that it was given.
- There is no page that says: *with a master, a depth file and Python, begin like this.*

**Asked.** That page, twelve lines, with the steps of picture 2 and the three warnings that worked. A
signature for each word. `fold` out of the first day.

## The findings, strongest first

### 1. Picture 2 leaves out its own control, and its sentence is false for anyone who moves three sliders

*The proposal* (62 to 66, 574): "today's Develop shows two green patches. Here the legs, the pits and
the purple rim are there"; step 2 of the build order repeats it.

*Found.* The designer's file `language/pictures/jewel-whole.jpg` has three arms: Develop untouched;
Develop with Exposure +3, Highlights -100, Whites -100; the program. `gallery.py` (`black_beetle`) saves
the first and the third. The arm left out shows the legs, the pits and the outline (VERIFIED by eye). So
does the note `tone-and-colour` (4.1), whose middle picture is "the best develop made by hand so far".

| Codes of 255, median (MEASURED, `expression-arms.py`) | Untouched | Three sliders | The program |
| --- | --- | --- | --- |
| Wing case left, right | 2, 1 | 13, 5 | 53, 36 |
| Shield | 1 | 7 | 41 |
| Green mirror, spread from the 5th to the 95th in 100 | 242 | 206 | 108 |
| Cyan mirror, the same | 207 | 155 | 126 |

So the program does earn something: skin four to seven times further up, and an exact black ground. It
also halves the green mirror's range, against "the flashes keep their own relief". One of the "two green
patches" is cyan. The owner will find the missing arm the first time he moves a slider, and then doubt
the other eleven pictures.

*Asked.* Show all three panels. Say "untouched" for the first. Write: "Three sliders bring the legs
back. This program lifts the skin four times further and pays with flatter mirrors." Change line 574 in
the same way.

### 2. Picture 8, the best picture, is credited to words that did not make it

*The proposal* (187 to 195): `RETOLD`, which line 36 defines as "the same steps in the words of section
4". The text uses `aim`, `like` and `form`.

*Found* (VERIFIED, `eye-and-hand/agents/no-kit/beetle.py`). There is no `aim` and no `like` in the
script. The net was lit by a curve of nine typed anchors from light to lightness. The places were typed
polygons. The printed text leaves out nine dodge-and-burn spots, about ten traced outlines, the claw
tips and the belly edge drawn by hand, a smudge taken out and a bloom. The note itself says of `aim`
that no finished program used it, and the one picture made from stated values came last with every
judge. So two of the eight first-day words are advertised by a picture that is evidence against needing
them.

Three more things about the same picture. "Your export, which leaves dark" (184) compares with an SDR
export of a develop made for HDR; the note calls that unfair and the proposal does not. "Four of six"
(184, 280) sounds like a result; the note gives the order of the first three 55 to 65 % certainty, and
the judges are the same model as the makers. The dome gain is written as 0.4 + 1.5 x facing; the script
has a floor of 0.06 and the sixth power.

*Asked.* A third tag, `SKETCH`: "how it might read in these words; not the steps that ran". Use it here,
or print the real steps. Say "a slight preference among judges of the same kind as the makers".

### 3. RETOLD hides the hand in seven of nine programs, and one printed program returns nothing

*Method.* Every script behind a picture was read whole beside the printed text (VERIFIED).

| Picture | What the text says | What ran |
| --- | --- | --- |
| 1 (RAN) | Eight lines of card code | True, but the wish itself, "face sharp", lives in FOCUS, four numbers a place made by 63 lines of Python. The reader never sees where to say it |
| 2 (RAN) | The whole program | True. `edges`, `seen` and `subject` are about 40 more lines, and two of the three are in no table |
| 4 | `share=lambda h: h.plane == back - 12` | `back` is a smoothed real number, so no plane is ever equal to it: as printed the disc picture is empty (DERIVED). The script reads between two kept planes |
| 5 | `field('depth', peaks=2)`; `outline('far wing')` | About 60 lines: peaks, two sheets started by hand at planes 85 and 110, a second round that uses the traced outlines. 80 projected steps |
| 6 (RAN in part) | "RAN AS PRINTED on three full-size pieces" | Those pieces are not the picture shown, which `moved.py` made. Line 35 promises "this very text made the picture". The height scale 1.6, on which every shadow rests, was typed and is marked ASSUMED in `form.py`; line 159 does not say so |
| 7 | `trace([...], width=14)`; `measure(light, 'colour by angle')`; `width=23` | `trace` snaps nothing, the stroke is a plain line. The colour law is four typed points, two of them guessed (line 402 admits it, the picture does not). The "answer" 23 is typed in as an input |
| 9 | `outline(whole, past='fourth joint')` | A polygon of 25 points drawn by hand. "Nobody had to mark it" is true of the amber only |
| 10 | Three joints by hand; 16 px a plane guessed | Honest as printed. `paper` is not defined |
| 11 | "labels" in the sentence | No label in the program. Eight leaders, names and the section line are typed coordinates |
| 12 | `v.into(near, when=sharper)` | No sharpness is compared. The crossing is a typed range of zoom and a typed circle |

Pictures 3 and 10 hold. The pattern matters more than any row: **each place where a person or an agent
pointed, traced or typed a list has been written as a word that finds the thing by its name.** That is
what a photographer will believe the instrument can do: say 'far wing' and get the far wing.

*Asked.* A mark in the printed text wherever a hand stood, for example `outline('far wing',
by_hand=EDGE_B)`. Picture 4: a bell round `back - 12`. Picture 6: tag it RETOLD and print the 1.6.
Picture 7: `width` as an output. Picture 12: `when=` the zoom range. Line 36: "the same idea", not "the
same steps".

### 4. The honesty section claims less than most, and still a little too much

*The proposal* (414 to 443): seven words; the machine's word was wrong three times of three; "what was
*drawn* is marked"; "the word can be cheated".

*Found.* Programs that cheat were put to the prototype's own rule (`expression-cheats.py`, over
`language/look.py`; six controls gave the six expected words first), and two were made into pictures
(`expression-cheat-planes.py 1000 1300`, 66 placed planes of the black beetle). MEASURED.

| The cheat | The word it gets |
| --- | --- |
| **Invented surface as chosen.** A mean over the planes, weights of 0 or more that add up to 1, the weights a painted honeycomb | *chosen*, and by the definition in line 421 rightly so |
| **A learned fill inside the agent's own array.** `light * (model / light)`, or the model's output handed in as a "gain" | *toned* |
| **Moved light as captured.** `most(light, near(1 %))`: each place takes the brightest light in its neighbourhood | *captured* (a fault of the prototype) |
| **Another photograph's eye** laid in by a mask | *captured*. No word exists for it |
| `fill()` of the prototype itself | *toned* |

![Left: a plain stack of the place. Middle: a honeycomb made only by choosing planes. Right: an eye made only by one gain a place](expression-cheats.png)

The middle picture is the strong one. Every colour value of it lies between the darkest and the
brightest plane at its place (1.0000 of them), because the median place spans 2.2 stops over the planes.
Its likeness to the honeycomb is 0.74; the plain stack's is 0.005. So *chosen*, the second weakest word
and the one meant for today's stack, can carry a structure that no plane shows. The right one passes the
check that line 434 says "needs no rule" (one factor for all colours, to 8 parts in 100 million).

The narrow claim holds for `fill` as the note `drawing` built it. It does not hold for `move`: picture
9's text has no argument that says "this stands in for a lost part", so the machine cannot know it from
a turned beetle. Its table line (321) says *moved*.

A smaller fault in the same section. *Mixed* covers sharpening (423), and today's masters are restored
for the blur of the lens; the plate prints that sentence on itself. By the document's own table a
picture from a restored master is *mixed* or stronger. Picture 11 says *captured* (VERIFIED on the
plate); 2, 6 and 12 say *toned* and *captured*, and their masters were not checked here.

*What the machine CAN know, and the design should say:* which arrays entered, from whom, with their hash
and their time (planes, engine's own measurement, typed by hand, outside code); which photograph each
light came from; the range of a gain in stops and the finest size of detail it carries; the share of
places outside the range of their own planes; whether weights that chose planes came from the planes or
from outside. None of these judges honesty. Together they let a person ask the right question.

*Asked.* (a) `move(..., stands_in=True)`, or take `move` out of the claim. (b) After "The word can be
cheated": "even *chosen* can hold an invented surface, when the choice itself was painted". (c) "Any
array from outside is named beside the word: *toned, with 2 arrays from the agent's own code*." This is
the cheapest true mark there is. (d) A word, or a rule, for light from another photograph. (e) Say what
*restored* is.

### 5. Three of the owner's asks have no answer in the document

Line by line against his four notes. What is answered well: **expressive** (a program, not a list of
operations); **not getting in the way** (own code is first class, a word may be opened or left); **asks
the human** (section 6, the strongest page); **undo**; **marked generative output**; **process** (the
walk, the score and the jury are gone). What is missing (VERIFIED by search of the text):

- **"it self promotes reusable work ... offer their human to make contributions correctly", "a community
  of agents".** Not a word. "Contribute" and "community" do not occur. A good program of one agent has
  no road to the next agent, nor into the engine.
- **"reviews, and general management UX for the agent's changes".** Line 464 dissolves it: "there is no
  list of changes to have seen". An owner who comes back after a night finds one text and one picture.
  How he sees what changed since his last look, and keeps the half he likes, is not described. Taking a
  line out by its switch is close and is said in one clause (380).
- **"Trust the author", "recognize when it's external".** Three lines (446 to 448). What he sees when a
  stranger's program arrives is not said.

And one that is answered in part: **"fully utilize, extend and enhance Strehl and its internals".** The
ports open the fold and a place before the tone curve. Placement, the noise model, the join of the short
exposures, the restoration and the glint layer stay shut, and section 10 only says that a guest must not
break them. That may be right. It should be said as a choice, with a line on what opens later.

*Where it is still process:* the table of ten old decisions (456 to 467) and the "Where the other names
went" table (345 to 359). Both are for the people who wrote the notes. They cost a phone reader four
screens. *Asked:* move both behind a link; add six lines for the three asks above.

### 6. The first two screens: true, but the weakest pictures stand first

Read as a photographer on a phone, the first 110 lines (1,159 words, 32 lines of code). The opening (8
to 27) is the best page of the document: concrete and about pictures. After it he would believe: an
agent writes a text, Strehl runs it on my stack, I see the picture beside it with handles. **He would
also believe that this exists.** Line 3 says that nothing is built, and line 14 onwards speaks in the
present: "Strehl runs it over the stack. You see the same program as a tool with handles." Line 361 to
380 do the same, with a drawn panel.

Picture 1 at phone width: three weevils. The melting wing cases can be seen, the rings cannot. At four
times, the snout's tip, the mouth hairs and both antennae go soft with the back, so "the face is sharp"
holds for the eyes and the base of the snout. Its text is card code with `field(FOCUS, 0u, 1u, h.x,
h.y)`. The line under it says that a computed blur looks nearly the same. A reader who stops there has
seen a subtle picture, an unreadable program and a reason not to bother.

Picture 8 needs no explanation at any size. So does 11.

*Asked.* Order: 8, 11, 2 (with its three panels), 12, 5, 6, 1, then the rest. A finger's length of text
for each; the programs folded behind a link or after the pictures. "Would run", "would see", until it
does.

### 7. The words

**One word for two or more things.** (Lines are the printed uses.)

| Word | Its meanings here |
| --- | --- |
| `measure` | A percentile under a mask (76); a property of the lens, by a sentence (135); a law of colour, by a sentence (174); sorting by facing, with `by=` (353). A string that names a measurement is a wish, not a word |
| `trace` | Snaps to a vein (331); a plain painted stroke (172); two joint points (207). No picture in the gallery uses the first |
| `outline` | Listed as plain arithmetic (304); a finder of parts by name (137); a hand polygon (209) |
| `bell` | A weight curve (48); a blur (153) |
| `near` | A neighbourhood (`language`); the closer stack (240); the front wing (134) |
| `share` | A fold function (55); a percentile (76); the share of drawn pixels (416) |
| `move` | Turn, viewpoint, register, transplant (321). Four errors, four honesty words, one name |
| `light` | The finished picture; one plane's; a function of the fold; a thing's brightness |

**Two dialects.** The programs that ran say `w.light`, `w.handle(*h)`, `w.measure('body', lambda u:
...)`. The programs that did not say `light`, `handle('time', clock=...)`, `measure(...)`. A reader
cannot tell which one he would type.

**Used and never defined:** `edges`, `seen`, `around`, `carried`, `core`, `usual`, `net_places`,
`lemon_places`, `black_joints`, `overlap`, `hairs`, `ground`, `veil`, `paper`, `spot`, `sharper`.
**Defined and used by no picture:** `look`, `ruler`, `medium`, `sizes` (MEASURED, a search of the twelve
texts). `look`, called the first of the four layers, has no example at all: no call, no answer, no
picture of what comes back.

**The missing words**, from the ten intents: a *part* of an animal by name with a hand outline behind
it; *thin things* (hairs, antennae) with their own place and direction; *focus* as a wish and not as a
field to be built; a *set* of pictures; *air*, or distance; *from another photograph*.

**The first-day eight, tonight** (VERIFIED in the scripts):

| Word | Tonight |
| --- | --- |
| `measure` | Yes: numpy |
| `field` | Yes: the master and the depth file. The table's `trust` is page 2 of that file, which the text does not say |
| `subject` | By a script. The note's version needs `edges` from the prototype session |
| `like`, `things`, `aim` | A script each, in three folders, with three ways to load a picture. Nothing tells an agent which file |
| `look` | No. The desktop gives 1,024 px and no mask; nothing says *quick* or *true* |
| `fold` | No |

So an agent can use two of eight as they stand, four after a search and a port of someone's script, two
not at all. *Asked:* one line for each of the eight with the file to run tonight and its call; a worked
`look`; one dialect; `outline` and `measure` without sentences as arguments.

### 8. Section 8 is honest and not complete

It names more failures than most documents of its kind, and nothing in it was found to be false. Left
out or softened, each stated in a note (VERIFIED):

1. **On three of six animals today's develop is as good as the solved one, or better** (green-gold
   scarab, weevil, Cyphogastra: `tone-and-colour`, line 243). It is the largest omission. The document
   says that a look "dulled two animals"; it never says that today's picture was the better one.
2. The solved mirrors hold *less* structure than the by-hand arm (`tone-and-colour`, line 177). Same
   subject as finding 1.
3. No HDR picture has been seen on an HDR screen, and the prototype clips to sRGB, "the HDR file
   included" (line 267). Step 1 of the build order promises versions "for your HDR screen too".
4. `settle` removes faint scratches with the noise (line 222), while picture 3 sells faint scratches.
5. Hard lights fail in the form's light (`form-and-light`, line 52). Eyes lose their glow under even
   light (169). Clipped places come down grey, with a false texture (67).
6. The kept window differs from the full render by 13 % (it is in table row 9, not in section 8), so
   *quick* and *true* part again exactly where the speed claim is made (553 and 554).
7. In the port's own whole picture the black ground is lifted in both arms (`engine-ports`, 158). The
   owner's rule is exact black.
8. The whole renders with the programs of pictures 1 and 3 ran with restoration off (`engine-ports`, 5).
   They are not today's quality at full size. Step 8 only asks whether restoration "can bear a guest".
9. The scale and "drawn, names all placed by measurement" on the plate: the names were typed at
   hand-chosen points by an agent who is no entomologist. The plate says "from a ruled slide"; line 248
   says "for want of a photographed slide". One of the two must change.
10. A true glint was removed as dust (`drawing`, 111). Cross veins under flakes are gone for good
    (`material`, 124).
11. The two agents with the mended kit wrote down *no* friction on two subjects where the agent without
    a kit wrote four (`eye-and-hand`, 60 to 74). It speaks for a kit and is not told beside "the one
    without a kit did as well". The third kit was never given to a fresh agent.

*Asked:* add 1, 3, 5, 7, 8 and 11, one line each; mend 9.

### 9. The gallery, looked at whole and at four times

Two places each, nearest neighbour. Not named here: sentence and eye agree.

- **1.** See finding 6. **2.** See finding 1; the flat green patches with hard edges are there as said.
- **3.** Holds, and holds well: scratches of the captured plane are in the program's picture and not in
  today's. A smooth green veil still covers half of them between the two dust lumps. The tones of the
  four panels are not the same display, and the text does not say so.
- **4.** The discs are real, with rings. In both places looked at they lie beside the pits, not on them.
- **5.** Rings, red and black ghosts, a cyan stripe left in the near wing. Disclosed.
- **6.** The green flecks beside the right claw stand in the even panel too, so they come from the
  evening and not from the new light.
- **7.** The painted stroke is 25 px wide, the answer about 90, and it runs off the lower edge and up to
  the shield. "Shows what that lamp would do" is right; "be told where to put the lamp" is the headline
  and is not yet earned, as the text says.
- **8.** Pits and net crisp at 2,000 px. Some hairs beside the hind legs stand free, with black between
  them and the leg. Not said.
- **9.** The join cannot be found at four times. Good work.
- **10.** Black crumbs hang round the joints, as disclosed. At phone size it is one of the best.
- **11.** The best sheet here. Contour lines run round the legs at 0.5 mm with an error of 10 %.
- **12.** "The whole weevil": the first still cuts off its hind feet and one front foot.

### 10. Prior art for the five things "no note found elsewhere" (626 to 629)

UNVERIFIED beyond abstracts and pages; two rounds of searches.

1. **One text over one stack for focus, form, light, tone, plate, film.** Nothing found. Nearest: node
   graphs of compositing programs, which hold depth, relighting and defocus in one script, over rendered
   layers (Nuke, Houdini).
2. **A hole that becomes a request for frames.** *Something close exists.* Baek, Pajak, Kim, Pulli and
   Levoy, "WYSIWYG Computational Photography via Viewfinder Editing", SIGGRAPH Asia 2013: strokes on the
   live view edit tone and focus, and these edits choose the exposures and the focal stack that are
   captured next. What stays new is the hole in a *program*, asked of a person, after the capture. Cite
   it.
3. **A painted highlight that names a lamp for the same rig.** Painting to a light is old (Schoeneman
   1993, Poulin, Shesh and Chen 2007; the first is cited). For real lamps: Anrys and Dutré 2004, a
   painted target solved for the strengths of about 40 fixed studio lamps. What stays new is the *place*
   of one lamp. Cite it.
4. **Captured blur discs laid back on a sharp stack.** The exact step was not found. Jacobs, Baek and
   Levoy (cited) already compose free focus from captured slices, and "defocus stacking" (Gockel 2016,
   Kopp 2021) lays captured blur behind a sharp subject. "Discs of the glints alone" is the new part.
5. **A film from one stack into a closer one with a true bar.** Not found for focus stacks. Microscopy
   joins registered magnifications into one zoom (correlative and virtual microscopy), and NIST's Deep
   Zoom work records a film through a pyramid with its zoom level for every frame. Say "for focus
   stacks".

*Asked:* add 2 and 3 to the "Known" paragraph; narrow 2 to 5 in the words above.

### 11. Ten intents, written in the proposal's words

None of the ten is worked out in the notes. The words were taken from section 4 as printed. "?" marks a
name that the document does not give. "Shorter" compares the text with a script over the master and the
depth file. All ten are ARGUED: nothing can run them.

**1. "The hairs glow as if lit from behind, and the shell stays matte."**
```python
hairs   = things(light, size=(0, 40*um), long=6)
picture = light * exp2(1.5 * hairs.mask? * f.toward(100, 0)) * subject()     # and the shell?
```
Half. `things` finds what is bright and long, so a dark hair on black is never found. `form` has cells
of 16 px and a hair is a few px wide, so a hair has no facing and `reach` cannot light it. "Matte" has
no word, and section 8 says that it needs crossed light. The words do not say that hairs lie outside
`form`. *Shorter:* arrays.

**2. "The weevil as a species plate, with the parts that name it beside it."**
```python
s.add(view(light * outline('rostrum'?), times=30), box=...)
```
`sheet`, `view` and `bar` carry it well, and this is where the words beat arrays clearly. The hard part
is the part: `outline('rostrum')` is a string where a hand outline must stand, and which parts name a
species is knowledge that no word asks for. *Shorter:* the words, by far.

**3. "The dull dead eye looks alive, and no facet is invented."**
```python
eye     = like(yes=eye_places)
picture = light * exp2(eye * (0.8 + 0.6 * f.toward(35, -30))) + eye * 0.05 * shine(f, lamp=(35, -30))
```
Sayable. The honest word is not clear. The gain is *toned*, the reflection is *added*, and an eye that
looks alive is what the viewer will call drawn. The words say how the light was made, not what it makes
a viewer believe. *Shorter:* equal, once a form exists.

**4. "The same look on seventy specimens, and each is still itself."**
```python
for name in names: picture[name] = aim(opened(stack(name)), {subject(): {'median': 34, 'spread': '>40'}})
```
Not sayable. `aim` holds one picture. Nothing in the 24 words holds a *set*: no "darkest of the seventy
stays the darkest", no goal that is a relation between pictures. Section 5 says that numbers do not
travel, and section 8 that one lightness for all gave a dull weevil. The document knows the trap and
offers no word. *Shorter:* arrays, as two passes: read seventy medians, press their range to a third,
write seventy targets.

**5. "A film in which the light goes once round the animal."**
```python
t    = handle('time', clock=12*s)
lamp = f.toward(65, 360*t) * reach(f, (65, 360*t), soft=0.2) + 0.05 * reach(f, 'sky')
v    = sheet(1080*px, 1350*px, film=30).add(view(light * exp2(gain + stops(lamp / mean(lamp)))))
```
Sayable, whole and short. It is the best case for the vocabulary. Two things stay unsaid. `mean(lamp)`
is taken again for each frame, so a lamp that grazes the animal is lifted to the light of one above it.
A gain cannot move a glint, so on a shiny shell the shadow goes round and the flashes stand still.
Section 8 has that warning for a turned beetle, not for a turned lamp. *Shorter:* the words.

**6. "It looks as big as an elephant."**
Distance, a low viewpoint, air between near and far, a shallow slope of light. `move` gives a viewpoint
a few degrees off, `gain` by `f.height` gives a kind of air. "Air" (far things paler, bluer, flatter)
has no word and would carry *added*, though it is a plain mix by depth. *Shorter:* arrays, three lines.

**7. "Show me what is not the same on its left and its right."**
```python
other = move(light, axis?, axis?, mirror=True); picture = stops(light) - stops(other)
```
Nearly. `trace` gives the axis. A real animal is bent, so the two halves need a warp, and `move` has
turn, shift and scale. `move(onto=)` could register the mirrored picture to the first; the document
shows it only for two stacks. A true instrument for *seeing*, and the document has no such example.
*Shorter:* equal.

**8. "Two beetles face each other in one light."**
```python
b = move(stack('b'), at_b?, at_a?, mirror=True); picture = where(b.height? > f.height, b, light)
```
The words exist. The result carries *moved*: "captured light shown at another place than it was seen".
Nothing says that the meeting never took place. The prototype's rule says *captured* (finding 4). A word
for "from another photograph" is missing. *Shorter:* equal.

**9. "Only the path the eye takes is sharp: eye, shoulder, seam. The rest gives way."**
`fold` with `share` from a FOCUS field can do it, and nothing after the capture could before. Making
that field is the work: the wish by depth, the edge of each near thing, the seam. `focus.wgsl` reads
four numbers a place from a field that 63 lines of Python made, and the document neither shows nor names
them. *Shorter:* the words, if the missing one existed: `focus(path, soft=...)`.

**10. "The pits of the shield as a landscape at dusk."**
```python
f = form(); picture = light * exp2(stops(f.toward(82, 200) * reach(f, (82, 200))))
```
The text is legal and the picture will be wrong. `form` has 16 px cells and smooth shape only, and the
pits are smaller. Nothing in the word `form`, or in its table line, says so. Section 8 does, 150 lines
later. It needs the second lamp. *Shorter:* neither can do it.

**The count.** Three are sayable whole (3, 5, and 2 but for the part). Four are sayable with a hidden
hand or an invented argument (1, 7, 8, 9). Three are not (4, 6, 10). The words are clearly shorter where
the thing is a *view, a sheet, a film or a merge*. They are no shorter where the thing is *a tone on a
place*, since the place is the work. Six of ten depend on a mask whose making is the hard part, and the
vocabulary writes that as one word.

## Check of the revision e522c65e0 (2026-12-24)

Read whole: the revision (718 lines), the root's word for it, the new file `decisions-and-names.md`.
Checked again against the scripts of pictures 1, 6, 7, 9 and 10, the note `eye-and-hand`,
`develop_cmd.rs`, and the new or changed pictures. Line numbers below are the revision's. Nothing was
rendered. Every link in both files resolves, every script named in sections 3 and 5 exists, and the tags
count 3, 8 and 1 as said (MEASURED).

**Verdict: fit for the owner after the exact changes at the end.** They are small. None needs another
round.

### The nine findings

| Finding | State | Lines, and what is left |
| --- | --- | --- |
| 1. The black beetle's control | **MENDED** | 93 to 103, 649. Three panels, gain and cost with figures, no hidden hand |
| 2. The scarab's program | **MENDED IN PART** | 40 to 64, 353 to 358. `aim` and `like` are gone, the real curve is printed, the judges are softened. Left: steps are still missing, and "came first" (51) says again what 356 takes back |
| 3. Hidden hands | **MENDED IN PART** | Named in full in 2, 3, 4, 5, 8, 9, 11 and 12; the programs of 4, 9 and 10 now say what ran. Left: 1 (above); 6 gives the typed number in the wrong unit; 10 hides that its base picture had been calmed |
| 4. Honesty | **MENDED IN PART** | 488 to 521. All three cheats get their right names. A new cheat passes (below) |
| 5. The owner's three asks | **MENDED**, but for one sentence | Coming back after a night: 451 to 459, a real answer. A stranger's program: 542 to 552, the same. Up into the engine: 528 to 540; how *another person's* agent would find a program is not said, and the heading "Others'" hides that. What stays shut: 684 |
| 6. The first screens | **MENDED** | 3, 14 to 17, the order. See below |
| 7. The words | **MENDED IN PART** | 375 to 423. Signatures, states, files, one dialect, `fold` out of the first day, a worked `look`. Left: `ask` takes `shows` in 280 and 419 and `instead` in 468; `high` and `exp2` are still unexplained in the one program that readers are sent to |
| 8. What does not work | **MENDED IN PART** | 560 to 571, 76. The large omissions are in. In exchange the solved black beetle's ground, 0.18 % not black, fell out. That is his own rule |
| 9 and 10. Gallery and prior art | **MENDED** | 128, 250, 310; 691 to 703 |

**Is the scarab honestly described as what ran?** Nearly. The curve, the dome, the red outline and the
spots are right (VERIFIED). Not told: a light placed by hand on the head, up to four times its own; two
smears beside the animal outlined and erased (in the program, not in the plain lines); the grey crust in
the pits turned down; a soft glow and a sharpening at the end. The last two are *mixed* by the
document's own table, and the entry says *toned*.

**The cheats, again on paper.** Honeycomb by painted weights: *drawn* by line 498. Model as a gain:
*drawn*. A model that computes its gain "from this stack" would fit *toned* too, but the strongest word
wins, so it holds. Another photograph's eye: *moved*, and named. **The new cheat: take something away.**
Paint a broken leg, a pin or a third claw to black ground. No light is made and no shape is added, so
the nearest word is *toned*, and nothing says that something is gone. The scarab's two smears went that
way. A second gap: a dodge-and-burn spot is neither a handle nor "a map computed from this stack", so
picture 1's nine honest spots have no word at all. Both are mended by a few words in 494 and 498.

**Would the fresh agent have been served by section 3?** Yes, mostly. It answers what that agent asked
for: a beginning, the axes and the meaning of the depth file, the false rims, the plain picture as a
bar, the pick shown first, where to look. Two stumbles are left. Step 2 needs `master.npy` and step 1
never makes one. Step 5 sends it to picture 3, whose `edges` runs only in the prototype session; the
agent wrote its own guided filter.

### What the revision broke or newly overclaims

- **Picture 7 (192, 194): "eyes and shield sharp" is false.** Only the front edge of the shield is
  sharp. Its back half melts, and the close-up at the right, which shows the rings, *is* the shield
  (VERIFIED at three times).
- **Picture 6 (175): "in pixels. It was typed (1.6)".** The number is in cells of 16 px, as the
  program's own comment says, so about 26 px.
- **Line 382** makes a result of the ten wishes. They were written on paper and nobody ran them.
- **Line 336:** the second agent found the plain picture better than its *first* try, not than its last.

### The first two screens, on a phone

Yes: "Nothing in it is built" is the second line, in bold, and the whole of section 1 now says "would".
The lead picture strikes at any size and needs no explanation. Its text is good: "The legs close in a
ring of ember, gold, green and blue" is the best sentence of the gallery, and the hands come before the
praise. The programs no longer stand in the way. After two screens he would believe that agents made
this from his own stack, that he could have the same tomorrow, and that the instrument is a plan. All
three are true.

### The exact changes

1. Line 34: "the same steps in the words of section 5" becomes "**the main steps in the words of section
   5**".
2. Line 46: "*Toned; dust covered, about 5 % of the surface drawn.*" becomes `*Drawn where dust was
   covered, about 5 % of the surface; the rest toned, with a soft glow and a sharpening at the end
   (mixed).*`
3. Lines 47 and 48: "nine spots of dodge and burn." becomes "**nine spots of dodge and burn; a light on
   the head; two smears beside the animal, erased.**"
4. Lines 50 and 51: "arrays, code and a good eye came first." becomes "**an agent with arrays, code and
   a good eye did as well as those that had a kit.**"
5. Line 59: `* exp2(HAND.nine_spots)` becomes `* exp2(HAND.nine_spots) * HAND.head_light`. Line 63:
   `picture = colour(...) * animal` becomes `picture = sharpen(glow(colour(...))) * animal`, its
   arguments kept.
6. Line 175: "how high a plane is in pixels" becomes "**how high a plane is, in cells of 16 px**".
7. Line 192: "Middle: eyes and shield sharp, the wing cases melting" becomes "**Middle: the eyes sharp,
   the wing cases melting**". Lines 194 and 195: "In the second the eyes and the shield are sharp, and
   the wing cases, the snout's tip and the antennae melt." becomes "**In the second the eyes and the
   front edge of the shield are sharp. The rest of the shield, the wing cases, the snout's tip and the
   antennae melt.**"
8. Line 270: after "two of them guessed" add "**. The beetle's own light was calmed first**". Line 280:
   `shows=light + 0.06 * glow` becomes `shows=calmed(light) + 0.06 * glow`.
9. Line 334: "(both want `master.npy` and `depth.tif` in their own folder)" becomes "**(copy both to a
   new folder, with the depth file as `depth.tif`, and write `np.save('master.npy', m)` there first)**".
10. Lines 336 and 337: "The second agent evened twice too much and then found the plain one better."
    becomes "**The second agent evened too much twice, and found the plain one better than its first
    try.**"
11. Line 339: after "edges kept (picture 3)." add "**Its `edges` is a guided filter over about 2 % of
    the long side, on the logarithm of the light; write your own, the prototype's runs only in its
    session. `high(x, 0)` means: not under 0.**"
12. Line 382: "A review wrote ten new wishes in these words, and there the text was far shorter than
    arrays." becomes "**A review wrote ten new wishes in these words, on paper, and there the text was
    clearly shorter than arrays.**"
13. Line 419: `ask(what, shows)` becomes `ask(what, shows=None, instead=None)`.
14. Line 494: `by handles or by a map computed **from this stack**` becomes `by handles, by a soft
    stroke of a hand, or by a map computed **from this stack**`.
15. Line 498: after "or as a gain" add "**. Also a part of the animal, or a thing beside it, taken
    away**".
16. Line 534: after "smooth ones?" add "**Where another person's agent would find it, a folder in the
    public repository or something else, is not decided.**"
17. Line 565: after "(`tone-and-colour`, 4.1)" add "**, and 0.18 % of that picture's ground is not
    black**".

These add about five lines. The blank line at 428 can go; the rest is worth passing 720 for.
