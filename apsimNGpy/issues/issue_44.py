# issue #44

from apsimNGpy.core.apsim import ApsimModel


def main(simulations=None):
    with ApsimModel("Maize") as m:
        m.clone_simulation("Copy", base_simulation=0)

        m.run(simulations=simulations, verbose=True)
        print(m.inspect_model(model_type='Simulation'))
        try:
            print(sorted(m.results["SimulationID"].unique()))  # [1, 2]: both ran
        except:
            print()
        return m


if __name__ == "__main__":
    model = main()
    md = main("Copy")
    md1= main("Simulation")


