"""
TeleSupport Hub — application entry point.

Run locally with:  python app.py
Run in production:  gunicorn app:app   (see Procfile / README)
"""
from datetime import datetime

from flask import Flask, jsonify, render_template, request

from config import get_config
from extensions import cors, csrf, db, jwt, login_manager, migrate

# CSS class lookups used by the badge() template helper.
STATUS_CLASSES = {
    "Open": "badge-status-open",
    "In Progress": "badge-status-progress",
    "Resolved": "badge-status-resolved",
    "Closed": "badge-status-closed",
}
PRIORITY_CLASSES = {
    "Low": "badge-priority-low",
    "Medium": "badge-priority-medium",
    "High": "badge-priority-high",
    "Critical": "badge-priority-critical",
}


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(config_object or get_config())

    # --- Initialise extensions -------------------------------------------
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    jwt.init_app(app)
    csrf.init_app(app)
    # CORS is scoped to the JSON API only.
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    # Importing models registers the tables and the Flask-Login user loader.
    with app.app_context():
        from models import Comment, Ticket, User  # noqa: F401

    register_blueprints(app)
    register_template_helpers(app)
    register_error_handlers(app)
    register_cli(app)
    return app


def register_blueprints(app):
    from routes.admin import admin_bp
    from routes.agent import agent_bp
    from routes.api import api_bp
    from routes.auth import auth_bp
    from routes.tickets import customer_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(agent_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)
    # The token-based API does not use the session CSRF token.
    csrf.exempt(api_bp)


def register_template_helpers(app):
    from markupsafe import Markup

    _ICONS = {
        "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
        "plus": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
        "inbox": '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
        "chart": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
        "ticket": '<path d="M3 7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v3a2 2 0 0 0 0 4v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-3a2 2 0 0 0 0-4z"/><line x1="13" y1="5" x2="13" y2="19"/>',
        "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
        "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
        "menu": '<line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>',
        "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
        "back": '<line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/>',
        "send": '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
        "check": '<polyline points="20 6 9 17 4 12"/>',
    }

    @app.template_global()
    def icon(name):
        path = _ICONS.get(name, "")
        return Markup(
            f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{path}</svg>'
        )

    @app.context_processor
    def inject_helpers():
        def status_badge(status):
            return STATUS_CLASSES.get(status, "badge-status-open")

        def priority_badge(priority):
            return PRIORITY_CLASSES.get(priority, "badge-priority-medium")

        return {
            "status_badge": status_badge,
            "priority_badge": priority_badge,
            "current_year": datetime.utcnow().year,
            "app_name": "TeleSupport Hub",
        }

    @app.template_filter("datetimeformat")
    def datetimeformat(value, fmt="%d %b %Y, %H:%M"):
        if value is None:
            return "—"
        return value.strftime(fmt)


def register_error_handlers(app):
    def wants_json():
        return request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json"

    @app.errorhandler(400)
    def bad_request(error):
        if wants_json():
            return jsonify({"error": "Bad request"}), 400
        return render_template("errors/error.html", code=400,
                               title="Bad request",
                               message="Something about that request wasn't right."), 400

    @app.errorhandler(401)
    def unauthorized(error):
        if wants_json():
            return jsonify({"error": "Unauthorized"}), 401
        return render_template("errors/error.html", code=401,
                               title="Sign in required",
                               message="You need to sign in to view this page."), 401

    @app.errorhandler(403)
    def forbidden(error):
        if wants_json():
            return jsonify({"error": "Forbidden"}), 403
        return render_template("errors/error.html", code=403,
                               title="No access",
                               message="Your account doesn't have access to this page."), 403

    @app.errorhandler(404)
    def not_found(error):
        if wants_json():
            return jsonify({"error": "Not found"}), 404
        return render_template("errors/error.html", code=404,
                               title="Page not found",
                               message="We couldn't find what you were looking for."), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        if wants_json():
            return jsonify({"error": "Server error"}), 500
        return render_template("errors/error.html", code=500,
                               title="Something went wrong",
                               message="An unexpected error occurred. Please try again."), 500


def register_cli(app):
    """Expose `flask init-db` for creating tables without running seed.py."""

    @app.cli.command("init-db")
    def init_db():
        with app.app_context():
            db.create_all()
        print("Database tables created.")


# Module-level app so `gunicorn app:app` and `python app.py` both work.
app = create_app()


if __name__ == "__main__":
    # create_all here is a convenience for first run; production should use
    # `flask db upgrade` (Flask-Migrate) against RDS.
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000, debug=app.config.get("DEBUG", False))
