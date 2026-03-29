from grocery_bot.i18n import en, zh


def get_string(key: str, language: str) -> str:
    if language == "zh":
        return getattr(zh, key, getattr(en, key, key))
    return getattr(en, key, key)
