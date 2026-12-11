#!/bin/bash
# Placement test of deploy-pi.py into an alternate root (WSL, as root). Touches nothing outside $R.
# usage: placement.sh <repo root> <build dir>
set -u
repo="$1"; build="$2"
R=/tmp/strehl-lane-linux/altroot
rm -rf "$R"; mkdir -p "$R/etc/strehl-capture" "$R/run/strehl-raw" "$R/var/lib/strehl-capture" "$R/opt/strehl-capture" "$R/root"
echo '{"bind":"0.0.0.0:8787","transfer":{"ram_directory":"/run/strehl-raw","state_directory":"/var/lib/strehl-capture"}}' > "$R/etc/strehl-capture/headless.json"
printf 'old headless\n' > "$R/opt/strehl-capture/strehl-capture-headless"
printf 'old ptp\n' > "$R/opt/strehl-capture/strehl-sony-ptp"
chmod 755 "$R/opt/strehl-capture/"*
D="python3 -I $repo/tools/sony-control/deploy-pi.py local"
snap() { (cd "$R" && find . -printf '%p %s %m %u %y %l\n' | sort | sha256sum | cut -c1-16); }
echo "== 1 dry run"; s0=$(snap); $D install "$build" --root "$R" --dry-run; echo "exit $?"; s1=$(snap); echo "tree unchanged by the dry run: $([ "$s0" = "$s1" ] && echo yes || echo NO)"
echo "== 2 install"; $D install "$build" --root "$R"; echo "exit $?"
(cd "$R" && find . -path ./root -prune -o -printf '%p %m %u:%g %y %l\n' | sort | grep -v '^\.\(/run\|/var\|/etc/strehl\)' )
ls -la "$R"/root/strehl-before-deploy-*/; cat "$R"/root/strehl-before-deploy-*/manifest.json
cmp "$R/etc/systemd/system/strehl-hold-watchdog.service" "$repo/tools/sony-control/systemd/strehl-hold-watchdog.service" && echo "service text identical to the source (after LF)"
sha256sum "$R/opt/strehl-capture/"* "$build"/strehl-capture-headless "$build"/strehl-sony-ptp
echo "== 3 again (idempotent)"; s2=$(snap); $D install "$build" --root "$R"; echo "exit $?"; s3=$(snap); echo "tree unchanged by the second run: $([ "$s2" = "$s3" ] && echo yes || echo NO)"
echo "== 4 rollback dry run"; $D rollback --latest --root "$R" --dry-run; echo "exit $?"; s4=$(snap); echo "unchanged: $([ "$s3" = "$s4" ] && echo yes || echo NO)"
echo "== 5 rollback --latest"; $D rollback --latest --root "$R"; echo "exit $?"
cat "$R/opt/strehl-capture/"*; ls "$R/etc/systemd/system" 2>&1; ls -la "$R/etc/systemd/system/timers.target.wants" 2>&1
echo "== 6 control: a unit systemd-analyze refuses"
bad=/tmp/strehl-lane-linux/badrepo; rm -rf "$bad"; mkdir -p "$bad/tools/sony-control/systemd"
cp "$repo/tools/sony-control/deploy-pi.py" "$repo/tools/sony-control/pi-install.py" "$bad/tools/sony-control/"
cp "$repo/tools/sony-control/systemd/"* "$bad/tools/sony-control/systemd/"
sed -i 's/^ProtectSystem=strict/ProtectSystm=strict/' "$bad/tools/sony-control/systemd/strehl-hold-watchdog.service"
s5=$(snap); python3 -I "$bad/tools/sony-control/deploy-pi.py" local install "$build" --root "$R"; echo "exit $?"; s6=$(snap); echo "unchanged after the refusal: $([ "$s5" = "$s6" ] && echo yes || echo NO)"
echo "== 7 control: RAWs waiting in RAM"
touch "$R/run/strehl-raw/DSC0001.ARW"; $D install "$build" --root "$R"; echo "exit $?"; rm "$R/run/strehl-raw/DSC0001.ARW"
echo "== 8 control: the unit sweeps another folder than state_directory"
echo '{"transfer":{"ram_directory":"/run/strehl-raw","state_directory":"/srv/strehl"}}' > "$R/etc/strehl-capture/headless.json"
$D install "$build" --root "$R"; echo "exit $?"
