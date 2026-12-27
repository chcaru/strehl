import sys, pathlib, io, contextlib
from bench import judge
R = pathlib.Path('G:/strehl-work/tb-review-judge'); W = 'G:/strehl-work/qf-pitcard/whole/'; S = 'G:/strehl-work/tb3-window/store3/'
sc = [S+'scarab', S+'300be2a2eb35247acef07706', S+'0d51e8906c6fe35784abf9c0']
with contextlib.redirect_stdout(io.StringIO()) as s:
    d = judge(R/'d/n1', {'the first': W+'scarab-unset', 'the second': W+'scarab-cure3'}, shots=sc, settings={'exposure': .5})
(R/'n1-made.txt').write_text(s.getvalue(), 'utf-8'); print(d.cards, 'cards made')
