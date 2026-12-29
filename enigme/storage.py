import json
import os
import tempfile
from pathlib import Path

from flask import current_app

from enigme.crypto_utils import deduplicate_keyword, normalize_code_6


def _default_data() -> dict:
    return {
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


def _normalize_loaded_data(data: dict) -> dict:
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


def _get_data_paths() -> tuple[Path, Path]:
    data_file = Path(current_app.config["DATA_FILE"])
    legacy_file = Path(current_app.config["LEGACY_DATA_FILE"])
    return data_file, legacy_file


def save_data(data: dict, data_file: Path | None = None) -> None:
    """Persistance atomique JSON (fichier temporaire + os.replace)."""
    target = Path(data_file) if data_file else _get_data_paths()[0]
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".data_", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(data, tmp_file, indent=4, ensure_ascii=False)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def load_data() -> dict:
    """Charge data/data.json avec migration douce depuis ./data.json si présent."""
    data_file, legacy_file = _get_data_paths()

    if data_file.exists():
        with open(data_file, "r", encoding="utf-8") as f:
            return _normalize_loaded_data(json.load(f))

    if legacy_file.exists():
        with open(legacy_file, "r", encoding="utf-8") as f:
            data = _normalize_loaded_data(json.load(f))
        save_data(data, data_file=data_file)
        return data

    default_data = _default_data()
    save_data(default_data, data_file=data_file)
    return default_data
