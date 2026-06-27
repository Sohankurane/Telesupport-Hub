"""
JSON API secured with JWT (flask-jwt-extended).

The browser-facing portal uses server-side sessions (Flask-Login). This API
layer exists for programmatic / mobile clients: callers POST credentials to
/api/auth/login, receive a bearer token, and send it as
``Authorization: Bearer <token>`` on subsequent requests.
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)

from models.ticket import Ticket
from models.user import ROLE_ADMIN, ROLE_AGENT, ROLE_CUSTOMER, User

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401
    if not user.is_active:
        return jsonify({"error": "Account deactivated"}), 403

    token = create_access_token(
        identity=str(user.id), additional_claims={"role": user.role}
    )
    return jsonify({"access_token": token, "user": user.to_dict()})


@api_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user = User.query.get(int(get_jwt_identity()))
    if user is None:
        return jsonify({"error": "Not found"}), 404
    return jsonify(user.to_dict())


@api_bp.route("/tickets", methods=["GET"])
@jwt_required()
def list_tickets():
    """Return tickets scoped to the caller's role."""
    user = User.query.get(int(get_jwt_identity()))
    if user is None:
        return jsonify({"error": "Not found"}), 404

    if user.role == ROLE_ADMIN:
        rows = Ticket.query.order_by(Ticket.created_at.desc()).all()
    elif user.role == ROLE_AGENT:
        rows = (
            Ticket.query.filter_by(agent_id=user.id)
            .order_by(Ticket.created_at.desc())
            .all()
        )
    else:  # customer
        rows = (
            Ticket.query.filter_by(customer_id=user.id)
            .order_by(Ticket.created_at.desc())
            .all()
        )
    return jsonify({"count": len(rows), "tickets": [t.to_dict() for t in rows]})


@api_bp.route("/tickets/<ticket_ref>", methods=["GET"])
@jwt_required()
def get_ticket(ticket_ref):
    user = User.query.get(int(get_jwt_identity()))
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        return jsonify({"error": "Ticket not found"}), 404

    # Enforce visibility rules.
    if user.role == ROLE_CUSTOMER and ticket.customer_id != user.id:
        return jsonify({"error": "Forbidden"}), 403
    if user.role == ROLE_AGENT and ticket.agent_id != user.id:
        return jsonify({"error": "Forbidden"}), 403

    payload = ticket.to_dict()
    payload["comments"] = [
        c.to_dict()
        for c in ticket.comments
        if not (c.is_internal_note and user.role == ROLE_CUSTOMER)
    ]
    return jsonify(payload)


@api_bp.route("/stats", methods=["GET"])
@jwt_required()
def stats():
    """Admin-only analytics summary."""
    claims = get_jwt()
    if claims.get("role") != ROLE_ADMIN:
        return jsonify({"error": "Admin access required"}), 403
    return jsonify(
        {
            "total": Ticket.query.count(),
            "open": Ticket.query.filter_by(status="Open").count(),
            "in_progress": Ticket.query.filter_by(status="In Progress").count(),
            "resolved": Ticket.query.filter(
                Ticket.status.in_(["Resolved", "Closed"])
            ).count(),
        }
    )
