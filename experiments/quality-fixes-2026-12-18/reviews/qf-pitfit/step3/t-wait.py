"""`wait_for_room` of whole.py by itself, with made numbers for the two rooms."""
import ast, time as T
src = open('../tree/experiments/quality-fixes-2026-12-18/qf-pitfit/whole.py', encoding='utf-8').read(); f = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'wait_for_room')
seq = [(30, 50), (30, 50), (45, 47), (30, 47), (45, 45), (45, 50.2)]; i = [0]; now = [0.]
class R:
    @staticmethod
    def available(): return seq[i[0]][1]
class Tm:
    strftime = staticmethod(lambda f: '--'); time = staticmethod(lambda: now[0] + 1000)
    @staticmethod
    def sleep(s): i[0] += 1; now[0] += s
for which in ('beetle', 'scarab'):
    i[0] = 0; ns = dict(commit_room=lambda: seq[i[0]][0], render=R, ROOM=40, FREE={'scarab': 45, 'beetle': 50}, time=Tm); exec(ast.get_source_segment(src, f), ns); ns['wait_for_room'](which); print(which, 'let go at step', i[0], seq[i[0]])
