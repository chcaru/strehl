#!/bin/bash
# build.sh <what> <release|quick>: one build of the command line with the source
# change <what> in it (`in-source.py`), copied to bin/<release|quick>-<what>.exe.
# Waits for 12 GB of commit room; STREHL_REVIEW is the folder for all of it.
G=${STREHL_REVIEW:?}; W=$(cd "$(dirname "$0")/../../.." && pwd)
GW=$(cygpath -w "$G"); what=$1; kind=$2
export PATH="$NASM_DIR:$PATH" TEMP="$GW\\temp" TMP="$GW\\temp" LOCALAPPDATA="$GW\\local"
export STREHL_CAPTURES="$GW\\none" STREHL_FOURSHOT_CAPTURES="$GW\\none"
export CARGO_TARGET_DIR="$GW\\target-$kind" CARGO_INCREMENTAL=0
extra=()
if [ "$kind" = quick ]; then
  export CARGO_INCREMENTAL=1 CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_CODEGEN_UNITS=${UNITS:-256}
fi
for try in $(seq 60); do
  room=$(powershell.exe -NoProfile -Command '[int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB)' | tr -d '\r')
  [ "$room" -ge 12 ] && break; echo "room $room GB: waiting"; sleep 60
done
[ "$room" -ge 12 ] || { echo "no room"; exit 7; }
python "$W/experiments/agent-toolbox-5/review-sockets/in-source.py" "$W" "$what" || exit 8
log="$G/log/build-$kind-$what.log"
( cd "$W" && cargo build --release --locked --jobs 6 -p strehl-cli --bin strehl ) > "$log" 2>&1
rc=$?
echo "$kind $what: exit $rc, room before $room GB, $(grep -c Compiling "$log") crates compiled: $(grep Compiling "$log" | tail -3 | tr -s ' ' | tr '\n' ';')"
[ $rc = 0 ] && cp "$G/target-$kind/release/strehl.exe" "$G/bin/$kind-$what.exe"
exit $rc
