"""
Seed the database with realistic demo data.

Usage:
    python seed.py

This drops and recreates all tables, then inserts one admin, two agents, five
customers and a spread of tickets (with comments) across every status,
priority and category. Safe to re-run — it always rebuilds from a clean slate.
"""
from datetime import datetime, timedelta

from app import app
from extensions import db
from models.comment import Comment
from models.ticket import Ticket
from models.user import ROLE_ADMIN, ROLE_AGENT, ROLE_CUSTOMER, User


def run():
    with app.app_context():
        print("Dropping and recreating tables…")
        db.drop_all()
        db.create_all()

        # --- Users --------------------------------------------------------
        admin = User(name="Avery Stone", email="admin@telesupport.com", role=ROLE_ADMIN)
        admin.set_password("Admin@123")

        agents = [
            User(name="Priya Nair", email="priya@telesupport.com", role=ROLE_AGENT),
            User(name="Marcus Lee", email="marcus@telesupport.com", role=ROLE_AGENT),
        ]
        for a in agents:
            a.set_password("Agent@123")

        customers = [
            User(name="Jordan Wells", email="jordan@example.com", role=ROLE_CUSTOMER),
            User(name="Sofia Marek", email="sofia@example.com", role=ROLE_CUSTOMER),
            User(name="Daniel Okafor", email="daniel@example.com", role=ROLE_CUSTOMER),
            User(name="Hannah Cole", email="hannah@example.com", role=ROLE_CUSTOMER),
            User(name="Liam Patel", email="liam@example.com", role=ROLE_CUSTOMER),
        ]
        for c in customers:
            c.set_password("Customer@123")

        db.session.add(admin)
        db.session.add_all(agents + customers)
        db.session.commit()
        print(f"Created {2 + len(agents) + len(customers)} users.")

        # --- Tickets ------------------------------------------------------
        now = datetime.utcnow()
        year = now.year

        # (title, description, category, priority, status, customer_idx, agent_idx|None, age_days)
        blueprint = [
            ("No internet since this morning",
             "My connection dropped around 8am and hasn't come back. The router shows a red light on the internet indicator. I've already power-cycled it twice.",
             "Network", "Critical", "In Progress", 0, 0, 1),
            ("Double charged on last invoice",
             "My September invoice shows two line items for the same broadband plan. I was billed twice and would like a refund for the duplicate charge.",
             "Billing", "High", "Open", 1, None, 0),
            ("Slow speeds in the evening",
             "Every night between 7 and 10pm my speeds drop to about 5 Mbps despite paying for the 200 Mbps plan. During the day it's fine.",
             "Network", "Medium", "In Progress", 2, 1, 3),
            ("Can't log into my account portal",
             "The account portal keeps saying my password is wrong even after I reset it. I'm locked out and can't view my bills.",
             "Technical", "High", "Resolved", 3, 0, 5),
            ("Request to upgrade plan",
             "I'd like to move from the 100 Mbps plan to the 500 Mbps plan. What's the process and will there be an installation visit?",
             "General", "Low", "Closed", 4, 1, 9),
            ("Static on landline calls",
             "There's a persistent crackling noise on all my landline calls. It started about a week ago and affects both incoming and outgoing calls.",
             "Technical", "Medium", "Open", 0, None, 2),
            ("Overcharged for international roaming",
             "I was charged roaming fees for a country I never visited last month. The charges total around $80 and I'd like them reviewed.",
             "Billing", "High", "In Progress", 1, 0, 4),
            ("Fibre installation not completed",
             "The technician came out but left without finishing the fibre installation. There's still an open junction box on the wall and no service.",
             "Network", "Critical", "Open", 2, None, 1),
            ("How do I set up the mobile app?",
             "I just signed up and want to use the mobile app to track my usage. Where do I download it and how do I link my account?",
             "General", "Low", "Resolved", 3, 1, 6),
            ("Email service rejecting my password",
             "My hosted email keeps rejecting the password in my mail client, though webmail works fine. Started after the last maintenance window.",
             "Technical", "Medium", "Closed", 4, 0, 12),
        ]

        seq = 1
        tickets = []
        for (title, desc, cat, pri, status, cust_idx, agent_idx, age) in blueprint:
            created = now - timedelta(days=age, hours=seq)
            ticket = Ticket(
                ticket_id=f"TKT-{year}-{seq:03d}",
                title=title,
                description=desc,
                category=cat,
                priority=pri,
                status=status,
                customer_id=customers[cust_idx].id,
                agent_id=agents[agent_idx].id if agent_idx is not None else None,
                created_at=created,
                updated_at=created + timedelta(hours=4),
            )
            if status in ("Resolved", "Closed"):
                ticket.resolved_at = created + timedelta(days=1)
            tickets.append(ticket)
            seq += 1

        db.session.add_all(tickets)
        db.session.commit()
        print(f"Created {len(tickets)} tickets.")

        # --- Comments -----------------------------------------------------
        comments = [
            Comment(ticket_id=tickets[0].id, user_id=customers[0].id,
                    message="Still down as of 10am, please help — I work from home.",
                    created_at=tickets[0].created_at + timedelta(hours=1)),
            Comment(ticket_id=tickets[0].id, user_id=agents[0].id,
                    message="Thanks Jordan — I can see an outage affecting your area and our team is on it. ETA 2 hours.",
                    created_at=tickets[0].created_at + timedelta(hours=2)),
            Comment(ticket_id=tickets[0].id, user_id=agents[0].id,
                    message="Confirmed area outage, ticket linked to incident INC-4821.",
                    is_internal_note=True,
                    created_at=tickets[0].created_at + timedelta(hours=2, minutes=5)),
            Comment(ticket_id=tickets[2].id, user_id=agents[1].id,
                    message="I've scheduled a line test for this evening to capture the slowdown.",
                    created_at=tickets[2].created_at + timedelta(hours=3)),
            Comment(ticket_id=tickets[3].id, user_id=agents[0].id,
                    message="I've reset your portal access and forced a fresh password setup link to your email.",
                    created_at=tickets[3].created_at + timedelta(hours=2)),
            Comment(ticket_id=tickets[3].id, user_id=customers[3].id,
                    message="That worked, I'm back in. Thank you!",
                    created_at=tickets[3].created_at + timedelta(hours=5)),
            Comment(ticket_id=tickets[6].id, user_id=agents[0].id,
                    message="Roaming logs requested from billing — awaiting confirmation before refund.",
                    is_internal_note=True,
                    created_at=tickets[6].created_at + timedelta(hours=6)),
        ]
        db.session.add_all(comments)
        db.session.commit()
        print(f"Created {len(comments)} comments.")

        print("\nSeed complete. Sign in with:")
        print("  Admin     admin@telesupport.com    / Admin@123")
        print("  Agent     priya@telesupport.com    / Agent@123")
        print("  Customer  jordan@example.com       / Customer@123")


if __name__ == "__main__":
    run()
