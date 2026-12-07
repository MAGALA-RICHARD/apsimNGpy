# issue #44
from unittest import TestCase
import unittest
from apsimNGpy.core.apsim import ApsimModel

MISSING = 'MISSING'


def get_tuple_like(sim):
    if sim is None:
        return ()
    if isinstance(sim, str):
        return (sim)
    return sim


def main(simulations=None, crop='Maize', verbose=False):
    sims = get_tuple_like(simulations)
    with ApsimModel(crop) as m:
        for _sim in sims:
            if _sim == MISSING:
                continue
            m.clone_simulation(str(_sim), base_simulation=0)
        m.run(simulations=simulations, verbose=verbose)
        sims = m.inspect_model(model_type='Simulation', fullpath=False)
        sim_id = m.results["SimulationID"].unique()
        return {'SimulationID': sim_id, 'results': m.results, 'simulations': sims}


class TestIssue44(TestCase):
    def test_running_one_specified_sim(self):
        ans = main(simulations=['sim1'])
        self.assertIn('sim1', ans['simulations'])
        ans = main(simulations=['sim1'], crop='Barley')
        self.assertIn('sim1', ans['simulations'])
        self.assertEqual(len(ans['simulations']), 2)
        self.assertEqual(len(ans['SimulationID']), 1)

    def test_running_multiple_specified_sims(self):
        simulations = ['sim1', 'sim2', 'sim3']
        ans = main(simulations=simulations)
        for _sim in simulations:
            self.assertIn(_sim, ans['simulations'])
        ans = main(simulations=simulations, crop='Barley')
        for _sim in simulations:
            self.assertIn(_sim, ans['simulations'])
        self.assertEqual(len(ans['simulations']), len(simulations) + 1)
        self.assertEqual(len(ans['SimulationID']), len(simulations))

    def test_ensure_missing_sim_fails(self):
        with self.assertRaises(ValueError):
            main(simulations=[MISSING])

    def container(self, container):
        simulations = container
        ans = main(simulations=simulations)
        for _sim in simulations:
            self.assertIn(str(_sim), ans['simulations'])
        ans = main(simulations=simulations, crop='Barley')
        for _sim in simulations:
            self.assertIn(str(_sim), ans['simulations'])
        self.assertEqual(len(ans['simulations']), len(simulations) + 1)
        self.assertEqual(len(ans['SimulationID']), len(simulations))

    def test_array(self):
        import numpy as np
        arr = np.array([1, 2, 3, 4])
        self.container(arr)

    def test_series(self):
        import pandas as pd
        ser = pd.Series([1, 2, 34])
        self.container(ser)

    def test_dict(self):
        sim = {'1': 3, "5": 2}
        self.container(sim)


if __name__ == "__main__":
    unittest.main(verbosity=2)
