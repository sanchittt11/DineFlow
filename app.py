from flask import Flask, render_template, request
from config import Config
from flask_login import LoginManager
from models import db, User
from routes.restaurant import restaurant
from routes.customers import customer

from routes.auth import auth

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
app.register_blueprint(auth, url_prefix="/api/auth")
app.register_blueprint(restaurant, url_prefix="/api/restaurant")
app.register_blueprint(customer, url_prefix="/api/customer")
login_manager = LoginManager()
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

with app.app_context():
    db.create_all()


@app.route("/")
def home():
    return render_template("index.html")
@app.route("/kitchen")
def kitchen_dashboard():
    return render_template("kitchen_dashboard.html")
@app.route("/restaurant")
def restaurant_dashboard():
    return render_template("restaurant_dashboard.html")
@app.route("/orders")
def orders():
    return render_template("orders.html")
@app.route("/register")
def register():
    return render_template("register.html")

@app.route("/menu")
def customer_menu():
    return render_template("customer_menu.html")
@app.route("/cart")
def cart():
    return render_template("cart.html")
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if request.method == "POST":
        return "Order submission received!"

    return render_template("checkout.html")
@app.route("/login")
def login_page():
    return render_template("login.html")
if __name__ == "__main__":
    app.run(debug=True)

