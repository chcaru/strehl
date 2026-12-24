"""One text over two sets. `joined` folds 131 focus planes (folds.py) and, below, five exposures made
from one picture.     python make-axis.py"""
from common import *
import looks, develop
s = Session(EXE); open_subject(s, 'jewel')
def coded(look):
    def f(w):
        x = develop.srgb_code(high(look(w), 0.0))
        return x + (x * x * (3.0 - 2.0 * x) - x) * w.baseline['contrast']
    return f
v = np.rot90(s.run(coded(looks.exposures), 'jewel', zoom=2))
print(s.last['steps'], 'steps', round(s.last['run_ms']), 'ms', s.last['word'])
save(v, SCRATCH + '/axis.png')
save(np.asarray(Image.fromarray(code8(v)).resize((1000, 1500), Image.LANCZOS)), 'pictures/jewel-exposures.jpg', quality=92)
s.close()
