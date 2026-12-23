"""Cuts the shared part of the substrate probe (the frame, the finish, the rules) out of its main.rs, so that both ways of keeping planes are judged by one and the same fold.
python -B make-main.py   writes src/shared.rs. Nothing in it is typed by hand."""
import pathlib
here = pathlib.Path(__file__).parent
src = (here / '../../substrate/probe/src/main.rs').resolve().read_text(encoding='utf-8')
start, end = src.index('use rayon::prelude::*;'), src.index('fn main() {')
s = src[start:end]
for gone in ('mod fan;\n', 'mod skyline;\n'):
    s = s.replace(gone, '')
(here / 'src/shared.rs').write_text('// Cut from ../../../substrate/probe/src/main.rs by make-main.py. Do not edit.\n' + s, encoding='utf-8', newline='\n')
