"""Round three's cures, each taken out of a COPY of the scripts and put back; the test named for it runs between."""
import re, subprocess, sys
from pathlib import Path
TREE = Path(sys.argv[1]); B = TREE / 'scripts/bench'; L, M, W = 'withstack_lay.py', 'withstack_make.py', 'withstack.py'
CURES = [
 ('A copy2 heard', M, "        elif event == '_winapi.CopyFile2': ", "        elif event == 'no': ", 'test_s_every'),
 ('A sqlite3 heard', M, "        elif event == 'sqlite3.connect' and", "        elif event == 'no' and", 'test_s_every'),
 ('A every reader and writer of OpenCV', M, "if n.startswith(('imread', 'imwrite', 'imcount')) or n in ('VideoCapture', 'VideoWriter', 'FileStorage'):", "if n in ('imread', 'imwrite'):", 'test_s_every'),
 ('A Windows takes the right to write', M, "    if os.name == 'nt':\n        _lower()\n", "", 'test_s_what_nobody'),
 ('A what it left unnamed', M, "    if more := sorted(", "    if more := [] and sorted(", 'test_s_what_nobody'),
 ('A the import of ctypes, when kept', W, "    if unheard := named & {*make.UNHEARD}:", "    if unheard := set():", 'test_s_what_nobody'),
 ('A the import of ctypes, when run', M, "    if unheard := named & {*UNHEARD}:", "    if unheard := set():", 'test_s_a_row_that_copies'),
 ('A a copy is no proof', W, "                if copied := read(turned / 'unmoved.json'):", "                if copied := []:", 'test_s_a_row_that_copies'),
 ('A a foreign recipe is asked too', W, "program, prove=new)", "program)", 'test_s_a_row_that_copies'),
 ('A a row that stumbles has looked', W, "at=turned, may_fail=True)", "at=turned)", 'test_s_a_row_that_does'),
 ('A icacls that failed refuses the row', M, "        if ran.returncode:\n            raise Refused('the working", "        if False:\n            raise Refused('the working", 'test_s'),
 ('B by their places', L, "    closed, make = _beside('closed'), _beside('withstack_make')", "    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n    import closed\n    import withstack_make as make", 'test_d_no_file_beside'),
 ('B only with -I', L, "if __name__ == '__main__' and not sys.flags.isolated:", "if False:", 'test_d_no_file_beside'),
 ('C asked before --row', M, "    for at in (a.out, a.work):                          # before anything else, whatever is asked\n        if at:\n            outside(at)\n    if a.row:\n        return _row(folder, a.row, pathlib.Path(a.work))\n",
      "    if a.row:\n        return _row(folder, a.row, pathlib.Path(a.work))\n    for at in (a.out, a.work):\n        if at:\n            outside(at)\n", 'test_k_one_row'),
 ('D the old time written down first', L, "    _note(kept, all_ | {key: begun})", "    pass", 'test_o_after'),
 ('D put right by the next call', W, "_ended_by_force(lay.place(stack)[0], mend=True)", "_ended_by_force(lay.place(stack)[0])", 'test_o_after'),
 ('D no laying on one that is open', L, "    if key in all_:", "    if False:", 'test_o_after'),
 ('D a true change keeps the new time', L, "    if not moved:                                       # else", "    if True:                                            # else", 'test_o_a_shot'),
 ('E a look names what is gone', W, "            gone = force + _gone(r)", "            gone = force", 'test_r_a_look'),
 ('E said before it is laid', W, "            print('\\n'.join(_not_kept(python)) or", "            print('' or", 'test_r_a_look'),
 ('E a broken file does not count', W, "        except (OSError, ValueError, StopIteration, zipfile.BadZipFile, zlib.error, EOFError):", "        except ZeroDivisionError:", 'test_r_a_look'),
 ('P the page says it', W, "That guards against\n        a mistake and not against intent", "That guards", 'test_the_pages'),
]
missed = 0
for what, file, old, new, test in CURES:
    at = B / file; whole = at.read_bytes(); text = whole.decode().replace('\r\n', '\n')
    if text.count(old) != 1: print(f'{what:<40} | NOT FOUND ONCE ({text.count(old)})', flush=True); continue
    try:
        at.write_text(text.replace(old, new), 'utf-8', newline='\n')
        r = subprocess.run([sys.executable, '-B', TREE / 'scripts/test-bench-withstack.py', '-k', test], capture_output=True, text=True, encoding='utf-8', errors='replace')
    finally: at.write_bytes(whole)
    end = r.stderr.strip().splitlines()[-1]; bad = re.findall(r'^(?:FAIL|ERROR): (\S+)', r.stderr, re.M); missed += not bad
    print(f'{what:<40} | {test:<24} | {"caught" if bad else "NOT CAUGHT"} | {end} {sorted(set(bad))}', flush=True)
print('not caught:', missed)
