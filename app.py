from flask import Flask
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
    return "DineFlow Backend is Running!"


if __name__ == "__main__":
    app.run(debug=True)

