"""Put versions before the person, and keep the answer where the next agent finds it."""
import re
import secrets
import shutil
import time

from . import photograph as ph
from .help import call
from .look import gone_black, seal, unseal

LETTERS = 'ABCDEFGH'


@call
def offer(S, pictures, ask, *, blind=False, size=None):
    """Puts versions before your person, all in one frame, and keeps the answer on disk.

    When: I cannot decide this for him. Which one does he like?
    Changes: nothing of the photograph. It keeps a new folder in BENCH_STORE, with one JPEG for each picture and a file
        of answers; delete the folder, and the question is gone. Nothing is sent to anybody. It never asks: it is
        the question.
    Group: Keep
    Asked as: choose, choice, pick, prefer, favourite, which is best, which is better, decide, ask my person, which do
        you like, vote, options, show him, blind test, versions, two versions, answer, feedback, approve
    Arguments:
        S (a photograph): from stack(...).
        pictures (a list): names that develop kept, pictures, or functions of yours. The plain one is added when
            it is not among them, for it is what the others must beat. Two to eight in all.
        ask (a sentence): a question that one word answers.
        blind (True or False): files called A, B, C in a mixed order. Their names are told with the answer that chooses.
        size (pixels): the long edge of the files. Without it full size.
    Example:
        S = stack('made')
        bright = develop(S, {'exposure': 0.7}, name='bright')
        row = offer(S, ['plain', 'bright'], ask='Which would you keep?')
        row.read('I like the second, but a little darker', by='its person')      # kept, and it chooses nothing
        row.read('B', by='its person')
        print(row.chosen)
        row
    Gives: a row of asks(S), at once: .files to show to your person, .number, .answers. row.read(text) takes the
        answer in the person's own words; .chosen is the picture that it names, or None while the offer is open.
        Only a letter or a name that stands alone chooses, "B" or "bright". Any other answer is kept as words, and
        the offer stays open: ask for the letter.
    Costs: a file for each picture, which costs what a file of develop costs.
    Cannot: send it, or change a picture by the answer: that is a step of yours, taken afterwards. Nor prove who
        answered: by= is your word for it. An answer typed under the name that asked is marked as such.
    Not yet:
        out: a page that opens on a telephone. Show the files of .files; row.read(text) takes the answer.
        paint: painted answers. Ask in words where, and give the places as a mask with field(S, 'there', points).
        shoot: sketches from a few planes. Offer finished pictures.
    Near: asks, develop, look
    """
    from .develop import Finished, Picture, develop, named, plain
    if not str(ask).strip():
        raise ValueError('ask= is the question that your person answers')
    if isinstance(pictures, (str, Picture, Finished)) or callable(pictures):
        pictures = [pictures]
    sides = [named(S, p) if isinstance(p, str) else develop(S) if isinstance(p, ph.Stack) else
             p if isinstance(p, (Picture, Finished)) else develop(p, like=S) for p in pictures]
    usual = plain(S)
    added = not any(p.key == usual.key for p in sides)
    if added:
        sides.insert(0, usual)
    if len({p.key for p in sides}) < len(sides):
        raise ValueError('two of these pictures are the same: there is nothing to choose between them')
    if not 2 <= len(sides) <= len(LETTERS):
        raise ValueError(f'{len(sides)} pictures: a person chooses between two and {len(LETTERS)}')
    frame = S.frame or ph.Frame(S)
    for p in sides:
        if isinstance(p, Finished) and (p.wide, p.high) != tuple(frame.size):
            raise ValueError(f'{p.name} is {p.wide} x {p.high} and the frame here is {frame.size[0]} x {frame.size[1]}. A choice '
                             'between two frames is a choice of frame. Set S.frame to its frame, or leave it out.')
    if blind:
        secrets.SystemRandom().shuffle(sides)
    root = S.folder / 'offers'
    root.mkdir(exist_ok=True)
    n = 1 + max((int(d.name) for d in root.iterdir() if d.name.isdigit()), default=0)
    while True:
        folder = root / f'{n:04d}'
        try:
            folder.mkdir()
            break
        except FileExistsError:
            n += 1
    notes = []
    try:
        for letter, p in zip(LETTERS, sides):
            safe = re.sub(r'[^\w-]+', '-', p.name).strip('-') or 'picture'
            file = folder / (f'{letter}.jpg' if blind else f'{letter}-{safe}.jpg')
            if isinstance(p, Finished):
                _packed(p, file, size)
                print('\n    '.join([f'{file}: {p.said}', *gone_black(p)]))
            else:
                p.write(file, size=size, quality=95)
            notes.append({'letter': letter, 'name': p.name, 'file': file.name, 'key': p.key, 'made_by': p.said})
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)   # an offer that is half there would be answered
        raise
    if blind:
        seal(folder / 'sealed', notes)
    ph.write(folder / 'choice.json', {
        'format': 1, 'photograph': S.name, 'question': str(ask), 'asked_by': S.author, 'asked': _now(), 'blind': bool(blind),
        'frame': frame.note(), 'pictures': [{'letter': q['letter'], 'file': q['file']} for q in notes] if blind else notes,
        'answers': []})
    row = Row(folder, S)
    if added:
        print('  the plain picture was added: it is what the others have to beat')
    print(row)
    return row


@call
def asks(S):
    """Lists every offer of a photograph, each with its answer.

    When: Did he answer? What did he say last week?
    Changes: nothing. It never asks.
    Group: Beside the calls
    Asked as: answers, open questions, what did he choose, earlier choices, reply, offers
    Arguments:
        S (a photograph): from stack(...).
    Example:
        S = stack('made')
        offer(S, ['plain', develop(S, {'shadows': 30})], ask='Are the dark parts better so?', size=600)
        asks(S)[-1]
    Gives: a list, the oldest first; each row as offer gave it. asks(S)[-1].read(text) takes an answer.
    Costs: nothing.
    Cannot: hold a wish for another capture, or a question of fact, yet. Write those to your person yourself.
    Near: offer, stack
    """
    out = Rows(rows(S))
    print(out)
    return out


def rows(S):
    return [Row(p, S) for p in sorted((S.folder / 'offers').glob('*/')) if (p / 'choice.json').is_file()]


class Rows(list):
    """The offers of a photograph, the oldest first."""

    _called = 'list of offers'

    def __repr__(self):
        return '\n'.join(f'[{i}] {r}' for i, r in enumerate(self)) or 'no question was asked yet: offer(S, pictures, ask)'


class Row:
    """One question: `question`, `files`, `answers`, `chosen`, `number`, `folder`, `read(text)`; `S`, whose it is."""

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

    def read(self, text, by=None):
        """Take the person's answer, word for word. `by` is who gave it. A second answer is kept beside the first."""
        text = str(text)
        if not text.strip():
            raise ValueError('an answer has words')
        note = self._all
        pictures = unseal(self.folder / 'sealed') if note['blind'] else note['pictures']
        meant = _meant(text, pictures, note['blind'])
        note['answers'].append({'words': text, 'by': by or 'its person', 'taken_by': self.S.author, 'when': _now(),
                                'chose': meant and meant['name'], 'letter': meant and meant['letter']})
        if note['blind'] and meant:
            note['pictures'] = pictures             # it is decided: now it may be known who was who
        ph.write(self.folder / 'choice.json', note)
        if not meant:
            print('  The words are kept, and the offer stays open: only a letter or a name that stands alone chooses. Ask your '
                  f'person for one of {", ".join(p["letter"] for p in pictures)}.')
        print(self)
        return self

    def __repr__(self):
        note = self._all
        lines = [f'offer {self.number}: {note["question"]} (asked by {note["asked_by"]}, {note["asked"]})']
        for p in note['pictures']:
            lines.append(f'  {p["letter"]}: {p["name"] + ", " + p["made_by"] if "name" in p else "no name until an answer chooses"}')
        for a in note['answers']:
            who = a.get('taken_by')
            hand = f' (typed by the one who asked, {who})' if who == note['asked_by'] else f' (typed by {who})' if who else ''
            lines.append(f'  {a["by"]} said, {a["when"]}{hand}: "{a["words"]}" ' + (
                f'That is {a["letter"]}, {a["chose"]}.' if a['chose'] else 'WHICH ONE IS OPEN.'))
        if not note['answers']:
            lines.append(f"  No answer yet. Show the files; then asks(S)[{self.number - 1}].read('the words of the answer')")
        return '\n'.join([*lines, '  files: ' + '\n         '.join(str(f) for f in self.files)])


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
