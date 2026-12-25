"""How light the px are that "flat" gives back on the butterfly, with the owner's saved settings. tables/butterfly.txt"""
import importlib

import numpy as np

import common as K
import cure
import develop as D
from measure import T, worst

importlib.import_module('held-out')                # names the masters
D.RECIPE['butterfly'] = D.G / 'tb4-trial-butterfly/rec/owner.json'
for a in ('off', 'on'):
    D.develop('butterfly', a)
n, off = cure.cured('butterfly', 'flat'), K.top('butterfly', 'off')
b = (K.top('butterfly', 'on') == 0) & (n <= 0)
c = K.code(off)[b]
text = ('px at 0 today that the rule gives back wholly: %d ; not 0 then: %d ; their codes of 255, 50 / 95 / 99 / 100 %%: %s\nmost of them, x, y, px in 64: %s\n'
        % (b.sum(), (off[b] > 0).sum(), np.percentile(c, [50, 95, 99, 100]), worst(b, 6)))
print(text)
(T / 'butterfly.txt').write_text(text, 'utf-8', newline='\n')
