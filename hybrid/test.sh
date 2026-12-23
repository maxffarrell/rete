#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
cd "$(dirname "$0")/../.build/git/t"
if [ "${1:-}" = --all ]; then
    exec prove -j"${JOBS:-4}" ./t[0-9]*.sh
fi
exec prove -j"${JOBS:-4}" ./t0000*.sh ./t0001*.sh ./t0013*.sh ./t0030*.sh \
  ./t1007*.sh ./t1402*.sh ./t2018*.sh ./t3200*.sh ./t3321*.sh ./t3700*.sh \
  ./t4002*.sh ./t4202*.sh ./t5510*.sh ./t5516*.sh ./t5601*.sh ./t7004*.sh \
  ./t750[01234]*.sh ./t7508*.sh ./t7600*.sh
