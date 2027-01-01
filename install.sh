#!/bin/sh
# Installs Ore from a release on GitHub:
#
#   curl -fsSL https://raw.githubusercontent.com/Rock-Your-Day/Ore/main/install.sh | sh
#
# It downloads the package for this machine, checks its SHA-256 against the list of the release, unpacks it into ~/.ore
# and says what to add to PATH. It needs no rights of the system and changes nothing outside that directory.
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
  # Only what this script made is ever replaced: it marks its directory.
  if [ -e "$dir" ] && [ ! -f "$dir/.ore-installed" ]; then
    { [ -d "$dir" ] && [ -z "$(ls -A "$dir")" ]; } || die "$dir is not empty and was not made by this script; set ORE_HOME to another directory"
  fi
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  name=ore-$host.tar.gz
  fetch "$url/SHA256SUMS" "$tmp/SHA256SUMS" || die "cannot download from $url"
  fetch "$url/$name" "$tmp/$name" || die "cannot download $name from $url"
  want=$(awk -v n="$name" '$2 == n { print $1 }' "$tmp/SHA256SUMS")
  [ -n "$want" ] || die "the release lists no checksum for $name; nothing was installed"
  if command -v sha256sum > /dev/null 2>&1; then got=$(sha256sum "$tmp/$name"); else got=$(shasum -a 256 "$tmp/$name"); fi
  [ "${got%% *}" = "$want" ] || die "$name does not match its checksum; nothing was installed"
  mkdir "$tmp/new"
  tar -xzf "$tmp/$name" -C "$tmp/new"
  mkdir -p "$dir"
  : > "$dir/.ore-installed"
  for item in VERSION tools lib build examples docs README.md LICENSE NOTICE; do
    rm -rf "${dir:?}/$item"
    mv "$tmp/new/$item" "$dir/$item"
  done
  "$dir/tools/ore" run "$dir/examples/hello.ore" < /dev/null || die "the compiler in $dir does not run on this machine"
  say "Ore $(cat "$dir/VERSION") is installed in $dir. Add it to your PATH:"
  say "  export PATH=\"$dir/tools:\$PATH\""
}
main
