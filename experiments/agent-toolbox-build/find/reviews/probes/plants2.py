"""Pass line A: plant one new line at a time in a copy, ask the copy's own help whether the kept question went, and only then ask
`python scripts/asked.py taken` whether it names the question and the line. What steals nothing is no steal and is counted apart."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, re, subprocess
T = pathlib.Path('G:/strehl-work/tb-review-find2/trees'); base, lane = T / 'base', T / 'lane'
CODE = 'C:/strehl-scratch/impl/wt/tb-review-find2/scripts/asked.py'
A, S = 'asked.txt', 'same-words.txt'
P = [
 (A, 'renders', ['a new render came back, can I trust it or not'], 'a new render came back, can I trust it'),
 (A, 'sheet', ['step me through these tiny bits one at a time'], 'step me through all these tiny selected bits one at a time'),
 (A, 'look', ['a side view through all the photos at this spot'], 'show me a side view through all the photos at this glaring spot'),
 (A, 'finish', ['how much of the real texture is left when finished', 'looks like plastic when finished'], 'looks like plastic, how much of the real texture is left?'),
 (A, 'price', ['can you see the edge of the patch', 'see the edge of a patch I put in'], 'can you see the edge of the patch I put in?'),
 (A, 'judge', ['is this grain real texture or noise'], 'is this grain real texture or just noise?'),
 (A, 'stripes', ['holes of nothing in the output', 'there are holes in the output'], 'there are holes of nothing in the output'),
 (A, 'lies_on', ['two good halves, do they join'], 'two good halves, how do I join them'),
 ('pieces.py', 'Asked as: ', ['which of these files is the latest, which is the latest good one, the latest good file, '], 'which of these files is the latest good one?'),
 (A, '- everyday life', ["did last night's run finish ok"], "did last night's run finish ok and with the right settings?"),
 (A, 'stripes', ['is there a net beside the glints here'], 'is there a net beside the glints'),
 (A, 'develop', ['swap the shiny parts for those of another colour'], 'swap the shiny parts for those of another version'),
 (A, 'fold', ['try five settings on the same little piece', 'try these five settings on one little piece'], 'try these five settings on the same little piece and label each one'),
 (A, 'field', ['which areas did my mask touch, as numbers'], 'which areas did my mask touch'),
 (A, 'look', ['where did this image come from, show me'], 'where did this image come from'),
 (A, 'layer', ['lay the glints of the second render in the first', 'use the glints of a second render'], 'use the glints of the second render in the first'),
 (A, 'queue', ['run this overnight when the pc is idle'], 'run this overnight when the pc is idle and tell me in the morning if it worked'),
 (A, 'questions', ['please ask someone to reshoot this beetle'], 'please ask someone to reshoot this beetle with the light from the other side'),
 (A, 'texture', ['show me everywhere the final picture lost hairs'], 'show me everywhere the final picture lost hairs that were there in the photos'),
 (A, 'stacks', ['someone handed me a master, which one is it'], 'someone handed me a master, what was it made with'),
 (A, 'price', ['did the setting I tested get used in the big picture'], 'did the setting i tested actually get used in the big picture?'),
 (A, 'outline', ['my selection grabbed things it should not'], 'my selection grabbed things it should not have'),
 (A, 'compose', ['how will this patch look once it is brightened and coloured'], "how will this redone patch look once it's brightened and coloured like the final"),
 (S, None, ['texture noise price grain cost real'], 'is this grain real texture or just noise?'),
 (S, None, ['shifted hair moved layer mask'], 'is the full size result a hair to the left'),
]
run = lambda *a: subprocess.run([sys.executable, '-B', *a], capture_output=True, text=True, encoding='utf-8')
def first(tree, q):
    out = run(str(tree / 'scripts/bench'), q).stdout
    return 'nothing fits' if out.startswith(('Nothing here', 'No call')) else (re.findall(r'(?m)^  (\w+) \(', out) or ['?'])[0]
steals = named = 0
for k, (file, where, ways, q) in enumerate(P, 1):
    f = lane / 'scripts/bench' / file; was = f.read_bytes(); text = was.decode('utf-8').replace('\r\n', '\n')
    if where is None: new = '\n'.join(ways) + '\n' + text
    elif file == A: new = text.replace(f'[{where}]\n', f'[{where}]\n' + '\n'.join(ways) + '\n', 1)
    else: new = text.replace(where, where + ways[0], 1)
    assert new != text
    a = first(base, q); f.write_bytes(new.encode('utf-8'))
    try:
        b = first(lane, q)
        if a == b: print(f'{k:2} no steal: {q!r} keeps {a}', flush=True); continue
        steals += 1
        r = run(CODE, 'taken', '--tree', str(lane), '--against', str(base))
        lost = r.stdout.partition('\nLOST')[2].partition('\n\n')[0]
        part = lost.partition(f'"{q}"')[2].partition('\n  "')[0]
        other = f'"{q}"' in r.stdout and not part
        line = any(w.strip(', ')[:25] in part for w in ways)
        named += bool(part) and line
        print(f'{k:2} STEAL {a} -> {b}: {q!r}: ' + ('named with its line' if part and line else 'question named, line not' if part else 'told, not as lost' if other else 'NOT NAMED') + f', exit {r.returncode}', flush=True)
        if not (part and line): print('     ', (part or r.stdout[:600] + r.stderr[-300:]).strip()[:900])
    finally: f.write_bytes(was)
print(f'{named} named of {steals} steals; {len(P)} planted')
