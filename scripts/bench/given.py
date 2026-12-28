"""STREHL_RESTORE_FROM hands the engine the restoration that another render designed. Did it take it? No call lives here.

An engine that is older than the switch passes over it in silence, and its picture looks like one that was made under it. A newer
one says in one line which file it took, by the hash of what it holds. So a job that sets the switch counts only with that line.
"""
import hashlib
import pathlib
import re

SWITCH = 'STREHL_RESTORE_FROM'
TOOK = re.compile(r'^optical restore *: ON, with the kernels of (.+) \(STREHL_RESTORE_FROM, sha256 ([0-9a-f]{64});', re.M)


def asked(*settings, cwd=None):
    """(the file, the hash of what it holds now) that a job is told to take, or None. `settings`: its switches, the words of its
    command with --set among them, or a whole recipe. Ask before the job runs: a render may write that very file anew."""
    for s in settings:
        if isinstance(s, dict):                     # of a recipe, the two tables that set switches: a note elsewhere may bear the same word
            engine = s.get('engine')
            tables = (s, s.get('merge'), engine.get('settings') if isinstance(engine, dict) else None)
            named = next((t[k] for t in tables if isinstance(t, dict) for k in (SWITCH, 'restore_from') if t.get(k)), None)
        else:
            named = next((str(w).partition('=')[2] for w in s if str(w).startswith(SWITCH + '=')), None)
        if isinstance(named, str) and named.strip():
            file = pathlib.Path(cwd or '.') / named
            return file, hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else None
    return None


def lines(said):
    """All that the engine said of its restoration."""
    return [' '.join(part.split()) for part in re.findall(r'^optical restore *: .*(?:\n {8,}\S.*)*', said, re.M)]


def refusal(asked, said, program):
    """Why what a job made is not what was asked for, in words; '' where the engine says that it took that file."""
    if not asked:
        return ''
    file, sha = asked
    took = TOOK.findall(said)
    if any(its == sha for _, its in took):
        return ''
    if took:
        return (f'{SWITCH} names {file}, and the engine took another content under that name, sha256 {took[-1][1][:12]} and not '
                f'{str(sha)[:12]}: it was changed as the job began. Do not use what was made. Call again')
    return (f'{SWITCH} names {file}, and {program} did not say that it took it. It is older than that switch, or this job restores '
            'nothing: what it made lacks that restoration, so do not use it. Build a program from this source and name it in '
            'BENCH_PROGRAM')
