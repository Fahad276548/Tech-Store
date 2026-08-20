from flask_sqlalchemy import SQLAlchemy
from datetime import datetime


db = SQLAlchemy()


class User(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    dob = db.Column(
        db.Date,
        nullable=False
    )

    contact = db.Column(
        db.String(20),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        default="customer",
        nullable=False
    )

    is_blocked = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    is_deactivated = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    deactivation_reason = db.Column(
        db.Text,
        nullable=True
    )

    admin_permission = db.relationship(
        "AdminPermission",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    seller = db.relationship(
        "Seller",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )


class AdminPermission(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        unique=True,
        nullable=False
    )

    products = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    categories = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    orders = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    customers = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    banners = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    user = db.relationship(
        "User",
        back_populates="admin_permission"
    )


class Seller(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        unique=True,
        nullable=False
    )

    shop_name = db.Column(
        db.String(150),
        nullable=False
    )

    shop_description = db.Column(
        db.Text,
        nullable=True
    )

    seller_status = db.Column(
        db.String(20),
        default="active",
        nullable=False
    )

    suspension_reason = db.Column(
        db.Text,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    user = db.relationship(
        "User",
        back_populates="seller"
    )

    products = db.relationship(
        "Product",
        back_populates="seller",
        lazy=True,
        cascade="all, delete-orphan"
    )


class Category(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    parent_id = db.Column(
        db.Integer,
        db.ForeignKey("category.id"),
        nullable=True
    )

    parent = db.relationship(
        "Category",
        remote_side=[id],
        backref=db.backref(
            "subcategories",
            lazy=True
        )
    )

    products = db.relationship(
        "Product",
        back_populates="category",
        lazy=True
    )


class Product(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(150),
        nullable=False
    )

    price = db.Column(
        db.Float,
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    image = db.Column(
        db.String(255),
        nullable=True
    )

    stock = db.Column(
        db.Integer,
        default=0,
        nullable=False
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("category.id"),
        nullable=False
    )

    seller_id = db.Column(
        db.Integer,
        db.ForeignKey("seller.id"),
        nullable=True
    )

    category = db.relationship(
        "Category",
        back_populates="products"
    )

    seller = db.relationship(
        "Seller",
        back_populates="products"
    )

    images = db.relationship(
        "ProductImage",
        backref="product",
        lazy=True,
        cascade="all, delete-orphan"
    )

    reviews = db.relationship(
        "ProductReview",
        back_populates="product",
        lazy=True,
        cascade="all, delete-orphan"
    )


class ProductImage(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    image = db.Column(
        db.String(255),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )


class ProductReview(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    rating = db.Column(
        db.Integer,
        nullable=False
    )

    comment = db.Column(
        db.Text,
        nullable=False
    )

    parent_id = db.Column(
        db.Integer,
        db.ForeignKey("product_review.id"),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    product = db.relationship(
        "Product",
        back_populates="reviews"
    )

    user = db.relationship(
        "User",
        backref=db.backref(
            "product_reviews",
            lazy=True
        )
    )

    replies = db.relationship(
        "ProductReview",
        backref=db.backref(
            "parent",
            remote_side=[id]
        ),
        lazy=True
    )


class Order(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    order_number = db.Column(
        db.String(30),
        unique=True,
        nullable=False
    )

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    customer = db.relationship(
        "User",
        backref="orders"
    )

    phone = db.Column(
        db.String(20),
        nullable=False
    )

    address = db.Column(
        db.Text,
        nullable=False
    )

    city = db.Column(
        db.String(100),
        nullable=False
    )

    payment_method = db.Column(
        db.String(50),
        nullable=False
    )

    total_amount = db.Column(
        db.Float,
        nullable=False
    )

    status = db.Column(
        db.String(50),
        default="Pending",
        nullable=False
    )

    delivery_date = db.Column(
        db.Date,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    items = db.relationship(
        "OrderItem",
        backref="order",
        lazy=True,
        cascade="all, delete-orphan"
    )


class OrderItem(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("order.id"),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False
    )

    price = db.Column(
        db.Float,
        nullable=False
    )

    product = db.relationship(
        "Product"
    )


class HeroBanner(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    subtitle = db.Column(
        db.String(255),
        nullable=True
    )

    button_text = db.Column(
        db.String(100),
        nullable=True
    )

    button_link = db.Column(
        db.String(255),
        nullable=True
    )

    image = db.Column(
        db.String(255),
        nullable=False
    )

    is_active = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )


class NewsletterSubscriber(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    subscribed_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

class EmailOTP(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    email = db.Column(
        db.String(120),
        nullable=False,
        index=True
    )

    otp = db.Column(
        db.String(6),
        nullable=False
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    dob = db.Column(
        db.Date,
        nullable=False
    )

    city = db.Column(
        db.String(100),
        nullable=True
    )

    contact = db.Column(
        db.String(20),
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False
    )

    shop_name = db.Column(
        db.String(150),
        nullable=True
    )

    shop_description = db.Column(
        db.Text,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )