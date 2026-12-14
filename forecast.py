"""Task 3 - forecast weekly orders and see what drives them."""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import statsmodels.formula.api as smf

FORMULA = "orders ~ week_no + festival + ad_spend_k + discount_pct"
NO_FESTIVAL = "orders ~ week_no + ad_spend_k + discount_pct"


def load_weekly(path="data/weekly_orders.csv"):
    df = pd.read_csv(path, parse_dates=["week_start"])
    df["week_no"] = range(1, len(df) + 1)
    return df


def time_split(df, test_weeks=16):
    """First weeks train, last `test_weeks` test - never shuffled."""
    return df.iloc[:-test_weeks].copy(), df.iloc[-test_weeks:].copy()


def fit_model(train, formula=FORMULA):
    return smf.ols(formula, data=train).fit()


# AI-assisted (Claude), checked by me
def coef_table(results):
    ci = results.conf_int()
    return pd.DataFrame({
        "coef": results.params,
        "ci_low": ci[0],
        "ci_high": ci[1],
        "p_value": results.pvalues,
    }).round(3)


def baseline_forecast(train, test):
    """Mean of the last 8 training weeks, repeated for every test week."""
    return pd.Series(train["orders"].tail(8).mean(), index=test.index)


def mae(actual, predicted):
    a, p = pd.Series(list(actual), dtype=float), pd.Series(list(predicted), dtype=float)
    return round(float((a - p).abs().mean()), 1)


def mape(actual, predicted):
    a, p = pd.Series(list(actual), dtype=float), pd.Series(list(predicted), dtype=float)
    return round(float(((a - p).abs() / a.abs()).mean() * 100), 1)


# AI-assisted (Claude), checked by me
def what_if(results, week_no, festival, ad_spend_k, discount_pct):
    """Forecast one week: (forecast, low, high) with a 95% prediction interval."""
    row = pd.DataFrame({"week_no": [week_no], "festival": [festival],
                        "ad_spend_k": [ad_spend_k], "discount_pct": [discount_pct]})
    f = results.get_prediction(row).summary_frame(alpha=0.05).iloc[0]
    return round(float(f["mean"])), round(float(f["obs_ci_lower"])), round(float(f["obs_ci_upper"]))


# AI-assisted (Claude), checked by me
def _chart(df, test, model_pred, base_pred, path):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(df["week_start"], df["orders"], color="#555555", label="Actual orders")
    ax.plot(test["week_start"], model_pred, color="#1f4e79", linewidth=2, label="Model forecast")
    ax.plot(test["week_start"], base_pred, color="#c55a11", linestyle="--", label="Baseline (last 8 weeks mean)")
    ax.axvline(test["week_start"].iloc[0], color="grey", linestyle=":")
    ax.set_title("Weekly orders: actual vs forecast (test = last 16 weeks)")
    ax.set_xlabel("Week")
    ax.set_ylabel("Orders")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


# AI-assisted (Claude), checked by me
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    df = load_weekly(argv[0]) if argv else load_weekly()
    train, test = time_split(df)
    model = fit_model(train)
    pred = model.predict(test)
    base = baseline_forecast(train, test)
    print(f"Train weeks: {len(train)}, test weeks: {len(test)} (first test week {test['week_start'].iloc[0]:%Y-%m-%d})")
    print(f"R-squared (training weeks): {model.rsquared:.3f}")
    print(coef_table(model).to_string())
    print(f"Test MAE: model {mae(test['orders'], pred)}, baseline {mae(test['orders'], base)}")
    print(f"Test MAPE: model {mape(test['orders'], pred)}%, baseline {mape(test['orders'], base)}%")
    print(f"ad_spend_k coefficient without festival: {fit_model(train, NO_FESTIVAL).params['ad_spend_k']:.3f}")
    fc, lo, hi = what_if(fit_model(df), 107, 1, 25, 15)
    print(f"Pongal 2026 forecast (week 107): {fc} orders (95% prediction interval {lo} to {hi})")
    os.makedirs("out", exist_ok=True)
    _chart(df, test, pred, base, os.path.join("out", "forecast.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
