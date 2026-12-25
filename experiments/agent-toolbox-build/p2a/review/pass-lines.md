# Pass lines and ten orders, written before the lane's code was opened

Reviewer `tb-review-p2a`, 2026-12-24. Written after the brief, the contract and the design's sections 8, 10,
11 and row P2, and before any file of the lane (its code, its tests, its record) was read. Committed first.

## Pass lines

- **L1, undo.** Each of the ten orders below gives what is written there. A wrong picture given in silence, or
  one hand's undo that changes what the other hand set without saying so, BLOCKS THE MERGE. A wrong or missing
  word beside a right picture can wait.
- **L2, file.** No damage to one line costs more than that line. No file makes the program panic. What cannot
  be read is said, and is still in the file afterwards. Two programs that add 500 lines each leave 1,000 whole
  lines and 1,000 different numbers. A program that dies while it holds the lock stops the next one for 10
  seconds at most. From 1,000 to 10,000 lines the cost of opening and of one more step grows by 20 times at
  most (linear, with a margin of two).
- **L3, any line can be left out.** For a made history with every kind of step, taking out line k gives the same
  settings, byte for byte, as a history in which it was never written, or the difference is said in words. For
  every field that the Develop file holds: the change from A to B, laid on A, gives B.
- **L4, holds and limits.** No agent's step of any kind changes a held place without a refusal. A kind of step
  that the check does not know counts as touching the place. The same for a limit.
- **L5, rule 56.** A line, a word or a key that this build does not know is kept in the file byte for byte and is
  said. A line that asks for a newer build is not half applied. Settings with unknown keys keep them.
- **L6, the tests bind.** At least 4 of 5 faults of mine are caught. One that lets a hand take back the other
  hand's step, or lets a held place move, and is not caught, BLOCKS until a test exists.

## Ten orders of events, and what should happen

1. **One slider, person first.** Person 0.5; an agent that saw it 0.8; the person's undo. The person's step goes
   off, 0.8 stands. The person is told that what is on the screen is the agent's.
2. **One slider, the agent's undo.** As 1, but the agent undoes. The value is the person's 0.5, not the first one.
3. **The ground goes.** An agent draws a region; the person moves a slider of that region; the agent undoes the
   region. The person's step is not lost in silence: it is named in the answer, stays a line, and has its old
   value when the region comes back by an undo of the undo.
4. **An undo of an undo of an undo.** Same settings as after the first undo. And two plain presses of undo take
   back two steps; the second does not bring the first back.
5. **Redo after a new step.** Person A = 0.3, undo, new step on the same slider 0.6, then A is brought back. The
   newest word on the slider, 0.6, stands, and the answer says that A shows nothing. Nothing of 0.6 is lost.
6. **Two agents with one name.** They share an undo, by the design. Neither can pass for the person, also not by
   `Person`, `person ` or an empty name.
7. **One agent with two names.** The bare undo of the second name takes nothing of the first. No name of an agent
   takes back the person's step: not by number, by name, by author, or by `since`.
8. **A waiting step whose thing comes back.** An agent that did not see the person's step writes on the same
   slider: its step waits, off. The person then undoes. The slider shows what stood before the person's step. The
   waiting step does not come on by itself: no step changes its state without a line.
9. **A version whose step is undone.** The person keeps "deep" with the agent's step 3 in it; the agent undoes
   step 3. The picture now lacks step 3, the version still gives the same bytes as on the day it was kept, and a
   line that it pins cannot be cut without being named.
10. **An undo of many, taken back.** Agent's steps 1, 2, 3; 2 is undone alone; then all since a version are
   undone; then that undo is undone. 1 and 3 are on, 2 is still off.

My five faults are chosen after reading the model and before reading its tests.

## My five faults, chosen after reading the model and before opening its tests

- **F1** `meant`: the last stop ("Step n is the person's. No agent takes it back") is gone, so an agent's undo by
  author, by name or by `since` takes a person's step.
- **F2** `reach`: a region counts only where it lies after the change, so one that is moved out of a held place is
  not seen.
- **F3** `redo`: it no longer stops at a new step of the same author.
- **F4** `step`: `was` keeps what the author saw, not what stood there.
- **F5** `owns`: any agent's bare undo reaches every agent's steps.
