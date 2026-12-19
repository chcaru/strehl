"""qf-restack: what changed in the owner's catalogue between two copies of projects.json, read by meaning: an
entry of the old copy counts as unchanged when every field it had has the same value in the new copy (fields a
newer build adds to every entry are reported once, not as changes). Prints entries added, removed or changed.

    python -I catalogdiff.py <old.json> <new.json>
"""
import json
import sys

a = json.load(open(sys.argv[1], encoding='utf-8'))
b = json.load(open(sys.argv[2], encoding='utf-8'))


def sub(old, new):
    if isinstance(old, dict) and isinstance(new, dict):
        return all(k in new and sub(v, new[k]) for k, v in old.items())
    if isinstance(old, list) and isinstance(new, list):
        return len(old) == len(new) and all(sub(x, y) for x, y in zip(old, new))
    if isinstance(old, float) or isinstance(new, float):
        try:
            return abs(float(old) - float(new)) <= 1e-6 * max(1.0, abs(float(old)))
        except (TypeError, ValueError):
            return False
    return old == new


KEYS = {'runs': 'directory', 'nodes': 'id', 'photo_versions': 'id', 'photo_exports': 'id'}
added_fields = set()
for k in sorted(set(a) | set(b)):
    if k in KEYS:
        ka = {x[KEYS[k]]: x for x in a.get(k, [])}
        kb = {x[KEYS[k]]: x for x in b.get(k, [])}
        for key in sorted(set(kb) - set(ka), key=str):
            print('%s ADDED %s' % (k, json.dumps(kb[key])[:400]))
        for key in sorted(set(ka) - set(kb), key=str):
            print('%s REMOVED %s' % (k, str(key)[:200]))
        for key in sorted(set(ka) & set(kb), key=str):
            if not sub(ka[key], kb[key]):
                diffs = [f for f in ka[key] if not sub(ka[key][f], kb[key].get(f))]
                print('%s CHANGED %s fields %s' % (k, str(key)[:120], diffs))
                for f in diffs:
                    print('    %s: %s -> %s' % (f, json.dumps(ka[key][f])[:300], json.dumps(kb[key].get(f))[:300]))
            added_fields |= {'%s.%s' % (k, f) for f in kb[key] if f not in ka[key]}
    elif not sub(a.get(k), b.get(k)):
        print('%s: %s -> %s' % (k, json.dumps(a.get(k))[:200], json.dumps(b.get(k))[:200]))
print('fields the newer form adds:', sorted(added_fields))
