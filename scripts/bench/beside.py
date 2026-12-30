"""The studies that were made of a photograph, kept by photograph, and one page over all of them.

    BENCH_HOME/studies/<photograph>/<study>-1/      what came out of one run, with `version.json` and `program/`
    BENCH_HOME/studies/index.html                   the page, opened from disk; its small pictures lie in .view/

The design's place is a folder beside the photograph itself. That lies in the person's library or among the shots, where nothing of
the bench is written, so that place waits for the person's word. Until then there is one place, BENCH_HOME, and no switch for another.

`version.json` says of what the study was made: the master, the settings and each other file by fingerprint and never by copy, what was
typed, and the fingerprints of the program and of the shared files, which lie in `program/` as they ran.
"""
import contextlib
import html
import importlib
import io
import json
import os
import pathlib
import re
import sys
import tempfile
import time

from . import closed, photograph as ph, render

NOTE, KEPT, VIEW = 'version.json', 'program', 'index.html'
SIDE = 480                                                  # px: the longer side of a small picture on the page
PICTURES = ('.jpg', '.jpeg', '.png', '.webp')
OPENS = ('.html', *PICTURES, '.tif', '.tiff', '.pdf', '.svg', '.mp4', '.webm')         # what a study leaves, best first


def _refused(why):
    from .shelf import Refused
    return Refused(why)


def home(must=True):
    """BENCH_HOME/studies, or None where BENCH_HOME is not set and nobody must have it. Refused in and beside a capture folder, in the
    library and in the desktop's own folders: the bench's one check says so, and it follows links."""
    if not os.environ.get('BENCH_HOME'):
        if must:
            raise _refused('BENCH_HOME names no folder of your own: the studies of a photograph are kept there')
        return None
    try:
        at = pathlib.Path(os.path.realpath(render.home()))
        shots = next((d for d in closed.listed(at.parent) if d.is_dir() and closed.is_capture(d.path)), None)
    except (render.Refused, OSError, ValueError) as why:
        raise _refused(str(why)) from None
    if shots:
        raise _refused(f'BENCH_HOME lies beside the capture folder {shots.name}. Name a folder of your own that lies elsewhere')
    return at / 'studies'


def of(S):
    """The folder of one photograph. Its name ends in a code of where the photograph lies: two files called alike have two folders, and one file
    named in two ways has one."""
    first = pathlib.Path(([*(getattr(S, 'entry', None) or {}).get('renders', [])] or [S.master])[0])
    code = ph.digest(os.path.normcase(first.resolve()))[:8]
    name = re.sub(r'-' + code + '$', '', str(getattr(S, 'name', '') or first.stem))
    return home() / f"{re.sub(r'[^A-Za-z0-9]+', '-', name).strip('-')[:60] or 'photograph'}-{code}"


def _print_of(path):
    path = pathlib.Path(path)
    if path.is_dir():                                       # a kept window: what names it is its own list
        path = next((path / n for n in ('window.json', 'made.json') if (path / n).is_file()), path)
    return ph.fingerprint(path) if path.is_file() else ''


def _settings(S):
    try:
        return getattr(S, 'settings_file', None)
    except OSError:
        return None


def keep(S, s, shared, given, out):
    """Writes beside what a run made: the program as it ran, and of what it was made."""
    from .shelf import _git, card_text, mark_of
    closed.folder(out)
    whole = s.files | {'study.toml': card_text(s.card).encode('utf-8')}          # a program sees `needs` alone; who makes it again needs the card
    for name, body in [*shared.items(), *((f'{s.name}/{n}', b) for n, b in whole.items())]:
        file = out / KEPT / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(body)
    files = {}
    for k, v in given.items():
        for f in v if isinstance(v, (list, tuple)) else [v]:
            if isinstance(f, (str, os.PathLike)) and str(f) and pathlib.Path(f).exists():
                files[str(pathlib.Path(f).resolve())] = _print_of(f)
    settings = _settings(S)
    note = {'photograph': str(getattr(S, 'name', '') or pathlib.Path(S.master).stem), 'study': s.name, 'text': s.mark, 'author': s.author,
            'shared': {n: mark_of({n: b}) for n, b in shared.items()}, 'answers': s.card['answers'], 'made': time.strftime('%Y-%m-%d'),
            'master': [str(pathlib.Path(S.master).resolve()), _print_of(S.master)],
            'settings': [str(pathlib.Path(settings).resolve()), _print_of(settings)] if settings else [],
            'given': {k: [str(f) for f in v] if isinstance(v, (list, tuple)) else v if isinstance(v, (int, float, bool)) else str(v)
                      for k, v in given.items()},
            'files': files, 'bench': _git('rev-parse', '--short=9', 'HEAD').strip()}
    ph.write(out / NOTE, note)


def again(folder, out):
    """Makes a kept study once more, from its own folder and into the new folder `out`: the same program on the same files. It says what is
    no longer as it was, and then makes nothing."""
    st = importlib.import_module('.studies', __package__)             # the module: `bench.studies` is the call of that name
    folder = pathlib.Path(folder)
    note = _read(folder)
    if not note:
        raise _refused(f'{folder.name} has no {NOTE} that can be read, so nobody can say of what it was made')
    changed = [pathlib.Path(f).name for f, was in note['files'].items() if not pathlib.Path(f).exists() or _print_of(f) != was]
    if changed:
        raise _refused(f"it was made of files that are no longer as they were: {', '.join(changed)}. studies({note['study']!r}, on=S) makes a new one")
    kept = st.Study(folder / KEPT / note['study'])
    if kept.mark != note['text']:
        raise _refused(f"the program in {folder.name}/{KEPT} is not the one that made it")
    now = {n: st.SH.mark_of({n: b}) for n, b in st.shared().items()}
    if other := [n for n, mark in note['shared'].items() if now.get(n) != mark]:
        print(f"bench: {', '.join(other)} changed since it was made, so its pixels may differ")
    same = [s for s in st.every() if (s.name, s.mark) == (kept.name, kept.mark)]
    return st.run(same[0] if same else kept, note['given'], out)          # an older text of ours waits for a word, as every other text does


# --- what lies there --------------------------------------------------------------------------------------------------

def _read(folder):
    """What version.json says, or None: a damaged one is no reason to hide the others."""
    try:
        note = json.loads((folder / NOTE).read_text('utf-8'))
        good = (isinstance(note, dict) and all(isinstance(note[k], str) for k in ('photograph', 'study', 'text', 'author', 'answers', 'made'))
                and all(isinstance(note[k], dict) for k in ('given', 'files', 'shared'))
                and len(note['master']) == 2 and len(note['settings']) in (0, 2) and all(isinstance(v, str) for v in note['master'] + note['settings']))
        return note if good else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _where(path):
    """'there', 'not there', or 'unseen' where nobody can say it: its disk is off, or it may not be read."""
    path = pathlib.Path(path)
    try:
        os.stat(path)
        return 'there'
    except FileNotFoundError:
        try:
            os.stat(path.anchor)
            return 'not there'
        except OSError:
            return 'unseen'
    except (OSError, ValueError):
        return 'unseen'


def _state(note):
    """What became of the photograph since, in words, or ''."""
    was, mark = note['master']
    at = _where(was)
    if at != 'there':
        return ('its photograph is not where it was: deleted, moved, or under another name' if at == 'not there'
                else 'its photograph lies on a disk that cannot be looked at now')
    try:
        if _print_of(was) != mark:
            return 'of an older version: the merge has changed since'
        if note['settings']:
            now = _where(note['settings'][0])
            if now == 'there' and _print_of(note['settings'][0]) != note['settings'][1]:
                return 'of an older version: the settings have changed since'
    except OSError:
        return 'its photograph cannot be read now'
    return ''


def _files(folder):
    """The files that a run left, those that somebody opens first in front."""
    some = []
    for f in closed.listed(folder):
        if f.is_file() and f.name not in (NOTE, 'made.json') and pathlib.Path(f.name).suffix.lower() in OPENS:
            some.append(f.name)
    return sorted(some, key=lambda n: (OPENS.index(pathlib.Path(n).suffix.lower()), n))


def kept():
    """Every study that lies in the home, a dict each: folder, photograph, study, state, files. One whose record is damaged is among them."""
    root, out = home(), []
    for photo in sorted((d for d in closed.listed(root) if d.is_dir() and d.name[0] != '.'), key=lambda d: d.name):
        for d in sorted((d for d in closed.listed(photo.path) if d.is_dir() and not d.name.startswith('.')), key=lambda d: d.name):
            folder = pathlib.Path(d.path)
            note = _read(folder)
            one = {'folder': folder, 'home': photo.name, 'files': _files(folder), 'photograph': '', 'study': re.sub(r'-\d+$', '', d.name), 'note': note}
            if (folder / '.program').is_dir():
                one['state'] = 'being made now, or its run was ended'
            elif note is None:
                one['state'] = 'damaged: its record cannot be read'
            else:
                one |= {'photograph': note['photograph'], 'study': note['study'], 'state': _state(note)}
            out.append(one)
    return out


# --- the page ---------------------------------------------------------------------------------------------------------

def _small(file, room):
    """A small copy of a picture under a name of its own making, or None: so no name of a file can break the page, and nothing large is read twice."""
    from PIL import Image
    try:
        s = file.stat()
        to = room / (ph.digest(str(file), s.st_size, s.st_mtime_ns) + '.jpg')
        if not to.is_file():
            with Image.open(file) as im:
                if im.width * im.height > 2e8:
                    return None
                im.draft('RGB', (SIDE * 2, SIDE * 2))
                im = im.convert('RGB')
                im.thumbnail((SIDE, SIDE))
                body = io.BytesIO()
                im.save(body, 'JPEG', quality=85)
            closed.keep(to, lambda f: f.write(body.getvalue()))
        return to.name
    except Exception:                                       # a picture that cannot be read is told in words, and the page is written
        return None


STYLE = '''body{margin:0;background:#141414;color:#ddd;font:15px/1.45 "Segoe UI",system-ui,sans-serif}
main{max-width:1500px;margin:0 auto;padding:24px}h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:34px 0 10px;border-bottom:1px solid #444;padding-bottom:4px}
p{margin:4px 0}.few{color:#a5a5a5}.all{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.one{border:1px solid #3a3a3a;background:#1b1b1b;padding:10px;overflow-wrap:anywhere}.one img{display:block;width:100%;height:190px;object-fit:contain;background:#000}
.no{height:190px;display:grid;place-content:center;background:#101010;color:#999;text-align:center;padding:0 12px;box-sizing:border-box}
.state{color:#e8b45a}a{color:#9cc8ff}bdi{unicode-bidi:isolate}'''


def _t(words, most=400):
    """Words of anybody as text of the page: no sign of theirs is a tag, and none turns the line round."""
    words = ''.join(c for c in str(words) if c.isprintable())
    return f'<bdi>{html.escape(words if len(words) <= most else words[:most] + " ...")}</bdi>'


def _quoted(name):
    """A name as a part of an address: every sign that means something there, and every one beyond plain letters, by its bytes."""
    return ''.join(chr(b) if chr(b).isalnum() and b < 128 or b in b'-._~' else f'%{b:02X}' for b in name.encode('utf-8'))


def _link(path, words):
    to = '/'.join(_quoted(p) for p in path.parts)
    return f'<a href="{to}" rel="noopener">{_t(words, 60)}</a>'


def _box(picture, name, rows):
    top = f'<img src=".view/{picture}" alt="">' if picture else '<div class="no">no picture to show</div>'
    return f'<div class="one">{top}<p><b>{_t(name, 80)}</b></p>' + ''.join(f'<p{c}>{r}</p>' for c, r in rows if r) + '</div>'


def view():
    """Writes the page over all studies, those that were made and the kinds of the repository, and gives its file."""
    st = importlib.import_module('.studies', __package__)             # the module: `bench.studies` is the call of that name
    root = home()
    closed.folder(root).mkdir(parents=True, exist_ok=True)
    room = root / '.view'
    with closed.alone(root / VIEW):
        room.mkdir(exist_ok=True)
        made, kinds = kept(), []
        with contextlib.suppress(st.Refused, OSError):
            kinds = st.every()
        parts, by = [], {}
        for one in made:
            by.setdefault(one['home'], []).append(one)
        for some in by.values():
            boxes = []
            for one in some:
                rel = one['folder'].relative_to(root)
                first = next((n for n in one['files'] if pathlib.Path(n).suffix.lower() in PICTURES), None)
                note = one['note'] or {}
                says = st.SH.claim(note['answers'], note['author']) if note else ''
                boxes.append(_box(_small(one['folder'] / first, room) if first else None, one['study'], [
                    ('', _t(says)), (' class="state"', _t(one['state'])), (' class="few"', _t(f"made on {note['made']}") if note else ''),
                    ('', ', '.join(_link(rel / n, n) for n in one['files'][:6]))]))
            name = next((o['photograph'] for o in some if o['photograph']), some[0]['home'])
            parts.append(f'<h2>{_t(name, 120)}</h2><div class="all">{"".join(boxes)}</div>')
        done = {}
        for one in made:
            if one['note']:
                done.setdefault(one['study'], set()).add(one['home'])
        boxes = [_box(_small(s.preview, room), s.name, [
            ('', _t(st.SH.claim(s.card['answers'], s.author))), (' class="few"', _t(f"needs {', '.join(s.needs)}; {s.state}")),
            ('', _t(f"made of {len(done[s.name])} of your photographs" if s.name in done else 'not made of any of yours yet'))]) for s in kinds]
        page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src file: \'self\'; style-src \'unsafe-inline\'">'
                f'<title>Studies</title><style>{STYLE}</style></head><body><main><h1>Studies</h1>'
                f'<p>{len(made)} made of {len(by)} photographs, and {len(kinds)} kinds to make.</p>'
                '<p class="few">Kept in a folder of the bench. A place beside each photograph itself waits for the word of its person.</p>'
                + (''.join(parts) or '<p>Nothing was made yet.</p>') +
                f'<h2>The kinds</h2><div class="all">{"".join(boxes)}</div></main></body></html>\n')
        held, part = tempfile.mkstemp(prefix='.page-', dir=root)
        os.close(held)
        part = pathlib.Path(part)
        try:
            part.write_text(page, 'utf-8')
            closed.patiently(lambda: part.replace(root / VIEW))
        finally:
            part.unlink(missing_ok=True)
    return root / VIEW


def shown():
    """The page written anew after a run. Where that fails, the study is there all the same, and one line says why the page is old."""
    try:
        return view()
    except Exception as why:
        print(f'bench: the page over all studies was not written: {why}', file=sys.stderr)
        return None
