from flask import (
    Blueprint,
    render_template,
    session,
    redirect,
    url_for
)

from models import Order


order = Blueprint(
    "order",
    __name__
)


@order.route(
    "/track-order/<int:order_id>"
)
def track_order(order_id):

    if "user_id" not in session:

        return redirect(
            url_for("auth.login")
        )

    if session.get("role") != "customer":

        return "Access denied."


    order_data = Order.query.get_or_404(
        order_id
    )


    if order_data.customer_id != session["user_id"]:

        return "Access Denied"


    return render_template(

        "track_order.html",

        order=order_data

    )


@order.route(
    "/my-orders"
)
def my_orders():

    if "user_id" not in session:

        return redirect(
            url_for("auth.login")
        )


    if session.get("role") != "customer":

        return "Access denied."


    orders = Order.query.filter_by(

        customer_id=session["user_id"]

    ).order_by(

        Order.created_at.desc()

    ).all()


    return render_template(

        "my_orders.html",

        orders=orders

    )