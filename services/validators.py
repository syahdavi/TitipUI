"""Fungsi validasi input registrasi berbasis Regular Expression (Regex).

Seluruh fungsi di modul ini bersifat murni (tanpa bergantung pada Flask
atau database) sehingga mudah diuji dengan `pytest`.
"""

import re

# Pola regex terkompilasi agar rapi dan efisien
UI_EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+-]+@ui\.ac\.id$", re.IGNORECASE)
NPM_PATTERN = re.compile(r"^\d{10}$", re.ASCII)
# Diawali 08 (total 10–14 digit) atau 628 (total 10–14 digit)
WA_PATTERN = re.compile(r"^(?:08\d{8,12}|628\d{7,11})$", re.ASCII)
HAS_LETTER_PATTERN = re.compile(r"[A-Za-z]")
HAS_DIGIT_PATTERN = re.compile(r"\d", re.ASCII)


def is_valid_ui_email(email):
    """True jika `email` berformat valid dan berakhiran tepat `@ui.ac.id`."""
    if not isinstance(email, str):
        return False
    return bool(UI_EMAIL_PATTERN.match(email.strip()))


def is_valid_npm(npm):
    """True jika `npm` terdiri dari tepat 10 digit angka."""
    if not isinstance(npm, str):
        return False
    return bool(NPM_PATTERN.match(npm.strip()))


def normalize_wa(no_wa):
    """Menghapus spasi, tanda hubung, dan awalan `+` pada nomor WhatsApp."""
    if not isinstance(no_wa, str):
        return ""
    cleaned = no_wa.strip().replace(" ", "").replace("-", "")
    if cleaned.startswith("+"):
        cleaned = cleaned[1:]
    return cleaned


def is_valid_wa(no_wa):
    """True jika nomor WhatsApp diawali `08` atau `628` dengan total 10–14 digit."""
    return bool(WA_PATTERN.match(normalize_wa(no_wa)))


def is_strong_password(password):
    """True jika password minimal 8 karakter serta mengandung huruf dan angka."""
    if not isinstance(password, str):
        return False
    return (
        len(password) >= 8
        and bool(HAS_LETTER_PATTERN.search(password))
        and bool(HAS_DIGIT_PATTERN.search(password))
    )
