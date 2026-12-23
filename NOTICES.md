# License and attribution

Rete's original code and test adaptations are distributed under
**GPL-2.0-only**. See [COPYING](COPYING) for Git's version notice and full
license. Copyright 2026 Rete contributors. This independent project is not
affiliated with the Git project.

- **Git** © Linus Torvalds and the Git contributors, GPL-2.0-only.
  [Git v2.56.1](https://github.com/git/git/tree/v2.56.1) supplied the reference
  behavior and tests. On December 22, 2026, Rete contributors adapted
  [t1007-hash-object.sh](https://github.com/git/git/blob/v2.56.1/t/t1007-hash-object.sh)
  and [t0013-sha1dc.sh](https://github.com/git/git/blob/v2.56.1/t/t0013-sha1dc.sh)
  to Python, replacing the Git shell harness with temporary repositories and
  direct comparisons, and extending the raw collision test to both PDFs and
  SHA-mbles. Git's executable is used as an independent test oracle.
- **SHA1DC** © 2017 Marc Stevens and Dan Shumow, [MIT](vendor/sha1dc/LICENSE.txt).
  [Pinned upstream revision](https://github.com/cr-marcstevens/sha1collisiondetection/tree/a06f1adbe5522f3c939cd6a3f13d5ec7f4c1a988).
  The library files retain their original notices. The same credit and MIT
  terms apply to the detector translations on the pure Blood branch.
  Embedded SHA-mbles test data comes from upstream's test directory. SHAttered
  test PDFs are downloaded only for verification.
- **Blood** © 2026 Anomaly, [MIT](notices/Blood-MIT.txt).
  [Compiler and standard library](https://github.com/anomalyco/blood/tree/v0.0.19).
  See also [Blood's third-party notices](https://github.com/anomalyco/blood/blob/v0.0.19/THIRD-PARTY-NOTICES.md).

## Linked Git build

On December 23, 2026, Rete contributors adapted Git 2.56.1
[builtin/hash-object.c](https://github.com/git/git/blob/v2.56.1/builtin/hash-object.c)
(copyright 2005 Linus Torvalds and Junio C Hamano),
[builtin/check-ref-format.c](https://github.com/git/git/blob/v2.56.1/builtin/check-ref-format.c)
and [strbuf.c](https://github.com/git/git/blob/v2.56.1/strbuf.c)
(copyright Git contributors). The translated functions, patch and glue under
`hybrid/` use GPL-2.0-only. The build obtains the corresponding Git source
at commit `03b41523c576f26ad34085378717a0c1b287470f`. It retains upstream
notices. Source for the modifications and their build instructions is in this
repository. Git's individual third-party components keep their original terms.
