"""Where things lie, and one opening of a kept window."""
import pathlib, numpy as np, bench
OUT = pathlib.Path('G:/strehl-work/qf-glintshape'); STORE = pathlib.Path('G:/strehl-work/tb3-window/store3'); REF = pathlib.Path('G:/strehl-work/qf-pitdiscs/ref')
EDGE = dict(beetle=300, scarab=200, dragonfly=684)
def window(name): return bench.Window(STORE / name, store=OUT / 'store').wide            # what a fold writes goes to a store of this lane's own
