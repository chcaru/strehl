"""What no slider arm can do: lift the skin four stops and leave each flash at its true brightness.
The same light is shown twice, once with white at the screen's white and once four stops down, which is
what a bright screen has in hand above white.     python make-flash.py"""
from common import *
import looks

s = Session(EXE); open_subject(s, 'jewel')
white = s.pictures['jewel']['baseline']['white'] - s.pictures['jewel']['baseline']['black']
code = lambda v: (lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055))(np.clip(v, 0, 1))
arms = {'captured': lambda w: w.light, 'exposure +4': lambda w: w.light * 16.0, 'lit': looks.lit}
R = [3950, 1900, 4350, 2300]
v = {k: np.rot90(s.run(a, 'jewel', rect=R)) / white for k, a in arms.items()}
save(row(*[row(*[code(x * 2.0 ** -d) for x in v.values()]) for d in (0, 4)], axis=0), 'pictures/jewel-flash.png')
Y = {k: np.maximum(x @ [.2126, .7152, .0722], 1e-9) for k, x in v.items()}
c = Y['captured']
for name, m in (('skin (captured under 1/64 of white)', c < 1 / 64), ('flash (captured over white)', c > 1)):
    print(f"{name}: {m.sum()} places; median light in units of white: " + ', '.join(f'{k} {np.median(y[m]):.4f}' for k, y in Y.items()) + '; greatest: ' + ', '.join(f'{y[m].max():.2f}' for y in Y.values()))
o = np.argsort(c.ravel())[::50]
print('order of light kept: rank agreement', f"{np.corrcoef(np.argsort(np.argsort(c.ravel()[o])), np.argsort(np.argsort(Y['lit'].ravel()[o])))[0, 1]:.4f}", 'word', s.last['word'])
s.close()
