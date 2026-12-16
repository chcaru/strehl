#!/usr/bin/env bash
# Candidate 16, check 5: the host crate's tests on Linux (WSL Debian, the Pi's feature set), serially, on a
# `git archive` of the head on WSL's own disk (/tmp/integration-c16/src). The copy is deleted afterwards.
#   linux16.sh <commit> <log on Windows, /mnt/c/...>
set -u
commit="$1"; log="$2"
test -e /c/strehl-scratch/impl/locks/quiet.flag && { echo "quiet.flag present: not started"; exit 3; }
cd /c/strehl-scratch/impl/wt/integration || exit 2
MSYS_NO_PATHCONV=1 wsl.exe -d Debian -u root bash -c "rm -rf /tmp/integration-c16 && mkdir -p /tmp/integration-c16/src"
git archive --format=tar "$commit" | MSYS_NO_PATHCONV=1 wsl.exe -d Debian -u root tar -x -C /tmp/integration-c16/src
echo "archive ${PIPESTATUS[*]}"
MSYS_NO_PATHCONV=1 wsl.exe -d Debian -u root bash /mnt/c/strehl-scratch/impl/wt/integration/experiments/frontier-impl-2026-12-10/integration/c16/linux-test.sh /tmp/integration-c16/src "$log" -- --test-threads=1
ec=$?
echo "linux tests exit $ec"
MSYS_NO_PATHCONV=1 wsl.exe -d Debian -u root bash -c "rm -rf /tmp/integration-c16"
echo "wsl copy deleted $?"
exit $ec
