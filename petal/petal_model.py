from petal.patch_runner import PatchRunner
from petal.reporter import Reporter
import petal.reporter
from petal.climate import Climate
import logging

import pandas as pd
from datetime import timedelta




class PETALModel():
    """PETAL parent class
    Determine if running single patch or multipatch run. Then store either single patch or patch list.
    Control the passing of environmental/abiotic values to each patch/

    Args:
        config: Filepath of the YAML-configuration file
    """

    def __init__(self, config):
        log = logging.getLogger(__name__)
        log.debug("Initializing PETAL model \n")

        self.config = config

        self.start_date = pd.Timestamp(config["general"]["start_date"])
        self.end_date = pd.Timestamp(config["general"]["end_date"])
        # Need direct mapping between indices of patch and climate
        self.patch = []
        self.climate = []

        if 'report' not in config:
            raise KeyError(f"Missing 'report' section in config. Found: {list(config)}")

        petal.reporter.make_run_dir(config)
        petal.reporter.copy_settings(config)
        petal.reporter.write_metadata(config, config)

        self.patch_rep = Reporter("patch_out.csv", index_cols=["patch_id"], config = self.config)
        self.plant_rep = Reporter("plant_out.csv", index_cols=["plant_id"], config = self.config)
        self.poll_rep = Reporter("pollinator_out.csv", index_cols=["archetype", "pollinator_id"], config = self.config)

        if config['general']['multipatch']:
            log.debug("Initialising Multiple Patch")
            log.error("Multipatch behaviour not yet supported")
            raise NotImplementedError("Multipatch behaviour not yet supported")

        else:
            log.debug("Initialising Single Patch")
            self.patch = PatchRunner(config, self.patch_rep, self.plant_rep, self.poll_rep)
            self.climate = Climate(config)

    def run_test(self):
        log = logging.getLogger(__name__)
        log.debug("Running test \n")

        self.climate.print()

        for self.current_time in pd.date_range(self.start_date, self.end_date, freq="D"):
            log.debug(f"Running step {self.current_time}")

            self.patch.calculateRates(self.climate.temperature.loc[self.current_time])
            self.patch.step(None, self.current_time)

            print("\n\n")



