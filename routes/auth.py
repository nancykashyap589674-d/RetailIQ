from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
from config import db
from extensions import limiter


# Create authentication blueprint
auth_bp = Blueprint("auth", __name__)


# User model
class User(UserMixin):

    def __init__(self, user_data):
        self.id = str(user_data["_id"])
        self.name = user_data["name"]
        self.email = user_data["email"]
        self.role = user_data.get("role", "staff")


# Load user from MongoDB
def load_user(user_id):

    try:
        user_data = db.users.find_one({
            "_id": ObjectId(user_id)
        })

        if user_data:
            return User(user_data)

    except Exception:
        return None

    return None


# Registration route
@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("3 per hour", methods=["POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "error")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return render_template("register.html")

        existing_user = db.users.find_one({"email": email})

        if existing_user:
            flash("This email is already registered.", "error")
            return render_template("register.html")

        user_data = {
            "name": name,
            "email": email,
            "password": generate_password_hash(password),
            "role": "staff"
        }

        db.users.insert_one(user_data)

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


# Login route
@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user_data = db.users.find_one({"email": email})

        if user_data and check_password_hash(
            user_data["password"], password
        ):

            user = User(user_data)
            login_user(user)

            return redirect(url_for("home"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# Logout route
@auth_bp.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))