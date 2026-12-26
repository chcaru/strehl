"""Round 4's arms for the scripts of `qf-glintrule` (its fin.py with other folders and arms). See run.py."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib as _p

_at = [p for p in (_p.Path(__file__).resolve().parents[2] / 'qf-glintrule', _p.Path('C:/strehl-scratch/impl/wt/qf-glintrule/experiments/quality-fixes-2026-12-18/qf-glintrule')) if (p / 'fin.py').exists()][0]
_here, __file__ = __file__, str(_at / 'fin.py')
_t = (_at / 'fin.py').read_text(encoding='utf-8')
for _a, _b in (("ME = pathlib.Path('G:/strehl-work/qf-glintrule')", "ME = pathlib.Path('G:/strehl-work/qf-joinblack/round4')"),
               ("ME / 'bin/strehl-g1.exe'", "ME.parent / 'bin/strehl-r5.exe'"),
               ("NAMES = {'today': {}, 'today, guard': SPARE, 'rule': ONE, 'rule, guard': ONE | SPARE, 'rule, no layer': ONE | OFF}",
                "BOUND, ROOM, UNTIED = ({'STREHL_PYRAMID_ONE_EXPOSURE': v} for v in ('bounded', 'room', 'untied'))\nNAMES = {'today': {}, 'rule': ONE, 'rule, no layer': ONE | OFF, 'bounded': BOUND, 'bounded, no layer': BOUND | OFF, 'room': ROOM, 'room, no layer': ROOM | OFF, 'untied': UNTIED, 'untied, no layer': UNTIED | OFF}")):
    assert _t.count(_a) == 1, _a
    _t = _t.replace(_a, _b)
exec(compile(_t, __file__, 'exec'))
__file__ = _here
OLD = pathlib.Path('G:/strehl-work/qf-glintrule/fin')                             # its arrays, read only
THEIRS = pathlib.Path('G:/strehl-work/qf-review-joinblack/r5/fin')               # the reviewer's arm of the rule with room, read only
