# Soirée Énigme (Flask — LAN / Wi-Fi)

Application web locale sous **Flask** conçue pour animer une soirée énigme en famille ou entre amis via le réseau Wi-Fi local (avec QR Code d'accès rapide, chiffrement combiné César/Vigenère + transposition colonnaire sur 6 colonnes, partage intra-groupe et défi inter-groupes).

## Fonctionnalités

- **Inscription & QR Code** : génération automatique d'un QR Code pointant vers `http://<IP_LOCALE>:5000` et assignation aléatoire équilibrée aux groupes.
- **Chiffrement 6 colonnes** :
  - Décalage cyclique basé sur un mot-clé dédupliqué (sans lettres répétées, longueur libre).
  - Transposition colonnaire sur **6 colonnes** (`1-2-3-4-5-6`), espaces représentés par `0` et bourrage non ambigu au chiffrement.
- **Modes de partage intra-groupe** :
  - `all` (Complet) : énigme, clés, texte chiffré, aperçu et validation réunis dans un seul bloc.
  - `duo` : 2 rôles (textes chiffrés + atelier vs énigme/clé César + transposition).
  - `trio` : 3 rôles (énigme/mot-clé, transposition, texte chiffré + atelier).
- **Défi inter-groupes (code 6 lettres)** : activable/désactivable dans `/admin`, avec rôles `1`, `2` ou `3` par groupe.
- **Interface `/admin`** : modification des paramètres globaux, gestion des groupes/clés, surcharge des emplacements joueurs, suppression des groupes et des membres.
- **Bilingue FR / EN** : sélecteur de langue dans la barre de navigation (`i18n.py`).

## Installation (Ubuntu)

```bash
sudo apt update && sudo apt install -y python3-venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Pare-feu (`ufw`)

```bash
sudo ufw allow 5000/tcp
sudo ufw reload
```

## Lancement

```bash
python app.py
```

- Joueurs : `http://<IP_LOCALE>:5000`
- Administration : `http://<IP_LOCALE>:5000/admin` (changez `ADMIN_PASSWORD` dans `app.py` avant la soirée).

## Licence

Distribué sous licence **MIT**. Voir le fichier [LICENSE](LICENSE).
