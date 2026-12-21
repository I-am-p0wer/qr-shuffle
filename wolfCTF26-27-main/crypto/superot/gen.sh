#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p distfiles
if [ ! -s distfiles/superot.pdf ] || [ -n "$(find paper -type f -newer distfiles/superot.pdf -print -quit)" ]; then
    sh paper/build.sh
fi
cp rawdistfiles/chall.sage distfiles/chall.sage
