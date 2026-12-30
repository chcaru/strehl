# The rim of light from elsewhere, and the marks that go along: a review

Read: 769a824d2, against main a24c540c0. Ran: my own probes in [probes-rims](probes-rims/), on made pictures and once on the kept files of the
closed round of crumb 5. All numbers: [results.txt](probes-rims/results.txt). The author's sets on the merged head were not done when I
wrote this, and I did not run them.

**The rim mend is right, and so are the marks. Two small things bar the merge.** Both came with this branch, both are silent, and each is
one clause and one test. I need to see that commit alone.

## What bars

**1. A file of the older rule is taken on with the words "they draw the same", and one kind does not.** A part of no body that was
turned with `under=` is drawn otherwise by this branch: that is the wedge which the second round mended. `_opened` lets every step `by='itself'` of
rule `arcs 1` pass. I turned a limb so with main's call and covered a crumb far off with the head's. **251 px that nobody
asked about changed, by up to 150 steps**, and nothing was said. (MEASURED, `marks.py`) Turned without `under=`, and covers: 0 px.

> `_opened` takes a file of rule `arcs 1` only if each step covered, or moved a part `by='itself'` **without an upper part that `under=` alone
> named**. Else it refuses in the words that are there. Test: a file with such a step, its rule set back to `arcs 1`, is refused.
> The README's sentence "for they draw the same" gets this exception.

**2. A TIFF that says nothing of itself loses all else that it says.** If the first picture has no description, but a record with a mark,
`_say_words` writes the file afresh. Gone are then the name of its maker, the right in it, its date, its program and its resolution. (MEASURED:
`Artist`, `Copyright`, `DateTime`, `Software`, `XResolution`. Main's call keeps the first picture's tags.) A picture that is given away without its
right is worse than one whose mark stands in the record alone.

> Where a TIFF has no place for words, either all its other tags go along into the file that is written afresh, or the file stays as `_write`
> made it, the mark stands in the record, and the answer says so. Test: a TIFF without a description, with a right, a maker, a date and
> a resolution, and a marked record: all four are the same afterwards.

## The rim

- **The formula holds.** 75 calls with a mask, and of them 74 are 0 px off by over 1 code: a blur of 3 px, a ramp of 40 px, a hard rim, one px, one px at a
  half, half everywhere, the whole picture, at the picture's edge and in its corner; light brighter, darker and alike; skin that
  fills the frame and an animal on black; `given` and `other`; 16 bits and 8. The 75th is light that is itself partly black, laid over the
  outline of an animal: 22 px off, and the call says so. Main's call misses it in all soft cases, by up to 79 steps, and up to 93 round a dark hole.
  (MEASURED)
- **The scarab:** the first try laid again by the mended call over the whole final is the page's picture, **0 of 57.9 million px off**. It parts
  from the kept file of the first try at 820 px, all of them the rim. (MEASURED)
- **Nothing outside a mask moved** in any case. (MEASURED)
- **What of main changes at all:** soft rims of `given` and `other`; the px at the rim of a part laid by another part (41 px in one case, within 2.2 px of it;
  320 px, up to 25 steps, round a slim part that replaces a broad one, also at its rim); and a part of no body turned with `under=` (251 px). **So "only rim
  px" is not the whole truth: the last one is the mended wedge.** The same bytes as main's: every hard mask by `given` and `other`, one px, the whole
  picture, a turned limb, a cover. (MEASURED) `twin` and `light='place'` I did not run.
- A mask under 1 in 64 counts as none, so at the outermost px the picture can be up to 4 steps off the formula. That is old and
  fair. The help could say it.

**The gate.** It does not see the fault and cannot: the fault took steps away and made none. I agree with the author's reason. Main's call did *tell*
it, in the sentence on smooth light, but it told that of every hard mask as well, where it was not so. (MEASURED) So the sentence was worth nothing. Now it
is silent in all 74 cases where the formula holds, but for one that says how wide the part is named. That makes the rule "an unexpected sentence stops the try" usable.

**One thing for later.** Where given light is as dark as the ground, the call says that it was *not laid over skin*. What stands there is not the old picture but
smooth skin that was led in. For `given` the old picture should stay.

## The closed round of crumb 5

It stands as it is recorded, and nothing is run again.

- **1.09 and 1.04 are sound.** Of the px within 11 px of either light, by which a height is measured, 0 and 5 lie on the rim, and the mended call gives the
  same 1.09 and 1.04. (MEASURED)
- **Faulty by the rim were the small lights of line 2 alone.** Laid again, line 2 is met. Lines 4 and 5 are missed by the same edge and the same chain of 10.
  So S1 stays missed for a reason that has nothing to do with the call. As a candidate it is void, as before.
- The results of half A are tests that take clauses out, and covers. No soft rim of given light is in them. (By reading)
- The kept file of S1 is of rule `arcs 1` with given light: the head refuses to go on from it, and should.

## The marks

Retouched under `under=`, twice more, and with the first step taken out again: marks, handed-in light and debts are the same in all four files, in the words of the
file and in `marks_of`. (MEASURED) What `retouch` drew itself stands under *unknown*, with its count. That is honest.

**Not carried, and nowhere told: the marks of a file that LENDS light.** A clean picture that gets a leg by `other` from a picture marked NOT CLEARED answers `[]`, and
its record does not hold the words either. (MEASURED) It was so on main, so it bars nothing. It belongs at the top of the open list, for the reason for which
the marks were built.

> Owed: `other` takes the marks and debts of the file that lends along, named as that file's; `given` says that nobody knows where its light comes from.

## The merge of main

The tree is what git makes by itself of 9d5ad11f4 and a24c540c0, to the byte: nobody's hand is in it. Main brought nothing into `retouch.py`; into `history.py` only
the new `steps`, which touches no line of the marks. (VERIFIED)

## What must be done again when main moves

- **Nothing of the rim**, as long as `retouch.py`, `cover.py`, `edges.py`, `field.py` and `outline.py` come through unchanged. A look at the names in the diff is enough.
- **The closed places** (`tb-closed-all`) change `closed.py` and `history.py`, through which every file of `retouch` is written and its marks are read: the
  sets of retouch and of the guards, and my `marks.py`.
- **The history** (`tb-history7`) changes `marks_of` for photographs, not for files, and two lines of `field.py`: the set of retouch, and `marks.py`.
- If git makes the merge without a hand in these files, I need not read again. Both lanes clash with this tree elsewhere (`compose`, `draw`, `vector`; `laid`,
  `with-a-program.py`), in places that this branch does not touch but main does. (VERIFIED today, eecf26b9b and fcf920cba)

Seen beside it and not of this branch: a cover on a TIFF with a fourth layer ends in an error of the image library and not in words of the
bench. (MEASURED on the head; `cover.py` is main's.)

## The commit 51682b6c8

**Nothing bars the merge now**, once the author's full sets are through. Read: this commit alone. Ran: `second.py` and `marks.py` of
[probes-rims](probes-rims/), all numbers in [results-second.txt](probes-rims/results-second.txt). I did not run the set of the history.

- **Bar 1 is met.** The file that main's call made with `under=` is refused in words; the turned limb without it and the cover are taken, 0 px off. (MEASURED)
- **Bar 2 is met.** Copyright, maker, date, program and resolution are the same afterwards, none lost or changed. (MEASURED) The one new tag is written at the end
  of the file, the directory once more in the order of its numbers, and the px are read back before the file gets its name. (By reading)
- **Lent light is met** in one file, through a second step and with two lenders in a chain. (MEASURED)

### Two files outside its step

- **What is written beside a photograph without a retouch is main's.** The commit changes no line that writes a record or a picture outside of `retouch.py`: one
  expression in `develop.py`, one in `history.py`, and both only read. (VERIFIED by the diff)
- **What is read:** nine kinds of record, asked by `history.marks_of` and by `marks_of` of `develop`, in main and in the head: the same but for one. The record of a
  **mix of two renders** has a line `unknown`, which main's `history.marks_of` passed over. Now it is said, on a sheet too. That is truer, and
  it is a change for files that nobody retouched. The author's record should name it. (MEASURED)
- The sets that cover it: `test-history` and `test-bench-masters` (what is written, and what a mix says), `test-bench-rule` and `test-bench-given` (`handed`),
  `test-bench-remake`, `test-bench-finish`, `test-bench-gaps` (sheets). The first two need the program: they should be among the ones that you wait for.
- **The line to hold the later merge to** is the last one of `marks_of(p)` in `develop.py`:

> `return list(dict.fromkeys(said.get('layers', []) + said.get('marks', []) + _told_beside(p.path, 'handed') + _told_beside(p.path, 'lent')))`

  and in `_record_beside` of `history.py` the three pieces `+ said.get('lent', [])`, `owed + said.get('lent_owed', [])` and `unknown=said.get('unknown', [])`. Git merges
  this head with the history lane (fcf920cba) and with the closed places (e9707cdcd) in `develop.py`, `history.py` and `retouch.py` without a clash, and all four
  pieces stand in the result. (VERIFIED today) `test_light_that_another_file_lends_brings_its_marks` goes red if the pieces of `history.py` are lost. **It does not ask
  the line in `develop.py`; no test does.** One line there would do: `develop.marks_of` of the finished file holds the lender's mark.

### Light as dark as the ground

**`given` tells it always; `other` and `twin` do not.** In my case 501 black px of the light were laid over skin. Smooth skin stands there: 1 px is the old one and none is
black. `given` says how many px were not laid, or not wholly. `other` says only that smooth light stands where no skin near by fits. Where a
patch does fit, it says nothing. (MEASURED for `given` and `other`; the last sentence by reading)

### Owed, no bar

A retouched file with lent light is **copied under another name with its record** and taken as a bare picture. That is the way out that the refusal names.

- If its first picture had no record, a further step loses the lender's words in small letters, as *toned*, from the answer of `marks_of`: they are put into `marks`, where only
  capitals count. The words in the file still say them.
- If it had one, and a second file lends light, the line `lent` stands twice in the record, and it does not read any more.

Both answers then say NOT CLEARED, so neither passes for clean. (MEASURED)

> `_say_record` takes `lent`, `lent_owed` and `unknown` out of the old record's upper part and joins them with the new ones; and it folds a record into `marks` only
> if that record does not read or is of other pixels, not whenever something is unknown. Tests: the two cases above.

## The commit 62054bb93

**Nothing bars it.** Read alone; `stale.py` and `second.py lent` ran on it ([results-stale.txt](probes-rims/results-stale.txt)). None of the author's sets was run by me.

- **No stale record speaks for a wrong picture.** A record goes along only if the hash in it is that of the first picture's bytes, all of the file and not its px alone.
  Five that should be folded were folded, and the answer is NOT CLEARED: the record of an older retouch, no hash, an empty one, a hash that stands in a
  table alone, and that of the same px in other bytes. Its own hash goes along, in capitals too. (MEASURED)
- A first picture that is written anew under its old name: a further step on the older retouch is refused, and one on the picture itself is folded. A record left under the
  new file's name: refused. (MEASURED) The older test was wider only by records that fit and hold a line `unknown`. (By reading)
- **Both cases that were owed are mended**: *toned* stays, and with a second lender the record reads and names both. (MEASURED)
- `other` tells the black px, 697 as `given` does. (MEASURED; `twin` by the author's test) **It tells them of ordinary limbs too:** 240 px for a limb that is
  named 1 px wider than it is, 303 and 580 px at 4 and 9 px. That is the rim of its mask. The sentence is true, but it will stand at most calls, and one
  that always stands is not read. Owed, no bar: say it only where such px lie further inside than the rim, or say how many do.
- The four pieces of the two readers stand after a trial merge with the history lane (2470e1efa) and the closed places (e9707cdcd), without a clash in those files. (VERIFIED)
