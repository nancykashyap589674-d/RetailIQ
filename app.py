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
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)