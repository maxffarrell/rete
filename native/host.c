// Rete Linux x86-64 host ABI. Each read span identifies one operation.
#include <sys/mman.h>
#include <sys/stat.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
extern int rete_digest(const unsigned char *, size_t, const unsigned char *,
                       size_t, unsigned char *, size_t);

static long file_op(int fd, unsigned char *buf, size_t span) {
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
// One producer (the language CLI), four consumers. Only the producer
// reads results, after joining. A ticket gives each worker a distinct slot.
#include <pthread.h>
#include <semaphore.h>
#include <stdatomic.h>
#include <stdlib.h>

enum { WORKERS = 4, CHUNK = 4, WINDOW = 24 };
struct job {
    int fd, failed;
    unsigned char frame[24];
};
static struct job *jobs;
static pthread_t threads[WORKERS];
static sem_t pending, space;
static atomic_size_t next;
static size_t submitted, capacity, emitted;
static int workers;

static void take(sem_t *s) {
    while (sem_wait(s)) if (errno != EINTR) _exit(128);
}

static void *worker(void *unused) {
    (void)unused;
    unsigned char scratch[65560];
    for (;;) {
        take(&pending);
        size_t start = atomic_fetch_add(&next, CHUNK);
        for (size_t idx=start; idx<start+CHUNK; idx++) {
            struct job *j = jobs + idx;
            if (j->fd < 0) return NULL;
            memcpy(scratch, j->frame, 24);
            size_t size;
            memcpy(&size, scratch + 16, 8);
            j->failed = (size < 65536 && file_op(j->fd, scratch+24, 65536) != (long)size)
                     || file_op(j->fd, scratch, 65560) != 20;
            if (close(j->fd)) j->failed = 1;
            if (!j->failed) memcpy(j->frame, scratch, 20);
            sem_post(&space);
        }
    }
}

static void finish(void) {
    for (int i=0; i<workers; i++) {
        // The first stop may follow a partial chunk. Others start fresh chunks.
        size_t stop = i ? (submitted/CHUNK+i)*CHUNK : submitted;
        jobs[stop].fd = -1;
        sem_post(&pending);
    }
    for (int i=0; i<workers; i++)
        if (pthread_join(threads[i], NULL)) _exit(128);
    workers = 0;
    sem_destroy(&pending);
    sem_destroy(&space);
}

long host_read(int fd, unsigned char *buf, size_t span) {
    if (span == 26) {
        // fd is the number of paths. Fall back to serial if resources are scarce.
        if (jobs || fd < 16 || fd > 2097152) return 0;
        capacity = fd;
        jobs = calloc(capacity+WORKERS*CHUNK, sizeof *jobs);
        if (!jobs) return 0;
        if (sem_init(&pending,0,0)) goto fallback;
        if (sem_init(&space,0,WINDOW)) {
            sem_destroy(&pending);
            goto fallback;
        }
        for (; workers<WORKERS; workers++) {
            if (pthread_create(&threads[workers], NULL, worker, NULL)) {
                finish();
                goto fallback;
            }
        }
        return WORKERS;
fallback:
        free(jobs);
        jobs = NULL;
        return 0;
    }
    if (span == 25) {
        if (!workers || submitted >= capacity) return -5;
        take(&space);
        struct job *j = &jobs[submitted];
        j->fd = fcntl(fd,F_DUPFD_CLOEXEC,3);
        if (j->fd < 0) {
            sem_post(&space);
            return -5;
        }
        memcpy(j->frame,buf,24);
        if (++submitted % CHUNK == 0) sem_post(&pending);
        return 25;
    }
    if (span == 20) {
        if (workers) finish();
        if (!jobs) return -5;
        if (emitted == submitted || jobs[emitted].failed) {
            long rc = emitted == submitted ? 0 : -5;
            free(jobs);
            jobs = NULL;
            return rc;
        }
        memcpy(buf,jobs[emitted++].frame,20);
        return 20;
    }
    return file_op(fd,buf,span);
}
