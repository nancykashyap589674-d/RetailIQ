from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime
from config import db
from routes.permissions import admin_required

products_bp = Blueprint("products", __name__, url_prefix="/products")


@products_bp.route("/")
@login_required
def product_list():

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    query = {}

    if search:
        query["name"] = {"$regex": search, "$options": "i"}

    if category:
        query["category"] = category

    products = list(db.products.find(query).sort("created_at", -1))
    categories = db.products.distinct("category")

    total_products = db.products.count_documents({})
    low_stock_count = db.products.count_documents(
        {"stock": {"$gt": 0, "$lte": 5}}
    )
    out_of_stock_count = db.products.count_documents({"stock": 0})

    return render_template(
        "products.html",
        products=products,
        categories=categories,
        search=search,
        selected_category=category,
        total_products=total_products,
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count,
        is_admin=current_user.role == "admin"
    )


@products_bp.route("/add", methods=["GET", "POST"])
@login_required
@admin_required
def add_product():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        price = request.form.get("price", type=float)
        stock = request.form.get("stock", type=int)
        description = request.form.get("description", "").strip()

        if not name or not category or price is None or stock is None:
            flash("Please fill in all required fields.", "error")
            return render_template("add_product.html")

        if price <= 0 or stock < 0:
            flash("Price must be positive and stock cannot be negative.", "error")
            return render_template("add_product.html")

        product = {
            "name": name,
            "category": category,
            "price": price,
            "stock": stock,
            "description": description,
            "created_by": current_user.id,
            "created_at": datetime.utcnow()
        }

        db.products.insert_one(product)

        flash("Product added successfully!", "success")
        return redirect(url_for("products.product_list"))

    return render_template("add_product.html")


@products_bp.route("/edit/<product_id>", methods=["GET", "POST"])
@login_required
@admin_required
def edit_product(product_id):

    if not ObjectId.is_valid(product_id):
        flash("Invalid product ID.", "error")
        return redirect(url_for("products.product_list"))

    product = db.products.find_one({"_id": ObjectId(product_id)})

    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("products.product_list"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        price = request.form.get("price", type=float)
        stock = request.form.get("stock", type=int)
        description = request.form.get("description", "").strip()

        if not name or not category or price is None or stock is None:
            flash("Please fill in all required fields.", "error")

        elif price <= 0 or stock < 0:
            flash("Price must be positive and stock cannot be negative.", "error")

        else:

            db.products.update_one(
                {"_id": ObjectId(product_id)},
                {
                    "$set": {
                        "name": name,
                        "category": category,
                        "price": price,
                        "stock": stock,
                        "description": description,
                        "updated_at": datetime.utcnow()
                    }
                }
            )

            flash("Product updated successfully!", "success")
            return redirect(url_for("products.product_list"))

    return render_template("edit_product.html", product=product)


@products_bp.route("/delete/<product_id>", methods=["POST"])
@login_required
@admin_required
def delete_product(product_id):

    if not ObjectId.is_valid(product_id):
        flash("Invalid product ID.", "error")
        return redirect(url_for("products.product_list"))

    result = db.products.delete_one({"_id": ObjectId(product_id)})

    if result.deleted_count:
        flash("Product deleted successfully!", "success")
    else:
        flash("Product not found.", "error")

    return redirect(url_for("products.product_list"))