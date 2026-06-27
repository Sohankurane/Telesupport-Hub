"""Models package.

Importing the models here means a single ``from models import ...`` pulls in
everything, and guarantees SQLAlchemy has registered every table before
``db.create_all()`` runs.
"""
from extensions import db, login_manager
from models.comment import Comment
from models.ticket import (
    CATEGORIES,
    PRIORITIES,
    STATUSES,
    Ticket,
)
from models.user import (
    ROLE_ADMIN,
    ROLE_AGENT,
    ROLE_CUSTOMER,
    ROLES,
    User,
)

__all__ = [
    "User",
    "Ticket",
    "Comment",
    "ROLE_ADMIN",
    "ROLE_AGENT",
    "ROLE_CUSTOMER",
    "ROLES",
    "CATEGORIES",
    "PRIORITIES",
    "STATUSES",
]


@login_manager.user_loader
def load_user(user_id: str):
    """Flask-Login callback: turn a stored user id back into a User object."""
    return db.session.get(User, int(user_id))
