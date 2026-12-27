import os
import secrets
from flask import Flask, abort, flash, redirect, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_login import LoginManager
from dotenv import load_dotenv
from .extensions import db
from .models import User

load_dotenv()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    prod = bool(os.getenv("RENDER"))
    key = os.getenv("SECRET_KEY")
    if prod and not key:
        raise RuntimeError("Set SECRET_KEY")
    url = os.getenv("DATABASE_URL", "sqlite:///resume_analyzer.db")
    for old in ("postgres://", "postgresql://"):
        if url.startswith(old):
            url = "postgresql+psycopg://" + url[len(old):]
    app.config.update(SECRET_KEY=key or "dev-only-change-me", SQLALCHEMY_DATABASE_URI=url,
                      SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
                      SESSION_COOKIE_SECURE=prod, SESSION_COOKIE_SAMESITE="Lax")
    app.wsgi_app = ProxyFix(app.wsgi_app)

    @app.before_request
    def csrf_protect():
        if request.method == "POST" and not secrets.compare_digest(
                request.form.get("csrf_token", "").encode(), session.get("csrf", "").encode() or b"-"):
            abort(400, "Session expired. Refresh the page and try again.")

    @app.context_processor
    def csrf_context():
        return {"csrf_token": lambda: session.setdefault("csrf", secrets.token_hex(16))}

    @app.errorhandler(413)
    def too_large(_):
        flash("File is too large.", "error")
        return redirect(url_for("main.analyze"))

    app.add_url_rule("/healthz", "healthz", lambda: "ok")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_CONTENT_LENGTH_MB", "5")) * 1024 * 1024
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from .auth import auth_bp
    from .main import main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    with app.app_context():
        db.create_all()
        from sqlalchemy import inspect, text
        q = db.engine.dialect.identifier_preparer.quote
        for table, col, ddl in (("user", "role", "VARCHAR(20) NOT NULL DEFAULT 'user'"), ("analysis", "details", "TEXT")):
            if col not in [c["name"] for c in inspect(db.engine).get_columns(table)]:
                db.session.execute(text(f"ALTER TABLE {q(table)} ADD COLUMN {col} {ddl}"))
                db.session.commit()

    return app
