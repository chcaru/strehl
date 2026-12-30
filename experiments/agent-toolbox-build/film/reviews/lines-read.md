CHANGE THESE: A, B, C, D, E, F, H, I, J, L; ADD M, N, O, P, R, S; G and K stand

# The lines for films and pages, read before anything is run

Read: `lines.md` at e856fe4f3 on `impl/tb-film`, on main 2e07d6ec9. Each change is worded to be
pasted. The numbers that I propose are ARGUED. The author may change one before the first run and
say why, not after. One thing was run: eleven made pages in Edge, by
[hidden-links.py](probes/hidden-links.py).

**What is good.** The checker is a script of its own, nearly every line has a plant, and the first
probe is told openly. What is missing falls into five groups:

1. **The screen** is measured in C and F, but the page is never compared with `look`, and in F the
   page is asked what it shows. The hand must be the reference.
2. **The stated loss has no ceiling.** A page that states a loss of 50 codes passes F, and a film
   that is a blur passes B.
3. **The time line has no line at all.** Neither has a frame of a wrong size, nor an unlisted
   picture.
4. **The record** is checked against the frame, never against what was asked for, and nobody makes a
   film again from it.
5. **"No worse"** is not asked of the studies' new films.

## The lines that change

- **A.** The record can be wrong together with the frame: x and y exchanged in both passes. Paste:
  *"What was asked for is written down before the call, and the record says the same. In ten planes
  a point is planted at the place asked for, and it lies in the middle of the frame."* The 20 plants
  alter only four entries. Paste: *"Every entry of the record is altered once. An entry that no
  check notices is listed in the record as not checked."* The line ends before the file. Paste: *"40
  of the 80 are written as .webp, and the checker's codes equal those that it reads out of the file:
  0 off."* Where a frame is made smaller, name the program that does it, and allow 1 code.
- **B.** "Nearer to its own than to another" is no bound: a film blurred by 5 px passes. Paste the
  ceiling, and hold F to it too: *"**The ceiling of any stated loss**, given frame against the frame
  read back, on real planes. In 99 blocks of 100 of 8 x 8 px the mean of each colour is within 3
  codes, and in none is it over 8. The fine drawing (the frame less its blur of 1.5 px) keeps at
  least .85 of its height. A red, a green and a blue light of 1 px and of 3 px on black are written
  too, and the loss says how much of their colour is left. Over the ceiling the call says so in its
  first line and names .webp. Must fail: the same film at a fifth of its rate, a film blurred by 1.5
  px, a JPEG of quality 40."* And: *"A reader who is not the author sees 20 pairs without names at
  1:1, given and read back: a thing lost or added in 0 of 20."* "Cannot be told apart" is a way out.
  Paste: *"in the 20 sound films, whose frames differ, it is said of no frame. It is said with the
  two numbers that it compares."*
- **C.** Better than the first writing. Four things. (1) "Stopped" is not "played": *"and once read
  off while it plays, at 1080."* (2) The reader itself has no proof: *"beside the film lies the same
  frame as a .png, read by the same shot of the screen: 0 off, or the reading counts for nothing."*
  (3) Say what "the middle" of a block is, its mean or one px, and bound the hundredth block: no
  block over 8. (4) A telephone's film stands upright: add 1080 x 1920. Its matrix may be chosen by
  other numbers. Add for the frames given: *"a picture with a wide colour profile is turned into
  sRGB or refused, never taken as sRGB."*
- **D.** Its values are fixed, so a time line may be wrong in between: see M. Its twin is "none":
  paste *"and the still, `c.picture` and `look` give the same bytes as on main."* For the page see
  N.
- **E.** The rule itself says that it moved something. Paste: *"A second rule moves the part and
  says nothing. The film then says 'made by a function, nobody checked whether something was moved',
  and never nothing."* The words must be legible: *"read off the screen at 480 lines on a white, a
  black and a striped ground."* A page has no line for its marks: *"a page with one moved picture
  among five says 'moved' while that one is shown, and only then."* If mixtures are built, the same
  for *between*.
- **F.** The page's own answer is the thing under test. If the slider stands at plane 40, shows 41
  and says 41, all is well by this line. Paste: *"The checker works out from the pointer's place
  which plane, which side and which place is due, and the page's answer and its pixels are both held
  to that. Among the ten drags are both ends of the slider. Must fail as well: a slider that is one
  plane late and says so, a wipe with its two sides exchanged, a wipe with its two names
  exchanged."* The last is the worst fault a comparison can have. Paste: *"at 1, 2 and 2.6 dots of
  the screen to a px of the page. Where 1:1 is not possible the page says how much it is scaled."*
  The loss for JPEG is under the ceiling of B. One hundredth of the dots may hold every glint, so
  "99 of 100" needs the "in none over 8" beside it.
- **G** stands. Let it also take a file that is cut short and one of another size. A warning,
  ARGUED: a browser does not let a page read pictures that lie beside it on disk, so drawing them by
  WebGL, as the finger's page draws its own, fails there.
- **H.** Two mistakes. Words are *shown*, not searched: "fetch the beetle" is a sound title, so
  words are escaped and never refused. And a search of the text does not find a link that a script
  puts together. MEASURED: eleven pages with an address in pieces, no "http://" in any. Ten were
  heard by a listener on the PC. With a policy in the page (`Content-Security-Policy`, `default-src
  'none'`) eight of the ten were silent. **A page that sends itself away (`location.href`, or a
  refresh) was still heard.** Nothing in a page stops that. "No network" on the test PC hides all of
  it, since a request that fails is not seen. Paste: *"Every page carries the policy. Every run of F
  and G has all addresses sent to a listener on the PC, by `--proxy-server`, and nothing that the
  page asked for is heard. The browser's own requests are listed apart. Must fail: a link in pieces,
  by picture, by `location.href` and by a refresh, put in behind the writer's back: the listener
  hears each one with the policy taken out, and the last two with it in. A script that is not the
  writer's own is therefore refused, or the page says 'own script' and that nobody can promise that
  it asks for nothing. The words '<script>', 'fetch' and '@import' in a title come out as those
  words."* A window that a tap opens was not heard in either run, and the test tapped nothing:
  UNVERIFIED.
- **I.** Ten studies call `kit.film`, not nine (VERIFIED: bent-mirrors, cut-in-light,
  light-cut-open, portrait-of-the-lens, pour-of-focus, silver-under-ink, still-that-shivers,
  taken-apart, two-eyes, two-lights). "The finger's page has the same bytes" cannot hold together
  with H's policy, and a build that leaves that study alone passes it. Paste: *"its pictures and its
  answers have the same bytes, what differs in its text is named, and no study writes a film or a
  page but through the two calls."* The frames may be equal and the films worse: see S.
- **J.** Your own ten questions are easy ones. The reader has written ten, and gives them when the
  calls are built (SHA-256 of the file: `027aec31d4b79c4e24e024e307b2a138`). At least 7 of them find
  their call among the first three, and main finds none. Add: *"a film of 600 frames at 1080 lines
  takes at most .5 GB more than one of 30."* That fails a build that gathers all frames first.
- **K** stands. Add one plant: a frame that the encoder drops without a word. OpenCV's writer gives
  back nothing when a write fails.
- **L.** Read the list *after* the film was read back: OpenCV opens a file with FFmpeg by itself
  unless it is told otherwise. A list of libraries does not show a program that was started, and
  that is how the studies used ffmpeg. Paste: *"and no other program was started. Must fail: the
  studies' old way."* Name the encoder that Windows chose, not only "Windows": it may be one of the
  card's, and then the film takes the card's turn like any other job.

## The lines that are missing

| Line | Pass | Reference | Must fail | Twin |
| --- | --- | --- | --- | --- |
| **M** the time line | Three time lines (a value, a place, a strength that is light). At first, last and eight frames by lot the value equals the one worked out by hand, light mixed in linear light. The frame equals the still with that value: 0 codes. In Edge, sent to the middle of each frame's time, the film shows that frame: 24 of 24 | arithmetic in the checker; the still | a time line one frame late; one that never reaches its last value; light mixed in the root | a frame outside the line stands at its end value |
| **N** the page and `look` | At the start and at two other fixed values the screen, at 1:1, equals `look` of the same places: to 1 code without loss, under the ceiling of B after JPEG | `look`, called by the checker | a page whose white is 1 % off in its pictures *and* its record | `look` gives the same bytes as on main |
| **O** listed, all of it | The checker opens the finished page by itself and counts every picture: in the text, in the styles, in the script, beside it. That set equals the record's, with size and source, also those hidden at the start. No folder's name and no person's name stands in the page, the film or their pictures | the finished file | a picture put in behind the record's back; a master packed again as .png and as .jpg; a master's whole picture at full size without the word for it; a folder with a made-up name that gets into the file | five sound pages: nothing named |
| **P** a wrong frame | Frame 13 of 24 is of another size, grey, 16 bit, floating, with a fourth channel, holds NaN, or is missing: refused with its number, nothing left behind. An odd width or height: refused, or the record says which row went | the 24 frames | the studies' old writer, which takes a larger frame and cuts it | one sound film of each size that is allowed |
| **R** made again | From the record alone, on another day, twelve films and four pages are made again: the same frames, 0 codes. The record therefore holds each source's name and SHA-256, the versions, and for a rule its text and what it was given. Where it cannot be made again (a rule that reads the clock, an array from nowhere) the record says so when it is written | the first frames | one source changed by one code: named and refused, not made from the changed one | the first film is not touched |
| **S** films no worse | On each of the ten studies the loss of B, new film against the frames, is no greater than that of the old one, each read with its own matrix. Both sizes are told | the frames given | the new film at half its rate | no file more than twice as large |

- For R, say whether the file itself comes out byte-equal. It need not.
- S matters most to a person. The old way was x264 at a fixed quality, and Windows' encoder works to
  a rate. If it loses more, that is no reason to go back, but it is a reason to say so.

## What this round does not build

Step P7 names more than two calls. Say in `lines.md` which of these stay open, so that nobody counts
P7 as done: a pane's number as a time line or `free`, a finger that paints and what its answer does,
a pile that turns, handles run at a few fixed values with *between*, and `develop(c, out='x.mp4')`.
The kind "pile" needs lines of its own before it is built. The least of them: a point planted on
each pane lies where the pane's place and the turn put it, a pane never hides the wrong one, and
with the pile closed the page equals the flat picture.

## What no line shows

Headless Edge draws by the processor. A window on a real screen may take the film's colours another
way, through the card. That belongs beside the telephone under "What no line shows", or one look by
the root.

# Second reading: the lines at 94e574f6b

CHANGE THESE: departures 1, 2, 3, 5; S, T, V. STAND: departures 4 (with one plant more) and 6, line
U

Nothing has been run, by the author or by me. My ten changes and six lines are in. One thing was
lost on the way: the ten refusals of H have no plant any more. Paste: *"the same ten with the check
taken out: at least eight are written."*

## The six departures

1. **CHANGE.** The plant tests the measure, so any bad film will do, and it needs no other program.
   Paste: *"The frames are first packed as JPEG of quality 15 and unpacked, then written by the
   writer itself: that film is over the ceiling, and in S its loss is greater than the old film's."*
   On line L: it binds the two calls, not the test round them. Paste: *"A test starts another
   program only where the studies' old way is itself on trial (C, I, L, S), from main's own script.
   Where that program is missing the test says 'not tried', and that is no pass."*
2. **CHANGE**, one thing more. A film of light needs one white and one curve, or it flickers. Paste:
   *"One white and one curve hold for the whole film and stand in the record. Must fail: a white
   taken from each frame anew. Floating frames without a named white: refused, or the call says
   which it took."*
3. **CHANGE.** The words "as drawn" must not come from the film, or a wrong word is compared with
   itself. Paste: *"The checker draws the word itself, from the text that is due. Must fail: another
   word of the same length in that place is alike by less than .9."*
4. **STANDS**, with one plant more: *"a rule that imports the clock inside itself: the record says
   that it cannot be made again."* Name the sixteen before the first run, or a record that always
   says "cannot" passes.
5. **CHANGE.** A master cut into tiles of 1 million px goes round it. Paste: *"The 4 million are
   counted for each source, over all pieces of it that lie on the page."*
6. **STANDS.** The way out is for 2.6 alone. At 1 and at 2 dots it is 0 off.

## S, and the size of the file

"Twice as large" was mine, and it was the wrong measure. Size is a cost and says nothing about loss.
The loss under the ceiling, new against old, is the pass, and it stays as it is: a failure there is
written as a failure. The change is made before any run, on the author's forecast and not on a
result. What a large file harms is sending it and playing it. Paste in place of the twin: *"Both
sizes are told for all ten. The call says the MB before it writes, right to within a fifth. A film
over 25 MB, about what a letter by mail takes, says so in its first line, with the height or the
length that would fit. Must fail: a forecast of half the size."* The 25 is ARGUED. If all ten are
over it, that is a finding for the root: the door to the encoder that takes no rate is then the
wrong door.

## T, U and V: can they fail?

- **T** can, but contradicts itself: what moves pixels is "refused, and it steps instead". Choose.
  Paste: *"it steps from one fixed value to the next, and a build that mixes there is found."* It
  says nothing of the page between two values: *"the page stands on fixed values only, or says
  'between'."* And nobody learns how wrong a mixture is: *"At one value between, by lot, the handle
  is run. The distance of the mixture from that run stands in the record."*
- **U** can fail, and stands.
- **V** cannot, as written: its "must fail" is a refusal and no plant. Paste: *"Must fail: a dial
  that is one value late and says so, two of the five pictures exchanged, a forecast of half the MB.
  The value that is due is worked out from the pointer. After JPEG the ceiling holds."* And the
  design does not refuse two free numbers. It says that one moves at a time while the others stand
  at their start, which is 9 pictures for two dials of five and not 25. Build that, or put it under
  OPEN.
