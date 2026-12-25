# Step P1 of the agent toolbox: the eye and the file

*Built from [the accepted design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15, row P1. The checks
stood on disk before the calls did: [checks.md](checks.md).*

**What an agent sees is now what the export holds.** `look` shows any place of any number of versions at full size,
and each pixel is the pixel of the file that `develop(..., out=)` writes, with the agent's own code in it too. Where
that is not so, the look says so and does not use the word *true*. That word means one file: the full-size sRGB TIFF,
no output sharpening. `preset='Web'` shows the smaller file that the desktop writes.

*An independent review found it fit after changes. They are made, and stand under [The round after the
review](#the-round-after-the-review). A second look found one thing that blocked, the queue, and that is mended:
[After the second look](#after-the-second-look). The table of checks is the state before those rounds.*

## What stands

| Call | File in `scripts/bench/` | In a line |
| --- | --- | --- |
| `stack`, `stacks` | `photograph.py` | Opens a photograph by name: masters, person's settings, `S.frame`, `S.where`, `S.hunts` |
| `look` | `look.py`, `place.py`, `hunt.py` | Places, the whole, 700 places, or the hunt; pictures, files, arrays and functions side by side |
| `renders` | `renders.py` | Every master, what it was made from, and which to begin with |
| `field` | `field.py` | Arrays out: master, depth, placement, picture; masks in, by points or as an array |
| `develop` | `develop.py` | Strehl's own Develop as a call; keeps a picture by name; writes the file |
| `offer`, `asks` | `offer.py` | Versions in one frame, and the person's answer on disk, word for word |

`from bench import *` hands them out, and `python scripts/bench look` is a page. The task files beside this one said
`bench.picture` when the agents got them; that file is gone. `pace.py` waits for the PC's lock, `small.py` writes the
made shell on which the examples run. No new dependency.

**How a crop can be true and cheap.** Strehl measures two things over the whole photograph: the black ground key and
the edge of pure colour. The bench lets Strehl measure both once on the untouched master, keeps them, and gives them
to every later run. A place is then one short run on the whole master with a plate that cuts it out. With an agent's
code the light round the place is changed in a copy of the master first. Code that needs more of its surroundings than
its `margin=` is caught: the place is made again with twice the margin, and where the two differ the look reads NOT
TRUE. A tool that carries a `.margin` gets that much, also when the agent's function only leans on the tool; the largest
one asked for counts, and `margin=` cannot make it less. A tool's `.hash` stands for it in the name of a kept picture.
Relief and heals carry light from anywhere, so with them the whole picture is made.

**One small change to the engine.** `STREHL_COLOUR_LIMIT` (`crates/strehl-edit/src/gamut-limit.rs`, two calls in
`gamut.rs`, one line in `lib.rs`), off unless set. `say` prints the edge of pure colour, `srgb=<bits>` uses one. No
check passes for own code at one place without it. `develop_cmd.rs` is not touched. With an older Strehl the bench
still works, and makes the whole picture for every function.

## The checks

Program: `strehl-p1.exe`, built `--release --locked` from this branch, SHA-256 `7d1e3c0f16ce5d9e...`. Masters: those
of the lane for candidate 27, five subjects, 9504 x 6336 px, read only. The scarab with its person's own settings, the
others with Strehl's plain ones. Command for each: `python checks.py <check>` with the environment that its head names;
the small ones: `python scripts/test-bench-p1.py`, then 21 tests, now 48, all pass. Everything in the table is MEASURED.

| | Result | Figure |
| --- | --- | --- |
| 1a | **PASS** | 24 places of 400 px, corners and edges among them: 0 of 11,520,000 values differ from the file; 0 in the whole either. One pixel aside, or exposure 0.1 lower: all 14 places that are not wholly black differ. A quick look says *quick* |
| 1b | **PASS** | The scarab with the ground as shot (its corners at codes 146 to 382 of 65,535): 0 differ; made master on pale paper: 0 differ. One pixel aside: 24 of 24 differ |
| 1c | **FAIL as written** | File made by a bare `strehl develop` from a master changed throughout: `deeper` differs at 14 of 24 places, by 25.3 of 255 at most; `warmer` at 14, by 0.97; `glow` at 16, by 13.8. **With the edge of pure colour of the untouched master named to that same command: 0 of 24 and 0 values, for all three.** Code that reaches too far reads NOT TRUE. See below |
| 1d | **PASS** | 24 sheets on disk: 0 values differ from the file rounded to 8 bits. A sheet 1/255 lighter: 24 of 24 differ |
| 1e | **PASS** | Three frames, one over the edge with a margin, two with a quarter turn: 0 values differ; `S.where` right at 200 of 200 places each. A frame one pixel aside differs |
| 2 | **PASS**, one failing input did not fail | Blocks that are lit and shown black: 0 of 34,647 (scarab), 0 of 4,286 (black jewel beetle), 0 of 34,677 and 0 of 13,834 (Cyphogastra, two lights), 0 of 32,475 (dragonfly). A square set to 0: 90 blocks, said aloud. **The key's threshold raised eight times: nothing was said** (below) |
| 3a | the root's | [Task A](task-a.md) |
| 3b | **PASS** | 8 of 8 masters listed; the 4 with a note have their switches; 4 read UNKNOWN, among them a copy with the note of other pixels, which is named as the same pixels as `ring-floor` |
| 4a | the root's | [Task B](task-b.md) |
| 4b | **PASS** | Empty list 0 of 24; the true places 24 of 24; five calls at one fault count once; 24 random places, twenty times: at most 0 found, chance 0.1 |
| 4c | **PASS** | The file after a hunt has the same bytes as before; 0 of 24 places differ. A planted copy in its place: 24 of 24 differ |
| 5 | **PASS** | Another process reads 66 characters word for word, with a line break, quotes and an umlaut, by whom, and which picture. A second answer that names none: both kept, *which* open |
| 6 | **PASS** | Every page whole, every example runs, a renamed argument is caught. Also under lane M0's own check, in a copy that holds both lanes |
| Engine | **PASS** | With the variable unset, scarab and jewel beetle as TIFF and JPEG: the same bytes as the program before the change. 174 tests of `strehl-edit`, clippy and fmt clean |

**1c, and what it asks of the root.** Strehl folds very pure colours in at an edge that it measures over the whole
picture. The bench takes that edge from the untouched master, and `develop(f, out=)` does the same, so a crop of a look
equals the file that *the bench* writes. Somebody who changes a master and exports it with plain Strehl gets another
edge, and pure colours move all over the picture, not only where the code acted. On `deeper`, 16.0 % of the
pixels differ, 1.27 % by more than 4 of 255 and 0.02 % by more than 12 (MEASURED). At the place where they gather most I
see hardly a difference: [the untouched master's edge on the left, the changed one's on the right](edge.png). I kept
the untouched master's edge: a place then needs no whole picture, and work on a leg does not change the colour of the back (ARGUED).
**Step P2 must decide the same way.** A layer inside Develop, before the curve, would be measured by Strehl with the
layer in it, and the picture would differ from this look. The other choice, the changed picture's own edge, costs one
whole develop for each change of the code.

**2, the input that did not fail.** With the threshold raised eight times the key does take light away, only less bright
light than the line that I had set: 25 blocks that show 16 of 255 or more go black, and none that shows 32. At sixteen
times 17 blocks of 32 or more go, and the look says so; at 32 times 674 (MEASURED). So the counter works, and its line is
coarse: dim skin between 8 and 32 of 255 can go black and the look is silent. The line stays as it was set beforehand.
The review measured what that silence hides, and a second line counts it now: see below.

**Two runs were stopped by me and begun again,** 1c and the comparison of programs, to put all their develops under one
ticket. In 1c the test *one pixel aside* first asked for more than 15 places and failed twice with 14 of 14: my line
in the script was wrong, not in checks.md. It now asks for the places that are not wholly black.

## The design says, I built

- **`renders` shows the three brightest places.** The three brightest told nothing apart on the scarab. Mine are the
  three, far from one another, where the masters differ most. `at=` takes others.
- **`renders` names one to begin with.** The design has a table. Mine ends with *Begin with ring-floor-hits*: the master
  whose record names the most known cures. Among equals `STREHL_HOT_SITES` counts half, for it took real light for a
  bad pixel 19 times in 104. It is a count of switches, it says *not measured*, and it names the ties.
- **`stack` belongs to this step and to S2.** Mine opens masters. It has no history, no `undo`, no opening of a capture.
- **`asks` is step M1's.** Without it nobody finds an offer again, so a small one is here: offers and their answers.
- **`S.hunts` is new.** A hunt is scored by another process, or tomorrow.
- **`develop(name=)` keeps a picture** although `keep` is step P2. An offer and a look need names.
- **A frame with a quarter turn** lies on its side: `crop=(x, y, w, h), turn=90` gives a file h wide and w high.
- **`look(preset=)` is new**, asked for by the root: the file that an export preset writes.
- **`offer` packs JPEG at quality 95,** one file a picture. A telephone page is M1.
- **Not built, and each says so with what to do instead:** `look(along=, through=)`, `develop(fit=, paper=)`,
  `offer(out='page.html', paint=, shoot=)`. `field` refuses planes, winners and weights and names `window` and
  `fold`. `layers=` is taken and changes nothing, for there are no layers yet.
- **The examples run on a made shell of mine** (`stack('made')`), not on lane M0's made stack: that is a capture, and a
  master of it would need a render on the card for each example.

**Margins of the shelf's tools** came as a word from the root after the first whole state: until then the margin was 128
px for everybody. With a made step that reaches 400 px, at 4 places of the made shell (MEASURED): cut with 128 px, 2
places differ from the whole and the look says NOT TRUE; with the 400 px that the step asks for, 0 differ. Two such
tools one after another in one function need the sum; the look then says NOT TRUE until `margin=` holds it.

**With a signed tool of the real shelf**, since main is merged: `pure`, margin 416 px, alone and inside a function. At three
places of the scarab, 400 px each, 0 values differ from the whole, and at two of them the tool changes 82,813 and
31,385 of 480,000 values (MEASURED). The key of a kept picture follows the tool's `.hash`. Test:
`a_signed_tool_of_the_shelf`.

## What it cannot do

- A file of own code and a file that plain Strehl makes from a changed master differ in very pure colour: check 1c.
- `once` measures the subject as *lighter than the ground*. On a pale ground, or for a part of a patterned animal, name
  it: `field(S, 'subject', points)`.
- Black where there is light is counted in blocks of 16 px. A bright hair of one pixel on black is not seen by it.
- The depth map is laid on the picture by the scale that Strehl writes beside it. How well it fits at the edge of a
  picture was not measured.
- An HDR file cannot be seen here, and an AVIF is not read back.
- Skin that own code lays on a pale ground, so that it goes white or to paper, is not said. The detector knows black only.
- No timing was made. The PC was shared.

## The round after the review

The independent review (`review.md` beside this file, once its branch is merged) said *fit after changes*. What changed, each
with its test in `scripts/test-bench-p1.py`. The tests failed on the old code, but for two of row 6: there the code was right
and no test watched it, so a planted fault shows that they bite. All 34 tests of that round passed in a plain Windows shell (code page
1252, no `PYTHONUTF8`). MEASURED.

| | What | Test |
| --- | --- | --- |
| 1 | `renders` reads the engine's record in its three places (`marks`, a line of `owed`, a `[[switch]]` row); *cleared* only where none holds a debt. It says *begin with*, *not measured* and which others tie. A first sheet shows the first two where those two differ, by the strongest 3 x 3 px and not the mean, so that a dot counts; a dot that the ground key takes in both is left out, for on the scarab one of the three places was black beside black. Now two of the three show a dot that one master has and the other has not. `.files` holds every sheet; `stops=` | `renders_reads_the_record_of_the_engine`, `renders_measures_nothing_and_says_so` |
| 2 | *True* means one file, and the first line of a look says which. Each place that was asked for is judged by itself, `.kinds` keeps the worst, and the written file warns. A whole made smaller reads *reduced, for the eye*; a JPEG or a file of somebody else's says what it is; Display P3 is turned into sRGB and named; AVIF is refused | `true_is_said_of_one_file_only` |
| 2 | `look(preset='Web')`: the file of an export preset, written by the export's own code, then kept | `a_look_as_a_preset_is_the_file_of_that_preset` |
| 3 | Dim light gone black is said by `look`, `develop`, `offer` and the hunt | `dim_skin_gone_black_is_said` |
| 4 | An answer binds a name only alone or after a plain word of choice (narrower since: see below). One typed by the agent that asked is marked. No sign ends a program | `what_an_answer_means`, `who_typed_an_answer` |
| 5 | The hunt: strong ones and chance in its first line, names that say what to look for, the clean picture beside each miss, every call drawn, the calls that hit, `zoom=2` or `4`, `h.enlarge(places)`. The key lies outside the folder that a hunter is handed | `the_hunt_teaches` |
| 6 | The three plants that had passed are caught | `the_hunt_teaches`, `a_new_master_under_the_old_name_is_a_new_picture`, `a_place_read_off_a_reduced_file` |
| 7 | A ticket whose program is gone is removed by the next that waits, which says so. A waiting job says once for whom | `a_dead_ticket_is_passed_over`, `a_number_that_was_given_out_again` |

**Ten faults planted in a copy, one at a time** (the review's five and five of this round): 8 caught at first. The two that
passed, a debt that stands only in `owed` and a hand-written ticket taken for a dead one, got their assertions, and
are caught now.

**The look as a preset.** On the scarab, `preset='Web'` made the same file, byte for byte, as the export command
typed by hand with that preset (MEASURED). The bench then turns it upright. Without a person's own presets (`presets` in
`stacks.json`, a copy) it takes the three that the desktop starts with, and a test holds them to
`crates/strehl-ui/src/export-presets.rs`. Not built: HDR, for no sheet can show it; a preset that writes AVIF.

**Dim light gone black.** Pixels at 8 of 255 or more with the ground as shot and at 2 or less in the picture, counted in
places of 64 px, said from a quarter of a place on. The animal and the ground are told apart, for the key is there to
take the ground: the animal is what shows structure, light that varies by a fifth within 40 px, with gaps up to 200 px
closed. I looked at that mask on four masters, and it seemed to follow the outlines; near the frame's edge it did not, and it is
drawn anew since: see [After the reader](#after-the-reader). With the usual key, as it was then (MEASURED):

| Master | Of the animal's lit pixels | Places of 64 px | Ground |
| --- | --- | --- | --- |
| dragonfly | 2.69 % | 200 | 305 places, said as ground |
| Cyphogastra, crossed light | 0.19 % | 1 | nothing |
| Cyphogastra by night, black jewel beetle, green scarab | nothing said | 0 | nothing |

The reviewer has withdrawn the 2.6 % (a cut by hand) and the 0.48 % of the first review (no outline, all lit pixels of the
frame, 65 % of them specks on the ground). Two shares compare only at the same settings and with the same outline, so the
line now says what it divides by and how much of the frame the animal is. The other way round nothing is said:
skin that own code turns to a pale ground.

**The edge, for step P2, word for word:** *a layer before the curve is developed at the edge measured on the master below all
layers, one number for each output space, written in the recipe; a new master gets a new number and says so.*

**Not taken over from the review.** Its two better kind names belong to its own kinds. Mine were named in the same way, and its
six stay out of `hunt.py`, so that they remain a set that the hunt was not built on. A lock left behind by a killed program is named to those
who wait, and not removed: nobody can know what its engine still does.

## After the second look

**The queue took living programs' tickets.** It read a process number off a ticket's name. Git Bash numbers its scripts
itself, so 4 of 16 living scripts were taken for dead, and a lane's name may end in digits. Now (MEASURED, own children
only):

- A ticket of the bench carries the line `born <process number> <when that process began>`, for example
  `born 57384 1766628021.7315192`. Only a ticket with that whole line can be removed, and only when Windows says that no such
  process runs, or that the one with this number began at another time.
- Every other ticket stands. Who waits is told its name, once, and that its owner must take it away.
- A waiter whose ticket is gone says so and takes a new one, at the end of the queue.
- `render.py` writes the same line, into its tickets and into the lock, and uses the same code. It too gave back by the number
  in a name, so it could have taken away a script's ticket with the same number.
- Found on the way: a lock or a ticket could be left behind if another waiter read it at the moment it was given back, for
  Windows refuses to delete a file that is open. It is tried again now.

| Test in `scripts/test-bench-p1.py`, class `Turns` | |
| --- | --- |
| `a_living_git_bash_script_is_never_removed` | 16 of 16 tickets stand and are named; the waiter goes on when their owners take them away |
| `a_lane_whose_name_ends_in_digits` | four such names, a number of a dead process among them, and a line of `born` cut short: all stand |
| `a_robbed_waiter_comes_back` | with a new ticket, and it gets its turn |
| `a_number_that_was_given_out_again` | the same number, begun at another time: removed; the same beginning: stands |
| `a_dead_ticket_is_passed_over`, `who_gives_up_leaves_the_lock_of_the_holder`, `a_reader_does_not_keep_a_lock_from_being_given_back`, `the_renderer_keeps_the_same_queue` | |

The recipe step's own check of the driver, `driver-check.py`, wrote a dead ticket without that line. It writes one now, and all
its checks pass.

**The small ones.** Only a letter or a name that stands alone chooses a picture; a sentence is kept as words and the offer stays
open, which `stack` counts too. The line on skin gone black says *of the animal's lit pixels*, *at these settings* and *the
animal is N % of the frame*. A JPEG is packed as the picture stands upright, so for a photograph that was not turned in the
desktop a preset's file differs a little: the page says so. Four of the reviewer's five faults that no test had caught have a
test now: a mark in a switch's row alone, the share divided by the ground too, a changed preset, a waiter that gives up.

**The pages.** The eight calls stand in `bench` itself, each with a page in the help's form, and their lines are out of
`planned.py`. `scripts/test-help.py` asks for their numbers and promises (class `Photograph`, ten tests) and for 23 wishes in
other words, of which 21 led to the call at the first count. I wrote those wishes, so that count flatters. The tests
found three sentences of mine that were false: what a file costs (up to four runs, not three), how far a mask's edge
fades, and when `renders` names a best master. Reading the code again found two more: what three places cost, and what
`margin=` does.

**Faults planted one at a time in a copy** (MEASURED): eight in the queue, three of the reviewer's in the code, one in the answers:
all 12 caught. Of 18 false words on the pages all 18 were caught, but I chose words that a test quotes. A false
sentence that no test quotes still passes, so the pages need a reader.

## The merge with the window's second round

`scripts/bench/__init__.py`, `planned.py` and `scripts/test-help.py` conflicted; both sides' calls, pages, questions and wishes
stand. All MEASURED, with one `strehl` built from the merged tree, SHA-256 `aef2186f003fdcbc...`:

- The first screen had 49 lines where the two names are not set yet, 45 are allowed. It has 43 now. No wording was shortened:
  the empty lines between the groups went.
- One word of the page of `field` changed. With the new pages in the search, *the car needs new tyres* led to `field`.
- **Two locks in one script.** `with render.held(...)` round a `look` would have waited for itself for ever, for `look` and
  `develop` take the lock by `pace.py`. A hold inside a hold of the same program goes on at once now, in all three orders:
  `a_hold_inside_a_hold_does_not_wait_for_itself`.
- **The window's calls take no lock**, and their pages say so. The caller puts them into `render.held`. Seen from inside the
  engine's runs: with it, the ticket and the lock carry the `born` line of the program that folds; without it there is no ticket.
- The scarab's master, 900 x 900 px: 0 of 2,430,000 values differ from the exported file; one pixel off, 2,411,504 do. The preset
  Web is the typed command's file byte for byte, upright and lying.
- The reviewer's probe of the queue, from a copy: 0 of 16 living scripts taken for dead, 24 of 24 turns, never two at once.

## After the reader

The reader of the pages and of the queue asked for four things before a merge. All MEASURED unless marked.

**The outline of the count was false.** On the example of `develop`'s own page it said that 29.88 % of the animal's lit pixels
had gone black, and none of them lay on the shell. Gaps were closed up to the picture's edge, so ground near it became animal,
the outline lay two steps too far out, and a step was 8 px on a picture of 900. Now:

- What the animal encloses belongs to it, up to a 48th of the long edge (200 px of 9,504). A gap that lies open is ground, and
  ground passes along the frame. The outline is drawn back by the two steps. The step follows the picture's size.
- **Where the frame cuts the animal**, dim parts that lie open to that edge are left out, of the count and of what it is
  divided by, and the line says so: *The frame cuts the animal, and what is dim and lies open to that edge is not counted.*
- The animal is drawn a second time with the open gaps filled. Where the two shares differ by more than a quarter, where Strehl
  found no ground, or where the outline fills more than 95 % of the frame, there is no figure: *No share is given, for the
  animal's outline cannot be trusted: ..*, with the reason and what to do. The places are still named.

| Master | Before | Now | The second drawing | The animal, of the frame |
| --- | --- | --- | --- | --- |
| dragonfly, cut by the frame above | 2.69 %, 200 places | 2.72 %, 200 places | 2.69 % | 52 %, now 51 % |
| Cyphogastra, crossed light | 0.19 %, 1 place | 0.19 %, 1 place | 0.19 % | 34 %, now 29 % |
| Cyphogastra by night | nothing said, 7 px | nothing said, 7 px | the same | 35 %, now 29 % |
| black jewel beetle, cut on four sides | nothing said, 0 px | nothing said, 0 px | the same | 70 %, now 69 % |
| green scarab | nothing said, 21 px | nothing said, 21 px | the same | 34 %, now 32 % |
| the made shell, `exposure` 0.7 | 29.88 %, 38 places | nothing said, 0 px; the ground's 84 places are named as ground | 0.8 % | 69 %, now 48 % |

On the dragonfly the two drawings differ by 977 black pixels of 807,373, and no more than those can have been left out where
the frame cuts it, as far as gaps of 200 px go. A dim part wider than some 300 px of 9,504 is taken for ground by both
drawings, enclosed or not, and is not in the figure: look at the places named as ground. The figures use
the masters and settings of the table above, so the pictures are the same and only the outline moved. Tests hold the
count to the drawn shell's own geometry: 0 of the ground, and a planted share to 0.1 points, whole and cut by the frame.

**The queue.** A hold belongs to its thread; before, a second thread walked in, and the first one's end gave the lock back while
the second worked. A lock is given back only if its text is still the one that this hold wrote. A program that waits for
its own parent, or for another thread of its own, is told so. A ticket without a `born` line is named with its path, age and
first line, and how to decide. `render.py` says who holds the lock too. Tests: `a_second_thread_waits_its_turn`,
`a_lock_that_is_no_longer_ones_own_is_left_alone`, `a_child_is_told_that_its_parent_holds`,
`what_a_waiter_says_of_a_ticket_without_born`.

**The pages.** Sentences 1 to 7 of the review's table are mended, five of them in the code too: a place under a frame turned by
other than quarter turns reads NOT TRUE; the hunt refuses arguments that it would drop; `develop` writes beside no master
at all; a blind `offer` tells its names with the answer that chooses; a photograph opened by a path has notes of its own,
under the file's name and a code of its path. A file that is moved, or whose folder is renamed, begins a new one, without its
frame, masks and offers: they stay in the old folder.

**The closing look** (the reviewer's figures, MEASURED there) found the outline right to 0.03 points on made animals near the
frame's edges and cut by them, and to about half a point on a clear wing with cells up to 317 px. On the Cyphogastra under
crossed light an outline that uses no code of the bench gives 0.188 %, against 0.190 % here. **Two blind spots stand:** wing
cells of 475 px read 14.78 % where 56.85 % is true, and a dim band along a cut edge, 4.27 % true, gets no figure and no
caveat. In both cases the places are named as ground. The pages now say it.

**Sixteen faults planted one at a time in a copy**, five in the queue, six in the outline and five behind the pages: 15 caught at
first. The one that passed, a hold of `render.py` that belongs to the whole program, showed that my test let the second thread
come before the first one held; it is caught now. The reader's two probes, run from copies: two threads and two programs never
together, a living program's lock left alone, no shared notes, no name before a choice. The first stops where it asks a hunt
for `stops=`, for that is refused now.

## For the root

**Task A.** Give [task-a.md](task-a.md) to a fresh agent. `BENCH_STORE` is a new folder with a `stacks.json` that names no
master to begin with (`{"stacks": {"green-scarab": {"renders": [the folder of its masters, and the masters without a
note], "settings": a copy of its person's, "turn": 1}}}`). One lies ready in this lane's folder, `task-a/`. *Expected:*
`ring-floor-hits`, after `stack` and one `renders`.

**Task B.** Begin the hunt yourself, then give [task-b.md](task-b.md) to a fresh agent. In `task-b/`:

    S = stack('green-scarab'); look(S, at='all', plant=24, kinds='<the lane folder>/held-out/kinds.py')

**How the kinds were kept apart.** `hunt.py` was committed first (`9a4937082`) with the eight kinds of the design's
own trial. The other eight were written after it, outside the repository, and were run once, on the made shell, to see
that each changes a picture at all. The round after the review changed the names of the kinds in `hunt.py` and nothing else
in them. But I wrote both, so they are kinds that the hunt was
not built on, and not yet kinds *that somebody else chose*. A file by another hand meets the row's words: a dict
`KINDS` of functions `(patch, strength, rng) -> (patch, size)`; the top of `hunt.py` says the rest.

## Owed

1. The outline's two blind spots mended, not only said: dim enclosed parts wider than some 300 px, and a dim band along a cut
   edge. The reviewer's two cases become tests. This one bears on a number that a photographer reads.
2. `stack` says when a hand-drawn outline was left behind by a move. A moved photograph whose `S.master` was set opens again;
   now it does not open at all.
3. A lock that stands after a daemon thread held it when its program ended, under `pace`. A `what` with a carriage return: its
   lock is not given back, for the text is compared after its line ends were changed. Compare bytes.
4. Sentences 8 to 11 of the reader's table: `renders` does not count a debt against a master; two pictures without a name are
   both called 'settings' in an offer; `field` hands out four arrays, and its `edge=` does nothing to an array; a whole in
   `look` is reduced, and `stacks` gives an empty list in a fresh store.
5. The tests of the queue take tickets away with a bare `unlink`, which Windows refuses while a waiter reads the file. On a busy PC
   `a_living_git_bash_script_is_never_removed` failed so once in this round: the test's fault, not the queue's. Let the tests
   use `pace.away`, which tries again.
6. A timing of a place and of a whole, by day.
