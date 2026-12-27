cd /g/strehl-work/tb-review-kept-recipe/probe; W='G:\strehl-work\tb-review-kept-recipe\probe'; S=/g/strehl-work/help-run/bin/strehl-main-6fb285dc6.exe
ask() { env -i SYSTEMROOT="$SYSTEMROOT" PATH=/c/Windows/System32 LOCALAPPDATA="$W\\local" APPDATA="$W\\local" TEMP="$W\\tmp" TMP="$W\\tmp" "$S" stack "$W\\$1" --recipe "$W\\rec\\$2" --recipe-check --merge pyramid --srgb > rec/$3.log 2>&1; echo "== $3: exit $?"; grep -v "^ *owed" rec/$3.log | cut -c1-330; }
ask stackA none.toml first
ID=$(grep -o 'files = "[0-9a-f]*"' rec/first.log | head -1 | cut -d'"' -f2); echo id $ID
cat > rec/old.toml <<T
format = 0
[stack]
label = "made up"
files = "$ID"
[merge]
glint_ring = "layer"
[merge.why]
glint_ring = "a test"
T
sed 's/^format = 0/format = 1/' rec/old.toml > rec/old-as-1.toml
cat > rec/new.toml <<T
format = 1
needs = ["render", "mix", "develop"]
[stack]
label = "made up"
files = "$ID"
placement = "data/99f1f078"
[[render]]
name = "skin"
glint_ring = "layer"
pits = "two-reads"
[[render]]
name = "glints"
STREHL_PYRAMID_ONE_EXPOSURE = "on"
restoration = "skin"
patch = { file = "text/x.wgsl", sha256 = "00", replaces = ["level"], over = "00" }
[[step]]
do = "mix"
over = "skin"
with = "glints"
mask = "data/00"
T
sed 's/^format = 1/format = 0/' rec/new.toml > rec/new-as-0.toml
sed 's/^label/program = "x"\nlabel/' rec/old.toml > rec/typo.toml
cat rec/old.toml > rec/otherprogram.toml; printf '[engine]\nprogram = "%064d"\n' 0 >> rec/otherprogram.toml
ask stackA old.toml old-form
ask stackB old.toml another-stack
ask stackA otherprogram.toml another-program
ask stackA new.toml the-designs-form
ask stackA new-as-0.toml the-designs-form-numbered-0
