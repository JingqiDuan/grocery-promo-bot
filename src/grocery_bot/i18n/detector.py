def detect_language(text: str) -> str:
    """Return 'zh' if text contains Chinese characters, else 'en'."""
    for char in text:
        if "\u4e00" <= char <= "\u9fff":
            return "zh"
    return "en"
