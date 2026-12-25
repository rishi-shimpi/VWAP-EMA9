"""Download the development period for every symbol. Safe to stop and rerun.

--locked downloads the out-of-sample period instead, for the symbols that passed the
development data check. It works only after the settings are frozen (milestone 5).
"""

import argparse

import pandas as pd

from vwap_ema9.alpaca import ROOT, download
from vwap_ema9.config import load_config

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--end", help="stop early, e.g. 2016-01-31")
parser.add_argument("--locked", action="store_true", help="the out-of-sample period")
args = parser.parse_args()
cfg = load_config()
if args.locked:
    quality = pd.read_csv(ROOT / "results" / "data_quality.csv")
    names = quality.loc[quality["usable"], "symbol"].tolist()
    download(cfg, cfg["period"]["out_of_sample_start"], cfg["period"]["end"], names)
else:
    download(cfg, end=args.end)
