from enigme import create_app
from enigme.extensions import generate_qr, get_local_ip

app = create_app()

if __name__ == "__main__":
    host = app.config["HOST"]
    port = app.config["PORT"]
    ip = get_local_ip()
    url = f"http://{ip}:{port}"
    generate_qr(url, app.config["QR_PATH"])
    print(f"\n🚀 Serveur démarré ! Les joueurs peuvent rejoindre via : {url}\n")
    app.run(host=host, port=port, debug=app.config["DEBUG"])
