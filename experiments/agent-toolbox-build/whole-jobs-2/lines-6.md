# Round six: the pass lines, written before any run

2026-12-29, base main 22e5ab584. First written at 0b6aede16. A reader read them before any run and asked for
changes (`reviews/lines-6-read.md`, branch `impl/tb-review-lines6`, 3419fe57e, and its answers at 388be8e2b). They are taken here. Code was being written
meanwhile; none of it has been run when this is committed. The row is `agent-toolbox-wholejobs5-2026-12-29`.

**Pace** means three switches of the engine that say how hard it works: decoder threads, megabytes read
ahead, workers of the merge. They change no pixel and no window's name. There are three paces here:
**full** 4 / 2048 / 2 (what the bench sets today), **sparing** 3 / 512 / 1, **least** 2 / 512 / 1.

## What will be built, in short

1. **The forecast is one figure per pace**, for a program that holds the memory cuts of 2026-12-26. The bench
   knows such a program by a switch that came in after the cuts, `STREHL_SITE_LIFT_DETAIL`, in the register
   inside the program. For any other program everything stays as on main.
2. **When room is short, the pace steps down**, from full to sparing. Full only where it may start at once.
3. **A caller's own pace stands.** What he names is not changed; what he does not name may step.
4. **What a job took is written to the PC's lock folder too**, wherever else it goes.
5. **The keeper of a PC says two things once, in the lock folder**: `floor.txt`, the least room with which any
   whole job may start, and `beside.txt`, the programs that are the PC's other heavy work. `FILL_BESIDE` goes
   on naming such a file elsewhere. Every whole job heeds both.
6. **One call for one attended fill**, in one process: `fills.fill(...)`. `real-fill.py` is its command line.
7. **No cache for a stack and a program.** See section G.

**Nothing changes for who names no pace, with three exceptions:** D3; between 35 and 45 GB of room he gets the
sparing pace; and who names a room of 34 to under 37 GB is told to name 37 or to say `anyway`. Bytes and names stay
the same in all three.

## The references

MEASURED on this PC, peak of the engine's own memory, one run each:

| | Pace | Program | Peak |
| --- | --- | --- | --- |
| R1 the beetle's clean fill, 131 planes, haze rule on | sparing | with the cuts | **29.8 GB**, 1.9 minutes |
| R2 the scarab's whole render, 182 planes | full | with the cuts | **30.8** |
| R3 one stack of 64 planes, whole render | sparing against full | before the cuts | **31.4 against 33.4**, 59.7 against 51.8 s |
| R4 first renders of three stacks with the haze rule and without | full | before the cuts | 0.6 to 1.6 more on average, 35.7 at the most |
| R5 the wait of R1: ten minutes of room, a figure each ten seconds | | | from 35.9 to 36.0 |
| R6 room on this PC, once a second, for up to six hours, while lanes work, and whether the other heavy work is at work | | | being written now |

**What R6 must hold, said before anybody looks at it:** three hours or more, the other heavy work both at work and at
rest in it, coming back at least three times, and no lane paused for it. If not, B3 is "not shown" and B4 is not
built. The 45 minutes of an earlier round are replayed too.

Nobody has measured the least pace, nor a stack without shorter exposures at the lower paces, nor a second read
of every shot at them.

## A. The forecast

Shots with shorter exposures, each read once, a program with the cuts: **full 34, sparing 32.**

- **A1.** Each forecast is at least the greatest measured peak at that pace, and 2 GB, and never above main's 34.
  Sparing: 29.8 + 2 = 31.8, so 32. Full: R2 gives 32.8. R1's stack was not measured at the full pace: with R3's 2.0
  it is 31.8, and 33.8 with the spread. So full stays 34, until one stack with the haze rule was measured at the full
  pace with the cuts.
- **The least pace** gets the sparing pace's figure until it is measured. It is taken only when a caller names it.
- **For every other kind** (no shorter exposures, every shot read twice, the merge on the processor) each pace has main's
  figure, until it was measured. The test asks for all of them.
- **A2.** For a program without the mark each figure is main's. Planted: the mark not looked for. A program with the mark
  and without a row of its own never starts at once below main's 45, and the line of B7 says that nobody has
  measured this program.
- **A3.** R1's row makes the next forecast of that very job 31.8. No table lowers a measured peak and its 2 GB.
- **A4.** A row of 35.7 at full pace raises the forecast at full pace to at least 35.7, for its own stack and for every
  other stack of that kind, by the same program, and leaves the other pace alone. Another program's row raises nothing
  and lowers nothing. No row of ANOTHER stack ever lowers a forecast. The line that names a raised forecast says that
  another stack's run raised it. A row that says more than the PC's whole memory is passed over, and one line says so.
  Planted: a row of 900 GB.
- **A5.** A measured render counts for a fill of the same stack, program and pace, and the other way round, with
  2 GB more. The 2 GB are RECKONED. A fill's row lowers no forecast of a larger place. Planted: it does. A run with
  `--limit` counts for none. A run that was ended only raises.
- **A6.** At the engine's own default pace (16 / 3072 on this PC) the figure is 45 or more: MEASURED 40.9 and about
  45. A pace counts as no fuller than another only if none of its three figures is greater. A mixed one gets the figure
  of the leanest listed pace that covers all three.

## B. The step down

All with played room and a planted clock, a look a second, and the shape in time of R1's job.

**The truth of the job stands in the test and never comes from the code.** At the sparing pace 29.8 and 31.8 GB (R1, and
R1 with the 2 GB between runs), at the full pace 30.8, 32.8 and 33.8 (R2, R2 with 2, and R1 with the 2 of R3 and 2
between runs), and once 35.7. "Main" is main at 22e5ab584, played with the same true peaks at the full pace. Planted:
every forecast 2 GB lower. That must break A1 and B2.

- **B1, sooner.** A program with a row of its own. With 35.0 to 36.5 it starts after the looking on, where main never
  does. At 43 it starts at once. Under the floor, never. The floor on this PC is 35. The record says: after looking on,
  no room is kept for a leap that was not seen, as on main. The room truly left falls from about 7 GB to about 5 at
  R1's peak.
- **B2, not more wrong.** Bursts of 4 GB each 3 minutes; 4 and 8 each 7; 4 and 8 each 12; 4 and 8 each 20; 8 each 45; 4
  once. At every phase in half minutes, with room from 34 to 50. Counted: starts that the guard then ends, and starts
  that leave another program under 0. **Counts, not shares.** At rooms where both start, the new count is no greater
  than main's. Where only the new rule starts, it is compared with main at the same room above its own least start,
  and printed by itself. Main is known to leave others under 0 in the row of 45 minutes. There the count must be no
  greater than main's, and it is printed. In all other rows it must be 0. **Three speeds for each row.** In one stroke, for the true
  peak may lie between two looks. At 8.4 GB in two seconds, as measured. And slowly: 3 GB within T + 2 seconds, where T is
  the time of B8. T is measured first and this speed follows from it. In one stroke and at the measured speed the rows hold
  as they stand, for there the room that is left protects, and not the guard. Main is played at all three. A row that is
  not 0 at one of the two fast speeds is a finding about the floor. It is not mended by a slower burst.
- **B3, the same on R6** and on the 45 minutes of the earlier round, on every half minute, raised by 0, 5, 10 and 15 GB. Counts
  as in B2. Where main does not start, the starts that the guard ends are compared with the twin: main at a room higher by the
  difference of the two least starts (37 for 35), at the same moment, with the true peaks paired 29.8 with 31.8 and 31.8 with
  33.8. A moment where the twin would not start either has no twin, and an ended start there counts as one too many. Starts
  that leave another program under 0 have no twin: on R6 and on the 45 minutes, as measured and not raised, their number must
  be 0. In the raised rows it is printed beside the twin's.
- **B4, how long it looks on.** Thirty minutes, as on main. Ten stand only if, in R6, the other heavy work returns within
  the job's three minutes no more often after ten minutes of rest than after thirty. Both counts are printed. Under
  five returns in all, thirty stays. **What speaks against ten:** in R1's fill that work came back 20 seconds after the
  start, after ten quiet minutes. So a rest foretells little. What protects then is the room that is left at the true peak (3.2
  GB at the least), the guard, and how fast the guard is (B8); and nothing else does.
- **B5, beside work.** The list named, one of its programs played at work: 0 starts, over one hour, at each room to
  60. At rest for ten minutes: it starts. The words name no program. **The twin:** the listed work begins one second after
  the start, and one minute after it, and takes 4 GB and then 8. The job is ended, others are not left under 0, or it is
  counted under B2.
- **B6, which pace.** The full pace is taken only where it may start at once: its forecast and 11, so 45. Below that the
  sparing one, also where main would start full after half an hour. It costs about 8 seconds on 52 (R3). Planted: the
  full pace chosen after looking on.
- **B7, it says so.** One line, once: the pace, the room that made it choose, about how many minutes that adds and from
  which stack that is known, and that no pixel changes. At full pace no line.
- **B8, the guard's own time.** Measured with the true program on the made stack, ten times: from the look that finds less
  than 3 GB to the moment when the PC can promise the memory again. The longest of the ten, and the half second between
  two looks, is the time that every simulation of B lets pass before the job's memory is back. The record gives how
  often in R6 others took more than 3 GB within that time. Planted: a guard five seconds late. At the slow speed of B2 the true
  guard must leave nobody under 0 and the late one must leave somebody there: this is where the plant has to bite.
- **Other faults that must break these:** the 3 GB left out; the look left out; the floor not asked; the pace chosen and
  not handed to the engine; the list not heeded; the floor read as a named figure (B1).

**A figure that a person names** (`BENCH_ROOM_GB`, `BENCH_NEED_GB`) holds the forecast AND 3 GB for every program, or has `anyway`
behind it. It starts at once, at the fullest pace whose forecast and 3 GB lie under it. With `anyway` the job runs at the
sparing pace. In main's test 36 becomes 37, and the test gains: 36 is refused, and the words offer `36 anyway`. Planted:
the 3 GB left out for a program without the mark. What the bench proposes, and the floor in the file, never count as
named, and always look on. The floor and the list count for a named figure too, and `anyway` does not lift the floor.

**The two files of the keeper**, `floor.txt` and `beside.txt`. He alone writes them, by hand.

- A file that is there and is empty, cannot be read or is no figure or name refuses every whole job, and says which file.
  Planted: each taken as absent.
- The floor only ever raises. A job starts at the floor or at the bench's own demand (forecast, 3 GB and the burst; or
  forecast and 11), whichever is MORE. With a floor of 1, and with none, the bench asks what it asked without the file.
  Planted: the floor taken in place of the demand.
- No code of the bench, of `fills.py` or of `real-fill.py` writes, moves or deletes either file. A test looks at both, bytes
  and time, after every door has run, and after the kills of H2.
- Both are read anew at the last look before the start. A job that waits while a file is broken goes on waiting and says
  so. One that has not begun to wait refuses.
- The trace, and the row of what a job took, say the floor that counted and how many names the list held. Never a name.
- `FILL_BESIDE` ADDS names. It never stands in the place of `beside.txt`. Planted: an empty list named there while the
  listed work is at work.
- `floor.txt` holds one figure of GB, over 0 and under the PC's whole memory. `nan`, `inf`, `35,0`, two figures, a link and
  a folder of that name refuse. Both files are read as `slots.txt` is, with or without the mark that Windows editors
  put in front.
- `beside.txt` holds one name of a program in a line. The bench's own engine and Python in it refuse.
- `python scripts/bench queue` says the floor, how many names the list has, and how many of them are at work now.

## C. No pixel, no name, and nothing for who has room

With main's program of 9deea64dc, on the made stack, on the card, in one hold.

- **C3, first, planted:** the comparison of C1 and C2 with a switch that does change pixels must differ in both.
- **C1.** One window at each pace, each into its own store: the same folder name, the same SHA-256 of
  `planes.bin`, the same merged picture in the window. The engine's own log names the decoder threads and the workers at
  each pace, and they differ. And at main's pace the bytes are main's, made by main's bench.
- **C2.** One whole render at each pace, each into its own folder: the same `master.tiff`, the same folder name, and the same two proofs.
- **C4.** No pace named, at 45, 46, 60 and 200 GB of room: the command and every switch that a made-up engine is handed are
  main's, for a fill and for a render, and so are the store's note and the render's folder name.
- **C5.** The tests of main pass as they stand: whole 127, guards 64, p1 70, withstack 101, help, asked, near 73, m1 43, and
  the first screen's 45 lines, `taken` with none lost; and all sets once more with the 9deea64dc pair. If one must be
  changed I name it and why. Two must: the one of a named 36 (above), and `test_the_script_for_the_one_real_fill`, which holds that
  `real-fill.py` leaves no row in the lock folder (E1).

## D. A caller's own pace

- **D1.** `window(switches={'STREHL_DECODE_THREADS': '8'})` hands the engine 8 (main hands it 4). The other two
  are the bench's and may step. All three named: none steps, and a job that does not fit is refused or waits.
- **D2.** The same place asked with a pace and then without one is one fill, not two; the same for a render by hand. The
  twin: the same place with another `STREHL_GPU_FOLD` is still two fills. Planted: every switch dropped from the name.
- **D3.** `run` with `strehl stack` and no pace gets the bench's. Today it gets the engine's own default, and main
  forecasts 34 for what A6's reference says is 41 to 45. A recipe that names a pace keeps it.

## E. What it took

- **E1.** With `BENCH_MEASURED` and `BENCH_LOCKS` both set, the row lies in both. Another lane, with the lock folder
  alone, gets the learned forecast. Read from both, it counts once. If one of the two folders cannot be written, the
  row lies in the other, the picture is kept, and one line says so. A half-written row in either folder is passed
  over. The page says that `real-fill.py` now shares by default.
  The line of main's test becomes two: that no ticket or lock is left stays exactly as it is; and the row lies once in the store
  and once in the lock folder, equal byte for byte, and holds no folder and no name. `--trial` writes no row into the lock
  folder. `learn` asks `apart` and `safe` of EACH folder just before it writes there, and one that has come to lie among
  shots loses its own row and not the other's. Planted: the look left out for the second folder alone.
- **E2.** No row holds a folder, a capture's name or a program's name. Planted: a folder called by a word, and a search for that word.

## F. One call

- **F1.** `clean-fill.py` and `fills.py` are written again on it, as trials in my scratch. Each has at most 25 lines of
  code that are not words, and holds no figure of memory, no name of a program that it must not run beside, no pace.
  Today they have 125 and 144, counted the same way.
- **F2.** Each refusal that those scripts have, they still have, on made stacks with a made-up engine, one test each: the
  flag stands, also one that a person raised; no lock folder; no list; that work at work; another whole job at work; too
  little room at the look; too little disk; another program than the hash says; the store there already; the store or the
  outputs among shots; a placement or a count of groups that is not the older window's; a named figure left over in the
  environment; a forecast over a named figure; a stop file; and the engine's log saying what the caller does not want
  (then the fill is ended). None starts the engine but the last. And the script itself killed in the middle: no engine lives on.
- **F3.** Without `go`, and with a wrong word in its place, it starts nothing and opens no shot, shown by an audit of every
  file that is opened.
- **F4.** The engine's parent is the process of the script itself.
- **F5.** All that it prints and all that it refuses with, searched for the name of the capture folder, of its parent and
  for a planted name in the list: none.
- **F6.** After the fill it says whether shots, place and program are those that were asked, and what it took.

## G. The cache: not built

The gain is about 2 GB and some tens of seconds, for the second fill of a stack by one program (DERIVED). Under one
set of switches a warm cache gave equal masters on four real stacks (MEASURED, candidates 24 and 25). But the
fills that would gain differ in a switch. The cache also holds lens fits that later renders of a short stack take, and the
made stack restores nothing (no usable tile), so equal bytes on it would prove nothing about them. The proof
needs two real fills. Until then each job has a cache of its own, as today. If the reader or the keeper want it, the
line would be: three real stacks, cold against warm, across the very switch that differs, equal `planes.bin` and master.

## H. Safety

- **H1.** The reader's roads of round five (`reviews/round-5/roads.py`, `roads5.py`, `roads6.py`: 147, 65 and 22) run on the
  head, with `fills.fill`, its store, both folders of rows and the two files among the roads. Nothing is written,
  moved or deleted among shots, and no folder is made there.
- **H2.** The bench is killed while it waits, while the engine starts, while it reads and while the rows are written, by
  `fills.fill` and by `attend`. Afterwards no engine is alive, no lock or flag of its own stands, and none of another's is gone.
- **H3.** No row, line or trace that the new code writes holds a folder or a name (E2 and F5, for all doors).

## Every measure is shown to fail

Each test is first seen to fail on its planted fault, C and H too, and only then counted, by the script of the earlier
rounds. "Every forecast 2 GB lower", "every pace the sparing one" and "always start" are planted against the whole set, for
they are the lazy cures. The count that is caught must be the count that was made.

## What these lines do not show

No real fill is part of this. The steps are proven on played room and made stacks. The next real fill is the
first at whatever pace the bench itself chooses. The sparing pace rests on one run of one stack, so that fill is a
measurement, and its peak goes beside the 31.8 before the forecast is called proven.

## Changed after the reader's second look, at the keeper's word

The lines above stand as they were agreed. Five things in them hold no longer, and the record says why ("Eight mends", and
"What is new" for the first):

- **11 GB to start at once are 15.** The burst that nobody saw is 12 GB and not 8, by the largest that this PC has shown. So
  wherever a line above says 45 or 43 for a start at once, 49 and 47 hold, in A2, B1, B6 and C4. `burst.txt` in the lock folder names another figure.
- **A2 and B1.** 35 GB, and 47 at once, only for a stack that this program read at this very pace. Any other starts at 37 and 49.
- **A4.** What a stack took at a leaner pace raises the forecast of the fuller one.
- **A4 once more, changed after the count and at the keeper's word.** The line left the other paces alone, and it was met so. The
  reader then measured what that does: a stack that took 31 GB at the full pace, without shorter exposures, was offered the sparing one with
  the table's 24 and started from 27 GB of room. So a fuller run raises the leaner forecast too: its peak and 2 GB, less what the table
  puts between the two paces, 2 GB with shorter exposures and none without. No job starts with less than a measured run justifies.
- **B2 and B3.** No twin of main at 2 GB more room. Each rule is held against main at the same room, burst and moment, and
  bursts of 11.8 GB are played too. Then the starts at 35 to 36.5 GB bring harm that main does not, and the record says it so.
- **B6.** A stack that was measured at the full pace alone goes on at that pace after the looking on, as on main.
