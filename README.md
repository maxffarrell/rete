# Rete

Experimental Git plumbing in [Blood](https://github.com/anomalyco/blood), named after
the rete mirabile, a branching network of blood vessels in animals.

## Linked Git CLI

The Linux x86-64 build below compiles [Git 2.56.1](https://github.com/git/git/tree/03b41523c576f26ad34085378717a0c1b287470f)
and links a Blood static library into the executable. It runs Git commands
in-process and installs its own Git helpers under `.build/runtime`. The
installation stays in this checkout. No system Git binary is overwritten.

```sh
sh hybrid/build.sh
.build/runtime/bin/rete status
python3 hybrid/compare.py
sh hybrid/test.sh
# Optional full upstream shell suite
sh hybrid/test.sh --all
```

Requires Git, Blood 0.0.19, Clang 19, a C compiler, make, Perl with prove,
and the development packages for curl, expat, OpenSSL and zlib. The default
test selection covers 23 upstream scripts and 424 separate CLI comparisons
with stock Git across SHA-1 and SHA-256 repositories. Git skips some cases
when optional dependencies are absent. The build disables gettext, Tcl/Tk
and Rust features. Full Git parity and a complete rewrite remain open goals.

| Path | Blood implementation | Retained from Git |
|---|---|---|
| hash-object | Option combinations, input ordering and path mode | CLI parsing, filters, object validation, hashing, reads and writes |
| stripspace and commit messages | Whitespace cleanup and comment removal | Buffer ownership and configuration |
| check-ref-format | Slash normalization | Reference validation and branch resolution |
| Other commands | Shared cleanup where called | Upstream implementation |

The linked CLI uses Git's hashing implementation. The standalone prototype's
parallel hashing results below do not measure the linked CLI.

## Standalone benchmark

The standalone prototype implements `hash-object --no-filters [--] [FILE...]` for SHA-1 blobs. It computes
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

## Collision detection

The C bridge links unmodified [SHA1DC](https://github.com/cr-marcstevens/sha1collisiondetection/tree/a06f1adbe5522f3c939cd6a3f13d5ec7f4c1a988/lib)
under its [MIT license](vendor/sha1dc/LICENSE.txt). Rete follows
[Git's handling](https://github.com/git/git/blob/v2.56.1/sha1dc_git.c)
by disabling replacement hashes, keeping detection enabled, and failing with
status 128 instead of printing an ID for a flagged message.

The two SHA-mbles test inputs are hex encodings of the upstream test fixtures at
the same revision. Unit tests feed them directly through the detector because
adding a Git blob header changes the message. The benchmark separately compares
1,175 Git-framed outputs, including 140 edge cases, byte for byte against Git.

## Measurements

Both executables used SHA1DC. Median milliseconds per invocation over 30 pairs
after two warmups, alternating order, warm cache, stdout redirected to /dev/null.
Each batch runs in one process per tool. The host reported nine available CPUs.

| Workload | Git (ms) | Rete (ms) | Git time / Rete time |
| --- | ---: | ---: | ---: |
| 1 KiB | 2.015 | 1.246 | 1.62× |
| 1,000 × 1 KiB | 12.049 | 8.836 | 1.36× |
| 1 MiB | 5.249 | 4.746 | 1.11× |
| 16 MiB | 48.032 | 55.251 | 0.87× |
| 32 × 1 MiB | 100.727 | 29.366 | 3.43× |

At 16 or more paths, Rete hashes independent files on a worker pool and emits
IDs in argument order. Files of 64 KiB and above use read-only memory mapping.
The batch improvement uses more CPU cores. Single-file results vary with host
load, process startup and compiler settings. These timings measure CLI wall time
for one command and cannot establish a language-wide advantage.

## Limits

Use stable regular files with UTF-8 paths up to 256 MiB per file. Concurrent
truncation of a memory-mapped file can crash the process. No stdin, extra flags,
repository discovery, SHA-256, filters, or object writes. Error wording differs
from Git. This is experimental software.

### Optional GCC comparison on Linux

Run `sh build-gcc.sh` then `python3 bench.py ./rete-gcc`. The script builds
the same SHA1DC and bridge with GCC and runs the Blood tests in an isolated
directory. Blood still uses Clang. This leaves the default executable intact.
Compare repeated runs on the same host before choosing a compiler.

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

### Full suite baseline

On the development host, the linked build's full upstream shell run reported
33,154 tests in 1,059 scripts, including skips. Five scripts reported 89
failures. The same five scripts on an unmodified Git build at the pinned
revision failed on exactly the same cases. This host restricts Unix sockets.
Hosted CI runs those five scripts in addition to the 23 default scripts.

| Upstream test | Local failing cases in both builds |
|---|---|
| t0052 simple IPC | 1–9 |
| t0301 credential cache | 1–52 |
| t7528 signed commits with SSH | 2 |
| t9210 Scalar | 2–4, 7–10, 12–17, 20, 22 |
| t9211 Scalar clone | 2–9, 11–14 |

These counts are specific to this host and prerequisite set. A matching
failure is still a failed test. No failing cases are suppressed by the runner.
