import random
import unittest
from collections import Counter
from shift_cover import first_cover


class TestFirstCover(unittest.TestCase):
    def check(self, targets, points, shifts, tile):
        points = set(points)
        truth = {}
        for t in targets:
            for s in shifts:
                if t-s in points:
                    truth[t] = s, t-s
                    break
        answer = first_cover(targets, iter(points), iter(shifts), tile=tile)
        self.assertEqual(answer.witnesses(), truth)
        self.assertEqual(answer.missing, len(targets)-len(truth))
        self.assertEqual(answer.histogram(), Counter(s for s, _ in truth.values()))
        for layer in answer.layers:
            keys = list(layer.indices())
            self.assertEqual(keys, sorted(set(keys)))
            self.assertEqual(layer.size, len(keys))

    def test_example(self):
        result = first_cover(range(8, 14), [0, 3, 4], [8, 9, 10])
        self.assertEqual(result.histogram(), {8: 3, 9: 2, 10: 1})
        self.assertEqual(result.missing, 0)
        self.assertEqual(result.witnesses()[12], (8, 4))

    def test_underflow(self):
        self.check(range(-71, 109, 4), [-1, -69, -70, 12, 33], [-1, -5, 0, 6, 10], 5)

    def test_huge_gaps(self):
        h = 10**180
        self.check(range(h, h+2000, 3), [-h, 1, h, h+12, -h+1245], [2*h, 0, h+5], 7)

    def test_duplicate_inputs(self):
        hit = first_cover(range(3), [1, 1], [1, 1, 0, -1, 0], tile=1)
        self.assertEqual([r.shift for r in hit.layers], [1, 0, -1])

    def test_short_circuit(self):
        def fail():
            raise AssertionError("should not fetch here")
            yield
        def once():
            yield 2
            yield from fail()
        self.assertEqual(first_cover(range(2, 4), [0, 1], once()).missing, 0)
        self.assertEqual(first_cover(range(0), fail(), fail()).missing, 0)
        self.assertEqual(first_cover(range(4), [], fail()).missing, 4)

    def test_validation(self):
        with self.assertRaises(ValueError):
            first_cover(range(9, 2, -1), [1], [1])
        with self.assertRaises(ValueError):
            first_cover(range(2), [1], [1], tile=0)
        with self.assertRaises(TypeError):
            first_cover(range(2), [1.5], [1])

    def test_random_differential(self):
        rng = random.Random(901321)
        for _ in range(2000):
            a = rng.randrange(-120, 60)
            r = range(a, a+rng.randrange(300), rng.randrange(1, 8))
            xs = [rng.randrange(-160, 160) for _ in range(rng.randrange(60))]
            ss = [rng.randrange(-90, 90) for _ in range(rng.randrange(35))]
            self.check(r, xs, ss, rng.choice([1, 2, 5, 7, 13, 32, 64, 257]))


if __name__ == "__main__":
    unittest.main()
