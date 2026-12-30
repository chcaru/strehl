"""Write down how likely the right answer of each kept question is, for the day that the weights were fitted: chances.txt beside this folder.

    python keep-chances.py          only in the commit that fits the weights anew. `asked.py taken` tells what has moved since by a tenth or more
"""
import pathlib

from common import A, T, cards, kept

right, _ = kept()
asker = A.Asked(cards())
out = pathlib.Path(__file__).resolve().parents[1] / 'chances.txt'
head = '# How likely the search held the right answer of each kept question to be when its weights were settled last.\n# Written by checks/keep-chances.py, anew only with the weights. `python scripts/asked.py taken` reads it.\n'
out.write_text(head + ''.join(f'{T._chance(asker, q, r):.3f} | {q}\n' for q, r in right.items()), encoding='utf-8', newline='\n')
print(len(right), 'questions')
