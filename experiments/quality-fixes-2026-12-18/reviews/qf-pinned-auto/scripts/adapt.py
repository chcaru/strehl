"""Copies the lane's run.py into the review's scratch with the review's paths, ticket and lock names."""
import pathlib

src = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-review-pinned-auto\experiments\quality-fixes-2026-12-18'
                   r'\qf-pinned-auto\scripts\run.py')
dst = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-pinned-auto\scripts\run.py')
t = src.read_text(encoding='utf-8')
t = t.replace('C:/strehl-scratch/impl/qf-pinned-auto', 'C:/strehl-scratch/impl/qf-review-pinned-auto')
t = t.replace(r'C:\strehl-scratch\impl\wt\qf-pinned-auto', r'C:\strehl-scratch\impl\wt\qf-review-pinned-auto')
t = t.replace("'%s-qf-pinned-auto.txt'", "'%s-qf-review-pinned-auto.txt'")
t = t.replace("'qf-pinned-auto %s\\n'", "'qf-review-pinned-auto %s\\n'")
t = t.replace("'qf-pinned-auto %s %s\\n'", "'qf-review-pinned-auto %s %s\\n'")
t = '"""Review copy (qf-review-pinned-auto) of the lane\'s run.py; paths and ticket renamed."""\n' + t
t = t.replace('`<UTC time>-qf-pinned-auto.txt`', '`<UTC time>-qf-review-pinned-auto.txt`')
assert "'%s-qf-pinned-auto.txt'" not in t
assert "'qf-pinned-auto %s" not in t
assert 'impl/qf-pinned-auto' not in t and r'wt\qf-pinned-auto' not in t
dst.write_text(t, encoding='utf-8')
print('written', dst)
