"""After round eight: the mend of the last false "laid", in a copy: asked only where every file had been written, and in words that are true whoever's folder it is."""
import pathlib
B = pathlib.Path(r'G:\strehl-work\tb-review-stackrecipe\cut9\scripts\bench')
for f, a, b in ((B / 'withstack_lay.py', 'and gone and wrote and (there', 'and gone and wrote.keys() >= files.keys() and (there'),
                (B / 'withstack_look.py', "f'but not all in it is what was written: {told(wrong)}. Look at it' if wrong else f'whole:", "f'and it is not what was written: {told(wrong)}. Look at it' if wrong else f'and it is the recipe, whole:"),
                (B / 'withstack_look.py', "f'Windows called the last step refused, and it was done all the same. The recipe {at.name} is laid, {what}'", "f'The last step was called refused. A folder {at.name} lies there all the same, {what}'")):
    t = f.read_text('utf-8'); assert t.count(a) == 1, a; f.write_text(t.replace(a, b), 'utf-8', newline='\n')
