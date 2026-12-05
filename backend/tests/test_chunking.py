import unittest

from src.chunking import chunks


class ChunkingTests(unittest.TestCase):
    def test_splits_items_into_batches_of_at_most_25(self) -> None:
        values = list(range(52))

        result = list(chunks(values))

        self.assertEqual([len(batch) for batch in result], [25, 25, 2])
        self.assertEqual([item for batch in result for item in batch], values)

    def test_empty_input_produces_no_batches(self) -> None:
        self.assertEqual(list(chunks([])), [])

    def test_rejects_non_positive_batch_size(self) -> None:
        with self.assertRaises(ValueError):
            list(chunks([1], size=0))


if __name__ == "__main__":
    unittest.main()
