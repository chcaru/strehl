"""One clause of the new code taken out at a time, in a copy of the tree, and the tests that ought to go red.

    mutants.py ids                      the names, one a line
    mutants.py apply TREE ID[,ID...]    the copy with that clause taken out (all others as they were), and prints the tests to run

What came of each stands in ../review-apart.md. `tests`: the file and what is asked of it; without names, all of it."""
import pathlib
import shutil
import sys

A, P = 'test-bench-apart.py', 'test-bench-panes.py'
M = {
    # ---- steps.py
    'read-only': ('steps', "if got.get('read_only'):", 'if False:', A, 'Unhealthy.test_a_line_is_damaged_and_then_shut_out WithoutSettings.test_a_history_that_was_carried_to_another_place_is_still_refused'),
    'no-program': ('steps', '            if any(p.is_file() for p in _files(S)[1:]):\n                raise\n', '', A, ''),
    'stamp': ('steps', 'if kept is None or kept[0] != _stamp(S):', 'if kept is None:', A, 'Off Over Unhealthy'),
    'beyond': ('steps', "beyond = {r.n for r in kept[2] if r.all.get('beyond_the_limit')}", 'beyond = set()', A, 'Unhealthy'),
    'refusal-out': ('steps', 'kept[key] = _state(S, None, want, gone)', 'kept[key] = _state(S, None, want)', A, 'Unhealthy'),
    'before-theirs': ('steps', 'if kept[key] is None and theirs:', 'if False:', A, 'Unhealthy.test_a_persons_undo_of_their_own'),
    'whole-first': ('steps', '_state(S, upto, want) or _state(S, None, want)', '_state(S, upto, want)', A, ''),
    'is-it-want': ('steps', "            if asks('report')['steps_on'] != want:\n                return None\n", '', A, ''),
    'signed': ('steps', 'author=S.author, size', "author='somebody else', size", A, 'Flat Off Unhealthy'),
    'frame-out': ('steps', "for word in ('crop', 'plate'):", 'for word in ():', A, ''),
    'work-gone': ('steps', '        shutil.rmtree(work, ignore_errors=True)', '        pass', A, 'Flat Off Unhealthy'),
    'pixels-gone': ('steps', '    if lost:\n', '    if False:\n', A, 'Unhealthy'),
    'no-place': ('steps', "b'\\n'.join(_of_no_place(out))", "b'\\n'.join(out)", A, 'WithoutSettings'),
    'no-place-check': ('steps', "if not mark or check != checked(body) + b'\"}':", 'if False:', A, ''),
    'no-place-stood': ('steps', "if not line.get('stood'):", 'if True:', A, ''),
    'late': ('steps', '    return [history._late(n, of) for n, of in S._without[key][1]]', '    return []', A, 'Unhealthy'),
    'taken-away': ('steps', "and str(p.get('off') or '').startswith('taken away')", "and p.get('off')", A, ''),
    'lowest-off': ('steps', "if below is None and its['ns']:", 'if False:', A, ''),
    'order': ('steps', 'rows = iter(order)', 'rows = iter(slots)', A, ''),
    'refused': ('steps', "    off = switched_off(stands)\n    if not off:\n        return None\n    try:", '    return None\n    try:', A, 'Unhealthy Over'),
    'since': ('steps', "    if since(S, stands):\n", '    if False:\n', A, 'Over'),
    'all-or-none': ('steps', "    if told:                                        # tried", '    if False:                                        # tried', A, 'Over'),
    'back-again': ('steps', "            history.undo(S, step=n, why='not all of it could be taken over')", '            pass', A, 'Over'),
    'still-on': ('steps', 'off = [n for n in switched_off(stands) if n in on]', 'off = switched_off(stands)', A, 'Over'),
    'merge-size': ('steps', 'if size != tuple(S.lying):', 'if False:', A, 'Merges'),
    'merge-record': ('steps', "if note.get('master_sha256') != ph.fingerprint(master) or 'set' not in note:", "if 'set' not in note:", A, 'Merges'),
    'waits': ('steps', "and r.state != 'waits'", '', A, 'Unhealthy'),
    'cut-line': ('steps', "for r in rows if r.act == 'cut'", "for r in rows if r.act == 'nothing'", A, 'Unhealthy'),
    # ---- compose.py
    'page-refuses': ('compose', 'if why := steps.refused(self.S, self._stand(d)):', 'if why := None:', A, 'Unhealthy Over'),
    'old-sheets-off': ('compose', "code['off'] = 'not named by the last run'\n                        p['seal']", "p['seal']", A, ''),
    'group-is-a-pane': ('compose', "if any((p['code'] or {}).get('group') == name for n, p in panes.items() if n != name):", 'if False:', P, ''),
    'pane-is-a-group': ('compose', 'if not group.strip() or group in panes or group == name or group in apart.OWN:', 'if False:', P, ''),
    'own-names': ('compose', '        if name in apart.OWN:', '        if False:', A, 'Pile Flat'),
    'others-step': ('compose', 'if what.S.name != self.S.name:', 'if False:', A, ''),
    'steps-kind': ('compose', 'if its is not None and not isinstance(its, steps.Steps):', 'if False:', A, 'Flat Unhealthy'),
    'disk': ('compose', 'if 2 * size > free:', 'if False:', P, 'Memory.test_no_room_for_the_pictures'),
    'room-apart': ('compose', '        self._room(k, drawing.size)\n', '', A, 'Pile Shown'),
    'outlines': ('compose', "if outlines and kind not in ('.svg', '.pdf'):", 'if False:', P, 'Told Second Back'),
    'bits': ('compose', 'if bits is not None and (not layered or bits not in (8, 16)):', 'if False:', P, 'Told Second Back'),
    'told-steps': ('compose', 'told += self._of_steps(stands, flat)', 'pass', A, 'Flat Unhealthy'),
    'the-guard': ('compose', '        closed.refuse(out)\n', '', P, 'Told'),
    # ---- panes.py
    'paths': ('panes', 'return [_no_path(line) for line in said]', 'return said', P, 'Told'),
    'marks-said': ('panes', "said.append(f'Marks of the photograph: {\", \".join(marks) or \"none\"}.')", 'pass', P, 'Told'),
    'thirty-thousand': ('panes', 'if max(W, H) > psd.LIMIT and not big:', 'if False:', P, 'Told'),
    'rows-by-dots': ('panes', '                 lambda q, sha, place, r: sha and r[\'sha\'] == sha and r[\'place\'] == place,\n', '', P, 'Changed'),
    'nobody-can-say': ('panes', '            if other:\n', '            if False:\n', P, 'Changed'),
    'odd-told': ('panes', "said += [f'{name!r}: {odd}' for odd in q.odd]", 'pass', P, 'Changed Back'),
    'opacity-told': ('panes', "said += [f'{name!r} shows only {100 * q.opacity:.0f} in 100'] if q.opacity < 1 else []", 'pass', P, 'Changed Back'),
    'group-told': ('panes', "if a['group'] != b['group']:", 'if False:', P, 'Changed Back'),
    'other-size': ('panes', 'if (round(drawing.size[0] * k), round(drawing.size[1] * k)) != (p.wide, p.high):', 'if False:', P, 'Changed Back'),
    'other-view': ('panes', "if table and list(np.ravel(was)) != list(np.ravel(c._view())):", 'if False:', P, 'Changed Back'),
    'table-form': ('panes', "and table.get('form') == FORM and all(", 'and all(', P, 'Changed Back'),
    'off-told': ('panes', "about += [f'  not in the file, for it is off: {\", \".join(map(repr, off))}'] if off else []", 'pass', P, 'Told'),
    # ---- psd.py
    'two-gigabytes': ('psd', 'if inside > 2 ** 31 and not big:', 'if False:', P, 'Told'),
    'folder-hidden': ('psd', 'one.hidden = one.hidden or any(f.hidden for f in round_)', 'pass', P, 'Back Changed'),
    'folder-opacity': ('psd', 'one.opacity *= f.opacity', 'pass', P, 'Back Changed'),
    'blend-odd': ('psd', "if blend not in (b'norm', b'pass') else []", 'if False else []', P, 'Back Changed'),
    'clipped-odd': ('psd', "odd = ['it is cut by the layer under it'] if clipped else []", 'odd = []', P, 'Back Changed'),
    'mask-odd': ('psd', "odd += ['it has a mask'] if n else []", 'pass', P, 'Back Changed'),
    'effects-odd': ('psd', "elif key in (b'lrFX', b'lfx2'):", 'elif False:', P, 'Back Changed'),
    'flat-length': ('psd', 'if how in (0, 1) and end - begin != size:', 'if False:', P, 'Changed'),
    'layers-end': ('psd', 'if here + n > stop or 0 < stop - here - n < 4:', 'if False:', P, 'Changed'),
    'layers-short': ('psd', 'if r.tell() < stop and any(r.take(stop - r.tell())):', 'if False:', P, 'Changed'),
    'ends-before': ('psd', 'if rect[2] < rect[0] or rect[3] < rect[1]:', 'if False:', P, 'Changed'),
    'row-long': ('psd', "    if len(out) != n:\n        raise ValueError('a row of dots is longer than its layer')\n", '', P, 'Changed'),
    'zip-diff': ('psd', '    if how == 3:', '    if False:', P, 'Back Changed'),
    'even-planes': ('psd', '_pad(_plane(a[..., c], big), 2)', '_plane(a[..., c], big)', P, 'Second'),
    # ---- apart.py, draw.py, laid.py
    'between': ('apart', '        if sheet in there:\n', '        if False:\n', A, 'Pile'),
    'same-master': ('apart', 'return a == b or known(a, p.source) and known(b, q.source)', 'return True', A, 'Pile'),
    'step-under': ('laid', "np.not_equal(*two(*at)).any(-1).astype(np.float32)", 'np.ones((at[1] - at[0], at[3] - at[2]), np.float32)', A, 'Flat'),
    'step-frame-key': ('laid', "return picture(S, of).key + ph.digest(S.state.get('frame'))", 'return picture(S, of).key', A, ''),
}

if __name__ == '__main__':
    if sys.argv[1] == 'ids':
        print('\n'.join(M))
    else:
        tree, ids = pathlib.Path(sys.argv[2]), sys.argv[3].split(',')
        for n in ('steps', 'compose', 'panes', 'psd', 'apart', 'laid'):
            shutil.copyfile(pathlib.Path(__file__).resolve().parents[5] / 'scripts/bench' / f'{n}.py', tree / 'scripts/bench' / f'{n}.py')
        for id_ in ids:
            name, old, new, file, tests = M[id_]
            f = tree / 'scripts/bench' / f'{name}.py'
            text = f.read_text('utf-8')
            if text.count(old) != 1:
                raise SystemExit(f'{id_}: the clause stands there {text.count(old)} times')
            f.write_text(text.replace(old, new), 'utf-8', newline='\n')
        print(file, tests if len(ids) == 1 else '')
