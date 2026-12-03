#!/bin/bash
# Check that this machine has what it takes to develop Modern Sheet, and print a report. It only reads: nothing is
# installed, changed or sent.
#
#   tools/doctor.sh              # the report; exit status 1 if something required is missing
#   tools/doctor.sh --tests      # also run the test suite
#   tools/doctor.sh --no-color   # plain text (also with NO_COLOR set, or when the output is not a terminal)
#
# Marks:  ok   missing (required)   optional (only for the job written beside it)   info
# Works with the bash 3.2 of macOS, and on Linux (hints for apt, dnf, pacman, zypper).
set -u

tests=0 color=1
for a in "$@"; do
    case $a in
        --tests) tests=1 ;;
        --no-color) color=0 ;;
        -h|--help) sed -n '2,10s/^# \{0,1\}//p' "$0"; exit 0 ;;
        *) echo "doctor.sh: unknown option $a (see --help)" >&2; exit 2 ;;
    esac
done
{ [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; } || color=0
if [ $color = 1 ]; then G=$'\033[32m' R=$'\033[31m' Y=$'\033[33m' B=$'\033[1m' D=$'\033[2m' N=$'\033[0m'
else G='' R='' Y='' B='' D='' N=''; fi

root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root" || exit 2
n_ok=0 n_bad=0 n_opt=0 todo=''

title() { printf '\n%s%s%s\n' "$B" "$1" "$N"; }
ok()    { n_ok=$((n_ok + 1));   printf '  %sok%s        %-25s %s\n' "$G" "$N" "$1" "${2:-}"; }
info()  { printf '  %sinfo%s      %-25s %s\n' "$D" "$N" "$1" "${2:-}"; }
# bad/opt NAME WHY [HOW TO GET IT]
bad()   { n_bad=$((n_bad + 1)); printf '  %smissing%s   %-25s %s\n' "$R" "$N" "$1" "$2"
          [ -z "${3:-}" ] || todo="$todo  required  $1: $3"$'\n'; }
opt()   { n_opt=$((n_opt + 1)); printf '  %soptional%s  %-25s %s\n' "$Y" "$N" "$1" "$2"
          [ -z "${3:-}" ] || todo="$todo  optional  $1: $3"$'\n'; }
have()  { command -v "$1" > /dev/null 2>&1; }
first() { "$@" 2>&1 | head -1; }
# at_least 3.10 3.9 → false (numeric comparison of dotted versions)
at_least() {
    awk -v want="$1" -v got="$2" 'BEGIN { n = split(want, w, "."); split(got, g, ".")
        for (i = 1; i <= n; i++) { if (g[i] + 0 > w[i] + 0) exit 0; if (g[i] + 0 < w[i] + 0) exit 1 } exit 0 }'
}

# ---- operating system
title "System"
kernel=$(uname -s) arch=$(uname -m) os=other pm=''
case $kernel in
    Darwin)
        os=macos
        ok "macOS" "$(sw_vers -productVersion 2>/dev/null) ($arch)"
        if have brew; then pm="brew install"; ok "Homebrew" "$(first brew --version)"
        else opt "Homebrew" "the easiest way to install the rest" "see https://brew.sh"; fi
        mdm=$(profiles status -type enrollment 2>/dev/null | sed -n 's/^MDM enrollment: //p')
        case $mdm in Yes*) info "Managed device" "an organisation manages this Mac (MDM: $mdm)" ;; esac ;;
    Linux)
        os=linux
        name=$( (. /etc/os-release && echo "$PRETTY_NAME") 2>/dev/null); like=$( (. /etc/os-release && echo "${UBUNTU_CODENAME:-}") 2>/dev/null)
        ok "Linux" "${name:-unknown distribution}${like:+ (Ubuntu $like base)} ($arch)"
        if grep -qi microsoft /proc/version 2>/dev/null; then info "WSL" "the app window needs WSLg"; fi
        if have apt-get; then pm="sudo apt install"; elif have dnf; then pm="sudo dnf install"
        elif have pacman; then pm="sudo pacman -S"; elif have zypper; then pm="sudo zypper install"; fi
        glibc=$(getconf GNU_LIBC_VERSION 2>/dev/null | awk '{print $2}')
        # Flet's desktop client: glibc 2.28 on x86_64, 2.31 on arm64
        want=2.28; [ "$arch" = x86_64 ] || want=2.31
        if [ -z "$glibc" ]; then info "glibc" "version not found (Flet needs $want or later)"
        elif at_least $want "$glibc"; then ok "glibc" "$glibc"
        else bad "glibc" "$glibc: Flet's desktop client needs $want or later" "use a newer distribution"; fi
        info "Desktop session" "${XDG_CURRENT_DESKTOP:-none} / ${XDG_SESSION_TYPE:-no graphical session}" ;;
    MINGW*|MSYS*|CYGWIN*)
        os=windows
        info "Windows" "$kernel ($arch): only the common checks; the tests are not run on Windows by this project" ;;
    *)  info "$kernel" "unknown system: only the common checks" ;;
esac
free=$(df -Pk "$root" | awk 'NR == 2 { printf "%d", $4 / 1048576 }')
if [ "${free:-0}" -ge 15 ]; then ok "Free disk space" "$free GB"
else opt "Free disk space" "$free GB: little for building the apps (about 15 GB, more with Xcode)"; fi
# how to install a package here: hint APT-NAME [BREW-NAME]
hint() {
    case $pm in
        "brew install") echo "brew install ${2:-$1}" ;;
        "") if [ $os = macos ]; then echo "brew install ${2:-$1}   (after Homebrew)"; else echo "install $1"; fi ;;
        "sudo apt install") echo "$pm $1" ;;
        *) echo "$pm $1   (the name may differ here)" ;;
    esac
}

# ---- the minimum: engine, tests, command line
title "Engine, tests and command line"
if [ $os = macos ] && ! xcode-select -p > /dev/null 2>&1; then    # without the tools, git and python3 open a dialog
    bad "Command Line Tools" "git and the compilers come from here" "xcode-select --install"
elif have git; then ok "git" "$(git --version | awk '{print $3}')"
else bad "git" "not found" "$(hint git)"; fi

py='' seen=''
for p in python3 python3.14 python3.13 python3.12 python3.11 python3.10 python; do
    have $p || continue
    v=$($p -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2>/dev/null) || continue
    seen="$seen $v"
    if at_least 3.10 "$v"; then py=$p; ok "Python" "$v ($(command -v $p))"; break; fi
done
vpy=''
for p in .venv/bin/python .venv/Scripts/python.exe; do [ -x $p ] && vpy=$p && break; done
if [ -z "$py" ]; then
    why="not found"; [ -z "$seen" ] || why="found only$seen"
    if [ -n "$vpy" ] && $vpy -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
        info "Python 3.10+" "$why outside .venv, which has its own"
    else bad "Python 3.10+" "$why" "$(hint python3 python)"; fi
elif ! $py -c 'import venv, ensurepip' 2>/dev/null; then
    bad "Python venv" "the venv module is not there" "$(hint python3-venv python)"
fi

if [ -z "$vpy" ]; then
    bad ".venv" "no virtual environment in the project" "python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
elif ! vv=$($vpy -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2>/dev/null); then
    bad ".venv" "broken (made on another machine, or its Python is gone)" "delete .venv, then: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
    vpy=''
elif ! at_least 3.10 "$vv"; then
    bad ".venv" "Python $vv: 3.10 or later is needed" "make .venv again with a newer Python"
else
    ok ".venv" "Python $vv"
    # name on PyPI, smallest version (see requirements.txt)
    while read -r pkg min; do
        v=$($vpy -c "import importlib.metadata as m; print(m.version('$pkg'))" 2>/dev/null)
        if [ -z "$v" ]; then bad "$pkg" "not in .venv" ".venv/bin/pip install -r requirements.txt"
        elif at_least "$min" "$v"; then ok "$pkg" "$v"
        else bad "$pkg" "$v: $min or later is needed" ".venv/bin/pip install -U -r requirements.txt"; fi
    done <<'EOF'
flet 1.1.2
flet-desktop 1.1.2
flet-cli 1.1.2
reportlab 4.0
fonttools 4.40
pytest 8
markdown 3.5
EOF
fi

# ---- the app
title "App (flet run)"
if [ $os = linux ]; then
    libs=$( (ldconfig -p || /sbin/ldconfig -p) 2>/dev/null)
    lib() {     # lib NAME FILE PACKAGE WHAT-FOR
        case $libs in
            '') info "$1" "cannot list the libraries (ldconfig)" ;;
            *"$2"*) ok "$1" "$2" ;;
            *) opt "$1" "$4" "$(hint "$3")" ;;
        esac
    }
    lib "GTK 3" libgtk-3.so.0 libgtk-3-0 "the app window"
    lib "ALSA" libasound.so.2 libasound2t64 "MIDI output and keyboards (libasound2 before Ubuntu 24.04)"
    lib "libsecret" libsecret-1.so.0 libsecret-1-0 "the app window, on some systems"
    if have zenity; then ok "zenity" "file dialogs"
    else bad "zenity" "Flet opens the file dialogs with it" "$(hint zenity)"; fi
    if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then info "Display" "none in this shell: the app window cannot open from here"; fi
elif [ $os = macos ]; then
    ok "Desktop" "nothing else is needed"
fi
if [ -s src/google_client.json ]; then ok "google_client.json" "Google Drive sync works"
else opt "google_client.json" "only for Google Drive sync (not in git)" "copy src/google_client.json from the other machine"; fi

# ---- building the apps here (GitHub Actions builds the releases)
title "Building the apps here (optional: GitHub builds the releases)"
if [ $os = macos ]; then
    dev=$(xcode-select -p 2>/dev/null)
    case $dev in
        *.app/*) if x=$(xcodebuild -version 2>/dev/null); then ok "Xcode" "$(echo "$x" | head -1 | awk '{print $2}')"
                 else opt "Xcode" "installed but not ready (licence or first start)" "sudo xcodebuild -license accept && sudo xcodebuild -runFirstLaunch"; fi ;;
        *) opt "Xcode" "flet build macos / ipa (the Command Line Tools are not enough)" "install Xcode, then: sudo xcode-select -s /Applications/Xcode.app" ;;
    esac
    if have pod; then ok "CocoaPods" "$(pod --version 2>/dev/null | tail -1)"; else opt "CocoaPods" "flet build macos / ipa" "brew install cocoapods"; fi
    ids=$(security find-identity -v -p codesigning 2>/dev/null)
    for c in "Developer ID Application" "Apple Distribution"; do
        case $ids in *"$c"*) ok "$c" "certificate in the keychain" ;;
                     *) opt "$c" "only to sign by hand (GitHub has its own copy)" ;; esac
    done
elif [ $os = linux ]; then
    for c in clang:clang cmake:cmake ninja:ninja-build pkg-config:pkg-config; do
        if have "${c%%:*}"; then ok "${c%%:*}" "$(first "${c%%:*}" --version)"
        else opt "${c%%:*}" "flet build linux" "$(hint "${c#*:}")"; fi
    done
    if have pkg-config; then
        for c in gtk+-3.0:libgtk-3-dev liblzma:liblzma-dev libsecret-1:libsecret-1-dev mpv:libmpv-dev libunwind:libunwind-dev \
                 gstreamer-1.0:libgstreamer1.0-dev gstreamer-app-1.0:libgstreamer-plugins-base1.0-dev; do
            if pkg-config --exists "${c%%:*}"; then ok "${c#*:}" "$(pkg-config --modversion "${c%%:*}")"
            else opt "${c#*:}" "flet build linux" "$(hint "${c#*:}")"; fi
        done
    fi
    info "macOS and iOS" "cannot be built on Linux: GitHub does it"
fi
# macOS has a java command that only says Java is missing
if have java && j=$(java -version 2>&1) && [ -n "$j" ]; then ok "Java" "$(echo "$j" | head -1)"
else opt "Java" "flet build apk / aab" "$(hint openjdk-17-jdk openjdk@17)"; fi
sdk=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
for d in "$HOME/Library/Android/sdk" "$HOME/Android/Sdk" "$HOME/Android/sdk"; do [ -n "$sdk" ] || { [ -d "$d" ] && sdk=$d; }; done
if [ -n "$sdk" ] && [ -d "$sdk" ]; then ok "Android SDK" "$sdk"; else opt "Android SDK" "flet build apk / aab (Flet can download it)"; fi

# ---- repository and publishing
title "Repository and publishing"
if ! have git || ! git rev-parse --git-dir > /dev/null 2>&1; then
    bad "Repository" "this folder is not a git repository" "clone it, or restore it from the bundle"
else
    ok "Branch" "$(git rev-parse --abbrev-ref HEAD 2>/dev/null)"
    if git config user.name > /dev/null && git config user.email > /dev/null; then ok "Commit author" "name and e-mail are set"
    else bad "Commit author" "git has no user.name or user.email" "git config user.name \"…\" && git config user.email \"…\""; fi
    changes=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
    if [ "$changes" = 0 ]; then ok "Working tree" "clean"; else info "Working tree" "$changes files changed or new"; fi
    # maintainer only: `main` is never on GitHub, so a plain clone does not have the history nor private/
    if git rev-parse -q --verify refs/heads/github > /dev/null && [ -d private ]; then
        ok "Branches" "main (local) and github (published), with private/"
    else
        opt "Branches" "no github branch or no private/: only the maintainer needs them" ""
    fi
    if git remote get-url origin > /dev/null 2>&1; then ok "Remote origin" "set"
    else opt "Remote origin" "needed to publish" "git remote add origin https://github.com/supermariolabs/modernsheet.git"; fi
fi
if ! have gh; then opt "GitHub CLI (gh)" "publishing and following the builds" "$(hint gh)"
elif gh auth token > /dev/null 2>&1; then ok "GitHub CLI (gh)" "$(first gh --version | awk '{print $3}'), logged in"
else opt "GitHub CLI (gh)" "not logged in" "gh auth login"; fi

title "Editors"
if have code; then ok "VS Code" "$(first code --version)"; else info "VS Code" "command 'code' not found"; fi
if have claude; then ok "Claude Code" "$(first claude --version)"; else info "Claude Code" "command 'claude' not found"; fi

# ---- tests
if [ $tests = 1 ]; then
    title "Tests"
    if [ -z "$vpy" ]; then bad "pytest" "no working .venv"
    elif out=$($vpy -m pytest -q 2>&1); then ok "pytest" "$(echo "$out" | tail -1)"
    else bad "pytest" "$(echo "$out" | tail -1)" "run: .venv/bin/python -m pytest"; fi
fi

# ---- summary
title "Summary"
printf '  %s ok, %s missing, %s optional\n' "$n_ok" "$n_bad" "$n_opt"
if [ -n "$todo" ]; then
    title "What to do"
    printf '%s' "$todo" | awk '/^  required/ && !seen[$0]++'
    printf '%s' "$todo" | awk '/^  optional/ && !seen[$0]++'
fi
echo
if [ $n_bad = 0 ]; then
    echo "${G}Ready for development.${N}"
    exit 0
fi
echo "${R}Something required is missing.${N}"
exit 1
