import json
import os
import socket
import time
import io
import base64
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, abort
import qrcode

app = Flask(__name__)
app.secret_key = "cle_secrete_soiree_enigme"  # Nécessaire pour les sessions joueurs
DATA_FILE = "data.json"


# --- Gestion des données ---
def load_data():
    if not os.path.exists(DATA_FILE):
        default_data = {
            "titre": "L'Énigme de la Soirée",
            "contenu": "Je suis grand quand je suis jeune, et petit quand je suis vieux. Qui suis-je ?",
            "reponse": "bougie",
            "joueurs": {}
        }
        save_data(default_data)
        return default_data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# --- Utilitaires réseau & QR Code ---
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Connexion factice pour récupérer l'IP sur le réseau local
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def generate_qr_base64(url):
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


# --- Routes Joueurs ---
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        pseudo = request.form.get("pseudo", "").strip()
        if pseudo:
            data = load_data()
            if pseudo not in data["joueurs"]:
                data["joueurs"][pseudo] = {
                    "debut": time.time(),
                    "fin": None,
                    "temps_ecoule": None,
                    "tentatives": 0
                }
                save_data(data)
            session["pseudo"] = pseudo
            return redirect(url_for("enigme"))
    return render_template("index.html")


@app.route("/enigme", methods=["GET", "POST"])
def enigme():
    pseudo = session.get("pseudo")
    data = load_data()

    if not pseudo or pseudo not in data["joueurs"]:
        return redirect(url_for("index"))

    joueur = data["joueurs"][pseudo]
    message = None
    succes = joueur["fin"] is not None

    if request.method == "POST" and not succes:
        proposition = request.form.get("reponse", "").strip().lower()
        attendue = data["reponse"].strip().lower()
        joueur["tentatives"] += 1

        if proposition == attendue:
            joueur["fin"] = time.time()
            joueur["temps_ecoule"] = round(joueur["fin"] - joueur["debut"], 1)
            succes = True
            message = f"Bravo {pseudo} ! Résolu en {joueur['temps_ecoule']} secondes."
        else:
            message = "Mauvaise réponse, essaie encore !"

        save_data(data)

    return render_template(
        "enigme.html",
        pseudo=pseudo,
        titre=data["titre"],
        contenu=data["contenu"],
        succes=succes,
        temps=joueur["temps_ecoule"],
        message=message
    )


# --- Route Administration (PC uniquement) ---
@app.route("/admin", methods=["GET", "POST"])
def admin():
    # Bloque l'accès aux téléphones (seul localhost peut accéder)
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403, description="Accès réservé à l'ordinateur hôte.")

    data = load_data()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "update":
            data["titre"] = request.form.get("titre", data["titre"])
            data["contenu"] = request.form.get("contenu", data["contenu"])
            data["reponse"] = request.form.get("reponse", data["reponse"])
            save_data(data)
        elif action == "reset_players":
            data["joueurs"] = {}
            save_data(data)
        return redirect(url_for("admin"))

    # Préparation du classement
    classement = []
    for nom, infos in data["joueurs"].items():
        classement.append({
            "nom": nom,
            "statut": "Terminé" if infos["fin"] else "En cours...",
            "temps": infos["temps_ecoule"] if infos["temps_ecoule"] is not None else 999999,
            "temps_affiche": f"{infos['temps_ecoule']} s" if infos["temps_ecoule"] is not None else "-",
            "tentatives": infos["tentatives"],
            "heure_depart": datetime.fromtimestamp(infos["debut"]).strftime("%H:%M:%S")
        })
    classement.sort(key=lambda x: x["temps"])

    url_jeu = f"http://{get_local_ip()}:5000/"
    qr_code = generate_qr_base64(url_jeu)

    return render_template(
        "admin.html",
        data=data,
        classement=classement,
        url_jeu=url_jeu,
        qr_code=qr_code
    )


if __name__ == "__main__":
    # host="0.0.0.0" rend le serveur accessible sur tout le réseau Wi-Fi local
    app.run(host="0.0.0.0", port=5000, debug=True)
