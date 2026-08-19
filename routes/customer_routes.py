from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    current_app
)

from models import (
    Order,
    OrderItem,
    Category,
    Product,
    User,
    Seller,
    db
)

from datetime import datetime, timedelta
import random
import smtplib

from email.message import EmailMessage

from sqlalchemy.orm import aliased


customer = Blueprint("customer", __name__)


def get_all_descendant_ids(category_obj):

    ids = [category_obj.id]

    for sub in category_obj.subcategories:
        ids.extend(
            get_all_descendant_ids(sub)
        )

    return ids


def send_order_email(
    recipient,
    subject,
    body
):

    try:

        sender_email = current_app.config.get(
            "MAIL_USERNAME"
        )

        sender_password = current_app.config.get(
            "MAIL_PASSWORD"
        )

        smtp_server = current_app.config.get(
            "MAIL_SERVER",
            "smtp.gmail.com"
        )

        smtp_port = current_app.config.get(
            "MAIL_PORT",
            587
        )

        if not sender_email or not sender_password:
            return False

        message = EmailMessage()

        message["Subject"] = subject
        message["From"] = sender_email
        message["To"] = recipient

        message.set_content(body)

        with smtplib.SMTP(
            smtp_server,
            smtp_port
        ) as server:

            server.starttls()

            server.login(
                sender_email,
                sender_password
            )

            server.send_message(
                message
            )

        return True

    except Exception as e:

        print(
            "Order email error:",
            e
        )

        return False

@customer.route("/customer/profile")
def profile():

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    current_user = User.query.get_or_404(
        session["user_id"]
    )

    return render_template(
        "customer_profile.html",
        user=current_user
    )


@customer.route(
    "/customer/profile/edit",
    methods=["GET", "POST"]
)
def edit_profile():

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    current_user = User.query.get_or_404(
        session["user_id"]
    )

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        dob = request.form.get(
            "dob",
            ""
        ).strip()

        contact = request.form.get(
            "contact",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        if not name or not dob or not contact or not email:

            return render_template(
                "customer_edit_profile.html",
                user=current_user,
                error="All fields are required."
            )

        try:

            dob_date = datetime.strptime(
                dob,
                "%Y-%m-%d"
            ).date()

        except ValueError:

            return render_template(
                "customer_edit_profile.html",
                user=current_user,
                error="Invalid date of birth."
            )

        existing_user = User.query.filter(
            User.email == email,
            User.id != current_user.id
        ).first()

        if existing_user:

            return render_template(
                "customer_edit_profile.html",
                user=current_user,
                error="This email is already in use by another account."
            )

        current_user.name = name
        current_user.dob = dob_date
        current_user.contact = contact
        current_user.email = email

        db.session.commit()

        session["user_name"] = current_user.name

        flash(
            "Profile updated successfully.",
            "success"
        )

        return redirect(
            url_for("customer.profile")
        )

    return render_template(
        "customer_edit_profile.html",
        user=current_user
    )


@customer.route(
    "/customer/profile/change-password",
    methods=["GET", "POST"]
)
def change_password():

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    current_user = User.query.get_or_404(
        session["user_id"]
    )

    if request.method == "POST":

        current_password = request.form.get(
            "current_password",
            ""
        )

        new_password = request.form.get(
            "new_password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if not current_password or not new_password or not confirm_password:

            return render_template(
                "customer_change_password.html",
                error="All fields are required."
            )

        if current_user.password != current_password:

            return render_template(
                "customer_change_password.html",
                error="Current password is incorrect."
            )

        if new_password != confirm_password:

            return render_template(
                "customer_change_password.html",
                error="New password and confirm password do not match."
            )

        if len(new_password) < 6:

            return render_template(
                "customer_change_password.html",
                error="New password must be at least 6 characters long."
            )

        current_user.password = new_password

        db.session.commit()

        flash(
            "Password changed successfully.",
            "success"
        )

        return redirect(
            url_for("customer.profile")
        )

    return render_template(
        "customer_change_password.html"
    )

@customer.route("/customer/dashboard")
def customer_dashboard():

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    category_id = request.args.get(
        "category_id",
        type=int
    )

    page = request.args.get(
        "page",
        1,
        type=int
    )

    selected_category = None

    products_query = Product.query

    if category_id:

        selected_category = Category.query.get_or_404(
            category_id
        )

        category_ids = get_all_descendant_ids(
            selected_category
        )

        products_query = products_query.filter(
            Product.category_id.in_(category_ids)
        )

    pagination = products_query.order_by(
        Product.id.desc()
    ).paginate(
        page=page,
        per_page=8,
        error_out=False
    )

    products = pagination.items

    ParentCategory = aliased(Category)

    main_categories = (
        Category.query
        .join(
            ParentCategory,
            Category.parent_id == ParentCategory.id
        )
        .filter(
            ParentCategory.parent_id.is_(None)
        )
        .order_by(Category.name)
        .all()
    )

    return render_template(
        "customer_dashboard.html",
        products=products,
        pagination=pagination,
        user_name=session.get("user_name"),
        categories=main_categories,
        selected_category=selected_category
    )


@customer.route(
    "/add-to-cart/<int:product_id>",
    methods=["POST"]
)
def add_to_cart(product_id):

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    selected_product = Product.query.get_or_404(
        product_id
    )

    cart = session.get(
        "cart",
        []
    )

    product_found = False

    for item in cart:

        if item["product_id"] == selected_product.id:

            item["quantity"] += 1

            product_found = True

            break

    if not product_found:

        cart.append({
            "product_id": selected_product.id,
            "name": selected_product.name,
            "price": selected_product.price,
            "image": selected_product.image,
            "quantity": 1
        })

    session["cart"] = cart
    session.modified = True

    return redirect(
        url_for(
            "customer.customer_dashboard"
        )
    )


@customer.route("/cart")
def cart():

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    cart_items = session.get(
        "cart",
        []
    )

    total = 0

    for item in cart_items:

        total += (
            item["price"] *
            item["quantity"]
        )

    return render_template(
        "cart.html",
        cart_items=cart_items,
        total=total
    )


@customer.route(
    "/cart/increase/<int:product_id>",
    methods=["POST"]
)
def increase_quantity(product_id):

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    cart = session.get(
        "cart",
        []
    )

    for item in cart:

        if item["product_id"] == product_id:

            item["quantity"] += 1

            break

    session["cart"] = cart
    session.modified = True

    return redirect(
        url_for("customer.cart")
    )


@customer.route(
    "/cart/decrease/<int:product_id>",
    methods=["POST"]
)
def decrease_quantity(product_id):

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    cart = session.get(
        "cart",
        []
    )

    for item in cart:

        if item["product_id"] == product_id:

            if item["quantity"] > 1:

                item["quantity"] -= 1

            else:

                cart.remove(item)

            break

    session["cart"] = cart
    session.modified = True

    return redirect(
        url_for("customer.cart")
    )


@customer.route(
    "/cart/remove/<int:product_id>",
    methods=["POST"]
)
def remove_from_cart(product_id):

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    cart = session.get(
        "cart",
        []
    )

    for item in cart:

        if item["product_id"] == product_id:

            cart.remove(item)

            break

    session["cart"] = cart
    session.modified = True

    return redirect(
        url_for("customer.cart")
    )


@customer.route(
    "/checkout",
    methods=["GET", "POST"]
)
def checkout():

    if "user_id" not in session:
        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":
        return "Access denied."

    cart_items = session.get(
        "cart",
        []
    )

    if not cart_items:
        return "Your cart is empty."

    total = 0

    for item in cart_items:

        total += (
            item["price"] *
            item["quantity"]
        )

    if request.method == "POST":

        phone = request.form.get(
            "phone"
        )

        address = request.form.get(
            "address"
        )

        city = request.form.get(
            "city"
        )

        payment_method = request.form.get(
            "payment_method"
        )

        order = Order(

            order_number=
            "ORD" +
            str(
                random.randint(
                    100000,
                    999999
                )
            ),

            customer_id=session["user_id"],

            phone=phone,

            address=address,

            city=city,

            payment_method=payment_method,

            total_amount=total,

            delivery_date=(
                datetime.now().date()
                +
                timedelta(days=5)
            ),

            status="Pending"
        )

        db.session.add(order)

        db.session.commit()

        for item in cart_items:

            order_item = OrderItem(

                order_id=order.id,

                product_id=item["product_id"],

                quantity=item["quantity"],

                price=item["price"]
            )

            db.session.add(order_item)

        db.session.commit()

        customer_user = User.query.get(
            session["user_id"]
        )

        seller_products = {}

        super_admin_products = []

        for item in cart_items:

            product = Product.query.get(
                item["product_id"]
            )

            if not product:
                continue

            if product.seller_id:

                if product.seller_id not in seller_products:

                    seller_products[
                        product.seller_id
                    ] = []

                seller_products[
                    product.seller_id
                ].append({
                    "name": product.name,
                    "quantity": item["quantity"],
                    "price": item["price"]
                })

            else:

                super_admin_products.append({
                    "name": product.name,
                    "quantity": item["quantity"],
                    "price": item["price"]
                })

        for seller_id, products in seller_products.items():

            seller_account = Seller.query.get(
                seller_id
            )

            if not seller_account:
                continue

            seller_user = User.query.get(
                seller_account.user_id
            )

            if not seller_user:
                continue

            if not seller_user.email:
                continue

            product_text = ""
            seller_total = 0

            for product in products:

                item_total = (
                    product["price"] *
                    product["quantity"]
                )

                seller_total += item_total

                product_text += (
                    f"Product: {product['name']}\n"
                    f"Quantity: {product['quantity']}\n"
                    f"Price: Rs. {product['price']:.2f}\n"
                    f"Subtotal: Rs. {item_total:.2f}\n"
                    f"------------------------\n"
                )

            email_body = f"""
New Order Received

Order Number: {order.order_number}

Customer Information
------------------------
Name: {customer_user.name if customer_user else "Customer"}
Email: {customer_user.email if customer_user else "N/A"}
Phone: {phone}
Address: {address}
City: {city}

Your Products
------------------------
{product_text}

Your Products Total: Rs. {seller_total:.2f}

Payment Method: {payment_method}

Order Status: Pending

Please login to your seller dashboard to view the order details.

This is an automated notification from your e-commerce website.
"""

            send_order_email(
                seller_user.email,
                f"New Order Received - {order.order_number}",
                email_body
            )

        if super_admin_products:

            product_text = ""
            admin_total = 0

            for product in super_admin_products:

                item_total = (
                    product["price"] *
                    product["quantity"]
                )

                admin_total += item_total

                product_text += (
                    f"Product: {product['name']}\n"
                    f"Quantity: {product['quantity']}\n"
                    f"Price: Rs. {product['price']:.2f}\n"
                    f"Subtotal: Rs. {item_total:.2f}\n"
                    f"------------------------\n"
                )

            email_body = f"""
New Order Received

Order Number: {order.order_number}

Customer Information
------------------------
Name: {customer_user.name if customer_user else "Customer"}
Email: {customer_user.email if customer_user else "N/A"}
Phone: {phone}
Address: {address}
City: {city}

Super Admin Products
------------------------
{product_text}

Super Admin Products Total: Rs. {admin_total:.2f}

Complete Order Total: Rs. {total:.2f}

Payment Method: {payment_method}

Order Status: Pending

Please login to the admin dashboard to view the complete order details.

This is an automated notification from your e-commerce website.
"""

            send_order_email(
                "superadmin@gmail.com",
                f"New Order Received - {order.order_number}",
                email_body
            )

        session.pop(
            "cart",
            None
        )

        return redirect(
            url_for(
                "order.track_order",
                order_id=order.id
            )
        )

    return render_template(
        "checkout.html",
        cart_items=cart_items,
        total=total
    )
@customer.route("/about-us")
def about_us():

    return render_template(
        "about_us.html"
    )


@customer.route("/shipping-delivery")
def shipping_delivery():

    return render_template(
        "shipping_delivery.html"
    )


@customer.route("/return-exchange")
def return_exchange():

    return render_template(
        "return_exchange.html"
    )


@customer.route("/faqs")
def faqs():

    return render_template(
        "faqs.html"
    )