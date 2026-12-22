"""qf-review-closeupp0: build one arm (a thinned, cut or single-shot cut) of a capture as a product-form folder of copies.

    python -I mkarm.py <capture> <out dir> [keep=K] [first=P] [lo=F] [hi=F] [grid=G:F0] [shutter=S] [single=1]
                       [groups=keep|none] [rungs=N]

After tiled-step0's arm.py (itself from the rig lanes): a plane retaken keeps every group in the capture's own event
order, so the engine chooses as it does for the product. Added here:
  lo, hi      keep focus targets inside lo..hi
  grid=G:F0   keep targets with (target - F0) %% G == 0 (a survey's sweep without its dense cluster)
  shutter=S   keep groups at this shutter code only (a survey shoots two)
  single=1    member 1 of each plane's LAST base group only, as a single-shot capture (what the alignment reads)
  rungs=N     keep highlight groups on every Nth plane that has them, counting from the first
keep and first count planes AFTER those cuts (1-based). RAWs are copied, never linked. Nothing is written into the
capture. Every copy is checked by size; the archive carries its own checksum, which the engine verifies.
"""
import copy
import json
import pathlib
import shutil
import sys


def set_single(x):
    """Every shot count in an event or manifest becomes 1."""
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ('pixel_shift_shots', 'members') and isinstance(v, int):
                x[k] = 1
            elif k == 'pixel_shift_options':
                continue
            else:
                set_single(v)
    elif isinstance(x, list):
        for v in x:
            set_single(v)


def main(capture, out, *opts):
    o = dict(kv.split('=', 1) for kv in opts)
    keep, first = int(o.get('keep', 1)), int(o.get('first', 1))
    lo, hi = float(o.get('lo', -1e9)), float(o.get('hi', 1e9))
    grid = [int(v) for v in o['grid'].split(':')] if 'grid' in o else None
    shutter = int(o['shutter']) if 'shutter' in o else None
    single = o.get('single') == '1'
    groups = 'none' if single else o.get('groups', 'keep')
    folder, out = pathlib.Path(capture), pathlib.Path(out)
    assert 'StrehlCaptures' not in str(out) and str(out).lower().startswith('c:\\strehl-scratch\\impl\\qf-review-closeupp0'), out
    ev = [json.loads(x) for x in open(folder / 'events.jsonl', encoding='utf-8')]
    ev = [e for e in ev if e['event'] == 'capture_buffered']
    if shutter is not None:
        ev = [e for e in ev if e['data']['exposure']['shutter'] == shutter]
    RUNG = 851978
    if o.get('asbase') == 'rung':       # review: the 1.3 s groups stand in for the base groups
        ev = [e for e in ev if e['data'].get('tier', 'base') == 'base' or e['data']['exposure']['shutter'] == RUNG]
        tgt = {e['data']['ordinal']: e['data']['target'] for e in ev if e['data'].get('tier', 'base') == 'base'}
        ev = [copy.deepcopy(e) for e in ev if e['data'].get('tier', 'base') != 'base']
        for e in ev:
            print('tier fields', {k: v for k, v in e['data'].items() if k not in ('response', 'exposure')}) if e is ev[0] else None
            for k in ('tier', 'tier_index', 'rung', 'reaction'):
                e['data'].pop(k, None)
            e['data'].setdefault('target', tgt[e['data']['ordinal']])
            e['data']['tier'] = 'base'
            for f in e['data']['response']['files']:
                f['tier'] = 'base'
    planned = {}
    for e in ev:
        if e['data'].get('tier', 'base') == 'base':
            planned.setdefault(e['data']['ordinal'], e['data']['target'])
    ords = [k for k in sorted(planned) if lo <= planned[k] <= hi
            and (grid is None or (planned[k] - grid[1]) % grid[0] == 0)]
    if o.get('rungplanes') == '1':       # review: only the planes that also hold a group at rung shutter
        have = {e['data']['ordinal'] for e in ev if e['data'].get('tier', 'base') != 'base' and e['data']['exposure']['shutter'] == RUNG}
        ords = [k for k in ords if k in have]
    seen, uniq = set(), []
    for k in ords:                      # one plane a target
        if planned[k] not in seen:
            seen.add(planned[k])
            uniq.append(k)
    kept = uniq[first - 1::keep]
    renum = {k: i for i, k in enumerate(kept)}
    with_rungs = sorted({e['data']['ordinal'] for e in ev if e['data'].get('tier', 'base') != 'base'} & set(kept))
    allowed = set(with_rungs[::int(o.get('rungs', 1))])
    last_base = {}
    for n, e in enumerate(ev):
        if e['data'].get('tier', 'base') == 'base' and e['data']['ordinal'] in renum:
            last_base[e['data']['ordinal']] = n
    MI = min(f['member_index'] for e in ev for f in e['data']['response']['files'])
    out.mkdir(parents=True, exist_ok=False)
    seq, new, receipts, src_of, rungs = 0, [], [], [], []
    order = sorted(range(len(ev)), key=lambda n: (renum.get(ev[n]['data']['ordinal'], 1 << 30), n)) if single else range(len(ev))
    for n in order:
        e = ev[n]
        d0 = e['data']
        if d0['ordinal'] not in renum:
            continue
        tier = d0.get('tier', 'base')
        if tier != 'base' and (groups == 'none' or d0['ordinal'] not in allowed):
            continue
        if single and last_base[d0['ordinal']] != n:
            continue
        e = copy.deepcopy(e)
        d = e['data']
        d['ordinal'] = renum[d0['ordinal']]
        files = sorted(d['response']['files'], key=lambda f: f['member_index'])
        if single:
            files = files[int(o.get('member', 1)) - 1:][:1]
            files[0]['member_index'] = MI
            set_single(e)
        for f in files:
            seq += 1
            name = 'frame-%06d.ARW' % seq
            src = folder / (f['name'] + '.straw')
            shutil.copyfile(src, out / (name + '.straw'))
            assert (out / (name + '.straw')).stat().st_size == src.stat().st_size
            src_of.append((name, f['name'], d['target']))
            f['name'], f['plane'] = name, d['ordinal'] + 1
            receipts.append({'durable': True, 'ok': True, 'logical_name': name, 'sha256': f['sha256']})
        if tier != 'base':
            rungs.append(d['ordinal'])
        d['response']['files'] = files
        new.append(e)
    targets = [planned[k] for k in kept]
    m = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    if single:
        set_single(m)
    m['capture_kind'] = 'plan'
    m['plan'].update(start=targets[0], end=targets[-1])
    if len(targets) > 1:
        m['plan']['step'] = abs(targets[1] - targets[0])
    if not rungs:
        m['plan'].pop('highlight', None)
    elif len(set(rungs)) > 1:
        r = sorted(set(rungs))
        m['plan']['highlight']['every'] = r[1] - r[0]
    m['focus_positions'], m['planned_planes'], m['planned_raws'] = targets, len(targets), seq
    (out / 'manifest.json').write_text(json.dumps(m, indent=1) + '\n', encoding='utf-8')
    with open(out / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        fh.writelines(json.dumps(e) + '\n' for e in new)
    with open(out / 'transfer-receipts.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        fh.writelines(json.dumps(r) + '\n' for r in receipts)
    rec = dict(capture=str(folder), opts=o, planes=len(targets), raws=seq, first_focus=targets[0],
               last_focus=targets[-1], steps=sorted({b - a for a, b in zip(targets, targets[1:])}),
               rung_planes=len(set(rungs)), files=src_of)
    (out.parent / (out.name + '.arm.json')).write_text(json.dumps(rec) + '\n')
    print('ARM', out.name, {k: v for k, v in rec.items() if k != 'files'}, flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
