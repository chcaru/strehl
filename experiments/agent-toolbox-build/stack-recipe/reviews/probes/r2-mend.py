"""The three small mends that the reviewer proposes, in a scratch copy, to see that they hold."""
from pathlib import Path
B = Path(r'G:\strehl-work\tb-review-stackrecipe\mend\scripts\bench')
def put(f, old, new):
    t = (B / f).read_text('utf-8'); assert t.count(old) == 1, (f, old, t.count(old)); (B / f).write_text(t.replace(old, new), 'utf-8', newline='\n')
put('withstack_make.py', "        elif event in ('os.rename', 'os.link',", "        elif event == '_winapi.CopyFile2':\n            ask(os.fsdecode(given[0]), False)\n            ask(os.fsdecode(given[1]), True)\n        elif event == 'sqlite3.connect':\n            ask(os.fsdecode(given[0]), True)\n        elif event in ('os.rename', 'os.link',")
put('withstack_make.py', "    if a.row:\n        return _row(folder, a.row, pathlib.Path(a.work))\n    r, shots = recipe(folder), pathlib.Path(a.shots or folder.parents[1])\n    for at in (a.out, a.work):\n        if at:\n            outside(at)\n",
    "    for at in (a.out, a.work):\n        if at:\n            outside(at)\n    if a.row:\n        return _row(folder, a.row, pathlib.Path(a.work))\n    r, shots = recipe(folder), pathlib.Path(a.shots or folder.parents[1])\n")
put('withstack_lay.py', "    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n    import closed\n    import withstack_make as make\n",
    "    import importlib.util\n\n    def _beside(name):\n        of = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + '.py'))\n        of.loader.exec_module(it := importlib.util.module_from_spec(of))\n        return it\n    closed, make = _beside('closed'), _beside('withstack_make')\n")
