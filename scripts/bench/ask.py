"""ask: a request to a hand, or a question of fact that no picture answers. It reaches nobody's rig."""
import shutil

from . import page as leaf
from . import photograph as ph
from .help import call
from .offer import LETTERS, Row, _leaf, _new, _note, _packed, _places, side


@call
def ask(S, what, *, at=None, shows=(), buys='', costs='', test='', instead='', out=None, mb=6):
    """Asks your person for what no picture tells, or for a new shot, and keeps the answer.

    When: The shots cannot settle it. Is the white fluff its own, or dirt? Can the claw be shot again?
    Changes: nothing of the photograph. It keeps a new folder in BENCH_STORE with the request; delete the folder, and the
        request is gone. The file last.json beside it is written anew: it holds the number of the last question, and
        while it stands no number is given out twice. out= writes one page more, never over a file nor into
        a capture. Nothing is sent to anybody. It never asks for permission: it is the question. It moves no camera, lamp, plug or stage: a hand does
        that, or nobody.
    Group: The stage
    Asked as: shoot again, reshoot, retake, new shot, another light, crossed pass, white card, brush, request, question, question
        of fact, take off the pin, unpin, put away, still missing, mend on the stage, is it dirt
    Arguments:
        S (a photograph): from stack(...).
        what (a sentence): what you want to know, or to have done, in your person's own words.
        at (x, y, or a list of up to four): where, in pixels of the upright master. The page rings it.
        shows (a picture, or a list): what lies beside the request: names, pictures or finished files, all in S.frame.
            A file stands there under its letter alone; ('the left eye', path) gives it a word.
        buys (a sentence): what the picture gains by it.
        costs (a sentence): what it takes of him: time, a risk to the animal.
        test (a sentence): what would settle it: 'its own wax, or dirt?'
        instead (a sentence): what you will do without an answer.
        out (a new .html file): a page for a telephone, as offer writes it.
        mb (million bytes): the most that a page may weigh.
    Example:
        S = stack('made')
        row = ask(S, 'Are the white flocks its own wax, or dirt?', at=(300, 450), instead='I leave them where they are')
        row.read('wax. leave it', by='its person')
        row
    Gives: a row of asks(S), as offer gives one: .question, .answers, .open. row.read(text) takes the answer, and any words
        settle it; the "..." of an empty box is none, and is refused. asks(S) ends with the requests that are still open, before the pin moves.
    Costs: a sentence; with shows= a file for each picture.
    Cannot: move a camera, a lamp, a plug or a stage, or start a capture: it writes a request, and a hand answers it. Send
        it. Know that the answer is true: it is kept as given, with who said it.
    Not yet:
        to: to='rig' is not built. Ask your person, who works the rig.
    Near: asks, offer, peek
    """
    from .develop import Finished, Picture, as_it_is
    if not str(what).strip():
        raise ValueError('ask needs a sentence: what do you want to know, or to have done?')
    said = {k: str(v) for k, v in dict(buys=buys, costs=costs, settles_it=test, otherwise=instead).items() if str(v).strip()}
    if out is not None:
        out = leaf.place_for(out)
        leaf.check_words(S, the_request=what, **said)
    one = isinstance(shows, (str, Picture, Finished, ph.pathlib.PurePath)) or callable(shows) or \
        isinstance(shows, tuple) and len(shows) == 2 and isinstance(shows[0], str) and isinstance(shows[1], ph.pathlib.PurePath)
    given = [shows] if one else list(shows)
    sides = [side(S, p) for p in given]
    if len(sides) > len(LETTERS):
        raise ValueError(f'{len(sides)} pictures beside one request: at most {len(LETTERS)}')
    frame = S.frame or ph.Frame(S)
    for p in sides:
        if as_it_is(p) and (p.wide, p.high) != tuple(frame.size):
            raise ValueError(f'{p.name} is {p.wide} x {p.high} and the frame here is {frame.size[0]} x {frame.size[1]}')
        if out is not None:
            leaf.check_words(S, **{f'the name of the picture {p.name!r}': leaf.label(p) or ''})
    places = _places(frame, at)
    folder, notes, page = _new(S), [], False
    try:
        for letter, p in zip(LETTERS, sides):
            file = folder / f'{letter}.jpg'
            _packed(p, file, None) if as_it_is(p) else p.write(file, quality=95)
            notes.append({'letter': letter, 'name': p.name, 'file': file.name, 'key': p.key, 'made_by': p.said})
        note = _note(S, folder, 'ask', what) | {
            'said': said | ({'at': ', '.join(f'({q[0]:g}, {q[1]:g})' for q in _list(at))} if at is not None else {}),
            'frame': frame.note(), 'size': list(frame.size), 'paint': None, 'pictures': notes}
        if out is not None:
            words = ' '.join([str(what).strip(), *(f'{head} {said[k]}' for k, head in (
                ('settles_it', ''), ('buys', 'It gives:'), ('costs', 'It takes:'), ('otherwise', 'Without an answer:')) if k in said)])
            _leaf(S, note | {'question': ' '.join(words.split())}, [(q, leaf.label(p), p) for q, p in zip(LETTERS, sides)], places, mb, out)
            page = True
            note['page'] = str(out)
        ph.write(folder / 'choice.json', note)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        if page:
            out.unlink(missing_ok=True)
        raise
    row = Row(folder, S)
    print(row)
    return row


def _list(at):
    return [at] if len(at) == 2 and not hasattr(at[0], '__len__') else list(at)
