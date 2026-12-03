import argparse
import json
from dataclasses import asdict

from .allocator import Allocator, audit


def main() -> None:
    parser = argparse.ArgumentParser(description="Try an in-memory block allocation.")
    parser.add_argument("--blocks", type=int, default=24)
    args = parser.parse_args()
    try:
        allocator = Allocator(args.blocks)
        allocator.allocate("index", 3)
        allocator.allocate("drawing", 8)
        allocator.allocate("notes", 5)
        allocator.release("drawing")
        allocator.allocate("replacement", 4)
        layout = allocator.layout()
        print(json.dumps({
            "blocks": args.blocks,
            "allocations": {key: asdict(value) for key, value in sorted(layout.items())},
            "free_blocks": audit(args.blocks, layout.items()),
        }, indent=2))
    except (ValueError, MemoryError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
