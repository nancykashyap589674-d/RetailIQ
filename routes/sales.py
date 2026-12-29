from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime, timezone
from pymongo import ReturnDocument
from uuid import uuid4
from config import db

sales_bp = Blueprint("sales", __name__, url_prefix="/sales")


@sales_bp.route("/")
@login_required
def sales_list():
    sales = list(
        db.sales.find().sort("created_at", -1)
    )

    total_orders = db.sales.count_documents({})
    total_revenue = sum(order.get("total_amount", 0) for order in sales)

    return render_template(
        "sales.html",
        sales=sales,
        total_orders=total_orders,
        total_revenue=total_revenue
    )


@sales_bp.route("/create", methods=["GET", "POST"])
@login_required
def create_order():

    products = list(
        db.products.find(
            {"stock": {"$gt": 0}}
        ).sort("name", 1)
    )

    if request.method == "POST":

        customer_name = request.form.get(
            "customer_name", ""
        ).strip()

        customer_email = request.form.get(
            "customer_email", ""
        ).strip().lower()

        product_ids = request.form.getlist("product_id")
        quantities = request.form.getlist("quantity")

        if not customer_name or not product_ids or not quantities:
            flash("Please fill in all required fields.", "error")
            return render_template(
                "create_order.html",
                products=products
            )

        if len(product_ids) != len(quantities):
            flash("Invalid order details.", "error")
            return render_template(
                "create_order.html",
                products=products
            )

        # Combine repeated products into one quantity.
        order_items = {}

        try:
            for product_id, quantity_text in zip(product_ids, quantities):

                if not ObjectId.is_valid(product_id):
                    raise ValueError("Invalid product selected.")

                quantity = int(quantity_text)

                if quantity <= 0:
                    raise ValueError("Quantity must be at least 1.")

                order_items[product_id] = (
                    order_items.get(product_id, 0) + quantity
                )

        except ValueError as error:
            flash(str(error), "error")
            return render_template(
                "create_order.html",
                products=products
            )

        purchased_items = []
        total_amount = 0
        stock_updates = []

        try:
            for product_id, quantity in order_items.items():

                product_object_id = ObjectId(product_id)

                # Reduce stock only if enough stock is available.
                updated_product = db.products.find_one_and_update(
                    {
                        "_id": product_object_id,
                        "stock": {"$gte": quantity}
                    },
                    {
                        "$inc": {"stock": -quantity}
                    },
                    return_document=ReturnDocument.BEFORE
                )

                if not updated_product:
                    raise ValueError(
                        "Insufficient stock for one or more products."
                    )

                stock_updates.append(
                    (product_object_id, quantity)
                )

                item_total = updated_product["price"] * quantity
                total_amount += item_total

                purchased_items.append({
                    "product_id": product_object_id,
                    "product_name": updated_product["name"],
                    "price": updated_product["price"],
                    "quantity": quantity,
                    "subtotal": item_total
                })

            order = {
                "order_number": "ORD-" + uuid4().hex[:10].upper(),
                "customer_name": customer_name,
                "customer_email": customer_email,
                "items": purchased_items,
                "total_amount": round(total_amount, 2),
                "created_by": current_user.id,
                "created_at": datetime.now(timezone.utc),
                "status": "Completed"
            }

            db.sales.insert_one(order)

            flash("Order created successfully!", "success")
            return redirect(url_for("sales.sales_list"))

        except Exception as error:

            # Restore stock if order creation fails.
            for product_object_id, quantity in reversed(stock_updates):
                db.products.update_one(
                    {"_id": product_object_id},
                    {"$inc": {"stock": quantity}}
                )

            if isinstance(error, ValueError):
                flash(str(error), "error")
            else:
                flash(
                    "Order could not be created. Please try again.",
                    "error"
                )

            return render_template(
                "create_order.html",
                products=products
            )

    return render_template(
        "create_order.html",
        products=products
    )