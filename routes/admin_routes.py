from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    current_app
)

from datetime import datetime

import os
import uuid

from werkzeug.utils import secure_filename

from models import (
    db,
    User,
    AdminPermission,
    Seller,
    Product,
    ProductImage,
    Order,
    HeroBanner,
    Category
)


admin = Blueprint(
    "admin",
    __name__
)


def get_current_admin():

    if "user_id" not in session:
        return None

    if session.get("role") != "admin":
        return None

    return db.session.get(
        User,
        session["user_id"]
    )


def is_super_admin():

    current_admin = get_current_admin()

    if not current_admin:
        return False

    return (
        current_admin.email.strip().lower()
        == "superadmin@gmail.com"
    )


def has_permission(permission):

    current_admin = get_current_admin()

    if not current_admin:
        return False

    if is_super_admin():
        return True

    admin_permission = current_admin.admin_permission

    if not admin_permission:
        return False

    return bool(
        getattr(
            admin_permission,
            permission,
            False
        )
    )


def get_permissions(current_admin):

    if not current_admin:
        return {
            "products": False,
            "categories": False,
            "orders": False,
            "customers": False,
            "banners": False
        }

    if is_super_admin():
        return {
            "products": True,
            "categories": True,
            "orders": True,
            "customers": True,
            "banners": True
        }

    admin_permission = current_admin.admin_permission

    if not admin_permission:
        return {
            "products": False,
            "categories": False,
            "orders": False,
            "customers": False,
            "banners": False
        }

    return {
        "products": bool(admin_permission.products),
        "categories": bool(admin_permission.categories),
        "orders": bool(admin_permission.orders),
        "customers": bool(admin_permission.customers),
        "banners": bool(admin_permission.banners)
    }


def admin_required():

    if "user_id" not in session:

        return redirect(
            url_for(
                "admin.admin_login"
            )
        )

    if session.get("role") != "admin":

        return "Access denied."

    current_admin = get_current_admin()

    if not current_admin:

        session.clear()

        return redirect(
            url_for(
                "admin.admin_login"
            )
        )

    if current_admin.is_deactivated:

        return render_template(
            "admin_deactivated.html",
            user_name=current_admin.name,
            deactivation_reason=current_admin.deactivation_reason
        )

    return None


def get_upload_folder():

    upload_folder = current_app.config.get(
        "UPLOAD_FOLDER"
    )

    if not upload_folder:

        upload_folder = os.path.join(
            current_app.static_folder,
            "images"
        )

    os.makedirs(
        upload_folder,
        exist_ok=True
    )

    return upload_folder


def save_uploaded_image(file):

    if not file or not file.filename:

        return None

    original_name = secure_filename(
        file.filename
    )

    if not original_name:

        return None

    extension = os.path.splitext(
        original_name
    )[1].lower()

    allowed_extensions = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
        ".gif"
    }

    if extension not in allowed_extensions:

        return None

    filename = (
        f"{uuid.uuid4().hex}"
        f"{extension}"
    )

    file_path = os.path.join(
        get_upload_folder(),
        filename
    )

    file.save(
        file_path
    )

    return filename


def delete_uploaded_image(filename):

    if not filename:
        return

    image_path = os.path.join(
        get_upload_folder(),
        filename
    )

    if os.path.exists(image_path):

        try:
            os.remove(image_path)

        except OSError:
            pass


@admin.route(
    "/admin/login",
    methods=["GET", "POST"]
)
def admin_login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        admin_user = User.query.filter_by(
            email=email,
            role="admin"
        ).first()

        if not admin_user:

            return render_template(
                "admin_login.html",
                error="Invalid admin email or password."
            )

        if admin_user.password != password:

            return render_template(
                "admin_login.html",
                error="Invalid admin email or password."
            )

        if admin_user.is_deactivated:

            return render_template(
                "admin_login.html",
                error="Your admin account has been deactivated."
            )

        session.clear()

        session["user_id"] = admin_user.id
        session["user_name"] = admin_user.name
        session["role"] = "admin"

        return redirect(
            url_for(
                "admin.admin_dashboard"
            )
        )

    return render_template(
        "admin_login.html"
    )


@admin.route(
    "/admin/dashboard"
)
def admin_dashboard():

    access = admin_required()

    if access:
        return access

    current_admin = get_current_admin()

    if not current_admin:

        session.clear()

        return redirect(
            url_for(
                "admin.admin_login"
            )
        )

    permissions = get_permissions(
        current_admin
    )

    if permissions["products"]:

        products = Product.query.order_by(
            Product.id.desc()
        ).all()

    else:

        products = []

    if permissions["banners"]:

        banners = HeroBanner.query.order_by(
            HeroBanner.id.desc()
        ).all()

    else:

        banners = []

    if permissions["orders"]:

        page = request.args.get(
            "page",
            1,
            type=int
        )

        orders = Order.query.order_by(
            Order.created_at.desc()
        ).paginate(
            page=page,
            per_page=10,
            error_out=False
        )

    else:

        orders = None

    if permissions["orders"]:

        total_orders = Order.query.count()

        pending_orders = Order.query.filter_by(
            status="Pending"
        ).count()

        confirmed_orders = Order.query.filter_by(
            status="Confirmed"
        ).count()

        shipped_orders = Order.query.filter_by(
            status="Shipped"
        ).count()

        delivered_orders = Order.query.filter_by(
            status="Delivered"
        ).count()

        cancelled_orders = Order.query.filter_by(
            status="Cancelled"
        ).count()

        total_sales = db.session.query(
            db.func.sum(
                Order.total_amount
            )
        ).filter(
            Order.status != "Cancelled"
        ).scalar() or 0

    else:

        total_orders = 0
        pending_orders = 0
        confirmed_orders = 0
        shipped_orders = 0
        delivered_orders = 0
        cancelled_orders = 0
        total_sales = 0

    if permissions["customers"]:

        total_customers = User.query.filter_by(
            role="customer"
        ).count()

    else:

        total_customers = 0

    if is_super_admin():

        sellers = Seller.query.order_by(
            Seller.id.desc()
        ).all()

        total_sellers = Seller.query.count()

        active_sellers = Seller.query.filter_by(
            seller_status="active"
        ).count()

        inactive_sellers = Seller.query.filter_by(
            seller_status="inactive"
        ).count()

    else:

        sellers = []
        total_sellers = 0
        active_sellers = 0
        inactive_sellers = 0

    return render_template(
        "admin_dashboard.html",
        products=products,
        banners=banners,
        orders=orders,
        recent_orders=orders,
        total_orders=total_orders,
        pending_orders=pending_orders,
        confirmed_orders=confirmed_orders,
        shipped_orders=shipped_orders,
        delivered_orders=delivered_orders,
        cancelled_orders=cancelled_orders,
        total_customers=total_customers,
        total_sales=total_sales,
        total_sellers=total_sellers,
        active_sellers=active_sellers,
        inactive_sellers=inactive_sellers,
        sellers=sellers,
        user_name=session.get("user_name"),
        current_admin=current_admin,
        is_super_admin=is_super_admin(),
        permissions=permissions
    )


@admin.route(
    "/admin/sellers"
)
def manage_sellers():

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    sellers = Seller.query.order_by(
        Seller.id.desc()
    ).all()

    return render_template(
        "admin_sellers.html",
        sellers=sellers
    )


@admin.route(
    "/admin/seller/<int:seller_id>/activate",
    methods=["POST"]
)
def activate_seller(seller_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    seller = Seller.query.get_or_404(
        seller_id
    )

    seller.seller_status = "active"
    seller.suspension_reason = None

    db.session.commit()

    return redirect(
        request.referrer
        or url_for(
            "admin.manage_sellers"
        )
    )


@admin.route(
    "/admin/seller/<int:seller_id>/deactivate",
    methods=["POST"]
)
def deactivate_seller(seller_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    seller = Seller.query.get_or_404(
        seller_id
    )

    reason = request.form.get(
        "reason",
        ""
    ).strip()

    seller.seller_status = "inactive"
    seller.suspension_reason = (
        reason or None
    )

    db.session.commit()

    return redirect(
        request.referrer
        or url_for(
            "admin.manage_sellers"
        )
    )


@admin.route(
    "/admin/seller/<int:seller_id>"
)
def seller_details(seller_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    seller = Seller.query.get_or_404(
        seller_id
    )

    products = Product.query.filter_by(
        seller_id=seller.id
    ).order_by(
        Product.id.desc()
    ).all()

    return render_template(
        "admin_seller_details.html",
        seller=seller,
        products=products
    )


@admin.route(
    "/admin/seller/<int:seller_id>/products"
)
def seller_products(seller_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    seller = Seller.query.get_or_404(
        seller_id
    )

    products = Product.query.filter_by(
        seller_id=seller.id
    ).order_by(
        Product.id.desc()
    ).all()

    return render_template(
        "admin_seller_products.html",
        seller=seller,
        products=products
    )


@admin.route(
    "/admin/seller-product/<int:product_id>/delete",
    methods=["POST"]
)
def delete_seller_product(product_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    product = Product.query.get_or_404(
        product_id
    )

    seller_id = product.seller_id

    for product_image in product.images:

        if product_image.image:

            delete_uploaded_image(
                product_image.image
            )

    db.session.delete(
        product
    )

    db.session.commit()

    return redirect(
        url_for(
            "admin.seller_products",
            seller_id=seller_id
        )
    )


@admin.route(
    "/admin/seller-product/<int:product_id>/edit",
    methods=["GET", "POST"]
)
def edit_seller_product(product_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    product = Product.query.get_or_404(
        product_id
    )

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
            "category_id"
        )

        if not name:

            return render_template(
                "admin_edit_seller_product.html",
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
                "admin_edit_seller_product.html",
                product=product,
                categories=categories,
                error="Invalid product information."
            )

        if price < 0:

            return render_template(
                "admin_edit_seller_product.html",
                product=product,
                categories=categories,
                error="Price cannot be negative."
            )

        if stock < 0:

            return render_template(
                "admin_edit_seller_product.html",
                product=product,
                categories=categories,
                error="Stock cannot be negative."
            )

        category = Category.query.get(
            category_id
        )

        if not category:

            return render_template(
                "admin_edit_seller_product.html",
                product=product,
                categories=categories,
                error="Selected category does not exist."
            )

        product.name = name
        product.price = price
        product.description = description
        product.stock = stock
        product.category_id = category_id

        files = request.files.getlist(
            "images"
        )

        for file in files:

            if file and file.filename:

                unique_name = save_uploaded_image(
                    file
                )

                if unique_name:

                    new_image = ProductImage(
                        image=unique_name,
                        product_id=product.id
                    )

                    db.session.add(
                        new_image
                    )

                    if not product.image:

                        product.image = unique_name

        db.session.commit()

        return redirect(
            url_for(
                "admin.seller_products",
                seller_id=product.seller_id
            )
        )

    return render_template(
        "admin_edit_seller_product.html",
        product=product,
        categories=categories
    )


@admin.route(
    "/admin/manage-admins"
)
def manage_admins():

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    admins = User.query.filter(
        User.role == "admin",
        User.email != "superadmin@gmail.com"
    ).order_by(
        User.id.desc()
    ).all()

    return render_template(
        "admin_manage_admins.html",
        admins=admins
    )


@admin.route(
    "/admin/manage-admins/create",
    methods=["GET", "POST"]
)
def create_admin():

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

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

        password = request.form.get(
            "password",
            ""
        )

        if not name:
            return "Admin name is required."

        if not dob:
            return "Date of birth is required."

        if not contact:
            return "Contact is required."

        if not email:
            return "Email is required."

        if not password:
            return "Password is required."

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            return "This email is already registered."

        try:

            admin_dob = datetime.strptime(
                dob,
                "%Y-%m-%d"
            ).date()

        except ValueError:

            return "Invalid date format."

        new_admin = User(
            name=name,
            dob=admin_dob,
            contact=contact,
            email=email,
            password=password,
            role="admin",
            is_deactivated=False,
            deactivation_reason=None
        )

        db.session.add(
            new_admin
        )

        db.session.flush()

        permissions = AdminPermission(
            user_id=new_admin.id,
            products=(
                request.form.get(
                    "products"
                ) == "on"
            ),
            categories=(
                request.form.get(
                    "categories"
                ) == "on"
            ),
            orders=(
                request.form.get(
                    "orders"
                ) == "on"
            ),
            customers=(
                request.form.get(
                    "customers"
                ) == "on"
            ),
            banners=(
                request.form.get(
                    "banners"
                ) == "on"
            )
        )

        db.session.add(
            permissions
        )

        db.session.commit()

        return redirect(
            url_for(
                "admin.manage_admins"
            )
        )

    return render_template(
        "admin_create_admin.html"
    )


@admin.route(
    "/admin/manage-admins/edit/<int:admin_id>",
    methods=["GET", "POST"]
)
def edit_admin(admin_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    admin_user = User.query.filter(
        User.id == admin_id,
        User.role == "admin",
        User.email != "superadmin@gmail.com"
    ).first_or_404()

    permission = AdminPermission.query.filter_by(
        user_id=admin_user.id
    ).first()

    if not permission:

        permission = AdminPermission(
            user_id=admin_user.id,
            products=False,
            categories=False,
            orders=False,
            customers=False,
            banners=False
        )

        db.session.add(
            permission
        )

        db.session.commit()

    if request.method == "POST":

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

        password = request.form.get(
            "password",
            ""
        )

        if not name:
            return "Admin name is required."

        if not contact:
            return "Contact is required."

        if not email:
            return "Email is required."

        existing_user = User.query.filter(
            User.email == email,
            User.id != admin_user.id
        ).first()

        if existing_user:

            return "This email is already registered."

        admin_user.name = name
        admin_user.contact = contact
        admin_user.email = email

        if password:

            admin_user.password = password

        permission.products = (
            request.form.get(
                "products"
            ) == "on"
        )

        permission.categories = (
            request.form.get(
                "categories"
            ) == "on"
        )

        permission.orders = (
            request.form.get(
                "orders"
            ) == "on"
        )

        permission.customers = (
            request.form.get(
                "customers"
            ) == "on"
        )

        permission.banners = (
            request.form.get(
                "banners"
            ) == "on"
        )

        db.session.commit()

        return redirect(
            url_for(
                "admin.manage_admins"
            )
        )

    return render_template(
        "admin_edit_admin.html",
        admin_user=admin_user,
        permission=permission
    )


@admin.route(
    "/admin/manage-admins/deactivate/<int:admin_id>",
    methods=["POST"]
)
def deactivate_admin(admin_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    admin_user = User.query.filter(
        User.id == admin_id,
        User.role == "admin",
        User.email != "superadmin@gmail.com"
    ).first_or_404()

    reason = request.form.get(
        "reason",
        ""
    ).strip()

    if not reason:

        return "Deactivation reason is required."

    admin_user.is_deactivated = True
    admin_user.deactivation_reason = reason

    db.session.commit()

    return redirect(
        url_for(
            "admin.manage_admins"
        )
    )


@admin.route(
    "/admin/manage-admins/activate/<int:admin_id>",
    methods=["POST"]
)
def activate_admin(admin_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied. Super Admin only."

    admin_user = User.query.filter(
        User.id == admin_id,
        User.role == "admin",
        User.email != "superadmin@gmail.com"
    ).first_or_404()

    admin_user.is_deactivated = False
    admin_user.deactivation_reason = None

    db.session.commit()

    return redirect(
        url_for(
            "admin.manage_admins"
        )
    )


@admin.route(
    "/admin/customers"
)
def manage_customers():

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied."

    customers = User.query.filter_by(
        role="customer"
    ).order_by(
        User.id.desc()
    ).all()

    return render_template(
        "admin_customers.html",
        customers=customers
    )


@admin.route(
    "/admin/customer/<int:customer_id>/toggle-block",
    methods=["POST"]
)
def toggle_customer_block(customer_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied."

    customer = User.query.filter_by(
        id=customer_id,
        role="customer"
    ).first_or_404()

    customer.is_blocked = not customer.is_blocked

    db.session.commit()

    return redirect(
        url_for(
            "admin.manage_customers"
        )
    )


@admin.route(
    "/admin/customer/<int:customer_id>/delete",
    methods=["POST"]
)
def delete_customer(customer_id):

    access = admin_required()

    if access:
        return access

    if not is_super_admin():

        return "Access denied."

    customer = User.query.filter_by(
        id=customer_id,
        role="customer"
    ).first_or_404()

    customer_orders = Order.query.filter_by(
        customer_id=customer.id
    ).all()

    for order in customer_orders:

        for item in order.items:

            db.session.delete(
                item
            )

        db.session.delete(
            order
        )

    db.session.delete(
        customer
    )

    db.session.commit()

    return redirect(
        url_for(
            "admin.manage_customers"
        )
    )


@admin.route(
    "/admin/hero-banners"
)
def hero_banners():

    access = admin_required()

    if access:
        return access

    current_admin = get_current_admin()

    if not current_admin:

        return redirect(
            url_for(
                "admin.admin_login"
            )
        )

    if not has_permission("banners"):

        return "You do not have permission to manage banners."

    permissions = get_permissions(
        current_admin
    )

    banners = HeroBanner.query.order_by(
        HeroBanner.id.desc()
    ).all()

    return render_template(
        "admin_hero_banners.html",
        banners=banners,
        permissions=permissions,
        current_admin=current_admin,
        is_super_admin=is_super_admin()
    )


@admin.route(
    "/admin/hero-banners/add",
    methods=["GET", "POST"]
)
def add_hero_banner():

    access = admin_required()

    if access:
        return access

    if not has_permission("banners"):

        return "You do not have permission to manage banners."

    if request.method == "POST":

        title = request.form.get(
            "title",
            ""
        ).strip()

        subtitle = request.form.get(
            "subtitle",
            ""
        ).strip()

        button_text = request.form.get(
            "button_text",
            ""
        ).strip()

        button_link = request.form.get(
            "button_link",
            ""
        ).strip()

        image = request.files.get(
            "image"
        )

        if not title:

            return render_template(
                "add_hero_banner.html",
                error="Banner title is required."
            )

        if not image or not image.filename:

            return render_template(
                "add_hero_banner.html",
                error="Banner image is required."
            )

        image_name = save_uploaded_image(
            image
        )

        if not image_name:

            return render_template(
                "add_hero_banner.html",
                error="Invalid image file."
            )

        is_active_value = (
            request.form.get(
                "is_active"
            ) in {
                "on",
                "1",
                "true",
                "True"
            }
        )

        banner = HeroBanner(
            title=title,
            subtitle=subtitle,
            button_text=button_text,
            button_link=button_link,
            image=image_name,
            is_active=is_active_value
        )

        db.session.add(
            banner
        )

        db.session.commit()

        return redirect(
            url_for(
                "admin.hero_banners"
            )
        )

    return render_template(
        "add_hero_banner.html"
    )


@admin.route(
    "/admin/hero-banners/edit/<int:banner_id>",
    methods=["GET", "POST"]
)
def edit_hero_banner(banner_id):

    access = admin_required()

    if access:
        return access

    if not has_permission("banners"):

        return "You do not have permission to manage banners."

    banner = HeroBanner.query.get_or_404(
        banner_id
    )

    if request.method == "POST":

        title = request.form.get(
            "title",
            ""
        ).strip()

        subtitle = request.form.get(
            "subtitle",
            ""
        ).strip()

        button_text = request.form.get(
            "button_text",
            ""
        ).strip()

        button_link = request.form.get(
            "button_link",
            ""
        ).strip()

        if not title:

            return render_template(
                "edit_hero_banner.html",
                banner=banner,
                error="Banner title is required."
            )

        banner.title = title
        banner.subtitle = subtitle
        banner.button_text = button_text
        banner.button_link = button_link

        banner.is_active = (
            request.form.get(
                "is_active"
            ) in {
                "on",
                "1",
                "true",
                "True"
            }
        )

        image = request.files.get(
            "image"
        )

        if image and image.filename:

            new_image_name = save_uploaded_image(
                image
            )

            if not new_image_name:

                return render_template(
                    "edit_hero_banner.html",
                    banner=banner,
                    error="Invalid image file."
                )

            old_image = banner.image

            banner.image = new_image_name

            if old_image:

                delete_uploaded_image(
                    old_image
                )

        db.session.commit()

        return redirect(
            url_for(
                "admin.hero_banners"
            )
        )

    return render_template(
        "edit_hero_banner.html",
        banner=banner
    )


@admin.route(
    "/admin/hero-banners/delete/<int:banner_id>",
    methods=["POST"]
)
def delete_hero_banner(banner_id):

    access = admin_required()

    if access:
        return access

    if not has_permission("banners"):

        return "You do not have permission to manage banners."

    banner = HeroBanner.query.get_or_404(
        banner_id
    )

    image_name = banner.image

    db.session.delete(
        banner
    )

    db.session.commit()

    if image_name:

        delete_uploaded_image(
            image_name
        )

    return redirect(
        url_for(
            "admin.hero_banners"
        )
    )


@admin.route(
    "/admin/order/<int:order_id>"
)
def order_details(order_id):

    access = admin_required()

    if access:
        return access

    if not has_permission("orders"):

        return "You do not have permission to manage orders."

    order = Order.query.get_or_404(
        order_id
    )

    return render_template(
        "admin_order_details.html",
        order=order
    )


@admin.route(
    "/admin/order/<int:order_id>/status",
    methods=["POST"]
)
def update_order_status(order_id):

    access = admin_required()

    if access:
        return access

    if not has_permission("orders"):

        return "You do not have permission to manage orders."

    order = Order.query.get_or_404(
        order_id
    )

    status = request.form.get(
        "status"
    )

    allowed_statuses = [
        "Pending",
        "Confirmed",
        "Shipped",
        "Delivered",
        "Cancelled"
    ]

    if status not in allowed_statuses:

        return "Invalid order status."

    order.status = status

    db.session.commit()

    return redirect(
        url_for(
            "admin.admin_dashboard",
            page=request.form.get(
                "page",
                1,
                type=int
            )
        ) + "#orders-section"
    )


@admin.route(
    "/admin/logout"
)
def admin_logout():

    session.clear()

    return redirect(
        url_for(
            "admin.admin_login"
        )
    )
