from flask import Flask, session

from enigme.config import Config
from enigme.i18n import TRANSLATIONS, get_translator
from enigme.routes import admin_bp, player_bp


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    @app.context_processor
    def inject_i18n():
        lang = session.get("lang", app.config.get("DEFAULT_LANG", "fr"))
        if lang not in TRANSLATIONS:
            lang = "fr"
        return {"current_lang": lang, "t": get_translator(lang)}

    app.register_blueprint(player_bp)
    app.register_blueprint(admin_bp)

    return app
