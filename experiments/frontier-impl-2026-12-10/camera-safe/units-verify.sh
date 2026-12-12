#!/bin/bash
# systemd-analyze verify on copies of the two watchdog units, in WSL (not on the Pi: software only).
#   as-is: the units byte for byte (their ExecStart program does not exist in WSL: the one expected finding);
#   at-tmp: the same with only the program's path pointed at the cross-built host in the temporary folder;
#   control: a broken copy (missing program, misspelt key) must fail.
# The temporary folder is removed. usage: units-verify.sh <worktree as /mnt/c/...> <log file>
set -u
src="$1"; log="$2"
dir=$(mktemp -d /tmp/camera-safe-units.XXXXXX)
mkdir -p "$dir/as-is" "$dir/at-tmp" "$dir/bin"
for u in strehl-hold-watchdog.service strehl-hold-watchdog.timer; do
  install -m 644 "$src/tools/sony-control/systemd/$u" "$dir/as-is/$u"
  sed -e "s#/opt/strehl-capture/strehl-capture-headless#$dir/bin/strehl-capture-headless#" \
    "$src/tools/sony-control/systemd/$u" > "$dir/at-tmp/$u"
  chmod 644 "$dir/at-tmp/$u"
done
install -m 755 "$src/target/wsl-cross/aarch64-unknown-linux-gnu/release/strehl-capture-headless" "$dir/bin/"
{
  for set in as-is at-tmp; do
    systemd-analyze verify --man=no "$dir/$set/strehl-hold-watchdog.service" "$dir/$set/strehl-hold-watchdog.timer"
    echo "verify $set (service and timer): exit $?"
    diff <(sed -e "s#$dir/bin/#/opt/strehl-capture/#" "$dir/at-tmp/strehl-hold-watchdog.service") \
      "$dir/as-is/strehl-hold-watchdog.service" > /dev/null && echo "$set: only the program path differs from as-is"
  done
  sed -e 's#/opt/strehl-capture/strehl-capture-headless#/opt/strehl-capture/no-such-program#' \
    "$dir/as-is/strehl-hold-watchdog.service" > "$dir/control-broken.service"
  echo 'ProtectSystm=strict' >> "$dir/control-broken.service"
  chmod 644 "$dir/control-broken.service"
  systemd-analyze verify --man=no "$dir/control-broken.service"
  echo "verify control-broken.service: exit $?"
} > "$log" 2>&1
rm -rf "$dir"
echo "temporary folder removed: $([ -e "$dir" ] && echo no || echo yes)" >> "$log"
