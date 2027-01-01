# Strength Variability Analyzer

A free, open-source tool for looking at the compressive-strength test record of a concrete producer or project. It follows the statistical approach of ACI 214R and the required-average-strength provisions used with ACI 318 and ACI 301, and does three things:

1. **Summary** – describes the record: number of tests, mean, standard deviation, coefficient of variation, within-test variation when the individual cylinders are given, the share of tests below the specified strength, and a control rating from excellent to poor.
2. **Required average strength** – works out the average strength f'cr that a new mix must be proportioned for, from the specified strength f'c and the standard deviation of the record.
3. **Probability** – estimates how likely a low single test and a low average of three consecutive tests are, if the results are normally distributed.

> **Status: prototype, version 0.1.** This is research software. It does not replace the governing code, the project specification or the engineer's judgment, and it must not be used to approve a mix design or accept concrete on a project. See [Limitations](#limitations).

It is a companion to the author's [Concrete Acceptance Checker](https://github.com/mdshahajalal118/concrete-acceptance-checker). That tool checks the results of one placement; this one characterises the long-run record.

## Example

The example record `examples/strength_record.csv` holds 30 tests of two cylinders each for a specified strength of 30 MPa. **The example numbers are made up for demonstration.** They do not come from any project or producer.

```
python -m strengthvar.cli summary examples/strength_record.csv --out results/example_summary.json
```

```
Specified strength f'c: 30.0 MPa
Number of tests: 30
Mean strength: 36.80 MPa
Sample standard deviation: 3.39 MPa
Coefficient of variation: 9.2 %
Within-test (from 30 tests with companion cylinders):
  average range: 0.91 MPa
  standard deviation: 0.80 MPa
  coefficient of variation: 2.2 %
Tests below f'c: 0 of 30 (0.0%)
Control rating, overall (standard deviation): very good
Control rating, within-test (coefficient of variation): excellent

Saved to results/example_summary.json
```

```
python -m strengthvar.cli required examples/strength_record.csv
```

```
Specified strength f'c: 30.0 MPa
Tests in record: 30
Sample standard deviation: 3.39 MPa
Modification factor: 1.000  ->  s used: 3.39 MPa
  f'c + 1.34 s = 34.55 MPa
  f'c + 2.33 s - 3.5 = 34.41 MPa
Required average strength f'cr: 34.55 MPa
```

The standard deviation and number of tests can also be given directly, and with fewer than 15 tests the fallback based on f'c alone is used:

```
python -m strengthvar.cli required --fc 30 --sd 4.0 --n 20
python -m strengthvar.cli required --fc 30 --n 10
```

```
Specified strength f'c: 30.0 MPa
Tests in record: 20
Sample standard deviation: 4.00 MPa
Modification factor: 1.080  ->  s used: 4.32 MPa
  f'c + 1.34 s = 35.79 MPa
  f'c + 2.33 s - 3.5 = 36.57 MPa
Required average strength f'cr: 36.57 MPa

Specified strength f'c: 30.0 MPa
Tests in record: 10 (fewer than 15, or no standard deviation given)
Method: fallback based on f'c alone
Required average strength f'cr: 38.30 MPa
```

```
python -m strengthvar.cli probability examples/strength_record.csv
```

```
Specified strength f'c: 30.0 MPa
Record: 30 tests, mean 36.80 MPa, standard deviation 3.39 MPa
Assuming normally distributed, independent test results:
  one test below f'c (30.0 MPa): 2.25%
  one test below the single-test limit (26.5 MPa): 0.120%
  average of 3 consecutive tests below f'c: 0.026%
```

The full output of this run is saved in `results/`.

## Installation

Python 3.10 or later.

```
pip install -r requirements.txt
python -m pytest -q
```

The tests need `pytest`, which is not needed to run the tool.

## How it works

All strengths are in MPa. A strength test is the average of its companion cylinders.

- **Overall variation.** `mean = sum(x) / n`, `s = sqrt( sum((x - mean)^2) / (n - 1) )`, `V = 100 * s / mean`.
- **Within-test variation.** For each test, `range = highest cylinder - lowest cylinder`. Then `s1 = average range / d2` with `d2 = 1.128` for two cylinders and `1.693` for three, and `V1 = 100 * s1 / mean`.
- **Control rating.** `s` (or `V` when f'c is above 35 MPa) and `V1` are compared with class boundaries in `config/criteria.yaml`.
- **Required average strength**, with `s` from at least 15 tests:
  - f'c up to 35 MPa: `f'cr = max( f'c + 1.34 s, f'c + 2.33 s - 3.5 )`
  - f'c above 35 MPa: `f'cr = max( f'c + 1.34 s, 0.90 f'c + 2.33 s )`
  - For 15 to 29 tests, `s` is first multiplied by a factor: 1.16 at 15 tests, 1.08 at 20, 1.03 at 25, 1.00 at 30 or more, with linear interpolation between.
- **Fewer than 15 tests**: `f'cr = f'c + 7.0` for f'c below 21 MPa; `f'c + 8.3` for 21 to 35 MPa; `1.10 f'c + 5.0` above 35 MPa.
- **Probability.** With `Phi` the standard normal distribution function:
  - one test below the single-test limit `L`: `Phi( (L - mean) / s )`, where `L = f'c - 3.5` for f'c up to 35 MPa and `0.90 f'c` above;
  - average of three consecutive tests below f'c: `Phi( (f'c - mean) / (s / sqrt(3)) )`.

More detail is in [docs/METHOD.md](docs/METHOD.md).

## Inputs

A CSV file with one row per strength test, in the order tested. Lines starting with `#` are ignored.

| Column | Meaning |
|---|---|
| `test_id` | label of the test |
| `date` | date of sampling (kept for reference, not used in the calculations) |
| `fc_mpa` | specified strength f'c in MPa, the same for every row; may be left out if `--fc` is given |
| `strength_mpa` | strength of the test in MPa, when only one value per test is available |
| `cyl1_mpa`, `cyl2_mpa`, `cyl3_mpa` | individual cylinder strengths in MPa; used in place of `strength_mpa` and needed for the within-test statistics |

All tests in the file should be at the same age and for the same class of concrete.

## Criteria

Every constant in the equations above and every class boundary is in `config/criteria.yaml`. **The constants reflect the author's reading of the ACI provisions in SI units and must be checked against the edition of the code that governs the project.** The control-rating boundaries are starting values in the style of the ACI 214R standards of concrete control and must be confirmed against the current ACI 214R tables before use. Use `--criteria` to point to your own file.

## Limitations

- **Normality is assumed.** The probability estimates and the reasoning behind the required-average-strength equations assume normally distributed, independent test results. The tool does not test this. Skewed records, drifting supplies and records that mix two populations will give misleading numbers.
- **Code constants are not a checked copy of any edition.** See [Criteria](#criteria). The same applies to the control-rating boundaries.
- **The record is taken as given.** The tool does not check that the record is eligible for this use: same or similar materials and conditions, a specified strength close enough to that of the new mix, consecutive tests, a suitable period of time. The engineer has to judge that. Two shorter records are not combined.
- **One f'c per record.** Records with several specified strengths must be split first.
- **Small samples.** A standard deviation from a short record is uncertain, and the modification factor only partly allows for this. The estimated probabilities of rare events depend strongly on the tail of the distribution and should be read as rough indications.
- **Within-test variation** uses the range method for two or three cylinders per test only.
- **Strength only, SI units only.**
- **The example record is made up.** The tool has not been run on real project or producer records, and no accuracy or validation claims are made.

## References

Cited by designation and title only. Consult the edition that governs your project.

- ACI 214R, *Guide to Evaluation of Strength Test Results of Concrete*. American Concrete Institute.
- ACI 318, *Building Code Requirements for Structural Concrete*. American Concrete Institute.
- ACI 301, *Specifications for Concrete Construction*. American Concrete Institute.

## About

Written by Mohammad Shahjalal, Ph.D. student in Industrial Engineering, Lamar University. The first version was written with AI coding assistance.

## Licence

MIT Licence (see [LICENSE](LICENSE)).
