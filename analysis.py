"""Task 1 - clean Nesavu's orders, compute KPIs, run the SQL file, draw charts."""
import os
import sqlite3
import sys

import matplotlib

matplotlib.use("Agg")  # no display needed (also works on GitHub Actions)
import matplotlib.pyplot as plt
import pandas as pd

ZONES = ["Tamil Nadu", "Other South", "Rest of India"]


def load_raw(path):
    """Read every value as text, exactly as exported."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _parse_dates(s):
    """YYYY-MM-DD and DD-MM-YYYY both -> datetime (R4)."""
    iso = s.str.match(r"^\d{4}-\d{2}-\d{2}$")
    out = pd.to_datetime(s.where(iso), format="%Y-%m-%d", errors="coerce")
    return out.fillna(pd.to_datetime(s.where(~iso), format="%d-%m-%Y", errors="coerce"))


def _whole_quantity(s):
    """Quantity as float; NaN where empty / not a whole number (R7 helper)."""
    q = pd.to_numeric(s, errors="coerce")
    return q.where(q == q.round())


# AI-assisted (Claude), checked by me
def _clean_steps(raw):
    """Apply R1-R8 in order; return (clean_df, {rule: rows_removed})."""
    removed = {}
    df = raw.reset_index(drop=True)  # a new frame, so the input never changes
    # R1: strip spaces from every value
    df = df.apply(lambda col: col.str.strip())
    # R2: category Title case, payment UPPER case
    df["category"] = df["category"].str.title()
    df["payment"] = df["payment"].str.upper()
    # R3: unit_price -> whole number ("Rs 1,250" -> 1250)
    price = df["unit_price"].str.replace(r"(?i)rs\.?|₹|,", "", regex=True).str.strip()
    df["unit_price"] = pd.to_numeric(price, errors="coerce").round().astype("Int64")
    # R4: order_date -> datetime
    df["order_date"] = _parse_dates(df["order_date"])
    # R5: Yes/No -> 1/0
    for col in ("delivered_late", "returned"):
        df[col] = (df[col].str.lower() == "yes").astype(int)
    # R6: drop repeated order_id, keep first
    n = len(df)
    df = df.drop_duplicates("order_id", keep="first")
    removed["R6"] = n - len(df)
    # R7: quantity must be a whole number >= 1
    n = len(df)
    q = _whole_quantity(df["quantity"])
    df = df[q >= 1].copy()
    df["quantity"] = q[df.index].astype(int)
    removed["R7"] = n - len(df)
    # R8: revenue, original 12 columns first, index reset
    df["unit_price"] = df["unit_price"].astype(int)
    df["revenue"] = (df["quantity"] * df["unit_price"]).astype(int)
    return df.reset_index(drop=True), removed


def clean_orders(raw):
    """Return a new, cleaned DataFrame (rules R1-R8)."""
    return _clean_steps(raw)[0]


def rows_removed(raw):
    """How many rows each rule removed, for the report."""
    return _clean_steps(raw)[1]


# AI-assisted (Claude), checked by me
def kpis(df):
    orders = len(df)
    per_customer = df.groupby("customer_id").size()
    revenue = int(df["revenue"].sum())
    return {
        "orders": orders,
        "customers": int(df["customer_id"].nunique()),
        "revenue": revenue,
        "aov": round(revenue / orders, 2),
        "repeat_customer_pct": round(float((per_customer >= 2).mean() * 100), 1),
        "late_pct": round(float(df["delivered_late"].mean() * 100), 1),
        "return_pct": round(float(df["returned"].mean() * 100), 1),
    }


# AI-assisted (Claude), checked by me
def late_rate_table(df):
    """Late % per courier (rows, A-Z) by zone, plus an 'All' column."""
    by_zone = df.groupby(["courier", "zone"])["delivered_late"].mean().unstack() * 100
    by_zone = by_zone.reindex(columns=ZONES)
    by_zone["All"] = df.groupby("courier")["delivered_late"].mean() * 100
    return by_zone.sort_index().round(1)


def run_queries(df, sql_path="queries.sql"):
    """Load df into an in-memory SQLite table called orders and run every '-- name:' query in sql_path."""
    con = sqlite3.connect(":memory:")
    table = df.copy()
    table["order_date"] = table["order_date"].dt.strftime("%Y-%m-%d")
    table.to_sql("orders", con, index=False)
    results, name, lines = {}, None, []
    for line in open(sql_path, encoding="utf-8").read().splitlines() + ["-- name: END"]:
        if line.strip().lower().startswith("-- name:"):
            if name and "".join(lines).strip():
                results[name] = pd.read_sql_query("\n".join(lines), con)
            name, lines = line.split(":", 1)[1].strip(), []
        else:
            lines.append(line)
    con.close()
    return results


# AI-assisted (Claude), checked by me
def _charts(df, table, out_dir):
    monthly = df.groupby(df["order_date"].dt.strftime("%Y-%m"))["revenue"].sum()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(monthly.index, monthly.values, color="#1f4e79")
    ax.set_title("Revenue by month, 2025")
    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue (Rs)")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "monthly_revenue.png"), dpi=120)
    plt.close(fig)

    ax = table.T.plot(kind="bar", figsize=(9, 4.5), color=["#c55a11", "#1f4e79"])
    ax.set_title("Late deliveries by zone and courier (All = overall)")
    ax.set_xlabel("Zone")
    ax.set_ylabel("Late deliveries (%)")
    ax.tick_params(axis="x", rotation=0)
    for c in ax.containers:
        ax.bar_label(c, fmt="%.1f", fontsize=8)
    ax.legend(title="Courier")
    ax.figure.tight_layout()
    ax.figure.savefig(os.path.join(out_dir, "late_by_courier.png"), dpi=120)
    plt.close(ax.figure)


# AI-assisted (Claude), checked by me
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path = argv[0] if argv else "data/orders.csv"
    raw = load_raw(path)
    df, removed = _clean_steps(raw)
    k = kpis(df)
    out_dir = "out"
    os.makedirs(out_dir, exist_ok=True)
    out = df.copy()
    out["order_date"] = out["order_date"].dt.strftime("%Y-%m-%d")
    out.to_csv(os.path.join(out_dir, "orders_clean.csv"), index=False)
    pd.Series(removed, name="rows_removed").to_csv(os.path.join(out_dir, "rows_removed.csv"))
    _charts(df, late_rate_table(df), out_dir)
    print(f"Raw rows: {len(raw)}")
    print(f"Clean rows: {len(df)}")
    print(f"Revenue: Rs {k['revenue']}")
    print(f"Average order value: Rs {k['aov']:.2f}")
    print(f"Repeat customers: {k['repeat_customer_pct']:.1f}%")
    print(f"Late deliveries: {k['late_pct']:.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
