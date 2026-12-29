"""The two mends that the reviewer proposes for round three, in a scratch copy, to see that they hold."""
from pathlib import Path
B = Path(r'G:\strehl-work\tb-review-stackrecipe\mendcopy\scripts\bench')
def put(f, old, new, n=1):
    t = (B / f).read_text('utf-8'); assert t.count(old) == n, (f, old, t.count(old)); (B / f).write_text(t.replace(old, new), 'utf-8', newline='\n')
M, L = 'withstack_make.py', 'withstack_lay.py'
# only an empty folder is ever marked, before anything lies in it; what comes later has the mark from its folder
put(M, "    tool = os.path.join(os.environ['SYSTEMROOT'], 'System32', 'icacls.exe')\n",
    "    ours = work / 'working-folder-of-a-recipe.txt'\n    if ours.is_file():\n        return\n    if any(work.iterdir()):\n        raise Refused('the working folder of the rows holds something already. Only an empty one is marked: name a new one')\n    tool = os.path.join(os.environ['SYSTEMROOT'], 'System32', 'icacls.exe')\n")
put(M, "                          'Name one on a disk of Windows\\'s own form, NTFS')\n", "                          'Name one on a disk of Windows\\'s own form, NTFS')\n    ours.write_text('', 'utf-8')\n")
put(M, "    settings = judged(m).get('how_to_work', {}) | m['switches']\n", "    settings = judged(m).get('how_to_work', {}) | m['switches']\n    _shut(work)\n")
put(M, "    import tifffile\n    for m in recipe(folder)['merge']:\n", "    import tifffile\n    _shut(other)\n    for m in recipe(folder)['merge']:\n")
# what the book of layings says is judged, and the door is asked before anything is put back
put(L, "        moved = _undo(real, was)\n", "        if not (re.fullmatch(r'\\.part-[0-9a-f]{12}', str(was.get('part'))) and re.fullmatch(KEBAB, str(was.get('name')))):\n            raise Refused('laying.json names what no laying makes. Nothing was put back: look at it')\n        door(real)\n        moved = _undo(real, was)\n")
