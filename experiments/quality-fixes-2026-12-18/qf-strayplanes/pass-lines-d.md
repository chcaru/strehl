# The lead's five places under the second read: pass lines

Written before any fold and before any array of this beetle was opened by this lane. A line that is
missed stays missed. The question: does `STREHL_PYRAMID_PITS=two-reads`, added to the chosen picture's
own merge, give the drawing back at the five places that `qf-mends2` found smeared, and at what price?

## What the chosen picture was merged with

**The haze rule is on and the second read is not.** From the records: the file is the black jewel beetle
of `finals-2026-12-26`. Its merge was made by strehl d496e64911e1 with three switches
(`qf-mends2/README.md`, "Which picture" and "The place for a clean fill"; `mends.py`, `RECIPE`):

| Switch | Acts |
| --- | --- |
| `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast` | in the merge |
| `STREHL_SITE_HITS=reject` | when the window is filled |
| `STREHL_GLINT_LAYER_RING=layer` | after the merge |

**A finished picture with the second read exists since 2026-12-26**, from another merge, with the haze
rule from size 1 as well (`qf-curefinals.md`). Its reader found it better at 24 of 40 places and worse
at none, and would put it in the chosen one's place. No record that was read here says that it was
chosen. It was not asked at the five places. So (d) is a question about a cure that is there already.

**What is known beforehand, and leans the answer.** On the older window of this beetle the haze rule
brought 53 % of the lost squares back and the second read 89 % (`qf-lostdrawing.md` 4). I expect line 2
to be met. On that window the haze rule itself brought 8 cells of new light and the second read 8 as
well, both against the merge without either. So against the chosen merge the second read may add none.

## The words, fixed

- **Window**: the clean one, 131 planes, filled by strehl f09ec43b3 (sha de6b1b86df55). The part that is
  read is the lead's: 2,080 x 2,080 px from 3328, 2816.
- **Arm 1**: `fold` with the haze rule alone. **Arm 2**: the same with `STREHL_PYRAMID_PITS=two-reads`.
  Both on the processor, by main's program 9deea64dc. Between the two programs only files of
  `crates/strehl-edit` differ (VERIFIED, `git diff --stat`), so the merge's source is one.
- Both arms go through the finish with none of its own px held (`freed` of `edges.py`), as the lead's.
- **The five places**: the haze 5041, 3535 with its stump 4995, 3649; the strip 4294, 3641; the sliver
  3914, 3586; (i) 4045, 3560; (ii) 4898, 3593. Eyes named them. The haze counts only if its stump does.
- **All px**: every px within 25 px of the place. **The lead's px**: those of them that do not agree in
  the chosen picture, as the lead took them. The second set was chosen by the measure and leans to any
  other merge; so the bars stand on all px, and the lead's px are only asked beside them.
- **Agrees, drawing kept**: `asked` of `rim.py` at 17c26a9f6, unchanged, against the two sharp shots.
- **Strays**: the lead's UNSHARP. The share of px where at 2, 4 and 8 px a plane is chosen that lies
  over 3 off the sharp pair, the mean of the three sizes.
- **Ringed**: the rule of `qf-colourplanes/rings.py`: a cell of 16 px is out if within 32 px something
  over .3 of full scale stands twice as high in a shot 5 planes or more away as in the cell's own. The
  cell's own shot is here the first of the lead's sharp pair.
- **Step**: the sharp pair moves by over 4 planes within 32 px of the px.

The lead's scripts are run from a copy that is changed in one thing: they write into this lane's
scratch.

## Line 1. The first fold is the kept one

**Bar:** arm 1 equals `clean/fold-base.pkl` in every value of the light, 0 DN off, and `smears-on.npz`
in every winner and every choice. Then the lead's own table is told again by its `tell`, and each share
is the lead's to two decimals. **Must fail:** `fold-plain.pkl`, the merge without the haze rule.

*Met:* arm 2 may be compared. *Missed:* I stop, open no count, and say where the two part and by how
much. It is not eased to "nearly the same": a window and a program that part in a patch are a known
trap.

## Line 2. The drawing comes back

A place **comes back** when, over all its px that can be told,

- the share that does not agree falls to half of arm 1's or less, and
- on the lead's px the drawing kept is .6 or more at the median.

**Bar: four of the five.** It stands on the px whose reason is the drawing. Light off and too little
grain are told beside it, each by itself, with no bar. A place has nothing to give back if under 60 of
its px do not agree in arm 1. How many each of the five has is written down from the lead's kept arrays
before arm 2 is folded. Such a place is "cannot tell"; so is one where nobody can tell on over half of
its px. Two such places, and the line cannot tell.

**Grain that the merge shares with the shots counts as drawing**, for the two shots are planes of the
merge, and that leans to arm 2. So the count is told once more on the px where the drawing that both
shots share is at least twice one shot's grain; there the lean is a quarter at most. If the verdict
differs, the word is "not settled".

**Must fail, at every place:** the mean of the two sharp shots blurred by 2 px, in arm 2's stead; the
shots 10 planes away; and the merge without the haze rule. **Must pass, at every place:** that mean
itself. **Must fail as well, at every place:** a quarter of the mean of the two shots with three
quarters of the same mean blurred by 4 px. If one of these goes wrong at a place, that place is "cannot
tell".

**Told with no bar:** the same count at the ten places by lot of part (d2), for the five were chosen
where arm 1 fails, and any other merge gains there.

**Without ringed cells:** the same count once more. If the verdict differs, both are told in one
sentence and the word is "not settled". A place with over half of its px ringed is told as one where the
shot may be the wrong judge. Each place is told with its share of px at a step, and on both sides of
that cut.

*Met:* "The second read gives the drawing back at N of the lead's five places." *Missed:* "It does not
give it back at four of five", with each place. Neither says a word about ground away from them.

## Line 3. The stray planes, and what they were worth

**The engine cannot tell this for arm 2.** It refuses `--winner` with `two-reads`: the winners would be
those of the first read (`pits_preflight`). So the planes of arm 2 come from a copy in numpy: the
bench's `replay` with the second read's weights by `qf-pitdiscs/q3-spec.md`, on a cut round each place.
A px has the second read's plane where that read holds half or more of the level there, else the first
read's.

**The copy is used at a place only if**, within 40 px of it, its light is arm 2's to .5 DN at 99 in 100
of the values, and its first read names arm 1's winner at 99 in 100 of the px at each of the three
sizes. **Must fail that:** the copy with the second read's factor left out.

**Bar:** the strays over all px fall to half of arm 1's or less, at four of the five.

| Line 2 | Line 3 | What I will say |
| --- | --- | --- |
| met | met | The strays and the smear go together under this cure. The cure also changes the light and the clamp, so "the strays make the smear" stays ARGUED |
| met | missed | The smear goes and the strays stay: the lead's cause is not needed there |
| missed | met | The strays go and the smear stays: the lead's cause is not borne out at these places |
| missed | missed | The cure does not act on them. The lead rests |
| any | cannot tell | Line 2 is told alone, and of the cause nothing |

## Line 4. The price: new smooth light

`price(w, arm 1, arm 2)` over the whole part: in cells of 40 px, light blurred by 4 px, over the
greatest of the ten planes round the sharp one by a quarter and 10 DN, on 15 in 100 of the cell. New and
gone are never summed. **Once more with a finer rule**, by a tenth and 3 DN, since a faint veil passes
under the first.

**Bars:** by the first rule at most 4 new light cells (half of what the haze rule brought on the older
window) and at most 4 new dark ones; and by the finer rule none that touches one of the five places.
A place that has one is named and does not count as mended in the last sentence.

**Must be found,** by the finer rule: 20 smooth patches of 40 px across, laid by lot (seed 291) into arm
1 on lit skin, each a third over the greatest near plane and 6 DN: 18 of 20. And two places where the
haze rule is known to have made green veils, 4336, 3152 and 4208, 3504: from the kept merge without the
rule to the one with it, a new cell within 60 px of each. Twenty dark patches are planted too, as deep
as the light ones are high, on ground that is light enough. If 18 are not found, no word is said about
new dark cells. **Must stay silent:** arm 1 against arm 1 with a third of one shot's grain, at most 1
cell in 1,000.

It does not see a step, a block or a flat piece, and nobody may make "no price" of it.

*Met:* "no new smooth light to speak of, by a measure that finds a patch of that size." *Missed:* the
count, the places, and "the price is there". *Cannot tell:* if the patches are not found. If only the
two known veils are not, the count is told with "faint veils are not seen by it".

All other lines that `price` prints are told as they are, with no bar: ground, glints, rims, grain, the
finest detail. A ground that rises by over .1 DN is said in the first sentence of the result.

## Line 5. Readers who do not know the switches

It is read only if lines 1, 2 and 4 are met. It has two readers and the form of part (d2): "nearer" in
pairs, faults on single pictures. Its places are the five, the stump and the ten by lot of (d2), its
bars those of (d2) for the five, for the ten, and for faults, arm 1 in the chosen file's place. If (d2)
has answered by then, it may not be needed.

## What the whole may say

"The second read mends the lead's places" is said only if lines 1, 2, 4 and 5 are all met. It is said of
this photograph, at these places, for the switch as it stands: not timed, not cleared, no default. If
line 2 is met and 4 or 5 is not, it is a trade, and the price is said in the same sentence. No engine
change is asked for by any outcome.

# Part (d2). The finished second-read picture beside the chosen one

Fixed before either file was opened by this lane, and changed once, still before that, by the words of
somebody who did not write it (`reviews/lines-d-read.md`, on the branch `impl/qf-lines-E-read`). No
fold. The question: at the lead's five places, and where its patches were turned down, is the finished
second-read picture nearer the sharp shots than the chosen one, and is it free of the faults that
stopped the patches?

**(d1) and (d2) are not one test.** The second-read picture has the haze rule from size 1 as well
(`STREHL_PYRAMID_COARSE_EVIDENCE_FINEST=1`), and a finish run and hand work of its own. (d1) says what
one switch does. (d2) says which of two finished files is better. Neither proves the other.

**What is known beforehand.** A reader of 2026-12-26 found the second-read picture better at 24 of 40
places and worse at none, 3 and 9 alike of the 12 by lot. So I expect "nearer". It was not asked at
these places, and not about blocks or ends of flat ground. The author of these lines has read the
lead's record of why some tiles stand on its sheet. The readers have not.

## The places

| Kind, in my key only | Tiles | Where |
| --- | --- | --- |
| The five | 6 | the five places and the stump, each in the middle of its tile; 300 px at the haze and at (i) |
| The sheet's | 35 | the 53 tiles of the lead's sheet, by the rule below |
| By lot, with shots | 10 | seed 294, in the shots' part, 150 px or more from every other place |
| By form alone | 8 | six by lot over the rest of the animal (seed 295), half or more of the tile not pure black; two by lot on the outline (seed 296). No shot |
| Known prices | 2 | 5274, 3954, a blot; 3038, 1478, a hair (no shot) |

- **Files**: `sternocera-b-deep.tiff` of `finals-2026-12-26` and of `finals-2026-12-26-second-read`,
  read by rows, neither written, no whole picture in memory. If their size, depth or colour profile
  differ, I stop.
- **The sheet's rule.** From its list I take the places alone. The middle of the places in a line is
  the middle of a tile. A line in two parts is one tile of 300 px, a line in four parts is four tiles.
  In the list's order, a tile within 70 px of one that stands already, the five first, is not laid
  again. That leaves 35. Every place of the list must lie 20 px or more inside some tile.
- **The shots** are the lead's kept `rim-shot-one` and `-two`: each px from the sharp plane at that
  place, and from the next, through the chosen picture's finish with nothing held. They exist from
  3328, 2816 to 5408, 4896 only. Their tint leans to the chosen file, so of the pairs only the drawing
  is asked.
- **A tile** is 200 px of the picture a side, or 300; at 3 times, and in a file of its own at 1 time.
  No file is over 1,900 px a side. Ticks in the margin mark the middle on every tile. One display for
  all, nothing stretched. Named by a number, or by its place alone.

**The ten by lot are the fair sample.** The sheet's places were chosen because patches or the chosen
picture failed there, so they lean to any other merge. The ten are told first, never summed with the 35.

## What is asked

**Pairs.** Two readers, 61 places and the checks. Both files as A and B, their sides by lot for each
place (seed 293), both shots below. Asked: at 1 time, opened first: is there a difference, and which is
better? Then at 3 times: which side is nearer to the shots in its drawing, in the middle, 60 px across,
and over the whole tile? Where there is no shot: which is better drawn? Nothing else.

**Single pictures.** Four other readers. Each card has one picture and both sharp shots, where there are
any. The page does not say that there are two files. A reader sees each place once, in one of the two
files, by lot, half and half; so each place has two readers for each file. Tiles that share ground are
dealt together, so that nobody sees one piece of ground in both files. He names every place that is
stepped, flat, smeared, or wrong in colour or form, with across, down and size, and whether it is seen
at 1 time. The 1-time picture is opened first.

**Set against each other.** Two named places are one if they overlap or their middles lie within 15 px.
A place is a file's OWN if one of its two readers names it and neither reader of the other file does.

**A third look, for every own place of either file.** A fresh person sees both files there, 100 px,
sides by lot, with both shots and the words that were used. He is not told which kind is asked about.
"Is that on A, on B, on both alike, on both and plainly more on one, or on neither? Is it seen at 1
time?" Only what he confirms counts. What he does not confirm is told.

## The checks

**For the pairs:** two twins, two with one side blurred by 2 px, two tiles a second time with the sides
turned. Void with two wrong.

**For the single pictures:**

- *Known faults of the chosen picture.* Before a card is made I list them by place: the five and the
  stump, and the stepped ones, among them the black px and the cuts in the white near 4212, 4120 and
  4336, 4079. The lot gives each reader three or more, one at least that is stepped. He must name two
  in three.
- *Four made ones,* with outlines of real pieces and not one shape: a block with a stair edge, a step, a
  flat patch with an end, a sliver of 8 by 17 px. He must name three. They stand at places by a lot of
  their own (seed 297), on both files.
- *Three with nothing wrong,* found by the px and looked at by eye. He may name a fault on one.
- A check that he says was put in does not count as found.

A void reader is replaced once, before the key is opened. With fewer than two good readers for the
pairs, or a place without a good reader for each file, the part, or that place, cannot tell.

**The decks.** One folder for each reader, with nothing but his own pictures, the page and made examples
of each fault, of no animal. The keys lie in a folder that no reader's folder contains, and their hashes
are written down before a reader starts. Every square is its own file px for px, and cut one px off none
may be. No simple figure of a picture (its size, the share of its flat px, the place of its flattest
region) may tell a check from a real picture, or one file from the other, better than by lot: each puts
between .35 and .65 of the pairs in order, or is inside 95 in 100 of 2,000 deals of the names.

**Proof of the count,** before a reader starts, by made-up readers. "Better" must come out for one who
sees what is planned. It must not for one who says "alike", one who answers by lot, and one who names
the chosen side. One confirmed block of the second read's own at one of the five must end the matter.
Two faults that nobody confirms must not. One who overlooks half of what is on both must not make a
price of it.

## Better

All of these:

- **The five:** nearer in the middle by both readers at four of five, the haze only with its stump. By
  neither reader farther at any.
- **By lot, with shots:** farther by both readers at 1 of 10 or none. How many are nearer is told, with
  no bar.
- **The sheet's 35:** nearer over the whole tile by both at 14 or more, and at least four times as often
  as farther by both. The bar was 18. It was moved before a tile was made, for one reason: 18 is about a
  coin's throw even if the reader of 2026-12-26 was right in all. Answers by lot give some 4 of 35.
- **By form alone,** the eight and the hair: they can bring no gain, for nobody can say there that
  sharper is truer. If both pair readers call the second read worse drawn at two or more of them, the
  word "better" is not used.

**Cannot tell** if, at three of the five or more, neither of the two who saw the chosen picture alone
named the fault: then the tiles do not show the fault that is asked about.

**The broad light.** For each tile I tell how far the light of each file, by a Gaussian of 12 px, lies
from the shots', in each colour. Tiles where the two files differ by over 3 steps are listed, and
"nearer" is told with them and without them. If the verdict differs, it is "not settled".

## No better

"No better than the chosen picture for the owner's eye" is said if there is:

- one confirmed hard fault of the second read's own at any of the five; or
- one confirmed hard fault of its own anywhere that the third person too sees at 1 time; or
- more than 3 places with a confirmed hard fault of its own; or, if it has any, as many as the chosen
  picture has of its own, or more; or
- more than 5 places with another confirmed fault of its own.

Hard is: stepped, or a flat piece that is not on the other side. A smear that both have, and the second
read less, is no price. A stepped place on both, and plainly more on one, is that one's own.

**The known prices** go through all looks like any place, and the readers are not told. If either is
confirmed, the result is never "better" alone. It is: "nearer at N places, and worse at these", with
their pictures first on the sheet. If one is seen at 1 time by the third person, it stands in the same
sentence as the gain. They are not counted in the lists above.

| Better | Ended by faults | What I will say |
| --- | --- | --- |
| met | no | "Two readers who did not know the sides find the second-read picture nearer at these places, at these prices", and the list |
| met | yes | "Nearer, but with faults of its own: no better for the owner's eye", and the list |
| missed | no | "Not shown to be better at these places", with each count |
| missed | yes | "No better than the chosen picture" |

**The result opens with this:** at how many places by lot the pair readers saw a difference at 1 time,
and for which file. If that is none, that is the first sentence. It ends with: held against sharp shots
in the middle part alone; the rest of the animal by form.

It is said of this photograph and these places. The choice is the owner's, and a phone showed him no
difference. No sentence says that he would see one.

## The number beside the eyes

The drawing kept, by `asked` of `rim.py`, in both files within 25 px of each place that has shots: the
median, with and without ringed cells and once more where the drawing is at least twice the grain, and
the share of px that nobody can tell. It is told in a table after the readers' count is closed. It
judges nothing, moves no bar, and settles no difference between the readers.

## What was fixed while the cards were made

Before a reader started, and before anybody had an answer. None of it moves a bar.

- **The two colour profiles** differ in the time at which they were written and in nothing else, so the
  files count as of one kind.
- **Tiles that share over a tenth of a tile** are dealt together. With every shared px, 37 tiles would
  hang together and one lot would deal them all. The largest group has 15.
- **One place, or two:** a stepped place is set against stepped ones, flat against flat and smeared,
  colour against colour and form. So a large smear in one file does not hide a block in the other. This
  sends more to the third look, never less.
- **"At one of the five"** and "at a known price" mean within 50 px of it, or that the named piece
  covers it.
- **The broad light** of a tile is the mean over it of the distance between the two files, in the colour
  where it is largest. Where the listed tiles are left out, the sheet's bar is the same share, .4, and
  the five may lose one, as before.
- **The known faults** are in `known-faults.json`. The author's eye added four pieces to the lead's
  readers' list, seen on the chosen picture beside the shot. Faults that lie together count as one.
- **The clean places** are in `clean-places.json`, eight of 30 by lot: those where both files agree with
  the shots on over 90 in 100 px, looked at by eye. The author has seen both files at these places.
- **The set is dealt anew** until no simple figure tells a check. The first deal passed.
- **The page tells the readers** that dust and fibres were taken out of the photograph on purpose. The
  shots still have them, and both files lack them alike.

## When the third look is void

By the reader of the lines, after the six hands were in and counted by the author, and before the third
look began. The reader's words:

> One person reads all 184 cards, in the order of the numbers; the hard ones come first. If he stops
> early, the hard part counts if he finished it, and of the rest nothing is said.
> A planted fault is read rightly if he gives the side that has it, alone or as 'both, more on' that
> side. A place with one file twice is read rightly as 'neither' or 'both alike'.
> Hand 7 is VOID if two or more of the eight checks are read wrongly, or if a single planted fault is
> put on the wrong side. This is looked at before any other card is counted. A void hand is replaced once by
> a fresh person with the same folder; its answers are kept and told. If the second is void too, nothing
> is confirmed and there is no verdict.
> CONFIRMED is: that file alone, or 'both, more on' that file, as count.py has it. A flat piece is a
> HARD fault only if it is on that file ALONE; 'more on' makes it another fault. A stepped fault is hard in
> both cases. 'Both alike', 'neither' and the other file are not confirmed, and are told.
> The same holds for both files.

## The small folder, and the count with and without hand 3

By the reader of the lines, after his look at the count of the six hands, and before anybody read the
third look. Two smooth faults count as one place if their boxes touch. So a small flat piece of the
second read inside a smear of the chosen file is "on both" and is never asked. The reader's words:

> These ten places are asked too, in a small second folder with two checks of its own, one planted flat
> piece and one place with one file twice. The person of hand 7 reads it after the first, or a fresh one
> does. A check read wrongly there voids that folder, and it is replaced once. What it confirms counts
> by the same bars. The two places that are own only without hand 3 count only in the telling without
> him. No verdict is given before it is read.

> The verdict is told with hand 3 and without him. If both are the same, it stands and nobody is
> replaced. If they differ, the word is 'not settled' until a fresh reader has read his cards.

- **A fresh person reads it,** all twelve cards. What is read rightly is said above, for the third look.
  If the second person's folder is void too, there is no verdict.
- **The places** come from `count.py hidden`: ten, as the reader found them.
- **The same is not done for the chosen file.** Its list is long enough.
- **How many places:** the bars "more than 3" and "more than 5" count named places as this page has
  them, two names being one if they touch, whatever kind each was given. The program counted tiles,
  which is milder where one tile has several. This was put right before the third look was read. It can
  only make things harder for the second read, but for names of one piece in two kinds.
- **Without hand 3** some more places of the chosen file and one soft one of the second read would be
  own. Nobody is asked about them; they are told by number.

## An eye on the two cells of new light

By the reader of the lines, line 4 of (d1) is not met. His words on new light: "No new smooth light by
the first rule. By the finer rule two cells, none at the five places." A fresh person looks at these two,
in the form of the third look: both arms finished alike, sides by lot, both shots. He gets two checks
beside them, one arm twice and a smooth lighter piece planted on one side. If he reads either wrongly,
his folder is void and is replaced once.

- **An eye sees it** at a cell if he says arm 2 alone, or both and more on arm 2.
- **He does not** if he says neither, both alike, or arm 1.

Either way line 4 stays not met. The answer goes beside the sentence above and moves no bar.

## Two rulings before the third look was opened

By the reader of the lines, when hands 7, 8 and 9 were in and nobody had opened a key for them.

- **"Named places, each piece once" is right** for both bars and for "as many hard ones as the chosen".
  The number of tiles is told beside it.
- **The places that are own only without hand 3.** His words:

> The 13 places of the chosen file that are own only without hand 3 are not asked. They could only
> lengthen the chosen file's list, so leaving them out is the stricter way for the second read. The one
> soft place of the second read, 3588, 3050, can change one bar alone. If the telling without hand 3 has
> exactly five places with another confirmed fault, it is asked before a verdict is told. Otherwise it is
> told by its number as not asked.

## After the count: the reader's rulings

At 9371fcbbf on `impl/qf-lines-E-read`. No bar was moved.

- **The verdict's words** are "nearer, but no better for the owner's eye, and worse at the blot". The blot
  and not "the known prices": the hair was not confirmed. The program now names the price it found.
- **The others are 11 places and not 13.** The page counts a piece once, and the program had counted the
  two halos twice, as hard and as others. It is put right in `count.py`; the bar is 5 in both cases.
- **Hand 8 counts.** Its rule was fixed beforehand and it is not void. Its answers are told as weaker.
- **All three weak hard places stand,** and 3026, 1533 ends the matter by itself.
- **41 against 5** is told only in full, with the places by lot beside it, never as a ratio.
- **Hand 9:** at 5068, 4396 an eye sees the new light, at 4708, 4516 not. Line 4 of (d1) stays not met.
