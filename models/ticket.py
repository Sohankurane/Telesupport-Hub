"""Ticket model: the core support request record."""
from datetime import datetime

from extensions import db

# --- Enumerated values (kept as plain strings for portability) -----------
CATEGORIES = ("Billing", "Network", "Technical", "General")

PRIORITY_LOW = "Low"
PRIORITY_MEDIUM = "Medium"
PRIORITY_HIGH = "High"
PRIORITY_CRITICAL = "Critical"
PRIORITIES = (PRIORITY_LOW, PRIORITY_MEDIUM, PRIORITY_HIGH, PRIORITY_CRITICAL)

STATUS_OPEN = "Open"
STATUS_IN_PROGRESS = "In Progress"
STATUS_RESOLVED = "Resolved"
STATUS_CLOSED = "Closed"
STATUSES = (STATUS_OPEN, STATUS_IN_PROGRESS, STATUS_RESOLVED, STATUS_CLOSED)


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    # Human-friendly reference, e.g. TKT-2026-001
    ticket_id = db.Column(db.String(20), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(20), nullable=False, default="General")
    priority = db.Column(db.String(20), nullable=False, default=PRIORITY_MEDIUM)
    status = db.Column(db.String(20), nullable=False, default=STATUS_OPEN, index=True)

    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    resolved_at = db.Column(db.DateTime, nullable=True)

    customer = db.relationship(
        "User", back_populates="tickets_opened", foreign_keys=[customer_id]
    )
    agent = db.relationship(
        "User", back_populates="tickets_assigned", foreign_keys=[agent_id]
    )
    comments = db.relationship(
        "Comment",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="Comment.created_at",
    )

    # --- Ticket ID generation --------------------------------------------
    @staticmethod
    def generate_ticket_id() -> str:
        """Build the next sequential reference for the current year.

        Format: TKT-<year>-<zero-padded sequence>. The sequence restarts each
        calendar year and is derived from the highest existing number so it
        stays correct even if rows are deleted.
        """
        year = datetime.utcnow().year
        prefix = f"TKT-{year}-"
        last = (
            Ticket.query.filter(Ticket.ticket_id.like(f"{prefix}%"))
            .order_by(Ticket.ticket_id.desc())
            .first()
        )
        if last:
            try:
                seq = int(last.ticket_id.rsplit("-", 1)[1]) + 1
            except (ValueError, IndexError):
                seq = Ticket.query.count() + 1
        else:
            seq = 1
        return f"{prefix}{seq:03d}"

    # --- Status helpers ---------------------------------------------------
    def set_status(self, new_status: str) -> None:
        """Update status and stamp resolved_at when appropriate."""
        self.status = new_status
        if new_status in (STATUS_RESOLVED, STATUS_CLOSED):
            if self.resolved_at is None:
                self.resolved_at = datetime.utcnow()
        else:
            self.resolved_at = None

    @property
    def is_open(self) -> bool:
        return self.status in (STATUS_OPEN, STATUS_IN_PROGRESS)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ticket_id": self.ticket_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "customer": self.customer.name if self.customer else None,
            "customer_id": self.customer_id,
            "agent": self.agent.name if self.agent else None,
            "agent_id": self.agent_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }

    def __repr__(self) -> str:
        return f"<Ticket {self.ticket_id} [{self.status}]>"
