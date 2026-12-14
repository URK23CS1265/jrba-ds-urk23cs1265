import pandas as pd
import pytest

import abtest
import analysis
import forecast
import stats_utils


@pytest.fixture(scope="module")
def orders():
    return analysis.clean_orders(analysis.load_raw("data/orders.csv"))


def test_clean_orders_row_count(orders):
    assert len(orders) == 1196


def test_pct_change_uses_old_value():
    assert stats_utils.pct_change(200, 250) == 25.0


def test_sample_size_per_group():
    assert abtest.sample_size_per_group(0.04, 0.008) == 10317


def test_forecast_split():
    train, test = forecast.time_split(forecast.load_weekly())
    assert (len(train), len(test)) == (88, 16)


# ---- my own tests below ----
# AI-assisted (Claude), checked by me: all tests below
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

# ---- Task 4: one test per bug in stats_utils.py ----
def test_pct_change_negative_when_value_drops():
    assert stats_utils.pct_change(250, 200) == -20.0


def test_sample_std_divides_by_n_minus_1():
    assert stats_utils.sample_std([2, 4, 4, 4, 5, 5, 7, 9]) == 2.138


def test_proportion_ci_standard_error():
    assert stats_utils.proportion_ci(48, 1200) == (0.0289, 0.0511)


def test_two_sided_p_handles_negative_and_zero_z():
    assert stats_utils.two_sided_p(1.96) == 0.05
    assert stats_utils.two_sided_p(-2.896) == 0.0038
    assert stats_utils.two_sided_p(0) == 1.0


def test_bonferroni_multiplies_and_caps_at_one():
    assert stats_utils.bonferroni([0.0001, 0.1343, 0.0384]) == [0.0003, 0.4029, 0.1152]
    assert stats_utils.bonferroni([0.02, 0.5]) == [0.04, 1.0]


def test_mape_skips_zero_actuals():
    assert stats_utils.mape([100, 0, 200], [90, 5, 230]) == 12.5


# ---- Task 1: analysis.py ----
def test_clean_orders_does_not_change_input():
    raw = analysis.load_raw("data/orders.csv")
    before = raw.copy()
    analysis.clean_orders(raw)
    pd.testing.assert_frame_equal(raw, before)


def test_clean_orders_rules_on_small_sample():
    raw = pd.DataFrame({
        "order_id": ["NH1", "NH1", "NH2", "NH3"],
        "order_date": [" 07-04-2025", "07-04-2025", "2025-04-08", "2025-04-09"],
        "customer_id": ["C1"] * 4,
        "state": ["Kerala"] * 4,
        "zone": ["Other South"] * 4,
        "category": ["saree", "saree", "TOWEL", "dhoti"],
        "quantity": ["2", "2", "0", " 3 "],
        "unit_price": ["Rs 1,250", "Rs 1,250", "100", "200"],
        "payment": ["cod", "cod", "Card", " upi"],
        "courier": ["SwiftShip"] * 4,
        "delivered_late": ["yes", "yes", "No", "NO"],
        "returned": ["No"] * 4,
    })
    out = analysis.clean_orders(raw)
    assert list(out["order_id"]) == ["NH1", "NH3"]  # R6 duplicate, R7 quantity 0
    assert out.loc[0, "order_date"] == pd.Timestamp("2025-04-07")  # DD-MM-YYYY read correctly
    assert out.loc[0, "unit_price"] == 1250 and out.loc[0, "revenue"] == 2500
    assert list(out["payment"]) == ["COD", "UPI"] and list(out["category"]) == ["Saree", "Dhoti"]
    assert list(out["delivered_late"]) == [1, 0]


def test_kpis_and_late_rate_table(orders):
    k = analysis.kpis(orders)
    assert k == {"orders": 1196, "customers": 329, "revenue": 2926610, "aov": 2447.0,
                 "repeat_customer_pct": 65.3, "late_pct": 13.0, "return_pct": 5.9}
    t = analysis.late_rate_table(orders)
    assert list(t.loc["SwiftShip"]) == [4.6, 10.3, 23.0, 15.9]
    assert list(t.loc["Vel Couriers"]) == [7.0, 15.0, 33.3, 10.8]


def test_sql_queries(orders):
    r = analysis.run_queries(orders)
    assert set(r) == {"revenue_by_category", "top_customers", "monthly_summary", "late_by_courier_zone"}
    assert list(r["revenue_by_category"].iloc[0]) == ["Saree", 558, 2225800]
    assert list(r["top_customers"].iloc[0]) == ["C1469", 20, 70970]
    assert len(r["top_customers"]) == 5 and len(r["monthly_summary"]) == 12
    assert list(r["late_by_courier_zone"].iloc[0]) == ["SwiftShip", "Other South", 155, 16, 10.3]


def test_load_raw_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        analysis.load_raw(tmp_path / "nope.csv")


def test_analysis_main_prints_and_writes_files(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert analysis.main([str(DATA / "orders.csv")]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "Raw rows: 1212", "Clean rows: 1196", "Revenue: Rs 2926610",
        "Average order value: Rs 2447.00", "Repeat customers: 65.3%", "Late deliveries: 13.0%"]
    for f in ("orders_clean.csv", "monthly_revenue.png", "late_by_courier.png"):
        assert (tmp_path / "out" / f).exists()


# ---- Task 2: abtest.py ----
def test_srm_check_detects_broken_split():
    assert abtest.srm_check(5000, 5300) == 0.0031
    assert abtest.srm_check(5000, 5000) == 1.0


def test_sample_size_halving_lift_needs_about_4x_users():
    assert abtest.sample_size_per_group(0.04, 0.004) == 39475
    assert abtest.sample_size_per_group(0.10, 0.02) == 3841


def test_proportion_test_is_two_sided():
    up = abtest.proportion_test(200, 5000, 250, 5000)
    down = abtest.proportion_test(250, 5000, 200, 5000)
    assert up == {"rate_a": 0.04, "rate_b": 0.05, "diff": 0.01, "z": 2.412,
                  "p_value": 0.0159, "ci_low": 0.0019, "ci_high": 0.0181}
    assert down["z"] == -2.412 and down["p_value"] == up["p_value"]


def test_test_groups_and_revenue_test():
    df = abtest.load_experiment()
    t = abtest.test_groups(df)
    assert (t["rate_a"], t["rate_b"], t["z"], t["p_value"]) == (0.0388, 0.0463, 2.896, 0.0038)
    r = abtest.revenue_test(df)
    assert (r["mean_a"], r["mean_b"]) == (78.45, 81.56)
    assert r["p_value"] == pytest.approx(0.5886, abs=0.0002)


def test_segment_report_bonferroni():
    seg = abtest.segment_report(abtest.load_experiment())
    assert list(seg.index) == ["Android", "Desktop", "iOS"]
    assert seg.loc["iOS", "diff_pts"] == -1.32
    assert seg.loc["iOS", "p_bonferroni"] == pytest.approx(0.1152, abs=0.0002)
    assert (seg["p_bonferroni"] <= 1).all()


def test_segment_report_caps_bonferroni_at_one():
    # identical rates in both groups -> p = 1.0, so p * 2 segments must be capped at 1.0
    df = pd.DataFrame({"group": ["A", "A", "B", "B"] * 2, "device": ["x"] * 4 + ["y"] * 4,
                       "converted": [1, 0, 1, 0] * 2, "revenue": 0})
    assert (abtest.segment_report(df)["p_bonferroni"] == 1.0).all()


def test_abtest_main_output(capsys):
    assert abtest.main([]) == 0
    first = capsys.readouterr().out.splitlines()[0]
    assert first == "Users: A 12018, B 11982 (SRM p-value 0.8162)"


# ---- Task 3: forecast.py ----
def test_time_split_keeps_order_and_adds_week_no():
    df = forecast.load_weekly()
    train, test = forecast.time_split(df)
    assert train["week_start"].max() < test["week_start"].min()
    assert list(df["week_no"])[:2] == [1, 2] and df["week_no"].iloc[-1] == 104
    assert test["week_start"].iloc[0] == pd.Timestamp("2025-09-08")


def test_model_beats_baseline_and_coefficients():
    train, test = forecast.time_split(forecast.load_weekly())
    model = forecast.fit_model(train)
    assert round(model.rsquared, 3) == 0.965
    table = forecast.coef_table(model)
    assert list(table.index)[0] == "Intercept"
    assert table.loc["festival", "coef"] == pytest.approx(181.825, abs=0.01)
    mae_model = forecast.mae(test["orders"], model.predict(test))
    mae_base = forecast.mae(test["orders"], forecast.baseline_forecast(train, test))
    assert mae_model < mae_base
    assert forecast.fit_model(train, forecast.NO_FESTIVAL).params["ad_spend_k"] == pytest.approx(13.084, abs=0.01)


def test_mae_mape_and_baseline():
    assert forecast.mae([10, 20], [12, 17]) == 2.5
    assert forecast.mape([100, 200], [110, 180]) == 10.0
    train = pd.DataFrame({"orders": list(range(100, 110))})
    test = pd.DataFrame({"orders": [0, 0]}, index=[10, 11])
    base = forecast.baseline_forecast(train, test)
    assert list(base) == [105.5, 105.5] and list(base.index) == [10, 11]


def test_what_if_pongal_2026():
    model = forecast.fit_model(forecast.load_weekly())
    f, lo, hi = forecast.what_if(model, 107, 1, 25, 15)
    assert abs(f - 721) <= 1 and abs(lo - 680) <= 1 and abs(hi - 761) <= 1


def test_forecast_main_writes_chart(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert forecast.main([str(DATA / "weekly_orders.csv")]) == 0
    assert (tmp_path / "out" / "forecast.png").exists()
    assert "Pongal 2026 forecast" in capsys.readouterr().out
