"""questions: several questions to a person on one page, with or without pictures, where no photograph is there yet.

`ask` and `offer` belong to a photograph, which has a master. This one is for before that: may the long capture begin, which of
four masters, what may be deleted. The doors that stand before every page of the bench stand before this one too: see page.py."""
import base64
import html
import json
import pathlib
import re
import secrets

import cv2
import numpy as np

from . import closed, page as leaf, photograph as ph
from .help import call
from .sheet import its_light

FORM = pathlib.Path(__file__).with_name('questions.html')
WIDE = 1224                                         # pixels: a picture is made no wider than this


class Questions:
    """Some questions on one page. `page`: where it lies. `file`: the .json beside it, which holds the questions and what was
    answered; questions(file) opens it again. `asked`: the questions, in order. `answers`: {number from 1: the words}, the last
    word on each. `open`: the numbers that nobody answered yet."""

    def __init__(self, file):
        self.file = pathlib.Path(file).resolve()
        note = self._note()
        if note.get('kind') != 'questions':
            raise ValueError(f'{self.file.name} was not written by questions')
        self.asked, self._mark, self._said = [q['question'] for q in note['asked']], note['mark'], note['answers']
        self.page = self.file.with_suffix('.html')

    def _note(self):
        if not self.file.is_file():
            raise FileNotFoundError(f'{self.file} is not there: it holds the questions and the answers of its page')
        return ph.read(self.file)

    @property
    def answers(self):
        """{number from 1: the words}: the last word on each."""
        return {int(n): words for a in self._said for n, words in a['words'].items()}

    @property
    def open(self):
        """The numbers of the questions that nobody answered yet."""
        return [n for n in range(1, len(self.asked) + 1) if n not in self.answers]

    def read(self, text, by='its person'):
        """Take the text that the page gave, or lines typed by hand as "2: yes". They are kept word for word in `file`, a second
        answer beside the first. A line without a number belongs to the answer above it; one
        that begins with a figure and is no answer is refused, and so are two answers on a line typed by hand. What was understood is printed: read it, for
        it may be a person's yes. What a page made for other questions is refused."""
        found = _parsed(text, self._mark, len(self.asked))
        with closed.alone(self.file):                   # another may have answered since it was read
            note = self._note()
            note['answers'].append({'by': by, 'words': found, 'text': str(text)})
            ph.write(self.file, note)
        self._said = note['answers']
        print('Taken as: ' + '; '.join(f'{n}: {words}' for n, words in found.items()))
        return self

    def __repr__(self):
        said = self.answers
        return '\n'.join([f'{len(self.asked)} questions, {len(self.open)} open: {self.page}'] + [
            f'  {n}. {q}\n     {said.get(n, "no answer yet")}' for n, q in enumerate(self.asked, 1)])


def _parsed(text, its, many):
    """{number: words} of a text that a page gave, whose sign is `its`, or of lines typed by hand; `many` questions stand on the page."""
    mark, found, last = re.search(r'^\W*Questions ([0-9a-f]{8})\b', str(text), re.M), {}, None
    if mark and mark[1] != its:
        raise ValueError('this text answers the questions of another page. Nothing was kept')
    for line in str(text).splitlines():
        if not line.strip() or re.match(r'\W*Questions [0-9a-f]{8}\b', line):
            continue
        # "3:30 works" and "1.5 hours" begin with a figure and are no answers: after the sign comes no figure at once.
        one, others = re.match(r'\W*[Qq]?(\d+)\s*[:.)](?!\d)\s*(.*)$', line), None
        if one:
            last = str(int(one[1]))
        elif re.match(r'\W*[Qq]?\d', line):
            raise ValueError(f'the line "{line.strip()[:60]}" begins with a figure and is not read as an answer. Write "2: yes" for an '
                             'answer to question 2, or put a word before the figure. Nothing was kept')
        elif last is None:
            raise ValueError(f'the line "{line.strip()[:60]}" names no question, as "2: yes" does. Nothing was kept')
        words = one[2] if one else line
        if not mark:                                # typed by hand: two answers may stand on one line
            others = next((n for n in re.findall(r'(?<![\w.:])[Qq]?(\d+)\s*(?:[:)](?!\d)\s*|\.\s+)\S', words) if 1 <= int(n) <= many), None)
        if others:
            raise ValueError(f'the line "{line.strip()[:60]}" seems to answer question {others} too: give each answer its own line. '
                             'Nothing was kept')
        # A line without a number belongs to the answer above it: it may hold the condition of a yes.
        found.setdefault(last, []).append(words)
    found = {n: ' '.join(' '.join(words).split()) for n, words in found.items() if ' '.join(words).strip()}
    strange = [n for n in found if not 1 <= int(n) <= many]
    if strange or not found:
        raise ValueError((f'there is no question {strange[0]}' if strange else 'no line of this names a question, as "2: yes" does')
                         + f'. There are {many}. Nothing was kept')
    return found


def _picture(what):
    """A finished picture as 8 bits, [y, x, red green blue], no wider than a telephone shows."""
    what = getattr(what, 'codes', what)                             # a sheet
    if isinstance(what, np.ndarray):
        if what.dtype != np.uint8 or what.ndim != 3 or what.shape[2] != 3:
            raise ValueError(f'a picture on a page is a finished one: a file, a sheet, or 8 bits [y, x, 3], not {what.dtype} {what.shape}')
        a = what
    else:
        leaf.check_file(what)
        a = cv2.imdecode(np.fromfile(what, np.uint8), cv2.IMREAD_COLOR)
        if a is None:
            raise ValueError(f'{pathlib.Path(what).name} cannot be read as a picture')
        a = a[..., ::-1]
    if a.shape[1] > WIDE:
        a = cv2.resize(a, (WIDE, max(1, round(a.shape[0] * WIDE / a.shape[1]))), interpolation=cv2.INTER_AREA)
    return a


@call
def questions(out, asks=None, *, foot='', mb=6):
    """Puts several questions on one page for a telephone, before there is a photograph.

    When: A new animal lies on the stage and there is no master. May the capture begin, which side up, is the thread its own?
        Four questions at once, not four messages.
    Changes: nothing of a photograph. It writes a new page, .html, and a .json beside it that keeps the questions and the
        answers. .read(...) leaves an empty .json.lock there too, for two may answer at once. Delete them, and the questions
        are gone. An old file is never written over. Nothing is sent. It never asks: it is the question.
    Group: Beside the calls
    Asked as: several questions, questions on one page, list of questions, ask before the capture, no master yet, new
        animal, questionnaire, form, yes or no, ask him more than one thing, ask three
        things
    Arguments:
        out (a new .html file, or an old one): where the page goes. An old one without asks= opens its questions again.
        asks (a list): each a sentence, or (sentence, choices), or (sentence, choices, picture). The choices are a list of
            words to tap, [] for none; below them there is always room for his own words. The picture is a finished one: a .png,
            .jpg or .tiff file, what sheet gave (itself: of its file the page would not know the foot), or 8 bits [y, x, 3]. Under a file the page says what
            was done to its light and what that owes, from the record that an export leaves beside it, or that nobody says.
        foot (words): said at the top, such as what happens without an answer.
        mb (million bytes): the most that the page may weigh.
    Example:
        import numpy, tempfile
        leg = numpy.full((90, 160, 3), 90, 'uint8')
        q = questions(tempfile.mkdtemp() + '/new-beetle.html',
                      [('May the long capture begin?', ['yes', 'no, wait']), ('Is this leg whole?', [], leg), 'What is its name?'],
                      foot='Without an answer nothing is moved.')
        q.read('1: yes' + chr(10) + '3: Barnaby')
        q
    Gives: the questions: .page, .file, .asked, .answers {number: words}, .open. q.read(text) takes what he copied from
        the page, or lines typed as "2: yes"; a line without a number belongs to the answer above it. It prints what it
        understood: read that before you act on a yes. questions('new-beetle.html') opens them in another session.
    Costs: nothing.
    Cannot: send the page, or hear the answer: somebody hands it in. Know a person's name or a place in words: like every page
        it refuses paths, days, serial numbers and addresses, in the words and not in the pixels; the bare name of a folder
        it does not know, for no photograph is given. Take a master, a
        capture, or a painted answer: offer does that. For one question about a photograph take ask, whose answer goes into its
        history.
    Near: ask, offer, peek, sheet
    """
    file = pathlib.Path(out)
    if asks is None:
        return Questions(file.with_suffix('.json'))
    if isinstance(asks, str):
        raise ValueError('asks= is a list of questions: put this one in [ ]')
    out = leaf.place_for(out)
    if out.suffix != '.html':
        raise ValueError(f"this page is an .html file, not {out.suffix!r}: out='questions.html'")
    if out.with_suffix('.json').exists():
        raise FileExistsError(f'{out.with_suffix(".json")} is there already. Take a new name')
    rows, noted = [], []
    for n, one in enumerate(asks, 1):
        parts = [one] if isinstance(one, str) else list(one)
        sentence, choices, picture = [*parts, None, None][:3]
        if len(parts) > 3 or not isinstance(sentence, str) or not sentence.strip() or isinstance(choices, str):
            raise ValueError(f'question {n} is a sentence, or (sentence, [choices], picture)')
        choices = [str(c) for c in choices or []]
        leaf.check_words(None, **{f'question_{n}': ' '.join([sentence, *choices])})
        said = html.escape(sentence)
        row = [f'<section><h2>{n}. {said}</h2>']
        if picture is not None:
            row.append(f'<img alt="the picture of question {n}" src="data:image/jpeg;base64,{base64.b64encode(leaf._jpeg(_picture(picture), 90, True)).decode()}">')
            if isinstance(picture, (str, pathlib.Path)):
                row.append(f'<p>Of this picture, {html.escape(its_light(picture) or "its light: no mark")}.</p>')
        row += [f'<label><input type="radio" name="q{n}" value="{html.escape(c)}">{html.escape(c)}</label>' for c in choices]
        rows.append('\n'.join([*row, f'<textarea id="w{n}" aria-label="your own words on question {n}" placeholder="In your own words"></textarea></section>']))
        noted.append({'question': sentence, 'choices': choices})
    if not rows:
        raise ValueError('no question: give a list of them')
    leaf.check_words(None, foot=foot)
    mark = secrets.token_hex(4)
    mark = mark[:3] + secrets.choice('abcdef') + mark[4:]           # seven figures in a row would look like a number to hide
    fill = {'FOOT': html.escape(foot), 'QUESTIONS': '\n'.join(rows), 'DATA': json.dumps({'mark': mark, 'many': len(rows)})}
    page = re.sub(r'\{\{([A-Z]+)\}\}', lambda m: fill[m[1]], FORM.read_text('utf-8'))
    leaf.proof(page)
    if len(page.encode()) > mb * 1e6:
        raise ValueError(f'the page would be {len(page) / 1e6:.1f} MB, more than mb={mb}')
    with closed.new(out) as part:                       # the two come together, or neither
        part.write_text(page, 'utf-8', newline='\n')
        part.with_suffix('.json').write_text(json.dumps({'format': 1, 'kind': 'questions', 'mark': mark, 'asked': noted, 'answers': []},
                                                        indent=1, ensure_ascii=False), 'utf-8')
    print(f'{out}: a page of {len(page.encode()) / 1e6:.2f} MB. Nobody has it yet: sending it is your person\'s word')
    return Questions(out.with_suffix('.json'))
