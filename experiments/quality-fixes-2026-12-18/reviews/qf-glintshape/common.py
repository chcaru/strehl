"""The lane's common.py with a store of mine: nothing is written in its folder"""
import pathlib, bench
OUT = pathlib.Path('G:/strehl-work/qf-glintshape'); STORE = pathlib.Path('G:/strehl-work/tb3-window/store3'); REF = pathlib.Path('G:/strehl-work/qf-pitdiscs/ref')
EDGE = dict(beetle=300, scarab=200, dragonfly=684)
def window(name): return bench.Window(STORE / name, store=pathlib.Path('G:/strehl-work/qf-review-pitfit/store')).wide
