from enigme.crypto_utils import (
    deduplicate_keyword,
    generate_random_keyword,
    generate_random_permutation,
    normalize_code_6,
)
from enigme.services.game_service import (
    get_group_role,
    get_member_role,
    is_valid_permutation,
)


def update_settings(data: dict, form) -> None:
    data["final_enigma"] = form.get("final_enigma", "").strip()
    hidden = normalize_code_6(form.get("hidden_word", "SOLEIL"))
    data["hidden_word"] = hidden
    data["code_6"] = hidden
    data["intergroup_enabled"] = bool(form.get("intergroup_enabled"))
    mode = form.get("group_share_mode", "trio")
    data["group_share_mode"] = mode if mode in ("duo", "trio", "all") else "trio"


def add_group(data: dict, form) -> tuple[bool, str]:
    name = form.get("group_name", "").strip()
    riddle = form.get("riddle", "").strip()
    main_enigma = form.get("main_enigma", "").strip() or "Enigme principale du groupe."
    main_solution = form.get("main_solution", "").strip() or "SOLUTION"
    raw_kw = form.get("keyword", "").strip()
    kw = deduplicate_keyword(raw_kw) if raw_kw else generate_random_keyword(6)
    raw_perm = form.get("permutation", "").strip()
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
        return True, f"{name} ({kw} / {perm})"
    return False, ""


def update_group(data: dict, form) -> str | None:
    name = form.get("group_name")
    if name not in data["groups"]:
        return None
    data["groups"][name]["riddle"] = form.get("riddle", "").strip()
    data["groups"][name]["main_enigma"] = form.get("main_enigma", "").strip()
    data["groups"][name]["main_solution"] = form.get("main_solution", "").strip()
    raw_kw = form.get("keyword", "").strip()
    kw = deduplicate_keyword(raw_kw)
    raw_perm = form.get("permutation", "").strip()
    data["groups"][name]["keyword"] = kw if kw else generate_random_keyword(6)
    data["groups"][name]["permutation"] = (
        raw_perm if is_valid_permutation(raw_perm) else generate_random_permutation()
    )
    if form.get("reset_solved"):
        data["groups"][name]["solved"] = False
    return name


def update_group_role(data: dict, form) -> str | None:
    name = form.get("group_name")
    slot = form.get("group_role_slot", "auto")
    if name not in data["groups"]:
        return None
    if slot in ("1", "2", "3"):
        data["group_role_overrides"][name] = int(slot)
    else:
        data["group_role_overrides"].pop(name, None)
    return name


def randomize_group(data: dict, form) -> str | None:
    name = form.get("group_name")
    if name not in data["groups"]:
        return None
    data["groups"][name]["keyword"] = generate_random_keyword(6)
    data["groups"][name]["permutation"] = generate_random_permutation()
    return name


def delete_group(data: dict, form) -> str | None:
    name = form.get("group_name")
    if name not in data["groups"]:
        return None
    del data["groups"][name]
    data["group_role_overrides"].pop(name, None)
    removed_players = [p for p, g in data["players"].items() if g == name]
    data["players"] = {p: g for p, g in data["players"].items() if g != name}
    for p in removed_players:
        data["role_overrides"].pop(p, None)
    return name


def update_player_slot(data: dict, form) -> str | None:
    pseudo = form.get("pseudo", "").strip()
    new_group = form.get("group", "").strip()
    slot = form.get("role_slot", "auto")
    if pseudo not in data["players"]:
        return None
    if new_group in data["groups"]:
        data["players"][pseudo] = new_group
    if slot in ("1", "2", "3"):
        data["role_overrides"][pseudo] = int(slot)
    else:
        data["role_overrides"].pop(pseudo, None)
    return pseudo


def delete_player(data: dict, form) -> str | None:
    pseudo = form.get("pseudo", "").strip()
    if pseudo not in data["players"]:
        return None
    del data["players"][pseudo]
    data["role_overrides"].pop(pseudo, None)
    return pseudo


def build_admin_context(data: dict) -> dict:
    role_slots = {
        pseudo: {
            "role": get_member_role(data, pseudo, grp),
            "manual": pseudo in data.get("role_overrides", {}),
        }
        for pseudo, grp in data["players"].items()
    }
    group_roles = {name: get_group_role(data, name) for name in data["groups"]}
    return {
        "data": data,
        "role_slots": role_slots,
        "group_roles": group_roles,
    }
