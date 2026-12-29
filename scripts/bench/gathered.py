"""gathered: what people asked the bench, kept in their own store, for a person who writes ways of asking.

`note` writes one line for a search: the date, the question, how sure the answer was, and the calls that it named. The file is
asked-questions.txt in the folder that BENCH_STORE names, and nowhere else. One that found nothing goes into help-found-nothing.txt there too:
`found_nothing`. Without BENCH_STORE, with BENCH_ASKED_LOG=off, and where that folder is closed (closed.py) or lies in a repository, neither
is written: `place`. What looks like a path or like the name of a folder is taken out of the question first: `clean`. A name that is a plain
word stays, and most that begin a question. The command only prints. Nobody but a person puts a question on the kept list."""
import argparse
import datetime
import functools
import os
import pathlib
import re
import sys

from . import closed
from .asked import FILLS, HERE, QUIET, STILL, words

FILE, NOTHING = 'asked-questions.txt', 'help-found-nothing.txt'
OUT = '[...]'                                   # stands where something was taken out
FOLDER = re.compile(r'folders?|director(?:y|ies)|path', re.I)               # a word that a name follows or stands before
PLACE = re.compile(r'drive|disk|files?|stack|photograph|photo|capture|render|master', re.I)       # here too, if the name is a word that nobody knows
NAMED = ('named', 'called', 'name', 'is')
UNIT = re.compile(r'\d+(?:[.,]\d+)?(?:x|k|st|nd|rd|th|s|h|mm|cm|um|px|mp|gb|mb|tb|bit|bits|d|%)?|[a-z]\d', re.I)     # 4k, 300px, 16bit; and a4, k7


@functools.cache
def _spelt():
    """Every word that stands in the ways of asking and in the words of the same kind, as it is spelt there, small."""
    text = ' '.join((HERE / f).read_text(encoding='utf-8') for f in ('asked.txt', 'same-words.txt'))
    return {w.lower().strip(",.?!:;\"'()[]") for w in text.split()}


def _photographs():
    """The names of the photographs of this store: whoever gave them may have named them as a folder is named."""
    try:
        return {w.lower() for f in os.scandir(pathlib.Path(os.environ['BENCH_STORE']) / 'photographs') for w in (f.name, *re.split(r'[\W_]+', f.name)) if w}
    except (KeyError, OSError):
        return set()


def clean(question):
    """The question without what looks like a path or the name of a folder. Where it looks so it takes out too much
    rather than too little; but a name that is a plain word stays."""
    text = ' '.join(re.sub(r'[\x00-\x1f\x7f\u2028\u2029|]', ' ', question).replace('\u2019', "'").split())
    text = re.sub(r'(["\u201c\u201d`\u00ab\u00bb]).*?(?:["\u201c\u201d`\u00ab\u00bb]|$)|(?<!\w)[\'\u2018].*?(?:\'(?!\w)|$)', f' {OUT} ', text)     # what stands in quotes is a name
    mine, out, given = _photographs() - _spelt(), [], text.split()
    for k, word in enumerate(given):
        bare = word.strip(",.?!:;()[]{}<>'")
        last, after = (given[n].strip(",.?!:;'").lower() if 0 <= n < len(given) else '' for n in (k - 1, k + 1))
        small = set(words(bare)) <= STILL
        if word == OUT:
            out.append(word)
        elif re.search(r'[\\/]', word) and not re.fullmatch(r'\d+/\d+|and/or', bare) or re.match(r'\W*[A-Za-z]:', word) or re.search(r'[~%$@=*]\w|\w[~$@=*]', word):
            out.append(OUT)                     # a path, and what follows may be more of it, for a name of a folder may have spaces
            break
        elif last in ('named', 'called') or FOLDER.fullmatch(last) and not small or (last in NAMED or PLACE.fullmatch(last)) and _strange(bare):
            out.append(OUT)                     # the folder so and so
            break
        elif FOLDER.fullmatch(after) and not small or PLACE.fullmatch(after) and _strange(bare) or bare.lower() in mine or _like_a_name(bare, k):
            out.append(OUT)
        else:
            out.append(word)
    return re.sub(rf'(?:{re.escape(OUT)} ?)+', OUT + ' ', ' '.join(out)).strip()


def _strange(word):
    """A word that no way of asking has, as it is or without its ending."""
    return bool(word) and word.lower() not in _spelt() and not set(words(word)) <= _stems()


@functools.cache
def _stems():
    return {s for w in _spelt() for s in words(w)} | set(words(' '.join(QUIET | FILLS)))


def _like_a_name(word, place):
    if not word or word.lower() in _spelt() or re.fullmatch(r"[A-Za-z]+'[a-z]+", word):
        return False
    if re.search(r'\d', word):
        return not UNIT.fullmatch(word) or len(re.sub(r'\D', '', word)) > 4           # 2031-04-05, IMG0231, 20310405
    if re.search(r'[_\-\u2010-\u2015.+&#]', word.strip('-')):
        return True                                                                 # blue-beetle, blue_beetle, a.b
    if re.search(r'[a-z][A-Z]', word) or len(word) > 4 and word.isupper():
        return True                                                                 # BlueBeetle, BEETLES
    return bool(place) and word[0].isupper() and _strange(word)                      # a name in the middle of a sentence


def place(name=FILE):
    """(the folder where questions are kept, '') or (None, why none are), for both files alike."""
    given = os.environ.get('BENCH_STORE')
    if os.environ.get('BENCH_ASKED_LOG', '').strip().lower() == 'off':
        return None, 'BENCH_ASKED_LOG is off'
    if not given:
        return None, 'BENCH_STORE names no folder'
    try:
        real = closed.refuse(given)
        if not real.is_dir():
            return None, f'{given} is no folder'
        if real.is_relative_to(HERE.parents[1]) or any((p / '.git').exists() for p in (real, *real.parents)):
            return None, f'{given} lies in a repository'
        file = closed.refuse(real / name)
        if file != real / name or file.exists() and not file.is_file():             # a link that leads elsewhere
            return None, f'{real / name} is no file of its own'
        return real, ''
    except (OSError, ValueError) as why:
        return None, str(why).rstrip('.')


def home():
    """The folder where questions are kept, or None where none are."""
    return place()[0]


def note(question, how, names):
    """Write down one question that was asked, as far as it may be. It never disturbs an answer."""
    try:
        there = home()
        said = clean(question) if there else ''
        if len([w for w in said.split() if w != OUT]) < 2:
            return
        with open(there / FILE, 'a', encoding='utf-8', newline='\n') as f:
            f.write(f'{datetime.date.today()} | {said} | {how} | {" ".join(names) or "-"}\n')
    except (OSError, ValueError):
        pass


def found_nothing(question):
    """Write a question that found nothing into a file of its own too, where one may, and give back the sentence that says so, or why not."""
    there, why = place(NOTHING)
    if there:
        file = pathlib.Path(os.environ['BENCH_STORE']) / NOTHING
        try:
            with open(file, 'a', encoding='utf-8') as f:
                f.write(clean(question) + '\n')
            return f'It is written down in {file}, for whoever mends the help.'
        except (OSError, ValueError):
            why = f'{file} cannot be written'
    return f'It is not written down, for {why}.'


def read(stores):
    """({question: [(date, how, names)]}, [the stores without a file]), in the order in which they were asked."""
    asked, none = {}, []
    for store in map(pathlib.Path, stores):
        try:
            rows = (store / FILE).read_text(encoding='utf-8').splitlines()
        except OSError:
            none.append(store)
            continue
        for row in rows:
            part = row.split(' | ')
            if len(part) == 4:
                asked.setdefault(part[1], []).append((part[0], part[2], part[3]))
    return asked, none


HEADS = (('nothing', 'Nothing fitted. Is there a call for it, or a way of asking for what the bench does not do?'),
         ('outside', 'Told that the bench does not do this. Is that so?'),
         ('doubt', 'Answered with a guess. Which call was right?'),
         ('sure', 'Answered without a doubt. Was the first name the right one?'))


def main(given):
    a = argparse.ArgumentParser(prog='python scripts/asked.py gathered', description='Print the questions that people asked the bench, to be read by a person. Writes nothing.')
    a.add_argument('store', nargs='+', help='a folder that BENCH_STORE named for somebody')
    asked, none = read(a.parse_args(given).store)
    for store in none:
        print(f'no {FILE} in {store}', file=sys.stderr)
    for how, head in HEADS:
        some = sorted(((q, rows) for q, rows in asked.items() if rows[-1][1] == how), key=lambda one: -len(one[1]))
        if some:
            print(f'\n{head}')
        for q, rows in some:
            print(f'  {q}' + (f'   ({len(rows)} times)' if len(rows) > 1 else '') + f'\n      {rows[-1][0]}: {rows[-1][2]}')
    print(f'\n{len(asked)} questions, asked {sum(map(len, asked.values()))} times. Nothing was added to the kept ones: whoever knows the right call puts a question into '
          'PHRASES of scripts/test-help.py by hand, and a way of asking, in other words, into scripts/bench/asked.txt.')
    return 0 if asked else 2 if none else 0
