# Bugs fixed in `stats_utils.py`

Values below are what the buggy starter code returned versus what the rules in the task say it should return.
Edit the "How I found it" column to match what you actually did before you submit.

| # | Function | What goes wrong | Cause in the code | Fix | How I found it |
|---|----------|-----------------|-------------------|-----|----------------|
| 1 | `pct_change` | `pct_change(200, 250)` gives 20.0 and `pct_change(250, 200)` gives -25.0 (should be 25.0 and -20.0) | Divided by the **new** value | Divide by `old` | My test expected 25.0 and got 20.0; the rule says change is measured against the old value |
| 2 | `sample_std` | `sample_std([2, 4, 4, 4, 5, 5, 7, 9])` gives 2.0 (should be 2.138) | Divided by `len(values)` (population SD) | Divide by `len(values) - 1` | Test expected 2.138 and got 2.0; checked against `np.std(values, ddof=1)` |
| 3 | `proportion_ci` | `proportion_ci(48, 1200)` gives (0.0397, 0.0403), an interval far too narrow (should be (0.0289, 0.0511)) | `se = sqrt(p(1-p)) / n`: the division by n was outside the square root | `se = sqrt(p * (1 - p) / n)` | Test failed; compared with the formula p ± z·√(p(1−p)/n) written in the task |
| 4 | `two_sided_p` | `two_sided_p(1.96)` gives 0.025, `two_sided_p(-2.896)` gives 0.9981, `two_sided_p(0)` gives 0.5 | One-sided tail `1 - cdf(z)`, and it breaks for negative z | `2 * (1 - cdf(abs(z)))` | Test with z = 1.96 must give 0.05; the negative-z case returned almost 1 |
| 5 | `bonferroni` | `bonferroni([0.02, 0.5])` gives [0.01, 0.25] (should be [0.04, 1.0]) | Divided by the number of tests and had no cap | `min(1.0, p * k)` | Test expected [0.04, 1.0]; the p-values were getting smaller, which cannot be right |
| 6 | `mape` | `mape([100, 0, 200], [90, 5, 230])` raises `ZeroDivisionError` (should be 12.5) | Weeks with actual = 0 were not skipped | Added `if a != 0` to the list comprehension | The only bug that gave a traceback; it pointed at `abs(a - f) / abs(a)` |
