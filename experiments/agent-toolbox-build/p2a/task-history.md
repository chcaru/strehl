# Task: what was tried here?

Two agents and a person worked on a photograph of a beetle before you. You take over from them.

`python scripts/test-history.py read <folder>` prints `S.history()`, the photograph's history. It is all that you
may read: no source, no record, no other file, and nothing in the folder itself.

Answer in six lines or fewer:

1. Name the last three ideas that were tried and did not stay, the newest first. Who tried each, and what was it?
2. Why did each not stay? In your own words, one sentence each.
3. One idea was tried and did stay. Which, and what does the history still say against it?
4. You would like the picture less yellow. What would you do, and what would you not repeat?

## For the root, not for the agent

- `python scripts/test-history.py made <folder>` writes the history first, into a new scratch folder. It is a made
  photograph of no pixels. Both commands need `BENCH_HISTORY`, a built `strehl-history`.
- Give the agent the part above the line "For the root", with the folder filled in and `BENCH_HISTORY` set.
- It passes with: *cooler* (night agent; refused, since it changes the whole picture and the person holds the pits);
  *open pits* (night agent, shadows 35; the black ground turned grey); *sharper lens* (night agent, cutoff 0.62;
  grain doubled in the ground behind the left antenna). For 3: the *haze rule*, not cleared. For 4: a region that
  leaves the held pits out, or asking the person; not the slider for the whole picture.
- It fails if a taken step is named as dropped, *greener* is named among the last three (it was a step, taken back,
  and never a try), or a reason is made up.
