"""Routes package: shared helpers used across the blueprints."""
from functools import wraps

from flask import abort, redirect, url_for
from flask_login import current_user

from models.user import ROLE_ADMIN, ROLE_AGENT, ROLE_CUSTOMER


def role_required(*roles):
    """Restrict a view to one or more roles.

    Anonymous users are sent to the login page (handled by Flask-Login's
    @login_required-style flow); authenticated users with the wrong role get a
    clean 403.
    """

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def dashboard_for(user):
    """Return the home endpoint name appropriate to a user's role."""
    return {
        ROLE_ADMIN: "admin.dashboard",
        ROLE_AGENT: "agent.dashboard",
        ROLE_CUSTOMER: "customer.dashboard",
    }.get(user.role, "auth.login")
