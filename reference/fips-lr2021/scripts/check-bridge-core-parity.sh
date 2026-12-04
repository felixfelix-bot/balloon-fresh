#!/usr/bin/env bash
# Verify the vendored bridge-core source in the FIPS fork tree matches the
# canonical balloon-fresh copy byte-for-byte. Run from the balloon-fresh
# repository root (or any worktree of it) after bootstrap-fips.sh.
#
# Exits 0 with "bridge-core parity: OK" when identical; exits 1 naming the
# mismatching file otherwise. No network access.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fipsroot="$(cd "$here/.." && pwd)"                 # reference/fips-lr2021 (fork root)
bfroot="$(cd "$here/../../.." && pwd)"            # balloon-fresh worktree root
fips="${FIPS_DIR:-$fipsroot/build/fips}"

fail=0
for rel in src/lib.rs Cargo.toml; do
  canonical="$bfroot/libraries/bridge-core/$rel"
  vendored="$fips/crates/bridge-core/$rel"
  if [ ! -f "$canonical" ]; then
    echo "check-bridge-core-parity: missing canonical $canonical" >&2
    fail=1
    continue
  fi
  if [ ! -f "$vendored" ]; then
    echo "check-bridge-core-parity: missing vendored $vendored" >&2
    fail=1
    continue
  fi
  # The vendored Cargo.toml adds a [lib] section so the crate drops into the
  # fork's workspace; normalize it away before comparing.
  if [ "$rel" = "Cargo.toml" ]; then
    if ! diff -q <(grep -v -e '^\[lib\]$' -e '^name = "bridge_core"$' -e '^path = "src/lib.rs"$' -e '^$' "$vendored") \
                  <(grep -v -e '^$' "$canonical") >/dev/null; then
      echo "check-bridge-core-parity: $rel differs (beyond the vendored [lib] block)" >&2
      fail=1
    fi
  elif ! cmp -s "$canonical" "$vendored"; then
    echo "check-bridge-core-parity: $rel differs:" >&2
    diff -u "$canonical" "$vendored" | head -20 >&2 || true
    fail=1
  fi
done

if [ "$fail" -ne 0 ]; then
  exit 1
fi
echo "bridge-core parity: OK (vendored == canonical, pin $(awk '/^fork_commit:/{print $2}' "$root/fips/fips-pin.txt"))"
