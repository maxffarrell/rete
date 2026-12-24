# Rete single-file blob benchmark

Measured on Linux x86-64, AMD EPYC 9V74, one shared environment. Git 2.56.1 and Rete at 73c5dfe (Blood 0.0.21, Clang 19.1.7, GCC 14.2.0 for the detector), Python 3.12.16.

Git and Rete run their actual hash-object --no-filters commands. The other five columns port the regular-file read loop and Git blob framing to a streaming architecture. The launcher opens and stats a file, passes its decimal length and regular-file stdin to a producer, and pipes its framed bytes to a second process running Rete's unchanged vendored SHA1DC with detection enabled. Producers use 64 KiB chunks. Blood reopens /dev/stdin. The launcher and shared consumer are C. The benchmark covers one stable regular file per invocation. No option parsing, parallel batches, error parity, mmap or production replacement is claimed. The producer assumes complete regular-file reads and blocking writes. The harness rejects failed commands, wrong lengths and wrong object IDs.

## Interpretation

The small executables help on short commands. At 16 MiB Omega and Rete are effectively tied. At 64 MiB the existing single-process paths win. This measures implementations, including process startup, piping and scheduler effects. The streaming Blood control helps isolate architecture changes. Small gaps on this shared host are inconclusive. No compiler ranking follows from these results.

## Median elapsed milliseconds

Two warmups and 15 shuffled paired rounds per size using deterministic random data in the page cache. CLOCK_MONOTONIC starts before opening the file or forking and stops after the children finish. Fixture generation and the outer launcher startup are excluded. All 840 measured IDs and 112 warmups matched Git.
| Bytes | Git | Rete | Blood | Metal | Omega | Sweat | BuildLang |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1.311 | 0.887 | 1.114 | 0.452 | 0.486 | 0.487 | 1.035 |
| 4096 | 1.288 | 0.887 | 1.096 | 0.505 | 0.660 | 0.434 | 1.047 |
| 65535 | 1.306 | 1.003 | 1.224 | 0.665 | 0.584 | 0.634 | 1.038 |
| 65536 | 1.441 | 0.980 | 1.181 | 0.651 | 0.581 | 0.646 | 1.167 |
| 65537 | 1.317 | 0.932 | 1.180 | 0.632 | 0.591 | 0.634 | 1.037 |
| 1048576 | 3.824 | 3.154 | 3.830 | 3.076 | 2.930 | 3.354 | 3.507 |
| 16777216 | 39.274 | 39.095 | 43.293 | 43.435 | 39.058 | 48.555 | 42.081 |
| 67108864 | 148.531 | 151.764 | 177.286 | 164.070 | 183.937 | 178.663 | 164.677 |

## Median peak RSS in KiB

Linux wait4, direct process or producer alone. The separate streaming consumer reported 256 KiB across runs. Zero readings are unavailable (dash) due to kernel accounting granularity. Mapped pages count toward RSS, including reclaimable file pages.

| Bytes | Git | Rete | Blood | Metal | Omega | Sweat | BuildLang |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1408 | 1132 | 812 | — | — | — | 640 |
| 4096 | 1408 | 1132 | 808 | — | — | — | 640 |
| 65535 | 1408 | 1172 | 936 | — | — | — | 640 |
| 65536 | 1408 | 1128 | 936 | — | — | — | 640 |
| 65537 | 1408 | 1128 | 932 | — | — | — | 640 |
| 1048576 | 2336 | 2064 | 932 | — | — | — | 640 |
| 16777216 | 17692 | 17404 | 936 | — | — | — | 640 |
| 67108864 | 66848 | 66572 | 940 | — | — | — | 640 |

## Median producer RSS snapshot in KiB

Separate untimed runs, three per size, reading smaps_rollup while the producer blocks writing to a 4 KiB pipe. Excludes consumer and pipe memory. These are snapshots, not peaks. Each output was compared byte for byte with a reference frame. Empty input cannot fill the pipe.

| Bytes | Git | Rete | Blood | Metal | Omega | Sweat | BuildLang |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4096 | — | — | 908 | 28 | 80 | 96 | 692 |
| 65535 | — | — | 964 | 84 | 80 | 96 | 692 |
| 65536 | — | — | 964 | 84 | 84 | 96 | 692 |
| 65537 | — | — | 964 | 84 | 80 | 100 | 688 |
| 1048576 | — | — | 964 | 84 | 80 | 96 | 692 |
| 16777216 | — | — | 964 | 84 | 84 | 96 | 692 |
| 67108864 | — | — | 964 | 80 | 80 | 96 | 688 |

## Reproduction

Use a SHA-1 checkout on Linux x86-64 with glibc, procfs, the above tools and these compilers on PATH.

- [Metal cef6953](https://github.com/ParkerrDev/metal-lang/tree/cef6953ad8234e7e7a482bd587751843e0406476), make metal
- [Omega b6b7135c7](https://github.com/drakestapleton/omega-mv/tree/b6b7135c7), seed/out/omc-x86_64 as omc, SHA256 a3af1fb6656b6653a81adce457d509b43318770600c21bb42accc6d5e12e67a4
- [Sweat 1.2.2](https://github.com/taserob/sweat-lang/releases/tag/v1.2.2)
- [BuildLang 2.11.2](https://github.com/HarperZ9/buildlang/releases/tag/v2.11.2), buildc with GCC

From this directory, the two Python measurement scripts overwrite their respective CSV files.

```sh
sh build.sh
python3 bench.py
python3 memory.py
python3 report.py
```
