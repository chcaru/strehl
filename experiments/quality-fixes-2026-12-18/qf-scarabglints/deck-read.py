"""python -B deck-read.py <deck> <answers.txt, `card: A|B|alike: words`>      the key opens with it, once"""
from base import *
from bench import judge
said = {int(a): b.strip() for a, b in (l.split(':', 1) for l in open(sys.argv[2], encoding='utf-8') if l.strip())}; r = judge(sys.argv[1]).read(said, by='one fresh agent', before=0); print(r)
for q in r.rows: print({k: v for k, v in q.items() if k in ('kind', 'at', 'n', 'check', 'new is', 'why', 'said')})
