#!/bin/sh
# Build the same Blood CLI with only the SHA1DC archive compiled by GCC.
set -eu
cd "$(dirname "$0")"
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp ./*.blood bridge.c "$work/"
cp -R vendor "$work/"
cd "$work"
gcc -O3 -fPIC -c bridge.c vendor/sha1dc/sha1.c vendor/sha1dc/ubc_check.c
ar rcs libdetector.a bridge.o sha1.o ubc_check.o
sed -i 's/common: Link.*/common: Link { lib_dirs: ["."], libs: ["detector"] } }/' package.blood
grep -Fq 'libs: ["detector"]' package.blood
blood build --release -o rete
blood test
cp rete "$root/rete-gcc"
