// Rete Linux x86-64 host ABI. Each read span identifies one operation.
// No global processing state. The caller owns fd and scratch space.
#include <sys/mman.h>
#include <sys/stat.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
extern int rete_digest(const unsigned char *, size_t, const unsigned char *,
                       size_t, unsigned char *, size_t);

long host_read(int fd, unsigned char *buf, size_t span) {
    if (span == 24) {
        struct stat st;
        if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size < 0 ||
            st.st_size > 268435456) return -5;
        memcpy(buf + 16, &st.st_size, 8);
        return 24;
    }
    if (span == 65536) {
        size_t n = 0;
        while (n < span) {
            ssize_t r = read(fd, buf + n, span - n);
            if (r < 0 && errno == EINTR) continue;
            if (r < 0) return -5;
            if (!r) break;
            n += r;
        }
        return n;
    }
    if (span != 65560) return -22;
    size_t n;
    memcpy(&n, buf + 16, 8);
    size_t h = strnlen((char *)buf, 16);
    if (h == 16 || n > 268435456) return -22;
    unsigned char id[20], *p = buf + 24;
    if (n >= 65536) {
        p = mmap(NULL, n, PROT_READ, MAP_PRIVATE, fd, 0);
        if (p == MAP_FAILED) return -5;
    }
    int rc = rete_digest(buf, h + 1, p, n, id, sizeof id);
    if (n >= 65536) munmap(p, n);
    if (rc) return -5;
    memcpy(buf, id, sizeof id);
    return 20;
}
