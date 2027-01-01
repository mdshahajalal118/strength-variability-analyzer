"""Reading the test record and the criteria file."""
import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CRITERIA_PATH = ROOT / "config" / "criteria.yaml"


def load_criteria(path=CRITERIA_PATH):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_record(path):
    """Read a strength record. One row per strength test, in the order tested.

    Either a 'strength_mpa' column (one value per test) or columns cyl1_mpa,
    cyl2_mpa, ... holding the individual cylinders. With cylinder columns the
    test strength is their average, and the number of cylinders and their
    range are added as 'n_cyl' and 'range_mpa'.
    """
    df = pd.read_csv(path, comment="#")
    df.columns = [str(c).strip() for c in df.columns]
    cyl = [c for c in df.columns if re.fullmatch(r"cyl\d+_mpa", c)]
    if cyl:
        values = df[cyl].astype(float)
        df["strength_mpa"] = values.mean(axis=1)
        df["n_cyl"] = values.notna().sum(axis=1)
        df["range_mpa"] = values.max(axis=1) - values.min(axis=1)
    elif "strength_mpa" not in df.columns:
        raise ValueError("The record needs a 'strength_mpa' column or cylinder columns cyl1_mpa, cyl2_mpa, ...")
    df["strength_mpa"] = df["strength_mpa"].astype(float)
    if df.empty or df["strength_mpa"].isna().any() or (df["strength_mpa"] <= 0).any():
        raise ValueError("Every test needs a positive strength in MPa.")
    return df.reset_index(drop=True)


def record_fc(df, fc=None):
    """Specified strength: the value given, else the single value in the 'fc_mpa' column."""
    if fc is not None:
        if fc <= 0:
            raise ValueError("f'c must be positive.")
        return float(fc)
    if "fc_mpa" not in df.columns:
        raise ValueError("Give the specified strength with --fc or an 'fc_mpa' column.")
    values = df["fc_mpa"].dropna().astype(float).unique()
    if len(values) != 1:
        raise ValueError("The 'fc_mpa' column holds more than one value; give --fc or split the record.")
    return float(values[0])
