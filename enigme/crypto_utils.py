import random
import string
import unicodedata

PAD_MARKER = "\x00"


def normalize_text(text):
    """Supprime les accents, passe en majuscules et convertit les espaces en '0'."""
    text = unicodedata.normalize("NFKD", text).encode("ASCII", "ignore").decode("utf-8")
    return text.upper().replace(" ", "0")


def deduplicate_keyword(keyword):
    """Retourne le mot-clé normalisé (A-Z) sans caractères répétés."""
    clean = [ch for ch in normalize_text(keyword) if ch in string.ascii_uppercase]
    seen = set()
    unique = []
    for ch in clean:
        if ch not in seen:
            seen.add(ch)
            unique.append(ch)
    return "".join(unique)


def parse_permutation(permutation_str):
    """Valide et retourne une permutation de 1 à 6 (liste d'entiers)."""
    try:
        perm = [int(x.strip()) for x in str(permutation_str).split("-")]
        if sorted(perm) != [1, 2, 3, 4, 5, 6]:
            raise ValueError
        return perm
    except Exception:
        return [3, 1, 5, 2, 6, 4]


def caesar_keyword_encrypt(text, keyword):
    """Décalage César/Vigenère sur A-Z ; '0' est conservé."""
    text = normalize_text(text)
    key = deduplicate_keyword(keyword) or "CLE"

    result = []
    key_index = 0
    for char in text:
        if char in string.ascii_uppercase:
            shift = ord(key[key_index % len(key)]) - ord("A")
            encrypted_char = chr((ord(char) - ord("A") + shift) % 26 + ord("A"))
            result.append(encrypted_char)
            key_index += 1
        else:
            result.append(char)
    return "".join(result)


def columnar_transposition_encrypt(text, permutation_str):
    """Transposition colonnaire sur 6 colonnes."""
    perm = parse_permutation(permutation_str)
    cols = len(perm)

    remainder = len(text) % cols
    if remainder != 0:
        text += PAD_MARKER * (cols - remainder)

    grid = [text[i : i + cols] for i in range(0, len(text), cols)]

    result = []
    for col_num in perm:
        col_idx = col_num - 1
        for row in grid:
            result.append(row[col_idx])

    cipher = "".join(result)
    visible = cipher.replace(PAD_MARKER, "")
    return " ".join(visible[i : i + 6] for i in range(0, len(visible), 6))


def encrypt_enigma(plaintext, keyword, permutation_str):
    """Chiffre un texte avec César/mot-clé puis transposition colonnaire (6 colonnes)."""
    step1 = caesar_keyword_encrypt(plaintext or "ENIGME", keyword)
    return columnar_transposition_encrypt(step1, permutation_str)


def columnar_transposition_decrypt(cipher_text, permutation_str):
    """Inverse la transposition colonnaire sur 6 colonnes."""
    clean_cipher = "".join(
        ch for ch in cipher_text.upper() if ch in string.ascii_uppercase or ch == "0"
    )
    if not clean_cipher:
        return ""

    perm = parse_permutation(permutation_str)
    cols = len(perm)
    n = len(clean_cipher)
    base_rows = n // cols
    extra = n % cols
    col_lengths = [base_rows + (1 if c < extra else 0) for c in range(cols)]

    columns_data = {}
    cursor = 0
    for col_num in perm:
        col_idx = col_num - 1
        length = col_lengths[col_idx]
        columns_data[col_idx] = list(clean_cipher[cursor : cursor + length])
        cursor += length

    total_rows = base_rows + (1 if extra else 0)
    result = []
    for r in range(total_rows):
        for c in range(cols):
            if r < len(columns_data[c]):
                result.append(columns_data[c][r])

    return "".join(result)


def caesar_keyword_decrypt(text, keyword):
    """Inverse César/Vigenère sur A-Z et reconvertit '0' en espace."""
    key = deduplicate_keyword(keyword) or "CLE"
    result = []
    key_index = 0
    for char in text:
        if char in string.ascii_uppercase:
            shift = ord(key[key_index % len(key)]) - ord("A")
            decrypted_char = chr((ord(char) - ord("A") - shift) % 26 + ord("A"))
            result.append(decrypted_char)
            key_index += 1
        elif char == "0":
            result.append(" ")
        else:
            result.append(char)
    return " ".join("".join(result).strip().split())


def decrypt_enigma(cipher_text, keyword, permutation_str):
    """Inverse la transposition puis le décalage César/mot-clé."""
    step1 = columnar_transposition_decrypt(cipher_text, permutation_str)
    return caesar_keyword_decrypt(step1, keyword)


def normalize_code_6(code):
    """Normalise un code alphabétique de 6 lettres (A-Z)."""
    letters = [ch for ch in normalize_text(code) if ch in string.ascii_uppercase]
    return ("".join(letters) + "XXXXXX")[:6]


def encrypt_code_6(code_6, keyword, permutation_str):
    """Chiffre un code de 6 lettres avec le même pipeline."""
    return encrypt_enigma(normalize_code_6(code_6), keyword, permutation_str)


def decrypt_code_6(cipher_code, keyword, permutation_str):
    """Déchiffre un code de 6 lettres avec le même pipeline inverse."""
    plain = decrypt_enigma(cipher_code, keyword, permutation_str)
    letters = [ch for ch in plain.upper() if ch in string.ascii_uppercase]
    return "".join(letters[:6])


def generate_random_keyword(length=6):
    """Génère un mot-clé aléatoire sans caractères répétés."""
    length = max(1, min(int(length), 26))
    return "".join(random.sample(string.ascii_uppercase, k=length))


def generate_random_permutation():
    nums = [1, 2, 3, 4, 5, 6]
    random.shuffle(nums)
    return "-".join(map(str, nums))
