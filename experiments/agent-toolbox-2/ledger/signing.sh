#!/bin/sh
# Probe: does OpenSSH's own signing carry the whole trust design? Every key is
# made in the folder given and is thrown away with it. HOME is moved there too
# and no agent is asked, so no key of the person at this PC is ever read.
#   sh signing.sh <empty scratch folder>
set -u
D=$1
mkdir -p "$D/home" && cd "$D" || exit 2
export HOME="$D/home"
unset SSH_AUTH_SOCK SSH_AGENT_PID
K=ssh-keygen
NS=history@strehl
say() { printf '%-66s %s\n' "$1" "$2"; }
verify() { # who, at-time, allowed file, extra
    who=$1; at=$2; allowed=$3; shift 3
    if $K -Y verify -O verify-time="$at" -f "$allowed" -I "$who" -n $NS -s head.txt.sig "$@" <head.txt >out.txt 2>&1
    then echo accepted; else echo "refused"; fi
}

# The person's key signs one certificate for each PC's own key. A real one
# would live in the PC's security chip or on a hardware key.
$K -q -t ed25519 -N '' -C person -f person
$K -q -t ed25519 -N '' -C desk -f desk
$K -q -t ed25519 -N '' -C laptop -f laptop
$K -q -t ed25519 -N '' -C stranger -f stranger
$K -q -s person -I desk-1 -n maker -z 1 -V 20260101:20270101 desk.pub 2>/dev/null
$K -q -s person -I laptop-1 -n maker -z 2 -V 20260101:20270101 laptop.pub 2>/dev/null

printf 'strehl history head\nphotograph 5f0c\nentries 10000\nhash 91ac\n' >head.txt
printf 'maker cert-authority,namespaces="%s" %s\n' "$NS" "$(cat person.pub)" >allowed

$K -q -Y sign -f desk-cert.pub -n $NS head.txt 2>/dev/null || $K -Y sign -f desk -n $NS head.txt
echo "signature file: $(wc -c <head.txt.sig) bytes"
say "signed by the desk PC, known through the person's key" "$(verify maker 20261223 allowed)"
say "the same, after the certificate has run out (must be refused)" "$(verify maker 20280101 allowed)"

cp head.txt keep.txt
printf 'strehl history head\nphotograph 5f0c\nentries 10000\nhash 91ad\n' >head.txt
say "one letter of the head changed (must be refused)" "$(verify maker 20261223 allowed)"
cp keep.txt head.txt

# The laptop is lost: only its certificate is revoked. (ssh-keygen never writes
# over a signature, so each step removes the one before it.)
rm head.txt.sig
$K -q -Y sign -f laptop-cert.pub -n $NS head.txt 2>/dev/null
say "signed by the laptop" "$(verify maker 20261223 allowed)"
echo 'serial: 2' >lost.txt
$K -q -k -f lost.krl -s person.pub lost.txt 2>/dev/null
say "the same after the laptop's certificate is revoked (must be refused)" "$(verify maker 20261223 allowed -r lost.krl)"
rm head.txt.sig
$K -q -Y sign -f desk-cert.pub -n $NS head.txt 2>/dev/null
say "the desk PC after the laptop was revoked" "$(verify maker 20261223 allowed -r lost.krl)"

rm head.txt.sig
$K -q -Y sign -f stranger -n $NS head.txt 2>/dev/null
say "signed by a stranger's key (must be refused)" "$(verify maker 20261223 allowed)"
if $K -Y check-novalidate -n $NS -s head.txt.sig <head.txt >out.txt 2>&1
then say "but the stranger's signature is sound, and its key is shown" "$(grep -o 'SHA256:.\{8\}' out.txt)..."; fi

# A signature made for another purpose must not count.
rm head.txt.sig
$K -q -Y sign -f desk-cert.pub -n git head.txt 2>/dev/null
say "the desk PC's signature for git (must be refused)" "$(verify maker 20261223 allowed)"
