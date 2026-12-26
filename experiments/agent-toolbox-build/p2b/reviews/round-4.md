# Review of step P2, part b: the fourth round

Lane `tb-review-p2b`. Read: the mends of N1 to N10, the guard and the four smaller ones, from
`0798b2371` to the author's head `6afd2d289`, on the joint tree `7e3509a7a` (that head and `main`
`2b4da9a51`). Labels: MEASURED, VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. The reviewer
changed none of the author's code. All pictures and masters are made ones. Nothing was timed, no real
stack was rendered, and the installed Strehl was not started.

## Verdict

1. **May merge.** With the setting off this build gives the same settings, exports, answers and file
   names as the build before part b, byte for byte (MEASURED, below). A layer needs the setting, so
   nothing that is wrong below can reach a photograph while it is off everywhere.
2. **The setting may not go on yet for a photograph of the owner's.** O1 and O2 must be mended first.
   Each lets a layer, or its mark, be lost without a word. The whole list is at the end.
3. N1, N3, N4, N5, N6 and N7 held, each against its old probe and a new attack. N2, N8, N9 and N10 are
   closed as they were found, and each has a way past it: O2, O1, O4 and O5.

The merges are clean, by `git merge` and by `git merge-tree`. `main` moved to `0cfb88ac1` during the
review (thread limits at the head of Python files). That merge is clean too, and was not tested here.

## What is wrong, in order of weight

The new probes are `round-4-window-probes.rs`, `round-4-desk.py` and `round-4-guard.py`. What was
printed is in `results-4.txt`.

### O1. A gain map file shows the drawn light and calls it left out (N8; MEASURED, r8)

One file for SDR and HDR has two pictures in it. `avif-gainmap.rs` makes the base with `hdr: false`, so
a layer after the curve is in it, and the base is what most programs show. But `ExportSettings::marked`
asks `layer_marks(self.hdr)`, and `hdr` is true for such a file. So:

- the file does not have the mark (`Marked by Strehl` is not in its bytes);
- the record beside it says `layers_left_out`, and so do the answer and the window;
- the base with the layer and without it differ, so the light is there.

The gain map is offered by default. This is the one export where a mark is lost and the words say the
opposite of the picture. The mend: a layer after the curve counts as left out only for
`hdr && !gain_map`, and the sentence for a gain map says that the HDR half does not have it. The same
question stands in `development-job.rs`, `app-photo-history.rs`, `export-station.rs` and `app-agent.rs`.

### O2. A window with the setting off exports without the layer, unsaid (N2; MEASURED, r2 and part c)

This build is open on a photograph, its setting off. Another program lays a layer. The settings file has
number 2 at once. The window then:

- exports without the layer, with no word in the answer, the window or the file;
- after a slider says that the settings file changed and was not saved (good), and still exports without
  the layer, with no word in the answer.

`refuse_unread_settings` asks only what was found **at the opening**. Opened after the layer was laid,
the same build refuses in words (MEASURED). The guard does not help: the word in the library stays when
the setting is switched off again. The mend: an export with the setting off looks at the settings file
as the save does, and refuses where the file has number 2 and is not the one that was read.

With the setting on, a window takes a layer in at its next look. An export in the moment before that is
without it and unsaid (r2b: no refusal, no layer in the job). That moment is short, but an agent that
lays a layer from outside and asks the desktop at once for an export can hit it. ARGUED: the same look
at the file mends both.

### O3. What the guard does, and what nothing enforces (MEASURED, part b and `round-4-guard.py`)

It holds where it was meant to: no word, a word that says 1, a nearer folder that says 1, half a file,
`"2"` as text, 2.0, -2, a list, an empty file: each is refused. Three things to know:

- **Nothing enforces "the setting stays off there".** One start of this build in a library with the
  setting on writes the word, and it never goes away. An older desktop on that library afterwards
  exported without the layer and wrote number 1 over it, both unsaid. That is the author's stated limit,
  and it is stated rightly. For the owner's library it means: the word may not come there before the
  installed desktop is one that keeps number 2, and going back to an older install needs the layers
  switched off first and the word removed by hand.
- **The word also goes into the photograph's own folder** where that is not in the desktop's library. So
  a trial desktop with a scratch library, opened with the setting on at one real photograph, unlocks
  `layer` for exactly that photograph, while the installed desktop is an older one. The page of `layer`
  names the library's root only. This is the likeliest way to break the rule without wanting to.
  A trial goes on a copy of the photograph.
- `BENCH_STORE` set to a folder **above** a library exempts that library. ARGUED: a mistake of one who
  sets it, and rare. A word in the README is enough.

### O4. The linear master is gone, and an agent may export what is left (N9; MEASURED, r9)

Another `master.tiff` stops the history now, also when it is swapped under an open window (r9b). When
`master.tiff` is only gone, the window develops the toned photograph under steps that were made on
linear light. The history says so in `noticed`, and an agent's export is allowed with no word in the
answer. The build before part b does the same without the word, so this is no step back. Before the
setting goes on: refuse an agent's export there, or say it in the answer. Until then nobody deletes the
`master.tiff` of a photograph that has a history.

### O5. Smaller

- **N10.** A refused archive leaves nothing when the picture's or the settings' name is taken, and
  another's folder and pixels stay (r10). When the name of a side file is taken (Relief, plate, ground
  spots), the archive is called failed and its picture, settings and pixels stay. So it was before
  part b, but for the pixels.
- **The older scripts.** `layered.refuse` looks for settings under the picture's own stem. Beside
  `result.strehl-edits.json`, `result.tiff` is refused and its `master.tiff` is not, so `deliver.py`
  still writes that one without its layers. `test_the_older_scripts_...` gives both the same stem.
- **The README, "Does the black key see it?" (about line 421)** still says that a layer before the key
  cannot light the ground. Line 465 says that this was wrong. The first should go.
- **The page of `layer`** does not say what silence means: nothing there was pure black before, so
  nothing was compared. A ground of 1 in 65535 gives the same silence.
- `docs/desktop-control.md`: "An HDR file has no layer that lies after the curve" is wrong for a gain
  map file (O1).

## Each finding of the third round

"Old" is the reviewer's own probe of round 3 on this tree. All 59 probes of rounds 2 to 4 and the
author's copies ran in one go: 53 passed. Two of the six that failed ask for what the author mended in
another way: `b3` does not look at the version's status, which has the words, and `g1` wants an unlit
ground where the step now says how much it lights. The other four are r2, r8, r9 and r10.

| | Old | The new attack | Result |
| --- | --- | --- | --- |
| N1 | held | settings of number 2 with no layer in them, by `set_develop`, setting off (r1) | held: refused, the file keeps number 1 |
| N2 | held | the setting off in a window that is open (r2); an export at once (r2b); laid and taken back (r2c) | r2c held: the file is as before; the others O2 |
| Guard | new | other forms of the word, folders above and below, an older desktop afterwards | held as meant; O3 |
| N3 | held | 0.002, 0.02 and 0.3 in both places, and strength 0.01, each against the file itself | held: every number that the call says is the file's |
| N4 | held | three merges, back over two, the first record beside the linear copy, then deleted (r4) | held: refused, with the mark |
| N5 | held | by hand: no word, a space, capitals, `captured` as the second word, strength 7 and -1 | held: none is laid |
| N6 | held | three layers in one file, one good, one with an unknown word, one without pixels | held: one stands, two are named |
| N7 | held | a version from before the layer, brought back while it is on (r7) | held: it stays, and the status says so |
| N8 | held | a gain map file (r8) | **O1** |
| N9 | held | swapped under an open window (r9b); gone (r9) | r9b held; O4 |
| N10 | held | the settings' name taken, another's folder there; a side file's name taken (r10) | the first held; O5 |
| `develop` after `layer` | held | at once, no desktop between | held, with the mark in the record |
| `after='curve'` base, the example | held | the page followed cold | held |
| `preview` | held (s4) | none | held |
| Older scripts | held (author's) | the linear master beside the photograph | O5 |

**N3, the sentences.** At 0.02 on pure black the file has 85.8 of 255 before the curve and 5.1 after
it. The page says 86 and 5. 0.3 gives 254.9 and 76.5. 0.002 before the curve gives 0, and the call
says that the pixels stay black. The margin of 64 pixels round the mask is enough: the key reads 17
pixels round about at a long edge of 9504 (DERIVED from its two constants), and would pass 64 only
beyond 35 000.

## The setting off

`round-4-desk.py`, part a: 24 commands in a running desktop (sliders, a region with its own slider, a
key area, a ground spot, Relief, undo and redo, a version saved and brought back) and four exports
(PNG, TIFF in Display P3, JPEG, AVIF), in the build before part b and in this one. The same answers
and settings after each command, and 7 files the same, byte for byte. No `strehl-keeps.json` is
written. **It can fail:** with one slider 0.5 off, five of the seven files differ. With the setting
on, the files differ and the word appears. `place_plate` and `switch_step` were refused in both
builds, so Crop was not compared.

## Pages, first screen, register

- The page of `layer` against the code: right but for O3 and O5. `merged_again`, `stack` and
  `docs/desktop-control.md`: right but for O5.
- The first screen has 45 lines.
- `check-defaults.py`: 0 undeclared. It ends with 1 for the old reason, one quality switch that is off
  (`STREHL_RESTORE`; not of this lane).

## Suites on the joint tree

The desktop's tests were built here from the joint tree. The bench's suites and the running desktops
used copies of the author's own programs: the Rust source of the two trees is the same but for one
line of `switches.toml`. `round-3-files.py` and `round-4-guard.py`
ran again with the history program built here.

| Suite | Result (MEASURED) |
| --- | --- |
| `strehl-ui --bins`, all, without the reviewer's probes | 2219 passed, 0 failed, 67 ignored |
| `strehl-edit`, all | 424 passed, 0 failed, 5 ignored |
| `test-history.py` (with programs of formats 1 and 2 from before) | 39 passed |
| `test-history-file.py` (with one of format 1) | 8 passed |
| `test-bench.py` | 23 passed |
| `test-bench-finish.py` | 10 passed, 1 skipped (`BENCH_JOINED` names no window) |
| `test-bench-p1.py` | 47 of 48; see below |
| `test-help.py Pages` | 22 passed |
| `round-3-files.py`, with the round's new attacks | 0 fail |

In `test-bench-p1.py` `test_a_lock_that_is_no_longer_ones_own_is_left_alone` failed with the PC at 98
% load: it waits 3 seconds for a program to start. Alone it passed twice. It is not of this lane.

## Before the setting goes on for a photograph of the owner's

1. O1 and O2 are mended and read.
2. The **installed** desktop is a build with this code, and every older copy, shortcut and trial build
   is no longer started on that library.
3. `STREHL_EDIT_HISTORY=on` is set for both: where the installed desktop starts, and where the bench
   runs. Never for one alone.
4. Only then is the library opened with it, which writes `strehl-keeps.json`. Until then no desktop
   with the setting on opens a photograph of the owner's, also not with a scratch library (O3).
5. The first trial is on a copy of one photograph in a folder of its own, with its settings, its
   `master.tiff` and the records beside it. Then one real photograph, with its settings file copied
   away first.
6. That photograph's `master.tiff` stays where it is (O4).
7. Every layer's ground is measured by the call, and "was not measured" counts as not done. The owner's
   ground is pure black.
8. The way back is known: to install an older build, first take the layers off by their steps, look that
   the settings say number 1, and remove `strehl-keeps.json`.
9. For a default, or for more than a trial: the smoothness and the time of a layer on a photograph of
   60 MP (rule 51), which nobody has measured. The largest so far has 6 MP.

## Not done, and limits

- `test-help.py` was not run whole: the root runs it on `main` at each merge.
- Clippy was not run here. The author's run was on the same source.
- `test-bench-finish.py` starts `strehl`, and it ran here without the card's lock. That was a mistake.
- A process that ends between the settings file and the line of a layer was not tried: the file would
  have number 2 and a layer that no step names (ARGUED).
- The gain map was read by its two halves as the encoder gets them and by the bytes of the file, not
  in another program.
