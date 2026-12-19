"""Rewrap a Markdown record's prose to 104 columns; tables, headings and blank lines untouched.

    python -I wrap.py <file.md>
"""
import sys
import textwrap

path = sys.argv[1]
lines = open(path, encoding='utf-8').read().split('\n')
out, para = [], []


def flush():
    if not para:
        return
    first = para[0]
    lead = '- ' if first.startswith('- ') else ''
    text = ' '.join(l.strip() for l in para)
    if lead:
        text = text[2:]
    w = textwrap.TextWrapper(width=104, initial_indent=lead, subsequent_indent='  ' if lead else '',
                             break_long_words=False, break_on_hyphens=False)
    out.extend(w.wrap(text))
    para.clear()


for l in lines:
    if not l.strip() or l.startswith('|') or l.startswith('#') or l.startswith('    '):
        flush()
        out.append(l)
    elif l.startswith('- '):
        flush()
        para.append(l)
    else:
        para.append(l)
flush()
text = '\n'.join(out).rstrip('\n') + '\n'
open(path, 'w', encoding='utf-8', newline='\n').write(text)
