#!/bin/sh
# Rebuild the pre-port C baselines from the exact GitHub parent revision.
set -eu
cd "$(dirname "$0")"
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git archive 02fd9d019c64262e54621f5ccb713419f5b39c65 > "$work/base.tar"
cd "$work"
tar xf base.tar
blood build --release -o rete
blood test
sh build-gcc.sh
cp rete "$root/rete-c"
cp rete-gcc "$root/rete-gcc"
