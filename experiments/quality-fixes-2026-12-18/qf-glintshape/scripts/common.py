"""Where things lie, and one opening of a kept window."""
import os, pathlib, numpy as np, bench
OUT = pathlib.Path('G:/strehl-work/qf-glintshape'); STORE = pathlib.Path('G:/strehl-work/tb3-window/store3'); REF = pathlib.Path('G:/strehl-work/qf-pitdiscs/ref')
MENDED = os.environ.get('PLANES') == 'mended'                                          # the scarab's window whose planes are joined with STREHL_HIGHLIGHT_EDGE=long: everything of it goes to a folder of its own
if MENDED: OUT = OUT / 'mended'
def folder(name): return pathlib.Path('G:/strehl-work/qf-joinblack/judge/store/scarab-long') if MENDED and name == 'scarab' else STORE / name
EDGE = dict(beetle=300, scarab=200, dragonfly=684)
def window(name): return bench.Window(folder(name), store=OUT / 'store').wide            # what a fold writes goes to a store of this lane's own
