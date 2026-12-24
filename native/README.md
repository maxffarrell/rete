# Omega Rete on Linux x86-64

This branch builds a standalone replacement for Rete's SHA-1 regular-file mode. The Omega CLI handles argument validation, file opens, the 64 KiB read/map decision, blob headers, hex output and ordered errors. It links the same bridge.c and vendored SHA1DC as Blood. No subprocess, pipe, temporary data file or Git call is used at runtime. The Blood sources remain for comparison.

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

The stock compiler produces a standalone image without the C import used here. A private build redirects the read operation to a synchronous host adapter. Only use this compiler configuration for the included frontend. The bounded span selects a request. 24 bytes requests metadata (length at byte 16), 65,536 reads a small regular file, and 65,560 submits the header and payload for hashing, returning a 20-byte ID. The C host maps and unmaps larger inputs directly. The adapter is linked into the executable at build time. The fixed-address non-PIE layout and compiler-specific backend changes make this an experimental Linux x86-64 build. Revalidate before updating either compiler.

Scope matches the repository's documented hash-object --no-filters [--] [FILE...] mode for stable regular files up to 256 MiB. The tests compare IDs, order, exit codes, stderr presence and absence of writes. Diagnostic text differs. No claim of general Git parity, SHA-256 repositories, stdin, filters or object writes. Both new CLIs run serially. Blood dispatches four workers from 16 files onward.

## Results

AMD EPYC 9V74 shared host, Linux 6.18.64, Git 2.56.1, Blood 0.0.21 release with the GCC detector (build-gcc.sh), Clang 19.1.7 and GCC 14.2.0. All three Rete builds use the same detector sources. The paired suite used Metal cef6953ad8234e7e7a482bd587751843e0406476 and Omega 79dcf3b54575780ab960d817bcd6ef8a397f74dc.

Medians of 21 shuffled rounds after two warmups per workload, deterministic binary data, warm page cache. All 840 timed and 80 warmup commands matched Git byte for byte. Each command is one process. CLOCK_MONOTONIC covers fork through wait4, including startup and output. The meter records Linux ru_maxrss per command, including resident mapped file pages. These are medians of process peaks, not snapshots or heap allocations. Kernel accounting is coarse for small processes. Small timing differences on a shared host are inconclusive.

Metal leads at 4 KiB and 1 MiB. At 16 MiB the four medians are within 2%. Blood leads on both batches with higher peak RSS for concurrent mappings.

## Elapsed time (ms)

| Bytes per file | Files | Git | Blood | Metal | Omega |
|---:|---:|---:|---:|---:|---:|
| 0 | 1 | 1.506 | 1.082 | 0.868 | 0.926 |
| 4096 | 1 | 1.467 | 1.008 | 0.770 | 0.891 |
| 65535 | 1 | 1.488 | 1.197 | 0.977 | 0.929 |
| 65536 | 1 | 1.428 | 1.167 | 0.907 | 0.907 |
| 65537 | 1 | 1.450 | 1.050 | 0.886 | 0.922 |
| 1048576 | 1 | 3.797 | 3.496 | 3.166 | 3.398 |
| 16777216 | 1 | 40.211 | 39.690 | 39.853 | 40.219 |
| 67108864 | 1 | 167.718 | 156.505 | 165.902 | 160.092 |
| 4096 | 256 | 5.366 | 2.812 | 4.649 | 4.567 |
| 1048576 | 16 | 42.934 | 18.469 | 41.256 | 41.341 |

## Peak RSS (KiB)

| Bytes per file | Files | Git | Blood | Metal | Omega |
|---:|---:|---:|---:|---:|---:|
| 0 | 1 | 1408 | 1132 | 384 | 512 |
| 4096 | 1 | 1408 | 1132 | 384 | 512 |
| 65535 | 1 | 1408 | 1136 | 512 | 512 |
| 65536 | 1 | 1408 | 1132 | 384 | 512 |
| 65537 | 1 | 1408 | 1172 | 384 | 512 |
| 1048576 | 1 | 2336 | 2072 | 1312 | 1436 |
| 16777216 | 1 | 17704 | 17412 | 16684 | 16808 |
| 67108864 | 1 | 66856 | 66572 | 65820 | 65956 |
| 4096 | 256 | 1536 | 1380 | 384 | 512 |
| 1048576 | 16 | 2340 | 4780 | 1312 | 1456 |

## Reproduce the comparison

Build the two branches in separate checkouts, then build Blood using sh build-gcc.sh. Use these commands from a branch root. The checked-in [raw CSV](runs.csv) is the original run.

```sh
python3 native/run.py ./rete-gcc /path/to/metal/rete /path/to/omega/rete > new.csv
python3 native/report.py
```

The report reads native/runs.csv. Replace that file with new.csv to summarize another run.
