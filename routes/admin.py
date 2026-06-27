"""Admin routes: analytics, full ticket CRUD, assignment and user management."""
from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import func

from extensions import db
from models.comment import Comment
from models.ticket import (
    CATEGORIES,
    PRIORITIES,
    STATUSES,
    Ticket,
)
from models.user import ROLE_ADMIN, ROLE_AGENT, ROLE_CUSTOMER, User
from routes import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ---------------------------------------------------------------------------
# Dashboard / analytics
# ---------------------------------------------------------------------------
@admin_bp.route("/dashboard")
@role_required(ROLE_ADMIN)
def dashboard():
    total = Ticket.query.count()
    open_count = Ticket.query.filter_by(status="Open").count()
    in_progress = Ticket.query.filter_by(status="In Progress").count()
    resolved = Ticket.query.filter(Ticket.status.in_(["Resolved", "Closed"])).count()

    stats = {
        "total": total,
        "open": open_count,
        "in_progress": in_progress,
        "resolved": resolved,
        "agents": User.query.filter_by(role=ROLE_AGENT).count(),
        "customers": User.query.filter_by(role=ROLE_CUSTOMER).count(),
    }

    # Breakdown by category for the analytics panel.
    category_rows = (
        db.session.query(Ticket.category, func.count(Ticket.id))
        .group_by(Ticket.category)
        .all()
    )
    category_breakdown = {cat: 0 for cat in CATEGORIES}
    for cat, count in category_rows:
        category_breakdown[cat] = count

    priority_rows = (
        db.session.query(Ticket.priority, func.count(Ticket.id))
        .group_by(Ticket.priority)
        .all()
    )
    priority_breakdown = {p: 0 for p in PRIORITIES}
    for pri, count in priority_rows:
        priority_breakdown[pri] = count

    recent = Ticket.query.order_by(Ticket.created_at.desc()).limit(8).all()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        category_breakdown=category_breakdown,
        priority_breakdown=priority_breakdown,
        recent=recent,
    )


# ---------------------------------------------------------------------------
# Tickets — list, view/edit, assign, delete
# ---------------------------------------------------------------------------
@admin_bp.route("/tickets")
@role_required(ROLE_ADMIN)
def tickets():
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    priority = request.args.get("priority", "")
    search = (request.args.get("q") or "").strip()

    query = Ticket.query
    if status in STATUSES:
        query = query.filter_by(status=status)
    if category in CATEGORIES:
        query = query.filter_by(category=category)
    if priority in PRIORITIES:
        query = query.filter_by(priority=priority)
    rows = query.order_by(Ticket.created_at.desc()).all()

    if search:
        needle = search.lower()
        rows = [
            t
            for t in rows
            if needle in t.ticket_id.lower()
            or needle in t.title.lower()
            or (t.customer and needle in t.customer.name.lower())
        ]

    agents = User.query.filter_by(role=ROLE_AGENT, is_active=True).order_by(User.name).all()
    return render_template(
        "admin/tickets.html",
        tickets=rows,
        agents=agents,
        statuses=STATUSES,
        categories=CATEGORIES,
        priorities=PRIORITIES,
        filters={"status": status, "category": category, "priority": priority, "q": search},
    )


@admin_bp.route("/tickets/<ticket_ref>")
@role_required(ROLE_ADMIN)
def ticket_detail(ticket_ref):
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        abort(404)
    agents = User.query.filter_by(role=ROLE_AGENT, is_active=True).order_by(User.name).all()
    return render_template(
        "admin/ticket_detail.html",
        ticket=ticket,
        agents=agents,
        statuses=STATUSES,
        priorities=PRIORITIES,
        categories=CATEGORIES,
    )


@admin_bp.route("/tickets/<ticket_ref>/update", methods=["POST"])
@role_required(ROLE_ADMIN)
def update_ticket(ticket_ref):
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        abort(404)

    title = (request.form.get("title") or ticket.title).strip()
    description = (request.form.get("description") or ticket.description).strip()
    category = request.form.get("category")
    priority = request.form.get("priority")
    status = request.form.get("status")
    agent_id = request.form.get("agent_id")

    if title:
        ticket.title = title
    if description:
        ticket.description = description
    if category in CATEGORIES:
        ticket.category = category
    if priority in PRIORITIES:
        ticket.priority = priority
    if status in STATUSES:
        ticket.set_status(status)

    # Assignment (empty string clears the assignment).
    if agent_id == "":
        ticket.agent_id = None
    elif agent_id:
        agent = db.session.get(User, int(agent_id))
        if agent and agent.role == ROLE_AGENT:
            ticket.agent_id = agent.id

    db.session.commit()
    flash(f"Ticket {ticket.ticket_id} saved.", "success")
    return redirect(url_for("admin.ticket_detail", ticket_ref=ticket_ref))


@admin_bp.route("/tickets/<ticket_ref>/assign", methods=["POST"])
@role_required(ROLE_ADMIN)
def assign_ticket(ticket_ref):
    """Quick-assign from the ticket list."""
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        abort(404)
    agent_id = request.form.get("agent_id")
    if agent_id == "":
        ticket.agent_id = None
        flash(f"{ticket.ticket_id} unassigned.", "success")
    else:
        agent = db.session.get(User, int(agent_id)) if agent_id else None
        if agent and agent.role == ROLE_AGENT:
            ticket.agent_id = agent.id
            if ticket.status == "Open":
                ticket.set_status("In Progress")
            flash(f"{ticket.ticket_id} assigned to {agent.name}.", "success")
        else:
            flash("That agent could not be found.", "error")
    db.session.commit()
    return redirect(request.referrer or url_for("admin.tickets"))


@admin_bp.route("/tickets/<ticket_ref>/delete", methods=["POST"])
@role_required(ROLE_ADMIN)
def delete_ticket(ticket_ref):
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        abort(404)
    ref = ticket.ticket_id
    db.session.delete(ticket)
    db.session.commit()
    flash(f"Ticket {ref} deleted.", "success")
    return redirect(url_for("admin.tickets"))


# ---------------------------------------------------------------------------
# Users — agents and customers
# ---------------------------------------------------------------------------
@admin_bp.route("/users")
@role_required(ROLE_ADMIN)
def users():
    agents = User.query.filter_by(role=ROLE_AGENT).order_by(User.name).all()
    customers = User.query.filter_by(role=ROLE_CUSTOMER).order_by(User.name).all()
    # Pre-compute assigned-ticket counts so the template stays logic-free.
    workload = {
        a.id: Ticket.query.filter(
            Ticket.agent_id == a.id, Ticket.status.in_(["Open", "In Progress"])
        ).count()
        for a in agents
    }
    return render_template(
        "admin/users.html", agents=agents, customers=customers, workload=workload
    )


@admin_bp.route("/users/create", methods=["POST"])
@role_required(ROLE_ADMIN)
def create_user():
    name = (request.form.get("name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    role = request.form.get("role") or ROLE_AGENT

    errors = []
    if len(name) < 2:
        errors.append("Enter a name.")
    if "@" not in email:
        errors.append("Enter a valid email.")
    if len(password) < 8:
        errors.append("Password must be at least 8 characters.")
    if role not in (ROLE_AGENT, ROLE_CUSTOMER):
        errors.append("Pick a valid role.")
    if User.query.filter_by(email=email).first():
        errors.append("That email is already in use.")

    if errors:
        for message in errors:
            flash(message, "error")
    else:
        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f"{role.title()} {name} created.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@role_required(ROLE_ADMIN)
def toggle_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    if user.role == ROLE_ADMIN:
        flash("Admin accounts cannot be deactivated here.", "error")
        return redirect(url_for("admin.users"))
    user.is_active = not user.is_active
    db.session.commit()
    state = "reactivated" if user.is_active else "deactivated"
    flash(f"{user.name} {state}.", "success")
    return redirect(url_for("admin.users"))
