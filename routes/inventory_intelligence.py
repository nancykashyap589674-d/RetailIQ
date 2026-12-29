from flask import Blueprint, render_template
from flask_login import login_required

from services.inventory_intelligence import (
    get_inventory_intelligence
)


inventory_intelligence_bp = Blueprint(
    "inventory_intelligence",
    __name__,
    url_prefix="/inventory-intelligence"
)


@inventory_intelligence_bp.route("/")
@login_required
def inventory_intelligence_dashboard():

    result = get_inventory_intelligence()

    return render_template(
        "inventory_intelligence.html",
        result=result
    )