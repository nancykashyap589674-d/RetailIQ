import os
import pandas as pd


INPUT_FILE = "datasets/daily_sales.csv"
OUTPUT_FILE = "datasets/forecasting_dataset.csv"


def prepare_forecasting_data():

    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(
            "Daily sales dataset not found. Run data preparation first."
        )

    # Load daily sales records.
    df = pd.read_csv(INPUT_FILE)

    if df.empty:
        raise ValueError("Daily sales dataset is empty.")

    # Convert date and numeric columns.
    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    df["units_sold"] = pd.to_numeric(
        df["units_sold"],
        errors="coerce"
    )

    df["revenue"] = pd.to_numeric(
        df["revenue"],
        errors="coerce"
    )

    df["total_orders"] = pd.to_numeric(
        df["total_orders"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["date", "units_sold", "revenue", "total_orders"]
    )

    if df.empty:
        raise ValueError("No valid daily sales records found.")

    # Combine records if multiple rows exist for a date.
    df = (
        df.groupby("date")
        .agg(
            units_sold=("units_sold", "sum"),
            revenue=("revenue", "sum"),
            total_orders=("total_orders", "sum")
        )
        .reset_index()
    )

    df = df.sort_values("date")

    # Create a continuous daily calendar.
    date_range = pd.date_range(
        start=df["date"].min(),
        end=df["date"].max(),
        freq="D"
    )

    df = (
        df.set_index("date")
        .reindex(date_range)
        .rename_axis("date")
        .reset_index()
    )

    # Dates without sales are treated as zero-sales days.
    for column in [
        "units_sold",
        "revenue",
        "total_orders"
    ]:
        df[column] = df[column].fillna(0)

    # Calendar features.
    df["day_of_week"] = df["date"].dt.dayofweek
    df["day"] = df["date"].dt.day
    df["month"] = df["date"].dt.month
    df["year"] = df["date"].dt.year
    df["is_weekend"] = (
        df["day_of_week"] >= 5
    ).astype(int)

    # Historical sales features.
    df["revenue_lag_1"] = df["revenue"].shift(1)
    df["revenue_lag_7"] = df["revenue"].shift(7)

    df["units_lag_1"] = df["units_sold"].shift(1)
    df["units_lag_7"] = df["units_sold"].shift(7)

    # Rolling averages use only previous days.
    df["revenue_rolling_7"] = (
        df["revenue"]
        .shift(1)
        .rolling(window=7, min_periods=1)
        .mean()
    )

    df["units_rolling_7"] = (
        df["units_sold"]
        .shift(1)
        .rolling(window=7, min_periods=1)
        .mean()
    )

    # Save forecasting dataset.
    os.makedirs("datasets", exist_ok=True)

    df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    return {
        "success": True,
        "message": "Forecasting dataset prepared successfully.",
        "total_days": len(df),
        "missing_sales_days_filled": int(
            (df["revenue"] == 0).sum()
        ),
        "output_file": OUTPUT_FILE,
        "training_rows_with_7_day_history": int(
            df["revenue_lag_7"].notna().sum()
        )
    }