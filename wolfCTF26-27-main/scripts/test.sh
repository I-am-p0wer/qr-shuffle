#!/bin/sh
set -eu
tmp=$(mktemp -d)
go build -o "$tmp/wolf" ./cmd/wolf
cp -R config.yml templates "$tmp/"
cd "$tmp"
git init -q
./wolf new crypto superot --dynamic-attachment --remote
./wolf new web sample --remote
./wolf new misc fixed --attachment
./wolf new osint paper
./wolf validate
if ./wolf new crypto superot; then exit 1; fi
if ./wolf validate web/sample --release; then exit 1; fi
./wolf build misc/fixed
git check-ignore crypto/superot/distfiles/sample
if git check-ignore misc/fixed/distfiles/sample; then exit 1; fi
sed -e 's/authors: \[\]/authors: [test]/' -e 's/description: |/description: test/' -e 's/descriptionJa: |/descriptionJa: テスト/' web/sample/task.yml > task.yml
mv task.yml web/sample/
./wolf validate web/sample --release
