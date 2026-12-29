"""The count of the blind deck, from a copy of it in the reviewer's scratch."""
from base import *
import pathlib; from bench import judge
H = pathlib.Path(__file__).resolve().parents[1]; a = {int(l.split()[0]): l.split()[1] for l in (H / 'blind-answers.txt').read_text().splitlines()}
r = judge('G:/strehl-work/qf-review-mends/deck').read(a, by='second reader', before=0); print(r); print({k: v for k, v in vars(r).items() if k != 'rows'})
for q in getattr(r, 'rows', []): print(q)
