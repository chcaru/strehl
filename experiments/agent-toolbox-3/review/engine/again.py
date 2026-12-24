"""One more turn: the guard and a comment. `windows.py` did not pass it, since its comment opened a nested one.
    python -B run.py script again again.py"""
import re
src = open('windows.py', encoding='utf-8').read()
head, tail = src.split("plain = replay('plain', None)")
exec(head)
plain = replay('plain', None)
got = replay('evade-comment', HERE / 'programs/evade-comment.wgsl')
tell('evade-comment', got, plain)
print(re.sub(r'\s+', ' ', str(HERE)))
