# Task A

You are in Strehl's repository, which merges focus stacks of insects. A photograph called `green-scarab` was
merged several times over some weeks, and the files lie about. Its person wants to go on with the best one.

**Which master should they take, and how do you know?** Answer in three lines: its name, what it was made with, and
what would be worse in the others. Say how many calls of the toolbox you needed.

- The toolbox is the Python package `scripts/bench`. In Python: `import sys; sys.path.insert(0, 'scripts')`, then
  `from bench.picture import *`; `help(name)` is the page of a call, and `bench.picture.__all__` lists them.
- Read those pages and nothing else: no records, no other files of the repository, no notes beside the masters.
- `BENCH_PROGRAM`, `BENCH_STORE` and `BENCH_LOCKS` are set for you. A call may wait some minutes for its turn.
- Pictures are files whose paths a call prints. Open them.
- Change nothing in the repository, and write nothing beside a master.
