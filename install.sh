#!/bin/sh
# Installs Ore from a release on GitHub:
#
#   curl -fsSL https://raw.githubusercontent.com/Rock-Your-Day/Ore/main/install.sh | sh
#
# It downloads the package for this machine, checks its SHA-256 against the list of the release, unpacks it into ~/.ore
# and says what to add to PATH. It needs no rights of the system and changes nothing outside that directory.
#
# Run it again to update. The new version has to compile and run a program before it replaces the old one; until then
# nothing of the old one is touched. Files that you added stay, also in examples/ and lib/. A file of Ore that you
# changed is kept next to the new one, as NAME.mine.
#
#   ORE_VERSION      a release, named after its day, such as v2027.01.31; without it, the newest one
#   ORE_HOME         where to install; without it, ~/.ore. Only a new or empty directory, or an earlier installation.
#   ORE_RELEASE_URL  where the files are, instead of the releases on GitHub
set -eu
say() { printf '%s\n' "$*"; }
die() { printf 'install: %s\n' "$*" >&2; exit 1; }
fetch() {
  if command -v curl > /dev/null 2>&1; then curl -fsSL "$1" -o "$2"
  elif command -v wget > /dev/null 2>&1; then wget -q "$1" -O "$2"
  else die "curl or wget is needed"; fi
}
sums() { if command -v sha256sum > /dev/null 2>&1; then sha256sum "$@"; else shasum -a 256 "$@"; fi; }
main() {
  case $(uname -s)-$(uname -m) in
    Linux-x86_64) host=linux-x86_64;;
    Linux-aarch64) host=linux-arm64;;
    Darwin-arm64) host=macos-arm64;;
    *) die "there is no package for $(uname -s) on $(uname -m); see https://github.com/Rock-Your-Day/Ore#quick-start";;
  esac
  url=${ORE_RELEASE_URL:-}
  if [ -z "$url" ]; then
    url=https://github.com/Rock-Your-Day/Ore/releases
    if [ -n "${ORE_VERSION:-}" ]; then url=$url/download/$ORE_VERSION; else url=$url/latest/download; fi
  fi
  dir=${ORE_HOME:-$HOME/.ore}
  case $dir in /*) ;; *) dir=$PWD/$dir;; esac
  # Only what this script made is ever replaced: it marks its directory with the list of the files it put there.
  mark=$dir/.ore-installed
  if [ -e "$dir" ] && [ ! -f "$mark" ]; then
    { [ -d "$dir" ] && [ -z "$(ls -A "$dir")" ]; } || die "$dir is not empty and was not made by this script; set ORE_HOME to another directory"
  fi
  tmp=$(mktemp -d)
  new=; made=
  trap 'rm -rf "$tmp"; [ -z "$new" ] || rm -rf "$new"; [ -z "$made" ] || rmdir "$dir" 2> /dev/null || :' EXIT
  name=ore-$host.tar.gz
  fetch "$url/SHA256SUMS" "$tmp/SHA256SUMS" || die "cannot download from $url"
  fetch "$url/$name" "$tmp/$name" || die "cannot download $name from $url"
  want=$(awk -v n="$name" '$2 == n { print $1 }' "$tmp/SHA256SUMS")
  [ -n "$want" ] || die "the release lists no checksum for $name; nothing was installed"
  got=$(sums "$tmp/$name")
  [ "${got%% *}" = "$want" ] || die "$name does not match its checksum; nothing was installed"
  # next to the old version, so that putting it in place is only renaming
  [ -d "$dir" ] || { mkdir -p "$dir"; made=1; }
  new=$(mktemp -d "$dir/.new.XXXXXX")
  tar -xzf "$tmp/$name" -C "$new"
  "$new/tools/ore" run "$new/examples/hello.ore" < /dev/null || die "this version does not run on this machine; nothing was changed"
  (cd "$new" && find * -type f) > "$tmp/files"
  (cd "$new" && sums $(cat "$tmp/files") > .ore-installed)
  # files of the old version that are still as it made them; the first release left no list: take all that we replace
  : > "$tmp/ours"
  if [ -s "$mark" ]; then (cd "$dir" && sums $(sed 's/^[^ ]* [ *]//' "$mark")) 2> /dev/null | grep -Fx -f "$mark" | sed 's/^[^ ]* [ *]//' > "$tmp/ours" || :
  elif [ -e "$mark" ]; then cp "$tmp/files" "$tmp/ours"; fi
  trap '' INT TERM HUP
  while read -r f; do
    if [ -f "$dir/$f" ] && ! grep -Fxq "$f" "$tmp/ours" && ! cmp -s "$dir/$f" "$new/$f"; then
      to=$f.mine; n=1
      while [ -e "$dir/$to" ]; do n=$((n + 1)); to=$f.mine$n; done
      mv "$dir/$f" "$dir/$to"
      say "You had changed $f: your version is now $to"
    fi
    case $f in */*) mkdir -p "$dir/${f%/*}";; esac
    mv -f "$new/$f" "$dir/$f"
  done < "$tmp/files"
  while read -r f; do grep -Fxq "$f" "$tmp/files" || rm -f "${dir:?}/$f"; done < "$tmp/ours"
  mv -f "$new/.ore-installed" "$mark"; made=
  say "Ore $(cat "$dir/VERSION") is installed in $dir. Add it to your PATH:"
  say "  export PATH=\"$dir/tools:\$PATH\""
}
main
