# Rete

Experimental Git plumbing in [Blood](https://github.com/anomalyco/blood), named after
the rete mirabile, a branching network of blood vessels in animals.

Rete implements `hash-object --no-filters FILE...` for SHA-1 blobs. It computes
object IDs locally without invoking Git or writing objects. Blood handles Git framing,
file access, scheduling, and ordered output.

## Build and verify

Tested on Linux x86-64 with Blood 0.0.19, Clang 19, Git 2.56.1 and Python 3.12.16.

```sh
blood check && blood lint && blood test
blood build --release -o rete
./rete hash-object --no-filters main.blood
python3 bench.py
```

## Pure Blood detector experiment

The production manifest has no FFI declaration. The C bridge and vendor sources
are retained for independent test comparisons only. The port implements the mode
used by Git and Rete, with all 32 upstream checks and rejection on detection.
It does not expose SHA1DC's optional replacement hashing, callbacks, reduced-round
test mode or streaming C API. This is an experimental port, not a security audit.

Derived from [SHA1DC by Marc Stevens and Dan Shumow](https://github.com/cr-marcstevens/sha1collisiondetection/tree/a06f1adbe5522f3c939cd6a3f13d5ec7f4c1a988)
under the [MIT license](vendor/sha1dc/LICENSE.txt). The two embedded SHA-mbles
fixtures come from that revision. The extended test downloads SHA-256-pinned
upstream fixtures or accepts a local upstream test directory.

```sh
python3 tests/parity.py
# Full clone required for the exact pre-port baselines
sh build-gcc.sh
python3 bench.py ./rete ./rete-c
python3 bench.py ./rete ./rete-gcc
```

All 4,103 raw messages (including both SHAttered PDFs and both SHA-mbles files)
and 100,000 deterministic filter comparisons matched C. A separate check compared
1,175 Git-framed outputs against Git and C. Raw collision fixtures must be tested
without the Git header, which changes the message.

## Comparison with pre-port Rete

Linux x86-64, Blood 0.0.19, Clang 19. Two runs per compiler, each with two
warmups and 30 paired measurements in alternating order. Each value is median
C elapsed time divided by median Blood elapsed time. Above 1 favors Blood.

| Workload | Clang run 1 | Clang run 2 | GCC run 1 | GCC run 2 |
|---|---:|---:|---:|---:|
| 1 KiB | 0.98 | 0.98 | 0.93 | 0.96 |
| 1,000 × 1 KiB | 1.07 | 1.05 | 1.00 | 1.00 |
| 1 MiB | 1.02 | 1.03 | 0.95 | 1.01 |
| 16 MiB | 1.10 | 1.11 | 0.97 | 0.96 |
| 32 × 1 MiB | 1.14 | 0.93 | 1.15 | 1.07 |

These are end-to-end CLI timings. The improvement varies by workload and compiler.
Both versions parallelize batches of at least 16 paths and use memory mapping
from 64 KiB. No consistent overall win was demonstrated.

## Limits

Use stable regular files with UTF-8 paths up to 256 MiB per file. Concurrent
truncation of a memory-mapped file can crash the process. No stdin, extra flags,
repository discovery, SHA-256, filters, or object writes. Error wording differs
from Git. This is experimental software.

## Git compatibility suite

Run `python3 tests/git.py` after building. The tests compare IDs, exit status,
error presence, output order, and absence of object writes. The suite includes
empty input lists, the optional `--` delimiter, CRLF attributes, unusual paths,
missing files, binary data, and batch and mapping thresholds. Run
`python3 tests/parity.py` for raw SHA1DC decisions. It needs a C compiler and
downloads pinned upstream fixtures unless given a local fixture directory.

These cases adapt the relevant portions of Git's t1007 and t0013. They cover
the supported file-only SHA-1 mode. They do not establish compatibility with
Git's other commands, stdin, writes, or all diagnostics.

## License

GPL-2.0-only for Rete. See [COPYING](COPYING) and [credits and third-party
licenses](NOTICES.md) for Git contributors, Marc Stevens, Dan Shumow and Anomaly.
