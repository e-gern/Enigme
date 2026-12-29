Version en français en bas de page.

# Enigma Night

Flask application to run an enigma night over a local Wi-Fi network.

## Features

- Player registration and balanced group assignment.
- QR code generated at startup pointing to the LAN address (`soiree_enigme/static/qr_code.png`).
- Per-group enigmas, roles, and `all`, `duo`, `trio` collaboration modes.
- Vigenère/Caesar cipher with deduplicated keyword followed by 6-column columnar transposition.
- Server-side locked inter-group challenge until all groups solve their main enigma (`X / Y`).
- Password-protected administration (Flask `session`).
- French / English interface (`soiree_enigme/i18n.py`).
- Atomic JSON persistence (`data/data.json` with soft migration from `./data.json`).

## Architecture

```text
soiree-enigme/
├── pyproject.toml
├── run.py
├── requirements.txt
├── soiree_enigme/
│   ├── __init__.py
│   ├── config.py
│   ├── extensions.py
│   ├── storage.py
│   ├── crypto_utils.py
│   ├── i18n.py
│   ├── services/
│   ├── routes/
│   ├── templates/
│   └── static/css/style.css
├── data/data.json
└── tests/
```

## Ubuntu Installation
```Bash
sudo apt update
sudo apt install -y python3 python3-venv
cd soiree-enigme
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
FLASK_DEBUG=0 python run.py
```
To run the regression tests:

```Bash
pip install -e ".[dev]"
pytest
```
From another device connected to the same Wi-Fi, open:

`http://LAPTOP_IP_ADDRESS:5000`

You can find the local IP address with:

```Bash
hostname -I
```
The QR code is available on the home page. If UFW is enabled, allow the port on the private network:

```Bash
sudo ufw allow 5000/tcp
```
Do not expose port 5000 to the Internet.

## First Admin Login
Default password: `admin` (can be overridden via `ADMIN_PASSWORD`)

Change this password immediately before the event using the environment variable:

```Bash
export ADMIN_PASSWORD='a-long-unique-password'
```
To set a custom persistent session key:

```Bash
export FLASK_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
```
Keep `FLASK_SECRET_KEY` across restarts. Without an environment variable, `Config` generates a volatile in-memory key (`os.urandom(24)`), invalidating sessions on restart.

## Administration
Open `/admin/login`, then `/admin`. The dashboard lets you:

- edit the final enigma, hidden word (6 letters), sharing mode (`duo`, `trio`, `all`), and whether the inter-group challenge is enabled;

- create, edit, reset, or delete groups;

- edit enigmas, solutions, keywords, and permutations (or generate random keys);

- assign/move players, override their roles (or inter-group team roles), and remove members.

Permutations must use each digit `1-2-3-4-5-6` exactly once, for example `3-1-5-2-6-4`.

## Encryption
Text is normalized to uppercase without accents; spaces are converted to `0`. The keyword is normalized and deduplicated while keeping the first occurrence of each letter. A Vigenère/Caesar shift is then applied, followed by 6-column columnar transposition. Incomplete blocks are padded with `\x00` during encryption and stripped on display.

The main functions are in `enigme/crypto_utils.py`:
`normalize_code_6`, `encrypt_code_6`, `decrypt_code_6`, `encrypt_enigma`, `decrypt_enigma`.

## Backup
Stop the application, then back up `data/data.json` to a safe location (along with your FLASK_SECRET_KEY if managed outside the environment). `data/data.json` contains solutions and game settings: do not make it publicly accessible.

## Security Notes
This version is designed for a trusted local network. It relies on Flask session cookies and server-side checks for roles, inter-group locking, and validation. Admin password comparison is currently plaintext against `ADMIN_PASSWORD` (no Werkzeug password hashing or UI password change), and the app does not yet include dedicated CSRF protection, login rate limiting, or TLS. Do not publish the application directly to the Internet.

# Soirée Énigme

Application Flask pour animer une soirée d'énigmes sur un réseau Wi-Fi local.

## Fonctionnalités

- Inscription des joueurs et attribution équilibrée aux groupes.
- QR Code généré au lancement pointant vers l'adresse LAN (`soiree_enigme/static/qr_code.png`).
- Énigmes par groupe, rôles et collaboration `all`, `duo`, `trio`.
- Chiffrement Vigenère/César à mot-clé dédupliqué puis transposition colonnaire sur 6 colonnes.
- Défi inter-groupes verrouillé côté serveur jusqu'à la résolution de tous les groupes (`X / Y`).
- Administration protégée par mot de passe (`session` Flask).
- Interface français / anglais (`soiree_enigme/i18n.py`).
- Persistance JSON avec écriture atomique (`data/data.json` + migration douce depuis `./data.json`).

## Architecture

```text
soiree-enigme/
├── pyproject.toml
├── run.py
├── requirements.txt
├── soiree_enigme/
│   ├── __init__.py
│   ├── config.py
│   ├── extensions.py
│   ├── storage.py
│   ├── crypto_utils.py
│   ├── i18n.py
│   ├── services/
│   ├── routes/
│   ├── templates/
│   └── static/css/style.css
├── data/data.json
└── tests/
```
## Installation Ubuntu
```Bash
sudo apt update
sudo apt install -y python3 python3-venv
cd soiree-enigme
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
FLASK_DEBUG=0 python run.py
```
Pour lancer les tests de non-régression :

```Bash
pip install -e ".[dev]"
pytest
```
Depuis un autre appareil connecté au même Wi-Fi, ouvrir :

`http://ADRESSE_IP_DU_PORTABLE:5000`

L'adresse IP locale peut être trouvée avec :

```Bash
hostname -I
```
Le QR Code est disponible sur la page d'accueil. Si UFW est activé, autoriser le port sur le réseau privé :

```Bash
sudo ufw allow 5000/tcp
```
Ne pas exposer le port 5000 sur Internet.

## Première connexion administrateur
Mot de passe initial : `admin` (surchageable via `ADMIN_PASSWORD`)

Changer immédiatement ce mot de passe avant la soirée via la variable d'environnement :

```Bash
export ADMIN_PASSWORD='un-mot-de-passe-long-et-unique'
```
Pour définir une clé de session persistante personnalisée :

```Bash
export FLASK_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
```
Conserver `FLASK_SECRET_KEY` entre les redémarrages. Sans variable d'environnement, Config génère une clé volatile en mémoire (`os.urandom(24)`), ce qui invalide les sessions au redémarrage.

Administration
Ouvrir `/admin/login`, puis `/admin`. Le tableau de bord permet de :

modifier l'énigme finale, le mot-caché (6 lettres), le mode de partage (`duo`, `trio`, `all`) et l'activation du défi inter-groupes ;

créer, modifier, réinitialiser ou supprimer des groupes ;

modifier les énigmes, solutions, mots-clés et permutations (ou tirer des clés aléatoires) ;

assigner/déplacer des joueurs, surcharger leur rôle (ou rôles de groupe inter-groupes) et supprimer des membres.

Les permutations doivent utiliser exactement une fois chacun des nombres `1-2-3-4-5-6`, par exemple `3-1-5-2-6-4`.

## Chiffrement
Le texte est normalisé en majuscules sans accents ; les espaces sont convertis en `0`. Le mot-clé est normalisé et dédupliqué en conservant la première occurrence de chaque lettre. Le décalage Vigenère/César est ensuite appliqué, puis la transposition colonnaire sur 6 colonnes est effectuée. Les blocs incomplets sont complétés par `\x00` lors du chiffrement et retirés à l'affichage.

Les fonctions principales sont disponibles dans `enigme/crypto_utils.py` :
`normalize_code_6`, `encrypt_code_6`, `decrypt_code_6`, `encrypt_enigma`, `decrypt_enigma`.

## Sauvegarde
Arrêter l'application puis sauvegarder `data/data.json` dans un emplacement sûr (ainsi que votre `FLASK_SECRET_KEY` si vous la gérez hors environnement). `data/data.json` contient les solutions et les paramètres de jeu : ne pas le rendre publiquement accessible.

## Notes de sécurité
Cette version est prévue pour un réseau local de confiance. Elle utilise les cookies de session Flask et des vérifications côté serveur pour les rôles, le verrouillage inter-groupes et la validation. La comparaison du mot de passe administrateur est actuellement en texte clair face à `ADMIN_PASSWORD` (pas de hash Werkzeug ni de changement depuis l'UI), et l'application n'intègre pas encore de protection CSRF dédiée, de rate-limiting ni de TLS. Ne pas publier l'application directement sur Internet.
