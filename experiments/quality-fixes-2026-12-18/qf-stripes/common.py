"""The guard, the bench of this tree, and where the pictures lie. Everything outside qf-stripes is read only."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import json
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import cv2
import numpy as np
import bench
from bench import stripes
T = sys.modules['bench.stripes']
G, O = pathlib.Path('G:/strehl-work'), pathlib.Path('G:/strehl-work/qf-stripes')
F26, F27, C27, PIT, GL = G / 'finals-2026-12-26', G / 'finals-2026-12-27', G / 'qf-c27/masters', G / 'qf-pitcard/whole', G / 'qf-scarabglints'
ON = next((GL / 'whole/green-scarab').glob('hand-*')) / 'master.tiff'
# name: (file, x and y that are added to a master's place to come to this file's, the merge under it)
FINISHED = {'scarab chosen': (F26 / 'green-scarab-a2.tif', (44, -181), 'scarab merge, chosen'), 'scarab newer': (F27 / 'green-scarab-a2-glints.tif', (44, -181), 'scarab merge, newer'),
            'beetle chosen': (F26 / 'sternocera-b-deep.tiff', (0, 0), 'beetle merge, chosen'),
            'beetle newer': (F27 / 'black-jewel-beetle-CANDIDATE/sternocera-b-deep-newer-merge.tif', (0, 0), 'beetle merge, newer'),
            'second chosen': (F26 / 'cyphogastra-c-finished.tiff', (-100, -604), 'second merge, chosen')}
MERGES = {'scarab merge, chosen': C27 / 'green-scarab/ring-floor-hits/master.tiff', 'scarab merge, newer': GL / 'mixed-final/master.tiff', 'scarab pit cure': PIT / 'scarab-cure3/master.tiff',
          'scarab one exposure': ON, 'beetle merge, chosen': C27 / 'black-jewel-beetle/ring-floor-hits/master.tiff', 'beetle merge, newer': PIT / 'beetle-cure/master.tiff',
          'second merge, chosen': C27 / 'cyphogastra-night/ring-floor-hits/master.tiff', 'second crossed, chosen': C27 / 'cyphogastra-crossed/ring-floor-hits/master.tiff',
          'second pit cure': PIT / 'second-cure/master.tiff', 'second crossed pit cure': PIT / 'second-crossed-cure/master.tiff', 'second untied': PIT / 'second-untied/master.tiff'}


def light(what, name=''):
    """A picture ready to be cut, as the root of its light: .cut(x, y, wide, high) gives the file's own numbers, .root(..) its root."""
    return T._Read(what)
