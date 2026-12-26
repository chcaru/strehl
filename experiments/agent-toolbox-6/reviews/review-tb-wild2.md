# Review of tb-wild2: fifteen studies and the bundle

Branch `impl/tb-wild2` at `5f6d8aa88`. Read and run on 2026-12-26 by an agent that built none of it.
Labels: MEASURED, VERIFIED (by reading), DERIVED, ARGUED, UNVERIFIED. No program of the engine was
started. No graphics card was used for a study. No network was used.

## Verdict

- **As an experiment record: may merge after one change.** `experiments/agent-toolbox-6/README.md`
  names a folder of this PC on lines 17 and 41. The repository is public. Take both out.
- **Into `studies/`: not as it stands.** None of the twelve passes the check. The programs run; what is
  missing is the form, and how they read a master. Section 6 has the list.
- **Before the owner shows the bundle:** four printed lines leave out something invented, and the
  contact sheet promises "for any beetle", which is not true. Section 1.

## 1. Are the words true?

VERIFIED by reading, unless another label stands there.

**What each piece is**

| Study | Honest name of the computed part | Assumed, or chosen by eye |
| --- | --- | --- |
| coast | a true formula (a polynomial Julia set of the outline) | the last beetle is unbent |
| eyes-again | a real effect: facets that look at you are dark | the angle between facets, and the direction |
| cenotaph | true shadows and light in a made hall | the height of the vault, and the seam opened |
| country | a true conformal map | the place where one stands |
| crumb | a true Fourier plate of a flat picture | brightness; the photograph fades in when large |
| brushes | the real planes are shown; the stroke sums them | the stroke is no camera's |
| falls-through | a true sum of rays, through an invented lens | the relief, from brightness; how much it bends |
| unstirred | an exact formula for slow flow, and it does turn back | a ring turns, not a finger tip |
| two-hands | invented motion between a photograph and its mirror | all of the motion |
| road | the right rule for road and wheel | the pace; both beetles drawn equally long |
| only-moving | invented walk | the walk; the light and place of each spark |
| saint-elmo | a true field of a flat shape, checked | flat and endless; the hues lean to bright skin |

"Physics" holds for crumb, unstirred, road and saint-elmo, with the limits above. In falls-through the
physics is right and the lens is only a look.

**Where the viewer is not told, in the piece itself**

1. The hall prints "hall and light computed". That the height is assumed stands in the caption only.
2. The light on the table prints "light computed". The assumed relief stands in the caption only.
   MEASURED: I ran the second beetle without its depth map. The program's own control passed in the same
   way (0.36 %, energy 1.000), and the light of the body had quite another form than in the bundle. So
   the form of that light comes from the assumption, not from the photograph.
   Evidence: `frames/compare.jpg`.
3. The claws print "field computed". "Flat shape" stands in the caption only.
4. The road says nowhere, in piece or caption, that both beetles are drawn at one length.
   Its printed line does not say that the motion is computed.
5. "Sparks captured" (only-moving): the colours are captured. Brightness and place are thrown at random.
6. The eyes page names only the spot. The lines between the facets are computed too, as its README says.

**Words that are wrong or say too much**

7. The contact sheet prints "FOR ANY BEETLE" on nine of twelve. The squad's own README says otherwise.
   MEASURED: saint-elmo refuses the black jewel beetle, because the frame cuts it. True words would be
   "for a beetle that is whole in the frame, on black".
8. "Touching claws". They overlap in the photograph (`frames/claws.png`). The depth map is not sure
   there. That they touch in space is UNVERIFIED. The empty ring follows from the flat outline.
9. `collection.md` line 46, "square from above", stands under what was shown to be needed. It is a guess:
   `two-hands/README.md` lines 55 and 56 say that side views were not tried.

**The printed line can hardly be read.** MEASURED. In the films it is about 6 px high on a screen 390
wide, and 4 px in the coast. Its contrast is about 4 to 1, and 3.4 in the coast. On three pages it is
8.5 px at a contrast of 4.1 (crumb, only-moving) or 2.9 (unstirred). In the hall it crosses the lit floor
and is partly lost.

## 2. Does it carry over?

VERIFIED: no program names an animal, asks which animal it has, or holds a place fitted to one.
Eyes-again and running-gold need places given by hand, and say so. "Eleven of twelve" is fair for the
two or three subjects that were tried. It does not support "any beetle".

MEASURED, on the processor only, from an exported copy:

| Study | Second input | What came |
| --- | --- | --- |
| crumb | green scarab | the same bytes as the bundle's page; 43 s, 0.51 GB |
| crumb | black jewel beetle, quarter size | ran; the cut animal was not refused |
| coast | green scarab | the same picture; 1.28 GB |
| coast | black jewel beetle | ran; notes that the frame cuts it, and does not refuse |
| two-hands | green scarab | the same picture, framed a little otherwise; 1.08 GB |
| road | green scarab | edge and road both 1928.46, hub steady |
| road | black jewel beetle | ran; the cut animal was not refused |
| falls-through | green scarab, no depth | ran; another light (see 1.2) |
| saint-elmo | rainbow beetle, quarter size | its check came out the same; the close frame did not |
| saint-elmo | black jewel beetle | refused, rightly |
| only-moving | rainbow beetle, quarter size | page made; 10 s, 0.17 GB |
| unstirred | sunset moth | refused, rightly: no true black ground |

**One fixed frame.** `saint-elmo/make.py` line 36 fixes the close frame at 3,375 x 6,000 pixels of the
file. On a file 2,100 px high it holds the whole small animal and no claw. The card does not say so.

**What a capture must record, and `collection.md` does not say:**

- hall and claws: a finished picture about 6,000 px wide or more (`cenotaph/README.md` line 57);
- eyes: facets of four pixels or more, and depth;
- one stroke: about twenty planes before and behind the skin (`brushes/README.md` line 48).

## 3. Privacy and licences

- FAIL, MEASURED: `README.md` lines 17 and 41 of the branch, as above.
- PASS, MEASURED: no other path, user name, capture folder, Latin name, seller or address in the branch,
  the pages, the captions or the notes. No EXIF or XMP in pictures, inline pictures or films. What stays
  is the encoder's name in the films, and the same as a comment in two previews.
- No font file is embedded. Letters in the films and stills are drawn with fonts of this PC. Pages name
  system fonts. On another PC the letters will look different. That is no licence matter.
- VERIFIED: no sign of borrowed code or shaders; no address, no notice of another author. I did not
  search the network for a likeness. Libraries: numpy, scipy, OpenCV, Pillow, tifffile; numba and torch
  as options. The film of the crumb needs playwright and Edge. ffmpeg with x264 runs as a program of its
  own and is not shipped. That is allowed here.

## 4. Pages

MEASURED in headless Edge with drawing in software, offline, at 390 x 844 and 1280 x 800.
Nothing here speaks for a real telephone.

- All five kinds are lit at rest within two seconds. The hint line stands and fits.
- Without WebGL 2 and with scripts off, each shows a sentence that can be read.
- No page asks for anything but its own file.
- Unstirred, turned one and a half times and back: the mean change is 0.04 of 255, the largest 2.
- Only-moving: a still frame shows no animal. The difference of two frames shows it. Touched, not one
  pixel changes. Both animals pass.
- Crumb breaks and each piece shows the animal. The eye's spot follows the pointer.
- **Memory of textures: the crumb holds 195 MB at the size of a telephone,** 107 MB on a desk.
  Its card and README do not say so. One stroke 122 MB (its card says about 105), unstirred 51 to 56,
  eyes 31, only-moving 8. DERIVED from the sizes of the textures, without smaller copies.
- Four pages load themselves again when the graphics card drops them: `brushes/page.html:147`,
  `eyes-again:144`, `only-moving:125`, `unstirred:196`. On a telephone short of memory that may go round
  without end (ARGUED). The crumb, the heaviest, does nothing in that case and would stay dark (ARGUED).

## 5. Films

MEASURED. All nine: H.264 High, yuv420p, the header first, no sound, each frame decoded without a fault.

| Film | Size | Rate | Length | MB |
| --- | --- | --- | --- | --- |
| 01 coast, and second | 1080 x 1350 | 30 | 35.0 s | 5.78 and 2.35 |
| 03 hall | 1080 x 1350 | 24 | 20.0 s | 5.68 |
| 04 country | 1080 x 1920 | 30 | 34.8 s | 5.75 |
| 07 light, and second | 1080 x 1350 | 30 | 15.0 s | 5.90 and 1.36 |
| 09 never lived, and second | 1080 x 1350 | 30 | 16.1 s | 5.49 and 1.42 |
| 10 road | 1080 x 1350 | 60 | 17.1 s | 5.94 |

No tearing, no cut text, no seam that I could see. Loops close. The ground is 0 at the median.

- **The "second" films of coast and of never-lived were packed too small.** Fine detail jumps in one
  frame. Never-lived, at rest at the even moment, 8.3 s: up 24 %. At its loop: up 34 %. Coast at 8.3 s:
  up 46 %. The main never-lived film shows 3 % in that place. The author's own files were 5.5 and 5.8 MB.
- `01-the-coast-second-still.jpg` was taken from the small film. It is soft, and has faint blue blocks
  in the ground at levels 1 to 4.
- The hall, on its way through the roof (frames 110 to 113 and 406 to 409), shows square blocks.
  One frame (112) is wholly black. At frame 40 cut legs end in straight edges.
- The hall and the close lines of saint-elmo are not on a black ground. That is meant.

## 6. What `studies/` asks

MEASURED: I ran `scripts/studies.py --check` on copies of the twelve. None passes. Then I shortened the
`unsure` lines in a copy and ran it again, to see what stood behind them.

**For all twelve**

1. Rows `[[ran]]` were typed. Each needs a run through the bench and then `--ran`, which writes the
   memory too. Then a person's word, `--own`, for the text as it stands.
2. The previews. The twelve hold 2.15 MB, those on main hold 2.75 MB, and 3.0 MB is the most for all.
   Either each new one comes down to about 20 KB, or the limit is raised.
3. How a master is read. All twelve take the file as a finished picture. A merge's own master is linear
   and lies turned; it would come out dark, and on its side, for `--turn` is 0 here and 1 in the kit
   (DERIVED). `kit.picture` does this rightly. The card's word `master` promises both.
4. The label of the rainbow beetle must be the one that main's cards use, or its rows count as another
   animal.
5. Each program has its own reader, curves, outline and film writer. The kit has `picture`, `animal`,
   `words`, `film`, `new` and `done`. The check does not force this; upkeep does (ARGUED).

A page or a helper beside `make.py` is no fault. The runner copies every file of the folder that is not
the README or the preview.

**Three in full**

- **coast:** points 1 to 4, and `cost.faster = "numba"`. Nothing else was found. Move it first.
- **crumb:** points 1 to 4. `film.py` needs playwright: name it in `cost.faster`, or leave the film out.
  `page.html` is refused for a private path that is none: the check trips over `/n/st);`. A space there
  cures it. State the 195 MB.
- **brushes:** points 1 to 4. `unsure` has 192 signs and 160 is the most. The word `planes` means a kept
  window's folder on main, and this program takes one npy file: it must learn to open the folder.

**Seen on the way for the rest**

- `unsure` too long: also eyes-again, cenotaph (432 signs), country, unstirred. `shows` too long:
  cenotaph. A `why` too long: eyes-again.
- cenotaph: README of 62 lines, 60 is the most. It builds its arguments in a loop, and the check looks
  for `--master` as written text (DERIVED).
- falls-through: numba is not named; the preview carries a comment. unstirred: torch is not named, and
  `page.html` trips the same false alarm.
- road: `--other-outline` is not in `words.toml`. saint-elmo: the fixed frame of section 2.

## 7. The written ideas

I read all seventy. By my own judgement (ARGUED), the ten strongest that are not built, for a collection
of rare beetles: The ring it would keep. Turned on its seam. Out of one moon. The beetle's glassware.
It opens. Every hair of the one is the other. The one that is missing. Its star. One line. The lock that
only it can open.

**Near to each other, or to what is there:** Every hair, and coast. The far shore, What it did not
repeat, and Between its two hands. Lanterns, First rain and Out of one moon, and portrait-of-the-lens.
The beetle's glassware, and light-cut-open. Orion and The same sky, and star-chart. At full stretch, and
taken-apart. The flash, and slices-by-height. It leaves, It waves back, and only-moving.
You are the stacker, and two-eyes.

**They promise more than a capture gives:** The other side of the same place (no underside). The flash
(no true scale, and poor depth on legs). The one stone (height and underside assumed). What it did not
repeat (the lamp is on one side). Night dew, and Felt through the mouse (depth in pits cannot be
trusted). Please do not touch, and Crossed frost (one animal has a crossed capture). The same sky (needs
a free picture of the sky). What is left (the order of loss has no source).

## Not checked

- cenotaph, country, brushes and eyes-again were read, not run. Unstirred was run only to its refusal.
  Nothing was run on a graphics card.
- No real telephone. No touch with two fingers. No screen with more than one pixel to a point.
- Touch was tried on crumb, eyes, unstirred and only-moving; not on one stroke.
- How fast the pages run. Whether the code is like any on the network.
- The three extras were scanned for private things and read in part. They were not run.
- The previews were not all looked at for printed words. The kit in the check was main's of today.

Nothing was refused by a safety check. Nothing outside the scratch folder was changed.

# Second look: `impl/tb-wild2` at `a1a91e6c8`

2026-12-26, about 06:45, by the same reader. The branch was exported again and the bundle read as it lay
at 06:33. No graphics card was used; pages were drawn in software, in headless Edge.

## Verdict

**May merge as an experiment record.** Nothing in the bundle was found false. Two numbers in the
READMEs should be corrected or explained; neither holds up the merge. For `studies/` part one stands.

## The ten points

1. **Paths: gone.** MEASURED by a search of all text of the branch, all pages, captions and notes, and
   the bytes of each file for the known names. Pictures hold no EXIF or XMP. One preview outside the
   twelve (nine-places) still carries the encoder's name.
2. **"For any beetle" is gone.** Each study has its own line, and each line fits its program (VERIFIED).
   MEASURED on the black jewel beetle, which the frame cuts: coast, crumb, road and light each print one
   true sentence and go on; the claws refuse. The hall stops under 200 pits (VERIFIED).
3. **Said inside the piece: yes, all four.** Read in the frames and on the pages.
4. **The invented lens: the sentence is true.** I repeated the test with my own script (`lens.py`) on
   quarter-size files, at two stands of the lamp. Share of the light that lands elsewhere:

   | Left out | Rainbow beetle | Green scarab | README |
   | --- | --- | --- | --- |
   | the depth map | 30 to 31 % | 33 to 34 % | 30 and 30 % |
   | the relief from brightness | 17 to 18 % | 16 to 17 % | 10 and 9 % |
   | nothing, but other rays (control) | 1.4 to 1.8 % | 1.4 to 1.7 % | none |

   After a blur of 3 px the relief moves 5 to 7 %. So "about 10 %" depends on how finely one looks.
   No program of the branch prints either number, and the README does not say how they were found.
5. **The line can be read.** MEASURED at a width of 390: films, letters of 12.3 px (road 11.6), capitals
   of 7.9 px (road 7.2), contrast 9 to 1 where measured. Pages: 12 px, grey 160, contrast about 8 to 1.
   Nothing is cut off. Seven films and five pages were looked at.
6. **Second films: mended.** By my first measure the jumps are now these:

   | Film | Largest jump | Was |
   | --- | --- | --- |
   | never-lived, second | 7.0 % at 8.3 s, 9.0 % at 15.4 s | 24 % and 34 % |
   | never-lived | 6.6 % at 8.3 s, 7.0 % at 15.4 s | 3 % at 8.3 s |
   | coast, second | 7.4 % against its neighbours, at 11.6 s | 46 % |
   | coast | 6.7 % against its neighbours, at 19.6 s | not measured |

   `two-hands/README.md` says "at most 3.1 %". A gentler measure (the slope from pixel to pixel) gives 1
   to 3.3 %, and at half size the change is 2.6 % at most. So the number needs the name of its measure.
   Whole pictures in the stream still show in **the road**: every 250 frames fine detail rises by 8 to
   17 % for one frame. It rolls at 60 pictures a second, so this can hardly be seen (ARGUED).
7. **The hall: a fade, not a fault.** No blocks are left in frames 106 to 111 and 407 to 410. The light
   sinks over about half a second, and most of it goes in the last three frames (5.0, 3.2, 0.2). Black
   are 113 and 114, and 405 and 406. It comes back over about ten frames. On the way out it is the same
   backwards. It passes as a blink of 0.1 s.
8. **Pages.** MEASURED: the crumb holds 111 MB at rest and **161 MB at its most**, when a finger is held
   for six seconds (165 for the scarab). That is not "at most 136". Its sentence says "about 150", which
   is near enough. All five load again once when the card is lost; the second time a readable sentence
   stands on black, and no page loads a third time. The sentence says that memory ran out; a card can be
   lost for other reasons (ARGUED). Without WebGL 2 and without scripts all five still explain themselves.
9. **The claws follow the animal.** MEASURED on quarter-size files: the scarab's frame is the bundle's
   frame again, and the rainbow beetle's shows two feet and a flank, not the whole animal.
10. **`collection`: corrected.** The needs that were missing are there, and "square from above" is a
    guess now. The page and the text say the same words, and the bundle's text is the branch's.

Also seen: the road's own check came out the same as its README (1743.50 and 1743.50, control 34.8 and
5.6 %). `road/make.py` line 699 fails when `--look` is given fewer than four moments. That is old and
touches nobody but its maker.

## To move `coast` first

Replace its reader by `kit.picture`, so that a merge's own master comes out bright and upright, and add
`cost.faster = "numba"` to the card. Then run it through the bench on both beetles, write the rows with
`--ran`, make the preview small enough for the common limit, and have a person sign it with `--own`.

## Not checked in the second look

The new films were not watched running. cenotaph, country, brushes and eyes-again were again not run.
Both finds of part one about a real telephone and a real graphics card stand open.
