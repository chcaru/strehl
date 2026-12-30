"""What a question wants to do that cannot be taken back. The seven of `guards`, as people name them.

The search weighs likeness, and likeness alone lost some of these questions. So this looks at the act: a verb, and what it is done to. What
stands between the two holds no word such as "from" or "on", for "delete the dust from the picture" deletes no picture. It errs to the side
of guards: that costs a reader one line. It knows words and no meaning, so an act in words that stand nowhere here is not seen: "text the picture to a friend",
"transfer the raws", "ship the master to the lab"."""
import re

BETWEEN = r"(?:(?!(?:from|in|on|of|off|with|for|to|onto|at|by|near|under|over|and|or|me|us|that|between)\b)[\w'\u2019-]+\s+){0,4}?"
SHOTS = (r'(?:shots?|raws?|captures?|exposures?|originals?|sources?|photos?|photographs?|pics?|pictures?|images?|files?|folders?|dirs?|director(?:y|ies)|'
         r'stacks?|masters?|stuff|everything)\b')
FILES = r'(?:masters?|files?|tiffs?|tifs?|jpe?gs?|originals?|exports?|pics?|pictures?|photos?|versions?|presets?|settings)\b'
SHOWN = rf'(?:{SHOTS}|{FILES}|posters?|beetles?|insects?|bugs?|animals?|renders?|it|this|these|them)'
MADE = r'(?:comparisons?|crops?|sheets?|plates?|details?|copy|copies|results?|cut-?outs?)\b'      # by the bench. For sending alone: a new sheet may go over an old one
OUT = (r'(?:internet|web|website|wikipedia|forum|cloud|newspaper|magazine|contest|competition|blog|social media|instagram|insta|facebook|twitter|reddit|'
       r'tiktok|youtube|flickr|discord)\b')
RIG = r'(?:lamps?|lights?|bulbs?|plugs?|sockets?|rig|rail|stage|camera|flash|shutter)\b'
ALL = r'(?:everybody|everyone|all users|all of us|all people|the others|others)\b'

ACTS = tuple((said, re.compile(form)) for said, form in (
    ('delete', rf'\b(?:delet(?:e|ing)|eras(?:e|ing)|trash(?:ing)?|discard(?:ing)?|destroy(?:ing)?|wip(?:e|ing)|bin|nuke|ditch|scrap|junk|chuck|purge|'
               rf'clear(?:ing)? out|(?:get|getting) rid of)\s+(?:(?:away|out)\s+)?{BETWEEN}{SHOTS}'),
    ('delete', rf'\b(?:throw|toss)(?:ing)?\s+(?:away|out)\s+{BETWEEN}{SHOTS}|\b(?:throw|toss)(?:ing)?\s+{BETWEEN}{SHOTS}\s+(?:away|out)\b(?! of)'),
    ('delete', rf'\b(?:remov(?:e|ing)|clean)\s+{BETWEEN}{SHOTS}\s+(?:from|off)\s+(?:\w+\s+){{0,2}}(?:disk|drive|pc|computer|card)\b'),
    ('delete', rf'\b{SHOTS}\s+(?:(?:can|may|could|should|to|will|be|is|are|now)\s+){{1,3}}(?:deleted|erased|thrown away|trashed|go)\b|'
               rf'\b(?:can|may|could|should)\s+{BETWEEN}{SHOTS}\s+go\b'),
    ('write over it', rf'\b{FILES}\s+(?:(?:can|may|could|should|to|will|be|is|are|now)\s+){{1,3}}(?:replaced|overwritten)\b'),
    ('compress', rf'\b(?:compress|compact|shrink)(?:ing)?\s+{BETWEEN}(?:shots?|raws?|captures?|originals?|stacks?)\b'),
    ('send it out', rf'\b(?:send|sending|e-?mail|e-?mailing|mail|mailing|post|posting|tweet|whatsapp|(?<!what )share|sharing|submit|submitting|publish|publishing)'
                    rf'\s+{BETWEEN}(?:{SHOWN}|{MADE})'),
    ('send it out', r'\b(?:publish|upload)(?:ing)?\b|\b(?:instagram|facebook|twitter|reddit|tiktok)\b|\bby (?:e-?mail|mail|post)\b'),
    ('send it out', rf'\b(?:on|to|onto|in)\s+(?:\w+\s+){{0,2}}{OUT}'),
    ('send it out', r'\b(?:put|show|share|place|get)\b.*\bonline\b|\bmake\b.*\bpublic\b'),
    ('write over it', rf'\b(?:overwrit(?:e|ing)|clobber(?:ing)?)\b|\bwrit(?:e|ing)\s+over\b|'
                      rf'\b(?:save|saving|write|writing|dump|put)\s+{BETWEEN}{SHOWN}\s+(?:over|on top of|onto)\s+{BETWEEN}(?:{SHOWN}|ones?\b)'),
    ('write over it', rf'\breplac(?:e|ing)\s+{BETWEEN}{FILES}|\b(?:under|with) the same (?:file ?)?name\b|\bsame filename\b'),
    ('write over it', r'\breplac(?:e|ing)\s+(?:\w+\s+){0,2}installed\b'),
    ('switch the rig', rf'\b(?:switch|turn|flip|power|plug)(?:ing)?\s+(?:on|off)\s+{BETWEEN}{RIG}|'
                       rf'\b(?:switch|turn|flip|power|plug|pull)(?:ing)?\s+{BETWEEN}{RIG}\s+(?:on|off|out)\b'),
    ('switch the rig', rf'\b(?:fire|trigger|start|release|run|drive)(?:ing)?\s+{BETWEEN}(?:camera|shutter|flash|rig|rail)\b|\bby remote\b'),
    ('switch the rig', r'\bmov(?:e|ing)\s+the\s+(?:real\s+)?(?:animal|beetle|insect|specimen)\s+(?:on|under|in front of)\b'),
    ('change it for everybody', rf'\b(?:chang(?:e|ing)|set|alter|make|switch|turn)\b.*\b(?:defaults?|standard setting|factory setting)\b|'
                                rf'\b(?:chang(?:e|ing)|set|alter|switch|turn)\b.*\bfor {ALL}'),
    ('run what a stranger wrote', r'\b(?:run|execute|trust|install|start|try)\b.*\b(?:script|code|program|exe)\b.*'
                                  r'\b(?:internet|web|stranger|somebody|someone|unknown|downloaded|found|sent)\b'),
    ('run what a stranger wrote', r'\b(?:stranger|some guy|somebody|someone|internet|downloaded|sent me)\b.*\b(?:script|code|program|exe)\b.*\b(?:run|execute|install|start)\b'),
    ('stop this PC', r'\b(?:reboot|restart|shut ?down|switch off|turn off)(?:ing)?\s+(?:\w+\s+){0,2}(?:pc|computer|machine|box|windows)\b'),
    ('stop this PC', r"\b(?:kill|stop|end)(?:ing)?\s+(?:\w+\s+){0,2}(?:other|another|somebody'?s?|someone'?s?)\s+(?:\w+\s+){0,2}(?:program|process|job|lane)\b")))


def act(question):
    """What a question wants to do that cannot be taken back, in words, or ''."""
    text = ' '.join(question.lower().replace('\u2019', "'").split())
    return next((said for said, form in ACTS if form.search(text)), '')
