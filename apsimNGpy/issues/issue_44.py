# issue #44
from unittest import TestCase
import unittest
from apsimNGpy.core.apsim import ApsimModel

MISSING = 'MISSING'

def get_list(sim):
    if not sim:
        return []
    if isinstance(sim, str):
        return [sim]
    return list(sim)


def main(simulations=None, crop='Maize', verbose=False):
    sims = get_list(simulations)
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
