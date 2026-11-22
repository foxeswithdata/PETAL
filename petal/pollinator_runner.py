import copy
import pandas as pd
from petal.colony_pollinator import ColonyPollinator
from petal.colony_pollinator import defaultColonyPollinator
from petal.solitary_pollinator import SolitaryPollinator
from petal.solitary_pollinator import defaultSolitaryPollinator


class PollinatorRunner:

    def __init__(self, config, pollinator_reporter):

        self.pollinators = []
        self.migrationRates = []

        # Read in default traits
        default_colony_poll = defaultColonyPollinator()
        default_solitary_poll = defaultSolitaryPollinator()

        self.pollinator_reporter = pollinator_reporter

        self.initColonyPollinators(config['pollinator']['colony_trait_file'], default_colony_poll)
        self.initSolitaryPollinators(config['pollinator']['solitary_trait_file'], default_solitary_poll)


    def initColonyPollinators(self, colony_pollinator_traits, default_colony_poll):
        # read file
        colony_pollinators_df =  pd.read_csv(colony_pollinator_traits)
        for index, row in colony_pollinators_df.iterrows():
            pollinator = copy.deepcopy(default_colony_poll)
            pollinator.name = row['species_name'] if pd.notna(row['species_name']) else default_colony_poll.name
            pollinator.registerReporter(self.pollinator_reporter)
            self.pollinators.append(pollinator)


    def initSolitaryPollinators(self, solitary_pollinator_traits, default_solitary_poll):
        # read file
        solitary_pollinators_df = pd.read_csv(solitary_pollinator_traits)
        for index, row in solitary_pollinators_df.iterrows():
            pollinator = copy.deepcopy(default_solitary_poll)
            pollinator.name = row['species_name'] if pd.notna(row['species_name']) else default_solitary_poll.name
            pollinator.registerReporter(self.pollinator_reporter)
            self.pollinators.append(pollinator)

    def calculateRates(self, environment, availableNectar, availablePollen, migrationRates):

        # availableNectarTotal = sum(availableNectar)
        # availablePollenTotal = sum(availablePollen)
        availableNectarTotal = availableNectar
        availablePollenTotal = availablePollen

        ## Determine nectar+pollen collection
        nectarHarvestPotential = []
        pollenHarvestPotential = []
        for pollinator in self.pollinators:
            ## To do calculate effort for each pollinator
            nectarHarvestPotential.append(pollinator.nectarHarvestPotentialRate(availableNectarTotal, environment))
            pollenHarvestPotential.append(pollinator.pollenHarvestPotentialRate(availablePollenTotal, environment))

        totalNectarHarvestPotential = sum(nectarHarvestPotential)
        if totalNectarHarvestPotential > 0:
            nectarHarvestPotentialPortion = [x / totalNectarHarvestPotential for x in nectarHarvestPotential]
        else:
            nectarHarvestPotentialPortion = [0] * len(nectarHarvestPotential)

        if totalNectarHarvestPotential > availableNectarTotal:

            ## here the maximum available nectar is used
            for index, pollinator in enumerate(self.pollinators):
                actualHarvestRate = nectarHarvestPotentialPortion[index] * availableNectarTotal
                pollinator.nectarHarvestRate(actualHarvestRate,environment)

            else:
                actualHarvestRate = nectarHarvestPotential[index]
                pollinator.nectarHarvestRate(actualHarvestRate,environment)

        totalPollenHarvestPotential = sum(pollenHarvestPotential)
        if totalPollenHarvestPotential > 0:
            pollenHarvestPotentialPortion = [x / totalPollenHarvestPotential for x in pollenHarvestPotential]
        else:
            pollenHarvestPotentialPortion = [0] * len(pollenHarvestPotential)

        if totalPollenHarvestPotential > availablePollenTotal:
            ## here the maximum available nectar is used
            for index, pollinator in enumerate(self.pollinators):
                actualHarvestRate = pollenHarvestPotentialPortion[index] * availablePollenTotal
                pollinator.pollenHarvestRate(actualHarvestRate, environment)
        else:
            for index, pollinator in enumerate(self.pollinators):
                actualHarvest = nectarHarvestPotential[index]
                pollinator.pollenHarvestRate(actualHarvest,environment)

        ## calculate rates
        for index, pollinator in enumerate(self.pollinators):
            print(environment)
            pollinator.maintenanceRate(environment)
            pollinator.growthRate()
            pollinator.birthRate()
            pollinator.mortalityRate()

        return[min(totalNectarHarvestPotential, availableNectarTotal),
               min(totalPollenHarvestPotential, availablePollenTotal)]


    def step(self, solver, time):
        # Todo: complete
        for pollinator in self.pollinators:
            pollinator.step(solver, time)

    def print(self):
        for pollinator in self.pollinators:
            print(pollinator.print())



