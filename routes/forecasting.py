from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required

from services.forecasting_status import get_forecasting_status
from services.sales_forecasting import train_sales_forecasting_models
from services.forecasting_prediction import generate_next_day_forecast


forecasting_bp = Blueprint(
    "forecasting",
    __name__,
    url_prefix="/forecasting"
)


@forecasting_bp.route("/")
@login_required
def forecasting_dashboard():

    # Get current model and dataset status.
    status = get_forecasting_status()

    forecast = None

    # Generate predictions only when a model is available.
    if status.get("model_available"):
        forecast = generate_next_day_forecast()

    return render_template(
        "forecasting.html",
        status=status,
        forecast=forecast
    )


@forecasting_bp.route("/train", methods=["POST"])
@login_required
def train_forecasting_model():

    result = train_sales_forecasting_models()

    if result.get("success"):
        flash(
            "Sales forecasting model trained successfully.",
            "success"
        )
    else:
        flash(
            result.get("message", "Model training could not be completed."),
            "error"
        )

    return redirect(url_for("forecasting.forecasting_dashboard"))