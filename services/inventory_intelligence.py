import pandas as pd
from datetime import datetime, timezone, timedelta

from config import db


# Inventory intelligence configuration
ANALYSIS_DAYS = 30
LOW_STOCK_DAYS = 7
CRITICAL_STOCK_DAYS = 3
MINIMUM_DAILY_DEMAND = 0.01


def get_inventory_intelligence():

    products = list(db.products.find())

    if not products:
        return {
            "success": True,
            "status": "no_products",
            "message": "No products available for inventory analysis.",
            "total_products": 0,
            "healthy_products": 0,
            "low_risk_products": 0,
            "critical_products": 0,
            "products": []
        }

    # Define the analysis period.
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=ANALYSIS_DAYS)

    # Retrieve actual completed sales.
    sales_records = list(
        db.sales.find({
            "created_at": {
                "$gte": start_date,
                "$lte": end_date
            },
            "status": "Completed"
        })
    )

    # Calculate product demand from actual sales.
    demand_records = []

    for order in sales_records:

        for item in order.get("items", []):

            demand_records.append({
                "product_id": str(item.get("product_id", "")),
                "quantity": item.get("quantity", 0)
            })

    if demand_records:
        sales_df = pd.DataFrame(demand_records)

        sales_df["quantity"] = pd.to_numeric(
            sales_df["quantity"],
            errors="coerce"
        ).fillna(0)

        product_demand = (
            sales_df.groupby("product_id")["quantity"]
            .sum()
            .to_dict()
        )
    else:
        product_demand = {}

    # Calculate inventory intelligence for every product.
    inventory_results = []

    for product in products:

        product_id = str(product["_id"])

        stock = max(
            0,
            int(product.get("stock", 0))
        )

        price = max(
            0,
            float(product.get("price", 0))
        )

        total_units_sold = float(
            product_demand.get(product_id, 0)
        )

        average_daily_demand = (
            total_units_sold / ANALYSIS_DAYS
        )

        # Estimate how many days current stock can support.
        if average_daily_demand > MINIMUM_DAILY_DEMAND:
            days_remaining = round(
                stock / average_daily_demand,
                1
            )
        else:
            days_remaining = None

        # Calculate recommended reorder quantity.
        recommended_stock = round(
            average_daily_demand * 30
        )

        reorder_quantity = max(
            0,
            recommended_stock - stock
        )

        # Classify inventory risk.
        if stock == 0:
            risk = "Critical"
            recommendation = "Restock immediately."

        elif (
            days_remaining is not None
            and days_remaining <= CRITICAL_STOCK_DAYS
        ):
            risk = "Critical"
            recommendation = "Urgent replenishment required."

        elif (
            stock <= 5
            or (
                days_remaining is not None
                and days_remaining <= LOW_STOCK_DAYS
            )
        ):
            risk = "Low Stock"
            recommendation = "Plan stock replenishment."

        else:
            risk = "Healthy"
            recommendation = "Stock level is currently sufficient."

        inventory_results.append({
            "product_id": product_id,
            "product_name": product.get("name", "Unknown"),
            "category": product.get("category", "Uncategorized"),
            "price": round(price, 2),
            "current_stock": stock,
            "total_units_sold": int(total_units_sold),
            "average_daily_demand": round(
                average_daily_demand, 2
            ),
            "estimated_days_remaining": days_remaining,
            "recommended_stock": recommended_stock,
            "reorder_quantity": reorder_quantity,
            "inventory_value": round(stock * price, 2),
            "risk": risk,
            "recommendation": recommendation
        })

    # Sort critical products first.
    risk_priority = {
        "Critical": 0,
        "Low Stock": 1,
        "Healthy": 2
    }

    inventory_results.sort(
        key=lambda item: (
            risk_priority[item["risk"]],
            item["product_name"].lower()
        )
    )

    healthy_count = sum(
        item["risk"] == "Healthy"
        for item in inventory_results
    )

    low_stock_count = sum(
        item["risk"] == "Low Stock"
        for item in inventory_results
    )

    critical_count = sum(
        item["risk"] == "Critical"
        for item in inventory_results
    )

    return {
        "success": True,
        "status": "success",
        "message": "Inventory intelligence calculated successfully.",
        "analysis_period_days": ANALYSIS_DAYS,
        "total_products": len(inventory_results),
        "healthy_products": healthy_count,
        "low_risk_products": low_stock_count,
        "critical_products": critical_count,
        "total_inventory_value": round(
            sum(item["inventory_value"] for item in inventory_results),
            2
        ),
        "products": inventory_results
    }