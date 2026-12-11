#!/bin/bash
# Review of lane linux: failure cases of the deploy, in alternate roots (WSL, as root). Touches nothing
# outside /tmp/strehl-rr-linux. usage: review-tests.sh <repo root>
# Each case prints PASS or FAIL against what a deploy must guarantee.
set -u
repo="$1"
W=/tmp/strehl-rr-linux
INST="$repo/tools/sony-control/pi-install.py"
DEPLOY="$repo/tools/sony-control/deploy-pi.py"
cleanup() { mountpoint -q "$W/fs" && umount "$W/fs"; rm -rf "$W"; }
cleanup; mkdir -p "$W"
pass=0; fail=0
check() { if [ "$1" = 0 ]; then echo "PASS $2"; pass=$((pass+1)); else echo "FAIL $2"; fail=$((fail+1)); fi; }

# An alternate root at $1 with old binaries of $2 bytes each.
mkroot() {
  local R="$1" size="$2"
  mkdir -p "$R/etc/strehl-capture" "$R/run/strehl-raw" "$R/var/lib/strehl-capture" "$R/opt/strehl-capture" "$R/root"
  echo '{"bind":"0.0.0.0:8787","transfer":{"ram_directory":"/run/strehl-raw","state_directory":"/var/lib/strehl-capture"}}' \
    > "$R/etc/strehl-capture/headless.json"
  head -c "$size" /dev/zero | tr '\0' 'h' > "$R/opt/strehl-capture/strehl-capture-headless"
  head -c "$size" /dev/zero | tr '\0' 'p' > "$R/opt/strehl-capture/strehl-sony-ptp"
  chmod 755 "$R/opt/strehl-capture/"*
}
# A build of two binaries of $2 bytes each at $1.
mkbuild() {
  mkdir -p "$1"
  head -c "$2" /dev/urandom > "$1/strehl-capture-headless"
  head -c "$2" /dev/urandom > "$1/strehl-sony-ptp"
}
old_h() { printf '%s' "$(head -c "$1" /dev/zero | tr '\0' 'h' | sha256sum | cut -c1-64)"; }
old_p() { printf '%s' "$(head -c "$1" /dev/zero | tr '\0' 'p' | sha256sum | cut -c1-64)"; }

echo "== A. the disk fills during the binary swap: the old host must be back, nothing half-written left"
mkdir -p "$W/fs"; mount -t tmpfs -o size=5m tmpfs "$W/fs"
R="$W/fs/root"; mkroot "$R" 4096; mkbuild "$W/buildA" 3000000
python3 -I "$DEPLOY" local install "$W/buildA" --root "$R" > "$W/A.log" 2>&1; echo "exit $?"
grep -E '^(would |)(replace|put back|keep|a step)' "$W/A.log" | head; grep -o '"failed": "[^"]*"' "$W/A.log"
h=$(sha256sum "$R/opt/strehl-capture/strehl-capture-headless" | cut -c1-64)
p=$(sha256sum "$R/opt/strehl-capture/strehl-sony-ptp" | cut -c1-64)
ls -la "$R/opt/strehl-capture"
[ "$h" = "$(old_h 4096)" ] && [ "$p" = "$(old_p 4096)" ]; check $? "A: both old binaries in place after the failed swap"
! ls "$R/opt/strehl-capture/" | grep -q strehl-new; check $? "A: no half-written .strehl-new left in /opt/strehl-capture"
umount "$W/fs"

echo "== B. the disk fills while the backup is made; then rollback --latest"
mount -t tmpfs -o size=7m tmpfs "$W/fs"
R="$W/fs/root"; mkroot "$R" 3000000; mkbuild "$W/buildB" 1000
python3 -I "$DEPLOY" local install "$W/buildB" --root "$R" > "$W/B1.log" 2>&1; echo "install exit $?"
grep -o '"failed": "[^"]*"' "$W/B1.log"; ls -la "$R/root"/*/ 2>/dev/null
mount -o remount,size=64m "$W/fs"
python3 -I "$DEPLOY" local rollback --latest --root "$R" > "$W/B2.log" 2>&1; echo "rollback exit $?"
grep -E '^(roll back|put back)' "$W/B2.log"; grep -o '"refused": "[^"]*"' "$W/B2.log"
h=$(sha256sum "$R/opt/strehl-capture/strehl-capture-headless" | cut -c1-64)
p=$(sha256sum "$R/opt/strehl-capture/strehl-sony-ptp" | cut -c1-64)
[ "$h" = "$(old_h 3000000)" ] && [ "$p" = "$(old_p 3000000)" ]; check $? "B: rollback --latest after a failed backup leaves the working binaries intact"
umount "$W/fs"

echo "== C. the SSH session ends mid-install (SIGHUP, output closed): the install finishes or puts back"
R="$W/rootC"; mkroot "$R" 4096; mkbuild "$W/buildC" 400000000
python3 - "$W/buildC" "$R" "$repo" > "$W/planC.json" <<'PY'
import hashlib, json, pathlib, sys
b, root, repo = map(pathlib.Path, sys.argv[1:])
units = pathlib.Path(repo, 'tools/sony-control/systemd')
print(json.dumps({'mode': 'install', 'dry': False, 'stamp': '1800000000', 'root': str(root), 'stage': str(b),
  'digests': {n: hashlib.sha256((b / n).read_bytes()).hexdigest() for n in ('strehl-capture-headless', 'strehl-sony-ptp')},
  'units': {p.name: p.read_text() for p in sorted(units.iterdir())}}))
PY
python3 - "$INST" "$W/planC.json" > "$W/C.log" 2>&1 <<'PY'
import os, signal, subprocess, sys, time
p = subprocess.Popen([sys.executable, '-I', sys.argv[1], sys.argv[2]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
for line in p.stdout:
    print(line.decode().rstrip(), flush=True)
    if b'replace ' in line:
        p.stdout.close()                 # the connection is gone: no reader
        os.kill(p.pid, signal.SIGHUP)    # and sshd hangs the session up
        break
print('installer exit', p.wait(), flush=True)
PY
cat "$W/C.log"
h=$(sha256sum "$R/opt/strehl-capture/strehl-capture-headless" | cut -c1-64)
p=$(sha256sum "$R/opt/strehl-capture/strehl-sony-ptp" | cut -c1-64)
new_h=$(sha256sum "$W/buildC/strehl-capture-headless" | cut -c1-64); new_p=$(sha256sum "$W/buildC/strehl-sony-ptp" | cut -c1-64)
ls "$R/opt/strehl-capture"; ls "$R/root"
{ [ "$h" = "$new_h" ] && [ "$p" = "$new_p" ] && [ -L "$R/etc/systemd/system/timers.target.wants/strehl-hold-watchdog.timer" ]; } \
  || { [ "$h" = "$(old_h 4096)" ] && [ "$p" = "$(old_p 4096)" ] && [ ! -e "$R/etc/systemd/system/strehl-hold-watchdog.service" ]; }
check $? "C: after a hang-up the root is wholly the new deploy or wholly the old host"
! ls "$R/opt/strehl-capture/" | grep -q strehl-new; check $? "C: no half-written .strehl-new left"
cp "$R/root/strehl-deploy-1800000000.log" "$W/C.keep" 2>/dev/null

echo "== D. two deploys at once: the second is refused while the first runs"
R="$W/rootD"; mkroot "$R" 4096; mkbuild "$W/buildD" 1000
( flock -x 9; sleep 20 ) 9< "$R/etc/strehl-capture/headless.json" &
holder=$!; sleep 1
python3 -I "$DEPLOY" local install "$W/buildD" --root "$R" > "$W/D.log" 2>&1; rc=$?; echo "exit $rc"
grep -o '"refused": "[^"]*"' "$W/D.log"
kill $holder 2>/dev/null; wait $holder 2>/dev/null
[ "$rc" = 2 ] && grep -q 'another deploy' "$W/D.log"; check $? "D: refused while another deploy holds the lock"
python3 -I "$DEPLOY" local install "$W/buildD" --root "$R" > "$W/D2.log" 2>&1; check $? "D: control, the lock free: the install runs (exit 0)"

echo "== E. RAWs waiting in the RAM folder: refused, and nothing on disk changed"
R="$W/rootE"; mkroot "$R" 4096; mkbuild "$W/buildE" 1000
touch "$R/run/strehl-raw/DSC00001.ARW"
before=$(cd "$R" && find . -printf '%p %s %m %u %y %l\n' | sort | sha256sum)
python3 -I "$DEPLOY" local install "$W/buildE" --root "$R" > "$W/E.log" 2>&1; rc=$?; echo "exit $rc"
after=$(cd "$R" && find . -printf '%p %s %m %u %y %l\n' | sort | sha256sum)
[ "$rc" = 2 ] && grep -q 'RAWs are waiting' "$W/E.log" && [ "$before" = "$after" ]; check $? "E: refused with RAWs waiting, the root unchanged"

echo "passed $pass, failed $fail"
echo "C, the hung-up run's own log: $(grep '^RESULT' "$W/C.keep" 2>/dev/null | grep -o '"ok": [a-z]*')"
cleanup
[ "$fail" = 0 ]
