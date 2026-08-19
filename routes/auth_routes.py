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

from flask_mail import Message

from datetime import datetime, timedelta
import random

from models import (
    db,
    User,
    AdminPermission,
    EmailOTP
)


auth = Blueprint(
    "auth",
    __name__
)


def send_otp_email(email, otp):

    message = Message(
        subject="TechStore Email Verification OTP",
        sender=current_app.config["MAIL_DEFAULT_SENDER"],
        recipients=[email]
    )

    message.body = (
        "TechStore Email Verification\n\n"
        f"Your OTP is: {otp}\n\n"
        "This OTP will expire in 5 minutes.\n\n"
        "If you did not request this OTP, please ignore this email.\n\n"
        "TechStore"
    )

    mail = current_app.extensions.get("mail")

    if mail is None:
        raise RuntimeError("Mail extension is not initialized.")

    mail.send(message)


@auth.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if session.get("role"):

        return redirect(
            url_for(
                "customer.customer_dashboard"
            )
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

        password = request.form.get(
            "password",
            ""
        ).strip()

        city = request.form.get(
            "city",
            ""
        ).strip()

        if not name or not dob or not contact or not email or not password or not city:

            return render_template(
                "register.html",
                error="All fields are required."
            )

        try:

            dob_date = datetime.strptime(
                dob,
                "%Y-%m-%d"
            ).date()

        except ValueError:

            return render_template(
                "register.html",
                error="Invalid date of birth."
            )

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            return render_template(
                "register.html",
                error="This email is already registered."
            )

        otp = str(
            random.randint(
                100000,
                999999
            )
        )

        EmailOTP.query.filter_by(
            email=email
        ).delete(
            synchronize_session=False
        )

        otp_record = EmailOTP(
            email=email,
            otp=otp,
            name=name,
            dob=dob_date,
            contact=contact,
            password=password,
            role="customer",
            city=city,
            expires_at=(
                datetime.utcnow()
                +
                timedelta(minutes=5)
            )
        )

        db.session.add(
            otp_record
        )

        db.session.commit()

        try:

            send_otp_email(
                email,
                otp
            )

        except Exception as e:

            print(
                "Customer OTP Email Error:",
                e
            )

            db.session.delete(
                otp_record
            )

            db.session.commit()

            return render_template(
                "register.html",
                error="Unable to send OTP email. Please check your email configuration."
            )

        session["otp_email"] = email
        session["otp_role"] = "customer"

        return redirect(
            url_for(
                "auth.verify_otp"
            )
        )

    return render_template(
        "register.html"
    )


@auth.route(
    "/verify-otp",
    methods=["GET", "POST"]
)
def verify_otp():

    email = session.get(
        "otp_email"
    )

    role = session.get(
        "otp_role"
    )

    if not email or not role:

        return redirect(
            url_for(
                "auth.register"
            )
        )

    otp_record = (
        EmailOTP.query
        .filter_by(
            email=email,
            role=role
        )
        .order_by(
            EmailOTP.id.desc()
        )
        .first()
    )

    if not otp_record:

        session.pop(
            "otp_email",
            None
        )

        session.pop(
            "otp_role",
            None
        )

        return redirect(
            url_for(
                "auth.register"
            )
        )

    if request.method == "POST":

        entered_otp = request.form.get(
            "otp",
            ""
        ).strip()

        if datetime.utcnow() > otp_record.expires_at:

            return render_template(
                "verify_otp.html",
                error="OTP has expired. Please request a new OTP."
            )

        if entered_otp != otp_record.otp:

            return render_template(
                "verify_otp.html",
                error="Invalid OTP. Please try again."
            )

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            return render_template(
                "verify_otp.html",
                error="This email is already registered."
            )

        new_user = User(
            name=otp_record.name,
            dob=otp_record.dob,
            contact=otp_record.contact,
            email=otp_record.email,
            password=otp_record.password,
            role=otp_record.role
        )

        db.session.add(
            new_user
        )

        db.session.delete(
            otp_record
        )

        db.session.commit()

        session.pop(
            "otp_email",
            None
        )

        session.pop(
            "otp_role",
            None
        )

        flash(
            "Email verified and account created successfully.",
            "success"
        )

        return redirect(
            url_for(
                "auth.login"
            )
        )

    return render_template(
        "verify_otp.html"
    )


@auth.route(
    "/resend-otp",
    methods=["POST"]
)
def resend_otp():

    email = session.get(
        "otp_email"
    )

    role = session.get(
        "otp_role"
    )

    if not email or not role:

        return redirect(
            url_for(
                "auth.register"
            )
        )

    otp_record = (
        EmailOTP.query
        .filter_by(
            email=email,
            role=role
        )
        .order_by(
            EmailOTP.id.desc()
        )
        .first()
    )

    if not otp_record:

        return redirect(
            url_for(
                "auth.register"
            )
        )

    otp = str(
        random.randint(
            100000,
            999999
        )
    )

    otp_record.otp = otp

    otp_record.expires_at = (
        datetime.utcnow()
        +
        timedelta(minutes=5)
    )

    db.session.commit()

    try:

        send_otp_email(
            email,
            otp
        )

    except Exception as e:

        print(
            "Customer OTP Resend Error:",
            e
        )

        return render_template(
            "verify_otp.html",
            error="Unable to resend OTP. Please check your email configuration."
        )

    return render_template(
        "verify_otp.html",
        success="A new OTP has been sent to your email."
    )


@auth.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if session.get("role"):

        return """
        <script>
            alert("Please logout first before logging into another account.");
            window.history.back();
        </script>
        """

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        user = User.query.filter_by(
            email=email
        ).first()

        if not user:

            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        if user.password != password:

            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        if user.is_blocked:

            return render_template(
                "login.html",
                error="Your account has been blocked."
            )

        if user.is_deactivated:

            return render_template(
                "login.html",
                error="Your account has been deactivated."
            )

        session["user_id"] = user.id

        session["user_name"] = user.name

        session["role"] = user.role

        if user.role in [
            "admin",
            "super_admin"
        ]:

            if user.role == "admin":

                if not user.admin_permission:

                    permission = AdminPermission(
                        user_id=user.id
                    )

                    db.session.add(
                        permission
                    )

                    db.session.commit()

            return redirect(
                url_for(
                    "admin.admin_dashboard"
                )
            )

        return redirect(
            url_for(
                "customer.customer_dashboard"
            )
        )

    return render_template(
        "login.html"
    )


@auth.route(
    "/logout"
)
def logout():

    session.clear()

    return redirect(
        url_for(
            "home"
        )
    )