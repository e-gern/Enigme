import json
from pathlib import Path

from enigme import create_app
from enigme.crypto_utils import (
    decrypt_code_6,
    decrypt_enigma,
    encrypt_code_6,
    encrypt_enigma,
    normalize_code_6,
)


def make_test_app(tmp_path: Path):
    data_file = tmp_path / "data" / "data.json"
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "ADMIN_PASSWORD": "secret",
            "DATA_FILE": data_file,
            "LEGACY_DATA_FILE": tmp_path / "data.json",
        }
    )
    return app, data_file


def test_crypto_roundtrip():
    cipher = encrypt_enigma("Le tresor est cache sous la table.", "BOUGIE", "3-1-5-2-6-4")
    plain = decrypt_enigma(cipher, "BOUGIE", "3-1-5-2-6-4")
    assert plain == "LE TRESOR EST CACHE SOUS LA TABLE."

    code = normalize_code_6("trésor")
    cipher_code = encrypt_code_6(code, "PHARE", "5-2-4-1-6-3")
    assert decrypt_code_6(cipher_code, "PHARE", "5-2-4-1-6-3") == "TRESOR"


def test_legacy_data_migration(tmp_path: Path):
    legacy_file = tmp_path / "data.json"
    legacy_file.write_text(
        json.dumps(
            {
                "groups": {
                    "Alpha": {
                        "riddle": "R",
                        "main_enigma": "E",
                        "main_solution": "SOL",
                        "keyword": "BOUGIE",
                        "permutation": "1-2-3-4-5-6",
                        "solved": False,
                    }
                },
                "players": {"Alice": "Alpha"},
                "hidden_word": "SOLEIL",
            }
        ),
        encoding="utf-8",
    )
    app, data_file = make_test_app(tmp_path)
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert data_file.exists()
    migrated = json.loads(data_file.read_text(encoding="utf-8"))
    assert "Alpha" in migrated["groups"]
    assert migrated["players"]["Alice"] == "Alpha"
    assert migrated["code_6"] == "SOLEIL"


def test_admin_login_isolated(tmp_path: Path):
    app, _ = make_test_app(tmp_path)
    client = app.test_client()
    resp = client.get("/admin/login")
    assert resp.status_code == 200
    assert b"group_info" not in resp.data
