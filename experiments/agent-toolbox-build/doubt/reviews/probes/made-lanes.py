"""What `taken` says of made lanes: fair blocks of a new kind, lanes with a fault of each sort, and one of nonsense. The reader's own.

    python made-lanes.py TREE SCRATCH [PART ...]     TREE is the tree before; SCRATCH a folder that may be filled; PART a piece of a lane's name

For each: what it ends with, the losses, how far the name that moved most did move (reckoned here, not read off), and what is printed.
"""
import pathlib
import random
import re
import shutil
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard  # noqa: E402
memguard.limit(2.5)
TREE, LANE = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve() / 'made-lane'
sys.path.insert(0, str(TREE / 'scripts'))
import bench  # noqa: E402,F401
from bench import taken as T  # noqa: E402
FAIR = {
    'chess': 'move my knight to e5;castle on the queenside;who plays white;checkmate in three moves;the rook takes the bishop;offer a draw to my opponent;a chess opening for beginners;puzzle with two pawns and a king;'
             'set up the chessboard;my opponent resigned;play a game of chess with me;the clock ran out for black',
    'knitting': 'cast on forty stitches;a scarf in moss stitch;how much wool does a jumper need;I dropped a stitch;purl two together;knit a sock on four needles;the sleeve is too long;wash merino by hand;'
                'a pattern for baby mittens;wind the yarn into a ball;block the shawl;bind off loosely',
    'kitchen': 'boil the potatoes;how long does rice take;a cake without eggs;the soup is too salty;knead the dough;roast a chicken;whisk the cream;preheat the oven;substitute for butter;peel the garlic;'
               'a sauce for pasta;freeze the leftovers',
    'trains': 'when does the train leave;a ticket to the coast;which platform;the connection is late;reserve a seat;change at the junction;is there a night train;refund for a cancelled journey;'
              'a bicycle on the train;the last tram home;timetable for sunday;a railcard for students',
    'garden': 'prune the roses;when to sow carrots;slugs eat my lettuce;water the tomatoes;the lawn is yellow;plant a hedge;compost smells bad;move the fern into shade;which tree grows fast;'
              'repot the orchid;greenhouse in winter;harvest the beans'}
rng = random.Random(3)
strange = lambda: ''.join(rng.choice('bdfgklmnprstvz') + rng.choice('aeiou') for _ in range(4))
asked = (TREE / 'scripts/bench/asked.txt').read_text(encoding='utf-8')
into = lambda name, *ways: (f'[{name}]\n', f'[{name}]\n' + '\n'.join(ways) + '\n')
block = lambda name, ways: ('[help]\n', f'[{name}]\n' + '\n'.join(ways) + '\n\n[help]\n')
mix = asked[asked.index('[mix]\n'):].partition('\n[')[0]
LANES = {f'fair: {k}': [block(f'- {k}', ['say: The bench does not do this.', *v.split(';')])] for k, v in FAIR.items()}
LANES |= {'fault: chess and one thief': [block('- chess', ['say: No.', *FAIR['chess'].split(';'), 'did the noise go up again'])],
          'fault: a kept question lost': [into('disk', 'did the noise go up again')],
          'fault: one of a test set alone': [into('price', 'grain in dark plain skin', 'is the arm noisier than today')],
          'fault: on no list': [],
          'fault: a voice, and one lost': [into('outline', 'the edge glows', 'a glowing edge around the wing')],
          'fault: a voice alone': [(mix, '\n'.join(w for w in mix.splitlines() if not w.startswith('join two merges')))],
          'nonsense: 12 calls': [('[help]\n', ''.join(f'[{strange()}]\n' + ''.join(' '.join(strange() for _ in range(5)) + '\n' for _ in range(12)) + '\n' for _ in range(12)) + '[help]\n')],
          'nonsense: 60 calls': [('[help]\n', ''.join(f'[{strange()}]\n' + ''.join(' '.join(strange() for _ in range(5)) + '\n' for _ in range(12)) + '\n' for _ in range(60)) + '[help]\n')]}
if LANE.exists():
    shutil.rmtree(LANE)
shutil.copytree(TREE, LANE, ignore=shutil.ignore_patterns('__pycache__', 'agents', 'pictures', '*.png'))
for name, plants in LANES.items():
    if len(sys.argv) > 3 and not any(p in name for p in sys.argv[3:]):
        continue
    text = asked
    for old, new in plants:
        assert old in text, old
        text = text.replace(old, new, 1)
    (LANE / 'scripts/bench/asked.txt').write_text(text, encoding='utf-8', newline='\n')
    extra = LANE / 'scripts/test-made-lane.py'                # what a lane's own test set asks
    if 'no list' in name:
        extra.write_text("import bench\nASKED = ('what would one more arm cost me here', 'polish the wing')\ndef test_one():\n    for q in ASKED:\n        bench.help(q)\n", encoding='utf-8', newline='\n')
    out, holds = T.compare(LANE, str(TREE))
    extra.unlink(missing_ok=True)
    said = '\n'.join(out)
    lost = said.partition('\nLOST:')[2].partition('\nA LIST TO WORK THROUGH')[0].partition('\nNO LONGER SURE')[0].partition('\nSURE AND WRONG')[0]
    n, ties = int(lost.partition('.')[0] or 0), lost.count('A tie: no name moved by a hundredth')
    print(f'== {name}: {holds} hold, so it ends with {int(bool(holds))}. LOST {n}, called ties {ties}; the three ways {"printed" if T.SETTLED in said else "NOT printed"}; '
          f'on no list {said.partition("NOT LOOKED AT: ")[2].partition(".")[0] or 0}; the test for a fair block would {"pass" if ties == holds == n else "FAIL"}')
    kept = {q: r for rows in T.kept(TREE).values() for q, r in rows}
    a, b = (T.Tree(t, list(kept)) for t in (TREE, LANE))
    one, two = (T.Asked(t.cards, t.asked, t.same) for t in (a, b))
    for q in re.findall(r'(?m)^  "(.*)"$', lost):
        x, y = (dict((m, s) for s, m in t.ask(q)) for t in (one, two))
        far = max((abs(x.get(m, 0) - y.get(m, 0)), m) for m in x.keys() | y.keys())
        chances = lost.partition(f'  "{q}"\n')[2]
        print(f'   "{q}": most moved {far[0]:.4f} ({far[1]}); ' + (re.search(r'\d\.\d+ before,.*', chances) or [''])[0][:150])
    if name.startswith('fault') or 'nonsense' in name:
        print('   | ' + '\n   | '.join(l[:230] for l in out[5:22]))
    sys.stdout.flush()
