"""Resolve the g1 merge (diff3 markers): host files keep both sides (ours then theirs);
the desktop callers take g1's side (the refusal now lives in OwnRun::observe)."""
import re
import sys

root = sys.argv[1]
pat = re.compile(r'<<<<<<< ours\r?\n(.*?)\|\|\|\|\|\|\| base\r?\n(.*?)=======\r?\n(.*?)>>>>>>> theirs\r?\n', re.S)


def resolve(rel, join):
    path = root + '/' + rel
    text = open(path, encoding='utf-8', newline='').read()
    n = len(pat.findall(text))
    text = pat.sub(lambda m: join(m.group(1), m.group(3)), text)
    assert '<<<<<<<' not in text and '>>>>>>>' not in text and '|||||||' not in text, rel
    open(path, 'w', encoding='utf-8', newline='').write(text)
    print(rel, n, 'hunks')


both = lambda a, b: a + b
theirs = lambda a, b: b
resolve('crates/strehl-capture/src/session.rs', both)
resolve('crates/strehl-capture/src/worker.rs', both)
for f in ('capture-guide-frames.rs', 'capture-proof-picture.rs', 'capture-test-shot.rs', 'capture-workspace.rs'):
    resolve('crates/strehl-ui/src/' + f, theirs)
