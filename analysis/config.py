"""All project choices live here so they can be documented and changed in one place."""
import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_candidates = [os.path.join(BASE_DIR, "data", "0.csv"), os.path.join(BASE_DIR, "data", "0.csv.gz")]
DATA_FILE = next((p for p in _candidates if os.path.isfile(p)), _candidates[0])  # accepts 0.csv or 0.csv.gz
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

# Column names in the CARE to Compare, Wind Farm A file (from feature_description.csv)
COL_TIME = "time_stamp"
COL_ASSET = "asset_id"
COL_STATUS = "status_type_id"
COL_SPLIT = "train_test"
COL_NACELLE = "sensor_43_avg"   # Nacelle temperature (degC)
COL_AMBIENT = "sensor_0_avg"    # Ambient temperature (degC)
COL_POWER = "power_30_avg"      # Grid power (fraction of rated power, NOT kW)
COL_WIND = "wind_speed_3_avg"   # Wind speed (m/s), context only

REQUIRED = [COL_TIME, COL_ASSET, COL_STATUS, COL_SPLIT,
            COL_NACELLE, COL_AMBIENT, COL_POWER]
OPTIONAL = [COL_WIND]

# Unique filter (UPDATE after instructor approval / README check of status codes)
FILTER_ASSET = 0                 # turbine in file 0.csv
FILTER_SPLIT = "train"           # excludes the labelled fault window ("prediction" rows)
FILTER_STATUS = 0                # 0 = normal operation (CONFIRM in dataset README)
FILTER_START = None              # e.g. "2022-09-01"
FILTER_END = None                # e.g. "2023-06-30"

# Plausibility limits used to FLAG (not delete) suspicious values
LIMITS = {
    COL_NACELLE: (-30.0, 90.0),   # degC
    COL_AMBIENT: (-30.0, 55.0),   # degC
    COL_POWER: (-0.05, 1.10),     # fraction of rated power; tiny negatives = auxiliary consumption
}

# Load groups: low = power <= Q25, high = power >= Q75 of the filtered data
LOW_Q = 0.25
HIGH_Q = 0.75