# Method

All strengths are in MPa. A strength test is the average of the companion cylinders made from one sample and tested at the same age. The constants named below are in `config/criteria.yaml`.

## 1. Overall variation

For `n` strength tests `x1 ... xn`:

```
mean = (x1 + ... + xn) / n
s    = sqrt( sum( (xi - mean)^2 ) / (n - 1) )
V    = 100 * s / mean      (percent)
```

`s` is the sample standard deviation. It includes everything that makes one test differ from the next: materials, batching, sampling and testing. The fraction of tests below `f'c` is a plain count; a test equal to `f'c` is not counted as below.

## 2. Within-test variation

When the individual cylinders are given, the spread between cylinders of the same test shows the variation due to making, curing and testing specimens, separately from the variation of the concrete.

```
range of a test = highest cylinder - lowest cylinder
s1 = (average range) / d2
V1 = 100 * s1 / mean      (percent)
```

`d2` converts an average range into a standard deviation and depends on the number of cylinders per test: 1.128 for two and 1.693 for three. If a record mixes two- and three-cylinder tests, each range is divided by its own `d2` before averaging. Tests with a single cylinder are left out of this calculation.

## 3. Control rating

The overall standard deviation `s` is placed in one of five classes, excellent to poor, and so is the within-test coefficient of variation `V1`. For `f'c` above 35 MPa the overall rating uses the coefficient of variation `V` instead of `s`, because the standard deviation tends to grow with strength. A value equal to a boundary falls in the worse class.

The boundaries in the criteria file are starting values in the style of the ACI 214R standards of concrete control. They have not been checked against the current tables and must be confirmed before use.

## 4. Required average strength

The mix must be proportioned for an average strength `f'cr` above `f'c`, so that low results are unlikely. With a standard deviation `s` from a record of at least 15 tests:

```
f'c <= 35 MPa:   f'cr = max( f'c + 1.34 s,  f'c + 2.33 s - 3.5 )
f'c >  35 MPa:   f'cr = max( f'c + 1.34 s,  0.90 f'c + 2.33 s )
```

The first expression keeps the chance that the average of three consecutive tests falls below `f'c` to about 1 in 100: the standard deviation of an average of three is `s / sqrt(3)`, and `2.33 / sqrt(3) = 1.34`. The second keeps the chance that a single test falls below the single-test limit (`f'c - 3.5`, or `0.90 f'c`) to about 1 in 100.

A record of 15 to 29 tests gives a less certain `s`, so it is multiplied by a factor before use:

| Tests | 15 | 20 | 25 | 30 or more |
|---|---|---|---|---|
| Factor | 1.16 | 1.08 | 1.03 | 1.00 |

Values between are interpolated linearly. Example: `f'c = 30`, `s = 4.0`, 20 tests: `s used = 1.08 * 4.0 = 4.32`, `f'cr = max(35.79, 36.57) = 36.57 MPa`.

With fewer than 15 tests no standard deviation is used:

```
f'c < 21 MPa:          f'cr = f'c + 7.0
21 <= f'c <= 35 MPa:   f'cr = f'c + 8.3
f'c > 35 MPa:          f'cr = 1.10 f'c + 5.0
```

These constants are the author's reading of the ACI provisions in SI units. Check them against the governing edition.

## 5. Probability of low results

If the tests are independent and normally distributed with the mean and standard deviation of the record, and `Phi` is the standard normal distribution function:

```
P(one test below L)               = Phi( (L - mean) / s )
P(average of three below f'c)     = Phi( (f'c - mean) / (s / sqrt(3)) )
```

`L` is the single-test limit from section 4. The tool also prints the chance that one test is below `f'c` itself. The raw `s` of the record is used here, without the modification factor.

These are estimates for a stable supply. They say nothing about a supply whose mean is drifting, and for rare events they depend on the tail of the distribution, which a record of a few dozen tests cannot confirm.
