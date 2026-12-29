from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from enigme.i18n import TRANSLATIONS, get_translator
from enigme.services.admin_service import (
    add_group,
    build_admin_context,
    delete_group,
    delete_player,
    randomize_group,
    update_group,
    update_group_role,
    update_player_slot,
    update_settings,
)
from enigme.storage import load_data, save_data

admin_bp = Blueprint("admin", __name__)


def _current_lang() -> str:
    lang = session.get("lang", current_app.config.get("DEFAULT_LANG", "fr"))
    return lang if lang in TRANSLATIONS else "fr"


@admin_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    t = get_translator(_current_lang())
    if request.method == "POST":
        if request.form.get("password") == current_app.config["ADMIN_PASSWORD"]:
            session["is_admin"] = True
            return redirect(url_for("admin.admin"))
        flash(t("err_password"), "danger")
    return render_template("admin_login.html")


@admin_bp.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin.admin_login"))


@admin_bp.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("is_admin"):
        return redirect(url_for("admin.admin_login"))

    t = get_translator(_current_lang())
    data = load_data()

    if request.method == "POST":
        action = request.form.get("action")

        if action == "update_settings":
            update_settings(data, request.form)
            save_data(data)
            flash(t("save_settings_btn"), "success")

        elif action == "add_group":
            created, message = add_group(data, request.form)
            if created:
                save_data(data)
                flash(message, "success")

        elif action == "update_group":
            name = update_group(data, request.form)
            if name:
                save_data(data)
                flash(f"{name}", "success")

        elif action == "update_group_role":
            name = update_group_role(data, request.form)
            if name:
                save_data(data)
                flash(f"{name}", "info")

        elif action == "randomize_group":
            name = randomize_group(data, request.form)
            if name:
                save_data(data)
                flash(f"{name}", "info")

        elif action == "delete_group":
            name = delete_group(data, request.form)
            if name:
                save_data(data)
                flash(f"{name}", "warning")

        elif action == "update_player_slot":
            pseudo = update_player_slot(data, request.form)
            if pseudo:
                save_data(data)
                flash(f"{pseudo}", "success")

        elif action == "delete_player":
            pseudo = delete_player(data, request.form)
            if pseudo:
                save_data(data)
                flash(f"{pseudo}", "warning")

    return render_template("admin.html", **build_admin_context(data))
