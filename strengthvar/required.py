"""Required average strength f'cr for a specified strength f'c."""
import numpy as np


def modification_factor(n_tests, crit):
    """Factor on the standard deviation for short records; None when the record is too short to use."""
    r = crit["required_strength"]
    if n_tests < r["min_tests_for_sd"]:
        return None
    points = sorted(r["modification_factor"].items())
    return float(np.interp(n_tests, [p[0] for p in points], [p[1] for p in points]))


def required_strength(fc, crit, sd=None, n_tests=0):
    """f'cr in MPa, with the intermediate values.

    With a standard deviation from at least the minimum number of tests, the
    larger of two statistical equations governs. Otherwise the fallback based
    on f'c alone is used.
    """
    if fc <= 0:
        raise ValueError("f'c must be positive.")
    r = crit["required_strength"]
    k = modification_factor(n_tests, crit) if sd is not None else None
    if k is None:
        nd = r["no_data"]
        if fc < nd["low_limit_mpa"]:
            fcr = fc + nd["low_add_mpa"]
        elif fc <= r["threshold_mpa"]:
            fcr = fc + nd["mid_add_mpa"]
        else:
            fcr = nd["high_factor"] * fc + nd["high_add_mpa"]
        return {"method": "no-data fallback", "fc_mpa": fc, "fcr_mpa": fcr}
    if sd < 0:
        raise ValueError("The standard deviation cannot be negative.")
    s = k * sd
    by_average = fc + r["k_average"] * s
    if fc <= r["threshold_mpa"]:
        by_single = fc + r["k_single"] * s - r["single_test_shortfall_mpa"]
    else:
        by_single = r["high_strength_fraction"] * fc + r["k_single"] * s
    return {"method": "standard deviation", "fc_mpa": fc, "n_tests": n_tests, "sd_mpa": sd,
            "factor": k, "sd_used_mpa": s, "by_average_mpa": by_average,
            "by_single_mpa": by_single, "fcr_mpa": max(by_average, by_single)}
