from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime, timezone
from config import db
from routes.permissions import admin_required


customers_bp = Blueprint(
    "customers",
    __name__,
    url_prefix="/customers"
)


@customers_bp.route("/")
@login_required
def customer_list():

    search = request.args.get("search", "").strip()

    query = {}

    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}}
        ]

    customers = list(
        db.customers.find(query).sort("created_at", -1)
    )

    total_customers = db.customers.count_documents({})
    total_orders = db.sales.count_documents({})

    return render_template(
        "customers.html",
        customers=customers,
        search=search,
        total_customers=total_customers,
        total_orders=total_orders,
        is_admin=current_user.role == "admin"
    )


@customers_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_customer():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not email:
            flash("Name and email are required.", "error")
            return render_template("add_customer.html")

        existing_customer = db.customers.find_one(
            {"email": email}
        )

        if existing_customer:
            flash("A customer with this email already exists.", "error")
            return render_template("add_customer.html")

        customer = {
            "name": name,
            "email": email,
            "phone": phone,
            "address": address,
            "created_by": current_user.id,
            "created_at": datetime.now(timezone.utc)
        }

        db.customers.insert_one(customer)

        flash("Customer added successfully!", "success")
        return redirect(url_for("customers.customer_list"))

    return render_template("add_customer.html")


@customers_bp.route("/edit/<customer_id>", methods=["GET", "POST"])
@login_required
def edit_customer(customer_id):

    if not ObjectId.is_valid(customer_id):
        flash("Invalid customer ID.", "error")
        return redirect(url_for("customers.customer_list"))

    customer = db.customers.find_one(
        {"_id": ObjectId(customer_id)}
    )

    if not customer:
        flash("Customer not found.", "error")
        return redirect(url_for("customers.customer_list"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not email:
            flash("Name and email are required.", "error")

        else:
            duplicate = db.customers.find_one({
                "email": email,
                "_id": {"$ne": ObjectId(customer_id)}
            })

            if duplicate:
                flash("This email belongs to another customer.", "error")

            else:
                db.customers.update_one(
                    {"_id": ObjectId(customer_id)},
                    {
                        "$set": {
                            "name": name,
                            "email": email,
                            "phone": phone,
                            "address": address,
                            "updated_at": datetime.now(timezone.utc)
                        }
                    }
                )

                flash("Customer updated successfully!", "success")
                return redirect(url_for("customers.customer_list"))

    return render_template(
        "edit_customer.html",
        customer=customer
    )


@customers_bp.route("/delete/<customer_id>", methods=["POST"])
@login_required
@admin_required
def delete_customer(customer_id):

    if not ObjectId.is_valid(customer_id):
        flash("Invalid customer ID.", "error")
        return redirect(url_for("customers.customer_list"))

    customer = db.customers.find_one(
        {"_id": ObjectId(customer_id)}
    )

    if not customer:
        flash("Customer not found.", "error")
        return redirect(url_for("customers.customer_list"))

    previous_orders = db.sales.count_documents({
        "customer_email": customer["email"]
    })

    if previous_orders > 0:
        flash(
            "This customer has purchase history and cannot be deleted.",
            "error"
        )
    else:
        db.customers.delete_one(
            {"_id": ObjectId(customer_id)}
        )
        flash("Customer deleted successfully!", "success")

    return redirect(url_for("customers.customer_list"))


@customers_bp.route("/<customer_id>/history")
@login_required
def customer_history(customer_id):

    if not ObjectId.is_valid(customer_id):
        flash("Invalid customer ID.", "error")
        return redirect(url_for("customers.customer_list"))

    customer = db.customers.find_one(
        {"_id": ObjectId(customer_id)}
    )

    if not customer:
        flash("Customer not found.", "error")
        return redirect(url_for("customers.customer_list"))

    orders = list(
        db.sales.find({
            "customer_email": customer["email"]
        }).sort("created_at", -1)
    )

    total_orders = len(orders)

    total_spent = sum(
        order.get("total_amount", 0)
        for order in orders
    )

    return render_template(
        "customer_history.html",
        customer=customer,
        orders=orders,
        total_orders=total_orders,
        total_spent=round(total_spent, 2)
    )