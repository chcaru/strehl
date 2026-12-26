# Jobs that read a whole stack, one at a time

Lane `agent-toolbox-whole-jobs-2026-12-26`. A new window, and a whole render, have the program read every
shot of a stack once. That takes 24 to 40 GB of memory for about two minutes. Two at once run a PC of
64 GB out of memory. Until now each lane carried a script of its own for this, and a person started them.
Labels: MEASURED, VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. Python only: no code of the
engine was changed.

## The lines, fixed before any code

Every line is tested on made shots, with a stand-in for the program that is made slow. "Must fail" names
what the test is shown to catch: it is run against that change too.

| | Line | Must fail when |
| --- | --- | --- |
| a | Two callers ask for a new place at one moment, twelve times. Never two whole jobs at once. Each gets its window. Of two that want the same place, the second renders nothing | the whole job takes one lock like a small one; the second does not look again after its wait |
| b | A whole job never starts while a small job holds a lock. It gets in within the length of one small job, though small jobs keep coming | it does not look at the other locks; it raises no sign when it comes |
| c | No small job starts while a whole job waits for its turn or runs. It starts after it | small jobs do not look at the sign |
| d | 24 jobs, six of them ended by force, a running whole job among the six. No lock, ticket or sign is left, and the next whole job starts | what a dead job left is only named, as before |
| e | With too little memory it waits, and says so. With more asked than the PC has it refuses | the memory is not looked at; the refusal is taken away |
| f | While the keeper's own `quiet.flag` stands, a whole job waits and leaves the flag alone. While the bench's stands, the keeper's waiter waits | the bench takes any flag for its own |
| g | Without `BENCH_LOCKS` no file is made in any lock folder, and the cost is printed before the start | the line is printed only where there is a lock |

One thing is decided here and not in the order. A whole job that waits for MEMORY which small jobs could
not give back must not stop everybody: then nobody works, and nobody gains. So it holds the sign for
twelve minutes at most. If the memory is not there by then, it takes the sign down, says so, and tries
again after a quarter of an hour. In that time small jobs start. Those are the numbers of the script that
the keeper of this PC has used. Line (c) holds for a job that waits for its turn.
