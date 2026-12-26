"""Pages of crops of the places that hand.py flagged.   python pages.py <subject> [stops] [skip]"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402

import look                                                                                                                     # noqa: E402

mat.guard()
s, stops, skip = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
m = np.load('G:/strehl-work/qf-hunt2/h3/hand-%s.npy' % s)[skip:skip + 7]
look.page('G:/strehl-work/qf-hunt2/h3/hand-%s-%d.jpg' % (s, skip), s, 80, 3, stops, [(int(a[0]), int(a[1])) for a in m], ['%d %s%dx%d' % (skip + i + 1, 'ul'[int(a[4])], a[5], a[6]) for i, a in enumerate(m)])
