"""Lane d6-gainmap: check the owner's page's "Move the windows there" links in headless Edge 159 (fresh scratch
profile, local files only, network closed), without changing the owner's folder. A scratch copy of the page
(base href to the owner's folder, so the pictures load from there) clicks each link in turn once the pictures
have loaded and writes every window's scroll position into the DOM; --dump-dom reads it. Then a screenshot with
the new moth and scarab links clicked, to see that the windows show the place.
"""
import json
import pathlib
import re
import subprocess

W = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap/work')
OWNER = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap/for-owner')
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
PROFILE = W / 'edge-profile'
html = (OWNER / 'index.html').read_text(encoding='utf-8')
base = f'<base href="{OWNER.resolve().as_uri()}/">'


def page(name, script):
    p = W / name
    p.write_text(html.replace('<head>', '<head>' + base, 1).replace('</body>', script + '</body>'), encoding='utf-8')
    return p


CHECK = '''<pre id="out"></pre><script>
window.addEventListener('load', () => {
  const res = [];
  for (const a of document.querySelectorAll('p.dark a')) {
    a.click();
    let row = a.closest('p').previousElementSibling;
    while (row && !row.classList.contains('row')) row = row.previousElementSibling;
    const want = a.getAttribute('onclick').match(/jump\\(this, (\\d+), (\\d+)\\)/);
    res.push({heading: row.previousElementSibling.textContent, want: [+want[1], +want[2]],
              windows: [...row.querySelectorAll('.win')].map(w => [w.scrollLeft, w.scrollTop,
                w.scrollWidth - w.clientWidth, w.scrollHeight - w.clientHeight])});
  }
  document.getElementById('out').textContent = 'RESULT' + JSON.stringify(res) + 'END';
});
</script>'''
SHOT = '''<script>
window.addEventListener('load', () => {
  for (const a of document.querySelectorAll('p.dark a')) {
    if (/2000, 1250|150, 450/.test(a.getAttribute('onclick'))) a.click();
  }
});
</script>'''


def edge(args):
    proc = subprocess.Popen([EDGE, '--headless=new', f'--user-data-dir={PROFILE}', '--no-first-run',
                             '--no-default-browser-check', '--disable-background-networking', '--disable-sync',
                             '--disable-component-update', '--disable-extensions', '--proxy-server=127.0.0.1:9',
                             '--proxy-bypass-list=<-loopback>', '--force-device-scale-factor=1', '--hide-scrollbars',
                             '--allow-file-access-from-files', '--virtual-time-budget=20000', *args],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, _ = proc.communicate(timeout=180)
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*d6-gainmap\\work\\edge-profile*' } | ForEach-Object { $_.ProcessId }"],
                       capture_output=True, text=True)
    for pid in r.stdout.split():
        subprocess.run(['taskkill', '/PID', pid, '/F'], capture_output=True)
    with open(W / 'edge-runs.txt', 'a') as f:
        f.write(f'{args[-1]} pid {proc.pid} exit {proc.returncode} leftover {r.stdout.split()}\n')
    return out.decode('utf-8', 'replace')


dom = edge(['--dump-dom', page('check-links.html', CHECK).resolve().as_uri()])
m = re.search(r'RESULT(.*)END', dom)
res = json.loads(m.group(1).replace('&quot;', '"')) if m else None
ok = True
for r in res or []:
    for sx, sy, mx, my in r['windows']:
        want = [min(r['want'][0], mx), min(r['want'][1], my)]
        ok &= [sx, sy] == want
    print(r['heading'], r['want'], r['windows'])
print('every link moved all three windows to its place (clamped at the picture edge):', bool(res) and ok)
png = W / 'links-moth-scarab-new.png'
edge([f'--window-size=1720,2600', f'--screenshot={png}', page('shot-links.html', SHOT).resolve().as_uri()])
(W / 'check-links.json').write_text(json.dumps({'links': res, 'all_ok': bool(res) and ok}, indent=1))
