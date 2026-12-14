"""Task 2 - analyse the one-page checkout A/B test."""
import math
import sys
from statistics import NormalDist

import pandas as pd
from scipy import stats


def load_experiment(path="data/experiment.csv"):
    return pd.read_csv(path)


# AI-assisted (Claude), checked by me
def sample_size_per_group(p_base, mde, alpha=0.05, power=0.80):
    """Users needed in EACH group (two-sided test, rounded up)."""
    p1, p2 = p_base, p_base + mde
    p_bar = (p1 + p2) / 2
    z_a = NormalDist().inv_cdf(1 - alpha / 2)
    z_b = NormalDist().inv_cdf(power)
    n = ((z_a * math.sqrt(2 * p_bar * (1 - p_bar))
          + z_b * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) / mde) ** 2
    return math.ceil(n)


def srm_check(n_a, n_b):
    """Sample-ratio-mismatch p-value against a 50/50 split (< 0.01 = broken split)."""
    return round(float(stats.chisquare([n_a, n_b]).pvalue), 4)


# AI-assisted (Claude), checked by me
def proportion_test(conv_a, n_a, conv_b, n_b):
    """Two-proportion z-test: pooled z, two-sided p, unpooled 95% CI of the difference."""
    rate_a, rate_b = conv_a / n_a, conv_b / n_b
    diff = rate_b - rate_a
    pooled = (conv_a + conv_b) / (n_a + n_b)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    z = diff / se_pooled
    p_value = 2 * (1 - NormalDist().cdf(abs(z)))
    se = math.sqrt(rate_a * (1 - rate_a) / n_a + rate_b * (1 - rate_b) / n_b)
    return {
        "rate_a": round(rate_a, 4),
        "rate_b": round(rate_b, 4),
        "diff": round(diff, 4),
        "z": round(z, 3),
        "p_value": round(p_value, 4),
        "ci_low": round(diff - 1.96 * se, 4),
        "ci_high": round(diff + 1.96 * se, 4),
    }


def _counts(df):
    a, b = df[df["group"] == "A"], df[df["group"] == "B"]
    return int(a["converted"].sum()), len(a), int(b["converted"].sum()), len(b)


def test_groups(df):
    """proportion_test for group B vs group A."""
    return proportion_test(*_counts(df))


test_groups.__test__ = False  # not a pytest test, despite the name


# AI-assisted (Claude), checked by me
def revenue_test(df):
    """Revenue per user (zeros included), Welch's t-test, B vs A."""
    a = df.loc[df["group"] == "A", "revenue"]
    b = df.loc[df["group"] == "B", "revenue"]
    res = stats.ttest_ind(b, a, equal_var=False)
    return {
        "mean_a": round(float(a.mean()), 2),
        "mean_b": round(float(b.mean()), 2),
        "t": round(float(res.statistic), 3),
        "p_value": round(float(res.pvalue), 4),
    }


# AI-assisted (Claude), checked by me
def segment_report(df, by="device"):
    """One row per segment: users, conversion %, difference in points, p-value, Bonferroni p."""
    rows = {}
    for seg, g in df.groupby(by):
        ca, na, cb, nb = _counts(g)
        t = proportion_test(ca, na, cb, nb)
        rows[seg] = {
            "users_a": na,
            "users_b": nb,
            "rate_a_pct": round(ca / na * 100, 2),
            "rate_b_pct": round(cb / nb * 100, 2),
            "diff_pts": round((cb / nb - ca / na) * 100, 2),
            "p_value": t["p_value"],
        }
    table = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    k = len(table)
    table["p_bonferroni"] = (table["p_value"] * k).clip(upper=1).round(4)
    return table


# AI-assisted (Claude), checked by me
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    df = load_experiment(argv[0]) if argv else load_experiment()
    _, n_a, _, n_b = _counts(df)
    t = test_groups(df)
    r = revenue_test(df)
    need = sample_size_per_group(0.04, 0.008)
    print(f"Users: A {n_a}, B {n_b} (SRM p-value {srm_check(n_a, n_b):.4f})")
    print(f"Needed per group for a 0.8-point lift from 4%: {need}")
    print(f"Conversion: A {t['rate_a'] * 100:.2f}%, B {t['rate_b'] * 100:.2f}%, "
          f"lift {t['diff'] * 100:+.2f} points "
          f"(95% CI {t['ci_low'] * 100:+.2f} to {t['ci_high'] * 100:+.2f})")
    print(f"z = {t['z']:.3f}, p-value = {t['p_value']:.4f}")
    print(f"Revenue per user: A Rs {r['mean_a']:.2f}, B Rs {r['mean_b']:.2f} "
          f"(Welch p-value {r['p_value']:.4f})")
    print(segment_report(df).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
