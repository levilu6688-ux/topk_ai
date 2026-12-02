import math
import unittest

from refmodel.topk_model import (
    EqualOrder,
    OutMode,
    bits_to_float,
    expected_job,
    float_to_bits,
    format_output,
    normalize_compare_bits,
    pack_beats,
    rank_values,
    round_slices,
)


class TopkModelTest(unittest.TestCase):
    def test_normalize_special_values(self):
        self.assertEqual(normalize_compare_bits(0x7FC0_1234), 0x7F80_0000)
        self.assertEqual(normalize_compare_bits(0xFFC0_1234), 0xFF80_0000)
        self.assertEqual(normalize_compare_bits(0x0000_0001), 0x0000_0000)
        self.assertEqual(normalize_compare_bits(0x8000_0001), 0x8000_0000)

    def test_sort_directions_and_original_bits(self):
        values = [float_to_bits(v) for v in (3.0, -1.0, 2.0, 8.0)]
        asc = rank_values(values, 2, descending=False)
        desc = rank_values(values, 2, descending=True)
        self.assertEqual([bits_to_float(x.value_bits) for x in asc], [-1.0, 2.0])
        self.assertEqual([bits_to_float(x.value_bits) for x in desc], [8.0, 3.0])

    def test_equal_order_is_explicit(self):
        values = [float_to_bits(1.0)] * 4
        older = rank_values(values, 4, descending=True, equal_order=EqualOrder.OLDER_FIRST)
        newer = rank_values(values, 4, descending=True, equal_order=EqualOrder.NEWER_FIRST)
        self.assertEqual([x.index for x in older], [0, 1, 2, 3])
        self.assertEqual([x.index for x in newer], [3, 2, 1, 0])

    def test_signed_nan_maps_to_signed_infinity(self):
        values = [0x7FC0_0001, float_to_bits(10.0), 0xFFC0_0001]
        result = rank_values(values, 3, descending=True)
        self.assertEqual([x.index for x in result], [0, 1, 2])
        self.assertEqual(result[0].value_bits, 0x7FC0_0001)

    def test_k_513_round_partition(self):
        values = [float_to_bits(float(i)) for i in range(600)]
        result = rank_values(values, 513, descending=True)
        rounds = round_slices(result)
        self.assertEqual([len(x) for x in rounds], [512, 1])
        self.assertEqual(result[0].index, 599)
        self.assertEqual(result[-1].index, 87)

    def test_k_513_output_is_segmented_per_round(self):
        values = [float_to_bits(float(i)) for i in range(600)]
        result = rank_values(values, 513, descending=True)
        words = format_output(result, OutMode.INDEX_THEN_VALUE)
        # round0: 512 index + 512 value; round1: 1 index + pad + 1 value + pad
        self.assertEqual(len(words), 1040)
        self.assertEqual(words[0], 599)
        self.assertEqual(words[1024], 87)
        self.assertEqual(words[1025:1032], [0] * 7)
        self.assertEqual(words[1032], result[-1].value_bits)

    def test_output_modes_and_lane_order(self):
        values = [float_to_bits(2.0), float_to_bits(1.0)]
        result = rank_values(values, 2, descending=True)
        words = format_output(result, OutMode.INDEX_THEN_VALUE)
        self.assertEqual(words[:2], [0, 1])
        packed = pack_beats(words)
        self.assertEqual(packed[0] & 0xFFFF_FFFF, 0)
        self.assertEqual((packed[0] >> 32) & 0xFFFF_FFFF, 1)

    def test_multibatch_isolation(self):
        batches = [[float_to_bits(1.0), float_to_bits(2.0)],
                   [float_to_bits(9.0), float_to_bits(3.0)]]
        output = expected_job(batches, 1, descending=True,
                              equal_order=EqualOrder.OLDER_FIRST,
                              out_mode=OutMode.INDEX_ONLY)
        self.assertEqual(output, [[1] + [0] * 7, [0] * 8])

    def test_illegal_shape(self):
        with self.assertRaises(ValueError):
            rank_values([], 1, descending=True)
        with self.assertRaises(ValueError):
            rank_values([0], 2, descending=True)


if __name__ == "__main__":
    unittest.main()
