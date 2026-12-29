from flask import Blueprint, render_template
from flask_login import login_required

from services.customer_segmentation import (
    calculate_rfm,
    perform_customer_segmentation
)


customer_segmentation_bp = Blueprint(
    "customer_segmentation",
    __name__,
    url_prefix="/customer-segmentation"
)


@customer_segmentation_bp.route("/")
@login_required
def customer_segmentation_dashboard():

    rfm_result = calculate_rfm()

    segmentation_result = perform_customer_segmentation()

    return render_template(
        "customer_segmentation.html",
        rfm_result=rfm_result,
        segmentation_result=segmentation_result
    )