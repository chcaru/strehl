"""Second delta review: the smallest changes that make the review's failing tests pass, tried in a scratch
copy only. It shows the shape of a fix; it is not a patch to be merged as it stands.

    python -I review3-suggested-fix.py COPY
"""
import os, sys
W = os.path.join(sys.argv[1], 'crates', 'strehl-capture', 'src', 'worker.rs')
t = open(W, encoding='utf-8', newline='').read().replace('\r\n', '\n')
def sub(old, new):
    global t
    assert t.count(old) == 1, (t.count(old), old)
    t = t.replace(old, new)
# D1: a refused owed cut gets a time, camera connected or not.
sub("v.camera_refused_off |= device == Outlet::Camera && camera.is_some();",
    "v.camera_refused_off |= device == Outlet::Camera;")
# D2: a disconnect after a fault does not take the switch-off back.
sub("    if takes || drops && v.failure.is_none() {\n        v.camera_off = None;\n        v.camera_refused_off = false;\n",
    "    if takes || drops && v.failure.is_none() {\n        v.camera_off = None;\n"
    "        v.camera_refused_off = matches!(action, Action::Disconnect)\n"
    "            && (v.failure.is_some() || v.camera_refused_off);\n")
# D3: words about a camera left on go when it is off, or in hand again.
sub("        v.cut_decided = false;\n        let Some(error) = v.failure.clone() else {",
    "        v.cut_decided = false;\n"
    "        if v.power_error.as_deref().is_some_and(|w| w.starts_with(\"The camera was not switched off\")) {\n"
    "            v.power_error = None;\n        }\n"
    "        let Some(error) = v.failure.clone() else {")
sub("    if drops && !off {\n        v.standby_kept = false;\n    }\n",
    "    if drops && !off {\n        v.standby_kept = false;\n    }\n"
    "    if takes && v.power_error.as_deref() == Some(CUT_GIVEN_UP) {\n        v.power_error = None;\n    }\n")
open(W, 'w', encoding='utf-8', newline='\n').write(t)
print('fix shape in place')

# D3 (c): the switch-off is said without a failure too.
t = open(W, encoding='utf-8').read()
sub("        let Some(error) = v.failure.clone() else {\n            return;\n        };\n        let when = waited",
    "        let Some(error) = v.failure.clone() else {\n"
    "            v.message = format!(\"Strehl switched the camera off.{how}\");\n"
    "            return;\n        };\n        let when = waited")
open(W, 'w', encoding='utf-8', newline='\n').write(t)
# D2's words: RAWs held on the Pi are said without a failure too.
W = W.replace('worker.rs', 'session.rs')
t = open(W, encoding='utf-8', newline='').read().replace('\r\n', '\n')
sub("        let held = storage[\"held_raws\"].as_u64().unwrap_or(0);\n", "")
sub("        let power = self.worker.power.as_ref().map(|rig| {\n",
    "        let held = storage[\"held_raws\"].as_u64().unwrap_or(0);\n"
    "        let power = self.worker.power.as_ref().map(|rig| {\n")
sub("            if s.failure.is_none() && s.camera_off.is_some() {\n"
    "                error.extend(crate::worker::standing_words(&s, true, 0));\n",
    "            if s.failure.is_none() && !s.phase.active() {\n"
    "                error.extend(crate::worker::standing_words(&s, true, held));\n")
open(W, 'w', encoding='utf-8', newline='\n').write(t)
print('words in place')
