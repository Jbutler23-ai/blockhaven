# Blockhaven

A Python filesystem project that will keep files, snapshots and recovery records inside its own disk image. It will run as a normal program, without mounting a filesystem or changing the host OS.

The starter only allocates and releases contiguous blocks in memory. A separate bitmap checker catches overlaps and invalid extents. There are no files, snapshots, writes to disk or crash recovery yet.

## Try it

Python 3.11 or later. No runtime dependencies or installation needed.

```sh
python -m blockhaven
python -m unittest discover -s tests -v
```

The demo allocates a few named ranges, releases one and reuses part of the gap. Output is JSON. It doesn't create an image file.

Allocations use the first gap that fits. Failure leaves the map unchanged. Releasing an unknown name raises `KeyError`. The bitmap checker uses one byte per block and is only a small-case reference, not the planned large-volume checker.

The [plan](docs/plan.md) covers durable transactions, snapshots, recovery checks and the proposed size targets. Everything used for development will be generated locally.
