from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from enigme.extensions import get_local_ip
from enigme.i18n import TRANSLATIONS, get_translator
from enigme.services.game_service import (
    build_game_context,
    check_final_code,
    check_main_solution,
    pick_random_group,
    preview_intergroup_decryption,
    preview_main_decryption,
)
from enigme.storage import load_data, save_data

player_bp = Blueprint("player", __name__)


def _current_lang() -> str:
    lang = session.get("lang", current_app.config.get("DEFAULT_LANG", "fr"))
    return lang if lang in TRANSLATIONS else "fr"


@player_bp.route("/set-lang/<lang>")
def set_lang(lang: str):
    if lang in TRANSLATIONS:
        session["lang"] = lang
    return redirect(request.referrer or url_for("player.index"))


@player_bp.route("/", methods=["GET", "POST"])
def index():
    t = get_translator(_current_lang())
    data = load_data()
    local_ip = get_local_ip()
    server_url = f"http://{local_ip}:{current_app.config['PORT']}"

    if request.method == "POST":
        pseudo = request.form.get("pseudo", "").strip()
        if not pseudo:
            flash(t("err_pseudo"), "danger")
        else:
            group = pick_random_group(data)
            if not group:
                flash(t("err_no_group"), "danger")
            else:
                data["players"][pseudo] = group
                save_data(data)
                session["pseudo"] = pseudo
                session["group"] = group
                flash(t("assigned_group", group=group), "info")
                return redirect(url_for("player.game"))

    return render_template("index.html", groups=data["groups"], server_url=server_url)


@player_bp.route("/game", methods=["GET", "POST"])
def game():
    if "pseudo" not in session or "group" not in session:
        return redirect(url_for("player.index"))

    t = get_translator(_current_lang())
    data = load_data()
    pseudo = session["pseudo"]
    group_name = session["group"]

    if pseudo not in data["players"] or group_name not in data["groups"]:
        session.clear()
        flash(t("removed_notice"), "warning")
        return redirect(url_for("player.index"))

    group_name = data["players"][pseudo]
    session["group"] = group_name

    ctx = build_game_context(data, pseudo, group_name)
    decrypted_preview = None
    decrypted_final_preview = None
    decrypted_code_preview = None
    entered_keyword = ""
    entered_perm = ""
    feedback = None

    if request.method == "POST":
        action = request.form.get("action", "submit_solution")
        entered_keyword = request.form.get("keyword_input", "").strip()
        entered_perm = request.form.get("perm_input", "").strip()

        if action == "preview_decrypt":
            if not ctx["can_decrypt_main"]:
                flash(t("warn_decrypt_role"), "warning")
            else:
                decrypted_preview = preview_main_decryption(
                    ctx["encrypted_text"], entered_keyword, entered_perm
                )
                feedback = ("info", t("info_preview_main"))

        elif action == "submit_solution":
            if not ctx["can_decrypt_main"]:
                flash(t("warn_submit_role"), "warning")
            elif check_main_solution(
                request.form.get("solution", ""),
                ctx["group_info"]["main_solution"],
            ):
                data["groups"][group_name]["solved"] = True
                save_data(data)
                ctx = build_game_context(data, pseudo, group_name)
                feedback = ("success", t("ok_main_solved"))
            else:
                feedback = ("danger", t("err_main_wrong"))

        elif action == "preview_code":
            if not ctx["can_decrypt_intergroup"]:
                flash(t("warn_intergroup_role"), "warning")
            else:
                decrypted_final_preview, decrypted_code_preview = preview_intergroup_decryption(
                    ctx["encrypted_final_enigma"],
                    ctx["encrypted_code_6"],
                    entered_keyword,
                    entered_perm,
                )
                feedback = ("info", t("info_preview_code"))

        elif action == "submit_code":
            if not ctx["can_decrypt_intergroup"]:
                flash(t("warn_intergroup_role"), "warning")
            elif check_final_code(request.form.get("code_guess", ""), ctx["hidden_word"]):
                data["final_solved"] = True
                save_data(data)
                ctx["final_solved"] = True
                feedback = ("success", t("ok_final_solved", code=ctx["hidden_word"]))
            else:
                feedback = ("danger", t("err_code_wrong"))

    ctx.pop("hidden_word", None)
    return render_template(
        "game.html",
        **ctx,
        decrypted_preview=decrypted_preview,
        decrypted_final_preview=decrypted_final_preview,
        decrypted_code_preview=decrypted_code_preview,
        entered_keyword=entered_keyword,
        entered_perm=entered_perm,
        feedback=feedback,
    )


@player_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("player.index"))
