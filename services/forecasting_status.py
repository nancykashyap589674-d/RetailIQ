import os
import joblib
import pandas as pd

DATASET_PATH = "datasets/forecasting_dataset.csv"
MODEL_PATH = "models/sales_forecasting.joblib"

MINIMUM_TRAINING_ROWS = 14


def get_forecasting_status():

    # Check dataset availability.
    if not os.path.exists(DATASET_PATH):
        return {
            "success": False,
            "status": "dataset_not_found",
            "message": "Forecasting dataset is not available."
        }

    df = pd.read_csv(DATASET_PATH)

    if df.empty:
        return {
            "success": False,
            "status": "empty_dataset",
            "message": "No historical sales records are available."
        }

    # Check the available training records.
    feature_columns = [
        "day_of_week",
        "day",
        "month",
        "year",
        "is_weekend",
        "revenue_lag_1",
        "revenue_lag_7",
        "units_lag_1",
        "units_lag_7",
        "revenue_rolling_7",
        "units_rolling_7"
    ]

    target_columns = ["revenue", "units_sold"]

    required_columns = feature_columns + target_columns

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        return {
            "success": False,
            "status": "invalid_dataset",
            "message": "Required forecasting columns are missing.",
            "missing_columns": missing_columns
        }

    for column in required_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    usable_data = df.dropna(
        subset=required_columns
    )

    available_rows = len(usable_data)

    # Check whether the trained model exists.
    model_exists = os.path.exists(MODEL_PATH)

    model_training_rows = None

    if model_exists:
        try:
            model_bundle = joblib.load(MODEL_PATH)
            model_training_rows = model_bundle.get(
                "training_rows"
            )
        except Exception:
            model_exists = False

    if model_exists:
        status = "model_ready"
        message = "Sales forecasting model is available."

    elif available_rows < MINIMUM_TRAINING_ROWS:
        status = "insufficient_data"
        message = "More historical sales data is required."

    else:
        status = "training_required"
        message = "Enough data is available. Model training is required."

    return {
        "success": True,
        "status": status,
        "message": message,
        "total_historical_days": len(df),
        "available_training_rows": available_rows,
        "minimum_training_rows": MINIMUM_TRAINING_ROWS,
        "remaining_training_rows": max(
            0, MINIMUM_TRAINING_ROWS - available_rows
        ),
        "model_available": model_exists,
        "model_training_rows": model_training_rows
    }