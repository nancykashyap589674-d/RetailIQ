import os
import joblib
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


DATASET_PATH = "datasets/forecasting_dataset.csv"
MODEL_PATH = "models/sales_forecasting.joblib"

FEATURE_COLUMNS = [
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

TARGET_COLUMNS = ["revenue", "units_sold"]

MINIMUM_TRAINING_ROWS = 14


def train_sales_forecasting_models():

    # Check whether the dataset exists.
    if not os.path.exists(DATASET_PATH):
        return {
            "success": False,
            "message": "Forecasting dataset not found."
        }

    # Load historical sales data.
    df = pd.read_csv(DATASET_PATH)

    required_columns = FEATURE_COLUMNS + TARGET_COLUMNS

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        return {
            "success": False,
            "message": "Required columns are missing.",
            "missing_columns": missing_columns
        }

    # Convert numerical columns safely.
    for column in required_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Remove incomplete historical records.
    df = df.dropna(
        subset=required_columns
    ).copy()

    df = df.sort_values("date").reset_index(drop=True)

    available_rows = len(df)

    # Avoid training on insufficient historical data.
    if available_rows < MINIMUM_TRAINING_ROWS:
        return {
            "success": False,
            "status": "insufficient_data",
            "message": (
                "More historical sales data is required "
                "before training a reliable forecasting model."
            ),
            "available_training_rows": available_rows,
            "minimum_required_rows": MINIMUM_TRAINING_ROWS,
            "model_trained": False
        }

    X = df[FEATURE_COLUMNS]

    # Prepare both forecasting targets.
    targets = {
        "revenue": df["revenue"],
        "units_sold": df["units_sold"]
    }

    # Chronological split: older records for training,
    # newer records for testing.
    split_index = int(len(df) * 0.8)

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    trained_models = {}
    evaluation_results = {}

    for target_name, y in targets.items():

        y_train = y.iloc[:split_index]
        y_test = y.iloc[split_index:]

        model = RandomForestRegressor(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)

        mae = mean_absolute_error(
            y_test,
            predictions
        )

        rmse = mean_squared_error(
            y_test,
            predictions
        ) ** 0.5

        evaluation_results[target_name] = {
            "mae": round(float(mae), 2),
            "rmse": round(float(rmse), 2),
            "test_records": len(y_test)
        }

        trained_models[target_name] = model

    # Save both trained models and their feature information.
    os.makedirs("models", exist_ok=True)

    model_bundle = {
        "models": trained_models,
        "features": FEATURE_COLUMNS,
        "targets": TARGET_COLUMNS,
        "training_rows": available_rows,
        "evaluation": evaluation_results
    }

    joblib.dump(model_bundle, MODEL_PATH)

    return {
        "success": True,
        "message": "Sales forecasting models trained successfully.",
        "training_rows": available_rows,
        "testing_rows": len(X_test),
        "evaluation": evaluation_results,
        "model_file": MODEL_PATH
    }