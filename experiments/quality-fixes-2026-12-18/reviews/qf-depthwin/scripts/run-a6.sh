#!/usr/bin/env bash
# Line 1c: whole-frame speckle maps, today and the prototype, and the planted control.
set -u
S=/c/strehl-scratch/impl/qf-review-depthwin
A=/c/strehl-scratch/impl/qf-depthwin/work
T=$S/tables
cd $S/scripts
{
python -I wfspeckle.py map $T/speck-Loff.npz $A/Loff/master.tiff; echo "exit $?"
python -I wfspeckle.py map $T/speck-Lwin2.npz $A/Lwin2/master.tiff; echo "exit $?"
python -I wfspeckle.py map $T/speck-Doff.npz $A/Doff/master.tiff; echo "exit $?"
python -I wfspeckle.py map $T/speck-Dwin3.npz $A/Dwin3/master.tiff; echo "exit $?"
python -I wfspeckle.py plant $A/Loff/master.tiff 4080 5320 80 230; echo "exit $?"
python -I -c "
import numpy as np
for a, b in (('Loff', 'Lwin2'), ('Doff', 'Dwin3')):
    x, y = np.load('$T/speck-%s.npz' % a)['any'], np.load('$T/speck-%s.npz' % b)['any']
    d = y.astype(int) - x.astype(int)
    print('%s -> %s: total any %d -> %d; tiles up by 40 or more %d, down by 40 or more %d; largest rise %d at tile %s' % (
        a, b, x.sum(), y.sum(), (d >= 40).sum(), (d <= -40).sum(), d.max(), np.unravel_index(d.argmax(), d.shape)))
"; echo "exit $?"
} > $T/pl-speckle-map.txt 2>&1
echo done
