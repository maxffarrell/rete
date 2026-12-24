# Omega Rete on Linux x86-64

This branch builds a standalone replacement for Rete's SHA-1 regular-file mode. The Omega CLI handles argument validation, file opens, the parallel threshold, blob headers, hex output and ordered errors. It links the same bridge.c and vendored SHA1DC as Blood. No subprocess, pipe, temporary data file or Git call is used at runtime. The Blood sources remain for comparison.

## Build and test

Use Python 3.12, GNU binutils and GCC with glibc. Set OMEGA_ROOT to the absolute path of a clean [drakestapleton/omega-mv checkout](https://github.com/drakestapleton/omega-mv/tree/79dcf3b54575780ab960d817bcd6ef8a397f74dc) at 79dcf3b54575780ab960d817bcd6ef8a397f74dc. The build uses a temporary copy of compiler sources. Run from the repository root.

```sh
export OMEGA_ROOT=/absolute/path/to/compiler
python3 native/build.py
./rete hash-object --no-filters -- README.md
python3 native/test.py
```

The build writes ./rete. A subsequent Blood build with the same output name will replace it. The native test runs Git-derived comparisons, checks symlinks, FIFO and size-limit rejection, then rebuilds against a failing test double in a temporary directory to verify fail-closed behavior. The original tests/parity.py exercises the shared detector separately using Blood. Both branches passed the CLI tests, and the original detector suite matched 4,103 raw cases. No digest code or collision policy changed.

## Integration limits

The stock compiler produces a standalone image without the C import used here. A private build redirects the read operation to an in-process host adapter. Only use this compiler configuration for the included frontend. The bounded span selects a request. 24 bytes requests metadata (length at byte 16), 65,536 reads a small regular file, and 65,560 submits the header and payload for hashing, returning a 20-byte ID. The C host maps and unmaps larger inputs directly. The adapter is linked into the executable at build time. The fixed-address non-PIE layout and compiler-specific backend changes make this an experimental Linux x86-64 build. Revalidate before updating either compiler.

Scope matches the repository's documented hash-object --no-filters [--] [FILE...] mode for stable regular files up to 256 MiB. The tests compare IDs, order, exit codes, stderr presence and absence of writes. Diagnostic text differs. No claim of general Git parity, SHA-256 repositories, stdin, filters or object writes.

## Scheduling

The frontend selects the parallel path at 16 files after parsing options. A 26-byte host request starts four pthreads. The Metal or Omega producer opens and stats files, forms headers, then submits each descriptor and frame via a 25-byte request. Workers dynamically claim four files at a time and use private 64 KiB scratch buffers, switching to mmap at 64 KiB. The 24-job window limits outstanding descriptor duplicates. Results occupy one slot per input. A 20-byte request joins the workers on first use and returns successive IDs in input order. The CLI emits only the successful prefix before the first error. Pool creation failure falls back to serial processing.

Both ports use the same C worker implementation. Blood uses its own dynamic scheduler. The 4 in main.blood specifies files per chunk. The default pool reached ten total threads on this host. The Blood 4 control sets BLOOD_THREADS=4 and reached five total threads, matching the two new builds. Serial controls and Blood 4 are measured only at or above 16 files. Thread-count tests observed one thread at 15 files and five (producer plus four workers) at 16, 17 and 65 files. Tests also cover mixed sizes, 2,048 repeated paths, failures around the queue boundary and simulated detector rejection.

## Results

AMD EPYC 9V74 shared host, Linux 6.18.64, Git 2.56.1, Blood 0.0.21 release with the GCC detector (build-gcc.sh), Clang 19.1.7 and GCC 14.2.0. All three Rete builds use the same detector sources. The paired suite used Metal cef6953ad8234e7e7a482bd587751843e0406476 and Omega 79dcf3b54575780ab960d817bcd6ef8a397f74dc.

Medians of 21 shuffled rounds after two warmups per workload, deterministic binary data, warm page cache. All 1,638 timed and 156 warmup commands matched Git byte for byte. Each command is one process. CLOCK_MONOTONIC covers fork through wait4, including startup and output. The meter records Linux ru_maxrss per command, including resident mapped file pages. These are medians of process peaks, not snapshots or heap allocations. Kernel accounting is coarse for small processes. Small timing differences on a shared host are inconclusive.

Metal leads at 4 KiB and 1 MiB. At 16 MiB the four medians are within 2%. Blood leads on both batches with higher peak RSS for concurrent mappings.

For 64 × 1 MiB, four workers cut elapsed time about threefold versus the previous serial builds. Default Blood finished faster using a wider pool and roughly twice the peak RSS. At 16 × 4 KiB both ports lost time versus serial, so small batches can pay more in thread overhead than they gain from concurrency.

## Elapsed time (ms)

| Bytes per file | Files | Git | Blood | Blood 4 | Metal | Omega | Serial Metal | Serial Omega |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1 | 1.419 | 1.046 | — | 0.777 | 0.847 | — | — |
| 4096 | 1 | 1.506 | 1.175 | — | 0.798 | 0.779 | — | — |
| 65535 | 1 | 1.451 | 1.126 | — | 0.909 | 0.894 | — | — |
| 65536 | 1 | 1.549 | 1.086 | — | 0.903 | 0.953 | — | — |
| 65537 | 1 | 1.456 | 1.100 | — | 0.900 | 0.947 | — | — |
| 1048576 | 1 | 3.943 | 3.435 | — | 3.233 | 3.142 | — | — |
| 16777216 | 1 | 42.513 | 42.710 | — | 42.008 | 42.359 | — | — |
| 67108864 | 1 | 159.478 | 164.820 | — | 159.571 | 158.205 | — | — |
| 4096 | 16 | 1.619 | 1.781 | 1.901 | 1.229 | 1.424 | 0.960 | 1.186 |
| 4096 | 256 | 5.639 | 2.885 | 2.783 | 2.328 | 2.253 | 4.420 | 4.841 |
| 65536 | 64 | 12.509 | 6.462 | 5.985 | 5.762 | 5.660 | 11.485 | 11.083 |
| 1048576 | 15 | 37.752 | 37.616 | — | 37.218 | 36.256 | — | — |
| 1048576 | 16 | 40.445 | 17.641 | 17.979 | 17.469 | 17.459 | 40.034 | 40.251 |
| 1048576 | 17 | 46.453 | 18.525 | 18.219 | 17.024 | 18.089 | 42.615 | 44.899 |
| 1048576 | 64 | 154.898 | 35.449 | 53.642 | 53.691 | 55.246 | 158.795 | 166.251 |

## Peak RSS (KiB)

| Bytes per file | Files | Git | Blood | Blood 4 | Metal | Omega | Serial Metal | Serial Omega |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1 | 1408 | 1132 | — | 384 | 512 | — | — |
| 4096 | 1 | 1408 | 1136 | — | 384 | 512 | — | — |
| 65535 | 1 | 1408 | 1244 | — | 512 | 512 | — | — |
| 65536 | 1 | 1408 | 1132 | — | 384 | 512 | — | — |
| 65537 | 1 | 1408 | 1132 | — | 384 | 512 | — | — |
| 1048576 | 1 | 2340 | 2064 | — | 1312 | 1444 | — | — |
| 16777216 | 1 | 17704 | 17428 | — | 16672 | 16808 | — | — |
| 67108864 | 1 | 66852 | 66556 | — | 65836 | 65964 | — | — |
| 4096 | 16 | 1408 | 1248 | 1252 | 640 | 640 | 384 | 512 |
| 4096 | 256 | 1536 | 1376 | 1260 | 640 | 640 | 384 | 512 |
| 65536 | 64 | 1408 | 1264 | 1252 | 640 | 640 | 384 | 512 |
| 1048576 | 15 | 2344 | 2056 | — | 1328 | 1440 | — | — |
| 1048576 | 16 | 2340 | 4752 | 4728 | 4048 | 4192 | 1308 | 1444 |
| 1048576 | 17 | 2340 | 5444 | 4720 | 4208 | 4176 | 1308 | 1448 |
| 1048576 | 64 | 2340 | 8216 | 4852 | 4240 | 4160 | 1312 | 1436 |


## Reproduction

Build both branch heads in separate checkouts. Also build the previous [serial Metal](https://github.com/maxffarrell/rete/tree/a092da052da573726aa39482d84265c10c24ce2a) and [serial Omega](https://github.com/maxffarrell/rete/tree/8519f436f99882c5b65308da702851bd9b742843) versions. The same shuffled rounds include serial controls for workloads at or above 16 files. Run from a branch root with the Blood toolchain available.

```sh
sh build-gcc.sh
python3 native/run.py ./rete-gcc /path/to/metal/rete /path/to/omega/rete /path/to/serial-metal/rete /path/to/serial-omega/rete > new.csv
python3 native/report.py
```

The report reads the checked-in [raw measurements](runs.csv). Replace native/runs.csv with new.csv to summarize a fresh run.
