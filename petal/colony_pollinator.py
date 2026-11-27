import math
from petal.pollinator import PollinatorBase
from petal.reporter import Reporter

"""
Module: colony_pollinator

Provides a simple ColonyPollinator class (subclassing PollinatorBase)
that implements a minimal set of state variables, rates and helper
methods used by the PETAL model for social/colony-forming pollinators
(e.g. bees with a worker caste).

Class: ColonyPollinator
Constructor arguments:
 - name: str
     Human-readable identifier for the colony.
 - foragingEffortNectar: float
     Relative effort allocated to nectar foraging (dimensionless, 0-1).
 - foragingEffortPollen: float
     Relative effort allocated to pollen foraging (dimensionless, 0-1).
 - foragingAllocationTrait: float
     Trait that scales workforce allocation to foraging (dimensionless).

Key state variables (attributes) and typical units or notes:
 - density: float
     Structural biomass / workforce size of the colony (gC m^-2 in code
     comments; treated as colony "size").
 - reservesNectar, reservesPollen: float
     Internal storage of nectar (sugar/carbon) and pollen (unitless or
     model units). Used for maintenance, reproduction and growth.
 - reproduction: float
     Cumulative reproduction/offspring state (model units).

Rate attributes (prefixed with d*dt) represent instantaneous rates
or fluxes (per day in the step-based implementation):
 - dGdt: growth rate (somatic growth, increases density)
 - dMdt: mortality rate (loss of density)
 - dBdt: birth/reproduction rate
 - dRdt: respiration rate (energy expenditure)
 - dMigdR: migration rate (loss/gain due to migration)

Collection and egestion rates:
 - dPndt, dPpdt: nectar and pollen harvest rates
 - dEndt, dEpdt: egestion of nectar and pollen (waste/loss)

Main methods (purpose):
 - mortalityRate(): compute and update self.dMdt
 - birthRate(): compute and update self.dBdt (placeholder)
 - respirationRate(temperature): compute/update self.dRdt
 - nectarHarvestPotentialRate(), pollenHarvestPotentialRate():
     compute resource-independent maximum collection given workforce
 - nectarHarvestRate(resourceRate), pollenHarvestRate(resourceRate):
     apply egestion and set actual harvest rates
 - step(solver): apply a single model time-step (assumes dt=1 day)

Notes and caveats:
 - Many methods are placeholders or contain TODOs. This module is a
   scaffold rather than a finished ecological model. Units for reserves,
   respiration and reproduction are not strictly defined in the code and
   should be harmonised with the rest of the PETAL model before use.
 - The built-in `defaultColonyPollinator()` convenience factory returns a
   ColonyPollinator with moderate default trait values.
"""

class ColonyPollinator(PollinatorBase):

    def __init__(self,
                 name,
                 foragingEffortNectar,
                 foragingEffortPollen,
                 foragingAllocationTrait,
                 nestWorkingAllocationTrait,
                 kappa,
                 eclosionRateTrait,
                 massSpecificCollectingRateNectarTrait,
                 massSpecificCollectingRatePollenTrait,
                 egestionEfficiencyNectarTrait,
                 egestionEfficiencyPollenTrait,
                 maintenanceNectarRateTrait,
                 maintenancePollenRateTrait,
                 foragingMaintenanceRateTrait,
                 heatingMaintenanceRateTrait,
                 adultGrowthRateTrait,
                 broodGrowthRateTrait,
                 ):

        ## traits
        self.name = name

        # Biomass/effort allocation traits
        self.foragingAllocation = foragingAllocationTrait                                      # beta_F [dimensionless, 0-1]
        self.nestWorkingAllocation = nestWorkingAllocationTrait                                # beta_W [dimensionless, 0-1]
        self.reproductingAllocation = 1 - self.foragingAllocation - self.nestWorkingAllocation # beta_Q [dimensionless, 0-1]

        self.kappa = kappa                                                                     # kappa [dimensionless, 0-1]
        self.eclosion_rate = eclosionRateTrait                                                     # xi [d-1] ; proportion of brood that ecloses per day

        # Harvest and Foraging
        self.foragingEffortNectar = foragingEffortNectar  # Phi_N [dimensionless, 0-1]
        self.foragingEffortPollen = foragingEffortPollen  # Phi_P [dimensionless, 0-1]

        self.massSpecificCollectingRateNectar = massSpecificCollectingRateNectarTrait # C_N [mgC/mgC/d] ; mass-specific nectar collection rate
        self.massSpecificCollectingRatePollen = massSpecificCollectingRatePollenTrait # C_P [mgC/mgC/d] ; mass-specific pollen collection rate

        self.foragingDistanceMultiplier = 2 # lambda - need to return to nest
        self.foragingMaintenanceRateTrait = foragingMaintenanceRateTrait # m_F [mgC/mgC/d] ; mass-specific foraging maintenance rate

        # Maintenance and egestion
        self.maintenanceNectarRateTrait = maintenanceNectarRateTrait  # m_N [mgC/mgC/d] ; mass-specific nectar maintenance rate
        self.maintenancePollenRateTrait = maintenancePollenRateTrait # m_P [mgC/mgC/d] ; mass-specific pollen maintenance rate

        self.egestionNectarEfficiency = egestionEfficiencyNectarTrait # epsilon_N [dimensionless, 0-1] ; fraction of nectar that is egested
        self.egestionPollenEfficiency = egestionEfficiencyPollenTrait # epsilon_P [dimensionless, 0-1] ; fraction of pollen that is egested

        self.heatingMaintenanceRateTrait = heatingMaintenanceRateTrait # m_H [mgC/mgC/d] ; mass-specific heating maintenance rate

        # growth

        self.adultGrowthRate = adultGrowthRateTrait # g_A [mgC/mgC/d] ; mass-specific adult growth rate
        self.broodGrowthRate = broodGrowthRateTrait # g_B [mgC/m

        ## state variables
        # todo: determine how to handle density for colony pollinators. Should it be cohort based? E.g. cohorts of different sizes
        # of colonies and then density of those?
        self.adultBiomassDensity = 1 # V = V_F + V_W + V_Q [gC/m2] ; equivalent to structural biomass
        self.broodBiomassDensity = 0 # B [gC/m2]  ## equivalent to structural biomass always start at 0

        self.reservesPollen = 0 # S_P [mgC/m2] ; Developing offspring: eggs, larvae, pupae
        self.reservesNectar = 0 # S_N [mgC/m2] ; Sugar-carbon for respiration, heating, flight

        # todo: figure out how to handle reproduction for colony pollinators.
        self.reproduction = 0 # todo: UNITS

        # rates
        self.dGdt = 1 ## Growth rate
        self.dDdt = 1 ## mortality rate
        self.dBdt = 1 ## Birth/Reproduction rate
        self.dMNdt = 1  ## Maintenance rate nectar
        self.dMPdt = 1  ## Maintenance rate pollen
        self.dRNdt = 1 ## Respiration rate nectar
        self.dRPdt = 1 ## Respiration rate pollen
        self.dMFdt = 1 ## Maintenance rate foraging
        self.dMHdt = 1 ## Maintenance rate heating
        self.dMdt = 1 ## Maintenance rate
        self.dMigdt = 1 ## Migration rate

        ## collection
        self.dPndt = 1 ## Nectar harvest rate
        self.dPpdt = 1 ## Pollen harvest rate

        ## egestion
        self.dENdt = 1 ## Egestion nectar rate ; for reporting, don't actually use this in state change
        self.dEPdt = 1 ## Egestion pollen rate ; for reporting, don't actually use this in state change

        # other
        self.nestTemperature = 0


    def registerReporter(self, pollinator_reporter):
        self.reporter = pollinator_reporter
        self.reporter.register("adultBiomassDensity", lambda: self.adultBiomassDensity, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("broodBiomassDensity", lambda: self.broodBiomassDensity, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("reservesNectar", lambda: self.reservesNectar, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("reservesPollen", lambda: self.reservesPollen, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("reproduction", lambda: self.reproduction, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dGdt", lambda: self.dGdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dMdt", lambda: self.dMdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dBdt", lambda: self.dBdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dMNdt", lambda: self.dMNdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dMPdt", lambda: self.dMPdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dRNdt", lambda: self.dRNdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dRPdt", lambda: self.dRPdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dMFdt", lambda: self.dMFdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dMHdt", lambda: self.dMHdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dMigdt", lambda: self.dMigdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dPndt", lambda: self.dPndt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dPpdt", lambda: self.dPpdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dENdt", lambda: self.dENdt, archetype = "colony", pollinator_id=self.name)
        self.reporter.register("dEPdt", lambda: self.dEPdt, archetype = "colony", pollinator_id=self.name)

    def initDensity(self):
        ## todo: implement
        print("Hello World")

    def mortalityRate(self):
        mortality_natural = 1
        d_starv = 1
        s_n_tol = 1
        mortality_starvation = d_starv * math.exp(-self.reservesNectar / s_n_tol)
        ## todo: ignore for now
        mortality_pesticide = 0
        self.dMdt = (mortality_natural + mortality_starvation + mortality_pesticide) * self.adultBiomassDensity

    def birthRate(self):
        self.dBdt = (1-self.kappa) * self.broodGrowthRate * self.reservesPollen - self.eclosion_rate

    def foragingMaintenanceRate(self, environment):
        self.dMFdt = (self.foragingMaintenanceRateTrait * self.foragingAllocation * self.adultBiomassDensity *
                  (self.foragingEffortNectar * self.spatialForagingEfficiencyNectar(environment.temperature) + self.foragingEffortPollen * self.spatialForagingEfficiencyPollen(environment)) *
                  self.foragingDistanceMultiplier)

    def heatingMaintenanceRate(self, environment):
        self.dMHdt = (self.heatingMaintenanceRateTrait * max(0, self.nestTemperature - environment.temperature) * self.broodBiomassDensity)

    def egestionNectarRate(self, harvestedNectar):
        self.dENdt = harvestedNectar * self.egestionNectarEfficiency

    def egestionPollenRate(self, harvestedPollen):
        self.dEPdt = harvestedPollen * self.egestionPollenEfficiency

    def respirationRatePollen(self, environment):
        # todo - maintenance of brood?
        self.dRPdt = self.maintenancePollenRateTrait * self.adultBiomassDensity

    def respirationRateNectar(self, environment):
        # todo - maintenance of brood?
        self.dRNdt = self.maintenanceNectarRateTrait * self.adultBiomassDensity

    def maintenancePollenRate(self, environment):
        self.respirationRatePollen(environment)
        self.dMPdt = self.dRPdt

    def maintenanceNectarRate(self, environment):
        self.respirationRateNectar(environment)
        self.foragingMaintenanceRate(environment)
        self.heatingMaintenanceRate(environment)
        self.dMNdt = self.dRNdt + self.dMFdt + self.dMHdt

    def maintenanceRate(self, environment):
        self.maintenanceNectarRate(environment)
        self.maintenancePollenRate(environment)
        self.dMdt = (self.dMNdt + self.dMPdt)

    def growthRate(self):
        self.dGdt = self.kappa * self.adultGrowthRate * self.reservesPollen

    ## HARVEST
    # equation number: 13
    # todo write method description - this is the potential harvest rate given total patch resources
    def nectarHarvestPotentialRate(self, totalNectarAvailable, environment):
        # calculate maximum daily collection rate
        workforceEffortNectar = self.massSpecificCollectingRateNectar * self.adultBiomassDensity * self.foragingAllocation * self.foragingEffortNectar * self.spatialForagingEfficiencyNectar(environment) # V_F,N

        ## Potential resources-indpendent collection rate
        collectionRateNectar = (totalNectarAvailable * workforceEffortNectar)/(totalNectarAvailable + workforceEffortNectar) * self.temperatureForagingEfficiency(environment)
        return(collectionRateNectar)

    def pollenHarvestPotentialRate(self, totalPollenAvailable, environment):
        workforceEffortPollen = self.massSpecificCollectingRatePollen * self.adultBiomassDensity * self.foragingAllocation * self.foragingEffortPollen  * self.spatialForagingEfficiencyPollen(environment) # n_NF

        ## Potential resources-indpendent collection rate
        collectionRatePollen = (totalPollenAvailable * workforceEffortPollen) / (totalPollenAvailable + workforceEffortPollen) * self.temperatureForagingEfficiency(environment)
        return (collectionRatePollen)

    # todo: maybe rename arguments - foraging and harvest
    def nectarHarvestRate(self, actualAvailableNectar):
        self.egestionNectarRate(actualAvailableNectar)
        self.dPndt = actualAvailableNectar - self.dENdt

    # todo: maybe rename arguments - foraging and harvest
    def pollenHarvestRate(self, actualAvailablePollen, environment):
        self.egestionPollenRate(actualAvailablePollen)
        self.dPpdt = actualAvailablePollen - self.dEPdt

    ## todo implementation
    def spatialForagingEfficiencyNectar(self, environment):
        ## Todo: implement; future work
        return(1)

    def spatialForagingEfficiencyPollen(self, environment):
        ## Todo: implement; future work
        return(1)

    def temperatureForagingEfficiency(self, environment):
        ## Todo: implement; future work
        return(1)

    def step(self, solver, time):
        # todo: implement order
        # assuming time = 1 day

        # assimilation
        ## todo: make sure reserves can't go below zero
        self.reservesNectar = self.reservesNectar + self.dPndt - self.dMNdt
        self.reservesPollen = self.reservesPollen + self.dPpdt - self.dMPdt

        if self.reservesNectar < 0 and self.reservesPollen > 0:
            self.reservesPollen = self.reservesPollen + self.reservesNectar
        else:
            if self.reservesPollen < 0 and self.reservesNectar > 0:
                self.reservesNectar = self.reservesNectar + self.reservesPollen
        if self.reservesPollen < 0 or self.reservesNectar < 0:
            self.reservesPollen = 0
            self.reservesNectar = 0
            # raise ValueError("Reserves of nectar and pollen cannot be negative. Check the model implementation and initial conditions.")

        # growth allocation first


        # todo: fix reproduction
        # reproductive allocation
        self.reproduction = self.reproduction + self.dBdt - self.dMigdt

        # todo: add a link from reproduction to somatic growth (i.e. new workers)
        # somatic growth
        broodMaturityRate = 0.3
        newWorkers = self.reproduction * broodMaturityRate
        self.adultBiomassDensity = self.adultBiomassDensity + self.dGdt + newWorkers - self.dMdt

        self.reporter.record(time)




    def print(self):
        print("Colony Pollinator")
        print(self.name)

def rungekutta4(dXdt, dt):
    k1 = 1
    k2 = 1
    k3 = 1
    k4 = 1
    return((k1 + 2*k2 + 2*k3 + k4)/6)

def defaultColonyPollinator():
    defaultForagingEffortNectar = 0.5
    defaultForagingEffortPollen = 0.5
    defaultForagingAllocationTrait = 0.5
    defaultNestWorkingAllocationTrait = 0.25
    defaultKappa = 0.5
    defaultEclosionRateTrait = 0.1
    massSpecificCollectingRateNectarTrait = 1
    massSpecificCollectingRatePollenTrait = 1
    egestionEfficiencyNectarTrait = 0.05
    egestionEfficiencyPollenTrait = 0.3
    maintenanceNectarRateTrait = 0.1
    maintenancePollenRateTrait = 0.1
    foragingMaintenanceRateTrait = 0.1
    heatingMaintenanceRateTrait = 0.1
    adultGrowthRateTrait = 0.1
    broodGrowthRateTrait = 0.1
    default_colony_poll = ColonyPollinator(name="default",
                                           foragingEffortNectar=defaultForagingEffortNectar,
                                           foragingEffortPollen=defaultForagingEffortPollen,
                                           foragingAllocationTrait=defaultForagingAllocationTrait,
                                           nestWorkingAllocationTrait=defaultNestWorkingAllocationTrait,
                                           kappa=defaultKappa,
                                           eclosionRateTrait=defaultEclosionRateTrait,
                                           massSpecificCollectingRateNectarTrait=massSpecificCollectingRateNectarTrait,
                                           massSpecificCollectingRatePollenTrait=massSpecificCollectingRatePollenTrait,
                                           egestionEfficiencyNectarTrait=egestionEfficiencyNectarTrait,
                                           egestionEfficiencyPollenTrait=egestionEfficiencyPollenTrait,
                                           maintenanceNectarRateTrait=maintenanceNectarRateTrait,
                                           maintenancePollenRateTrait=maintenancePollenRateTrait,
                                           foragingMaintenanceRateTrait=foragingMaintenanceRateTrait,
                                           heatingMaintenanceRateTrait=heatingMaintenanceRateTrait,
                                           adultGrowthRateTrait=adultGrowthRateTrait,
                                           broodGrowthRateTrait=broodGrowthRateTrait)

    return(default_colony_poll)