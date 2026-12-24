// Start with a small parent to avoid inheriting the Python runner's peak RSS.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

static long long now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(2);
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    struct rusage usage;
    int status;
    long long start = now();
    pid_t pid = fork();
    if (pid < 0) return 2;
    if (!pid) {
        execv(argv[1], argv+1);
        _exit(127);
    }
    if (wait4(pid, &status, 0, &usage) != pid || status) return 1;
    fprintf(stderr,"%lld %ld\n", now() - start, usage.ru_maxrss);
    return 0;
}
