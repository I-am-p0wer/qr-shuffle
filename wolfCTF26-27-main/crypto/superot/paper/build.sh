#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -f "$out"/superot.*; rmdir "$out"' EXIT
export SOURCE_DATE_EPOCH=1797465600
compile() {
    pdflatex -halt-on-error -interaction=nonstopmode -output-directory="$out" superot.tex >"$out/superot.console" || { tail -35 "$out/superot.console"; exit 1; }
}
compile
biber --output-directory "$out" "$out/superot.bcf"
compile
compile
if grep -E 'Overfull|undefined references|undefined citations|Citation .* undefined|Please .*run' "$out/superot.log"; then exit 1; fi
mkdir -p ../distfiles
cp "$out/superot.pdf" ../distfiles/superot.pdf
