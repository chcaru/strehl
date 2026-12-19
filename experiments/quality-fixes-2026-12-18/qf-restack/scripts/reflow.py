"""Reflow Markdown/plain paragraphs and bullet items to a width, leaving tables, headings and code alone.

    python -I reflow.py <file> <width>
"""
import sys
import textwrap

path, width = sys.argv[1], int(sys.argv[2])
lines = open(path, encoding='utf-8').read().split('\n')
out, block = [], []


def flush():
    if not block:
        return
    first = block[0]
    stripped = first.lstrip()
    lead = first[:len(first) - len(stripped)]
    if stripped.startswith('- '):
        init, sub = lead + '- ', lead + '  '
        text = ' '.join([stripped[2:]] + [b.strip() for b in block[1:]])
    else:
        sub_lead = block[1][:len(block[1]) - len(block[1].lstrip())] if len(block) > 1 else lead
        init, sub = lead, sub_lead
        text = ' '.join(b.strip() for b in block)
    out.extend(textwrap.wrap(text, width=width, initial_indent=init, subsequent_indent=sub,
                             break_long_words=False, break_on_hyphens=False))
    block.clear()


for ln in lines:
    s = ln.strip()
    special = (not s or s.startswith(('#', '|', '```')))
    starts_item = ln.lstrip().startswith('- ') or (ln and not ln.startswith(' ') and block
                                                   and not block[0].startswith(' ') and False)
    if special:
        flush()
        out.append(ln)
    elif starts_item:
        flush()
        block.append(ln)
    elif ln and not ln.startswith(' ') and block and block[0].lstrip().startswith('- '):
        flush()
        block.append(ln)
    elif ln and not ln.startswith(' ') and ':' in ln.split(' ', 1)[0] and block:
        # a caption line "name.png: ..." starts a new block
        flush()
        block.append(ln)
    else:
        block.append(ln)
flush()
text = '\n'.join(out).rstrip('\n') + '\n'
open(path, 'w', encoding='utf-8', newline='\n').write(text)
