"""Builds the app. Each feature lives in its own file and is plugged in here."""
from flask import Flask, request
from flask_babel import Babel
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from .config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()
babel = Babel()


def _pick_language():
    from flask import current_app
    from flask_login import current_user

    if current_user and getattr(current_user, "is_authenticated", False) and current_user.language:
        if current_user.language in current_app.config["LANGUAGES"]:
            return current_user.language
    return request.accept_languages.best_match(current_app.config["LANGUAGES"]) or "en"


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db, render_as_batch=True)
    csrf.init_app(app)
    babel.init_app(app, locale_selector=_pick_language)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    from . import models  # noqa: F401  (registers the tables)
    from .auth import bp as auth_bp
    from .main import bp as main_bp
    from .seed import register_commands

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    register_commands(app)

    @app.context_processor
    def inject_helpers():
        from flask_babel import get_locale
        from .countries import country_name
        return {
            "country_name": country_name,
            "get_locale": get_locale,
            "app_name": app.config["APP_NAME"],
        }

    return app
