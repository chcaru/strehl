import sys, pathlib, io, contextlib, shutil
from bench import judge
R = pathlib.Path('G:/strehl-work/tb-review-judge'); W = 'G:/strehl-work/qf-pitcard/whole/'; S = 'G:/strehl-work/tb3-window/store3/'
sc = [S+'scarab', S+'300be2a2eb35247acef07706', S+'0d51e8906c6fe35784abf9c0']
what = {'k1': (W+'scarab-cure3', R/'m/soft-scarab', sc, {'exposure': .5}), 'k2': (W+'beetle-unset', R/'m/soft-beetle2', [S+'beetle'], None),
        'k3': (R/'m/grain-1', R/'m/grain-2', sc, {'exposure': .5}), 'k4': (W+'scarab-cure3', R/'m/grain-1', sc, {'exposure': .5})}[sys.argv[1]]
(R/'d').mkdir(exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()) as s:
    d = judge(R/'d'/sys.argv[1], {'the one': what[0], 'the other': what[1]}, shots=what[2], settings=what[3])
(R/f'{sys.argv[1]}-made.txt').write_text(s.getvalue(), 'utf-8'); print(d.cards, 'cards made')
