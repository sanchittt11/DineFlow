from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Restaurant, RestaurantTable, Category, MenuItem

customer = Blueprint("customer", __name__)


@customer.route("/search-restaurant", methods=["GET"])
@login_required
def search_restaurant():
    name = request.args.get("name", "").strip()

    if not name:
        return jsonify({"message": "Restaurant name is required"}), 400

    restaurants = Restaurant.query.filter(
        Restaurant.name.ilike(f"%{name}%")
    ).all()

    result = []

    for r in restaurants:
        result.append({
            "id": r.id,
            "name": r.name,
            "address": r.address
        })

    return jsonify(result), 200