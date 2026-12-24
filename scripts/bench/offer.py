"""Put versions before the person, and keep the answer where the next agent finds it."""
import re
import secrets
import shutil
import time

from . import photograph as ph
from .look import seal, unseal

LETTERS = 'ABCDEFGH'


def offer(S, pictures, ask, *, blind=False, size=None):
    """Puts versions before your person, all in one frame, and keeps the answer on disk.

    When: I cannot decide this for him. Which one does he like?
    Changes: a folder with one file a picture and the file of choices; nothing of the photograph. Nothing is sent
        to anybody. It never asks: it is the question.
    Group: Keep
    Asked as: choose, choice, ask my person, which do you like, vote, preference, options, blind test, pairs,
        answer, feedback, approve, send to him
    Arguments:
        S (a photograph): from stack(...).
        pictures (a list): names that develop kept, pictures, or functions of yours. The plain one is added when
            it is not among them, for it is what the others must beat.
        ask (a sentence): a question that one word answers.
        blind (True or False): files called A, B, C in an order that nobody knows until the answer.
        size (pixels): the long edge of the files. Without it full size.
    Example:
        S = stack('made')
        bright = develop(S, {'exposure': 0.7}, name='bright')
        row = offer(S, ['plain', 'bright'], ask='Which would you keep?')
        row.read('B, but a little darker', by='its person')
        row
    Gives: a row of asks(S), at once: .files to show to your person, .number, .answers. row.read(text) takes the
        answer in the person's own words; .chosen is the picture that it names, or None where it names none.
    Costs: one full develop for each picture, and its file on disk.
    Cannot: send it, or change a picture by the answer: that is a step of yours, taken afterwards.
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
    row = Row(folder)
    if added:
        print('  the plain picture was added: it is what the others have to beat')
    print(row)
    return row


def asks(S):
    """Lists every offer of a photograph, each with its answer.

    When: Did he answer? What did he say last week?
    Changes: nothing. It never asks.
    Group: Keep
    Asked as: answers, open questions, what did he choose, earlier choices, reply, offers, history of choices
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
    return [Row(p) for p in sorted((S.folder / 'offers').glob('*/')) if (p / 'choice.json').is_file()]


class Rows(list):
    """The offers of a photograph, the oldest first."""

    def __repr__(self):
        return '\n'.join(f'[{i}] {r}' for i, r in enumerate(self)) or 'no question was asked yet: offer(S, pictures, ask)'


class Row:
    """One question: `.question`, `.files`, `.answers`, `.chosen`, `.number`, `.folder`, `.read(text)`."""

    def __init__(self, folder):
        self.folder, self.number = folder, int(folder.name)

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
        return self.answers[-1]['chose'] if self.answers else None

    def read(self, text, by=None):
        """Take the person's answer, word for word. `by` is who gave it. A second answer is kept beside the first."""
        text = str(text)
        if not text.strip():
            raise ValueError('an answer has words')
        note = self._all
        pictures = unseal(self.folder / 'sealed') if note['blind'] else note['pictures']
        meant = _meant(text, pictures, note['blind'])
        note['answers'].append({'words': text, 'by': by or 'its person', 'taken_by': _author(), 'when': _now(),
                                'chose': meant and meant['name'], 'letter': meant and meant['letter']})
        if note['blind']:
            note['pictures'] = pictures             # it is answered: now it may be known who was who
        ph.write(self.folder / 'choice.json', note)
        if not meant:
            print('  The words are kept. They name none of the pictures, or more than one, so which one is meant stays open. '
                  'Ask again.')
        print(self)
        return self

    def __repr__(self):
        note = self._all
        lines = [f'offer {self.number}: {note["question"]} (asked by {note["asked_by"]}, {note["asked"]})']
        for p in note['pictures']:
            lines.append(f'  {p["letter"]}: {p["name"] + ", " + p["made_by"] if "name" in p else "no name until it is answered"}')
        for a in note['answers']:
            lines.append(f'  {a["by"]} said, {a["when"]}: "{a["words"]}" ' + (
                f'That is {a["letter"]}, {a["chose"]}.' if a['chose'] else 'WHICH ONE IS OPEN.'))
        if not note['answers']:
            lines.append(f"  No answer yet. Show the files; then asks(S)[{self.number - 1}].read('the words of the answer')")
        return '\n'.join([*lines, '  files: ' + '\n         '.join(str(f) for f in self.files)])


def _meant(text, pictures, blind):
    """The one picture that an answer names, by its letter or its name. Two named, or none: nobody guesses."""
    by_letter = [p for p in pictures if re.search(rf'(?<![\w\']){p["letter"]}(?![\w\'])', text)]
    if [p['letter'] for p in by_letter] == ['A'] and re.match(
            r'\s*A\s+(?!is\b|looks?\b|wins\b|please\b|but\b|because\b|for\b|with\b)[a-z]', text):
        by_letter = []                              # "A bit darker" is no choice
    if not by_letter and re.fullmatch(r'\s*[a-h]\s*[.!]?\s*', text):
        by_letter = [p for p in pictures if p['letter'].lower() == text.strip(' .!\n').lower()]
    by_name = [] if blind else [p for p in pictures if re.search(rf'(?<!\w){re.escape(p["name"])}(?!\w)', text, re.I)]
    named = {p['letter']: p for p in by_letter + by_name}
    for p in named.values():                        # "not B", "anything but bright"
        what = p['letter'] if p in by_letter else re.escape(p['name'])
        if re.search(rf"\b(not|no|never|except|anything but|worst|hate|dislike|don't)\b[^,.;:\n]*(?<!\w){what}(?!\w)", text, re.I):
            return None
    return next(iter(named.values())) if len(named) == 1 else None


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


def _author():
    import os
    return os.environ.get('BENCH_AUTHOR') or 'agent'


def _now():
    return time.strftime('%Y-%m-%d %H:%M')
