"""Print one capture_buffered event and one receipt of a run folder (read only), keys shortened."""
import json
import sys

folder = sys.argv[1]
with open(folder + '/events.jsonl', encoding='utf-8') as f:
    kinds = {}
    shown = False
    for line in f:
        e = json.loads(line)
        kinds[e.get('event')] = kinds.get(e.get('event'), 0) + 1
        if e.get('event') == 'capture_buffered' and not shown:
            print(json.dumps(e, indent=1)[:2500])
            shown = True
print(kinds)
with open(folder + '/transfer-receipts.jsonl', encoding='utf-8') as f:
    for i, line in enumerate(f):
        r = json.loads(line)
        if str(r.get('logical_name', '')).endswith('.ARW'):
            print(json.dumps(r)[:800])
            break
