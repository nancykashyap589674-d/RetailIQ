from flask import Flask, render_template
from flask_login import LoginManager, login_required
from flask_wtf.csrf import CSRFProtect
import os

from config import db
from extensions import limiter

from routes.auth import auth_bp, load_user
from routes.products import products_bp
from routes.sales import sales_bp
from routes.customers import customers_bp
from routes.inventory import inventory_bp
from routes.analytics import analytics_bp
from routes.forecasting import forecasting_bp
from routes.customer_segmentation import customer_segmentation_bp
from routes.inventory_intelligence import inventory_intelligence_bp
from routes.reports import reports_bp


app = Flask(__name__)

# Security configuration
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY is not configured.")

# CSRF protection
csrf = CSRFProtect(app)

# Rate limiting
limiter.init_app(app)

# Flask Login configuration
login_manager = LoginManager()
login_manager.init_app(app)

login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.user_loader(load_user)


# Register application modules
app.register_blueprint(auth_bp)
app.register_blueprint(products_bp)
app.register_blueprint(sales_bp)
app.register_blueprint(customers_bp)
app.register_blueprint(inventory_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(forecasting_bp)
app.register_blueprint(customer_segmentation_bp)
app.register_blueprint(inventory_intelligence_bp)
app.register_blueprint(reports_bp)


@app.route("/")
@login_required
def home():

    # Fetch completed orders only
    sales = list(
        db.sales.find(
            {"status": "Completed"}
        ).sort("created_at", 1)
    )

    # Sales KPIs
    total_orders = len(sales)

    total_revenue = round(
        sum(float(order.get("total_amount", 0)) for order in sales),
        2
    )

    total_customers = db.customers.count_documents({})

    # Product and inventory information
    products = list(db.products.find().sort("name", 1))

    total_products = len(products)

    total_units = sum(
        int(product.get("stock", 0)) for product in products
    )

    inventory_value = round(
        sum(
            float(product.get("stock", 0)) *
            float(product.get("price", 0))
            for product in products
        ),
        2
    )

    low_stock_products = [
        {
            "name": product.get("name", "Unknown"),
            "stock": product.get("stock", 0)
        }
        for product in products
        if 0 < product.get("stock", 0) <= 5
    ]

    out_of_stock_products = [
        {
            "name": product.get("name", "Unknown"),
            "stock": 0
        }
        for product in products
        if product.get("stock", 0) == 0
    ]

    # Monthly revenue
    monthly_revenue = {}

    for order in sales:
        created_at = order.get("created_at")

        if created_at:
            month = created_at.strftime("%Y-%m")

            monthly_revenue[month] = (
                monthly_revenue.get(month, 0)
                + float(order.get("total_amount", 0))
            )

    monthly_sales = [
        {
            "month": month,
            "revenue": round(revenue, 2)
        }
        for month, revenue in sorted(monthly_revenue.items())
    ]

    # Top-selling products
    product_totals = {}

    for order in sales:
        for item in order.get("items", []):

            product_name = item.get(
                "product_name", "Unknown"
            )

            if product_name not in product_totals:
                product_totals[product_name] = {
                    "product_name": product_name,
                    "units_sold": 0,
                    "revenue": 0
                }

            product_totals[product_name]["units_sold"] += int(
                item.get("quantity", 0)
            )

            product_totals[product_name]["revenue"] += float(
                item.get("subtotal", 0)
            )

    top_products = sorted(
        product_totals.values(),
        key=lambda item: item["revenue"],
        reverse=True
    )[:5]

    for product in top_products:
        product["revenue"] = round(product["revenue"], 2)

    return render_template(
        "index.html",
        total_revenue=total_revenue,
        total_orders=total_orders,
        total_products=total_products,
        total_customers=total_customers,
        total_units=total_units,
        inventory_value=inventory_value,
        monthly_sales=monthly_sales,
        top_products=top_products,
        low_stock_products=low_stock_products,
        out_of_stock_products=out_of_stock_products
    )


if __name__ == "__main__":
    app.run(debug=True)