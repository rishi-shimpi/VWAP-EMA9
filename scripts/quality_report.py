"""Check the downloaded development-period data and write results/data_quality.md.

--locked checks the out-of-sample period instead and writes results/m5_data_quality.md.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from vwap_ema9.alpaca import SOURCE, read_splits
from vwap_ema9.config import listed_from, load_config, symbols
from vwap_ema9.data import load_bars
from vwap_ema9.quality import check_symbol, failures

RESULTS = Path(__file__).resolve().parents[1] / "results"
COLUMNS = ["symbol", "sessions", "missing_sessions", "expected_minutes", "missing_minutes", "missing_pct",
           "worst_session_missing", "zero_volume", "jumps", "spikes", "overnight_moves", "usable"]


def check(job):
    symbol, start, end = job
    return check_symbol(load_bars(symbol, start, end, "alpaca"), start, end)


def table(df):
    lines = ["| " + " | ".join(c.replace("_", " ") for c in df) + " |", "|" + "---|" * df.shape[1]]
    return "\n".join(lines + ["| " + " | ".join(str(v) for v in row) + " |" for row in df.values])


def main():
    cfg = load_config()
    period, names = cfg["period"], symbols(cfg)
    if "--locked" in sys.argv:
        first, last, out, title = period["out_of_sample_start"], period["end"], "m5_data_quality", "locked period"
        passed = pd.read_csv(RESULTS / "data_quality.csv").set_index("symbol")["usable"]
        names = [s for s in names if passed[s]]
        note = "Only symbols that passed the development check are here. Any that fail this one are left out too."
    else:
        first, last, out, title = period["start"], period["in_sample_end"], "data_quality", "development period"
        note = f"The locked period from {period['out_of_sample_start']} was not part of this check."
    jobs = [(s, max(listed_from(cfg, s), pd.Timestamp(first)), last) for s in names]
    with ProcessPoolExecutor(max_workers=4) as pool:
        checked = list(pool.map(check, jobs))
    summary = pd.DataFrame([s for s, _ in checked])
    events = pd.concat([e for _, e in checked], ignore_index=True)
    summary.to_csv(RESULTS / f"{out}.csv", index=False)
    events.to_csv(RESULTS / f"{out}_events.csv", index=False)

    splits = [f"- {s}: {ratio:g}-for-1 on {day:%Y-%m-%d}" for s in names for day, ratio in read_splits(s).items()
              if pd.Timestamp(first) <= day <= pd.Timestamp(last)]
    failed = [f"- **{s['symbol']}**: {', '.join(failures(s))}" for s, _ in checked if failures(s)]
    shown = summary[COLUMNS].assign(
        missing_pct=summary["missing_pct"].map("{:.3f}".format), usable=summary["usable"].map({True: "yes", False: "NO"})
    )
    (RESULTS / f"{out}.md").write_text(f"""# Data quality: {title}

Source: {SOURCE}. Regular hours only, {first} to {last}.
{note}

## Result

{chr(10).join(failed) if failed else 'Every symbol passed.'}

{table(shown)}

Missing minutes are left missing, never filled. Jumps are one-minute moves above 5%, spikes are wicks
3% beyond the surrounding prices, and overnight moves are above 20% after splits. Each one is listed in
`{out}_events.csv`.

## Splits applied to the indicators

{chr(10).join(splits) or 'None.'}
""")
    print(shown.to_string(index=False))
    print("\n".join(splits))
    print("FAILED:\n" + "\n".join(failed) if failed else "all passed")
    print(events["kind"].value_counts().to_string())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
