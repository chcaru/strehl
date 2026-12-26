"""questions: several questions to a person on one page, with or without pictures, where no photograph is there yet.

`ask` and `offer` belong to a photograph, which has a master. This one is for before that: may the long capture begin, which of
four masters, what may be deleted. The doors that stand before every page of the bench stand before this one too: see page.py."""
import base64
import html
import json
import os
import pathlib
import re
import secrets

import cv2
import numpy as np

from . import page as leaf
from .help import call

FORM = pathlib.Path(__file__).with_name('questions.html')
WIDE = 1224                                         # pixels: a picture is made no wider than this


class Questions:
    """Some questions on one page. `page`: where it lies. `file`: the .json beside it, which holds the questions and what was
    answered; questions(file) opens it again. `asked`: the questions, in order. `answers`: {number from 1: the words}, the last
    word on each. `open`: the numbers that nobody answered yet."""

    def __init__(self, file):
        self.file = pathlib.Path(file).resolve()
        note = json.loads(self.file.read_text('utf-8'))
        if note.get('kind') != 'questions':
            raise ValueError(f'{self.file.name} was not written by questions')
        self.asked, self._mark, self._said = [q['question'] for q in note['asked']], note['mark'], note['answers']
        self.page = self.file.with_suffix('.html')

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
        answer beside the first. What a page made for other questions is refused."""
        mark = re.search(r'^\W*Questions ([0-9a-f]{8})\b', str(text), re.M)
        if mark and mark[1] != self._mark:
            raise ValueError('this text answers the questions of another page. Nothing was kept')
        found = {n: ' '.join(words.split()) for n, words in re.findall(r'^\W*(\d+)\s*[:.)]\s*(\S.*)$', str(text), re.M)}
        strange = [n for n in found if not 1 <= int(n) <= len(self.asked)]
        if strange or not found:
            raise ValueError((f'there is no question {strange[0]}' if strange else 'no line of this names a question, as "2: yes"')
                             + f'. There are {len(self.asked)}. Nothing was kept')
        note = json.loads(self.file.read_text('utf-8'))
        note['answers'].append({'by': by, 'words': found, 'text': str(text)})
        part = self.file.with_name(f'{self.file.name}.{os.getpid()}.part')
        part.write_text(json.dumps(note, indent=1, ensure_ascii=False), 'utf-8')
        part.replace(self.file)
        self._said = note['answers']
        return self

    def __repr__(self):
        said = self.answers
        return '\n'.join([f'{len(self.asked)} questions, {len(self.open)} open: {self.page}'] + [
            f'  {n}. {q}\n     {said.get(n, "no answer yet")}' for n, q in enumerate(self.asked, 1)])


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
    Changes: writes a new page, .html, and a .json beside it that keeps the questions and the answers; an old file is never
        written over. Nothing is sent. It never asks for permission: it is the question.
    Group: Beside the calls
    Asked as: several questions, questions on one page, list of questions, ask before the capture, no master yet, new
        animal, questionnaire, form, yes or no, ask him more than one thing
    Arguments:
        out (a new .html file, or the .json of an old one): where the page goes; the .json opens the old questions again.
        asks (a list): each a sentence, or (sentence, choices), or (sentence, choices, picture). The choices are a list of
            words to tap, [] for none; below them there is always room for his own words. The picture is a finished one: a .png,
            .jpg or .tiff file, what sheet gave, or 8 bits [y, x, 3].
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
        the page, or lines typed as "2: yes". questions('new-beetle.json') opens them in another session.
    Costs: nothing.
    Cannot: send the page, or hear the answer: somebody hands it in. Know a person's name or a place in words: like every page
        it refuses paths, folders, days, serial numbers and addresses, in the words and not in the pixels. Take a master, a
        capture, or a painted answer: offer does that. For one question about a photograph take ask, whose answer goes into its
        history.
    Near: ask, offer, peek, sheet
    """
    file = pathlib.Path(out)
    if asks is None:
        return Questions(file)
    out = leaf.place_for(out)
    if out.with_suffix('.json').exists():
        raise FileExistsError(f'{out.with_suffix(".json")} is there already. Take a new name')
    rows, noted = [], []
    for n, one in enumerate(asks, 1):
        sentence, choices, picture = (*([one] if isinstance(one, str) else one), None, None)[:3]
        if not isinstance(sentence, str) or not sentence.strip() or isinstance(choices, str):
            raise ValueError(f'question {n} is a sentence, or (sentence, [choices], picture)')
        choices = [str(c) for c in choices or []]
        leaf.check_words(None, **{f'question_{n}': ' '.join([sentence, *choices])})
        said = html.escape(sentence)
        row = [f'<section><h2>{n}. {said}</h2>']
        if picture is not None:
            row.append(f'<img alt="the picture of question {n}" src="data:image/jpeg;base64,{base64.b64encode(leaf._jpeg(_picture(picture), 90, True)).decode()}">')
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
    with open(out, 'x', encoding='utf-8', newline='\n') as f:
        f.write(page)
    with open(out.with_suffix('.json'), 'x', encoding='utf-8') as f:
        json.dump({'format': 1, 'kind': 'questions', 'mark': mark, 'asked': noted, 'answers': []}, f, indent=1, ensure_ascii=False)
    print(f'{out}: a page of {len(page.encode()) / 1e6:.2f} MB. Nobody has it yet: sending it is your person\'s word')
    return Questions(out.with_suffix('.json'))
