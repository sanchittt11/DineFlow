from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Restaurant, Category, MenuItem, RestaurantTable, Order, OrderItem
import qrcode
import uuid
import os

restaurant = Blueprint("restaurant", __name__)


@restaurant.route("/create", methods=["POST"])
@login_required
def create_restaurant():
    if current_user.role != "owner":
        return jsonify({"message": "Only owners can create restaurants"}), 403

    data = request.get_json()

    name = data.get("name")
    address = data.get("address")
    phone = data.get("phone")

    if not name:
        return jsonify({"message": "Restaurant name is required"}), 400

    new_restaurant = Restaurant(
        owner_id=current_user.id,
        name=name,
        address=address,
        phone=phone
    )

    db.session.add(new_restaurant)
    db.session.commit()

    return jsonify({
        "message": "Restaurant created successfully",
        "restaurant_id": new_restaurant.id
    }), 201

@restaurant.route("/my-restaurant", methods=["GET"])
@login_required
def my_restaurant():
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    restaurants = Restaurant.query.filter_by(
        owner_id=current_user.id
    ).all()

    result = []

    for r in restaurants:
        result.append({
            "id": r.id,
            "name": r.name,
            "address": r.address,
            "phone": r.phone
        })

    return jsonify(result), 200

@restaurant.route("/add-category", methods=["POST"])
@login_required
def add_category():
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json()

    name = data.get("name")
    restaurant_id = data.get("restaurant_id")

    if not name or not restaurant_id:
        return jsonify({"message": "Category name and restaurant ID required"}), 400

    restaurant_data = Restaurant.query.filter_by(
        id=restaurant_id,
        owner_id=current_user.id
    ).first()

    if not restaurant_data:
        return jsonify({"message": "Restaurant not found"}), 404

    new_category = Category(
        restaurant_id=restaurant_id,
        name=name
    )

    db.session.add(new_category)
    db.session.commit()

    return jsonify({
        "message": "Category added successfully",
        "category_id": new_category.id
    }), 201

@restaurant.route("/categories/<int:restaurant_id>", methods=["GET"])
@login_required
def get_categories(restaurant_id):
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    restaurant_data = Restaurant.query.filter_by(
        id=restaurant_id,
        owner_id=current_user.id
    ).first()

    if not restaurant_data:
        return jsonify({"message": "Restaurant not found"}), 404

    categories = Category.query.filter_by(
        restaurant_id=restaurant_id
    ).all()

    result = []

    for category in categories:
        result.append({
            "id": category.id,
            "name": category.name
        })

    return jsonify(result), 200

@restaurant.route("/add-menu-item", methods=["POST"])
@login_required
def add_menu_item():
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json()

    name = data.get("name")
    description = data.get("description")
    price = data.get("price")
    category_id = data.get("category_id")
    restaurant_id = data.get("restaurant_id")

    if not all([name, price, category_id, restaurant_id]):
        return jsonify({"message": "Required fields are missing"}), 400

    try:
        price = float(price)
        category_id = int(category_id)
        restaurant_id = int(restaurant_id)
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid price or ID"}), 400

    if price <= 0:
        return jsonify({"message": "Price must be greater than zero"}), 400

    restaurant_data = Restaurant.query.filter_by(
        id=restaurant_id,
        owner_id=current_user.id
    ).first()

    if not restaurant_data:
        return jsonify({"message": "Restaurant not found"}), 404

    category = Category.query.filter_by(
        id=category_id,
        restaurant_id=restaurant_id
    ).first()

    if not category:
        return jsonify({"message": "Category not found"}), 404

    new_item = MenuItem(
        restaurant_id=restaurant_id,
        category_id=category_id,
        name=name,
        description=description,
        price=price
    )

    db.session.add(new_item)
    db.session.commit()

    return jsonify({
        "message": "Menu item added successfully",
        "menu_item_id": new_item.id
    }), 201

@restaurant.route("/menu-items/<int:restaurant_id>", methods=["GET"])
@login_required
def get_menu_items(restaurant_id):
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    restaurant_data = Restaurant.query.filter_by(
        id=restaurant_id,
        owner_id=current_user.id
    ).first()

    if not restaurant_data:
        return jsonify({"message": "Restaurant not found"}), 404

    items = MenuItem.query.filter_by(
        restaurant_id=restaurant_id
    ).all()

    result = []

    for item in items:
        result.append({
            "id": item.id,
            "name": item.name,
            "description": item.description,
            "price": item.price,
            "category_id": item.category_id,
            "is_available": item.is_available
        })

    return jsonify(result), 200

@restaurant.route("/update-menu-item/<int:item_id>", methods=["PUT"])
@login_required
def update_menu_item(item_id):
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    item = MenuItem.query.join(Restaurant).filter(
        MenuItem.id == item_id,
        Restaurant.owner_id == current_user.id
    ).first()

    if not item:
        return jsonify({"message": "Menu item not found"}), 404

    data = request.get_json()

    if "name" in data:
        if not data["name"].strip():
            return jsonify({"message": "Name cannot be empty"}), 400
        item.name = data["name"].strip()

    if "description" in data:
        item.description = data["description"]

    if "price" in data:
        try:
            price = float(data["price"])
            if price <= 0:
                return jsonify({"message": "Price must be greater than zero"}), 400
            item.price = price
        except (ValueError, TypeError):
            return jsonify({"message": "Invalid price"}), 400

    db.session.commit()

    return jsonify({"message": "Menu item updated successfully"}), 200


@restaurant.route("/delete-menu-item/<int:item_id>", methods=["DELETE"])
@login_required
def delete_menu_item(item_id):
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    item = MenuItem.query.join(Restaurant).filter(
        MenuItem.id == item_id,
        Restaurant.owner_id == current_user.id
    ).first()

    if not item:
        return jsonify({"message": "Menu item not found"}), 404

    db.session.delete(item)
    db.session.commit()

    return jsonify({
        "message": "Menu item deleted successfully"
    }), 200

@restaurant.route("/add-table", methods=["POST"])
@login_required
def add_table():
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    data = request.get_json()

    restaurant_id = data.get("restaurant_id")
    table_number = data.get("table_number")

    if not restaurant_id or not table_number:
        return jsonify({"message": "Restaurant ID and table number required"}), 400

    try:
        restaurant_id = int(restaurant_id)
        table_number = int(table_number)
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid ID or table number"}), 400

    if table_number <= 0:
        return jsonify({"message": "Table number must be positive"}), 400

    restaurant_data = Restaurant.query.filter_by(
        id=restaurant_id,
        owner_id=current_user.id
    ).first()

    if not restaurant_data:
        return jsonify({"message": "Restaurant not found"}), 404

    existing_table = RestaurantTable.query.filter_by(
        restaurant_id=restaurant_id,
        table_number=table_number
    ).first()

    if existing_table:
        return jsonify({"message": "Table already exists"}), 409

    qr_token = str(uuid.uuid4())

    new_table = RestaurantTable(
        restaurant_id=restaurant_id,
        table_number=table_number,
        qr_token=qr_token
    )

    db.session.add(new_table)
    db.session.commit()

    return jsonify({
        "message": "Table added successfully",
        "table_id": new_table.id,
        "table_number": new_table.table_number,
        "qr_token": new_table.qr_token
    }), 201


@restaurant.route("/tables/<int:restaurant_id>", methods=["GET"])
@login_required
def get_tables(restaurant_id):
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    restaurant_data = Restaurant.query.filter_by(
        id=restaurant_id,
        owner_id=current_user.id
    ).first()

    if not restaurant_data:
        return jsonify({"message": "Restaurant not found"}), 404

    tables = RestaurantTable.query.filter_by(
        restaurant_id=restaurant_id
    ).all()

    result = []

    for table in tables:
        result.append({
            "id": table.id,
            "table_number": table.table_number,
            "qr_token": table.qr_token,
            "is_active": table.is_active
        })

    return jsonify(result), 200

@restaurant.route("/generate-qr/<int:table_id>", methods=["POST"])
@login_required
def generate_qr(table_id):
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    table = RestaurantTable.query.join(Restaurant).filter(
        RestaurantTable.id == table_id,
        Restaurant.owner_id == current_user.id
    ).first()

    if not table:
        return jsonify({"message": "Table not found"}), 404

    qr_folder = os.path.join("static", "qr_codes")
    os.makedirs(qr_folder, exist_ok=True)

    qr_data = f"http://127.0.0.1:5000/customer/scan/{table.qr_token}"

    qr = qrcode.make(qr_data)

    filename = f"table_{table.id}.png"
    filepath = os.path.join(qr_folder, filename)

    qr.save(filepath)

    return jsonify({
        "message": "QR code generated successfully",
        "qr_code": f"/static/qr_codes/{filename}"
    }), 200
@restaurant.route("/kitchen-orders", methods=["GET"])
@login_required
def kitchen_orders():
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    restaurants = Restaurant.query.filter_by(
        owner_id=current_user.id
    ).all()

    restaurant_ids = [r.id for r in restaurants]

    orders = Order.query.filter(
        Order.restaurant_id.in_(restaurant_ids),
        Order.status.in_(["Placed", "Preparing", "Ready"])
    ).order_by(Order.created_at.desc()).all()

    result = []

    for order in orders:
        items = OrderItem.query.filter_by(
            order_id=order.id
        ).all()

        order_items = []

        for item in items:
            order_items.append({
                "name": item.item_name_snapshot,
                "quantity": item.quantity,
                "price": item.unit_price,
                "instructions": item.instructions
            })

        result.append({
            "order_id": order.id,
            "status": order.status,
            "total_amount": order.total_amount,
            "created_at": str(order.created_at),
            "items": order_items
        })

    return jsonify(result), 200


@restaurant.route("/update-order-status/<int:order_id>", methods=["PUT"])
@login_required
def update_order_status(order_id):
    if current_user.role != "owner":
        return jsonify({"message": "Access denied"}), 403

    order = Order.query.join(Restaurant).filter(
        Order.id == order_id,
        Restaurant.owner_id == current_user.id
    ).first()

    if not order:
        return jsonify({"message": "Order not found"}), 404

    data = request.get_json()
    new_status = data.get("status")

    allowed_statuses = ["Preparing", "Ready"]

    if new_status not in allowed_statuses:
        return jsonify({"message": "Invalid order status"}), 400

    order.status = new_status
    db.session.commit()

    return jsonify({
        "message": "Order status updated successfully",
        "order_id": order.id,
        "status": order.status
    }), 200