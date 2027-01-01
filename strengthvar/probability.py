"""Probability of low results, assuming normally distributed strength tests."""
from math import sqrt

from scipy.stats import norm


def single_test_limit(fc, crit):
    a = crit["acceptance"]
    if fc <= a["threshold_mpa"]:
        return fc - a["single_test_shortfall_mpa"]
    return a["high_strength_fraction"] * fc


def low_result_probabilities(mean, sd, fc, crit):
    """Chance that one test is below the single-test limit and that the average
    of consecutive tests is below f'c, for independent normal results."""
    if sd <= 0:
        raise ValueError("The standard deviation must be positive.")
    m = crit["acceptance"]["consecutive_tests"]
    limit = single_test_limit(fc, crit)
    return {"single_limit_mpa": limit,
            "p_single_below_limit": float(norm.cdf((limit - mean) / sd)),
            "p_single_below_fc": float(norm.cdf((fc - mean) / sd)),
            "consecutive_tests": m,
            "p_average_below_fc": float(norm.cdf((fc - mean) / (sd / sqrt(m))))}
