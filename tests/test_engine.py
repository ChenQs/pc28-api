"""算法单元测试。

真实样本取自 pc2f.cc 接口，期号与号码为公开开奖数据。
"""

from __future__ import annotations

import unittest

from pc28 import (
    PC28Error,
    calculate,
    classify_ball,
    combo_of,
    parse_numbers,
    parity_of,
    shape_of,
    size_of,
)

# 期号 3511909：接口返回 9 / 8 / 9 = 26，big / even / pair / 极极极
SAMPLE_A = (2, 7, 13, 14, 22, 25, 28, 31, 36, 42, 43, 44, 49, 51, 54, 59, 65, 66, 67, 76)

# 期号 3511908：接口返回 8 / 9 / 6 = 23，big / odd / mixed / 极极边
SAMPLE_B = (9, 10, 14, 15, 17, 22, 28, 29, 36, 37, 43, 46, 47, 56, 65, 70, 73, 76, 79, 80)


class TestCalculate(unittest.TestCase):
    def test_matches_real_draw_a(self):
        result = calculate(SAMPLE_A)
        self.assertEqual(result.digits, (9, 8, 9))
        self.assertEqual(result.sum, 26)
        self.assertEqual(result.size, "big")
        self.assertEqual(result.parity, "even")
        self.assertEqual(result.combo, "pair")
        self.assertEqual(result.shape, "极极极")

    def test_matches_real_draw_b(self):
        result = calculate(SAMPLE_B)
        self.assertEqual(result.digits, (8, 9, 6))
        self.assertEqual(result.sum, 23)
        self.assertEqual(result.size, "big")
        self.assertEqual(result.parity, "odd")
        self.assertEqual(result.combo, "mixed")
        self.assertEqual(result.shape, "极极边")

    def test_sorted_numbers_do_not_mutate_input(self):
        numbers = list(SAMPLE_A)
        result = calculate(numbers)
        self.assertEqual(numbers, list(SAMPLE_A))
        self.assertEqual(result.sorted_numbers, tuple(sorted(SAMPLE_A)))

    def test_sum_range_is_always_0_to_27(self):
        for seed in range(0, 80, 3):
            numbers = tuple(((seed + i * 7) % 80) + 1 for i in range(20))
            result = calculate(numbers)
            self.assertGreaterEqual(result.sum, 0)
            self.assertLessEqual(result.sum, 27)

    def test_rejects_wrong_count(self):
        with self.assertRaises(PC28Error):
            calculate(SAMPLE_A[:19])
        with self.assertRaises(PC28Error):
            calculate(SAMPLE_A + (3,))

    def test_rejects_out_of_range(self):
        bad = list(SAMPLE_A)
        bad[0] = 0
        with self.assertRaises(PC28Error):
            calculate(bad)
        bad[0] = 81
        with self.assertRaises(PC28Error):
            calculate(bad)


class TestDimensions(unittest.TestCase):
    def test_size_boundary(self):
        self.assertEqual(size_of(13), "small")
        self.assertEqual(size_of(14), "big")
        self.assertEqual(size_of(0), "small")
        self.assertEqual(size_of(27), "big")

    def test_parity(self):
        self.assertEqual(parity_of(0), "even")
        self.assertEqual(parity_of(27), "odd")

    def test_combo_priority(self):
        # 豹子优先于对子
        self.assertEqual(combo_of((5, 5, 5)), "leopard")
        self.assertEqual(combo_of((5, 5, 7)), "pair")
        self.assertEqual(combo_of((1, 2, 3)), "straight")
        self.assertEqual(combo_of((0, 1, 2)), "straight")
        self.assertEqual(combo_of((7, 8, 9)), "straight")
        # 循环顺归杂六
        self.assertEqual(combo_of((8, 9, 0)), "mixed")
        self.assertEqual(combo_of((9, 0, 1)), "mixed")
        self.assertEqual(combo_of((1, 5, 9)), "mixed")

    def test_classify_ball(self):
        for n in (0, 1, 8, 9):
            self.assertEqual(classify_ball(n), "极")
        for n in (2, 3, 6, 7):
            self.assertEqual(classify_ball(n), "边")
        for n in (4, 5):
            self.assertEqual(classify_ball(n), "中")

    def test_shape_keeps_ball_order(self):
        self.assertEqual(shape_of((9, 8, 9)), "极极极")
        self.assertEqual(shape_of((8, 9, 6)), "极极边")
        # 顺序不同则形态不同，不做排序
        self.assertNotEqual(shape_of((0, 4, 1)), shape_of((0, 1, 4)))


class TestParseNumbers(unittest.TestCase):
    def test_separators(self):
        self.assertEqual(parse_numbers("1,2,3"), (1, 2, 3))
        self.assertEqual(parse_numbers("1 2 3"), (1, 2, 3))
        self.assertEqual(parse_numbers("1;2;3"), (1, 2, 3))
        self.assertEqual(parse_numbers(" 1 , 2 ,3 "), (1, 2, 3))


if __name__ == "__main__":
    unittest.main()
