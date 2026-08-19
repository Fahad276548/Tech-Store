from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    current_app
)

from models import (
    db,
    User,
    AdminPermission,
    Category,
    Product,
    ProductImage,
    ProductReview
)

import os
import uuid

from werkzeug.utils import secure_filename


product = Blueprint(
    "product",
    __name__
)


def get_current_admin():

    if "user_id" not in session:
        return None

    if session.get("role") != "admin":
        return None

    return User.query.get(session["user_id"])


def is_super_admin(user):

    if not user:
        return False

    return (
        user.role == "admin"
        and user.email == "admin@gmail.com"
    )


def has_product_permission():

    admin_user = get_current_admin()

    if not admin_user:
        return False

    if is_super_admin(admin_user):
        return True

    permission = AdminPermission.query.filter_by(
        user_id=admin_user.id
    ).first()

    if not permission:
        return False

    return permission.products


def admin_access():

    if "user_id" not in session:
        return redirect(
            url_for("admin.admin_login")
        )

    if session.get("role") != "admin":
        return "Access denied."

    if not has_product_permission():
        return "You do not have permission to manage products."

    return None


@product.route(
    "/admin/add-product",
    methods=["GET", "POST"]
)
def add_product():

    access = admin_access()

    if access:
        return access

    categories = Category.query.filter_by(
        parent_id=None
    ).order_by(
        Category.name
    ).all()

    subcategories = Category.query.filter(
        Category.parent_id.in_(
            db.session.query(
                Category.id
            ).filter(
                Category.parent_id == None
            )
        )
    ).order_by(
        Category.name
    ).all()

    final_categories = Category.query.filter(
        Category.parent_id.in_(
            db.session.query(
                Category.id
            ).filter(
                Category.parent_id.in_(
                    db.session.query(
                        Category.id
                    ).filter(
                        Category.parent_id == None
                    )
                )
            )
        )
    ).order_by(
        Category.name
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
            ""
        ).strip()

        category_id = request.form.get(
            "category_id",
            ""
        ).strip()

        if not name:
            return "Product name is required."

        if not price:
            return "Product price is required."

        if not stock:
            return "Product stock is required."

        if not category_id:
            return "Please select a final category."

        try:
            price = float(price)
            stock = int(stock)
            category_id = int(category_id)

        except ValueError:
            return "Invalid product data."

        selected_category = Category.query.get(
            category_id
        )

        if not selected_category:
            return "Invalid category."

        images = request.files.getlist(
            "images"
        )

        upload_folder = current_app.config[
            "UPLOAD_FOLDER"
        ]

        os.makedirs(
            upload_folder,
            exist_ok=True
        )

        new_product = Product(
            name=name,
            price=price,
            description=description,
            stock=stock,
            category_id=category_id
        )

        db.session.add(
            new_product
        )

        db.session.flush()

        for image in images:

            if image and image.filename:

                original_name = secure_filename(
                    image.filename
                )

                extension = os.path.splitext(
                    original_name
                )[1]

                image_name = (
                    str(uuid.uuid4())
                    + extension
                )

                image_path = os.path.join(
                    upload_folder,
                    image_name
                )

                image.save(
                    image_path
                )

                product_image = ProductImage(
                    image=image_name,
                    product_id=new_product.id
                )

                db.session.add(
                    product_image
                )

                if not new_product.image:
                    new_product.image = image_name

        db.session.commit()

        return redirect(
            url_for(
                "admin.admin_dashboard"
            )
        )

    return render_template(
        "product.html",
        categories=categories,
        subcategories=subcategories,
        final_categories=final_categories
    )


@product.route(
    "/admin/update-product/<int:product_id>",
    methods=["GET", "POST"]
)
def update_product(product_id):

    access = admin_access()

    if access:
        return access

    selected_product = Product.query.get_or_404(
        product_id
    )

    categories = Category.query.order_by(
        Category.name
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
            ""
        ).strip()

        category_id = request.form.get(
            "category_id",
            ""
        ).strip()

        if not name:
            return "Product name is required."

        if not price:
            return "Product price is required."

        if not stock:
            return "Product stock is required."

        if not category_id:
            return "Please select a category."

        try:
            price = float(price)
            stock = int(stock)
            category_id = int(category_id)

        except ValueError:
            return "Invalid product data."

        selected_category = Category.query.get(
            category_id
        )

        if not selected_category:
            return "Invalid category."

        selected_product.name = name
        selected_product.price = price
        selected_product.description = description
        selected_product.stock = stock
        selected_product.category_id = category_id

        images = request.files.getlist(
            "images"
        )

        upload_folder = current_app.config[
            "UPLOAD_FOLDER"
        ]

        os.makedirs(
            upload_folder,
            exist_ok=True
        )

        for image in images:

            if image and image.filename:

                original_name = secure_filename(
                    image.filename
                )

                extension = os.path.splitext(
                    original_name
                )[1]

                image_name = (
                    str(uuid.uuid4())
                    + extension
                )

                image_path = os.path.join(
                    upload_folder,
                    image_name
                )

                image.save(
                    image_path
                )

                product_image = ProductImage(
                    image=image_name,
                    product_id=selected_product.id
                )

                db.session.add(
                    product_image
                )

                if not selected_product.image:
                    selected_product.image = image_name

        db.session.commit()

        return redirect(
            url_for(
                "admin.admin_dashboard"
            )
        )

    selected_category = selected_product.category

    selected_parent_id = None

    if selected_category:

        if selected_category.parent_id:

            parent_category = Category.query.get(
                selected_category.parent_id
            )

            if parent_category:

                if parent_category.parent_id:
                    selected_parent_id = (
                        parent_category.parent_id
                    )

                else:
                    selected_parent_id = (
                        parent_category.id
                    )

            else:
                selected_parent_id = (
                    selected_category.parent_id
                )

        else:
            selected_parent_id = (
                selected_category.id
            )

    return render_template(
        "update_product.html",
        product=selected_product,
        categories=categories,
        selected_parent_id=selected_parent_id
    )


@product.route(
    "/admin/delete-product/<int:product_id>",
    methods=["POST"]
)
def delete_product(product_id):

    access = admin_access()

    if access:
        return access

    selected_product = Product.query.get_or_404(
        product_id
    )

    image_folder = current_app.config[
        "UPLOAD_FOLDER"
    ]

    image_names = set()

    for product_image in selected_product.images:

        if product_image.image:
            image_names.add(
                product_image.image
            )

    if selected_product.image:
        image_names.add(
            selected_product.image
        )

    db.session.delete(
        selected_product
    )

    db.session.commit()

    for image_name in image_names:

        image_path = os.path.join(
            image_folder,
            image_name
        )

        if os.path.exists(
            image_path
        ):

            try:
                os.remove(
                    image_path
                )

            except OSError:
                pass

    return redirect(
        url_for(
            "admin.admin_dashboard"
        )
    )


@product.route(
    "/admin/delete-product-image/<int:image_id>",
    methods=["POST"]
)
def delete_product_image(image_id):

    access = admin_access()

    if access:
        return access

    product_image = ProductImage.query.get_or_404(
        image_id
    )

    product_id = product_image.product_id

    selected_product = Product.query.get_or_404(
        product_id
    )

    image_folder = current_app.config[
        "UPLOAD_FOLDER"
    ]

    image_name = product_image.image

    image_path = os.path.join(
        image_folder,
        image_name
    )

    if os.path.exists(
        image_path
    ):

        try:
            os.remove(
                image_path
            )

        except OSError:
            pass

    if selected_product.image == image_name:

        remaining_image = ProductImage.query.filter(
            ProductImage.product_id == product_id,
            ProductImage.id != image_id
        ).first()

        if remaining_image:

            selected_product.image = (
                remaining_image.image
            )

        else:

            selected_product.image = None

    db.session.delete(
        product_image
    )

    db.session.commit()

    return redirect(
        url_for(
            "product.update_product",
            product_id=product_id
        )
    )


@product.route(
    "/product/<int:product_id>"
)
def product_details(product_id):

    selected_product = Product.query.get_or_404(
        product_id
    )

    reviews = ProductReview.query.filter_by(
        product_id=selected_product.id,
        parent_id=None
    ).order_by(
        ProductReview.created_at.desc()
    ).all()

    ratings = ProductReview.query.filter(
        ProductReview.product_id == selected_product.id,
        ProductReview.rating.isnot(None),
        ProductReview.parent_id == None
    ).all()

    total_ratings = len(ratings)

    if total_ratings > 0:

        average_rating = round(
            sum(
                review.rating
                for review in ratings
            ) / total_ratings,
            1
        )

    else:

        average_rating = 0

    return render_template(
        "product_details.html",
        product=selected_product,
        reviews=reviews,
        average_rating=average_rating,
        total_ratings=total_ratings
    )


@product.route(
    "/product/<int:product_id>/review",
    methods=["POST"]
)
def add_product_review(product_id):

    if "user_id" not in session:
        return redirect(
            url_for(
                "auth.login"
            )
        )

    if session.get("role") != "customer":
        return redirect(
            url_for(
                "product.product_details",
                product_id=product_id
            )
        )

    selected_product = Product.query.get_or_404(
        product_id
    )

    comment = request.form.get(
        "comment",
        ""
    ).strip()

    rating_value = request.form.get(
        "rating",
        ""
    ).strip()

    if not comment:
        return redirect(
            url_for(
                "product.product_details",
                product_id=product_id
            )
        )

    try:

        rating = int(
            rating_value
        )

    except ValueError:

        rating = 0

    if rating < 1 or rating > 5:
        rating = 0

    existing_review = ProductReview.query.filter_by(
        product_id=selected_product.id,
        user_id=session["user_id"],
        parent_id=None
    ).first()

    if existing_review:

        existing_review.comment = comment

        if rating:
            existing_review.rating = rating

    else:

        if rating == 0:
            return redirect(
                url_for(
                    "product.product_details",
                    product_id=product_id
                )
            )

        new_review = ProductReview(
            product_id=selected_product.id,
            user_id=session["user_id"],
            rating=rating,
            comment=comment,
            parent_id=None
        )

        db.session.add(
            new_review
        )

    db.session.commit()

    return redirect(
        url_for(
            "product.product_details",
            product_id=product_id
        )
    )


@product.route(
    "/product/review/<int:review_id>/reply",
    methods=["POST"]
)
def reply_product_review(review_id):

    if "user_id" not in session:
        return redirect(
            url_for(
                "auth.login"
            )
        )

    parent_review = ProductReview.query.get_or_404(
        review_id
    )

    selected_product = Product.query.get_or_404(
        parent_review.product_id
    )

    if session.get("role") == "seller":

        seller = session.get(
            "seller_id"
        )

        if not selected_product.seller_id:
            return "You cannot reply to this review."

        if selected_product.seller_id != seller:
            return "You cannot reply to this review."

    elif session.get("role") != "admin":

        return "Only the seller or admin can reply."

    reply_text = request.form.get(
        "reply",
        ""
    ).strip()

    if not reply_text:
        return redirect(
            url_for(
                "product.product_details",
                product_id=selected_product.id
            )
        )

    reply = ProductReview(
        product_id=selected_product.id,
        user_id=session["user_id"],
        rating=0,
        comment=reply_text,
        parent_id=parent_review.id
    )

    db.session.add(
        reply
    )

    db.session.commit()

    return redirect(
        url_for(
            "product.product_details",
            product_id=selected_product.id
        )
    )


@product.route(
    "/product/review/<int:review_id>/delete",
    methods=["POST"]
)
def delete_product_review(review_id):

    if "user_id" not in session:
        return redirect(
            url_for(
                "auth.login"
            )
        )

    review = ProductReview.query.get_or_404(
        review_id
    )

    product_id = review.product_id

    is_owner = (
        review.user_id == session["user_id"]
    )

    is_admin = (
        session.get("role") == "admin"
    )

    if not is_owner and not is_admin:
        return "You cannot delete this review."

    db.session.delete(
        review
    )

    db.session.commit()

    return redirect(
        url_for(
            "product.product_details",
            product_id=product_id
        )
    )