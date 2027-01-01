"""Tests against hand-calculated values. Run with:  python -m pytest -q"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from strengthvar.cli import main
from strengthvar.data import load_criteria, load_record, record_fc
from strengthvar.probability import low_result_probabilities, single_test_limit
from strengthvar.required import modification_factor, required_strength
from strengthvar.stats import control_rating, fraction_below, overall, rate, within_test

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "strength_record.csv"
CRIT = load_criteria()


# --- required average strength ---

def test_required_fc30_s4_long_record():
    r = required_strength(30, CRIT, sd=4.0, n_tests=30)
    assert r["by_average_mpa"] == pytest.approx(35.36)      # 30 + 1.34 * 4
    assert r["by_single_mpa"] == pytest.approx(35.82)       # 30 + 2.33 * 4 - 3.5
    assert r["fcr_mpa"] == pytest.approx(35.82)


def test_required_average_equation_governs_for_small_s():
    r = required_strength(30, CRIT, sd=2.0, n_tests=40)     # 32.68 against 31.16
    assert r["fcr_mpa"] == pytest.approx(32.68)


def test_required_above_35_mpa():
    r = required_strength(50, CRIT, sd=5.0, n_tests=30)
    assert r["by_average_mpa"] == pytest.approx(56.70)      # 50 + 1.34 * 5
    assert r["by_single_mpa"] == pytest.approx(56.65)       # 0.90 * 50 + 2.33 * 5
    assert r["fcr_mpa"] == pytest.approx(56.70)


def test_modification_factor_points_and_interpolation():
    assert modification_factor(14, CRIT) is None
    for n, k in ((15, 1.16), (20, 1.08), (25, 1.03), (30, 1.00), (100, 1.00)):
        assert modification_factor(n, CRIT) == pytest.approx(k)
    assert modification_factor(17, CRIT) == pytest.approx(1.128)    # 1.16 - 2/5 * 0.08
    assert modification_factor(22, CRIT) == pytest.approx(1.06)     # 1.08 - 2/5 * 0.05
    assert modification_factor(28, CRIT) == pytest.approx(1.012)    # 1.03 - 3/5 * 0.03


def test_required_uses_modified_standard_deviation():
    r = required_strength(30, CRIT, sd=4.0, n_tests=15)             # s used = 4.64
    assert r["sd_used_mpa"] == pytest.approx(4.64)
    assert r["fcr_mpa"] == pytest.approx(30 + 2.33 * 4.64 - 3.5)    # 37.31


def test_fallback_with_fewer_than_15_tests():
    assert required_strength(20, CRIT, sd=3.0, n_tests=14)["fcr_mpa"] == pytest.approx(27.0)
    assert required_strength(21, CRIT, sd=3.0, n_tests=5)["fcr_mpa"] == pytest.approx(29.3)
    assert required_strength(35, CRIT)["fcr_mpa"] == pytest.approx(43.3)
    assert required_strength(40, CRIT)["fcr_mpa"] == pytest.approx(49.0)   # 1.10 * 40 + 5
    assert required_strength(30, CRIT, sd=None, n_tests=50)["method"] == "no-data fallback"


def test_required_rejects_bad_input():
    with pytest.raises(ValueError):
        required_strength(-5, CRIT)
    with pytest.raises(ValueError):
        required_strength(30, CRIT, sd=-1.0, n_tests=30)


# --- record statistics ---

def test_overall_statistics():
    ov = overall([30, 32, 34, 36, 38])
    assert ov["n_tests"] == 5
    assert ov["mean_mpa"] == pytest.approx(34.0)
    assert ov["sd_mpa"] == pytest.approx(10 ** 0.5)          # sum of squares 40 / 4
    assert ov["cv_pct"] == pytest.approx(100 * 10 ** 0.5 / 34)
    with pytest.raises(ValueError):
        overall([30])


def test_within_test_two_cylinders():
    # ranges 1.0, 2.0, 3.0 -> average 2.0; 2.0 / 1.128 = 1.773
    wt = within_test([1.0, 2.0, 3.0], [2, 2, 2], 35.0, CRIT["within_test_d2"])
    assert wt["mean_range_mpa"] == pytest.approx(2.0)
    assert wt["sd_mpa"] == pytest.approx(2.0 / 1.128)
    assert wt["cv_pct"] == pytest.approx(100 * 2.0 / 1.128 / 35.0)


def test_within_test_three_cylinders_and_single_cylinders():
    wt = within_test([1.693, 3.386, 9.0], [3, 3, 1], 40.0, CRIT["within_test_d2"])
    assert wt["tests_used"] == 2
    assert wt["sd_mpa"] == pytest.approx(1.5)
    assert within_test([0.0], [1], 40.0, CRIT["within_test_d2"]) is None


def test_fraction_below_and_rating():
    assert fraction_below([29, 31, 30, 28], 30) == pytest.approx(0.5)   # a test equal to f'c is not below
    classes = ["a", "b", "c"]
    assert [rate(v, [1.0, 2.0], classes) for v in (0.5, 1.0, 1.9, 2.0, 9)] == ["a", "b", "b", "c", "c"]
    ov = {"sd_mpa": 5.0, "cv_pct": 8.0}
    assert control_rating(ov, {"cv_pct": 2.0}, 30, CRIT) == {
        "overall_basis": "standard deviation", "overall": "poor", "within_test": "excellent"}
    assert control_rating(ov, None, 50, CRIT)["overall"] == "very good"


def test_load_record_averages_cylinders(tmp_path):
    f = tmp_path / "r.csv"
    f.write_text("# comment\ntest_id,date,fc_mpa,cyl1_mpa,cyl2_mpa\nA,2025-01-01,30,34.0,36.0\nB,2025-01-02,30,31.0,30.0\n")
    df = load_record(f)
    assert list(df["strength_mpa"]) == [35.0, 30.5]
    assert list(df["range_mpa"]) == [2.0, 1.0]
    assert record_fc(df) == 30.0 and record_fc(df, 25) == 25.0
    bad = tmp_path / "bad.csv"
    bad.write_text("test_id,date\nA,2025-01-01\n")
    with pytest.raises(ValueError):
        load_record(bad)


# --- probability ---

def test_probabilities_match_normal_tables():
    assert single_test_limit(30, CRIT) == pytest.approx(26.5)
    assert single_test_limit(50, CRIT) == pytest.approx(45.0)
    # mean 35.36 = 30 + 1.34 * 4: z for the average of three is -1.34 * sqrt(3) = -2.32
    p = low_result_probabilities(35.36, 4.0, 30, CRIT)
    assert p["p_single_below_fc"] == pytest.approx(0.0901, abs=2e-4)       # z = -1.34
    assert p["p_average_below_fc"] == pytest.approx(0.0101, abs=2e-4)      # z = -2.321
    assert p["p_single_below_limit"] == pytest.approx(0.0134, abs=2e-4)    # z = -2.215
    assert low_result_probabilities(30, 4.0, 30, CRIT)["p_average_below_fc"] == pytest.approx(0.5)


# --- command line ---

def test_cli_summary_and_out(capsys, tmp_path):
    out = tmp_path / "s.json"
    main(["summary", str(EXAMPLE), "--out", str(out)])
    text = capsys.readouterr().out
    assert "Number of tests: 30" in text and "Control rating, overall" in text
    saved = json.loads(out.read_text())
    df = load_record(EXAMPLE)
    assert saved["overall"]["mean_mpa"] == pytest.approx(df["strength_mpa"].mean())
    assert saved["within_test"]["sd_mpa"] == pytest.approx(df["range_mpa"].mean() / 1.128)


def test_cli_required_from_numbers(capsys):
    main(["required", "--fc", "30", "--sd", "4.0", "--n", "30"])
    assert "Required average strength f'cr: 35.82 MPa" in capsys.readouterr().out
    main(["required", "--fc", "30", "--n", "10"])
    assert "Required average strength f'cr: 38.30 MPa" in capsys.readouterr().out


def test_cli_runs_as_module():
    for cmd in ("summary", "required", "probability"):
        r = subprocess.run([sys.executable, "-m", "strengthvar.cli", cmd, str(EXAMPLE)],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        assert "Specified strength f'c: 30.0 MPa" in r.stdout
