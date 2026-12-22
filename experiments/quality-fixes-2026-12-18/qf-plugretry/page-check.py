"""qf-cameraoff: the phone page (`web/`) in a headless browser against states of the host.

    python page-check.py WEBDIR STATE.json OUTDIR

STATE.json is one `/api/state` answer of the crate's own session in the test
`the_state_says_when_the_camera_goes_off_and_what_is_held` (a stand-in rig). Every request is answered here;
nothing leaves the machine. Checks the box for `power.error`, `journal_unsent` as a waiting state and the
camera's switch-off time, each with its control.
"""
import copy, json, os, sys
from playwright.sync_api import sync_playwright
WEB, STATE, OUT = sys.argv[1:4]
base = json.load(open(STATE, encoding='utf-8'))
TYPES = {'.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8'}
current = {}
def answer(route):
    path = route.request.url.split('/', 3)[3].split('?')[0].split('#')[0]
    if path == 'api/state':
        return route.fulfill(status=200, content_type='application/json', body=json.dumps(current['state']))
    name = path or 'index.html'
    file = os.path.join(WEB, name)
    if '/' not in name and os.path.isfile(file):
        return route.fulfill(status=200, content_type=TYPES[os.path.splitext(name)[1]], body=open(file, encoding='utf-8').read())
    route.fulfill(status=404, body='')
def state(**change):
    s = copy.deepcopy(base)
    current['revision'] = current.get('revision', s['camera_revision']) + 1
    s['camera_revision'] = current['revision']
    for path, value in change.items():
        *way, last = path.split('__')
        at = s
        for key in way: at = at[key]
        at[last] = value
    current['state'] = s
failed = []
def check(name, ok, seen=''):
    print(('ok    ' if ok else 'FAILED'), name, seen)
    if not ok: failed.append(name)
ERROR = "The camera may still be on: its plug did not answer the switch-off; trying again every 15 s (stand-in)"
UNSENT = "the journal is not on the PC yet (stand-in)"
with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True)
    page = browser.new_page(viewport={'width': 412, 'height': 915})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route('**/*', answer)
    state(power__error=None)
    page.goto('http://strehl.test/#key=' + '0' * 48)
    page.wait_for_selector('#workspace:not([hidden])')
    box = page.locator('#power-warning')
    check('no box without power.error', not box.is_visible())
    shown = page.locator('#camera-error').inner_text()
    check('the failure with its time', 'stays on for 10 minutes' in shown and 'The camera goes off at ' in shown and 'do not switch the Pi off' in shown, shown)
    state(power__error=ERROR)
    page.wait_for_timeout(900)
    check('the box says power.error, unchanged', box.is_visible() and page.locator('#power-error').inner_text() == ERROR)
    top = page.evaluate("!!document.querySelector('#power-warning')&&document.querySelector('#power-warning').getBoundingClientRect().bottom <= document.querySelector('#workspace').getBoundingClientRect().top")
    check('it stands above the page body', top)
    page.screenshot(path=os.path.join(OUT, 'page-power.png'))
    page.wait_for_timeout(900)
    check('it stands while reported', box.is_visible())
    state(power__error=None)
    page.wait_for_timeout(900)
    check('it goes when cleared', not box.is_visible())
    state(power__error=ERROR, power__camera_off_in_s=None, failure=None)
    page.wait_for_timeout(900)
    check('without a failure and without a time: power.error alone', page.locator('#power-error').inner_text() == ERROR)
    state(power__error=ERROR, power__camera_off_in_s=300, failure=None)
    page.wait_for_timeout(900)
    shown = page.locator('#power-error').inner_text()
    check('without a failure the time stands with power.error', shown.startswith(ERROR + ' The camera goes off at '), shown)
    state(storage__state='saved', storage__message=UNSENT, failure=None, power__error=None)
    page.wait_for_timeout(900)
    check('control: another state does not say it', page.locator('#timer').text_content() != UNSENT)
    state(storage__state='journal_unsent', storage__message=UNSENT, failure=None, power__error=None)
    page.wait_for_timeout(900)
    check('journal_unsent says why', page.locator('#timer').text_content() == UNSENT and page.locator('#card').text_content() == 'Waiting for PC')
    check('no script error', not errors, str(errors))
    browser.close()
sys.exit(1 if failed else 0)
