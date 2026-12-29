import os
import pandas as pd
import matplotlib.pyplot as plt

from config import db


REPORT_DIR = "reports"
CHART_DIR = os.path.join(REPORT_DIR, "charts")


def load_sales_data():

    records = list(
        db.sales.find(
            {},
            {
                "_id": 0,
                "order_number": 1,
                "customer_name": 1,
                "customer_email": 1,
                "items": 1,
                "total_amount": 1,
                "created_at": 1
            }
        ).sort("created_at", 1)
    )

    rows = []

    for order in records:
        for item in order.get("items", []):

            rows.append({
                "order_number": order.get("order_number"),
                "customer_name": order.get("customer_name"),
                "customer_email": order.get("customer_email"),
                "product_name": item.get("product_name"),
                "quantity": item.get("quantity", 0),
                "unit_price": item.get("price", 0),
                "revenue": item.get("subtotal", 0),
                "order_total": order.get("total_amount", 0),
                "created_at": order.get("created_at")
            })

    df = pd.DataFrame(rows)

    if df.empty:
        return df

    df["created_at"] = pd.to_datetime(
        df["created_at"], utc=True, errors="coerce"
    )

    for column in [
        "quantity", "unit_price", "revenue", "order_total"
    ]:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    df = df.dropna(
        subset=[
            "order_number", "created_at",
            "quantity", "unit_price", "revenue"
        ]
    )

    df = df[
        (df["quantity"] > 0) &
        (df["unit_price"] >= 0) &
        (df["revenue"] >= 0)
    ].copy()

    df["customer_email"] = (
        df["customer_email"].fillna("").astype(str).str.strip().str.lower()
    )

    df["customer_name"] = (
        df["customer_name"].fillna("Unknown").astype(str).str.strip()
    )

    df["customer_key"] = df["customer_email"].where(
        df["customer_email"] != "",
        df["customer_name"].str.lower()
    )

    return df.reset_index(drop=True)


def analyze_sales(df):

    if df.empty:
        return {"message": "No sales data available for analysis."}

    orders = df.drop_duplicates("order_number")

    daily = (
        df.assign(date=df["created_at"].dt.date)
        .groupby("date")
        .agg(
            revenue=("revenue", "sum"),
            units_sold=("quantity", "sum")
        )
        .reset_index()
    )

    monthly = (
        df.assign(month=df["created_at"].dt.strftime("%Y-%m"))
        .groupby("month")
        .agg(
            revenue=("revenue", "sum"),
            units_sold=("quantity", "sum")
        )
        .reset_index()
    )

    products = (
        df.groupby("product_name")
        .agg(
            revenue=("revenue", "sum"),
            units_sold=("quantity", "sum")
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )

    order_customers = orders.copy()

    order_customers["customer_key"] = (
        order_customers["customer_email"].fillna("").astype(str).str.strip().str.lower()
    )

    order_customers["customer_key"] = order_customers["customer_key"].where(
        order_customers["customer_key"] != "",
        order_customers["customer_name"].fillna("Unknown").astype(str).str.lower()
    )

    customers = (
        df.groupby("customer_key")
        .agg(
            customer_name=("customer_name", "first"),
            total_spent=("revenue", "sum"),
            units_purchased=("quantity", "sum")
        )
        .reset_index()
        .sort_values("total_spent", ascending=False)
    )

    customer_order_counts = (
        order_customers.groupby("customer_key")["order_number"]
        .nunique()
    )

    customers["total_orders"] = (
        customers["customer_key"]
        .map(customer_order_counts)
        .fillna(0)
        .astype(int)
    )

    return {
        "total_orders": int(orders["order_number"].nunique()),
        "total_revenue": round(float(orders["order_total"].sum()), 2),
        "total_units_sold": int(df["quantity"].sum()),
        "unique_customers": int(order_customers["customer_key"].nunique()),
        "average_order_value": round(float(orders["order_total"].mean()), 2),
        "daily_sales": daily,
        "monthly_sales": monthly,
        "product_performance": products,
        "customer_performance": customers.drop(
            columns=["customer_key"]
        )
    }


def generate_eda_charts(results):

    os.makedirs(CHART_DIR, exist_ok=True)

    chart_files = []

    daily = results["daily_sales"]

    if not daily.empty:
        plt.figure(figsize=(10, 5))
        plt.plot(daily["date"], daily["revenue"], marker="o")
        plt.title("Daily Revenue Trend")
        plt.xlabel("Date")
        plt.ylabel("Revenue")
        plt.xticks(rotation=30)
        plt.tight_layout()

        path = os.path.join(CHART_DIR, "daily_revenue.png")
        plt.savefig(path, dpi=150)
        plt.close()
        chart_files.append(path)

    products = results["product_performance"]

    if not products.empty:
        plt.figure(figsize=(10, 5))
        plt.bar(products["product_name"], products["revenue"])
        plt.title("Product Revenue Comparison")
        plt.xlabel("Product")
        plt.ylabel("Revenue")
        plt.xticks(rotation=30)
        plt.tight_layout()

        path = os.path.join(CHART_DIR, "product_revenue.png")
        plt.savefig(path, dpi=150)
        plt.close()
        chart_files.append(path)

    customers = results["customer_performance"].head(10)

    if not customers.empty:
        plt.figure(figsize=(10, 5))
        plt.bar(customers["customer_name"], customers["total_spent"])
        plt.title("Top Customers by Spending")
        plt.xlabel("Customer")
        plt.ylabel("Total Spending")
        plt.xticks(rotation=30)
        plt.tight_layout()

        path = os.path.join(CHART_DIR, "customer_spending.png")
        plt.savefig(path, dpi=150)
        plt.close()
        chart_files.append(path)

    return chart_files


def save_eda_report(results):

    os.makedirs(REPORT_DIR, exist_ok=True)

    summary = {
        "total_orders": results["total_orders"],
        "total_revenue": results["total_revenue"],
        "total_units_sold": results["total_units_sold"],
        "unique_customers": results["unique_customers"],
        "average_order_value": results["average_order_value"]
    }

    pd.DataFrame([summary]).to_csv(
        os.path.join(REPORT_DIR, "eda_summary.csv"), index=False
    )

    results["daily_sales"].to_csv(
        os.path.join(REPORT_DIR, "daily_sales_analysis.csv"), index=False
    )

    results["monthly_sales"].to_csv(
        os.path.join(REPORT_DIR, "monthly_sales_analysis.csv"), index=False
    )

    results["product_performance"].to_csv(
        os.path.join(REPORT_DIR, "product_performance.csv"), index=False
    )

    results["customer_performance"].to_csv(
        os.path.join(REPORT_DIR, "customer_performance.csv"), index=False
    )

    return "EDA reports saved successfully."


def run_eda():

    df = load_sales_data()

    if df.empty:
        return {
            "success": False,
            "message": "No valid sales data found in MongoDB."
        }

    results = analyze_sales(df)

    chart_files = generate_eda_charts(results)
    report_message = save_eda_report(results)

    return {
        "success": True,
        "message": "Exploratory Data Analysis completed successfully.",
        "records_analyzed": len(df),
        "summary": {
            "total_orders": results["total_orders"],
            "total_revenue": results["total_revenue"],
            "total_units_sold": results["total_units_sold"],
            "unique_customers": results["unique_customers"],
            "average_order_value": results["average_order_value"]
        },
        "charts_generated": len(chart_files),
        "chart_files": chart_files,
        "report": report_message
    }