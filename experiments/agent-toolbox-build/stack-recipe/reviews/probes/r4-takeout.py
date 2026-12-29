"""Round four's cures, each taken out of a COPY and put back; the author's whole class of tests named for it runs between."""
import re, subprocess, sys; from pathlib import Path
B = Path(sys.argv[1]) / 'scripts/bench'; L, M, W = 'withstack_lay.py', 'withstack_make.py', 'withstack.py'
CURES = [
 ('E the sum', L, "entry == _sealed(entry) and ", ""), ('E the form of part', L, "isinstance(part, str) and re.fullmatch(r'\\.part-[0-9a-f]{12}', part)", "isinstance(part, str)"),
 ('E the form of name', L, "re.fullmatch(KEBAB, name) and isinstance(part", "isinstance(part"), ('E a plain way down', L, "_plain_way(k) and digest(v)", "digest(v)"),
 ('E the door is asked', L, "        door(real, lambda: digests(seen))\n        same", "        same"), ('E the fingerprint of the stack', L, "same = entry['stack'] == _known_by(real, seen)", "same = True"),
 ('E the bytes before a delete', L, "        if make.sha(at) == digest:\n", "        if True:\n"), ('E over a link', L, "if os.path.normcase(os.path.realpath(at)) != os.path.normcase(at) or not at.is_file():", "if not at.is_file():"),
 ('E a book that cannot be read', L, "    if (said := _json(file)) is None:\n", "    if (said := _json(file) or {}) is None:\n"), ('E a half file is named', L, "                    left.append(f'{NAME}/{folder}/{n}')", "                    pass"),
 ('E what was cut is known', L, "            tell(seen.hexdigest())\n", ""), ('E the time as it was held', L, " and entry['time'][1:] == held['.']", ""),
 ('D only what it made', M, "if work not in _here or os.listdir(work):", "if False:"), ('D never one that is there', M, "    except FileExistsError:\n        raise Refused('this working", "    except FileExistsError:\n        _here.add(real)\n        return real\n        raise Refused('this working"),
 ('D not over a link', M, "    if any(os.path.islink(p) or os.path.isjunction(p) for p in (given, *given.parents)):\n        raise Refused('the way to this", "    if False:\n        raise Refused('the way to this"),
 ('D not under shots', M, "            raise Refused('nothing is written among shots: this working", "            0 and Refused('nothing is written among shots: this working"), ('D only in the bench\'s places', M, "    if not any(real != pathlib.Path(r) and real.is_relative_to(r) for r in rooms):", "    if False:"),
 ('D icacls that is not there', M, "        except OSError:\n            raise Refused(f'icacls.exe", "        except ZeroDivisionError:\n            raise Refused(f'icacls.exe"), ('D icacls that failed', M, "        if ran.returncode:\n            raise Refused(f'the working", "        if False:\n            raise Refused(f'the working"),
 ('1 the temp folder is no link', W, " and not os.path.islink(made) and not os.path.isjunction(made)", ""), ('4 nothing written over', M, "    if os.path.lexists(to):\n        raise Refused(f'{to.name} is there", "    if False:\n        raise Refused(f'{to.name} is there"),
]
missed = 0
for what, file, old, new in CURES[7:]:
    at = B / file; whole = at.read_bytes(); text = whole.decode().replace('\r\n', '\n')
    if text.count(old) != 1: print(f'{what:<34} | NOT FOUND ONCE ({text.count(old)})', flush=True); continue
    try:
        at.write_text(text.replace(old, new), 'utf-8', newline='\n')
        r = subprocess.run([sys.executable, '-B', Path(sys.argv[1]) / 'scripts/test-bench-withstack.py', *[w for k in (('test_t_', 'test_o_a_file') if what[0] == 'E' else ('test_u_', 'test_t_', 'test_k_one', 'test_k_make')) for w in ('-k', k)]], capture_output=True, text=True, encoding='utf-8', errors='replace')
    finally: at.write_bytes(whole)
    end = r.stderr.strip().splitlines()[-1]; bad = sorted(set(re.findall(r'^(?:FAIL|ERROR): (\S+)', r.stderr, re.M))); missed += not bad
    print(f'{what:<34} | {"caught" if bad else "NOT CAUGHT"} | {end} {bad}', flush=True)
print('not caught:', missed)
