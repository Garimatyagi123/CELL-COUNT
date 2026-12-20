from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from . import db
from .models import User, AuditLog
from .permissions import roles_required

bp = Blueprint("admin", __name__, url_prefix="/admin")
VALID_ROLES = {"admin", "dataset_admin", "researcher", "student"}

@bp.route("/")
@roles_required("admin")
def index():
    users = User.query.order_by(User.created_at.desc()).all()
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(50).all()
    counts = {role: User.query.filter_by(role=role).count() for role in sorted(VALID_ROLES)}
    return render_template("admin.html", users=users, logs=logs, counts=counts)

@bp.route("/create-user", methods=["POST"])
@roles_required("admin")
def create_user():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    role = request.form.get("role", "").strip()
    password = request.form.get("password", "")
    if role not in VALID_ROLES:
        abort(400)
    if not name or "@" not in email or len(password) < 12:
        flash("Provide valid details and a password of at least 12 characters.", "danger")
    elif User.query.filter_by(email=email).first():
        flash("Email already exists.", "danger")
    else:
        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        db.session.add(AuditLog(user_id=current_user.id, action="user_created", detail=f"{email} ({role})"))
        db.session.commit()
        flash("Account created successfully.", "success")
    return redirect(url_for("admin.index"))

@bp.route("/toggle/<int:user_id>", methods=["POST"])
@roles_required("admin")
def toggle(user_id):
    user = db.session.get(User, user_id)
    if not user:
        abort(404)
    if user.id == current_user.id:
        flash("You cannot deactivate your own account.", "danger")
    else:
        user.active = not user.active
        db.session.add(AuditLog(user_id=current_user.id, action="account_toggled", detail=f"{user.email}: active={user.active}"))
        db.session.commit()
        flash("Account status updated.", "success")
    return redirect(url_for("admin.index"))
