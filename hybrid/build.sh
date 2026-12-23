#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Build in an isolated directory. No system install and no Git executable shim.
set -eu
cd "$(dirname "$0")"
here=$PWD
root=$(dirname "$here")
out="$root/.build"
rev=03b41523c576f26ad34085378717a0c1b287470f
mkdir -p "$out"
if [ ! -d "$out/git/.git" ]; then
    git clone -q --depth=1 --branch v2.56.1 https://github.com/git/git.git "$out/git"
fi
src="$out/git"
test "$(git -C "$src" rev-parse HEAD)" = "$rev"
git -C "$src" diff --cached --quiet
if git -C "$src" diff --quiet; then
    git -C "$src" apply "$here/upstream.patch"
else
    git -C "$src" apply --reverse --check "$here/upstream.patch"
    git -C "$src" diff --no-color --abbrev=7 | cmp - "$here/upstream.patch"
fi
blood check
blood lint
blood build retecore --release --emit staticlib --emit-header "$src/retecore.h" -o "$out/librete.a"
cp bridge.c bridge.h "$src/"
cd "$src"
cc -O2 -I. -c bridge.c -o bridge.o
cp "$out/librete.a" .
ar r librete.a bridge.o
cat >config.mak <<'MAKE'
NO_GETTEXT = YesPlease
NO_TCLTK = YesPlease
NO_RUST = YesPlease
CFLAGS = -O2
prefix = $(abspath ../runtime)
EXTLIBS += $(CURDIR)/librete.a -ldl -lpthread -lm
MAKE
# Ensure that a change confined to the Blood archive relinks every consumer.
touch strbuf.c builtin/hash-object.c builtin/check-ref-format.c
make -j"${JOBS:-4}" all
make install
ln -sf git "$out/runtime/bin/rete"
"$out/runtime/bin/rete" version --build-options
