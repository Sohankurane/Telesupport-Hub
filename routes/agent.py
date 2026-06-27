"""Agent routes: work the queue, update status, leave resolution notes."""
from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from extensions import db
from models.comment import Comment
from models.ticket import (
    CATEGORIES,
    PRIORITIES,
    STATUSES,
    Ticket,
)
from models.user import ROLE_AGENT
from routes import role_required

agent_bp = Blueprint("agent", __name__, url_prefix="/agent")


@agent_bp.route("/dashboard")
@role_required(ROLE_AGENT)
def dashboard():
    # Read filters from the query string so they survive bookmarking / sharing.
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    priority = request.args.get("priority", "")
    search = (request.args.get("q") or "").strip()

    query = Ticket.query.filter_by(agent_id=current_user.id)
    if status in STATUSES:
        query = query.filter_by(status=status)
    if category in CATEGORIES:
        query = query.filter_by(category=category)
    if priority in PRIORITIES:
        query = query.filter_by(priority=priority)

    tickets = query.order_by(Ticket.created_at.desc()).all()

    # Free-text search across reference, title and customer name. Done in
    # Python so the same logic works identically on SQLite and PostgreSQL.
    if search:
        needle = search.lower()
        tickets = [
            t
            for t in tickets
            if needle in t.ticket_id.lower()
            or needle in t.title.lower()
            or (t.customer and needle in t.customer.name.lower())
        ]

    stats = {
        "assigned": Ticket.query.filter_by(agent_id=current_user.id).count(),
        "open": Ticket.query.filter_by(agent_id=current_user.id, status="Open").count(),
        "in_progress": Ticket.query.filter_by(
            agent_id=current_user.id, status="In Progress"
        ).count(),
        "resolved": Ticket.query.filter(
            Ticket.agent_id == current_user.id,
            Ticket.status.in_(["Resolved", "Closed"]),
        ).count(),
    }

    return render_template(
        "agent/dashboard.html",
        tickets=tickets,
        stats=stats,
        statuses=STATUSES,
        categories=CATEGORIES,
        priorities=PRIORITIES,
        filters={"status": status, "category": category, "priority": priority, "q": search},
    )


@agent_bp.route("/tickets/<ticket_ref>")
@role_required(ROLE_AGENT)
def ticket_detail(ticket_ref):
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        abort(404)
    if ticket.agent_id != current_user.id:
        abort(403)
    return render_template(
        "agent/ticket_detail.html",
        ticket=ticket,
        statuses=STATUSES,
        priorities=PRIORITIES,
    )


@agent_bp.route("/tickets/<ticket_ref>/update", methods=["POST"])
@role_required(ROLE_AGENT)
def update_ticket(ticket_ref):
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        abort(404)
    if ticket.agent_id != current_user.id:
        abort(403)

    new_status = request.form.get("status")
    new_priority = request.form.get("priority")
    if new_status in STATUSES:
        ticket.set_status(new_status)
    if new_priority in PRIORITIES:
        ticket.priority = new_priority
    db.session.commit()
    flash("Ticket updated.", "success")
    return redirect(url_for("agent.ticket_detail", ticket_ref=ticket_ref))


@agent_bp.route("/tickets/<ticket_ref>/note", methods=["POST"])
@role_required(ROLE_AGENT)
def add_note(ticket_ref):
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        abort(404)
    if ticket.agent_id != current_user.id:
        abort(403)

    message = (request.form.get("message") or "").strip()
    is_internal = request.form.get("internal") == "on"
    if not message:
        flash("Write a note before saving.", "error")
    else:
        note = Comment(
            ticket_id=ticket.id,
            user_id=current_user.id,
            message=message,
            is_internal_note=is_internal,
        )
        db.session.add(note)
        db.session.commit()
        flash("Note added." if is_internal else "Reply sent to customer.", "success")
    return redirect(url_for("agent.ticket_detail", ticket_ref=ticket_ref))
