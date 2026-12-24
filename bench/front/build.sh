#!/bin/sh
set -eu
cd "$(dirname "$0")"
(cd ../.. && sh build-gcc.sh)
(cd blood && blood check && blood build --release -o ../bf)
metal build frame.kn --io -o met
omc <frame.om >om
chmod +x om
sweat build frame.swt --release --strip -o swt
buildc frame.bld -O 3 -o bld
gcc -Wall -O3 measure.c ../../vendor/sha1dc/sha1.c ../../vendor/sha1dc/ubc_check.c -o measure
