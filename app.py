from flask import Flask, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error

from db_config import get_db_connection
import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)


app.secret_key = os.getenv(
    "SECRET_KEY",
    "change-this-secret-key"
)

def fetch_all(query, params=None):
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute(query, params or ())
    rows = cursor.fetchall()
    cursor.close()
    db.close()
    return rows


def execute_query(query, params=None):
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute(query, params or ())
    db.commit()
    cursor.close()
    db.close()


def is_logged_in():
    return "user_id" in session


def is_customer():
    return session.get("role") == "customer"


def is_photographer():
    return session.get("role") == "photographer"


def redirect_if_not_logged_in(message="Please login to continue."):
    if not is_logged_in():
        flash(message)
        return redirect(url_for("login"))
    return None


@app.route("/")
def home():
    photographers = []
    if is_customer():
        photographers = fetch_all(
            """SELECT photographers.photographer_id, users.name, photographers.location,
                      photographers.price_per_hour, photographers.specialization
               FROM photographers
               JOIN users ON photographers.user_id = users.user_id
               ORDER BY photographers.photographer_id DESC"""
        )

    user_summary = None
    if is_logged_in():
        if is_photographer():
            booking_count = fetch_all(
                """SELECT COUNT(*)
                   FROM bookings
                   JOIN photographers ON bookings.photographer_id = photographers.photographer_id
                   WHERE photographers.user_id = %s""",
                (session["user_id"],),
            )[0][0]
            profile_count = fetch_all(
                "SELECT COUNT(*) FROM photographers WHERE user_id = %s",
                (session["user_id"],),
            )[0][0]
        else:
            booking_count = fetch_all(
                "SELECT COUNT(*) FROM bookings WHERE user_id = %s",
                (session["user_id"],),
            )[0][0]
            profile_count = 0

        user_summary = {
            "name": session.get("user_name"),
            "role": session.get("role"),
            "cart_count": len(session.get("cart", [])),
            "booking_count": booking_count,
            "profile_count": profile_count,
        }

    return render_template(
        "index.html",
        photographers=photographers,
        user_summary=user_summary,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET" and is_logged_in():
        return redirect(url_for("home"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()
        role = request.form.get("role", "").strip()

        if not all([name, email, password, role]):
            flash("Please fill all fields.")
            return render_template("register.html")

        try:
            execute_query(
                "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                (name, email, password, role),
            )
            flash("Registration successful. You can log in now.")
            return redirect(url_for("login"))
        except Error as err:
            flash(f"Registration failed: {err}")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET" and "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        users = fetch_all(
            "SELECT user_id, name, role FROM users WHERE email = %s AND password = %s",
            (email, password),
        )

        if users:
            user_id, name, role = users[0]
            session["user_id"] = user_id
            session["user_name"] = name
            session["role"] = role
            session.setdefault("cart", [])
            flash(f"Welcome {name}. You are logged in as {role}.")
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))


@app.route("/add_photographer", methods=["GET", "POST"])
def add_photographer():
    blocked = redirect_if_not_logged_in("Please login as a photographer to add details.")
    if blocked:
        return blocked

    if not is_photographer():
        flash("Only photographers can add photographer details.")
        return redirect(url_for("home"))

    if request.method == "POST":
        location = request.form.get("location", "").strip()
        price = request.form.get("price", "").strip()
        specialization = request.form.get("specialization", "").strip()

        if not all([location, price, specialization]):
            flash("Please fill all photographer details.")
            return render_template("add_photographer.html")

        try:
            execute_query(
                """INSERT INTO photographers
                   (user_id, location, price_per_hour, specialization)
                   VALUES (%s, %s, %s, %s)""",
                (session["user_id"], location, price, specialization),
            )
            flash("Photographer details added.")
            return redirect(url_for("photographer_dashboard"))
        except Error as err:
            flash(f"Could not add photographer: {err}")

    return render_template("add_photographer.html")


@app.route("/cart")
def cart():
    blocked = redirect_if_not_logged_in("Please login as a customer to view your cart.")
    if blocked:
        return blocked

    if not is_customer():
        flash("Cart is available for customer accounts.")
        return redirect(url_for("photographer_dashboard"))

    cart_ids = session.get("cart", [])
    photographers = get_photographers_by_ids(cart_ids)
    total = sum(row[3] for row in photographers)
    return render_template("cart.html", photographers=photographers, total=total)


@app.route("/add_to_cart/<int:photographer_id>", methods=["POST"])
def add_to_cart(photographer_id):
    blocked = redirect_if_not_logged_in("Please login as a customer before adding a photographer to your cart.")
    if blocked:
        return blocked

    if not is_customer():
        flash("Only customers can add photographers to cart.")
        return redirect(url_for("photographer_dashboard"))

    cart_items = session.get("cart", [])
    if photographer_id not in cart_items:
        cart_items.append(photographer_id)
        session["cart"] = cart_items
        session.modified = True
        flash("Photographer added to cart.")
    else:
        flash("This photographer is already in your cart.")

    return redirect(request.referrer or url_for("home"))


@app.route("/remove_from_cart/<int:photographer_id>", methods=["POST"])
def remove_from_cart(photographer_id):
    blocked = redirect_if_not_logged_in("Please login as a customer to update your cart.")
    if blocked:
        return blocked

    if not is_customer():
        flash("Cart is available for customer accounts.")
        return redirect(url_for("photographer_dashboard"))

    cart_items = session.get("cart", [])
    if photographer_id in cart_items:
        cart_items.remove(photographer_id)
        session["cart"] = cart_items
        session.modified = True
        flash("Photographer removed from cart.")

    return redirect(url_for("cart"))


@app.route("/payment", methods=["GET", "POST"])
def payment():
    blocked = redirect_if_not_logged_in("Please login as a customer to continue payment.")
    if blocked:
        return blocked

    if not is_customer():
        flash("Payment is available for customer accounts.")
        return redirect(url_for("photographer_dashboard"))

    photographers = get_photographers_by_ids(session.get("cart", []))
    total = sum(row[3] for row in photographers)

    if not photographers:
        flash("Your cart is empty.")
        return redirect(url_for("cart"))

    if request.method == "POST":
        for photographer in photographers:
            execute_query(
                "INSERT INTO bookings (user_id, photographer_id) VALUES (%s, %s)",
                (session["user_id"], photographer[0]),
            )

        session["cart"] = []
        session.modified = True
        flash("Fake payment successful. Your booking is confirmed.")
        return redirect(url_for("bookings"))

    return render_template("payment.html", photographers=photographers, total=total)


@app.route("/bookings")
def bookings():
    blocked = redirect_if_not_logged_in("Please login to view bookings.")
    if blocked:
        return blocked

    if is_photographer():
        return redirect(url_for("photographer_dashboard"))

    booked_photographers = fetch_all(
        """SELECT bookings.booking_id, users.name, photographers.location,
                  photographers.price_per_hour, photographers.specialization,
                  bookings.booking_date
           FROM bookings
           JOIN photographers ON bookings.photographer_id = photographers.photographer_id
           JOIN users ON photographers.user_id = users.user_id
           WHERE bookings.user_id = %s
           ORDER BY bookings.booking_id DESC""",
        (session["user_id"],),
    )

    return render_template("bookings.html", bookings=booked_photographers)


@app.route("/photographer_dashboard")
def photographer_dashboard():
    blocked = redirect_if_not_logged_in("Please login as a photographer to view your dashboard.")
    if blocked:
        return blocked

    if not is_photographer():
        flash("Photographer dashboard is available for photographer accounts.")
        return redirect(url_for("home"))

    profiles = fetch_all(
        """SELECT photographer_id, location, price_per_hour, specialization
           FROM photographers
           WHERE user_id = %s
           ORDER BY photographer_id DESC""",
        (session["user_id"],),
    )

    booking_rows = fetch_all(
        """SELECT bookings.booking_id, customer.name, customer.email,
                  photographers.location, photographers.price_per_hour,
                  photographers.specialization, bookings.booking_date
           FROM bookings
           JOIN photographers ON bookings.photographer_id = photographers.photographer_id
           JOIN users AS customer ON bookings.user_id = customer.user_id
           WHERE photographers.user_id = %s
           ORDER BY bookings.booking_id DESC""",
        (session["user_id"],),
    )

    total_revenue = sum(row[4] for row in booking_rows)
    return render_template(
        "photographer_dashboard.html",
        profiles=profiles,
        bookings=booking_rows,
        total_revenue=total_revenue,
    )


@app.route("/search", methods=["GET"])
def search():
    blocked = redirect_if_not_logged_in("Please login as a customer to search photographers.")
    if blocked:
        return blocked

    if not is_customer():
        flash("Search and booking are available for customer accounts.")
        return redirect(url_for("photographer_dashboard"))

    location = request.args.get("location", "").strip()

    if not location:
        return render_template("search.html")

    results = fetch_all(
        """SELECT photographers.photographer_id, users.name, photographers.location,
                  photographers.price_per_hour, photographers.specialization
           FROM photographers
           JOIN users ON photographers.user_id = users.user_id
           WHERE photographers.location LIKE %s""",
        (f"%{location}%",),
    )

    return render_template("results.html", data=results, location=location)


def get_photographers_by_ids(photographer_ids):
    if not photographer_ids:
        return []

    placeholders = ", ".join(["%s"] * len(photographer_ids))
    return fetch_all(
        f"""SELECT photographers.photographer_id, users.name, photographers.location,
                   photographers.price_per_hour, photographers.specialization
            FROM photographers
            JOIN users ON photographers.user_id = users.user_id
            WHERE photographers.photographer_id IN ({placeholders})""",
        tuple(photographer_ids),
    )


if __name__ == "__main__":
    app.run(debug=True)
