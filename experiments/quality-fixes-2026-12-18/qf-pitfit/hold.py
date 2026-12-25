"""One heavy job in its turn under the PC's lock, its words told at the end.    python -B hold.py <name> <GB free> <command ...>"""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench import render                                                         # noqa: E402

name, need, *command = sys.argv[1:]
seen = render.run(name, float(need), command, cwd=os.getcwd(), env=dict(os.environ))
print((render.home() / 'log' / (name + '.log')).read_text(encoding='utf-8', errors='replace'))
sys.exit(seen['exit'])
