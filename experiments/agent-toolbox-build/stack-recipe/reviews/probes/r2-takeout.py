"""Each cure is taken out of a COPY of the scripts, the test named for it runs, and the cure is put back. A cure whose test still passes is not held."""
import os, re, subprocess, sys
from pathlib import Path
TREE = Path(sys.argv[1]); B = TREE / 'scripts/bench'; L, M, W = 'withstack_lay.py', 'withstack_make.py', 'withstack.py'
CURES = [
 ('1 time after success', L, "        os.utime(real, ns=(was.st_atime_ns, was.st_mtime_ns))\n        if moved", "        if moved", 'test_a_it_writes'),
 ('1 time after failure', L, "                os.utime(real, ns=(was.st_atime_ns, was.st_mtime_ns))\n    return", "                pass\n    return", 'test_o'),
 ('3 the way over a link', L, "if any(os.path.islink(p) or os.path.isjunction(p) for p in (given, *given.parents)):", "if False:", 'test_a_a_stack_over'),
 ('3 the row: folders and times', M, "'os.truncate', 'os.mkdir', 'os.rmdir', 'os.utime', 'os.chmod',", "'os.truncate',", 'test_a_a_row'),
 ('3 the stack looked at after a run', W, "        if moved_there := [n for n in lay.differs(before, lay.snapshot(pathlib.Path(stack), False)) if n != '.']:", "        if moved_there := []:", 'test_a_a_row'),
 ('3 a foreign merge judged', M, "            raise Refused(f'the merge {m[\"name\"]} asks for {w!r}. A", "            continue\n            raise Refused(f'the merge {m[\"name\"]} asks for {w!r}. A", 'test_k_a_recipe_from'),
 ('3 a switch that names a place', M, "if not isinstance(v, str) or re.search(r'[\\\\/:]', v):", "if False:", 'test_k_a_recipe_from'),
 ('3 make.py --out', M, "        if at:\n            outside(at)", "        pass", 'test_k_make_py'),
 ('3 run_recipe out=', W, "        make.outside(out)\n        closed.refuse(out)\n", "", 'test_k_make_py'),
 ('4 the bytes of the shots', L, "        likely = DOOR.get(hashlib", "        likely = likely[0] or DOOR.get(hashlib", 'test_d_no_file'),
 ('4 a process of its own', W, "                ran = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', lay.__file__, real, stage, name, room / 'before.json', _kept()],\n                                     env=render.clean(), stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', errors='replace')",
      "                lay.lay(real, stage, name, before, _kept()); ran = subprocess.run([sys.executable, '-c', ''])", 'test_d_no_script'),
 ('4 the folder of the rig', L, "if likely[0] != 'captured' and closed.CAPTURES", "if False and closed.CAPTURES", 'test_d_the_folder'),
 ("4 the desktop's own", L, "    for area in closed.areas():", "    for area in ():", 'test_d_the_folder'),
 ('10 the end', L, "        if end == 'none' or end is None:", "        if False:", 'test_m_only'),
 ('10 the kind', L, "        if said.get('capture_kind') != 'plan':", "        if False:", 'test_m_only'),
 ('10 still arriving', L, "    if any(p.name.endswith(('.partial', '.part', '.tmp')) for p in real.iterdir()):", "    if False:", 'test_m_only'),
 ('10 settled', L, "    if kind == 'captured' and time.time()", "    if False and time.time()", 'test_m_only'),
 ('10 one beside it runs', L, "            if time.time() - last < QUIET_H * 3600:", "            if False:", 'test_m_none'),
 ('5 the floor at the door', L, "    room(real, size_of(stage))\n", "", 'test_n'),
 ('5 the floor before it is made', W, "            lay.room(real, size)\n", "", 'test_n'),
 ('5 the floor at the start', W, "        lay.room(real, 0)\n", "", 'test_n'),
 ('6 changed since it began', L, "    if moved := differs(before, now):", "    if moved := []:", 'test_o'),
 ('6 changed while written', L, "        if moved := differs(now, snapshot(real), name):", "        if moved := []:", 'test_o'),
 ('6 packed under its real name', M, "for n in (name + '.straw', pathlib", "for n in (pathlib", 'test_j_a_shot'),
 ('6 compacted by its cause', M, "of = _straw(packed)", "of = (*_straw(packed)[:2], '')", 'test_j_a_compacted'),
 ('6 no reason helps a compacted stack', M, "    if n := sum(COMPACTED in m for m in moved):", "    if n := 0:", 'test_j_a_compacted'),
 ('6 another picture is not given', W, "        if out is not None and not same and not because:", "        if False:", 'test_q_another'),
 ('6 a stray variable', M, "    env = {k: v for k, v in os.environ.items() if k.upper() in KNOWS}", "    env = dict(os.environ)", 'test_q_no_variable'),
 ('6 a package in the list', W, "            return moved + make.others(r)", "            return moved", 'test_the_bench'),
 ('7 the words cleaned', W, "    raise Refused(_quiet(said, *stacks)) from None", "    raise Refused(said) from None", 'test_p'),
 ('7 one plain word', W, "if len(n) > 1 and n.casefold() not in TELLS_NOTHING]", "if re.search(r'\\d|[^\\w]', n)]", 'test_e_a'),
 ('P the fingerprint of packages', M, "            out[n] = f'{of.version}, files {files_of(of.read_text(\"RECORD\") or \"\")}'", "            out[n] = f'{of.version}, files {\"0\" * 16}'", 'test_r'),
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
    print(f'{what:<40} | {test:<22} | {"caught" if bad else "NOT CAUGHT"} | {end} {sorted(set(bad))}', flush=True)
r = subprocess.run([sys.executable, '-B', TREE / 'scripts/test-bench-withstack.py', '-k', 'test_a_it_writes', '-k', 'test_d', '-k', 'test_o'], capture_output=True, text=True)
print('put back:', r.stderr.strip().splitlines()[-1], '| not caught:', missed)
