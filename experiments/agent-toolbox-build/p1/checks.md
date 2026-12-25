# Step P1: the checks, written before the calls

Committed before any call of this step existed. Pass lines are not changed afterwards; what turned out wrong in
a line is said in [README.md](README.md). *The file* always means: written by the bare command `strehl develop`,
which the check types itself, and read back with a reader that is not the look's.

| | The row says | Passes when | An input that must fail it |
| --- | --- | --- | --- |
| 1a | A crop of a look equals the exported file | 24 places of 400 px on the green scarab, corners and edges among them, all 16 bits: 0 values differ from the file. The person's own settings, black ground | the same places one pixel aside; exposure 0.1 stops off; a *quick* look |
| 1b | also on a ground that is not black | the same, on the scarab with the ground key off, and on a made master with a pale ground | as above |
| 1c | with your own code in it | the same for a function that only darkens and for one that changes colour. The file is made from a master that the check writes with the function run once over the whole picture | a function that reaches further than its margin: the look must refuse the word *true* |
| 1d | what the agent opens is that crop | the pixels in the sheet on disk, at one to one and without a lift, are the file's 16 bits rounded to 8: 0 differ | a sheet drawn 1/255 lighter |
| 1e | in one frame | with a crop, a margin and a quarter turn, `out=` is that part of the whole, 0 differ, and `S.where` gives the master's address to the pixel | a frame one pixel aside |
| 2 | No place that is bright in the master is black in the picture | on the best master of each of five subjects, in blocks of 16 px: no block that shows 32 of 255 or more with the ground key off shows 2 or less in the look's plain picture | the ground key's threshold raised eight times; a function that sets a square to 0. Both must be counted, and said aloud by the look |
| 3a | A fresh agent finds the scarab's best master in one call | run by the root with [task A](task-a.md) | |
| 3b | (its base) | `renders` lists every master of the scarab that was given to it, each with its switches, or MADE HOW: UNKNOWN | a note that belongs to other pixels: must read UNKNOWN. A copy of a master: must be named as the same pixels |
| 4a | A fresh agent hunts one picture and is told what it missed, kinds that somebody else chose | run by the root with [task B](task-b.md) | |
| 4b | An empty list scores 0 of 24 | 0 found, 24 missed; the 24 true places score 24; places within reach of one fault count once | 24 random places must not score more than chance and three more |
| 4c | the exported file holds none of the planted faults | the file written after a hunt has the same bytes as one written before it, and 0 values differ at the 24 places | the planted copy put in the file's place: must differ at all 24 |
| 5 | Your answer to an offer is on disk | another process, started afterwards, reads the answer word for word, with who gave it, and which picture it names | an answer that names no picture: the words are kept, and *which* stays open. A second answer does not wipe out the first |
| 6 | Help | every page has its seven lines, names every argument the call takes, and its example runs | an argument renamed in the code and not in the example |
