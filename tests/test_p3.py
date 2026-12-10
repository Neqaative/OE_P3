import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pygad_optimizer import real_operators as ro  # noqa: E402
from pygad_optimizer.binary import BinaryCodec, bits_for_precision  # noqa: E402
from pygad_optimizer.runner import RunConfig, run_once  # noqa: E402


class BinaryTests(unittest.TestCase):
    def test_decode_blocks(self):
        codec = BinaryCodec(-1.0, 1.0, dimensions=3, bits=4)
        ind = [0] * 4 + [1] * 4 + [1, 0, 0, 0]
        np.testing.assert_allclose(codec.decodeInd(ind), [-1.0, 1.0, -1 + 8 / 15 * 2])

    def test_bits_for_precision(self):
        self.assertEqual(bits_for_precision(-600, 600, 0.01), 17)
        self.assertLessEqual(BinaryCodec(-600, 600, 1, 17).step, 0.01)


class RealOperatorTests(unittest.TestCase):
    def setUp(self):
        ro.SETTINGS.update(lower=-5, upper=5, alpha=0.5, beta=0.25, sigma=0.05, objective=lambda x: float(np.sum(x ** 2)))
        self.ga = SimpleNamespace(numpy_random_generator=np.random.RandomState(0), mutation_num_genes=1,
                                  last_generation_parents_indices=np.array([0, 1]),
                                  last_generation_fitness=np.array([-1.0, -2.0]))
        self.parents = np.array([[1.0, 2.0, -3.0], [4.0, -2.0, 0.0]])

    def test_crossovers_shape_and_bounds(self):
        for name, func in ro.REAL_CROSSOVERS.items():
            out = func(self.parents, (7, 3), self.ga)
            self.assertEqual(out.shape, (7, 3), name)
            self.assertTrue(np.all((out >= -5) & (out <= 5)), name)

    def test_average(self):
        out = ro.average_crossover(self.parents, (1, 3), self.ga)
        np.testing.assert_allclose(out[0], [2.5, 0.0, -1.5])

    def test_gaussian_changes_one_gene(self):
        before = np.zeros((10, 3))
        after = ro.gaussian_mutation(before.copy(), self.ga)
        self.assertTrue(np.all((after != before).sum(axis=1) == 1))


class RunTests(unittest.TestCase):
    def test_binary_and_real_runs(self):
        for rep, cx, mu in (("binary", "uniform", "swap"), ("real", "blx_alpha_beta", "gaussian")):
            r = run_once(RunConfig(representation=rep, crossover=cx, mutation=mu, num_generations=5,
                                   sol_per_pop=20, num_parents_mating=10))
            self.assertEqual(len(r.generation_best), 6)
            self.assertLessEqual(r.best_value, r.generation_best[0])
            self.assertTrue(all(-600 <= v <= 600 for v in r.best_solution))

    def test_seed_reproducible(self):
        cfg = RunConfig(representation="real", crossover="arithmetic", mutation="random",
                        num_generations=5, sol_per_pop=20, num_parents_mating=10, seed=7)
        self.assertEqual(run_once(cfg).best_value, run_once(cfg).best_value)


if __name__ == "__main__":
    unittest.main()
