import random
import string

from enigme.crypto_utils import (
    decrypt_code_6,
    decrypt_enigma,
    deduplicate_keyword,
    encrypt_code_6,
    encrypt_enigma,
    normalize_code_6,
    normalize_text,
)


def pick_random_group(data: dict) -> str | None:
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


def get_member_role(data: dict, pseudo: str, group_name: str) -> int:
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


def get_group_role(data: dict, group_name: str) -> int:
    overrides = data.get("group_role_overrides", {})
    if group_name in overrides and overrides[group_name] in (1, 2, 3):
        return int(overrides[group_name])

    group_names = list(data.get("groups", {}).keys())
    if group_name not in group_names:
        return 1
    return (group_names.index(group_name) % 3) + 1


def is_valid_permutation(perm_str: str) -> bool:
    try:
        parts = [int(x.strip()) for x in perm_str.split("-")]
        return sorted(parts) == [1, 2, 3, 4, 5, 6]
    except Exception:
        return False


def build_game_context(data: dict, pseudo: str, group_name: str) -> dict:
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

    return {
        "pseudo": pseudo,
        "group_name": group_name,
        "group_info": group_info,
        "share_mode": share_mode,
        "role": role,
        "can_decrypt_main": (
            share_mode == "all"
            or (share_mode == "duo" and role == 1)
            or (share_mode == "trio" and role == 3)
        ),
        "intergroup_enabled": intergroup_enabled,
        "group_role": group_role,
        "can_decrypt_intergroup": intergroup_enabled and all_groups_solved and group_role == 3,
        "all_groups_solved": all_groups_solved,
        "solved_groups": solved_groups,
        "total_groups": total_groups,
        "final_solved": bool(data.get("final_solved", False)),
        "hidden_word": hidden_word,
        "encrypted_text": encrypt_enigma(
            group_info["main_enigma"],
            group_info["keyword"],
            group_info["permutation"],
        ),
        "encrypted_final_enigma": encrypt_enigma(
            final_enigma_text,
            group_info["keyword"],
            group_info["permutation"],
        ),
        "encrypted_code_6": encrypt_code_6(
            hidden_word,
            group_info["keyword"],
            group_info["permutation"],
        ),
    }


def preview_main_decryption(encrypted_text: str, entered_keyword: str, entered_perm: str) -> str:
    kw = deduplicate_keyword(entered_keyword) or "A"
    perm = entered_perm if is_valid_permutation(entered_perm) else "1-2-3-4-5-6"
    return decrypt_enigma(encrypted_text, kw, perm)


def check_main_solution(user_solution: str, expected_solution: str) -> bool:
    user_answer = normalize_text(user_solution.strip()).replace("0", " ")
    correct_answer = normalize_text(expected_solution.strip()).replace("0", " ")
    return bool(correct_answer and (correct_answer in user_answer or user_answer == correct_answer))


def preview_intergroup_decryption(
    encrypted_final_enigma: str,
    encrypted_code_6: str,
    entered_keyword: str,
    entered_perm: str,
) -> tuple[str, str]:
    kw = deduplicate_keyword(entered_keyword) or "A"
    perm = entered_perm if is_valid_permutation(entered_perm) else "1-2-3-4-5-6"
    return (
        decrypt_enigma(encrypted_final_enigma, kw, perm),
        decrypt_code_6(encrypted_code_6, kw, perm),
    )


def check_final_code(code_guess: str, hidden_word: str) -> bool:
    guess = "".join(
        ch for ch in normalize_text(code_guess) if ch in string.ascii_uppercase
    )[:6]
    return guess == hidden_word
