# The first screen: two designs on trial

Neither is switched on. `BENCH_SCREEN=tasks python scripts/bench` shows the one,
`BENCH_SCREEN=columns python scripts/bench` the other. Without that name, or with another, the
screen is the one that stood before. The designs lie in `scripts/bench/screens.py`.

## What the screen is for

An agent with a task in hand types `python scripts/bench` once, at the start, and then works for
hours. From the screen it has to learn two things: that there is a call for what it is about to
write by hand, and its name. It does not study the screen and does not come back to it. So the
screen must answer "I want to do this", and not "what does this call do". ARGUED, from what the
lanes reported.

Today's screen gives 20 calls a line of their own, in groups named by what the code touches. The
others stand under "More pages", most of them as bare names. Two picture lanes read `texture`,
`foreign` and `seam` there and wrote the same by hand. Each lane with a new call then fought for a
hint, and took it from another call.

## The two designs

**`tasks`**: one line for a thing that people want, with the calls for it. A hint of a few words
parts a call from its neighbours on that line, and only there. A new call joins a line and costs
some 25 letters, and often no line.

**`columns`**: two calls a line, each with at most forty letters on what it does. It is today's
screen with a line for everybody. A new call costs half a line.

In both, a call that nobody placed is still named, at the end. Both keep the first lines and the
last line of today's screen, and the words that tests hold.

## The measure

MEASURED with `python screen.py`, on the 126 questions of the held-out sets that have a right call.
The reader is a program that has the words beside each name on the screen, the line or the group
over it, and `same-words.txt`: no page, no way of asking.

| Screen | Lines | Letters | Bare names | First name right | One of three right |
| --- | --- | --- | --- | --- | --- |
| today | 45 | 3553 | 32 of 58 | 22 of 126 | 30 of 126 |
| `tasks` | 38 | 3252 | 0 of 64 | 35 of 126 | 51 of 126 |
| `columns` | 40 | 3673 | 11 of 64 | 28 of 126 | 51 of 126 |

`tasks` counts a name without a hint as not bare, for the line itself says what it is for.

Three calls came to main later, for the recipe of a picture, and have a line in both. MEASURED in the
same way after that:

| Screen | Lines | Letters | Bare names | First name right | One of three right |
| --- | --- | --- | --- | --- | --- |
| today | 45 | 3553 | 38 of 61 | 22 of 126 | 30 of 126 |
| `tasks` | 39 | 3361 | 0 of 67 | 31 of 126 | 47 of 126 |
| `columns` | 41 | 3852 | 11 of 67 | 26 of 126 | 48 of 126 |

Both designs lose a few, for the new hints have words of the old ones, "picture" and "again". Today's
screen loses none, for there the new names stand bare.

**How this can be fooled.** The reader is weaker than an agent, which knows that a hair in the way
is no haircut. The questions were written by others, but I had read them before I wrote the designs.
I put no word in for one of them that I know of, and cannot prove it. A difference of a few
questions says nothing; 51 against 30 does say something. No agent has read any of the three: my
brief gave me none. `python screen.py --sheet tasks` prints a screen with the questions under it and
no answers, and `--sheet today` the same for today's, so a fresh reader can do it by hand. That is
the test to believe.

## Room for ten more

VERIFIED by a test: with ten more calls that nobody placed, both stay at 45 lines or fewer. The same
test gives ten calls a hint each, on ten lines of the list.

For `tasks` that failed at first: with hints of 24 letters it came to 46 lines, and then to 47. The
test now gives each new call the length that a call and its hint have on average, 25 letters in all,
and so it passes. So `tasks` holds ten more if their hints are as short as those there. MEASURED,
300 throws by lot of ten such calls onto its lines: 286 stayed at 45 or fewer, 14 needed 46 or 47.
Then a hint has to lose a word.

`columns` holds eleven more at 45 lines, MEASURED with a hint of 38 letters each. The twelfth makes
46.

These numbers are from when the designs were drawn, with 49 calls. The test holds that promise, 59 in
all. It first asked for ten more than there are at the time, and so the first lane that brought calls
tripped it. Three of the ten are used now, and seven are left.

## The tests that hold the words

In `scripts/test-help.py`: `test_a_design_on_trial_is_seen_only_by_who_names_it`,
`test_a_design_on_trial_names_every_call_and_keeps_the_words_that_are_held` and
`test_a_design_on_trial_has_room_for_ten_more_calls`. They hold the names of all calls and pages, 45
lines, 110 letters a line, "render (a whole stack under a switch)", "python (what to install)",
"author='...'" and "draft".

## My advice

`tasks`. It is the shortest, names every call with a reason, and a new call joins its neighbours
instead of standing in a queue of names. Before it becomes the screen, two or three fresh agents
should be given a sheet each. ARGUED.
