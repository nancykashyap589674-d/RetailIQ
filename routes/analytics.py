from flask import Blueprint, render_template, request
from flask_login import login_required
import pandas as pd

from services.analytics_service import (
    get_sales_data,
    get_sales_summary,
    get_customer_insights,
    get_product_performance,
    get_business_insights
)

analytics_bp = Blueprint(
    "analytics",
    __name__,
    url_prefix="/analytics"
)


@analytics_bp.route("/")
@login_required
def analytics_dashboard():

    # Load sales data once.
    all_sales = get_sales_data()

    # Read date filters.
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    # Apply date filters.
    df = all_sales.copy()

    if start_date:
        start = pd.to_datetime(
            start_date, utc=True, errors="coerce"
        )

        if pd.notna(start):
            df = df[df["created_at"] >= start]

    if end_date:
        end = pd.to_datetime(
            end_date, utc=True, errors="coerce"
        )

        if pd.notna(end):
            end = end + pd.Timedelta(days=1)
            df = df[df["created_at"] < end]

    # Calculate filtered KPIs and insights.
    summary = get_sales_summary(df)
    customer_insights = get_customer_insights(df)
    product_performance = get_product_performance(df)
    business_insights = get_business_insights(df)

    # Prepare monthly revenue.
    monthly_sales = []

    if not df.empty:

        orders_df = df.drop_duplicates(
            subset=["order_number"]
        ).copy()

        orders_df["month"] = (
            orders_df["created_at"].dt.strftime("%Y-%m")
        )

        monthly_data = (
            orders_df.groupby("month")["total_amount"]
            .sum()
            .reset_index()
        )

        monthly_sales = monthly_data.to_dict("records")

    return render_template(
        "analytics.html",
        summary=summary,
        monthly_sales=monthly_sales,
        customer_insights=customer_insights,
        product_performance=product_performance,
        business_insights=business_insights,
        start_date=start_date,
        end_date=end_date
    )