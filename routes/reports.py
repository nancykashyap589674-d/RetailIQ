from flask import Blueprint, render_template
from flask_login import login_required
from services.analytics_service import (
    get_sales_data,
    get_sales_summary,
    get_customer_insights,
    get_product_performance,
    get_business_insights
)

reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/reports"
)


@reports_bp.route("/")
@login_required
def reports_dashboard():

    sales_df = get_sales_data()

    summary = get_sales_summary(sales_df)
    customer_insights = get_customer_insights(sales_df)
    product_performance = get_product_performance(sales_df)
    business_insights = get_business_insights(sales_df)

    return render_template(
        "reports.html",
        summary=summary,
        customer_insights=customer_insights,
        product_performance=product_performance,
        business_insights=business_insights
    )