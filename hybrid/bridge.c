/* SPDX-License-Identifier: GPL-2.0-only */
#include "git-compat-util.h"
#include "bridge.h"

void rete_hash_input(uint64_t context, int32_t index, int32_t mode)
{
    struct rete_io *io = (struct rete_io *)(uintptr_t)context;
    io->visit(io, index, mode);
}
