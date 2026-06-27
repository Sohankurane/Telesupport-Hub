"""Customer portal routes: open tickets, track status, comment."""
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
from models.ticket import CATEGORIES, PRIORITIES, Ticket
from routes import role_required
from models.user import ROLE_CUSTOMER

customer_bp = Blueprint("customer", __name__, url_prefix="/customer")


@customer_bp.route("/dashboard")
@role_required(ROLE_CUSTOMER)
def dashboard():
    tickets = (
        Ticket.query.filter_by(customer_id=current_user.id)
        .order_by(Ticket.created_at.desc())
        .all()
    )
    stats = {
        "total": len(tickets),
        "open": sum(1 for t in tickets if t.status == "Open"),
        "in_progress": sum(1 for t in tickets if t.status == "In Progress"),
        "resolved": sum(1 for t in tickets if t.status in ("Resolved", "Closed")),
    }
    return render_template("customer/dashboard.html", tickets=tickets, stats=stats)


@customer_bp.route("/tickets/new", methods=["GET", "POST"])
@role_required(ROLE_CUSTOMER)
def submit_ticket():
    form = {"title": "", "category": "General", "priority": "Medium", "description": ""}
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        category = request.form.get("category") or "General"
        priority = request.form.get("priority") or "Medium"
        description = (request.form.get("description") or "").strip()
        form = {
            "title": title,
            "category": category,
            "priority": priority,
            "description": description,
        }

        errors = []
        if len(title) < 5:
            errors.append("Title must be at least 5 characters.")
        if len(description) < 10:
            errors.append("Please describe the issue in a little more detail.")
        if category not in CATEGORIES:
            errors.append("Choose a valid category.")
        if priority not in PRIORITIES:
            errors.append("Choose a valid priority.")

        if errors:
            for message in errors:
                flash(message, "error")
            return render_template(
                "customer/submit_ticket.html",
                form=form,
                categories=CATEGORIES,
                priorities=PRIORITIES,
            ), 400

        ticket = Ticket(
            ticket_id=Ticket.generate_ticket_id(),
            title=title,
            description=description,
            category=category,
            priority=priority,
            status="Open",
            customer_id=current_user.id,
        )
        db.session.add(ticket)
        db.session.commit()
        flash(f"Ticket {ticket.ticket_id} created. We'll be in touch shortly.", "success")
        return redirect(url_for("customer.ticket_detail", ticket_ref=ticket.ticket_id))

    return render_template(
        "customer/submit_ticket.html",
        form=form,
        categories=CATEGORIES,
        priorities=PRIORITIES,
    )


@customer_bp.route("/tickets/<ticket_ref>", methods=["GET", "POST"])
@role_required(ROLE_CUSTOMER)
def ticket_detail(ticket_ref):
    ticket = Ticket.query.filter_by(ticket_id=ticket_ref).first()
    if ticket is None:
        abort(404)
    # Customers may only see their own tickets.
    if ticket.customer_id != current_user.id:
        abort(403)

    if request.method == "POST":
        message = (request.form.get("message") or "").strip()
        if not message:
            flash("Write a message before sending.", "error")
        else:
            comment = Comment(
                ticket_id=ticket.id, user_id=current_user.id, message=message
            )
            db.session.add(comment)
            db.session.commit()
            flash("Message added to the ticket.", "success")
        return redirect(url_for("customer.ticket_detail", ticket_ref=ticket_ref))

    # Customers do not see internal agent notes.
    visible_comments = [c for c in ticket.comments if not c.is_internal_note]
    return render_template(
        "customer/ticket_detail.html", ticket=ticket, comments=visible_comments
    )
