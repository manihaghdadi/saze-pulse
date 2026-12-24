"""Bilingual (Persian/English) helpers for Saze Pulse."""

LANG = "fa"


def set_lang(lang: str) -> None:
    global LANG
    if lang in ("fa", "en"):
        LANG = lang


def lang() -> str:
    return LANG


def L(fa: str, en: str) -> str:
    """Return the string for the current language."""
    return en if LANG == "en" else fa


def is_rtl() -> bool:
    return LANG == "fa"