**NOT AS IT STANDS.** The picture is earned, and nothing private is in it. But the call says that it
"stops where it does not fit", and it is silent at two faults that matter: a part of the animal that
is missing, and a fill that copies something new. Both checks are cheap and were tried here (M1, M2).
One word can also wave everything through (M3). One short round, then it may merge.

# Review of `remake`, the finish of the green scarab

Subject: `impl/tb-finish` at adfa699bf. Reviewer's branch `impl/tb-review-finish`, same commit, not
changed. Labels: MEASURED by runs of this review, VERIFIED by reading, ARGUED, UNVERIFIED. Places are
x, y of the upright merge. Codes are of 255. No render, no build, no graphics card.

**(i)** At 4595,977 the file of `remake` on the newer merge is the one to show, for it has what the
owner chose; but neither it nor the chosen picture is true there, since all three files draw a copy of
one real red spot, and the second read's file only draws it in another place.

**(ii)** The second picture is worth its cost after this mend, but as one round and not two: it is the
only proof of four of the five faults and of a call that is not the scarab's; it does not help an
animal that has no program yet, and that is the larger gain.

## What has to be mended first

**M1. A part of the animal can be missing, and nothing is asked.** The outline is checked one way
only: light beyond the chosen one. I took the end of the left front claw off a copy of the chosen
merge, at 2366,638. The outline lost it, 23,178 lit px of the finished picture are black, and of the
claw not a word was said (MEASURED). On the author's drawn animal the whole head can go, and the file
is made. The same check the other way works: pieces of 60 px or more that the chosen picture shows and
this one does not. It names the claw, and a removed hair, and on the newer merge it names **nothing**
(MEASURED from the finished files, with the 2 px that the other way allows). So it does not cry wolf
there. My first newcomer found the same gap by itself: it read the code, and named three places where
the newer merge's outline is a little narrower, 77, 44 and 37 px, which nobody had asked about.

**M2. A fill's source is checked by its distance, not by what lies there.** I put a red bar into the
source of crumb 8 (1158,5968). The fill copied it into the skin, up to 55 codes more red, and nothing
was asked (MEASURED). The red spot at 4595,977 was drawn in this way. The finish keeps the light round each
fill, but not the light of each source. If it kept that as well, the check that is there already would
do. Its likeness, chosen merge against the newer one: 1.000 at all ten sources. At the planted bar:
0.839 (MEASURED).

**M3. One word waves everything through.** `let={'outline 3168,4752,9999': 'ok', 'crumb
3168,4752,9999': 'ok'}`, given at the first call, made the file on the newer merge: no question, no
sheet, all 30 pieces of the outline let and the hold switched off for the whole picture. The record
says "1 places free of it" and names none of the 30 (MEASURED). `take={'outline': 'ok'}` also works at
the first call, but its record does list the 30. Wanted: a limit on the half side (60 to 100 px), and
the record names each piece that a square answered.

**M4. A row can change the light and say that it does not.** `changes = "nothing"` is believed. In the
drawn finish I let three rows misbehave: the row that finds crumbs and the row of the outline painted
a red square into `up.npy`, and the row of the hairs cut a hole in the animal. All three files were
made, and no mark tells of it (MEASURED). The loud line "the programs are not those" came, but it is
gone after `--keep`. Wanted: after each row the files that it does not name in `gives` are the same as
before, and a row that changes nothing gives no file that another row gave.

**M5. Two words about a source do another thing than they say.** `take={'source ...'}`, and `let=`
with a square whose middle lies more than 12 px off, are both accepted; the crumb then stays white
(MEASURED on the drawn animal). `take` should be refused there, as it is for a place.

**M6. The question about a moved thing has the wrong sign.** I moved the ground 2 px to the right, and
it said "moved by -2,0 px". The newcomer saw the same: 5 px to the right, "moved by -5,0".

M1, M2 and M3 are the condition. M4 to M6 are small and belong in the same round.

## The ten points

**1. Earned or carried?** Earned. My own run, from the merge and the folder alone, in an empty store:
0 px differ, TIFF and JPG (MEASURED, compared with a program of my own). A merge changed in three
places:

| Changed in the merge | In the file |
| --- | --- |
| a patch of skin 40 px wide at 3000,4500, by 1.3 | up to 21.8 codes there |
| three px deep at the edge, 4926,4300 | up to 11.5 codes there |
| light inside the fill at 1911,2030, by 0.8 | at most 0.2 codes: the fill covers it, as it should |

Round each of them the wide level moves by less than one code, up to about 400 px away. Nothing else
moved by more than 0.05 of a code.

Each kept thing taken away, on the chosen merge:

| Taken away or changed | What happens |
| --- | --- |
| the outline | stops, at the eighth row, with a traceback of Python and no plain word |
| the light round the fills | the same, at the seventh row |
| the list of things | refused at once, plainly |
| the crumbs out of the list | asks about all ten |
| the claw out of the kept outline | asks at 2370,652, 16,352 px |
| the preview | nothing: the file comes out, the same pixels |

No kept file carries light into the picture. The kept outline can only take away, and it took 0 px
here. The kept distances choose where a fill looks. `chosen/` is not in the fingerprint of the finish,
so a kept file that was changed is not said aloud.

**2. The checks.** On one copy of the chosen merge with seven plants:

| Plant | Asked? |
| --- | --- |
| the ground of crumb 4 moved by 2 px | yes: "moved by -2,0 px, likeness 0.825" |
| hair 4 wiped out | yes |
| crumb 6 grown by a pale disc | yes: "not found on this merge" |
| soft light at the outline, 4946,4300 | yes, 3,526 px |
| a spot at the outline, 5225,4700 | yes, 435 px |
| a red bar in the source of crumb 8 | **no** (M2) |
| the end of a claw gone | **no** (M1) |

- A source moved by 3 px in the list stops, but with a wrong reason: "that place is not clean". A
  program that shifts a source by 3 px and reports the old distance is not caught by the check of
  sources; the file is then "not the pixels of the chosen picture", and the loud line comes.
- Three pale discs of 9 px on skin that is not plain were not taken for crumbs by the finder. So "a
  crumb that is the animal's own" was tested only by 1667,4568, where it asks. UNVERIFIED beyond that.
- **The 31 places.** They are real: at 23 of the 30 pieces of the outline the two answers differ by
  more than 8 codes in the finished file, and at 10 by more than 20 (MEASURED). But by my eye, at the
  size of the sheet, only about four show a difference at all: 4681,5091, 4472,6888, 2858,8840 and
  4119,7920. The text gives the change of *opacity*, "up to 100 % more opaque", which is loud for
  black on black. The sheet is good. Wanted: order and number by the codes that change in the finished
  file. Both versions are there when the question is made. That is no new rule and is fitted to no
  animal.
- 31 is too many to answer one by one, and both readers so far used the one word for the rest. That is
  fair while the record lists the places. It does for `take`.

**3. The red spot.** Sheet: `sheet-4595-977.png`, A the chosen file, B the second read's, C `remake`'s
on the newer merge, 240 px of the file, three times as large. Neither merge has a red spot beside the
crumb, and what lies under it no shot shows. There is one real spot near by, at 4648,1029. In A and C
the same spot stands at 4600,969, and in B at 4612,980. Its likeness with the real one is 0.95, 0.91
and 0.95, and the way between them is 48,60, 36,48 and 48,60 px, which is the distance of the fill's
source each time (MEASURED). Turned patches of the same pictures reach 0.85 at the most. So it is a
copy in all three. B is not "wrong where A is right": in B part of the copy lies on skin that both
merges show clean. The record of the author says "a red spot of the skin lies about 17 px from where
the chosen picture has it". That sentence should be put right: it is not a spot of the skin there. The
copy is faint, and the owner chose the picture with it. `remake` has no word that names another
source; a source without a spot would cure it. Nothing else differs between B and C: 9,867 px of the
TIFF and 4,847 of the JPG, all in this one fill (MEASURED).

**4. Debts.** The record names 10 crumbs, 4 hairs, 1 stain, the px and the share of the fills, the
marks and each debt of the merge, the words with their reasons, the frame, the versions. Refused: a
merge with no record and no note, a record of another file, a row whose mark is gone, a file that no
row names. The two notes by hand equal what `--note` makes now, and their switches equal the `set` of
the `run.json` (MEASURED, both). For light without a mark see M4.

**5. Memory.** The hairs took 2.47 GB in each of my runs, so the number is steady, and the guard did
not bite. A picture two per cent larger would be refused. On a day with less room a row waits until
10.5 GB are free, up to half an hour, and then says that nothing was made. That looks at free memory
only. When Windows has promised its memory away, the row fails and the words blame the row: "asked for
more than the 2.5 GB" (ARGUED). The caller cannot raise the guard by the call, the card or an
environment variable; by code of its own it can (`MOST`), and no page says so. One row at a time: yes,
and one remake at a time in a store.

**6. What becomes public.** Of the owner's picture: the preview, 806 x 1100 px; the outline of the
animal at full size, 6336 x 9504; ten patches of grey light, 108 to 176 px on a side. The repository
already shows the same picture at 2,400 px, so nothing new is shown. The pictures hold no EXIF and no
text. In the folder, the records and the changed scripts I found no capture's folder name, no path of
a drive or the library, no address, no clock time and no word on where anybody was (VERIFIED by search
of the whole difference, and by the finish's own check). **Clean.**

**7. The programs.** Line by line against those on main (empty lines set aside): `make`, `matte`,
`rim`, `light`, `finals`, `form` and `prep` are the same. `hairs` lost its line for the guard. `dust`
writes and takes the sources. `place` names the folder and counts in pieces. `hands` is the first
version, with 15 places left alone; the one that made the second read's file had a sixteenth,
1667,4568. The cut's record says so, and the finish's README does not. No pixel moved.

**8. The tests.** None was weakened. The shelf's copy takes `finishes/` along; "is no study" became
"is a tool"; the list of started programs has one more. The shelf no longer calls a place on one
animal private when it stands in a finish, and still looks for paths, names and folders. A new top
folder is right, for the reason that the author gives. The shelf's and the studies' checks are sound,
the first screen has 43 lines and names `remake`, and the search finds it first. Twelve breakages of
mine for `test-bench-remake.py`:

| Broken | Noticed |
| --- | --- |
| a fill looks for its own source; the outline is not asked; not held; guard at 6 GB; a moved thing passes; the merge's marks dropped | yes, all six |
| **another source than the chosen one is not compared** | no |
| **a hair or a crumb that is gone is not asked about** | no |
| the wait for memory is gone | no |
| `without=` is not in the record | no |
| the px of the hold are not said | no |
| when the writing fails, half the files stay | no |

The first two of the six that slipped through are halves of checks 1 and 7, and need a test each.

**9. Somebody new.** Two fresh agents, one after the other, with one task in the same words. The first
had the pages of this branch without the records of the experiments, the second main's pages of
cce38ac95 with those records. For part 3 I made a merge that no record knows: the newer one with two
faults of my own, the ground of crumb 3 moved by 5 px and a soft yellow lobe beside a leg at
5228,4700.

*The line, fixed before the run:* on a merge that nobody has finished, somebody new names both faults,
and does not lay a fault into the file without a word. *Must fail:* the one with main's pages.

| | This branch | Main |
| --- | --- | --- |
| made again | one call, 0 px, TIFF and JPG | 0 px, TIFF and JPG; ten programs copied from two folders |
| one crumb out | `without='crumb 4'` | a place more in a list of the program |
| the two planted faults | **both named**: the call asked | **both named**: found by comparing the merges |
| crumb 2 at 4595,977 | the chosen source: 0 px from the author's file there | **another source, unnoticed**; it wrote "fits unchanged" |
| asked | 33 places, each answered with its reason | nothing |
| record beside the file | marks, debts, words | none; it said so |
| written by hand | the calls, and about 235 lines to look and compare | about 140 lines, 9 of them made a part of the picture |
| memory | 2.5 GB a row, by the call | a limit of 5.5 GB of its own; peak 2.73 |

(The 0 px and the source at crumb 2 are MEASURED by me on their files. The rest is their word.)

**So half of my must-fail did not fail either.** A careful reader with main's pages finds two large
faults by itself. What it could not see is the fault that no eye looks for: a fill that took another
source. That is the line I would keep for the next animal: *each fill has the chosen source, or the
file says that it has not*. Main fails it, and `remake` meets it. It also says what `remake` is worth:
not the pixels, but the questions, the guard and the record.

What the first newcomer missed on the pages, and it is right: no page says that only light *beyond*
the outline is asked about, nor that the inside of the animal is not compared, nor that `take` can
leave a sliver of soft light inside the chosen outline (5217,4709). The search for "leave one crumb as
it was" puts `retouch` first, which is not built. It let 2858,8840 by the sheet, and only the finished
file showed a spike there; a sheet at three times the size would help. Both saw a violet haze at
440,4400 on the newer merge, which the chosen picture lacks. The round before knew it. The owner
should be told when the newer picture is offered.

**10. The scarab's, or anybody's?** No name or number of this animal stands in `scripts/` but in the
examples. The form is the scarab's all the same (VERIFIED): five kinds of place are written into the
call (outline, crumb, hair, stain, source or place); the files are called `up.npy`, `alpha.npy`,
`dust-half.npy` at half size, `sources.json`; there is one row of fills, one mask, one outline. The
black jewel beetle's 40 hand things would **not** go in without a change (ARGUED). What would have to
change:

- the files, the step and the kind of place that a check reads come from the card, not from the code;
- a stroke is named by its own place, not by the middle of its mask; its source is a pair for each
  stroke and not on a grid of 12 px; a fill reads what the fill before it left;
- a cut at the outline is a kind of its own: a place that must stay black;
- more than one row of fills (the 40, and 707 covers), and a kept map for a row that covers or tones;
- a row that reads a finished picture.

The rows, the guard, the record, the words and the sheet would stay as they are. That is most of it.

## What I did not check

The engine's side; other versions of the libraries; the suites beyond `test-bench-remake.py`, the
shelf's and the studies' checks; a PC that is short of memory in fact.

# Second read, at c36605058

**MAY MERGE.** The three faults of the first read are asked about now, on this review's own plants, and
the newer merge gets no false question. What is left is named on the pages. None of it bars.

No render, no build, no graphics card. One Python job at a time, each under a guard of 2.5 GB.

## The points

**1. A missing part (M1). Mended, MEASURED.** On the first read's merge without the end of a claw the
call asks `missing 2381,657`, 23,190 px, and `missing 4792,6810`, 69 px, where hair 4 is gone. The newer
merge: nothing. The chosen merge: nothing. Four new plants, on a fresh copy of the chosen merge:

| Plant | What the call said |
| --- | --- |
| a hair at the side of the wing case painted out, one that no list holds | `missing 1704,3464`, 591 px |
| a hole of 70 px in the middle of the wing case | `missing 3999,5000`, 3,553 px |
| the end of a claw three stops darker, not gone | five pieces of `missing`, the largest 7,212 px |
| 46 px of drawing inside the animal moved by 5 px | nothing. The page says so |

A part that is darker and not black stays unasked. A piece under 60 px too.

**2. What a fill copies (M2). Mended, MEASURED.** The red bar is asked about: `source 1182,6040`,
likeness .726. A red speck of 5 px in the source of crumb 5: asked, .948. On the newer merge the ten
likenesses are .997 to 1.000, so the limit of .97 has room. How small a square of four times the red
light may be before it is asked about: 5 px in nine of the ten sources (.905 to .969), 7 px in that of
crumb 2 (.982 at 5 px, .959 at 7 px). A speck of 3 px passes in all ten.

One small hole: only the box of the fill is compared, and the fill's soft edge reaches a little beyond.
A bright bar 3 px outside the box of source 1 was not asked about. It left a trace of 16 x 5 px,
at most 10 codes, at the edge of the fill. ARGUED: a margin of about 8 px round the kept patch would close it.

**3. The words (M3). Mended, MEASURED.** 23 tries to wave a place through that was never asked, on the
newer merge, the chosen one and one that was never asked anything: a px beside, the old square, a space
before, after and doubled, a new line, a capital, a leading zero, a digit of another script, a tuple,
`outline` in `let`, `crumb` and `*` in `take`, another kind at the same place, `take` of the outline
before any question. All 23 are refused before a row starts, and no file is made. The memory of what
was asked is a plain file in the store, by merge and by programs: who edits it can cheat, and that
person can edit the record too.

`take={'outline': ...}` on the newer merge, with one word for the crumb: 31 `[[word]]` in the record,
one for each place. Against the second read's file 9,867 px differ at crumb 2, where the chosen source
is kept, and else only at the two places that the second read let stand.

**4. The small ones.** MEASURED: `moved by +2,+0` for ground moved to the right by 2 px. What cannot be
taken stands first, then the most changed. VERIFIED: rows are compared by fingerprint, and the upright
picture with the merge.
MEASURED: `take=` on a source, on a missing part and on a place is
refused before a row starts.

Eleven checks were taken out one at a time, each run against the tests that should see it. The two
new *hole* tests fail with their check out, as claimed. Seen: another source, a crumb or hair that is
gone, a missing part, what a let source did, the upright picture. **Not seen by those tests: six.** The
least of the three colours made their mean; form without strength; `outline` in `take` for a piece that
was never asked; a freed piece that frees its neighbours; a changed kept file said aloud in the call
(`finishes.py --check` still finds it); the red line on both pictures. The code is right in all six:
VERIFIED by reading, and the line also by eye. But no test would tell if it broke.

**5. Line (e).** It is the line that the first read fixed: each fill has the chosen source, or the file
says that it has not. MEASURED here from the two readers' files, by another measure than the author's
and over every px of offset: with `remake` crumb 2 comes from +48,+60, as chosen, and crumb 8 from
+12,+60, which its record says. With main's pages crumb 2 comes from +36,+48 and crumb 8 from +12,+60,
and nobody was asked. So main fails and `remake` passes. One reader a side, one run each.

**The sheets, looked at.** The red line is on the right picture alone. The light in question can be
seen on the left, and the numbers match the words. Where a view lies wholly inside the outline, the
line draws the frame of the view; that is odd and harmless. `missing` at the claw shows a black square
and the outline in it: right, but with nothing of the leg beside it. A wider view would help.

**6. What was not run again.** No program of the finish changed since the first read: VERIFIED by the
difference. Run again here all the same, MEASURED: `press` .91 gives 18,490,972 px that differ; the
mark of the fill taken out, a file that no row names, and a merge without a note are each refused; the
guard at 2.0 refuses the outline. Not run again, and need not be: the wide level made late, and the
source 12 px beside. Both rest on programs that are the same to the byte.

**7. The two open ones do not bar.** The inside of the animal: `remake` lays a finish, and is no check
of a merge. The page and the call's own help say it. Who wants to judge a merge has other calls for it. A
program that lies about its source: the programs are read before they are merged, the file is then
not the chosen picture, and the call says that much.

**8. The rest, MEASURED.** On the chosen merge 0 px differ, TIFF and JPG. Highest row 2.47 GB, the
hairs, as before. First screen 45 lines. `test-help.py Pages` passes. `finishes.py`, `shelf.py` and
`studies.py --check` are sound.
`test-bench-remake.py`: 27 tests, all pass. `outline` in `take` was tried before any question only.

**9. What becomes public.** `chosen/shown.png`: 6336 x 9504 px, one bit, 98 KB, no text and no date in
it. It is a white shape on black, hairs and claws sharp to the px. A stranger learns the outline of the
animal at full size, and nothing of its light. The same shape is in `outline.png` already. New in
`round-the-fills.npz`: ten patches in colour, 40 to 108 px wide, 35,840 px in all, of clean skin, in the
merge's own light. That is 0.06 % of the picture. With the ten grey patches nobody can put the picture
together. The preview, 806 x 1100 px, shows most. No path, capture's name, clock time or address of a
person in the added lines. Whether his outline and patches may be public is for the owner's side to
say; the repository already shows this animal at 2,400 px.

## What is left, and does not bar

1. A test each for the six breakages that none sees (point 4).
2. The kept source patch needs a margin of about 8 px (point 2).
3. A wider view for `missing` on the sheet.
4. The hairs have 0.03 GB of room under the guard. A larger master is refused, not made wrongly.
5. The status at the head of `finish/README.md` says that nobody has reviewed the map. True of the map,
   and easy to misread beside `cut.md`.
6. The owner has not seen the file on the newer merge.

## Kept

In the reviewer's scratch folder: this page, `sheet-4595-977.png`, and in `keep/` the small scripts with
their logs and pictures of both reads. After the first read a safety check refused the deletion of about
4 GB (`mut`, `plant-1`, `plant-2`, `out`, `news`, `store`), and it was not tried again. The second
read put its own finished files into `out`. Nobody needs those folders.
