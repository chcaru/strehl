# A wait on the card that ended is no lost device (qf-waitlost)

Follows section 5 of [qf-testsgreen.md](qf-testsgreen.md) and section 6 of [its
review](reviews/qf-testsgreen.md). All checks here are author-run. The patch that lay beside the first
record is in the engine now, with the review's three points, and the file is gone.

## 1. What changed

- **The false alarm.** A thread that waits for the card looks up every 250 ms. If another thread
  empties the queue in the same moment, wgpu 30 stops the wait with an assertion. That counted as a
  lost device for the whole process: a render waited 10 s and began its pass again. Now the wait looks
  again (`lost::wait`).
- **The rare double case (X a).** The poll that wgpu stops can take a mapping's callback along. The
  four places that wait for such a word note how many polls had been stopped when they asked
  (`lost::emptied`). If the word does not come within 2 s and one more was stopped since, the device
  is marked lost, as before this change, and the pass runs again on a fresh one. Without a stopped
  poll the answer is the old one.
- **The admission maps, one step more.** They are read in order, so a map without its word would hold
  up all later ones until the last frame. The oldest is now asked for as soon as enough folds are
  behind it, and only when a poll was stopped since.
- **The line on stderr (X b)** is gone for this panic, since the wait goes on. Every other panic keeps
  it.
- wgpu's words are matched by their beginning. Another wgpu that says it differently gives the old
  behaviour.
- **Three small points of the review:** the step offer's tests say when the window has an error (T1);
  the test of equal time stamps gives up after 30 slow tries (T2); a child that fails says where its
  folder is (T4).

## 2. The tests, each with the version that fails it (MEASURED)

"As main waits" is the same code without the mend; "first patch" is the mend without the review's X a.
Both come from one program with switches of its own ([plant.py](qf-waitlost/plant.py)), never shipped.

| Test (strehl-gpu, with the card) | Main's wait | First patch | Now |
| --- | --- | --- | --- |
| 32 waits of 5 microseconds beside four polling threads, 20 s | false loss after 155 rounds | - | no loss, 8 of 8 runs, up to 4,202 rounds |
| the same, with read-backs asked for beside them (the review's probe) | false loss after 39 rounds | - | passes, see below |
| the upload buffer's word went with a stopped poll | - | "was not re-mapped" | lost device |
| the admission maps' word, at the end and before it | - | "a copy did not finish" | lost device |
| the group check's read-back and its upload buffer | - | "the device never mapped it" | lost device; right again on a fresh one |
| which panic says a line on stderr | - | - | only one that ends the wait |

A run of these two tests says something only when wgpu stopped a poll in it, which hangs on the load;
each prints the number. Of the four library runs before the merge, 7 of the 8 tests met the moment (1
to 13 polls) and went on. In the two after it none did; there the probe beside the renders met it, 15
to 127 polls in each of 5 runs.

**The double case is not as rare as the review saw it.** Of 184,671 read-backs it lost one. Beside
renders and other lanes' jobs, the same test lost one in 8 of 10 runs, after 1,802 to 19,240
read-backs and 20 to 127 stopped polls. Every time the device was marked lost with the reason named,
and nothing else went wrong. In a run with less load, 47 stopped polls took none along. A render asks
for far fewer, and its slices are 250 ms.

## 3. Whole renders of made stacks (MEASURED)

[bytes.py](qf-waitlost/bytes.py): two made stacks (without and with shorter exposures), plain and with
the switches of the chosen pictures. The pixels of the picture and of the linear master are compared.

| What | Result |
| --- | --- |
| this program against main's, processor | equal, 4 of 4 |
| this program against main's, card | equal, 4 of 4 |
| card against processor | equal, 4 of 4 |
| control: one bit changed by hand | found, 2 of 2 |
| one word of the upload buffer thrown away, the stress test beside it on the card | the pass ran again on a fresh device; the same pixels, 2 of 2 |
| the same with the first patch | the render STOPPED, "GPU upload buffer was not re-mapped", 2 of 2 |
| one word of the admission maps thrown away, the desktop watching | the pass ran again on a fresh device; the same pixels, 2 of 2 |
| the same with the first patch | the live maps stopped, the render went on; the same pixels, 2 of 2 |

**One point of the review is not so.** It says that a missing word of the admission maps stops the
render. It does not: `merge_cmd.rs` turns the desktop's live maps off and goes on. Such a render now
runs its pass again instead, as it does on main today, and keeps the maps.

The two rows of the admission maps and the controls of section 2 are from the head before main's
e7aa61d6a was merged in; that merge changed none of the lines they test. The rest is from the merged
head.

## 4. Suites, on the merged head

It holds main's e7aa61d6a. "Card" means beside other lanes' jobs.

| Suite | Result |
| --- | --- |
| strehl-gpu with the card, without `timing` and `room` | each program 0 failed: 31 tests beside the library |
| its library, with the new tests | 2 runs, each 20 passed, 0 failed |
| strehl-cli library, card hidden | 857 passed, 0 failed, 39 ignored |
| strehl-ui (T1 and T2 are in it) | 2,218 passed, 0 failed, 68 ignored |

The first version of the two stress tests left the process's device behind, and two older tests of the
flag then failed in one of two runs. They let it go now; all six runs of the library since are clean,
four of them before the merge.

clippy is clean on strehl-gpu with all its targets. No timing was taken. No real stack was rendered.

## 5. Left

- A render that meets the double case still waits 10 s and folds its pass again, as today. The buffer
  is mapped all the same (the review, from wgpu's source), so a later lane could ask the buffer
  itself. Not tried.
- The group check's self-test runs once a process and keeps its answer. A loss just then leaves the
  group checks on the processor for the rest of the process. It was so before (VERIFIED by reading).
