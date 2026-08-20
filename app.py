from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from models import (
    db,
    User,
    Category,
    Product,
    HeroBanner,
    NewsletterSubscriber
)

from routes.auth_routes import auth
from routes.admin_routes import admin
from routes.seller_routes import seller
from routes.product_routes import product
from routes.customer_routes import customer
from routes.category_routes import category
from routes.order_routes import order

from flask_mail import Mail

import os

from sqlalchemy.orm import aliased


app = Flask(__name__, instance_path=os.path.abspath("instance"))
os.makedirs(app.instance_path, exist_ok=True)


app.config["SECRET_KEY"] = "my_secret_key_123"

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL",
    "sqlite:///ecommerce.db"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


app.config["UPLOAD_FOLDER"] = os.path.join(
    app.root_path,
    "static",
    "images"
)


app.config["MAIL_SERVER"] = "smtp.gmail.com"

app.config["MAIL_PORT"] = 587

app.config["MAIL_USE_TLS"] = True

app.config["MAIL_USE_SSL"] = False

app.config["MAIL_USERNAME"] = "fahadiqbal1505@gmail.com"

app.config["MAIL_PASSWORD"] = "kqockvxtwqstxalp"

app.config["MAIL_DEFAULT_SENDER"] = (
    "TechStore <fahadiqbal1505@gmail.com>"
)


mail = Mail(app)


db.init_app(app)
with app.app_context():
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.create_all()

app.register_blueprint(auth)

app.register_blueprint(admin)

app.register_blueprint(seller)

app.register_blueprint(product)

app.register_blueprint(category)

app.register_blueprint(customer)

app.register_blueprint(order)


def get_all_descendant_ids(category_obj):

    ids = [category_obj.id]

    for sub in category_obj.subcategories:

        ids.extend(
            get_all_descendant_ids(sub)
        )

    return ids


@app.context_processor
def inject_categories():

    ParentCategory = aliased(Category)

    categories = (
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

    banners = (
        HeroBanner.query
        .filter_by(
            is_active=True
        )
        .order_by(
            HeroBanner.id.desc()
        )
        .all()
    )

    cart = session.get(
        "cart",
        []
    )

    cart_count = sum(
        item.get(
            "quantity",
            0
        )
        for item in cart
    )

    return dict(
        categories=categories,
        banners=banners,
        cart_count=cart_count
    )


@app.route(
    "/newsletter/subscribe",
    methods=["POST"]
)
def newsletter_subscribe():

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    if not email:

        flash(
            "Please enter your email address.",
            "danger"
        )

        return redirect(
            request.referrer or url_for("home")
        )

    if "@" not in email or "." not in email:

        flash(
            "Please enter a valid email address.",
            "danger"
        )

        return redirect(
            request.referrer or url_for("home")
        )

    existing_subscriber = (
        NewsletterSubscriber.query
        .filter_by(
            email=email
        )
        .first()
    )

    if existing_subscriber:

        flash(
            "This email is already subscribed.",
            "warning"
        )

        return redirect(
            request.referrer or url_for("home")
        )

    subscriber = NewsletterSubscriber(
        email=email
    )

    db.session.add(
        subscriber
    )

    db.session.commit()

    flash(
        "You have successfully subscribed to our newsletter!",
        "success"
    )

    return redirect(
        request.referrer or url_for("home")
    )


@app.route("/")
@app.route("/home")
def home():

    category_id = request.args.get(
        "category_id",
        type=int
    )

    search = request.args.get(
        "search",
        ""
    ).strip()

    query = Product.query

    category_ids = None

    if category_id:

        selected = Category.query.get_or_404(
            category_id
        )

        category_ids = get_all_descendant_ids(
            selected
        )

        query = query.filter(
            Product.category_id.in_(
                category_ids
            )
        )

    if search:

        query = query.filter(
            Product.name.ilike(
                f"%{search}%"
            )
        )

    page = request.args.get(
        "page",
        1,
        type=int
    )

    pagination = (
        query
        .order_by(
            Product.id.desc()
        )
        .paginate(
            page=page,
            per_page=12,
            error_out=False
        )
    )

    products = pagination.items

    if category_ids:

        trending_products = (
            Product.query
            .filter(
                Product.category_id.in_(
                    category_ids
                )
            )
            .order_by(
                Product.id.desc()
            )
            .limit(4)
            .all()
        )

    else:

        trending_products = (
            Product.query
            .order_by(
                Product.id.desc()
            )
            .limit(4)
            .all()
        )

    top_products = (
        Product.query
        .order_by(
            Product.price.desc()
        )
        .limit(4)
        .all()
    )

    return render_template(
        "index.html",
        products=products,
        trending_products=trending_products,
        top_products=top_products,
        selected_category=category_id,
        search=search,
        pagination=pagination
    )

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("home")
    )


if __name__ == "__main__":

    with app.app_context():

        os.makedirs(
            app.config["UPLOAD_FOLDER"],
            exist_ok=True
        )

        db.create_all()

    app.run(
        debug=True
    )