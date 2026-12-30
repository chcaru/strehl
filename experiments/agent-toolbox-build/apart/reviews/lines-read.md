CHANGE THESE (first look, of bf8989722; the second look, of f97debc2f, and a third, on the export, follow below)

# Step P6, `compose` pulled apart: a reader's look at the pass lines, before any run

2026-12-29. Read: `lines.md` at bf8989722, the design's P6 and its papers on compositions, and `compose.py`,
`history.py`, `develop.py`, `small.py`, `history-door.rs` and `history.rs` at main 2e07d6ec9. Nothing was run. What
is said of the code is VERIFIED by reading, sums are DERIVED, the rest is ARGUED. What is quoted with `>` can be
pasted.

The three sentences of the design are all there, each line has something that must fail it, and most of the twins are
good. But the photograph of line A is too kind, one of its failing inputs cannot fail, and the history appears only
in its healthy state. **Points 1 to 7 come before any run.** The rest must stand before the line it speaks of is counted.

## Before any run

**1. A: two of its failing inputs do not do what they say.** The two layers do not touch: one lies at x 280 to 360,
y 600 to 680, the other at x 420 to 480, y 300 to 360. Change *those* two panes over and nothing changes. And "more
than 1 pixel in 1,000" (540 of the 540,000) says nothing about which pixels. The usual lazy pile makes every pane the
whole picture after its step. Its top pane is then the export, and the pile is flat and equal with no work done.

> With the pane of step k left out by hand, the pixels that differ are **exactly** those that step k was the last to
> change. The test counts them from the references R0 to Rn, never from the panes. For pile one that count is
> above 0 for each of its three steps, and is written down before the page is made. Changed over: the exposure and
> the layer before the curve. Planted: a pile whose every pane is the whole picture after its step. It must fail, on
> the exposure's pane.

**2. A needs a second pile.** The first has the order slider, before, after, which is also the order in which Develop
works. Nothing overlaps, nothing comes after a layer, and Relief is off. With Relief on, a layer *before* the curve
changes the whole animal a little, far outside its own place: 1.26 of 3.35 million pixels when I measured it in
the history's fifth round. A pane that is cut out by the layer's mask or box passes line A as it stands, and is wrong
on a real picture.

> Pile two, fixed in `pages.py` before the first run, in this order: a heal; a layer after the curve; exposure -0.3; a
> layer before the curve that lies half over the first one and over the animal's edge; Relief 0.8; a layer after
> the curve, made with a function from the picture as it stands, half over the one before. Lines A and B hold for
> it as for pile one. Planted: panes cut by the step's own mask. That must fail on the layer under Relief.

**3. A: say what "the export" is.** `develop(S).whole()` is the picture before it is a file, and the bench may hand
both sides the same kept file.

> The reference is the file of `develop(S, out='x.tiff')`, without a frame and at full size, read with tifffile, made
> in a BENCH_STORE of its own that the page never sees. `c.picture()` has its shape, its 16 bits and its codes. With
> `S.frame` set, the page says whether it shows the frame or the whole, and is equal to that one.

**4. B: the real `undo` needs a photograph of its own.** An undo is a new line, and the undo of an undo is one more.
After one real undo the history can never have its old bytes again. So the twin fails, or it is quietly made softer.

> The photograph is copied as a folder, before anything is asked: one copy for each step, one for each pair. The real
> undo is done in the copies only, by the same author, with a BENCH_STORE each. The page never sees them. Compared
> too: two steps off at once; one off and on again, which gives A again.

**5. "The photograph has not changed" must be able to see one byte.** "The list of what lies in its folder" is a list
of names. A changed byte in a kept layer passes it.

> Before and after A and B, over the photograph's whole folder and all below it: every name, length, SHA-256 and time
> of last change. This takes in the settings, the side files, the master, both files of the history and the kept
> pixels. Planted, one at a time, each seen: one byte changed in a kept layer; one line added to the history; one in
> the second copy only; a file added; a file written again with the same bytes.

And one thing here is not the lane's fault, but it will meet it. **To ask is not always to look.** Where another program
has changed the settings since the last line, the question `report`, and so `S.steps()`, writes that change down as
a line of its own. Main does so today.

> The settings of a copy are changed with a text editor, and then `S.steps()` is asked twice. One line is added, by
> nobody's step, with the first asking and not with the second. The page shows that change as its own sheet, or in
> the lowest one, by name.

**6. A new line: the history as it really is.** Nothing in A to K has a history that is off, damaged, held or shared.
What must hold for all of it is one sentence: *the pile is the export, or there is no pile and words say why.* Never a
pile that is something else, and never a sheet for a step whose pixels it does not have.

> **L. A history that is not whole, or not only mine.** Each on a copy. "Equal" is line A's.
>
> | State | Pass |
> | --- | --- |
> | the switch off, no history | one sheet, equal; the call says that no steps are kept, and which setting keeps them |
> | the switch off, a history with sliders only, or with layers | the same pile as with the switch on, or refused by name; no line is written |
> | a line in the middle damaged, so that it is read only | refused, in the words of `S.history()`; no page is begun |
> | the same, after its person shut that line out | equal; what no step tells of lies in the lowest sheet and is named |
> | the first file away, the second there | as whole |
> | both away, with kept pixels beside | one sheet, equal, and the notice of the history is on the page's own list of what to look at |
> | the kept pixels of one layer away | refused, naming that step |
> | an agent's step that touches a place its person holds; one that a person's step rests on; one without which the settings do not fit each other | real `undo` refuses these three. `c.pane(step, None)` refuses with the same words, the page's file is as it was, and no line of refusal is written into the photograph's history |
> | a layer that was made from the picture, and a step under it switched off | equal to real `undo`, and `undo`'s sentence that the layer still shows what was there before is said |
> | a step that waits; a step of kind `rule`, which has no pixels; a photograph that was merged again | each is named as what it is. None is told as "did nothing" |
> | two steps of one name; two with no name; five lines made in one `with step('legs')` | every pane has a name of its own, and "legs" is one sheet or one group |
>
> Planted: a pile whose lowest sheet is simply the export with nothing above it said. Every row that asks for a name or
> for words must fail with it.

**7. The steps of a person.** "They lie together in the lowest sheet" is not yet a rule, for a person's step may come
*after* an agent's. Then the lowest sheet is no moment of the history.

> The lowest sheet is what stands when every step with a pane of its own is off: a picture made by `develop` from
> those settings, and not the picture at some line. Pile three: exposure by the agent, contrast by the person, a
> layer by the agent, exposure again by the person. Equal; and the agent's exposure is told as "overtaken by line
> n, of the person", not as "did nothing". The sheet carries the number of the person's steps in it and
> their words. The steps of another agent have sheets of their own, for `undo` reaches them.

*To the root, not to the author:* the rule that an agent takes back no person's step guards the photograph. A page is
not the photograph. On a picture that only its person has worked on, which is the usual one at the desktop, this page
will have one sheet and show nothing. A person's step could have a sheet that is seen and pulled apart and that an
agent cannot switch off. I do not bar the step for it. It should stand in the record as a gap, with that example.

## C, D, E, F: the file

**8. C: a file with one full layer passes most of it.** Put the finished page into the top layer, empty ones under it
with the right names and places: Pillow finds every name, and all laid together give the page. Only the sum is
looked at.

> Each layer by itself: its colour and its cover, read by the second program, are those of that pane drawn alone by
> *main*, once on black and once on white, to the bounds of this line. The names, places and groups that are
> expected stand in `pages.py`, typed by hand. Each layer is left out in turn, and the test names it from the
> pixels, not from the list of names. Planted: the file with the finished page as its top layer.

> What a plain layer cannot do is named, in the file and by the call: a light under the pane (`behind`) is baked
> into the picture that it lights, and moves with that one.

**9. Which program is the second one.** Pillow is, for the flat picture and for 8 bits. But the design's own sketch
found that Pillow 12.2.0, which is the one here, reads the dots of the layers 42 bytes off, and its test put that right by
hand. If the lane's test does so too, it is Pillow with our help.

> The record says which part Pillow did alone and which with the test's correction. The strange reader is written by
> the author. It is a good check and is not called a second program: who misreads the layout once misreads it twice. For
> 16 bits only ffmpeg's flat picture counts as a second program, and for `.psb` nothing does, until one has read it.
> The page `help(compose)` says so in one sentence.

A reader that is neither of the two would settle it: `psd-tools` (MIT, as I remember it: UNVERIFIED), in a scratch
Python and never in the pinned one. Fetching it is the root's word. No source of GIMP, Krita or any other GPL program is
opened for the layout.

**10. Sizes, names, and what the file says of itself.** Three small things that no line asks for.

> A `.psd` holds at most 30,000 dots a side and 2 GB. Larger is refused in words that name `.psb`, before a dot is
> drawn; the test takes a page of 30,001 dots by 20. A name of 300 letters, one with ä, 蝶 and a slash, and an empty
> one come back from the file as they went in, or shortened as the call says.

> The design: *a file for another program says that its panes are pictures.* The name or the note of each step's
> layer, and the call, say that to take it out does not undo the step. And the marks of the photograph (`marks_of(S)`:
> drawn, NOT CLEARED, and what is owed) stand in the file and are said by the call, each at its layer. Planted: a step
> with a mark, written without it. (`compose` on main carries no such marks into its files. That is an older gap.)

**11. D: one more thing must stay.** `S.steps()` is there today and gives a list of rows. `marks_of` reads it.

> `S.steps()` without arguments gives, on pile one, what main gives: the same rows, numbers, words and warnings.
> `test-history.py`, not changed, has main's count. `show='did'` and `show='mask'` are built, so they have a line:
> the mask is exactly the pixels that the step changed; a page of `did` pressed flat is *not* the export, and
> says so.

Each of the six pages needs one thing that can be moved by .1 mm. The pen's page and the masked one may have no word:
name the pane that moves.

**12. E and F: whose change was it?** `against(c)` holds a file against a page, and both can have changed. If somebody
undoes a step after the file was written, every dot of that pane differs, and the call would put it on the file. And an
editor that only opens and saves writes everything anew.

> The file untouched, the page changed since: `against` says that the *page* has changed, and names no layer of the
> file. Both changed: both are told. A file that was saved again without a change names nothing: the test rewrites
> it with other packing, layers trimmed to what they cover, other colours where the cover is 0, and our table gone.
> "Painted on" is one dot, by one code of the file's own depth. In E the dots are held against the strange reader's,
> not only against the writer's own.

## G to K

**13. H: the formula is the author's, and so is the test of it.** A wrong sign, or sheets drawn in the wrong
order, passes. No line says which sheet is in front.

> The places of three points for each of the three views are worked out by hand, on paper, and stand in the test as
> numbers. Turn 30 and turn -30 are each other's mirror picture, and not the same. Where two sheets overlap in the view,
> the nearer one hides the farther: read from the dots, with two sheets of one colour each, for a turn to either side. Turn
> 0 and tilt 0 give G to the dot. Planted: the sheets drawn the other way round.

> In a turned view a length is true along the bar only. The bar says so, or is not drawn. The page says once that
> the gap between sheets is not depth of the animal.

**14. J: the search for names is too weak.** Layer names lie in such a file in UTF-16, and the rest may be packed. A
path passes a search of the raw bytes.

> The photograph is called `Zq-verborgen-7` and lies in a folder of an odd name. The file is searched for both, and for
> the store and the person's folder: raw, in UTF-16 of both orders, and after every packed part is unpacked. Planted: the
> path written once as a name of a layer. Words that somebody gave a step themselves are not searched, and the call
> prints them, so that they are read before the file is sent.

**15. K: its failing input does not fail.** A reader who copies the names out has them all right with two of them
changed over.

> The reader writes for each layer what is *seen* on it, before its name is shown. The key is written before by somebody
> who is neither author nor reader. With two names changed over, the reader must find those two.

**G and I stand as they are.** So do the refusals of J and "a line that fails stays here as failed".

## Memory, and a real photograph

**16.** 40 bytes a dot is a promise for a page. Line A's page is as large as the photograph: 2.4 GB at 60 million pixels,
before the pictures of the steps, at some 0.36 GB each. Every pane costs a develop.

> The call says first how many develops and how many GB it will take, and refuses above what `_room` allows. The panes of
> the steps are read from disk and not held together. The measured peak is taken with three steps and with nine, and
> does not grow by a whole picture for each.

**17.** The made photograph has 600 x 900 pixels. There a halo, a tile and the light that Relief carries far are all as
large as the picture.

> OWED, and said so until it is done: lines A and B once on a copy of a real photograph at full size, with Relief on,
> one step of each kind. The root says when, for it takes the card and memory.

## Not in the lines, and not in the list of what is not built

The design's page begins "from the merge": the merge's own switches as panes. *Take it over*, one step off for good
from the page, stands there too. Both may wait. The record must say that they do, for "each step" will be read as both.

# Second look: the lines as they were written again (f97debc2f)

**CHANGE FIVE THINGS, then they may stand.** Again before any run, and nothing was run for this either. Another reading
is not needed: with the words below pasted, the lines stand.

## A slip of mine: pile two

I set its order, and in that order the plant cannot fail. The layer before the curve is step 4 and Relief is step 5. When
the layer is laid, Relief is still off, so R4 differs from R3 only in the layer's own place. A pane cut by the mask is
right there.

> **Pile two** is: a heal; a layer after the curve; exposure -0.3; **Relief 0.8; a layer before the curve** that lies half
> over the first one and over the animal's edge; a layer after the curve, made with a function from the picture as
> it stands, half over the one before. Before the page is made, the test counts from R4 and R5 how many pixels *outside*
> the layer's box changed. That number is above 0 and is written down.

## The five departures

| | Ruling |
| --- | --- |
| 1. A person's step has its own sheet | **CHANGE**, see below. As it stands, a build that reads nothing can pass |
| 2. A pane alone, by main's own drawer | **STANDS.** It is better than my words. The marks must be main's too, out of main's `_lay`, and not the new code's |
| 3. `S.steps()` | **STANDS, with one line more**, see below. I was wrong: on main the stack has `.history()` and no `.steps()` (VERIFIED) |
| 4. Flat is always the export | **STANDS.** The design's own sketch hid that second face when it was pressed flat. Add: "`c` says so when it is flat and `show=` is `did` or `mask`, and a layered file of it holds the pictures" |
| 5. Five lines, one sheet | **STANDS**, for one undo *by its name* takes all five (VERIFIED). By a number it takes that one line only. Add to B: "the reference for a sheet of several lines is `undo(S, step='legs')`; with one of the five taken back by its number before, the sheet holds the other four". Add to L: "a step of the person's between two lines of `legs`: equal, or refused by name" |

**On 1.** The ruling is the root's; this is only whether its line holds it. It has two holes.

- *Made-up pixels are not seen.* The exposure by the person and the vibrance by the other agent lie over the contrast and
  cover nearly all of it. Its pane may hold anything, and A still gives 0 off. "Left out by hand" changes next to
  nothing then.
- *The way out is open to all.* "Where the history cannot give that picture, the step lies in the next sheet above" lets a
  build say so of every step.

> In every pile each pane is held by itself: it covers exactly the pixels in which Rk differs from Rk-1, and there it
> has the codes of Rk. R0 to Rn come from copies on which the steps were really done and which *stopped* there, the
> person's steps signed as a person by the test; never from a history that was cut. In pile three all five steps
> have a sheet of their own: the number 5, and whose each one is, stand in `pages.py`. Planted: the pane of the contrast
> with the colours of the step after it; all steps of the person in one sheet; "cannot be had" said of the contrast.
> The way out is taken in one named case only, which the lane writes down with its reason, or it goes.

And reading "the history up to a line" has a trap that pile three does not show: a step that was taken back *later* is still on
at that line. The second copy also gives a cut history its lines back.

> Pile four: exposure by the agent; a layer by the agent; contrast by the person; then the agent takes the layer back. Two
> sheets above the lowest, equal, and the contrast's pane has the codes of a copy on which that layer was never laid.

**On 3.** Nothing is dropped or renamed. The design's `S.steps()` is built under its own name, on the stack, where it was
missing. But two things now have one name and give different things, and no line holds the new one.

> `S.steps()` of pile one gives the steps that `history.Kept.steps` gives, in that order, each with the same `.n`, `.name`,
> `.by`, `.says` and `.why`, and besides `.before`, `.after` and `.mask`: Rk-1, Rk and where they differ. Printed, it
> reads as a list of steps, so that somebody who takes over a photograph can use it without a page.

The page of the call must say: what it gives; that it is there on a photograph from `stack(...)`; that asking may write down
as a line what another program changed; how many develops it costs, and when (on asking, or only when a page is drawn).
`compose`'s own page loses its "Not yet: steps".

## Are the 17 taken?

Yes, all. 7, 8 and 11 are taken as the departures above say. One thing is still open in 2: `pages.py` is named as the place
where everything is fixed, and it is not in the commit.

> `pages.py`, with the piles' places, the names, the numbers counted from the references and the sums of line H, is
> committed before the first page is made, and the record names that commit.

## M and N: can they fail?

**M can, but only in the easy case.** `stack('made')` has no steps, so no line says what lies *above* a switch of the merge
when that switch goes off. There a build that keeps the old panes passes. **CHANGE:**

> M also on a photograph with those two renders and pile one over them. With the sheet of `layer-on` off, the page equals
> the export of the same settings with `layer-off` as the master. The number of pixels in which the two renders differ is
> counted first and is above 0. Each sheet says with which switches its render was made, from the render's own record; the
> third render, `nobody-knows`, says that nobody knows. Must fail: the panes above kept as they were.

**N can fail,** by its first sentence. It does not say what happens with two steps off of which one is refused, and the design
says "one step in its history", where this makes one line for each. **CHANGE:**

> All or none. Two steps off, and a hold in the way of the second: neither is taken back, and the settings and what stands are as
> before. If a line had to be written on the way, the call names it. If somebody has changed the photograph since the page
> was read, it is refused and says to look again. The call prints the number of every line that it wrote, and how to bring
> all of them back. The record names the difference from the design. Planted: a build that takes back the first and
> then stops.

# Third look: which file is the export

**CHANGE, in how it is asked; the idea STANDS.** The case is right, and my own word was the cause: I wrote `develop(S, out=)`
as the reference. Read at main 2e07d6ec9, nothing run.

**Is `offered(S)[0]` the photograph as it stands?** Yes, by the history's own rules, as an agent may show it (VERIFIED in
`history.rs`). It lays every step that is on, whoever made it. A step that anybody took back is not in it, nor one that a
hold set aside. A step that waits has nothing to act on and changes nothing. What another program wrote into the
settings is taken in first, as a line. A damaged history is refused, which is what line L wants. It differs from
"what stands" in one thing only: steps beyond a limit of the person are left out.

**But `develop(S, offered(S)[0], out=)` is not that picture.** Settings given as a dict are laid *over* the settings file
(`_mixed`). The history leaves out of its answer what is empty: heals, local treatments, a ground key, Relief at 0.
So a heal that the file has and that was taken back since comes back into the reference. A crop or a plate in the answer
is refused by name. Settings given as a *file* are taken whole.

> **The export** is `develop(S, file, out='x.tiff')`, without a frame and at full size, read with tifffile. `file` holds
> `offered(S)[0]` as JSON and lies alone in a folder of the test's. Main's tree makes both, in a process and a
> BENCH_STORE of their own, on a copy of the photograph: to ask `offered` begins a history where there is none. For
> the rows of line L without a history the export is `develop(S, out=)`. It holds so for A, B, L, M and N; R0 to Rn are made in
> the same way, each on its own copy.
>
> The settings are held once for each pile against those that `pages.py` has typed by hand: each slider, the heal, Relief,
> and which layers in which order. So the history's answer is not only believed.
>
> Planted, each must fail: the export by the settings file alone (on pile one, the exposure); the dict in place of the
> file, on a copy whose settings file has a heal that was taken back since; a step left on that somebody took back.
>
> A step beyond a limit of its person is not in the export, has no sheet, and is named with the line of the limit. One row
> in L: a layer beyond a limit. The settings file names that layer all the same, so here the two answers differ.
>
> **N**: "the export made anew after the call is what the page showed, 0 codes off; made before the call it is not."

## Is it a fault of main? Yes

It was seen twice and mended by half. `p2a/README.md` lists it as owed when the parts were joined: "`offer` and the export then
take `offered(S)`". The export never did. The third review of `p2b` measured it for layers ("After `layer(S, ...)`,
`develop(S)` reads the settings file ... with no note beside it and no word"), and the mend, N2, writes *layers* into that
file and nothing else. Only `compose` asks the history (`laid.now`). My six rounds missed it: I held exports against the
window and against main, and find in my records no `develop(S)` after a `record` with no window open.

It reaches further than the export (VERIFIED by reading):

- `offer(S, ...)` shows its person `develop(S)`, so they may choose from a picture without the steps.
- The page of `layer` tells an agent to work on `develop(S).whole()`. After a slider step that is another light than the
  one the layer will lie on.
- `marks_of(S)` names the marks of steps that are not in the exported pixels.
- The other way round too: a layer beyond a person's limit is in the file, so `develop(S)` exports it, while the page of
  `keep` says that what an agent exports has it off.

**The smallest honest mend.** With the switch on and a history there, `develop(S)`, and the settings that a dict is laid over,
begin from the history's answer, whole, through the one door that `compose` has. `.said` begins with "by its history", and
names the steps that the settings file has not. The file alone stays to be had: `develop(S, S.settings_file)`. With the
switch off, or where the history cannot be read or its program is not there, the picture is the file's as today, and the first
line says which steps are not in it. A warning alone is not enough with the switch on: `layer` and `offer` would still
work on the wrong picture.

**Where it belongs.** In a seventh round of the history lane, and it bars the switch: with the history on, the window and the
bench would show two pictures of one photograph. It does not bar P6, for the reference above goes round it. Its lines
at least: after `record` the export equals the one above; a heal taken back is gone; a layer beyond a limit is
off; `offer` and `layer` see the same picture; with the switch off every file is main's to the byte. Until then each lane
is told: after `record(S, {...})`, export by the file of `offered(S)[0]`. And whoever has exported after a `record`
looks at that file again.

# Fourth look: line H's twin, and the finding of line G (at 8dc5f25b4; read, nothing run; the numbers are the author's)

1. **The plate stays NOT MET, with 0.000599 and with 0.0024 for the plate laid flat. `full()` may be counted beside it, never in its place:** H names no page, the first page looked at was the plate, and `full()` was chosen after. Paste: `H's twin, as written: NOT MET on the plate (Pdfium 0.000599, bound .0005). On full(), CHOSEN AFTER that number was seen: Pdfium under .0005, Edge under .0015, 2 degrees off fails both. No bound was moved.`
2. **Not "no more than flat, plus a margin":** flat is off four times as much as turned, so a drawing four times worse would pass, and the two shares are of pages of two sizes. Fixed now, before its first count, a line of its own beside H: `H2. On full() AND on the plate, at (52, 8), (-30, 20) and (0, 35), by Pdfium and by Edge: the file against our picture at a turn 2 degrees off, to either side, is off by at least twice what it is against our picture at its own turn (twice is what lies between bound and control in test-bench-compose.py). All 24 pairs of numbers are written down; (52, 8) is marked as seen before. Must fail: a file written at 2 degrees off and called the right one.` Where the control does not fail on the plate, the plate shows nothing of the turn, and the record says so.
3. **The flat plate is a finding of its own, and not this lane's:** its .pdf has main's bytes (line D), and it is the page that people send. That only the edges of letters are off is ARGUED until somebody has looked at the places. Paste for the open list of `compose`: `the flat .pdf of the plate is off from its .png in 0.0024 of the dots in Pdfium, five times the bound that full() keeps: look where, and by which face and size of type.`
4. **The 11 codes need no new line, for G asks for the same dots and found them; G needs the old fault as a plant, or a later hand brings it back with a tolerance.** Paste: `G, must fail: the sheet's marks moved to their place and drawn there (apart.moved, as before 8dc5f25b4). The comparison is of whole codes, 0 off, no tolerance, at 300 dpi and at one other resolution, on the plate and on full().` The drawer has changed since A, B and L were counted, so they and D are counted again, and the last part of test_straight is NOT RUN until it has been.

# Fifth look: line K, before any reader is started (at 65b4928f6; the two folders and the notes to them were read, nothing run)

1. **The way: a third, out of both.** The reader gets the file, and its tool is the library in place of an editor, as in (1). Names stay out of sight by construction, as in (2): with the library goes a short script, by neither the lane nor the reader, that the reader runs on its own file. It writes each layer by its number, on the whole page and at its place, over two plain colours that no ink of the page has, and prints numbers and sizes only. The reader may read the script. (2) alone is not K: the pictures would be somebody else's, and nobody would have opened the file.
2. **One reader for each file, both in this same way.** Each gets a fresh folder with nothing beside it: `for-the-root`, with the key's notes and the two changed names, lies next to `for-a-reader` today, one `ls ..` away. No repository, no bench. The file's SHA-256 is written down before and after.
3. **The page of help gives an answer away:** its example names `beetle` and `mirror`, and says of `mirror` where it lies and that its source is `seen`. So the page comes after part 1 is written and handed in, by a second message, together with part 2. Take "and one page of help" out of the first lines of the questions.
4. **The key must settle three things before it is closed:** the bar and the list of sources bear words too, and the note speaks only of the title and of layers without words; the words of the list are cut by the page's edge, and are right as they stand there; the bar's small line and the list lie over each other on the flat page, so the key takes them from the code. Then the key is closed, its SHA-256 written down, and no word of it changes after the first answer.
5. **The planted file** asks for more than "those two and no other": all of part 1 right there too, and of the two, which name belongs to which layer. Both layers show their own word, so it is an easy plant. Say so: it shows that a reader compares, not that a name without its word on the layer would be found.
6. **How it is told:** `K: MET with an independent reader of the format (psd-tools 1.29.0), by an agent. That an image editor opens the file and shows the same: UNTRIED.` The two sentences are never parted, and K is never "met" alone. Where a word comes from stands only in the bench's own table inside the file, which an editor does not show as such: say that too.
7. A wrong answer is NOT MET and stays written down. No second reader is sent for the same file until the cause is named, and then with a new count beside the first. A name seen before its time makes part 1 of that layer not counted, and K not met by that reader.
