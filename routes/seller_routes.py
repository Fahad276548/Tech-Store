from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    current_app,
    flash
)

from flask_mail import Message
import uuid
import os
import secrets

from models import (
    db,
    User,
    Seller,
    Product,
    Category,
    Order,
    OrderItem,
    ProductImage
)

from datetime import datetime
from werkzeug.utils import secure_filename


seller = Blueprint("seller", __name__)


def send_seller_otp(email, otp):
    try:
        mail_username = current_app.config.get("MAIL_USERNAME")

        if not mail_username:
            print("SELLER OTP ERROR: MAIL_USERNAME is not configured")
            return False

        message = Message(
            subject="TechStore Seller Registration OTP",
            sender=mail_username,
            recipients=[email]
        )

        message.body = f"""Hello,

Your TechStore seller registration OTP is:

{otp}

This OTP is valid for 10 minutes.

If you did not request this OTP, please ignore this email.

TechStore
"""

        mail = current_app.extensions.get("mail")

        if not mail:
            print("SELLER OTP ERROR: Flask-Mail extension is not initialized")
            return False

        mail.send(message)

        print("SELLER OTP SENT SUCCESSFULLY")
        print("EMAIL:", email)
        print("OTP:", otp)

        return True

    except Exception as e:
        print("SELLER OTP EMAIL ERROR:", type(e).__name__)
        print("SELLER OTP EMAIL ERROR:", str(e))
        return False


def clear_seller_registration_session():
    session.pop("seller_registration", None)
    session.pop("seller_otp", None)
    session.pop("seller_otp_expiry", None)


def get_current_seller():
    seller_id = session.get("seller_id")

    if not seller_id:
        return None

    seller_data = db.session.get(Seller, seller_id)

    if not seller_data:
        return None

    if not seller_data.user:
        return None

    if seller_data.user.role != "seller":
        return None

    return seller_data


def seller_required():
    seller_data = get_current_seller()

    if not seller_data:
        session.clear()
        return redirect(url_for("seller.seller_login"))

    if seller_data.seller_status != "active":
        return render_template(
            "seller_deactivated.html",
            seller=seller_data
        )

    return None


def save_seller_images(files, product):
    upload_folder = current_app.config.get(
        "UPLOAD_FOLDER",
        os.path.join(
            current_app.static_folder,
            "images"
        )
    )

    os.makedirs(upload_folder, exist_ok=True)

    for file in files:
        if not file or not file.filename:
            continue

        filename = secure_filename(file.filename)

        if not filename:
            continue

        unique_name = f"{uuid.uuid4().hex}_{filename}"

        file_path = os.path.join(
            upload_folder,
            unique_name
        )

        file.save(file_path)

        product_image = ProductImage(
            image=unique_name,
            product_id=product.id
        )

        db.session.add(product_image)

        if not product.image:
            product.image = unique_name


@seller.route(
    "/seller/register",
    methods=["GET", "POST"]
)
def seller_register():

    if request.method == "POST":

        action = request.form.get(
            "action",
            "send_otp"
        )

        if action == "send_otp":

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

            password = request.form.get(
                "password",
                ""
            ).strip()

            shop_name = request.form.get(
                "shop_name",
                ""
            ).strip()

            shop_description = request.form.get(
                "shop_description",
                ""
            ).strip()

            if not name:
                return render_template(
                    "seller_register.html",
                    error="Full name is required.",
                    show_otp=False
                )

            if not dob:
                return render_template(
                    "seller_register.html",
                    error="Date of birth is required.",
                    show_otp=False
                )

            if not contact:
                return render_template(
                    "seller_register.html",
                    error="Contact number is required.",
                    show_otp=False
                )

            if not email:
                return render_template(
                    "seller_register.html",
                    error="Email address is required.",
                    show_otp=False
                )

            if not password:
                return render_template(
                    "seller_register.html",
                    error="Password is required.",
                    show_otp=False
                )

            if not shop_name:
                return render_template(
                    "seller_register.html",
                    error="Shop name is required.",
                    show_otp=False
                )

            existing_user = User.query.filter_by(
                email=email
            ).first()

            if existing_user:
                return render_template(
                    "seller_register.html",
                    error="This email is already registered.",
                    show_otp=False
                )

            try:
                datetime.strptime(
                    dob,
                    "%Y-%m-%d"
                ).date()
            except ValueError:
                return render_template(
                    "seller_register.html",
                    error="Invalid date of birth.",
                    show_otp=False
                )

            otp = str(
                secrets.randbelow(900000) + 100000
            )

            session["seller_registration"] = {
                "name": name,
                "dob": dob,
                "contact": contact,
                "email": email,
                "password": password,
                "shop_name": shop_name,
                "shop_description": shop_description
            }

            session["seller_otp"] = otp

            session["seller_otp_expiry"] = (
                datetime.utcnow().timestamp() + 600
            )

            email_sent = send_seller_otp(
                email,
                otp
            )

            if not email_sent:
                clear_seller_registration_session()

                return render_template(
                    "seller_register.html",
                    error="OTP could not be sent. Please check your email configuration.",
                    show_otp=False
                )

            return render_template(
                "seller_register.html",
                success="OTP has been sent to your email address.",
                show_otp=True,
                otp_email=email
            )

        elif action == "verify_otp":

            entered_otp = request.form.get(
                "otp",
                ""
            ).strip()

            registration_data = session.get(
                "seller_registration"
            )

            saved_otp = session.get(
                "seller_otp"
            )

            otp_expiry = session.get(
                "seller_otp_expiry"
            )

            if (
                not registration_data
                or not saved_otp
                or not otp_expiry
            ):
                clear_seller_registration_session()

                return render_template(
                    "seller_register.html",
                    error="OTP session expired. Please register again.",
                    show_otp=False
                )

            if datetime.utcnow().timestamp() > float(otp_expiry):

                clear_seller_registration_session()

                return render_template(
                    "seller_register.html",
                    error="OTP has expired. Please register again.",
                    show_otp=False
                )

            if not entered_otp.isdigit() or len(entered_otp) != 6:

                return render_template(
                    "seller_register.html",
                    error="Please enter a valid 6-digit OTP.",
                    show_otp=True,
                    otp_email=registration_data["email"]
                )

            if entered_otp != str(saved_otp):

                return render_template(
                    "seller_register.html",
                    error="Invalid OTP. Please enter the correct OTP.",
                    show_otp=True,
                    otp_email=registration_data["email"]
                )

            email = registration_data["email"]

            existing_user = User.query.filter_by(
                email=email
            ).first()

            if existing_user:

                clear_seller_registration_session()

                return render_template(
                    "seller_register.html",
                    error="This email is already registered.",
                    show_otp=False
                )

            try:

                seller_dob = datetime.strptime(
                    registration_data["dob"],
                    "%Y-%m-%d"
                ).date()

            except ValueError:

                return render_template(
                    "seller_register.html",
                    error="Invalid date of birth.",
                    show_otp=True,
                    otp_email=email
                )

            try:

                new_user = User(
                    name=registration_data["name"],
                    dob=seller_dob,
                    contact=registration_data["contact"],
                    email=email,
                    password=registration_data["password"],
                    role="seller"
                )

                db.session.add(new_user)

                db.session.flush()

                new_seller = Seller(
                    user_id=new_user.id,
                    shop_name=registration_data["shop_name"],
                    shop_description=registration_data["shop_description"],
                    seller_status="active"
                )

                db.session.add(new_seller)

                db.session.commit()

            except Exception as e:

                db.session.rollback()

                print(
                    "SELLER REGISTRATION DATABASE ERROR:",
                    type(e).__name__
                )

                print(
                    "SELLER REGISTRATION DATABASE ERROR:",
                    str(e)
                )

                return render_template(
                    "seller_register.html",
                    error="Unable to create seller account. Please try again.",
                    show_otp=True,
                    otp_email=email
                )

            clear_seller_registration_session()

            flash(
                "Seller account created successfully.",
                "success"
            )

            return redirect(
                url_for(
                    "seller.seller_login"
                )
            )

        elif action == "resend_otp":

            registration_data = session.get(
                "seller_registration"
            )

            if not registration_data:

                return render_template(
                    "seller_register.html",
                    error="Registration session expired. Please register again.",
                    show_otp=False
                )

            new_otp = str(
                secrets.randbelow(900000) + 100000
            )

            session["seller_otp"] = new_otp

            session["seller_otp_expiry"] = (
                datetime.utcnow().timestamp() + 600
            )

            email_sent = send_seller_otp(
                registration_data["email"],
                new_otp
            )

            if not email_sent:

                return render_template(
                    "seller_register.html",
                    error="OTP could not be sent. Please try again.",
                    show_otp=True,
                    otp_email=registration_data["email"]
                )

            return render_template(
                "seller_register.html",
                success="A new OTP has been sent to your email.",
                show_otp=True,
                otp_email=registration_data["email"]
            )

        else:

            return render_template(
                "seller_register.html",
                error="Invalid registration action.",
                show_otp=False
            )

    return render_template(
        "seller_register.html",
        show_otp=False
    )


@seller.route(
    "/seller/login",
    methods=["GET", "POST"]
)
def seller_login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        seller_user = User.query.filter_by(
            email=email,
            role="seller"
        ).first()

        if not seller_user:

            return render_template(
                "seller_login.html",
                error="Invalid seller email or password."
            )

        if seller_user.password != password:

            return render_template(
                "seller_login.html",
                error="Invalid seller email or password."
            )

        seller_account = Seller.query.filter_by(
            user_id=seller_user.id
        ).first()

        if not seller_account:

            return render_template(
                "seller_login.html",
                error="Seller account not found."
            )

        if seller_account.seller_status == "suspended":

            return render_template(
                "seller_login.html",
                error="Your seller account has been suspended."
            )

        if seller_account.seller_status == "removed":

            return render_template(
                "seller_login.html",
                error="Your seller account has been removed."
            )

        if seller_account.seller_status != "active":

            return render_template(
                "seller_login.html",
                error="Your seller account is currently inactive."
            )

        session.clear()

        session["user_id"] = seller_user.id
        session["user_name"] = seller_user.name
        session["role"] = "seller"
        session["seller_id"] = seller_account.id

        return redirect(
            url_for(
                "seller.seller_dashboard"
            )
        )

    return render_template(
        "seller_login.html"
    )


@seller.route(
    "/seller/dashboard"
)
def seller_dashboard():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    products = Product.query.filter_by(
        seller_id=seller_data.id
    ).order_by(
        Product.id.desc()
    ).all()

    total_products = len(products)

    low_stock_products = Product.query.filter(
        Product.seller_id == seller_data.id,
        Product.stock <= 5
    ).order_by(
        Product.stock.asc()
    ).all()

    all_orders = Order.query.order_by(
        Order.created_at.desc()
    ).all()

    seller_orders = []
    customer_ids = set()
    total_sales = 0

    for order in all_orders:

        seller_order_found = False
        seller_order_total = 0

        for item in order.items:

            if (
                item.product
                and item.product.seller_id == seller_data.id
            ):

                seller_order_found = True

                if order.customer_id:
                    customer_ids.add(
                        order.customer_id
                    )

                seller_order_total += (
                    item.price * item.quantity
                )

        if seller_order_found:

            seller_orders.append(order)

            if order.status != "Cancelled":

                total_sales += seller_order_total

    total_orders = len(seller_orders)

    total_customers = len(customer_ids)

    recent_orders = seller_orders[:5]

    return render_template(
        "seller_dashboard.html",
        seller=seller_data,
        products=products,
        total_products=total_products,
        total_orders=total_orders,
        total_customers=total_customers,
        total_sales=total_sales,
        recent_orders=recent_orders,
        low_stock_products=low_stock_products
    )


@seller.route(
    "/seller/products"
)
def seller_products():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    products = Product.query.filter_by(
        seller_id=seller_data.id
    ).order_by(
        Product.id.desc()
    ).all()

    return render_template(
        "seller_products.html",
        seller=seller_data,
        products=products
    )


@seller.route(
    "/seller/add-product",
    methods=["GET", "POST"]
)
def seller_add_product():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    categories = Category.query.order_by(
        Category.name.asc()
    ).all()

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        price = request.form.get(
            "price",
            ""
        ).strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        stock = request.form.get(
            "stock",
            "0"
        ).strip()

        category_id = request.form.get(
            "category_id",
            ""
        ).strip()

        if not name:

            return render_template(
                "seller_add_product.html",
                seller=seller_data,
                categories=categories,
                error="Product name is required."
            )

        try:

            price = float(price)
            stock = int(stock)
            category_id = int(category_id)

        except (ValueError, TypeError):

            return render_template(
                "seller_add_product.html",
                seller=seller_data,
                categories=categories,
                error="Invalid product information."
            )

        if price < 0:

            return render_template(
                "seller_add_product.html",
                seller=seller_data,
                categories=categories,
                error="Price cannot be negative."
            )

        if stock < 0:

            return render_template(
                "seller_add_product.html",
                seller=seller_data,
                categories=categories,
                error="Stock cannot be negative."
            )

        category = db.session.get(
            Category,
            category_id
        )

        if not category:

            return render_template(
                "seller_add_product.html",
                seller=seller_data,
                categories=categories,
                error="Selected category does not exist."
            )

        try:

            product = Product(
                name=name,
                price=price,
                description=description,
                stock=stock,
                category_id=category.id,
                seller_id=seller_data.id
            )

            db.session.add(product)

            db.session.flush()

            files = request.files.getlist("images")

            save_seller_images(
                files,
                product
            )

            db.session.commit()

        except Exception as e:

            db.session.rollback()

            print(
                "SELLER ADD PRODUCT ERROR:",
                type(e).__name__
            )

            print(
                "SELLER ADD PRODUCT ERROR:",
                str(e)
            )

            return render_template(
                "seller_add_product.html",
                seller=seller_data,
                categories=categories,
                error="Unable to add product. Please try again."
            )

        flash(
            "Product added successfully.",
            "success"
        )

        return redirect(
            url_for(
                "seller.seller_products"
            )
        )

    return render_template(
        "seller_add_product.html",
        seller=seller_data,
        categories=categories
    )


@seller.route(
    "/seller/product/<int:product_id>/edit",
    methods=["GET", "POST"]
)
def seller_edit_product(product_id):

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    product = Product.query.filter_by(
        id=product_id,
        seller_id=seller_data.id
    ).first_or_404()

    categories = Category.query.order_by(
        Category.name.asc()
    ).all()

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        price = request.form.get(
            "price",
            ""
        ).strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        stock = request.form.get(
            "stock",
            "0"
        ).strip()

        category_id = request.form.get(
            "category_id",
            ""
        ).strip()

        if not name:

            return render_template(
                "seller_edit_product.html",
                seller=seller_data,
                product=product,
                categories=categories,
                error="Product name is required."
            )

        try:

            price = float(price)
            stock = int(stock)
            category_id = int(category_id)

        except (ValueError, TypeError):

            return render_template(
                "seller_edit_product.html",
                seller=seller_data,
                product=product,
                categories=categories,
                error="Invalid product information."
            )

        if price < 0:

            return render_template(
                "seller_edit_product.html",
                seller=seller_data,
                product=product,
                categories=categories,
                error="Price cannot be negative."
            )

        if stock < 0:

            return render_template(
                "seller_edit_product.html",
                seller=seller_data,
                product=product,
                categories=categories,
                error="Stock cannot be negative."
            )

        category = db.session.get(
            Category,
            category_id
        )

        if not category:

            return render_template(
                "seller_edit_product.html",
                seller=seller_data,
                product=product,
                categories=categories,
                error="Selected category does not exist."
            )

        product.name = name
        product.price = price
        product.description = description
        product.stock = stock
        product.category_id = category.id

        try:

            files = request.files.getlist(
                "images"
            )

            save_seller_images(
                files,
                product
            )

            db.session.commit()

        except Exception as e:

            db.session.rollback()

            print(
                "SELLER EDIT PRODUCT ERROR:",
                type(e).__name__
            )

            print(
                "SELLER EDIT PRODUCT ERROR:",
                str(e)
            )

            return render_template(
                "seller_edit_product.html",
                seller=seller_data,
                product=product,
                categories=categories,
                error="Unable to update product."
            )

        flash(
            "Product updated successfully.",
            "success"
        )

        return redirect(
            url_for(
                "seller.seller_products"
            )
        )

    return render_template(
        "seller_edit_product.html",
        seller=seller_data,
        product=product,
        categories=categories
    )


@seller.route(
    "/seller/product/<int:product_id>/delete",
    methods=["POST"]
)
def seller_delete_product(product_id):

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    product = Product.query.filter_by(
        id=product_id,
        seller_id=seller_data.id
    ).first_or_404()

    upload_folder = current_app.config.get(
        "UPLOAD_FOLDER",
        os.path.join(
            current_app.static_folder,
            "images"
        )
    )

    image_names = set()

    for product_image in product.images:

        if product_image.image:
            image_names.add(
                product_image.image
            )

    if product.image:
        image_names.add(
            product.image
        )

    for image_name in image_names:

        image_path = os.path.join(
            upload_folder,
            image_name
        )

        if os.path.exists(image_path):

            try:
                os.remove(image_path)
            except OSError:
                pass

    try:

        db.session.delete(product)
        db.session.commit()

    except Exception as e:

        db.session.rollback()

        print(
            "SELLER DELETE PRODUCT ERROR:",
            type(e).__name__
        )

        print(
            "SELLER DELETE PRODUCT ERROR:",
            str(e)
        )

        flash(
            "Unable to delete product.",
            "danger"
        )

        return redirect(
            url_for(
                "seller.seller_products"
            )
        )

    flash(
        "Product deleted successfully.",
        "success"
    )

    return redirect(
        url_for(
            "seller.seller_products"
        )
    )


@seller.route(
    "/seller/orders"
)
def seller_orders():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    all_orders = Order.query.order_by(
        Order.created_at.desc()
    ).all()

    seller_orders_list = []

    for order in all_orders:

        for item in order.items:

            if (
                item.product
                and item.product.seller_id == seller_data.id
            ):

                seller_orders_list.append(order)
                break

    return render_template(
        "seller_orders.html",
        seller=seller_data,
        orders=seller_orders_list
    )


@seller.route(
    "/seller/order/<int:order_id>"
)
def seller_order_detail(order_id):

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    order = db.session.get(
        Order,
        order_id
    )

    if not order:
        return render_template(
            "seller_order_detail.html",
            seller=seller_data,
            order=None,
            items=[],
            seller_total=0,
            error="Order not found."
        )

    seller_items = []

    seller_total = 0

    for item in order.items:

        if (
            item.product
            and item.product.seller_id == seller_data.id
        ):

            seller_items.append(item)

            seller_total += (
                item.price * item.quantity
            )

    if not seller_items:

        return render_template(
            "seller_order_detail.html",
            seller=seller_data,
            order=None,
            items=[],
            seller_total=0,
            error="You do not have access to this order."
        )

    return render_template(
        "seller_order_detail.html",
        seller=seller_data,
        order=order,
        items=seller_items,
        seller_total=seller_total
    )


@seller.route(
    "/seller/customers"
)
def seller_customers():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    all_orders = Order.query.order_by(
        Order.created_at.desc()
    ).all()

    customers = {}

    for order in all_orders:

        for item in order.items:

            if (
                item.product
                and item.product.seller_id == seller_data.id
            ):

                if order.customer:

                    customers[order.customer.id] = order.customer

                break

    customer_list = list(
        customers.values()
    )

    return render_template(
        "seller_customers.html",
        seller=seller_data,
        customers=customer_list
    )


@seller.route(
    "/seller/sales"
)
def seller_sales():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    all_orders = Order.query.order_by(
        Order.created_at.desc()
    ).all()

    sales_data = []

    total_sales = 0
    total_items_sold = 0

    for order in all_orders:

        if order.status == "Cancelled":
            continue

        seller_total = 0

        for item in order.items:

            if (
                item.product
                and item.product.seller_id == seller_data.id
            ):

                item_total = (
                    item.price * item.quantity
                )

                seller_total += item_total
                total_sales += item_total
                total_items_sold += item.quantity

        if seller_total > 0:

            sales_data.append({
                "order": order,
                "seller_total": seller_total
            })

    return render_template(
        "seller_sales.html",
        seller=seller_data,
        sales_data=sales_data,
        total_sales=total_sales,
        total_items_sold=total_items_sold
    )


@seller.route(
    "/seller/stock"
)
def seller_stock():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    products = Product.query.filter_by(
        seller_id=seller_data.id
    ).order_by(
        Product.stock.asc()
    ).all()

    low_stock_products = Product.query.filter(
        Product.seller_id == seller_data.id,
        Product.stock <= 5
    ).order_by(
        Product.stock.asc()
    ).all()

    total_stock = sum(
        product.stock
        for product in products
    )

    return render_template(
        "seller_stock.html",
        seller=seller_data,
        products=products,
        low_stock_products=low_stock_products,
        total_stock=total_stock
    )


@seller.route(
    "/seller/product/<int:product_id>/stock",
    methods=["POST"]
)
def seller_update_stock(product_id):

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    product = Product.query.filter_by(
        id=product_id,
        seller_id=seller_data.id
    ).first_or_404()

    stock = request.form.get(
        "stock",
        ""
    ).strip()

    try:
        stock = int(stock)
    except (ValueError, TypeError):

        flash(
            "Invalid stock value.",
            "danger"
        )

        return redirect(
            url_for(
                "seller.seller_stock"
            )
        )

    if stock < 0:

        flash(
            "Stock cannot be negative.",
            "danger"
        )

        return redirect(
            url_for(
                "seller.seller_stock"
            )
        )

    product.stock = stock

    try:

        db.session.commit()

    except Exception as e:

        db.session.rollback()

        print(
            "SELLER STOCK UPDATE ERROR:",
            type(e).__name__
        )

        print(
            "SELLER STOCK UPDATE ERROR:",
            str(e)
        )

        flash(
            "Unable to update stock.",
            "danger"
        )

        return redirect(
            url_for(
                "seller.seller_stock"
            )
        )

    flash(
        "Stock updated successfully.",
        "success"
    )

    return redirect(
        url_for(
            "seller.seller_stock"
        )
    )


@seller.route(
    "/seller/shop"
)
def seller_shop():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    if not seller_data:
        session.clear()

        return redirect(
            url_for(
                "seller.seller_login"
            )
        )

    seller_account = seller_data

    products = Product.query.filter_by(
        seller_id=seller_data.id
    ).order_by(
        Product.id.desc()
    ).all()

    return render_template(
        "seller_shop.html",
        seller=seller_data,
        seller_account=seller_account,
        user=seller_data.user,
        products=products
    )


@seller.route(
    "/seller/profile",
    methods=["GET", "POST"]
)
def seller_profile():

    access = seller_required()

    if access:
        return access

    seller_data = get_current_seller()

    if not seller_data:
        session.clear()
        return redirect(
            url_for("seller.seller_login")
        )

    user = seller_data.user

    if not user:
        session.clear()
        return redirect(
            url_for("seller.seller_login")
        )

    if request.method == "POST":

        action = request.form.get(
            "action",
            "profile"
        )

        if action == "profile":

            name = request.form.get(
                "name",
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

            shop_name = request.form.get(
                "shop_name",
                ""
            ).strip()

            shop_description = request.form.get(
                "shop_description",
                ""
            ).strip()

            if not name:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Name is required."
                )

            if not contact:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Contact is required."
                )

            if not email:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Email is required."
                )

            if not shop_name:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Shop name is required."
                )

            if "@" not in email:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Please enter a valid email address."
                )

            existing_user = User.query.filter(
                User.email == email,
                User.id != user.id
            ).first()

            if existing_user:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="This email is already registered."
                )

            user.name = name
            user.contact = contact
            user.email = email

            seller_data.shop_name = shop_name
            seller_data.shop_description = shop_description

            try:

                db.session.commit()

                session["user_name"] = user.name
                session["user_email"] = user.email

                flash(
                    "Profile updated successfully.",
                    "success"
                )

                return redirect(
                    url_for(
                        "seller.seller_profile"
                    )
                )

            except Exception as e:

                db.session.rollback()

                print(
                    "Seller Profile Update Error:",
                    type(e).__name__
                )

                print(
                    "Seller Profile Update Error:",
                    str(e)
                )

                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Unable to update profile. Please try again."
                )

        if action == "password":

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

            if not current_password:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Current password is required."
                )

            if user.password != current_password:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Current password is incorrect."
                )

            if not new_password:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="New password is required."
                )

            if len(new_password) < 6:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="New password must be at least 6 characters."
                )

            if new_password != confirm_password:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="New passwords do not match."
                )

            if new_password == current_password:
                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="New password must be different from the current password."
                )

            user.password = new_password

            try:

                db.session.commit()

                flash(
                    "Password changed successfully.",
                    "success"
                )

                return redirect(
                    url_for(
                        "seller.seller_profile"
                    )
                )

            except Exception as e:

                db.session.rollback()

                print(
                    "Seller Password Update Error:",
                    type(e).__name__
                )

                print(
                    "Seller Password Update Error:",
                    str(e)
                )

                return render_template(
                    "seller_profile.html",
                    seller=seller_data,
                    user=user,
                    error="Unable to change password. Please try again."
                )

    return render_template(
        "seller_profile.html",
        seller=seller_data,
        user=user
    )


@seller.route(
    "/seller/logout"
)
def seller_logout():

    session.clear()

    return redirect(
        url_for(
            "seller.seller_login"
        )
    )