import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r9 import *
new = lambda s: v9(s, core=.5)
table({'g1': v1, 'new': new, 'new .14': lambda s: v9(s, .14, core=.5), 'new .18': lambda s: v9(s, .18, core=.5), 'new more.3': lambda s: v9(s, more=.3, core=.5)})
run({'g1': v1, 'new': new}, 'work/r10.png')
