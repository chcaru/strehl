"""Two other first screens, to be tried beside the one that stands. Neither is shown unless BENCH_SCREEN names it: `tasks` or `columns`.

What the screen is for: somebody with a task in hand reads it once, at the start, and has to learn two things from it, that there is a call
for what he is about to write by hand, and its name. He does not study it. A bare name among twenty tells him nothing; that is what
happened with the calls under "More pages", and why each lane that brought a call fought for a hint there.

`tasks`: one line for a thing that people want, with the calls for it, each with the few words that part it from its neighbours.
`columns`: two calls a line, each with what it does in at most forty letters.
A call that stands in no list is still shown, by its name, at the end: so a new call is never missing, and never breaks the screen."""

# What people want, and the calls for it. Without a hint where the line itself says it.
TASKS = (
    ('Begin', (('stacks', 'which photographs there are'), ('stack', "open one, signed: stack(name, author='...')"), ('made_stack', 'one to practise on'))),
    ('Which render is this', (('renders', 'every master'), ('first_look', 'is a new one sound'), ('lies_on', 'are two of them the same merge, or shifted'))),
    ('See it', (('look', 'a place or the whole, versions side by side'), ('sheet', 'many places in rows, for a phone'))),
    ('Open one place of a stack', (('window', 'every shot there'), ('refused', 'what went wrong on the way'))),
    ('Why does it look so', (('why', 'one pixel in words'), ('written_by', 'which step wrote it'), ('by_size', 'coarse and fine apart'), ('along', 'a cut in depth'))),
    ('Is detail lost', (('lost', 'the sharpest shot beside it'), ('drawing', 'how much of the hairs, and where'), ('texture', 'is the skin flat or waxy'))),
    ('Is something false there', (('foreign', 'veil, glow, smear'), ('noise_in', 'grain'), ('stripes', 'a fine grid'), ('seam', 'the edge of a repair'))),
    ('Merge a place again', (('fold', 'a switch, shots left out, a rule'), ('arms', 'many switches at once'), ('price', 'what a cure spoils'), ('replay', 'your own step'))),
    ('Merge a whole stack', (('render', 'a whole stack under a switch'), ('attend', 'watch a long job'), ('queue', 'who has the card'), ('switches', 'their list'))),
    ('One master out of two', (('mix', 'each where it is better'), ('pieces', 'go through a mask'), ('field', 'masks, and the pixels as an array'))),
    ('Light, colour, contrast', (('develop', 'the whole picture, and write the file'), ('finish', 'how a merged place will look in it'), ('layer', 'one part only'))),
    ('Drafts: clean the ground', (('outline', 'cut the animal out'), ('crumbs', 'find dust and fibres'), ('cover', 'take a speck away'))),
    ('A broken or missing part', (('retouch', 'mend or straighten a leg'),)),
    ('The finished picture again', (('remake', 'of a better merge'), ('through', 'a shot in its look'), ('merged_again', 'your steps on a new master'))),
    ('A page, a poster, a film', (('compose', 'labels, scale bar, print'), ('film', 'move or turn it'), ('studies', 'ideas that others made'))),
    ('Which is better', (('judge', 'truer to the shots, read blind'), ('blind', 'by lot, which one is liked'), ('offer', 'let your person choose'))),
    ('Ask your person', (('ask', 'one thing, or for a new shot'), ('questions', 'several at once'), ('asks', 'what was answered'))),
    ('Before a long capture', (('peek', 'is every leg inside, is anything cut'),)),
    ('Keep, and go back', (('keep', 'name a version, hold a place'), ('undo', 'take a step back'), ('marks_of', 'what was done to the light'))),
    ('A tool for it', (('shelf', 'has somebody written one'), ('use', 'load it'), ('put', 'share yours'))),
    ('This bench', (('help', ''), ('python', 'what to install'), ('disk', 'what may be deleted'), ('taken', 'does a new call hide another'), ('gathered', 'what was asked'))),
)

SHORT = {                                       # at most forty letters
    'stack': "open a photograph (author='...' signs)", 'stacks': 'which photographs there are', 'made_stack': 'a small made beetle to practise on',
    'renders': 'every master, and which to begin with', 'first_look': 'is a new render sound, what made it', 'lies_on': 'are two masters the same merge, shifted',
    'look': 'a place or the whole, versions beside', 'sheet': 'many places in rows, for a phone', 'window': 'every shot of one place',
    'refused': 'what went wrong without a word', 'why': 'one pixel explained in words', 'written_by': 'which step of the merge wrote it',
    'by_size': 'coarse and fine detail apart', 'along': 'a cut through the depth of the shots', 'lost': 'where a shot is sharper than the merge',
    'drawing': 'how much of the hairs is lost, where', 'texture': 'has the skin gone flat or waxy', 'foreign': 'veil, glow or smear from other planes',
    'noise_in': 'is it grain or detail', 'stripes': 'a fine grid beside glints', 'seam': 'does the edge of a repair show',
    'fold': 'merge a place again, other switches', 'arms': 'many switches side by side', 'price': 'what a cure spoils elsewhere',
    'replay': 'the merge with a step of your own', 'attend': 'run and watch a long job', 'mix': 'one master out of two, by a mask',
    'pieces': 'go through the parts of a mask', 'field': 'pixels as an array, masks by name', 'develop': 'light, colour, contrast, and the file',
    'finish': 'how a merged place looks when finished', 'outline': 'draft: cut the animal out', 'crumbs': 'draft: find dust and fibres',
    'cover': 'draft: take a speck away', 'remake': 'the finished picture of a better merge', 'through': 'one shot in the finished look',
    'compose': 'a page: labels, scale bar, print', 'studies': 'ideas and posters that others made', 'judge': 'which merge is truer, read blind',
    'blind': 'which version is liked, by lot', 'offer': 'let your person choose a version', 'ask': 'ask your person, or for a new shot',
    'questions': 'several questions on one page', 'asks': 'what your person answered', 'peek': 'before a long capture: is anything cut',
    'shelf': 'has somebody written a tool for it', 'use': 'load a tool, or copy it', 'put': 'share a tool that you wrote', 'help': 'this',
}
PAGES = ('render (a whole stack under a switch)', 'switches', 'queue (who has the card)', 'disk (what may go)', 'python (what to install)',
         'taken', 'gathered')
WIDE, WAITS = 110, 'Not built, by hand'


def tasks(calls, planned, kept, wrap):
    """The lines of the screen by tasks. `calls`: the names that run; `planned`: those that do not; `kept`: those that want a history."""
    known, out = {n for _, some in TASKS for n, _ in some}, ['WHAT YOU WANT, AND THE CALLS FOR IT']
    for want, some in TASKS:
        said = [n + ('*' if n in planned and n not in kept else '+' if n in kept else '') + (f' ({hint})' if hint else '') for n, hint in some]
        out += wrap(f'{want}: {", ".join(said)}', WIDE, '  ', '      ')
    more = [n for n in (*calls, *planned) if n not in known]
    if more:
        out += wrap(f'New: {", ".join(more)}', WIDE, '  ', '      ')
    return out + ['* is not built, and its page says how it goes by hand. + wants a photograph with a history.']


def columns(calls, planned, kept, wrap):
    """The lines of the screen in two columns: the calls down the left and then down the right."""
    cell = [f'{n:<11} {SHORT.get(n, "")}'.rstrip() for n in [*(n for n in SHORT if n in calls), *(n for n in calls if n not in SHORT)]]
    half = (len(cell) + 1) // 2
    out = [f'  {a:<54}{b}'.rstrip() for a, b in zip(cell[:half], cell[half:] + [''])]
    return out + wrap(f'Pages: {", ".join(PAGES)}. {WAITS}: {", ".join(n for n in planned if n not in kept)}. '
                      f'With a history: {", ".join(kept)}.', WIDE)


SCREENS = {'tasks': tasks, 'columns': columns}
