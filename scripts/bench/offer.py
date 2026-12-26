"""Put versions or a request before the person, and keep the answer where the next agent finds it.

An answer travels as text, for the road back from a telephone is a chat. It is kept as it came. What it means is read from it
anew each time that somebody asks, by `_meant` and `painted.unpack`.
"""
import copy
import os
import pathlib
import re
import secrets
import shutil
import time
import types

from . import closed
from . import page as leaf
from . import painted
from . import photograph as ph
from .help import call
from .look import gone_black, how_bright, seal, unseal

LETTERS = 'ABCDEFGH'


@call
def offer(S, pictures, ask, *, blind=False, size=None, out=None, paint=False, at=None, plain=None, mb=6):
    """Puts versions before your person, all in one frame, and keeps the answer on disk.

    When: I cannot decide this for him. Which one does he like?
    Changes: nothing of the photograph. It keeps a new folder in BENCH_STORE, with one JPEG for each picture and a file
        of answers; delete the folder, and the question is gone. The file last.json beside it is written anew: it holds
        the number of the last question, and while it stands no number is given out twice. out= writes one page more,
        never over a file nor into a capture; if the offer fails, no page stays. Nothing is sent to anybody. It never asks: it is the question.
    Group: Keep
    Asked as: choose, choice, pick, prefer, favourite, which is best, which is better, decide, ask my person, which do
        you like, vote, options, show him, blind test, versions, two versions, answer, feedback, approve, page,
        telephone, phone, html, send him a page, chat, paint, finger, mark it, where exactly
    Arguments:
        S (a photograph): from stack(...).
        pictures (a list): names that develop kept, pictures, functions of yours, or finished files (a path). The
            plain one is added when it is not among them, for it is what the others must beat. Two to eight in all. A file
            stands on the page under its letter alone, for its name may tell something: ('warmer', path) gives it a word.
        ask (a sentence): a question that one word answers.
        blind (True or False): files called A, B, C in a mixed order. Their names are told with the answer that chooses.
        size (pixels): the long edge of the files. Without it full size.
        out (a new .html file): a page for a telephone, complete in one file. He taps from version to version at the same
            place, enlarges to true pixels, and copies his answer into the chat, or types the letter.
        paint (True, or a sentence): a sentence is a second question, on the version that he takes: "paint where it still looks
            wrong". True, for two versions: the first lies below, and the finger lays the second over it.
        at (x, y, or a list of up to four): places that the page holds at true pixels, in pixels of the upright master. Without
            it, where the versions differ most.
        plain (one of pictures): which of them is the plain one, where that is a finished file.
        mb (million bytes): the most that a page may weigh.
    Example:
        S = stack('made')
        bright = develop(S, {'exposure': 0.7}, name='bright')
        row = offer(S, ['plain', 'bright'], ask='Which would you keep?')
        row.read('I like the second, but a little darker', by='its person')      # kept, and it chooses nothing
        row.read('B', by='its person')                   # what a chat brings: a letter, or the page's text
        print(row.chosen)
        row
    Gives: a row of asks(S), at once: .files to show to your person, .number, .answers. row.read(text) takes the
        answer in the person's own words; .chosen is the picture that it names, or None while the offer is open.
        Only a letter or a name that stands alone chooses, "B" or "bright"; "none" or "none of them" alone settles it without a
        choice. Any other answer is kept as words, and the offer stays open: ask for the letter. A page's text says the letter
        in its first line, and whether he painted: row.mask is then the mask that he painted, for the whole upright master,
        and row.painted the same in the frame; row.mask_on('B') is what he painted while B lay under his finger. A painting that the
        chat has spoiled is called damaged and gives no mask, and one that did not come at all is asked for; the letter
        beside it still chooses. .page is the page's path.
        Of each file it says how bright the animal came out, but for a finished one that was turned or made smaller. Read these lines before you send the page: a version that you
        judged on a view of your own can come out black.
    Costs: a file for each picture, which costs what a file of develop costs, and waits its turn as that does. A page
        weighs up to mb=.
    Cannot: put a capture, a master or a program on a page: it refuses by what a file holds, and writes nothing.
        Pictures are drawn anew, so nothing goes along that a file carries beside them. Your words it reads, and
        refuses what it knows: a path from a drive, a server or a home folder; a folder's name with figures in it, if
        the folder is this photograph's own and its name has five signs or more; most ways to write a day with its
        year in full; seven figures in a row; a word of letters with five figures or more in it; some positions in
        figures; most web addresses, an address of four numbers, a telephone number that begins with +; and the names in
        private.txt, where BENCH_SHELF names your shelf. It does not
        know a day without its year, six bare figures, a person's name, a place in words, or a number spelt out: read
        your words before they go. Send the page, or change a picture by the answer: that is a step of yours, taken
        afterwards. Nor prove who answered: by= is your word for it. An answer typed under the name that asked is
        marked as such.
    Not yet:
        shoot: sketches from a few planes. Offer finished pictures.
    Near: asks, ask, develop, look
    """
    from .develop import Finished, Picture, _say_marks, as_it_is, develop, marks_of, named
    from .develop import plain as usual_of
    if not str(ask).strip():
        raise ValueError('ask= is the question that your person answers')
    if isinstance(pictures, (str, os.PathLike, Picture, Finished)) or callable(pictures):
        pictures = [pictures]
    if out is not None:
        out = leaf.place_for(out)
        leaf.check_words(S, the_question=ask, the_second_question=paint if isinstance(paint, str) else '')
    sides = [side(S, p) for p in pictures]
    if plain is None:
        usual = usual_of(S)
        added = not any(p.key == usual.key for p in sides)
        if added:
            sides.insert(0, usual)
    else:
        added, usual = False, side(S, plain)
        if not any(p.key == usual.key for p in sides):
            raise ValueError('plain= names one of the pictures that you give')
    if paint is True and len(sides) != 2:
        raise ValueError(f'paint=True lays one version over one other, and these are {len(sides)}'
                         + (', for the plain one was added' if added else '') + ". For more, paint='where?' asks on the one he takes")
    if paint and out is None:
        raise ValueError("paint= needs the page: out='page.html'")
    if len({p.key for p in sides}) < len(sides):
        raise ValueError('two of these pictures are the same: there is nothing to choose between them')
    if not 2 <= len(sides) <= len(LETTERS):
        raise ValueError(f'{len(sides)} pictures: a person chooses between two and {len(LETTERS)}')
    frame = S.frame or ph.Frame(S)
    for p in sides:
        if as_it_is(p) and (p.wide, p.high) != tuple(frame.size):
            raise ValueError(f'{p.name} is {p.wide} x {p.high} and the frame here is {frame.size[0]} x {frame.size[1]}. A choice '
                             'between two frames is a choice of frame. Set S.frame to its frame, or leave it out.')
    if blind:
        secrets.SystemRandom().shuffle(sides)
    if out is not None:
        for p in sides:
            leaf.check_words(S, **{f'the name of the version {p.name!r}': leaf.label(p) or ''})
    places = _places(frame, at)
    folder = _new(S)
    notes, page = [], False
    try:
        for letter, p in zip(LETTERS, sides):
            safe = re.sub(r'[^\w-]+', '-', leaf.label(p) or '').strip('-')
            file = folder / (f'{letter}.jpg' if blind or not safe else f'{letter}-{safe}.jpg')
            if as_it_is(p):
                _packed(p, file, size)
                _say_marks(file, marks_of(p))
                print('\n    '.join([f'{file}: {p.said}', *how_bright(p), *gone_black(p)]))
            else:
                p.write(file, size=size, quality=95)
            notes.append({'letter': letter, 'name': p.name, 'file': file.name, 'key': p.key, 'made_by': p.said})
        note = _note(S, folder, 'offer', ask) | {
            'blind': bool(blind), 'frame': frame.note(), 'size': list(frame.size), 'paint': paint or None,
            'pictures': [{'letter': q['letter'], 'file': q['file']} for q in notes] if blind else notes}
        if out is not None:
            _leaf(S, note, [(q, None if blind else leaf.label(p), p) for q, p in zip(LETTERS, sides)], places, mb, out, blind)
            page = True
        if blind:
            seal(folder / 'sealed', notes)
        ph.write(folder / 'choice.json', note)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)   # an offer that is half there would be answered
        if page:                                    # nobody has it yet, and its answer would belong to no offer
            out.unlink(missing_ok=True)
        raise
    row = Row(folder, S)
    bare = [q for q, p in zip(LETTERS, sides) if leaf.label(p) is None]
    if bare and out is not None and not blind:
        print(f"  {', '.join(bare)}: the page shows the letter alone, for a file's name does not go out. ('a word', file) names one")
    if added:
        print('  the plain picture was added: it is what the others have to beat')
    print(row)
    return row


def side(S, p):
    """A picture out of what an offer was given. A file is looked into before it is opened. ('a word', picture) names it."""
    from .develop import Finished, Picture, develop, named
    if isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], str) and p[0].strip():
        q = copy.copy(side(S, p[1]))
        q.name, q.labelled = p[0].strip(), True
        return q
    if isinstance(p, os.PathLike) or isinstance(p, str) and re.search(r'[\\/]|\.\w{2,5}$', p) and p not in S.state.get('pictures', {}):
        p = pathlib.Path(p)
        leaf.check_file(p)
        return Finished(p, S, corner=(S.frame or ph.Frame(S)).rect[:2])
    if isinstance(p, Finished):
        leaf.check_file(p.path)
    return (named(S, p) if isinstance(p, str) else develop(S) if isinstance(p, ph.Stack) else
            p if isinstance(p, (Picture, Finished)) else develop(p, like=S))


def _places(frame, at):
    """Places of the upright master as places of the frame."""
    if at is None:
        return None
    at = [at] if len(at) == 2 and not hasattr(at[0], '__len__') else list(at)
    if len(at) > 4:
        raise ValueError(f'{len(at)} places: a page holds up to four')
    out = [tuple(float(v) for v in frame.finished(*p)) for p in at]
    for p, q in zip(at, out):
        if not (0 <= q[0] < frame.size[0] and 0 <= q[1] < frame.size[1]):
            raise ValueError(f'the place {tuple(p)} lies outside the frame')
    return out


def _new(S):
    """A new folder for a question, under the next number."""
    root = closed.folder(S.folder / 'offers')
    root.mkdir(exist_ok=True)
    n = 1 + max((int(d.name) for d in root.iterdir() if d.name.isdigit()), default=0)
    n = max(n, 1 + ph.read(root / 'last.json', 0))      # no number twice: an old page may still be answered
    while True:
        try:
            (root / f'{n:04d}').mkdir()
            ph.write(root / 'last.json', n)
            return root / f'{n:04d}'
        except FileExistsError:
            n += 1


def _note(S, folder, kind, question):
    # Its own mark, which a painted answer carries. A letter in the midst: seven figures in a row would look like a number to hide.
    mark = secrets.token_hex(4)
    mark = mark[:3] + secrets.choice('abcdef') + mark[4:]
    return {'format': 1, 'kind': kind, 'number': int(folder.name), 'mark': mark, 'photograph': S.name,
            'question': str(question), 'asked_by': S.author, 'asked': _now(), 'answers': []}


def _leaf(S, note, sides, places, mb, out, blind=False):
    """Write the page of a question. Nothing is on disk before it was read through."""
    from .develop import marks_of
    marks = [marks_of(p) for _, _, p in sides]
    shown = note
    if blind and any(marks):                             # which one it is would tell its name
        words = ', '.join(dict.fromkeys(m for some in marks for m in some))
        shown = note | {'question': f"{note['question']} (Not all of these is captured light: {words}.)"}
    elif not blind:
        sides = [(q, ': '.join(w for w in (name, ', '.join(some)) if w) or None, p) for (q, name, p), some in zip(sides, marks)]
    note['page_form'] = painted.FORM                     # from form 2 on the first line says whether he painted
    text = leaf.make(S, shown, [(q, name, leaf.pixels(p)) for q, name, p in sides], places=places, mb=mb)
    with closed.new(out) as part:
        part.write_text(text, 'utf-8', newline='\n')
    note['page'] = str(out)
    print(f'{out}: a page of {len(text.encode()) / 1e6:.1f} MB. Nobody has it yet: sending it is your person\'s word, or yours '
          'where he has asked for it')


@call
def asks(S):
    """Lists every offer and request of a photograph, each with its answer.

    When: Did he answer? What did he say last week? What could a new shot still mend?
    Changes: nothing of the photograph. An answer that its history has not got yet goes into it, once the program that keeps
        the history is there. It never asks.
    Group: Beside the calls
    Asked as: answers, open questions, what did he choose, earlier choices, reply, offers, requests, what is still open,
        before the pin moves, take his answer
    Arguments:
        S (a photograph): from stack(...).
    Example:
        S = stack('made')
        offer(S, ['plain', develop(S, {'shadows': 30})], ask='Are the dark parts better so?', size=600)
        asks(S)[-1]
    Gives: a list, the oldest first; each row as offer or ask gave it. asks(S)[-1].read(text) takes an answer, as it came
        from the chat. `.open` are the rows that no answer has settled, `.shots` the open requests: what a new shot could still mend.
    Costs: nothing.
    Cannot: hear the answer by itself: somebody hands it in, with read.
    Near: offer, ask, stack
    """
    out = Rows(rows(S))
    for row in out:
        row.owed()
    print(out)
    return out


def rows(S):
    return [Row(p, S) for p in sorted((S.folder / 'offers').glob('*/')) if (p / 'choice.json').is_file()]


class Rows(list):
    """The offers and requests of a photograph, the oldest first."""

    _called = 'list of offers'

    @property
    def open(self):
        """Those that no answer has settled."""
        return Rows(r for r in self if r.open)

    @property
    def shots(self):
        """The open requests: what a hand or a new shot could still mend."""
        return Rows(r for r in self.open if r.kind == 'ask')

    def __repr__(self):
        lines = [f'[{i}] {r}' for i, r in enumerate(self)] or ['no question was asked yet: offer(S, pictures, ask)']
        wanted = [f'{r.number}' for r in self.shots]
        if wanted:
            lines.append(f'Before the pin moves: request {", ".join(wanted)} is still open.')
        return '\n'.join(lines)


class Row:
    """One question: `question`, `kind` ('offer' or 'ask'), `files`, `page`, `answers`, `chosen`, `open`, `mask`, `painted`,
    `mask_on(letter)`, `number`, `folder`, `read(text)`, `owed()`; `S`, whose it is."""

    _called = 'offer'

    def __init__(self, folder, S):
        self.folder, self.number, self.S = folder, int(folder.name), S

    @property
    def _all(self):
        return ph.read(self.folder / 'choice.json')

    @property
    def question(self):
        """The question, as it was put."""
        return self._all['question']

    @property
    def answers(self):
        """Every answer, the oldest first: `words`, `by`, `when`, `chose`. The last one counts."""
        return self._all['answers']

    @property
    def files(self):
        """The files to show."""
        return [self.folder / p['file'] for p in self._all['pictures']]

    @property
    def chosen(self):
        """The name of the picture that the last answer names; None while that is open."""
        name = self.answers[-1]['chose'] if self.answers else None
        shown = next((p['key'] for p in self._all['pictures'] if name and p.get('name') == name), None)
        now = self.S.state.get('pictures', {}).get(name, {}).get('key')
        if shown and now and now != shown:
            print(f'  {name!r} was kept again since with other settings: it is not the picture that was chosen. That one is '
                  'the file of the offer.')
        return name

    @property
    def kind(self):
        """'offer', versions to choose from, or 'ask', a request."""
        return self._all.get('kind', 'offer')

    @property
    def page(self):
        """Where the page was written; None without one."""
        return self._all.get('page')

    @property
    def open(self):
        """Whether it still waits: no answer, or a last one that chose nothing of an offer."""
        last = (self.answers or [None])[-1]
        return last is None or self.kind == 'offer' and not (last['chose'] or last.get('painted') or last.get('none'))

    def _strokes(self):
        note = self._all
        if not note['answers'] or not note['answers'][-1].get('painted'):
            return None
        return painted.unpack(note['answers'][-1]['words'], note['mark'], note['size'])[1]

    @property
    def painted(self):
        """What the last answer painted, in the frame of the offer, 0 to 1, [y, x]; None where nothing was painted."""
        strokes = self._strokes()
        return None if strokes is None else painted.drawn(strokes, self._all['size'])

    @property
    def mask(self):
        """The same in the upright master, as every mask of the bench is; field(S, 'a name', row.mask) keeps it by name."""
        return self._mask(self._strokes())

    def mask_on(self, letter):
        """What he painted while version `letter` lay under his finger, as `mask`; None where he painted nothing there."""
        strokes = [s for s in self._strokes() or () if s[0] or s.on == str(letter).upper()]
        return self._mask(strokes if any(not s[0] for s in strokes) else None)

    def _mask(self, strokes):
        from .field import Field
        if strokes is None:
            return None
        frame = ph.Frame(self.S, **self._all['frame'])
        return Field.of(painted.drawn(strokes, self.S.size, frame.master), self.S, 1, 'a mask',
                        f'painted by {self.answers[-1]["by"]}, {self._all["kind"]} {self.number}')

    def read(self, text, by=None):
        """Take the person's answer, word for word, as the chat brought it. `by` is who gave it. A second answer is kept
        beside the first. A text that a page made for another question is refused."""
        text = str(text)
        note, kind, line = self._all, self.kind, _line(text)
        if not text.strip() or kind == 'ask' and re.fullmatch(r'[\s.>\u2026]*', text[line[3]:] if line else text):
            raise ValueError('an answer has words, and this is the text of an empty box. Nothing was kept: ask your person again')
        if line and (line[0], line[1]) != (kind, self.number):
            raise ValueError(f'this text answers {"offer" if line[0] == "offer" else "request"} {line[1]}, and this is '
                             f'{"offer" if kind == "offer" else "request"} {self.number}. asks(S) lists them. Nothing was kept')
        entry, paint = {}, None
        try:
            paint = painted.unpack(text, note.get('mark'), note.get('size'))
        except painted.Damaged as why:
            entry['damaged'] = str(why)
        except LookupError as why:
            raise LookupError(f'{why}. asks(S) lists the offers. Nothing was kept') from None
        said = line[2] if line else text.strip()
        says = re.fullmatch(r'([A-H]?)\W*painted(?:\s+on\s+[A-H](?:\W+(?:and\W+)?[A-H])*)?\W*', said, re.I)
        said = says[1] if says else said
        if says and not paint and not entry:
            entry['lost'] = True
        pictures = [] if kind == 'ask' else unseal(self.folder / 'sealed') if note['blind'] else note['pictures']
        over = note.get('paint') is True
        meant = None if over and (paint or entry) else _meant(paint[0] if paint else said, pictures, note.get('blind'))
        if paint:
            entry['painted'] = {'on': ' and '.join(sorted({s.on for s in paint[1] if not s[0]})) or paint[0], 'strokes': len(paint[1])}
        if kind == 'offer' and not meant and ' '.join(said.split()).strip(' .!"\'').casefold() in ('none', 'none of them'):
            entry['none'] = True
        answer = {'words': text, 'by': by or 'its person', 'taken_by': self.S.author, 'when': _now(),
                  'chose': meant and meant['name'], 'letter': meant and meant['letter']} | entry
        with closed.alone(self.folder / 'choice.json'):         # another may have answered since it was read
            note = self._all
            note['answers'].append(answer)
            if note.get('blind') and (meant or entry.get('none')):
                note['pictures'] = pictures         # it is decided: now it may be known who was who
            ph.write(self.folder / 'choice.json', note)
        if 'damaged' in entry:
            print(f'  DAMAGED: he painted, and the chat changed the text ({entry["damaged"]}). No mask was made. The words are '
                  'kept. Ask him to copy it again, all of it, in one message.')
        if 'lost' in entry:
            print('  THE PAINTING IS MISSING: this says that he painted, and only the first lines came. There is no mask. Ask him to '
                  'copy it again, all of it, in one message.')
        elif note.get('paint') and note.get('page') and not paint and not entry and line and note.get('page_form', 1) < 2:
            print('  No painting is in this text. A page of the first form does not say whether he painted: ask him.')
        if self.open and kind == 'offer':
            print('  The words are kept, and the offer stays open: only a letter or a name that stands alone chooses. Ask your '
                  f'person for one of {", ".join(p["letter"] for p in pictures)}.')
        self.owed(aloud=True)
        print(self)
        return self

    def owed(self, aloud=False):
        """Write into the photograph's history what it has not got of the answers. Without its program they wait here."""
        if any('line' not in a for a in self.answers):
            with closed.alone(self.folder / 'choice.json'):     # two at once would write the same answer twice
                why = self._owed()
            if why and aloud:                       # not inside: whoever prints into a full pipe would hold the others up
                print(f'  The answer is on disk here. {why}')

    def _owed(self):
        """Why the history has not got all of them; '' when it has."""
        note, no = self._all, ''
        waits = [a for a in note['answers'] if 'line' not in a]
        file = self.S.settings_file if waits else None
        if file and not pathlib.Path(file).resolve().is_relative_to(ph.home().resolve()):
            return ('The history has not got it: the settings that stacks.json names lie outside BENCH_STORE, so they may be its '
                    "person's own, and an answer writes nothing beside those. Name a copy of them, in BENCH_STORE")
        history = _history() if waits else None
        for a in waits:
            who = types.SimpleNamespace(settings_file=self.S.settings_file, folder=self.S.folder, author=a.get('taken_by'),
                                        size=self.S.size, turn=self.S.turn)
            word = 'offer' if note.get('kind', 'offer') == 'offer' else 'request'
            what = {'answers': f'{word} {self.number}', 'question': note['question'], 'words': _short(a['words']), 'by': a['by'],
                    'chose': a.get('chose'), 'painted': bool(a.get('painted'))}
            try:
                done = history.tried(who, what, kind='answer', name=f'answer to {word} {self.number}',
                                     why=f'{a["by"]} said: {_short(a["words"])}')
                a['line'] = done.lines[0]
            except FileNotFoundError:
                no = ('The history has not got it: the program that keeps the history is not there. asks(S) writes it in once '
                      'it is.')
                break
            except (RuntimeError, ValueError, OSError) as why:
                no = f'The history did not take it: {why}'
                break
        if waits and 'line' in waits[0]:
            ph.write(self.folder / 'choice.json', note)
        return no

    def __repr__(self):
        note = self._all
        word = 'request' if self.kind == 'ask' else 'offer'
        lines = [f'{word} {self.number}: {note["question"]} (asked by {note["asked_by"]}, {note["asked"]})']
        lines += [f'  {k}: {v}' for k, v in (note.get('said') or {}).items()]
        for p in note.get('pictures', []) if self.kind == 'offer' else []:
            lines.append(f'  {p["letter"]}: {p["name"] + ", " + p["made_by"] if "name" in p else "no name until an answer chooses"}')
        for a in note['answers']:
            who = a.get('taken_by')
            hand = f' (typed by the one who asked, {who})' if who == note['asked_by'] else f' (typed by {who})' if who else ''
            said = [f'That is {a["letter"]}, {a["chose"]}.' if a['chose'] else '',
                    f'Painted on {a["painted"]["on"]}: .mask.' if a.get('painted') else '',
                    'A painting came damaged: NO MASK.' if a.get('damaged') else '',
                    'He painted, and it did not come: NO MASK.' if a.get('lost') else '', 'None of them.' if a.get('none') else '']
            if self.kind == 'offer' and not any((a['chose'], a.get('painted'), a.get('none'))):
                said.append('WHICH ONE IS OPEN.')
            lines.append(f'  {a["by"]} said, {a["when"]}{hand}: "{_short(a["words"])}" ' + ' '.join(q for q in said if q))
        if not note['answers']:
            lines.append(f"  No answer yet. {'Tell your person' if word == 'request' else 'Show the files'}; then "
                         f"asks(S)[{_index(self)}].read('the words of the answer')")
        if note.get('page'):
            lines.append(f'  page: {note["page"]}')
        return '\n'.join([*lines, *(['  files: ' + '\n         '.join(str(f) for f in self.files)] if self.files else [])])


def _history():
    """The door to the history."""
    from . import history
    return history


def _index(row):
    return next((i for i, r in enumerate(rows(row.S)) if r.number == row.number), row.number - 1)


def _short(words):
    """An answer's words without the signs of its painting."""
    return re.sub(re.escape(painted.BEGIN) + r'\b(?=[^a-z]{8}).*', '[a painting]', words, flags=re.S).strip()


def _line(text):
    """The first line of a page's text: (kind, number, what it says there, where that begins); None where a person typed freely."""
    m = re.match(r'[\W_]*(offer|request)\W*(\d+)[^\S\n]*:[^\S\n]*([^\n]*)', text, re.I)
    if not m:
        return None
    says = re.split(re.escape(painted.BEGIN), m[3])[0]
    return {'offer': 'offer', 'request': 'ask'}[m[1].lower()], int(m[2]), says.strip(), m.start(3)


def _meant(text, pictures, blind):
    """The picture that an answer chooses: a letter or a name that stands alone. In a sentence nobody guesses, for "B is
    the one I like least" names B too: to ask once more costs less than a choice that nobody made."""
    word = ' '.join(text.split()).strip(' .!()"\'').casefold()
    named = [p for p in pictures if word and word in (p['letter'].casefold(), *([] if blind else [p['name'].casefold()]))]
    return named[0] if len(named) == 1 else None


def _packed(p, file, size):
    """A finished file of somebody else's, in the same packing as the others."""
    import cv2
    a = (p.whole().astype('uint32') + 128) // 257
    a = a.astype('uint8')
    if size:
        k = size / max(a.shape[:2])
        if k < 1:
            a = cv2.resize(a, (round(a.shape[1] * k), round(a.shape[0] * k)), interpolation=cv2.INTER_AREA)
    cv2.imencode('.jpg', a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
                                        cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])[1].tofile(file)


def _now():
    return time.strftime('%Y-%m-%d %H:%M')
