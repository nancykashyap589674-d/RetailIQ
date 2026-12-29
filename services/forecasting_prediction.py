import os
import joblib
import pandas as pd


DATASET_PATH = "datasets/forecasting_dataset.csv"
MODEL_PATH = "models/sales_forecasting.joblib"


def generate_next_day_forecast():

    # Check whether a trained model exists.
    if not os.path.exists(MODEL_PATH):
        return {
            "success": False,
            "status": "model_not_available",
            "message": "A trained forecasting model is not available yet."
        }

    # Load historical sales data.
    if not os.path.exists(DATASET_PATH):
        return {
            "success": False,
            "message": "Forecasting dataset not found."
        }

    df = pd.read_csv(DATASET_PATH)

    if df.empty:
        return {
            "success": False,
            "message": "No historical sales data available."
        }

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    df = df.dropna(subset=["date"])
    df = df.sort_values("date").reset_index(drop=True)

    # Require seven consecutive days of historical data.
    if len(df) < 7:
        return {
            "success": False,
            "status": "insufficient_history",
            "message": "At least seven days of history are required.",
            "available_days": len(df)
        }

    last_seven = df.tail(7)

    expected_dates = pd.date_range(
        end=last_seven["date"].iloc[-1],
        periods=7,
        freq="D"
    )

    if not last_seven["date"].reset_index(drop=True).equals(
        pd.Series(expected_dates)
    ):
        return {
            "success": False,
            "status": "missing_history",
            "message": "Seven consecutive days of sales history are required."
        }

    # Prepare the next day's date.
    last_date = df["date"].iloc[-1]
    forecast_date = last_date + pd.Timedelta(days=1)

    # Find the value from seven days before the forecast date.
    seven_days_ago = df.iloc[-7]

    # Calculate next-day model features.
    features = {
        "day_of_week": forecast_date.dayofweek,
        "day": forecast_date.day,
        "month": forecast_date.month,
        "year": forecast_date.year,
        "is_weekend": int(forecast_date.dayofweek >= 5),
        "revenue_lag_1": float(df.iloc[-1]["revenue"]),
        "revenue_lag_7": float(seven_days_ago["revenue"]),
        "units_lag_1": float(df.iloc[-1]["units_sold"]),
        "units_lag_7": float(seven_days_ago["units_sold"]),
        "revenue_rolling_7": float(last_seven["revenue"].mean()),
        "units_rolling_7": float(last_seven["units_sold"].mean())
    }

    # Load saved forecasting models.
    bundle = joblib.load(MODEL_PATH)

    model_features = bundle["features"]

    input_data = pd.DataFrame(
        [features],
        columns=model_features
    )

    # Generate revenue and unit predictions.
    revenue_prediction = bundle["models"]["revenue"].predict(
        input_data
    )[0]

    units_prediction = bundle["models"]["units_sold"].predict(
        input_data
    )[0]

    return {
        "success": True,
        "forecast_date": forecast_date.strftime("%Y-%m-%d"),
        "predicted_revenue": round(max(0, float(revenue_prediction)), 2),
        "predicted_units_sold": max(0, int(round(units_prediction))),
        "model_training_rows": bundle["training_rows"],
        "message": "Next-day sales forecast generated successfully."
    }