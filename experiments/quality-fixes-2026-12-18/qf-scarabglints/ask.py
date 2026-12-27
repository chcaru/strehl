"""The first look at a new whole master, before any mix: python -B ask.py <master.tiff>    whose record, which switches, px that are no number, the restoration of both renders"""
from base import *
import importlib
X = importlib.import_module('mix-whole'); on = pathlib.Path(sys.argv[1])
X.named(on); print('the record is of this file,', X.sha(on)[:16], ', the program, the placement and exactly these switches:', ', '.join(f'{k}={v}' for k, v in X.ASKED.items()))
print('px that are no number: the new master', X.numbers(on), ', the cure\'s', X.numbers(MASTER['cure']))
a, b = X.kernels(on.with_name('render.log')), X.kernels(MASTER['cure'].with_name('render.log'))
for p, q in zip(a, b): print('  THE SAME' if p == q else '  new :', p if p != q else p[:150], *([] if p == q else ['\n  cure:', q]))
print(len(a), len(b)); X.lie(on)
