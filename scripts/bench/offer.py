"""Put versions before the person, and keep the answer where the next agent finds it."""
import re
import secrets
import shutil
import time

from . import photograph as ph
from .look import gone_black, seal, unseal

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
        answer in the person's own words; .chosen is the picture that it names, or None where which one is open:
        a name counts only alone or after a plain word of choice, so "B is awful" chooses nothing.
    Costs: one full develop for each picture, one more to see what its ground key took, and its file on disk.
    Cannot: send it, or change a picture by the answer: that is a step of yours, taken afterwards. Nor prove who
        answered: by= is your word for it. An answer that the asking agent typed itself is marked as such.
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
    return [Row(p, S) for p in sorted((S.folder / 'offers').glob('*/')) if (p / 'choice.json').is_file()]


class Rows(list):
    """The offers of a photograph, the oldest first."""

    def __repr__(self):
        return '\n'.join(f'[{i}] {r}' for i, r in enumerate(self)) or 'no question was asked yet: offer(S, pictures, ask)'


class Row:
    """One question: `.question`, `.files`, `.answers`, `.chosen`, `.number`, `.folder`, `.read(text)`."""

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
        if note['blind']:
            note['pictures'] = pictures             # it is answered: now it may be known who was who
        ph.write(self.folder / 'choice.json', note)
        if not meant:
            print('  The words are kept. They choose no picture plainly, or more than one, so which one is meant stays open. '
                  'Ask again.')
        print(self)
        return self

    def __repr__(self):
        note = self._all
        lines = [f'offer {self.number}: {note["question"]} (asked by {note["asked_by"]}, {note["asked"]})']
        for p in note['pictures']:
            lines.append(f'  {p["letter"]}: {p["name"] + ", " + p["made_by"] if "name" in p else "no name until it is answered"}')
        for a in note['answers']:
            who = a.get('taken_by')
            hand = f' (typed by the one who asked, {who})' if who == note['asked_by'] else f' (typed by {who})' if who else ''
            lines.append(f'  {a["by"]} said, {a["when"]}{hand}: "{a["words"]}" ' + (
                f'That is {a["letter"]}, {a["chose"]}.' if a['chose'] else 'WHICH ONE IS OPEN.'))
        if not note['answers']:
            lines.append(f"  No answer yet. Show the files; then asks(S)[{self.number - 1}].read('the words of the answer')")
        return '\n'.join([*lines, '  files: ' + '\n         '.join(str(f) for f in self.files)])


# What may stand before a name and what after it, so that the words choose it. Everything else leaves the question open:
# to ask once more costs less than a choice that nobody made.
BEFORE = (r"(?:(?:yes|yeah|ok|okay|well|oh|definitely|clearly|surely|i|we|he|she|i'd|i'll|we'd|would|will|rather|really|like|likes|"
          r"love|loves|prefer|prefers|choose|chooses|chose|pick|picks|take|takes|keep|keeps|use|want|wants|go|goes|going|with|for|"
          r"vote|picture|version|number|the|please|my (?:choice|favourite|favorite|pick)(?: is)?|it is|it's|(?:the )?best(?: one)? is)"
          r"[\s,:!.]+)*")
AFTER = (r"(?: (?:one|picture|version))?(?:\s*[.!)]*\s*$|[\s,;.!:]+(?:please|but|and|because|since|only|just|with|though|although|if|for me|"
         r"it is|wins|is it|a (?:little|bit|touch)|slightly|\w+er\b|[\"']|is (?:the |my |much |clearly |a bit |by far )*(?:best|better|nicer|nicest|"
         r"good|great|right|perfect|lovely|beautiful|choice|favourite|favorite|fine|one|clearer|sharper)\b))")


def _meant(text, pictures, blind):
    """The one picture that an answer chooses, by its letter or its name. Two named, or none chosen: nobody guesses."""
    if '?' in text:
        return None
    text = ' '.join(text.split()).lstrip('( ')
    if re.fullmatch(r'[a-h] ?[.!)]*', text):
        text = text.upper()
    chosen = []
    for p in pictures:
        for name in [p['letter'], *([] if blind else [re.escape(p['name'])])]:
            hit = re.match(rf"(?i:{BEFORE})({name if name == p['letter'] else f'(?i:{name})'})(?!\w)(?i:{AFTER})", text)
            if hit:
                rest = text[:hit.start(1)] + '|' + text[hit.end(1):]
                chosen.append(p)
                if any(re.search(rf"(?<![\w']){q['letter']}(?![\w'])", rest) or not blind and
                       re.search(rf"(?<!\w){re.escape(q['name'])}(?!\w)", rest, re.I) for q in pictures if q is not p):
                    return None
                break
    return chosen[0] if len(chosen) == 1 else None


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
