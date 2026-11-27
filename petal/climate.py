import pandas as pd
from dataclasses import dataclass, fields

@dataclass(frozen=True)
class ClimateState:
    temperature: float
    # add fields later, e.g. precipitation: float = float("nan")

class Climate:

    def __init__(self, config):

        self._data = pd.read_csv(
            config["climate"]["climate_file"],
            parse_dates=["date"],
            index_col="date",
        )

        self.check_coverage(config["general"]["start_date"], config["general"]["end_date"])
        self._names = [f.name for f in fields(ClimateState)]
        print(self._names)


    def print(self):
        print("Test Climate Is Represented by Temperature Only")
        print(self._data)

    def at(self, date) -> ClimateState:
        ## todo: make sure that date is in the index, otherwise return the last record at or before date
        row = self._data.loc[date]
        return ClimateState(**{n: row[n] for n in self._names})

    def check_coverage(self, start, end):
        needed = pd.date_range(start, end, freq="D")
        print(needed)
        missing = needed.difference(self._data.index)
        print(missing)
        if len(missing):
            raise ValueError(
                f"Climate file is missing {len(missing)} dates, "
                f"first missing: {missing[0].date()}"
            )