/* SPDX-License-Identifier: GPL-2.0-only */
#include "retecore.h"
struct rete_io {
    void (*visit)(struct rete_io *, int32_t, int32_t);
};
void rete_hash_input(uint64_t, int32_t, int32_t);

static inline void rete_enter(void)
{
    if (blood_thread_enter())
        die("cannot register Blood runtime");
}

static inline void rete_check(void)
{
    if (blood_last_trap_code())
        die("Blood runtime failure: %s", blood_last_trap_msg());
}
