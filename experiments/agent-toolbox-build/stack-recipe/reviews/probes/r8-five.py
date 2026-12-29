"""Round eight: the five small mends, by what is there now and by what is gone."""
import pathlib, re
W = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe'); B = W / 'scripts/bench'; flat = lambda f: ' '.join(f.read_text('utf-8').split())
c, m, y, t = flat(B / 'withstack.py'), flat(B / 'withstack_make.py'), flat(B / 'withstack_lay.py'), flat(W / 'scripts/test-bench-withstack.py')
for what, yes, no, where in (('clear_home on endings', 'So a picture without an ending goes too', 'A list or a text, no picture', c), ('unpacked shot', 'Packed again it is the shot that was kept', 'pack it again', m),
                             ('end of the test', 'left by this test, with', "print(f'left for you to delete", t), ('own TEMP of the test', "os.environ['TEMP'] = os.environ['TMP']", 'no such old line', t), ('the wrong word after a done rename', 'look.laid(part, at, wrote)', 'no such old line', y)):
    print(f'{what:<38} new words there: {yes in where}; old words gone: {no not in where}')
