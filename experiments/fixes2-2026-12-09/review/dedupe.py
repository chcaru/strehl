from collections import Counter

rows = {}
for line in open('outline_survey.txt', encoding='utf-8'):
    if ' core ' not in line:
        continue
    f = line.split()
    key = f[0]
    if key.startswith('\\\\?\\'):
        key = key[4:]
    rows[key] = f
print('unique captures with an outline', len(rows))
print(Counter(f[8] for f in rows.values()))
print(Counter((('setup-page' if 'setup-page' in k else 'top-level'), f[8]) for k, f in rows.items()))
print('top-level outside:', sorted(int(f[6]) for k, f in rows.items() if f[6] != 'None' and 'setup-page' not in k))
print('setup-page outside:', sorted(int(f[6]) for k, f in rows.items() if f[6] != 'None' and 'setup-page' in k))
