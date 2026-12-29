import pandas as pd
from config import db


def get_sales_data():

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
                "quantity": item.get("quantity", 0),
                "unit_price": item.get("price", 0),
                "subtotal": item.get("subtotal", 0),
                "total_amount": order.get("total_amount", 0),
                "created_at": order.get("created_at"),
                "status": order.get("status", "Completed")
            })

    df = pd.DataFrame(rows)

    if df.empty:
        return df

    df["created_at"] = pd.to_datetime(
        df["created_at"],
        utc=True,
        errors="coerce"
    )

    for column in [
        "quantity",
        "unit_price",
        "subtotal",
        "total_amount"
    ]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        ).fillna(0)

    df = df.dropna(
        subset=["order_number", "created_at"]
    ).copy()

    df["customer_email"] = (
        df["customer_email"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    df["customer_name"] = (
        df["customer_name"]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

    df["customer_key"] = df["customer_email"].where(
        df["customer_email"] != "",
        df["customer_name"].str.lower()
    )

    return df.reset_index(drop=True)


def get_sales_summary(df=None):

    if df is None:
        df = get_sales_data()

    if df.empty:
        return {
            "total_orders": 0,
            "total_revenue": 0,
            "total_units_sold": 0,
            "total_customers": 0,
            "average_order_value": 0
        }

    orders = df.drop_duplicates("order_number")

    total_orders = int(orders["order_number"].nunique())

    total_revenue = float(orders["total_amount"].sum())

    total_units_sold = int(df["quantity"].sum())

    total_customers = int(orders["customer_key"].nunique())

    average_order_value = (
        total_revenue / total_orders
        if total_orders else 0
    )

    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "total_units_sold": total_units_sold,
        "total_customers": total_customers,
        "average_order_value": round(average_order_value, 2)
    }


def get_customer_insights(df=None):

    if df is None:
        df = get_sales_data()

    if df.empty:
        return []

    orders = df.drop_duplicates(
        subset=["customer_key", "order_number"]
    )

    spending = (
        orders.groupby("customer_key")
        .agg(
            customer_name=("customer_name", "first"),
            total_orders=("order_number", "nunique"),
            total_spent=("total_amount", "sum")
        )
        .reset_index()
    )

    units = (
        df.groupby("customer_key")["quantity"]
        .sum()
        .reset_index(name="units_purchased")
    )

    insights = spending.merge(
        units,
        on="customer_key"
    )

    insights["average_order_value"] = (
        insights["total_spent"] / insights["total_orders"]
    )

    insights = insights.sort_values(
        "total_spent",
        ascending=False
    ).head(10)

    return insights.drop(
        columns=["customer_key"]
    ).to_dict("records")


def get_product_performance(df=None):

    if df is None:
        df = get_sales_data()

    if df.empty:
        return []

    performance = (
        df.groupby("product_name")
        .agg(
            units_sold=("quantity", "sum"),
            total_revenue=("subtotal", "sum"),
            average_price=("unit_price", "mean")
        )
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )

    return performance.head(10).to_dict("records")


def get_business_insights(df=None):

    if df is None:
        df = get_sales_data()

    if df.empty:
        return {
            "best_customer": "No data available",
            "best_product": "No data available",
            "repeat_customers": 0,
            "total_products_sold": 0
        }

    customers = get_customer_insights(df)
    products = get_product_performance(df)

    orders = df.drop_duplicates("order_number")

    repeat_customers = int(
        (
            orders.groupby("customer_key")["order_number"]
            .nunique() > 1
        ).sum()
    )

    return {
        "best_customer": (
            customers[0]["customer_name"]
            if customers else "No data available"
        ),
        "best_product": (
            products[0]["product_name"]
            if products else "No data available"
        ),
        "repeat_customers": repeat_customers,
        "total_products_sold": int(df["product_name"].nunique())
    }