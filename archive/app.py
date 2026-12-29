import json
import os
import random
import socket
import string
import qrcode
from flask import Flask, flash, redirect, render_template, request, session, url_for
from crypto_utils import (
    decrypt_code_6,
    decrypt_enigma,
    deduplicate_keyword,
    encrypt_code_6,
    encrypt_enigma,
    generate_random_keyword,
    generate_random_permutation,
    normalize_code_6,
    normalize_text,
)
from i18n import TRANSLATIONS, get_translator

app = Flask(__name__)
app.secret_key = os.urandom(24)
ADMIN_PASSWORD = "admin"  # À changer avant la soirée
DATA_FILE = "data.json"
QR_PATH = os.path.join("static", "qr_code.png")


def current_lang():
    lang = session.get("lang", "fr")
    return lang if lang in TRANSLATIONS else "fr"


@app.context_processor
def inject_i18n():
    lang = current_lang()
    return {"current_lang": lang, "t": get_translator(lang)}


@app.route("/set-lang/<lang>")
def set_lang(lang):
    if lang in TRANSLATIONS:
        session["lang"] = lang
    return redirect(request.referrer or url_for("index"))


def get_local_ip():
    """Récupère l'adresse IP locale de la machine sur le réseau Wi-Fi."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def generate_qr(url):
    os.makedirs("static", exist_ok=True)
    img = qrcode.make(url)
    img.save(QR_PATH)


def load_data():
    if not os.path.exists(DATA_FILE):
        default_data = {
            "final_enigma": "Les trois reflets reunissent le coffre sous la cheminee.",
            "hidden_word": "SOLEIL",
            "code_6": "SOLEIL",
            "final_solved": False,
            "intergroup_enabled": True,
            "group_share_mode": "trio",  # "duo" | "trio" | "all"
            "groups": {
                "Les Renards": {
                    "riddle": "Je suis grand quand je suis jeune, et petit quand je suis vieux. Qui suis-je ? (BOUGIE)",
                    "main_enigma": "Le tresor est cache sous la table du salon derriere le vase bleu.",
                    "main_solution": "VASE BLEU",
                    "keyword": deduplicate_keyword("BOUGIE"),
                    "permutation": "3-1-5-2-6-4",
                    "solved": False,
                },
                "Les Hiboux": {
                    "riddle": "Je guide les marins dans la nuit sans jamais quitter la cote. (PHARE)",
                    "main_enigma": "La cle du coffre attend dans la boite a the de la cuisine.",
                    "main_solution": "BOITE A THE",
                    "keyword": deduplicate_keyword("PHARE"),
                    "permutation": "5-2-4-1-6-3",
                    "solved": False,
                },
                "Les Lynx": {
                    "riddle": "J'ouvre les portes sans faire de bruit et je suis souvent en metal. (CLAIR)",
                    "main_enigma": "Le dernier indice est colle sous le coussin du canape.",
                    "main_solution": "COUSSIN",
                    "keyword": deduplicate_keyword("CLAIR"),
                    "permutation": "2-4-1-5-3-6",
                    "solved": False,
                },
            },
            "players": {},
            "role_overrides": {},
            "group_role_overrides": {},
        }
        save_data(default_data)
        return default_data

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    fallback_enigma = data.get("main_enigma", "Le tresor est cache sous la table du salon.")
    fallback_solution = data.get("main_solution", "TRESOR")

    data.setdefault("final_enigma", "Les trois reflets reunissent le coffre.")
    hidden = normalize_code_6(data.get("hidden_word") or data.get("code_6") or "SOLEIL")
    data["hidden_word"] = hidden
    data["code_6"] = hidden
    data.setdefault("final_solved", False)

    data.setdefault("intergroup_enabled", True)
    data.setdefault("group_share_mode", "trio")
    data.setdefault("groups", {})
    data.setdefault("players", {})
    data.setdefault("role_overrides", {})
    data.setdefault("group_role_overrides", {})

    for grp in data["groups"].values():
        grp.setdefault("main_enigma", fallback_enigma)
        grp.setdefault("main_solution", fallback_solution)
        grp.setdefault("solved", False)

    return data


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def pick_random_group(data):
    """Assigne aléatoirement un groupe en équilibrant les effectifs."""
    groups = list(data.get("groups", {}).keys())
    if not groups:
        return None

    counts = {g: 0 for g in groups}
    for assigned_group in data.get("players", {}).values():
        if assigned_group in counts:
            counts[assigned_group] += 1

    min_count = min(counts.values())
    least_populated = [g for g, c in counts.items() if c == min_count]
    return random.choice(least_populated)


def get_member_role(data, pseudo, group_name):
    mode = data.get("group_share_mode", "trio")
    if mode == "all":
        return 0

    overrides = data.get("role_overrides", {})
    group_players = [p for p, g in data.get("players", {}).items() if g == group_name]
    if pseudo not in group_players:
        group_players.append(pseudo)
    idx = group_players.index(pseudo)

    if mode == "duo":
        if pseudo in overrides and overrides[pseudo] in (1, 2):
            return int(overrides[pseudo])
        return (idx % 2) + 1

    if pseudo in overrides and overrides[pseudo] in (1, 2, 3):
        return int(overrides[pseudo])
    return (idx % 3) + 1


def get_group_role(data, group_name):
    overrides = data.get("group_role_overrides", {})
    if group_name in overrides and overrides[group_name] in (1, 2, 3):
        return int(overrides[group_name])

    group_names = list(data.get("groups", {}).keys())
    if group_name not in group_names:
        return 1
    return (group_names.index(group_name) % 3) + 1


def is_valid_permutation(perm_str):
    try:
        parts = [int(x.strip()) for x in perm_str.split("-")]
        return sorted(parts) == [1, 2, 3, 4, 5, 6]
    except Exception:
        return False


@app.route("/", methods=["GET", "POST"])
def index():
    t = get_translator(current_lang())
    data = load_data()
    local_ip = get_local_ip()
    server_url = f"http://{local_ip}:5000"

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
                return redirect(url_for("game"))

    return render_template("index.html", groups=data["groups"], server_url=server_url)


@app.route("/game", methods=["GET", "POST"])
def game():
    if "pseudo" not in session or "group" not in session:
        return redirect(url_for("index"))

    t = get_translator(current_lang())
    data = load_data()
    pseudo = session["pseudo"]
    group_name = session["group"]

    if pseudo not in data["players"] or group_name not in data["groups"]:
        session.clear()
        flash(t("removed_notice"), "warning")
        return redirect(url_for("index"))

    group_name = data["players"][pseudo]
    session["group"] = group_name

    group_info = data["groups"][group_name]
    share_mode = data.get("group_share_mode", "trio")
    role = get_member_role(data, pseudo, group_name)
    intergroup_enabled = bool(data.get("intergroup_enabled", True))
    group_role = get_group_role(data, group_name)

    groups_dict = data.get("groups", {})
    total_groups = len(groups_dict)
    solved_groups = sum(1 for g in groups_dict.values() if g.get("solved"))
    all_groups_solved = total_groups > 0 and solved_groups == total_groups

    hidden_word = normalize_code_6(data.get("hidden_word") or data.get("code_6") or "SOLEIL")
    final_enigma_text = data.get("final_enigma", "")

    encrypted_text = encrypt_enigma(
        group_info["main_enigma"],
        group_info["keyword"],
        group_info["permutation"],
    )
    encrypted_final_enigma = encrypt_enigma(
        final_enigma_text,
        group_info["keyword"],
        group_info["permutation"],
    )
    encrypted_code_6 = encrypt_code_6(
        hidden_word,
        group_info["keyword"],
        group_info["permutation"],
    )

    can_decrypt_main = (
        share_mode == "all"
        or (share_mode == "duo" and role == 1)
        or (share_mode == "trio" and role == 3)
    )
    can_decrypt_intergroup = intergroup_enabled and all_groups_solved and group_role == 3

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
            if not can_decrypt_main:
                flash(t("warn_decrypt_role"), "warning")
            else:
                kw = deduplicate_keyword(entered_keyword) or "A"
                perm = entered_perm if is_valid_permutation(entered_perm) else "1-2-3-4-5-6"
                decrypted_preview = decrypt_enigma(encrypted_text, kw, perm)
                feedback = ("info", t("info_preview_main"))

        elif action == "submit_solution":
            if not can_decrypt_main:
                flash(t("warn_submit_role"), "warning")
            else:
                user_answer = normalize_text(request.form.get("solution", "").strip()).replace("0", " ")
                correct_answer = normalize_text(group_info["main_solution"].strip()).replace("0", " ")
                if correct_answer and (correct_answer in user_answer or user_answer == correct_answer):
                    data["groups"][group_name]["solved"] = True
                    save_data(data)
                    group_info = data["groups"][group_name]
                    solved_groups = sum(1 for g in data["groups"].values() if g.get("solved"))
                    all_groups_solved = total_groups > 0 and solved_groups == total_groups
                    can_decrypt_intergroup = intergroup_enabled and all_groups_solved and group_role == 3
                    feedback = ("success", t("ok_main_solved"))
                else:
                    feedback = ("danger", t("err_main_wrong"))

        elif action == "preview_code":
            if not can_decrypt_intergroup:
                flash(t("warn_intergroup_role"), "warning")
            else:
                kw = deduplicate_keyword(entered_keyword) or "A"
                perm = entered_perm if is_valid_permutation(entered_perm) else "1-2-3-4-5-6"
                decrypted_final_preview = decrypt_enigma(encrypted_final_enigma, kw, perm)
                decrypted_code_preview = decrypt_code_6(encrypted_code_6, kw, perm)
                feedback = ("info", t("info_preview_code"))

        elif action == "submit_code":
            if not can_decrypt_intergroup:
                flash(t("warn_intergroup_role"), "warning")
            else:
                guess = "".join(
                    ch for ch in normalize_text(request.form.get("code_guess", ""))
                    if ch in string.ascii_uppercase
                )[:6]
                if guess == hidden_word:
                    data["final_solved"] = True
                    save_data(data)
                    feedback = ("success", t("ok_final_solved", code=hidden_word))
                else:
                    feedback = ("danger", t("err_code_wrong"))

    return render_template(
        "game.html",
        pseudo=pseudo,
        group_name=group_name,
        group_info=group_info,
        share_mode=share_mode,
        role=role,
        can_decrypt_main=can_decrypt_main,
        intergroup_enabled=intergroup_enabled,
        group_role=group_role,
        can_decrypt_intergroup=can_decrypt_intergroup,
        all_groups_solved=all_groups_solved,
        solved_groups=solved_groups,
        total_groups=total_groups,
        final_solved=bool(data.get("final_solved", False)),
        encrypted_text=encrypted_text,
        encrypted_final_enigma=encrypted_final_enigma,
        encrypted_code_6=encrypted_code_6,
        decrypted_preview=decrypted_preview,
        decrypted_final_preview=decrypted_final_preview,
        decrypted_code_preview=decrypted_code_preview,
        entered_keyword=entered_keyword,
        entered_perm=entered_perm,
        feedback=feedback,
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# --- ADMINISTRATION ---


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    t = get_translator(current_lang())
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect(url_for("admin"))
        flash(t("err_password"), "danger")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin_login"))


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    t = get_translator(current_lang())
    data = load_data()

    if request.method == "POST":
        action = request.form.get("action")

        if action == "update_settings":
            data["final_enigma"] = request.form.get("final_enigma", "").strip()
            hidden = normalize_code_6(request.form.get("hidden_word", "SOLEIL"))
            data["hidden_word"] = hidden
            data["code_6"] = hidden
            data["intergroup_enabled"] = bool(request.form.get("intergroup_enabled"))
            mode = request.form.get("group_share_mode", "trio")
            data["group_share_mode"] = mode if mode in ("duo", "trio", "all") else "trio"
            save_data(data)
            flash(t("save_settings_btn"), "success")

        elif action == "add_group":
            name = request.form.get("group_name", "").strip()
            riddle = request.form.get("riddle", "").strip()
            main_enigma = request.form.get("main_enigma", "").strip() or "Enigme principale du groupe."
            main_solution = request.form.get("main_solution", "").strip() or "SOLUTION"
            raw_kw = request.form.get("keyword", "").strip()
            kw = deduplicate_keyword(raw_kw) if raw_kw else generate_random_keyword(6)
            raw_perm = request.form.get("permutation", "").strip()
            perm = raw_perm if is_valid_permutation(raw_perm) else generate_random_permutation()

            if name and name not in data["groups"]:
                data["groups"][name] = {
                    "riddle": riddle,
                    "main_enigma": main_enigma,
                    "main_solution": main_solution,
                    "keyword": kw,
                    "permutation": perm,
                    "solved": False,
                }
                save_data(data)
                flash(f"{name} ({kw} / {perm})", "success")

        elif action == "update_group":
            name = request.form.get("group_name")
            if name in data["groups"]:
                data["groups"][name]["riddle"] = request.form.get("riddle", "").strip()
                data["groups"][name]["main_enigma"] = request.form.get("main_enigma", "").strip()
                data["groups"][name]["main_solution"] = request.form.get("main_solution", "").strip()
                raw_kw = request.form.get("keyword", "").strip()
                kw = deduplicate_keyword(raw_kw)
                raw_perm = request.form.get("permutation", "").strip()
                data["groups"][name]["keyword"] = kw if kw else generate_random_keyword(6)
                data["groups"][name]["permutation"] = (
                    raw_perm if is_valid_permutation(raw_perm) else generate_random_permutation()
                )
                if request.form.get("reset_solved"):
                    data["groups"][name]["solved"] = False
                save_data(data)
                flash(f"{name}", "success")

        elif action == "update_group_role":
            name = request.form.get("group_name")
            slot = request.form.get("group_role_slot", "auto")
            if name in data["groups"]:
                if slot in ("1", "2", "3"):
                    data["group_role_overrides"][name] = int(slot)
                else:
                    data["group_role_overrides"].pop(name, None)
                save_data(data)
                flash(f"{name}", "info")

        elif action == "randomize_group":
            name = request.form.get("group_name")
            if name in data["groups"]:
                data["groups"][name]["keyword"] = generate_random_keyword(6)
                data["groups"][name]["permutation"] = generate_random_permutation()
                save_data(data)
                flash(f"{name}", "info")

        elif action == "delete_group":
            name = request.form.get("group_name")
            if name in data["groups"]:
                del data["groups"][name]
                data["group_role_overrides"].pop(name, None)
                removed_players = [p for p, g in data["players"].items() if g == name]
                data["players"] = {p: g for p, g in data["players"].items() if g != name}
                for p in removed_players:
                    data["role_overrides"].pop(p, None)
                save_data(data)
                flash(f"{name}", "warning")

        elif action == "update_player_slot":
            pseudo = request.form.get("pseudo", "").strip()
            new_group = request.form.get("group", "").strip()
            slot = request.form.get("role_slot", "auto")
            if pseudo in data["players"]:
                if new_group in data["groups"]:
                    data["players"][pseudo] = new_group
                if slot in ("1", "2", "3"):
                    data["role_overrides"][pseudo] = int(slot)
                else:
                    data["role_overrides"].pop(pseudo, None)
                save_data(data)
                flash(f"{pseudo}", "success")

        elif action == "delete_player":
            pseudo = request.form.get("pseudo", "").strip()
            if pseudo in data["players"]:
                del data["players"][pseudo]
                data["role_overrides"].pop(pseudo, None)
                save_data(data)
                flash(f"{pseudo}", "warning")

    role_slots = {
        pseudo: {
            "role": get_member_role(data, pseudo, grp),
            "manual": pseudo in data.get("role_overrides", {}),
        }
        for pseudo, grp in data["players"].items()
    }
    group_roles = {name: get_group_role(data, name) for name in data["groups"]}

    return render_template(
        "admin.html",
        data=data,
        role_slots=role_slots,
        group_roles=group_roles,
    )


if __name__ == "__main__":
    ip = get_local_ip()
    url = f"http://{ip}:5000"
    generate_qr(url)
    print(f"\n🚀 Serveur démarré ! Les joueurs peuvent rejoindre via : {url}\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
