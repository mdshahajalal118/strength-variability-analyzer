"""Overall and within-test variability of a strength record, and the control rating."""
from bisect import bisect_right

import numpy as np


def overall(strengths):
    """Number of tests, mean, sample standard deviation (n - 1) and coefficient of variation in %."""
    x = np.asarray(strengths, dtype=float)
    if len(x) < 2:
        raise ValueError("At least two tests are needed for a standard deviation.")
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    return {"n_tests": int(len(x)), "mean_mpa": mean, "sd_mpa": sd, "cv_pct": 100.0 * sd / mean}


def within_test(ranges, n_cyl, mean_mpa, d2):
    """Within-test standard deviation from the ranges of companion cylinders.

    Each test's range is divided by d2 for its number of cylinders and the
    results are averaged. When every test has the same number of cylinders
    this is the average range divided by d2. Tests with one cylinder, or with
    a number of cylinders that has no d2 in the criteria, are left out.
    Returns None when no test can be used.
    """
    r, n = np.asarray(ranges, dtype=float), np.asarray(n_cyl, dtype=int)
    use = np.isin(n, list(d2))
    if not use.any():
        return None
    s1 = float(np.mean(r[use] / np.array([d2[int(k)] for k in n[use]])))
    return {"tests_used": int(use.sum()), "mean_range_mpa": float(r[use].mean()),
            "sd_mpa": s1, "cv_pct": 100.0 * s1 / mean_mpa}


def fraction_below(strengths, fc):
    return float(np.mean(np.asarray(strengths, dtype=float) < fc))


def rate(value, upper_bounds, classes):
    """Class for a value: below the first bound is the first class, and so on."""
    return classes[bisect_right(list(upper_bounds), value)]


def control_rating(ov, wt, fc, crit):
    """Rating of overall variation (by standard deviation, or by coefficient of
    variation for higher-strength concrete) and of within-test variation."""
    c = crit["control_rating"]
    if fc > c["high_strength_above_mpa"]:
        out = {"overall_basis": "coefficient of variation",
               "overall": rate(ov["cv_pct"], c["overall_cv_pct"], c["classes"])}
    else:
        out = {"overall_basis": "standard deviation",
               "overall": rate(ov["sd_mpa"], c["overall_sd_mpa"], c["classes"])}
    out["within_test"] = rate(wt["cv_pct"], c["within_test_cv_pct"], c["classes"]) if wt else None
    return out
