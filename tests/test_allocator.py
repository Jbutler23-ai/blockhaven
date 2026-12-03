import random
import unittest

from blockhaven import Allocator, Extent, audit


class AllocationTests(unittest.TestCase):
    def test_reuses_lowest_gap(self):
        allocator = Allocator(12)
        self.assertEqual(allocator.allocate("a", 3), Extent(0, 3))
        allocator.allocate("b", 4)
        allocator.allocate("c", 2)
        allocator.release("b")
        self.assertEqual(allocator.allocate("d", 2), Extent(3, 2))
        self.assertEqual(allocator.allocate("e", 2), Extent(5, 2))
        self.assertEqual(audit(12, allocator.layout().items()), 3)

    def test_full_map_and_failed_call_leave_layout_unchanged(self):
        allocator = Allocator(4)
        allocator.allocate("full", 4)
        before = allocator.layout()
        with self.assertRaises(MemoryError):
            allocator.allocate("extra", 1)
        self.assertEqual(allocator.layout(), before)
        allocator.release("full")
        self.assertEqual(allocator.allocate("again", 4), Extent(0, 4))

    def test_free_space_can_be_fragmented(self):
        allocator = Allocator(6)
        for name in "abc":
            allocator.allocate(name, 2)
        allocator.release("a")
        allocator.release("c")
        with self.assertRaises(MemoryError):
            allocator.allocate("d", 3)
        self.assertEqual(audit(6, allocator.layout().items()), 4)

    def test_returned_layout_is_not_mutable_internal_state(self):
        allocator = Allocator(4)
        allocator.allocate("a", 2)
        allocator.layout().clear()
        self.assertEqual(allocator.layout(), {"a": Extent(0, 2)})

    def test_invalid_requests(self):
        for value in (0, -1, True, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Allocator(value)
        allocator = Allocator(10)
        for length in (0, -1, True, 2.5):
            with self.subTest(length=length), self.assertRaises(ValueError):
                allocator.allocate("bad", length)
        self.assertEqual(allocator.layout(), {})
        allocator.allocate("a", 1)
        with self.assertRaises(ValueError):
            allocator.allocate("a", 2)
        with self.assertRaises(ValueError):
            allocator.allocate("", 1)
        with self.assertRaises(KeyError):
            allocator.release("absent")

    def test_auditor_rejects_bad_layouts(self):
        layouts = [
            [("a", Extent(0, 3)), ("b", Extent(2, 1))],
            [("a", Extent(4, 2))],
            [("a", Extent(-1, 1))],
            [("a", Extent(0, 0))],
            [("a", Extent(0, 1)), ("a", Extent(2, 1))],
        ]
        for layout in layouts:
            with self.subTest(layout=layout), self.assertRaises(ValueError):
                audit(5, layout)

    def test_generated_operations_against_cell_array(self):
        rng = random.Random(413)
        allocator = Allocator(37)
        cells = [None] * 37
        live = []
        for step in range(500):
            if live and rng.random() < 0.4:
                owner = rng.choice(live)
                allocator.release(owner)
                live.remove(owner)
                cells = [None if value == owner else value for value in cells]
            else:
                owner, length = str(step), rng.randint(1, 9)
                starts = [i for i in range(38 - length)
                          if all(value is None for value in cells[i:i + length])]
                if starts:
                    self.assertEqual(allocator.allocate(owner, length).start, starts[0])
                    cells[starts[0]:starts[0] + length] = [owner] * length
                    live.append(owner)
                else:
                    with self.assertRaises(MemoryError):
                        allocator.allocate(owner, length)
            observed = [None] * 37
            for owner, extent in allocator.layout().items():
                observed[extent.start:extent.end] = [owner] * extent.length
            self.assertEqual(observed, cells)
            self.assertEqual(audit(37, allocator.layout().items()), cells.count(None))


if __name__ == "__main__":
    unittest.main()
