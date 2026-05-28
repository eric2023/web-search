from __future__ import annotations

import re


class Extractor:

    @staticmethod
    def clean(text: str) -> str:
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"^\s+|\s+$", "", text, flags=re.MULTILINE)
        return text.strip()

    @staticmethod
    def truncate(text: str, max_length: int = 20000) -> str:
        if len(text) <= max_length:
            return text
        return text[: max_length - 3] + "..."

    @staticmethod
    def is_too_short(text: str, min_length: int = 200) -> bool:
        return len(text.strip()) < min_length
