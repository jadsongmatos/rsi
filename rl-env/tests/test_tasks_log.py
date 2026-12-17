import random
import unittest

from rlenv.log import PublicLog
from rlenv.tasks import SubsetSum


class TestTasks(unittest.TestCase):
    def test_planted_solution_validates(self):
        cls, rng = SubsetSum(), random.Random(7)
        for _ in range(50):
            inst, sol = cls.generate(rng)
            self.assertTrue(cls.validate(inst, sol))
            self.assertFalse(cls.validate(inst, ()))
            self.assertFalse(cls.validate(inst, sol + sol[:1]))       # índice repetido
            self.assertFalse(cls.validate(inst, (len(inst[0]),)))     # índice fora
        self.assertEqual(len(cls.tau), 16)
        self.assertNotEqual(cls.tau, SubsetSum(n=20).tau)


class TestLog(unittest.TestCase):
    def test_stats_and_estimates(self):
        log = PublicLog()
        self.assertAlmostEqual(log.stats["m1"].sigma_hat(), 0.5)     # sem histórico: prior
        for _ in range(8):
            log.emit(0, "owed", "m1")
            log.emit(0, "paid", "m1")
        log.emit(0, "owed", "m1")
        log.emit(0, "denied", "m1")
        self.assertAlmostEqual(log.stats["m1"].sigma_hat(), 9 / 11)
        self.assertEqual(log.pop.paid, 8)
        log.emit(0, "nota_livre", "m1", texto="x")                    # evento sem contador
        self.assertEqual(log.count("paid", "m1"), 8)


if __name__ == "__main__":
    unittest.main()
