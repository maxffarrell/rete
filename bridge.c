#include <stddef.h>
#include "vendor/sha1dc/sha1.h"

// Each Blood slice crosses the ABI as a pointer and a size.
int rete_digest(const unsigned char *header, size_t hlen,
                const unsigned char *bytes, size_t len,
                unsigned char *out, size_t capacity)
{
    SHA1_CTX ctx;
    if (capacity != 20) return -1;
    SHA1DCInit(&ctx);
    SHA1DCSetSafeHash(&ctx, 0);
    if (hlen) SHA1DCUpdate(&ctx, (const char *)header, hlen);
    if (len) SHA1DCUpdate(&ctx, (const char *)bytes, len);
    return SHA1DCFinal(out, &ctx);
}
