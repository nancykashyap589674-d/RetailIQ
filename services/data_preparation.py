import os
import pandas as pd

from config import db


# Dataset storage location
DATASET_DIR = "datasets"


def extract_sales_data():

    sales_records = list(
        db.sales.find(
            {},
            {
                "_id": 0,
                "order_number": 1,
                "customer_name": 1,
                "customer_email": 1,
                "items": 1,
                "total_amount": 1,
                "created_at": 1,
                "status": 1
            }
        ).sort("created_at", 1)
    )

    rows = []

    for order in sales_records:

        for item in order.get("items", []):

            rows.append({
                "order_number": order.get("order_number"),
                "customer_name": order.get("customer_name"),
                "customer_email": order.get("customer_email"),
                "product_name": item.get("product_name"),
                "quantity": item.get("quantity"),
                "unit_price": item.get("price"),
                "subtotal": item.get("subtotal"),
                "order_total": order.get("total_amount"),
                "created_at": order.get("created_at"),
                "status": order.get("status", "Completed")
            })

    return pd.DataFrame(rows)


def clean_sales_data(df):

    if df.empty:
        return pd.DataFrame()

    df = df.copy()

    # Remove records without essential information.
    df = df.dropna(
        subset=[
            "order_number",
            "product_name",
            "created_at"
        ]
    )

    # Clean text columns.
    for column in [
        "order_number",
        "product_name",
        "customer_name",
        "customer_email"
    ]:
        df[column] = (
            df[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    # Standardize dates.
    df["created_at"] = pd.to_datetime(
        df["created_at"],
        utc=True,
        errors="coerce"
    )

    # Convert numerical columns.
    for column in [
        "quantity",
        "unit_price",
        "subtotal",
        "order_total"
    ]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Remove invalid dates and values.
    df = df.dropna(
        subset=[
            "created_at",
            "quantity",
            "unit_price"
        ]
    )

    df = df[
        (df["quantity"] > 0) &
        (df["unit_price"] >= 0)
    ]

    # Calculate subtotal if missing.
    df["subtotal"] = df["subtotal"].fillna(
        df["quantity"] * df["unit_price"]
    )

    # Remove invalid subtotals.
    df = df[df["subtotal"] >= 0]

    # Add date features.
    df["date"] = df["created_at"].dt.strftime("%Y-%m-%d")
    df["year"] = df["created_at"].dt.year
    df["month"] = df["created_at"].dt.month
    df["day"] = df["created_at"].dt.day
    df["day_of_week"] = df["created_at"].dt.dayofweek

    return df.reset_index(drop=True)


def create_daily_sales_data(df):

    if df.empty:
        return pd.DataFrame()

    daily_sales = (
        df.groupby("date")
        .agg(
            units_sold=("quantity", "sum"),
            revenue=("subtotal", "sum"),
            total_orders=("order_number", "nunique")
        )
        .reset_index()
    )

    daily_sales["date"] = pd.to_datetime(
        daily_sales["date"]
    )

    daily_sales = daily_sales.sort_values("date")

    return daily_sales.reset_index(drop=True)


def prepare_and_save_datasets():

    os.makedirs(DATASET_DIR, exist_ok=True)

    raw_data = extract_sales_data()

    if raw_data.empty:
        return {
            "success": False,
            "message": "No sales records found in MongoDB.",
            "raw_records": 0,
            "clean_records": 0,
            "daily_records": 0
        }

    cleaned_data = clean_sales_data(raw_data)

    if cleaned_data.empty:
        return {
            "success": False,
            "message": "No valid sales records after cleaning.",
            "raw_records": len(raw_data),
            "clean_records": 0,
            "daily_records": 0
        }

    daily_data = create_daily_sales_data(cleaned_data)

    # Save prepared datasets.
    cleaned_data.to_csv(
        os.path.join(DATASET_DIR, "cleaned_sales.csv"),
        index=False
    )

    daily_data.to_csv(
        os.path.join(DATASET_DIR, "daily_sales.csv"),
        index=False
    )

    return {
        "success": True,
        "message": "Sales datasets prepared successfully.",
        "raw_records": len(raw_data),
        "clean_records": len(cleaned_data),
        "daily_records": len(daily_data),
        "total_revenue": round(
            float(cleaned_data["subtotal"].sum()), 2
        ),
        "total_units_sold": int(
            cleaned_data["quantity"].sum()
        )
    }