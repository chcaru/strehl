"""Native crops of the wings (half-size px of the prototype): engine, both layers added, each layer alone."""
import sys
import numpy as np
import columns as C
import look
EV, BLACK, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
R = []
for a in sys.argv[4:]:
    x, y, w, h = map(int, a.split(','))
    R.append(look.row([look.label(look.show(np.array(np.load(C.ROOT / 'render' / ('part-%s.npy' % k), mmap_mode='r')[y:y + h, x:x + w]), None, EV, BLACK), t) for k, t in (('both', 'engine %d,%d' % (x, y)), ('sum', 'both layers'), ('left', 'far wing alone'), ('right', 'near wing alone'))]))
look.save(out, look.grid(R))
