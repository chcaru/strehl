"""What the mix costs against the cure, by the bench's `price`: python -B costs.py <window> ...    Green exact, red and blue nearly."""
from base import *

for name in sys.argv[1:]:
    w = arms.place(name, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; on = np.load(G / 'out' / f'{ON}-{name}.npy'); cure = strip(MASTER['cure'], y0, x0, h, wd)
    import mask as M
    m = M.rule(on, cure); cam = lambda v: v @ M.CAMERA * 14848
    print('##', name, '\n', bench.price(w, cam(cure), cam(M.mix(on, cure, m)))); print('the same for `on` everywhere\n', bench.price(w, cam(cure), cam(on)), flush=True)
