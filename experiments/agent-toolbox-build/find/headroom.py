"""Does a new call cost a round? Ask every state in which a lane had its ways of asking, with today's search, and look at the figure.

    python headroom.py FROM TO [--own]

FROM and TO are commits. For each commit between them that touched scripts/bench/ on any lane, the bench of that commit is taken as it
stood, first forms among them, and its words are asked the questions of THIS tree with the search of THIS tree. --own asks with the
search that the commit had, to compare. The figure is that of scripts/test-help.py: where no doubt is voiced, how often the first name is
right. It reads git and writes nothing but a folder among the temporary files. No program, no card.

It can be fooled: the questions are the kept ones, which whoever wrote the ways had read. And a lane's words are asked by the search that
came after them.
"""
import argparse
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
from bench import taken                                         # noqa: E402
from bench.asked import Asked                                   # noqa: E402


def git(*what):
    return subprocess.run(['git', '-C', str(ROOT), *what], capture_output=True, text=True, encoding='utf-8', check=True).stdout


def main():
    a = argparse.ArgumentParser()
    a.add_argument('start'), a.add_argument('end'), a.add_argument('--own', action='store_true')
    a = a.parse_args()
    sets = taken.kept(ROOT)
    right = {q: calls for rows in sets.values() for q, calls in rows}
    lowest = 1
    for sha in git('rev-list', '--reverse', '--topo-order', '--full-history', f'{a.start}..{a.end}', '--', 'scripts/bench').split():
        with taken.whole(ROOT, sha) as folder:
            if not (folder / 'scripts/bench/asked.txt').is_file():           # a lane that began before the search did
                print(f'{sha[:9]} has no ways of asking yet')
                continue
            tree = taken.Tree(folder, list(right))
        if a.own:
            answers = dict(zip(right, tree.answers))
        else:
            asker = Asked(tree.cards, tree.asked, tree.same)
            answers = {q: taken._answer(asker, q) for q in right}
        good, of = taken.figure(sets, answers)
        lowest = min(lowest, good / of)
        print(f'{sha[:9]} {good:4} of {of:4} {good / of:.3f}  {len(tree.asked.splitlines())} lines  {git("log", "-1", "--format=%s", sha).strip()[:90]}', flush=True)
    print(f'the lowest: {lowest:.3f}')


main()
