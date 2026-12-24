// Linux only. Start from a tiny C parent so Python's RSS isn't inherited.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <time.h>
#include "../../vendor/sha1dc/sha1.h"

static long long now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static int consume(size_t size, size_t header) {
    SHA1_CTX ctx;
    unsigned char id[20];
    char block[65536];
    size_t total = 0;
    SHA1DCInit(&ctx);
    SHA1DCSetSafeHash(&ctx, 0);
    for (;;) {
        ssize_t n = read(0, block, sizeof block);
        if (n < 0) return 1;
        if (!n) break;
        SHA1DCUpdate(&ctx, block, n);
        total += n;
    }
    if (total != size + header || SHA1DCFinal(id, &ctx)) return 128;
    for (int i = 0; i < 20; i++) printf("%02x", id[i]);
    puts("");
    return 0;
}

static long finish(pid_t p) {
    int status;
    struct rusage usage;
    if (wait4(p, &status, 0, &usage) != p || status) exit(1);
    return usage.ru_maxrss;
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    int stream = !strcmp(argv[1], "stream");
    int fd[2];
    char size[32];
    struct stat st;
    pid_t backend = 0;
    long long start = now();
    if (stream) {
        int f = open(argv[3], O_RDONLY);
        if (f < 0 || fstat(f, &st) || !S_ISREG(st.st_mode) ||
            st.st_size > 268435456 || dup2(f, 0) < 0 || pipe(fd)) return 2;
        close(f);
        snprintf(size, sizeof size, "%ld", (long)st.st_size);
        backend = fork();
        if (backend < 0) return 2;
        if (!backend) {
            close(fd[1]);
            if (dup2(fd[0], 0) < 0) return 2;
            close(fd[0]);
            return consume(st.st_size, 6 + strlen(size));
        }
        close(fd[0]);
    }
    pid_t child = fork();
    if (child < 0) return 2;
    if (!child) {
        if (stream) {
            if (dup2(fd[1], 1) < 0) return 2;
            close(fd[1]);
            execl(argv[2], argv[2], size, NULL);
        } else {
            execlp(argv[2], argv[2], "hash-object", "--no-filters", argv[3], NULL);
        }
        _exit(127);
    }
    if (stream) close(fd[1]);
    long rss = finish(child);
    long other = stream ? finish(backend) : 0;
    fprintf(stderr, "%lld %ld %ld\n", now()-start, rss, other);
}
