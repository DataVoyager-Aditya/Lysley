import threading
import time
import unittest

from together import AT_ONCE, all_at_once


class AllAtOnce(unittest.TestCase):
    def test_the_answers_stay_in_order(self):
        self.assertEqual(all_at_once(lambda number: number * 2, range(30)), list(range(0, 60, 2)))
        self.assertEqual(all_at_once(str, []), [])

    def test_they_really_run_at_the_same_time(self):
        everybody_is_here = threading.Barrier(AT_ONCE, timeout=10)
        self.assertEqual(len(all_at_once(lambda number: everybody_is_here.wait(), range(AT_ONCE))), AT_ONCE)

    def test_one_inside_the_other(self):
        self.assertEqual(all_at_once(lambda one: sum(all_at_once(lambda two: one * two, range(10))), range(20)), [45 * one for one in range(20)])

    def test_after_a_failure_nothing_new_begins(self):
        begun, failed = [], threading.Event()

        def do(number):
            begun.append(number)
            if number == 0:
                failed.set()
                raise ValueError("no credits left")
            failed.wait(10)
            time.sleep(0.05)
        with self.assertRaisesRegex(ValueError, "no credits left"):
            all_at_once(do, range(500))
        self.assertLess(len(begun), 200)


if __name__ == "__main__":
    unittest.main()
