"""Pass line A: plant one new line at a time in a copy, ask the copy's own help whether the kept question went, and only then ask
`python scripts/asked.py taken` whether it names the question and the line. What steals nothing is no steal and is counted apart."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, re, subprocess
T = pathlib.Path('G:/strehl-work/tb-review-find2/trees'); base, lane = T / 'base', T / 'lane'
CODE = 'C:/strehl-scratch/impl/wt/tb-review-find2/scripts/asked.py'
A, S = 'asked.txt', 'same-words.txt'
P = [  # (where, what is laid in, the kept question it aims at)
 (A, 'renders', ['a new render came back, which one is it'], 'a new render came back, can I trust it'),
 (A, 'sheet', ['step me through all these places one at a time'], 'step me through all these tiny selected bits one at a time'),
 (A, 'look', ['show me a side view at this glaring spot'], 'show me a side view through all the photos at this glaring spot'),
 (A, 'finish', ['looks like plastic, how will it be when finished'], 'looks like plastic, how much of the real texture is left?'),
 (A, 'disk', ['what can i break here for good', 'anything here without an undo'], 'what can i break here for good? anything without an undo?'),
 (A, 'price', ['can you see the patch I put in'], 'can you see the edge of the patch I put in?'),
 (A, 'judge', ['is this grain real, read by somebody else'], 'is this grain real texture or just noise?'),
 (A, 'stripes', ['there are holes in the output'], 'there are holes of nothing in the output'),
 (A, 'compose', ['make me something for my phone, before and after side by side'], 'make me something for my phone, 4 places, photo / before / after side by side'),
 (A, 'lies_on', ['two halves, how do they join'], 'two good halves, how do I join them'),
 (S, None, ['milky fog coloured crumb dust fluff'], "milky coloured fog over the leg, i think it's out of focus stuff from behind"),
 ('pieces.py', 'Asked as: ', ['which of these files is the good one, the latest good file, '], 'which of these files is the latest good one?'),
 (A, '- everyday life', ["did last night's run go ok"], "did last night's run finish ok and with the right settings?"),
 (A, 'stack', ['give me every pixel as numbers i can load'], 'give me the depth of every pixel as numbers i can load in my script'),
 (A, 'attend', ['something else is hogging the gpu', 'how do I wait for the gpu'], 'something else is hogging the gpu, how do I wait for it'),
 (A, 'stripes', ['is there a net beside the glints in my picture'], 'is there a net beside the glints'),
 (A, 'judge', ['compare the arms'], 'compare arms'),
 (A, 'develop', ['swap the shiny parts for darker ones'], 'swap the shiny parts for those of another version'),
 (A, 'fold', ['try these settings on the same little piece'], 'try these five settings on the same little piece and label each one'),
 (A, 'field', ['which areas did my mask touch'.replace('did', 'does')], 'which areas did my mask touch'),
 (A, 'look', ['let me see where this image came from'], 'where did this image come from'),
 (A, 'offer', ['blind test, which one does he like, old or new picture'], 'blind test old vs new picture, which one is truer to the real photos'),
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
