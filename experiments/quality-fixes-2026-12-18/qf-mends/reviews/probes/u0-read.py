"""The blind deck of the file with both changes: the answers of blind-answers-both.txt filed and counted, in a copy of the deck in the reviewer's scratch."""
from base import *
from bench import judge
a = {int(l.split()[0]): l.split()[1] for l in (pathlib.Path(__file__).parents[1] / 'blind-answers-both.txt').read_text('utf-8').splitlines()}
print(judge(str(R / 'deck3')).read(a, by='the independent reviewer', before=1))
r = json.loads((R / 'deck3/record.json').read_text('utf-8')); k = r['key']; print({q: (v if not isinstance(v, (list, dict)) else type(v).__name__ + str(len(v))) for q, v in k.items()}); c = k.get('cards'); print(json.dumps(c[:2] if isinstance(c, list) else c, default=str)[:900])
