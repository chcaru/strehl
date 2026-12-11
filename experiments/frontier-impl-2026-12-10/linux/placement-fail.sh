#!/bin/bash
# Control: a step that fails mid-install puts back what was there.
repo="$1"; build="$2"
R=/tmp/strehl-lane-linux/altroot-fail
rm -rf "$R"; mkdir -p "$R/etc/strehl-capture" "$R/run/strehl-raw" "$R/var/lib/strehl-capture" "$R/opt/strehl-capture" "$R/root"
echo '{"transfer":{"ram_directory":"/run/strehl-raw","state_directory":"/var/lib/strehl-capture"}}' > "$R/etc/strehl-capture/headless.json"
printf 'old headless\n' > "$R/opt/strehl-capture/strehl-capture-headless"; printf 'old ptp\n' > "$R/opt/strehl-capture/strehl-sony-ptp"; chmod 755 "$R/opt/strehl-capture/"*
chattr +i "$R/opt/strehl-capture" || { echo "no chattr"; exit 1; }
python3 -I "$repo/tools/sony-control/deploy-pi.py" local install "$build" --root "$R"; echo "exit $?"
chattr -i "$R/opt/strehl-capture"
echo "after:"; cat "$R/opt/strehl-capture/"*; find "$R/etc/systemd" "$R/usr" 2>/dev/null | sort; ls "$R/root"
rm -rf "$R"
