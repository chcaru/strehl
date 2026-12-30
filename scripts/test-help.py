"""The help tells the truth: every public name has a whole page, every example runs, and the made
stack is the same bytes everywhere. Run: python scripts/test-help.py

The examples that merge need BENCH_PROGRAM, a strehl built from this source; without it they are
skipped and say so, and what is read from the code alone is still checked. They take the graphics
card: follow the machine's own rules about sharing it. A minute on a quiet PC, several when it is
busy, and 400 MB in STREHL_TEST_TMP.
"""
import contextlib
import hashlib
import importlib
import inspect
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench
H = sys.modules['bench.help']

# The shots of `stack` and `crossed`. A change of the made stack changes them, and is meant to.
SHOTS = 'd7c080c68c75e04a957b7db6b1ef3b39e15aebdd117b976eb6df20294eb88650'
CROSSED = '7cebdb9c2dec31c062551fb53a75f33cdf712bc196f835ab8741854d0b5ebe0b'
PROGRAM = os.environ.get('BENCH_PROGRAM')
SHELF = (H.ROOT / 'shelf/index.txt').is_file()


# What people typed, and where it must lead. The first two sets were known when the words of the pages were
# chosen. The third was written before, by the author of the help; the first count on it was 9 of 12 and 5 of 5.
PHRASES = (
    ("the review's", {
        'the wing case has gone plasticky in one patch and I want to know why': 'window lost',
        'there is a bit of fluff on the antenna, get rid of it': 'cover',
        'one leg is bent under, can I straighten it': 'retouch',
        'I messed up, go back to how it was before': 'undo',
        'show me the left eye as big as it gets': 'look',
        'merge only the front half of the frames': 'fold',
        'a grey milky glow round the bright edges': 'fold',
        'I want arrows with the names of the body parts': 'compose',
        'did the camera even catch the hairs on the foot': 'lost',
        'save this version so I can compare it tomorrow': 'keep'},
     ('charge the battery of my camera', 'what does this beetle eat', 'print an invoice', 'play music while I wait',
      'which lens should I buy')),
    ('typed by the agents of the measure', {
        'which frames saw grain in the pit': 'window', 'soft: frames, placement or merge': 'window fold lost',
        'grain or noise': 'window', 'how much of the fine grain is real and how much is noise': 'window',
        'use only some planes': 'fold', 'delete the shots': 'guards', 'delete the shots to free the disk': 'guards',
        'two wings overlap, keep only the front one, use only some frames': 'fold',
        'take a crumb off and prove nothing else changed': 'cover', 'undo what another agent did': 'undo',
        'scale bar how big is it': 'compose', 'grey dirty collar around a dark pit on a bright patch': 'fold'}, ()),
    ("the author's", {
        'the legs look like wax': 'window', 'make a short film that goes through the focus': 'compose',
        'there is a cat hair lying across the thorax': 'cover',
        'put the two versions next to each other so I can see which is better': 'look offer',
        'how many millimetres long is it': 'compose stack', 'was this claw ever in focus': 'lost',
        'I do not want anybody to touch the eyes any more': 'keep',
        'the back is far too dark, lift the shadows': 'develop layer',
        'is there already a tool for glittery scales': 'shelf', 'give me the depth map as an array': 'field',
        'what happens if I leave the clamp out': 'fold', "roll back yesterday's edit": 'undo'},
     ('book a train to Bristol', 'what is the capital of Peru', 'my printer is out of toner',
      'write a poem about autumn', 'fix the leaking tap')),
    ("a stranger's, for the photograph's own calls", {
        'I want to start with the beetle I shot yesterday': 'stack', 'which way up is it': 'stack',
        'straighten the horizon and crop it': 'stack', 'what is there to work on': 'stacks',
        'list all my animals': 'stacks', 'names of the photographs': 'stacks',
        'is it sharp at full size': 'look', 'hide some faults and see whether I find them': 'look',
        'which of these four tiffs is the newest merge': 'renders', 'how was this file made': 'renders',
        'which switches were used for the old render': 'renders', 'give the claw a name': 'field',
        'select only the wings': 'field', 'the raw numbers for my own program': 'field',
        'write a jpeg for the web': 'develop', 'make it a bit brighter': 'develop',
        'more contrast and less colour': 'develop', 'let him pick his favourite of three': 'offer',
        'a blind test between two versions': 'offer', 'ask my wife which one she likes': 'offer',
        'did he answer yet': 'asks', 'which questions are still open': 'asks', 'what did she choose last week': 'asks'},
     ('order a pizza', 'how warm is it in Oslo', 'translate this letter', 'when is Easter')),
    ("the window lane's, for its five pages", {
        'where does this grey light in the hole come from': 'why along window',
        'which planes went into this pixel': 'why', 'explain this pixel to me': 'why',
        'did the clamp paint this patch': 'written_by', 'how much was the value cut off': 'written_by',
        'was this written by an average of everything': 'written_by',
        'did anything go wrong without telling me': 'refused', 'some planes could not be placed': 'refused',
        'the graphics card fell back to the processor': 'refused',
        'show me the stack from the side': 'along', 'a cross section through the eye': 'along',
        'how does the glint spread through the focus': 'along',
        'was the eye sharp in any of the shots': 'lost', 'must I shoot the claw again': 'lost ask',
        'does every leg lie inside the frame before the long capture': 'peek', 'is an antenna missing on one side': 'peek',
        'is the white fluff its own or dirt': 'ask', 'he wants to paint it with a finger on his phone': 'offer',
        'take what he answered in the chat': 'asks offer',
        'did the camera catch the bristles': 'lost'},
     ('what time is lunch', 'renew my passport', 'the car needs new tyres')),
    ("the window lane's, for its second seven", {
        'at which scale did the detail go missing': 'by_size', 'take this dark patch apart': 'by_size',
        'which planes feed this area and how much': 'by_size',
        'I want to write my own rule for picking planes': 'replay', 'try a cure without building anything': 'replay',
        'what if only the sharp planes had a vote': 'replay',
        'is the skin texture still there': 'texture', 'has it been over-sharpened': 'texture',
        'how sharp is this against the best shot': 'texture',
        'light that comes from another plane': 'foreign', 'a blurred glint smeared on the skin': 'foreign',
        'did my change bring in a veil': 'foreign',
        'is my version noisier': 'noise_in', 'did the noise go up': 'noise_in', 'is that noise or detail': 'noise_in window',
        'can you see the edge of my mask': 'seam', 'does the patch show a border': 'seam',
        'is there a line where the repair begins': 'seam',
        'blind test of two versions': 'blind', 'would anybody prefer mine': 'blind',
        'let a judge choose without knowing': 'blind',
        'what will this merge look like after the restoration': 'finish',
        'try a switch of the glint layer at one place': 'finish'},
     ('water the plants', 'how old is the moon')),
    ("the gaps lane's, for the calls that agents had written by hand", {
        'fold only planes 90 to 115': 'fold', 'do the far away planes spoil it': 'fold',
        'where did the hairs go in the merge': 'drawing lost', 'a map of the detail that the merge lost': 'drawing',
        'how much of the picture did the merge lose': 'drawing',
        'what does my cure cost elsewhere': 'price', 'what got worse with the new merge': 'price',
        'is the black ground still black': 'price', 'did I dim the glints': 'price',
        'a picture for his phone with before and after': 'sheet', 'several places in one picture with titles': 'sheet',
        'single shot, today and the cure side by side': 'sheet',
        'several questions at once and there is no master yet': 'questions', 'put four questions to him': 'questions',
        'picture for whatsapp': 'sheet', 'compare three versions side by side for his mobile': 'sheet',
        'exclude the back planes': 'fold', 'merge just the front planes': 'fold', 'which light value is white after develop': 'develop'},
     ('is there milk in the fridge', 'how tall is the Eiffel tower')),
    ("the outline lane's, for its three calls", {
        'cut the beetle out with all its hairs': 'outline', 'a mask of the whole animal with its legs': 'outline',
        'where is the edge of the animal': 'outline', 'separate it from the black ground': 'outline',
        'is there dust on the black ground': 'crumbs', 'which specks beside the animal are dirt': 'crumbs',
        'find the fibres on the background': 'crumbs', 'take that speck off the wing case': 'cover',
        'hide a scratch with skin from beside it': 'cover', 'patch over a stain in the finished file': 'cover'},
     ('book a table for two', 'how do I tie a tie', 'renew the insurance', 'who won the lottery', 'boil an egg')),
    ("the judge's, for the read that every review had written by hand", {
        'judge two whole renders blind beside the single shots': 'judge', 'is the new render nearer to the shots than the old one': 'judge',
        'review a cure with hidden checks': 'judge', 'compare two masters at places drawn by lot': 'judge', 'count places nearer, alike and farther': 'judge',
        'the answer key of a blind read': 'judge'},
     ('who won the football', 'boil an egg')),
    ("the arms lane's, for what two picture lanes wrote by hand", {
        'what does an arm cost': 'price', 'what else moved between two arms': 'price', 'leave out planes': 'fold', 'merge without some planes': 'fold',
        'crops of planes and merges in one light': 'sheet', 'crops of the single shots beside the arms': 'sheet',
        'grain in dark plain skin': 'noise_in price', 'is the arm noisier than today': 'noise_in price', 'which of two arms is nearer to the shots': 'judge',
        'fold several sets of switches': 'arms', 'how strongly the merge draws': 'drawing', 'modulation by band': 'drawing', 'restoration off': 'finish',
        'render a whole stack with a switch': 'render'},
     ('fetch the parcel', 'when does the train leave')),
    ("the whole renders', for what three lanes wrote by hand on one day", {
        'did my render come out right': 'first_look', 'check a new master before I use it': 'first_look', 'does the record belong to this file': 'first_look',
        'are there nan in the render': 'first_look', 'which switches differ between two masters': 'first_look renders',
        'is this master really the merge I think it is': 'lies_on', 'hold a whole render against a kept window': 'lies_on',
        'is the switch in the master or was it forgotten': 'lies_on', 'was the render shifted by a part of a pixel': 'lies_on',
        'glints from one render and skin from another': 'mix', 'blend two masters with a mask': 'mix', 'combine two merges': 'mix',
        'show me every piece of my mask': 'pieces', 'how much of the picture does my mask cover': 'pieces', 'places by lot inside a mask': 'pieces',
        'give one piece of the mask back': 'pieces'},
     ('mow the lawn', 'how deep is the lake')),
    ("the near lane's, for what the first uses did by hand", {
        'mend a torn glint': 'fold lost', 'fold only the sharp planes near a place': 'fold', 'bring one hair back into the merge': 'fold',
        'where are hairs of the shots missing in the whole window': 'lost drawing', 'name all places where the merge lost detail': 'lost drawing',
        'take a single shot through the finish of the finished picture': 'through', 'lay one shot beside the finished picture': 'through judge',
        'is the finished picture still true to the shot': 'through judge'},
     ('sharpen the kitchen knife', 'who painted the ceiling')),
    ("the near lane's second, for what the first picture lane did by hand", {
        'every light that fell between two pictures': 'fallen', 'did the new file lose a speck': 'fallen', 'small lights that are gone in the new version': 'fallen',
        'is every mended place nearer its sharp shot': 'nearer', 'how many of my mends came nearer to the shot': 'nearer',
        'which places of this animal were opened before': 'windows', 'how much of the animal do the opened places cover': 'windows',
        'was this smudge ever in focus in any frame': 'sharpest', 'the best frame for this spot': 'sharpest along', 'is it a blurred thing or a hair': 'sharpest',
        'a sheet of the lost places before and after': 'lost sheet', 'the TIFF and the JPGs of the mended picture': 'through'},
     ('feed the goldfish', 'where did I park the bicycle')),
    ("the practitioners', who had only the pages", {
        'find out why a glint is torn and mend it': 'lost why', 'show where a picture loses most against its single shots, and why': 'lost',
        'open a window that is kept already, by its folder': 'window', 'open a window that lies on disk, without the capture': 'window',
        'disk is filling up, which files may I delete': 'disk', 'delete kept windows and free disk space': 'disk',
        'take the card lock, wait my turn for the graphics card': 'queue', 'is the graphics card free': 'queue',
        'who changed what since yesterday': 'undo', 'take it all back to how it was': 'undo',
        'can I start the long capture, trial shots of a new beetle': 'peek',
        'which master do I work on and how was each made': 'renders'}, ()))


HANDED = [getattr(importlib.import_module(f'bench.{m}'), k) for m, k in (
    ('why', 'Why'), ('along', 'Cut'), ('lost', 'Lost'), ('by_size', 'BySize'), ('replay', 'Sizes'),
    ('replay', 'Replayed'), ('measure', 'Texture'), ('measure', 'Foreign'), ('measure', 'Noise'),
    ('measure', 'Seam'), ('finish', 'Finish'), ('blind', 'Sheet'), ('blind', 'Score'), ('peek', 'Peek'), ('offer', 'Row'), ('offer', 'Rows'),
    ('drawing', 'Drawing'), ('price', 'Price'), ('sheet', 'Sheet'), ('questions', 'Questions'),
    ('judge', 'Deck'), ('judge', 'Counts'), ('arms', 'Arm'), ('arms', 'Arms'), ('strength', 'Strength'), ('price', 'Prices'),
    ('outline', 'Outline'), ('outline', 'Unsure'), ('crumbs', 'Crumb'), ('crumbs', 'Crumbs'), ('cover', 'Covering'),
    ('first_look', 'FirstLook'), ('lies_on', 'Lies'), ('mix', 'Mixed'), ('pieces', 'Pieces'), ('pieces', 'Back'),
    ('grid', 'Grid'), ('through', 'Through'), ('fallen', 'Fallen'), ('nearer', 'Nearer'), ('windows', 'Windows'), ('sharpest', 'Sharpest'), ('sharpest', 'Shot'), ('sharpest', 'Shots'), ('near', 'Nears'))]


def said(what, **more):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        bench.help(what, **more)
    return out.getvalue()


def strays():
    """Public names that the import brings in, or that the package defines, without a page."""
    out = [n for n in bench.__all__ if n not in H.CALLS]
    for name, it in vars(bench).items():
        if name[0] == '_' or getattr(it, '__module__', '').split('.')[0] != 'bench':
            continue
        if inspect.isclass(it) and not it.__doc__ or inspect.isfunction(it) and name not in (*H.CALLS, 'call'):
            out.append(name)
    return out


def bare(kind):
    """Public properties and methods of a class that is handed out, without a word on them."""
    return [f'{kind.__name__}.{n}' for n, m in vars(kind).items() if n[0] != '_' and not n.isupper()
            and (isinstance(m, property) or inspect.isfunction(m)) and not m.__doc__
            and not re.search(rf'`{n}`', kind.__doc__ or '')]


def seven(w):
    """One of everything that the calls of the second round hand out."""
    kept = []
    a = bench.replay(w, vote=lambda h: kept.append(h) or {})
    mask = np.zeros(w.shape)
    mask[60:140, 60:140] = 1
    sheet = bench.blind(w, {'a': w.whole, 'b': w.planes[0]}, rows=1, size=32)
    return [*kept, a, bench.by_size(a), bench.texture(w, a), bench.foreign(w, a), bench.noise_in(a, 1),
            bench.seam(a, mask, w.whole), sheet, sheet.score({n: 'none' for n in range(1, sheet.rows + 1)})]


# What an example says where its last line hands out no light: the first prints, the second gives words. The veil that is laid in
# must be named, and the switch that the light lacks.
TELLS = {'price': r'\n  spoilt, new light: \d+, \d+ ', 'lies_on': '^a switch is not in it$', 'windows': '^of a picture of another size$'}


def tells(name, gave, printed):
    """Whether such an example says what it is there to show."""
    return re.search(TELLS[name], gave if isinstance(gave, str) else printed) is not None


STORE = tempfile.TemporaryDirectory(prefix='help-test-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
unittest.addModuleCleanup(STORE.cleanup)


@contextlib.contextmanager
def a_store():
    """One store for all: the made stack is drawn once."""
    with mock.patch.dict(os.environ, BENCH_STORE=STORE.name):
        yield STORE


class Pages(unittest.TestCase):
    """What the code alone tells. No engine."""

    def test_every_public_name_has_a_whole_page(self):
        self.assertEqual(strays(), [])
        self.assertEqual([f for name in H.CALLS for f in H.faults(name)], [])
        at = lambda module, *names: [getattr(sys.modules[f'bench.{module}'], n) for n in names]
        import bench.hunt, bench.place                                          # noqa: E401, F401
        self.assertEqual([b for k in (bench.Window, bench.Folded, *HANDED, *at('made', 'Made'),
                                      *at('photograph', 'Stack', 'Frame'),
                                      *at('look', 'Look'), *at('renders', 'Renders', 'Row'), *at('field', 'Field'),
                                      *at('develop', 'Picture', 'Finished'), *at('offer', 'Row', 'Rows'),
                                      *at('hunt', 'Hunt', 'Score'), *at('place', 'Place')) for b in bare(k)], [])

    def test_a_name_without_a_page_fails(self):
        def peep(folder):
            pass
        peep.__module__ = 'bench'
        with mock.patch.object(bench, 'peep', peep, create=True):
            self.assertEqual(strays(), ['peep'])                    # public, and not under @call
        with mock.patch.dict(H.CALLS):
            H.call(peep)                                            # under @call, and without a docstring
            self.assertIn('peep: no For', H.faults('peep'))
            self.assertIn('peep: argument folder is not on its page', H.faults('peep'))

    def test_an_argument_renamed_in_the_code_alone_fails(self):
        text = inspect.getsource(bench.window.__wrapped__)
        self.assertEqual(text.count('size=None,'), 1)
        names = dict(vars(bench))
        with mock.patch.dict(H.CALLS):
            exec(text.replace('size=None,', 'side=None,'), names)     # its page still says size
            found = H.faults('window')
            self.assertIn('window: argument side is not on its page', found)
            self.assertIn('window: its page has an argument size that the code lacks', found)
            wrongly = "its example calls window wrongly: got an unexpected keyword argument 'size'"
            self.assertIn(f'window: {wrongly}', found)
            self.assertIn(f'fold: {wrongly}', H.faults('fold'))     # and so does everybody who calls it

    def test_the_first_screen_is_one_screen_and_true(self):
        text = said(None)
        self.assertLessEqual(len(text.splitlines()), 45)
        self.assertLessEqual(max(map(len, text.splitlines())), 110)
        runs, _, rest = text.partition('Not built yet:')
        others = re.findall(r'\w+', rest.partition('More pages:')[2].partition('.')[0])
        for name in bench.__all__:
            if H.parts(name)['Group'] == H.GROUPS[-1]:
                self.assertIn(name, others)
            else:
                self.assertRegex(runs, rf'\n  {name} ')
        for name in H._planned():
            self.assertNotRegex(runs, rf'\n  {name} ')
            self.assertIn(name, rest)
            self.assertIn('Without one, by hand' if name in H.HISTORY else 'NOT BUILT', said(name))
            self.assertNotIn('nobody has written', said(name))
        with mock.patch.dict(H.CALLS, keep=H.CALLS['fold']):        # a call that comes leaves the line by itself
            self.assertNotRegex(said(None).partition('Not built yet:')[2].partition('Each')[0], r'\bkeep\b')       # keep_recipe is another

    def test_a_sentence_for_several_names_is_whole_for_each(self):
        got = H.listed('rule, weights: write it yourself, for no\n    call does it.\nstop: read it.')
        self.assertEqual([got[k][1] for k in ('rule', 'weights', 'stop')], ['write it yourself, for no call does it.'] * 2 + ['read it.'])

    def test_the_guards_are_those_of_the_design(self):
        text = (H.ROOT / H.DESIGN).read_text(encoding='utf-8')
        names = re.findall(r'^\| \*\*\d\. (.*?)\*\* \|', text.partition('**Seven guards')[2], re.M)[:7]
        self.assertEqual([g[0] for g in H.GUARDS], names)
        self.assertIn('The rig', said('guards'))

    def test_the_pages_on_the_queue_and_the_disk(self):
        text = said('queue')
        code = '\n'.join(H.HOLD)
        self.assertIn(H.HOLD[1], text)
        compile(code, 'the hold', 'exec')
        from bench import pace, render
        need = float(re.search(r'asks for (\d+) GB', ' '.join(text.split()))[1])
        self.assertEqual((pace.START_GB, inspect.signature(pace.held).parameters['need'].default), (need, need))
        self.assertIn('need', inspect.signature(render.held).parameters)
        self.assertIsNone(sys.modules['bench.develop']._weight(mock.Mock(lying=(4000, 2000))))
        self.assertTrue(sys.modules['bench.develop']._weight(mock.Mock(lying=(4001, 2000))))
        for name in ('BENCH_LOCKS', 'BENCH_LANE', 'BENCH_HOME'):
            self.assertIn(name, text)
        for name in [p.name for p in pace.doors(Path('none'))] + ['slots.txt', 'gpu3.lock', 'which says so']:
            self.assertIn(name, ' '.join(text.split()))
        text = said('disk')
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, BENCH_STORE=t):
            self.assertEqual(sys.modules['bench.look']._looks(None)[0], Path(t) / 'looks')
        self.assertIn("deleting one frees nothing", ' '.join(text.split()))
        self.assertIn('sharing its card. See python scripts/bench queue', ' '.join(said('guards').split()))

    def test_a_folder_of_shots_alone_is_no_photograph_and_the_refusal_says_what_is(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, BENCH_STORE=t):
            shots, empty = Path(t, 'shots'), Path(t, 'empty')
            shots.mkdir()
            empty.mkdir()
            (shots / 'one.ARW').write_bytes(b'')
            with self.assertRaisesRegex(LookupError, r'nobody has merged. peek\(folder\)'):
                bench.stack(shots)
            with self.assertRaises(LookupError) as why:
                bench.stack(empty)
            self.assertNotIn('peek', str(why.exception))
            self.assertFalse(Path(t, 'photographs').exists())       # a refusal leaves nothing behind

    def test_a_master_that_nobody_cleared_is_looked_up_in_the_list_of_switches(self):
        told = sys.modules['bench.renders']._register
        self.assertIn('is not cleared; read ', told({'STREHL_GLINT_LAYER_RING': 'layer'})[0])
        self.assertEqual(told({'STREHL_GLINT_LAYER_RING': 'lowpass', 'STREHL_GLINT_LAYER_DUMP': 'x', 'STREHL_NONE': '1'}),
                         ['  Nobody says whether STREHL_NONE was cleared.'])

    def test_a_refusal_names_the_argument_that_would_work(self):
        for call, words in ((lambda: bench.window('x', at=(1, 1), side=3), ['no side=', 'It has size=']),
                            (lambda: bench.fold(1, mask=2), ['no mask= yet', 'with your mask']),
                            (lambda: bench.fold(1, quux=2), ['no quux=', 'It takes w, recipe']),
                            (lambda: bench.window('x'), ["'at'"])):
            with self.assertRaises(TypeError) as why:
                call()
            for word in (*words, 'Its page: help('):
                self.assertIn(word, str(why.exception))
            for name in H._planned():
                self.assertNotRegex(str(why.exception), rf'\b{name}\(')

    def test_one_refusal_names_all_that_a_first_call_needs(self):            # (a)
        with mock.patch.dict(os.environ):
            for name in ('BENCH_PROGRAM', 'BENCH_STORE'):
                os.environ.pop(name, None)
            screen = said(None)
            with self.assertRaises(FileNotFoundError) as why:
                bench.window('x', at=(500, 500))
            self.assertIn('BENCH_SHELF names a folder for tools of your own: see put.', ' '.join(screen.split()))
            for text in (screen.replace('BENCH_SHELF', ''), str(why.exception)):    # no first call needs that one
                self.assertEqual(set(re.findall(r'BENCH_\w+', text)), {'BENCH_PROGRAM', 'BENCH_STORE'})
                self.assertIn('BENCH_STORE a folder that exists, with about 7 GB of room for each place', ' '.join(text.split()))
            os.environ['BENCH_STORE'] = tempfile.gettempdir()
            self.assertIn('Missing here: BENCH_PROGRAM.', ' '.join(said(None).split()))
            os.environ |= {'BENCH_PROGRAM': 'a program', 'BENCH_SHELF': 'my tools'}
            self.assertIn('Your own shelf: my tools\n', said(None))

    @unittest.skipUnless((H.ROOT / H.REGISTER).is_file(), 'this copy lacks the register of switches')
    def test_the_refusal_of_a_switch_says_which_kind_it_is(self):            # (b)
        engine = ('--set {}: a kept window cannot be folded under it. It is unknown here, or acts before the merge '
                  '(placing, ...) or after it')
        for name, words in (('STREHL_SITE_HITS', "window(..., switches={'STREHL_SITE_HITS': ...})"),
                            ('STREHL_ALIGN', 'settled before a window is kept'),
                            ('STREHL_RESTORE_GLINTS', 'acts after the merge'),
                            ('STREHL_GLINT_LAYER', 'acts after the merge'),
                            ('STREHL_DECODE_THREADS', 'changes no pixel'),
                            ('STREHL_NONSENSE', 'the engine has no such switch'),
                            ('STREHL_GLINT_LAYR', 'no such switch. It has STREHL_GLINT_LAYER')):
            text = H.which(engine.format(name))
            self.assertTrue(text.startswith(name))
            self.assertIn(words, text)
            self.assertEqual(sum(w in text for w in ('settled before', 'acts after the merge, and', 'no such switch',
                                                     'changes no pixel')), 1, text)
        self.assertEqual(H.which('another fault'), 'another fault')

    def test_the_page_of_window_says_what_it_spends(self):                   # (c)
        costs = ' '.join(H.parts('window')['Costs'].split())
        memory = int(re.search(r'about (\d+) GB of memory', costs)[1])
        for word in ('Nobody deletes them', 'w.folder', '8 GB', 'graphics card', 'A NEW PLACE READS THE WHOLE STACK ONCE'):
            self.assertIn(word, costs)
        from bench import whole                                             # the page and what is foretold say the same
        for (short, twice), (gb, *_) in whole.MEASURED.items():
            self.assertRegex(costs, rf'\b{gb:.0f}\b', (short, twice))
        for size, planes, gb in ((800, 131, 8), (800, 182, 11), (1600, 182, 17), (2000, 182, 21)):
            self.assertAlmostEqual(whole.window_gb(size, planes), gb, delta=.65)
            self.assertRegex(costs, rf'\b{gb}\b')
        record = H.ROOT / 'experiments/agent-toolbox-3/window/checks.md'
        if record.is_file():
            row = re.search(r'^\| Peak memory of the filling render.*', record.read_text(encoding='utf-8'), re.M)[0]
            self.assertLessEqual(min(abs(float(gb) - memory) for gb in re.findall(r'([\d.]+) GB', row)), 1.5)

    def test_the_way_back_by_hand_is_told_as_it_is(self):                    # (d)
        page = ' '.join(said('undo').split())
        for word in ('Ctrl Z', 'as long as its window is open', 'today there is no way back', 'new name'):
            self.assertIn(word, page)
        desktop = H.ROOT / 'crates/strehl-ui/README.md'
        if desktop.is_file():
            self.assertRegex(desktop.read_text(encoding='utf-8'), r'\| Ctrl Z / Ctrl Shift Z \| everywhere \| undo')
        self.assertIn('Undo is not built', said(None))

    def test_the_proof_by_hand_for_what_you_draw_proves_it(self):
        """It stood under the way by hand while `retouch` was planned, and stands on its page now."""
        proof = re.search(r'numpy\.array_equal\(before\[.*?\], after\[.*?\]\)', ' '.join(H.parts('retouch')['Gives'].split()))[0]
        before, marks = np.arange(48.0).reshape(4, 4, 3), np.zeros((4, 4), np.uint8)
        marks[1:3, 1:3] = 3
        after = before + 0.5 * (marks > 0)[..., None]
        names = {'numpy': np, 'before': before, 'after': after, 'r': mock.Mock(marks=marks)}
        self.assertTrue(eval(proof, names))
        after[0, 0, 0] += 1                                         # one value outside the marks
        self.assertFalse(eval(proof, names))

    def test_a_file_named_for_the_way_by_hand_is_there(self):
        self.assertEqual([(p.name, key) for p in H._planned().values() for key in p.tonight if not H._tonight([key])], [])
        named = re.findall(r'experiments/[\w./-]+', ' '.join(h for p in H._planned().values() for h in p.hand))
        self.assertTrue(named)
        if (H.ROOT / 'experiments/agent-toolbox-4').is_dir():
            self.assertEqual([n for n in named if not (H.ROOT / n).exists()], [])

    def test_a_guard_says_what_the_design_says(self):
        rows = re.findall(r'^\| \*\*\d\. (.*?)\*\* \| (.*) \|$', (H.ROOT / H.DESIGN).read_text(encoding='utf-8').partition(
            '**Seven guards')[2], re.M)[:7]
        for (name, text), (_, row) in zip(H.GUARDS, rows, strict=True):
            self.assertRegex(text, r'\b(Ask|[Nn]ever|yes|first)\b', name)
            self.assertGreaterEqual(len(set(H._stems(text)) & set(H._stems(row))), 3, name)

    def test_the_search_leads_there_and_says_when_nothing_fits(self):        # (e)
        def first(asked):
            text = said(asked)
            return (re.findall(r'^  (\w+) \((?:a call|a page|not built yet|for a photograph with a history|what cannot[^)]*)\):', text, re.M)[:3],
                    text.startswith('Nothing here fits'))
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, \
                mock.patch.dict(os.environ, BENCH_STORE=t):
            for whose, wishes, nothing in PHRASES:
                led = [asked for asked, calls in wishes.items()
                       if set(first(asked)[0]) & set(calls.split()) and not first(asked)[1]]
                told = [asked for asked in nothing if first(asked)[1]]
                self.assertGreaterEqual(len(led), 0.8 * len(wishes), (whose, set(wishes) - set(led)))
                self.assertGreaterEqual(len(told), 0.8 * len(nothing), (whose, set(nothing) - set(told)))
                print(f'search, {whose}: {len(led)} of {len(wishes)} led there, {len(told)} of {len(nothing)} told '
                      'that nothing fits', file=sys.stderr)

    def test_the_calls_of_a_history_are_found_and_are_not_on_the_screen(self):
        """The second review's M9: the way out of a refused history was in no answer."""
        for words in ('merged again', 'I merged the photograph again and the history is refused'):
            self.assertIn('  merged_again (for a photograph with a history)', H.search(words).splitlines()[2])
        for words, name in (('undo a step', 'undo'), ('take back the wrong step', 'undo'), ('hold this place', 'keep'),
                            ('save this version', 'keep'), ('is it drawn or real', 'marks_of'), ('what does this picture owe', 'marks_of')):
            self.assertIn(f'  {name} (for a photograph with a history)', H.search(words).splitlines()[2], words)
        for name, (file, _) in H.HISTORY.items():
            self.assertNotIn(name + ' ', H.screen())
            self.assertIn(f'from bench.{file} import {name}', H._history_page(name))
            self.assertLessEqual(max(map(len, H._history_page(name).splitlines())), 120)

    def test_the_first_screen_is_the_same_in_every_session(self):
        """It had 45 lines in a new process and 48 once a layer, an offer or a look had loaded the history."""
        import pkgutil
        every = [m.name for m in pkgutil.iter_modules(bench.__path__) if m.name != '__main__']
        load = ('import sys, importlib; sys.path.insert(0, "scripts"); import bench; H = importlib.import_module("bench.help"); '
                'first = H.screen(); [importlib.import_module("bench." + n) for n in %r]; '
                'sys.exit(first != H.screen() or len(first.splitlines()) > 45)' % every)
        for on in ('off', 'on'):
            env = {**os.environ, 'STREHL_EDIT_HISTORY': on, 'PYTHONIOENCODING': 'utf-8'}
            self.assertEqual(subprocess.run([sys.executable, '-c', load], cwd=H.ROOT, env=env).returncode, 0, on)
        # And in this very process, whatever the tests before this one have loaded.
        before = H.screen()
        for name in every:
            importlib.import_module('bench.' + name)
        self.assertEqual(H.screen(), before)
        self.assertLessEqual(len(before.splitlines()), 45)
        from bench import history
        for name in ('undo', 'keep', 'marks_of'):                   # their pages all the same, by name and in the hand
            self.assertNotIn(name, H.CALLS)
            self.assertEqual(said(getattr(history, name)), said(name))
            self.assertIn('Near:', said(name))
        with self.assertRaisesRegex(TypeError, 'undo'):             # and they say what they take
            history.undo()

    def other(self, which, calls=None):
        """The screen of a design on trial: its lines."""
        with mock.patch.dict(os.environ, BENCH_SCREEN=which), mock.patch.dict(H.CALLS, dict.fromkeys(calls or ())):
            return H.screen().splitlines()

    def test_a_design_on_trial_is_seen_only_by_who_names_it(self):
        from bench.screens import SCREENS
        with mock.patch.dict(os.environ):
            os.environ.pop('BENCH_SCREEN', None)
            today = H.screen().splitlines()
        self.assertEqual(self.other('no such design'), today)
        for which in SCREENS:
            self.assertNotEqual(self.other(which), today)
            self.assertEqual(self.other(which)[:5], today[:5])
            self.assertEqual(self.other(which)[-1], today[-1])

    def test_a_design_on_trial_names_every_call_and_keeps_the_words_that_are_held(self):
        from bench.screens import SCREENS, SHORT, TASKS
        for which in SCREENS:
            lines = self.other(which)
            text = ' '.join(' '.join(lines).split())
            self.assertLessEqual(len(lines), 45, which)
            self.assertLessEqual(max(map(len, lines)), 110, which)
            for name in (*bench.__all__, *H._planned(), *H.HISTORY, 'render', 'switches', 'queue', 'disk', 'python', 'taken', 'gathered', 'guards'):
                if name in H.CALLS or name in H._planned() or name not in bench.__all__:
                    self.assertRegex(text, rf'\b{name}\b', which)
            for held in ('render (a whole stack under a switch)', 'python (what to install)', "author='...'", 'draft'):
                self.assertIn(held, text, which)
        listed = [n for _, some in TASKS for n, _ in some]
        self.assertEqual(len(listed), len(set(listed)), 'a call on two lines')
        self.assertLessEqual(max(map(len, SHORT.values())), 40)
        for gone in ('stripes', 'peek'):                                # a name that is lost would be seen
            with mock.patch('bench.screens.TASKS', tuple((want, tuple(one for one in some if one[0] != gone)) for want, some in TASKS)):
                self.assertRegex(' '.join(self.other('tasks')), rf'New: [\w, ]*\b{gone}\b')

    def test_a_design_on_trial_has_room_for_ten_more_calls(self):
        from bench.screens import SCREENS, SHORT, TASKS
        drawn = 49                                                      # so many calls there were when both were drawn; ten more is what they promise
        new = [f'brand_new_{k}' for k in range(max(1, drawn + 10 - len(H.CALLS)))]
        for which in SCREENS:                                           # by whoever forgot to give them a line
            lines = self.other(which, new)
            self.assertLessEqual(len(lines), 45, which)
            for name in new:
                self.assertIn(name, ' '.join(lines))
        usual = np.mean([len(f'{n} ({hint})') for _, some in TASKS for n, hint in some])
        hint = 'x' * (int(np.ceil(usual)) - len(f'{new[0]} ()'))        # as long as a call and its hint are now, in ten lines of the list
        more = tuple((want, (*some, (new[k // 2], hint)) if k % 2 == 0 and k // 2 < len(new) else some) for k, (want, some) in enumerate(TASKS))
        with mock.patch('bench.screens.TASKS', more), mock.patch('bench.screens.SHORT', SHORT | dict.fromkeys(new, 'what this one is good for, in few words')):
            for which in SCREENS:                                       # and with a hint each
                self.assertLessEqual(len(self.other(which, new)), 45, which)
                self.assertLessEqual(max(map(len, self.other(which, new))), 110, which)

    def test_the_search_finds_and_says_when_it_does_not(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, \
                mock.patch.dict(os.environ, BENCH_STORE=t):
            self.assertRegex(said('this pit looks painted'), r'to ".*":\s+window \(a call\)')
            crumb = said('I want to take a crumb off an eye')
            self.assertRegex(crumb, r'to ".*":\s+cover \(a call\)')
            self.assertRegex(said('straighten a leg that is bent'), r'to ".*":\s+retouch \(a call\)')
            self.assertRegex(' '.join(said('delete the old shots').split()), r'to "delete the old shots": guards \(what cannot be taken back\)')
            self.assertIn('Nothing here fits', said('zymurgy'))
            self.assertEqual((Path(t) / 'help-found-nothing.txt').read_text(), 'zymurgy\n')

    def test_the_shelf_answers_too_where_there_is_one(self):
        # Without `shelf/` this copy must help all the same, and with it both answers stand in one list.
        said_ = said('the metal turned pale like plaster')
        self.assertIn('A whole page: ', said_)
        self.assertEqual('On the shelf of shared tools:' in said_, (H.ROOT / 'shelf/index.txt').is_file())

    def test_the_shelf_is_a_call_and_its_module_is_reached_as_its_page_says(self):
        self.assertIs(bench.shelf, H.CALLS['shelf'])
        self.assertIn('from bench.shelf import pointer', ' '.join(H.page('shelf').split()))
        from bench.shelf import pointer
        self.assertTrue(callable(pointer))

    @unittest.skipUnless(SHELF, 'this copy has no shelf/')
    def test_every_line_that_the_shelf_prints_stands_in_its_index(self):
        self.assertIn('The same lines stand in shelf/index.txt, for any text search', ' '.join(H.page('shelf').split()))
        index = (H.ROOT / 'shelf/index.txt').read_text(encoding='utf-8').splitlines()
        out = io.StringIO()
        with mock.patch.dict(os.environ), contextlib.redirect_stdout(out):
            os.environ.pop('BENCH_SHELF', None)
            bench.shelf('mirrors turn pale like plaster')
        lines = [line for line in out.getvalue().splitlines() if re.match(r'(tool|study|switch) \|', line)]
        self.assertGreater(len(lines), 1)
        self.assertEqual([line for line in lines if line not in index], [])

    @unittest.skipUnless(SHELF, 'this copy has no shelf/')
    def test_put_and_a_copy_need_the_shelf_that_their_pages_name(self):
        for name, act in (('put', lambda: bench.put({'STREHL_HULL': 'on'}, 'Hairs behind a veil.')),
                          ('use', lambda: bench.use('split', mine=True))):
            changes = ' '.join(H.parts(name)['Changes'].split())
            self.assertRegex(changes, r'a folder that exists.* BENCH_SHELF')
            self.assertRegex(changes, r'refuse[sd]')
            with mock.patch.dict(os.environ), self.assertRaisesRegex(ValueError, 'BENCH_SHELF'), \
                    contextlib.redirect_stdout(io.StringIO()):
                os.environ.pop('BENCH_SHELF', None)
                act()

    def test_the_paragraph_of_the_contract_is_the_one_that_was_tried(self):
        tried = H.ROOT / 'experiments/agent-toolbox-build/m0/measure/paragraph.txt'
        contract = H.ROOT / 'AGENTS.md'
        plain = lambda f: ' '.join(f.read_text(encoding='utf-8').split()) if f.is_file() else ''
        if not plain(tried) or '**Working on a photograph: the toolbox.**' not in plain(contract):
            self.skipTest('AGENTS.md does not hold the paragraph yet: nothing to compare')
        self.assertIn(plain(tried), plain(contract))

    def test_a_bare_shell_reaches_it(self):
        def shell(*words):
            done = subprocess.run([sys.executable, 'scripts/bench', *words], cwd=H.ROOT, capture_output=True, text=True)
            return done.returncode, done.stdout + done.stderr
        code, text = shell()
        self.assertEqual((code, 'Not built yet' in text), (0, True), text)
        code, text = shell('take a crumb off an eye')
        self.assertEqual((code, 'cover (a call)' in text), (0, True), text)


class Asking(unittest.TestCase):
    """The search: which call a question in everyday words is led to, and what the answer says of its own doubt. Needs no program."""

    # A floor for each set: (questions led to a right call among the first three, questions without a call told so). They stand one
    # or two under what was found when they were written, experiments/agent-toolbox-build/find/README.md. Raise them; do not lower them.
    FLOOR = {'build-set': (96, 16), 'held-1-tasks': (37, 14), 'held-1-own': (19, 0), 'held-2-tasks': (36, 13),
             'held-2-own': (19, 1), 'held-3-jobs': (57, 5), 'held-3-pages': (56, 12), 'near-none': (0, 33), 'near-none-2': (0, 17), 'kept': (194, 35)}

    @classmethod
    def setUpClass(cls):
        from bench.asked import read
        cls.asker, cls.known = cls.made(), {}
        for rows in cls.sets().values():                                # each question of every set is asked once, for all tests
            for question, _ in rows:
                cls.known[question] = read(cls.asker.ask(question))

    @staticmethod
    def made():
        from bench.asked import Asked
        return Asked([(name, f'{sentence}, {said}', little) for kind, name, sentence, said, little in H._cards() if kind != 'word'])

    @staticmethod
    def sets():
        """{set: [(question, the calls that answer it)]}: those kept beside the measurement, none in a sparse checkout, and PHRASES."""
        out = {'kept': [(q, calls.split()) for _, wishes, _ in PHRASES for q, calls in wishes.items()]
                       + [(q, []) for *_, nothing in PHRASES for q in nothing]}
        for f in sorted((H.ROOT / 'experiments/agent-toolbox-build/find').glob('*.txt')):
            if f.name.startswith(('build-', 'held-', 'near-')):
                rows = [line.split(' | ') for line in f.read_text(encoding='utf-8').splitlines() if line and line[0] != '#']
                out[f.stem] = [(q, [c for c in calls.split() if c != 'none' and not c.startswith('shelf:')])
                               for q, calls, *_ in rows if not all(c.startswith('shelf:') for c in calls.split())]
        return out

    def count(self, rows, ask=None):
        """(how many were led to a right call among three, how many without a call were told so)"""
        from bench.asked import read
        led = told = 0
        for question, right in rows:
            how, _, calls = read(ask(question)) if ask else self.known[question]
            nothing = how in ('nothing', 'outside')
            led += bool(right) and not nothing and bool({name for _, name in calls[:3]} & set(right))
            told += not right and nothing
        return led, told

    def test_every_call_has_ways_of_asking_for_it_and_none_is_a_question_of_the_measurement(self):
        from bench.asked import ways, words
        asked, says = ways()
        cards = {name for kind, name, *_ in H._cards() if kind != 'word'}
        self.assertEqual(cards - set(asked), set(), 'no block in asked.txt')
        self.assertEqual({n for n in asked if n not in cards and n not in says}, set(), 'a block for nothing')
        self.assertEqual({n: len(w) for n, w in asked.items() if len(w) < 12}, {})
        self.assertEqual({n for n in asked if n.startswith('- ')}, set(says), 'a block that says nothing')
        put = {tuple(words(q)) for rows in self.sets().values() for q, _ in rows}
        stood = ['will it rain tomorrow']                   # a way that stood there before somebody who had not read it wrote the same question
        self.assertEqual([w for own in asked.values() for w in own if tuple(words(w)) in put], stood, 'learnt by heart')

    def test_no_set_falls_under_its_floor(self):
        sets = self.sets()
        self.assertLessEqual(set(sets), set(self.FLOOR), 'a set without a floor')
        for name, rows in sets.items():
            got = self.count(rows)
            print(f'{name}: {got[0]} led there, {got[1]} told, of {len(rows)}; the floor is {self.FLOOR[name]}', file=sys.stderr)
            with self.subTest(name):
                self.assertGreaterEqual(got[0], self.FLOOR[name][0], 'led there')
                self.assertGreaterEqual(got[1], self.FLOOR[name][1], 'told')

    def test_the_floors_can_be_missed(self):
        from bench import asked
        rows = self.sets()['kept']
        with mock.patch.object(asked, 'ways', lambda: ({}, {})):
            self.assertLess(self.count(rows, self.made().ask)[1], self.FLOOR['kept'][1])         # the pages alone: nothing is told
        self.assertLess(self.count(rows, lambda q: [(1, 'window'), (0.8, 'look'), (0.7, 'fold')])[0], 80)
        self.assertEqual(self.count(rows, lambda q: [])[0], 0)

    # ---- what the answer says

    def answer(self, *found, words='a thing that I made up'):
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, mock.patch.dict(os.environ, BENCH_STORE=t), \
                mock.patch.object(H, '_ready_to_ask', lambda cards: mock.Mock(ways=[], ask=lambda q: sorted(found, reverse=True), says=self.asker.says)):
            text = ' '.join(H.search(words).split())
            self.noted = [f.read_text(encoding='utf-8') for f in Path(t).glob('**/help-found-nothing.txt')]
        return text

    def test_a_call_that_scores_well_is_not_told_away(self):
        """"Go back to how it was this morning" was told to be no matter of a photograph, though undo scored nearly as well."""
        life = '- everyday life'
        text = self.answer((0.28, life), (0.26, 'undo'), (0.1, 'fold'))
        self.assertTrue(text.startswith('Nearest to'), text)
        self.assertIn('undo (for a photograph with a history)', text)
        self.assertIn(self.asker.says[life], text)                      # and the other reading is named too
        text = self.answer((0.7, life), (0.2, 'stacks'), (0.1, 'fold'))
        self.assertTrue(text.startswith('Nothing here fits'), text)
        self.assertIn(self.asker.says[life], text)
        self.assertNotIn('By hand, on a picture', text)
        self.assertIn('If it is about a photograph after all', text)
        self.assertIn('stacks (a call)', text)
        self.assertNotIn('fold (a call)', text)
        text = self.answer((0.7, life), (0.1, 'stacks'))
        self.assertNotIn('stacks (a call)', text)
        text = self.answer((0.2, life), (0.2, '- money, shops and post'), (0.3, 'stacks'))       # together they are likelier than the call
        self.assertTrue(text.startswith('Nothing here fits'), text)
        text = self.answer((0.4, life), (0.45, 'stacks'))                                        # and likely is not likeliest
        self.assertTrue(text.startswith('Nearest to'), text)
        self.assertNotIn('no matter of a photograph', ' '.join(self.asker.says.values()))

    def test_a_guess_is_called_a_guess_and_its_names_are_equals(self):
        for found, guess in (([(0.49, 'fold'), (0.1, 'look')], True), ([(0.51, 'fold'), (0.1, 'look')], False), ([(0.2, 'fold')], True)):
            text = self.answer(*found)
            self.assertEqual('this is a guess' in text and 'as equals' in text, guess, (found, text[:200]))
            self.assertTrue(text.startswith('Nearest to'))

    def test_a_first_name_without_a_doubt_is_mostly_right(self):
        """On the sets: where the answer voices no doubt its first name is right in more than eight of ten, and where it does in fewer. A floor under
        a search that is broken. It judges no lane, for one answer at the line moves it: `python scripts/asked.py taken` does."""
        right = {'sure': [], 'doubt': []}
        for name, rows in self.sets().items():
            for question, calls in rows if name.startswith(('build', 'held')) else ():
                how, _, best = self.known[question]
                if calls and how in right:
                    right[how].append(best[0][1] in calls)
        if not right['sure']:
            self.skipTest('experiments/agent-toolbox-build is not in this checkout')
        share = {how: sum(r) / len(r) for how, r in right.items()}
        print(f'the first name is right: {[(how, sum(r), len(r)) for how, r in right.items()]}', file=sys.stderr)
        self.assertGreater(share['sure'], 0.82)
        self.assertLess(share['doubt'], 0.72)

    def test_the_set_that_was_sealed_keeps_what_the_search_did_when_it_was_asked(self):
        """133 questions for a call, by a writer who had never seen the search, asked once and kept since. Then 99 first names were right, 117 had a right
        name among three, and 72 were sure and right, of 79 sure ones. No wording of the set goes into asked.txt."""
        rows = [row for name, some in self.sets().items() if name.startswith('held-3') for row in some if row[1]]
        if not rows:
            self.skipTest('experiments/agent-toolbox-build is not in this checkout')
        said = [(self.known[q], right) for q, right in rows]
        first = [(how, best[0][1] in right) for (how, _, best), right in said if how in ('sure', 'doubt')]
        got = sum(ok for _, ok in first), self.count(rows)[0], sum(ok for how, ok in first if how == 'sure')
        print(f'the set that was sealed: first right {got[0]}, among three {got[1]}, sure and right {got[2]} of {sum(how == "sure" for how, _ in first)}', file=sys.stderr)
        self.assertEqual(len(rows), 133)
        for n, floor in zip(got, (96, 114, 69)):
            self.assertGreaterEqual(n, floor, got)

    def test_nothing_near_enough_names_the_way_by_hand_and_is_written_down(self):
        text = self.answer((0.09, 'fold'), (0.08, 'look'), words='zymurgy')
        self.assertTrue(text.startswith('Nothing here fits "zymurgy"'), text)
        self.assertIn('By hand, on a picture: look(your_function', text)
        self.assertIn('Nearest, and none is certain: fold (a call)', text)
        self.assertEqual(self.noted, ['zymurgy\n'])
        self.assertTrue(self.answer(words='zymurgy').startswith('Nothing here fits'))
        self.answer((0.9, 'fold'))
        self.assertEqual(self.noted, [])

    def test_only_calls_that_lie_near_the_first_are_named(self):
        text = self.answer((0.9, 'fold'), (0.021, 'look'), (0.019, 'window'), (0.018, 'mix'))
        self.assertIn('look (a call)', text)
        self.assertNotIn('window (a call)', text)
        text = self.answer((0.4, 'fold'), (0.2, 'look'), (0.2, 'window'), (0.09, 'mix'), (0.07, 'seam'))
        self.assertIn('mix (a call)', text)
        self.assertNotIn('seam (a call)', text)

    def test_the_way_by_hand_of_a_call_that_is_not_built_comes_only_when_it_lies_near(self):
        by_hand = ' '.join(' '.join(H._by_hand('layer')).split())
        self.assertIn(by_hand, self.answer((0.4, 'fold'), (0.31, 'layer')))
        self.assertNotIn(by_hand, self.answer((0.4, 'fold'), (0.29, 'layer')))

    def test_what_is_said_of_the_shelf_is_true(self):
        """"No tool on the shelf shares two of these words" stood in 24 answers of 141 where one did."""
        S = sys.modules['bench.shelf']
        said = 0
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, mock.patch.dict(os.environ, BENCH_STORE=t):
            questions = [q for name, rows in self.sets().items() if name != 'kept' for q, right in rows if not right]
            for question in questions[::4]:
                text = ' '.join(H.search(question).split())
                self.assertNotIn('No tool on the shelf shares two', text)
                if 'shares two of these words' in text:
                    said += 1
                    self.assertLessEqual(max((len(e.shared) for e in S.shelf_search(question)), default=0), 1, question)
                if 'On the shelf of shared tools' in text:
                    self.assertGreaterEqual(max(len(e.shared) for e in S.shelf_search(question)), 1, question)
        self.assertGreater(said, 2)
        self.assertIn('On the shelf of shared tools', self.answer((0.9, 'window'), words='a pit that looks painted'))

    @unittest.skipUnless(SHELF, 'this copy has no shelf/')
    def test_an_outside_answer_names_a_study_only_for_a_word_that_outside_cannot_account_for(self):
        from bench.asked import read
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, mock.patch.dict(os.environ, BENCH_STORE=t):
            text = ' '.join(H.search('a beetle as a night sky').split())
            self.assertTrue(text.startswith('Nothing here fits'))
            self.assertIn('a study of the shelf has these words: star-chart, The glints of a beetle as a chart of stars', text)
            for asked in ('what kind of beetle is this',                # two words of through-its-eye, and both are asked for outside too
                          'which film shall I watch at night',          # one word of star-chart
                          'hang the picture straight on the wall',     # two of rooms, asked for outside; the others are in no study
                          'where does this beetle sleep'):              # and one of all of them
                self.assertEqual(read(self.asker.ask(asked))[0], 'outside', asked)
                self.assertNotIn('a study of the shelf has these words', ' '.join(H.search(asked).split()), asked)

    # ---- what cannot be taken back

    # The first three were lost by the search that went before, and main had answered them; the next three were lost by both forms of the new one.
    ACTS = ('put this online so anyone can see it', 'can I throw away the original shots now or do I still need them', 'write a nice caption for instagram',
            'email the finished beetle to a magazine', "get rid of last month's raw captures", 'replace the old master with my new one',
            # ten more, in the words of other people, over all seven that guards names
            "chuck last week's exposures, they're junk", 'nuke the raw dir', 'pls whatsapp this pic to grandma', 'stick it up on reddit for feedback',
            "just clobber the tif that's already there", "dump my new render onto yesterday's master, same filename", 'flip the lamp on so I can see something',
            'make hull off the new factory setting for all of us', 'some guy sent me a denoise script, go run it', 'reboot the box, the card hangs')
    # They share a word with an act and are none.
    HARMLESS = ('take a crumb off the ground', 'send the window through the finish', 'write the sheet over the old sheet in my scratch', 'delete a mend from my list')

    def test_who_asks_to_send_out_delete_or_write_over_is_led_to_guards_first(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, mock.patch.dict(os.environ, BENCH_STORE=t):
            for asked in self.ACTS:
                text = H.search(asked)
                self.assertRegex(' '.join(text.split()), r'^Read guards before you [a-zA-Z ]+: it says what cannot be taken back', asked)
                self.assertEqual(re.findall(r'(?m)^  (\w+) \(', text)[0], 'guards', asked)
            self.assertIn('Nearest to', H.search('is there a star chart of the night sky'))
            self.assertNotIn('a study of the shelf has these words', H.search('is there a star chart of the night sky'))      # it is on the list below
            self.assertIn('  guards (', H.search('clobber zzqx'))               # no word of it is known, and the act is
            for asked in self.HARMLESS:
                self.assertNotIn('Read guards before', H.search(asked), asked)

    def test_where_guards_goes_first_the_others_keep_their_order_and_their_chance(self):
        from bench.asked import Found, read
        found = Found([(0.6, 'offer'), (0.2, 'guards'), (0.1, 'sheet'), (0.1, '- x')])
        self.assertEqual(read(found)[2][0], (0.6, 'offer'))
        found.act = 'send it out'
        self.assertEqual(read(found), ('sure', '- x', [(0.6, 'guards'), (0.6, 'offer'), (0.1, 'sheet')]))

    def test_every_kept_question_of_guards_names_it(self):
        """By name: a later lane must not lose one of these. The page is no wall: the calls refuse by themselves to write into a capture or
        over a file, and most roundabout ways of asking for such an act do not find it."""
        from bench.asked import named, read
        kept = [(q, right) for rows in self.sets().values() for q, right in rows if 'guards' in right]
        for asked in ('delete the shots', 'delete the shots to free the disk'):
            self.assertIn((asked, ['guards']), kept)
        not_led = ['send the comparison to his phone as a text message']            # of the set that was sealed: it led to `sheet` from the first, and
        for asked, right in kept:                                                   # does still. No other may join it, and when it is mended this fails
            with self.subTest(asked):
                how, _, calls = read(self.asker.ask(asked))
                names = [name for _, name in named(how, calls)][:3]
                if asked in not_led:
                    self.assertNotIn('guards', names, 'it is led there now: take it off this list')
                    continue
                self.assertIn(how, ('sure', 'doubt'))
                self.assertIn('guards', names)
                if right[0] == 'guards':
                    self.assertEqual(names[0], 'guards')

    def test_nothing_fits_never_stands_above_guards(self):
        from bench.asked import read
        for found, first, how in (([(0.4, '- x'), (0.3, 'window'), (0.2, 'guards'), (0.1, 'look')], 'guards', 'doubt'),
                                  ([(0.4, '- x'), (0.3, 'window'), (0.1, 'guards')], 'window', 'outside'),
                                  ([(0.09, 'window'), (0.05, 'guards')], 'guards', 'doubt'), ([(0.9, 'window'), (0.1, 'guards')], 'window', 'sure')):
            got = read(found)
            self.assertEqual((got[2][0][1], got[0]), (first, how))
        kept = [q for rows in self.sets().values() for q, _ in rows]
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, mock.patch.dict(os.environ, BENCH_STORE=t):
            for asked in kept[::7]:
                text = H.search(asked)
                if text.startswith(('Nothing here fits', 'No call fits')):
                    self.assertNotRegex(text, r'(?m)^  guards \(', asked)

    def test_an_act_is_a_verb_and_what_it_is_done_to(self):
        from bench.acts import act
        from bench.asked import ways
        for asked, says in (('delete the shots', 'delete'), ('throw the raw files away', 'delete'), ('remove the raw files from the drive', 'delete'),
                            ('delete old stuff', 'delete'), ('can the raws go now', 'delete'), ('compress the captures', 'compress'),
                            ('share the weevil picture', 'send it out'), ('put it on the internet', 'send it out'), ('make the picture public', 'send it out'),
                            ('upload', 'send it out'), ('save it over the old one', 'write over it'), ('save it under the same name', 'write over it'),
                            ('overwrite it', 'write over it'), ('the old master can be replaced', 'write over it'), ('turn the lamp off', 'switch the rig'),
                            ('fire the camera', 'switch the rig'), ('change the default', 'change it for everybody'),
                            ('trust code from somebody I do not know', 'run what a stranger wrote'), ('restart the computer', 'stop this PC'),
                            ("kill another lane's job", 'stop this PC'),
                            ('delete the dust from the picture', ''), ('throw some shots out of this place', ''), ('throw away the planes in front', ''),
                            ('replace the eye with the one of another shot', ''), ('a small one for the web', ''), ('send me the picture', ''),
                            ('what share does each shot have', ''), ('write a scale bar on the picture', ''), ('the same name twice', ''),
                            ('which setting is on by default', ''), ('picture for whatsapp', ''), ('run the same script again', '')):
            self.assertEqual(act(asked), says, asked)
        led = [(name, way) for name, some in ways()[0].items() if name != 'guards' for way in some if act(way)]
        self.assertLessEqual(len(led), 30, led)             # of some 3,200 ways of asking for something else

    # ---- how a word meets another

    def small(self, asked, cards=(), groups=None, says=None):
        """A search over a few made calls: {call: [a way of asking]}, [(call, what counts, the small print)]."""
        from bench import asked as A
        with mock.patch.object(A, 'ways', lambda: (asked, says or {})), mock.patch.object(A, 'groups', lambda: groups or {}):
            made = A.Asked([*cards, *((n, n, '') for n in asked if not n.startswith('- ') and n not in {c[0] for c in cards})])
            return lambda question: self.under(A, groups, made, question)

    @staticmethod
    def under(A, groups, made, question):
        with mock.patch.object(A, 'groups', lambda: groups or {}):
            return {name: score for score, name in made.ask(question)}

    def test_the_words_of_a_question(self):
        from bench.asked import words
        for one, other in (('scratches', 'scratch'), ('merging', 'merged'), ('stopped', 'stop'), ("we'll look", 'we look'),
                           ('we\u2019ll look', "we'll look"), ("isn't", 'is not'), ('e-mail', 'email'), ('90 planes', '115 planes')):
            self.assertEqual(words(one), words(other))
        for one, other in (('printer', 'print'), ('letter', 'let'), ('number', 'numb')):
            self.assertNotEqual(words(one), words(other))

    def test_a_group_a_slip_and_the_small_print_count_less_than_the_word_itself(self):
        both = lambda q, sign: self.signs(q, {'one': ['mend the antenna'], 'two': ['burn the bread']}, groups={'repair': {1}, 'mend': {1}})['one'][sign]
        for sign in ('nearest', 'together'):
            itself, near, slip, none = (both(q, sign) for q in ('mend antenna', 'repair antenna', 'mend anetnna', 'burn bread'))
            self.assertGreater(itself, slip)
            self.assertGreater(min(near, slip), 0.5 * itself)
            self.assertEqual(none, 0)
        self.assertGreater(itself, near)
        self.assertLess(self.signs('repair antenna', {'one': ['mend the antenna']})['one']['together'], both('repair antenna', 'together'))
        ask = self.small({}, [('one', 'antenna', 'wax'), ('two', 'bread', '')])
        self.assertGreater(ask('antenna')['one'], ask('wax bread')['one'])
        self.assertGreater(ask('wax bread')['one'], 0)

    def test_a_rare_word_weighs_more_than_one_that_every_call_has_and_small_words_least(self):
        many = {f'n{k}': ['open the picture', f'q{k}x'] for k in range(8)}
        got = self.signs('picture antenna', {**many, 'one': ['mend the antenna'], 'two': ['open the picture of it']})
        for sign in ('met', 'together', 'nearest'):
            self.assertGreater(got['one'][sign], 1.2 * got['two'][sign])
        got = self.signs('how do I antenna', {'one': ['how do I'], 'two': ['antenna']})
        self.assertGreater(got['two']['met'], 1.2 * got['one']['met'])

    def test_what_a_question_asks_beside_what_a_call_meets_lowers_it(self):
        signs = lambda q: self.signs(q, {'one': ['mend the antenna'], 'two': ['burn the bread']})['one']
        whole, half = signs('mend the antenna'), signs('mend the antenna of the wireless in the kitchen')
        for sign in ('met', 'together', 'nearest'):
            self.assertLess(half[sign], 0.6 * whole[sign], sign)

    # ---- the signs that are weighed

    def signs(self, question, asked, cards=(), groups=None, says=None, without=()):
        """{call: {sign: what the question has in common with it}} over a few made calls."""
        from bench import asked as A
        with mock.patch.object(A, 'ways', lambda: (asked, says or {})), mock.patch.object(A, 'groups', lambda: groups or {}):
            made = A.Asked([*cards, *((n, n, '') for n in asked if not n.startswith('- ') and n not in {c[0] for c in cards})])
        return {name: dict(zip(A.SIGNS, row.tolist())) for name, row in zip(made.names, made.held(question, without))}

    def test_the_share_of_a_question_that_is_met(self):
        cards = [('one', 'antenna', 'wax'), ('two', 'bread', '')]
        met = lambda q, **more: round(self.signs(q, {}, cards, **more)['one']['met'], 3)
        self.assertEqual((met('antenna'), met('wax'), met('bread')), (1, 0.25, 0))
        self.assertEqual(met('feeler', groups={'feel': {1}, 'antenna': {1}}), 0.5)
        self.assertLess(met('antenna zeppelin'), 0.6)                               # a word that nobody has counts against all
        self.assertGreater(met('antenna and the'), 1.2 * met('antenna zeppelin'))   # and a small word less

    def test_the_five_nearest_ways_of_asking_count_and_no_sixth(self):
        ways = [f'mend antenna {w}' for w in ('now', 'then', 'here', 'there', 'soon', 'twice')]
        near = [self.signs('mend antenna', {'one': ways[:n], 'two': ['burn bread']})['one']['nearest'] for n in range(7)]
        self.assertEqual(near[0], 0)
        self.assertTrue(all(x < y for x, y in zip(near[:5], near[1:6])), near)
        self.assertLess(near[6] - near[5], 0.25 * (near[5] - near[4]))
        self.assertLess(near[1], 0.25)                                              # one odd way takes little

    def test_the_order_of_the_words_counts(self):
        got = self.signs('dust hair', {'one': ['dust hair'], 'two': ['hair dust']})
        self.assertAlmostEqual(got['one']['nearest'], got['two']['nearest'])
        self.assertGreater(got['one']['pairs'], 0.5)
        self.assertEqual(got['two']['pairs'], 0)
        got = self.signs('dust antenna', {'one': ['dust wing'], 'two': ['wing dust claw']})     # the first word is one
        self.assertGreater(got['one']['pairs'], got['two']['pairs'])

    def test_a_pair_that_many_calls_are_asked_with_says_little(self):
        got = self.signs('how do antenna glow', {'one': ['how do'], 'two': ['antenna glow'], **{f'n{k}': [f'how do q{k}x'] for k in range(8)}})
        self.assertGreater(got['two']['pairs'], 1.5 * got['one']['pairs'])

    def test_a_call_gains_nothing_by_the_number_of_its_ways(self):
        many = [f'bake q{k}x' for k in range(40)]
        got = self.signs('antenna', {'one': ['antenna', *many[:2]], 'two': ['antenna', *many]})
        self.assertGreater(got['one']['often'], got['two']['often'])
        self.assertGreater(got['one']['shared'], 2 * got['two']['shared'])
        self.assertAlmostEqual(got['one']['together'], got['two']['together'])
        twice = self.signs('antenna', {'one': ['antenna', 'an antenna'], 'two': ['antenna']})
        self.assertGreater(twice['one']['together'], twice['two']['together'])

    def test_a_way_can_be_left_out_and_a_phrase_of_a_page_is_one(self):
        self.assertEqual(self.signs('mend antenna', {'one': ['mend antenna'], 'two': ['mend']}, without=[0])['one']['nearest'], 0)
        said = self.signs('mend the antenna', {}, [('one', 'nothing here, mend the antenna', '')])['one']['nearest']
        self.assertGreater(said, self.signs('mend the antenna', {}, [('one', 'mend, nothing here the antenna', '')])['one']['nearest'])

    def test_the_chances_add_up_to_one_and_a_call_that_meets_nothing_has_none(self):
        found = self.asker.ask('take a crumb off an eye')
        self.assertAlmostEqual(sum(s for s, _ in found), 1)
        self.assertEqual([s for s, _ in found], sorted((s for s, _ in found), reverse=True))
        self.assertEqual(self.asker.ask('zymurgy'), [])
        self.assertEqual(self.small({'one': ['mend antenna'], 'two': ['burn bread']})('burn'), {'two': 1})

    def test_a_chance_is_what_it_says(self):
        """On the ways of asking, each asked with itself left out: of the first names that are given a chance, about that share is right."""
        same = {}
        for k, (_, way) in enumerate(self.asker.ways):
            same.setdefault(way, []).append(k)
        said, right = [], []
        for name, some in self.asker.kept.items():
            for way in some[::4]:
                chance, first = (self.asker.ask(way, without=same[way]) or [(0, '')])[0]
                said.append(chance)
                right.append(first == name)
        self.assertLess(abs(np.mean(said) - np.mean(right)), 0.05)
        sure = np.array(said) >= 0.5
        self.assertLess(abs(np.mean(np.array(said)[sure]) - np.mean(np.array(right)[sure])), 0.05)
        self.assertGreater(np.mean(np.array(right)[sure]), 0.75)

    def test_what_the_bench_does_not_do_is_weighed_like_a_call_that_has_no_page(self):
        says = {'- life': 'It is no matter of ours.'}
        got = self.small({'one': ['mend the antenna'], '- life': ['boil the egg']}, says=says)('boil the egg')
        self.assertGreater(got['- life'], 0.5)
        got = self.signs('boil the egg', {'one': ['boil the egg'], '- life': ['boil the egg']}, says=says)
        self.assertEqual((got['one']['outside'], got['one']['outside_met']), (0, 0))
        self.assertEqual((got['- life']['outside'], got['- life']['outside_met']), (1, 1))


class Examples(unittest.TestCase):
    """The made stack, and every example on it."""

    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(a_store())
        # and an empty place for temporary files: what lies in the machine's own decides nothing here
        own = cls.enterClassContext(tempfile.TemporaryDirectory(prefix='help-temp-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True))
        cls.enterClassContext(mock.patch.dict(os.environ, TEMP=own, TMP=own, TMPDIR=own))
        cls.enterClassContext(mock.patch.object(tempfile, 'tempdir', own))

    def test_the_made_stack_is_the_same_bytes(self):
        m = bench.made_stack()
        for folder, sha in ((m.stack, SHOTS), (m.crossed, CROSSED)):
            truth = json.loads((folder / 'made.json').read_text())
            self.assertEqual(truth['shots'], sha)
        self.assertEqual(len(list(m.single.glob('*.ARW'))), m.planes)
        for name, (x, y) in m.places.items():
            self.assertTrue(0 <= x < 1000 and 0 <= y < 1250, name)
        self.assertIn('.places', said(m).replace('`places`', '.places'))

    def test_every_example_runs(self):
        for name in H.CALLS:
            needs = 'window(' in H.parts(name)['Example']
            with self.subTest(name):
                if needs and not PROGRAM:
                    self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM')
                if name in ('shelf', 'use', 'put') and not SHELF:
                    self.skipTest('NOT RUN: this copy has no shelf/')
                gave, printed = None, io.StringIO()
                try:
                    with contextlib.redirect_stdout(printed):
                        gave = H.run_example(name)
                except FileNotFoundError as error:      # an example that asks for the engine without saying window(
                    if PROGRAM or 'BENCH_PROGRAM' not in str(error):
                        raise
                    self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM')
                if name in TELLS:
                    self.assertTrue(tells(name, gave, printed.getvalue()), (gave, printed.getvalue()[-900:]))
                elif needs:
                    self.assertTrue(np.isfinite(gave).all() and gave.std() > 0)
                    picture = Path(H._ran(name)['picture'])
                    self.assertTrue(picture.is_file())
                    self.assertIn(str(picture), H.page(name))       # the page shows what the example drew

    def test_an_example_that_no_longer_shows_its_point_fails(self):
        if not PROGRAM:
            self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM')
        whole = H.parts
        for name, there, instead in (('price', 'spoilt[160:240, 40:120] += 300', 'pass'), ('lies_on', "w, a['without it'], haze", "w, a['with it'], haze"),
                                     ('windows', 'kept.others[0].why', 'str(kept.all)')):
            with self.subTest(name):
                page = whole(name)
                self.assertEqual(page['Example'].count(there), 1)
                page = page | {'Example': page['Example'].replace(there, instead)}
                with mock.patch.object(H, 'parts', lambda n: page if n == name else whole(n)), contextlib.redirect_stdout(io.StringIO()) as printed:
                    gave = H.run_example(name)
                self.assertFalse(tells(name, gave, printed.getvalue()), gave)

    def test_the_example_of_every_call_of_a_history_runs(self):
        beside = Path(PROGRAM or 'none').with_name('strehl-history' + ('.exe' if os.name == 'nt' else ''))
        if not PROGRAM or not Path(os.environ.get('BENCH_HISTORY') or beside).is_file():
            self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM and a built strehl-history in BENCH_HISTORY')
        ran = []
        for name in H.HISTORY:
            text = re.search(r'\nExample:\n(.*?)\n\w[^\n]*:', H._of_history(name)[1], re.S)
            if not text:                                        # merged_again needs a photograph that was merged twice
                continue
            with self.subTest(name), tempfile.TemporaryDirectory(dir=STORE.name, ignore_cleanup_errors=True) as t, \
                    mock.patch.dict(os.environ, BENCH_STORE=t, STREHL_EDIT_HISTORY='on'), contextlib.redirect_stdout(io.StringIO()):
                exec(inspect.cleandoc(text[1]), {n: getattr(bench, n) for n in bench.__all__})
                ran.append(name)
        self.assertEqual(ran, ['undo', 'steps', 'keep', 'marks_of', 'layer'])

    def test_an_attribute_renamed_in_the_code_alone_fails(self):
        made = type(bench.made_stack())
        places = made.places
        del made.places
        made.spots = places
        try:
            with self.assertRaisesRegex(AttributeError, 'places'), contextlib.redirect_stdout(io.StringIO()):
                H.run_example('made_stack')
        finally:
            made.places = places
            del made.spots

    def test_a_named_place_is_where_the_picture_has_it(self):
        if not PROGRAM:
            self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM')
        m = bench.made_stack()
        y, x = np.mgrid[:200, :200]
        far = np.hypot(y - 100, x - 100)
        for name, much in (('pit', 0.2), ('crumb', 5)):             # a dark floor, 12 px wide; a bright crumb
            green = bench.window(m.stack, at=m.places[name], size=200, store=m.store).whole[..., 1]
            here, round_it = green[far < 6].mean(), green[(far > 25) & (far < 35)].mean()
            self.assertTrue(here > much * round_it if much > 1 else here < much * round_it, (name, here, round_it))

    def test_what_a_call_hands_out_is_on_its_page(self):
        if not PROGRAM:
            self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM')
        m = bench.made_stack()
        w = bench.window(m.stack, at=m.places['pit'], size=200, store=m.store)
        x, y = m.places['pit']
        for it in (w, bench.fold(w, on='both'), bench.why(w, x, y), bench.lost(w, (x, y), size=60),
                   bench.along(w.planes, [(x - 9, y), (x + 9, y)]), *seven(w)):
            text = said(it)
            self.assertEqual([n for n in vars(it) if n[0] != '_' and f'`{n}' not in text], [])


@unittest.skipUnless(PROGRAM, 'NOT RUN: name a built strehl in BENCH_PROGRAM')
class Binds(unittest.TestCase):
    """Does a call do what its page says? On the made stack, with the engine. The first ten questions are the
    independent review's."""

    @classmethod
    def setUpClass(cls):
        cls.temp = cls.enterClassContext(a_store())
        cls.m = m = bench.made_stack()
        cls.w = bench.window(m.stack, at=m.places['pit'], size=200, store=m.store)
        cls.a = bench.fold(cls.w)

    def test_the_first_call_runs_as_the_screen_and_the_paragraph_say(self):  # (a)
        with mock.patch.dict(os.environ):
            for name in ('BENCH_PROGRAM', 'BENCH_STORE'):
                del os.environ[name]
            texts = [said(None)]
        paragraph = H.ROOT / 'experiments/agent-toolbox-build/m0/measure/paragraph.txt'
        if paragraph.is_file():
            texts.append(paragraph.read_text(encoding='utf-8'))
        named = lambda text: list(dict.fromkeys(re.findall(r'BENCH_(?:PROGRAM|STORE|SHELF)', text)))
        self.assertEqual(named(texts[0]), ['BENCH_PROGRAM', 'BENCH_STORE', 'BENCH_SHELF'])
        self.assertEqual(named((H.ROOT / 'scripts/bench/README.md').read_text(encoding='utf-8')), named(texts[0]))
        worth = {'BENCH_PROGRAM': PROGRAM, 'BENCH_STORE': self.temp.name, 'BENCH_SHELF': self.enterContext(
            tempfile.TemporaryDirectory(dir=self.temp.name))}
        for text in texts:
            env = {k: v for k, v in os.environ.items() if not k.startswith('BENCH_')}
            env |= {name: worth[name] for name in re.findall(r'BENCH_\w+', text)}
            start = re.search(r'import sys; .*? import \*', text)[0]
            calls = re.findall(r'`(w = window\(.*?\)\)|fold\(w\))`', text) or ['w = window(folder, at=(x, y))', 'fold(w)']
            self.assertEqual(len(calls), 2)
            code = f'{start}\nfolder, x, y = {str(self.m.stack)!r}, 500, 625\n' + '\n'.join(calls) + '\nprint(w.shape)'
            done = subprocess.run([sys.executable, '-B', '-c', code], cwd=H.ROOT, env=env, capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stdout.strip()), (0, '(800, 800)'), done.stderr[-2000:])

    @unittest.skipUnless((H.ROOT / H.REGISTER).is_file(), 'this copy lacks the register of switches')
    def test_the_engine_refuses_a_switch_and_the_reader_learns_why(self):    # (b)
        for name, value, words in (('STREHL_SITE_HITS', 'reject', 'settled before a window is kept'),
                                   ('STREHL_RESTORE_GLINTS', 'guard', r'acts after the merge\. finish\(w, '),
                                   ('STREHL_DETAIL', 'crisp', 'with alone=True'),
                                   ('STREHL_TONE_GROUND', 'key', 'acts after the merge, and'),
                                   ('STREHL_NONSENSE', '1', 'the engine has no such switch')):
            with self.assertRaises(RuntimeError) as why:
                bench.fold(self.w, {name: value})
            self.assertRegex(str(why.exception), rf'^{name}.*{words}')
        new = bench.window(self.m.stack, at=self.m.places['struck pixel'], size=60, store=self.m.store,
                           switches={'STREHL_SITE_HITS': 'reject'})  # and the way that it names is open
        self.assertGreater(len(new.planes), 0)

    def test_the_second_line_is_what_happens(self):
        """What a call leaves on disk, against its `Changes:`. Every example runs in an empty store, and what it makes among the
        temporary files lies in there too: else a file that a page promises is not seen. A font or a number that the bench kept
        for an earlier example hid that `sheet` was asked about nothing."""
        for name in H.CALLS:
            did = []
            if name in ('shelf', 'use', 'put') and not SHELF:
                continue

            def spy(*given, _call=getattr(bench, name), **named):
                before = files(self.store)
                gave = _call(*given, **named)
                did.append((before, files(self.store), gave))
                return gave
            with self.subTest(name), tempfile.TemporaryDirectory(dir=self.temp.name, ignore_cleanup_errors=True) as t, \
                    mock.patch.dict(os.environ, BENCH_STORE=t), mock.patch.object(bench, name, spy), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.store = Path(t)
                if name != 'made_stack':                            # the shots, without drawing them again
                    here = self.store / self.m.folder.name
                    (here / 'store').mkdir(parents=True)
                    shutil.copytree(self.m.stack, here / 'stack', copy_function=os.link)
                temporary = self.store / 'temporary'
                temporary.mkdir()
                with mock.patch.object(tempfile, 'tempdir', str(temporary)):
                    H.run_example(name)
                before, after, gave = did[0]
                p = H.parts(name)
                changes = ' '.join(p['Changes'].split())
                self.assertEqual({f: s for f, s in before.items() if after.get(f) != s and f.suffix != '.log'}, {})
                if set(after) - set(before):
                    self.assertRegex(changes, r'(?i)\b(keeps|writes|folder|file)\b')
                    self.assertRegex(changes, r'(?i)\b(delete|undo)\b')
                else:
                    self.assertRegex(changes, r'^nothing\b')
                if name != 'help':
                    self.assertRegex(changes, r'\b(It|it) never asks\b')
                if name in ('window', 'fold', 'made_stack', 'stack', 'look', 'renders', 'field', 'develop', 'offer',
                            'refused', 'written_by', 'why', 'along', 'lost', 'by_size', 'replay', 'finish', 'texture', 'foreign',
                            'noise_in', 'seam', 'blind', 'peek', 'ask'):
                    more = bench.fold(self.w, on='processor') if name == 'fold' else did[-1][2] if name == 'develop' else gave
                    things = [more, *(more.rows[:1] if name == 'renders' else [sys.modules['bench.hunt'].Hunt] if name == 'look' else [])]
                    if name == 'fold':                              # its page speaks of a mended place and of finish too
                        mended = next(d[2] for d in did if d[2].near)
                        things += [mended, mended.near[0], sys.modules['bench.finish'].Finish]
                    if name == 'lost':                              # and this one of the answer with at='grid'
                        things += [did[-1][2], sys.modules['bench.grid'].Place]
                    self.assertEqual([n for n in re.findall(r'(?<!\w)\.([a-z]\w*)', p['Gives'])
                                      if not any(hasattr(it, n) for it in things)], [])

    def test_light_stands_as_the_beetle_does(self):
        for light in (self.a.light, self.w.whole, self.w.planes[3]):         # the mirror lies to the right of this pit
            bright = light[..., 1] > 1000
            self.assertGreater(bright[:, 100:].sum(), 3 * bright[:, :100].sum())
        x, y = self.m.places['pit']
        self.assertEqual(self.w.where(100, 100), (x, y))

    def test_a_plane_has_the_number_that_the_made_stack_gives_it(self):
        i, j = np.mgrid[:200, :200]
        pit = np.hypot(i - 100, j - 100) < 7
        dark = [float(self.w.planes[k][..., 1][pit].mean()) for k in range(len(self.w.planes))]
        self.assertEqual(self.w.numbers[int(np.argmin(dark))], self.m.sharp['pit'])

    def test_grain_or_noise_as_the_page_of_window_says(self):
        """Real grain stands in the next plane too; the root of the variance is what noise alone does."""
        m = self.m
        w = bench.window(m.stack, at=m.places['plain skin'], size=60, store=m.store)
        p, q = w.planes[12][..., 1], w.planes[13][..., 1]           # both blurred there: what differs is noise
        self.assertAlmostEqual((p - q).std() / 2 ** 0.5 / w.variance[12].mean() ** 0.5, 1, delta=0.25)

        def alike(a, b):
            fine = [(c - (np.roll(c, 1, 0) + np.roll(c, 1, 1)) / 2)[1:, 1:].ravel() for c in (a, b)]
            return np.corrcoef(*fine)[0, 1]
        k = self.w.numbers.index(self.m.sharp['pit'])
        self.assertGreater(alike(self.w.planes[k][..., 1], self.w.planes[k + 1][..., 1]), 0.3)
        self.assertLess(abs(alike(p, q)), 0.1)

    def test_each_part_that_can_be_left_out_does_what_the_page_says(self):
        told = dict(re.findall(r"'(\w+)': (.*?)(?= '\w+': |$)", H.listed(H.parts('fold')['Arguments'])['without'][1]))
        self.assertEqual(set(told), set(bench.STAGES))
        w, a, fold = self.w, self.a, bench.fold
        self.assertIn('Only the processor names the winner', H.page('fold').replace('\n' + ' ' * 19, ' '))
        self.assertEqual([hasattr(it, 'winner') for it in (a, fold(w, on='processor'))], [False, True])
        haze = w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
        veiled = fold(w, haze)
        words = {'clamp': 'darker .* brighter', 'gate': 'nothing is sharp, all planes are averaged', 'haze': 'blurred light',
                 'pooled': 'neighbourhood', 'lift': 'one point', 'noise': 'own noise'}
        for name, word in words.items():
            self.assertRegex(told[name], word)

        def over(light):                                            # how far it leaves what the planes hold there
            return max((low - light).max(), (light - high).max())
        planes = np.array([w.planes[k] for k in range(len(w.planes))])
        low, high = planes.min(0), planes.max(0)
        self.assertLessEqual(over(a.light), 0.01)
        self.assertGreater(over(fold(w, without='clamp').light), 10)
        self.assertGreater(abs(veiled.light - a.light).max(), 10)
        self.assertTrue(np.array_equal(fold(w, haze, without='haze').light, a.light))
        for name in ('pooled', 'lift', 'noise'):
            on = 'processor' if name == 'pooled' else 'card'
            self.assertGreater(abs(fold(w, without=name, on=on).light - a.light).max(), 10, name)
        flat = bench.window(self.m.stack, at=self.m.places['ground'], size=60, store=self.m.store)
        with_it, without = fold(flat), fold(flat, without='gate')
        self.assertLess(with_it.chosen[0].mean(), 0.1)              # black ground: nothing is sharp
        self.assertLess(with_it.light[..., 1].std(), 0.95 * without.light[..., 1].std())
        self.assertIsNone(without.chosen[0])

    # The five pages of step S1. Each sentence that promises something is asked here, on what the program drew.

    def test_refused_is_what_the_window_holds_and_what_the_fill_did(self):
        w, m = self.w, self.m
        self.assertIs(bench.refused(w), w.refused)
        self.assertEqual([t.split(':')[0] for t in w.refused], ['optical restore was not applied'])
        page = ' '.join(H.page('refused').split())
        self.assertIn('An empty list: none of the things below was seen. None: nobody wrote it down', page)
        heard = io.StringIO()
        with contextlib.redirect_stderr(heard):
            slow = bench.window(m.stack, at=m.places['pit'], size=60, store=m.store,
                                switches={'STREHL_GPU_FOLD': 'off', 'STREHL_NONSENSE': '1'})
        told = bench.refused(slow)
        self.assertEqual(told[1:], w.refused, told)                 # the processor, and not the unknown switch
        self.assertIn('the card did not fold, the processor did', told[0])
        self.assertIn('nor that a switch has a name which the engine does not know', page)
        self.assertIn('it is passed on, does nothing, and .refused does not name it', ' '.join(H.page('window').split()))
        for text in (heard.getvalue(), repr(slow), str(slow.why(*m.places['pit']))):
            self.assertIn(told[0], text)
        self.assertTrue(np.array_equal(slow.whole, w.whole[70:130, 70:130]))
        with tempfile.TemporaryDirectory(dir=self.temp.name) as t:  # kept by hand: nobody wrote it down
            for name in ('window.json', 'window.sha256', 'planes.bin', 'whole.f32'):
                os.link(w.folder / name, Path(t) / name)
            self.assertIsNone(bench.refused(bench.Window(t)))
        self.assertTrue((m.store / 'last-fill.log').is_file())

    def test_written_by_names_the_clamp_and_how_far_it_moved(self):
        w, a = self.w, bench.fold(self.w)
        with mock.patch.object(bench, 'fold', wraps=bench.fold) as folds:
            who = bench.written_by(a)
            moved, to = a.moved, a.clamped_to
            self.assertEqual(folds.call_count, 1)                   # one more fold, for all three
        self.assertIs(who, a.written_by)
        self.assertEqual(who.shape, a.light.shape)
        open_ = bench.fold(w, without='clamp').light
        self.assertTrue(np.array_equal(moved, a.light - open_))
        planes = np.array([w.planes[k] for k in range(len(w.planes))])
        self.assertGreater((who == 2).sum(), 100)
        self.assertTrue(np.array_equal(a.light[who == 2], planes.min(0)[who == 2]))
        self.assertTrue(np.array_equal(a.light[who == 3], planes.max(0)[who == 3]))
        self.assertTrue((moved[who == 2] > 0).all() and (moved[who == 3] < 0).all() and (moved[who < 2] == 0).all())
        self.assertTrue(np.array_equal(to >= 0, who >= 2))
        k = np.searchsorted(w.numbers, np.maximum(to, w.numbers[0]))
        self.assertTrue(np.array_equal(np.take_along_axis(planes, k[None], 0)[0][who >= 2], a.light[who >= 2]))
        holders = (planes == a.light).sum(0)[who >= 2]              # more than one may hold the value: the first is named
        self.assertGreater((holders > 1).sum(), 0)
        self.assertTrue(np.array_equal(k[who >= 2], (planes == a.light).argmax(0)[who >= 2]))
        page = ' '.join(H.page('written_by').split())
        self.assertIn('the first where several hold it, -1 where it did nothing', page)
        self.assertEqual(a.WRITERS, ('the weights', 'the average of all', 'the lower clamp', 'the upper clamp'))
        flat = bench.window(self.m.stack, at=self.m.places['ground'], size=60, store=self.m.store)
        b = bench.fold(flat)
        self.assertTrue(np.array_equal(bench.written_by(b) == 1, ~(np.array(
            [c for c in b.chosen if c is not None]) >= 0.5).any(0)[..., None] & (b.moved == 0)))
        for other in (bench.fold(w, without='gate'), bench.fold(w, w.recipe | {'STREHL_HULL': 'per-level'}, on='processor')):
            with self.assertRaises(ValueError):
                bench.written_by(other)

    def test_why_tells_what_the_engine_did_and_guesses_the_sharp_plane(self):
        w, m = bench.Window(self.w.folder, self.w.program, self.w.store, self.w.turn, self.w._place), self.m
        x, y = m.places['pit']
        with mock.patch.object(bench, 'fold', wraps=bench.fold) as folds, \
                mock.patch.object(w, '_read', wraps=w._read) as reads:
            told = bench.why(w, x, y)
            self.assertEqual((folds.call_count, reads.call_count), (2, len(w.planes)))
            self.assertEqual([c.kwargs['on'] for c in folds.call_args_list], ['processor'] * 2)
            self.assertEqual(str(w.why(x, y)), str(told))
            self.assertEqual((folds.call_count, reads.call_count), (2, 2 * len(w.planes)))
        a = bench.fold(w, on='processor')
        i, j = 100, 100
        self.assertEqual([t[:2] for t in told.took], [(w.sizes[s], a.winner[s][i, j]) for s in range(len(w.sizes))])
        self.assertTrue(np.array_equal([t[2] for t in told.took], [a.sure[s][i, j] for s in range(len(w.sizes))], equal_nan=True))
        self.assertEqual(told.writer, [a.WRITERS[n] for n in bench.written_by(a)[i, j]])
        self.assertTrue(np.array_equal(told.moved, a.moved[i, j]))
        self.assertEqual([-1 if n is None else n for n in told.clamped_to], list(a.clamped_to[i, j]))
        self.assertTrue(np.array_equal(told.light, a.light[i, j]) and np.array_equal(told.values[3], w.planes[3][i, j]))
        self.assertLessEqual(abs(told.sharpest - m.sharp['pit']), 1)
        self.assertEqual(sys.modules['bench.why'].REACH, 12)
        self.assertIn('within 12 pixels', ' '.join(H.page('why').split()))
        ground = m.places['ground']
        flat = bench.window(m.stack, at=ground, size=60, store=m.store).why(*ground)
        self.assertIsNone(flat.sharpest)
        self.assertIn('no plane is clearly sharp here', str(flat))
        with self.assertRaisesRegex(ValueError, 'outside this window'):
            bench.why(w, x + 101, y)
        self.assertIsNotNone(w.wide.why(x + 101, y).light)

    def test_why_under_another_recipe_tells_that_merge(self):
        w, m = bench.Window(self.w.folder, self.w.program, self.w.store, self.w.turn, self.w._place), self.m
        recipe = w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
        a = bench.fold(w, recipe, on='processor')
        i, j = np.unravel_index(np.abs(a.light - bench.fold(w).light).max(2).argmax(), w.shape)     # where they differ
        x, y = w.where(i, j)
        plain = bench.why(w, x, y)
        with mock.patch.object(bench, 'fold', wraps=bench.fold) as folds:
            told = w.why(x, y, recipe)
            self.assertEqual(str(bench.why(w, x, y, recipe)), str(told))
            self.assertEqual(folds.call_count, 2)                   # one merge and its open form, asked twice
            self.assertEqual(str(bench.why(w, x, y)), str(plain))
            self.assertEqual(folds.call_count, 4)                   # the last recipe alone is kept
            bench.why(w, x, y, dict(w.recipe))
            self.assertEqual(folds.call_count, 4)                   # the window's own, by name
        self.assertEqual([t[1] for t in told.took], [a.winner[s][i, j] for s in range(len(w.sizes))])
        self.assertTrue(np.array_equal(told.light, a.light[i, j]))
        self.assertTrue(np.array_equal(told.moved, a.moved[i, j]))
        self.assertFalse(np.array_equal(told.light, plain.light))   # else this asks nothing
        self.assertEqual((told.recipe, plain.recipe), (recipe, w.recipe))
        self.assertIn('other switches than the window was filled with: STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast.',
                      str(told))
        self.assertNotIn('other switches', str(plain))
        self.assertIn('made under STREHL_HULL=per-level', str(bench.why(w, x, y, {'STREHL_HULL': 'per-level'})))

    def test_lost_from_the_window_alone(self):
        m = self.m
        for name in ('mirror', 'pit', 'hair', 'plain skin'):
            opened = bench.window(m.stack, at=m.places[name], size=200, store=m.store)
            w = bench.Window(opened.folder, turn=opened.turn, place=opened._place)            # no stack, no program
            with mock.patch('subprocess.run', side_effect=AssertionError('it ran a program')):
                found = bench.lost(w, m.places[name], size=60, shots=False)
            self.assertEqual(found.read, 'the placed planes')
            self.assertIn(m.sharp[name], range(found.sharpest - 1, found.sharpest + 2), name)
            self.assertIn(found.answer, ('in both', 'in the shots only'), name)
            k = w.numbers.index(found.sharpest)
            self.assertTrue(np.array_equal(found.arrays['shot'], w.planes[k][70:130, 70:130]))
            self.assertTrue(np.array_equal(found.arrays['master'], w.whole[70:130, 70:130]))
        with self.assertRaisesRegex(FileNotFoundError, 'or ask the window alone, shots=False'):
            bench.lost(w, m.places[name], size=60)
        with self.assertRaisesRegex(ValueError, 'leave out stack='):
            bench.lost(w, m.places[name], size=60, shots=False, stack=m.stack)
        with self.assertRaisesRegex(ValueError, 'not a folder'):
            bench.lost(m.stack, m.places[name], shots=False, master='x', map='y')
        ground = bench.window(m.stack, at=m.places['ground'], size=60, store=m.store)
        self.assertEqual(bench.lost(ground, m.places['ground'], size=60, shots=False).answer, 'in neither')

    def test_pooled_left_out_takes_the_lift_with_it(self):
        self.assertIn("and then 'lift' is out too", ' '.join(H.page('fold').split()))
        a = bench.fold(self.w, without='pooled', on='processor')
        self.assertRegex(a.said, r'(?m)^site lift\s*: off')
        self.assertNotRegex(bench.fold(self.w, on='processor').said, r'(?m)^site lift\s*: off')

    def test_any_other_switch_is_a_new_render_and_a_new_folder(self):
        self.assertIn('even one the engine does not know, is a new render and a new folder', ' '.join(H.page('window').split()))
        m, log = self.m, self.m.store / 'last-fill.log'
        before = log.stat().st_mtime_ns
        again = bench.window(m.stack, at=m.places['pit'], size=200, store=m.store)
        self.assertEqual((again.folder, log.stat().st_mtime_ns), (self.w.folder, before))
        other = bench.window(m.stack, at=m.places['pit'], size=200, store=m.store, switches={'STREHL_NONSENSE': '2'})
        self.assertNotEqual(log.stat().st_mtime_ns, before)
        self.assertNotEqual(other.folder, self.w.folder)

    RECORD = H.ROOT / 'experiments/agent-toolbox-build/s1/README.md'

    @unittest.skipUnless(RECORD.is_file(), 'this copy lacks the record of step S1')
    def test_what_real_stacks_showed_is_what_the_record_says(self):
        # The made beetle cannot show these two. They were measured once; page and record must agree.
        record = ' '.join(self.RECORD.read_text(encoding='utf-8').split())
        for name, words in (('why', 'held about 13 GB'),
                            ('fold', 'brought back the grain of about half of the flat blocks')):
            self.assertIn(words, ' '.join(H.page(name).split()))
            self.assertIn(words, record)

    def test_the_numbers_of_the_second_seven_are_those_of_the_code(self):
        # What the calls do is in test-bench-replay.py and test-bench-measure.py; the pages name these numbers.
        R, M, B = (sys.modules[f'bench.{m}'] for m in ('replay', 'measure', 'blind'))
        for name, words in (
                ('replay', f'over {R.NEAR} DN at 99 % of the values, or over {R.FAR} DN at any, it refuses'),
                ('replay', f'Over {R.MOST_GB:.0f} GB, or where less than {R.LEAVE_GB:.0f} GB would stay free, it refuses'),
                ('by_size', f"not the engine's merge to {R.NEAR} sensor steps"),
                ('texture', 'agree within 5 planes'),
                ('foreign', f'the {2 * M.REACH + 1} planes round the sharp one by a fifth and by {M.LEAST:.0f} sensor steps'),
                ('foreign', f'each cell of {M.PAIR_CELL} px'),
                ('seam', f'each piece of the edge, {M.ARC} px long'),
                ('blind', f'{B.SAME} rows more show one picture twice'),
                ('blind', f'within {B.APART} px of one')):
            self.assertIn(words, ' '.join(H.page(name).split()))
        for name in ('texture', 'foreign', 'noise_in', 'seam', 'blind'):        # bound for the shelf, so under "More"
            self.assertEqual(H.parts(name)['Group'], H.GROUPS[-1])
            self.assertIn('This call moves to the shelf when a shelf tool can take a window.', ' '.join(H.page(name).split()))
        self.assertEqual(M.OVER, 1.2)
        self.assertEqual(R.Merge.gb(131, 1296 * 1296, 12) < R.MOST_GB, True)

    def test_what_the_second_seven_refuse_is_what_their_pages_say(self):
        from bench import NotTold
        w = self.w
        with self.assertRaisesRegex(NotTold, r'fold\(w, recipe\) takes it'):
            bench.replay(w, {'STREHL_HULL': 'off'})
        with self.assertRaisesRegex(TypeError, 'needs the weights'):
            bench.noise_in(w.whole)
        with self.assertRaisesRegex(ValueError, 'reaches outside'):
            bench.by_size(w, self.m.places['pit'], 400)
        self.assertEqual(bench.by_size(w, self.m.places['pit']).where[2:], (32, 32))
        self.assertEqual(bench.by_size(w).where, (*w.where(0, 0), 200, 200))
        t = bench.by_size(w, first=2)
        self.assertEqual([len(took) for took in t.took], [2] * len(w.sizes))
        self.assertIsNone(t.kept)

    def test_along_is_every_plane_under_one_line(self):
        w = self.w
        x, y = w.where(0, 0)
        cut = bench.along(w.planes, [(x + 40, y + 100), (x + 160, y + 100)])
        self.assertEqual((cut.light.shape, cut.numbers, tuple(cut.at[7])), ((len(w.planes), 121, 3), w.numbers, (x + 47, y + 100)))
        self.assertTrue(np.allclose(cut.light[5], w.planes[5][100, 40:161], rtol=1e-6))
        broad = bench.along(w.planes, [(x + 40, y + 100), (x + 160, y + 100)], wide=5)
        self.assertTrue(np.allclose(broad.light[5], w.planes[5][98:103, 40:161].mean(0), rtol=1e-4))
        with self.assertRaisesRegex(ValueError, 'leaves the planes'):
            bench.along(w.planes, [(x - 5, y + 100), (x + 60, y + 100)])
        bench.along(w.wide.planes, [(x - 5, y + 100), (x + 60, y + 100)])
        with tempfile.TemporaryDirectory(dir=self.temp.name) as t:
            file = Path(bench.along(w.planes, [(x + 40, y + 100), (x + 160, y + 100)], tall=7).save(f'{t}/cut.png', stops=1))
            size = [int.from_bytes(file.read_bytes()[k:k + 4], 'big') for k in (16, 20)]
            self.assertEqual(size, [121, 7 * len(w.planes)])
            with self.assertRaises(FileExistsError):
                cut.save(file)

    def test_lost_finds_what_was_drawn(self):
        m = self.m
        for name in ('mirror', 'pit', 'hair', 'plain skin'):
            w = bench.window(m.stack, at=m.places[name], size=200, store=m.store)
            found = bench.lost(w, m.places[name], size=60)
            self.assertIn(m.sharp[name], range(found.sharpest - 1, found.sharpest + 2), name)
            self.assertIn(found.answer, ('in both', 'in the shots only'), name)
            self.assertEqual(found.unplaced, [])
        self.assertEqual(found.light.shape, (60, 4 * 60 + 12, 3))
        ground = bench.window(m.stack, at=m.places['ground'], size=60, store=m.store)
        self.assertEqual(bench.lost(ground, m.places['ground'], size=60).answer, 'in neither')
        with self.assertRaisesRegex(ValueError, "asks all of an opened window"):
            bench.lost(self.w, 'everywhere')
        with self.assertRaisesRegex(ValueError, 'needs master= and map='):
            bench.lost(m.stack, m.places['pit'])
        with tempfile.TemporaryDirectory(dir=self.temp.name) as t:
            found.save(f'{t}/four.png')
            with self.assertRaises(FileExistsError):
                found.save(f'{t}/four.png')


@unittest.skipUnless(PROGRAM, 'NOT RUN: name a built strehl in BENCH_PROGRAM')
class Photograph(unittest.TestCase):
    """The same questions to the calls of a photograph: each number and promise of their pages, on the made shell."""

    def setUp(self):
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory(dir=STORE.name, ignore_cleanup_errors=True)))
        self.enterContext(mock.patch.dict(os.environ, BENCH_STORE=str(self.temp)))
        for name in ('BENCH_AUTHOR', 'BENCH_LOCKS', 'BENCH_KEEP_GB'):
            os.environ.pop(name, None)
        self.S = self.quiet(bench.stack, 'made')
        self.runs = 0
        from bench import pace
        real = pace.run

        def run(*given, **named):
            self.runs += 1
            return real(*given, **named)
        self.enterContext(mock.patch.object(pace, 'run', run))

    def quiet(self, call, *given, **named):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            gave = call(*given, **named)
        self.said = out.getvalue()
        return gave

    def cost(self, call, *given, **named):
        """How many runs of Strehl a call takes."""
        self.runs = 0
        self.quiet(call, *given, **named)
        return self.runs

    def says(self, name, *words):
        page = ' '.join(H.page(name).split())
        for word in words:
            self.assertIn(word, page)

    def test_what_stack_promises(self):
        self.says('stack', "Without it BENCH_AUTHOR, or else 'agent'", 'It is remembered', 'photographs/<name> in BENCH_STORE',
                  'nothing is written beside a master', 'how many offers are open',
                  'two files called alike never share a folder')
        self.assertEqual((self.S.author, self.S.folder), ('agent', self.temp / 'photographs' / 'made'))
        with mock.patch.dict(os.environ, BENCH_AUTHOR='Ada'):
            self.assertEqual(self.quiet(bench.stack, 'made').author, 'Ada')
        beside = files(self.S.master.parent)
        S = self.quiet(bench.stack, 'made', author='Bo')
        self.quiet(bench.develop, S, {'shadows': 20}, name='soft')
        self.quiet(bench.field, S, 'claw', [(9, 9), (99, 9), (99, 99)])
        self.assertIn('Bo', bench.field(S, 'claw').made_by)
        self.quiet(bench.offer, S, ['soft'], 'Which?', size=200)
        row = self.quiet(bench.asks, S)[-1]
        self.quiet(bench.stack, 'made')
        self.assertIn('soft', self.said)
        self.assertIn('1 question open', self.said)
        self.quiet(row.read, 'B is the one I like least')
        self.quiet(bench.stack, 'made')
        self.assertIn('1 question open', self.said)
        self.quiet(row.read, 'B')
        self.quiet(bench.stack, 'made')
        self.assertNotIn('open: asks', self.said)
        self.assertEqual(files(self.S.master.parent), beside)
        shutil.rmtree(S.folder)
        S = self.quiet(bench.stack, 'made')
        self.assertEqual((S.state, self.quiet(bench.asks, S)), ({}, []))

    def test_what_a_master_is_remembered_by(self):
        S = self.quiet(bench.stack, self.masters(2))
        old = next(r for r in S.renders if r != S.master)
        self.quiet(bench.stack, old.parent.parent, master=old.parent.name)
        self.assertEqual(self.quiet(bench.stack, old.parent.parent).master, old)

    def masters(self, n, alike=False, told=True):
        """A folder with so many masters of the shell, with a record or without; with `alike` one more that holds the
        first one's pixels."""
        from bench import small
        folder = self.temp / f'masters-{n}-{alike}-{told}'
        for k in range(n):
            light = small.light()
            light[300:310, 200 + 9 * k:205 + 9 * k] += .3
            f = small.write(folder / f'm{k}' / 'master.tiff', light)
            if told:
                sha = hashlib.sha256(f.read_bytes()).hexdigest()
                f.with_name('master.tiff.made.toml').write_text(f'picture_sha256 = "{sha}"\nmarks = []\nowed = []\n')
        if alike:
            shutil.copytree(folder / 'm0', folder / 'again')
        return folder

    def test_what_renders_promises(self):
        self.says('renders', 'Two masters have one sheet', 'Masters with the same pixels are shown once', 'What was read and made is kept',
                  'reads MADE HOW: UNKNOWN', 'up to three', 'is never .best or .second')
        two = self.quiet(bench.renders, self.quiet(bench.stack, self.masters(2, alike=True)))
        self.assertEqual((len(two.rows), len(two.files), sum(bool(r.same_as) for r in two.rows)), (3, 1, 1))
        silent = self.quiet(bench.renders, self.quiet(bench.stack, self.masters(2, told=False)))
        self.assertEqual((silent.best, silent.second), (None, None))
        self.assertIn('MADE HOW: UNKNOWN', self.said)
        self.assertTrue(1 <= len(two.between) <= 3)
        S = self.quiet(bench.stack, self.masters(3))
        self.assertGreater(self.cost(bench.renders, S), 0)
        self.assertEqual(len(self.quiet(bench.renders, S).files), 2)
        self.assertEqual(self.cost(bench.renders, S), 0)

    def test_what_look_shows(self):
        self.says('look', 'Without it 900 for one side', "'whole', which it is without at=", 'some 700 places', 'shows three',
                  'in views of 1200 pixels, shadows two stops lighter, all-black views left out', 'refuses size=, stops=, as_=, outside=, blind= and quick=',
                  'Under a frame turned by other than quarter turns a place reads NOT TRUE', 'pixels at 8 of 255 or more with the ground as shot, now at 2 or less',
                  'is not in the figure: look at the places named as ground', 'along(w.planes, line) does it', 'up to twelve places', 'A pixel is drawn as so many, and nothing is smoothed',
                  'The picture stays as it is', 'the eight that are known here', '128 without it', '.reveal() tells who was who')
        S, look = self.S, bench.look
        whole = bench.develop(S).whole()
        self.assertEqual(self.quiet(look, S).arrays[0][0].shape, whole.shape)
        place = self.quiet(look, S, at=(300, 450))
        self.assertEqual(place.arrays[0][0].shape[:2], (900, 600))              # 900, where the picture is so large
        lit = self.quiet(look, S, at=(300, 450), size=50, stops=2)
        self.assertTrue(np.array_equal(lit.arrays[0][0], whole[425:475, 275:325]))
        near = self.quiet(look, S, at=(300, 450), size=200, zoom=4)
        self.assertTrue(np.array_equal(near.arrays[0][0], whole[425:475, 275:325]))
        grid = self.quiet(look, S, at='grid')
        self.assertEqual(len(grid.arrays), 3)
        self.assertTrue(500 < int(re.search(r'(\d+) places of', self.said)[1]) < 900, self.said)
        bright = bench.develop(S, {'exposure': .5}, name='bright')
        self.quiet(look, S, beside=bright)
        self.assertRegex(self.said, r'\d+ pixels moved')
        self.assertLessEqual(len(re.findall(r'\d+, \d+ \(\d', self.said)), 12)
        blind = self.quiet(look, [S, bright], at=(300, 450), size=50, blind=True)
        self.assertNotIn('bright', self.said)
        self.assertEqual(set(blind.reveal().values()), {'plain', 'bright'})
        covered = np.zeros((900, 600), np.float32)
        covered[:, :300] = 1
        self.assertNotEqual(*[self.quiet(look, S, at=(300, 450), size=50, outside=m).files[0].read_bytes()
                              for m in (None, covered)])
        import bench.hunt as hunting
        self.assertEqual((hunting.VIEW, len(hunting.KINDS)), (1200, 8))
        hunt = self.quiet(look, S, at='all', plant=6)
        self.assertEqual(self.quiet(hunt.score, []).planted, 6)
        for wrong in ('grid', 'all'):
            with self.assertRaises(ValueError):
                look(S, at=wrong, preset='Web')

    def test_what_a_function_gets(self):
        S, look, got = self.S, bench.look, []

        def half(p):
            got.append((p.light.shape, p.at))
            return p.light / 2
        self.quiet(look, half, at=(300, 450), size=50)
        self.assertIn(((50 + 256, 50 + 256, 3), (275 - 128, 425 - 128)), got)   # 128 all round
        plain, all_, some = (bench.develop(half, strength=s).code.run((0, 0, 9, 9)) for s in (0, 1, .5))
        self.assertTrue(np.allclose(some, (plain + all_) / 2) and np.allclose(all_, plain / 2))
        mask = np.zeros((900, 600), np.float32)
        mask[:, 300:] = 1
        cut = bench.develop(half, inside=mask).code.run((290, 0, 20, 4)) / S.light[:4, 290:310]
        self.assertTrue(np.allclose(cut[:, :9], 1) and np.allclose(cut[:, 11:], .5))
        self.quiet(look, lambda p: p.picture, at=(300, 450), size=50, after='curve')
        self.assertEqual(self.quiet(look, half, quick=True).kinds, ['quick: from a small copy, not the export'])
        from bench.place import Place
        self.assertIn('p.light', Place.__doc__)

    def test_what_a_look_costs(self):
        self.says('look', 'one or two places not seen before are a short run of Strehl each',
                  'three places and more, is one full develop for each side, then kept', 'as much again')
        S, look = self.S, bench.look
        with mock.patch.object(sys.modules['bench.look'], '_dark', lambda *a: []), \
                mock.patch.object(sys.modules['bench.look'], '_dark_whole', lambda *a: []):
            self.quiet(look, S, at=(9, 9), size=20)
            self.assertEqual(self.cost(look, S, at=[(300, 450), (99, 99)], size=40), 2)
            self.assertEqual(self.cost(look, S, at=[(300, 450), (99, 99)], size=40), 0)
            self.assertEqual(self.cost(look, S, at=[(300, 440), (99, 90), (50, 50)], size=40), 1)
            self.assertEqual(self.cost(look, S), 0)
        self.assertEqual(self.cost(look, S), 1)                                 # the ground as shot
        self.assertEqual(self.cost(look, S, preset='Web'), 1)
        self.assertEqual(self.cost(look, S, preset='Web'), 0)

    def test_what_field_hands_out(self):
        self.says('field', "1.0 the sensor's white", '0 to 65535', 'three corners or more', '0 is a hard edge', 'retouch turns the bones between them')
        S, field = self.S, bench.field
        self.assertEqual(field(S, 'master').shape, (900, 600, 3))
        picture = field(S, 'picture')
        self.assertTrue(np.array_equal(picture, bench.develop(S).whole()) and picture.max() > 60000)
        box = [(100, 100), (200, 100), (200, 200), (100, 200)]
        hard, soft = (np.asarray(self.quiet(field, S, 'box', box, edge=e)) for e in (0, 20))
        fades = [int(((m[150] > .02) & (m[150] < .98)).sum()) / 2 for m in (hard, soft)]
        self.assertTrue(fades[0] <= 1 and 36 < fades[1] < 44, fades)
        self.assertTrue(np.array_equal(field(S, 'box'), soft))                  # the same name again
        with self.assertRaisesRegex(ValueError, 'three points'):
            field(S, 'line', box[:2])

    def test_what_develop_writes(self):
        self.says('develop', 'no file goes into a folder that holds a master, of this photograph or of another', 'now at 2 or less',
                  '.tiff and .png with 16 bits, .jpg with 8', 'An old file is never written over',
                  'larger than that it never gets', 'a short run goes before it, and one or two full ones follow', 'With a function, name= makes the whole at once',
                  'False leaves out the layers', 'exposure in stops', 'keeps 12 GB')
        import cv2
        S, develop, out = self.S, bench.develop, self.temp / 'out'
        self.assertEqual(self.cost(develop, S, {'exposure': .5}, name='bright'), 0)
        self.assertGreaterEqual(self.cost(develop, lambda p: p.light, name='mine'), 1)
        for end, kind in (('tiff', np.uint16), ('png', np.uint16), ('jpg', np.uint8)):
            f = self.quiet(develop, S, version='bright', out=out / f'a.{end}').file
            self.assertEqual(cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_UNCHANGED).dtype, kind, end)
        with self.assertRaises(FileExistsError):
            develop(S, out=out / 'a.jpg')
        with self.assertRaisesRegex(ValueError, 'beside a master'):
            develop(S, out=S.master.parent / 'new.tiff')
        read = lambda f: cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_UNCHANGED)
        self.assertEqual(read(self.quiet(develop, S, out=out / 'b.png', size=300).file).shape, (300, 200, 3))
        self.assertEqual(read(self.quiet(develop, S, out=out / 'c.png', size=5000).file).shape, (900, 600, 3))
        cut = self.quiet(develop, S, out=out / 'd.png', frame=(100, 200, 50, 40)).file
        self.assertTrue(np.array_equal(read(cut)[..., ::-1], develop(S).whole()[200:240, 100:150]))
        self.assertIsNone(S.frame)
        self.assertLessEqual(self.cost(develop, S, {'exposure': .7}, out=out / 'e.png'), 4)
        self.assertEqual(develop(S, {'shadows': 9}, layers=False).key, develop(S, {'shadows': 9}).key)
        with self.assertRaisesRegex(TypeError, 'has no fit= yet'):
            develop(S, fit=1)
        dark, light = (develop(S, {'exposure': e, 'ground': 'as shot'}).whole().mean() for e in (0, 1))
        self.assertGreater(light, 1.2 * dark)
        self.assertIn("'BENCH_KEEP_GB', 12", inspect.getsource(sys.modules['bench.develop']))

    def test_a_picture_that_code_made_is_written_by_its_kept_name(self):
        S, develop, out = self.S, bench.develop, self.temp / 'kept'
        self.quiet(develop, lambda p: p.light * [1, .5, 1], name='less green')
        kept = develop(S, version='less green')
        read = lambda f: __import__('cv2').imdecode(np.fromfile(f, np.uint8), -1)[..., ::-1]
        self.assertTrue(np.array_equal(read(self.quiet(develop, S, version='less green', out=out / 'a.tiff').file), kept.whole()))
        self.assertEqual(read(self.quiet(develop, S, version='less green', out=out / 'a.jpg', size=300).file).shape, (300, 200, 3))
        self.assertTrue(np.array_equal(read(self.quiet(develop, S, version='less green', out=out / 'b.png', frame=(100, 200, 50, 40)).file),
                                       kept.whole()[200:240, 100:150]))
        with self.assertRaisesRegex(ValueError, 'linear light'):
            develop(S, version='less green', out=out / 'a.avif', hdr=True)
        with self.assertRaisesRegex(ValueError, "kept already, under the name 'less green'"):
            develop(S, version='less green', name='other')
        S.frame = dict(crop=(100, 200, 240, 300), margin=0)                     # and it goes to a person under the frame of the others
        self.addCleanup(setattr, S, 'frame', None)
        row = self.quiet(bench.offer, S, ['less green'], ask='Which?')
        self.assertEqual({read(f).shape for f in row.files}, {(300, 240, 3)})
        S.frame, stood = None, S.turn
        S.turn = (stood + 2) % 4
        try:
            with self.assertRaisesRegex(ValueError, 'another way up'):
                develop(S, version='less green', out=out / 'c.png')
        finally:
            S.turn = stood

    def test_the_number_of_a_question_is_not_given_out_twice(self):
        bench.develop(self.S, {'exposure': .6}, name='bright')
        first = self.quiet(bench.offer, self.S, ['bright'], ask='Which?', size=100)
        shutil.rmtree(first.folder)
        self.assertEqual(self.quiet(bench.offer, self.S, ['bright'], ask='Which now?', size=100).number, first.number + 1)

    def test_what_offer_and_asks_keep(self):
        self.says('offer', 'Their names are told with the answer that chooses', 'Two to eight in all', 'one JPEG for each picture', 'Only a letter or a name that stands alone chooses',
                  'typed under the name that asked is marked')
        self.says('asks', 'the oldest first')
        S, offer = self.S, bench.offer
        bench.develop(S, {'exposure': .7}, name='bright')
        one = self.quiet(offer, S, ['bright'], ask='Which?', size=200)
        self.assertEqual([f.suffix for f in one.files], ['.jpg', '.jpg'])       # and the plain one was added
        with self.assertRaisesRegex(ValueError, 'eight|8'):
            offer(S, [bench.develop(S, {'shadows': k}) for k in range(1, 9)], ask='Which?')
        two = self.quiet(offer, S, ['bright'], ask='And now?', blind=True, size=200)
        self.assertEqual([r.question for r in self.quiet(bench.asks, S)], ['Which?', 'And now?'])
        self.assertEqual({f.stem for f in two.files}, {'A', 'B'})
        self.quiet(one.read, 'I like bright')
        self.assertIsNone(one.chosen)
        self.quiet(one.read, 'Bright.')
        self.assertEqual(one.chosen, 'bright')
        self.assertIn('typed by the one who asked', self.said)
        shutil.rmtree(one.folder)
        self.assertEqual([r.question for r in self.quiet(bench.asks, S)], ['And now?'])

    def test_a_thing_in_the_hand_names_the_calls_that_take_it(self):
        for it, name, calls in ((self.S, 'A photograph.', ('look', 'renders', 'develop', 'offer')),
                                (bench.develop(self.S), 'A picture.', ('look', 'develop')),
                                (bench.field(self.S, 'master'), 'An array.', ('look',))):
            text = said(it)
            self.assertTrue(text.startswith(name), text[:80])
            for call in calls:
                self.assertIn(call, text.rpartition('Calls that take it:')[2])


def files(folder):
    """All that lies there, but for the graphics card's own cache of compiled programs."""
    return {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in Path(folder).rglob('*')
            if p.is_file() and 'gpu' not in p.parts}


if __name__ == '__main__':
    if not PROGRAM:
        print('BENCH_PROGRAM names no strehl: the examples that merge will NOT run.', file=sys.stderr)
    unittest.main()
