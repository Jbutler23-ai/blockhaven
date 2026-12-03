# Disk images, snapshots and recovery

The goal is a filesystem implemented in Python that owns its disk format and can explain what happened after a failed write. An offline browser inspector would show files, directories, snapshots, allocated ranges and the recovery log. This is not an OS driver and does not need FUSE or administrator access.

The hard part is coordinating allocation, directory updates, journal records and shared snapshot blocks. A rename or write must become visible as one transaction. Acknowledged commits must survive a simulated crash. Old snapshots must keep their bytes until deleted, and reclaiming space must not release blocks still referenced elsewhere.

## What exists

Only an in-memory first-fit allocator and a separate bitmap auditor. It has no durability or transaction claims. The generated tests compare 500 operations with a cell-array model and deliberately feed the auditor damaged layouts.

## Build toward

- A versioned disk format with directory indexes, extents, checksums and a format inspector.
- Copy-on-write file data and metadata, atomic rename/write transactions and named snapshots.
- A commit journal, explicit flush barriers and recovery that can tell a complete commit from a partial write.
- Concurrent snapshot readers, a serialized commit path and safe reclamation after snapshot deletion.
- A filesystem checker that walks ownership from live roots rather than trusting allocation metadata.
- A browser inspector and a scripted workload runner. All file content and directory names are generated.

Start with a deliberately slow logical model and a simulated block device. Model dropped writes, torn sectors, delayed writes and reordering before flush barriers. A successful flush is the boundary of the stated durability model. Do not infer guarantees about arbitrary hardware from these tests.

## Checks

Enumerate short create/write/rename/snapshot/delete histories on small volumes. After every operation and every injected crash point, compare recovered trees and file bytes with the separate logical model. Recovery may expose the previous or new state for an unacknowledged commit; acknowledged commits must be present. No reachable block may be free, and no allocated block may have unexplained owners.

Run the checker against damaged lengths, pointers, checksums and log tails. It must reject or report damage without quietly presenting mixed transaction states. Repeated recovery must not change the recovered result.

## Proposed scale run

Use Linux, Python 3.12, four CPU cores and 16 GiB host memory, with the application capped at 2 GiB. Record the CPU, filesystem, Python build, actual RSS and physical image size with each result. No network, GPU or personal files are needed.

Target a 1 TiB logical sparse image, one million files and 100 snapshots. The logical size is not a claim that a terabyte is stored physically. A generator with seed 413 should distribute exactly 400,000 empty files, 599,000 files of 4 KiB and 1,000 files of 1 MiB across ten thousand directories. Initial file data totals 3,502,080,000 bytes. The 8 GiB physical allocation limit includes metadata, retained snapshot data and the journal.

Create 100 snapshots of the initial state and perform 1,000 warm-up metadata lookups. Then run 10,000 measured operations alternating a lookup and replacement of one generated 4 KiB file. Select files from the 4 KiB group using seed 413. Every hundredth operation also replaces the oldest snapshot in the same transaction, keeping 100 live snapshots. At most 5,000 new 4 KiB file versions are written during this phase, before reclamation.

On a documented local SSD, proposed p95 targets are 20 ms for a cached metadata lookup and 100 ms for a small committed transaction, including snapshot changes and the required flush. Report recovery time, disk amplification and unreclaimed space separately. A memory or disk limit breach is a failed run, not an omitted sample.

These are future targets. The starter has not run them. The full storage, recovery and snapshot systems remain to be built across multiple sessions.
