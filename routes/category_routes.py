from flask import (
    Blueprint,
    redirect,
    url_for,
    session
)

from models import (
    db,
    Category
)


category = Blueprint(
    "category",
    __name__
)


@category.route(
    "/create-categories"
)
def create_categories():

    if "user_id" not in session:

        return redirect(
            url_for(
                "admin.admin_login"
            )
        )


    user_role = session.get(
        "role"
    )


    if user_role == "super_admin":

        pass

    elif user_role == "admin":

        from models import User

        user = User.query.get(
            session["user_id"]
        )

        if not user:

            return "Access denied."


        if not user.admin_permission:

            return "Access denied."


        if not user.admin_permission.categories:

            return "Access denied."

    else:

        return "Access denied."


    category_tree = {

        "Clothing": {

            "Shirts": [
                "Casual Shirts",
                "Old Money",
                "Drop Shoulder",
                "Full Sleeve",
                "Half Sleeve",
                "Formal Shirts",
                "Oxford Shirts",
                "Denim Shirts",
                "Printed Shirts",
                "Linen Shirts",
                "Polo Shirts"
            ],

            "Pants": [
                "Jeans",
                "Baggy Jeans",
                "Straight Fit",
                "Slim Fit",
                "Wide Leg",
                "Cargo Pants",
                "Chino Pants",
                "Formal Pants",
                "Track Pants",
                "Sweatpants"
            ],

            "Shoes": [
                "Sneakers",
                "Loafers",
                "Sandals",
                "Slippers",
                "Formal Shoes",
                "Casual Shoes",
                "Boots",
                "Running Shoes",
                "Sports Shoes",
                "Slides"
            ]

        },


        "Electronics": {

            "Phones": [
                "iPhone",
                "Samsung",
                "Xiaomi",
                "OnePlus",
                "Oppo",
                "Vivo",
                "Google Pixel"
            ],

            "Laptops": [
                "HP",
                "Dell",
                "Lenovo",
                "MacBook",
                "ASUS",
                "Acer",
                "MSI"
            ],

            "Accessories": [
                "Headphones",
                "Earbuds",
                "Chargers",
                "Cables",
                "Power Banks",
                "Phone Cases",
                "Keyboards",
                "Mouse",
                "Laptop Bags"
            ]

        }

    }


    def get_or_create(
        name,
        parent_id=None
    ):

        existing = Category.query.filter_by(
            name=name
        ).first()


        if existing:

            return existing


        new_category = Category(

            name=name,

            parent_id=parent_id

        )


        db.session.add(
            new_category
        )

        db.session.flush()


        return new_category


    for top_name, main_categories in category_tree.items():

        top_category = get_or_create(
            top_name
        )


        for main_name, sub_names in main_categories.items():

            main_category = get_or_create(

                main_name,

                parent_id=top_category.id

            )


            for sub_name in sub_names:

                get_or_create(

                    sub_name,

                    parent_id=main_category.id

                )


    db.session.commit()


    return "Categories created successfully."