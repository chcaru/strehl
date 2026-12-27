"""Six fresh wordings of the two queries that failed, written before any was tried."""
from rev import *
import bench, io, contextlib, re
for q, want in (('does this setting make any difference at all', 'arms'), ('did toggling the option do something', 'arms'), ('is this switch without effect here', 'arms'),
                ('is the fused image blurrier than a source frame', 'drawing'), ('has the stack lost crispness against the originals', 'drawing'), ('is the merge less crisp than the shots', 'drawing')):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): bench.help(q)
    names = re.findall(r'(?m)^  (\w+) \(', o.getvalue()); print('yes' if want in names else 'NO ', q, '| wants', want, '| gave', names)
