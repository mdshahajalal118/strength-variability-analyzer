"""Command-line interface.

    python -m strengthvar.cli summary examples/strength_record.csv
    python -m strengthvar.cli required examples/strength_record.csv --fc 30
    python -m strengthvar.cli probability examples/strength_record.csv
"""
import argparse
import json

from . import __version__
from .data import CRITERIA_PATH, load_criteria, load_record, record_fc
from .probability import low_result_probabilities
from .required import required_strength
from .stats import control_rating, fraction_below, overall, within_test


def analyse(df, fc, crit):
    ov = overall(df["strength_mpa"])
    wt = None
    if "range_mpa" in df.columns:
        wt = within_test(df["range_mpa"], df["n_cyl"], ov["mean_mpa"], crit["within_test_d2"])
    return {"fc_mpa": fc, "overall": ov, "within_test": wt,
            "fraction_below_fc": fraction_below(df["strength_mpa"], fc),
            "rating": control_rating(ov, wt, fc, crit)}


def cmd_summary(args):
    crit = load_criteria(args.criteria)
    df = load_record(args.record)
    fc = record_fc(df, args.fc)
    res = analyse(df, fc, crit)
    ov, wt, rating = res["overall"], res["within_test"], res["rating"]
    below = int(round(res["fraction_below_fc"] * ov["n_tests"]))
    print(f"Specified strength f'c: {fc:.1f} MPa")
    print(f"Number of tests: {ov['n_tests']}")
    print(f"Mean strength: {ov['mean_mpa']:.2f} MPa")
    print(f"Sample standard deviation: {ov['sd_mpa']:.2f} MPa")
    print(f"Coefficient of variation: {ov['cv_pct']:.1f} %")
    if wt:
        print(f"Within-test (from {wt['tests_used']} tests with companion cylinders):")
        print(f"  average range: {wt['mean_range_mpa']:.2f} MPa")
        print(f"  standard deviation: {wt['sd_mpa']:.2f} MPa")
        print(f"  coefficient of variation: {wt['cv_pct']:.1f} %")
    else:
        print("Within-test: not available (no individual cylinder strengths)")
    print(f"Tests below f'c: {below} of {ov['n_tests']} ({res['fraction_below_fc']:.1%})")
    print(f"Control rating, overall ({rating['overall_basis']}): {rating['overall']}")
    if rating["within_test"]:
        print(f"Control rating, within-test (coefficient of variation): {rating['within_test']}")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
        print(f"\nSaved to {args.out}")


def cmd_required(args):
    crit = load_criteria(args.criteria)
    if args.record:
        df = load_record(args.record)
        fc = record_fc(df, args.fc)
        n = len(df)
        sd = overall(df["strength_mpa"])["sd_mpa"] if n >= 2 else None
    else:
        if args.fc is None:
            raise SystemExit("Give a record file, or --fc with --sd and --n.")
        fc, sd, n = args.fc, args.sd, args.n
    r = required_strength(fc, crit, sd=sd, n_tests=n)
    rs = crit["required_strength"]
    print(f"Specified strength f'c: {fc:.1f} MPa")
    if r["method"] == "no-data fallback":
        print(f"Tests in record: {n} (fewer than {rs['min_tests_for_sd']}, or no standard deviation given)")
        print("Method: fallback based on f'c alone")
    else:
        print(f"Tests in record: {n}")
        print(f"Sample standard deviation: {sd:.2f} MPa")
        print(f"Modification factor: {r['factor']:.3f}  ->  s used: {r['sd_used_mpa']:.2f} MPa")
        print(f"  f'c + {rs['k_average']} s = {r['by_average_mpa']:.2f} MPa")
        if fc <= rs["threshold_mpa"]:
            print(f"  f'c + {rs['k_single']} s - {rs['single_test_shortfall_mpa']} = {r['by_single_mpa']:.2f} MPa")
        else:
            print(f"  {rs['high_strength_fraction']:.2f} f'c + {rs['k_single']} s = {r['by_single_mpa']:.2f} MPa")
    print(f"Required average strength f'cr: {r['fcr_mpa']:.2f} MPa")


def cmd_probability(args):
    crit = load_criteria(args.criteria)
    df = load_record(args.record)
    fc = record_fc(df, args.fc)
    ov = overall(df["strength_mpa"])
    p = low_result_probabilities(ov["mean_mpa"], ov["sd_mpa"], fc, crit)
    print(f"Specified strength f'c: {fc:.1f} MPa")
    print(f"Record: {ov['n_tests']} tests, mean {ov['mean_mpa']:.2f} MPa, standard deviation {ov['sd_mpa']:.2f} MPa")
    print("Assuming normally distributed, independent test results:")
    print(f"  one test below f'c ({fc:.1f} MPa): {p['p_single_below_fc']:.2%}")
    print(f"  one test below the single-test limit ({p['single_limit_mpa']:.1f} MPa): {p['p_single_below_limit']:.3%}")
    print(f"  average of {p['consecutive_tests']} consecutive tests below f'c: {p['p_average_below_fc']:.3%}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="strengthvar", description="Describe the variability of a concrete strength test record and compute the required average strength.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    record_help = "CSV with one row per strength test (see README, Inputs)"

    s = sub.add_parser("summary", help="variability statistics and control rating of a record")
    s.add_argument("record", help=record_help)
    s.add_argument("--out", help="save the statistics to this JSON file")
    s.set_defaults(func=cmd_summary)

    r = sub.add_parser("required", help="required average strength f'cr")
    r.add_argument("record", nargs="?", help=record_help + "; omit to give --sd and --n directly")
    r.add_argument("--sd", type=float, help="sample standard deviation, MPa (when no record file is given)")
    r.add_argument("--n", type=int, default=0, help="number of tests behind --sd")
    r.set_defaults(func=cmd_required)

    q = sub.add_parser("probability", help="probability of low results under a normal distribution")
    q.add_argument("record", help=record_help)
    q.set_defaults(func=cmd_probability)

    for c in (s, r, q):
        c.add_argument("--fc", type=float, help="specified compressive strength, MPa (default: the fc_mpa column)")
        c.add_argument("--criteria", default=str(CRITERIA_PATH))

    args = p.parse_args(argv)
    try:
        args.func(args)
    except ValueError as e:
        raise SystemExit(f"Error: {e}")


if __name__ == "__main__":
    main()
