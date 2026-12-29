from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime, timezone
from pymongo import ReturnDocument
from config import db

inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory"
)


@inventory_bp.route("/")
@login_required
def inventory_dashboard():

    products = list(
        db.products.find().sort("name", 1)
    )

    total_products = len(products)

    total_units = sum(
        product.get("stock", 0) for product in products
    )

    inventory_value = sum(
        product.get("stock", 0) * product.get("price", 0)
        for product in products
    )

    low_stock_products = [
        product for product in products
        if 0 < product.get("stock", 0) <= 5
    ]

    out_of_stock_products = [
        product for product in products
        if product.get("stock", 0) == 0
    ]

    return render_template(
        "inventory.html",
        products=products,
        total_products=total_products,
        total_units=total_units,
        inventory_value=round(inventory_value, 2),
        low_stock_products=low_stock_products,
        out_of_stock_products=out_of_stock_products
    )


@inventory_bp.route("/adjust/<product_id>", methods=["POST"])
@login_required
def adjust_stock(product_id):

    if not ObjectId.is_valid(product_id):
        flash("Invalid product ID.", "error")
        return redirect(url_for("inventory.inventory_dashboard"))

    action = request.form.get("action", "").strip()
    quantity = request.form.get("quantity", type=int)
    note = request.form.get("note", "").strip()

    if action not in ["add", "remove"]:
        flash("Invalid stock adjustment action.", "error")
        return redirect(url_for("inventory.inventory_dashboard"))

    if quantity is None or quantity <= 0:
        flash("Quantity must be greater than zero.", "error")
        return redirect(url_for("inventory.inventory_dashboard"))

    product_object_id = ObjectId(product_id)

    if action == "add":
        updated_product = db.products.find_one_and_update(
            {"_id": product_object_id},
            {"$inc": {"stock": quantity}},
            return_document=ReturnDocument.AFTER
        )

    else:
        updated_product = db.products.find_one_and_update(
            {
                "_id": product_object_id,
                "stock": {"$gte": quantity}
            },
            {"$inc": {"stock": -quantity}},
            return_document=ReturnDocument.AFTER
        )

    if not updated_product:
        flash(
            "Product not found or insufficient stock.",
            "error"
        )
        return redirect(url_for("inventory.inventory_dashboard"))

    movement = {
        "product_id": product_object_id,
        "product_name": updated_product["name"],
        "action": action,
        "quantity": quantity,
        "previous_stock": (
            updated_product["stock"] - quantity
            if action == "add"
            else updated_product["stock"] + quantity
        ),
        "new_stock": updated_product["stock"],
        "note": note,
        "updated_by": current_user.id,
        "created_at": datetime.now(timezone.utc)
    }

    db.stock_movements.insert_one(movement)

    flash("Inventory stock updated successfully!", "success")

    return redirect(url_for("inventory.inventory_dashboard"))


@inventory_bp.route("/history")
@login_required
def stock_history():

    movements = list(
        db.stock_movements.find().sort("created_at", -1).limit(200)
    )

    total_movements = db.stock_movements.count_documents({})

    return render_template(
        "stock_history.html",
        movements=movements,
        total_movements=total_movements
    )