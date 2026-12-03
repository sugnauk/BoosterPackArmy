#!/usr/bin/env bash
# Build the slim Godot web export template (release, no threads) from a Godot source checkout.
#
#   tools/web_build/build_template.sh <godot-source-dir> <output.zip>
#
# Needs emsdk 3.1.64 activated (emcc on PATH) and scons. Uses tools/web_build/custom.py for the options and
# tools/web_build/profile.gdbuild (classes the game never uses) as the build profile. The output zip is what the
# "Web" export preset's custom_template/release expects. CI runs this; see .github/workflows/pages.yml.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "$1" && pwd)"
OUT="$(mkdir -p "$(dirname "$2")" && cd "$(dirname "$2")" && pwd)/$(basename "$2")"
JOBS="${JOBS:-$(nproc)}"

cd "$SRC"
# lto must be on the command line: production=yes resets it to the platform default (thin on web) otherwise.
scons platform=web target=template_release production=yes lto=full profile="$HERE/custom.py" build_profile="$HERE/profile.gdbuild" -j"$JOBS"
cp bin/godot.web.template_release.wasm32.nothreads.zip "$OUT"
echo "slim template: $OUT"
unzip -l "$OUT"
