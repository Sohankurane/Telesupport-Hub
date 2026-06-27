"""Comment model: the conversation / resolution-notes thread on a ticket."""
from datetime import datetime

from extensions import db


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    message = db.Column(db.Text, nullable=False)
    # Flags an agent/admin resolution note vs. a normal message.
    is_internal_note = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    ticket = db.relationship("Ticket", back_populates="comments")
    author = db.relationship("User", back_populates="comments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ticket_id": self.ticket_id,
            "user_id": self.user_id,
            "author": self.author.name if self.author else None,
            "author_role": self.author.role if self.author else None,
            "message": self.message,
            "is_internal_note": self.is_internal_note,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Comment ticket={self.ticket_id} by={self.user_id}>"
