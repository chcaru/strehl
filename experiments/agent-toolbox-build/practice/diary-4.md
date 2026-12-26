# Practitioner 4: three versions of the black jewel beetle, one darker, and all of it taken back

Minutes are since the start. Waiting for the card is named as such.

## Log

- 0: `python scripts/bench`. One screen. `offer` ("Puts versions before your person") was plain to
  see.
- 0: `python scripts/bench guards`, and four searches in the owner's words.
  - "a page for the phone with three versions to choose from": `offer`, first and alone. Right.
  - "make the picture a little darker": `develop`. Right.
  - "take it all back to how it was": `undo`, NOT BUILT, with the way by hand: new names, and a text
    file of what was done.
  - "who changed what since yesterday": nothing fits. It named `stack` and `undo` by a single word.
- 1: pages `offer`, `stack`, `develop`, `undo`, `keep`, `renders`, `look`, `stacks`, `asks`,
  `retouch`, `help`, and "Four traps first" in `tonight.md`. So I knew BEFORE the first change that
  there is no way back. I began a text file of my own (`out\history.txt`) and kept the hashes of the
  store as it was.
- 1: `stack('black-jewel-beetle')`: one master, no settings of a person, no kept picture, no offer.
- 1: `develop(S, {'darkness': 3})`, on purpose, for the page says "sliders by their names in
  Develop" and names two. The message lists all ten. Good.
- 1: opened the SOURCE of `develop`, `pace`, `offer`, `photograph` and `history`. Reasons: the names
  of the sliders; whether the bench takes the card's lock itself (it does for a whole picture, not
  for a place; `look` says it in half a sentence, `develop` and `offer` do not); what an offer
  costs.
- 1: found `scripts/bench/history.py`: `undo`, `keep`, `S.history()`, `record`, all written, 516
  lines. No page names it. Searches "history", "record", "revert", "log of what was done", "what
  changed since yesterday" do not either. It needs a program, `strehl-history`, that is not beside
  mine. I build nothing, so I did it by hand, as the page of `undo` says.
- 2: first `look(S)` waited for memory (another job), then for the card. I stopped my own job twice,
  to put more into one hold. I read the master in numpy for a first idea of the animal meanwhile.
- 3: `python scripts/bench "deep black lacquer metal, bright light kept"`: `look-b-deep` on the
  shelf, an advice whose author worked on THIS animal. Pages `use`, `shelf`, `Place`; tools `split`,
  `pure`.
- 4: wrote `looks.py`: `deep`, before the curve, with `split`. Tried on a copy 8 times smaller.
- 8: the PC ran short of memory. By an order for all, I ended my waiting job and queued again.
- 18: a second order for all: a hard limit of 2.5 GB for each Python. I queued a third time, with
  one job for all: a sweep of sliders on a small copy, the two looks, the offer and its page.
- 42: the card, after some 40 minutes of waiting in all (and four starts of the same job, three of
  them on orders for all). The job itself took 3.5 minutes: 7 sweeps on the small copy, both looks,
  the page.
- 45: FIRST PAGE, 4.7 MB, no error at the first try. Looked at it in headless Edge at phone width.
  It works, and the picture on it is WRONG: all three are nearly black. The plain Develop puts half
  of this picture under 1 of 255 and three quarters under 3. My `deep` was made on a view of my own
  that was nearly 5 stops lighter in the dark parts, so "deep" put the shell out, and "open" (+0.7)
  is darker than anybody would call open. Nothing had told me so: no line of `develop` or `offer`
  says how dark a picture came out. Not sent. I make a second one.
- 46: a second light, `held` in `looks2.py`: the bright metal goes down, then the slider `exposure`
  brings everything up. To choose its numbers without the card I fitted Develop's curve from my own
  sweep. Took offer 1 away before anybody saw it: I moved its folder out of the store.
- 47: queued the second page. Waiting.
- 84: the card, after 38 minutes of waiting. The job took 3 minutes.
- 87: SECOND PAGE, 4.0 MB. A plain, B lacquer (+1.8, metal held), C lit (+3.2, metal held). One
  frame, the ground 0 of 255 where I sampled it. Pressed B and "Take B" on it in headless Edge at
  390 pixels: it gives "Offer 1: B" to copy. This is the page that I would send, and he asked for
  it.
- 88: his words came: "B, but a little darker." I queued the darker one and the taking back in one
  hold.
- 107: the card, after 20 minutes of waiting. `asks(S)[-1].read('B, but a little darker.')`: kept
  word for word, `.chosen` None, "WHICH ONE IS OPEN". `lacquer-darker` made and kept: the same
  light, exposure +1.4 in place of +1.8. Then `develop(S, version='lacquer-darker', out=...)` was
  refused (see Errors), and my joined job ended there. I wrote the file by hand from the kept
  picture, without the card.
- 110: "Who changed what since yesterday? Take it all back." The list came from `S.state` and from
  my own text file. I moved the notes of the photograph out of the store, whole, so that it can come
  back.
- 112: opened it again: no kept picture, no offer, the settings as on the first minute. Queued one
  place of the plain picture, to compare it with the plain picture from before.
- 119: that place came out equal to the bit, after 7 more minutes of waiting.

## First right result

Minute 87: a page that I would send. 78 of those minutes were waiting for the card, so about 9 of
work. At minute 45 there was a page already, and it was wrong: all three far too dark. The darker
one stood at minute 109 (98 of waiting in all), the answer to "who changed what" and the taking back
at minute 112.

## Misled

- `undo`, "today there is no way back", and `keep`, NOT BUILT. Both are written, with their pages,
  in `scripts/bench/history.py`, together with `S.history()`, which answers "who changed what". What
  is missing is one small program, and the message for that is good: it names the program, how to
  build it and `BENCH_HISTORY`. But only who opens the source ever meets it. The page of `undo`
  should say so.
- `develop`: "version= a kept name: that picture, instead of settings", beside "out= writes a new
  file". True for sliders only. A picture that a function made cannot be written to a file so (see
  Errors). The example of the page keeps a picture of sliders, so it does not show it.
- `offer`: "delete the folder, and the question is gone". The question goes, and its NUMBER is given
  out again. My second page is "offer 1" too, and it hands out the text "Offer 1: B", without the
  page's mark. So an answer from the first page would be taken as one to the second (read in the
  code, not tried). Nobody had the first page here.
- Myself: I judged my first look on a picture of my own, nearly 5 stops lighter in the dark parts
  than Develop shows them. The advice on the shelf says "First render the plain Develop, darker".
  Had I looked at the plain one first, there would have been no first page. The queue tempted me to
  put everything into one hold.

## Silent

- How dark a picture came out. `develop` and `offer` say what went black through the ground key, and
  nothing when half of the picture lies under 1 of 255. One line ("the middle of the animal: 1 of
  255") would have saved 40 minutes. Looked in: `develop`, `offer`, `look`, and what they printed.
- "Who changed what since yesterday": no page. `state.json` holds the author, the time and the
  settings of every kept picture, and `S.state['pictures']` gives them, but the page of `stack` says
  only "it prints the names". Neither who nor when is ever printed. Files written with `out=` are
  noted in `BENCH_STORE/files` with author and time as well; no page says that either.
- How to drop a kept name. "The same name again means the new one, and there is no undo." The only
  way that a page gives is to delete the photograph's whole folder of notes (`stack`).
- Which sliders there are. The page of `develop` names two of ten. The error for a wrong one lists
  all.
- That `develop` and `offer` wait for the card's lock by themselves. Only `look` says it, of itself.
- What "B, but a little darker" is to become. The page of `offer` shows just these words, then
  `row.read('B')`. It does not say whether I may type that B for him. I did not: his words are kept,
  the offer stayed open, and I went by the letter that he said.
- In the list of an offer, B and C are "own code 'deep' before the curve". The numbers of a function
  (here the hold of 1.8) are nowhere in the notes. Who takes over tomorrow cannot make it again.

## By hand

- `looks.py` (32 lines, the wrong one) and `looks2.py` (23 lines, the one that was used). The shelf
  had the idea and the tool `split`; it had no look for this animal that runs, only advice.
- A small copy of the master to try sliders on (13 lines), and the sweep (29). Seven tries took 3
  seconds on it. `look(function, quick=True)` was there for functions, and I passed it by; for
  sliders there is nothing of the kind.
- Develop's curve fitted from that sweep, to choose numbers without the card (25 lines).
- The history as a text file, one line for each step (2 lines of code, and the discipline).
- The list of who changed what, and the taking back (12 lines). A call for it exists and is not
  shown.
- The JPEG of the kept picture (3 lines). A call for it should have been there.

## Errors

- `develop(S, version='lacquer-darker', out='beetle-B-darker.jpg', size=2400, quality=95)`:
  "TypeError: lacquer-darker is a file already: ...whole.tiff". The message says where the full file
  is, and not what to do. What works by the code: `develop(function, settings, like=S, out=...)`, as
  long as the function is still at hand. In the next session it is not.
- `shutil.move` of the photograph's folder, mine: "PermissionError: [WinError 32] ... used by
  another process". A picture that `.whole()` gives stays open on disk, and one was still in a
  variable. Python had copied all and deleted a part before it stopped. I compared every file that
  was left with its copy, then removed the rest. No page warns that `.whole()` keeps the file open.
- `develop(S, {'darkness': 3})`, on purpose: "Develop has no setting 'darkness'. Sliders: exposure,
  ...". Told me all that I needed.
- No MemoryError under the limit of 2.5 GB, with whole pictures of 60 million pixels, functions and
  a page.

## Good

- `offer` was found at the first search, and ran at the first try, twice. One frame for all, the
  plain one among them, a page of 4 MB that works at 390 pixels, true pixels at the four places that
  I named, and a text to copy. It says "Nobody has it yet: sending it is your person's word".
- The page of `undo` is honest and came up for "take it all back" and for "revert". Because I read
  it at minute 1, I kept a log and took a new name for each step. That is why the end was easy.
- `read` kept his words and did not guess.
- `develop` never touched the master, and its ground is black without being asked.
- The shelf: "deep black lacquer metal" brought an advice for this very animal.
- `split` ran at once, and I saw no glow round the bright specks.

## Result

- **The page.** `beetle-three-2.html`: A plain, B deep like lacquer, C lit. In B the shell is dark
  and its edge can still be followed, the ground is black. The bright metal is wider and brighter
  than in A; its middle is white in all three.
- **"B, but a little darker."** B with 0.4 stops less exposure: `beetle-B-darker.jpg`. The metal and
  the legs go down with the shell. The bright metal went from 164 to 140 of 255 (at the 99.5th step
  of 100, over the whole picture), the middle of the picture from 2.2 to 1.7.
- **"Who changed what since yesterday?"** Nobody but me, as far as this bench's notes can tell: five
  kept pictures (`deep`, `open`, `lacquer`, `lit`, `lacquer-darker`), one question with his answer,
  one file. Nobody touched the master or any settings. A change made in the desktop, or by somebody
  who works from another store, would not show here: the bench knew of no settings of his.
- **"Take it all back."** Done. The photograph opens as on the first minute: no kept picture, no
  question, the plain settings. MEASURED: one place of 500 x 500 pixels of the plain picture, made
  anew by the engine, is equal to the one from before to the bit; the master and `stacks.json` have
  the same hash before and after. What was taken back lies whole in `out\taken-back`, should he
  change his mind again. Some of the bench's own notes about the offer's files stayed in the store
  (`files`); they change no picture.

How sure: of the taking back, sure. Of the looks: author-run, judged by my own eye on a screen that
I do not know, and three looks at the bright metal show it white in the middle, in the plain picture
too. `out\result.jpg`: A, B, and B a little darker; beside each two places at 3/4 of their true
size.
