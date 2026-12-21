#!/bin/sh
set -eu
# 静的配布物の生成例。問題ディレクトリから実行します。
mkdir -p distfiles
cp -R rawdistfiles/. distfiles/
