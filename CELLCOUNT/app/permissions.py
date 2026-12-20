from functools import wraps
from flask import abort
from flask_login import current_user, login_required

ROLES = ("admin", "dataset_admin", "researcher", "student")

def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.active or current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator

def can_view_experiment(experiment):
    return (
        current_user.role == "admin"
        or experiment.user_id == current_user.id
        or experiment.name.startswith("DEMO - ")
    )
