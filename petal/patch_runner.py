import pandas as pd

from petal.pollinator_runner import PollinatorRunner
from petal.plant_runner import PlantRunner

## Patch runner stores plants, pollinators and available pollen+nectar reserves

class PatchRunner:

    def __init__(self, config, patch_reporter, plant_reporter, pollinator_reporter):
        # initialise pollinators from config file
        self.pollinator = PollinatorRunner(config, pollinator_reporter)
        self.plant = PlantRunner(config, plant_reporter)



        self.availableNectarReserves = 0.0
        self.availablePollenReserves = 0.0

        self.dNdt = 0.0
        self.dPdt = 0.0

        self.patch_reporter = patch_reporter
        self.patch_reporter.register("nectar", lambda: self.availableNectarReserves, patch_id=0)
        self.patch_reporter.register("pollen", lambda: self.availablePollenReserves, patch_id=0)
        self.patch_reporter.register("dNdt", lambda: self.dNdt, patch_id=0)
        self.patch_reporter.register("dPdt", lambda: self.dPdt, patch_id=0)

        self.pollinator.print()
        self.plant.print()

    def calculateRates(self, environment, migrationRates = 0):
        # for the plant need to add the uptake of nectar and pollen by the pollinators? Or just production
        [plantNectar, plantPollen] = self.plant.calculateRates(environment)
        [pollinatorNectar, pollinatorPollen] = self.pollinator.calculateRates(environment,
                                       self.availableNectarReserves,
                                       self.availablePollenReserves,
                                       migrationRates)

        self.dNdt = plantNectar + pollinatorNectar
        self.dPdt = plantPollen + pollinatorPollen


    def step(self, solver, time):
        self.plant.step(solver)
        self.pollinator.step(solver, time)

        self.availableNectarReserves += self.dNdt
        self.availablePollenReserves += self.dPdt

        self.patch_reporter.record(time)



