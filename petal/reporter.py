import os
import yaml
import shutil
import csv
import datetime
import subprocess
from pathlib import Path

def make_run_dir(config):
    # todo determine if we should use timestamps in run folder
    # stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    # run_dir = Path(base) / (run_name or stamp)
    run_dir = Path(config["report"]["folder_out"])
    (run_dir / "settings").mkdir(parents=True, exist_ok=True) # if doing timestamp change exist_ok to false

def copy_settings(config):
    # filename is folder_out and then "config.yml"

    yml_config_filename = Path(config["report"]["folder_out"]) / "settings" / "config.yml"

    with open(yml_config_filename, 'w') as file:
        yaml.dump(config, file, sort_keys=False, default_flow_style=False)

    files = [config["climate"]["climate_file"],
             config["plant"]["simple_trait_file"],
             config["pollinator"]["colony_trait_file"],
             config["pollinator"]["solitary_trait_file"]]

    """Copy the original settings files into <run_dir>/settings."""
    for f in files:
        if os.path.isfile(f):
            shutil.copy2(f, Path(config["report"]["folder_out"]) / "settings" / Path(f).name)

def git_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"

def write_metadata(config, resolved_config, seed=None, model_version="dev"):
    """Save what the model actually used (after defaults/overrides) + provenance."""
    meta = {
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "model_version": model_version,
        "git_commit": git_commit(),
        "seed": seed,
        "resolved_config": resolved_config,
    }
    with open(Path(config["report"]["folder_out"]) / "settings" / "metadata.yml", "w") as fh:
        yaml.dump(meta, fh, sort_keys=False, default_flow_style=False)

class Reporter:

    def __init__(self, filename, index_cols=("patch_id",), config=None):

        self.folder_out = Path(config['report']['folder_out'])
        self.index_cols = tuple(index_cols)

        if not os.path.isdir(self.folder_out):
            os.makedirs(self.folder_out)

        # enabled: None = save everything registered, or a set of variable names
        self.flush_every = config["report"]["flush_every"] if "flush_every" in config["report"] else 1000

        self._getters = {}   # (patch_id, name) -> callable
        self._buffer = []
        self._file = open(Path(config["report"]["folder_out"]) / filename, "w", newline="")
        self._writer = csv.writer(self._file)
        # header becomes: time, <index columns>, variable, value
        self._writer.writerow(["time", *self.index_cols, "variable", "value"])

    def register(self, name, getter, **index):
        # index e.g. patch_id=0, or patch_id=0, species="pine"
        key = tuple(index[c] for c in self.index_cols)
        if key in self._getters:
            raise ValueError(f"Variable already registered: {key}")
        self._getters[(key, name)] = getter


    def record(self, t):
        for (key, name), getter in self._getters.items():
            self._buffer.append((t, *key, name, getter()))
        if len(self._buffer) >= self.flush_every:
            self.flush()

    def flush(self):
        self._writer.writerows(self._buffer)
        self._file.flush()
        self._buffer.clear()

    def close(self):
        self.flush()
        self._file.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


        # for module_name, config in config.items()

    def copy_settings(self, config):

        # filename is folder_out and then "config.yml"

        yml_config_filename = self.folder_out / "config.yml"

        with open(yml_config_filename, 'w') as file:
            yaml.dump(config, file, sort_keys=False,default_flow_style=False)

        files = [config["climate"]["climate_file"],
                 config["plant"]["simple_trait_file"],
                 config["pollinator"]["colony_trait_file"],
                 config["pollinator"]["solitary_trait_file"]]

        """Copy the original settings files into <run_dir>/settings."""
        for f in files:
            if os.path.isfile(f):
                shutil.copy2(f, self.folder_out / Path(f).name)

